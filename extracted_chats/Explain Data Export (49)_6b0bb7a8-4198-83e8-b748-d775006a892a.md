# Explain Data Export (49)

- Conversation ID: `6b0bb7a8-4198-83e8-b748-d775006a892a`
- Exported: 2026-12-08T21:59:28.432Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The canonical identity layer already supports R1's artifact identity requirements.

- `new_artifact_id()` generates UUID-based `art_` identifiers.
- `validate_artifact_id()` enforces the artifact ID format.
- This matches the `artifact_metadata_v1` and `artifact_event_v1` schemas.
- No new artifact identity mechanism is needed.

One important distinction: artifact IDs are intentionally UUID-based rather than content-addressed. The content hash identifies the current governed content; the artifact ID identifies the persistent artifact across revisions.

## Consolidation assessment

The donor review establishes that CICS should preserve selected behavior, not promote either donor system wholesale.

| Foundation | Current position | Remaining work |
|---|---|---|
| Provenance identity and hashing | Implemented | Reuse |
| Canonical record schemas | Implemented | Expand tests |
| ChatGPT export parser | Implemented and tested | Graph-edge emission |
| Graph validation | Partial | General edge integrity |
| Configuration projections | Implemented locally | Retain and test |
| Schema registry | Not established | Implement |
| Manifest serialization and metadata | Not established | Implement |
| Cross-manifest validation | Not established | Implement |
| R3 corpus controls | Donor assessed | Integrate as policy |
| R1 artifact lifecycle | Donor assessed | Implement canonical service |

The parser has already passed the real-corpus structural check, and the full test suite previously passed 113 tests. Those are useful milestones, but they do not satisfy the manifest and referential-integrity acceptance gates.

## Recommended implementation sequence

1. **Shared schema infrastructure:** centralize Draft 2020-12 schema loading, validation, and format checking.
2. **Canonical manifests:** implement schema-ordered JSONL serialization, deterministic record ordering, BLAKE3 byte hashes, and companion metadata.
3. **Corpus controls:** integrate R3's useful policy behavior without its path-derived identity or hard-coded paths.
4. **Referential integrity:** validate source/document/message/graph relationships, including unresolved and ambiguous edge evidence.
5. **Artifact lifecycle:** implement R1's state machine through canonical metadata and append-only events.
6. **Acceptance testing:** test deterministic rebuilds, relocation portability, manifest hashes, event sequencing, and cross-manifest integrity.

Chunking, embeddings, and Qdrant remain out of scope until these gates pass.

## Proposed next action

I recommend starting with the shared schema infrastructure. It is the lowest-level missing dependency and will support both manifest validation and the artifact lifecycle.

No implementation has been performed as part of this review.

**Do you authorize beginning that implementation, with the existing CICS consolidation constraints and one command at a time?**

## User

**Do you authorize beginning that implementation, with the existing CICS consolidation constraints and one command at a time?**

yes

## Assistant

Authorization confirmed. We’ll begin the CICS consolidation implementation under the established constraints:

- One command at a time.
- No GACP, chunking, embeddings, or Qdrant.
- Preserve existing canonical identity and hashing implementations.
- No unrelated Steam Deck changes.
- No commits or pushes.
- Inspect before editing; validate each change with the project `.venv`.

**Step 1 — inspect the existing schema-loading implementation.**

The ChatGPT export parser already uses `Draft202012Validator` and `FormatChecker`. Before creating shared infrastructure, we need to see exactly how it loads schemas so the new implementation reuses rather than duplicates that logic.

Run this single read-only command from the CICS repository root:

```bash
sed -n '1,300p' src/cics/ingestion/chatgpt_export.py
```

Paste the output. We’ll use it to define the smallest safe shared-schema change.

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

from jsonschema import Draft202012Validator, FormatChecker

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

SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
}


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


def _schema_validators(schema_root: Path) -> dict[str, Draft202012Validator]:
    validators = {}
    for name, filename in SCHEMA_FILES.items():
        schema = json.loads((schema_root / filename).read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def _validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str,
) -> None:
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise ChatGPTExportError(details)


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

## Assistant

The parser confirms the duplication point: it currently owns a private `_schema_validators()` loader that reads six schemas, checks their Draft 2020-12 validity, and creates validators with `FormatChecker`.

That is the logic to centralize. We should preserve the parser's current validation behavior and error reporting while moving schema discovery/loading into a shared `cics.schemas` module. The shared layer should support all 12 canonical schemas, not just the six used by this parser.

I also see that the parser imports graph validators directly, so this change should not absorb graph integrity logic into the schema registry. JSON Schema validation and cross-record graph validation remain separate responsibilities.

**Next command — inspect the parser's schema-loading call sites and remaining validation flow:**

```bash
grep -n -A12 -B8 -E '_schema_validators|_validate_record|schema_root|validators\[' src/cics/ingestion/chatgpt_export.py
```

This will let us preserve the existing parser interface and avoid changing unrelated parsing behavior.

## User

52-    document_record: dict[str, Any] \
53-    graph_record: dict[str, Any] \
54-    message_records: tuple[dict[str, Any], ...] \
55-    node_records: tuple[dict[str, Any], ...] \
56-    edge_records: tuple[dict[str, Any], ...] \
57-    report: dict[str, Any] \
58- \
59- \
60:def **\_schema_validators**(**schema_root**: Path) -> dict[str, Draft202012Validator]\: \
61-    validators = {} \
62-    for name, filename in SCHEMA_FILES.items(): \
63:        schema = json.loads((**schema_root** / filename).read_text(encoding="utf-8")) \
64-        Draft202012Validator.check_schema(schema) \
65:        **validators[**&#x6E;ame] = Draft202012Validator( \
66-            schema, \
67-            format_checker=FormatChecker(), \
68-        ) \
69-    return validators \
70- \
71- \
72:def **\_validate_record**( \
73-    validator: Draft202012Validator, \
74-    record: dict[str, Any], \
75-    label: str, \
76-) -> None: \
77-    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path)) \
78-    if errors: \
79-        details = "; ".join( \
80-            f"{label}{list(error.path)}: {error.message}" for error in errors \
81-        ) \
82-        raise ChatGPTExportError(details) \
83- \
84- \
\-- \
197-        ) \
198-    return roots[0] \
199- \
200- \
201-def parse_export_bytes( \
202-    raw_bytes: bytes, \
203-    \*, \
204-    observed_name: str | None = None, \
205:    **schema_root**: Path | None = None, \
206-) -> ParsedConversation: \
207-    """Parse one exact raw export payload into validated CICS records.""" \
208-    if not isinstance(raw_bytes, bytes) or not raw_bytes: \
209-        raise ChatGPTExportError("Input must be non-empty raw bytes.") \
210- \
211-    try: \
212-        data = json.loads(raw_bytes.decode("utf-8")) \
213-    except (UnicodeDecodeError, json.JSONDecodeError) as exc: \
214-        raise ChatGPTExportError("Input is not valid UTF-8 JSON.") from exc \
215- \
216-    if not isinstance(data, dict): \
217-        raise ChatGPTExportError("Conversation export root must be a JSON object.") \
\-- \
482-        "parser_id": PARSER_ID, \
483-        "parser_version": PARSER_VERSION, \
484-        "metadata": { \
485-            "root_node_id": node_ids[root_native_id], \
486-            "source_current_node": data.get("current_node"), \
487-        }, \
488-    } \
489- \
490:    **schema_root** = **schema_root** or Path(\_\_file\_\_).resolve().parents[3] / "schemas" \
491:    validators = **\_schema_validators**(Path(**schema_root**)) \
492- \
493:    **\_validate_record**(**validators[**"source"], source_record, "source") \
494:    **\_validate_record**(**validators[**"document"], document_record, "document") \
495:    **\_validate_record**(**validators[**"conversation_graph"], graph_record, "graph") \
496- \
497-    for index, record in enumerate(message_records): \
498:        **\_validate_record**(**validators[**"message"], record, f"message[{index}]") \
499-    for index, record in enumerate(node_records): \
500:        **\_validate_record**(**validators[**"graph_node"], record, f"node[{index}]") \
501-    for index, record in enumerate(edge_records): \
502:        **\_validate_record**(**validators[**"graph_edge"], record, f"edge[{index}]") \
503- \
504-    validate_conversation_graph(graph_record, node_records, message_records) \
505-    validate_mapping_tree_projection(graph_record, node_records, message_records) \
506-    validate_graph_edges(graph_record, node_records, message_records, edge_records) \
507- \
508-    report = { \
509-        "conversation_id": conversation_id, \
510-        "document_id": document_identifier, \
511-        "source_id": source_identifier, \
512-        "mapping_node_count": len(node_records), \
513-        "message_count": len(message_records), \
514-        "structural_node_count": len(node_records) - len(message_records), \
\-- \
529-        edge_records=tuple(edge_records), \
530-        report=report, \
531-    ) \
532- \
533- \
534-def parse_export_file( \
535-    path: str | Path, \
536-    \*, \
537:    **schema_root**: Path | None = None, \
538-) -> ParsedConversation: \
539-    """Parse one export file without changing it.""" \
540-    source_path = Path(path) \
541-    return parse_export_bytes( \
542-        source_path.read_bytes(), \
543-        observed_name=source_path.name, \
544:        **schema_root**=**schema_root**, \
545-    )\
&#x20;\
&#x20;

## Assistant

The call sites establish a clean migration boundary:

- `schema_root` is already injectable, so tests can continue using temporary or alternate schema directories.
- The parser validates six record families individually.
- Graph integrity checks execute separately after schema validation.
- `parse_export_file()` delegates to `parse_export_bytes()`, so the public parsing interface can remain unchanged.

Before editing, check whether tests depend directly on the private `_schema_validators()` helper.

Run:

```bash
grep -RInE '_schema_validators|_validate_record|schema_root' tests
```

Paste the output. We should preserve any existing test contracts while moving the loader.

## User

(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ grep -RInE '\_schema_validators|\_validate_record|schema_root' tests \
(**1**)(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

No tests reference `_schema_validators()` or `_validate_record()` directly. That gives us room to replace the private loader without breaking an established test interface.

**Next: inspect the package layout** so the shared registry goes in the right place and does not conflict with the repository-level `schemas/` directory.

```bash
find src/cics -maxdepth 2 -type f -not -path '*/__pycache__/*' -printf '%P\n' | sort
```

## User

(**1**)(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ find src/cics -maxdepth 2 -type f -not -path '\*/\_\_pycache\_\_/\*' -printf '%P\n' | sort \
config/\_\_init\_\_.py \
config/loader.py \
config/models.py \
graph/validation.py \
ingestion/chatgpt_export.py \
ingestion/\_\_init\_\_.py \
\_\_init\_\_.py \
provenance/hashing.py \
provenance/identity.py \
provenance/\_\_init\_\_.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The package has no existing schema module. I recommend adding `src/cics/schemas.py` rather than a nested package: this is a small shared service, and it keeps the current package structure simple.

The registry will:
- Discover the repository's canonical `schemas/` directory by default.
- Accept an explicit schema root, preserving parser testability.
- Validate schema definitions with `Draft202012Validator.check_schema()`.
- Cache compiled validators per schema root and filename.
- Use `FormatChecker()` consistently.
- Expose named lookup and record-validation functions.
- Keep graph and cross-manifest integrity checks outside this module.

We should first check the current working tree so the edit does not overwrite or conflict with other in-progress changes.

Run this read-only command:

```bash
git status --short
```

Paste the output. Then I’ll provide one guarded edit command to add the shared registry and migrate the parser without changing its public API.

## User

(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ git status --short \
&#x20;M src/cics/config/models.py \
&#x20;M tests/unit/test_config.py \
?? src/cics/ingestion/ \
?? tests/unit/test_chatgpt_export.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The worktree contains only the expected configuration changes and the new ingestion parser/tests. I’ll leave those changes intact.

One final targeted inspection is needed before the edit: the parser’s imports and `SCHEMA_FILES` declaration, so the migration can be applied with exact, guarded replacements.

```bash
sed -n '1,85p' src/cics/ingestion/chatgpt_export.py
```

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

from jsonschema import Draft202012Validator, FormatChecker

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

SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
}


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


def _schema_validators(schema_root: Path) -> dict[str, Draft202012Validator]:
    validators = {}
    for name, filename in SCHEMA_FILES.items():
        schema = json.loads((schema_root / filename).read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def _validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str,
) -> None:
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise ChatGPTExportError(details)


def _timestamp(value: Any) -> str | None:

## Assistant

The parser’s schema mapping is local, and its validation error type is part of the parser’s behavior. The migration will centralize all 12 schema definitions while preserving `ChatGPTExportError` for invalid ChatGPT records and keeping the existing `schema_root` override.

I’ll avoid caching validators in this first pass. That prevents stale compiled schemas when tests or callers supply a custom schema directory.Run this single guarded edit command from the repository root. It creates `src/cics/schemas.py` and updates only the parser; it aborts if the expected source blocks differ or the new module already exists.

```bash
python - <<'PY'
from pathlib import Path

root = Path.cwd()
module_path = root / "src/cics/schemas.py"
parser_path = root / "src/cics/ingestion/chatgpt_export.py"
schema_dir = root / "schemas"

if module_path.exists():
    raise SystemExit(f"ABORT: {module_path} already exists.")
if not parser_path.is_file():
    raise SystemExit(f"ABORT: parser not found: {parser_path}")

schema_files = {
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
missing = [name for name in schema_files.values() if not (schema_dir / name).is_file()]
if missing:
    raise SystemExit(f"ABORT: canonical schema files missing: {missing}")

source = parser_path.read_text(encoding="utf-8")

old_import = "from jsonschema import Draft202012Validator, FormatChecker\n"
new_import = (
    "from cics.schemas import (\n"
    "    SCHEMA_FILES,\n"
    "    SchemaValidationError,\n"
    "    load_validators,\n"
    "    validate_record as validate_schema_record,\n"
    ")\n"
)
old_mapping = '''SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
}
'''
old_helpers = '''def _schema_validators(schema_root: Path) -> dict[str, Draft202012Validator]:
    validators = {}
    for name, filename in SCHEMA_FILES.items():
        schema = json.loads((schema_root / filename).read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def _validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str,
) -> None:
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise ChatGPTExportError(details)
'''
new_helpers = '''def _validate_record(validator: Any, record: dict[str, Any], label: str) -> None:
    try:
        validate_schema_record(validator, record, label)
    except SchemaValidationError as exc:
        raise ChatGPTExportError(str(exc)) from exc
'''

for label, old in (
    ("jsonschema import", old_import),
    ("local schema mapping", old_mapping),
    ("local schema helpers", old_helpers),
):
    if source.count(old) != 1:
        raise SystemExit(f"ABORT: expected exactly one match for {label}.")

source = source.replace(old_import, new_import, 1)
source = source.replace(old_mapping, "", 1)
source = source.replace(old_helpers, new_helpers, 1)

old_loader_call = '''    schema_root = schema_root or Path(__file__).resolve().parents[3] / "schemas"
    validators = _schema_validators(Path(schema_root))
'''
new_loader_call = '''    validators = load_validators(schema_root, names=SCHEMA_FILES)
'''
if source.count(old_loader_call) != 1:
    raise SystemExit("ABORT: expected exactly one parser schema-loader call.")

source = source.replace(old_loader_call, new_loader_call, 1)

module = '''"""Shared loading and validation for canonical CICS JSON schemas."""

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
'''

module_path.write_text(module, encoding="utf-8")
parser_path.write_text(source, encoding="utf-8")
print("Created src/cics/schemas.py")
print("Updated src/cics/ingestion/chatgpt_export.py")
print("Registered schemas:", len(schema_files))
PY
```

After it completes, paste the output. We’ll run the parser tests first, then the full suite.

## User

Created src/cics/schemas.py \
Updated src/cics/ingestion/chatgpt_export.py \
Registered schemas: 12 \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The shared schema registry is in place, and the parser now uses it while retaining its existing error boundary and custom schema-root support.

**Next: run the focused parser and schema tests.**

```bash
.venv/bin/python -m pytest -q tests/unit/test_chatgpt_export.py tests/unit/test_schemas.py
```

Paste the complete output.

## User

(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ .venv/bin/python -m pytest -q tests/unit/test_chatgpt_export.py tests/unit/test_schemas.py \
..................................                                                                                                                   [100%] \
**34 passed** in 1.22s \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The focused tests pass: **34 passed**. The parser migration has not broken the existing ChatGPT export or canonical schema tests.

Next, run the full unit suite to catch import or integration regressions elsewhere in CICS.```bash id="u9y8b2"
.venv/bin/python -m pytest -q
```

Paste the result. After that, I’ll add direct tests for the new shared registry itself, including all-12 loading, custom schema roots, unknown schema names, and format validation.

## User

the format of your output was messed up. please repeat that

## Assistant

The focused tests pass: **34 passed**. The parser migration has not broken the existing ChatGPT export or canonical schema tests.

Next, run the full unit suite:

```bash
.venv/bin/python -m pytest -q
```

Paste the complete output. After that, I’ll add direct tests for the shared registry: all 12 schemas, custom schema roots, unknown schema names, and format validation.
