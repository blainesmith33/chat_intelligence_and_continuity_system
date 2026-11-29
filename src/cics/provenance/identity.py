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
        "manifest_version": manifest_version,
        "record_schema_id": record_schema_id,
        "manifest_hash": manifest_hash,
        "input_manifest_refs": normalized_refs,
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


def validate_hash_id(value: str, *, expected_prefix: str | None = None) -> str:
    match = _HASH_ID_RE.fullmatch(value)
    if not match:
        raise ValueError(f"Invalid canonical hash ID: {value!r}")
    if expected_prefix is not None and match.group(1) != expected_prefix:
        raise ValueError(f"Expected {expected_prefix}_ ID, got {value!r}")
    return value


def validate_artifact_id(value: str) -> str:
    if not _ARTIFACT_ID_RE.fullmatch(value):
        raise ValueError(f"Invalid artifact ID: {value!r}")
    return value


def validate_entity_id(value: str) -> str:
    if not _ENTITY_ID_RE.fullmatch(value):
        raise ValueError(f"Invalid governed entity ID: {value!r}")
    return value
