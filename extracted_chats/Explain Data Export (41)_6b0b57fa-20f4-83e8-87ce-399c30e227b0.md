# Explain Data Export (41)

- Conversation ID: `6b0b57fa-20f4-83e8-87ce-399c30e227b0`
- Exported: 2026-12-08T21:58:43.761Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

This confirms `extract_projects.py` is not a source-ingestion or conversation-normalization component. It is a downstream entity-discovery script that scans an existing Qdrant collection.

### Assessment

<badge color="warning">Do not promote as an ingestion component</badge>

It has a few reusable techniques:

- Batched Qdrant scrolling using continuation offsets.
- Evidence association between extracted candidates and chunk IDs.
- Candidate aggregation and mention counting.

But its dependencies and assumptions make it unsuitable for CICS's current stage:

1. **Qdrant dependency:** It assumes embeddings and vector storage already exist. We need to produce validated chunks before reaching that stage.
2. **Unstable extraction:** Regex-based name detection can produce false positives and miss names that do not match its patterns.
3. **Lossy identity:** `normalize_key()` creates a slug-like identifier, not an immutable entity identity.
4. **Incomplete provenance:** Evidence only carries chunk ID, source filename, and section. It lacks canonical message references and source spans.
5. **Nondeterministic output:** `set()` iteration is used for aliases, and output ordering has no stable tie-breaker.
6. **No schema validation:** Candidate records are written without validating their structure or references.
7. **Hard-coded environment:** Collection, endpoint, and output location are embedded in the script.

### Updated donor conclusions

The R2 scripts inspected so far fall into three distinct groups:

| Donor | Function | CICS relevance |
|---|---|---|
| `chunk_chat_corpus.py` | File-based text chunking | Segmentation algorithms only |
| `normalize_projects.py` | Entity candidate normalization | Later registry enrichment |
| `extract_projects.py` | Qdrant-based entity discovery | Later registry enrichment |

None supplies the missing normalized conversation-record pipeline.

This is useful because it prevents us from mistaking an existing downstream RAG workflow for a complete CICS ingestion implementation.

## Next inspection: embedding pipeline

We should now inspect the R2 embedding implementation. It will tell us whether there is a salvageable matrix-generation component and exactly what assumptions must change to consume the canonical chunks manifest.

```bash
sed -n '1,300p' recovery/donor_snapshots/R2/scripts/create_embeddings.py
```

No files have been changed.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
import argparse \
import gc \
import json \
import os \
import sys \
import tempfile \
from pathlib import Path \
from typing import Any, Dict, List, Sequence \
&#x20;\
import numpy as np \
from numpy.lib.format import open_memmap \
from sentence_transformers import SentenceTransformer \
&#x20;\
&#x20;\
DEFAULT_CHUNK_DIR = Path("\~/cics/corpora/coding/chunks").expanduser() \
DEFAULT_OUTPUT_FILE = Path("\~/cics/corpora/coding/embeddings/coding_embeddings.npy").expanduser() \
DEFAULT_CHECKPOINT_FILE = Path("\~/cics/runtime/embedding_checkpoint.json").expanduser() \
&#x20;\
DEFAULT_MODEL_NAME = "nomic-ai/nomic-embed-text-v1.5" \
DEFAULT_VECTOR_DIM = 768 \
&#x20;\
PREFERRED_BATCH_SIZE = 32 \
FALLBACK_BATCH_SIZES = (32, 16, 8) \
&#x20;\
&#x20;\
def parse_args() -> argparse.Namespace: \
&#x20;   parser = argparse.ArgumentParser( \
&#x20;       description=( \
&#x20;           "Deterministically generate embeddings for chunk .txt files and " \
&#x20;           "persist them to a single .npy matrix with checkpoint resume." \
&#x20;       ) \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--chunk-dir", \
&#x20;       type=Path, \
&#x20;       default=DEFAULT_CHUNK_DIR, \
&#x20;       help=f"Directory containing chunk .txt files recursively (default: {DEFAULT_CHUNK_DIR})", \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--output-file", \
&#x20;       type=Path, \
&#x20;       default=DEFAULT_OUTPUT_FILE, \
&#x20;       help=f"Output .npy embedding matrix path (default: {DEFAULT_OUTPUT_FILE})", \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--checkpoint-file", \
&#x20;       type=Path, \
&#x20;       default=DEFAULT_CHECKPOINT_FILE, \
&#x20;       help=f"Checkpoint JSON path (default: {DEFAULT_CHECKPOINT_FILE})", \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--model", \
&#x20;       type=str, \
&#x20;       default=DEFAULT_MODEL_NAME, \
&#x20;       help=f"Embedding model name (default: {DEFAULT_MODEL_NAME})", \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--batch-size", \
&#x20;       type=int, \
&#x20;       default=PREFERRED_BATCH_SIZE, \
&#x20;       help=f"Preferred batch size (default: {PREFERRED_BATCH_SIZE})", \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--expected-count", \
&#x20;       type=int, \
&#x20;       default=None, \
&#x20;       help="Optional authoritative expected chunk count. Hard-fails on mismatch.", \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--device", \
&#x20;       type=str, \
&#x20;       default="cpu", \
&#x20;       help='Device for SentenceTransformer (default: "cpu")', \
&#x20;   ) \
&#x20;   parser.add_argument( \
&#x20;       "--rebuild", \
&#x20;       action="store_true", \
&#x20;       help="Ignore existing checkpoint/output and start from zero.", \
&#x20;   ) \
&#x20;   return parser.parse_args() \
&#x20;\
&#x20;\
def atomic_write_json(path: Path, payload: Dict[str, Any]) -> None: \
&#x20;   path.parent.mkdir(parents=True, exist_ok=True) \
&#x20;   with tempfile.NamedTemporaryFile( \
&#x20;       "w", \
&#x20;       dir=path.parent, \
&#x20;       delete=False, \
&#x20;       encoding="utf-8", \
&#x20;   ) as tmp: \
&#x20;       json.dump(payload, tmp, indent=2, sort_keys=True) \
&#x20;       tmp.write("\n") \
&#x20;       tmp_path = Path(tmp.name) \
&#x20;   os.replace(tmp_path, path) \
&#x20;\
&#x20;\
def collect_chunk_files(chunk_dir: Path) -> List[Path]\: \
&#x20;   if not chunk_dir.exists(): \
&#x20;       raise FileNotFoundError(f"Chunk directory does not exist: {chunk_dir}") \
&#x20;   if not chunk_dir.is_dir(): \
&#x20;       raise NotADirectoryError(f"Chunk path is not a directory: {chunk_dir}") \
&#x20;\
&#x20;   chunk_files = sorted( \
&#x20;       p for p in chunk_dir.rglob("\*.txt") \
&#x20;       if p.is_file() \
&#x20;   ) \
&#x20;\
&#x20;   if not chunk_files: \
&#x20;       raise RuntimeError(f"No .txt chunk files found recursively in {chunk_dir}") \
&#x20;\
&#x20;   return chunk_files \
&#x20;\
&#x20;\
def read_checkpoint(path: Path) -> Dict[str, Any] | None: \
&#x20;   if not path.exists(): \
&#x20;       return None \
&#x20;   with path.open("r", encoding="utf-8") as fh: \
&#x20;       return json.load(fh) \
&#x20;\
&#x20;\
def validate_checkpoint( \
&#x20;   checkpoint: Dict[str, Any], \
&#x20;   model_name: str, \
&#x20;   output_file: Path, \
&#x20;   chunk_count: int, \
&#x20;   vector_dim: int, \
) -> int: \
&#x20;   required_keys = { \
&#x20;       "model_name", \
&#x20;       "output_file", \
&#x20;       "chunk_count", \
&#x20;       "vector_dim", \
&#x20;       "next_index", \
&#x20;   } \
&#x20;   missing = required_keys - set(checkpoint) \
&#x20;   if missing: \
&#x20;       raise RuntimeError(f"Checkpoint missing required keys: {sorted(missing)}") \
&#x20;\
&#x20;   if checkpoint["model_name"] != model_name: \
&#x20;       raise RuntimeError( \
&#x20;           f"Checkpoint model mismatch: {checkpoint['model_name']} != {model_name}" \
&#x20;       ) \
&#x20;\
&#x20;   if Path(checkpoint["output_file"]).expanduser() != output_file: \
&#x20;       raise RuntimeError( \
&#x20;           f"Checkpoint output mismatch: {checkpoint['output_file']} != {output_file}" \
&#x20;       ) \
&#x20;\
&#x20;   if int(checkpoint["chunk_count"]) != chunk_count: \
&#x20;       raise RuntimeError( \
&#x20;           f"Checkpoint chunk_count mismatch: {checkpoint['chunk_count']} != {chunk_count}" \
&#x20;       ) \
&#x20;\
&#x20;   if int(checkpoint["vector_dim"]) != vector_dim: \
&#x20;       raise RuntimeError( \
&#x20;           f"Checkpoint vector_dim mismatch: {checkpoint['vector_dim']} != {vector_dim}" \
&#x20;       ) \
&#x20;\
&#x20;   next_index = int(checkpoint["next_index"]) \
&#x20;   if next_index < 0 or next_index > chunk_count: \
&#x20;       raise RuntimeError( \
&#x20;           f"Checkpoint next_index out of range: {next_index} for chunk_count={chunk_count}" \
&#x20;       ) \
&#x20;\
&#x20;   return next_index \
&#x20;\
&#x20;\
def read_chunk_text(path: Path) -> str: \
&#x20;   return path.read_text(encoding="utf-8", errors="strict").strip() \
&#x20;\
&#x20;\
def ensure_parent_dir(path: Path) -> None: \
&#x20;   path.parent.mkdir(parents=True, exist_ok=True) \
&#x20;\
&#x20;\
def create_or_open_matrix( \
&#x20;   output_file: Path, \
&#x20;   chunk_count: int, \
&#x20;   vector_dim: int, \
&#x20;   rebuild: bool, \
) -> np.memmap: \
&#x20;   ensure_parent_dir(output_file) \
&#x20;\
&#x20;   if rebuild: \
&#x20;       if output_file.exists(): \
&#x20;           output_file.unlink() \
&#x20;       mode = "w+" \
&#x20;   else: \
&#x20;       mode = "r+" if output_file.exists() else "w+" \
&#x20;\
&#x20;   return open_memmap( \
&#x20;       filename=str(output_file), \
&#x20;       mode=mode, \
&#x20;       dtype=np.float32, \
&#x20;       shape=(chunk_count, vector_dim), \
&#x20;   ) \
&#x20;\
&#x20;\
def load_model(model_name: str, device: str) -> SentenceTransformer: \
&#x20;   return SentenceTransformer( \
&#x20;       model_name, \
&#x20;       trust_remote_code=True, \
&#x20;       device=device, \
&#x20;   ) \
&#x20;\
&#x20;\
def infer_vector_dim( \
&#x20;   model: SentenceTransformer, \
&#x20;   sample_text: str, \
) -> int: \
&#x20;   sample_embedding = model.encode( \
&#x20;       [sample_text], \
&#x20;       batch_size=1, \
&#x20;       show_progress_bar=False, \
&#x20;       convert_to_numpy=True, \
&#x20;       normalize_embeddings=False, \
&#x20;   ) \
&#x20;   if sample_embedding.ndim != 2 or sample_embedding.shape[0] != 1: \
&#x20;       raise RuntimeError( \
&#x20;           f"Unexpected sample embedding shape: {sample_embedding.shape}" \
&#x20;       ) \
&#x20;   return int(sample_embedding.shape[1]) \
&#x20;\
&#x20;\
def build_batch_candidates(preferred_batch_size: int) -> List[int]\: \
&#x20;   candidates: List[int] = [] \
&#x20;   if preferred_batch_size >= 1: \
&#x20;       candidates.append(preferred_batch_size) \
&#x20;   for size in FALLBACK_BATCH_SIZES: \
&#x20;       if size not in candidates: \
&#x20;           candidates.append(size) \
&#x20;   candidates = [size for size in candidates if size >= 1] \
&#x20;   return candidates \
&#x20;\
&#x20;\
def is_memory_related_error(exc: BaseException) -> bool: \
&#x20;   if isinstance(exc, MemoryError): \
&#x20;       return True \
&#x20;\
&#x20;   msg = str(exc).lower() \
&#x20;   memory_markers = ( \
&#x20;       "out of memory", \
&#x20;       "oom", \
&#x20;       "cannot allocate memory", \
&#x20;       "std::bad_alloc", \
&#x20;       "not enough memory", \
&#x20;       "allocation", \
&#x20;   ) \
&#x20;   return any(marker in msg for marker in memory_markers) \
&#x20;\
&#x20;\
def encode_with_fallback( \
&#x20;   model: SentenceTransformer, \
&#x20;   texts: Sequence[str], \
&#x20;   preferred_batch_size: int, \
) -> tuple[np.ndarray, int]\: \
&#x20;   last_exc: BaseException | None = None \
&#x20;\
&#x20;   for candidate_size in build_batch_candidates(preferred_batch_size): \
&#x20;       try: \
&#x20;           embeddings = model.encode( \
&#x20;               list(texts), \
&#x20;               batch_size=candidate_size, \
&#x20;               show_progress_bar=False, \
&#x20;               convert_to_numpy=True, \
&#x20;               normalize_embeddings=False, \
&#x20;           ) \
&#x20;           return embeddings, candidate_size \
&#x20;       except Exception as exc:  # noqa: BLE001 \
&#x20;           last_exc = exc \
&#x20;           if not is_memory_related_error(exc) or candidate_size <= 8: \
&#x20;               raise \
&#x20;           gc.collect() \
&#x20;\
&#x20;   if last_exc is not None: \
&#x20;       raise last_exc \
&#x20;\
&#x20;   raise RuntimeError("encode_with_fallback failed without raising a concrete exception") \
&#x20;\
&#x20;\
def write_checkpoint( \
&#x20;   checkpoint_file: Path, \
&#x20;   model_name: str, \
&#x20;   output_file: Path, \
&#x20;   chunk_count: int, \
&#x20;   vector_dim: int, \
&#x20;   next_index: int, \
) -> None: \
&#x20;   payload = { \
&#x20;       "model_name": model_name, \
&#x20;       "output_file": str(output_file), \
&#x20;       "chunk_count": chunk_count, \
&#x20;       "vector_dim": vector_dim, \
&#x20;       "next_index": next_index, \
&#x20;   } \
&#x20;   atomic_write_json(checkpoint_file, payload) \
&#x20;\
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This is a substantially more useful donor than the previous R2 scripts. It contains a real embedding-generation engine with batching, memory fallback, memory-mapped output, and checkpoint recovery.

However, it still assumes that chunk files are the authoritative input. CICS needs the canonical chunks manifest to be authoritative.

### What is worth retaining

| Component | Assessment |
|---|---|
| SentenceTransformer integration | Retain |
| Memory-mapped NumPy matrix | Retain |
| Atomic checkpoint JSON writes | Retain, with stronger identity binding |
| Batch-size fallback | Retain |
| Runtime memory cleanup | Retain |
| Model dimension inference | Retain, but validate against policy |
| CPU/device selection | Retain as runtime configuration |
| Recursive filesystem chunk discovery | Replace |
| Filesystem-order row assignment | Replace |
| Checkpoint identity | Strengthen |
| Matrix creation/rebuild | Redesign for safe artifact lifecycle |

### Critical contract gaps

**1. No chunk identity binding**

The script sorts `.txt` paths and treats their position as the row identity. CICS requires every embedding row to explicitly identify its `chunk_id`.

**2. Checkpoints are insufficiently bound**

The checkpoint currently records model name, output path, chunk count, dimension, and next index. It does not bind:

- chunks manifest hash;
- embedding policy hash;
- model revision;
- vector dtype;
- embedding implementation identity/version.

A checkpoint could therefore be resumed against changed chunk contents if the count stayed the same.

**3. Matrix integrity is not established**

The script opens an existing matrix based on its path and expected shape. It does not establish that the existing matrix contains the expected completed rows or that its contents match the checkpoint.

**4. Model identity is incomplete**

A model name alone does not establish the exact model revision or implementation used to generate the vectors.

### R2 embedding donor disposition

<badge color="success">Strong implementation donor</badge>

This is the first R2 component we've inspected that contains a substantial reusable implementation rather than mostly domain-specific discovery logic.

I would retain its encoding engine and memory-management techniques, then place a CICS-controlled adapter around them:

```text
chunks_manifest.jsonl
        |
        v
Validate chunk records and manifest hash
        |
        v
Resolve ordered chunk_id → text
        |
        v
SentenceTransformer encoding engine
        |
        v
Validated NumPy matrix
        |
        +---- embedding_manifest.jsonl
        |
        +---- embedding_manifest.meta.json
        |
        +---- checkpoint bound to build identity
```

The row order must be explicit and reproducible. The embedding manifest must bind each `row_index` to its `chunk_id`.

## Next: inspect the rest of the embedding implementation

The source supplied ends at `write_checkpoint()`. I need the remaining execution and recovery logic before deciding how much of this donor can be retained safely.

```bash
sed -n '280,560p' recovery/donor_snapshots/R2/scripts/create_embeddings.py
```

No files have been changed.

## User

\
&#x20;   raise RuntimeError("encode_with_fallback failed without raising a concrete exception") \
&#x20;\
&#x20;\
def write_checkpoint( \
&#x20;   checkpoint_file: Path, \
&#x20;   model_name: str, \
&#x20;   output_file: Path, \
&#x20;   chunk_count: int, \
&#x20;   vector_dim: int, \
&#x20;   next_index: int, \
) -> None: \
&#x20;   payload = { \
&#x20;       "model_name": model_name, \
&#x20;       "output_file": str(output_file), \
&#x20;       "chunk_count": chunk_count, \
&#x20;       "vector_dim": vector_dim, \
&#x20;       "next_index": next_index, \
&#x20;   } \
&#x20;   atomic_write_json(checkpoint_file, payload) \
&#x20;\
&#x20;\
def main() -> int: \
&#x20;   args = parse_args() \
&#x20;\
&#x20;   chunk_dir = args.chunk_dir.expanduser() \
&#x20;   output_file = args.output_file.expanduser() \
&#x20;   checkpoint_file = args.checkpoint_file.expanduser() \
&#x20;   model_name = args.model \
&#x20;   preferred_batch_size = int(args.batch_size) \
&#x20;   device = args.device \
&#x20;\
&#x20;   if preferred_batch_size < 1: \
&#x20;       raise ValueError("--batch-size must be >= 1") \
&#x20;\
&#x20;   chunk_files = collect_chunk_files(chunk_dir) \
&#x20;   chunk_count = len(chunk_files) \
&#x20;\
&#x20;   if args.expected_count is not None and chunk_count != args.expected_count: \
&#x20;       raise RuntimeError( \
&#x20;           f"Authoritative expected_count mismatch: discovered {chunk_count}, " \
&#x20;           f"expected {args.expected_count}" \
&#x20;       ) \
&#x20;\
&#x20;   print(f"[embed] chunk_dir={chunk_dir}") \
&#x20;   print(f"[embed] output_file={output_file}") \
&#x20;   print(f"[embed] checkpoint_file={checkpoint_file}") \
&#x20;   print(f"[embed] model={model_name}") \
&#x20;   print(f"[embed] device={device}") \
&#x20;   print(f"[embed] discovered_chunk_count={chunk_count}") \
&#x20;   print(f"[embed] preferred_batch_size={preferred_batch_size}") \
&#x20;\
&#x20;   if args.rebuild: \
&#x20;       print("[embed] rebuild mode enabled") \
&#x20;       if checkpoint_file.exists(): \
&#x20;           checkpoint_file.unlink() \
&#x20;\
&#x20;   if not output_file.parent.exists(): \
&#x20;       output_file.parent.mkdir(parents=True, exist_ok=True) \
&#x20;   if not checkpoint_file.parent.exists(): \
&#x20;       checkpoint_file.parent.mkdir(parents=True, exist_ok=True) \
&#x20;\
&#x20;   model = load_model(model_name, device=device) \
&#x20;\
&#x20;   sample_text = read_chunk_text(chunk_files[0]) \
&#x20;   vector_dim = infer_vector_dim(model, sample_text) \
&#x20;\
&#x20;   if vector_dim != DEFAULT_VECTOR_DIM: \
&#x20;       raise RuntimeError( \
&#x20;           f"Model vector dimension mismatch: got {vector_dim}, expected {DEFAULT_VECTOR_DIM}" \
&#x20;       ) \
&#x20;\
&#x20;   next_index = 0 \
&#x20;   checkpoint = read_checkpoint(checkpoint_file) \
&#x20;   if checkpoint is not None and not args.rebuild: \
&#x20;       next_index = validate_checkpoint( \
&#x20;           checkpoint=checkpoint, \
&#x20;           model_name=model_name, \
&#x20;           output_file=output_file, \
&#x20;           chunk_count=chunk_count, \
&#x20;           vector_dim=vector_dim, \
&#x20;       ) \
&#x20;       print(f"[embed] resuming from checkpoint next_index={next_index}") \
&#x20;\
&#x20;   matrix = create_or_open_matrix( \
&#x20;       output_file=output_file, \
&#x20;       chunk_count=chunk_count, \
&#x20;       vector_dim=vector_dim, \
&#x20;       rebuild=args.rebuild, \
&#x20;   ) \
&#x20;\
&#x20;   if next_index >= chunk_count: \
&#x20;       print("[embed] embeddings already complete according to checkpoint") \
&#x20;       return 0 \
&#x20;\
&#x20;   for start in range(next_index, chunk_count, preferred_batch_size): \
&#x20;       end = min(start + preferred_batch_size, chunk_count) \
&#x20;       batch_paths = chunk_files[start:end] \
&#x20;       batch_texts = [read_chunk_text(path) for path in batch_paths] \
&#x20;\
&#x20;       embeddings, actual_batch_size = encode_with_fallback( \
&#x20;           model=model, \
&#x20;           texts=batch_texts, \
&#x20;           preferred_batch_size=preferred_batch_size, \
&#x20;       ) \
&#x20;\
&#x20;       if embeddings.ndim != 2: \
&#x20;           raise RuntimeError(f"Unexpected embedding rank: {embeddings.ndim}") \
&#x20;       if embeddings.shape[0] != len(batch_texts): \
&#x20;           raise RuntimeError( \
&#x20;               f"Embedding row mismatch: got {embeddings.shape[0]}, expected {len(batch_texts)}" \
&#x20;           ) \
&#x20;       if embeddings.shape[1] != vector_dim: \
&#x20;           raise RuntimeError( \
&#x20;               f"Embedding dimension mismatch: got {embeddings.shape[1]}, expected {vector_dim}" \
&#x20;           ) \
&#x20;\
&#x20;       matrix[start:end] = embeddings.astype(np.float32, copy=False) \
&#x20;       matrix.flush() \
&#x20;\
&#x20;       write_checkpoint( \
&#x20;           checkpoint_file=checkpoint_file, \
&#x20;           model_name=model_name, \
&#x20;           output_file=output_file, \
&#x20;           chunk_count=chunk_count, \
&#x20;           vector_dim=vector_dim, \
&#x20;           next_index=end, \
&#x20;       ) \
&#x20;\
&#x20;       print( \
&#x20;           f"[embed] wrote batch start={start} end={end} " \
&#x20;           f"done={end}/{chunk_count} actual_batch_size={actual_batch_size}" \
&#x20;       ) \
&#x20;\
&#x20;       gc.collect() \
&#x20;\
&#x20;   print("[embed] completed successfully") \
&#x20;   return 0 \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   try: \
&#x20;       raise SystemExit(main()) \
&#x20;   except KeyboardInterrupt: \
&#x20;       print("\n[embed] interrupted", file=sys.stderr) \
&#x20;       raise SystemExit(130)(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The remainder confirms the embedding engine is reusable, but its recovery guarantees are weaker than they initially appeared.

### Additional findings

**1. Resume trusts the checkpoint without verifying matrix contents.**

The script resumes at `next_index`, but never verifies that previously written rows are intact. A checkpoint can claim completion even if the matrix is truncated, corrupted, or replaced.

**2. Rebuild is destructive.**

`--rebuild` deletes the checkpoint and opens the output matrix in `w+` mode, deleting any existing matrix. That is acceptable only for an explicitly authorized disposable build, not as the default CICS artifact lifecycle.

**3. Batch fallback has a boundary condition.**

`encode_with_fallback()` retries smaller batches only for memory-related exceptions. That is sensible, but its fallback sequence is fixed and does not necessarily reach a batch size of one. This is a tuning issue, not a reason to discard the engine.

**4. The completion check is not an integrity check.**

`next_index >= chunk_count` causes an immediate successful exit. There is no final matrix shape/dtype/content verification or embedding manifest validation.

**5. The model is loaded before checkpoint compatibility is established.**

The script loads the model and computes a sample embedding before validating the checkpoint. This wastes time on an invalid resume and makes the checkpoint validation less useful as an early gate.

### Final assessment of this donor

<badge color="success">Retain the encoding engine</badge>

The reusable core is:

- `SentenceTransformer` model loading and encoding;
- model dimension inference;
- batch-size fallback;
- NumPy memory-mapped matrix writes;
- batch flushing;
- atomic checkpoint serialization.

The CICS adapter must supply the missing governance:

- canonical chunk-manifest input;
- explicit `row_index` to `chunk_id` mapping;
- model revision and implementation identity;
- policy-bound embedding build identity;
- checkpoint binding to the exact chunks manifest;
- matrix shape, dtype, and integrity verification;
- embedding manifest and sidecar generation;
- non-destructive staging and promotion.

We should not rewrite the embedding engine from scratch. We should isolate and adapt it after the chunk-record contract is implemented.

## Next: inspect the Qdrant loader

This is the next downstream boundary. It will show whether the donor has useful payload construction and batch-loading logic, and whether it can be adapted to consume the CICS vector payload schema.

```bash
sed -n '1,300p' recovery/donor_snapshots/R2/scripts/load_chat_embeddings_to_qdrant.py
```

No files have been changed.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
import re \
from pathlib import Path \
from typing import List \
&#x20;\
import numpy as np \
from qdrant_client import QdrantClient \
from qdrant_client.models import PointStruct \
&#x20;\
\# ============================================================ \
\# HARDENED CHAT RAG → QDRANT LOADER \
\# ============================================================ \
\# Guarantees: \
\# - deterministic ordering (sorted chunk files) \
\# - 1:1 mapping: chunk file index == embedding row index \
\# - full metadata payload preservation \
\# - traceability back to original source \
\# ============================================================ \
&#x20;\
CHUNK_ROOT = Path("/home/kimberly/cics/corpora/chats/chunks") \
EMBEDDINGS_PATH = Path("/home/kimberly/cics/corpora/chats/embeddings/chat_embeddings.npy") \
&#x20;\
COLLECTION_NAME = "chat_rag" \
BATCH_SIZE = 256 \
&#x20;\
QDRANT_HOST = "localhost" \
QDRANT_PORT = 6333 \
&#x20;\
&#x20;\
\# ============================================================ \
\# UTILITIES \
\# ============================================================ \
&#x20;\
def collect_chunk_files(root: Path) -> List[Path]\: \
&#x20;   files = sorted(p for p in root.rglob("\*.txt") if p.is_file()) \
&#x20;   if not files: \
&#x20;       raise RuntimeError(f"No chunk files found under {root}") \
&#x20;   return files \
&#x20;\
&#x20;\
def parse_chunk_metadata(path: Path): \
&#x20;   """ \
&#x20;   Extract: \
&#x20;   - section \
&#x20;   - language \
&#x20;   - source_file \
&#x20;   - chunk_index \
&#x20;   - source_id \
&#x20;   """ \
&#x20;\
&#x20;   parts = path.parts \
&#x20;\
&#x20;   try: \
&#x20;       idx = parts.index("chunks") \
&#x20;   except ValueError: \
&#x20;       raise RuntimeError(f"Invalid chunk path (missing 'chunks'): {path}") \
&#x20;\
&#x20;   section = parts[idx + 1] \
&#x20;   language = parts[idx + 2] \
&#x20;\
&#x20;   filename = path.name \
&#x20;\
&#x20;   # Expected format: \
&#x20;   # stem__sourceid__language_chunk_000123.txt \
&#x20;   match = re.match(r"(.+)\_\_([a-f0-9]+)\_\_([a-z]+)\_chunk\_(\d+)\\.txt", filename) \
&#x20;\
&#x20;   if not match: \
&#x20;       raise RuntimeError(f"Invalid chunk filename format: {filename}") \
&#x20;\
&#x20;   stem = match.group(1) \
&#x20;   source_id = match.group(2) \
&#x20;   lang_check = match.group(3) \
&#x20;   chunk_index = int(match.group(4)) \
&#x20;\
&#x20;   if lang_check != language: \
&#x20;       raise RuntimeError(f"Language mismatch in filename vs path: {path}") \
&#x20;\
&#x20;   return { \
&#x20;       "section": section, \
&#x20;       "language": language, \
&#x20;       "source_file": stem, \
&#x20;       "source_id": source_id, \
&#x20;       "chunk_index": chunk_index, \
&#x20;   } \
&#x20;\
&#x20;\
def load_chunk_text(path: Path) -> str: \
&#x20;   return path.read_text(encoding="utf-8").strip() \
&#x20;\
&#x20;\
\# ============================================================ \
\# MAIN \
\# ============================================================ \
&#x20;\
def main(): \
&#x20;   print("=== QDRANT INGEST (HARDENED) ===") \
&#x20;\
&#x20;   chunk_files = collect_chunk_files(CHUNK_ROOT) \
&#x20;   embeddings = np.load(EMBEDDINGS_PATH) \
&#x20;\
&#x20;   if embeddings.ndim != 2: \
&#x20;       raise RuntimeError(f"Embeddings must be 2D, got {embeddings.shape}") \
&#x20;\
&#x20;   if len(chunk_files) != embeddings.shape[0]\: \
&#x20;       raise RuntimeError( \
&#x20;           f"Mismatch: {len(chunk_files)} chunk files vs {embeddings.shape[0]} embedding rows" \
&#x20;       ) \
&#x20;\
&#x20;   print(f"Chunk files: {len(chunk_files)}") \
&#x20;   print(f"Embeddings shape: {embeddings.shape}") \
&#x20;\
&#x20;   client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT) \
&#x20;\
&#x20;   total = len(chunk_files) \
&#x20;   uploaded = 0 \
&#x20;\
&#x20;   for start in range(0, total, BATCH_SIZE): \
&#x20;       end = min(start + BATCH_SIZE, total) \
&#x20;       batch_points = [] \
&#x20;\
&#x20;       for idx in range(start, end): \
&#x20;           chunk_path = chunk_files[idx] \
&#x20;           vector = embeddings[idx] \
&#x20;\
&#x20;           meta = parse_chunk_metadata(chunk_path) \
&#x20;           text = load_chunk_text(chunk_path) \
&#x20;\
&#x20;           payload = { \
&#x20;               "chunk_id": f"{meta['source_id']}\_{meta['chunk_index']}", \
&#x20;               "section": meta["section"], \
&#x20;               "language": meta["language"], \
&#x20;               "source_file": meta["source_file"], \
&#x20;               "source_id": meta["source_id"], \
&#x20;               "chunk_index": meta["chunk_index"], \
&#x20;               "embedding_row_index": idx, \
&#x20;               "text": text, \
&#x20;               "chunk_path": str(chunk_path), \
&#x20;           } \
&#x20;\
&#x20;           point = PointStruct( \
&#x20;               id=idx, \
&#x20;               vector=vector.tolist(), \
&#x20;               payload=payload, \
&#x20;           ) \
&#x20;\
&#x20;           batch_points.append(point) \
&#x20;\
&#x20;       client.upsert( \
&#x20;           collection_name=COLLECTION_NAME, \
&#x20;           points=batch_points, \
&#x20;       ) \
&#x20;\
&#x20;       uploaded = end \
&#x20;       print(f"[UPLOAD] {uploaded}/{total}") \
&#x20;\
&#x20;   print("=== COMPLETE ===") \
&#x20;   print(f"Total vectors uploaded: {uploaded}") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main()(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This loader is a useful example of the final embedding-to-Qdrant integration, but its claimed 1:1 mapping is only positional. It does not establish that the embedding row actually belongs to the chunk being uploaded.

That distinction is central to CICS.

### Assessment

<badge color="warning">Adapt payload and batching concepts; replace identity and mapping</badge>

| Component | Disposition | Reason |
|---|---|---|
| Batched Qdrant upserts | Retain | Useful ingestion mechanism |
| NumPy vector loading | Retain with validation | Matrix must be bound to its embedding manifest |
| Payload construction | Adapt | Use canonical `vector_payload_v1` |
| Chunk metadata extraction from filenames | Reject | Filenames are not canonical records |
| Sorted-file row mapping | Replace | Use explicit `row_index` → `chunk_id` |
| Integer point IDs | Replace | Use stable canonical identity |
| Absolute `chunk_path` payload | Reject | Machine-specific locator |
| Source traceability | Strengthen | Include canonical document and manifest references |

### Three significant problems

**1. Chunk identity is reconstructed incorrectly.**

```python
"chunk_id": f"{meta['source_id']}_{meta['chunk_index']}"
```

This is not the CICS `chunk_id` identity function. It does not bind the document, ordered source spans, content hash, chunker version, and chunk policy hash.

**2. Qdrant point identity is positional.**

```python
id=idx
```

If the corpus changes and records shift positions, the same Qdrant point IDs can represent different chunks. That creates a risk of overwriting unrelated records.

**3. The loader has no build-level consistency check.**

It checks that the number of chunk files equals the number of embedding rows. Equal counts do not prove that they contain the same chunks in the same order.

### CICS target

The loader should consume three validated inputs:

1. `chunks_manifest.jsonl`
2. `embedding_manifest.jsonl` and its metadata
3. The embedding matrix

It should verify the manifest relationship before uploading anything. Each vector payload should then identify the canonical chunk and document, the chunk manifest, the embedding build, and the retrieval text or approved content reference.

No filesystem paths or positional identities should become retrieval authority.

---

## Where we stand in the R2 review

| Subsystem | Finding |
|---|---|
| Chat chunking | Useful segmentation algorithms; incompatible pipeline |
| Project extraction | Downstream Qdrant-dependent entity discovery |
| Project normalization | Later entity-registry enrichment |
| Embedding generation | Strong reusable encoding engine; needs manifest-bound control |
| Qdrant loading | Reusable batching; needs canonical identity and referential validation |

We have now identified reusable implementation material for both chunking and embeddings. We have not yet established that the complete R2 retrieval pipeline is safe to promote.

## Next: inspect the query implementation

This is the other half of the retrieval contract. We need to see whether it trusts Qdrant payloads, reconstructs identities, or has any useful retrieval behavior worth preserving.

```bash
sed -n '1,240p' recovery/donor_snapshots/R2/scripts/query_chat_rag.py
```

No files have been changed.

## User

import sys
from pathlib import Path
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

COLLECTION_NAME = "chat_rag"
CHUNK_DIR = Path("/home/kimberly/cics/corpora/chats/chunks")

model = SentenceTransformer(
    "nomic-ai/nomic-embed-text-v1.5",
    trust_remote_code=True,
)

client = QdrantClient(host="localhost", port=6333)

if len(sys.argv) < 2:
    print("Usage: python query_chat_rag.py \"your query here\"")
    sys.exit(1)

query = " ".join(sys.argv[1:])
query_vector = model.encode(query).tolist()

results = client.query_points(
    collection_name=COLLECTION_NAME,
    query=query_vector,
    limit=5,
)

files = sorted(CHUNK_DIR.rglob("*.txt"))

print(f"Query: {query}\n")
print("Top results:\n")

for r in results.points:
    idx = r.payload["chunk_id"]
    path = files[idx]

    print("\n---")
    print(f"Score: {r.score}")
    
    print(f"File: {path}\n")

    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        print(text[:800])
    except Exception as e:
        print(f"[ERROR READING FILE] {e}")

## Assistant

This query script exposes a particularly important retrieval defect: it treats `chunk_id` as a numeric index into a sorted filesystem listing.

```python
idx = r.payload["chunk_id"]
path = files[idx]
```

But the loader constructs `chunk_id` as a string, such as `sourceid_chunkindex`. That string cannot serve as a Python list index. Even if it were converted to an integer, the positional relationship would still be unsafe.

### Assessment

<badge color="danger">Reject current retrieval implementation</badge>

There are three separate problems:

1. **Identity confusion:** A canonical chunk ID is treated as a filesystem position.
2. **Filesystem dependency:** Retrieval depends on the original chunk directory still existing and retaining its original ordering.
3. **Incomplete retrieval provenance:** The result is not validated against the chunk manifest or embedding build that produced it.

### What can be retained

- Query embedding with SentenceTransformer.
- Qdrant vector search.
- Configurable result limits.
- Similarity-score presentation.

The retrieval implementation should instead use the Qdrant payload's canonical `chunk_id` to resolve the corresponding validated chunk record or approved content reference. It should never reconstruct a path from an index.

---

## R2 review: overall conclusion

We now have enough evidence to classify the major R2 components inspected.

| Component | Decision |
|---|---|
| Chat chunker | Adapt text segmentation only |
| Project extraction | Later entity discovery |
| Project normalization | Later entity enrichment |
| Embedding generator | Retain encoding engine; replace orchestration |
| Qdrant loader | Retain batching concept; replace identity and validation |
| Query script | Retain vector-search concept; replace content resolution |

The R2 codebase contains useful working algorithms, but it is not a CICS-compliant pipeline. The missing element is not simply more scripts. It is the controlled movement of canonical records and their identities through each stage.

## Next: inspect R1 artifact lifecycle

Before we design the implementation sequence, I want to establish whether R1 already contains useful staging, approval, promotion, and audit mechanics. Those could protect the new manifests and generated artifacts without inventing a second lifecycle.

```bash
sed -n '1,240p' recovery/donor_snapshots/R1/artifact_state.py
```

No files have been changed.

## User

#!/usr/bin/env python3
from __future__ import annotations


VALID_STATES = {
    "STAGED",
    "APPROVED",
    "REJECTED",
    "COMMITTED",
}

ALLOWED_TRANSITIONS = {
    "STAGED": {"APPROVED", "REJECTED"},
    "APPROVED": {"COMMITTED"},
    "REJECTED": set(),
    "COMMITTED": set(),
}


def is_valid_state(state: str) -> bool:
    return state in VALID_STATES


def can_transition(current: str, target: str) -> bool:
    if current not in ALLOWED_TRANSITIONS:
        return False
    return target in ALLOWED_TRANSITIONS[current]

## Assistant

R1's `artifact_state.py` is a small, clean state-transition policy. It is worth retaining as a starting point, but it is not a complete artifact lifecycle.

### Assessment

<badge color="success">Retain the state-machine concept</badge>

The transition model is:

```text
STAGED ──→ APPROVED ──→ COMMITTED
   │
   └────→ REJECTED
```

It correctly prevents:
- Direct staging-to-commit transitions.
- Approval after rejection.
- Reopening committed artifacts.
- Transitions to unknown states.

### What is missing for CICS

This module only answers whether a transition is permitted. It does not:

- Validate artifact identity or metadata.
- Record who authorized a transition.
- Record timestamps or reasons.
- Persist an append-only event.
- Verify artifact content hashes.
- Prevent state changes that bypass the transition function.
- Reconcile current state against its event history.

The contract already distinguishes mutable current state from append-only artifact events. This module supplies only the transition-policy foundation.

**Disposition:** Adapt the transition rules; do not promote this module as a complete lifecycle implementation.

## Next: inspect artifact metadata

```bash
sed -n '1,200p' recovery/donor_snapshots/R1/artifact_meta.py
```

We should establish whether its metadata model can be mapped to `artifact_metadata_v1` before inspecting the remaining lifecycle operations.

## User

#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path


def meta_path_for(artifact_path: Path) -> Path:
    return artifact_path.with_suffix(artifact_path.suffix + ".meta.json")


def load_metadata(meta_path: Path) -> dict:
    return json.loads(meta_path.read_text(encoding="utf-8"))


def save_metadata(meta_path: Path, data: dict) -> None:
    meta_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

## Assistant

`artifact_meta.py` provides basic sidecar-file handling, not a metadata contract.

### Assessment

<badge color="success">Retain the sidecar concept</badge>

Useful:
- Metadata stored separately from artifact content.
- Predictable sidecar naming.
- Independent metadata loading and saving.

Missing:
- Schema validation against `artifact_metadata_v1`.
- Required-field and type enforcement.
- Canonical serialization.
- Atomic writes.
- Artifact hash verification.
- Versioning and compatibility handling.
- Protection against metadata/artifact mismatches.

One important distinction: the contract's sidecar metadata is a validated, versioned record. This donor merely reads and writes arbitrary JSON.

**Disposition:** Retain the sidecar mechanism; replace its serialization and validation layer.

## Next: inspect artifact path policy

```bash
sed -n '1,200p' recovery/donor_snapshots/R1/artifact_paths.py
```

This will establish whether R1 separates staging, committed storage, and runtime locations in a way CICS can reuse.

## User

#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path


STAGING_ROOT = Path("~/cics/staging").expanduser().resolve()
COMMITTED_ROOT = Path("~/cics/committed").expanduser().resolve()


def resolve_path(raw_path: str) -> Path:
    return Path(raw_path.strip()).expanduser().resolve()


def ensure_within_root(path: Path, root: Path) -> Path:
    path.relative_to(root)
    return path


def resolve_staging_artifact(raw_path: str) -> Path:
    path = resolve_path(raw_path)
    ensure_within_root(path, STAGING_ROOT)
    return path

## Assistant

`artifact_paths.py` contains a useful filesystem containment guard, but its path policy is not portable enough to promote directly.

### Assessment

<badge color="success">Retain path-containment validation</badge>

**Useful:**
- Resolves user-supplied paths before checking containment.
- Uses `Path.relative_to()` to reject paths outside the authorized root.
- Separates staging and committed storage roots conceptually.

**Limitations:**
- Staging and committed roots are hardcoded to `~/cics`.
- Only staging has a dedicated resolver.
- No policy-driven root configuration.
- No explicit handling of missing roots or operational permissions.
- Resolving symlinks is useful for containment, but the policy must also account for filesystem changes between validation and use.

For CICS, physical paths belong in runtime locator configuration, not canonical artifact identity or portable manifests. The containment mechanism can be adapted to enforce those runtime policies.

**Disposition:** Keep the containment concept; replace hardcoded roots with validated runtime configuration.

## Next: inspect R1's policy loader

```bash
sed -n '1,220p' recovery/donor_snapshots/R1/policy_loader.py
```

This will tell us whether the donor already has a reusable mechanism for loading and validating authorized storage roots.

## User

#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path


POLICY_PATH = Path("~/cics/policies/roots.json").expanduser()


def load_roots() -> dict:
    if not POLICY_PATH.exists():
        raise RuntimeError(f"Policy file not found: {POLICY_PATH}")

    with POLICY_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    required = [
        "staging_root",
        "committed_root",
        "artifacts_root",
        "imports_root",
    ]

    for key in required:
        if key not in data:
            raise RuntimeError(f"Missing required policy key: {key}")

    return data

## Assistant

`policy_loader.py` confirms that R1 anticipated configurable storage roots, but its implementation only checks that four keys exist.

### Assessment

<badge color="success">Retain the policy-driven roots concept</badge>

Useful:
- Storage locations are represented as policy data rather than embedded throughout every operation.
- Missing policy files and required keys fail explicitly.
- Staging, committed, artifact, and import roots are distinguished.

Missing:
- Schema and type validation.
- Path normalization and containment validation.
- Symlink and overlap checks between roots.
- Policy versioning.
- Explicit read/write permissions per root.
- Binding policy changes to artifact events or build identity.

**Disposition:** Adapt the policy-driven configuration concept. Do not promote this loader as-is.

One architectural distinction matters: physical storage roots are operational configuration. They should not affect canonical source, document, chunk, or embedding identities.

## Next: inspect the actual roots policy

```bash
cat recovery/donor_snapshots/R1/policies/roots.json
```

That will establish the donor's intended root structure before we inspect how its staging operations use it.

## User

{
  "staging_root": "/home/deck/cics/staging",
  "committed_root": "/home/deck/cics/committed",
  "artifacts_root": "/home/deck/cics/artifacts",
  "imports_root": "/home/deck/cics/imports/raw"
}

## Assistant

The roots policy defines four distinct operational locations:

| Root | Intended purpose |
|---|---|
| `staging_root` | Awaiting review or authorization |
| `committed_root` | Approved, committed artifacts |
| `artifacts_root` | Artifact storage |
| `imports_root` | Raw imported source material |

These are appropriate storage boundaries, but the values are machine-specific. They must remain runtime configuration, never canonical manifest fields or identity inputs.

**One integration concern:** `artifact_paths.py` hardcodes staging and committed roots independently of `policy_loader.py`. We have not established that the two modules actually use the same policy source. That needs verification before adapting either.

**Disposition:** Retain the four-root policy concept; require schema validation, policy versioning, and consistent consumption across lifecycle operations.

## Next: inspect the staging operation

```bash
sed -n '1,240p' recovery/donor_snapshots/R1/stage_artifact.py
```

This will show how the donor applies its storage policy when an artifact enters the lifecycle.

## User

#!/usr/bin/env python3
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_input import parse_file_spec  # noqa: E402
from artifact_meta import meta_path_for, save_metadata  # noqa: E402
from artifact_paths import STAGING_ROOT, resolve_staging_artifact  # noqa: E402


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def build_metadata(output_path: Path, content: str) -> dict:
    return {
        "file_path": str(output_path),
        "staging_root": str(STAGING_ROOT),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "size_bytes": len(content.encode("utf-8")),
        "status": "STAGED",
    }


def main() -> None:
    raw = sys.stdin.read()
    if not raw.strip():
        fail("No input received on stdin.")

    try:
        raw_path, content = parse_file_spec(raw)
    except ValueError as exc:
        fail(str(exc))

    try:
        output_path = resolve_staging_artifact(raw_path)
    except ValueError:
        fail(f"Refusing to write outside staging root: {STAGING_ROOT}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")

    meta = build_metadata(output_path, content)
    meta_path = meta_path_for(output_path)
    save_metadata(meta_path, meta)

    print(f"[OK] Wrote staged file: {output_path}")
    print(f"[OK] Wrote metadata: {meta_path}")


if __name__ == "__main__":
    main()

## Assistant

`stage_artifact.py` implements the basic staging operation, but it is not safe to promote unchanged into CICS.

### What is reusable

- A dedicated staging entry point.
- Explicit rejection of paths outside the staging root.
- Creation of parent directories when needed.
- Metadata creation at the time of staging.
- Clear failure messages and nonzero exit behavior.

### Problems to address

1. **The policy loader is bypassed.** The script imports `STAGING_ROOT` from `artifact_paths.py`, which hardcodes `~/cics/staging`. It never loads or validates `policies/roots.json`. The matching paths in the supplied policy file are coincidental, not a working policy integration.

2. **Existing artifacts can be overwritten.** `write_text()` silently replaces an existing staged artifact. There is no collision check or immutable artifact identity.

3. **Content and metadata are not written transactionally.** The content is written first and metadata second. A failure between those operations leaves an incomplete staged artifact.

4. **Metadata lacks integrity evidence.** It records a path, timestamp, size, and status, but no content hash, artifact ID, metadata schema version, or corresponding artifact event.

5. **Path containment needs stronger enforcement.** Resolving the path before checking containment is useful, but a separate check followed by a write leaves a possible symlink or filesystem race.

6. **Staging is not yet an authorization boundary.** Writing an artifact with `status: STAGED` is not itself a recorded, auditable lifecycle event.

**Disposition:** Retain the staging workflow concept. Replace its storage-policy integration, write semantics, metadata contract, and event handling.

## Next: inspect the input parser

```bash
sed -n '1,200p' recovery/donor_snapshots/R1/artifact_input.py
```

That will establish the donor's input format and whether it has any parsing behavior worth retaining.
