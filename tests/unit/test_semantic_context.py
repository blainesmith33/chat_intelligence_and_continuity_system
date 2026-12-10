"""Controlled tests for graph-aware evidence expansion."""

from copy import deepcopy

import pytest

from cics.provenance import blake3_hex
from cics.semantic_context import (
    ExpansionLimits,
    expand_semantic_evidence,
)
from cics.semantic_evidence import EvidenceLimits
from test_claim_interpreter import conversation


def expand(messages, chunks, ranked=None, **kwargs):
    return expand_semantic_evidence(
        chunks[-1:] if ranked is None else ranked,
        indexed_chunks=chunks,
        messages=messages,
        **kwargs,
    )


def test_distant_antecedent_and_intervening_context():
    messages, chunks = conversation([
        ("assistant", "Prepare the migration report."),
        ("user", "Will that include the original hashes?"),
        ("assistant", "Yes, including the original hashes."),
        ("user", "Do it."),
    ])

    result = expand(messages, chunks)

    assert result.ranked_chunk_ids == ("chat-c3",)
    assert result.added_chunk_ids == (
        "chat-c2", "chat-c1", "chat-c0",
    )
    assert len(result.envelope.spans) == 4


def test_ranked_evidence_remains_first():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    result = expand(messages, chunks)

    assert result.envelope.spans[0].text == "Proceed."


def test_sibling_branch_not_expanded():
    messages, chunks = conversation([
        ("assistant", "Original proposal."),
        ("assistant", "Alternative branch proposal."),
        ("user", "Proceed."),
    ])

    messages["chat-m2"]["parent_message_id"] = "chat-m0"

    result = expand(messages, chunks)

    assert result.added_chunk_ids == ("chat-c0",)


def test_future_message_not_expanded():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
        ("assistant", "The report is complete."),
    ])

    result = expand(messages, chunks, ranked=chunks[1:2])

    assert result.added_chunk_ids == ("chat-c0",)


def test_section_boundary():
    messages, chunks = conversation([
        ("assistant", "Different project."),
        ("user", "Proceed."),
    ])

    chunks[0]["section"] = "different"

    result = expand(messages, chunks)

    assert not result.added_chunk_ids
    assert result.events[0].status == (
        "no_eligible_indexed_chunk"
    )


def test_depth_limit():
    messages, chunks = conversation([
        ("assistant", "First."),
        ("user", "Second."),
        ("assistant", "Third."),
        ("user", "Fourth."),
    ])

    result = expand(
        messages, chunks,
        expansion_limits=ExpansionLimits(
            max_ancestor_depth=1,
        ),
    )

    assert result.added_chunk_ids == ("chat-c2",)


def test_chunk_limit():
    messages, chunks = conversation([
        ("assistant", "First."),
        ("user", "Second."),
        ("assistant", "Third."),
        ("user", "Fourth."),
    ])

    result = expand(
        messages, chunks,
        expansion_limits=ExpansionLimits(
            max_added_chunks=1,
        ),
    )

    assert result.added_chunk_ids == ("chat-c2",)
    assert any(
        event.status == "expansion_limit"
        for event in result.events
    )


def test_envelope_limit_remains_effective():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    result = expand(
        messages, chunks,
        evidence_limits=EvidenceLimits(max_spans=1),
    )

    assert len(result.envelope.spans) == 1
    assert result.envelope.truncated


def test_missing_indexed_ancestor_recorded():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    result = expand(messages, chunks[1:])

    assert not result.added_chunk_ids
    assert result.events[0].status == (
        "no_eligible_indexed_chunk"
    )


def test_internal_message_not_expanded():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("assistant", "Internal processing."),
        ("user", "Proceed."),
    ])

    messages["chat-m1"]["content_type"] = "reasoning_recap"

    result = expand(messages, chunks)

    assert result.added_chunk_ids == ("chat-c0",)
    assert result.events[0].status == "ineligible_source"


def test_structural_graph_nodes():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    messages["chat-m1"]["parent_message_id"] = None

    nodes = [
        {
            "node_id": node,
            "document_id": "chat",
            "parent_node_id": parent,
            "message_id": message,
        }
        for node, parent, message in (
            ("root", None, "chat-m0"),
            ("structural", "root", None),
            ("reply", "structural", "chat-m1"),
        )
    ]

    result = expand(messages, chunks, graph_nodes=nodes)

    assert result.added_chunk_ids == ("chat-c0",)


def test_missing_parent_rejected():
    messages, chunks = conversation([
        ("user", "Proceed."),
    ])

    messages["chat-m0"]["parent_message_id"] = "missing"

    with pytest.raises(ValueError, match="Missing canonical"):
        expand(messages, chunks)


def test_cross_document_parent_rejected():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    messages["chat-m0"]["document_id"] = "different"

    with pytest.raises(ValueError, match="Cross-document"):
        expand(messages, chunks)


def test_invalid_source_order_rejected():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    messages["chat-m0"]["source_order"] = 10

    with pytest.raises(ValueError, match="source order"):
        expand(messages, chunks)


def test_graph_cycle_rejected():
    messages, chunks = conversation([
        ("user", "Proceed."),
    ])

    nodes = [
        {
            "node_id": "root",
            "document_id": "chat",
            "parent_node_id": "root",
            "message_id": "chat-m0",
        },
    ]

    with pytest.raises(ValueError, match="cycle"):
        expand(messages, chunks, graph_nodes=nodes)


def test_mixed_chunk_cannot_import_sibling():
    messages, chunks = conversation([
        ("assistant", "Original proposal."),
        ("assistant", "Sibling proposal."),
        ("user", "Proceed."),
    ])

    messages["chat-m2"]["parent_message_id"] = "chat-m0"

    mixed = deepcopy(chunks[0])
    mixed["chunk_id"] = "mixed"
    mixed["source_spans"] += chunks[1]["source_spans"]
    mixed["content"] += "\n" + chunks[1]["content"]
    mixed["content_hash"] = blake3_hex(
        mixed["content"].encode(),
    )

    result = expand(
        messages,
        [mixed, chunks[1], chunks[2]],
    )

    assert not result.added_chunk_ids


def test_conflicting_indexed_chunk_rejected():
    messages, chunks = conversation([
        ("user", "Proceed."),
    ])

    conflicting = deepcopy(chunks[0])
    conflicting["section"] = "different"

    with pytest.raises(ValueError, match="Conflicting indexed"):
        expand(messages, [*chunks, conflicting])


def test_unindexed_ranked_chunk_rejected():
    messages, chunks = conversation([
        ("user", "Proceed."),
    ])

    with pytest.raises(ValueError, match="indexed inventory"):
        expand_semantic_evidence(
            chunks,
            indexed_chunks=[],
            messages=messages,
        )


def test_expansion_is_reproducible():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    assert expand(messages, chunks) == expand(
        messages, chunks,
    )


def test_inventory_order_does_not_change_expansion():
    messages, chunks = conversation([
        ("assistant", "Prepare the report."),
        ("user", "Proceed."),
    ])

    first = expand(messages, chunks)

    second = expand_semantic_evidence(
        chunks[-1:],
        indexed_chunks=reversed(chunks),
        messages=messages,
    )

    assert first == second


@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_invalid_expansion_limits(value):
    with pytest.raises(ValueError):
        ExpansionLimits(max_ancestor_depth=value)


def test_empty_ranked_evidence():
    result = expand_semantic_evidence(
        [],
        indexed_chunks=[],
        messages={},
    )

    assert not result.envelope.spans
    assert not result.events
    assert not result.added_chunk_ids
