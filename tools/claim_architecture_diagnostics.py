"""Replay frozen result windows and diagnose context ceilings without running retrieval."""

import argparse
from collections import defaultdict
from pathlib import Path

from cics.claim_interpreter import _ConversationLinks, _gather, interpret_claims
from claim_history_eval import _relationship_score
from claim_interpreter_eval import _plans, _score, _spans
from evidence_pilot_build import read, rows, verify_freeze, write


def _proof_statements(reference, context, messages, graph):
    """Expose baseline extraction for clauses touching a reference span."""
    results = []
    for statement in _gather(context, messages, _ConversationLinks(messages, graph)):
        for path in (path for unit in reference["units"] for path in unit["alternatives"]):
            if any(
                p.citation.message_id == r["message_id"]
                and p.citation.start_offset < r["end"]
                and r["start"] < p.citation.end_offset
                for p in statement.passages for r in path
            ):
                results.append({
                    "kind": statement.kind.value,
                    "value": statement.value,
                    "argument": statement.argument,
                    "change": statement.change.value,
                    "linked_to": statement.linked_to,
                    "assertion": statement.assertion.citation.message_id,
                })
                break
    return results


def audit(corpus, history):
    frozen = history / "freeze"
    verify_freeze(frozen)
    if read(corpus / "chunks_manifest.meta.json")["manifest_hash"] != read(frozen / "frozen-at.json")["chunk_manifest_hash"]:
        raise ValueError("Frozen corpus hash mismatch")
    questions = read(frozen / "questions.json")
    judgments = read(frozen / "judgments.json")
    graph = rows(corpus / "graph_nodes_manifest.jsonl")
    messages = {m["message_id"]: m for m in rows(corpus / "messages_manifest.jsonl")}
    chunks = {c["chunk_id"]: c for c in rows(corpus / "chunks_manifest.jsonl")}
    documents = defaultdict(dict)
    for key, chunk in chunks.items():
        documents[chunk["document_id"]][key] = chunk

    def inspect(question, context, *, trace=False):
        identifier = question["id"]
        reference = judgments[identifier]
        result = interpret_claims(
            _plans(question), context.values(), messages=messages,
            graph_nodes=graph, current=question["current"],
        )
        score = _score(result, reference, context, messages, question)
        edges = _relationship_score(result, relationships[identifier])
        for key in ("expected", "predicted"):
            edges[key] = [list(edge) for edge in edges[key]]
        score["supersession"] = edges
        coverage = _spans(context.values())
        score["supersession_message_presence"] = [
            [old in coverage, new in coverage] for old, new in relationships[identifier]
        ]
        if trace:
            score["parsed_reference_statements"] = _proof_statements(reference, context, messages, graph)
        return score

    relationships = read(frozen / "supersession.json")
    report = {}
    for entry in sorted((history / "reports").glob("*.json")):
        original = read(entry)["results"]
        scored = []
        for question, sealed in zip(questions, original, strict=True):
            scope = {document for r in question["readings"] for document in r["documents"]}
            if not scope or question["id"] != sealed["id"]:
                raise ValueError("Diagnostic requires frozen nonempty document scopes and aligned cases")
            context = {key: chunks[key] for _, window in sealed["ranked_context"] for key in window}
            ranked = inspect(question, context)
            keys = set(sealed) - {"ranked_context", "failure_reason"}
            differences = sorted(key for key in keys if ranked[key] != sealed[key])
            if differences:
                raise ValueError(f"Stored ranking replay mismatch for {question['id']}: {differences}")
            returned_documents = {chunk["document_id"] for chunk in context.values()}
            expanded = context | {key: chunk for document in sorted(scope & returned_documents)
                                  for key, chunk in documents[document].items()}
            oracle = {key: chunk for document in sorted(scope) for key, chunk in documents[document].items()}
            scored.append({
                "id": question["id"],
                "ranked": ranked,
                "expanded_returned_documents": inspect(question, expanded),
                "all_scoped_documents": inspect(question, oracle, trace=True),
            })
        report[entry.stem] = scored
    if not report:
        raise ValueError("Expected sealed historical ranking reports")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    write(args.out, audit(args.corpus, args.history))
