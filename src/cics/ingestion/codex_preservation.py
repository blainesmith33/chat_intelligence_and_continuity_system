"""Lossless, local preservation of Codex rollout files."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager, ExitStack
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import BinaryIO
import uuid

from cics.provenance.hashing import canonical_json_bytes


SCHEMA_ID = "cics.codex_preservation_manifest.v1"
SESSION_ROOTS = {"sessions": "active_snapshot", "archived_sessions": "finalized_history"}
IDENTITY_FIELDS = ("id", "session_id", "forked_from_id", "parent_thread_id")
ISSUE_CODES = {"unsafe_entry", "source_unavailable", "source_changed"}
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
DIGEST = re.compile(r"[0-9a-f]{64}")
INCOMING = re.compile(r"\.incoming-[0-9a-f]{32}")
BLOCK_SIZE = 1024 * 1024


class PreservationError(ValueError):
    """The preservation store or invocation is invalid."""


class SourceChanged(PreservationError):
    """A source observation stopped matching during capture."""


class SourceUnavailable(PreservationError):
    """A source file could not be read."""


def _absolute(path: str | Path) -> Path:
    resolved = Path(path).expanduser()
    if ".." in resolved.parts or resolved.anchor == "//":
        raise PreservationError("Unsafe path")
    return resolved.absolute()


def _safe_relative(path: object) -> bool:
    return isinstance(path, str) and all(
        part not in {"", ".", ".."} and "\0" not in part for part in path.split("/")
    )


def _stamp(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _stored_stamp(info: os.stat_result) -> tuple[int, ...]:
    # Concurrent removal of a staging hard link changes ctime on the final inode.
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_mode, info.st_uid)


@contextmanager
def _directory(path: Path, *, noatime: bool = False) -> Iterator[int]:
    fd = os.open("/", DIRECTORY_FLAGS)
    try:
        for index, part in enumerate(path.parts[1:], start=2):
            flags = DIRECTORY_FLAGS
            if noatime and index == len(path.parts):
                flags |= os.O_NOATIME
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _regular(directory: int, name: str, *, flags: int = FILE_FLAGS) -> Iterator[BinaryIO]:
    fd = os.open(name, flags, dir_fd=directory)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.EINVAL, "Expected a regular file")
        yield stream


@contextmanager
def _source(path: Path, expected: os.stat_result) -> Iterator[BinaryIO]:
    with ExitStack() as stack:
        try:
            directory = stack.enter_context(_directory(path.parent))
            stream = stack.enter_context(
                _regular(directory, path.name, flags=FILE_FLAGS | os.O_NOATIME)
            )
        except OSError as exc:
            if exc.errno in {errno.ELOOP, errno.ENOTDIR, errno.ENOENT, errno.EINVAL}:
                raise SourceChanged("Source path changed before reading") from None
            raise SourceUnavailable("Cannot open source file") from None
        if _stamp(os.fstat(stream.fileno())) != _stamp(expected):
            raise SourceChanged("Source changed before reading")
        yield stream


def _check_source(path: Path, stream: BinaryIO, expected: os.stat_result) -> None:
    if _stamp(os.fstat(stream.fileno())) != _stamp(expected):
        raise SourceChanged("Source changed while reading")
    # Use the path again to detect replacement of the file or an ancestor.
    try:
        with _source(path, expected):
            pass
    except (OSError, SourceUnavailable):
        raise SourceChanged("Source path changed while reading") from None


def _unique_keys(pairs: list[tuple]) -> dict:
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("Duplicate JSON object key")
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant {value}")


def _decode(raw: bytes) -> object:
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=_unique_keys, parse_constant=_reject_constant
    )


def _scan(stream: BinaryIO, size: int) -> dict:
    digest = hashlib.sha256()
    remaining = size
    lines = malformed = 0
    metadata = []
    terminated = None
    while remaining:
        line = stream.readline(remaining)
        if not line:
            raise SourceChanged("File ended before its observed size")
        remaining -= len(line)
        digest.update(line)
        lines += 1
        terminated = line.endswith(b"\n")
        try:
            record = _decode(line)
            if not isinstance(record, dict):
                raise ValueError("Expected a JSONL record object")
        except (ValueError, RecursionError):
            malformed += 1
            continue
        if record.get("type") == "session_meta":
            payload = record.get("payload")
            identifiers = {
                key: payload[key]
                for key in IDENTITY_FIELDS
                if isinstance(payload, dict)
                and isinstance(payload.get(key), str)
                and payload[key].strip()
            }
            metadata.append({"line": lines, "identifiers": identifiers})
    return {
        "sha256": digest.hexdigest(),
        "byte_length": size,
        "line_count": lines,
        "malformed_line_count": malformed,
        "ends_with_newline": terminated,
        "session_metadata": metadata,
    }


def _manifest_bytes(manifest: dict) -> bytes:
    try:
        return canonical_json_bytes(manifest)
    except UnicodeEncodeError:
        # Preserve Linux filenames with undecodable bytes using surrogate escapes.
        return (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def _check_private(fd: int, modes: set[int]) -> os.stat_result:
    info = os.fstat(fd)
    if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) not in modes:
        raise PreservationError("Archive ownership or permissions are unsafe")
    return info


@contextmanager
def _open_store(path: Path, *, create: bool) -> Iterator[tuple[int, int]]:
    with _directory(path.parent) as parent, ExitStack() as stack:
        if create:
            _mkdir(path.name, parent)
        root = _private_directory(path.name, parent, stack)
        sections = []
        for name in ("objects", "manifests"):
            if create:
                _mkdir(name, root)
            sections.append(_private_directory(name, root, stack))
        yield sections[0], sections[1]


def _mkdir(name: str, parent: int) -> None:
    try:
        os.mkdir(name, 0o700, dir_fd=parent)
    except FileExistsError:
        return
    os.fsync(parent)


def _private_directory(name: str, parent: int, stack: ExitStack) -> int:
    directory = os.open(name, DIRECTORY_FLAGS, dir_fd=parent)
    stack.callback(os.close, directory)
    _check_private(directory, {0o700})
    return directory


def _publish(
    directory: int, name: str, write: Callable[[BinaryIO], None]
) -> None:
    temporary = f".incoming-{uuid.uuid4().hex}"
    fd = os.open(
        temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            write(stream)
            stream.flush()
            os.fchmod(stream.fileno(), 0o400)
            os.fsync(stream.fileno())
        try:
            os.link(
                temporary, name, src_dir_fd=directory, dst_dir_fd=directory,
                follow_symlinks=False,
            )
        except FileExistsError:
            # The caller verifies the existing file, including concurrent publication.
            pass
        os.fsync(directory)
    finally:
        os.unlink(temporary, dir_fd=directory)


def _copy_source(
    destination: BinaryIO, path: Path, expected: os.stat_result, sha256: str
) -> None:
    with _source(path, expected) as source:
        digest = hashlib.sha256()
        remaining = expected.st_size
        while remaining:
            try:
                chunk = source.read(min(remaining, BLOCK_SIZE))
            except OSError:
                raise SourceUnavailable("Cannot read source file") from None
            if not chunk:
                raise SourceChanged("Source ended before its observed size")
            remaining -= len(chunk)
            digest.update(chunk)
            destination.write(chunk)
        _check_source(path, source, expected)
        if digest.hexdigest() != sha256:
            raise SourceChanged("Source bytes changed between reads")


def _check_object(directory: int, digest: str, size: int) -> None:
    with _regular(directory, digest) as stream:
        initial = _check_private(stream.fileno(), {0o400})
        computed = hashlib.file_digest(stream, "sha256").hexdigest()
        if (
            initial.st_size != size
            or computed != digest
            or _stored_stamp(os.fstat(stream.fileno())) != _stored_stamp(initial)
        ):
            raise PreservationError("Stored object checksum or size mismatch")


def _observe(
    path: Path, expected: os.stat_result, objects: int | None
) -> dict:
    try:
        with _source(path, expected) as stream:
            result = _scan(stream, expected.st_size)
            _check_source(path, stream, expected)
    except OSError as exc:
        if exc.errno in {errno.ELOOP, errno.ENOTDIR, errno.ENOENT, errno.EINVAL}:
            raise SourceChanged("Source path changed before reading") from None
        raise SourceUnavailable("Cannot read source file") from None
    if objects is not None:
        digest = result["sha256"]
        try:
            _check_object(objects, digest, expected.st_size)
        except FileNotFoundError:
            _publish(objects, digest, lambda stream: _copy_source(stream, path, expected, digest))
            _check_object(objects, digest, expected.st_size)
        # Also makes concurrent publication durable if the other process is still running.
        os.fsync(objects)
    return result


def _collect(codex_home: Path, objects: int | None = None) -> dict:
    files: list[dict] = []
    issues: list[dict] = []

    def walk(directory: int, kind: str, prefix: str = "") -> None:
        try:
            names = sorted(os.listdir(directory))
        except OSError:
            issue(kind, prefix.removesuffix("/") or None, "source_unavailable")
            return
        for name in names:
            relative = prefix + name
            try:
                info = os.stat(name, dir_fd=directory, follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    child = os.open(name, DIRECTORY_FLAGS | os.O_NOATIME, dir_fd=directory)
                    try:
                        walk(child, kind, relative + "/")
                    finally:
                        os.close(child)
                    continue
            except OSError as exc:
                code = "unsafe_entry" if exc.errno in {errno.ELOOP, errno.ENOTDIR} else "source_unavailable"
                issue(kind, relative, code)
                continue
            if stat.S_ISLNK(info.st_mode) or (
                name.endswith(".jsonl") and not stat.S_ISREG(info.st_mode)
            ):
                issue(kind, relative, "unsafe_entry")
            elif name.endswith(".jsonl"):
                try:
                    observation = _observe(codex_home / kind / relative, info, objects)
                except SourceChanged:
                    issue(kind, relative, "source_changed")
                except SourceUnavailable:
                    issue(kind, relative, "source_unavailable")
                else:
                    files.append({
                        "source": kind, "relative_path": relative,
                        "capture_class": SESSION_ROOTS[kind], **observation,
                    })

    def issue(kind: str, relative: str | None, code: str) -> None:
        issues.append({"source": kind, "relative_path": relative, "code": code})

    for kind in sorted(SESSION_ROOTS):
        with ExitStack() as stack:
            try:
                directory = stack.enter_context(_directory(codex_home / kind, noatime=True))
            except OSError as exc:
                code = "unsafe_entry" if exc.errno in {errno.ELOOP, errno.ENOTDIR} else "source_unavailable"
                issue(kind, None, code)
                continue
            walk(directory, kind)
    return {
        "schema_id": SCHEMA_ID, "schema_version": 1, "codex_home": str(codex_home),
        "files": sorted(files, key=_locator), "issues": sorted(issues, key=_locator),
    }


def _locator(row: dict) -> tuple[str, str]:
    return row["source"], row["relative_path"] or ""


def _paths(codex_home: str | Path, archive: str | Path) -> tuple[Path, Path]:
    source, store = _absolute(codex_home), _absolute(archive)
    if source.is_relative_to(store) or store.is_relative_to(source):
        raise PreservationError("The archive and Codex home must be disjoint")
    return source, store


def inventory(codex_home: str | Path) -> dict:
    """Read source observations without creating any preservation files."""
    return _collect(_absolute(codex_home))


def capture(codex_home: str | Path, archive: str | Path) -> tuple[str, dict]:
    """Save stable observations without changing existing objects or manifests."""
    source, store = _paths(codex_home, archive)
    with _open_store(store, create=True) as (objects, manifests):
        manifest = _collect(source, objects)
        raw = _manifest_bytes(manifest)
        digest = hashlib.sha256(raw).hexdigest()
        name = f"{digest}.json"
        try:
            existing = _read_manifest(manifests, name)
        except FileNotFoundError:
            _publish(manifests, name, lambda stream: stream.write(raw))
            existing = _read_manifest(manifests, name)
        if existing != raw:
            raise PreservationError("Existing manifest checksum or bytes mismatch")
        os.fsync(manifests)
        return digest, manifest


def _read_manifest(directory: int, name: str) -> bytes:
    with _regular(directory, name) as stream:
        initial = _check_private(stream.fileno(), {0o400})
        raw = stream.read(initial.st_size)
        if len(raw) != initial.st_size or _stored_stamp(os.fstat(stream.fileno())) != _stored_stamp(initial):
            raise PreservationError("Stored manifest changed while reading")
        return raw


def _verified_observation(directory: int, digest: str) -> dict:
    with _regular(directory, digest) as stream:
        initial = _check_private(stream.fileno(), {0o400})
        observation = _scan(stream, initial.st_size)
        if digest != observation["sha256"] or _stored_stamp(os.fstat(stream.fileno())) != _stored_stamp(initial):
            raise PreservationError("Stored object checksum mismatch")
        return observation


def _validate_locators(rows: list, *, issues: bool = False) -> None:
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("source"), str):
            raise PreservationError("Invalid manifest source record")
        if row["source"] not in SESSION_ROOTS or "relative_path" not in row:
            raise PreservationError("Invalid manifest source root")
        relative = row["relative_path"]
        if not (issues and relative is None) and not _safe_relative(relative):
            raise PreservationError("Unsafe manifest relative path")
        if issues and (
            set(row) != {"source", "relative_path", "code"}
            or not isinstance(row["code"], str) or row["code"] not in ISSUE_CODES
        ):
            raise PreservationError("Invalid manifest issue")
    keys = [_locator(row) for row in rows]
    if keys != sorted(set(keys)):
        raise PreservationError("Unsorted or duplicate manifest source locators")


def _manifest_header(raw: bytes, digest: str) -> dict:
    if hashlib.sha256(raw).hexdigest() != digest:
        raise PreservationError("Stored manifest checksum mismatch")
    try:
        manifest = _decode(raw)
    except (ValueError, RecursionError):
        raise PreservationError("Invalid manifest JSON") from None
    if (
        not isinstance(manifest, dict)
        or set(manifest) != {"schema_id", "schema_version", "codex_home", "files", "issues"}
        or manifest["schema_id"] != SCHEMA_ID
        or type(manifest["schema_version"]) is not int
        or manifest["schema_version"] != 1
        or not isinstance(manifest["codex_home"], str)
        or "\0" in manifest["codex_home"]
        or not Path(manifest["codex_home"]).is_absolute()
        or str(_absolute(manifest["codex_home"])) != manifest["codex_home"]
        or not isinstance(manifest["files"], list)
        or not isinstance(manifest["issues"], list)
        or raw != _manifest_bytes(manifest)
    ):
        raise PreservationError("Invalid or noncanonical manifest")
    _validate_locators(manifest["files"])
    _validate_locators(manifest["issues"], issues=True)
    if set(map(_locator, manifest["files"])) & set(map(_locator, manifest["issues"])):
        raise PreservationError("A manifest locator is both captured and rejected")
    return manifest


def _check_observations(manifest: dict, objects: dict[str, dict]) -> None:
    for row in manifest["files"]:
        sha256 = row.get("sha256")
        if not isinstance(sha256, str) or sha256 not in objects:
            raise PreservationError("Manifest references a missing or invalid object")
        expected = {
            "source": row["source"], "relative_path": row["relative_path"],
            "capture_class": SESSION_ROOTS[row["source"]], **objects[sha256],
        }
        if (
            not row["relative_path"].endswith(".jsonl")
            or _manifest_bytes(row) != _manifest_bytes(expected)
        ):
            raise PreservationError("Manifest observation does not match preserved content")


class VerifiedPreservation:
    """Reader restricted to objects referenced by one verified manifest."""

    def __init__(self, manifest: dict, directory: int, observations: dict[str, dict]):
        self.manifest = manifest
        self._directory = directory
        self._observations = observations

    def read_object(self, digest: str) -> bytes:
        if digest not in self._observations:
            raise PreservationError("Object is outside the pinned manifest")
        size = self._observations[digest]["byte_length"]
        with _regular(self._directory, digest) as stream:
            initial = _check_private(stream.fileno(), {0o400})
            raw = stream.read(size + 1)
            if (
                len(raw) != size
                or hashlib.sha256(raw).hexdigest() != digest
                or _stored_stamp(os.fstat(stream.fileno())) != _stored_stamp(initial)
            ):
                raise PreservationError("Pinned object changed after verification")
        return raw


@contextmanager
def open_verified_manifest(archive: str | Path, digest: str) -> Iterator[VerifiedPreservation]:
    """Verify the exact pinned manifest and its objects before yielding a reader."""
    if not DIGEST.fullmatch(digest):
        raise PreservationError("Invalid expected manifest checksum")
    with _open_store(_absolute(archive), create=False) as (objects, manifests):
        manifest = _manifest_header(_read_manifest(manifests, f"{digest}.json"), digest)
        observations = {}
        for row in manifest["files"]:
            sha256 = row.get("sha256")
            if not isinstance(sha256, str) or not DIGEST.fullmatch(sha256):
                raise PreservationError("Invalid object checksum in pinned manifest")
            if sha256 not in observations:
                observations[sha256] = _verified_observation(objects, sha256)
        _check_observations(manifest, observations)
        yield VerifiedPreservation(manifest, objects, observations)


def _store_files(directory: int, pattern: re.Pattern) -> tuple[list[str], int]:
    files = []
    pending = 0
    for name in sorted(os.listdir(directory)):
        if INCOMING.fullmatch(name):
            try:
                with _regular(directory, name) as stream:
                    _check_private(stream.fileno(), {0o400, 0o600})
            except FileNotFoundError:
                continue
            pending += 1
        elif pattern.fullmatch(name):
            files.append(name)
        else:
            raise PreservationError("Unexpected preservation store entry")
    return files, pending


def verify(archive: str | Path, *, expected_manifest: str | None = None) -> dict:
    """Check all manifests and objects, including unreferenced objects, offline."""
    if expected_manifest is not None and not DIGEST.fullmatch(expected_manifest):
        raise PreservationError("Invalid expected manifest checksum")
    with _open_store(_absolute(archive), create=False) as (objects, manifests):
        # List manifests first. Objects are published durably before a manifest.
        manifest_names, pending_manifests = _store_files(
            manifests, re.compile(r"[0-9a-f]{64}\.json")
        )
        if not manifest_names:
            raise PreservationError("No preservation manifests to verify")
        if expected_manifest is not None and f"{expected_manifest}.json" not in manifest_names:
            raise PreservationError("Expected preservation manifest is missing")
        object_names, pending_objects = _store_files(objects, DIGEST)
        observations = {digest: _verified_observation(objects, digest) for digest in object_names}
        summaries = {}
        referenced = set()
        for name in manifest_names:
            digest = name.removesuffix(".json")
            manifest = _manifest_header(_read_manifest(manifests, name), digest)
            _check_observations(manifest, observations)
            summaries[digest] = summarize(manifest)
            referenced.update(row["sha256"] for row in manifest["files"])
    return {
        "verified": True, "manifest_count": len(summaries), "manifests": summaries,
        "object_count": len(observations),
        "object_bytes": sum(row["byte_length"] for row in observations.values()),
        "unreferenced_object_count": len(observations.keys() - referenced),
        "pending_file_count": pending_objects + pending_manifests,
    }


def summarize(manifest: dict) -> dict:
    files = manifest["files"]
    digests = Counter(row["sha256"] for row in files)
    by_source = {}
    for kind in SESSION_ROOTS:
        rows = [row for row in files if row["source"] == kind]
        by_source[kind] = {
            "files": len(rows), "bytes": sum(row["byte_length"] for row in rows),
            "lines": sum(row["line_count"] for row in rows),
            "malformed_lines": sum(row["malformed_line_count"] for row in rows),
            "metadata_records": sum(len(row["session_metadata"]) for row in rows),
            "files_with_multiple_metadata": sum(len(row["session_metadata"]) > 1 for row in rows),
            "files_without_metadata": sum(not row["session_metadata"] for row in rows),
            "files_with_unterminated_tail": sum(row["ends_with_newline"] is False for row in rows),
        }
    metadata = [record["identifiers"] for row in files for record in row["session_metadata"]]
    primary_ids = {record.get("id") or record.get("session_id") for record in metadata} - {None}
    return {
        "by_source": by_source,
        "issues": dict(Counter(issue["code"] for issue in manifest["issues"])),
        "unique_objects": len(digests),
        "duplicate_content_groups": sum(count > 1 for count in digests.values()),
        "duplicate_content_copies": len(files) - len(digests),
        "distinct_primary_session_ids": len(primary_ids),
        "metadata_id_disagreements": sum(
            "id" in record and "session_id" in record and record["id"] != record["session_id"]
            for record in metadata
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("inventory", "capture", "verify"):
        subparser = commands.add_parser(command)
        if command != "verify":
            subparser.add_argument("--codex-home", default="~/.codex")
        if command != "inventory":
            subparser.add_argument("--archive", required=True)
        if command == "verify":
            subparser.add_argument("--expect-manifest")
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            result = verify(args.archive, expected_manifest=args.expect_manifest)
            print(json.dumps(result, sort_keys=True))
            return 0
        if args.command == "capture":
            digest, manifest = capture(args.codex_home, args.archive)
            result = {"manifest_sha256": digest, **summarize(manifest)}
        else:
            manifest = inventory(args.codex_home)
            result = summarize(manifest)
        print(json.dumps(result, sort_keys=True))
        return int(bool(manifest["issues"]))
    except (OSError, PreservationError) as exc:
        message = exc.strerror if isinstance(exc, OSError) else str(exc)
        print(f"{args.command}: {message}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
