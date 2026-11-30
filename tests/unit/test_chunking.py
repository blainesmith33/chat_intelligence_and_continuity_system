import pytest

from cics.corpus.chunking import ChunkingError, active_branch_messages


DOCUMENT_ID = "doc_" + "a" * 64


def node(node_id, parent_id, message_id=None):
    return {
        "node_id": node_id,
        "document_id": DOCUMENT_ID,
        "parent_node_id": parent_id,
        "message_id": message_id,
    }


def message(message_id, role, source_order):
    return {
        "message_id": message_id,
        "document_id": DOCUMENT_ID,
        "role": role,
        "source_order": source_order,
    }


def graph(current_node_id):
    return {
        "document_id": DOCUMENT_ID,
        "current_node_id": current_node_id,
    }


def test_active_branch_returns_root_to_current_message_order():
    nodes = [
        node("root", None),
        node("user-node", "root", "user-1"),
        node("structural-node", "user-node"),
        node("assistant-node", "structural-node", "assistant-1"),
        node("alternate-node", "root", "alternate-1"),
    ]
    messages = [
        message("assistant-1", "assistant", 1),
        message("alternate-1", "user", 2),
        message("user-1", "user", 0),
    ]

    result = active_branch_messages(
        graph_record=graph("assistant-node"),
        node_records=nodes,
        message_records=messages,
    )

    assert [item["message_id"] for item in result] == [
        "user-1",
        "assistant-1",
    ]


def test_active_branch_excludes_non_user_assistant_roles():
    nodes = [
        node("root", None),
        node("tool-node", "root", "tool-1"),
        node("assistant-node", "tool-node", "assistant-1"),
    ]
    messages = [
        message("tool-1", "tool", 0),
        message("assistant-1", "assistant", 1),
    ]

    result = active_branch_messages(
        graph_record=graph("assistant-node"),
        node_records=nodes,
        message_records=messages,
    )

    assert [item["message_id"] for item in result] == ["assistant-1"]


def test_null_current_node_returns_no_messages():
    result = active_branch_messages(
        graph_record=graph(None),
        node_records=[node("root", None)],
        message_records=[],
    )

    assert result == ()


def test_missing_current_node_fails_closed():
    with pytest.raises(ChunkingError, match="current_node_id"):
        active_branch_messages(
            graph_record=graph("missing"),
            node_records=[node("root", None)],
            message_records=[],
        )


def test_active_ancestry_cycle_fails_closed():
    nodes = [
        node("first", "second"),
        node("second", "first"),
    ]

    with pytest.raises(ChunkingError, match="Cycle detected"):
        active_branch_messages(
            graph_record=graph("first"),
            node_records=nodes,
            message_records=[],
        )


def test_missing_parent_fails_closed():
    with pytest.raises(ChunkingError, match="missing node"):
        active_branch_messages(
            graph_record=graph("child"),
            node_records=[node("child", "missing-parent")],
            message_records=[],
        )


def test_missing_message_reference_fails_closed():
    with pytest.raises(ChunkingError, match="missing message"):
        active_branch_messages(
            graph_record=graph("message-node"),
            node_records=[node("message-node", None, "missing-message")],
            message_records=[],
        )


def test_duplicate_node_identifiers_fail_closed():
    with pytest.raises(ChunkingError, match="Duplicate graph node_id"):
        active_branch_messages(
            graph_record=graph("root"),
            node_records=[node("root", None), node("root", None)],
            message_records=[],
        )


def test_duplicate_message_identifiers_fail_closed():
    with pytest.raises(ChunkingError, match="Duplicate message_id"):
        active_branch_messages(
            graph_record=graph("root"),
            node_records=[node("root", None)],
            message_records=[
                message("same", "user", 0),
                message("same", "assistant", 1),
            ],
        )


def turn_message(message_id, role, end_turn_marker=...):
    record = message(message_id, role, 0)
    metadata = {}
    if end_turn_marker is not ...:
        metadata["end_turn"] = end_turn_marker
    record["metadata"] = metadata
    return record


def test_assistant_end_turn_true_closes_turn():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", True),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]


def test_assistant_end_turn_false_keeps_next_user_in_same_turn():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", False),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1", "u2", "a2"]]


@pytest.mark.parametrize("marker", [None, "true", 1, ...])
def test_missing_or_non_boolean_end_turn_uses_next_user_boundary(marker):
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", marker),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]


def test_multiple_assistant_continuations_preserve_turn_until_fallback_user():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", False),
        turn_message("a2", "assistant"),
        turn_message("u2", "user"),
        turn_message("a3", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1", "a2"], ["u2", "a3"]]


def test_non_conversational_roles_do_not_interrupt_turns():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("tool", "tool"),
        turn_message("a1", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"]]


def test_empty_message_sequence_has_no_turns():
    from cics.corpus.chunking import conversational_turns

    assert conversational_turns([]) == ()


def chunk_fixture(messages, *, current="n-last"):
    from cics.provenance.identity import node_id

    nodes = []
    records = []
    parent = None
    for index, item in enumerate(messages):
        node_identifier = f"n-{index}"
        message_identifier = f"m-{index}"
        nodes.append(node(node_identifier, parent, message_identifier))
        metadata = dict(item.get("metadata", {}))
        metadata.setdefault("channel", None if item["role"] == "user" else "final")
        metadata.setdefault("recipient", "all")
        source_content = dict(metadata.get("source_content", {}))
        source_content.setdefault("content_type", item.get("content_type", "text"))
        metadata["source_content"] = source_content
        record = {
            "message_id": message_identifier,
            "document_id": DOCUMENT_ID,
            "role": item["role"],
            "content": item["content"],
            "metadata": metadata,
            "source_order": index,
        }
        records.append(record)
        parent = node_identifier

    if current == "n-last":
        current = f"n-{len(messages) - 1}" if messages else None

    return (
        {
            "document_id": DOCUMENT_ID,
            "source_id": "src_" + "b" * 64,
        },
        graph(current),
        nodes,
        records,
    )


def make_chunks(messages, *, maximum=4000, overlap=400):
    from cics.corpus.chunking import build_chunk_records

    document, graph_record, nodes, records = chunk_fixture(messages)
    return build_chunk_records(
        document_record=document,
        graph_record=graph_record,
        node_records=nodes,
        message_records=records,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        max_chunk_codepoints=maximum,
        max_overlap_codepoints=min(overlap, max(0, maximum - 1)),
        chunk_policy_hash="c" * 64,
    )


def test_build_chunk_records_applies_retrieval_eligibility_allowlist():
    chunks = make_chunks([
        {"role": "user", "content": "Keep user question"},
        {"role": "assistant", "content": "Keep final answer", "metadata": {"end_turn": True}},
        {"role": "assistant", "content": "Exclude analysis", "metadata": {"channel": None}},
        {"role": "assistant", "content": "Exclude commentary", "metadata": {"channel": "commentary"}},
        {"role": "assistant", "content": "Exclude tool call", "metadata": {"recipient": "web.run"}},
        {"role": "tool", "content": "Exclude tool output"},
        {"role": "system", "content": "Exclude system message"},
    ])

    assert len(chunks) == 1
    assert chunks[0]["content"] == "Keep user question\nKeep final answer"
    assert [span["message_id"] for span in chunks[0]["source_spans"]] == ["m-0", "m-1"]


def test_build_chunk_records_preserves_complete_turns():
    chunks = make_chunks([
        {"role": "user", "content": "Question", "metadata": {}},
        {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}},
        {"role": "user", "content": "Next question", "metadata": {}},
        {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}},
    ], maximum=41)

    assert len(chunks) == 1
    assert chunks[0]["content"] == (
        "Question\nAnswer\nNext question\nNext answer"
    )
    assert chunks[0]["chunk_ordinal"] == 0


def test_build_chunk_records_starts_new_chunk_between_complete_turns():
    chunks = make_chunks([
        {"role": "user", "content": "Question one", "metadata": {}},
        {"role": "assistant", "content": "Answer one", "metadata": {"end_turn": True}},
        {"role": "user", "content": "Question two", "metadata": {}},
        {"role": "assistant", "content": "Answer two", "metadata": {"end_turn": True}},
    ], maximum=25)

    assert [item["content"] for item in chunks] == [
        "Question one\nAnswer one",
        "Question two\nAnswer two",
    ]


def test_build_chunk_records_splits_oversized_message_at_codepoint_offsets():
    chunks = make_chunks([
        {"role": "user", "content": "abcdefghij", "metadata": {}},
    ], maximum=4)

    assert [item["content"] for item in chunks] == ["abcd", "efgh", "ij"]
    assert [
        (
            item["source_spans"][0]["start_offset"],
            item["source_spans"][0]["end_offset"],
        )
        for item in chunks
    ] == [(0, 4), (4, 8), (8, 10)]


def test_build_chunk_records_uses_unicode_codepoint_offsets():
    chunks = make_chunks([
        {"role": "user", "content": "A🙂BC", "metadata": {}},
    ], maximum=2)

    assert [item["content"] for item in chunks] == ["A🙂", "BC"]
    assert chunks[0]["source_spans"] == [{
        "message_id": "m-0",
        "start_offset": 0,
        "end_offset": 2,
    }]


def test_build_chunk_records_has_deterministic_identity():
    messages = [
        {"role": "user", "content": "Question", "metadata": {}},
        {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}},
    ]

    assert make_chunks(messages) == make_chunks(messages)


def test_build_chunk_records_empty_active_branch_returns_no_chunks():
    from cics.corpus.chunking import build_chunk_records

    document, graph_record, nodes, records = chunk_fixture([
        {"role": "user", "content": "Not active", "metadata": {}},
    ])
    graph_record["current_node_id"] = None

    assert build_chunk_records(
        document_record=document,
        graph_record=graph_record,
        node_records=nodes,
        message_records=records,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        max_chunk_codepoints=100,
        max_overlap_codepoints=10,
        chunk_policy_hash="c" * 64,
    ) == ()


def test_build_chunk_records_rejects_invalid_limits():
    with pytest.raises(Exception, match="max_chunk_codepoints"):
        make_chunks(
            [{"role": "user", "content": "text", "metadata": {}}],
            maximum=0,
        )


@pytest.mark.parametrize("metadata", [None, "invalid", []])
def test_malformed_metadata_uses_next_user_fallback_boundary(metadata):
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        {"message_id": "a1", "role": "assistant", "metadata": metadata},
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]
