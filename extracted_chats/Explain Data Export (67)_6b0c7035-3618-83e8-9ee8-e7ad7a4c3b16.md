# Explain Data Export (67)

- Conversation ID: `6b0c7035-3618-83e8-9ee8-e7ad7a4c3b16`
- Exported: 2026-12-08T22:04:59.744Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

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

## User

F.FFF                                                                                                                                                [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_accepts_complete_corpus \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_accepts_complete_corpus(): \
\>       validate_corpus(build_corpus()) \
&#x20;\
**tests/unit/test_corpus_validation.py**:183:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
manifests = {'sources': ({'manifest_id': 'mft_947cef11a9ba3cc8303d5b2d238b0b8bf58929d0e02bda84dec4f54a55965619', 'manifest_schema\_...,"source_locator":{"loc\
ator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...} \
schema_root = None \
&#x20;\
&#x20;   def validate_corpus( \
&#x20;       manifests: Mapping[str, tuple[Mapping[str, Any], bytes]], \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate all six intake manifests and their cross-family references. \
&#x20;    \
&#x20;       \`\`manifests\`\` maps each manifest family to \`\`(metadata, JSONL bytes)\`\`. \
&#x20;       Every family is required. The function validates exact lineage against \
&#x20;       the supplied upstream manifests before checking record references. \
&#x20;       """ \
&#x20;       errors: list[str] = [] \
&#x20;       expected_families = set(MANIFEST_FAMILIES) \
&#x20;       supplied_families = set(manifests) \
&#x20;    \
&#x20;       for family in sorted(expected_families - supplied_families): \
&#x20;           errors.append(f"Missing required {family} manifest") \
&#x20;       for family in sorted(supplied_families - expected_families): \
&#x20;           errors.append(f"Unknown manifest family {family!r}") \
&#x20;       if errors: \
&#x20;           raise CorpusValidationError(errors) \
&#x20;    \
&#x20;       metadata_by_family: dict[str, Mapping[str, Any]] = {} \
&#x20;       records_by_family: dict[str, list[dict[str, Any]]] = {} \
&#x20;    \
&#x20;       for family in MANIFEST_FAMILIES: \
&#x20;           metadata, data = manifests[family] \
&#x20;           try: \
&#x20;               validate_manifest(metadata, data, family, schema_root=schema_root) \
&#x20;               metadata_by_family[family] = metadata \
&#x20;               records_by_family[family] = \_records_from_jsonl(data) \
&#x20;           except (ManifestValidationError, UnicodeDecodeError, json.JSONDecodeError) as exc: \
&#x20;               errors.append(f"{family} manifest is invalid: {exc}") \
&#x20;    \
&#x20;       if errors: \
\>           raise CorpusValidationError(errors) \
**E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:** \
**E           - graph_nodes manifest is invalid: input_manifest_refs are not canonically ordered** \
**E           - graph_edges manifest is invalid: input_manifest_refs are not canonically ordered** \
&#x20;\
**src/cics/corpus/validation.py**:90: CorpusValidationError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_rejects_upstream_manifest_identity_mismatch \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_rejects_upstream_manifest_identity_mismatch(): \
&#x20;       manifests = build_corpus() \
&#x20;       metadata, data = manifests["documents"] \
&#x20;       metadata = dict(metadata) \
&#x20;       refs = [dict(ref) for ref in metadata["input_manifest_refs"]] \
&#x20;       refs[0]["manifest_id"] = "mft\_" + "f" \* 64 \
&#x20;       metadata["input_manifest_refs"] = refs \
&#x20;       metadata["manifest_id"] = manifest_id( \
&#x20;           manifest_schema_id=metadata["manifest_schema_id"], \
&#x20;           manifest_version=metadata["manifest_version"], \
&#x20;           record_schema_id=metadata["record_schema_id"], \
&#x20;           manifest_hash=metadata["manifest_hash"], \
&#x20;           input_manifest_refs=refs, \
&#x20;           policy_hash=metadata["policy_hash"], \
&#x20;       ) \
&#x20;       manifests["documents"] = (metadata, data) \
&#x20;    \
&#x20;       try: \
\>           validate_corpus(manifests) \
&#x20;\
**tests/unit/test_corpus_validation.py**:216:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
manifests = {'sources': ({'manifest_id': 'mft_947cef11a9ba3cc8303d5b2d238b0b8bf58929d0e02bda84dec4f54a55965619', 'manifest_schema\_...,"source_locator":{"loc\
ator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...} \
schema_root = None \
&#x20;\
&#x20;   def validate_corpus( \
&#x20;       manifests: Mapping[str, tuple[Mapping[str, Any], bytes]], \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate all six intake manifests and their cross-family references. \
&#x20;    \
&#x20;       \`\`manifests\`\` maps each manifest family to \`\`(metadata, JSONL bytes)\`\`. \
&#x20;       Every family is required. The function validates exact lineage against \
&#x20;       the supplied upstream manifests before checking record references. \
&#x20;       """ \
&#x20;       errors: list[str] = [] \
&#x20;       expected_families = set(MANIFEST_FAMILIES) \
&#x20;       supplied_families = set(manifests) \
&#x20;    \
&#x20;       for family in sorted(expected_families - supplied_families): \
&#x20;           errors.append(f"Missing required {family} manifest") \
&#x20;       for family in sorted(supplied_families - expected_families): \
&#x20;           errors.append(f"Unknown manifest family {family!r}") \
&#x20;       if errors: \
&#x20;           raise CorpusValidationError(errors) \
&#x20;    \
&#x20;       metadata_by_family: dict[str, Mapping[str, Any]] = {} \
&#x20;       records_by_family: dict[str, list[dict[str, Any]]] = {} \
&#x20;    \
&#x20;       for family in MANIFEST_FAMILIES: \
&#x20;           metadata, data = manifests[family] \
&#x20;           try: \
&#x20;               validate_manifest(metadata, data, family, schema_root=schema_root) \
&#x20;               metadata_by_family[family] = metadata \
&#x20;               records_by_family[family] = \_records_from_jsonl(data) \
&#x20;           except (ManifestValidationError, UnicodeDecodeError, json.JSONDecodeError) as exc: \
&#x20;               errors.append(f"{family} manifest is invalid: {exc}") \
&#x20;    \
&#x20;       if errors: \
\>           raise CorpusValidationError(errors) \
**E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:** \
**E           - graph_nodes manifest is invalid: input_manifest_refs are not canonically ordered** \
**E           - graph_edges manifest is invalid: input_manifest_refs are not canonically ordered** \
&#x20;\
**src/cics/corpus/validation.py**:90: CorpusValidationError \
&#x20;\
During handling of the above exception, another exception occurred: \
&#x20;\
&#x20;   def test_rejects_upstream_manifest_identity_mismatch(): \
&#x20;       manifests = build_corpus() \
&#x20;       metadata, data = manifests["documents"] \
&#x20;       metadata = dict(metadata) \
&#x20;       refs = [dict(ref) for ref in metadata["input_manifest_refs"]] \
&#x20;       refs[0]["manifest_id"] = "mft\_" + "f" \* 64 \
&#x20;       metadata["input_manifest_refs"] = refs \
&#x20;       metadata["manifest_id"] = manifest_id( \
&#x20;           manifest_schema_id=metadata["manifest_schema_id"], \
&#x20;           manifest_version=metadata["manifest_version"], \
&#x20;           record_schema_id=metadata["record_schema_id"], \
&#x20;           manifest_hash=metadata["manifest_hash"], \
&#x20;           input_manifest_refs=refs, \
&#x20;           policy_hash=metadata["policy_hash"], \
&#x20;       ) \
&#x20;       manifests["documents"] = (metadata, data) \
&#x20;    \
&#x20;       try: \
&#x20;           validate_corpus(manifests) \
&#x20;       except CorpusValidationError as exc: \
\>           assert any("manifest_id mismatch" in error for error in exc.errors) \
**E           assert False** \
**E            +  where False = any(\<generator object test_rejects_upstream_manifest_identity_mismatch.\<locals>.\<genexpr> at 0x7fa4b2869cb0>)** \
&#x20;\
**tests/unit/test_corpus_validation.py**:218: AssertionError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_rejects_document_with_unknown_source \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_rejects_document_with_unknown_source(): \
&#x20;       manifests = build_corpus() \
&#x20;       metadata, data = manifests["documents"] \
&#x20;       records = [ \
&#x20;           { \
&#x20;               \*\*record, \
&#x20;               "source_id": "src\_" + "f" \* 64, \
&#x20;           } \
\>           for record in \_\_import\_\_("json").loads(line) \
&#x20;                                                  ^^^^ \
&#x20;           for line in data.decode().splitlines() \
&#x20;       ] \
**E       NameError: name 'line' is not defined** \
&#x20;\
**tests/unit/test_corpus_validation.py**:231: NameError \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_accepts_unresolved_graph_endpoint_and_preserves_evidence \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_accepts_unresolved_graph_endpoint_and_preserves_evidence(): \
&#x20;       manifests = build_corpus(unresolved_edge=True) \
\>       validate_corpus(manifests) \
&#x20;\
**tests/unit/test_corpus_validation.py**:261:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
manifests = {'sources': ({'manifest_id': 'mft_947cef11a9ba3cc8303d5b2d238b0b8bf58929d0e02bda84dec4f54a55965619', 'manifest_schema\_...,"source_locator":{"loc\
ator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...} \
schema_root = None \
&#x20;\
&#x20;   def validate_corpus( \
&#x20;       manifests: Mapping[str, tuple[Mapping[str, Any], bytes]], \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate all six intake manifests and their cross-family references. \
&#x20;    \
&#x20;       \`\`manifests\`\` maps each manifest family to \`\`(metadata, JSONL bytes)\`\`. \
&#x20;       Every family is required. The function validates exact lineage against \
&#x20;       the supplied upstream manifests before checking record references. \
&#x20;       """ \
&#x20;       errors: list[str] = [] \
&#x20;       expected_families = set(MANIFEST_FAMILIES) \
&#x20;       supplied_families = set(manifests) \
&#x20;    \
&#x20;       for family in sorted(expected_families - supplied_families): \
&#x20;           errors.append(f"Missing required {family} manifest") \
&#x20;       for family in sorted(supplied_families - expected_families): \
&#x20;           errors.append(f"Unknown manifest family {family!r}") \
&#x20;       if errors: \
&#x20;           raise CorpusValidationError(errors) \
&#x20;    \
&#x20;       metadata_by_family: dict[str, Mapping[str, Any]] = {} \
&#x20;       records_by_family: dict[str, list[dict[str, Any]]] = {} \
&#x20;    \
&#x20;       for family in MANIFEST_FAMILIES: \
&#x20;           metadata, data = manifests[family] \
&#x20;           try: \
&#x20;               validate_manifest(metadata, data, family, schema_root=schema_root) \
&#x20;               metadata_by_family[family] = metadata \
&#x20;               records_by_family[family] = \_records_from_jsonl(data) \
&#x20;           except (ManifestValidationError, UnicodeDecodeError, json.JSONDecodeError) as exc: \
&#x20;               errors.append(f"{family} manifest is invalid: {exc}") \
&#x20;    \
&#x20;       if errors: \
\>           raise CorpusValidationError(errors) \
**E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:** \
**E           - graph_nodes manifest is invalid: input_manifest_refs are not canonically ordered** \
**E           - graph_edges manifest is invalid: input_manifest_refs are not canonically ordered** \
&#x20;\
**src/cics/corpus/validation.py**:90: CorpusValidationError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_corpus_validation.py::**test_accepts_complete_corpus** - cics.corpus.validation.CorpusValidationError: Corpus validation failed: \
FAILED tests/unit/test_corpus_validation.py::**test_rejects_upstream_manifest_identity_mismatch** - assert False \
FAILED tests/unit/test_corpus_validation.py::**test_rejects_document_with_unknown_source** - NameError: name 'line' is not defined \
FAILED tests/unit/test_corpus_validation.py::**test_accepts_unresolved_graph_endpoint_and_preserves_evidence** - cics.corpus.validation.CorpusValidationError: C\
orpus validation failed: \
**4 failed**, 1 passed in 0.98s\
&#x20;\
&#x20;

## Assistant

The failures identify two fixture defects, not a failure in the corpus validator:

1. `graph_nodes` and `graph_edges` lineage references are built in dependency order, but the manifest contract requires canonical sorting by `(manifest_family, manifest_id, manifest_hash)`.
2. The unknown-source test has its JSONL parsing comprehension reversed, causing the `NameError`.

The identity-mismatch test is also being masked by the first defect. Correct both fixture issues, then rerun the tests.

Run this single command:

```bash
python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_corpus_validation.py")
text = path.read_text()

old_refs = '''        refs = [
            {
                "manifest_family": upstream,
                "manifest_id": manifests[upstream][0]["manifest_id"],
                "manifest_hash": manifests[upstream][0]["manifest_hash"],
            }
            for upstream in upstream_families
        ]
'''
new_refs = '''        refs = sorted(
            [
                {
                    "manifest_family": upstream,
                    "manifest_id": manifests[upstream][0]["manifest_id"],
                    "manifest_hash": manifests[upstream][0]["manifest_hash"],
                }
                for upstream in upstream_families
            ],
            key=lambda ref: (
                ref["manifest_family"],
                ref["manifest_id"],
                ref["manifest_hash"],
            ),
        )
'''
old_records = '''    records = [
        {
            **record,
            "source_id": "src_" + "f" * 64,
        }
        for record in __import__("json").loads(line)
        for line in data.decode().splitlines()
    ]
'''
new_records = '''    import json
    records = [
        {
            **json.loads(line),
            "source_id": "src_" + "f" * 64,
        }
        for line in data.decode().splitlines()
    ]
'''

for old, new, label in (
    (old_refs, new_refs, "lineage reference construction"),
    (old_records, new_records, "unknown-source record construction"),
):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one {label} anchor; found {count}")
    text = text.replace(old, new)

path.write_text(text)
print("Updated both test fixtures.")
PY
```

Then run:

```bash
./.venv/bin/pytest -q tests/unit/test_corpus_validation.py
```

## User

Updated both test fixtures.

## Assistant

Run the focused test file now:

```bash
./.venv/bin/pytest -q tests/unit/test_corpus_validation.py
```

Send the result. I’ll address any remaining failures before expanding the test coverage.

## User

.....                                                                                                                                                [100%] \
**5 passed** in 1.07s\
&#x20;\
&#x20;

## Assistant

The initial corpus validation tests now pass: **5/5**. This confirms complete-bundle acceptance, missing-family rejection, upstream identity mismatch detection, unknown-source rejection, and preservation of unresolved edge evidence.

Next, we should expand coverage for cross-family integrity: message/document references, graph-node/message references, edge endpoint resolution, and missing graph records.

Add the next integrity tests. They exercise both rejection and acceptance paths, including ambiguous edge resolution and general graph topology (which must not be forced into a tree).

Run this command to append the tests and a fixture helper:

```bash
cat >> tests/unit/test_corpus_validation.py <<'PY'


def replace_family_records(manifests, family, records):
    """Replace one family's records and recompute its manifest identity."""
    metadata, _ = manifests[family]
    data = serialize_manifest_records(records, family)
    digest = manifest_hash(data)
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
    manifests[family] = (metadata, data)


def records_for(manifests, family):
    import json
    return [
        json.loads(line)
        for line in manifests[family][1].decode("utf-8").splitlines()
    ]


def test_rejects_message_with_unknown_document():
    manifests = build_corpus()
    messages = records_for(manifests, "messages")
    missing_document = "doc_" + "f" * 64
    messages[0]["document_id"] = missing_document
    messages[0]["message_id"] = message_id(missing_document, "message-1")
    replace_family_records(manifests, "messages", messages)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("references missing document" in error for error in exc.errors)
    else:
        raise AssertionError("Expected missing document failure")


def test_rejects_graph_node_with_unknown_message():
    manifests = build_corpus()
    nodes = records_for(manifests, "graph_nodes")
    nodes[0]["message_id"] = "msg_" + "f" * 64
    replace_family_records(manifests, "graph_nodes", nodes)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("message_id" in error and "missing" in error for error in exc.errors)
    else:
        raise AssertionError("Expected missing graph-node message failure")


def test_rejects_resolved_edge_endpoint_without_matching_node():
    manifests = build_corpus(unresolved_edge=True)
    edges = records_for(manifests, "graph_edges")
    document_identifier = edges[0]["document_id"]
    edges[0]["target_endpoint"] = {
        "native_node_id": "missing",
        "node_id": node_id(document_identifier, "missing"),
        "resolution_status": "resolved",
        "candidate_node_ids": [],
    }
    replace_family_records(manifests, "graph_edges", edges)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("missing node" in error.lower() for error in exc.errors)
    else:
        raise AssertionError("Expected missing resolved endpoint failure")


def test_accepts_ambiguous_edge_endpoint_with_candidates():
    manifests = build_corpus(unresolved_edge=True)
    edges = records_for(manifests, "graph_edges")
    nodes = records_for(manifests, "graph_nodes")
    edges[0]["target_endpoint"] = {
        "native_node_id": "ambiguous-native-id",
        "node_id": None,
        "resolution_status": "ambiguous",
        "candidate_node_ids": [nodes[0]["node_id"]],
    }
    replace_family_records(manifests, "graph_edges", edges)

    validate_corpus(manifests)


def test_accepts_general_graph_with_multiple_roots():
    manifests = build_corpus()
    nodes = records_for(manifests, "graph_nodes")
    document_identifier = nodes[0]["document_id"]
    nodes.append({
        **nodes[0],
        "node_id": node_id(document_identifier, "second-root"),
        "native_node_id": "second-root",
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": None,
    })
    replace_family_records(manifests, "graph_nodes", nodes)

    validate_corpus(manifests)


def test_rejects_graph_nodes_without_conversation_graph_record():
    manifests = build_corpus()
    replace_family_records(manifests, "conversation_graphs", [])

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any(
            "have no conversation graph record" in error
            for error in exc.errors
        )
    else:
        raise AssertionError("Expected missing conversation graph failure")
PY
```

Then run the focused suite:

```bash
./.venv/bin/pytest -q tests/unit/test_corpus_validation.py tests/unit/test_manifest.py tests/unit/test_graph_validation.py
```

## User

......F.FF..........................................................                                                                                 [100%]
========================================================================= FAILURES =========================================================================
_______________________________________________________ test_rejects_graph_node_with_unknown_message _______________________________________________________

    def test_rejects_graph_node_with_unknown_message():
        manifests = build_corpus()
        nodes = records_for(manifests, "graph_nodes")
        nodes[0]["message_id"] = "msg_" + "f" * 64
        replace_family_records(manifests, "graph_nodes", nodes)
    
        try:
>           validate_corpus(manifests)

tests/unit/test_corpus_validation.py:325: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

manifests = {'sources': ({'manifest_id': 'mft_947cef11a9ba3cc8303d5b2d238b0b8bf58929d0e02bda84dec4f54a55965619', 'manifest_schema_...,"source_locator":{"locator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...}
schema_root = None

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
>           raise CorpusValidationError(errors)
E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:
E           - graph_edges upstream graph_nodes manifest_id mismatch
E           - graph_edges upstream graph_nodes manifest_hash mismatch
E           - Document 'doc_75b7d192b30e6b985d78ba71d02165942b860c951e444ee870cdaf817cfba75a': Node 'node_2a0315abed422259e450d579d195e49d92be33a17b65df4ca51f153befad18cc' references missing message 'msg_ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff'

src/cics/corpus/validation.py:234: CorpusValidationError

During handling of the above exception, another exception occurred:

    def test_rejects_graph_node_with_unknown_message():
        manifests = build_corpus()
        nodes = records_for(manifests, "graph_nodes")
        nodes[0]["message_id"] = "msg_" + "f" * 64
        replace_family_records(manifests, "graph_nodes", nodes)
    
        try:
            validate_corpus(manifests)
        except CorpusValidationError as exc:
>           assert any("message_id" in error and "missing" in error for error in exc.errors)
E           assert False
E            +  where False = any(<generator object test_rejects_graph_node_with_unknown_message.<locals>.<genexpr> at 0x7f936d2018a0>)

tests/unit/test_corpus_validation.py:327: AssertionError
___________________________________________________ test_accepts_ambiguous_edge_endpoint_with_candidates ___________________________________________________

    def test_accepts_ambiguous_edge_endpoint_with_candidates():
        manifests = build_corpus(unresolved_edge=True)
        edges = records_for(manifests, "graph_edges")
        nodes = records_for(manifests, "graph_nodes")
        edges[0]["target_endpoint"] = {
            "native_node_id": "ambiguous-native-id",
            "node_id": None,
            "resolution_status": "ambiguous",
            "candidate_node_ids": [nodes[0]["node_id"]],
        }
        replace_family_records(manifests, "graph_edges", edges)
    
>       validate_corpus(manifests)

tests/unit/test_corpus_validation.py:364: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

manifests = {'sources': ({'manifest_id': 'mft_947cef11a9ba3cc8303d5b2d238b0b8bf58929d0e02bda84dec4f54a55965619', 'manifest_schema_...,"source_locator":{"locator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...}
schema_root = None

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
>           raise CorpusValidationError(errors)
E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:
E           - Document 'doc_75b7d192b30e6b985d78ba71d02165942b860c951e444ee870cdaf817cfba75a': Edge 'edge_f098c856cb38040c3c680a9ad01de041a08b00e90b6c563d25325e338756b9e6' does not match its canonical identity

src/cics/corpus/validation.py:234: CorpusValidationError
______________________________________________________ test_accepts_general_graph_with_multiple_roots ______________________________________________________

    def test_accepts_general_graph_with_multiple_roots():
        manifests = build_corpus()
        nodes = records_for(manifests, "graph_nodes")
        document_identifier = nodes[0]["document_id"]
        nodes.append({
            **nodes[0],
            "node_id": node_id(document_identifier, "second-root"),
            "native_node_id": "second-root",
            "parent_node_id": None,
            "child_node_ids": [],
            "message_id": None,
        })
        replace_family_records(manifests, "graph_nodes", nodes)
    
>       validate_corpus(manifests)

tests/unit/test_corpus_validation.py:381: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

manifests = {'sources': ({'manifest_id': 'mft_947cef11a9ba3cc8303d5b2d238b0b8bf58929d0e02bda84dec4f54a55965619', 'manifest_schema_...,"source_locator":{"locator_type":"test","value":"fixture"},"parser_id":"test-parser","parser_version":"1.0"}\n'), ...}
schema_root = None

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
>           raise CorpusValidationError(errors)
E           cics.corpus.validation.CorpusValidationError: Corpus validation failed:
E           - graph_edges upstream graph_nodes manifest_id mismatch
E           - graph_edges upstream graph_nodes manifest_hash mismatch

src/cics/corpus/validation.py:234: CorpusValidationError
================================================================= short test summary info ==================================================================
FAILED tests/unit/test_corpus_validation.py::test_rejects_graph_node_with_unknown_message - assert False
FAILED tests/unit/test_corpus_validation.py::test_accepts_ambiguous_edge_endpoint_with_candidates - cics.corpus.validation.CorpusValidationError: Corpus validation failed:
FAILED tests/unit/test_corpus_validation.py::test_accepts_general_graph_with_multiple_roots - cics.corpus.validation.CorpusValidationError: Corpus validation failed:
3 failed, 65 passed in 3.49s

## Assistant

The validator is correctly detecting stale lineage in the tests: changing `graph_nodes` changes its manifest identity, so the downstream `graph_edges` manifest must reference the new identity and hash.

There are two additional fixture corrections:
- The missing-message assertion expects wording the graph validator does not use.
- The ambiguous-endpoint test changes the endpoint's native ID but leaves the edge's deterministic ID unchanged.

Fix the shared fixture helper so it refreshes downstream lineage identities, and recompute the edge ID when changing its endpoint. Run:

```bash
python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_corpus_validation.py")
text = path.read_text()

start = text.index("def replace_family_records(")
end = text.index("\n\ndef records_for(", start)

replacement = '''def replace_family_records(manifests, family, records):
    """Replace records and refresh all downstream manifest lineage."""
    data = serialize_manifest_records(records, family)
    metadata, _ = manifests[family]
    metadata = dict(metadata)
    digest = manifest_hash(data)
    metadata["manifest_hash"] = digest
    metadata["record_count"] = len(records)
    manifests[family] = (metadata, data)

    dependency_order = (
        "sources",
        "documents",
        "messages",
        "conversation_graphs",
        "graph_nodes",
        "graph_edges",
    )
    for current_family in dependency_order:
        current_metadata, current_data = manifests[current_family]
        current_metadata = dict(current_metadata)
        refs = [
            {
                "manifest_family": ref["manifest_family"],
                "manifest_id": manifests[ref["manifest_family"]][0]["manifest_id"],
                "manifest_hash": manifests[ref["manifest_family"]][0]["manifest_hash"],
            }
            for ref in current_metadata["input_manifest_refs"]
        ]
        refs.sort(
            key=lambda ref: (
                ref["manifest_family"],
                ref["manifest_id"],
                ref["manifest_hash"],
            )
        )
        current_metadata["input_manifest_refs"] = refs
        current_metadata["manifest_id"] = manifest_id(
            manifest_schema_id=current_metadata["manifest_schema_id"],
            manifest_version=current_metadata["manifest_version"],
            record_schema_id=current_metadata["record_schema_id"],
            manifest_hash=current_metadata["manifest_hash"],
            input_manifest_refs=refs,
            policy_hash=current_metadata["policy_hash"],
        )
        manifests[current_family] = (current_metadata, current_data)
'''

text = text[:start] + replacement + text[end:]

old_assertion = 'assert any("message_id" in error and "missing" in error for error in exc.errors)'
new_assertion = 'assert any("references missing message" in error for error in exc.errors)'
if text.count(old_assertion) != 1:
    raise SystemExit("Missing-message assertion anchor not found exactly once")
text = text.replace(old_assertion, new_assertion)

old_endpoint = '''    edges[0]["target_endpoint"] = {
        "native_node_id": "ambiguous-native-id",
        "node_id": None,
        "resolution_status": "ambiguous",
        "candidate_node_ids": [nodes[0]["node_id"]],
    }
    replace_family_records(manifests, "graph_edges", edges)
'''
new_endpoint = '''    edges[0]["target_endpoint"] = {
        "native_node_id": "ambiguous-native-id",
        "node_id": None,
        "resolution_status": "ambiguous",
        "candidate_node_ids": [nodes[0]["node_id"]],
    }
    edges[0]["edge_id"] = edge_id(
        edges[0]["document_id"],
        relationship_type=edges[0]["relationship_type"],
        source_native_node_id=edges[0]["source_endpoint"]["native_node_id"],
        target_native_node_id="ambiguous-native-id",
        source_locator=edges[0]["source_locator"],
        edge_ordinal=edges[0]["edge_ordinal"],
    )
    replace_family_records(manifests, "graph_edges", edges)
'''
if text.count(old_endpoint) != 1:
    raise SystemExit("Ambiguous endpoint fixture anchor not found exactly once")
text = text.replace(old_endpoint, new_endpoint)

path.write_text(text)
print("Updated lineage refresh and graph fixture identities.")
PY
```

Then rerun the focused suite:

```bash
./.venv/bin/pytest -q tests/unit/test_corpus_validation.py tests/unit/test_manifest.py tests/unit/test_graph_validation.py
```

## User

....................................................................                                                                                 [100%] \
**68 passed** in 3.24s\
&#x20;\
&#x20;

## Assistant

The focused corpus, manifest, and graph suites now pass: **68/68**.

The tests confirm that downstream lineage is refreshed consistently, edge IDs are deterministic, unresolved and ambiguous endpoints preserve evidence, and general conversation graphs are not incorrectly constrained to tree topology.

Next, run the complete CICS test suite:

```bash
./.venv/bin/pytest -q
```

Once that passes, we'll run `git diff --check` and review the complete change set before treating this implementation stage as validated.

## User

.................................................................................................................................................... [ 83%] \
.............................                                                                                                                        [100%] \
**177 passed** in 4.42s\
&#x20;\
&#x20;

## Assistant

The full CICS suite passes: **177/177**. That is the current regression baseline for the identity, manifest, graph, and corpus-validation work.Run the final whitespace and working-tree checks:

```bash
git diff --check && git status --short
```

This verifies patch cleanliness and identifies every modified or newly added file without staging or committing anything.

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

## Assistant

`git diff --check` passed, and the working tree shows the expected CICS changes.

**Validation status**
- Focused suites: 68 passed.
- Full suite: 177 passed.
- Whitespace/error check: passed.
- Changes remain unstaged and uncommitted.

The working tree includes the identity and schema updates, manifest implementation, corpus validation, and associated tests. No commit or push has been made.

**Next:** review the complete diff—including the untracked corpus files—before accepting this implementation milestone.

## User

I was just thinking. another artifact that COULD be part of any work I'm doing is screen recording ALL my work, then saving those files. I imagine that would start hogging some serious hard drive space though

## Assistant

That could actually be a valuable addition to your work infrastructure. It would create a **visual activity record** alongside the code, documents, commits, logs, and other artifacts produced during a project.

And yes, continuous screen recording can consume substantial storage. But it doesn't necessarily have to.

## How much storage are we talking about?

Approximate storage at different recording bitrates:

| Recording quality | Approx. storage per hour | 8-hour workday |
|---|---:|---:|
| 720p, 2 Mbps | 0.9 GB | 7.2 GB |
| 1080p, 4 Mbps | 1.8 GB | 14.4 GB |
| 1080p, 8 Mbps | 3.6 GB | 28.8 GB |
| 1440p, 12 Mbps | 5.4 GB | 43.2 GB |

Actual sizes depend on the codec, frame rate, and how much changes on screen. A mostly static terminal or editor can compress extremely well.

With your last reported 456 GB of free internal storage, even moderate recording could eventually become a problem if retained indefinitely. <MemoryCite />

## I'd approach this as an artifact capture system

Rather than recording everything at maximum quality, I'd design it around three layers:

<box border radius="lg" gap={3} padding={3}>
  <row align="center" gap={2}>
    <icon name="video" size="xl"/>
    **1. Session recordings**
  </row>
  Capture the actual screen activity, with optional audio. Start and stop recording around work sessions or project tasks.
  <divider color="subtle"/>
  <row align="center" gap={2}>
    <icon name="file-text" size="xl"/>
    **2. Session metadata**
  </row>
  Record project, task, timestamps, software, recording quality, and associated artifacts. This makes recordings searchable instead of leaving you with thousands of anonymous video files.
  <divider color="subtle"/>
  <row align="center" gap={2}>
    <icon name="database" size="xl"/>
    **3. Archival and retention**
  </row>
  Compress recordings, move completed sessions to external storage, and retain important sessions longer than routine activity.
</box>

## Where this gets interesting for CICS and blAIne

A recording could become a source artifact with its own identity and provenance.

For example:

- A screen recording documents how a feature was implemented.
- A terminal recording shows commands and their results.
- A development session provides context for why a particular decision was made.
- A recording can be associated with a Git commit, issue, project, or generated file.
- Later, selected recordings could be reviewed or transcribed to recover decisions that were never written down.

One important distinction: **the recording should be evidence, not the authoritative record of the work.** Source files, configuration, test results, and explicit decisions remain authoritative where applicable.

I'd also build in privacy controls: exclude password managers, authentication screens, private messages, and other sensitive windows. Recording everything indiscriminately can capture credentials and personal information.

## One architectural decision I'd make early

Don't make CICS responsible for storing the video itself. Let a separate artifact-capture subsystem manage recordings and storage, then let CICS index their metadata and provenance.

That keeps large binary files out of the core continuity corpus.

I think this is worth considering as a shared blAIne capability: a **Work Session Recorder** that can serve development, research, administration, troubleshooting, and other activities—not just CICS.

The next useful design step would be defining whether you want continuous recording, manually started sessions, or automatic recording when particular applications are active.

## User

it was just a side thought. lets get back to CICS. yes. I'm ready for the next step

## Assistant

The next step is a **contract-to-implementation review**. Before expanding CICS further, we should verify that the code and tests actually enforce the identity, manifest, lineage, and graph-integrity contracts—not merely that the test suite passes.

First, let's establish the exact size of the current change set, including the new untracked files.

Run:

```bash
git diff --stat
printf '\n--- New files ---\n'
find schemas/manifest_metadata_v1.json src/cics/corpus tests/unit/test_corpus_validation.py tests/unit/test_manifest.py -type f -print 2>/dev/null | sort
printf '\n--- New-file line counts ---\n'
find schemas/manifest_metadata_v1.json src/cics/corpus tests/unit/test_corpus_validation.py tests/unit/test_manifest.py -type f -print0 2>/dev/null | xargs -0 wc -l
```

Send me the output. We'll use it to scope the review without disturbing any existing changes.

## User

docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md |  17 +++++++++-
 docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md        |  10 ++++--
 src/cics/ingestion/chatgpt_export.py                            |  45 ++++++++++++++++++--------
 src/cics/provenance/__init__.py                                 |   2 ++
 src/cics/provenance/identity.py                                 |  90 +++++++++++++++++++++++++++++++++++++++++++++++++--
 src/cics/schemas.py                                             |   1 +
 tests/unit/test_chatgpt_export.py                               | 149 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 tests/unit/test_identity.py                                     | 105 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++-
 tests/unit/test_schema_registry.py                              |   2 +-
 tests/unit/test_schemas.py                                      |  79 +++++++++++++++++++++++++++++++++++++++++++++
 10 files changed, 478 insertions(+), 22 deletions(-)

--- New files ---
schemas/manifest_metadata_v1.json
src/cics/corpus/__init__.py
src/cics/corpus/manifest.py
src/cics/corpus/__pycache__/__init__.cpython-314.pyc
src/cics/corpus/__pycache__/manifest.cpython-314.pyc
src/cics/corpus/__pycache__/validation.cpython-314.pyc
src/cics/corpus/validation.py
tests/unit/test_corpus_validation.py
tests/unit/test_manifest.py

--- New-file line counts ---
   89 schemas/manifest_metadata_v1.json
   43 src/cics/corpus/__pycache__/validation.cpython-314.pyc
    4 src/cics/corpus/__pycache__/__init__.cpython-314.pyc
   67 src/cics/corpus/__pycache__/manifest.cpython-314.pyc
   21 src/cics/corpus/__init__.py
  234 src/cics/corpus/validation.py
  247 src/cics/corpus/manifest.py
  433 tests/unit/test_corpus_validation.py
  235 tests/unit/test_manifest.py
 1373 total

## Assistant

The implementation is substantial but bounded: approximately **478 changed lines** in existing tracked files, plus the new manifest and corpus implementation and roughly 668 lines of tests.

One issue surfaced: Python bytecode files (`__pycache__/*.pyc`) are appearing among the new files. Those are generated artifacts, not CICS source, and should not enter the repository.

Remove only that generated cache directory and check the resulting working tree:

```bash
rm -rf src/cics/corpus/__pycache__ && git status --short
```

Then we'll review the actual implementation, starting with manifest serialization and identity integrity.
