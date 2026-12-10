"""Serialized execution identity and replay tests."""

from copy import deepcopy

import pytest

from cics.semantic_candidates import canonical_digest
from cics.semantic_execution import (
    execute_prepared_inference,
)
from cics.semantic_execution_records import (
    ExecutionRecordError,
    build_execution_record,
    decode_execution_record,
    encode_execution_record,
    replay_execution_record,
    verify_execution_record,
)
from cics.semantic_token_budget import TokenLimits

from test_semantic_execution import execution_inputs
from test_semantic_prepared_validation import prepared_inputs
from test_semantic_selection_integration import arguments


@pytest.fixture
def record(execution_inputs):
    result = execute_prepared_inference(
        **execution_inputs
    )

    return build_execution_record(
        execution_inputs["original_request"],
        result,
    )


def reseal(record):
    execution = record["execution"]
    receipt = execution["receipt"]

    for component, field in (
        ("prepared", "preparation_digest"),
        ("output", "output_digest"),
        ("batch", "batch_digest"),
        ("validation", "validation_digest"),
    ):
        value = execution[component]

        receipt[field] = (
            canonical_digest(value)
            if value is not None else None
        )

    record["receipt_digest"] = canonical_digest(
        receipt
    )

    return canonical_digest(record)


def test_valid_record(record):
    assert verify_execution_record(record) == (
        canonical_digest(record)
    )


def test_canonical_roundtrip(record):
    payload = encode_execution_record(record)

    assert decode_execution_record(payload) == record


def test_expected_digest(record):
    payload = encode_execution_record(record)

    assert decode_execution_record(
        payload,
        expected_digest=canonical_digest(record),
    ) == record


def test_wrong_digest(record):
    with pytest.raises(ExecutionRecordError):
        decode_execution_record(
            encode_execution_record(record),
            expected_digest="invalid",
        )


def test_byte_limit(record):
    with pytest.raises(ExecutionRecordError):
        decode_execution_record(
            encode_execution_record(record),
            max_bytes=10,
        )


@pytest.mark.parametrize(
    "payload",
    [
        b'{"a":1,"a":2}',
        b'{"a":NaN}',
        b'\xff',
        b'{"invalid":',
    ],
)
def test_invalid_encoding(payload):
    with pytest.raises(ExecutionRecordError):
        decode_execution_record(payload)


def test_noncanonical_encoding(record):
    with pytest.raises(ExecutionRecordError):
        decode_execution_record(
            encode_execution_record(record) + b"\n"
        )


def test_verification_does_not_mutate(record):
    original = deepcopy(record)

    verify_execution_record(record)

    assert record == original


@pytest.mark.parametrize(
    "component",
    ["prepared", "output", "batch", "validation"],
)
def test_modified_component(record, component):
    record["execution"][component] = None

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record)


def test_resealed_original_question(record):
    record["original_request"]["question"] = "modified"

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_resealed_omission_inventory(record):
    record["execution"]["prepared"]["budget"][
        "omitted_handles"
    ] = []

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_resealed_token_overflow(record):
    record["execution"]["prepared"]["budget"][
        "measurement"
    ]["prompt_tokens"] = 1000000

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_resealed_prompt_reconstruction(record):
    execution = record["execution"]
    budget = execution["prepared"]["budget"]

    budget["prompt"] = "modified prompt"

    digest = canonical_digest(budget["prompt"])

    budget["measurement"]["prompt_digest"] = digest
    execution["receipt"]["prompt_digest"] = digest

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_resealed_output_mismatch(record):
    record["execution"]["output"] = "{}"

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_resealed_admission_mismatch(record):
    record["execution"]["validation"]["admission"][
        "request_digest"
    ] = "invalid"

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_invalid_state(record):
    record["execution"]["receipt"]["status"] = (
        "backend_failure"
    )

    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, reseal(record))


def test_preparation_failure_record(execution_inputs):
    execution_inputs["limits"] = TokenLimits(
        100, 10, 0
    )

    result = execute_prepared_inference(
        **execution_inputs
    )

    record = build_execution_record(
        execution_inputs["original_request"],
        result,
    )

    assert decode_execution_record(
        encode_execution_record(record)
    ) == record


def test_independent_replay(record, execution_inputs):
    inputs = {
        key: execution_inputs[key]
        for key in (
            "original_request",
            "counter",
            "chunks",
            "messages",
        )
    }

    result = replay_execution_record(
        decode_execution_record(
            encode_execution_record(record)
        ),
        **inputs,
    )

    assert build_execution_record(
        inputs["original_request"], result,
    ) == record


def test_replay_detects_false_token_count(
    record, execution_inputs,
):
    measurement = (
        record["execution"]["prepared"]["budget"]
        ["measurement"]
    )

    measurement["prompt_tokens"] -= 1

    reseal(record)

    # Structural verification cannot independently
    # establish the tokenizer's actual measurement.
    verify_execution_record(record)

    inputs = {
        key: execution_inputs[key]
        for key in (
            "original_request",
            "counter",
            "chunks",
            "messages",
        )
    }

    with pytest.raises(ExecutionRecordError):
        replay_execution_record(record, **inputs)
