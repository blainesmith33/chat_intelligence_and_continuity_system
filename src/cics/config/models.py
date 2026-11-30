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
