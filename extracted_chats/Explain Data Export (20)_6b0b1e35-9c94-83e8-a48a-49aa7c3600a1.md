# Explain Data Export (20)

- Conversation ID: `6b0b1e35-9c94-83e8-a48a-49aa7c3600a1`
- Exported: 2026-12-08T21:54:39.315Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The consolidation documents establish a clear boundary: **CICS contract consolidation comes before donor-code promotion or pipeline implementation.** The current checkout has already moved beyond the original design document's stated gate because `src/cics/config/` and `src/cics/provenance/` now exist. That makes it important to verify whether the implemented foundations satisfy the contracts—not assume they do.

There are also two documentation details to reconcile later:

- `CICS_IMPLEMENTATION_STATUS.md` describes evidence only through August 25, 2026.
- The README references `chat_archives/cics_raw_chats/`, while the current repository inventory shows `extracted_chats/`.

Neither is a reason to change anything yet.

**Next: inspect the actual identity and configuration implementation alongside its tests.** These are the first dependencies in the documented consolidation order.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && \
printf '%s\n' '=== IDENTITY ===' && cat src/cics/provenance/identity.py && \
printf '%s\n' '=== HASHING ===' && cat src/cics/provenance/hashing.py && \
printf '%s\n' '=== CONFIG MODELS ===' && cat src/cics/config/models.py && \
printf '%s\n' '=== CONFIG LOADER ===' && cat src/cics/config/loader.py && \
printf '%s\n' '=== IDENTITY TESTS ===' && cat tests/unit/test_identity.py && \
printf '%s\n' '=== CONFIG TESTS ===' && cat tests/unit/test_config.py
```

I’m keeping this read-only. Once we establish what these foundations actually guarantee, we can reconcile the schemas and export model against them and identify the remaining contract decisions.

## User

=== IDENTITY ===
from __future__ import annotations

import re
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from .hashing import blake3_hex, canonical_json_bytes


_HASH_ID_PREFIXES = {"src", "doc", "msg", "chk", "emb"}
_HASH_ID_RE = re.compile(r"^(src|doc|msg|chk|emb)_[a-f0-9]{64}$")
_ARTIFACT_ID_RE = re.compile(r"^art_[a-f0-9]{32}$")
_ENTITY_ID_RE = re.compile(r"^ent_[a-z0-9][a-z0-9._-]*$")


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
    embedding_policy_hash: str,
    implementation_id: str,
    implementation_version: str,
) -> str:
    if vector_dimension <= 0:
        raise ValueError("vector_dimension must be > 0")
    projection = {
        "chunk_manifest_hash": chunk_manifest_hash,
        "model_id": model_id,
        "model_revision": model_revision,
        "vector_dimension": vector_dimension,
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
=== HASHING ===
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import blake3


HASH_HEX_LENGTH = 64


def blake3_hex(data: bytes) -> str:
    return blake3.blake3(data).hexdigest()


def hash_file(path: str | Path, *, chunk_size: int = 1024 * 1024) -> str:
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_file():
        raise ValueError(f"Not a file: {resolved}")

    digest = blake3.blake3()
    with resolved.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize a policy/identity projection deterministically.

    Record manifests use their schema-defined field order. This helper is for
    hash projections whose contract declares object-key order insignificant.
    """

    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def hash_canonical_json(value: Any) -> str:
    return blake3_hex(canonical_json_bytes(value))
=== CONFIG MODELS ===
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PathsConfig:
    data_root: Path
    runtime_root: Path


@dataclass(frozen=True)
class ArtifactsConfig:
    staging_root: Path
    committed_root: Path


@dataclass(frozen=True)
class CorpusConfig:
    manifests_root: Path


@dataclass(frozen=True)
class ChunkingConfig:
    chunker_id: str
    chunker_version: str


@dataclass(frozen=True)
class EmbeddingsConfig:
    model_id: str
    model_revision: str | None
    vector_dimension: int
    vector_dtype: str
    device: str
    normalize: bool


@dataclass(frozen=True)
class VectorStoreConfig:
    provider: str
    host: str
    port: int
    collection_logical_name: str
    distance_metric: str


@dataclass(frozen=True)
class RegistryConfig:
    policy_path: Path


@dataclass(frozen=True)
class RuntimeConfig:
    checkpoint_root: Path
    log_root: Path


@dataclass(frozen=True)
class CICSConfig:
    paths: PathsConfig
    artifacts: ArtifactsConfig
    corpus: CorpusConfig
    chunking: ChunkingConfig
    embeddings: EmbeddingsConfig
    vector_store: VectorStoreConfig
    registry: RegistryConfig
    runtime: RuntimeConfig

    def processing_policy_projection(self) -> dict[str, object]:
        """Return only output-semantic settings suitable for canonical hashing.

        Deployment paths, hosts, ports, device selection, checkpoints, and logs
        are deliberately excluded.
        """

        return {
            "chunking": {
                "chunker_id": self.chunking.chunker_id,
                "chunker_version": self.chunking.chunker_version,
            },
            "embeddings": {
                "model_id": self.embeddings.model_id,
                "model_revision": self.embeddings.model_revision,
                "vector_dimension": self.embeddings.vector_dimension,
                "vector_dtype": self.embeddings.vector_dtype,
                "normalize": self.embeddings.normalize,
            },
            "vector_store": {
                "distance_metric": self.vector_store.distance_metric,
            },
        }
=== CONFIG LOADER ===
from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any, Mapping

from .models import (
    ArtifactsConfig,
    ChunkingConfig,
    CICSConfig,
    CorpusConfig,
    EmbeddingsConfig,
    PathsConfig,
    RegistryConfig,
    RuntimeConfig,
    VectorStoreConfig,
)


class ConfigError(ValueError):
    """Raised when deployment configuration violates the canonical contract."""


_TOP_LEVEL_KEYS = {
    "paths",
    "artifacts",
    "corpus",
    "chunking",
    "embeddings",
    "vector_store",
    "registry",
    "runtime",
}

_SECTION_KEYS = {
    "paths": {"data_root", "runtime_root"},
    "artifacts": {"staging_root", "committed_root"},
    "corpus": {"manifests_root"},
    "chunking": {"chunker_id", "chunker_version"},
    "embeddings": {
        "model_id",
        "model_revision",
        "vector_dimension",
        "vector_dtype",
        "device",
        "normalize",
    },
    "vector_store": {
        "provider",
        "host",
        "port",
        "collection_logical_name",
        "distance_metric",
    },
    "registry": {"policy_path"},
    "runtime": {"checkpoint_root", "log_root"},
}


def _reject_unknown_keys(data: Mapping[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ConfigError(f"Unknown configuration keys in {where}: {unknown}")


def _require_section(data: Mapping[str, Any], section: str) -> Mapping[str, Any]:
    value = data.get(section)
    if not isinstance(value, Mapping):
        raise ConfigError(f"Missing or invalid [{section}] configuration section")
    _reject_unknown_keys(value, _SECTION_KEYS[section], f"[{section}]")
    return value


def _require_str(section: Mapping[str, Any], key: str, where: str) -> str:
    value = section.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}.{key} must be a non-empty string")
    return value


def _optional_str(section: Mapping[str, Any], key: str, where: str) -> str | None:
    value = section.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}.{key} must be null/omitted or a non-empty string")
    return value


def _require_int(section: Mapping[str, Any], key: str, where: str, *, minimum: int = 0) -> int:
    value = section.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ConfigError(f"{where}.{key} must be an integer >= {minimum}")
    return value


def _require_bool(section: Mapping[str, Any], key: str, where: str) -> bool:
    value = section.get(key)
    if not isinstance(value, bool):
        raise ConfigError(f"{where}.{key} must be a boolean")
    return value


def _resolve_path(raw: str, base_dir: Path) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = base_dir / path
    return path.resolve()


def _path(section: Mapping[str, Any], key: str, where: str, base_dir: Path) -> Path:
    return _resolve_path(_require_str(section, key, where), base_dir)


def load_config(path: str | Path | None = None) -> CICSConfig:
    """Load strict TOML deployment configuration.

    If *path* is omitted, ``CICS_CONFIG`` selects the deployment file. There is
    intentionally no fallback to a historical ``~/cics`` or machine-specific
    directory.
    """

    selected = Path(path).expanduser() if path is not None else None
    if selected is None:
        env_value = os.environ.get("CICS_CONFIG")
        if not env_value:
            raise ConfigError("No configuration path supplied and CICS_CONFIG is unset")
        selected = Path(env_value).expanduser()

    selected = selected.resolve()
    if not selected.is_file():
        raise ConfigError(f"Configuration file not found: {selected}")

    try:
        with selected.open("rb") as handle:
            raw = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML in {selected}: {exc}") from exc

    if not isinstance(raw, Mapping):
        raise ConfigError("Configuration root must be a TOML table")

    _reject_unknown_keys(raw, _TOP_LEVEL_KEYS, "root")
    missing_sections = sorted(_TOP_LEVEL_KEYS - set(raw))
    if missing_sections:
        raise ConfigError(f"Missing required configuration sections: {missing_sections}")

    base_dir = selected.parent

    paths = _require_section(raw, "paths")
    artifacts = _require_section(raw, "artifacts")
    corpus = _require_section(raw, "corpus")
    chunking = _require_section(raw, "chunking")
    embeddings = _require_section(raw, "embeddings")
    vector_store = _require_section(raw, "vector_store")
    registry = _require_section(raw, "registry")
    runtime = _require_section(raw, "runtime")

    return CICSConfig(
        paths=PathsConfig(
            data_root=_path(paths, "data_root", "paths", base_dir),
            runtime_root=_path(paths, "runtime_root", "paths", base_dir),
        ),
        artifacts=ArtifactsConfig(
            staging_root=_path(artifacts, "staging_root", "artifacts", base_dir),
            committed_root=_path(artifacts, "committed_root", "artifacts", base_dir),
        ),
        corpus=CorpusConfig(
            manifests_root=_path(corpus, "manifests_root", "corpus", base_dir),
        ),
        chunking=ChunkingConfig(
            chunker_id=_require_str(chunking, "chunker_id", "chunking"),
            chunker_version=_require_str(chunking, "chunker_version", "chunking"),
        ),
        embeddings=EmbeddingsConfig(
            model_id=_require_str(embeddings, "model_id", "embeddings"),
            model_revision=_optional_str(embeddings, "model_revision", "embeddings"),
            vector_dimension=_require_int(embeddings, "vector_dimension", "embeddings", minimum=1),
            vector_dtype=_require_str(embeddings, "vector_dtype", "embeddings"),
            device=_require_str(embeddings, "device", "embeddings"),
            normalize=_require_bool(embeddings, "normalize", "embeddings"),
        ),
        vector_store=VectorStoreConfig(
            provider=_require_str(vector_store, "provider", "vector_store"),
            host=_require_str(vector_store, "host", "vector_store"),
            port=_require_int(vector_store, "port", "vector_store", minimum=1),
            collection_logical_name=_require_str(
                vector_store, "collection_logical_name", "vector_store"
            ),
            distance_metric=_require_str(vector_store, "distance_metric", "vector_store"),
        ),
        registry=RegistryConfig(
            policy_path=_path(registry, "policy_path", "registry", base_dir),
        ),
        runtime=RuntimeConfig(
            checkpoint_root=_path(runtime, "checkpoint_root", "runtime", base_dir),
            log_root=_path(runtime, "log_root", "runtime", base_dir),
        ),
    )
=== IDENTITY TESTS ===
import re

from cics.provenance import (
    chunk_id,
    document_id_from_native,
    message_id,
    new_artifact_id,
    source_id,
    validate_entity_id,
)
from cics.provenance.hashing import blake3_hex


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
=== CONFIG TESTS ===
from pathlib import Path

import pytest

from cics.config import ConfigError, load_config


VALID_CONFIG = """
[paths]
data_root = "data"
runtime_root = "runtime"

[artifacts]
staging_root = "runtime/artifacts/staging"
committed_root = "runtime/artifacts/committed"

[corpus]
manifests_root = "runtime/manifests"

[chunking]
chunker_id = "cics.chat_chunker"
chunker_version = "1"

[embeddings]
model_id = "nomic-ai/nomic-embed-text-v1.5"
vector_dimension = 768
vector_dtype = "float32"
device = "cpu"
normalize = false

[vector_store]
provider = "qdrant"
host = "127.0.0.1"
port = 6333
collection_logical_name = "chat_rag"
distance_metric = "cosine"

[registry]
policy_path = "config/registry_policy.json"

[runtime]
checkpoint_root = "runtime/checkpoints"
log_root = "runtime/logs"
"""


def test_relative_paths_resolve_against_config_file(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")

    config = load_config(config_path)

    assert config.paths.data_root == (tmp_path / "data").resolve()
    assert config.runtime.log_root == (tmp_path / "runtime/logs").resolve()


def test_unknown_keys_fail_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG + "\n[paths.extra]\nfoo = 'bar'\n", encoding="utf-8")

    with pytest.raises(ConfigError):
        load_config(config_path)


def test_no_hidden_default_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CICS_CONFIG", raising=False)
    with pytest.raises(ConfigError):
        load_config(None)
(deck@ExosSteamDeck chat_intelligence_and_continuity_system)$

## Assistant

The current foundations are a meaningful step beyond the August reconstruction baseline. They already implement several of the required portability rules:

- **Source identity** hashes the source format and exact source bytes. It does not depend on where the export is stored.
- **Document identity** can derive from native identifiers or a versioned canonical fingerprint.
- **Message identity** is scoped to a document and a deterministic locator.
- **Chunk identity** binds the document, ordered source spans, content hash, chunker identity/version, and policy hash.
- **Embedding build identity** accounts for the chunk manifest, model, revision, dimension, and embedding policy.
- **Configuration** is external TOML, resolves relative paths against the config file, rejects unknown keys, and has no hidden machine-specific fallback.

There are still contract questions to settle before treating these as canonical:

1. `embedding_build_id()` checks that hash inputs are nonempty strings, but does not validate their format as hashes.
2. `message_id()` accepts a generic locator. We need to decide whether the ChatGPT export's graph-node ID, nested message ID, or both have distinct identity roles. They must not be conflated.
3. Artifact IDs are random UUIDs, unlike deterministic source/document/chunk IDs. That may be appropriate for lifecycle-managed artifacts, but it needs to be explicit.
4. Entity IDs are governed slugs, not content-derived identities. Their stability therefore depends on registry policy.
5. The configuration's processing-policy projection needs to be checked against the actual schema and manifest contracts; otherwise a setting that changes output could be omitted from a build identity.

No implementation changes are warranted yet.

**Next: inspect all nine schemas and their tests.** This is where we can identify mismatches between the current identity/configuration foundations and the data contracts they are supposed to support.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && \
for f in schemas/*.json; do
    printf '\n=== %s ===\n' "$f"
    cat "$f"
done && \
printf '\n=== SCHEMA TESTS ===\n' && cat tests/unit/test_schemas.py
```

The important contracts to reconcile are source, document, message, chunk, embedding manifest, and vector payload. We should pay particular attention to preserving the ChatGPT export's graph structure and native identifiers rather than flattening it into generic document text.

## User

\=== schemas/artifact_event_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Event v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_event.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "event_id": {"type": "string", "minLength": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "event_type": {"enum": ["STAGED", "APPROVED", "REJECTED", "PROMOTED", "CONTENT_REVISED", "DELETED_FROM_STAGING", "DELETED_FROM_COMMITTED", "PURGED"]}, \
&#x20;   "occurred_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "actor": {"type": "string", "minLength": 1}, \
&#x20;   "from_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "to_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "reason": {"type": "string"}, \
&#x20;   "revision": {"type": "integer", "minimum": 1}, \
&#x20;   "previous_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "operation_metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "event_id", "artifact_id", "event_type", "occurred_at_utc", "actor", "from_status", "to_status", "content_hash\
"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/artifact_metadata_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Metadata v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_metadata.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "status": {"enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED"]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "created_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "created_by": {"type": "string", "minLength": 1}, \
&#x20;   "current_revision": {"type": "integer", "minimum": 1}, \
&#x20;   "filename": {"type": "string", "minLength": 1}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "staging_locator": {"type": ["string", "null"]}, \
&#x20;   "committed_locator": {"type": ["string", "null"]}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "artifact_id", "status", "content_hash", "created_at_utc", "created_by", "current_revision"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/chunk_record_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Chunk Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.chunk_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "source_spans": { \
&#x20;     "type": "array", \
&#x20;     "minItems": 1, \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["message_id", "start_offset", "end_offset"], \
&#x20;       "properties": { \
&#x20;         "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;         "start_offset": {"type": "integer", "minimum": 0}, \
&#x20;         "end_offset": {"type": "integer", "minimum": 0} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "chunker_id": {"type": "string", "minLength": 1}, \
&#x20;   "chunker_version": {"type": "string", "minLength": 1}, \
&#x20;   "chunk_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "token_count": {"type": "integer", "minimum": 0}, \
&#x20;   "character_count": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "content_hash", "chunker_id", "chunker\_\
version", "chunk_policy_hash"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/document_record_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Document Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.document_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "document_type": {"type": "string", "minLength": 1}, \
&#x20;   "parser_id": {"type": "string", "minLength": 1}, \
&#x20;   "parser_version": {"type": "string", "minLength": 1}, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": {"type": "string", "minLength": 1}, \
&#x20;       "value": {"type": "string", "minLength": 1} \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "native_document_id": {"type": "string", "minLength": 1}, \
&#x20;   "title": {"type": "string"}, \
&#x20;   "created_at": {"type": "string", "format": "date-time"}, \
&#x20;   "updated_at": {"type": "string", "format": "date-time"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "document_id", "source_id", "document_type", "parser_id", "parser_version", "source_locator"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/embedding_manifest_record_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Embedding Manifest Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.embedding_manifest_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
&#x20;   "row_index": {"type": "integer", "minimum": 0}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "vector_dimension": {"type": "integer", "minimum": 1}, \
&#x20;   "vector_dtype": {"enum": ["float32", "float64"]}, \
&#x20;   "model_id": {"type": "string", "minLength": 1}, \
&#x20;   "embedding_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "model_revision": {"type": ["string", "null"]}, \
&#x20;   "vector_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "embedding_build_id", "row_index", "chunk_id", "vector_dimension", "vector_dtype", "model_id", "embedding_poli\
cy_hash"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/entity_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Entity v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.entity.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "entity_id": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, \
&#x20;   "entity_type": {"enum": ["formal_project", "candidate_idea", "subsystem", "corpus_section", "non_project_corpus", "archive_bucket", "infrastructure_comp\
onent"]}, \
&#x20;   "canonical_name": {"type": "string", "minLength": 1}, \
&#x20;   "authority_level": {"enum": ["authoritative", "supporting", "inferred"]}, \
&#x20;   "status": {"enum": ["active", "archived", "candidate", "subsystem", "non_project", "unknown"]}, \
&#x20;   "evidence_refs": { \
&#x20;     "type": "array", \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["ref_type", "ref", "role"], \
&#x20;       "properties": { \
&#x20;         "ref_type": {"enum": ["source_id", "document_id", "chunk_id", "repository", "folder_policy", "project_index", "charter", "manual_decision"]}, \
&#x20;         "ref": {"type": "string", "minLength": 1}, \
&#x20;         "role": {"type": "string", "minLength": 1} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "aliases": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "parent_entity_id": {"type": ["string", "null"], "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, \
&#x20;   "related_entity_ids": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"}, \
&#x20;   "policy_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "entity_id", "entity_type", "canonical_name", "authority_level", "status", "evidence_refs"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/message_record_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Message Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.message_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "source_order": {"type": "integer", "minimum": 0}, \
&#x20;   "role": {"type": "string", "minLength": 1}, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_locator": { \
&#x20;     "type": "object", \
&#x20;     "required": ["locator_type", "value"], \
&#x20;     "properties": { \
&#x20;       "locator_type": {"type": "string", "minLength": 1}, \
&#x20;       "value": {"type": "string", "minLength": 1} \
&#x20;     }, \
&#x20;     "additionalProperties": false \
&#x20;   }, \
&#x20;   "parser_id": {"type": "string", "minLength": 1}, \
&#x20;   "parser_version": {"type": "string", "minLength": 1}, \
&#x20;   "native_message_id": {"type": "string", "minLength": 1}, \
&#x20;   "created_at": {"type": "string", "format": "date-time"}, \
&#x20;   "author_name": {"type": "string"}, \
&#x20;   "content_type": {"type": "string", "minLength": 1}, \
&#x20;   "parent_message_id": {"type": ["string", "null"], "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;   "branch_id": {"type": ["string", "null"]}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "message_id", "document_id", "source_order", "role", "content", "content_hash", "source_locator", "parser_id",\
&#x20;"parser_version"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/source_record_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Source Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.source_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "source_format": {"type": "string", "minLength": 1}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "byte_length": {"type": "integer", "minimum": 0}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "observed_name": {"type": "string", "minLength": 1}, \
&#x20;   "created_at_source": {"type": "string", "format": "date-time"}, \
&#x20;   "registration_notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "source_id", "source_format", "content_hash", "byte_length"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\=== schemas/vector_payload_v1.json === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Vector Payload v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.vector_payload.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_manifest_id": {"type": "string", "minLength": 1}, \
&#x20;   "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "text": {"type": "string"}, \
&#x20;   "content_ref": {"type": "string", "minLength": 1}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "message_ids": {"type": "array", "items": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, "uniqueItems": true}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_manifest_id", "embedding_build_id", "content_hash"], \
&#x20; "additionalProperties": false, \
&#x20; "anyOf": [{"required": ["text"]}, {"required": ["content_ref"]}] \
} \
&#x20;\
\=== SCHEMA TESTS === \
import json \
from pathlib import Path \
&#x20;\
from jsonschema import Draft202012Validator \
&#x20;\
&#x20;\
SCHEMA_ROOT = Path(\_\_file\_\_).resolve().parents[2] / "schemas" \
EXPECTED_SCHEMAS = { \
&#x20;   "source_record_v1.json", \
&#x20;   "document_record_v1.json", \
&#x20;   "message_record_v1.json", \
&#x20;   "chunk_record_v1.json", \
&#x20;   "embedding_manifest_record_v1.json", \
&#x20;   "vector_payload_v1.json", \
&#x20;   "artifact_metadata_v1.json", \
&#x20;   "artifact_event_v1.json", \
&#x20;   "entity_v1.json", \
} \
&#x20;\
&#x20;\
def test_required_schema_family_exists() -> None: \
&#x20;   actual = {path.name for path in SCHEMA_ROOT.glob("\*.json")} \
&#x20;   assert EXPECTED_SCHEMAS <= actual \
&#x20;\
&#x20;\
def test_schema_family_is_valid_draft_2020_12() -> None: \
&#x20;   for path in sorted(SCHEMA_ROOT.glob("\*.json")): \
&#x20;       schema = json.loads(path.read_text(encoding="utf-8")) \
&#x20;       Draft202012Validator.check_schema(schema) \
&#x20;       assert schema["additionalProperties"] is False \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The schema family is present and structurally valid by design, but the current tests only check that the files exist, that each schema is valid JSON Schema Draft 2020-12, and that root-level additional properties are rejected. They do **not** test whether real ChatGPT export records can be represented without losing information.

Several important contract gaps are already visible.

### 1. The message schema is not yet sufficient for the ChatGPT graph

The export's graph node has its own node ID, parent node ID, and ordered child node IDs. The nested message has a separate native message ID, author, channel, recipient, status, timestamps, content, and metadata.

The current message record has `parent_message_id` and `branch_id`, but no explicit representation of:
- Native graph node ID.
- Parent graph node ID.
- Ordered child graph node IDs.
- Current-node relationship at the conversation/document level.
- Channel, recipient, status, update timestamp, and raw source-object preservation.

Those are not optional details for a continuity corpus. We must preserve the original graph, including branches and non-rendered message types, independently of any readable transcript.

### 2. Source and document records need a clearer distinction

The source record identifies exact source bytes. The document record identifies a parsed document within that source. That is a sound separation.

However, the schema does not yet explicitly bind a document's native identity to its source format and native object type, nor does it define how parser/canonicalization versions affect reproducibility.

### 3. Chunk and vector contracts need reconciliation

The chunk ID function hashes ordered source spans and policy, but the chunk schema does not enforce:
- `end_offset` greater than `start_offset`.
- Source-span message IDs belonging to the declared document.
- `content_hash` matching the actual content.
- The meaning and uniqueness scope of `chunk_ordinal`.

The vector payload also allows either text or a content reference, but does not establish how a retrieval hit resolves to the exact canonical chunk record and its original source evidence.

### 4. Embedding manifest records are row-level, not a complete build manifest

The schema records row index, chunk ID, model, dimension, and vector metadata. It does not by itself guarantee:
- One unique row per chunk.
- No duplicate row indexes.
- Complete coverage of the chunk manifest.
- A stable manifest hash and row ordering.
- The vector file or storage artifact's integrity.

Those guarantees belong partly in a build-level manifest and partly in validation logic.

### 5. Artifact and entity contracts are separate concerns

The artifact schemas provide a useful lifecycle starting point. The event schema's `event_id`, however, is not tied to the deterministic identity scheme or a defined event-ID policy. Entity IDs are governed keys, which is consistent with the intended authority model, but the schema does not establish the evidence rules that make an entity authoritative.

These are findings, not a proposed rewrite. I would keep the current schemas intact until we finish reconciling them with the export's actual data model.

**Next: reconcile the existing written contracts.** We already have the export's verified source structure and the proposed Export Domain Model. I want to compare those against the schema and manifest contract before proposing any field changes.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && \
printf '%s\n' '=== SCHEMA AND MANIFEST CONTRACT ===' && cat docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md && \
printf '%s\n' '=== EXPORT DOMAIN MODEL ===' && cat docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md && \
printf '%s\n' '=== RAG BOUNDARY DECISION ===' && cat docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md
```

The key decision is how CICS represents the original export graph as its authoritative conversation record, while keeping generic chunking, embedding, vector storage, and retrieval in the separate RAG system. We should settle that boundary before changing schemas or writing an importer.

## User

=== SCHEMA AND MANIFEST CONTRACT ===
# CICS Schema and Manifest Contract

Status: reconstruction/consolidation design gate  
Prepared: 2026-08-25  
Basis: `CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md`, recovered R1/R2/R3 schemas and manifests, and `CICS_CANONICAL_SOURCE_TREE_DESIGN.md`

This document resolves the cross-module record and manifest contracts required before recovered donor code may be promoted into canonical `src/`.

It does **not** implement ingestion, chunking, embeddings, Qdrant, retrieval, artifact services, or registry construction. It defines the records those implementations must consume and produce.

## 1. Contract objectives

The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3:

- source identity inferred from filesystem paths;
- document identity changing when a corpus moves;
- independently sorted directory scans defining downstream row correspondence;
- chunk identity encoded only in filenames;
- embedding matrices with no durable row-to-chunk manifest;
- vector loader/query disagreement over `chunk_id` type and meaning;
- artifact state stored only in mutable sidecars without an append-only event model;
- entity IDs regenerated from display names;
- corpus taxonomies embedded directly in validation code;
- generated runtime state being mistaken for authoritative source records.

The canonical rule is:

> **Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, filenames, array position, or mutable display names.**

## 2. Schema family

Canonical CICS requires the following schema family before source promotion:

```text
schemas/
├── source_record_v1.json
├── document_record_v1.json
├── message_record_v1.json
├── chunk_record_v1.json
├── embedding_manifest_record_v1.json
├── vector_payload_v1.json
├── artifact_metadata_v1.json
├── artifact_event_v1.json
└── entity_v1.json
```

The source-tree design previously used broader placeholder names such as `corpus_metadata_v1.json`. This contract refines that placeholder into distinct source/document/message records because one schema cannot safely represent all three identity layers.

Actual schema files are created only after this contract is accepted as the canonical field definition.

## 3. Schema conventions

All canonical record schemas must follow these rules:

- explicit `schema_id` field;
- explicit `schema_version` integer;
- `additionalProperties: false` unless a future schema explicitly documents an extension object;
- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract;
- content hashes serialized separately from logical IDs;
- no required machine-specific absolute path field;
- timestamps, where present, use UTC RFC 3339 / ISO-8601 form;
- arrays whose order is semantically meaningful preserve order explicitly;
- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing;
- nullable fields are explicit rather than represented by missing/ambiguous sentinel strings;
- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation.

A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change.

## 4. Canonical serialization and manifest hashing

Canonical manifests use UTF-8 JSON Lines (`.jsonl`) unless a later component contract explicitly requires another representation.

Canonical JSONL serialization rules:

- UTF-8, no BOM;
- one JSON object per line;
- `\n` newline;
- fixed canonical field order per record type;
- compact separators `,` and `:`;
- no insignificant whitespace;
- deterministic array ordering where the array is defined as order-insensitive;
- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding;
- exactly one trailing newline at end of file.

`manifest_hash` is BLAKE3 over the exact canonical manifest bytes.

A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.

## 5. Manifest ordering rule

Filesystem path sorting is rejected as canonical ordering.

For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:

- source manifest: `source_id`;
- document manifest: `document_id`;
- message manifest: `(document_id, source_order, message_id)`;
- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
- entity registry: `entity_id`.

`source_order`, `chunk_ordinal`, and `row_index` are operational sequence fields. They never replace canonical identity.

## 6. `source_record_v1`

A source record represents one immutable registered input object.

### Required fields

```text
schema_id
schema_version
source_id
source_format
content_hash
byte_length
```

### Optional fields

```text
media_type
observed_name
created_at_source
registration_notes
```

### Semantics

- `source_id` follows the content-addressed source rule in the identity contract.
- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
- `observed_name` may record the filename presented at registration but is not identity or location authority.
- `byte_length` is the exact registered byte count.

### Explicit exclusions

The canonical source record does not require:

- absolute path;
- machine name;
- mount point;
- import working directory;
- current storage URI.

Those belong in a deployment/provenance locator ledger outside the portable manifest hash.

## 7. `document_record_v1`

A document record represents a logical parsed unit from a source, normally one conversation for ChatGPT data.

### Required fields

```text
schema_id
schema_version
document_id
source_id
document_type
parser_id
parser_version
source_locator
```

### Optional fields

```text
native_document_id
title
created_at
updated_at
content_hash
metadata
```

### `source_locator`

`source_locator` is a structured source-local locator sufficient to find the logical document inside the registered source. It may contain native mapping/object keys or source-local indices, but not an absolute filesystem path.

### Semantics

- `document_id` follows the native-ID-preferred/fallback rule already established.
- `native_document_id`, when present, preserves the provider/export identifier verbatim.
- parser identity/version is required because parser behavior can change normalized interpretation without altering raw source bytes.
- `content_hash`, when present, hashes the canonical normalized document representation, not the raw source file.

## 8. `message_record_v1`

A message record is the normalized source unit used to preserve chat role, order, timestamps, and source traceability before chunking.

### Required fields

```text
schema_id
schema_version
message_id
document_id
source_order
role
content
content_hash
source_locator
parser_id
parser_version
```

### Optional fields

```text
native_message_id
created_at
author_name
content_type
parent_message_id
branch_id
metadata
```

### Semantics

- `source_order` is deterministic within the normalized document view.
- `role` must use a controlled vocabulary defined by the parser/source-format contract; unknown provider-specific roles must not silently become `user` or `assistant`.
- `content_hash` hashes the canonical normalized message content.
- `source_locator` preserves enough source-local detail to trace the normalized message to the registered source.
- branch/mapping relationships may be preserved without forcing every source format into one tree model.

This schema exists specifically because the recovered chat chunker operated on flattened `.txt` input and did not preserve message-level roles/timestamps/spans.

## 9. Source/document/message manifests

Canonical intake produces three related manifests when the source format supports logical document/message parsing:

```text
sources_manifest.jsonl
documents_manifest.jsonl
messages_manifest.jsonl
```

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

For the source manifest, `input_manifest_refs` may be empty because it is the registration boundary.

For document/message manifests, upstream manifest hashes/IDs are explicit inputs.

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

Canonical chunk output is represented by:

```text
chunks_manifest.jsonl
chunks_manifest.meta.json
```

The metadata record requires:

```text
manifest_id
manifest_hash
record_count
record_schema_id
source_manifest_hash
document_manifest_hash
message_manifest_hash
chunker_id
chunker_version
chunk_policy_hash
created_at_utc
```

`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.

A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.

## 12. `embedding_manifest_record_v1`

The embedding manifest binds array rows to canonical chunk identity.

### Required fields

```text
schema_id
schema_version
embedding_build_id
row_index
chunk_id
vector_dimension
vector_dtype
model_id
embedding_policy_hash
```

### Optional fields

```text
model_revision
vector_content_hash
metadata
```

### Semantics

- `row_index` is zero-based and unique within one embedding build.
- `chunk_id` is the canonical identity of the exact chunk represented by that row.
- `vector_dimension` and `vector_dtype` must agree with the physical matrix.
- `model_id` is the canonical model identifier; `model_revision` is required when the model provider exposes a revision necessary for reproducibility.
- `vector_content_hash`, if enabled, hashes the canonical byte representation of that row and provides stronger matrix integrity checking.

## 13. Embedding manifest metadata

Embedding generation produces:

```text
embeddings.npy
embeddings_manifest.jsonl
embeddings_manifest.meta.json
```

The metadata record requires:

```text
embedding_build_id
record_count
chunk_manifest_id
chunk_manifest_hash
embedding_manifest_hash
model_id
model_revision
vector_dimension
vector_dtype
embedding_policy_hash
implementation_id
implementation_version
completed
created_at_utc
```

`completed` is only true after:

- every manifest row exists;
- every row index from `0..record_count-1` appears exactly once;
- physical matrix row count matches `record_count`;
- physical matrix dimension/dtype match metadata;
- every `chunk_id` exists in the referenced chunk manifest;
- no duplicate `chunk_id` exists unless a future policy explicitly allows multiple vectors per chunk.

A correctly shaped `.npy` file alone is never proof of completion.

Runtime checkpoint files are not part of this canonical manifest family.

## 14. `vector_payload_v1`

The vector payload is the contract shared by loader and retrieval.

### Required fields

```text
schema_id
schema_version
chunk_id
document_id
chunk_manifest_id
embedding_build_id
content_hash
```

### Required retrieval material

At least one of the following must be present according to deployment policy:

```text
text
content_ref
```

### Optional fields

```text
source_id
message_ids
section
language
entity_refs
chunk_ordinal
metadata
```

### Semantics

- `chunk_id` is always a string canonical CICS ID.
- vector-store point ID may be integer, UUID, or store-specific, but is not canonical identity.
- `content_ref`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path.
- retrieval must never re-scan or re-sort local chunk files to resolve a hit.
- loader and query validate the same schema version.

This directly eliminates the recovered R2 defect where the loader emitted a string `chunk_id` while the query treated it as an integer filesystem index.

## 15. Vector collection build metadata

A vector-store rebuild produces a portable build receipt outside the database itself containing at least:

```text
vector_build_id
vector_payload_schema_id
chunk_manifest_id
chunk_manifest_hash
embedding_build_id
embedding_manifest_hash
collection_logical_name
vector_dimension
distance_metric
record_count
created_at_utc
status
```

Deployment-specific host, port, container ID, physical collection UUID, or filesystem state may be recorded separately but does not participate in portable data identity unless required by a future receipt version.

## 16. `artifact_metadata_v1`

Artifact metadata represents the current governed state of one artifact.

### Required fields

```text
schema_id
schema_version
artifact_id
status
content_hash
created_at_utc
created_by
current_revision
```

### Optional fields

```text
filename
media_type
staging_locator
committed_locator
source_evidence_refs
notes
```

### Semantics

- `artifact_id` is assigned once at staging and never changes through state transitions.
- `content_hash` describes the current governed content revision.
- `current_revision` starts at 1 and increments only under an explicit revision operation defined by a future artifact service contract.
- filesystem locators are deployment attributes and are not identity.
- state must be one of the artifact lifecycle states approved by the consolidated state machine.

## 17. `artifact_event_v1`

Artifact audit history is append-only and separate from mutable current-state metadata.

### Required fields

```text
schema_id
schema_version
event_id
artifact_id
event_type
occurred_at_utc
actor
from_status
to_status
content_hash
```

### Optional fields

```text
reason
revision
previous_content_hash
source_evidence_refs
operation_metadata
```

### Event types

The initial vocabulary includes:

```text
STAGED
APPROVED
REJECTED
PROMOTED
CONTENT_REVISED
DELETED_FROM_STAGING
DELETED_FROM_COMMITTED
PURGED
```

The exact legal state transitions remain governed by the artifact state machine; the event vocabulary records what happened.

Destructive operations must produce an audit event before/atomically with the destructive mutation according to the implementation contract. A purge must not erase its own audit history.

## 18. Artifact event log

Canonical artifact governance maintains an append-only logical event stream keyed by `artifact_id`.

The physical storage format may initially be JSONL, SQLite, or another transactional store, but export/rebuild must produce canonical event records conforming to `artifact_event_v1`.

The current-state metadata record must be reconcilable from event history. Divergence between current metadata and event history is an integrity failure, not something reporting code silently ignores.

## 19. `entity_v1`

The recovered R2 entity schema is retained conceptually but tightened around immutable identity and evidence authority.

### Required fields

```text
schema_id
schema_version
entity_id
entity_type
canonical_name
authority_level
status
evidence_refs
```

### Optional fields

```text
aliases
parent_entity_id
related_entity_ids
notes
policy_refs
```

### Identity rule

`entity_id` is explicitly governed and immutable. It is not generated at runtime from `canonical_name`.

### Authority levels

Initial authority vocabulary:

```text
authoritative
supporting
inferred
```

### Evidence references

Every authoritative or supporting entity record must identify the evidence/policy basis through typed references using canonical CICS IDs or governed repository/project references.

A minimum evidence-ref shape is:

```text
ref_type
ref
role
```

Examples of `ref_type` may include:

```text
source_id
document_id
chunk_id
repository
folder_policy
project_index
charter
manual_decision
```

`manual_decision` must refer to a durable governed decision record or explicit registry policy entry, not an undocumented in-memory assertion.

### Historical correction

RAG mention frequency, regex matches, and heuristic qualification may create `inferred` candidates in future work but cannot directly create `authoritative` entities.

## 20. Entity registry manifest

The authoritative registry is a canonical JSONL manifest:

```text
entity_registry.jsonl
entity_registry.meta.json
```

Registry metadata requires:

```text
registry_id
registry_hash
record_count
entity_schema_id
registry_policy_id
registry_policy_hash
created_at_utc
```

Records are ordered by immutable `entity_id`.

Aliases and display-name changes may alter registry hash/version but must not alter entity IDs.

## 21. Corpus taxonomy and classification

R3’s recovered `section`, `authority_level`, `language`, and `project` fields remain useful concepts, but the recovered engineering-corpus enum set is not universal CICS schema authority.

Canonical policy therefore distinguishes:

- structural identity/provenance fields defined in schemas;
- corpus-specific classification vocabularies defined by versioned processing policy.

A chunk/source/document schema may contain values such as `section` or `language`, but validation against a particular allowed vocabulary belongs to the selected corpus policy version unless the vocabulary is truly universal.

This prevents the 28-section engineering taxonomy from becoming a permanent hard-coded requirement for chat corpora or future source types.

## 22. Content location and runtime locator records

Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live.

CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, for example:

```text
source_id -> /mounted/archive/file.json
chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl
embedding_build_id -> /runtime/builds/.../embeddings.npy
artifact_id -> configured staging/committed path
```

Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity.

## 23. Manifest dependency graph

The canonical recovered RAG path becomes:

```text
registered source bytes
        |
        v
sources_manifest
        |
        v
documents_manifest
        |
        v
messages_manifest
        |
        v
chunks_manifest
        |
        v
embeddings_manifest + embeddings.npy
        |
        v
vector build receipt / vector payloads
        |
        v
retrieval results by canonical chunk_id
```

Every arrow is an explicit manifest/hash reference.

No stage may substitute an independently regenerated directory listing for the referenced upstream manifest.

## 24. Rebuild semantics

A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged.

A rebuild is expected to produce a different manifest/build identity when any of the following changes materially:

- registered source bytes;
- parser/canonicalization version;
- normalized source-unit structure;
- chunking algorithm/version or policy;
- embedding model/revision or semantic embedding policy;
- schema version where canonical record meaning changes;
- registry policy/evidence set.

Machine path moves, Qdrant host changes, checkpoint location changes, log location changes, and other deployment-only changes must not create new logical source/document/chunk IDs.

## 25. Validation requirements

Canonical validators must enforce the complete selected schema rather than a hand-written subset that silently ignores constraints.

Validation gates include:

### Structural validation

- required fields;
- field types;
- enum/pattern/const constraints;
- additional-property policy;
- ID namespace prefix;
- timestamp format.

### Referential validation

- every `document.source_id` exists;
- every `message.document_id` exists;
- every chunk source span references an existing message/source unit;
- every embedding record references an existing chunk;
- every vector payload references an existing chunk and embedding build;
- every artifact event references an existing artifact;
- entity relationships reference known entities or explicitly permitted external references.

### Sequence validation

- `source_order` deterministic/unique within document where required;
- `chunk_ordinal` contiguous according to selected chunk policy;
- embedding `row_index` unique and contiguous;
- manifest record order matches canonical ordering rule.

### Integrity validation

- content hashes match content;
- manifest metadata hash matches exact manifest bytes;
- matrix dimensions/counts match embedding manifest;
- build references match upstream manifest IDs/hashes.

## 26. Generated state versus canonical records

The following are canonical portable records or receipts and may be preserved when appropriate:

- source/document/message/chunk manifests;
- manifest metadata/receipts;
- entity registry and policy;
- artifact metadata/event exports;
- safe schemas;
- build receipts containing no secrets or machine-private information.

The following remain runtime/generated state and are not automatically committed to the source repository:

- raw private chat exports;
- generated chunk payload directories when the manifest can reproduce/reference them;
- embedding `.npy` matrices;
- Qdrant database files;
- mutable checkpoint files;
- logs;
- caches;
- virtual environments;
- machine locator mappings containing private paths/endpoints.

## 27. Donor promotion consequences

This contract resolves the adaptation requirements for the recovered components.

### R3 `manifest_builder.py`

Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering.

### R3 `metadata_validator.py`

Do not preserve its partial schema implementation as the canonical validator. Canonical validation must enforce the complete selected schema.

### R3 `determinism_verifier.py`

Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across location moves in integration tests.

### R3 `audit_report.py`

Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions.

### R2 `chunk_chat_corpus.py`

Adapt it to consume normalized message/document manifests and emit `chunk_record_v1`; do not preserve filename-derived identity or destructive directory clearing as the contract.

### R2 `create_embeddings.py`

Adapt it to consume `chunks_manifest.jsonl` and emit `embedding_manifest_record_v1` plus build metadata. Filesystem sorting is removed as row authority.

### R2 Qdrant loader

Adapt it to validate embedding/chunk manifests and emit `vector_payload_v1` payloads. Absolute `chunk_path` is not canonical payload identity.

### R2 query

Rewrite its interface against `vector_payload_v1`; it consumes `chunk_id` directly and never treats it as a list index.

### R1 artifact lifecycle

Preserve state-machine behavior, but current metadata uses `artifact_metadata_v1` and all state/destructive operations emit `artifact_event_v1`.

### R2 registry builder

Retain the explicit-authority direction but emit `entity_v1` records from declarative policy/evidence with immutable declared IDs.

## 28. Proposed schema-to-source mapping

When source promotion begins, schema ownership maps to modules as follows:

```text
schemas/source_record_v1.json
schemas/document_record_v1.json
schemas/message_record_v1.json
    -> src/cics/corpus/manifest.py + validation.py

schemas/chunk_record_v1.json
    -> src/cics/corpus/chat_chunking.py + manifest.py

schemas/embedding_manifest_record_v1.json
    -> src/cics/embeddings/generator.py + manifest.py

schemas/vector_payload_v1.json
    -> src/cics/vector/interface.py + qdrant_store.py
       src/cics/retrieval/query.py

schemas/artifact_metadata_v1.json
schemas/artifact_event_v1.json
    -> src/cics/artifacts/metadata.py + service.py + reporting.py

schemas/entity_v1.json
    -> src/cics/registry/builder.py + policy.py
```

The physical Python modules do not become the schema authority. The schema files and this contract define the cross-module interface.

## 29. Acceptance gate

The schema/manifest contract is considered consolidated when canonical implementation obeys all of the following:

- source, document, message, and chunk identities are explicit fields;
- no canonical record requires an absolute machine path;
- every derived stage identifies the upstream manifest/build it consumed;
- manifest hashing uses canonical serialized bytes;
- record order is canonical and independent of filesystem path order;
- chunk records preserve message/source spans and content hash;
- embedding rows explicitly bind `row_index` to `chunk_id`;
- vector loader/query share exactly one payload schema;
- artifact current state is separate from append-only audit events;
- entity IDs are immutable declared keys, not display-name slugs;
- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions;
- full structural, referential, sequence, and integrity validation exists before downstream processing;
- runtime locators/state remain separate from portable manifests.

## 30. Gate after this document

With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin **controlled source promotion** from the KEEP/ADAPT donor set.

Promotion must still follow dependency order:

1. canonical configuration/provenance foundation;
2. schema files and validation infrastructure;
3. R3 corpus-control foundation;
4. R1 artifact lifecycle;
5. R2 chat chunking;
6. R2 embeddings;
7. R2 vector/retrieval;
8. R2 registry.

No missing feature should be invented merely to make the promoted donor code appear complete. After salvageable donor implementation is consolidated and tested, remaining gaps are reassessed as actual rebuild work.

Until that promotion step begins deliberately, `src/` remains absent on `main`.=== EXPORT DOMAIN MODEL ===
cat: docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md: No such file or directory
(1)(deck@ExosSteamDeck chat_intelligence_and_continuity_system)$

## Assistant

The contract confirms an important distinction: **CICS's canonical message sequence is not the same thing as the original ChatGPT conversation graph.**

The contract allows branch relationships to be preserved without forcing every source into a tree model. But this export is already known to contain explicit graph-node wrappers with their own IDs, parent IDs, ordered child IDs, and nested message objects. The current `message_record_v1` does not represent that complete structure.

I would not solve this by simply adding graph fields to the message schema. The graph node and the nested message are distinct source objects with distinct native identifiers. We need to decide whether CICS should preserve them as separate records or preserve the graph wrapper in a dedicated source-structure record alongside normalized messages.

There is also a repository-state discrepancy: the contract says `src/` remains absent until promotion, but your checkout already has `src/cics/` and the nine schema files. That means the design document describes an earlier gate, not the exact state of the current checkout.

The export domain model also was not found at the local path you tried. Let's establish whether it exists elsewhere in the checkout and inspect the remaining boundary decision without allowing one missing file to stop the command.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system

printf '%s\n' '=== WORKING TREE ==='
git status --short --branch

printf '\n%s\n' '=== EXPORT DOMAIN MODEL LOCATIONS ==='
find . -name 'CICS_EXPORT_DOMAIN_MODEL.md' -o -name '*EXPORT*DOMAIN*MODEL*'

printf '\n%s\n' '=== RAG BOUNDARY DECISION ==='
cat docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md

printf '\n%s\n' '=== LOCAL RECONSTRUCTION DOCUMENTS ==='
find docs/reconstruction -maxdepth 1 -type f -printf '%f\n' | sort
```

The immediate design question is whether to introduce a distinct ChatGPT graph-node record, retaining the exact node-to-message relationship and branch topology before normalization. That is the safest way to avoid losing export structure while still allowing CICS to build a deterministic message view for later processing.

## User

\=== WORKING TREE === \
\## main...origin/main [ahead 2] \
&#x20;\
\=== EXPORT DOMAIN MODEL LOCATIONS === \
&#x20;\
\=== RAG BOUNDARY DECISION === \
\# CICS RAG Boundary Decision \
&#x20;\
Status: architectural boundary decision during repository reconstruction   \
Prepared: 2026-08-25 \
&#x20;\
\## Decision \
&#x20;\
\*\*CICS is a consumer of RAG capabilities. It is not the owner of the generic RAG implementation.\*\* \
&#x20;\
CICS may define CICS-specific source semantics, policies, queries, and interpretation of retrieved evidence. Generic corpus processing, embeddings, vector-s\
tore persistence, and reusable retrieval infrastructure belong in a separate shared RAG system/repository that can serve CICS and other RAG-based projects. \
&#x20;\
This decision supersedes the earlier reconstruction assumption that all recovered R2/R3 RAG machinery should eventually be promoted into the CICS source tre\
e merely because it was historically stored under CICS-related directories. \
&#x20;\
Historical filesystem location is evidence of lineage, not proof of correct architectural ownership. \
&#x20;\
\## Why this boundary is required \
&#x20;\
Multiple projects use or have independently accumulated RAG machinery. Keeping generic RAG implementation inside CICS while also maintaining RAG code elsewh\
ere would create duplicated ownership, divergent identity/manifest contracts, duplicated embedding/vector adapters, and repeated maintenance of the same inf\
rastructure. \
&#x20;\
The intended system relationship is instead: \
&#x20;\
\`\`\`text \
&#x20;                   Shared RAG System \
&#x20;             +---------------------------+ \
&#x20;             | source/corpus manifests   | \
&#x20;             | generic chunk engine      | \
&#x20;             | embedding generation      | \
&#x20;             | embedding manifests       | \
&#x20;             | vector-store adapters     | \
&#x20;             | retrieval interface       | \
&#x20;             | deterministic validation  | \
&#x20;             | corpus/build auditing     | \
&#x20;             +-------------+-------------+ \
&#x20;                           | \
&#x20;            +--------------+--------------+ \
&#x20;            |                             | \
&#x20;            v                             v \
&#x20;     +-------------+              +----------------+ \
&#x20;     |    CICS     |              | Engineering RAG| \
&#x20;     | consumer    |              | / other users  | \
&#x20;     +-------------+              +----------------+ \
\`\`\` \
&#x20;\
CICS can therefore use RAG without being responsible for how generic RAG infrastructure is implemented. \
&#x20;\
\## CICS owns \
&#x20;\
CICS remains responsible for domain behavior specific to conversation continuity and governed chat/project evidence, including: \
&#x20;\
\- ChatGPT/export and conversation-source interpretation; \
\- normalized conversation/message semantics; \
\- preservation of roles, timestamps, branches, and source provenance meaningful to conversations; \
\- CICS-specific source registration requirements; \
\- CICS-specific chunking/retrieval \*\*policy\*\* where needed, but not the generic chunking/retrieval engine; \
\- construction of CICS queries and interpretation of retrieval results; \
\- decisions, reversals, tasks, claims, contradictions, timelines, and continuity logic; \
\- authoritative project/entity/alias rules where those rules are part of CICS continuity; \
\- artifact staging, approval/rejection, promotion, audit, and human governance; \
\- relationships between retrieved evidence and CICS records/artifacts. \
&#x20;\
\## Shared RAG system owns \
&#x20;\
The shared RAG layer should own reusable infrastructure that is not specific to CICS semantics: \
&#x20;\
\- generic source/corpus manifest mechanics; \
\- generic deterministic record ordering and manifest hashing; \
\- reusable content hashing/build identity utilities where appropriate; \
\- generic chunk execution framework; \
\- embedding generation and batching/checkpoint behavior; \
\- embedding manifests and row-to-record binding; \
\- vector-store interfaces; \
\- Qdrant adapter and collection build mechanics; \
\- shared vector payload/retrieval transport contract; \
\- generic similarity search/retrieval execution; \
\- corpus validation and deterministic rebuild verification; \
\- generic corpus/build audit receipts; \
\- reusable runtime-state separation rules for generated chunks, matrices, vector state, checkpoints, and logs. \
&#x20;\
The shared RAG project may accept domain-specific policies supplied by consumers such as CICS or Engineering RAG, but those policies do not transfer ownersh\
ip of the generic engine back into the consumer. \
&#x20;\
\## Interface principle \
&#x20;\
CICS should interact with RAG through a stable boundary rather than importing knowledge of a specific vector database or embedding implementation throughout\
&#x20;CICS code. \
&#x20;\
Conceptually: \
&#x20;\
\`\`\`text \
CICS normalized evidence + CICS processing/retrieval policy \
&#x20;                        | \
&#x20;                        v \
&#x20;                Shared RAG interface \
&#x20;                        | \
&#x20;            +-----------+-----------+ \
&#x20;            |                       | \
&#x20;     build/index operation      retrieval query \
&#x20;            |                       | \
&#x20;            v                       v \
&#x20;     portable build receipt   retrieval results \
&#x20;                                with durable IDs \
&#x20;            +-----------+-----------+ \
&#x20;                        | \
&#x20;                        v \
&#x20;              CICS continuity logic \
\`\`\` \
&#x20;\
CICS should be able to change from one compliant RAG implementation/backend to another without rewriting conversation, continuity, registry, or artifact-gov\
ernance logic. \
&#x20;\
\## Current promoted files: transitional classification \
&#x20;\
Commit range \`6e278cf..ff0d2f6\` introduced the first canonical implementation foundation before this boundary was recognized. Those files are not to be dele\
ted immediately. They must be classified and either retained in CICS or migrated to the shared RAG project after the other RAG repositories are inventoried. \
&#x20;\
\### Clearly CICS-owned or CICS-facing \
&#x20;\
\- \`src/cics/config/\` — CICS configuration remains valid, though shared-RAG configuration must later be separated from CICS settings. \
\- \`schemas/message_record_v1.json\` — conversation/message semantics are CICS-facing. \
\- \`schemas/artifact_metadata_v1.json\` — CICS artifact governance. \
\- \`schemas/artifact_event_v1.json\` — CICS artifact governance/audit. \
\- \`schemas/entity_v1.json\` — provisionally CICS-owned because it supports the authoritative project/entity continuity model; reassess only if a broader regi\
stry project owns this contract. \
&#x20;\
\### Boundary-dependent / likely shared-RAG extraction candidates \
&#x20;\
\- \`src/cics/provenance/hashing.py\` \
\- portions of \`src/cics/provenance/identity.py\` \
\- \`schemas/source_record_v1.json\` \
\- \`schemas/document_record_v1.json\` where the record is generic rather than conversation-specific \
\- \`schemas/chunk_record_v1.json\` \
\- \`schemas/embedding_manifest_record_v1.json\` \
\- \`schemas/vector_payload_v1.json\` \
\- corresponding generic tests \
&#x20;\
These are valid work, but their current location under \`cics\` does not establish final ownership. \
&#x20;\
\### Do not promote next \
&#x20;\
Until shared-RAG ownership is resolved, \*\*do not promote\*\* the following recovered R2/R3 implementation families into CICS: \
&#x20;\
\- R3 generic manifest builder; \
\- R3 generic metadata/schema validator; \
\- R3 generic determinism verifier; \
\- R3 generic corpus audit implementation; \
\- R3 generic corpus-layout controller; \
\- R2 embedding generator; \
\- R2 Qdrant loader; \
\- R2 generic retrieval execution; \
\- generic portions of R2 chat chunking that are reusable outside CICS. \
&#x20;\
Their recovery snapshots remain preserved evidence and must not be lost. \
&#x20;\
\## R2/R3 reinterpretation \
&#x20;\
This boundary changes donor classification without changing historical evidence. \
&#x20;\
\### R2 \
&#x20;\
R2 contains both CICS-specific and generic RAG work. The historical chat chunker has CICS-specific source assumptions, while embedding generation, Qdrant lo\
ading, and retrieval mechanics are primarily generic RAG infrastructure. \
&#x20;\
\### R3 \
&#x20;\
R3 should no longer be treated as automatically CICS-owned. Its deterministic corpus-control work is predominantly a generic corpus/RAG foundation and is th\
erefore a strong donor candidate for the future shared RAG system. \
&#x20;\
Its presence under a CICS-related historical directory is insufficient reason to vendor it into CICS. \
&#x20;\
\## Required next reconstruction step \
&#x20;\
Before more RAG implementation is promoted anywhere: \
&#x20;\
1\. inventory the user's existing RAG-related repositories/projects and recovered RAG lineages; \
2\. identify duplicate and complementary implementations; \
3\. establish one canonical shared RAG repository/project boundary; \
4\. classify recovered R1/R2/R3 and other RAG components by final owner; \
5\. move or reconstruct generic RAG contracts/implementation in that shared project; \
6\. replace CICS ownership of generic RAG internals with an explicit dependency/interface; \
7\. retain only CICS-specific adapters, policies, normalized conversation semantics, continuity logic, registry behavior, and artifact governance inside CICS\
. \
&#x20;\
\## Reconstruction gate \
&#x20;\
No additional generic RAG implementation is to be added to CICS until the shared RAG project has been identified or established and the ownership matrix has\
&#x20;been completed. \
&#x20;\
Existing recovery snapshots and the transitional \`ff0d2f6\` foundation remain intact while that determination is made. \
&#x20;\
The objective is not to make CICS independent of RAG. The objective is to make CICS \*\*dependent on a reusable RAG capability without duplicating or owning t\
hat capability's implementation\*\*. \
&#x20;\
\=== LOCAL RECONSTRUCTION DOCUMENTS === \
CICS_ARCHITECTURE_RECONSTRUCTION.md \
CICS_CANONICAL_SOURCE_TREE_DESIGN.md \
CICS_COMPONENT_CONSOLIDATION_MATRIX.md \
CICS_EVIDENCE_INDEX.md \
CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
CICS_IMPLEMENTATION_STATUS.md \
CICS_PROJECT_RECONSTRUCTION.md \
CICS_RAG_BOUNDARY_DECISION.md \
CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**\
&#x20;

## Assistant

This boundary decision changes how we should interpret the schema family.

The current nine schemas are **not nine CICS-owned contracts**. The ownership split is:

| Contract | Correct owner |
|---|---|
| ChatGPT source/export interpretation | CICS |
| Conversation and message semantics | CICS |
| Original graph topology and branch relationships | CICS |
| Project/entity authority and continuity | CICS |
| Artifact lifecycle and audit | CICS |
| Generic source/document manifests | Shared RAG, with CICS-specific adapters |
| Generic chunk records and manifests | Shared RAG |
| Embedding manifests and build receipts | Shared RAG |
| Vector payload and retrieval transport | Shared RAG |

That means we should not expand CICS's generic chunk, embedding, or vector schemas to solve conversation-specific problems. The graph-preservation model belongs on the CICS side of the boundary; the resulting normalized evidence can then be handed to shared RAG through its generic interface.

The missing `CICS_EXPORT_DOMAIN_MODEL.md` is significant. The earlier summary said it had been committed, but it is absent from this checkout and from the local reconstruction directory. We should not assume the model is available or recreate it from memory.Let's verify whether the missing domain model exists in Git history, rather than treating it as lost or drafting a replacement.

Run this read-only check:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system

printf '%s\n' '=== DOMAIN MODEL COMMIT OBJECT ==='
git cat-file -t 43595728b2be67e4fc36dc2a7cba907b5e4b8c2a 2>&1

printf '\n%s\n' '=== DOMAIN MODEL IN LOCAL GIT HISTORY ==='
git log --all --oneline --full-history -- docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md

printf '\n%s\n' '=== CURRENT BRANCH HISTORY ==='
git log -5 --oneline --decorate
```

This will tell us whether the document is recoverable from this checkout's Git objects, whether it was committed on another reachable branch, or whether we need to retrieve it from the remote repository later. No files will be changed.

## User

\=== DOMAIN MODEL COMMIT OBJECT === \
fatal: git cat-file: could not get object info \
&#x20;\
\=== DOMAIN MODEL IN LOCAL GIT HISTORY === \
&#x20;\
\=== CURRENT BRANCH HISTORY === \
799d3f2 (**HEAD** -> **main**) Add extracted chat archives \
f7dbf0b Reconcile project README with implementation evidence \
ade0490 (**origin/main**, **origin/HEAD**) Define CICS as a consumer of shared RAG infrastructure \
ff0d2f6 Add CICS schema validation tests \
8288358 Add canonical CICS entity registry schema \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The domain model is **not recoverable from this checkout's current Git object database**:

- The reported commit SHA does not exist locally.
- No reachable commit contains `CICS_EXPORT_DOMAIN_MODEL.md`.
- `origin/main` points to `ade0490`, while the local branch has two additional commits (`f7dbf0b` and `799d3f2`).
- The working tree is clean.

So the earlier statement that the model was saved to this repository cannot be verified against the repository state we have now. I won't recreate or overwrite it based on an assumption.

We have enough verified information to continue the architectural work without that document. The next substantive task is to define the CICS export-domain model around the actual ChatGPT data structures: **conversation → graph nodes → nested messages → content parts and metadata**, preserving native IDs and graph relationships before producing any normalized message view.

That is the CICS-specific model. Generic RAG contracts remain outside CICS.

## User

lets do it

## Assistant

We'll establish the CICS export-domain model from the verified export structure, not from assumptions inherited from the old flattened-text pipeline.

The first architectural decision is:

**A ChatGPT conversation is a graph of source nodes containing message payloads. It is not simply a list of messages.**

CICS must preserve that graph as its source-level authority. A linear message sequence is a derived view for reading, analysis, and eventual retrieval—not a replacement for the graph.

## CICS Export Domain Model — Initial Proposal

<badge color="warning">Proposed architecture · Not yet approved for implementation</badge>

<WritingBlock id="73184" variant="document"># CICS Export Domain Model

**Version:** 0.2  
**Status:** Proposed — Architecture Review  
**Scope:** ChatGPT export interpretation and preservation  
**Implementation status:** Design only

## 1. Governing principle

CICS preserves the original ChatGPT export structure before producing normalized conversation representations.

The original source graph is authoritative. Normalized messages, readable transcripts, analytical records, and retrieval material are derived representations.

No derived representation may silently replace, discard, or reinterpret source structure.

## 2. Domain hierarchy

The conceptual structure is:

```text
Registered Export Source
└── Conversation
    ├── Conversation Metadata
    ├── Graph
    │   ├── Graph Node
    │   │   ├── Native Node ID
    │   │   ├── Parent Node ID
    │   │   ├── Ordered Child Node IDs
    │   │   └── Message Payload (optional)
    │   └── Current Node Reference
    └── Derived Views
        ├── Normalized Message Records
        ├── Readable Transcript
        ├── Analytical Records
        └── Retrieval Evidence
```

## 3. Registered Export Source

Represents the original export package or independently registered source object.

Preserve:
- Source identity and source format
- Original bytes and content hash
- Byte length
- Registration provenance
- Export-level metadata
- Source-local locators for contained objects

The original export remains the ultimate source of truth. Parsing must not modify it.

## 4. Conversation

Represents one logical conversation in the export.

Preserve:
- Native conversation ID
- Title
- Creation timestamp
- Update timestamp
- Current-node reference
- Source locator
- Original conversation object
- Parser identity and version

A conversation is the document-level unit for CICS continuity.

Its native conversation ID is distinct from its graph-node IDs and nested message IDs.

## 5. Conversation Graph

Represents the original node mapping and its relationships.

Preserve:
- Every graph node, including nodes without a message payload
- Native node IDs
- Parent references
- Ordered child references
- Current-node reference
- Disconnected nodes
- Branch points
- Branch paths
- Structural roots

Do not assume that graph traversal order, export mapping order, and chronological order are interchangeable.

Do not discard nodes merely because they have no user-visible message content.

## 6. Graph Node

Represents one entry in the conversation's graph mapping.

Required conceptual fields:
- Canonical CICS graph-node ID
- Conversation/document ID
- Native graph-node ID
- Parent graph-node ID, nullable
- Ordered child graph-node IDs
- Optional nested-message reference
- Source locator
- Raw source object

The graph-node identity must not be conflated with the nested message identity.

A graph node may exist without a message payload.

## 7. Message Payload

Represents the nested message object carried by a graph node.

Preserve the native fields, including:
- Native message ID
- Author role
- Author name
- Channel
- Recipient
- Status
- Creation timestamp
- Update timestamp
- Weight
- Content object
- Message metadata
- Original source object

The message payload is not the graph node. A graph node references a message payload when one exists.

Unknown or future provider fields must remain recoverable through raw-source preservation.

## 8. Content and Content Parts

Message content is a structured object, not necessarily a plain-text string.

CICS must preserve:
- Original content type
- Ordered content parts
- Text segments
- Image and other media references
- Audio/video-related structures
- Tool-related structures
- Structured or non-text content
- Unknown content structures

Recognized content parts may receive normalized typed representations.

Unrecognized parts must remain preserved without being silently dropped or converted into misleading text.

A readable transcript is a presentation layer, not the canonical content record.

## 9. Identity boundaries

CICS must maintain distinct identity domains:

| Object | Identity |
|---|---|
| Export source | `source_id` |
| Conversation | `document_id` |
| Graph node | New graph-node identity namespace |
| Nested message | `message_id` |
| Derived chunk | Shared RAG identity |
| Governed artifact | `artifact_id` |
| Governed entity | `entity_id` |

Proposed graph-node identity:

`node_id = hash(document_id, native_node_id)`

Proposed message identity:

`message_id = hash(document_id, native_message_id)`

These identities are separate even when a graph node and its nested message happen to contain similar or identical native IDs.

The graph-node namespace and identity function require reconciliation with the existing identity contract before implementation.

## 10. Normalized Message View

CICS may produce a deterministic normalized message sequence for reading and downstream processing.

It must preserve:
- Stable message identity
- Conversation identity
- Source graph-node reference
- Native message identity
- Role and author
- Channel and recipient
- Creation and update timestamps
- Content type and normalized content
- Parent/branch relationships
- Source locator
- Parser identity and version

The normalized sequence must not pretend that the original graph was a single linear exchange.

Any chosen ordering must be explicitly named and documented. Source mapping order, graph traversal order, and chronological ordering must remain distinguishable.

## 11. Preservation and fidelity rules

1. Every source conversation must be accounted for.
2. Every graph node must be accounted for.
3. Every nested message object must remain traceable to its graph node.
4. Parent and child relationships must be preserved exactly.
5. Child ordering must be preserved.
6. Current-node references must be preserved.
7. Nodes without messages must not be discarded.
8. Structured content must not be reduced to plain text as its only representation.
9. Unknown source fields must remain recoverable.
10. Derived views must retain references to their source objects.
11. Parsing must be repeatable and auditable.
12. Source fidelity must be tested independently of transcript quality.

## 12. Ownership boundary

CICS owns:
- ChatGPT export interpretation
- Conversation and graph semantics
- Native message normalization
- Source traceability
- Readable conversation views
- Conversation-specific continuity and analysis

Shared RAG owns:
- Generic manifest mechanics
- Generic chunk execution
- Embedding generation
- Vector persistence
- Generic retrieval execution
- Reusable corpus/build validation

CICS supplies normalized conversation evidence and CICS-specific processing policy to shared RAG. It does not own the generic RAG engine.

## 13. Acceptance criteria

The export-domain model is ready for implementation review when:

- Graph nodes and nested messages have distinct identities.
- Every source graph relationship has an explicit representation.
- Null-message and disconnected nodes are supported.
- Current-node semantics are preserved.
- Structured content is preserved independently of transcript rendering.
- Normalized message ordering is deterministic and explicitly defined.
- Source-to-derived traceability is complete.
- The CICS/shared-RAG boundary is respected.
- Schema and identity contracts agree with this model.
- Tests demonstrate lossless structural reconciliation against the original export.

**End of proposed model.**</WritingBlock>

## The identity decision we need to settle

The most consequential addition is a separate graph-node identity. The current identity module recognizes `src_`, `doc_`, `msg_`, `chk_`, and `emb_`, but no graph-node namespace.

I recommend adding `node_` as a distinct canonical identity namespace, derived from the conversation's `document_id` and the native graph-node ID. The nested message retains its separate `msg_` identity.

That prevents a structural node from being mistaken for a message, especially for the 880 structural roots in the verified export.

## Next step

Before touching schemas, I want to verify one detail in the actual export: whether every nested message ID is unique within its conversation, and whether any graph node contains a message ID that is absent, duplicated, or shared with another node.

That determines whether the proposed one-node-to-zero-or-one-message relationship is safe to enforce as a referential invariant.

## User

agreed, node_ should be added. lets do it

## Assistant

Agreed. We'll add `node_` as a first-class CICS identity namespace, separate from `msg_`.

The identity rule will be:

\[
\texttt{node\_id} = H(\texttt{document\_id}, \texttt{native\_node\_id})
\]

This gives each graph node a stable identity within its conversation, including structural nodes with no message payload. Message identity remains independently derived from the native message ID.

**First, let's inspect the current implementation and tests so the change fits the existing identity contract.** Run this read-only command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system

printf '%s\n' '=== IDENTITY IMPLEMENTATION ==='
sed -n '1,280p' src/cics/provenance/identity.py

printf '\n%s\n' '=== IDENTITY TESTS ==='
sed -n '1,320p' tests/unit/test_identity.py
```

I'll use that output to specify the smallest coherent change: namespace validation, deterministic `node_id()` generation, and tests for stability, separation from message IDs, and invalid inputs. No unrelated schema or RAG changes.

## User

\=== IDENTITY IMPLEMENTATION === \
from \_\_future\_\_ import annotations \
&#x20;\
import re \
import uuid \
from collections.abc import Mapping, Sequence \
from typing import Any \
&#x20;\
from .hashing import blake3_hex, canonical_json_bytes \
&#x20;\
&#x20;\
\_HASH_ID_PREFIXES = {"src", "doc", "msg", "chk", "emb"} \
\_HASH_ID_RE = re.compile(r"^(src|doc|msg|chk|emb)\_[a-f0-9]{64}$") \
\_ARTIFACT_ID_RE = re.compile(r"^art\_[a-f0-9]{32}$") \
\_ENTITY_ID_RE = re.compile(r"^ent\_[a-z0-9][a-z0-9.\_-]\*$") \
&#x20;\
&#x20;\
def \_hash_id(prefix: str, payload: bytes) -> str: \
&#x20;   if prefix not in \_HASH_ID_PREFIXES: \
&#x20;       raise ValueError(f"Unsupported hash ID prefix: {prefix}") \
&#x20;   return f"{prefix}\_{blake3_hex(payload)}" \
&#x20;\
&#x20;\
def source_id(source_format: str, exact_source_bytes: bytes) -> str: \
&#x20;   if not source_format.strip(): \
&#x20;       raise ValueError("source_format must be non-empty") \
&#x20;   return \_hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes) \
&#x20;\
&#x20;\
def document_id_from_native( \
&#x20;   source_format: str, \
&#x20;   native_object_type: str, \
&#x20;   native_document_id: str, \
) -> str: \
&#x20;   parts = (source_format, native_object_type, native_document_id) \
&#x20;   if any(not part.strip() for part in parts): \
&#x20;       raise ValueError("Native document identity fields must be non-empty") \
&#x20;   payload = b"\0".join(part.encode("utf-8") for part in parts) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
&#x20;\
def document_id_from_fingerprint( \
&#x20;   source_format: str, \
&#x20;   canonicalization_version: str, \
&#x20;   canonical_document: Mapping[str, Any] | Sequence[Any], \
) -> str: \
&#x20;   if not source_format.strip() or not canonicalization_version.strip(): \
&#x20;       raise ValueError("source_format and canonicalization_version must be non-empty") \
&#x20;   payload = ( \
&#x20;       source_format.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonicalization_version.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonical_json_bytes(canonical_document) \
&#x20;   ) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
&#x20;\
def message_id(document_id: str, native_or_deterministic_locator: str) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not native_or_deterministic_locator.strip(): \
&#x20;       raise ValueError("message locator must be non-empty") \
&#x20;   payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
&#x20;   return \_hash_id("msg", payload) \
&#x20;\
&#x20;\
def chunk_id( \
&#x20;   \*, \
&#x20;   document_id: str, \
&#x20;   source_spans: Sequence[Mapping[str, Any]], \
&#x20;   content_hash: str, \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   chunk_policy_hash: str, \
) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not source_spans: \
&#x20;       raise ValueError("source_spans must be non-empty") \
&#x20;   for value, name in ( \
&#x20;       (content_hash, "content_hash"), \
&#x20;       (chunker_id, "chunker_id"), \
&#x20;       (chunker_version, "chunker_version"), \
&#x20;       (chunk_policy_hash, "chunk_policy_hash"), \
&#x20;   ): \
&#x20;       if not value.strip(): \
&#x20;           raise ValueError(f"{name} must be non-empty") \
&#x20;\
&#x20;   projection = { \
&#x20;       "document_id": document_id, \
&#x20;       "source_spans": list(source_spans), \
&#x20;       "content_hash": content_hash, \
&#x20;       "chunker_id": chunker_id, \
&#x20;       "chunker_version": chunker_version, \
&#x20;       "chunk_policy_hash": chunk_policy_hash, \
&#x20;   } \
&#x20;   return \_hash_id("chk", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def embedding_build_id( \
&#x20;   \*, \
&#x20;   chunk_manifest_hash: str, \
&#x20;   model_id: str, \
&#x20;   model_revision: str | None, \
&#x20;   vector_dimension: int, \
&#x20;   embedding_policy_hash: str, \
&#x20;   implementation_id: str, \
&#x20;   implementation_version: str, \
) -> str: \
&#x20;   if vector_dimension <= 0: \
&#x20;       raise ValueError("vector_dimension must be > 0") \
&#x20;   projection = { \
&#x20;       "chunk_manifest_hash": chunk_manifest_hash, \
&#x20;       "model_id": model_id, \
&#x20;       "model_revision": model_revision, \
&#x20;       "vector_dimension": vector_dimension, \
&#x20;       "embedding_policy_hash": embedding_policy_hash, \
&#x20;       "implementation_id": implementation_id, \
&#x20;       "implementation_version": implementation_version, \
&#x20;   } \
&#x20;   for key, value in projection.items(): \
&#x20;       if key == "model_revision" or key == "vector_dimension": \
&#x20;           continue \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{key} must be non-empty") \
&#x20;   return \_hash_id("emb", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def new_artifact_id() -> str: \
&#x20;   return f"art\_{uuid.uuid4().hex}" \
&#x20;\
&#x20;\
def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;   match = \_HASH_ID_RE.fullmatch(value) \
&#x20;   if not match: \
&#x20;       raise ValueError(f"Invalid canonical hash ID: {value!r}") \
&#x20;   if expected_prefix is not None and match.group(1) != expected_prefix: \
&#x20;       raise ValueError(f"Expected {expected_prefix}\_ ID, got {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_artifact_id(value: str) -> str: \
&#x20;   if not \_ARTIFACT_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid artifact ID: {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_entity_id(value: str) -> str: \
&#x20;   if not \_ENTITY_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid governed entity ID: {value!r}") \
&#x20;   return value \
&#x20;\
\=== IDENTITY TESTS === \
import re \
&#x20;\
from cics.provenance import ( \
&#x20;   chunk_id, \
&#x20;   document_id_from_native, \
&#x20;   message_id, \
&#x20;   new_artifact_id, \
&#x20;   source_id, \
&#x20;   validate_entity_id, \
) \
from cics.provenance.hashing import blake3_hex \
&#x20;\
&#x20;\
def test_source_identity_depends_on_format_and_exact_bytes() -> None: \
&#x20;   payload = b'{"conversation":"same bytes"}' \
&#x20;   first = source_id("chatgpt_export_json", payload) \
&#x20;   second = source_id("chatgpt_export_json", payload) \
&#x20;   different_format = source_id("other_json", payload) \
&#x20;\
&#x20;   assert first == second \
&#x20;   assert first != different_format \
&#x20;   assert re.fullmatch(r"src\_[a-f0-9]{64}", first) \
&#x20;\
&#x20;\
def test_native_document_identity_is_location_independent() -> None: \
&#x20;   first = document_id_from_native("chatgpt_export_json", "conversation", "abc-123") \
&#x20;   second = document_id_from_native("chatgpt_export_json", "conversation", "abc-123") \
&#x20;\
&#x20;   assert first == second \
&#x20;   assert re.fullmatch(r"doc\_[a-f0-9]{64}", first) \
&#x20;\
&#x20;\
def test_chunk_identity_binds_span_order_and_policy() -> None: \
&#x20;   doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123") \
&#x20;   msg1 = message_id(doc, "node-a") \
&#x20;   msg2 = message_id(doc, "node-b") \
&#x20;   content_hash = blake3_hex(b"hello world") \
&#x20;   policy_hash = blake3_hex(b"chunk policy") \
&#x20;\
&#x20;   first = chunk_id( \
&#x20;       document_id=doc, \
&#x20;       source_spans=[ \
&#x20;           {"message_id": msg1, "start_offset": 0, "end_offset": 5}, \
&#x20;           {"message_id": msg2, "start_offset": 0, "end_offset": 5}, \
&#x20;       ], \
&#x20;       content_hash=content_hash, \
&#x20;       chunker_id="cics.chat_chunker", \
&#x20;       chunker_version="1", \
&#x20;       chunk_policy_hash=policy_hash, \
&#x20;   ) \
&#x20;   reordered = chunk_id( \
&#x20;       document_id=doc, \
&#x20;       source_spans=[ \
&#x20;           {"message_id": msg2, "start_offset": 0, "end_offset": 5}, \
&#x20;           {"message_id": msg1, "start_offset": 0, "end_offset": 5}, \
&#x20;       ], \
&#x20;       content_hash=content_hash, \
&#x20;       chunker_id="cics.chat_chunker", \
&#x20;       chunker_version="1", \
&#x20;       chunk_policy_hash=policy_hash, \
&#x20;   ) \
&#x20;\
&#x20;   assert first != reordered \
&#x20;   assert re.fullmatch(r"chk\_[a-f0-9]{64}", first) \
&#x20;\
&#x20;\
def test_artifact_ids_are_assigned_and_namespaced() -> None: \
&#x20;   first = new_artifact_id() \
&#x20;   second = new_artifact_id() \
&#x20;\
&#x20;   assert first != second \
&#x20;   assert re.fullmatch(r"art\_[a-f0-9]{32}", first) \
&#x20;\
&#x20;\
def test_entity_ids_are_declared_stable_keys() -> None: \
&#x20;   assert validate_entity_id("ent_project_cics") == "ent_project_cics" \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The implementation confirms that `node_` can fit the existing identity design without changing the other namespaces.

The change needs four parts:

1. Add `"node"` to `_HASH_ID_PREFIXES`.
2. Add `node` to `_HASH_ID_RE`.
3. Implement `node_id(document_id, native_node_id)`, validating the document ID and rejecting an empty native node ID.
4. Export `node_id` from `cics.provenance` and test its behavior.

The identity will be deterministic and document-scoped. It will not reuse `message_id()` or alter existing message IDs.

Before I give you the edit command, run this one read-only check so we preserve the package's existing export conventions:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system

printf '%s\n' '=== PROVENANCE PACKAGE EXPORTS ==='
cat src/cics/provenance/__init__.py

printf '\n%s\n' '=== PROJECT PYTHON TEST CONFIGURATION ==='
grep -nE 'pytest|pythonpath|testpaths|ruff|mypy' pyproject.toml
```

Then I'll give you one focused change covering the implementation, public export, and regression tests.

## User

\=== PROVENANCE PACKAGE EXPORTS === \
from .hashing import blake3_hex, canonical_json_bytes, hash_canonical_json, hash_file \
from .identity import ( \
&#x20;   chunk_id, \
&#x20;   document_id_from_fingerprint, \
&#x20;   document_id_from_native, \
&#x20;   embedding_build_id, \
&#x20;   message_id, \
&#x20;   new_artifact_id, \
&#x20;   source_id, \
&#x20;   validate_artifact_id, \
&#x20;   validate_entity_id, \
&#x20;   validate_hash_id, \
) \
&#x20;\
\_\_all\_\_ = [ \
&#x20;   "blake3_hex", \
&#x20;   "canonical_json_bytes", \
&#x20;   "chunk_id", \
&#x20;   "document_id_from_fingerprint", \
&#x20;   "document_id_from_native", \
&#x20;   "embedding_build_id", \
&#x20;   "hash_canonical_json", \
&#x20;   "hash_file", \
&#x20;   "message_id", \
&#x20;   "new_artifact_id", \
&#x20;   "source_id", \
&#x20;   "validate_artifact_id", \
&#x20;   "validate_entity_id", \
&#x20;   "validate_hash_id", \
] \
&#x20;\
\=== PROJECT PYTHON TEST CONFIGURATION === \
16:test = ["**pytest**>=8,<10"] \
21:[tool.**pytest**.ini_options] \
22:**pythonpath** = ["src"] \
23:**testpaths** = ["tests"] \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The package uses explicit exports, and pytest is configured to discover tests under `tests/`. We can make this as one controlled edit.

**Apply the following patch from the repository root.** It changes only `identity.py`, `provenance/__init__.py`, and `test_identity.py`.

```diff
diff --git a/src/cics/provenance/identity.py b/src/cics/provenance/identity.py
--- a/src/cics/provenance/identity.py
+++ b/src/cics/provenance/identity.py
@@
-_HASH_ID_PREFIXES = {"src", "doc", "msg", "chk", "emb"}
-_HASH_ID_RE = re.compile(r"^(src|doc|msg|chk|emb)_[a-f0-9]{64}$")
+_HASH_ID_PREFIXES = {"src", "doc", "node", "msg", "chk", "emb"}
+_HASH_ID_RE = re.compile(r"^(src|doc|node|msg|chk|emb)_[a-f0-9]{64}$")
@@
 def document_id_from_fingerprint(
@@
     return _hash_id("doc", payload)
 
 
+def node_id(document_id: str, native_node_id: str) -> str:
+    """Return a deterministic identity for a graph node within a document."""
+    validate_hash_id(document_id, expected_prefix="doc")
+    if not isinstance(native_node_id, str) or not native_node_id.strip():
+        raise ValueError("native_node_id must be a non-empty string")
+    payload = (
+        document_id.encode("ascii")
+        + b"\0"
+        + native_node_id.encode("utf-8")
+    )
+    return _hash_id("node", payload)
+
+
 def message_id(document_id: str, native_or_deterministic_locator: str) -> str:
     validate_hash_id(document_id, expected_prefix="doc")
-    if not native_or_deterministic_locator.strip():
+    if (
+        not isinstance(native_or_deterministic_locator, str)
+        or not native_or_deterministic_locator.strip()
+    ):
         raise ValueError("message locator must be non-empty")
diff --git a/src/cics/provenance/__init__.py b/src/cics/provenance/__init__.py
--- a/src/cics/provenance/__init__.py
+++ b/src/cics/provenance/__init__.py
@@
     embedding_build_id,
     message_id,
     new_artifact_id,
+    node_id,
     source_id,
@@
     "message_id",
     "new_artifact_id",
+    "node_id",
     "source_id",
diff --git a/tests/unit/test_identity.py b/tests/unit/test_identity.py
--- a/tests/unit/test_identity.py
+++ b/tests/unit/test_identity.py
@@
     document_id_from_native,
     message_id,
     new_artifact_id,
+    node_id,
     source_id,
     validate_entity_id,
+    validate_hash_id,
@@
 def test_native_document_identity_is_location_independent() -> None:
@@
     assert re.fullmatch(r"doc_[a-f0-9]{64}", first)
 
 
+def test_graph_node_identity_is_stable_and_document_scoped() -> None:
+    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
+    same_doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
+    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")
+
+    first = node_id(doc, "native-node-1")
+
+    assert first == node_id(same_doc, "native-node-1")
+    assert first != node_id(doc, "native-node-2")
+    assert first != node_id(other_doc, "native-node-1")
+    assert re.fullmatch(r"node_[a-f0-9]{64}", first)
+    assert validate_hash_id(first, expected_prefix="node") == first
+
+
+def test_graph_node_and_message_identities_are_distinct() -> None:
+    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
+    native_id = "same-native-id"
+
+    assert node_id(doc, native_id) != message_id(doc, native_id)
+
+
+def test_graph_node_identity_rejects_invalid_inputs() -> None:
+    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
+
+    for invalid in ("", "   ", None, 123):
+        try:
+            node_id(doc, invalid)
+        except ValueError:
+            pass
+        else:
+            raise AssertionError(f"Expected ValueError for {invalid!r}")
+
+    try:
+        node_id("msg_" + "0" * 64, "native-node-1")
+    except ValueError:
+        pass
+    else:
+        raise AssertionError("Expected ValueError for non-document identity")
+
+
 def test_chunk_identity_binds_span_order_and_policy() -> None:
```

I also tightened `message_id()` input validation so invalid non-string locators fail with a controlled `ValueError` rather than an incidental attribute error. It does not change valid message IDs.

**After applying it, run the tests:**

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system
.venv/bin/python -m pytest tests/unit/test_identity.py -q
```

Send me the output. We will verify the new namespace before moving on to the graph-node/message relationship.

## User

diff: unrecognized option '--git' \
diff: Try 'diff --help' for more information. \
bash: ---: command not found \
bash: +++: command not found \
bash: @@: command not found \
bash: -\_HASH_ID_PREFIXES: command not found \
bash: syntax error near unexpected token \`(' \
bash: +\_HASH_ID_PREFIXES: command not found \
bash: syntax error near unexpected token \`(' \
bash: @@: command not found \
bash: syntax error near unexpected token \`(' \
bash: @@: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`)' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`document_id,' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`)' \
bash: syntax error near unexpected token \`(' \
diff: unrecognized option '--git' \
diff: Try 'diff --help' for more information. \
bash: ---: command not found \
bash: +++: command not found \
bash: @@: command not found \
bash: embedding_build_id,: command not found \
bash: message_id,: command not found \
bash: new_artifact_id,: command not found \
bash: +: command not found \
bash: source_id,: command not found \
bash: @@: command not found \
bash: message_id,: command not found \
bash: new_artifact_id,: command not found \
bash: +: command not found \
bash: source_id,: command not found \
diff: unrecognized option '--git' \
diff: Try 'diff --help' for more information. \
bash: ---: command not found \
bash: +++: command not found \
bash: @@: command not found \
bash: document_id_from_native,: command not found \
bash: message_id,: command not found \
bash: new_artifact_id,: command not found \
bash: +: command not found \
bash: source_id,: command not found \
bash: validate_entity_id,: command not found \
bash: +: command not found \
bash: @@: command not found \
bash: syntax error near unexpected token \`(' \
bash: @@: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: +: command not found \
bash: !r}: event not found \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
bash: +: command not found \
bash: +: command not found \
bash: syntax error near unexpected token \`(' \
(**2**)(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The patch was mistakenly treated as shell commands. Nothing in that output indicates a successful edit. The `diff` text is a patch format, not a command to paste directly into Konsole.

Let's use a safer method: **replace the three files through VS Code**, with explicit complete file contents. This avoids shell quoting, patch parsing, and accidental command execution.

First, check whether any files were partially changed:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system

git status --short
```

Send me that output. I'll then provide the corrected file edits, one file at a time.
