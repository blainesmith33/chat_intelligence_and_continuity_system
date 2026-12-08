# Explain Data Export (97)

- Conversation ID: `6b0ced4e-8514-83e8-9dcf-e7da0fe8f05e`
- Exported: 2026-12-08T22:12:38.332Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

- Relevant entity references.

Conversation context expansion should use the normalized graph rather than flattening entire conversations into individual chunks.

Embeddings and vector indexes are disposable derived artifacts and must be reproducible from the declared corpus build inputs.

## 13. Preservation versus retrieval policy

Preservation and retrieval visibility are separate concerns.

All source records must be represented according to the archive preservation policy.

Not all records are automatically eligible for ordinary semantic retrieval.

Retrieval policy must account for:
- User-authored content.
- Assistant-generated content.
- Tool output.
- Imported or quoted content.
- Structural metadata.
- Internal or non-user-facing message types.
- Sensitive or restricted source material.

Internal message types must not become ordinary retrieval content merely because they exist in the archive.

Access control and privacy policy must be enforced independently of ingestion completeness.

## 14. Uncertainty register

The following questions remain open and must not be treated as settled assumptions:

1. Explanation of the difference between the 63,827 indexed message IDs and 63,924 content-bearing messages.
2. Complete inventory of native message types and their content structures.
3. Full structural reference-type coverage.
4. Handling of missing or duplicate native message identifiers.
5. Complete interpretation of asset-index and library-record lifecycle metadata.
6. Detailed handling of non-text and multimodal message content.
7. Retrieval eligibility rules for internal and sensitive content.
8. Parser coverage and validation requirements for all observed file formats.

These questions do not prevent adoption of the core domain model.

## 15. Validation and acceptance criteria

The export adapter and normalized model will be considered structurally validated when:

1. Archive members can be enumerated and located reproducibly.
2. Conversation records can be reconstructed from native source records.
3. Message nodes and graph relationships can be compared against the original graph.
4. Structural reference occurrences are preserved and traceable.
5. Native asset, library, index, and payload identities remain distinct.
6. Unresolved and ambiguous references remain represented.
7. Payload fingerprints are reproducible.
8. Declared and detected formats are independently retained.
9. Derived documents and chunks can be regenerated without modifying source records.
10. Validation failures and unsupported structures are reported explicitly.

Acceptance must be based on reproducible tests, not on successful execution alone.

## 16. Versioning and change control

Changes to identity rules, source interpretation, relationship semantics, or preservation requirements require explicit schema and architecture versioning.

Existing normalized records must not be silently reinterpreted under changed rules.

Parser changes must be identifiable and reproducible.

## User

"""Versioned hybrid conversational chunking policy contract."""

from __future__ import annotations

from typing import Any

from cics.provenance.hashing import hash_canonical_json


POLICY_SCHEMA_ID = "cics.hybrid_chunking_policy.v1"
POLICY_SCHEMA_VERSION = 1


def build_chunking_policy_projection(
    *,
    chunker_id: str,
    chunker_version: str,
    max_chunk_codepoints: int,
    max_overlap_codepoints: int,
) -> dict[str, Any]:
    """Build the complete, canonicalizable chunking policy projection."""

    return {
        "policy_schema_id": POLICY_SCHEMA_ID,
        "policy_schema_version": POLICY_SCHEMA_VERSION,
        "chunker_id": chunker_id,
        "chunker_version": chunker_version,
        "max_chunk_codepoints": max_chunk_codepoints,
        "max_overlap_codepoints": max_overlap_codepoints,
        "segmentation": {
            "strategy": "conversational_turn_windows",
            "active_branch": "root_to_current_node_ancestry",
            "structural_nodes": "traverse_without_emitting_content",
            "included_roles": ["user", "assistant"],
            "turn_boundary": {
                "preferred_signal": "assistant_metadata_end_turn_true",
                "fallback_when_end_turn_missing_or_non_boolean": (
                    "next_user_message_starts_new_turn"
                ),
                "explicit_false": "assistant_message_continues_current_turn",
            },
            "turn_preservation": "preserve_complete_adjacent_turns_when_within_limit",
        },
        "oversized_turn_handling": {
            "strategy": "split_at_message_boundaries_then_content_boundaries",
        },
        "overlap": {
            "maximum_codepoints": max_overlap_codepoints,
            "boundary_preference": ["message", "sentence"],
        },
        "offsets": {
            "unit": "unicode_code_points",
            "convention": "start_inclusive_end_exclusive",
        },
        "content_integrity": {
            "hash_algorithm": "blake3",
            "encoding": "utf-8",
            "hash_input": "exact_chunk_content",
        },
        "ordering": ["document_id", "chunk_ordinal", "chunk_id"],
        "no_active_branch": {
            "output": "zero_chunks",
            "reason": "no_active_branch",
        },
    }


def chunking_policy_hash(projection: dict[str, Any]) -> str:
    """Return the canonical BLAKE3 hash of a complete policy projection."""

    return hash_canonical_json(projection)

## Assistant

This confirms the gap is in the **declared chunking policy**, not just test coverage.

The current policy contract explicitly declares:

```python
"included_roles": ["user", "assistant"]
```

But it does not declare eligibility by assistant channel, recipient, message type, or sensitivity. Consequently, the policy hash can identify the current chunking configuration without identifying the retrieval-eligibility decisions that determine which content is included.

That conflicts with the domain model's explicit rule:

> Internal message types must not become ordinary retrieval content merely because they exist in the archive.

The uncertainty register also says retrieval eligibility remains unresolved. We should preserve that distinction rather than silently treat the current role filter as an approved retrieval policy.

**My recommendation:** do not change the chunker yet. First establish whether the repository has a separate retrieval-eligibility contract or whether this policy is expected to own it.

Run this one search:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -RniE 'eligibility|included_roles|included_channels|excluded_channels|sensitive|internal message|non-user-facing|retrieval_policy' src tests schemas docs --exclude='*.pyc'
```

That will tell us whether to extend the existing policy contract or integrate an already-defined policy. Either way, the policy hash must ultimately represent the actual eligibility rules used to build chunks.

## User

src/cics/corpus/chunking_policy.py:34:            "**included_roles**": ["user", "assistant"], \
tests/unit/test_config.py:233:        "**included_roles**": ["user", "assistant"], \
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:405:Configuration may contain non-secret service coordinates when appropriate, but example c\
onfiguration must use non-**sensitive** placeholders or loopback examples. \
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md:411:Instead, each reproducibility-**sensitive** subsystem receives a canonical policy projection\
&#x20;containing only fields that affect its output semantics. \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:84:- deterministic array ordering where the array is defined as order-in**sensitive**; \
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md:400:- Internal or **non-user-facing** message types. \
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md:401:- **Sensitive** or restricted source material. \
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md:403:**Internal message** types must not become ordinary retrieval content merely because they exist in the archi\
ve. \
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md:417:7. Retrieval **eligibility** rules for internal and **sensitive** content.\
&#x20;\
&#x20;

## Assistant

That search confirms there is no separate retrieval-eligibility implementation or contract in the inspected source, tests, schemas, or documentation.

We have identified a genuine architectural gap:

- The parser preserves source messages and metadata.
- The chunker selects the active conversation branch and groups conversational turns.
- The policy hash records role inclusion and segmentation behavior.
- **No approved rule yet determines which preserved messages are eligible for ordinary retrieval.**

This is measurable progress: the chunking engine is implemented and tested, but its current policy is incomplete for production use.

I recommend keeping the current chunker unchanged and treating retrieval eligibility as a separately versioned policy component, referenced by the chunking policy projection. That lets preservation remain comprehensive while retrieval remains deliberately selective. It also avoids embedding unapproved assumptions about channels or sensitive content into the parser.

**Next step:** inspect the configuration contract around subsystem policy projections, to see how a separately versioned eligibility policy should be represented and hashed.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '385,445p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

No changes or chunking runs have been made.

## User

There must be no hidden fallback to `/home/deck`, `/home/kimberly`, `~/cics`, `D:\...`, or another historical location.

A required path/service setting without a valid value must fail clearly instead of guessing.

## 16. Path resolution

Paths may be supplied as absolute or explicitly documented relative values.

Relative paths are resolved against a defined configuration base, not the caller's accidental current working directory. After resolution, runtime code may use absolute paths internally for filesystem access.

Resolved absolute paths remain deployment observations only and do not enter portable IDs unless a future contract explicitly identifies a path itself as the governed object.

Before mutation, modules must validate that configured writable paths are within the appropriate configured root and that source/read-only roots are not accidentally treated as output roots.

## 17. Secrets and private endpoints

Secrets are never stored in repository configuration or hashed into public policy IDs.

API keys, tunnel tokens, credentials, and other secrets must come from protected environment/secret mechanisms available at deployment time.

Configuration may contain non-secret service coordinates when appropriate, but example configuration must use non-sensitive placeholders or loopback examples.

## 18. Configuration hashing

Do not hash one giant resolved runtime configuration and call it the processing identity.

Instead, each reproducibility-sensitive subsystem receives a canonical policy projection containing only fields that affect its output semantics.

Examples:

- `chunk_policy_hash` excludes source/output filesystem roots but includes segmentation parameters and algorithm version;
- `embedding_policy_hash` excludes checkpoint/log paths but includes model/revision/normalization settings;
- corpus-manifest policy includes schema/taxonomy/serialization rules but excludes the machine mount point;
- vector deployment host/port do not alter `chunk_id` or embedding build identity.

Policy projections must use canonical serialization before hashing.

## 19. Runtime/generated state

The following are not configuration authority and must remain outside canonical source:

- embedding checkpoint JSON;
- `.npy` embedding matrices;
- generated chunk files/records;
- Qdrant database state;
- audit output from real runs;
- logs;
- temporary manifests created during incomplete builds;
- caches and virtual environments.

Where such state needs durable provenance, it references canonical IDs/hashes defined by this contract.

## 20. Donor disposition consequences

This contract resolves how key recovered components must be adapted:

### R3 `hashing.py`

Retain BLAKE3 content/config/manifest hashing concepts. Reject path-derived `doc_id` as canonical identity. Path normalization remains a filesystem utility, not the identity algorithm.

### R3 `manifest_builder.py`

## Assistant

This establishes an important design constraint for the implementation.

The configuration contract requires each reproducibility-sensitive subsystem to hash only the settings that affect its output. It explicitly excludes deployment paths from chunk identity.

Applied to retrieval eligibility:

- Eligibility rules must be explicit and versioned.
- Their canonical representation must contribute to the chunk policy hash.
- Filesystem roots and deployment-specific paths must remain excluded.
- Missing required policy configuration must fail clearly, not trigger a historical-path or implicit-policy fallback.
- Generated chunks and manifests remain derived runtime state, not configuration authority.

This supports the separate eligibility-policy design. It also means we should inspect the existing configuration model before deciding how to integrate it.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -E 'chunk|policy|projection|hash|path|base' src/cics/config/models.py
```

We are still in read-only inspection. No code changes or chunk generation.

## User

4:from **path**lib import Path \
6:from cics.corpus.**chunk**ing\_**policy** import ( \
7:    build\_**chunk**ing\_**policy**\_**projection**, \
8:    **chunk**ing\_**policy**\_**hash**, \
31:    **chunk**er_id: str \
32:    **chunk**er_version: str \
33:    max\_**chunk**\_codepoints: int \
58:    **policy**\_**path**: Path \
69:    **path**s: PathsConfig \
72:    **chunk**ing: ChunkingConfig \
78:    def **chunk**ing\_**policy**\_**projection**(self) -> dict[str, object]\: \
79:        """Return the complete versioned **policy** that determines **chunk** output.""" \
81:        return build\_**chunk**ing\_**policy**\_**projection**( \
82:            **chunk**er_id=self.**chunk**ing.**chunk**er_id, \
83:            **chunk**er_version=self.**chunk**ing.**chunk**er_version, \
84:            max\_**chunk**\_codepoints=self.**chunk**ing.max\_**chunk**\_codepoints, \
85:            max_overlap_codepoints=self.**chunk**ing.max_overlap_codepoints, \
88:    def **chunk**ing\_**policy**\_**hash**(self) -> str: \
89:        """Return the canonical BLAKE3 **hash** of the complete **chunk**ing **policy**.""" \
91:        return **chunk**ing\_**policy**\_**hash**(self.**chunk**ing\_**policy**\_**projection**()) \
93:    def embedding\_**policy**\_**projection**(self) -> dict[str, object]\: \
104:    def vector_store\_**policy**\_**projection**(self) -> dict[str, object]\: \
111:    def processing\_**policy**\_**projection**(self) -> dict[str, object]\: \
112:        """Return the composed output-semantic **policy** for canonical **hash**ing. \
114:        Deployment **path**s, hosts, ports, device selection, checkpoints, and logs \
119:            "**chunk**ing": self.**chunk**ing\_**policy**\_**projection**(), \
120:            "embeddings": self.embedding\_**policy**\_**projection**(), \
121:            "vector_store": self.vector_store\_**policy**\_**projection**(),\
&#x20;\
&#x20;

## Assistant

The configuration model confirms that chunking policy is already centralized:

- `CICSConfig.chunking_policy_projection()` builds the policy.
- `CICSConfig.chunking_policy_hash()` hashes it.
- `processing_policy_projection()` composes the subsystem policies.

Therefore, we have a clear integration point. We should not introduce a parallel configuration mechanism.

Next, inspect the complete configuration model, especially its validation and construction logic:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,145p' src/cics/config/models.py
```

The decision we need to make is whether retrieval eligibility belongs directly in `ChunkingConfig` or in a separately versioned policy referenced by it. My preference remains a separately versioned policy, composed into the existing chunking projection.

## User

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from cics.corpus.chunking_policy import (
    build_chunking_policy_projection,
    chunking_policy_hash,
)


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
    max_chunk_codepoints: int
    max_overlap_codepoints: int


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

    def chunking_policy_projection(self) -> dict[str, object]:
        """Return the complete versioned policy that determines chunk output."""

        return build_chunking_policy_projection(
            chunker_id=self.chunking.chunker_id,
            chunker_version=self.chunking.chunker_version,
            max_chunk_codepoints=self.chunking.max_chunk_codepoints,
            max_overlap_codepoints=self.chunking.max_overlap_codepoints,
        )

    def chunking_policy_hash(self) -> str:
        """Return the canonical BLAKE3 hash of the complete chunking policy."""

        return chunking_policy_hash(self.chunking_policy_projection())

    def embedding_policy_projection(self) -> dict[str, object]:
        """Return embedding settings that affect generated vector identity."""

        return {
            "model_id": self.embeddings.model_id,
            "model_revision": self.embeddings.model_revision,
            "vector_dimension": self.embeddings.vector_dimension,
            "vector_dtype": self.embeddings.vector_dtype,
            "normalize": self.embeddings.normalize,
        }

    def vector_store_policy_projection(self) -> dict[str, object]:
        """Return vector-store semantics that affect retrieval behavior."""

        return {
            "distance_metric": self.vector_store.distance_metric,
        }

    def processing_policy_projection(self) -> dict[str, object]:
        """Return the composed output-semantic policy for canonical hashing.

        Deployment paths, hosts, ports, device selection, checkpoints, and logs
        are deliberately excluded.
        """

        return {
            "chunking": self.chunking_policy_projection(),
            "embeddings": self.embedding_policy_projection(),
            "vector_store": self.vector_store_policy_projection(),
        }

## Assistant

The configuration model has no retrieval-eligibility field today. Its chunking projection is assembled from four parameters, while the processing projection composes that with embedding and vector-store policies.

I would keep eligibility inside the chunking policy's output semantics, but give it its own schema/version and canonical projection. `CICSConfig` can compose that projection into the existing chunking policy hash. This avoids adding a filesystem policy path or making deployment configuration responsible for defining archive semantics.

Before choosing the exact integration, we need to see how configuration is loaded and validated. That will show whether policy definitions are code-owned, schema-backed, or supplied through configuration.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && find src/cics/config config schemas -maxdepth 3 -type f -print | sort
```

No edits or chunking execution yet.

## User

config/examples/cics.example.toml
schemas/artifact_event_v1.json
schemas/artifact_metadata_v1.json
schemas/chunk_manifest_metadata_v1.json
schemas/chunk_record_v1.json
schemas/conversation_graph_record_v1.json
schemas/document_record_v1.json
schemas/embedding_manifest_record_v1.json
schemas/entity_v1.json
schemas/graph_edge_record_v1.json
schemas/graph_node_record_v1.json
schemas/manifest_metadata_v1.json
schemas/message_record_v1.json
schemas/source_record_v1.json
schemas/vector_payload_v1.json
src/cics/config/__init__.py
src/cics/config/loader.py
src/cics/config/models.py
src/cics/config/__pycache__/__init__.cpython-313.pyc
src/cics/config/__pycache__/__init__.cpython-314.pyc
src/cics/config/__pycache__/loader.cpython-313.pyc
src/cics/config/__pycache__/loader.cpython-314.pyc
src/cics/config/__pycache__/models.cpython-313.pyc
src/cics/config/__pycache__/models.cpython-314.pyc

## Assistant

The repository has a compact configuration surface: one loader, one model module, and one example TOML. There is no existing standalone retrieval-policy schema in the listed schemas.

The next useful inspection is the loader. It will establish:
- Which settings are mandatory.
- How relative paths are resolved.
- Whether unknown configuration keys are rejected.
- Where a versioned retrieval policy could be introduced without creating implicit defaults.

Run:

```bash id="h1w6rk"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,300p' src/cics/config/loader.py
```

This remains read-only. We have not modified configuration, run ingestion, or generated chunks.

## User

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
    "chunking": {
        "chunker_id",
        "chunker_version",
        "max_chunk_codepoints",
        "max_overlap_codepoints",
    },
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

    max_chunk_codepoints = _require_int(
        chunking, "max_chunk_codepoints", "chunking", minimum=1
    )
    max_overlap_codepoints = _require_int(
        chunking, "max_overlap_codepoints", "chunking", minimum=0
    )
    if max_overlap_codepoints >= max_chunk_codepoints:
        raise ConfigError(
            "chunking.max_overlap_codepoints must be less than "
            "chunking.max_chunk_codepoints"
        )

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
            max_chunk_codepoints=max_chunk_codepoints,
            max_overlap_codepoints=max_overlap_codepoints,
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

## Assistant

The loader confirms strict configuration behavior: all sections are mandatory, unknown keys are rejected, relative paths resolve against the configuration file's directory, and there is no historical-directory fallback.

One architectural distinction matters here: **retrieval eligibility is corpus interpretation policy, not a deployment path or runtime setting.** It should be code-owned, versioned, and included in the chunking policy hash—not supplied through a machine-specific TOML path.

We now have enough evidence to define the next implementation boundary:

1. Add a versioned retrieval-eligibility policy contract.
2. Define explicit handling for user, assistant, tool, internal channels, tool-directed messages, empty projected content, and restricted content.
3. Integrate its canonical projection into the existing chunking policy hash.
4. Add regression tests for both inclusion and exclusion.
5. Only then inspect a real source conversation against the policy and plan the first pilot.

**One unresolved design decision:** the current archive model explicitly lists sensitive/restricted material as a retrieval concern, but the code and schema evidence we've inspected does not establish a classification mechanism. We should not pretend a channel filter alone solves that.

Before changing anything, inspect the existing configuration and policy tests so we can identify the exact assertions that need to evolve:

```bash id="9r7w2a"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '190,270p' tests/unit/test_config.py && sed -n '1,180p' tests/unit/test_chunk_manifest.py
```

This is the last read-only check before proposing a narrowly scoped implementation. No chunking or embeddings have been run.

## User

old: str,
    new: str,
) -> None:
    original_path = tmp_path / "original.toml"
    changed_path = tmp_path / "changed.toml"

    original_path.write_text(VALID_CONFIG, encoding="utf-8")
    assert VALID_CONFIG.count(old) == 1
    changed_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8")

    original = load_config(original_path).processing_policy_projection()
    changed = load_config(changed_path).processing_policy_projection()

    assert original != changed

def test_chunking_policy_hash_uses_canonical_chunking_projection(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    config = load_config(config_path)

    assert config.chunking_policy_hash() == hash_canonical_json(
        config.chunking_policy_projection()
    )


def test_subsystem_policy_projections(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    config = load_config(config_path)

    projection = config.chunking_policy_projection()
    assert projection["policy_schema_id"] == "cics.hybrid_chunking_policy.v1"
    assert projection["policy_schema_version"] == 1
    assert projection["chunker_id"] == "cics.chat_chunker"
    assert projection["chunker_version"] == "1"
    assert projection["max_chunk_codepoints"] == 4000
    assert projection["max_overlap_codepoints"] == 400
    assert projection["segmentation"] == {
        "strategy": "conversational_turn_windows",
        "active_branch": "root_to_current_node_ancestry",
        "structural_nodes": "traverse_without_emitting_content",
        "included_roles": ["user", "assistant"],
        "turn_boundary": {
            "preferred_signal": "assistant_metadata_end_turn_true",
            "fallback_when_end_turn_missing_or_non_boolean": (
                "next_user_message_starts_new_turn"
            ),
            "explicit_false": "assistant_message_continues_current_turn",
        },
        "turn_preservation": "preserve_complete_adjacent_turns_when_within_limit",
    }
    assert projection["oversized_turn_handling"] == {
        "strategy": "split_at_message_boundaries_then_content_boundaries",
    }
    assert projection["overlap"] == {
        "maximum_codepoints": 400,
        "boundary_preference": ["message", "sentence"],
    }
    assert projection["offsets"] == {
        "unit": "unicode_code_points",
        "convention": "start_inclusive_end_exclusive",
    }
    assert projection["content_integrity"] == {
        "hash_algorithm": "blake3",
        "encoding": "utf-8",
        "hash_input": "exact_chunk_content",
    }
    assert projection["ordering"] == [
        "document_id", "chunk_ordinal", "chunk_id"
    ]
    assert projection["no_active_branch"] == {
        "output": "zero_chunks",
        "reason": "no_active_branch",
    }
    assert config.embedding_policy_projection() == {
        "model_id": "nomic-ai/nomic-embed-text-v1.5",
        "model_revision": None,
        "vector_dimension": 768,
        "vector_dtype": "float32",
"""Tests for the specialized chunk-manifest contract."""

import json

import pytest

from cics.corpus.chunking import build_chunk_records
from cics.corpus.chunk_manifest import (
    ChunkManifestValidationError,
    build_chunk_manifest_metadata,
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


def chunk_record(content="hello", start=0, end=5, ordinal=0):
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
        "chunk_ordinal": ordinal,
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


def build_metadata(data, **overrides):
    existing = metadata_for(data)
    arguments = {
        key: existing[key]
        for key in (
            "source_manifest_id",
            "source_manifest_hash",
            "document_manifest_id",
            "document_manifest_hash",
            "message_manifest_id",
            "message_manifest_hash",
            "chunker_id",
            "chunker_version",
            "chunk_policy_hash",
        )
    }
    arguments["created_at_utc"] = existing["created_at_utc"]
    arguments.update(overrides)
    return build_chunk_manifest_metadata(data, **arguments)


def test_chunk_manifest_metadata_builder_derives_output_fields():
    data = serialize_chunk_manifest_records([
        chunk_record(),
        chunk_record(content="world", start=6, end=11, ordinal=1),
    ])
    metadata = build_metadata(data)

    assert metadata["record_count"] == 2
    assert metadata["manifest_hash"] == chunk_manifest_hash(data)
    assert metadata["manifest_id"] == chunk_manifest_id(
        source_manifest_id=metadata["source_manifest_id"],
        source_manifest_hash=metadata["source_manifest_hash"],
        document_manifest_id=metadata["document_manifest_id"],
        document_manifest_hash=metadata["document_manifest_hash"],
        message_manifest_id=metadata["message_manifest_id"],
        message_manifest_hash=metadata["message_manifest_hash"],
        chunker_id=metadata["chunker_id"],
        chunker_version=metadata["chunker_version"],
        chunk_policy_hash=metadata["chunk_policy_hash"],
        record_schema_id=metadata["record_schema_id"],
    )
    validate_chunk_manifest(metadata, data)


def test_chunk_manifest_metadata_builder_accepts_explicit_utc_offset():
    data = serialize_chunk_manifest_records([chunk_record()])
    metadata = build_metadata(data, created_at_utc="2026-11-29T12:00:00+00:00")
    assert metadata["created_at_utc"] == "2026-11-29T12:00:00+00:00"
    validate_chunk_manifest(metadata, data)


def test_chunk_manifest_metadata_builder_accepts_empty_manifest():
    data = b""
    metadata = build_metadata(data)
    assert metadata["record_count"] == 0
    assert metadata["manifest_hash"] == chunk_manifest_hash(data)
    validate_chunk_manifest(metadata, data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source_manifest_hash", "invalid"),
        ("created_at_utc", "not-a-timestamp"),

## Assistant

This confirms the existing tests make the current policy contract explicit, including its exact projection. Any eligibility-policy addition will therefore require deliberate updates to the projection tests and policy hash tests.

One important boundary: the chunk-manifest layer already records `chunk_policy_hash`. It does not need a new manifest identity mechanism. If eligibility changes the chunks, the existing policy hash will distinguish those builds.

**The implementation scope is now clear, but the eligibility rules themselves are not yet approved.** We should not invent a broad exclusion list and encode it as fact.

I recommend this sequence:

1. Define the policy schema and version.
2. Preserve the existing `user` / `assistant` role boundary.
3. Explicitly classify assistant channels and recipients, with unknown values handled conservatively rather than silently included.
4. Treat sensitive/restricted classification as unresolved until the archive provides a reliable signal.
5. Add tests for each defined case, including unknown channels and recipients.
6. Parse one small real conversation and produce an eligibility report before any chunk output is written.

One final read-only check will help us avoid duplicating existing parser metadata semantics. Inspect the exact message-record construction and metadata fields:

```bash id="x7d2k1"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '285,375p' src/cics/ingestion/chatgpt_export.py
```

After that, I can propose the concrete policy contract and test cases for review before editing.

## User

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

## Assistant

This confirms the parser already preserves all the fields needed to implement retrieval eligibility without changing the ingestion schema:

| Field | Existing location | Intended use |
|---|---|---|
| Author role | `role` | Primary role boundary |
| Channel | `metadata.channel` | Distinguish user-facing and internal assistant messages |
| Recipient | `metadata.recipient` | Detect tool-directed messages |
| Status | `metadata.status` | Preserve execution state for policy evaluation |
| Content type | `content_type` | Distinguish text and non-text structures |
| Original content | `metadata.source_content` | Preserve provenance and support later reprocessing |
| End-turn marker | `metadata.end_turn` | Existing conversational grouping |

**No parser change is justified by the evidence so far.** The missing component is a policy evaluator between active-branch selection and turn construction.

### Proposed policy boundary

I recommend separating three decisions:

1. **Archive preservation:** retain every source message and its metadata.
2. **Retrieval eligibility:** decide whether a message can enter ordinary retrieval.
3. **Chunk construction:** group eligible conversational content while retaining source spans and lineage.

The evaluator should not silently treat unknown channels, recipients, or content types as eligible. It should return explicit decisions and reasons, so excluded and unresolved messages remain auditable.

Sensitive-content eligibility remains a separate unresolved classification problem; channel filtering cannot solve it.

### Next step

Before writing the evaluator, I want to inspect the actual channel and recipient values in the extracted archive. That lets us base the initial policy on observed source data instead of guessing at ChatGPT's message taxonomy.

We can do this as a read-only inventory: count channel, recipient, role, and content-type combinations without printing message content or modifying files.

No code has been changed, no chunks have been generated, and no embedding or vector work has started.

## User

guess I'm dragging next steps out of  you

## Assistant

You're right. I've been explaining the reasoning and repeatedly asking for another inspection instead of driving toward the milestone.

The next step is clear: **inventory the actual archive's message metadata, then define the retrieval-eligibility policy against that evidence.** We don't need another round of architectural discussion first.

Run this single read-only command. It reports counts only; it does not print conversation content or modify files.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'import json,collections,pathlib; root=pathlib.Path("extracted_chats"); counts=collections.Counter(); files=0
for p in sorted(root.glob("*.raw.json")):
    try: data=json.loads(p.read_text(encoding="utf-8"))
    except Exception as e: counts[("ERROR",type(e).__name__)]+=1; continue
    mapping=data.get("mapping",{})
    if not isinstance(mapping,dict): counts[("INVALID_MAPPING",)]+=1; continue
    files+=1
    for node in mapping.values():
        if not isinstance(node,dict): continue
        m=node.get("message")
        if not isinstance(m,dict): continue
        a=m.get("author") if isinstance(m.get("author"),dict) else {}
        md=m.get("metadata") if isinstance(m.get("metadata"),dict) else {}
        c=m.get("content") if isinstance(m.get("content"),dict) else {}
        def norm(v):
            if v is None: return "<null>"
            if isinstance(v,(str,int,float,bool)): return str(v)
            return "<"+type(v).__name__+">"
        counts[("role",norm(a.get("role")))]+=1
        counts[("channel",norm(m.get("channel")))]+=1
        counts[("recipient",norm(m.get("recipient")))]+=1
        counts[("status",norm(m.get("status")))]+=1
        counts[("content_type",norm(c.get("content_type")))]+=1
        counts[("message_type",norm(md.get("message_type")))]+=1
print("RAW EXPORT FILES:",files)
for (field,value),n in sorted(counts.items()): print(f"{field:14} {n:8} {value}")'
```

Once you paste the output, I'll turn it into a concrete eligibility policy proposal and identify the exact implementation and tests needed to reach the first functional chunking pilot. No more exploratory detours.
