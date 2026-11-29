import json

import pytest

from cics.ingestion.chatgpt_export import (
    ChatGPTExportError,
    CONTENT_PROJECTION_POLICY,
    PARSER_ID,
    PARSER_VERSION,
    parse_export_bytes,
)
from cics.provenance.hashing import blake3_hex


def make_message(
    native_id: str,
    role: str,
    content: dict,
    *,
    parent_timestamp: float | None = None,
) -> dict:
    message = {
        "id": native_id,
        "author": {"role": role, "name": role},
        "content": content,
        "recipient": "all",
        "channel": None,
        "status": "finished_successfully",
        "weight": 1,
        "end_turn": role == "assistant",
        "create_time": parent_timestamp,
        "update_time": None,
    }
    return message


def make_export() -> dict:
    return {
        "conversation_id": "test-conversation-001",
        "title": "Synthetic parser regression",
        "current_node": "assistant-node",
        "mapping": {
            "root": {
                "parent": None,
                "children": ["null-node"],
            },
            "null-node": {
                "parent": "root",
                "children": ["user-node"],
                "message": None,
            },
            "user-node": {
                "parent": "null-node",
                "children": ["assistant-node"],
                "message": make_message(
                    "native-user-message",
                    "user",
                    {
                        "content_type": "text",
                        "parts": [
                            "first line",
                            {"asset_pointer": "asset://preserved"},
                            "second line",
                        ],
                    },
                    parent_timestamp=1700000000.25,
                ),
            },
            "assistant-node": {
                "parent": "user-node",
                "children": [],
                "message": make_message(
                    "native-assistant-message",
                    "assistant",
                    {
                        "content_type": "reasoning_recap",
                        "content": "This must not enter retrieval text.",
                    },
                ),
            },
        },
    }


def parse_fixture(data: dict | None = None):
    payload = json.dumps(
        data if data is not None else make_export(),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return parse_export_bytes(payload, observed_name="synthetic.raw.json")


def test_parses_all_record_families_and_validates_graph() -> None:
    parsed = parse_fixture()

    assert parsed.report["mapping_node_count"] == 4
    assert parsed.report["message_count"] == 2
    assert parsed.report["structural_node_count"] == 2
    assert parsed.report["edge_count"] == 3

    assert len(parsed.message_records) == 2
    assert len(parsed.node_records) == 4
    assert len(parsed.edge_records) == 3

    assert parsed.source_record["schema_id"] == "cics.source_record.v1"
    assert parsed.document_record["schema_id"] == "cics.document_record.v1"
    assert parsed.graph_record["schema_id"] == "cics.conversation_graph_record.v1"
    assert all(r["schema_id"] == "cics.message_record.v1" for r in parsed.message_records)
    assert all(r["schema_id"] == "cics.graph_node_record.v1" for r in parsed.node_records)
    assert all(r["schema_id"] == "cics.graph_edge_record.v1" for r in parsed.edge_records)


def test_message_order_follows_depth_first_native_child_order() -> None:
    parsed = parse_fixture()

    assert [r["native_message_id"] for r in parsed.message_records] == [
        "native-user-message",
        "native-assistant-message",
    ]
    assert [r["source_order"] for r in parsed.message_records] == [0, 1]
    assert parsed.message_records[1]["parent_message_id"] == (
        parsed.message_records[0]["message_id"]
    )


def test_structural_nodes_preserve_absent_and_null_message_states() -> None:
    parsed = parse_fixture()
    states = {
        record["native_node_id"]: record["metadata"]["message_state"]
        for record in parsed.node_records
    }

    assert states == {
        "root": "absent",
        "null-node": "null",
        "user-node": "present",
        "assistant-node": "present",
    }


def test_edges_preserve_native_order_and_resolved_endpoints() -> None:
    parsed = parse_fixture()

    assert [r["edge_ordinal"] for r in parsed.edge_records] == [0, 1, 2]
    assert [
        (
            r["source_endpoint"]["native_node_id"],
            r["target_endpoint"]["native_node_id"],
        )
        for r in parsed.edge_records
    ] == [
        ("root", "null-node"),
        ("null-node", "user-node"),
        ("user-node", "assistant-node"),
    ]
    assert all(
        r["source_endpoint"]["resolution_status"] == "resolved"
        and r["target_endpoint"]["resolution_status"] == "resolved"
        for r in parsed.edge_records
    )


def test_text_projection_preserves_text_and_original_multimodal_content() -> None:
    parsed = parse_fixture()
    record = parsed.message_records[0]

    assert record["content"] == "first line\nsecond line"
    assert record["metadata"]["source_content"] == make_export()["mapping"]["user-node"]["message"]["content"]
    assert record["metadata"]["content_projection_policy"] == CONTENT_PROJECTION_POLICY


def test_reasoning_recap_is_excluded_but_original_content_is_preserved() -> None:
    parsed = parse_fixture()
    record = parsed.message_records[1]

    assert record["content"] == ""
    assert record["metadata"]["source_content"]["content"] == (
        "This must not enter retrieval text."
    )
    assert record["content_hash"] == blake3_hex(b"")


def test_source_provenance_uses_exact_input_bytes() -> None:
    data = make_export()
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    parsed = parse_export_bytes(raw, observed_name="/private/path/export.raw.json")

    assert parsed.source_record["content_hash"] == blake3_hex(raw)
    assert parsed.source_record["byte_length"] == len(raw)
    assert parsed.source_record["observed_name"] == "export.raw.json"


def test_parser_identity_and_policy_are_explicit() -> None:
    parsed = parse_fixture()

    assert parsed.report["parser_id"] == PARSER_ID
    assert parsed.report["parser_version"] == PARSER_VERSION
    assert parsed.report["content_projection_policy"] == CONTENT_PROJECTION_POLICY


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\xff\xfe",
        b"{invalid json",
        b"[]",
    ],
)
def test_rejects_invalid_json_inputs(raw: bytes) -> None:
    with pytest.raises(ChatGPTExportError):
        parse_export_bytes(raw)


def test_rejects_invalid_native_child_type_with_parser_error() -> None:
    data = make_export()
    data["mapping"]["root"]["children"] = [{}]

    with pytest.raises(ChatGPTExportError, match="invalid child reference"):
        parse_fixture(data)


def test_rejects_duplicate_native_child_references() -> None:
    data = make_export()
    data["mapping"]["root"]["children"] = ["null-node", "null-node"]

    with pytest.raises(ChatGPTExportError, match="duplicate child"):
        parse_fixture(data)


def test_rejects_invalid_message_timestamp() -> None:
    data = make_export()
    data["mapping"]["user-node"]["message"]["create_time"] = True

    with pytest.raises(ChatGPTExportError, match="timestamp type"):
        parse_fixture(data)


def test_rejects_invalid_current_node_reference() -> None:
    data = make_export()
    data["current_node"] = "missing-node"

    with pytest.raises(ChatGPTExportError, match="absent from mapping"):
        parse_fixture(data)


def test_rejects_non_list_text_parts() -> None:
    data = make_export()
    data["mapping"]["user-node"]["message"]["content"]["parts"] = "not-a-list"

    with pytest.raises(ChatGPTExportError, match="non-list parts"):
        parse_fixture(data)
