# Explain Data Export (70)

- Conversation ID: `6b0c74a1-9384-83e8-ad9b-d3982b01e15a`
- Exported: 2026-12-08T22:05:22.576Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The corpus builder serializes records correctly through `serialize_manifest_records()`. The failure is likely in `replace_family_records()`, which runs after the test appends its second node.

Please provide the rest of the helper and its call sites:

```bash
sed -n '180,260p' tests/unit/test_corpus_validation.py
```

I’ll use that to isolate the JSONL corruption before changing the source-format test setup.

## User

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
    import json
    records = [
        {
            **json.loads(line),
            "source_id": "src_" + "f" * 64,
        }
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

## Assistant

This output shows the corpus builder's initial serialization and manifest metadata construction. It does not include `replace_family_records()`, so we still cannot identify the source of the malformed JSONL.

Run:

```bash
grep -n -A 45 -B 5 'def replace_family_records' tests/unit/test_corpus_validation.py
```

That will show the exact helper used by the failing test.

## User

270-    edge = json.loads(manifests["graph_edges"][1].decode().splitlines()[0]) \
271-    assert edge["target_endpoint"]["resolution_status"] == "unresolved" \
272-    assert edge["target_endpoint"]["native_node_id"] == "missing" \
273- \
274- \
275:**def replace_family_records**(manifests, family, records): \
276-    """Replace records and refresh all downstream manifest lineage.""" \
277-    data = serialize_manifest_records(records, family) \
278-    metadata, \_ = manifests[family] \
279-    metadata = dict(metadata) \
280-    digest = manifest_hash(data) \
281-    metadata["manifest_hash"] = digest \
282-    metadata["record_count"] = len(records) \
283-    manifests[family] = (metadata, data) \
284- \
285-    dependency_order = ( \
286-        "sources", \
287-        "documents", \
288-        "messages", \
289-        "conversation_graphs", \
290-        "graph_nodes", \
291-        "graph_edges", \
292-    ) \
293-    for current_family in dependency_order: \
294-        current_metadata, current_data = manifests[current_family] \
295-        current_metadata = dict(current_metadata) \
296-        refs = [ \
297-            { \
298-                "manifest_family": ref["manifest_family"], \
299-                "manifest_id": manifests[ref["manifest_family"]][0]["manifest_id"], \
300-                "manifest_hash": manifests[ref["manifest_family"]][0]["manifest_hash"], \
301-            } \
302-            for ref in current_metadata["input_manifest_refs"] \
303-        ] \
304-        refs.sort( \
305-            key=lambda ref: ( \
306-                ref["manifest_family"], \
307-                ref["manifest_id"], \
308-                ref["manifest_hash"], \
309-            ) \
310-        ) \
311-        current_metadata["input_manifest_refs"] = refs \
312-        current_metadata["manifest_id"] = manifest_id( \
313-            manifest_schema_id=current_metadata["manifest_schema_id"], \
314-            manifest_version=current_metadata["manifest_version"], \
315-            record_schema_id=current_metadata["record_schema_id"], \
316-            manifest_hash=current_metadata["manifest_hash"], \
317-            input_manifest_refs=refs, \
318-            policy_hash=current_metadata["policy_hash"], \
319-        ) \
320-        manifests[current_family] = (current_metadata, current_data)\
&#x20;\
&#x20;&#x20;


I'm not sure what is left of codex, but maybe we should use what IS left for this?

## Assistant

Yes. Codex is a reasonable tool for this stage of CICS, particularly for tracing test failures, inspecting related implementation and contract files, and making coordinated changes.

But I would not hand it unrestricted control of the repository. We already have explicit project boundaries:

- Consolidation only; no rebuild.
- No GACP.
- No chunking, embeddings, or Qdrant.
- Preserve existing uncommitted work.
- No commits or pushes without authorization.
- Contract-driven changes, with tests before acceptance.

**The immediate failure is also worth isolating before delegating.** The `replace_family_records()` helper refreshes manifest hashes and lineage, but the traceback says the resulting `graph_nodes` data contains invalid JSONL. We should inspect the exact serializer and the bytes it produces.

One command:

```bash
sed -n '1,220p' src/cics/corpus/manifest.py
```

As for Codex, I suggest using it as an implementation assistant while I retain the architectural review: Codex investigates and proposes changes; we inspect the diff, run tests, and verify contract compliance. That uses the remaining capability without surrendering control of CICS.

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
        if "\\r" in text or any(
            char in text for char in ("\\v", "\\f", "\\x1c", "\\x1d", "\\x1e", "\\x85", "\\u2028", "\\u2029")
        ):
            raise ManifestValidationError("JSONL records must be delimited only by LF")
        records = [json.loads(line) for line in text[:-1].split("\\n")] if text else []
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

## Assistant

I found the defect. It is in `src/cics/corpus/manifest.py`, not in the test helper.

The JSONL validator is checking for literal backslash sequences instead of actual control characters, and it splits records on the literal characters `\` and `n` instead of newline characters. Consequently, a valid two-record JSONL file is parsed as one JSON document and rejected with `Extra data`.

This explains the failure precisely. It also means the existing manifest validation needs correction before we interpret further test results.

Codex could make this repair, but it is a small, localized defect. I'd fix it directly, then have Codex assist with the broader contract review if its local repository access is still available.

Run this guarded correction:

```bash
.venv/bin/python - <<'PY'
from pathlib import Path

path = Path("src/cics/corpus/manifest.py")
text = path.read_text()

replacements = [
    ('if "\\\\r" in text', 'if "\\r" in text'),
    ('("\\\\v", "\\\\f", "\\\\x1c", "\\\\x1d", "\\\\x1e", "\\\\x85", "\\\\u2028", "\\\\u2029")',
     '("\\v", "\\f", "\\x1c", "\\x1d", "\\x1e", "\\x85", "\\u2028", "\\u2029")'),
    ('text[:-1].split("\\\\n")', 'text[:-1].split("\\n")'),
]

for old, new in replacements:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"STOP: expected one occurrence, found {count}: {old!r}")
    text = text.replace(old, new)

path.write_text(text)
print("Corrected JSONL control-character checks and LF splitting.")
PY
```

Then rerun the same three focused test files.

## User

tests/unit/test_chatgpt_export.py \ \
&#x20; tests/unit/test_corpus_validation.py \ \
&#x20; tests/unit/test_identity.py \
........................................................................                                                                             [100%] \
**72 passed** in 3.59s\
&#x20;\
&#x20;

## Assistant

<badge color="success">72 passed</badge>

The focused parser, corpus-validation, and identity tests now pass. The JSONL parsing defect is corrected, and the test suite confirms the multiple-roots general-graph case is no longer blocked by malformed manifest parsing.

One important distinction remains: the fixture still declares `chatgpt_export_json`, so it cannot yet demonstrate that corpus validation selectively applies mapping-tree rules by source format. We need to add that behavior and test both sides of the distinction.

Next, let's inspect the current corpus validator before implementing the format-specific rule. Run:

```bash
sed -n '1,260p' src/cics/corpus/validation.py
```

The intended behavior is:

- `chatgpt_export_json`: enforce general graph integrity, edge integrity, and mapping-tree projection integrity.
- Other registered formats: enforce general graph and edge integrity, without assuming tree topology.
- Preserve unresolved and ambiguous edge evidence.
- Do not infer mapping-tree semantics merely because parent/child fields exist.

I'll keep the change narrow and add regression tests for both validation paths.

## User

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

## Assistant

The validator has the information needed to select the correct rule: each document resolves to a source record, and that record declares `source_format`.

The implementation should use that relationship directly. I'll make the corpus fixture default to a generic graph format, keep the multiple-roots test as a general-graph test, and add a separate test proving that `chatgpt_export_json` rejects multiple roots.

The stale parent-message comment will also be corrected.Run this guarded patch from the repository root:

```bash
.venv/bin/python - <<'PY'
from pathlib import Path

def replace_once(path, old, new):
    text = path.read_text()
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"STOP: expected exactly one match in {path}, found {count}"
        )
    path.write_text(text.replace(old, new))

validation = Path("src/cics/corpus/validation.py")

replace_once(
    validation,
    "    validate_graph_edges,\n)",
    "    validate_graph_edges,\n    validate_mapping_tree_projection,\n)",
)

replace_once(
    validation,
    "    messages = _index_records(\n"
    '        records_by_family["messages"], "message_id", "messages", errors\n'
    "    )\n",
    "    _index_records(\n"
    '        records_by_family["messages"], "message_id", "messages", errors\n'
    "    )\n",
)

replace_once(
    validation,
    "    # Messages and their optional parent-message references must resolve\n"
    "    # within the same document.\n",
    "    # Messages must resolve to an existing document.\n",
)

replace_once(
    validation,
    "        try:\n"
    "            if graph_edges:\n"
    "                validate_graph_edges(\n"
    "                    graph,\n"
    "                    graph_nodes,\n"
    "                    graph_messages,\n"
    "                    graph_edges,\n"
    "                )\n"
    "            else:\n"
    "                validate_conversation_graph(\n"
    "                    graph,\n"
    "                    graph_nodes,\n"
    "                    graph_messages,\n"
    "                )\n",
    "        try:\n"
    "            if graph_edges:\n"
    "                validate_graph_edges(\n"
    "                    graph,\n"
    "                    graph_nodes,\n"
    "                    graph_messages,\n"
    "                    graph_edges,\n"
    "                )\n"
    "            else:\n"
    "                validate_conversation_graph(\n"
    "                    graph,\n"
    "                    graph_nodes,\n"
    "                    graph_messages,\n"
    "                )\n"
    "\n"
    "            document = documents[document_id]\n"
    "            source = sources.get(document[\"source_id\"])\n"
    "            if (\n"
    "                source is not None\n"
    '                and source["source_format"] == "chatgpt_export_json"\n'
    "            ):\n"
    "                validate_mapping_tree_projection(\n"
    "                    graph,\n"
    "                    graph_nodes,\n"
    "                    graph_messages,\n"
    "                )\n",
)

tests = Path("tests/unit/test_corpus_validation.py")

replace_once(
    tests,
    "def build_corpus(*, unresolved_edge=False):\n",
    'def build_corpus(*, unresolved_edge=False, source_format="test_graph_json"):\n',
)

replace_once(
    tests,
    'source_id("chatgpt_export_json", b"fixture")',
    "source_id(source_format, b\"fixture\")",
)

replace_once(
    tests,
    '"source_format": "chatgpt_export_json",',
    '"source_format": source_format,',
)

replace_once(
    tests,
    '        "chatgpt_export_json", "conversation", "fixture-document"\n',
    '        source_format, "conversation", "fixture-document"\n',
)

anchor = (
    "    replace_family_records(manifests, \"graph_nodes\", nodes)\n"
    "\n"
    "    validate_corpus(manifests)\n"
    "\n"
    "\n"
    "def test_rejects_graph_nodes_without_conversation_graph_record():\n"
)

addition = (
    "    replace_family_records(manifests, \"graph_nodes\", nodes)\n"
    "\n"
    "    validate_corpus(manifests)\n"
    "\n"
    "\n"
    "def test_rejects_multiple_roots_for_chatgpt_mapping_tree():\n"
    "    manifests = build_corpus(source_format=\"chatgpt_export_json\")\n"
    "    nodes = records_for(manifests, \"graph_nodes\")\n"
    "    document_identifier = nodes[0][\"document_id\"]\n"
    "    nodes.append({\n"
    "        **nodes[0],\n"
    '        "node_id": node_id(document_identifier, "second-root"),\n'
    '        "native_node_id": "second-root",\n'
    '        "parent_node_id": None,\n'
    '        "child_node_ids": [],\n'
    '        "message_id": None,\n'
    "    })\n"
    "    replace_family_records(manifests, \"graph_nodes\", nodes)\n"
    "\n"
    "    try:\n"
    "        validate_corpus(manifests)\n"
    "    except CorpusValidationError as exc:\n"
    '        assert any("exactly one root" in error.lower() for error in exc.errors)\n'
    "    else:\n"
    '        raise AssertionError("Expected mapping-tree root validation failure")\n'
    "\n"
    "\n"
    "def test_rejects_graph_nodes_without_conversation_graph_record():\n"
)

replace_once(tests, anchor, addition)

print("Applied source-format-specific mapping-tree validation and regression coverage.")
PY
```

Then run the focused tests:

```bash
.venv/bin/python -m pytest -q \
  tests/unit/test_chatgpt_export.py \
  tests/unit/test_corpus_validation.py \
  tests/unit/test_identity.py
```

This preserves general graph semantics while enforcing the mapping-tree contract for the ChatGPT export format.

## User

.........................................................................                                                                            [100%] \
**73 passed** in 3.81s\
&#x20;\
&#x20;

## Assistant

<badge color="success">73 passed</badge>

The source-format-specific validation is now passing its focused regression suite. We have verified both cases:

- General graph format: multiple roots remain valid.
- `chatgpt_export_json`: multiple roots are rejected by mapping-tree validation.

The parser, identity, and corpus tests all pass together.Next, run the **full test suite and whitespace check** before treating this work as accepted:

```bash
.venv/bin/python -m pytest -q && git diff --check
```

If both pass, we'll review the final diff and repository status, preserving all existing uncommitted changes. No commit or push.

## User

WOOT!

.................................................................................................................................................... [ 81%] \
.................................                                                                                                                    [100%] \
**181 passed** in 4.71s\
&#x20;\
&#x20;

## Assistant

<badge color="success">181 passed</badge>

That clears the full test suite. The suite has grown from the previously reported 177 passing tests to 181, with the latest focused validation tests included.

Assuming the command returned to the prompt without an error, `git diff --check` passed as well.

**Next: final change inventory.** Run this single command:

```bash
git status --short && git diff --stat && git diff -- src/cics/corpus/validation.py tests/unit/test_corpus_validation.py src/cics/ingestion/chatgpt_export.py
```

We'll verify the exact changes and confirm no unrelated work was disturbed. No commit or push.

## User

**diff --git a/src/cics/ingestion/chatgpt_export.py b/src/cics/ingestion/chatgpt_export.py** \
**index dc831f3..283d4f7 100644** \
**--- a/src/cics/ingestion/chatgpt_export.py** \
**+++ b/src/cics/ingestion/chatgpt_export.py** \
@@ -11,7 +11,6 @@ from pathlib import Path \
&#x20;from typing import Any \
&#x20; \
&#x20;from cics.schemas import ( \
\-    SCHEMA_FILES, \
&#x20;    SchemaValidationError, \
&#x20;    load_validators, \
&#x20;    validate_record as validate_schema_record, \
@@ -37,6 +36,15 @@ PARSER_ID = "cics.chatgpt_export" \
&#x20;PARSER_VERSION = "1.0.0" \
&#x20;CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1" \
&#x20; \
+PARSER_SCHEMA_NAMES = ( \
\+    "source", \
\+    "document", \
\+    "conversation_graph", \
\+    "message", \
\+    "graph_node", \
\+    "graph_edge", \
+) \
\+ \
&#x20; \
&#x20; \
&#x20;class ChatGPTExportError(ValueError): \
@@ -217,7 +225,7 @@ def parse_export_bytes( \
&#x20;    exact_hash = blake3_hex(raw_bytes) \
&#x20;    source_identifier = source_id(SOURCE_FORMAT, raw_bytes) \
&#x20;    document_identifier = document_id_from_native( \
\-        "chatgpt_export", \
\+        SOURCE_FORMAT, \
&#x20;        "conversation", \
&#x20;        conversation_id, \
&#x20;    ) \
@@ -248,7 +256,6 @@ def parse_export_bytes( \
&#x20;        }, \
&#x20;        "native_document_id": conversation_id, \
&#x20;        "title": data.get("title", ""), \
\-        "content_hash": exact_hash, \
&#x20;        "metadata": { \
&#x20;            "content_projection_policy": CONTENT_PROJECTION_POLICY, \
&#x20;        }, \
@@ -266,7 +273,7 @@ def parse_export_bytes( \
&#x20;            native_message_id = message.get("id") \
&#x20;            locator = ( \
&#x20;                native_message_id \
\-                if isinstance(native_message_id, str) and native_message_id \
\+                if isinstance(native_message_id, str) and native_message_id.strip() \
&#x20;                else native_id \
&#x20;            ) \
&#x20;            message_ids[native_id] = message_id(document_identifier, locator) \
@@ -313,6 +320,7 @@ def parse_export_bytes( \
&#x20;            else None \
&#x20;        ) \
&#x20; \
\+        native_message_id = message.get("id") \
&#x20;        record = { \
&#x20;            "schema_id": "cics.message_record.v1", \
&#x20;            "schema_version": 1, \
@@ -328,7 +336,11 @@ def parse_export_bytes( \
&#x20;            }, \
&#x20;            "parser_id": PARSER_ID, \
&#x20;            "parser_version": PARSER_VERSION, \
\-            "native_message_id": message.get("id", native_id), \
\+            \*\*( \
\+                {"native_message_id": native_message_id} \
\+                if isinstance(native_message_id, str) and native_message_id.strip() \
\+                else {} \
\+            ), \
&#x20;            "content_type": content_type, \
&#x20;            "parent_message_id": parent_message_id, \
&#x20;            "metadata": { \
@@ -408,7 +420,18 @@ def parse_export_bytes( \
&#x20;    edge_ordinal = 0 \
&#x20;    for parent_native_id in ordered_native_ids: \
&#x20;        for child_native_id in mapping[parent_native_id].get("children", []): \
\-            locator_value = f"{parent_native_id}->{child_native_id}" \
\+            edge_source_locator = { \
\+                "locator_type": "mapping_parent_child", \
\+                "value": json.dumps( \
\+                    { \
\+                        "parent_native_node_id": parent_native_id, \
\+                        "child_native_node_id": child_native_id,\
&#x20;\
&#x20;

## Assistant

The full suite is green: **181 passed**. The diff also confirms the parser identity correction from `"chatgpt_export"` to `SOURCE_FORMAT`.

One important distinction: `chatgpt_export.py` contains several additional changes beyond the identity correction, including schema-name handling, content-hash removal, native message-ID handling, and edge-locator changes. I won't assume those are all part of the work we just completed.

Your pasted diff cuts off partway through the edge-locator change. Please send the remaining output from `git status --short`, `git diff --stat`, and the other two files (`src/cics/corpus/validation.py` and `tests/unit/test_corpus_validation.py`). I want to verify the complete change set before calling consolidation complete.

## User

**diff --git a/src/cics/ingestion/chatgpt_export.py b/src/cics/ingestion/chatgpt_export.py** \
**index dc831f3..283d4f7 100644** \
**--- a/src/cics/ingestion/chatgpt_export.py** \
**+++ b/src/cics/ingestion/chatgpt_export.py** \
@@ -11,7 +11,6 @@ from pathlib import Path \
&#x20;from typing import Any \
&#x20; \
&#x20;from cics.schemas import ( \
\-    SCHEMA_FILES, \
&#x20;    SchemaValidationError, \
&#x20;    load_validators, \
&#x20;    validate_record as validate_schema_record, \
@@ -37,6 +36,15 @@ PARSER_ID = "cics.chatgpt_export" \
&#x20;PARSER_VERSION = "1.0.0" \
&#x20;CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1" \
&#x20; \
+PARSER_SCHEMA_NAMES = ( \
\+    "source", \
\+    "document", \
\+    "conversation_graph", \
\+    "message", \
\+    "graph_node", \
\+    "graph_edge", \
+) \
\+ \
&#x20; \
&#x20; \
&#x20;class ChatGPTExportError(ValueError): \
@@ -217,7 +225,7 @@ def parse_export_bytes( \
&#x20;    exact_hash = blake3_hex(raw_bytes) \
&#x20;    source_identifier = source_id(SOURCE_FORMAT, raw_bytes) \
&#x20;    document_identifier = document_id_from_native( \
\-        "chatgpt_export", \
\+        SOURCE_FORMAT, \
&#x20;        "conversation", \
&#x20;        conversation_id, \
&#x20;    ) \
@@ -248,7 +256,6 @@ def parse_export_bytes( \
&#x20;        }, \
&#x20;        "native_document_id": conversation_id, \
&#x20;        "title": data.get("title", ""), \
\-        "content_hash": exact_hash, \
&#x20;        "metadata": { \
&#x20;            "content_projection_policy": CONTENT_PROJECTION_POLICY, \
&#x20;        }, \
@@ -266,7 +273,7 @@ def parse_export_bytes( \
&#x20;            native_message_id = message.get("id") \
&#x20;            locator = ( \
&#x20;                native_message_id \
\-                if isinstance(native_message_id, str) and native_message_id \
\+                if isinstance(native_message_id, str) and native_message_id.strip() \
&#x20;                else native_id \
&#x20;            ) \
&#x20;            message_ids[native_id] = message_id(document_identifier, locator) \
@@ -313,6 +320,7 @@ def parse_export_bytes( \
&#x20;            else None \
&#x20;        ) \
&#x20; \
\+        native_message_id = message.get("id") \
&#x20;        record = { \
&#x20;            "schema_id": "cics.message_record.v1", \
&#x20;            "schema_version": 1, \
@@ -328,7 +336,11 @@ def parse_export_bytes( \
&#x20;            }, \
&#x20;            "parser_id": PARSER_ID, \
&#x20;            "parser_version": PARSER_VERSION, \
\-            "native_message_id": message.get("id", native_id), \
\+            \*\*( \
\+                {"native_message_id": native_message_id} \
\+                if isinstance(native_message_id, str) and native_message_id.strip() \
\+                else {} \
\+            ), \
&#x20;            "content_type": content_type, \
&#x20;            "parent_message_id": parent_message_id, \
&#x20;            "metadata": { \
@@ -408,7 +420,18 @@ def parse_export_bytes( \
&#x20;    edge_ordinal = 0 \
&#x20;    for parent_native_id in ordered_native_ids: \
&#x20;        for child_native_id in mapping[parent_native_id].get("children", []): \
\-            locator_value = f"{parent_native_id}->{child_native_id}" \
\+            edge_source_locator = { \
\+                "locator_type": "mapping_parent_child", \
\+                "value": json.dumps( \
\+                    { \
\+                        "parent_native_node_id": parent_native_id, \
\+                        "child_native_node_id": child_native_id, \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This is the same truncated diff; it still ends inside the `edge_source_locator` change. It does confirm that the parser has several additional modifications, but not their complete implementation.

Let's keep the review small and avoid dumping the entire parser diff again.

**First, repository status and change summary only:**

```bash
git status --short && git diff --stat
```

Send that output. Then we'll inspect the corpus validator and its tests separately.

## User

M docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
 M docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
 M src/cics/ingestion/chatgpt_export.py
 M src/cics/provenance/__init__.py
 M src/cics/provenance/identity.py
 M src/cics/schemas.py
 M tests/unit/test_chatgpt_export.py
 M tests/unit/test_identity.py
 M tests/unit/test_schema_registry.py
 M tests/unit/test_schemas.py
?? schemas/manifest_metadata_v1.json
?? src/cics/corpus/
?? tests/unit/test_corpus_validation.py
?? tests/unit/test_manifest.py
 docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md |  17 +++++++++-
 docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md        |  10 ++++--
 src/cics/ingestion/chatgpt_export.py                            |  47 ++++++++++++++++++---------
 src/cics/provenance/__init__.py                                 |   2 ++
 src/cics/provenance/identity.py                                 |  90 +++++++++++++++++++++++++++++++++++++++++++++++++--
 src/cics/schemas.py                                             |   1 +
 tests/unit/test_chatgpt_export.py                               | 149 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 tests/unit/test_identity.py                                     | 105 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++-
 tests/unit/test_schema_registry.py                              |   2 +-
 tests/unit/test_schemas.py                                      |  79 +++++++++++++++++++++++++++++++++++++++++++++
 10 files changed, 479 insertions(+), 23 deletions(-)

## Assistant

The working tree contains a broader consolidation change set, not just the validation work we finished.

A few important observations:

- The modified contract, identity, schema, and parser files are part of the existing work and must be preserved.
- `src/cics/corpus/` and `tests/unit/test_corpus_validation.py` are untracked. They are therefore absent from the `git diff --stat` summary, despite being included in the passing test run.
- Nothing in this status output indicates an accidental commit or push.

Next, let's inspect the new corpus validator itself:

```bash
sed -n '1,280p' src/cics/corpus/validation.py
```

That will let me verify the source-format-specific rule and its interaction with the general graph checks before we close this out.
