"""Private atomic prepared execution storage tests."""

import json
import stat

import pytest

from cics.semantic_candidates import canonical_digest
from cics.semantic_execution import (
    execute_prepared_inference,
)
from cics.semantic_execution_records import (
    build_execution_record,
    replay_execution_record,
)
from cics.semantic_execution_store import (
    ExecutionRecordStore,
)
from cics.semantic_records import (
    EvaluationRecordStore,
    RecordIntegrityError,
)

from test_semantic_execution import execution_inputs
from test_semantic_prepared_validation import prepared_inputs
from test_semantic_selection_integration import arguments


@pytest.fixture
def stored(execution_inputs, tmp_path):
    original = execution_inputs["original_request"]

    result = execute_prepared_inference(
        **execution_inputs
    )

    store = ExecutionRecordStore(
        tmp_path / "executions"
    )

    saved = store.save(original, result)

    return store, saved, original, result


def test_storage_roundtrip(stored):
    store, saved, original, result = stored

    assert store.load(saved.digest) == (
        build_execution_record(original, result)
    )


def test_content_address(stored):
    store, saved, original, result = stored

    assert saved.digest == canonical_digest(
        build_execution_record(original, result)
    )


def test_private_directory(stored):
    _, saved, _, _ = stored

    assert stat.S_IMODE(
        saved.path.parent.stat().st_mode
    ) == 0o700


def test_private_file(stored):
    _, saved, _, _ = stored

    assert stat.S_IMODE(
        saved.path.stat().st_mode
    ) == 0o600


def test_duplicate_save_is_idempotent(stored):
    store, saved, original, result = stored

    before = saved.path.stat()

    duplicate = store.save(original, result)

    after = saved.path.stat()

    assert duplicate.digest == saved.digest
    assert before.st_ino == after.st_ino
    assert before.st_mtime_ns == after.st_mtime_ns


def test_no_temporary_files(stored):
    _, saved, _, _ = stored

    assert list(saved.path.parent.iterdir()) == [
        saved.path
    ]


def test_modified_file_rejected(stored):
    store, saved, _, _ = stored

    saved.path.write_bytes(b"{}")

    with pytest.raises(RecordIntegrityError):
        store.load(saved.digest)


def test_public_file_rejected(stored):
    store, saved, _, _ = stored

    saved.path.chmod(0o644)

    with pytest.raises(RecordIntegrityError):
        store.load(saved.digest)


def test_symlink_rejected(stored, tmp_path):
    store, saved, _, _ = stored

    target = tmp_path / "target.json"

    saved.path.rename(target)
    saved.path.symlink_to(target)

    with pytest.raises(
        (RecordIntegrityError, OSError)
    ):
        store.load(saved.digest)


def test_legacy_store_rejects_execution_record(stored):
    _, saved, _, _ = stored

    legacy = EvaluationRecordStore(
        saved.path.parent
    )

    with pytest.raises(RecordIntegrityError):
        legacy.load(saved.digest)


def test_resealed_prompt_tampering_rejected(stored):
    store, saved, _, _ = stored

    record = store.load(saved.digest)

    execution = record["execution"]
    receipt = execution["receipt"]
    prepared = execution["prepared"]
    budget = prepared["budget"]

    budget["prompt"] = "tampered prompt"

    prompt_digest = canonical_digest(
        budget["prompt"]
    )

    budget["measurement"]["prompt_digest"] = (
        prompt_digest
    )

    receipt["prompt_digest"] = prompt_digest
    receipt["preparation_digest"] = (
        canonical_digest(prepared)
    )

    record["receipt_digest"] = (
        canonical_digest(receipt)
    )

    digest = canonical_digest(record)

    path = saved.path.parent / f"{digest}.json"

    path.write_bytes(
        json.dumps(
            record,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    )

    path.chmod(0o600)

    with pytest.raises(RecordIntegrityError):
        store.load(digest)


def test_storage_byte_limit(stored, tmp_path):
    _, _, original, result = stored

    store = ExecutionRecordStore(
        tmp_path / "limited",
        max_bytes=10,
    )

    with pytest.raises(RecordIntegrityError):
        store.save(original, result)


def test_durable_independent_replay(
    stored, execution_inputs,
):
    store, saved, original, result = stored

    replayed = replay_execution_record(
        store.load(saved.digest),
        original_request=original,
        counter=execution_inputs["counter"],
        chunks=execution_inputs["chunks"],
        messages=execution_inputs["messages"],
    )

    assert replayed == result


def test_legacy_adapter_interface_disabled(stored):
    store, saved, _, _ = stored

    with pytest.raises(NotImplementedError):
        store.recorded_adapter(saved.digest)
