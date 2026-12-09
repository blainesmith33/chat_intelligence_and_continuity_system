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
        "chunking": load_config(config_path).chunking_policy_projection(),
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

    projection = config.chunking_policy_projection()
    assert projection["policy_schema_id"] == "cics.hybrid_chunking_policy.v1"
    assert projection["policy_schema_version"] == 1
    assert projection["chunker_id"] == "cics.chat_chunker"
    assert projection["chunker_version"] == "1"
    assert projection["max_chunk_codepoints"] == 4000
    assert projection["max_overlap_codepoints"] == 400
    assert projection["retrieval_eligibility"] == {
        "policy_schema_id": "cics.retrieval_eligibility_policy.v1",
        "policy_schema_version": 1,
        "eligible_message_classes": [
            {
                "role": "user",
                "channel": None,
                "recipient": "all",
                "content_types": ["text", "multimodal_text"],
            },
            {
                "role": "assistant",
                "channel": "final",
                "recipient": "all",
                "content_types": ["text"],
            },
        ],
        "default_decision": "exclude",
        "empty_projected_content": "exclude",
    }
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


def test_section_language_policy_has_distinct_identity_and_caps(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    legacy = load_config(config_path).chunking_policy_hash()
    config_path.write_text(
        VALID_CONFIG.replace('chunker_version = "1"', 'chunker_version = "2"'),
        encoding="utf-8",
    )
    config = load_config(config_path)
    policy = config.chunking_policy_projection()
    assert config.chunking_policy_hash() != legacy
    assert policy["policy_schema_version"] == 2
    assert policy["section"]["source"] == "document.metadata.corpus_section"
    assert policy["language"]["technical_max_codepoints"] == 2500
    assert policy["language"]["technical_max_overlap"] == 250
    assert policy["overlap"]["scope"] == "within_oversized_source_blocks"
