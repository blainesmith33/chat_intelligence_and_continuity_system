
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError


SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"

EXPECTED_SCHEMAS = {
    "source_record_v1.json",
    "document_record_v1.json",
    "message_record_v1.json",
    "conversation_graph_record_v1.json",
    "graph_node_record_v1.json",
    "graph_edge_record_v1.json",
    "chunk_record_v1.json",
    "embedding_manifest_record_v1.json",
    "vector_payload_v1.json",
    "artifact_metadata_v1.json",
    "artifact_event_v1.json",
    "entity_v1.json",
}


def load_schema(filename: str) -> dict:
    return json.loads(
        (SCHEMA_ROOT / filename).read_text(encoding="utf-8")
    )


def graph_node_record() -> dict:
    return {
        "schema_id": "cics.graph_node_record.v1",
        "schema_version": 1,
        "node_id": "node_" + "a" * 64,
        "document_id": "doc_" + "b" * 64,
        "native_node_id": "native-node-1",
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": None,
        "source_locator": {
            "locator_type": "conversation_graph_node",
            "value": "native-node-1",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }


def conversation_graph_record() -> dict:
    return {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": "doc_" + "b" * 64,
        "current_node_id": "node_" + "a" * 64,
        "source_locator": {
            "locator_type": "conversation",
            "value": "native-conversation-1",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }



def graph_edge_record() -> dict:
    return {
        "schema_id": "cics.graph_edge_record.v1",
        "schema_version": 1,
        "edge_id": "edge_" + "a" * 64,
        "document_id": "doc_" + "b" * 64,
        "relationship_type": "parent_child",
        "source_endpoint": {
            "native_node_id": "native-parent",
            "node_id": "node_" + "c" * 64,
            "resolution_status": "resolved",
            "candidate_node_ids": [],
        },
        "target_endpoint": {
            "native_node_id": "native-missing",
            "node_id": None,
            "resolution_status": "unresolved",
            "candidate_node_ids": [],
        },
        "edge_ordinal": 0,
        "source_locator": {
            "locator_type": "mapping_edge",
            "value": "native-parent/children/0",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }


def test_graph_edge_record_preserves_unresolved_endpoint() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    Draft202012Validator(schema).validate(graph_edge_record())


def test_graph_edge_record_preserves_ambiguous_endpoint_candidates() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    record = graph_edge_record()
    record["target_endpoint"] = {
        "native_node_id": "native-ambiguous",
        "node_id": None,
        "resolution_status": "ambiguous",
        "candidate_node_ids": ["node_" + "d" * 64, "node_" + "e" * 64],
    }

    Draft202012Validator(schema).validate(record)


def test_graph_edge_record_rejects_invalid_endpoint_identity() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    record = graph_edge_record()
    record["source_endpoint"]["node_id"] = "msg_" + "c" * 64

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_graph_edge_record_rejects_undeclared_properties() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    record = graph_edge_record()
    record["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_required_schema_family_exists() -> None:
    actual = {path.name for path in SCHEMA_ROOT.glob("*.json")}
    assert EXPECTED_SCHEMAS <= actual


def test_schema_family_is_valid_draft_2020_12() -> None:
    for path in sorted(SCHEMA_ROOT.glob("*.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        assert schema["additionalProperties"] is False


def test_graph_node_record_accepts_root_without_message() -> None:
    schema = load_schema("graph_node_record_v1.json")
    Draft202012Validator(schema).validate(graph_node_record())


def test_graph_node_record_accepts_ordered_children_and_message() -> None:
    schema = load_schema("graph_node_record_v1.json")
    record = graph_node_record()
    record.update(
        {
            "parent_node_id": "node_" + "c" * 64,
            "child_node_ids": [
                "node_" + "d" * 64,
                "node_" + "e" * 64,
            ],
            "message_id": "msg_" + "f" * 64,
        }
    )

    Draft202012Validator(schema).validate(record)


def test_graph_node_record_requires_explicit_nullable_fields() -> None:
    schema = load_schema("graph_node_record_v1.json")

    for field in ("parent_node_id", "child_node_ids", "message_id"):
        record = graph_node_record()
        del record[field]

        with pytest.raises(ValidationError):
            Draft202012Validator(schema).validate(record)


def test_graph_node_record_rejects_invalid_references() -> None:
    schema = load_schema("graph_node_record_v1.json")

    invalid_cases = (
        ("node_id", "msg_" + "a" * 64),
        ("parent_node_id", "doc_" + "b" * 64),
        ("message_id", "node_" + "c" * 64),
        ("child_node_ids", ["node_invalid"]),
    )

    for field, value in invalid_cases:
        record = graph_node_record()
        record[field] = value

        with pytest.raises(ValidationError):
            Draft202012Validator(schema).validate(record)


def test_graph_node_record_rejects_duplicate_children() -> None:
    schema = load_schema("graph_node_record_v1.json")
    record = graph_node_record()
    child_id = "node_" + "d" * 64
    record["child_node_ids"] = [child_id, child_id]

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_graph_node_record_rejects_undeclared_properties() -> None:
    schema = load_schema("graph_node_record_v1.json")
    record = graph_node_record()
    record["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_accepts_current_node() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    Draft202012Validator(schema).validate(conversation_graph_record())


def test_conversation_graph_record_accepts_null_current_node() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    record["current_node_id"] = None

    Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_requires_explicit_current_node() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    del record["current_node_id"]

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_rejects_invalid_current_node_id() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    record["current_node_id"] = "msg_" + "a" * 64

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_rejects_undeclared_properties() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    record["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)
