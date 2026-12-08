# Explain Data Export (43)

- Conversation ID: `6b0b5aa4-9058-83e8-9f4c-2d640eb5aa64`
- Exported: 2026-12-08T21:59:05.477Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

You're right. I misread that. You were waiting for me to give you the next step, not asking to pause.

Let's keep moving toward the first valid CICS chunk manifest.

**Next command — inspect the current source-to-chunk implementation mapping:**

```bash
sed -n '1,280p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

We've already reviewed much of this document, so don't rerun it if you still have the relevant sections available. Instead, send me the section that maps schemas to source modules and identifies the remaining implementation gaps.

I'll use what we've already established and avoid making you repeat work.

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
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This is enough to continue. The paste cuts off partway through the graph-node record definition, but we have already reviewed the remaining contract sections, including chunk, embedding, vector, artifact, validation, and promotion requirements. No need to repeat the document.

The key dependency is now clear: **we need to verify the actual source, document, and message schemas against their contractual definitions before implementing the parser.** Those three records are the minimum normalized corpus foundation for chunking. Graph records must be emitted and validated alongside them for ChatGPT sources.

**Next command — show the three upstream schemas:**

```bash
cat schemas/source_record_v1.json schemas/document_record_v1.json schemas/message_record_v1.json
```

I'll compare their actual fields and constraints against the contract, identify concrete gaps, and then move to the parser implementation boundary. No more donor inventory for its own sake.

## User

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Source Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.source_record.v1"},
    "schema_version": {"const": 1},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "source_format": {"type": "string", "minLength": 1},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "byte_length": {"type": "integer", "minimum": 0},
    "media_type": {"type": "string", "minLength": 1},
    "observed_name": {"type": "string", "minLength": 1},
    "created_at_source": {"type": "string", "format": "date-time"},
    "registration_notes": {"type": "string"}
  },
  "required": ["schema_id", "schema_version", "source_id", "source_format", "content_hash", "byte_length"],
  "additionalProperties": false
}
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Document Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.document_record.v1"},
    "schema_version": {"const": 1},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "document_type": {"type": "string", "minLength": 1},
    "parser_id": {"type": "string", "minLength": 1},
    "parser_version": {"type": "string", "minLength": 1},
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {"type": "string", "minLength": 1},
        "value": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    "native_document_id": {"type": "string", "minLength": 1},
    "title": {"type": "string"},
    "created_at": {"type": "string", "format": "date-time"},
    "updated_at": {"type": "string", "format": "date-time"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "document_id", "source_id", "document_type", "parser_id", "parser_version", "source_locator"],
  "additionalProperties": false
}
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

## Assistant

The three upstream schemas are structurally close to the contract. They provide the fields needed to represent immutable source bytes, parsed documents, and normalized messages without embedding filesystem paths into canonical identity.

There is no reason to rewrite these schemas wholesale. I see a few specific issues worth resolving before parser implementation.

### Schema review

| Schema | Assessment |
|---|---|
| `source_record_v1` | Required fields and content-addressed source identity are aligned |
| `document_record_v1` | Required identity and parser provenance are aligned |
| `message_record_v1` | Required identity, ordering, content hash, and source traceability are aligned |

**Three implementation constraints matter:**

1. `source_order` is nonnegative, but the parser must define exactly how it is assigned. It must be deterministic and independent of dictionary iteration accidents.
2. `role` is an unrestricted string. The parser must enforce a controlled role vocabulary; schema validation alone will not prevent unknown roles from being silently misclassified.
3. `parent_message_id` is nullable, but a ChatGPT graph can contain structural nodes and branching relationships that cannot always be represented by one message-parent field. The graph records remain authoritative for topology.

One additional check is necessary before writing the parser: confirm the exact graph-record fields it must emit. We have already verified the graph validator, so this is a contract comparison—not another general audit.

**Next command:**

```bash
cat schemas/conversation_graph_record_v1.json schemas/graph_node_record_v1.json schemas/graph_edge_record_v1.json
```

After that, we can define the parser's input/output contract and implement the first ingestion path: source → document → messages + graph → validated canonical manifests. That is the shortest defensible route to chunking.

## User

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
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Graph Edge Record v1",
  "type": "object",
  "properties": {
    "schema_id": {
      "const": "cics.graph_edge_record.v1"
    },
    "schema_version": {
      "const": 1
    },
    "edge_id": {
      "type": "string",
      "pattern": "^edge_[a-f0-9]{64}$"
    },
    "document_id": {
      "type": "string",
      "pattern": "^doc_[a-f0-9]{64}$"
    },
    "native_edge_id": {
      "type": "string",
      "minLength": 1
    },
    "relationship_type": {
      "type": "string",
      "minLength": 1
    },
    "source_endpoint": {
      "$ref": "#/$defs/endpoint"
    },
    "target_endpoint": {
      "$ref": "#/$defs/endpoint"
    },
    "edge_ordinal": {
      "type": "integer",
      "minimum": 0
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
  "$defs": {
    "endpoint": {
      "type": "object",
      "properties": {
        "native_node_id": {
          "type": "string",
          "minLength": 1
        },
        "node_id": {
          "type": ["string", "null"],
          "pattern": "^node_[a-f0-9]{64}$"
        },
        "resolution_status": {
          "type": "string",
          "enum": ["resolved", "unresolved", "ambiguous"]
        },
        "candidate_node_ids": {
          "type": "array",
          "items": {
            "type": "string",
            "pattern": "^node_[a-f0-9]{64}$"
          },
          "uniqueItems": true
        }
      },
      "required": [
        "native_node_id",
        "node_id",
        "resolution_status",
        "candidate_node_ids"
      ],
      "additionalProperties": false
    }
  },
  "required": [
    "schema_id",
    "schema_version",
    "edge_id",
    "document_id",
    "relationship_type",
    "source_endpoint",
    "target_endpoint",
    "edge_ordinal",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}

## Assistant

These graph schemas confirm that CICS can preserve the native conversation structure without flattening it into message-parent relationships.

### Graph schema assessment

- **Conversation graph:** one envelope per document, with a nullable current-node pointer.
- **Graph nodes:** every native node is retained, including structural nodes with no message. Parent, child, and message references are explicit.
- **Graph edges:** preserve relationship type, endpoint native IDs, resolution status, candidate nodes, source order, and provenance.

The combination is important: node parent/child fields provide a convenient topology projection, while edge records preserve explicit relationships and unresolved or ambiguous endpoints. The validator can check both without forcing every graph into a tree.

One schema detail needs attention in the parser: `native_edge_id` is optional in the identity contract, but the edge schema does not require it. That is appropriate. The parser must not invent native edge IDs when the source format has none; it should use the deterministic fallback supported by `edge_id()`.

## We can move from schema review to parser design

The production package currently has identity and graph validation, but no ingestion parser. The next step is to establish whether the extracted conversation files share the structure we observed in the sample—or whether the parser needs format variants.

I don't want to write a parser around one conversation and discover later that it silently drops other message or content types.

**Run this read-only structural profile across the extracted corpus:**

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

root = Path("extracted_chats")
files = sorted(root.glob("*.raw.json"))

print(f"Files: {len(files)}")
root_shapes = Counter()
part_types = Counter()
authors = Counter()
channels = Counter()
content_types = Counter()
mapping_shapes = Counter()
errors = []

for path in files:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        root_shapes[tuple(sorted(data.keys()))] += 1

        mapping = data.get("mapping", {})
        if not isinstance(mapping, dict):
            errors.append((path.name, "mapping is not an object"))
            continue

        for node in mapping.values():
            if not isinstance(node, dict):
                errors.append((path.name, "non-object mapping node"))
                continue

            message = node.get("message")
            if message is None:
                mapping_shapes["structural_node"] += 1
                continue
            if not isinstance(message, dict):
                errors.append((path.name, "non-object message"))
                continue

            mapping_shapes["message_node"] += 1
            author = message.get("author") or {}
            authors[str(author.get("role"))] += 1
            channels[str(message.get("channel"))] += 1

            content = message.get("content") or {}
            content_types[str(content.get("content_type"))] += 1
            parts = content.get("parts", [])
            if isinstance(parts, list):
                for part in parts:
                    part_types[type(part).__name__] += 1
            else:
                part_types["non-list-parts"] += 1

    except Exception as exc:
        errors.append((path.name, f"{type(exc).__name__}: {exc}"))

print("\nMAPPING NODES:", dict(mapping_shapes))
print("AUTHOR ROLES:", dict(authors))
print("CHANNELS:", dict(channels))
print("CONTENT TYPES:", dict(content_types))
print("PART VALUE TYPES:", dict(part_types))
print("ROOT SHAPE VARIANTS:", len(root_shapes))
print("ERRORS:", len(errors))
for name, error in errors[:20]:
    print(f"  {name}: {error}")
PY
```

This reports structural metadata only, not conversation text. With that result, I can define the parser's supported input variants and preservation rules, then move directly into implementation and tests.

## User

Files: 28

MAPPING NODES: {'message_node': 2945, 'structural_node': 28}
AUTHOR ROLES: {'user': 911, 'assistant': 1853, 'tool': 139, 'system': 42}
CHANNELS: {'None': 1989, 'final': 905, 'commentary': 51}
CONTENT TYPES: {'text': 1871, 'multimodal_text': 81, 'thoughts': 448, 'reasoning_recap': 414, 'code': 95, 'model_editable_context': 11, 'tether_browsing_display': 17, 'execution_output': 8}
PART VALUE TYPES: {'str': 1971, 'dict': 60}
ROOT SHAPE VARIANTS: 2
ERRORS: 0

## Assistant

This corpus profile gives us the evidence needed to stop treating the sample conversation as representative and define the parser against the actual 28-file corpus.

<badge color="success">28 files structurally readable</badge>

The scan found:

- 2,945 mapping nodes: 2,917 message-bearing and 28 structural.
- 2,945 messages across four roles: user, assistant, tool, and system.
- Eight content types, not just ordinary text.
- 60 dictionary-valued content parts, alongside 1,971 string-valued parts.
- Two root-object shape variants.
- Zero parsing or structural errors in this scan.

The key implication: **we must preserve the source message records independently of the text selected for chunking.** `thoughts`, `reasoning_recap`, tool output, multimodal content, and other types cannot simply be flattened into ordinary assistant text or silently discarded.

Before defining normalization rules, we need one more focused profile: identify what those two root variants and dictionary-valued parts actually contain. This determines whether the parser can use one path or needs explicit handling for multimodal and paginated records.

**Run this read-only command:**

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

files = sorted(Path("extracted_chats").glob("*.raw.json"))

root_keys = Counter()
root_variants = {}
content_by_role = Counter()
part_dict_keys = Counter()
part_dict_types = Counter()
message_field_presence = Counter()
author_name_types = Counter()
recipient_types = Counter()
mapping_node_field_sets = Counter()

for path in files:
    data = json.loads(path.read_text(encoding="utf-8"))
    keys = tuple(sorted(data.keys()))
    root_keys[keys] += 1
    root_variants.setdefault(keys, path.name)

    for node in data.get("mapping", {}).values():
        if not isinstance(node, dict):
            continue

        mapping_node_field_sets[tuple(sorted(node.keys()))] += 1
        message = node.get("message")
        if not isinstance(message, dict):
            continue

        author = message.get("author") or {}
        role = str(author.get("role"))
        content = message.get("content") or {}
        content_type = str(content.get("content_type"))
        content_by_role[(role, content_type)] += 1

        message_field_presence.update(message.keys())
        author_name_types[type(author.get("name")).__name__] += 1
        recipient_types[type(message.get("recipient")).__name__] += 1

        parts = content.get("parts", [])
        if isinstance(parts, list):
            for part in parts:
                if isinstance(part, dict):
                    part_dict_keys.update(part.keys())
                    part_dict_types.update(
                        [f"{key}={type(value).__name__}" for key, value in part.items()]
                    )

print("ROOT VARIANTS:")
for keys, count in root_keys.items():
    print(f"  {count} files; example={root_variants[keys]}")
    print(f"  keys={keys}")

print("\nMAPPING NODE FIELD SETS:")
for fields, count in mapping_node_field_sets.items():
    print(f"  {count}: {fields}")

print("\nCONTENT TYPES BY ROLE:")
for (role, content_type), count in sorted(content_by_role.items()):
    print(f"  {role}/{content_type}: {count}")

print("\nMESSAGE FIELD PRESENCE:")
for field, count in sorted(message_field_presence.items()):
    print(f"  {field}: {count}")

print("\nAUTHOR NAME VALUE TYPES:", dict(author_name_types))
print("RECIPIENT VALUE TYPES:", dict(recipient_types))
print("DICTIONARY PART KEYS:", dict(part_dict_keys))
print("DICTIONARY PART FIELD TYPES:", dict(part_dict_types))
PY
```

This will let us define preservation rules without exposing message content. Then we move to the parser contract and implementation—not another broad inventory.

## User

ROOT VARIANTS:
  18 files; example=CICS - IMP - Execution _ Debug _ “Do the Work”_69b21333-ddec-832e-b489-1650953c426b.raw.json
  keys=('async_status', 'atlas_mode_enabled', 'blocked_urls', 'context_scopes', 'context_truncation_continuation', 'conversation_id', 'conversation_origin', 'conversation_template_id', 'create_time', 'current_node', 'default_model_slug', 'disabled_tool_ids', 'gizmo_id', 'gizmo_type', 'is_archived', 'is_do_not_remember', 'is_read_only', 'is_starred', 'is_study_mode', 'is_temporary_chat', 'mapping', 'memory_scope', 'moderation_results', 'owner', 'pinned_time', 'plugin_ids', 'safe_urls', 'sugar_item_id', 'sugar_item_visible', 'title', 'update_time', 'voice')
  10 files; example=CICS Index Continuation_69b2470e-8fdc-832e-800f-c0f8c7130db8.raw.json
  keys=('__paginatedConversationPage', 'async_status', 'atlas_mode_enabled', 'blocked_urls', 'context_scopes', 'context_truncation_continuation', 'conversation_id', 'conversation_origin', 'conversation_template_id', 'create_time', 'current_node', 'default_model_slug', 'disabled_tool_ids', 'gizmo_id', 'gizmo_type', 'is_archived', 'is_do_not_remember', 'is_read_only', 'is_starred', 'is_study_mode', 'is_temporary_chat', 'mapping', 'memory_scope', 'moderation_results', 'owner', 'pinned_time', 'plugin_ids', 'safe_urls', 'sugar_item_id', 'sugar_item_visible', 'title', 'update_time', 'voice')

MAPPING NODE FIELD SETS:
  2963: ('children', 'id', 'message', 'parent')
  10: ('children', 'id', 'parent')

CONTENT TYPES BY ROLE:
  assistant/code: 61
  assistant/model_editable_context: 11
  assistant/reasoning_recap: 414
  assistant/text: 921
  assistant/thoughts: 446
  system/text: 42
  tool/code: 34
  tool/execution_output: 8
  tool/multimodal_text: 22
  tool/tether_browsing_display: 17
  tool/text: 56
  tool/thoughts: 2
  user/multimodal_text: 59
  user/text: 852

MESSAGE FIELD PRESENCE:
  author: 2945
  channel: 2945
  content: 2945
  create_time: 2945
  end_turn: 2945
  id: 2945
  metadata: 2945
  recipient: 2945
  status: 2945
  update_time: 2945
  weight: 2945

AUTHOR NAME VALUE TYPES: {'NoneType': 2806, 'str': 139}
RECIPIENT VALUE TYPES: {'str': 2945}
DICTIONARY PART KEYS: {'asset_pointer': 60, 'content_type': 60, 'fovea': 60, 'height': 60, 'metadata': 60, 'size_bytes': 60, 'width': 60}
DICTIONARY PART FIELD TYPES: {'asset_pointer=str': 60, 'content_type=str': 60, 'fovea=NoneType': 60, 'height=int': 60, 'metadata=dict': 60, 'size_bytes=int': 60, 'width=int': 60}

## Assistant

This profile resolves the two root variants and the raw node/message shape. We now have enough structural evidence to define the parser's input contract without inspecting message text.

**Key findings**

- **28 files:** 18 standard roots and 10 roots with the additional `__paginatedConversationPage` field. Both contain the same core conversation fields, including `conversation_id`, `current_node`, and `mapping`.
- **2,973 mapping nodes:** 2,963 message-bearing nodes and 10 structural nodes without a `message` field.
- **2,945 messages:** all have the same 11 top-level message fields. No message-field presence variation was found.
- **Four roles:** user, assistant, tool, system. The role/content-type cross-tab shows that content types are not interchangeable across roles.
- **60 dictionary-valued content parts:** all share the same seven keys. They represent asset references and metadata, not ordinary text.
- **Recipient:** always a string, including messages where it may be empty. **Author name:** null in 2,806 messages and a string in 139.

Correction to the earlier arithmetic: the corpus has **2,945 messages plus 28 structural nodes**, for 2,973 mapping nodes total.

The parser should therefore preserve **all 2,945 messages as records**, including non-text content types. Chunk eligibility must be a separate policy decision; parsing must not silently discard tool, system, reasoning, or multimodal records.

The 60 dictionary parts should remain structured source data. Their asset pointers and metadata must not be flattened into user-facing text or treated as filesystem paths.

**Next: inspect the existing chunk-record contract and hashing primitives.** Run this from the CICS repository root:

```bash
printf '%s\n' '=== CHUNK RECORD SCHEMA ==='
cat schemas/chunk_record_v1.json
printf '%s\n' '=== PROVENANCE HASHING ==='
cat src/cics/provenance/hashing.py
```

That gives us the exact constraints for chunk spans and canonical manifest hashing before we define the parser's normalized message representation.

## User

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
\=== PROVENANCE HASHING === \
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Any \
&#x20;\
import blake3 \
&#x20;\
&#x20;\
HASH_HEX_LENGTH = 64 \
&#x20;\
&#x20;\
def blake3_hex(data: bytes) -> str: \
&#x20;   return blake3.blake3(data).hexdigest() \
&#x20;\
&#x20;\
def hash_file(path: str | Path, \*, chunk_size: int = 1024 \* 1024) -> str: \
&#x20;   resolved = Path(path).expanduser().resolve() \
&#x20;   if not resolved.is_file(): \
&#x20;       raise ValueError(f"Not a file: {resolved}") \
&#x20;\
&#x20;   digest = blake3.blake3() \
&#x20;   with resolved.open("rb") as handle: \
&#x20;       for chunk in iter(lambda: handle.read(chunk_size), b""): \
&#x20;           digest.update(chunk) \
&#x20;   return digest.hexdigest() \
&#x20;\
&#x20;\
def canonical_json_bytes(value: Any) -> bytes: \
&#x20;   """Serialize a policy/identity projection deterministically. \
&#x20;\
&#x20;   Record manifests use their schema-defined field order. This helper is for \
&#x20;   hash projections whose contract declares object-key order insignificant. \
&#x20;   """ \
&#x20;\
&#x20;   return ( \
&#x20;       json.dumps( \
&#x20;           value, \
&#x20;           ensure_ascii=False, \
&#x20;           sort_keys=True, \
&#x20;           separators=(",", ":"), \
&#x20;           allow_nan=False, \
&#x20;       ) \
&#x20;       + "\n" \
&#x20;   ).encode("utf-8") \
&#x20;\
&#x20;\
def hash_canonical_json(value: Any) -> str: \
&#x20;   return blake3_hex(canonical_json_bytes(value)) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The chunk schema and hashing module are compatible with the contract. We do not need to redesign either before ingestion.

### What this establishes

1. **Chunk offsets are message-relative.** Each span identifies a `message_id` and a half-open character range (`start_offset`, `end_offset`) within that message's normalized content.
2. **The schema alone cannot validate span integrity.** We still need semantic checks for `start_offset < end_offset`, bounds against message content length, span ordering, and whether concatenated span text reconstructs the chunk content.
3. **Chunk identity is already supported** by the existing `chunk_id()` provenance helper. The identity binds the document, ordered source spans, content hash, chunker version, and policy hash.
4. **Hashing is appropriately separated.** `canonical_json_bytes()` is for policy/identity projections. Manifest records need their own schema-defined field ordering and exact-byte hashing. `hash_file()` is suitable for hashing original source bytes; its resolved path must not become part of a portable record.

### One remaining parser decision

The message schema requires `content` to be a string, while the export contains both string and structured content parts. We need to define how those parts become normalized message content without losing the original structure.

Run this read-only profile. It reports part composition by role and content type, without printing message text or asset pointers:

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

profile = Counter()

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))

    for node in data.get("mapping", {}).values():
        message = node.get("message")
        if not isinstance(message, dict):
            continue

        author = message.get("author") or {}
        content = message.get("content") or {}
        role = str(author.get("role"))
        content_type = str(content.get("content_type"))
        parts = content.get("parts", [])

        if not isinstance(parts, list):
            profile[(role, content_type, "non-list-parts")] += 1
            continue

        strings = sum(isinstance(part, str) for part in parts)
        dictionaries = sum(isinstance(part, dict) for part in parts)
        other = len(parts) - strings - dictionaries

        profile[(role, content_type, f"strings={strings}", f"dicts={dictionaries}", f"other={other}")] += 1

print("PART COMPOSITION BY ROLE / CONTENT TYPE:")
for key, count in sorted(profile.items()):
    print(f"  {count}: {' | '.join(key)}")
PY
```

That is the last corpus-shape check needed before defining the normalized message representation and starting the source/document/message ingestion layer.

## User

PART COMPOSITION BY ROLE / CONTENT TYPE: \
&#x20; 61: assistant | code | strings=0 | dicts=0 | other=0 \
&#x20; 11: assistant | model_editable_context | strings=0 | dicts=0 | other=0 \
&#x20; 414: assistant | reasoning_recap | strings=0 | dicts=0 | other=0 \
&#x20; 921: assistant | text | strings=1 | dicts=0 | other=0 \
&#x20; 446: assistant | thoughts | strings=0 | dicts=0 | other=0 \
&#x20; 42: system | text | strings=1 | dicts=0 | other=0 \
&#x20; 34: tool | code | strings=0 | dicts=0 | other=0 \
&#x20; 8: tool | execution_output | strings=0 | dicts=0 | other=0 \
&#x20; 22: tool | multimodal_text | strings=2 | dicts=0 | other=0 \
&#x20; 17: tool | tether_browsing_display | strings=0 | dicts=0 | other=0 \
&#x20; 56: tool | text | strings=1 | dicts=0 | other=0 \
&#x20; 2: tool | thoughts | strings=0 | dicts=0 | other=0 \
&#x20; 3: user | multimodal_text | strings=0 | dicts=1 | other=0 \
&#x20; 55: user | multimodal_text | strings=1 | dicts=1 | other=0 \
&#x20; 1: user | multimodal_text | strings=1 | dicts=2 | other=0 \
&#x20; 852: user | text | strings=1 | dicts=0 | other=0 \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This confirms the important distinction: the export's `content_type` is not a guarantee that `parts` contains text.

- The 921 assistant text messages, 42 system text messages, and 56 tool text messages each have one string part.
- The 22 tool multimodal-text messages have two string parts each.
- The 59 user multimodal-text messages contain 60 structured asset parts in total, alongside zero or one text part.
- The other 1,015 messages have empty `parts` arrays.

So we should **not** turn empty parts into fabricated text, nor serialize asset pointers into retrieval content. The parser must preserve the original content type and source structure independently of the text eligible for chunking.

Before locking the normalization rule, we need to establish whether the empty-part content types carry meaningful data elsewhere in their `content` objects.

Run this read-only inspection:

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

content_shapes = Counter()
content_field_types = Counter()
metadata_keys = Counter()

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))

    for node in data.get("mapping", {}).values():
        message = node.get("message")
        if not isinstance(message, dict):
            continue

        content = message.get("content")
        if not isinstance(content, dict):
            continue

        role = str((message.get("author") or {}).get("role"))
        content_type = str(content.get("content_type"))

        content_shapes[(role, content_type, tuple(sorted(content.keys())))] += 1

        for key, value in content.items():
            if key != "parts":
                content_field_types[(role, content_type, key, type(value).__name__)] += 1

        metadata = message.get("metadata")
        if isinstance(metadata, dict):
            metadata_keys[(role, content_type, tuple(sorted(metadata.keys())))] += 1

print("CONTENT OBJECT SHAPES:")
for (role, kind, keys), count in sorted(content_shapes.items()):
    print(f"  {count}: {role}/{kind}: {keys}")

print("\nNON-PART CONTENT FIELD TYPES:")
for (role, kind, key, value_type), count in sorted(content_field_types.items()):
    print(f"  {count}: {role}/{kind}: {key}={value_type}")

print("\nMESSAGE METADATA SHAPES:")
for (role, kind, keys), count in sorted(metadata_keys.items()):
    print(f"  {count}: {role}/{kind}: {keys}")
PY
```

This is the final check before defining the normalized message representation. It will tell us whether `content` can safely hold extracted text while `metadata` preserves the non-text source payload, or whether we need a more explicit preservation field.

## User

CONTENT OBJECT SHAPES: \
&#x20; 61: assistant/code: ('content_type', 'language', 'response_format_name', 'text') \
&#x20; 11: assistant/model_editable_context: ('content_type', 'model_set_context', 'repo_summary', 'repository', 'structured_context') \
&#x20; 414: assistant/reasoning_recap: ('content', 'content_type') \
&#x20; 921: assistant/text: ('content_type', 'parts') \
&#x20; 446: assistant/thoughts: ('content_type', 'source_analysis_msg_id', 'thoughts') \
&#x20; 42: system/text: ('content_type', 'parts') \
&#x20; 34: tool/code: ('content_type', 'language', 'response_format_name', 'text') \
&#x20; 8: tool/execution_output: ('content_type', 'text') \
&#x20; 22: tool/multimodal_text: ('content_type', 'parts') \
&#x20; 17: tool/tether_browsing_display: ('assets', 'content_type', 'result', 'summary', 'tether_id') \
&#x20; 56: tool/text: ('content_type', 'parts') \
&#x20; 2: tool/thoughts: ('content_type', 'source_analysis_msg_id', 'thoughts') \
&#x20; 59: user/multimodal_text: ('content_type', 'parts') \
&#x20; 852: user/text: ('content_type', 'parts') \
&#x20;\
NON-PART CONTENT FIELD TYPES: \
&#x20; 61: assistant/code: content_type=str \
&#x20; 61: assistant/code: language=str \
&#x20; 61: assistant/code: response_format_name=NoneType \
&#x20; 61: assistant/code: text=str \
&#x20; 11: assistant/model_editable_context: content_type=str \
&#x20; 11: assistant/model_editable_context: model_set_context=str \
&#x20; 11: assistant/model_editable_context: repo_summary=NoneType \
&#x20; 11: assistant/model_editable_context: repository=NoneType \
&#x20; 11: assistant/model_editable_context: structured_context=NoneType \
&#x20; 414: assistant/reasoning_recap: content=str \
&#x20; 414: assistant/reasoning_recap: content_type=str \
&#x20; 921: assistant/text: content_type=str \
&#x20; 446: assistant/thoughts: content_type=str \
&#x20; 446: assistant/thoughts: source_analysis_msg_id=str \
&#x20; 446: assistant/thoughts: thoughts=list \
&#x20; 42: system/text: content_type=str \
&#x20; 34: tool/code: content_type=str \
&#x20; 34: tool/code: language=str \
&#x20; 34: tool/code: response_format_name=NoneType \
&#x20; 34: tool/code: text=str \
&#x20; 8: tool/execution_output: content_type=str \
&#x20; 8: tool/execution_output: text=str \
&#x20; 22: tool/multimodal_text: content_type=str \
&#x20; 17: tool/tether_browsing_display: assets=NoneType \
&#x20; 17: tool/tether_browsing_display: content_type=str \
&#x20; 17: tool/tether_browsing_display: result=str \
&#x20; 17: tool/tether_browsing_display: summary=str \
&#x20; 17: tool/tether_browsing_display: tether_id=NoneType \
&#x20; 56: tool/text: content_type=str \
&#x20; 2: tool/thoughts: content_type=str \
&#x20; 2: tool/thoughts: source_analysis_msg_id=str \
&#x20; 2: tool/thoughts: thoughts=list \
&#x20; 59: user/multimodal_text: content_type=str \
&#x20; 852: user/text: content_type=str \
&#x20;\
MESSAGE METADATA SHAPES: \
&#x20; 1: assistant/code: ('async_source', 'can_save', 'chime_version', 'connector_tool_payload', 'cot_version', 'model_slug', 'model_switcher_deny', 'parent_id'\
, 'poll_freshness_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_tit\
le', 'reasoning_titles', 'tool_hide_expanded_content', 'tool_icons', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 7: assistant/code: ('async_source', 'can_save', 'chime_version', 'connector_tool_payload', 'cot_version', 'model_slug', 'model_switcher_deny', 'parent_id'\
, 'poll_freshness_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_tit\
le', 'reasoning_titles', 'tool_icons', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 8: assistant/code: ('async_source', 'can_save', 'chime_version', 'cot_version', 'model_slug', 'model_switcher_deny', 'parent_id', 'poll_freshness_max_mins\
', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', '\
reasoning_titles', 'tool_icons', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 1: assistant/code: ('async_source', 'can_save', 'chime_version', 'cot_version', 'model_slug', 'model_switcher_deny', 'parent_id', 'poll_freshness_max_mins\
', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status', 'turn_exchange_id', \
'working_turn_id') \
&#x20; 3: assistant/code: ('can_save', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', 'hide\_\
inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', 'request_i\
d', 'resolved_model_slug', 'search_display_string', 'search_queries', 'searched_display_string', 'turn_exchange_id') \
&#x20; 38: assistant/code: ('can_save', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', 'hide\
\_inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', 'request\_\
id', 'resolved_model_slug', 'search_display_string', 'search_queries', 'turn_exchange_id') \
&#x20; 3: assistant/code: ('can_save', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', 'hide\_\
inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', 'request_i\
d', 'resolved_model_slug', 'turn_exchange_id') \
&#x20; 11: assistant/model_editable_context: ('can_save', 'default_model_slug', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'request_id', '\
search_result_groups', 'turn_exchange_id') \
&#x20; 4: assistant/reasoning_recap: ('async_source', 'can_save', 'cot_version', 'finished_duration_sec', 'model_slug', 'model_switcher_deny', 'parent_id', 'poll\
\_freshness_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_end_time', 'reasoning_recap_type',\
&#x20;'reasoning_start_time', 'reasoning_status', 'turn_exchange_id', 'working_turn_id') \
&#x20; 2: assistant/reasoning_recap: ('async_source', 'can_save', 'model_switcher_deny', 'parent_id', 'poll_freshness_max_mins', 'poll_interval_ms', 'poll_on_web\
socket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_status', 'turn_exchange_id', 'working_turn_id') \
&#x20; 26: assistant/reasoning_recap: ('can_save', 'default_model_slug', 'disable_turn_actions', 'finished_duration_sec', 'hide_inline_actions', 'message_type', \
'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_end_time', 'reasoning_start_time', 'reasoning_status', 'request_id', 'safe_urls', 'search_resul\
t_groups', 'turn_exchange_id') \
&#x20; 364: assistant/reasoning_recap: ('can_save', 'default_model_slug', 'disable_turn_actions', 'finished_duration_sec', 'hide_inline_actions', 'message_type',\
&#x20;'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_end_time', 'reasoning_start_time', 'reasoning_status', 'request_id', 'search_result_groups', '\
turn_exchange_id') \
&#x20; 6: assistant/reasoning_recap: ('can_save', 'default_model_slug', 'disable_turn_actions', 'finished_duration_sec', 'hide_inline_actions', 'message_type', '\
model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_end_time', 'reasoning_start_time', 'reasoning_status', 'request_id', 'turn_exchange_id') \
&#x20; 9: assistant/reasoning_recap: ('can_save', 'default_model_slug', 'finished_duration_sec', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id'\
, 'reasoning_end_time', 'reasoning_start_time', 'reasoning_status', 'request_id', 'thinking_effort', 'turn_exchange_id') \
&#x20; 3: assistant/reasoning_recap: ('can_save', 'default_model_slug', 'finished_duration_sec', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id'\
, 'reasoning_end_time', 'reasoning_start_time', 'reasoning_status', 'request_id', 'turn_exchange_id') \
&#x20; 10: assistant/text: ('async_source', 'can_save', 'chime_version', 'cot_version', 'disable_turn_actions', 'hide_inline_actions', 'is_thinking_preamble_mess\
age', 'model_slug', 'model_switcher_deny', 'parent_id', 'poll_freshness_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_rec\
onnect_banner', 'reasoning_start_time', 'thinking_effort', 'turn_exchange_id', 'working_turn_id') \
&#x20; 4: assistant/text: ('async_source', 'can_save', 'content_references', 'cot_version', 'model_slug', 'model_switcher_deny', 'parent_id', 'poll_freshness_max\
\_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'thinking_effort', 'turn_exchange_id', 'working_turn_id') \
&#x20; 6: assistant/text: ('can_save', 'chime_version', 'citations', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', 'hide_inline\
\_actions', 'is_thinking_preamble_message', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'thinking\_\
effort', 'turn_exchange_id') \
&#x20; 321: assistant/text: ('can_save', 'citations', 'code_blocks', 'content_references', 'default_model_slug', 'finish_details', 'gizmo_id', 'is_complete', 'me\
ssage_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'turn_exchange_id') \
&#x20; 1: assistant/text: ('can_save', 'citations', 'content_references', 'cta_by_suggested_connector_id', 'default_model_slug', 'gizmo_id', 'message_type', 'mod\
el_slug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'suggested_connector_ids', 'turn_exchange_id') \
&#x20; 8: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'finish_details', 'gizmo_id', 'is_complete', 'message_type', 'mod\
el_slug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'thinking_effort', 'turn_exchange_id') \
&#x20; 65: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'finish_details', 'gizmo_id', 'is_complete', 'message_type', 'mo\
del_slug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'turn_exchange_id') \
&#x20; 20: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'finish_details', 'gizmo_id', 'is_complete', 'message_type', 'mo\
del_slug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'turn_exchange_id') \
&#x20; 30: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'gizmo_id', 'message_type', 'model_slug', 'model_switcher_deny',\
&#x20;'parent_id', 'request_id', 'resolved_model_slug', 'safe_urls', 'search_result_groups', 'turn_exchange_id') \
&#x20; 2: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'gizmo_id', 'message_type', 'model_slug', 'model_switcher_deny', \
'parent_id', 'request_id', 'resolved_model_slug', 'safe_urls', 'turn_exchange_id') \
&#x20; 1: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'gizmo_id', 'message_type', 'model_slug', 'model_switcher_deny', \
'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'thinking_effort', 'turn_exchange_id') \
&#x20; 453: assistant/text: ('can_save', 'citations', 'content_references', 'default_model_slug', 'gizmo_id', 'message_type', 'model_slug', 'model_switcher_deny'\
, 'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'turn_exchange_id') \
&#x20; 6: assistant/thoughts: ('async_source', 'can_save', 'chime_version', 'cot_version', 'model_slug', 'model_switcher_deny', 'parent_id', 'poll_freshness_max\_\
mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status', 'thinking_effort\
', 'turn_exchange_id', 'working_turn_id') \
&#x20; 14: assistant/thoughts: ('async_source', 'can_save', 'cot_version', 'inline_cot_expandable_content', 'model_slug', 'model_switcher_deny', 'parent_id', 'po\
ll_freshness_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status',\
&#x20;'tool_icons', 'tool_summary_type', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 10: assistant/thoughts: ('can_save', 'chime_version', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_action\
s', 'gizmo_id', 'hide_inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'reques\
t_id', 'resolved_model_slug', 'skip_reasoning_title', 'thinking_effort', 'turn_exchange_id') \
&#x20; 13: assistant/thoughts: ('can_save', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', '\
hide_inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'request_id', 'resolved\_\
model_slug', 'safe_urls', 'search_result_groups', 'skip_reasoning_title', 'turn_exchange_id') \
&#x20; 385: assistant/thoughts: ('can_save', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', \
'hide_inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'request_id', 'resolved\
\_model_slug', 'search_result_groups', 'skip_reasoning_title', 'turn_exchange_id') \
&#x20; 16: assistant/thoughts: ('can_save', 'citations', 'classifier_response', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', '\
hide_inline_actions', 'message_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'request_id', 'resolved\_\
model_slug', 'skip_reasoning_title', 'turn_exchange_id') \
&#x20; 2: assistant/thoughts: ('can_save', 'citations', 'content_references', 'default_model_slug', 'disable_turn_actions', 'gizmo_id', 'hide_inline_actions', 'm\
essage_type', 'model_slug', 'model_switcher_deny', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'request_id', 'resolved_model_slug', 'turn_excha\
nge_id') \
&#x20; 1: system/text: ('attachments', 'can_save', 'is_visually_hidden_from_conversation', 'parent_id') \
&#x20; 1: system/text: ('attachments', 'can_save', 'is_visually_hidden_from_conversation', 'parent_id', 'rebase_developer_message') \
&#x20; 27: system/text: ('can_save', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id', 'rebase_developer_m\
essage', 'request_id', 'turn_exchange_id') \
&#x20; 7: system/text: ('can_save', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id', 'rebase_system_messa\
ge', 'request_id', 'turn_exchange_id') \
&#x20; 1: system/text: ('can_save', 'is_visually_hidden_from_conversation', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'turn_exchange_id\
') \
&#x20; 1: system/text: ('can_save', 'is_visually_hidden_from_conversation', 'message_source', 'parent_id', 'request_id', 'turn_exchange_id') \
&#x20; 1: system/text: ('can_save', 'is_visually_hidden_from_conversation', 'message_source', 'request_id', 'resolved_model_slug', 'turn_exchange_id') \
&#x20; 2: system/text: ('can_save', 'is_visually_hidden_from_conversation', 'parent_id') \
&#x20; 1: system/text: ('can_save', 'is_visually_hidden_from_conversation', 'parent_id', 'rebase_developer_message') \
&#x20; 2: tool/code: ('async_source', 'can_save', 'chime_version', 'cot_version', 'finish_details', 'invoked_resource', 'is_complete', 'model_slug', 'parent_id',\
&#x20;'poll_freshness_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_stat\
us', 'reasoning_title', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 1: tool/code: ('async_source', 'can_save', 'chime_version', 'cot_version', 'invoked_resource', 'model_slug', 'parent_id', 'personal_sources', 'poll_freshn\
ess_max_mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status', 'reasoni\
ng_title', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 31: tool/code: ('async_source', 'can_save', 'chime_version', 'cot_version', 'invoked_resource', 'model_slug', 'parent_id', 'poll_freshness_max_mins', 'pol\
l_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', 'turn_ex\
change_id', 'work_activity', 'working_turn_id') \
&#x20; 8: tool/execution_output: ('aggregate_result', 'async_source', 'can_save', 'chime_version', 'cot_version', 'model_slug', 'parent_id', 'poll_freshness_max\_\
mins', 'poll_interval_ms', 'poll_on_websocket_inactivity_ms', 'poll_suppress_reconnect_banner', 'reasoning_start_time', 'reasoning_status', 'reasoning_title\
', 'reasoning_titles', 'tool_icons', 'turn_exchange_id', 'work_activity', 'working_turn_id') \
&#x20; 1: tool/multimodal_text: ('can_save', 'command', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id', \
'request_id', 'retrieval_file_index', 'retrieval_turn_number', 'turn_exchange_id') \
&#x20; 21: tool/multimodal_text: ('can_save', 'command', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id',\
&#x20;'request_id', 'turn_exchange_id') \
&#x20; 17: tool/tether_browsing_display: ('can_save', 'command', 'default_model_slug', 'message_type', 'model_slug', 'parent_id', 'request_id', 'status', 'turn_e\
xchange_id') \
&#x20; 36: tool/text: ('can_save', 'classifier_response', 'debug_sonic_thread_id', 'default_model_slug', 'disable_turn_actions', 'hide_inline_actions', 'message\_\
type', 'model_slug', 'parent_id', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', 'request_id', 'search_result_groups', 'turn_exchange_id') \
&#x20; 3: tool/text: ('can_save', 'classifier_response', 'default_model_slug', 'disable_turn_actions', 'hide_inline_actions', 'message_type', 'model_slug', 'pare\
nt_id', 'reasoning_start_time', 'reasoning_status', 'reasoning_title', 'request_id', 'search_model_queries', 'turn_exchange_id') \
&#x20; 2: tool/text: ('can_save', 'command', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id', 'request_id\
', 'turn_exchange_id') \
&#x20; 15: tool/text: ('can_save', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id', 'request_id', 'turn_e\
xchange_id') \
&#x20; 1: tool/thoughts: ('can_save', 'classifier_response', 'default_model_slug', 'disable_turn_actions', 'hide_inline_actions', 'message_type', 'model_slug', '\
parent_id', 'reasoning_start_time', 'reasoning_status', 'request_id', 'skip_reasoning_title', 'turn_exchange_id') \
&#x20; 1: tool/thoughts: ('can_save', 'default_model_slug', 'disable_turn_actions', 'hide_inline_actions', 'message_type', 'model_slug', 'parent_id', 'reasoning\_\
start_time', 'reasoning_status', 'request_id', 'turn_exchange_id') \
&#x20; 2: user/multimodal_text: ('attachments', 'can_save', 'developer_mode_connector_ids', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', '\
selected_github_repos', 'selected_sources', 'serialization_metadata', 'turn_exchange_id') \
&#x20; 54: user/multimodal_text: ('attachments', 'can_save', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'selected_github_repos', 'select\
ed_sources', 'serialization_metadata', 'turn_exchange_id') \
&#x20; 3: user/multimodal_text: ('can_save', 'content_references', 'dictation', 'gizmo_id', 'image_gen_async', 'image_results', 'is_visually_hidden_from_conversa\
tion', 'message_source', 'parent_id', 'real_time_audio_has_video', 'request_id', 'resolved_model_slug', 'search_queries', 'search_result_groups', 'trigger_a\
sync_ux', 'turn_exchange_id', 'writing_blocks') \
&#x20; 6: user/text: ('async_source', 'can_save', 'message_source', 'request_id', 'resolved_model_slug', 'selected_sources', 'serialization_metadata', 'turn_exch\
ange_id', 'working_turn_id') \
&#x20; 1: user/text: ('attachments', 'can_save', 'developer_mode_connector_ids', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'selected_gi\
thub_repos', 'selected_sources', 'serialization_metadata', 'turn_exchange_id') \
&#x20; 18: user/text: ('attachments', 'can_save', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'selected_github_repos', 'selected_sources'\
, 'serialization_metadata', 'turn_exchange_id') \
&#x20; 40: user/text: ('can_save', 'content_references', 'dictation', 'gizmo_id', 'image_gen_async', 'image_results', 'is_visually_hidden_from_conversation', 'me\
ssage_source', 'parent_id', 'real_time_audio_has_video', 'request_id', 'resolved_model_slug', 'search_queries', 'search_result_groups', 'trigger_async_ux', \
'turn_exchange_id', 'writing_blocks') \
&#x20; 23: user/text: ('can_save', 'developer_mode_connector_ids', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'selected_github_repos', '\
selected_sources', 'serialization_metadata', 'turn_exchange_id') \
&#x20; 1: user/text: ('can_save', 'developer_mode_connector_ids', 'message_source', 'parent_id', 'request_id', 'selected_github_repos', 'selected_sources', 'seri\
alization_metadata', 'targeted_reply', 'targeted_reply_source_message_id', 'targeted_reply_source_range', 'turn_exchange_id') \
&#x20; 13: user/text: ('can_save', 'developer_mode_connector_ids', 'message_source', 'request_id', 'resolved_model_slug', 'selected_github_repos', 'selected_sour\
ces', 'serialization_metadata', 'turn_exchange_id') \
&#x20; 1: user/text: ('can_save', 'developer_mode_connector_ids', 'message_source', 'request_id', 'selected_github_repos', 'selected_sources', 'serialization_met\
adata', 'targeted_reply', 'targeted_reply_source_message_id', 'targeted_reply_source_range', 'turn_exchange_id') \
&#x20; 1: user/text: ('can_save', 'has_versions', 'message_source', 'request_id', 'resolved_model_slug', 'turn_exchange_id') \
&#x20; 680: user/text: ('can_save', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'selected_github_repos', 'selected_sources', 'serializati\
on_metadata', 'turn_exchange_id') \
&#x20; 3: user/text: ('can_save', 'message_source', 'parent_id', 'request_id', 'resolved_model_slug', 'turn_exchange_id') \
&#x20; 65: user/text: ('can_save', 'message_source', 'parent_id', 'request_id', 'selected_github_repos', 'selected_sources', 'serialization_metadata', 'targeted\_\
reply', 'targeted_reply_source_message_id', 'targeted_reply_source_range', 'turn_exchange_id') \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This is enough to settle the normalization design. The metadata variation is expected: it contains export/runtime details, not a stable message schema. We should preserve it as source data rather than build parser logic around every observed metadata-key combination.

### Normalized message representation

The existing `message_record_v1` schema can remain unchanged.

| Source content type | Normalized `content` | Preservation |
|---|---|---|
| `text` | String parts joined deterministically | Original content object |
| `multimodal_text` | Text parts only | Original content object, including asset references |
| `code` | `text` field | Original content object |
| `execution_output` | `text` field | Original content object |
| `reasoning_recap` | `content` field | Original content object |
| `thoughts` | Empty text projection by default | Original content object |
| `model_editable_context` | Empty text projection by default | Original content object |
| `tether_browsing_display` | Empty text projection by default | Original content object, including result and summary |

The original message metadata should also be retained as an opaque object. Stable fields such as role, channel, recipient, timestamps, and author name should be mapped into their appropriate record fields or metadata.

**Important separation:** preservation does not imply retrieval eligibility. The chunking policy will decide which roles and content types are eligible. No source message is discarded merely because it produces no chunkable text.

This also means we need a versioned normalization policy: changing how text parts are joined or projected changes message content, hashes, and potentially chunk identities.

### Next step: inspect package and dependency conventions

Run:

```bash
cat pyproject.toml
```

Then we can establish the ingestion module, parser identity/version, and test dependencies without introducing an unnecessary framework or changing the existing schemas.

## User

[build-system]
requires = ["setuptools>=75"]
build-backend = "setuptools.build_meta"

[project]
name = "chat-intelligence-and-continuity-system"
version = "0.0.1"
description = "Reconstructed CICS foundation"
requires-python = ">=3.11"
dependencies = [
  "blake3>=1.0,<2",
  "jsonschema>=4.23,<5",
]

[project.optional-dependencies]
test = ["pytest>=8,<10"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]

## Assistant

The project dependencies are sufficient. We can implement ingestion using the standard library, existing BLAKE3 helpers, and `jsonschema`. No new runtime dependency is justified.

The implementation boundary is now clear:

- `message_record_v1.content` contains the deterministic text projection.
- `message_record_v1.metadata` preserves the original structured content object and source message metadata.
- `content_type`, role, channel, and recipient remain distinguishable.
- Parser and normalization versions are explicit, so changes invalidate downstream identities appropriately.
- All source messages and graph nodes remain represented, whether or not they produce chunks.

### Next: verify the existing configuration and identity interfaces

Run this single command from the repository root:

```bash
printf '%s\n' '=== CONFIG LOADER ==='
cat src/cics/config/loader.py
printf '%s\n' '=== CONFIG MODELS ==='
cat src/cics/config/models.py
printf '%s\n' '=== IDENTITY ==='
cat src/cics/provenance/identity.py
```

With those interfaces confirmed, we can implement the first ingestion layer against the existing architecture rather than introducing parallel configuration or identity mechanisms.

## User

\=== CONFIG LOADER === \
from \_\_future\_\_ import annotations \
&#x20;\
import os \
import tomllib \
from pathlib import Path \
from typing import Any, Mapping \
&#x20;\
from .models import ( \
&#x20;   ArtifactsConfig, \
&#x20;   ChunkingConfig, \
&#x20;   CICSConfig, \
&#x20;   CorpusConfig, \
&#x20;   EmbeddingsConfig, \
&#x20;   PathsConfig, \
&#x20;   RegistryConfig, \
&#x20;   RuntimeConfig, \
&#x20;   VectorStoreConfig, \
) \
&#x20;\
&#x20;\
class ConfigError(ValueError): \
&#x20;   """Raised when deployment configuration violates the canonical contract.""" \
&#x20;\
&#x20;\
\_TOP_LEVEL_KEYS = { \
&#x20;   "paths", \
&#x20;   "artifacts", \
&#x20;   "corpus", \
&#x20;   "chunking", \
&#x20;   "embeddings", \
&#x20;   "vector_store", \
&#x20;   "registry", \
&#x20;   "runtime", \
} \
&#x20;\
\_SECTION_KEYS = { \
&#x20;   "paths": {"data_root", "runtime_root"}, \
&#x20;   "artifacts": {"staging_root", "committed_root"}, \
&#x20;   "corpus": {"manifests_root"}, \
&#x20;   "chunking": {"chunker_id", "chunker_version"}, \
&#x20;   "embeddings": { \
&#x20;       "model_id", \
&#x20;       "model_revision", \
&#x20;       "vector_dimension", \
&#x20;       "vector_dtype", \
&#x20;       "device", \
&#x20;       "normalize", \
&#x20;   }, \
&#x20;   "vector_store": { \
&#x20;       "provider", \
&#x20;       "host", \
&#x20;       "port", \
&#x20;       "collection_logical_name", \
&#x20;       "distance_metric", \
&#x20;   }, \
&#x20;   "registry": {"policy_path"}, \
&#x20;   "runtime": {"checkpoint_root", "log_root"}, \
} \
&#x20;\
&#x20;\
def \_reject_unknown_keys(data: Mapping[str, Any], allowed: set[str], where: str) -> None: \
&#x20;   unknown = sorted(set(data) - allowed) \
&#x20;   if unknown: \
&#x20;       raise ConfigError(f"Unknown configuration keys in {where}: {unknown}") \
&#x20;\
&#x20;\
def \_require_section(data: Mapping[str, Any], section: str) -> Mapping[str, Any]\: \
&#x20;   value = data.get(section) \
&#x20;   if not isinstance(value, Mapping): \
&#x20;       raise ConfigError(f"Missing or invalid [{section}] configuration section") \
&#x20;   \_reject_unknown_keys(value, \_SECTION_KEYS[section], f"[{section}]") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_str(section: Mapping[str, Any], key: str, where: str) -> str: \
&#x20;   value = section.get(key) \
&#x20;   if not isinstance(value, str) or not value.strip(): \
&#x20;       raise ConfigError(f"{where}.{key} must be a non-empty string") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_optional_str(section: Mapping[str, Any], key: str, where: str) -> str | None: \
&#x20;   value = section.get(key) \
&#x20;   if value is None: \
&#x20;       return None \
&#x20;   if not isinstance(value, str) or not value.strip(): \
&#x20;       raise ConfigError(f"{where}.{key} must be null/omitted or a non-empty string") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_int(section: Mapping[str, Any], key: str, where: str, \*, minimum: int = 0) -> int: \
&#x20;   value = section.get(key) \
&#x20;   if isinstance(value, bool) or not isinstance(value, int) or value < minimum: \
&#x20;       raise ConfigError(f"{where}.{key} must be an integer >= {minimum}") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_bool(section: Mapping[str, Any], key: str, where: str) -> bool: \
&#x20;   value = section.get(key) \
&#x20;   if not isinstance(value, bool): \
&#x20;       raise ConfigError(f"{where}.{key} must be a boolean") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_resolve_path(raw: str, base_dir: Path) -> Path: \
&#x20;   path = Path(raw).expanduser() \
&#x20;   if not path.is_absolute(): \
&#x20;       path = base_dir / path \
&#x20;   return path.resolve() \
&#x20;\
&#x20;\
def \_path(section: Mapping[str, Any], key: str, where: str, base_dir: Path) -> Path: \
&#x20;   return \_resolve_path(\_require_str(section, key, where), base_dir) \
&#x20;\
&#x20;\
def load_config(path: str | Path | None = None) -> CICSConfig: \
&#x20;   """Load strict TOML deployment configuration. \
&#x20;\
&#x20;   If \*path\* is omitted, \`\`CICS_CONFIG\`\` selects the deployment file. There is \
&#x20;   intentionally no fallback to a historical \`\`\~/cics\`\` or machine-specific \
&#x20;   directory. \
&#x20;   """ \
&#x20;\
&#x20;   selected = Path(path).expanduser() if path is not None else None \
&#x20;   if selected is None: \
&#x20;       env_value = os.environ.get("CICS_CONFIG") \
&#x20;       if not env_value: \
&#x20;           raise ConfigError("No configuration path supplied and CICS_CONFIG is unset") \
&#x20;       selected = Path(env_value).expanduser() \
&#x20;\
&#x20;   selected = selected.resolve() \
&#x20;   if not selected.is_file(): \
&#x20;       raise ConfigError(f"Configuration file not found: {selected}") \
&#x20;\
&#x20;   try: \
&#x20;       with selected.open("rb") as handle: \
&#x20;           raw = tomllib.load(handle) \
&#x20;   except tomllib.TOMLDecodeError as exc: \
&#x20;       raise ConfigError(f"Invalid TOML in {selected}: {exc}") from exc \
&#x20;\
&#x20;   if not isinstance(raw, Mapping): \
&#x20;       raise ConfigError("Configuration root must be a TOML table") \
&#x20;\
&#x20;   \_reject_unknown_keys(raw, \_TOP_LEVEL_KEYS, "root") \
&#x20;   missing_sections = sorted(\_TOP_LEVEL_KEYS - set(raw)) \
&#x20;   if missing_sections: \
&#x20;       raise ConfigError(f"Missing required configuration sections: {missing_sections}") \
&#x20;\
&#x20;   base_dir = selected.parent \
&#x20;\
&#x20;   paths = \_require_section(raw, "paths") \
&#x20;   artifacts = \_require_section(raw, "artifacts") \
&#x20;   corpus = \_require_section(raw, "corpus") \
&#x20;   chunking = \_require_section(raw, "chunking") \
&#x20;   embeddings = \_require_section(raw, "embeddings") \
&#x20;   vector_store = \_require_section(raw, "vector_store") \
&#x20;   registry = \_require_section(raw, "registry") \
&#x20;   runtime = \_require_section(raw, "runtime") \
&#x20;\
&#x20;   return CICSConfig( \
&#x20;       paths=PathsConfig( \
&#x20;           data_root=\_path(paths, "data_root", "paths", base_dir), \
&#x20;           runtime_root=\_path(paths, "runtime_root", "paths", base_dir), \
&#x20;       ), \
&#x20;       artifacts=ArtifactsConfig( \
&#x20;           staging_root=\_path(artifacts, "staging_root", "artifacts", base_dir), \
&#x20;           committed_root=\_path(artifacts, "committed_root", "artifacts", base_dir), \
&#x20;       ), \
&#x20;       corpus=CorpusConfig( \
&#x20;           manifests_root=\_path(corpus, "manifests_root", "corpus", base_dir), \
&#x20;       ), \
&#x20;       chunking=ChunkingConfig( \
&#x20;           chunker_id=\_require_str(chunking, "chunker_id", "chunking"), \
&#x20;           chunker_version=\_require_str(chunking, "chunker_version", "chunking"), \
&#x20;       ), \
&#x20;       embeddings=EmbeddingsConfig( \
&#x20;           model_id=\_require_str(embeddings, "model_id", "embeddings"), \
&#x20;           model_revision=\_optional_str(embeddings, "model_revision", "embeddings"), \
&#x20;           vector_dimension=\_require_int(embeddings, "vector_dimension", "embeddings", minimum=1), \
&#x20;           vector_dtype=\_require_str(embeddings, "vector_dtype", "embeddings"), \
&#x20;           device=\_require_str(embeddings, "device", "embeddings"), \
&#x20;           normalize=\_require_bool(embeddings, "normalize", "embeddings"), \
&#x20;       ), \
&#x20;       vector_store=VectorStoreConfig( \
&#x20;           provider=\_require_str(vector_store, "provider", "vector_store"), \
&#x20;           host=\_require_str(vector_store, "host", "vector_store"), \
&#x20;           port=\_require_int(vector_store, "port", "vector_store", minimum=1), \
&#x20;           collection_logical_name=\_require_str( \
&#x20;               vector_store, "collection_logical_name", "vector_store" \
&#x20;           ), \
&#x20;           distance_metric=\_require_str(vector_store, "distance_metric", "vector_store"), \
&#x20;       ), \
&#x20;       registry=RegistryConfig( \
&#x20;           policy_path=\_path(registry, "policy_path", "registry", base_dir), \
&#x20;       ), \
&#x20;       runtime=RuntimeConfig( \
&#x20;           checkpoint_root=\_path(runtime, "checkpoint_root", "runtime", base_dir), \
&#x20;           log_root=\_path(runtime, "log_root", "runtime", base_dir), \
&#x20;       ), \
&#x20;   ) \
\=== CONFIG MODELS === \
from \_\_future\_\_ import annotations \
&#x20;\
from dataclasses import dataclass \
from pathlib import Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class PathsConfig: \
&#x20;   data_root: Path \
&#x20;   runtime_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class ArtifactsConfig: \
&#x20;   staging_root: Path \
&#x20;   committed_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class CorpusConfig: \
&#x20;   manifests_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class ChunkingConfig: \
&#x20;   chunker_id: str \
&#x20;   chunker_version: str \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class EmbeddingsConfig: \
&#x20;   model_id: str \
&#x20;   model_revision: str | None \
&#x20;   vector_dimension: int \
&#x20;   vector_dtype: str \
&#x20;   device: str \
&#x20;   normalize: bool \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class VectorStoreConfig: \
&#x20;   provider: str \
&#x20;   host: str \
&#x20;   port: int \
&#x20;   collection_logical_name: str \
&#x20;   distance_metric: str \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class RegistryConfig: \
&#x20;   policy_path: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class RuntimeConfig: \
&#x20;   checkpoint_root: Path \
&#x20;   log_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class CICSConfig: \
&#x20;   paths: PathsConfig \
&#x20;   artifacts: ArtifactsConfig \
&#x20;   corpus: CorpusConfig \
&#x20;   chunking: ChunkingConfig \
&#x20;   embeddings: EmbeddingsConfig \
&#x20;   vector_store: VectorStoreConfig \
&#x20;   registry: RegistryConfig \
&#x20;   runtime: RuntimeConfig \
&#x20;\
&#x20;   def chunking_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return chunking settings that affect chunk output identity.""" \
&#x20;\
&#x20;       return { \
&#x20;           "chunker_id": self.chunking.chunker_id, \
&#x20;           "chunker_version": self.chunking.chunker_version, \
&#x20;       } \
&#x20;\
&#x20;   def embedding_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return embedding settings that affect generated vector identity.""" \
&#x20;\
&#x20;       return { \
&#x20;           "model_id": self.embeddings.model_id, \
&#x20;           "model_revision": self.embeddings.model_revision, \
&#x20;           "vector_dimension": self.embeddings.vector_dimension, \
&#x20;           "vector_dtype": self.embeddings.vector_dtype, \
&#x20;           "normalize": self.embeddings.normalize, \
&#x20;       } \
&#x20;\
&#x20;   def vector_store_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return vector-store semantics that affect retrieval behavior.""" \
&#x20;\
&#x20;       return { \
&#x20;           "distance_metric": self.vector_store.distance_metric, \
&#x20;       } \
&#x20;\
&#x20;   def processing_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return the composed output-semantic policy for canonical hashing. \
&#x20;\
&#x20;       Deployment paths, hosts, ports, device selection, checkpoints, and logs \
&#x20;       are deliberately excluded. \
&#x20;       """ \
&#x20;\
&#x20;       return { \
&#x20;           "chunking": self.chunking_policy_projection(), \
&#x20;           "embeddings": self.embedding_policy_projection(), \
&#x20;           "vector_store": self.vector_store_policy_projection(), \
&#x20;       } \
\=== IDENTITY === \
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
&#x20;           "edge_ordinal": edge_ordinal, \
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
&#x20;       raise ValueError(f"Invalid governed entity ID: {value!r}") \
&#x20;   return value \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The existing interfaces are sufficient for the ingestion design. Three important decisions are now grounded in the implementation:

- **Source identity:** `source_id()` binds the exact raw export bytes to the source format.
- **Document identity:** `document_id_from_native()` can bind each conversation to its native `conversation_id`, independent of its filename or storage location.
- **Message identity:** `message_id()` can bind each native message ID to its document.

The strict configuration loader also confirms that parser and normalization policy should not be hidden in deployment paths or machine-specific settings.

One architectural point needs care: `message_record_v1` has a string `content` field, but its extensible `metadata` can preserve the original structured content and export metadata. That lets us retain source fidelity without changing the canonical schema. We should explicitly version the text-projection policy.

### Next step: establish graph validation interfaces

Before implementing ingestion, I want to connect the parser to the graph validator already in CICS rather than duplicate its integrity checks.

Run:

```bash
cat src/cics/graph/validation.py
```

After that, we can define the parser module and its tests together, then implement source, document, message, and graph records as one controlled ingestion milestone. No chunking or embedding yet.
