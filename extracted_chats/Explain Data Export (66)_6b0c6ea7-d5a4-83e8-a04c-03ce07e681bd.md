# Explain Data Export (66)

- Conversation ID: `6b0c6ea7-d5a4-83e8-a04c-03ce07e681bd`
- Exported: 2026-12-08T22:04:49.019Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The existing graph layer already provides the core integrity checks we need:

- `validate_conversation_graph()` validates document-scoped node identities, message references, and current-node references.
- `validate_graph_edges()` validates edge identities and endpoint resolution states.
- Both deliberately preserve general graph topology rather than imposing tree constraints.

The corpus validator should orchestrate these existing validators, not duplicate their logic.

One important distinction: a graph-node `message_id` must resolve against the message records for the same document. Edge endpoints marked `unresolved` or `ambiguous` remain valid evidence; they must not be silently discarded or converted into failures.

Before implementation, I need the remainder of the edge validator and its existing tests so the new layer uses its actual error behavior and interfaces.

```bash
sed -n '180,360p' src/cics/graph/validation.py
printf '\n===== GRAPH TESTS =====\n'
find tests -type f -iname '*graph*' -print
```

## User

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
                    )
                if not candidates:
                    errors.append(
                        f"Edge {edge_identifier!r} ambiguous "
                        f"{endpoint_name} must preserve candidate node IDs"
                    )

                for candidate_id in candidates:
                    if candidate_id not in node_by_id:
                        errors.append(
                            f"Edge {edge_identifier!r} {endpoint_name} "
                            f"references missing candidate node "
                            f"{candidate_id!r}"
                        )

            else:
                errors.append(
                    f"Edge {edge_identifier!r} has an invalid "
                    f"{endpoint_name} resolution_status: {status!r}"
                )

    if errors:
        raise GraphValidationError(errors)


def validate_mapping_tree_projection(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate the strict tree projection of a conversation graph.

    Call this explicitly when validating a source format whose parent/child
    relationships represent a mapping tree.

    In addition to general graph integrity, this requires reciprocal
    parent/child references, exactly one root, complete reachability, and
    acyclic topology.
    """
    nodes = list(node_records)

    validate_conversation_graph(graph_record, nodes, message_records)

    if not nodes:
        return

    errors: list[str] = []
    node_by_id = {
        node["node_id"]: node
        for node in nodes
    }

    roots: list[str] = []

    for node_identifier, node in node_by_id.items():
        parent_id = node.get("parent_node_id")
        child_ids = node.get("child_node_ids", [])

        if parent_id is None:
            roots.append(node_identifier)
        elif parent_id == node_identifier:
            errors.append(
                f"Node {node_identifier!r} cannot be its own parent"
            )
        elif parent_id not in node_by_id:
            errors.append(
                f"Node {node_identifier!r} references missing parent "
                f"{parent_id!r}"
            )
        else:
            parent_children = node_by_id[parent_id].get(
                "child_node_ids", []
            )
            if node_identifier not in parent_children:
                errors.append(
                    f"Parent {parent_id!r} does not list node "
                    f"{node_identifier!r} as a child"
                )

        for child_id in child_ids:

===== GRAPH TESTS =====
tests/unit/__pycache__/test_graph_validation.cpython-314-pytest-9.2.0.pyc
tests/unit/test_graph_validation.py

## Assistant

The edge validator confirms the intended behavior: resolved endpoints must match an existing node and its native ID; ambiguous endpoints must retain valid candidate IDs; unresolved endpoints remain valid without a resolved ID.

That gives us a clear boundary for corpus validation:

1. Validate each manifest and its metadata.
2. Verify upstream manifest references against the actual supplied manifests.
3. Check document-to-source and message-to-document references.
4. Group graph records by `document_id` and invoke the existing graph validators.
5. Aggregate validation errors without modifying input records.

One remaining design point is how the existing mapping-tree validator is exposed and tested. Run:

```bash id="m7v3k1"
sed -n '300,520p' src/cics/graph/validation.py
printf '\n===== GRAPH VALIDATION TESTS =====\n'
sed -n '1,320p' tests/unit/test_graph_validation.py
printf '\n===== CORPUS MANIFEST API =====\n'
sed -n '1,360p' src/cics/corpus/manifest.py
```

Then we can implement `src/cics/corpus/validation.py` against the actual interfaces, with focused tests for each cross-manifest relationship.

## User

)

    if errors:
        raise GraphValidationError(errors)


def validate_mapping_tree_projection(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate the strict tree projection of a conversation graph.

    Call this explicitly when validating a source format whose parent/child
    relationships represent a mapping tree.

    In addition to general graph integrity, this requires reciprocal
    parent/child references, exactly one root, complete reachability, and
    acyclic topology.
    """
    nodes = list(node_records)

    validate_conversation_graph(graph_record, nodes, message_records)

    if not nodes:
        return

    errors: list[str] = []
    node_by_id = {
        node["node_id"]: node
        for node in nodes
    }

    roots: list[str] = []

    for node_identifier, node in node_by_id.items():
        parent_id = node.get("parent_node_id")
        child_ids = node.get("child_node_ids", [])

        if parent_id is None:
            roots.append(node_identifier)
        elif parent_id == node_identifier:
            errors.append(
                f"Node {node_identifier!r} cannot be its own parent"
            )
        elif parent_id not in node_by_id:
            errors.append(
                f"Node {node_identifier!r} references missing parent "
                f"{parent_id!r}"
            )
        else:
            parent_children = node_by_id[parent_id].get(
                "child_node_ids", []
            )
            if node_identifier not in parent_children:
                errors.append(
                    f"Parent {parent_id!r} does not list node "
                    f"{node_identifier!r} as a child"
                )

        for child_id in child_ids:
            if child_id == node_identifier:
                errors.append(
                    f"Node {node_identifier!r} cannot be its own child"
                )
            elif child_id not in node_by_id:
                errors.append(
                    f"Node {node_identifier!r} references missing child "
                    f"{child_id!r}"
                )
            elif node_by_id[child_id].get("parent_node_id") != node_identifier:
                errors.append(
                    f"Child {child_id!r} does not identify "
                    f"{node_identifier!r} as its parent"
                )

    if len(roots) != 1:
        errors.append(
            "A non-empty mapping-tree projection must have exactly one "
            f"root; found {len(roots)}"
        )

    if len(roots) == 1:
        visited: set[str] = set()
        active: set[str] = set()
        stack: list[tuple[str, bool]] = [(roots[0], False)]

        while stack:
            node_identifier, exiting = stack.pop()

            if exiting:
                active.discard(node_identifier)
                visited.add(node_identifier)
                continue

            if node_identifier in active:
                errors.append(
                    f"Cycle detected at node {node_identifier!r}"
                )
                continue

            if node_identifier in visited:
                continue

            active.add(node_identifier)
            stack.append((node_identifier, True))

            child_ids = node_by_id[node_identifier].get(
                "child_node_ids", []
            )

            for child_id in reversed(child_ids):
                if child_id in node_by_id:
                    stack.append((child_id, False))

        unreachable = set(node_by_id) - visited
        if unreachable:
            errors.append(
                "Nodes are not reachable from the mapping-tree root: "
                + ", ".join(sorted(unreachable))
            )

    if errors:
        raise GraphValidationError(errors)

===== GRAPH VALIDATION TESTS =====

import pytest

from cics.graph.validation import (
    GraphValidationError,
    validate_conversation_graph,
    validate_graph_edges,
    validate_mapping_tree_projection,
)
from cics.provenance.identity import edge_id, node_id


DOCUMENT_ID = "doc_" + "b" * 64


def make_node(
    native_id: str,
    *,
    parent: str | None = None,
    children: list[str] | None = None,
    message: str | None = None,
) -> dict:
    return {
        "node_id": node_id(DOCUMENT_ID, native_id),
        "document_id": DOCUMENT_ID,
        "native_node_id": native_id,
        "parent_node_id": (
            node_id(DOCUMENT_ID, parent) if parent is not None else None
        ),
        "child_node_ids": [
            node_id(DOCUMENT_ID, child)
            for child in (children or [])
        ],
        "message_id": message,
    }


def make_graph(current: str | None = None) -> dict:
    return {
        "document_id": DOCUMENT_ID,
        "current_node_id": (
            node_id(DOCUMENT_ID, current) if current is not None else None
        ),
    }


def make_message(identifier: str = "msg_" + "f" * 64) -> dict:
    return {
        "message_id": identifier,
        "document_id": DOCUMENT_ID,
    }


def make_endpoint(
    native_id: str,
    *,
    status: str = "resolved",
    resolved_id: str | None = None,
    candidates: list[str] | None = None,
) -> dict:
    return {
        "native_node_id": native_id,
        "node_id": (
            resolved_id
            if resolved_id is not None
            else node_id(DOCUMENT_ID, native_id)
            if status == "resolved"
            else None
        ),
        "resolution_status": status,
        "candidate_node_ids": candidates or [],
    }


def make_edge(
    source_native_id: str,
    target_native_id: str,
    *,
    source_endpoint: dict | None = None,
    target_endpoint: dict | None = None,
    ordinal: int = 0,
    relationship_type: str = "reply",
    native_edge_id: str | None = None,
) -> dict:
    source_locator = {
        "path": f"conversation.edges[{ordinal}]",
    }

    identifier = edge_id(
        DOCUMENT_ID,
        relationship_type=relationship_type,
        source_native_node_id=source_native_id,
        target_native_node_id=target_native_id,
        source_locator=source_locator,
        edge_ordinal=ordinal,
        native_edge_id=native_edge_id,
    )

    return {
        "edge_id": identifier,
        "document_id": DOCUMENT_ID,
        "relationship_type": relationship_type,
        "source_endpoint": source_endpoint or make_endpoint(source_native_id),
        "target_endpoint": target_endpoint or make_endpoint(target_native_id),
        "edge_ordinal": ordinal,
        "source_locator": source_locator,
        "parser_id": "test-parser",
        "parser_version": "1.0",
        **(
            {"native_edge_id": native_edge_id}
            if native_edge_id is not None
            else {}
        ),
    }


def validate(
    nodes: list[dict],
    messages: list[dict] | None = None,
    current: str | None = None,
) -> None:
    validate_conversation_graph(
        make_graph(current),
        nodes,
        messages or [],
    )


def validate_tree(
    nodes: list[dict],
    messages: list[dict] | None = None,
    current: str | None = None,
) -> None:
    validate_mapping_tree_projection(
        make_graph(current),
        nodes,
        messages or [],
    )


# General graph integrity


def test_accepts_single_root_without_message() -> None:
    validate([make_node("root")])


def test_accepts_branching_graph_with_ordered_children() -> None:
    nodes = [
        make_node("root", children=["left", "right"]),
        make_node("left", parent="root"),
        make_node("right", parent="root"),
    ]

    validate(nodes, current="right")


def test_accepts_node_with_message_and_message_less_nodes() -> None:
    message_id = "msg_" + "f" * 64
    nodes = [
        make_node("root", children=["child"]),
        make_node("child", parent="root", message=message_id),
    ]

    validate(nodes, [make_message(message_id)])


def test_accepts_multiple_roots_in_general_graph() -> None:
    validate([
        make_node("root-a"),
        make_node("root-b"),
    ])


def test_accepts_cycles_in_general_graph() -> None:
    nodes = [
        make_node("node-a", parent="node-b", children=["node-b"]),
        make_node("node-b", parent="node-a", children=["node-a"]),
    ]

    validate(nodes)


def test_general_graph_does_not_require_parent_child_projection() -> None:
    nodes = [
        make_node("root"),
        make_node("child", parent="missing"),
    ]

    validate(nodes)


def test_rejects_node_from_another_document() -> None:
    node = make_node("root")
    node["document_id"] = "doc_" + "c" * 64

    with pytest.raises(GraphValidationError, match="belongs to document"):
        validate([node])


def test_rejects_noncanonical_node_identity() -> None:
    node = make_node("root")
    node["node_id"] = "node_" + "a" * 64

    with pytest.raises(GraphValidationError, match="canonical identity"):
        validate([node])


def test_rejects_missing_message_reference() -> None:
    nodes = [
        make_node("root", message="msg_" + "f" * 64),
    ]

    with pytest.raises(GraphValidationError, match="missing message"):
        validate(nodes)


def test_rejects_message_from_another_document() -> None:
    message = make_message()
    message["document_id"] = "doc_" + "c" * 64

    with pytest.raises(GraphValidationError, match="belongs to document"):
        validate([make_node("root")], [message])


def test_rejects_missing_current_node() -> None:
    with pytest.raises(GraphValidationError, match="current_node_id"):
        validate([make_node("root")], current="missing")


def test_rejects_message_referenced_by_multiple_nodes() -> None:
    message_id = "msg_" + "f" * 64
    nodes = [
        make_node("root", message=message_id),
        make_node("child", message=message_id),
    ]

    with pytest.raises(
        GraphValidationError,
        match="referenced by multiple graph nodes",
    ):
        validate(nodes, [make_message(message_id)])


def test_accepts_empty_graph_without_current_node() -> None:
    validate([])


def test_rejects_empty_graph_with_current_node() -> None:
    with pytest.raises(GraphValidationError, match="empty graph"):
        validate([], current="missing")


# Mapping-tree projection integrity


def test_accepts_valid_mapping_tree() -> None:
    nodes = [
        make_node("root", children=["left", "right"]),
        make_node("left", parent="root"),
        make_node("right", parent="root"),
    ]

    validate_tree(nodes, current="right")


def test_rejects_missing_parent() -> None:
    node = make_node("child", parent="missing")

    with pytest.raises(GraphValidationError, match="missing parent"):
        validate_tree([node])


def test_rejects_missing_child() -> None:
    node = make_node("root", children=["missing"])

    with pytest.raises(GraphValidationError, match="missing child"):
        validate_tree([node])


def test_rejects_nonreciprocal_parent_child_relationship() -> None:
    nodes = [
        make_node("root"),
        make_node("child", parent="root"),
    ]

    with pytest.raises(GraphValidationError, match="does not list node"):
        validate_tree(nodes)


def test_rejects_multiple_roots() -> None:
    nodes = [
        make_node("root-a"),
        make_node("root-b"),
    ]

    with pytest.raises(GraphValidationError, match="exactly one root"):
        validate_tree(nodes)


def test_rejects_self_parent_and_self_child() -> None:
    node = make_node("root")
    node["parent_node_id"] = node["node_id"]
    node["child_node_ids"] = [node["node_id"]]

    with pytest.raises(GraphValidationError):
        validate_tree([node])


def test_rejects_disconnected_nodes() -> None:
    nodes = [
        make_node("root"),
        make_node(
            "isolated-a",
            parent="isolated-b",
            children=["isolated-b"],
        ),
        make_node(
            "isolated-b",
            parent="isolated-a",

===== CORPUS MANIFEST API =====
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

EXPECTED_INPUT_FAMILIES = {
    "sources": (),
    "documents": ("sources",),
    "messages": ("documents",),
    "conversation_graphs": ("documents",),
    "graph_nodes": ("conversation_graphs", "documents"),
    "graph_edges": ("conversation_graphs", "documents", "graph_nodes"),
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
    actual_input_families = tuple(sorted(ref["manifest_family"] for ref in refs))
    expected_input_families = tuple(sorted(EXPECTED_INPUT_FAMILIES[family]))
    if actual_input_families != expected_input_families:
        raise ManifestValidationError(
            f"{family} manifest requires upstream families "
            f"{list(expected_input_families)}, got {list(actual_input_families)}"
        )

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

The interfaces are sufficient to establish the validator's behavior. One architectural constraint matters: `validate_mapping_tree_projection()` must not run automatically for every graph, because CICS permits general graphs with multiple roots and cycles. The corpus validator should use `validate_conversation_graph()` and `validate_graph_edges()` by default.

I need the existing manifest test fixtures before adding the corpus-level tests, so the new tests reuse the repository's established metadata and identity construction rather than introducing a second fixture convention.

```bash
sed -n '1,380p' tests/unit/test_manifest.py
```

## User

import json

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
        "manifest_version": "1",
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
    assert data.endswith(b"\n")
    assert not data.endswith(b"\n\n")
    assert data.count(b"\n") == 1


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
    assert data.count(b"\n") == 2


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
    assert manifest_hash(b'{"a":1}\n') != manifest_hash(b'{ "a": 1 }\n')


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


def lineage_metadata(family, refs):
    from cics.corpus.manifest import MANIFEST_FAMILIES

    schema_name, manifest_schema_id = MANIFEST_FAMILIES[family]
    record_schema_id = {
        "source": "cics.source_record.v1",
        "document": "cics.document_record.v1",
        "message": "cics.message_record.v1",
        "conversation_graph": "cics.conversation_graph_record.v1",
        "graph_node": "cics.graph_node_record.v1",
        "graph_edge": "cics.graph_edge_record.v1",
    }[schema_name]
    refs = sorted(
        refs,
        key=lambda ref: (
            ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]
        ),
    )
    digest = manifest_hash(b"")
    fields = {
        "manifest_schema_id": manifest_schema_id,
        "manifest_version": "1",
        "record_schema_id": record_schema_id,
        "manifest_hash": digest,
        "input_manifest_refs": refs,
        "policy_hash": "c" * 64,
    }
    return {
        "manifest_id": manifest_id(**fields),
        "manifest_schema_id": manifest_schema_id,
        "manifest_version": "1",
        "record_schema_id": record_schema_id,
        "record_count": 0,
        "manifest_hash": digest,
        "created_at_utc": "2026-11-29T12:00:00Z",
        "producer_id": "cics",
        "producer_version": "1.0.0",
        "input_manifest_refs": refs,
        "policy_hash": fields["policy_hash"],
    }


def lineage_ref(family, suffix):
    return {
        "manifest_family": family,
        "manifest_id": "mft_" + suffix * 64,
        "manifest_hash": suffix * 64,
    }


@pytest.mark.parametrize(
    ("family", "required"),
    [
        ("sources", ()),
        ("documents", ("sources",)),
        ("messages", ("documents",)),
        ("conversation_graphs", ("documents",)),
        ("graph_nodes", ("documents", "conversation_graphs")),
        ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")),
    ],
)
def test_manifest_accepts_exact_required_lineage(family, required):
    refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)]
    metadata = lineage_metadata(family, refs)
    validate_manifest(metadata, b"", family)


@pytest.mark.parametrize(
    ("family", "required"),
    [
        ("documents", ("sources",)),
        ("messages", ("documents",)),
        ("conversation_graphs", ("documents",)),
        ("graph_nodes", ("documents", "conversation_graphs")),
        ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")),
    ],
)
def test_manifest_rejects_missing_required_lineage(family, required):
    refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required[:-1])]
    metadata = lineage_metadata(family, refs)
    with pytest.raises(ManifestValidationError, match="requires upstream families"):
        validate_manifest(metadata, b"", family)


@pytest.mark.parametrize(
    ("family", "required"),
    [
        ("documents", ("sources",)),
        ("messages", ("documents",)),
        ("conversation_graphs", ("documents",)),
        ("graph_nodes", ("documents", "conversation_graphs")),
        ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")),
    ],
)
def test_manifest_rejects_unexpected_lineage(family, required):
    refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)]
    refs.append(lineage_ref("sources", "f"))
    metadata = lineage_metadata(family, refs)
    with pytest.raises(ManifestValidationError, match="requires upstream families"):
        validate_manifest(metadata, b"", family)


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
    with pytest.raises(ManifestValidationError, match="sources manifest requires upstream families"):
        validate_manifest(metadata, data, "sources")

## Assistant

We have enough to implement the next layer without changing the manifest API.

I'll keep the corpus validator independent of filesystem paths. It will accept validated manifest bundles, verify their declared lineage, then perform cross-family record checks and delegate graph integrity to the existing graph validators.

The implementation will also distinguish two conditions:
- A missing or mismatched upstream manifest is a corpus integrity failure.
- An unresolved or ambiguous graph endpoint is preserved evidence, not automatically a failure.

First, one targeted inspection: confirm the remainder of the graph tests and the package exports so the new tests follow existing conventions.

```bash id="q2v8jm"
sed -n '320,640p' tests/unit/test_graph_validation.py
printf '\n===== PACKAGE EXPORTS =====\n'
cat src/cics/corpus/__init__.py
cat src/cics/graph/__init__.py
```

## User

parent="isolated-a",
            children=["isolated-a"],
        ),
    ]

    with pytest.raises(GraphValidationError, match="not reachable"):
        validate_tree(nodes)


def test_accepts_deep_mapping_tree_without_recursion_failure() -> None:
    depth = 1200
    nodes = [
        make_node(
            f"deep-{index}",
            parent=f"deep-{index - 1}" if index > 0 else None,
            children=[f"deep-{index + 1}"] if index < depth - 1 else [],
        )
        for index in range(depth)
    ]

    validate_tree(nodes)


# Explicit graph-edge integrity


def test_accepts_resolved_graph_edge() -> None:
    nodes = [
        make_node("root"),
        make_node("child"),
    ]
    edges = [make_edge("root", "child")]

    validate_graph_edges(make_graph(), nodes, [], edges)


def test_accepts_unresolved_graph_edge_endpoint() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "missing",
            target_endpoint=make_endpoint(
                "missing",
                status="unresolved",
            ),
        )
    ]

    validate_graph_edges(make_graph(), nodes, [], edges)


def test_accepts_ambiguous_graph_edge_endpoint() -> None:
    nodes = [
        make_node("root"),
        make_node("candidate-a"),
        make_node("candidate-b"),
    ]
    edges = [
        make_edge(
            "root",
            "ambiguous-native-id",
            target_endpoint=make_endpoint(
                "ambiguous-native-id",
                status="ambiguous",
                candidates=[
                    node_id(DOCUMENT_ID, "candidate-a"),
                    node_id(DOCUMENT_ID, "candidate-b"),
                ],
            ),
        )
    ]

    validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_resolved_endpoint_referencing_missing_node() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "missing",
            target_endpoint=make_endpoint(
                "missing",
                resolved_id=node_id(DOCUMENT_ID, "missing"),
            ),
        )
    ]

    with pytest.raises(GraphValidationError, match="references missing node"):
        validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_ambiguous_endpoint_without_candidates() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "ambiguous",
            target_endpoint=make_endpoint(
                "ambiguous",
                status="ambiguous",
            ),
        )
    ]

    with pytest.raises(GraphValidationError, match="must preserve candidate"):
        validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_ambiguous_endpoint_with_missing_candidate() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "ambiguous",
            target_endpoint=make_endpoint(
                "ambiguous",
                status="ambiguous",
                candidates=[node_id(DOCUMENT_ID, "missing")],
            ),
        )
    ]

    with pytest.raises(GraphValidationError, match="missing candidate node"):
        validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_duplicate_edge_identity() -> None:
    nodes = [
        make_node("root"),
        make_node("child"),
    ]
    edge = make_edge("root", "child")

    with pytest.raises(GraphValidationError, match="Duplicate edge_id"):
        validate_graph_edges(make_graph(), nodes, [], [edge, edge])

===== PACKAGE EXPORTS =====
"""Canonical corpus and manifest operations."""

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
cat: src/cics/graph/__init__.py: No such file or directory

## Assistant

The graph tests confirm that unresolved and ambiguous endpoints are already valid, provided their evidence is structurally consistent. The corpus layer will preserve that behavior.

There is no `src/cics/graph/__init__.py`; I'll import the validators directly from `cics.graph.validation`. Before writing the corpus validator, I need the record schemas to identify the exact cross-family reference fields rather than infer them.

```bash
for f in schemas/{source,document,message,conversation_graph,graph_node,graph_edge}_record_v1.json; do
  printf '\n===== %s =====\n' "$f"
  python -c 'import json,sys; d=json.load(open(sys.argv[1])); print(json.dumps(d.get("properties", {}), indent=2))' "$f"
done
```

## User

===== schemas/source_record_v1.json =====
{
  "schema_id": {
    "const": "cics.source_record.v1"
  },
  "schema_version": {
    "const": 1
  },
  "source_id": {
    "type": "string",
    "pattern": "^src_[a-f0-9]{64}$"
  },
  "source_format": {
    "type": "string",
    "minLength": 1
  },
  "content_hash": {
    "type": "string",
    "pattern": "^[a-f0-9]{64}$"
  },
  "byte_length": {
    "type": "integer",
    "minimum": 0
  },
  "media_type": {
    "type": "string",
    "minLength": 1
  },
  "observed_name": {
    "type": "string",
    "minLength": 1
  },
  "created_at_source": {
    "type": "string",
    "format": "date-time"
  },
  "registration_notes": {
    "type": "string"
  }
}

===== schemas/document_record_v1.json =====
{
  "schema_id": {
    "const": "cics.document_record.v1"
  },
  "schema_version": {
    "const": 1
  },
  "document_id": {
    "type": "string",
    "pattern": "^doc_[a-f0-9]{64}$"
  },
  "source_id": {
    "type": "string",
    "pattern": "^src_[a-f0-9]{64}$"
  },
  "document_type": {
    "type": "string",
    "minLength": 1
  },
  "parser_id": {
    "type": "string",
    "minLength": 1
  },
  "parser_version": {
    "type": "string",
    "minLength": 1
  },
  "source_locator": {
    "type": "object",
    "required": [
      "locator_type",
      "value"
    ],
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
  "native_document_id": {
    "type": "string",
    "minLength": 1
  },
  "title": {
    "type": "string"
  },
  "created_at": {
    "type": "string",
    "format": "date-time"
  },
  "updated_at": {
    "type": "string",
    "format": "date-time"
  },
  "content_hash": {
    "type": "string",
    "pattern": "^[a-f0-9]{64}$"
  },
  "metadata": {
    "type": "object",
    "additionalProperties": true
  }
}

===== schemas/message_record_v1.json =====
{
  "schema_id": {
    "const": "cics.message_record.v1"
  },
  "schema_version": {
    "const": 1
  },
  "message_id": {
    "type": "string",
    "pattern": "^msg_[a-f0-9]{64}$"
  },
  "document_id": {
    "type": "string",
    "pattern": "^doc_[a-f0-9]{64}$"
  },
  "source_order": {
    "type": "integer",
    "minimum": 0
  },
  "role": {
    "type": "string",
    "minLength": 1
  },
  "content": {
    "type": "string"
  },
  "content_hash": {
    "type": "string",
    "pattern": "^[a-f0-9]{64}$"
  },
  "source_locator": {
    "type": "object",
    "required": [
      "locator_type",
      "value"
    ],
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
  "native_message_id": {
    "type": "string",
    "minLength": 1
  },
  "created_at": {
    "type": "string",
    "format": "date-time"
  },
  "author_name": {
    "type": "string"
  },
  "content_type": {
    "type": "string",
    "minLength": 1
  },
  "parent_message_id": {
    "type": [
      "string",
      "null"
    ],
    "pattern": "^msg_[a-f0-9]{64}$"
  },
  "branch_id": {
    "type": [
      "string",
      "null"
    ]
  },
  "metadata": {
    "type": "object",
    "additionalProperties": true
  }
}

===== schemas/conversation_graph_record_v1.json =====
{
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
    "type": [
      "string",
      "null"
    ],
    "pattern": "^node_[a-f0-9]{64}$"
  },
  "source_locator": {
    "type": "object",
    "required": [
      "locator_type",
      "value"
    ],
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
}

===== schemas/graph_node_record_v1.json =====
{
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
    "type": [
      "string",
      "null"
    ],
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
    "type": [
      "string",
      "null"
    ],
    "pattern": "^msg_[a-f0-9]{64}$"
  },
  "source_locator": {
    "type": "object",
    "required": [
      "locator_type",
      "value"
    ],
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
}

===== schemas/graph_edge_record_v1.json =====
{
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
    "required": [
      "locator_type",
      "value"
    ],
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
}

## Assistant

The schemas establish the cross-family keys:

- Documents reference sources through `source_id`.
- Messages, conversation graphs, graph nodes, and graph edges reference documents through `document_id`.
- Graph nodes reference messages through `message_id`.
- Messages can also reference parent messages through `parent_message_id`.

I'll implement `validate_corpus()` around six supplied `(metadata, JSONL bytes)` bundles. It will require all six families, verify exact upstream manifest identity/hash references, enforce record-level references, and run graph validation per document. It will not impose mapping-tree topology.Run this single command from the repository root. It creates `src/cics/corpus/validation.py` and exports the public API from `cics.corpus`.

```bash
cat > src/cics/corpus/validation.py <<'PY'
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

    for message in records_by_family["messages"]:
        parent_id = message.get("parent_message_id")
        if parent_id is None:
            continue
        parent = messages.get(parent_id)
        if parent is None:
            errors.append(
                f"Message {message['message_id']!r} references "
                f"missing parent message {parent_id!r}"
            )
        elif parent["document_id"] != message["document_id"]:
            errors.append(
                f"Message {message['message_id']!r} references parent "
                f"message {parent_id!r} from another document"
            )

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
PY

python - <<'PY'
from pathlib import Path

path = Path("src/cics/corpus/__init__.py")
text = path.read_text(encoding="utf-8")

if "from .validation import" not in text:
    text += (
        "\nfrom .validation import CorpusValidationError, validate_corpus\n"
    )

if '"CorpusValidationError"' not in text:
    text = text.replace(
        '    "validate_manifest",\n',
        '    "validate_manifest",\n'
        '    "CorpusValidationError",\n'
        '    "validate_corpus",\n',
    )

path.write_text(text, encoding="utf-8")
PY
```

This establishes the initial API and implementation. Next, run the focused tests and inspect any failures before adding corpus-level test coverage.

## User

path.write_text(text, encoding="utf-8") \
PY \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;&#x20;

outputs nothing

## Assistant

No output is expected. Both Python scripts are silent on success; the absence of an error suggests the file writes completed.

Run this one verification command:

```bash
python -m py_compile src/cics/corpus/validation.py src/cics/corpus/__init__.py && ./.venv/bin/pytest -q tests/unit/test_manifest.py tests/unit/test_graph_validation.py
```

This checks syntax and confirms the existing manifest and graph tests still pass.

## User

.........................................................                                                                                            [100%] \
**57 passed** in 0.85s\
&#x20;\
&#x20;

## Assistant

The new module compiles, and all 57 existing manifest and graph tests pass. The next step is adding dedicated corpus tests, especially for upstream identity/hash mismatches and cross-family references.

First, inspect the required fields for each record schema so the test fixtures satisfy the actual contracts:

```bash
python - <<'PY'
import json
from pathlib import Path

for path in sorted(Path("schemas").glob("*_record_v1.json")):
    schema = json.loads(path.read_text(encoding="utf-8"))
    print(f"{path.name}: {schema.get('required', [])}")
PY
```

## User

import json
from pathlib import Path

for path in sorted(Path("schemas").glob("*_record_v1.json")):
    schema = json.loads(path.read_text(encoding="utf-8"))
    print(f"{path.name}: {schema.get('required', [])}")
PY
chunk_record_v1.json: ['schema_id', 'schema_version', 'chunk_id', 'document_id', 'chunk_ordinal', 'source_spans', 'content', 'content_hash', 'chunker_id', 'chunker_version', 'chunk_policy_hash']
conversation_graph_record_v1.json: ['schema_id', 'schema_version', 'document_id', 'current_node_id', 'source_locator', 'parser_id', 'parser_version']
document_record_v1.json: ['schema_id', 'schema_version', 'document_id', 'source_id', 'document_type', 'parser_id', 'parser_version', 'source_locator']
embedding_manifest_record_v1.json: ['schema_id', 'schema_version', 'embedding_build_id', 'row_index', 'chunk_id', 'vector_dimension', 'vector_dtype', 'model_id', 'embedding_policy_hash']
graph_edge_record_v1.json: ['schema_id', 'schema_version', 'edge_id', 'document_id', 'relationship_type', 'source_endpoint', 'target_endpoint', 'edge_ordinal', 'source_locator', 'parser_id', 'parser_version']
graph_node_record_v1.json: ['schema_id', 'schema_version', 'node_id', 'document_id', 'native_node_id', 'parent_node_id', 'child_node_ids', 'message_id', 'source_locator', 'parser_id', 'parser_version']
message_record_v1.json: ['schema_id', 'schema_version', 'message_id', 'document_id', 'source_order', 'role', 'content', 'content_hash', 'source_locator', 'parser_id', 'parser_version']
source_record_v1.json: ['schema_id', 'schema_version', 'source_id', 'source_format', 'content_hash', 'byte_length']

## Assistant

The required-field inventory confirms that the six intake schemas are distinct from the chunk and embedding schemas. Those downstream schemas remain outside this validation layer.

One detail to verify before building fixtures is the exact graph-edge endpoint contract:

```bash id="a6m2nv"
python - <<'PY'
import json
from pathlib import Path

schema = json.loads(Path("schemas/graph_edge_record_v1.json").read_text())
print(json.dumps(schema["$defs"]["endpoint"], indent=2))
PY
```

## User

import json
from pathlib import Path

schema = json.loads(Path("schemas/graph_edge_record_v1.json").read_text())
print(json.dumps(schema["$defs"]["endpoint"], indent=2))
PY
{
  "type": "object",
  "properties": {
    "native_node_id": {
      "type": "string",
      "minLength": 1
    },
    "node_id": {
      "type": [
        "string",
        "null"
      ],
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "resolution_status": {
      "type": "string",
      "enum": [
        "resolved",
        "unresolved",
        "ambiguous"
      ]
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

## Assistant

The endpoint schema matches the graph validator's expectations: all four fields are required, and unresolved/ambiguous states retain candidate evidence.

Next, I'll add corpus tests using the existing identity helpers. First, confirm the available identity function signatures so the fixtures generate canonical IDs:

```bash id="b8v3cx"
grep -n -A35 -E '^def (source_id|document_id|message_id|node_id|edge_id|manifest_id)' src/cics/provenance/identity.py
```

## User

33:**def source_id**(source_format: str, exact_source_bytes: bytes) -> str: \
34-    if not source_format.strip(): \
35-        raise ValueError("source_format must be non-empty") \
36-    return \_hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes) \
37- \
38- \
39:**def document_id**\_from_native( \
40-    source_format: str, \
41-    native_object_type: str, \
42-    native_document_id: str, \
43-) -> str: \
44-    parts = (source_format, native_object_type, native_document_id) \
45-    if any(not part.strip() for part in parts): \
46-        raise ValueError("Native document identity fields must be non-empty") \
47-    payload = b"\0".join(part.encode("utf-8") for part in parts) \
48-    return \_hash_id("doc", payload) \
49- \
50- \
51:**def document_id**\_from_fingerprint( \
52-    source_format: str, \
53-    canonicalization_version: str, \
54-    canonical_document: Mapping[str, Any] | Sequence[Any], \
55-) -> str: \
56-    if not source_format.strip() or not canonicalization_version.strip(): \
57-        raise ValueError("source_format and canonicalization_version must be non-empty") \
58-    payload = ( \
59-        source_format.encode("utf-8") \
60-        + b"\0" \
61-        + canonicalization_version.encode("utf-8") \
62-        + b"\0" \
63-        + canonical_json_bytes(canonical_document) \
64-    ) \
65-    return \_hash_id("doc", payload) \
66- \
67:**def node_id**(document_id: str, native_node_id: str) -> str: \
68-    """Return a deterministic identity for a graph node within a document.""" \
69-    validate_hash_id(document_id, expected_prefix="doc") \
70- \
71-    if not isinstance(native_node_id, str) or not native_node_id.strip(): \
72-        raise ValueError("native_node_id must be a non-empty string") \
73- \
74-    payload = ( \
75-        document_id.encode("ascii") \
76-        + b"\0" \
77-        + native_node_id.encode("utf-8") \
78-    ) \
79-    return \_hash_id("node", payload) \
80- \
81- \
82- \
83:**def edge_id**( \
84-    document_id: str, \
85-    \*, \
86-    relationship_type: str, \
87-    source_native_node_id: str, \
88-    target_native_node_id: str, \
89-    source_locator: Mapping[str, Any], \
90-    edge_ordinal: int, \
91-    native_edge_id: str | None = None, \
92-) -> str: \
93-    """Return a deterministic, document-scoped identity for a graph edge.""" \
94-    validate_hash_id(document_id, expected_prefix="doc") \
95-    required = { \
96-        "relationship_type": relationship_type, \
97-        "source_native_node_id": source_native_node_id, \
98-        "target_native_node_id": target_native_node_id, \
99-    } \
100-    for name, value in required.items(): \
101-        if not isinstance(value, str) or not value.strip(): \
102-            raise ValueError(f"{name} must be a non-empty string") \
103-    if not isinstance(source_locator, Mapping) or not source_locator: \
104-        raise ValueError("source_locator must be a non-empty mapping") \
105-    if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0: \
106-        raise ValueError("edge_ordinal must be a non-negative integer") \
107- \
108-    if native_edge_id is not None: \
109-        if not isinstance(native_edge_id, str) or not native_edge_id.strip(): \
110-            raise ValueError("native_edge_id must be a non-empty string when provided") \
111-        projection = {"native_edge_id": native_edge_id} \
112-    else: \
113-        projection = { \
114-            "relationship_type": relationship_type, \
115-            "source_native_node_id": source_native_node_id, \
116-            "target_native_node_id": target_native_node_id, \
117-            "source_locator": dict(source_locator), \
118-        } \
\-- \
124:**def message_id**(document_id: str, native_or_deterministic_locator: str) -> str: \
125-    validate_hash_id(document_id, expected_prefix="doc") \
126-    if not native_or_deterministic_locator.strip(): \
127-        raise ValueError("message locator must be non-empty") \
128-    payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
129-    return \_hash_id("msg", payload) \
130- \
131- \
132-def chunk_id( \
133-    \*, \
134-    document_id: str, \
135-    source_spans: Sequence[Mapping[str, Any]], \
136-    content_hash: str, \
137-    chunker_id: str, \
138-    chunker_version: str, \
139-    chunk_policy_hash: str, \
140-) -> str: \
141-    validate_hash_id(document_id, expected_prefix="doc") \
142-    if not source_spans: \
143-        raise ValueError("source_spans must be non-empty") \
144-    for value, name in ( \
145-        (content_hash, "content_hash"), \
146-        (chunker_id, "chunker_id"), \
147-        (chunker_version, "chunker_version"), \
148-        (chunk_policy_hash, "chunk_policy_hash"), \
149-    ): \
150-        if not value.strip(): \
151-            raise ValueError(f"{name} must be non-empty") \
152- \
153-    projection = { \
154-        "document_id": document_id, \
155-        "source_spans": list(source_spans), \
156-        "content_hash": content_hash, \
157-        "chunker_id": chunker_id, \
158-        "chunker_version": chunker_version, \
159-        "chunk_policy_hash": chunk_policy_hash, \
\-- \
206:**def manifest_id**( \
207-    \*, \
208-    manifest_schema_id: str, \
209-    manifest_version: str, \
210-    record_schema_id: str, \
211-    manifest_hash: str, \
212-    input_manifest_refs: Sequence[Mapping[str, Any]], \
213-    policy_hash: str, \
214-) -> str: \
215-    """Return a deterministic identity for a canonical intake manifest.""" \
216-    for name, value in ( \
217-        ("manifest_schema_id", manifest_schema_id), \
218-        ("manifest_version", manifest_version), \
219-        ("record_schema_id", record_schema_id), \
220-    ): \
221-        if not isinstance(value, str) or not value.strip(): \
222-            raise ValueError(f"{name} must be a non-empty string") \
223- \
224-    \_validate_raw_hash(manifest_hash, field="manifest_hash") \
225-    \_validate_raw_hash(policy_hash, field="policy_hash") \
226- \
227-    if isinstance(input_manifest_refs, (str, bytes)) or not isinstance( \
228-        input_manifest_refs, Sequence \
229-    ): \
230-        raise ValueError("input_manifest_refs must be a sequence of references") \
231- \
232-    normalized_refs = [] \
233-    required_fields = {"manifest_family", "manifest_id", "manifest_hash"} \
234- \
235-    for index, reference in enumerate(input_manifest_refs): \
236-        if not isinstance(reference, Mapping): \
237-            raise ValueError(f"input_manifest_refs[{index}] must be a mapping") \
238-        if set(reference) != required_fields: \
239-            raise ValueError( \
240-                f"input_manifest_refs[{index}] must contain exactly " \
241-                "manifest_family, manifest_id, and manifest_hash"\
&#x20;\
&#x20;

## Assistant

The identity functions provide deterministic IDs for every required record type. We can now build fixtures without hardcoded placeholder identities.

Add the following corpus validation tests. This creates a new test file without modifying the existing tests.

```bash
cat > tests/unit/test_corpus_validation.py <<'PY'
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
        refs = [
            {
                "manifest_family": upstream,
                "manifest_id": manifests[upstream][0]["manifest_id"],
                "manifest_hash": manifests[upstream][0]["manifest_hash"],
            }
            for upstream in upstream_families
        ]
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
    records = [
        {
            **record,
            "source_id": "src_" + "f" * 64,
        }
        for record in __import__("json").loads(line)
        for line in data.decode().splitlines()
    ]
    from cics.corpus import serialize_manifest_records
    new_data = serialize_manifest_records(records, "documents")
    from cics.corpus import manifest_hash
    digest = manifest_hash(new_data)
    metadata = dict(metadata)
    metadata["manifest_hash"] = digest
    metadata["record_count"] = len(records)
    metadata["manifest_id"] = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version=metadata["manifest_version"],
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=digest,
        input_manifest_refs=metadata["input_manifest_refs"],
        policy_hash=metadata["policy_hash"],
    )
    manifests["documents"] = (metadata, new_data)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("references missing source" in error for error in exc.errors)
    else:
        raise AssertionError("Expected missing source failure")


def test_accepts_unresolved_graph_endpoint_and_preserves_evidence():
    manifests = build_corpus(unresolved_edge=True)
    validate_corpus(manifests)
    import json
    edge = json.loads(manifests["graph_edges"][1].decode().splitlines()[0])
    assert edge["target_endpoint"]["resolution_status"] == "unresolved"
    assert edge["target_endpoint"]["native_node_id"] == "missing"
PY
```

Then run the new tests:

```bash
./.venv/bin/pytest -q tests/unit/test_corpus_validation.py
```
