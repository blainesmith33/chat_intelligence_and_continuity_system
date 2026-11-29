"""Deterministic parser for native ChatGPT conversation export JSON."""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cics.schemas import (
    SchemaValidationError,
    load_validators,
    validate_record as validate_schema_record,
)

from cics.graph.validation import (
    validate_conversation_graph,
    validate_graph_edges,
    validate_mapping_tree_projection,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import (
    document_id_from_native,
    edge_id,
    message_id,
    node_id,
    source_id,
)


SOURCE_FORMAT = "chatgpt_export_json"
PARSER_ID = "cics.chatgpt_export"
PARSER_VERSION = "1.0.0"
CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1"

PARSER_SCHEMA_NAMES = (
    "source",
    "document",
    "conversation_graph",
    "message",
    "graph_node",
    "graph_edge",
)



class ChatGPTExportError(ValueError):
    """Raised when a ChatGPT export cannot be represented without data loss."""


@dataclass(frozen=True)
class ParsedConversation:
    source_record: dict[str, Any]
    document_record: dict[str, Any]
    graph_record: dict[str, Any]
    message_records: tuple[dict[str, Any], ...]
    node_records: tuple[dict[str, Any], ...]
    edge_records: tuple[dict[str, Any], ...]
    report: dict[str, Any]


def _validate_record(validator: Any, record: dict[str, Any], label: str) -> None:
    try:
        validate_schema_record(validator, record, label)
    except SchemaValidationError as exc:
        raise ChatGPTExportError(str(exc)) from exc


def _timestamp(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ChatGPTExportError(f"Invalid source timestamp type: {type(value).__name__}")
    if not math.isfinite(value):
        raise ChatGPTExportError("Source timestamp must be finite.")
    try:
        return (
            datetime.fromtimestamp(value, tz=timezone.utc)
            .isoformat(timespec="microseconds")
            .replace("+00:00", "Z")
        )
    except (OverflowError, OSError, ValueError) as exc:
        raise ChatGPTExportError(f"Timestamp is out of range: {value!r}") from exc


def _content_projection(content: dict[str, Any]) -> str:
    content_type = content.get("content_type")

    if content_type in {"text", "multimodal_text"}:
        parts = content.get("parts", [])
        if not isinstance(parts, list):
            raise ChatGPTExportError(
                f"{content_type!r} content has a non-list parts field."
            )
        return "\n".join(part for part in parts if isinstance(part, str))

    if content_type in {"code", "execution_output"}:
        value = content.get("text", "")
        if not isinstance(value, str):
            raise ChatGPTExportError(f"{content_type!r} text field is not a string.")
        return value

    # These structures are preserved in metadata but are not projected
    # into retrieval text by this policy version.
    return ""


def _ordered_node_ids(mapping: dict[str, Any], root_id: str) -> list[str]:
    """Return deterministic pre-order DFS, preserving native child ordering."""
    ordered: list[str] = []
    visited: set[str] = set()
    stack = [root_id]

    while stack:
        current = stack.pop()
        if current in visited:
            raise ChatGPTExportError(f"Cycle or repeated node encountered: {current!r}")
        visited.add(current)
        ordered.append(current)
        children = mapping[current].get("children", [])
        stack.extend(reversed(children))

    if len(visited) != len(mapping):
        missing = sorted(set(mapping) - visited)
        raise ChatGPTExportError(
            f"Mapping contains nodes unreachable from its root: {missing[:10]!r}"
        )
    return ordered


def _validate_native_tree(mapping: dict[str, Any]) -> str:
    roots = []
    for native_id, node in mapping.items():
        if not isinstance(native_id, str) or not native_id:
            raise ChatGPTExportError("Mapping contains an empty or non-string node ID.")
        if not isinstance(node, dict):
            raise ChatGPTExportError(f"Mapping node {native_id!r} is not an object.")

        parent = node.get("parent")
        children = node.get("children", [])
        if parent in (None, ""):
            roots.append(native_id)
        elif not isinstance(parent, str) or parent not in mapping:
            raise ChatGPTExportError(
                f"Node {native_id!r} has an unresolved native parent {parent!r}."
            )
        if not isinstance(children, list):
            raise ChatGPTExportError(
                f"Node {native_id!r} has a non-list children field."
            )
        if any(not isinstance(child, str) or not child for child in children):
            raise ChatGPTExportError(
                f"Node {native_id!r} contains an invalid child reference."
            )
        if len(children) != len(set(children)):
            raise ChatGPTExportError(
                f"Node {native_id!r} contains duplicate child references."
            )

        for child in children:
            if child not in mapping:
                raise ChatGPTExportError(
                    f"Node {native_id!r} has an unresolved child {child!r}."
                )
            if mapping[child].get("parent") != native_id:
                raise ChatGPTExportError(
                    f"Parent/child relationship is not reciprocal: "
                    f"{native_id!r} -> {child!r}."
                )

        if parent not in (None, ""):
            if native_id not in mapping[parent].get("children", []):
                raise ChatGPTExportError(
                    f"Child/parent relationship is not reciprocal: "
                    f"{parent!r} -> {native_id!r}."
                )

    if len(roots) != 1:
        raise ChatGPTExportError(
            f"Expected exactly one mapping root; found {len(roots)}."
        )
    return roots[0]


def parse_export_bytes(
    raw_bytes: bytes,
    *,
    observed_name: str | None = None,
    schema_root: Path | None = None,
) -> ParsedConversation:
    """Parse one exact raw export payload into validated CICS records."""
    if not isinstance(raw_bytes, bytes) or not raw_bytes:
        raise ChatGPTExportError("Input must be non-empty raw bytes.")

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ChatGPTExportError("Input is not valid UTF-8 JSON.") from exc

    if not isinstance(data, dict):
        raise ChatGPTExportError("Conversation export root must be a JSON object.")

    conversation_id = data.get("conversation_id")
    if not isinstance(conversation_id, str) or not conversation_id:
        raise ChatGPTExportError("Export is missing a valid conversation_id.")

    mapping = data.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        raise ChatGPTExportError("Export is missing a non-empty mapping object.")

    root_native_id = _validate_native_tree(mapping)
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
        SOURCE_FORMAT,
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
        "schema_id": "cics.document_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "source_id": source_identifier,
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
    for parent_native_id in ordered_native_ids:
        for child_native_id in mapping[parent_native_id].get("children", []):
            edge_source_locator = {
                "locator_type": "mapping_parent_child",
                "value": json.dumps(
                    {
                        "parent_native_node_id": parent_native_id,
                        "child_native_node_id": child_native_id,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                ),
            }
            edge_records.append({
                "schema_id": "cics.graph_edge_record.v1",
                "schema_version": 1,
                "edge_id": edge_id(
                    document_identifier,
                    relationship_type="parent_child",
                    source_native_node_id=parent_native_id,
                    target_native_node_id=child_native_id,
                    source_locator=edge_source_locator,
                    edge_ordinal=edge_ordinal,
                ),
                "document_id": document_identifier,
                "relationship_type": "parent_child",
                "source_endpoint": {
                    "native_node_id": parent_native_id,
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

    validators = load_validators(schema_root, names=PARSER_SCHEMA_NAMES)

    _validate_record(validators["source"], source_record, "source")
    _validate_record(validators["document"], document_record, "document")
    _validate_record(validators["conversation_graph"], graph_record, "graph")

    for index, record in enumerate(message_records):
        _validate_record(validators["message"], record, f"message[{index}]")
    for index, record in enumerate(node_records):
        _validate_record(validators["graph_node"], record, f"node[{index}]")
    for index, record in enumerate(edge_records):
        _validate_record(validators["graph_edge"], record, f"edge[{index}]")

    validate_conversation_graph(graph_record, node_records, message_records)
    validate_mapping_tree_projection(graph_record, node_records, message_records)
    validate_graph_edges(graph_record, node_records, message_records, edge_records)

    report = {
        "conversation_id": conversation_id,
        "document_id": document_identifier,
        "source_id": source_identifier,
        "mapping_node_count": len(node_records),
        "message_count": len(message_records),
        "structural_node_count": len(node_records) - len(message_records),
        "edge_count": len(edge_records),
        "role_counts": dict(sorted(role_counts.items())),
        "content_type_counts": dict(sorted(content_type_counts.items())),
        "content_projection_policy": CONTENT_PROJECTION_POLICY,
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
    }

    return ParsedConversation(
        source_record=source_record,
        document_record=document_record,
        graph_record=graph_record,
        message_records=tuple(message_records),
        node_records=tuple(node_records),
        edge_records=tuple(edge_records),
        report=report,
    )


def parse_export_file(
    path: str | Path,
    *,
    schema_root: Path | None = None,
) -> ParsedConversation:
    """Parse one export file without changing it."""
    source_path = Path(path)
    return parse_export_bytes(
        source_path.read_bytes(),
        observed_name=source_path.name,
        schema_root=schema_root,
    )
