from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import subprocess
import sys

import pytest

from cics.ingestion import codex_preservation as preservation


@pytest.fixture
def locations(tmp_path):
    codex_home = tmp_path / "codex"
    for kind in preservation.SESSION_ROOTS:
        (codex_home / kind).mkdir(parents=True)
    return codex_home, tmp_path / "preserved"


def put(codex_home, location, raw):
    path = codex_home / location
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def manifest_path(archive, digest):
    return archive / "manifests" / f"{digest}.json"


def test_lossless_offline_verification_and_capture_classes(locations):
    codex_home, archive = locations
    raw = b' {"type": "session_meta", "payload": {"id": "test"}} \r\n{"value": "\xc3\xa9"}'
    original = put(codex_home, "sessions/2026/rollout.jsonl", raw)
    archived = put(codex_home, "archived_sessions/old.jsonl", b"{}\n")
    before = original.stat()
    digest, manifest = preservation.capture(codex_home, archive)
    after = original.stat()
    assert (after.st_atime_ns, after.st_mtime_ns, after.st_ctime_ns) == (
        before.st_atime_ns, before.st_mtime_ns, before.st_ctime_ns
    )
    items = {row["source"]: row for row in manifest["files"]}
    item = items["sessions"]
    assert item["relative_path"] == "2026/rollout.jsonl"
    assert item["capture_class"] == "active_snapshot"
    assert items["archived_sessions"]["capture_class"] == "finalized_history"
    assert item["byte_length"] == len(raw)
    assert item["sha256"] == hashlib.sha256(raw).hexdigest()
    assert item["ends_with_newline"] is False
    assert (archive / "objects" / item["sha256"]).read_bytes() == raw
    assert hashlib.sha256(manifest_path(archive, digest).read_bytes()).hexdigest() == digest
    assert archived.exists()
    codex_home.rename(codex_home.with_name("offline"))
    with pytest.raises(preservation.PreservationError, match="Expected preservation manifest is missing"):
        preservation.verify(archive, expected_manifest="0" * 64)
    report = preservation.verify(archive, expected_manifest=digest)
    assert report["verified"]
    assert report["object_count"] == 2
    assert report["manifests"][digest]["distinct_primary_session_ids"] == 1
    assert all(path.stat().st_mode & 0o777 == 0o700 for path in (
        archive, archive / "objects", archive / "manifests"
    ))
    assert manifest_path(archive, digest).stat().st_mode & 0o777 == 0o400


def test_duplicate_content_and_repeat_reuse_snapshots(locations, monkeypatch):
    codex_home, archive = locations
    for kind in preservation.SESSION_ROOTS:
        put(codex_home, f"{kind}/copy.jsonl", b"{}\n")
    digest, manifest = preservation.capture(codex_home, archive)
    assert len(manifest["files"]) == 2
    assert manifest["files"][0]["sha256"] == manifest["files"][1]["sha256"]
    assert preservation.summarize(manifest)["duplicate_content_groups"] == 1
    assert manifest == preservation.inventory(codex_home)

    def unexpected_publish(*args):
        pytest.fail("An unchanged run attempted a write")

    monkeypatch.setattr(preservation, "_publish", unexpected_publish)
    assert preservation.capture(codex_home, archive) == (digest, manifest)
    assert preservation.verify(archive)["object_count"] == 1


def test_changed_then_missing_sources_keep_existing_evidence(locations):
    codex_home, archive = locations
    source = put(codex_home, "sessions/live.jsonl", b'{"value":1}\n')
    first_digest, first = preservation.capture(codex_home, archive)
    first_path = manifest_path(archive, first_digest)
    first_raw, first_inode = first_path.read_bytes(), first_path.stat().st_ino
    source.write_bytes(b'{"value":2}\n')
    second_digest, second = preservation.capture(codex_home, archive)
    assert second_digest != first_digest
    assert first["files"][0]["sha256"] != second["files"][0]["sha256"]
    source.unlink()
    third_digest, third = preservation.capture(codex_home, archive)
    assert third["files"] == []
    assert preservation.verify(archive)["manifest_count"] == 3
    assert len({first_digest, second_digest, third_digest}) == 3
    assert first_path.read_bytes() == first_raw
    assert first_path.stat().st_ino == first_inode
    assert (archive / "objects" / first["files"][0]["sha256"]).read_bytes() == b'{"value":1}\n'


@pytest.mark.parametrize("change_at", ["scan", "copy"])
def test_source_modified_during_capture(locations, monkeypatch, change_at):
    codex_home, archive = locations
    source = put(codex_home, "sessions/live.jsonl", b'{"value":1}\n')
    scan = preservation._scan
    copy = preservation._copy_source

    def replace():
        next_path = source.with_suffix(".replacement")
        next_path.write_bytes(b'{"value":2}\n')
        next_path.replace(source)

    def scan_and_replace(stream, size):
        result = scan(stream, size)
        replace()
        return result

    def replace_and_copy(*args):
        replace()
        copy(*args)

    with monkeypatch.context() as patch:
        if change_at == "scan":
            patch.setattr(preservation, "_scan", scan_and_replace)
        else:
            patch.setattr(preservation, "_copy_source", replace_and_copy)
        _, manifest = preservation.capture(codex_home, archive)
    assert manifest["files"] == []
    assert manifest["issues"] == [
        {"source": "sessions", "relative_path": "live.jsonl", "code": "source_changed"}
    ]
    assert list((archive / "objects").iterdir()) == []
    _, retry = preservation.capture(codex_home, archive)
    assert retry["issues"] == []
    report = preservation.verify(archive)
    assert report["manifest_count"] == 2
    assert report["object_count"] == 1


def test_interrupted_publication_and_retry(locations, monkeypatch):
    codex_home, archive = locations
    put(codex_home, "sessions/first.jsonl", b"{}\n")
    publish = preservation._publish

    def interrupt(directory, name, write):
        if name.endswith(".json"):
            raise KeyboardInterrupt
        publish(directory, name, write)

    with monkeypatch.context() as patch:
        patch.setattr(preservation, "_publish", interrupt)
        with pytest.raises(KeyboardInterrupt):
            preservation.capture(codex_home, archive)
    assert len(list((archive / "objects").iterdir())) == 1
    with pytest.raises(preservation.PreservationError, match="No preservation manifests"):
        preservation.verify(archive)
    preservation.capture(codex_home, archive)
    assert preservation.verify(archive)["unreferenced_object_count"] == 0


def test_process_exit_during_temporary_write(locations):
    codex_home, archive = locations
    put(codex_home, "sessions/first.jsonl", b"{}\n")
    preservation.capture(codex_home, archive)
    script = """
import os
import sys
from cics.ingestion.codex_preservation import _publish

directory = os.open(sys.argv[1], os.O_DIRECTORY)

def interrupted_write(stream):
    stream.write(b'partial')
    stream.flush()
    os._exit(23)

_publish(directory, 'a' * 64, interrupted_write)
"""
    result = subprocess.run([sys.executable, "-c", script, str(archive / "objects")])
    assert result.returncode == 23
    put(codex_home, "sessions/second.jsonl", b'{"value":2}\n')
    preservation.capture(codex_home, archive)
    report = preservation.verify(archive)
    assert report["pending_file_count"] == 1
    assert report["object_count"] == 2
    assert not (archive / "objects" / ("a" * 64)).exists()


def test_malformed_lines_and_all_metadata_records_are_preserved(locations):
    codex_home, archive = locations
    raw = (
        b'{"type":"session_meta","payload":{"id":"a","session_id":"b","secret":"private"}}\n'
        b'{"type":"session_meta","payload":{"id":"a","forked_from_id":"parent"}}\n'
        b'{"type":"session_meta","payload":null}\n'
        b'{"type":"session_meta","type":"ambiguous"}\n'
        b'{"value":NaN}\n[]\n\xff\n{"truncated"'
    )
    put(codex_home, "sessions/meta.jsonl", raw)
    digest, manifest = preservation.capture(codex_home, archive)
    entry, = manifest["files"]
    assert entry["line_count"] == 8
    assert entry["malformed_line_count"] == 5
    assert entry["session_metadata"] == [
        {"line": 1, "identifiers": {"id": "a", "session_id": "b"}},
        {"line": 2, "identifiers": {"id": "a", "forked_from_id": "parent"}},
        {"line": 3, "identifiers": {}},
    ]
    assert b"private" not in manifest_path(archive, digest).read_bytes()
    assert (archive / "objects" / entry["sha256"]).read_bytes() == raw
    assert preservation.verify(archive)["verified"]


def test_unsafe_source_entries_and_paths(locations):
    codex_home, archive = locations
    unrelated = put(codex_home.parent, "other/private.jsonl", b'{"outside":true}\n')
    root = codex_home / "sessions"
    (root / "linked.jsonl").symlink_to(unrelated)
    (root / "nested").symlink_to(unrelated.parent)
    os.mkfifo(root / "pipe.jsonl")
    (codex_home / "archived_sessions").rmdir()
    (codex_home / "archived_sessions").symlink_to(unrelated.parent)
    _, manifest = preservation.capture(codex_home, archive)
    assert manifest["files"] == []
    assert [row["relative_path"] for row in manifest["issues"]] == [
        None, "linked.jsonl", "nested", "pipe.jsonl",
    ]
    assert {row["code"] for row in manifest["issues"]} == {"unsafe_entry"}
    assert preservation.verify(archive)["object_count"] == 0
    with pytest.raises(preservation.PreservationError, match="Unsafe path"):
        preservation.capture(codex_home, archive / ".." / "escape")
    with pytest.raises(preservation.PreservationError, match="must be disjoint"):
        preservation.capture(codex_home, root / "archive")


def test_archive_rejects_symlink_and_insecure_root(locations):
    codex_home, archive = locations
    target = archive.with_name("unrelated")
    target.mkdir(mode=0o700)
    archive.symlink_to(target)
    with pytest.raises(OSError):
        preservation.capture(codex_home, archive)
    assert list(target.iterdir()) == []
    archive.unlink()
    archive.mkdir()
    archive.chmod(0o755)
    with pytest.raises(preservation.PreservationError, match="permissions"):
        preservation.capture(codex_home, archive)


@pytest.mark.parametrize("damage", ["checksum", "locator", "projection", "missing"])
def test_manifest_integrity(locations, damage):
    codex_home, archive = locations
    put(codex_home, "sessions/entry.jsonl", b"{}\n")
    digest, manifest = preservation.capture(codex_home, archive)
    path = manifest_path(archive, digest)
    if damage == "checksum":
        path.chmod(0o600)
        path.write_bytes(path.read_bytes() + b" ")
        path.chmod(0o400)
        expected = "manifest checksum mismatch"
    else:
        row = manifest["files"][0]
        field, value, expected = {
            "locator": ("relative_path", "../outside.jsonl", "Unsafe manifest relative path"),
            "projection": ("line_count", 42, "observation does not match"),
            "missing": ("sha256", "f" * 64, "missing or invalid object"),
        }[damage]
        row[field] = value
        raw = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode()
        forged = manifest_path(archive, hashlib.sha256(raw).hexdigest())
        forged.write_bytes(raw)
        forged.chmod(0o400)
    with pytest.raises(preservation.PreservationError, match=expected):
        preservation.verify(archive)


@pytest.mark.parametrize("damage", ["same_size", "symlink", "missing"])
def test_object_verification_and_no_overwrite(locations, damage):
    codex_home, archive = locations
    put(codex_home, "sessions/entry.jsonl", b'{"n":1}\n')
    _, manifest = preservation.capture(codex_home, archive)
    obj = archive / "objects" / manifest["files"][0]["sha256"]
    if damage == "symlink":
        obj.unlink()
        obj.symlink_to(codex_home / "sessions" / "entry.jsonl")
        with pytest.raises(OSError):
            preservation.capture(codex_home, archive)
        with pytest.raises(OSError):
            preservation.verify(archive)
        assert obj.is_symlink()
    elif damage == "missing":
        obj.unlink()
        with pytest.raises(preservation.PreservationError, match="missing or invalid object"):
            preservation.verify(archive)
    else:
        obj.chmod(0o600)
        obj.write_bytes(b'{"n":2}\n')
        obj.chmod(0o400)
        with pytest.raises(preservation.PreservationError, match="checksum"):
            preservation.capture(codex_home, archive)
        with pytest.raises(preservation.PreservationError, match="checksum"):
            preservation.verify(archive)
        assert obj.read_bytes() == b'{"n":2}\n'


def test_concurrent_captures_publish_once(locations):
    codex_home, archive = locations
    put(codex_home, "sessions/one.jsonl", b"{}\n")
    with ThreadPoolExecutor(max_workers=2) as threads:
        runs = list(threads.map(lambda _: preservation.capture(codex_home, archive), range(2)))
    assert runs[0] == runs[1]
    report = preservation.verify(archive)
    assert (report["manifest_count"], report["object_count"], report["pending_file_count"]) == (1, 1, 0)
