# Explain Data Export (51)

- Conversation ID: `6b0bbab6-a59c-83e8-9336-6a96ad8bb60e`
- Exported: 2026-12-08T22:02:28.618Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The remaining configuration tests are coherent. They verify that deployment-only changes do not alter the processing-policy projection, while changes to chunking, embedding, or vector-store semantics do. The shared registry also correctly centralizes all 12 schema definitions and enables JSON Schema format checking.

One implementation detail to keep in mind: the parser currently requests the full registry even though it only needs a subset of schemas. That's not a correctness blocker, but it means each parse compiles more validators than necessary.

Next, inspect the parser's public entry points and its tests:

```bash
sed -n '1,75p' src/cics/ingestion/chatgpt_export.py
sed -n '180,260p' src/cics/ingestion/chatgpt_export.py
sed -n '480,550p' src/cics/ingestion/chatgpt_export.py
cat src/cics/ingestion/__init__.py
sed -n '1,260p' tests/unit/test_chatgpt_export.py
```

Then we can stage the eight intended files and review the staged change set before committing.

## User

"""Deterministic parser for native ChatGPT conversation export JSON."""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cics.schemas import (
    SCHEMA_FILES,
    SchemaValidationError,
    load_validators,
    validate_record as validate_schema_record,
)

from cics.graph.validation import (
    validate_conversation_graph,
    validate_graph_edges,
    validate_mapping_tree_projection,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import (
    document_id_from_native,
    edge_id,
    message_id,
    node_id,
    source_id,
)


SOURCE_FORMAT = "chatgpt_export_json"
PARSER_ID = "cics.chatgpt_export"
PARSER_VERSION = "1.0.0"
CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1"



class ChatGPTExportError(ValueError):
    """Raised when a ChatGPT export cannot be represented without data loss."""


@dataclass(frozen=True)
class ParsedConversation:
    source_record: dict[str, Any]
    document_record: dict[str, Any]
    graph_record: dict[str, Any]
    message_records: tuple[dict[str, Any], ...]
    node_records: tuple[dict[str, Any], ...]
    edge_records: tuple[dict[str, Any], ...]
    report: dict[str, Any]


def _validate_record(validator: Any, record: dict[str, Any], label: str) -> None:
    try:
        validate_schema_record(validator, record, label)
    except SchemaValidationError as exc:
        raise ChatGPTExportError(str(exc)) from exc


def _timestamp(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ChatGPTExportError(f"Invalid source timestamp type: {type(value).__name__}")
    if not math.isfinite(value):
        raise ChatGPTExportError("Source timestamp must be finite.")
    try:
        return (
            datetime.fromtimestamp(value, tz=timezone.utc)
            .isoformat(timespec="microseconds")
            .replace("+00:00", "Z")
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
        "chatgpt_export",
        "conversation",
        conversation_id,
    )

    source_record = {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": source_identifier,
        "source_format": SOURCE_FORMAT,
        "content_hash": exact_hash,
        "byte_length": len(raw_bytes),
        "media_type": "application/json",
    }
    if observed_name:
        source_record["observed_name"] = Path(observed_name).name

    document_record = {
        "schema_id": "cics.document_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "source_id": source_identifier,
        "document_type": "chatgpt_conversation",
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
        "source_locator": {
            "locator_type": "conversation",
            "value": conversation_id,
        },
        "native_document_id": conversation_id,
        "title": data.get("title", ""),
        "content_hash": exact_hash,
        "metadata": {
            "content_projection_policy": CONTENT_PROJECTION_POLICY,
        },
    }

    node_ids = {
        native_id: node_id(document_identifier, native_id)
        for native_id in mapping
    }
        _validate_record(validators["graph_edge"], record, f"edge[{index}]")

    validate_conversation_graph(graph_record, node_records, message_records)
    validate_mapping_tree_projection(graph_record, node_records, message_records)
    validate_graph_edges(graph_record, node_records, message_records, edge_records)

    report = {
        "conversation_id": conversation_id,
        "document_id": document_identifier,
        "source_id": source_identifier,
        "mapping_node_count": len(node_records),
        "message_count": len(message_records),
        "structural_node_count": len(node_records) - len(message_records),
        "edge_count": len(edge_records),
        "role_counts": dict(sorted(role_counts.items())),
        "content_type_counts": dict(sorted(content_type_counts.items())),
        "content_projection_policy": CONTENT_PROJECTION_POLICY,
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
    }

    return ParsedConversation(
        source_record=source_record,
        document_record=document_record,
        graph_record=graph_record,
        message_records=tuple(message_records),
        node_records=tuple(node_records),
        edge_records=tuple(edge_records),
        report=report,
    )


def parse_export_file(
    path: str | Path,
    *,
    schema_root: Path | None = None,
) -> ParsedConversation:
    """Parse one export file without changing it."""
    source_path = Path(path)
    return parse_export_bytes(
        source_path.read_bytes(),
        observed_name=source_path.name,
        schema_root=schema_root,
    )
"""Source-format ingestion adapters."""
import json

import pytest

from cics.ingestion.chatgpt_export import (
    ChatGPTExportError,
    CONTENT_PROJECTION_POLICY,
    PARSER_ID,
    PARSER_VERSION,
    parse_export_bytes,
)
from cics.provenance.hashing import blake3_hex


def make_message(
    native_id: str,
    role: str,
    content: dict,
    *,
    parent_timestamp: float | None = None,
) -> dict:
    message = {
        "id": native_id,
        "author": {"role": role, "name": role},
        "content": content,
        "recipient": "all",
        "channel": None,
        "status": "finished_successfully",
        "weight": 1,
        "end_turn": role == "assistant",
        "create_time": parent_timestamp,
        "update_time": None,
    }
    return message


def make_export() -> dict:
    return {
        "conversation_id": "test-conversation-001",
        "title": "Synthetic parser regression",
        "current_node": "assistant-node",
        "mapping": {
            "root": {
                "parent": None,
                "children": ["null-node"],
            },
            "null-node": {
                "parent": "root",
                "children": ["user-node"],
                "message": None,
            },
            "user-node": {
                "parent": "null-node",
                "children": ["assistant-node"],
                "message": make_message(
                    "native-user-message",
                    "user",
                    {
                        "content_type": "text",
                        "parts": [
                            "first line",
                            {"asset_pointer": "asset://preserved"},
                            "second line",
                        ],
                    },
                    parent_timestamp=1700000000.25,
                ),
            },
            "assistant-node": {
                "parent": "user-node",
                "children": [],
                "message": make_message(
                    "native-assistant-message",
                    "assistant",
                    {
                        "content_type": "reasoning_recap",
                        "content": "This must not enter retrieval text.",
                    },
                ),
            },
        },
    }


def parse_fixture(data: dict | None = None):
    payload = json.dumps(
        data if data is not None else make_export(),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return parse_export_bytes(payload, observed_name="synthetic.raw.json")


def test_parses_all_record_families_and_validates_graph() -> None:
    parsed = parse_fixture()

    assert parsed.report["mapping_node_count"] == 4
    assert parsed.report["message_count"] == 2
    assert parsed.report["structural_node_count"] == 2
    assert parsed.report["edge_count"] == 3

    assert len(parsed.message_records) == 2
    assert len(parsed.node_records) == 4
    assert len(parsed.edge_records) == 3

    assert parsed.source_record["schema_id"] == "cics.source_record.v1"
    assert parsed.document_record["schema_id"] == "cics.document_record.v1"
    assert parsed.graph_record["schema_id"] == "cics.conversation_graph_record.v1"
    assert all(r["schema_id"] == "cics.message_record.v1" for r in parsed.message_records)
    assert all(r["schema_id"] == "cics.graph_node_record.v1" for r in parsed.node_records)
    assert all(r["schema_id"] == "cics.graph_edge_record.v1" for r in parsed.edge_records)


def test_message_order_follows_depth_first_native_child_order() -> None:
    parsed = parse_fixture()

    assert [r["native_message_id"] for r in parsed.message_records] == [
        "native-user-message",
        "native-assistant-message",
    ]
    assert [r["source_order"] for r in parsed.message_records] == [0, 1]
    assert parsed.message_records[1]["parent_message_id"] == (
        parsed.message_records[0]["message_id"]
    )


def test_structural_nodes_preserve_absent_and_null_message_states() -> None:
    parsed = parse_fixture()
    states = {
        record["native_node_id"]: record["metadata"]["message_state"]
        for record in parsed.node_records
    }

    assert states == {
        "root": "absent",
        "null-node": "null",
        "user-node": "present",
        "assistant-node": "present",
    }


def test_edges_preserve_native_order_and_resolved_endpoints() -> None:
    parsed = parse_fixture()

    assert [r["edge_ordinal"] for r in parsed.edge_records] == [0, 1, 2]
    assert [
        (
            r["source_endpoint"]["native_node_id"],
            r["target_endpoint"]["native_node_id"],
        )
        for r in parsed.edge_records
    ] == [
        ("root", "null-node"),
        ("null-node", "user-node"),
        ("user-node", "assistant-node"),
    ]
    assert all(
        r["source_endpoint"]["resolution_status"] == "resolved"
        and r["target_endpoint"]["resolution_status"] == "resolved"
        for r in parsed.edge_records
    )


def test_text_projection_preserves_text_and_original_multimodal_content() -> None:
    parsed = parse_fixture()
    record = parsed.message_records[0]

    assert record["content"] == "first line\nsecond line"
    assert record["metadata"]["source_content"] == make_export()["mapping"]["user-node"]["message"]["content"]
    assert record["metadata"]["content_projection_policy"] == CONTENT_PROJECTION_POLICY


def test_reasoning_recap_is_excluded_but_original_content_is_preserved() -> None:
    parsed = parse_fixture()
    record = parsed.message_records[1]

    assert record["content"] == ""
    assert record["metadata"]["source_content"]["content"] == (
        "This must not enter retrieval text."
    )
    assert record["content_hash"] == blake3_hex(b"")


def test_source_provenance_uses_exact_input_bytes() -> None:
    data = make_export()
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    parsed = parse_export_bytes(raw, observed_name="/private/path/export.raw.json")

    assert parsed.source_record["content_hash"] == blake3_hex(raw)
    assert parsed.source_record["byte_length"] == len(raw)
    assert parsed.source_record["observed_name"] == "export.raw.json"


def test_parser_identity_and_policy_are_explicit() -> None:
    parsed = parse_fixture()

    assert parsed.report["parser_id"] == PARSER_ID
    assert parsed.report["parser_version"] == PARSER_VERSION
    assert parsed.report["content_projection_policy"] == CONTENT_PROJECTION_POLICY


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\xff\xfe",
        b"{invalid json",
        b"[]",
    ],
)
def test_rejects_invalid_json_inputs(raw: bytes) -> None:
    with pytest.raises(ChatGPTExportError):
        parse_export_bytes(raw)


def test_rejects_invalid_native_child_type_with_parser_error() -> None:
    data = make_export()
    data["mapping"]["root"]["children"] = [{}]

    with pytest.raises(ChatGPTExportError, match="invalid child reference"):
        parse_fixture(data)


def test_rejects_duplicate_native_child_references() -> None:
    data = make_export()
    data["mapping"]["root"]["children"] = ["null-node", "null-node"]

    with pytest.raises(ChatGPTExportError, match="duplicate child"):
        parse_fixture(data)


def test_rejects_invalid_message_timestamp() -> None:
    data = make_export()
    data["mapping"]["user-node"]["message"]["create_time"] = True

    with pytest.raises(ChatGPTExportError, match="timestamp type"):
        parse_fixture(data)


def test_rejects_invalid_current_node_reference() -> None:
    data = make_export()
    data["current_node"] = "missing-node"

    with pytest.raises(ChatGPTExportError, match="absent from mapping"):
        parse_fixture(data)


def test_rejects_non_list_text_parts() -> None:
    data = make_export()
    data["mapping"]["user-node"]["message"]["content"]["parts"] = "not-a-list"

    with pytest.raises(ChatGPTExportError, match="non-list parts"):
        parse_fixture(data)


weren't we supposed to be getting ready to push the last successful test?

## Assistant

Yes. We were supposed to be preparing the last successful test set for commit and push. I overextended the review instead of moving the task forward.

The important checks have already passed:

- **117 tests passed**
- `git diff --check` was clean
- SSH remote and `main` branch were verified
- The eight intended files are identified
- You explicitly authorized the commit and push

The parser excerpt and tests you just supplied are consistent with the work. I don't see a reason to reopen implementation or redesign anything tonight.

Let's stage the eight files and inspect the staged summary:

```bash
git add pyproject.toml src/cics/config/models.py tests/unit/test_config.py src/cics/ingestion/__init__.py src/cics/ingestion/chatgpt_export.py src/cics/schemas.py tests/unit/test_chatgpt_export.py tests/unit/test_schema_registry.py && git diff --cached --check && git diff --cached --stat && git status --short
```

Paste that output. Then we'll commit and push `main` over the already-verified SSH remote.

## User

pyproject.toml                       |   1 + \
&#x20;src/cics/config/models.py            |  45 ++++++---- \
&#x20;src/cics/ingestion/\_\_init\_\_.py       |   1 + \
&#x20;src/cics/ingestion/chatgpt_export.py | 523 +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++ \
&#x20;src/cics/schemas.py                  |  76 ++++++++++++++++ \
&#x20;tests/unit/test_chatgpt_export.py    | 253 ++++++++++++++++++++++++++++++++++++++++++++++++++++++ \
&#x20;tests/unit/test_config.py            | 164 +++++++++++++++++++++++++++++++++++ \
&#x20;tests/unit/test_schema_registry.py   |  57 ++++++++++++ \
&#x20;8 files changed, 1105 insertions(+), 15 deletions(-) \
M  pyproject.toml \
M  src/cics/config/models.py \
A  src/cics/ingestion/\_\_init\_\_.py \
A  src/cics/ingestion/chatgpt_export.py \
A  src/cics/schemas.py \
A  tests/unit/test_chatgpt_export.py \
M  tests/unit/test_config.py \
A  tests/unit/test_schema_registry.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

Staging is correct: all eight intended files are included, with no extra files shown. The staged whitespace check also passed.

Commit the verified change set:

```bash
git commit -m "Consolidate canonical config and ChatGPT ingestion"
```

Paste the commit output. Then we'll push and verify the remote is synchronized.

## User

8 files changed, 1105 insertions(+), 15 deletions(-) \
&#x20;create mode 100644 src/cics/ingestion/\_\_init\_\_.py \
&#x20;create mode 100644 src/cics/ingestion/chatgpt_export.py \
&#x20;create mode 100644 src/cics/schemas.py \
&#x20;create mode 100644 tests/unit/test_chatgpt_export.py \
&#x20;create mode 100644 tests/unit/test_schema_registry.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The commit succeeded and contains all eight files.

Push `main` to the verified SSH remote:

```bash
git push origin main
```

Paste the output; then we'll confirm the local branch is clean and synchronized.

## User

Enumerating objects: 25, done. \
Counting objects: 100% (25/25), done. \
Delta compression using up to 8 threads \
Compressing objects: 100% (13/13), done. \
Writing objects: 100% (16/16), 10.65 KiB | 5.33 MiB/s, done. \
Total 16 (delta 4), reused 0 (delta 0), pack-reused 0 (from 0) \
remote: Resolving deltas: 100% (4/4), completed with 4 local objects. \
To ssh://ssh.github.com:443/blainesmith33/chat_intelligence_and_continuity_system.git \
&#x20;  7e289a6..65ce216  main -> main \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

<badge color="success">Push successful</badge>

Commit `65ce216` is now on GitHub:

`7e289a6..65ce216  main -> main`

The eight-file consolidation change set has been committed and pushed over SSH.

One final check to confirm the worktree is clean:

```bash
git status --short --branch
```

If it reports `## main...origin/main` with no file changes, we're done for tonight. No chunking, embedding, or Qdrant work was started.

## User

\## main...origin/main \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

<badge color="success">Clean and synchronized</badge>

Confirmed: `main` matches `origin/main`, with no uncommitted changes.

**Tonight's checkpoint**
- Commit: `65ce216`
- Eight files committed and pushed.
- Last full test run: **117 passed**.
- Working tree clean.
- No downstream chunking, embedding, or Qdrant work started.

CICS consolidation is safely checkpointed on GitHub. We can resume from commit `65ce216` tomorrow.

## User

ok, before we call it, go ahead and update your last update to the repo in github.

## Assistant

I'll update the existing status artifact, `docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md`, rather than create a separate note. I'll preserve its evidence-based format and record tonight's verified checkpoint: commit `65ce216`, 117 passing tests, clean synchronized `main`, and the fact that chunking, embeddings, and Qdrant remain untouched.

<badge color="success">GitHub update committed and verified</badge>

Updated [`docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md`](https://github.com/blainesmith33/chat_intelligence_and_continuity_system/blob/main/docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md).

The update records:
- Configuration and semantic policy projections.
- All 12 canonical schemas in the shared registry.
- Native ChatGPT export parser and graph validation.
- The 28-export corpus validation results.
- The 117-test passing baseline.
- Remaining work and the explicit hold on chunking, embeddings, and Qdrant.

<text weight="medium" tabularNums>New documentation commit: `99bb9e8`</text>

The GitHub file was fetched again after the update to verify the new content. Your Steam Deck checkout remains at `65ce216`; GitHub `main` is now one commit ahead. Tomorrow, start with:

```bash
git pull --ff-only origin main
```

That brings the local checkout up to date. No other files were changed. <MemoryCite />

## User

remote: Enumerating objects: 9, done. \
remote: Counting objects: 100% (9/9), done. \
remote: Compressing objects: 100% (4/4), done. \
remote: Total 5 (delta 3), reused 0 (delta 0), pack-reused 0 (from 0) \
Unpacking objects: 100% (5/5), 1.95 KiB | 498.00 KiB/s, done. \
From ssh://ssh.github.com:443/blainesmith33/chat_intelligence_and_continuity_system \
&#x20;\* branch            main       -> FETCH_HEAD \
&#x20;  65ce216..99bb9e8  main       -> origin/main \
Updating 65ce216..99bb9e8 \
Fast-forward \
&#x20;docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md | 25 +++++++++++++++++++------ \
&#x20;1 file changed, 19 insertions(+), 6 deletions(-) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

Confirmed. Your Steam Deck checkout fast-forwarded successfully from `65ce216` to `99bb9e8`.

- Documentation update pulled successfully.
- No merge conflicts.
- Only `CICS_IMPLEMENTATION_STATUS.md` changed.
- Local `main` now includes the GitHub status update.

That closes tonight's checkpoint. Tomorrow, resume from `99bb9e8` with the updated implementation status.

## User

it is morning. and I'd like to keep going with this.

## Assistant

We’ll resume from **`99bb9e8`**. The documentation update is already pulled; we won’t repeat that work.

The next step is a read-only inspection of the parser’s schema-validation test dependencies. This will help preserve the existing injectable `schema_root` behavior and separate graph validation as we continue consolidation.

From the repository root, run:

```bash
grep -RInE '_schema_validators|_validate_record|schema_root' tests
```

Paste the output. I’ll use it to identify the next implementation step before changing anything.

The existing constraints remain: no GACP, no chunking, embeddings, or Qdrant yet; no unrelated Steam Deck changes; no commits or pushes without explicit authorization. We’ll validate with the project’s `.venv`. <MemoryCite />

## User

(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ grep -RInE '\_schema_validators|\_validate_record|schema_root' tests \
tests/unit/test_schema_registry.py:25:def test_load_validators_supports_custom\_**schema_root**(tmp_path: Path) -> None: \
tests/unit/test_schema_registry.py:41:def tes&#x74;**\_validate_record**\_enforces_datetime_format() -> None: \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The search found only two relevant tests, both in `tests/unit/test_schema_registry.py`:

- `test_load_validators_supports_custom_schema_root`
- `test_validate_record_enforces_datetime_format`

No direct references to `_schema_validators` appeared in the tests. That gives us a narrow inspection target.

Run this next:

```bash
sed -n '1,180p' tests/unit/test_schema_registry.py
```

Paste the output. I’ll compare the tests against the current implementation before recommending a change.

## User

import json
import shutil
from pathlib import Path

import pytest

from cics.schemas import (
    SCHEMA_FILES,
    SchemaValidationError,
    load_validators,
    validate_record,
)


SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"


def test_load_validators_loads_all_registered_schemas() -> None:
    validators = load_validators()

    assert set(validators) == set(SCHEMA_FILES)
    assert len(validators) == 12


def test_load_validators_supports_custom_schema_root(tmp_path: Path) -> None:
    shutil.copy2(
        SCHEMA_ROOT / SCHEMA_FILES["source"],
        tmp_path / SCHEMA_FILES["source"],
    )

    validators = load_validators(tmp_path, names=("source",))

    assert set(validators) == {"source"}


def test_load_validators_rejects_unknown_schema_names() -> None:
    with pytest.raises(KeyError, match="Unknown CICS schema names"):
        load_validators(names=("not_registered",))


def test_validate_record_enforces_datetime_format() -> None:
    validator = load_validators(names=("artifact_metadata",))[
        "artifact_metadata"
    ]
    record = {
        "schema_id": "cics.artifact_metadata.v1",
        "schema_version": 1,
        "artifact_id": "art_" + "a" * 32,
        "status": "STAGED",
        "content_hash": "a" * 64,
        "created_at_utc": "not-a-date",
        "created_by": "registry-test",
        "current_revision": 1,
    }

    with pytest.raises(SchemaValidationError, match="created_at_utc"):
        validate_record(validator, record, "artifact")

## Assistant

The tests establish three useful behaviors:

1. The default registry loads all 12 schemas.
2. `load_validators()` supports a custom schema directory and selected schema names.
3. `validate_record()` enforces RFC 3339 date-time formatting and raises `SchemaValidationError` with the failing field identified.

There is no test coverage here for validator reuse, selective loading by parser, or graph-integrity behavior. I won't treat those as defects without inspecting the implementation.

**Next, inspect the registry implementation:**

```bash
sed -n '1,260p' src/cics/schemas.py
```

Paste the output. We'll identify any actual consolidation gap before changing code.
