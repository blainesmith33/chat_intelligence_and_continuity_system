"""Versioned retrieval eligibility policy for preserved conversation messages."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

POLICY_SCHEMA_ID = "cics.retrieval_eligibility_policy.v1"
POLICY_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class EligibilityDecision:
    eligible: bool
    reason: str


def build_retrieval_policy_projection() -> dict[str, Any]:
    """Return the canonical, code-owned v1 eligibility contract."""

    return {
        "policy_schema_id": POLICY_SCHEMA_ID,
        "policy_schema_version": POLICY_SCHEMA_VERSION,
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


def evaluate_message_eligibility(
    message: Mapping[str, Any],
) -> EligibilityDecision:
    """Evaluate one normalized message; unknown combinations fail closed."""

    role = message.get("role")
    metadata = message.get("metadata")
    if not isinstance(metadata, Mapping):
        metadata = {}
    channel = metadata.get("channel")
    recipient = metadata.get("recipient")
    source_content = metadata.get("source_content")
    content_type = source_content.get("content_type") if isinstance(source_content, Mapping) else None

    if role == "user" and channel is None and recipient == "all":
        if content_type in {"text", "multimodal_text"}:
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return EligibilityDecision(True, "eligible_user_text")
            return EligibilityDecision(False, "empty_or_invalid_projected_content")

    if (
        role == "assistant"
        and channel == "final"
        and recipient == "all"
        and content_type == "text"
    ):
        content = message.get("content")
        if isinstance(content, str) and content.strip():
            return EligibilityDecision(True, "eligible_assistant_final_text")
        return EligibilityDecision(False, "empty_or_invalid_projected_content")

    return EligibilityDecision(False, "message_class_not_allowlisted")
