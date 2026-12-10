"""Record the current deterministic interpreter independently of proposed target behavior."""

import json
from pathlib import Path

import pytest

from cics.claim_interpreter import ClaimFacet, ClaimKind, ClaimReading, interpret_claims
from cics.evidence import Citation, EvidenceClaim, assess_evidence
from test_claim_interpreter import conversation


CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures/claim_architecture_diagnostics.json").read_bytes()
)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_deterministic_baseline(case):
    messages, chunks = conversation(case["turns"])
    by_order = tuple(messages.values())
    if "parents" in case:
        for message, parent in zip(by_order, case["parents"], strict=True):
            message["parent_message_id"] = by_order[parent]["message_id"] if parent is not None else None
    if "sections" in case:
        for chunk, section in zip(chunks, case["sections"], strict=True):
            chunk["section"] = section
    selected = [chunks[i] for i in case.get("returned_turns", range(len(chunks)))]
    facets = tuple(
        ClaimFacet(name, (subject,), ClaimKind(kind), bool(choice and choice[0]))
        for name, subject, kind, *choice in case["facets"]
    )
    result = interpret_claims(
        (ClaimReading("project", facets),), selected, messages=messages, current=case.get("current", True),
    )
    claims = result.assessment.readings[0].claims
    baseline = case["baseline"]
    assert result.assessment.status == baseline["status"]
    assert [claim.value for claim in claims] == baseline.get("values", [])
    turns = {messages[c.message_id]["source_order"] for claim in claims for c in claim.citations}
    assert sorted(turns) == baseline.get("evidence_turns", [])
    candidates = {claim.claim_id: claim for claim in (*claims, *result.assessment.superseded)}
    positions = {key: messages[claim.assertion.message_id]["source_order"] for key, claim in candidates.items()}
    edges = sorted([positions[prior], positions[claim.claim_id]]
                   for claim in candidates.values() for prior in claim.supersedes)
    assert edges == baseline.get("supersession_turns", [])


def test_baseline_assessor_trusts_the_supplied_proposition():
    messages, chunks = conversation([("assistant", "Maybe archive the calibration reports.")])
    msg = next(iter(messages.values()))
    citation = Citation(chunks[0]["chunk_id"], msg["message_id"], 0, len(msg["content"]))
    proposition = EvidenceClaim("candidate", "project", "authorization", "yes", (citation,))

    result = assess_evidence(
        {"project": ("authorization",)}, (proposition,),
        chunks={chunks[0]["chunk_id"]: chunks[0]}, messages=messages,
    )

    # This baseline demonstrates coordinate validation without semantic or speaker validation.
    assert result.status == "supported"
