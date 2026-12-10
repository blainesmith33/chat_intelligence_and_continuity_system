from dataclasses import replace

import pytest

from cics.evidence import Citation, EvidenceClaim, EvidenceStatus, assess_evidence


@pytest.fixture
def sources():
    messages = {
        "m1": {"document_id": "chat", "source_order": 2, "content": "Old value: Rust"},
        "m2": {"document_id": "chat", "source_order": 5, "content": "Correction: Java"},
        "m3": {"document_id": "elsewhere", "source_order": 12, "content": "Other value: Go"},
    }
    chunks = {
        f"c{i}": {
            "document_id": message["document_id"],
            "section": "engineering",
            "source_spans": [{
                "message_id": message_id, "start_offset": 2, "end_offset": len(message["content"]),
            }],
        }
        for i, (message_id, message) in enumerate(messages.items(), 1)
    }
    return {"chunks": chunks, "messages": messages}


ORIGINAL = EvidenceClaim("old", "reported", "checkout", "Rust", (Citation("c1", "m1", 11, 15),))
LATER = EvidenceClaim("later", "reported", "checkout", "Java", (Citation("c2", "m2", 12, 16),))


@pytest.mark.parametrize(
    ("requirements", "claims", "status"),
    [
        ({"reported": ("checkout",)}, (), EvidenceStatus.UNSUPPORTED),
        ({"reported": ("checkout", "count")}, (ORIGINAL,), EvidenceStatus.PARTIAL),
        ({"reported": ("checkout",)}, (ORIGINAL,), EvidenceStatus.SUPPORTED),
        ({"reported": ("checkout",)}, (ORIGINAL, LATER), EvidenceStatus.CONTRADICTORY),
        ({"reported": ("checkout",), "other": ("checkout",)}, (ORIGINAL,), EvidenceStatus.PARTIAL),
        ({"reported": ("checkout",), "other": ("checkout",)},
         (ORIGINAL, replace(LATER, reading="other")), EvidenceStatus.AMBIGUOUS),
    ],
)
def test_assesses_complete_partial_absent_conflicting_and_ambiguous_evidence(
    requirements, claims, status, sources,
):
    assert assess_evidence(requirements, claims, **sources).status == status


def test_explicit_later_correction_preserves_superseded_claim(sources):
    correction = replace(LATER, supersedes=(ORIGINAL.claim_id,))
    result = assess_evidence({"reported": ("checkout",)}, (correction, ORIGINAL), **sources)
    assert result.status == EvidenceStatus.SUPPORTED
    assert result.readings[0].claims == (correction,)
    assert result.superseded == (ORIGINAL,)


@pytest.mark.parametrize(
    "claim",
    [
        replace(ORIGINAL, citations=(Citation("c1", "m1", 1, 15),)),
        replace(ORIGINAL, citations=(Citation("c1", "m2", 12, 16),)),
        replace(ORIGINAL, citations=(Citation("missing", "m1", 11, 15),)),
        replace(ORIGINAL, citations=(Citation("c1", "m1", 11, 15), Citation("c3", "m3", 12, 15))),
    ],
)
def test_evidence_fails_closed_for_citations_outside_returned_source(claim, sources):
    with pytest.raises(ValueError, match="citation"):
        assess_evidence({"reported": ("checkout",)}, (claim,), **sources)


def test_rejects_backward_or_cross_conversation_revision(sources):
    backward = replace(ORIGINAL, supersedes=(LATER.claim_id,))
    external = EvidenceClaim("other", "reported", "checkout", "Go",
                             (Citation("c3", "m3", 12, 15),), (ORIGINAL.claim_id,))
    for claims in ((backward, LATER), (ORIGINAL, external)):
        with pytest.raises(ValueError, match="later evidence in the same conversation and section"):
            assess_evidence({"reported": ("checkout",)}, claims, **sources)
