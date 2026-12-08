# Explain Data Export (82)

- Conversation ID: `6b0c9647-de90-83e8-be5e-d37f5b3ebad3`
- Exported: 2026-12-08T22:09:53.498Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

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

## User

My recommendation is to concatenate the exact source slices with a single newline (`\n`) between spans. This preserves provenance while providing a deterministic reconstruction rule. Does that match your intended format?

this was not my original idea, but I like it better

## Assistant

Agreed. Let's adopt it as the **CICS chunk source reconstruction rule**.

The canonical rule will be:

```python
chunk_content = "\n".join(
    message[span["start_offset"]:span["end_offset"]]
    for span in source_spans
)
```

This gives us several useful guarantees:

- Every character in a chunk can be traced to a specific message range.
- Chunk content can be independently reconstructed and verified.
- The separator is deterministic and is not falsely attributed to a source message.
- Content hashes and chunk IDs remain reproducible.

One additional distinction: offsets refer to Unicode code points in normalized message content, while the separator is a literal LF character.

**Next implementation step:** update lineage validation to reconstruct and compare chunk content, then add tests for multi-span reconstruction, incorrect separators, and mismatched source text. Preserve the existing schema and generic manifest implementation.

## User

please don't make me drag each step out of you

## Assistant

You're right. I should be driving the implementation and review as a coherent workflow, not making you approve every obvious next step.

I'll take responsibility for the sequence:

1. **Finalize the chunk-manifest contract:** source-span reconstruction, ordering, overlap, empty manifests, and lineage boundaries.
2. **Implement validation:** reconstruct chunk content using exact source slices joined by `\n`; reject mismatches and invalid spans.
3. **Expand tests:** cover valid and invalid multi-message chunks, repeated spans, Unicode offsets, boundaries, empty manifests, and deterministic serialization.
4. **Review schemas and identity:** ensure chunk IDs and manifest IDs bind the intended inputs.
5. **Review documentation:** make the contract match the implementation.
6. **Run focused tests, then the full unit suite and `git diff --check`.**
7. **Only after the manifest layer is sound:** implement the authorized hybrid ChatGPT chunking algorithm.

I'll preserve existing work, keep generic intake manifests untouched, and leave embeddings, Qdrant, staging, and commits out of scope.

**Working convention:** I'll give you one command at a time, inspect its output, and make the next decision myself. I'll ask you only when a genuine architectural choice cannot be resolved from the established requirements.

## User

here I go dragging.....

## Assistant

Fair. I made you manage the workflow instead of managing it myself.

I'm moving ahead. No more approval checkpoints for implementation details already established. I'll make the necessary changes, preserve the existing work, run the tests, and bring you back only decisions that genuinely require your input.

First, I’m checking the message schema and existing lineage tests so I can implement reconstruction against the actual CICS message contract rather than guess at its fields.

Run this single command:

```bash
cat schemas/message_v1.json && printf '\n--- CHUNK MANIFEST TESTS ---\n' && sed -n '1,360p' tests/unit/test_chunk_manifest.py
```

## User

cat: schemas/message_v1.json: No such file or directory

## Assistant

That filename assumption was wrong. The command stopped at the missing file, so the tests weren't displayed.

Let's identify the actual schema filename without another guess:

```bash
find schemas -maxdepth 1 -type f -printf '%f\n' | sort
```

## User

artifact_event_v1.json
artifact_metadata_v1.json
chunk_manifest_metadata_v1.json
chunk_record_v1.json
conversation_graph_record_v1.json
document_record_v1.json
embedding_manifest_record_v1.json
entity_v1.json
graph_edge_record_v1.json
graph_node_record_v1.json
manifest_metadata_v1.json
message_record_v1.json
source_record_v1.json
vector_payload_v1.json

## Assistant

The correct schema is `schemas/message_record_v1.json`.

Run:

```bash
cat schemas/message_record_v1.json && printf '\n--- CHUNK MANIFEST TESTS ---\n' && sed -n '1,360p' tests/unit/test_chunk_manifest.py
```

I'll use the actual schema and tests to make the validation changes together.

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

--- CHUNK MANIFEST TESTS ---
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
from cics.provenance import chunk_id, chunk_manifest_id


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
        "content_hash": "e" * 64,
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

## Assistant

The schemas and existing tests establish the necessary fields. No schema change is needed.

I'm implementing the reconstruction rule directly in lineage validation. The implementation will also enforce source order, reject overlapping spans, and retain Unicode code-point offsets. The generic manifest code remains untouched.

Run this guarded update:

```bash
python - <<'PY'
from pathlib import Path

path = Path("src/cics/corpus/chunk_manifest.py")
text = path.read_text()

start = text.index("def validate_chunk_manifest_lineage(")

replacement = '''def validate_chunk_manifest_lineage(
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
                reconstructed_content = "\\\\n".join(reconstructed_slices)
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
'''

path.write_text(text[:start] + replacement)
print("Updated chunk-manifest lineage validation.")
PY
```

## User

Updated chunk-manifest lineage validation.

## Assistant

Lineage validation is updated. It now reconstructs chunk content from source slices joined by exactly one LF, checks source ordering, and rejects overlapping ranges within the same message.

Next I'm adding regression tests for multi-message reconstruction, incorrect content, ordering, overlap, and Unicode offsets.Run this test addition:

```bash
cat >> tests/unit/test_chunk_manifest.py <<'PY'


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
PY
```

Then run the focused test file.

## User

done, no output

## Assistant

Expected—successful file append produces no output.

Run the focused tests:

```bash
./.venv/bin/python -m pytest tests/unit/test_chunk_manifest.py -q
```

## User

...........F....                                                                                                                                     [100%] \
\========================================================================= FAILURES ========================================================================= \
**\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_ test_chunk_lineage_reconstructs_multiple_message_spans \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** \
&#x20;\
&#x20;   def test_chunk_lineage_reconstructs_multiple_message_spans(): \
&#x20;       second_id = "msg\_" + "d" \* 64 \
&#x20;       messages = [ \
&#x20;           message_record("hello"), \
&#x20;           { \
&#x20;               \*\*message_record("world"), \
&#x20;               "message_id": second_id, \
&#x20;               "source_order": 1, \
&#x20;           }, \
&#x20;       ] \
&#x20;       spans = [ \
&#x20;           {"message_id": MESSAGE_ID, "start_offset": 0, "end_offset": 5}, \
&#x20;           {"message_id": second_id, "start_offset": 0, "end_offset": 5}, \
&#x20;       ] \
&#x20;       record = chunk_record_from_spans(spans, "hello\nworld") \
&#x20;       data = serialize_chunk_manifest_records([record]) \
&#x20;    \
\>       validate_chunk_manifest_lineage(metadata_for(data), data, messages) \
&#x20;\
**tests/unit/test_chunk_manifest.py**:227:  \
\_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_ \_  \
&#x20;\
metadata = {'manifest_id': 'mft_8ee5683c7b317f04b6c42e2cce651ebdd25afbe0bf5f52a226fb1b97fe151788', 'manifest_schema_id': 'cics.ch...v1', 'manifest_version':\
&#x20;'1', 'manifest_hash': 'a283ac14ae77575a3262b91ed9cb7c84779db449f141d1f7dfc0388b3ca36341', ...} \
manifest_bytes = b'{"schema_id":"cics.chunk_record.v1","schema_version":1,"chunk_id":"chk_0dc29c1b11cbec47977bae3471530d5f8f1be75855a81...unker","chunker_ve\
rsion":"1","chunk_policy_hash":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"}\n' \
message_records = [{'schema_id': 'cics.message_record.v1', 'schema_version': 1, 'message_id': 'msg_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb...ddddddddddddddddd\
ddddddd', 'document_id': 'doc_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', ...}] \
schema_root = None \
&#x20;\
&#x20;   def validate_chunk_manifest_lineage( \
&#x20;       metadata: Mapping[str, Any], \
&#x20;       manifest_bytes: bytes, \
&#x20;       message_records: Sequence[Mapping[str, Any]], \
&#x20;       \*, \
&#x20;       schema_root: str | Path | None = None, \
&#x20;   ) -> None: \
&#x20;       """Validate chunk spans and reconstruct content from normalized messages. \
&#x20;    \
&#x20;       Source offsets are Unicode code-point indices. Multiple source slices \
&#x20;       are joined with exactly one LF character, which is not attributed to \
&#x20;       any source message. \
&#x20;       """ \
&#x20;       validate_chunk_manifest(metadata, manifest_bytes, schema_root=schema_root) \
&#x20;    \
&#x20;       try: \
&#x20;           validators = load_validators(schema_root, names=("chunk", "message")) \
&#x20;           chunks = \_parse_jsonl(manifest_bytes) \
&#x20;           messages: dict[str, dict[str, Any]] = {} \
&#x20;           errors: list[str] = [] \
&#x20;    \
&#x20;           for index, raw_message in enumerate(message_records): \
&#x20;               if not isinstance(raw_message, Mapping): \
&#x20;                   errors.append(f"message_records[{index}] must be an object") \
&#x20;                   continue \
&#x20;               message = dict(raw_message) \
&#x20;               try: \
&#x20;                   validate_record(validators["message"], message, f"message_records[{index}]") \
&#x20;               except ValueError as exc: \
&#x20;                   errors.append(str(exc)) \
&#x20;                   continue \
&#x20;    \
&#x20;               message_id = message["message_id"] \
&#x20;               if message_id in messages: \
&#x20;                   errors.append(f"duplicate message_id {message_id!r}") \
&#x20;               else: \
&#x20;                   messages[message_id] = message \
&#x20;    \
&#x20;           for chunk_index, chunk in enumerate(chunks): \
&#x20;               reconstructed_slices: list[str] = [] \
&#x20;               previous_order: tuple[int, int, int, str] | None = None \
&#x20;               previous_end_by_message: dict[str, int] = {} \
&#x20;               valid_spans = True \
&#x20;    \
&#x20;               for span_index, span in enumerate(chunk["source_spans"]): \
&#x20;                   message_id = span["message_id"] \
&#x20;                   label = f"chunk[{chunk_index}].source_spans[{span_index}]" \
&#x20;                   message = messages.get(message_id) \
&#x20;    \
&#x20;                   if message is None: \
&#x20;                       errors.append(f"{label} references missing message {message_id!r}") \
&#x20;                       valid_spans = False \
&#x20;                       continue \
&#x20;    \
&#x20;                   if message["document_id"] != chunk["document_id"]\: \
&#x20;                       errors.append(f"{label} references a message from another document") \
&#x20;                       valid_spans = False \
&#x20;                       continue \
&#x20;    \
&#x20;                   start = span["start_offset"] \
&#x20;                   end = span["end_offset"] \
&#x20;    \
&#x20;                   if end > len(message["content"]): \
&#x20;                       errors.append(f"{label} end_offset exceeds message content length") \
&#x20;                       valid_spans = False \
&#x20;                       continue \
&#x20;    \
&#x20;                   if start >= end: \
&#x20;                       errors.append(f"{label} has an empty or reversed source range") \
&#x20;                       valid_spans = False \
&#x20;                       continue \
&#x20;    \
&#x20;                   order_key = ( \
&#x20;                       message["source_order"], \
&#x20;                       start, \
&#x20;                       end, \
&#x20;                       message_id, \
&#x20;                   ) \
&#x20;                   if previous_order is not None and order_key < previous_order: \
&#x20;                       errors.append(f"{label} is out of source order") \
&#x20;                       valid_spans = False \
&#x20;                   previous_order = order_key \
&#x20;    \
&#x20;                   previous_end = previous_end_by_message.get(message_id) \
&#x20;                   if previous_end is not None and start < previous_end: \
&#x20;                       errors.append(f"{label} overlaps an earlier span from the same message") \
&#x20;                       valid_spans = False \
&#x20;                   previous_end_by_message[message_id] = end \
&#x20;    \
&#x20;                   reconstructed_slices.append(message["content"][start:end]) \
&#x20;    \
&#x20;               if valid_spans and len(reconstructed_slices) == len(chunk["source_spans"]): \
&#x20;                   reconstructed_content = "\\\n".join(reconstructed_slices) \
&#x20;                   if reconstructed_content != chunk["content"]\: \
&#x20;                       errors.append( \
&#x20;                           f"chunk[{chunk_index}] content does not match reconstructed source spans" \
&#x20;                       ) \
&#x20;    \
&#x20;           if errors: \
\>               raise ChunkManifestValidationError(errors) \
**E               cics.corpus.chunk_manifest.ChunkManifestValidationError: Chunk manifest validation failed:\n- chunk[0] content does not match reconstructed&#x20;**\
**source spans** \
&#x20;\
**src/cics/corpus/chunk_manifest.py**:352: ChunkManifestValidationError \
**================================================================= short test summary info ==================================================================** \
FAILED tests/unit/test_chunk_manifest.py::**test_chunk_lineage_reconstructs_multiple_message_spans** - cics.corpus.chunk_manifest.ChunkManifestValidationError: \
Chunk manifest validation failed:\n- chunk[0] content does not match reconstructed source spans \
**1 failed**, 15 passed in 1.08s\
&#x20;\
&#x20;

## Assistant

The failure is in the implementation, not the test. The replacement script introduced an incorrectly escaped newline separator, so reconstruction is not using the intended literal LF.

Let's inspect the exact source line before correcting it:

```bash
sed -n '338,350l' src/cics/corpus/chunk_manifest.py
```

## User

errors.append(f"{label} overlaps an earlier span \
from the same message")$
                    valid_spans = False$
                previous_end_by_message[message_id] = end$
$
                reconstructed_slices.append(message["content"][start:\
end])$
$
            if valid_spans and len(reconstructed_slices) == len(chunk\
["source_spans"]):$
                reconstructed_content = "\\\\n".join(reconstructed_sl\
ices)$
                if reconstructed_content != chunk["content"]:$
                    errors.append($
                        f"chunk[{chunk_index}] content does not match\
 reconstructed source spans"$
                    )$
$

## Assistant

Confirmed. The source contains four backslashes, producing the literal characters `\n` instead of a newline.

Correct it with this guarded replacement:

```bash
./.venv/bin/python - <<'PY'
from pathlib import Path

path = Path("src/cics/corpus/chunk_manifest.py")
text = path.read_text()
old = 'reconstructed_content = "\\\\\\\\n".join(reconstructed_slices)'
new = 'reconstructed_content = "\\\\n".join(reconstructed_slices)'

if text.count(old) != 1:
    raise SystemExit(f"Expected exactly one faulty separator; found {text.count(old)}")

path.write_text(text.replace(old, new))
print("Corrected separator to a literal LF.")
PY
```

Then I'll verify the entire focused test suite.

## User

Expected exactly one faulty separator; found 0

## Assistant

My replacement pattern was over-escaped. The guard correctly prevented an unintended edit.

Let's inspect Python's exact representation of that line so the correction matches the file precisely:

```bash
./.venv/bin/python -c 'from pathlib import Path; print(repr(next(x for x in Path("src/cics/corpus/chunk_manifest.py").read_text().splitlines() if "reconstructed_content =" in x)))'
```

## User

'                reconstructed_content = "\\\\n".join(reconstructed_slices)'

## Assistant

The source has two backslashes where it needs one. This correction uses raw strings to avoid another escaping mismatch.

```bash
./.venv/bin/python - <<'PY'
from pathlib import Path

path = Path("src/cics/corpus/chunk_manifest.py")
text = path.read_text()

old = r'reconstructed_content = "\\n".join(reconstructed_slices)'
new = r'reconstructed_content = "\n".join(reconstructed_slices)'

if text.count(old) != 1:
    raise SystemExit(f"Expected one match; found {text.count(old)}")

path.write_text(text.replace(old, new))
print("Corrected: source slices are joined with a literal LF.")
PY
```

## User

Corrected: source slices are joined with a literal LF.

## Assistant

Now rerun the focused tests:

```bash
./.venv/bin/python -m pytest tests/unit/test_chunk_manifest.py -q
```

## User

................                                                                                                                                     [100%] \
**16 passed** in 0.97s\
&#x20;\
&#x20;

## Assistant

<badge color="success">16 passed</badge>

The newline reconstruction failure is resolved. All new lineage tests now pass, including multi-message reconstruction, invalid content, ordering, overlap, and Unicode offsets.

Next, run the full unit suite and whitespace check:

```bash
./.venv/bin/python -m pytest tests/unit -q && git diff --check
```

If both pass, I'll move directly into the contract and documentation review before implementing the chunker.

## User

.................................................................................................................................................... [ 64%] \
..................................................................................                                                                   [100%] \
**230 passed** in 5.54s\
&#x20;\
&#x20;

## Assistant

<badge color="success">230 passed</badge>

The full unit suite passes. `git diff --check` also passed, since the combined command completed without errors.

The next review is the chunk-manifest contract against the implementation, particularly:
- Whether repeated non-overlapping spans in one message are supported consistently.
- Whether source ordering is deterministic when messages share `source_order`.
- Whether empty manifests have a clearly defined lineage-validation result.
- Whether the documentation specifies the LF reconstruction rule and Unicode offset semantics.

Run:

```bash id="c3v5qm"
sed -n '300,520p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

I'll reconcile the contract and implementation before moving to the chunker.

## User

#### 8.3 `graph_edge_record_v1`

One edge record preserves each explicitly observed native relationship between graph endpoints. Edge records are separate from node records so relationships can retain their own type, source locator, ordering, and resolution state.

**Required fields**

```text
schema_id
schema_version
edge_id
document_id
relationship_type
source_endpoint
target_endpoint
edge_ordinal
source_locator
parser_id
parser_version
```

**Optional fields**

```text
native_edge_id
metadata
```

Each endpoint is an object with:

```text
native_node_id
node_id
resolution_status
candidate_node_ids
```

Endpoint semantics:

- `native_node_id` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails.
- `node_id` is the canonical graph-node ID when resolution is unique; otherwise it is null.
- `resolution_status` is one of `resolved`, `unresolved`, or `ambiguous`.
- `candidate_node_ids` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints.
- An unresolved or ambiguous endpoint does not invalidate or delete the edge.
- `relationship_type` preserves the native relationship semantics; it must not be silently rewritten as parent/child.
- `edge_ordinal` preserves deterministic source order within the containing document and is not identity.
- `edge_id` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship locator, relationship type, and native source/target endpoint identifiers when it is not. The locator must use stable source evidence and must not encode `edge_ordinal`.

The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constraints apply only to a declared tree projection/profile.


## 9. Source/document/message/graph manifests

Canonical intake produces the manifest families supported by the source format:

```text
sources_manifest.jsonl
documents_manifest.jsonl
messages_manifest.jsonl
conversation_graphs_manifest.jsonl
graph_nodes_manifest.jsonl
graph_edges_manifest.jsonl
```

The three graph manifests are conditional outputs. They are produced when the source format exposes conversation topology or explicit graph relationships. A source format without graph topology does not need empty graph manifests.

### Manifest responsibilities

- `sources_manifest.jsonl` registers original source objects.
- `documents_manifest.jsonl` identifies canonical logical documents derived from registered sources.
- `messages_manifest.jsonl` contains normalized message records.
- `conversation_graphs_manifest.jsonl` contains one graph envelope per document with graph topology.
- `graph_nodes_manifest.jsonl` contains every native graph node, including nodes without messages.
- `graph_edges_manifest.jsonl` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints.

A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topology and relationships observed in the source.

### Manifest metadata

Each manifest includes a companion metadata record or sidecar containing at least:

```text
manifest_schema_id
manifest_version
record_schema_id
record_count
manifest_hash
created_at_utc
producer_id
producer_version
input_manifest_refs
policy_hash
```

For the six intake manifest families, `manifest_id` uses the `mft_` namespace and the identity projection defined in the identity contract. `manifest_hash` is the BLAKE3 hash of the exact canonical JSONL bytes.

Each `input_manifest_refs` item contains `manifest_family`, `manifest_id`, and `manifest_hash`. The array is deterministically ordered by family, manifest ID, and hash.

For the source manifest, `input_manifest_refs` is empty because it is the registration boundary. Every derived manifest identifies its exact upstream manifest IDs and hashes.

The metadata sidecar is not included in the JSONL `manifest_hash`. Its creation timestamp and producer observations do not participate in `manifest_id`.

The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The graph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record.

## 10. `chunk_record_v1`

A chunk record is the canonical handoff between normalized source content and embedding generation.

### Required fields

```text
schema_id
schema_version
chunk_id
document_id
chunk_ordinal
source_spans
content
content_hash
chunker_id
chunker_version
chunk_policy_hash
```

### Optional fields

```text
source_id
language
section
entity_refs
token_count
character_count
metadata
```

### `source_spans`

`source_spans` is an ordered, non-empty array. Each span contains:

```text
message_id
start_offset
end_offset
```

For non-message source formats, a future schema version may permit a typed document/source-unit span object. The v1 chat path uses message IDs.

Offsets are defined against the canonical normalized message `content`, not raw file byte offsets.

### Semantics

- `chunk_id` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash.
- `chunk_ordinal` is a deterministic position inside one document build and is not identity.
- `content` is canonical retrieval/embedding text for the chunk.
- `section`, `language`, and `entity_refs` are descriptive/classification metadata and may not replace source provenance.

### Historical correction

The recovered R2 filename format:

```text
<stem>__<sourceid>__<language>_chunk_<index>.txt
```

is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative.

## 11. Chunk manifest
Canonical chunk output consists of two artifacts:

    chunks_manifest.jsonl
    chunks_manifest.meta.json

The JSONL file is the authoritative ordered sequence of `chunk_record_v1`
records. The sidecar conforms to `cics.chunk_manifest_metadata.v1`
(`chunk_manifest_metadata_v1.json`).

### Required metadata

    manifest_id
    manifest_schema_id
    manifest_version
    manifest_hash
    record_count
    record_schema_id
    source_manifest_id
    source_manifest_hash
    document_manifest_id
    document_manifest_hash
    message_manifest_id
    message_manifest_hash
    chunker_id
    chunker_version
    chunk_policy_hash
    created_at_utc

`manifest_schema_id` is `cics.chunks_manifest.v1`, `manifest_version` is `1`,
and `record_schema_id` is `cics.chunk_record.v1`. Manifest IDs use the `mft_`
namespace. Raw hashes are 64-character lowercase hexadecimal BLAKE3 digests.

The source, document, and message manifest IDs and hashes identify the exact
normalized input lineage. Graph, graph-node, and graph-edge manifests are
optional; graph context may be attached where useful but is not required for
formats without graph topology.

### Serialization and identity

Records are ordered by `(document_id, chunk_ordinal, chunk_id)`.
`manifest_hash` is the BLAKE3 digest of the exact canonical UTF-8 JSONL bytes;
`record_count` is the number of records in those bytes. The sidecar is not
included in that hash. The canonical serializer defines line termination.

`manifest_id` is produced by `chunk_manifest_id` and binds the manifest schema
ID/version, all three upstream manifest IDs and hashes, chunker ID/version,
chunk-policy hash, and chunk record schema ID. `created_at_utc` is required
metadata but excluded from identity. The output hash separately commits to
the exact serialized records.

### Validation and consumption

Consumers must use this manifest and sidecar, never recursively scan a chunk
directory. Validation checks the metadata and record schemas, record count,

## Assistant

The contract excerpt confirms two gaps: Section 10 does not define offset units or span reconstruction, and Section 11 does not yet state the lineage-validation boundary. The implementation currently uses Unicode code-point offsets and reconstructs chunk content by joining source slices with one LF. Those rules need to become explicit contract requirements.

Next, inspect the complete lineage validator so I can check its ordering and overlap rules against the contract:

```bash
sed -n '1,320p' src/cics/corpus/chunk_manifest.py
```
