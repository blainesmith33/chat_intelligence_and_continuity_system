import json
from pathlib import Path

import pytest

from cics.claim_interpreter import ClaimFacet, ClaimKind, ClaimReading, interpret_claims
from cics.provenance import blake3_hex


def conversation(turns, *, document="chat", section="project", split=None):
    messages, chunks = {}, []
    for order, (role, content) in enumerate(turns):
        message_id = f"{document}-m{order}"
        messages[message_id] = {
            "message_id": message_id, "role": role, "content": content,
            "content_type": "execution_output" if role == "tool" else "text",
            "content_hash": blake3_hex(content.encode()),
            "document_id": document, "source_order": order,
            "parent_message_id": f"{document}-m{order-1}" if order else None,
            "source_locator": {"locator_type": "fixture", "value": message_id},
        }
        boundaries = (0, split, len(content)) if split and order == 0 else (0, len(content))
        for start, end in zip(boundaries, boundaries[1:]):
            chunks.append({
                "chunk_id": f"{document}-c{len(chunks)}", "document_id": document,
                "section": section, "language": "prose", "chunk_ordinal": len(chunks),
                "content": content[start:end], "content_hash": blake3_hex(content[start:end].encode()),
                "source_spans": [{"message_id": message_id, "start_offset": start, "end_offset": end}],
            })
    return messages, chunks


_DEVELOPMENT = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures/claim_interpretation_development.json").read_bytes()
)


@pytest.mark.parametrize("case", _DEVELOPMENT, ids=[case["id"] for case in _DEVELOPMENT])
def test_development_interpretation(case):
    messages, chunks = conversation(case["turns"])
    facets = tuple(
        ClaimFacet(name, (subject,), ClaimKind(kind), bool(choice and choice[0]))
        for name, subject, kind, *choice in case["facets"]
    )
    result = interpret_claims((ClaimReading("project", facets),), chunks, messages=messages)
    assert result.assessment.status == case["status"]
    assert [observation.kind for observation in result.observations] == case["observed"]


def test_exact_alternate_citations_and_split_unicode_source():
    turns = [("user", "I authorize the café export."), ("user", "We approve the café export.")]
    messages, chunks = conversation(turns, split=20)
    facet = ClaimFacet("export", ("café export",), ClaimKind.AUTHORIZATION)
    reading = ClaimReading("project", (facet,))
    complete = interpret_claims((reading,), (*chunks, chunks[0]), messages=messages)
    assert len(complete.assessment.readings[0].claims) == 2
    assert len(complete.assessment.readings[0].claims[0].citations) == 2
    first, = [c for c in complete.observations if c.claim_id == "claim-1"]
    assert "".join(p.text for p in first.passages) == turns[0][1]
    assert all(p.role == "user" and p.source_locator[0] == "fixture" for p in first.passages)

    alternate = interpret_claims((reading,), chunks[-1:], messages=messages)
    assert alternate.assessment.status == "supported"
    clipped = interpret_claims((reading,), chunks[:1], messages=messages)
    assert clipped.assessment.status == "unsupported"


def test_separate_readings_remain_ambiguous():
    one_messages, one = conversation([("user", "I chose SQLite for the store.")], document="one")
    two_messages, two = conversation([("user", "I chose NDJSON for the store.")], document="two")
    facet = ClaimFacet("engine", ("store",), ClaimKind.DECISION, choice=True)
    readings = (ClaimReading("one", (facet,), ("one",)), ClaimReading("two", (facet,), ("two",)))
    result = interpret_claims(readings, (*one, *two), messages=one_messages | two_messages)
    assert result.assessment.status == "ambiguous"
    assert [r.claims[0].value for r in result.assessment.readings] == ["sqlite", "ndjson"]


def test_history_retains_original_claim_and_current_view_applies_revision():
    messages, chunks = conversation([
        ("user", "I chose SQLite for the store."),
        ("assistant", "Correction: I chose Redis for the store."),
        ("user", "Correction: I chose NDJSON for the store."),
    ])
    reading = ClaimReading("project", (ClaimFacet("engine", ("store",), ClaimKind.DECISION, True),))
    current = interpret_claims((reading,), chunks, messages=messages)
    assert current.assessment.status == "supported"
    assert [claim.value for claim in current.assessment.superseded] == ["sqlite"]
    assert [claim.value for claim in current.assessment.readings[0].claims] == ["ndjson"]
    history = interpret_claims((reading,), chunks, messages=messages, current=False)
    assert history.assessment.status == "contradictory"


def test_correction_does_not_cross_section_and_related_target_is_rejected():
    messages, chunks = conversation([
        ("user", "I chose SQLite for the store."),
        ("user", "Correction: I chose NDJSON for the store."),
        ("user", "I chose LMDB for the cache store."),
    ])
    chunks[1]["section"] = "separate"
    reading = ClaimReading("project", (ClaimFacet("engine", ("store",), ClaimKind.DECISION, True),))
    result = interpret_claims((reading,), chunks, messages=messages)
    assert result.assessment.status == "ambiguous"
    assert not result.assessment.superseded
    assert [claim.value for claim in result.assessment.readings[0].claims] == ["sqlite", "ndjson"]


@pytest.mark.parametrize("ending", ["Exit code: 1\nResult: failed", "Exit code: 0", "Result: passed"])
def test_failed_or_unbound_tool_check_does_not_verify_completion(ending):
    messages, chunks = conversation([("tool", f"Check: migration\nTest: integration\n{ending}")])
    reading = ClaimReading("project", (ClaimFacet("check", ("migration",), ClaimKind.VERIFIED_COMPLETION),))
    assert interpret_claims((reading,), chunks, messages=messages).assessment.status == "unsupported"


def test_rejects_changed_chunk_contents_and_provenance():
    messages, chunks = conversation([("user", "I approve archive replication.")])
    reading = ClaimReading("project", (ClaimFacet("approve", ("archive replication",), ClaimKind.AUTHORIZATION),))
    chunks[0]["content"] = "I approve deleting the archive."
    with pytest.raises(ValueError, match="canonical spans"):
        interpret_claims((reading,), chunks, messages=messages)


def test_assistant_report_cannot_supersede_a_user_report():
    messages, chunks = conversation([
        ("user", "I completed the backup."),
        ("assistant", "Correction: The backup is not complete."),
    ])
    reading = ClaimReading("project", (
        ClaimFacet("done", ("backup",), ClaimKind.REPORTED_COMPLETION),
    ))
    result = interpret_claims((reading,), chunks, messages=messages)
    assert result.assessment.status == "contradictory"
    assert not result.assessment.superseded


_HISTORY = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures/claim_history_development.json").read_bytes()
)


@pytest.mark.parametrize("case", _HISTORY, ids=[case["id"] for case in _HISTORY])
def test_history_development(case):
    messages, chunks = conversation(case["turns"])
    name, subject, kind = case["facet"]
    plan = (ClaimReading("project", (ClaimFacet(name, (subject,), ClaimKind(kind)),)),)
    result = interpret_claims(plan, chunks, messages=messages, current=case.get("current", True))
    assert result.assessment.status == case["status"]
    assert len(result.assessment.superseded) == case.get("superseded", 0)
    if "linked" in case:
        assert any(obs.linked_to for obs in result.observations if obs.claim_id)
    if "values" in case:
        assert [claim.value for claim in result.assessment.readings[0].claims] == case["values"]


def test_graph_links_cross_structural_and_internal_nodes():
    messages, chunks = conversation([
        ("assistant", "Shall I prepare the evidence packet?"),
        ("assistant", "Internal processing."),
        ("user", "Yes, please."),
    ])
    messages["chat-m1"]["content_type"] = "reasoning_recap"
    messages["chat-m2"]["parent_message_id"] = None
    nodes = [
        {"node_id": node, "document_id": "chat", "parent_node_id": parent, "message_id": msg}
        for node, parent, msg in (
            ("root", None, "chat-m0"), ("hidden", "root", "chat-m1"),
            ("structure", "hidden", None), ("answer", "structure", "chat-m2"),
        )
    ]
    plan = (ClaimReading("project", (ClaimFacet("packet", ("evidence packet",), ClaimKind.AUTHORIZATION),)),)
    result = interpret_claims(plan, (chunks[0], chunks[2]), messages=messages, graph_nodes=nodes)
    claim, = result.assessment.readings[0].claims
    assert [c.message_id for c in claim.citations] == ["chat-m0", "chat-m2"]
    assert claim.assertion == claim.citations[-1]


def test_sibling_revision_is_an_alternative_branch():
    messages, chunks = conversation([
        ("user", "We discussed the store."),
        ("user", "I chose SQLite for the store."),
        ("user", "Correction: I chose NDJSON for the store."),
    ])
    messages["chat-m2"]["parent_message_id"] = "chat-m0"
    plan = (ClaimReading("project", (ClaimFacet("engine", ("store",), ClaimKind.DECISION, True),)),)
    result = interpret_claims(plan, chunks, messages=messages)
    assert result.assessment.status == "ambiguous"
    assert not result.assessment.superseded
    assert {claim.value for claim in result.assessment.readings[0].claims} == {"sqlite", "ndjson"}


def test_multi_part_requirement_uses_distinct_cited_clauses():
    messages, chunks = conversation([
        ("user", "Please prepare the test report and update the build notes."),
    ])
    plan = (ClaimReading("project", (
        ClaimFacet("report", ("test report",), ClaimKind.INSTRUCTION),
        ClaimFacet("notes", ("build notes",), ClaimKind.INSTRUCTION),
    )),)
    result = interpret_claims(plan, chunks, messages=messages)
    assert result.assessment.status == "supported"
    report, notes = result.assessment.readings[0].claims
    assert report.citations[0].end_offset < notes.citations[0].start_offset


def test_multi_part_requirement_cannot_combine_alternative_branches():
    messages, chunks = conversation([
        ("user", "We discussed the release."),
        ("user", "I authorize deployment."),
        ("assistant", "The release is complete."),
    ])
    messages["chat-m2"]["parent_message_id"] = "chat-m0"
    plan = (ClaimReading("project", (
        ClaimFacet("authorization", ("deployment",), ClaimKind.AUTHORIZATION),
        ClaimFacet("completion", ("release",), ClaimKind.REPORTED_COMPLETION),
    )),)
    result = interpret_claims(plan, chunks, messages=messages)
    assert result.assessment.status == "partial"


def test_reply_cannot_extend_uncited_antecedent():
    messages, chunks = conversation([
        ("assistant", "Shall I prepare the evidence packet?"),
        ("user", "Yes."),
    ], split=16)
    plan = (ClaimReading("project", (ClaimFacet("packet", ("evidence packet",), ClaimKind.AUTHORIZATION),)),)
    result = interpret_claims(plan, (chunks[0], chunks[-1]), messages=messages)
    assert result.assessment.status == "unsupported"
