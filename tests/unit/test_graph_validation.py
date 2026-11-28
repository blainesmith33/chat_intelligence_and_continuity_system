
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
