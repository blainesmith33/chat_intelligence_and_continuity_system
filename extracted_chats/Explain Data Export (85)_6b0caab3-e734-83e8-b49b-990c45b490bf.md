# Explain Data Export (85)

- Conversation ID: `6b0caab3-e734-83e8-b49b-990c45b490bf`
- Exported: 2026-12-08T22:10:30.429Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

/test_chunk_manifest.py && git diff --cached --check && git diff --cached --stat
 config/examples/cics.example.toml                               |   2 +
 docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md |  17 +++-
 docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md        |  94 ++++++++++++------
 schemas/chunk_manifest_metadata_v1.json                         |  88 +++++++++++++++++
 schemas/manifest_metadata_v1.json                               |  89 +++++++++++++++++
 src/cics/config/loader.py                                       |  22 ++++-
 src/cics/config/models.py                                       |   4 +
 src/cics/corpus/__init__.py                                     |  34 +++++++
 src/cics/corpus/chunk_manifest.py                               | 362 +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 src/cics/corpus/manifest.py                                     | 253 +++++++++++++++++++++++++++++++++++++++++++++++
 src/cics/corpus/validation.py                                   | 230 ++++++++++++++++++++++++++++++++++++++++++
 src/cics/ingestion/chatgpt_export.py                            |  47 ++++++---
 src/cics/provenance/__init__.py                                 |   4 +
 src/cics/provenance/identity.py                                 | 152 +++++++++++++++++++++++++++-
 src/cics/schemas.py                                             |   2 +
 tests/unit/test_chatgpt_export.py                               | 149 ++++++++++++++++++++++++++++
 tests/unit/test_chunk_manifest.py                               | 302 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 tests/unit/test_config.py                                       |  11 +++
 tests/unit/test_corpus_validation.py                            | 455 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 tests/unit/test_identity.py                                     | 177 ++++++++++++++++++++++++++++++++-
 tests/unit/test_manifest.py                                     | 264 +++++++++++++++++++++++++++++++++++++++++++++++++
 tests/unit/test_schema_registry.py                              |   2 +-
 tests/unit/test_schemas.py                                      | 133 +++++++++++++++++++++++++
 23 files changed, 2841 insertions(+), 52 deletions(-)

## User

[main 7d13839] Add governed corpus manifests and provenance validation
 23 files changed, 2841 insertions(+), 52 deletions(-)
 create mode 100644 schemas/chunk_manifest_metadata_v1.json
 create mode 100644 schemas/manifest_metadata_v1.json
 create mode 100644 src/cics/corpus/__init__.py
 create mode 100644 src/cics/corpus/chunk_manifest.py
 create mode 100644 src/cics/corpus/manifest.py
 create mode 100644 src/cics/corpus/validation.py
 create mode 100644 tests/unit/test_chunk_manifest.py
 create mode 100644 tests/unit/test_corpus_validation.py
 create mode 100644 tests/unit/test_manifest.py

## Assistant

<badge color="success">Commit created</badge>

Commit `7d13839` — `Add governed corpus manifests and provenance validation`

The commit contains all 23 staged files. Next, push `main` to GitHub:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && git push origin main
```

Paste the output and I’ll verify the remote update.

## User

Enumerating objects: 64, done.
Counting objects: 100% (64/64), done.
Delta compression using up to 8 threads
Compressing objects: 100% (33/33), done.
Writing objects: 100% (38/38), 26.72 KiB | 5.34 MiB/s, done.
Total 38 (delta 17), reused 0 (delta 0), pack-reused 0 (from 0)
remote: Resolving deltas: 100% (17/17), completed with 16 local objects.
To ssh://ssh.github.com:443/blainesmith33/chat_intelligence_and_continuity_system.git
   99bb9e8..7d13839  main -> main

## Assistant

<badge color="success">Push successful</badge>

GitHub now has commit `7d13839` on `main`.

- Previous remote commit: `99bb9e8`
- New remote commit: `7d13839`
- Push: `main → main`
- Commit contents: 23 files, 2,841 insertions, 52 deletions
- Tests before commit: **231 passed**
- Staged whitespace check: passed

The CICS changes are now published to GitHub. One final local status check will confirm the worktree is clean:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && git status -sb && git log -1 --oneline --decorate
```

## User

\## main...origin/main \
7d13839 (**HEAD** -> **main**, **origin/main**, **origin/HEAD**) Add governed corpus manifests and provenance validation\
&#x20;\
&#x20;

## Assistant

<badge color="success">Verified — clean worktree</badge>

CICS is fully synchronized with GitHub:

- Local `main`: `7d13839`
- Remote `origin/main`: `7d13839`
- No modified or untracked files reported.
- Commit: `Add governed corpus manifests and provenance validation`

**Push complete.** The governed corpus manifests, provenance validation, configuration updates, documentation, and tests are committed and published.

## User

ok. lets get back to what we were doing

## Assistant

We were working on the **CICS corpus reconstruction and validation layer**, not the Git workflow. The commit we just pushed contains the manifest and provenance foundation.

The next phase was to finalize the chunk-manifest contract before implementing the authorized hybrid ChatGPT chunking process.

The decisions already established:

- Chunk reconstruction must use exact source slices, joined with a single `\n`.
- Offsets are Unicode code-point offsets into normalized message content.
- Corpus validation must verify upstream manifest family, ID, and hash references.
- Graph-node message references and graph-edge endpoints must be validated.
- Unresolved or ambiguous endpoint evidence must be preserved, not silently discarded.
- Physical file locations must stay outside portable identity.
- No embeddings, Qdrant, staging, or unrelated rebuild work yet.

**Immediate next step:** inspect the message schema and existing chunk-manifest tests so we can finish the contract without duplicating or contradicting existing behavior.

Run this from the CICS repository:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,240p' schemas/message_record_v1.json && sed -n '1,360p' tests/unit/test_chunk_manifest.py
```

We’ll continue from that evidence, then finish the lineage checks and tests before moving to hybrid chunking.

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

## Assistant

The message schema is sufficient for the lineage checks currently represented in the tests: it provides `message_id`, `document_id`, `source_order`, `content`, and `content_hash`. The optional fields do not need to be present for chunk reconstruction.

The tests already establish several important invariants:

- Span offsets are Unicode code-point offsets, not UTF-8 byte offsets.
- Multiple message spans reconstruct with exactly one newline separator.
- Reconstructed content must match the chunk content.
- Missing messages, out-of-bounds spans, overlaps, and source-order violations are rejected.

One area I want to verify before extending the tests is whether the implementation also rejects duplicate message IDs and inconsistent document IDs, and whether it enforces ordering between non-overlapping spans within the same message.

Inspect the validator and chunk-record schema next:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,420p' src/cics/corpus/chunk_manifest.py && printf '\n--- CHUNK RECORD SCHEMA ---\n' && cat schemas/chunk_record_v1.json
```

That will let us identify missing invariants precisely rather than adding redundant tests.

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

--- CHUNK RECORD SCHEMA ---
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

The implementation already enforces the three conditions I wanted to check:

| Invariant | Current behavior |
|---|---|
| Duplicate message IDs | Rejected |
| Message belongs to another document | Rejected |
| Non-overlapping spans listed out of order within one message | Rejected by the source-order key |
| Overlapping spans within one message | Rejected |
| Duplicate chunk IDs | Rejected during serialization |
| Incorrect message content hash | Rejected |
| Chunk content differs from reconstructed source | Rejected |

So we do not need to change the validator for those cases. The gap is test coverage.

**I recommend adding three regression tests:**

1. Duplicate message IDs in the supplied message records.
2. A chunk span referencing a message from a different document.
3. Two disjoint spans from the same message listed in reverse offset order.

There is one additional contract question: `source_order` is an integer but the message schema does not require it to be unique within a document. If two messages share the same `source_order`, the current validator uses offsets and message IDs as tie-breakers. That may conceal ambiguous source ordering.

I would not silently impose uniqueness without confirming the intended semantics. **Should `source_order` be unique per document?**

## User

pros/cons

## Assistant

I recommend **requiring `source_order` to be unique within each document** for CICS normalized message records.

The purpose of `source_order` is to establish deterministic source sequence. Allowing duplicate values weakens that guarantee and forces downstream validators to invent tie-breaking behavior.

## Option A: Require unique `source_order`

Each message within a document has exactly one position in the normalized sequence.

**Pros**
- Deterministic message ordering.
- Unambiguous reconstruction of chunks spanning multiple messages.
- Simpler lineage validation and debugging.
- Easier reproducibility across parser versions and ingestion runs.
- Detects parser defects early instead of allowing ambiguous records downstream.

**Cons**
- Parsers must assign a stable sequence when importing messages.
- Messages discovered or inserted later may require reindexing.
- Parallel ingestion requires a deterministic ordering step before records are finalized.
- Multiple messages with identical source timestamps still need an explicit ordering rule.

## Option B: Allow duplicate `source_order`

Multiple messages can share a sequence position.

**Pros**
- More flexible for parallel ingestion.
- Can represent grouped or simultaneous source events.
- Avoids reindexing when messages are inserted into an existing sequence.

**Cons**
- Ordering becomes ambiguous.
- Tie-breakers such as message ID produce deterministic order but not necessarily source-accurate order.
- Chunk reconstruction can become dependent on arbitrary ordering conventions.
- More complicated validation and downstream processing.
- Harder to distinguish legitimate parallel events from parser errors.

## Option C: Add a secondary ordering field

Keep `source_order` as a broader position and add something like `source_suborder` or `sequence_index`.

**Pros**
- Supports grouped or parallel source events.
- Preserves deterministic ordering.
- Can represent multiple messages associated with one source event.

**Cons**
- Expands the message schema and identity/validation contract.
- Every parser must understand the additional field.
- Adds complexity without much value if source exports already provide a total order.

## Recommendation

<badge color="success">Recommended: Option A</badge>

Use a unique, zero-based, contiguous `source_order` sequence per document:

```text
Document A:
  Message 0 → source_order: 0
  Message 1 → source_order: 1
  Message 2 → source_order: 2

Document B:
  Message 0 → source_order: 0
  Message 1 → source_order: 1
```

The uniqueness boundary should be `document_id`, not the entire corpus.

One important distinction: **source ordering should reflect the parser's deterministic normalized order, not necessarily chronological timestamps.** Timestamps can be missing, duplicated, or out of sequence.

This keeps CICS lineage simple and reliable. If a future source genuinely requires grouped or parallel events, we can introduce an explicit secondary ordering model rather than weakening the current contract preemptively.

## User

# Selected text:

## Selection 1
source ordering should reflect the parser's deterministic normalized order, not necessarily chronological timestamps.

## My request:
agreed

## Assistant

Agreed. We'll establish this as a CICS ordering invariant:

**`source_order` represents the parser's deterministic normalized sequence, not chronological timestamp order.**

The contract will be:

- Unique per `document_id`.
- Zero-based and contiguous: `0, 1, 2, ...`.
- Assigned deterministically by the parser.
- Independent of `created_at` timestamps.
- Preserved through serialization and corpus reconstruction.

Before changing validation, we should verify that the ChatGPT export parser already produces this sequence consistently.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && rg -n "source_order|created_at" src/cics/ingestion tests/unit/test_chatgpt_export.py
```

We'll align the parser, message contract, and lineage validator rather than fixing only one layer.

## User

tests/unit/test_chatgpt_export.py \
124:    assert [r["**source_order**"] for r in parsed.message_records] == [0, 1] \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
329:            "**source_order**": message_order, \
365:        **created_at** = \_timestamp(message.get("create_time")) \
366:        if **created_at** is not None: \
367:            record["**created_at**"] = **created_at**\
&#x20;\
&#x20;

## Assistant

The parser appears to already follow the agreed separation:

- `source_order` is assigned from `message_order` at line 329.
- `created_at` is independently derived from the source timestamp at lines 365–367.
- The existing test confirms sequential ordering for a two-message export.

That is consistent with the intended contract. However, we still need to verify how `message_order` is generated and enforce uniqueness and contiguity at the corpus-validation boundary.

**Next, inspect the surrounding parser logic and corpus validator:**

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '270,380p' src/cics/ingestion/chatgpt_export.py && sed -n '1,300p' src/cics/corpus/validation.py
```

I want to preserve the parser's existing behavior and add enforcement at the appropriate validation layer.

## User

for native_id, node in mapping.items():
        message = node.get("message")
        if isinstance(message, dict):
            native_message_id = message.get("id")
            locator = (
                native_message_id
                if isinstance(native_message_id, str) and native_message_id.strip()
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

        native_message_id = message.get("id")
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
            **(
                {"native_message_id": native_message_id}
                if isinstance(native_message_id, str) and native_message_id.strip()
                else {}
            ),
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
    validate_mapping_tree_projection,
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
    _index_records(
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

    # Messages must resolve to an existing document.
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

            document = documents[document_id]
            source = sources.get(document["source_id"])
            if (
                source is not None
                and source["source_format"] == "chatgpt_export_json"
            ):
                validate_mapping_tree_projection(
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

The ChatGPT parser already implements the agreed ordering model correctly.

It iterates over `ordered_native_ids`, assigns `source_order = message_order`, and increments the counter only after appending a valid message record. Timestamps are handled independently through `_timestamp()`.

That means the parser produces a zero-based, contiguous sequence for each document, independent of timestamps. **No parser change is needed.**

The enforcement belongs in `validate_corpus()`, where messages from all documents are grouped by `document_id`. We should validate each document's sequence independently.

One implementation detail matters: message-manifest JSONL order must not be confused with `source_order`. Canonical serialization may order records by identity rather than parser sequence. Therefore, validation should sort the numeric `source_order` values before checking them.

The invariant should be:

```python
for document_id, messages in messages_by_document.items():
    orders = sorted(message["source_order"] for message in messages)
    if orders != list(range(len(messages))):
        errors.append(
            f"Document {document_id!r} has non-unique or non-contiguous "
            "source_order values"
        )
```

This rejects duplicates, gaps, and sequences that do not start at zero without imposing an artificial ordering on the manifest file.

Before editing, inspect the existing corpus-validation test fixtures so we can add focused regression tests without duplicating setup:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,260p' tests/unit/test_corpus_validation.py
```

We'll add tests for duplicate, missing, and non-zero-starting sequence positions, then run the focused and full suites.

## User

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


def build_corpus(*, unresolved_edge=False, source_format="test_graph_json"):
    source = {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": source_id(source_format, b"fixture"),
        "source_format": source_format,
        "content_hash": "a" * 64,
        "byte_length": 7,
    }
    document_identifier = document_id_from_native(
        source_format, "conversation", "fixture-document"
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
        refs = sorted(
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

The fixture is suitable for these tests. It already gives us a valid one-message document with `source_order = 0`.

For multi-message cases, we can modify only the `messages` manifest, then recompute its hash and manifest ID. The graph and other manifest families do not declare the messages manifest as an upstream dependency, so we should not need to rebuild the entire corpus.

I need the remainder of this test file before proposing exact edits, particularly to avoid duplicating existing failure tests.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '240,520p' tests/unit/test_corpus_validation.py
```
