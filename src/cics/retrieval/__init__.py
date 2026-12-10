"""Use shared RAGS candidates to reconstruct canonical conversation evidence."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rags.fusion import hybrid
from rags.lexical import build_index, lexical

from cics.corpus import (
    MANIFEST_FAMILIES,
    active_branch_messages,
    conversational_turns,
    validate_chunk_manifest_lineage,
    validate_corpus,
)
from cics.corpus.retrieval_context import adjacent_chunks, adaptive_source_context, source_context
from cics.corpus.retrieval_metadata import retrieval_content_kind

_METHODS = {
    "keyword": ("keyword", "anchor"),
    "semantic": ("semantic", "anchor"),
    "keyword_adjacent": ("keyword", "adjacent"),
    "semantic_adjacent": ("semantic", "adjacent"),
    "keyword_wide": ("keyword", "wide"),
    "semantic_wide": ("semantic", "wide"),
    "keyword_source": ("keyword", "source"),
    "semantic_source": ("semantic", "source"),
    "hybrid": ("hybrid", "anchor"),
    "hybrid_adjacent": ("hybrid", "adjacent"),
    "hybrid_source": ("hybrid", "source"),
    "hybrid_metadata": ("hybrid", "metadata"),
    "hybrid_context_ranked": ("hybrid", "context_ranked"),
    "hybrid_adaptive": ("hybrid", "adaptive"),
}
_CODE_INTENT = re.compile(
    r"\b(?:implementation|source code|code snippet|script|commands?|function definition)\b", re.I
)
_MAX_CONTEXT_CHUNKS = 12
_MAX_CONTEXT_CODEPOINTS = 16500
_SUPPORT_DEPTH = 80

Chunk = dict[str, Any]
Candidate = tuple[str, float]


@dataclass(frozen=True)
class RetrievalHit:
    anchor: Chunk
    score: float
    context: tuple[Chunk, ...]


def _rank_contexts(
    hits: list[Candidate],
    windows: Mapping[str, tuple[str, ...]],
    kinds: Mapping[str, str],
    seeks_code: bool,
) -> list[Candidate]:
    """Apply the pilot's context scoring and retain repeated windows at the end."""
    signal = dict(hits)
    scored = []
    for original_rank, (chunk_id, _) in enumerate(hits):
        window = windows[chunk_id]
        support = sorted(
            (signal[key] for key in window
             if key in signal and (not seeks_code or kinds[key] != "execution_output")),
            reverse=True,
        )
        if seeks_code:
            implementation = sorted(
                (signal[key] for key in window if key in signal and kinds[key] == "implementation"),
                reverse=True,
            )
            if implementation:
                support = implementation
        strength = sum(weight * value for weight, value in zip((1.0, 0.6, 0.35), support))
        if seeks_code and kinds[chunk_id] == "execution_output":
            strength *= 0.25
        elif seeks_code and kinds[chunk_id] == "implementation":
            strength *= 1.15
        scored.append((strength, original_rank, chunk_id, set(window)))

    distinct, repeated, covered = [], [], []
    for strength, _, chunk_id, window in sorted(scored, key=lambda item: (-item[0], item[1])):
        entry = (chunk_id, strength)
        if any(len(window & previous) / len(window | previous) >= 0.7 for previous in covered):
            repeated.append(entry)
        else:
            distinct.append(entry)
            covered.append(window)
    return distinct + repeated


class ConversationRetriever:
    """Search one canonical CICS corpus using a caller-owned RAGS dense backend.

    The optional dense callback accepts a query vector and candidate depth and
    returns ranked (chunk ID, score) pairs from the same chunk manifest. The
    optional encoder accepts plain query text. Use the retriever as a context
    manager to close its lexical index. The caller manages the dense backend.
    """

    def __init__(
        self,
        corpus: str | Path,
        *,
        dense_search: Callable[[Any, int], Sequence[Candidate]] | None = None,
        encode_query: Callable[[str], Any] | None = None,
    ) -> None:
        root = Path(corpus)
        manifests = {
            family: (
                json.loads((root / f"{family}_manifest.meta.json").read_bytes()),
                (root / f"{family}_manifest.jsonl").read_bytes(),
            )
            for family in MANIFEST_FAMILIES
        }
        validate_corpus(manifests)
        chunk_metadata = json.loads((root / "chunks_manifest.meta.json").read_bytes())
        chunk_data = (root / "chunks_manifest.jsonl").read_bytes()
        messages = [json.loads(line) for line in manifests["messages"][1].splitlines()]
        validate_chunk_manifest_lineage(chunk_metadata, chunk_data, messages)
        for family in ("sources", "documents", "messages"):
            metadata = manifests[family][0]
            prefix = family[:-1] + "_manifest"
            if any(
                chunk_metadata[f"{prefix}_{key}"] != metadata[f"manifest_{key}"]
                for key in ("id", "hash")
            ):
                raise ValueError(f"Chunk manifest lineage does not match the {family} manifest")

        chunks = [json.loads(line) for line in chunk_data.splitlines()]
        self._chunks = {record["chunk_id"]: record for record in chunks}
        self._positions = {
            (record["document_id"], record["chunk_ordinal"]): record for record in chunks
        }
        message_lookup = {record["message_id"]: record for record in messages}
        self._kinds = {
            record["chunk_id"]: retrieval_content_kind(record, message_lookup)
            for record in chunks
        }

        messages_by_document = defaultdict(list)
        nodes_by_document = defaultdict(list)
        indexed_messages = defaultdict(set)
        for record in messages:
            messages_by_document[record["document_id"]].append(record)
        for line in manifests["graph_nodes"][1].splitlines():
            node = json.loads(line)
            nodes_by_document[node["document_id"]].append(node)
        for record in chunks:
            indexed_messages[record["document_id"]].update(
                span["message_id"] for span in record["source_spans"]
            )

        self._turns = defaultdict(dict)
        for line in manifests["conversation_graphs"][1].splitlines():
            graph = json.loads(line)
            document_id = graph["document_id"]
            if document_id not in indexed_messages:
                continue
            active = active_branch_messages(
                graph_record=graph, node_records=nodes_by_document[document_id],
                message_records=messages_by_document[document_id],
            )
            indexed = indexed_messages[document_id]
            turns = conversational_turns(record for record in active if record["message_id"] in indexed)
            self._turns[document_id] = {
                record["message_id"]: number
                for number, turn in enumerate(turns) for record in turn
            }
        for document_id, indexed in indexed_messages.items():
            if not indexed <= self._turns[document_id].keys():
                raise ValueError(f"Chunk spans include messages outside the active branch of {document_id}")

        self._turns_by_chunk = {
            record["chunk_id"]: sorted({
                self._turns[record["document_id"]][span["message_id"]]
                for span in record["source_spans"]
            })
            for record in chunks
        }
        self._source_windows: dict[str, tuple[str, ...]] = {}
        self._dense_search = dense_search
        self._encode_query = encode_query
        self._lexical_index = build_index(
            (record["chunk_id"], record["content"]) for record in chunks
        )

    def __enter__(self) -> ConversationRetriever:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._lexical_index.close()

    def _source_window(self, chunk_id: str) -> tuple[str, ...]:
        if chunk_id not in self._source_windows:
            anchor = self._chunks[chunk_id]
            self._source_windows[chunk_id] = tuple(
                record["chunk_id"] for record in source_context(
                    anchor, self._positions, self._turns[anchor["document_id"]],
                    max_chunks=_MAX_CONTEXT_CHUNKS, max_codepoints=_MAX_CONTEXT_CODEPOINTS,
                )
            )
        return self._source_windows[chunk_id]

    def search(
        self,
        query: str,
        *,
        method: str = "keyword",
        limit: int = 10,
        depth: int = 80,
        query_vector: Any = None,
    ) -> tuple[RetrievalHit, ...]:
        """Return ranked source-exact results, optionally using a sealed query vector."""
        if method not in _METHODS:
            raise ValueError(f"Unknown retrieval method {method!r}")
        if limit < 1 or depth < 1:
            raise ValueError("limit and depth must be positive")
        leg, mode = _METHODS[method]
        keyword_hits = (
            [(key, -float(score)) for key, score in lexical(self._lexical_index, query, depth)]
            if leg != "semantic" else []
        )
        dense_hits = []
        if leg != "keyword":
            if self._dense_search is None:
                raise ValueError("Semantic and hybrid retrieval require a dense backend")
            if query_vector is None:
                if self._encode_query is None:
                    raise ValueError("Supply a query vector or configure a query encoder")
                query_vector = self._encode_query(query)
            dense_hits = list(self._dense_search(query_vector, depth))
            if any(key not in self._chunks for key, _ in dense_hits):
                raise ValueError("Dense backend returned a chunk outside this corpus")
        if leg == "hybrid":
            hits = hybrid(keyword_hits, dense_hits, limit=2 * depth)
        else:
            hits = keyword_hits if leg == "keyword" else dense_hits

        seeks_code = bool(_CODE_INTENT.search(query))
        windows = {}
        if mode == "metadata" and seeks_code:
            penalties = {"implementation": -20, "execution_output": 20}
            hits = [hit for _, hit in sorted(
                enumerate(hits),
                key=lambda pair: (pair[0] + penalties.get(self._kinds[pair[1][0]], 0), pair[0]),
            )]
        elif mode in {"context_ranked", "adaptive"}:
            windows = {key: self._source_window(key) for key, _ in hits}
            if mode == "adaptive":
                support = [
                    self._chunks[key] for key, _ in hits[:_SUPPORT_DEPTH]
                    if not seeks_code or self._kinds[key] != "execution_output"
                ]
                windows = {
                    key: tuple(record["chunk_id"] for record in adaptive_source_context(
                        self._chunks[key], support, self._chunks, windows, self._turns_by_chunk,
                        max_chunks=_MAX_CONTEXT_CHUNKS, max_codepoints=_MAX_CONTEXT_CODEPOINTS,
                        lock_technical_block=seeks_code and self._kinds[key] == "implementation",
                    ))
                    for key, _ in hits
                }
            hits = _rank_contexts(hits, windows, self._kinds, seeks_code)

        results = []
        for key, score in hits[:limit]:
            anchor = self._chunks[key]
            if mode in {"adjacent", "wide"}:
                context = adjacent_chunks(
                    anchor, self._positions, radius=2 if mode == "adjacent" else 4,
                )
            elif mode in {"source", "metadata"}:
                context = tuple(self._chunks[neighbor] for neighbor in self._source_window(key))
            elif mode in {"context_ranked", "adaptive"}:
                context = tuple(self._chunks[neighbor] for neighbor in windows[key])
            else:
                context = (anchor,)
            results.append(deepcopy(RetrievalHit(anchor, score, context)))
        return tuple(results)
