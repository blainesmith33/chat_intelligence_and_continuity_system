"""Validation must respect the actual model evidence boundary."""

import json
from dataclasses import replace

import pytest

from cics.semantic_candidates import (
    AbstentionReason,
    CandidateAbstention,
    CandidateBatch,
    canonical_digest,
)
from cics.semantic_codec import encode_candidate_batch
from cics.semantic_integration import (
    interpret_claims_with_shadow,
)
from cics.semantic_prompt import (
    PROMPT_VERSION_V1,
    canonical_json,
    prepare_inference,
    render_prompt,
    restrict_request,
)
from cics.semantic_prepared_validation import (
    validate_prepared_output,
)
from cics.semantic_selection import order_chunks
from cics.semantic_token_budget import TokenLimits
from cics.semantic_validation import verify_envelope

from test_semantic_selection_integration import arguments
from test_semantic_prompt import SyntheticCounter


BACKEND = "test.prepared-validation.v1"


@pytest.fixture
def prepared_inputs(arguments):
    arguments.pop("evidence_limits")

    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    original = result.request

    inventory = {
        chunk["chunk_id"]: chunk
        for chunk in arguments["indexed_chunks"]
    }

    chunks = tuple(
        inventory[identifier]
        for identifier in (
            result.context.selection.ordered_chunk_ids
        )
    )

    empty = restrict_request(original, ())

    capacity = len(
        render_prompt(
            empty,
            backend_id=BACKEND,
        )
    )

    counter = SyntheticCounter()

    prepared = prepare_inference(
        original,
        backend_id=BACKEND,
        counter=counter,
        limits=TokenLimits(
            capacity + 100,
            100,
            0,
        ),
    )

    assert original.evidence.spans
    assert not prepared.request.evidence.spans

    return {
        "prepared": prepared,
        "original_request": original,
        "counter": counter,
        "chunks": chunks,
        "messages": arguments["messages"],
    }


def make_batch(prepared):
    return CandidateBatch(
        request_digest=prepared.request.digest,
        backend_id=prepared.backend_id,
        abstentions=tuple(
            CandidateAbstention(
                reading.name,
                facet.name,
                AbstentionReason.CONTEXT_TRUNCATED,
                "Evidence omitted by token budget.",
            )
            for reading in prepared.request.readings
            for facet in reading.facets
        ),
    )


def test_valid_prepared_output(prepared_inputs):
    batch = make_batch(
        prepared_inputs["prepared"]
    )

    decoded, validation = validate_prepared_output(
        encode_candidate_batch(batch),
        **prepared_inputs,
    )

    assert decoded == batch
    assert not validation.findings


def test_original_request_identity_rejected(
    prepared_inputs,
):
    batch = make_batch(
        prepared_inputs["prepared"]
    )

    batch = replace(
        batch,
        request_digest=(
            prepared_inputs["original_request"].digest
        ),
    )

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


def test_wrong_backend_rejected(prepared_inputs):
    batch = make_batch(
        prepared_inputs["prepared"]
    )

    batch = replace(
        batch,
        backend_id="different.backend",
    )

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


def test_modified_prompt_rejected(prepared_inputs):
    prepared = prepared_inputs["prepared"]

    batch = make_batch(prepared)

    prepared_inputs["prepared"] = replace(
        prepared,
        budget=replace(
            prepared.budget,
            prompt="modified prompt",
        ),
    )

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


@pytest.mark.parametrize("version", [PROMPT_VERSION_V1, "cics.semantic-prompt.v9"])
def test_rehashed_prepared_version_tampering_rejected(prepared_inputs, version):
    prepared = prepared_inputs["prepared"]
    batch = make_batch(prepared)
    payload = json.loads(prepared.budget.prompt)
    payload["prompt_version"] = version
    prompt = canonical_json(payload)
    measurement = replace(
        prepared.budget.measurement, prompt_digest=canonical_digest(prompt),
    )
    prepared_inputs["prepared"] = replace(
        prepared, budget=replace(prepared.budget, prompt=prompt, measurement=measurement),
    )

    with pytest.raises(ValueError, match="(Unknown semantic prompt version|integrity mismatch)"):
        validate_prepared_output(encode_candidate_batch(batch), **prepared_inputs)


def test_modified_original_identity_rejected(
    prepared_inputs,
):
    prepared = prepared_inputs["prepared"]

    batch = make_batch(prepared)

    prepared_inputs["prepared"] = replace(
        prepared,
        original_request_digest="invalid",
    )

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


def test_modified_token_count_rejected(prepared_inputs):
    prepared = prepared_inputs["prepared"]

    batch = make_batch(prepared)

    measurement = replace(
        prepared.budget.measurement,
        prompt_tokens=0,
    )

    prepared_inputs["prepared"] = replace(
        prepared,
        budget=replace(
            prepared.budget,
            measurement=measurement,
        ),
    )

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


def test_missing_source_inventory_rejected(
    prepared_inputs,
):
    batch = make_batch(
        prepared_inputs["prepared"]
    )

    prepared_inputs["chunks"] = ()

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


def test_omitted_handles_cannot_resolve(
    prepared_inputs,
):
    original = prepared_inputs["original_request"]
    prepared = prepared_inputs["prepared"]

    for span in original.evidence.spans:
        with pytest.raises(ValueError):
            prepared.request.evidence.resolve(
                span.handle
            )


def test_restricted_request_requires_preparation(
    prepared_inputs,
):
    prepared = prepared_inputs["prepared"]

    with pytest.raises(ValueError):
        verify_envelope(
            prepared.request,
            chunks=prepared_inputs["chunks"],
            messages=prepared_inputs["messages"],
        )


def test_missing_counter_rejected(prepared_inputs):
    prepared = prepared_inputs["prepared"]

    with pytest.raises(ValueError):
        verify_envelope(
            prepared.request,
            chunks=prepared_inputs["chunks"],
            messages=prepared_inputs["messages"],
            original_request=(
                prepared_inputs["original_request"]
            ),
            prepared=prepared,
        )


def test_missing_original_request_rejected(
    prepared_inputs,
):
    prepared = prepared_inputs["prepared"]

    with pytest.raises(ValueError):
        verify_envelope(
            prepared.request,
            chunks=prepared_inputs["chunks"],
            messages=prepared_inputs["messages"],
            prepared=prepared,
            counter=prepared_inputs["counter"],
        )


def test_unprepared_original_remains_valid(
    prepared_inputs,
):
    original = prepared_inputs["original_request"]

    assert verify_envelope(
        original,
        chunks=prepared_inputs["chunks"],
        messages=prepared_inputs["messages"],
    ) == original.evidence


def test_output_byte_limit_enforced(prepared_inputs):
    batch = make_batch(
        prepared_inputs["prepared"]
    )

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            max_bytes=10,
            **prepared_inputs,
        )


def test_malformed_output_rejected(prepared_inputs):
    with pytest.raises(ValueError):
        validate_prepared_output(
            '{"invalid":',
            **prepared_inputs,
        )


def test_changed_counter_identity_rejected(
    prepared_inputs,
):
    class OtherCounter(SyntheticCounter):
        identity = "test.changed-counter.v1"

    batch = make_batch(
        prepared_inputs["prepared"]
    )

    prepared_inputs["counter"] = OtherCounter()

    with pytest.raises(ValueError):
        validate_prepared_output(
            encode_candidate_batch(batch),
            **prepared_inputs,
        )


def test_missing_facet_coverage_detected(
    prepared_inputs,
):
    prepared = prepared_inputs["prepared"]

    batch = CandidateBatch(
        request_digest=prepared.request.digest,
        backend_id=prepared.backend_id,
    )

    _, validation = validate_prepared_output(
        encode_candidate_batch(batch),
        **prepared_inputs,
    )

    assert any(
        finding.blocking
        for finding in validation.findings
    )
