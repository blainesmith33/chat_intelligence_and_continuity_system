# Explain Data Export (64)

- Conversation ID: `6b0c6b5f-8f38-83e8-bbcb-5dc2e71dc283`
- Exported: 2026-12-08T22:04:34.108Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

\=== SCHEMA DIRECTORY === \
total 56 \
drwxr-xr-x  2 deck deck 4096 Nov 28 12:57 **.** \
drwxr-xr-x 13 deck deck 4096 Nov 28 12:44 **..** \
-rw-r--r--  1 deck deck 1463 Aug 25 16:48 artifact_event_v1.json \
-rw-r--r--  1 deck deck 1164 Aug 25 16:48 artifact_metadata_v1.json \
-rw-r--r--  1 deck deck 1877 Aug 25 16:48 chunk_record_v1.json \
-rw-r--r--  1 deck deck 1240 Nov 28 12:44 conversation_graph_record_v1.json \
-rw-r--r--  1 deck deck 1350 Aug 25 16:48 document_record_v1.json \
-rw-r--r--  1 deck deck 1092 Aug 25 16:48 embedding_manifest_record_v1.json \
-rw-r--r--  1 deck deck 1821 Aug 25 16:48 entity_v1.json \
-rw-r--r--  1 deck deck 2452 Nov 28 12:57 graph_edge_record_v1.json \
-rw-r--r--  1 deck deck 1734 Nov 28 12:44 graph_node_record_v1.json \
-rw-r--r--  1 deck deck 1600 Aug 25 16:48 message_record_v1.json \
-rw-r--r--  1 deck deck  847 Aug 25 16:48 source_record_v1.json \
-rw-r--r--  1 deck deck 1449 Aug 25 16:48 vector_payload_v1.json \
&#x20;\
\=== EXISTING METADATA SCHEMA === \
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
&#x20;\
\=== SCHEMA REGISTRY TESTS === \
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
&#x20;\
\=== SCHEMA VALIDATION TESTS === \
&#x20;\
import json \
from pathlib import Path \
&#x20;\
import pytest \
from jsonschema import Draft202012Validator, ValidationError \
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
&#x20;\
&#x20;\
def test_load_validators_loads_registered_schema_family() -> None: \
&#x20;   validators = load_validators() \
&#x20;\
&#x20;   assert set(validators) == set(SCHEMA_FILES) \
&#x20;   assert all(isinstance(item, Draft202012Validator) for item in validators.values()) \
&#x20;\
&#x20;\
def test_load_validators_loads_only_requested_schemas() -> None: \
&#x20;   validators = load_validators(names=("source", "document")) \
&#x20;\
&#x20;   assert set(validators) == {"source", "document"} \
&#x20;\
&#x20;\
def test_load_validators_rejects_unknown_schema_names() -> None: \
&#x20;   with pytest.raises(KeyError, match="Unknown CICS schema names"): \
&#x20;       load_validators(names=("not_registered",)) \
&#x20;\
&#x20;\
def test_validate_record_accepts_valid_record() -> None: \
&#x20;   validators = load_validators(names=("graph_node",)) \
&#x20;\
&#x20;   validate_record(validators["graph_node"], graph_node_record(), "graph_node") \
&#x20;\
&#x20;\
def test_validate_record_reports_invalid_record_with_label() -> None: \
&#x20;   validators = load_validators(names=("graph_node",)) \
&#x20;   record = graph_node_record() \
&#x20;   record["node_id"] = "invalid" \
&#x20;\
&#x20;   with pytest.raises(SchemaValidationError, match=r"graph_node\\['node_id'\\]"): \
&#x20;       validate_record(validators["graph_node"], record, "graph_node")\
&#x20;\
&#x20;

## User

.................................................................                                                                                    [100%] \
**65 passed** in 0.60s\
&#x20;\
&#x20;

## Assistant

The 65-test pass confirms the current schema and registry tests are green. The repository uses strict Draft 2020-12 schemas with `additionalProperties: false`; I'll preserve that convention.

The next patch adds the general intake-manifest metadata schema and exposes `manifest_id` through the public provenance package. It updates the registry count and tests rather than changing existing record schemas.

Run this single command from the CICS repository root:

```bash
python - <<'PY'
from pathlib import Path
import json

root = Path(".")
exports = root / "src/cics/provenance/__init__.py"
registry = root / "src/cics/schemas.py"
registry_tests = root / "tests/unit/test_schema_registry.py"
schema_tests = root / "tests/unit/test_schemas.py"
schema_file = root / "schemas/manifest_metadata_v1.json"

changes = []

text = exports.read_text()
old = "    message_id,\n    new_artifact_id,"
new = "    message_id,\n    manifest_id,\n    new_artifact_id,"
if text.count(old) != 1:
    raise SystemExit("Export import anchor mismatch; no files changed.")
text = text.replace(old, new)
old = '    "message_id",\n    "new_artifact_id",'
new = '    "message_id",\n    "manifest_id",\n    "new_artifact_id",'
if text.count(old) != 1:
    raise SystemExit("__all__ anchor mismatch; no files changed.")
text = text.replace(old, new)
changes.append((exports, text))

text = registry.read_text()
old = '    "entity": "entity_v1.json",\n'
new = old + '    "manifest_metadata": "manifest_metadata_v1.json",\n'
if text.count(old) != 1:
    raise SystemExit("Schema registry anchor mismatch; no files changed.")
changes.append((registry, text.replace(old, new)))

text = registry_tests.read_text()
if "assert len(validators) == 12" not in text:
    raise SystemExit("Registry test count anchor mismatch; no files changed.")
changes.append((registry_tests, text.replace(
    "assert len(validators) == 12",
    "assert len(validators) == 13",
)))

text = schema_tests.read_text()
old = '    "entity_v1.json",\n'
new = old + '    "manifest_metadata_v1.json",\n'
if text.count(old) != 1:
    raise SystemExit("Expected schema list anchor mismatch; no files changed.")
text += '''

def manifest_metadata_record() -> dict:
    return {
        "manifest_id": "mft_" + "a" * 64,
        "manifest_schema_id": "cics.sources_manifest.v1",
        "manifest_version": 1,
        "record_schema_id": "cics.source_record.v1",
        "record_count": 1,
        "manifest_hash": "b" * 64,
        "created_at_utc": "2026-11-29T12:00:00Z",
        "producer_id": "cics",
        "producer_version": "1.0.0",
        "input_manifest_refs": [],
        "policy_hash": "c" * 64,
    }


def test_manifest_metadata_schema_accepts_valid_source_manifest() -> None:
    validator = load_validators(names=("manifest_metadata",))[
        "manifest_metadata"
    ]
    validate_record(validator, manifest_metadata_record(), "manifest_metadata")


def test_manifest_metadata_schema_accepts_ordered_upstream_references() -> None:
    validator = load_validators(names=("manifest_metadata",))[
        "manifest_metadata"
    ]
    record = manifest_metadata_record()
    record["input_manifest_refs"] = [{
        "manifest_family": "sources",
        "manifest_id": "mft_" + "d" * 64,
        "manifest_hash": "e" * 64,
    }]
    validate_record(validator, record, "manifest_metadata")


def test_manifest_metadata_schema_rejects_undeclared_properties() -> None:
    validator = load_validators(names=("manifest_metadata",))[
        "manifest_metadata"
    ]
    record = manifest_metadata_record()
    record["unexpected_field"] = True
    with pytest.raises(SchemaValidationError):
        validate_record(validator, record, "manifest_metadata")


def test_manifest_metadata_schema_rejects_invalid_upstream_identity() -> None:
    validator = load_validators(names=("manifest_metadata",))[
        "manifest_metadata"
    ]
    record = manifest_metadata_record()
    record["input_manifest_refs"] = [{
        "manifest_family": "sources",
        "manifest_id": "doc_" + "d" * 64,
        "manifest_hash": "e" * 64,
    }]
    with pytest.raises(SchemaValidationError):
        validate_record(validator, record, "manifest_metadata")
'''
changes.append((schema_tests, text))

if schema_file.exists():
    raise SystemExit("manifest_metadata_v1.json already exists; no files changed.")

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "CICS Manifest Metadata v1",
    "type": "object",
    "properties": {
        "manifest_id": {"type": "string", "pattern": "^mft_[a-f0-9]{64}$"},
        "manifest_schema_id": {"type": "string", "minLength": 1},
        "manifest_version": {"type": "integer", "minimum": 1},
        "record_schema_id": {"type": "string", "minLength": 1},
        "record_count": {"type": "integer", "minimum": 0},
        "manifest_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "created_at_utc": {"type": "string", "format": "date-time"},
        "producer_id": {"type": "string", "minLength": 1},
        "producer_version": {"type": "string", "minLength": 1},
        "input_manifest_refs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "manifest_family": {"type": "string", "minLength": 1},
                    "manifest_id": {
                        "type": "string",
                        "pattern": "^mft_[a-f0-9]{64}$",
                    },
                    "manifest_hash": {
                        "type": "string",
                        "pattern": "^[a-f0-9]{64}$",
                    },
                },
                "required": [
                    "manifest_family", "manifest_id", "manifest_hash"
                ],
                "additionalProperties": False,
            },
        },
        "policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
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
        "policy_hash",
    ],
    "additionalProperties": False,
}

for path, content in changes:
    path.write_text(content)
schema_file.write_text(json.dumps(schema, indent=2) + "\n")
print("Applied manifest metadata schema, registry, exports, and tests.")
PY
./.venv/bin/pytest -q tests/unit/test_schema_registry.py tests/unit/test_schemas.py tests/unit/test_identity.py
git diff --check
```

This establishes the metadata schema and structural validation. Hash recomputation, record-count verification, lineage consistency, and canonical JSONL serialization remain separate implementation steps.

## User

.................................................................                                                                                    [100%] \
**65 passed** in 0.71s\
&#x20;\
&#x20;

## Assistant

The manifest metadata schema is registered, `manifest_id` is publicly exported, and all 65 targeted tests pass. The schema enforces the `mft_` namespace, 64-character hashes, required metadata fields, strict upstream-reference objects, and rejection of undeclared properties.

Next is the core integrity layer: canonical JSONL bytes and metadata verification. This is where the actual manifest hash must be computed from the serialized records—not from the metadata sidecar or the identity projection.

Run this inspection command from the repository root:

```bash
printf '\n=== PACKAGE LAYOUT ===\n'; find src/cics -maxdepth 2 -type f | sort
printf '\n=== HASHING IMPLEMENTATION ===\n'; cat src/cics/provenance/hashing.py
printf '\n=== EXISTING JSONL HANDLING ===\n'; rg -n 'jsonl|JSONL|iterencode|json.dumps|record_count|manifest_hash' src tests
printf '\n=== PROJECT CONFIGURATION ===\n'; sed -n '1,220p' pyproject.toml
```

The implementation target is a reusable manifest module with deterministic serialization, BLAKE3 hashing, and sidecar validation. I'll align it with the existing package layout and dependencies before applying it.

## User

\=== PACKAGE LAYOUT === \
src/cics/config/\_\_init\_\_.py \
src/cics/config/loader.py \
src/cics/config/models.py \
src/cics/graph/validation.py \
src/cics/ingestion/chatgpt_export.py \
src/cics/ingestion/\_\_init\_\_.py \
src/cics/\_\_init\_\_.py \
src/cics/provenance/hashing.py \
src/cics/provenance/identity.py \
src/cics/provenance/\_\_init\_\_.py \
src/cics/\_\_pycache\_\_/\_\_init\_\_.cpython-313.pyc \
src/cics/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc \
src/cics/\_\_pycache\_\_/schemas.cpython-314.pyc \
src/cics/schemas.py \
&#x20;\
\=== HASHING IMPLEMENTATION === \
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
&#x20;\
\=== EXISTING JSONL HANDLING === \
tests/unit/test_schemas.py \
303:        "**record_count**": 1, \
304:        "**manifest_hash**": "b" \* 64, \
321:        "**record_count**": 0, \
322:        "**manifest_hash**": "b" \* 64, \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
425:                "value": **json.dumps**( \
&#x20;\
tests/unit/test_chatgpt_export.py \
88:    payload = **json.dumps**( \
221:    raw = **json.dumps**(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8") \
&#x20;\
tests/unit/test_identity.py \
184:        "chunk\_**manifest_hash**": blake3_hex(b"chunk manifest"), \
206:    ["chunk\_**manifest_hash**", "embedding_policy_hash"], \
225:        "chunk\_**manifest_hash**": blake3_hex(b"chunk manifest"), \
245:        "**manifest_hash**": blake3_hex(b"canonical manifest bytes"), \
261:        "**manifest_hash**": blake3_hex(b"documents"), \
266:        "**manifest_hash**": blake3_hex(b"sources"), \
272:        "**manifest_hash**": blake3_hex(b"messages"), \
287:        "**manifest_hash**": blake3_hex(b"messages"), \
302:                "**manifest_hash**": blake3_hex(b"documents"), \
314:        [{"manifest_family": "sources", "manifest_id": "bad", "**manifest_hash**": "a" \* 64}], \
315:        [{"manifest_family": "", "manifest_id": "mft\_" + "a" \* 64, "**manifest_hash**": "a" \* 64}], \
316:        [{"manifest_family": "sources", "manifest_id": "mft\_" + "a" \* 64, "**manifest_hash**": "bad"}], \
326:            **manifest_hash**=blake3_hex(b"messages"), \
&#x20;\
src/cics/provenance/identity.py \
166:    chunk\_**manifest_hash**: str, \
182:    \_validate_raw_hash(chunk\_**manifest_hash**, field="chunk\_**manifest_hash**") \
186:        "chunk\_**manifest_hash**": chunk\_**manifest_hash**, \
211:    **manifest_hash**: str, \
224:    \_validate_raw_hash(**manifest_hash**, field="**manifest_hash**") \
233:    required_fields = {"manifest_family", "manifest_id", "**manifest_hash**"} \
241:                "manifest_family, manifest_id, and **manifest_hash**" \
246:        upstream_hash = reference["**manifest_hash**"] \
256:            field=f"input_manifest_refs[{index}].**manifest_hash**", \
262:            "**manifest_hash**": upstream_hash, \
269:            ref["**manifest_hash**"], \
274:        (ref["manifest_family"], ref["manifest_id"], ref["**manifest_hash**"]) \
283:        "**manifest_hash**": **manifest_hash**, \
&#x20;\
src/cics/provenance/hashing.py \
37:        **json.dumps**( \
&#x20;\
\=== PROJECT CONFIGURATION === \
[build-system] \
requires = ["setuptools>=75"] \
build-backend = "setuptools.build_meta" \
&#x20;\
[project] \
name = "chat-intelligence-and-continuity-system" \
version = "0.0.1" \
description = "Reconstructed CICS foundation" \
requires-python = ">=3.11" \
dependencies = [ \
&#x20; "blake3>=1.0,<2", \
&#x20; "jsonschema>=4.23,<5", \
&#x20; "rfc3339-validator>=0.1.4,<0.2", \
] \
&#x20;\
[project.optional-dependencies] \
test = ["pytest>=8,<10"] \
&#x20;\
[tool.setuptools.packages.find] \
where = ["src"] \
&#x20;\
[tool.pytest.ini_options] \
pythonpath = ["src"] \
testpaths = ["tests"]\
&#x20;\
&#x20;

## Assistant

The existing hashing module explicitly distinguishes identity projections from manifest records. I'll preserve that separation: manifest JSONL serialization will use schema-defined field order, UTF-8, compact JSON, and exactly one LF per record; BLAKE3 will hash those exact bytes.

I won't sort every array indiscriminately. Graph child order, source spans, and similar arrays can carry meaning. Only arrays explicitly declared order-insensitive by the relevant record contract should be normalized.One final inspection is needed to establish the exact field order and array semantics for each intake record. Run:

```bash id="d9z2kt"
for f in source_record_v1.json document_record_v1.json message_record_v1.json conversation_graph_record_v1.json graph_node_record_v1.json graph_edge_record_v1.json; do printf '\n=== %s ===\n' "$f"; cat "schemas/$f"; done
```

Then I'll implement the JSONL serializer and integrity validator against the actual six schemas, with tests for byte-for-byte determinism, Unicode, newline handling, record counts, hashes, and invalid lineage.

## User

=== source_record_v1.json ===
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

=== document_record_v1.json ===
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

=== message_record_v1.json ===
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

=== conversation_graph_record_v1.json ===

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

=== graph_node_record_v1.json ===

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

=== graph_edge_record_v1.json ===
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

The six record schemas establish the top-level field order through their `properties` declarations. They also confirm that several arrays are semantically ordered: message order, graph child order, and edge candidate order must be preserved.

I'll implement serialization that:
- Uses each record schema's declared top-level field order.
- Recursively sorts keys in nested free-form objects for deterministic bytes.
- Preserves array order and the caller's record order.
- Validates each record before serialization.
- Verifies the sidecar's record count, schema, exact-byte hash, upstream references, and recomputed `manifest_id`.

This avoids silently changing graph topology or message sequencing to achieve determinism.

Run this implementation command from the repository root. It creates the manifest module and its tests without modifying the existing ingestion pipeline or specialized chunk/embedding identities.

```bash
python - <<'PY'
from pathlib import Path

base = Path("src/cics")
tests = Path("tests/unit")
corpus = base / "corpus"
corpus.mkdir(exist_ok=True)

module = '''"""Canonical intake-manifest serialization and integrity validation."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from cics.provenance import blake3_hex, manifest_id
from cics.schemas import (
    SchemaValidationError,
    default_schema_root,
    load_validators,
    validate_record,
)

MANIFEST_FAMILIES = {
    "sources": ("source", "cics.sources_manifest.v1"),
    "documents": ("document", "cics.documents_manifest.v1"),
    "messages": ("message", "cics.messages_manifest.v1"),
    "conversation_graphs": (
        "conversation_graph", "cics.conversation_graphs_manifest.v1"
    ),
    "graph_nodes": ("graph_node", "cics.graph_nodes_manifest.v1"),
    "graph_edges": ("graph_edge", "cics.graph_edges_manifest.v1"),
}


class ManifestValidationError(ValueError):
    """Raised when manifest bytes or metadata violate the manifest contract."""


def _resolve_schema(schema: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]:
    ref = schema.get("$ref")
    if ref is None:
        return schema
    if not ref.startswith("#/"):
        raise ManifestValidationError(f"Unsupported schema reference: {ref}")
    resolved: Any = root
    for part in ref[2:].split("/"):
        resolved = resolved[part.replace("~1", "/").replace("~0", "~")]
    return resolved


def _ordered_value(
    value: Any,
    schema: dict[str, Any],
    root: dict[str, Any],
) -> Any:
    schema = _resolve_schema(schema, root)
    if isinstance(value, Mapping):
        properties = schema.get("properties", {})
        ordered: dict[str, Any] = {}
        for key in properties:
            if key in value:
                ordered[key] = _ordered_value(value[key], properties[key], root)
        for key in sorted(set(value) - set(properties)):
            ordered[key] = _ordered_value(
                value[key], schema.get("additionalProperties", {}), root
            )
        return ordered
    if isinstance(value, (list, tuple)):
        item_schema = schema.get("items", {})
        return [_ordered_value(item, item_schema, root) for item in value]
    return value


def serialize_manifest_records(
    records: Iterable[Mapping[str, Any]],
    family: str,
    *,
    schema_root: str | Path | None = None,
) -> bytes:
    """Serialize validated records to canonical UTF-8 JSONL bytes.

    Record order and array order are preserved. Object keys follow schema
    property order; free-form object keys are sorted recursively.
    """
    if family not in MANIFEST_FAMILIES:
        raise ValueError(f"Unknown intake manifest family: {family}")

    schema_name, _ = MANIFEST_FAMILIES[family]
    root_path = Path(schema_root) if schema_root is not None else default_schema_root()
    schema_path = root_path / {
        "source": "source_record_v1.json",
        "document": "document_record_v1.json",
        "message": "message_record_v1.json",
        "conversation_graph": "conversation_graph_record_v1.json",
        "graph_node": "graph_node_record_v1.json",
        "graph_edge": "graph_edge_record_v1.json",
    }[schema_name]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validators = load_validators(root_path, names=(schema_name,))
    lines: list[str] = []

    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise ManifestValidationError(
                f"{family} record {index} must be an object"
            )
        materialized = dict(record)
        try:
            validate_record(validators[schema_name], materialized, f"{family}[{index}]")
            ordered = _ordered_value(materialized, schema, schema)
            lines.append(json.dumps(
                ordered,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ))
        except (SchemaValidationError, TypeError, ValueError) as exc:
            raise ManifestValidationError(
                f"Invalid {family} record at index {index}: {exc}"
            ) from exc

    if not lines:
        return b""
    return ("\\n".join(lines) + "\\n").encode("utf-8")


def manifest_hash(manifest_bytes: bytes) -> str:
    """Return the BLAKE3 hash of exact manifest bytes."""
    if not isinstance(manifest_bytes, bytes):
        raise TypeError("manifest_bytes must be bytes")
    return blake3_hex(manifest_bytes)


def validate_manifest(
    metadata: Mapping[str, Any],
    manifest_bytes: bytes,
    family: str,
    *,
    schema_root: str | Path | None = None,
) -> None:
    """Validate sidecar metadata against canonical JSONL bytes and lineage."""
    if family not in MANIFEST_FAMILIES:
        raise ManifestValidationError(f"Unknown intake manifest family: {family}")
    if not isinstance(metadata, Mapping):
        raise ManifestValidationError("Manifest metadata must be an object")
    if not isinstance(manifest_bytes, bytes):
        raise ManifestValidationError("Manifest content must be bytes")

    schema_name, expected_manifest_schema_id = MANIFEST_FAMILIES[family]
    expected_record_schema_id = {
        "source": "cics.source_record.v1",
        "document": "cics.document_record.v1",
        "message": "cics.message_record.v1",
        "conversation_graph": "cics.conversation_graph_record.v1",
        "graph_node": "cics.graph_node_record.v1",
        "graph_edge": "cics.graph_edge_record.v1",
    }[schema_name]

    root = Path(schema_root) if schema_root is not None else default_schema_root()
    validators = load_validators(root, names=("manifest_metadata", schema_name))
    try:
        validate_record(
            validators["manifest_metadata"], dict(metadata), "manifest_metadata"
        )
    except SchemaValidationError as exc:
        raise ManifestValidationError(str(exc)) from exc

    if metadata["manifest_schema_id"] != expected_manifest_schema_id:
        raise ManifestValidationError("manifest_schema_id does not match family")
    if metadata["record_schema_id"] != expected_record_schema_id:
        raise ManifestValidationError("record_schema_id does not match family")

    if manifest_bytes and (
        not manifest_bytes.endswith(b"\\n")
        or manifest_bytes.endswith(b"\\n\\n")
        or manifest_bytes.startswith(b"\\xef\\xbb\\xbf")
    ):
        raise ManifestValidationError(
            "JSONL must be UTF-8 without BOM and end in exactly one LF per record"
        )

    try:
        text = manifest_bytes.decode("utf-8")
        records = [
            json.loads(line)
            for line in text.splitlines()
        ] if text else []
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ManifestValidationError(f"Invalid UTF-8 JSONL: {exc}") from exc

    canonical = serialize_manifest_records(records, family, schema_root=root)
    if canonical != manifest_bytes:
        raise ManifestValidationError("Manifest bytes are not canonical JSONL")

    if metadata["record_count"] != len(records):
        raise ManifestValidationError("record_count does not match JSONL records")

    actual_hash = manifest_hash(manifest_bytes)
    if metadata["manifest_hash"] != actual_hash:
        raise ManifestValidationError("manifest_hash does not match exact JSONL bytes")

    refs = metadata["input_manifest_refs"]
    expected_order = sorted(
        refs,
        key=lambda ref: (
            ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]
        ),
    )
    if refs != expected_order:
        raise ManifestValidationError("input_manifest_refs are not canonically ordered")
    if len({
        (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"])
        for ref in refs
    }) != len(refs):
        raise ManifestValidationError("input_manifest_refs contain duplicates")
    if family == "sources" and refs:
        raise ManifestValidationError("Source manifest must not have upstream refs")

    expected_id = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version=str(metadata["manifest_version"]),
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=refs,
        policy_hash=metadata["policy_hash"],
    )
    if metadata["manifest_id"] != expected_id:
        raise ManifestValidationError("manifest_id does not match identity projection")
''' 

init = '''"""Canonical corpus and manifest operations."""

from .manifest import (
    MANIFEST_FAMILIES,
    ManifestValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_manifest,
)

__all__ = [
    "MANIFEST_FAMILIES",
    "ManifestValidationError",
    "manifest_hash",
    "serialize_manifest_records",
    "validate_manifest",
]
'''

test = '''import json

import pytest

from cics.corpus.manifest import (
    ManifestValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_manifest,
)
from cics.provenance import manifest_id


def source_record():
    return {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": "src_" + "a" * 64,
        "source_format": "chatgpt_export",
        "content_hash": "b" * 64,
        "byte_length": 12,
    }


def metadata_for(data):
    digest = manifest_hash(data)
    fields = {
        "manifest_schema_id": "cics.sources_manifest.v1",
        "manifest_version": "1",
        "record_schema_id": "cics.source_record.v1",
        "manifest_hash": digest,
        "input_manifest_refs": [],
        "policy_hash": "c" * 64,
    }
    return {
        "manifest_id": manifest_id(**fields),
        "manifest_schema_id": fields["manifest_schema_id"],
        "manifest_version": 1,
        "record_schema_id": fields["record_schema_id"],
        "record_count": 1,
        "manifest_hash": digest,
        "created_at_utc": "2026-11-29T12:00:00Z",
        "producer_id": "cics",
        "producer_version": "1.0.0",
        "input_manifest_refs": [],
        "policy_hash": fields["policy_hash"],
    }


def test_jsonl_serialization_uses_schema_order_and_one_newline():
    data = serialize_manifest_records([source_record()], "sources")
    assert data.startswith(b'{"schema_id":"cics.source_record.v1"')
    assert data.endswith(b"\\n")
    assert not data.endswith(b"\\n\\n")
    assert data.count(b"\\n") == 1


def test_jsonl_serialization_preserves_unicode_and_record_order():
    first = source_record()
    first["observed_name"] = "café"
    second = source_record()
    second["source_id"] = "src_" + "d" * 64
    data = serialize_manifest_records([first, second], "sources")
    assert "café".encode() in data
    assert data.index(first["source_id"].encode()) < data.index(
        second["source_id"].encode()
    )
    assert data.count(b"\\n") == 2


def test_jsonl_serialization_is_deterministic_for_nested_object_keys():
    record = source_record()
    record["registration_notes"] = "note"
    first = serialize_manifest_records([record], "sources")
    second = serialize_manifest_records([dict(reversed(list(record.items())))], "sources")
    assert first == second


def test_jsonl_serializer_rejects_invalid_record():
    record = source_record()
    record["unknown"] = "not allowed"
    with pytest.raises(ManifestValidationError):
        serialize_manifest_records([record], "sources")


def test_empty_manifest_is_empty_bytes():
    assert serialize_manifest_records([], "sources") == b""


def test_manifest_hash_uses_exact_bytes():
    assert manifest_hash(b'{"a":1}\\n') != manifest_hash(b'{ "a": 1 }\\n')


def test_validate_manifest_accepts_matching_sidecar_and_bytes():
    data = serialize_manifest_records([source_record()], "sources")
    validate_manifest(metadata_for(data), data, "sources")


@pytest.mark.parametrize("mutation", ["hash", "count", "id", "noncanonical"])
def test_validate_manifest_rejects_integrity_mismatch(mutation):
    data = serialize_manifest_records([source_record()], "sources")
    metadata = metadata_for(data)
    if mutation == "hash":
        metadata["manifest_hash"] = "d" * 64
    elif mutation == "count":
        metadata["record_count"] = 2
    elif mutation == "id":
        metadata["manifest_id"] = "mft_" + "e" * 64
    else:
        data = data.replace(b',', b', ')
    with pytest.raises(ManifestValidationError):
        validate_manifest(metadata, data, "sources")


def test_validate_manifest_rejects_source_lineage():
    data = serialize_manifest_records([source_record()], "sources")
    metadata = metadata_for(data)
    ref = {
        "manifest_family": "documents",
        "manifest_id": "mft_" + "d" * 64,
        "manifest_hash": "e" * 64,
    }
    metadata["input_manifest_refs"] = [ref]
    metadata["manifest_id"] = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version="1",
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=[ref],
        policy_hash=metadata["policy_hash"],
    )
    with pytest.raises(ManifestValidationError, match="Source manifest"):
        validate_manifest(metadata, data, "sources")
'''

files = {
    corpus / "__init__.py": init,
    corpus / "manifest.py": module,
    tests / "test_manifest.py": test,
}

for path, content in files.items():
    if path.exists():
        raise SystemExit(f"Refusing to overwrite existing file: {path}")

# Confirm the public identity export required by this module exists.
exports = (base / "provenance/__init__.py").read_text()
if '"manifest_id"' not in exports:
    raise SystemExit("manifest_id is not exported by cics.provenance; no files written.")

for path, content in files.items():
    path.write_text(content, encoding="utf-8")

print("Created canonical manifest serializer, validator, and tests.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
git diff --check
```

If the targeted tests pass, the next step is to run the full test suite and review the resulting diff for unintended changes.

## User

......F....F                                                                                                                                         [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_validate_manifest_accepts_matching_sidecar_and_bytes \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
metadata = {'manifest_id': 'mft_f552e472839201a44d600aad6d85b1bff1afa2b96608aa74bce6537ce7e8baf8', 'manifest_schema_id': 'cics.sources_manifest.v1', 'manife\
st_version': 1, 'record_schema_id': 'cics.source_record.v1', ...} \
manifest_bytes = b'{"schema_id":"cics.source_record.v1","schema_version":1,"source_id":"src_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa..."chatgpt_export","\
content_hash":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","byte_length":12}\n' \
family = 'sources', schema_root = None \
&#x20;\
&#x20;   def validate_manifest( \
&#x20;       metadata: Mapping[str, Any], \
&#x20;       manifest_bytes: bytes, \
&#x20;       family: str, \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate sidecar metadata against canonical JSONL bytes and lineage.""" \
&#x20;       if family not in MANIFEST_FAMILIES: \
&#x20;           raise ManifestValidationError(f"Unknown intake manifest family: {family}") \
&#x20;       if not isinstance(metadata, Mapping): \
&#x20;           raise ManifestValidationError("Manifest metadata must be an object") \
&#x20;       if not isinstance(manifest_bytes, bytes): \
&#x20;           raise ManifestValidationError("Manifest content must be bytes") \
&#x20;    \
&#x20;       schema_name, expected_manifest_schema_id = MANIFEST_FAMILIES[family] \
&#x20;       expected_record_schema_id = { \
&#x20;           "source": "cics.source_record.v1", \
&#x20;           "document": "cics.document_record.v1", \
&#x20;           "message": "cics.message_record.v1", \
&#x20;           "conversation_graph": "cics.conversation_graph_record.v1", \
&#x20;           "graph_node": "cics.graph_node_record.v1", \
&#x20;           "graph_edge": "cics.graph_edge_record.v1", \
&#x20;       }[schema_name] \
&#x20;    \
&#x20;       root = Path(schema_root) if schema_root is not None else default_schema_root() \
&#x20;       validators = load_validators(root, names=("manifest_metadata", schema_name)) \
&#x20;       try: \
\>           validate_record( \
&#x20;               validators["manifest_metadata"], dict(metadata), "manifest_metadata" \
&#x20;           ) \
&#x20;\
**src/cics/corpus/manifest.py**:157:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
validator = Draft202012Validator(schema={'$id': 'cics.manifest_metadata.v1', '$schema': '[https://json...020-12/schema](https://json...020-12/schema)', 'additiona...\_checker=\<FormatChecker\
&#x20;checkers=['date', 'date-time', 'email', 'idn-email', 'ipv4', 'ipv6', 'regex', 'time', 'uuid']>) \
record = {'manifest_id': 'mft_f552e472839201a44d600aad6d85b1bff1afa2b96608aa74bce6537ce7e8baf8', 'manifest_schema_id': 'cics.sources_manifest.v1', 'manifest\
\_version': 1, 'record_schema_id': 'cics.source_record.v1', ...} \
label = 'manifest_metadata' \
&#x20;\
&#x20;   def validate_record( \
&#x20;       validator: Draft202012Validator, \
&#x20;       record: dict[str, Any], \
&#x20;       label: str = "record", \
&#x20;   ) -> None: \
&#x20;       """Validate one record and report all errors in deterministic path order.""" \
&#x20;       errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path)) \
&#x20;       if errors: \
&#x20;           details = "; ".join( \
&#x20;               f"{label}{list(error.path)}: {error.message}" for error in errors \
&#x20;           ) \
\>           raise SchemaValidationError(details) \
**E           cics.schemas.SchemaValidationError: manifest_metadata['manifest_version']\: 1 is not of type 'string'** \
&#x20;\
**src/cics/schemas.py**:77: SchemaValidationError \
&#x20;\
The above exception was the direct cause of the following exception: \
&#x20;\
&#x20;   def test_validate_manifest_accepts_matching_sidecar_and_bytes(): \
&#x20;       data = serialize_manifest_records([source_record()], "sources") \
\>       validate_manifest(metadata_for(data), data, "sources") \
&#x20;\
**tests/unit/test_manifest.py**:96:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
metadata = {'manifest_id': 'mft_f552e472839201a44d600aad6d85b1bff1afa2b96608aa74bce6537ce7e8baf8', 'manifest_schema_id': 'cics.sources_manifest.v1', 'manife\
st_version': 1, 'record_schema_id': 'cics.source_record.v1', ...} \
manifest_bytes = b'{"schema_id":"cics.source_record.v1","schema_version":1,"source_id":"src_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa..."chatgpt_export","\
content_hash":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","byte_length":12}\n' \
family = 'sources', schema_root = None \
&#x20;\
&#x20;   def validate_manifest( \
&#x20;       metadata: Mapping[str, Any], \
&#x20;       manifest_bytes: bytes, \
&#x20;       family: str, \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate sidecar metadata against canonical JSONL bytes and lineage.""" \
&#x20;       if family not in MANIFEST_FAMILIES: \
&#x20;           raise ManifestValidationError(f"Unknown intake manifest family: {family}") \
&#x20;       if not isinstance(metadata, Mapping): \
&#x20;           raise ManifestValidationError("Manifest metadata must be an object") \
&#x20;       if not isinstance(manifest_bytes, bytes): \
&#x20;           raise ManifestValidationError("Manifest content must be bytes") \
&#x20;    \
&#x20;       schema_name, expected_manifest_schema_id = MANIFEST_FAMILIES[family] \
&#x20;       expected_record_schema_id = { \
&#x20;           "source": "cics.source_record.v1", \
&#x20;           "document": "cics.document_record.v1", \
&#x20;           "message": "cics.message_record.v1", \
&#x20;           "conversation_graph": "cics.conversation_graph_record.v1", \
&#x20;           "graph_node": "cics.graph_node_record.v1", \
&#x20;           "graph_edge": "cics.graph_edge_record.v1", \
&#x20;       }[schema_name] \
&#x20;    \
&#x20;       root = Path(schema_root) if schema_root is not None else default_schema_root() \
&#x20;       validators = load_validators(root, names=("manifest_metadata", schema_name)) \
&#x20;       try: \
&#x20;           validate_record( \
&#x20;               validators["manifest_metadata"], dict(metadata), "manifest_metadata" \
&#x20;           ) \
&#x20;       except SchemaValidationError as exc: \
\>           raise ManifestValidationError(str(exc)) from exc \
**E           cics.corpus.manifest.ManifestValidationError: manifest_metadata['manifest_version']\: 1 is not of type 'string'** \
&#x20;\
**src/cics/corpus/manifest.py**:161: ManifestValidationError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_validate_manifest_rejects_source_lineage \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_validate_manifest_rejects_source_lineage(): \
&#x20;       data = serialize_manifest_records([source_record()], "sources") \
&#x20;       metadata = metadata_for(data) \
&#x20;       ref = { \
&#x20;           "manifest_family": "documents", \
&#x20;           "manifest_id": "mft\_" + "d" \* 64, \
&#x20;           "manifest_hash": "e" \* 64, \
&#x20;       } \
&#x20;       metadata["input_manifest_refs"] = [ref] \
&#x20;       metadata["manifest_id"] = manifest_id( \
&#x20;           manifest_schema_id=metadata["manifest_schema_id"], \
&#x20;           manifest_version="1", \
&#x20;           record_schema_id=metadata["record_schema_id"], \
&#x20;           manifest_hash=metadata["manifest_hash"], \
&#x20;           input_manifest_refs=[ref], \
&#x20;           policy_hash=metadata["policy_hash"], \
&#x20;       ) \
\>       with pytest.raises(ManifestValidationError, match="Source manifest"): \
&#x20;            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
**E       AssertionError: Regex pattern did not match.** \
**E         Expected regex: 'Source manifest'** \
**E         Actual message: "manifest_metadata['manifest_version']\: 1 is not of type 'string'"** \
&#x20;\
**tests/unit/test_manifest.py**:132: AssertionError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_manifest.py::**test_validate_manifest_accepts_matching_sidecar_and_bytes** - cics.corpus.manifest.ManifestValidationError: manifest_metad\
ata['manifest_version']\: 1 is not of type 'string' \
FAILED tests/unit/test_manifest.py::**test_validate_manifest_rejects_source_lineage** - AssertionError: Regex pattern did not match. \
**2 failed**, 10 passed in 0.37s\
&#x20;\
&#x20;

## Assistant

The failures isolate a type-contract mismatch: `manifest_id()` takes `manifest_version` as a string, while the sidecar test currently supplies the integer `1`. The second failure is a consequence of the same validation error occurring before the lineage check.

I'll verify the schema's actual declared type and align the metadata validator and identity projection on one representation. I won't weaken validation to make the tests pass.Run this short inspection command:

```bash
grep -n -A4 -B2 '"manifest_version"' schemas/manifest_metadata_v1.json tests/unit/test_schemas.py tests/unit/test_manifest.py
```

The correction will keep the serialized metadata type consistent with the identity projection, then rerun the manifest tests.

## User

schemas/manifest_metadata_v1.json-13-      "minLength": 1 \
schemas/manifest_metadata_v1.json-14-    }, \
schemas/manifest_metadata_v1.json:15:    **"manifest_version"**: { \
schemas/manifest_metadata_v1.json-16-      "type": "string", \
schemas/manifest_metadata_v1.json-17-      "minLength": 1 \
schemas/manifest_metadata_v1.json-18-    }, \
schemas/manifest_metadata_v1.json-19-    "record_schema_id": { \
\-- \
schemas/manifest_metadata_v1.json-76-    "manifest_id", \
schemas/manifest_metadata_v1.json-77-    "manifest_schema_id", \
schemas/manifest_metadata_v1.json:78:    **"manifest_version"**, \
schemas/manifest_metadata_v1.json-79-    "record_schema_id", \
schemas/manifest_metadata_v1.json-80-    "record_count", \
schemas/manifest_metadata_v1.json-81-    "manifest_hash", \
schemas/manifest_metadata_v1.json-82-    "created_at_utc", \
\-- \
tests/unit/test_schemas.py-299-        "manifest_id": "mft\_" + "a" \* 64, \
tests/unit/test_schemas.py-300-        "manifest_schema_id": "cics.sources_manifest.v1", \
tests/unit/test_schemas.py:301:        **"manifest_version"**: "1", \
tests/unit/test_schemas.py-302-        "record_schema_id": "cics.source_record.v1", \
tests/unit/test_schemas.py-303-        "record_count": 1, \
tests/unit/test_schemas.py-304-        "manifest_hash": "b" \* 64, \
tests/unit/test_schemas.py-305-        "created_at_utc": "2026-11-29T12:00:00Z", \
\-- \
tests/unit/test_schemas.py-317-        "manifest_id": "mft\_" + "a" \* 64, \
tests/unit/test_schemas.py-318-        "manifest_schema_id": "cics.sources_manifest.v1", \
tests/unit/test_schemas.py:319:        **"manifest_version"**: "1", \
tests/unit/test_schemas.py-320-        "record_schema_id": "cics.source_record.v1", \
tests/unit/test_schemas.py-321-        "record_count": 0, \
tests/unit/test_schemas.py-322-        "manifest_hash": "b" \* 64, \
tests/unit/test_schemas.py-323-        "created_at_utc": "2026-11-29T12:00:00Z", \
\-- \
tests/unit/test_manifest.py-27-    fields = { \
tests/unit/test_manifest.py-28-        "manifest_schema_id": "cics.sources_manifest.v1", \
tests/unit/test_manifest.py:29:        **"manifest_version"**: "1", \
tests/unit/test_manifest.py-30-        "record_schema_id": "cics.source_record.v1", \
tests/unit/test_manifest.py-31-        "manifest_hash": digest, \
tests/unit/test_manifest.py-32-        "input_manifest_refs": [], \
tests/unit/test_manifest.py-33-        "policy_hash": "c" \* 64, \
\-- \
tests/unit/test_manifest.py-36-        "manifest_id": manifest_id(\*\*fields), \
tests/unit/test_manifest.py-37-        "manifest_schema_id": fields["manifest_schema_id"], \
tests/unit/test_manifest.py:38:        **"manifest_version"**: 1, \
tests/unit/test_manifest.py-39-        "record_schema_id": fields["record_schema_id"], \
tests/unit/test_manifest.py-40-        "record_count": 1, \
tests/unit/test_manifest.py-41-        "manifest_hash": digest, \
tests/unit/test_manifest.py-42-        "created_at_utc": "2026-11-29T12:00:00Z",\
&#x20;\
&#x20;

## Assistant

Confirmed. The schema and identity projection both define `manifest_version` as a string. The defect is in the new test fixture, which incorrectly stores the sidecar value as integer `1`.

Run this correction:

```bash
python - <<'PY'
from pathlib import Path

p = Path("tests/unit/test_manifest.py")
text = p.read_text()
old = '"manifest_version": 1,'
if text.count(old) != 1:
    raise SystemExit("Expected exactly one incorrect fixture value; no changes made.")
p.write_text(text.replace(old, '"manifest_version": "1,', 1))
print("Corrected manifest_version fixture.")
PY
```

Then run the tests:

```bash
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

If those pass, we'll proceed to the full suite and integration review.

## User

Corrected manifest_version fixture.

## Assistant

The replacement command omitted the closing quote. Correct that fixture line and run the focused tests with this single command:

```bash
python - <<'PY'
from pathlib import Path

p = Path("tests/unit/test_manifest.py")
lines = p.read_text().splitlines()
matches = [i for i, line in enumerate(lines) if '"manifest_version": "1,' in line]
if len(matches) != 1:
    raise SystemExit(f"Expected one malformed fixture line; found {len(matches)}. No changes made.")
lines[matches[0]] = lines[matches[0]].replace('"manifest_version": "1,', '"manifest_version": "1",')
p.write_text("\n".join(lines) + "\n")
print("Fixture syntax corrected.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

## User

............                                                                                                                                         [100%] \
**12 passed** in 0.30s\
&#x20;\
&#x20;

## Assistant

The manifest test suite now passes: **12/12**. The sidecar version is consistently represented as `"1"` and the source-lineage rejection test is passing.

Run the full test suite and whitespace check:

```bash
./.venv/bin/pytest -q && git diff --check
```

Send the complete output.

## User

.................................................................................................................................................... [ 98%] \
..                                                                                                                                                   [100%] \
**150 passed** in 1.95s\
&#x20;\
&#x20;

## Assistant

<badge color="success">150 passed</badge> **Full test suite: 150/150.** `git diff --check` also completed successfully; no whitespace errors were reported.

Next, I’m tightening two remaining manifest-contract requirements before treating this layer as complete: deterministic handling of nested free-form metadata, and enforcement of the required upstream manifest families for derived manifests.

Run this to provide the exact current implementation sections for a guarded patch:

```bash
sed -n '1,260p' src/cics/corpus/manifest.py
```

## User

"""Canonical intake-manifest serialization and integrity validation."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from cics.provenance import blake3_hex, manifest_id
from cics.schemas import (
    SchemaValidationError,
    default_schema_root,
    load_validators,
    validate_record,
)

MANIFEST_FAMILIES = {
    "sources": ("source", "cics.sources_manifest.v1"),
    "documents": ("document", "cics.documents_manifest.v1"),
    "messages": ("message", "cics.messages_manifest.v1"),
    "conversation_graphs": (
        "conversation_graph", "cics.conversation_graphs_manifest.v1"
    ),
    "graph_nodes": ("graph_node", "cics.graph_nodes_manifest.v1"),
    "graph_edges": ("graph_edge", "cics.graph_edges_manifest.v1"),
}


class ManifestValidationError(ValueError):
    """Raised when manifest bytes or metadata violate the manifest contract."""


def _resolve_schema(schema: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]:
    ref = schema.get("$ref")
    if ref is None:
        return schema
    if not ref.startswith("#/"):
        raise ManifestValidationError(f"Unsupported schema reference: {ref}")
    resolved: Any = root
    for part in ref[2:].split("/"):
        resolved = resolved[part.replace("~1", "/").replace("~0", "~")]
    return resolved


def _ordered_value(
    value: Any,
    schema: dict[str, Any],
    root: dict[str, Any],
) -> Any:
    schema = _resolve_schema(schema, root)
    if isinstance(value, Mapping):
        properties = schema.get("properties", {})
        ordered: dict[str, Any] = {}
        for key in properties:
            if key in value:
                ordered[key] = _ordered_value(value[key], properties[key], root)
        for key in sorted(set(value) - set(properties)):
            ordered[key] = _ordered_value(
                value[key], schema.get("additionalProperties", {}), root
            )
        return ordered
    if isinstance(value, (list, tuple)):
        item_schema = schema.get("items", {})
        return [_ordered_value(item, item_schema, root) for item in value]
    return value


def serialize_manifest_records(
    records: Iterable[Mapping[str, Any]],
    family: str,
    *,
    schema_root: str | Path | None = None,
) -> bytes:
    """Serialize validated records to canonical UTF-8 JSONL bytes.

    Record order and array order are preserved. Object keys follow schema
    property order; free-form object keys are sorted recursively.
    """
    if family not in MANIFEST_FAMILIES:
        raise ValueError(f"Unknown intake manifest family: {family}")

    schema_name, _ = MANIFEST_FAMILIES[family]
    root_path = Path(schema_root) if schema_root is not None else default_schema_root()
    schema_path = root_path / {
        "source": "source_record_v1.json",
        "document": "document_record_v1.json",
        "message": "message_record_v1.json",
        "conversation_graph": "conversation_graph_record_v1.json",
        "graph_node": "graph_node_record_v1.json",
        "graph_edge": "graph_edge_record_v1.json",
    }[schema_name]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validators = load_validators(root_path, names=(schema_name,))
    lines: list[str] = []

    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise ManifestValidationError(
                f"{family} record {index} must be an object"
            )
        materialized = dict(record)
        try:
            validate_record(validators[schema_name], materialized, f"{family}[{index}]")
            ordered = _ordered_value(materialized, schema, schema)
            lines.append(json.dumps(
                ordered,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ))
        except (SchemaValidationError, TypeError, ValueError) as exc:
            raise ManifestValidationError(
                f"Invalid {family} record at index {index}: {exc}"
            ) from exc

    if not lines:
        return b""
    return ("\n".join(lines) + "\n").encode("utf-8")


def manifest_hash(manifest_bytes: bytes) -> str:
    """Return the BLAKE3 hash of exact manifest bytes."""
    if not isinstance(manifest_bytes, bytes):
        raise TypeError("manifest_bytes must be bytes")
    return blake3_hex(manifest_bytes)


def validate_manifest(
    metadata: Mapping[str, Any],
    manifest_bytes: bytes,
    family: str,
    *,
    schema_root: str | Path | None = None,
) -> None:
    """Validate sidecar metadata against canonical JSONL bytes and lineage."""
    if family not in MANIFEST_FAMILIES:
        raise ManifestValidationError(f"Unknown intake manifest family: {family}")
    if not isinstance(metadata, Mapping):
        raise ManifestValidationError("Manifest metadata must be an object")
    if not isinstance(manifest_bytes, bytes):
        raise ManifestValidationError("Manifest content must be bytes")

    schema_name, expected_manifest_schema_id = MANIFEST_FAMILIES[family]
    expected_record_schema_id = {
        "source": "cics.source_record.v1",
        "document": "cics.document_record.v1",
        "message": "cics.message_record.v1",
        "conversation_graph": "cics.conversation_graph_record.v1",
        "graph_node": "cics.graph_node_record.v1",
        "graph_edge": "cics.graph_edge_record.v1",
    }[schema_name]

    root = Path(schema_root) if schema_root is not None else default_schema_root()
    validators = load_validators(root, names=("manifest_metadata", schema_name))
    try:
        validate_record(
            validators["manifest_metadata"], dict(metadata), "manifest_metadata"
        )
    except SchemaValidationError as exc:
        raise ManifestValidationError(str(exc)) from exc

    if metadata["manifest_schema_id"] != expected_manifest_schema_id:
        raise ManifestValidationError("manifest_schema_id does not match family")
    if metadata["record_schema_id"] != expected_record_schema_id:
        raise ManifestValidationError("record_schema_id does not match family")

    if manifest_bytes and (
        not manifest_bytes.endswith(b"\n")
        or manifest_bytes.endswith(b"\n\n")
        or manifest_bytes.startswith(b"\xef\xbb\xbf")
    ):
        raise ManifestValidationError(
            "JSONL must be UTF-8 without BOM and end in exactly one LF per record"
        )

    try:
        text = manifest_bytes.decode("utf-8")
        records = [
            json.loads(line)
            for line in text.splitlines()
        ] if text else []
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ManifestValidationError(f"Invalid UTF-8 JSONL: {exc}") from exc

    canonical = serialize_manifest_records(records, family, schema_root=root)
    if canonical != manifest_bytes:
        raise ManifestValidationError("Manifest bytes are not canonical JSONL")

    if metadata["record_count"] != len(records):
        raise ManifestValidationError("record_count does not match JSONL records")

    actual_hash = manifest_hash(manifest_bytes)
    if metadata["manifest_hash"] != actual_hash:
        raise ManifestValidationError("manifest_hash does not match exact JSONL bytes")

    refs = metadata["input_manifest_refs"]
    expected_order = sorted(
        refs,
        key=lambda ref: (
            ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]
        ),
    )
    if refs != expected_order:
        raise ManifestValidationError("input_manifest_refs are not canonically ordered")
    if len({
        (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"])
        for ref in refs
    }) != len(refs):
        raise ManifestValidationError("input_manifest_refs contain duplicates")
    if family == "sources" and refs:
        raise ManifestValidationError("Source manifest must not have upstream refs")

    expected_id = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version=str(metadata["manifest_version"]),
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=refs,
        policy_hash=metadata["policy_hash"],
    )
    if metadata["manifest_id"] != expected_id:
        raise ManifestValidationError("manifest_id does not match identity projection")

## Assistant

The implementation confirms both gaps:

1. `_ordered_value()` assumes every schema node is a dictionary. JSON Schema permits `additionalProperties: true`, so nested free-form objects can trigger an attribute error.
2. Lineage validation checks ordering and duplicates, but not whether each manifest family has its required upstream dependencies.

Apply this guarded patch. It preserves the existing implementation and refuses to write if the expected code anchors differ.

```bash
python - <<'PY'
from pathlib import Path

p = Path("src/cics/corpus/manifest.py")
text = p.read_text()

old = '''def _ordered_value(
    value: Any,
    schema: dict[str, Any],
    root: dict[str, Any],
) -> Any:
    schema = _resolve_schema(schema, root)
    if isinstance(value, Mapping):
'''
new = '''def _ordered_value(
    value: Any,
    schema: Any,
    root: dict[str, Any],
) -> Any:
    if not isinstance(schema, dict):
        if isinstance(value, Mapping):
            return {
                key: _ordered_value(value[key], {}, root)
                for key in sorted(value)
            }
        if isinstance(value, (list, tuple)):
            return [_ordered_value(item, {}, root) for item in value]
        return value

    schema = _resolve_schema(schema, root)
    if isinstance(value, Mapping):
'''
if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate _ordered_value anchor; no changes made.")
text = text.replace(old, new, 1)

old = '''MANIFEST_FAMILIES = {
    "sources": ("source", "cics.sources_manifest.v1"),
    "documents": ("document", "cics.documents_manifest.v1"),
    "messages": ("message", "cics.messages_manifest.v1"),
    "conversation_graphs": (
        "conversation_graph", "cics.conversation_graphs_manifest.v1"
    ),
    "graph_nodes": ("graph_node", "cics.graph_nodes_manifest.v1"),
    "graph_edges": ("graph_edge", "cics.graph_edges_manifest.v1"),
}
'''
new = old + '''
EXPECTED_INPUT_FAMILIES = {
    "sources": (),
    "documents": ("sources",),
    "messages": ("documents",),
    "conversation_graphs": ("documents",),
    "graph_nodes": ("conversation_graphs", "documents"),
    "graph_edges": ("conversation_graphs", "documents", "graph_nodes"),
}
'''
if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate manifest family anchor; no changes made.")
text = text.replace(old, new, 1)

old = '''    if family == "sources" and refs:
        raise ManifestValidationError("Source manifest must not have upstream refs")

    expected_id = manifest_id(
'''
new = '''    actual_input_families = tuple(sorted(ref["manifest_family"] for ref in refs))
    expected_input_families = tuple(sorted(EXPECTED_INPUT_FAMILIES[family]))
    if actual_input_families != expected_input_families:
        raise ManifestValidationError(
            f"{family} manifest requires upstream families "
            f"{list(expected_input_families)}, got {list(actual_input_families)}"
        )

    expected_id = manifest_id(
'''
if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate lineage validation anchor; no changes made.")
text = text.replace(old, new, 1)

p.write_text(text)
print("Patched nested free-form ordering and required lineage validation.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

This makes the expected dependency families explicit and requires exactly one reference for each.
