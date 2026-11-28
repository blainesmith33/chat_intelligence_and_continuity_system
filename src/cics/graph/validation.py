
"""Referential-integrity validation for canonical conversation graphs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cics.provenance.identity import node_id as make_node_id
from cics.provenance.identity import validate_hash_id


class GraphValidationError(ValueError):
    """Raised when a conversation graph violates integrity constraints."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = tuple(errors)
        details = "\n".join(f"- {error}" for error in errors)
        super().__init__(f"Conversation graph validation failed:\n{details}")


def validate_conversation_graph(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate graph topology and document-scoped references.

    Record shape and field types are expected to have been validated against
    their JSON Schemas before this function is called.

    Raises:
        GraphValidationError: If one or more graph integrity constraints fail.
    """
    errors: list[str] = []

    document_id = graph_record.get("document_id")
    try:
        validate_hash_id(document_id, expected_prefix="doc")
    except (TypeError, ValueError):
        errors.append(f"Graph has an invalid document_id: {document_id!r}")

    nodes = list(node_records)
    messages = list(message_records)

    if errors:
        raise GraphValidationError(errors)

    node_by_id: dict[str, Mapping[str, Any]] = {}
    native_node_ids: set[str] = set()

    for index, node in enumerate(nodes):
        node_identifier = node.get("node_id")
        native_identifier = node.get("native_node_id")
        node_document_id = node.get("document_id")

        if node_document_id != document_id:
            errors.append(
                f"Node {node_identifier!r} belongs to document "
                f"{node_document_id!r}, expected {document_id!r}"
            )

        try:
            expected_node_id = make_node_id(document_id, native_identifier)
            if node_identifier != expected_node_id:
                errors.append(
                    f"Node {node_identifier!r} does not match the canonical "
                    f"identity for native node {native_identifier!r}"
                )
        except (TypeError, ValueError):
            errors.append(
                f"Node at index {index} has an invalid native_node_id: "
                f"{native_identifier!r}"
            )

        if node_identifier in node_by_id:
            errors.append(f"Duplicate node_id: {node_identifier!r}")
        else:
            node_by_id[node_identifier] = node

        if native_identifier in native_node_ids:
            errors.append(
                f"Duplicate native_node_id: {native_identifier!r}"
            )
        else:
            native_node_ids.add(native_identifier)

    message_by_id: dict[str, Mapping[str, Any]] = {}

    for index, message in enumerate(messages):
        message_identifier = message.get("message_id")
        message_document_id = message.get("document_id")

        if message_document_id != document_id:
            errors.append(
                f"Message {message_identifier!r} belongs to document "
                f"{message_document_id!r}, expected {document_id!r}"
            )

        if message_identifier in message_by_id:
            errors.append(
                f"Duplicate message_id: {message_identifier!r}"
            )
        else:
            message_by_id[message_identifier] = message

    if not nodes:
        if graph_record.get("current_node_id") is not None:
            errors.append(
                "An empty graph cannot have a current_node_id"
            )
        if errors:
            raise GraphValidationError(errors)
        return

    roots: list[str] = []
    referenced_message_ids: set[str] = set()

    for node_identifier, node in node_by_id.items():
        parent_id = node.get("parent_node_id")
        child_ids = node.get("child_node_ids", [])
        message_identifier = node.get("message_id")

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

        if message_identifier is not None:
            message = message_by_id.get(message_identifier)
            if message is None:
                errors.append(
                    f"Node {node_identifier!r} references missing message "
                    f"{message_identifier!r}"
                )
            elif message_identifier in referenced_message_ids:
                errors.append(
                    f"Message {message_identifier!r} is referenced by "
                    "multiple graph nodes"
                )
            else:
                referenced_message_ids.add(message_identifier)

    if len(roots) != 1:
        errors.append(
            f"A non-empty conversation graph must have exactly one root; "
            f"found {len(roots)}"
        )

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is not None and current_node_id not in node_by_id:
        errors.append(
            f"Graph current_node_id references missing node "
            f"{current_node_id!r}"
        )

    # Traverse from the root iteratively to avoid recursion limits.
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
                "Nodes are not reachable from the graph root: "
                + ", ".join(sorted(unreachable))
            )


    if errors:
        raise GraphValidationError(errors)
