# Explain Data Export (61)

- Conversation ID: `6b0c63fd-f490-83e8-bdf8-0457257d21ac`
- Exported: 2026-12-08T22:04:09.599Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

\--- REMAINING RECORD SCHEMAS --- \
\### schemas/chunk_record_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Chunk Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.chunk_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "source_spans": { \
&#x20;     "type": "array", \
&#x20;     "minItems": 1, \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["message_id", "start_offset", "end_offset"], \
&#x20;       "properties": { \
&#x20;         "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;         "start_offset": {"type": "integer", "minimum": 0}, \
&#x20;         "end_offset": {"type": "integer", "minimum": 0} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "chunker_id": {"type": "string", "minLength": 1}, \
&#x20;   "chunker_version": {"type": "string", "minLength": 1}, \
&#x20;   "chunk_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "token_count": {"type": "integer", "minimum": 0}, \
&#x20;   "character_count": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "content_hash", "chunker_id", "chunker\_\
version", "chunk_policy_hash"], \
&#x20; "additionalProperties": false \
} \
\### schemas/embedding_manifest_record_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Embedding Manifest Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.embedding_manifest_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
&#x20;   "row_index": {"type": "integer", "minimum": 0}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "vector_dimension": {"type": "integer", "minimum": 1}, \
&#x20;   "vector_dtype": {"enum": ["float32", "float64"]}, \
&#x20;   "model_id": {"type": "string", "minLength": 1}, \
&#x20;   "embedding_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "model_revision": {"type": ["string", "null"]}, \
&#x20;   "vector_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "embedding_build_id", "row_index", "chunk_id", "vector_dimension", "vector_dtype", "model_id", "embedding_poli\
cy_hash"], \
&#x20; "additionalProperties": false \
} \
\### schemas/vector_payload_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Vector Payload v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.vector_payload.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_manifest_id": {"type": "string", "minLength": 1}, \
&#x20;   "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "text": {"type": "string"}, \
&#x20;   "content_ref": {"type": "string", "minLength": 1}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "message_ids": {"type": "array", "items": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, "uniqueItems": true}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_manifest_id", "embedding_build_id", "content_hash"], \
&#x20; "additionalProperties": false, \
&#x20; "anyOf": [{"required": ["text"]}, {"required": ["content_ref"]}] \
} \
\### schemas/entity_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Entity v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.entity.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "entity_id": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, \
&#x20;   "entity_type": {"enum": ["formal_project", "candidate_idea", "subsystem", "corpus_section", "non_project_corpus", "archive_bucket", "infrastructure_comp\
onent"]}, \
&#x20;   "canonical_name": {"type": "string", "minLength": 1}, \
&#x20;   "authority_level": {"enum": ["authoritative", "supporting", "inferred"]}, \
&#x20;   "status": {"enum": ["active", "archived", "candidate", "subsystem", "non_project", "unknown"]}, \
&#x20;   "evidence_refs": { \
&#x20;     "type": "array", \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["ref_type", "ref", "role"], \
&#x20;       "properties": { \
&#x20;         "ref_type": {"enum": ["source_id", "document_id", "chunk_id", "repository", "folder_policy", "project_index", "charter", "manual_decision"]}, \
&#x20;         "ref": {"type": "string", "minLength": 1}, \
&#x20;         "role": {"type": "string", "minLength": 1} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "aliases": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "parent_entity_id": {"type": ["string", "null"], "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, \
&#x20;   "related_entity_ids": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"}, \
&#x20;   "policy_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "entity_id", "entity_type", "canonical_name", "authority_level", "status", "evidence_refs"], \
&#x20; "additionalProperties": false \
} \
\### schemas/artifact_metadata_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Metadata v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_metadata.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "status": {"enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED"]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "created_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "created_by": {"type": "string", "minLength": 1}, \
&#x20;   "current_revision": {"type": "integer", "minimum": 1}, \
&#x20;   "filename": {"type": "string", "minLength": 1}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "staging_locator": {"type": ["string", "null"]}, \
&#x20;   "committed_locator": {"type": ["string", "null"]}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "artifact_id", "status", "content_hash", "created_at_utc", "created_by", "current_revision"], \
&#x20; "additionalProperties": false \
} \
\### schemas/artifact_event_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Event v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_event.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "event_id": {"type": "string", "minLength": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "event_type": {"enum": ["STAGED", "APPROVED", "REJECTED", "PROMOTED", "CONTENT_REVISED", "DELETED_FROM_STAGING", "DELETED_FROM_COMMITTED", "PURGED"]}, \
&#x20;   "occurred_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "actor": {"type": "string", "minLength": 1}, \
&#x20;   "from_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "to_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "reason": {"type": "string"}, \
&#x20;   "revision": {"type": "integer", "minimum": 1}, \
&#x20;   "previous_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "operation_metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "event_id", "artifact_id", "event_type", "occurred_at_utc", "actor", "from_status", "to_status", "content_hash\
"], \
&#x20; "additionalProperties": false \
} \
\--- MANIFEST SERIALIZATION CONTRACT --- \
\- \`additionalProperties: false\` unless a future schema explicitly documents an extension object; \
\- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (\`src\_\`, \`doc\_\`, \`msg\_\`, \`node\_\`, \`edge\_\`, \`chk\_\`, \`emb\_\`, \
\`art\_\`, \`ent\_\`); \
\- content hashes serialized separately from logical IDs; \
\- no required machine-specific absolute path field; \
\- timestamps, where present, use UTC RFC 3339 / ISO-8601 form; \
\- arrays whose order is semantically meaningful preserve order explicitly; \
\- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing; \
\- nullable fields are explicit rather than represented by missing/ambiguous sentinel strings; \
\- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation. \
&#x20;\
A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change. \
&#x20;\
\## 4. Canonical serialization and manifest hashing \
&#x20;\
Canonical manifests use UTF-8 JSON Lines (\`.jsonl\`) unless a later component contract explicitly requires another representation. \
&#x20;\
Canonical JSONL serialization rules: \
&#x20;\
\- UTF-8, no BOM; \
\- one JSON object per line; \
\- \`\n\` newline; \
\- fixed canonical field order per record type; \
\- compact separators \`,\` and \`:\`; \
\- no insignificant whitespace; \
\- deterministic array ordering where the array is defined as order-insensitive; \
\- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding; \
\- exactly one trailing newline at end of file. \
&#x20;\
\`manifest_hash\` is BLAKE3 over the exact canonical manifest bytes. \
&#x20;\
A manifest hash proves the canonical record sequence and values. It does \*\*not\*\* prove that mutable external runtime state still exists at any observed path\
. \
&#x20;\
\## 5. Manifest ordering rule \
&#x20;\
Filesystem path sorting is rejected as canonical ordering. \
&#x20;\
For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required: \
&#x20;\
\- source manifest: \`source_id\`; \
\- document manifest: \`document_id\`; \
\- message manifest: \`(document_id, source_order, message_id)\`; \
\- chunk manifest: \`(document_id, chunk_ordinal, chunk_id)\`; \
\- embedding manifest: \`row_index\` after validating that each row explicitly names its \`chunk_id\`; \
\- entity registry: \`entity_id\`. \
&#x20;\
\`source_order\`, \`chunk_ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity. \
&#x20;\
\## 6. \`source_record_v1\` \
&#x20;\
A source record represents one immutable registered input object. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
\--- MANIFEST METADATA AND DEPENDENCIES --- \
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
\## 23. Manifest dependency graph \
&#x20;\
The canonical intake and retrieval path is: \
&#x20;\
\`\`\`text \
registered source bytes \
&#x20;      | \
&#x20;      v \
sources_manifest \
&#x20;      | \
&#x20;      v \
documents_manifest \
&#x20;      | \
&#x20;      +------------------------------+ \
&#x20;      |                              | \
&#x20;      v                              v \
messages_manifest           conversation_graphs_manifest \
&#x20;      |                              | \
&#x20;      |                              v \
&#x20;      |                       graph_nodes_manifest \
&#x20;      |                              | \
&#x20;      |                              v \
&#x20;      |                       graph_edges_manifest \
&#x20;      |                              | \
&#x20;      +---------------+--------------+ \
&#x20;                      | \
&#x20;                      v \
&#x20;               chunks_manifest \
&#x20;                      | \
&#x20;                      v \
&#x20;         embeddings_manifest + embeddings.npy \
&#x20;                      | \
&#x20;                      v \
&#x20;         vector build receipt / vector payloads \
&#x20;                      | \
&#x20;                      v \
&#x20;         retrieval results by canonical chunk_id \
\`\`\` \
&#x20;\
Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force \
generic RAG chunking to interpret every relationship. \
&#x20;\
Dependency rules: \
&#x20;\
\- The source manifest is the registration boundary. \
\- The document manifest references the source manifest. \
\- The message manifest references the document manifest. \
\- The conversation-graph manifest references the document manifest. \
\- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest. \
\- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguo\
us endpoints retain native identifiers and resolution evidence. \
\- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory\
&#x20;for source formats without graph topology. \
\- The embedding manifest references the chunk manifest. \
\- Vector build receipts and payloads reference their corresponding embedding and chunk builds. \
&#x20;\
Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream ma\
nifest. \
&#x20;\
\## 24. Rebuild semantics \
&#x20;\
A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged. \
&#x20;\
A rebuild is expected to produce a different manifest/build identity when any of the following changes materially: \
&#x20;\
\--- IDENTITY CONTRACT: EDGE IDENTITY --- \
114-- observed title/name when available; \
115-- parser/canonicalization version; \
116-- source locator information sufficient to trace back into the registered source. \
117- \
118- \
119:## 6. Message, graph-node, and graph-**edge identity** \
120- \
121-CICS distinguishes a source-format graph node from the message optionally contained by that node. These are separate canonical objects with separate ide\
ntity namespaces. \
122- \
123-### A. Graph-node identity \
124- \
\-- \
144- \
145-Within a single document, a message may be referenced by at most one graph node. Native message or node IDs may be reused by different documents; docume\
nt-scoped canonical identities must prevent cross-document collisions. \
146- \
147-If no native message identifier exists, the fallback locator must be a deterministic source-unit locator established by the parser contract. It must not\
&#x20;use the output file path. \
148- \
149:### C. Graph-**edge identity** \
150- \
151:Each preserved graph relationship has a canonical \`**edge_id**\` in the \`edge\_\` namespace, scoped to its containing document. \
152- \
153-Conceptually: \
154- \
155:    **edge_id** = BLAKE3(document_id + NUL + canonical\_**edge_id**entity) \
156- \
157:The canonical **edge identity** uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship lo\
cator together with the **source ordinal**, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the\
&#x20;order in which files happen to be enumerated. \
158- \
159-Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original\
&#x20;relationship evidence remain preserved. \
160- \
161-### D. Content integrity \
162-\
&#x20;\
&#x20;

## User

--- SOURCE RECORD CONTRACT ---

### Required fields

```text
schema_id
schema_version
source_id
source_format
content_hash
byte_length
```

### Optional fields

```text
media_type
observed_name
created_at_source
registration_notes
```

### Semantics

- `source_id` follows the content-addressed source rule in the identity contract.
- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
- `observed_name` may record the filename presented at registration but is not identity or location authority.
- `byte_length` is the exact registered byte count.

### Explicit exclusions

The canonical source record does not require:

- absolute path;
- machine name;
- mount point;
- import working directory;
- current storage URI.

Those belong in a deployment/provenance locator ledger outside the portable manifest hash.

## 7. `document_record_v1`

A document record represents a logical parsed unit from a source, normally one conversation for ChatGPT data.

### Required fields

```text
schema_id
schema_version
document_id
source_id
document_type
parser_id
parser_version
source_locator
```

### Optional fields

```text
native_document_id
title
created_at
updated_at
content_hash
--- DOCUMENT RECORD CONTRACT ---
content_hash
metadata
```

### `source_locator`

`source_locator` is a structured source-local locator sufficient to find the logical document inside the registered source. It may contain native mapping/object keys or source-local indices, but not an absolute filesystem path.

### Semantics

- `document_id` follows the native-ID-preferred/fallback rule already established.
- `native_document_id`, when present, preserves the provider/export identifier verbatim.
- parser identity/version is required because parser behavior can change normalized interpretation without altering raw source bytes.
- `content_hash`, when present, hashes the canonical normalized document representation, not the raw source file.

## 8. `message_record_v1`

A message record is the normalized source unit used to preserve chat role, order, timestamps, and source traceability before chunking.

### Required fields

```text
schema_id
schema_version
message_id
document_id
source_order
role
content
content_hash
source_locator
parser_id
parser_version
```

### Optional fields

```text
native_message_id
created_at
author_name
content_type
parent_message_id
branch_id
metadata
```

### Semantics

- `source_order` is deterministic within the normalized document view.
- `role` must use a controlled vocabulary defined by the parser/source-format contract; unknown provider-specific roles must not silently become `user` or `assistant`.
- `content_hash` hashes the canonical normalized message content.
- `source_locator` preserves enough source-local detail to trace the normalized message to the registered source.
- branch/mapping relationships may be preserved without forcing every source format into one tree model.

This schema exists specifically because the recovered chat chunker operated on flattened `.txt` input and did not preserve message-level roles/timestamps/spans.

### Graph record family

ChatGPT export formats that expose conversation topology use three distinct graph record types. Graph records preserve native topology independently of normalized message content.

#### 8.1 `conversation_graph_record_v1`

One graph envelope exists per document whose source format exposes conversation topology.

**Required fields**

```text
schema_id
schema_version
document_id
--- MESSAGE RECORD CONTRACT ---
document_id
current_node_id
source_locator
parser_id
parser_version
```

**Optional fields**

```text
metadata
```

**Semantics**

- `document_id` identifies the containing canonical document.
- `current_node_id` identifies the current graph node, or is null when the source provides no current-node pointer.
- `source_locator` identifies the source location from which the graph was parsed.
- The envelope owns the current-node pointer; it does not duplicate node or edge topology.

#### 8.2 `graph_node_record_v1`

One node record exists for every native graph node, including structural nodes with no associated message content.

**Required fields**

```text
schema_id
schema_version
node_id
document_id
native_node_id
parent_node_id
child_node_ids
message_id
source_locator
parser_id
parser_version
```

**Optional fields**

```text
metadata
```

**Semantics**

- `node_id` is the canonical document-scoped node identity.
- `native_node_id` preserves the native graph-node identifier.
- `parent_node_id` and `child_node_ids` preserve the source mapping's parent/child projection where that projection is directly available.
- `message_id` identifies the independently normalized message associated with the node, or is null for structural nodes.
- Parent/child fields are a projection, not a universal substitute for all graph relationships.
- A node may exist without a message. A message remains independently addressable.

#### 8.3 `graph_edge_record_v1`

One edge record preserves each explicitly observed native relationship between graph endpoints. Edge records are separate from node records so relationships can retain their own type, source locator, ordering, and resolution state.

**Required fields**

```text
schema_id
schema_version
edge_id
document_id
relationship_type
source_endpoint
target_endpoint
edge_ordinal
source_locator
--- GRAPH RECORD CONTRACT ---
source_locator
parser_id
parser_version
```

**Optional fields**

```text
native_edge_id
metadata
```

Each endpoint is an object with:

```text
native_node_id
node_id
resolution_status
candidate_node_ids
```

Endpoint semantics:

- `native_node_id` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails.
- `node_id` is the canonical graph-node ID when resolution is unique; otherwise it is null.
- `resolution_status` is one of `resolved`, `unresolved`, or `ambiguous`.
- `candidate_node_ids` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints.
- An unresolved or ambiguous endpoint does not invalidate or delete the edge.
- `relationship_type` preserves the native relationship semantics; it must not be silently rewritten as parent/child.
- `edge_ordinal` preserves deterministic source order within the containing document and is not identity.
- `edge_id` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship locator and ordinal when it is not.

The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constraints apply only to a declared tree projection/profile.


## 9. Source/document/message/graph manifests
--- IDENTITY CONTRACT EDGE SECTION ---
### C. Graph-edge identity

Each preserved graph relationship has a canonical `edge_id` in the `edge_` namespace, scoped to its containing document.

Conceptually:

    edge_id = BLAKE3(document_id + NUL + canonical_edge_identity)

The canonical edge identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locator together with the source ordinal, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the order in which files happen to be enumerated.

Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original relationship evidence remain preserved.

### D. Content integrity

## Assistant

This fills in the missing semantic detail for the source-to-graph record family. It also exposes an important contract contradiction that needs to be resolved before we build corpus validation.

### Edge identity: conflicting requirements

There are three statements to reconcile:

1. The graph-edge contract explicitly says `edge_ordinal` preserves source order and **is not identity**.
2. The same contract's final sentence says fallback `edge_id` uses a source-local locator **and ordinal**.
3. The identity/configuration contract also says fallback identity includes the source ordinal.

The current implementation excludes ordinal from fallback identity. Its regression test verifies that reordering sibling edges does not change their identities.

**My recommendation is to retain the current implementation.** The explicit declaration that ordinal is not identity is the clearer invariant. A deterministic relationship locator, relationship type, and native endpoint IDs provide the fallback identity; ordinal remains ordering metadata. This also avoids identity churn when source relationships are reordered.

The documentation should be reconciled to that rule. I won't silently change the identity algorithm.

### Other contract observations

- Source identity is based on exact registered bytes; document identity is independent of machine-specific paths.
- Message identity uses a native ID when usable, otherwise a deterministic source-local locator.
- Graph envelopes, nodes, and edges are separate record families.
- Graph topology must preserve structural nodes and unresolved/ambiguous endpoints.
- Manifest dependencies require explicit upstream manifest IDs and hashes.
- Record schemas alone cannot enforce these cross-manifest relationships.

Next, let's inspect the contract's authority and decision-history sections so we can document the edge-identity resolution consistently rather than introduce another competing interpretation.

```bash
printf '%s\n' '--- SCHEMA/MANIFEST CONTRACT AUTHORITY ---'
sed -n '1,65p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
sed -n '1060,1110p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- IDENTITY CONTRACT AUTHORITY ---'
sed -n '1,55p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
sed -n '440,495p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
printf '%s\n' '--- ALL EDGE ORDINAL REFERENCES ---'
rg -n -i -C 2 'edge_ordinal|source ordinal|ordinal.*identity|identity.*ordinal' docs schemas src tests
```

No implementation changes in this step.

## User

\--- SCHEMA/MANIFEST CONTRACT AUTHORITY --- \
\# CICS Schema and Manifest Contract \
&#x20;\
Status: reconstruction/consolidation design gate   \
Prepared: 2026-08-25   \
Basis: \`CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md\`, recovered R1/R2/R3 schemas and manifests, and \`CICS_CANONICAL_SOURCE_TREE_DESIGN.md\` \
&#x20;\
This document resolves the cross-module record and manifest contracts required before recovered donor code may be promoted into canonical \`src/\`. \
&#x20;\
It does \*\*not\*\* implement ingestion, chunking, embeddings, Qdrant, retrieval, artifact services, or registry construction. It defines the records those impl\
ementations must consume and produce. \
&#x20;\
\## 1. Contract objectives \
&#x20;\
The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3: \
&#x20;\
\- source identity inferred from filesystem paths; \
\- document identity changing when a corpus moves; \
\- independently sorted directory scans defining downstream row correspondence; \
\- chunk identity encoded only in filenames; \
\- embedding matrices with no durable row-to-chunk manifest; \
\- vector loader/query disagreement over \`chunk_id\` type and meaning; \
\- artifact state stored only in mutable sidecars without an append-only event model; \
\- entity IDs regenerated from display names; \
\- corpus taxonomies embedded directly in validation code; \
\- generated runtime state being mistaken for authoritative source records. \
&#x20;\
The canonical rule is: \
&#x20;\
\> \*\*Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, f\
ilenames, array position, or mutable display names.\*\* \
&#x20;\
\## 2. Schema family \
&#x20;\
Canonical CICS requires the following schema family before source promotion: \
&#x20;\
\`\`\`text \
schemas/ \
├── source_record_v1.json \
├── document_record_v1.json \
├── message_record_v1.json \
├── conversation_graph_record_v1.json \
├── graph_node_record_v1.json \
├── graph_edge_record_v1.json \
├── chunk_record_v1.json \
├── embedding_manifest_record_v1.json \
├── vector_payload_v1.json \
├── artifact_metadata_v1.json \
├── artifact_event_v1.json \
└── entity_v1.json \
\`\`\` \
&#x20;\
The source-tree design previously used broader placeholder names such as \`corpus_metadata_v1.json\`. This contract refines that placeholder into distinct sou\
rce/document/message records because one schema cannot safely represent all three identity layers. \
&#x20;\
Schema files already present during reconstruction are provisional until their field definitions and validators conform to this contract. The contract, not \
the mere existence of a JSON file, is the schema authority. \
&#x20;\
\## 3. Schema conventions \
&#x20;\
All canonical record schemas must follow these rules: \
&#x20;\
\- explicit \`schema_id\` field; \
\- explicit \`schema_version\` integer; \
\- \`additionalProperties: false\` unless a future schema explicitly documents an extension object; \
\- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (\`src\_\`, \`doc\_\`, \`msg\_\`, \`node\_\`, \`edge\_\`, \`chk\_\`, \`emb\_\`, \
\`art\_\`, \`ent\_\`); \
\- content hashes serialized separately from logical IDs; \
\- no required machine-specific absolute path field; \
\- timestamps, where present, use UTC RFC 3339 / ISO-8601 form; \
\- arrays whose order is semantically meaningful preserve order explicitly; \
&#x20;\
schemas/artifact_metadata_v1.json \
schemas/artifact_event_v1.json \
&#x20;   -> src/cics/artifacts/metadata.py + service.py + reporting.py \
&#x20;\
schemas/entity_v1.json \
&#x20;   -> src/cics/registry/builder.py + policy.py \
\`\`\` \
&#x20;\
The physical Python modules do not become the schema authority. The schema files and this contract define the cross-module interface. \
&#x20;\
\## 29. Acceptance gate \
&#x20;\
The schema/manifest contract is considered consolidated when canonical implementation obeys all of the following: \
&#x20;\
\- source, document, message, graph-node, graph-edge, and chunk identities are explicit fields; \
\- graph-node records preserve structural nodes independently of message records; \
\- graph-edge records preserve observed relationship types and unresolved/ambiguous endpoints; \
\- tree-only constraints are applied only to an explicitly selected mapping-tree projection; \
\- no canonical record requires an absolute machine path; \
\- every derived stage identifies the upstream manifest/build it consumed; \
\- manifest hashing uses canonical serialized bytes; \
\- record order is canonical and independent of filesystem path order; \
\- chunk records preserve message/source spans and content hash; \
\- embedding rows explicitly bind \`row_index\` to \`chunk_id\`; \
\- vector loader/query share exactly one payload schema; \
\- artifact current state is separate from append-only audit events; \
\- entity IDs are immutable declared keys, not display-name slugs; \
\- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions; \
\- full structural, referential, sequence, and integrity validation exists before downstream processing; \
\- runtime locators/state remain separate from portable manifests. \
&#x20;\
\### Graph implementation status \
&#x20;\
The current \`validate_conversation_graph\` implementation validates a strict, resolved parent/child tree projection: one root, reciprocal parent/child refere\
nces, complete reachability, and no cycles. It does not yet validate the general graph-edge record family or unresolved/ambiguous endpoints. The graph-edge \
schema, document-scoped edge identity helper, and schema tests now exist. Parser emission of graph-edge records and an edge-integrity validator remain unimp\
lemented. Full export-domain graph preservation and the source-promotion gate remain blocked until those pieces exist and are tested. \
&#x20;\
\## 30. Gate after this document \
&#x20;\
With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin \*\*controlled source promotion\*\* from \
the KEEP/ADAPT donor set. \
&#x20;\
Promotion must still follow dependency order: \
&#x20;\
1\. canonical configuration/provenance foundation; \
2\. schema files and validation infrastructure; \
3\. R3 corpus-control foundation; \
4\. R1 artifact lifecycle; \
5\. R2 chat chunking; \
6\. R2 embeddings; \
7\. R2 vector/retrieval; \
8\. R2 registry. \
&#x20;\
\--- IDENTITY CONTRACT AUTHORITY --- \
\# CICS Identity and Configuration Contract \
&#x20;\
Status: reconstruction/consolidation design gate   \
Prepared: 2026-08-25   \
Basis: recovered R1/R2/R3 components and the canonical source-tree design \
&#x20;\
This document resolves the first two cross-cutting contracts required before donor code may be promoted into canonical \`src/\`: \*\*portable identity\*\* and \*\*c\
onfiguration ownership\*\*. \
&#x20;\
It does not implement ingestion, chunking, embeddings, Qdrant, retrieval, registry construction, or artifact services. It defines the interfaces those recov\
ered components must obey when they are consolidated. \
&#x20;\
\## 1. Contract goals \
&#x20;\
The canonical contracts must prevent the defects found in the recovered lineages: \
&#x20;\
\- absolute filesystem paths changing document identity; \
\- independently sorted directories defining chunk/embedding/vector correspondence; \
\- machine/user paths embedded in product source; \
\- collection names, hosts, ports, model names, and runtime roots embedded in scripts; \
\- artifact metadata using paths as primary identity; \
\- registry IDs being regenerated from mutable display names; \
\- generated runtime/checkpoint state being mistaken for source configuration. \
&#x20;\
The central rule is: \
&#x20;\
\> \*\*Identity describes the logical object. Location describes where one observed copy currently exists. They are not the same thing.\*\* \
&#x20;\
\## 2. Hashing baseline \
&#x20;\
BLAKE3 remains the preferred recovered hashing primitive from R3. \
&#x20;\
Canonical code must distinguish the following concepts rather than using one hash for all purposes: \
&#x20;\
\- \*\*content hash\*\* — hash of exact bytes or a formally canonicalized record; \
\- \*\*identity value\*\* — stable identifier for a logical object; \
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
The generator must consume an authoritative chunk manifest and produce an embedding manifest. Sorted filesystem enumeration is not the row contract. \
&#x20;\
\### R2 Qdrant loader/query \
&#x20;\
Both must consume the same vector-payload contract and canonical \`chunk_id\`; neither may remap results by re-sorting local chunk files. \
&#x20;\
\### R1 artifact lifecycle \
&#x20;\
Artifact paths become configured bounded locations; \`artifact_id\` is independent of staging/committed path. Content hash and audit events are separate metad\
ata. \
&#x20;\
\### R2 registry builder \
&#x20;\
Entity IDs become explicitly governed immutable registry keys rather than display-name slugs generated at runtime. \
&#x20;\
\## 21. Decisions intentionally deferred \
&#x20;\
This contract does \*\*not\*\* yet decide: \
&#x20;\
\- exact JSON Schema fields for chunk, artifact, entity, vector, or corpus records; \
\- the final ChatGPT JSON parser or importer implementation; \
\- exact message-span representation for every supported source format; \
\- whether generated chunks are stored as JSONL only, files plus manifest, or another representation; \
\- exact embedding-manifest file format; \
\- Qdrant collection migration procedure; \
\- artifact audit-event schema; \
\- registry authority-file format. \
&#x20;\
Those decisions belong to the next schema/manifest consolidation gate. \
&#x20;\
\## 22. Acceptance gate \
&#x20;\
Portable identity and configuration are considered consolidated when subsequent canonical schemas and component promotions obey all of the following: \
&#x20;\
\- no durable ID is based solely on an absolute machine path; \
\- source/document/chunk identity survives path moves; \
\- content hashes are distinct from logical identity where lifecycle semantics require it; \
\- manifests explicitly carry IDs rather than requiring filename inference; \
\- embedding rows explicitly bind to \`chunk_id\`; \
\- vector retrieval resolves by payload identity rather than filesystem order; \
\- artifact identity survives state/path transitions; \
\- entity identity survives alias/display-name changes; \
\- machine paths/services are configuration, not source constants; \
\- processing-policy hashes exclude machine-local placement values; \
\- secrets and mutable runtime state remain outside canonical Git source. \
&#x20;\
With this document committed, the next consolidation step is the \*\*schema and manifest contract\*\*. Canonical \`src/\` remains gated until those cross-module s\
chemas are resolved.--- ALL EDGE ORDINAL REFERENCES --- \
schemas/graph_edge_record_v1.json \
32-      "$ref": "#/$defs/endpoint" \
33-    }, \
34:    "**edge_ordinal**": { \
35-      "type": "integer", \
36-      "minimum": 0 \
\-- \
106-    "source_endpoint", \
107-    "target_endpoint", \
108:    "**edge_ordinal**", \
109-    "source_locator", \
110-    "parser_id", \
&#x20;\
tests/unit/test_schemas.py \
92-            "candidate_node_ids": [], \
93-        }, \
94:        "**edge_ordinal**": 0, \
95-        "source_locator": { \
96-            "locator_type": "mapping_edge", \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
418- \
419-    edge_records = [] \
420:    **edge_ordinal** = 0 \
421-    for parent_native_id in ordered_native_ids: \
422-        for child_native_id in mapping[parent_native_id].get("children", []): \
\-- \
442-                    target_native_node_id=child_native_id, \
443-                    source_locator=edge_source_locator, \
444:                    **edge_ordinal**=**edge_ordinal**, \
445-                ), \
446-                "document_id": document_identifier, \
\-- \
458-                    "candidate_node_ids": [], \
459-                }, \
460:                "**edge_ordinal**": **edge_ordinal**, \
461-                "source_locator": edge_source_locator, \
462-                "parser_id": PARSER_ID, \
463-                "parser_version": PARSER_VERSION, \
464-            }) \
465:            **edge_ordinal** += 1 \
466- \
467-    graph_record = { \
&#x20;\
tests/unit/test_graph_validation.py \
93-        target_native_node_id=target_native_id, \
94-        source_locator=source_locator, \
95:        **edge_ordinal**=ordinal, \
96-        native_edge_id=native_edge_id, \
97-    ) \
\-- \
103-        "source_endpoint": source_endpoint or make_endpoint(source_native_id), \
104-        "target_endpoint": target_endpoint or make_endpoint(target_native_id), \
105:        "**edge_ordinal**": ordinal, \
106-        "source_locator": source_locator, \
107-        "parser_id": "test-parser", \
&#x20;\
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md \
152-\*\*Chunk\*\* \
153-- Represents a segment of a document created under a declared chunking policy. \
154:- Retains document **identity, source spans, ordinal**, content fingerprint, and chunking version. \
155- \
156-## 5. Identifier policy \
&#x20;\
tests/unit/test_chatgpt_export.py \
178-    parsed = parse_fixture() \
179- \
180:    assert [r["**edge_ordinal**"] for r in parsed.edge_records] == [0, 1, 2] \
181-    assert [ \
182-        ( \
\-- \
344- \
345-    # The root's first child changes position, but its identity does not. \
346:    assert first_edges[("root", "null-node")]["**edge_ordinal**"] == 0 \
347:    assert reordered_edges[("root", "null-node")]["**edge_ordinal**"] == 1 \
348- \
349- \
&#x20;\
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
155-    edge_id = BLAKE3(document_id + NUL + canonical_edge_identity) \
156- \
157:The canonical edge **identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship lo**\
**cator together with the source ordinal**, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the\
&#x20;order in which files happen to be enumerated. \
158- \
159-Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original\
&#x20;relationship evidence remain preserved. \
&#x20;\
src/cics/provenance/identity.py \
88-    target_native_node_id: str, \
89-    source_locator: Mapping[str, Any], \
90:    **edge_ordinal**: int, \
91-    native_edge_id: str | None = None, \
92-) -> str: \
\-- \
103-    if not isinstance(source_locator, Mapping) or not source_locator: \
104-        raise ValueError("source_locator must be a non-empty mapping") \
105:    if isinstance(**edge_ordinal**, bool) or not isinstance(**edge_ordinal**, int) or **edge_ordinal** < 0: \
106:        raise ValueError("**edge_ordinal** must be a non-negative integer") \
107- \
108-    if native_edge_id is not None: \
&#x20;\
tests/unit/test_identity.py \
59-        "target_native_node_id": "native-child", \
60-        "source_locator": {"locator_type": "mapping_edge", "value": "native-parent/children/0"}, \
61:        "**edge_ordinal**": 0, \
62-    } \
63- \
\-- \
77-        "target_native_node_id": "native-child", \
78-        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"}, \
79:        "**edge_ordinal**": 0, \
80-        "native_edge_id": "native-edge-7", \
81-    } \
\-- \
83-    assert edge_id(doc, \*\*arguments) == edge_id( \
84-        doc, \
85:        \*\*{\*\*arguments, "source_locator": {"locator_type": "other", "value": "moved"}, "**edge_ordinal**": 9}, \
86-    ) \
87- \
\-- \
94-        "target_native_node_id": "native-child", \
95-        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"}, \
96:        "**edge_ordinal**": 0, \
97-    } \
98- \
\-- \
100- \
101-    # Source order is preserved in the record, but is not part of edge identity. \
102:    assert first == edge_id(doc, \*\*{\*\*arguments, "**edge_ordinal**": 1}) \
103-    assert first != edge_id( \
104-        doc, \
&#x20;\
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
103-- entity registry: \`entity_id\`. \
104- \
105:\`source_order\`, \`chunk\_**ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity**. \
106- \
107-## 6. \`source_record_v1\` \
\-- \
312-source_endpoint \
313-target_endpoint \
314:**edge_ordinal** \
315-source_locator \
316-parser_id \
\-- \
342-- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
343-- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
344:- \`**edge_ordinal**\` preserves deterministic source order within the containing document and is not identity. \
345:- \`edge_id\` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relations**\
**hip locator and ordinal** when it is not. \
346- \
347-The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source form\
ats that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constr\
aints apply only to a declared tree projection/profile. \
\-- \
444- \
445-- \`chunk_id\` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash. \
446:- \`chunk\_**ordinal\` is a deterministic position inside one document build and is not identity**. \
447-- \`content\` is canonical retrieval/embedding text for the chunk. \
448-- \`section\`, \`language\`, and \`entity_refs\` are descriptive/classification metadata and may not replace source provenance. \
&#x20;\
src/cics/graph/validation.py \
186-        target_native_id = target_endpoint.get("native_node_id") \
187-        source_locator = edge.get("source_locator") \
188:        **edge_ordinal** = edge.get("**edge_ordinal**") \
189-        native_edge_id = edge.get("native_edge_id") \
190- \
\-- \
202-                target_native_node_id=target_native_id, \
203-                source_locator=source_locator, \
204:                **edge_ordinal**=**edge_ordinal**, \
205-                native_edge_id=native_edge_id, \
206-            )\
&#x20;\
&#x20;

## Assistant

The conflict is confirmed. The two contracts have the same status and preparation date, but the schema/manifest contract is the later refinement: it explicitly states that `edge_ordinal` preserves source order and is not identity. Its following sentence accidentally reintroduces ordinal into the identity definition.

**Decision: retain the current implementation.** The identity projection uses:

- Native edge ID, when supplied.
- Otherwise: document ID, relationship type, native source and target IDs, and a stable source-local relationship locator.
- `edge_ordinal` remains ordering metadata and is excluded from identity.

The ChatGPT parser's parent/child native-ID locator satisfies that rule without depending on sibling position. The export-domain model's chunk ordinal is unrelated.

We should reconcile both documents, not change the identity algorithm. Apply this guarded documentation-only patch from the repository root:

```bash
./.venv/bin/python - <<'PY'
from pathlib import Path

changes = {
    Path("docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md"): (
        "The canonical edge **identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locator together with the source ordinal, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the order in which files happen to be enumerated.",
        "The canonical edge **identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locator, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edge's output ordinal or depend on sibling enumeration order. It must not depend on an output path or on the order in which files happen to be enumerated.",
    ),
    Path("docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md"): (
        "- `edge_id` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relationship locator and ordinal** when it is not.",
        "- `edge_id` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relationship locator, relationship type, and native source/target endpoint identifiers** when it is not. The locator must use stable source evidence and must not encode `edge_ordinal`.",
    ),
}

for path, (old, new) in changes.items():
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"ABORT: expected exactly one matching passage in {path}; found {count}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"Updated: {path}")

print("Documentation reconciliation complete.")
PY
```

This changes no source code, tests, schemas, or identity behavior. After it runs, I'll verify the two passages and check the diff.

## User

ABORT: expected exactly one matching passage in docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md; found 0

## Assistant

The guard worked. **No files were modified**: the first passage did not match exactly, so the script aborted before writing anything.

The displayed excerpt likely differs in whitespace or line wrapping. Run this single command to expose the exact source text:

```bash
sed -n '150,160l' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

I'll use the actual contents to construct a narrower guarded patch rather than weakening the check.

## User

$
Each preserved graph relationship has a canonical `edge_id` in the `e\
dge_` namespace, scoped to its containing document.$
$
Conceptually:$
$
    edge_id = BLAKE3(document_id + NUL + canonical_edge_identity)$
$
The canonical edge identity uses the native edge identifier when the \
source provides one. Otherwise it uses a deterministic source-local r\
elationship locator together with the source ordinal, relationship ty\
pe, and the native source/target endpoint identifiers. It must not de\
pend on an output path or on the order in which files happen to be en\
umerated.$
$
Endpoint resolution state is not identity. Resolving an endpoint late\
r must not change the edge's identity; the native endpoint identifier\
s and original relationship

## Assistant

The mismatch is now clear: the identity contract passage is plain text, not bold-marked as it appeared in the earlier excerpt. The source confirms the intended correction.

Run this revised guarded patch. It checks both passages before modifying either file:

```bash
./.venv/bin/python - <<'PY'
from pathlib import Path

changes = {
    Path("docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md"): (
        "Otherwise it uses a deterministic source-local relationship locator together with the source ordinal, relationship type, and the native source/target endpoint identifiers.",
        "Otherwise it uses a deterministic source-local relationship locator, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edge's output ordinal or depend on sibling enumeration order.",
    ),
    Path("docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md"): (
        "- `edge_id` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relationship locator and ordinal** when it is not.",
        "- `edge_id` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relationship locator, relationship type, and native source/target endpoint identifiers** when it is not. The locator must use stable source evidence and must not encode `edge_ordinal`.",
    ),
}

loaded = {}
for path, (old, new) in changes.items():
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"ABORT: {path}: expected one match, found {count}")
    loaded[path] = text

for path, (old, new) in changes.items():
    path.write_text(loaded[path].replace(old, new), encoding="utf-8")
    print(f"Updated: {path}")

print("Both contract passages reconciled.")
PY
```

This preserves the identity implementation and makes the two design documents consistent.

## User

ABORT: docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md: expected one match, found 0

## Assistant

The guard again prevented partial modification. Neither document was changed because the script validates both passages before writing either one.

The schema/manifest contract has the same formatting discrepancy. Let's inspect its exact line before another patch:

```bash
sed -n '340,347l' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

I won't loosen the guard or guess at the source text.

## User

- `resolution_status` is one of `resolved`, `unresolved`, or `ambiguo\
us`.$
- `candidate_node_ids` preserves candidate canonical node IDs when re\
solution is ambiguous; it is empty for resolved or unresolved endpoin\
ts.$
- An unresolved or ambiguous endpoint does not invalidate or delete t\
he edge.$
- `relationship_type` preserves the native relationship semantics; it\
 must not be silently rewritten as parent/child.$
- `edge_ordinal` preserves deterministic source order within the cont\
aining document and is not identity.$
- `edge_id` is a canonical document-scoped identity derived from the \
native edge identity when available, or from a deterministic source-l\
ocal relationship locator and ordinal when it is not.$
$
The graph-edge model is authoritative for explicit relationships. Par\
ent/child fields on graph-node records are a convenience projection f\
or source formats that expose that structure directly. Cycles, multip\
le roots, and unresolved endpoints are representable in the general g\
raph model; stricter tree constraints apply only to a declared tree p\
rojection/profile.$

## Assistant

Both exact passages are now available. The schema/manifest contract also uses plain text, without the Markdown emphasis assumed by the previous patch.

Run this corrected patch. It verifies both exact passages before writing either file:

```bash
./.venv/bin/python - <<'PY'
from pathlib import Path

changes = {
    Path("docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md"): (
        "Otherwise it uses a deterministic source-local relationship locator together with the source ordinal, relationship type, and the native source/target endpoint identifiers.",
        "Otherwise it uses a deterministic source-local relationship locator, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edge's output ordinal or depend on sibling enumeration order.",
    ),
    Path("docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md"): (
        "- `edge_id` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship locator and ordinal when it is not.",
        "- `edge_id` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encode `edge_ordinal`.",
    ),
}

loaded = {}
for path, (old, new) in changes.items():
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"ABORT: {path}: expected one match, found {count}")
    loaded[path] = text

for path, (old, new) in changes.items():
    path.write_text(loaded[path].replace(old, new), encoding="utf-8")
    print(f"Updated: {path}")

print("Both contract passages reconciled.")
PY
```

This aligns the documented fallback identity with the existing implementation while preserving `edge_ordinal` as source-order metadata.

## User

Updated: docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
Updated: docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
Both contract passages reconciled.

## Assistant

The documentation reconciliation succeeded in both contracts. The identity rule is now consistent: `edge_ordinal` records source order but is not part of edge identity; fallback identity uses stable relationship evidence, relationship type, and native endpoint identifiers.

No implementation or tests were changed by this patch.

Next, verify the resulting passages and ensure the complete working diff remains clean:

```bash
printf '%s\n' '--- RECONCILED IDENTITY RULES ---'
sed -n '155,160p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
sed -n '340,347p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- REMAINING ORDINAL/IDENTITY REFERENCES ---'
rg -n -i -C 1 'edge_ordinal|source ordinal|ordinal.*identity|identity.*ordinal' docs schemas src tests
printf '%s\n' '--- DIFF VALIDATION ---'
git diff --check
git status --short
```

This will confirm there are no remaining contradictory statements and that no unrelated changes were introduced.

## User

\--- RECONCILED IDENTITY RULES --- \
&#x20;   edge_id = BLAKE3(document_id + NUL + canonical_edge_identity) \
&#x20;\
The canonical edge identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locato\
r, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edge's \
output ordinal or depend on sibling enumeration order. It must not depend on an output path or on the order in which files happen to be enumerated. \
&#x20;\
Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original rel\
ationship evidence remain preserved. \
&#x20;\
\- \`resolution_status\` is one of \`resolved\`, \`unresolved\`, or \`ambiguous\`. \
\- \`candidate_node_ids\` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints. \
\- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
\- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
\- \`edge_ordinal\` preserves deterministic source order within the containing document and is not identity. \
\- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship \
locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encode \`e\
dge_ordinal\`. \
&#x20;\
The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats \
that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constraint\
s apply only to a declared tree projection/profile. \
\--- REMAINING ORDINAL/IDENTITY REFERENCES --- \
schemas/graph_edge_record_v1.json \
33-    }, \
34:    "**edge_ordinal**": { \
35-      "type": "integer", \
\-- \
107-    "target_endpoint", \
108:    "**edge_ordinal**", \
109-    "source_locator", \
&#x20;\
tests/unit/test_schemas.py \
93-        }, \
94:        "**edge_ordinal**": 0, \
95-        "source_locator": { \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
419-    edge_records = [] \
420:    **edge_ordinal** = 0 \
421-    for parent_native_id in ordered_native_ids: \
\-- \
443-                    source_locator=edge_source_locator, \
444:                    **edge_ordinal**=**edge_ordinal**, \
445-                ), \
\-- \
459-                }, \
460:                "**edge_ordinal**": **edge_ordinal**, \
461-                "source_locator": edge_source_locator, \
\-- \
464-            }) \
465:            **edge_ordinal** += 1 \
466- \
&#x20;\
tests/unit/test_graph_validation.py \
94-        source_locator=source_locator, \
95:        **edge_ordinal**=ordinal, \
96-        native_edge_id=native_edge_id, \
\-- \
104-        "target_endpoint": target_endpoint or make_endpoint(target_native_id), \
105:        "**edge_ordinal**": ordinal, \
106-        "source_locator": source_locator, \
&#x20;\
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md \
153-- Represents a segment of a document created under a declared chunking policy. \
154:- Retains document **identity, source spans, ordinal**, content fingerprint, and chunking version. \
155- \
&#x20;\
tests/unit/test_chatgpt_export.py \
179- \
180:    assert [r["**edge_ordinal**"] for r in parsed.edge_records] == [0, 1, 2] \
181-    assert [ \
\-- \
345-    # The root's first child changes position, but its identity does not. \
346:    assert first_edges[("root", "null-node")]["**edge_ordinal**"] == 0 \
347:    assert reordered_edges[("root", "null-node")]["**edge_ordinal**"] == 1 \
348- \
&#x20;\
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
156- \
157:The canonical edge **identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship lo**\
**cator, relationship type, and the native source/target endpoint identifiers. The locator must be based on stable source evidence and must not encode the edg**\
**e's output ordinal** or depend on sibling enumeration order. It must not depend on an output path or on the order in which files happen to be enumerated. \
158- \
&#x20;\
tests/unit/test_identity.py \
60-        "source_locator": {"locator_type": "mapping_edge", "value": "native-parent/children/0"}, \
61:        "**edge_ordinal**": 0, \
62-    } \
\-- \
78-        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"}, \
79:        "**edge_ordinal**": 0, \
80-        "native_edge_id": "native-edge-7", \
\-- \
84-        doc, \
85:        \*\*{\*\*arguments, "source_locator": {"locator_type": "other", "value": "moved"}, "**edge_ordinal**": 9}, \
86-    ) \
\-- \
95-        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"}, \
96:        "**edge_ordinal**": 0, \
97-    } \
\-- \
101-    # Source order is preserved in the record, but is not part of edge identity. \
102:    assert first == edge_id(doc, \*\*{\*\*arguments, "**edge_ordinal**": 1}) \
103-    assert first != edge_id( \
&#x20;\
src/cics/provenance/identity.py \
89-    source_locator: Mapping[str, Any], \
90:    **edge_ordinal**: int, \
91-    native_edge_id: str | None = None, \
\-- \
104-        raise ValueError("source_locator must be a non-empty mapping") \
105:    if isinstance(**edge_ordinal**, bool) or not isinstance(**edge_ordinal**, int) or **edge_ordinal** < 0: \
106:        raise ValueError("**edge_ordinal** must be a non-negative integer") \
107- \
&#x20;\
src/cics/graph/validation.py \
187-        source_locator = edge.get("source_locator") \
188:        **edge_ordinal** = edge.get("**edge_ordinal**") \
189-        native_edge_id = edge.get("native_edge_id") \
\-- \
203-                source_locator=source_locator, \
204:                **edge_ordinal**=**edge_ordinal**, \
205-                native_edge_id=native_edge_id, \
&#x20;\
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
104- \
105:\`source_order\`, \`chunk\_**ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity**. \
106- \
\-- \
313-target_endpoint \
314:**edge_ordinal** \
315-source_locator \
\-- \
343-- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
344:- \`**edge_ordinal**\` preserves deterministic source order within the containing document and is not identity. \
345:- \`edge_id\` is a canonical document-scoped **identity derived from the native edge identity when available, or from a deterministic source-local relations**\
**hip locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encod**\
**e \`edge_ordinal**\`. \
346- \
\-- \
445-- \`chunk_id\` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash. \
446:- \`chunk\_**ordinal\` is a deterministic position inside one document build and is not identity**. \
447-- \`content\` is canonical retrieval/embedding text for the chunk. \
\--- DIFF VALIDATION --- \
&#x20;M docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
&#x20;M docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
&#x20;M src/cics/ingestion/chatgpt_export.py \
&#x20;M src/cics/provenance/identity.py \
&#x20;M tests/unit/test_chatgpt_export.py \
&#x20;M tests/unit/test_identity.py \
&#x20;M tests/unit/test_schemas.py\
&#x20;\
&#x20;

## Assistant

<badge color="success">Reconciliation verified</badge>

The two contracts now agree. `git diff --check` is clean, and the remaining ordinal references are legitimate schema fields, parser output, validation inputs, and tests. The chunk-ordinal references are separate.

One nuance: the identity helper accepts a `source_locator` supplied by its caller, so the stability requirement must be enforced by each producer's locator construction—not by treating every arbitrary locator as inherently stable. The current ChatGPT parser constructs its locator from native parent/child IDs.

**Next: define the manifest implementation boundary before writing code.** We need to identify the exact manifest and sidecar requirements, canonical field ordering, and dependencies that the current repository lacks. Run:

```bash
printf '%s\n' '--- MANIFEST CONTRACT SECTIONS ---'
rg -n '^#{1,3} .*manifest|^#{1,3} .*canonical|^#{1,3} .*dependency|manifest_hash|manifest_schema_id|input_manifest_refs|record_count|policy_hash' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- CANONICAL SOURCE TREE DESIGN ---'
rg -n -i -C 3 'corpus|manifest|validation|provenance|module layout|source promotion' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

We'll use that to establish a bounded design and acceptance checklist before implementing the manifest layer.

## User

\--- MANIFEST CONTRACT SECTIONS --- \
72:**## 4. Canonical serialization and manifest** hashing \
88:\`**manifest_hash**\` is BLAKE3 over the exact canonical manifest bytes. \
350:**## 9. Source/document/message/graph manifest**s \
381:**manifest_schema_id** \
384:**record_count** \
385:**manifest_hash** \
389:**input_manifest_refs** \
390:**policy_hash** \
393:For the source manifest, \`**input_manifest_refs**\` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstrea\
m manifest IDs/hashes. \
414:chunk\_**policy_hash** \
460:**## 11. Chunk manifest** \
473:**manifest_hash** \
474:**record_count** \
476:source\_**manifest_hash** \
477:document\_**manifest_hash** \
478:message\_**manifest_hash** \
481:chunk\_**policy_hash** \
489:**## 12. \`embedding_manifest**\_record_v1\` \
504:embedding\_**policy_hash** \
523:**## 13. Embedding manifest** metadata \
537:**record_count** \
539:chunk\_**manifest_hash** \
540:embedding\_**manifest_hash** \
545:embedding\_**policy_hash** \
555:- every row index from \`0..**record_count**-1\` appears exactly once; \
556:- physical matrix row count matches \`**record_count**\`; \
620:chunk\_**manifest_hash** \
622:embedding\_**manifest_hash** \
626:**record_count** \
797:**## 20. Entity registry manifest** \
811:**record_count** \
814:registry\_**policy_hash** \
850:**## 23. Manifest dependency** graph \
970:**## 26. Generated state versus canonical** records \
997:**### R3 \`manifest**\_builder.py\` \
\--- CANONICAL SOURCE TREE DESIGN --- \
12- \
13-1. \*\*Do not mirror donor directory structure.\*\* R1, R2, and R3 are historical lineages, not architectural boundaries. \
14-2. \*\*Identity precedes processing.\*\* Source, document, chunk, embedding, vector payload, and artifact identities must not depend on absolute machine path\
s or transient filesystem sort order. \
15:3. \*\***Manifest** is the processing boundary.\*\* Chunking, embeddings, vector loading, and retrieval must bind to explicit **manifest**s rather than re-derive ord\
ering from directory scans. \
16-4. \*\*Configuration owns paths.\*\* Product modules must not contain \`/home/deck\`, \`/home/kimberly\`, \`\~/cics\`, \`D:\\...\`, hostnames, ports, collection names,\
&#x20;or machine-specific process assumptions as embedded authority. \
17:5. \*\*Generated/runtime state is not source.\*\* Embedding arrays, Qdrant state, checkpoints, logs, generated chunks, audit outputs, caches, and **corpus** payl\
oads must not be treated as canonical Git source. \
18-6. \*\*Historical defects are not compatibility requirements.\*\* Recovered loader/query incompatibility, path-derived IDs, regex project extraction, and unr\
estricted artifact writes must not be preserved merely because they existed historically. \
19-7. \*\*KEEP means logic preservation, not necessarily file preservation.\*\* Packaging/import cleanup and interface normalization are allowed when the behavi\
or is otherwise sound. \
20-8. \*\*ADAPT components are promoted only after their required shared contracts exist.\*\* \
\-- \
33-│       ├── CICS_COMPONENT_CONSOLIDATION_MATRIX.md \
34-│       └── CICS_CANONICAL_SOURCE_TREE_DESIGN.md \
35-├── recovery/ \
36:│   ├── **manifest**s/ \
37-│   └── donor_snapshots/ \
38-│       ├── R1/ \
39-│       ├── R2/ \
\-- \
43-│       └── cics.example.toml \
44-├── schemas/ \
45-│   ├── artifact_metadata_v1.json \
46:│   ├── **corpus**\_metadata_v1.json \
47-│   ├── entity_v1.json \
48-│   ├── chunk_record_v1.json \
49-│   └── vector_payload_v1.json \
\-- \
54-│       │   ├── \_\_init\_\_.py \
55-│       │   ├── loader.py \
56-│       │   └── models.py \
57:│       ├── **provenance**/ \
58-│       │   ├── \_\_init\_\_.py \
59-│       │   ├── hashing.py \
60-│       │   └── identity.py \
\-- \
66-│       │   ├── service.py \
67-│       │   ├── reporting.py \
68-│       │   └── maintenance.py \
69:│       ├── **corpus**/ \
70-│       │   ├── \_\_init\_\_.py \
71-│       │   ├── layout.py \
72:│       │   ├── **manifest**.py \
73:│       │   ├── **validation**.py \
74-│       │   ├── determinism.py \
75-│       │   ├── audit.py \
76-│       │   └── chat_chunking.py \
77-│       ├── embeddings/ \
78-│       │   ├── \_\_init\_\_.py \
79-│       │   ├── generator.py \
80:│       │   └── **manifest**.py \
81-│       ├── vector/ \
82-│       │   ├── \_\_init\_\_.py \
83-│       │   ├── interface.py \
\-- \
101- \
102-### \`src/cics/config/\` \
103- \
104:Owns all portable configuration loading and **validation**. \
105- \
106-Recovered basis: \
107- \
\-- \
114-- no machine-specific absolute path is authoritative in source; \
115-- deploy-time paths/services are supplied through explicit configuration; \
116-- configuration is validated before downstream modules run; \
117:- **corpus** policy and artifact-root policy may remain distinct logical sections while sharing one loading mechanism. \
118- \
119-The recovered R1/R2 \`config/paths.json\` files are REJECT and must not be promoted. \
120- \
121:### \`src/cics/**provenance**/\` \
122- \
123-Owns hashing and durable identity semantics shared by all subsystems. \
124- \
\-- \
131-- preserve useful BLAKE3 hashing functions; \
132-- replace \`doc_id = blake3(normalized_absolute_path)\` with a portable identity rule; \
133-- distinguish content hash from identity hash; \
134:- define stable source/document/chunk IDs before **corpus**, embedding, vector, and retrieval promotion. \
135- \
136-This module is the first source-level consolidation dependency. \
137- \
\-- \
157-- add integrity/audit semantics before destructive operations are promoted; \
158-- do not restore unrestricted \`write_file.py\` or \`parse_and_write.py\` behavior. \
159- \
160:### \`src/cics/**corpus**/\` \
161- \
162:Owns controlled **corpus** layout, source **manifest**s, **validation**, deterministic rebuild checks, audits, and chat segmentation. \
163- \
164-Recovered basis: \
165- \
166-- R3 \`directory_builder.py\` — ADAPT \
167:- R3 \`**manifest**\_builder.py\` — ADAPT \
168-- R3 \`metadata_validator.py\` — ADAPT \
169-- R3 \`determinism_verifier.py\` — KEEP \
170-- R3 \`audit_report.py\` — ADAPT \
171:- R2 \`chunk_chat\_**corpus**.py\` — ADAPT \
172- \
173-Required outcome: \
174- \
175:- **manifest** records are authoritative inputs to downstream processing; \
176:- ordering derives from **manifest** identity, not absolute-path sorting; \
177-- chat chunking operates on an explicit normalized source/message contract rather than only arbitrary \`.txt\` trees; \
178:- the recovered R3 engineering taxonomy becomes configurable **corpus** policy, not a universal hard-coded CICS directory structure; \
179:- schema **validation** must enforce the actual canonical schema completely. \
180- \
181-The R1/R2 byte-identical naive coding chunker is REJECT and does not enter this subsystem. \
182- \
\-- \
192- \
193-- preserve real SentenceTransformer batching/checkpoint concepts; \
194-- remove sorted-filesystem ordering as the implicit row contract; \
195:- create an explicit embedding **manifest** binding each row to a canonical \`chunk_id\` and model/config identity; \
196-- checkpoint state is runtime data, not Git source; \
197-- model name, vector dimension, device, batch sizing, and paths are configuration. \
198- \
\-- \
211-- define a store interface before the Qdrant adapter; \
212-- payload identity uses canonical \`chunk_id\`, not row index or absolute \`chunk_path\`; \
213-- collection/service settings are configuration; \
214:- rebuild validates chunk **manifest**, embedding **manifest**, row count, vector dimension, and model compatibility. \
215- \
216-### \`src/cics/retrieval/\` \
217- \
\-- \
223- \
224-Required outcome: \
225- \
226:- query results are resolved directly from durable payload/**manifest** identity; \
227-- no filesystem re-scan is used to map vector hits back to content; \
228-- loader and query share one payload schema; \
229-- the recovered string-\`chunk_id\` versus integer-index incompatibility is eliminated by contract, not patched ad hoc. \
\-- \
243-- move historical project/folder taxonomy out of Python source into declarative policy/evidence; \
244-- fix syntax and portability defects during promotion rather than preserving the broken file; \
245-- authority may use folder/repository/project evidence, but folder existence alone must not silently become universal project truth; \
246:- entity IDs must follow the canonical **provenance**/identity contract. \
247- \
248-The R2 \`extract_projects.py\` → \`normalize_projects.py\` → \`qualify_projects.py\` heuristic lineage is REJECT and must not be restored as the authoritative\
&#x20;registry mechanism. \
249- \
\-- \
254-### Recovered/adapted schemas \
255- \
256-- \`schemas/entity_v1.json\` ← R2 \`entity_schema.json\` \
257:- \`schemas/**corpus**\_metadata_v1.json\` ← R3 \`metadata_schema_v1.json\` \
258- \
259-### Required consolidation schemas \
260- \
261-These do not represent recovered completed implementations; they are required to prevent the historical interface failures from recurring: \
262- \
263:- \`artifact_metadata_v1.json\` — artifact lifecycle/state/**provenance** contract; \
264:- \`chunk_record_v1.json\` — canonical chunk identity, source spans, content/**provenance** metadata; \
265-- \`vector_payload_v1.json\` — shared loader/query payload contract. \
266- \
267-Their exact fields must be decided before corresponding ADAPT code is promoted. \
\-- \
276-- document/conversation; \
277-- message or normalized source unit where applicable; \
278-- chunk; \
279:- embedding build/**manifest**; \
280-- artifact; \
281-- entity/project. \
282- \
\-- \
286- \
287-Canonical modules receive resolved settings through the configuration layer. Donor scripts must not continue to discover authority from hard-coded paths\
&#x20;or mutate \`sys.path\` to \`\~/cics\`. \
288- \
289:### 3. **Manifest** ordering \
290- \
291:A **manifest** establishes the authoritative record sequence. Downstream components consume that sequence and its identity/hash. Re-sorting filesystem paths\
&#x20;independently at each stage is prohibited because it recreates the historical row/payload mismatch risk. \
292- \
293-### 4. Chunk ↔ embedding binding \
294- \
295:Every embedding row must have an explicit canonical chunk identity. Completion means more than a correctly shaped \`.npy\` file: the embedding **manifest** mu\
st prove model/config, row count, chunk-**manifest** identity, and row-to-chunk mapping. \
296- \
297-### 5. Vector payload contract \
298- \
299-Qdrant point IDs may be operational IDs, but canonical chunk identity belongs in the payload. Loader and retrieval code must consume the same schema. Ab\
solute local chunk paths are not canonical payload references. \
300- \
301:### 6. Artifact audit/**provenance** \
302- \
303-State transition behavior from R1 is retained, but destructive and approval operations require durable event/audit semantics before canonical promotion. \
304- \
\-- \
315-Promotion should follow dependency order rather than donor order: \
316- \
317-1. \*\*Configuration contract\*\* — define portable settings ownership and example configuration. \
318:2. \*\***Provenance**/identity contract\*\* — correct R3 path-based identity and define source/document/chunk IDs. \
319:3. \*\*Schemas\*\* — finalize **corpus**, chunk, entity, artifact, and vector payload contracts needed by recovered components. \
320:4. \*\*R3 **corpus**-control foundation\*\* — **manifest**, **validation**, determinism, audit, configurable layout. \
321:5. \*\*R1 artifact lifecycle\*\* — package KEEP helpers and ADAPT service/reporting/maintenance behavior against configuration/**provenance**. \
322:6. \*\*R2 chat chunker\*\* — adapt to canonical source/**manifest** identity without starting a new ingestion implementation. \
323:7. \*\*R2 embedding generator\*\* — bind embeddings to canonical chunk **manifest** and runtime checkpoint policy. \
324-8. \*\*R2 vector loader + retrieval\*\* — establish one shared payload interface and eliminate filesystem-index coupling. \
325-9. \*\*R2 authoritative registry concept\*\* — adapt schema/builder/policy after identity and authority rules are settled. \
326-10. \*\*Reassess gaps\*\* — only after all salvageable donor components are consolidated determine what CICS functionality genuinely requires new implementa\
tion. \
\-- \
341-- R2 \`arena_mode.sh\`; \
342-- R2 \`embedding_guard.sh\` as product source; \
343-- R3 generated \`audit_report.json\` as product source; \
344:- R4/R5 **corpus**/runtime trees wholesale. \
345- \
346-All remain available as historical evidence in recovery material where already preserved. \
347- \
348-## Gate before creating canonical \`src/\` \
349- \
350:The repository is ready for **source promotion** only after the following design decisions are recorded and internally consistent: \
351- \
352-- portable source/document/chunk identity rule; \
353-- canonical configuration shape and root ownership; \
354:- canonical **manifest** record and ordering rule; \
355-- chunk record schema; \
356:- embedding **manifest** contract; \
357-- vector payload schema shared by loader/retrieval; \
358-- artifact metadata/audit contract; \
359-- entity registry authority policy.\
&#x20;\
&#x20;

## Assistant

The source-tree design confirms the intended home for this work: `src/cics/corpus/manifest.py` and `src/cics/corpus/validation.py`. That is the correct boundary for source/document/message/graph manifests and their cross-manifest integrity checks—not a new ingestion subsystem.

The contract also distinguishes two layers that must remain separate:

- **Manifest serialization:** canonical JSONL bytes, deterministic record order, exact BLAKE3 hash.
- **Manifest metadata:** sidecar describing schema/version, record count, hash, producer, inputs, and policy identity.

The current schemas define records, but they do not yet define a complete manifest-sidecar schema or all cross-manifest validation rules. We should close those contract gaps before implementing builders or validators.

Next, inspect the full authoritative passages, including dependency and recovered-builder requirements:

```bash
printf '%s\n' '--- CANONICAL SERIALIZATION ---'
sed -n '68,105p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- SOURCE/DOCUMENT/GRAPH MANIFESTS ---'
sed -n '350,410p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- MANIFEST DEPENDENCY GRAPH ---'
sed -n '850,925p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- RECOVERED MANIFEST BUILDER REQUIREMENTS ---'
sed -n '985,1025p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- CURRENT IMPLEMENTATION STATUS ---'
rg -n -i -C 2 'manifest|corpus validation|cross.manifest|referential integrity' docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md
```

The next design decision is whether to add a dedicated manifest-sidecar schema and formalize manifest identity. We should not assume those details from the existing record schemas.

## User

\--- CANONICAL SERIALIZATION --- \
\- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation. \
&#x20;\
A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change. \
&#x20;\
\## 4. Canonical serialization and manifest hashing \
&#x20;\
Canonical manifests use UTF-8 JSON Lines (\`.jsonl\`) unless a later component contract explicitly requires another representation. \
&#x20;\
Canonical JSONL serialization rules: \
&#x20;\
\- UTF-8, no BOM; \
\- one JSON object per line; \
\- \`\n\` newline; \
\- fixed canonical field order per record type; \
\- compact separators \`,\` and \`:\`; \
\- no insignificant whitespace; \
\- deterministic array ordering where the array is defined as order-insensitive; \
\- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding; \
\- exactly one trailing newline at end of file. \
&#x20;\
\`manifest_hash\` is BLAKE3 over the exact canonical manifest bytes. \
&#x20;\
A manifest hash proves the canonical record sequence and values. It does \*\*not\*\* prove that mutable external runtime state still exists at any observed path\
. \
&#x20;\
\## 5. Manifest ordering rule \
&#x20;\
Filesystem path sorting is rejected as canonical ordering. \
&#x20;\
For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required: \
&#x20;\
\- source manifest: \`source_id\`; \
\- document manifest: \`document_id\`; \
\- message manifest: \`(document_id, source_order, message_id)\`; \
\- chunk manifest: \`(document_id, chunk_ordinal, chunk_id)\`; \
\- embedding manifest: \`row_index\` after validating that each row explicitly names its \`chunk_id\`; \
\- entity registry: \`entity_id\`. \
&#x20;\
\`source_order\`, \`chunk_ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity. \
\--- SOURCE/DOCUMENT/GRAPH MANIFESTS --- \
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
chunk_id \
document_id \
chunk_ordinal \
source_spans \
content \
\--- MANIFEST DEPENDENCY GRAPH --- \
\## 23. Manifest dependency graph \
&#x20;\
The canonical intake and retrieval path is: \
&#x20;\
\`\`\`text \
registered source bytes \
&#x20;      | \
&#x20;      v \
sources_manifest \
&#x20;      | \
&#x20;      v \
documents_manifest \
&#x20;      | \
&#x20;      +------------------------------+ \
&#x20;      |                              | \
&#x20;      v                              v \
messages_manifest           conversation_graphs_manifest \
&#x20;      |                              | \
&#x20;      |                              v \
&#x20;      |                       graph_nodes_manifest \
&#x20;      |                              | \
&#x20;      |                              v \
&#x20;      |                       graph_edges_manifest \
&#x20;      |                              | \
&#x20;      +---------------+--------------+ \
&#x20;                      | \
&#x20;                      v \
&#x20;               chunks_manifest \
&#x20;                      | \
&#x20;                      v \
&#x20;         embeddings_manifest + embeddings.npy \
&#x20;                      | \
&#x20;                      v \
&#x20;         vector build receipt / vector payloads \
&#x20;                      | \
&#x20;                      v \
&#x20;         retrieval results by canonical chunk_id \
\`\`\` \
&#x20;\
Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force \
generic RAG chunking to interpret every relationship. \
&#x20;\
Dependency rules: \
&#x20;\
\- The source manifest is the registration boundary. \
\- The document manifest references the source manifest. \
\- The message manifest references the document manifest. \
\- The conversation-graph manifest references the document manifest. \
\- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest. \
\- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguo\
us endpoints retain native identifiers and resolution evidence. \
\- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory\
&#x20;for source formats without graph topology. \
\- The embedding manifest references the chunk manifest. \
\- Vector build receipts and payloads reference their corresponding embedding and chunk builds. \
&#x20;\
Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream ma\
nifest. \
&#x20;\
\## 24. Rebuild semantics \
&#x20;\
A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged. \
&#x20;\
A rebuild is expected to produce a different manifest/build identity when any of the following changes materially: \
&#x20;\
\- registered source bytes; \
\- parser/canonicalization version; \
\- normalized source-unit structure; \
\- chunking algorithm/version or policy; \
\- embedding model/revision or semantic embedding policy; \
\- schema version where canonical record meaning changes; \
\- registry policy/evidence set. \
&#x20;\
Machine path moves, Qdrant host changes, checkpoint location changes, log location changes, and other deployment-only changes must not create new logical so\
urce/document/chunk IDs. \
&#x20;\
\## 25. Validation requirements \
&#x20;\
Canonical validators must enforce the complete selected schema rather than a hand-written subset that silently ignores constraints. \
&#x20;\
Validation gates include: \
\--- RECOVERED MANIFEST BUILDER REQUIREMENTS --- \
\- embedding \`.npy\` matrices; \
\- Qdrant database files; \
\- mutable checkpoint files; \
\- logs; \
\- caches; \
\- virtual environments; \
\- machine locator mappings containing private paths/endpoints. \
&#x20;\
\## 27. Donor promotion consequences \
&#x20;\
This contract resolves the adaptation requirements for the recovered components. \
&#x20;\
\### R3 \`manifest_builder.py\` \
&#x20;\
Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering. \
&#x20;\
\### R3 \`metadata_validator.py\` \
&#x20;\
Do not preserve its partial schema implementation as the canonical validator. Canonical validation must enforce the complete selected schema. \
&#x20;\
\### R3 \`determinism_verifier.py\` \
&#x20;\
Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across loca\
tion moves in integration tests. \
&#x20;\
\### R3 \`audit_report.py\` \
&#x20;\
Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions. \
&#x20;\
\### R2 \`chunk_chat_corpus.py\` \
&#x20;\
Adapt it to consume normalized message/document manifests and emit \`chunk_record_v1\`; do not preserve filename-derived identity or destructive directory cle\
aring as the contract. \
&#x20;\
\### R2 \`create_embeddings.py\` \
&#x20;\
Adapt it to consume \`chunks_manifest.jsonl\` and emit \`embedding_manifest_record_v1\` plus build metadata. Filesystem sorting is removed as row authority. \
&#x20;\
\### R2 Qdrant loader \
&#x20;\
Adapt it to validate embedding/chunk manifests and emit \`vector_payload_v1\` payloads. Absolute \`chunk_path\` is not canonical payload identity. \
&#x20;\
\### R2 query \
\--- CURRENT IMPLEMENTATION STATUS --- \
16-## Executive status \
17- \
18:The canonical Git repository now contains a tested foundation for CICS consolidation: fail-closed configuration loading and semantic policy projections, \
a shared registry for all 12 canonical JSON schemas, and a deterministic native ChatGPT export parser that emits source, document, message, conversation-gra\
ph, node, and edge records. The parser was run against 28 real exports (2,973 mapping nodes, 2,945 messages, 28 structural nodes, and 2,945 graph edges), wi\
th all exports parsed and validated. The full project test suite passed 117 tests; the worktree was clean and \`main\` was synchronized with \`origin/main\` at \
commit \`65ce216\`. This is meaningful consolidation progress, not a complete CICS deployment: canonical source/**manifest** orchestration, artifact lifecycle int\
egration, chunking, embeddings, vector-store loading, and retrieval remain unfinished. No chunking, embedding, or Qdrant processing was started as part of t\
his checkpoint. \
19- \
20-## Component inventory \
\-- \
41-| Authoritative registry | \`build_authoritative_registry.py\` recovered | Defective: \`IndentationError\` at line 276; no successful final run demonstrated \
[R2] | \
42-| Entity schema | \`schemas/entity_schema.json\` recovered | Confirmed source; not demonstrated as the governing end-to-end schema [R2] | \
43:| Deterministic control layer | Six Python tools, config, metadata schema, two-entry source **manifest** and audit outputs | Confirmed source; synthetic fixt\
ure tests reported; full corpus run absent [E13-E23, R3] | \
44:| Engineering corpus acquisition | Imported \`cics_v2\` contains 672,937 files and 27,730,830,331 ordinary bytes across broad source families | Confirmed f\
orensic data; corpus evidence, not working CICS source [R4 and recovery **manifest**] | \
45-| Self-optimizing loop | Discussed feedback/quality architecture | Designed only; no operational autonomous loop [E24] | \
46-| PEIS integration | CICS knowledge substrate / future PEIS orchestration relationship discussed | Conceptual dependency only; projects remain separate [\
E14, E20-E24] | \
\-- \
54-| Configuration | Required sections/keys, TOML validity, types, and bounds fail closed; chunking, embedding, vector-store, and composed processing-policy\
&#x20;projections are covered by unit tests. Deployment-only paths, hosts, ports, and device selection are excluded from the semantic projection. | Implemented a\
nd unit-tested in commit \`65ce216\` | \
55-| Canonical schema registry | \`src/cics/schemas.py\` registers and loads all 12 canonical schemas, checks each schema against Draft 2020-12, and validates\
&#x20;records with format checking and deterministic error reporting. | Implemented and unit-tested in commit \`65ce216\` | \
56:| Native ChatGPT export ingestion | \`src/cics/ingestion/chatgpt_export.py\` parses exact UTF-8 JSON bytes, preserves source provenance and original conten\
t metadata, projects message text under an explicit policy, and emits canonical source/document/message/graph/node/edge records. | Implemented; synthetic re\
gression suite and 28-export **corpus validation** completed | \
57:| Graph integrity | Parsed graph records are checked against conversation-graph, mapping-tree, and edge integrity validators; structural nodes and native\
&#x20;edge order are preserved. | Implemented and exercised by parser tests and **corpus validation** | \
58-| Test baseline | Full project suite: 117 passed. \`git diff --check\` passed before commit; post-push worktree was clean and \`main\` matched \`origin/main\`.\
&#x20;\| Confirmed at commit \`65ce216\` | \
59- \
\-- \
89-- metadata-rich loader emits string chunk IDs while query casts them to integers; \
90-- loader includes absolute \`chunk_path\`, preventing portable payloads; \
91:- chunk and query ordering rely on filesystem sorting rather than an immutable **manifest**; \
92-- model/service/collection/path settings are embedded in scripts; \
93-- no demonstrated migration path between the minimal and enriched payload schemas. \
\-- \
97-\`/home/deck/Old-Drive-Import/Additional-Top-Level/Project_repositories/rag_project/cics_v2/\` \
98- \
99:Contains \`audit_report.py\`, \`determinism_verifier.py\`, \`directory_builder.py\`, \`hashing.py\`, \`**manifest**\_builder.py\`, \`metadata_validator.py\`, a 5,769-byte\
&#x20;config, a metadata schema, and a two-record sample **manifest**. Transcript evidence reports a successful synthetic two-file build/audit/determinism run. [E13-\
E23] \
100- \
101-Known gaps:\
&#x20;\
&#x20;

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
