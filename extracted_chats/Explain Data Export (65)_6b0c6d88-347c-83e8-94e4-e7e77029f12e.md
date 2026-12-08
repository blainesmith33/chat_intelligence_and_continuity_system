# Explain Data Export (65)

- Conversation ID: `6b0c6d88-347c-83e8-94e4-e7e77029f12e`
- Exported: 2026-12-08T22:04:40.990Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The implementation confirms both gaps:

1. `_ordered_value()` assumes every schema node is a dictionary. JSON Schema permits `additionalProperties: true`, so nested free-form objects can trigger an attribute error.
2. Lineage validation checks ordering and duplicates, but not whether each manifest family has its required upstream dependencies.

Apply this guarded patch. It preserves the existing implementation and refuses to write if the expected code anchors differ.

```bash
python - <<'PY'
from pathlib import Path

p = Path("src/cics/corpus/manifest.py")
text = p.read_text()

old = '''def _ordered_value(
    value: Any,
    schema: dict[str, Any],
    root: dict[str, Any],
) -> Any:
    schema = _resolve_schema(schema, root)
    if isinstance(value, Mapping):
'''
new = '''def _ordered_value(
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
'''
if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate _ordered_value anchor; no changes made.")
text = text.replace(old, new, 1)

old = '''MANIFEST_FAMILIES = {
    "sources": ("source", "cics.sources_manifest.v1"),
    "documents": ("document", "cics.documents_manifest.v1"),
    "messages": ("message", "cics.messages_manifest.v1"),
    "conversation_graphs": (
        "conversation_graph", "cics.conversation_graphs_manifest.v1"
    ),
    "graph_nodes": ("graph_node", "cics.graph_nodes_manifest.v1"),
    "graph_edges": ("graph_edge", "cics.graph_edges_manifest.v1"),
}
'''
new = old + '''
EXPECTED_INPUT_FAMILIES = {
    "sources": (),
    "documents": ("sources",),
    "messages": ("documents",),
    "conversation_graphs": ("documents",),
    "graph_nodes": ("conversation_graphs", "documents"),
    "graph_edges": ("conversation_graphs", "documents", "graph_nodes"),
}
'''
if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate manifest family anchor; no changes made.")
text = text.replace(old, new, 1)

old = '''    if family == "sources" and refs:
        raise ManifestValidationError("Source manifest must not have upstream refs")

    expected_id = manifest_id(
'''
new = '''    actual_input_families = tuple(sorted(ref["manifest_family"] for ref in refs))
    expected_input_families = tuple(sorted(EXPECTED_INPUT_FAMILIES[family]))
    if actual_input_families != expected_input_families:
        raise ManifestValidationError(
            f"{family} manifest requires upstream families "
            f"{list(expected_input_families)}, got {list(actual_input_families)}"
        )

    expected_id = manifest_id(
'''
if text.count(old) != 1:
    raise SystemExit("Could not uniquely locate lineage validation anchor; no changes made.")
text = text.replace(old, new, 1)

p.write_text(text)
print("Patched nested free-form ordering and required lineage validation.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

This makes the expected dependency families explicit and requires exactly one reference for each.

## User

...........F                                                                                                                                         [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_validate_manifest_rejects_source_lineage \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_validate_manifest_rejects_source_lineage(): \
&#x20;       data = serialize_manifest_records([source_record()], "sources") \
&#x20;       metadata = metadata_for(data) \
&#x20;       ref = { \
&#x20;           "manifest_family": "documents", \
&#x20;           "manifest_id": "mft\_" + "d" \* 64, \
&#x20;           "manifest_hash": "e" \* 64, \
&#x20;       } \
&#x20;       metadata["input_manifest_refs"] = [ref] \
&#x20;       metadata["manifest_id"] = manifest_id( \
&#x20;           manifest_schema_id=metadata["manifest_schema_id"], \
&#x20;           manifest_version="1", \
&#x20;           record_schema_id=metadata["record_schema_id"], \
&#x20;           manifest_hash=metadata["manifest_hash"], \
&#x20;           input_manifest_refs=[ref], \
&#x20;           policy_hash=metadata["policy_hash"], \
&#x20;       ) \
\>       with pytest.raises(ManifestValidationError, match="Source manifest"): \
&#x20;            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
**E       AssertionError: Regex pattern did not match.** \
**E         Expected regex: 'Source manifest'** \
**E         Actual message: "sources manifest requires upstream families [], got ['documents']"** \
&#x20;\
**tests/unit/test_manifest.py**:132: AssertionError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_manifest.py::**test_validate_manifest_rejects_source_lineage** - AssertionError: Regex pattern did not match. \
**1 failed**, 11 passed in 0.36s\
&#x20;\
&#x20;

## Assistant

The lineage check is working correctly. The remaining failure is an outdated test expectation: it expects the previous, more specific `"Source manifest"` error, while the new general dependency check reports `"sources manifest requires upstream families"`.

Keep the implementation. Update the test to assert the new contract, using this guarded command:

```bash
python - <<'PY'
from pathlib import Path

p = Path("tests/unit/test_manifest.py")
text = p.read_text()
old = 'with pytest.raises(ManifestValidationError, match="Source manifest"):'
new = 'with pytest.raises(ManifestValidationError, match="sources manifest requires upstream families"):'
if text.count(old) != 1:
    raise SystemExit("Expected exactly one outdated assertion; no changes made.")
p.write_text(text.replace(old, new, 1))
print("Updated source-lineage assertion.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

Then we'll add direct tests for the new lineage rules across the other five families, rather than relying on the source-only rejection test.

## User

............                                                                                                                                         [100%] \
**12 passed** in 0.30s\
&#x20;\
&#x20;

## Assistant

Manifest tests pass again: **12/12**.

The implementation now:
- Preserves schema-defined property order.
- Sorts nested free-form object keys recursively.
- Preserves record and array order.
- Validates exact upstream manifest-family dependencies.
- Rejects missing, extra, or duplicate lineage references.

Next, run the full suite and whitespace check:

```bash
./.venv/bin/pytest -q && git diff --check
```

After that, I'll add targeted lineage tests for all six families and review the manifest layer before moving to the next consolidation component.

## User

.................................................................................................................................................... [ 98%] \
..                                                                                                                                                   [100%] \
**150 passed** in 1.88s\
&#x20;\
&#x20;

## Assistant

Full suite remains green: **150 passed**. `git diff --check` also passed.

Next, we need targeted tests to prove the dependency contract for all six manifest families, including rejection of missing and unexpected upstream references. This will catch regressions that the current source-only test cannot.

Run this inspection command so I can match the existing test helpers and add the tests without disturbing other changes:

```bash
sed -n '1,220p' tests/unit/test_manifest.py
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

The current tests have a reusable source fixture but no derived-family fixtures. I'll add focused tests for the lineage rules without fabricating valid records for the other five schemas: the dependency check can be exercised by using empty JSONL manifests and valid sidecar metadata.

The tests will cover:
- Each family's exact required dependency set.
- Missing dependency rejection.
- Unexpected dependency rejection.
- Source manifests remaining dependency-free.

Run this guarded patch:

```bash
python - <<'PY'
from pathlib import Path

p = Path("tests/unit/test_manifest.py")
text = p.read_text()

anchor = '''def test_validate_manifest_rejects_source_lineage():
'''
addition = '''def lineage_metadata(family, refs):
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
    refs.append(lineage_ref("sources", "z"))
    metadata = lineage_metadata(family, refs)
    with pytest.raises(ManifestValidationError, match="requires upstream families"):
        validate_manifest(metadata, b"", family)


'''
if text.count(anchor) != 1:
    raise SystemExit("Could not uniquely locate lineage test insertion point; no changes made.")
p.write_text(text.replace(anchor, addition + anchor, 1))
print("Added lineage contract tests for all six manifest families.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

If these pass, the family dependency matrix is covered at the validator boundary.

## User

......................FFFFF.                                                                                                                         [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_manifest_rejects_unexpected_lineage[documents-required0] \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
family = 'documents', required = ('sources',) \
&#x20;\
&#x20;   @pytest.mark.parametrize( \
&#x20;       ("family", "required"), \
&#x20;       [ \
&#x20;           ("documents", ("sources",)), \
&#x20;           ("messages", ("documents",)), \
&#x20;           ("conversation_graphs", ("documents",)), \
&#x20;           ("graph_nodes", ("documents", "conversation_graphs")), \
&#x20;           ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")), \
&#x20;       ], \
&#x20;   ) \
&#x20;   def test_manifest_rejects_unexpected_lineage(family, required): \
&#x20;       refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)] \
&#x20;       refs.append(lineage_ref("sources", "z")) \
\>       metadata = lineage_metadata(family, refs) \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
&#x20;\
**tests/unit/test_manifest.py**:212:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_manifest.py**:143: in lineage_metadata \
&#x20;   "manifest_id": manifest_id(\*\*fields), \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^ \
**src/cics/provenance/identity.py**:253: in manifest_id \
&#x20;   validate_hash_id(upstream_id, expected_prefix="mft") \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
value = 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz', expected_prefix = 'mft' \
&#x20;\
&#x20;   def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;       match = \_HASH_ID_RE.fullmatch(value) \
&#x20;       if not match: \
\>           raise ValueError(f"Invalid canonical hash ID: {value!r}") \
**E           ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz'** \
&#x20;\
**src/cics/provenance/identity.py**:297: ValueError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_manifest_rejects_unexpected_lineage[messages-required1] \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
family = 'messages', required = ('documents',) \
&#x20;\
&#x20;   @pytest.mark.parametrize( \
&#x20;       ("family", "required"), \
&#x20;       [ \
&#x20;           ("documents", ("sources",)), \
&#x20;           ("messages", ("documents",)), \
&#x20;           ("conversation_graphs", ("documents",)), \
&#x20;           ("graph_nodes", ("documents", "conversation_graphs")), \
&#x20;           ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")), \
&#x20;       ], \
&#x20;   ) \
&#x20;   def test_manifest_rejects_unexpected_lineage(family, required): \
&#x20;       refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)] \
&#x20;       refs.append(lineage_ref("sources", "z")) \
\>       metadata = lineage_metadata(family, refs) \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
&#x20;\
**tests/unit/test_manifest.py**:212:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_manifest.py**:143: in lineage_metadata \
&#x20;   "manifest_id": manifest_id(\*\*fields), \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^ \
**src/cics/provenance/identity.py**:253: in manifest_id \
&#x20;   validate_hash_id(upstream_id, expected_prefix="mft") \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
value = 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz', expected_prefix = 'mft' \
&#x20;\
&#x20;   def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;       match = \_HASH_ID_RE.fullmatch(value) \
&#x20;       if not match: \
\>           raise ValueError(f"Invalid canonical hash ID: {value!r}") \
**E           ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz'** \
&#x20;\
**src/cics/provenance/identity.py**:297: ValueError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_manifest_rejects_unexpected_lineage[conversation_graphs-required2] \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
family = 'conversation_graphs', required = ('documents',) \
&#x20;\
&#x20;   @pytest.mark.parametrize( \
&#x20;       ("family", "required"), \
&#x20;       [ \
&#x20;           ("documents", ("sources",)), \
&#x20;           ("messages", ("documents",)), \
&#x20;           ("conversation_graphs", ("documents",)), \
&#x20;           ("graph_nodes", ("documents", "conversation_graphs")), \
&#x20;           ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")), \
&#x20;       ], \
&#x20;   ) \
&#x20;   def test_manifest_rejects_unexpected_lineage(family, required): \
&#x20;       refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)] \
&#x20;       refs.append(lineage_ref("sources", "z")) \
\>       metadata = lineage_metadata(family, refs) \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
&#x20;\
**tests/unit/test_manifest.py**:212:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_manifest.py**:143: in lineage_metadata \
&#x20;   "manifest_id": manifest_id(\*\*fields), \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^ \
**src/cics/provenance/identity.py**:253: in manifest_id \
&#x20;   validate_hash_id(upstream_id, expected_prefix="mft") \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
value = 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz', expected_prefix = 'mft' \
&#x20;\
&#x20;   def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;       match = \_HASH_ID_RE.fullmatch(value) \
&#x20;       if not match: \
\>           raise ValueError(f"Invalid canonical hash ID: {value!r}") \
**E           ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz'** \
&#x20;\
**src/cics/provenance/identity.py**:297: ValueError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_manifest_rejects_unexpected_lineage[graph_nodes-required3] \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
family = 'graph_nodes', required = ('documents', 'conversation_graphs') \
&#x20;\
&#x20;   @pytest.mark.parametrize( \
&#x20;       ("family", "required"), \
&#x20;       [ \
&#x20;           ("documents", ("sources",)), \
&#x20;           ("messages", ("documents",)), \
&#x20;           ("conversation_graphs", ("documents",)), \
&#x20;           ("graph_nodes", ("documents", "conversation_graphs")), \
&#x20;           ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")), \
&#x20;       ], \
&#x20;   ) \
&#x20;   def test_manifest_rejects_unexpected_lineage(family, required): \
&#x20;       refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)] \
&#x20;       refs.append(lineage_ref("sources", "z")) \
\>       metadata = lineage_metadata(family, refs) \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
&#x20;\
**tests/unit/test_manifest.py**:212:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_manifest.py**:143: in lineage_metadata \
&#x20;   "manifest_id": manifest_id(\*\*fields), \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^ \
**src/cics/provenance/identity.py**:253: in manifest_id \
&#x20;   validate_hash_id(upstream_id, expected_prefix="mft") \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
value = 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz', expected_prefix = 'mft' \
&#x20;\
&#x20;   def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;       match = \_HASH_ID_RE.fullmatch(value) \
&#x20;       if not match: \
\>           raise ValueError(f"Invalid canonical hash ID: {value!r}") \
**E           ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz'** \
&#x20;\
**src/cics/provenance/identity.py**:297: ValueError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_manifest_rejects_unexpected_lineage[graph_edges-required4] \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
family = 'graph_edges', required = ('documents', 'conversation_graphs', 'graph_nodes') \
&#x20;\
&#x20;   @pytest.mark.parametrize( \
&#x20;       ("family", "required"), \
&#x20;       [ \
&#x20;           ("documents", ("sources",)), \
&#x20;           ("messages", ("documents",)), \
&#x20;           ("conversation_graphs", ("documents",)), \
&#x20;           ("graph_nodes", ("documents", "conversation_graphs")), \
&#x20;           ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")), \
&#x20;       ], \
&#x20;   ) \
&#x20;   def test_manifest_rejects_unexpected_lineage(family, required): \
&#x20;       refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)] \
&#x20;       refs.append(lineage_ref("sources", "z")) \
\>       metadata = lineage_metadata(family, refs) \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ \
&#x20;\
**tests/unit/test_manifest.py**:212:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
**tests/unit/test_manifest.py**:143: in lineage_metadata \
&#x20;   "manifest_id": manifest_id(\*\*fields), \
&#x20;                  ^^^^^^^^^^^^^^^^^^^^^ \
**src/cics/provenance/identity.py**:253: in manifest_id \
&#x20;   validate_hash_id(upstream_id, expected_prefix="mft") \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
value = 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz', expected_prefix = 'mft' \
&#x20;\
&#x20;   def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;       match = \_HASH_ID_RE.fullmatch(value) \
&#x20;       if not match: \
\>           raise ValueError(f"Invalid canonical hash ID: {value!r}") \
**E           ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz'** \
&#x20;\
**src/cics/provenance/identity.py**:297: ValueError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_manifest.py::**test_manifest_rejects_unexpected_lineage[documents-required0]** - ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzz\
zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz' \
FAILED tests/unit/test_manifest.py::**test_manifest_rejects_unexpected_lineage[messages-required1]** - ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzzzzz\
zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz' \
FAILED tests/unit/test_manifest.py::**test_manifest_rejects_unexpected_lineage[conversation_graphs-required2]** - ValueError: Invalid canonical hash ID: 'mft_zz\
zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz' \
FAILED tests/unit/test_manifest.py::**test_manifest_rejects_unexpected_lineage[graph_nodes-required3]** - ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzz\
zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz' \
FAILED tests/unit/test_manifest.py::**test_manifest_rejects_unexpected_lineage[graph_edges-required4]** - ValueError: Invalid canonical hash ID: 'mft_zzzzzzzzzz\
zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz' \
**5 failed**, 23 passed in 0.80s\
&#x20;\
&#x20;

## Assistant

The validator is not failing here. The test fixture is generating an invalid hash ID: the canonical ID format accepts hexadecimal characters only (`0–9`, `a–f`), but the unexpected reference uses `"z"`.

Correct the fixture to use a valid hexadecimal suffix that differs from the required references. Run:

```bash
python - <<'PY'
from pathlib import Path

p = Path("tests/unit/test_manifest.py")
text = p.read_text()
old = 'refs.append(lineage_ref("sources", "z"))'
new = 'refs.append(lineage_ref("sources", "f"))'
if text.count(old) != 1:
    raise SystemExit("Expected exactly one unexpected-lineage fixture; no changes made.")
p.write_text(text.replace(old, new, 1))
print("Corrected unexpected-lineage fixture to a valid hexadecimal ID.")
PY
./.venv/bin/pytest -q tests/unit/test_manifest.py
```

This retains the intended test: a structurally valid but unexpected upstream reference must be rejected.

## User

............................                                                                                                                         [100%] \
**28 passed** in 0.84s\
&#x20;\
&#x20;

## Assistant

<badge color="success">28 passed</badge> All manifest tests pass.

The lineage matrix now verifies:
- All six valid dependency configurations.
- Missing required dependencies.
- Unexpected upstream dependencies.
- Source manifests with no upstream dependencies.

Next, run the complete suite and whitespace check:

```bash
./.venv/bin/pytest -q && git diff --check
```

After that, we'll review the manifest implementation against the documented contract, particularly dependency lineage and reference integrity.

## User

.................................................................................................................................................... [ 89%] \
..................                                                                                                                                   [100%] \
**166 passed** in 2.43s\
&#x20;\
&#x20;

## Assistant

<badge color="success">166 passed</badge> Full suite passes. `git diff --check` also completed without errors.

The manifest layer has progressed from the original 150-test baseline to 166 passing tests.

**Next implementation review:** reference integrity. The current validator checks reference ordering, duplicates, family dependencies, and the manifest's own identity, but it does not yet verify that upstream references resolve to actual manifests or that their hashes match those manifests.

That resolution belongs in the corpus-level validation workflow, where the upstream manifests are available. I recommend implementing it there rather than making `validate_manifest()` depend on filesystem state.

First, inspect the current corpus package and reconstruction contracts:

```bash
find src/cics/corpus docs/reconstruction -maxdepth 2 -type f -print | sort
```

We'll use that inventory to select the next implementation point without disturbing the completed manifest layer.

## User

docs/reconstruction/CICS_ARCHITECTURE_RECONSTRUCTION.md
docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
docs/reconstruction/CICS_COMPONENT_CONSOLIDATION_MATRIX.md
docs/reconstruction/CICS_EVIDENCE_INDEX.md
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md
docs/reconstruction/CICS_PROJECT_RECONSTRUCTION.md
docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
src/cics/corpus/__init__.py
src/cics/corpus/manifest.py
src/cics/corpus/__pycache__/__init__.cpython-314.pyc
src/cics/corpus/__pycache__/manifest.cpython-314.pyc

## Assistant

The corpus package currently contains only the manifest serializer/validator. There is no corpus-level resolver yet, so upstream reference resolution will be a new component rather than an extension of an existing workflow.

Before implementing it, I need the contract's exact requirements and the recorded consolidation status. Run:

```bash
grep -n -i -A12 -B4 -E 'lineage|input_manifest_refs|manifest_hash|manifest validation|corpus' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md
```

I'll use those requirements to define the resolver's inputs, validation behavior, and tests.

## User

docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-12-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-13-The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-14-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-15-- source identity inferred from filesystem paths;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:16:- document identity changing when a corpus moves;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-17-- independently sorted directory scans defining downstream row correspondence;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-18-- chunk identity encoded only in filenames;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-19-- embedding matrices with no durable row-to-chunk manifest;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-20-- vector loader/query disagreement over `chunk_id` type and meaning;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-21-- artifact state stored only in mutable sidecars without an append-only event model;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-22-- entity IDs regenerated from display names;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:23:- corpus taxonomies embedded directly in validation code;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-24-- generated runtime state being mistaken for authoritative source records.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-25-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-26-The canonical rule is:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-27-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-28-> **Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, filenames, array position, or mutable display names.**
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-29-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-30-## 2. Schema family
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-31-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-32-Canonical CICS requires the following schema family before source promotion:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-33-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-34-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-35-schemas/
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-46-├── artifact_event_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-47-└── entity_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-48-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-49-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:50:The source-tree design previously used broader placeholder names such as `corpus_metadata_v1.json`. This contract refines that placeholder into distinct source/document/message records because one schema cannot safely represent all three identity layers.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-51-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-52-Schema files already present during reconstruction are provisional until their field definitions and validators conform to this contract. The contract, not the mere existence of a JSON file, is the schema authority.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-53-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-54-## 3. Schema conventions
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-55-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-56-All canonical record schemas must follow these rules:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-57-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-58-- explicit `schema_id` field;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-59-- explicit `schema_version` integer;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-60-- `additionalProperties: false` unless a future schema explicitly documents an extension object;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-61-- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (`src_`, `doc_`, `msg_`, `node_`, `edge_`, `chk_`, `emb_`, `art_`, `ent_`);
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-62-- content hashes serialized separately from logical IDs;
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-84-- deterministic array ordering where the array is defined as order-insensitive;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-85-- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-86-- exactly one trailing newline at end of file.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-87-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:88:`manifest_hash` is BLAKE3 over the exact canonical manifest bytes.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-89-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-90-A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-91-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-92-## 5. Manifest ordering rule
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-93-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-94-Filesystem path sorting is rejected as canonical ordering.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-95-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-96-For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-97-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-98-- source manifest: `source_id`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-99-- document manifest: `document_id`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-100-- message manifest: `(document_id, source_order, message_id)`;
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-381-manifest_schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-382-manifest_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-383-record_schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-384-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:385:manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-386-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-387-producer_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-388-producer_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:389:input_manifest_refs
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-390-policy_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-391-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-392-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:393:For the six intake manifest families, `manifest_id` uses the `mft_` namespace and the identity projection defined in the identity contract. `manifest_hash` is the BLAKE3 hash of the exact canonical JSONL bytes.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-394-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:395:Each `input_manifest_refs` item contains `manifest_family`, `manifest_id`, and `manifest_hash`. The array is deterministically ordered by family, manifest ID, and hash.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-396-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:397:For the source manifest, `input_manifest_refs` is empty because it is the registration boundary. Every derived manifest identifies its exact upstream manifest IDs and hashes.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-398-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:399:The metadata sidecar is not included in the JSONL `manifest_hash`. Its creation timestamp and producer observations do not participate in `manifest_id`.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-400-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-401-The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The graph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-402-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-403-## 10. `chunk_record_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-404-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-405-A chunk record is the canonical handoff between normalized source content and embedding generation.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-406-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-407-### Required fields
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-408-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-409-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-410-schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-411-schema_version
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-475-The metadata record requires:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-476-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-477-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-478-manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:479:manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-480-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-481-record_schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:482:source_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:483:document_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:484:message_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-485-chunker_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-486-chunker_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-487-chunk_policy_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-488-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-489-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-490-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-491-`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-492-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-493-A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-494-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-495-## 12. `embedding_manifest_record_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-496-
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-541-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-542-embedding_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-543-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-544-chunk_manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:545:chunk_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:546:embedding_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-547-model_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-548-model_revision
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-549-vector_dimension
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-550-vector_dtype
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-551-embedding_policy_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-552-implementation_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-553-implementation_version
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-554-completed
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-555-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-556-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-557-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-558-`completed` is only true after:
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-622-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-623-vector_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-624-vector_payload_schema_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-625-chunk_manifest_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:626:chunk_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-627-embedding_build_id
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:628:embedding_manifest_hash
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-629-collection_logical_name
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-630-vector_dimension
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-631-distance_metric
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-632-record_count
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-633-created_at_utc
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-634-status
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-635-```
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-636-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-637-Deployment-specific host, port, container ID, physical collection UUID, or filesystem state may be recorded separately but does not participate in portable data identity unless required by a future receipt version.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-638-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-639-## 16. `artifact_metadata_v1`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-640-
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-824-Records are ordered by immutable `entity_id`.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-825-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-826-Aliases and display-name changes may alter registry hash/version but must not alter entity IDs.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-827-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:828:## 21. Corpus taxonomy and classification
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-829-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:830:R3’s recovered `section`, `authority_level`, `language`, and `project` fields remain useful concepts, but the recovered engineering-corpus enum set is not universal CICS schema authority.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-831-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-832-Canonical policy therefore distinguishes:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-833-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-834-- structural identity/provenance fields defined in schemas;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:835:- corpus-specific classification vocabularies defined by versioned processing policy.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-836-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:837:A chunk/source/document schema may contain values such as `section` or `language`, but validation against a particular allowed vocabulary belongs to the selected corpus policy version unless the vocabulary is truly universal.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-838-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-839-This prevents the 28-section engineering taxonomy from becoming a permanent hard-coded requirement for chat corpora or future source types.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-840-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-841-## 22. Content location and runtime locator records
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-842-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-843-Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-844-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-845-CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, for example:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-846-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-847-```text
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-848-source_id -> /mounted/archive/file.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-849-chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1015-### R3 `audit_report.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1016-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1017-Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1018-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1019:### R2 `chunk_chat_corpus.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1020-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1021-Adapt it to consume normalized message/document manifests and emit `chunk_record_v1`; do not preserve filename-derived identity or destructive directory clearing as the contract.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1022-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1023-### R2 `create_embeddings.py`
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1024-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1025-Adapt it to consume `chunks_manifest.jsonl` and emit `embedding_manifest_record_v1` plus build metadata. Filesystem sorting is removed as row authority.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1026-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1027-### R2 Qdrant loader
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1028-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1029-Adapt it to validate embedding/chunk manifests and emit `vector_payload_v1` payloads. Absolute `chunk_path` is not canonical payload identity.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1030-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1031-### R2 query
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1050-schemas/message_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1051-schemas/conversation_graph_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1052-schemas/graph_node_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1053-schemas/graph_edge_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1054:    -> src/cics/corpus/manifest.py + validation.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1055-       src/cics/graph/validation.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1056-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1057-schemas/chunk_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1058:    -> src/cics/corpus/chat_chunking.py + manifest.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1059-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1060-schemas/embedding_manifest_record_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1061-    -> src/cics/embeddings/generator.py + manifest.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1062-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1063-schemas/vector_payload_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1064-    -> src/cics/vector/interface.py + qdrant_store.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1065-       src/cics/retrieval/query.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1066-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1067-schemas/artifact_metadata_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1068-schemas/artifact_event_v1.json
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1069-    -> src/cics/artifacts/metadata.py + service.py + reporting.py
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1070-
--
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1090-- embedding rows explicitly bind `row_index` to `chunk_id`;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1091-- vector loader/query share exactly one payload schema;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1092-- artifact current state is separate from append-only audit events;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1093-- entity IDs are immutable declared keys, not display-name slugs;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1094:- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1095-- full structural, referential, sequence, and integrity validation exists before downstream processing;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1096-- runtime locators/state remain separate from portable manifests.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1097-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1098-### Graph implementation status
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1099-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1100-The current `validate_conversation_graph` implementation validates a strict, resolved parent/child tree projection: one root, reciprocal parent/child references, complete reachability, and no cycles. It does not yet validate the general graph-edge record family or unresolved/ambiguous endpoints. The graph-edge schema, document-scoped edge identity helper, and schema tests now exist. Parser emission of graph-edge records and an edge-integrity validator remain unimplemented. Full export-domain graph preservation and the source-promotion gate remain blocked until those pieces exist and are tested.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1101-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1102-## 30. Gate after this document
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1103-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1104-With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin **controlled source promotion** from the KEEP/ADAPT donor set.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1105-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1106-Promotion must still follow dependency order:
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1107-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1108-1. canonical configuration/provenance foundation;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1109-2. schema files and validation infrastructure;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:1110:3. R3 corpus-control foundation;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1111-4. R1 artifact lifecycle;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1112-5. R2 chat chunking;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1113-6. R2 embeddings;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1114-7. R2 vector/retrieval;
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1115-8. R2 registry.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1116-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1117-No missing feature should be invented merely to make the promoted donor code appear complete. After salvageable donor implementation is consolidated and tested, remaining gaps are reassessed as actual rebuild work.
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1118-
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md-1119-The repository already contains a limited canonical `src/` foundation, including provenance identity and graph-tree validation. This document does not authorize wholesale donor promotion; each additional donor component remains gated by the dependency order and acceptance criteria above.
--
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-24-| Raw chat imports | March pipeline used 157 sources for an initial 7,537 chunks, then 156 sources for 11,659 rebuilt chunks; E28 later reports 194 sources | Historically demonstrated at 156/11,659; 194-source state only reported [E07, E28] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-25-| Chat chunker | Recovered 10,426-byte language-aware Python script, hard-coded XPS paths, file-per-chunk output | Confirmed source; partial contract [R2] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-26-| Chat embeddings | `nomic-ai/nomic-embed-text-v1.5`, float32 `(11659, 768)`, roughly 35 MB | Reported complete, not present as a validated canonical runtime snapshot [E07] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-27-| Chat vector collection | Qdrant collection `chat_rag`, cosine, 768 dimensions, 11,659 points; optimizer initially showed 10,500 indexed vectors | Historically demonstrated/reported [E07] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:28:| Later chat corpus claim | 194 sources, 13,600 chunks, `(13600,768)`, indexed with traceability | Later report only; contradicts/revises earlier count without preserved rebuild evidence [E28] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-29-| Chat loader | Initial minimal loader plus recovered metadata-rich loader; batched 500 after large upsert failed | Confirmed source and historical test [E07, R2] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-30-| Chat query | Search produced relevant text historically | Historical demonstration, but recovered source incompatible with later loader payload [E07, R2] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:31:| Coding chunks | Exactly 294,376 `.txt` chunks, about 1.2 GB, source corpus about 4 GB | Reported and checked in transcripts [E04-E07, E12] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-32-| Coding embeddings | Float32 `(294376,768)`, 904,323,200 bytes | Reported complete after a previously incomplete allocation [E12] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-33-| Coding Qdrant | At milestone time only one test point; no complete interactive coding collection demonstrated | Incomplete [E12-E13] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-34-| Artifact writer/parser | `write_file.py`, `parse_and_write.py`, input/path helpers; multiline parsing tests shown | Confirmed source and historically demonstrated in donor baseline [E10-E11, R1]; canonical lifecycle integration remains pending |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-35-| Artifact lifecycle | stage, approve, reject, promote, status, list, summarize, delete, purge, metadata/state helpers | Confirmed source; multiple successful isolated tests; not integrated [E10-E11, R1] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-36-| Policy loader | Source and `roots.json` exist; roots hard-code `/home/deck/cics` | Confirmed source, incomplete/unclear integration [R1] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-37-| Open WebUI/Ollama | Open WebUI container and Ollama connectivity to `qwen2.5:3b` reported on XPS; UI reset previously lost state | Historically demonstrated; deployment not reproducible from repo [E08-E11, E27] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-38-| Cloud provider model/API | OpenAI API use discussed/configured in UI | Partial/manual; no portable orchestration service [E08-E11] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-39-| Automated orchestrator | User/local/cloud protocol specified | Designed only; no end-to-end implementation found [E25-E27, R1-R3] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-40-| Project extraction | `extract_projects.py`, normalize, qualify outputs exist | Implemented experiment rejected because regex produced thousands of false projects [E15-E16, R2] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-41-| Authoritative registry | `build_authoritative_registry.py` recovered | Defective: `IndentationError` at line 276; no successful final run demonstrated [R2] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-42-| Entity schema | `schemas/entity_schema.json` recovered | Confirmed source; not demonstrated as the governing end-to-end schema [R2] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:43:| Deterministic control layer | Six Python tools, config, metadata schema, two-entry source manifest and audit outputs | Confirmed source; synthetic fixture tests reported; full corpus run absent [E13-E23, R3] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:44:| Engineering corpus acquisition | Imported `cics_v2` contains 672,937 files and 27,730,830,331 ordinary bytes across broad source families | Confirmed forensic data; corpus evidence, not working CICS source [R4 and recovery manifest] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-45-| Self-optimizing loop | Discussed feedback/quality architecture | Designed only; no operational autonomous loop [E24] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-46-| PEIS integration | CICS knowledge substrate / future PEIS orchestration relationship discussed | Conceptual dependency only; projects remain separate [E14, E20-E24] |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-47-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-48-## Current canonical repository checkpoint (2026-11-28)
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-49-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-50-The following progress is evidenced by the current canonical repository, not inferred from the historical donor trees:
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-51-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-52-| Area | Current evidence | Status |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-53-|---|---|---|
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-54-| Configuration | Required sections/keys, TOML validity, types, and bounds fail closed; chunking, embedding, vector-store, and composed processing-policy projections are covered by unit tests. Deployment-only paths, hosts, ports, and device selection are excluded from the semantic projection. | Implemented and unit-tested in commit `65ce216` |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-55-| Canonical schema registry | `src/cics/schemas.py` registers and loads all 12 canonical schemas, checks each schema against Draft 2020-12, and validates records with format checking and deterministic error reporting. | Implemented and unit-tested in commit `65ce216` |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:56:| Native ChatGPT export ingestion | `src/cics/ingestion/chatgpt_export.py` parses exact UTF-8 JSON bytes, preserves source provenance and original content metadata, projects message text under an explicit policy, and emits canonical source/document/message/graph/node/edge records. | Implemented; synthetic regression suite and 28-export corpus validation completed |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:57:| Graph integrity | Parsed graph records are checked against conversation-graph, mapping-tree, and edge integrity validators; structural nodes and native edge order are preserved. | Implemented and exercised by parser tests and corpus validation |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-58-| Test baseline | Full project suite: 117 passed. `git diff --check` passed before commit; post-push worktree was clean and `main` matched `origin/main`. | Confirmed at commit `65ce216` |
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-59-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-60-This checkpoint does not establish a complete CICS runtime or acceptance of downstream processing. In particular, it does not authorize or imply that chunking, embedding generation, Qdrant loading, or retrieval has begun.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-61-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-62-## Recovered source trees
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-63-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-64-### R1: artifact/governance prototype
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-65-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-66-`/home/deck/Old-Drive-Import/Additional-Top-Level/Project_repositories/cics/`
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-67-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-68-Relevant project code consists of 19 top-level Python modules plus two early scripts, JSON policy/path files, command notes, and prototype staged/committed artifacts. The tree is 4.42 GB and 45,310 files because it also contains corpora and acquired repositories. It is not a clean source checkout.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-69-
--
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-73-- hard-coded `/home/deck/cics` roots;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-74-- stale Windows `D:\...` path configuration;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-75-- generated prototype artifacts mixed with source;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-76-- early `create_embeddings.py` is a 927-byte placeholder, conflicting with the later 13,072-byte implementation in R2;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:77:- alternate parser lineage includes hard-coded user-specific paths.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-78-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-79-### R2: RAG implementation/runtime tree
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-80-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-81-`/home/deck/Old-Drive-Import/Additional-Top-Level/Project_repositories/rag_project/cics/`
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-82-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-83-The relevant source includes chat/coding chunkers, the real SentenceTransformer embedding script, dimension guard, chat loader/query, failed project-extraction pipeline, registry builder, and entity schema. The 1.64 GB/289,403-file tree also contains generated chunks/metadata, Qdrant state, a virtual environment, logs, trash, and runtime checkpoints.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-84-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-85-Static inspection of the project-source candidates found 38 of 39 Python files parse successfully across R1, R2, and R3. `build_authoritative_registry.py` is the sole parse failure. Parsing is not proof of runtime correctness.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-86-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-87-Additional known defects:
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-88-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-89-- metadata-rich loader emits string chunk IDs while query casts them to integers;
--
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-99-Contains `audit_report.py`, `determinism_verifier.py`, `directory_builder.py`, `hashing.py`, `manifest_builder.py`, `metadata_validator.py`, a 5,769-byte config, a metadata schema, and a two-record sample manifest. Transcript evidence reports a successful synthetic two-file build/audit/determinism run. [E13-E23]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-100-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-101-Known gaps:
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-102-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:103:- no demonstrated full run against the acquired corpus;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-104-- directory builder had a reported structural defect;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-105-- validator coverage was partial;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:106:- absolute paths are required and document IDs are hashes of absolute paths, so moving a corpus changes identity;
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-107-- strict extension handling would require explicit operational policy for real heterogeneous sources.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-108-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:109:### R4/R5: corpus trees
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-110-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-111-R4 (`cics_v2`) is 27.73 GB and 672,937 files. R5 (`rag_sources`) is 4.07 GB and 46,537 files. Forensic comparison shows R4 is mostly a distinct expanded acquisition, not a simple next version of R5 or R1. It contains third-party repositories, virtual environments, and generated material and must not be promoted wholesale as CICS source.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-112-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-113-## Reported failures and operational problems
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-114-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-115-- Initial unbatched Qdrant upsert failed; batches of 500 worked. [E07]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-116-- Embedding array allocation was initially mistaken for completion; later validation corrected the status. [E12]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-117-- Project-name regex extraction generated widespread false positives; the approach was abandoned. [E15-E16]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:118:- Engineering corpus acquisition encountered `rsync` code 23/I/O failures, a WDBlack cable problem, full `/tmp`, and shell-variable loss. [E17-E23]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:119:- Corpus completeness criteria drifted between fixed source lists and per-domain heuristics, leaving final acceptance unresolved. [E17-E23]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-120-- Open WebUI database reset erased prompts/chats/tools/UI state. [E10-E11]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-121-- Open WebUI/API connectivity was mistaken at times for automated orchestration; recovered evidence does not show the latter. [E25-E28]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-122-- IP address and service placement changed during setup, leaving earlier instructions stale. [E04-E11, E27]
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-123-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-124-## What was not demonstrated
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-125-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-126-- A fresh-machine, one-command CICS deployment.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-127-- A canonical source registry for the raw chat set.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-128-- Stable chunk identity across path moves and rebuilds.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:129:- A fully indexed and queryable Engineering RAG corpus.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-130-- A working authoritative project registry.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:131:- Decision/task/claim/contradiction/timeline extraction at corpus scale.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-132-- An integrated governed artifact flow from retrieval through model collaboration to approval.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-133-- Automated enforcement of the user/local/cloud turn protocol.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-134-- End-to-end tests, restore tests, security tests, or reproducible backup procedures.
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-135-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-136-## Current implementation conclusion
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md-137-
docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md:138:“Partially implemented” remains the strongest defensible overall status. The canonical repository now has validated configuration and schema foundations plus a corpus-tested ChatGPT ingestion/graph layer, but the complete governed continuity workflow and its downstream processing stages are not yet integrated or operational.

## Assistant

The contract clarifies the next step. We should not build a filesystem-based manifest resolver.

The required work is a **corpus-level referential integrity validator**, consistent with the documented architecture:

- Verify that every declared upstream manifest reference matches the supplied upstream manifest's family, `manifest_id`, and `manifest_hash`.
- Validate cross-manifest record references, especially graph-node message references.
- Validate graph-edge endpoints against graph nodes while preserving unresolved and ambiguous endpoint evidence.
- Keep physical file locations outside portable manifest identity.

The reconstruction contract explicitly identifies `src/cics/corpus/validation.py` as the next component alongside `manifest.py`. This is the appropriate implementation target.

Before writing it, inspect the actual record schemas and existing graph validator interfaces:

```bash
for f in schemas/{source,document,message,conversation_graph,graph_node,graph_edge}_record_v1.json src/cics/graph/validation.py; do echo "===== $f ====="; sed -n '1,240p' "$f"; done
```

This keeps the validator aligned with the existing record fields and avoids inventing reference semantics.

## User

===== schemas/source_record_v1.json =====
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Source Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.source_record.v1"},
    "schema_version": {"const": 1},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "source_format": {"type": "string", "minLength": 1},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "byte_length": {"type": "integer", "minimum": 0},
    "media_type": {"type": "string", "minLength": 1},
    "observed_name": {"type": "string", "minLength": 1},
    "created_at_source": {"type": "string", "format": "date-time"},
    "registration_notes": {"type": "string"}
  },
  "required": ["schema_id", "schema_version", "source_id", "source_format", "content_hash", "byte_length"],
  "additionalProperties": false
}
===== schemas/document_record_v1.json =====
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Document Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.document_record.v1"},
    "schema_version": {"const": 1},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "document_type": {"type": "string", "minLength": 1},
    "parser_id": {"type": "string", "minLength": 1},
    "parser_version": {"type": "string", "minLength": 1},
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {"type": "string", "minLength": 1},
        "value": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    "native_document_id": {"type": "string", "minLength": 1},
    "title": {"type": "string"},
    "created_at": {"type": "string", "format": "date-time"},
    "updated_at": {"type": "string", "format": "date-time"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "document_id", "source_id", "document_type", "parser_id", "parser_version", "source_locator"],
  "additionalProperties": false
}
===== schemas/message_record_v1.json =====
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Message Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.message_record.v1"},
    "schema_version": {"const": 1},
    "message_id": {"type": "string", "pattern": "^msg_[a-f0-9]{64}$"},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "source_order": {"type": "integer", "minimum": 0},
    "role": {"type": "string", "minLength": 1},
    "content": {"type": "string"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {"type": "string", "minLength": 1},
        "value": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    "parser_id": {"type": "string", "minLength": 1},
    "parser_version": {"type": "string", "minLength": 1},
    "native_message_id": {"type": "string", "minLength": 1},
    "created_at": {"type": "string", "format": "date-time"},
    "author_name": {"type": "string"},
    "content_type": {"type": "string", "minLength": 1},
    "parent_message_id": {"type": ["string", "null"], "pattern": "^msg_[a-f0-9]{64}$"},
    "branch_id": {"type": ["string", "null"]},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "message_id", "document_id", "source_order", "role", "content", "content_hash", "source_locator", "parser_id", "parser_version"],
  "additionalProperties": false
}
===== schemas/conversation_graph_record_v1.json =====

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Conversation Graph Record v1",
  "type": "object",
  "properties": {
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
      "type": ["string", "null"],
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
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
  },
  "required": [
    "schema_id",
    "schema_version",
    "document_id",
    "current_node_id",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}
===== schemas/graph_node_record_v1.json =====

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Graph Node Record v1",
  "type": "object",
  "properties": {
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
      "type": ["string", "null"],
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
      "type": ["string", "null"],
      "pattern": "^msg_[a-f0-9]{64}$"
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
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
  },
  "required": [
    "schema_id",
    "schema_version",
    "node_id",
    "document_id",
    "native_node_id",
    "parent_node_id",
    "child_node_ids",
    "message_id",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}
===== schemas/graph_edge_record_v1.json =====
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Graph Edge Record v1",
  "type": "object",
  "properties": {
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
      "required": ["locator_type", "value"],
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
  },
  "$defs": {
    "endpoint": {
      "type": "object",
      "properties": {
        "native_node_id": {
          "type": "string",
          "minLength": 1
        },
        "node_id": {
          "type": ["string", "null"],
          "pattern": "^node_[a-f0-9]{64}$"
        },
        "resolution_status": {
          "type": "string",
          "enum": ["resolved", "unresolved", "ambiguous"]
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
  },
  "required": [
    "schema_id",
    "schema_version",
    "edge_id",
    "document_id",
    "relationship_type",
    "source_endpoint",
    "target_endpoint",
    "edge_ordinal",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}
===== src/cics/graph/validation.py =====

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
