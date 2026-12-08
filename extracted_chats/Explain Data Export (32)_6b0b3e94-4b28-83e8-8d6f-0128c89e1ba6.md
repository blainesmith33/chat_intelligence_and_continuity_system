# Explain Data Export (32)

- Conversation ID: `6b0b3e94-4b28-83e8-8d6f-0128c89e1ba6`
- Exported: 2026-12-08T21:57:04.660Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The test file confirms three tests, all useful, but coverage is still narrow.

## Configuration test coverage

| Behavior | Tested? |
|---|---|
| Relative paths resolve against configuration location | Yes |
| Unknown nested configuration keys rejected | Yes |
| No hidden default configuration | Yes |
| Explicit configuration loading | Yes, through the relative-path test |
| Environment-based `CICS_CONFIG` selection | No |
| Missing required sections or fields | No |
| Invalid field types and values | No |
| Unknown top-level keys | Not explicitly |
| Processing-policy projection | No |
| Deployment changes excluded from policy identity | No |
| Processing changes alter policy identity | No |
| Writable-root containment | No |

## Important architectural finding

The existing implementation is a sound foundation, but the tests do not yet establish the full configuration contract.

I would record these as the next test requirements:

1. Verify `CICS_CONFIG` successfully selects a configuration file.
2. Verify missing sections and required fields fail closed.
3. Verify invalid types, including booleans supplied as integers, fail.
4. Verify policy projection excludes deployment-only settings.
5. Verify policy-relevant changes alter the canonical policy hash.
6. Verify configured writable paths cannot escape their authorized roots.

One correction to my earlier assessment: `processing_policy_projection()` is already implemented. The missing part is its verification and the eventual subsystem-specific policy projections—not the existence of a policy projection.

## Next step: inspect the schema/manifest contract

Configuration has enough design and implementation evidence for us to move to the next formal gate. We should now reconcile its decisions with the actual schema contracts before changing code.

Run:

```bash id="p8q6nw"
sed -n '1,240p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

We'll work through the existing contract rather than create a competing one.

## User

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
source_id \
source_format \
content_hash \
byte_length \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
media_type \
observed_name \
created_at_source \
registration_notes \
\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`source_id\` follows the content-addressed source rule in the identity contract. \
\- \`content_hash\` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in \`source_id\` derivation. \
\- \`source_format\` is a stable namespace such as \`chatgpt_export_json\`, \`chatgpt_conversation_json\`, \`markdown_transcript\`, or another formally registered fo\
rmat. \
\- \`observed_name\` may record the filename presented at registration but is not identity or location authority. \
\- \`byte_length\` is the exact registered byte count. \
&#x20;\
\### Explicit exclusions \
&#x20;\
The canonical source record does not require: \
&#x20;\
\- absolute path; \
\- machine name; \
\- mount point; \
\- import working directory; \
\- current storage URI. \
&#x20;\
Those belong in a deployment/provenance locator ledger outside the portable manifest hash. \
&#x20;\
\## 7. \`document_record_v1\` \
&#x20;\
A document record represents a logical parsed unit from a source, normally one conversation for ChatGPT data. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
document_id \
source_id \
document_type \
parser_id \
parser_version \
source_locator \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
native_document_id \
title \
created_at \
updated_at \
content_hash \
metadata \
\`\`\` \
&#x20;\
\### \`source_locator\` \
&#x20;\
\`source_locator\` is a structured source-local locator sufficient to find the logical document inside the registered source. It may contain native mapping/ob\
ject keys or source-local indices, but not an absolute filesystem path. \
&#x20;\
\### Semantics \
&#x20;\
\- \`document_id\` follows the native-ID-preferred/fallback rule already established. \
\- \`native_document_id\`, when present, preserves the provider/export identifier verbatim. \
\- parser identity/version is required because parser behavior can change normalized interpretation without altering raw source bytes. \
\- \`content_hash\`, when present, hashes the canonical normalized document representation, not the raw source file. \
&#x20;\
\## 8. \`message_record_v1\` \
&#x20;\
A message record is the normalized source unit used to preserve chat role, order, timestamps, and source traceability before chunking. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
message_id \
document_id \
source_order \
role \
content \
content_hash \
source_locator \
parser_id \
parser_version \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
native_message_id \
created_at \
author_name \
content_type \
parent_message_id \
branch_id \
metadata \
\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`source_order\` is deterministic within the normalized document view. \
\- \`role\` must use a controlled vocabulary defined by the parser/source-format contract; unknown provider-specific roles must not silently become \`user\` or \`\
assistant\`. \
\- \`content_hash\` hashes the canonical normalized message content. \
\- \`source_locator\` preserves enough source-local detail to trace the normalized message to the registered source. \
\- branch/mapping relationships may be preserved without forcing every source format into one tree model. \
&#x20;\
This schema exists specifically because the recovered chat chunker operated on flattened \`.txt\` input and did not preserve message-level roles/timestamps/sp\
ans. \
&#x20;\
\### Graph record family \
&#x20;\
ChatGPT export formats that expose conversation topology use three distinct graph record types. Graph records preserve native topology independently of norm\
alized message content. \
&#x20;\
\#### 8.1 \`conversation_graph_record_v1\` \
&#x20;\
One graph envelope exists per document whose source format exposes conversation topology. \
&#x20;\
\*\*Required fields\*\* \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This section confirms that the schema/manifest contract supersedes the earlier placeholder `corpus_metadata_v1.json` design. That is the correct refinement: source, document, and message are separate identity layers and need separate records.

It also establishes two important rules for the consolidation:

1. **Canonical ordering is identity-based or explicitly domain-sequenced**, never based on filesystem paths.
2. **Manifest hashes cover exact canonical JSONL bytes**, including deterministic field ordering and the final newline.

The schema inventory we previously found matches the twelve-record family listed here. However, the contract explicitly says existing schema files are provisional until their definitions and validators are verified.

The excerpt stops at the beginning of the graph-record requirements. Let's continue through the rest of the document rather than infer the missing contracts.

Run:

```bash
sed -n '220,380p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

We'll then have the full specification for chunks, embeddings, vectors, artifacts, entities, manifest dependencies, and acceptance criteria before assessing the actual schema files.

## User

\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`source_order\` is deterministic within the normalized document view. \
\- \`role\` must use a controlled vocabulary defined by the parser/source-format contract; unknown provider-specific roles must not silently become \`user\` or \`\
assistant\`. \
\- \`content_hash\` hashes the canonical normalized message content. \
\- \`source_locator\` preserves enough source-local detail to trace the normalized message to the registered source. \
\- branch/mapping relationships may be preserved without forcing every source format into one tree model. \
&#x20;\
This schema exists specifically because the recovered chat chunker operated on flattened \`.txt\` input and did not preserve message-level roles/timestamps/sp\
ans. \
&#x20;\
\### Graph record family \
&#x20;\
ChatGPT export formats that expose conversation topology use three distinct graph record types. Graph records preserve native topology independently of norm\
alized message content. \
&#x20;\
\#### 8.1 \`conversation_graph_record_v1\` \
&#x20;\
One graph envelope exists per document whose source format exposes conversation topology. \
&#x20;\
\*\*Required fields\*\* \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
document_id \
current_node_id \
source_locator \
parser_id \
parser_version \
\`\`\` \
&#x20;\
\*\*Optional fields\*\* \
&#x20;\
\`\`\`text \
metadata \
\`\`\` \
&#x20;\
\*\*Semantics\*\* \
&#x20;\
\- \`document_id\` identifies the containing canonical document. \
\- \`current_node_id\` identifies the current graph node, or is null when the source provides no current-node pointer. \
\- \`source_locator\` identifies the source location from which the graph was parsed. \
\- The envelope owns the current-node pointer; it does not duplicate node or edge topology. \
&#x20;\
\#### 8.2 \`graph_node_record_v1\` \
&#x20;\
One node record exists for every native graph node, including structural nodes with no associated message content. \
&#x20;\
\*\*Required fields\*\* \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
node_id \
document_id \
native_node_id \
parent_node_id \
child_node_ids \
message_id \
source_locator \
parser_id \
parser_version \
\`\`\` \
&#x20;\
\*\*Optional fields\*\* \
&#x20;\
\`\`\`text \
metadata \
\`\`\` \
&#x20;\
\*\*Semantics\*\* \
&#x20;\
\- \`node_id\` is the canonical document-scoped node identity. \
\- \`native_node_id\` preserves the native graph-node identifier. \
\- \`parent_node_id\` and \`child_node_ids\` preserve the source mapping's parent/child projection where that projection is directly available. \
\- \`message_id\` identifies the independently normalized message associated with the node, or is null for structural nodes. \
\- Parent/child fields are a projection, not a universal substitute for all graph relationships. \
\- A node may exist without a message. A message remains independently addressable. \
&#x20;\
\#### 8.3 \`graph_edge_record_v1\` \
&#x20;\
One edge record preserves each explicitly observed native relationship between graph endpoints. Edge records are separate from node records so relationships\
&#x20;can retain their own type, source locator, ordering, and resolution state. \
&#x20;\
\*\*Required fields\*\* \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
edge_id \
document_id \
relationship_type \
source_endpoint \
target_endpoint \
edge_ordinal \
source_locator \
parser_id \
parser_version \
\`\`\` \
&#x20;\
\*\*Optional fields\*\* \
&#x20;\
\`\`\`text \
native_edge_id \
metadata \
\`\`\` \
&#x20;\
Each endpoint is an object with: \
&#x20;\
\`\`\`text \
native_node_id \
node_id \
resolution_status \
candidate_node_ids \
\`\`\` \
&#x20;\
Endpoint semantics: \
&#x20;\
\- \`native_node_id\` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails. \
\- \`node_id\` is the canonical graph-node ID when resolution is unique; otherwise it is null. \
\- \`resolution_status\` is one of \`resolved\`, \`unresolved\`, or \`ambiguous\`. \
\- \`candidate_node_ids\` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints. \
\- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
\- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
\- \`edge_ordinal\` preserves deterministic source order within the containing document and is not identity. \
\- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship \
locator and ordinal when it is not. \
&#x20;\
The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats \
that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constraint\
s apply only to a declared tree projection/profile. \
&#x20;\
&#x20;\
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
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This completes the graph-record portion of the contract. It confirms that the graph model is deliberately broader than a tree and that the three graph manifests are conditional outputs.

A few important points are now settled:

1. **Messages and graph topology are independent.** A document can contain normalized messages without graph records. A graph node can exist without a message.
2. **Native relationships are authoritative.** `graph_edge_record_v1` preserves relationship types and unresolved or ambiguous endpoints. Parent/child fields are only a projection where the source directly exposes that structure.
3. **Graph validation must be layered.** General graph validation must permit cycles, multiple roots, and unresolved endpoints. Tree constraints belong only to an explicitly declared tree projection.
4. **Graph manifests are conditional.** Sources without topology do not need empty graph manifests.
5. **Ordering is not identity.** `edge_ordinal` preserves source order but does not define `edge_id`.

This is consistent with the graph validator already implemented and tested. The contract also gives us a clear basis for reviewing the actual graph schemas: they must represent structural nodes, nullable message associations, endpoint resolution states, and conditional graph output without imposing universal tree constraints.

**The supplied text ends during Section 9**, at the beginning of the manifest metadata discussion. I still need the remainder of the contract before assessing the full manifest requirements or reconciling its acceptance gates.

Please run the same command as before:

```bash
sed -n '380,520p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

## User

I'm just curious, before I run that. will what we're doing now make it easier to ingest other chats that I extract manually? or will there need to be a different ingestion method for those?

## Assistant

Yes. **What we're doing now is specifically intended to make manually extracted conversations easier to ingest, including conversations from sources other than ChatGPT.**

The important distinction is that we're building a common ingestion architecture, not a single importer that assumes every chat export has the same structure.

### How it will work

Think of ingestion as two layers:

<box border radius="lg" padding={3} gap={3}>
  <box gap={1}>
    **1. Source-specific adapters**

    Each platform or export format gets a parser that understands its native structure.
    <grid columns={2} gap={2}>
      <grid-item background="surface-secondary" radius="md" padding={2}>
        **ChatGPT**

        JSON export
      </grid-item>
      <grid-item background="surface-secondary" radius="md" padding={2}>
        **Other AI platforms**

        JSON, HTML, CSV, etc.
      </grid-item>
      <grid-item background="surface-secondary" radius="md" padding={2}>
        **Manual extracts**

        TXT, Markdown, DOCX
      </grid-item>
      <grid-item background="surface-secondary" radius="md" padding={2}>
        **Other sources**

        Custom formats and archives
      </grid-item>
    </grid>
  </box>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="xl"/>
  </box>
  <box background="rgba(22,163,74,0.08)" radius="md" padding={3} gap={1}>
    **2. Canonical CICS records**

    Sources → Documents → Messages → Optional graph records
  </box>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="xl"/>
  </box>
  <box border radius="md" padding={3} gap={1}>
    **3. Shared downstream processing**

    Manifests, provenance, identity, validation, and eventually chunking, embeddings, and retrieval.
  </box>
</box>

### Why the work we're doing matters

The schema and manifest contracts establish a common language for conversations regardless of where they originated.

For example, suppose you manually extract a conversation from another AI platform and save it as Markdown.

That parser would need to:
- Identify conversation boundaries.
- Identify speakers where possible.
- Preserve message order.
- Preserve timestamps and other metadata when available.
- Record the original file and its provenance.
- Represent missing or uncertain information honestly.
- Produce canonical CICS message records.

It would not need to recreate the original platform's entire export structure.

### Would manual extracts need a different ingestion method?

They would need a different *adapter*, but not a different ingestion architecture.

There is one important limitation: a flattened text extract cannot reliably preserve information that was never included in it. For example, if the original conversation had branching, edits, tool calls, or internal message identifiers, a plain-text extract may have lost that information.

CICS should preserve what is available without fabricating what is missing.

### The larger benefit

This is one of the most important architectural decisions we're making.

It means CICS can eventually accept:
- Complete ChatGPT exports.
- Conversations exported from other AI providers.
- Individual conversations saved manually.
- Collections of historical conversations.
- Documents containing conversations.
- Future export formats that don't exist yet.

And all of them can enter the same governed corpus without requiring separate retrieval systems or separate identity models.

**My recommendation:** Once the current contracts are finalized, we should explicitly include a manual-conversation adapter in the ingestion design. It should be a first-class supported source type, not an afterthought.

That gives CICS a path toward being a genuinely platform-independent conversation continuity system.

## User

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
content_hash \
chunker_id \
chunker_version \
chunk_policy_hash \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
source_id \
language \
section \
entity_refs \
token_count \
character_count \
metadata \
\`\`\` \
&#x20;\
\### \`source_spans\` \
&#x20;\
\`source_spans\` is an ordered, non-empty array. Each span contains: \
&#x20;\
\`\`\`text \
message_id \
start_offset \
end_offset \
\`\`\` \
&#x20;\
For non-message source formats, a future schema version may permit a typed document/source-unit span object. The v1 chat path uses message IDs. \
&#x20;\
Offsets are defined against the canonical normalized message \`content\`, not raw file byte offsets. \
&#x20;\
\### Semantics \
&#x20;\
\- \`chunk_id\` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash. \
\- \`chunk_ordinal\` is a deterministic position inside one document build and is not identity. \
\- \`content\` is canonical retrieval/embedding text for the chunk. \
\- \`section\`, \`language\`, and \`entity_refs\` are descriptive/classification metadata and may not replace source provenance. \
&#x20;\
\### Historical correction \
&#x20;\
The recovered R2 filename format: \
&#x20;\
\`\`\`text \
\<stem>\_\_\<sourceid>\_\_\<language>\_chunk\_\<index>.txt \
\`\`\` \
&#x20;\
is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative. \
&#x20;\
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
schema_id \
schema_version \
embedding_build_id \
row_index \
chunk_id \
vector_dimension \
vector_dtype \
model_id \
embedding_policy_hash \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
model_revision \
vector_content_hash \
metadata \
\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`row_index\` is zero-based and unique within one embedding build. \
\- \`chunk_id\` is the canonical identity of the exact chunk represented by that row. \
\- \`vector_dimension\` and \`vector_dtype\` must agree with the physical matrix. \
\- \`model_id\` is the canonical model identifier; \`model_revision\` is required when the model provider exposes a revision necessary for reproducibility. \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This section establishes the handoff from normalized conversations to chunking and embedding. It also clarifies an important point for the manual-ingestion question: **different source adapters converge before chunking, so manually extracted conversations can use the same downstream pipeline.**

Several contract decisions are now explicit.

### 1. Manifest lineage

Every derived manifest must identify its exact upstream inputs by manifest identity/hash.

The graph dependencies are deliberately specific:

- Conversation graphs depend on the document manifest.
- Graph nodes depend on document and conversation-graph manifests.
- Graph edges depend on document, conversation-graph, and graph-node manifests.
- Node-to-message references resolve against the message manifest.

This gives us traceable lineage rather than relying on whichever files happen to be present in a directory.

### 2. Canonical chunk records

The chunk record is the formal boundary between normalized source content and embedding generation.

Important decisions:

- A chunk references its document and ordered message spans.
- Offsets refer to normalized message content, not raw file bytes.
- Chunk identity incorporates source spans, content hash, chunker version, and chunk-policy hash.
- `chunk_ordinal` is ordering information, not identity.
- JSONL records are authoritative; filenames are merely operator conveniences.

That last point is particularly important for portability and reproducibility.

### 3. Embedding identity

The embedding manifest binds each physical vector row to a canonical `chunk_id`.

This prevents a potentially serious class of errors: an embedding array can no longer be treated as meaningful merely because its row count matches a chunk directory. Each row must identify the exact chunk it represents.

### 4. What this means for manual imports

A manually extracted Markdown conversation could follow this path:

`Markdown file → source registration → document record → message records → message manifest → chunk records`

It does not need graph records unless the extracted source actually preserves graph topology.

It also does not need its own chunking or embedding implementation.

---

**One architectural issue to keep in view:** the contract now describes both JSONL manifest files and companion metadata records. We need to verify that the actual schemas and serialization rules distinguish the manifest's record schema from the manifest metadata schema consistently. That distinction affects validation, hashing, and reproducibility.

The supplied text ends during the embedding-manifest semantics. We still need the remaining sections, especially vector payload, artifact lifecycle, entity registry, and the acceptance/promotion rules.

Please continue with:

```bash
sed -n '520,680p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

## User

so then this will make it better, even for the Engineering RAG Corpus?

## Assistant

Yes. In fact, the CICS work should make the Engineering RAG Corpus substantially more reliable, provided we preserve the separation between the two systems.

The key distinction is:

- **CICS governs source identity, provenance, normalization, manifests, and continuity.**
- **The Engineering RAG Corpus governs its engineering-specific knowledge, classification, retrieval, and authority rules.**

### Where CICS improves the Engineering RAG Corpus

| Capability | Benefit to Engineering RAG |
|---|---|
| Source identity | Recognizes the same source regardless of where it is stored. |
| Document identity | Distinguishes logical documents from physical files. |
| Content hashing | Detects changes and supports integrity checks. |
| Provenance | Traces retrieved knowledge back to its original source. |
| Canonical manifests | Makes ingestion reproducible and auditable. |
| Chunk identity | Allows stable references to specific content passages. |
| Embedding manifests | Prevents vectors from becoming detached from their source chunks. |
| Entity references | Provides a foundation for consistent engineering terminology and relationships. |

### An important distinction: engineering knowledge is not ordinary conversation data

Consider an engineering document containing:

- Equipment specifications.
- Maintenance procedures.
- Troubleshooting instructions.
- Safety requirements.
- Revision histories.
- Manufacturer documentation.

CICS can provide the common ingestion and identity infrastructure, but Engineering RAG still needs domain-specific rules.

For example, two documents might describe the same piece of equipment, but one is an obsolete manual and the other is the current manufacturer's revision.

CICS can establish their identities, provenance, and relationships. Engineering RAG must determine which source is authoritative for a particular retrieval question.

We should not let generic ingestion logic make those authority decisions.

### The architecture I would aim for

<box border radius="lg" padding={3} gap={2}>
  <box background="rgba(22,163,74,0.08)" radius="md" padding={3} align="center">
    **CICS — Shared infrastructure**

    <text color="secondary" size="xs">Identity · Provenance · Validation · Manifests · Source normalization</text>
  </box>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="xl"/>
  </box>
  <grid columns={2} gap={2}>
    <grid-item border radius="md" padding={2} gap={1}>
      **Engineering RAG**

      <text size="xs" color="secondary">Engineering taxonomy, authority, terminology, retrieval policy</text>
    </grid-item>
    <grid-item border radius="md" padding={2} gap={1}>
      **Conversation RAG**

      <text size="xs" color="secondary">Conversation continuity, context, relationships, historical knowledge</text>
    </grid-item>
  </grid>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="xl"/>
  </box>
  <box background="surface-secondary" radius="md" padding={3} align="center">
    **Shared or independently configured retrieval infrastructure**

    <text color="secondary" size="xs">Separate corpus boundaries, policies, indexes, and permissions where required</text>
  </box>
</box>

### My recommendation

Don't make Engineering RAG dependent on CICS-specific conversation assumptions. Instead, make CICS's foundational contracts generic enough to support both.

That means the canonical source/document model, manifest lineage, content hashing, and provenance mechanisms should work for engineering documents just as well as chat exports.

**The payoff is bigger than improving two individual projects:** you establish one governed ingestion foundation that can support multiple specialized knowledge systems without duplicating their most difficult infrastructure.

And importantly, this doesn't mean we should start changing Engineering RAG now. Finish CICS consolidation first, then assess exactly which shared components Engineering RAG can adopt.

## User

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
&#x20;\
The vector payload is the contract shared by loader and retrieval. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
chunk_id \
document_id \
chunk_manifest_id \
embedding_build_id \
content_hash \
\`\`\` \
&#x20;\
\### Required retrieval material \
&#x20;\
At least one of the following must be present according to deployment policy: \
&#x20;\
\`\`\`text \
text \
content_ref \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
source_id \
message_ids \
section \
language \
entity_refs \
chunk_ordinal \
metadata \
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
schema_version \
artifact_id \
status \
content_hash \
created_at_utc \
created_by \
current_revision \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
filename \
media_type \
staging_locator \
committed_locator \
source_evidence_refs \
notes \
\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`artifact_id\` is assigned once at staging and never changes through state transitions. \
\- \`content_hash\` describes the current governed content revision. \
\- \`current_revision\` starts at 1 and increments only under an explicit revision operation defined by a future artifact service contract. \
\- filesystem locators are deployment attributes and are not identity. \
\- state must be one of the artifact lifecycle states approved by the consolidated state machine. \
&#x20;\
\## 17. \`artifact_event_v1\` \
&#x20;\
Artifact audit history is append-only and separate from mutable current-state metadata. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
event_id \
artifact_id \
event_type \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This completes several major parts of the contract, and there are some particularly important safeguards here.

### 1. Embedding completion is now rigorously defined

The contract explicitly rejects treating a correctly shaped `.npy` file as proof of a successful embedding run.

Completion requires agreement across three things:

- The embedding manifest.
- The referenced chunk manifest.
- The physical embedding matrix.

It also requires contiguous, unique row indexes and unique chunk references.

This is important for recovery. If an embedding job stops halfway through, CICS can distinguish an incomplete build from a valid one rather than accidentally treating partial output as usable.

### 2. Vector identity is separated from storage identity

The `vector_payload_v1` contract resolves an important historical R2 defect.

The canonical `chunk_id` is always a string CICS identity. The vector database's internal point ID is merely a storage locator.

That means:
- Qdrant can be replaced without changing canonical chunk identities.
- Retrieval doesn't depend on filesystem ordering.
- The same payload contract can be used by both ingestion and retrieval.
- Content can be resolved through embedded text or a portable reference.

This is a meaningful step toward making the retrieval infrastructure replaceable.

### 3. Vector builds become independently auditable

The portable vector build receipt is another good design decision.

It records which chunk and embedding builds produced a collection without making the physical database instance part of canonical data identity.

This allows us to distinguish the logical dataset from its particular deployment.

### 4. Artifact governance has a clear identity boundary

The artifact contract establishes that an artifact receives its identity when staged and retains that identity through its lifecycle.

Its content hash can change with an authorized revision; its artifact ID does not.

The separation between mutable current-state metadata and append-only audit events is also important. It prevents the current state from becoming the only surviving evidence of what happened.

---

### What remains to review

We're now at Section 17, `artifact_event_v1`. The remaining material should establish the event model, entity registry, validation rules, and implementation promotion criteria.

One issue I'll specifically check when we finish: whether the existing schema files actually enforce the completion and cross-manifest integrity rules described here. JSON Schema alone cannot enforce every one of these relationships; some require semantic validation across records and physical files.

Please continue with:

```bash id="n6k3v2"
sed -n '680,840p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

## User

event_type \
occurred_at_utc \
actor \
from_status \
to_status \
content_hash \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
reason \
revision \
previous_content_hash \
source_evidence_refs \
operation_metadata \
\`\`\` \
&#x20;\
\### Event types \
&#x20;\
The initial vocabulary includes: \
&#x20;\
\`\`\`text \
STAGED \
APPROVED \
REJECTED \
PROMOTED \
CONTENT_REVISED \
DELETED_FROM_STAGING \
DELETED_FROM_COMMITTED \
PURGED \
\`\`\` \
&#x20;\
The exact legal state transitions remain governed by the artifact state machine; the event vocabulary records what happened. \
&#x20;\
Destructive operations must produce an audit event before/atomically with the destructive mutation according to the implementation contract. A purge must no\
t erase its own audit history. \
&#x20;\
\## 18. Artifact event log \
&#x20;\
Canonical artifact governance maintains an append-only logical event stream keyed by \`artifact_id\`. \
&#x20;\
The physical storage format may initially be JSONL, SQLite, or another transactional store, but export/rebuild must produce canonical event records conformi\
ng to \`artifact_event_v1\`. \
&#x20;\
The current-state metadata record must be reconcilable from event history. Divergence between current metadata and event history is an integrity failure, no\
t something reporting code silently ignores. \
&#x20;\
\## 19. \`entity_v1\` \
&#x20;\
The recovered R2 entity schema is retained conceptually but tightened around immutable identity and evidence authority. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
entity_id \
entity_type \
canonical_name \
authority_level \
status \
evidence_refs \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
aliases \
parent_entity_id \
related_entity_ids \
notes \
policy_refs \
\`\`\` \
&#x20;\
\### Identity rule \
&#x20;\
\`entity_id\` is explicitly governed and immutable. It is not generated at runtime from \`canonical_name\`. \
&#x20;\
\### Authority levels \
&#x20;\
Initial authority vocabulary: \
&#x20;\
\`\`\`text \
authoritative \
supporting \
inferred \
\`\`\` \
&#x20;\
\### Evidence references \
&#x20;\
Every authoritative or supporting entity record must identify the evidence/policy basis through typed references using canonical CICS IDs or governed reposi\
tory/project references. \
&#x20;\
A minimum evidence-ref shape is: \
&#x20;\
\`\`\`text \
ref_type \
ref \
role \
\`\`\` \
&#x20;\
Examples of \`ref_type\` may include: \
&#x20;\
\`\`\`text \
source_id \
document_id \
chunk_id \
repository \
folder_policy \
project_index \
charter \
manual_decision \
\`\`\` \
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
Canonical policy therefore distinguishes: \
&#x20;\
\- structural identity/provenance fields defined in schemas; \
\- corpus-specific classification vocabularies defined by versioned processing policy. \
&#x20;\
A chunk/source/document schema may contain values such as \`section\` or \`language\`, but validation against a particular allowed vocabulary belongs to the sel\
ected corpus policy version unless the vocabulary is truly universal. \
&#x20;\
This prevents the 28-section engineering taxonomy from becoming a permanent hard-coded requirement for chat corpora or future source types. \
&#x20;\
\## 22. Content location and runtime locator records \
&#x20;\
Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live. \
&#x20;\
CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, for \
example: \
&#x20;\
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This section resolves three important architectural boundaries.

### 1. Artifact history must be independently recoverable

The artifact event log is append-only, and current-state metadata must be reconcilable from that history.

Two particularly important requirements:

- Destructive operations must record their audit event before or atomically with the mutation.
- Purging an artifact must never purge its own audit history.

This prevents the governance system from losing evidence of its own actions.

### 2. Entity authority is explicitly governed

The entity registry now has a clear distinction between identity and evidence.

| Authority | Meaning |
|---|---|
| `authoritative` | Explicitly established through governed evidence or policy |
| `supporting` | Backed by evidence but not independently authoritative |
| `inferred` | A candidate derived from patterns, mentions, or heuristics |

This is particularly relevant to Engineering RAG.

A frequently mentioned component, manufacturer, or project should not automatically become an authoritative entity. Automated extraction can propose candidates, but authority requires governed evidence.

The immutable `entity_id` also means renaming an entity or adding aliases does not break references to it.

### 3. Engineering taxonomy stays separate from CICS

This is one of the strongest decisions in the contract.

CICS defines structural identity and provenance. Individual corpora define their own classification vocabularies through versioned policies.

That means Engineering RAG can retain its engineering-specific taxonomy without forcing those categories onto conversation archives or other future corpora.

It also means a manually imported conversation doesn't need to pretend it belongs to an engineering classification system.

### 4. Physical storage is not canonical identity

Section 22 begins the runtime locator model. This is important because portable manifests should remain valid when files move between drives, machines, or storage backends.

We now have a consistent separation:

- Canonical IDs identify things.
- Manifests describe governed records and lineage.
- Runtime locators tell software where the actual bytes currently reside.

**That separation is foundational to making CICS portable.**

The supplied text ends partway through Section 22. We still need the locator details and the remaining acceptance/promotion rules.

Please continue:

```bash id="m2r8q4"
sed -n '840,1000p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

## User

\
\`\`\`text \
source_id -> /mounted/archive/file.json \
chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl \
embedding_build_id -> /runtime/builds/.../embeddings.npy \
artifact_id -> configured staging/committed path \
\`\`\` \
&#x20;\
Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity. \
&#x20;\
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
&#x20;\
The following are canonical portable records or receipts and may be preserved when appropriate: \
&#x20;\
\- source/document/message/chunk manifests; \
\- manifest metadata/receipts; \
\- entity registry and policy; \
\- artifact metadata/event exports; \
\- safe schemas; \
\- build receipts containing no secrets or machine-private information. \
&#x20;\
The following remain runtime/generated state and are not automatically committed to the source repository: \
&#x20;\
\- raw private chat exports; \
\- generated chunk payload directories when the manifest can reproduce/reference them; \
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
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This is a significant section. It brings the architecture together and, importantly, gives us concrete acceptance criteria rather than just design principles.

### 1. Runtime locators complete the portability model

The distinction is now explicit:

- A canonical `source_id` identifies the source.
- A runtime locator identifies where its bytes currently reside.
- Moving the source changes the locator, not its identity.

The same principle applies to chunks, embeddings, and governed artifacts.

This is what will let CICS work across your internal NVMe, external storage, and potentially another machine without rebuilding identities just because storage locations change.

### 2. The manifest dependency graph is the ingestion backbone

<box border radius="lg" padding={3} gap={2}>
  <box background="surface-secondary" radius="md" padding={2} align="center">
    **Registered source bytes**
  </box>
  <box align="center"><icon name="arrow-down" color="secondary"/></box>
  <box background="surface-secondary" radius="md" padding={2} align="center">
    **Sources → Documents**
  </box>
  <box align="center"><icon name="arrow-down" color="secondary"/></box>
  <grid columns={2} gap={2}>
    <grid-item border radius="md" padding={2} align="center">
      **Messages**
    </grid-item>
    <grid-item border radius="md" padding={2} align="center">
      **Conversation graphs**

      <text color="secondary" size="xs">Conditional</text>
    </grid-item>
  </grid>
  <box align="center"><icon name="arrow-down" color="secondary"/></box>
  <box background="surface-secondary" radius="md" padding={2} align="center">
    **Canonical chunks**
  </box>
  <box align="center"><icon name="arrow-down" color="secondary"/></box>
  <box background="surface-secondary" radius="md" padding={2} align="center">
    **Embeddings**
  </box>
  <box align="center"><icon name="arrow-down" color="secondary"/></box>
  <box background="surface-secondary" radius="md" padding={2} align="center">
    **Vector payloads and retrieval**
  </box>
</box>

The critical rule is that every stage consumes explicit upstream manifests. It cannot independently scan a directory and assume that the resulting files represent the same dataset.

That eliminates an entire category of synchronization and reproducibility problems.

### 3. Rebuild semantics protect identity

The contract distinguishes changes that should produce new logical identities from changes that should not.

| Change | New logical identity? |
|---|---|
| Source bytes change | Yes |
| Parser/canonicalization changes | Potentially |
| Chunking policy changes | New chunk identity |
| Embedding model changes | New embedding build |
| File moves to another drive | No |
| Qdrant host changes | No |
| Checkpoint/log location changes | No |

This is essential for preserving continuity across rebuilds.

### 4. Validation is more comprehensive than schema checking

Section 25 defines four separate validation layers:

1. Structural — Does each record conform to its schema?
2. Referential — Do its referenced records actually exist and belong together?
3. Sequence — Are ordering and indexes deterministic and valid?
4. Integrity — Do hashes, manifests, and physical artifacts agree?

This confirms an important implementation requirement: JSON Schema validation alone is insufficient. We need semantic validators that operate across manifests and physical artifacts.

It also explicitly preserves the distinction between general graph validity and strict mapping-tree validity.

### 5. Donor promotion is now governed by evidence

The contract doesn't simply say to reuse R3. It defines what must change before its manifest builder can be promoted.

That is the correct approach for all recovered components: preserve useful algorithms, but do not inherit historical assumptions that conflict with CICS contracts.

---

## Where we stand

We've now reviewed Sections 1–27 of the schema and manifest contract, with the beginning of Section 27 visible.

The remaining sections are especially important because they should settle donor promotion, acceptance gates, and implementation sequencing.

Please continue with:

```bash
sed -n '1000,1160p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

One broader observation: this contract is establishing something useful beyond chat ingestion. It is defining a reproducible data pipeline in which every derived object can be traced to its original evidence and the exact policies that produced it. That is equally valuable to Engineering RAG.

## User

\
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
&#x20;\
Rewrite its interface against \`vector_payload_v1\`; it consumes \`chunk_id\` directly and never treats it as a list index. \
&#x20;\
\### R1 artifact lifecycle \
&#x20;\
Preserve state-machine behavior, but current metadata uses \`artifact_metadata_v1\` and all state/destructive operations emit \`artifact_event_v1\`. \
&#x20;\
\### R2 registry builder \
&#x20;\
Retain the explicit-authority direction but emit \`entity_v1\` records from declarative policy/evidence with immutable declared IDs. \
&#x20;\
\## 28. Proposed schema-to-source mapping \
&#x20;\
When source promotion begins, schema ownership maps to modules as follows: \
&#x20;\
\`\`\`text \
schemas/source_record_v1.json \
schemas/document_record_v1.json \
schemas/message_record_v1.json \
schemas/conversation_graph_record_v1.json \
schemas/graph_node_record_v1.json \
schemas/graph_edge_record_v1.json \
&#x20;   -> src/cics/corpus/manifest.py + validation.py \
&#x20;      src/cics/graph/validation.py \
&#x20;\
schemas/chunk_record_v1.json \
&#x20;   -> src/cics/corpus/chat_chunking.py + manifest.py \
&#x20;\
schemas/embedding_manifest_record_v1.json \
&#x20;   -> src/cics/embeddings/generator.py + manifest.py \
&#x20;\
schemas/vector_payload_v1.json \
&#x20;   -> src/cics/vector/interface.py + qdrant_store.py \
&#x20;      src/cics/retrieval/query.py \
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
No missing feature should be invented merely to make the promoted donor code appear complete. After salvageable donor implementation is consolidated and tes\
ted, remaining gaps are reassessed as actual rebuild work. \
&#x20;\
The repository already contains a limited canonical \`src/\` foundation, including provenance identity and graph-tree validation. This document does not autho\
rize wholesale donor promotion; each additional donor component remains gated by the dependency order and acceptance criteria above.(**deck@ExosSteamDeck chat**\
**\_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

We've now reached the end of the schema and manifest contract. This is enough to move from architectural review into implementation reconciliation.

There are two important findings.

## 1. Controlled source promotion is now authorized

Section 30 explicitly establishes that the identity/configuration and schema/manifest contracts provide sufficient design authority to begin controlled promotion of KEEP/ADAPT donor components.

The required order is:

1. Configuration and provenance.
2. Schemas and validation infrastructure.
3. R3 corpus-control foundation.
4. R1 artifact lifecycle.
5. R2 chat chunking.
6. R2 embeddings.
7. R2 vector/retrieval.
8. R2 registry.

This does not authorize wholesale donor copying. Each component must conform to the contracts and pass its acceptance criteria.

It also means we should not create all the proposed modules at once or start implementing downstream processing prematurely.

## 2. The contract contains outdated implementation status

Section 29 says the graph validator only supports strict tree validation and that graph-edge validation remains unimplemented.

That is no longer accurate.

Our current implementation already separates:

- `validate_conversation_graph()` — general graph envelope and node/message validation.
- `validate_graph_edges()` — edge identity, endpoint resolution, and relationship validation.
- `validate_mapping_tree_projection()` — strict tree-specific validation.

The implementation was tested with 64 passing tests and pushed in commit `87ccae7`.

We need to update that status rather than allowing outdated documentation to misrepresent the repository.

There is also a documentation reconciliation task: the canonical source tree design previously described a gate that kept `src/` absent until contracts were resolved. Section 30 now authorizes controlled promotion. The two documents need to agree.

## What I recommend next

Before promoting R3 or any other donor code, inspect the actual twelve schema files against the completed contract.

We should start with the foundational records:

- `source_record_v1.json`
- `document_record_v1.json`
- `message_record_v1.json`

Those establish the identity and provenance structure that every subsequent stage depends on.

**Next command:**

```bash
for f in schemas/source_record_v1.json schemas/document_record_v1.json schemas/message_record_v1.json; do
  printf '\n========== %s ==========\n' "$f"
  cat "$f"
done
```

No code changes yet. First we establish whether the existing schemas actually implement the contract.

## User

\========== schemas/source_record_v1.json ========== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Source Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.source_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "source_format": {"type": "string", "minLength": 1}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "byte_length": {"type": "integer", "minimum": 0}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "observed_name": {"type": "string", "minLength": 1}, \
&#x20;   "created_at_source": {"type": "string", "format": "date-time"}, \
&#x20;   "registration_notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "source_id", "source_format", "content_hash", "byte_length"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\========== schemas/document_record_v1.json ========== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Document Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.document_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "document_type": {"type": "string", "minLength": 1}, \
&#x20;   "parser_id": {"type": "string", "minLength": 1}, \
&#x20;   "parser_version": {"type": "string", "minLength": 1}, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": {"type": "string", "minLength": 1}, \
&#x20;       "value": {"type": "string", "minLength": 1} \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "native_document_id": {"type": "string", "minLength": 1}, \
&#x20;   "title": {"type": "string"}, \
&#x20;   "created_at": {"type": "string", "format": "date-time"}, \
&#x20;   "updated_at": {"type": "string", "format": "date-time"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "document_id", "source_id", "document_type", "parser_id", "parser_version", "source_locator"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\========== schemas/message_record_v1.json ========== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Message Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.message_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "source_order": {"type": "integer", "minimum": 0}, \
&#x20;   "role": {"type": "string", "minLength": 1}, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": {"type": "string", "minLength": 1}, \
&#x20;       "value": {"type": "string", "minLength": 1} \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "parser_id": {"type": "string", "minLength": 1}, \
&#x20;   "parser_version": {"type": "string", "minLength": 1}, \
&#x20;   "native_message_id": {"type": "string", "minLength": 1}, \
&#x20;   "created_at": {"type": "string", "format": "date-time"}, \
&#x20;   "author_name": {"type": "string"}, \
&#x20;   "content_type": {"type": "string", "minLength": 1}, \
&#x20;   "parent_message_id": {"type": ["string", "null"], "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;   "branch_id": {"type": ["string", "null"]}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "message_id", "document_id", "source_order", "role", "content", "content_hash", "source_locator", "parser_id",\
&#x20;"parser_version"], \
&#x20; "additionalProperties": false \
} \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

These three schemas are a reasonably strong starting point. They implement most of the foundational record structures described in Sections 1–7, but they are not yet sufficient to declare the contract fully enforced.

I see several things worth distinguishing.

## 1. What is already correct

| Requirement | Assessment |
|---|---|
| Explicit schema identity/version | Present in all three |
| Namespaced canonical IDs | Present |
| Content hashes separate from IDs | Present |
| No required absolute filesystem paths | Correct |
| Source-local locators | Present |
| Explicit parser identity/version | Present for documents and messages |
| Deterministic message ordering field | Present |
| Nullable parent message reference | Present |
| Strict top-level properties | Present |

The separation between source, document, and message records is correct. In particular, the document references its source, while messages reference their document. That gives us the intended provenance chain.

## 2. Issues to resolve

**A. Timestamp format enforcement**

The schemas declare `format: date-time`, but JSON Schema validators do not necessarily enforce formats unless configured with a format checker.

Our validation infrastructure must explicitly enforce RFC 3339 date-time validation.

**B. Message role vocabulary**

The message schema currently accepts any nonempty string.

That is not necessarily wrong: the contract says the vocabulary belongs to the parser/source-format contract. But we need a defined mechanism for validating those roles. Unknown provider roles must be preserved or explicitly classified as unknown, not silently mapped to user or assistant.

**C. Metadata extensions**

Both document and message metadata permit arbitrary properties.

That may be intentional because source formats differ, but we need to ensure extensions cannot undermine canonical identity, provenance, or portable serialization.

**D. Cross-record integrity**

These schemas cannot independently verify that:

- A document's `source_id` exists.
- A message's `document_id` exists.
- A message's content hash matches its canonical content.
- Message `source_order` is unique and deterministic within its document.

Those belong in semantic validation, as Section 25 specifies.

**E. Identity derivation**

The schemas validate ID shapes, but cannot enforce how IDs are calculated. The provenance implementation must enforce the identity contract, including BLAKE3 derivation and canonicalization rules.

## 3. Current assessment

<badge color="success">Foundational structure present</badge>

<badge color="warning">Semantic enforcement not yet established</badge>

I would not rewrite these schemas yet. We should inspect the graph schemas next, because they are particularly important to the distinction between normalized messages and preserved conversation topology.

**Next command:**

```bash
for f in schemas/conversation_graph_record_v1.json schemas/graph_node_record_v1.json schemas/graph_edge_record_v1.json; do
  printf '\n========== %s ==========\n' "$f"
  cat "$f"
done
```

We'll compare those directly against the graph contract and the validator already in the repository.
