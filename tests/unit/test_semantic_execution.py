"""Prepared execution, adversarial output and replay tests."""

from dataclasses import replace

import pytest

from cics.semantic_candidates import (
    CandidateBatch,
    SemanticCandidate,
    Polarity,
    AssertionMode,
)
from cics.semantic_codec import encode_candidate_batch
from cics.semantic_execution import (
    ExecutionStatus,
    RecordedInferenceBackend,
    execute_prepared_inference,
    verify_execution_replay,
)
from cics.semantic_token_budget import TokenLimits

from test_semantic_prepared_validation import (
    BACKEND,
    prepared_inputs,
    make_batch,
)
from test_semantic_selection_integration import arguments


class AbstainingBackend:
    identity = BACKEND

    def __init__(self):
        self.calls = 0

    def generate(self, prepared):
        self.calls += 1

        return encode_candidate_batch(
            make_batch(prepared)
        )


@pytest.fixture
def execution_inputs(prepared_inputs):
    return {
        "original_request": (
            prepared_inputs["original_request"]
        ),
        "counter": prepared_inputs["counter"],
        "chunks": prepared_inputs["chunks"],
        "messages": prepared_inputs["messages"],
        "limits": (
            prepared_inputs["prepared"]
            .budget.measurement.limits
        ),
        "backend": AbstainingBackend(),
    }


def execute(inputs):
    return execute_prepared_inference(**inputs)


def test_completed_execution(execution_inputs):
    result = execute(execution_inputs)

    assert result.receipt.status is ExecutionStatus.COMPLETED
    assert result.batch is not None
    assert result.validation is not None
    assert not result.validation.findings


def test_backend_invoked_once(execution_inputs):
    execute(execution_inputs)

    assert execution_inputs["backend"].calls == 1


def test_original_identity_bound(execution_inputs):
    result = execute(execution_inputs)

    assert (
        result.receipt.original_request_digest
        == execution_inputs["original_request"].digest
    )


def test_prepared_identity_bound(execution_inputs):
    result = execute(execution_inputs)

    assert (
        result.receipt.prepared_request_digest
        == result.prepared.request.digest
    )


def test_batch_identity_bound(execution_inputs):
    result = execute(execution_inputs)

    assert result.receipt.batch_digest == result.batch.digest


def test_execution_reproducible(execution_inputs):
    first = execute(execution_inputs)
    second = execute(execution_inputs)

    assert first == second
    assert first.receipt.digest == second.receipt.digest


def test_recorded_execution_replay(execution_inputs):
    original = execute(execution_inputs)

    execution_inputs["backend"] = RecordedInferenceBackend(
        identity=original.receipt.backend_id,
        preparation_digest=(
            original.receipt.preparation_digest
        ),
        output=original.output,
    )

    replay = execute(execution_inputs)

    assert verify_execution_replay(
        original, replay
    ) == original


def test_wrong_recorded_preparation(execution_inputs):
    original = execute(execution_inputs)

    execution_inputs["backend"] = RecordedInferenceBackend(
        identity=original.receipt.backend_id,
        preparation_digest="invalid",
        output=original.output,
    )

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.BACKEND_FAILURE
    )


def test_modified_receipt_rejected(execution_inputs):
    original = execute(execution_inputs)

    modified = replace(
        original,
        receipt=replace(
            original.receipt,
            prompt_digest="invalid",
        ),
    )

    with pytest.raises(ValueError):
        verify_execution_replay(original, modified)


def test_preparation_failure_skips_backend(
    execution_inputs,
):
    execution_inputs["limits"] = TokenLimits(
        100, 10, 0
    )

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.PREPARATION_FAILURE
    )

    assert execution_inputs["backend"].calls == 0


def test_invalid_source_skips_backend(execution_inputs):
    execution_inputs["chunks"] = ()

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.PREPARATION_FAILURE
    )

    assert execution_inputs["backend"].calls == 0


def test_backend_exception(execution_inputs):
    class FailingBackend(AbstainingBackend):
        def generate(self, prepared):
            raise RuntimeError("Backend unavailable")

    execution_inputs["backend"] = FailingBackend()

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.BACKEND_FAILURE
    )

    assert result.receipt.failure_type == "RuntimeError"
    assert result.batch is None


@pytest.mark.parametrize(
    "output", [None, 42, {}, b"\xff"]
)
def test_invalid_backend_output(
    execution_inputs, output,
):
    class InvalidBackend(AbstainingBackend):
        def generate(self, prepared):
            return output

    execution_inputs["backend"] = InvalidBackend()

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.BACKEND_FAILURE
    )


def test_output_byte_limit(execution_inputs):
    execution_inputs["max_bytes"] = 10

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.BACKEND_FAILURE
    )

    assert result.output is None


def test_malformed_json(execution_inputs):
    class MalformedBackend(AbstainingBackend):
        def generate(self, prepared):
            return '{"invalid":'

    execution_inputs["backend"] = MalformedBackend()

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.VALIDATION_FAILURE
    )

    assert result.batch is None


def test_wrong_backend_identity(execution_inputs):
    class WrongBackend(AbstainingBackend):
        def generate(self, prepared):
            batch = replace(
                make_batch(prepared),
                backend_id="different.backend",
            )

            return encode_candidate_batch(batch)

    execution_inputs["backend"] = WrongBackend()

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.VALIDATION_FAILURE
    )


def test_backend_identity_change(execution_inputs):
    class ChangingBackend(AbstainingBackend):
        def generate(self, prepared):
            self.identity = "changed.backend"

            return encode_candidate_batch(
                make_batch(prepared)
            )

    execution_inputs["backend"] = ChangingBackend()

    result = execute(execution_inputs)

    assert (
        result.receipt.status
        is ExecutionStatus.BACKEND_FAILURE
    )


def test_missing_facet_is_blocked(execution_inputs):
    class EmptyBackend(AbstainingBackend):
        def generate(self, prepared):
            return encode_candidate_batch(
                CandidateBatch(
                    request_digest=prepared.request.digest,
                    backend_id=prepared.backend_id,
                )
            )

    execution_inputs["backend"] = EmptyBackend()

    result = execute(execution_inputs)

    assert result.receipt.status is ExecutionStatus.COMPLETED

    assert any(
        finding.blocking
        for finding in result.validation.findings
    )

    assert not result.validation.reviewable


def test_candidate_citing_omitted_evidence_rejected(
    execution_inputs,
):
    original = execution_inputs["original_request"]

    omitted = next(
        span for span in original.evidence.spans
        if span.role == "user"
    )

    class AdversarialBackend(AbstainingBackend):
        def generate(self, prepared):
            assert not prepared.request.evidence.spans

            reading = prepared.request.readings[0]
            facet = reading.facets[0]

            candidate = SemanticCandidate(
                reading=reading.name,
                facet=facet.name,
                kind=facet.kind,
                proposition="Archive export authorized.",
                polarity=Polarity.POSITIVE,
                actor="user",
                scope=omitted.document_id,
                assertion_mode=AssertionMode.DIRECT,
                assertion_handle=omitted.handle,
                supporting_handles=(omitted.handle,),
            )

            return encode_candidate_batch(
                CandidateBatch(
                    request_digest=prepared.request.digest,
                    backend_id=prepared.backend_id,
                    candidates=(candidate,),
                )
            )

    execution_inputs["backend"] = AdversarialBackend()

    result = execute(execution_inputs)

    assert result.receipt.status is ExecutionStatus.COMPLETED

    assert result.validation.admission.rejected
    assert not result.validation.reviewable


def test_utf8_backend_output(execution_inputs):
    class BytesBackend(AbstainingBackend):
        def generate(self, prepared):
            value = encode_candidate_batch(
                make_batch(prepared)
            )

            if isinstance(value, bytes):
                return value

            return value.encode("utf-8")

    execution_inputs["backend"] = BytesBackend()

    result = execute(execution_inputs)

    assert result.receipt.status is ExecutionStatus.COMPLETED
    assert isinstance(result.output, str)
