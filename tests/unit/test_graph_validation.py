
import pytest

from cics.graph.validation import (
    GraphValidationError,
    validate_conversation_graph,
)
from cics.provenance.identity import node_id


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


def validate(nodes: list[dict], messages: list[dict] | None = None,
             current: str | None = None) -> None:
    validate_conversation_graph(
        make_graph(current),
        nodes,
        messages or [],
    )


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


def test_rejects_missing_parent() -> None:
    node = make_node("child", parent="missing")

    with pytest.raises(GraphValidationError, match="missing parent"):
        validate([node])


def test_rejects_missing_child() -> None:
    node = make_node("root", children=["missing"])

    with pytest.raises(GraphValidationError, match="missing child"):
        validate([node])


def test_rejects_nonreciprocal_parent_child_relationship() -> None:
    nodes = [
        make_node("root"),
        make_node("child", parent="root"),
    ]

    with pytest.raises(GraphValidationError, match="does not list node"):
        validate(nodes)


def test_rejects_multiple_roots() -> None:
    nodes = [
        make_node("root-a"),
        make_node("root-b"),
    ]

    with pytest.raises(GraphValidationError, match="exactly one root"):
        validate(nodes)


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


def test_rejects_self_parent_and_self_child() -> None:
    node = make_node("root")
    node["parent_node_id"] = node["node_id"]
    node["child_node_ids"] = [node["node_id"]]

    with pytest.raises(GraphValidationError):
        validate([node])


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
        validate(nodes)


def test_accepts_empty_graph_without_current_node() -> None:
    validate([])


def test_rejects_empty_graph_with_current_node() -> None:
    with pytest.raises(GraphValidationError, match="empty graph"):
        validate([], current="missing")


def test_accepts_deep_graph_without_recursion_failure() -> None:
    depth = 1200
    nodes = [
        make_node(
            f"deep-{index}",
            parent=f"deep-{index - 1}" if index > 0 else None,
            children=[f"deep-{index + 1}"] if index < depth - 1 else [],
        )
        for index in range(depth)
    ]

    validate(nodes)

def test_rejects_message_referenced_by_multiple_nodes() -> None:
    message_id = "msg_" + "f" * 64
    nodes = [
        make_node("root", children=["child"], message=message_id),
        make_node("child", parent="root", message=message_id),
    ]

    with pytest.raises(
        GraphValidationError,
        match="referenced by multiple graph nodes",
    ):
        validate(nodes, [make_message(message_id)])