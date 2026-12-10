"""Regression tests for bounded semantic evidence assembly."""

from copy import deepcopy
from dataclasses import FrozenInstanceError

import pytest

from cics.provenance import blake3_hex
from cics.semantic_evidence import (
    EvidenceLimits,
    build_evidence_envelope,
)
from test_claim_interpreter import conversation


def test_exact_unicode_source_and_provenance():
    messages, chunks = conversation([
        ("user", "I authorize the café export."),
    ], split=20)

    envelope = build_evidence_envelope(chunks, messages=messages)

    assert "".join(s.text for s in envelope.spans) == (
        "I authorize the café export."
    )

    for span in envelope.spans:
        message = messages[span.citation.message_id]
        assert span.text == message["content"][
            span.citation.start_offset:span.citation.end_offset
        ]
        assert span.span_hash == blake3_hex(span.text.encode())
        assert span.message_hash == message["content_hash"]
        assert span.role == "user"
        assert envelope.resolve(span.handle) == span


def test_deterministic_digest_and_duplicate_chunks():
    messages, chunks = conversation([
        ("user", "Prepare the report."),
        ("assistant", "The report is complete."),
    ])

    first = build_evidence_envelope(chunks, messages=messages)
    second = build_evidence_envelope(
        (*chunks, chunks[0]), messages=messages,
    )

    assert first == second
    assert first.digest == second.digest


def test_ranking_order_is_preserved():
    messages, chunks = conversation([
        ("user", "First."),
        ("assistant", "Second."),
    ])

    first = build_evidence_envelope(chunks, messages=messages)
    second = build_evidence_envelope(
        reversed(chunks), messages=messages,
    )

    assert second.spans == tuple(reversed(first.spans))
    assert first.digest != second.digest


def test_immutable_evidence():
    messages, chunks = conversation([("user", "Prepare the report.")])
    envelope = build_evidence_envelope(chunks, messages=messages)

    with pytest.raises(FrozenInstanceError):
        envelope.spans[0].text = "Different evidence"

    with pytest.raises(FrozenInstanceError):
        envelope.digest = "forged"


def test_unknown_handle_rejected():
    messages, chunks = conversation([("user", "Prepare the report.")])
    envelope = build_evidence_envelope(chunks, messages=messages)

    with pytest.raises(ValueError, match="Unknown or omitted"):
        envelope.resolve("forged-handle")


def test_span_limit_records_omissions():
    messages, chunks = conversation([
        ("user", "First."),
        ("assistant", "Second."),
    ])

    envelope = build_evidence_envelope(
        chunks, messages=messages,
        limits=EvidenceLimits(max_spans=1),
    )

    assert len(envelope.spans) == 1
    assert envelope.truncated
    assert len(envelope.omitted_handles) == 1

    with pytest.raises(ValueError):
        envelope.resolve(envelope.omitted_handles[0])


def test_character_budget_does_not_clip_sources():
    messages, chunks = conversation([
        ("user", "A long instruction."),
        ("assistant", "Short."),
    ])

    envelope = build_evidence_envelope(
        chunks, messages=messages,
        limits=EvidenceLimits(max_codepoints=6),
    )

    assert envelope.codepoints == 6
    assert envelope.spans[0].text == "Short."
    assert envelope.truncated


@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_invalid_limits(value):
    with pytest.raises(ValueError):
        EvidenceLimits(max_spans=value)


def test_conflicting_chunk_identity():
    messages, chunks = conversation([("user", "Prepare the report.")])
    conflicting = deepcopy(chunks[0])
    conflicting["section"] = "different"

    with pytest.raises(ValueError, match="Conflicting"):
        build_evidence_envelope(
            (*chunks, conflicting), messages=messages,
        )


def test_modified_message_rejected():
    messages, chunks = conversation([("user", "Prepare the report.")])
    messages["chat-m0"]["content"] = "Delete the report."

    with pytest.raises(ValueError, match="message hash"):
        build_evidence_envelope(chunks, messages=messages)


def test_modified_chunk_rejected():
    messages, chunks = conversation([("user", "Prepare the report.")])
    chunks[0]["content"] = "Delete the report."

    with pytest.raises(ValueError, match="reconstruction"):
        build_evidence_envelope(chunks, messages=messages)


def test_out_of_bounds_span_rejected():
    messages, chunks = conversation([("user", "Prepare the report.")])
    chunks[0]["source_spans"][0]["end_offset"] = 999

    with pytest.raises(ValueError, match="offsets"):
        build_evidence_envelope(chunks, messages=messages)


def test_cross_document_span_rejected():
    messages, chunks = conversation([("user", "Prepare the report.")])
    chunks[0]["document_id"] = "different"

    with pytest.raises(ValueError, match="message identity"):
        build_evidence_envelope(chunks, messages=messages)


def test_omitted_evidence_is_still_validated():
    messages, chunks = conversation([
        ("user", "First."),
        ("assistant", "Second."),
    ])
    chunks[1]["content_hash"] = "invalid"

    with pytest.raises(ValueError, match="reconstruction"):
        build_evidence_envelope(
            chunks, messages=messages,
            limits=EvidenceLimits(max_spans=1),
        )


def test_empty_envelope():
    envelope = build_evidence_envelope([], messages={})

    assert not envelope.spans
    assert not envelope.truncated
    assert envelope.codepoints == 0


def test_authority_metadata_is_not_inferred_from_text():
    messages, chunks = conversation([
        ("assistant", "I authorize the deployment."),
    ])

    envelope = build_evidence_envelope(chunks, messages=messages)

    assert envelope.spans[0].role == "assistant"


def test_parent_reference_preserved():
    messages, chunks = conversation([
        ("assistant", "Shall I prepare the report?"),
        ("user", "Yes."),
    ])

    envelope = build_evidence_envelope(chunks, messages=messages)

    assert envelope.spans[1].parent_message_id == (
        envelope.spans[0].citation.message_id
    )
