"""Regression tests for isolated semantic shadow execution."""

import json
from dataclasses import replace

import pytest

from cics.claim_interpreter import ClaimFacet, ClaimReading
from cics.claim_language import ClaimKind
from cics.semantic_candidates import (
    AbstentionReason,
    AssertionMode,
    CandidateAbstention,
    CandidateBatch,
    Polarity,
    SemanticCandidate,
    StubSemanticAdapter,
)
from cics.semantic_shadow import (
    RecordedSemanticAdapter,
    ShadowStatus,
    run_semantic_shadow,
    serialize_shadow_record,
)
from test_claim_interpreter import conversation


class EvidenceAwareStub:
    def propose(self, request):
        span = request.evidence.spans[0]

        candidate = SemanticCandidate(
            reading="project",
            facet="export",
            kind=ClaimKind.AUTHORIZATION,
            proposition="The export was authorized.",
            polarity=Polarity.POSITIVE,
            actor="user",
            scope="export",
            assertion_mode=AssertionMode.DIRECT,
            assertion_handle=span.handle,
            supporting_handles=(span.handle,),
        )

        return CandidateBatch(
            request_digest=request.digest,
            backend_id="controlled-shadow-stub",
            candidates=(candidate,),
        )


class BrokenAdapter:
    def propose(self, request):
        raise RuntimeError("Controlled backend failure")


class InvalidAdapter:
    def propose(self, request):
        return {"invalid": True}


class MismatchedAdapter:
    def propose(self, request):
        return CandidateBatch(
            request_digest="different-request",
            backend_id="mismatched",
        )


@pytest.fixture
def inputs():
    messages, chunks = conversation([
        ("assistant", "Shall I prepare the export?"),
        ("user", "I authorize the export."),
    ])

    baseline = {
        "label": "supported",
        "value": "yes",
    }

    return {
        "baseline_runner": lambda: baseline,
        "question": "Was the export authorized?",
        "readings": (
            ClaimReading("project", (
                ClaimFacet(
                    "export",
                    ("export",),
                    ClaimKind.AUTHORIZATION,
                ),
            )),
        ),
        "retrieved_chunks": chunks[-1:],
        "indexed_chunks": chunks,
        "messages": messages,
        "adapter": EvidenceAwareStub(),
    }


def test_successful_shadow_execution(inputs):
    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.COMPLETED
    assert result.validation.reviewable
    assert result.effective_result == {
        "label": "supported",
        "value": "yes",
    }


def test_baseline_identity_preserved(inputs):
    baseline = inputs["baseline_runner"]()

    result = run_semantic_shadow(**inputs)

    assert result.effective_result is baseline


def test_baseline_runs_exactly_once(inputs):
    calls = []

    def baseline():
        calls.append(True)
        return {"label": "unsupported"}

    inputs["baseline_runner"] = baseline

    result = run_semantic_shadow(**inputs)

    assert len(calls) == 1
    assert result.effective_result["label"] == "unsupported"


def test_baseline_failure_is_not_hidden(inputs):
    def baseline():
        raise RuntimeError("Baseline failed")

    inputs["baseline_runner"] = baseline

    with pytest.raises(RuntimeError, match="Baseline failed"):
        run_semantic_shadow(**inputs)


def test_disabled_shadow_preserves_baseline(inputs):
    inputs["adapter"] = None

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.DISABLED
    assert result.context is None
    assert result.batch is None
    assert result.effective_result["label"] == "supported"


def test_disabled_shadow_does_not_read_context(inputs):
    inputs["adapter"] = None
    inputs["indexed_chunks"] = None

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.DISABLED


def test_backend_failure_preserves_baseline(inputs):
    inputs["adapter"] = BrokenAdapter()

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.BACKEND_FAILURE
    assert result.receipt.failure_type == "RuntimeError"
    assert result.effective_result["label"] == "supported"
    assert result.validation is None


def test_invalid_backend_result_rejected(inputs):
    inputs["adapter"] = InvalidAdapter()

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.BACKEND_FAILURE
    assert result.receipt.failure_type == "TypeError"


def test_context_failure_preserves_baseline(inputs):
    inputs["indexed_chunks"] = []

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.CONTEXT_FAILURE
    assert result.effective_result["label"] == "supported"


def test_validation_failure_preserves_baseline(
    inputs, monkeypatch,
):
    def fail(*args, **kwargs):
        raise ValueError("Controlled validation failure")

    monkeypatch.setattr(
        "cics.semantic_shadow.validate_semantic_batch",
        fail,
    )

    result = run_semantic_shadow(**inputs)

    assert (
        result.receipt.status
        is ShadowStatus.VALIDATION_FAILURE
    )
    assert result.batch is not None
    assert result.effective_result["label"] == "supported"


def test_mismatched_batch_never_becomes_effective(inputs):
    inputs["adapter"] = MismatchedAdapter()

    result = run_semantic_shadow(**inputs)

    assert not result.validation.reviewable
    assert result.validation.findings
    assert result.effective_result["label"] == "supported"


def test_graph_expansion_is_connected(inputs):
    result = run_semantic_shadow(**inputs)

    assert result.context.ranked_chunk_ids == ("chat-c1",)
    assert result.context.added_chunk_ids == ("chat-c0",)
    assert len(result.request.evidence.spans) == 2


def test_receipt_binds_evidence_and_request(inputs):
    result = run_semantic_shadow(**inputs)

    assert (
        result.receipt.evidence_digest
        == result.request.evidence.digest
    )
    assert (
        result.receipt.request_digest
        == result.request.digest
    )
    assert (
        result.receipt.batch_digest
        == result.batch.digest
    )


def test_receipt_is_deterministic(inputs):
    first = run_semantic_shadow(**inputs)
    second = run_semantic_shadow(**inputs)

    assert first.receipt == second.receipt
    assert first.receipt.digest == second.receipt.digest


def test_recorded_adapter_reproduces_validation(inputs):
    original = run_semantic_shadow(**inputs)

    inputs["adapter"] = RecordedSemanticAdapter(
        original.batch,
    )

    replay = run_semantic_shadow(**inputs)

    assert replay.receipt == original.receipt
    assert replay.validation == original.validation


def test_recorded_adapter_rejects_changed_request(inputs):
    original = run_semantic_shadow(**inputs)

    inputs["adapter"] = RecordedSemanticAdapter(
        original.batch,
    )
    inputs["question"] = "Was the export completed?"

    replay = run_semantic_shadow(**inputs)

    assert replay.receipt.status is ShadowStatus.BACKEND_FAILURE


def test_serialized_record_is_reproducible(inputs):
    first = run_semantic_shadow(**inputs)
    second = run_semantic_shadow(**inputs)

    assert (
        serialize_shadow_record(first)
        == serialize_shadow_record(second)
    )


def test_serialized_record_contains_validation(inputs):
    result = run_semantic_shadow(**inputs)
    record = json.loads(serialize_shadow_record(result))

    assert record["receipt_digest"] == result.receipt.digest
    assert record["batch"]["candidates"]
    assert record["validation"]["admission"]["decisions"]


def test_explicit_abstention_preserves_baseline(inputs):
    inputs["adapter"] = StubSemanticAdapter(
        abstentions=(
            CandidateAbstention(
                reading="project",
                facet="export",
                reason=AbstentionReason.INSUFFICIENT_EVIDENCE,
                detail="Cannot establish the claim.",
            ),
        ),
    )

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.COMPLETED
    assert not result.validation.reviewable
    assert not result.validation.findings
    assert result.effective_result["label"] == "supported"


def test_generator_inputs_are_supported(inputs):
    inputs["indexed_chunks"] = iter(inputs["indexed_chunks"])
    inputs["retrieved_chunks"] = iter(inputs["retrieved_chunks"])

    result = run_semantic_shadow(**inputs)

    assert result.receipt.status is ShadowStatus.COMPLETED


def test_receipt_changes_with_baseline(inputs):
    first = run_semantic_shadow(**inputs)

    inputs["baseline_runner"] = lambda: {
        "label": "unsupported",
    }

    second = run_semantic_shadow(**inputs)

    assert (
        first.receipt.baseline_digest
        != second.receipt.baseline_digest
    )
    assert first.receipt.digest != second.receipt.digest


def test_backend_failure_record_omits_exception_text(inputs):
    result = run_semantic_shadow(
        **(inputs | {"adapter": BrokenAdapter()}),
    )

    record = serialize_shadow_record(result)

    assert "Controlled backend failure" not in record
    assert "RuntimeError" in record
