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
    assert result.assessment.status == "contradictory"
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
