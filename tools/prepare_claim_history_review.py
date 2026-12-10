"""Project frozen historical questions and bounded source spans for blinded review."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from evidence_pilot_build import read, rows, verify_freeze, write


def prepare(corpus, frozen, output):
    verify_freeze(frozen)
    manifest_hash = read(corpus / "chunks_manifest.meta.json")["manifest_hash"]
    if manifest_hash != read(frozen / "frozen-at.json")["chunk_manifest_hash"]:
        raise ValueError("Frozen corpus hash mismatch")
    questions = read(frozen / "questions.json")
    documents = {doc for q in questions for r in q["readings"] for doc in r["documents"]}
    if not documents:
        raise ValueError("The blinded review needs a bounded source pool")
    records = {d["document_id"]: d for d in rows(corpus / "documents_manifest.jsonl")
               if d["document_id"] in documents}
    if records.keys() != documents:
        raise ValueError("A scoped conversation is missing from the source pool")
    spans = defaultdict(lambda: defaultdict(list))
    for chunk in rows(corpus / "chunks_manifest.jsonl"):
        if chunk["document_id"] not in documents:
            continue
        for span in chunk["source_spans"]:
            spans[span["message_id"]][span["start_offset"], span["end_offset"]].append({
                "chunk_id": chunk["chunk_id"], "section": chunk["section"], "language": chunk["language"],
            })

    output.mkdir(mode=0o700)
    write(output / "questions.json", [{key: q[key] for key in ("id", "query")} for q in questions])
    write(output / "sources.json", [
        {key: d[key] for key in ("document_id", "native_document_id", "title", "source_locator")}
        for d in records.values()
    ])
    with (output / "passages.jsonl").open("x", encoding="utf-8") as stream:
        for message in rows(corpus / "messages_manifest.jsonl"):
            parts = spans.get(message["message_id"])
            if not parts:
                continue
            record = {key: message[key] for key in (
                "document_id", "message_id", "parent_message_id", "source_order", "role",
                "created_at", "content_hash", "content_type", "source_locator",
            )}
            record["passages"] = [
                {"start": start, "end": end, "text": message["content"][start:end], "chunks": chunks}
                for (start, end), chunks in sorted(parts.items())
            ]
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    write(output / "graph.json", {
        "heads": [{key: g[key] for key in ("document_id", "current_node_id")}
                  for g in rows(corpus / "conversation_graphs_manifest.jsonl") if g["document_id"] in documents],
        "nodes": [{key: n[key] for key in ("node_id", "message_id", "parent_node_id", "document_id")}
                  for n in rows(corpus / "graph_nodes_manifest.jsonl") if n["document_id"] in documents],
    })
    write(output / "source-receipt.json", {
        "chunk_manifest_hash": manifest_hash,
        "frozen_seal_sha256": sha256((frozen / "SHA256SUMS").read_bytes()).hexdigest(),
        "questions": len(questions), "conversations": len(documents), "messages_with_passages": len(spans),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.corpus, args.freeze, args.out)
