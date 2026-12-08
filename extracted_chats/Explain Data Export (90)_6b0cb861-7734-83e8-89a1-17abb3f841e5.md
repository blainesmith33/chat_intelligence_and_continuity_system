# Explain Data Export (90)

- Conversation ID: `6b0cb861-7734-83e8-89a1-17abb3f841e5`
- Exported: 2026-12-08T22:11:26.722Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The identity contract is clear: each chunk ID must be derived from the document ID, ordered source spans, exact content hash, chunker ID/version, and policy hash. The lineage validator reconstructs content by joining source slices with one newline, so the chunker must use that exact convention.

I’m keeping overlap at zero initially. The policy defines 400 code points as a maximum, not a required minimum; zero overlap avoids duplicating source ranges while we establish and test the core chunk boundaries. Message and sentence boundary preferences remain available for a later overlap implementation.

Run this command to add chunk-record construction and tests for size limits, turn preservation, oversized messages, Unicode offsets, deterministic IDs, and manifest lineage.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && cat >> src/cics/corpus/chunking.py <<'PY'


def _render_segments(
    segments: list[tuple[Mapping[str, Any], int, int]],
) -> str:
    return "\n".join(
        message["content"][start:end]
        for message, start, end in segments
    )


def _split_oversized_message(
    message: Mapping[str, Any],
    max_codepoints: int,
) -> list[tuple[Mapping[str, Any], int, int]]:
    content = message.get("content")
    if not isinstance(content, str):
        raise ChunkingError("Message content must be a string")
    return [
        (message, start, min(start + max_codepoints, len(content)))
        for start in range(0, len(content), max_codepoints)
    ]


def build_chunk_records(
    *,
    document_record: Mapping[str, Any],
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
    chunker_id: str,
    chunker_version: str,
    max_chunk_codepoints: int,
    max_overlap_codepoints: int,
    chunk_policy_hash: str,
) -> tuple[dict[str, Any], ...]:
    """Build deterministic chunk records from one parsed conversation.

    Complete turns are kept together when they fit. Oversized turns are split
    at message boundaries, then at content boundaries. This initial version
    uses no overlap; the configured overlap is treated as a maximum.
    """

    from cics.provenance.hashing import blake3_hex
    from cics.provenance.identity import chunk_id

    if max_chunk_codepoints < 1:
        raise ChunkingError("max_chunk_codepoints must be positive")
    if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints:
        raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints")
    if not chunker_id or not chunker_version or not chunk_policy_hash:
        raise ChunkingError("Chunker identity and policy hash must be non-empty")

    document_id = document_record.get("document_id")
    if graph_record.get("document_id") != document_id:
        raise ChunkingError("Graph and document IDs do not match")

    active_messages = active_branch_messages(
        graph_record=graph_record,
        node_records=node_records,
        message_records=message_records,
    )
    turns = conversational_turns(active_messages)

    completed: list[list[tuple[Mapping[str, Any], int, int]]] = []
    current: list[tuple[Mapping[str, Any], int, int]] = []

    def flush() -> None:
        nonlocal current
        if current:
            completed.append(current)
            current = []

    for turn in turns:
        turn_segments: list[tuple[Mapping[str, Any], int, int]] = []
        for message in turn:
            content = message.get("content")
            if not isinstance(content, str):
                raise ChunkingError("Message content must be a string")
            if content:
                turn_segments.append((message, 0, len(content)))

        if not turn_segments:
            continue

        turn_size = len(_render_segments(turn_segments))
        if turn_size <= max_chunk_codepoints:
            if current and len(_render_segments(current + turn_segments)) > max_chunk_codepoints:
                flush()
            current.extend(turn_segments)
            continue

        # An oversized turn starts a new chunk sequence. Keep each complete
        # message intact where possible; split only messages that exceed the
        # configured content limit.
        flush()
        for message, start, end in turn_segments:
            message_size = end - start
            if message_size > max_chunk_codepoints:
                flush()
                for piece_start in range(start, end, max_chunk_codepoints):
                    completed.append([(
                        message,
                        piece_start,
                        min(piece_start + max_chunk_codepoints, end),
                    )])
                continue

            candidate = current + [(message, start, end)]
            if current and len(_render_segments(candidate)) > max_chunk_codepoints:
                flush()
            current.append((message, start, end))

    flush()

    records: list[dict[str, Any]] = []
    for ordinal, segments in enumerate(completed):
        content = _render_segments(segments)
        if not content:
            continue

        source_spans = [
            {
                "message_id": message["message_id"],
                "start_offset": start,
                "end_offset": end,
            }
            for message, start, end in segments
        ]
        content_hash = blake3_hex(content.encode("utf-8"))
        identifier = chunk_id(
            document_id=document_id,
            source_spans=source_spans,
            content_hash=content_hash,
            chunker_id=chunker_id,
            chunker_version=chunker_version,
            chunk_policy_hash=chunk_policy_hash,
        )

        record: dict[str, Any] = {
            "schema_id": "cics.chunk_record.v1",
            "schema_version": 1,
            "chunk_id": identifier,
            "document_id": document_id,
            "chunk_ordinal": len(records),
            "source_spans": source_spans,
            "content": content,
            "content_hash": content_hash,
            "chunker_id": chunker_id,
            "chunker_version": chunker_version,
            "chunk_policy_hash": chunk_policy_hash,
            "character_count": len(content),
        }
        source_id = document_record.get("source_id")
        if source_id is not None:
            record["source_id"] = source_id
        records.append(record)

    return tuple(records)
PY

cat >> tests/unit/test_chunking.py <<'PY'


def chunk_fixture(messages, *, current="n-last"):
    from cics.provenance.identity import node_id

    nodes = []
    records = []
    parent = None
    for index, item in enumerate(messages):
        node_identifier = f"n-{index}"
        message_identifier = f"m-{index}"
        nodes.append(node(node_identifier, parent, message_identifier))
        record = {
            "message_id": message_identifier,
            "document_id": DOCUMENT_ID,
            "role": item["role"],
            "content": item["content"],
            "metadata": item.get("metadata", {}),
            "source_order": index,
        }
        records.append(record)
        parent = node_identifier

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
        max_overlap_codepoints=overlap,
        chunk_policy_hash="c" * 64,
    )


def test_build_chunk_records_preserves_complete_turns():
    chunks = make_chunks([
        {"role": "user", "content": "Question", "metadata": {}},
        {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}},
        {"role": "user", "content": "Next question", "metadata": {}},
        {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}},
    ], maximum=40)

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
PY

.venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

If these pass, the next step is validating generated records against the existing chunk schema and lineage validator, then running the full suite.

## User

..................FFFFF..                                                                                                                            [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_build_chunk_records_preserves_complete_turns \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_build_chunk_records_preserves_complete_turns(): \
\>       chunks = make_chunks([ \
&#x20;           {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
&#x20;           {"role": "user", "content": "Next question", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}}, \
&#x20;       ], maximum=40) \
&#x20;\
**tests/unit/test_chunking.py**:298:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_chunking.py**:284: in make_chunks \
&#x20;   return build_chunk_records( \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
document_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'source_id': 'src_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\
bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'} \
graph_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'current_node_id': 'n-last'} \
node_records = [{'node_id': 'n-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_nod... 'doc_aaaaaaaaaaaaaa\
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_node_id': 'n-2', 'message_id': 'm-3'}] \
message_records = [{'message_id': 'm-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': ...aaaaaaaaaaaaaaaaa\
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': 'assistant', 'content': 'Next answer', ...}] \
chunker_id = 'cics.chat_chunker', chunker_version = '1', max_chunk_codepoints = 40, max_overlap_codepoints = 400 \
chunk_policy_hash = 'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc' \
&#x20;\
&#x20;   def build_chunk_records( \
&#x20;       \*, \
&#x20;       document_record: Mapping[str, Any], \
&#x20;       graph_record: Mapping[str, Any], \
&#x20;       node_records: Iterable[Mapping[str, Any]], \
&#x20;       message_records: Iterable[Mapping[str, Any]], \
&#x20;       chunker_id: str, \
&#x20;       chunker_version: str, \
&#x20;       max_chunk_codepoints: int, \
&#x20;       max_overlap_codepoints: int, \
&#x20;       chunk_policy_hash: str, \
&#x20;   ) -> tuple[dict[str, Any], ...]\: \
&#x20;       """Build deterministic chunk records from one parsed conversation. \
&#x20;    \
&#x20;       Complete turns are kept together when they fit. Oversized turns are split \
&#x20;       at message boundaries, then at content boundaries. This initial version \
&#x20;       uses no overlap; the configured overlap is treated as a maximum. \
&#x20;       """ \
&#x20;    \
&#x20;       from cics.provenance.hashing import blake3_hex \
&#x20;       from cics.provenance.identity import chunk_id \
&#x20;    \
&#x20;       if max_chunk_codepoints < 1: \
&#x20;           raise ChunkingError("max_chunk_codepoints must be positive") \
&#x20;       if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints: \
\>           raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints") \
**E           cics.corpus.chunking.ChunkingError: max_overlap_codepoints must be less than max_chunk_codepoints** \
&#x20;\
**src/cics/corpus/chunking.py**:193: ChunkingError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_build_chunk_records_starts_new_chunk_between_complete_turns \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_build_chunk_records_starts_new_chunk_between_complete_turns(): \
\>       chunks = make_chunks([ \
&#x20;           {"role": "user", "content": "Question one", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Answer one", "metadata": {"end_turn": True}}, \
&#x20;           {"role": "user", "content": "Question two", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Answer two", "metadata": {"end_turn": True}}, \
&#x20;       ], maximum=25) \
&#x20;\
**tests/unit/test_chunking.py**:313:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_chunking.py**:284: in make_chunks \
&#x20;   return build_chunk_records( \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
document_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'source_id': 'src_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\
bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'} \
graph_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'current_node_id': 'n-last'} \
node_records = [{'node_id': 'n-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_nod... 'doc_aaaaaaaaaaaaaa\
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_node_id': 'n-2', 'message_id': 'm-3'}] \
message_records = [{'message_id': 'm-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': ...\_aaaaaaaaaaaaaaaa\
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': 'assistant', 'content': 'Answer two', ...}] \
chunker_id = 'cics.chat_chunker', chunker_version = '1', max_chunk_codepoints = 25, max_overlap_codepoints = 400 \
chunk_policy_hash = 'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc' \
&#x20;\
&#x20;   def build_chunk_records( \
&#x20;       \*, \
&#x20;       document_record: Mapping[str, Any], \
&#x20;       graph_record: Mapping[str, Any], \
&#x20;       node_records: Iterable[Mapping[str, Any]], \
&#x20;       message_records: Iterable[Mapping[str, Any]], \
&#x20;       chunker_id: str, \
&#x20;       chunker_version: str, \
&#x20;       max_chunk_codepoints: int, \
&#x20;       max_overlap_codepoints: int, \
&#x20;       chunk_policy_hash: str, \
&#x20;   ) -> tuple[dict[str, Any], ...]\: \
&#x20;       """Build deterministic chunk records from one parsed conversation. \
&#x20;    \
&#x20;       Complete turns are kept together when they fit. Oversized turns are split \
&#x20;       at message boundaries, then at content boundaries. This initial version \
&#x20;       uses no overlap; the configured overlap is treated as a maximum. \
&#x20;       """ \
&#x20;    \
&#x20;       from cics.provenance.hashing import blake3_hex \
&#x20;       from cics.provenance.identity import chunk_id \
&#x20;    \
&#x20;       if max_chunk_codepoints < 1: \
&#x20;           raise ChunkingError("max_chunk_codepoints must be positive") \
&#x20;       if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints: \
\>           raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints") \
**E           cics.corpus.chunking.ChunkingError: max_overlap_codepoints must be less than max_chunk_codepoints** \
&#x20;\
**src/cics/corpus/chunking.py**:193: ChunkingError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_build_chunk_records_splits_oversized_message_at_codepoint_offsets \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_build_chunk_records_splits_oversized_message_at_codepoint_offsets(): \
\>       chunks = make_chunks([ \
&#x20;           {"role": "user", "content": "abcdefghij", "metadata": {}}, \
&#x20;       ], maximum=4) \
&#x20;\
**tests/unit/test_chunking.py**:327:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_chunking.py**:284: in make_chunks \
&#x20;   return build_chunk_records( \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
document_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'source_id': 'src_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\
bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'} \
graph_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'current_node_id': 'n-last'} \
node_records = [{'node_id': 'n-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_node_id': None, 'message_i\
d': 'm-0'}] \
message_records = [{'message_id': 'm-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': 'user', 'content': '\
abcdefghij', ...}] \
chunker_id = 'cics.chat_chunker', chunker_version = '1', max_chunk_codepoints = 4, max_overlap_codepoints = 400 \
chunk_policy_hash = 'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc' \
&#x20;\
&#x20;   def build_chunk_records( \
&#x20;       \*, \
&#x20;       document_record: Mapping[str, Any], \
&#x20;       graph_record: Mapping[str, Any], \
&#x20;       node_records: Iterable[Mapping[str, Any]], \
&#x20;       message_records: Iterable[Mapping[str, Any]], \
&#x20;       chunker_id: str, \
&#x20;       chunker_version: str, \
&#x20;       max_chunk_codepoints: int, \
&#x20;       max_overlap_codepoints: int, \
&#x20;       chunk_policy_hash: str, \
&#x20;   ) -> tuple[dict[str, Any], ...]\: \
&#x20;       """Build deterministic chunk records from one parsed conversation. \
&#x20;    \
&#x20;       Complete turns are kept together when they fit. Oversized turns are split \
&#x20;       at message boundaries, then at content boundaries. This initial version \
&#x20;       uses no overlap; the configured overlap is treated as a maximum. \
&#x20;       """ \
&#x20;    \
&#x20;       from cics.provenance.hashing import blake3_hex \
&#x20;       from cics.provenance.identity import chunk_id \
&#x20;    \
&#x20;       if max_chunk_codepoints < 1: \
&#x20;           raise ChunkingError("max_chunk_codepoints must be positive") \
&#x20;       if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints: \
\>           raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints") \
**E           cics.corpus.chunking.ChunkingError: max_overlap_codepoints must be less than max_chunk_codepoints** \
&#x20;\
**src/cics/corpus/chunking.py**:193: ChunkingError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_build_chunk_records_uses_unicode_codepoint_offsets \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_build_chunk_records_uses_unicode_codepoint_offsets(): \
\>       chunks = make_chunks([ \
&#x20;           {"role": "user", "content": "A🙂BC", "metadata": {}}, \
&#x20;       ], maximum=2) \
&#x20;\
**tests/unit/test_chunking.py**:342:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_chunking.py**:284: in make_chunks \
&#x20;   return build_chunk_records( \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
document_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'source_id': 'src_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\
bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'} \
graph_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'current_node_id': 'n-last'} \
node_records = [{'node_id': 'n-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_node_id': None, 'message_i\
d': 'm-0'}] \
message_records = [{'message_id': 'm-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': 'user', 'content': '\
A🙂BC', ...}] \
chunker_id = 'cics.chat_chunker', chunker_version = '1', max_chunk_codepoints = 2, max_overlap_codepoints = 400 \
chunk_policy_hash = 'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc' \
&#x20;\
&#x20;   def build_chunk_records( \
&#x20;       \*, \
&#x20;       document_record: Mapping[str, Any], \
&#x20;       graph_record: Mapping[str, Any], \
&#x20;       node_records: Iterable[Mapping[str, Any]], \
&#x20;       message_records: Iterable[Mapping[str, Any]], \
&#x20;       chunker_id: str, \
&#x20;       chunker_version: str, \
&#x20;       max_chunk_codepoints: int, \
&#x20;       max_overlap_codepoints: int, \
&#x20;       chunk_policy_hash: str, \
&#x20;   ) -> tuple[dict[str, Any], ...]\: \
&#x20;       """Build deterministic chunk records from one parsed conversation. \
&#x20;    \
&#x20;       Complete turns are kept together when they fit. Oversized turns are split \
&#x20;       at message boundaries, then at content boundaries. This initial version \
&#x20;       uses no overlap; the configured overlap is treated as a maximum. \
&#x20;       """ \
&#x20;    \
&#x20;       from cics.provenance.hashing import blake3_hex \
&#x20;       from cics.provenance.identity import chunk_id \
&#x20;    \
&#x20;       if max_chunk_codepoints < 1: \
&#x20;           raise ChunkingError("max_chunk_codepoints must be positive") \
&#x20;       if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints: \
\>           raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints") \
**E           cics.corpus.chunking.ChunkingError: max_overlap_codepoints must be less than max_chunk_codepoints** \
&#x20;\
**src/cics/corpus/chunking.py**:193: ChunkingError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_build_chunk_records_has_deterministic_identity \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_build_chunk_records_has_deterministic_identity(): \
&#x20;       messages = [ \
&#x20;           {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
&#x20;       ] \
&#x20;    \
\>       assert make_chunks(messages) == make_chunks(messages) \
&#x20;              ^^^^^^^^^^^^^^^^^^^^^ \
&#x20;\
**tests/unit/test_chunking.py**:360:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_chunking.py**:284: in make_chunks \
&#x20;   return build_chunk_records( \
**src/cics/corpus/chunking.py**:201: in build_chunk_records \
&#x20;   active_messages = active_branch_messages( \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
graph_record = {'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'current_node_id': 'n-last'} \
node_records = [{'node_id': 'n-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_nod... 'doc_aaaaaaaaaaaaaa\
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'parent_node_id': 'n-0', 'message_id': 'm-1'}] \
message_records = [{'message_id': 'm-0', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': ...'doc_aaaaaaaaaaaa\
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'role': 'assistant', 'content': 'Answer', ...}] \
&#x20;\
&#x20;   def active_branch_messages( \
&#x20;       \*, \
&#x20;       graph_record: Mapping[str, Any], \
&#x20;       node_records: Iterable[Mapping[str, Any]], \
&#x20;       message_records: Iterable[Mapping[str, Any]], \
&#x20;   ) -> tuple[Mapping[str, Any], ...]\: \
&#x20;       """Return user and assistant messages on the active root-to-current path. \
&#x20;    \
&#x20;       Structural graph nodes are traversed but do not emit messages. The graph's \
&#x20;       parent chain determines branch membership and message order. \
&#x20;       """ \
&#x20;    \
&#x20;       current_node_id = graph_record.get("current_node_id") \
&#x20;       if current_node_id is None: \
&#x20;           return () \
&#x20;    \
&#x20;       document_id = graph_record.get("document_id") \
&#x20;       node_by_id: dict[str, Mapping[str, Any]] = {} \
&#x20;       for node in node_records: \
&#x20;           node_id = node.get("node_id") \
&#x20;           if not isinstance(node_id, str) or not node_id: \
&#x20;               raise ChunkingError("Graph node has an invalid node_id") \
&#x20;           if node_id in node_by_id: \
&#x20;               raise ChunkingError(f"Duplicate graph node_id: {node_id!r}") \
&#x20;           if node.get("document_id") != document_id: \
&#x20;               raise ChunkingError( \
&#x20;                   f"Graph node {node_id!r} belongs to another document" \
&#x20;               ) \
&#x20;           node_by_id[node_id] = node \
&#x20;    \
&#x20;       message_by_id: dict[str, Mapping[str, Any]] = {} \
&#x20;       for message in message_records: \
&#x20;           message_id = message.get("message_id") \
&#x20;           if not isinstance(message_id, str) or not message_id: \
&#x20;               raise ChunkingError("Message has an invalid message_id") \
&#x20;           if message_id in message_by_id: \
&#x20;               raise ChunkingError(f"Duplicate message_id: {message_id!r}") \
&#x20;           if message.get("document_id") != document_id: \
&#x20;               raise ChunkingError( \
&#x20;                   f"Message {message_id!r} belongs to another document" \
&#x20;               ) \
&#x20;           message_by_id[message_id] = message \
&#x20;    \
&#x20;       if current_node_id not in node_by_id: \
\>           raise ChunkingError( \
&#x20;               f"Active current_node_id {current_node_id!r} is missing" \
&#x20;           ) \
**E           cics.corpus.chunking.ChunkingError: Active current_node_id 'n-last' is missing** \
&#x20;\
**src/cics/corpus/chunking.py**:57: ChunkingError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_chunking.py::**test_build_chunk_records_preserves_complete_turns** - cics.corpus.chunking.ChunkingError: max_overlap_codepoints must be l\
ess than max_chunk_codepoints \
FAILED tests/unit/test_chunking.py::**test_build_chunk_records_starts_new_chunk_between_complete_turns** - cics.corpus.chunking.ChunkingError: max_overlap_codep\
oints must be less than max_chunk_codepoints \
FAILED tests/unit/test_chunking.py::**test_build_chunk_records_splits_oversized_message_at_codepoint_offsets** - cics.corpus.chunking.ChunkingError: max_overlap\
\_codepoints must be less than max_chunk_codepoints \
FAILED tests/unit/test_chunking.py::**test_build_chunk_records_uses_unicode_codepoint_offsets** - cics.corpus.chunking.ChunkingError: max_overlap_codepoints mus\
t be less than max_chunk_codepoints \
FAILED tests/unit/test_chunking.py::**test_build_chunk_records_has_deterministic_identity** - cics.corpus.chunking.ChunkingError: Active current_node_id 'n-last\
' is missing \
**5 failed**, 20 passed in 0.30s\
&#x20;\
&#x20;

## Assistant

The failures are in the test fixture, not the chunking algorithm:

- Four tests pass `max_chunk_codepoints` below 400 while the helper still supplies the default overlap of 400. The configuration correctly rejects that invalid combination.
- The deterministic-identity fixture creates node IDs `n-0` and `n-1`, but its graph points to nonexistent `n-last`.

I'll correct the fixtures while keeping the production validation strict.Run this single correction command, then rerun the focused tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_chunking.py")
text = path.read_text()

old = '''    return (
        {
            "document_id": DOCUMENT_ID,
            "source_id": "src_" + "b" * 64,
        },
        graph(current),
        nodes,
        records,
    )
'''

new = '''    if current == "n-last":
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
'''

if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate chunk_fixture return block")

text = text.replace(old, new)

old = '''        max_overlap_codepoints=overlap,
'''

new = '''        max_overlap_codepoints=min(overlap, max(0, maximum - 1)),
'''

if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate overlap argument")

text = text.replace(old, new)

path.write_text(text)
PY
.venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

The production limit check remains unchanged.

## User

..................F......                                                                                                                            [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_build_chunk_records_preserves_complete_turns \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_build_chunk_records_preserves_complete_turns(): \
&#x20;       chunks = make_chunks([ \
&#x20;           {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
&#x20;           {"role": "user", "content": "Next question", "metadata": {}}, \
&#x20;           {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}}, \
&#x20;       ], maximum=40) \
&#x20;    \
\>       assert len(chunks) == 1 \
**E       AssertionError: assert 2 == 1** \
**E        +  where 2 = len(({'schema_id': 'cics.chunk_record.v1', 'schema_version': 1, 'chunk_id': 'chk_630bb6175c947dd3e6d36cc769480e2f394b418c7...0a6e06358**\
**1f843ed807e239e', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', ...}))** \
&#x20;\
**tests/unit/test_chunking.py**:308: AssertionError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_chunking.py::**test_build_chunk_records_preserves_complete_turns** - AssertionError: assert 2 == 1 \
**1 failed**, 24 passed in 0.20s\
&#x20;\
&#x20;

## Assistant

The remaining failure is another test-boundary mismatch. The combined content is exactly **41 code points**, including the three newline separators. The test limit is 40, so two chunks are correct.

Change the test limit to 41 and rerun:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -i '0,/], maximum=40)/s//], maximum=41)/' tests/unit/test_chunking.py && .venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

This preserves the intended test: both complete turns fit in one chunk when the configured limit permits it.

## User

.........................                                                                                                                            [100%] \
**25 passed** in 0.13s\
&#x20;\
&#x20;

## Assistant

All 25 chunking tests now pass.

One important distinction before integration: the chunker currently uses zero overlap, which is valid under the agreed maximum-overlap policy. It also preserves complete turns when they fit, splits oversized messages by Unicode code-point offsets, and constructs deterministic chunk identities.

Next I’m checking the existing schema and lineage validation interfaces so generated records are tested against the same contracts used by the corpus pipeline.Run this inspection command. It will show the validator signatures and existing test patterns needed to exercise both schema validation and source-lineage reconstruction without guessing their APIs.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -nE '^def (validate_chunk_manifest|validate_chunk_manifest_lineage|validate_record|load_schema|build_chunk_manifest)' src/cics/corpus/chunk_manifest.py src/cics/corpus/validation.py && grep -nE 'validate_chunk_manifest_lineage|validate_chunk_manifest\\(' tests/unit/test_chunk_manifest.py tests/unit/test_chunking.py
```

Paste the output.

## User

src/cics/corpus/chunk_manifest.py:185:**def validate_chunk_manifest**( \
src/cics/corpus/chunk_manifest.py:253:**def validate_chunk_manifest_lineage**( \
grep: Unmatched ( or \\(\
&#x20;\
&#x20;

## Assistant

The `grep` expression failed because the final parenthesis was interpreted as an unmatched regular-expression group. No repository files were changed.

Use this corrected inspection command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '175,330p' src/cics/corpus/chunk_manifest.py && grep -nE 'validate_chunk_manifest_lineage|validate_chunk_manifest' tests/unit/test_chunk_manifest.py
```

This retrieves the validator signatures, required arguments, and existing integration-test examples.

## User

except (UnicodeDecodeError, json.JSONDecodeError) as exc: \
&#x20;           raise ChunkManifestValidationError( \
&#x20;               [f"invalid JSONL record at line {index + 1}: {exc}"] \
&#x20;           ) from exc \
&#x20;       if not isinstance(value, dict): \
&#x20;           raise ChunkManifestValidationError([f"line {index + 1} must contain a JSON object"]) \
&#x20;       records.append(value) \
&#x20;   return records \
&#x20;\
&#x20;\
def validate_chunk_manifest( \
&#x20;   metadata: Mapping[str, Any], \
&#x20;   manifest_bytes: bytes, \
&#x20;   \*, \
&#x20;   schema_root: str | Path | None = None, \
) -> None: \
&#x20;   """Validate chunk sidecar metadata, canonical JSONL, records, and identity.""" \
&#x20;   errors: list[str] = [] \
&#x20;   try: \
&#x20;       validators = load_validators( \
&#x20;           schema_root, \
&#x20;           names=("chunk", "chunk_manifest_metadata"), \
&#x20;       ) \
&#x20;       if not isinstance(metadata, Mapping): \
&#x20;           raise ChunkManifestValidationError(["metadata must be an object"]) \
&#x20;       metadata_record = dict(metadata) \
&#x20;       validate_record( \
&#x20;           validators["chunk_manifest_metadata"], \
&#x20;           metadata_record, \
&#x20;           "metadata", \
&#x20;       ) \
&#x20;\
&#x20;       records = \_parse_jsonl(manifest_bytes) \
&#x20;       canonical_bytes = serialize_chunk_manifest_records( \
&#x20;           records, \
&#x20;           schema_root=schema_root, \
&#x20;       ) \
&#x20;       if canonical_bytes != manifest_bytes: \
&#x20;           errors.append("manifest bytes are not in canonical JSONL form") \
&#x20;       if metadata_record["record_count"] != len(records): \
&#x20;           errors.append("record_count does not match the JSONL record count") \
&#x20;       if metadata_record["manifest_hash"] != chunk_manifest_hash(manifest_bytes): \
&#x20;           errors.append("manifest_hash does not match the exact JSONL bytes") \
&#x20;\
&#x20;       expected_id = chunk_manifest_id( \
&#x20;           source_manifest_id=metadata_record["source_manifest_id"], \
&#x20;           source_manifest_hash=metadata_record["source_manifest_hash"], \
&#x20;           document_manifest_id=metadata_record["document_manifest_id"], \
&#x20;           document_manifest_hash=metadata_record["document_manifest_hash"], \
&#x20;           message_manifest_id=metadata_record["message_manifest_id"], \
&#x20;           message_manifest_hash=metadata_record["message_manifest_hash"], \
&#x20;           chunker_id=metadata_record["chunker_id"], \
&#x20;           chunker_version=metadata_record["chunker_version"], \
&#x20;           chunk_policy_hash=metadata_record["chunk_policy_hash"], \
&#x20;           record_schema_id=metadata_record["record_schema_id"], \
&#x20;           manifest_schema_id=metadata_record["manifest_schema_id"], \
&#x20;           manifest_version=metadata_record["manifest_version"], \
&#x20;       ) \
&#x20;       if metadata_record["manifest_id"] != expected_id: \
&#x20;           errors.append("manifest_id does not match its identity projection") \
&#x20;\
&#x20;       for index, record in enumerate(records): \
&#x20;           if ( \
&#x20;               record["chunker_id"] != metadata_record["chunker_id"] \
&#x20;               or record["chunker_version"] != metadata_record["chunker_version"] \
&#x20;               or record["chunk_policy_hash"] != metadata_record["chunk_policy_hash"] \
&#x20;           ): \
&#x20;               errors.append(f"record[{index}] chunker or policy does not match metadata") \
&#x20;\
&#x20;   except ChunkManifestValidationError: \
&#x20;       raise \
&#x20;   except (KeyError, TypeError, ValueError) as exc: \
&#x20;       raise ChunkManifestValidationError([str(exc)]) from exc \
&#x20;\
&#x20;   if errors: \
&#x20;       raise ChunkManifestValidationError(errors) \
&#x20;\
&#x20;\
def validate_chunk_manifest_lineage( \
&#x20;   metadata: Mapping[str, Any], \
&#x20;   manifest_bytes: bytes, \
&#x20;   message_records: Sequence[Mapping[str, Any]], \
&#x20;   \*, \
&#x20;   schema_root: str | Path | None = None, \
) -> None: \
&#x20;   """Validate chunk spans and reconstruct content from normalized messages. \
&#x20;\
&#x20;   Source offsets are Unicode code-point indices. Multiple source slices \
&#x20;   are joined with exactly one LF character, which is not attributed to \
&#x20;   any source message. \
&#x20;   """ \
&#x20;   validate_chunk_manifest(metadata, manifest_bytes, schema_root=schema_root) \
&#x20;\
&#x20;   try: \
&#x20;       validators = load_validators(schema_root, names=("chunk", "message")) \
&#x20;       chunks = \_parse_jsonl(manifest_bytes) \
&#x20;       messages: dict[str, dict[str, Any]] = {} \
&#x20;       errors: list[str] = [] \
&#x20;\
&#x20;       for index, raw_message in enumerate(message_records): \
&#x20;           if not isinstance(raw_message, Mapping): \
&#x20;               errors.append(f"message_records[{index}] must be an object") \
&#x20;               continue \
&#x20;           message = dict(raw_message) \
&#x20;           try: \
&#x20;               validate_record(validators["message"], message, f"message_records[{index}]") \
&#x20;           except ValueError as exc: \
&#x20;               errors.append(str(exc)) \
&#x20;               continue \
&#x20;\
&#x20;           expected_message_hash = blake3_hex(message["content"].encode("utf-8")) \
&#x20;           if message["content_hash"] != expected_message_hash: \
&#x20;               errors.append( \
&#x20;                   f"message_records[{index}] content_hash does not match content" \
&#x20;               ) \
&#x20;\
&#x20;           message_id = message["message_id"] \
&#x20;           if message_id in messages: \
&#x20;               errors.append(f"duplicate message_id {message_id!r}") \
&#x20;           else: \
&#x20;               messages[message_id] = message \
&#x20;\
&#x20;       for chunk_index, chunk in enumerate(chunks): \
&#x20;           reconstructed_slices: list[str] = [] \
&#x20;           previous_order: tuple[int, int, int, str] | None = None \
&#x20;           previous_end_by_message: dict[str, int] = {} \
&#x20;           valid_spans = True \
&#x20;\
&#x20;           for span_index, span in enumerate(chunk["source_spans"]): \
&#x20;               message_id = span["message_id"] \
&#x20;               label = f"chunk[{chunk_index}].source_spans[{span_index}]" \
&#x20;               message = messages.get(message_id) \
&#x20;\
&#x20;               if message is None: \
&#x20;                   errors.append(f"{label} references missing message {message_id!r}") \
&#x20;                   valid_spans = False \
&#x20;                   continue \
&#x20;\
&#x20;               if message["document_id"] != chunk["document_id"]\: \
&#x20;                   errors.append(f"{label} references a message from another document") \
&#x20;                   valid_spans = False \
&#x20;                   continue \
&#x20;\
&#x20;               start = span["start_offset"] \
&#x20;               end = span["end_offset"] \
&#x20;\
&#x20;               if end > len(message["content"]): \
&#x20;                   errors.append(f"{label} end_offset exceeds message content length") \
&#x20;                   valid_spans = False \
&#x20;                   continue \
&#x20;\
&#x20;               if start >= end: \
&#x20;                   errors.append(f"{label} has an empty or reversed source range") \
&#x20;                   valid_spans = False \
&#x20;                   continue \
&#x20;\
11:    **validate_chunk_manifest**, \
12:    **validate_chunk_manifest_lineage**, \
120:    **validate_chunk_manifest**(metadata_for(data), data) \
144:        **validate_chunk_manifest**(metadata, data) \
153:        **validate_chunk_manifest**(metadata, malformed) \
158:    **validate_chunk_manifest_lineage**( \
169:        **validate_chunk_manifest_lineage**( \
180:        **validate_chunk_manifest_lineage**(metadata_for(data), data, []) \
227:    **validate_chunk_manifest_lineage**(metadata_for(data), data, messages) \
248:        **validate_chunk_manifest_lineage**(metadata_for(data), data, messages) \
269:        **validate_chunk_manifest_lineage**(metadata_for(data), data, messages) \
281:        **validate_chunk_manifest_lineage**( \
290:    **validate_chunk_manifest_lineage**( \
300:        **validate_chunk_manifest_lineage**( \
309:        **validate_chunk_manifest_lineage**( \
325:        **validate_chunk_manifest_lineage**( \
339:        **validate_chunk_manifest_lineage**(\
&#x20;\
&#x20;

## Assistant

The integration point is confirmed: `validate_chunk_manifest_lineage()` validates the chunk manifest, validates every normalized message against its schema, checks source offsets and document ownership, then reconstructs each chunk from its source spans.

The next step is to reuse the existing manifest test helpers rather than create a second, potentially inconsistent manifest builder. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,115p' tests/unit/test_chunk_manifest.py && sed -n '200,245p' tests/unit/test_chunk_manifest.py && sed -n '1,120p' tests/unit/test_chunking.py
```

I'll use those fixtures to add a real chunker-to-lineage integration test.

## User

"""Tests for the specialized chunk-manifest contract."""

import json

import pytest

from cics.corpus.chunk_manifest import (
    ChunkManifestValidationError,
    chunk_manifest_hash,
    serialize_chunk_manifest_records,
    validate_chunk_manifest,
    validate_chunk_manifest_lineage,
)
from cics.provenance import blake3_hex, chunk_id, chunk_manifest_id


DOCUMENT_ID = "doc_" + "a" * 64
MESSAGE_ID = "msg_" + "b" * 64
SOURCE_ID = "src_" + "c" * 64
POLICY_HASH = "d" * 64


def message_record(content="hello world"):
    return {
        "schema_id": "cics.message_record.v1",
        "schema_version": 1,
        "message_id": MESSAGE_ID,
        "document_id": DOCUMENT_ID,
        "source_order": 0,
        "role": "user",
        "content": content,
        "content_hash": blake3_hex(content.encode("utf-8")),
        "source_locator": {"locator_type": "test", "value": "message-1"},
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }


def chunk_record(content="hello", start=0, end=5):
    spans = [{
        "message_id": MESSAGE_ID,
        "start_offset": start,
        "end_offset": end,
    }]
    content_hash = __import__(
        "cics.provenance.hashing", fromlist=["blake3_hex"]
    ).blake3_hex(content.encode("utf-8"))
    fields = {
        "document_id": DOCUMENT_ID,
        "source_spans": spans,
        "content_hash": content_hash,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
    }
    return {
        "schema_id": "cics.chunk_record.v1",
        "schema_version": 1,
        "chunk_id": chunk_id(**fields),
        "document_id": DOCUMENT_ID,
        "chunk_ordinal": 0,
        "source_spans": spans,
        "content": content,
        "content_hash": content_hash,
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": POLICY_HASH,
    }


def metadata_for(data):
    fields = {
        "source_manifest_id": "mft_" + "1" * 64,
        "source_manifest_hash": "2" * 64,
        "document_manifest_id": "mft_" + "3" * 64,
        "document_manifest_hash": "4" * 64,
        "message_manifest_id": "mft_" + "5" * 64,
        "message_manifest_hash": "6" * 64,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
        "record_schema_id": "cics.chunk_record.v1",
    }
    return {
        "manifest_id": chunk_manifest_id(**fields),
        "manifest_schema_id": "cics.chunks_manifest.v1",
        "manifest_version": "1",
        "manifest_hash": chunk_manifest_hash(data),
        "record_count": 1 if data else 0,
        "record_schema_id": fields["record_schema_id"],
        "source_manifest_id": fields["source_manifest_id"],
        "source_manifest_hash": fields["source_manifest_hash"],
        "document_manifest_id": fields["document_manifest_id"],
        "document_manifest_hash": fields["document_manifest_hash"],
        "message_manifest_id": fields["message_manifest_id"],
        "message_manifest_hash": fields["message_manifest_hash"],
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": fields["chunk_policy_hash"],
        "created_at_utc": "2026-11-29T12:00:00Z",
    }


def test_chunk_jsonl_is_canonical_and_schema_ordered():
    record = chunk_record()
    data = serialize_chunk_manifest_records([record])

    assert data.startswith(b'{"schema_id":"cics.chunk_record.v1"')
    assert data.endswith(b"\n")
    assert data.count(b"\n") == 1
    assert json.loads(data)["chunk_id"] == record["chunk_id"]


def test_empty_chunk_manifest_serializes_to_empty_bytes():
    assert serialize_chunk_manifest_records([]) == b""
        "chunk_ordinal": 0,
        "source_spans": spans,
        "content": content,
        "content_hash": content_hash,
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": POLICY_HASH,
    }


def test_chunk_lineage_reconstructs_multiple_message_spans():
    second_id = "msg_" + "d" * 64
    messages = [
        message_record("hello"),
        {
            **message_record("world"),
            "message_id": second_id,
            "source_order": 1,
        },
    ]
    spans = [
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
        {"message_id": second_id, "start_offset": 0, "end_offset": 5},
    ]
    record = chunk_record_from_spans(spans, "hello\nworld")
    data = serialize_chunk_manifest_records([record])

    validate_chunk_manifest_lineage(metadata_for(data), data, messages)


def test_chunk_lineage_rejects_content_not_reconstructed_from_spans():
    second_id = "msg_" + "d" * 64
    messages = [
        message_record("hello"),
        {
            **message_record("world"),
            "message_id": second_id,
            "source_order": 1,
        },
    ]
    spans = [
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
        {"message_id": second_id, "start_offset": 0, "end_offset": 5},
    ]
    record = chunk_record_from_spans(spans, "helloworld")
    data = serialize_chunk_manifest_records([record])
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

## Assistant

The manifest helpers provide everything needed: `serialize_chunk_manifest_records()`, `metadata_for()`, and `validate_chunk_manifest_lineage()`.

The integration test should use schema-valid message IDs and complete message records, then verify that every generated chunk reconstructs from its source spans. First, retrieve the exact chunker call signature and test fixture:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -nE '^def (build_chunk_records|make_chunks|chunk_fixture|message_record|node|graph)' src/cics/corpus/chunking.py tests/unit/test_chunking.py && sed -n '210,360p' tests/unit/test_chunking.py && sed -n '1,260p' src/cics/corpus/chunking.py
```

Then I can give you one guarded patch that adds the integration coverage without duplicating or weakening existing validation.

## User

src/cics/corpus/chunking.py:168:**def build_chunk_records**( \
tests/unit/test_chunking.py:9:**def node**(node_id, parent_id, message_id=None): \
tests/unit/test_chunking.py:27:**def graph**(current_node_id): \
tests/unit/test_chunking.py:248:**def chunk_fixture**(messages, \*, current="n-last"): \
tests/unit/test_chunking.py:283:**def make_chunks**(messages, \*, maximum=4000, overlap=400): \
def test_multiple_assistant_continuations_preserve_turn_until_fallback_user(): \
&#x20;   from cics.corpus.chunking import conversational_turns \
&#x20;\
&#x20;   messages = [ \
&#x20;       turn_message("u1", "user"), \
&#x20;       turn_message("a1", "assistant", False), \
&#x20;       turn_message("a2", "assistant"), \
&#x20;       turn_message("u2", "user"), \
&#x20;       turn_message("a3", "assistant", True), \
&#x20;   ] \
&#x20;\
&#x20;   assert [ \
&#x20;       [item["message_id"] for item in turn] \
&#x20;       for turn in conversational_turns(messages) \
&#x20;   ] == [["u1", "a1", "a2"], ["u2", "a3"]] \
&#x20;\
&#x20;\
def test_non_conversational_roles_do_not_interrupt_turns(): \
&#x20;   from cics.corpus.chunking import conversational_turns \
&#x20;\
&#x20;   messages = [ \
&#x20;       turn_message("u1", "user"), \
&#x20;       turn_message("tool", "tool"), \
&#x20;       turn_message("a1", "assistant", True), \
&#x20;   ] \
&#x20;\
&#x20;   assert [ \
&#x20;       [item["message_id"] for item in turn] \
&#x20;       for turn in conversational_turns(messages) \
&#x20;   ] == [["u1", "a1"]] \
&#x20;\
&#x20;\
def test_empty_message_sequence_has_no_turns(): \
&#x20;   from cics.corpus.chunking import conversational_turns \
&#x20;\
&#x20;   assert conversational_turns([]) == () \
&#x20;\
&#x20;\
def chunk_fixture(messages, \*, current="n-last"): \
&#x20;   from cics.provenance.identity import node_id \
&#x20;\
&#x20;   nodes = [] \
&#x20;   records = [] \
&#x20;   parent = None \
&#x20;   for index, item in enumerate(messages): \
&#x20;       node_identifier = f"n-{index}" \
&#x20;       message_identifier = f"m-{index}" \
&#x20;       nodes.append(node(node_identifier, parent, message_identifier)) \
&#x20;       record = { \
&#x20;           "message_id": message_identifier, \
&#x20;           "document_id": DOCUMENT_ID, \
&#x20;           "role": item["role"], \
&#x20;           "content": item["content"], \
&#x20;           "metadata": item.get("metadata", {}), \
&#x20;           "source_order": index, \
&#x20;       } \
&#x20;       records.append(record) \
&#x20;       parent = node_identifier \
&#x20;\
&#x20;   if current == "n-last": \
&#x20;       current = f"n-{len(messages) - 1}" if messages else None \
&#x20;\
&#x20;   return ( \
&#x20;       { \
&#x20;           "document_id": DOCUMENT_ID, \
&#x20;           "source_id": "src\_" + "b" \* 64, \
&#x20;       }, \
&#x20;       graph(current), \
&#x20;       nodes, \
&#x20;       records, \
&#x20;   ) \
&#x20;\
&#x20;\
def make_chunks(messages, \*, maximum=4000, overlap=400): \
&#x20;   from cics.corpus.chunking import build_chunk_records \
&#x20;\
&#x20;   document, graph_record, nodes, records = chunk_fixture(messages) \
&#x20;   return build_chunk_records( \
&#x20;       document_record=document, \
&#x20;       graph_record=graph_record, \
&#x20;       node_records=nodes, \
&#x20;       message_records=records, \
&#x20;       chunker_id="cics.chat_chunker", \
&#x20;       chunker_version="1", \
&#x20;       max_chunk_codepoints=maximum, \
&#x20;       max_overlap_codepoints=min(overlap, max(0, maximum - 1)), \
&#x20;       chunk_policy_hash="c" \* 64, \
&#x20;   ) \
&#x20;\
&#x20;\
def test_build_chunk_records_preserves_complete_turns(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
&#x20;       {"role": "user", "content": "Next question", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}}, \
&#x20;   ], maximum=41) \
&#x20;\
&#x20;   assert len(chunks) == 1 \
&#x20;   assert chunks[0]["content"] == ( \
&#x20;       "Question\nAnswer\nNext question\nNext answer" \
&#x20;   ) \
&#x20;   assert chunks[0]["chunk_ordinal"] == 0 \
&#x20;\
&#x20;\
def test_build_chunk_records_starts_new_chunk_between_complete_turns(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "Question one", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer one", "metadata": {"end_turn": True}}, \
&#x20;       {"role": "user", "content": "Question two", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer two", "metadata": {"end_turn": True}}, \
&#x20;   ], maximum=25) \
&#x20;\
&#x20;   assert [item["content"] for item in chunks] == [ \
&#x20;       "Question one\nAnswer one", \
&#x20;       "Question two\nAnswer two", \
&#x20;   ] \
&#x20;\
&#x20;\
def test_build_chunk_records_splits_oversized_message_at_codepoint_offsets(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "abcdefghij", "metadata": {}}, \
&#x20;   ], maximum=4) \
&#x20;\
&#x20;   assert [item["content"] for item in chunks] == ["abcd", "efgh", "ij"] \
&#x20;   assert [ \
&#x20;       ( \
&#x20;           item["source_spans"][0]["start_offset"], \
&#x20;           item["source_spans"][0]["end_offset"], \
&#x20;       ) \
&#x20;       for item in chunks \
&#x20;   ] == [(0, 4), (4, 8), (8, 10)] \
&#x20;\
&#x20;\
def test_build_chunk_records_uses_unicode_codepoint_offsets(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "A🙂BC", "metadata": {}}, \
&#x20;   ], maximum=2) \
&#x20;\
&#x20;   assert [item["content"] for item in chunks] == ["A🙂", "BC"] \
&#x20;   assert chunks[0]["source_spans"] == [{ \
&#x20;       "message_id": "m-0", \
&#x20;       "start_offset": 0, \
&#x20;       "end_offset": 2, \
&#x20;   }] \
&#x20;\
&#x20;\
def test_build_chunk_records_has_deterministic_identity(): \
&#x20;   messages = [ \
&#x20;       {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
"""Deterministic chunking primitives for conversational corpora.""" \
&#x20;\
from \_\_future\_\_ import annotations \
&#x20;\
from collections.abc import Iterable, Mapping \
from typing import Any \
&#x20;\
&#x20;\
class ChunkingError(ValueError): \
&#x20;   """Raised when chunking inputs cannot be represented safely.""" \
&#x20;\
&#x20;\
def active_branch_messages( \
&#x20;   \*, \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
) -> tuple[Mapping[str, Any], ...]\: \
&#x20;   """Return user and assistant messages on the active root-to-current path. \
&#x20;\
&#x20;   Structural graph nodes are traversed but do not emit messages. The graph's \
&#x20;   parent chain determines branch membership and message order. \
&#x20;   """ \
&#x20;\
&#x20;   current_node_id = graph_record.get("current_node_id") \
&#x20;   if current_node_id is None: \
&#x20;       return () \
&#x20;\
&#x20;   document_id = graph_record.get("document_id") \
&#x20;   node_by_id: dict[str, Mapping[str, Any]] = {} \
&#x20;   for node in node_records: \
&#x20;       node_id = node.get("node_id") \
&#x20;       if not isinstance(node_id, str) or not node_id: \
&#x20;           raise ChunkingError("Graph node has an invalid node_id") \
&#x20;       if node_id in node_by_id: \
&#x20;           raise ChunkingError(f"Duplicate graph node_id: {node_id!r}") \
&#x20;       if node.get("document_id") != document_id: \
&#x20;           raise ChunkingError( \
&#x20;               f"Graph node {node_id!r} belongs to another document" \
&#x20;           ) \
&#x20;       node_by_id[node_id] = node \
&#x20;\
&#x20;   message_by_id: dict[str, Mapping[str, Any]] = {} \
&#x20;   for message in message_records: \
&#x20;       message_id = message.get("message_id") \
&#x20;       if not isinstance(message_id, str) or not message_id: \
&#x20;           raise ChunkingError("Message has an invalid message_id") \
&#x20;       if message_id in message_by_id: \
&#x20;           raise ChunkingError(f"Duplicate message_id: {message_id!r}") \
&#x20;       if message.get("document_id") != document_id: \
&#x20;           raise ChunkingError( \
&#x20;               f"Message {message_id!r} belongs to another document" \
&#x20;           ) \
&#x20;       message_by_id[message_id] = message \
&#x20;\
&#x20;   if current_node_id not in node_by_id: \
&#x20;       raise ChunkingError( \
&#x20;           f"Active current_node_id {current_node_id!r} is missing" \
&#x20;       ) \
&#x20;\
&#x20;   reverse_path: list[Mapping[str, Any]] = [] \
&#x20;   visited: set[str] = set() \
&#x20;   node_id: str | None = current_node_id \
&#x20;\
&#x20;   while node_id is not None: \
&#x20;       if node_id in visited: \
&#x20;           raise ChunkingError( \
&#x20;               f"Cycle detected in active ancestry at node {node_id!r}" \
&#x20;           ) \
&#x20;       visited.add(node_id) \
&#x20;\
&#x20;       node = node_by_id.get(node_id) \
&#x20;       if node is None: \
&#x20;           raise ChunkingError( \
&#x20;               f"Active ancestry references missing node {node_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       reverse_path.append(node) \
&#x20;       parent_id = node.get("parent_node_id") \
&#x20;       if parent_id is not None and not isinstance(parent_id, str): \
&#x20;           raise ChunkingError( \
&#x20;               f"Node {node_id!r} has an invalid parent_node_id" \
&#x20;           ) \
&#x20;       node_id = parent_id \
&#x20;\
&#x20;   active_messages: list[Mapping[str, Any]] = [] \
&#x20;   for node in reversed(reverse_path): \
&#x20;       message_id = node.get("message_id") \
&#x20;       if message_id is None: \
&#x20;           continue \
&#x20;\
&#x20;       message = message_by_id.get(message_id) \
&#x20;       if message is None: \
&#x20;           raise ChunkingError( \
&#x20;               f"Active graph node references missing message {message_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       if message.get("role") in {"user", "assistant"}: \
&#x20;           active_messages.append(message) \
&#x20;\
&#x20;   return tuple(active_messages) \
&#x20;\
&#x20;\
def conversational_turns( \
&#x20;   messages: Iterable[Mapping[str, Any]], \
) -> tuple[tuple[Mapping[str, Any], ...], ...]\: \
&#x20;   """Group active-branch messages into deterministic conversational turns. \
&#x20;\
&#x20;   An assistant end_turn=True closes the current turn. Explicit False keeps \
&#x20;   the turn open. Missing or non-boolean end_turn uses the next user message \
&#x20;   as the fallback boundary. \
&#x20;   """ \
&#x20;\
&#x20;   turns: list[tuple[Mapping[str, Any], ...]] = [] \
&#x20;   current: list[Mapping[str, Any]] = [] \
&#x20;   fallback_boundary = False \
&#x20;\
&#x20;   for message in messages: \
&#x20;       role = message.get("role") \
&#x20;       if role not in {"user", "assistant"}: \
&#x20;           continue \
&#x20;\
&#x20;       if role == "user" and current and fallback_boundary: \
&#x20;           turns.append(tuple(current)) \
&#x20;           current = [] \
&#x20;           fallback_boundary = False \
&#x20;\
&#x20;       current.append(message) \
&#x20;\
&#x20;       if role == "assistant": \
&#x20;           end_turn = message.get("metadata", {}).get("end_turn") \
&#x20;           if isinstance(end_turn, bool): \
&#x20;               if end_turn: \
&#x20;                   turns.append(tuple(current)) \
&#x20;                   current = [] \
&#x20;               fallback_boundary = False \
&#x20;           else: \
&#x20;               fallback_boundary = True \
&#x20;\
&#x20;   if current: \
&#x20;       turns.append(tuple(current)) \
&#x20;\
&#x20;   return tuple(turns) \
&#x20;\
&#x20;\
def \_render_segments( \
&#x20;   segments: list[tuple[Mapping[str, Any], int, int]], \
) -> str: \
&#x20;   return "\n".join( \
&#x20;       message["content"][start:end] \
&#x20;       for message, start, end in segments \
&#x20;   ) \
&#x20;\
&#x20;\
def \_split_oversized_message( \
&#x20;   message: Mapping[str, Any], \
&#x20;   max_codepoints: int, \
) -> list[tuple[Mapping[str, Any], int, int]]\: \
&#x20;   content = message.get("content") \
&#x20;   if not isinstance(content, str): \
&#x20;       raise ChunkingError("Message content must be a string") \
&#x20;   return [ \
&#x20;       (message, start, min(start + max_codepoints, len(content))) \
&#x20;       for start in range(0, len(content), max_codepoints) \
&#x20;   ] \
&#x20;\
&#x20;\
def build_chunk_records( \
&#x20;   \*, \
&#x20;   document_record: Mapping[str, Any], \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   max_chunk_codepoints: int, \
&#x20;   max_overlap_codepoints: int, \
&#x20;   chunk_policy_hash: str, \
) -> tuple[dict[str, Any], ...]\: \
&#x20;   """Build deterministic chunk records from one parsed conversation. \
&#x20;\
&#x20;   Complete turns are kept together when they fit. Oversized turns are split \
&#x20;   at message boundaries, then at content boundaries. This initial version \
&#x20;   uses no overlap; the configured overlap is treated as a maximum. \
&#x20;   """ \
&#x20;\
&#x20;   from cics.provenance.hashing import blake3_hex \
&#x20;   from cics.provenance.identity import chunk_id \
&#x20;\
&#x20;   if max_chunk_codepoints < 1: \
&#x20;       raise ChunkingError("max_chunk_codepoints must be positive") \
&#x20;   if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints: \
&#x20;       raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints") \
&#x20;   if not chunker_id or not chunker_version or not chunk_policy_hash: \
&#x20;       raise ChunkingError("Chunker identity and policy hash must be non-empty") \
&#x20;\
&#x20;   document_id = document_record.get("document_id") \
&#x20;   if graph_record.get("document_id") != document_id: \
&#x20;       raise ChunkingError("Graph and document IDs do not match") \
&#x20;\
&#x20;   active_messages = active_branch_messages( \
&#x20;       graph_record=graph_record, \
&#x20;       node_records=node_records, \
&#x20;       message_records=message_records, \
&#x20;   ) \
&#x20;   turns = conversational_turns(active_messages) \
&#x20;\
&#x20;   completed: list[list[tuple[Mapping[str, Any], int, int]]] = [] \
&#x20;   current: list[tuple[Mapping[str, Any], int, int]] = [] \
&#x20;\
&#x20;   def flush() -> None: \
&#x20;       nonlocal current \
&#x20;       if current: \
&#x20;           completed.append(current) \
&#x20;           current = [] \
&#x20;\
&#x20;   for turn in turns: \
&#x20;       turn_segments: list[tuple[Mapping[str, Any], int, int]] = [] \
&#x20;       for message in turn: \
&#x20;           content = message.get("content") \
&#x20;           if not isinstance(content, str): \
&#x20;               raise ChunkingError("Message content must be a string") \
&#x20;           if content: \
&#x20;               turn_segments.append((message, 0, len(content))) \
&#x20;\
&#x20;       if not turn_segments: \
&#x20;           continue \
&#x20;\
&#x20;       turn_size = len(\_render_segments(turn_segments)) \
&#x20;       if turn_size <= max_chunk_codepoints: \
&#x20;           if current and len(\_render_segments(current + turn_segments)) > max_chunk_codepoints: \
&#x20;               flush() \
&#x20;           current.extend(turn_segments) \
&#x20;           continue \
&#x20;\
&#x20;       # An oversized turn starts a new chunk sequence. Keep each complete \
&#x20;       # message intact where possible; split only messages that exceed the \
&#x20;       # configured content limit. \
&#x20;       flush() \
&#x20;       for message, start, end in turn_segments: \
&#x20;           message_size = end - start \
&#x20;           if message_size > max_chunk_codepoints: \
&#x20;               flush() \
&#x20;               for piece_start in range(start, end, max_chunk_codepoints): \
&#x20;                   completed.append([( \
&#x20;                       message, \
&#x20;                       piece_start, \
&#x20;                       min(piece_start + max_chunk_codepoints, end), \
&#x20;                   )]) \
&#x20;               continue \
&#x20;\
&#x20;           candidate = current + [(message, start, end)] \
&#x20;           if current and len(\_render_segments(candidate)) > max_chunk_codepoints: \
&#x20;               flush() \
&#x20;           current.append((message, start, end)) \
&#x20;\
&#x20;   flush() \
&#x20;\
&#x20;   records: list[dict[str, Any]] = [] \
&#x20;   for ordinal, segments in enumerate(completed):\
&#x20;\
&#x20;

## Assistant

The current test fixtures use IDs such as `m-0`, which are intentionally lightweight but invalid under the production JSON schemas. The integration test needs schema-valid IDs and complete message records.

Run this final targeted inspection:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '250,360p' src/cics/corpus/chunking.py && grep -nE '^def (message_id|document_id|chunk_id)|message_id' src/cics/provenance/identity.py | head -35 && sed -n '45,110p' tests/unit/test_chunk_manifest.py
```

I’ll use the existing identity functions and manifest helpers to build the integration test, leaving the lightweight unit fixtures unchanged.

## User

continue

            candidate = current + [(message, start, end)]
            if current and len(_render_segments(candidate)) > max_chunk_codepoints:
                flush()
            current.append((message, start, end))

    flush()

    records: list[dict[str, Any]] = []
    for ordinal, segments in enumerate(completed):
        content = _render_segments(segments)
        if not content:
            continue

        source_spans = [
            {
                "message_id": message["message_id"],
                "start_offset": start,
                "end_offset": end,
            }
            for message, start, end in segments
        ]
        content_hash = blake3_hex(content.encode("utf-8"))
        identifier = chunk_id(
            document_id=document_id,
            source_spans=source_spans,
            content_hash=content_hash,
            chunker_id=chunker_id,
            chunker_version=chunker_version,
            chunk_policy_hash=chunk_policy_hash,
        )

        record: dict[str, Any] = {
            "schema_id": "cics.chunk_record.v1",
            "schema_version": 1,
            "chunk_id": identifier,
            "document_id": document_id,
            "chunk_ordinal": len(records),
            "source_spans": source_spans,
            "content": content,
            "content_hash": content_hash,
            "chunker_id": chunker_id,
            "chunker_version": chunker_version,
            "chunk_policy_hash": chunk_policy_hash,
            "character_count": len(content),
        }
        source_id = document_record.get("source_id")
        if source_id is not None:
            record["source_id"] = source_id
        records.append(record)

    return tuple(records)
39:def document_id_from_native(
51:def document_id_from_fingerprint(
124:def message_id(document_id: str, native_or_deterministic_locator: str) -> str:
132:def chunk_id(
    content_hash = __import__(
        "cics.provenance.hashing", fromlist=["blake3_hex"]
    ).blake3_hex(content.encode("utf-8"))
    fields = {
        "document_id": DOCUMENT_ID,
        "source_spans": spans,
        "content_hash": content_hash,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
    }
    return {
        "schema_id": "cics.chunk_record.v1",
        "schema_version": 1,
        "chunk_id": chunk_id(**fields),
        "document_id": DOCUMENT_ID,
        "chunk_ordinal": 0,
        "source_spans": spans,
        "content": content,
        "content_hash": content_hash,
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": POLICY_HASH,
    }


def metadata_for(data):
    fields = {
        "source_manifest_id": "mft_" + "1" * 64,
        "source_manifest_hash": "2" * 64,
        "document_manifest_id": "mft_" + "3" * 64,
        "document_manifest_hash": "4" * 64,
        "message_manifest_id": "mft_" + "5" * 64,
        "message_manifest_hash": "6" * 64,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
        "record_schema_id": "cics.chunk_record.v1",
    }
    return {
        "manifest_id": chunk_manifest_id(**fields),
        "manifest_schema_id": "cics.chunks_manifest.v1",
        "manifest_version": "1",
        "manifest_hash": chunk_manifest_hash(data),
        "record_count": 1 if data else 0,
        "record_schema_id": fields["record_schema_id"],
        "source_manifest_id": fields["source_manifest_id"],
        "source_manifest_hash": fields["source_manifest_hash"],
        "document_manifest_id": fields["document_manifest_id"],
        "document_manifest_hash": fields["document_manifest_hash"],
        "message_manifest_id": fields["message_manifest_id"],
        "message_manifest_hash": fields["message_manifest_hash"],
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": fields["chunk_policy_hash"],
        "created_at_utc": "2026-11-29T12:00:00Z",
    }


def test_chunk_jsonl_is_canonical_and_schema_ordered():
    record = chunk_record()
    data = serialize_chunk_manifest_records([record])

    assert data.startswith(b'{"schema_id":"cics.chunk_record.v1"')
    assert data.endswith(b"\n")
    assert data.count(b"\n") == 1

## Assistant

The chunk-record builder is ready for an end-to-end contract test. I’ll add it to `test_chunk_manifest.py`, where the existing schema-valid message fixture and manifest metadata helper can be reused.

The test will cover the full path: active-branch selection → chunk generation → canonical JSONL serialization → manifest and lineage validation. It will not alter production code or the existing lightweight chunking fixtures. 

Run this guarded patch and focused test:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_chunk_manifest.py")
text = path.read_text()

if "from cics.corpus.chunking import build_chunk_records" not in text:
    anchor = "from cics.corpus.chunk_manifest import ("
    if text.count(anchor) != 1:
        raise SystemExit("Could not uniquely locate import block")
    text = text.replace(
        anchor,
        "from cics.corpus.chunking import build_chunk_records\n" + anchor,
        1,
    )

test = '''

def test_chunker_output_passes_manifest_and_lineage_validation():
    first_id = "msg_" + "e" * 64
    second_id = "msg_" + "f" * 64

    messages = [
        {
            **message_record("Question"),
            "message_id": first_id,
        },
        {
            **message_record("Answer"),
            "message_id": second_id,
            "source_order": 1,
            "role": "assistant",
            "metadata": {"end_turn": True},
        },
    ]

    nodes = [
        {
            "node_id": "node-1",
            "document_id": DOCUMENT_ID,
            "parent_node_id": None,
            "message_id": first_id,
        },
        {
            "node_id": "node-2",
            "document_id": DOCUMENT_ID,
            "parent_node_id": "node-1",
            "message_id": second_id,
        },
    ]

    chunks = build_chunk_records(
        document_record={
            "document_id": DOCUMENT_ID,
            "source_id": SOURCE_ID,
        },
        graph_record={
            "document_id": DOCUMENT_ID,
            "current_node_id": "node-2",
        },
        node_records=nodes,
        message_records=messages,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        max_chunk_codepoints=1000,
        max_overlap_codepoints=0,
        chunk_policy_hash=POLICY_HASH,
    )

    assert len(chunks) == 1
    assert chunks[0]["content"] == "Question\\\\nAnswer"

    data = serialize_chunk_manifest_records(chunks)
    validate_chunk_manifest_lineage(metadata_for(data), data, messages)
'''

if "test_chunker_output_passes_manifest_and_lineage_validation" not in text:
    text = text.rstrip() + test + "\\n"

path.write_text(text)
PY
.venv/bin/python -m pytest tests/unit/test_chunk_manifest.py tests/unit/test_chunking.py -q
```

Paste the test output.

## User

\========================================================================== ERRORS ========================================================================== \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ ERROR collecting tests/unit/test_chunk_manifest.py \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
.venv/lib/python3.14/site-packages/\_pytest/python.py:528: in importtestmodule \
&#x20;   mod = import_path( \
.venv/lib/python3.14/site-packages/\_pytest/pathlib.py:640: in import_path \
&#x20;   importlib.import_module(module_name) \
/usr/lib/python3.14/importlib/\_\_init\_\_.py:88: in import_module \
&#x20;   return \_bootstrap.\_gcd_import(name[level:], package, level) \
&#x20;          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
\<frozen importlib.\_bootstrap>:1406: in \_gcd_import \
&#x20;   ??? \
\<frozen importlib.\_bootstrap>:1371: in \_find_and_load \
&#x20;   ??? \
\<frozen importlib.\_bootstrap>:1342: in \_find_and_load_unlocked \
&#x20;   ??? \
\<frozen importlib.\_bootstrap>:938: in \_load_unlocked \
&#x20;   ??? \
.venv/lib/python3.14/site-packages/\_pytest/assertion/rewrite.py:176: in exec_module \
&#x20;   source_hash, co = \_rewrite_test(fn, self.config) \
&#x20;                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
.venv/lib/python3.14/site-packages/\_pytest/assertion/rewrite.py:339: in \_rewrite_test \
&#x20;   tree = ast.parse(source, filename=strfn) \
&#x20;          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
/usr/lib/python3.14/ast.py:46: in parse \
&#x20;   return compile(source, filename, mode, flags, \
E     File "/run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system/tests/unit/test_chunk_manifest.py", line 400 \
E       \n \
E        ^ \
E   SyntaxError: unexpected character after line continuation character \
**================================================================= short test summary info ==================================================================** \
ERROR tests/unit/test_chunk_manifest.py \
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! \
**1 error** in 0.35s\
&#x20;\
&#x20;

## Assistant

The failure is a syntax error in the test file, not a chunker or validator failure. The patch inserted a literal `\n` sequence outside a Python string at the end of the file. I’ll inspect that exact tail and repair only the malformed insertion.Run this to show the malformed ending and its surrounding lines:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && nl -ba tests/unit/test_chunk_manifest.py | tail -65
```

Paste the output; I’ll give you a precise repair command rather than risk changing valid tests.

## User

336      record = chunk_record_from_spans(spans, "world\nhello")
   337      data = serialize_chunk_manifest_records([record])
   338
   339      with pytest.raises(ChunkManifestValidationError, match="out of source order"):
   340          validate_chunk_manifest_lineage(
   341              metadata_for(data), data, [message_record("hello world")]
   342          )
   343
   344  def test_chunker_output_passes_manifest_and_lineage_validation():
   345      first_id = "msg_" + "e" * 64
   346      second_id = "msg_" + "f" * 64
   347
   348      messages = [
   349          {
   350              **message_record("Question"),
   351              "message_id": first_id,
   352          },
   353          {
   354              **message_record("Answer"),
   355              "message_id": second_id,
   356              "source_order": 1,
   357              "role": "assistant",
   358              "metadata": {"end_turn": True},
   359          },
   360      ]
   361
   362      nodes = [
   363          {
   364              "node_id": "node-1",
   365              "document_id": DOCUMENT_ID,
   366              "parent_node_id": None,
   367              "message_id": first_id,
   368          },
   369          {
   370              "node_id": "node-2",
   371              "document_id": DOCUMENT_ID,
   372              "parent_node_id": "node-1",
   373              "message_id": second_id,
   374          },
   375      ]
   376
   377      chunks = build_chunk_records(
   378          document_record={
   379              "document_id": DOCUMENT_ID,
   380              "source_id": SOURCE_ID,
   381          },
   382          graph_record={
   383              "document_id": DOCUMENT_ID,
   384              "current_node_id": "node-2",
   385          },
   386          node_records=nodes,
   387          message_records=messages,
   388          chunker_id="cics.chat_chunker",
   389          chunker_version="1",
   390          max_chunk_codepoints=1000,
   391          max_overlap_codepoints=0,
   392          chunk_policy_hash=POLICY_HASH,
   393      )
   394
   395      assert len(chunks) == 1
   396      assert chunks[0]["content"] == "Question\\nAnswer"
   397
   398      data = serialize_chunk_manifest_records(chunks)
   399      validate_chunk_manifest_lineage(metadata_for(data), data, messages)
   400  \n

## Assistant

The tail confirms two issues: line 400 is a stray literal `\n`, and line 396 currently expects the two characters `\` and `n` rather than an actual newline. I’ll correct both and rerun the focused tests.```bash id="d6m8kr"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_chunk_manifest.py")
lines = path.read_text().splitlines()

if lines[-1].strip() == r"\n":
    lines.pop()

for i, line in enumerate(lines):
    if 'assert chunks[0]["content"] ==' in line:
        lines[i] = '    assert chunks[0]["content"] == "Question\\nAnswer"'

path.write_text("\n".join(lines) + "\n")
PY
.venv/bin/python -m pytest tests/unit/test_chunk_manifest.py tests/unit/test_chunking.py -q
```

Paste the result.
