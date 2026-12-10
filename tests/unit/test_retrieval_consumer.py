import json
from contextlib import closing
from functools import partial

import pytest

from cics.corpus import (
    ChunkManifestValidationError,
    build_chunk_manifest_metadata,
    build_chunk_records,
    serialize_chunk_manifest_records,
)

from test_corpus_validation import build_corpus

pytest.importorskip("rags", reason="install the CICS retrieval extra to run shared-runtime tests")

import numpy as np
from rags.vector_store import build_verified_index, dense

from cics.retrieval import ConversationRetriever, _rank_contexts


@pytest.fixture
def corpus(tmp_path):
    manifests = build_corpus()
    for family, (metadata, data) in manifests.items():
        (tmp_path / f"{family}_manifest.meta.json").write_text(json.dumps(metadata))
        (tmp_path / f"{family}_manifest.jsonl").write_bytes(data)
    chunks = build_chunk_records(
        document_record=json.loads(manifests["documents"][1]),
        graph_record=json.loads(manifests["conversation_graphs"][1]),
        node_records=[json.loads(manifests["graph_nodes"][1])],
        message_records=[json.loads(manifests["messages"][1])],
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        max_chunk_codepoints=80,
        max_overlap_codepoints=0,
        chunk_policy_hash="d" * 64,
    )
    data = serialize_chunk_manifest_records(chunks)
    refs = {
        f"{family[:-1]}_manifest_{key}": manifests[family][0][f"manifest_{key}"]
        for family in ("sources", "documents", "messages") for key in ("id", "hash")
    }
    metadata = build_chunk_manifest_metadata(
        data, **refs, chunker_id="cics.chat_chunker", chunker_version="1",
        chunk_policy_hash="d" * 64, created_at_utc="2026-11-29T12:00:00Z",
    )
    (tmp_path / "chunks_manifest.meta.json").write_text(json.dumps(metadata))
    (tmp_path / "chunks_manifest.jsonl").write_bytes(data)
    return tmp_path, chunks[0]


def test_keyword_returns_original_chunk_and_isolates_result_mutation(corpus):
    root, expected = corpus
    with ConversationRetriever(root) as retriever:
        hit, = retriever.search("fixture", method="keyword_wide")
        assert hit.context == (expected,)
        assert hit.anchor == expected
        assert hit.score > 0
        hit.context[0]["source_spans"].clear()
        assert retriever.search("fixture")[0].anchor == expected
        assert retriever.search("the and") == ()
        with pytest.raises(ValueError, match="require a dense backend"):
            retriever.search("fixture", method="semantic")


def test_searches_verified_dense_index_with_live_encoder_and_sealed_vector(corpus):
    root, chunk = corpus
    vector = np.array([1, 0], dtype=np.float32)
    with closing(build_verified_index(
        root / "index", "chat", vector[None, :], [{"chunk_id": chunk["chunk_id"]}],
    )) as index:
        encoded_queries = []

        def encode_query(text):
            encoded_queries.append(text)
            return vector

        with ConversationRetriever(
            root, dense_search=partial(dense, index, "chat"), encode_query=encode_query,
        ) as retriever:
            dense_hit, = retriever.search("fixture", method="semantic", query_vector=vector)
            assert dense_hit.anchor == chunk
            assert dense_hit.score == 1
            assert encoded_queries == []
            hybrid_hit, = retriever.search("fixture", method="hybrid_adaptive")
            assert hybrid_hit.context == (chunk,)
            assert encoded_queries == ["fixture"]


def test_rejects_dense_results_from_another_corpus(corpus):
    root, _ = corpus
    with ConversationRetriever(
        root, dense_search=lambda vector, depth: [("unbound-chunk", 1.0)],
    ) as retriever:
        with pytest.raises(ValueError, match="outside this corpus"):
            retriever.search("fixture", method="hybrid", query_vector=np.ones(1))


def test_rejects_altered_canonical_chunk_manifest(corpus):
    root, _ = corpus
    data = root / "chunks_manifest.jsonl"
    data.write_bytes(data.read_bytes().replace(b'"content":"fixture"', b'"content":"different"'))
    with pytest.raises(ChunkManifestValidationError):
        ConversationRetriever(root)


def test_context_ranking_counts_distinct_chunks_with_equal_scores():
    hits = [("first", 0.5), ("second", 0.5)]
    windows = {"first": ("first", "second"), "second": ("second",)}
    kinds = {"first": "conversation", "second": "conversation"}

    assert _rank_contexts(hits, windows, kinds, False) == [("first", 0.8), ("second", 0.5)]
