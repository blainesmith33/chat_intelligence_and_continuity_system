"""Independent semantic boundary regression tests."""

from dataclasses import replace

import pytest

from cics.claim_interpreter import ClaimFacet, ClaimReading
from cics.claim_language import ClaimKind
from cics.semantic_candidates import (
    AbstentionReason,
    AssertionMode,
    CandidateAbstention,
    CandidateRelation,
    Polarity,
    RelationKind,
    SemanticCandidate,
    SemanticRequest,
    StubSemanticAdapter,
)
from cics.semantic_evidence import build_evidence_envelope
from cics.semantic_validation import (
    ValidationReason,
    validate_semantic_batch,
)
from test_claim_interpreter import conversation


def setup(turns, kind=ClaimKind.AUTHORIZATION):
    messages, chunks = conversation(turns)

    request = SemanticRequest(
        question="What was established about the export?",
        readings=(
            ClaimReading("project", (
                ClaimFacet("export", ("export",), kind),
            )),
        ),
        evidence=build_evidence_envelope(
            chunks, messages=messages,
        ),
    )

    return request, messages, chunks


def candidate(request, index=0):
    span = request.evidence.spans[index]

    return SemanticCandidate(
        reading="project",
        facet="export",
        kind=request.readings[0].facets[0].kind,
        proposition="The export was authorized.",
        polarity=Polarity.POSITIVE,
        actor=span.role,
        scope="export",
        assertion_mode=AssertionMode.DIRECT,
        assertion_handle=span.handle,
        supporting_handles=(span.handle,),
    )


def evaluate(data, candidates=(), abstentions=()):
    request, messages, chunks = data

    batch = StubSemanticAdapter(
        candidates=candidates,
        abstentions=abstentions,
    ).propose(request)

    return validate_semantic_batch(
        request,
        batch,
        chunks=chunks,
        messages=messages,
    )


def reasons(report):
    return {finding.reason for finding in report.findings}


def test_valid_candidate_remains_reviewable():
    data = setup([("user", "I authorize the export.")])

    report = evaluate(data, (candidate(data[0]),))

    assert len(report.reviewable) == 1
    assert not report.findings


def test_forged_envelope_digest_rejected():
    request, messages, chunks = setup([
        ("user", "I authorize the export."),
    ])

    forged = replace(
        request,
        evidence=replace(
            request.evidence,
            digest="forged",
        ),
    )

    with pytest.raises(ValueError, match="integrity"):
        evaluate(
            (forged, messages, chunks),
            (candidate(forged),),
        )


def test_forged_evidence_role_rejected():
    request, messages, chunks = setup([
        ("assistant", "I authorize the export."),
    ])

    span = replace(
        request.evidence.spans[0],
        role="user",
    )

    forged = replace(
        request,
        evidence=replace(
            request.evidence,
            spans=(span,),
        ),
    )

    with pytest.raises(ValueError, match="integrity"):
        evaluate(
            (forged, messages, chunks),
            (candidate(forged),),
        )


def test_quoted_authorization_blocked():
    data = setup([
        ("user", "> I authorize the export."),
    ])

    report = evaluate(data, (candidate(data[0]),))

    assert ValidationReason.QUOTED_SOURCE in reasons(report)
    assert not report.reviewable


def test_fenced_authorization_blocked():
    data = setup([
        ("user", "```\nI authorize the export.\n```"),
    ])

    report = evaluate(data, (candidate(data[0]),))

    assert ValidationReason.CODE_SOURCE in reasons(report)
    assert not report.reviewable


def test_draft_indicator_independently_detected():
    data = setup([
        ("assistant", "Draft:\nThe export is complete."),
    ], ClaimKind.REPORTED_COMPLETION)

    report = evaluate(data, (candidate(data[0]),))

    assert ValidationReason.POSSIBLE_DRAFT in reasons(report)
    assert report.reviewable


def test_conditional_indicator_independently_detected():
    data = setup([
        ("assistant", "If successful, the export is complete."),
    ], ClaimKind.REPORTED_COMPLETION)

    report = evaluate(data, (candidate(data[0]),))

    assert ValidationReason.POSSIBLE_CONDITIONAL in reasons(report)


def test_internal_analysis_channel_blocked():
    request, messages, chunks = setup([
        ("assistant", "The export is complete."),
    ], ClaimKind.REPORTED_COMPLETION)

    messages["chat-m0"]["metadata"] = {
        "channel": "analysis",
    }

    report = evaluate(
        (request, messages, chunks),
        (candidate(request),),
    )

    assert ValidationReason.INTERNAL_SOURCE in reasons(report)
    assert not report.reviewable


def related(request, earlier, index=1):
    later = candidate(request, index)

    return replace(
        later,
        polarity=Polarity.NEGATIVE,
        relation=CandidateRelation(
            kind=RelationKind.CORRECTION,
            earlier_candidate_id=earlier.candidate_id,
            supporting_handles=(
                earlier.assertion_handle,
                later.assertion_handle,
            ),
        ),
    )


def test_valid_ancestor_relation_remains_reviewable():
    data = setup([
        ("user", "I authorize the export."),
        ("user", "I do not authorize the export."),
    ])

    earlier = candidate(data[0])
    later = related(data[0], earlier)

    report = evaluate(data, (earlier, later))

    assert len(report.reviewable) == 2


def test_sibling_correction_blocked():
    request, messages, chunks = setup([
        ("user", "We discussed the export."),
        ("user", "I authorize the export."),
        ("user", "I do not authorize the export."),
    ])

    messages["chat-m2"]["parent_message_id"] = "chat-m0"

    request = replace(
        request,
        evidence=build_evidence_envelope(
            chunks, messages=messages,
        ),
    )

    earlier = candidate(request, 1)
    later = related(request, earlier, 2)

    report = evaluate(
        (request, messages, chunks),
        (earlier, later),
    )

    assert ValidationReason.ALTERNATIVE_BRANCH in reasons(report)
    assert later.candidate_id in report.blocked_candidate_ids


def test_rejected_endpoint_propagates():
    data = setup([
        ("assistant", "I authorize the export."),
        ("user", "I do not authorize the export."),
    ])

    earlier = candidate(data[0])
    later = related(data[0], earlier)

    report = evaluate(data, (later, earlier))

    assert ValidationReason.REJECTED_ENDPOINT in reasons(report)
    assert not report.reviewable


def test_relation_requires_both_assertion_handles():
    data = setup([
        ("user", "I authorize the export."),
        ("user", "I do not authorize the export."),
    ])

    earlier = candidate(data[0])
    later = related(data[0], earlier)

    later = replace(
        later,
        relation=replace(
            later.relation,
            supporting_handles=(later.assertion_handle,),
        ),
    )

    report = evaluate(data, (earlier, later))

    assert (
        ValidationReason.INCOMPLETE_RELATION_EVIDENCE
        in reasons(report)
    )


def abstention(facet="export"):
    return CandidateAbstention(
        reading="project",
        facet=facet,
        reason=AbstentionReason.INSUFFICIENT_EVIDENCE,
        detail="Cannot establish the historical claim.",
    )


def test_valid_abstention_covers_facet():
    data = setup([("user", "We discussed the export.")])

    report = evaluate(data, abstentions=(abstention(),))

    assert not report.findings
    assert not report.reviewable


def test_missing_coverage_detected():
    data = setup([("user", "We discussed the export.")])

    assert ValidationReason.MISSING_FACET_COVERAGE in reasons(
        evaluate(data)
    )


def test_unknown_abstention_target():
    data = setup([("user", "We discussed the export.")])

    report = evaluate(
        data, abstentions=(abstention("unknown"),),
    )

    assert (
        ValidationReason.UNKNOWN_ABSTENTION_TARGET
        in reasons(report)
    )


def test_duplicate_abstention_detected():
    data = setup([("user", "We discussed the export.")])

    report = evaluate(
        data, abstentions=(abstention(), abstention()),
    )

    assert ValidationReason.DUPLICATE_ABSTENTION in reasons(report)


def test_conflicting_abstention_blocks_batch():
    data = setup([("user", "I authorize the export.")])

    report = evaluate(
        data,
        (candidate(data[0]),),
        (abstention(),),
    )

    assert (
        ValidationReason.CONFLICTING_ABSTENTION
        in reasons(report)
    )
    assert not report.reviewable


def test_validation_is_reproducible():
    data = setup([("user", "I authorize the export.")])
    candidates = (candidate(data[0]),)

    assert evaluate(data, candidates) == evaluate(
        data, candidates,
    )
