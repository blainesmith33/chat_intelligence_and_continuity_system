"""Run the frozen historical claim and supersession evaluation."""

import argparse
import resource
import shutil
import tempfile
from contextlib import ExitStack, closing
from functools import partial
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
from qdrant_client import QdrantClient
from rags.vector_store import dense

from cics.claim_interpreter import interpret_claims
from cics.retrieval import ConversationRetriever
from claim_interpreter_eval import _p95, _plans, _score, _summary, encode, freeze
from evidence_pilot_build import read, rows, verify_freeze, write


def freeze_relationships(args):
    """Compile source-order annotations into canonical message identities."""
    corpus = args.bundle / "expanded/chunks"
    documents = {d["document_id"]: d["native_document_id"][:8] for d in rows(corpus / "documents_manifest.jsonl")}
    messages = {(documents[m["document_id"]], m["source_order"]): m["message_id"]
                for m in rows(corpus / "messages_manifest.jsonl")}
    for_case = {}
    for case in read(args.freeze / "historical-authoring.json"):
        for_case[case["id"]] = [
            [messages[prefix, old], messages[prefix, new]]
            for prefix, old, new in case.get("supersession", [])
        ]
    write(args.freeze / "supersession.json", for_case)


def _relationship_score(result, expected):
    claims = {c.claim_id: c for r in result.assessment.readings for c in r.claims}
    claims.update({c.claim_id: c for c in result.assessment.superseded})
    edges = {
        (claims[old].assertion.message_id, claim.assertion.message_id)
        for claim in claims.values() for old in claim.supersedes
    }
    expected = {tuple(edge) for edge in expected}
    return {
        "expected": sorted(expected), "predicted": sorted(edges),
        "correct_edges": len(expected & edges), "false_edges": len(edges - expected),
    }


def _failure_reason(result):
    if result["expected"] == result["predicted"]:
        return None
    if result["available_units"] < result["gold_units"]:
        return "reference_evidence_missing_from_retrieval"
    return "reference_evidence_available_but_interpretation_failed"


def evaluate(args):
    verify_freeze(args.freeze)
    protocol = read(args.freeze / "protocol.json")
    questions = read(args.freeze / "questions.json")
    references = read(args.freeze / "judgments.json")
    relationships = read(args.freeze / "supersession.json")
    corpus = args.bundle / "expanded/chunks"
    if read(corpus / "chunks_manifest.meta.json")["manifest_hash"] != read(args.freeze / "frozen-at.json")["chunk_manifest_hash"]:
        raise ValueError("Frozen corpus hash mismatch")
    encoding = read(args.encoded / "encoding.json")
    if (
        sha256((args.encoded / "queries.npy").read_bytes()).hexdigest() != encoding["query_vectors_sha256"]
        or sha256((args.freeze / "questions.json").read_bytes()).hexdigest() != encoding["source_questions_sha256"]
    ):
        raise ValueError("Frozen query matrix binding mismatch")
    query_matrix = np.load(args.encoded / "queries.npy", allow_pickle=False)
    messages = {m["message_id"]: m for m in rows(corpus / "messages_manifest.jsonl")}
    graph = rows(corpus / "graph_nodes_manifest.jsonl")
    results, search_ms, interpretation_ms = [], [], []
    with ExitStack() as stack:
        dense_search = None
        if args.method != "keyword_wide":
            scratch = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            index = scratch / "qdrant"
            shutil.copytree(args.bundle / "expanded/store/qdrant_local", index)
            client = stack.enter_context(closing(QdrantClient(path=str(index))))
            dense_search = partial(dense, client, "cics_evidence_pilot")
        retriever = stack.enter_context(ConversationRetriever(corpus, dense_search=dense_search))
        settings = dict(method=args.method, limit=protocol["top_k"], depth=protocol["depth"])
        retriever.search(questions[0]["query"], query_vector=query_matrix[0], **settings)
        for question, vector in zip(questions, query_matrix, strict=True):
            plan = _plans(question)
            for _ in range(protocol["repetitions"]):
                started = perf_counter()
                hits = retriever.search(question["query"], query_vector=vector, **settings)
                search_ms.append((perf_counter() - started) * 1000)
                chunks = {chunk["chunk_id"]: chunk for hit in hits for chunk in hit.context}
                started = perf_counter()
                result = interpret_claims(
                    plan, chunks.values(), messages=messages, current=question["current"], graph_nodes=graph,
                )
                interpretation_ms.append((perf_counter() - started) * 1000)
            identifier = question["id"]
            score = _score(result, references[identifier], chunks, messages, question)
            score["supersession"] = _relationship_score(result, relationships[identifier])
            score["failure_reason"] = _failure_reason(score)
            score["ranked_context"] = [
                [hit.anchor["chunk_id"], [c["chunk_id"] for c in hit.context]] for hit in hits
            ]
            results.append(score)
    summary = _summary(results)
    contradictions = [r for r in results if r["expected"] == "contradictory"]
    summary.update({
        "recognized_contradictions": sum(r["predicted"] == "contradictory" for r in contradictions),
        "expected_contradictions": len(contradictions),
        "expected_supersession_edges": sum(len(r["supersession"]["expected"]) for r in results),
        "recognized_supersession_edges": sum(r["supersession"]["correct_edges"] for r in results),
        "false_supersession_edges": sum(r["supersession"]["false_edges"] for r in results),
        "supported_accepted": sum(r["expected"] == r["predicted"] == "supported" for r in results),
        "supported_total": sum(r["expected"] == "supported" for r in results),
        "retrieval_limited_errors": sum(
            r["failure_reason"] == "reference_evidence_missing_from_retrieval" for r in results
        ),
        "interpretation_errors_with_available_evidence": sum(
            r["failure_reason"] == "reference_evidence_available_but_interpretation_failed" for r in results
        ),
    })
    write(args.out, {
        "method": args.method, "summary": summary, "results": results,
        "performance": {
            "search_median_ms": median(search_ms), "search_p95_ms": _p95(search_ms),
            "interpretation_median_ms": median(interpretation_ms),
            "interpretation_p95_ms": _p95(interpretation_ms),
            "samples_per_stage": len(search_ms),
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        },
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "encode", "evaluate"))
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--encoded", type=Path)
    parser.add_argument("--method", choices=("keyword_wide", "hybrid_source", "hybrid_adaptive"))
    args = parser.parse_args()
    if args.action != "freeze" and args.out is None:
        parser.error("--out is required for this action")
    if args.action == "evaluate" and (args.encoded is None or args.method is None):
        parser.error("--encoded and --method are required for evaluate")
    if args.action == "freeze":
        freeze(args)
        freeze_relationships(args)
    elif args.action == "encode":
        encode(args)
    else:
        evaluate(args)
