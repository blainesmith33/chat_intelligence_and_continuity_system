# Explain Data Export (73)

- Conversation ID: `6b0c7b98-3e94-83e8-bb6c-f4943ae2a0f6`
- Exported: 2026-12-08T22:06:00.840Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The identity and configuration contracts are clear.

### Decisions we can lock in

- **Chunk ID:** retain the existing `chunk_id()` implementation. It already binds document identity, ordered source spans, content hash, chunker identity/version, and policy hash.
- **Policy hash:** derive it from a canonical projection of every setting that can change chunk output. The current projection is incomplete because it contains only chunker ID and version.
- **Chunk manifest:** keep it separate from the six intake manifest families. Do not extend `manifest_id()` blindly; its current contract is specifically for intake manifests.
- **Embedding boundary:** the embedding build already accepts the chunk manifest hash as an input. That gives us the correct downstream handoff without involving embeddings now.

### Proposed initial chunking policy

| Setting | Initial value |
|---|---:|
| Strategy | Hybrid turn windows |
| Target size | 1,200 characters |
| Overlap target | 200 characters |
| Measurement | Unicode code points |
| Oversized turn | Split at message boundaries within content |
| Source offsets | Start-inclusive, end-exclusive |
| Branch selection | Active graph path only |
| Roles | User and assistant |
| Ordering | Root-to-current graph path |

These are proposed defaults, not yet implemented or frozen.

### One remaining contract question

Before modifying configuration, I want to inspect the existing corpus manifest metadata and reconstruction identity contract for the specialized chunk-manifest identity rule. That determines its ID prefix and exact identity projection.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '\n=== MANIFEST METADATA SCHEMA ===\n' && cat schemas/manifest_metadata_v1.json && printf '\n=== CHUNK MANIFEST CONTRACT REFERENCES ===\n' && grep -n -i -A35 -B12 -E 'chunk manifest|chunk_manifest|specialized.*identit|chunk.*manifest.*identit' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

After that, we can settle the manifest contract and implement the chunker without changing the existing intake-manifest behavior.

## User

=== MANIFEST METADATA SCHEMA ===
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "cics.manifest_metadata.v1",
  "title": "CICS Manifest Metadata v1",
  "type": "object",
  "properties": {
    "manifest_id": {
      "type": "string",
      "pattern": "^mft_[a-f0-9]{64}$"
    },
    "manifest_schema_id": {
      "type": "string",
      "minLength": 1
    },
    "manifest_version": {
      "type": "string",
      "minLength": 1
    },
    "record_schema_id": {
      "type": "string",
      "minLength": 1
    },
    "record_count": {
      "type": "integer",
      "minimum": 0
    },
    "manifest_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "created_at_utc": {
      "type": "string",
      "format": "date-time"
    },
    "producer_id": {
      "type": "string",
      "minLength": 1
    },
    "producer_version": {
      "type": "string",
      "minLength": 1
    },
    "input_manifest_refs": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "manifest_family": {
            "type": "string",
            "minLength": 1
          },
          "manifest_id": {
            "type": "string",
            "pattern": "^mft_[a-f0-9]{64}$"
          },
          "manifest_hash": {
            "type": "string",
            "pattern": "^[a-f0-9]{64}$"
          }
        },
        "required": [
          "manifest_family",
          "manifest_id",
          "manifest_hash"
        ],
        "additionalProperties": false
      },
      "uniqueItems": true
    },
    "policy_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    }
  },
  "required": [
    "manifest_id",
    "manifest_schema_id",
    "manifest_version",
    "record_schema_id",
    "record_count",
    "manifest_hash",
    "created_at_utc",
    "producer_id",
    "producer_version",
    "input_manifest_refs",
    "policy_hash"
  ],
  "additionalProperties": false
}

=== CHUNK MANIFEST CONTRACT REFERENCES ===
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-62-### Manifest identity
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-63-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-64-The six canonical intake manifest families use the `mft_` namespace: sources, documents, messages, conversation graphs, graph nodes, and graph edges.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-65-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-66-The `manifest_hash` is the BLAKE3 hash of the exact canonical JSONL bytes.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-67-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-68-The `manifest_id` is deterministically derived from the manifest schema ID and version, record schema ID, manifest hash, ordered upstream manifest references, and policy hash. Its full identifier uses the `mft_` prefix.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-69-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-70-Each upstream reference contains `manifest_family`, `manifest_id`, and `manifest_hash`. References are ordered deterministically by family, manifest ID, and hash. The source manifest has no upstream references; each derived intake manifest identifies its exact upstream manifests.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-71-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-72-Creation timestamps, producer identity and version, filesystem locations, and deployment-specific observations are excluded from the identity.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-73-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:74:This intake-manifest identity rule does not replace specialized chunk, embedding, or vector build identities.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-75-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-76-The exact encoded length is an implementation detail, but canonical IDs must not be shortened so aggressively that collision handling becomes a practical concern. The recovered R2 ten-hex source token is therefore not sufficient as the canonical identifier.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-77-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-78-## 4. Source identity
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-79-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-80-A **registered source** is the immutable input object supplied to CICS, such as a raw exported conversation file or another registered evidence file.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-81-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-82-### Canonical rule
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-83-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-84-`source_id` is content-addressed from the exact registered source bytes plus an explicit source-format namespace.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-85-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-86-Conceptually:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-87-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-88-```text
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-89-source_id = BLAKE3(source_format + NUL + exact_source_bytes)
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-90-```
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-91-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-92-Properties:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-93-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-94-- moving or renaming the source does not change `source_id`;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-95-- two byte-identical copies of the same source format resolve to the same source identity;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-96-- modifying any source byte produces a different identity;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-97-- source format is included so equal byte strings under materially different input contracts do not silently collapse.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-98-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-99-Observed filename, absolute path, machine, mount point, import time, and storage URI are provenance fields, not identity inputs.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-100-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-101-## 5. Document / conversation identity
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-102-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-103-A **document** is the logical unit parsed from a registered source. For ChatGPT exports this normally means a conversation.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-104-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-105-### Preferred rule
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-106-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-107-When the source format contains a stable native object ID, canonical `document_id` is derived from:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-108-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-109-```text
--
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-207-    + chunk_policy_hash
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-208-)
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-209-```
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-210-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-211-Consequences:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-212-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-213-- moving chunk files does not change identity;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-214-- filesystem enumeration order does not change identity;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-215-- changing segmentation policy intentionally creates new chunk identities;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-216-- identical text copied from two different source locations does not silently collapse into one provenance object;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-217-- vector-store point IDs and embedding row numbers are not chunk identity.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-218-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:219:The canonical chunk manifest, not a directory scan, defines processing order.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-220-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-221-## 8. Embedding build identity
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-222-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-223-Individual vectors are addressed by canonical `chunk_id`; they do not need a second logical identifier merely because they occupy an array row.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-224-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-225-An **embedding build/manifest** does require a durable ID.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-226-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-227-Canonical `embedding_build_id` is derived from:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-228-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-229-- canonical chunk-manifest hash/ID;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-230-- embedding model identity;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-231-- model revision when available;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-232-- vector dimension;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-233-- canonical embedding-policy hash;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-234-- implementation/contract version where it affects output semantics.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-235-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-236-Runtime choices that do not affect semantic output, such as a temporary checkpoint path or log path, must not enter the build identity.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-237-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-238-Each embedding-manifest row must explicitly contain its `chunk_id` and embedding row index. The row index is an operational locator only.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-239-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-240-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-241-## 9. Vector payload identity
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-242-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-243-Qdrant or another vector store may use implementation-specific point IDs, but canonical identity resides in the payload.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-244-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-245-Every canonical vector payload must include at minimum:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-246-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-247-- `chunk_id`;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-248-- `document_id`;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-249-- chunk-manifest/build reference;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-250-- embedding-build reference;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-251-- source/provenance reference sufficient for retrieval reconstruction;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-252-- text or an immutable text/content reference according to the final payload schema.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-253-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-254-Absolute local `chunk_path` must not be required to resolve a result.
--
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-443-Retain BLAKE3 content/config/manifest hashing concepts. Reject path-derived `doc_id` as canonical identity. Path normalization remains a filesystem utility, not the identity algorithm.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-444-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-445-### R3 `manifest_builder.py`
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-446-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-447-Manifest rows will use portable IDs and canonical record ordering rather than normalized absolute path as identity/order authority.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-448-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-449-### R2 `chunk_chat_corpus.py`
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-450-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-451-Its relative-path ten-hex source token is historical traceability only. Canonical chunk IDs come from registered source/document/span/content/policy identity.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-452-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-453-### R2 `create_embeddings.py`
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-454-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:455:The generator must consume an authoritative chunk manifest and produce an embedding manifest. Sorted filesystem enumeration is not the row contract.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-456-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-457-### R2 Qdrant loader/query
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-458-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-459-Both must consume the same vector-payload contract and canonical `chunk_id`; neither may remap results by re-sorting local chunk files.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-460-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-461-### R1 artifact lifecycle
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-462-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-463-Artifact paths become configured bounded locations; `artifact_id` is independent of staging/committed path. Content hash and audit events are separate metadata.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-464-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-465-### R2 registry builder
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-466-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-467-Entity IDs become explicitly governed immutable registry keys rather than display-name slugs generated at runtime.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-468-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-469-## 21. Decisions intentionally deferred
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-470-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-471-This contract does **not** yet decide:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-472-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-473-- exact JSON Schema fields for chunk, artifact, entity, vector, or corpus records;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-474-- the final ChatGPT JSON parser or importer implementation;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-475-- exact message-span representation for every supported source format;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-476-- whether generated chunks are stored as JSONL only, files plus manifest, or another representation;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-477-- exact embedding-manifest file format;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-478-- Qdrant collection migration procedure;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-479-- artifact audit-event schema;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-480-- registry authority-file format.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-481-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-482-Those decisions belong to the next schema/manifest consolidation gate.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-483-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-484-## 22. Acceptance gate
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-485-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-486-Portable identity and configuration are considered consolidated when subsequent canonical schemas and component promotions obey all of the following:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-487-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-488-- no durable ID is based solely on an absolute machine path;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-489-- source/document/chunk identity survives path moves;
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-490-- content hashes are distinct from logical identity where lifecycle semantics require it;
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-7-This document resolves the cross-module record and manifest contracts required before recovered donor code may be promoted into canonical `src/`.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-8-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-9-It does **not** implement ingestion, chunking, embeddings, Qdrant, retrieval, artifact services, or registry construction. It defines the records those implementations must consume and produce.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-10-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-11-## 1. Contract objectives
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-12-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-13-The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-14-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-15-- source identity inferred from filesystem paths;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-16-- document identity changing when a corpus moves;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-17-- independently sorted directory scans defining downstream row correspondence;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-18-- chunk identity encoded only in filenames;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:19:- embedding matrices with no durable row-to-chunk manifest;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-20-- vector loader/query disagreement over `chunk_id` type and meaning;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-21-- artifact state stored only in mutable sidecars without an append-only event model;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-22-- entity IDs regenerated from display names;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-23-- corpus taxonomies embedded directly in validation code;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-24-- generated runtime state being mistaken for authoritative source records.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-25-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-26-The canonical rule is:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-27-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-28-> **Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, filenames, array position, or mutable display names.**
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-29-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-30-## 2. Schema family
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-31-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-32-Canonical CICS requires the following schema family before source promotion:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-33-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-34-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-35-schemas/
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-36-├── source_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-37-├── document_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-38-├── message_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-39-├── conversation_graph_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-40-├── graph_node_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-41-├── graph_edge_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-42-├── chunk_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-43-├── embedding_manifest_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-44-├── vector_payload_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-45-├── artifact_metadata_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-46-├── artifact_event_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-47-└── entity_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-48-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-49-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-50-The source-tree design previously used broader placeholder names such as `corpus_metadata_v1.json`. This contract refines that placeholder into distinct source/document/message records because one schema cannot safely represent all three identity layers.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-51-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-52-Schema files already present during reconstruction are provisional until their field definitions and validators conform to this contract. The contract, not the mere existence of a JSON file, is the schema authority.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-53-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-54-## 3. Schema conventions
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-89-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-90-A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-91-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-92-## 5. Manifest ordering rule
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-93-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-94-Filesystem path sorting is rejected as canonical ordering.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-95-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-96-For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-97-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-98-- source manifest: `source_id`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-99-- document manifest: `document_id`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-100-- message manifest: `(document_id, source_order, message_id)`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:101:- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-102-- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-103-- entity registry: `entity_id`.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-104-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-105-`source_order`, `chunk_ordinal`, and `row_index` are operational sequence fields. They never replace canonical identity.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-106-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-107-## 6. `source_record_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-108-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-109-A source record represents one immutable registered input object.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-110-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-111-### Required fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-112-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-113-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-114-schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-115-schema_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-116-source_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-117-source_format
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-118-content_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-119-byte_length
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-120-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-121-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-122-### Optional fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-123-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-124-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-125-media_type
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-126-observed_name
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-127-created_at_source
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-128-registration_notes
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-129-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-130-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-131-### Semantics
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-132-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-133-- `source_id` follows the content-addressed source rule in the identity contract.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-134-- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-135-- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-136-- `observed_name` may record the filename presented at registration but is not identity or location authority.
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-454-- `section`, `language`, and `entity_refs` are descriptive/classification metadata and may not replace source provenance.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-455-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-456-### Historical correction
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-457-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-458-The recovered R2 filename format:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-459-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-460-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-461-<stem>__<sourceid>__<language>_chunk_<index>.txt
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-462-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-463-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-464-is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-465-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:466:## 11. Chunk manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-467-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-468-Canonical chunk output is represented by:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-469-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-470-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-471-chunks_manifest.jsonl
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-472-chunks_manifest.meta.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-473-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-474-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-475-The metadata record requires:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-476-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-477-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-478-manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-479-manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-480-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-481-record_schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-482-source_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-483-document_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-484-message_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-485-chunker_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-486-chunker_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-487-chunk_policy_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-488-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-489-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-490-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-491-`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-492-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-493-A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-494-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-495-## 12. `embedding_manifest_record_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-496-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-497-The embedding manifest binds array rows to canonical chunk identity.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-498-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-499-### Required fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-500-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-501-```text
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-532-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-533-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-534-embeddings.npy
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-535-embeddings_manifest.jsonl
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-536-embeddings_manifest.meta.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-537-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-538-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-539-The metadata record requires:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-540-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-541-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-542-embedding_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-543-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:544:chunk_manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:545:chunk_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-546-embedding_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-547-model_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-548-model_revision
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-549-vector_dimension
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-550-vector_dtype
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-551-embedding_policy_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-552-implementation_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-553-implementation_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-554-completed
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-555-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-556-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-557-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-558-`completed` is only true after:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-559-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-560-- every manifest row exists;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-561-- every row index from `0..record_count-1` appears exactly once;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-562-- physical matrix row count matches `record_count`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-563-- physical matrix dimension/dtype match metadata;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:564:- every `chunk_id` exists in the referenced chunk manifest;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-565-- no duplicate `chunk_id` exists unless a future policy explicitly allows multiple vectors per chunk.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-566-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-567-A correctly shaped `.npy` file alone is never proof of completion.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-568-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-569-Runtime checkpoint files are not part of this canonical manifest family.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-570-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-571-## 14. `vector_payload_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-572-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-573-The vector payload is the contract shared by loader and retrieval.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-574-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-575-### Required fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-576-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-577-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-578-schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-579-schema_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-580-chunk_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-581-document_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:582:chunk_manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-583-embedding_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-584-content_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-585-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-586-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-587-### Required retrieval material
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-588-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-589-At least one of the following must be present according to deployment policy:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-590-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-591-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-592-text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-593-content_ref
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-594-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-595-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-596-### Optional fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-597-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-598-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-599-source_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-600-message_ids
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-601-section
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-602-language
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-603-entity_refs
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-604-chunk_ordinal
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-605-metadata
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-606-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-607-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-608-### Semantics
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-609-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-610-- `chunk_id` is always a string canonical CICS ID.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-611-- vector-store point ID may be integer, UUID, or store-specific, but is not canonical identity.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-612-- `content_ref`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-613-- retrieval must never re-scan or re-sort local chunk files to resolve a hit.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-614-- loader and query validate the same schema version.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-615-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-616-This directly eliminates the recovered R2 defect where the loader emitted a string `chunk_id` while the query treated it as an integer filesystem index.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-617-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-618-## 15. Vector collection build metadata
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-619-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-620-A vector-store rebuild produces a portable build receipt outside the database itself containing at least:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-621-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-622-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-623-vector_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-624-vector_payload_schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:625:chunk_manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:626:chunk_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-627-embedding_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-628-embedding_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-629-collection_logical_name
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-630-vector_dimension
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-631-distance_metric
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-632-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-633-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-634-status
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-635-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-636-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-637-Deployment-specific host, port, container ID, physical collection UUID, or filesystem state may be recorded separately but does not participate in portable data identity unless required by a future receipt version.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-638-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-639-## 16. `artifact_metadata_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-640-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-641-Artifact metadata represents the current governed state of one artifact.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-642-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-643-### Required fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-644-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-645-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-646-schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-647-schema_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-648-artifact_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-649-status
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-650-content_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-651-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-652-created_by
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-653-current_revision
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-654-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-655-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-656-### Optional fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-657-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-658-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-659-filename
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-660-media_type
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-661-staging_locator
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-837-A chunk/source/document schema may contain values such as `section` or `language`, but validation against a particular allowed vocabulary belongs to the selected corpus policy version unless the vocabulary is truly universal.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-838-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-839-This prevents the 28-section engineering taxonomy from becoming a permanent hard-coded requirement for chat corpora or future source types.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-840-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-841-## 22. Content location and runtime locator records
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-842-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-843-Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-844-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-845-CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, for example:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-846-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-847-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-848-source_id -> /mounted/archive/file.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:849:chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-850-embedding_build_id -> /runtime/builds/.../embeddings.npy
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-851-artifact_id -> configured staging/committed path
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-852-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-853-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-854-Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-855-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-856-## 23. Manifest dependency graph
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-857-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-858-The canonical intake and retrieval path is:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-859-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-860-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-861-registered source bytes
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-862-       |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-863-       v
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-864-sources_manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-865-       |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-866-       v
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-867-documents_manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-868-       |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-869-       +------------------------------+
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-870-       |                              |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-871-       v                              v
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-872-messages_manifest           conversation_graphs_manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-873-       |                              |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-874-       |                              v
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-875-       |                       graph_nodes_manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-876-       |                              |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-877-       |                              v
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-878-       |                       graph_edges_manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-879-       |                              |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-880-       +---------------+--------------+
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-881-                       |
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-882-                       v
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-883-                chunks_manifest
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-884-                       |
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-893-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-894-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-895-Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force generic RAG chunking to interpret every relationship.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-896-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-897-Dependency rules:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-898-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-899-- The source manifest is the registration boundary.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-900-- The document manifest references the source manifest.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-901-- The message manifest references the document manifest.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-902-- The conversation-graph manifest references the document manifest.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-903-- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-904-- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguous endpoints retain native identifiers and resolution evidence.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:905:- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory for source formats without graph topology.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:906:- The embedding manifest references the chunk manifest.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-907-- Vector build receipts and payloads reference their corresponding embedding and chunk builds.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-908-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-909-Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream manifest.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-910-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-911-## 24. Rebuild semantics
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-912-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-913-A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-914-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-915-A rebuild is expected to produce a different manifest/build identity when any of the following changes materially:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-916-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-917-- registered source bytes;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-918-- parser/canonicalization version;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-919-- normalized source-unit structure;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-920-- chunking algorithm/version or policy;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-921-- embedding model/revision or semantic embedding policy;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-922-- schema version where canonical record meaning changes;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-923-- registry policy/evidence set.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-924-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-925-Machine path moves, Qdrant host changes, checkpoint location changes, log location changes, and other deployment-only changes must not create new logical source/document/chunk IDs.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-926-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-927-## 25. Validation requirements
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-928-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-929-Canonical validators must enforce the complete selected schema rather than a hand-written subset that silently ignores constraints.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-930-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-931-Validation gates include:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-932-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-933-### Structural validation
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-934-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-935-- required fields;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-936-- field types;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-937-- enum/pattern/const constraints;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-938-- additional-property policy;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-939-- ID namespace prefix;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-940-- timestamp format.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-941-
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-968-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-969-### Integrity validation
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-970-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-971-- content hashes match content;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-972-- manifest metadata hash matches exact manifest bytes;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-973-- matrix dimensions/counts match embedding manifest;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-974-- build references match upstream manifest IDs/hashes.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-975-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-976-## 26. Generated state versus canonical records
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-977-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-978-The following are canonical portable records or receipts and may be preserved when appropriate:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-979-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:980:- source/document/message/chunk manifests;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-981-- manifest metadata/receipts;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-982-- entity registry and policy;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-983-- artifact metadata/event exports;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-984-- safe schemas;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-985-- build receipts containing no secrets or machine-private information.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-986-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-987-The following remain runtime/generated state and are not automatically committed to the source repository:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-988-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-989-- raw private chat exports;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-990-- generated chunk payload directories when the manifest can reproduce/reference them;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-991-- embedding `.npy` matrices;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-992-- Qdrant database files;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-993-- mutable checkpoint files;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-994-- logs;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-995-- caches;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-996-- virtual environments;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-997-- machine locator mappings containing private paths/endpoints.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-998-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-999-## 27. Donor promotion consequences
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1000-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1001-This contract resolves the adaptation requirements for the recovered components.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1002-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1003-### R3 `manifest_builder.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1004-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1005-Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1006-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1007-### R3 `metadata_validator.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1008-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1009-Do not preserve its partial schema implementation as the canonical validator. Canonical validation must enforce the complete selected schema.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1010-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1011-### R3 `determinism_verifier.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1012-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1013-Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across location moves in integration tests.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1014-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1015-### R3 `audit_report.py`
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1017-Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1018-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1019-### R2 `chunk_chat_corpus.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1020-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1021-Adapt it to consume normalized message/document manifests and emit `chunk_record_v1`; do not preserve filename-derived identity or destructive directory clearing as the contract.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1022-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1023-### R2 `create_embeddings.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1024-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1025-Adapt it to consume `chunks_manifest.jsonl` and emit `embedding_manifest_record_v1` plus build metadata. Filesystem sorting is removed as row authority.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1026-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1027-### R2 Qdrant loader
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1028-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1029:Adapt it to validate embedding/chunk manifests and emit `vector_payload_v1` payloads. Absolute `chunk_path` is not canonical payload identity.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1030-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1031-### R2 query
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1032-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1033-Rewrite its interface against `vector_payload_v1`; it consumes `chunk_id` directly and never treats it as a list index.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1034-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1035-### R1 artifact lifecycle
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1036-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1037-Preserve state-machine behavior, but current metadata uses `artifact_metadata_v1` and all state/destructive operations emit `artifact_event_v1`.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1038-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1039-### R2 registry builder
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1040-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1041-Retain the explicit-authority direction but emit `entity_v1` records from declarative policy/evidence with immutable declared IDs.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1042-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1043-## 28. Proposed schema-to-source mapping
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1044-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1045-When source promotion begins, schema ownership maps to modules as follows:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1046-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1047-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1048-schemas/source_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1049-schemas/document_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1050-schemas/message_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1051-schemas/conversation_graph_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1052-schemas/graph_node_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1053-schemas/graph_edge_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1054-    -> src/cics/corpus/manifest.py + validation.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1055-       src/cics/graph/validation.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1056-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1057-schemas/chunk_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1058-    -> src/cics/corpus/chat_chunking.py + manifest.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1059-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1060-schemas/embedding_manifest_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1061-    -> src/cics/embeddings/generator.py + manifest.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1062-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1063-schemas/vector_payload_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1064-    -> src/cics/vector/interface.py + qdrant_store.py

## Assistant

This confirms an important contract gap: **the existing `manifest_metadata_v1.json` cannot represent the chunk manifest as specified.** It requires generic intake fields such as `manifest_schema_id`, `producer_id`, `input_manifest_refs`, and `policy_hash`, while `additionalProperties: false` rejects the chunk-specific fields `source_manifest_hash`, `document_manifest_hash`, `message_manifest_hash`, `chunker_id`, `chunker_version`, and `chunk_policy_hash`.

The chunk manifest therefore needs its own metadata schema and identity implementation. The intake `manifest_id()` helper should not be reused without an explicit specialized identity contract.

I still need the actual hybrid-window passage before settling chunk boundaries or sizing. Please run this single command to retrieve both missing sections:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== HYBRID TURN WINDOW DESIGN ===' && sed -n '1348,1478p' 'extracted_chats/CICS RAG Node chat chunking_69b62acb-5f80-8325-b28f-a01953307b98.md' && printf '%s\n' '=== CHUNK IDENTITY CONTRACT ===' && sed -n '175,220p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

I’ll use those passages to settle the chunking policy and manifest identity before changing code.

## User

=== HYBRID TURN WINDOW DESIGN ===
```

But we don't need to reorganize that right now.

---

# Next Step (After Rename)

The next thing we should do is design the **chat chunking rules**, because chat RAG chunking is **very different from document chunking**. If done wrong, retrieval quality drops dramatically.

The key decision is whether chunks should be based on:

1. **conversation turns**
2. **token windows**
3. **topic blocks**
4. **hybrid turn windows**

The right choice for ChatGPT exports is **hybrid turn windows**.

I can show you the exact structure in about 2 minutes once the script file exists.

## User

[Image attachment]

## Assistant

Yes — that rename is correct. Your current structure now looks clean.

### Scripts directory now

```
scripts/
├─ arena_mode.sh
├─ chunk_coding_corpus.py
├─ create_embeddings.py
└─ embedding_guard.sh
```

So the next logical addition is exactly what you suggested:

```
scripts/
└─ chunk_chat_corpus.py
```

This keeps the pipeline symmetric:

| Corpus | Chunking Script | Embedding |
|------|------|------|
| coding | `chunk_coding_corpus.py` | `create_embeddings.py` |
| chats | `chunk_chat_corpus.py` | `create_embeddings.py` |

---

# Before writing the script

We should verify **how your chat data is currently stored**, because the chunker must read the correct format.

Please check what is inside:

```
corpora/chats
```

In the XPS terminal run:

```bash
ls ~/cics/corpora/chats
```

and if there are files:

```bash
ls ~/cics/corpora/chats | head
```

We need to know whether the chats are:

- `.txt`
- `.md`
- `.json`
- `.jsonl`

because the chunker will parse them differently.

---

# Likely Structure We Will Build

Most ChatGPT exports end up here:

```
corpora/
  chats/
    raw/
    normalized/
    chunks/
    embeddings/
```

But your tree might currently be simpler.

---

# What the Chat Chunker Will Do

The script will:

1. Read each chat file
2. Split it into **token-sized windows**
3. Preserve **conversation context**
4. Write chunks like:

```
chat_<conversation_id>_chunk_000001.txt
chat_<conversation_id>_chunk_000002.txt
```

into:

```
~/cics/corpora/chats/chunks/
```

---

# Important Note (Architecture)

Since you already mounted the XPS on the Steam Deck:

=== CHUNK IDENTITY CONTRACT ===

### D. Content integrity

Message content hash is separate from message identity so metadata/content integrity can be checked without confusing edits or parser changes with object identity.

### E. Relationship preservation

Graph topology is represented by a conversation-graph envelope, graph-node records, and explicit graph-edge records. Message records remain independent normalized source units.

Graph-node parent/child projections and explicit graph edges must not be inferred from message parent relationships, and message relationships must not be substituted for source graph topology. Unresolved native edge endpoints remain preserved as unresolved relationships rather than being discarded.


## 7. Chunk identity

A chunk is a derived processing object and its identity must bind both content and provenance.

Canonical `chunk_id` must be derived from all of the following:

- parent `document_id`;
- ordered source-unit/message span references used to construct the chunk;
- exact canonical chunk content hash;
- chunking algorithm/version;
- canonical chunking-policy hash.

Conceptually:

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

## Assistant

The recovered passage does **not** contain the actual hybrid-window algorithm. It establishes the direction—hybrid turn windows—but the later description only says “token-sized windows” and “preserve conversation context.” It does not define turn grouping, window limits, overlap, or how oversized turns are handled.

The identity contract is clearer:

- Chunk identity binds the parent `document_id`.
- Ordered message/source spans are part of identity.
- Exact canonical chunk content hash is part of identity.
- Chunker algorithm/version and policy hash are part of identity.
- The chunk manifest—not filesystem enumeration—defines processing order.

I won't invent the missing chunking rules. We can make a deliberate, testable first policy rather than mistake historical prose for a finished specification.

**Next, inspect the current normalized message and graph record shapes** so the implementation can identify active-branch messages and preserve source offsets without guessing at field names.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,240p' schemas/message_record_v1.json && printf '\n=== GRAPH NODE SCHEMA ===\n' && sed -n '1,220p' schemas/graph_node_record_v1.json && printf '\n=== CONVERSATION GRAPH SCHEMA ===\n' && sed -n '1,200p' schemas/conversation_graph_record_v1.json
```

No code changes yet.

## User

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Message Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.message_record.v1"},
    "schema_version": {"const": 1},
    "message_id": {"type": "string", "pattern": "^msg_[a-f0-9]{64}$"},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "source_order": {"type": "integer", "minimum": 0},
    "role": {"type": "string", "minLength": 1},
    "content": {"type": "string"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {"type": "string", "minLength": 1},
        "value": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    "parser_id": {"type": "string", "minLength": 1},
    "parser_version": {"type": "string", "minLength": 1},
    "native_message_id": {"type": "string", "minLength": 1},
    "created_at": {"type": "string", "format": "date-time"},
    "author_name": {"type": "string"},
    "content_type": {"type": "string", "minLength": 1},
    "parent_message_id": {"type": ["string", "null"], "pattern": "^msg_[a-f0-9]{64}$"},
    "branch_id": {"type": ["string", "null"]},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "message_id", "document_id", "source_order", "role", "content", "content_hash", "source_locator", "parser_id", "parser_version"],
  "additionalProperties": false
}

=== GRAPH NODE SCHEMA ===

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Graph Node Record v1",
  "type": "object",
  "properties": {
    "schema_id": {
      "const": "cics.graph_node_record.v1"
    },
    "schema_version": {
      "const": 1
    },
    "node_id": {
      "type": "string",
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "document_id": {
      "type": "string",
      "pattern": "^doc_[a-f0-9]{64}$"
    },
    "native_node_id": {
      "type": "string",
      "minLength": 1
    },
    "parent_node_id": {
      "type": ["string", "null"],
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "child_node_ids": {
      "type": "array",
      "items": {
        "type": "string",
        "pattern": "^node_[a-f0-9]{64}$"
      },
      "uniqueItems": true
    },
    "message_id": {
      "type": ["string", "null"],
      "pattern": "^msg_[a-f0-9]{64}$"
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {
          "type": "string",
          "minLength": 1
        },
        "value": {
          "type": "string",
          "minLength": 1
        }
      },
      "additionalProperties": false
    },
    "parser_id": {
      "type": "string",
      "minLength": 1
    },
    "parser_version": {
      "type": "string",
      "minLength": 1
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "required": [
    "schema_id",
    "schema_version",
    "node_id",
    "document_id",
    "native_node_id",
    "parent_node_id",
    "child_node_ids",
    "message_id",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}

=== CONVERSATION GRAPH SCHEMA ===

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Conversation Graph Record v1",
  "type": "object",
  "properties": {
    "schema_id": {
      "const": "cics.conversation_graph_record.v1"
    },
    "schema_version": {
      "const": 1
    },
    "document_id": {
      "type": "string",
      "pattern": "^doc_[a-f0-9]{64}$"
    },
    "current_node_id": {
      "type": ["string", "null"],
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {
          "type": "string",
          "minLength": 1
        },
        "value": {
          "type": "string",
          "minLength": 1
        }
      },
      "additionalProperties": false
    },
    "parser_id": {
      "type": "string",
      "minLength": 1
    },
    "parser_version": {
      "type": "string",
      "minLength": 1
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "required": [
    "schema_id",
    "schema_version",
    "document_id",
    "current_node_id",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}

## Assistant

The schemas establish the key structural distinction:

- `message_record_v1` contains the canonical message text, `source_order`, role, optional `branch_id`, and optional `parent_message_id`.
- `graph_node_record_v1` maps graph topology to messages through `message_id`, with parent/child node references.
- `conversation_graph_record_v1` identifies `current_node_id`, which gives us a potential authoritative way to select the active branch.

One important constraint: `branch_id` alone is not enough to reconstruct the active path. The chunker should use the graph's `current_node_id` and validated parent relationships, then resolve graph nodes to messages. It should not infer graph topology from message parent IDs.

For ChatGPT export conversations, the likely active-path algorithm is now clear: start at `current_node_id`, walk `parent_node_id` links to the root, reverse that sequence, and include only nodes that resolve to messages with human-visible `user` or `assistant` roles.

Before implementing it, we need to verify how the existing validators establish those graph guarantees and how the corpus records are passed into validation. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,280p' src/cics/graph/validation.py && printf '\n=== CORPUS VALIDATION API ===\n' && sed -n '1,280p' src/cics/corpus/validation.py
```

This is the next dependency check; no edits yet.

## User

"""Referential-integrity validation for canonical conversation graphs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cics.provenance.identity import edge_id as make_edge_id
from cics.provenance.identity import node_id as make_node_id
from cics.provenance.identity import validate_hash_id


class GraphValidationError(ValueError):
    """Raised when a conversation graph violates integrity constraints."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = tuple(errors)
        details = "\n".join(f"- {error}" for error in errors)
        super().__init__(f"Conversation graph validation failed:\n{details}")


def validate_conversation_graph(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate graph envelope, document-scoped identities, and references.

    This validates the general graph model. It deliberately does not impose
    tree topology: multiple roots, cycles, and non-tree relationships are
    valid in a general conversation graph.

    Record shape and field types are expected to have been validated against
    their JSON Schemas before this function is called.

    Raises:
        GraphValidationError: If one or more graph integrity constraints fail.
    """
    errors: list[str] = []

    document_id = graph_record.get("document_id")
    try:
        validate_hash_id(document_id, expected_prefix="doc")
    except (TypeError, ValueError):
        errors.append(f"Graph has an invalid document_id: {document_id!r}")

    nodes = list(node_records)
    messages = list(message_records)

    if errors:
        raise GraphValidationError(errors)

    node_by_id: dict[str, Mapping[str, Any]] = {}
    native_node_ids: set[str] = set()

    for index, node in enumerate(nodes):
        node_identifier = node.get("node_id")
        native_identifier = node.get("native_node_id")
        node_document_id = node.get("document_id")

        if node_document_id != document_id:
            errors.append(
                f"Node {node_identifier!r} belongs to document "
                f"{node_document_id!r}, expected {document_id!r}"
            )

        try:
            expected_node_id = make_node_id(document_id, native_identifier)
            if node_identifier != expected_node_id:
                errors.append(
                    f"Node {node_identifier!r} does not match the canonical "
                    f"identity for native node {native_identifier!r}"
                )
        except (TypeError, ValueError):
            errors.append(
                f"Node at index {index} has an invalid native_node_id: "
                f"{native_identifier!r}"
            )

        if node_identifier in node_by_id:
            errors.append(f"Duplicate node_id: {node_identifier!r}")
        else:
            node_by_id[node_identifier] = node

        if native_identifier in native_node_ids:
            errors.append(
                f"Duplicate native_node_id: {native_identifier!r}"
            )
        else:
            native_node_ids.add(native_identifier)

    message_by_id: dict[str, Mapping[str, Any]] = {}

    for message in messages:
        message_identifier = message.get("message_id")
        message_document_id = message.get("document_id")

        if message_document_id != document_id:
            errors.append(
                f"Message {message_identifier!r} belongs to document "
                f"{message_document_id!r}, expected {document_id!r}"
            )

        if message_identifier in message_by_id:
            errors.append(
                f"Duplicate message_id: {message_identifier!r}"
            )
        else:
            message_by_id[message_identifier] = message

    referenced_message_ids: set[str] = set()

    for node_identifier, node in node_by_id.items():
        message_identifier = node.get("message_id")

        if message_identifier is None:
            continue

        if message_identifier not in message_by_id:
            errors.append(
                f"Node {node_identifier!r} references missing message "
                f"{message_identifier!r}"
            )
        elif message_identifier in referenced_message_ids:
            errors.append(
                f"Message {message_identifier!r} is referenced by "
                "multiple graph nodes"
            )
        else:
            referenced_message_ids.add(message_identifier)

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is not None and current_node_id not in node_by_id:
        errors.append(
            f"Graph current_node_id references missing node "
            f"{current_node_id!r}"
        )

    if not nodes and current_node_id is not None:
        errors.append("An empty graph cannot have a current_node_id")

    if errors:
        raise GraphValidationError(errors)


def validate_graph_edges(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
    edge_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate explicit graph-edge identities and endpoint references.

    Resolved endpoints must reference nodes in the same document.
    Unresolved endpoints are valid and preserve their observed native IDs.
    Ambiguous endpoints are valid and preserve their candidate node IDs.

    This function does not impose tree topology or require endpoints to
    resolve successfully.

    Record shape and field types are expected to have been validated against
    their JSON Schemas before this function is called.
    """
    nodes = list(node_records)
    edges = list(edge_records)

    validate_conversation_graph(graph_record, nodes, message_records)

    document_id = graph_record["document_id"]
    node_by_id = {
        node["node_id"]: node
        for node in nodes
    }

    errors: list[str] = []
    seen_edge_ids: set[str] = set()

    for index, edge in enumerate(edges):
        edge_identifier = edge.get("edge_id")
        edge_document_id = edge.get("document_id")
        relationship_type = edge.get("relationship_type")
        source_endpoint = edge.get("source_endpoint", {})
        target_endpoint = edge.get("target_endpoint", {})
        source_native_id = source_endpoint.get("native_node_id")
        target_native_id = target_endpoint.get("native_node_id")
        source_locator = edge.get("source_locator")
        edge_ordinal = edge.get("edge_ordinal")
        native_edge_id = edge.get("native_edge_id")

        if edge_document_id != document_id:
            errors.append(
                f"Edge {edge_identifier!r} belongs to document "
                f"{edge_document_id!r}, expected {document_id!r}"
            )

        try:
            expected_edge_id = make_edge_id(
                document_id,
                relationship_type=relationship_type,
                source_native_node_id=source_native_id,
                target_native_node_id=target_native_id,
                source_locator=source_locator,
                edge_ordinal=edge_ordinal,
                native_edge_id=native_edge_id,
            )
            if edge_identifier != expected_edge_id:
                errors.append(
                    f"Edge {edge_identifier!r} does not match its "
                    "canonical identity"
                )
        except (TypeError, ValueError):
            errors.append(
                f"Edge at index {index} has invalid identity fields"
            )

        if edge_identifier in seen_edge_ids:
            errors.append(f"Duplicate edge_id: {edge_identifier!r}")
        else:
            seen_edge_ids.add(edge_identifier)

        for endpoint_name, endpoint in (
            ("source_endpoint", source_endpoint),
            ("target_endpoint", target_endpoint),
        ):
            native_id = endpoint.get("native_node_id")
            resolved_id = endpoint.get("node_id")
            status = endpoint.get("resolution_status")
            candidates = endpoint.get("candidate_node_ids", [])

            if not isinstance(native_id, str) or not native_id:
                errors.append(
                    f"Edge {edge_identifier!r} has an invalid "
                    f"{endpoint_name} native_node_id"
                )

            if status == "resolved":
                if resolved_id is None:
                    errors.append(
                        f"Edge {edge_identifier!r} has a resolved "
                        f"{endpoint_name} without a node_id"
                    )
                elif resolved_id not in node_by_id:
                    errors.append(
                        f"Edge {edge_identifier!r} {endpoint_name} "
                        f"references missing node {resolved_id!r}"
                    )
                else:
                    resolved_native_id = node_by_id[resolved_id].get(
                        "native_node_id"
                    )
                    if resolved_native_id != native_id:
                        errors.append(
                            f"Edge {edge_identifier!r} {endpoint_name} "
                            "native_node_id does not match its resolved node"
                        )

                if candidates:
                    errors.append(
                        f"Edge {edge_identifier!r} resolved "
                        f"{endpoint_name} must not have candidates"
                    )

            elif status == "unresolved":
                if resolved_id is not None:
                    errors.append(
                        f"Edge {edge_identifier!r} unresolved "
                        f"{endpoint_name} must have a null node_id"
                    )
                if candidates:
                    errors.append(
                        f"Edge {edge_identifier!r} unresolved "
                        f"{endpoint_name} must not have candidates"
                    )

            elif status == "ambiguous":
                if resolved_id is not None:
                    errors.append(
                        f"Edge {edge_identifier!r} ambiguous "
                        f"{endpoint_name} must have a null node_id"

=== CORPUS VALIDATION API ===
"""Cross-manifest corpus integrity and referential validation."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from cics.corpus.manifest import (
    MANIFEST_FAMILIES,
    ManifestValidationError,
    validate_manifest,
)
from cics.graph.validation import (
    GraphValidationError,
    validate_conversation_graph,
    validate_graph_edges,
    validate_mapping_tree_projection,
)


class CorpusValidationError(ValueError):
    """Raised when manifests or cross-family corpus references are invalid."""

    def __init__(self, errors: list[str] | tuple[str, ...]) -> None:
        self.errors = tuple(errors)
        super().__init__("Corpus validation failed:\n- " + "\n- ".join(self.errors))


def _records_from_jsonl(data: bytes) -> list[dict[str, Any]]:
    if not data:
        return []
    return [json.loads(line) for line in data.decode("utf-8").splitlines()]


def _index_records(
    records: list[dict[str, Any]],
    key: str,
    family: str,
    errors: list[str],
) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for index, record in enumerate(records):
        identifier = record[key]
        if identifier in indexed:
            errors.append(
                f"{family} contains duplicate {key} {identifier!r}"
            )
        else:
            indexed[identifier] = record
    return indexed


def validate_corpus(
    manifests: Mapping[str, tuple[Mapping[str, Any], bytes]],
    *,
    schema_root: str | Path | None = None,
) -> None:
    """Validate all six intake manifests and their cross-family references.

    ``manifests`` maps each manifest family to ``(metadata, JSONL bytes)``.
    Every family is required. The function validates exact lineage against
    the supplied upstream manifests before checking record references.
    """
    errors: list[str] = []
    expected_families = set(MANIFEST_FAMILIES)
    supplied_families = set(manifests)

    for family in sorted(expected_families - supplied_families):
        errors.append(f"Missing required {family} manifest")
    for family in sorted(supplied_families - expected_families):
        errors.append(f"Unknown manifest family {family!r}")
    if errors:
        raise CorpusValidationError(errors)

    metadata_by_family: dict[str, Mapping[str, Any]] = {}
    records_by_family: dict[str, list[dict[str, Any]]] = {}

    for family in MANIFEST_FAMILIES:
        metadata, data = manifests[family]
        try:
            validate_manifest(metadata, data, family, schema_root=schema_root)
            metadata_by_family[family] = metadata
            records_by_family[family] = _records_from_jsonl(data)
        except (ManifestValidationError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"{family} manifest is invalid: {exc}")

    if errors:
        raise CorpusValidationError(errors)

    # Each declared lineage reference must identify the exact supplied
    # upstream manifest, not merely a manifest of the same family.
    for family, metadata in metadata_by_family.items():
        for ref in metadata["input_manifest_refs"]:
            upstream_family = ref["manifest_family"]
            upstream = metadata_by_family.get(upstream_family)
            if upstream is None:
                errors.append(
                    f"{family} references missing upstream manifest "
                    f"family {upstream_family!r}"
                )
                continue
            if ref["manifest_id"] != upstream["manifest_id"]:
                errors.append(
                    f"{family} upstream {upstream_family} manifest_id mismatch"
                )
            if ref["manifest_hash"] != upstream["manifest_hash"]:
                errors.append(
                    f"{family} upstream {upstream_family} manifest_hash mismatch"
                )

    sources = _index_records(
        records_by_family["sources"], "source_id", "sources", errors
    )
    documents = _index_records(
        records_by_family["documents"], "document_id", "documents", errors
    )
    _index_records(
        records_by_family["messages"], "message_id", "messages", errors
    )
    graphs = _index_records(
        records_by_family["conversation_graphs"],
        "document_id",
        "conversation_graphs",
        errors,
    )
    _index_records(
        records_by_family["graph_nodes"], "node_id", "graph_nodes", errors
    )
    _index_records(
        records_by_family["graph_edges"], "edge_id", "graph_edges", errors
    )

    # Documents must resolve to a source in the supplied source manifest.
    for document in records_by_family["documents"]:
        source_id = document["source_id"]
        if source_id not in sources:
            errors.append(
                f"Document {document['document_id']!r} references "
                f"missing source {source_id!r}"
            )

    # Messages must resolve to an existing document.
    messages_by_document: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for message in records_by_family["messages"]:
        document_id = message["document_id"]
        if document_id not in documents:
            errors.append(
                f"Message {message['message_id']!r} references "
                f"missing document {document_id!r}"
            )
        messages_by_document[document_id].append(message)

    nodes_by_document: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in records_by_family["graph_nodes"]:
        document_id = node["document_id"]
        if document_id not in documents:
            errors.append(
                f"Graph node {node['node_id']!r} references "
                f"missing document {document_id!r}"
            )
        nodes_by_document[document_id].append(node)

    edges_by_document: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in records_by_family["graph_edges"]:
        document_id = edge["document_id"]
        if document_id not in documents:
            errors.append(
                f"Graph edge {edge['edge_id']!r} references "
                f"missing document {document_id!r}"
            )
        edges_by_document[document_id].append(edge)

    for graph in records_by_family["conversation_graphs"]:
        document_id = graph["document_id"]
        if document_id not in documents:
            errors.append(
                f"Conversation graph references missing document {document_id!r}"
            )
            continue

        graph_messages = messages_by_document.get(document_id, [])
        graph_nodes = nodes_by_document.get(document_id, [])
        graph_edges = edges_by_document.get(document_id, [])

        try:
            if graph_edges:
                validate_graph_edges(
                    graph,
                    graph_nodes,
                    graph_messages,
                    graph_edges,
                )
            else:
                validate_conversation_graph(
                    graph,
                    graph_nodes,
                    graph_messages,
                )

            document = documents[document_id]
            source = sources.get(document["source_id"])
            if (
                source is not None
                and source["source_format"] == "chatgpt_export_json"
            ):
                validate_mapping_tree_projection(
                    graph,
                    graph_nodes,
                    graph_messages,
                )
        except GraphValidationError as exc:
            errors.extend(
                f"Document {document_id!r}: {error}"
                for error in exc.errors
            )

    # Nodes or edges without a conversation graph cannot be checked against
    # that document's graph context.
    for document_id in sorted(set(nodes_by_document) | set(edges_by_document)):
        if document_id not in graphs:
            errors.append(
                f"Graph nodes or edges for document {document_id!r} "
                "have no conversation graph record"
            )

    if errors:
        raise CorpusValidationError(errors)

## Assistant

The validator confirms that ChatGPT export graphs receive strict mapping-tree validation, while general conversation graphs may contain cycles and multiple roots. That means the chat chunker can rely on a single-root, acyclic tree **only for validated ChatGPT export documents**.

There is one important distinction: `current_node_id` is checked for existence, but the active-path traversal itself is not implemented by these validators. The chunker must still construct and verify that path explicitly.

Also, the corpus validator currently validates all six intake manifests together. Chunking should consume those validated records and their manifest metadata, rather than bypassing validation by scanning arbitrary files.

Next, inspect the mapping-tree validator itself. This will establish whether parent/child reciprocity and complete reachability are already guaranteed, and what happens when `current_node_id` is null.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -A180 '^def validate_mapping_tree_projection' src/cics/graph/validation.py
```

Then we can define active-branch selection against the actual guarantees instead of duplicating or contradicting validation logic.

## User

306:**def validate_mapping_tree_projection**( \
307-    graph_record: Mapping[str, Any], \
308-    node_records: Iterable[Mapping[str, Any]], \
309-    message_records: Iterable[Mapping[str, Any]], \
310-) -> None: \
311-    """Validate the strict tree projection of a conversation graph. \
312- \
313-    Call this explicitly when validating a source format whose parent/child \
314-    relationships represent a mapping tree. \
315- \
316-    In addition to general graph integrity, this requires reciprocal \
317-    parent/child references, exactly one root, complete reachability, and \
318-    acyclic topology. \
319-    """ \
320-    nodes = list(node_records) \
321- \
322-    validate_conversation_graph(graph_record, nodes, message_records) \
323- \
324-    if not nodes: \
325-        return \
326- \
327-    errors: list[str] = [] \
328-    node_by_id = { \
329-        node["node_id"]\: node \
330-        for node in nodes \
331-    } \
332- \
333-    roots: list[str] = [] \
334- \
335-    for node_identifier, node in node_by_id.items(): \
336-        parent_id = node.get("parent_node_id") \
337-        child_ids = node.get("child_node_ids", []) \
338- \
339-        if parent_id is None: \
340-            roots.append(node_identifier) \
341-        elif parent_id == node_identifier: \
342-            errors.append( \
343-                f"Node {node_identifier!r} cannot be its own parent" \
344-            ) \
345-        elif parent_id not in node_by_id: \
346-            errors.append( \
347-                f"Node {node_identifier!r} references missing parent " \
348-                f"{parent_id!r}" \
349-            ) \
350-        else: \
351-            parent_children = node_by_id[parent_id].get( \
352-                "child_node_ids", [] \
353-            ) \
354-            if node_identifier not in parent_children: \
355-                errors.append( \
356-                    f"Parent {parent_id!r} does not list node " \
357-                    f"{node_identifier!r} as a child" \
358-                ) \
359- \
360-        for child_id in child_ids: \
361-            if child_id == node_identifier: \
362-                errors.append( \
363-                    f"Node {node_identifier!r} cannot be its own child" \
364-                ) \
365-            elif child_id not in node_by_id: \
366-                errors.append( \
367-                    f"Node {node_identifier!r} references missing child " \
368-                    f"{child_id!r}" \
369-                ) \
370-            elif node_by_id[child_id].get("parent_node_id") != node_identifier: \
371-                errors.append( \
372-                    f"Child {child_id!r} does not identify " \
373-                    f"{node_identifier!r} as its parent" \
374-                ) \
375- \
376-    if len(roots) != 1: \
377-        errors.append( \
378-            "A non-empty mapping-tree projection must have exactly one " \
379-            f"root; found {len(roots)}" \
380-        ) \
381- \
382-    if len(roots) == 1: \
383-        visited: set[str] = set() \
384-        active: set[str] = set() \
385-        stack: list[tuple[str, bool]] = [(roots[0], False)] \
386- \
387-        while stack: \
388-            node_identifier, exiting = stack.pop() \
389- \
390-            if exiting: \
391-                active.discard(node_identifier) \
392-                visited.add(node_identifier) \
393-                continue \
394- \
395-            if node_identifier in active: \
396-                errors.append( \
397-                    f"Cycle detected at node {node_identifier!r}" \
398-                ) \
399-                continue \
400- \
401-            if node_identifier in visited: \
402-                continue \
403- \
404-            active.add(node_identifier) \
405-            stack.append((node_identifier, True)) \
406- \
407-            child_ids = node_by_id[node_identifier].get( \
408-                "child_node_ids", [] \
409-            ) \
410- \
411-            for child_id in reversed(child_ids): \
412-                if child_id in node_by_id: \
413-                    stack.append((child_id, False)) \
414- \
415-        unreachable = set(node_by_id) - visited \
416-        if unreachable: \
417-            errors.append( \
418-                "Nodes are not reachable from the mapping-tree root: " \
419-                + ", ".join(sorted(unreachable)) \
420-            ) \
421- \
422-    if errors: \
423-        raise GraphValidationError(errors)\
&#x20;\
&#x20;

## Assistant

This confirms the structural guarantees:

- Exactly one root for a nonempty ChatGPT mapping tree.
- Reciprocal parent/child references.
- No cycles.
- Every node reachable from the root.
- Graph nodes may have `message_id: null`, so not every node represents a message.
- An empty graph is valid, and the validator returns without requiring a current node.

One remaining edge case: the validator permits `current_node_id: null` even when the tree is nonempty. The chunker must define that case explicitly rather than silently treating the entire tree as active.

**Proposed active-path rules:**

1. If `current_node_id` is set, walk its parent chain to the root.
2. Reverse the chain to obtain chronological branch order.
3. Resolve nodes with non-null `message_id` to their message records.
4. Retain only user and assistant messages for chat RAG.
5. If `current_node_id` is null, emit no active-branch chunks and record the reason in manifest metadata or a validation/report artifact.
6. Never use filesystem order or message `source_order` to decide which branch is active.

Before locking this policy, let's inspect the normalized ChatGPT export output and its tests for how `current_node_id`, message roles, and node-to-message mapping are populated.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -E 'current_node_id|message_id|role|source_order|child_node_ids|parent_node_id' src/cics/ingestion/chatgpt_export.py tests/unit/test_chatgpt_export.py
```

## User

src/cics/ingestion/chatgpt_export.py:28:    **message_id**, \
src/cics/ingestion/chatgpt_export.py:269:    **message_id**s: dict[str, str] = {} \
src/cics/ingestion/chatgpt_export.py:273:            native\_**message_id** = message.get("id") \
src/cics/ingestion/chatgpt_export.py:275:                native\_**message_id** \
src/cics/ingestion/chatgpt_export.py:276:                if isinstance(native\_**message_id**, str) and native\_**message_id**.strip() \
src/cics/ingestion/chatgpt_export.py:279:            **message_id**s[native_id] = **message_id**(document_identifier, locator) \
src/cics/ingestion/chatgpt_export.py:283:    **role**\_counts: Counter[str] = Counter() \
src/cics/ingestion/chatgpt_export.py:298:        **role** = author.get("**role**") \
src/cics/ingestion/chatgpt_export.py:299:        if not isinstance(**role**, str) or not **role**: \
src/cics/ingestion/chatgpt_export.py:301:                f"Message at node {native_id!r} has no valid author **role**." \
src/cics/ingestion/chatgpt_export.py:317:        parent\_**message_id** = ( \
src/cics/ingestion/chatgpt_export.py:318:            **message_id**s.get(parent_native_id) \
src/cics/ingestion/chatgpt_export.py:323:        native\_**message_id** = message.get("id") \
src/cics/ingestion/chatgpt_export.py:327:            "**message_id**": **message_id**s[native_id], \
src/cics/ingestion/chatgpt_export.py:329:            "**source_order**": message_order, \
src/cics/ingestion/chatgpt_export.py:330:            "**role**": **role**, \
src/cics/ingestion/chatgpt_export.py:340:                {"native\_**message_id**": native\_**message_id**} \
src/cics/ingestion/chatgpt_export.py:341:                if isinstance(native\_**message_id**, str) and native\_**message_id**.strip() \
src/cics/ingestion/chatgpt_export.py:345:            "parent\_**message_id**": parent\_**message_id**, \
src/cics/ingestion/chatgpt_export.py:371:        **role**\_counts[**role**] += 1 \
src/cics/ingestion/chatgpt_export.py:397:            "**parent_node_id**": ( \
src/cics/ingestion/chatgpt_export.py:402:            "**child_node_ids**": [ \
src/cics/ingestion/chatgpt_export.py:405:            "**message_id**": **message_id**s.get(native_id), \
src/cics/ingestion/chatgpt_export.py:471:        "**current_node_id**": ( \
src/cics/ingestion/chatgpt_export.py:511:        "**role**\_counts": dict(sorted(**role**\_counts.items())), \
tests/unit/test_chatgpt_export.py:14:from cics.provenance.identity import **message_id** \
tests/unit/test_chatgpt_export.py:19:    **role**: str, \
tests/unit/test_chatgpt_export.py:26:        "author": {"**role**": **role**, "name": **role**}, \
tests/unit/test_chatgpt_export.py:32:        "end_turn": **role** == "assistant", \
tests/unit/test_chatgpt_export.py:120:    assert [r["native\_**message_id**"] for r in parsed.message_records] == [ \
tests/unit/test_chatgpt_export.py:124:    assert [r["**source_order**"] for r in parsed.message_records] == [0, 1] \
tests/unit/test_chatgpt_export.py:125:    assert parsed.message_records[1]["parent\_**message_id**"] == ( \
tests/unit/test_chatgpt_export.py:126:        parsed.message_records[0]["**message_id**"] \
tests/unit/test_chatgpt_export.py:134:def test\_**message_id**entity_falls_back_when_native_id_is_unusable( \
tests/unit/test_chatgpt_export.py:155:    assert record["**message_id**"] == **message_id**( \
tests/unit/test_chatgpt_export.py:159:    assert "native\_**message_id**" not in record\
&#x20;\
&#x20;

## Assistant

The parser output confirms that it preserves both message-level and graph-level relationships. It also derives message IDs from native IDs where available, with a fallback for unusable native IDs.

The grep results don't show enough implementation detail to establish whether `current_node_id` resolves reliably when the export's native current-node reference is missing or malformed. We should inspect that mapping before writing the chunker.Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '250,420p' src/cics/ingestion/chatgpt_export.py && printf '\n=== GRAPH ENVELOPE ===\n' && sed -n '450,485p' src/cics/ingestion/chatgpt_export.py
```

This should settle active-path resolution and message ordering.

## User

"document_type": "chatgpt_conversation",
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
        "source_locator": {
            "locator_type": "conversation",
            "value": conversation_id,
        },
        "native_document_id": conversation_id,
        "title": data.get("title", ""),
        "metadata": {
            "content_projection_policy": CONTENT_PROJECTION_POLICY,
        },
    }

    node_ids = {
        native_id: node_id(document_identifier, native_id)
        for native_id in mapping
    }

    message_ids: dict[str, str] = {}
    for native_id, node in mapping.items():
        message = node.get("message")
        if isinstance(message, dict):
            native_message_id = message.get("id")
            locator = (
                native_message_id
                if isinstance(native_message_id, str) and native_message_id.strip()
                else native_id
            )
            message_ids[native_id] = message_id(document_identifier, locator)

    message_records = []
    message_by_native_node: dict[str, dict[str, Any]] = {}
    role_counts: Counter[str] = Counter()
    content_type_counts: Counter[str] = Counter()

    message_order = 0
    for native_id in ordered_native_ids:
        node = mapping[native_id]
        message = node.get("message")
        if not isinstance(message, dict):
            continue

        author = message.get("author")
        if not isinstance(author, dict):
            raise ChatGPTExportError(
                f"Message at node {native_id!r} has an invalid author object."
            )
        role = author.get("role")
        if not isinstance(role, str) or not role:
            raise ChatGPTExportError(
                f"Message at node {native_id!r} has no valid author role."
            )

        content_object = message.get("content")
        if not isinstance(content_object, dict):
            raise ChatGPTExportError(
                f"Message at node {native_id!r} has no content object."
            )
        content_type = content_object.get("content_type")
        if not isinstance(content_type, str) or not content_type:
            raise ChatGPTExportError(
                f"Message at node {native_id!r} has no valid content_type."
            )

        projected_content = _content_projection(content_object)
        parent_native_id = node.get("parent")
        parent_message_id = (
            message_ids.get(parent_native_id)
            if parent_native_id not in (None, "")
            else None
        )

        native_message_id = message.get("id")
        record = {
            "schema_id": "cics.message_record.v1",
            "schema_version": 1,
            "message_id": message_ids[native_id],
            "document_id": document_identifier,
            "source_order": message_order,
            "role": role,
            "content": projected_content,
            "content_hash": blake3_hex(projected_content.encode("utf-8")),
            "source_locator": {
                "locator_type": "conversation_mapping_node",
                "value": native_id,
            },
            "parser_id": PARSER_ID,
            "parser_version": PARSER_VERSION,
            **(
                {"native_message_id": native_message_id}
                if isinstance(native_message_id, str) and native_message_id.strip()
                else {}
            ),
            "content_type": content_type,
            "parent_message_id": parent_message_id,
            "metadata": {
                "author": author,
                "recipient": message.get("recipient"),
                "channel": message.get("channel"),
                "status": message.get("status"),
                "weight": message.get("weight"),
                "end_turn": message.get("end_turn"),
                "update_time": message.get("update_time"),
                "source_create_time": message.get("create_time"),
                "source_content": content_object,
                "source_message_metadata": message.get("metadata"),
                "content_projection_policy": CONTENT_PROJECTION_POLICY,
            },
        }

        author_name = author.get("name")
        if isinstance(author_name, str):
            record["author_name"] = author_name

        created_at = _timestamp(message.get("create_time"))
        if created_at is not None:
            record["created_at"] = created_at

        message_records.append(record)
        message_by_native_node[native_id] = record
        role_counts[role] += 1
        content_type_counts[content_type] += 1
        message_order += 1

    node_records = []
    for native_id in ordered_native_ids:
        native_node = mapping[native_id]
        message_value = native_node.get("message")
        if "message" not in native_node:
            message_state = "absent"
        elif message_value is None:
            message_state = "null"
        elif isinstance(message_value, dict):
            message_state = "present"
        else:
            raise ChatGPTExportError(
                f"Node {native_id!r} has unsupported message state."
            )

        parent_native_id = native_node.get("parent")
        node_record = {
            "schema_id": "cics.graph_node_record.v1",
            "schema_version": 1,
            "node_id": node_ids[native_id],
            "document_id": document_identifier,
            "native_node_id": native_id,
            "parent_node_id": (
                node_ids[parent_native_id]
                if parent_native_id not in (None, "")
                else None
            ),
            "child_node_ids": [
                node_ids[child] for child in native_node.get("children", [])
            ],
            "message_id": message_ids.get(native_id),
            "source_locator": {
                "locator_type": "conversation_mapping_node",
                "value": native_id,
            },
            "parser_id": PARSER_ID,
            "parser_version": PARSER_VERSION,
            "metadata": {
                "message_state": message_state,
                "source_parent_value": parent_native_id,
            },
        }
        node_records.append(node_record)

    edge_records = []
    edge_ordinal = 0

=== GRAPH ENVELOPE ===
                    "node_id": node_ids[parent_native_id],
                    "resolution_status": "resolved",
                    "candidate_node_ids": [],
                },
                "target_endpoint": {
                    "native_node_id": child_native_id,
                    "node_id": node_ids[child_native_id],
                    "resolution_status": "resolved",
                    "candidate_node_ids": [],
                },
                "edge_ordinal": edge_ordinal,
                "source_locator": edge_source_locator,
                "parser_id": PARSER_ID,
                "parser_version": PARSER_VERSION,
            })
            edge_ordinal += 1

    graph_record = {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "current_node_id": (
            node_ids[current_native_id] if current_native_id is not None else None
        ),
        "source_locator": {
            "locator_type": "conversation",
            "value": conversation_id,
        },
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
        "metadata": {
            "root_node_id": node_ids[root_native_id],
            "source_current_node": data.get("current_node"),
        },
    }

## Assistant

The parser establishes a useful implementation boundary:

- `message_records` are emitted in `ordered_native_ids` order, with sequential `source_order`.
- Each graph node maps to at most one message through `message_id`.
- Nodes without messages are preserved in the graph.
- `current_node_id` is the canonicalized native `current_node`, or `None`.
- Message content is already projected and normalized by the parser; chunk offsets should refer to this exact `content` string.

One correction to the earlier proposal: **do not use `source_order` to determine active-branch membership.** Use graph ancestry for membership, then preserve the resulting root-to-current path order.

We should now inspect how the parser constructs `ordered_native_ids`, `root_native_id`, and `current_native_id`. That determines whether child ordering is stable and whether the parser already rejects missing current-node references.

Run:

```bash id="e7h3q1"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -B12 -A35 'ordered_native_ids\|root_native_id\|current_native_id' src/cics/ingestion/chatgpt_export.py
```

No implementation changes until this is settled.

## User

202- \
203-    if not isinstance(data, dict): \
204-        raise ChatGPTExportError("Conversation export root must be a JSON object.") \
205- \
206-    conversation_id = data.get("conversation_id") \
207-    if not isinstance(conversation_id, str) or not conversation_id: \
208-        raise ChatGPTExportError("Export is missing a valid conversation_id.") \
209- \
210-    mapping = data.get("mapping") \
211-    if not isinstance(mapping, dict) or not mapping: \
212-        raise ChatGPTExportError("Export is missing a non-empty mapping object.") \
213- \
214:    **root_native_id** = \_validate_native_tree(mapping) \
215:    **ordered_native_ids** = \_ordered_node_ids(mapping, **root_native_id**) \
216- \
217:    **current_native_id** = data.get("current_node") \
218:    if **current_native_id** in (None, ""): \
219:        **current_native_id** = None \
220:    elif **current_native_id** not in mapping: \
221-        raise ChatGPTExportError( \
222:            f"Current node {**current_native_id**!r} is absent from mapping." \
223-        ) \
224- \
225-    exact_hash = blake3_hex(raw_bytes) \
226-    source_identifier = source_id(SOURCE_FORMAT, raw_bytes) \
227-    document_identifier = document_id_from_native( \
228-        SOURCE_FORMAT, \
229-        "conversation", \
230-        conversation_id, \
231-    ) \
232- \
233-    source_record = { \
234-        "schema_id": "cics.source_record.v1", \
235-        "schema_version": 1, \
236-        "source_id": source_identifier, \
237-        "source_format": SOURCE_FORMAT, \
238-        "content_hash": exact_hash, \
239-        "byte_length": len(raw_bytes), \
240-        "media_type": "application/json", \
241-    } \
242-    if observed_name: \
243-        source_record["observed_name"] = Path(observed_name).name \
244- \
245-    document_record = { \
246-        "schema_id": "cics.document_record.v1", \
247-        "schema_version": 1, \
248-        "document_id": document_identifier, \
249-        "source_id": source_identifier, \
250-        "document_type": "chatgpt_conversation", \
251-        "parser_id": PARSER_ID, \
252-        "parser_version": PARSER_VERSION, \
253-        "source_locator": { \
254-            "locator_type": "conversation", \
255-            "value": conversation_id, \
256-        }, \
257-        "native_document_id": conversation_id, \
\-- \
275-                native_message_id \
276-                if isinstance(native_message_id, str) and native_message_id.strip() \
277-                else native_id \
278-            ) \
279-            message_ids[native_id] = message_id(document_identifier, locator) \
280- \
281-    message_records = [] \
282-    message_by_native_node: dict[str, dict[str, Any]] = {} \
283-    role_counts: Counter[str] = Counter() \
284-    content_type_counts: Counter[str] = Counter() \
285- \
286-    message_order = 0 \
287:    for native_id in **ordered_native_ids**: \
288-        node = mapping[native_id] \
289-        message = node.get("message") \
290-        if not isinstance(message, dict): \
291-            continue \
292- \
293-        author = message.get("author") \
294-        if not isinstance(author, dict): \
295-            raise ChatGPTExportError( \
296-                f"Message at node {native_id!r} has an invalid author object." \
297-            ) \
298-        role = author.get("role") \
299-        if not isinstance(role, str) or not role: \
300-            raise ChatGPTExportError( \
301-                f"Message at node {native_id!r} has no valid author role." \
302-            ) \
303- \
304-        content_object = message.get("content") \
305-        if not isinstance(content_object, dict): \
306-            raise ChatGPTExportError( \
307-                f"Message at node {native_id!r} has no content object." \
308-            ) \
309-        content_type = content_object.get("content_type") \
310-        if not isinstance(content_type, str) or not content_type: \
311-            raise ChatGPTExportError( \
312-                f"Message at node {native_id!r} has no valid content_type." \
313-            ) \
314- \
315-        projected_content = \_content_projection(content_object) \
316-        parent_native_id = node.get("parent") \
317-        parent_message_id = ( \
318-            message_ids.get(parent_native_id) \
319-            if parent_native_id not in (None, "") \
320-            else None \
321-        ) \
322- \
\-- \
364- \
365-        created_at = \_timestamp(message.get("create_time")) \
366-        if created_at is not None: \
367-            record["created_at"] = created_at \
368- \
369-        message_records.append(record) \
370-        message_by_native_node[native_id] = record \
371-        role_counts[role] += 1 \
372-        content_type_counts[content_type] += 1 \
373-        message_order += 1 \
374- \
375-    node_records = [] \
376:    for native_id in **ordered_native_ids**: \
377-        native_node = mapping[native_id] \
378-        message_value = native_node.get("message") \
379-        if "message" not in native_node: \
380-            message_state = "absent" \
381-        elif message_value is None: \
382-            message_state = "null" \
383-        elif isinstance(message_value, dict): \
384-            message_state = "present" \
385-        else: \
386-            raise ChatGPTExportError( \
387-                f"Node {native_id!r} has unsupported message state." \
388-            ) \
389- \
390-        parent_native_id = native_node.get("parent") \
391-        node_record = { \
392-            "schema_id": "cics.graph_node_record.v1", \
393-            "schema_version": 1, \
394-            "node_id": node_ids[native_id], \
395-            "document_id": document_identifier, \
396-            "native_node_id": native_id, \
397-            "parent_node_id": ( \
398-                node_ids[parent_native_id] \
399-                if parent_native_id not in (None, "") \
400-                else None \
401-            ), \
402-            "child_node_ids": [ \
403-                node_ids[child] for child in native_node.get("children", []) \
404-            ], \
405-            "message_id": message_ids.get(native_id), \
406-            "source_locator": { \
407-                "locator_type": "conversation_mapping_node", \
408-                "value": native_id, \
409-            }, \
410-            "parser_id": PARSER_ID, \
411-            "parser_version": PARSER_VERSION, \
412-            "metadata": { \
413-                "message_state": message_state, \
414-                "source_parent_value": parent_native_id, \
415-            }, \
416-        } \
417-        node_records.append(node_record) \
418- \
419-    edge_records = [] \
420-    edge_ordinal = 0 \
421:    for parent_native_id in **ordered_native_ids**: \
422-        for child_native_id in mapping[parent_native_id].get("children", []): \
423-            edge_source_locator = { \
424-                "locator_type": "mapping_parent_child", \
425-                "value": json.dumps( \
426-                    { \
427-                        "parent_native_node_id": parent_native_id, \
428-                        "child_native_node_id": child_native_id, \
429-                    }, \
430-                    sort_keys=True, \
431-                    separators=(",", ":"), \
432-                    ensure_ascii=False, \
433-                ), \
434-            } \
435-            edge_records.append({ \
436-                "schema_id": "cics.graph_edge_record.v1", \
437-                "schema_version": 1, \
438-                "edge_id": edge_id( \
439-                    document_identifier, \
440-                    relationship_type="parent_child", \
441-                    source_native_node_id=parent_native_id, \
442-                    target_native_node_id=child_native_id, \
443-                    source_locator=edge_source_locator, \
444-                    edge_ordinal=edge_ordinal, \
445-                ), \
446-                "document_id": document_identifier, \
447-                "relationship_type": "parent_child", \
448-                "source_endpoint": { \
449-                    "native_node_id": parent_native_id, \
450-                    "node_id": node_ids[parent_native_id], \
451-                    "resolution_status": "resolved", \
452-                    "candidate_node_ids": [], \
453-                }, \
454-                "target_endpoint": { \
455-                    "native_node_id": child_native_id, \
456-                    "node_id": node_ids[child_native_id], \
\-- \
460-                "edge_ordinal": edge_ordinal, \
461-                "source_locator": edge_source_locator, \
462-                "parser_id": PARSER_ID, \
463-                "parser_version": PARSER_VERSION, \
464-            }) \
465-            edge_ordinal += 1 \
466- \
467-    graph_record = { \
468-        "schema_id": "cics.conversation_graph_record.v1", \
469-        "schema_version": 1, \
470-        "document_id": document_identifier, \
471-        "current_node_id": ( \
472:            node_ids[**current_native_id**] if **current_native_id** is not None else None \
473-        ), \
474-        "source_locator": { \
475-            "locator_type": "conversation", \
476-            "value": conversation_id, \
477-        }, \
478-        "parser_id": PARSER_ID, \
479-        "parser_version": PARSER_VERSION, \
480-        "metadata": { \
481:            "root_node_id": node_ids[**root_native_id**], \
482-            "source_current_node": data.get("current_node"), \
483-        }, \
484-    } \
485- \
486-    validators = load_validators(schema_root, names=PARSER_SCHEMA_NAMES) \
487- \
488-    \_validate_record(validators["source"], source_record, "source") \
489-    \_validate_record(validators["document"], document_record, "document") \
490-    \_validate_record(validators["conversation_graph"], graph_record, "graph") \
491- \
492-    for index, record in enumerate(message_records): \
493-        \_validate_record(validators["message"], record, f"message[{index}]") \
494-    for index, record in enumerate(node_records): \
495-        \_validate_record(validators["graph_node"], record, f"node[{index}]") \
496-    for index, record in enumerate(edge_records): \
497-        \_validate_record(validators["graph_edge"], record, f"edge[{index}]") \
498- \
499-    validate_conversation_graph(graph_record, node_records, message_records) \
500-    validate_mapping_tree_projection(graph_record, node_records, message_records) \
501-    validate_graph_edges(graph_record, node_records, message_records, edge_records) \
502- \
503-    report = { \
504-        "conversation_id": conversation_id, \
505-        "document_id": document_identifier, \
506-        "source_id": source_identifier, \
507-        "mapping_node_count": len(node_records), \
508-        "message_count": len(message_records), \
509-        "structural_node_count": len(node_records) - len(message_records), \
510-        "edge_count": len(edge_records), \
511-        "role_counts": dict(sorted(role_counts.items())), \
512-        "content_type_counts": dict(sorted(content_type_counts.items())), \
513-        "content_projection_policy": CONTENT_PROJECTION_POLICY, \
514-        "parser_id": PARSER_ID, \
515-        "parser_version": PARSER_VERSION, \
516-    }\
&#x20;\
&#x20;

## Assistant

The parser behavior is now established:

- `_validate_native_tree()` validates the source mapping.
- `_ordered_node_ids()` provides deterministic tree traversal order.
- A missing or empty `current_node` becomes `None`.
- A nonempty current-node reference absent from the mapping is rejected.
- Message and graph-node records share the same deterministic traversal order.
- Structural nodes are preserved even when they have no message.

This supports a clean separation:

1. **Active-path selection:** graph ancestry from `current_node_id`.
2. **Message selection:** resolve path nodes to messages; retain `user` and `assistant`.
3. **Chunk construction:** group adjacent conversational turns into bounded windows, retaining ordered message spans and exact content offsets.

I recommend treating a null current node as **no active branch**, not silently indexing the whole conversation. Preserve the document in the corpus, but produce zero chat chunks and report the reason.

One final inspection before we define the window policy: we need to see the exact implementations of the tree traversal helpers and the existing chunk record schema together with the config model.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -A100 '^def _validate_native_tree\|^def _ordered_node_ids' src/cics/ingestion/chatgpt_export.py && printf '\n=== CHUNK RECORD SCHEMA ===\n' && cat schemas/chunk_record_v1.json && printf '\n=== CHUNKING CONFIG ===\n' && grep -n -A35 -B8 'ChunkingConfig\|chunking_policy_projection' src/cics/config/models.py
```

This should give us enough to write a precise chunking contract and tests before implementation.

## User

111:**def \_ordered_node_ids**(mapping: dict[str, Any], root_id: str) -> list[str]\: \
112-    """Return deterministic pre-order DFS, preserving native child ordering.""" \
113-    ordered: list[str] = [] \
114-    visited: set[str] = set() \
115-    stack = [root_id] \
116- \
117-    while stack: \
118-        current = stack.pop() \
119-        if current in visited: \
120-            raise ChatGPTExportError(f"Cycle or repeated node encountered: {current!r}") \
121-        visited.add(current) \
122-        ordered.append(current) \
123-        children = mapping[current].get("children", []) \
124-        stack.extend(reversed(children)) \
125- \
126-    if len(visited) != len(mapping): \
127-        missing = sorted(set(mapping) - visited) \
128-        raise ChatGPTExportError( \
129-            f"Mapping contains nodes unreachable from its root: {missing[:10]!r}" \
130-        ) \
131-    return ordered \
132- \
133- \
134:**def \_validate_native_tree**(mapping: dict[str, Any]) -> str: \
135-    roots = [] \
136-    for native_id, node in mapping.items(): \
137-        if not isinstance(native_id, str) or not native_id: \
138-            raise ChatGPTExportError("Mapping contains an empty or non-string node ID.") \
139-        if not isinstance(node, dict): \
140-            raise ChatGPTExportError(f"Mapping node {native_id!r} is not an object.") \
141- \
142-        parent = node.get("parent") \
143-        children = node.get("children", []) \
144-        if parent in (None, ""): \
145-            roots.append(native_id) \
146-        elif not isinstance(parent, str) or parent not in mapping: \
147-            raise ChatGPTExportError( \
148-                f"Node {native_id!r} has an unresolved native parent {parent!r}." \
149-            ) \
150-        if not isinstance(children, list): \
151-            raise ChatGPTExportError( \
152-                f"Node {native_id!r} has a non-list children field." \
153-            ) \
154-        if any(not isinstance(child, str) or not child for child in children): \
155-            raise ChatGPTExportError( \
156-                f"Node {native_id!r} contains an invalid child reference." \
157-            ) \
158-        if len(children) != len(set(children)): \
159-            raise ChatGPTExportError( \
160-                f"Node {native_id!r} contains duplicate child references." \
161-            ) \
162- \
163-        for child in children: \
164-            if child not in mapping: \
165-                raise ChatGPTExportError( \
166-                    f"Node {native_id!r} has an unresolved child {child!r}." \
167-                ) \
168-            if mapping[child].get("parent") != native_id: \
169-                raise ChatGPTExportError( \
170-                    f"Parent/child relationship is not reciprocal: " \
171-                    f"{native_id!r} -> {child!r}." \
172-                ) \
173- \
174-        if parent not in (None, ""): \
175-            if native_id not in mapping[parent].get("children", []): \
176-                raise ChatGPTExportError( \
177-                    f"Child/parent relationship is not reciprocal: " \
178-                    f"{parent!r} -> {native_id!r}." \
179-                ) \
180- \
181-    if len(roots) != 1: \
182-        raise ChatGPTExportError( \
183-            f"Expected exactly one mapping root; found {len(roots)}." \
184-        ) \
185-    return roots[0] \
186- \
187- \
188-def parse_export_bytes( \
189-    raw_bytes: bytes, \
190-    \*, \
191-    observed_name: str | None = None, \
192-    schema_root: Path | None = None, \
193-) -> ParsedConversation: \
194-    """Parse one exact raw export payload into validated CICS records.""" \
195-    if not isinstance(raw_bytes, bytes) or not raw_bytes: \
196-        raise ChatGPTExportError("Input must be non-empty raw bytes.") \
197- \
198-    try: \
199-        data = json.loads(raw_bytes.decode("utf-8")) \
200-    except (UnicodeDecodeError, json.JSONDecodeError) as exc: \
201-        raise ChatGPTExportError("Input is not valid UTF-8 JSON.") from exc \
202- \
203-    if not isinstance(data, dict): \
204-        raise ChatGPTExportError("Conversation export root must be a JSON object.") \
205- \
206-    conversation_id = data.get("conversation_id") \
207-    if not isinstance(conversation_id, str) or not conversation_id: \
208-        raise ChatGPTExportError("Export is missing a valid conversation_id.") \
209- \
210-    mapping = data.get("mapping") \
211-    if not isinstance(mapping, dict) or not mapping: \
212-        raise ChatGPTExportError("Export is missing a non-empty mapping object.") \
213- \
214-    root_native_id = \_validate_native_tree(mapping) \
215-    ordered_native_ids = \_ordered_node_ids(mapping, root_native_id) \
216- \
217-    current_native_id = data.get("current_node") \
218-    if current_native_id in (None, ""): \
219-        current_native_id = None \
220-    elif current_native_id not in mapping: \
221-        raise ChatGPTExportError( \
222-            f"Current node {current_native_id!r} is absent from mapping." \
223-        ) \
224- \
225-    exact_hash = blake3_hex(raw_bytes) \
226-    source_identifier = source_id(SOURCE_FORMAT, raw_bytes) \
227-    document_identifier = document_id_from_native( \
228-        SOURCE_FORMAT, \
229-        "conversation", \
230-        conversation_id, \
231-    ) \
232- \
233-    source_record = { \
234-        "schema_id": "cics.source_record.v1", \
&#x20;\
\=== CHUNK RECORD SCHEMA === \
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
&#x20;\
\=== CHUNKING CONFIG === \
17- \
18- \
19-@dataclass(frozen=True) \
20-class CorpusConfig: \
21-    manifests_root: Path \
22- \
23- \
24-@dataclass(frozen=True) \
25:class **ChunkingConfig**: \
26-    chunker_id: str \
27-    chunker_version: str \
28- \
29- \
30-@dataclass(frozen=True) \
31-class EmbeddingsConfig: \
32-    model_id: str \
33-    model_revision: str | None \
34-    vector_dimension: int \
35-    vector_dtype: str \
36-    device: str \
37-    normalize: bool \
38- \
39- \
40-@dataclass(frozen=True) \
41-class VectorStoreConfig: \
42-    provider: str \
43-    host: str \
44-    port: int \
45-    collection_logical_name: str \
46-    distance_metric: str \
47- \
48- \
49-@dataclass(frozen=True) \
50-class RegistryConfig: \
51-    policy_path: Path \
52- \
53- \
54-@dataclass(frozen=True) \
55-class RuntimeConfig: \
56-    checkpoint_root: Path \
57-    log_root: Path \
58- \
59- \
60-@dataclass(frozen=True) \
61-class CICSConfig: \
62-    paths: PathsConfig \
63-    artifacts: ArtifactsConfig \
64-    corpus: CorpusConfig \
65:    chunking: **ChunkingConfig** \
66-    embeddings: EmbeddingsConfig \
67-    vector_store: VectorStoreConfig \
68-    registry: RegistryConfig \
69-    runtime: RuntimeConfig \
70- \
71:    def **chunking_policy_projection**(self) -> dict[str, object]\: \
72-        """Return chunking settings that affect chunk output identity.""" \
73- \
74-        return { \
75-            "chunker_id": self.chunking.chunker_id, \
76-            "chunker_version": self.chunking.chunker_version, \
77-        } \
78- \
79-    def embedding_policy_projection(self) -> dict[str, object]\: \
80-        """Return embedding settings that affect generated vector identity.""" \
81- \
82-        return { \
83-            "model_id": self.embeddings.model_id, \
84-            "model_revision": self.embeddings.model_revision, \
85-            "vector_dimension": self.embeddings.vector_dimension, \
86-            "vector_dtype": self.embeddings.vector_dtype, \
87-            "normalize": self.embeddings.normalize, \
88-        } \
89- \
90-    def vector_store_policy_projection(self) -> dict[str, object]\: \
91-        """Return vector-store semantics that affect retrieval behavior.""" \
92- \
93-        return { \
94-            "distance_metric": self.vector_store.distance_metric, \
95-        } \
96- \
97-    def processing_policy_projection(self) -> dict[str, object]\: \
98-        """Return the composed output-semantic policy for canonical hashing. \
99- \
100-        Deployment paths, hosts, ports, device selection, checkpoints, and logs \
101-        are deliberately excluded. \
102-        """ \
103- \
104-        return { \
105:            "chunking": self.**chunking_policy_projection**(), \
106-            "embeddings": self.embedding_policy_projection(), \
107-            "vector_store": self.vector_store_policy_projection(), \
108-        }\
&#x20;\
&#x20;

## Assistant

We now have enough to establish the first implementation contract. The existing chunk record schema and `chunk_id()` function support it without changing chunk identity.

### Proposed CICS chat chunking policy

| Concern | Rule |
|---|---|
| Corpus scope | Validated ChatGPT export documents |
| Branch selection | Root-to-`current_node_id` ancestry |
| Null current node | Zero chunks; report `no_active_branch` |
| Roles | `user` and `assistant` only |
| Turn grouping | User message plus its following assistant response(s) |
| Windowing | Hybrid: group complete adjacent turns, then split oversized groups into bounded overlapping windows |
| Source spans | Ordered message IDs with end-exclusive Unicode codepoint offsets |
| Content hash | BLAKE3 of exact UTF-8 chunk content |
| Identity | Existing `chunk_id()` |
| Ordering | `(document_id, chunk_ordinal, chunk_id)` |

A structural node with no message remains part of path traversal but contributes no chunk content.

### One design choice remains

The recovered notes mention token-sized windows, but the existing project has no tokenizer dependency. I recommend beginning with deterministic character windows, explicitly labeled as character-based—not pretending character counts are token counts. We can later add a tokenizer as a versioned policy change.

My proposed initial limits are:

- Maximum chunk content: **4,000 Unicode codepoints**
- Overlap: **400 codepoints**
- Preserve complete turns whenever they fit.
- Split oversized turns at message boundaries first, then at content boundaries when necessary.
- Never lose or duplicate source provenance when overlap is applied.

**Do you want me to proceed with these initial limits, or do you want a different chunk size and overlap?**

## User

pros/cons?

## Assistant

The main trade-off is between **implementation simplicity and retrieval quality**. Character-based chunking is easier to make deterministic and test, but token-based chunking aligns more closely with the limits and behavior of embedding models.

## 1. Character-based windows

Proposed: 4,000 characters, 400-character overlap.

**Pros**
- No additional dependencies or tokenizer downloads.
- Deterministic across machines and environments.
- Fast and straightforward to test.
- Exact character offsets map naturally to your `source_spans`.
- Easy to reproduce and audit.
- Chunk policy remains relatively simple.

**Cons**
- Characters are not tokens. 4,000 characters can represent substantially different token counts depending on content.
- Code, URLs, JSON, and non-English text have different token densities.
- A chunk can exceed an embedding model's input limit.
- Character boundaries can split sentences, code blocks, or semantic units.
- A fixed overlap may be too large or too small for different content.

**Best suited for:** an initial reliable chunking implementation where deterministic provenance is the priority.

## 2. Token-based windows

For example, 1,000 tokens with 100-token overlap.

**Pros**
- Aligns chunk size with embedding model input limits.
- More consistent semantic payload size.
- Better control over embedding truncation.
- More predictable retrieval payloads.

**Cons**
- Requires a tokenizer and its version to be managed.
- Tokenization can differ between embedding models.
- More complex offset mapping: token boundaries must map back to character offsets in original message content.
- Additional dependencies and potentially larger installations.
- Changing tokenizer versions can change chunk identities.

**Best suited for:** a mature pipeline where the embedding model and tokenizer are established.

## 3. Hybrid turn windows

This is the approach I recommend retaining regardless of the size metric.

Rather than simply slicing a conversation into consecutive windows:

1. Identify the active conversation branch.
2. Group messages into conversational turns.
3. Keep complete turns together when they fit.
4. Combine adjacent turns into a chunk up to the configured limit.
5. Split oversized turns only when necessary.
6. Include controlled overlap to retain context.

**Pros**
- Preserves question-and-answer relationships.
- Better conversational context for retrieval.
- Avoids arbitrary boundaries between a user's question and the assistant's answer.
- Supports precise message-level provenance.
- Works with either character or token limits.

**Cons**
- More complicated than fixed windows.
- Requires explicit rules for tool messages, consecutive user messages, and assistant continuations.
- Large assistant responses may still need splitting.
- Overlap can create redundant retrieval results.

## 4. Comparison

| Criterion | Character | Token | Hybrid turn structure |
|---|---|---|---|
| Determinism | Excellent | Excellent if tokenizer pinned | Excellent if rules fixed |
| Implementation complexity | Low | Medium-high | Medium-high |
| Embedding limit control | Indirect | Direct | Depends on metric |
| Conversation context | Weak alone | Weak alone | Strong |
| Provenance accuracy | Strong | Strong, more complex offsets | Strong |
| Dependency burden | Minimal | Tokenizer required | Minimal additional burden |

## My recommendation for CICS

<badge color="success">Recommended</badge> **Hybrid turn windows with character-based limits for the first version.**

Use:

- 4,000-character maximum
- 400-character overlap
- Complete-turn preservation where possible
- Message-boundary splitting before intra-message splitting
- End-exclusive Unicode codepoint offsets
- A versioned policy containing every setting that affects chunk output

There is one adjustment I'd make to the earlier proposal: don't blindly overlap 400 characters across every chunk. Prefer overlap at meaningful message or sentence boundaries, with a hard maximum. That avoids carrying half a sentence or an unrelated assistant response into the next chunk.

### Longer-term architecture

Keep the segmentation algorithm independent of its size metric:

```text
Active branch
     ↓
Turn construction
     ↓
Window planner
     ↓
Character or token budget
     ↓
Source span projection
     ↓
Chunk identity
     ↓
Canonical chunk manifest
```

That lets us introduce token-based sizing later without rebuilding active-branch selection, turn construction, provenance, or manifest handling.

**One important consideration:** before embedding begins, we should verify actual chunk token counts against the selected embedding model's context limit. Character-based sizing is not sufficient protection against truncation.
