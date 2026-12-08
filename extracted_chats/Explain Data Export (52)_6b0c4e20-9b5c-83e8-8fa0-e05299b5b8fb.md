# Explain Data Export (52)

- Conversation ID: `6b0c4e20-9b5c-83e8-8fa0-e05299b5b8fb`
- Exported: 2026-12-08T22:02:35.944Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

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

## User

"""Shared loading and validation for canonical CICS JSON schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
    "chunk": "chunk_record_v1.json",
    "embedding_manifest": "embedding_manifest_record_v1.json",
    "vector_payload": "vector_payload_v1.json",
    "artifact_metadata": "artifact_metadata_v1.json",
    "artifact_event": "artifact_event_v1.json",
    "entity": "entity_v1.json",
}


class SchemaValidationError(ValueError):
    """Raised when a record does not satisfy its canonical JSON schema."""


def default_schema_root() -> Path:
    """Return the repository's canonical schemas directory."""
    return Path(__file__).resolve().parents[2] / "schemas"


def load_validators(
    schema_root: str | Path | None = None,
    *,
    names: Iterable[str] | None = None,
) -> dict[str, Draft202012Validator]:
    """Load and compile selected canonical schemas.

    An explicit schema root supports isolated tests and controlled schema
    directories. If names is omitted, all registered schemas are loaded.
    """
    root = Path(schema_root) if schema_root is not None else default_schema_root()
    selected = tuple(SCHEMA_FILES if names is None else names)
    unknown = sorted(set(selected) - SCHEMA_FILES.keys())
    if unknown:
        raise KeyError(f"Unknown CICS schema names: {unknown}")

    validators: dict[str, Draft202012Validator] = {}
    for name in selected:
        schema_path = root / SCHEMA_FILES[name]
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str = "record",
) -> None:
    """Validate one record and report all errors in deterministic path order."""
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise SchemaValidationError(details)

## Assistant

The schema registry implementation is consistent with the tests. It has the expected behavior:

- Registers all 12 canonical schema families.
- Supports custom schema roots and selective loading.
- Rejects unknown schema names.
- Compiles schemas against Draft 2020-12.
- Enables format validation.
- Produces deterministic validation-error ordering for ordinary record paths.

One potential improvement is worth investigating: the parser may be loading all 12 validators even though it only emits a subset of record types. That is an efficiency concern, not a correctness failure.

**Next, inspect the parser's validator usage:**

```bash
grep -nE 'load_validators|validate_record|validators\[|validators\.get|SCHEMA' src/cics/ingestion/chatgpt_export.py
```

Paste the output. We'll determine exactly which validators the parser needs and whether selective loading is justified.

## User

14:    **SCHEMA**\_FILES, \
16:    **load_validators**, \
17:    **validate_record** as validate_schema_record, \
57:def \_**validate_record**(validator: Any, record: dict[str, Any], label: str) -> None: \
469:    validators = **load_validators**(schema_root, names=**SCHEMA**\_FILES) \
471:    \_**validate_record**(**validators[**"source"], source_record, "source") \
472:    \_**validate_record**(**validators[**"document"], document_record, "document") \
473:    \_**validate_record**(**validators[**"conversation_graph"], graph_record, "graph") \
476:        \_**validate_record**(**validators[**"message"], record, f"message[{index}]") \
478:        \_**validate_record**(**validators[**"graph_node"], record, f"node[{index}]") \
480:        \_**validate_record**(**validators[**"graph_edge"], record, f"edge[{index}]")\
&#x20;\
&#x20;

## Assistant

Confirmed. The parser currently requests all 12 validators:

```python
validators = load_validators(schema_root, names=SCHEMA_FILES)
```

But it only uses six:

| Schema | Used by parser |
|---|---|
| `source` | Yes |
| `document` | Yes |
| `conversation_graph` | Yes |
| `message` | Yes |
| `graph_node` | Yes |
| `graph_edge` | Yes |
| `chunk` | No |
| `embedding_manifest` | No |
| `vector_payload` | No |
| `artifact_metadata` | No |
| `artifact_event` | No |
| `entity` | No |

**This is a confirmed, low-risk optimization opportunity.** The parser should request only the six validators it actually uses. The other six remain registered and available to later pipeline stages.

Before changing it, let's inspect the parser's existing tests to see whether they assert validator-loading behavior.

Run:

```bash
grep -nE 'schema|validator|parse_chatgpt_export|schema_root' tests/unit/test_chatgpt_export.py
```

Paste the output.

## User

106:    assert parsed.source_record["**schema**\_id"] == "cics.source_record.v1" \
107:    assert parsed.document_record["**schema**\_id"] == "cics.document_record.v1" \
108:    assert parsed.graph_record["**schema**\_id"] == "cics.conversation_graph_record.v1" \
109:    assert all(r["**schema**\_id"] == "cics.message_record.v1" for r in parsed.message_records) \
110:    assert all(r["**schema**\_id"] == "cics.graph_node_record.v1" for r in parsed.node_records) \
111:    assert all(r["**schema**\_id"] == "cics.graph_edge_record.v1" for r in parsed.edge_records)\
&#x20;\
&#x20;

## Assistant

The existing parser tests verify the six emitted record families, but they do not appear to test which validators are loaded. We can add coverage for that behavior rather than making an untested optimization.

I recommend a small, isolated change:

1. Define the six required schema names in the parser.
2. Pass that tuple to `load_validators()`.
3. Add a test proving the parser requests only those six.
4. Run the parser tests, then the full suite.

One detail before editing: inspect the parser's imports and function signature so we place the schema-name constant appropriately.

```bash
sed -n '1,90p' src/cics/ingestion/chatgpt_export.py
sed -n '440,490p' src/cics/ingestion/chatgpt_export.py
```

Paste both outputs. No files have been changed yet.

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
        )
    except (OverflowError, OSError, ValueError) as exc:
        raise ChatGPTExportError(f"Timestamp is out of range: {value!r}") from exc


def _content_projection(content: dict[str, Any]) -> str:
    content_type = content.get("content_type")

    if content_type in {"text", "multimodal_text"}:
        parts = content.get("parts", [])
        if not isinstance(parts, list):
            raise ChatGPTExportError(
                f"{content_type!r} content has a non-list parts field."
            )
        return "\n".join(part for part in parts if isinstance(part, str))
                "edge_ordinal": edge_ordinal,
                "source_locator": {
                    "locator_type": "mapping_parent_child",
                    "value": locator_value,
                },
                "parser_id": PARSER_ID,
                "parser_version": PARSER_VERSION,
            })
            edge_ordinal += 1

    graph_record = {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": document_identifier,
        "current_node_id": (
            node_ids[current_native_id] if current_native_id is not None else None
        ),
        "source_locator": {
            "locator_type": "conversation",
            "value": conversation_id,
        },
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
        "metadata": {
            "root_node_id": node_ids[root_native_id],
            "source_current_node": data.get("current_node"),
        },
    }

    validators = load_validators(schema_root, names=SCHEMA_FILES)

    _validate_record(validators["source"], source_record, "source")
    _validate_record(validators["document"], document_record, "document")
    _validate_record(validators["conversation_graph"], graph_record, "graph")

    for index, record in enumerate(message_records):
        _validate_record(validators["message"], record, f"message[{index}]")
    for index, record in enumerate(node_records):
        _validate_record(validators["graph_node"], record, f"node[{index}]")
    for index, record in enumerate(edge_records):
        _validate_record(validators["graph_edge"], record, f"edge[{index}]")

    validate_conversation_graph(graph_record, node_records, message_records)
    validate_mapping_tree_projection(graph_record, node_records, message_records)
    validate_graph_edges(graph_record, node_records, message_records, edge_records)

    report = {
        "conversation_id": conversation_id,
        "document_id": document_identifier,
        "source_id": source_identifier,
        "mapping_node_count": len(node_records),

## Assistant

The placement is clear. I recommend defining a dedicated tuple beside the parser metadata constants, keeping the registry itself unchanged.

One important correction: `SCHEMA_FILES` is currently imported only to supply the `names` argument. Once we replace that argument, the import can be removed.

Use this guarded patch from the repository root. It checks the expected source text before modifying anything:

```bash
python - <<'PY'
from pathlib import Path

path = Path("src/cics/ingestion/chatgpt_export.py")
text = path.read_text(encoding="utf-8")

old_import = """from cics.schemas import (
    SCHEMA_FILES,
    SchemaValidationError,
"""
new_import = """from cics.schemas import (
    SchemaValidationError,
"""

old_constants = """CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1"
"""
new_constants = """CONTENT_PROJECTION_POLICY = "chatgpt_export_text_v1"

PARSER_SCHEMA_NAMES = (
    "source",
    "document",
    "conversation_graph",
    "message",
    "graph_node",
    "graph_edge",
)
"""

old_loader = "validators = load_validators(schema_root, names=SCHEMA_FILES)"
new_loader = "validators = load_validators(schema_root, names=PARSER_SCHEMA_NAMES)"

for old, label in (
    (old_import, "schema import"),
    (old_constants, "parser constants"),
    (old_loader, "validator loader"),
):
    if text.count(old) != 1:
        raise SystemExit(f"STOP: expected exactly one {label}; found {text.count(old)}")

updated = text.replace(old_import, new_import)
updated = updated.replace(old_constants, new_constants)
updated = updated.replace(old_loader, new_loader)

path.write_text(updated, encoding="utf-8")
print("Updated parser to load only its six required schemas.")
PY
```

Then run the focused parser tests:

```bash
.venv/bin/python -m pytest tests/unit/test_chatgpt_export.py -q
```

Paste the result. After confirming it passes, we'll add a regression test that verifies the six-schema selection explicitly.

## User

Updated parser to load only its six required schemas. \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ .venv/bin/python -m pytest tests/unit/test_chatgpt_export.py -q \
.................                                                                                                                                    [100%] \
**17 passed** in 0.59s \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The parser change passes all **17 focused tests**. The six-schema selection is now implemented, and the existing parser behavior remains intact under that test suite.

Next, let's add a regression test so future changes cannot silently restore loading all 12 schemas.

First inspect the test module's imports and fixtures:

```bash
sed -n '1,75p' tests/unit/test_chatgpt_export.py
```

Paste the output. I'll give you a targeted test addition that verifies the exact schema names requested, without changing the production implementation again.

## User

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

## Assistant

The test module already has a reusable `make_export()` fixture, so we can test this without introducing new sample data.

The regression test should intercept the parser's call to `load_validators`, record the requested names, and then delegate to the real loader. That verifies the actual production behavior rather than merely testing the constant.

Before writing the test, I need the parser's public function signature and one existing invocation to avoid guessing its arguments.

Run:

```bash
grep -nE '^def parse_export_bytes|parse_export_bytes\(' tests/unit/test_chatgpt_export.py src/cics/ingestion/chatgpt_export.py
```

Paste the output. Then I'll provide the exact test patch.

## User

tests/unit/test_chatgpt_export.py:91:    return **parse_export_bytes(**&#x70;ayload, observed_name="synthetic.raw\.json") \
tests/unit/test_chatgpt_export.py:187:    parsed = **parse_export_bytes(**&#x72;aw, observed_name="/private/path/export.raw\.json") \
tests/unit/test_chatgpt_export.py:213:        **parse_export_bytes(**&#x72;aw) \
src/cics/ingestion/chatgpt_export.py:188:**def parse_export_bytes**( \
src/cics/ingestion/chatgpt_export.py:527:    return **parse_export_bytes(**\
&#x20;\
&#x20;

## Assistant

Run this to show the signature and the existing test helper:

```bash
sed -n '180,215p' src/cics/ingestion/chatgpt_export.py
sed -n '75,105p' tests/unit/test_chatgpt_export.py
```

I need to confirm whether `schema_root` is keyword-only or positional before writing the monkeypatch test. This avoids introducing a regression in the parser's existing test setup.

## User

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

## Assistant

We have the necessary signature. Add a test that monkeypatches the parser's imported loader, records its `names` argument, and delegates to the original function.

**1. Add this import** to the existing `from cics.ingestion.chatgpt_export import (...)` block:

```python
    PARSER_SCHEMA_NAMES,
```

**2. Add this test** immediately after `test_parses_all_record_families_and_validates_graph`:

```python
def test_parser_loads_only_required_schemas(monkeypatch) -> None:
    import cics.ingestion.chatgpt_export as parser

    original_loader = parser.load_validators
    observed = {}

    def tracking_loader(schema_root=None, *, names=None):
        observed["names"] = tuple(names) if names is not None else None
        return original_loader(schema_root, names=names)

    monkeypatch.setattr(parser, "load_validators", tracking_loader)

    parse_fixture()

    assert observed["names"] == PARSER_SCHEMA_NAMES
    assert len(observed["names"]) == 6
```

**3. Run the focused tests:**

```bash
.venv/bin/python -m pytest tests/unit/test_chatgpt_export.py -q
```

This test confirms that the parser requests exactly the six schemas it needs while retaining the real schema-loading and validation behavior.

## User

why are you pawning this off on me when we can run a command in konsole to accomplish the same thing

## Assistant

You're right. I should be giving you a single executable Konsole command that applies the change and verifies it, not asking you to edit files manually.

We'll use a guarded Python patch that:
- Adds the `PARSER_SCHEMA_NAMES` import to the test module.
- Inserts the regression test at the correct location.
- Checks that the expected source text exists exactly once.
- Runs the focused test suite.
- Stops without modifying anything if the expected source structure doesn't match.

I'll use that approach for subsequent code and test changes unless manual editing is specifically necessary.

## User

please do

## Assistant

Run this single command from the repository root. It applies the test patch, checks for duplicate or unexpected source structure, then runs the focused test suite.

```bash
python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_chatgpt_export.py")
text = path.read_text(encoding="utf-8")

old_import = """    PARSER_VERSION,
    parse_export_bytes,
)"""
new_import = """    PARSER_VERSION,
    PARSER_SCHEMA_NAMES,
    parse_export_bytes,
)"""

test = '''

def test_parser_loads_only_required_schemas(monkeypatch) -> None:
    import cics.ingestion.chatgpt_export as parser

    original_loader = parser.load_validators
    observed = {}

    def tracking_loader(schema_root=None, *, names=None):
        observed["names"] = tuple(names) if names is not None else None
        return original_loader(schema_root, names=names)

    monkeypatch.setattr(parser, "load_validators", tracking_loader)

    parse_fixture()

    assert observed["names"] == PARSER_SCHEMA_NAMES
    assert len(observed["names"]) == 6
'''

if text.count(old_import) != 1:
    raise SystemExit("STOP: expected import block not found exactly once.")
if "def test_parser_loads_only_required_schemas(" in text:
    raise SystemExit("STOP: regression test already exists.")

path.write_text(text.replace(old_import, new_import) + test, encoding="utf-8")
print("Regression test added.")
PY
.venv/bin/python -m pytest tests/unit/test_chatgpt_export.py -q
```

Paste the output.

## User

..................                                                                                                                                   [100%] \
**18 passed** in 0.65s \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

<badge color="success">18 passed</badge>

The regression test is in place and passing. We now have explicit coverage that:

- The parser loads exactly six schema validators.
- The shared registry still supports all 12 schemas.
- The parser continues validating its emitted records.

**Next: run the full test suite** to check for regressions outside the parser.

```bash
.venv/bin/python -m pytest -q
```

Paste the result. No commit or push yet.

## User

......................................................................................................................                               [100%] \
**118 passed** in 1.09s \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

<badge color="success">118 passed</badge>

The full suite passes. The optimization and regression test are both validated.

### Current checkpoint

| Item | State |
|---|---|
| Parser validator loading | Six required schemas only |
| Shared schema registry | All 12 schemas retained |
| Parser tests | 18 passed |
| Full test suite | 118 passed |
| Commit / push | Not performed |

### Next step

Let's inspect the current diff before moving on. This verifies that only the intended production and test files changed.

Run:

```bash
git diff --check && git diff --stat && git status --short
```

Then paste the output. We'll review the changes and identify the next CICS consolidation gate.

## User

src/cics/ingestion/chatgpt_export.py | 12 ++++++++++--
 tests/unit/test_chatgpt_export.py    | 19 +++++++++++++++++++
 2 files changed, 29 insertions(+), 2 deletions(-)
 M src/cics/ingestion/chatgpt_export.py
 M tests/unit/test_chatgpt_export.py

## Assistant

Diff review summary is consistent with the intended change:

- `src/cics/ingestion/chatgpt_export.py`: six-schema selection and removal of the unused `SCHEMA_FILES` import.
- `tests/unit/test_chatgpt_export.py`: regression test verifying the exact schema selection.
- `git diff --check` passed (no whitespace errors).
- Exactly two modified files; no unrelated changes.

The implementation is validated but remains uncommitted.

**Next consolidation target:** inspect the provenance and manifest orchestration. The parser now produces validated records, but we still need to establish how those records become canonical, traceable source and document artifacts.

Let's inspect the existing ingestion and provenance modules before choosing the next change:

```bash
find src/cics/ingestion src/cics/provenance -maxdepth 2 -type f -name '*.py' -print | sort
```

This is read-only. We'll use the actual module inventory to choose the next gate rather than inventing a new architecture.

## User

src/cics/ingestion/chatgpt_export.py
src/cics/ingestion/__init__.py
src/cics/provenance/hashing.py
src/cics/provenance/identity.py
src/cics/provenance/__init__.py

## Assistant

The module inventory confirms that ingestion currently has one parser and two provenance utilities: hashing and identity generation. There is no dedicated source/manifest orchestration module in either package.

That makes the next gap clearer: we need to determine whether the existing provenance primitives already provide enough information to build a canonical ingestion manifest, or whether that capability is still absent.

Let's inspect the existing provenance contracts before designing anything. Run this single command:

```bash
sed -n '1,240p' src/cics/provenance/hashing.py
sed -n '1,280p' src/cics/provenance/identity.py
cat src/cics/ingestion/__init__.py
cat src/cics/provenance/__init__.py
```

I'll map what is already implemented against the source/manifest requirements. We should extend existing contracts rather than introduce overlapping abstractions.

## User

cat src/cics/ingestion/__init__.py
cat src/cics/provenance/__init__.py
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import blake3


HASH_HEX_LENGTH = 64


def blake3_hex(data: bytes) -> str:
    return blake3.blake3(data).hexdigest()


def hash_file(path: str | Path, *, chunk_size: int = 1024 * 1024) -> str:
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_file():
        raise ValueError(f"Not a file: {resolved}")

    digest = blake3.blake3()
    with resolved.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize a policy/identity projection deterministically.

    Record manifests use their schema-defined field order. This helper is for
    hash projections whose contract declares object-key order insignificant.
    """

    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def hash_canonical_json(value: Any) -> str:
    return blake3_hex(canonical_json_bytes(value))
from __future__ import annotations

import re
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from .hashing import HASH_HEX_LENGTH, blake3_hex, canonical_json_bytes


_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb"}
_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb)_[a-f0-9]{64}$")
_ARTIFACT_ID_RE = re.compile(r"^art_[a-f0-9]{32}$")
_ENTITY_ID_RE = re.compile(r"^ent_[a-z0-9][a-z0-9._-]*$")

_RAW_HASH_RE = re.compile(rf"^[a-f0-9]{{{HASH_HEX_LENGTH}}}$")


def _validate_raw_hash(value: str, *, field: str) -> None:
    if not isinstance(value, str) or not _RAW_HASH_RE.fullmatch(value):
        raise ValueError(
            f"{field} must be a {HASH_HEX_LENGTH}-character lowercase hex hash"
        )



def _hash_id(prefix: str, payload: bytes) -> str:
    if prefix not in _HASH_ID_PREFIXES:
        raise ValueError(f"Unsupported hash ID prefix: {prefix}")
    return f"{prefix}_{blake3_hex(payload)}"


def source_id(source_format: str, exact_source_bytes: bytes) -> str:
    if not source_format.strip():
        raise ValueError("source_format must be non-empty")
    return _hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes)


def document_id_from_native(
    source_format: str,
    native_object_type: str,
    native_document_id: str,
) -> str:
    parts = (source_format, native_object_type, native_document_id)
    if any(not part.strip() for part in parts):
        raise ValueError("Native document identity fields must be non-empty")
    payload = b"\0".join(part.encode("utf-8") for part in parts)
    return _hash_id("doc", payload)


def document_id_from_fingerprint(
    source_format: str,
    canonicalization_version: str,
    canonical_document: Mapping[str, Any] | Sequence[Any],
) -> str:
    if not source_format.strip() or not canonicalization_version.strip():
        raise ValueError("source_format and canonicalization_version must be non-empty")
    payload = (
        source_format.encode("utf-8")
        + b"\0"
        + canonicalization_version.encode("utf-8")
        + b"\0"
        + canonical_json_bytes(canonical_document)
    )
    return _hash_id("doc", payload)

def node_id(document_id: str, native_node_id: str) -> str:
    """Return a deterministic identity for a graph node within a document."""
    validate_hash_id(document_id, expected_prefix="doc")

    if not isinstance(native_node_id, str) or not native_node_id.strip():
        raise ValueError("native_node_id must be a non-empty string")

    payload = (
        document_id.encode("ascii")
        + b"\0"
        + native_node_id.encode("utf-8")
    )
    return _hash_id("node", payload)



def edge_id(
    document_id: str,
    *,
    relationship_type: str,
    source_native_node_id: str,
    target_native_node_id: str,
    source_locator: Mapping[str, Any],
    edge_ordinal: int,
    native_edge_id: str | None = None,
) -> str:
    """Return a deterministic, document-scoped identity for a graph edge."""
    validate_hash_id(document_id, expected_prefix="doc")
    required = {
        "relationship_type": relationship_type,
        "source_native_node_id": source_native_node_id,
        "target_native_node_id": target_native_node_id,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if not isinstance(source_locator, Mapping) or not source_locator:
        raise ValueError("source_locator must be a non-empty mapping")
    if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0:
        raise ValueError("edge_ordinal must be a non-negative integer")

    if native_edge_id is not None:
        if not isinstance(native_edge_id, str) or not native_edge_id.strip():
            raise ValueError("native_edge_id must be a non-empty string when provided")
        projection = {"native_edge_id": native_edge_id}
    else:
        projection = {
            "relationship_type": relationship_type,
            "source_native_node_id": source_native_node_id,
            "target_native_node_id": target_native_node_id,
            "source_locator": dict(source_locator),
            "edge_ordinal": edge_ordinal,
        }

    payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection)
    return _hash_id("edge", payload)


def message_id(document_id: str, native_or_deterministic_locator: str) -> str:
    validate_hash_id(document_id, expected_prefix="doc")
    if not native_or_deterministic_locator.strip():
        raise ValueError("message locator must be non-empty")
    payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8")
    return _hash_id("msg", payload)


def chunk_id(
    *,
    document_id: str,
    source_spans: Sequence[Mapping[str, Any]],
    content_hash: str,
    chunker_id: str,
    chunker_version: str,
    chunk_policy_hash: str,
) -> str:
    validate_hash_id(document_id, expected_prefix="doc")
    if not source_spans:
        raise ValueError("source_spans must be non-empty")
    for value, name in (
        (content_hash, "content_hash"),
        (chunker_id, "chunker_id"),
        (chunker_version, "chunker_version"),
        (chunk_policy_hash, "chunk_policy_hash"),
    ):
        if not value.strip():
            raise ValueError(f"{name} must be non-empty")

    projection = {
        "document_id": document_id,
        "source_spans": list(source_spans),
        "content_hash": content_hash,
        "chunker_id": chunker_id,
        "chunker_version": chunker_version,
        "chunk_policy_hash": chunk_policy_hash,
    }
    return _hash_id("chk", canonical_json_bytes(projection))


def embedding_build_id(
    *,
    chunk_manifest_hash: str,
    model_id: str,
    model_revision: str | None,
    vector_dimension: int,
    vector_dtype: str,
    embedding_policy_hash: str,
    implementation_id: str,
    implementation_version: str,
) -> str:
    if (
        isinstance(vector_dimension, bool)
        or not isinstance(vector_dimension, int)
        or vector_dimension <= 0
    ):
        raise ValueError("vector_dimension must be a positive integer")

    _validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash")
    _validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash")

    projection = {
        "chunk_manifest_hash": chunk_manifest_hash,
        "model_id": model_id,
        "model_revision": model_revision,
        "vector_dimension": vector_dimension,
        "vector_dtype": vector_dtype,
        "embedding_policy_hash": embedding_policy_hash,
        "implementation_id": implementation_id,
        "implementation_version": implementation_version,
    }

    for key, value in projection.items():
        if key == "model_revision" or key == "vector_dimension":
            continue
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be non-empty")

    return _hash_id("emb", canonical_json_bytes(projection))


def new_artifact_id() -> str:
    return f"art_{uuid.uuid4().hex}"


def validate_hash_id(value: str, *, expected_prefix: str | None = None) -> str:
    match = _HASH_ID_RE.fullmatch(value)
    if not match:
        raise ValueError(f"Invalid canonical hash ID: {value!r}")
    if expected_prefix is not None and match.group(1) != expected_prefix:
        raise ValueError(f"Expected {expected_prefix}_ ID, got {value!r}")
    return value


def validate_artifact_id(value: str) -> str:
    if not _ARTIFACT_ID_RE.fullmatch(value):
        raise ValueError(f"Invalid artifact ID: {value!r}")
    return value


def validate_entity_id(value: str) -> str:
    if not _ENTITY_ID_RE.fullmatch(value):
        raise ValueError(f"Invalid governed entity ID: {value!r}")
    return value
"""Source-format ingestion adapters."""
from .hashing import blake3_hex, canonical_json_bytes, hash_canonical_json, hash_file
from .identity import (
    chunk_id,
    document_id_from_fingerprint,
    document_id_from_native,
    edge_id,
    embedding_build_id,
    message_id,
    new_artifact_id,
    node_id,
    source_id,
    validate_artifact_id,
    validate_entity_id,
    validate_hash_id,
)

__all__ = [
    "blake3_hex",
    "canonical_json_bytes",
    "chunk_id",
    "document_id_from_fingerprint",
    "document_id_from_native",
    "edge_id",
    "embedding_build_id",
    "hash_canonical_json",
    "hash_file",
    "message_id",
    "new_artifact_id",
    "node_id",
    "source_id",
    "validate_artifact_id",
    "validate_entity_id",
    "validate_hash_id",
]

## Assistant

The provenance layer already provides several important building blocks:

- **Exact source identity:** `source_id()` hashes the source format and exact raw bytes.
- **Document identity:** native identifiers or canonicalized document fingerprints.
- **Graph identity:** deterministic node, edge, and message IDs.
- **Content integrity:** BLAKE3 file and canonical JSON hashing.
- **Future pipeline identity:** chunk and embedding build IDs.
- **Artifact identity:** UUID-based artifact IDs and validation.

The key distinction is that these are identity and hashing primitives, not ingestion orchestration. They do not yet establish a canonical source manifest, coordinate artifact lifecycle events, or guarantee that parsed records are durably associated with their original source.

Before implementing that layer, we need to follow the existing contract rather than invent a manifest format.

Run this single read-only command:

```bash
printf '\n===== SOURCE SCHEMA =====\n'
cat schemas/source_record_v1.json
printf '\n===== ARTIFACT METADATA SCHEMA =====\n'
cat schemas/artifact_metadata_v1.json
printf '\n===== ARTIFACT EVENT SCHEMA =====\n'
cat schemas/artifact_event_v1.json
printf '\n===== SCHEMA AND MANIFEST CONTRACT =====\n'
sed -n '1,300p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

This will establish:
1. What a canonical source record must contain.
2. How artifact metadata and lifecycle events are represented.
3. Whether the contract already specifies manifest construction, hashing, and persistence.

Then we'll define the next acceptance gate and implement it with a guarded Konsole patch and automated tests. No chunking, embeddings, or Qdrant.

## Assistant

The schemas and contract establish an important distinction: **source registration and artifact management are separate concerns.** We should not combine them into one manifest or identity mechanism.

### What the contract requires

**1. Source registration**

A source record represents one immutable input. Its required fields are:

- `source_id`
- `source_format`
- `content_hash`
- `byte_length`
- Schema ID and version

The source ID is derived from the format and exact raw bytes. The content hash independently records the BLAKE3 hash of those bytes. Filesystem paths are explicitly excluded from canonical identity. <FileCite ref_id="turn0file0" line_range_start={180} line_range_end={222} />

**2. Document registration**

A document is a logical parsed unit within a source. Its identity is separate from the source identity, and its record must retain the source relationship, parser identity/version, and source-local locator. <FileCite ref_id="turn0file0" line_range_start={224} line_range_end={260} />

**3. Artifact lifecycle**

Artifact metadata represents current state. Artifact events represent lifecycle transitions and provide an event history. These are not substitutes for source records. <FileCite ref_id="turn0file0" line_range_start={47} line_range_end={69} />

**4. Manifest serialization**

The contract specifies canonical JSONL, fixed field ordering, exactly one trailing newline, and BLAKE3 over the exact canonical manifest bytes. Source manifests are ordered by `source_id`; document manifests by `document_id`. <FileCite ref_id="turn0file0" line_range_start={145} line_range_end={178} />

### Next inspection

We should first determine whether the parser's existing source and document records already satisfy those requirements.

Run this one command:

```bash
sed -n '250,360p' src/cics/ingestion/chatgpt_export.py
```

This will let us compare the actual emitted records against the canonical contracts before implementing source-manifest orchestration. No changes yet.

## User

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

    message_ids: dict[str, str] = {}
    for native_id, node in mapping.items():
        message = node.get("message")
        if isinstance(message, dict):
            native_message_id = message.get("id")
            locator = (
                native_message_id
                if isinstance(native_message_id, str) and native_message_id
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
            "native_message_id": message.get("id", native_id),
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

## Assistant

This reveals one important contract question.

The document record currently sets:

```python
"content_hash": exact_hash,
```

The schema/manifest contract specifies that a document's `content_hash`, when present, must hash the **canonical normalized document representation**, not the raw source file. The raw-byte hash belongs to the source record. <FileCite ref_id="turn0file0" line_range_start={252} line_range_end={262} />

We should not change this blindly. First, I want to establish exactly what `exact_hash` represents and whether the document record includes its required `source_id`.

Run:

```bash
sed -n '190,275p' src/cics/ingestion/chatgpt_export.py
```

That will show the source record, document identity, and hash derivation together. Then we can identify any actual contract violations and address them with tests and a single Konsole patch.

## User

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

    message_ids: dict[str, str] = {}
    for native_id, node in mapping.items():
        message = node.get("message")
        if isinstance(message, dict):
            native_message_id = message.get("id")
            locator = (

## Assistant

The source record is correct on the points shown:

- `content_hash` is BLAKE3 of the exact raw export bytes.
- `source_id` is derived from the source format and those same exact bytes.
- `byte_length` records the raw byte count.
- `observed_name`, when supplied, is reduced to a filename rather than storing a machine-specific path.

The document record also correctly references `source_id` and has the required parser identity and structured source locator.

**One confirmed contract mismatch:** `document_record["content_hash"]` is assigned `exact_hash`, which is the raw source hash. The contract distinguishes this from the document hash, which must represent the canonical normalized document content. We need to determine the existing normalization boundary before changing it.

Run this to inspect the normalization function and existing hash-related tests:

```bash
grep -n -E 'def _content_projection|content_hash|document_record|exact_hash' src/cics/ingestion/chatgpt_export.py tests/unit/test_chatgpt_export.py
```

I’ll use those results to define the document hash without changing the established source identity or message hashing behavior.
