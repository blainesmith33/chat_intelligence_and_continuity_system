"""Run one frozen question set through one CICS method and corpus size."""

import argparse
import json
import math
import re
import resource
import shutil
import tempfile
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from functools import partial
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np
from qdrant_client import QdrantClient
from rags import embedding
from rags.lexical import STOP_WORDS
from rags.vector_store import dense

from cics.evidence import Citation, EvidenceClaim, assess_evidence
from cics.retrieval import ConversationRetriever
from evidence_pilot_build import load_model, read, rows, verify_freeze, write

_QUERY_WORDS = STOP_WORDS | set(
    "according archive archived asked discussion did during first handoff historical "
    "initial later recorded reported specified was were what which whose whether".split()
)
_TYPED_FACETS = {
    "size": r"\b\d+(?:\.\d+)?\s*(?:[kmgt](?:i?b)?|bytes)\b",
    "file count": r"\b[\d,]+\s+files?\b|\bfile count:\s*\**[\d,]+|(?m:^\s*\d{2,7}\s*$)",
    "sha-256 digest": r"\b[0-9a-f]{64}\b",
    "commit sha": r"\b(?:commit|head|sha)\b[^\n]{0,30}\b[0-9a-f]{7,40}\b",
    "image digest": r"\bsha256:[0-9a-f]{64}\b",
    "frame rate": r"\b\d+(?:\.\d+)?\s*(?:fps|frames per second)\b",
    "http status": r"\b(?:http|status)\b[^\n]{0,30}\b[1-5]\d\d\b",
    "input latency": r"\b\d+(?:\.\d+)?\s*(?:ms|milliseconds?)\b",
    "trigger latency": r"\b\d+(?:\.\d+)?\s*(?:ms|milliseconds?)\b",
    "repository root": r"(?m)(?:/[^\s`<>]+){2,}",
    "hostname": r"\b(?:[a-z0-9-]+\.)+(?:com|org|net|io|me)\b",
    "standard": r"\b(?:RFC\s*\d+|ISO\s*\d+|IEEE\s*\d+)\b",
    "console": r"\b(?:PS\d|PlayStation|Xbox|Nintendo|Steam Deck)\b",
    "first target": r"\b(?:first|initial|prioriti[sz]\w*)\b[^\n]{0,100}\b(?:target|game)\b",
    "same project": r"\b(?:same|separate) (?:as|from|project)\b|\b(?:same project|not the same)\b",
    "scope": r"\b(?:all|only|scope|beyond|includes?)\b",
    "checkout": r"\bcheckout\b|\b\w+_docs\b",
    "layout name": r"\b(?:layout|profile)\b",
    "origin chat": r"\borigin chat\b|\borigin_type\b",
    "completion status": r"\b(?:completed|finished|still running|in progress)\b",
    "file count attribution": r"\b(?:[\d,]+ files?|file count)\b",
    "retained realms": r"\b(?:retain(?:ed)?|remains?|except)\b",
}
_CONFLICT_QUERY = re.compile(r"\b(?:accounts? agree|did .{0,90} agree)\b", re.I)


def terms(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - _QUERY_WORDS


def topical(query_terms, text):
    overlap = len(query_terms & terms(text))
    return overlap >= 2 and overlap >= 0.6 * len(query_terms)


def screens(question, hits):
    """Measure two automatic screens independently of the adjudicated spans."""
    query_terms = terms(question["query"])
    windows = ["\n".join(chunk["content"] for chunk in hit.context) for hit in hits]
    topic_matches = any(topical(query_terms, text) for text in windows)
    sections = defaultdict(dict)
    for hit in hits:
        for chunk in hit.context:
            sections[chunk["document_id"], chunk.get("section")][chunk["chunk_id"]] = chunk
    complete_scopes = 0
    for chunks in sections.values():
        text = "\n".join(
            chunk["content"] for chunk in sorted(chunks.values(), key=lambda c: c["chunk_ordinal"])
        )
        if topical(query_terms, text) and all(
            re.search(_TYPED_FACETS[facet.lower()], text, re.I) for facet in question["facets"]
        ):
            complete_scopes += 1
    if _CONFLICT_QUERY.search(question["query"]):
        structured = "review_conflict"
    elif complete_scopes > 1:
        structured = "review_scope"
    else:
        structured = "accept" if complete_scopes else "abstain"
    return {
        "any_hit": "accept" if hits else "abstain",
        "topic": "accept" if topic_matches else "abstain",
        "structured": structured,
    }


def citations_for(group, chunks):
    if group is None:
        return ()
    spans = sorted(
        (span["start_offset"], span["end_offset"], chunk["chunk_id"])
        for chunk in chunks.values() if chunk["document_id"] == group["document_id"]
        for span in chunk["source_spans"] if span["message_id"] == group["message_id"]
    )
    progress = group["start_offset"]
    end = group["end_offset"]
    citations = []
    for left, right, chunk_id in spans:
        if left <= progress < right:
            stop = min(end, right)
            citations.append(Citation(chunk_id, group["message_id"], progress, stop))
            progress = stop
            if progress == end:
                return tuple(citations)
    return ()


def reference(case, hits, messages):
    """Measure what the retrieved spans contain using the frozen adjudication."""
    union = {chunk["chunk_id"]: chunk for hit in hits for chunk in hit.context}
    groups = case["groups"]
    covered = [citations_for(group, union) for group in groups]
    individual = [
        sum(bool(citations_for(group, {c["chunk_id"]: c for c in hit.context})) for group in groups)
        for hit in hits
    ]
    if case["state"] == "ambiguous":
        requirements = {f"reading-{i}": ("fact",) for i in range(len(groups))}
        claims = [
            EvidenceClaim(str(i), f"reading-{i}", "fact", "adjudicated", citations)
            for i, citations in enumerate(covered) if citations
        ]
    elif case["state"] == "contradictory":
        requirements = {"historical": ("claim", "comparison")}
        claims = [
            EvidenceClaim(str(i), "historical", "claim", str(i), citations)
            for i, citations in enumerate(covered) if citations
        ]
    else:
        requirements = {"historical": tuple(str(i) for i in range(len(groups)))}
        claims = [
            EvidenceClaim(str(i), "historical", str(i), "adjudicated", citations)
            for i, citations in enumerate(covered) if citations
        ]
    assessment = assess_evidence(requirements, claims, chunks=union, messages=messages)
    return {
        "retrieved_evidence_status": assessment.status.value,
        "covered_groups": [bool(group) for group in covered],
        "required_group_count": len(groups),
        "union_completeness": sum(map(bool, covered)) / len(groups),
        "best_window_completeness": max(individual, default=0) / len(groups),
        "retrievable_groups": sum(group is not None for group in groups),
        "context_chunks": len(union),
        "context_codepoints": sum(len(chunk["content"]) for chunk in union.values()),
        "ranked": [
            {
                "anchor": hit.anchor["chunk_id"],
                "score": hit.score,
                "context": [
                    {"chunk_id": c["chunk_id"], "document_id": c["document_id"],
                     "ordinal": c["chunk_ordinal"], "language": c["language"],
                     "section": c["section"], "source_spans": c["source_spans"]}
                    for c in hit.context
                ],
            }
            for hit in hits
        ],
    }


def percentile(samples, fraction):
    return sorted(samples)[math.ceil(fraction * len(samples)) - 1]


def summarize(results):
    question_counts = Counter(r["expected"] for r in results)
    available = [r for r in results if r["retrievable_groups"]]
    summary = {
        "questions": dict(question_counts),
        "mean_evidence_completeness": mean(r["union_completeness"] for r in results),
        "mean_evidence_completeness_where_some_exists": mean(r["union_completeness"] for r in available),
        "mean_best_window_completeness_where_some_exists": mean(r["best_window_completeness"] for r in available),
        "mean_available_evidence_recovered": mean(
            sum(r["covered_groups"]) / r["retrievable_groups"] for r in available
        ),
        "reference_status_agreement": sum(r["expected"] == r["retrieved_evidence_status"] for r in results),
        "reference_status_by_expected": {
            state: dict(Counter(r["retrieved_evidence_status"] for r in results if r["expected"] == state))
            for state in question_counts
        },
        "mean_unique_context_codepoints": mean(r["context_codepoints"] for r in results),
        "mean_unique_context_chunks": mean(r["context_chunks"] for r in results),
        "screens": {},
    }
    for gate in ("any_hit", "topic", "structured"):
        accepted = [r for r in results if r["screens"][gate] == "accept"]
        counts = Counter(r["expected"] for r in accepted)
        summary["screens"][gate] = {
            "supported_retained": counts["supported"],
            "unsupported_rejected": question_counts["unsupported"] - counts["unsupported"],
            "false_rejections": question_counts["supported"] - counts["supported"],
            "false_acceptances": len(accepted) - counts["supported"],
            "accepted_without_complete_retrieved_answer_basis": sum(
                r["expected"] != "supported" or r["union_completeness"] < 1 for r in accepted
            ),
            "accepted_by_class": dict(counts),
        }
    return summary


def run(args):
    verify_freeze(args.freeze)
    protocol = read(args.freeze / "protocol.json")
    questions = read(args.freeze / "questions.json")
    if args.encode_only:
        parent = args.archive / "project_data/cics-expanded-pilot-2026-12-08/store/embedding_receipt.json"
        session, tokenizer = load_model(
            args.archive / "project_data/cics-semantic-pilot-2026-12-08", read(parent),
        )
        embedding.matrix(session, tokenizer, [embedding.QUERY_PREFIX + questions[0]["query"]])
        samples = []
        for question in questions:
            start = perf_counter()
            embedding.matrix(session, tokenizer, [embedding.QUERY_PREFIX + question["query"]])
            samples.append((perf_counter() - start) * 1000)
        write(args.out, {"samples_ms": samples, "median_ms": median(samples),
                         "p95_ms": percentile(samples, 0.95),
                         "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
        return

    judgments = read(args.freeze / "judgments.json")
    baseline = args.archive / "project_data/cics-expanded-pilot-2026-12-08"
    bundle = baseline if args.size == 50 else args.expanded
    corpus = bundle / "chunks"
    query_matrix = np.load(args.expanded / "query_embeddings.npy", allow_pickle=False)
    if query_matrix.shape != (len(questions), embedding.DIMENSION):
        raise ValueError("Frozen query matrix does not align with the questions")
    messages = {r["message_id"]: r for r in rows(corpus / "messages_manifest.jsonl")}
    method = args.method
    depth, limit = protocol["candidate_depth"], protocol["top_k"]
    results, search_ms, assessment_ms = [], [], []
    with ExitStack() as stack:
        dense_search = None
        if method != "keyword_wide":
            if args.size == 50:
                # Qdrant opens a writable local database. Keep both source stores closed.
                scratch = Path(stack.enter_context(tempfile.TemporaryDirectory()))
                index = scratch / "qdrant"
                shutil.copytree(bundle / "store/qdrant_local", index)
                collection = "cics_personal_chat_pilot"
            else:
                index = bundle / "store/qdrant_local"
                collection = "cics_evidence_pilot"
            client = stack.enter_context(closing(QdrantClient(path=str(index))))
            dense_search = partial(dense, client, collection)
        retriever = stack.enter_context(ConversationRetriever(corpus, dense_search=dense_search))
        retriever.search(questions[0]["query"], depth=depth, limit=limit,
                         method=method, query_vector=query_matrix[0])
        for question, query_vector in zip(questions, query_matrix, strict=True):
            for _ in range(protocol["repetitions"]):
                start = perf_counter()
                hits = retriever.search(question["query"], method=method, depth=depth,
                                        limit=limit, query_vector=query_vector)
                search_ms.append((perf_counter() - start) * 1000)
            started = perf_counter()
            gates = screens(question, hits)
            assessment_ms.append((perf_counter() - started) * 1000)
            case = judgments[question["id"]]
            results.append({"id": question["id"], "expected": case["state"], "screens": gates,
                            **reference(case, hits, messages)})
    write(args.out, {
        "conversations": args.size,
        "chunks": read(corpus / "chunks_manifest.meta.json")["record_count"],
        "method": method,
        "summary": summarize(results),
        "performance": {
            "search_samples": len(search_ms), "search_median_ms": median(search_ms),
            "search_p95_ms": percentile(search_ms, 0.95),
            "automatic_screens_median_ms": median(assessment_ms),
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        },
        "results": results,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--expanded", type=Path)
    parser.add_argument("--size", type=int, choices=(50, 75))
    parser.add_argument("--method", choices=("keyword_wide", "hybrid_source", "hybrid_adaptive"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--encode-only", action="store_true")
    arguments = parser.parse_args()
    if not arguments.encode_only and None in (arguments.expanded, arguments.size, arguments.method):
        parser.error("--expanded, --size, and --method are required for retrieval evaluation")
    run(arguments)
