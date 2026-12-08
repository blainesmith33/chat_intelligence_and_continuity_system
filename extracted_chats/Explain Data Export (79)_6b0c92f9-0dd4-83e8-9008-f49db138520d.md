# Explain Data Export (79)

- Conversation ID: `6b0c92f9-0dd4-83e8-9008-f49db138520d`
- Exported: 2026-12-08T22:07:14.032Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The search confirms the distinction:

- `chunk_manifest_id()` exists and has dedicated identity tests.
- The chunk metadata schema is registered and tested.
- `manifest.py` implements serialization and validation for the six existing intake manifest families.
- There is **no specialized chunk-manifest serializer or validator** exposed in the results.
- `src/cics/corpus/__init__.py` exports only the generic manifest functions.

So Section 11 currently describes a contract more complete than the implementation. The generic serializer cannot be assumed to enforce the chunk-specific contract.

**Next, inspect the current chunking module before deciding where to implement the missing functionality.** Run:

```bash
sed -n '1,260p' src/cics/corpus/chat_chunking.py
```

I’ll use that to determine whether the chunker already has a natural place for the specialized manifest functions, or whether a separate module is warranted. No changes to the generic intake manifest path.

## User

sed: can't read src/cics/corpus/chat_chunking.py: No such file or directory

## Assistant

That path does not exist. I shouldn't have assumed the chunking module had already been created.

Let's locate the actual corpus implementation before choosing where the specialized manifest belongs. Run:

```bash id="v9p2lk"
find src/cics/corpus -maxdepth 2 -type f -print | sort
```

This will establish the current module layout without changing anything.

## User

src/cics/corpus/__init__.py
src/cics/corpus/manifest.py
src/cics/corpus/__pycache__/__init__.cpython-314.pyc
src/cics/corpus/__pycache__/manifest.cpython-314.pyc
src/cics/corpus/__pycache__/validation.cpython-314.pyc
src/cics/corpus/validation.py

## Assistant

Confirmed: `src/cics/corpus/` currently contains only the generic manifest and corpus validation modules. There is no chunking implementation yet.

That means the next work is implementation, not integration into an existing chunker. Before creating files, I want to check the existing chunk-record schema and the current corpus validation conventions so the new code follows the repository's established patterns.

Run:

```bash id="r2j6kd"
sed -n '1,280p' src/cics/corpus/manifest.py
```

We'll preserve the six existing intake families and add chunk-manifest handling as a separate, specialized path.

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
        if "\r" in text or any(
            char in text for char in ("\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")
        ):
            raise ManifestValidationError("JSONL records must be delimited only by LF")
        records = [json.loads(line) for line in text[:-1].split("\n")] if text else []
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
    actual_families = [ref["manifest_family"] for ref in refs]
    if len(actual_families) != len(set(actual_families)):
        raise ManifestValidationError(
            "input_manifest_refs must contain one reference per upstream family"
        )
    actual_input_families = tuple(sorted(actual_families))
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

The generic manifest implementation confirms that chunk manifests need a separate validation path. There are several important behaviors worth preserving:

1. Canonical JSONL uses schema property order, recursively sorted free-form object keys, compact JSON, UTF-8, and one trailing LF per record.
2. Record order and array order are preserved by serialization.
3. Validation reserializes parsed records and compares exact bytes.
4. Hashing uses the exact serialized bytes.
5. Intake lineage validation is tied to `EXPECTED_INPUT_FAMILIES` and the generic `manifest_id()` projection. We should not extend that mechanism to chunks.

For the chunk manifest, we need an independent serializer and validator using `chunk_manifest_id()` and the dedicated metadata schema.

**Next, inspect the chunk-record schema.** Run:

```bash id="c7f1mk"
cat schemas/chunk_record_v1.json
```

That schema determines the canonical record property order and the fields the specialized serializer must validate.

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

The chunk-record schema establishes the canonical JSONL property order and the required fields. It also reveals several integrity checks that JSON Schema alone cannot enforce.

### Findings

- `schema_id` and `schema_version` are required and fixed by the schema.
- `source_spans` must be nonempty, with message IDs and nonnegative offsets.
- The schema does **not** enforce `end_offset > start_offset`.
- It does not verify that offsets fall within the referenced message's content.
- It does not recompute `content_hash` from `content`.
- It does not verify that `chunk_id` matches the record's document, spans, content hash, and chunker policy.
- It does not enforce manifest ordering or contiguous ordinals.

Those belong in specialized validation.

One important distinction: source-span bounds require access to the referenced canonical message records. A validator that receives only chunk JSONL and sidecar metadata cannot fully verify that lineage.

**Next, inspect the message-record schema**, because it defines the content against which those offsets must be checked:

```bash
cat schemas/message_record_v1.json
```

## User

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

## Assistant

The message schema gives us the source-span reference contract.

A chunk span can be validated against a message using:

- `message_id` — exact canonical message reference.
- `document_id` — must match the chunk's document.
- `content` — canonical string being indexed.
- `content_hash` — independently verifiable message integrity.
- `role` — supports enforcing the user/assistant-only chunking policy.
- `source_order` — supports checking that spans follow conversation order.

Offsets should be interpreted as **end-exclusive Unicode codepoint indices** into the decoded Python `content` string, not UTF-8 byte offsets.

### Proposed implementation boundary

We now have enough schema information to define the specialized manifest layer:

1. `serialize_chunk_manifest_records()` — validate records, enforce canonical ordering, and serialize using the chunk-record schema.
2. `validate_chunk_manifest()` — validate the sidecar, canonical JSONL, record count, exact-byte hash, specialized manifest identity, chunk IDs, content hashes, and policy consistency.
3. A separate lineage check — accept normalized message records and verify span references, bounds, document ownership, and role eligibility.

This keeps generic intake validation unchanged and avoids pretending that sidecar-only validation can prove source-span correctness.

**Before writing implementation code, inspect the current schema tests and provenance exports together.** Run:

```bash id="m3k8qa"
sed -n '1,80p' src/cics/provenance/__init__.py && sed -n '1,120p' src/cics/schemas.py
```

I want to confirm the public API conventions and schema-loading behavior before adding the new module.

## User

from .hashing import blake3_hex, canonical_json_bytes, hash_canonical_json, hash_file
from .identity import (
    chunk_id,
    chunk_manifest_id,
    document_id_from_fingerprint,
    document_id_from_native,
    edge_id,
    embedding_build_id,
    message_id,
    manifest_id,
    new_artifact_id,
    node_id,
    source_id,
    validate_artifact_id,
    validate_entity_id,
    validate_hash_id,
)

__all__ = [
    "blake3_hex",
    "canonical_json_bytes",
    "chunk_id",
    "chunk_manifest_id",
    "document_id_from_fingerprint",
    "document_id_from_native",
    "edge_id",
    "embedding_build_id",
    "hash_canonical_json",
    "hash_file",
    "message_id",
    "manifest_id",
    "new_artifact_id",
    "node_id",
    "source_id",
    "validate_artifact_id",
    "validate_entity_id",
    "validate_hash_id",
]
"""Shared loading and validation for canonical CICS JSON schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
    "chunk": "chunk_record_v1.json",
    "embedding_manifest": "embedding_manifest_record_v1.json",
    "vector_payload": "vector_payload_v1.json",
    "artifact_metadata": "artifact_metadata_v1.json",
    "artifact_event": "artifact_event_v1.json",
    "entity": "entity_v1.json",
    "manifest_metadata": "manifest_metadata_v1.json",
    "chunk_manifest_metadata": "chunk_manifest_metadata_v1.json",
}


class SchemaValidationError(ValueError):
    """Raised when a record does not satisfy its canonical JSON schema."""


def default_schema_root() -> Path:
    """Return the repository's canonical schemas directory."""
    return Path(__file__).resolve().parents[2] / "schemas"


def load_validators(
    schema_root: str | Path | None = None,
    *,
    names: Iterable[str] | None = None,
) -> dict[str, Draft202012Validator]:
    """Load and compile selected canonical schemas.

    An explicit schema root supports isolated tests and controlled schema
    directories. If names is omitted, all registered schemas are loaded.
    """
    root = Path(schema_root) if schema_root is not None else default_schema_root()
    selected = tuple(SCHEMA_FILES if names is None else names)
    unknown = sorted(set(selected) - SCHEMA_FILES.keys())
    if unknown:
        raise KeyError(f"Unknown CICS schema names: {unknown}")

    validators: dict[str, Draft202012Validator] = {}
    for name in selected:
        schema_path = root / SCHEMA_FILES[name]
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str = "record",
) -> None:
    """Validate one record and report all errors in deterministic path order."""
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise SchemaValidationError(details)

## Assistant

Confirmed:

- `chunk_manifest_id` is already part of the public provenance API.
- The chunk-record and chunk-manifest-metadata schemas are both registered.
- `load_validators()` supports loading both schemas independently.
- Schema validation uses Draft 2020-12 with format checking.
- No changes to schema registration or provenance exports are needed for the specialized manifest module.

One implementation detail: the serializer should use `canonical_json_bytes()` from `cics.provenance`, if its behavior matches the existing manifest serializer. That avoids introducing a second JSON canonicalization convention.

**Next, inspect the canonical JSON helper.** Run:

```bash id="d8k4nq"
cat src/cics/provenance/hashing.py
```

After that, we can implement the specialized manifest module against the actual repository conventions, with focused tests.

## User

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import blake3


HASH_HEX_LENGTH = 64


def blake3_hex(data: bytes) -> str:
    return blake3.blake3(data).hexdigest()


def hash_file(path: str | Path, *, chunk_size: int = 1024 * 1024) -> str:
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_file():
        raise ValueError(f"Not a file: {resolved}")

    digest = blake3.blake3()
    with resolved.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize a policy/identity projection deterministically.

    Record manifests use their schema-defined field order. This helper is for
    hash projections whose contract declares object-key order insignificant.
    """

    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def hash_canonical_json(value: Any) -> str:
    return blake3_hex(canonical_json_bytes(value))

## Assistant

The helper confirms an important distinction: `canonical_json_bytes()` sorts every object key alphabetically, whereas manifest records use schema-defined property order. We should not use it directly for chunk JSONL records.

We can reuse it for identity projections, but the chunk-record serializer should follow `manifest.py`'s `_ordered_value()` approach.

### Implementation plan

Create a separate `src/cics/corpus/chunk_manifest.py` with:

- `serialize_chunk_manifest_records()`
- `chunk_manifest_hash()`
- `validate_chunk_manifest()`
- `validate_chunk_manifest_lineage()` for message-backed span checks.

The validator will verify the specialized identity projection, exact-byte hash, record count, canonical ordering, chunk IDs, content hashes, and chunker/policy consistency. Lineage validation will separately verify message references and Unicode codepoint offsets.

No existing intake functions will be modified.

**One final inspection before implementation:** let's check the current corpus test conventions and existing chunk identity tests so the new tests fit the repository rather than duplicating or conflicting with them.

```bash
sed -n '1,130p' tests/unit/test_manifest.py && sed -n '240,320p' tests/unit/test_identity.py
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


@pytest.mark.parametrize("separator", [b"\\r\\n", b"\\xe2\\x80\\xa8"])
def test_validate_manifest_rejects_non_lf_record_separators(separator):
    data = serialize_manifest_records([source_record()], "sources")
    metadata = metadata_for(data)
    malformed = data[:-1] + separator
    metadata["manifest_hash"] = manifest_hash(malformed)
    metadata["manifest_id"] = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version=metadata["manifest_version"],
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=[],
        policy_hash=metadata["policy_hash"],
    )
    with pytest.raises(ManifestValidationError, match="LF"):
        validate_manifest(metadata, malformed, "sources")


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


def _chunk_manifest_identity_arguments() -> dict[str, str]:
    return {
        "source_manifest_id": "mft_" + "a" * 64,
        "source_manifest_hash": blake3_hex(b"sources"),
        "document_manifest_id": "mft_" + "b" * 64,
        "document_manifest_hash": blake3_hex(b"documents"),
        "message_manifest_id": "mft_" + "c" * 64,
        "message_manifest_hash": blake3_hex(b"messages"),
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": blake3_hex(b"chunk policy"),
        "record_schema_id": "cics.chunk_record.v1",
    }


def test_chunk_manifest_identity_is_deterministic_and_namespaced() -> None:
    arguments = _chunk_manifest_identity_arguments()
    first = chunk_manifest_id(**arguments)

    assert first == chunk_manifest_id(**arguments)
    assert re.fullmatch(r"mft_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="mft") == first


@pytest.mark.parametrize("field,replacement", [
    ("source_manifest_id", "mft_" + "d" * 64),
    ("source_manifest_hash", blake3_hex(b"changed sources")),
    ("document_manifest_id", "mft_" + "d" * 64),
    ("document_manifest_hash", blake3_hex(b"changed documents")),
    ("message_manifest_id", "mft_" + "d" * 64),
    ("message_manifest_hash", blake3_hex(b"changed messages")),
    ("chunker_id", "cics.other_chunker"),
    ("chunker_version", "2"),
    ("chunk_policy_hash", blake3_hex(b"changed chunk policy")),
    ("record_schema_id", "cics.other_chunk_record.v1"),
    ("manifest_schema_id", "cics.other_chunks_manifest.v1"),
    ("manifest_version", "2"),
])
def test_chunk_manifest_identity_changes_with_each_contract_input(
    field: str, replacement: str
) -> None:
    arguments = _chunk_manifest_identity_arguments()
    assert chunk_manifest_id(**{**arguments, field: replacement}) != chunk_manifest_id(**arguments)


@pytest.mark.parametrize("field,replacement", [
    ("source_manifest_id", "bad"),
    ("document_manifest_id", "src_" + "a" * 64),
    ("message_manifest_id", "mft_" + "A" * 64),
    ("source_manifest_hash", "bad"),
    ("document_manifest_hash", "A" * 64),
    ("message_manifest_hash", "g" * 64),
    ("chunk_policy_hash", "0" * 63),
])
def test_chunk_manifest_identity_rejects_malformed_ids_and_hashes(
    field: str, replacement: str
) -> None:
    with pytest.raises(ValueError):
        chunk_manifest_id(**{**_chunk_manifest_identity_arguments(), field: replacement})


@pytest.mark.parametrize("field", [
    "chunker_id", "chunker_version", "record_schema_id",
    "manifest_schema_id", "manifest_version",
])
def test_chunk_manifest_identity_rejects_empty_contract_fields(field: str) -> None:
    with pytest.raises(ValueError):
        chunk_manifest_id(**{**_chunk_manifest_identity_arguments(), field: " "})


def test_manifest_identity_is_deterministic_and_namespaced() -> None:
    arguments = {
        "manifest_schema_id": "cics.sources_manifest",
        "manifest_version": "1",
        "record_schema_id": "source_record_v1",
        "manifest_hash": blake3_hex(b"canonical manifest bytes"),
        "input_manifest_refs": [],
        "policy_hash": blake3_hex(b"intake policy"),
    }

## Assistant

The existing tests establish the conventions we should preserve: deterministic serialization, exact-byte hashing, strict rejection of noncanonical JSONL, and identity validation.

The specialized chunk-manifest tests should extend those conventions without changing `test_manifest.py` or the six intake families.

One implementation detail still needs confirmation before I write the module: the exact `chunk_id()` signature and its source-span input format.

Run:

```bash
sed -n '1,165p' src/cics/provenance/identity.py
```

Then I can implement the chunk-manifest serializer and validator against the actual identity API rather than assume its argument structure.

## User

from __future__ import annotations

import re
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from .hashing import HASH_HEX_LENGTH, blake3_hex, canonical_json_bytes


_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb", "mft"}
_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb|mft)_[a-f0-9]{64}$")
_ARTIFACT_ID_RE = re.compile(r"^art_[a-f0-9]{32}$")
_ENTITY_ID_RE = re.compile(r"^ent_[a-z0-9][a-z0-9._-]*$")

_RAW_HASH_RE = re.compile(rf"^[a-f0-9]{{{HASH_HEX_LENGTH}}}$")


def _validate_raw_hash(value: str, *, field: str) -> None:
    if not isinstance(value, str) or not _RAW_HASH_RE.fullmatch(value):
        raise ValueError(
            f"{field} must be a {HASH_HEX_LENGTH}-character lowercase hex hash"
        )



def _hash_id(prefix: str, payload: bytes) -> str:
    if prefix not in _HASH_ID_PREFIXES:
        raise ValueError(f"Unsupported hash ID prefix: {prefix}")
    return f"{prefix}_{blake3_hex(payload)}"


def source_id(source_format: str, exact_source_bytes: bytes) -> str:
    if not source_format.strip():
        raise ValueError("source_format must be non-empty")
    return _hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes)


def document_id_from_native(
    source_format: str,
    native_object_type: str,
    native_document_id: str,
) -> str:
    parts = (source_format, native_object_type, native_document_id)
    if any(not part.strip() for part in parts):
        raise ValueError("Native document identity fields must be non-empty")
    payload = b"\0".join(part.encode("utf-8") for part in parts)
    return _hash_id("doc", payload)


def document_id_from_fingerprint(
    source_format: str,
    canonicalization_version: str,
    canonical_document: Mapping[str, Any] | Sequence[Any],
) -> str:
    if not source_format.strip() or not canonicalization_version.strip():
        raise ValueError("source_format and canonicalization_version must be non-empty")
    payload = (
        source_format.encode("utf-8")
        + b"\0"
        + canonicalization_version.encode("utf-8")
        + b"\0"
        + canonical_json_bytes(canonical_document)
    )
    return _hash_id("doc", payload)

def node_id(document_id: str, native_node_id: str) -> str:
    """Return a deterministic identity for a graph node within a document."""
    validate_hash_id(document_id, expected_prefix="doc")

    if not isinstance(native_node_id, str) or not native_node_id.strip():
        raise ValueError("native_node_id must be a non-empty string")

    payload = (
        document_id.encode("ascii")
        + b"\0"
        + native_node_id.encode("utf-8")
    )
    return _hash_id("node", payload)



def edge_id(
    document_id: str,
    *,
    relationship_type: str,
    source_native_node_id: str,
    target_native_node_id: str,
    source_locator: Mapping[str, Any],
    edge_ordinal: int,
    native_edge_id: str | None = None,
) -> str:
    """Return a deterministic, document-scoped identity for a graph edge."""
    validate_hash_id(document_id, expected_prefix="doc")
    required = {
        "relationship_type": relationship_type,
        "source_native_node_id": source_native_node_id,
        "target_native_node_id": target_native_node_id,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if not isinstance(source_locator, Mapping) or not source_locator:
        raise ValueError("source_locator must be a non-empty mapping")
    if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0:
        raise ValueError("edge_ordinal must be a non-negative integer")

    if native_edge_id is not None:
        if not isinstance(native_edge_id, str) or not native_edge_id.strip():
            raise ValueError("native_edge_id must be a non-empty string when provided")
        projection = {"native_edge_id": native_edge_id}
    else:
        projection = {
            "relationship_type": relationship_type,
            "source_native_node_id": source_native_node_id,
            "target_native_node_id": target_native_node_id,
            "source_locator": dict(source_locator),
        }

    payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection)
    return _hash_id("edge", payload)


def message_id(document_id: str, native_or_deterministic_locator: str) -> str:
    validate_hash_id(document_id, expected_prefix="doc")
    if not native_or_deterministic_locator.strip():
        raise ValueError("message locator must be non-empty")
    payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8")
    return _hash_id("msg", payload)


def chunk_id(
    *,
    document_id: str,
    source_spans: Sequence[Mapping[str, Any]],
    content_hash: str,
    chunker_id: str,
    chunker_version: str,
    chunk_policy_hash: str,
) -> str:
    validate_hash_id(document_id, expected_prefix="doc")
    if not source_spans:
        raise ValueError("source_spans must be non-empty")
    for value, name in (
        (content_hash, "content_hash"),
        (chunker_id, "chunker_id"),
        (chunker_version, "chunker_version"),
        (chunk_policy_hash, "chunk_policy_hash"),
    ):
        if not value.strip():
            raise ValueError(f"{name} must be non-empty")

    projection = {
        "document_id": document_id,
        "source_spans": list(source_spans),
        "content_hash": content_hash,
        "chunker_id": chunker_id,
        "chunker_version": chunker_version,
        "chunk_policy_hash": chunk_policy_hash,
    }
    return _hash_id("chk", canonical_json_bytes(projection))


def embedding_build_id(
    *,

## Assistant

The `chunk_id()` signature is now confirmed. Its identity projection binds the document, ordered source spans, content hash, chunker identity, and policy hash.

There is one validation gap to account for: `chunk_id()` checks that its inputs are nonempty, but does not independently validate span structure or hash format. The specialized validator must perform those checks before recomputing and comparing each chunk ID.

We now have the required contracts to implement the module. Before adding it, I need the current corpus package exports so the new API can be exposed consistently.

Run:

```bash
cat src/cics/corpus/__init__.py
```

## User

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
    "CorpusValidationError",
    "validate_corpus",
]

from .validation import CorpusValidationError, validate_corpus

## Assistant

The package uses explicit imports and `__all__`, so the specialized functions can be added without disturbing the generic API.

We have completed the contract inspection. The implementation can now proceed.

I recommend keeping the specialized functionality in `src/cics/corpus/chunk_manifest.py`, exporting its functions from `corpus/__init__.py`, and adding `tests/unit/test_chunk_manifest.py`.

One important boundary: `validate_chunk_manifest()` will validate the manifest itself; `validate_chunk_manifest_lineage()` will additionally require normalized message records to prove source-span references and bounds. This avoids a false claim of complete lineage validation when only the sidecar and JSONL are available.

**Next, create the module and tests.** I can provide the guarded file-creation command, one operation at a time, preserving all existing changes.

## User

do it

## Assistant

First, confirm the exact validation and schema-loader interfaces so the new module uses the existing infrastructure without changing it.

Run this from the CICS repository root:

```bash
sed -n '1,240p' src/cics/corpus/validation.py && printf '\n--- SCHEMA API ---\n' && sed -n '1,220p' src/cics/schemas.py
```
