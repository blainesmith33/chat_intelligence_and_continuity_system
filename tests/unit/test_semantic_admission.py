"""Adversarial tests for semantic candidate admission."""

from dataclasses import replace

import pytest

from cics.claim_interpreter import ClaimFacet, ClaimReading
from cics.claim_language import ClaimKind
from cics.semantic_admission import (
    AdmissionReason,
    AdmissionStatus,
    admit_candidates,
)
from cics.semantic_candidates import (
    AssertionMode,
    CandidateBatch,
    CandidateRelation,
    Polarity,
    RelationKind,
    SemanticCandidate,
    SemanticRequest,
    StubSemanticAdapter,
)
from cics.semantic_evidence import build_evidence_envelope
from test_claim_interpreter import conversation


def setup_case(
    turns,
    kind=ClaimKind.AUTHORIZATION,
    index=0,
    documents=(),
    section=None,
):
    messages, chunks = conversation(turns)

    evidence = build_evidence_envelope(
        chunks, messages=messages,
    )

    request = SemanticRequest(
        question="What is the status of the archive export?",
        readings=(
            ClaimReading(
                "project",
                (ClaimFacet("export", ("archive export",), kind),),
                documents=documents,
                section=section,
            ),
        ),
        evidence=evidence,
    )

    handle = evidence.spans[index].handle

    candidate = SemanticCandidate(
        reading="project",
        facet="export",
        kind=kind,
        proposition="The archive export was authorized.",
        polarity=Polarity.POSITIVE,
        actor=evidence.spans[index].role,
        scope="archive export",
        assertion_mode=AssertionMode.DIRECT,
        assertion_handle=handle,
        supporting_handles=(handle,),
    )

    return request, candidate


def evaluate(request, *candidates):
    batch = StubSemanticAdapter(
        candidates=candidates,
    ).propose(request)

    return admit_candidates(request, batch)


def test_valid_candidate_still_requires_semantic_review():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    report = evaluate(request, candidate)

    assert not report.rejected
    assert len(report.review_required) == 1
    assert report.decisions[0].reasons == (
        AdmissionReason.SEMANTIC_REVIEW_REQUIRED,
    )


def test_assistant_cannot_authorize():
    request, candidate = setup_case([
        ("assistant", "I authorize the archive export."),
    ])

    decision = evaluate(request, candidate).decisions[0]

    assert decision.status is AdmissionStatus.REJECTED
    assert decision.reasons == (
        AdmissionReason.INVALID_AUTHORITY,
    )


def test_forged_actor_cannot_override_source_role():
    request, candidate = setup_case([
        ("assistant", "I recommend exporting the archive."),
    ])

    candidate = replace(candidate, actor="user")

    assert evaluate(request, candidate).rejected


def test_invalid_authority_actor_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(candidate, actor="assistant")

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.ACTOR_MISMATCH,
    )


def test_fabricated_handle_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(
        candidate,
        assertion_handle="fabricated",
        supporting_handles=("fabricated",),
    )

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.UNKNOWN_HANDLE,
    )


def test_unknown_reading_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(candidate, reading="other")

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.UNKNOWN_READING,
    )


def test_unknown_facet_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(candidate, facet="other")

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.UNKNOWN_FACET,
    )


def test_claim_kind_mismatch_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(
        candidate, kind=ClaimKind.REPORTED_COMPLETION,
    )

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.CLAIM_KIND_MISMATCH,
    )


def test_document_scope_enforced():
    request, candidate = setup_case(
        [("user", "I authorize the archive export.")],
        documents=("different-document",),
    )

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.DOCUMENT_SCOPE_MISMATCH,
    )


def test_section_scope_enforced():
    request, candidate = setup_case(
        [("user", "I authorize the archive export.")],
        section="different-section",
    )

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.SECTION_SCOPE_MISMATCH,
    )


@pytest.mark.parametrize("mode", [
    AssertionMode.DRAFT,
    AssertionMode.QUOTED,
    AssertionMode.CONDITIONAL,
    AssertionMode.HYPOTHETICAL,
])
def test_non_assertive_completion_rejected(mode):
    request, candidate = setup_case(
        [("assistant", "The archive export is complete.")],
        kind=ClaimKind.REPORTED_COMPLETION,
    )

    candidate = replace(candidate, assertion_mode=mode)

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.NON_ASSERTIVE_SOURCE,
    )


@pytest.mark.parametrize("role", ["user", "assistant"])
def test_report_cannot_establish_verified_completion(role):
    request, candidate = setup_case(
        [(role, "The archive export was verified.")],
        kind=ClaimKind.VERIFIED_COMPLETION,
    )

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.INVALID_VERIFICATION_SOURCE,
    )


def test_tool_output_alone_does_not_establish_entailment():
    request, candidate = setup_case(
        [("tool", "Unrelated test passed.")],
        kind=ClaimKind.VERIFIED_COMPLETION,
    )

    report = evaluate(request, candidate)

    assert report.review_required
    assert not report.rejected


def test_unrelated_valid_citation_cannot_become_authoritative():
    request, candidate = setup_case([
        ("user", "I authorize deleting the test cache."),
    ])

    report = evaluate(request, candidate)

    assert report.review_required
    assert report.decisions[0].reasons == (
        AdmissionReason.SEMANTIC_REVIEW_REQUIRED,
    )


def test_uncertain_polarity_retained_for_review():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(
        candidate, polarity=Polarity.UNCERTAIN,
    )

    assert AdmissionReason.UNCERTAIN_POLARITY in (
        evaluate(request, candidate).review_required[0].reasons
    )


def test_request_digest_mismatch_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    batch = CandidateBatch(
        request_digest="different-request",
        backend_id="stub",
        candidates=(candidate,),
    )

    report = admit_candidates(request, batch)

    assert report.rejected[0].reasons == (
        AdmissionReason.REQUEST_MISMATCH,
    )


def test_unknown_relation_endpoint_rejected():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    candidate = replace(
        candidate,
        relation=CandidateRelation(
            kind=RelationKind.CORRECTION,
            earlier_candidate_id="missing",
            supporting_handles=candidate.supporting_handles,
        ),
    )

    assert evaluate(request, candidate).rejected[0].reasons == (
        AdmissionReason.UNRESOLVED_RELATION,
    )


def test_relation_requires_forward_source_order():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
        ("user", "I do not authorize the archive export."),
    ])

    later_handle = request.evidence.spans[1].handle

    later = replace(
        candidate,
        polarity=Polarity.NEGATIVE,
        assertion_handle=later_handle,
        supporting_handles=(later_handle,),
    )

    invalid = replace(
        candidate,
        relation=CandidateRelation(
            kind=RelationKind.CORRECTION,
            earlier_candidate_id=later.candidate_id,
            supporting_handles=(
                candidate.assertion_handle,
                later_handle,
            ),
        ),
    )

    report = evaluate(request, later, invalid)

    assert report.rejected[0].reasons == (
        AdmissionReason.INVALID_RELATION_ORDER,
    )


def test_forward_relation_still_requires_graph_review():
    request, earlier = setup_case([
        ("user", "I authorize the archive export."),
        ("user", "I do not authorize the archive export."),
    ])

    handle = request.evidence.spans[1].handle

    later = replace(
        earlier,
        polarity=Polarity.NEGATIVE,
        assertion_handle=handle,
        supporting_handles=(handle,),
        relation=CandidateRelation(
            kind=RelationKind.CORRECTION,
            earlier_candidate_id=earlier.candidate_id,
            supporting_handles=(
                earlier.assertion_handle,
                handle,
            ),
        ),
    )

    report = evaluate(request, earlier, later)

    assert not report.rejected
    assert AdmissionReason.GRAPH_REVIEW_REQUIRED in (
        report.decisions[1].reasons
    )


def test_empty_batch_is_valid():
    request, _ = setup_case([
        ("user", "I authorize the archive export."),
    ])

    report = evaluate(request)

    assert not report.decisions


def test_admission_is_reproducible():
    request, candidate = setup_case([
        ("user", "I authorize the archive export."),
    ])

    assert evaluate(request, candidate) == evaluate(
        request, candidate,
    )
