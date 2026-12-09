"""Section and language policy for normalized ChatGPT message text."""

from __future__ import annotations

import ast
import json
import re
from bisect import bisect_left, bisect_right
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from typing import Any

SECTION_LANGUAGE_CHUNKER_VERSION = "2"
LITERAL_EXAMPLE_CHUNKER_VERSION = "3"
SECTION_LANGUAGE_CHUNKER_VERSIONS = {
    SECTION_LANGUAGE_CHUNKER_VERSION, LITERAL_EXAMPLE_CHUNKER_VERSION,
}
CODE_MAX_CODEPOINTS = 2500
CODE_MAX_OVERLAP = 250
UNCLASSIFIED_SECTION = "unclassified"
PROSE = "prose"

FENCE_OPEN = re.compile(r" {0,3}(`{3,}|~{3,})[ \t]*(.*)")
FENCE_CLOSE = re.compile(r" {0,3}(`{3,}|~{3,})[ \t]*")
PARAGRAPH_END = re.compile(r"(?:\r\n|\n|\r(?!\n))(?:[ \t]*(?:\r\n|\n|\r(?!\n)))+")
LINE_END = re.compile(r"\r\n|\n|\r")
MARKDOWN_LINE = re.compile(r"([^\r\n]*)(?:\r\n|\n|\r|$)")
SENTENCE_END = re.compile(r"""[.!?]["')\]]*\s+""")
WORD_END = re.compile(r"\s+")
PYTHON_STATEMENT = re.compile(r"(?:def |async def |class |import |from \S+ import )")
CONFIG_ASSIGNMENT = re.compile(r"[A-Za-z_][\w.-]*\s*=\s*\S.*")
SHELL_SHEBANG = re.compile(r"#![^\r\n]*\b(?:bash|dash|sh|zsh)\b")
FENCED_SHELL_COMMAND = re.compile(
    r"(?:pwd|whoami|hostname|ls|tree)"
    r"|(?:cd|ls|find|mkdir|chmod|cp|mv|rm|pytest|ssh|sed|sudo|echo) +\S.*"
    r"|python(?:3)? +(?:-\S+|\S+\.py)(?: +.*)?"
    r"|(?:git|pip|podman|docker) +[a-z][a-z-]*(?: +.*)?"
)
PATH_LINE = re.compile(r"(?:~?/|\.\.?/|[A-Za-z]:[\\/])[^\s]*")
FILE_NAME = re.compile(
    r"[\w.~/&-]+\.(?:jsonl?|npy|py|sh|txt|md|ya?ml|toml|log|sqlite|csv|pdf|zip|stl)",
    re.ASCII | re.IGNORECASE,
)
RELATIVE_DIRECTORY = re.compile(r"[\w.-]+(?:/[\w.-]+)*/", re.ASCII)
SCP_LOCATION = re.compile(r"[\w.-]+@[\w.-]+:(?:~/|/)[^\s]+", re.ASCII)
SHELL_FILE_COMMAND = re.compile(r"(?:source|touch) +([^\s]+)", re.ASCII)
TREE_LINE = re.compile(r"(?m)^[ \t│]*(?:├─|└─)")
TERMINAL_PROMPT = re.compile(r"(?m)^[\w.-]+@[\w.-]+:[^\r\n]*[\$#] +\S")

LANGUAGE_ALIASES = {
    "py": "python",
    "python3": "python",
    "sh": "bash",
    "shell": "bash",
    "shellscript": "bash",
    "zsh": "bash",
    "yml": "yaml",
    "conf": "config",
    "js": "javascript",
    "ts": "typescript",
    "plaintext": "text",
    "md": "markdown",
}
LANGUAGE_LABEL = re.compile(r"[a-z0-9][a-z0-9_+#.\-]{0,63}", re.ASCII)


@dataclass(frozen=True)
class ChatBlock:
    start: int
    end: int
    language: str
    evidence: str
    fence_label: str | None = None
    fence_closed: bool | None = None


def conversation_section(document: Mapping[str, Any]) -> str:
    """Read an assigned source section without inferring one from chat text."""
    metadata = document.get("metadata", {})
    if not isinstance(metadata, Mapping):
        raise ValueError("document metadata must be an object")
    section = metadata.get("corpus_section", UNCLASSIFIED_SECTION)
    if not isinstance(section, str) or not section.strip() or section != section.strip():
        raise ValueError("document metadata corpus_section must be a nonempty, trimmed string")
    return section


def _technical_language(text: str) -> str | None:
    """Classify strong snippet signals without matching keywords in prose."""
    text = text.strip()
    if not text:
        return None
    if text[0] in "{[":
        try:
            if isinstance(json.loads(text), (dict, list)):
                return "json"
        except (ValueError, RecursionError):
            pass
    if PYTHON_STATEMENT.match(text):
        try:
            ast.parse(text)
            return "python"
        except (SyntaxError, ValueError, RecursionError):
            pass
    if SHELL_SHEBANG.match(text) or all(
        re.match(r"\$[ \t]+[a-zA-Z./_]", line) for line in text.splitlines()
    ):
        return "bash"
    lines = text.splitlines()
    if len(lines) >= 2 and all(CONFIG_ASSIGNMENT.fullmatch(line) for line in lines):
        return "config"
    return None


def _plain_blocks(text: str, start: int, end: int) -> Iterator[ChatBlock]:
    # Keep adjacent prose paragraphs together so turn packing can use them.
    prose_start = start
    paragraph_start = start
    paragraph_ends = [match.end() for match in PARAGRAPH_END.finditer(text, start, end)]
    for paragraph_end in (*paragraph_ends, end):
        if paragraph_start == paragraph_end:
            continue
        language = _technical_language(text[paragraph_start:paragraph_end])
        if language:
            if prose_start < paragraph_start:
                yield ChatBlock(prose_start, paragraph_start, PROSE, "plain_text")
            yield ChatBlock(paragraph_start, paragraph_end, language, "inferred_snippet")
            prose_start = paragraph_end
        paragraph_start = paragraph_end
    if prose_start < end:
        yield ChatBlock(prose_start, end, PROSE, "plain_text")


def _blocks(text: str, *, infer_literal_examples: bool) -> Iterator[ChatBlock]:
    plain_start = 0
    fence_start: int | None = None
    body_start = 0
    marker = label = ""

    for match in MARKDOWN_LINE.finditer(text):
        offset, end = match.span()
        if offset == end:
            break
        line = match[1]
        if fence_start is None:
            opener = FENCE_OPEN.fullmatch(line)
            if opener and not (opener[1].startswith("`") and "`" in opener[2]):
                yield from _plain_blocks(text, plain_start, offset)
                fence_start, body_start = offset, end
                marker = opener[1]
                label_parts = opener[2].split(maxsplit=1)
                label = label_parts[0].lower() if label_parts else ""
        else:
            closer = FENCE_CLOSE.fullmatch(line)
            if closer and closer[1][0] == marker[0] and len(closer[1]) >= len(marker):
                yield _fenced_block(
                    text, fence_start, end, body_start, offset, label, True,
                    infer_literal_examples=infer_literal_examples,
                )
                fence_start = None
                plain_start = end

    if fence_start is None:
        yield from _plain_blocks(text, plain_start, len(text))
    else:
        yield _fenced_block(
            text, fence_start, len(text), body_start, len(text), label, False,
            infer_literal_examples=infer_literal_examples,
        )


def _shell_file_command(line: str) -> bool:
    match = SHELL_FILE_COMMAND.fullmatch(line)
    return bool(match and ("/" in match[1] or FILE_NAME.fullmatch(match[1])))


def _unlabeled_fence_language(body: str, *, infer_literal_examples: bool) -> str | None:
    technical = _technical_language(body)
    if technical:
        return technical
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    if lines and all(
        FENCED_SHELL_COMMAND.fullmatch(line)
        or (infer_literal_examples and _shell_file_command(line))
        for line in lines
    ):
        return "bash"
    if TREE_LINE.search(body) or TERMINAL_PROMPT.search(body) or (
        lines and all(PATH_LINE.fullmatch(line) for line in lines)
    ):
        return "text"
    if infer_literal_examples and lines and all(
        PATH_LINE.fullmatch(line) or FILE_NAME.fullmatch(line)
        or RELATIVE_DIRECTORY.fullmatch(line) or SCP_LOCATION.fullmatch(line)
        for line in lines
    ):
        return "text"
    return None


def _fenced_block(
    text: str, start: int, end: int, body_start: int, body_end: int, label: str, closed: bool,
    *, infer_literal_examples: bool,
) -> ChatBlock:
    if LANGUAGE_LABEL.fullmatch(label):
        return ChatBlock(start, end, LANGUAGE_ALIASES.get(label, label), "fence_label", label, closed)
    inferred = None
    if not label:
        inferred = _unlabeled_fence_language(
            text[body_start:body_end], infer_literal_examples=infer_literal_examples,
        )
    return ChatBlock(
        start, end, inferred or "other", "inferred_snippet" if inferred else "needs_review",
        label or None, closed
    )


def chat_blocks(text: str, *, infer_literal_examples: bool = False) -> Iterator[ChatBlock]:
    """Partition source offsets into prose and technical blocks in original order."""
    pending = None
    for block in _blocks(text, infer_literal_examples=infer_literal_examples):
        if pending is not None:
            if not text[block.start:block.end].strip():
                pending = replace(pending, end=block.end)
                continue
            if text[pending.start:pending.end].strip():
                yield pending
            else:
                block = replace(block, start=pending.start)
        pending = block
    if pending is not None:
        yield pending


def block_windows(
    text: str, block: ChatBlock, maximum: int, overlap: int
) -> Iterator[tuple[int, int]]:
    """Split one oversized block with bounded, source-local overlap."""
    start, end = block.start, block.end
    if end - start <= maximum:
        yield start, end
        return
    boundaries = (LINE_END,) if block.evidence != "plain_text" else (
        PARAGRAPH_END, SENTENCE_END, LINE_END, WORD_END
    )
    ends = [
        [match.end() for match in pattern.finditer(text, start, end)]
        for pattern in boundaries
    ]
    while end - start > maximum:
        limit = start + maximum
        cut = limit
        hard_split = True
        for offsets in ends:
            index = bisect_right(offsets, limit) - 1
            if index >= 0 and offsets[index] >= start + (maximum + 1) // 2:
                cut = offsets[index]
                hard_split = False
                break
        yield start, cut

        # Prefer complete sentences or lines inside the overlap budget.
        # Hard-split long units still get a bounded overlap and always advance.
        earliest = max(start + 1, cut - overlap)
        next_start = cut
        for offsets in ends:
            index = bisect_left(offsets, earliest)
            if index < len(offsets) and offsets[index] < cut:
                next_start = offsets[index]
                break
        if hard_split and next_start == cut:
            next_start = earliest
        start = next_start
    yield start, end
