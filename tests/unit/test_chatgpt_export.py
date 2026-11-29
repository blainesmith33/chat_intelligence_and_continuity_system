import json

import pytest

from cics.ingestion.chatgpt_export import (
    ChatGPTExportError,
    CONTENT_PROJECTION_POLICY,
    PARSER_ID,
    PARSER_VERSION,
    PARSER_SCHEMA_NAMES,
    parse_export_bytes,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import message_id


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
    assert "content_hash" not in parsed.document_record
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


@pytest.mark.parametrize(
    "native_id_state",
    ["missing", "null", "empty", "non_string"],
)
def test_message_identity_falls_back_when_native_id_is_unusable(
    native_id_state: str,
) -> None:
    data = make_export()
    message = data["mapping"]["user-node"]["message"]

    if native_id_state == "missing":
        message.pop("id")
    elif native_id_state == "null":
        message["id"] = None
    elif native_id_state == "empty":
        message["id"] = ""
    else:
        message["id"] = 123

    parsed = parse_fixture(data)
    record = next(
        item for item in parsed.message_records
        if item["source_locator"]["value"] == "user-node"
    )

    assert record["message_id"] == message_id(
        parsed.document_record["document_id"],
        "user-node",
    )
    assert "native_message_id" not in record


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


def test_parser_loads_only_required_schemas(monkeypatch) -> None:
    import cics.ingestion.chatgpt_export as parser

    original_loader = parser.load_validators
    observed = {}

    def tracking_loader(schema_root=None, *, names=None):
        observed["names"] = tuple(names) if names is not None else None
        return original_loader(schema_root, names=names)

    monkeypatch.setattr(parser, "load_validators", tracking_loader)

    parse_fixture()

    assert observed["names"] == PARSER_SCHEMA_NAMES
    assert len(observed["names"]) == 6

def test_edge_identity_survives_native_sibling_reordering() -> None:
    first_export = make_export()
    first_export["mapping"]["root"]["children"].append("sibling-node")
    first_export["mapping"]["sibling-node"] = {
        "parent": "root",
        "children": [],
    }

    reordered_export = make_export()
    reordered_export["mapping"]["root"]["children"].append("sibling-node")
    reordered_export["mapping"]["sibling-node"] = {
        "parent": "root",
        "children": [],
    }
    reordered_export["mapping"]["root"]["children"].reverse()

    first = parse_fixture(first_export)
    reordered = parse_fixture(reordered_export)

    def edges_by_relationship(parsed):
        return {
            (
                edge["source_endpoint"]["native_node_id"],
                edge["target_endpoint"]["native_node_id"],
            ): edge
            for edge in parsed.edge_records
        }

    first_edges = edges_by_relationship(first)
    reordered_edges = edges_by_relationship(reordered)

    assert first_edges.keys() == reordered_edges.keys()

    for relationship, first_edge in first_edges.items():
        reordered_edge = reordered_edges[relationship]
        assert first_edge["edge_id"] == reordered_edge["edge_id"]

    # The root's first child changes position, but its identity does not.
    assert first_edges[("root", "null-node")]["edge_ordinal"] == 0
    assert reordered_edges[("root", "null-node")]["edge_ordinal"] == 1


def test_edge_source_locator_separates_native_ids_containing_delimiters() -> None:
    data = {
        "conversation_id": "locator-collision-test",
        "title": "Locator collision regression",
        "current_node": None,
        "mapping": {
            "root": {
                "parent": None,
                "children": ["A->B", "A"],
            },
            "A->B": {
                "parent": "root",
                "children": ["C"],
            },
            "C": {
                "parent": "A->B",
                "children": [],
            },
            "A": {
                "parent": "root",
                "children": ["B->C"],
            },
            "B->C": {
                "parent": "A",
                "children": [],
            },
        },
    }

    parsed = parse_fixture(data)
    edges = {
        (
            edge["source_endpoint"]["native_node_id"],
            edge["target_endpoint"]["native_node_id"],
        ): edge
        for edge in parsed.edge_records
    }

    first = edges[("A->B", "C")]
    second = edges[("A", "B->C")]

    assert first["source_locator"]["locator_type"] == "mapping_parent_child"
    assert second["source_locator"]["locator_type"] == "mapping_parent_child"
    assert json.loads(first["source_locator"]["value"]) == {
        "parent_native_node_id": "A->B",
        "child_native_node_id": "C",
    }
    assert json.loads(second["source_locator"]["value"]) == {
        "parent_native_node_id": "A",
        "child_native_node_id": "B->C",
    }
    assert first["source_locator"] != second["source_locator"]
    assert first["edge_id"] != second["edge_id"]
