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
