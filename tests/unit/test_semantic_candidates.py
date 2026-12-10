"""Contract tests for untrusted semantic candidates."""

from dataclasses import FrozenInstanceError, replace

import pytest

from cics.claim_interpreter import ClaimFacet, ClaimReading
from cics.claim_language import ClaimKind
from cics.semantic_evidence import build_evidence_envelope
from cics.semantic_candidates import (
    AbstentionReason,
    AssertionMode,
    CandidateAbstention,
    CandidateBatch,
    CandidateRelation,
    Polarity,
    RelationKind,
    SemanticCandidate,
    SemanticRequest,
    StubSemanticAdapter,
)
from test_claim_interpreter import conversation


@pytest.fixture
def request_data():
    messages, chunks = conversation([
        ("user", "I authorize the archive export."),
        ("assistant", "The archive export is complete."),
    ])

    evidence = build_evidence_envelope(
        chunks, messages=messages,
    )

    readings = (
        ClaimReading("project", (
            ClaimFacet(
                "authorization",
                ("archive export",),
                ClaimKind.AUTHORIZATION,
            ),
        )),
    )

    return SemanticRequest(
        question="Was the archive export authorized?",
        readings=readings,
        evidence=evidence,
    )


@pytest.fixture
def candidate(request_data):
    handle = request_data.evidence.spans[0].handle

    return SemanticCandidate(
        reading="project",
        facet="authorization",
        kind=ClaimKind.AUTHORIZATION,
        proposition="The user authorized the archive export.",
        polarity=Polarity.POSITIVE,
        actor="user",
        scope="archive export",
        assertion_mode=AssertionMode.DIRECT,
        assertion_handle=handle,
        supporting_handles=(handle,),
    )


def test_candidate_identity_is_deterministic(candidate):
    assert candidate.candidate_id == replace(candidate).candidate_id


def test_candidate_identity_binds_polarity(candidate):
    negative = replace(candidate, polarity=Polarity.NEGATIVE)
    assert negative.candidate_id != candidate.candidate_id


def test_candidate_identity_binds_scope(candidate):
    assert replace(
        candidate, scope="different export",
    ).candidate_id != candidate.candidate_id


def test_candidate_is_immutable(candidate):
    with pytest.raises(FrozenInstanceError):
        candidate.actor = "assistant"


def test_assertion_must_be_supported(candidate):
    with pytest.raises(ValueError, match="Assertion handle"):
        replace(candidate, assertion_handle="unlisted")


def test_duplicate_handles_rejected(candidate):
    handle = candidate.assertion_handle

    with pytest.raises(ValueError, match="Duplicate"):
        replace(candidate, supporting_handles=(handle, handle))


def test_empty_handles_rejected(candidate):
    with pytest.raises(ValueError):
        replace(candidate, supporting_handles=())


def test_mutable_handle_collection_rejected(candidate):
    with pytest.raises(ValueError):
        replace(candidate, supporting_handles=[
            candidate.assertion_handle,
        ])


@pytest.mark.parametrize("field", [
    "reading", "facet", "proposition", "actor", "scope",
])
def test_empty_required_fields_rejected(candidate, field):
    with pytest.raises(ValueError):
        replace(candidate, **{field: " "})


def test_invalid_claim_kind_rejected(candidate):
    with pytest.raises(ValueError):
        replace(candidate, kind="unknown")


def test_invalid_polarity_rejected(candidate):
    with pytest.raises(ValueError):
        replace(candidate, polarity="probably")


def test_invalid_assertion_mode_rejected(candidate):
    with pytest.raises(ValueError):
        replace(candidate, assertion_mode="invented")


def test_qualification_changes_identity(candidate):
    qualified = replace(
        candidate, qualifications=("Local export only.",),
    )
    assert qualified.candidate_id != candidate.candidate_id


def test_relation_changes_identity(candidate):
    relation = CandidateRelation(
        kind=RelationKind.CORRECTION,
        earlier_candidate_id="candidate-earlier",
        supporting_handles=candidate.supporting_handles,
    )

    revised = replace(candidate, relation=relation)
    assert revised.candidate_id != candidate.candidate_id


def test_request_digest_binds_question(request_data):
    changed = replace(
        request_data,
        question="Was the export completed?",
    )
    assert changed.digest != request_data.digest


def test_request_digest_binds_evidence_order(request_data):
    messages, chunks = conversation([
        ("user", "I authorize the archive export."),
        ("assistant", "The archive export is complete."),
    ])

    reversed_evidence = build_evidence_envelope(
        reversed(chunks), messages=messages,
    )

    changed = replace(
        request_data, evidence=reversed_evidence,
    )

    assert changed.digest != request_data.digest


def test_stub_replays_identical_batch(request_data, candidate):
    adapter = StubSemanticAdapter(candidates=(candidate,))

    first = adapter.propose(request_data)
    second = adapter.propose(request_data)

    assert first == second
    assert first.digest == second.digest
    assert first.request_digest == request_data.digest


def test_duplicate_candidates_rejected(request_data, candidate):
    with pytest.raises(ValueError, match="Duplicate"):
        CandidateBatch(
            request_data.digest,
            "stub",
            (candidate, candidate),
        )


def test_unsupported_schema_rejected(request_data):
    with pytest.raises(ValueError, match="Unsupported"):
        CandidateBatch(
            request_data.digest,
            "stub",
            schema_version="unknown",
        )


def test_explicit_abstention(request_data):
    abstention = CandidateAbstention(
        reading="project",
        facet="authorization",
        reason=AbstentionReason.UNCERTAIN_ENTAILMENT,
        detail="Cannot establish the authorized action.",
    )

    batch = StubSemanticAdapter(
        abstentions=(abstention,),
    ).propose(request_data)

    assert not batch.candidates
    assert batch.abstentions == (abstention,)


def test_forged_handle_remains_untrusted(request_data, candidate):
    forged = replace(
        candidate,
        assertion_handle="forged",
        supporting_handles=("forged",),
    )

    batch = StubSemanticAdapter(
        candidates=(forged,),
    ).propose(request_data)

    # Structural validity is not semantic admission.
    assert batch.candidates == (forged,)

    with pytest.raises(ValueError):
        request_data.evidence.resolve("forged")


def test_drafted_assertion_remains_distinguishable(candidate):
    draft = replace(
        candidate, assertion_mode=AssertionMode.DRAFT,
    )

    assert draft.assertion_mode is AssertionMode.DRAFT
    assert draft.candidate_id != candidate.candidate_id


def test_empty_readings_rejected(request_data):
    with pytest.raises(ValueError):
        replace(request_data, readings=())


def test_duplicate_readings_rejected(request_data):
    with pytest.raises(ValueError):
        replace(
            request_data,
            readings=request_data.readings * 2,
        )
