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


def lineage_metadata(family, refs):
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
    unexpected = "messages" if "messages" not in required else "sources"
    refs.append(lineage_ref(unexpected, "f"))
    metadata = lineage_metadata(family, refs)
    with pytest.raises(ManifestValidationError, match="requires upstream families"):
        validate_manifest(metadata, b"", family)


def test_manifest_rejects_duplicate_upstream_family():
    refs = [
        lineage_ref("documents", "a"),
        lineage_ref("documents", "b"),
    ]
    metadata = lineage_metadata("messages", refs)
    with pytest.raises(ManifestValidationError, match="one reference per upstream family"):
        validate_manifest(metadata, b"", "messages")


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
