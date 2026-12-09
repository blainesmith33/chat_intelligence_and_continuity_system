"""Interpret technical chat passages for retrieval-time ranking."""

import re
from collections.abc import Mapping
from typing import Any

_OUTPUT_RECORD = re.compile(
    r'"(?:artifact_type|record_type)"\s*:\s*"(?:execution_[\w-]+|tool_result)"'
)
_TERMINAL_DIAGNOSTIC = re.compile(
    r"(?m)^\s*(?:Traceback \(most recent call last\):|[\w.-]+: (?:command not found|Permission denied))"
)
_IMPLEMENTATION_LANGUAGES = {
    "bash", "c", "c++", "c#", "go", "java", "javascript", "lua",
    "php", "python", "ruby", "rust", "sql", "typescript",
}


def retrieval_content_kind(
    chunk: Mapping[str, Any],
    messages: Mapping[str, Mapping[str, Any]],
) -> str:
    """Recognize execution output independently of the existing language label."""
    text = chunk["content"]
    language = chunk.get("language")
    spans = chunk["source_spans"]
    metadata = chunk.get("metadata", {})
    if len(spans) == 1 and metadata.get("block_fragment"):
        message = messages[spans[0]["message_id"]]
        text = message["content"][metadata["block_start_offset"]:metadata["block_end_offset"]]

    if language == "json" and _OUTPUT_RECORD.search(text):
        return "execution_output"
    if language in {"bash", "text", "other"} and _TERMINAL_DIAGNOSTIC.search(text):
        return "execution_output"
    if language in _IMPLEMENTATION_LANGUAGES:
        return "implementation"
    if language in {"json", "yaml", "toml", "ini", "config"}:
        return "structured_example"
    return "conversation"
