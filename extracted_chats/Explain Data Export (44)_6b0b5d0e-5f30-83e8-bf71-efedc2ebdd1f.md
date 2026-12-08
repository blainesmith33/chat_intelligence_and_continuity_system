# Explain Data Export (44)

- Conversation ID: `6b0b5d0e-5f30-83e8-bf71-efedc2ebdd1f`
- Exported: 2026-12-08T22:01:56.457Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The existing interfaces are sufficient for the ingestion design. Three important decisions are now grounded in the implementation:

- **Source identity:** `source_id()` binds the exact raw export bytes to the source format.
- **Document identity:** `document_id_from_native()` can bind each conversation to its native `conversation_id`, independent of its filename or storage location.
- **Message identity:** `message_id()` can bind each native message ID to its document.

The strict configuration loader also confirms that parser and normalization policy should not be hidden in deployment paths or machine-specific settings.

One architectural point needs care: `message_record_v1` has a string `content` field, but its extensible `metadata` can preserve the original structured content and export metadata. That lets us retain source fidelity without changing the canonical schema. We should explicitly version the text-projection policy.

### Next step: establish graph validation interfaces

Before implementing ingestion, I want to connect the parser to the graph validator already in CICS rather than duplicate its integrity checks.

Run:

```bash
cat src/cics/graph/validation.py
```

After that, we can define the parser module and its tests together, then implement source, document, message, and graph records as one controlled ingestion milestone. No chunking or embedding yet.

## User

"""Referential-integrity validation for canonical conversation graphs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cics.provenance.identity import edge_id as make_edge_id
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
    """Validate graph envelope, document-scoped identities, and references.

    This validates the general graph model. It deliberately does not impose
    tree topology: multiple roots, cycles, and non-tree relationships are
    valid in a general conversation graph.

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

    for message in messages:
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

    referenced_message_ids: set[str] = set()

    for node_identifier, node in node_by_id.items():
        message_identifier = node.get("message_id")

        if message_identifier is None:
            continue

        if message_identifier not in message_by_id:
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

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is not None and current_node_id not in node_by_id:
        errors.append(
            f"Graph current_node_id references missing node "
            f"{current_node_id!r}"
        )

    if not nodes and current_node_id is not None:
        errors.append("An empty graph cannot have a current_node_id")

    if errors:
        raise GraphValidationError(errors)


def validate_graph_edges(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
    edge_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate explicit graph-edge identities and endpoint references.

    Resolved endpoints must reference nodes in the same document.
    Unresolved endpoints are valid and preserve their observed native IDs.
    Ambiguous endpoints are valid and preserve their candidate node IDs.

    This function does not impose tree topology or require endpoints to
    resolve successfully.

    Record shape and field types are expected to have been validated against
    their JSON Schemas before this function is called.
    """
    nodes = list(node_records)
    edges = list(edge_records)

    validate_conversation_graph(graph_record, nodes, message_records)

    document_id = graph_record["document_id"]
    node_by_id = {
        node["node_id"]: node
        for node in nodes
    }

    errors: list[str] = []
    seen_edge_ids: set[str] = set()

    for index, edge in enumerate(edges):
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

## Assistant

The graph validator is suitable for the parser integration. It already provides the two validation levels we need:

1. `validate_conversation_graph()` — document-scoped node/message identity and referential integrity.
2. `validate_mapping_tree_projection()` — strict parent/child reciprocity, single-root, reachability, and cycle validation.
3. `validate_graph_edges()` — explicit relationship identity and resolved, unresolved, or ambiguous endpoint validation.

For the exported ChatGPT `mapping` structure, we should invoke both general graph validation and tree-projection validation. We should not assume every future source format has tree topology; that distinction belongs in the parser's source-format contract.

**One issue to resolve before writing the parser:** the earlier corpus profiles disagreed about message-node counts. The focused profile found 2,963 nodes with a `message` key, but only 2,945 dictionary-valued messages. We need to distinguish missing, null, dictionary, and unexpected values so structural nodes are represented correctly.

Run this read-only command from the repository root:

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

counts = Counter()
examples = {}

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))

    for native_id, node in data["mapping"].items():
        if not isinstance(node, dict):
            state = f"node:{type(node).__name__}"
        elif "message" not in node:
            state = "message-key-absent"
        elif isinstance(node["message"], dict):
            state = "message-dict"
        elif node["message"] is None:
            state = "message-null"
        else:
            state = f"message-other:{type(node['message']).__name__}"

        counts[state] += 1
        examples.setdefault(state, (path.name, native_id))

print("MAPPING MESSAGE STATES")
for state, count in sorted(counts.items()):
    print(f"{state}: {count}")
    print(f"  example: {examples[state]}")

print("TOTAL:", sum(counts.values()))
PY
```

This is the last corpus-shape clarification needed before defining the parser's node classification and preservation rules.

## User

import json
from collections import Counter
from pathlib import Path

counts = Counter()
examples = {}

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))

    for native_id, node in data["mapping"].items():
        if not isinstance(node, dict):
            state = f"node:{type(node).__name__}"
        elif "message" not in node:
            state = "message-key-absent"
        elif isinstance(node["message"], dict):
            state = "message-dict"
        elif node["message"] is None:
            state = "message-null"
        else:
            state = f"message-other:{type(node['message']).__name__}"

        counts[state] += 1
        examples.setdefault(state, (path.name, native_id))

print("MAPPING MESSAGE STATES")
for state, count in sorted(counts.items()):
    print(f"{state}: {count}")
    print(f"  example: {examples[state]}")

print("TOTAL:", sum(counts.values()))
PY
MAPPING MESSAGE STATES
message-dict: 2945
  example: ('CICS - IMP - Execution _ Debug _ “Do the Work”_69b21333-ddec-832e-b489-1650953c426b.raw.json', '00206a63-edc9-488e-b10b-5985e0df8793')
message-key-absent: 10
  example: ('CICS Index Continuation_69b2470e-8fdc-832e-800f-c0f8c7130db8.raw.json', 'paginated-root:69b2470e-8fdc-832e-800f-c0f8c7130db8')
message-null: 18
  example: ('CICS - IMP - Execution _ Debug _ “Do the Work”_69b21333-ddec-832e-b489-1650953c426b.raw.json', 'client-created-root')
TOTAL: 2973

## Assistant

The discrepancy is resolved. The corpus contains exactly **2,973 mapping nodes**:

| Classification | Count | Treatment |
|---|---:|---|
| Dictionary-valued message | 2,945 | Emit a canonical message record and corresponding graph node |
| Missing `message` key | 10 | Emit structural graph node only |
| Explicit null `message` | 18 | Emit structural graph node only |
| **Total** | **2,973** | Preserve every node |

This distinction matters: an absent message and an explicit null message are different source states. We should preserve that distinction in node metadata rather than normalize both away.

### Ingestion design is now sufficiently grounded

The first parser milestone should produce:

1. One source record for each raw export.
2. One document record per conversation.
3. Message records for all 2,945 dictionary-valued messages.
4. One graph envelope per conversation.
5. Graph node records for all 2,973 nodes.
6. Explicit graph edge records for every native parent/child relationship.
7. Validation against all applicable JSON schemas, followed by graph and tree-projection validation.

No chunking, embedding, or vector-store operations are part of this milestone.

### Next: inspect the current schema test conventions

Run:

```bash
cat tests/unit/test_schemas.py
```

I want the parser tests to follow the existing test conventions and exercise the actual canonical schemas—not create a second, weaker validation framework.

## User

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

## Assistant

The test conventions are straightforward: schema fixtures are plain dictionaries, validation uses `Draft202012Validator`, and invalid records are tested with `pytest.raises(ValidationError)`.

There is one important architectural distinction before implementation:

**The parser should not write manifests directly.** It should first produce validated in-memory records. A separate manifest layer can then enforce canonical field ordering, record ordering, exact-byte hashing, and atomic output. This keeps parsing independent from persistence and makes deterministic behavior testable.

### Proposed first implementation boundary

| Component | Responsibility |
|---|---|
| `cics/ingestion/chatgpt_export.py` | Parse raw export JSON and construct canonical records |
| `cics/ingestion/normalization.py` | Versioned content projection and metadata preservation |
| `cics/ingestion/validation.py` | Apply JSON schemas and graph integrity validators |
| `tests/unit/test_chatgpt_export.py` | Synthetic fixtures and corpus-level parser tests |

Before creating those modules, I want to verify one detail about the native conversation identifier. It determines whether we can use stable native document identity or need a fingerprint fallback.

Run this read-only command:

```bash
python - <<'PY'
import json
from pathlib import Path

for path in sorted(Path("extracted_chats").glob("*.raw.json"))[:5]:
    data = json.loads(path.read_text(encoding="utf-8"))
    print({
        "file": path.name,
        "conversation_id": data.get("conversation_id"),
        "title": data.get("title"),
        "mapping_nodes": len(data.get("mapping", {})),
        "current_node": data.get("current_node"),
    })
PY
```

If `conversation_id` is consistently present and valid, we can use `document_id_from_native()` without relying on filenames, titles, or export ordering.

## User

{'file': 'CICS - IMP - Execution _ Debug _ “Do the Work”_69b21333-ddec-832e-b489-1650953c426b.raw.json', 'conversation_id': '69b21333-ddec-832e-b489-1650953c426b', 'title': 'CICS - IMP - Execution / Debug / “Do the Work”', 'mapping_nodes': 51, 'current_node': '41973ce5-fb60-465d-85e2-724fbe5ade47'}
{'file': 'CICS Coding Corpus Expansion_69bcc699-89e0-83e8-9fcc-6e6995bdeb8c.raw.json', 'conversation_id': '69bcc699-89e0-83e8-9fcc-6e6995bdeb8c', 'title': 'CICS Coding Corpus Expansion', 'mapping_nodes': 120, 'current_node': 'f017717d-0b47-4996-a669-1a07bea34138'}
{'file': 'CICS Index Continuation_69b2470e-8fdc-832e-800f-c0f8c7130db8.raw.json', 'conversation_id': '69b2470e-8fdc-832e-800f-c0f8c7130db8', 'title': 'CICS Index Continuation', 'mapping_nodes': 24, 'current_node': 'fbe3ad4e-3fc7-4b4a-9c2d-c9fde342a438'}
{'file': 'CICS Phase 1 Setup_69bb51e9-ac90-832c-871a-447459aa89d6.raw.json', 'conversation_id': '69bb51e9-ac90-832c-871a-447459aa89d6', 'title': 'CICS Phase 1 Setup', 'mapping_nodes': 187, 'current_node': '4dbb873d-4e74-4e24-8eb4-bfb62c1ae190'}
{'file': 'CICS Project Index_69b0bb5b-6c78-832c-b272-8d3e77bdc5c1.raw.json', 'conversation_id': '69b0bb5b-6c78-832c-b272-8d3e77bdc5c1', 'title': 'CICS Project Index', 'mapping_nodes': 14, 'current_node': 'c5c42a6a-6d96-41cd-8deb-58d8be542186'}

## Assistant

Native conversation identity is confirmed in the inspected exports. We can use:

```python
document_id_from_native(
    "chatgpt_export",
    "conversation",
    conversation_id,
)
```

That makes document identity independent of filenames, titles, directory layout, and export ordering. The title remains descriptive metadata, not identity.

The ingestion design is now ready to implement. One additional safeguard: source identity must be calculated from the exact bytes of each raw export, while document identity remains stable if the same conversation is exported again with different serialization or metadata.

Before coding, we need to verify that the native mappings satisfy the tree assumptions already enforced by `validate_mapping_tree_projection()`. The earlier profile established that references resolve, but did not establish that every one of the 28 conversations has exactly one root and fully reciprocal parent/child relationships.

Run this read-only corpus audit:

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

totals = Counter()
issues = []

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    mapping = data["mapping"]
    roots = []
    parent_counts = Counter()

    for native_id, node in mapping.items():
        parent = node.get("parent")
        children = node.get("children", [])

        if parent in (None, ""):
            roots.append(native_id)
        elif parent not in mapping:
            issues.append((path.name, "missing_parent", native_id, parent))
        elif native_id not in mapping[parent].get("children", []):
            issues.append((path.name, "nonreciprocal_parent", native_id, parent))

        for index, child in enumerate(children):
            parent_counts[child] += 1
            if child not in mapping:
                issues.append((path.name, "missing_child", native_id, child))
            elif mapping[child].get("parent") != native_id:
                issues.append((path.name, "nonreciprocal_child", native_id, child))

    totals["conversations"] += 1
    totals["nodes"] += len(mapping)
    totals["roots"] += len(roots)
    totals["non_single_root_conversations"] += len(roots) != 1
    totals["nodes_with_multiple_parents"] += sum(
        count > 1 for count in parent_counts.values()
    )

print("TOTALS")
for key, value in totals.items():
    print(f"{key}: {value}")

print("ISSUES:", len(issues))
for issue in issues[:30]:
    print(issue)
PY
```

If this confirms a single-root reciprocal tree across the corpus, the parser can use the existing strict tree validator without special-case topology handling. If not, we preserve the native graph and report the exceptions rather than silently repairing them.

## User

import json
from collections import Counter
from pathlib import Path

totals = Counter()
issues = []

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    mapping = data["mapping"]
    roots = []
    parent_counts = Counter()

    for native_id, node in mapping.items():
        parent = node.get("parent")
        children = node.get("children", [])

        if parent in (None, ""):
            roots.append(native_id)
        elif parent not in mapping:
            issues.append((path.name, "missing_parent", native_id, parent))
        elif native_id not in mapping[parent].get("children", []):
            issues.append((path.name, "nonreciprocal_parent", native_id, parent))

        for index, child in enumerate(children):
            parent_counts[child] += 1
            if child not in mapping:
                issues.append((path.name, "missing_child", native_id, child))
            elif mapping[child].get("parent") != native_id:
                issues.append((path.name, "nonreciprocal_child", native_id, child))

    totals["conversations"] += 1
    totals["nodes"] += len(mapping)
    totals["roots"] += len(roots)
    totals["non_single_root_conversations"] += len(roots) != 1
    totals["nodes_with_multiple_parents"] += sum(
        count > 1 for count in parent_counts.values()
    )

print("TOTALS")
for key, value in totals.items():
    print(f"{key}: {value}")

print("ISSUES:", len(issues))
for issue in issues[:30]:
    print(issue)
PY
TOTALS
conversations: 28
nodes: 2973
roots: 28
non_single_root_conversations: 0
nodes_with_multiple_parents: 0
ISSUES: 0

## Assistant

The corpus passes the native tree-structure audit:

- 28 conversations
- 2,973 mapping nodes
- Exactly one root per conversation
- No missing parent or child references
- No nonreciprocal relationships
- No nodes with multiple parents
- Zero structural issues

That supports applying `validate_mapping_tree_projection()` to every parsed conversation. We can preserve the full native graph while using the stricter tree projection as an additional source-format integrity check.

**The corpus is now structurally characterized well enough to begin implementation.** We should stop spending cycles on exploratory profiling and move to the parser, synthetic tests, and a read-only full-corpus validation run.

The next step is implementation, not further corpus discovery. Before writing the parser, I need the exact schema definitions for the six records it will emit. The summaries establish their intent, but the implementation must satisfy every required field and constraint exactly.

Run this single command:

```bash
for f in \
  source_record_v1.json \
  document_record_v1.json \
  message_record_v1.json \
  conversation_graph_record_v1.json \
  graph_node_record_v1.json \
  graph_edge_record_v1.json
do
  printf '\n===== %s =====\n' "$f"
  cat "schemas/$f"
done
```

Then I can provide the first implementation script: create the ingestion modules and focused synthetic tests, without touching existing schemas, configuration, provenance, or unrelated files.

## User

\===== source_record_v1.json ===== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Source Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.source_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "source_format": {"type": "string", "minLength": 1}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "byte_length": {"type": "integer", "minimum": 0}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "observed_name": {"type": "string", "minLength": 1}, \
&#x20;   "created_at_source": {"type": "string", "format": "date-time"}, \
&#x20;   "registration_notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "source_id", "source_format", "content_hash", "byte_length"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\===== document_record_v1.json ===== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Document Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.document_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "document_type": {"type": "string", "minLength": 1}, \
&#x20;   "parser_id": {"type": "string", "minLength": 1}, \
&#x20;   "parser_version": {"type": "string", "minLength": 1}, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": {"type": "string", "minLength": 1}, \
&#x20;       "value": {"type": "string", "minLength": 1} \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "native_document_id": {"type": "string", "minLength": 1}, \
&#x20;   "title": {"type": "string"}, \
&#x20;   "created_at": {"type": "string", "format": "date-time"}, \
&#x20;   "updated_at": {"type": "string", "format": "date-time"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "document_id", "source_id", "document_type", "parser_id", "parser_version", "source_locator"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\===== message_record_v1.json ===== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Message Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.message_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "source_order": {"type": "integer", "minimum": 0}, \
&#x20;   "role": {"type": "string", "minLength": 1}, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": {"type": "string", "minLength": 1}, \
&#x20;       "value": {"type": "string", "minLength": 1} \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "parser_id": {"type": "string", "minLength": 1}, \
&#x20;   "parser_version": {"type": "string", "minLength": 1}, \
&#x20;   "native_message_id": {"type": "string", "minLength": 1}, \
&#x20;   "created_at": {"type": "string", "format": "date-time"}, \
&#x20;   "author_name": {"type": "string"}, \
&#x20;   "content_type": {"type": "string", "minLength": 1}, \
&#x20;   "parent_message_id": {"type": ["string", "null"], "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;   "branch_id": {"type": ["string", "null"]}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "message_id", "document_id", "source_order", "role", "content", "content_hash", "source_locator", "parser_id",\
&#x20;"parser_version"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\===== conversation_graph_record_v1.json ===== \
&#x20;\
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Conversation Graph Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": { \
&#x20;     "const": "cics.conversation_graph_record.v1" \
&#x20;   }, \
&#x20;   "schema_version": { \
&#x20;     "const": 1 \
&#x20;   }, \
&#x20;   "document_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^doc\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "current_node_id": { \
&#x20;     "type": ["string", "null"], \
&#x20;     "pattern": "^node\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       }, \
&#x20;       "value": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       } \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "parser_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "parser_version": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "metadata": { \
&#x20;     "type": "object", \
&#x20;     "additionalProperties": true \
&#x20;   } \
&#x20; }, \
&#x20; "required": [ \
&#x20;   "schema_id", \
&#x20;   "schema_version", \
&#x20;   "document_id", \
&#x20;   "current_node_id", \
&#x20;   "source_locator", \
&#x20;   "parser_id", \
&#x20;   "parser_version" \
&#x20; ], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\===== graph_node_record_v1.json ===== \
&#x20;\
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Graph Node Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": { \
&#x20;     "const": "cics.graph_node_record.v1" \
&#x20;   }, \
&#x20;   "schema_version": { \
&#x20;     "const": 1 \
&#x20;   }, \
&#x20;   "node_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^node\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "document_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^doc\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "native_node_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "parent_node_id": { \
&#x20;     "type": ["string", "null"], \
&#x20;     "pattern": "^node\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "child_node_ids": { \
&#x20;     "type": "array", \
&#x20;     "items": { \
&#x20;       "type": "string", \
&#x20;       "pattern": "^node\_[a-f0-9]{64}$" \
&#x20;     }, \
&#x20;     "uniqueItems": true \
&#x20;   }, \
&#x20;   "message_id": { \
&#x20;     "type": ["string", "null"], \
&#x20;     "pattern": "^msg\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       }, \
&#x20;       "value": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       } \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "parser_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "parser_version": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "metadata": { \
&#x20;     "type": "object", \
&#x20;     "additionalProperties": true \
&#x20;   } \
&#x20; }, \
&#x20; "required": [ \
&#x20;   "schema_id", \
&#x20;   "schema_version", \
&#x20;   "node_id", \
&#x20;   "document_id", \
&#x20;   "native_node_id", \
&#x20;   "parent_node_id", \
&#x20;   "child_node_ids", \
&#x20;   "message_id", \
&#x20;   "source_locator", \
&#x20;   "parser_id", \
&#x20;   "parser_version" \
&#x20; ], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\===== graph_edge_record_v1.json ===== \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Graph Edge Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": { \
&#x20;     "const": "cics.graph_edge_record.v1" \
&#x20;   }, \
&#x20;   "schema_version": { \
&#x20;     "const": 1 \
&#x20;   }, \
&#x20;   "edge_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^edge\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "document_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^doc\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "native_edge_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "relationship_type": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "source_endpoint": { \
&#x20;     "$ref": "#/$defs/endpoint" \
&#x20;   }, \
&#x20;   "target_endpoint": { \
&#x20;     "$ref": "#/$defs/endpoint" \
&#x20;   }, \
&#x20;   "edge_ordinal": { \
&#x20;     "type": "integer", \
&#x20;     "minimum": 0 \
&#x20;   }, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       }, \
&#x20;       "value": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       } \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "parser_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "parser_version": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "metadata": { \
&#x20;     "type": "object", \
&#x20;     "additionalProperties": true \
&#x20;   } \
&#x20; }, \
&#x20; "$defs": { \
&#x20;   "endpoint": { \
&#x20;     "type": "object", \
&#x20;     "properties": { \
&#x20;       "native_node_id": { \
&#x20;         "type": "string", \
&#x20;         "minLength": 1 \
&#x20;       }, \
&#x20;       "node_id": { \
&#x20;         "type": ["string", "null"], \
&#x20;         "pattern": "^node\_[a-f0-9]{64}$" \
&#x20;       }, \
&#x20;       "resolution_status": { \
&#x20;         "type": "string", \
&#x20;         "enum": ["resolved", "unresolved", "ambiguous"] \
&#x20;       }, \
&#x20;       "candidate_node_ids": { \
&#x20;         "type": "array", \
&#x20;         "items": { \
&#x20;           "type": "string", \
&#x20;           "pattern": "^node\_[a-f0-9]{64}$" \
&#x20;         }, \
&#x20;         "uniqueItems": true \
&#x20;       } \
&#x20;     }, \
&#x20;     "required": [ \
&#x20;       "native_node_id", \
&#x20;       "node_id", \
&#x20;       "resolution_status", \
&#x20;       "candidate_node_ids" \
&#x20;     ], \
&#x20;     "additionalProperties": false \
&#x20;   } \
&#x20; }, \
&#x20; "required": [ \
&#x20;   "schema_id", \
&#x20;   "schema_version", \
&#x20;   "edge_id", \
&#x20;   "document_id", \
&#x20;   "relationship_type", \
&#x20;   "source_endpoint", \
&#x20;   "target_endpoint", \
&#x20;   "edge_ordinal", \
&#x20;   "source_locator", \
&#x20;   "parser_id", \
&#x20;   "parser_version" \
&#x20; ], \
&#x20; "additionalProperties": false \
} \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The six schemas are compatible with the proposed parser. No schema changes or new dependencies are needed.

A few implementation rules are now fixed:

- `source_id` derives from the exact raw file bytes; `content_hash` records the BLAKE3 hash of those same bytes.
- `document_id` derives from the native conversation ID.
- `node_id` and `message_id` derive from native IDs scoped to the document.
- Root parent values (`None` or `""`) become canonical `null`, while their original representation is retained in node metadata.
- Parent/child edges use the native child-list order for `edge_ordinal`.
- Message `source_order` will use deterministic root-first, depth-first traversal of the validated native tree, preserving each node's child order. It will not depend on filesystem sorting or timestamps.
- Original structured content and message metadata remain preserved; text projection is separately versioned.

One final type check will prevent incorrect assumptions when mapping export fields into schema fields. Run:

```bash
python - <<'PY'
import json
from collections import Counter
from pathlib import Path

fields = (
    "author", "recipient", "channel", "create_time",
    "update_time", "status", "weight", "end_turn",
)

types = {field: Counter() for field in fields}
examples = {}

for path in sorted(Path("extracted_chats").glob("*.raw.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    for node in data["mapping"].values():
        message = node.get("message")
        if not isinstance(message, dict):
            continue
        for field in fields:
            value = message.get(field)
            types[field][type(value).__name__] += 1
            if field not in examples:
                examples[field] = value

for field in fields:
    print(f"{field}: {dict(types[field])}")
    print(f"  example: {examples.get(field)!r}")
PY
```

After this, we have the field-level information needed to implement the parser without guessing at source types.

## User

author: {'dict': 2945}
  example: {'metadata': {}, 'name': None, 'role': 'user'}
recipient: {'str': 2945}
  example: 'all'
channel: {'NoneType': 1989, 'str': 956}
  example: None
create_time: {'float': 2940, 'int': 2, 'NoneType': 3}
  example: 1773280026.061
update_time: {'NoneType': 2933, 'float': 12}
  example: None
status: {'str': 2945}
  example: 'finished_successfully'
weight: {'int': 2945}
  example: 1
end_turn: {'NoneType': 1066, 'bool': 1879}
  example: None

## Assistant

The source-field audit confirms:

- `author` is consistently an object; use `author.role` for the message role and `author.name` for `author_name` when non-null.
- `recipient` is always a string; preserve it in metadata rather than treating it as a role.
- `channel` is nullable; preserve it in metadata.
- `create_time` is nullable numeric data (float or integer). Convert valid Unix timestamps to UTC ISO-8601 strings for `created_at`; preserve the original value in metadata.
- `update_time`, `status`, `weight`, and `end_turn` belong in preserved metadata. They are not substitutes for message content or identity.

There is one important policy distinction before implementation: `reasoning_recap`, `thoughts`, and `model_editable_context` should be preserved in source metadata but excluded from the default retrieval-text projection. That keeps preservation separate from permission to expose content through retrieval.

**Next implementation step:** create the ChatGPT export parser and its tests. It will emit source, document, message, conversation graph, graph node, and graph edge records; validate schemas and the tree projection; and report counts by content type and role. It will not write manifests or chunks yet. That keeps this first implementation reversible and testable before we introduce persistent derived artifacts.

## User

lets do it

## Assistant

We have enough information to implement the first parser layer.

I’m setting the normalization policy explicitly:

- Text parts are joined with a single newline, preserving part boundaries.
- Code and execution output use their native `text` fields.
- Reasoning, thoughts, model context, and browsing-display content receive an empty retrieval-text projection; their original structures remain preserved in metadata.
- Message order is root-first depth-first traversal, following each node’s native child order.
- All 2,973 graph nodes are retained, including the 28 structural nodes without messages.

This implementation will produce in-memory records and validate them. It will not write manifests, chunks, embeddings, or vector data.

Run this from the CICS repository root. It creates only the new ingestion package and parser file. It refuses to overwrite existing files.

```bash
python - <<'PY'
from pathlib import Path

root = Path.cwd()
assert (root / "pyproject.toml").is_file(), "Run this from the CICS repository root."
assert (root / "schemas").is_dir(), "schemas/ directory not found."

package = root / "src/cics/ingestion"
init_file = package / "__init__.py"
parser_file = package / "chatgpt_export.py"

assert not init_file.exists(), f"Refusing to overwrite {init_file}"
assert not parser_file.exists(), f"Refusing to overwrite {parser_file}"

package.mkdir(parents=True, exist_ok=True)

init_file.write_text(
    '"""Source-format ingestion adapters."""\n',
    encoding="utf-8",
)

parser_file.write_text(r'''
"""Deterministic parser for native ChatGPT conversation export JSON."""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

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

SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
}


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


def _schema_validators(schema_root: Path) -> dict[str, Draft202012Validator]:
    validators = {}
    for name, filename in SCHEMA_FILES.items():
        schema = json.loads((schema_root / filename).read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def _validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str,
) -> None:
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise ChatGPTExportError(details)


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

    if content_type == "reasoning_recap":
        value = content.get("content", "")
        if not isinstance(value, str):
            raise ChatGPTExportError("reasoning_recap content field is not a string.")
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
        if len(children) != len(set(children)):
            raise ChatGPTExportError(
                f"Node {native_id!r} contains duplicate child references."
            )

        for child in children:
            if not isinstance(child, str) or child not in mapping:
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
        "chatgpt_export",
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
        "content_hash": exact_hash,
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
                if isinstance(native_message_id, str) and native_message_id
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
            "native_message_id": message.get("id", native_id),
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
            locator_value = f"{parent_native_id}->{child_native_id}"
            edge_records.append({
                "schema_id": "cics.graph_edge_record.v1",
                "schema_version": 1,
                "edge_id": edge_id(
                    document_identifier,
                    "parent_child",
                    parent_native_id,
                    child_native_id,
                    {
                        "locator_type": "mapping_parent_child",
                        "value": locator_value,
                    },
                    edge_ordinal,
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
                "source_locator": {
                    "locator_type": "mapping_parent_child",
                    "value": locator_value,
                },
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

    schema_root = schema_root or Path(__file__).resolve().parents[3] / "schemas"
    validators = _schema_validators(Path(schema_root))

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
'''.lstrip(), encoding="utf-8")

print("Created:")
print(init_file.relative_to(root))
print(parser_file.relative_to(root))
PY
```

After it reports both files created, run the targeted import check:

```bash
python - <<'PY'
from cics.ingestion.chatgpt_export import parse_export_file
print("Parser import: OK")
PY
```

Do not run the full corpus yet. We should catch import/API mismatches first, then add tests before treating the parser as accepted.

## User

Created: \
src/cics/ingestion/\_\_init\_\_.py \
src/cics/ingestion/chatgpt_export.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ python - <<'PY' \
from cics.ingestion.chatgpt_export import parse_export_file \
print("Parser import: OK") \
PY \
Traceback (most recent call last): \
&#x20; File "\<stdin>", line 1, in \<module> \
**ModuleNotFoundError**: No module named 'cics' \
(**1**)(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The files were created. This is an import-path issue, not yet a parser failure.

Your project config adds `src` to Python's path for pytest, but a standalone Python invocation does not inherit that setting.

Retry with the project source path explicitly set:

```bash
PYTHONPATH=src python - <<'PY'
from cics.ingestion.chatgpt_export import parse_export_file
print("Parser import: OK")
PY
```

If that exposes another error, we'll address the actual import or API mismatch next.

## User

Traceback (most recent call last): \
&#x20; File "\<stdin>", line 1, in \<module> \
&#x20; File "/run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system/src/cics/ingestion/chatgpt_export.py", line 13, in \<mod\
ule> \
&#x20;   from jsonschema import Draft202012Validator, FormatChecker \
**ModuleNotFoundError**: No module named 'jsonschema'\
&#x20;\
&#x20;

## Assistant

The parser import is now reaching the dependency layer. `jsonschema` is declared in `pyproject.toml`, but it is not installed in the Python interpreter you just invoked.

We should use the project's existing test environment rather than install packages into the system Python.

Run this diagnostic:

```bash
printf '%s\n' '--- Python ---'
which python
python --version
printf '%s\n' '--- Pytest ---'
which pytest
pytest --version
printf '%s\n' '--- Project environments ---'
ls -ld .venv venv 2>/dev/null
```

That will identify the interpreter/environment used for the existing passing test suite.
