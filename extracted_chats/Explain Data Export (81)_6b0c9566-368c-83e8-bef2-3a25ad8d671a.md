# Explain Data Export (81)

- Conversation ID: `6b0c9566-368c-83e8-bef2-3a25ad8d671a`
- Exported: 2026-12-08T22:07:29.719Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The serializer now emits a real LF, but the parser is still checking for the literal backslash-plus-`n` sequence. The parser’s LF checks need the same correction.

Run this inspection so I can target the exact expressions without changing unrelated code:

```bash
sed -n '145,180p' src/cics/corpus/chunk_manifest.py
```

## User

raise
    except (TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc


def chunk_manifest_hash(manifest_bytes: bytes) -> str:
    """Return the BLAKE3 digest of the exact canonical JSONL bytes."""
    if not isinstance(manifest_bytes, bytes):
        raise TypeError("manifest_bytes must be bytes")
    return blake3_hex(manifest_bytes)


def _parse_jsonl(data: bytes) -> list[dict[str, Any]]:
    if not isinstance(data, bytes):
        raise ChunkManifestValidationError(["manifest bytes must be bytes"])
    if data.startswith(b"\\xef\\xbb\\xbf"):
        raise ChunkManifestValidationError(["UTF-8 BOM is not permitted"])
    if b"\\r" in data:
        raise ChunkManifestValidationError(["manifest must use LF line endings only"])
    if data and not data.endswith(b"\\n"):
        raise ChunkManifestValidationError(["each JSONL record must end with LF"])
    if not data:
        return []

    records: list[dict[str, Any]] = []
    for index, line in enumerate(data[:-1].split(b"\\n")):
        if not line:
            raise ChunkManifestValidationError([f"blank JSONL record at line {index + 1}"])
        try:
            value = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ChunkManifestValidationError(
                [f"invalid JSONL record at line {index + 1}: {exc}"]
            ) from exc
        if not isinstance(value, dict):
            raise ChunkManifestValidationError([f"line {index + 1} must contain a JSON object"])

## Assistant

Confirmed. All four parser literals are double-escaped: the BOM, carriage-return, and LF checks are comparing against literal backslash sequences rather than the intended bytes.

Run this targeted correction. It changes only `_parse_jsonl()`:

```bash
python - <<'PY'
from pathlib import Path

path = Path("src/cics/corpus/chunk_manifest.py")
text = path.read_text(encoding="utf-8")
start = text.index("def _parse_jsonl(")
end = text.index("\ndef ", start + 1)
section = text[start:end]

replacements = {
    r'b"\\xef\\xbb\\xbf"': r'b"\xef\xbb\xbf"',
    r'b"\\r"': r'b"\r"',
    r'b"\\n"': r'b"\n"',
}

for old, new in replacements.items():
    count = section.count(old)
    if count == 0:
        raise SystemExit(f"Expected literal not found: {old}")
    section = section.replace(old, new)

path.write_text(text[:start] + section + text[end:], encoding="utf-8")
print("Corrected JSONL parser byte literals.")
PY
```

Then rerun:

```bash
./.venv/bin/python -m pytest tests/unit/test_chunk_manifest.py -q
```

## User

...........                                                                                                                                          [100%] \
**11 passed** in 0.59s\
&#x20;\
&#x20;

## Assistant

<badge color="success">11 passed</badge>

The specialized chunk-manifest tests now pass. JSONL serialization and parsing agree on actual LF bytes, and the metadata, content-hash, and message-lineage checks are passing.

Next, run the full unit test suite to check for regressions across CICS:

```bash
./.venv/bin/python -m pytest tests/unit -q
```

Send the result before we move on to the next implementation step.

## User

.................................................................................................................................................... [ 65%] \
.............................................................................                                                                        [100%] \
**225 passed** in 5.40s\
&#x20;\
&#x20;

## Assistant

<badge color="success">225 passed</badge>

The full unit suite passes. The chunk-manifest implementation introduces no detected regressions in the existing unit tests.

Next, check for whitespace errors in the tracked changes before proceeding:

```bash
git diff --check
```

This is a read-only check; it will not alter your existing worktree changes.

## User

(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ git diff --check \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

`git diff --check` passed with no whitespace errors.

The specialized chunk-manifest layer is now implemented and validated by 11 focused tests and all 225 unit tests. No commit or push has been made.

Next, I recommend reviewing the final diff for the chunk-manifest files and their schema registrations before starting the separate hybrid chunking algorithm. Run:

```bash
git status --short
```

## User

M config/examples/cics.example.toml
 M docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
 M docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
 M src/cics/config/loader.py
 M src/cics/config/models.py
 M src/cics/ingestion/chatgpt_export.py
 M src/cics/provenance/__init__.py
 M src/cics/provenance/identity.py
 M src/cics/schemas.py
 M tests/unit/test_chatgpt_export.py
 M tests/unit/test_config.py
 M tests/unit/test_identity.py
 M tests/unit/test_schema_registry.py
 M tests/unit/test_schemas.py
?? schemas/chunk_manifest_metadata_v1.json
?? schemas/manifest_metadata_v1.json
?? src/cics/corpus/
?? tests/unit/test_chunk_manifest.py
?? tests/unit/test_corpus_validation.py
?? tests/unit/test_manifest.py

## Assistant

The worktree contains the chunk-manifest additions plus earlier configuration, identity, ingestion, and schema changes. These remain intact.

One detail to note: `src/cics/corpus/` and several test/schema paths are untracked, so their contents will not appear in an ordinary `git diff` until staged. **Do not stage them yet.**

Before moving into chunking, let's inspect the specialized manifest implementation and its tests together. Run:

```bash
git diff -- src/cics/schemas.py src/cics/provenance/identity.py docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

This reviews the tracked schema registration, identity, and contract changes without modifying anything.

## User

**diff --git a/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md b/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md** \
**index 8e30670..90bf30c 100644** \
**--- a/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md** \
**+++ b/docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md** \
@@ -342,7 +342,7 @@ Endpoint semantics: \
&#x20;\- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
&#x20;\- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
&#x20;\- \`edge_ordinal\` preserves deterministic source order within the containing document and is not identity. \
\-- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship\
&#x20;locator and ordinal when it is not. \
+- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship\
&#x20;locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encode \`\
edge_ordinal\`. \
&#x20; \
&#x20;The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats\
&#x20;that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constrain\
ts apply only to a declared tree projection/profile. \
&#x20; \
@@ -390,7 +390,13 @@ input_manifest_refs \
&#x20;policy_hash \
&#x20;\`\`\` \
&#x20; \
-For the source manifest, \`input_manifest_refs\` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstream m\
anifest IDs/hashes. \
+For the six intake manifest families, \`manifest_id\` uses the \`mft\_\` namespace and the identity projection defined in the identity contract. \`manifest_hash\`\
&#x20;is the BLAKE3 hash of the exact canonical JSONL bytes. \
\+ \
+Each \`input_manifest_refs\` item contains \`manifest_family\`, \`manifest_id\`, and \`manifest_hash\`. The array is deterministically ordered by family, manifest \
ID, and hash. \
\+ \
+For the source manifest, \`input_manifest_refs\` is empty because it is the registration boundary. Every derived manifest identifies its exact upstream manif\
est IDs and hashes. \
\+ \
+The metadata sidecar is not included in the JSONL \`manifest_hash\`. Its creation timestamp and producer observations do not participate in \`manifest_id\`. \
&#x20; \
&#x20;The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The gra\
ph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message \
manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record. \
&#x20; \
@@ -458,33 +464,63 @@ The recovered R2 filename format: \
&#x20;is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative. \
&#x20; \
&#x20;\## 11. Chunk manifest \
\- \
-Canonical chunk output is represented by: \
\- \
-\`\`\`text \
-chunks_manifest.jsonl \
-chunks_manifest.meta.json \
-\`\`\` \
\- \
-The metadata record requires: \
\- \
-\`\`\`text \
-manifest_id \
-manifest_hash \
-record_count \
-record_schema_id \
-source_manifest_hash \
-document_manifest_hash \
-message_manifest_hash \
-chunker_id \
-chunker_version \
-chunk_policy_hash \
-created_at_utc \
-\`\`\` \
\- \
-\`manifest_id\` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity co\
ntract. \
\- \
-A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory. \
+Canonical chunk output consists of two artifacts: \
\+ \
\+    chunks_manifest.jsonl \
\+    chunks_manifest.meta.json \
\+ \
+The JSONL file is the authoritative ordered sequence of \`chunk_record_v1\` \
+records. The sidecar conforms to \`cics.chunk_manifest_metadata.v1\` \
+(\`chunk_manifest_metadata_v1.json\`). \
\+ \
+### Required metadata \
\+ \
\+    manifest_id \
\+    manifest_schema_id \
\+    manifest_version \
\+    manifest_hash \
:\
&#x20;\
&#x20;

## Assistant

The visible documentation diff includes two additional contract changes beyond the chunk manifest:

- Graph-edge fallback identity now uses stable locator and endpoint evidence, explicitly excluding `edge_ordinal`.
- Intake manifest metadata now specifies deterministic upstream-reference ordering and excludes sidecar observations from manifest identity.

Those are existing worktree changes and should be preserved. The pasted diff cuts off partway through Section 11, so I can't verify the complete chunk contract yet.

Next, inspect the implementation changes separately:

```bash
git --no-pager diff -- src/cics/schemas.py src/cics/provenance/identity.py
```

## User

**diff --git a/src/cics/provenance/identity.py b/src/cics/provenance/identity.py** \
**index 97b7ff5..789b8c0 100644** \
**--- a/src/cics/provenance/identity.py** \
**+++ b/src/cics/provenance/identity.py** \
@@ -8,8 +8,8 @@ from typing import Any \
&#x20;from .hashing import HASH_HEX_LENGTH, blake3_hex, canonical_json_bytes \
&#x20; \
&#x20; \
-\_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb"} \
-\_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb)\_[a-f0-9]{64}$") \
+\_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb", "mft"} \
+\_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb|mft)\_[a-f0-9]{64}$") \
&#x20;\_ARTIFACT_ID_RE = re.compile(r"^art\_[a-f0-9]{32}$") \
&#x20;\_ENTITY_ID_RE = re.compile(r"^ent\_[a-z0-9][a-z0-9.\_-]\*$") \
&#x20; \
@@ -115,7 +115,6 @@ def edge_id( \
&#x20;            "source_native_node_id": source_native_node_id, \
&#x20;            "target_native_node_id": target_native_node_id, \
&#x20;            "source_locator": dict(source_locator), \
\-            "edge_ordinal": edge_ordinal, \
&#x20;        } \
&#x20; \
&#x20;    payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection) \
@@ -203,6 +202,153 @@ def embedding_build_id( \
&#x20;    return \_hash_id("emb", canonical_json_bytes(projection)) \
&#x20; \
&#x20; \
\+ \
+def manifest_id( \
\+    \*, \
\+    manifest_schema_id: str, \
\+    manifest_version: str, \
\+    record_schema_id: str, \
\+    manifest_hash: str, \
\+    input_manifest_refs: Sequence[Mapping[str, Any]], \
\+    policy_hash: str, \
+) -> str: \
\+    """Return a deterministic identity for a canonical intake manifest.""" \
\+    for name, value in ( \
\+        ("manifest_schema_id", manifest_schema_id), \
\+        ("manifest_version", manifest_version), \
\+        ("record_schema_id", record_schema_id), \
\+    ): \
\+        if not isinstance(value, str) or not value.strip(): \
\+            raise ValueError(f"{name} must be a non-empty string") \
\+ \
\+    \_validate_raw_hash(manifest_hash, field="manifest_hash") \
\+    \_validate_raw_hash(policy_hash, field="policy_hash") \
\+ \
\+    if isinstance(input_manifest_refs, (str, bytes)) or not isinstance( \
\+        input_manifest_refs, Sequence \
\+    ): \
\+        raise ValueError("input_manifest_refs must be a sequence of references") \
\+ \
\+    normalized_refs = [] \
\+    required_fields = {"manifest_family", "manifest_id", "manifest_hash"} \
\+ \
\+    for index, reference in enumerate(input_manifest_refs): \
\+        if not isinstance(reference, Mapping): \
\+            raise ValueError(f"input_manifest_refs[{index}] must be a mapping") \
\+        if set(reference) != required_fields: \
\+            raise ValueError( \
\+                f"input_manifest_refs[{index}] must contain exactly " \
\+                "manifest_family, manifest_id, and manifest_hash" \
\+            ) \
\+ \
\+        family = reference["manifest_family"] \
\+        upstream_id = reference["manifest_id"] \
\+        upstream_hash = reference["manifest_hash"] \
\+ \
\+        if not isinstance(family, str) or not family.strip(): \
\+            raise ValueError( \
\+                f"input_manifest_refs[{index}].manifest_family must be non-empty" \
\+            ) \
\+ \
\+        validate_hash_id(upstream_id, expected_prefix="mft") \
\+        \_validate_raw_hash( \
\+            upstream_hash, \
\+            field=f"input_manifest_refs[{index}].manifest_hash", \
\+        ) \
\+ \
\+        normalized_refs.append({ \
\+            "manifest_family": family, \
\+            "manifest_id": upstream_id, \
\+            "manifest_hash": upstream_hash, \
\+        }) \
\+ \
\+    normalized_refs.sort( \
\+        key=lambda ref: ( \
\+            ref["manifest_family"], \
\+            ref["manifest_id"], \
\+            ref["manifest_hash"], \
\+        ) \
\+    ) \
\+ \
\+    if len({ \
\+        (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]) \
\+        for ref in normalized_refs \
\+    }) != len(normalized_refs): \
\+        raise ValueError("input_manifest_refs must not contain duplicates") \
\+ \
\+    projection = { \
\+        "manifest_schema_id": manifest_schema_id, \
\+        "manifest_version": manifest_version, \
\+        "record_schema_id": record_schema_id, \
\+        "manifest_hash": manifest_hash, \
\+        "input_manifest_refs": normalized_refs, \
\+        "policy_hash": policy_hash, \
\+    } \
\+ \
\+    return \_hash_id("mft", canonical_json_bytes(projection)) \
\+ \
\+ \
+def chunk_manifest_id( \
\+    \*, \
\+    source_manifest_id: str, \
\+    source_manifest_hash: str, \
\+    document_manifest_id: str, \
\+    document_manifest_hash: str, \
\+    message_manifest_id: str, \
\+    message_manifest_hash: str, \
\+    chunker_id: str, \
\+    chunker_version: str, \
\+    chunk_policy_hash: str, \
\+    record_schema_id: str, \
\+    manifest_schema_id: str = "cics.chunks_manifest.v1", \
\+    manifest_version: str = "1", \
+) -> str: \
\+    """Return a deterministic identity for a chunk manifest build. \
\+ \
\+    Output manifest bytes/count and creation time are intentionally excluded \
\+    so the identity represents its upstream inputs and processing contract. \
\+    """ \
\+    for name, value in ( \
\+        ("source_manifest_id", source_manifest_id), \
\+        ("document_manifest_id", document_manifest_id), \
\+        ("message_manifest_id", message_manifest_id), \
\+    ): \
\+        validate_hash_id(value, expected_prefix="mft") \
\+ \
\+    for name, value in ( \
\+        ("source_manifest_hash", source_manifest_hash), \
\+        ("document_manifest_hash", document_manifest_hash), \
\+        ("message_manifest_hash", message_manifest_hash), \
\+        ("chunk_policy_hash", chunk_policy_hash), \
\+    ): \
\+        \_validate_raw_hash(value, field=name) \
\+ \
\+    for name, value in ( \
\+        ("chunker_id", chunker_id), \
\+        ("chunker_version", chunker_version), \
\+        ("record_schema_id", record_schema_id), \
\+        ("manifest_schema_id", manifest_schema_id), \
\+        ("manifest_version", manifest_version), \
\+    ): \
\+        if not isinstance(value, str) or not value.strip(): \
\+            raise ValueError(f"{name} must be a non-empty string") \
\+ \
\+    projection = { \
\+        "manifest_schema_id": manifest_schema_id, \
\+        "manifest_version": manifest_version, \
\+        "source_manifest_id": source_manifest_id, \
\+        "source_manifest_hash": source_manifest_hash, \
\+        "document_manifest_id": document_manifest_id, \
\+        "document_manifest_hash": document_manifest_hash, \
\+        "message_manifest_id": message_manifest_id, \
\+        "message_manifest_hash": message_manifest_hash, \
\+        "chunker_id": chunker_id, \
\+        "chunker_version": chunker_version, \
\+        "chunk_policy_hash": chunk_policy_hash, \
\+        "record_schema_id": record_schema_id, \
\+    } \
\+    return \_hash_id("mft", canonical_json_bytes(projection)) \
\+ \
&#x20;def new_artifact_id() -> str: \
&#x20;    return f"art\_{uuid.uuid4().hex}" \
&#x20; \
**diff --git a/src/cics/schemas.py b/src/cics/schemas.py** \
**index ad84ca8..2c1d1b7 100644** \
**--- a/src/cics/schemas.py** \
**+++ b/src/cics/schemas.py** \
@@ -22,6 +22,8 @@ SCHEMA_FILES = { \
&#x20;    "artifact_metadata": "artifact_metadata_v1.json", \
&#x20;    "artifact_event": "artifact_event_v1.json", \
&#x20;    "entity": "entity_v1.json", \
\+    "manifest_metadata": "manifest_metadata_v1.json", \
\+    "chunk_manifest_metadata": "chunk_manifest_metadata_v1.json", \
&#x20;}\
&#x20;\
&#x20;

## Assistant

The implementation diff is structurally consistent with the expanded contract.

Two important changes are present:

1. **Edge identity:** `edge_ordinal` is removed from the fallback identity projection. This prevents source ordering changes from changing an edge's identity.
2. **Manifest identity:** the new `manifest_id()` normalizes and sorts upstream references before hashing. `chunk_manifest_id()` separately binds the three upstream manifests and chunking-policy identity.

One point worth verifying before proceeding: `manifest_id()` requires upstream references to use the `mft_` namespace. That is consistent with the documented intake-manifest identity scheme, but the tests should confirm that all six intake families follow it.

Run the focused identity and schema tests:

```bash
./.venv/bin/python -m pytest tests/unit/test_identity.py tests/unit/test_schema_registry.py tests/unit/test_schemas.py -q
```

No edits are needed based on this diff alone.

## User

.............................................................................................                                                        [100%] \
**93 passed** in 0.68s\
&#x20;\
&#x20;

## Assistant

<badge color="success">93 passed</badge>

Identity and schema tests pass. Combined with the previous results:

- Chunk-manifest tests: 11 passed
- Full unit suite: 225 passed
- Identity/schema focused suite: 93 passed
- `git diff --check`: clean

The manifest layer is in a stable test-passing state.

**Next step:** inspect the complete chunk-manifest module and schema files before implementing the chunking algorithm. This is a contract review, not a request to rebuild or modify existing intake behavior.

Run:

```bash
sed -n '1,340p' src/cics/corpus/chunk_manifest.py
```

We'll review one file at a time.

## User

"""Specialized serialization and validation for chunk manifests."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import chunk_id, chunk_manifest_id
from cics.schemas import load_validators, validate_record


class ChunkManifestValidationError(ValueError):
    """Raised when a chunk manifest or its lineage is invalid."""

    def __init__(self, errors: list[str] | tuple[str, ...]) -> None:
        self.errors = tuple(errors)
        super().__init__("Chunk manifest validation failed:\\n- " + "\\n- ".join(self.errors))


def _ordered_value(value: Any, schema: Mapping[str, Any] | None = None) -> Any:
    """Order schema-defined object fields and sort free-form object keys."""
    if isinstance(value, Mapping):
        properties = schema.get("properties", {}) if schema else {}
        result: dict[str, Any] = {}
        for key in properties:
            if key in value:
                result[key] = _ordered_value(value[key], properties[key])
        for key in sorted(set(value) - set(properties)):
            child_schema = schema.get("additionalProperties") if schema else None
            result[key] = _ordered_value(value[key], child_schema if isinstance(child_schema, Mapping) else None)
        return result
    if isinstance(value, list):
        item_schema = schema.get("items") if schema else None
        return [_ordered_value(item, item_schema) for item in value]
    return value


def _validate_record_set(
    records: Sequence[Mapping[str, Any]],
    validator: Any,
) -> list[dict[str, Any]]:
    errors: list[str] = []
    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    previous_key: tuple[str, int, str] | None = None
    next_ordinal: dict[str, int] = {}
    contract: tuple[str, str, str] | None = None

    for index, raw_record in enumerate(records):
        if not isinstance(raw_record, Mapping):
            errors.append(f"record[{index}] must be an object")
            continue
        record = dict(raw_record)
        try:
            validate_record(validator, record, f"record[{index}]")
        except ValueError as exc:
            errors.append(str(exc))
            continue

        chunk_identifier = record["chunk_id"]
        document_identifier = record["document_id"]
        key = (document_identifier, record["chunk_ordinal"], chunk_identifier)

        if previous_key is not None and key <= previous_key:
            errors.append(f"record[{index}] is not in strict canonical order")
        previous_key = key

        if chunk_identifier in seen_ids:
            errors.append(f"duplicate chunk_id {chunk_identifier!r}")
        seen_ids.add(chunk_identifier)

        expected_ordinal = next_ordinal.get(document_identifier, 0)
        if record["chunk_ordinal"] != expected_ordinal:
            errors.append(
                f"document {document_identifier!r} has chunk_ordinal "
                f"{record['chunk_ordinal']}; expected {expected_ordinal}"
            )
        next_ordinal[document_identifier] = record["chunk_ordinal"] + 1

        current_contract = (
            record["chunker_id"],
            record["chunker_version"],
            record["chunk_policy_hash"],
        )
        if contract is None:
            contract = current_contract
        elif current_contract != contract:
            errors.append("chunk records contain inconsistent chunker or policy values")

        for span_index, span in enumerate(record["source_spans"]):
            if span["end_offset"] <= span["start_offset"]:
                errors.append(
                    f"record[{index}].source_spans[{span_index}] must have "
                    "end_offset greater than start_offset"
                )

        expected_content_hash = blake3_hex(record["content"].encode("utf-8"))
        if record["content_hash"] != expected_content_hash:
            errors.append(f"record[{index}] content_hash does not match content")

        try:
            expected_chunk_id = chunk_id(
                document_id=document_identifier,
                source_spans=record["source_spans"],
                content_hash=record["content_hash"],
                chunker_id=record["chunker_id"],
                chunker_version=record["chunker_version"],
                chunk_policy_hash=record["chunk_policy_hash"],
            )
            if chunk_identifier != expected_chunk_id:
                errors.append(f"record[{index}] chunk_id does not match its identity projection")
        except (TypeError, ValueError) as exc:
            errors.append(f"record[{index}] chunk identity is invalid: {exc}")

        normalized.append(record)

    if errors:
        raise ChunkManifestValidationError(errors)
    return normalized


def serialize_chunk_manifest_records(
    records: Sequence[Mapping[str, Any]],
    *,
    schema_root: str | Path | None = None,
) -> bytes:
    """Serialize validated chunk records as canonical UTF-8 JSONL."""
    try:
        validator = load_validators(schema_root, names=("chunk",))["chunk"]
        normalized = _validate_record_set(records, validator)
        lines = [
            json.dumps(
                _ordered_value(record, validator.schema),
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            )
            for record in normalized
        ]
        return (("\n".join(lines) + "\n") if lines else "").encode("utf-8")
    except ChunkManifestValidationError:
        raise
    except (TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc


def chunk_manifest_hash(manifest_bytes: bytes) -> str:
    """Return the BLAKE3 digest of the exact canonical JSONL bytes."""
    if not isinstance(manifest_bytes, bytes):
        raise TypeError("manifest_bytes must be bytes")
    return blake3_hex(manifest_bytes)


def _parse_jsonl(data: bytes) -> list[dict[str, Any]]:
    if not isinstance(data, bytes):
        raise ChunkManifestValidationError(["manifest bytes must be bytes"])
    if data.startswith(b"\xef\xbb\xbf"):
        raise ChunkManifestValidationError(["UTF-8 BOM is not permitted"])
    if b"\r" in data:
        raise ChunkManifestValidationError(["manifest must use LF line endings only"])
    if data and not data.endswith(b"\n"):
        raise ChunkManifestValidationError(["each JSONL record must end with LF"])
    if not data:
        return []

    records: list[dict[str, Any]] = []
    for index, line in enumerate(data[:-1].split(b"\n")):
        if not line:
            raise ChunkManifestValidationError([f"blank JSONL record at line {index + 1}"])
        try:
            value = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ChunkManifestValidationError(
                [f"invalid JSONL record at line {index + 1}: {exc}"]
            ) from exc
        if not isinstance(value, dict):
            raise ChunkManifestValidationError([f"line {index + 1} must contain a JSON object"])
        records.append(value)
    return records


def validate_chunk_manifest(
    metadata: Mapping[str, Any],
    manifest_bytes: bytes,
    *,
    schema_root: str | Path | None = None,
) -> None:
    """Validate chunk sidecar metadata, canonical JSONL, records, and identity."""
    errors: list[str] = []
    try:
        validators = load_validators(
            schema_root,
            names=("chunk", "chunk_manifest_metadata"),
        )
        if not isinstance(metadata, Mapping):
            raise ChunkManifestValidationError(["metadata must be an object"])
        metadata_record = dict(metadata)
        validate_record(
            validators["chunk_manifest_metadata"],
            metadata_record,
            "metadata",
        )

        records = _parse_jsonl(manifest_bytes)
        canonical_bytes = serialize_chunk_manifest_records(
            records,
            schema_root=schema_root,
        )
        if canonical_bytes != manifest_bytes:
            errors.append("manifest bytes are not in canonical JSONL form")
        if metadata_record["record_count"] != len(records):
            errors.append("record_count does not match the JSONL record count")
        if metadata_record["manifest_hash"] != chunk_manifest_hash(manifest_bytes):
            errors.append("manifest_hash does not match the exact JSONL bytes")

        expected_id = chunk_manifest_id(
            source_manifest_id=metadata_record["source_manifest_id"],
            source_manifest_hash=metadata_record["source_manifest_hash"],
            document_manifest_id=metadata_record["document_manifest_id"],
            document_manifest_hash=metadata_record["document_manifest_hash"],
            message_manifest_id=metadata_record["message_manifest_id"],
            message_manifest_hash=metadata_record["message_manifest_hash"],
            chunker_id=metadata_record["chunker_id"],
            chunker_version=metadata_record["chunker_version"],
            chunk_policy_hash=metadata_record["chunk_policy_hash"],
            record_schema_id=metadata_record["record_schema_id"],
            manifest_schema_id=metadata_record["manifest_schema_id"],
            manifest_version=metadata_record["manifest_version"],
        )
        if metadata_record["manifest_id"] != expected_id:
            errors.append("manifest_id does not match its identity projection")

        for index, record in enumerate(records):
            if (
                record["chunker_id"] != metadata_record["chunker_id"]
                or record["chunker_version"] != metadata_record["chunker_version"]
                or record["chunk_policy_hash"] != metadata_record["chunk_policy_hash"]
            ):
                errors.append(f"record[{index}] chunker or policy does not match metadata")

    except ChunkManifestValidationError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc

    if errors:
        raise ChunkManifestValidationError(errors)


def validate_chunk_manifest_lineage(
    metadata: Mapping[str, Any],
    manifest_bytes: bytes,
    message_records: Sequence[Mapping[str, Any]],
    *,
    schema_root: str | Path | None = None,
) -> None:
    """Validate every chunk source span against canonical normalized messages."""
    validate_chunk_manifest(metadata, manifest_bytes, schema_root=schema_root)

    try:
        validators = load_validators(schema_root, names=("chunk", "message"))
        chunks = _parse_jsonl(manifest_bytes)
        messages: dict[str, dict[str, Any]] = {}
        errors: list[str] = []

        for index, raw_message in enumerate(message_records):
            if not isinstance(raw_message, Mapping):
                errors.append(f"message_records[{index}] must be an object")
                continue
            message = dict(raw_message)
            try:
                validate_record(validators["message"], message, f"message_records[{index}]")
            except ValueError as exc:
                errors.append(str(exc))
                continue
            message_id = message["message_id"]
            if message_id in messages:
                errors.append(f"duplicate message_id {message_id!r}")
            else:
                messages[message_id] = message

        for chunk_index, chunk in enumerate(chunks):
            for span_index, span in enumerate(chunk["source_spans"]):
                message = messages.get(span["message_id"])
                label = f"chunk[{chunk_index}].source_spans[{span_index}]"
                if message is None:
                    errors.append(f"{label} references missing message {span['message_id']!r}")
                    continue
                if message["document_id"] != chunk["document_id"]:
                    errors.append(f"{label} references a message from another document")
                if span["end_offset"] > len(message["content"]):
                    errors.append(f"{label} end_offset exceeds message content length")
                if span["start_offset"] >= span["end_offset"]:
                    errors.append(f"{label} has an empty or reversed source range")

        if errors:
            raise ChunkManifestValidationError(errors)
    except ChunkManifestValidationError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc

## Assistant

The module is readable and the core design is sound. It keeps chunk manifests separate from generic intake manifests, validates exact JSONL bytes, and derives chunk identity from content and source spans.

I see **four issues worth resolving before treating this layer as complete**.

### Review findings

1. **Source-span lineage is incomplete.**  
   `validate_chunk_manifest_lineage()` verifies that spans point to existing messages and remain within bounds, but it does not verify that the chunk's `content` actually corresponds to the referenced message slices. A chunk could therefore have valid-looking provenance while containing unrelated text.

2. **Span ordering and overlap are not checked.**  
   The record validator checks positive ranges, but not whether spans are ordered or whether overlapping ranges are legitimate. We should define this explicitly before the chunker is implemented.

3. **Empty manifests have no chunker identity in their records.**  
   The metadata still identifies the chunker and policy, so this is structurally workable. The zero-chunk case should nevertheless receive an explicit test and documented behavior.

4. **The lineage validator does not validate upstream manifest identity or hashes.**  
   It accepts metadata claims about source, document, and message manifests without receiving those manifests or their metadata. This is acceptable as a limited message-span validator, but it must not be mistaken for complete upstream lineage verification.

### Recommended next step

Before editing, let's inspect the chunk-record schema. Its source-span structure determines how precisely we can validate reconstructed content.

Run:

```bash
cat schemas/chunk_record_v1.json
```

We'll settle the span semantics before writing the chunking algorithm. No changes to the current implementation yet.

## User

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Chunk Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.chunk_record.v1"},
    "schema_version": {"const": 1},
    "chunk_id": {"type": "string", "pattern": "^chk_[a-f0-9]{64}$"},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "chunk_ordinal": {"type": "integer", "minimum": 0},
    "source_spans": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["message_id", "start_offset", "end_offset"],
        "properties": {
          "message_id": {"type": "string", "pattern": "^msg_[a-f0-9]{64}$"},
          "start_offset": {"type": "integer", "minimum": 0},
          "end_offset": {"type": "integer", "minimum": 0}
        },
        "additionalProperties": false
      }
    },
    "content": {"type": "string"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "chunker_id": {"type": "string", "minLength": 1},
    "chunker_version": {"type": "string", "minLength": 1},
    "chunk_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "language": {"type": "string", "minLength": 1},
    "section": {"type": "string", "minLength": 1},
    "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent_[a-z0-9][a-z0-9._-]*$"}, "uniqueItems": true},
    "token_count": {"type": "integer", "minimum": 0},
    "character_count": {"type": "integer", "minimum": 0},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "content_hash", "chunker_id", "chunker_version", "chunk_policy_hash"],
  "additionalProperties": false
}

## Assistant

The schema confirms that each source span identifies a message and an end-exclusive character range. That gives us enough structure to define stronger lineage validation without changing the schema.

### Proposed source-span contract

1. Offsets are Unicode code-point indices into the normalized message's `content` string, not UTF-8 byte offsets.
2. Each span represents a nonempty range: `start_offset < end_offset`.
3. Spans appear in the same order as their source text appears in the chunk.
4. Multiple spans may reference the same message, but their ordering and overlap must be deterministic.
5. The chunk content must be reconstructable from its source spans, including any explicitly defined separators between spans.
6. A span cannot cross message boundaries. Each span references exactly one message.

**One design decision remains before implementation:** how should the chunk content represent text drawn from multiple source spans?

My recommendation is to concatenate the exact source slices with a single newline (`\n`) between spans. This preserves provenance while providing a deterministic reconstruction rule. Does that match your intended format?
