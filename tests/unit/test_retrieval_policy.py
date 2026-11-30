import pytest

from cics.corpus.retrieval_policy import (
    build_retrieval_policy_projection,
    evaluate_message_eligibility,
)


def record(role="user", channel=None, recipient="all", content_type="text", content="Example"):
    return {
        "role": role,
        "content": content,
        "metadata": {
            "channel": channel,
            "recipient": recipient,
            "source_content": {"content_type": content_type},
        },
    }


@pytest.mark.parametrize(
    ("message", "expected_reason"),
    [
        (record(), "eligible_user_text"),
        (record(content_type="multimodal_text"), "eligible_user_text"),
        (record(role="assistant", channel="final"), "eligible_assistant_final_text"),
    ],
)
def test_allowlisted_message_classes_are_eligible(message, expected_reason):
    decision = evaluate_message_eligibility(message)
    assert decision.eligible is True
    assert decision.reason == expected_reason


@pytest.mark.parametrize(
    "message",
    [
        record(role="assistant", channel=None, content_type="thoughts"),
        record(role="assistant", channel="analysis", content_type="text"),
        record(role="assistant", channel="commentary", content_type="text"),
        record(role="assistant", channel="final", recipient="web.run"),
        record(role="assistant", channel="final", content_type="code"),
        record(role="tool", content_type="text"),
        record(role="system", content_type="text"),
        record(role="user", channel="commentary"),
        record(role="user", recipient="web.run"),
        record(role="user", content_type="code"),
        record(role="user", content="   "),
        record(role="assistant", channel="final", content=""),
        record(role="assistant", channel="final", content=None),
    ],
)
def test_non_allowlisted_or_empty_messages_fail_closed(message):
    decision = evaluate_message_eligibility(message)
    assert decision.eligible is False


def test_missing_or_malformed_metadata_fails_closed():
    assert not evaluate_message_eligibility({"role": "user", "content": "Text"}).eligible
    assert not evaluate_message_eligibility({
        "role": "user", "content": "Text", "metadata": None
    }).eligible


def test_policy_projection_declares_versioned_allowlist():
    projection = build_retrieval_policy_projection()
    assert projection["policy_schema_id"] == "cics.retrieval_eligibility_policy.v1"
    assert projection["policy_schema_version"] == 1
    assert projection["default_decision"] == "exclude"
    assert projection["empty_projected_content"] == "exclude"
    assert projection["eligible_message_classes"] == [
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
    ]
