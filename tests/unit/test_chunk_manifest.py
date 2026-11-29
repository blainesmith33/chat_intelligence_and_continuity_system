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
