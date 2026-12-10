from cics.corpus import (
    CorpusValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_corpus,
)
from cics.corpus.manifest import MANIFEST_FAMILIES
from cics.provenance import (
    blake3_hex,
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
        "content_hash": blake3_hex(b"fixture"),
        "source_locator": LOCATOR,
        "parser_id": "test-parser",
        "parser_version": "1.0",
        "metadata": {"recipient": "all", "source_content": {"content_type": "text"}},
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


def replace_family_records(manifests, family, records):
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
        assert any("references missing message" in error for error in exc.errors)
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
    edges[0]["edge_id"] = edge_id(
        edges[0]["document_id"],
        relationship_type=edges[0]["relationship_type"],
        source_native_node_id=edges[0]["source_endpoint"]["native_node_id"],
        target_native_node_id="ambiguous-native-id",
        source_locator=edges[0]["source_locator"],
        edge_ordinal=edges[0]["edge_ordinal"],
    )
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


def test_rejects_multiple_roots_for_chatgpt_mapping_tree():
    manifests = build_corpus(source_format="chatgpt_export_json")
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

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any("exactly one root" in error.lower() for error in exc.errors)
    else:
        raise AssertionError("Expected mapping-tree root validation failure")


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

def test_rejects_duplicate_message_source_order():
    manifests = build_corpus()
    messages = records_for(manifests, "messages")
    second = dict(messages[0])
    second["message_id"] = message_id(
        second["document_id"], "message-2"
    )
    second["source_locator"] = {
        "locator_type": "test",
        "value": "fixture-2",
    }
    messages.append(second)
    replace_family_records(manifests, "messages", messages)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any(
            "non-unique or non-contiguous source_order" in error
            for error in exc.errors
        )
    else:
        raise AssertionError("Expected duplicate source_order failure")


def test_rejects_gapped_message_source_order():
    manifests = build_corpus()
    messages = records_for(manifests, "messages")
    second = dict(messages[0])
    second["message_id"] = message_id(
        second["document_id"], "message-2"
    )
    second["source_order"] = 2
    second["source_locator"] = {
        "locator_type": "test",
        "value": "fixture-2",
    }
    messages.append(second)
    replace_family_records(manifests, "messages", messages)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any(
            "non-unique or non-contiguous source_order" in error
            for error in exc.errors
        )
    else:
        raise AssertionError("Expected gapped source_order failure")


def test_rejects_nonzero_starting_message_source_order():
    manifests = build_corpus()
    messages = records_for(manifests, "messages")
    messages[0]["source_order"] = 1
    replace_family_records(manifests, "messages", messages)

    try:
        validate_corpus(manifests)
    except CorpusValidationError as exc:
        assert any(
            "non-unique or non-contiguous source_order" in error
            for error in exc.errors
        )
    else:
        raise AssertionError("Expected non-zero starting source_order failure")
