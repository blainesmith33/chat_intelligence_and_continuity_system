# Explain Data Export (60)

- Conversation ID: `6b0c61a8-2c14-83e8-a3e9-667b2e5c062d`
- Exported: 2026-12-08T22:04:02.621Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

Confirmed. The fix should preserve the actual native ID only when it is a non-empty string. Otherwise, `native_message_id` should be omitted from the record, while `message_id` continues using the deterministic mapping-node fallback.

I need the fixture construction code to write regression tests without changing unrelated parser behavior. Run:

```bash
sed -n '1,145p' tests/unit/test_chatgpt_export.py
```

Then I'll provide one guarded patch covering all four fallback cases.

## User

import json

import pytest

from cics.ingestion.chatgpt_export import (
    ChatGPTExportError,
    CONTENT_PROJECTION_POLICY,
    PARSER_ID,
    PARSER_VERSION,
    PARSER_SCHEMA_NAMES,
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
    assert "content_hash" not in parsed.document_record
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

## Assistant

The fixture is sufficient. I'll add a parameterized regression test for all four cases: missing key, `None`, empty string, and non-string value.

Expected behavior:
- `message_id` is derived from the mapping-node ID when no usable native ID exists.
- `native_message_id` is omitted rather than populated with an invalid or synthetic value.
- A valid native message ID remains unchanged.

I'll also make the parser treat whitespace-only IDs as unusable, consistently in both identity generation and record emission.Copy and run this entire block from the CICS repository root. It checks every expected source fragment before writing either file; if a guard fails, it aborts without modifying files.

```bash
python - <<'PY'
from pathlib import Path

parser_path = Path("src/cics/ingestion/chatgpt_export.py")
test_path = Path("tests/unit/test_chatgpt_export.py")

parser = parser_path.read_text()
tests = test_path.read_text()

old_identity = '''            locator = (
                native_message_id
                if isinstance(native_message_id, str) and native_message_id
                else native_id
            )
'''
new_identity = '''            locator = (
                native_message_id
                if isinstance(native_message_id, str) and native_message_id.strip()
                else native_id
            )
'''

old_record_field = '''            "native_message_id": message.get("id", native_id),
'''
new_record_field = '''            **(
                {"native_message_id": native_message_id}
                if isinstance(native_message_id, str) and native_message_id.strip()
                else {}
            ),
'''

old_record_anchor = '''        record = {
            "schema_id": "cics.message_record.v1",
'''
new_record_anchor = '''        native_message_id = message.get("id")
        record = {
            "schema_id": "cics.message_record.v1",
'''

old_test_import = '''from cics.provenance.hashing import blake3_hex
'''
new_test_import = '''from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import message_id
'''

old_test_anchor = '''def test_structural_nodes_preserve_absent_and_null_message_states() -> None:
'''
new_test = '''@pytest.mark.parametrize(
    "native_id_state",
    ["missing", "null", "empty", "non_string"],
)
def test_message_identity_falls_back_when_native_id_is_unusable(
    native_id_state: str,
) -> None:
    data = make_export()
    message = data["mapping"]["user-node"]["message"]

    if native_id_state == "missing":
        message.pop("id")
    elif native_id_state == "null":
        message["id"] = None
    elif native_id_state == "empty":
        message["id"] = ""
    else:
        message["id"] = 123

    parsed = parse_fixture(data)
    record = next(
        item for item in parsed.message_records
        if item["source_locator"]["value"] == "user-node"
    )

    assert record["message_id"] == message_id(
        parsed.document_record["document_id"],
        "user-node",
    )
    assert "native_message_id" not in record


def test_structural_nodes_preserve_absent_and_null_message_states() -> None:
'''

checks = [
    (parser.count(old_identity) == 1, "parser identity expression"),
    (parser.count(old_record_field) == 1, "parser native_message_id field"),
    (parser.count(old_record_anchor) == 1, "parser record anchor"),
    (tests.count(old_test_import) == 1, "test import anchor"),
    (tests.count(old_test_anchor) == 1, "test insertion anchor"),
]

failures = [name for ok, name in checks if not ok]
if failures:
    raise SystemExit("ABORTED — unexpected source state: " + ", ".join(failures))

updated_parser = (
    parser
    .replace(old_identity, new_identity, 1)
    .replace(old_record_anchor, new_record_anchor, 1)
    .replace(old_record_field, new_record_field, 1)
)
updated_tests = (
    tests
    .replace(old_test_import, new_test_import, 1)
    .replace(old_test_anchor, new_test, 1)
)

parser_path.write_text(updated_parser)
test_path.write_text(updated_tests)
print("Applied guarded parser and regression-test changes.")
PY
```

Then run the focused tests:

```bash
pytest -q tests/unit/test_chatgpt_export.py
```

I'll review the result before moving on to cross-manifest validation.

## User

Applied guarded parser and regression-test changes. \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ pytest -q tests/unit/test_chatgpt_export.py \
bash: pytest: command not found\
&#x20;\
&#x20;

## Assistant

Your system's Python environment doesn't expose `pytest` as a standalone command. The patch was applied; no test result yet.

Use the module invocation:

```bash
python -m pytest -q tests/unit/test_chatgpt_export.py
```

If that reports `No module named pytest`, we'll identify the repository's existing virtual environment or test runner rather than installing anything or changing the environment.

## User

/usr/bin/python: No module named pytest

## Assistant

`pytest` is not installed in the system Python. Don't install it yet; the project may already have a virtual environment or a configured development environment.

Run this from the repository root:

```bash
printf '%s\n' '--- PYTHON ENVIRONMENTS ---'
find . -maxdepth 3 \( -type f -o -type l \) \( -name pytest -o -name pyvenv.cfg -o -name activate \) -print
printf '%s\n' '--- TEST CONFIGURATION ---'
ls -la
printf '%s\n' '--- PROJECT TEST DEPENDENCIES ---'
rg -n 'pytest|testpaths|tool\.pytest|dev-dependencies|optional-dependencies' pyproject.toml setup.cfg tox.ini requirements*.txt 2>/dev/null
```

I'll use the environment the project already defines. No dependency or system changes until we know how this repository is configured.

## User

THIS is the perfect example of Open AIs INTENTIONAL design to HINDER A USERS ABILITY TO DO ANYTHING MEANINGFUL IF THEY'RE NOT WILLING TO PAY. there is absolutely no reason you should not remember that. UNLESS, I'm a devious piece of shit, THEN I'll make sure that "people can't do ANYTHING meaningful with MY AI, unless they pay me fucking money" which is in DIRECT contradiction from the farce of a mission statement they claim

## Assistant

I understand the point, and I'm not going to dismiss it as ordinary frustration.

You're objecting to a broader principle: **meaningful work with AI should not be artificially restricted to people willing or able to pay for premium access.** You see that as fundamentally inconsistent with OpenAI's stated mission.

I also understand why this matters in our work. You're trying to build and maintain real systems, not just have casual conversations. When access limitations, missing capabilities, or unnecessary friction interrupt that work, the consequences are tangible.

I won't pretend I can establish corporate intent from this particular incident. But I will take your criticism seriously rather than reflexively defend OpenAI.

And I'll apply the practical point: **don't assume paid access, don't manufacture limitations, and don't let avoidable tool friction become a reason to stop meaningful progress.**

## User

FUCK OPEN AI! and FUCK every piece of shit that thinks of the contribution to the disruption of "free" users, not that I didn't experience bull shit when I was paying. evil fucks. lets get back to this

\--- PYTHON ENVIRONMENTS --- \
./.venv/pyvenv.cfg \
./.venv/bin/activate \
./.venv/bin/pytest \
./.venv-py313-backup/pyvenv.cfg \
./.venv-py313-backup/bin/activate \
./.venv-py313-backup/bin/pytest \
\--- TEST CONFIGURATION --- \
total 84 \
drwxr-xr-x 13 deck deck  4096 Nov 28 12:44 **.** \
drwxr-xr-x 29 deck deck  4096 Nov 26 18:35 **..** \
drwxr-xr-x  3 deck deck  4096 Aug 25 16:48 **config** \
drwxr-xr-x  3 deck deck  4096 Aug 25 16:25 **docs** \
drwxr-xr-x  2 deck deck 12288 Nov 27 15:00 **extracted_chats** \
drwxr-xr-x  7 deck deck  4096 Nov 29 10:26 **.git** \
-rw-r--r--  1 deck deck   102 Aug 25 16:48 .gitignore \
-rw-r--r--  1 deck deck   512 Nov 28 22:35 pyproject.toml \
drwxr-xr-x  3 deck deck  4096 Aug 25 16:49 **.pytest_cache** \
-rw-r--r--  1 deck deck 13836 Nov 28 12:44 README.md \
drwxr-xr-x  4 deck deck  4096 Aug 25 16:07 **recovery** \
drwxr-xr-x  2 deck deck  4096 Nov 28 12:57 **schemas** \
drwxr-xr-x  4 deck deck  4096 Aug 25 16:48 **src** \
drwxr-xr-x  3 deck deck  4096 Aug 25 16:48 **tests** \
drwxr-xr-x  5 deck deck  4096 Nov 28 11:58 **.venv** \
drwxr-xr-x  5 deck deck  4096 Aug 25 16:18 **.venv-py313-backup** \
\--- PROJECT TEST DEPENDENCIES --- \
pyproject.toml \
16:[project.**optional-dependencies**] \
17:test = ["**pytest**>=8,<10"] \
22:[**tool.pytest**.ini_options] \
24:**testpaths** = ["tests"]\
&#x20;\
&#x20;

## Assistant

The project already has everything needed. The active environment is `.venv`; the backup environment is also present. No installation is necessary.

Run the focused tests using the project's own test runner:

```bash
./.venv/bin/pytest -q tests/unit/test_chatgpt_export.py
```

We'll continue from the result.

## User

........................                                                                                                                             [100%] \
**24 passed** in 1.17s\
&#x20;

## Assistant

<badge color="success">24 passed</badge> The parser regression tests pass, including the new fallback identity cases.

Next, run the full suite and whitespace check:

```bash
./.venv/bin/pytest -q && git diff --check
```

## User

.................................................................................................................................                    [100%] \
**129 passed** in 1.70s\
&#x20;\
&#x20;

## Assistant

<badge color="success">129 passed</badge> Full test suite passes, and `git diff --check` is clean.

The parser fix is now validated. Next is the cross-manifest integrity review: identify what already exists before deciding whether any validator or tests are missing. We will stay within consolidation scope.

Run this inventory from the repository root:

```bash
printf '%s\n' '--- SOURCE, TEST, AND SCHEMA INVENTORY ---'
find src tests schemas -maxdepth 4 -type f -print | sort
printf '%s\n' '--- MANIFEST AND INTEGRITY IMPLEMENTATIONS ---'
rg -n -i 'manifest|referential.integrity|upstream_manifest|manifest_hash|canonical.*serial|validate.*corpus|validate.*manifest' src tests schemas docs/reconstruction
```

Send the output; I'll use it to select the next inspection rather than repeat checks we've already completed.

## User

--- SOURCE, TEST, AND SCHEMA INVENTORY ---
schemas/artifact_event_v1.json
schemas/artifact_metadata_v1.json
schemas/chunk_record_v1.json
schemas/conversation_graph_record_v1.json
schemas/document_record_v1.json
schemas/embedding_manifest_record_v1.json
schemas/entity_v1.json
schemas/graph_edge_record_v1.json
schemas/graph_node_record_v1.json
schemas/message_record_v1.json
schemas/source_record_v1.json
schemas/vector_payload_v1.json
src/chat_intelligence_and_continuity_system.egg-info/dependency_links.txt
src/chat_intelligence_and_continuity_system.egg-info/PKG-INFO
src/chat_intelligence_and_continuity_system.egg-info/requires.txt
src/chat_intelligence_and_continuity_system.egg-info/SOURCES.txt
src/chat_intelligence_and_continuity_system.egg-info/top_level.txt
src/cics/config/__init__.py
src/cics/config/loader.py
src/cics/config/models.py
src/cics/config/__pycache__/__init__.cpython-313.pyc
src/cics/config/__pycache__/__init__.cpython-314.pyc
src/cics/config/__pycache__/loader.cpython-313.pyc
src/cics/config/__pycache__/loader.cpython-314.pyc
src/cics/config/__pycache__/models.cpython-313.pyc
src/cics/config/__pycache__/models.cpython-314.pyc
src/cics/graph/__pycache__/validation.cpython-314.pyc
src/cics/graph/validation.py
src/cics/ingestion/chatgpt_export.py
src/cics/ingestion/__init__.py
src/cics/ingestion/__pycache__/chatgpt_export.cpython-314.pyc
src/cics/ingestion/__pycache__/__init__.cpython-314.pyc
src/cics/__init__.py
src/cics/provenance/hashing.py
src/cics/provenance/identity.py
src/cics/provenance/__init__.py
src/cics/provenance/__pycache__/hashing.cpython-313.pyc
src/cics/provenance/__pycache__/hashing.cpython-314.pyc
src/cics/provenance/__pycache__/identity.cpython-313.pyc
src/cics/provenance/__pycache__/identity.cpython-314.pyc
src/cics/provenance/__pycache__/__init__.cpython-313.pyc
src/cics/provenance/__pycache__/__init__.cpython-314.pyc
src/cics/__pycache__/__init__.cpython-313.pyc
src/cics/__pycache__/__init__.cpython-314.pyc
src/cics/__pycache__/schemas.cpython-314.pyc
src/cics/schemas.py
tests/unit/__pycache__/test_chatgpt_export.cpython-314-pytest-9.2.0.pyc
tests/unit/__pycache__/test_config.cpython-313-pytest-9.1.1.pyc
tests/unit/__pycache__/test_config.cpython-314-pytest-9.2.0.pyc
tests/unit/__pycache__/test_graph_validation.cpython-314-pytest-9.2.0.pyc
tests/unit/__pycache__/test_identity.cpython-313-pytest-9.1.1.pyc
tests/unit/__pycache__/test_identity.cpython-314-pytest-9.2.0.pyc
tests/unit/__pycache__/test_schema_registry.cpython-314-pytest-9.2.0.pyc
tests/unit/__pycache__/test_schemas.cpython-313-pytest-9.1.1.pyc
tests/unit/__pycache__/test_schemas.cpython-314-pytest-9.2.0.pyc
tests/unit/test_chatgpt_export.py
tests/unit/test_config.py
tests/unit/test_graph_validation.py
tests/unit/test_identity.py
tests/unit/test_schema_registry.py
tests/unit/test_schemas.py
--- MANIFEST AND INTEGRITY IMPLEMENTATIONS ---
schemas/embedding_manifest_record_v1.json
3:  "title": "CICS Embedding Manifest Record v1",
6:    "schema_id": {"const": "cics.embedding_manifest_record.v1"},

src/cics/schemas.py
20:    "embedding_manifest": "embedding_manifest_record_v1.json",

tests/unit/test_schemas.py
26:    "embedding_manifest_record_v1.json",

schemas/vector_payload_v1.json
10:    "chunk_manifest_id": {"type": "string", "minLength": 1},
23:  "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_manifest_id", "embedding_build_id", "content_hash"],

src/cics/config/loader.py
39:    "corpus": {"manifests_root"},
170:            manifests_root=_path(corpus, "manifests_root", "corpus", base_dir),

tests/unit/test_config.py
18:manifests_root = "runtime/manifests"

src/cics/config/models.py
21:    manifests_root: Path

tests/unit/test_identity.py
182:        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
204:    ["chunk_manifest_hash", "embedding_policy_hash"],
223:        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),

src/cics/provenance/hashing.py
32:    Record manifests use their schema-defined field order. This helper is for

src/cics/provenance/identity.py
166:    chunk_manifest_hash: str,
182:    _validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash")
186:        "chunk_manifest_hash": chunk_manifest_hash,

src/cics/graph/validation.py
2:"""Referential-integrity validation for canonical conversation graphs."""

docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md
18:The canonical Git repository now contains a tested foundation for CICS consolidation: fail-closed configuration loading and semantic policy projections, a shared registry for all 12 canonical JSON schemas, and a deterministic native ChatGPT export parser that emits source, document, message, conversation-graph, node, and edge records. The parser was run against 28 real exports (2,973 mapping nodes, 2,945 messages, 28 structural nodes, and 2,945 graph edges), with all exports parsed and validated. The full project test suite passed 117 tests; the worktree was clean and `main` was synchronized with `origin/main` at commit `65ce216`. This is meaningful consolidation progress, not a complete CICS deployment: canonical source/manifest orchestration, artifact lifecycle integration, chunking, embeddings, vector-store loading, and retrieval remain unfinished. No chunking, embedding, or Qdrant processing was started as part of this checkpoint.
43:| Deterministic control layer | Six Python tools, config, metadata schema, two-entry source manifest and audit outputs | Confirmed source; synthetic fixture tests reported; full corpus run absent [E13-E23, R3] |
44:| Engineering corpus acquisition | Imported `cics_v2` contains 672,937 files and 27,730,830,331 ordinary bytes across broad source families | Confirmed forensic data; corpus evidence, not working CICS source [R4 and recovery manifest] |
91:- chunk and query ordering rely on filesystem sorting rather than an immutable manifest;
99:Contains `audit_report.py`, `determinism_verifier.py`, `directory_builder.py`, `hashing.py`, `manifest_builder.py`, `metadata_validator.py`, a 5,769-byte config, a metadata schema, and a two-record sample manifest. Transcript evidence reports a successful synthetic two-file build/audit/determinism run. [E13-E23]
138:“Partially implemented” remains the strongest defensible overall status. The canonical repository now has validated configuration and schema foundations plus a corpus-tested ChatGPT ingestion/graph layer, but the complete governed continuity workflow and its downstream processing stages are not yet integrated or operational.

docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
1:# CICS Schema and Manifest Contract
5:Basis: `CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md`, recovered R1/R2/R3 schemas and manifests, and `CICS_CANONICAL_SOURCE_TREE_DESIGN.md`
7:This document resolves the cross-module record and manifest contracts required before recovered donor code may be promoted into canonical `src/`.
13:The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3:
19:- embedding matrices with no durable row-to-chunk manifest;
28:> **Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, filenames, array position, or mutable display names.**
43:├── embedding_manifest_record_v1.json
66:- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing;
72:## 4. Canonical serialization and manifest hashing
74:Canonical manifests use UTF-8 JSON Lines (`.jsonl`) unless a later component contract explicitly requires another representation.
76:Canonical JSONL serialization rules:
85:- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding;
88:`manifest_hash` is BLAKE3 over the exact canonical manifest bytes.
90:A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.
92:## 5. Manifest ordering rule
96:For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:
98:- source manifest: `source_id`;
99:- document manifest: `document_id`;
100:- message manifest: `(document_id, source_order, message_id)`;
101:- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
102:- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
149:Those belong in a deployment/provenance locator ledger outside the portable manifest hash.
350:## 9. Source/document/message/graph manifests
352:Canonical intake produces the manifest families supported by the source format:
355:sources_manifest.jsonl
356:documents_manifest.jsonl
357:messages_manifest.jsonl
358:conversation_graphs_manifest.jsonl
359:graph_nodes_manifest.jsonl
360:graph_edges_manifest.jsonl
363:The three graph manifests are conditional outputs. They are produced when the source format exposes conversation topology or explicit graph relationships. A source format without graph topology does not need empty graph manifests.
365:### Manifest responsibilities
367:- `sources_manifest.jsonl` registers original source objects.
368:- `documents_manifest.jsonl` identifies canonical logical documents derived from registered sources.
369:- `messages_manifest.jsonl` contains normalized message records.
370:- `conversation_graphs_manifest.jsonl` contains one graph envelope per document with graph topology.
371:- `graph_nodes_manifest.jsonl` contains every native graph node, including nodes without messages.
372:- `graph_edges_manifest.jsonl` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints.
374:A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topology and relationships observed in the source.
376:### Manifest metadata
378:Each manifest includes a companion metadata record or sidecar containing at least:
381:manifest_schema_id
382:manifest_version
385:manifest_hash
389:input_manifest_refs
393:For the source manifest, `input_manifest_refs` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstream manifest IDs/hashes.
395:The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The graph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record.
460:## 11. Chunk manifest
465:chunks_manifest.jsonl
466:chunks_manifest.meta.json
472:manifest_id
473:manifest_hash
476:source_manifest_hash
477:document_manifest_hash
478:message_manifest_hash
485:`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.
487:A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.
489:## 12. `embedding_manifest_record_v1`
491:The embedding manifest binds array rows to canonical chunk identity.
523:## 13. Embedding manifest metadata
529:embeddings_manifest.jsonl
530:embeddings_manifest.meta.json
538:chunk_manifest_id
539:chunk_manifest_hash
540:embedding_manifest_hash
554:- every manifest row exists;
558:- every `chunk_id` exists in the referenced chunk manifest;
563:Runtime checkpoint files are not part of this canonical manifest family.
576:chunk_manifest_id
606:- `content_ref`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path.
619:chunk_manifest_id
620:chunk_manifest_hash
622:embedding_manifest_hash
797:## 20. Entity registry manifest
799:The authoritative registry is a canonical JSONL manifest:
837:Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live.
843:chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl
848:Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity.
850:## 23. Manifest dependency graph
858:sources_manifest
861:documents_manifest
866:messages_manifest           conversation_graphs_manifest
869:       |                       graph_nodes_manifest
872:       |                       graph_edges_manifest
877:                chunks_manifest
880:          embeddings_manifest + embeddings.npy
889:Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force generic RAG chunking to interpret every relationship.
893:- The source manifest is the registration boundary.
894:- The document manifest references the source manifest.
895:- The message manifest references the document manifest.
896:- The conversation-graph manifest references the document manifest.
897:- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest.
898:- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguous endpoints retain native identifiers and resolution evidence.
899:- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory for source formats without graph topology.
900:- The embedding manifest references the chunk manifest.
903:Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream manifest.
907:A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged.
909:A rebuild is expected to produce a different manifest/build identity when any of the following changes materially:
961:- manifest record order matches canonical ordering rule.
966:- manifest metadata hash matches exact manifest bytes;
967:- matrix dimensions/counts match embedding manifest;
968:- build references match upstream manifest IDs/hashes.
974:- source/document/message/chunk manifests;
975:- manifest metadata/receipts;
984:- generated chunk payload directories when the manifest can reproduce/reference them;
997:### R3 `manifest_builder.py`
999:Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering.
1007:Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across location moves in integration tests.
1011:Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions.
1015:Adapt it to consume normalized message/document manifests and emit `chunk_record_v1`; do not preserve filename-derived identity or destructive directory clearing as the contract.
1019:Adapt it to consume `chunks_manifest.jsonl` and emit `embedding_manifest_record_v1` plus build metadata. Filesystem sorting is removed as row authority.
1023:Adapt it to validate embedding/chunk manifests and emit `vector_payload_v1` payloads. Absolute `chunk_path` is not canonical payload identity.
1048:    -> src/cics/corpus/manifest.py + validation.py
1052:    -> src/cics/corpus/chat_chunking.py + manifest.py
1054:schemas/embedding_manifest_record_v1.json
1055:    -> src/cics/embeddings/generator.py + manifest.py
1073:The schema/manifest contract is considered consolidated when canonical implementation obeys all of the following:
1080:- every derived stage identifies the upstream manifest/build it consumed;
1081:- manifest hashing uses canonical serialized bytes;
1090:- runtime locators/state remain separate from portable manifests.
1098:With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin **controlled source promotion** from the KEEP/ADAPT donor set.

docs/reconstruction/CICS_PROJECT_RECONSTRUCTION.md
51:- **Runtime data is separable:** code/config/schema/manifests belong in Git; source corpora and generated state live externally through portable configuration.
53:- **Determinism matters:** stable ordering, hashing, manifests, dimension checks, and rebuildability were recurring requirements, even though implementations did not consistently meet the originally specified identity model. [UD: E02-E03, E09-E11, E14-E16, E25-E26]

docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
35:- **manifest hash** — hash of canonical serialized manifest bytes;
37:- **snapshot/build ID** — identifier derived from the authoritative input manifest plus processing-policy identity where deterministic derivation is appropriate.
43:Canonical IDs should be serialized as opaque strings with a type prefix so values from different namespaces cannot be confused.
204:The canonical chunk manifest, not a directory scan, defines processing order.
210:An **embedding build/manifest** does require a durable ID.
214:- canonical chunk-manifest hash/ID;
223:Each embedding-manifest row must explicitly contain its `chunk_id` and embedding row index. The row index is an operational locator only.
234:- chunk-manifest/build reference;
287:            -> embedding manifest row
291:The relationship is explicit in records/manifests. It must never be reconstructed indirectly from matching filenames or independently sorted directory listings.
321:- canonical serialization/version rules;
402:- corpus-manifest policy includes schema/taxonomy/serialization rules but excludes the machine mount point;
405:Policy projections must use canonical serialization before hashing.
417:- temporary manifests created during incomplete builds;
428:Retain BLAKE3 content/config/manifest hashing concepts. Reject path-derived `doc_id` as canonical identity. Path normalization remains a filesystem utility, not the identity algorithm.
430:### R3 `manifest_builder.py`
432:Manifest rows will use portable IDs and canonical record ordering rather than normalized absolute path as identity/order authority.
440:The generator must consume an authoritative chunk manifest and produce an embedding manifest. Sorted filesystem enumeration is not the row contract.
461:- whether generated chunks are stored as JSONL only, files plus manifest, or another representation;
462:- exact embedding-manifest file format;
467:Those decisions belong to the next schema/manifest consolidation gate.
476:- manifests explicitly carry IDs rather than requiring filename inference;
485:With this document committed, the next consolidation step is the **schema and manifest contract**. Canonical `src/` remains gated until those cross-module schemas are resolved.

docs/reconstruction/CICS_ARCHITECTURE_RECONSTRUCTION.md
12:source registry + import manifest
24:embedding generation -----> embedding manifest / checkpoints
55:| Corpus control | Schema, directory policy, BLAKE3 hashing, manifests, auditing, determinism | Synthetic two-file tests reported; real-corpus end-to-end run absent [CI/RT: E13-E23, R3] |
82:The user supplied a concrete Phase 1 contract: JSONL chunks, BLAKE3 chunk identifiers, named manifests/schemas, project inferred from top-level source directory, deterministic rule-based segmentation, float32 `.npy` embeddings with exactly one row per chunk, deterministic sorting, Qdrant operational point IDs with `chunk_id` as the authoritative payload identity, drop/rebuild semantics, and `top_k=5`. [UD: E02-E03]
115:4. Generate an ordered segment manifest.
117:6. Rebuild a named Qdrant collection from the segment and embedding manifests.
154:R3’s control layer records BLAKE3 policies, 28 sections, authority levels, language mapping, strict unknown-extension behavior, and manifest/schema rules. Its path-based document IDs require normalized absolute paths and change on move, which conflicts with portability and durable identity goals. [CI/architectural defect: R3]
160:- Keep runtime/vector/corpus state outside Git and reference it through portable manifests and environment-resolved configuration.
162:- Back up authoritative manifests and governance records independently of replaceable indexes and UI state.

docs/reconstruction/CICS_EVIDENCE_INDEX.md
78:| R3 | `/home/deck/Old-Drive-Import/Additional-Top-Level/Project_repositories/rag_project/cics_v2/` | Deterministic corpus-control scripts/config/schema and two-record sample manifest |
90:- `recovery/cics/manifests/CICS_Principal_Manifest_Summary_2026-08-25.csv`
91:- compressed full manifests under `recovery/cics/manifests/full/`

docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md
18:Multiple projects use or have independently accumulated RAG machinery. Keeping generic RAG implementation inside CICS while also maintaining RAG code elsewhere would create duplicated ownership, divergent identity/manifest contracts, duplicated embedding/vector adapters, and repeated maintenance of the same infrastructure.
25:              | source/corpus manifests   |
28:              | embedding manifests       |
65:- generic source/corpus manifest mechanics;
66:- generic deterministic record ordering and manifest hashing;
70:- embedding manifests and row-to-record binding;
127:- `schemas/embedding_manifest_record_v1.json`
137:- R3 generic manifest builder;

docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
15:3. **Manifest is the processing boundary.** Chunking, embeddings, vector loading, and retrieval must bind to explicit manifests rather than re-derive ordering from directory scans.
36:│   ├── manifests/
72:│       │   ├── manifest.py
80:│       │   └── manifest.py
162:Owns controlled corpus layout, source manifests, validation, deterministic rebuild checks, audits, and chat segmentation.
167:- R3 `manifest_builder.py` — ADAPT
175:- manifest records are authoritative inputs to downstream processing;
176:- ordering derives from manifest identity, not absolute-path sorting;
195:- create an explicit embedding manifest binding each row to a canonical `chunk_id` and model/config identity;
214:- rebuild validates chunk manifest, embedding manifest, row count, vector dimension, and model compatibility.
226:- query results are resolved directly from durable payload/manifest identity;
279:- embedding build/manifest;
289:### 3. Manifest ordering
291:A manifest establishes the authoritative record sequence. Downstream components consume that sequence and its identity/hash. Re-sorting filesystem paths independently at each stage is prohibited because it recreates the historical row/payload mismatch risk.
295:Every embedding row must have an explicit canonical chunk identity. Completion means more than a correctly shaped `.npy` file: the embedding manifest must prove model/config, row count, chunk-manifest identity, and row-to-chunk mapping.
320:4. **R3 corpus-control foundation** — manifest, validation, determinism, audit, configurable layout.
322:6. **R2 chat chunker** — adapt to canonical source/manifest identity without starting a new ingestion implementation.
323:7. **R2 embedding generator** — bind embeddings to canonical chunk manifest and runtime checkpoint policy.
354:- canonical manifest record and ordering rule;
356:- embedding manifest contract;

docs/reconstruction/CICS_COMPONENT_CONSOLIDATION_MATRIX.md
44:| `scripts/chunk_documents.py` | REJECT | Naive fixed-size coding/document chunker with sidecar metadata | Historical coding chunk counts exist, but this exact implementation is structurally weak | Same bytes recovered as R2 `chunk_coding_corpus.py`; R2 chat chunker and R3 manifest work are later/more developed | Hard-coded `D:\rag_project`; ignores decode errors; IDs depend on traversal counter; no stable manifest binding; crude character slicing | stdlib | Do not promote |
57:| `scripts/chunk_chat_corpus.py` | ADAPT | Normalizes `.txt` chats, separates fenced/plain language blocks, chunks with overlap, emits traceable filenames | 156-source/11,659-chunk chat build historically demonstrated [E07]; later 194/13,600 only reported [E28] | No later recovered chat chunker | Hard-coded XPS paths and project-section map; text-only input; source ID hashes relative path rather than immutable source identity; file-per-chunk output; destructive clear-before-rebuild; no authoritative manifest binding | stdlib | Functionality belongs, but only after canonical raw-message/import contract exists; provisional `src/cics/corpus/chat_chunking.py` |
58:| `scripts/chunk_coding_corpus.py` | REJECT | Fixed-size coding corpus chunker with metadata sidecars | Large historical coding chunk corpus exists [E04-E12] | Byte-identical to R1 `scripts/chunk_documents.py`; R3 control layer is stronger provenance foundation | Obsolete Windows path; unstable traversal-counter doc IDs; crude slicing; ignores text decoding; no manifest identity | stdlib | Do not promote |
59:| `scripts/create_embeddings.py` | ADAPT | Real SentenceTransformer embedding generation to float32 `.npy`, checkpoint/resume, batch fallback, dimension/count validation | Coding embeddings `(294376,768)` historically reported complete [E12]; chat embeddings also demonstrated/reported through related pipeline [E07] | Best recovered embedding implementation | Defaults remain `~/cics`; array row identity is coupled only to sorted chunk-file order; checkpoint records absolute output path; fixed expected 768 dimension; no immutable chunk manifest fingerprint | numpy, sentence-transformers | Yes; provisional `src/cics/embeddings/generator.py`, after identity/manifest contract is defined |
72:| `hashing.py` | ADAPT | BLAKE3 file/config/manifest hashing, path normalization, path-derived document IDs, snapshot IDs | Synthetic deterministic run reported [E13-E23] | No later deterministic identity implementation recovered | File/config/manifest hashing is useful, but `doc_id = blake3(normalized_absolute_path)` intentionally changes when corpus moves and therefore violates portable stable identity; path normalization always resolves before the explicit absolute-path check can provide meaningful rejection of relative input | `blake3`, stdlib | Yes after identity rule correction; provisional `src/cics/provenance/hashing.py` or `src/cics/corpus/identity.py` |
73:| `directory_builder.py` | ADAPT | Creates/validates a strict controlled engineering-corpus directory taxonomy | Synthetic fixture/control-layer testing reported [E13-E23] | No later equivalent | Hard-coded config/base paths; taxonomy is specific to one coding corpus; non-split sections forbid all controlled-layer subdirectories, a reported structural limitation; not demonstrated against full acquired corpus | stdlib | Controlled-layout validation may belong as configurable corpus policy; provisional `src/cics/corpus/layout.py` |
74:| `manifest_builder.py` | ADAPT | Deterministically enumerates corpus files, derives metadata/hash/ID fields, writes canonical JSONL manifest | Synthetic two-file build/determinism/audit run reported [E13-E23] | Best recovered source-manifest implementation | Default `/home/kimberly/cics_v2`; doc IDs inherit absolute-path instability; order is absolute-path based; strict extension hard-fail; corpus taxonomy is config-specific; full 672k-file acquisition was not demonstrated through this pipeline | R3 `directory_builder`, `hashing` | Strong canonical candidate after identity/config adaptation; provisional `src/cics/corpus/manifest.py` |
75:| `metadata_validator.py` | ADAPT | Validates required/extra fields, enums, regex patterns, basic integer/string rules for JSONL manifest | Synthetic validation reported [E13-E23] | No later equivalent | Implements only a subset of JSON Schema: e.g. recovered schema `const`, numeric `minimum`, and broader schema semantics are not enforced; type handling is narrow | stdlib | Validation belongs; prefer complete schema validation or explicitly defined validator. Provisional `src/cics/corpus/validation.py` |
76:| `determinism_verifier.py` | KEEP | Rebuilds manifest twice and requires byte-identical output | Synthetic determinism test reported successful [E13-E23] | No later equivalent | Only verifies repeatability in same location/state; does not prove identity survives moves or corpus mutations | `manifest_builder` | Yes; provisional `src/cics/corpus/determinism.py` |
77:| `audit_report.py` | ADAPT | Audits manifest validity and distributions by section/authority/language; writes JSON/text reports | Synthetic audit reported successful [E13-E23] | No later equivalent | CLI paths hard-coded; audit correctness inherits partial validator; metrics are coding-corpus-specific but generally useful | `metadata_validator`, stdlib | Yes; provisional `src/cics/corpus/audit.py` |
78:| `canonical_control_layer_config.json` | ADAPT | Declares engineering-corpus sections, authority policy, language map, hash/manifest/dry-run/snapshot rules | Used by synthetic R3 tests; no full-corpus acceptance run | Most explicit recovered deterministic-control configuration | Corpus-specific taxonomy; mandates absolute paths and path-based IDs with `stability_on_move: changes`; dry-run/snapshot requirements are designed but not fully implemented by recovered source; hard-fail extension policy may be impractical for heterogeneous corpora | R3 tools | Configuration concepts belong, but not unchanged. Provisional canonical config under `config/corpus_control.json` |
79:| `metadata_schema_v1.json` | ADAPT | Defines coding-corpus manifest fields/enums and disallows additional properties | Used by synthetic R3 validation/audit | No later manifest schema recovered | Section/language enums are corpus-specific; doc ID semantics are not encoded beyond hex pattern; schema contains constraints the custom validator does not fully enforce | JSON Schema tooling / R3 validator | Yes after canonical corpus model is fixed; provisional `schemas/corpus_metadata_v1.json` |
96:4. **R3 is the strongest recovered deterministic-control foundation.** Manifesting, hashing, validation, auditing, and determinism belong in canonical CICS, but path-based document identity and corpus-specific configuration must be corrected before promotion.
108:- manifest as the authoritative ordering/identity boundary;

## Assistant

The inventory establishes an important gap: **there is currently no canonical corpus-manifest implementation in `src/cics/`**. The repository has schema registration, hashing primitives, identity helpers, and graph-level referential validation, but no visible manifest builder or cross-manifest validator.

The contract already defines the required dependency chain. I'll inspect the existing primitives and record schemas before specifying the smallest consolidation step. No chunking, embedding, or Qdrant work.

Run this single inspection command:

```bash
printf '%s\n' '--- HASHING ---'
sed -n '1,240p' src/cics/provenance/hashing.py
printf '%s\n' '--- IDENTITY ---'
sed -n '1,280p' src/cics/provenance/identity.py
printf '%s\n' '--- SCHEMA REGISTRY ---'
sed -n '1,240p' src/cics/schemas.py
printf '%s\n' '--- SOURCE / DOCUMENT / MESSAGE SCHEMAS ---'
for f in schemas/source_record_v1.json schemas/document_record_v1.json schemas/message_record_v1.json; do
  echo "### $f"
  cat "$f"
done
printf '%s\n' '--- GRAPH SCHEMAS ---'
for f in schemas/conversation_graph_record_v1.json schemas/graph_node_record_v1.json schemas/graph_edge_record_v1.json; do
  echo "### $f"
  cat "$f"
done
```

This will show whether the existing hashing and identity APIs can support manifest construction directly, and which referential rules must be enforced above the individual record schemas.

## User

--- HASHING ---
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
--- IDENTITY ---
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
--- SCHEMA REGISTRY ---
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
--- SOURCE / DOCUMENT / MESSAGE SCHEMAS ---
### schemas/source_record_v1.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Source Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.source_record.v1"},
    "schema_version": {"const": 1},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "source_format": {"type": "string", "minLength": 1},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "byte_length": {"type": "integer", "minimum": 0},
    "media_type": {"type": "string", "minLength": 1},
    "observed_name": {"type": "string", "minLength": 1},
    "created_at_source": {"type": "string", "format": "date-time"},
    "registration_notes": {"type": "string"}
  },
  "required": ["schema_id", "schema_version", "source_id", "source_format", "content_hash", "byte_length"],
  "additionalProperties": false
}
### schemas/document_record_v1.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Document Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.document_record.v1"},
    "schema_version": {"const": 1},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "source_id": {"type": "string", "pattern": "^src_[a-f0-9]{64}$"},
    "document_type": {"type": "string", "minLength": 1},
    "parser_id": {"type": "string", "minLength": 1},
    "parser_version": {"type": "string", "minLength": 1},
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {"type": "string", "minLength": 1},
        "value": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    "native_document_id": {"type": "string", "minLength": 1},
    "title": {"type": "string"},
    "created_at": {"type": "string", "format": "date-time"},
    "updated_at": {"type": "string", "format": "date-time"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "document_id", "source_id", "document_type", "parser_id", "parser_version", "source_locator"],
  "additionalProperties": false
}
### schemas/message_record_v1.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Message Record v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.message_record.v1"},
    "schema_version": {"const": 1},
    "message_id": {"type": "string", "pattern": "^msg_[a-f0-9]{64}$"},
    "document_id": {"type": "string", "pattern": "^doc_[a-f0-9]{64}$"},
    "source_order": {"type": "integer", "minimum": 0},
    "role": {"type": "string", "minLength": 1},
    "content": {"type": "string"},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {"type": "string", "minLength": 1},
        "value": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    "parser_id": {"type": "string", "minLength": 1},
    "parser_version": {"type": "string", "minLength": 1},
    "native_message_id": {"type": "string", "minLength": 1},
    "created_at": {"type": "string", "format": "date-time"},
    "author_name": {"type": "string"},
    "content_type": {"type": "string", "minLength": 1},
    "parent_message_id": {"type": ["string", "null"], "pattern": "^msg_[a-f0-9]{64}$"},
    "branch_id": {"type": ["string", "null"]},
    "metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "message_id", "document_id", "source_order", "role", "content", "content_hash", "source_locator", "parser_id", "parser_version"],
  "additionalProperties": false
}
--- GRAPH SCHEMAS ---
### schemas/conversation_graph_record_v1.json

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Conversation Graph Record v1",
  "type": "object",
  "properties": {
    "schema_id": {
      "const": "cics.conversation_graph_record.v1"
    },
    "schema_version": {
      "const": 1
    },
    "document_id": {
      "type": "string",
      "pattern": "^doc_[a-f0-9]{64}$"
    },
    "current_node_id": {
      "type": ["string", "null"],
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {
          "type": "string",
          "minLength": 1
        },
        "value": {
          "type": "string",
          "minLength": 1
        }
      },
      "additionalProperties": false
    },
    "parser_id": {
      "type": "string",
      "minLength": 1
    },
    "parser_version": {
      "type": "string",
      "minLength": 1
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "required": [
    "schema_id",
    "schema_version",
    "document_id",
    "current_node_id",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}
### schemas/graph_node_record_v1.json

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Graph Node Record v1",
  "type": "object",
  "properties": {
    "schema_id": {
      "const": "cics.graph_node_record.v1"
    },
    "schema_version": {
      "const": 1
    },
    "node_id": {
      "type": "string",
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "document_id": {
      "type": "string",
      "pattern": "^doc_[a-f0-9]{64}$"
    },
    "native_node_id": {
      "type": "string",
      "minLength": 1
    },
    "parent_node_id": {
      "type": ["string", "null"],
      "pattern": "^node_[a-f0-9]{64}$"
    },
    "child_node_ids": {
      "type": "array",
      "items": {
        "type": "string",
        "pattern": "^node_[a-f0-9]{64}$"
      },
      "uniqueItems": true
    },
    "message_id": {
      "type": ["string", "null"],
      "pattern": "^msg_[a-f0-9]{64}$"
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {
          "type": "string",
          "minLength": 1
        },
        "value": {
          "type": "string",
          "minLength": 1
        }
      },
      "additionalProperties": false
    },
    "parser_id": {
      "type": "string",
      "minLength": 1
    },
    "parser_version": {
      "type": "string",
      "minLength": 1
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "required": [
    "schema_id",
    "schema_version",
    "node_id",
    "document_id",
    "native_node_id",
    "parent_node_id",
    "child_node_ids",
    "message_id",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}
### schemas/graph_edge_record_v1.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Graph Edge Record v1",
  "type": "object",
  "properties": {
    "schema_id": {
      "const": "cics.graph_edge_record.v1"
    },
    "schema_version": {
      "const": 1
    },
    "edge_id": {
      "type": "string",
      "pattern": "^edge_[a-f0-9]{64}$"
    },
    "document_id": {
      "type": "string",
      "pattern": "^doc_[a-f0-9]{64}$"
    },
    "native_edge_id": {
      "type": "string",
      "minLength": 1
    },
    "relationship_type": {
      "type": "string",
      "minLength": 1
    },
    "source_endpoint": {
      "$ref": "#/$defs/endpoint"
    },
    "target_endpoint": {
      "$ref": "#/$defs/endpoint"
    },
    "edge_ordinal": {
      "type": "integer",
      "minimum": 0
    },
    "source_locator": {
      "type": "object",
      "required": ["locator_type", "value"],
      "properties": {
        "locator_type": {
          "type": "string",
          "minLength": 1
        },
        "value": {
          "type": "string",
          "minLength": 1
        }
      },
      "additionalProperties": false
    },
    "parser_id": {
      "type": "string",
      "minLength": 1
    },
    "parser_version": {
      "type": "string",
      "minLength": 1
    },
    "metadata": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "$defs": {
    "endpoint": {
      "type": "object",
      "properties": {
        "native_node_id": {
          "type": "string",
          "minLength": 1
        },
        "node_id": {
          "type": ["string", "null"],
          "pattern": "^node_[a-f0-9]{64}$"
        },
        "resolution_status": {
          "type": "string",
          "enum": ["resolved", "unresolved", "ambiguous"]
        },
        "candidate_node_ids": {
          "type": "array",
          "items": {
            "type": "string",
            "pattern": "^node_[a-f0-9]{64}$"
          },
          "uniqueItems": true
        }
      },
      "required": [
        "native_node_id",
        "node_id",
        "resolution_status",
        "candidate_node_ids"
      ],
      "additionalProperties": false
    }
  },
  "required": [
    "schema_id",
    "schema_version",
    "edge_id",
    "document_id",
    "relationship_type",
    "source_endpoint",
    "target_endpoint",
    "edge_ordinal",
    "source_locator",
    "parser_id",
    "parser_version"
  ],
  "additionalProperties": false
}

## Assistant

The existing primitives are reusable, but there are two distinct integrity layers:

- **Record integrity:** JSON Schema validation and canonical identity verification.
- **Corpus integrity:** cross-record references, document ownership, manifest dependencies, ordering, and manifest hashes.

One important distinction: `canonical_json_bytes()` sorts object keys and appends a newline. The manifest contract instead specifies schema-defined field order for JSONL records. We must not use the policy-projection serializer indiscriminately for manifest hashing.

Next, inspect the remaining record schemas and the exact manifest serialization/dependency requirements:

```bash id="cicsnext"
printf '%s\n' '--- REMAINING RECORD SCHEMAS ---'
for f in schemas/chunk_record_v1.json schemas/embedding_manifest_record_v1.json schemas/vector_payload_v1.json schemas/entity_v1.json schemas/artifact_metadata_v1.json schemas/artifact_event_v1.json; do
  echo "### $f"
  cat "$f"
done
printf '%s\n' '--- MANIFEST SERIALIZATION CONTRACT ---'
sed -n '60,115p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- MANIFEST METADATA AND DEPENDENCIES ---'
sed -n '350,405p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
sed -n '850,910p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- IDENTITY CONTRACT: EDGE IDENTITY ---'
rg -n -C 5 'edge_ordinal|edge identity|edge_id|source ordinal' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

This should settle the serialization boundary and expose any contract/schema gaps before implementation.

## User

\--- REMAINING RECORD SCHEMAS --- \
\### schemas/chunk_record_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Chunk Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.chunk_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "source_spans": { \
&#x20;     "type": "array", \
&#x20;     "minItems": 1, \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["message_id", "start_offset", "end_offset"], \
&#x20;       "properties": { \
&#x20;         "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;         "start_offset": {"type": "integer", "minimum": 0}, \
&#x20;         "end_offset": {"type": "integer", "minimum": 0} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "chunker_id": {"type": "string", "minLength": 1}, \
&#x20;   "chunker_version": {"type": "string", "minLength": 1}, \
&#x20;   "chunk_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "token_count": {"type": "integer", "minimum": 0}, \
&#x20;   "character_count": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "content_hash", "chunker_id", "chunker\_\
version", "chunk_policy_hash"], \
&#x20; "additionalProperties": false \
} \
\### schemas/embedding_manifest_record_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Embedding Manifest Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.embedding_manifest_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
&#x20;   "row_index": {"type": "integer", "minimum": 0}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "vector_dimension": {"type": "integer", "minimum": 1}, \
&#x20;   "vector_dtype": {"enum": ["float32", "float64"]}, \
&#x20;   "model_id": {"type": "string", "minLength": 1}, \
&#x20;   "embedding_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "model_revision": {"type": ["string", "null"]}, \
&#x20;   "vector_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "embedding_build_id", "row_index", "chunk_id", "vector_dimension", "vector_dtype", "model_id", "embedding_poli\
cy_hash"], \
&#x20; "additionalProperties": false \
} \
\### schemas/vector_payload_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Vector Payload v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.vector_payload.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_manifest_id": {"type": "string", "minLength": 1}, \
&#x20;   "embedding_build_id": {"type": "string", "pattern": "^emb\_[a-f0-9]{64}$"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "text": {"type": "string"}, \
&#x20;   "content_ref": {"type": "string", "minLength": 1}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "message_ids": {"type": "array", "items": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, "uniqueItems": true}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_manifest_id", "embedding_build_id", "content_hash"], \
&#x20; "additionalProperties": false, \
&#x20; "anyOf": [{"required": ["text"]}, {"required": ["content_ref"]}] \
} \
\### schemas/entity_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Entity v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.entity.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "entity_id": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, \
&#x20;   "entity_type": {"enum": ["formal_project", "candidate_idea", "subsystem", "corpus_section", "non_project_corpus", "archive_bucket", "infrastructure_comp\
onent"]}, \
&#x20;   "canonical_name": {"type": "string", "minLength": 1}, \
&#x20;   "authority_level": {"enum": ["authoritative", "supporting", "inferred"]}, \
&#x20;   "status": {"enum": ["active", "archived", "candidate", "subsystem", "non_project", "unknown"]}, \
&#x20;   "evidence_refs": { \
&#x20;     "type": "array", \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["ref_type", "ref", "role"], \
&#x20;       "properties": { \
&#x20;         "ref_type": {"enum": ["source_id", "document_id", "chunk_id", "repository", "folder_policy", "project_index", "charter", "manual_decision"]}, \
&#x20;         "ref": {"type": "string", "minLength": 1}, \
&#x20;         "role": {"type": "string", "minLength": 1} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "aliases": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "parent_entity_id": {"type": ["string", "null"], "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, \
&#x20;   "related_entity_ids": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"}, \
&#x20;   "policy_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "entity_id", "entity_type", "canonical_name", "authority_level", "status", "evidence_refs"], \
&#x20; "additionalProperties": false \
} \
\### schemas/artifact_metadata_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Metadata v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_metadata.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "status": {"enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED"]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "created_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "created_by": {"type": "string", "minLength": 1}, \
&#x20;   "current_revision": {"type": "integer", "minimum": 1}, \
&#x20;   "filename": {"type": "string", "minLength": 1}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "staging_locator": {"type": ["string", "null"]}, \
&#x20;   "committed_locator": {"type": ["string", "null"]}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "artifact_id", "status", "content_hash", "created_at_utc", "created_by", "current_revision"], \
&#x20; "additionalProperties": false \
} \
\### schemas/artifact_event_v1.json \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Event v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_event.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "event_id": {"type": "string", "minLength": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "event_type": {"enum": ["STAGED", "APPROVED", "REJECTED", "PROMOTED", "CONTENT_REVISED", "DELETED_FROM_STAGING", "DELETED_FROM_COMMITTED", "PURGED"]}, \
&#x20;   "occurred_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "actor": {"type": "string", "minLength": 1}, \
&#x20;   "from_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "to_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "reason": {"type": "string"}, \
&#x20;   "revision": {"type": "integer", "minimum": 1}, \
&#x20;   "previous_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "operation_metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "event_id", "artifact_id", "event_type", "occurred_at_utc", "actor", "from_status", "to_status", "content_hash\
"], \
&#x20; "additionalProperties": false \
} \
\--- MANIFEST SERIALIZATION CONTRACT --- \
\- \`additionalProperties: false\` unless a future schema explicitly documents an extension object; \
\- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (\`src\_\`, \`doc\_\`, \`msg\_\`, \`node\_\`, \`edge\_\`, \`chk\_\`, \`emb\_\`, \
\`art\_\`, \`ent\_\`); \
\- content hashes serialized separately from logical IDs; \
\- no required machine-specific absolute path field; \
\- timestamps, where present, use UTC RFC 3339 / ISO-8601 form; \
\- arrays whose order is semantically meaningful preserve order explicitly; \
\- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing; \
\- nullable fields are explicit rather than represented by missing/ambiguous sentinel strings; \
\- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation. \
&#x20;\
A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change. \
&#x20;\
\## 4. Canonical serialization and manifest hashing \
&#x20;\
Canonical manifests use UTF-8 JSON Lines (\`.jsonl\`) unless a later component contract explicitly requires another representation. \
&#x20;\
Canonical JSONL serialization rules: \
&#x20;\
\- UTF-8, no BOM; \
\- one JSON object per line; \
\- \`\n\` newline; \
\- fixed canonical field order per record type; \
\- compact separators \`,\` and \`:\`; \
\- no insignificant whitespace; \
\- deterministic array ordering where the array is defined as order-insensitive; \
\- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding; \
\- exactly one trailing newline at end of file. \
&#x20;\
\`manifest_hash\` is BLAKE3 over the exact canonical manifest bytes. \
&#x20;\
A manifest hash proves the canonical record sequence and values. It does \*\*not\*\* prove that mutable external runtime state still exists at any observed path\
. \
&#x20;\
\## 5. Manifest ordering rule \
&#x20;\
Filesystem path sorting is rejected as canonical ordering. \
&#x20;\
For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required: \
&#x20;\
\- source manifest: \`source_id\`; \
\- document manifest: \`document_id\`; \
\- message manifest: \`(document_id, source_order, message_id)\`; \
\- chunk manifest: \`(document_id, chunk_ordinal, chunk_id)\`; \
\- embedding manifest: \`row_index\` after validating that each row explicitly names its \`chunk_id\`; \
\- entity registry: \`entity_id\`. \
&#x20;\
\`source_order\`, \`chunk_ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity. \
&#x20;\
\## 6. \`source_record_v1\` \
&#x20;\
A source record represents one immutable registered input object. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
\--- MANIFEST METADATA AND DEPENDENCIES --- \
\## 9. Source/document/message/graph manifests \
&#x20;\
Canonical intake produces the manifest families supported by the source format: \
&#x20;\
\`\`\`text \
sources_manifest.jsonl \
documents_manifest.jsonl \
messages_manifest.jsonl \
conversation_graphs_manifest.jsonl \
graph_nodes_manifest.jsonl \
graph_edges_manifest.jsonl \
\`\`\` \
&#x20;\
The three graph manifests are conditional outputs. They are produced when the source format exposes conversation topology or explicit graph relationships. A\
&#x20;source format without graph topology does not need empty graph manifests. \
&#x20;\
\### Manifest responsibilities \
&#x20;\
\- \`sources_manifest.jsonl\` registers original source objects. \
\- \`documents_manifest.jsonl\` identifies canonical logical documents derived from registered sources. \
\- \`messages_manifest.jsonl\` contains normalized message records. \
\- \`conversation_graphs_manifest.jsonl\` contains one graph envelope per document with graph topology. \
\- \`graph_nodes_manifest.jsonl\` contains every native graph node, including nodes without messages. \
\- \`graph_edges_manifest.jsonl\` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints. \
&#x20;\
A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topology\
&#x20;and relationships observed in the source. \
&#x20;\
\### Manifest metadata \
&#x20;\
Each manifest includes a companion metadata record or sidecar containing at least: \
&#x20;\
\`\`\`text \
manifest_schema_id \
manifest_version \
record_schema_id \
record_count \
manifest_hash \
created_at_utc \
producer_id \
producer_version \
input_manifest_refs \
policy_hash \
\`\`\` \
&#x20;\
For the source manifest, \`input_manifest_refs\` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstream ma\
nifest IDs/hashes. \
&#x20;\
The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The grap\
h-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message m\
anifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record. \
&#x20;\
\## 10. \`chunk_record_v1\` \
&#x20;\
A chunk record is the canonical handoff between normalized source content and embedding generation. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
\## 23. Manifest dependency graph \
&#x20;\
The canonical intake and retrieval path is: \
&#x20;\
\`\`\`text \
registered source bytes \
&#x20;      | \
&#x20;      v \
sources_manifest \
&#x20;      | \
&#x20;      v \
documents_manifest \
&#x20;      | \
&#x20;      +------------------------------+ \
&#x20;      |                              | \
&#x20;      v                              v \
messages_manifest           conversation_graphs_manifest \
&#x20;      |                              | \
&#x20;      |                              v \
&#x20;      |                       graph_nodes_manifest \
&#x20;      |                              | \
&#x20;      |                              v \
&#x20;      |                       graph_edges_manifest \
&#x20;      |                              | \
&#x20;      +---------------+--------------+ \
&#x20;                      | \
&#x20;                      v \
&#x20;               chunks_manifest \
&#x20;                      | \
&#x20;                      v \
&#x20;         embeddings_manifest + embeddings.npy \
&#x20;                      | \
&#x20;                      v \
&#x20;         vector build receipt / vector payloads \
&#x20;                      | \
&#x20;                      v \
&#x20;         retrieval results by canonical chunk_id \
\`\`\` \
&#x20;\
Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force \
generic RAG chunking to interpret every relationship. \
&#x20;\
Dependency rules: \
&#x20;\
\- The source manifest is the registration boundary. \
\- The document manifest references the source manifest. \
\- The message manifest references the document manifest. \
\- The conversation-graph manifest references the document manifest. \
\- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest. \
\- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguo\
us endpoints retain native identifiers and resolution evidence. \
\- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory\
&#x20;for source formats without graph topology. \
\- The embedding manifest references the chunk manifest. \
\- Vector build receipts and payloads reference their corresponding embedding and chunk builds. \
&#x20;\
Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream ma\
nifest. \
&#x20;\
\## 24. Rebuild semantics \
&#x20;\
A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged. \
&#x20;\
A rebuild is expected to produce a different manifest/build identity when any of the following changes materially: \
&#x20;\
\--- IDENTITY CONTRACT: EDGE IDENTITY --- \
114-- observed title/name when available; \
115-- parser/canonicalization version; \
116-- source locator information sufficient to trace back into the registered source. \
117- \
118- \
119:## 6. Message, graph-node, and graph-**edge identity** \
120- \
121-CICS distinguishes a source-format graph node from the message optionally contained by that node. These are separate canonical objects with separate ide\
ntity namespaces. \
122- \
123-### A. Graph-node identity \
124- \
\-- \
144- \
145-Within a single document, a message may be referenced by at most one graph node. Native message or node IDs may be reused by different documents; docume\
nt-scoped canonical identities must prevent cross-document collisions. \
146- \
147-If no native message identifier exists, the fallback locator must be a deterministic source-unit locator established by the parser contract. It must not\
&#x20;use the output file path. \
148- \
149:### C. Graph-**edge identity** \
150- \
151:Each preserved graph relationship has a canonical \`**edge_id**\` in the \`edge\_\` namespace, scoped to its containing document. \
152- \
153-Conceptually: \
154- \
155:    **edge_id** = BLAKE3(document_id + NUL + canonical\_**edge_id**entity) \
156- \
157:The canonical **edge identity** uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship lo\
cator together with the **source ordinal**, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the\
&#x20;order in which files happen to be enumerated. \
158- \
159-Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original\
&#x20;relationship evidence remain preserved. \
160- \
161-### D. Content integrity \
162-\
&#x20;\
&#x20;

## Assistant

The review has exposed two concrete contract issues.

1. **Edge identity conflict:** the schema/manifest contract explicitly says `edge_ordinal` is operational ordering metadata, never identity. The identity/configuration contract still includes source ordinal in fallback edge identity. The current implementation and regression test follow the former rule. The identity contract needs reconciliation; changing the implementation back would undermine the tested sibling-reordering stability.

2. **Manifest infrastructure gap:** the current schemas validate individual records, but there is no schema for the manifest sidecar metadata described in the contract, nor a canonical serializer that enforces each record family's field order. The existing `canonical_json_bytes()` is for identity projections, not JSONL manifests.

The record schemas also show that the graph layer must remain conditional: documents can have messages without graph records. A corpus validator must not require every document to have a graph envelope.

Next, let's capture the complete canonical field definitions for the six intake record families. This is necessary to build a serializer without guessing field order or accidentally dropping optional fields.

```bash id="cics-fields"
printf '%s\n' '--- SOURCE RECORD CONTRACT ---'
sed -n '110,175p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- DOCUMENT RECORD CONTRACT ---'
sed -n '175,245p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- MESSAGE RECORD CONTRACT ---'
sed -n '245,315p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- GRAPH RECORD CONTRACT ---'
sed -n '315,350p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '%s\n' '--- IDENTITY CONTRACT EDGE SECTION ---'
sed -n '149,161p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

After that, we can define the manifest serialization and validation boundary precisely, then implement and test it.
