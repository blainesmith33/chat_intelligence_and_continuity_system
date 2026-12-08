# Explain Data Export (87)

- Conversation ID: `6b0cb092-08ac-83e8-8c13-68db9bf99322`
- Exported: 2026-12-08T22:10:52.223Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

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
        """Return chunking settings that affect chunk output identity."""

        return {
            "chunker_id": self.chunking.chunker_id,
            "chunker_version": self.chunking.chunker_version,
            "max_chunk_codepoints": self.chunking.max_chunk_codepoints,
            "max_overlap_codepoints": self.chunking.max_overlap_codepoints,
        }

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
max_chunk_codepoints = 4000
max_overlap_codepoints = 400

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



def test_missing_required_section_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_without_runtime = VALID_CONFIG.replace(
        '[runtime]\ncheckpoint_root = "runtime/checkpoints"\nlog_root = "runtime/logs"\n',
        "",
    )
    assert config_without_runtime != VALID_CONFIG
    config_path.write_text(config_without_runtime, encoding="utf-8")

    with pytest.raises(ConfigError, match="Missing required configuration sections"):
        load_config(config_path)

def test_missing_required_key_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(
        VALID_CONFIG.replace('chunker_version = "1"', ""),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError):
        load_config(config_path)

def test_invalid_toml_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text("[paths\\ndata_root = ", encoding="utf-8")

    with pytest.raises(ConfigError, match="Invalid TOML"):
        load_config(config_path)


def test_missing_configuration_file_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Configuration file not found"):
        load_config(tmp_path / "missing.toml")


@pytest.mark.parametrize(
    ("old", "new"),

## User

tests/unit/test_corpus_validation.py
164-            "manifest_schema_id": manifest_schema,
165-            "manifest_version": "1",
166-            "record_schema_id": record_schema,
167-            "manifest_hash": digest,
168-            "input_manifest_refs": refs,
169:            "policy_hash": POLICY_HASH,
170-        }
171-        metadata = {
172-            "manifest_id": manifest_id(**fields),
173-            "manifest_schema_id": manifest_schema,
174-            "manifest_version": "1",
--
177-            "manifest_hash": digest,
178-            "created_at_utc": "2026-11-29T12:00:00Z",
179-            "producer_id": "cics",
180-            "producer_version": "1.0.0",
181-            "input_manifest_refs": refs,
182:            "policy_hash": POLICY_HASH,
183-        }
184-        manifests[family] = (metadata, data)
185-
186-    return manifests
187-
--
213-        manifest_schema_id=metadata["manifest_schema_id"],
214-        manifest_version=metadata["manifest_version"],
215-        record_schema_id=metadata["record_schema_id"],
216-        manifest_hash=metadata["manifest_hash"],
217-        input_manifest_refs=refs,
218:        policy_hash=metadata["policy_hash"],
219-    )
220-    manifests["documents"] = (metadata, data)
221-
222-    try:
223-        validate_corpus(manifests)
--
249-        manifest_schema_id=metadata["manifest_schema_id"],
250-        manifest_version=metadata["manifest_version"],
251-        record_schema_id=metadata["record_schema_id"],
252-        manifest_hash=digest,
253-        input_manifest_refs=metadata["input_manifest_refs"],
254:        policy_hash=metadata["policy_hash"],
255-    )
256-    manifests["documents"] = (metadata, new_data)
257-
258-    try:
259-        validate_corpus(manifests)
--
313-            manifest_schema_id=current_metadata["manifest_schema_id"],
314-            manifest_version=current_metadata["manifest_version"],
315-            record_schema_id=current_metadata["record_schema_id"],
316-            manifest_hash=current_metadata["manifest_hash"],
317-            input_manifest_refs=refs,
318:            policy_hash=current_metadata["policy_hash"],
319-        )
320-        manifests[current_family] = (current_metadata, current_data)
321-
322-
323-def records_for(manifests, family):

tests/unit/test_config.py
129-    config_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8")
130-
131-    with pytest.raises(ConfigError):
132-        load_config(config_path)
133-
134:def test_processing_policy_projection_contains_expected_fields(tmp_path: Path) -> None:
135-    config_path = tmp_path / "cics.toml"
136-    config_path.write_text(VALID_CONFIG, encoding="utf-8")
137-
138:    projection = load_config(config_path).processing_policy_projection()
139-
140-    assert projection == {
141-        "chunking": {
142-            "chunker_id": "cics.chat_chunker",
143-            "chunker_version": "1",
--
155-            "distance_metric": "cosine",
156-        },
157-    }
158-
159-
160:def test_processing_policy_projection_excludes_deployment_settings(tmp_path: Path) -> None:
161-    original_path = tmp_path / "original.toml"
162-    deployment_path = tmp_path / "deployment.toml"
163-
164-    original_path.write_text(VALID_CONFIG, encoding="utf-8")
165-    deployment_config = (
--
170-        .replace("port = 6333", "port = 7444")
171-        .replace('device = "cpu"', 'device = "cuda:0"')
172-    )
173-    deployment_path.write_text(deployment_config, encoding="utf-8")
174-
175:    original = load_config(original_path).processing_policy_projection()
176:    deployment = load_config(deployment_path).processing_policy_projection()
177-
178-    assert original == deployment
179-
180-
181-@pytest.mark.parametrize(
--
187-        ('vector_dtype = "float32"', 'vector_dtype = "float64"'),
188-        ("normalize = false", "normalize = true"),
189-        ('distance_metric = "cosine"', 'distance_metric = "dot"'),
190-    ],
191-)
192:def test_processing_policy_projection_changes_with_semantic_settings(
193-    tmp_path: Path,
194-    old: str,
195-    new: str,
196-) -> None:
197-    original_path = tmp_path / "original.toml"
--
199-
200-    original_path.write_text(VALID_CONFIG, encoding="utf-8")
201-    assert VALID_CONFIG.count(old) == 1
202-    changed_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8")
203-
204:    original = load_config(original_path).processing_policy_projection()
205:    changed = load_config(changed_path).processing_policy_projection()
206-
207-    assert original != changed
208-
209-def test_subsystem_policy_projections(tmp_path: Path) -> None:
210-    config_path = tmp_path / "cics.toml"
211-    config_path.write_text(VALID_CONFIG, encoding="utf-8")
212-    config = load_config(config_path)
213-
214:    assert config.chunking_policy_projection() == {
215-        "chunker_id": "cics.chat_chunker",
216-        "chunker_version": "1",
217-        "max_chunk_codepoints": 4000,
218-        "max_overlap_codepoints": 400,
219-    }
--
227-    assert config.vector_store_policy_projection() == {
228-        "distance_metric": "cosine",
229-    }
230-
231-
232:def test_processing_policy_projection_composes_subsystem_projections(
233-    tmp_path: Path,
234-) -> None:
235-    config_path = tmp_path / "cics.toml"
236-    config_path.write_text(VALID_CONFIG, encoding="utf-8")
237-    config = load_config(config_path)
238-
239:    assert config.processing_policy_projection() == {
240:        "chunking": config.chunking_policy_projection(),
241-        "embeddings": config.embedding_policy_projection(),
242-        "vector_store": config.vector_store_policy_projection(),
243-    }

src/cics/config/models.py
68-    embeddings: EmbeddingsConfig
69-    vector_store: VectorStoreConfig
70-    registry: RegistryConfig
71-    runtime: RuntimeConfig
72-
73:    def chunking_policy_projection(self) -> dict[str, object]:
74-        """Return chunking settings that affect chunk output identity."""
75-
76-        return {
77-            "chunker_id": self.chunking.chunker_id,
78-            "chunker_version": self.chunking.chunker_version,
--
96-
97-        return {
98-            "distance_metric": self.vector_store.distance_metric,
99-        }
100-
101:    def processing_policy_projection(self) -> dict[str, object]:
102-        """Return the composed output-semantic policy for canonical hashing.
103-
104-        Deployment paths, hosts, ports, device selection, checkpoints, and logs
105-        are deliberately excluded.
106-        """
107-
108-        return {
109:            "chunking": self.chunking_policy_projection(),
110-            "embeddings": self.embedding_policy_projection(),
111-            "vector_store": self.vector_store_policy_projection(),
112-        }

tests/unit/test_chunk_manifest.py
49-        "document_id": DOCUMENT_ID,
50-        "source_spans": spans,
51-        "content_hash": content_hash,
52-        "chunker_id": "cics.chat_chunker",
53-        "chunker_version": "1",
54:        "chunk_policy_hash": POLICY_HASH,
55-    }
56-    return {
57-        "schema_id": "cics.chunk_record.v1",
58-        "schema_version": 1,
59-        "chunk_id": chunk_id(**fields),
--
62-        "source_spans": spans,
63-        "content": content,
64-        "content_hash": content_hash,
65-        "chunker_id": fields["chunker_id"],
66-        "chunker_version": fields["chunker_version"],
67:        "chunk_policy_hash": POLICY_HASH,
68-    }
69-
70-
71-def metadata_for(data):
72-    fields = {
--
76-        "document_manifest_hash": "4" * 64,
77-        "message_manifest_id": "mft_" + "5" * 64,
78-        "message_manifest_hash": "6" * 64,
79-        "chunker_id": "cics.chat_chunker",
80-        "chunker_version": "1",
81:        "chunk_policy_hash": POLICY_HASH,
82-        "record_schema_id": "cics.chunk_record.v1",
83-    }
84-    return {
85-        "manifest_id": chunk_manifest_id(**fields),
86-        "manifest_schema_id": "cics.chunks_manifest.v1",
--
94-        "document_manifest_hash": fields["document_manifest_hash"],
95-        "message_manifest_id": fields["message_manifest_id"],
96-        "message_manifest_hash": fields["message_manifest_hash"],
97-        "chunker_id": fields["chunker_id"],
98-        "chunker_version": fields["chunker_version"],
99:        "chunk_policy_hash": fields["chunk_policy_hash"],
100-        "created_at_utc": "2026-11-29T12:00:00Z",
101-    }
102-
103-
104-def test_chunk_jsonl_is_canonical_and_schema_ordered():
--
188-        "document_id": DOCUMENT_ID,
189-        "source_spans": spans,
190-        "content_hash": content_hash,
191-        "chunker_id": "cics.chat_chunker",
192-        "chunker_version": "1",
193:        "chunk_policy_hash": POLICY_HASH,
194-    }
195-    return {
196-        "schema_id": "cics.chunk_record.v1",
197-        "schema_version": 1,
198-        "chunk_id": chunk_id(**fields),
--
201-        "source_spans": spans,
202-        "content": content,
203-        "content_hash": content_hash,
204-        "chunker_id": fields["chunker_id"],
205-        "chunker_version": fields["chunker_version"],
206:        "chunk_policy_hash": POLICY_HASH,
207-    }
208-
209-
210-def test_chunk_lineage_reconstructs_multiple_message_spans():
211-    second_id = "msg_" + "d" * 64

tests/unit/test_manifest.py
28-        "manifest_schema_id": "cics.sources_manifest.v1",
29-        "manifest_version": "1",
30-        "record_schema_id": "cics.source_record.v1",
31-        "manifest_hash": digest,
32-        "input_manifest_refs": [],
33:        "policy_hash": "c" * 64,
34-    }
35-    return {
36-        "manifest_id": manifest_id(**fields),
37-        "manifest_schema_id": fields["manifest_schema_id"],
38-        "manifest_version": "1",
--
41-        "manifest_hash": digest,
42-        "created_at_utc": "2026-11-29T12:00:00Z",
43-        "producer_id": "cics",
44-        "producer_version": "1.0.0",
45-        "input_manifest_refs": [],
46:        "policy_hash": fields["policy_hash"],
47-    }
48-
49-
50-def test_jsonl_serialization_uses_schema_order_and_one_newline():
51-    data = serialize_manifest_records([source_record()], "sources")
--
106-        manifest_schema_id=metadata["manifest_schema_id"],
107-        manifest_version=metadata["manifest_version"],
108-        record_schema_id=metadata["record_schema_id"],
109-        manifest_hash=metadata["manifest_hash"],
110-        input_manifest_refs=[],
111:        policy_hash=metadata["policy_hash"],
112-    )
113-    with pytest.raises(ManifestValidationError, match="LF"):
114-        validate_manifest(metadata, malformed, "sources")
115-
116-
--
153-        "manifest_schema_id": manifest_schema_id,
154-        "manifest_version": "1",
155-        "record_schema_id": record_schema_id,
156-        "manifest_hash": digest,
157-        "input_manifest_refs": refs,
158:        "policy_hash": "c" * 64,
159-    }
160-    return {
161-        "manifest_id": manifest_id(**fields),
162-        "manifest_schema_id": manifest_schema_id,
163-        "manifest_version": "1",
--
166-        "manifest_hash": digest,
167-        "created_at_utc": "2026-11-29T12:00:00Z",
168-        "producer_id": "cics",
169-        "producer_version": "1.0.0",
170-        "input_manifest_refs": refs,
171:        "policy_hash": fields["policy_hash"],
172-    }
173-
174-
175-def lineage_ref(family, suffix):
176-    return {
--
256-        manifest_schema_id=metadata["manifest_schema_id"],
257-        manifest_version="1",
258-        record_schema_id=metadata["record_schema_id"],
259-        manifest_hash=metadata["manifest_hash"],
260-        input_manifest_refs=[ref],
261:        policy_hash=metadata["policy_hash"],
262-    )
263-    with pytest.raises(ManifestValidationError, match="sources manifest requires upstream families"):
264-        validate_manifest(metadata, data, "sources")

tests/unit/test_schemas.py
309-        "document_manifest_hash": "f" * 64,
310-        "message_manifest_id": "mft_" + "1" * 64,
311-        "message_manifest_hash": "2" * 64,
312-        "chunker_id": "cics.chat_chunker",
313-        "chunker_version": "1",
314:        "chunk_policy_hash": "3" * 64,
315-        "created_at_utc": "2026-11-29T12:00:00Z",
316-    }
317-
318-
319-def test_chunk_manifest_metadata_schema_accepts_valid_sidecar() -> None:
--
358-        "manifest_hash": "b" * 64,
359-        "created_at_utc": "2026-11-29T12:00:00Z",
360-        "producer_id": "cics",
361-        "producer_version": "1.0.0",
362-        "input_manifest_refs": [],
363:        "policy_hash": "c" * 64,
364-    }
365-    validate_record(validator, record, "manifest_metadata")
366-
367-
368-def test_manifest_metadata_schema_rejects_unknown_fields() -> None:
--
376-        "manifest_hash": "b" * 64,
377-        "created_at_utc": "2026-11-29T12:00:00Z",
378-        "producer_id": "cics",
379-        "producer_version": "1.0.0",
380-        "input_manifest_refs": [],
381:        "policy_hash": "c" * 64,
382-        "unexpected": True,
383-    }
384-    with pytest.raises(SchemaValidationError):
385-        validate_record(validator, record, "manifest_metadata")

src/cics/corpus/manifest.py
245-        manifest_schema_id=metadata["manifest_schema_id"],
246-        manifest_version=str(metadata["manifest_version"]),
247-        record_schema_id=metadata["record_schema_id"],
248-        manifest_hash=metadata["manifest_hash"],
249-        input_manifest_refs=refs,
250:        policy_hash=metadata["policy_hash"],
251-    )
252-    if metadata["manifest_id"] != expected_id:
253-        raise ManifestValidationError("manifest_id does not match identity projection")

src/cics/corpus/chunk_manifest.py
81-        next_ordinal[document_identifier] = record["chunk_ordinal"] + 1
82-
83-        current_contract = (
84-            record["chunker_id"],
85-            record["chunker_version"],
86:            record["chunk_policy_hash"],
87-        )
88-        if contract is None:
89-            contract = current_contract
90-        elif current_contract != contract:
91-            errors.append("chunk records contain inconsistent chunker or policy values")
--
106-                document_id=document_identifier,
107-                source_spans=record["source_spans"],
108-                content_hash=record["content_hash"],
109-                chunker_id=record["chunker_id"],
110-                chunker_version=record["chunker_version"],
111:                chunk_policy_hash=record["chunk_policy_hash"],
112-            )
113-            if chunk_identifier != expected_chunk_id:
114-                errors.append(f"record[{index}] chunk_id does not match its identity projection")
115-        except (TypeError, ValueError) as exc:
116-            errors.append(f"record[{index}] chunk identity is invalid: {exc}")
--
223-            document_manifest_hash=metadata_record["document_manifest_hash"],
224-            message_manifest_id=metadata_record["message_manifest_id"],
225-            message_manifest_hash=metadata_record["message_manifest_hash"],
226-            chunker_id=metadata_record["chunker_id"],
227-            chunker_version=metadata_record["chunker_version"],
228:            chunk_policy_hash=metadata_record["chunk_policy_hash"],
229-            record_schema_id=metadata_record["record_schema_id"],
230-            manifest_schema_id=metadata_record["manifest_schema_id"],
231-            manifest_version=metadata_record["manifest_version"],
232-        )
233-        if metadata_record["manifest_id"] != expected_id:
--
235-
236-        for index, record in enumerate(records):
237-            if (
238-                record["chunker_id"] != metadata_record["chunker_id"]
239-                or record["chunker_version"] != metadata_record["chunker_version"]
240:                or record["chunk_policy_hash"] != metadata_record["chunk_policy_hash"]
241-            ):
242-                errors.append(f"record[{index}] chunker or policy does not match metadata")
243-
244-    except ChunkManifestValidationError:
245-        raise

tests/unit/test_identity.py
137-def test_chunk_identity_binds_span_order_and_policy() -> None:
138-    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
139-    msg1 = message_id(doc, "node-a")
140-    msg2 = message_id(doc, "node-b")
141-    content_hash = blake3_hex(b"hello world")
142:    policy_hash = blake3_hex(b"chunk policy")
143-
144-    first = chunk_id(
145-        document_id=doc,
146-        source_spans=[
147-            {"message_id": msg1, "start_offset": 0, "end_offset": 5},
148-            {"message_id": msg2, "start_offset": 0, "end_offset": 5},
149-        ],
150-        content_hash=content_hash,
151-        chunker_id="cics.chat_chunker",
152-        chunker_version="1",
153:        chunk_policy_hash=policy_hash,
154-    )
155-    reordered = chunk_id(
156-        document_id=doc,
157-        source_spans=[
158-            {"message_id": msg2, "start_offset": 0, "end_offset": 5},
159-            {"message_id": msg1, "start_offset": 0, "end_offset": 5},
160-        ],
161-        content_hash=content_hash,
162-        chunker_id="cics.chat_chunker",
163-        chunker_version="1",
164:        chunk_policy_hash=policy_hash,
165-    )
166-
167-    assert first != reordered
168-    assert re.fullmatch(r"chk_[a-f0-9]{64}", first)
169-
--
185-        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
186-        "model_id": "test-model",
187-        "model_revision": "revision-1",
188-        "vector_dimension": 1024,
189-        "vector_dtype": "float32",
190:        "embedding_policy_hash": blake3_hex(b"embedding policy"),
191-        "implementation_id": "cics.embedding",
192-        "implementation_version": "1",
193-    }
194-
195-    float32_id = embedding_build_id(**arguments)
--
202-    assert float32_id != float64_id
203-    assert re.fullmatch(r"emb_[a-f0-9]{64}", float32_id)
204-
205-@pytest.mark.parametrize(
206-    "field",
207:    ["chunk_manifest_hash", "embedding_policy_hash"],
208-)
209-@pytest.mark.parametrize(
210-    "invalid_hash",
211-    [
212-        "",
--
226-        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
227-        "model_id": "test-model",
228-        "model_revision": "revision-1",
229-        "vector_dimension": 1024,
230-        "vector_dtype": "float32",
231:        "embedding_policy_hash": blake3_hex(b"embedding policy"),
232-        "implementation_id": "cics.embedding",
233-        "implementation_version": "1",
234-    }
235-    arguments[field] = invalid_hash
236-
--
247-        "document_manifest_hash": blake3_hex(b"documents"),
248-        "message_manifest_id": "mft_" + "c" * 64,
249-        "message_manifest_hash": blake3_hex(b"messages"),
250-        "chunker_id": "cics.chat_chunker",
251-        "chunker_version": "1",
252:        "chunk_policy_hash": blake3_hex(b"chunk policy"),
253-        "record_schema_id": "cics.chunk_record.v1",
254-    }
255-
256-
257-def test_chunk_manifest_identity_is_deterministic_and_namespaced() -> None:
--
270-    ("document_manifest_hash", blake3_hex(b"changed documents")),
271-    ("message_manifest_id", "mft_" + "d" * 64),
272-    ("message_manifest_hash", blake3_hex(b"changed messages")),
273-    ("chunker_id", "cics.other_chunker"),
274-    ("chunker_version", "2"),
275:    ("chunk_policy_hash", blake3_hex(b"changed chunk policy")),
276-    ("record_schema_id", "cics.other_chunk_record.v1"),
277-    ("manifest_schema_id", "cics.other_chunks_manifest.v1"),
278-    ("manifest_version", "2"),
279-])
280-def test_chunk_manifest_identity_changes_with_each_contract_input(
--
289-    ("document_manifest_id", "src_" + "a" * 64),
290-    ("message_manifest_id", "mft_" + "A" * 64),
291-    ("source_manifest_hash", "bad"),
292-    ("document_manifest_hash", "A" * 64),
293-    ("message_manifest_hash", "g" * 64),
294:    ("chunk_policy_hash", "0" * 63),
295-])
296-def test_chunk_manifest_identity_rejects_malformed_ids_and_hashes(
297-    field: str, replacement: str
298-) -> None:
299-    with pytest.raises(ValueError):
--
314-        "manifest_schema_id": "cics.sources_manifest",
315-        "manifest_version": "1",
316-        "record_schema_id": "source_record_v1",
317-        "manifest_hash": blake3_hex(b"canonical manifest bytes"),
318-        "input_manifest_refs": [],
319:        "policy_hash": blake3_hex(b"intake policy"),
320-    }
321-
322-    first = manifest_id(**arguments)
323-
324-    assert first == manifest_id(**arguments)
--
341-        "manifest_schema_id": "cics.messages_manifest",
342-        "manifest_version": "1",
343-        "record_schema_id": "message_record_v1",
344-        "manifest_hash": blake3_hex(b"messages"),
345-        "input_manifest_refs": [ref_a, ref_b],
346:        "policy_hash": blake3_hex(b"policy"),
347-    }
348-
349-    assert manifest_id(**arguments) == manifest_id(
350-        **{**arguments, "input_manifest_refs": [ref_b, ref_a]}
351-    )
--
356-        "manifest_schema_id": "cics.messages_manifest",
357-        "manifest_version": "1",
358-        "record_schema_id": "message_record_v1",
359-        "manifest_hash": blake3_hex(b"messages"),
360-        "input_manifest_refs": [],
361:        "policy_hash": blake3_hex(b"policy"),
362-    }
363-
364-    original = manifest_id(**base)
365-    changed_policy = manifest_id(
366:        **{**base, "policy_hash": blake3_hex(b"different policy")}
367-    )
368-    changed_lineage = manifest_id(
369-        **{
370-            **base,
371-            "input_manifest_refs": [{
--
395-            manifest_schema_id="cics.messages_manifest",
396-            manifest_version="1",
397-            record_schema_id="message_record_v1",
398-            manifest_hash=blake3_hex(b"messages"),
399-            input_manifest_refs=references,
400:            policy_hash=blake3_hex(b"policy"),
401-        )

src/cics/provenance/identity.py
134-    document_id: str,
135-    source_spans: Sequence[Mapping[str, Any]],
136-    content_hash: str,
137-    chunker_id: str,
138-    chunker_version: str,
139:    chunk_policy_hash: str,
140-) -> str:
141-    validate_hash_id(document_id, expected_prefix="doc")
142-    if not source_spans:
143-        raise ValueError("source_spans must be non-empty")
144-    for value, name in (
145-        (content_hash, "content_hash"),
146-        (chunker_id, "chunker_id"),
147-        (chunker_version, "chunker_version"),
148:        (chunk_policy_hash, "chunk_policy_hash"),
149-    ):
150-        if not value.strip():
151-            raise ValueError(f"{name} must be non-empty")
152-
153-    projection = {
154-        "document_id": document_id,
155-        "source_spans": list(source_spans),
156-        "content_hash": content_hash,
157-        "chunker_id": chunker_id,
158-        "chunker_version": chunker_version,
159:        "chunk_policy_hash": chunk_policy_hash,
160-    }
161-    return _hash_id("chk", canonical_json_bytes(projection))
162-
163-
164-def embedding_build_id(
--
166-    chunk_manifest_hash: str,
167-    model_id: str,
168-    model_revision: str | None,
169-    vector_dimension: int,
170-    vector_dtype: str,
171:    embedding_policy_hash: str,
172-    implementation_id: str,
173-    implementation_version: str,
174-) -> str:
175-    if (
176-        isinstance(vector_dimension, bool)
--
178-        or vector_dimension <= 0
179-    ):
180-        raise ValueError("vector_dimension must be a positive integer")
181-
182-    _validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash")
183:    _validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash")
184-
185-    projection = {
186-        "chunk_manifest_hash": chunk_manifest_hash,
187-        "model_id": model_id,
188-        "model_revision": model_revision,
189-        "vector_dimension": vector_dimension,
190-        "vector_dtype": vector_dtype,
191:        "embedding_policy_hash": embedding_policy_hash,
192-        "implementation_id": implementation_id,
193-        "implementation_version": implementation_version,
194-    }
195-
196-    for key, value in projection.items():
--
208-    manifest_schema_id: str,
209-    manifest_version: str,
210-    record_schema_id: str,
211-    manifest_hash: str,
212-    input_manifest_refs: Sequence[Mapping[str, Any]],
213:    policy_hash: str,
214-) -> str:
215-    """Return a deterministic identity for a canonical intake manifest."""
216-    for name, value in (
217-        ("manifest_schema_id", manifest_schema_id),
218-        ("manifest_version", manifest_version),
--
220-    ):
221-        if not isinstance(value, str) or not value.strip():
222-            raise ValueError(f"{name} must be a non-empty string")
223-
224-    _validate_raw_hash(manifest_hash, field="manifest_hash")
225:    _validate_raw_hash(policy_hash, field="policy_hash")
226-
227-    if isinstance(input_manifest_refs, (str, bytes)) or not isinstance(
228-        input_manifest_refs, Sequence
229-    ):
230-        raise ValueError("input_manifest_refs must be a sequence of references")
--
280-        "manifest_schema_id": manifest_schema_id,
281-        "manifest_version": manifest_version,
282-        "record_schema_id": record_schema_id,
283-        "manifest_hash": manifest_hash,
284-        "input_manifest_refs": normalized_refs,
285:        "policy_hash": policy_hash,
286-    }
287-
288-    return _hash_id("mft", canonical_json_bytes(projection))
289-
290-
--
296-    document_manifest_hash: str,
297-    message_manifest_id: str,
298-    message_manifest_hash: str,
299-    chunker_id: str,
300-    chunker_version: str,
301:    chunk_policy_hash: str,
302-    record_schema_id: str,
303-    manifest_schema_id: str = "cics.chunks_manifest.v1",
304-    manifest_version: str = "1",
305-) -> str:
306-    """Return a deterministic identity for a chunk manifest build.
--
317-
318-    for name, value in (
319-        ("source_manifest_hash", source_manifest_hash),
320-        ("document_manifest_hash", document_manifest_hash),
321-        ("message_manifest_hash", message_manifest_hash),
322:        ("chunk_policy_hash", chunk_policy_hash),
323-    ):
324-        _validate_raw_hash(value, field=name)
325-
326-    for name, value in (
327-        ("chunker_id", chunker_id),
--
342-        "document_manifest_hash": document_manifest_hash,
343-        "message_manifest_id": message_manifest_id,
344-        "message_manifest_hash": message_manifest_hash,
345-        "chunker_id": chunker_id,
346-        "chunker_version": chunker_version,
347:        "chunk_policy_hash": chunk_policy_hash,
348-        "record_schema_id": record_schema_id,
349-    }
350-    return _hash_id("mft", canonical_json_bytes(projection))
351-
352-def new_artifact_id() -> str:

## Assistant

This establishes that CICS already has a **chunking policy projection**, and chunk identity is already bound to its hash. We should extend that existing contract rather than introduce a parallel policy mechanism.

The current projection contains only four settings:

- `chunker_id`
- `chunker_version`
- `max_chunk_codepoints`
- `max_overlap_codepoints`

That is sufficient to identify the current configuration, but it does not yet encode the hybrid algorithm's behavioral rules. Two implementations could use the same four values and produce different chunks while reporting the same policy hash.

**The gap is policy completeness, not policy infrastructure.**

The hybrid policy needs to account for:
1. Turn-window segmentation and preservation of adjacent conversational turns.
2. Oversized-turn splitting: message boundaries first, content boundaries second.
3. Overlap placement preferences: message or sentence boundaries, within the 400-code-point ceiling.
4. Eligible roles: user and assistant only.
5. Active-branch selection: root-to-current-node ancestry, traversing structural nodes without emitting their content.
6. Null current-node behavior: zero chunks and `no_active_branch`.
7. Unicode code-point offsets, end-exclusive.
8. Exact UTF-8 content hashing with BLAKE3.

Before changing the projection, let's locate how the existing policy hash is calculated and where the active configuration lives.

Run this single command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && rg -n --glob '!**/__pycache__/**' --glob '!**/.venv/**' 'chunking_policy_projection|processing_policy_projection|chunk_policy_hash|blake3_hex|canonical_json_bytes|chunking_policy' src tests config schemas
```

We'll preserve the existing identity architecture and make the policy hash represent the actual chunking behavior before implementing the chunker.

## User

schemas/chunk_manifest_metadata_v1.json \
61:    "**chunk_policy_hash**": { \
85:    "**chunk_policy_hash**", \
&#x20;\
tests/unit/test_schemas.py \
314:        "**chunk_policy_hash**": "3" \* 64, \
&#x20;\
schemas/chunk_record_v1.json \
29:    "**chunk_policy_hash**": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
38:  "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "content_hash", "chunker_id", "chunk\
er_version", "**chunk_policy_hash**"], \
&#x20;\
tests/unit/test_chatgpt_export.py \
13:from cics.provenance.hashing import **blake3_hex** \
216:    assert record["content_hash"] == **blake3_hex**(b"") \
224:    assert parsed.source_record["content_hash"] == **blake3_hex**(raw) \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
24:from cics.provenance.hashing import **blake3_hex** \
225:    exact_hash = **blake3_hex**(raw_bytes) \
332:            "content_hash": **blake3_hex**(projected_content.encode("utf-8")), \
&#x20;\
tests/unit/test_chunk_manifest.py \
14:from cics.provenance import **blake3_hex**, chunk_id, chunk_manifest_id \
32:        "content_hash": **blake3_hex**(content.encode("utf-8")), \
46:        "cics.provenance.hashing", fromlist=["**blake3_hex**"] \
47:    ).**blake3_hex**(content.encode("utf-8")) \
54:        "**chunk_policy_hash**": POLICY_HASH, \
67:        "**chunk_policy_hash**": POLICY_HASH, \
81:        "**chunk_policy_hash**": POLICY_HASH, \
99:        "**chunk_policy_hash**": fields["**chunk_policy_hash**"], \
184:    from cics.provenance.hashing import **blake3_hex** \
186:    content_hash = **blake3_hex**(content.encode("utf-8")) \
193:        "**chunk_policy_hash**": POLICY_HASH, \
206:        "**chunk_policy_hash**": POLICY_HASH, \
&#x20;\
src/cics/corpus/manifest.py \
10:from cics.provenance import **blake3_hex**, manifest_id \
145:    return **blake3_hex**(manifest_bytes) \
&#x20;\
tests/unit/test_identity.py \
18:from cics.provenance.hashing import **blake3_hex** \
141:    content_hash = **blake3_hex**(b"hello world") \
142:    policy_hash = **blake3_hex**(b"chunk policy") \
153:        **chunk_policy_hash**=policy_hash, \
164:        **chunk_policy_hash**=policy_hash, \
185:        "chunk_manifest_hash": **blake3_hex**(b"chunk manifest"), \
190:        "embedding_policy_hash": **blake3_hex**(b"embedding policy"), \
226:        "chunk_manifest_hash": **blake3_hex**(b"chunk manifest"), \
231:        "embedding_policy_hash": **blake3_hex**(b"embedding policy"), \
245:        "source_manifest_hash": **blake3_hex**(b"sources"), \
247:        "document_manifest_hash": **blake3_hex**(b"documents"), \
249:        "message_manifest_hash": **blake3_hex**(b"messages"), \
252:        "**chunk_policy_hash**": **blake3_hex**(b"chunk policy"), \
268:    ("source_manifest_hash", **blake3_hex**(b"changed sources")), \
270:    ("document_manifest_hash", **blake3_hex**(b"changed documents")), \
272:    ("message_manifest_hash", **blake3_hex**(b"changed messages")), \
275:    ("**chunk_policy_hash**", **blake3_hex**(b"changed chunk policy")), \
294:    ("**chunk_policy_hash**", "0" \* 63), \
317:        "manifest_hash": **blake3_hex**(b"canonical manifest bytes"), \
319:        "policy_hash": **blake3_hex**(b"intake policy"), \
333:        "manifest_hash": **blake3_hex**(b"documents"), \
338:        "manifest_hash": **blake3_hex**(b"sources"), \
344:        "manifest_hash": **blake3_hex**(b"messages"), \
346:        "policy_hash": **blake3_hex**(b"policy"), \
359:        "manifest_hash": **blake3_hex**(b"messages"), \
361:        "policy_hash": **blake3_hex**(b"policy"), \
366:        \*\*{\*\*base, "policy_hash": **blake3_hex**(b"different policy")} \
374:                "manifest_hash": **blake3_hex**(b"documents"), \
398:            manifest_hash=**blake3_hex**(b"messages"), \
400:            policy_hash=**blake3_hex**(b"policy"), \
&#x20;\
src/cics/corpus/chunk_manifest.py \
10:from cics.provenance.hashing import **blake3_hex** \
86:            record["**chunk_policy_hash**"], \
100:        expected_content_hash = **blake3_hex**(record["content"].encode("utf-8")) \
111:                **chunk_policy_hash**=record["**chunk_policy_hash**"], \
154:    return **blake3_hex**(manifest_bytes) \
228:            **chunk_policy_hash**=metadata_record["**chunk_policy_hash**"], \
240:                or record["**chunk_policy_hash**"] != metadata_record["**chunk_policy_hash**"] \
285:            expected_message_hash = **blake3_hex**(message["content"].encode("utf-8")) \
&#x20;\
tests/unit/test_config.py \
134:def test\_**processing_policy_projection**\_contains_expected_fields(tmp_path: Path) -> None: \
138:    projection = load_config(config_path).**processing_policy_projection**() \
160:def test\_**processing_policy_projection**\_excludes_deployment_settings(tmp_path: Path) -> None: \
175:    original = load_config(original_path).**processing_policy_projection**() \
176:    deployment = load_config(deployment_path).**processing_policy_projection**() \
192:def test\_**processing_policy_projection**\_changes_with_semantic_settings( \
204:    original = load_config(original_path).**processing_policy_projection**() \
205:    changed = load_config(changed_path).**processing_policy_projection**() \
214:    assert config.**chunking_policy_projection**() == { \
232:def test\_**processing_policy_projection**\_composes_subsystem_projections( \
239:    assert config.**processing_policy_projection**() == { \
240:        "chunking": config.**chunking_policy_projection**(), \
&#x20;\
src/cics/config/models.py \
73:    def **chunking_policy_projection**(self) -> dict[str, object]\: \
101:    def **processing_policy_projection**(self) -> dict[str, object]\: \
109:            "chunking": self.**chunking_policy_projection**(), \
&#x20;\
src/cics/provenance/identity.py \
8:from .hashing import HASH_HEX_LENGTH, **blake3_hex**, **canonical_json_bytes** \
30:    return f"{prefix}\_{**blake3_hex**(payload)}" \
63:        + **canonical_json_bytes**(canonical_document) \
120:    payload = document_id.encode("ascii") + b"\0" + **canonical_json_bytes**(projection) \
139:    **chunk_policy_hash**: str, \
148:        (**chunk_policy_hash**, "**chunk_policy_hash**"), \
159:        "**chunk_policy_hash**": **chunk_policy_hash**, \
161:    return \_hash_id("chk", **canonical_json_bytes**(projection)) \
202:    return \_hash_id("emb", **canonical_json_bytes**(projection)) \
288:    return \_hash_id("mft", **canonical_json_bytes**(projection)) \
301:    **chunk_policy_hash**: str, \
322:        ("**chunk_policy_hash**", **chunk_policy_hash**), \
347:        "**chunk_policy_hash**": **chunk_policy_hash**, \
350:    return \_hash_id("mft", **canonical_json_bytes**(projection)) \
&#x20;\
src/cics/provenance/\_\_init\_\_.py \
1:from .hashing import **blake3_hex**, **canonical_json_bytes**, hash_canonical_json, hash_file \
20:    "**blake3_hex**", \
21:    "**canonical_json_bytes**", \
&#x20;\
src/cics/provenance/hashing.py \
13:def **blake3_hex**(data: bytes) -> str: \
29:def **canonical_json_bytes**(value: Any) -> bytes: \
49:    return **blake3_hex**(**canonical_json_bytes**(value))\
&#x20;\
&#x20;

## Assistant

The search confirms that `chunk_policy_hash` is already part of chunk-record identity and chunk-manifest identity, but the current configuration model does not calculate or expose that hash itself. The existing canonical JSON and BLAKE3 utilities provide the mechanism to do so.

One important distinction: `processing_policy_projection()` combines chunking, embedding, and vector-store semantics. The chunk manifest needs a hash of the **chunking projection alone**, so changes to embedding or vector-store settings do not invalidate chunk identities.

Before modifying the model, let's verify the canonical hashing API and its existing call sites. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,90p' src/cics/provenance/hashing.py && sed -n '1,90p' src/cics/config/__init__.py && rg -n --glob '!**/__pycache__/**' --glob '!**/.venv/**' 'hash_canonical_json\(' src tests
```

The intended addition is a `chunking_policy_hash()` method on `CICSConfig`, calculated from `chunking_policy_projection()` using canonical JSON and BLAKE3. It will give the chunker one authoritative policy hash without coupling chunk identity to embedding or vector-store configuration.

## User

from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Any \
&#x20;\
import blake3 \
&#x20;\
&#x20;\
HASH_HEX_LENGTH = 64 \
&#x20;\
&#x20;\
def blake3_hex(data: bytes) -> str: \
&#x20;   return blake3.blake3(data).hexdigest() \
&#x20;\
&#x20;\
def hash_file(path: str | Path, \*, chunk_size: int = 1024 \* 1024) -> str: \
&#x20;   resolved = Path(path).expanduser().resolve() \
&#x20;   if not resolved.is_file(): \
&#x20;       raise ValueError(f"Not a file: {resolved}") \
&#x20;\
&#x20;   digest = blake3.blake3() \
&#x20;   with resolved.open("rb") as handle: \
&#x20;       for chunk in iter(lambda: handle.read(chunk_size), b""): \
&#x20;           digest.update(chunk) \
&#x20;   return digest.hexdigest() \
&#x20;\
&#x20;\
def canonical_json_bytes(value: Any) -> bytes: \
&#x20;   """Serialize a policy/identity projection deterministically. \
&#x20;\
&#x20;   Record manifests use their schema-defined field order. This helper is for \
&#x20;   hash projections whose contract declares object-key order insignificant. \
&#x20;   """ \
&#x20;\
&#x20;   return ( \
&#x20;       json.dumps( \
&#x20;           value, \
&#x20;           ensure_ascii=False, \
&#x20;           sort_keys=True, \
&#x20;           separators=(",", ":"), \
&#x20;           allow_nan=False, \
&#x20;       ) \
&#x20;       + "\n" \
&#x20;   ).encode("utf-8") \
&#x20;\
&#x20;\
def hash_canonical_json(value: Any) -> str: \
&#x20;   return blake3_hex(canonical_json_bytes(value)) \
from .loader import ConfigError, load_config \
from .models import CICSConfig \
&#x20;\
\_\_all\_\_ = ["CICSConfig", "ConfigError", "load_config"] \
src/cics/provenance/hashing.py \
48:def **hash_canonical_json(**&#x76;alue: Any) -> str:\
&#x20;\
&#x20;

## Assistant

The hashing utility is already suitable: it sorts object keys, uses compact UTF-8 JSON, appends one LF, and hashes the exact bytes with BLAKE3.

The next change should be deliberately small: add `chunking_policy_hash()` to `CICSConfig` and test it against `hash_canonical_json()`. We should not yet expand the policy projection with behavioral fields until we formalize those fields and their values.

Run this command to make that change and execute the focused tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python - <<'PY'
from pathlib import Path

models_path = Path("src/cics/config/models.py")
models = models_path.read_text(encoding="utf-8")

import_anchor = "from pathlib import Path\n"
import_replacement = (
    "from pathlib import Path\n\n"
    "from cics.provenance.hashing import hash_canonical_json\n"
)
method_anchor = '''    def embedding_policy_projection(self) -> dict[str, object]:
'''
method_replacement = '''    def chunking_policy_hash(self) -> str:
        """Return the canonical BLAKE3 hash of the chunking policy."""

        return hash_canonical_json(self.chunking_policy_projection())

    def embedding_policy_projection(self) -> dict[str, object]:
'''

if models.count(import_anchor) != 1:
    raise SystemExit("Expected import anchor exactly once; no files changed.")
if models.count(method_anchor) != 1:
    raise SystemExit("Expected method anchor exactly once; no files changed.")

models = models.replace(import_anchor, import_replacement, 1)
models = models.replace(method_anchor, method_replacement, 1)
models_path.write_text(models, encoding="utf-8")

test_path = Path("tests/unit/test_config.py")
tests = test_path.read_text(encoding="utf-8")

test_import = "from cics.config import ConfigError, load_config\n"
test_import_replacement = (
    "from cics.config import ConfigError, load_config\n"
    "from cics.provenance.hashing import hash_canonical_json\n"
)
test_anchor = "def test_subsystem_policy_projections(tmp_path: Path) -> None:\n"
test_replacement = '''def test_chunking_policy_hash_uses_canonical_chunking_projection(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    config = load_config(config_path)

    assert config.chunking_policy_hash() == hash_canonical_json(
        config.chunking_policy_projection()
    )


def test_subsystem_policy_projections(tmp_path: Path) -> None:
'''

if tests.count(test_import) != 1:
    raise SystemExit("Expected test import anchor exactly once.")
if tests.count(test_anchor) != 1:
    raise SystemExit("Expected test insertion anchor exactly once.")

tests = tests.replace(test_import, test_import_replacement, 1)
tests = tests.replace(test_anchor, test_replacement, 1)
test_path.write_text(tests, encoding="utf-8")
PY
```

Then run the focused test command:

```bash
.venv/bin/python -m pytest tests/unit/test_config.py -q
```

No commit or push.

## User

..........................                                                                                                                           [100%] \
**26 passed** in 0.12s\
&#x20;\
&#x20;

## Assistant

The chunking-policy hash method passes its focused tests: **26 passed**.

Next, verify the complete unit suite and whitespace integrity before proceeding:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -m pytest tests/unit -q && git diff --check && git status --short
```

This checks for regressions and confirms the current uncommitted change set. No commit or push.

## User

.................................................................................................................................................... [ 62%] \
..........................................................................................                                                           [100%] \
**238 passed** in 6.29s \
tests/unit/test_chunk_manifest.py:342: new blank line at EOF.\
&#x20;\
&#x20;

## Assistant

The full unit suite passes: **238 passed**. The only reported issue is an extra blank line at the end of `tests/unit/test_chunk_manifest.py`.

Remove trailing blank lines while preserving the final newline, then verify:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_chunk_manifest.py")
text = path.read_text(encoding="utf-8")
path.write_text(text.rstrip() + "\n", encoding="utf-8")
PY
git diff --check && git status --short
```

This is a whitespace-only correction.

## User

git diff --check && git status --short
 M src/cics/config/models.py
 M src/cics/corpus/validation.py
 M tests/unit/test_chunk_manifest.py
 M tests/unit/test_config.py
 M tests/unit/test_corpus_validation.py

## Assistant

`git diff --check` is now clean. The five modified files are expected:

- `src/cics/config/models.py` — canonical chunking-policy hash method.
- `src/cics/corpus/validation.py` — per-document source-order enforcement.
- `tests/unit/test_config.py` — chunking-policy hash test.
- `tests/unit/test_corpus_validation.py` — source-order regression tests.
- `tests/unit/test_chunk_manifest.py` — lineage regression tests.

**Current validation: 238 unit tests passing; no whitespace errors.**

Next, we should formalize the complete hybrid chunking policy projection before implementing the chunker. The hash currently identifies the existing configuration fields, but not yet all the behavioral decisions we've established.

## User

lets do it

## Assistant

First, we need to define the complete policy contract without changing the chunker or manifest schemas yet.

The policy projection must capture every behavior that can change chunk output or its interpretation—not deployment settings or downstream embedding/vector-store choices. That includes:

- Turn-window segmentation and conversational-turn preservation.
- Active-branch selection and structural-node traversal.
- Included message roles.
- Oversized-turn splitting behavior.
- Maximum chunk size and overlap.
- Boundary preferences for splitting and overlap.
- Unicode code-point offset semantics and end-exclusive ranges.
- Content hashing algorithm and encoding.
- Deterministic chunk ordering.
- Explicit handling of a conversation with no active branch.

Run this inspection command so we can align the contract with the existing model and configuration structure:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,280p' src/cics/config/models.py && sed -n '1,260p' tests/unit/test_config.py && find src/cics -maxdepth 2 -type d | sort
```

I'll use the actual code structure to define the versioned policy projection and its tests before touching chunking implementation.

## User

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from cics.provenance.hashing import hash_canonical_json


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
        """Return chunking settings that affect chunk output identity."""

        return {
            "chunker_id": self.chunking.chunker_id,
            "chunker_version": self.chunking.chunker_version,
            "max_chunk_codepoints": self.chunking.max_chunk_codepoints,
            "max_overlap_codepoints": self.chunking.max_overlap_codepoints,
        }

    def chunking_policy_hash(self) -> str:
        """Return the canonical BLAKE3 hash of the chunking policy."""

        return hash_canonical_json(self.chunking_policy_projection())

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
from pathlib import Path

import pytest

from cics.config import ConfigError, load_config
from cics.provenance.hashing import hash_canonical_json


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
max_chunk_codepoints = 4000
max_overlap_codepoints = 400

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



def test_missing_required_section_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_without_runtime = VALID_CONFIG.replace(
        '[runtime]\ncheckpoint_root = "runtime/checkpoints"\nlog_root = "runtime/logs"\n',
        "",
    )
    assert config_without_runtime != VALID_CONFIG
    config_path.write_text(config_without_runtime, encoding="utf-8")

    with pytest.raises(ConfigError, match="Missing required configuration sections"):
        load_config(config_path)

def test_missing_required_key_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(
        VALID_CONFIG.replace('chunker_version = "1"', ""),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError):
        load_config(config_path)

def test_invalid_toml_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text("[paths\\ndata_root = ", encoding="utf-8")

    with pytest.raises(ConfigError, match="Invalid TOML"):
        load_config(config_path)


def test_missing_configuration_file_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Configuration file not found"):
        load_config(tmp_path / "missing.toml")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("vector_dimension = 768", "vector_dimension = true"),
        ("vector_dimension = 768", "vector_dimension = 0"),
        ("port = 6333", "port = false"),
        ("port = 6333", "port = 0"),
        ("normalize = false", 'normalize = "false"'),
        ("max_chunk_codepoints = 4000", "max_chunk_codepoints = true"),
        ("max_chunk_codepoints = 4000", "max_chunk_codepoints = 0"),
        ("max_overlap_codepoints = 400", "max_overlap_codepoints = 4000"),
    ],
)
def test_invalid_configuration_types_and_bounds_fail_closed(
    tmp_path: Path,
    old: str,
    new: str,
) -> None:
    config_path = tmp_path / "invalid.toml"
    assert VALID_CONFIG.count(old) == 1
    config_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8")

    with pytest.raises(ConfigError):
        load_config(config_path)

def test_processing_policy_projection_contains_expected_fields(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")

    projection = load_config(config_path).processing_policy_projection()

    assert projection == {
        "chunking": {
            "chunker_id": "cics.chat_chunker",
            "chunker_version": "1",
            "max_chunk_codepoints": 4000,
            "max_overlap_codepoints": 400,
        },
        "embeddings": {
            "model_id": "nomic-ai/nomic-embed-text-v1.5",
            "model_revision": None,
            "vector_dimension": 768,
            "vector_dtype": "float32",
            "normalize": False,
        },
        "vector_store": {
            "distance_metric": "cosine",
        },
    }


def test_processing_policy_projection_excludes_deployment_settings(tmp_path: Path) -> None:
    original_path = tmp_path / "original.toml"
    deployment_path = tmp_path / "deployment.toml"

    original_path.write_text(VALID_CONFIG, encoding="utf-8")
    deployment_config = (
        VALID_CONFIG
        .replace('data_root = "data"', 'data_root = "/srv/cics/data"')
        .replace('runtime_root = "runtime"', 'runtime_root = "/var/lib/cics"')
        .replace('host = "127.0.0.1"', 'host = "192.0.2.10"')
        .replace("port = 6333", "port = 7444")
        .replace('device = "cpu"', 'device = "cuda:0"')
    )
    deployment_path.write_text(deployment_config, encoding="utf-8")

    original = load_config(original_path).processing_policy_projection()
    deployment = load_config(deployment_path).processing_policy_projection()

    assert original == deployment


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('chunker_version = "1"', 'chunker_version = "2"'),
        ("max_chunk_codepoints = 4000", "max_chunk_codepoints = 5000"),
        ("max_overlap_codepoints = 400", "max_overlap_codepoints = 500"),
        ('vector_dtype = "float32"', 'vector_dtype = "float64"'),
        ("normalize = false", "normalize = true"),
        ('distance_metric = "cosine"', 'distance_metric = "dot"'),
    ],
)
def test_processing_policy_projection_changes_with_semantic_settings(
    tmp_path: Path,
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

    assert config.chunking_policy_projection() == {
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
        "max_chunk_codepoints": 4000,
        "max_overlap_codepoints": 400,
    }
    assert config.embedding_policy_projection() == {
        "model_id": "nomic-ai/nomic-embed-text-v1.5",
        "model_revision": None,
        "vector_dimension": 768,
        "vector_dtype": "float32",
        "normalize": False,
    }
    assert config.vector_store_policy_projection() == {
        "distance_metric": "cosine",
    }


def test_processing_policy_projection_composes_subsystem_projections(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    config = load_config(config_path)

    assert config.processing_policy_projection() == {
        "chunking": config.chunking_policy_projection(),
        "embeddings": config.embedding_policy_projection(),
        "vector_store": config.vector_store_policy_projection(),
    }
src/cics
src/cics/config
src/cics/config/__pycache__
src/cics/corpus
src/cics/corpus/__pycache__
src/cics/graph
src/cics/graph/__pycache__
src/cics/ingestion
src/cics/ingestion/__pycache__
src/cics/provenance
src/cics/provenance/__pycache__
src/cics/__pycache__

## Assistant

The configuration model has a clean separation between chunking, embedding, and vector-store policies. We should preserve that separation.

I would make the chunking projection a versioned contract with two categories:

1. **Configurable values:** chunker ID/version, maximum chunk size, maximum overlap.
2. **Algorithm semantics:** branch selection, role filtering, turn boundaries, oversized-turn splitting, overlap placement, offsets, content hashing, ordering, and empty-branch behavior.

One detail needs verification before I assign the contract values: the exact graph traversal and message-role conventions already implemented in CICS. We should describe actual repository behavior, not create a policy that contradicts it.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && rg -n --glob '*.py' --glob '!**/__pycache__/**' 'current_node|parent_id|children|recipient|author|role|source_order|active.branch|ancestry|turn' src/cics/graph src/cics/ingestion src/cics/corpus
```

Once we see those conventions, I'll define the complete projection and its regression tests. No chunker implementation or schema changes yet.

## User

src/cics/corpus/manifest.py \
46:        re**turn** schema \
52:    re**turn** resolved \
62:            re**turn** { \
67:            re**turn** [\_ordered_value(item, {}, root) for item in value] \
68:        re**turn** value \
81:        re**turn** ordered \
84:        re**turn** [\_ordered_value(item, item_schema, root) for item in value] \
85:    re**turn** value \
137:        re**turn** b"" \
138:    re**turn** ("\n".join(lines) + "\n").encode("utf-8") \
142:    """Re**turn** the BLAKE3 hash of exact manifest bytes.""" \
145:    re**turn** blake3_hex(manifest_bytes) \
&#x20;\
src/cics/graph/validation.py \
133:    **current_node**\_id = graph_record.get("**current_node**\_id") \
134:    if **current_node**\_id is not None and **current_node**\_id not in node_by_id: \
136:            f"Graph **current_node**\_id references missing node " \
137:            f"{**current_node**\_id!r}" \
140:    if not nodes and **current_node**\_id is not None: \
141:        errors.append("An empty graph cannot have a **current_node**\_id") \
325:        re**turn** \
336:        **parent_id** = node.get("parent_node_id") \
339:        if **parent_id** is None: \
341:        elif **parent_id** == node_identifier: \
345:        elif **parent_id** not in node_by_id: \
348:                f"{**parent_id**!r}" \
351:            parent\_**children** = node_by_id[**parent_id**].get( \
354:            if node_identifier not in parent\_**children**: \
356:                    f"Parent {**parent_id**!r} does not list node " \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
74:        re**turn** None \
80:        re**turn** ( \
98:        re**turn** "\n".join(part for part in parts if isinstance(part, str)) \
104:        re**turn** value \
108:    re**turn** "" \
112:    """Re**turn** deterministic pre-order DFS, preserving native child ordering.""" \
123:        **children** = mapping[current].get("**children**", []) \
124:        stack.extend(reversed(**children**)) \
131:    re**turn** ordered \
143:        **children** = node.get("**children**", []) \
150:        if not isinstance(**children**, list): \
152:                f"Node {native_id!r} has a non-list **children** field." \
154:        if any(not isinstance(child, str) or not child for child in **children**): \
158:        if len(**children**) != len(set(**children**)): \
163:        for child in **children**: \
175:            if native_id not in mapping[parent].get("**children**", []): \
185:    re**turn** roots[0] \
217:    current_native_id = data.get("**current_node**") \
283:    **role**\_counts: Counter[str] = Counter() \
293:        **author** = message.get("**author**") \
294:        if not isinstance(**author**, dict): \
296:                f"Message at node {native_id!r} has an invalid **author** object." \
298:        **role** = **author**.get("**role**") \
299:        if not isinstance(**role**, str) or not **role**: \
301:                f"Message at node {native_id!r} has no valid **author** **role**." \
329:            "**source_order**": message_order, \
330:            "**role**": **role**, \
347:                "**author**": **author**, \
348:                "**recipient**": message.get("**recipient**"), \
352:                "end\_**turn**": message.get("end\_**turn**"), \
361:        **author**\_name = **author**.get("name") \
362:        if isinstance(**author**\_name, str): \
363:            record["**author**\_name"] = **author**\_name \
371:        **role**\_counts[**role**] += 1 \
403:                node_ids[child] for child in native_node.get("**children**", []) \
422:        for child_native_id in mapping[parent_native_id].get("**children**", []): \
471:        "**current_node**\_id": ( \
482:            "source\_**current_node**": data.get("**current_node**"), \
511:        "**role**\_counts": dict(sorted(**role**\_counts.items())), \
518:    re**turn** ParsedConversation( \
536:    re**turn** parse_export_bytes( \
&#x20;\
src/cics/corpus/validation.py \
34:        re**turn** [] \
35:    re**turn** [json.loads(line) for line in data.decode("utf-8").splitlines()] \
53:    re**turn** indexed \
158:        orders = sorted(message["**source_order**"] for message in messages) \
162:                "**source_order** values" \
&#x20;\
src/cics/corpus/chunk_manifest.py \
34:        re**turn** result \
37:        re**turn** [\_ordered_value(item, item_schema) for item in value] \
38:    re**turn** value \
122:    re**turn** normalized \
143:        re**turn** (("\n".join(lines) + "\n") if lines else "").encode("utf-8") \
151:    """Re**turn** the BLAKE3 digest of the exact canonical JSONL bytes.""" \
154:    re**turn** blake3_hex(manifest_bytes) \
167:        re**turn** [] \
182:    re**turn** records \
332:                    message["**source_order**"],\
&#x20;\
&#x20;

## Assistant

The inspection confirms that ingestion already preserves native child ordering through deterministic pre-order DFS, records the active `current_node`, and assigns sequential `source_order` values. The graph validator also checks parent/child consistency.

One important distinction: the active-branch selection rule is a planned chunking behavior, not something the search output proves is already implemented. We should encode it as an explicit policy decision.

Before writing the projection, inspect the exact graph and message record fields:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '100,230p' src/cics/ingestion/chatgpt_export.py && sed -n '270,375p' src/cics/ingestion/chatgpt_export.py && sed -n '1,220p' schemas/graph_record_v1.json && sed -n '1,220p' schemas/message_record_v1.json
```

That will let us specify the branch and turn semantics against the actual schema, rather than guessing field names or meanings.

## User

if content_type in {"code", "execution_output"}:
        value = content.get("text", "")
        if not isinstance(value, str):
            raise ChatGPTExportError(f"{content_type!r} text field is not a string.")
        return value

    # These structures are preserved in metadata but are not projected
    # into retrieval text by this policy version.
    return ""


def _ordered_node_ids(mapping: dict[str, Any], root_id: str) -> list[str]:
    """Return deterministic pre-order DFS, preserving native child ordering."""
    ordered: list[str] = []
    visited: set[str] = set()
    stack = [root_id]

    while stack:
        current = stack.pop()
        if current in visited:
            raise ChatGPTExportError(f"Cycle or repeated node encountered: {current!r}")
        visited.add(current)
        ordered.append(current)
        children = mapping[current].get("children", [])
        stack.extend(reversed(children))

    if len(visited) != len(mapping):
        missing = sorted(set(mapping) - visited)
        raise ChatGPTExportError(
            f"Mapping contains nodes unreachable from its root: {missing[:10]!r}"
        )
    return ordered


def _validate_native_tree(mapping: dict[str, Any]) -> str:
    roots = []
    for native_id, node in mapping.items():
        if not isinstance(native_id, str) or not native_id:
            raise ChatGPTExportError("Mapping contains an empty or non-string node ID.")
        if not isinstance(node, dict):
            raise ChatGPTExportError(f"Mapping node {native_id!r} is not an object.")

        parent = node.get("parent")
        children = node.get("children", [])
        if parent in (None, ""):
            roots.append(native_id)
        elif not isinstance(parent, str) or parent not in mapping:
            raise ChatGPTExportError(
                f"Node {native_id!r} has an unresolved native parent {parent!r}."
            )
        if not isinstance(children, list):
            raise ChatGPTExportError(
                f"Node {native_id!r} has a non-list children field."
            )
        if any(not isinstance(child, str) or not child for child in children):
            raise ChatGPTExportError(
                f"Node {native_id!r} contains an invalid child reference."
            )
        if len(children) != len(set(children)):
            raise ChatGPTExportError(
                f"Node {native_id!r} contains duplicate child references."
            )

        for child in children:
            if child not in mapping:
                raise ChatGPTExportError(
                    f"Node {native_id!r} has an unresolved child {child!r}."
                )
            if mapping[child].get("parent") != native_id:
                raise ChatGPTExportError(
                    f"Parent/child relationship is not reciprocal: "
                    f"{native_id!r} -> {child!r}."
                )

        if parent not in (None, ""):
            if native_id not in mapping[parent].get("children", []):
                raise ChatGPTExportError(
                    f"Child/parent relationship is not reciprocal: "
                    f"{parent!r} -> {native_id!r}."
                )

    if len(roots) != 1:
        raise ChatGPTExportError(
            f"Expected exactly one mapping root; found {len(roots)}."
        )
    return roots[0]


def parse_export_bytes(
    raw_bytes: bytes,
    *,
    observed_name: str | None = None,
    schema_root: Path | None = None,
) -> ParsedConversation:
    """Parse one exact raw export payload into validated CICS records."""
    if not isinstance(raw_bytes, bytes) or not raw_bytes:
        raise ChatGPTExportError("Input must be non-empty raw bytes.")

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ChatGPTExportError("Input is not valid UTF-8 JSON.") from exc

    if not isinstance(data, dict):
        raise ChatGPTExportError("Conversation export root must be a JSON object.")

    conversation_id = data.get("conversation_id")
    if not isinstance(conversation_id, str) or not conversation_id:
        raise ChatGPTExportError("Export is missing a valid conversation_id.")

    mapping = data.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        raise ChatGPTExportError("Export is missing a non-empty mapping object.")

    root_native_id = _validate_native_tree(mapping)
    ordered_native_ids = _ordered_node_ids(mapping, root_native_id)

    current_native_id = data.get("current_node")
    if current_native_id in (None, ""):
        current_native_id = None
    elif current_native_id not in mapping:
        raise ChatGPTExportError(
            f"Current node {current_native_id!r} is absent from mapping."
        )

    exact_hash = blake3_hex(raw_bytes)
    source_identifier = source_id(SOURCE_FORMAT, raw_bytes)
    document_identifier = document_id_from_native(
        SOURCE_FORMAT,
        "conversation",
        conversation_id,
    for native_id, node in mapping.items():
        message = node.get("message")
        if isinstance(message, dict):
            native_message_id = message.get("id")
            locator = (
                native_message_id
                if isinstance(native_message_id, str) and native_message_id.strip()
                else native_id
            )
            message_ids[native_id] = message_id(document_identifier, locator)

    message_records = []
    message_by_native_node: dict[str, dict[str, Any]] = {}
    role_counts: Counter[str] = Counter()
    content_type_counts: Counter[str] = Counter()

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
sed: can't read schemas/graph_record_v1.json: No such file or directory

## Assistant

This confirms the ingestion contract provides the information needed for branch-aware chunking:

- `current_node` identifies the active endpoint.
- `parent` and `children` define the conversation tree.
- Native child ordering is preserved by pre-order DFS.
- Messages carry `role`, `content`, `content_type`, `parent_message_id`, and `metadata.end_turn`.
- Structural nodes without messages remain part of the graph.
- Message `source_order` reflects deterministic traversal order.

The missing `schemas/graph_record_v1.json` path is not a blocker; that filename simply isn't present at the location queried.

**Proposed hybrid policy projection**

| Policy field | Contract |
|---|---|
| `policy_schema_version` | 1 |
| `segmentation` | Conversational turn windows |
| `active_branch` | Root-to-`current_node` ancestry |
| `structural_nodes` | Traverse, but emit no content |
| `included_roles` | `user`, `assistant` |
| `turn_preservation` | Preserve complete adjacent turns where limits permit |
| `oversized_turns` | Split at message boundaries, then content boundaries |
| `max_chunk_codepoints` | 4,000 |
| `max_overlap_codepoints` | 400 |
| `overlap_boundaries` | Prefer message or sentence boundaries |
| `offset_unit` | Unicode code points |
| `offset_convention` | End-exclusive |
| `content_hash` | BLAKE3 over exact UTF-8 content |
| `ordering` | Document ID, chunk ordinal, chunk ID |
| `no_active_branch` | Emit zero chunks; reason `no_active_branch` |

One semantic detail remains important before we freeze this: `metadata.end_turn` is available in the message records. We should establish whether it is authoritative for determining conversational turn boundaries, rather than relying only on role alternation.

Run this final inspection:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && find schemas -maxdepth 1 -type f -printf '%f\n' | sort && rg -n 'end_turn|chunk_policy_hash|chunk_ordinal|start_offset|end_offset' schemas src tests
```

Then we can freeze the policy contract and add tests for its canonical projection and hash.
