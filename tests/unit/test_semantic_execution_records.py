"""Serialized execution identity and replay tests."""

import json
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
from cics.semantic_prompt import (
    PROMPT_VERSION_V1,
    PROMPT_VERSION_V2,
    canonical_json,
    render_prompt_from_request_data,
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
    with pytest.raises(ExecutionRecordError):
        verify_execution_record(record, replace_prompt(record, "modified prompt"))


def replace_prompt(record, prompt):
    execution = record["execution"]
    budget = execution["prepared"]["budget"]
    budget["prompt"] = prompt
    digest = canonical_digest(prompt)
    budget["measurement"]["prompt_digest"] = digest
    execution["receipt"]["prompt_digest"] = digest
    return reseal(record)


@pytest.mark.parametrize("version", [PROMPT_VERSION_V1, "cics.semantic-prompt.v999"])
def test_resealed_prompt_version_label_rejected(record, version):
    prompt = json.loads(record["execution"]["prepared"]["budget"]["prompt"])
    prompt["prompt_version"] = version

    with pytest.raises(ExecutionRecordError, match="Canonical prompt reconstruction"):
        verify_execution_record(record, replace_prompt(record, canonical_json(prompt)))


def test_resealed_canonical_v1_prompt_under_v2_receipt_rejected(record):
    execution = record["execution"]
    receipt = execution["receipt"]
    prompt = render_prompt_from_request_data(
        execution["prepared"]["request"],
        request_digest=receipt["prepared_request_digest"],
        backend_id=receipt["backend_id"],
        prompt_version=PROMPT_VERSION_V1,
    )

    with pytest.raises(ExecutionRecordError, match="Canonical prompt reconstruction"):
        verify_execution_record(record, replace_prompt(record, prompt))


@pytest.mark.parametrize(
    ("schema", "error"),
    [
        ("cics.semantic-execution.v1", "Canonical prompt reconstruction"),
        ("cics.semantic-execution.v999", "Unknown execution receipt schema"),
    ],
)
def test_resealed_execution_receipt_version_rejected(record, schema, error):
    record["execution"]["receipt"]["schema_version"] = schema
    with pytest.raises(ExecutionRecordError, match=error):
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


@pytest.mark.parametrize(
    ("version", "receipt_schema"),
    [
        (PROMPT_VERSION_V1, "cics.semantic-execution.v1"),
        (PROMPT_VERSION_V2, "cics.semantic-execution.v2"),
    ],
)
def test_independent_replay(execution_inputs, version, receipt_schema):
    original = execute_prepared_inference(**execution_inputs, prompt_version=version)
    record = build_execution_record(execution_inputs["original_request"], original)
    assert original.prepared.prompt_version == version
    assert original.receipt.schema_version == receipt_schema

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


def test_unknown_prompt_version_rejected_before_backend(execution_inputs):
    with pytest.raises(ValueError, match="Unknown semantic prompt version"):
        execute_prepared_inference(
            **execution_inputs, prompt_version="cics.semantic-prompt.v999",
        )

    assert execution_inputs["backend"].calls == 0


def test_prompt_versions_have_distinct_execution_identities(execution_inputs):
    execution_inputs["limits"] = TokenLimits(20000, 100, 0)
    original = execution_inputs["original_request"]
    v1 = execute_prepared_inference(**execution_inputs, prompt_version=PROMPT_VERSION_V1)
    v2 = execute_prepared_inference(**execution_inputs, prompt_version=PROMPT_VERSION_V2)

    assert v1.prepared.request == v2.prepared.request
    assert v1.receipt.backend_id == v2.receipt.backend_id
    assert v1.output == v2.output
    assert v1.receipt.prompt_digest != v2.receipt.prompt_digest
    assert v1.receipt.preparation_digest != v2.receipt.preparation_digest
    assert v1.receipt.digest != v2.receipt.digest
    with pytest.raises(ExecutionRecordError, match="Execution record digest mismatch"):
        verify_execution_record(
            build_execution_record(original, v2),
            expected_digest=canonical_digest(build_execution_record(original, v1)),
        )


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
