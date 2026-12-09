"""Conversation-local context expansion for ranked chunk references."""

from collections.abc import Mapping
from typing import Any


def _technical_block(record: Mapping[str, Any]) -> tuple[str, str, int, int] | None:
    metadata = record.get("metadata", {})
    spans = record["source_spans"]
    if len(spans) == 1 and "block_start_offset" in metadata and "block_end_offset" in metadata:
        return (
            spans[0]["message_id"], record["language"],
            metadata["block_start_offset"], metadata["block_end_offset"],
        )
    return None


def adjacent_chunks(
    anchor: Mapping[str, Any],
    by_position: Mapping[tuple[str, int], Mapping[str, Any]],
    *,
    radius: int,
) -> tuple[Mapping[str, Any], ...]:
    """Return adjacent source records in order without crossing a gap or section."""
    if radius < 0:
        raise ValueError("radius must be nonnegative")

    document_id = anchor["document_id"]
    ordinal = anchor["chunk_ordinal"]
    section = anchor.get("section")

    def neighbors(direction: int) -> list[Mapping[str, Any]]:
        records = []
        for distance in range(1, radius + 1):
            position = ordinal + direction * distance
            record = by_position.get((document_id, position))
            if (
                record is None
                or record["document_id"] != document_id
                or record["chunk_ordinal"] != position
                or record.get("section") != section
            ):
                break
            records.append(record)
        return records

    return (*reversed(neighbors(-1)), anchor, *neighbors(1))


def source_context(
    anchor: Mapping[str, Any],
    by_position: Mapping[tuple[str, int], Mapping[str, Any]],
    turn_by_message: Mapping[str, int],
    *,
    max_chunks: int,
    max_codepoints: int,
    adjacent_radius: int = 2,
) -> tuple[Mapping[str, Any], ...]:
    """Expand a hit within its source block, message, or conversational turn.

    Each result is an original chunk. The count and character limits bound
    expansion, with the anchor retained even when it alone exceeds the budget.
    """
    if max_chunks < 1 or max_codepoints < 1 or adjacent_radius < 0:
        raise ValueError("context budgets must be positive and radius nonnegative")

    def message_ids(record: Mapping[str, Any]) -> set[str]:
        return {span["message_id"] for span in record["source_spans"]}

    anchor_messages = message_ids(anchor)
    anchor_turns = {turn_by_message[m] for m in anchor_messages if m in turn_by_message}
    anchor_block = _technical_block(anchor)
    ordinal = anchor["chunk_ordinal"]
    positions = adjacent_chunks(anchor, by_position, radius=max_chunks - 1)
    first = next(i for i, record in enumerate(positions) if record is anchor)
    last = first
    total = len(anchor["content"])

    def priority(record: Mapping[str, Any]) -> int | None:
        ids = message_ids(record)
        if anchor_block is not None and _technical_block(record) == anchor_block:
            return 0
        if anchor_messages.intersection(ids):
            return 1
        if any(turn_by_message.get(m) in anchor_turns for m in ids):
            return 2
        if abs(record["chunk_ordinal"] - ordinal) <= adjacent_radius:
            return 3
        return None

    while last - first + 1 < max_chunks:
        choices = []
        for position in (first - 1, last + 1):
            if 0 <= position < len(positions):
                record = positions[position]
                size = len(record["content"])
                relation = priority(record)
                if relation is not None and total + size <= max_codepoints:
                    choices.append((relation, abs(record["chunk_ordinal"] - ordinal), position, size))
        if not choices:
            break
        _, _, position, size = min(choices)
        first = min(first, position)
        last = max(last, position)
        total += size

    return positions[first:last + 1]


def adaptive_source_context(
    anchor: Mapping[str, Any],
    ranked_support: list[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    local_windows: Mapping[str, list[str]],
    turns_by_chunk: Mapping[str, list[int]],
    *,
    max_chunks: int,
    max_codepoints: int,
    lock_technical_block: bool = False,
) -> tuple[Mapping[str, Any], ...]:
    """Use ranked evidence from separated active turns without splicing source text.

    A requested implementation can pull matching fragments from the anchor's
    original block. Otherwise, prefer supporting hits from distinct turns.
    """
    if max_chunks < 1 or max_codepoints < 1:
        raise ValueError("context budgets must be positive")

    anchor_id = anchor["chunk_id"]
    scope = anchor["document_id"], anchor.get("section")
    block = _technical_block(anchor) if lock_technical_block else None
    selected = {anchor_id: anchor}
    seed_ids = [anchor_id]
    represented_turns = set(turns_by_chunk.get(anchor_id, []))
    used = len(anchor["content"])

    def add(chunk: Mapping[str, Any]) -> bool:
        nonlocal used
        key = chunk["chunk_id"]
        if (chunk["document_id"], chunk.get("section")) != scope or key in selected:
            return False
        size = len(chunk["content"])
        if len(selected) >= max_chunks or used + size > max_codepoints:
            return False
        selected[key] = chunk
        used += size
        return True

    for support in ranked_support:
        turns = set(turns_by_chunk.get(support["chunk_id"], []))
        related = _technical_block(support) == block if block else bool(turns - represented_turns)
        if related and add(support):
            seed_ids.append(support["chunk_id"])
            represented_turns.update(turns)
            if len(seed_ids) >= (5 if block else 3):
                break

    for seed in seed_ids:
        center = by_id[seed]["chunk_ordinal"]
        candidates = (by_id[key] for key in local_windows.get(seed, []))
        for chunk in sorted(candidates, key=lambda c: (abs(c["chunk_ordinal"] - center), c["chunk_ordinal"])):
            if block is None or seed == anchor_id or _technical_block(chunk) == block:
                add(chunk)

    return tuple(sorted(selected.values(), key=lambda chunk: chunk["chunk_ordinal"]))
