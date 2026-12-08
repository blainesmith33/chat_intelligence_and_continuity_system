# Explain Data Export (89)

- Conversation ID: `6b0cb301-fee8-83e8-b804-831bcb0c1e30`
- Exported: 2026-12-08T22:11:16.596Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

<badge color="success">238 tests passed</badge>

The turn-boundary clarification is now covered by the configuration tests. Both verification runs passed:

- Configuration tests: **26 passed**
- Full suite: **238 passed**
- `git diff --check`: passed (no reported whitespace errors)

The versioned chunking policy contract is now more precise about `end_turn` behavior.

**Next recommended step:** review the complete policy diff, then define the chunker’s deterministic turn-grouping algorithm before implementing chunk generation. We should keep the work uncommitted and continue to defer embeddings and vector storage.

## User

keep going, keep providing the next steps unless you need my input, or  you can't do more.

## Assistant

I'll continue through the CICS consolidation without waiting for approval at every step. I'll stop only when a design decision genuinely requires your input or when I cannot safely proceed without repository evidence.

### Next: establish the chunk-record implementation contract

Before writing the chunker, we need to align its output with the existing schemas, deterministic identity functions, and graph representation. Otherwise, we risk creating a chunk format that conflicts with the existing manifests.

Run this single command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '\n===== CHUNK RECORD SCHEMA =====\n' && cat schemas/chunk_record_v1.json && printf '\n===== CHUNK MANIFEST SCHEMA =====\n' && cat schemas/chunk_manifest_metadata_v1.json && printf '\n===== CHUNK IDENTITY =====\n' && sed -n '1,280p' src/cics/provenance/identity.py && printf '\n===== CHUNK MANIFEST IMPLEMENTATION =====\n' && sed -n '1,320p' src/cics/corpus/chunk_manifest.py && printf '\n===== GRAPH SCHEMA =====\n' && cat schemas/conversation_graph_record_v1.json
```

The next implementation target will be the deterministic turn-grouping and chunk-generation layer, with tests first. We will preserve the existing manifest and identity contracts rather than redesign them.

## User

===== CHUNK RECORD SCHEMA =====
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

===== CHUNK MANIFEST SCHEMA =====
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "cics.chunk_manifest_metadata.v1",
  "title": "CICS Chunk Manifest Metadata v1",
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "manifest_id": {
      "type": "string",
      "pattern": "^mft_[a-f0-9]{64}$"
    },
    "manifest_schema_id": {
      "const": "cics.chunks_manifest.v1"
    },
    "manifest_version": {
      "const": "1"
    },
    "manifest_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "record_count": {
      "type": "integer",
      "minimum": 0
    },
    "record_schema_id": {
      "const": "cics.chunk_record.v1"
    },
    "source_manifest_id": {
      "type": "string",
      "pattern": "^mft_[a-f0-9]{64}$"
    },
    "source_manifest_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "document_manifest_id": {
      "type": "string",
      "pattern": "^mft_[a-f0-9]{64}$"
    },
    "document_manifest_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "message_manifest_id": {
      "type": "string",
      "pattern": "^mft_[a-f0-9]{64}$"
    },
    "message_manifest_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "chunker_id": {
      "type": "string",
      "minLength": 1
    },
    "chunker_version": {
      "type": "string",
      "minLength": 1
    },
    "chunk_policy_hash": {
      "type": "string",
      "pattern": "^[a-f0-9]{64}$"
    },
    "created_at_utc": {
      "type": "string",
      "format": "date-time"
    }
  },
  "required": [
    "manifest_id",
    "manifest_schema_id",
    "manifest_version",
    "manifest_hash",
    "record_count",
    "record_schema_id",
    "source_manifest_id",
    "source_manifest_hash",
    "document_manifest_id",
    "document_manifest_hash",
    "message_manifest_id",
    "message_manifest_hash",
    "chunker_id",
    "chunker_version",
    "chunk_policy_hash",
    "created_at_utc"
  ]
}

===== CHUNK IDENTITY =====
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
    chunk_manifest_hash: str,
    model_id: str,
    model_revision: str | None,
    vector_dimension: int,
    vector_dtype: str,
    embedding_policy_hash: str,
    implementation_id: str,
    implementation_version: str,
) -> str:
    if (
        isinstance(vector_dimension, bool)
        or not isinstance(vector_dimension, int)
        or vector_dimension <= 0
    ):
        raise ValueError("vector_dimension must be a positive integer")

    _validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash")
    _validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash")

    projection = {
        "chunk_manifest_hash": chunk_manifest_hash,
        "model_id": model_id,
        "model_revision": model_revision,
        "vector_dimension": vector_dimension,
        "vector_dtype": vector_dtype,
        "embedding_policy_hash": embedding_policy_hash,
        "implementation_id": implementation_id,
        "implementation_version": implementation_version,
    }

    for key, value in projection.items():
        if key == "model_revision" or key == "vector_dimension":
            continue
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be non-empty")

    return _hash_id("emb", canonical_json_bytes(projection))



def manifest_id(
    *,
    manifest_schema_id: str,
    manifest_version: str,
    record_schema_id: str,
    manifest_hash: str,
    input_manifest_refs: Sequence[Mapping[str, Any]],
    policy_hash: str,
) -> str:
    """Return a deterministic identity for a canonical intake manifest."""
    for name, value in (
        ("manifest_schema_id", manifest_schema_id),
        ("manifest_version", manifest_version),
        ("record_schema_id", record_schema_id),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")

    _validate_raw_hash(manifest_hash, field="manifest_hash")
    _validate_raw_hash(policy_hash, field="policy_hash")

    if isinstance(input_manifest_refs, (str, bytes)) or not isinstance(
        input_manifest_refs, Sequence
    ):
        raise ValueError("input_manifest_refs must be a sequence of references")

    normalized_refs = []
    required_fields = {"manifest_family", "manifest_id", "manifest_hash"}

    for index, reference in enumerate(input_manifest_refs):
        if not isinstance(reference, Mapping):
            raise ValueError(f"input_manifest_refs[{index}] must be a mapping")
        if set(reference) != required_fields:
            raise ValueError(
                f"input_manifest_refs[{index}] must contain exactly "
                "manifest_family, manifest_id, and manifest_hash"
            )

        family = reference["manifest_family"]
        upstream_id = reference["manifest_id"]
        upstream_hash = reference["manifest_hash"]

        if not isinstance(family, str) or not family.strip():
            raise ValueError(
                f"input_manifest_refs[{index}].manifest_family must be non-empty"
            )

        validate_hash_id(upstream_id, expected_prefix="mft")
        _validate_raw_hash(
            upstream_hash,
            field=f"input_manifest_refs[{index}].manifest_hash",
        )

        normalized_refs.append({
            "manifest_family": family,
            "manifest_id": upstream_id,
            "manifest_hash": upstream_hash,
        })

    normalized_refs.sort(
        key=lambda ref: (
            ref["manifest_family"],
            ref["manifest_id"],
            ref["manifest_hash"],
        )
    )

    if len({
        (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"])
        for ref in normalized_refs
    }) != len(normalized_refs):
        raise ValueError("input_manifest_refs must not contain duplicates")

    projection = {
        "manifest_schema_id": manifest_schema_id,

===== CHUNK MANIFEST IMPLEMENTATION =====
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
    """Validate chunk spans and reconstruct content from normalized messages.

    Source offsets are Unicode code-point indices. Multiple source slices
    are joined with exactly one LF character, which is not attributed to
    any source message.
    """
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

            expected_message_hash = blake3_hex(message["content"].encode("utf-8"))
            if message["content_hash"] != expected_message_hash:
                errors.append(
                    f"message_records[{index}] content_hash does not match content"
                )

            message_id = message["message_id"]
            if message_id in messages:
                errors.append(f"duplicate message_id {message_id!r}")
            else:
                messages[message_id] = message

        for chunk_index, chunk in enumerate(chunks):
            reconstructed_slices: list[str] = []
            previous_order: tuple[int, int, int, str] | None = None
            previous_end_by_message: dict[str, int] = {}
            valid_spans = True

            for span_index, span in enumerate(chunk["source_spans"]):
                message_id = span["message_id"]
                label = f"chunk[{chunk_index}].source_spans[{span_index}]"
                message = messages.get(message_id)

                if message is None:
                    errors.append(f"{label} references missing message {message_id!r}")
                    valid_spans = False
                    continue

                if message["document_id"] != chunk["document_id"]:
                    errors.append(f"{label} references a message from another document")
                    valid_spans = False
                    continue

                start = span["start_offset"]
                end = span["end_offset"]


===== GRAPH SCHEMA =====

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

## Assistant

The existing contracts establish several important constraints for the chunker:

1. **Chunk identity is already deterministic.** `chunk_id()` incorporates the document, ordered source spans, content hash, chunker ID/version, and policy hash. We should reuse it without changing its identity projection.
2. **Source spans are authoritative.** They use Unicode code-point offsets, with end-exclusive boundaries.
3. **Multi-message reconstruction is defined.** The existing lineage validator joins source slices with exactly one LF, which is not attributed to either message.
4. **Chunk ordinals are document-scoped and contiguous.** The manifest validator enforces canonical ordering and consistent chunk policy.
5. **The graph identifies the active branch through `current_node_id`.** A null value is valid and must produce no chunks.

There is one important implementation detail to settle through code inspection: how the lineage validator handles overlapping spans and verifies their order. The chunker must produce spans that satisfy those rules.

### Next: inspect the remaining lineage and message contracts

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '280,520p' src/cics/corpus/chunk_manifest.py && printf '\n===== MESSAGE SCHEMA =====\n' && cat schemas/message_record_v1.json && printf '\n===== DOCUMENT SCHEMA =====\n' && cat schemas/document_record_v1.json && printf '\n===== IDENTITY CHUNK FUNCTIONS =====\n' && rg -n -A85 '^def chunk_id|^def chunk_manifest_id' src/cics/provenance/identity.py && printf '\n===== EXISTING CHUNK TESTS =====\n' && sed -n '1,360p' tests/unit/test_chunk_manifest.py
```

After that, I can define the chunker input/output contract against the actual validators and write the turn-grouping tests before implementing the algorithm. No embedding or vector-store work will be introduced.

## User

validate_record(validators["message"], message, f"message_records[{index}]")
            except ValueError as exc:
                errors.append(str(exc))
                continue

            expected_message_hash = blake3_hex(message["content"].encode("utf-8"))
            if message["content_hash"] != expected_message_hash:
                errors.append(
                    f"message_records[{index}] content_hash does not match content"
                )

            message_id = message["message_id"]
            if message_id in messages:
                errors.append(f"duplicate message_id {message_id!r}")
            else:
                messages[message_id] = message

        for chunk_index, chunk in enumerate(chunks):
            reconstructed_slices: list[str] = []
            previous_order: tuple[int, int, int, str] | None = None
            previous_end_by_message: dict[str, int] = {}
            valid_spans = True

            for span_index, span in enumerate(chunk["source_spans"]):
                message_id = span["message_id"]
                label = f"chunk[{chunk_index}].source_spans[{span_index}]"
                message = messages.get(message_id)

                if message is None:
                    errors.append(f"{label} references missing message {message_id!r}")
                    valid_spans = False
                    continue

                if message["document_id"] != chunk["document_id"]:
                    errors.append(f"{label} references a message from another document")
                    valid_spans = False
                    continue

                start = span["start_offset"]
                end = span["end_offset"]

                if end > len(message["content"]):
                    errors.append(f"{label} end_offset exceeds message content length")
                    valid_spans = False
                    continue

                if start >= end:
                    errors.append(f"{label} has an empty or reversed source range")
                    valid_spans = False
                    continue

                order_key = (
                    message["source_order"],
                    start,
                    end,
                    message_id,
                )
                if previous_order is not None and order_key < previous_order:
                    errors.append(f"{label} is out of source order")
                    valid_spans = False
                previous_order = order_key

                previous_end = previous_end_by_message.get(message_id)
                if previous_end is not None and start < previous_end:
                    errors.append(f"{label} overlaps an earlier span from the same message")
                    valid_spans = False
                previous_end_by_message[message_id] = end

                reconstructed_slices.append(message["content"][start:end])

            if valid_spans and len(reconstructed_slices) == len(chunk["source_spans"]):
                reconstructed_content = "\n".join(reconstructed_slices)
                if reconstructed_content != chunk["content"]:
                    errors.append(
                        f"chunk[{chunk_index}] content does not match reconstructed source spans"
                    )

        if errors:
            raise ChunkManifestValidationError(errors)
    except ChunkManifestValidationError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc

===== MESSAGE SCHEMA =====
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

===== DOCUMENT SCHEMA =====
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

===== IDENTITY CHUNK FUNCTIONS =====
132:def chunk_id(
133-    *,
134-    document_id: str,
135-    source_spans: Sequence[Mapping[str, Any]],
136-    content_hash: str,
137-    chunker_id: str,
138-    chunker_version: str,
139-    chunk_policy_hash: str,
140-) -> str:
141-    validate_hash_id(document_id, expected_prefix="doc")
142-    if not source_spans:
143-        raise ValueError("source_spans must be non-empty")
144-    for value, name in (
145-        (content_hash, "content_hash"),
146-        (chunker_id, "chunker_id"),
147-        (chunker_version, "chunker_version"),
148-        (chunk_policy_hash, "chunk_policy_hash"),
149-    ):
150-        if not value.strip():
151-            raise ValueError(f"{name} must be non-empty")
152-
153-    projection = {
154-        "document_id": document_id,
155-        "source_spans": list(source_spans),
156-        "content_hash": content_hash,
157-        "chunker_id": chunker_id,
158-        "chunker_version": chunker_version,
159-        "chunk_policy_hash": chunk_policy_hash,
160-    }
161-    return _hash_id("chk", canonical_json_bytes(projection))
162-
163-
164-def embedding_build_id(
165-    *,
166-    chunk_manifest_hash: str,
167-    model_id: str,
168-    model_revision: str | None,
169-    vector_dimension: int,
170-    vector_dtype: str,
171-    embedding_policy_hash: str,
172-    implementation_id: str,
173-    implementation_version: str,
174-) -> str:
175-    if (
176-        isinstance(vector_dimension, bool)
177-        or not isinstance(vector_dimension, int)
178-        or vector_dimension <= 0
179-    ):
180-        raise ValueError("vector_dimension must be a positive integer")
181-
182-    _validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash")
183-    _validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash")
184-
185-    projection = {
186-        "chunk_manifest_hash": chunk_manifest_hash,
187-        "model_id": model_id,
188-        "model_revision": model_revision,
189-        "vector_dimension": vector_dimension,
190-        "vector_dtype": vector_dtype,
191-        "embedding_policy_hash": embedding_policy_hash,
192-        "implementation_id": implementation_id,
193-        "implementation_version": implementation_version,
194-    }
195-
196-    for key, value in projection.items():
197-        if key == "model_revision" or key == "vector_dimension":
198-            continue
199-        if not isinstance(value, str) or not value.strip():
200-            raise ValueError(f"{key} must be non-empty")
201-
202-    return _hash_id("emb", canonical_json_bytes(projection))
203-
204-
205-
206-def manifest_id(
207-    *,
208-    manifest_schema_id: str,
209-    manifest_version: str,
210-    record_schema_id: str,
211-    manifest_hash: str,
212-    input_manifest_refs: Sequence[Mapping[str, Any]],
213-    policy_hash: str,
214-) -> str:
215-    """Return a deterministic identity for a canonical intake manifest."""
216-    for name, value in (
217-        ("manifest_schema_id", manifest_schema_id),
--
291:def chunk_manifest_id(
292-    *,
293-    source_manifest_id: str,
294-    source_manifest_hash: str,
295-    document_manifest_id: str,
296-    document_manifest_hash: str,
297-    message_manifest_id: str,
298-    message_manifest_hash: str,
299-    chunker_id: str,
300-    chunker_version: str,
301-    chunk_policy_hash: str,
302-    record_schema_id: str,
303-    manifest_schema_id: str = "cics.chunks_manifest.v1",
304-    manifest_version: str = "1",
305-) -> str:
306-    """Return a deterministic identity for a chunk manifest build.
307-
308-    Output manifest bytes/count and creation time are intentionally excluded
309-    so the identity represents its upstream inputs and processing contract.
310-    """
311-    for name, value in (
312-        ("source_manifest_id", source_manifest_id),
313-        ("document_manifest_id", document_manifest_id),
314-        ("message_manifest_id", message_manifest_id),
315-    ):
316-        validate_hash_id(value, expected_prefix="mft")
317-
318-    for name, value in (
319-        ("source_manifest_hash", source_manifest_hash),
320-        ("document_manifest_hash", document_manifest_hash),
321-        ("message_manifest_hash", message_manifest_hash),
322-        ("chunk_policy_hash", chunk_policy_hash),
323-    ):
324-        _validate_raw_hash(value, field=name)
325-
326-    for name, value in (
327-        ("chunker_id", chunker_id),
328-        ("chunker_version", chunker_version),
329-        ("record_schema_id", record_schema_id),
330-        ("manifest_schema_id", manifest_schema_id),
331-        ("manifest_version", manifest_version),
332-    ):
333-        if not isinstance(value, str) or not value.strip():
334-            raise ValueError(f"{name} must be a non-empty string")
335-
336-    projection = {
337-        "manifest_schema_id": manifest_schema_id,
338-        "manifest_version": manifest_version,
339-        "source_manifest_id": source_manifest_id,
340-        "source_manifest_hash": source_manifest_hash,
341-        "document_manifest_id": document_manifest_id,
342-        "document_manifest_hash": document_manifest_hash,
343-        "message_manifest_id": message_manifest_id,
344-        "message_manifest_hash": message_manifest_hash,
345-        "chunker_id": chunker_id,
346-        "chunker_version": chunker_version,
347-        "chunk_policy_hash": chunk_policy_hash,
348-        "record_schema_id": record_schema_id,
349-    }
350-    return _hash_id("mft", canonical_json_bytes(projection))
351-
352-def new_artifact_id() -> str:
353-    return f"art_{uuid.uuid4().hex}"
354-
355-
356-def validate_hash_id(value: str, *, expected_prefix: str | None = None) -> str:
357-    match = _HASH_ID_RE.fullmatch(value)
358-    if not match:
359-        raise ValueError(f"Invalid canonical hash ID: {value!r}")
360-    if expected_prefix is not None and match.group(1) != expected_prefix:
361-        raise ValueError(f"Expected {expected_prefix}_ ID, got {value!r}")
362-    return value
363-
364-
365-def validate_artifact_id(value: str) -> str:
366-    if not _ARTIFACT_ID_RE.fullmatch(value):
367-        raise ValueError(f"Invalid artifact ID: {value!r}")
368-    return value
369-
370-
371-def validate_entity_id(value: str) -> str:
372-    if not _ENTITY_ID_RE.fullmatch(value):
373-        raise ValueError(f"Invalid governed entity ID: {value!r}")
374-    return value

===== EXISTING CHUNK TESTS =====
"""Tests for the specialized chunk-manifest contract."""

import json

import pytest

from cics.corpus.chunk_manifest import (
    ChunkManifestValidationError,
    chunk_manifest_hash,
    serialize_chunk_manifest_records,
    validate_chunk_manifest,
    validate_chunk_manifest_lineage,
)
from cics.provenance import blake3_hex, chunk_id, chunk_manifest_id


DOCUMENT_ID = "doc_" + "a" * 64
MESSAGE_ID = "msg_" + "b" * 64
SOURCE_ID = "src_" + "c" * 64
POLICY_HASH = "d" * 64


def message_record(content="hello world"):
    return {
        "schema_id": "cics.message_record.v1",
        "schema_version": 1,
        "message_id": MESSAGE_ID,
        "document_id": DOCUMENT_ID,
        "source_order": 0,
        "role": "user",
        "content": content,
        "content_hash": blake3_hex(content.encode("utf-8")),
        "source_locator": {"locator_type": "test", "value": "message-1"},
        "parser_id": "test-parser",
        "parser_version": "1.0",
    }


def chunk_record(content="hello", start=0, end=5):
    spans = [{
        "message_id": MESSAGE_ID,
        "start_offset": start,
        "end_offset": end,
    }]
    content_hash = __import__(
        "cics.provenance.hashing", fromlist=["blake3_hex"]
    ).blake3_hex(content.encode("utf-8"))
    fields = {
        "document_id": DOCUMENT_ID,
        "source_spans": spans,
        "content_hash": content_hash,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
    }
    return {
        "schema_id": "cics.chunk_record.v1",
        "schema_version": 1,
        "chunk_id": chunk_id(**fields),
        "document_id": DOCUMENT_ID,
        "chunk_ordinal": 0,
        "source_spans": spans,
        "content": content,
        "content_hash": content_hash,
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": POLICY_HASH,
    }


def metadata_for(data):
    fields = {
        "source_manifest_id": "mft_" + "1" * 64,
        "source_manifest_hash": "2" * 64,
        "document_manifest_id": "mft_" + "3" * 64,
        "document_manifest_hash": "4" * 64,
        "message_manifest_id": "mft_" + "5" * 64,
        "message_manifest_hash": "6" * 64,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
        "record_schema_id": "cics.chunk_record.v1",
    }
    return {
        "manifest_id": chunk_manifest_id(**fields),
        "manifest_schema_id": "cics.chunks_manifest.v1",
        "manifest_version": "1",
        "manifest_hash": chunk_manifest_hash(data),
        "record_count": 1 if data else 0,
        "record_schema_id": fields["record_schema_id"],
        "source_manifest_id": fields["source_manifest_id"],
        "source_manifest_hash": fields["source_manifest_hash"],
        "document_manifest_id": fields["document_manifest_id"],
        "document_manifest_hash": fields["document_manifest_hash"],
        "message_manifest_id": fields["message_manifest_id"],
        "message_manifest_hash": fields["message_manifest_hash"],
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": fields["chunk_policy_hash"],
        "created_at_utc": "2026-11-29T12:00:00Z",
    }


def test_chunk_jsonl_is_canonical_and_schema_ordered():
    record = chunk_record()
    data = serialize_chunk_manifest_records([record])

    assert data.startswith(b'{"schema_id":"cics.chunk_record.v1"')
    assert data.endswith(b"\n")
    assert data.count(b"\n") == 1
    assert json.loads(data)["chunk_id"] == record["chunk_id"]


def test_empty_chunk_manifest_serializes_to_empty_bytes():
    assert serialize_chunk_manifest_records([]) == b""


def test_chunk_manifest_accepts_matching_metadata_and_bytes():
    data = serialize_chunk_manifest_records([chunk_record()])
    validate_chunk_manifest(metadata_for(data), data)


def test_chunk_manifest_rejects_content_hash_mismatch():
    record = chunk_record()
    record["content_hash"] = "f" * 64

    with pytest.raises(ChunkManifestValidationError):
        serialize_chunk_manifest_records([record])


@pytest.mark.parametrize("mutation", ["hash", "count", "id"])
def test_chunk_manifest_rejects_metadata_integrity_mismatch(mutation):
    data = serialize_chunk_manifest_records([chunk_record()])
    metadata = metadata_for(data)

    if mutation == "hash":
        metadata["manifest_hash"] = "f" * 64
    elif mutation == "count":
        metadata["record_count"] = 2
    else:
        metadata["manifest_id"] = "mft_" + "f" * 64

    with pytest.raises(ChunkManifestValidationError):
        validate_chunk_manifest(metadata, data)


def test_chunk_manifest_rejects_noncanonical_jsonl():
    data = serialize_chunk_manifest_records([chunk_record()])
    malformed = data.replace(b',', b', ', 1)
    metadata = metadata_for(malformed)

    with pytest.raises(ChunkManifestValidationError):
        validate_chunk_manifest(metadata, malformed)


def test_chunk_manifest_lineage_accepts_valid_message_spans():
    data = serialize_chunk_manifest_records([chunk_record()])
    validate_chunk_manifest_lineage(
        metadata_for(data),
        data,
        [message_record()],
    )


def test_chunk_manifest_lineage_rejects_span_past_message_end():
    data = serialize_chunk_manifest_records([chunk_record(start=0, end=50)])

    with pytest.raises(ChunkManifestValidationError, match="exceeds message content length"):
        validate_chunk_manifest_lineage(
            metadata_for(data),
            data,
            [message_record()],
        )


def test_chunk_manifest_lineage_rejects_missing_message():
    data = serialize_chunk_manifest_records([chunk_record()])

    with pytest.raises(ChunkManifestValidationError, match="missing message"):
        validate_chunk_manifest_lineage(metadata_for(data), data, [])


def chunk_record_from_spans(spans, content):
    from cics.provenance.hashing import blake3_hex

    content_hash = blake3_hex(content.encode("utf-8"))
    fields = {
        "document_id": DOCUMENT_ID,
        "source_spans": spans,
        "content_hash": content_hash,
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "chunk_policy_hash": POLICY_HASH,
    }
    return {
        "schema_id": "cics.chunk_record.v1",
        "schema_version": 1,
        "chunk_id": chunk_id(**fields),
        "document_id": DOCUMENT_ID,
        "chunk_ordinal": 0,
        "source_spans": spans,
        "content": content,
        "content_hash": content_hash,
        "chunker_id": fields["chunker_id"],
        "chunker_version": fields["chunker_version"],
        "chunk_policy_hash": POLICY_HASH,
    }


def test_chunk_lineage_reconstructs_multiple_message_spans():
    second_id = "msg_" + "d" * 64
    messages = [
        message_record("hello"),
        {
            **message_record("world"),
            "message_id": second_id,
            "source_order": 1,
        },
    ]
    spans = [
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
        {"message_id": second_id, "start_offset": 0, "end_offset": 5},
    ]
    record = chunk_record_from_spans(spans, "hello\nworld")
    data = serialize_chunk_manifest_records([record])

    validate_chunk_manifest_lineage(metadata_for(data), data, messages)


def test_chunk_lineage_rejects_content_not_reconstructed_from_spans():
    second_id = "msg_" + "d" * 64
    messages = [
        message_record("hello"),
        {
            **message_record("world"),
            "message_id": second_id,
            "source_order": 1,
        },
    ]
    spans = [
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
        {"message_id": second_id, "start_offset": 0, "end_offset": 5},
    ]
    record = chunk_record_from_spans(spans, "helloworld")
    data = serialize_chunk_manifest_records([record])

    with pytest.raises(ChunkManifestValidationError, match="does not match reconstructed"):
        validate_chunk_manifest_lineage(metadata_for(data), data, messages)


def test_chunk_lineage_rejects_out_of_order_source_spans():
    second_id = "msg_" + "d" * 64
    messages = [
        message_record("hello"),
        {
            **message_record("world"),
            "message_id": second_id,
            "source_order": 1,
        },
    ]
    spans = [
        {"message_id": second_id, "start_offset": 0, "end_offset": 5},
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
    ]
    record = chunk_record_from_spans(spans, "world\nhello")
    data = serialize_chunk_manifest_records([record])

    with pytest.raises(ChunkManifestValidationError, match="out of source order"):
        validate_chunk_manifest_lineage(metadata_for(data), data, messages)


def test_chunk_lineage_rejects_overlapping_spans():
    spans = [
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
        {"message_id": MESSAGE_ID, "start_offset": 3, "end_offset": 7},
    ]
    record = chunk_record_from_spans(spans, "hello\nlo w")
    data = serialize_chunk_manifest_records([record])

    with pytest.raises(ChunkManifestValidationError, match="overlaps an earlier span"):
        validate_chunk_manifest_lineage(
            metadata_for(data), data, [message_record("hello world")]
        )


def test_chunk_lineage_uses_unicode_code_point_offsets():
    record = chunk_record(content="🙂", start=4, end=5)
    data = serialize_chunk_manifest_records([record])

    validate_chunk_manifest_lineage(
        metadata_for(data), data, [message_record("café🙂")]
    )

def test_chunk_lineage_rejects_message_content_hash_mismatch():
    message = message_record("hello")
    message["content_hash"] = "f" * 64
    data = serialize_chunk_manifest_records([chunk_record()])

    with pytest.raises(ChunkManifestValidationError, match="content_hash does not match content"):
        validate_chunk_manifest_lineage(
            metadata_for(data), data, [message]
        )

def test_chunk_lineage_rejects_duplicate_message_ids():
    message = message_record()
    data = serialize_chunk_manifest_records([chunk_record()])

    with pytest.raises(ChunkManifestValidationError, match="duplicate message_id"):
        validate_chunk_manifest_lineage(
            metadata_for(data), data, [message, dict(message)]
        )


def test_chunk_lineage_rejects_cross_document_message_reference():
    other_document_message = {
        **message_record(),
        "document_id": "doc_" + "e" * 64,
    }
    data = serialize_chunk_manifest_records([chunk_record()])

    with pytest.raises(
        ChunkManifestValidationError,
        match="references a message from another document",
    ):
        validate_chunk_manifest_lineage(
            metadata_for(data), data, [other_document_message]
        )


def test_chunk_lineage_rejects_reverse_ordered_disjoint_spans():
    spans = [
        {"message_id": MESSAGE_ID, "start_offset": 6, "end_offset": 11},
        {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5},
    ]
    record = chunk_record_from_spans(spans, "world\nhello")
    data = serialize_chunk_manifest_records([record])

    with pytest.raises(ChunkManifestValidationError, match="out of source order"):
        validate_chunk_manifest_lineage(
            metadata_for(data), data, [message_record("hello world")]
        )

## Assistant

The lineage rules are now clear. The chunk generator must satisfy these invariants:

- Every source span references an existing message in the same document.
- Spans are ordered by `source_order`, then offsets.
- Spans within a chunk cannot overlap within the same message.
- Chunk content is reconstructed by joining source slices with exactly one LF.
- Offsets count Unicode code points, not UTF-8 bytes.
- Empty source slices cannot be represented as spans, so empty messages must not contribute spans.
- Chunk IDs must be generated with the existing `chunk_id()` function.

One important distinction: the lineage validator checks each chunk independently. It does not require spans in different chunks to be disjoint, which permits the policy's bounded overlap.

### Next: identify the existing manifest and graph inputs

Before implementing the chunker, I need to confirm how the repository currently exposes document, message, and graph records. This determines the cleanest integration point and prevents duplicating ingestion logic.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '\n===== CORPUS MODULES =====\n' && find src/cics/corpus -maxdepth 2 -type f -name '*.py' -print | sort && printf '\n===== MANIFEST APIs =====\n' && rg -n '^def |^class ' src/cics/corpus src/cics/graph src/cics/ingestion && printf '\n===== GRAPH RECORD REFERENCES =====\n' && rg -n 'current_node_id|source_order|parent_message_id|children|message_id' src/cics/ingestion src/cics/graph tests/unit/test_chatgpt_export.py && printf '\n===== INGESTION OUTPUT TESTS =====\n' && sed -n '1,320p' tests/unit/test_chatgpt_export.py
```

Once those interfaces are established, I'll add the chunking module and test its behavior independently before connecting it to manifest production. No schema changes or embedding work.

## User

===== CORPUS MODULES =====
src/cics/corpus/chunking_policy.py
src/cics/corpus/chunk_manifest.py
src/cics/corpus/__init__.py
src/cics/corpus/manifest.py
src/cics/corpus/validation.py

===== MANIFEST APIs =====
src/cics/corpus/manifest.py
39:class ManifestValidationError(ValueError):
43:def _resolve_schema(schema: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]:
55:def _ordered_value(
88:def serialize_manifest_records(
141:def manifest_hash(manifest_bytes: bytes) -> str:
148:def validate_manifest(

src/cics/ingestion/chatgpt_export.py
50:class ChatGPTExportError(ValueError):
55:class ParsedConversation:
65:def _validate_record(validator: Any, record: dict[str, Any], label: str) -> None:
72:def _timestamp(value: Any) -> str | None:
89:def _content_projection(content: dict[str, Any]) -> str:
111:def _ordered_node_ids(mapping: dict[str, Any], root_id: str) -> list[str]:
134:def _validate_native_tree(mapping: dict[str, Any]) -> str:
188:def parse_export_bytes(
529:def parse_export_file(

src/cics/corpus/validation.py
24:class CorpusValidationError(ValueError):
32:def _records_from_jsonl(data: bytes) -> list[dict[str, Any]]:
38:def _index_records(
56:def validate_corpus(

src/cics/graph/validation.py
14:class GraphValidationError(ValueError):
23:def validate_conversation_graph(
147:def validate_graph_edges(
306:def validate_mapping_tree_projection(

src/cics/corpus/chunking_policy.py
14:def build_chunking_policy_projection(
68:def chunking_policy_hash(projection: dict[str, Any]) -> str:

src/cics/corpus/chunk_manifest.py
15:class ChunkManifestValidationError(ValueError):
23:def _ordered_value(value: Any, schema: Mapping[str, Any] | None = None) -> Any:
41:def _validate_record_set(
125:def serialize_chunk_manifest_records(
150:def chunk_manifest_hash(manifest_bytes: bytes) -> str:
157:def _parse_jsonl(data: bytes) -> list[dict[str, Any]]:
185:def validate_chunk_manifest(
253:def validate_chunk_manifest_lineage(

===== GRAPH RECORD REFERENCES =====
tests/unit/test_chatgpt_export.py
14:from cics.provenance.identity import message_id
47:                "children": ["null-node"],
51:                "children": ["user-node"],
56:                "children": ["assistant-node"],
73:                "children": [],
120:    assert [r["native_message_id"] for r in parsed.message_records] == [
124:    assert [r["source_order"] for r in parsed.message_records] == [0, 1]
125:    assert parsed.message_records[1]["parent_message_id"] == (
126:        parsed.message_records[0]["message_id"]
134:def test_message_identity_falls_back_when_native_id_is_unusable(
155:    assert record["message_id"] == message_id(
159:    assert "native_message_id" not in record
253:    data["mapping"]["root"]["children"] = [{}]
261:    data["mapping"]["root"]["children"] = ["null-node", "null-node"]
310:    first_export["mapping"]["root"]["children"].append("sibling-node")
313:        "children": [],
317:    reordered_export["mapping"]["root"]["children"].append("sibling-node")
320:        "children": [],
322:    reordered_export["mapping"]["root"]["children"].reverse()
358:                "children": ["A->B", "A"],
362:                "children": ["C"],
366:                "children": [],
370:                "children": ["B->C"],
374:                "children": [],

src/cics/graph/validation.py
96:        message_identifier = message.get("message_id")
101:                f"Message {message_identifier!r} belongs to document "
105:        if message_identifier in message_by_id:
107:                f"Duplicate message_id: {message_identifier!r}"
110:            message_by_id[message_identifier] = message
112:    referenced_message_ids: set[str] = set()
115:        message_identifier = node.get("message_id")
117:        if message_identifier is None:
120:        if message_identifier not in message_by_id:
123:                f"{message_identifier!r}"
125:        elif message_identifier in referenced_message_ids:
127:                f"Message {message_identifier!r} is referenced by "
131:            referenced_message_ids.add(message_identifier)
133:    current_node_id = graph_record.get("current_node_id")
134:    if current_node_id is not None and current_node_id not in node_by_id:
136:            f"Graph current_node_id references missing node "
137:            f"{current_node_id!r}"
140:    if not nodes and current_node_id is not None:
141:        errors.append("An empty graph cannot have a current_node_id")
351:            parent_children = node_by_id[parent_id].get(
354:            if node_identifier not in parent_children:

src/cics/ingestion/chatgpt_export.py
28:    message_id,
123:        children = mapping[current].get("children", [])
124:        stack.extend(reversed(children))
143:        children = node.get("children", [])
150:        if not isinstance(children, list):
152:                f"Node {native_id!r} has a non-list children field."
154:        if any(not isinstance(child, str) or not child for child in children):
158:        if len(children) != len(set(children)):
163:        for child in children:
175:            if native_id not in mapping[parent].get("children", []):
269:    message_ids: dict[str, str] = {}
273:            native_message_id = message.get("id")
275:                native_message_id
276:                if isinstance(native_message_id, str) and native_message_id.strip()
279:            message_ids[native_id] = message_id(document_identifier, locator)
317:        parent_message_id = (
318:            message_ids.get(parent_native_id)
323:        native_message_id = message.get("id")
327:            "message_id": message_ids[native_id],
329:            "source_order": message_order,
340:                {"native_message_id": native_message_id}
341:                if isinstance(native_message_id, str) and native_message_id.strip()
345:            "parent_message_id": parent_message_id,
403:                node_ids[child] for child in native_node.get("children", [])
405:            "message_id": message_ids.get(native_id),
422:        for child_native_id in mapping[parent_native_id].get("children", []):
471:        "current_node_id": (

===== INGESTION OUTPUT TESTS =====
import json

import pytest

from cics.ingestion.chatgpt_export import (
    ChatGPTExportError,
    CONTENT_PROJECTION_POLICY,
    PARSER_ID,
    PARSER_VERSION,
    PARSER_SCHEMA_NAMES,
    parse_export_bytes,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import message_id


def make_message(
    native_id: str,
    role: str,
    content: dict,
    *,
    parent_timestamp: float | None = None,
) -> dict:
    message = {
        "id": native_id,
        "author": {"role": role, "name": role},
        "content": content,
        "recipient": "all",
        "channel": None,
        "status": "finished_successfully",
        "weight": 1,
        "end_turn": role == "assistant",
        "create_time": parent_timestamp,
        "update_time": None,
    }
    return message


def make_export() -> dict:
    return {
        "conversation_id": "test-conversation-001",
        "title": "Synthetic parser regression",
        "current_node": "assistant-node",
        "mapping": {
            "root": {
                "parent": None,
                "children": ["null-node"],
            },
            "null-node": {
                "parent": "root",
                "children": ["user-node"],
                "message": None,
            },
            "user-node": {
                "parent": "null-node",
                "children": ["assistant-node"],
                "message": make_message(
                    "native-user-message",
                    "user",
                    {
                        "content_type": "text",
                        "parts": [
                            "first line",
                            {"asset_pointer": "asset://preserved"},
                            "second line",
                        ],
                    },
                    parent_timestamp=1700000000.25,
                ),
            },
            "assistant-node": {
                "parent": "user-node",
                "children": [],
                "message": make_message(
                    "native-assistant-message",
                    "assistant",
                    {
                        "content_type": "reasoning_recap",
                        "content": "This must not enter retrieval text.",
                    },
                ),
            },
        },
    }


def parse_fixture(data: dict | None = None):
    payload = json.dumps(
        data if data is not None else make_export(),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return parse_export_bytes(payload, observed_name="synthetic.raw.json")


def test_parses_all_record_families_and_validates_graph() -> None:
    parsed = parse_fixture()

    assert parsed.report["mapping_node_count"] == 4
    assert parsed.report["message_count"] == 2
    assert parsed.report["structural_node_count"] == 2
    assert parsed.report["edge_count"] == 3

    assert len(parsed.message_records) == 2
    assert len(parsed.node_records) == 4
    assert len(parsed.edge_records) == 3

    assert parsed.source_record["schema_id"] == "cics.source_record.v1"
    assert parsed.document_record["schema_id"] == "cics.document_record.v1"
    assert "content_hash" not in parsed.document_record
    assert parsed.graph_record["schema_id"] == "cics.conversation_graph_record.v1"
    assert all(r["schema_id"] == "cics.message_record.v1" for r in parsed.message_records)
    assert all(r["schema_id"] == "cics.graph_node_record.v1" for r in parsed.node_records)
    assert all(r["schema_id"] == "cics.graph_edge_record.v1" for r in parsed.edge_records)


def test_message_order_follows_depth_first_native_child_order() -> None:
    parsed = parse_fixture()

    assert [r["native_message_id"] for r in parsed.message_records] == [
        "native-user-message",
        "native-assistant-message",
    ]
    assert [r["source_order"] for r in parsed.message_records] == [0, 1]
    assert parsed.message_records[1]["parent_message_id"] == (
        parsed.message_records[0]["message_id"]
    )


@pytest.mark.parametrize(
    "native_id_state",
    ["missing", "null", "empty", "non_string"],
)
def test_message_identity_falls_back_when_native_id_is_unusable(
    native_id_state: str,
) -> None:
    data = make_export()
    message = data["mapping"]["user-node"]["message"]

    if native_id_state == "missing":
        message.pop("id")
    elif native_id_state == "null":
        message["id"] = None
    elif native_id_state == "empty":
        message["id"] = ""
    else:
        message["id"] = 123

    parsed = parse_fixture(data)
    record = next(
        item for item in parsed.message_records
        if item["source_locator"]["value"] == "user-node"
    )

    assert record["message_id"] == message_id(
        parsed.document_record["document_id"],
        "user-node",
    )
    assert "native_message_id" not in record


def test_structural_nodes_preserve_absent_and_null_message_states() -> None:
    parsed = parse_fixture()
    states = {
        record["native_node_id"]: record["metadata"]["message_state"]
        for record in parsed.node_records
    }

    assert states == {
        "root": "absent",
        "null-node": "null",
        "user-node": "present",
        "assistant-node": "present",
    }


def test_edges_preserve_native_order_and_resolved_endpoints() -> None:
    parsed = parse_fixture()

    assert [r["edge_ordinal"] for r in parsed.edge_records] == [0, 1, 2]
    assert [
        (
            r["source_endpoint"]["native_node_id"],
            r["target_endpoint"]["native_node_id"],
        )
        for r in parsed.edge_records
    ] == [
        ("root", "null-node"),
        ("null-node", "user-node"),
        ("user-node", "assistant-node"),
    ]
    assert all(
        r["source_endpoint"]["resolution_status"] == "resolved"
        and r["target_endpoint"]["resolution_status"] == "resolved"
        for r in parsed.edge_records
    )


def test_text_projection_preserves_text_and_original_multimodal_content() -> None:
    parsed = parse_fixture()
    record = parsed.message_records[0]

    assert record["content"] == "first line\nsecond line"
    assert record["metadata"]["source_content"] == make_export()["mapping"]["user-node"]["message"]["content"]
    assert record["metadata"]["content_projection_policy"] == CONTENT_PROJECTION_POLICY


def test_reasoning_recap_is_excluded_but_original_content_is_preserved() -> None:
    parsed = parse_fixture()
    record = parsed.message_records[1]

    assert record["content"] == ""
    assert record["metadata"]["source_content"]["content"] == (
        "This must not enter retrieval text."
    )
    assert record["content_hash"] == blake3_hex(b"")


def test_source_provenance_uses_exact_input_bytes() -> None:
    data = make_export()
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    parsed = parse_export_bytes(raw, observed_name="/private/path/export.raw.json")

    assert parsed.source_record["content_hash"] == blake3_hex(raw)
    assert parsed.source_record["byte_length"] == len(raw)
    assert parsed.source_record["observed_name"] == "export.raw.json"


def test_parser_identity_and_policy_are_explicit() -> None:
    parsed = parse_fixture()

    assert parsed.report["parser_id"] == PARSER_ID
    assert parsed.report["parser_version"] == PARSER_VERSION
    assert parsed.report["content_projection_policy"] == CONTENT_PROJECTION_POLICY


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\xff\xfe",
        b"{invalid json",
        b"[]",
    ],
)
def test_rejects_invalid_json_inputs(raw: bytes) -> None:
    with pytest.raises(ChatGPTExportError):
        parse_export_bytes(raw)


def test_rejects_invalid_native_child_type_with_parser_error() -> None:
    data = make_export()
    data["mapping"]["root"]["children"] = [{}]

    with pytest.raises(ChatGPTExportError, match="invalid child reference"):
        parse_fixture(data)


def test_rejects_duplicate_native_child_references() -> None:
    data = make_export()
    data["mapping"]["root"]["children"] = ["null-node", "null-node"]

    with pytest.raises(ChatGPTExportError, match="duplicate child"):
        parse_fixture(data)


def test_rejects_invalid_message_timestamp() -> None:
    data = make_export()
    data["mapping"]["user-node"]["message"]["create_time"] = True

    with pytest.raises(ChatGPTExportError, match="timestamp type"):
        parse_fixture(data)


def test_rejects_invalid_current_node_reference() -> None:
    data = make_export()
    data["current_node"] = "missing-node"

    with pytest.raises(ChatGPTExportError, match="absent from mapping"):
        parse_fixture(data)


def test_rejects_non_list_text_parts() -> None:
    data = make_export()
    data["mapping"]["user-node"]["message"]["content"]["parts"] = "not-a-list"

    with pytest.raises(ChatGPTExportError, match="non-list parts"):
        parse_fixture(data)


def test_parser_loads_only_required_schemas(monkeypatch) -> None:
    import cics.ingestion.chatgpt_export as parser

    original_loader = parser.load_validators
    observed = {}

    def tracking_loader(schema_root=None, *, names=None):
        observed["names"] = tuple(names) if names is not None else None
        return original_loader(schema_root, names=names)

    monkeypatch.setattr(parser, "load_validators", tracking_loader)

    parse_fixture()

    assert observed["names"] == PARSER_SCHEMA_NAMES
    assert len(observed["names"]) == 6

def test_edge_identity_survives_native_sibling_reordering() -> None:
    first_export = make_export()
    first_export["mapping"]["root"]["children"].append("sibling-node")
    first_export["mapping"]["sibling-node"] = {
        "parent": "root",
        "children": [],
    }

    reordered_export = make_export()
    reordered_export["mapping"]["root"]["children"].append("sibling-node")
    reordered_export["mapping"]["sibling-node"] = {
        "parent": "root",
        "children": [],

## Assistant

The parser already produces the inputs we need. There is no reason to modify ingestion or duplicate native-tree traversal.

The important architectural decision is to make chunking consume normalized records:

- `document_record`
- `message_records`
- `node_records`
- `graph_record`

The chunker can then resolve the active branch from the graph, use message IDs attached to graph nodes, and preserve the parser's established `source_order`.

### Next: inspect the exact graph-node representation and parser return structure

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '45,75p' src/cics/ingestion/chatgpt_export.py && sed -n '380,495p' src/cics/ingestion/chatgpt_export.py && printf '\n===== GRAPH NODE SCHEMA =====\n' && cat schemas/graph_node_record_v1.json && printf '\n===== GRAPH VALIDATION ENTRY POINT =====\n' && sed -n '1,150p' src/cics/graph/validation.py && printf '\n===== PARSER RETURN =====\n' && sed -n '495,550p' src/cics/ingestion/chatgpt_export.py
```

With those details, I'll implement active-branch extraction and turn grouping as separately testable functions, then build chunk records on top of them.

## User

"graph_edge",
)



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


def _validate_record(validator: Any, record: dict[str, Any], label: str) -> None:
    try:
        validate_schema_record(validator, record, label)
    except SchemaValidationError as exc:
        raise ChatGPTExportError(str(exc)) from exc


def _timestamp(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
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
            edge_source_locator = {
                "locator_type": "mapping_parent_child",
                "value": json.dumps(
                    {
                        "parent_native_node_id": parent_native_id,
                        "child_native_node_id": child_native_id,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                ),
            }
            edge_records.append({
                "schema_id": "cics.graph_edge_record.v1",
                "schema_version": 1,
                "edge_id": edge_id(
                    document_identifier,
                    relationship_type="parent_child",
                    source_native_node_id=parent_native_id,
                    target_native_node_id=child_native_id,
                    source_locator=edge_source_locator,
                    edge_ordinal=edge_ordinal,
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
                "source_locator": edge_source_locator,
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

    validators = load_validators(schema_root, names=PARSER_SCHEMA_NAMES)

    _validate_record(validators["source"], source_record, "source")
    _validate_record(validators["document"], document_record, "document")
    _validate_record(validators["conversation_graph"], graph_record, "graph")

    for index, record in enumerate(message_records):
        _validate_record(validators["message"], record, f"message[{index}]")
    for index, record in enumerate(node_records):
        _validate_record(validators["graph_node"], record, f"node[{index}]")

===== GRAPH NODE SCHEMA =====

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

===== GRAPH VALIDATION ENTRY POINT =====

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

===== PARSER RETURN =====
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

## Assistant

The additional excerpts establish the graph-to-message relationship needed for chunking:

- `graph_record.current_node_id` identifies the active endpoint. A null value means there is no active branch.
- `graph_node_record.parent_node_id` provides the ancestry path. Walk from the current node toward the root, then reverse the path to recover chronological order.
- Structural nodes have `message_id: null`. Traverse them, but they contribute no message content.
- Resolve non-null `message_id` values against the document's message records.
- Filter to `user` and `assistant` roles only after resolving the active ancestry.

One important distinction for turn boundaries: `end_turn` is optional metadata. When it is explicitly boolean, `true` closes an assistant turn and `false` means the assistant may be continuing. Missing or non-boolean values need a deterministic fallback; the next user message is a reasonable fallback boundary. Tool messages should not become chunk content, but their graph nodes must not interrupt ancestry traversal.

The repository already has `src/cics/corpus/chunking_policy.py`. We should inspect and extend that existing policy module rather than create a duplicate.

Run this next:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,180p' src/cics/corpus/chunking_policy.py && sed -n '1,180p' src/cics/config/models.py && rg -n "chunking_policy|build_chunking_policy_projection|chunk_policy_hash" tests src/cics
```

That will let us reconcile the existing policy projection and hash with the agreed contract before changing anything.

## User

"""Versioned hybrid conversational chunking policy contract.""" \
&#x20;\
from \_\_future\_\_ import annotations \
&#x20;\
from typing import Any \
&#x20;\
from cics.provenance.hashing import hash_canonical_json \
&#x20;\
&#x20;\
POLICY_SCHEMA_ID = "cics.hybrid_chunking_policy.v1" \
POLICY_SCHEMA_VERSION = 1 \
&#x20;\
&#x20;\
def build_chunking_policy_projection( \
&#x20;   \*, \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   max_chunk_codepoints: int, \
&#x20;   max_overlap_codepoints: int, \
) -> dict[str, Any]\: \
&#x20;   """Build the complete, canonicalizable chunking policy projection.""" \
&#x20;\
&#x20;   return { \
&#x20;       "policy_schema_id": POLICY_SCHEMA_ID, \
&#x20;       "policy_schema_version": POLICY_SCHEMA_VERSION, \
&#x20;       "chunker_id": chunker_id, \
&#x20;       "chunker_version": chunker_version, \
&#x20;       "max_chunk_codepoints": max_chunk_codepoints, \
&#x20;       "max_overlap_codepoints": max_overlap_codepoints, \
&#x20;       "segmentation": { \
&#x20;           "strategy": "conversational_turn_windows", \
&#x20;           "active_branch": "root_to_current_node_ancestry", \
&#x20;           "structural_nodes": "traverse_without_emitting_content", \
&#x20;           "included_roles": ["user", "assistant"], \
&#x20;           "turn_boundary": { \
&#x20;               "preferred_signal": "assistant_metadata_end_turn_true", \
&#x20;               "fallback_when_end_turn_missing_or_non_boolean": ( \
&#x20;                   "next_user_message_starts_new_turn" \
&#x20;               ), \
&#x20;               "explicit_false": "assistant_message_continues_current_turn", \
&#x20;           }, \
&#x20;           "turn_preservation": "preserve_complete_adjacent_turns_when_within_limit", \
&#x20;       }, \
&#x20;       "oversized_turn_handling": { \
&#x20;           "strategy": "split_at_message_boundaries_then_content_boundaries", \
&#x20;       }, \
&#x20;       "overlap": { \
&#x20;           "maximum_codepoints": max_overlap_codepoints, \
&#x20;           "boundary_preference": ["message", "sentence"], \
&#x20;       }, \
&#x20;       "offsets": { \
&#x20;           "unit": "unicode_code_points", \
&#x20;           "convention": "start_inclusive_end_exclusive", \
&#x20;       }, \
&#x20;       "content_integrity": { \
&#x20;           "hash_algorithm": "blake3", \
&#x20;           "encoding": "utf-8", \
&#x20;           "hash_input": "exact_chunk_content", \
&#x20;       }, \
&#x20;       "ordering": ["document_id", "chunk_ordinal", "chunk_id"], \
&#x20;       "no_active_branch": { \
&#x20;           "output": "zero_chunks", \
&#x20;           "reason": "no_active_branch", \
&#x20;       }, \
&#x20;   } \
&#x20;\
&#x20;\
def chunking_policy_hash(projection: dict[str, Any]) -> str: \
&#x20;   """Return the canonical BLAKE3 hash of a complete policy projection.""" \
&#x20;\
&#x20;   return hash_canonical_json(projection) \
from \_\_future\_\_ import annotations \
&#x20;\
from dataclasses import dataclass \
from pathlib import Path \
&#x20;\
from cics.corpus.chunking_policy import ( \
&#x20;   build_chunking_policy_projection, \
&#x20;   chunking_policy_hash, \
) \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class PathsConfig: \
&#x20;   data_root: Path \
&#x20;   runtime_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class ArtifactsConfig: \
&#x20;   staging_root: Path \
&#x20;   committed_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class CorpusConfig: \
&#x20;   manifests_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class ChunkingConfig: \
&#x20;   chunker_id: str \
&#x20;   chunker_version: str \
&#x20;   max_chunk_codepoints: int \
&#x20;   max_overlap_codepoints: int \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class EmbeddingsConfig: \
&#x20;   model_id: str \
&#x20;   model_revision: str | None \
&#x20;   vector_dimension: int \
&#x20;   vector_dtype: str \
&#x20;   device: str \
&#x20;   normalize: bool \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class VectorStoreConfig: \
&#x20;   provider: str \
&#x20;   host: str \
&#x20;   port: int \
&#x20;   collection_logical_name: str \
&#x20;   distance_metric: str \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class RegistryConfig: \
&#x20;   policy_path: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class RuntimeConfig: \
&#x20;   checkpoint_root: Path \
&#x20;   log_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class CICSConfig: \
&#x20;   paths: PathsConfig \
&#x20;   artifacts: ArtifactsConfig \
&#x20;   corpus: CorpusConfig \
&#x20;   chunking: ChunkingConfig \
&#x20;   embeddings: EmbeddingsConfig \
&#x20;   vector_store: VectorStoreConfig \
&#x20;   registry: RegistryConfig \
&#x20;   runtime: RuntimeConfig \
&#x20;\
&#x20;   def chunking_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return the complete versioned policy that determines chunk output.""" \
&#x20;\
&#x20;       return build_chunking_policy_projection( \
&#x20;           chunker_id=self.chunking.chunker_id, \
&#x20;           chunker_version=self.chunking.chunker_version, \
&#x20;           max_chunk_codepoints=self.chunking.max_chunk_codepoints, \
&#x20;           max_overlap_codepoints=self.chunking.max_overlap_codepoints, \
&#x20;       ) \
&#x20;\
&#x20;   def chunking_policy_hash(self) -> str: \
&#x20;       """Return the canonical BLAKE3 hash of the complete chunking policy.""" \
&#x20;\
&#x20;       return chunking_policy_hash(self.chunking_policy_projection()) \
&#x20;\
&#x20;   def embedding_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return embedding settings that affect generated vector identity.""" \
&#x20;\
&#x20;       return { \
&#x20;           "model_id": self.embeddings.model_id, \
&#x20;           "model_revision": self.embeddings.model_revision, \
&#x20;           "vector_dimension": self.embeddings.vector_dimension, \
&#x20;           "vector_dtype": self.embeddings.vector_dtype, \
&#x20;           "normalize": self.embeddings.normalize, \
&#x20;       } \
&#x20;\
&#x20;   def vector_store_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return vector-store semantics that affect retrieval behavior.""" \
&#x20;\
&#x20;       return { \
&#x20;           "distance_metric": self.vector_store.distance_metric, \
&#x20;       } \
&#x20;\
&#x20;   def processing_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return the composed output-semantic policy for canonical hashing. \
&#x20;\
&#x20;       Deployment paths, hosts, ports, device selection, checkpoints, and logs \
&#x20;       are deliberately excluded. \
&#x20;       """ \
&#x20;\
&#x20;       return { \
&#x20;           "chunking": self.chunking_policy_projection(), \
&#x20;           "embeddings": self.embedding_policy_projection(), \
&#x20;           "vector_store": self.vector_store_policy_projection(), \
&#x20;       } \
tests/unit/test_schemas.py \
314:        "**chunk_policy_hash**": "3" \* 64, \
&#x20;\
tests/unit/test_chunk_manifest.py \
54:        "**chunk_policy_hash**": POLICY_HASH, \
67:        "**chunk_policy_hash**": POLICY_HASH, \
81:        "**chunk_policy_hash**": POLICY_HASH, \
99:        "**chunk_policy_hash**": fields["**chunk_policy_hash**"], \
193:        "**chunk_policy_hash**": POLICY_HASH, \
206:        "**chunk_policy_hash**": POLICY_HASH, \
&#x20;\
tests/unit/test_config.py \
142:        "chunking": load_config(config_path).**chunking_policy**\_projection(), \
205:def test\_**chunking_policy**\_hash_uses_canonical_chunking_projection( \
212:    assert config.**chunking_policy**\_hash() == hash_canonical_json( \
213:        config.**chunking_policy**\_projection() \
222:    projection = config.**chunking_policy**\_projection() \
223:    assert projection["policy_schema_id"] == "cics.hybrid\_**chunking_policy**.v1" \
286:        "chunking": config.**chunking_policy**\_projection(), \
&#x20;\
src/cics/config/models.py \
6:from cics.corpus.**chunking_policy** import ( \
7:    **build_chunking_policy_projection**, \
8:    **chunking_policy**\_hash, \
78:    def **chunking_policy**\_projection(self) -> dict[str, object]\: \
81:        return **build_chunking_policy_projection**( \
88:    def **chunking_policy**\_hash(self) -> str: \
91:        return **chunking_policy**\_hash(self.**chunking_policy**\_projection()) \
119:            "chunking": self.**chunking_policy**\_projection(), \
&#x20;\
tests/unit/test_identity.py \
153:        **chunk_policy_hash**=policy_hash, \
164:        **chunk_policy_hash**=policy_hash, \
252:        "**chunk_policy_hash**": blake3_hex(b"chunk policy"), \
275:    ("**chunk_policy_hash**", blake3_hex(b"changed chunk policy")), \
294:    ("**chunk_policy_hash**", "0" \* 63), \
&#x20;\
src/cics/corpus/chunking_policy.py \
10:POLICY_SCHEMA_ID = "cics.hybrid\_**chunking_policy**.v1" \
14:def **build_chunking_policy_projection**( \
68:def **chunking_policy**\_hash(projection: dict[str, Any]) -> str: \
&#x20;\
src/cics/provenance/identity.py \
139:    **chunk_policy_hash**: str, \
148:        (**chunk_policy_hash**, "**chunk_policy_hash**"), \
159:        "**chunk_policy_hash**": **chunk_policy_hash**, \
301:    **chunk_policy_hash**: str, \
322:        ("**chunk_policy_hash**", **chunk_policy_hash**), \
347:        "**chunk_policy_hash**": **chunk_policy_hash**, \
&#x20;\
src/cics/corpus/chunk_manifest.py \
86:            record["**chunk_policy_hash**"], \
111:                **chunk_policy_hash**=record["**chunk_policy_hash**"], \
228:            **chunk_policy_hash**=metadata_record["**chunk_policy_hash**"], \
240:                or record["**chunk_policy_hash**"] != metadata_record["**chunk_policy_hash**"]\
&#x20;\
&#x20;

## Assistant

The existing policy projection is consistent with the agreed contract. Its hash already captures the segmentation, turn-boundary, overlap, offset, and integrity rules. No policy changes are needed before implementing the chunker.

I’ll keep the implementation separate from ingestion and manifest validation. The first implementation layer will be active-branch extraction, with explicit handling for null endpoints, structural nodes, and invalid graph references.

Next, inspect the remaining configuration defaults and test fixtures so the chunker uses the repository's actual configuration conventions:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '\n===== CONFIG LOADING AND DEFAULTS =====\n' && rg -n "ChunkingConfig|chunker_id|max_chunk_codepoints|max_overlap_codepoints|def load_config" src/cics tests/unit && printf '\n===== GRAPH TREE VALIDATION =====\n' && sed -n '306,410p' src/cics/graph/validation.py && printf '\n===== CORPUS PACKAGE EXPORTS =====\n' && cat src/cics/corpus/__init__.py && printf '\n===== CONFIG TEST FIXTURES =====\n' && sed -n '1,115p' tests/unit/test_config.py
```

This is the last API-convention check before adding the active-branch implementation and its unit tests.

## User

\===== CONFIG LOADING AND DEFAULTS ===== \
tests/unit/test_schemas.py \
312:        "**chunker_id**": "cics.chat_chunker", \
&#x20;\
tests/unit/test_chunk_manifest.py \
52:        "**chunker_id**": "cics.chat_chunker", \
65:        "**chunker_id**": fields["**chunker_id**"], \
79:        "**chunker_id**": "cics.chat_chunker", \
97:        "**chunker_id**": fields["**chunker_id**"], \
191:        "**chunker_id**": "cics.chat_chunker", \
204:        "**chunker_id**": fields["**chunker_id**"], \
&#x20;\
tests/unit/test_config.py \
22:**chunker_id** = "cics.chat_chunker" \
24:**max_chunk_codepoints** = 4000 \
25:**max_overlap_codepoints** = 400 \
118:        ("**max_chunk_codepoints** = 4000", "**max_chunk_codepoints** = true"), \
119:        ("**max_chunk_codepoints** = 4000", "**max_chunk_codepoints** = 0"), \
120:        ("**max_overlap_codepoints** = 400", "**max_overlap_codepoints** = 4000"), \
181:        ("**max_chunk_codepoints** = 4000", "**max_chunk_codepoints** = 5000"), \
182:        ("**max_overlap_codepoints** = 400", "**max_overlap_codepoints** = 500"), \
225:    assert projection["**chunker_id**"] == "cics.chat_chunker" \
227:    assert projection["**max_chunk_codepoints**"] == 4000 \
228:    assert projection["**max_overlap_codepoints**"] == 400 \
&#x20;\
tests/unit/test_identity.py \
151:        **chunker_id**="cics.chat_chunker", \
162:        **chunker_id**="cics.chat_chunker", \
250:        "**chunker_id**": "cics.chat_chunker", \
273:    ("**chunker_id**", "cics.other_chunker"), \
304:    "**chunker_id**", "chunker_version", "record_schema_id", \
&#x20;\
src/cics/config/loader.py \
10:    **ChunkingConfig**, \
41:        "**chunker_id**", \
43:        "**max_chunk_codepoints**", \
44:        "**max_overlap_codepoints**", \
121:**def load_config**(path: str | Path | None = None) -> CICSConfig: \
164:    **max_chunk_codepoints** = \_require_int( \
165:        chunking, "**max_chunk_codepoints**", "chunking", minimum=1 \
167:    **max_overlap_codepoints** = \_require_int( \
168:        chunking, "**max_overlap_codepoints**", "chunking", minimum=0 \
170:    if **max_overlap_codepoints** >= **max_chunk_codepoints**: \
172:            "chunking.**max_overlap_codepoints** must be less than " \
173:            "chunking.**max_chunk_codepoints**" \
188:        chunking=**ChunkingConfig**( \
189:            **chunker_id**=\_require_str(chunking, "**chunker_id**", "chunking"), \
191:            **max_chunk_codepoints**=**max_chunk_codepoints**, \
192:            **max_overlap_codepoints**=**max_overlap_codepoints**, \
&#x20;\
src/cics/provenance/identity.py \
137:    **chunker_id**: str, \
146:        (**chunker_id**, "**chunker_id**"), \
157:        "**chunker_id**": **chunker_id**, \
299:    **chunker_id**: str, \
327:        ("**chunker_id**", **chunker_id**), \
345:        "**chunker_id**": **chunker_id**, \
&#x20;\
src/cics/config/models.py \
30:class **ChunkingConfig**: \
31:    **chunker_id**: str \
33:    **max_chunk_codepoints**: int \
34:    **max_overlap_codepoints**: int \
72:    chunking: **ChunkingConfig** \
82:            **chunker_id**=self.chunking.**chunker_id**, \
84:            **max_chunk_codepoints**=self.chunking.**max_chunk_codepoints**, \
85:            **max_overlap_codepoints**=self.chunking.**max_overlap_codepoints**, \
&#x20;\
src/cics/corpus/chunking_policy.py \
16:    **chunker_id**: str, \
18:    **max_chunk_codepoints**: int, \
19:    **max_overlap_codepoints**: int, \
26:        "**chunker_id**": **chunker_id**, \
28:        "**max_chunk_codepoints**": **max_chunk_codepoints**, \
29:        "**max_overlap_codepoints**": **max_overlap_codepoints**, \
48:            "maximum_codepoints": **max_overlap_codepoints**, \
&#x20;\
src/cics/corpus/chunk_manifest.py \
84:            record["**chunker_id**"], \
109:                **chunker_id**=record["**chunker_id**"], \
226:            **chunker_id**=metadata_record["**chunker_id**"], \
238:                record["**chunker_id**"] != metadata_record["**chunker_id**"] \
&#x20;\
\===== GRAPH TREE VALIDATION ===== \
def validate_mapping_tree_projection( \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
) -> None: \
&#x20;   """Validate the strict tree projection of a conversation graph. \
&#x20;\
&#x20;   Call this explicitly when validating a source format whose parent/child \
&#x20;   relationships represent a mapping tree. \
&#x20;\
&#x20;   In addition to general graph integrity, this requires reciprocal \
&#x20;   parent/child references, exactly one root, complete reachability, and \
&#x20;   acyclic topology. \
&#x20;   """ \
&#x20;   nodes = list(node_records) \
&#x20;\
&#x20;   validate_conversation_graph(graph_record, nodes, message_records) \
&#x20;\
&#x20;   if not nodes: \
&#x20;       return \
&#x20;\
&#x20;   errors: list[str] = [] \
&#x20;   node_by_id = { \
&#x20;       node["node_id"]\: node \
&#x20;       for node in nodes \
&#x20;   } \
&#x20;\
&#x20;   roots: list[str] = [] \
&#x20;\
&#x20;   for node_identifier, node in node_by_id.items(): \
&#x20;       parent_id = node.get("parent_node_id") \
&#x20;       child_ids = node.get("child_node_ids", []) \
&#x20;\
&#x20;       if parent_id is None: \
&#x20;           roots.append(node_identifier) \
&#x20;       elif parent_id == node_identifier: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} cannot be its own parent" \
&#x20;           ) \
&#x20;       elif parent_id not in node_by_id: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} references missing parent " \
&#x20;               f"{parent_id!r}" \
&#x20;           ) \
&#x20;       else: \
&#x20;           parent_children = node_by_id[parent_id].get( \
&#x20;               "child_node_ids", [] \
&#x20;           ) \
&#x20;           if node_identifier not in parent_children: \
&#x20;               errors.append( \
&#x20;                   f"Parent {parent_id!r} does not list node " \
&#x20;                   f"{node_identifier!r} as a child" \
&#x20;               ) \
&#x20;\
&#x20;       for child_id in child_ids: \
&#x20;           if child_id == node_identifier: \
&#x20;               errors.append( \
&#x20;                   f"Node {node_identifier!r} cannot be its own child" \
&#x20;               ) \
&#x20;           elif child_id not in node_by_id: \
&#x20;               errors.append( \
&#x20;                   f"Node {node_identifier!r} references missing child " \
&#x20;                   f"{child_id!r}" \
&#x20;               ) \
&#x20;           elif node_by_id[child_id].get("parent_node_id") != node_identifier: \
&#x20;               errors.append( \
&#x20;                   f"Child {child_id!r} does not identify " \
&#x20;                   f"{node_identifier!r} as its parent" \
&#x20;               ) \
&#x20;\
&#x20;   if len(roots) != 1: \
&#x20;       errors.append( \
&#x20;           "A non-empty mapping-tree projection must have exactly one " \
&#x20;           f"root; found {len(roots)}" \
&#x20;       ) \
&#x20;\
&#x20;   if len(roots) == 1: \
&#x20;       visited: set[str] = set() \
&#x20;       active: set[str] = set() \
&#x20;       stack: list[tuple[str, bool]] = [(roots[0], False)] \
&#x20;\
&#x20;       while stack: \
&#x20;           node_identifier, exiting = stack.pop() \
&#x20;\
&#x20;           if exiting: \
&#x20;               active.discard(node_identifier) \
&#x20;               visited.add(node_identifier) \
&#x20;               continue \
&#x20;\
&#x20;           if node_identifier in active: \
&#x20;               errors.append( \
&#x20;                   f"Cycle detected at node {node_identifier!r}" \
&#x20;               ) \
&#x20;               continue \
&#x20;\
&#x20;           if node_identifier in visited: \
&#x20;               continue \
&#x20;\
&#x20;           active.add(node_identifier) \
&#x20;           stack.append((node_identifier, True)) \
&#x20;\
&#x20;           child_ids = node_by_id[node_identifier].get( \
&#x20;               "child_node_ids", [] \
&#x20;           ) \
&#x20;\
&#x20;\
\===== CORPUS PACKAGE EXPORTS ===== \
"""Canonical corpus and manifest operations.""" \
&#x20;\
from .chunk_manifest import ( \
&#x20;   ChunkManifestValidationError, \
&#x20;   chunk_manifest_hash, \
&#x20;   serialize_chunk_manifest_records, \
&#x20;   validate_chunk_manifest, \
&#x20;   validate_chunk_manifest_lineage, \
) \
&#x20;\
from .manifest import ( \
&#x20;   MANIFEST_FAMILIES, \
&#x20;   ManifestValidationError, \
&#x20;   manifest_hash, \
&#x20;   serialize_manifest_records, \
&#x20;   validate_manifest, \
) \
&#x20;\
\_\_all\_\_ = [ \
&#x20;   "MANIFEST_FAMILIES", \
&#x20;   "ChunkManifestValidationError", \
&#x20;   "chunk_manifest_hash", \
&#x20;   "serialize_chunk_manifest_records", \
&#x20;   "validate_chunk_manifest", \
&#x20;   "validate_chunk_manifest_lineage", \
&#x20;   "ManifestValidationError", \
&#x20;   "manifest_hash", \
&#x20;   "serialize_manifest_records", \
&#x20;   "validate_manifest", \
&#x20;   "CorpusValidationError", \
&#x20;   "validate_corpus", \
] \
&#x20;\
from .validation import CorpusValidationError, validate_corpus \
&#x20;\
\===== CONFIG TEST FIXTURES ===== \
from pathlib import Path \
&#x20;\
import pytest \
&#x20;\
from cics.config import ConfigError, load_config \
from cics.provenance.hashing import hash_canonical_json \
&#x20;\
&#x20;\
VALID_CONFIG = """ \
[paths] \
data_root = "data" \
runtime_root = "runtime" \
&#x20;\
[artifacts] \
staging_root = "runtime/artifacts/staging" \
committed_root = "runtime/artifacts/committed" \
&#x20;\
[corpus] \
manifests_root = "runtime/manifests" \
&#x20;\
[chunking] \
chunker_id = "cics.chat_chunker" \
chunker_version = "1" \
max_chunk_codepoints = 4000 \
max_overlap_codepoints = 400 \
&#x20;\
[embeddings] \
model_id = "nomic-ai/nomic-embed-text-v1.5" \
vector_dimension = 768 \
vector_dtype = "float32" \
device = "cpu" \
normalize = false \
&#x20;\
[vector_store] \
provider = "qdrant" \
host = "127.0.0.1" \
port = 6333 \
collection_logical_name = "chat_rag" \
distance_metric = "cosine" \
&#x20;\
[registry] \
policy_path = "config/registry_policy.json" \
&#x20;\
[runtime] \
checkpoint_root = "runtime/checkpoints" \
log_root = "runtime/logs" \
""" \
&#x20;\
&#x20;\
def test_relative_paths_resolve_against_config_file(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;\
&#x20;   config = load_config(config_path) \
&#x20;\
&#x20;   assert config.paths.data_root == (tmp_path / "data").resolve() \
&#x20;   assert config.runtime.log_root == (tmp_path / "runtime/logs").resolve() \
&#x20;\
&#x20;\
def test_unknown_keys_fail_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG + "\n[paths.extra]\nfoo = 'bar'\n", encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(config_path) \
&#x20;\
&#x20;\
def test_no_hidden_default_configuration(monkeypatch: pytest.MonkeyPatch) -> None: \
&#x20;   monkeypatch.delenv("CICS_CONFIG", raising=False) \
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(None) \
&#x20;\
&#x20;\
&#x20;\
def test_missing_required_section_fails_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_without_runtime = VALID_CONFIG.replace( \
&#x20;       '[runtime]\ncheckpoint_root = "runtime/checkpoints"\nlog_root = "runtime/logs"\n', \
&#x20;       "", \
&#x20;   ) \
&#x20;   assert config_without_runtime != VALID_CONFIG \
&#x20;   config_path.write_text(config_without_runtime, encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError, match="Missing required configuration sections"): \
&#x20;       load_config(config_path) \
&#x20;\
def test_missing_required_key_fails_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text( \
&#x20;       VALID_CONFIG.replace('chunker_version = "1"', ""), \
&#x20;       encoding="utf-8", \
&#x20;   ) \
&#x20;\
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(config_path) \
&#x20;\
def test_invalid_toml_fails_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text("[paths\\\ndata_root = ", encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError, match="Invalid TOML"): \
&#x20;       load_config(config_path) \
&#x20;\
&#x20;\
def test_missing_configuration_file_fails_closed(tmp_path: Path) -> None: \
&#x20;   with pytest.raises(ConfigError, match="Configuration file not found"): \
&#x20;       load_config(tmp_path / "missing.toml") \
&#x20;\
&#x20;\
@pytest.mark.parametrize( \
&#x20;   ("old", "new"), \
&#x20;   [ \
&#x20;       ("vector_dimension = 768", "vector_dimension = true"), \
&#x20;       ("vector_dimension = 768", "vector_dimension = 0"), \
&#x20;       ("port = 6333", "port = false"),\
&#x20;\
&#x20;

## Assistant

The configuration confirms the established limits: 4,000 code points per chunk and 400 code points maximum overlap. The graph validator also confirms that ChatGPT exports are validated as strict trees, so the chunker can rely on a single parent chain for the active branch.

I’m starting with a small, independently testable layer. It will:
- Walk backward from `current_node_id` through `parent_node_id`.
- Detect missing nodes, duplicate identifiers, and ancestry cycles.
- Reverse the ancestry into conversation order.
- Skip structural nodes and non-user/assistant messages.
- Return no messages when there is no active branch.

Run this command to add the implementation and focused tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && cat > src/cics/corpus/chunking.py <<'PY'
"""Deterministic chunking primitives for conversational corpora."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


class ChunkingError(ValueError):
    """Raised when chunking inputs cannot be represented safely."""


def active_branch_messages(
    *,
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> tuple[Mapping[str, Any], ...]:
    """Return user and assistant messages on the active root-to-current path.

    Structural graph nodes are traversed but do not emit messages. The graph's
    parent chain determines branch membership and message order.
    """

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is None:
        return ()

    document_id = graph_record.get("document_id")
    node_by_id: dict[str, Mapping[str, Any]] = {}
    for node in node_records:
        node_id = node.get("node_id")
        if not isinstance(node_id, str) or not node_id:
            raise ChunkingError("Graph node has an invalid node_id")
        if node_id in node_by_id:
            raise ChunkingError(f"Duplicate graph node_id: {node_id!r}")
        if node.get("document_id") != document_id:
            raise ChunkingError(
                f"Graph node {node_id!r} belongs to another document"
            )
        node_by_id[node_id] = node

    message_by_id: dict[str, Mapping[str, Any]] = {}
    for message in message_records:
        message_id = message.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ChunkingError("Message has an invalid message_id")
        if message_id in message_by_id:
            raise ChunkingError(f"Duplicate message_id: {message_id!r}")
        if message.get("document_id") != document_id:
            raise ChunkingError(
                f"Message {message_id!r} belongs to another document"
            )
        message_by_id[message_id] = message

    if current_node_id not in node_by_id:
        raise ChunkingError(
            f"Active current_node_id {current_node_id!r} is missing"
        )

    reverse_path: list[Mapping[str, Any]] = []
    visited: set[str] = set()
    node_id: str | None = current_node_id

    while node_id is not None:
        if node_id in visited:
            raise ChunkingError(
                f"Cycle detected in active ancestry at node {node_id!r}"
            )
        visited.add(node_id)

        node = node_by_id.get(node_id)
        if node is None:
            raise ChunkingError(
                f"Active ancestry references missing node {node_id!r}"
            )

        reverse_path.append(node)
        parent_id = node.get("parent_node_id")
        if parent_id is not None and not isinstance(parent_id, str):
            raise ChunkingError(
                f"Node {node_id!r} has an invalid parent_node_id"
            )
        node_id = parent_id

    active_messages: list[Mapping[str, Any]] = []
    for node in reversed(reverse_path):
        message_id = node.get("message_id")
        if message_id is None:
            continue

        message = message_by_id.get(message_id)
        if message is None:
            raise ChunkingError(
                f"Active graph node references missing message {message_id!r}"
            )

        if message.get("role") in {"user", "assistant"}:
            active_messages.append(message)

    return tuple(active_messages)
PY

mkdir -p tests/unit && cat > tests/unit/test_chunking.py <<'PY'
import pytest

from cics.corpus.chunking import ChunkingError, active_branch_messages


DOCUMENT_ID = "doc_" + "a" * 64


def node(node_id, parent_id, message_id=None):
    return {
        "node_id": node_id,
        "document_id": DOCUMENT_ID,
        "parent_node_id": parent_id,
        "message_id": message_id,
    }


def message(message_id, role, source_order):
    return {
        "message_id": message_id,
        "document_id": DOCUMENT_ID,
        "role": role,
        "source_order": source_order,
    }


def graph(current_node_id):
    return {
        "document_id": DOCUMENT_ID,
        "current_node_id": current_node_id,
    }


def test_active_branch_returns_root_to_current_message_order():
    nodes = [
        node("root", None),
        node("user-node", "root", "user-1"),
        node("structural-node", "user-node"),
        node("assistant-node", "structural-node", "assistant-1"),
        node("alternate-node", "root", "alternate-1"),
    ]
    messages = [
        message("assistant-1", "assistant", 1),
        message("alternate-1", "user", 2),
        message("user-1", "user", 0),
    ]

    result = active_branch_messages(
        graph_record=graph("assistant-node"),
        node_records=nodes,
        message_records=messages,
    )

    assert [item["message_id"] for item in result] == [
        "user-1",
        "assistant-1",
    ]


def test_active_branch_excludes_non_user_assistant_roles():
    nodes = [
        node("root", None),
        node("tool-node", "root", "tool-1"),
        node("assistant-node", "tool-node", "assistant-1"),
    ]
    messages = [
        message("tool-1", "tool", 0),
        message("assistant-1", "assistant", 1),
    ]

    result = active_branch_messages(
        graph_record=graph("assistant-node"),
        node_records=nodes,
        message_records=messages,
    )

    assert [item["message_id"] for item in result] == ["assistant-1"]


def test_null_current_node_returns_no_messages():
    result = active_branch_messages(
        graph_record=graph(None),
        node_records=[node("root", None)],
        message_records=[],
    )

    assert result == ()


def test_missing_current_node_fails_closed():
    with pytest.raises(ChunkingError, match="current_node_id"):
        active_branch_messages(
            graph_record=graph("missing"),
            node_records=[node("root", None)],
            message_records=[],
        )


def test_active_ancestry_cycle_fails_closed():
    nodes = [
        node("first", "second"),
        node("second", "first"),
    ]

    with pytest.raises(ChunkingError, match="Cycle detected"):
        active_branch_messages(
            graph_record=graph("first"),
            node_records=nodes,
            message_records=[],
        )


def test_missing_parent_fails_closed():
    with pytest.raises(ChunkingError, match="missing node"):
        active_branch_messages(
            graph_record=graph("child"),
            node_records=[node("child", "missing-parent")],
            message_records=[],
        )


def test_missing_message_reference_fails_closed():
    with pytest.raises(ChunkingError, match="missing message"):
        active_branch_messages(
            graph_record=graph("message-node"),
            node_records=[node("message-node", None, "missing-message")],
            message_records=[],
        )


def test_duplicate_node_identifiers_fail_closed():
    with pytest.raises(ChunkingError, match="Duplicate graph node_id"):
        active_branch_messages(
            graph_record=graph("root"),
            node_records=[node("root", None), node("root", None)],
            message_records=[],
        )


def test_duplicate_message_identifiers_fail_closed():
    with pytest.raises(ChunkingError, match="Duplicate message_id"):
        active_branch_messages(
            graph_record=graph("root"),
            node_records=[node("root", None)],
            message_records=[
                message("same", "user", 0),
                message("same", "assistant", 1),
            ],
        )
PY

.venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

Paste the test output. The next layer will implement conversational turn grouping without changing the active-branch logic.

## User

.........                                                                                                                                            [100%] \
**9 passed** in 0.10s\
&#x20;\
&#x20;

## Assistant

Active-branch extraction passes all 9 focused tests. The implementation is isolated in `src/cics/corpus/chunking.py`; ingestion remains unchanged.

Next is turn grouping. Before implementing it, we need to establish one precise behavior: when an assistant message has `end_turn: false`, the next user message remains part of the same turn under the current policy. When `end_turn` is missing or non-boolean, the next user message starts a new turn.

Run this command to add the turn-grouping implementation and its tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && cat >> src/cics/corpus/chunking.py <<'PY'


def conversational_turns(
    messages: Iterable[Mapping[str, Any]],
) -> tuple[tuple[Mapping[str, Any], ...], ...]:
    """Group active-branch messages into deterministic conversational turns.

    An assistant end_turn=True closes the current turn. Explicit False keeps
    the turn open. Missing or non-boolean end_turn uses the next user message
    as the fallback boundary.
    """

    turns: list[tuple[Mapping[str, Any], ...]] = []
    current: list[Mapping[str, Any]] = []
    fallback_boundary = False

    for message in messages:
        role = message.get("role")
        if role not in {"user", "assistant"}:
            continue

        if role == "user" and current and fallback_boundary:
            turns.append(tuple(current))
            current = []
            fallback_boundary = False

        current.append(message)

        if role == "assistant":
            end_turn = message.get("metadata", {}).get("end_turn")
            if isinstance(end_turn, bool):
                if end_turn:
                    turns.append(tuple(current))
                    current = []
                fallback_boundary = False
            else:
                fallback_boundary = True

    if current:
        turns.append(tuple(current))

    return tuple(turns)
PY

cat >> tests/unit/test_chunking.py <<'PY'


def turn_message(message_id, role, end_turn_marker=...):
    record = message(message_id, role, 0)
    metadata = {}
    if end_turn_marker is not ...:
        metadata["end_turn"] = end_turn_marker
    record["metadata"] = metadata
    return record


def test_assistant_end_turn_true_closes_turn():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", True),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]


def test_assistant_end_turn_false_keeps_next_user_in_same_turn():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", False),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1", "u2", "a2"]]


@pytest.mark.parametrize("marker", [None, "true", 1, ...])
def test_missing_or_non_boolean_end_turn_uses_next_user_boundary(marker):
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", marker),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]


def test_multiple_assistant_continuations_preserve_turn_until_fallback_user():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", False),
        turn_message("a2", "assistant"),
        turn_message("u2", "user"),
        turn_message("a3", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1", "a2"], ["u2", "a3"]]


def test_non_conversational_roles_do_not_interrupt_turns():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("tool", "tool"),
        turn_message("a1", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"]]


def test_empty_message_sequence_has_no_turns():
    from cics.corpus.chunking import conversational_turns

    assert conversational_turns([]) == ()
PY

.venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

This makes the turn-boundary rules executable and testable before we combine turns into size-limited chunks.

## User

..................                                                                                                                                   [100%] \
**18 passed** in 0.12s\
&#x20;\
&#x20;

## Assistant

Turn grouping now passes all 18 tests. The boundary behavior is explicit and covered, including assistant continuations, missing metadata, and intervening tool messages.

The next layer is chunk construction. It must preserve the original message offsets while assembling content, so each chunk can be independently checked against its source messages. It also needs to reuse the existing deterministic `chunk_id` function rather than introduce a second identity scheme.

First, run this focused inspection:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '125,175p' src/cics/provenance/identity.py && sed -n '35,125p' src/cics/corpus/chunk_manifest.py && sed -n '1,100p' schemas/chunk_record_v1.json && sed -n '1,130p' src/cics/corpus/chunking.py
```

This is to pin down the exact record identity and validation requirements before generating chunk records.

## User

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
    chunk_manifest_hash: str,
    model_id: str,
    model_revision: str | None,
    vector_dimension: int,
    vector_dtype: str,
    embedding_policy_hash: str,
    implementation_id: str,
    implementation_version: str,
) -> str:
    if (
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
"""Deterministic chunking primitives for conversational corpora."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


class ChunkingError(ValueError):
    """Raised when chunking inputs cannot be represented safely."""


def active_branch_messages(
    *,
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> tuple[Mapping[str, Any], ...]:
    """Return user and assistant messages on the active root-to-current path.

    Structural graph nodes are traversed but do not emit messages. The graph's
    parent chain determines branch membership and message order.
    """

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is None:
        return ()

    document_id = graph_record.get("document_id")
    node_by_id: dict[str, Mapping[str, Any]] = {}
    for node in node_records:
        node_id = node.get("node_id")
        if not isinstance(node_id, str) or not node_id:
            raise ChunkingError("Graph node has an invalid node_id")
        if node_id in node_by_id:
            raise ChunkingError(f"Duplicate graph node_id: {node_id!r}")
        if node.get("document_id") != document_id:
            raise ChunkingError(
                f"Graph node {node_id!r} belongs to another document"
            )
        node_by_id[node_id] = node

    message_by_id: dict[str, Mapping[str, Any]] = {}
    for message in message_records:
        message_id = message.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ChunkingError("Message has an invalid message_id")
        if message_id in message_by_id:
            raise ChunkingError(f"Duplicate message_id: {message_id!r}")
        if message.get("document_id") != document_id:
            raise ChunkingError(
                f"Message {message_id!r} belongs to another document"
            )
        message_by_id[message_id] = message

    if current_node_id not in node_by_id:
        raise ChunkingError(
            f"Active current_node_id {current_node_id!r} is missing"
        )

    reverse_path: list[Mapping[str, Any]] = []
    visited: set[str] = set()
    node_id: str | None = current_node_id

    while node_id is not None:
        if node_id in visited:
            raise ChunkingError(
                f"Cycle detected in active ancestry at node {node_id!r}"
            )
        visited.add(node_id)

        node = node_by_id.get(node_id)
        if node is None:
            raise ChunkingError(
                f"Active ancestry references missing node {node_id!r}"
            )

        reverse_path.append(node)
        parent_id = node.get("parent_node_id")
        if parent_id is not None and not isinstance(parent_id, str):
            raise ChunkingError(
                f"Node {node_id!r} has an invalid parent_node_id"
            )
        node_id = parent_id

    active_messages: list[Mapping[str, Any]] = []
    for node in reversed(reverse_path):
        message_id = node.get("message_id")
        if message_id is None:
            continue

        message = message_by_id.get(message_id)
        if message is None:
            raise ChunkingError(
                f"Active graph node references missing message {message_id!r}"
            )

        if message.get("role") in {"user", "assistant"}:
            active_messages.append(message)

    return tuple(active_messages)


def conversational_turns(
    messages: Iterable[Mapping[str, Any]],
) -> tuple[tuple[Mapping[str, Any], ...], ...]:
    """Group active-branch messages into deterministic conversational turns.

    An assistant end_turn=True closes the current turn. Explicit False keeps
    the turn open. Missing or non-boolean end_turn uses the next user message
    as the fallback boundary.
    """

    turns: list[tuple[Mapping[str, Any], ...]] = []
    current: list[Mapping[str, Any]] = []
    fallback_boundary = False

    for message in messages:
        role = message.get("role")
        if role not in {"user", "assistant"}:
            continue

        if role == "user" and current and fallback_boundary:
            turns.append(tuple(current))
            current = []
            fallback_boundary = False

        current.append(message)

        if role == "assistant":

## Assistant

The identity contract is clear: each chunk ID must be derived from the document ID, ordered source spans, exact content hash, chunker ID/version, and policy hash. The lineage validator reconstructs content by joining source slices with one newline, so the chunker must use that exact convention.

I’m keeping overlap at zero initially. The policy defines 400 code points as a maximum, not a required minimum; zero overlap avoids duplicating source ranges while we establish and test the core chunk boundaries. Message and sentence boundary preferences remain available for a later overlap implementation.

Run this command to add chunk-record construction and tests for size limits, turn preservation, oversized messages, Unicode offsets, deterministic IDs, and manifest lineage.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && cat >> src/cics/corpus/chunking.py <<'PY'


def _render_segments(
    segments: list[tuple[Mapping[str, Any], int, int]],
) -> str:
    return "\n".join(
        message["content"][start:end]
        for message, start, end in segments
    )


def _split_oversized_message(
    message: Mapping[str, Any],
    max_codepoints: int,
) -> list[tuple[Mapping[str, Any], int, int]]:
    content = message.get("content")
    if not isinstance(content, str):
        raise ChunkingError("Message content must be a string")
    return [
        (message, start, min(start + max_codepoints, len(content)))
        for start in range(0, len(content), max_codepoints)
    ]


def build_chunk_records(
    *,
    document_record: Mapping[str, Any],
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
    chunker_id: str,
    chunker_version: str,
    max_chunk_codepoints: int,
    max_overlap_codepoints: int,
    chunk_policy_hash: str,
) -> tuple[dict[str, Any], ...]:
    """Build deterministic chunk records from one parsed conversation.

    Complete turns are kept together when they fit. Oversized turns are split
    at message boundaries, then at content boundaries. This initial version
    uses no overlap; the configured overlap is treated as a maximum.
    """

    from cics.provenance.hashing import blake3_hex
    from cics.provenance.identity import chunk_id

    if max_chunk_codepoints < 1:
        raise ChunkingError("max_chunk_codepoints must be positive")
    if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints:
        raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints")
    if not chunker_id or not chunker_version or not chunk_policy_hash:
        raise ChunkingError("Chunker identity and policy hash must be non-empty")

    document_id = document_record.get("document_id")
    if graph_record.get("document_id") != document_id:
        raise ChunkingError("Graph and document IDs do not match")

    active_messages = active_branch_messages(
        graph_record=graph_record,
        node_records=node_records,
        message_records=message_records,
    )
    turns = conversational_turns(active_messages)

    completed: list[list[tuple[Mapping[str, Any], int, int]]] = []
    current: list[tuple[Mapping[str, Any], int, int]] = []

    def flush() -> None:
        nonlocal current
        if current:
            completed.append(current)
            current = []

    for turn in turns:
        turn_segments: list[tuple[Mapping[str, Any], int, int]] = []
        for message in turn:
            content = message.get("content")
            if not isinstance(content, str):
                raise ChunkingError("Message content must be a string")
            if content:
                turn_segments.append((message, 0, len(content)))

        if not turn_segments:
            continue

        turn_size = len(_render_segments(turn_segments))
        if turn_size <= max_chunk_codepoints:
            if current and len(_render_segments(current + turn_segments)) > max_chunk_codepoints:
                flush()
            current.extend(turn_segments)
            continue

        # An oversized turn starts a new chunk sequence. Keep each complete
        # message intact where possible; split only messages that exceed the
        # configured content limit.
        flush()
        for message, start, end in turn_segments:
            message_size = end - start
            if message_size > max_chunk_codepoints:
                flush()
                for piece_start in range(start, end, max_chunk_codepoints):
                    completed.append([(
                        message,
                        piece_start,
                        min(piece_start + max_chunk_codepoints, end),
                    )])
                continue

            candidate = current + [(message, start, end)]
            if current and len(_render_segments(candidate)) > max_chunk_codepoints:
                flush()
            current.append((message, start, end))

    flush()

    records: list[dict[str, Any]] = []
    for ordinal, segments in enumerate(completed):
        content = _render_segments(segments)
        if not content:
            continue

        source_spans = [
            {
                "message_id": message["message_id"],
                "start_offset": start,
                "end_offset": end,
            }
            for message, start, end in segments
        ]
        content_hash = blake3_hex(content.encode("utf-8"))
        identifier = chunk_id(
            document_id=document_id,
            source_spans=source_spans,
            content_hash=content_hash,
            chunker_id=chunker_id,
            chunker_version=chunker_version,
            chunk_policy_hash=chunk_policy_hash,
        )

        record: dict[str, Any] = {
            "schema_id": "cics.chunk_record.v1",
            "schema_version": 1,
            "chunk_id": identifier,
            "document_id": document_id,
            "chunk_ordinal": len(records),
            "source_spans": source_spans,
            "content": content,
            "content_hash": content_hash,
            "chunker_id": chunker_id,
            "chunker_version": chunker_version,
            "chunk_policy_hash": chunk_policy_hash,
            "character_count": len(content),
        }
        source_id = document_record.get("source_id")
        if source_id is not None:
            record["source_id"] = source_id
        records.append(record)

    return tuple(records)
PY

cat >> tests/unit/test_chunking.py <<'PY'


def chunk_fixture(messages, *, current="n-last"):
    from cics.provenance.identity import node_id

    nodes = []
    records = []
    parent = None
    for index, item in enumerate(messages):
        node_identifier = f"n-{index}"
        message_identifier = f"m-{index}"
        nodes.append(node(node_identifier, parent, message_identifier))
        record = {
            "message_id": message_identifier,
            "document_id": DOCUMENT_ID,
            "role": item["role"],
            "content": item["content"],
            "metadata": item.get("metadata", {}),
            "source_order": index,
        }
        records.append(record)
        parent = node_identifier

    return (
        {
            "document_id": DOCUMENT_ID,
            "source_id": "src_" + "b" * 64,
        },
        graph(current),
        nodes,
        records,
    )


def make_chunks(messages, *, maximum=4000, overlap=400):
    from cics.corpus.chunking import build_chunk_records

    document, graph_record, nodes, records = chunk_fixture(messages)
    return build_chunk_records(
        document_record=document,
        graph_record=graph_record,
        node_records=nodes,
        message_records=records,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        max_chunk_codepoints=maximum,
        max_overlap_codepoints=overlap,
        chunk_policy_hash="c" * 64,
    )


def test_build_chunk_records_preserves_complete_turns():
    chunks = make_chunks([
        {"role": "user", "content": "Question", "metadata": {}},
        {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}},
        {"role": "user", "content": "Next question", "metadata": {}},
        {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}},
    ], maximum=40)

    assert len(chunks) == 1
    assert chunks[0]["content"] == (
        "Question\nAnswer\nNext question\nNext answer"
    )
    assert chunks[0]["chunk_ordinal"] == 0


def test_build_chunk_records_starts_new_chunk_between_complete_turns():
    chunks = make_chunks([
        {"role": "user", "content": "Question one", "metadata": {}},
        {"role": "assistant", "content": "Answer one", "metadata": {"end_turn": True}},
        {"role": "user", "content": "Question two", "metadata": {}},
        {"role": "assistant", "content": "Answer two", "metadata": {"end_turn": True}},
    ], maximum=25)

    assert [item["content"] for item in chunks] == [
        "Question one\nAnswer one",
        "Question two\nAnswer two",
    ]


def test_build_chunk_records_splits_oversized_message_at_codepoint_offsets():
    chunks = make_chunks([
        {"role": "user", "content": "abcdefghij", "metadata": {}},
    ], maximum=4)

    assert [item["content"] for item in chunks] == ["abcd", "efgh", "ij"]
    assert [
        (
            item["source_spans"][0]["start_offset"],
            item["source_spans"][0]["end_offset"],
        )
        for item in chunks
    ] == [(0, 4), (4, 8), (8, 10)]


def test_build_chunk_records_uses_unicode_codepoint_offsets():
    chunks = make_chunks([
        {"role": "user", "content": "A🙂BC", "metadata": {}},
    ], maximum=2)

    assert [item["content"] for item in chunks] == ["A🙂", "BC"]
    assert chunks[0]["source_spans"] == [{
        "message_id": "m-0",
        "start_offset": 0,
        "end_offset": 2,
    }]


def test_build_chunk_records_has_deterministic_identity():
    messages = [
        {"role": "user", "content": "Question", "metadata": {}},
        {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}},
    ]

    assert make_chunks(messages) == make_chunks(messages)


def test_build_chunk_records_empty_active_branch_returns_no_chunks():
    from cics.corpus.chunking import build_chunk_records

    document, graph_record, nodes, records = chunk_fixture([
        {"role": "user", "content": "Not active", "metadata": {}},
    ])
    graph_record["current_node_id"] = None

    assert build_chunk_records(
        document_record=document,
        graph_record=graph_record,
        node_records=nodes,
        message_records=records,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        max_chunk_codepoints=100,
        max_overlap_codepoints=10,
        chunk_policy_hash="c" * 64,
    ) == ()


def test_build_chunk_records_rejects_invalid_limits():
    with pytest.raises(Exception, match="max_chunk_codepoints"):
        make_chunks(
            [{"role": "user", "content": "text", "metadata": {}}],
            maximum=0,
        )
PY

.venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

If these pass, the next step is validating generated records against the existing chunk schema and lineage validator, then running the full suite.
