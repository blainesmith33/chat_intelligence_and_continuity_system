"""Versioned hybrid conversational chunking policy contract."""

from __future__ import annotations

from typing import Any

from cics.provenance.hashing import hash_canonical_json
from cics.corpus.retrieval_policy import build_retrieval_policy_projection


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
        "retrieval_eligibility": build_retrieval_policy_projection(),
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
