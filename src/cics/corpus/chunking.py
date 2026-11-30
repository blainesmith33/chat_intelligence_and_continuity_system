"""Deterministic chunking primitives for conversational corpora."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cics.corpus.retrieval_policy import evaluate_message_eligibility


class ChunkingError(ValueError):
    """Raised when chunking inputs cannot be represented safely."""


def active_branch_messages(
    *,
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> tuple[Mapping[str, Any], ...]:
    """Return user and assistant messages on the active root-to-current path.

    Structural graph nodes are traversed but do not emit messages. The graph's
    parent chain determines branch membership and message order.
    """

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is None:
        return ()

    document_id = graph_record.get("document_id")
    node_by_id: dict[str, Mapping[str, Any]] = {}
    for node in node_records:
        node_id = node.get("node_id")
        if not isinstance(node_id, str) or not node_id:
            raise ChunkingError("Graph node has an invalid node_id")
        if node_id in node_by_id:
            raise ChunkingError(f"Duplicate graph node_id: {node_id!r}")
        if node.get("document_id") != document_id:
            raise ChunkingError(
                f"Graph node {node_id!r} belongs to another document"
            )
        node_by_id[node_id] = node

    message_by_id: dict[str, Mapping[str, Any]] = {}
    for message in message_records:
        message_id = message.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ChunkingError("Message has an invalid message_id")
        if message_id in message_by_id:
            raise ChunkingError(f"Duplicate message_id: {message_id!r}")
        if message.get("document_id") != document_id:
            raise ChunkingError(
                f"Message {message_id!r} belongs to another document"
            )
        message_by_id[message_id] = message

    if current_node_id not in node_by_id:
        raise ChunkingError(
            f"Active current_node_id {current_node_id!r} is missing"
        )

    reverse_path: list[Mapping[str, Any]] = []
    visited: set[str] = set()
    node_id: str | None = current_node_id

    while node_id is not None:
        if node_id in visited:
            raise ChunkingError(
                f"Cycle detected in active ancestry at node {node_id!r}"
            )
        visited.add(node_id)

        node = node_by_id.get(node_id)
        if node is None:
            raise ChunkingError(
                f"Active ancestry references missing node {node_id!r}"
            )

        reverse_path.append(node)
        parent_id = node.get("parent_node_id")
        if parent_id is not None and not isinstance(parent_id, str):
            raise ChunkingError(
                f"Node {node_id!r} has an invalid parent_node_id"
            )
        node_id = parent_id

    active_messages: list[Mapping[str, Any]] = []
    for node in reversed(reverse_path):
        message_id = node.get("message_id")
        if message_id is None:
            continue

        message = message_by_id.get(message_id)
        if message is None:
            raise ChunkingError(
                f"Active graph node references missing message {message_id!r}"
            )

        if message.get("role") in {"user", "assistant"}:
            active_messages.append(message)

    return tuple(active_messages)


def conversational_turns(
    messages: Iterable[Mapping[str, Any]],
) -> tuple[tuple[Mapping[str, Any], ...], ...]:
    """Group active-branch messages into deterministic conversational turns.

    An assistant end_turn=True closes the current turn. Explicit False keeps
    the turn open. Missing or non-boolean end_turn uses the next user message
    as the fallback boundary.
    """

    turns: list[tuple[Mapping[str, Any], ...]] = []
    current: list[Mapping[str, Any]] = []
    fallback_boundary = False

    for message in messages:
        role = message.get("role")
        if role not in {"user", "assistant"}:
            continue

        if role == "user" and current and fallback_boundary:
            turns.append(tuple(current))
            current = []
            fallback_boundary = False

        current.append(message)

        if role == "assistant":
            metadata = message.get("metadata")
            end_turn = metadata.get("end_turn") if isinstance(metadata, Mapping) else None
            if isinstance(end_turn, bool):
                if end_turn:
                    turns.append(tuple(current))
                    current = []
                fallback_boundary = False
            else:
                fallback_boundary = True

    if current:
        turns.append(tuple(current))

    return tuple(turns)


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
    eligible_messages = tuple(
        message
        for message in active_messages
        if evaluate_message_eligibility(message).eligible
    )
    turns = conversational_turns(eligible_messages)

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
