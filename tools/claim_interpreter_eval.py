"""Freeze and evaluate claim interpretation against a bounded canonical corpus."""

import argparse
import json
import math
import resource
import shutil
import tempfile
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from functools import partial
from hashlib import sha256
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np
from qdrant_client import QdrantClient
from rags import embedding
from rags.vector_store import dense

from cics.claim_interpreter import ClaimFacet, ClaimKind, ClaimReading, interpret_claims
from cics.provenance import blake3_hex
from cics.retrieval import ConversationRetriever
from evidence_pilot_build import load_model, read, rows, verify_freeze, write


def _covers(pieces, start, end):
    cursor = start
    for left, right in sorted(pieces):
        if left > cursor:
            break
        cursor = max(cursor, right)
        if cursor >= end:
            return True
    return False


def _spans(chunks):
    result = defaultdict(list)
    for chunk in chunks:
        for span in chunk["source_spans"]:
            result[span["message_id"]].append((span["start_offset"], span["end_offset"]))
    return result


def freeze(args):
    corpus = args.bundle / "expanded/chunks"
    added = read(args.bundle / "freeze/extension.json")
    documents = {
        d["native_document_id"][:8]: d["document_id"]
        for d in rows(corpus / "documents_manifest.jsonl") if d["native_document_id"] in added
    }
    prefixes = {identifier: prefix for prefix, identifier in documents.items()}
    by_order = {
        (prefixes[m["document_id"]], m["source_order"]): m
        for m in rows(corpus / "messages_manifest.jsonl") if m["document_id"] in prefixes
    }
    spans = _spans(rows(corpus / "chunks_manifest.jsonl"))
    questions, references = [], {}
    for case in read(args.freeze / "historical-authoring.json"):
        sources = {
            proof[0] for _, _, *paths in case["proofs"]
            for path in paths for proof in path
        }
        readings = case.get("readings")
        if readings is None:
            readings = [["history", case.get("scope", sorted(sources)), case["facets"]]]
        plan = {
            "id": case["id"], "query": case["query"], "current": case.get("current", True),
            "readings": [{"name": key, "documents": [documents[p] for p in source], "facets": facets}
                         for key, source, facets in readings],
        }
        units = []
        for reference, value, *paths in case["proofs"]:
            reading, _, facet = reference.rpartition("/")
            alternatives = []
            for path in paths:
                source_spans = []
                for prefix, order, quote in path:
                    message = by_order[prefix, order]
                    start = message["content"].index(quote)
                    end = start + len(quote)
                    if not _covers(spans[message["message_id"]], start, end):
                        raise ValueError(f"{case['id']} has a proof outside the retrievable corpus")
                    source_spans.append({
                        "message_id": message["message_id"], "document_id": message["document_id"],
                        "start": start, "end": end, "role": message["role"],
                        "source_order": message["source_order"], "text": quote,
                    })
                alternatives.append(source_spans)
            units.append({"reading": reading or "history", "facet": facet,
                          "value": value, "alternatives": alternatives})
        questions.append(plan)
        references[case["id"]] = {"status": case["status"], "units": units, "note": case["note"]}
    if len(questions) != len(references):
        raise ValueError("Duplicate benchmark ID")
    write(args.freeze / "questions.json", questions)
    write(args.freeze / "judgments.json", references)
    write(args.freeze / "frozen-at.json", {
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chunk_manifest_hash": read(corpus / "chunks_manifest.meta.json")["manifest_hash"],
        "question_count": len(questions),
    })


def _plans(question):
    return tuple(ClaimReading(
        reading["name"],
        tuple(ClaimFacet(name, tuple(subjects), ClaimKind(kind), bool(choice and choice[0]))
              for name, subjects, kind, *choice in reading["facets"]),
        tuple(reading.get("documents", ())),
    ) for reading in question["readings"])


def _match(alternatives, spans):
    return any(all(
        _covers(spans.get(p["message_id"], ()), p["start"], p["end"]) for p in path
    ) for path in alternatives)


def _score(result, reference, chunks, messages, question):
    units = reference["units"]
    availability = _spans(chunks.values())
    found = [_match(unit["alternatives"], availability) for unit in units]
    active = {claim.claim_id for reading in result.assessment.readings for claim in reading.claims}
    predicted = [o for o in result.observations if o.claim_id in active]
    anchored = set()
    citation_count, valid, backed = 0, 0, 0
    claims = []
    for observation in predicted:
        cited = defaultdict(list)
        for passage in observation.passages:
            citation = passage.citation
            source = messages[citation.message_id]
            chunk = chunks[citation.chunk_id]
            citation_count += 1
            exact = (
                source["content"][citation.start_offset:citation.end_offset] == passage.text
                and passage.document_id == source["document_id"] == chunk["document_id"]
                and passage.role == source["role"] and passage.source_order == source["source_order"]
                and passage.created_at == source.get("created_at")
                and passage.section == chunk.get("section") and passage.language == chunk.get("language")
                and passage.chunk_ordinal == chunk["chunk_ordinal"]
                and passage.content_hash == source["content_hash"]
                and passage.source_locator == (source["source_locator"]["locator_type"],
                                              source["source_locator"]["value"])
                and any(s["message_id"] == citation.message_id
                        and s["start_offset"] <= citation.start_offset < citation.end_offset <= s["end_offset"]
                        for s in chunk["source_spans"])
            )
            valid += int(exact)
            if exact:
                cited[citation.message_id].append((citation.start_offset, citation.end_offset))
        matched = [
            index for index, unit in enumerate(units)
            if (observation.reading, observation.facet, observation.value)
            == (unit["reading"], unit["facet"], unit["value"]) and _match(unit["alternatives"], cited)
        ]
        anchored.update(matched)
        backed += bool(matched)
        claims.append({
            "reading": observation.reading, "facet": observation.facet,
            "kind": observation.kind.value, "value": observation.value, "matched_units": matched,
            "citations": [
                [p.citation.chunk_id, p.citation.message_id, p.citation.start_offset, p.citation.end_offset]
                for p in observation.passages
            ],
        })
    return {
        "id": question["id"], "expected": reference["status"],
        "predicted": result.assessment.status.value, "gold_units": len(units),
        "available_units": sum(found), "correctly_cited_units": len(anchored),
        "citations": citation_count, "valid_citations": valid,
        "assertions": len(predicted), "gold_backed_assertions": backed,
        "claims": claims, "context_chunks": len(chunks),
        "context_codepoints": sum(len(c["content"]) for c in chunks.values()),
        "facet_count": sum(len(reading["facets"]) for reading in question["readings"]),
    }


def _summary(results):
    confusion = defaultdict(Counter)
    for item in results:
        confusion[item["expected"]][item["predicted"]] += 1
    positive = [item for item in results if item["gold_units"]]
    return {
        "cases": len(results), "correct": sum(r["expected"] == r["predicted"] for r in results),
        "false_accepts": sum(r["expected"] != "supported" and r["predicted"] == "supported" for r in results),
        "false_rejects": sum(r["expected"] == "supported" and r["predicted"] != "supported" for r in results),
        "confusion": {label: dict(counts) for label, counts in confusion.items()},
        "mean_available_evidence": mean(r["available_units"] / r["gold_units"] for r in positive),
        "mean_correctly_cited_evidence": mean(r["correctly_cited_units"] / r["gold_units"] for r in positive),
        "citations": sum(r["citations"] for r in results),
        "valid_citations": sum(r["valid_citations"] for r in results),
        "active_assertions": sum(r["assertions"] for r in results),
        "gold_backed_assertions": sum(r["gold_backed_assertions"] for r in results),
        "mean_context_codepoints": mean(r["context_codepoints"] for r in results),
        "mean_context_chunks": mean(r["context_chunks"] for r in results),
        "multi_facet": sum(r["facet_count"] > 1 for r in results),
        "correct_multi_facet": sum(r["facet_count"] > 1 and r["expected"] == r["predicted"] for r in results),
    }


def _p95(samples):
    return sorted(samples)[math.ceil(0.95 * len(samples)) - 1]


def encode(args):
    verify_freeze(args.freeze)
    primary = args.bundle.parent / "cics-semantic-pilot-2026-12-08"
    parent = args.bundle.parent / "cics-expanded-pilot-2026-12-08/store/embedding_receipt.json"
    session, tokenizer = load_model(primary, read(parent))
    questions = read(args.freeze / "questions.json")
    texts = [embedding.QUERY_PREFIX + q["query"] for q in questions]
    started = perf_counter()
    vectors, _, _ = embedding.matrix(session, tokenizer, texts)
    duration = perf_counter() - started
    args.out.mkdir(mode=0o700)
    np.save(args.out / "queries.npy", vectors, allow_pickle=False)
    write(args.out / "encoding.json", {
        "question_count": len(questions), "batch_ms": duration * 1000,
        "source_questions_sha256": sha256((args.freeze / "questions.json").read_bytes()).hexdigest(),
        "query_vectors_sha256": sha256((args.out / "queries.npy").read_bytes()).hexdigest(),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    })


def evaluate(args):
    verify_freeze(args.freeze)
    protocol = read(args.freeze / "protocol.json")
    questions = read(args.freeze / "questions.json")
    reference = read(args.freeze / "judgments.json")
    corpus = args.bundle / "expanded/chunks"
    if read(corpus / "chunks_manifest.meta.json")["manifest_hash"] != read(args.freeze / "frozen-at.json")["chunk_manifest_hash"]:
        raise ValueError("Frozen corpus hash mismatch")
    encoding = read(args.encoded / "encoding.json")
    if (
        sha256((args.encoded / "queries.npy").read_bytes()).hexdigest() != encoding["query_vectors_sha256"]
        or sha256((args.freeze / "questions.json").read_bytes()).hexdigest() != encoding["source_questions_sha256"]
    ):
        raise ValueError("Frozen query matrix binding mismatch")
    matrix = np.load(args.encoded / "queries.npy", allow_pickle=False)
    messages = {r["message_id"]: r for r in rows(corpus / "messages_manifest.jsonl")}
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
        retriever.search(questions[0]["query"], query_vector=matrix[0], **settings)
        for question, query_vector in zip(questions, matrix, strict=True):
            plan = _plans(question)
            for _ in range(protocol["repetitions"]):
                start = perf_counter()
                hits = retriever.search(question["query"], query_vector=query_vector, **settings)
                search_ms.append((perf_counter() - start) * 1000)
                chunks = {chunk["chunk_id"]: chunk for hit in hits for chunk in hit.context}
                start = perf_counter()
                result = interpret_claims(plan, chunks.values(), messages=messages, current=question["current"])
                interpretation_ms.append((perf_counter() - start) * 1000)
            score = _score(result, reference[question["id"]], chunks, messages, question)
            score["ranked_context"] = [[hit.anchor["chunk_id"], [c["chunk_id"] for c in hit.context]] for hit in hits]
            results.append(score)
    write(args.out, {
        "method": args.method, "summary": _summary(results), "results": results,
        "performance": {
            "search_median_ms": median(search_ms), "search_p95_ms": _p95(search_ms),
            "interpretation_median_ms": median(interpretation_ms), "interpretation_p95_ms": _p95(interpretation_ms),
            "samples_per_stage": len(search_ms), "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        },
    })


def controlled(args):
    verify_freeze(args.freeze)
    results = []
    for case in read(args.freeze / "controlled.json"):
        messages, chunks = {}, {}
        for order, (role, text) in enumerate(case["turns"]):
            identifier = f"m{order}"
            digest = blake3_hex(text.encode())
            messages[identifier] = {
                "message_id": identifier, "role": role, "content": text,
                "content_type": "execution_output" if role == "tool" else "text",
                "content_hash": digest, "document_id": "fixture", "source_order": order,
                "parent_message_id": f"m{order-1}" if order else None,
                "source_locator": {"locator_type": "controlled", "value": identifier},
            }
            chunk_id = f"c{order}"
            chunks[chunk_id] = {
                "chunk_id": chunk_id, "document_id": "fixture", "section": "fixture",
                "language": "text", "chunk_ordinal": order, "content": text, "content_hash": digest,
                "source_spans": [{"message_id": identifier, "start_offset": 0, "end_offset": len(text)}],
            }
        question = {"id": case["id"], "readings": case["readings"]}
        units = [
            {"reading": reading, "facet": facet, "value": value,
             "alternatives": [[{"message_id": f"m{i}", "start": 0, "end": len(case["turns"][i][1])}
                               for i in path] for path in alternatives]}
            for reading, facet, value, alternatives in case["units"]
        ]
        result = interpret_claims(_plans(question), chunks.values(), messages=messages,
                                  current=case.get("current", True))
        results.append(_score(result, {"status": case["status"], "units": units}, chunks, messages, question))
    write(args.out, {"summary": _summary(results), "results": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "encode", "evaluate", "controlled"))
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--encoded", type=Path)
    parser.add_argument("--method", choices=("keyword_wide", "hybrid_source", "hybrid_adaptive"))
    arguments = parser.parse_args()
    if arguments.action != "freeze" and arguments.out is None:
        parser.error("--out is required for this action")
    if arguments.action == "evaluate" and (arguments.encoded is None or arguments.method is None):
        parser.error("--encoded and --method are required for evaluate")
    {"freeze": freeze, "encode": encode, "evaluate": evaluate, "controlled": controlled}[arguments.action](arguments)
