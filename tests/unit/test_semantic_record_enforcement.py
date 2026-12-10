"""Mandatory nested verification at the record boundary."""

import json

import pytest

from cics.semantic_candidates import canonical_digest
from cics.semantic_records import (
    EvaluationRecordStore,
    RecordIntegrityError,
    verify_record,
)
from test_semantic_record_integrity import record
from test_semantic_selection_integration import arguments


def reseal(record):
    """Recalculate outer digests without repairing nested data."""

    shadow = record["shadow"]
    receipt = shadow["receipt"]

    for component, field in (
        ("context", "expansion_digest"),
        ("validation", "validation_digest"),
    ):
        value = shadow[component]

        receipt[field] = (
            canonical_digest(value)
            if value is not None else None
        )

    shadow["receipt_digest"] = canonical_digest(
        receipt
    )

    return canonical_digest(record)


def test_valid_record_accepted(record):
    assert verify_record(record) == canonical_digest(
        record
    )


def test_resealed_request_tampering_rejected(record):
    record["shadow"]["request"][
        "question"
    ] = "Different question"

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_resealed_evidence_tampering_rejected(record):
    record["shadow"]["context"]["envelope"][
        "spans"
    ][0]["text"] = "Different evidence"

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_resealed_selection_tampering_rejected(record):
    record["shadow"]["context"]["selection"][
        "question_digest"
    ] = "invalid"

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_resealed_admission_tampering_rejected(record):
    record["shadow"]["validation"]["admission"][
        "request_digest"
    ] = "invalid"

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_resealed_receipt_schema_rejected(record):
    record["shadow"]["receipt"][
        "schema_version"
    ] = "unknown"

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


@pytest.mark.parametrize(
    "status",
    [
        "context_failure",
        "backend_failure",
        "validation_failure",
        "disabled",
    ],
)
def test_invalid_failure_payload_rejected(record, status):
    shadow = record["shadow"]

    shadow["receipt"]["status"] = status
    shadow["receipt"]["failure_type"] = "TestError"

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_record_store_rejects_resealed_tampering(
    record, tmp_path
):
    record["shadow"]["request"][
        "question"
    ] = "Different question"

    digest = reseal(record)

    root = tmp_path / "tampered"
    store = EvaluationRecordStore(root)

    path = root / f"{digest}.json"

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


def test_backend_failure_cannot_contain_batch(record):
    shadow = record["shadow"]

    shadow["receipt"]["status"] = "backend_failure"
    shadow["receipt"]["failure_type"] = "TestError"
    shadow["validation"] = None

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_context_failure_cannot_contain_batch(record):
    shadow = record["shadow"]

    shadow["receipt"]["status"] = "context_failure"
    shadow["receipt"]["failure_type"] = "TestError"
    shadow["validation"] = None

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)


def test_validation_failure_requires_batch(record):
    shadow = record["shadow"]

    shadow["receipt"]["status"] = "validation_failure"
    shadow["receipt"]["failure_type"] = "TestError"
    shadow["receipt"]["batch_digest"] = None
    shadow["receipt"]["backend_id"] = None
    shadow["validation"] = None
    shadow["batch"] = None

    digest = reseal(record)

    with pytest.raises(RecordIntegrityError):
        verify_record(record, digest)
