# Explain Data Export (93)

- Conversation ID: `6b0cbc1f-bfbc-83e8-ad5d-c9e48db823a8`
- Exported: 2026-12-08T22:12:08.383Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The serialization layer already enforces canonical JSONL, record ordering, contiguous per-document ordinals, consistent chunker/policy identity, content hashes, and deterministic chunk IDs.

The remaining question is whether the module constructs and validates manifest metadata, or whether that workflow is still missing. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '175,420p' src/cics/corpus/chunk_manifest.py
```

## User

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

## Assistant

The module provides validation but no manifest-construction function. The workflow currently stops after producing canonical JSONL: callers must independently assemble the metadata sidecar.

A metadata builder is the logical next addition. It should:

- Accept the upstream manifest IDs and hashes, chunker identity, policy hash, and an explicit `created_at_utc`.
- Derive `manifest_hash` from the exact serialized JSONL bytes.
- Derive `record_count` from the records.
- Derive `manifest_id` using the existing `chunk_manifest_id()` identity projection.
- Validate the completed metadata before returning it.

First, inspect the existing identity function and metadata-related tests so the builder follows established conventions. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -R -n -E 'chunk_manifest_id|chunk_manifest_metadata|validate_chunk_manifest' src tests
```

## User

grep: src/cics/provenance/\_\_pycache\_\_/identity.cpython-314.pyc: binary file matches \
grep: src/cics/provenance/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc: binary file matches \
src/cics/provenance/\_\_init\_\_.py:4:    **chunk_manifest_id**, \
src/cics/provenance/\_\_init\_\_.py:23:    "**chunk_manifest_id**", \
src/cics/provenance/identity.py:291:def **chunk_manifest_id**( \
grep: src/cics/corpus/\_\_pycache\_\_/chunk_manifest.cpython-314.pyc: binary file matches \
grep: src/cics/corpus/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc: binary file matches \
src/cics/corpus/chunk_manifest.py:11:from cics.provenance.identity import chunk_id, **chunk_manifest_id** \
src/cics/corpus/chunk_manifest.py:185:def **validate_chunk_manifest**( \
src/cics/corpus/chunk_manifest.py:196:            names=("chunk", "**chunk_manifest_metadata**"), \
src/cics/corpus/chunk_manifest.py:202:            validators["**chunk_manifest_metadata**"], \
src/cics/corpus/chunk_manifest.py:219:        expected_id = **chunk_manifest_id**( \
src/cics/corpus/chunk_manifest.py:253:def **validate_chunk_manifest**\_lineage( \
src/cics/corpus/chunk_manifest.py:266:    **validate_chunk_manifest**(metadata, manifest_bytes, schema_root=schema_root) \
src/cics/corpus/\_\_init\_\_.py:10:    **validate_chunk_manifest**, \
src/cics/corpus/\_\_init\_\_.py:11:    **validate_chunk_manifest**\_lineage, \
src/cics/corpus/\_\_init\_\_.py:33:    "**validate_chunk_manifest**", \
src/cics/corpus/\_\_init\_\_.py:34:    "**validate_chunk_manifest**\_lineage", \
grep: src/cics/\_\_pycache\_\_/schemas.cpython-314.pyc: binary file matches \
src/cics/schemas.py:26:    "**chunk_manifest_metadata**": "**chunk_manifest_metadata**\_v1.json", \
tests/unit/test_identity.py:7:    **chunk_manifest_id**, \
tests/unit/test_identity.py:242:def \_**chunk_manifest_id**entity_arguments() -> dict[str, str]\: \
tests/unit/test_identity.py:257:def test\_**chunk_manifest_id**entity_is_deterministic_and_namespaced() -> None: \
tests/unit/test_identity.py:258:    arguments = \_**chunk_manifest_id**entity_arguments() \
tests/unit/test_identity.py:259:    first = **chunk_manifest_id**(\*\*arguments) \
tests/unit/test_identity.py:261:    assert first == **chunk_manifest_id**(\*\*arguments) \
tests/unit/test_identity.py:280:def test\_**chunk_manifest_id**entity_changes_with_each_contract_input( \
tests/unit/test_identity.py:283:    arguments = \_**chunk_manifest_id**entity_arguments() \
tests/unit/test_identity.py:284:    assert **chunk_manifest_id**(\*\*{\*\*arguments, field: replacement}) != **chunk_manifest_id**(\*\*arguments) \
tests/unit/test_identity.py:296:def test\_**chunk_manifest_id**entity_rejects_malformed_ids_and_hashes( \
tests/unit/test_identity.py:300:        **chunk_manifest_id**(\*\*{\*\*\_**chunk_manifest_id**entity_arguments(), field: replacement}) \
tests/unit/test_identity.py:307:def test\_**chunk_manifest_id**entity_rejects_empty_contract_fields(field: str) -> None: \
tests/unit/test_identity.py:309:        **chunk_manifest_id**(\*\*{\*\*\_**chunk_manifest_id**entity_arguments(), field: " "}) \
grep: tests/unit/\_\_pycache\_\_/test_schemas.cpython-314-pytest-9.2.0.pyc: binary file matches \
grep: tests/unit/\_\_pycache\_\_/test_chunk_manifest.cpython-314-pytest-9.2.0.pyc: binary file matches \
grep: tests/unit/\_\_pycache\_\_/test_identity.cpython-314-pytest-9.2.0.pyc: binary file matches \
tests/unit/test_chunk_manifest.py:12:    **validate_chunk_manifest**, \
tests/unit/test_chunk_manifest.py:13:    **validate_chunk_manifest**\_lineage, \
tests/unit/test_chunk_manifest.py:15:from cics.provenance import blake3_hex, chunk_id, **chunk_manifest_id** \
tests/unit/test_chunk_manifest.py:86:        "manifest_id": **chunk_manifest_id**(\*\*fields), \
tests/unit/test_chunk_manifest.py:121:    **validate_chunk_manifest**(metadata_for(data), data) \
tests/unit/test_chunk_manifest.py:145:        **validate_chunk_manifest**(metadata, data) \
tests/unit/test_chunk_manifest.py:154:        **validate_chunk_manifest**(metadata, malformed) \
tests/unit/test_chunk_manifest.py:159:    **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:170:        **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:181:        **validate_chunk_manifest**\_lineage(metadata_for(data), data, []) \
tests/unit/test_chunk_manifest.py:228:    **validate_chunk_manifest**\_lineage(metadata_for(data), data, messages) \
tests/unit/test_chunk_manifest.py:249:        **validate_chunk_manifest**\_lineage(metadata_for(data), data, messages) \
tests/unit/test_chunk_manifest.py:270:        **validate_chunk_manifest**\_lineage(metadata_for(data), data, messages) \
tests/unit/test_chunk_manifest.py:282:        **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:291:    **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:301:        **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:310:        **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:326:        **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:340:        **validate_chunk_manifest**\_lineage( \
tests/unit/test_chunk_manifest.py:399:    **validate_chunk_manifest**\_lineage(metadata_for(data), data, messages) \
tests/unit/test_schemas.py:32:    "**chunk_manifest_metadata**\_v1.json", \
tests/unit/test_schemas.py:298:def **chunk_manifest_metadata**\_record() -> dict: \
tests/unit/test_schemas.py:319:def test\_**chunk_manifest_metadata**\_schema_accepts_valid_sidecar() -> None: \
tests/unit/test_schemas.py:321:        names=("**chunk_manifest_metadata**",) \
tests/unit/test_schemas.py:322:    )["**chunk_manifest_metadata**"] \
tests/unit/test_schemas.py:324:        validator, **chunk_manifest_metadata**\_record(), "**chunk_manifest_metadata**" \
tests/unit/test_schemas.py:328:def test\_**chunk_manifest_metadata**\_schema_rejects_unknown_fields() -> None: \
tests/unit/test_schemas.py:330:        names=("**chunk_manifest_metadata**",) \
tests/unit/test_schemas.py:331:    )["**chunk_manifest_metadata**"] \
tests/unit/test_schemas.py:332:    record = **chunk_manifest_metadata**\_record() \
tests/unit/test_schemas.py:336:        validate_record(validator, record, "**chunk_manifest_metadata**") \
tests/unit/test_schemas.py:339:def test\_**chunk_manifest_metadata**\_schema_rejects_missing_required_fields() -> None: \
tests/unit/test_schemas.py:341:        names=("**chunk_manifest_metadata**",) \
tests/unit/test_schemas.py:342:    )["**chunk_manifest_metadata**"] \
tests/unit/test_schemas.py:343:    record = **chunk_manifest_metadata**\_record() \
tests/unit/test_schemas.py:347:        validate_record(validator, record, "**chunk_manifest_metadata**")\
&#x20;\
&#x20;

## Assistant

The existing tests already centralize metadata construction in `metadata_for(data)`. We should inspect that helper and the identity function before introducing a public builder, so we reuse the current contract rather than duplicate it.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '65,115p' tests/unit/test_chunk_manifest.py && sed -n '285,355p' src/cics/provenance/identity.py
```

## User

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
        "policy_hash": policy_hash,
    }

    return _hash_id("mft", canonical_json_bytes(projection))


def chunk_manifest_id(
    *,
    source_manifest_id: str,
    source_manifest_hash: str,
    document_manifest_id: str,
    document_manifest_hash: str,
    message_manifest_id: str,
    message_manifest_hash: str,
    chunker_id: str,
    chunker_version: str,
    chunk_policy_hash: str,
    record_schema_id: str,
    manifest_schema_id: str = "cics.chunks_manifest.v1",
    manifest_version: str = "1",
) -> str:
    """Return a deterministic identity for a chunk manifest build.

    Output manifest bytes/count and creation time are intentionally excluded
    so the identity represents its upstream inputs and processing contract.
    """
    for name, value in (
        ("source_manifest_id", source_manifest_id),
        ("document_manifest_id", document_manifest_id),
        ("message_manifest_id", message_manifest_id),
    ):
        validate_hash_id(value, expected_prefix="mft")

    for name, value in (
        ("source_manifest_hash", source_manifest_hash),
        ("document_manifest_hash", document_manifest_hash),
        ("message_manifest_hash", message_manifest_hash),
        ("chunk_policy_hash", chunk_policy_hash),
    ):
        _validate_raw_hash(value, field=name)

    for name, value in (
        ("chunker_id", chunker_id),
        ("chunker_version", chunker_version),
        ("record_schema_id", record_schema_id),
        ("manifest_schema_id", manifest_schema_id),
        ("manifest_version", manifest_version),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")

    projection = {
        "manifest_schema_id": manifest_schema_id,
        "manifest_version": manifest_version,
        "source_manifest_id": source_manifest_id,
        "source_manifest_hash": source_manifest_hash,
        "document_manifest_id": document_manifest_id,
        "document_manifest_hash": document_manifest_hash,
        "message_manifest_id": message_manifest_id,
        "message_manifest_hash": message_manifest_hash,
        "chunker_id": chunker_id,
        "chunker_version": chunker_version,
        "chunk_policy_hash": chunk_policy_hash,
        "record_schema_id": record_schema_id,
    }
    return _hash_id("mft", canonical_json_bytes(projection))

def new_artifact_id() -> str:
    return f"art_{uuid.uuid4().hex}"

## Assistant

The identity contract is clear: `manifest_id` represents upstream inputs and processing schema, deliberately excluding output bytes, record count, and creation time. Those output properties are independently verified by `validate_chunk_manifest()`.

One issue in the existing test helper: `record_count` is hardcoded to `1 if data else 0`, which only works for its current single-record fixtures. A production builder should count parsed records, not infer count from whether bytes are present.

Before implementing, inspect the metadata schema's exact timestamp and field constraints:

```bash id="4m8q2v"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && cat schemas/chunk_manifest_metadata_v1.json
```

## User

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

## Assistant

The schema confirms a fixed v1 metadata contract, including an RFC 3339-compatible `date-time` field. The builder should require `created_at_utc` explicitly rather than generate a timestamp internally; that keeps builds reproducible and makes the caller responsible for recording when the build occurred.

I recommend adding `build_chunk_manifest_metadata()` to `chunk_manifest.py`, then exporting it from `cics.corpus`.

First, inspect the current module exports and test imports:

```bash id="2j8w4f"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && cat src/cics/corpus/__init__.py && sed -n '1,45p' tests/unit/test_chunk_manifest.py
```

## User

"""Canonical corpus and manifest operations."""

from .chunking import ChunkingError, active_branch_messages, build_chunk_records, conversational_turns
from .chunking_policy import build_chunking_policy_projection, chunking_policy_hash

from .chunk_manifest import (
    ChunkManifestValidationError,
    chunk_manifest_hash,
    serialize_chunk_manifest_records,
    validate_chunk_manifest,
    validate_chunk_manifest_lineage,
)

from .manifest import (
    MANIFEST_FAMILIES,
    ManifestValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_manifest,
)

__all__ = [
    "MANIFEST_FAMILIES",
    "ChunkingError",
    "active_branch_messages",
    "build_chunk_records",
    "conversational_turns",
    "build_chunking_policy_projection",
    "chunking_policy_hash",
    "ChunkManifestValidationError",
    "chunk_manifest_hash",
    "serialize_chunk_manifest_records",
    "validate_chunk_manifest",
    "validate_chunk_manifest_lineage",
    "ManifestValidationError",
    "manifest_hash",
    "serialize_manifest_records",
    "validate_manifest",
    "CorpusValidationError",
    "validate_corpus",
]

from .validation import CorpusValidationError, validate_corpus
"""Tests for the specialized chunk-manifest contract."""

import json

import pytest

from cics.corpus.chunking import build_chunk_records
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

## Assistant

The public API currently exports the serializer, hash function, and validators, but no metadata factory.

I’ll use this builder contract:

```python
build_chunk_manifest_metadata(
    manifest_bytes,
    *,
    source_manifest_id,
    source_manifest_hash,
    document_manifest_id,
    document_manifest_hash,
    message_manifest_id,
    message_manifest_hash,
    chunker_id,
    chunker_version,
    chunk_policy_hash,
    created_at_utc,
    schema_root=None,
)
```

It will derive the manifest ID, exact byte hash, and record count; validate the metadata and serialized records together; and return the validated metadata dictionary. The timestamp remains caller-supplied.

Before adding it, inspect the existing metadata validation tests so the new tests cover the established failure conventions:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '110,190p' tests/unit/test_chunk_manifest.py
```

## User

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

## Assistant

The existing tests establish that integrity failures raise `ChunkManifestValidationError`. The new builder should use that same exception contract and validate its own output before returning it.

One final check: inspect how the general manifest module constructs metadata, to avoid introducing a second convention for CICS manifests.

```bash id="f7k2m1"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -E 'def build|created_at_utc|manifest_id\(' src/cics/corpus/manifest.py
```

## User

244:    expected_id = **manifest_id(**\
&#x20;\
&#x20;

## Assistant

No existing metadata factory convention to reuse. Proceeding with the explicit-input builder is appropriate.

Next, inspect the top of `chunk_manifest.py` to confirm imports and insertion point:

```bash id="6v9w2c"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,35p' src/cics/corpus/chunk_manifest.py
```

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

## Assistant

The module has everything needed. The builder can be added immediately after `validate_chunk_manifest()` and before `validate_chunk_manifest_lineage()`.

Its behavior will be:

1. Parse the supplied JSONL and count records.
2. Derive the deterministic manifest ID from the upstream inputs and fixed v1 schema identifiers.
3. Hash the exact manifest bytes.
4. Validate the metadata and manifest together.
5. Return the metadata only if validation succeeds.

I'll keep the timestamp explicit and leave the existing serializer and validators unchanged.

First, add the builder to `chunk_manifest.py`. Use this function immediately before `validate_chunk_manifest_lineage()`:

```python
def build_chunk_manifest_metadata(
    manifest_bytes: bytes,
    *,
    source_manifest_id: str,
    source_manifest_hash: str,
    document_manifest_id: str,
    document_manifest_hash: str,
    message_manifest_id: str,
    message_manifest_hash: str,
    chunker_id: str,
    chunker_version: str,
    chunk_policy_hash: str,
    created_at_utc: str,
    schema_root: str | Path | None = None,
) -> dict[str, Any]:
    """Build and validate metadata for canonical chunk-manifest bytes."""
    try:
        records = _parse_jsonl(manifest_bytes)
        record_schema_id = "cics.chunk_record.v1"
        manifest_schema_id = "cics.chunks_manifest.v1"
        manifest_version = "1"

        metadata = {
            "manifest_id": chunk_manifest_id(
                source_manifest_id=source_manifest_id,
                source_manifest_hash=source_manifest_hash,
                document_manifest_id=document_manifest_id,
                document_manifest_hash=document_manifest_hash,
                message_manifest_id=message_manifest_id,
                message_manifest_hash=message_manifest_hash,
                chunker_id=chunker_id,
                chunker_version=chunker_version,
                chunk_policy_hash=chunk_policy_hash,
                record_schema_id=record_schema_id,
                manifest_schema_id=manifest_schema_id,
                manifest_version=manifest_version,
            ),
            "manifest_schema_id": manifest_schema_id,
            "manifest_version": manifest_version,
            "manifest_hash": chunk_manifest_hash(manifest_bytes),
            "record_count": len(records),
            "record_schema_id": record_schema_id,
            "source_manifest_id": source_manifest_id,
            "source_manifest_hash": source_manifest_hash,
            "document_manifest_id": document_manifest_id,
            "document_manifest_hash": document_manifest_hash,
            "message_manifest_id": message_manifest_id,
            "message_manifest_hash": message_manifest_hash,
            "chunker_id": chunker_id,
            "chunker_version": chunker_version,
            "chunk_policy_hash": chunk_policy_hash,
            "created_at_utc": created_at_utc,
        }
        validate_chunk_manifest(metadata, manifest_bytes, schema_root=schema_root)
        return metadata
    except ChunkManifestValidationError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc
```

After inserting it, run the following single command to confirm the function is in place:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n 'def build_chunk_manifest_metadata' src/cics/corpus/chunk_manifest.py
```

## User

bash: syntax error near unexpected token `('
bash: manifest_bytes:: command not found
bash: *,: command not found
bash: source_manifest_id:: command not found
bash: source_manifest_hash:: command not found
bash: document_manifest_id:: command not found
bash: document_manifest_hash:: command not found
bash: message_manifest_id:: command not found
bash: message_manifest_hash:: command not found
bash: chunker_id:: command not found
bash: chunker_version:: command not found
bash: chunk_policy_hash:: command not found
bash: created_at_utc:: command not found
bash: Path: command not found
bash: schema_root:: command not found
bash: None: command not found
bash: syntax error near unexpected token `)'
bash: Build and validate metadata for canonical chunk-manifest bytes.: command not found
bash: try:: command not found
bash: syntax error near unexpected token `('
bash: record_schema_id: command not found
bash: manifest_schema_id: command not found
bash: manifest_version: command not found
bash: metadata: command not found
bash: syntax error near unexpected token `('
bash: syntax error near unexpected token `)'
bash: manifest_schema_id:: command not found
bash: manifest_version:: command not found
bash: syntax error near unexpected token `('
bash: syntax error near unexpected token `('
bash: record_schema_id:: command not found
bash: source_manifest_id:: command not found
bash: source_manifest_hash:: command not found
bash: document_manifest_id:: command not found
bash: document_manifest_hash:: command not found
bash: message_manifest_id:: command not found
bash: message_manifest_hash:: command not found
bash: chunker_id:: command not found
bash: chunker_version:: command not found
bash: chunk_policy_hash:: command not found
bash: created_at_utc:: command not found
bash: syntax error near unexpected token `}'
bash: syntax error near unexpected token `metadata,'
bash: return: metadata: numeric argument required
bash: return: can only `return' from a function or sourced script
bash: except: command not found
bash: raise: command not found
bash: syntax error near unexpected token `KeyError,'
bash: syntax error near unexpected token `('

## Assistant

The Python function was pasted directly into Bash, so the shell tried to execute each line as a command. It has not modified the source file.

We'll avoid that. I'll give you a single copy/paste-safe command that inserts the function into the file using Python, rather than asking you to paste Python source into the shell.

First, confirm the insertion point is still unchanged:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n 'def validate_chunk_manifest_lineage' src/cics/corpus/chunk_manifest.py
```

## User

253:**def validate_chunk_manifest_lineage**(\
&#x20;\
&#x20;

## Assistant

Confirmed: the insertion point is line 253. Use this single command in Konsole. It inserts the function immediately before `validate_chunk_manifest_lineage()` and refuses to modify the file if the insertion point is not unique.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'import base64; from pathlib import Path; p=Path("src/cics/corpus/chunk_manifest.py"); s=p.read_text(); marker="def validate_chunk_manifest_lineage("; assert s.count(marker)==1, "Expected exactly one insertion point"; f=base64.b64decode("ZGVmIGJ1aWxkX2NodW5rX21hbmlmZXN0X21ldGFkYXRhKAogICAgbWFuaWZlc3RfYnl0ZXM6IGJ5dGVzLAogICAgKiwKICAgIHNvdXJjZV9tYW5pZmVzdF9pZDogc3RyLAogICAgc291cmNlX21hbmlmZXN0X2hhc2g6IHN0ciwKICAgIGRvY3VtZW50X21hbmlmZXN0X2lkOiBzdHIsCiAgICBkb2N1bWVudF9tYW5pZmVzdF9oYXNoOiBzdHIsCiAgICBtZXNzYWdlX21hbmlmZXN0X2lkOiBzdHIsCiAgICBtZXNzYWdlX21hbmlmZXN0X2hhc2g6IHN0ciwKICAgIGNodW5rZXJfaWQ6IHN0ciwKICAgIGNodW5rZXJfdmVyc2lvbjogc3RyLAogICAgY2h1bmtfcG9saWN5X2hhc2g6IHN0ciwKICAgIGNyZWF0ZWRfYXRfdXRjOiBzdHIsCiAgICBzY2hlbWFfcm9vdDogc3RyIHwgUGF0aCB8IE5vbmUgPSBOb25lLAopIC0+IGRpY3Rbc3RyLCBBbnldOgogICAgIiIiQnVpbGQgYW5kIHZhbGlkYXRlIG1ldGFkYXRhIGZvciBjYW5vbmljYWwgY2h1bmstbWFuaWZlc3QgYnl0ZXMuIiIiCiAgICB0cnk6CiAgICAgICAgcmVjb3JkcyA9IF9wYXJzZV9qc29ubChtYW5pZmVzdF9ieXRlcykKICAgICAgICByZWNvcmRfc2NoZW1hX2lkID0gImNpY3MuY2h1bmtfcmVjb3JkLnYxIgogICAgICAgIG1hbmlmZXN0X3NjaGVtYV9pZCA9ICJjaWNzLmNodW5rc19tYW5pZmVzdC52MSIKICAgICAgICBtYW5pZmVzdF92ZXJzaW9uID0gIjEiCiAgICAgICAgbWV0YWRhdGEgPSB7CiAgICAgICAgICAgICJtYW5pZmVzdF9pZCI6IGNodW5rX21hbmlmZXN0X2lkKAogICAgICAgICAgICAgICAgc291cmNlX21hbmlmZXN0X2lkPXNvdXJjZV9tYW5pZmVzdF9pZCwKICAgICAgICAgICAgICAgIHNvdXJjZV9tYW5pZmVzdF9oYXNoPXNvdXJjZV9tYW5pZmVzdF9oYXNoLAogICAgICAgICAgICAgICAgZG9jdW1lbnRfbWFuaWZlc3RfaWQ9ZG9jdW1lbnRfbWFuaWZlc3RfaWQsCiAgICAgICAgICAgICAgICBkb2N1bWVudF9tYW5pZmVzdF9oYXNoPWRvY3VtZW50X21hbmlmZXN0X2hhc2gsCiAgICAgICAgICAgICAgICBtZXNzYWdlX21hbmlmZXN0X2lkPW1lc3NhZ2VfbWFuaWZlc3RfaWQsCiAgICAgICAgICAgICAgICBtZXNzYWdlX21hbmlmZXN0X2hhc2g9bWVzc2FnZV9tYW5pZmVzdF9oYXNoLAogICAgICAgICAgICAgICAgY2h1bmtlcl9pZD1jaHVua2VyX2lkLAogICAgICAgICAgICAgICAgY2h1bmtlcl92ZXJzaW9uPWNodW5rZXJfdmVyc2lvbiwKICAgICAgICAgICAgICAgIGNodW5rX3BvbGljeV9oYXNoPWNodW5rX3BvbGljeV9oYXNoLAogICAgICAgICAgICAgICAgcmVjb3JkX3NjaGVtYV9pZD1yZWNvcmRfc2NoZW1hX2lkLAogICAgICAgICAgICAgICAgbWFuaWZlc3Rfc2NoZW1hX2lkPW1hbmlmZXN0X3NjaGVtYV9pZCwKICAgICAgICAgICAgICAgIG1hbmlmZXN0X3ZlcnNpb249bWFuaWZlc3RfdmVyc2lvbiwKICAgICAgICAgICAgKSwKICAgICAgICAgICAgIm1hbmlmZXN0X3NjaGVtYV9pZCI6IG1hbmlmZXN0X3NjaGVtYV9pZCwKICAgICAgICAgICAgIm1hbmlmZXN0X3ZlcnNpb24iOiBtYW5pZmVzdF92ZXJzaW9uLAogICAgICAgICAgICAibWFuaWZlc3RfaGFzaCI6IGNodW5rX21hbmlmZXN0X2hhc2gobWFuaWZlc3RfYnl0ZXMpLAogICAgICAgICAgICAicmVjb3JkX2NvdW50IjogbGVuKHJlY29yZHMpLAogICAgICAgICAgICAicmVjb3JkX3NjaGVtYV9pZCI6IHJlY29yZF9zY2hlbWFfaWQsCiAgICAgICAgICAgICJzb3VyY2VfbWFuaWZlc3RfaWQiOiBzb3VyY2VfbWFuaWZlc3RfaWQsCiAgICAgICAgICAgICJzb3VyY2VfbWFuaWZlc3RfaGFzaCI6IHNvdXJjZV9tYW5pZmVzdF9oYXNoLAogICAgICAgICAgICAiZG9jdW1lbnRfbWFuaWZlc3RfaWQiOiBkb2N1bWVudF9tYW5pZmVzdF9pZCwKICAgICAgICAgICAgImRvY3VtZW50X21hbmlmZXN0X2hhc2giOiBkb2N1bWVudF9tYW5pZmVzdF9oYXNoLAogICAgICAgICAgICAibWVzc2FnZV9tYW5pZmVzdF9pZCI6IG1lc3NhZ2VfbWFuaWZlc3RfaWQsCiAgICAgICAgICAgICJtZXNzYWdlX21hbmlmZXN0X2hhc2giOiBtZXNzYWdlX21hbmlmZXN0X2hhc2gsCiAgICAgICAgICAgICJjaHVua2VyX2lkIjogY2h1bmtlcl9pZCwKICAgICAgICAgICAgImNodW5rZXJfdmVyc2lvbiI6IGNodW5rZXJfdmVyc2lvbiwKICAgICAgICAgICAgImNodW5rX3BvbGljeV9oYXNoIjogY2h1bmtfcG9saWN5X2hhc2gsCiAgICAgICAgICAgICJjcmVhdGVkX2F0X3V0YyI6IGNyZWF0ZWRfYXRfdXRjLAogICAgICAgIH0KICAgICAgICB2YWxpZGF0ZV9jaHVua19tYW5pZmVzdChtZXRhZGF0YSwgbWFuaWZlc3RfYnl0ZXMsIHNjaGVtYV9yb290PXNjaGVtYV9yb290KQogICAgICAgIHJldHVybiBtZXRhZGF0YQogICAgZXhjZXB0IENodW5rTWFuaWZlc3RWYWxpZGF0aW9uRXJyb3I6CiAgICAgICAgcmFpc2UKICAgIGV4Y2VwdCAoS2V5RXJyb3IsIFR5cGVFcnJvciwgVmFsdWVFcnJvcikgYXMgZXhjOgogICAgICAgIHJhaXNlIENodW5rTWFuaWZlc3RWYWxpZGF0aW9uRXJyb3IoW3N0cihleGMpXSkgZnJvbSBleGMKCgo=").decode(); p.write_text(s.replace(marker, f+marker)); print("Inserted build_chunk_manifest_metadata")'
```

After it reports success, we'll export the function and add focused tests.

## User

Inserted build_chunk_manifest_metadata

## Assistant

The metadata builder is inserted. Next, expose it through the public `cics.corpus` API.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'from pathlib import Path; p=Path("src/cics/corpus/__init__.py"); s=p.read_text(); old="    ChunkManifestValidationError,\n    chunk_manifest_hash,"; new="    ChunkManifestValidationError,\n    build_chunk_manifest_metadata,\n    chunk_manifest_hash,"; assert s.count(old)==1; s=s.replace(old,new); old2="    \"ChunkManifestValidationError\",\n    \"chunk_manifest_hash\","; new2="    \"ChunkManifestValidationError\",\n    \"build_chunk_manifest_metadata\",\n    \"chunk_manifest_hash\","; assert s.count(old2)==1; p.write_text(s.replace(old2,new2)); print("Exported build_chunk_manifest_metadata")'
```

Then we'll add tests for valid metadata generation, empty manifests, and invalid inputs.

## User

Exported build_chunk_manifest_metadata

## Assistant

The public export is in place. Before adding tests, verify the inserted function compiles and imports correctly; this catches insertion or syntax errors before expanding the test suite.

Run this import and syntax check:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'from cics.corpus import build_chunk_manifest_metadata; import cics.corpus.chunk_manifest; print("Builder import and module syntax: OK")'
```

If it passes, I'll add the tests using the same safe insertion method.

## User

Builder import and module syntax: OK

## Assistant

Import and syntax check passed.

Next, add tests for:
- Valid metadata generation from multiple records.
- Empty manifest handling (`record_count == 0`).
- Invalid upstream hashes and invalid timestamps.
- Rejection of noncanonical manifest bytes.

First inspect the current test helper boundaries so the insertion is precise:

```bash id="t7q2m4"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n '^def test_chunk_manifest\|^def test_empty_chunk\|^def metadata_for' tests/unit/test_chunk_manifest.py
```

## User

72:**def metadata_for**(data): \
115:**def test_empty_chunk**\_manifest_serializes_to_empty_bytes(): \
119:**def test_chunk_manifest**\_accepts_matching_metadata_and_bytes(): \
124:**def test_chunk_manifest**\_rejects_content_hash_mismatch(): \
133:**def test_chunk_manifest**\_rejects_metadata_integrity_mismatch(mutation): \
148:**def test_chunk_manifest**\_rejects_noncanonical_jsonl(): \
157:**def test_chunk_manifest**\_lineage_accepts_valid_message_spans(): \
166:**def test_chunk_manifest**\_lineage_rejects_span_past_message_end(): \
177:**def test_chunk_manifest**\_lineage_rejects_missing_message():\
&#x20;\
&#x20;

## Assistant

The test file has a clear insertion point immediately before the existing serialization tests. I'll add a small test helper that reuses the established fixture metadata, then test the builder's derived values and validation behavior. No existing tests need to be rewritten.Run this single command. It adds the import and five test cases without overwriting existing tests.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'import base64; from pathlib import Path; p=Path("tests/unit/test_chunk_manifest.py"); s=p.read_text(); old="    ChunkManifestValidationError,\n    chunk_manifest_hash,"; new="    ChunkManifestValidationError,\n    build_chunk_manifest_metadata,\n    chunk_manifest_hash,"; assert s.count(old)==1, "Import insertion point mismatch"; s=s.replace(old,new); marker="def test_empty_chunk_manifest_serializes_to_empty_bytes():"; assert s.count(marker)==1, "Test insertion point mismatch"; block=base64.b64decode("ZGVmIGJ1aWxkX21ldGFkYXRhKGRhdGEsICoqb3ZlcnJpZGVzKToKICAgIGV4aXN0aW5nID0gbWV0YWRhdGFfZm9yKGRhdGEpCiAgICBhcmd1bWVudHMgPSB7CiAgICAgICAga2V5OiBleGlzdGluZ1trZXldCiAgICAgICAgZm9yIGtleSBpbiAoCiAgICAgICAgICAgICJzb3VyY2VfbWFuaWZlc3RfaWQiLAogICAgICAgICAgICAic291cmNlX21hbmlmZXN0X2hhc2giLAogICAgICAgICAgICAiZG9jdW1lbnRfbWFuaWZlc3RfaWQiLAogICAgICAgICAgICAiZG9jdW1lbnRfbWFuaWZlc3RfaGFzaCIsCiAgICAgICAgICAgICJtZXNzYWdlX21hbmlmZXN0X2lkIiwKICAgICAgICAgICAgIm1lc3NhZ2VfbWFuaWZlc3RfaGFzaCIsCiAgICAgICAgICAgICJjaHVua2VyX2lkIiwKICAgICAgICAgICAgImNodW5rZXJfdmVyc2lvbiIsCiAgICAgICAgICAgICJjaHVua19wb2xpY3lfaGFzaCIsCiAgICAgICAgKQogICAgfQogICAgYXJndW1lbnRzWyJjcmVhdGVkX2F0X3V0YyJdID0gZXhpc3RpbmdbImNyZWF0ZWRfYXRfdXRjIl0KICAgIGFyZ3VtZW50cy51cGRhdGUob3ZlcnJpZGVzKQogICAgcmV0dXJuIGJ1aWxkX2NodW5rX21hbmlmZXN0X21ldGFkYXRhKGRhdGEsICoqYXJndW1lbnRzKQoKCmRlZiB0ZXN0X2NodW5rX21hbmlmZXN0X21ldGFkYXRhX2J1aWxkZXJfZGVyaXZlc19vdXRwdXRfZmllbGRzKCk6CiAgICBkYXRhID0gc2VyaWFsaXplX2NodW5rX21hbmlmZXN0X3JlY29yZHMoWwogICAgICAgIGNodW5rX3JlY29yZCgpLAogICAgICAgIGNodW5rX3JlY29yZChjb250ZW50PSJ3b3JsZCIsIHN0YXJ0PTYsIGVuZD0xMSksCiAgICBdKQogICAgbWV0YWRhdGEgPSBidWlsZF9tZXRhZGF0YShkYXRhKQoKICAgIGFzc2VydCBtZXRhZGF0YVsicmVjb3JkX2NvdW50Il0gPT0gMgogICAgYXNzZXJ0IG1ldGFkYXRhWyJtYW5pZmVzdF9oYXNoIl0gPT0gY2h1bmtfbWFuaWZlc3RfaGFzaChkYXRhKQogICAgYXNzZXJ0IG1ldGFkYXRhWyJtYW5pZmVzdF9pZCJdID09IGNodW5rX21hbmlmZXN0X2lkKAogICAgICAgIHNvdXJjZV9tYW5pZmVzdF9pZD1tZXRhZGF0YVsic291cmNlX21hbmlmZXN0X2lkIl0sCiAgICAgICAgc291cmNlX21hbmlmZXN0X2hhc2g9bWV0YWRhdGFbInNvdXJjZV9tYW5pZmVzdF9oYXNoIl0sCiAgICAgICAgZG9jdW1lbnRfbWFuaWZlc3RfaWQ9bWV0YWRhdGFbImRvY3VtZW50X21hbmlmZXN0X2lkIl0sCiAgICAgICAgZG9jdW1lbnRfbWFuaWZlc3RfaGFzaD1tZXRhZGF0YVsiZG9jdW1lbnRfbWFuaWZlc3RfaGFzaCJdLAogICAgICAgIG1lc3NhZ2VfbWFuaWZlc3RfaWQ9bWV0YWRhdGFbIm1lc3NhZ2VfbWFuaWZlc3RfaWQiXSwKICAgICAgICBtZXNzYWdlX21hbmlmZXN0X2hhc2g9bWV0YWRhdGFbIm1lc3NhZ2VfbWFuaWZlc3RfaGFzaCJdLAogICAgICAgIGNodW5rZXJfaWQ9bWV0YWRhdGFbImNodW5rZXJfaWQiXSwKICAgICAgICBjaHVua2VyX3ZlcnNpb249bWV0YWRhdGFbImNodW5rZXJfdmVyc2lvbiJdLAogICAgICAgIGNodW5rX3BvbGljeV9oYXNoPW1ldGFkYXRhWyJjaHVua19wb2xpY3lfaGFzaCJdLAogICAgICAgIHJlY29yZF9zY2hlbWFfaWQ9bWV0YWRhdGFbInJlY29yZF9zY2hlbWFfaWQiXSwKICAgICkKICAgIHZhbGlkYXRlX2NodW5rX21hbmlmZXN0KG1ldGFkYXRhLCBkYXRhKQoKCmRlZiB0ZXN0X2NodW5rX21hbmlmZXN0X21ldGFkYXRhX2J1aWxkZXJfYWNjZXB0c19lbXB0eV9tYW5pZmVzdCgpOgogICAgZGF0YSA9IGIiIgogICAgbWV0YWRhdGEgPSBidWlsZF9tZXRhZGF0YShkYXRhKQogICAgYXNzZXJ0IG1ldGFkYXRhWyJyZWNvcmRfY291bnQiXSA9PSAwCiAgICBhc3NlcnQgbWV0YWRhdGFbIm1hbmlmZXN0X2hhc2giXSA9PSBjaHVua19tYW5pZmVzdF9oYXNoKGRhdGEpCiAgICB2YWxpZGF0ZV9jaHVua19tYW5pZmVzdChtZXRhZGF0YSwgZGF0YSkKCgpAcHl0ZXN0Lm1hcmsucGFyYW1ldHJpemUoCiAgICAoImZpZWxkIiwgInZhbHVlIiksCiAgICBbCiAgICAgICAgKCJzb3VyY2VfbWFuaWZlc3RfaGFzaCIsICJpbnZhbGlkIiksCiAgICAgICAgKCJjcmVhdGVkX2F0X3V0YyIsICJub3QtYS10aW1lc3RhbXAiKSwKICAgIF0sCikKZGVmIHRlc3RfY2h1bmtfbWFuaWZlc3RfbWV0YWRhdGFfYnVpbGRlcl9yZWplY3RzX2ludmFsaWRfaW5wdXRzKGZpZWxkLCB2YWx1ZSk6CiAgICBkYXRhID0gc2VyaWFsaXplX2NodW5rX21hbmlmZXN0X3JlY29yZHMoW2NodW5rX3JlY29yZCgpXSkKICAgIHdpdGggcHl0ZXN0LnJhaXNlcyhDaHVua01hbmlmZXN0VmFsaWRhdGlvbkVycm9yKToKICAgICAgICBidWlsZF9tZXRhZGF0YShkYXRhLCAqKntmaWVsZDogdmFsdWV9KQoKCmRlZiB0ZXN0X2NodW5rX21hbmlmZXN0X21ldGFkYXRhX2J1aWxkZXJfcmVqZWN0c19ub25jYW5vbmljYWxfYnl0ZXMoKToKICAgIGRhdGEgPSBzZXJpYWxpemVfY2h1bmtfbWFuaWZlc3RfcmVjb3JkcyhbY2h1bmtfcmVjb3JkKCldKQogICAgbm9uY2Fub25pY2FsID0gZGF0YS5yZXBsYWNlKGInLCcsIGInLCAnLCAxKQogICAgd2l0aCBweXRlc3QucmFpc2VzKENodW5rTWFuaWZlc3RWYWxpZGF0aW9uRXJyb3IsIG1hdGNoPSJjYW5vbmljYWwgSlNPTkwiKToKICAgICAgICBidWlsZF9tZXRhZGF0YShub25jYW5vbmljYWwpCgoK").decode(); p.write_text(s.replace(marker, block+marker)); print("Added chunk manifest metadata builder tests")'
