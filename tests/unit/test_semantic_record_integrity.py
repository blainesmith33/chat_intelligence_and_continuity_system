"""Nested record integrity and tampering tests."""

from copy import deepcopy

import pytest

from cics.semantic_candidates import canonical_digest
from cics.semantic_integration import (
    interpret_claims_with_shadow,
)
from cics.semantic_record_integrity import (
    verify_nested_identities,
)
from cics.semantic_records import (
    EvaluationRecordStore,
)
from test_semantic_selection_integration import arguments


@pytest.fixture
def record(arguments, tmp_path):
    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    store = EvaluationRecordStore(
        tmp_path / "records"
    )

    saved = store.save(result)

    return store.load(saved.digest)


def test_valid_nested_record(record):
    assert verify_nested_identities(record)


def test_verification_does_not_mutate(record):
    original = deepcopy(record)

    verify_nested_identities(record)

    assert record == original


@pytest.mark.parametrize(
    "field",
    [
        "question",
        "readings",
    ],
)
def test_modified_request(record, field):
    record["shadow"]["request"][field] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_evidence_text(record):
    record["shadow"]["context"]["envelope"][
        "spans"
    ][0]["text"] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_evidence_digest(record):
    record["shadow"]["context"]["envelope"][
        "digest"
    ] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_selection_question(record):
    record["shadow"]["context"]["selection"][
        "question_digest"
    ] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_selection_inventory(record):
    record["shadow"]["context"]["selection"][
        "input_chunk_ids"
    ] = []

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_selection_order(record):
    record["shadow"]["context"]["selection"][
        "ordered_chunk_ids"
    ] = ["unknown"]

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_selection_strategy(record):
    record["shadow"]["context"]["selection"][
        "strategy"
    ] = "unknown"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_batch_request(record):
    record["shadow"]["batch"][
        "request_digest"
    ] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_batch_backend(record):
    record["shadow"]["batch"][
        "backend_id"
    ] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_admission_request(record):
    record["shadow"]["validation"]["admission"][
        "request_digest"
    ] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_modified_admission_batch(record):
    record["shadow"]["validation"]["admission"][
        "batch_digest"
    ] = "modified"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_missing_completed_validation(record):
    record["shadow"]["validation"] = None

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_unknown_status(record):
    record["shadow"]["receipt"]["status"] = "unknown"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_completed_failure_identity(record):
    record["shadow"]["receipt"][
        "failure_type"
    ] = "UnexpectedError"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_disabled_record_with_payload(record):
    record["shadow"]["receipt"]["status"] = "disabled"

    with pytest.raises(ValueError):
        verify_nested_identities(record)


def test_recomputed_outer_context_digest(record):
    context = record["shadow"]["context"]

    context["selection"]["question_digest"] = "modified"

    record["shadow"]["receipt"]["expansion_digest"] = (
        canonical_digest(context)
    )

    with pytest.raises(ValueError):
        verify_nested_identities(record)
