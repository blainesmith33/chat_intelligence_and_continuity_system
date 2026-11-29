import re

import pytest

from cics.provenance import (
    chunk_id,
    chunk_manifest_id,
    document_id_from_native,
    edge_id,
    embedding_build_id,
    message_id,
    new_artifact_id,
    node_id,
    source_id,
    validate_entity_id,
    validate_hash_id,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import manifest_id



def test_source_identity_depends_on_format_and_exact_bytes() -> None:
    payload = b'{"conversation":"same bytes"}'
    first = source_id("chatgpt_export_json", payload)
    second = source_id("chatgpt_export_json", payload)
    different_format = source_id("other_json", payload)

    assert first == second
    assert first != different_format
    assert re.fullmatch(r"src_[a-f0-9]{64}", first)


def test_native_document_identity_is_location_independent() -> None:
    first = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    second = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")

    assert first == second
    assert re.fullmatch(r"doc_[a-f0-9]{64}", first)


def test_graph_node_identity_is_stable_and_document_scoped() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")

    first = node_id(doc, "native-node-1")

    assert first == node_id(doc, "native-node-1")
    assert first != node_id(doc, "native-node-2")
    assert first != node_id(other_doc, "native-node-1")
    assert re.fullmatch(r"node_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="node") == first



def test_graph_edge_identity_is_stable_and_document_scoped() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "native-parent/children/0"},
        "edge_ordinal": 0,
    }

    first = edge_id(doc, **arguments)

    assert first == edge_id(doc, **arguments)
    assert first != edge_id(other_doc, **arguments)
    assert re.fullmatch(r"edge_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="edge") == first


def test_native_graph_edge_identity_survives_endpoint_resolution() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"},
        "edge_ordinal": 0,
        "native_edge_id": "native-edge-7",
    }

    assert edge_id(doc, **arguments) == edge_id(
        doc,
        **{**arguments, "source_locator": {"locator_type": "other", "value": "moved"}, "edge_ordinal": 9},
    )


def test_fallback_graph_edge_identity_binds_relationship_and_locator() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"},
        "edge_ordinal": 0,
    }

    first = edge_id(doc, **arguments)

    # Source order is preserved in the record, but is not part of edge identity.
    assert first == edge_id(doc, **{**arguments, "edge_ordinal": 1})
    assert first != edge_id(
        doc,
        **{
            **arguments,
            "source_locator": {"locator_type": "mapping_edge", "value": "edge/1"},
        },
    )
    assert first != edge_id(doc, **{**arguments, "relationship_type": "alternate"})



def test_graph_node_and_message_identities_are_distinct() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    native_id = "same-native-id"

    assert node_id(doc, native_id) != message_id(doc, native_id)


@pytest.mark.parametrize("invalid", ["", "   ", None, 123])
def test_graph_node_identity_rejects_invalid_native_ids(invalid: object) -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")

    with pytest.raises(ValueError):
        node_id(doc, invalid)


def test_graph_node_identity_rejects_non_document_identity() -> None:
    with pytest.raises(ValueError):
        node_id("msg_" + "0" * 64, "native-node-1")


def test_chunk_identity_binds_span_order_and_policy() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    msg1 = message_id(doc, "node-a")
    msg2 = message_id(doc, "node-b")
    content_hash = blake3_hex(b"hello world")
    policy_hash = blake3_hex(b"chunk policy")

    first = chunk_id(
        document_id=doc,
        source_spans=[
            {"message_id": msg1, "start_offset": 0, "end_offset": 5},
            {"message_id": msg2, "start_offset": 0, "end_offset": 5},
        ],
        content_hash=content_hash,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        chunk_policy_hash=policy_hash,
    )
    reordered = chunk_id(
        document_id=doc,
        source_spans=[
            {"message_id": msg2, "start_offset": 0, "end_offset": 5},
            {"message_id": msg1, "start_offset": 0, "end_offset": 5},
        ],
        content_hash=content_hash,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        chunk_policy_hash=policy_hash,
    )

    assert first != reordered
    assert re.fullmatch(r"chk_[a-f0-9]{64}", first)


def test_artifact_ids_are_assigned_and_namespaced() -> None:
    first = new_artifact_id()
    second = new_artifact_id()

    assert first != second
    assert re.fullmatch(r"art_[a-f0-9]{32}", first)


def test_entity_ids_are_declared_stable_keys() -> None:
    assert validate_entity_id("ent_project_cics") == "ent_project_cics"


def test_embedding_build_identity_binds_dtype() -> None:
    arguments = {
        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
        "model_id": "test-model",
        "model_revision": "revision-1",
        "vector_dimension": 1024,
        "vector_dtype": "float32",
        "embedding_policy_hash": blake3_hex(b"embedding policy"),
        "implementation_id": "cics.embedding",
        "implementation_version": "1",
    }

    float32_id = embedding_build_id(**arguments)
    repeated_id = embedding_build_id(**arguments)
    float64_id = embedding_build_id(
        **{**arguments, "vector_dtype": "float64"}
    )

    assert float32_id == repeated_id
    assert float32_id != float64_id
    assert re.fullmatch(r"emb_[a-f0-9]{64}", float32_id)

@pytest.mark.parametrize(
    "field",
    ["chunk_manifest_hash", "embedding_policy_hash"],
)
@pytest.mark.parametrize(
    "invalid_hash",
    [
        "",
        "a" * 63,
        "a" * 65,
        "A" * 64,
        "g" * 64,
        "emb_" + "a" * 64,
        None,
    ],
)
def test_embedding_build_identity_rejects_malformed_hashes(
    field: str,
    invalid_hash: object,
) -> None:
    arguments = {
        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
        "model_id": "test-model",
        "model_revision": "revision-1",
        "vector_dimension": 1024,
        "vector_dtype": "float32",
        "embedding_policy_hash": blake3_hex(b"embedding policy"),
        "implementation_id": "cics.embedding",
        "implementation_version": "1",
    }
    arguments[field] = invalid_hash

    with pytest.raises(ValueError):
        embedding_build_id(**arguments)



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

    first = manifest_id(**arguments)

    assert first == manifest_id(**arguments)
    assert re.fullmatch(r"mft_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="mft") == first


def test_manifest_identity_sorts_upstream_references() -> None:
    ref_a = {
        "manifest_family": "documents",
        "manifest_id": "mft_" + "a" * 64,
        "manifest_hash": blake3_hex(b"documents"),
    }
    ref_b = {
        "manifest_family": "sources",
        "manifest_id": "mft_" + "b" * 64,
        "manifest_hash": blake3_hex(b"sources"),
    }
    arguments = {
        "manifest_schema_id": "cics.messages_manifest",
        "manifest_version": "1",
        "record_schema_id": "message_record_v1",
        "manifest_hash": blake3_hex(b"messages"),
        "input_manifest_refs": [ref_a, ref_b],
        "policy_hash": blake3_hex(b"policy"),
    }

    assert manifest_id(**arguments) == manifest_id(
        **{**arguments, "input_manifest_refs": [ref_b, ref_a]}
    )


def test_manifest_identity_changes_with_lineage_or_policy() -> None:
    base = {
        "manifest_schema_id": "cics.messages_manifest",
        "manifest_version": "1",
        "record_schema_id": "message_record_v1",
        "manifest_hash": blake3_hex(b"messages"),
        "input_manifest_refs": [],
        "policy_hash": blake3_hex(b"policy"),
    }

    original = manifest_id(**base)
    changed_policy = manifest_id(
        **{**base, "policy_hash": blake3_hex(b"different policy")}
    )
    changed_lineage = manifest_id(
        **{
            **base,
            "input_manifest_refs": [{
                "manifest_family": "documents",
                "manifest_id": "mft_" + "a" * 64,
                "manifest_hash": blake3_hex(b"documents"),
            }],
        }
    )

    assert original != changed_policy
    assert original != changed_lineage


@pytest.mark.parametrize(
    "references",
    [
        [{"manifest_family": "sources", "manifest_id": "bad", "manifest_hash": "a" * 64}],
        [{"manifest_family": "", "manifest_id": "mft_" + "a" * 64, "manifest_hash": "a" * 64}],
        [{"manifest_family": "sources", "manifest_id": "mft_" + "a" * 64, "manifest_hash": "bad"}],
        [{"manifest_family": "sources", "manifest_id": "mft_" + "a" * 64}],
    ],
)
def test_manifest_identity_rejects_malformed_upstream_references(references) -> None:
    with pytest.raises(ValueError):
        manifest_id(
            manifest_schema_id="cics.messages_manifest",
            manifest_version="1",
            record_schema_id="message_record_v1",
            manifest_hash=blake3_hex(b"messages"),
            input_manifest_refs=references,
            policy_hash=blake3_hex(b"policy"),
        )
