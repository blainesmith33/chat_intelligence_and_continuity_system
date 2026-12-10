"""Integration tests against the actual deterministic interpreter."""

import json

import pytest

from cics.claim_interpreter import (
    ClaimFacet,
    ClaimReading,
    interpret_claims,
)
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
from cics.semantic_codec import recover_recorded_batch
from cics.semantic_evidence import EvidenceLimits
from cics.semantic_integration import interpret_claims_with_shadow
from cics.semantic_shadow import (
    RecordedSemanticAdapter,
    ShadowStatus,
    serialize_shadow_record,
)
from test_claim_interpreter import conversation


class ControlledAdapter:
    def propose(self, request):
        span = request.evidence.spans[0]

        candidate = SemanticCandidate(
            reading="project",
            facet="export",
            kind=ClaimKind.AUTHORIZATION,
            proposition="The user authorized the export.",
            polarity=Polarity.POSITIVE,
            actor="user",
            scope="export",
            assertion_mode=AssertionMode.DIRECT,
            assertion_handle=span.handle,
            supporting_handles=(span.handle,),
        )

        return CandidateBatch(
            request_digest=request.digest,
            backend_id="integration-test",
            candidates=(candidate,),
        )


class FailingAdapter:
    def propose(self, request):
        raise RuntimeError("Controlled integration failure")


@pytest.fixture
def case():
    messages, chunks = conversation([
        ("assistant", "I recommend exporting the archive."),
        ("user", "I authorize the archive export."),
    ])

    readings = (
        ClaimReading("project", (
            ClaimFacet(
                "export",
                ("archive export",),
                ClaimKind.AUTHORIZATION,
            ),
        )),
    )

    return {
        "readings": readings,
        "retrieved_chunks": chunks[-1:],
        "question": "Was the archive export authorized?",
        "messages": messages,
        "indexed_chunks": chunks,
        "adapter": ControlledAdapter(),
    }


def expected_baseline(case):
    return interpret_claims(
        case["readings"],
        case["retrieved_chunks"],
        messages=case["messages"],
        current=case.get("current", True),
        graph_nodes=case.get("graph_nodes", ()),
    )


def test_actual_baseline_is_preserved(case):
    expected = expected_baseline(case)

    result = interpret_claims_with_shadow(**case)

    assert result.effective_result == expected
    assert result.receipt.status is ShadowStatus.COMPLETED


def test_actual_interpretation_serializes(case):
    result = interpret_claims_with_shadow(**case)

    record = json.loads(
        serialize_shadow_record(result)
    )

    assert record["receipt"]["baseline_digest"]
    assert record["receipt_digest"] == result.receipt.digest


def test_disabled_shadow_matches_actual_interpreter(case):
    case["adapter"] = None

    result = interpret_claims_with_shadow(**case)

    assert result.effective_result == expected_baseline(case)
    assert result.receipt.status is ShadowStatus.DISABLED


def test_disabled_shadow_ignores_index_inventory(case):
    case["adapter"] = None
    case["indexed_chunks"] = None

    result = interpret_claims_with_shadow(**case)

    assert result.receipt.status is ShadowStatus.DISABLED


def test_backend_failure_preserves_actual_baseline(case):
    case["adapter"] = FailingAdapter()

    result = interpret_claims_with_shadow(**case)

    assert result.receipt.status is ShadowStatus.BACKEND_FAILURE
    assert result.effective_result == expected_baseline(case)


def test_context_failure_preserves_actual_baseline(case):
    case["indexed_chunks"] = []

    result = interpret_claims_with_shadow(**case)

    assert result.receipt.status is ShadowStatus.CONTEXT_FAILURE
    assert result.effective_result == expected_baseline(case)


def test_actual_baseline_replay(case):
    original = interpret_claims_with_shadow(**case)

    recovered = recover_recorded_batch(
        serialize_shadow_record(original),
        expected_request_digest=original.request.digest,
    )

    case["adapter"] = RecordedSemanticAdapter(recovered)

    replay = interpret_claims_with_shadow(**case)

    assert replay.effective_result == original.effective_result
    assert replay.receipt == original.receipt
    assert replay.validation == original.validation


def test_actual_interpreter_current_mode_preserved(case):
    case["current"] = False

    result = interpret_claims_with_shadow(**case)

    assert result.effective_result == expected_baseline(case)


def test_graph_expansion_does_not_modify_baseline(case):
    expected = expected_baseline(case)

    result = interpret_claims_with_shadow(**case)

    assert result.context.added_chunk_ids == ("chat-c0",)
    assert result.effective_result == expected


def test_evidence_limit_does_not_modify_baseline(case):
    expected = expected_baseline(case)

    case["evidence_limits"] = EvidenceLimits(max_spans=1)

    result = interpret_claims_with_shadow(**case)

    assert result.context.envelope.truncated
    assert result.effective_result == expected


def test_abstention_does_not_modify_baseline(case):
    case["adapter"] = StubSemanticAdapter(
        abstentions=(
            CandidateAbstention(
                reading="project",
                facet="export",
                reason=AbstentionReason.UNCERTAIN_ENTAILMENT,
                detail="Independent interpretation unavailable.",
            ),
        ),
    )

    result = interpret_claims_with_shadow(**case)

    assert result.receipt.status is ShadowStatus.COMPLETED
    assert not result.validation.reviewable
    assert result.effective_result == expected_baseline(case)


def test_generator_inputs_preserve_baseline(case):
    expected = expected_baseline(case)

    case["readings"] = iter(case["readings"])
    case["retrieved_chunks"] = iter(case["retrieved_chunks"])
    case["indexed_chunks"] = iter(case["indexed_chunks"])

    result = interpret_claims_with_shadow(**case)

    assert result.effective_result == expected
    assert result.receipt.status is ShadowStatus.COMPLETED


def test_actual_interpreter_reproducibility(case):
    first = interpret_claims_with_shadow(**case)
    second = interpret_claims_with_shadow(**case)

    assert first.effective_result == second.effective_result
    assert first.receipt == second.receipt

    assert (
        serialize_shadow_record(first)
        == serialize_shadow_record(second)
    )


def test_shadow_does_not_mutate_canonical_inputs(case):
    from copy import deepcopy

    messages = deepcopy(case["messages"])
    chunks = deepcopy(case["indexed_chunks"])

    interpret_claims_with_shadow(**case)

    assert case["messages"] == messages
    assert case["indexed_chunks"] == chunks


def test_empty_retrieval_preserves_actual_baseline(case):
    case["retrieved_chunks"] = []
    case["adapter"] = StubSemanticAdapter(
        abstentions=(
            CandidateAbstention(
                reading="project",
                facet="export",
                reason=AbstentionReason.INSUFFICIENT_EVIDENCE,
                detail="No retrieved evidence.",
            ),
        ),
    )

    result = interpret_claims_with_shadow(**case)

    assert result.effective_result == expected_baseline(case)
    assert result.receipt.status is ShadowStatus.COMPLETED
    assert not result.request.evidence.spans
