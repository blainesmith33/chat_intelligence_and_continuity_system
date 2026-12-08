# Explain Data Export (39)

- Conversation ID: `6b0b54df-3564-83e8-8215-efb6773b6de5`
- Exported: 2026-12-08T21:58:24.851Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

import json \
from pathlib import Path \
&#x20;\
import pytest \
from jsonschema import Draft202012Validator, ValidationError \
&#x20;\
&#x20;\
SCHEMA_ROOT = Path(\_\_file\_\_).resolve().parents[2] / "schemas" \
&#x20;\
EXPECTED_SCHEMAS = { \
&#x20;   "source_record_v1.json", \
&#x20;   "document_record_v1.json", \
&#x20;   "message_record_v1.json", \
&#x20;   "conversation_graph_record_v1.json", \
&#x20;   "graph_node_record_v1.json", \
&#x20;   "graph_edge_record_v1.json", \
&#x20;   "chunk_record_v1.json", \
&#x20;   "embedding_manifest_record_v1.json", \
&#x20;   "vector_payload_v1.json", \
&#x20;   "artifact_metadata_v1.json", \
&#x20;   "artifact_event_v1.json", \
&#x20;   "entity_v1.json", \
} \
&#x20;\
&#x20;\
def load_schema(filename: str) -> dict: \
&#x20;   return json.loads( \
&#x20;       (SCHEMA_ROOT / filename).read_text(encoding="utf-8") \
&#x20;   ) \
&#x20;\
&#x20;\
def graph_node_record() -> dict: \
&#x20;   return { \
&#x20;       "schema_id": "cics.graph_node_record.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "node_id": "node\_" + "a" \* 64, \
&#x20;       "document_id": "doc\_" + "b" \* 64, \
&#x20;       "native_node_id": "native-node-1", \
&#x20;       "parent_node_id": None, \
&#x20;       "child_node_ids": [], \
&#x20;       "message_id": None, \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "conversation_graph_node", \
&#x20;           "value": "native-node-1", \
&#x20;       }, \
&#x20;       "parser_id": "chatgpt_export", \
&#x20;       "parser_version": "1.0.0", \
&#x20;   } \
&#x20;\
&#x20;\
def conversation_graph_record() -> dict: \
&#x20;   return { \
&#x20;       "schema_id": "cics.conversation_graph_record.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "document_id": "doc\_" + "b" \* 64, \
&#x20;       "current_node_id": "node\_" + "a" \* 64, \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "conversation", \
&#x20;           "value": "native-conversation-1", \
&#x20;       }, \
&#x20;       "parser_id": "chatgpt_export", \
&#x20;       "parser_version": "1.0.0", \
&#x20;   } \
&#x20;\
&#x20;\
&#x20;\
def graph_edge_record() -> dict: \
&#x20;   return { \
&#x20;       "schema_id": "cics.graph_edge_record.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "edge_id": "edge\_" + "a" \* 64, \
&#x20;       "document_id": "doc\_" + "b" \* 64, \
&#x20;       "relationship_type": "parent_child", \
&#x20;       "source_endpoint": { \
&#x20;           "native_node_id": "native-parent", \
&#x20;           "node_id": "node\_" + "c" \* 64, \
&#x20;           "resolution_status": "resolved", \
&#x20;           "candidate_node_ids": [], \
&#x20;       }, \
&#x20;       "target_endpoint": { \
&#x20;           "native_node_id": "native-missing", \
&#x20;           "node_id": None, \
&#x20;           "resolution_status": "unresolved", \
&#x20;           "candidate_node_ids": [], \
&#x20;       }, \
&#x20;       "edge_ordinal": 0, \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "mapping_edge", \
&#x20;           "value": "native-parent/children/0", \
&#x20;       }, \
&#x20;       "parser_id": "chatgpt_export", \
&#x20;       "parser_version": "1.0.0", \
&#x20;   } \
&#x20;\
&#x20;\
def test_graph_edge_record_preserves_unresolved_endpoint() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   Draft202012Validator(schema).validate(graph_edge_record()) \
&#x20;\
&#x20;\
def test_graph_edge_record_preserves_ambiguous_endpoint_candidates() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   record = graph_edge_record() \
&#x20;   record["target_endpoint"] = { \
&#x20;       "native_node_id": "native-ambiguous", \
&#x20;       "node_id": None, \
&#x20;       "resolution_status": "ambiguous", \
&#x20;       "candidate_node_ids": ["node\_" + "d" \* 64, "node\_" + "e" \* 64], \
&#x20;   } \
&#x20;\
&#x20;   Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_edge_record_rejects_invalid_endpoint_identity() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   record = graph_edge_record() \
&#x20;   record["source_endpoint"]["node_id"] = "msg\_" + "c" \* 64 \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_edge_record_rejects_undeclared_properties() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   record = graph_edge_record() \
&#x20;   record["unexpected_field"] = "not allowed" \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_required_schema_family_exists() -> None: \
&#x20;   actual = {path.name for path in SCHEMA_ROOT.glob("\*.json")} \
&#x20;   assert EXPECTED_SCHEMAS <= actual \
&#x20;\
&#x20;\
def test_schema_family_is_valid_draft_2020_12() -> None: \
&#x20;   for path in sorted(SCHEMA_ROOT.glob("\*.json")): \
&#x20;       schema = json.loads(path.read_text(encoding="utf-8")) \
&#x20;       Draft202012Validator.check_schema(schema) \
&#x20;       assert schema["additionalProperties"] is False \
&#x20;\
&#x20;\
def test_graph_node_record_accepts_root_without_message() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   Draft202012Validator(schema).validate(graph_node_record()) \
&#x20;\
&#x20;\
def test_graph_node_record_accepts_ordered_children_and_message() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   record = graph_node_record() \
&#x20;   record.update( \
&#x20;       { \
&#x20;           "parent_node_id": "node\_" + "c" \* 64, \
&#x20;           "child_node_ids": [ \
&#x20;               "node\_" + "d" \* 64, \
&#x20;               "node\_" + "e" \* 64, \
&#x20;           ], \
&#x20;           "message_id": "msg\_" + "f" \* 64, \
&#x20;       } \
&#x20;   ) \
&#x20;\
&#x20;   Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_requires_explicit_nullable_fields() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;\
&#x20;   for field in ("parent_node_id", "child_node_ids", "message_id"): \
&#x20;       record = graph_node_record() \
&#x20;       del record[field] \
&#x20;\
&#x20;       with pytest.raises(ValidationError): \
&#x20;           Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_rejects_invalid_references() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;\
&#x20;   invalid_cases = ( \
&#x20;       ("node_id", "msg\_" + "a" \* 64), \
&#x20;       ("parent_node_id", "doc\_" + "b" \* 64), \
&#x20;       ("message_id", "node\_" + "c" \* 64), \
&#x20;       ("child_node_ids", ["node_invalid"]), \
&#x20;   ) \
&#x20;\
&#x20;   for field, value in invalid_cases: \
&#x20;       record = graph_node_record() \
&#x20;       record[field] = value \
&#x20;\
&#x20;       with pytest.raises(ValidationError): \
&#x20;           Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_rejects_duplicate_children() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   record = graph_node_record() \
&#x20;   child_id = "node\_" + "d" \* 64 \
&#x20;   record["child_node_ids"] = [child_id, child_id] \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_rejects_undeclared_properties() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   record = graph_node_record() \
&#x20;   record["unexpected_field"] = "not allowed" \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_accepts_current_node() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   Draft202012Validator(schema).validate(conversation_graph_record()) \
&#x20;\
&#x20;\
def test_conversation_graph_record_accepts_null_current_node() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   record["current_node_id"] = None \
&#x20;\
&#x20;   Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_requires_explicit_current_node() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   del record["current_node_id"] \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_rejects_invalid_current_node_id() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   record["current_node_id"] = "msg\_" + "a" \* 64 \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_rejects_undeclared_properties() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   record["unexpected_field"] = "not allowed" \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## User

src/cics/config/\_\_init\_\_.py \
src/cics/config/loader.py \
src/cics/config/models.py \
src/cics/graph/validation.py \
src/cics/\_\_init\_\_.py \
src/cics/provenance/hashing.py \
src/cics/provenance/identity.py \
src/cics/provenance/\_\_init\_\_.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The schema tests establish that all 12 canonical schema files exist, validate as Draft 2020-12 schemas, and reject undeclared properties. They also test several graph-specific cases, including unresolved and ambiguous edge endpoints, structural nodes without messages, nullable graph fields, and invalid references.

**Important limitation:** these are primarily schema-shape tests. They do not establish that CICS can yet produce canonical source/document/message manifests, preserve graph edges from an actual export, or validate cross-record references and manifest integrity.

The file list you supplied confirms the current implementation footprint is still small: config, graph validation, hashing, and identity. I don't see a manifest writer, parser, or chunker in that list. That is an observation about the listed files, not proof that none exist elsewhere.

The schema-test inventory also reveals a coverage gap: there are no record-validation tests shown for the source, document, message, chunk, embedding, vector-payload, artifact, or entity schemas. Those schemas are checked for meta-schema validity, but not yet exercised with representative valid and invalid records.

**Next, let's establish what implementation and test modules actually exist before changing anything.** Run this one command:

```bash
find tests -maxdepth 4 -type f -not -path '*/__pycache__/*' -print | sort
```

That will let us distinguish missing implementation from missing tests and identify the shortest safe route toward chunking.

## User

tests/unit/test_config.py \
tests/unit/test_graph_validation.py \
tests/unit/test_identity.py \
tests/unit/test_schemas.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

That confirms the current test suite has only four unit-test modules:

- `test_config.py`
- `test_graph_validation.py`
- `test_identity.py`
- `test_schemas.py`

There are no dedicated tests yet for manifest construction, parser output, chunk generation, embedding manifests, vector payloads, or artifact lifecycle. The schemas define much of the intended data contract, but the operational pipeline has not yet been demonstrated by this test inventory.

We should now inspect the source tree itself.Run:

```bash
find src/cics -type f -not -path '*/__pycache__/*' -print | sort
```

This is the next decisive inventory: it will show whether any existing parser, manifest, corpus, or chunking implementation is present under a different module name. We should reuse what exists rather than create a parallel architecture.

## User

src/cics/config/\_\_init\_\_.py \
src/cics/config/loader.py \
src/cics/config/models.py \
src/cics/graph/validation.py \
src/cics/\_\_init\_\_.py \
src/cics/provenance/hashing.py \
src/cics/provenance/identity.py \
src/cics/provenance/\_\_init\_\_.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The source inventory is decisive: the current `src/cics` package contains only three implemented areas:

1. **Config** — loading, models, policy projections.
2. **Graph** — existing graph validation.
3. **Provenance** — hashing and identity.

There is no parser, manifest builder/writer, normalized corpus layer, chunker, embedding pipeline, or vector-store integration in the current package.

That changes the immediate plan. We are not choosing between existing chunkers yet; we need to establish the smallest missing foundation that can consume the extracted archive without losing source identity or message structure.

One distinction matters: graph-edge preservation is a required archive-intake responsibility under the contract. It should not be silently discarded just to reach chunking. But we should determine whether graph capture can be implemented alongside normalized message records, without forcing the entire downstream artifact/registry/retrieval system to exist before the first valid chunk can be produced.

**Next command — identify the available extracted conversation corpus and its file sizes:**

```bash
find extracted_chats -maxdepth 1 -type f -name '*.raw.json' -printf '%f\t%s bytes\n' | sort | head -30
```

We need to select a representative input and inspect its actual structure before defining parser behavior or promoting any donor code.

## User

CICS Coding Corpus Expansion_69bcc699-89e0-83e8-9fcc-6e6995bdeb8c.raw\.json      554570 bytes \
CICS - IMP - Execution \_ Debug \_ “Do the Work”\_69b21333-ddec-832e-b489-1650953c426b.raw\.json    155678 bytes \
CICS Index Continuation_69b2470e-8fdc-832e-800f-c0f8c7130db8.raw\.json   172351 bytes \
CICS Phase 1 Setup_69bb51e9-ac90-832c-871a-447459aa89d6.raw\.json        463164 bytes \
CICS Project Index_69b0bb5b-6c78-832c-b272-8d3e77bdc5c1.raw\.json        93590 bytes \
CICS RAG Node chat chunking_69b62acb-5f80-8325-b28f-a01953307b98.raw\.json       732508 bytes \
CICS RAG Node Setup_69b4a8bb-34b8-8333-9a93-201b9988fba0.raw\.json       606623 bytes \
CICS RAG Node Setup b_69b56b7d-c208-8329-97c1-e0d78425752e.raw\.json     430440 bytes \
Classification Pass Pipeline_69bea2dd-c888-83e8-be85-f1f819f51527.raw\.json      896939 bytes \
Coding RAG Milestone_69bc8fd2-9f5c-83e8-9dd9-4713e7824673.raw\.json      1285398 bytes \
Collaboration Hub Design_69bb2dda-d60c-8326-93b3-aa73877771d0.raw\.json  889601 bytes \
Engineering RAG Build_69bec071-1168-83e8-8f5a-e6fca34a16d1.raw\.json     665870 bytes \
Engineering RAG Corpus Completion_69bf3e95-d35c-83e8-a5e9-ae3479771eea.raw\.json 1123423 bytes \
Engineering RAG Handoff_69bfeaff-5358-83e8-aea1-26390283e35a.raw\.json   65388 bytes \
Engineering RAG Hand-off_69c09dec-314c-83e8-a533-a5c92725c2f3.raw\.json  136656 bytes \
Engineering RAG Progress_69bf2afe-ee80-83e8-8785-440ebdf877e0.raw\.json  179261 bytes \
Hand-off Amendment Update_69c010c3-4b2c-83e8-a654-15441f81c9e8.raw\.json 173852 bytes \
Hand-off Instructions and Scope_69c669b7-1598-83e8-aae8-e6ff223da8eb.raw\.json   85617 bytes \
Hand-Off Validation_69b58586-f6a4-8330-83ce-557f2d7b2588.raw\.json       236855 bytes \
IMP chat verification strategy_69c5bf1e-be74-83e8-b1c1-b0fbb928dc18.raw\.json    82755 bytes \
Knowledge Infrastructure Handoff_69bdfadd-ae30-83e8-ad53-3c30ac6c3ca4.raw\.json  526176 bytes \
Multi-AI Collaboration Setup_69b9c72a-54f0-832d-80b8-189ecc2bdcf1.raw\.json      438222 bytes \
Phase 1 Cluster Roles_69ba0236-5954-832a-9718-12f6940a81dd.raw\.json     32599 bytes \
Project Analysis Request_6a6e4ad4-4b8c-83e8-8b04-da656890bf5d.raw\.json  388611 bytes \
Self-Optimizing AI Pipeline_69c0afb5-60e8-83e8-a627-52be3a39ee88.raw\.json       273789 bytes \
Spin Up Environment_69c84495-ae84-83e8-bef0-78900ac6af65.raw\.json       78164 bytes \
System Scale Evolution_69bfeda2-d41c-83e8-bb67-bba32f922161.raw\.json    106655 bytes \
System State Overview_69be0ff9-9160-83e8-8202-f673a2ecf059.raw\.json     587207 bytes \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The corpus contains substantial real-world test material, including multiple CICS/RAG engineering conversations and handoff threads. That is useful: we can validate against actual archive structures rather than inventing a simplified input format.

For the first parser inspection, use one of the smaller, clearly named engineering conversations. We need to see its top-level keys and the shape of its message graph without dumping hundreds of kilobytes into the terminal.Run this single read-only inspection command:

```bash
python - <<'PY'
import json
from pathlib import Path

matches = list(Path("extracted_chats").glob("Engineering RAG Handoff_*.raw.json"))
if len(matches) != 1:
    raise SystemExit(f"Expected exactly one matching file; found {len(matches)}")

path = matches[0]
data = json.loads(path.read_text(encoding="utf-8"))

print(f"FILE: {path.name}")
print(f"ROOT TYPE: {type(data).__name__}")

if isinstance(data, dict):
    print("\nTOP-LEVEL FIELDS:")
    for key, value in data.items():
        detail = f"list[{len(value)}]" if isinstance(value, list) else (
            f"dict[{len(value)}]" if isinstance(value, dict) else type(value).__name__
        )
        print(f"  {key}: {detail}")

    mapping = data.get("mapping")
    if isinstance(mapping, dict):
        print(f"\nMAPPING NODES: {len(mapping)}")
        for node_id, node in list(mapping.items())[:3]:
            print(f"\nNODE ID: {node_id}")
            if isinstance(node, dict):
                print(f"NODE FIELDS: {list(node.keys())}")
                message = node.get("message")
                if isinstance(message, dict):
                    print(f"MESSAGE FIELDS: {list(message.keys())}")
                    content = message.get("content")
                    if isinstance(content, dict):
                        print(f"CONTENT FIELDS: {list(content.keys())}")
                    metadata = message.get("metadata")
                    if isinstance(metadata, dict):
                        print(f"METADATA FIELDS: {list(metadata.keys())}")
PY
```

This will tell us whether the raw file has the expected native `mapping` graph and which message/content/metadata fields the parser must preserve.

## User

import json \
from pathlib import Path \
&#x20;\
matches = list(Path("extracted_chats").glob("Engineering RAG Handoff\_\*.raw\.json")) \
if len(matches) != 1: \
&#x20;   raise SystemExit(f"Expected exactly one matching file; found {len(matches)}") \
&#x20;\
path = matches[0] \
data = json.loads(path.read_text(encoding="utf-8")) \
&#x20;\
print(f"FILE: {path.name}") \
print(f"ROOT TYPE: {type(data).\_\_name\_\_}") \
&#x20;\
if isinstance(data, dict): \
&#x20;   print("\nTOP-LEVEL FIELDS:") \
&#x20;   for key, value in data.items(): \
&#x20;       detail = f"list[{len(value)}]" if isinstance(value, list) else ( \
&#x20;           f"dict[{len(value)}]" if isinstance(value, dict) else type(value).\_\_name\_\_ \
&#x20;       ) \
&#x20;       print(f"  {key}: {detail}") \
&#x20;\
&#x20;   mapping = data.get("mapping") \
&#x20;   if isinstance(mapping, dict): \
&#x20;       print(f"\nMAPPING NODES: {len(mapping)}") \
&#x20;       for node_id, node in list(mapping.items())[:3]\: \
&#x20;           print(f"\nNODE ID: {node_id}") \
&#x20;           if isinstance(node, dict): \
&#x20;               print(f"NODE FIELDS: {list(node.keys())}") \
&#x20;               message = node.get("message") \
&#x20;               if isinstance(message, dict): \
&#x20;                   print(f"MESSAGE FIELDS: {list(message.keys())}") \
&#x20;                   content = message.get("content") \
&#x20;                   if isinstance(content, dict): \
&#x20;                       print(f"CONTENT FIELDS: {list(content.keys())}") \
&#x20;                   metadata = message.get("metadata") \
&#x20;                   if isinstance(metadata, dict): \
&#x20;                       print(f"METADATA FIELDS: {list(metadata.keys())}") \
PY \
FILE: Engineering RAG Handoff_69bfeaff-5358-83e8-aea1-26390283e35a.raw\.json \
ROOT TYPE: dict \
&#x20;\
TOP-LEVEL FIELDS: \
&#x20; \_\_paginatedConversationPage: dict[8] \
&#x20; async_status: NoneType \
&#x20; atlas_mode_enabled: NoneType \
&#x20; blocked_urls: list[0] \
&#x20; context_scopes: list[0] \
&#x20; context_truncation_continuation: NoneType \
&#x20; conversation_id: str \
&#x20; conversation_origin: NoneType \
&#x20; conversation_template_id: str \
&#x20; create_time: float \
&#x20; current_node: str \
&#x20; default_model_slug: str \
&#x20; disabled_tool_ids: list[0] \
&#x20; gizmo_id: str \
&#x20; gizmo_type: str \
&#x20; is_archived: bool \
&#x20; is_do_not_remember: bool \
&#x20; is_read_only: NoneType \
&#x20; is_starred: NoneType \
&#x20; is_study_mode: bool \
&#x20; is_temporary_chat: bool \
&#x20; mapping: dict[13] \
&#x20; memory_scope: str \
&#x20; moderation_results: list[0] \
&#x20; owner: dict[4] \
&#x20; pinned_time: NoneType \
&#x20; plugin_ids: NoneType \
&#x20; safe_urls: list[0] \
&#x20; sugar_item_id: NoneType \
&#x20; sugar_item_visible: bool \
&#x20; title: str \
&#x20; update_time: float \
&#x20; voice: NoneType \
&#x20;\
MAPPING NODES: 13 \
&#x20;\
NODE ID: 10748896-736f-4ea3-b9f6-a353d84d1473 \
NODE FIELDS: ['children', 'id', 'message', 'parent'] \
MESSAGE FIELDS: ['author', 'channel', 'content', 'create_time', 'end_turn', 'id', 'metadata', 'recipient', 'status', 'update_time', 'weight'] \
CONTENT FIELDS: ['content_type', 'parts'] \
METADATA FIELDS: ['can_save', 'developer_mode_connector_ids', 'message_source', 'request_id', 'resolved_model_slug', 'selected_github_repos', 'selected_sour\
ces', 'serialization_metadata', 'turn_exchange_id'] \
&#x20;\
NODE ID: 18a6d726-af9b-4c97-8f34-aaf13e4399e0 \
NODE FIELDS: ['children', 'id', 'message', 'parent'] \
MESSAGE FIELDS: ['author', 'channel', 'content', 'create_time', 'end_turn', 'id', 'metadata', 'recipient', 'status', 'update_time', 'weight'] \
CONTENT FIELDS: ['content_type', 'parts'] \
METADATA FIELDS: ['can_save', 'citations', 'content_references', 'default_model_slug', 'finish_details', 'gizmo_id', 'is_complete', 'message_type', 'model_s\
lug', 'model_switcher_deny', 'parent_id', 'request_id', 'resolved_model_slug', 'search_result_groups', 'turn_exchange_id'] \
&#x20;\
NODE ID: 2d173dd4-f0b2-4e7a-be20-2fc72064287b \
NODE FIELDS: ['children', 'id', 'message', 'parent'] \
MESSAGE FIELDS: ['author', 'channel', 'content', 'create_time', 'end_turn', 'id', 'metadata', 'recipient', 'status', 'update_time', 'weight'] \
CONTENT FIELDS: ['content_type', 'parts'] \
METADATA FIELDS: ['can_save', 'default_model_slug', 'is_visually_hidden_from_conversation', 'message_type', 'model_slug', 'parent_id', 'rebase_developer_mes\
sage', 'request_id', 'turn_exchange_id'] \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This confirms the raw export uses the native ChatGPT conversation graph structure:

- Top-level `conversation_id`, `title`, timestamps, `current_node`, and `mapping`.
- Each mapping entry has `id`, `parent`, `children`, and `message`.
- Messages carry author, channel, content, timestamps, recipient, status, and metadata.
- Content is structured as `content_type` plus `parts`.

The key architectural point: **the mapping is the source of conversation topology; message order must not be inferred from dictionary iteration or a flattened transcript.** We need to preserve every mapping node, including nodes without messages, and every parent/child relationship while separately producing normalized message records.

This sample has 13 nodes, so it is small enough to inspect in detail. Next we need to establish whether all 13 nodes have messages and what their parent/child/current-node relationships look like.Run this read-only structural audit:

```bash
python - <<'PY'
import json
from pathlib import Path

path, = Path("extracted_chats").glob("Engineering RAG Handoff_*.raw.json")
data = json.loads(path.read_text(encoding="utf-8"))
mapping = data["mapping"]

print(f"Conversation: {data.get('title')}")
print(f"Current node: {data.get('current_node')}")
print(f"Mapping nodes: {len(mapping)}")

with_messages = 0
without_messages = 0
for node_id, node in mapping.items():
    message = node.get("message")
    if isinstance(message, dict):
        with_messages += 1
        author = message.get("author") or {}
        content = message.get("content") or {}
        parts = content.get("parts")
        part_count = len(parts) if isinstance(parts, list) else "n/a"
        summary = (
            f"author={author.get('role')}/{author.get('name')} "
            f"channel={message.get('channel')} "
            f"content_type={content.get('content_type')} "
            f"parts={part_count}"
        )
    else:
        without_messages += 1
        summary = "NO MESSAGE"

    parent = node.get("parent")
    children = node.get("children")
    print(
        f"{node_id} | parent={parent} | "
        f"children={children} | {summary}"
    )

print(f"\nNodes with messages: {with_messages}")
print(f"Nodes without messages: {without_messages}")
PY
```

This reveals structural nodes, branching, and message-bearing nodes without printing conversation content. Those are the facts needed to design parser emission and graph-edge preservation correctly.

## User

import json \
from pathlib import Path \
&#x20;\
path, = Path("extracted_chats").glob("Engineering RAG Handoff\_\*.raw\.json") \
data = json.loads(path.read_text(encoding="utf-8")) \
mapping = data["mapping"] \
&#x20;\
print(f"Conversation: {data.get('title')}") \
print(f"Current node: {data.get('current_node')}") \
print(f"Mapping nodes: {len(mapping)}") \
&#x20;\
with_messages = 0 \
without_messages = 0 \
for node_id, node in mapping.items(): \
&#x20;   message = node.get("message") \
&#x20;   if isinstance(message, dict): \
&#x20;       with_messages += 1 \
&#x20;       author = message.get("author") or {} \
&#x20;       content = message.get("content") or {} \
&#x20;       parts = content.get("parts") \
&#x20;       part_count = len(parts) if isinstance(parts, list) else "n/a" \
&#x20;       summary = ( \
&#x20;           f"author={author.get('role')}/{author.get('name')} " \
&#x20;           f"channel={message.get('channel')} " \
&#x20;           f"content_type={content.get('content_type')} " \
&#x20;           f"parts={part_count}" \
&#x20;       ) \
&#x20;   else: \
&#x20;       without_messages += 1 \
&#x20;       summary = "NO MESSAGE" \
&#x20;\
&#x20;   parent = node.get("parent") \
&#x20;   children = node.get("children") \
&#x20;   print( \
&#x20;       f"{node_id} | parent={parent} | " \
&#x20;       f"children={children} | {summary}" \
&#x20;   ) \
&#x20;\
print(f"\nNodes with messages: {with_messages}") \
print(f"Nodes without messages: {without_messages}") \
PY \
Conversation: Engineering RAG Handoff \
Current node: 6790a097-be7f-4740-91f8-976e850a578e \
Mapping nodes: 13 \
10748896-736f-4ea3-b9f6-a353d84d1473 | parent=e4e17339-1659-4594-af2d-838a2d3da8c7 | children=['a82456a3-dafe-4d0b-8b85-514264f4c5ac'] | author=user/None ch\
annel=None content_type=text parts=1 \
18a6d726-af9b-4c97-8f34-aaf13e4399e0 | parent=dba8e8da-3a15-4405-b906-24fe98345ef1 | children=['cb7c66a7-424a-41c5-9030-7e4b18d40b78'] | author=assistant/No\
ne channel=final content_type=text parts=1 \
2d173dd4-f0b2-4e7a-be20-2fc72064287b | parent=3aa91a08-96e6-44d0-828b-69d7fdfb92db | children=['39f8fa32-16b5-4742-9926-5fb03660ae7e'] | author=system/None \
channel=None content_type=text parts=1 \
39f8fa32-16b5-4742-9926-5fb03660ae7e | parent=2d173dd4-f0b2-4e7a-be20-2fc72064287b | children=['dba8e8da-3a15-4405-b906-24fe98345ef1'] | author=assistant/No\
ne channel=final content_type=text parts=1 \
3aa91a08-96e6-44d0-828b-69d7fdfb92db | parent=paginated-root:69bfeaff-5358-83e8-aea1-26390283e35a | children=['2d173dd4-f0b2-4e7a-be20-2fc72064287b'] | auth\
or=user/None channel=None content_type=text parts=1 \
3ccd018f-eb48-46ce-a374-b672b0340d65 | parent=a82456a3-dafe-4d0b-8b85-514264f4c5ac | children=['6790a097-be7f-4740-91f8-976e850a578e'] | author=user/None ch\
annel=None content_type=text parts=1 \
6790a097-be7f-4740-91f8-976e850a578e | parent=3ccd018f-eb48-46ce-a374-b672b0340d65 | children=[] | author=assistant/None channel=final content_type=text par\
ts=1 \
a82456a3-dafe-4d0b-8b85-514264f4c5ac | parent=10748896-736f-4ea3-b9f6-a353d84d1473 | children=['3ccd018f-eb48-46ce-a374-b672b0340d65'] | author=assistant/No\
ne channel=final content_type=text parts=1 \
bd57e74f-d4b8-4615-b8ed-439059dacbc9 | parent=cb7c66a7-424a-41c5-9030-7e4b18d40b78 | children=['e4e17339-1659-4594-af2d-838a2d3da8c7'] | author=system/None \
channel=None content_type=text parts=1 \
cb7c66a7-424a-41c5-9030-7e4b18d40b78 | parent=18a6d726-af9b-4c97-8f34-aaf13e4399e0 | children=['bd57e74f-d4b8-4615-b8ed-439059dacbc9'] | author=user/None ch\
annel=None content_type=text parts=1 \
dba8e8da-3a15-4405-b906-24fe98345ef1 | parent=39f8fa32-16b5-4742-9926-5fb03660ae7e | children=['18a6d726-af9b-4c97-8f34-aaf13e4399e0'] | author=user/None ch\
annel=None content_type=text parts=1 \
e4e17339-1659-4594-af2d-838a2d3da8c7 | parent=bd57e74f-d4b8-4615-b8ed-439059dacbc9 | children=['10748896-736f-4ea3-b9f6-a353d84d1473'] | author=assistant/No\
ne channel=final content_type=text parts=1 \
paginated-root:69bfeaff-5358-83e8-aea1-26390283e35a | parent= | children=['3aa91a08-96e6-44d0-828b-69d7fdfb92db'] | NO MESSAGE \
&#x20;\
Nodes with messages: 12 \
Nodes without messages: 1 \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This is an important finding. The sample has **12 message-bearing nodes and one structural root with no message**. The root's native ID is `paginated-root:...`, and the first user message points to it.

The graph is a linear chain in this particular conversation, but the contract must support branches and unresolved endpoints across the corpus. The output also confirms that `system` and `user` nodes are part of the graph; filtering messages by role must never mean deleting their nodes or relationships.

One more issue is visible: the root has an empty parent, while other nodes use native IDs. The parser must distinguish an explicitly absent parent from an unresolved nonempty parent reference. We should preserve both states rather than normalize them into the same value.

Next, let's test the graph's internal consistency and identity relationships. This is still read-only. It checks whether mapping keys match embedded node IDs, whether message IDs match their containing nodes, whether parent/child references are reciprocal, and whether any references point outside the mapping.

Run:

```bash
python - <<'PY'
import json
from pathlib import Path

path, = Path("extracted_chats").glob("Engineering RAG Handoff_*.raw.json")
data = json.loads(path.read_text(encoding="utf-8"))
mapping = data["mapping"]

missing_parents = []
missing_children = []
nonreciprocal = []
node_id_mismatches = []
message_id_mismatches = []
roles = {}
content_types = {}
channels = {}

for key, node in mapping.items():
    if node.get("id") != key:
        node_id_mismatches.append((key, node.get("id")))

    parent = node.get("parent")
    if parent:
        if parent not in mapping:
            missing_parents.append((key, parent))
        elif key not in (mapping[parent].get("children") or []):
            nonreciprocal.append(("parent", key, parent))

    for child in node.get("children") or []:
        if child not in mapping:
            missing_children.append((key, child))
        elif mapping[child].get("parent") != key:
            nonreciprocal.append(("child", key, child))

    message = node.get("message")
    if isinstance(message, dict):
        if message.get("id") != key:
            message_id_mismatches.append((key, message.get("id")))

        author = message.get("author") or {}
        role = author.get("role", "<missing>")
        roles[role] = roles.get(role, 0) + 1

        content = message.get("content") or {}
        content_type = content.get("content_type", "<missing>")
        content_types[content_type] = content_types.get(content_type, 0) + 1

        channel = message.get("channel") or "<none>"
        channels[channel] = channels.get(channel, 0) + 1

print(f"Node ID mismatches: {len(node_id_mismatches)}")
print(f"Message ID mismatches: {len(message_id_mismatches)}")
print(f"Missing parent targets: {len(missing_parents)}")
print(f"Missing child targets: {len(missing_children)}")
print(f"Nonreciprocal relationships: {len(nonreciprocal)}")
print(f"Current node exists: {data.get('current_node') in mapping}")

print("\nROLES:", roles)
print("CONTENT TYPES:", content_types)
print("CHANNELS:", channels)

for label, records in (
    ("NODE ID MISMATCHES", node_id_mismatches),
    ("MESSAGE ID MISMATCHES", message_id_mismatches),
    ("MISSING PARENT TARGETS", missing_parents),
    ("MISSING CHILD TARGETS", missing_children),
    ("NONRECIPROCAL RELATIONSHIPS", nonreciprocal),
):
    if records:
        print(f"\n{label}:")
        for record in records[:10]:
            print(" ", record)
PY
```

The results will tell us whether the existing tree validator's assumptions fit this export sample, and whether edge capture can preserve the raw relationships without first imposing stricter tree semantics.

## User

import json \
from pathlib import Path \
&#x20;\
path, = Path("extracted_chats").glob("Engineering RAG Handoff\_\*.raw\.json") \
data = json.loads(path.read_text(encoding="utf-8")) \
mapping = data["mapping"] \
&#x20;\
missing_parents = [] \
missing_children = [] \
nonreciprocal = [] \
node_id_mismatches = [] \
message_id_mismatches = [] \
roles = {} \
content_types = {} \
channels = {} \
&#x20;\
for key, node in mapping.items(): \
&#x20;   if node.get("id") != key: \
&#x20;       node_id_mismatches.append((key, node.get("id"))) \
&#x20;\
&#x20;   parent = node.get("parent") \
&#x20;   if parent: \
&#x20;       if parent not in mapping: \
&#x20;           missing_parents.append((key, parent)) \
&#x20;       elif key not in (mapping[parent].get("children") or []): \
&#x20;           nonreciprocal.append(("parent", key, parent)) \
&#x20;\
&#x20;   for child in node.get("children") or []\: \
&#x20;       if child not in mapping: \
&#x20;           missing_children.append((key, child)) \
&#x20;       elif mapping[child].get("parent") != key: \
&#x20;           nonreciprocal.append(("child", key, child)) \
&#x20;\
&#x20;   message = node.get("message") \
&#x20;   if isinstance(message, dict): \
&#x20;       if message.get("id") != key: \
&#x20;           message_id_mismatches.append((key, message.get("id"))) \
&#x20;\
&#x20;       author = message.get("author") or {} \
&#x20;       role = author.get("role", "\<missing>") \
&#x20;       roles[role] = roles.get(role, 0) + 1 \
&#x20;\
&#x20;       content = message.get("content") or {} \
&#x20;       content_type = content.get("content_type", "\<missing>") \
&#x20;       content_types[content_type] = content_types.get(content_type, 0) + 1 \
&#x20;\
&#x20;       channel = message.get("channel") or "\<none>" \
&#x20;       channels[channel] = channels.get(channel, 0) + 1 \
&#x20;\
print(f"Node ID mismatches: {len(node_id_mismatches)}") \
print(f"Message ID mismatches: {len(message_id_mismatches)}") \
print(f"Missing parent targets: {len(missing_parents)}") \
print(f"Missing child targets: {len(missing_children)}") \
print(f"Nonreciprocal relationships: {len(nonreciprocal)}") \
print(f"Current node exists: {data.get('current_node') in mapping}") \
&#x20;\
print("\nROLES:", roles) \
print("CONTENT TYPES:", content_types) \
print("CHANNELS:", channels) \
&#x20;\
for label, records in ( \
&#x20;   ("NODE ID MISMATCHES", node_id_mismatches), \
&#x20;   ("MESSAGE ID MISMATCHES", message_id_mismatches), \
&#x20;   ("MISSING PARENT TARGETS", missing_parents), \
&#x20;   ("MISSING CHILD TARGETS", missing_children), \
&#x20;   ("NONRECIPROCAL RELATIONSHIPS", nonreciprocal), \
): \
&#x20;   if records: \
&#x20;       print(f"\n{label}:") \
&#x20;       for record in records[:10]\: \
&#x20;           print(" ", record) \
PY \
Node ID mismatches: 0 \
Message ID mismatches: 0 \
Missing parent targets: 0 \
Missing child targets: 0 \
Nonreciprocal relationships: 0 \
Current node exists: True \
&#x20;\
ROLES: {'user': 5, 'assistant': 5, 'system': 2} \
CONTENT TYPES: {'text': 12} \
CHANNELS: {'\<none>': 7, 'final': 5} \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The sample passes every structural consistency check:

- Node IDs and message IDs match their mapping keys.
- Every nonempty parent and child reference resolves.
- Parent/child relationships are reciprocal.
- The current node resolves.
- Roles include 5 user, 5 assistant, and 2 system messages.

This is evidence that the export's `mapping` can serve as the parser's source for node and edge records without inventing relationships. It does **not** establish that every conversation in the archive is this clean; malformed, branched, and incomplete cases still need explicit handling.

The key design distinction is now clear: preserve the native graph as its own record stream, including structural nodes, while deriving message records from message-bearing nodes. That lets us retain graph evidence without forcing chunking to consume graph topology as if it were a linear transcript.

Next, inspect the existing graph validation and identity APIs before deciding how to add edge preservation. We should extend the existing foundation, not create a parallel implementation.

Run this read-only command from the CICS repository root:

```bash
printf '%s\n' '=== GRAPH VALIDATION ==='
sed -n '1,280p' src/cics/graph/validation.py
printf '\n%s\n' '=== PROVENANCE IDENTITY ==='
sed -n '1,300p' src/cics/provenance/identity.py
```

I want to establish exactly which identity helpers and validation boundaries already exist. Then we can define the smallest missing graph implementation needed for reliable corpus ingestion—and keep the first chunking milestone in sight.

## User

\=== GRAPH VALIDATION === \
&#x20;\
"""Referential-integrity validation for canonical conversation graphs.""" \
&#x20;\
from \_\_future\_\_ import annotations \
&#x20;\
from collections.abc import Iterable, Mapping \
from typing import Any \
&#x20;\
from cics.provenance.identity import edge_id as make_edge_id \
from cics.provenance.identity import node_id as make_node_id \
from cics.provenance.identity import validate_hash_id \
&#x20;\
&#x20;\
class GraphValidationError(ValueError): \
&#x20;   """Raised when a conversation graph violates integrity constraints.""" \
&#x20;\
&#x20;   def \_\_init\_\_(self, errors: list[str]) -> None: \
&#x20;       self.errors = tuple(errors) \
&#x20;       details = "\n".join(f"- {error}" for error in errors) \
&#x20;       super().\_\_init\_\_(f"Conversation graph validation failed:\n{details}") \
&#x20;\
&#x20;\
def validate_conversation_graph( \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
) -> None: \
&#x20;   """Validate graph envelope, document-scoped identities, and references. \
&#x20;\
&#x20;   This validates the general graph model. It deliberately does not impose \
&#x20;   tree topology: multiple roots, cycles, and non-tree relationships are \
&#x20;   valid in a general conversation graph. \
&#x20;\
&#x20;   Record shape and field types are expected to have been validated against \
&#x20;   their JSON Schemas before this function is called. \
&#x20;\
&#x20;   Raises: \
&#x20;       GraphValidationError: If one or more graph integrity constraints fail. \
&#x20;   """ \
&#x20;   errors: list[str] = [] \
&#x20;\
&#x20;   document_id = graph_record.get("document_id") \
&#x20;   try: \
&#x20;       validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   except (TypeError, ValueError): \
&#x20;       errors.append(f"Graph has an invalid document_id: {document_id!r}") \
&#x20;\
&#x20;   nodes = list(node_records) \
&#x20;   messages = list(message_records) \
&#x20;\
&#x20;   if errors: \
&#x20;       raise GraphValidationError(errors) \
&#x20;\
&#x20;   node_by_id: dict[str, Mapping[str, Any]] = {} \
&#x20;   native_node_ids: set[str] = set() \
&#x20;\
&#x20;   for index, node in enumerate(nodes): \
&#x20;       node_identifier = node.get("node_id") \
&#x20;       native_identifier = node.get("native_node_id") \
&#x20;       node_document_id = node.get("document_id") \
&#x20;\
&#x20;       if node_document_id != document_id: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} belongs to document " \
&#x20;               f"{node_document_id!r}, expected {document_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       try: \
&#x20;           expected_node_id = make_node_id(document_id, native_identifier) \
&#x20;           if node_identifier != expected_node_id: \
&#x20;               errors.append( \
&#x20;                   f"Node {node_identifier!r} does not match the canonical " \
&#x20;                   f"identity for native node {native_identifier!r}" \
&#x20;               ) \
&#x20;       except (TypeError, ValueError): \
&#x20;           errors.append( \
&#x20;               f"Node at index {index} has an invalid native_node_id: " \
&#x20;               f"{native_identifier!r}" \
&#x20;           ) \
&#x20;\
&#x20;       if node_identifier in node_by_id: \
&#x20;           errors.append(f"Duplicate node_id: {node_identifier!r}") \
&#x20;       else: \
&#x20;           node_by_id[node_identifier] = node \
&#x20;\
&#x20;       if native_identifier in native_node_ids: \
&#x20;           errors.append( \
&#x20;               f"Duplicate native_node_id: {native_identifier!r}" \
&#x20;           ) \
&#x20;       else: \
&#x20;           native_node_ids.add(native_identifier) \
&#x20;\
&#x20;   message_by_id: dict[str, Mapping[str, Any]] = {} \
&#x20;\
&#x20;   for message in messages: \
&#x20;       message_identifier = message.get("message_id") \
&#x20;       message_document_id = message.get("document_id") \
&#x20;\
&#x20;       if message_document_id != document_id: \
&#x20;           errors.append( \
&#x20;               f"Message {message_identifier!r} belongs to document " \
&#x20;               f"{message_document_id!r}, expected {document_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       if message_identifier in message_by_id: \
&#x20;           errors.append( \
&#x20;               f"Duplicate message_id: {message_identifier!r}" \
&#x20;           ) \
&#x20;       else: \
&#x20;           message_by_id[message_identifier] = message \
&#x20;\
&#x20;   referenced_message_ids: set[str] = set() \
&#x20;\
&#x20;   for node_identifier, node in node_by_id.items(): \
&#x20;       message_identifier = node.get("message_id") \
&#x20;\
&#x20;       if message_identifier is None: \
&#x20;           continue \
&#x20;\
&#x20;       if message_identifier not in message_by_id: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} references missing message " \
&#x20;               f"{message_identifier!r}" \
&#x20;           ) \
&#x20;       elif message_identifier in referenced_message_ids: \
&#x20;           errors.append( \
&#x20;               f"Message {message_identifier!r} is referenced by " \
&#x20;               "multiple graph nodes" \
&#x20;           ) \
&#x20;       else: \
&#x20;           referenced_message_ids.add(message_identifier) \
&#x20;\
&#x20;   current_node_id = graph_record.get("current_node_id") \
&#x20;   if current_node_id is not None and current_node_id not in node_by_id: \
&#x20;       errors.append( \
&#x20;           f"Graph current_node_id references missing node " \
&#x20;           f"{current_node_id!r}" \
&#x20;       ) \
&#x20;\
&#x20;   if not nodes and current_node_id is not None: \
&#x20;       errors.append("An empty graph cannot have a current_node_id") \
&#x20;\
&#x20;   if errors: \
&#x20;       raise GraphValidationError(errors) \
&#x20;\
&#x20;\
def validate_graph_edges( \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
&#x20;   edge_records: Iterable[Mapping[str, Any]], \
) -> None: \
&#x20;   """Validate explicit graph-edge identities and endpoint references. \
&#x20;\
&#x20;   Resolved endpoints must reference nodes in the same document. \
&#x20;   Unresolved endpoints are valid and preserve their observed native IDs. \
&#x20;   Ambiguous endpoints are valid and preserve their candidate node IDs. \
&#x20;\
&#x20;   This function does not impose tree topology or require endpoints to \
&#x20;   resolve successfully. \
&#x20;\
&#x20;   Record shape and field types are expected to have been validated against \
&#x20;   their JSON Schemas before this function is called. \
&#x20;   """ \
&#x20;   nodes = list(node_records) \
&#x20;   edges = list(edge_records) \
&#x20;\
&#x20;   validate_conversation_graph(graph_record, nodes, message_records) \
&#x20;\
&#x20;   document_id = graph_record["document_id"] \
&#x20;   node_by_id = { \
&#x20;       node["node_id"]\: node \
&#x20;       for node in nodes \
&#x20;   } \
&#x20;\
&#x20;   errors: list[str] = [] \
&#x20;   seen_edge_ids: set[str] = set() \
&#x20;\
&#x20;   for index, edge in enumerate(edges): \
&#x20;       edge_identifier = edge.get("edge_id") \
&#x20;       edge_document_id = edge.get("document_id") \
&#x20;       relationship_type = edge.get("relationship_type") \
&#x20;       source_endpoint = edge.get("source_endpoint", {}) \
&#x20;       target_endpoint = edge.get("target_endpoint", {}) \
&#x20;       source_native_id = source_endpoint.get("native_node_id") \
&#x20;       target_native_id = target_endpoint.get("native_node_id") \
&#x20;       source_locator = edge.get("source_locator") \
&#x20;       edge_ordinal = edge.get("edge_ordinal") \
&#x20;       native_edge_id = edge.get("native_edge_id") \
&#x20;\
&#x20;       if edge_document_id != document_id: \
&#x20;           errors.append( \
&#x20;               f"Edge {edge_identifier!r} belongs to document " \
&#x20;               f"{edge_document_id!r}, expected {document_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       try: \
&#x20;           expected_edge_id = make_edge_id( \
&#x20;               document_id, \
&#x20;               relationship_type=relationship_type, \
&#x20;               source_native_node_id=source_native_id, \
&#x20;               target_native_node_id=target_native_id, \
&#x20;               source_locator=source_locator, \
&#x20;               edge_ordinal=edge_ordinal, \
&#x20;               native_edge_id=native_edge_id, \
&#x20;           ) \
&#x20;           if edge_identifier != expected_edge_id: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} does not match its " \
&#x20;                   "canonical identity" \
&#x20;               ) \
&#x20;       except (TypeError, ValueError): \
&#x20;           errors.append( \
&#x20;               f"Edge at index {index} has invalid identity fields" \
&#x20;           ) \
&#x20;\
&#x20;       if edge_identifier in seen_edge_ids: \
&#x20;           errors.append(f"Duplicate edge_id: {edge_identifier!r}") \
&#x20;       else: \
&#x20;           seen_edge_ids.add(edge_identifier) \
&#x20;\
&#x20;       for endpoint_name, endpoint in ( \
&#x20;           ("source_endpoint", source_endpoint), \
&#x20;           ("target_endpoint", target_endpoint), \
&#x20;       ): \
&#x20;           native_id = endpoint.get("native_node_id") \
&#x20;           resolved_id = endpoint.get("node_id") \
&#x20;           status = endpoint.get("resolution_status") \
&#x20;           candidates = endpoint.get("candidate_node_ids", []) \
&#x20;\
&#x20;           if not isinstance(native_id, str) or not native_id: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} has an invalid " \
&#x20;                   f"{endpoint_name} native_node_id" \
&#x20;               ) \
&#x20;\
&#x20;           if status == "resolved": \
&#x20;               if resolved_id is None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} has a resolved " \
&#x20;                       f"{endpoint_name} without a node_id" \
&#x20;                   ) \
&#x20;               elif resolved_id not in node_by_id: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                       f"references missing node {resolved_id!r}" \
&#x20;                   ) \
&#x20;               else: \
&#x20;                   resolved_native_id = node_by_id[resolved_id].get( \
&#x20;                       "native_node_id" \
&#x20;                   ) \
&#x20;                   if resolved_native_id != native_id: \
&#x20;                       errors.append( \
&#x20;                           f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                           "native_node_id does not match its resolved node" \
&#x20;                       ) \
&#x20;\
&#x20;               if candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} resolved " \
&#x20;                       f"{endpoint_name} must not have candidates" \
&#x20;                   ) \
&#x20;\
&#x20;           elif status == "unresolved": \
&#x20;               if resolved_id is not None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} unresolved " \
&#x20;                       f"{endpoint_name} must have a null node_id" \
&#x20;                   ) \
&#x20;               if candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} unresolved " \
&#x20;                       f"{endpoint_name} must not have candidates" \
&#x20;                   ) \
&#x20;\
&#x20;           elif status == "ambiguous": \
&#x20;               if resolved_id is not None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} ambiguous " \
&#x20;                       f"{endpoint_name} must have a null node_id" \
&#x20;\
\=== PROVENANCE IDENTITY === \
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

This changes the implementation assessment: **`validate_graph_edges()` already exists**, and it explicitly supports resolved, unresolved, and ambiguous endpoints without imposing tree topology. The earlier inventory that described the edge-integrity validator as unimplemented is stale.

The existing architecture is further along than that inventory suggested:

- `node_id()` and `edge_id()` already provide document-scoped canonical identities.
- `validate_conversation_graph()` validates node/message identity and references.
- `validate_graph_edges()` composes graph validation with edge identity and endpoint checks.
- The export sample's native parent/child links can be translated into explicit edge records while retaining the original node IDs as native identifiers.

The remaining question is not whether to invent graph validation. It is whether the current validator is fully tested and whether a parser exists to produce records that satisfy its contracts. We should verify those two points before adding code.

Run this read-only inspection:

```bash
printf '%s\n' '=== REMAINING EDGE VALIDATOR ==='
sed -n '220,420p' src/cics/graph/validation.py
printf '\n%s\n' '=== GRAPH VALIDATION TESTS ==='
sed -n '1,360p' tests/unit/test_graph_validation.py
```

This will establish whether the validator's ambiguous-endpoint handling and failure cases are covered by tests. Then we can identify the actual missing implementation boundary: likely native export parsing and canonical record/manifest production, rather than graph identity or validation.

## User

\=== REMAINING EDGE VALIDATOR === \
&#x20;           seen_edge_ids.add(edge_identifier) \
&#x20;\
&#x20;       for endpoint_name, endpoint in ( \
&#x20;           ("source_endpoint", source_endpoint), \
&#x20;           ("target_endpoint", target_endpoint), \
&#x20;       ): \
&#x20;           native_id = endpoint.get("native_node_id") \
&#x20;           resolved_id = endpoint.get("node_id") \
&#x20;           status = endpoint.get("resolution_status") \
&#x20;           candidates = endpoint.get("candidate_node_ids", []) \
&#x20;\
&#x20;           if not isinstance(native_id, str) or not native_id: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} has an invalid " \
&#x20;                   f"{endpoint_name} native_node_id" \
&#x20;               ) \
&#x20;\
&#x20;           if status == "resolved": \
&#x20;               if resolved_id is None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} has a resolved " \
&#x20;                       f"{endpoint_name} without a node_id" \
&#x20;                   ) \
&#x20;               elif resolved_id not in node_by_id: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                       f"references missing node {resolved_id!r}" \
&#x20;                   ) \
&#x20;               else: \
&#x20;                   resolved_native_id = node_by_id[resolved_id].get( \
&#x20;                       "native_node_id" \
&#x20;                   ) \
&#x20;                   if resolved_native_id != native_id: \
&#x20;                       errors.append( \
&#x20;                           f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                           "native_node_id does not match its resolved node" \
&#x20;                       ) \
&#x20;\
&#x20;               if candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} resolved " \
&#x20;                       f"{endpoint_name} must not have candidates" \
&#x20;                   ) \
&#x20;\
&#x20;           elif status == "unresolved": \
&#x20;               if resolved_id is not None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} unresolved " \
&#x20;                       f"{endpoint_name} must have a null node_id" \
&#x20;                   ) \
&#x20;               if candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} unresolved " \
&#x20;                       f"{endpoint_name} must not have candidates" \
&#x20;                   ) \
&#x20;\
&#x20;           elif status == "ambiguous": \
&#x20;               if resolved_id is not None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} ambiguous " \
&#x20;                       f"{endpoint_name} must have a null node_id" \
&#x20;                   ) \
&#x20;               if not candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} ambiguous " \
&#x20;                       f"{endpoint_name} must preserve candidate node IDs" \
&#x20;                   ) \
&#x20;\
&#x20;               for candidate_id in candidates: \
&#x20;                   if candidate_id not in node_by_id: \
&#x20;                       errors.append( \
&#x20;                           f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                           f"references missing candidate node " \
&#x20;                           f"{candidate_id!r}" \
&#x20;                       ) \
&#x20;\
&#x20;           else: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} has an invalid " \
&#x20;                   f"{endpoint_name} resolution_status: {status!r}" \
&#x20;               ) \
&#x20;\
&#x20;   if errors: \
&#x20;       raise GraphValidationError(errors) \
&#x20;\
&#x20;\
def validate_mapping_tree_projection( \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
) -> None: \
&#x20;   """Validate the strict tree projection of a conversation graph. \
&#x20;\
&#x20;   Call this explicitly when validating a source format whose parent/child \
&#x20;   relationships represent a mapping tree. \
&#x20;\
&#x20;   In addition to general graph integrity, this requires reciprocal \
&#x20;   parent/child references, exactly one root, complete reachability, and \
&#x20;   acyclic topology. \
&#x20;   """ \
&#x20;   nodes = list(node_records) \
&#x20;\
&#x20;   validate_conversation_graph(graph_record, nodes, message_records) \
&#x20;\
&#x20;   if not nodes: \
&#x20;       return \
&#x20;\
&#x20;   errors: list[str] = [] \
&#x20;   node_by_id = { \
&#x20;       node["node_id"]\: node \
&#x20;       for node in nodes \
&#x20;   } \
&#x20;\
&#x20;   roots: list[str] = [] \
&#x20;\
&#x20;   for node_identifier, node in node_by_id.items(): \
&#x20;       parent_id = node.get("parent_node_id") \
&#x20;       child_ids = node.get("child_node_ids", []) \
&#x20;\
&#x20;       if parent_id is None: \
&#x20;           roots.append(node_identifier) \
&#x20;       elif parent_id == node_identifier: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} cannot be its own parent" \
&#x20;           ) \
&#x20;       elif parent_id not in node_by_id: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} references missing parent " \
&#x20;               f"{parent_id!r}" \
&#x20;           ) \
&#x20;       else: \
&#x20;           parent_children = node_by_id[parent_id].get( \
&#x20;               "child_node_ids", [] \
&#x20;           ) \
&#x20;           if node_identifier not in parent_children: \
&#x20;               errors.append( \
&#x20;                   f"Parent {parent_id!r} does not list node " \
&#x20;                   f"{node_identifier!r} as a child" \
&#x20;               ) \
&#x20;\
&#x20;       for child_id in child_ids: \
&#x20;           if child_id == node_identifier: \
&#x20;               errors.append( \
&#x20;                   f"Node {node_identifier!r} cannot be its own child" \
&#x20;               ) \
&#x20;           elif child_id not in node_by_id: \
&#x20;               errors.append( \
&#x20;                   f"Node {node_identifier!r} references missing child " \
&#x20;                   f"{child_id!r}" \
&#x20;               ) \
&#x20;           elif node_by_id[child_id].get("parent_node_id") != node_identifier: \
&#x20;               errors.append( \
&#x20;                   f"Child {child_id!r} does not identify " \
&#x20;                   f"{node_identifier!r} as its parent" \
&#x20;               ) \
&#x20;\
&#x20;   if len(roots) != 1: \
&#x20;       errors.append( \
&#x20;           "A non-empty mapping-tree projection must have exactly one " \
&#x20;           f"root; found {len(roots)}" \
&#x20;       ) \
&#x20;\
&#x20;   if len(roots) == 1: \
&#x20;       visited: set[str] = set() \
&#x20;       active: set[str] = set() \
&#x20;       stack: list[tuple[str, bool]] = [(roots[0], False)] \
&#x20;\
&#x20;       while stack: \
&#x20;           node_identifier, exiting = stack.pop() \
&#x20;\
&#x20;           if exiting: \
&#x20;               active.discard(node_identifier) \
&#x20;               visited.add(node_identifier) \
&#x20;               continue \
&#x20;\
&#x20;           if node_identifier in active: \
&#x20;               errors.append( \
&#x20;                   f"Cycle detected at node {node_identifier!r}" \
&#x20;               ) \
&#x20;               continue \
&#x20;\
&#x20;           if node_identifier in visited: \
&#x20;               continue \
&#x20;\
&#x20;           active.add(node_identifier) \
&#x20;           stack.append((node_identifier, True)) \
&#x20;\
&#x20;           child_ids = node_by_id[node_identifier].get( \
&#x20;               "child_node_ids", [] \
&#x20;           ) \
&#x20;\
&#x20;           for child_id in reversed(child_ids): \
&#x20;               if child_id in node_by_id: \
&#x20;                   stack.append((child_id, False)) \
&#x20;\
&#x20;       unreachable = set(node_by_id) - visited \
&#x20;       if unreachable: \
&#x20;           errors.append( \
&#x20;               "Nodes are not reachable from the mapping-tree root: " \
&#x20;               + ", ".join(sorted(unreachable)) \
&#x20;           ) \
&#x20;\
\=== GRAPH VALIDATION TESTS === \
&#x20;\
import pytest \
&#x20;\
from cics.graph.validation import ( \
&#x20;   GraphValidationError, \
&#x20;   validate_conversation_graph, \
&#x20;   validate_graph_edges, \
&#x20;   validate_mapping_tree_projection, \
) \
from cics.provenance.identity import edge_id, node_id \
&#x20;\
&#x20;\
DOCUMENT_ID = "doc\_" + "b" \* 64 \
&#x20;\
&#x20;\
def make_node( \
&#x20;   native_id: str, \
&#x20;   \*, \
&#x20;   parent: str | None = None, \
&#x20;   children: list[str] | None = None, \
&#x20;   message: str | None = None, \
) -> dict: \
&#x20;   return { \
&#x20;       "node_id": node_id(DOCUMENT_ID, native_id), \
&#x20;       "document_id": DOCUMENT_ID, \
&#x20;       "native_node_id": native_id, \
&#x20;       "parent_node_id": ( \
&#x20;           node_id(DOCUMENT_ID, parent) if parent is not None else None \
&#x20;       ), \
&#x20;       "child_node_ids": [ \
&#x20;           node_id(DOCUMENT_ID, child) \
&#x20;           for child in (children or []) \
&#x20;       ], \
&#x20;       "message_id": message, \
&#x20;   } \
&#x20;\
&#x20;\
def make_graph(current: str | None = None) -> dict: \
&#x20;   return { \
&#x20;       "document_id": DOCUMENT_ID, \
&#x20;       "current_node_id": ( \
&#x20;           node_id(DOCUMENT_ID, current) if current is not None else None \
&#x20;       ), \
&#x20;   } \
&#x20;\
&#x20;\
def make_message(identifier: str = "msg\_" + "f" \* 64) -> dict: \
&#x20;   return { \
&#x20;       "message_id": identifier, \
&#x20;       "document_id": DOCUMENT_ID, \
&#x20;   } \
&#x20;\
&#x20;\
def make_endpoint( \
&#x20;   native_id: str, \
&#x20;   \*, \
&#x20;   status: str = "resolved", \
&#x20;   resolved_id: str | None = None, \
&#x20;   candidates: list[str] | None = None, \
) -> dict: \
&#x20;   return { \
&#x20;       "native_node_id": native_id, \
&#x20;       "node_id": ( \
&#x20;           resolved_id \
&#x20;           if resolved_id is not None \
&#x20;           else node_id(DOCUMENT_ID, native_id) \
&#x20;           if status == "resolved" \
&#x20;           else None \
&#x20;       ), \
&#x20;       "resolution_status": status, \
&#x20;       "candidate_node_ids": candidates or [], \
&#x20;   } \
&#x20;\
&#x20;\
def make_edge( \
&#x20;   source_native_id: str, \
&#x20;   target_native_id: str, \
&#x20;   \*, \
&#x20;   source_endpoint: dict | None = None, \
&#x20;   target_endpoint: dict | None = None, \
&#x20;   ordinal: int = 0, \
&#x20;   relationship_type: str = "reply", \
&#x20;   native_edge_id: str | None = None, \
) -> dict: \
&#x20;   source_locator = { \
&#x20;       "path": f"conversation.edges[{ordinal}]", \
&#x20;   } \
&#x20;\
&#x20;   identifier = edge_id( \
&#x20;       DOCUMENT_ID, \
&#x20;       relationship_type=relationship_type, \
&#x20;       source_native_node_id=source_native_id, \
&#x20;       target_native_node_id=target_native_id, \
&#x20;       source_locator=source_locator, \
&#x20;       edge_ordinal=ordinal, \
&#x20;       native_edge_id=native_edge_id, \
&#x20;   ) \
&#x20;\
&#x20;   return { \
&#x20;       "edge_id": identifier, \
&#x20;       "document_id": DOCUMENT_ID, \
&#x20;       "relationship_type": relationship_type, \
&#x20;       "source_endpoint": source_endpoint or make_endpoint(source_native_id), \
&#x20;       "target_endpoint": target_endpoint or make_endpoint(target_native_id), \
&#x20;       "edge_ordinal": ordinal, \
&#x20;       "source_locator": source_locator, \
&#x20;       "parser_id": "test-parser", \
&#x20;       "parser_version": "1.0", \
&#x20;       \*\*( \
&#x20;           {"native_edge_id": native_edge_id} \
&#x20;           if native_edge_id is not None \
&#x20;           else {} \
&#x20;       ), \
&#x20;   } \
&#x20;\
&#x20;\
def validate( \
&#x20;   nodes: list[dict], \
&#x20;   messages: list[dict] | None = None, \
&#x20;   current: str | None = None, \
) -> None: \
&#x20;   validate_conversation_graph( \
&#x20;       make_graph(current), \
&#x20;       nodes, \
&#x20;       messages or [], \
&#x20;   ) \
&#x20;\
&#x20;\
def validate_tree( \
&#x20;   nodes: list[dict], \
&#x20;   messages: list[dict] | None = None, \
&#x20;   current: str | None = None, \
) -> None: \
&#x20;   validate_mapping_tree_projection( \
&#x20;       make_graph(current), \
&#x20;       nodes, \
&#x20;       messages or [], \
&#x20;   ) \
&#x20;\
&#x20;\
\# General graph integrity \
&#x20;\
&#x20;\
def test_accepts_single_root_without_message() -> None: \
&#x20;   validate([make_node("root")]) \
&#x20;\
&#x20;\
def test_accepts_branching_graph_with_ordered_children() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root", children=["left", "right"]), \
&#x20;       make_node("left", parent="root"), \
&#x20;       make_node("right", parent="root"), \
&#x20;   ] \
&#x20;\
&#x20;   validate(nodes, current="right") \
&#x20;\
&#x20;\
def test_accepts_node_with_message_and_message_less_nodes() -> None: \
&#x20;   message_id = "msg\_" + "f" \* 64 \
&#x20;   nodes = [ \
&#x20;       make_node("root", children=["child"]), \
&#x20;       make_node("child", parent="root", message=message_id), \
&#x20;   ] \
&#x20;\
&#x20;   validate(nodes, [make_message(message_id)]) \
&#x20;\
&#x20;\
def test_accepts_multiple_roots_in_general_graph() -> None: \
&#x20;   validate([ \
&#x20;       make_node("root-a"), \
&#x20;       make_node("root-b"), \
&#x20;   ]) \
&#x20;\
&#x20;\
def test_accepts_cycles_in_general_graph() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("node-a", parent="node-b", children=["node-b"]), \
&#x20;       make_node("node-b", parent="node-a", children=["node-a"]), \
&#x20;   ] \
&#x20;\
&#x20;   validate(nodes) \
&#x20;\
&#x20;\
def test_general_graph_does_not_require_parent_child_projection() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node("child", parent="missing"), \
&#x20;   ] \
&#x20;\
&#x20;   validate(nodes) \
&#x20;\
&#x20;\
def test_rejects_node_from_another_document() -> None: \
&#x20;   node = make_node("root") \
&#x20;   node["document_id"] = "doc\_" + "c" \* 64 \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="belongs to document"): \
&#x20;       validate([node]) \
&#x20;\
&#x20;\
def test_rejects_noncanonical_node_identity() -> None: \
&#x20;   node = make_node("root") \
&#x20;   node["node_id"] = "node\_" + "a" \* 64 \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="canonical identity"): \
&#x20;       validate([node]) \
&#x20;\
&#x20;\
def test_rejects_missing_message_reference() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root", message="msg\_" + "f" \* 64), \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="missing message"): \
&#x20;       validate(nodes) \
&#x20;\
&#x20;\
def test_rejects_message_from_another_document() -> None: \
&#x20;   message = make_message() \
&#x20;   message["document_id"] = "doc\_" + "c" \* 64 \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="belongs to document"): \
&#x20;       validate([make_node("root")], [message]) \
&#x20;\
&#x20;\
def test_rejects_missing_current_node() -> None: \
&#x20;   with pytest.raises(GraphValidationError, match="current_node_id"): \
&#x20;       validate([make_node("root")], current="missing") \
&#x20;\
&#x20;\
def test_rejects_message_referenced_by_multiple_nodes() -> None: \
&#x20;   message_id = "msg\_" + "f" \* 64 \
&#x20;   nodes = [ \
&#x20;       make_node("root", message=message_id), \
&#x20;       make_node("child", message=message_id), \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises( \
&#x20;       GraphValidationError, \
&#x20;       match="referenced by multiple graph nodes", \
&#x20;   ): \
&#x20;       validate(nodes, [make_message(message_id)]) \
&#x20;\
&#x20;\
def test_accepts_empty_graph_without_current_node() -> None: \
&#x20;   validate([]) \
&#x20;\
&#x20;\
def test_rejects_empty_graph_with_current_node() -> None: \
&#x20;   with pytest.raises(GraphValidationError, match="empty graph"): \
&#x20;       validate([], current="missing") \
&#x20;\
&#x20;\
\# Mapping-tree projection integrity \
&#x20;\
&#x20;\
def test_accepts_valid_mapping_tree() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root", children=["left", "right"]), \
&#x20;       make_node("left", parent="root"), \
&#x20;       make_node("right", parent="root"), \
&#x20;   ] \
&#x20;\
&#x20;   validate_tree(nodes, current="right") \
&#x20;\
&#x20;\
def test_rejects_missing_parent() -> None: \
&#x20;   node = make_node("child", parent="missing") \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="missing parent"): \
&#x20;       validate_tree([node]) \
&#x20;\
&#x20;\
def test_rejects_missing_child() -> None: \
&#x20;   node = make_node("root", children=["missing"]) \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="missing child"): \
&#x20;       validate_tree([node]) \
&#x20;\
&#x20;\
def test_rejects_nonreciprocal_parent_child_relationship() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node("child", parent="root"), \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="does not list node"): \
&#x20;       validate_tree(nodes) \
&#x20;\
&#x20;\
def test_rejects_multiple_roots() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root-a"), \
&#x20;       make_node("root-b"), \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="exactly one root"): \
&#x20;       validate_tree(nodes) \
&#x20;\
&#x20;\
def test_rejects_self_parent_and_self_child() -> None: \
&#x20;   node = make_node("root") \
&#x20;   node["parent_node_id"] = node["node_id"] \
&#x20;   node["child_node_ids"] = [node["node_id"]] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError): \
&#x20;       validate_tree([node]) \
&#x20;\
&#x20;\
def test_rejects_disconnected_nodes() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node( \
&#x20;           "isolated-a", \
&#x20;           parent="isolated-b", \
&#x20;           children=["isolated-b"], \
&#x20;       ), \
&#x20;       make_node( \
&#x20;           "isolated-b", \
&#x20;           parent="isolated-a", \
&#x20;           children=["isolated-a"], \
&#x20;       ), \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="not reachable"): \
&#x20;       validate_tree(nodes) \
&#x20;\
&#x20;\
def test_accepts_deep_mapping_tree_without_recursion_failure() -> None: \
&#x20;   depth = 1200 \
&#x20;   nodes = [ \
&#x20;       make_node( \
&#x20;           f"deep-{index}", \
&#x20;           parent=f"deep-{index - 1}" if index > 0 else None, \
&#x20;           children=[f"deep-{index + 1}"] if index < depth - 1 else [], \
&#x20;       ) \
&#x20;       for index in range(depth) \
&#x20;   ] \
&#x20;\
&#x20;   validate_tree(nodes) \
&#x20;\
&#x20;\
\# Explicit graph-edge integrity \
&#x20;\
&#x20;\
def test_accepts_resolved_graph_edge() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node("child"), \
&#x20;   ] \
&#x20;   edges = [make_edge("root", "child")] \
&#x20;\
&#x20;   validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_accepts_unresolved_graph_edge_endpoint() -> None: \
&#x20;   nodes = [make_node("root")] \
&#x20;   edges = [ \
&#x20;       make_edge( \
&#x20;           "root", \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The code and tests now show that graph preservation is not an unbuilt subsystem. The implementation already separates three concerns correctly:

1. **General graph integrity** — permits multiple roots, cycles, and non-tree relationships.
2. **Strict mapping-tree projection** — enforces one root, reciprocity, reachability, and acyclicity when the source format warrants it.
3. **Explicit edge integrity** — validates canonical edge IDs and resolved, unresolved, or ambiguous endpoints.

The test file already covers the general graph and strict tree cases, and begins a dedicated edge-validation section. I don't want to label edge validation fully covered until we see the rest of that section.

Run this to retrieve the remaining edge tests:

```bash
sed -n '300,560p' tests/unit/test_graph_validation.py
```

After that, the next step is to inspect the actual parser/donor implementations elsewhere in the repository. We should avoid writing a second graph validator or parser if a salvageable implementation already exists.

## User

def test_rejects_self_parent_and_self_child() -> None: \
&#x20;   node = make_node("root") \
&#x20;   node["parent_node_id"] = node["node_id"] \
&#x20;   node["child_node_ids"] = [node["node_id"]] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError): \
&#x20;       validate_tree([node]) \
&#x20;\
&#x20;\
def test_rejects_disconnected_nodes() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node( \
&#x20;           "isolated-a", \
&#x20;           parent="isolated-b", \
&#x20;           children=["isolated-b"], \
&#x20;       ), \
&#x20;       make_node( \
&#x20;           "isolated-b", \
&#x20;           parent="isolated-a", \
&#x20;           children=["isolated-a"], \
&#x20;       ), \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="not reachable"): \
&#x20;       validate_tree(nodes) \
&#x20;\
&#x20;\
def test_accepts_deep_mapping_tree_without_recursion_failure() -> None: \
&#x20;   depth = 1200 \
&#x20;   nodes = [ \
&#x20;       make_node( \
&#x20;           f"deep-{index}", \
&#x20;           parent=f"deep-{index - 1}" if index > 0 else None, \
&#x20;           children=[f"deep-{index + 1}"] if index < depth - 1 else [], \
&#x20;       ) \
&#x20;       for index in range(depth) \
&#x20;   ] \
&#x20;\
&#x20;   validate_tree(nodes) \
&#x20;\
&#x20;\
\# Explicit graph-edge integrity \
&#x20;\
&#x20;\
def test_accepts_resolved_graph_edge() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node("child"), \
&#x20;   ] \
&#x20;   edges = [make_edge("root", "child")] \
&#x20;\
&#x20;   validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_accepts_unresolved_graph_edge_endpoint() -> None: \
&#x20;   nodes = [make_node("root")] \
&#x20;   edges = [ \
&#x20;       make_edge( \
&#x20;           "root", \
&#x20;           "missing", \
&#x20;           target_endpoint=make_endpoint( \
&#x20;               "missing", \
&#x20;               status="unresolved", \
&#x20;           ), \
&#x20;       ) \
&#x20;   ] \
&#x20;\
&#x20;   validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_accepts_ambiguous_graph_edge_endpoint() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node("candidate-a"), \
&#x20;       make_node("candidate-b"), \
&#x20;   ] \
&#x20;   edges = [ \
&#x20;       make_edge( \
&#x20;           "root", \
&#x20;           "ambiguous-native-id", \
&#x20;           target_endpoint=make_endpoint( \
&#x20;               "ambiguous-native-id", \
&#x20;               status="ambiguous", \
&#x20;               candidates=[ \
&#x20;                   node_id(DOCUMENT_ID, "candidate-a"), \
&#x20;                   node_id(DOCUMENT_ID, "candidate-b"), \
&#x20;               ], \
&#x20;           ), \
&#x20;       ) \
&#x20;   ] \
&#x20;\
&#x20;   validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_rejects_resolved_endpoint_referencing_missing_node() -> None: \
&#x20;   nodes = [make_node("root")] \
&#x20;   edges = [ \
&#x20;       make_edge( \
&#x20;           "root", \
&#x20;           "missing", \
&#x20;           target_endpoint=make_endpoint( \
&#x20;               "missing", \
&#x20;               resolved_id=node_id(DOCUMENT_ID, "missing"), \
&#x20;           ), \
&#x20;       ) \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="references missing node"): \
&#x20;       validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_rejects_ambiguous_endpoint_without_candidates() -> None: \
&#x20;   nodes = [make_node("root")] \
&#x20;   edges = [ \
&#x20;       make_edge( \
&#x20;           "root", \
&#x20;           "ambiguous", \
&#x20;           target_endpoint=make_endpoint( \
&#x20;               "ambiguous", \
&#x20;               status="ambiguous", \
&#x20;           ), \
&#x20;       ) \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="must preserve candidate"): \
&#x20;       validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_rejects_ambiguous_endpoint_with_missing_candidate() -> None: \
&#x20;   nodes = [make_node("root")] \
&#x20;   edges = [ \
&#x20;       make_edge( \
&#x20;           "root", \
&#x20;           "ambiguous", \
&#x20;           target_endpoint=make_endpoint( \
&#x20;               "ambiguous", \
&#x20;               status="ambiguous", \
&#x20;               candidates=[node_id(DOCUMENT_ID, "missing")], \
&#x20;           ), \
&#x20;       ) \
&#x20;   ] \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="missing candidate node"): \
&#x20;       validate_graph_edges(make_graph(), nodes, [], edges) \
&#x20;\
&#x20;\
def test_rejects_duplicate_edge_identity() -> None: \
&#x20;   nodes = [ \
&#x20;       make_node("root"), \
&#x20;       make_node("child"), \
&#x20;   ] \
&#x20;   edge = make_edge("root", "child") \
&#x20;\
&#x20;   with pytest.raises(GraphValidationError, match="Duplicate edge_id"): \
&#x20;       validate_graph_edges(make_graph(), nodes, [], [edge, edge]) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This confirms the graph-validation layer is substantially implemented—not merely schema-defined.

The edge tests cover:
- Resolved, unresolved, and ambiguous endpoints.
- Rejection of missing resolved nodes and missing ambiguity candidates.
- Rejection of ambiguous endpoints without preserved candidates.
- Duplicate edge identities.
- General graph validation separately from strict mapping-tree validation, including deep-tree handling.

**Updated assessment:** the contract's statement that `validate_graph_edges()` is unimplemented is stale and should be corrected. The remaining gap is not the validator itself; it is whether source parsing actually emits complete graph records and whether those records pass the existing schemas and validators across representative exports.

Next, locate existing donor implementations before designing or writing anything new. From the CICS repository root, run:

```bash
find . -maxdepth 2 -type d \
  -not -path './.git*' \
  -not -path './.venv*' \
  -not -path '*/__pycache__*' \
  -not -path './.pytest_cache*' \
  -print | sort
```

This will show where parser, manifest, chunking, and other salvageable implementations may already exist. We should reuse and adapt those rather than duplicate them.
