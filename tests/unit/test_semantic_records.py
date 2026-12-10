"""Persistent semantic evaluation record tests."""

import json
import os
from copy import deepcopy

import pytest

from cics.semantic_records import (
    EvaluationRecordStore,
    RecordIntegrityError,
    build_record,
    verify_record,
    verify_replay,
)
from cics.semantic_shadow import run_semantic_shadow
from test_semantic_shadow import inputs


@pytest.fixture
def store(tmp_path):
    return EvaluationRecordStore(
        tmp_path / "private-records"
    )


@pytest.fixture
def result(inputs):
    return run_semantic_shadow(**inputs)


def test_record_roundtrip(store, result):
    saved = store.save(result)

    assert verify_record(
        store.load(saved.digest)
    ) == saved.digest


def test_complete_baseline_preserved(store, result):
    saved = store.save(result)
    record = store.load(saved.digest)

    assert record["baseline"] == result.baseline


def test_private_directory(store):
    assert store.root.stat().st_mode & 0o777 == 0o700


def test_private_record_file(store, result):
    saved = store.save(result)

    assert saved.path.stat().st_mode & 0o777 == 0o600


def test_content_addressed_filename(store, result):
    saved = store.save(result)

    assert saved.path.name == f"{saved.digest}.json"


def test_duplicate_save_is_idempotent(store, result):
    first = store.save(result)
    second = store.save(result)

    assert first == second
    assert len(list(store.root.iterdir())) == 1


def test_reopen_store(store, result):
    saved = store.save(result)
    reopened = EvaluationRecordStore(store.root)

    assert reopened.load(saved.digest) == store.load(
        saved.digest
    )


def test_disk_replay(store, result, inputs):
    saved = store.save(result)

    inputs["adapter"] = store.recorded_adapter(
        saved.digest,
        expected_request_digest=result.request.digest,
    )

    replay = run_semantic_shadow(**inputs)

    assert verify_replay(
        store.load(saved.digest),
        replay,
    )


def test_replay_difference_rejected(
    store, result, inputs,
):
    saved = store.save(result)

    inputs["baseline_runner"] = lambda: {
        "label": "different",
    }

    replay = run_semantic_shadow(**inputs)

    with pytest.raises(
        RecordIntegrityError, match="Replay differs",
    ):
        verify_replay(
            store.load(saved.digest),
            replay,
        )


def test_modified_baseline_rejected(result):
    record = build_record(result)
    record["baseline"] = {"label": "different"}

    with pytest.raises(
        RecordIntegrityError, match="Baseline identity",
    ):
        verify_record(record)


def test_modified_receipt_rejected(result):
    record = build_record(result)
    record["shadow"]["receipt"]["status"] = "disabled"

    with pytest.raises(
        RecordIntegrityError, match="Receipt identity",
    ):
        verify_record(record)


def test_modified_context_rejected(result):
    record = build_record(result)
    record["shadow"]["context"]["added_chunk_ids"] = []

    with pytest.raises(
        RecordIntegrityError, match="context identity",
    ):
        verify_record(record)


def test_modified_validation_rejected(result):
    record = build_record(result)
    record["shadow"]["validation"]["findings"] = [
        {"invented": True}
    ]

    with pytest.raises(
        RecordIntegrityError, match="validation identity",
    ):
        verify_record(record)


def test_modified_batch_rejected(result):
    record = build_record(result)

    record["shadow"]["batch"]["candidates"][0][
        "proposition"
    ] = "Invented historical claim."

    with pytest.raises(RecordIntegrityError):
        verify_record(record)


def test_modified_disk_record_rejected(store, result):
    saved = store.save(result)

    record = store.load(saved.digest)
    record["baseline"] = {"label": "different"}

    saved.path.write_text(json.dumps(record))

    with pytest.raises(
        RecordIntegrityError, match="Record identity",
    ):
        store.load(saved.digest)


def test_corrupt_existing_record_not_overwritten(
    store, result,
):
    saved = store.save(result)
    saved.path.write_bytes(b"corrupted")

    with pytest.raises(RecordIntegrityError):
        store.save(result)

    assert saved.path.read_bytes() == b"corrupted"


def test_pending_files_removed_on_failure(
    store, result,
):
    saved = store.save(result)
    saved.path.write_bytes(b"corrupted")

    with pytest.raises(RecordIntegrityError):
        store.save(result)

    assert not list(store.root.glob(".pending-*"))


@pytest.mark.parametrize("identifier", [
    "../outside",
    "/tmp/outside",
    "invalid",
    "a" * 65,
])
def test_invalid_record_identifier(store, identifier):
    with pytest.raises(
        RecordIntegrityError, match="identifier",
    ):
        store.load(identifier)


def test_public_directory_rejected(tmp_path):
    root = tmp_path / "public"
    root.mkdir(mode=0o755)
    root.chmod(0o755)

    with pytest.raises(
        RecordIntegrityError, match="not private",
    ):
        EvaluationRecordStore(root)


def test_public_record_rejected(store, result):
    saved = store.save(result)
    saved.path.chmod(0o644)

    with pytest.raises(
        RecordIntegrityError, match="not private",
    ):
        store.load(saved.digest)


def test_symlink_record_rejected(store, result):
    saved = store.save(result)
    target = store.root / "target"

    saved.path.rename(target)
    saved.path.symlink_to(target)

    with pytest.raises(OSError):
        store.load(saved.digest)


def test_symlink_root_rejected(tmp_path):
    target = tmp_path / "target"
    target.mkdir(mode=0o700)

    root = tmp_path / "link"
    root.symlink_to(target, target_is_directory=True)

    with pytest.raises(
        RecordIntegrityError, match="real directory",
    ):
        EvaluationRecordStore(root)


def test_record_size_limit(tmp_path, result):
    store = EvaluationRecordStore(
        tmp_path / "limited",
        max_bytes=10,
    )

    with pytest.raises(
        RecordIntegrityError, match="byte limit",
    ):
        store.save(result)


def test_load_size_limit(store, result):
    saved = store.save(result)

    limited = EvaluationRecordStore(
        store.root,
        max_bytes=10,
    )

    with pytest.raises(
        RecordIntegrityError, match="byte limit",
    ):
        limited.load(saved.digest)


def test_noncanonical_record_rejected(store, result):
    saved = store.save(result)
    record = store.load(saved.digest)

    saved.path.write_text(
        json.dumps(record, indent=2)
    )

    with pytest.raises(
        RecordIntegrityError, match="Noncanonical",
    ):
        store.load(saved.digest)


def test_disabled_shadow_can_be_preserved(store, inputs):
    inputs["adapter"] = None

    result = run_semantic_shadow(**inputs)
    saved = store.save(result)

    assert store.load(saved.digest)["shadow"][
        "receipt"
    ]["status"] == "disabled"


def test_record_version_rejected(result):
    record = build_record(result)
    record["schema_version"] = "unknown"

    with pytest.raises(
        RecordIntegrityError, match="Unsupported",
    ):
        verify_record(record)


def test_wrong_request_replay_rejected(store, result):
    saved = store.save(result)

    with pytest.raises(ValueError):
        store.recorded_adapter(
            saved.digest,
            expected_request_digest="different",
        )


def test_record_digest_is_reproducible(result):
    first = build_record(result)
    second = deepcopy(first)

    assert verify_record(first) == verify_record(second)
