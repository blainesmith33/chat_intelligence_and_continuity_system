# Explain Data Export (59)

- Conversation ID: `6b0c5f36-02c8-83e8-bb7a-a274fe346b44`
- Exported: 2026-12-08T22:03:43.515Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The inventory confirms **17 tests, all focused on schema definitions and graph-record constraints**. None exercise the shared `load_validators()` or `validate_record()` functions directly.

That leaves four behaviors to verify:

1. Default loading registers and compiles all 12 schemas.
2. Selective loading compiles only requested schemas.
3. Unknown schema names fail clearly.
4. Record validation accepts valid records and reports invalid ones deterministically.

Next, show me the imports and helpers at the top of the test file so I can provide a precise, guarded test addition without disturbing existing coverage.

```bash
sed -n '1,100p' tests/unit/test_schemas.py
```

## User

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError


SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"

EXPECTED_SCHEMAS = {
    "source_record_v1.json",
    "document_record_v1.json",
    "message_record_v1.json",
    "conversation_graph_record_v1.json",
    "graph_node_record_v1.json",
    "graph_edge_record_v1.json",
    "chunk_record_v1.json",
    "embedding_manifest_record_v1.json",
    "vector_payload_v1.json",
    "artifact_metadata_v1.json",
    "artifact_event_v1.json",
    "entity_v1.json",
}


def load_schema(filename: str) -> dict:
    return json.loads(
        (SCHEMA_ROOT / filename).read_text(encoding="utf-8")
    )


def graph_node_record() -> dict:
    return {
        "schema_id": "cics.graph_node_record.v1",
        "schema_version": 1,
        "node_id": "node_" + "a" * 64,
        "document_id": "doc_" + "b" * 64,
        "native_node_id": "native-node-1",
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": None,
        "source_locator": {
            "locator_type": "conversation_graph_node",
            "value": "native-node-1",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }


def conversation_graph_record() -> dict:
    return {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": "doc_" + "b" * 64,
        "current_node_id": "node_" + "a" * 64,
        "source_locator": {
            "locator_type": "conversation",
            "value": "native-conversation-1",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }



def graph_edge_record() -> dict:
    return {
        "schema_id": "cics.graph_edge_record.v1",
        "schema_version": 1,
        "edge_id": "edge_" + "a" * 64,
        "document_id": "doc_" + "b" * 64,
        "relationship_type": "parent_child",
        "source_endpoint": {
            "native_node_id": "native-parent",
            "node_id": "node_" + "c" * 64,
            "resolution_status": "resolved",
            "candidate_node_ids": [],
        },
        "target_endpoint": {
            "native_node_id": "native-missing",
            "node_id": None,
            "resolution_status": "unresolved",
            "candidate_node_ids": [],
        },
        "edge_ordinal": 0,
        "source_locator": {
            "locator_type": "mapping_edge",
            "value": "native-parent/children/0",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }


def test_graph_edge_record_preserves_unresolved_endpoint() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    Draft202012Validator(schema).validate(graph_edge_record())



just so you haven't forgotten, you are not supposed to stop progression unless you have a demand for my input, or you don't know what the fuck to do. I'm tired of dragging the next fucking step out of you

## Assistant

You're right. You have already supplied enough information to proceed. I should be driving the review, not making you authorize each obvious next step.

I'm moving directly to the missing shared-loader tests. The current `test_schemas.py` has no direct coverage of `load_validators()` or `validate_record()`. I'll add focused tests for default loading, selective loading, unknown names, and record validation. No production code changes yet.The execution environment did not accept the repository command, so I can't safely claim the tests were added or run. Use this single guarded command from the CICS repository root; it applies the five tests and immediately runs the file.

```bash
python - <<'PY'
from pathlib import Path

path = Path("tests/unit/test_schemas.py")
text = path.read_text(encoding="utf-8")

anchor = "from jsonschema import Draft202012Validator, ValidationError\n"
replacement = '''from jsonschema import Draft202012Validator, ValidationError

from cics.schemas import (
    SCHEMA_FILES,
    SchemaValidationError,
    load_validators,
    validate_record,
)
'''

if text.count(anchor) != 1:
    raise SystemExit("ABORT: import anchor mismatch; file unchanged")
if "def test_load_validators_loads_registered_schema_family" in text:
    raise SystemExit("ABORT: tests already present; file unchanged")

text = text.replace(anchor, replacement, 1)
text = text.rstrip() + '''


def test_load_validators_loads_registered_schema_family() -> None:
    validators = load_validators()

    assert set(validators) == set(SCHEMA_FILES)
    assert all(isinstance(item, Draft202012Validator) for item in validators.values())


def test_load_validators_loads_only_requested_schemas() -> None:
    validators = load_validators(names=("source", "document"))

    assert set(validators) == {"source", "document"}


def test_load_validators_rejects_unknown_schema_names() -> None:
    with pytest.raises(KeyError, match="Unknown CICS schema names"):
        load_validators(names=("not_registered",))


def test_validate_record_accepts_valid_record() -> None:
    validators = load_validators(names=("graph_node",))

    validate_record(validators["graph_node"], graph_node_record(), "graph_node")


def test_validate_record_reports_invalid_record_with_label() -> None:
    validators = load_validators(names=("graph_node",))
    record = graph_node_record()
    record["node_id"] = "invalid"

    with pytest.raises(SchemaValidationError, match=r"graph_node\\['node_id'\\]"):
        validate_record(validators["graph_node"], record, "graph_node")
'''
path.write_text(text, encoding="utf-8")
print("Added five shared-schema infrastructure tests.")
PY
.venv/bin/pytest -q tests/unit/test_schemas.py
```

Once that output is in, I'll continue directly with the full test suite and the next contract-level review. No commit or production-code change is involved in this step.

## User

......................                                                                                                                               [100%] \
**22 passed** in 0.38s\
&#x20;\
&#x20;

## Assistant

<badge color="success">22 passed</badge>

The five new tests pass. Shared schema loading and validation now have direct coverage for default registration, selective loading, unknown names, valid records, and labeled validation failures.

**Next: run the full suite and whitespace check** to ensure the additions haven't regressed other components.

```bash
.venv/bin/pytest -q && git diff --check
```

After that, I'll inspect the actual diff and move on to cross-manifest and graph integrity.

## User

.............................................................................................................................                        [100%] \
**125 passed** in 1.45s\
&#x20;\
&#x20;

## Assistant

<badge color="success">125 passed</badge>

The full suite passes: 125 tests. That's five more than the previous 120-test baseline, with no test failures. The whitespace check's output is also clean if the command completed without an error.

I can't inspect your Steam Deck repository directly from this execution environment, so the diff review needs to run in your Konsole session.

Run this from the CICS repository root:

```bash
git status --short && git diff --check && git diff -- tests/unit/test_schemas.py
```

I'll review the actual patch, verify that it preserves all existing tests and local changes, then proceed to cross-manifest and graph integrity. No commit or push.

## User

M src/cics/ingestion/chatgpt_export.py \
&#x20;M src/cics/provenance/identity.py \
&#x20;M tests/unit/test_chatgpt_export.py \
&#x20;M tests/unit/test_identity.py \
&#x20;M tests/unit/test_schemas.py \
**diff --git a/tests/unit/test_schemas.py b/tests/unit/test_schemas.py** \
**index c2bfd41..28fe5ff 100644** \
**--- a/tests/unit/test_schemas.py** \
**+++ b/tests/unit/test_schemas.py** \
@@ -5,6 +5,13 @@ from pathlib import Path \
&#x20;import pytest \
&#x20;from jsonschema import Draft202012Validator, ValidationError \
&#x20; \
+from cics.schemas import ( \
\+    SCHEMA_FILES, \
\+    SchemaValidationError, \
\+    load_validators, \
\+    validate_record, \
+) \
\+ \
&#x20; \
&#x20;SCHEMA_ROOT = Path(\_\_file\_\_).resolve().parents[2] / "schemas" \
&#x20; \
@@ -250,3 +257,36 @@ def test_conversation_graph_record_rejects_undeclared_properties() -> None: \
&#x20; \
&#x20;    with pytest.raises(ValidationError): \
&#x20;        Draft202012Validator(schema).validate(record) \
\+ \
\+ \
+def test_load_validators_loads_registered_schema_family() -> None: \
\+    validators = load_validators() \
\+ \
\+    assert set(validators) == set(SCHEMA_FILES) \
\+    assert all(isinstance(item, Draft202012Validator) for item in validators.values()) \
\+ \
\+ \
+def test_load_validators_loads_only_requested_schemas() -> None: \
\+    validators = load_validators(names=("source", "document")) \
\+ \
\+    assert set(validators) == {"source", "document"} \
\+ \
\+ \
+def test_load_validators_rejects_unknown_schema_names() -> None: \
\+    with pytest.raises(KeyError, match="Unknown CICS schema names"): \
\+        load_validators(names=("not_registered",)) \
\+ \
\+ \
+def test_validate_record_accepts_valid_record() -> None: \
\+    validators = load_validators(names=("graph_node",)) \
\+ \
\+    validate_record(validators["graph_node"], graph_node_record(), "graph_node") \
\+ \
\+ \
+def test_validate_record_reports_invalid_record_with_label() -> None: \
\+    validators = load_validators(names=("graph_node",)) \
\+    record = graph_node_record() \
\+    record["node_id"] = "invalid" \
\+ \
\+    with pytest.raises(SchemaValidationError, match=r"graph_node\\['node_id'\\]"): \
\+        validate_record(validators["graph_node"], record, "graph_node")\
&#x20;\
&#x20;

## Assistant

The patch is clean and appropriately scoped. It adds five tests, leaves the existing graph-schema tests intact, and introduces no production-code changes. The five modified files are the expected uncommitted CICS work; nothing in this patch calls for reverting or staging anything.

The shared loader's basic contract is now covered. One gap remains: `validate_record()` promises deterministic error ordering, but the new tests only verify a single error. I'll assess that separately rather than change the implementation based on a hypothetical sorting failure.

**Moving to cross-manifest and graph integrity.** First I need to map the existing implementation and tests so we extend what's there instead of duplicating validators.

Run:

```bash
find src/cics tests -maxdepth 4 -type f | sort && printf '\n--- GRAPH / MANIFEST VALIDATION REFERENCES ---\n' && rg -n -i "manifest|integrity|validate.*graph|graph.*valid|message_id|current_node_id|parent_node_id|child_node_ids" src/cics tests
```

I'll use that inventory to identify the existing validation boundary, compare it against the CICS contracts, and work through any missing rules in dependency order.

## User

src/cics/config/\_\_init\_\_.py \
src/cics/config/loader.py \
src/cics/config/models.py \
src/cics/config/\_\_pycache\_\_/\_\_init\_\_.cpython-313.pyc \
src/cics/config/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc \
src/cics/config/\_\_pycache\_\_/loader.cpython-313.pyc \
src/cics/config/\_\_pycache\_\_/loader.cpython-314.pyc \
src/cics/config/\_\_pycache\_\_/models.cpython-313.pyc \
src/cics/config/\_\_pycache\_\_/models.cpython-314.pyc \
src/cics/graph/\_\_pycache\_\_/validation.cpython-314.pyc \
src/cics/graph/validation.py \
src/cics/ingestion/chatgpt_export.py \
src/cics/ingestion/\_\_init\_\_.py \
src/cics/ingestion/\_\_pycache\_\_/chatgpt_export.cpython-314.pyc \
src/cics/ingestion/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc \
src/cics/\_\_init\_\_.py \
src/cics/provenance/hashing.py \
src/cics/provenance/identity.py \
src/cics/provenance/\_\_init\_\_.py \
src/cics/provenance/\_\_pycache\_\_/hashing.cpython-313.pyc \
src/cics/provenance/\_\_pycache\_\_/hashing.cpython-314.pyc \
src/cics/provenance/\_\_pycache\_\_/identity.cpython-313.pyc \
src/cics/provenance/\_\_pycache\_\_/identity.cpython-314.pyc \
src/cics/provenance/\_\_pycache\_\_/\_\_init\_\_.cpython-313.pyc \
src/cics/provenance/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc \
src/cics/\_\_pycache\_\_/\_\_init\_\_.cpython-313.pyc \
src/cics/\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc \
src/cics/\_\_pycache\_\_/schemas.cpython-314.pyc \
src/cics/schemas.py \
tests/unit/\_\_pycache\_\_/test_chatgpt_export.cpython-314-pytest-9.2.0.pyc \
tests/unit/\_\_pycache\_\_/test_config.cpython-313-pytest-9.1.1.pyc \
tests/unit/\_\_pycache\_\_/test_config.cpython-314-pytest-9.2.0.pyc \
tests/unit/\_\_pycache\_\_/test_graph_validation.cpython-314-pytest-9.2.0.pyc \
tests/unit/\_\_pycache\_\_/test_identity.cpython-313-pytest-9.1.1.pyc \
tests/unit/\_\_pycache\_\_/test_identity.cpython-314-pytest-9.2.0.pyc \
tests/unit/\_\_pycache\_\_/test_schema_registry.cpython-314-pytest-9.2.0.pyc \
tests/unit/\_\_pycache\_\_/test_schemas.cpython-313-pytest-9.1.1.pyc \
tests/unit/\_\_pycache\_\_/test_schemas.cpython-314-pytest-9.2.0.pyc \
tests/unit/test_chatgpt_export.py \
tests/unit/test_config.py \
tests/unit/test_graph_validation.py \
tests/unit/test_identity.py \
tests/unit/test_schema_registry.py \
tests/unit/test_schemas.py \
&#x20;\
\--- GRAPH / MANIFEST VALIDATION REFERENCES --- \
tests/unit/test_config.py \
18:**manifest**s_root = "runtime/**manifest**s" \
&#x20;\
src/cics/schemas.py \
20:    "embedding\_**manifest**": "embedding\_**manifest**\_record_v1.json", \
&#x20;\
tests/unit/test_schemas.py \
26:    "embedding\_**manifest**\_record_v1.json", \
47:        "**parent_node_id**": None, \
48:        "**child_node_ids**": [], \
49:        "**message_id**": None, \
64:        "**current_node_id**": "node\_" + "a" \* 64, \
106:    Draft202012Validator(schema).**validate(graph**\_edge_record()) \
122:def test\_**graph_edge_record_rejects_invalid**\_endpoint_identity() -> None: \
154:    Draft202012Validator(schema).**validate(graph**\_node_record()) \
162:            "**parent_node_id**": "node\_" + "c" \* 64, \
163:            "**child_node_ids**": [ \
167:            "**message_id**": "msg\_" + "f" \* 64, \
177:    for field in ("**parent_node_id**", "**child_node_ids**", "**message_id**"): \
185:def test\_**graph_node_record_rejects_invalid**\_references() -> None: \
190:        ("**parent_node_id**", "doc\_" + "b" \* 64), \
191:        ("**message_id**", "node\_" + "c" \* 64), \
192:        ("**child_node_ids**", ["node_invalid"]), \
207:    record["**child_node_ids**"] = [child_id, child_id] \
224:    Draft202012Validator(schema).**validate(conversation_graph**\_record()) \
230:    record["**current_node_id**"] = None \
238:    del record["**current_node_id**"] \
244:def test_conversation\_**graph_record_rejects_invalid**\_**current_node_id**() -> None: \
247:    record["**current_node_id**"] = "msg\_" + "a" \* 64 \
283:    **validate_record(validators["graph_node"], graph_node_record(), "graph**\_node") \
292:        **validate_record(validators["graph_node"], record, "graph**\_node") \
&#x20;\
tests/unit/test_chatgpt_export.py \
95:def test_parses_all_record_families_and\_**validates_graph**() -> None: \
119:    assert [r["native\_**message_id**"] for r in parsed.message_records] == [ \
124:    assert parsed.message_records[1]["parent\_**message_id**"] == ( \
125:        parsed.message_records[0]["**message_id**"] \
&#x20;\
tests/unit/test_identity.py \
10:    **message_id**, \
114:def test_graph_node_and\_**message_id**entities_are_distinct() -> None: \
118:    assert node_id(doc, native_id) != **message_id**(doc, native_id) \
122:def test\_**graph_node_identity_rejects_invalid_native_ids(invalid**: object) -> None: \
136:    msg1 = **message_id**(doc, "node-a") \
137:    msg2 = **message_id**(doc, "node-b") \
144:            {"**message_id**": msg1, "start_offset": 0, "end_offset": 5}, \
145:            {"**message_id**": msg2, "start_offset": 0, "end_offset": 5}, \
155:            {"**message_id**": msg2, "start_offset": 0, "end_offset": 5}, \
156:            {"**message_id**": msg1, "start_offset": 0, "end_offset": 5}, \
182:        "chunk\_**manifest**\_hash": blake3_hex(b"chunk **manifest**"), \
204:    ["chunk\_**manifest**\_hash", "embedding_policy_hash"], \
223:        "chunk\_**manifest**\_hash": blake3_hex(b"chunk **manifest**"), \
&#x20;\
tests/unit/test_graph_validation.py \
4:from cics.**graph.valid**ation import ( \
5:    **GraphValid**ationError, \
6:    **validate_conversation_graph**, \
7:    **validate_graph**\_edges, \
27:        "**parent_node_id**": ( \
30:        "**child_node_ids**": [ \
34:        "**message_id**": message, \
41:        "**current_node_id**": ( \
49:        "**message_id**": identifier, \
122:    **validate_conversation_graph**( \
141:# General graph **integrity** \
159:    **message_id** = "msg\_" + "f" \* 64 \
162:        make_node("child", parent="root", message=**message_id**), \
165:    validate(nodes, [make_message(**message_id**)]) \
197:    with pytest.raises(**GraphValid**ationError, match="belongs to document"): \
205:    with pytest.raises(**GraphValid**ationError, match="canonical identity"): \
214:    with pytest.raises(**GraphValid**ationError, match="missing message"): \
222:    with pytest.raises(**GraphValid**ationError, match="belongs to document"): \
227:    with pytest.raises(**GraphValid**ationError, match="**current_node_id**"): \
232:    **message_id** = "msg\_" + "f" \* 64 \
234:        make_node("root", message=**message_id**), \
235:        make_node("child", message=**message_id**), \
239:        **GraphValid**ationError, \
242:        validate(nodes, [make_message(**message_id**)]) \
250:    with pytest.raises(**GraphValid**ationError, match="empty graph"): \
254:# Mapping-tree projection **integrity** \
270:    with pytest.raises(**GraphValid**ationError, match="missing parent"): \
277:    with pytest.raises(**GraphValid**ationError, match="missing child"): \
287:    with pytest.raises(**GraphValid**ationError, match="does not list node"): \
297:    with pytest.raises(**GraphValid**ationError, match="exactly one root"): \
303:    node["**parent_node_id**"] = node["node_id"] \
304:    node["**child_node_ids**"] = [node["node_id"]] \
306:    with pytest.raises(**GraphValid**ationError): \
325:    with pytest.raises(**GraphValid**ationError, match="not reachable"): \
343:# Explicit graph-edge **integrity** \
353:    **validate_graph_edges(make_graph**(), nodes, [], edges) \
369:    **validate_graph_edges(make_graph**(), nodes, [], edges) \
393:    **validate_graph_edges(make_graph**(), nodes, [], edges) \
409:    with pytest.raises(**GraphValid**ationError, match="references missing node"): \
410:        **validate_graph_edges(make_graph**(), nodes, [], edges) \
426:    with pytest.raises(**GraphValid**ationError, match="must preserve candidate"): \
427:        **validate_graph_edges(make_graph**(), nodes, [], edges) \
444:    with pytest.raises(**GraphValid**ationError, match="missing candidate node"): \
445:        **validate_graph_edges(make_graph**(), nodes, [], edges) \
455:    with pytest.raises(**GraphValid**ationError, match="Duplicate edge_id"): \
456:        **validate_graph_edges(make_graph**(), nodes, [], [edge, edge]) \
&#x20;\
src/cics/ingestion/chatgpt_export.py \
19:from cics.**graph.valid**ation import ( \
20:    **validate_conversation_graph**, \
21:    **validate_graph**\_edges, \
28:    **message_id**, \
269:    **message_id**s: dict[str, str] = {} \
273:            native\_**message_id** = message.get("id") \
275:                native\_**message_id** \
276:                if isinstance(native\_**message_id**, str) and native\_**message_id** \
279:            **message_id**s[native_id] = **message_id**(document_identifier, locator) \
317:        parent\_**message_id** = ( \
318:            **message_id**s.get(parent_native_id) \
326:            "**message_id**": **message_id**s[native_id], \
338:            "native\_**message_id**": message.get("id", native_id), \
340:            "parent\_**message_id**": parent\_**message_id**, \
392:            "**parent_node_id**": ( \
397:            "**child_node_ids**": [ \
400:            "**message_id**": **message_id**s.get(native_id), \
466:        "**current_node_id**": ( \
485:    \_**validate_record(validators["conversation_graph"], graph_record, "graph**") \
490:        \_**validate_record(validators["graph**\_node"], record, f"node[{index}]") \
492:        \_**validate_record(validators["graph**\_edge"], record, f"edge[{index}]") \
494:    **validate_conversation_graph(graph**\_record, node_records, message_records) \
495:    **validate_mapping_tree_projection(graph**\_record, node_records, message_records) \
496:    **validate_graph_edges(graph**\_record, node_records, message_records, edge_records) \
&#x20;\
src/cics/config/loader.py \
39:    "corpus": {"**manifest**s_root"}, \
170:            **manifest**s_root=\_path(corpus, "**manifest**s_root", "corpus", base_dir), \
&#x20;\
src/cics/provenance/hashing.py \
32:    Record **manifest**s use their schema-defined field order. This helper is for \
&#x20;\
src/cics/config/models.py \
21:    **manifest**s_root: Path \
&#x20;\
src/cics/provenance/identity.py \
124:def **message_id**(document_id: str, native_or_deterministic_locator: str) -> str: \
166:    chunk\_**manifest**\_hash: str, \
182:    \_validate_raw_hash(chunk\_**manifest**\_hash, field="chunk\_**manifest**\_hash") \
186:        "chunk\_**manifest**\_hash": chunk\_**manifest**\_hash, \
&#x20;\
src/cics/provenance/\_\_init\_\_.py \
8:    **message_id**, \
27:    "**message_id**", \
&#x20;\
src/cics/graph/validation.py \
2:"""Referential-**integrity** validation for canonical conversation graphs.""" \
14:class **GraphValid**ationError(ValueError): \
15:    """Raised when a conversation graph violates **integrity** constraints.""" \
20:        super().\_\_init\_\_(f"Conversation **graph valid**ation failed:\n{details}") \
23:def **validate_conversation_graph**( \
28:    """**Validate graph** envelope, document-scoped identities, and references. \
30:    This **validates the general graph** model. It deliberately does not impose \
38:        **GraphValid**ationError: If one or more graph **integrity** constraints fail. \
46:        errors.append(f"**Graph has an invalid** document_id: {document_id!r}") \
52:        raise **GraphValid**ationError(errors) \
96:        **message_id**entifier = message.get("**message_id**") \
101:                f"Message {**message_id**entifier!r} belongs to document " \
105:        if **message_id**entifier in message_by_id: \
107:                f"Duplicate **message_id**: {**message_id**entifier!r}" \
110:            message_by_id[**message_id**entifier] = message \
112:    referenced\_**message_id**s: set[str] = set() \
115:        **message_id**entifier = node.get("**message_id**") \
117:        if **message_id**entifier is None: \
120:        if **message_id**entifier not in message_by_id: \
123:                f"{**message_id**entifier!r}" \
125:        elif **message_id**entifier in referenced\_**message_id**s: \
127:                f"Message {**message_id**entifier!r} is referenced by " \
131:            referenced\_**message_id**s.add(**message_id**entifier) \
133:    **current_node_id** = graph_record.get("**current_node_id**") \
134:    if **current_node_id** is not None and **current_node_id** not in node_by_id: \
136:            f"Graph **current_node_id** references missing node " \
137:            f"{**current_node_id**!r}" \
140:    if not nodes and **current_node_id** is not None: \
141:        errors.append("An empty graph cannot have a **current_node_id**") \
144:        raise **GraphValid**ationError(errors) \
147:def **validate_graph**\_edges( \
153:    """**Validate explicit graph**-edge identities and endpoint references. \
168:    **validate_conversation_graph(graph**\_record, nodes, message_records) \
303:        raise **GraphValid**ationError(errors) \
311:    """**Validate the strict tree projection of a conversation graph**. \
316:    In addition to general graph **integrity**, this requires reciprocal \
322:    **validate_conversation_graph(graph**\_record, nodes, message_records) \
336:        parent_id = node.get("**parent_node_id**") \
337:        child_ids = node.get("**child_node_ids**", []) \
352:                "**child_node_ids**", [] \
370:            elif node_by_id[child_id].get("**parent_node_id**") != node_identifier: \
408:                "**child_node_ids**", [] \
423:        raise **GraphValid**ationError(errors)\
&#x20;\
&#x20;

## Assistant

The inventory changes the scope of this review: **CICS already has a substantial graph-integrity layer.** `src/cics/graph/validation.py` implements general graph validation, explicit-edge validation, and strict mapping-tree projection validation. The ChatGPT parser invokes all three after schema validation.

That means we should audit and test the existing rules against the contracts—not create a second validation system. The current tests also cover several critical cases, including unresolved edge endpoints, ambiguous candidates, missing references, duplicate edges, and tree topology.

Next, inspect the implementation and its tests together. Run:

```bash id="h2m8qy"
sed -n '1,460p' src/cics/graph/validation.py && printf '\n--- GRAPH VALIDATION TESTS ---\n' && sed -n '1,500p' tests/unit/test_graph_validation.py
```

I'll audit each invariant against the contract, identify uncovered cases, and make guarded test additions where justified. Then we'll examine whether corpus-level manifest integrity exists separately.

## User

"""Referential-integrity validation for canonical conversation graphs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cics.provenance.identity import edge_id as make_edge_id
from cics.provenance.identity import node_id as make_node_id
from cics.provenance.identity import validate_hash_id


class GraphValidationError(ValueError):
    """Raised when a conversation graph violates integrity constraints."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = tuple(errors)
        details = "\n".join(f"- {error}" for error in errors)
        super().__init__(f"Conversation graph validation failed:\n{details}")


def validate_conversation_graph(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate graph envelope, document-scoped identities, and references.

    This validates the general graph model. It deliberately does not impose
    tree topology: multiple roots, cycles, and non-tree relationships are
    valid in a general conversation graph.

    Record shape and field types are expected to have been validated against
    their JSON Schemas before this function is called.

    Raises:
        GraphValidationError: If one or more graph integrity constraints fail.
    """
    errors: list[str] = []

    document_id = graph_record.get("document_id")
    try:
        validate_hash_id(document_id, expected_prefix="doc")
    except (TypeError, ValueError):
        errors.append(f"Graph has an invalid document_id: {document_id!r}")

    nodes = list(node_records)
    messages = list(message_records)

    if errors:
        raise GraphValidationError(errors)

    node_by_id: dict[str, Mapping[str, Any]] = {}
    native_node_ids: set[str] = set()

    for index, node in enumerate(nodes):
        node_identifier = node.get("node_id")
        native_identifier = node.get("native_node_id")
        node_document_id = node.get("document_id")

        if node_document_id != document_id:
            errors.append(
                f"Node {node_identifier!r} belongs to document "
                f"{node_document_id!r}, expected {document_id!r}"
            )

        try:
            expected_node_id = make_node_id(document_id, native_identifier)
            if node_identifier != expected_node_id:
                errors.append(
                    f"Node {node_identifier!r} does not match the canonical "
                    f"identity for native node {native_identifier!r}"
                )
        except (TypeError, ValueError):
            errors.append(
                f"Node at index {index} has an invalid native_node_id: "
                f"{native_identifier!r}"
            )

        if node_identifier in node_by_id:
            errors.append(f"Duplicate node_id: {node_identifier!r}")
        else:
            node_by_id[node_identifier] = node

        if native_identifier in native_node_ids:
            errors.append(
                f"Duplicate native_node_id: {native_identifier!r}"
            )
        else:
            native_node_ids.add(native_identifier)

    message_by_id: dict[str, Mapping[str, Any]] = {}

    for message in messages:
        message_identifier = message.get("message_id")
        message_document_id = message.get("document_id")

        if message_document_id != document_id:
            errors.append(
                f"Message {message_identifier!r} belongs to document "
                f"{message_document_id!r}, expected {document_id!r}"
            )

        if message_identifier in message_by_id:
            errors.append(
                f"Duplicate message_id: {message_identifier!r}"
            )
        else:
            message_by_id[message_identifier] = message

    referenced_message_ids: set[str] = set()

    for node_identifier, node in node_by_id.items():
        message_identifier = node.get("message_id")

        if message_identifier is None:
            continue

        if message_identifier not in message_by_id:
            errors.append(
                f"Node {node_identifier!r} references missing message "
                f"{message_identifier!r}"
            )
        elif message_identifier in referenced_message_ids:
            errors.append(
                f"Message {message_identifier!r} is referenced by "
                "multiple graph nodes"
            )
        else:
            referenced_message_ids.add(message_identifier)

    current_node_id = graph_record.get("current_node_id")
    if current_node_id is not None and current_node_id not in node_by_id:
        errors.append(
            f"Graph current_node_id references missing node "
            f"{current_node_id!r}"
        )

    if not nodes and current_node_id is not None:
        errors.append("An empty graph cannot have a current_node_id")

    if errors:
        raise GraphValidationError(errors)


def validate_graph_edges(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
    edge_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate explicit graph-edge identities and endpoint references.

    Resolved endpoints must reference nodes in the same document.
    Unresolved endpoints are valid and preserve their observed native IDs.
    Ambiguous endpoints are valid and preserve their candidate node IDs.

    This function does not impose tree topology or require endpoints to
    resolve successfully.

    Record shape and field types are expected to have been validated against
    their JSON Schemas before this function is called.
    """
    nodes = list(node_records)
    edges = list(edge_records)

    validate_conversation_graph(graph_record, nodes, message_records)

    document_id = graph_record["document_id"]
    node_by_id = {
        node["node_id"]: node
        for node in nodes
    }

    errors: list[str] = []
    seen_edge_ids: set[str] = set()

    for index, edge in enumerate(edges):
        edge_identifier = edge.get("edge_id")
        edge_document_id = edge.get("document_id")
        relationship_type = edge.get("relationship_type")
        source_endpoint = edge.get("source_endpoint", {})
        target_endpoint = edge.get("target_endpoint", {})
        source_native_id = source_endpoint.get("native_node_id")
        target_native_id = target_endpoint.get("native_node_id")
        source_locator = edge.get("source_locator")
        edge_ordinal = edge.get("edge_ordinal")
        native_edge_id = edge.get("native_edge_id")

        if edge_document_id != document_id:
            errors.append(
                f"Edge {edge_identifier!r} belongs to document "
                f"{edge_document_id!r}, expected {document_id!r}"
            )

        try:
            expected_edge_id = make_edge_id(
                document_id,
                relationship_type=relationship_type,
                source_native_node_id=source_native_id,
                target_native_node_id=target_native_id,
                source_locator=source_locator,
                edge_ordinal=edge_ordinal,
                native_edge_id=native_edge_id,
            )
            if edge_identifier != expected_edge_id:
                errors.append(
                    f"Edge {edge_identifier!r} does not match its "
                    "canonical identity"
                )
        except (TypeError, ValueError):
            errors.append(
                f"Edge at index {index} has invalid identity fields"
            )

        if edge_identifier in seen_edge_ids:
            errors.append(f"Duplicate edge_id: {edge_identifier!r}")
        else:
            seen_edge_ids.add(edge_identifier)

        for endpoint_name, endpoint in (
            ("source_endpoint", source_endpoint),
            ("target_endpoint", target_endpoint),
        ):
            native_id = endpoint.get("native_node_id")
            resolved_id = endpoint.get("node_id")
            status = endpoint.get("resolution_status")
            candidates = endpoint.get("candidate_node_ids", [])

            if not isinstance(native_id, str) or not native_id:
                errors.append(
                    f"Edge {edge_identifier!r} has an invalid "
                    f"{endpoint_name} native_node_id"
                )

            if status == "resolved":
                if resolved_id is None:
                    errors.append(
                        f"Edge {edge_identifier!r} has a resolved "
                        f"{endpoint_name} without a node_id"
                    )
                elif resolved_id not in node_by_id:
                    errors.append(
                        f"Edge {edge_identifier!r} {endpoint_name} "
                        f"references missing node {resolved_id!r}"
                    )
                else:
                    resolved_native_id = node_by_id[resolved_id].get(
                        "native_node_id"
                    )
                    if resolved_native_id != native_id:
                        errors.append(
                            f"Edge {edge_identifier!r} {endpoint_name} "
                            "native_node_id does not match its resolved node"
                        )

                if candidates:
                    errors.append(
                        f"Edge {edge_identifier!r} resolved "
                        f"{endpoint_name} must not have candidates"
                    )

            elif status == "unresolved":
                if resolved_id is not None:
                    errors.append(
                        f"Edge {edge_identifier!r} unresolved "
                        f"{endpoint_name} must have a null node_id"
                    )
                if candidates:
                    errors.append(
                        f"Edge {edge_identifier!r} unresolved "
                        f"{endpoint_name} must not have candidates"
                    )

            elif status == "ambiguous":
                if resolved_id is not None:
                    errors.append(
                        f"Edge {edge_identifier!r} ambiguous "
                        f"{endpoint_name} must have a null node_id"
                    )
                if not candidates:
                    errors.append(
                        f"Edge {edge_identifier!r} ambiguous "
                        f"{endpoint_name} must preserve candidate node IDs"
                    )

                for candidate_id in candidates:
                    if candidate_id not in node_by_id:
                        errors.append(
                            f"Edge {edge_identifier!r} {endpoint_name} "
                            f"references missing candidate node "
                            f"{candidate_id!r}"
                        )

            else:
                errors.append(
                    f"Edge {edge_identifier!r} has an invalid "
                    f"{endpoint_name} resolution_status: {status!r}"
                )

    if errors:
        raise GraphValidationError(errors)


def validate_mapping_tree_projection(
    graph_record: Mapping[str, Any],
    node_records: Iterable[Mapping[str, Any]],
    message_records: Iterable[Mapping[str, Any]],
) -> None:
    """Validate the strict tree projection of a conversation graph.

    Call this explicitly when validating a source format whose parent/child
    relationships represent a mapping tree.

    In addition to general graph integrity, this requires reciprocal
    parent/child references, exactly one root, complete reachability, and
    acyclic topology.
    """
    nodes = list(node_records)

    validate_conversation_graph(graph_record, nodes, message_records)

    if not nodes:
        return

    errors: list[str] = []
    node_by_id = {
        node["node_id"]: node
        for node in nodes
    }

    roots: list[str] = []

    for node_identifier, node in node_by_id.items():
        parent_id = node.get("parent_node_id")
        child_ids = node.get("child_node_ids", [])

        if parent_id is None:
            roots.append(node_identifier)
        elif parent_id == node_identifier:
            errors.append(
                f"Node {node_identifier!r} cannot be its own parent"
            )
        elif parent_id not in node_by_id:
            errors.append(
                f"Node {node_identifier!r} references missing parent "
                f"{parent_id!r}"
            )
        else:
            parent_children = node_by_id[parent_id].get(
                "child_node_ids", []
            )
            if node_identifier not in parent_children:
                errors.append(
                    f"Parent {parent_id!r} does not list node "
                    f"{node_identifier!r} as a child"
                )

        for child_id in child_ids:
            if child_id == node_identifier:
                errors.append(
                    f"Node {node_identifier!r} cannot be its own child"
                )
            elif child_id not in node_by_id:
                errors.append(
                    f"Node {node_identifier!r} references missing child "
                    f"{child_id!r}"
                )
            elif node_by_id[child_id].get("parent_node_id") != node_identifier:
                errors.append(
                    f"Child {child_id!r} does not identify "
                    f"{node_identifier!r} as its parent"
                )

    if len(roots) != 1:
        errors.append(
            "A non-empty mapping-tree projection must have exactly one "
            f"root; found {len(roots)}"
        )

    if len(roots) == 1:
        visited: set[str] = set()
        active: set[str] = set()
        stack: list[tuple[str, bool]] = [(roots[0], False)]

        while stack:
            node_identifier, exiting = stack.pop()

            if exiting:
                active.discard(node_identifier)
                visited.add(node_identifier)
                continue

            if node_identifier in active:
                errors.append(
                    f"Cycle detected at node {node_identifier!r}"
                )
                continue

            if node_identifier in visited:
                continue

            active.add(node_identifier)
            stack.append((node_identifier, True))

            child_ids = node_by_id[node_identifier].get(
                "child_node_ids", []
            )

            for child_id in reversed(child_ids):
                if child_id in node_by_id:
                    stack.append((child_id, False))

        unreachable = set(node_by_id) - visited
        if unreachable:
            errors.append(
                "Nodes are not reachable from the mapping-tree root: "
                + ", ".join(sorted(unreachable))
            )

    if errors:
        raise GraphValidationError(errors)

--- GRAPH VALIDATION TESTS ---

import pytest

from cics.graph.validation import (
    GraphValidationError,
    validate_conversation_graph,
    validate_graph_edges,
    validate_mapping_tree_projection,
)
from cics.provenance.identity import edge_id, node_id


DOCUMENT_ID = "doc_" + "b" * 64


def make_node(
    native_id: str,
    *,
    parent: str | None = None,
    children: list[str] | None = None,
    message: str | None = None,
) -> dict:
    return {
        "node_id": node_id(DOCUMENT_ID, native_id),
        "document_id": DOCUMENT_ID,
        "native_node_id": native_id,
        "parent_node_id": (
            node_id(DOCUMENT_ID, parent) if parent is not None else None
        ),
        "child_node_ids": [
            node_id(DOCUMENT_ID, child)
            for child in (children or [])
        ],
        "message_id": message,
    }


def make_graph(current: str | None = None) -> dict:
    return {
        "document_id": DOCUMENT_ID,
        "current_node_id": (
            node_id(DOCUMENT_ID, current) if current is not None else None
        ),
    }


def make_message(identifier: str = "msg_" + "f" * 64) -> dict:
    return {
        "message_id": identifier,
        "document_id": DOCUMENT_ID,
    }


def make_endpoint(
    native_id: str,
    *,
    status: str = "resolved",
    resolved_id: str | None = None,
    candidates: list[str] | None = None,
) -> dict:
    return {
        "native_node_id": native_id,
        "node_id": (
            resolved_id
            if resolved_id is not None
            else node_id(DOCUMENT_ID, native_id)
            if status == "resolved"
            else None
        ),
        "resolution_status": status,
        "candidate_node_ids": candidates or [],
    }


def make_edge(
    source_native_id: str,
    target_native_id: str,
    *,
    source_endpoint: dict | None = None,
    target_endpoint: dict | None = None,
    ordinal: int = 0,
    relationship_type: str = "reply",
    native_edge_id: str | None = None,
) -> dict:
    source_locator = {
        "path": f"conversation.edges[{ordinal}]",
    }

    identifier = edge_id(
        DOCUMENT_ID,
        relationship_type=relationship_type,
        source_native_node_id=source_native_id,
        target_native_node_id=target_native_id,
        source_locator=source_locator,
        edge_ordinal=ordinal,
        native_edge_id=native_edge_id,
    )

    return {
        "edge_id": identifier,
        "document_id": DOCUMENT_ID,
        "relationship_type": relationship_type,
        "source_endpoint": source_endpoint or make_endpoint(source_native_id),
        "target_endpoint": target_endpoint or make_endpoint(target_native_id),
        "edge_ordinal": ordinal,
        "source_locator": source_locator,
        "parser_id": "test-parser",
        "parser_version": "1.0",
        **(
            {"native_edge_id": native_edge_id}
            if native_edge_id is not None
            else {}
        ),
    }


def validate(
    nodes: list[dict],
    messages: list[dict] | None = None,
    current: str | None = None,
) -> None:
    validate_conversation_graph(
        make_graph(current),
        nodes,
        messages or [],
    )


def validate_tree(
    nodes: list[dict],
    messages: list[dict] | None = None,
    current: str | None = None,
) -> None:
    validate_mapping_tree_projection(
        make_graph(current),
        nodes,
        messages or [],
    )


# General graph integrity


def test_accepts_single_root_without_message() -> None:
    validate([make_node("root")])


def test_accepts_branching_graph_with_ordered_children() -> None:
    nodes = [
        make_node("root", children=["left", "right"]),
        make_node("left", parent="root"),
        make_node("right", parent="root"),
    ]

    validate(nodes, current="right")


def test_accepts_node_with_message_and_message_less_nodes() -> None:
    message_id = "msg_" + "f" * 64
    nodes = [
        make_node("root", children=["child"]),
        make_node("child", parent="root", message=message_id),
    ]

    validate(nodes, [make_message(message_id)])


def test_accepts_multiple_roots_in_general_graph() -> None:
    validate([
        make_node("root-a"),
        make_node("root-b"),
    ])


def test_accepts_cycles_in_general_graph() -> None:
    nodes = [
        make_node("node-a", parent="node-b", children=["node-b"]),
        make_node("node-b", parent="node-a", children=["node-a"]),
    ]

    validate(nodes)


def test_general_graph_does_not_require_parent_child_projection() -> None:
    nodes = [
        make_node("root"),
        make_node("child", parent="missing"),
    ]

    validate(nodes)


def test_rejects_node_from_another_document() -> None:
    node = make_node("root")
    node["document_id"] = "doc_" + "c" * 64

    with pytest.raises(GraphValidationError, match="belongs to document"):
        validate([node])


def test_rejects_noncanonical_node_identity() -> None:
    node = make_node("root")
    node["node_id"] = "node_" + "a" * 64

    with pytest.raises(GraphValidationError, match="canonical identity"):
        validate([node])


def test_rejects_missing_message_reference() -> None:
    nodes = [
        make_node("root", message="msg_" + "f" * 64),
    ]

    with pytest.raises(GraphValidationError, match="missing message"):
        validate(nodes)


def test_rejects_message_from_another_document() -> None:
    message = make_message()
    message["document_id"] = "doc_" + "c" * 64

    with pytest.raises(GraphValidationError, match="belongs to document"):
        validate([make_node("root")], [message])


def test_rejects_missing_current_node() -> None:
    with pytest.raises(GraphValidationError, match="current_node_id"):
        validate([make_node("root")], current="missing")


def test_rejects_message_referenced_by_multiple_nodes() -> None:
    message_id = "msg_" + "f" * 64
    nodes = [
        make_node("root", message=message_id),
        make_node("child", message=message_id),
    ]

    with pytest.raises(
        GraphValidationError,
        match="referenced by multiple graph nodes",
    ):
        validate(nodes, [make_message(message_id)])


def test_accepts_empty_graph_without_current_node() -> None:
    validate([])


def test_rejects_empty_graph_with_current_node() -> None:
    with pytest.raises(GraphValidationError, match="empty graph"):
        validate([], current="missing")


# Mapping-tree projection integrity


def test_accepts_valid_mapping_tree() -> None:
    nodes = [
        make_node("root", children=["left", "right"]),
        make_node("left", parent="root"),
        make_node("right", parent="root"),
    ]

    validate_tree(nodes, current="right")


def test_rejects_missing_parent() -> None:
    node = make_node("child", parent="missing")

    with pytest.raises(GraphValidationError, match="missing parent"):
        validate_tree([node])


def test_rejects_missing_child() -> None:
    node = make_node("root", children=["missing"])

    with pytest.raises(GraphValidationError, match="missing child"):
        validate_tree([node])


def test_rejects_nonreciprocal_parent_child_relationship() -> None:
    nodes = [
        make_node("root"),
        make_node("child", parent="root"),
    ]

    with pytest.raises(GraphValidationError, match="does not list node"):
        validate_tree(nodes)


def test_rejects_multiple_roots() -> None:
    nodes = [
        make_node("root-a"),
        make_node("root-b"),
    ]

    with pytest.raises(GraphValidationError, match="exactly one root"):
        validate_tree(nodes)


def test_rejects_self_parent_and_self_child() -> None:
    node = make_node("root")
    node["parent_node_id"] = node["node_id"]
    node["child_node_ids"] = [node["node_id"]]

    with pytest.raises(GraphValidationError):
        validate_tree([node])


def test_rejects_disconnected_nodes() -> None:
    nodes = [
        make_node("root"),
        make_node(
            "isolated-a",
            parent="isolated-b",
            children=["isolated-b"],
        ),
        make_node(
            "isolated-b",
            parent="isolated-a",
            children=["isolated-a"],
        ),
    ]

    with pytest.raises(GraphValidationError, match="not reachable"):
        validate_tree(nodes)


def test_accepts_deep_mapping_tree_without_recursion_failure() -> None:
    depth = 1200
    nodes = [
        make_node(
            f"deep-{index}",
            parent=f"deep-{index - 1}" if index > 0 else None,
            children=[f"deep-{index + 1}"] if index < depth - 1 else [],
        )
        for index in range(depth)
    ]

    validate_tree(nodes)


# Explicit graph-edge integrity


def test_accepts_resolved_graph_edge() -> None:
    nodes = [
        make_node("root"),
        make_node("child"),
    ]
    edges = [make_edge("root", "child")]

    validate_graph_edges(make_graph(), nodes, [], edges)


def test_accepts_unresolved_graph_edge_endpoint() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "missing",
            target_endpoint=make_endpoint(
                "missing",
                status="unresolved",
            ),
        )
    ]

    validate_graph_edges(make_graph(), nodes, [], edges)


def test_accepts_ambiguous_graph_edge_endpoint() -> None:
    nodes = [
        make_node("root"),
        make_node("candidate-a"),
        make_node("candidate-b"),
    ]
    edges = [
        make_edge(
            "root",
            "ambiguous-native-id",
            target_endpoint=make_endpoint(
                "ambiguous-native-id",
                status="ambiguous",
                candidates=[
                    node_id(DOCUMENT_ID, "candidate-a"),
                    node_id(DOCUMENT_ID, "candidate-b"),
                ],
            ),
        )
    ]

    validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_resolved_endpoint_referencing_missing_node() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "missing",
            target_endpoint=make_endpoint(
                "missing",
                resolved_id=node_id(DOCUMENT_ID, "missing"),
            ),
        )
    ]

    with pytest.raises(GraphValidationError, match="references missing node"):
        validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_ambiguous_endpoint_without_candidates() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "ambiguous",
            target_endpoint=make_endpoint(
                "ambiguous",
                status="ambiguous",
            ),
        )
    ]

    with pytest.raises(GraphValidationError, match="must preserve candidate"):
        validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_ambiguous_endpoint_with_missing_candidate() -> None:
    nodes = [make_node("root")]
    edges = [
        make_edge(
            "root",
            "ambiguous",
            target_endpoint=make_endpoint(
                "ambiguous",
                status="ambiguous",
                candidates=[node_id(DOCUMENT_ID, "missing")],
            ),
        )
    ]

    with pytest.raises(GraphValidationError, match="missing candidate node"):
        validate_graph_edges(make_graph(), nodes, [], edges)


def test_rejects_duplicate_edge_identity() -> None:
    nodes = [
        make_node("root"),
        make_node("child"),
    ]
    edge = make_edge("root", "child")

    with pytest.raises(GraphValidationError, match="Duplicate edge_id"):
        validate_graph_edges(make_graph(), nodes, [], [edge, edge])

## Assistant

The implementation is generally well separated and already covers most of the graph contract:

- `validate_conversation_graph()` enforces document-scoped node/message references and canonical node identity without imposing tree topology.
- `validate_mapping_tree_projection()` adds the strict single-root, reciprocal-parent/child, reachability, and acyclicity rules only when explicitly requested.
- `validate_graph_edges()` preserves unresolved and ambiguous endpoints while checking resolved references and canonical edge identity.
- The parser calls schema validation before these graph validators, matching their documented assumption that record shapes have already been checked.

I see no justification for weakening the general graph rules or merging the tree projection into them. I'm checking the identity and endpoint semantics against the actual schemas and contract text before deciding whether any integrity gaps are real.

The graph validator review is not complete yet. The next critical checks are:

1. Whether ambiguous candidates are actually valid candidates for the endpoint's native ID.
2. Whether edge fallback identity is validated independently of traversal order.
3. Whether message records require canonical identity checks beyond uniqueness and document membership.
4. Whether cross-manifest validation exists outside the graph module.

My inspection command ran outside your repository, so it did not retrieve those files. Run this targeted command in your CICS Konsole:

```bash id="t8x5fm"
printf '%s\n' '--- IDENTITY ---'; sed -n '1,220p' src/cics/provenance/identity.py; printf '%s\n' '--- EDGE SCHEMA ---'; cat schemas/graph_edge_record_v1.json; printf '%s\n' '--- MESSAGE SCHEMA ---'; cat schemas/message_record_v1.json; printf '%s\n' '--- CONTRACT FILES ---'; find . -maxdepth 3 -type f \( -iname '*.md' -o -iname '*.rst' \) | sort
```

I'll continue from those results and keep the review moving.

## User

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
--- EDGE SCHEMA ---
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
--- MESSAGE SCHEMA ---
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
--- CONTRACT FILES ---
./docs/reconstruction/CICS_ARCHITECTURE_RECONSTRUCTION.md
./docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
./docs/reconstruction/CICS_COMPONENT_CONSOLIDATION_MATRIX.md
./docs/reconstruction/CICS_EVIDENCE_INDEX.md
./docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md
./docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
./docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md
./docs/reconstruction/CICS_PROJECT_RECONSTRUCTION.md
./docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md
./docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
./extracted_chats/CICS Coding Corpus Expansion_69bcc699-89e0-83e8-9fcc-6e6995bdeb8c.md
./extracted_chats/CICS - IMP - Execution _ Debug _ “Do the Work”_69b21333-ddec-832e-b489-1650953c426b.md
./extracted_chats/CICS Index Continuation_69b2470e-8fdc-832e-800f-c0f8c7130db8.md
./extracted_chats/CICS Phase 1 Setup_69bb51e9-ac90-832c-871a-447459aa89d6.md
./extracted_chats/CICS Project Index_69b0bb5b-6c78-832c-b272-8d3e77bdc5c1.md
./extracted_chats/CICS RAG Node chat chunking_69b62acb-5f80-8325-b28f-a01953307b98.md
./extracted_chats/CICS RAG Node Setup_69b4a8bb-34b8-8333-9a93-201b9988fba0.md
./extracted_chats/CICS RAG Node Setup b_69b56b7d-c208-8329-97c1-e0d78425752e.md
./extracted_chats/Classification Pass Pipeline_69bea2dd-c888-83e8-be85-f1f819f51527.md
./extracted_chats/Coding RAG Milestone_69bc8fd2-9f5c-83e8-9dd9-4713e7824673.md
./extracted_chats/Collaboration Hub Design_69bb2dda-d60c-8326-93b3-aa73877771d0.md
./extracted_chats/Engineering RAG Build_69bec071-1168-83e8-8f5a-e6fca34a16d1.md
./extracted_chats/Engineering RAG Corpus Completion_69bf3e95-d35c-83e8-a5e9-ae3479771eea.md
./extracted_chats/Engineering RAG Handoff_69bfeaff-5358-83e8-aea1-26390283e35a.md
./extracted_chats/Engineering RAG Hand-off_69c09dec-314c-83e8-a533-a5c92725c2f3.md
./extracted_chats/Engineering RAG Progress_69bf2afe-ee80-83e8-8785-440ebdf877e0.md
./extracted_chats/Hand-off Amendment Update_69c010c3-4b2c-83e8-a654-15441f81c9e8.md
./extracted_chats/Hand-off Instructions and Scope_69c669b7-1598-83e8-aae8-e6ff223da8eb.md
./extracted_chats/Hand-Off Validation_69b58586-f6a4-8330-83ce-557f2d7b2588.md
./extracted_chats/IMP chat verification strategy_69c5bf1e-be74-83e8-b1c1-b0fbb928dc18.md
./extracted_chats/Knowledge Infrastructure Handoff_69bdfadd-ae30-83e8-ad53-3c30ac6c3ca4.md
./extracted_chats/Multi-AI Collaboration Setup_69b9c72a-54f0-832d-80b8-189ecc2bdcf1.md
./extracted_chats/Phase 1 Cluster Roles_69ba0236-5954-832a-9718-12f6940a81dd.md
./extracted_chats/Project Analysis Request_6a6e4ad4-4b8c-83e8-8b04-da656890bf5d.md
./extracted_chats/Self-Optimizing AI Pipeline_69c0afb5-60e8-83e8-a627-52be3a39ee88.md
./extracted_chats/Spin Up Environment_69c84495-ae84-83e8-bef0-78900ac6af65.md
./extracted_chats/System Scale Evolution_69bfeda2-d41c-83e8-bb67-bba32f922161.md
./extracted_chats/System State Overview_69be0ff9-9160-83e8-8202-f673a2ecf059.md
./.pytest_cache/README.md
./README.md

## Assistant

The identity code confirms an important distinction: `edge_ordinal` is still passed into `edge_id()` for input validation, but it is excluded from the fallback identity projection. That matches the contract's rule that ordinal preserves source order and is not identity.

Two areas deserve contract-level scrutiny before any code change:

- **Ambiguous endpoints:** the validator checks that candidate IDs exist, but not whether those candidates satisfy the contract's definition of ambiguity.
- **Message identity:** graph validation checks message uniqueness, document membership, and node references, but does not recompute each message's canonical ID from its native ID or source locator.

I won't add either rule until the contract establishes the intended identity and candidate semantics.My local execution environment does not contain your mounted repository, so I can't read those contract files directly. The next step is a targeted contract search in your Konsole:

```bash
rg -n -C 6 "message_id|native_message_id|ambiguous|candidate_node_ids|edge_ordinal|edge_id|cross-manifest|manifest integrity" docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md
```

This should settle whether the two suspected gaps are genuine. After that, I'll move directly to the corpus-manifest inventory rather than spending more time on already-covered graph cases.

## User

docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
61-- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (\`src\_\`, \`doc\_\`, \`msg\_\`, \`node\_\`, \`edge\_\`, \`chk\_\`, \`emb\_\
\`, \`art\_\`, \`ent\_\`); \
62-- content hashes serialized separately from logical IDs; \
63-- no required machine-specific absolute path field; \
64-- timestamps, where present, use UTC RFC 3339 / ISO-8601 form; \
65-- arrays whose order is semantically meaningful preserve order explicitly; \
66-- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing; \
67:- nullable fields are explicit rather than represented by missing/**ambiguous** sentinel strings; \
68-- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation. \
69- \
70-A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change. \
71- \
72-## 4. Canonical serialization and manifest hashing \
73- \
\-- \
94-Filesystem path sorting is rejected as canonical ordering. \
95- \
96-For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required: \
97- \
98-- source manifest: \`source_id\`; \
99-- document manifest: \`document_id\`; \
100:- message manifest: \`(document_id, source_order, **message_id**)\`; \
101-- chunk manifest: \`(document_id, chunk_ordinal, chunk_id)\`; \
102-- embedding manifest: \`row_index\` after validating that each row explicitly names its \`chunk_id\`; \
103-- entity registry: \`entity_id\`. \
104- \
105-\`source_order\`, \`chunk_ordinal\`, and \`row_index\` are operational sequence fields. They never replace canonical identity. \
106- \
\-- \
193- \
194-### Required fields \
195- \
196-\`\`\`text \
197-schema_id \
198-schema_version \
199:**message_id** \
200-document_id \
201-source_order \
202-role \
203-content \
204-content_hash \
205-source_locator \
\-- \
207-parser_version \
208-\`\`\` \
209- \
210-### Optional fields \
211- \
212-\`\`\`text \
213:**native_message_id** \
214-created_at \
215-author_name \
216-content_type \
217:parent\_**message_id** \
218-branch_id \
219-metadata \
220-\`\`\` \
221- \
222-### Semantics \
223- \
\-- \
273-schema_version \
274-node_id \
275-document_id \
276-native_node_id \
277-parent_node_id \
278-child_node_ids \
279:**message_id** \
280-source_locator \
281-parser_id \
282-parser_version \
283-\`\`\` \
284- \
285-\*\*Optional fields\*\* \
\-- \
290- \
291-\*\*Semantics\*\* \
292- \
293-- \`node_id\` is the canonical document-scoped node identity. \
294-- \`native_node_id\` preserves the native graph-node identifier. \
295-- \`parent_node_id\` and \`child_node_ids\` preserve the source mapping's parent/child projection where that projection is directly available. \
296:- \`**message_id**\` identifies the independently normalized message associated with the node, or is null for structural nodes. \
297-- Parent/child fields are a projection, not a universal substitute for all graph relationships. \
298-- A node may exist without a message. A message remains independently addressable. \
299- \
300-#### 8.3 \`graph_edge_record_v1\` \
301- \
302-One edge record preserves each explicitly observed native relationship between graph endpoints. Edge records are separate from node records so relations\
hips can retain their own type, source locator, ordering, and resolution state. \
303- \
304-\*\*Required fields\*\* \
305- \
306-\`\`\`text \
307-schema_id \
308-schema_version \
309:**edge_id** \
310-document_id \
311-relationship_type \
312-source_endpoint \
313-target_endpoint \
314:**edge_ordinal** \
315-source_locator \
316-parser_id \
317-parser_version \
318-\`\`\` \
319- \
320-\*\*Optional fields\*\* \
321- \
322-\`\`\`text \
323:native\_**edge_id** \
324-metadata \
325-\`\`\` \
326- \
327-Each endpoint is an object with: \
328- \
329-\`\`\`text \
330-native_node_id \
331-node_id \
332-resolution_status \
333:**candidate_node_ids** \
334-\`\`\` \
335- \
336-Endpoint semantics: \
337- \
338-- \`native_node_id\` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails. \
339-- \`node_id\` is the canonical graph-node ID when resolution is unique; otherwise it is null. \
340:- \`resolution_status\` is one of \`resolved\`, \`unresolved\`, or \`**ambiguous**\`. \
341:- \`**candidate_node_ids**\` preserves candidate canonical node IDs when resolution is **ambiguous**; it is empty for resolved or unresolved endpoints. \
342:- An unresolved or **ambiguous** endpoint does not invalidate or delete the edge. \
343-- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
344:- \`**edge_ordinal**\` preserves deterministic source order within the containing document and is not identity. \
345:- \`**edge_id**\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relations\
hip locator and ordinal when it is not. \
346- \
347-The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source form\
ats that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constr\
aints apply only to a declared tree projection/profile. \
348- \
349- \
350-## 9. Source/document/message/graph manifests \
351- \
\-- \
366- \
367-- \`sources_manifest.jsonl\` registers original source objects. \
368-- \`documents_manifest.jsonl\` identifies canonical logical documents derived from registered sources. \
369-- \`messages_manifest.jsonl\` contains normalized message records. \
370-- \`conversation_graphs_manifest.jsonl\` contains one graph envelope per document with graph topology. \
371-- \`graph_nodes_manifest.jsonl\` contains every native graph node, including nodes without messages. \
372:- \`graph_edges_manifest.jsonl\` contains every explicitly observed relationship, including relationships with unresolved or **ambiguous** endpoints. \
373- \
374-A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topo\
logy and relationships observed in the source. \
375- \
376-### Manifest metadata \
377- \
378-Each manifest includes a companion metadata record or sidecar containing at least: \
\-- \
389-input_manifest_refs \
390-policy_hash \
391-\`\`\` \
392- \
393-For the source manifest, \`input_manifest_refs\` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstrea\
m manifest IDs/hashes. \
394- \
395:The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The \
graph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the messa\
ge manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and **ambiguous** endpoint evidence remains in the edge reco\
rd. \
396- \
397-## 10. \`chunk_record_v1\` \
398- \
399-A chunk record is the canonical handoff between normalized source content and embedding generation. \
400- \
401-### Required fields \
\-- \
428- \
429-### \`source_spans\` \
430- \
431-\`source_spans\` is an ordered, non-empty array. Each span contains: \
432- \
433-\`\`\`text \
434:**message_id** \
435-start_offset \
436-end_offset \
437-\`\`\` \
438- \
439-For non-message source formats, a future schema version may permit a typed document/source-unit span object. The v1 chat path uses message IDs. \
440- \
\-- \
588-\`\`\` \
589- \
590-### Optional fields \
591- \
592-\`\`\`text \
593-source_id \
594:**message_id**s \
595-section \
596-language \
597-entity_refs \
598-chunk_ordinal \
599-metadata \
600-\`\`\` \
\-- \
892- \
893-- The source manifest is the registration boundary. \
894-- The document manifest references the source manifest. \
895-- The message manifest references the document manifest. \
896-- The conversation-graph manifest references the document manifest. \
897-- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest. \
898:- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/**amb**\
**iguous** endpoints retain native identifiers and resolution evidence. \
899-- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not manda\
tory for source formats without graph topology. \
900-- The embedding manifest references the chunk manifest. \
901-- Vector build receipts and payloads reference their corresponding embedding and chunk builds. \
902- \
903-Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstrea\
m manifest. \
904- \
\-- \
942-- Every non-null graph current-node reference resolves to a node in the same document. \
943-- Every non-null graph-node message reference resolves to a message in the same document; a message is associated with at most one graph node within a d\
ocument. \
944-- For the declared ChatGPT mapping-tree projection, every non-null parent and child reference resolves within the same document, parent/child references\
&#x20;are reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles. \
945-- Those single-root/acyclic constraints apply only to the mapping-tree projection. They are not universal constraints on graph-edge records. \
946-- Every graph-edge record references an existing document and graph envelope. \
947-- Every resolved graph-edge endpoint references a graph node in the same document. \
948:- A resolved endpoint has a non-null \`node_id\` and no candidate list; an unresolved endpoint has a null \`node_id\` and no candidates; an **ambiguous** endpoi\
nt has a null \`node_id\` and retains its candidate node IDs. \
949:- Unresolved and **ambiguous** graph-edge endpoints remain valid preserved evidence and must not be rejected or discarded solely because they do not resolve\
. \
950-- Every chunk source span references an existing message/source unit. \
951-- Every embedding record references an existing chunk. \
952-- Every vector payload references an existing chunk and embedding build. \
953-- Every artifact event references an existing artifact. \
954-- Entity relationships reference known entities or explicitly permitted external references. \
955- \
\-- \
1071-## 29. Acceptance gate \
1072- \
1073-The schema/manifest contract is considered consolidated when canonical implementation obeys all of the following: \
1074- \
1075-- source, document, message, graph-node, graph-edge, and chunk identities are explicit fields; \
1076-- graph-node records preserve structural nodes independently of message records; \
1077:- graph-edge records preserve observed relationship types and unresolved/**ambiguous** endpoints; \
1078-- tree-only constraints are applied only to an explicitly selected mapping-tree projection; \
1079-- no canonical record requires an absolute machine path; \
1080-- every derived stage identifies the upstream manifest/build it consumed; \
1081-- manifest hashing uses canonical serialized bytes; \
1082-- record order is canonical and independent of filesystem path order; \
1083-- chunk records preserve message/source spans and content hash; \
\-- \
1088-- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions; \
1089-- full structural, referential, sequence, and integrity validation exists before downstream processing; \
1090-- runtime locators/state remain separate from portable manifests. \
1091- \
1092-### Graph implementation status \
1093- \
1094:The current \`validate_conversation_graph\` implementation validates a strict, resolved parent/child tree projection: one root, reciprocal parent/child r\
eferences, complete reachability, and no cycles. It does not yet validate the general graph-edge record family or unresolved/**ambiguous** endpoints. The graph-\
edge schema, document-scoped edge identity helper, and schema tests now exist. Parser emission of graph-edge records and an edge-integrity validator remain \
unimplemented. Full export-domain graph preservation and the source-promotion gate remain blocked until those pieces exist and are tested. \
1095- \
1096-## 30. Gate after this document \
1097- \
1098-With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin \*\*controlled source promotion\*\* \
from the KEEP/ADAPT donor set. \
1099- \
1100-Promotion must still follow dependency order: \
&#x20;\
docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md \
131-The graph-node identity represents the source-format topology object, whether or not that node contains a message. \
132- \
133-Graph-node identity must not be derived from message identity. A graph node may have no message, and a message is not itself the graph node. \
134- \
135-### B. Message identity \
136- \
137:Where the input format exposes stable native message IDs, CICS preserves them through the canonical \`**message_id**\` namespace, scoped to the containing doc\
ument. \
138- \
139-Conceptually: \
140- \
141:    **message_id** = BLAKE3(document_id + NUL + **native_message_id**) \
142- \
143-A message contained by a graph node retains its own identity independently of the containing node. \
144- \
145-Within a single document, a message may be referenced by at most one graph node. Native message or node IDs may be reused by different documents; docume\
nt-scoped canonical identities must prevent cross-document collisions. \
146- \
147-If no native message identifier exists, the fallback locator must be a deterministic source-unit locator established by the parser contract. It must not\
&#x20;use the output file path. \
148- \
149-### C. Graph-edge identity \
150- \
151:Each preserved graph relationship has a canonical \`**edge_id**\` in the \`edge\_\` namespace, scoped to its containing document. \
152- \
153-Conceptually: \
154- \
155:    **edge_id** = BLAKE3(document_id + NUL + canonical\_**edge_id**entity) \
156- \
157-The canonical edge identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship lo\
cator together with the source ordinal, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the\
&#x20;order in which files happen to be enumerated. \
158- \
159-Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original\
&#x20;relationship evidence remain preserved. \
160- \
161-### D. Content integrity \
&#x20;\
docs/reconstruction/CICS_EXPORT_DOMAIN_MODEL.md \
29-### 2.3 Relationship preservation \
30-- Preserve conversation graph topology. \
31-- Preserve relationships between messages, references, assets, and source artifacts. \
32-- Do not infer relationships solely from chronological proximity, filenames, or similar content. \
33- \
34-### 2.4 Explicit uncertainty \
35:- Represent missing, unresolved, **ambiguous**, and partially resolved information explicitly. \
36-- Retain the evidence supporting inferred or corroborated relationships. \
37-- Never represent an inference as a directly observed source fact. \
38- \
39-### 2.5 Reproducibility \
40-- Normalization must be deterministic and idempotent. \
41-- Parser identity and version must be recorded. \
\-- \
425- \
426-1. Archive members can be enumerated and located reproducibly. \
427-2. Conversation records can be reconstructed from native source records. \
428-3. Message nodes and graph relationships can be compared against the original graph. \
429-4. Structural reference occurrences are preserved and traceable. \
430-5. Native asset, library, index, and payload identities remain distinct. \
431:6. Unresolved and **ambiguous** references remain represented. \
432-7. Payload fingerprints are reproducible. \
433-8. Declared and detected formats are independently retained. \
434-9. Derived documents and chunks can be regenerated without modifying source records. \
435-10. Validation failures and unsupported structures are reported explicitly. \
436- \
437-Acceptance must be based on reproducible tests, not on successful execution alone.\
&#x20;\
&#x20;

## Assistant

The contract search resolves the message-identity question, and it exposes a documentation conflict that needs to be fixed before we treat edge identity as settled.

- **Messages:** stable `native_message_id` is the preferred identity input; otherwise the parser must supply a deterministic source-unit locator. The current `message_id()` helper supports either, but we still need to verify the parser actually selects the correct input.
- **Edges:** the schema/manifest contract says `edge_ordinal` is not identity, while the identity/configuration contract says the fallback identity includes the source ordinal. Those statements conflict. The current implementation follows the former. We should not silently change code to satisfy one document while the other remains authoritative.

The endpoint contract establishes that ambiguous endpoints retain candidate node IDs, but it does not explicitly state that each candidate's native ID must equal the endpoint's native ID. I would not add that check without a stronger definition of candidate resolution.

Run this next command to verify parser behavior and the exact edge-validation implementation:

```bash
printf '%s\n' '--- MESSAGE ID GENERATION ---'
rg -n -C 8 'message_id\(|native_message_id|source_locator' src/cics/ingestion/chatgpt_export.py
printf '%s\n' '--- EDGE VALIDATION ---'
sed -n '100,300p' src/cics/graph/validation.py
printf '%s\n' '--- EDGE ID CONTRACT CONTEXT ---'
sed -n '135,165p' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
sed -n '336,350p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

The next implementation decision depends on those results. In particular, the two contract statements need reconciliation: either ordinal participates in fallback edge identity, or it is strictly ordering metadata. The current implementation and regression test choose the latter.

## User

\--- MESSAGE ID GENERATION --- \
245-    document_record = { \
246-        "schema_id": "cics.document_record.v1", \
247-        "schema_version": 1, \
248-        "document_id": document_identifier, \
249-        "source_id": source_identifier, \
250-        "document_type": "chatgpt_conversation", \
251-        "parser_id": PARSER_ID, \
252-        "parser_version": PARSER_VERSION, \
253:        "**source_locator**": { \
254-            "locator_type": "conversation", \
255-            "value": conversation_id, \
256-        }, \
257-        "native_document_id": conversation_id, \
258-        "title": data.get("title", ""), \
259-        "metadata": { \
260-            "content_projection_policy": CONTENT_PROJECTION_POLICY, \
261-        }, \
\-- \
265-        native_id: node_id(document_identifier, native_id) \
266-        for native_id in mapping \
267-    } \
268- \
269-    message_ids: dict[str, str] = {} \
270-    for native_id, node in mapping.items(): \
271-        message = node.get("message") \
272-        if isinstance(message, dict): \
273:            **native_message_id** = message.get("id") \
274-            locator = ( \
275:                **native_message_id** \
276:                if isinstance(**native_message_id**, str) and **native_message_id** \
277-                else native_id \
278-            ) \
279:            message_ids[native_id] = **message_id(**&#x64;ocument_identifier, locator) \
280- \
281-    message_records = [] \
282-    message_by_native_node: dict[str, dict[str, Any]] = {} \
283-    role_counts: Counter[str] = Counter() \
284-    content_type_counts: Counter[str] = Counter() \
285- \
286-    message_order = 0 \
287-    for native_id in ordered_native_ids: \
\-- \
324-            "schema_id": "cics.message_record.v1", \
325-            "schema_version": 1, \
326-            "message_id": message_ids[native_id], \
327-            "document_id": document_identifier, \
328-            "source_order": message_order, \
329-            "role": role, \
330-            "content": projected_content, \
331-            "content_hash": blake3_hex(projected_content.encode("utf-8")), \
332:            "**source_locator**": { \
333-                "locator_type": "conversation_mapping_node", \
334-                "value": native_id, \
335-            }, \
336-            "parser_id": PARSER_ID, \
337-            "parser_version": PARSER_VERSION, \
338:            "**native_message_id**": message.get("id", native_id), \
339-            "content_type": content_type, \
340-            "parent_message_id": parent_message_id, \
341-            "metadata": { \
342-                "author": author, \
343-                "recipient": message.get("recipient"), \
344-                "channel": message.get("channel"), \
345-                "status": message.get("status"), \
346-                "weight": message.get("weight"), \
\-- \
393-                node_ids[parent_native_id] \
394-                if parent_native_id not in (None, "") \
395-                else None \
396-            ), \
397-            "child_node_ids": [ \
398-                node_ids[child] for child in native_node.get("children", []) \
399-            ], \
400-            "message_id": message_ids.get(native_id), \
401:            "**source_locator**": { \
402-                "locator_type": "conversation_mapping_node", \
403-                "value": native_id, \
404-            }, \
405-            "parser_id": PARSER_ID, \
406-            "parser_version": PARSER_VERSION, \
407-            "metadata": { \
408-                "message_state": message_state, \
409-                "source_parent_value": parent_native_id, \
410-            }, \
411-        } \
412-        node_records.append(node_record) \
413- \
414-    edge_records = [] \
415-    edge_ordinal = 0 \
416-    for parent_native_id in ordered_native_ids: \
417-        for child_native_id in mapping[parent_native_id].get("children", []): \
418:            edge\_**source_locator** = { \
419-                "locator_type": "mapping_parent_child", \
420-                "value": json.dumps( \
421-                    { \
422-                        "parent_native_node_id": parent_native_id, \
423-                        "child_native_node_id": child_native_id, \
424-                    }, \
425-                    sort_keys=True, \
426-                    separators=(",", ":"), \
\-- \
430-            edge_records.append({ \
431-                "schema_id": "cics.graph_edge_record.v1", \
432-                "schema_version": 1, \
433-                "edge_id": edge_id( \
434-                    document_identifier, \
435-                    relationship_type="parent_child", \
436-                    source_native_node_id=parent_native_id, \
437-                    target_native_node_id=child_native_id, \
438:                    **source_locator**=edge\_**source_locator**, \
439-                    edge_ordinal=edge_ordinal, \
440-                ), \
441-                "document_id": document_identifier, \
442-                "relationship_type": "parent_child", \
443-                "source_endpoint": { \
444-                    "native_node_id": parent_native_id, \
445-                    "node_id": node_ids[parent_native_id], \
446-                    "resolution_status": "resolved", \
\-- \
448-                }, \
449-                "target_endpoint": { \
450-                    "native_node_id": child_native_id, \
451-                    "node_id": node_ids[child_native_id], \
452-                    "resolution_status": "resolved", \
453-                    "candidate_node_ids": [], \
454-                }, \
455-                "edge_ordinal": edge_ordinal, \
456:                "**source_locator**": edge\_**source_locator**, \
457-                "parser_id": PARSER_ID, \
458-                "parser_version": PARSER_VERSION, \
459-            }) \
460-            edge_ordinal += 1 \
461- \
462-    graph_record = { \
463-        "schema_id": "cics.conversation_graph_record.v1", \
464-        "schema_version": 1, \
465-        "document_id": document_identifier, \
466-        "current_node_id": ( \
467-            node_ids[current_native_id] if current_native_id is not None else None \
468-        ), \
469:        "**source_locator**": { \
470-            "locator_type": "conversation", \
471-            "value": conversation_id, \
472-        }, \
473-        "parser_id": PARSER_ID, \
474-        "parser_version": PARSER_VERSION, \
475-        "metadata": { \
476-            "root_node_id": node_ids[root_native_id], \
477-            "source_current_node": data.get("current_node"), \
\--- EDGE VALIDATION --- \
&#x20;           errors.append( \
&#x20;               f"Message {message_identifier!r} belongs to document " \
&#x20;               f"{message_document_id!r}, expected {document_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       if message_identifier in message_by_id: \
&#x20;           errors.append( \
&#x20;               f"Duplicate message_id: {message_identifier!r}" \
&#x20;           ) \
&#x20;       else: \
&#x20;           message_by_id[message_identifier] = message \
&#x20;\
&#x20;   referenced_message_ids: set[str] = set() \
&#x20;\
&#x20;   for node_identifier, node in node_by_id.items(): \
&#x20;       message_identifier = node.get("message_id") \
&#x20;\
&#x20;       if message_identifier is None: \
&#x20;           continue \
&#x20;\
&#x20;       if message_identifier not in message_by_id: \
&#x20;           errors.append( \
&#x20;               f"Node {node_identifier!r} references missing message " \
&#x20;               f"{message_identifier!r}" \
&#x20;           ) \
&#x20;       elif message_identifier in referenced_message_ids: \
&#x20;           errors.append( \
&#x20;               f"Message {message_identifier!r} is referenced by " \
&#x20;               "multiple graph nodes" \
&#x20;           ) \
&#x20;       else: \
&#x20;           referenced_message_ids.add(message_identifier) \
&#x20;\
&#x20;   current_node_id = graph_record.get("current_node_id") \
&#x20;   if current_node_id is not None and current_node_id not in node_by_id: \
&#x20;       errors.append( \
&#x20;           f"Graph current_node_id references missing node " \
&#x20;           f"{current_node_id!r}" \
&#x20;       ) \
&#x20;\
&#x20;   if not nodes and current_node_id is not None: \
&#x20;       errors.append("An empty graph cannot have a current_node_id") \
&#x20;\
&#x20;   if errors: \
&#x20;       raise GraphValidationError(errors) \
&#x20;\
&#x20;\
def validate_graph_edges( \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
&#x20;   edge_records: Iterable[Mapping[str, Any]], \
) -> None: \
&#x20;   """Validate explicit graph-edge identities and endpoint references. \
&#x20;\
&#x20;   Resolved endpoints must reference nodes in the same document. \
&#x20;   Unresolved endpoints are valid and preserve their observed native IDs. \
&#x20;   Ambiguous endpoints are valid and preserve their candidate node IDs. \
&#x20;\
&#x20;   This function does not impose tree topology or require endpoints to \
&#x20;   resolve successfully. \
&#x20;\
&#x20;   Record shape and field types are expected to have been validated against \
&#x20;   their JSON Schemas before this function is called. \
&#x20;   """ \
&#x20;   nodes = list(node_records) \
&#x20;   edges = list(edge_records) \
&#x20;\
&#x20;   validate_conversation_graph(graph_record, nodes, message_records) \
&#x20;\
&#x20;   document_id = graph_record["document_id"] \
&#x20;   node_by_id = { \
&#x20;       node["node_id"]\: node \
&#x20;       for node in nodes \
&#x20;   } \
&#x20;\
&#x20;   errors: list[str] = [] \
&#x20;   seen_edge_ids: set[str] = set() \
&#x20;\
&#x20;   for index, edge in enumerate(edges): \
&#x20;       edge_identifier = edge.get("edge_id") \
&#x20;       edge_document_id = edge.get("document_id") \
&#x20;       relationship_type = edge.get("relationship_type") \
&#x20;       source_endpoint = edge.get("source_endpoint", {}) \
&#x20;       target_endpoint = edge.get("target_endpoint", {}) \
&#x20;       source_native_id = source_endpoint.get("native_node_id") \
&#x20;       target_native_id = target_endpoint.get("native_node_id") \
&#x20;       source_locator = edge.get("source_locator") \
&#x20;       edge_ordinal = edge.get("edge_ordinal") \
&#x20;       native_edge_id = edge.get("native_edge_id") \
&#x20;\
&#x20;       if edge_document_id != document_id: \
&#x20;           errors.append( \
&#x20;               f"Edge {edge_identifier!r} belongs to document " \
&#x20;               f"{edge_document_id!r}, expected {document_id!r}" \
&#x20;           ) \
&#x20;\
&#x20;       try: \
&#x20;           expected_edge_id = make_edge_id( \
&#x20;               document_id, \
&#x20;               relationship_type=relationship_type, \
&#x20;               source_native_node_id=source_native_id, \
&#x20;               target_native_node_id=target_native_id, \
&#x20;               source_locator=source_locator, \
&#x20;               edge_ordinal=edge_ordinal, \
&#x20;               native_edge_id=native_edge_id, \
&#x20;           ) \
&#x20;           if edge_identifier != expected_edge_id: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} does not match its " \
&#x20;                   "canonical identity" \
&#x20;               ) \
&#x20;       except (TypeError, ValueError): \
&#x20;           errors.append( \
&#x20;               f"Edge at index {index} has invalid identity fields" \
&#x20;           ) \
&#x20;\
&#x20;       if edge_identifier in seen_edge_ids: \
&#x20;           errors.append(f"Duplicate edge_id: {edge_identifier!r}") \
&#x20;       else: \
&#x20;           seen_edge_ids.add(edge_identifier) \
&#x20;\
&#x20;       for endpoint_name, endpoint in ( \
&#x20;           ("source_endpoint", source_endpoint), \
&#x20;           ("target_endpoint", target_endpoint), \
&#x20;       ): \
&#x20;           native_id = endpoint.get("native_node_id") \
&#x20;           resolved_id = endpoint.get("node_id") \
&#x20;           status = endpoint.get("resolution_status") \
&#x20;           candidates = endpoint.get("candidate_node_ids", []) \
&#x20;\
&#x20;           if not isinstance(native_id, str) or not native_id: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} has an invalid " \
&#x20;                   f"{endpoint_name} native_node_id" \
&#x20;               ) \
&#x20;\
&#x20;           if status == "resolved": \
&#x20;               if resolved_id is None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} has a resolved " \
&#x20;                       f"{endpoint_name} without a node_id" \
&#x20;                   ) \
&#x20;               elif resolved_id not in node_by_id: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                       f"references missing node {resolved_id!r}" \
&#x20;                   ) \
&#x20;               else: \
&#x20;                   resolved_native_id = node_by_id[resolved_id].get( \
&#x20;                       "native_node_id" \
&#x20;                   ) \
&#x20;                   if resolved_native_id != native_id: \
&#x20;                       errors.append( \
&#x20;                           f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                           "native_node_id does not match its resolved node" \
&#x20;                       ) \
&#x20;\
&#x20;               if candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} resolved " \
&#x20;                       f"{endpoint_name} must not have candidates" \
&#x20;                   ) \
&#x20;\
&#x20;           elif status == "unresolved": \
&#x20;               if resolved_id is not None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} unresolved " \
&#x20;                       f"{endpoint_name} must have a null node_id" \
&#x20;                   ) \
&#x20;               if candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} unresolved " \
&#x20;                       f"{endpoint_name} must not have candidates" \
&#x20;                   ) \
&#x20;\
&#x20;           elif status == "ambiguous": \
&#x20;               if resolved_id is not None: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} ambiguous " \
&#x20;                       f"{endpoint_name} must have a null node_id" \
&#x20;                   ) \
&#x20;               if not candidates: \
&#x20;                   errors.append( \
&#x20;                       f"Edge {edge_identifier!r} ambiguous " \
&#x20;                       f"{endpoint_name} must preserve candidate node IDs" \
&#x20;                   ) \
&#x20;\
&#x20;               for candidate_id in candidates: \
&#x20;                   if candidate_id not in node_by_id: \
&#x20;                       errors.append( \
&#x20;                           f"Edge {edge_identifier!r} {endpoint_name} " \
&#x20;                           f"references missing candidate node " \
&#x20;                           f"{candidate_id!r}" \
&#x20;                       ) \
&#x20;\
&#x20;           else: \
&#x20;               errors.append( \
&#x20;                   f"Edge {edge_identifier!r} has an invalid " \
&#x20;                   f"{endpoint_name} resolution_status: {status!r}" \
&#x20;               ) \
\--- EDGE ID CONTRACT CONTEXT --- \
\### B. Message identity \
&#x20;\
Where the input format exposes stable native message IDs, CICS preserves them through the canonical \`message_id\` namespace, scoped to the containing documen\
t. \
&#x20;\
Conceptually: \
&#x20;\
&#x20;   message_id = BLAKE3(document_id + NUL + native_message_id) \
&#x20;\
A message contained by a graph node retains its own identity independently of the containing node. \
&#x20;\
Within a single document, a message may be referenced by at most one graph node. Native message or node IDs may be reused by different documents; document-s\
coped canonical identities must prevent cross-document collisions. \
&#x20;\
If no native message identifier exists, the fallback locator must be a deterministic source-unit locator established by the parser contract. It must not use\
&#x20;the output file path. \
&#x20;\
\### C. Graph-edge identity \
&#x20;\
Each preserved graph relationship has a canonical \`edge_id\` in the \`edge\_\` namespace, scoped to its containing document. \
&#x20;\
Conceptually: \
&#x20;\
&#x20;   edge_id = BLAKE3(document_id + NUL + canonical_edge_identity) \
&#x20;\
The canonical edge identity uses the native edge identifier when the source provides one. Otherwise it uses a deterministic source-local relationship locato\
r together with the source ordinal, relationship type, and the native source/target endpoint identifiers. It must not depend on an output path or on the ord\
er in which files happen to be enumerated. \
&#x20;\
Endpoint resolution state is not identity. Resolving an endpoint later must not change the edge's identity; the native endpoint identifiers and original rel\
ationship evidence remain preserved. \
&#x20;\
\### D. Content integrity \
&#x20;\
Message content hash is separate from message identity so metadata/content integrity can be checked without confusing edits or parser changes with object id\
entity. \
&#x20;\
\### E. Relationship preservation \
Endpoint semantics: \
&#x20;\
\- \`native_node_id\` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails. \
\- \`node_id\` is the canonical graph-node ID when resolution is unique; otherwise it is null. \
\- \`resolution_status\` is one of \`resolved\`, \`unresolved\`, or \`ambiguous\`. \
\- \`candidate_node_ids\` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints. \
\- An unresolved or ambiguous endpoint does not invalidate or delete the edge. \
\- \`relationship_type\` preserves the native relationship semantics; it must not be silently rewritten as parent/child. \
\- \`edge_ordinal\` preserves deterministic source order within the containing document and is not identity. \
\- \`edge_id\` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship \
locator and ordinal when it is not. \
&#x20;\
The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats \
that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constraint\
s apply only to a declared tree projection/profile. \
&#x20;\
&#x20;\
\## 9. Source/document/message/graph manifests\
&#x20;\
&#x20;

## Assistant

The parser review found a concrete inconsistency worth fixing: it chooses a valid fallback locator when `message["id"]` is missing, null, empty, or non-string, but later writes `message.get("id", native_id)` into `native_message_id`. If the key exists with `null` or `""`, the emitted record carries an invalid native ID even though its canonical `message_id` was generated from the fallback.

The intended behavior should be consistent: use a non-empty native string when present; otherwise use the deterministic mapping-node locator for identity, and do not emit an invalid `native_message_id`. This is a parser correctness issue, not a reason to add speculative graph-validation rules.Run this focused inspection:

```bash
sed -n '265,355p' src/cics/ingestion/chatgpt_export.py
rg -n -C 5 'native_message_id|message.*id|missing.*id|empty.*id|null.*id' tests/unit/test_chatgpt_export.py
```

I'll use the existing test structure to add regression coverage for missing, null, empty, and non-string native message IDs, then make one guarded parser patch. No unrelated graph changes.

## User

native_id: node_id(document_identifier, native_id) \
&#x20;       for native_id in mapping \
&#x20;   } \
&#x20;\
&#x20;   message_ids: dict[str, str] = {} \
&#x20;   for native_id, node in mapping.items(): \
&#x20;       message = node.get("message") \
&#x20;       if isinstance(message, dict): \
&#x20;           native_message_id = message.get("id") \
&#x20;           locator = ( \
&#x20;               native_message_id \
&#x20;               if isinstance(native_message_id, str) and native_message_id \
&#x20;               else native_id \
&#x20;           ) \
&#x20;           message_ids[native_id] = message_id(document_identifier, locator) \
&#x20;\
&#x20;   message_records = [] \
&#x20;   message_by_native_node: dict[str, dict[str, Any]] = {} \
&#x20;   role_counts: Counter[str] = Counter() \
&#x20;   content_type_counts: Counter[str] = Counter() \
&#x20;\
&#x20;   message_order = 0 \
&#x20;   for native_id in ordered_native_ids: \
&#x20;       node = mapping[native_id] \
&#x20;       message = node.get("message") \
&#x20;       if not isinstance(message, dict): \
&#x20;           continue \
&#x20;\
&#x20;       author = message.get("author") \
&#x20;       if not isinstance(author, dict): \
&#x20;           raise ChatGPTExportError( \
&#x20;               f"Message at node {native_id!r} has an invalid author object." \
&#x20;           ) \
&#x20;       role = author.get("role") \
&#x20;       if not isinstance(role, str) or not role: \
&#x20;           raise ChatGPTExportError( \
&#x20;               f"Message at node {native_id!r} has no valid author role." \
&#x20;           ) \
&#x20;\
&#x20;       content_object = message.get("content") \
&#x20;       if not isinstance(content_object, dict): \
&#x20;           raise ChatGPTExportError( \
&#x20;               f"Message at node {native_id!r} has no content object." \
&#x20;           ) \
&#x20;       content_type = content_object.get("content_type") \
&#x20;       if not isinstance(content_type, str) or not content_type: \
&#x20;           raise ChatGPTExportError( \
&#x20;               f"Message at node {native_id!r} has no valid content_type." \
&#x20;           ) \
&#x20;\
&#x20;       projected_content = \_content_projection(content_object) \
&#x20;       parent_native_id = node.get("parent") \
&#x20;       parent_message_id = ( \
&#x20;           message_ids.get(parent_native_id) \
&#x20;           if parent_native_id not in (None, "") \
&#x20;           else None \
&#x20;       ) \
&#x20;\
&#x20;       record = { \
&#x20;           "schema_id": "cics.message_record.v1", \
&#x20;           "schema_version": 1, \
&#x20;           "message_id": message_ids[native_id], \
&#x20;           "document_id": document_identifier, \
&#x20;           "source_order": message_order, \
&#x20;           "role": role, \
&#x20;           "content": projected_content, \
&#x20;           "content_hash": blake3_hex(projected_content.encode("utf-8")), \
&#x20;           "source_locator": { \
&#x20;               "locator_type": "conversation_mapping_node", \
&#x20;               "value": native_id, \
&#x20;           }, \
&#x20;           "parser_id": PARSER_ID, \
&#x20;           "parser_version": PARSER_VERSION, \
&#x20;           "native_message_id": message.get("id", native_id), \
&#x20;           "content_type": content_type, \
&#x20;           "parent_message_id": parent_message_id, \
&#x20;           "metadata": { \
&#x20;               "author": author, \
&#x20;               "recipient": message.get("recipient"), \
&#x20;               "channel": message.get("channel"), \
&#x20;               "status": message.get("status"), \
&#x20;               "weight": message.get("weight"), \
&#x20;               "end_turn": message.get("end_turn"), \
&#x20;               "update_time": message.get("update_time"), \
&#x20;               "source_create_time": message.get("create_time"), \
&#x20;               "source_content": content_object, \
&#x20;               "source_message_metadata": message.get("metadata"), \
&#x20;               "content_projection_policy": CONTENT_PROJECTION_POLICY, \
&#x20;           }, \
&#x20;       } \
&#x20;\
114- \
115- \
116-def test_message_order_follows_depth_first_native_child_order() -> None: \
117-    parsed = parse_fixture() \
118- \
119:    assert [r["**native_message_id**"] for r in parsed.message_records] == [ \
120-        "native-user-message", \
121-        "native-assistant-message", \
122-    ] \
123-    assert [r["source_order"] for r in parsed.message_records] == [0, 1] \
124:    assert parsed.**message_records[1]["parent_message_id**"] == ( \
125:        parsed.**message_records[0]["message_id**"] \
126-    ) \
127- \
128- \
129-def test_structural_nodes_preserve_absent_and_null_message_states() -> None: \
130-    parsed = parse_fixture()\
&#x20;\
&#x20;

## Assistant

Confirmed. The fix should preserve the actual native ID only when it is a non-empty string. Otherwise, `native_message_id` should be omitted from the record, while `message_id` continues using the deterministic mapping-node fallback.

I need the fixture construction code to write regression tests without changing unrelated parser behavior. Run:

```bash
sed -n '1,145p' tests/unit/test_chatgpt_export.py
```

Then I'll provide one guarded patch covering all four fallback cases.
