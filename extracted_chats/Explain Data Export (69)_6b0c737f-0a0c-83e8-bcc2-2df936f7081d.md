# Explain Data Export (69)

- Conversation ID: `6b0c737f-0a0c-83e8-bcc2-2df936f7081d`
- Exported: 2026-12-08T22:05:15.302Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The schemas expose `source_format` on the source record, but neither schema explicitly declares a graph-validation mode. The node schema contains parent/child fields, but their presence alone cannot justify enforcing tree semantics: those fields are optional topology evidence in the general graph model.

The likely selection point is the source record's `source_format`, resolved through each document's `source_id`. We need to establish the exact declared format identifier from the contract rather than invent one.

Run:

```bash
grep -Rni -C 4 -E 'mapping.tree|mapping_tree|ChatGPT.*format|source_format' docs/reconstruction tests/unit src/cics
```

We'll use the contract's exact terminology to decide whether the corpus validator can select mapping-tree validation deterministically.

## User

docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-85-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-86-Conceptually:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-87-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-88-```text
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:89:source_id = BLAKE3(source_format + NUL + exact_source_bytes)
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-90-```
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-91-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-92-Properties:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-93-
--
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-106-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-107-When the source format contains a stable native object ID, canonical `document_id` is derived from:
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-108-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-109-```text
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:110:source_format namespace + native object type + native object ID
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-111-```
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-112-
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-113-The registered `source_id` remains a provenance link but is not required to be part of the document identity when the native ID is authoritative and stable. This allows the same logical exported conversation to remain the same document across repeated archive exports.
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md-114-
--
docs/reconstruction/CICS_EVIDENCE_INDEX.md-5-Git worktree used: `/run/media/deck/blAIne-476GB-SAM/blAIne/repositories/Project_Cleanup`
docs/reconstruction/CICS_EVIDENCE_INDEX.md-6-
docs/reconstruction/CICS_EVIDENCE_INDEX.md-7-## Scope and method
docs/reconstruction/CICS_EVIDENCE_INDEX.md-8-
docs/reconstruction/CICS_EVIDENCE_INDEX.md:9:The immutable provenance directory contains 56 files: 28 Markdown transcripts and 28 matching `.raw.json` conversation exports. There are no unmatched or extra files. All 28 JSON documents parsed successfully, each contains a ChatGPT conversation mapping, and all 28 Markdown files were read. The two formats are treated as paired representations of 28 conversations, not as 56 independent conversations.
docs/reconstruction/CICS_EVIDENCE_INDEX.md-10-
docs/reconstruction/CICS_EVIDENCE_INDEX.md-11-The files total 14,148,561 bytes. A reproducibility digest formed by sorting every provenance filename, hashing every file, concatenating those hash records, and SHA-256 hashing the result was:
docs/reconstruction/CICS_EVIDENCE_INDEX.md-12-
docs/reconstruction/CICS_EVIDENCE_INDEX.md-13-`22f16a399f20b44ea2859b6e8a571b3338f6f0d169b7720e32c274e283d9c54d`
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-113-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-114-schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-115-schema_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-116-source_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:117:source_format
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-118-content_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-119-byte_length
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-120-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-121-
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-131-### Semantics
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-132-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-133-- `source_id` follows the content-addressed source rule in the identity contract.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-134-- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:135:- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-136-- `observed_name` may record the filename presented at registration but is not identity or location authority.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-137-- `byte_length` is the exact registered byte count.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-138-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-139-### Explicit exclusions
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-230-This schema exists specifically because the recovered chat chunker operated on flattened `.txt` input and did not preserve message-level roles/timestamps/spans.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-231-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-232-### Graph record family
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-233-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:234:ChatGPT export formats that expose conversation topology use three distinct graph record types. Graph records preserve native topology independently of normalized message content.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-235-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-236-#### 8.1 `conversation_graph_record_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-237-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-238-One graph envelope exists per document whose source format exposes conversation topology.
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-946-- Every conversation-graph record references an existing document; at most one graph envelope exists per document.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-947-- Every graph-node record references the graph envelope and document to which it belongs.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-948-- Every non-null graph current-node reference resolves to a node in the same document.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-949-- Every non-null graph-node message reference resolves to a message in the same document; a message is associated with at most one graph node within a document.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:950:- For the declared ChatGPT mapping-tree projection, every non-null parent and child reference resolves within the same document, parent/child references are reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:951:- Those single-root/acyclic constraints apply only to the mapping-tree projection. They are not universal constraints on graph-edge records.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-952-- Every graph-edge record references an existing document and graph envelope.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-953-- Every resolved graph-edge endpoint references a graph node in the same document.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-954-- A resolved endpoint has a non-null `node_id` and no candidate list; an unresolved endpoint has a null `node_id` and no candidates; an ambiguous endpoint has a null `node_id` and retains its candidate node IDs.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-955-- Unresolved and ambiguous graph-edge endpoints remain valid preserved evidence and must not be rejected or discarded solely because they do not resolve.
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1080-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1081-- source, document, message, graph-node, graph-edge, and chunk identities are explicit fields;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1082-- graph-node records preserve structural nodes independently of message records;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1083-- graph-edge records preserve observed relationship types and unresolved/ambiguous endpoints;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1084:- tree-only constraints are applied only to an explicitly selected mapping-tree projection;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1085-- no canonical record requires an absolute machine path;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1086-- every derived stage identifies the upstream manifest/build it consumed;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1087-- manifest hashing uses canonical serialized bytes;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1088-- record order is canonical and independent of filesystem path order;
--
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-53-|---|---|---|
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-54-| Configuration | Required sections/keys, TOML validity, types, and bounds fail closed; chunking, embedding, vector-store, and composed processing-policy projections are covered by unit tests. Deployment-only paths, hosts, ports, and device selection are excluded from the semantic projection. | Implemented and unit-tested in commit `65ce216` |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-55-| Canonical schema registry | `src/cics/schemas.py` registers and loads all 12 canonical schemas, checks each schema against Draft 2020-12, and validates records with format checking and deterministic error reporting. | Implemented and unit-tested in commit `65ce216` |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-56-| Native ChatGPT export ingestion | `src/cics/ingestion/chatgpt_export.py` parses exact UTF-8 JSON bytes, preserves source provenance and original content metadata, projects message text under an explicit policy, and emits canonical source/document/message/graph/node/edge records. | Implemented; synthetic regression suite and 28-export corpus validation completed |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:57:| Graph integrity | Parsed graph records are checked against conversation-graph, mapping-tree, and edge integrity validators; structural nodes and native edge order are preserved. | Implemented and exercised by parser tests and corpus validation |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-58-| Test baseline | Full project suite: 117 passed. `git diff --check` passed before commit; post-push worktree was clean and `main` matched `origin/main`. | Confirmed at commit `65ce216` |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-59-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-60-This checkpoint does not establish a complete CICS runtime or acceptance of downstream processing. In particular, it does not authorize or imply that chunking, embedding generation, Qdrant loading, or retrieval has begun.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-61-
grep: tests/unit/__pycache__/test_manifest.cpython-314-pytest-9.2.0.pyc: binary file matches
grep: tests/unit/__pycache__/test_graph_validation.cpython-314-pytest-9.2.0.pyc: binary file matches
grep: tests/unit/__pycache__/test_corpus_validation.cpython-314-pytest-9.2.0.pyc: binary file matches
--
tests/unit/test_manifest.py-15-    return {
tests/unit/test_manifest.py-16-        "schema_id": "cics.source_record.v1",
tests/unit/test_manifest.py-17-        "schema_version": 1,
tests/unit/test_manifest.py-18-        "source_id": "src_" + "a" * 64,
tests/unit/test_manifest.py:19:        "source_format": "chatgpt_export",
tests/unit/test_manifest.py-20-        "content_hash": "b" * 64,
tests/unit/test_manifest.py-21-        "byte_length": 12,
tests/unit/test_manifest.py-22-    }
tests/unit/test_manifest.py-23-
--
tests/unit/test_graph_validation.py-4-from cics.graph.validation import (
tests/unit/test_graph_validation.py-5-    GraphValidationError,
tests/unit/test_graph_validation.py-6-    validate_conversation_graph,
tests/unit/test_graph_validation.py-7-    validate_graph_edges,
tests/unit/test_graph_validation.py:8:    validate_mapping_tree_projection,
tests/unit/test_graph_validation.py-9-)
tests/unit/test_graph_validation.py-10-from cics.provenance.identity import edge_id, node_id
tests/unit/test_graph_validation.py-11-
tests/unit/test_graph_validation.py-12-
--
tests/unit/test_graph_validation.py-130-    nodes: list[dict],
tests/unit/test_graph_validation.py-131-    messages: list[dict] | None = None,
tests/unit/test_graph_validation.py-132-    current: str | None = None,
tests/unit/test_graph_validation.py-133-) -> None:
tests/unit/test_graph_validation.py:134:    validate_mapping_tree_projection(
tests/unit/test_graph_validation.py-135-        make_graph(current),
tests/unit/test_graph_validation.py-136-        nodes,
tests/unit/test_graph_validation.py-137-        messages or [],
tests/unit/test_graph_validation.py-138-    )
--
tests/unit/test_graph_validation.py-250-    with pytest.raises(GraphValidationError, match="empty graph"):
tests/unit/test_graph_validation.py-251-        validate([], current="missing")
tests/unit/test_graph_validation.py-252-
tests/unit/test_graph_validation.py-253-
tests/unit/test_graph_validation.py:254:# Mapping-tree projection integrity
tests/unit/test_graph_validation.py-255-
tests/unit/test_graph_validation.py-256-
tests/unit/test_graph_validation.py:257:def test_accepts_valid_mapping_tree() -> None:
tests/unit/test_graph_validation.py-258-    nodes = [
tests/unit/test_graph_validation.py-259-        make_node("root", children=["left", "right"]),
tests/unit/test_graph_validation.py-260-        make_node("left", parent="root"),
tests/unit/test_graph_validation.py-261-        make_node("right", parent="root"),
--
tests/unit/test_graph_validation.py-325-    with pytest.raises(GraphValidationError, match="not reachable"):
tests/unit/test_graph_validation.py-326-        validate_tree(nodes)
tests/unit/test_graph_validation.py-327-
tests/unit/test_graph_validation.py-328-
tests/unit/test_graph_validation.py:329:def test_accepts_deep_mapping_tree_without_recursion_failure() -> None:
tests/unit/test_graph_validation.py-330-    depth = 1200
tests/unit/test_graph_validation.py-331-    nodes = [
tests/unit/test_graph_validation.py-332-        make_node(
tests/unit/test_graph_validation.py-333-            f"deep-{index}",
--
tests/unit/test_corpus_validation.py-23-    source = {
tests/unit/test_corpus_validation.py-24-        "schema_id": "cics.source_record.v1",
tests/unit/test_corpus_validation.py-25-        "schema_version": 1,
tests/unit/test_corpus_validation.py-26-        "source_id": source_id("chatgpt_export", b"fixture"),
tests/unit/test_corpus_validation.py:27:        "source_format": "chatgpt_export",
tests/unit/test_corpus_validation.py-28-        "content_hash": "a" * 64,
tests/unit/test_corpus_validation.py-29-        "byte_length": 7,
tests/unit/test_corpus_validation.py-30-    }
tests/unit/test_corpus_validation.py-31-    document_identifier = document_id_from_native(
grep: src/cics/graph/__pycache__/validation.cpython-314.pyc: binary file matches
--
src/cics/graph/validation.py-302-    if errors:
src/cics/graph/validation.py-303-        raise GraphValidationError(errors)
src/cics/graph/validation.py-304-
src/cics/graph/validation.py-305-
src/cics/graph/validation.py:306:def validate_mapping_tree_projection(
src/cics/graph/validation.py-307-    graph_record: Mapping[str, Any],
src/cics/graph/validation.py-308-    node_records: Iterable[Mapping[str, Any]],
src/cics/graph/validation.py-309-    message_records: Iterable[Mapping[str, Any]],
src/cics/graph/validation.py-310-) -> None:
src/cics/graph/validation.py-311-    """Validate the strict tree projection of a conversation graph.
src/cics/graph/validation.py-312-
src/cics/graph/validation.py-313-    Call this explicitly when validating a source format whose parent/child
src/cics/graph/validation.py:314:    relationships represent a mapping tree.
src/cics/graph/validation.py-315-
src/cics/graph/validation.py-316-    In addition to general graph integrity, this requires reciprocal
src/cics/graph/validation.py-317-    parent/child references, exactly one root, complete reachability, and
src/cics/graph/validation.py-318-    acyclic topology.
--
src/cics/graph/validation.py-374-                )
src/cics/graph/validation.py-375-
src/cics/graph/validation.py-376-    if len(roots) != 1:
src/cics/graph/validation.py-377-        errors.append(
src/cics/graph/validation.py:378:            "A non-empty mapping-tree projection must have exactly one "
src/cics/graph/validation.py-379-            f"root; found {len(roots)}"
src/cics/graph/validation.py-380-        )
src/cics/graph/validation.py-381-
src/cics/graph/validation.py-382-    if len(roots) == 1:
--
src/cics/graph/validation.py-414-
src/cics/graph/validation.py-415-        unreachable = set(node_by_id) - visited
src/cics/graph/validation.py-416-        if unreachable:
src/cics/graph/validation.py-417-            errors.append(
src/cics/graph/validation.py:418:                "Nodes are not reachable from the mapping-tree root: "
src/cics/graph/validation.py-419-                + ", ".join(sorted(unreachable))
src/cics/graph/validation.py-420-            )
src/cics/graph/validation.py-421-
src/cics/graph/validation.py-422-    if errors:
grep: src/cics/provenance/__pycache__/identity.cpython-314.pyc: binary file matches
grep: src/cics/provenance/__pycache__/identity.cpython-313.pyc: binary file matches
--
src/cics/provenance/identity.py-29-        raise ValueError(f"Unsupported hash ID prefix: {prefix}")
src/cics/provenance/identity.py-30-    return f"{prefix}_{blake3_hex(payload)}"
src/cics/provenance/identity.py-31-
src/cics/provenance/identity.py-32-
src/cics/provenance/identity.py:33:def source_id(source_format: str, exact_source_bytes: bytes) -> str:
src/cics/provenance/identity.py:34:    if not source_format.strip():
src/cics/provenance/identity.py:35:        raise ValueError("source_format must be non-empty")
src/cics/provenance/identity.py:36:    return _hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes)
src/cics/provenance/identity.py-37-
src/cics/provenance/identity.py-38-
src/cics/provenance/identity.py-39-def document_id_from_native(
src/cics/provenance/identity.py:40:    source_format: str,
src/cics/provenance/identity.py-41-    native_object_type: str,
src/cics/provenance/identity.py-42-    native_document_id: str,
src/cics/provenance/identity.py-43-) -> str:
src/cics/provenance/identity.py:44:    parts = (source_format, native_object_type, native_document_id)
src/cics/provenance/identity.py-45-    if any(not part.strip() for part in parts):
src/cics/provenance/identity.py-46-        raise ValueError("Native document identity fields must be non-empty")
src/cics/provenance/identity.py-47-    payload = b"\0".join(part.encode("utf-8") for part in parts)
src/cics/provenance/identity.py-48-    return _hash_id("doc", payload)
src/cics/provenance/identity.py-49-
src/cics/provenance/identity.py-50-
src/cics/provenance/identity.py-51-def document_id_from_fingerprint(
src/cics/provenance/identity.py:52:    source_format: str,
src/cics/provenance/identity.py-53-    canonicalization_version: str,
src/cics/provenance/identity.py-54-    canonical_document: Mapping[str, Any] | Sequence[Any],
src/cics/provenance/identity.py-55-) -> str:
src/cics/provenance/identity.py:56:    if not source_format.strip() or not canonicalization_version.strip():
src/cics/provenance/identity.py:57:        raise ValueError("source_format and canonicalization_version must be non-empty")
src/cics/provenance/identity.py-58-    payload = (
src/cics/provenance/identity.py:59:        source_format.encode("utf-8")
src/cics/provenance/identity.py-60-        + b"\0"
src/cics/provenance/identity.py-61-        + canonicalization_version.encode("utf-8")
src/cics/provenance/identity.py-62-        + b"\0"
src/cics/provenance/identity.py-63-        + canonical_json_bytes(canonical_document)
grep: src/cics/ingestion/__pycache__/chatgpt_export.cpython-314.pyc: binary file matches
--
src/cics/ingestion/chatgpt_export.py-18-
src/cics/ingestion/chatgpt_export.py-19-from cics.graph.validation import (
src/cics/ingestion/chatgpt_export.py-20-    validate_conversation_graph,
src/cics/ingestion/chatgpt_export.py-21-    validate_graph_edges,
src/cics/ingestion/chatgpt_export.py:22:    validate_mapping_tree_projection,
src/cics/ingestion/chatgpt_export.py-23-)
src/cics/ingestion/chatgpt_export.py-24-from cics.provenance.hashing import blake3_hex
src/cics/ingestion/chatgpt_export.py-25-from cics.provenance.identity import (
src/cics/ingestion/chatgpt_export.py-26-    document_id_from_native,
--
src/cics/ingestion/chatgpt_export.py-30-    source_id,
src/cics/ingestion/chatgpt_export.py-31-)
src/cics/ingestion/chatgpt_export.py-32-
src/cics/ingestion/chatgpt_export.py-33-
src/cics/ingestion/chatgpt_export.py:34:SOURCE_FORMAT = "chatgpt_export_json"
src/cics/ingestion/chatgpt_export.py-35-PARSER_ID = "cics.chatgpt_export"
src/cics/ingestion/chatgpt_export.py-36-PARSER_VERSION = "1.0.0"
src/cics/ingestion/chatgpt_export.py-37-CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1"
src/cics/ingestion/chatgpt_export.py-38-
--
src/cics/ingestion/chatgpt_export.py-222-            f"Current node {current_native_id!r} is absent from mapping."
src/cics/ingestion/chatgpt_export.py-223-        )
src/cics/ingestion/chatgpt_export.py-224-
src/cics/ingestion/chatgpt_export.py-225-    exact_hash = blake3_hex(raw_bytes)
src/cics/ingestion/chatgpt_export.py:226:    source_identifier = source_id(SOURCE_FORMAT, raw_bytes)
src/cics/ingestion/chatgpt_export.py-227-    document_identifier = document_id_from_native(
src/cics/ingestion/chatgpt_export.py-228-        "chatgpt_export",
src/cics/ingestion/chatgpt_export.py-229-        "conversation",
src/cics/ingestion/chatgpt_export.py-230-        conversation_id,
--
src/cics/ingestion/chatgpt_export.py-233-    source_record = {
src/cics/ingestion/chatgpt_export.py-234-        "schema_id": "cics.source_record.v1",
src/cics/ingestion/chatgpt_export.py-235-        "schema_version": 1,
src/cics/ingestion/chatgpt_export.py-236-        "source_id": source_identifier,
src/cics/ingestion/chatgpt_export.py:237:        "source_format": SOURCE_FORMAT,
src/cics/ingestion/chatgpt_export.py-238-        "content_hash": exact_hash,
src/cics/ingestion/chatgpt_export.py-239-        "byte_length": len(raw_bytes),
src/cics/ingestion/chatgpt_export.py-240-        "media_type": "application/json",
src/cics/ingestion/chatgpt_export.py-241-    }
--
src/cics/ingestion/chatgpt_export.py-496-    for index, record in enumerate(edge_records):
src/cics/ingestion/chatgpt_export.py-497-        _validate_record(validators["graph_edge"], record, f"edge[{index}]")
src/cics/ingestion/chatgpt_export.py-498-
src/cics/ingestion/chatgpt_export.py-499-    validate_conversation_graph(graph_record, node_records, message_records)
src/cics/ingestion/chatgpt_export.py:500:    validate_mapping_tree_projection(graph_record, node_records, message_records)
src/cics/ingestion/chatgpt_export.py-501-    validate_graph_edges(graph_record, node_records, message_records, edge_records)
src/cics/ingestion/chatgpt_export.py-502-
src/cics/ingestion/chatgpt_export.py-503-    report = {
src/cics/ingestion/chatgpt_export.py-504-        "conversation_id": conversation_id,

## Assistant

The repository evidence identifies the current parser's format as `chatgpt_export_json`. That parser already invokes `validate_mapping_tree_projection()` during ingestion, so its mapping-tree constraints are enforced at parse time.

However, corpus validation currently appears to enforce only general graph integrity. That leaves a validation gap: a graph could pass corpus validation even if its mapping-tree projection had become invalid after ingestion.

The correct fix is to select strict validation by the registered source format, not by the mere presence of parent/child fields.Before changing anything, inspect how corpus validation maps documents back to their source records and how its fixtures represent source formats.

Run:

```bash
sed -n '1,300p' src/cics/corpus/validation.py
printf '\n--- Corpus validation fixtures and graph cases ---\n'
sed -n '1,240p' tests/unit/test_corpus_validation.py
printf '\n--- Contract source-format and graph sections ---\n'
sed -n '125,145p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
sed -n '232,330p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

This will establish the smallest safe integration point and avoid hard-coding a format identifier that the contract has not formally registered.

## User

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
    messages = _index_records(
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

    # Messages and their optional parent-message references must resolve
    # within the same document.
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

--- Corpus validation fixtures and graph cases ---
from cics.corpus import (
    CorpusValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_corpus,
)
from cics.corpus.manifest import MANIFEST_FAMILIES
from cics.provenance import (
    document_id_from_native,
    edge_id,
    manifest_id,
    message_id,
    node_id,
    source_id,
)


POLICY_HASH = "c" * 64
LOCATOR = {"locator_type": "test", "value": "fixture"}


def build_corpus(*, unresolved_edge=False):
    source = {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": source_id("chatgpt_export", b"fixture"),
        "source_format": "chatgpt_export",
        "content_hash": "a" * 64,
        "byte_length": 7,
    }
    document_identifier = document_id_from_native(
        "chatgpt_export", "conversation", "fixture-document"
    )
    document = {
        "schema_id": "cics.document_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "source_id": source["source_id"],
        "document_type": "conversation",
        "parser_id": "test-parser",
        "parser_version": "1.0",
        "source_locator": LOCATOR,
    }
    message_identifier = message_id(document_identifier, "message-1")
    message = {
        "schema_id": "cics.message_record.v1",
        "schema_version": 1,
        "message_id": message_identifier,
        "document_id": document_identifier,
        "source_order": 0,
        "role": "user",
        "content": "fixture",
        "content_hash": "b" * 64,
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }
    native_node = "root"
    node_identifier = node_id(document_identifier, native_node)
    graph = {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "current_node_id": node_identifier,
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }
    node = {
        "schema_id": "cics.graph_node_record.v1",
        "schema_version": 1,
        "node_id": node_identifier,
        "document_id": document_identifier,
        "native_node_id": native_node,
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": message_identifier,
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }

    edges = []
    if unresolved_edge:
        edge_locator = {"locator_type": "test", "value": "edge-0"}
        edges.append({
            "schema_id": "cics.graph_edge_record.v1",
            "schema_version": 1,
            "edge_id": edge_id(
                document_identifier,
                relationship_type="reply",
                source_native_node_id="root",
                target_native_node_id="missing",
                source_locator=edge_locator,
                edge_ordinal=0,
            ),
            "document_id": document_identifier,
            "relationship_type": "reply",
            "source_endpoint": {
                "native_node_id": "root",
                "node_id": node_identifier,
                "resolution_status": "resolved",
                "candidate_node_ids": [],
            },
            "target_endpoint": {
                "native_node_id": "missing",
                "node_id": None,
                "resolution_status": "unresolved",
                "candidate_node_ids": [],
            },
            "edge_ordinal": 0,
            "source_locator": edge_locator,
            "parser_id": "test-parser",
            "parser_version": "1.0",
        })

    records = {
        "sources": [source],
        "documents": [document],
        "messages": [message],
        "conversation_graphs": [graph],
        "graph_nodes": [node],
        "graph_edges": edges,
    }

    manifests = {}
    for family, family_records in records.items():
        data = serialize_manifest_records(family_records, family)
        schema_name, manifest_schema = MANIFEST_FAMILIES[family]
        record_schema = {
            "source": "cics.source_record.v1",
            "document": "cics.document_record.v1",
            "message": "cics.message_record.v1",
            "conversation_graph": "cics.conversation_graph_record.v1",
            "graph_node": "cics.graph_node_record.v1",
            "graph_edge": "cics.graph_edge_record.v1",
        }[schema_name]

        upstream_families = {
            "sources": (),
            "documents": ("sources",),
            "messages": ("documents",),
            "conversation_graphs": ("documents",),
            "graph_nodes": ("documents", "conversation_graphs"),
            "graph_edges": ("documents", "conversation_graphs", "graph_nodes"),
        }[family]
        refs = sorted(
            [
                {
                    "manifest_family": upstream,
                    "manifest_id": manifests[upstream][0]["manifest_id"],
                    "manifest_hash": manifests[upstream][0]["manifest_hash"],
                }
                for upstream in upstream_families
            ],
            key=lambda ref: (
                ref["manifest_family"],
                ref["manifest_id"],
                ref["manifest_hash"],
            ),
        )
        digest = manifest_hash(data)
        fields = {
            "manifest_schema_id": manifest_schema,
            "manifest_version": "1",
            "record_schema_id": record_schema,
            "manifest_hash": digest,
            "input_manifest_refs": refs,
            "policy_hash": POLICY_HASH,
        }
        metadata = {
            "manifest_id": manifest_id(**fields),
            "manifest_schema_id": manifest_schema,
            "manifest_version": "1",
            "record_schema_id": record_schema,
            "record_count": len(family_records),
            "manifest_hash": digest,
            "created_at_utc": "2026-11-29T12:00:00Z",
            "producer_id": "cics",
            "producer_version": "1.0.0",
            "input_manifest_refs": refs,
            "policy_hash": POLICY_HASH,
        }
        manifests[family] = (metadata, data)

    return manifests


def test_accepts_complete_corpus():
    validate_corpus(build_corpus())


def test_rejects_missing_manifest_family():
    manifests = build_corpus()
    del manifests["messages"]

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("Missing required messages" in error for error in exc.errors)
    else:
        raise AssertionError("Expected missing manifest failure")


def test_rejects_upstream_manifest_identity_mismatch():
    manifests = build_corpus()
    metadata, data = manifests["documents"]
    metadata = dict(metadata)
    refs = [dict(ref) for ref in metadata["input_manifest_refs"]]
    refs[0]["manifest_id"] = "mft_" + "f" * 64
    metadata["input_manifest_refs"] = refs
    metadata["manifest_id"] = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version=metadata["manifest_version"],
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=refs,
        policy_hash=metadata["policy_hash"],
    )
    manifests["documents"] = (metadata, data)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("manifest_id mismatch" in error for error in exc.errors)
    else:
        raise AssertionError("Expected upstream identity mismatch")


def test_rejects_document_with_unknown_source():
    manifests = build_corpus()
    metadata, data = manifests["documents"]
    import json
    records = [
        {
            **json.loads(line),
            "source_id": "src_" + "f" * 64,
        }
        for line in data.decode().splitlines()
    ]

--- Contract source-format and graph sections ---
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
### Graph record family

ChatGPT export formats that expose conversation topology use three distinct graph record types. Graph records preserve native topology independently of normalized message content.

#### 8.1 `conversation_graph_record_v1`

One graph envelope exists per document whose source format exposes conversation topology.

**Required fields**

```text
schema_id
schema_version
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

## Assistant

The source-format contract gives us a stable discriminator, but there is an inconsistency to resolve before wiring it in:

- The ingestion parser declares `SOURCE_FORMAT = "chatgpt_export_json"`.
- The corpus test fixture uses `"chatgpt_export"`.
- The contract names `chatgpt_export_json` as a registered-format example, but does not explicitly state that every format in that namespace must use mapping-tree validation.

I also noticed the parent-message comment in `validation.py` still describes the constraint we just removed. That stale comment should be corrected as part of the cleanup.Run this targeted inspection:

```bash
printf '%s\n' '--- Mapping-tree contract ---'
sed -n '930,958p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '\n%s\n' '--- ChatGPT parser validation ---'
sed -n '470,510p' src/cics/ingestion/chatgpt_export.py
printf '\n%s\n' '--- Source-format declarations and fixtures ---'
grep -Rni --exclude-dir=__pycache__ -E 'chatgpt_export_json|chatgpt_export|mapping.tree' src tests docs/reconstruction
```

We should only enforce mapping-tree rules in corpus validation when the source format's contract explicitly identifies that projection. We should not infer it from the existence of parent/child fields.

## User

\--- Mapping-tree contract --- \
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
&#x20;\
\--- ChatGPT parser validation --- \
&#x20;       "document_id": document_identifier, \
&#x20;       "current_node_id": ( \
&#x20;           node_ids[current_native_id] if current_native_id is not None else None \
&#x20;       ), \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "conversation", \
&#x20;           "value": conversation_id, \
&#x20;       }, \
&#x20;       "parser_id": PARSER_ID, \
&#x20;       "parser_version": PARSER_VERSION, \
&#x20;       "metadata": { \
&#x20;           "root_node_id": node_ids[root_native_id], \
&#x20;           "source_current_node": data.get("current_node"), \
&#x20;       }, \
&#x20;   } \
&#x20;\
&#x20;   validators = load_validators(schema_root, names=PARSER_SCHEMA_NAMES) \
&#x20;\
&#x20;   \_validate_record(validators["source"], source_record, "source") \
&#x20;   \_validate_record(validators["document"], document_record, "document") \
&#x20;   \_validate_record(validators["conversation_graph"], graph_record, "graph") \
&#x20;\
&#x20;   for index, record in enumerate(message_records): \
&#x20;       \_validate_record(validators["message"], record, f"message[{index}]") \
&#x20;   for index, record in enumerate(node_records): \
&#x20;       \_validate_record(validators["graph_node"], record, f"node[{index}]") \
&#x20;   for index, record in enumerate(edge_records): \
&#x20;       \_validate_record(validators["graph_edge"], record, f"edge[{index}]") \
&#x20;\
&#x20;   validate_conversation_graph(graph_record, node_records, message_records) \
&#x20;   validate_mapping_tree_projection(graph_record, node_records, message_records) \
&#x20;   validate_graph_edges(graph_record, node_records, message_records, edge_records) \
&#x20;\
&#x20;   report = { \
&#x20;       "conversation_id": conversation_id, \
&#x20;       "document_id": document_identifier, \
&#x20;       "source_id": source_identifier, \
&#x20;       "mapping_node_count": len(node_records), \
&#x20;       "message_count": len(message_records), \
&#x20;       "structural_node_count": len(node_records) - len(message_records), \
&#x20;       "edge_count": len(edge_records), \
&#x20;\
\--- Source-format declarations and fixtures --- \
src/chat_intelligence_and_continuity_system.egg-info/SOURCES.txt:15:src/cics/ingestion/**chatgpt_export**.py \
src/cics/graph/validation.py:306:def validate\_**mapping_tree**\_projection( \
src/cics/graph/validation.py:314:    relationships represent a **mapping tree**. \
src/cics/graph/validation.py:378:            "A non-empty **mapping-tree** projection must have exactly one " \
src/cics/graph/validation.py:418:                "Nodes are not reachable from the **mapping-tree** root: " \
src/cics/ingestion/chatgpt_export.py:22:    validate\_**mapping_tree**\_projection, \
src/cics/ingestion/chatgpt_export.py:34:SOURCE_FORMAT = "**chatgpt_export_json**" \
src/cics/ingestion/chatgpt_export.py:35:PARSER_ID = "cics.**chatgpt_export**" \
src/cics/ingestion/chatgpt_export.py:37:CONTENT_PROJECTION_POLICY = "**chatgpt_export**\_text_v1" \
src/cics/ingestion/chatgpt_export.py:228:        "**chatgpt_export**", \
src/cics/ingestion/chatgpt_export.py:500:    validate\_**mapping_tree**\_projection(graph_record, node_records, message_records) \
tests/unit/test_identity.py:24:    first = source_id("**chatgpt_export_json**", payload) \
tests/unit/test_identity.py:25:    second = source_id("**chatgpt_export_json**", payload) \
tests/unit/test_identity.py:34:    first = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:35:    second = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:42:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:43:    other_doc = document_id_from_native("**chatgpt_export_json**", "conversation", "xyz-789") \
tests/unit/test_identity.py:56:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:57:    other_doc = document_id_from_native("**chatgpt_export_json**", "conversation", "xyz-789") \
tests/unit/test_identity.py:75:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:92:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:117:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:125:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_identity.py:137:    doc = document_id_from_native("**chatgpt_export_json**", "conversation", "abc-123") \
tests/unit/test_chatgpt_export.py:5:from cics.ingestion.**chatgpt_export** import ( \
tests/unit/test_chatgpt_export.py:292:    import cics.ingestion.**chatgpt_export** as parser \
tests/unit/test_manifest.py:19:        "source_format": "**chatgpt_export**", \
tests/unit/test_graph_validation.py:8:    validate\_**mapping_tree**\_projection, \
tests/unit/test_graph_validation.py:134:    validate\_**mapping_tree**\_projection( \
tests/unit/test_graph_validation.py:254:# **Mapping-tree** projection integrity \
tests/unit/test_graph_validation.py:257:def test_accepts_valid\_**mapping_tree**() -> None: \
tests/unit/test_graph_validation.py:329:def test_accepts_deep\_**mapping_tree**\_without_recursion_failure() -> None: \
tests/unit/test_schemas.py:55:        "parser_id": "**chatgpt_export**", \
tests/unit/test_schemas.py:70:        "parser_id": "**chatgpt_export**", \
tests/unit/test_schemas.py:100:        "parser_id": "**chatgpt_export**", \
tests/unit/test_corpus_validation.py:26:        "source_id": source_id("**chatgpt_export**", b"fixture"), \
tests/unit/test_corpus_validation.py:27:        "source_format": "**chatgpt_export**", \
tests/unit/test_corpus_validation.py:32:        "**chatgpt_export**", "conversation", "fixture-document" \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:135:- \`source_format\` is a stable namespace such as \`**chatgpt_export_json**\`, \`chatgpt_conversation_js\
on\`, \`markdown_transcript\`, or another formally registered format. \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:950:- For the declared ChatGPT **mapping-tree** projection, every non-null parent and child reference r\
esolves within the same document, parent/child references are reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles. \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:951:- Those single-root/acyclic constraints apply only to the **mapping-tree** projection. They are not\
&#x20;universal constraints on graph-edge records. \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1084:- tree-only constraints are applied only to an explicitly selected **mapping-tree** projection; \
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:56:| Native ChatGPT export ingestion | \`src/cics/ingestion/**chatgpt_export**.py\` parses exact UTF-8 JSON byte\
s, preserves source provenance and original content metadata, projects message text under an explicit policy, and emits canonical source/document/message/gr\
aph/node/edge records. | Implemented; synthetic regression suite and 28-export corpus validation completed | \
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:57:| Graph integrity | Parsed graph records are checked against conversation-graph, **mapping-tree**, and edge\
&#x20;integrity validators; structural nodes and native edge order are preserved. | Implemented and exercised by parser tests and corpus validation |\
&#x20;\
&#x20;

## Assistant

The evidence is now sufficient to establish the intended validation mode: the ChatGPT export parser explicitly invokes `validate_mapping_tree_projection()` for its output. Its declared source format is `chatgpt_export_json`.

Therefore, corpus validation should apply strict mapping-tree checks to documents whose registered source format is `chatgpt_export_json`, while retaining general graph validation for other formats.

There is also a related identity inconsistency: the parser declares `chatgpt_export_json` but derives its document ID using `chatgpt_export`. The corpus fixture repeats the older namespace. We should resolve that before using `source_format` as the validation discriminator.Run this inspection:

```bash id="cics-format-identity"
sed -n '215,245p' src/cics/ingestion/chatgpt_export.py
printf '\n--- Identity contract ---\n'
sed -n '75,125p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
printf '\n--- Identity tests ---\n'
sed -n '1,65p' tests/unit/test_identity.py
```

I want the parser, identity contract, and tests to agree on one namespace before changing either validation or identity behavior.

## User

ordered_native_ids = _ordered_node_ids(mapping, root_native_id)

    current_native_id = data.get("current_node")
    if current_native_id in (None, ""):
        current_native_id = None
    elif current_native_id not in mapping:
        raise ChatGPTExportError(
            f"Current node {current_native_id!r} is absent from mapping."
        )

    exact_hash = blake3_hex(raw_bytes)
    source_identifier = source_id(SOURCE_FORMAT, raw_bytes)
    document_identifier = document_id_from_native(
        "chatgpt_export",
        "conversation",
        conversation_id,
    )

    source_record = {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": source_identifier,
        "source_format": SOURCE_FORMAT,
        "content_hash": exact_hash,
        "byte_length": len(raw_bytes),
        "media_type": "application/json",
    }
    if observed_name:
        source_record["observed_name"] = Path(observed_name).name

    document_record = {

--- Identity contract ---

The exact encoded length is an implementation detail, but canonical IDs must not be shortened so aggressively that collision handling becomes a practical concern. The recovered R2 ten-hex source token is therefore not sufficient as the canonical identifier.

## 4. Source identity

A **registered source** is the immutable input object supplied to CICS, such as a raw exported conversation file or another registered evidence file.

### Canonical rule

`source_id` is content-addressed from the exact registered source bytes plus an explicit source-format namespace.

Conceptually:

```text
source_id = BLAKE3(source_format + NUL + exact_source_bytes)
```

Properties:

- moving or renaming the source does not change `source_id`;
- two byte-identical copies of the same source format resolve to the same source identity;
- modifying any source byte produces a different identity;
- source format is included so equal byte strings under materially different input contracts do not silently collapse.

Observed filename, absolute path, machine, mount point, import time, and storage URI are provenance fields, not identity inputs.

## 5. Document / conversation identity

A **document** is the logical unit parsed from a registered source. For ChatGPT exports this normally means a conversation.

### Preferred rule

When the source format contains a stable native object ID, canonical `document_id` is derived from:

```text
source_format namespace + native object type + native object ID
```

The registered `source_id` remains a provenance link but is not required to be part of the document identity when the native ID is authoritative and stable. This allows the same logical exported conversation to remain the same document across repeated archive exports.

### Fallback rule

When no stable native ID exists, derive `document_id` from a canonical document fingerprint based on normalized logical content and stable source-local structure, not path or filename.

Fallback identity must be versioned because changes to canonicalization rules can change the resulting identifier.

### Required provenance fields

A document record must retain at least:

- `document_id`;

--- Identity tests ---
import re

import pytest

from cics.provenance import (
    chunk_id,
    document_id_from_native,
    edge_id,
    embedding_build_id,
    message_id,
    new_artifact_id,
    node_id,
    source_id,
    validate_entity_id,
    validate_hash_id,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import manifest_id



def test_source_identity_depends_on_format_and_exact_bytes() -> None:
    payload = b'{"conversation":"same bytes"}'
    first = source_id("chatgpt_export_json", payload)
    second = source_id("chatgpt_export_json", payload)
    different_format = source_id("other_json", payload)

    assert first == second
    assert first != different_format
    assert re.fullmatch(r"src_[a-f0-9]{64}", first)


def test_native_document_identity_is_location_independent() -> None:
    first = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    second = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")

    assert first == second
    assert re.fullmatch(r"doc_[a-f0-9]{64}", first)


def test_graph_node_identity_is_stable_and_document_scoped() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")

    first = node_id(doc, "native-node-1")

    assert first == node_id(doc, "native-node-1")
    assert first != node_id(doc, "native-node-2")
    assert first != node_id(other_doc, "native-node-1")
    assert re.fullmatch(r"node_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="node") == first



def test_graph_edge_identity_is_stable_and_document_scoped() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "native-parent/children/0"},
        "edge_ordinal": 0,
    }

## Assistant

The identity contract confirms that `document_id` must use the source-format namespace. The parser's current `"chatgpt_export"` argument is inconsistent with its declared `SOURCE_FORMAT` and the identity tests.

Correct the parser and corpus fixture to use `chatgpt_export_json`. Keep `PARSER_ID` and content-projection policy identifiers unchanged; they are separate namespaces.

Run this guarded edit:

```bash
python - <<'PY'
from pathlib import Path

changes = {
    Path("src/cics/ingestion/chatgpt_export.py"): (
        'document_id_from_native(\n'
        '        "chatgpt_export",\n'
        '        "conversation",\n'
        '        conversation_id,\n'
        '    )',
        'document_id_from_native(\n'
        '        SOURCE_FORMAT,\n'
        '        "conversation",\n'
        '        conversation_id,\n'
        '    )',
    ),
    Path("tests/unit/test_corpus_validation.py"): (
        'source_id("chatgpt_export", b"fixture")',
        'source_id("chatgpt_export_json", b"fixture")',
    ),
}

for path, (old, new) in changes.items():
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"STOP: expected exactly one target in {path}")
    path.write_text(text.replace(old, new))

path = Path("tests/unit/test_corpus_validation.py")
text = path.read_text()
old = 'source_format": "chatgpt_export"'
new = 'source_format": "chatgpt_export_json"'
if text.count(old) != 1:
    raise SystemExit("STOP: expected exactly one source_format fixture")
text = text.replace(old, new)

old = 'document_id_from_native(\n        "chatgpt_export", "conversation", "fixture-document"\n    )'
new = 'document_id_from_native(\n        "chatgpt_export_json", "conversation", "fixture-document"\n    )'
if text.count(old) != 1:
    raise SystemExit("STOP: expected exactly one document identity fixture")
path.write_text(text.replace(old, new))

print("Aligned parser and corpus fixture document identity namespaces.")
PY
```

Then run the focused parser, corpus, and identity tests.

## User

how about you give me those tesets

## Assistant

Run the focused tests with this single command from the CICS repository root:

```bash
python -m pytest -q \
  tests/unit/test_chatgpt_export.py \
  tests/unit/test_corpus_validation.py \
  tests/unit/test_identity.py
```

Paste the complete output, including any failures.

## User

tests/unit/test_chatgpt_export.py \
  tests/unit/test_corpus_validation.py \
  tests/unit/test_identity.py
/usr/bin/python: No module named pytest

## Assistant

`pytest` is not installed in the system Python environment. The project may have its own virtual environment or development dependency setup.

Run this single inspection command from the CICS repository root:

```bash
printf '%s\n' '--- Python environments ---'
ls -ld .venv venv 2>/dev/null
printf '\n%s\n' '--- Project test configuration ---'
grep -n -A 12 -B 3 -E 'pytest|test' pyproject.toml
printf '\n%s\n' '--- Available pytest executables ---'
command -v pytest || true
command -v uv || true
```

I'll use the environment the project already defines rather than installing packages into SteamOS's system Python.

## User

\--- Python environments --- \
drwxr-xr-x 5 deck deck 4096 Nov 28 11:58 **.venv** \
&#x20;\
\--- Project test configuration --- \
14-] \
15- \
16-[project.optional-dependencies] \
17:**test** = ["**pytest**>=8,<10"] \
18- \
19-[tool.setuptools.packages.find] \
20-where = ["src"] \
21- \
22:[tool.**pytest**.ini_options] \
23-pythonpath = ["src"] \
24:**test**paths = ["**test**s"] \
&#x20;\
\--- Available pytest executables ---\
&#x20;\
&#x20;

## Assistant

The project has a `.venv`, and `pytest` is declared in its test extras. Use the project environment:

```bash id="cics-focused-tests"
.venv/bin/python -m pytest -q \
  tests/unit/test_chatgpt_export.py \
  tests/unit/test_corpus_validation.py \
  tests/unit/test_identity.py
```

Paste the output. If the virtual environment also lacks pytest, we'll address that separately.

## User

.................................F......................................                                                                             [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_accepts_general_graph_with_multiple_roots \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_accepts_general_graph_with_multiple_roots(): \
&#x20;       manifests = build_corpus() \
&#x20;       nodes = records_for(manifests, "graph_nodes") \
&#x20;       document_identifier = nodes[0]["document_id"] \
&#x20;       nodes.append({ \
&#x20;           \*\*nodes[0], \
&#x20;           "node_id": node_id(document_identifier, "second-root"), \
&#x20;           "native_node_id": "second-root", \
&#x20;           "parent_node_id": None, \
&#x20;           "child_node_ids": [], \
&#x20;           "message_id": None, \
&#x20;       }) \
&#x20;       replace_family_records(manifests, "graph_nodes", nodes) \
&#x20;    \
\>       validate_corpus(manifests) \
&#x20;\
**tests/unit/test_corpus_validation.py**:418:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
manifests = {'sources': ({'manifest_id': 'mft_b3100ae611d395769136ee30c18af8e5b22d2e6004131d0d26d52ba6703c7415', 'manifest_schema\_...,"source_locator":{"loc\
ator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...} \
schema_root = None \
&#x20;\
&#x20;   def validate_corpus( \
&#x20;       manifests: Mapping[str, tuple[Mapping[str, Any], bytes]], \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate all six intake manifests and their cross-family references. \
&#x20;    \
&#x20;       \`\`manifests\`\` maps each manifest family to \`\`(metadata, JSONL bytes)\`\`. \
&#x20;       Every family is required. The function validates exact lineage against \
&#x20;       the supplied upstream manifests before checking record references. \
&#x20;       """ \
&#x20;       errors: list[str] = [] \
&#x20;       expected_families = set(MANIFEST_FAMILIES) \
&#x20;       supplied_families = set(manifests) \
&#x20;    \
&#x20;       for family in sorted(expected_families - supplied_families): \
&#x20;           errors.append(f"Missing required {family} manifest") \
&#x20;       for family in sorted(supplied_families - expected_families): \
&#x20;           errors.append(f"Unknown manifest family {family!r}") \
&#x20;       if errors: \
&#x20;           raise CorpusValidationError(errors) \
&#x20;    \
&#x20;       metadata_by_family: dict[str, Mapping[str, Any]] = {} \
&#x20;       records_by_family: dict[str, list[dict[str, Any]]] = {} \
&#x20;    \
&#x20;       for family in MANIFEST_FAMILIES: \
&#x20;           metadata, data = manifests[family] \
&#x20;           try: \
&#x20;               validate_manifest(metadata, data, family, schema_root=schema_root) \
&#x20;               metadata_by_family[family] = metadata \
&#x20;               records_by_family[family] = \_records_from_jsonl(data) \
&#x20;           except (ManifestValidationError, UnicodeDecodeError, json.JSONDecodeError) as exc: \
&#x20;               errors.append(f"{family} manifest is invalid: {exc}") \
&#x20;    \
&#x20;       if errors: \
\>           raise CorpusValidationError(errors) \
**E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:** \
**E           - graph_nodes manifest is invalid: Invalid UTF-8 JSONL: Extra data: line 2 column 1 (char 486)** \
&#x20;\
**src/cics/corpus/validation.py**:90: CorpusValidationError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_corpus_validation.py::**test_accepts_general_graph_with_multiple_roots** - cics.corpus.validation.CorpusValidationError: Corpus validatio\
n failed: \
**1 failed**, 71 passed in 3.63s\
&#x20;\
&#x20;

## Assistant

The result is **71 passed, 1 failed**. The failure is in the corpus test fixture: `graph_nodes` is being supplied as invalid JSONL (`Extra data: line 2`), so validation never reaches the multiple-roots assertion.

There is also an important semantic point: this test represents a general graph, not a ChatGPT mapping-tree projection. It should remain valid with multiple roots. We need to preserve that distinction in the test data.

Run this inspection:

```bash
sed -n '1,115p' tests/unit/test_corpus_validation.py
printf '\n--- Record replacement helper and failing test ---\n'
sed -n '370,430p' tests/unit/test_corpus_validation.py
```

I'll identify the fixture serialization issue and the correct source-format setup before changing anything.

## User

from cics.corpus import (
    CorpusValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_corpus,
)
from cics.corpus.manifest import MANIFEST_FAMILIES
from cics.provenance import (
    document_id_from_native,
    edge_id,
    manifest_id,
    message_id,
    node_id,
    source_id,
)


POLICY_HASH = "c" * 64
LOCATOR = {"locator_type": "test", "value": "fixture"}


def build_corpus(*, unresolved_edge=False):
    source = {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": source_id("chatgpt_export_json", b"fixture"),
        "source_format": "chatgpt_export_json",
        "content_hash": "a" * 64,
        "byte_length": 7,
    }
    document_identifier = document_id_from_native(
        "chatgpt_export_json", "conversation", "fixture-document"
    )
    document = {
        "schema_id": "cics.document_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "source_id": source["source_id"],
        "document_type": "conversation",
        "parser_id": "test-parser",
        "parser_version": "1.0",
        "source_locator": LOCATOR,
    }
    message_identifier = message_id(document_identifier, "message-1")
    message = {
        "schema_id": "cics.message_record.v1",
        "schema_version": 1,
        "message_id": message_identifier,
        "document_id": document_identifier,
        "source_order": 0,
        "role": "user",
        "content": "fixture",
        "content_hash": "b" * 64,
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }
    native_node = "root"
    node_identifier = node_id(document_identifier, native_node)
    graph = {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "current_node_id": node_identifier,
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }
    node = {
        "schema_id": "cics.graph_node_record.v1",
        "schema_version": 1,
        "node_id": node_identifier,
        "document_id": document_identifier,
        "native_node_id": native_node,
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": message_identifier,
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }

    edges = []
    if unresolved_edge:
        edge_locator = {"locator_type": "test", "value": "edge-0"}
        edges.append({
            "schema_id": "cics.graph_edge_record.v1",
            "schema_version": 1,
            "edge_id": edge_id(
                document_identifier,
                relationship_type="reply",
                source_native_node_id="root",
                target_native_node_id="missing",
                source_locator=edge_locator,
                edge_ordinal=0,
            ),
            "document_id": document_identifier,
            "relationship_type": "reply",
            "source_endpoint": {
                "native_node_id": "root",
                "node_id": node_identifier,
                "resolution_status": "resolved",
                "candidate_node_ids": [],
            },
            "target_endpoint": {
                "native_node_id": "missing",
                "node_id": None,
                "resolution_status": "unresolved",
                "candidate_node_ids": [],
            },
            "edge_ordinal": 0,
            "source_locator": edge_locator,
            "parser_id": "test-parser",
            "parser_version": "1.0",
        })

--- Record replacement helper and failing test ---
    }
    replace_family_records(manifests, "graph_edges", edges)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("missing node" in error.lower() for error in exc.errors)
    else:
        raise AssertionError("Expected missing resolved endpoint failure")


def test_accepts_ambiguous_edge_endpoint_with_candidates():
    manifests = build_corpus(unresolved_edge=True)
    edges = records_for(manifests, "graph_edges")
    nodes = records_for(manifests, "graph_nodes")
    edges[0]["target_endpoint"] = {
        "native_node_id": "ambiguous-native-id",
        "node_id": None,
        "resolution_status": "ambiguous",
        "candidate_node_ids": [nodes[0]["node_id"]],
    }
    edges[0]["edge_id"] = edge_id(
        edges[0]["document_id"],
        relationship_type=edges[0]["relationship_type"],
        source_native_node_id=edges[0]["source_endpoint"]["native_node_id"],
        target_native_node_id="ambiguous-native-id",
        source_locator=edges[0]["source_locator"],
        edge_ordinal=edges[0]["edge_ordinal"],
    )
    replace_family_records(manifests, "graph_edges", edges)

    validate_corpus(manifests)


def test_accepts_general_graph_with_multiple_roots():
    manifests = build_corpus()
    nodes = records_for(manifests, "graph_nodes")
    document_identifier = nodes[0]["document_id"]
    nodes.append({
        **nodes[0],
        "node_id": node_id(document_identifier, "second-root"),
        "native_node_id": "second-root",
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": None,
    })
    replace_family_records(manifests, "graph_nodes", nodes)

    validate_corpus(manifests)


def test_rejects_graph_nodes_without_conversation_graph_record():
    manifests = build_corpus()
    replace_family_records(manifests, "conversation_graphs", [])

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any(
            "have no conversation graph record" in error
            for error in exc.errors

## Assistant

The fixture confirms the test is intended to exercise a general graph, but its source is currently declared as `chatgpt_export_json`. That declaration would make it subject to mapping-tree validation once we add the format-specific gate.

We need to change this test fixture to a non-mapping-tree source format, rather than weakening the validator. First, inspect the helper that rewrites manifest records:

```bash
sed -n '105,180p' tests/unit/test_corpus_validation.py
```

The malformed JSONL may be caused by that helper's serialization or manifest-hash handling. I want to fix the actual cause rather than mask it.

## User

"target_endpoint": {
                "native_node_id": "missing",
                "node_id": None,
                "resolution_status": "unresolved",
                "candidate_node_ids": [],
            },
            "edge_ordinal": 0,
            "source_locator": edge_locator,
            "parser_id": "test-parser",
            "parser_version": "1.0",
        })

    records = {
        "sources": [source],
        "documents": [document],
        "messages": [message],
        "conversation_graphs": [graph],
        "graph_nodes": [node],
        "graph_edges": edges,
    }

    manifests = {}
    for family, family_records in records.items():
        data = serialize_manifest_records(family_records, family)
        schema_name, manifest_schema = MANIFEST_FAMILIES[family]
        record_schema = {
            "source": "cics.source_record.v1",
            "document": "cics.document_record.v1",
            "message": "cics.message_record.v1",
            "conversation_graph": "cics.conversation_graph_record.v1",
            "graph_node": "cics.graph_node_record.v1",
            "graph_edge": "cics.graph_edge_record.v1",
        }[schema_name]

        upstream_families = {
            "sources": (),
            "documents": ("sources",),
            "messages": ("documents",),
            "conversation_graphs": ("documents",),
            "graph_nodes": ("documents", "conversation_graphs"),
            "graph_edges": ("documents", "conversation_graphs", "graph_nodes"),
        }[family]
        refs = sorted(
            [
                {
                    "manifest_family": upstream,
                    "manifest_id": manifests[upstream][0]["manifest_id"],
                    "manifest_hash": manifests[upstream][0]["manifest_hash"],
                }
                for upstream in upstream_families
            ],
            key=lambda ref: (
                ref["manifest_family"],
                ref["manifest_id"],
                ref["manifest_hash"],
            ),
        )
        digest = manifest_hash(data)
        fields = {
            "manifest_schema_id": manifest_schema,
            "manifest_version": "1",
            "record_schema_id": record_schema,
            "manifest_hash": digest,
            "input_manifest_refs": refs,
            "policy_hash": POLICY_HASH,
        }
        metadata = {
            "manifest_id": manifest_id(**fields),
            "manifest_schema_id": manifest_schema,
            "manifest_version": "1",
            "record_schema_id": record_schema,
            "record_count": len(family_records),
            "manifest_hash": digest,
            "created_at_utc": "2026-11-29T12:00:00Z",
            "producer_id": "cics",
            "producer_version": "1.0.0",

## Assistant

The corpus builder serializes records correctly through `serialize_manifest_records()`. The failure is likely in `replace_family_records()`, which runs after the test appends its second node.

Please provide the rest of the helper and its call sites:

```bash
sed -n '180,260p' tests/unit/test_corpus_validation.py
```

I’ll use that to isolate the JSONL corruption before changing the source-format test setup.
