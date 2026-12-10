"""Build the frozen 75-conversation extension of the sealed 50-conversation pilot."""

import argparse
import importlib.util
import json
import resource
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np
import onnxruntime as ort
from rags import embedding
from rags.vector_store import build_verified_index
from tokenizers import Tokenizer

from cics.provenance import blake3_hex, embedding_build_id, hash_canonical_json
from cics.schemas import load_validators, validate_record


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def write_rows(path, records):
    with path.open("x", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")


def verify_freeze(frozen):
    for line in (frozen / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if sha256((frozen / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen input hash mismatch for {name}")


def load_model(primary, parent):
    model = primary / "model"
    expected = parent["embedding_policy"]["model_sha256"]
    for name, digest in expected.items():
        if sha256((model / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Pilot model hash mismatch for {name}")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(model / "bge-quantized.onnx"), options, providers=["CPUExecutionProvider"],
    )
    tokenizer = Tokenizer.from_file(str(model / "tokenizer.json"))
    tokenizer.no_padding()
    tokenizer.no_truncation()
    return session, tokenizer


def build(args):
    verify_freeze(args.freeze)
    selection = read(args.freeze / "selection-75.json")
    previous = args.archive / "project_data/cics-expanded-pilot-2026-12-08"
    primary = args.archive / "project_data/cics-semantic-pilot-2026-12-08"
    original_selection = read(previous / "selection.json")
    old_count = sum(map(len, original_selection.values()))
    if old_count != 50 or sum(map(len, selection.values())) != 75:
        raise ValueError("Expected the frozen 50- and 75-conversation selections")
    for shard, entries in original_selection.items():
        if not entries.items() <= selection[shard].items():
            raise ValueError("The extension must retain the original source assignments")

    args.out.mkdir(mode=0o700)
    started = perf_counter()
    spec = importlib.util.spec_from_file_location("pilot_chunk_replay", primary / "replay_chunking.py")
    replay = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(replay)
    replay.SELECTION = selection
    corpus = args.out / "chunks"
    replay.run(SimpleNamespace(
        exports=args.archive / "chat_exports", output=corpus,
        created_at=read(args.freeze / "frozen-at.json")["utc"], config=args.config,
    ))
    corpus_seconds = perf_counter() - started

    old_rows = rows(previous / "chunks/chunks_manifest.jsonl")
    chunks = rows(corpus / "chunks_manifest.jsonl")
    old_by_id = {row["chunk_id"]: (i, row) for i, row in enumerate(old_rows)}
    new = [row for row in chunks if row["chunk_id"] not in old_by_id]
    retained = [row for row in chunks if row["chunk_id"] in old_by_id]
    if len(retained) != len(old_rows) or any(old_by_id[r["chunk_id"]][1] != r for r in retained):
        raise ValueError("The extension changed previously sealed chunk records")

    old_store = previous / "store"
    parent = read(old_store / "embedding_receipt.json")
    matrix_path = old_store / "embeddings.npy"
    if blake3_hex(matrix_path.read_bytes()) != parent["vectors_blake3"]:
        raise ValueError("Parent vector matrix hash mismatch")
    old_vectors = np.load(matrix_path, allow_pickle=False)
    old_embedding_path = old_store / "embedding_manifest.jsonl"
    if blake3_hex(old_embedding_path.read_bytes()) != parent["embedding_manifest_blake3"]:
        raise ValueError("Parent embedding manifest hash mismatch")
    old_metadata = [row["metadata"] for row in rows(old_embedding_path)]
    if old_vectors.shape != (len(old_rows), embedding.DIMENSION):
        raise ValueError("Parent vector matrix shape mismatch")

    started = perf_counter()
    session, tokenizer = load_model(primary, parent)
    new_vectors, tokens, windows = embedding.matrix(session, tokenizer, [r["content"] for r in new])
    questions = read(args.freeze / "questions.json")
    query_matrix, _, _ = embedding.matrix(
        session, tokenizer, [embedding.QUERY_PREFIX + q["query"] for q in questions],
    )
    embedding_seconds = perf_counter() - started
    del session, tokenizer
    query_path = args.out / "query_embeddings.npy"
    np.save(query_path, query_matrix, allow_pickle=False)

    policy = {
        **parent["embedding_policy"],
        "retained_parent_build": parent["embedding_build_id"],
        "additional_batch": "only new canonical chunks, in manifest order",
        "query_batch": "frozen question order",
    }
    chunk_metadata = read(corpus / "chunks_manifest.meta.json")
    policy_hash = hash_canonical_json(policy)
    build_id = embedding_build_id(
        chunk_manifest_hash=chunk_metadata["manifest_hash"], model_id=embedding.MODEL_ID,
        model_revision=embedding.MODEL_REVISION, vector_dimension=embedding.DIMENSION,
        vector_dtype="float32", embedding_policy_hash=policy_hash,
        implementation_id="cics.bounded_extension", implementation_version="1",
    )
    new_by_id = {row["chunk_id"]: i for i, row in enumerate(new)}
    vectors = np.empty((len(chunks), embedding.DIMENSION), dtype="<f4")
    validators = load_validators(names=("embedding_manifest", "vector_payload"))
    entries, payloads = [], []
    for position, chunk in enumerate(chunks):
        chunk_id = chunk["chunk_id"]
        if chunk_id in old_by_id:
            index = old_by_id[chunk_id][0]
            vectors[position], stats = old_vectors[index], old_metadata[index]
        else:
            index = new_by_id[chunk_id]
            vectors[position] = new_vectors[index]
            stats = {"token_count": tokens[index], "windows": windows[index]}
        entry = {
            "schema_id": "cics.embedding_manifest_record.v1", "schema_version": 1,
            "row_index": position, "chunk_id": chunk_id, "embedding_build_id": build_id,
            "model_id": embedding.MODEL_ID, "model_revision": embedding.MODEL_REVISION,
            "vector_dimension": embedding.DIMENSION, "vector_dtype": "float32",
            "embedding_policy_hash": policy_hash, "vector_content_hash": blake3_hex(vectors[position].tobytes()),
            "metadata": stats,
        }
        payload = {
            "schema_id": "cics.vector_payload.v1", "schema_version": 1,
            "chunk_id": chunk_id, "document_id": chunk["document_id"],
            "chunk_manifest_id": chunk_metadata["manifest_id"], "embedding_build_id": build_id,
            "content_hash": chunk["content_hash"], "content_ref": f"chunks_manifest.jsonl#{position}",
            "message_ids": list(dict.fromkeys(span["message_id"] for span in chunk["source_spans"])),
            **{k: chunk[k] for k in ("source_id", "section", "language", "chunk_ordinal")},
        }
        validate_record(validators["embedding_manifest"], entry)
        validate_record(validators["vector_payload"], payload)
        entries.append(entry)
        payloads.append(payload)

    store = args.out / "store"
    store.mkdir()
    np.save(store / "embeddings.npy", vectors, allow_pickle=False)
    write_rows(store / "embedding_manifest.jsonl", entries)
    write_rows(store / "vector_payloads.jsonl", payloads)
    started = perf_counter()
    with closing(build_verified_index(
        store / "qdrant_local", "cics_evidence_pilot", vectors, payloads,
    )):
        pass
    write(args.out / "build-receipt.json", {
        "conversations": 75, "chunks": len(chunks), "unchanged_chunks_and_vectors": len(retained),
        "additional_chunks": len(new), "new_document_windows": sum(windows),
        "parent_embedding_build": parent["embedding_build_id"], "embedding_build_id": build_id,
        "embedding_policy": policy, "embedding_policy_hash": policy_hash,
        "chunk_manifest_id": chunk_metadata["manifest_id"],
        "chunk_manifest_blake3": chunk_metadata["manifest_hash"],
        "embeddings_blake3": blake3_hex((store / "embeddings.npy").read_bytes()),
        "embedding_manifest_blake3": blake3_hex((store / "embedding_manifest.jsonl").read_bytes()),
        "vector_payloads_blake3": blake3_hex((store / "vector_payloads.jsonl").read_bytes()),
        "query_matrix_sha256": sha256(query_path.read_bytes()).hexdigest(),
        "sealed_questions_sha256": sha256((args.freeze / "questions.json").read_bytes()).hexdigest(),
        "corpus_seconds": corpus_seconds, "embedding_plus_model_load_seconds": embedding_seconds,
        "index_with_reopen_verification_seconds": perf_counter() - started,
        "point_count_verified": len(chunks),
        "peak_rss_kib_build_process": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "persistent_bytes": sum(p.stat().st_size for p in args.out.rglob("*") if p.is_file()),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/examples/cics.example.toml"))
    build(parser.parse_args())
