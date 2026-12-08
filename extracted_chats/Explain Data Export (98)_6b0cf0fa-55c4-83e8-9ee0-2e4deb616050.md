# Explain Data Export (98)

- Conversation ID: `6b0cf0fa-55c4-83e8-9ee0-2e4deb616050`
- Exported: 2026-12-08T22:12:46.306Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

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

## User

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
RAW EXPORT FILES: 28
channel            1989 <null>
channel              51 commentary
channel             905 final
content_type         95 code
content_type          8 execution_output
content_type         11 model_editable_context
content_type         81 multimodal_text
content_type        414 reasoning_recap
content_type         17 tether_browsing_display
content_type       1871 text
content_type        448 thoughts
message_type       1018 <null>
message_type       1927 next
recipient          2882 all
recipient             8 api_tool.call_tool
recipient             8 container.exec
recipient             2 q7dr546
recipient             1 turn_plan.update_turn_plan
recipient            44 web.run
role               1853 assistant
role                 42 system
role                139 tool
role                911 user
status             2930 finished_successfully
status               15 in_progress

## Assistant

The inventory gives us enough evidence to narrow the policy substantially.

**The archive contains 2,945 messages across 28 raw exports.** The important findings are:

- 911 user messages and 1,853 assistant messages.
- 139 tool messages and 42 system messages.
- 905 `final` channel messages and 51 `commentary` messages; the other 1,989 have no channel.
- 63 messages have a tool recipient rather than `all`.
- 448 `thoughts` and 414 `reasoning_recap` content objects are present. These must not be treated as ordinary user-facing assistant text.
- 8 `execution_output` and 17 `tether_browsing_display` objects also need explicit handling.

This confirms the concern: **role alone is not a sufficient retrieval filter.** We should preserve these messages in the archive but only admit content under an explicit retrieval policy.

One final metadata cross-tab will tell us exactly which content types occur under each role/channel/recipient combination. Run this read-only command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'import json,collections,pathlib
counts=collections.Counter()
for p in pathlib.Path("extracted_chats").glob("*.raw.json"):
    d=json.loads(p.read_text(encoding="utf-8"))
    for n in d.get("mapping",{}).values():
        if not isinstance(n,dict) or not isinstance(n.get("message"),dict): continue
        m=n["message"]; a=m.get("author") or {}; c=m.get("content") or {}
        key=(str(a.get("role")),str(m.get("channel")),str(m.get("recipient")),str(c.get("content_type")))
        counts[key]+=1
print("ROLE | CHANNEL | RECIPIENT | CONTENT TYPE | COUNT")
for (r,ch,rec,ct),v in sorted(counts.items()): print(f"{r} | {ch} | {rec} | {ct} | {v}")'
```

Then I'll give you the actual policy decision: what is eligible, what is excluded, and what remains unresolved. From there we can implement it, test it, and prepare the first pilot. The parser remains the preservation layer; we will not discard source records to make chunking easier.

## User

for p in pathlib.Path("extracted_chats").glob("*.raw.json"):
    d=json.loads(p.read_text(encoding="utf-8"))
    for n in d.get("mapping",{}).values():
        if not isinstance(n,dict) or not isinstance(n.get("message"),dict): continue
        m=n["message"]; a=m.get("author") or {}; c=m.get("content") or {}
        key=(str(a.get("role")),str(m.get("channel")),str(m.get("recipient")),str(c.get("content_type")))
        counts[key]+=1
print("ROLE | CHANNEL | RECIPIENT | CONTENT TYPE | COUNT")
for (r,ch,rec,ct),v in sorted(counts.items()): print(f"{r} | {ch} | {rec} | {ct} | {v}")'
ROLE | CHANNEL | RECIPIENT | CONTENT TYPE | COUNT
assistant | None | all | model_editable_context | 11
assistant | None | all | reasoning_recap | 414
assistant | None | all | thoughts | 444
assistant | None | api_tool.call_tool | code | 8
assistant | None | container.exec | code | 8
assistant | None | q7dr546 | thoughts | 2
assistant | None | web.run | code | 44
assistant | commentary | all | text | 16
assistant | commentary | turn_plan.update_turn_plan | code | 1
assistant | final | all | text | 905
system | None | all | text | 42
tool | None | all | execution_output | 8
tool | None | all | multimodal_text | 22
tool | None | all | tether_browsing_display | 17
tool | None | all | text | 56
tool | None | all | thoughts | 2
tool | commentary | all | code | 34
user | None | all | multimodal_text | 59
user | None | all | text | 852

## Assistant

This cross-tab resolves the main ambiguity. We can now define a conservative first-version retrieval policy from observed data rather than guessing.

### Evidence-based eligibility decisions

| Source message class | Count | Decision |
|---|---:|---|
| User, text | 852 | Eligible |
| User, multimodal text | 59 | Eligible for projected text only; preserve original payload separately |
| Assistant, final text | 905 | Eligible |
| Assistant, commentary text | 16 | Exclude from ordinary retrieval in v1 |
| Assistant, reasoning recap / thoughts | 858 | Exclude |
| Assistant, model-editable context | 11 | Exclude |
| Assistant, tool-directed code / thoughts | 63 | Exclude |
| Tool output, all content types | 105 | Exclude |
| System messages | 42 | Exclude |

The 16 commentary messages are not necessarily unsafe or meaningless, but they are not needed for a conservative first retrieval corpus. We can revisit them through a future policy version.

The policy should be **allowlist-based**: user text and multimodal-text projections, plus assistant `final` text, all with recipient `all`. Unknown combinations should be ineligible by default and explicitly counted as policy exclusions or unresolved cases. This preserves the archive while preventing internal reasoning, tool calls, and tool output from entering ordinary chunks.

One correction to the classification: there are also **34 tool-role `commentary` code messages**. They are excluded with all other tool-role messages, bringing the tool-message exclusion total to 139.

### Implementation plan

I recommend a versioned, code-owned retrieval policy with these rules:

- `user` + `recipient=all` + `text` or `multimodal_text` + no channel: eligible.
- `assistant` + `recipient=all` + `text` + `final`: eligible.
- Everything else: excluded from ordinary retrieval.
- Empty projected content: never emitted as a chunk.
- Record exclusion counts and reasons so the policy is auditable.
- Include the eligibility policy projection in the existing chunking policy hash. This ensures a policy change invalidates stale chunk artifacts.

This is deliberately conservative. It does not delete or alter any archived source message.

**Next, let's inspect the exact chunk-builder interface so the policy integrates with the existing implementation rather than creating a parallel pipeline.** Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,300p' src/cics/corpus/chunking.py
```

I’ll use that to specify the precise code changes and tests before we modify anything.

## User

"""Deterministic chunking primitives for conversational corpora."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


class ChunkingError(ValueError):
    """Raised when chunking inputs cannot be represented safely."""


def active_branch_messages(
    *,
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> tuple[Mapping[str, Any], ...]:
    """Return user and assistant messages on the active root-to-current path.

    Structural graph nodes are traversed but do not emit messages. The graph's
    parent chain determines branch membership and message order.
    """

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is None:
        return ()

    document_id = graph_record.get("document_id")
    node_by_id: dict[str, Mapping[str, Any]] = {}
    for node in node_records:
        node_id = node.get("node_id")
        if not isinstance(node_id, str) or not node_id:
            raise ChunkingError("Graph node has an invalid node_id")
        if node_id in node_by_id:
            raise ChunkingError(f"Duplicate graph node_id: {node_id!r}")
        if node.get("document_id") != document_id:
            raise ChunkingError(
                f"Graph node {node_id!r} belongs to another document"
            )
        node_by_id[node_id] = node

    message_by_id: dict[str, Mapping[str, Any]] = {}
    for message in message_records:
        message_id = message.get("message_id")
        if not isinstance(message_id, str) or not message_id:
            raise ChunkingError("Message has an invalid message_id")
        if message_id in message_by_id:
            raise ChunkingError(f"Duplicate message_id: {message_id!r}")
        if message.get("document_id") != document_id:
            raise ChunkingError(
                f"Message {message_id!r} belongs to another document"
            )
        message_by_id[message_id] = message

    if current_node_id not in node_by_id:
        raise ChunkingError(
            f"Active current_node_id {current_node_id!r} is missing"
        )

    reverse_path: list[Mapping[str, Any]] = []
    visited: set[str] = set()
    node_id: str | None = current_node_id

    while node_id is not None:
        if node_id in visited:
            raise ChunkingError(
                f"Cycle detected in active ancestry at node {node_id!r}"
            )
        visited.add(node_id)

        node = node_by_id.get(node_id)
        if node is None:
            raise ChunkingError(
                f"Active ancestry references missing node {node_id!r}"
            )

        reverse_path.append(node)
        parent_id = node.get("parent_node_id")
        if parent_id is not None and not isinstance(parent_id, str):
            raise ChunkingError(
                f"Node {node_id!r} has an invalid parent_node_id"
            )
        node_id = parent_id

    active_messages: list[Mapping[str, Any]] = []
    for node in reversed(reverse_path):
        message_id = node.get("message_id")
        if message_id is None:
            continue

        message = message_by_id.get(message_id)
        if message is None:
            raise ChunkingError(
                f"Active graph node references missing message {message_id!r}"
            )

        if message.get("role") in {"user", "assistant"}:
            active_messages.append(message)

    return tuple(active_messages)


def conversational_turns(
    messages: Iterable[Mapping[str, Any]],
) -> tuple[tuple[Mapping[str, Any], ...], ...]:
    """Group active-branch messages into deterministic conversational turns.

    An assistant end_turn=True closes the current turn. Explicit False keeps
    the turn open. Missing or non-boolean end_turn uses the next user message
    as the fallback boundary.
    """

    turns: list[tuple[Mapping[str, Any], ...]] = []
    current: list[Mapping[str, Any]] = []
    fallback_boundary = False

    for message in messages:
        role = message.get("role")
        if role not in {"user", "assistant"}:
            continue

        if role == "user" and current and fallback_boundary:
            turns.append(tuple(current))
            current = []
            fallback_boundary = False

        current.append(message)

        if role == "assistant":
            metadata = message.get("metadata")
            end_turn = metadata.get("end_turn") if isinstance(metadata, Mapping) else None
            if isinstance(end_turn, bool):
                if end_turn:
                    turns.append(tuple(current))
                    current = []
                fallback_boundary = False
            else:
                fallback_boundary = True

    if current:
        turns.append(tuple(current))

    return tuple(turns)


def _render_segments(
    segments: list[tuple[Mapping[str, Any], int, int]],
) -> str:
    return "\n".join(
        message["content"][start:end]
        for message, start, end in segments
    )


def _split_oversized_message(
    message: Mapping[str, Any],
    max_codepoints: int,
) -> list[tuple[Mapping[str, Any], int, int]]:
    content = message.get("content")
    if not isinstance(content, str):
        raise ChunkingError("Message content must be a string")
    return [
        (message, start, min(start + max_codepoints, len(content)))
        for start in range(0, len(content), max_codepoints)
    ]


def build_chunk_records(
    *,
    document_record: Mapping[str, Any],
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
    chunker_id: str,
    chunker_version: str,
    max_chunk_codepoints: int,
    max_overlap_codepoints: int,
    chunk_policy_hash: str,
) -> tuple[dict[str, Any], ...]:
    """Build deterministic chunk records from one parsed conversation.

    Complete turns are kept together when they fit. Oversized turns are split
    at message boundaries, then at content boundaries. This initial version
    uses no overlap; the configured overlap is treated as a maximum.
    """

    from cics.provenance.hashing import blake3_hex
    from cics.provenance.identity import chunk_id

    if max_chunk_codepoints < 1:
        raise ChunkingError("max_chunk_codepoints must be positive")
    if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints:
        raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints")
    if not chunker_id or not chunker_version or not chunk_policy_hash:
        raise ChunkingError("Chunker identity and policy hash must be non-empty")

    document_id = document_record.get("document_id")
    if graph_record.get("document_id") != document_id:
        raise ChunkingError("Graph and document IDs do not match")

    active_messages = active_branch_messages(
        graph_record=graph_record,
        node_records=node_records,
        message_records=message_records,
    )
    turns = conversational_turns(active_messages)

    completed: list[list[tuple[Mapping[str, Any], int, int]]] = []
    current: list[tuple[Mapping[str, Any], int, int]] = []

    def flush() -> None:
        nonlocal current
        if current:
            completed.append(current)
            current = []

    for turn in turns:
        turn_segments: list[tuple[Mapping[str, Any], int, int]] = []
        for message in turn:
            content = message.get("content")
            if not isinstance(content, str):
                raise ChunkingError("Message content must be a string")
            if content:
                turn_segments.append((message, 0, len(content)))

        if not turn_segments:
            continue

        turn_size = len(_render_segments(turn_segments))
        if turn_size <= max_chunk_codepoints:
            if current and len(_render_segments(current + turn_segments)) > max_chunk_codepoints:
                flush()
            current.extend(turn_segments)
            continue

        # An oversized turn starts a new chunk sequence. Keep each complete
        # message intact where possible; split only messages that exceed the
        # configured content limit.
        flush()
        for message, start, end in turn_segments:
            message_size = end - start
            if message_size > max_chunk_codepoints:
                flush()
                for piece_start in range(start, end, max_chunk_codepoints):
                    completed.append([(
                        message,
                        piece_start,
                        min(piece_start + max_chunk_codepoints, end),
                    )])
                continue

            candidate = current + [(message, start, end)]
            if current and len(_render_segments(candidate)) > max_chunk_codepoints:
                flush()
            current.append((message, start, end))

    flush()

    records: list[dict[str, Any]] = []
    for ordinal, segments in enumerate(completed):
        content = _render_segments(segments)
        if not content:
            continue

        source_spans = [
            {
                "message_id": message["message_id"],
                "start_offset": start,
                "end_offset": end,
            }
            for message, start, end in segments
        ]
        content_hash = blake3_hex(content.encode("utf-8"))
        identifier = chunk_id(
            document_id=document_id,
            source_spans=source_spans,
            content_hash=content_hash,
            chunker_id=chunker_id,
            chunker_version=chunker_version,
            chunk_policy_hash=chunk_policy_hash,
        )

        record: dict[str, Any] = {
            "schema_id": "cics.chunk_record.v1",
            "schema_version": 1,
            "chunk_id": identifier,
            "document_id": document_id,
            "chunk_ordinal": len(records),
            "source_spans": source_spans,
            "content": content,
            "content_hash": content_hash,
            "chunker_id": chunker_id,
            "chunker_version": chunker_version,
            "chunk_policy_hash": chunk_policy_hash,
            "character_count": len(content),
        }
        source_id = document_record.get("source_id")
        if source_id is not None:
            record["source_id"] = source_id

## Assistant

The integration point is confirmed. We can implement eligibility without changing the parser, normalized message schema, graph traversal, segmentation algorithm, or chunk-record format.

There is one important detail: filtering must happen **after active-branch selection but before turn grouping**. Otherwise excluded internal assistant messages could influence conversational turn boundaries.

### Exact implementation changes

1. Add `src/cics/corpus/retrieval_policy.py`.
   - Define a versioned policy identifier.
   - Define a deterministic policy projection and hash.
   - Implement a pure message eligibility evaluator.
   - Return a decision and reason for every evaluated message.

2. Update `chunking_policy.py`.
   - Include the retrieval policy projection in the existing chunking policy projection.
   - This makes the existing `chunk_policy_hash` sensitive to eligibility changes.

3. Update `chunking.py`.
   - Preserve `active_branch_messages()` as the graph-selection step.
   - Apply eligibility to its returned messages.
   - Pass only eligible messages to `conversational_turns()`.
   - Preserve the existing chunk construction and source-span behavior.

4. Add tests.
   - Eligible user text and multimodal text.
   - Eligible assistant final text.
   - Excluded commentary, reasoning, thoughts, tool calls, tool outputs, system messages, and unknown combinations.
   - Excluded messages do not influence turn boundaries.
   - Policy projection/hash changes are reflected in chunk identity.
   - Existing deterministic chunking behavior remains intact.

### One design choice before implementation

I recommend that the evaluator expose an exclusion reason for each message, but that we **do not add a new audit artifact or alter the chunk-record schema in this first pass**. The policy and its hash provide reproducibility; a later corpus-level report can expose aggregate exclusion counts.

If that scope is correct, say **proceed with implementation**. I will then give you one command at a time, make only the agreed changes, and run the full unit suite. We will review the results before authorizing any real pilot chunking run.

## User

# Selected text:

## Selection 1
proceed with implementation.

## My request:

## Assistant

Implementation is authorized. I'll keep the agreed boundary: preserve all parsed messages, apply the allowlist after active-branch selection and before turn grouping, and leave chunk records and source schemas unchanged.

First I need the current policy and test structure so the edits fit the existing code rather than overwrite unrelated work.Run this one command to show the current policy and the relevant chunking test setup:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,240p' src/cics/corpus/chunking_policy.py && printf '\n--- CHUNKING TESTS ---\n' && sed -n '1,280p' tests/unit/test_chunking.py
```

I’ll use that output to make the first targeted edit.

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

--- CHUNKING TESTS ---
import pytest

from cics.corpus.chunking import ChunkingError, active_branch_messages


DOCUMENT_ID = "doc_" + "a" * 64


def node(node_id, parent_id, message_id=None):
    return {
        "node_id": node_id,
        "document_id": DOCUMENT_ID,
        "parent_node_id": parent_id,
        "message_id": message_id,
    }


def message(message_id, role, source_order):
    return {
        "message_id": message_id,
        "document_id": DOCUMENT_ID,
        "role": role,
        "source_order": source_order,
    }


def graph(current_node_id):
    return {
        "document_id": DOCUMENT_ID,
        "current_node_id": current_node_id,
    }


def test_active_branch_returns_root_to_current_message_order():
    nodes = [
        node("root", None),
        node("user-node", "root", "user-1"),
        node("structural-node", "user-node"),
        node("assistant-node", "structural-node", "assistant-1"),
        node("alternate-node", "root", "alternate-1"),
    ]
    messages = [
        message("assistant-1", "assistant", 1),
        message("alternate-1", "user", 2),
        message("user-1", "user", 0),
    ]

    result = active_branch_messages(
        graph_record=graph("assistant-node"),
        node_records=nodes,
        message_records=messages,
    )

    assert [item["message_id"] for item in result] == [
        "user-1",
        "assistant-1",
    ]


def test_active_branch_excludes_non_user_assistant_roles():
    nodes = [
        node("root", None),
        node("tool-node", "root", "tool-1"),
        node("assistant-node", "tool-node", "assistant-1"),
    ]
    messages = [
        message("tool-1", "tool", 0),
        message("assistant-1", "assistant", 1),
    ]

    result = active_branch_messages(
        graph_record=graph("assistant-node"),
        node_records=nodes,
        message_records=messages,
    )

    assert [item["message_id"] for item in result] == ["assistant-1"]


def test_null_current_node_returns_no_messages():
    result = active_branch_messages(
        graph_record=graph(None),
        node_records=[node("root", None)],
        message_records=[],
    )

    assert result == ()


def test_missing_current_node_fails_closed():
    with pytest.raises(ChunkingError, match="current_node_id"):
        active_branch_messages(
            graph_record=graph("missing"),
            node_records=[node("root", None)],
            message_records=[],
        )


def test_active_ancestry_cycle_fails_closed():
    nodes = [
        node("first", "second"),
        node("second", "first"),
    ]

    with pytest.raises(ChunkingError, match="Cycle detected"):
        active_branch_messages(
            graph_record=graph("first"),
            node_records=nodes,
            message_records=[],
        )


def test_missing_parent_fails_closed():
    with pytest.raises(ChunkingError, match="missing node"):
        active_branch_messages(
            graph_record=graph("child"),
            node_records=[node("child", "missing-parent")],
            message_records=[],
        )


def test_missing_message_reference_fails_closed():
    with pytest.raises(ChunkingError, match="missing message"):
        active_branch_messages(
            graph_record=graph("message-node"),
            node_records=[node("message-node", None, "missing-message")],
            message_records=[],
        )


def test_duplicate_node_identifiers_fail_closed():
    with pytest.raises(ChunkingError, match="Duplicate graph node_id"):
        active_branch_messages(
            graph_record=graph("root"),
            node_records=[node("root", None), node("root", None)],
            message_records=[],
        )


def test_duplicate_message_identifiers_fail_closed():
    with pytest.raises(ChunkingError, match="Duplicate message_id"):
        active_branch_messages(
            graph_record=graph("root"),
            node_records=[node("root", None)],
            message_records=[
                message("same", "user", 0),
                message("same", "assistant", 1),
            ],
        )


def turn_message(message_id, role, end_turn_marker=...):
    record = message(message_id, role, 0)
    metadata = {}
    if end_turn_marker is not ...:
        metadata["end_turn"] = end_turn_marker
    record["metadata"] = metadata
    return record


def test_assistant_end_turn_true_closes_turn():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", True),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]


def test_assistant_end_turn_false_keeps_next_user_in_same_turn():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", False),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1", "u2", "a2"]]


@pytest.mark.parametrize("marker", [None, "true", 1, ...])
def test_missing_or_non_boolean_end_turn_uses_next_user_boundary(marker):
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", marker),
        turn_message("u2", "user"),
        turn_message("a2", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"], ["u2", "a2"]]


def test_multiple_assistant_continuations_preserve_turn_until_fallback_user():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("a1", "assistant", False),
        turn_message("a2", "assistant"),
        turn_message("u2", "user"),
        turn_message("a3", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1", "a2"], ["u2", "a3"]]


def test_non_conversational_roles_do_not_interrupt_turns():
    from cics.corpus.chunking import conversational_turns

    messages = [
        turn_message("u1", "user"),
        turn_message("tool", "tool"),
        turn_message("a1", "assistant", True),
    ]

    assert [
        [item["message_id"] for item in turn]
        for turn in conversational_turns(messages)
    ] == [["u1", "a1"]]


def test_empty_message_sequence_has_no_turns():
    from cics.corpus.chunking import conversational_turns

    assert conversational_turns([]) == ()


def chunk_fixture(messages, *, current="n-last"):
    from cics.provenance.identity import node_id

    nodes = []
    records = []
    parent = None
    for index, item in enumerate(messages):
        node_identifier = f"n-{index}"
        message_identifier = f"m-{index}"
        nodes.append(node(node_identifier, parent, message_identifier))
        record = {
            "message_id": message_identifier,
            "document_id": DOCUMENT_ID,
            "role": item["role"],
            "content": item["content"],
            "metadata": item.get("metadata", {}),
            "source_order": index,
        }
        records.append(record)
        parent = node_identifier

    if current == "n-last":
        current = f"n-{len(messages) - 1}" if messages else None

    return (
        {
            "document_id": DOCUMENT_ID,
            "source_id": "src_" + "b" * 64,
        },
        graph(current),
        nodes,
        records,
    )

## Assistant

The existing design supports the planned change cleanly. I’ll keep `active_branch_messages()` responsible only for graph membership and introduce eligibility as a separate, testable step. That preserves its current contract and avoids mixing archive traversal with retrieval policy.Next, I need the remaining chunk-builder tests and the config policy projection call site, because that is where the new policy hash must be incorporated.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '280,620p' tests/unit/test_chunking.py && printf '\n--- CONFIG POLICY CALL SITE ---\n' && grep -n -A35 -B10 'build_chunking_policy_projection' src/cics/config/models.py && printf '\n--- POLICY ASSERTIONS ---\n' && grep -n -A65 -B10 'included_roles' tests/unit/test_config.py
```

## User

) \
&#x20;\
&#x20;\
def make_chunks(messages, \*, maximum=4000, overlap=400): \
&#x20;   from cics.corpus.chunking import build_chunk_records \
&#x20;\
&#x20;   document, graph_record, nodes, records = chunk_fixture(messages) \
&#x20;   return build_chunk_records( \
&#x20;       document_record=document, \
&#x20;       graph_record=graph_record, \
&#x20;       node_records=nodes, \
&#x20;       message_records=records, \
&#x20;       chunker_id="cics.chat_chunker", \
&#x20;       chunker_version="1", \
&#x20;       max_chunk_codepoints=maximum, \
&#x20;       max_overlap_codepoints=min(overlap, max(0, maximum - 1)), \
&#x20;       chunk_policy_hash="c" \* 64, \
&#x20;   ) \
&#x20;\
&#x20;\
def test_build_chunk_records_preserves_complete_turns(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
&#x20;       {"role": "user", "content": "Next question", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}}, \
&#x20;   ], maximum=41) \
&#x20;\
&#x20;   assert len(chunks) == 1 \
&#x20;   assert chunks[0]["content"] == ( \
&#x20;       "Question\nAnswer\nNext question\nNext answer" \
&#x20;   ) \
&#x20;   assert chunks[0]["chunk_ordinal"] == 0 \
&#x20;\
&#x20;\
def test_build_chunk_records_starts_new_chunk_between_complete_turns(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "Question one", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer one", "metadata": {"end_turn": True}}, \
&#x20;       {"role": "user", "content": "Question two", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer two", "metadata": {"end_turn": True}}, \
&#x20;   ], maximum=25) \
&#x20;\
&#x20;   assert [item["content"] for item in chunks] == [ \
&#x20;       "Question one\nAnswer one", \
&#x20;       "Question two\nAnswer two", \
&#x20;   ] \
&#x20;\
&#x20;\
def test_build_chunk_records_splits_oversized_message_at_codepoint_offsets(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "abcdefghij", "metadata": {}}, \
&#x20;   ], maximum=4) \
&#x20;\
&#x20;   assert [item["content"] for item in chunks] == ["abcd", "efgh", "ij"] \
&#x20;   assert [ \
&#x20;       ( \
&#x20;           item["source_spans"][0]["start_offset"], \
&#x20;           item["source_spans"][0]["end_offset"], \
&#x20;       ) \
&#x20;       for item in chunks \
&#x20;   ] == [(0, 4), (4, 8), (8, 10)] \
&#x20;\
&#x20;\
def test_build_chunk_records_uses_unicode_codepoint_offsets(): \
&#x20;   chunks = make_chunks([ \
&#x20;       {"role": "user", "content": "A🙂BC", "metadata": {}}, \
&#x20;   ], maximum=2) \
&#x20;\
&#x20;   assert [item["content"] for item in chunks] == ["A🙂", "BC"] \
&#x20;   assert chunks[0]["source_spans"] == [{ \
&#x20;       "message_id": "m-0", \
&#x20;       "start_offset": 0, \
&#x20;       "end_offset": 2, \
&#x20;   }] \
&#x20;\
&#x20;\
def test_build_chunk_records_has_deterministic_identity(): \
&#x20;   messages = [ \
&#x20;       {"role": "user", "content": "Question", "metadata": {}}, \
&#x20;       {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
&#x20;   ] \
&#x20;\
&#x20;   assert make_chunks(messages) == make_chunks(messages) \
&#x20;\
&#x20;\
def test_build_chunk_records_empty_active_branch_returns_no_chunks(): \
&#x20;   from cics.corpus.chunking import build_chunk_records \
&#x20;\
&#x20;   document, graph_record, nodes, records = chunk_fixture([ \
&#x20;       {"role": "user", "content": "Not active", "metadata": {}}, \
&#x20;   ]) \
&#x20;   graph_record["current_node_id"] = None \
&#x20;\
&#x20;   assert build_chunk_records( \
&#x20;       document_record=document, \
&#x20;       graph_record=graph_record, \
&#x20;       node_records=nodes, \
&#x20;       message_records=records, \
&#x20;       chunker_id="cics.chat_chunker", \
&#x20;       chunker_version="1", \
&#x20;       max_chunk_codepoints=100, \
&#x20;       max_overlap_codepoints=10, \
&#x20;       chunk_policy_hash="c" \* 64, \
&#x20;   ) == () \
&#x20;\
&#x20;\
def test_build_chunk_records_rejects_invalid_limits(): \
&#x20;   with pytest.raises(Exception, match="max_chunk_codepoints"): \
&#x20;       make_chunks( \
&#x20;           [{"role": "user", "content": "text", "metadata": {}}], \
&#x20;           maximum=0, \
&#x20;       ) \
&#x20;\
&#x20;\
@pytest.mark.parametrize("metadata", [None, "invalid", []]) \
def test_malformed_metadata_uses_next_user_fallback_boundary(metadata): \
&#x20;   from cics.corpus.chunking import conversational_turns \
&#x20;\
&#x20;   messages = [ \
&#x20;       turn_message("u1", "user"), \
&#x20;       {"message_id": "a1", "role": "assistant", "metadata": metadata}, \
&#x20;       turn_message("u2", "user"), \
&#x20;       turn_message("a2", "assistant", True), \
&#x20;   ] \
&#x20;\
&#x20;   assert [ \
&#x20;       [item["message_id"] for item in turn] \
&#x20;       for turn in conversational_turns(messages) \
&#x20;   ] == [["u1", "a1"], ["u2", "a2"]] \
&#x20;\
\--- CONFIG POLICY CALL SITE --- \
1-from \_\_future\_\_ import annotations \
2- \
3-from dataclasses import dataclass \
4-from pathlib import Path \
5- \
6-from cics.corpus.chunking_policy import ( \
7:    **build_chunking_policy_projection**, \
8-    chunking_policy_hash, \
9-) \
10- \
11- \
12-@dataclass(frozen=True) \
13-class PathsConfig: \
14-    data_root: Path \
15-    runtime_root: Path \
16- \
17- \
18-@dataclass(frozen=True) \
19-class ArtifactsConfig: \
20-    staging_root: Path \
21-    committed_root: Path \
22- \
23- \
24-@dataclass(frozen=True) \
25-class CorpusConfig: \
26-    manifests_root: Path \
27- \
28- \
29-@dataclass(frozen=True) \
30-class ChunkingConfig: \
31-    chunker_id: str \
32-    chunker_version: str \
33-    max_chunk_codepoints: int \
34-    max_overlap_codepoints: int \
35- \
36- \
37-@dataclass(frozen=True) \
38-class EmbeddingsConfig: \
39-    model_id: str \
40-    model_revision: str | None \
41-    vector_dimension: int \
42-    vector_dtype: str \
\-- \
71-    corpus: CorpusConfig \
72-    chunking: ChunkingConfig \
73-    embeddings: EmbeddingsConfig \
74-    vector_store: VectorStoreConfig \
75-    registry: RegistryConfig \
76-    runtime: RuntimeConfig \
77- \
78-    def chunking_policy_projection(self) -> dict[str, object]\: \
79-        """Return the complete versioned policy that determines chunk output.""" \
80- \
81:        return **build_chunking_policy_projection**( \
82-            chunker_id=self.chunking.chunker_id, \
83-            chunker_version=self.chunking.chunker_version, \
84-            max_chunk_codepoints=self.chunking.max_chunk_codepoints, \
85-            max_overlap_codepoints=self.chunking.max_overlap_codepoints, \
86-        ) \
87- \
88-    def chunking_policy_hash(self) -> str: \
89-        """Return the canonical BLAKE3 hash of the complete chunking policy.""" \
90- \
91-        return chunking_policy_hash(self.chunking_policy_projection()) \
92- \
93-    def embedding_policy_projection(self) -> dict[str, object]\: \
94-        """Return embedding settings that affect generated vector identity.""" \
95- \
96-        return { \
97-            "model_id": self.embeddings.model_id, \
98-            "model_revision": self.embeddings.model_revision, \
99-            "vector_dimension": self.embeddings.vector_dimension, \
100-            "vector_dtype": self.embeddings.vector_dtype, \
101-            "normalize": self.embeddings.normalize, \
102-        } \
103- \
104-    def vector_store_policy_projection(self) -> dict[str, object]\: \
105-        """Return vector-store semantics that affect retrieval behavior.""" \
106- \
107-        return { \
108-            "distance_metric": self.vector_store.distance_metric, \
109-        } \
110- \
111-    def processing_policy_projection(self) -> dict[str, object]\: \
112-        """Return the composed output-semantic policy for canonical hashing. \
113- \
114-        Deployment paths, hosts, ports, device selection, checkpoints, and logs \
115-        are deliberately excluded. \
116-        """ \
&#x20;\
\--- POLICY ASSERTIONS --- \
223-    assert projection["policy_schema_id"] == "cics.hybrid_chunking_policy.v1" \
224-    assert projection["policy_schema_version"] == 1 \
225-    assert projection["chunker_id"] == "cics.chat_chunker" \
226-    assert projection["chunker_version"] == "1" \
227-    assert projection["max_chunk_codepoints"] == 4000 \
228-    assert projection["max_overlap_codepoints"] == 400 \
229-    assert projection["segmentation"] == { \
230-        "strategy": "conversational_turn_windows", \
231-        "active_branch": "root_to_current_node_ancestry", \
232-        "structural_nodes": "traverse_without_emitting_content", \
233:        "**included_roles**": ["user", "assistant"], \
234-        "turn_boundary": { \
235-            "preferred_signal": "assistant_metadata_end_turn_true", \
236-            "fallback_when_end_turn_missing_or_non_boolean": ( \
237-                "next_user_message_starts_new_turn" \
238-            ), \
239-            "explicit_false": "assistant_message_continues_current_turn", \
240-        }, \
241-        "turn_preservation": "preserve_complete_adjacent_turns_when_within_limit", \
242-    } \
243-    assert projection["oversized_turn_handling"] == { \
244-        "strategy": "split_at_message_boundaries_then_content_boundaries", \
245-    } \
246-    assert projection["overlap"] == { \
247-        "maximum_codepoints": 400, \
248-        "boundary_preference": ["message", "sentence"], \
249-    } \
250-    assert projection["offsets"] == { \
251-        "unit": "unicode_code_points", \
252-        "convention": "start_inclusive_end_exclusive", \
253-    } \
254-    assert projection["content_integrity"] == { \
255-        "hash_algorithm": "blake3", \
256-        "encoding": "utf-8", \
257-        "hash_input": "exact_chunk_content", \
258-    } \
259-    assert projection["ordering"] == [ \
260-        "document_id", "chunk_ordinal", "chunk_id" \
261-    ] \
262-    assert projection["no_active_branch"] == { \
263-        "output": "zero_chunks", \
264-        "reason": "no_active_branch", \
265-    } \
266-    assert config.embedding_policy_projection() == { \
267-        "model_id": "nomic-ai/nomic-embed-text-v1.5", \
268-        "model_revision": None, \
269-        "vector_dimension": 768, \
270-        "vector_dtype": "float32", \
271-        "normalize": False, \
272-    } \
273-    assert config.vector_store_policy_projection() == { \
274-        "distance_metric": "cosine", \
275-    } \
276- \
277- \
278-def test_processing_policy_projection_composes_subsystem_projections( \
279-    tmp_path: Path, \
280-) -> None: \
281-    config_path = tmp_path / "cics.toml" \
282-    config_path.write_text(VALID_CONFIG, encoding="utf-8") \
283-    config = load_config(config_path) \
284- \
285-    assert config.processing_policy_projection() == { \
286-        "chunking": config.chunking_policy_projection(), \
287-        "embeddings": config.embedding_policy_projection(), \
288-        "vector_store": config.vector_store_policy_projection(), \
289-    }\
&#x20;\
&#x20;

## Assistant

The Deck repository path is not mounted in my execution environment, so I can't write directly to that local filesystem. I'll make the changes through commands you run in Konsole, one at a time.

**First edit: add the standalone retrieval policy module.** This does not modify existing files.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s' 'IiIiVmVyc2lvbmVkIHJldHJpZXZhbCBlbGlnaWJpbGl0eSBwb2xpY3kgZm9yIHByZXNlcnZlZCBjb252ZXJzYXRpb24gbWVzc2FnZXMuIiIiCgpmcm9tIF9fZnV0dXJlX18gaW1wb3J0IGFubm90YXRpb25zCgpmcm9tIGNvbGxlY3Rpb25zLmFiYyBpbXBvcnQgTWFwcGluZwpmcm9tIGRhdGFjbGFzc2VzIGltcG9ydCBkYXRhY2xhc3MKZnJvbSB0eXBpbmcgaW1wb3J0IEFueQoKUE9MSUNZX1NDSEVNQV9JRCA9ICJjaWNzLnJldHJpZXZhbF9lbGlnaWJpbGl0eV9wb2xpY3kudjEiClBPTElDWV9TQ0hFTUFfVkVSU0lPTiA9IDEKCgpAZGF0YWNsYXNzKGZyb3plbj1UcnVlKQpjbGFzcyBFbGlnaWJpbGl0eURlY2lzaW9uOgogICAgZWxpZ2libGU6IGJvb2wKICAgIHJlYXNvbjogc3RyCgoKZGVmIGJ1aWxkX3JldHJpZXZhbF9wb2xpY3lfcHJvamVjdGlvbigpIC0+IGRpY3Rbc3RyLCBBbnldOgogICAgIiIiUmV0dXJuIHRoZSBjYW5vbmljYWwsIGNvZGUtb3duZWQgdjEgZWxpZ2liaWxpdHkgY29udHJhY3QuIiIiCgogICAgcmV0dXJuIHsKICAgICAgICAicG9saWN5X3NjaGVtYV9pZCI6IFBPTElDWV9TQ0hFTUFfSUQsCiAgICAgICAgInBvbGljeV9zY2hlbWFfdmVyc2lvbiI6IFBPTElDWV9TQ0hFTUFfVkVSU0lPTiwKICAgICAgICAiZWxpZ2libGVfbWVzc2FnZV9jbGFzc2VzIjogWwogICAgICAgICAgICB7CiAgICAgICAgICAgICAgICAicm9sZSI6ICJ1c2VyIiwKICAgICAgICAgICAgICAgICJjaGFubmVsIjogTm9uZSwKICAgICAgICAgICAgICAgICJyZWNpcGllbnQiOiAiYWxsIiwKICAgICAgICAgICAgICAgICJjb250ZW50X3R5cGVzIjogWyJ0ZXh0IiwgIm11bHRpbW9kYWxfdGV4dCJdLAogICAgICAgICAgICB9LAogICAgICAgICAgICB7CiAgICAgICAgICAgICAgICAicm9sZSI6ICJhc3Npc3RhbnQiLAogICAgICAgICAgICAgICAgImNoYW5uZWwiOiAiZmluYWwiLAogICAgICAgICAgICAgICAgInJlY2lwaWVudCI6ICJhbGwiLAogICAgICAgICAgICAgICAgImNvbnRlbnRfdHlwZXMiOiBbInRleHQiXSwKICAgICAgICAgICAgfSwKICAgICAgICBdLAogICAgICAgICJkZWZhdWx0X2RlY2lzaW9uIjogImV4Y2x1ZGUiLAogICAgICAgICJlbXB0eV9wcm9qZWN0ZWRfY29udGVudCI6ICJleGNsdWRlIiwKICAgIH0KCgpkZWYgZXZhbHVhdGVfbWVzc2FnZV9lbGlnaWJpbGl0eSgKICAgIG1lc3NhZ2U6IE1hcHBpbmdbc3RyLCBBbnldLAopIC0+IEVsaWdpYmlsaXR5RGVjaXNpb246CiAgICAiIiJFdmFsdWF0ZSBvbmUgbm9ybWFsaXplZCBtZXNzYWdlOyB1bmtub3duIGNvbWJpbmF0aW9ucyBmYWlsIGNsb3NlZC4iIiIKCiAgICByb2xlID0gbWVzc2FnZS5nZXQoInJvbGUiKQogICAgY29udGVudF90eXBlID0gbWVzc2FnZS5nZXQoImNvbnRlbnRfdHlwZSIpCiAgICBtZXRhZGF0YSA9IG1lc3NhZ2UuZ2V0KCJtZXRhZGF0YSIpCiAgICBpZiBub3QgaXNpbnN0YW5jZShtZXRhZGF0YSwgTWFwcGluZyk6CiAgICAgICAgbWV0YWRhdGEgPSB7fQogICAgY2hhbm5lbCA9IG1ldGFkYXRhLmdldCgiY2hhbm5lbCIpCiAgICByZWNpcGllbnQgPSBtZXRhZGF0YS5nZXQoInJlY2lwaWVudCIpCgogICAgaWYgcm9sZSA9PSAidXNlciIgYW5kIGNoYW5uZWwgaXMgTm9uIGFuZCByZWNpcGllbnQgPT0gImFsbCI6CiAgICAgICAgaWYgY29udGVudF90eXBlIGluIHsidGV4dCIsICJtdWx0aW1vZGFsX3RleHQifToKICAgICAgICAgICAgY29udGVudCA9IG1lc3NhZ2UuZ2V0KCJjb250ZW50IikKICAgICAgICAgICAgaWYgaXNpbnN0YW5jZShjb250ZW50LCBzdHIpIGFuZCBjb250ZW50LnN0cmlwKCk6CiAgICAgICAgICAgICAgICByZXR1cm4gRWxpZ2liaWxpdHlEZWNpc2lvbihUcnVlLCAiZWxpZ2libGVfdXNlcl90ZXh0IikKICAgICAgICAgICAgcmV0dXJuIEVsaWdpYmlsaXR5RGVjaXNpb24oRmFsc2UsICJlbXB0eV9vcl9pbnZhbGlkX3Byb2plY3RlZF9jb250ZW50IikKCiAgICBpZiAoCiAgICAgICAgcm9sZSA9PSAiYXNzaXN0YW50IgogICAgICAgIGFuZCBjaGFubmVsID09ICJmaW5hbCIKICAgICAgICBhbmQgcmVjaXBpZW50ID09ICJhbGwiCiAgICAgICAgYW5kIGNvbnRlbnRfdHlwZSA9PSAidGV4dCIKICAgICk6CiAgICAgICAgY29udGVudCA9IG1lc3NhZ2UuZ2V0KCJjb250ZW50IikKICAgICAgICBpZiBpc2luc3RhbmNlKGNvbnRlbnQsIHN0cikgYW5kIGNvbnRlbnQuc3RyaXAoKToKICAgICAgICAgICAgcmV0dXJuIEVsaWdpYmlsaXR5RGVjaXNpb24oVHJ1ZSwgImVsaWdpYmxlX2Fzc2lzdGFudF9maW5hbF90ZXh0IikKICAgICAgICByZXR1cm4gRWxpZ2liaWxpdHlEZWNpc2lvbihGYWxzZSwgImVtcHR5X29yX2ludmFsaWRfcHJvamVjdGVkX2NvbnRlbnQiKQoKICAgIHJldHVybiBFbGlnaWJpbGl0eURlY2lzaW9uKEZhbHNlLCAibWVzc2FnZV9jbGFzc19ub3RfYWxsb3dsaXN0ZWQiCg==' | base64 -d > src/cics/corpus/retrieval_policy.py && .venv/bin/python -m py_compile src/cics/corpus/retrieval_policy.py && echo 'Created and syntax-checked retrieval_policy.py'
```

## User

File "src/cics/corpus/retrieval_policy.py", line 75
    return EligibilityDecision(False, "message_class_not_allowlisted"
                              ^
SyntaxError: '(' was never closed

## Assistant

The file was written with a missing closing parenthesis on its final return statement. Fix that line and run the syntax check again:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -i 's/return EligibilityDecision(False, "message_class_not_allowlisted"/return EligibilityDecision(False, "message_class_not_allowlisted")/' src/cics/corpus/retrieval_policy.py && .venv/bin/python -m py_compile src/cics/corpus/retrieval_policy.py && echo "Syntax check passed"
```

No other files are affected by this correction.

## User

Syntax check passed

## Assistant

Good. The retrieval policy module now passes syntax validation.

Next, verify its actual contents before wiring it into chunking:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,120p' src/cics/corpus/retrieval_policy.py
```

I want to catch any transcription errors before changing the existing chunker or policy hash.

## User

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
    content_type = message.get("content_type")
    metadata = message.get("metadata")
    if not isinstance(metadata, Mapping):
        metadata = {}
    channel = metadata.get("channel")
    recipient = metadata.get("recipient")

    if role == "user" and channel is Non and recipient == "all":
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

## Assistant

There is one runtime defect: `Non` should be `None`. Python's syntax checker won't catch this because `Non` is a valid identifier.

Correct it and verify the evaluator imports:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -i 's/channel is Non and/channel is None and/' src/cics/corpus/retrieval_policy.py && .venv/bin/python -c 'from cics.corpus.retrieval_policy import evaluate_message_eligibility; m={"role":"user","content_type":"text","content":"test","metadata":{"channel":None,"recipient":"all"}}; print(evaluate_message_eligibility(m))'
```

Expected result: `EligibilityDecision(eligible=True, reason='eligible_user_text')`.

## User

EligibilityDecision(eligible=True, reason='eligible_user_text')

## Assistant

The eligibility evaluator now passes a runtime check for an allowed user message.

Next I’m integrating the policy at the correct boundary: after active-branch selection, before conversational-turn grouping. This preserves the archive parser and prevents analysis, commentary, tool calls, and tool outputs from entering ordinary retrieval chunks.

First, show the current chunk-builder implementation so the integration matches its actual signature and control flow:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -A100 -B15 'def build_chunk_records' src/cics/corpus/chunking.py
```
