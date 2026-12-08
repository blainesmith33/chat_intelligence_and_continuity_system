# Explain Data Export (62)

- Conversation ID: `6b0c6637-caac-83e8-b19d-d887f39c11a6`
- Exported: 2026-12-08T22:04:15.888Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The manifest contract is sufficiently defined to establish the architecture, but there are still two design gaps to resolve before implementation.

### Decisions already established

1. **Canonical bytes:** UTF-8 JSONL, fixed field order, compact JSON, exactly one trailing newline; BLAKE3 over those exact bytes.
2. **Record order:** canonical ID order, with explicit domain ordering for messages and chunks; embedding rows ordered by `row_index`.
3. **Metadata:** a companion sidecar for every manifest, with the ten required fields listed in section 9.
4. **Dependencies:** explicit upstream manifest ID/hash references, with conditional graph manifests.
5. **Validation:** complete schema validation plus cross-manifest referential, sequence, and integrity checks.
6. **Architecture:** `src/cics/corpus/manifest.py` and `src/cics/corpus/validation.py`, consistent with the canonical source-tree design.

### Two unresolved design points

- **Manifest identity:** the sidecar requires upstream manifest IDs and hashes, but the supplied minimum field list does not define how a manifest itself receives its ID. We need a deterministic, portable rule that avoids circular hashing.
- **Sidecar schema:** there is no dedicated manifest-metadata schema in the current 12-schema family. We should decide its schema ID, versioning, and exact fields before building it.

There is also a documentation maintenance issue: `CICS_IMPLEMENTATION_STATUS.md` still reports 117 tests and a clean worktree at an old commit. That must be reconciled with the current 129-test baseline and uncommitted changes.

### Next inspection

Before deciding those points, let's capture the complete validation gate and existing manifest metadata schema references:

```bash
printf '%s\n' '--- VALIDATION REQUIREMENTS ---'
sed -n '925,970p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- EXISTING MANIFEST METADATA SCHEMAS/RECORDS ---'
rg -n -i -C 3 'manifest_schema_id|manifest_version|input_manifest_refs|manifest_id|manifest_hash|created_at_utc|producer_id' schemas src tests docs/reconstruction
```

After that, we can write down the missing contract decisions and acceptance tests before creating either module. No chunking, embeddings, or Qdrant work is involved.

## User

\--- VALIDATION REQUIREMENTS --- \
Validation gates include: \
&#x20;\
\### Structural validation \
&#x20;\
\- required fields; \
\- field types; \
\- enum/pattern/const constraints; \
\- additional-property policy; \
\- ID namespace prefix; \
\- timestamp format. \
&#x20;\
\### Referential validation \
&#x20;\
\- Every \`document.source_id\` references an existing source. \
\- Every \`message.document_id\` references an existing document. \
\- Every conversation-graph record references an existing document; at most one graph envelope exists per document. \
\- Every graph-node record references the graph envelope and document to which it belongs. \
\- Every non-null graph current-node reference resolves to a node in the same document. \
\- Every non-null graph-node message reference resolves to a message in the same document; a message is associated with at most one graph node within a docum\
ent. \
\- For the declared ChatGPT mapping-tree projection, every non-null parent and child reference resolves within the same document, parent/child references are\
&#x20;reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles. \
\- Those single-root/acyclic constraints apply only to the mapping-tree projection. They are not universal constraints on graph-edge records. \
\- Every graph-edge record references an existing document and graph envelope. \
\- Every resolved graph-edge endpoint references a graph node in the same document. \
\- A resolved endpoint has a non-null \`node_id\` and no candidate list; an unresolved endpoint has a null \`node_id\` and no candidates; an ambiguous endpoint h\
as a null \`node_id\` and retains its candidate node IDs. \
\- Unresolved and ambiguous graph-edge endpoints remain valid preserved evidence and must not be rejected or discarded solely because they do not resolve. \
\- Every chunk source span references an existing message/source unit. \
\- Every embedding record references an existing chunk. \
\- Every vector payload references an existing chunk and embedding build. \
\- Every artifact event references an existing artifact. \
\- Entity relationships reference known entities or explicitly permitted external references. \
&#x20;\
\### Sequence validation \
&#x20;\
\- \`source_order\` deterministic/unique within document where required; \
\- \`chunk_ordinal\` contiguous according to selected chunk policy; \
\- embedding \`row_index\` unique and contiguous; \
\- manifest record order matches canonical ordering rule. \
&#x20;\
\### Integrity validation \
&#x20;\
\- content hashes match content; \
\- manifest metadata hash matches exact manifest bytes; \
\- matrix dimensions/counts match embedding manifest; \
\- build references match upstream manifest IDs/hashes. \
&#x20;\
\## 26. Generated state versus canonical records \
\--- EXISTING MANIFEST METADATA SCHEMAS/RECORDS --- \
schemas/artifact_metadata_v1.json \
8-    "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
9-    "status": {"enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED"]}, \
10-    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
11:    "**created_at_utc**": {"type": "string", "format": "date-time"}, \
12-    "created_by": {"type": "string", "minLength": 1}, \
13-    "current_revision": {"type": "integer", "minimum": 1}, \
14-    "filename": {"type": "string", "minLength": 1}, \
\-- \
18-    "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
19-    "notes": {"type": "string"} \
20-  }, \
21:  "required": ["schema_id", "schema_version", "artifact_id", "status", "content_hash", "**created_at_utc**", "created_by", "current_revision"], \
22-  "additionalProperties": false \
23-} \
&#x20;\
tests/unit/test_schema_registry.py \
48-        "artifact_id": "art\_" + "a" \* 32, \
49-        "status": "STAGED", \
50-        "content_hash": "a" \* 64, \
51:        "**created_at_utc**": "not-a-date", \
52-        "created_by": "registry-test", \
53-        "current_revision": 1, \
54-    } \
55- \
56:    with pytest.raises(SchemaValidationError, match="**created_at_utc**"): \
57-        validate_record(validator, record, "artifact") \
&#x20;\
schemas/vector_payload_v1.json \
7-    "schema_version": {"const": 1}, \
8-    "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
9-    "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
10:    "chunk\_**manifest_id**": {"type": "string", "minLength": 1}, \
11-    "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
12-    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
13-    "text": {"type": "string"}, \
\-- \
20-    "chunk_ordinal": {"type": "integer", "minimum": 0}, \
21-    "metadata": {"type": "object", "additionalProperties": true} \
22-  }, \
23:  "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk\_**manifest_id**", "embedding_build_id", "content_hash"], \
24-  "additionalProperties": false, \
25-  "anyOf": [{"required": ["text"]}, {"required": ["content_ref"]}] \
26-} \
&#x20;\
src/cics/provenance/identity.py \
163- \
164-def embedding_build_id( \
165-    \*, \
166:    chunk\_**manifest_hash**: str, \
167-    model_id: str, \
168-    model_revision: str | None, \
169-    vector_dimension: int, \
\-- \
179-    ): \
180-        raise ValueError("vector_dimension must be a positive integer") \
181- \
182:    \_validate_raw_hash(chunk\_**manifest_hash**, field="chunk\_**manifest_hash**") \
183-    \_validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash") \
184- \
185-    projection = { \
186:        "chunk\_**manifest_hash**": chunk\_**manifest_hash**, \
187-        "model_id": model_id, \
188-        "model_revision": model_revision, \
189-        "vector_dimension": vector_dimension, \
&#x20;\
tests/unit/test_identity.py \
179- \
180-def test_embedding_build_identity_binds_dtype() -> None: \
181-    arguments = { \
182:        "chunk\_**manifest_hash**": blake3_hex(b"chunk manifest"), \
183-        "model_id": "test-model", \
184-        "model_revision": "revision-1", \
185-        "vector_dimension": 1024, \
\-- \
201- \
202-@pytest.mark.parametrize( \
203-    "field", \
204:    ["chunk\_**manifest_hash**", "embedding_policy_hash"], \
205-) \
206-@pytest.mark.parametrize( \
207-    "invalid_hash", \
\-- \
220-    invalid_hash: object, \
221-) -> None: \
222-    arguments = { \
223:        "chunk\_**manifest_hash**": blake3_hex(b"chunk manifest"), \
224-        "model_id": "test-model", \
225-        "model_revision": "revision-1", \
226-        "vector_dimension": 1024, \
&#x20;\
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
85-- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding; \
86-- exactly one trailing newline at end of file. \
87- \
88:\`**manifest_hash**\` is BLAKE3 over the exact canonical manifest bytes. \
89- \
90-A manifest hash proves the canonical record sequence and values. It does \*\*not\*\* prove that mutable external runtime state still exists at any observed p\
ath. \
91- \
\-- \
378-Each manifest includes a companion metadata record or sidecar containing at least: \
379- \
380-\`\`\`text \
381:**manifest_schema_id** \
382:**manifest_version** \
383-record_schema_id \
384-record_count \
385:**manifest_hash** \
386:**created_at_utc** \
387:**producer_id** \
388-producer_version \
389:**input_manifest_refs** \
390-policy_hash \
391-\`\`\` \
392- \
393:For the source manifest, \`**input_manifest_refs**\` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstrea\
m manifest IDs/hashes. \
394- \
395-The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The \
graph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the messa\
ge manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge reco\
rd. \
396- \
\-- \
469-The metadata record requires: \
470- \
471-\`\`\`text \
472:**manifest_id** \
473:**manifest_hash** \
474-record_count \
475-record_schema_id \
476:source\_**manifest_hash** \
477:document\_**manifest_hash** \
478:message\_**manifest_hash** \
479-chunker_id \
480-chunker_version \
481-chunk_policy_hash \
482:**created_at_utc** \
483-\`\`\` \
484- \
485:\`**manifest_id**\` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity\
&#x20;contract. \
486- \
487-A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory. \
488- \
\-- \
535-\`\`\`text \
536-embedding_build_id \
537-record_count \
538:chunk\_**manifest_id** \
539:chunk\_**manifest_hash** \
540:embedding\_**manifest_hash** \
541-model_id \
542-model_revision \
543-vector_dimension \
\-- \
546-implementation_id \
547-implementation_version \
548-completed \
549:**created_at_utc** \
550-\`\`\` \
551- \
552-\`completed\` is only true after: \
\-- \
573-schema_version \
574-chunk_id \
575-document_id \
576:chunk\_**manifest_id** \
577-embedding_build_id \
578-content_hash \
579-\`\`\` \
\-- \
616-\`\`\`text \
617-vector_build_id \
618-vector_payload_schema_id \
619:chunk\_**manifest_id** \
620:chunk\_**manifest_hash** \
621-embedding_build_id \
622:embedding\_**manifest_hash** \
623-collection_logical_name \
624-vector_dimension \
625-distance_metric \
626-record_count \
627:**created_at_utc** \
628-status \
629-\`\`\` \
630- \
\-- \
642-artifact_id \
643-status \
644-content_hash \
645:**created_at_utc** \
646-created_by \
647-current_revision \
648-\`\`\` \
\-- \
812-entity_schema_id \
813-registry_policy_id \
814-registry_policy_hash \
815:**created_at_utc** \
816-\`\`\` \
817- \
818-Records are ordered by immutable \`entity_id\`. \
\-- \
840- \
841-\`\`\`text \
842-source_id -> /mounted/archive/file.json \
843:chunk\_**manifest_id** -> /runtime/builds/.../chunks_manifest.jsonl \
844-embedding_build_id -> /runtime/builds/.../embeddings.npy \
845-artifact_id -> configured staging/committed path \
846-\`\`\`\
&#x20;\
&#x20;

## Assistant

This fills in the validation requirements. We can now define the manifest subsystem's responsibilities without promoting any downstream processing code.

## 1. Validation boundary

The contract establishes four distinct validation layers:

| Layer | Responsibility |
|---|---|
| Structural | Full JSON Schema validation, formats, IDs, timestamps and additional properties |
| Referential | Resolve IDs across manifests and enforce document-scoped relationships |
| Sequence | Enforce source order, chunk ordinal, embedding row continuity and canonical manifest ordering |
| Integrity | Recompute content and manifest hashes; verify build and upstream references |

One important distinction: graph validation remains profile-aware. The ChatGPT mapping-tree projection has single-root and acyclic constraints; the general graph-edge model does not.

## 2. Manifest identity needs one explicit rule

The existing contract already requires `manifest_id` for chunk manifests and uses it in vector payloads. Section 9's general metadata requirements omit it, however. That is an inconsistency we should fix.

My proposed general rule is:

- Add `manifest_id` to every manifest sidecar.
- Introduce the `mft_` namespace.
- Derive it deterministically from a canonical identity projection containing:
  - manifest schema ID and version;
  - record schema ID;
  - exact `manifest_hash`;
  - ordered upstream manifest ID/hash references;
  - processing `policy_hash`, where applicable.
- Exclude `created_at_utc` and other observational metadata from identity.
- Keep `manifest_hash` as the hash of the exact JSONL bytes, not the sidecar.

This avoids circular hashing: the manifest ID depends on the already-computed manifest hash, while the JSONL records do not contain their own manifest ID.

It also distinguishes two useful properties:
- `manifest_hash` identifies exact serialized content.
- `manifest_id` identifies that content within its declared schema, dependency and policy context.

The new `mft_` namespace must be added to the identity contract and schema conventions before implementation. This is a proposed design decision, not an existing repository rule.

## 3. Sidecar schema

I recommend adding:

`schemas/manifest_metadata_v1.json`

It should validate the common sidecar fields, including `manifest_id`, `manifest_schema_id`, `manifest_version`, `record_schema_id`, `record_count`, `manifest_hash`, `created_at_utc`, `producer_id`, `producer_version`, `input_manifest_refs`, and `policy_hash`.

The input references need a defined structure rather than arbitrary strings. Each should identify the upstream manifest and its exact hash.

## 4. Implementation boundary

The eventual modules should have narrowly separated responsibilities:

- `src/cics/corpus/manifest.py`: canonical record serialization, ordering, hashing, manifest identity and sidecar construction.
- `src/cics/corpus/validation.py`: structural, referential, sequence and integrity validation across supplied manifests.

No filesystem discovery should silently establish manifest ordering or identity. Filesystem paths are runtime locators, not manifest authority.

## 5. One more contract inspection before implementation

Let's inspect the existing identity rules, schema registry tests and graph validator interfaces to ensure the proposed `mft_` extension fits the current architecture:

```bash
printf '%s\n' '--- IDENTITY CONTRACT: ID NAMESPACES ---'
sed -n '35,115p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
printf '%s\n' '--- IDENTITY IMPLEMENTATION ---'
sed -n '1,225p' src/cics/provenance/identity.py
printf '%s\n' '--- SCHEMA REGISTRY TESTS ---'
sed -n '1,180p' tests/unit/test_schema_registry.py
printf '%s\n' '--- GRAPH VALIDATOR PUBLIC INTERFACES ---'
rg -n '^def |^class ' src/cics/graph/validation.py
```

After that inspection, we can settle the manifest identity and sidecar schema in the design documents, then add focused tests and implementation. The existing parser and its 129-test baseline remain untouched by this design work.

## User

\--- IDENTITY CONTRACT: ID NAMESPACES --- \
\- \*\*manifest hash\*\* — hash of canonical serialized manifest bytes; \
\- \*\*policy/config hash\*\* — hash of canonical processing policy, excluding machine-local deployment values and secrets; \
\- \*\*snapshot/build ID\*\* — identifier derived from the authoritative input manifest plus processing-policy identity where deterministic derivation is appropr\
iate. \
&#x20;\
A filesystem path may be stored in provenance as an observed location but must never be the sole input to a durable identity. \
&#x20;\
\## 3. Identifier representation \
&#x20;\
Canonical IDs should be serialized as opaque strings with a type prefix so values from different namespaces cannot be confused. \
&#x20;\
Recommended representation: \
&#x20;\
\`\`\`text \
src\_\<value> \
doc\_\<value> \
msg\_\<value> \
node\_\<value> \
edge\_\<value> \
chk\_\<value> \
emb\_\<value> \
art\_\<value> \
ent\_\<value> \
\`\`\` \
&#x20;\
The prefix is part of the public identifier string. The value behind the prefix may be deterministic or assigned depending on the object type below. \
&#x20;\
The exact encoded length is an implementation detail, but canonical IDs must not be shortened so aggressively that collision handling becomes a practical co\
ncern. The recovered R2 ten-hex source token is therefore not sufficient as the canonical identifier. \
&#x20;\
\## 4. Source identity \
&#x20;\
A \*\*registered source\*\* is the immutable input object supplied to CICS, such as a raw exported conversation file or another registered evidence file. \
&#x20;\
\### Canonical rule \
&#x20;\
\`source_id\` is content-addressed from the exact registered source bytes plus an explicit source-format namespace. \
&#x20;\
Conceptually: \
&#x20;\
\`\`\`text \
source_id = BLAKE3(source_format + NUL + exact_source_bytes) \
\`\`\` \
&#x20;\
Properties: \
&#x20;\
\- moving or renaming the source does not change \`source_id\`; \
\- two byte-identical copies of the same source format resolve to the same source identity; \
\- modifying any source byte produces a different identity; \
\- source format is included so equal byte strings under materially different input contracts do not silently collapse. \
&#x20;\
Observed filename, absolute path, machine, mount point, import time, and storage URI are provenance fields, not identity inputs. \
&#x20;\
\## 5. Document / conversation identity \
&#x20;\
A \*\*document\*\* is the logical unit parsed from a registered source. For ChatGPT exports this normally means a conversation. \
&#x20;\
\### Preferred rule \
&#x20;\
When the source format contains a stable native object ID, canonical \`document_id\` is derived from: \
&#x20;\
\`\`\`text \
source_format namespace + native object type + native object ID \
\`\`\` \
&#x20;\
The registered \`source_id\` remains a provenance link but is not required to be part of the document identity when the native ID is authoritative and stable.\
&#x20;This allows the same logical exported conversation to remain the same document across repeated archive exports. \
&#x20;\
\### Fallback rule \
&#x20;\
When no stable native ID exists, derive \`document_id\` from a canonical document fingerprint based on normalized logical content and stable source-local stru\
cture, not path or filename. \
&#x20;\
Fallback identity must be versioned because changes to canonicalization rules can change the resulting identifier. \
&#x20;\
\### Required provenance fields \
&#x20;\
A document record must retain at least: \
&#x20;\
\- \`document_id\`; \
\- \`source_id\`; \
\- source format/type; \
\- native source ID when available; \
\- observed title/name when available; \
\- parser/canonicalization version; \
\--- IDENTITY IMPLEMENTATION --- \
from \_\_future\_\_ import annotations \
&#x20;\
import re \
import uuid \
from collections.abc import Mapping, Sequence \
from typing import Any \
&#x20;\
from .hashing import HASH_HEX_LENGTH, blake3_hex, canonical_json_bytes \
&#x20;\
&#x20;\
\_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb"} \
\_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb)\_[a-f0-9]{64}$") \
\_ARTIFACT_ID_RE = re.compile(r"^art\_[a-f0-9]{32}$") \
\_ENTITY_ID_RE = re.compile(r"^ent\_[a-z0-9][a-z0-9.\_-]\*$") \
&#x20;\
\_RAW_HASH_RE = re.compile(rf"^[a-f0-9]{{{HASH_HEX_LENGTH}}}$") \
&#x20;\
&#x20;\
def \_validate_raw_hash(value: str, \*, field: str) -> None: \
&#x20;   if not isinstance(value, str) or not \_RAW_HASH_RE.fullmatch(value): \
&#x20;       raise ValueError( \
&#x20;           f"{field} must be a {HASH_HEX_LENGTH}-character lowercase hex hash" \
&#x20;       ) \
&#x20;\
&#x20;\
&#x20;\
def \_hash_id(prefix: str, payload: bytes) -> str: \
&#x20;   if prefix not in \_HASH_ID_PREFIXES: \
&#x20;       raise ValueError(f"Unsupported hash ID prefix: {prefix}") \
&#x20;   return f"{prefix}\_{blake3_hex(payload)}" \
&#x20;\
&#x20;\
def source_id(source_format: str, exact_source_bytes: bytes) -> str: \
&#x20;   if not source_format.strip(): \
&#x20;       raise ValueError("source_format must be non-empty") \
&#x20;   return \_hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes) \
&#x20;\
&#x20;\
def document_id_from_native( \
&#x20;   source_format: str, \
&#x20;   native_object_type: str, \
&#x20;   native_document_id: str, \
) -> str: \
&#x20;   parts = (source_format, native_object_type, native_document_id) \
&#x20;   if any(not part.strip() for part in parts): \
&#x20;       raise ValueError("Native document identity fields must be non-empty") \
&#x20;   payload = b"\0".join(part.encode("utf-8") for part in parts) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
&#x20;\
def document_id_from_fingerprint( \
&#x20;   source_format: str, \
&#x20;   canonicalization_version: str, \
&#x20;   canonical_document: Mapping[str, Any] | Sequence[Any], \
) -> str: \
&#x20;   if not source_format.strip() or not canonicalization_version.strip(): \
&#x20;       raise ValueError("source_format and canonicalization_version must be non-empty") \
&#x20;   payload = ( \
&#x20;       source_format.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonicalization_version.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonical_json_bytes(canonical_document) \
&#x20;   ) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
def node_id(document_id: str, native_node_id: str) -> str: \
&#x20;   """Return a deterministic identity for a graph node within a document.""" \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;\
&#x20;   if not isinstance(native_node_id, str) or not native_node_id.strip(): \
&#x20;       raise ValueError("native_node_id must be a non-empty string") \
&#x20;\
&#x20;   payload = ( \
&#x20;       document_id.encode("ascii") \
&#x20;       + b"\0" \
&#x20;       + native_node_id.encode("utf-8") \
&#x20;   ) \
&#x20;   return \_hash_id("node", payload) \
&#x20;\
&#x20;\
&#x20;\
def edge_id( \
&#x20;   document_id: str, \
&#x20;   \*, \
&#x20;   relationship_type: str, \
&#x20;   source_native_node_id: str, \
&#x20;   target_native_node_id: str, \
&#x20;   source_locator: Mapping[str, Any], \
&#x20;   edge_ordinal: int, \
&#x20;   native_edge_id: str | None = None, \
) -> str: \
&#x20;   """Return a deterministic, document-scoped identity for a graph edge.""" \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   required = { \
&#x20;       "relationship_type": relationship_type, \
&#x20;       "source_native_node_id": source_native_node_id, \
&#x20;       "target_native_node_id": target_native_node_id, \
&#x20;   } \
&#x20;   for name, value in required.items(): \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{name} must be a non-empty string") \
&#x20;   if not isinstance(source_locator, Mapping) or not source_locator: \
&#x20;       raise ValueError("source_locator must be a non-empty mapping") \
&#x20;   if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0: \
&#x20;       raise ValueError("edge_ordinal must be a non-negative integer") \
&#x20;\
&#x20;   if native_edge_id is not None: \
&#x20;       if not isinstance(native_edge_id, str) or not native_edge_id.strip(): \
&#x20;           raise ValueError("native_edge_id must be a non-empty string when provided") \
&#x20;       projection = {"native_edge_id": native_edge_id} \
&#x20;   else: \
&#x20;       projection = { \
&#x20;           "relationship_type": relationship_type, \
&#x20;           "source_native_node_id": source_native_node_id, \
&#x20;           "target_native_node_id": target_native_node_id, \
&#x20;           "source_locator": dict(source_locator), \
&#x20;       } \
&#x20;\
&#x20;   payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection) \
&#x20;   return \_hash_id("edge", payload) \
&#x20;\
&#x20;\
def message_id(document_id: str, native_or_deterministic_locator: str) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not native_or_deterministic_locator.strip(): \
&#x20;       raise ValueError("message locator must be non-empty") \
&#x20;   payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
&#x20;   return \_hash_id("msg", payload) \
&#x20;\
&#x20;\
def chunk_id( \
&#x20;   \*, \
&#x20;   document_id: str, \
&#x20;   source_spans: Sequence[Mapping[str, Any]], \
&#x20;   content_hash: str, \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   chunk_policy_hash: str, \
) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not source_spans: \
&#x20;       raise ValueError("source_spans must be non-empty") \
&#x20;   for value, name in ( \
&#x20;       (content_hash, "content_hash"), \
&#x20;       (chunker_id, "chunker_id"), \
&#x20;       (chunker_version, "chunker_version"), \
&#x20;       (chunk_policy_hash, "chunk_policy_hash"), \
&#x20;   ): \
&#x20;       if not value.strip(): \
&#x20;           raise ValueError(f"{name} must be non-empty") \
&#x20;\
&#x20;   projection = { \
&#x20;       "document_id": document_id, \
&#x20;       "source_spans": list(source_spans), \
&#x20;       "content_hash": content_hash, \
&#x20;       "chunker_id": chunker_id, \
&#x20;       "chunker_version": chunker_version, \
&#x20;       "chunk_policy_hash": chunk_policy_hash, \
&#x20;   } \
&#x20;   return \_hash_id("chk", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def embedding_build_id( \
&#x20;   \*, \
&#x20;   chunk_manifest_hash: str, \
&#x20;   model_id: str, \
&#x20;   model_revision: str | None, \
&#x20;   vector_dimension: int, \
&#x20;   vector_dtype: str, \
&#x20;   embedding_policy_hash: str, \
&#x20;   implementation_id: str, \
&#x20;   implementation_version: str, \
) -> str: \
&#x20;   if ( \
&#x20;       isinstance(vector_dimension, bool) \
&#x20;       or not isinstance(vector_dimension, int) \
&#x20;       or vector_dimension <= 0 \
&#x20;   ): \
&#x20;       raise ValueError("vector_dimension must be a positive integer") \
&#x20;\
&#x20;   \_validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash") \
&#x20;   \_validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash") \
&#x20;\
&#x20;   projection = { \
&#x20;       "chunk_manifest_hash": chunk_manifest_hash, \
&#x20;       "model_id": model_id, \
&#x20;       "model_revision": model_revision, \
&#x20;       "vector_dimension": vector_dimension, \
&#x20;       "vector_dtype": vector_dtype, \
&#x20;       "embedding_policy_hash": embedding_policy_hash, \
&#x20;       "implementation_id": implementation_id, \
&#x20;       "implementation_version": implementation_version, \
&#x20;   } \
&#x20;\
&#x20;   for key, value in projection.items(): \
&#x20;       if key == "model_revision" or key == "vector_dimension": \
&#x20;           continue \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{key} must be non-empty") \
&#x20;\
&#x20;   return \_hash_id("emb", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def new_artifact_id() -> str: \
&#x20;   return f"art\_{uuid.uuid4().hex}" \
&#x20;\
&#x20;\
def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;   match = \_HASH_ID_RE.fullmatch(value) \
&#x20;   if not match: \
&#x20;       raise ValueError(f"Invalid canonical hash ID: {value!r}") \
&#x20;   if expected_prefix is not None and match.group(1) != expected_prefix: \
&#x20;       raise ValueError(f"Expected {expected_prefix}\_ ID, got {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_artifact_id(value: str) -> str: \
&#x20;   if not \_ARTIFACT_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid artifact ID: {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_entity_id(value: str) -> str: \
&#x20;   if not \_ENTITY_ID_RE.fullmatch(value): \
\--- SCHEMA REGISTRY TESTS --- \
import json \
import shutil \
from pathlib import Path \
&#x20;\
import pytest \
&#x20;\
from cics.schemas import ( \
&#x20;   SCHEMA_FILES, \
&#x20;   SchemaValidationError, \
&#x20;   load_validators, \
&#x20;   validate_record, \
) \
&#x20;\
&#x20;\
SCHEMA_ROOT = Path(\_\_file\_\_).resolve().parents[2] / "schemas" \
&#x20;\
&#x20;\
def test_load_validators_loads_all_registered_schemas() -> None: \
&#x20;   validators = load_validators() \
&#x20;\
&#x20;   assert set(validators) == set(SCHEMA_FILES) \
&#x20;   assert len(validators) == 12 \
&#x20;\
&#x20;\
def test_load_validators_supports_custom_schema_root(tmp_path: Path) -> None: \
&#x20;   shutil.copy2( \
&#x20;       SCHEMA_ROOT / SCHEMA_FILES["source"], \
&#x20;       tmp_path / SCHEMA_FILES["source"], \
&#x20;   ) \
&#x20;\
&#x20;   validators = load_validators(tmp_path, names=("source",)) \
&#x20;\
&#x20;   assert set(validators) == {"source"} \
&#x20;\
&#x20;\
def test_load_validators_rejects_unknown_schema_names() -> None: \
&#x20;   with pytest.raises(KeyError, match="Unknown CICS schema names"): \
&#x20;       load_validators(names=("not_registered",)) \
&#x20;\
&#x20;\
def test_validate_record_enforces_datetime_format() -> None: \
&#x20;   validator = load_validators(names=("artifact_metadata",))[ \
&#x20;       "artifact_metadata" \
&#x20;   ] \
&#x20;   record = { \
&#x20;       "schema_id": "cics.artifact_metadata.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "artifact_id": "art\_" + "a" \* 32, \
&#x20;       "status": "STAGED", \
&#x20;       "content_hash": "a" \* 64, \
&#x20;       "created_at_utc": "not-a-date", \
&#x20;       "created_by": "registry-test", \
&#x20;       "current_revision": 1, \
&#x20;   } \
&#x20;\
&#x20;   with pytest.raises(SchemaValidationError, match="created_at_utc"): \
&#x20;       validate_record(validator, record, "artifact") \
\--- GRAPH VALIDATOR PUBLIC INTERFACES --- \
14:**class&#x20;**&#x47;raphValidationError(ValueError): \
23:**def&#x20;**&#x76;alidate_conversation_graph( \
147:**def&#x20;**&#x76;alidate_graph_edges( \
306:**def&#x20;**&#x76;alidate_mapping_tree_projection(\
&#x20;\
&#x20;

## Assistant

The supplied excerpts establish the broader manifest contract and confirm that the current implementation is still a foundation, not a manifest pipeline.

Three conclusions are clear:

1. **Manifest serialization needs its own canonical serializer.** `canonical_json_bytes()` sorts object keys and adds a newline; manifest records instead require schema-defined field order and exact JSONL byte rules. Reusing it directly would violate the contract.
2. **Manifest validation is a separate layer from schema and graph validation.** The contract requires structural, referential, sequence, and integrity checks across records and manifest metadata. The current schema registry and graph validators cover only parts of that scope.
3. **The architecture already identifies `src/cics/corpus/manifest.py` and `validation.py` as the intended location.** That is a design target, not evidence those modules should be created before the contracts are settled. Chunking and embedding remain out of scope.

One item is still unresolved: the exact edge-ordinal clauses from the two contracts were not included in the excerpts. Before changing documentation or identity behavior, let's retrieve those exact passages.

Run this from the repository root:

```bash
printf '%s\n' '--- EDGE IDENTITY CONTRACT ---'
rg -n -i -C 8 'edge_ordinal|source ordinal|ordinal.*identity|identity.*ordinal' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

I'll reconcile the wording against the existing identity implementation before proposing any edit.

## User

\--- EDGE IDENTITY CONTRACT --- \
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
149-### C. Graph-edge identity \
150- \
151-Each preserved graph relationship has a canonical \`edge_id\` in the \`edge\_\` namespace, scoped to its containing document. \
152- \
153-Conceptually: \
154- \
155-    edge_id = BLAKE3(document_id + NUL + canonical_edge_identity) \
156- \
157:The canonical edge **identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship lo**\
**cator, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edg**\
**e's output ordinal** or depend on sibling enumeration order. It must not depend on an output path or on the order in which files happen to be enumerated. \
158- \
159-Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original\
&#x20;relationship evidence remain preserved. \
160- \
161-### D. Content integrity \
162- \
163-Message content hash is separate from message identity so metadata/content integrity can be checked without confusing edits or parser changes with objec\
t identity. \
164- \
165-### E. Relationship preservation \
&#x20;\
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
97- \
98-- source manifest: \`source_id\`; \
99-- document manifest: \`document_id\`; \
100-- message manifest: \`(document_id, source_order, message_id)\`; \
101-- chunk manifest: \`(document_id, chunk_ordinal, chunk_id)\`; \
102-- embedding manifest: \`row_index\` after validating that each row explicitly names its \`chunk_id\`; \
103-- entity registry: \`entity_id\`. \
104- \
105:\`source_order\`, \`chunk\_**ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity**. \
106- \
107-## 6. \`source_record_v1\` \
108- \
109-A source record represents one immutable registered input object. \
110- \
111-### Required fields \
112- \
113-\`\`\`text \
\-- \
306-\`\`\`text \
307-schema_id \
308-schema_version \
309-edge_id \
310-document_id \
311-relationship_type \
312-source_endpoint \
313-target_endpoint \
314:**edge_ordinal** \
315-source_locator \
316-parser_id \
317-parser_version \
318-\`\`\` \
319- \
320-\*\*Optional fields\*\* \
321- \
322-\`\`\`text \
\-- \
336-Endpoint semantics: \
337- \
338-- \`native_node_id\` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails. \
339-- \`node_id\` is the canonical graph-node ID when resolution is unique; otherwise it is null. \
340-- \`resolution_status\` is one of \`resolved\`, \`unresolved\`, or \`ambiguous\`. \
341-- \`candidate_node_ids\` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints. \
342-- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
343-- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
344:- \`**edge_ordinal**\` preserves deterministic source order within the containing document and is not identity. \
345:- \`edge_id\` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relations**\
**hip locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encod**\
**e \`edge_ordinal**\`. \
346- \
347-The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source form\
ats that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constr\
aints apply only to a declared tree projection/profile. \
348- \
349- \
350-## 9. Source/document/message/graph manifests \
351- \
352-Canonical intake produces the manifest families supported by the source format: \
353- \
\-- \
438- \
439-For non-message source formats, a future schema version may permit a typed document/source-unit span object. The v1 chat path uses message IDs. \
440- \
441-Offsets are defined against the canonical normalized message \`content\`, not raw file byte offsets. \
442- \
443-### Semantics \
444- \
445-- \`chunk_id\` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash. \
446:- \`chunk\_**ordinal\` is a deterministic position inside one document build and is not identity**. \
447-- \`content\` is canonical retrieval/embedding text for the chunk. \
448-- \`section\`, \`language\`, and \`entity_refs\` are descriptive/classification metadata and may not replace source provenance. \
449- \
450-### Historical correction \
451- \
452-The recovered R2 filename format: \
453- \
454-\`\`\`text\
&#x20;\
&#x20;

## Assistant

The edge-ordinal question is resolved. **No identity-code or documentation change is needed.**

Both contracts agree on the same rule:

- `edge_ordinal` preserves deterministic source order; it is not identity.
- A native edge identifier takes precedence when available.
- Otherwise, `edge_id` uses the stable source-local relationship locator, relationship type, and native source/target identifiers.
- The locator itself must not encode output ordinal or depend on sibling enumeration order.

The current `edge_id()` implementation and its sibling-reordering regression test follow that rule. Its `edge_ordinal` argument remains useful for validating the record's ordering metadata, but it is excluded from the identity projection.

## Next: establish the manifest implementation contract

Before implementing the manifest layer, we need to identify the exact canonical field order and metadata-schema gaps. In particular, the current schema registry has 12 schemas, but the manifest contract also requires companion metadata records or sidecars.

Run this single command from the repository root:

```bash
python - <<'PY'
import json
from pathlib import Path

root = Path("schemas")
for path in sorted(root.glob("*.json")):
    schema = json.loads(path.read_text(encoding="utf-8"))
    print(f"\n--- {path.name} ---")
    print("schema_id:", schema.get("$id", schema.get("schema_id")))
    print("properties:", list(schema.get("properties", {})))
    print("required:", schema.get("required", []))
    print("additionalProperties:", schema.get("additionalProperties"))
PY
```

That will let us distinguish existing record contracts from missing manifest metadata contracts before adding code. No chunking, embeddings, or Qdrant work is involved.

## User

import json
from pathlib import Path

root = Path("schemas")
for path in sorted(root.glob("*.json")):
    schema = json.loads(path.read_text(encoding="utf-8"))
    print(f"\n--- {path.name} ---")
    print("schema_id:", schema.get("$id", schema.get("schema_id")))
    print("properties:", list(schema.get("properties", {})))
    print("required:", schema.get("required", []))
    print("additionalProperties:", schema.get("additionalProperties"))
PY

--- artifact_event_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'event_id', 'artifact_id', 'event_type', 'occurred_at_utc', 'actor', 'from_status', 'to_status', 'content_hash', 'reason', 'revision', 'previous_content_hash', 'source_evidence_refs', 'operation_metadata']
required: ['schema_id', 'schema_version', 'event_id', 'artifact_id', 'event_type', 'occurred_at_utc', 'actor', 'from_status', 'to_status', 'content_hash']
additionalProperties: False

--- artifact_metadata_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'artifact_id', 'status', 'content_hash', 'created_at_utc', 'created_by', 'current_revision', 'filename', 'media_type', 'staging_locator', 'committed_locator', 'source_evidence_refs', 'notes']
required: ['schema_id', 'schema_version', 'artifact_id', 'status', 'content_hash', 'created_at_utc', 'created_by', 'current_revision']
additionalProperties: False

--- chunk_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'chunk_id', 'document_id', 'chunk_ordinal', 'source_spans', 'content', 'content_hash', 'chunker_id', 'chunker_version', 'chunk_policy_hash', 'source_id', 'language', 'section', 'entity_refs', 'token_count', 'character_count', 'metadata']
required: ['schema_id', 'schema_version', 'chunk_id', 'document_id', 'chunk_ordinal', 'source_spans', 'content', 'content_hash', 'chunker_id', 'chunker_version', 'chunk_policy_hash']
additionalProperties: False

--- conversation_graph_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'document_id', 'current_node_id', 'source_locator', 'parser_id', 'parser_version', 'metadata']
required: ['schema_id', 'schema_version', 'document_id', 'current_node_id', 'source_locator', 'parser_id', 'parser_version']
additionalProperties: False

--- document_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'document_id', 'source_id', 'document_type', 'parser_id', 'parser_version', 'source_locator', 'native_document_id', 'title', 'created_at', 'updated_at', 'content_hash', 'metadata']
required: ['schema_id', 'schema_version', 'document_id', 'source_id', 'document_type', 'parser_id', 'parser_version', 'source_locator']
additionalProperties: False

--- embedding_manifest_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'embedding_build_id', 'row_index', 'chunk_id', 'vector_dimension', 'vector_dtype', 'model_id', 'embedding_policy_hash', 'model_revision', 'vector_content_hash', 'metadata']
required: ['schema_id', 'schema_version', 'embedding_build_id', 'row_index', 'chunk_id', 'vector_dimension', 'vector_dtype', 'model_id', 'embedding_policy_hash']
additionalProperties: False

--- entity_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'entity_id', 'entity_type', 'canonical_name', 'authority_level', 'status', 'evidence_refs', 'aliases', 'parent_entity_id', 'related_entity_ids', 'notes', 'policy_refs']
required: ['schema_id', 'schema_version', 'entity_id', 'entity_type', 'canonical_name', 'authority_level', 'status', 'evidence_refs']
additionalProperties: False

--- graph_edge_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'edge_id', 'document_id', 'native_edge_id', 'relationship_type', 'source_endpoint', 'target_endpoint', 'edge_ordinal', 'source_locator', 'parser_id', 'parser_version', 'metadata']
required: ['schema_id', 'schema_version', 'edge_id', 'document_id', 'relationship_type', 'source_endpoint', 'target_endpoint', 'edge_ordinal', 'source_locator', 'parser_id', 'parser_version']
additionalProperties: False

--- graph_node_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'node_id', 'document_id', 'native_node_id', 'parent_node_id', 'child_node_ids', 'message_id', 'source_locator', 'parser_id', 'parser_version', 'metadata']
required: ['schema_id', 'schema_version', 'node_id', 'document_id', 'native_node_id', 'parent_node_id', 'child_node_ids', 'message_id', 'source_locator', 'parser_id', 'parser_version']
additionalProperties: False

--- message_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'message_id', 'document_id', 'source_order', 'role', 'content', 'content_hash', 'source_locator', 'parser_id', 'parser_version', 'native_message_id', 'created_at', 'author_name', 'content_type', 'parent_message_id', 'branch_id', 'metadata']
required: ['schema_id', 'schema_version', 'message_id', 'document_id', 'source_order', 'role', 'content', 'content_hash', 'source_locator', 'parser_id', 'parser_version']
additionalProperties: False

--- source_record_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'source_id', 'source_format', 'content_hash', 'byte_length', 'media_type', 'observed_name', 'created_at_source', 'registration_notes']
required: ['schema_id', 'schema_version', 'source_id', 'source_format', 'content_hash', 'byte_length']
additionalProperties: False

--- vector_payload_v1.json ---
schema_id: None
properties: ['schema_id', 'schema_version', 'chunk_id', 'document_id', 'chunk_manifest_id', 'embedding_build_id', 'content_hash', 'text', 'content_ref', 'source_id', 'message_ids', 'section', 'language', 'entity_refs', 'chunk_ordinal', 'metadata']
required: ['schema_id', 'schema_version', 'chunk_id', 'document_id', 'chunk_manifest_id', 'embedding_build_id', 'content_hash']
additionalProperties: False

## Assistant

The schema inventory confirms an important distinction: **the existing 12 schemas define records, not the complete manifest system.**

## Findings

| Area | Current state |
|---|---|
| Source, document, message | Record schemas exist |
| Conversation graph, graph node, graph edge | Record schemas exist |
| Chunk | Record schema exists |
| Embedding manifest | Row-record schema exists |
| Vector payload | Payload schema exists |
| Entity registry | Entity-record schema exists |
| Artifact metadata and events | Lifecycle schemas exist |
| Manifest metadata | No dedicated schema identified |
| Manifest serialization | Contract documented; implementation absent |
| Cross-manifest validation | Contract documented; implementation absent |

A few distinctions matter before implementation:

- `embedding_manifest_record_v1.json` describes individual embedding rows. It is not the companion metadata schema for the embedding build.
- `vector_payload_v1.json` references `chunk_manifest_id` and `embedding_build_id`, but does not establish that either referenced build exists or matches its upstream records.
- The source/document/message/graph manifests need metadata containing exact input-manifest references and hashes.
- The existing record schemas do not define canonical JSONL field order. JSON property insertion order in these files should not silently become the serialization contract.

## Recommended next step: inspect the contract's manifest metadata definitions

There are several metadata families, not necessarily one universal sidecar:

1. General source/document/message/graph manifest metadata.
2. Chunk-build metadata.
3. Embedding-build metadata.
4. Vector-build receipt metadata.
5. Entity-registry metadata.

We should not collapse these into one generic schema without checking their distinct required fields and identity rules.

Run this command to retrieve the complete definitions and the existing identity rules:

```bash
printf '%s\n' '--- GENERAL MANIFEST METADATA ---'
sed -n '350,405p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- CHUNK BUILD METADATA ---'
sed -n '460,495p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- EMBEDDING BUILD METADATA ---'
sed -n '520,565p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- VECTOR BUILD RECEIPT ---'
sed -n '600,640p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- ENTITY REGISTRY METADATA ---'
sed -n '790,825p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- MANIFEST IDENTITY RULES ---'
rg -n -i -C 5 'manifest_id|manifest identity|build identity|snapshot/build' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

Once those definitions are reconciled, we can specify the missing metadata schemas, canonical record field-order registry, manifest serializer, and cross-manifest validator without prematurely implementing downstream processing.

## User

\--- GENERAL MANIFEST METADATA --- \
\## 9. Source/document/message/graph manifests \
&#x20;\
Canonical intake produces the manifest families supported by the source format: \
&#x20;\
\`\`\`text \
sources_manifest.jsonl \
documents_manifest.jsonl \
messages_manifest.jsonl \
conversation_graphs_manifest.jsonl \
graph_nodes_manifest.jsonl \
graph_edges_manifest.jsonl \
\`\`\` \
&#x20;\
The three graph manifests are conditional outputs. They are produced when the source format exposes conversation topology or explicit graph relationships. A\
&#x20;source format without graph topology does not need empty graph manifests. \
&#x20;\
\### Manifest responsibilities \
&#x20;\
\- \`sources_manifest.jsonl\` registers original source objects. \
\- \`documents_manifest.jsonl\` identifies canonical logical documents derived from registered sources. \
\- \`messages_manifest.jsonl\` contains normalized message records. \
\- \`conversation_graphs_manifest.jsonl\` contains one graph envelope per document with graph topology. \
\- \`graph_nodes_manifest.jsonl\` contains every native graph node, including nodes without messages. \
\- \`graph_edges_manifest.jsonl\` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints. \
&#x20;\
A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topology\
&#x20;and relationships observed in the source. \
&#x20;\
\### Manifest metadata \
&#x20;\
Each manifest includes a companion metadata record or sidecar containing at least: \
&#x20;\
\`\`\`text \
manifest_schema_id \
manifest_version \
record_schema_id \
record_count \
manifest_hash \
created_at_utc \
producer_id \
producer_version \
input_manifest_refs \
policy_hash \
\`\`\` \
&#x20;\
For the source manifest, \`input_manifest_refs\` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstream ma\
nifest IDs/hashes. \
&#x20;\
The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The grap\
h-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message m\
anifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record. \
&#x20;\
\## 10. \`chunk_record_v1\` \
&#x20;\
A chunk record is the canonical handoff between normalized source content and embedding generation. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
\--- CHUNK BUILD METADATA --- \
\## 11. Chunk manifest \
&#x20;\
Canonical chunk output is represented by: \
&#x20;\
\`\`\`text \
chunks_manifest.jsonl \
chunks_manifest.meta.json \
\`\`\` \
&#x20;\
The metadata record requires: \
&#x20;\
\`\`\`text \
manifest_id \
manifest_hash \
record_count \
record_schema_id \
source_manifest_hash \
document_manifest_hash \
message_manifest_hash \
chunker_id \
chunker_version \
chunk_policy_hash \
created_at_utc \
\`\`\` \
&#x20;\
\`manifest_id\` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity con\
tract. \
&#x20;\
A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory. \
&#x20;\
\## 12. \`embedding_manifest_record_v1\` \
&#x20;\
The embedding manifest binds array rows to canonical chunk identity. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
\--- EMBEDDING BUILD METADATA --- \
\- \`model_id\` is the canonical model identifier; \`model_revision\` is required when the model provider exposes a revision necessary for reproducibility. \
\- \`vector_content_hash\`, if enabled, hashes the canonical byte representation of that row and provides stronger matrix integrity checking. \
&#x20;\
\## 13. Embedding manifest metadata \
&#x20;\
Embedding generation produces: \
&#x20;\
\`\`\`text \
embeddings.npy \
embeddings_manifest.jsonl \
embeddings_manifest.meta.json \
\`\`\` \
&#x20;\
The metadata record requires: \
&#x20;\
\`\`\`text \
embedding_build_id \
record_count \
chunk_manifest_id \
chunk_manifest_hash \
embedding_manifest_hash \
model_id \
model_revision \
vector_dimension \
vector_dtype \
embedding_policy_hash \
implementation_id \
implementation_version \
completed \
created_at_utc \
\`\`\` \
&#x20;\
\`completed\` is only true after: \
&#x20;\
\- every manifest row exists; \
\- every row index from \`0..record_count-1\` appears exactly once; \
\- physical matrix row count matches \`record_count\`; \
\- physical matrix dimension/dtype match metadata; \
\- every \`chunk_id\` exists in the referenced chunk manifest; \
\- no duplicate \`chunk_id\` exists unless a future policy explicitly allows multiple vectors per chunk. \
&#x20;\
A correctly shaped \`.npy\` file alone is never proof of completion. \
&#x20;\
Runtime checkpoint files are not part of this canonical manifest family. \
&#x20;\
\## 14. \`vector_payload_v1\` \
\--- VECTOR BUILD RECEIPT --- \
\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`chunk_id\` is always a string canonical CICS ID. \
\- vector-store point ID may be integer, UUID, or store-specific, but is not canonical identity. \
\- \`content_ref\`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path. \
\- retrieval must never re-scan or re-sort local chunk files to resolve a hit. \
\- loader and query validate the same schema version. \
&#x20;\
This directly eliminates the recovered R2 defect where the loader emitted a string \`chunk_id\` while the query treated it as an integer filesystem index. \
&#x20;\
\## 15. Vector collection build metadata \
&#x20;\
A vector-store rebuild produces a portable build receipt outside the database itself containing at least: \
&#x20;\
\`\`\`text \
vector_build_id \
vector_payload_schema_id \
chunk_manifest_id \
chunk_manifest_hash \
embedding_build_id \
embedding_manifest_hash \
collection_logical_name \
vector_dimension \
distance_metric \
record_count \
created_at_utc \
status \
\`\`\` \
&#x20;\
Deployment-specific host, port, container ID, physical collection UUID, or filesystem state may be recorded separately but does not participate in portable \
data identity unless required by a future receipt version. \
&#x20;\
\## 16. \`artifact_metadata_v1\` \
&#x20;\
Artifact metadata represents the current governed state of one artifact. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
\--- ENTITY REGISTRY METADATA --- \
&#x20;\
\`manual_decision\` must refer to a durable governed decision record or explicit registry policy entry, not an undocumented in-memory assertion. \
&#x20;\
\### Historical correction \
&#x20;\
RAG mention frequency, regex matches, and heuristic qualification may create \`inferred\` candidates in future work but cannot directly create \`authoritative\`\
&#x20;entities. \
&#x20;\
\## 20. Entity registry manifest \
&#x20;\
The authoritative registry is a canonical JSONL manifest: \
&#x20;\
\`\`\`text \
entity_registry.jsonl \
entity_registry.meta.json \
\`\`\` \
&#x20;\
Registry metadata requires: \
&#x20;\
\`\`\`text \
registry_id \
registry_hash \
record_count \
entity_schema_id \
registry_policy_id \
registry_policy_hash \
created_at_utc \
\`\`\` \
&#x20;\
Records are ordered by immutable \`entity_id\`. \
&#x20;\
Aliases and display-name changes may alter registry hash/version but must not alter entity IDs. \
&#x20;\
\## 21. Corpus taxonomy and classification \
&#x20;\
R3’s recovered \`section\`, \`authority_level\`, \`language\`, and \`project\` fields remain useful concepts, but the recovered engineering-corpus enum set is not u\
niversal CICS schema authority. \
&#x20;\
\--- MANIFEST IDENTITY RULES --- \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
467-\`\`\` \
468- \
469-The metadata record requires: \
470- \
471-\`\`\`text \
472:**manifest_id** \
473-manifest_hash \
474-record_count \
475-record_schema_id \
476-source_manifest_hash \
477-document_manifest_hash \
\-- \
480-chunker_version \
481-chunk_policy_hash \
482-created_at_utc \
483-\`\`\` \
484- \
485:\`**manifest_id**\` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity\
&#x20;contract. \
486- \
487-A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory. \
488- \
489-## 12. \`embedding_manifest_record_v1\` \
490- \
\-- \
533-The metadata record requires: \
534- \
535-\`\`\`text \
536-embedding_build_id \
537-record_count \
538:chunk\_**manifest_id** \
539-chunk_manifest_hash \
540-embedding_manifest_hash \
541-model_id \
542-model_revision \
543-vector_dimension \
\-- \
571-\`\`\`text \
572-schema_id \
573-schema_version \
574-chunk_id \
575-document_id \
576:chunk\_**manifest_id** \
577-embedding_build_id \
578-content_hash \
579-\`\`\` \
580- \
581-### Required retrieval material \
\-- \
614-A vector-store rebuild produces a portable build receipt outside the database itself containing at least: \
615- \
616-\`\`\`text \
617-vector_build_id \
618-vector_payload_schema_id \
619:chunk\_**manifest_id** \
620-chunk_manifest_hash \
621-embedding_build_id \
622-embedding_manifest_hash \
623-collection_logical_name \
624-vector_dimension \
\-- \
838- \
839-CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, \
for example: \
840- \
841-\`\`\`text \
842-source_id -> /mounted/archive/file.json \
843:chunk\_**manifest_id** -> /runtime/builds/.../chunks_manifest.jsonl \
844-embedding_build_id -> /runtime/builds/.../embeddings.npy \
845-artifact_id -> configured staging/committed path \
846-\`\`\` \
847- \
848-Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity. \
\-- \
904- \
905-## 24. Rebuild semantics \
906- \
907-A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged. \
908- \
909:A rebuild is expected to produce a different manifest/**build identity** when any of the following changes materially: \
910- \
911-- registered source bytes; \
912-- parser/canonicalization version; \
913-- normalized source-unit structure; \
914-- chunking algorithm/version or policy; \
&#x20;\
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
32- \
33-- \*\*content hash\*\* — hash of exact bytes or a formally canonicalized record; \
34-- \*\*identity value\*\* — stable identifier for a logical object; \
35-- \*\*manifest hash\*\* — hash of canonical serialized manifest bytes; \
36-- \*\*policy/config hash\*\* — hash of canonical processing policy, excluding machine-local deployment values and secrets; \
37:- \*\***snapshot/build** ID\*\* — identifier derived from the authoritative input manifest plus processing-policy identity where deterministic derivation is appr\
opriate. \
38- \
39-A filesystem path may be stored in provenance as an observed location but must never be the sole input to a durable identity. \
40- \
41-## 3. Identifier representation \
42- \
\-- \
201-- identical text copied from two different source locations does not silently collapse into one provenance object; \
202-- vector-store point IDs and embedding row numbers are not chunk identity. \
203- \
204-The canonical chunk manifest, not a directory scan, defines processing order. \
205- \
206:## 8. Embedding **build identity** \
207- \
208-Individual vectors are addressed by canonical \`chunk_id\`; they do not need a second logical identifier merely because they occupy an array row. \
209- \
210-An \*\*embedding build/manifest\*\* does require a durable ID. \
211- \
\-- \
216-- model revision when available; \
217-- vector dimension; \
218-- canonical embedding-policy hash; \
219-- implementation/contract version where it affects output semantics. \
220- \
221:Runtime choices that do not affect semantic output, such as a temporary checkpoint path or log path, must not enter the **build identity**. \
222- \
223-Each embedding-manifest row must explicitly contain its \`chunk_id\` and embedding row index. The row index is an operational locator only. \
224- \
225- \
226-## 9. Vector payload identity \
\-- \
398-Examples: \
399- \
400-- \`chunk_policy_hash\` excludes source/output filesystem roots but includes segmentation parameters and algorithm version; \
401-- \`embedding_policy_hash\` excludes checkpoint/log paths but includes model/revision/normalization settings; \
402-- corpus-manifest policy includes schema/taxonomy/serialization rules but excludes the machine mount point; \
403:- vector deployment host/port do not alter \`chunk_id\` or embedding **build identity**. \
404- \
405-Policy projections must use canonical serialization before hashing. \
406- \
407-## 19. Runtime/generated state \
408-\
&#x20;\
&#x20;

## Assistant

The metadata definitions expose a contract inconsistency that should be resolved before implementation.

## 1. Four distinct identity concepts

The contracts currently describe four different kinds of identity:

| Identifier | What it identifies | Existing implementation |
|---|---|---|
| `manifest_hash` | Exact canonical JSONL bytes | Hashing primitive exists |
| `manifest_id` | A canonical manifest and its declared lineage/policy | Not implemented |
| `embedding_build_id` | An embedding build from a chunk manifest and embedding configuration | Implemented |
| `vector_build_id` | A portable vector collection build | Not implemented |

The entity registry also has its own `registry_id` and `registry_hash` contract.

These should not be treated as interchangeable.

## 2. Recommended manifest identity rule

I recommend standardizing all canonical manifest families on this identity projection:

```text
manifest_id = BLAKE3(
    manifest_family
    + manifest_schema_id
    + manifest_version
    + manifest_hash
    + canonical_upstream_manifest_refs
    + policy_hash
)
```

The resulting identifier uses the `mft_` prefix.

Important distinctions:

- `manifest_hash` identifies the exact serialized records.
- `manifest_id` identifies those records in their declared schema, upstream lineage, and processing-policy context.
- `created_at_utc`, producer observations, machine paths, and deployment settings do not participate in identity.
- Upstream references must be deterministically ordered and contain both upstream `manifest_id` and `manifest_hash`.
- The source manifest has no upstream references.
- Derived manifests include their exact upstream references.

This generalizes the existing chunk-manifest requirement rather than inventing a separate identity rule for chunks.

## 3. Metadata contract changes needed

The general manifest metadata definition should add `manifest_id` and explicitly define the common identity fields.

The specialized metadata contracts remain distinct:

- Chunk metadata retains its source, document, and message manifest hashes and chunking-policy identity.
- Embedding metadata retains `embedding_build_id` and its model/implementation configuration.
- Vector receipts retain `vector_build_id` and their chunk/embedding build references.
- Entity registry metadata retains `registry_id` and `registry_hash`.

I would not force all of these into one oversized sidecar schema. A common manifest metadata schema can support the six source/document/message/graph families, while chunk, embedding, vector, and entity metadata retain their specialized schemas.

## 4. Implementation sequence

1. Reconcile the identity and metadata contract wording.
2. Add the `mft_` identifier namespace and validation.
3. Define canonical manifest record field ordering explicitly.
4. Implement the manifest-specific JSONL serializer and exact-byte hash.
5. Implement manifest metadata validation and cross-manifest validation.
6. Add deterministic rebuild and path-portability tests.

No downstream chunking, embedding, or vector-store implementation is needed for these steps.

**One decision before I modify the contract:** I recommend adopting the `mft_` identity rule above for all six intake manifest families, with specialized build identities retained for chunks, embeddings, and vectors. Is that the identity model you want to establish?

## User

# Selected text:

## Selection 1
One decision before I modify the contract: I recommend adopting the mft_ identity rule above for all six intake manifest families, with specialized build identities retained for chunks, embeddings, and vectors. Is that the identity model you want to establish?

## My request:
sounds good

## Assistant

Decision established. CICS will use:

- `mft_` IDs for all six source/document/message/graph intake manifests.
- `manifest_hash` for the exact canonical JSONL bytes.
- `manifest_id` derived from manifest family/schema, manifest hash, ordered upstream manifest identities and hashes, and policy hash.
- Specialized `chunk_id`, `embedding_build_id`, and `vector_build_id` identities remain distinct.
- Timestamps, producer observations, paths, and deployment details remain outside identity projections.

Next I'll reconcile the written contracts first, preserving the specialized metadata requirements and avoiding changes to downstream processing.

Run this from the repository root so I can make an exact, guarded documentation patch:

```bash
printf '%s\n' '--- IDENTITY CONTRACT: TERMS AND NAMESPACES ---'
sed -n '20,75p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
printf '%s\n' '--- IDENTITY CONTRACT: MANIFEST AND BUILD SECTIONS ---'
sed -n '185,245p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
printf '%s\n' '--- MANIFEST CONTRACT: GENERAL METADATA ---'
sed -n '350,390p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- MANIFEST CONTRACT: CHUNK AND EMBEDDING METADATA ---'
sed -n '460,550p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- CURRENT DIFF SUMMARY ---'
git diff --stat
```

## User

--- IDENTITY CONTRACT: TERMS AND NAMESPACES ---
- registry IDs being regenerated from mutable display names;
- generated runtime/checkpoint state being mistaken for source configuration.

The central rule is:

> **Identity describes the logical object. Location describes where one observed copy currently exists. They are not the same thing.**

## 2. Hashing baseline

BLAKE3 remains the preferred recovered hashing primitive from R3.

Canonical code must distinguish the following concepts rather than using one hash for all purposes:

- **content hash** — hash of exact bytes or a formally canonicalized record;
- **identity value** — stable identifier for a logical object;
- **manifest hash** — hash of canonical serialized manifest bytes;
- **policy/config hash** — hash of canonical processing policy, excluding machine-local deployment values and secrets;
- **snapshot/build ID** — identifier derived from the authoritative input manifest plus processing-policy identity where deterministic derivation is appropriate.

A filesystem path may be stored in provenance as an observed location but must never be the sole input to a durable identity.

## 3. Identifier representation

Canonical IDs should be serialized as opaque strings with a type prefix so values from different namespaces cannot be confused.

Recommended representation:

```text
src_<value>
doc_<value>
msg_<value>
node_<value>
edge_<value>
chk_<value>
emb_<value>
art_<value>
ent_<value>
```

The prefix is part of the public identifier string. The value behind the prefix may be deterministic or assigned depending on the object type below.

The exact encoded length is an implementation detail, but canonical IDs must not be shortened so aggressively that collision handling becomes a practical concern. The recovered R2 ten-hex source token is therefore not sufficient as the canonical identifier.

## 4. Source identity

A **registered source** is the immutable input object supplied to CICS, such as a raw exported conversation file or another registered evidence file.

### Canonical rule

`source_id` is content-addressed from the exact registered source bytes plus an explicit source-format namespace.

Conceptually:

```text
source_id = BLAKE3(source_format + NUL + exact_source_bytes)
```
--- IDENTITY CONTRACT: MANIFEST AND BUILD SECTIONS ---

```text
chunk_id = BLAKE3(
    document_id
    + ordered_source_spans
    + content_hash
    + chunker_version
    + chunk_policy_hash
)
```

Consequences:

- moving chunk files does not change identity;
- filesystem enumeration order does not change identity;
- changing segmentation policy intentionally creates new chunk identities;
- identical text copied from two different source locations does not silently collapse into one provenance object;
- vector-store point IDs and embedding row numbers are not chunk identity.

The canonical chunk manifest, not a directory scan, defines processing order.

## 8. Embedding build identity

Individual vectors are addressed by canonical `chunk_id`; they do not need a second logical identifier merely because they occupy an array row.

An **embedding build/manifest** does require a durable ID.

Canonical `embedding_build_id` is derived from:

- canonical chunk-manifest hash/ID;
- embedding model identity;
- model revision when available;
- vector dimension;
- canonical embedding-policy hash;
- implementation/contract version where it affects output semantics.

Runtime choices that do not affect semantic output, such as a temporary checkpoint path or log path, must not enter the build identity.

Each embedding-manifest row must explicitly contain its `chunk_id` and embedding row index. The row index is an operational locator only.


## 9. Vector payload identity

Qdrant or another vector store may use implementation-specific point IDs, but canonical identity resides in the payload.

Every canonical vector payload must include at minimum:

- `chunk_id`;
- `document_id`;
- chunk-manifest/build reference;
- embedding-build reference;
- source/provenance reference sufficient for retrieval reconstruction;
- text or an immutable text/content reference according to the final payload schema.

Absolute local `chunk_path` must not be required to resolve a result.

The recovered R2 integer row-index/string-`chunk_id` mismatch is therefore eliminated structurally: retrieval consumes canonical `chunk_id`, never an inferred filesystem index.




--- MANIFEST CONTRACT: GENERAL METADATA ---
## 9. Source/document/message/graph manifests

Canonical intake produces the manifest families supported by the source format:

```text
sources_manifest.jsonl
documents_manifest.jsonl
messages_manifest.jsonl
conversation_graphs_manifest.jsonl
graph_nodes_manifest.jsonl
graph_edges_manifest.jsonl
```

The three graph manifests are conditional outputs. They are produced when the source format exposes conversation topology or explicit graph relationships. A source format without graph topology does not need empty graph manifests.

### Manifest responsibilities

- `sources_manifest.jsonl` registers original source objects.
- `documents_manifest.jsonl` identifies canonical logical documents derived from registered sources.
- `messages_manifest.jsonl` contains normalized message records.
- `conversation_graphs_manifest.jsonl` contains one graph envelope per document with graph topology.
- `graph_nodes_manifest.jsonl` contains every native graph node, including nodes without messages.
- `graph_edges_manifest.jsonl` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints.

A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topology and relationships observed in the source.

### Manifest metadata

Each manifest includes a companion metadata record or sidecar containing at least:

```text
manifest_schema_id
manifest_version
record_schema_id
record_count
manifest_hash
created_at_utc
producer_id
producer_version
input_manifest_refs
policy_hash
--- MANIFEST CONTRACT: CHUNK AND EMBEDDING METADATA ---
## 11. Chunk manifest

Canonical chunk output is represented by:

```text
chunks_manifest.jsonl
chunks_manifest.meta.json
```

The metadata record requires:

```text
manifest_id
manifest_hash
record_count
record_schema_id
source_manifest_hash
document_manifest_hash
message_manifest_hash
chunker_id
chunker_version
chunk_policy_hash
created_at_utc
```

`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.

A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.

## 12. `embedding_manifest_record_v1`

The embedding manifest binds array rows to canonical chunk identity.

### Required fields

```text
schema_id
schema_version
embedding_build_id
row_index
chunk_id
vector_dimension
vector_dtype
model_id
embedding_policy_hash
```

### Optional fields

```text
model_revision
vector_content_hash
metadata
```

### Semantics

- `row_index` is zero-based and unique within one embedding build.
- `chunk_id` is the canonical identity of the exact chunk represented by that row.
- `vector_dimension` and `vector_dtype` must agree with the physical matrix.
- `model_id` is the canonical model identifier; `model_revision` is required when the model provider exposes a revision necessary for reproducibility.
- `vector_content_hash`, if enabled, hashes the canonical byte representation of that row and provides stronger matrix integrity checking.

## 13. Embedding manifest metadata

Embedding generation produces:

```text
embeddings.npy
embeddings_manifest.jsonl
embeddings_manifest.meta.json
```

The metadata record requires:

```text
embedding_build_id
record_count
chunk_manifest_id
chunk_manifest_hash
embedding_manifest_hash
model_id
model_revision
vector_dimension
vector_dtype
embedding_policy_hash
implementation_id
implementation_version
completed
created_at_utc
```
--- CURRENT DIFF SUMMARY ---
 docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md |   2 +-
 docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md        |   2 +-
 src/cics/ingestion/chatgpt_export.py                            |  45 ++++++++++++++++++--------
 src/cics/provenance/identity.py                                 |   1 -
 tests/unit/test_chatgpt_export.py                               | 149 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 tests/unit/test_identity.py                                     |  11 ++++++-
 tests/unit/test_schemas.py                                      |  40 +++++++++++++++++++++++
 7 files changed, 232 insertions(+), 18 deletions(-)

## Assistant

The contract can now be reconciled without changing the existing chunk or embedding identity implementations.

I’ll make two documentation changes:

- Add `mft_` to the canonical identifier namespaces and define the intake-manifest identity projection, including deterministic upstream-reference ordering.
- Add `manifest_id` to the general intake sidecar requirements and specify that timestamps and producer observations do not affect identity.

The specialized chunk, embedding, and vector build contracts remain separate. I will not silently extend the six-family intake rule to those downstream build identities.

Copy and run this entire guarded patch from the repository root. It verifies the expected text in both files before writing either one.

```bash
python - <<'PY'
from pathlib import Path

identity_path = Path(
    "docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md"
)
manifest_path = Path(
    "docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md"
)

identity = identity_path.read_text(encoding="utf-8")
manifest = manifest_path.read_text(encoding="utf-8")

old_namespaces = """src_<value>
doc_<value>
msg_<value>
node_<value>
edge_<value>
chk_<value>
emb_<value>
art_<value>
ent_<value>"""

new_namespaces = """src_<value>
doc_<value>
msg_<value>
node_<value>
edge_<value>
chk_<value>
emb_<value>
mft_<value>
art_<value>
ent_<value>"""

old_identity_anchor = """The prefix is part of the public identifier string. The value behind the prefix may be deterministic or assigned depending on the object type below.

The exact encoded length is an implementation detail"""

new_identity_anchor = """The prefix is part of the public identifier string. The value behind the prefix may be deterministic or assigned depending on the object type below.

### Manifest identity

The six canonical intake manifest families use the `mft_` namespace:

- sources;
- documents;
- messages;
- conversation graphs;
- graph nodes;
- graph edges.

The exact canonical JSONL bytes determine `manifest_hash`. The `manifest_id` is a separate deterministic identity derived from this projection:

```text
manifest_id = BLAKE3(canonical_json({
    manifest_schema_id,
    manifest_version,
    record_schema_id,
    manifest_hash,
    input_manifest_refs,
    policy_hash
}))
```

The resulting full identifier is prefixed with `mft_`. The projection uses canonical object-key serialization. `input_manifest_refs` is an array of structured references containing `manifest_family`, `manifest_id`, and `manifest_hash`; references are ordered deterministically by family, then manifest ID, then hash. The source manifest has an empty input-reference array. Each derived intake manifest identifies its exact upstream manifests.

`manifest_hash` identifies the exact serialized records. `manifest_id` identifies those records within their declared schema, upstream lineage, and processing-policy context. The manifest ID does not include itself.

`created_at_utc`, producer identity/version, observed filesystem locations, machine-local deployment values, and other observational metadata are excluded from the identity projection. They must not change an otherwise identical manifest ID.

This intake-manifest identity rule does not replace specialized chunk, embedding, or vector build identities.

The exact encoded length is an implementation detail"""

old_metadata = """manifest_schema_id
manifest_version
record_schema_id
record_count
manifest_hash
created_at_utc
producer_id
producer_version
input_manifest_refs
policy_hash
```"""

new_metadata = """manifest_id
manifest_schema_id
manifest_version
record_schema_id
record_count
manifest_hash
created_at_utc
producer_id
producer_version
input_manifest_refs
policy_hash
```

For these six intake manifest families, `manifest_id` uses the `mft_` namespace and the identity projection defined in the identity contract. `manifest_hash` is the BLAKE3 hash of the exact canonical JSONL bytes.

Each `input_manifest_refs` item contains `manifest_family`, `manifest_id`, and `manifest_hash`. The array is deterministically ordered by family, manifest ID, and hash. The source manifest has no upstream references; derived manifests identify their exact upstream manifests.

The metadata sidecar is not included in the JSONL `manifest_hash`. Its creation timestamp and producer observations do not participate in `manifest_id`."""

checks = [
    (identity, old_namespaces, "identity namespace list", 1),
    (identity, old_identity_anchor, "identity insertion point", 1),
    (manifest, old_metadata, "general manifest metadata list", 1),
]

for content, old, label, expected in checks:
    count = content.count(old)
    if count != expected:
        raise SystemExit(
            f"ABORT: expected {expected} occurrence of {label}; found {count}. "
            "No files written."
        )

updated_identity = identity.replace(old_namespaces, new_namespaces, 1)
updated_identity = updated_identity.replace(
    old_identity_anchor, new_identity_anchor, 1
)
updated_manifest = manifest.replace(old_metadata, new_metadata, 1)

identity_path.write_text(updated_identity, encoding="utf-8")
manifest_path.write_text(updated_manifest, encoding="utf-8")

print("Updated:")
print(identity_path)
print(manifest_path)
PY
```

After it runs, send the output. We’ll verify the resulting wording and check the diff before touching implementation.

## User

well, I think your format in the last messages was fucked up. I copied and pasted didn't do anything

## Assistant

You're right. The previous patch block was malformed: an unwanted formatting fragment was inserted into the Python script, making it invalid. That was my error.

Nothing should have been changed by that failed script because it checked everything before writing.

Let's not risk another blind patch. First, run this short command to confirm the files are unchanged by that attempt:

```bash
git status --short
```

Send me the output. I'll provide a corrected patch in clean, copyable form.

## User

M docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
 M docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
 M src/cics/ingestion/chatgpt_export.py
 M src/cics/provenance/identity.py
 M tests/unit/test_chatgpt_export.py
 M tests/unit/test_identity.py
 M tests/unit/test_schemas.py

## Assistant

The two contract documents are modified, but that alone doesn't tell us whether the latest patch applied. The other five modified files are the existing implementation and test work.

Let's inspect the actual contract changes before doing anything else. Run:

```bash
git diff -- docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

Paste the output. I'll compare it against the intended contract and give you a corrected next step—without overwriting any existing work.

## User

**diff --git a/docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md b/docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md** \
**index 449f632..d2054c3 100644** \
**--- a/docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md** \
**+++ b/docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md** \
@@ -154,7 +154,7 @@ Conceptually: \
&#x20; \
&#x20;    edge_id = BLAKE3(document_id + NUL + canonical_edge_identity) \
&#x20; \
-The canonical edge identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locat\
or together with the source ordinal, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the or\
der in which files happen to be enumerated. \
+The canonical edge identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locat\
or, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edge's\
&#x20;output ordinal or depend on sibling enumeration order. It must not depend on an output path or on the order in which files happen to be enumerated. \
&#x20; \
&#x20;Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original re\
lationship evidence remain preserved. \
&#x20; \
**diff --git a/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md b/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md** \
**index 8e30670..5ab8de3 100644** \
**--- a/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md** \
**+++ b/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md** \
@@ -342,7 +342,7 @@ Endpoint semantics: \
&#x20;\- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
&#x20;\- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
&#x20;\- \`edge_ordinal\` preserves deterministic source order within the containing document and is not identity. \
\-- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship\
&#x20;locator and ordinal when it is not. \
+- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship\
&#x20;locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encode \`\
edge_ordinal\`. \
&#x20; \
&#x20;The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats\
&#x20;that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constrain\
ts apply only to a declared tree projection/profile. \
&#x20;\
&#x20;\
&#x20;

## Assistant

Confirmed: **the `mft_` manifest identity patch did not apply.** The diff contains only the earlier edge-identity reconciliation in the two documents. Your existing changes remain intact.

The next patch needs to add the manifest namespace and identity rules. Before changing anything, let's retrieve the exact insertion points so the patch matches your files rather than relying on assumed formatting.

Run this single command:

```bash
grep -n -A18 -B5 -E 'src_<value>|manifest_schema_id|The prefix is part of the public identifier' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

I'll use that output to construct a clean, guarded patch.
