"""Bounded reply-ancestor expansion for experimental interpretation.

Expansion uses existing indexed evidence only. It does not infer
authorization, resolve semantic ambiguity, or change retrieval rankings.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from cics.semantic_evidence import (
    EvidenceEnvelope,
    EvidenceLimits,
    build_evidence_envelope,
)

from cics.semantic_selected_evidence import SelectionReceipt


@dataclass(frozen=True)
class ExpansionLimits:
    max_ancestor_depth: int = 8
    max_added_chunks: int = 32
    max_graph_hops: int = 128

    def __post_init__(self):
        for value in (
            self.max_ancestor_depth,
            self.max_added_chunks,
            self.max_graph_hops,
        ):
            if type(value) is not int or value < 1:
                raise ValueError(
                    "Expansion limits must be positive integers"
                )


@dataclass(frozen=True)
class ExpansionEvent:
    anchor_message_id: str
    ancestor_message_id: str
    depth: int
    status: str
    chunk_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExpandedEvidence:
    envelope: EvidenceEnvelope
    ranked_chunk_ids: tuple[str, ...]
    added_chunk_ids: tuple[str, ...]
    events: tuple[ExpansionEvent, ...]
    limits: ExpansionLimits
    selection: SelectionReceipt | None = None


def _internal(message):
    return (
        message.get("content_type") in {
            "thoughts", "reasoning_recap",
        }
        or message.get("metadata", {}).get("channel")
        == "analysis"
    )


class ReplyGraph:
    """Read-only ancestry resolver with explicit integrity checks."""

    def __init__(self, messages, graph_nodes=(), max_hops=128):
        self.messages = messages
        self.nodes = {}
        self.by_message = {}
        self.max_hops = max_hops

        for node in graph_nodes:
            identifier = node["node_id"]
            message_id = node.get("message_id")

            if identifier in self.nodes:
                raise ValueError("Duplicate graph node")

            self.nodes[identifier] = node

            if message_id is not None:
                if message_id in self.by_message:
                    raise ValueError("Duplicate graph message")

                self.by_message[message_id] = node

    def parent(self, identifier):
        current = self.messages[identifier]
        node = self.by_message.get(identifier)

        if node is None:
            candidate = current.get("parent_message_id")
        else:
            if node["document_id"] != current["document_id"]:
                raise ValueError("Graph document mismatch")

            candidate = None
            visited = {node["node_id"]}
            hops = 0

            while node.get("parent_node_id") is not None:
                hops += 1

                if hops > self.max_hops:
                    raise ValueError("Graph hop limit exceeded")

                key = node["parent_node_id"]

                if key in visited:
                    raise ValueError("Graph ancestry cycle")

                visited.add(key)
                node = self.nodes.get(key)

                if node is None:
                    raise ValueError("Missing graph parent")

                if node["document_id"] != current["document_id"]:
                    raise ValueError("Cross-document graph ancestry")

                candidate = node.get("message_id")

                if candidate is not None:
                    break

        if candidate is None:
            return None

        parent = self.messages.get(candidate)

        if parent is None:
            raise ValueError("Missing canonical parent message")

        if parent["document_id"] != current["document_id"]:
            raise ValueError("Cross-document message ancestry")

        if parent["source_order"] >= current["source_order"]:
            raise ValueError("Invalid parent source order")

        return candidate

    def ancestors(self, identifier, max_depth):
        result = []
        visited = {identifier}
        cursor = identifier

        for _ in range(max_depth):
            parent = self.parent(cursor)

            if parent is None:
                break

            if parent in visited:
                raise ValueError("Message ancestry cycle")

            visited.add(parent)
            result.append(parent)
            cursor = parent

        return tuple(result)


def expand_semantic_evidence(
    retrieved_chunks: Iterable[Mapping[str, Any]],
    *,
    indexed_chunks: Iterable[Mapping[str, Any]],
    messages: Mapping[str, Mapping[str, Any]],
    graph_nodes: Iterable[Mapping[str, Any]] = (),
    expansion_limits: ExpansionLimits | None = None,
    evidence_limits: EvidenceLimits | None = None,
) -> ExpandedEvidence:
    """Append eligible indexed ancestor chunks after ranked evidence.

    Mixed-message chunks are eligible only when every source message
    belongs to the anchor's bounded ancestry and the same section.
    """
    limits = expansion_limits or ExpansionLimits()
    graph = ReplyGraph(
        messages, graph_nodes, limits.max_graph_hops,
    )

    ranked = {}
    inventory = {}
    by_message = defaultdict(list)

    for chunk in indexed_chunks:
        key = chunk["chunk_id"]

        if key in inventory:
            if inventory[key] != chunk:
                raise ValueError("Conflicting indexed chunk")
            continue

        inventory[key] = chunk

        for identifier in dict.fromkeys(
            s["message_id"] for s in chunk["source_spans"]
        ):
            by_message[identifier].append(chunk)

    for chunk in retrieved_chunks:
        key = chunk["chunk_id"]

        if key not in inventory or inventory[key] != chunk:
            raise ValueError(
                "Ranked chunk does not match indexed inventory"
            )

        if key in ranked and ranked[key] != chunk:
            raise ValueError("Conflicting ranked chunk")

        ranked[key] = chunk

    # Validate the ranked evidence before using it as graph anchors.
    initial = build_evidence_envelope(
        ranked.values(),
        messages=messages,
        limits=evidence_limits,
    )

    selected = dict(ranked)
    added = []
    events = []

    anchors = tuple(dict.fromkeys(
        (span.citation.message_id, span.section)
        for span in initial.spans
        if not _internal(messages[span.citation.message_id])
    ))

    for anchor, section in anchors:
        ancestors = graph.ancestors(
            anchor, limits.max_ancestor_depth,
        )

        allowed = {
            identifier for identifier in ancestors
            if not _internal(messages[identifier])
            and messages[identifier]["role"]
            in {"user", "assistant", "tool"}
        }

        for depth, ancestor in enumerate(ancestors, 1):
            if ancestor not in allowed:
                events.append(ExpansionEvent(
                    anchor, ancestor, depth,
                    "ineligible_source",
                ))
                continue

            eligible = []

            for chunk in by_message.get(ancestor, ()):
                source_ids = {
                    s["message_id"]
                    for s in chunk["source_spans"]
                }

                if (
                    chunk["document_id"]
                    == messages[anchor]["document_id"]
                    and chunk.get("section") == section
                    and source_ids <= allowed
                ):
                    eligible.append(chunk)

            eligible.sort(key=lambda chunk: (
                chunk["chunk_ordinal"],
                chunk["chunk_id"],
            ))

            if not eligible:
                events.append(ExpansionEvent(
                    anchor, ancestor, depth,
                    "no_eligible_indexed_chunk",
                ))
                continue

            for chunk in eligible:
                key = chunk["chunk_id"]

                if key in selected:
                    status = "already_selected"
                elif len(added) >= limits.max_added_chunks:
                    status = "expansion_limit"
                else:
                    selected[key] = chunk
                    added.append(key)
                    status = "added"

                events.append(ExpansionEvent(
                    anchor, ancestor, depth,
                    status, (key,),
                ))

    envelope = build_evidence_envelope(
        selected.values(),
        messages=messages,
        limits=evidence_limits,
    )

    return ExpandedEvidence(
        envelope=envelope,
        ranked_chunk_ids=tuple(ranked),
        added_chunk_ids=tuple(added),
        events=tuple(events),
        limits=limits,
    )
