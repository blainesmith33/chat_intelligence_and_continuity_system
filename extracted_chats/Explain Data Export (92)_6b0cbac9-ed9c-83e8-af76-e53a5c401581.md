# Explain Data Export (92)

- Conversation ID: `6b0cbac9-ed9c-83e8-af76-e53a5c401581`
- Exported: 2026-12-08T22:12:01.703Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

That command failed while trying to remove `_split_oversized_message`. The helper is unused, so removing it is not necessary for the implementation. The earlier parts of the command may already have updated the exports and policy; let's verify those changes before modifying anything else.

Run this single command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -nE 'ChunkingError|build_chunk_records|chunking_policy_hash|strategy|boundary_preference|_split_oversized_message' src/cics/corpus/__init__.py src/cics/corpus/chunking_policy.py src/cics/corpus/chunking.py && .venv/bin/python -m pytest tests/unit/test_chunk_manifest.py tests/unit/test_chunking.py tests/unit/test_config.py -q && git diff --check
```

This checks the export and policy state, runs the affected tests, and checks patch whitespace.

## User

........................................................................                                                                             [100%] \
**72 passed** in 1.49s\
&#x20;\
&#x20;

## Assistant

The focused tests pass: **72 passed**. Proceed to the full test suite and repository checks.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -m pytest -q && git diff --check && git status --short
```

No commit. We’ll use the results to determine the next implementation step.

## User

.................................................................................................................................................... [ 56%] \
....................................................................................................................                                 [100%] \
**264 passed** in 6.25s \
&#x20;M src/cics/config/models.py \
&#x20;M src/cics/corpus/\_\_init\_\_.py \
&#x20;M src/cics/corpus/validation.py \
&#x20;M tests/unit/test_chunk_manifest.py \
&#x20;M tests/unit/test_config.py \
&#x20;M tests/unit/test_corpus_validation.py \
?? src/cics/corpus/chunking.py \
?? src/cics/corpus/chunking_policy.py \
?? tests/unit/test_chunking.py\
&#x20;\
&#x20;

## Assistant

The full suite is clean: **264 passed**, and `git diff --check` reported no whitespace errors. The working tree contains the expected chunking, policy, validation, configuration, and test changes. No commit has been made.

Next, verify that the new chunking API is usable through the public `cics.corpus` package—not just through its internal modules.

Run this single command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'from cics.corpus import ChunkingError, active_branch_messages, build_chunk_records, conversational_turns, build_chunking_policy_projection, chunking_policy_hash; print("Public chunking API imports: OK")'
```

If that passes, the next step is to review the chunking-to-manifest contract before expanding the pipeline. Embeddings and vector storage remain out of scope until consolidation is complete.

## User

Public chunking API imports: OK

## Assistant

Public package imports are confirmed. The next step is hardening input handling before treating the chunker as a stable pipeline component.

One edge case needs checking: `conversational_turns()` reads `metadata.end_turn`. If a message has `"metadata": None` or a non-object metadata value, the current implementation may raise an unintended `AttributeError` instead of handling malformed input predictably.

Run this to show the relevant function:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -A75 -B5 'def conversational_turns' src/cics/corpus/chunking.py
```

I'll use the actual implementation to choose the smallest safe correction and add regression coverage.

## User

99-            active_messages.append(message) \
100- \
101-    return tuple(active_messages) \
102- \
103- \
104:**def conversational_turns**( \
105-    messages: Iterable[Mapping[str, Any]], \
106-) -> tuple[tuple[Mapping[str, Any], ...], ...]\: \
107-    """Group active-branch messages into deterministic conversational turns. \
108- \
109-    An assistant end_turn=True closes the current turn. Explicit False keeps \
110-    the turn open. Missing or non-boolean end_turn uses the next user message \
111-    as the fallback boundary. \
112-    """ \
113- \
114-    turns: list[tuple[Mapping[str, Any], ...]] = [] \
115-    current: list[Mapping[str, Any]] = [] \
116-    fallback_boundary = False \
117- \
118-    for message in messages: \
119-        role = message.get("role") \
120-        if role not in {"user", "assistant"}: \
121-            continue \
122- \
123-        if role == "user" and current and fallback_boundary: \
124-            turns.append(tuple(current)) \
125-            current = [] \
126-            fallback_boundary = False \
127- \
128-        current.append(message) \
129- \
130-        if role == "assistant": \
131-            end_turn = message.get("metadata", {}).get("end_turn") \
132-            if isinstance(end_turn, bool): \
133-                if end_turn: \
134-                    turns.append(tuple(current)) \
135-                    current = [] \
136-                fallback_boundary = False \
137-            else: \
138-                fallback_boundary = True \
139- \
140-    if current: \
141-        turns.append(tuple(current)) \
142- \
143-    return tuple(turns) \
144- \
145- \
146-def \_render_segments( \
147-    segments: list[tuple[Mapping[str, Any], int, int]], \
148-) -> str: \
149-    return "\n".join( \
150-        message["content"][start:end] \
151-        for message, start, end in segments \
152-    ) \
153- \
154- \
155-def \_split_oversized_message( \
156-    message: Mapping[str, Any], \
157-    max_codepoints: int, \
158-) -> list[tuple[Mapping[str, Any], int, int]]\: \
159-    content = message.get("content") \
160-    if not isinstance(content, str): \
161-        raise ChunkingError("Message content must be a string") \
162-    return [ \
163-        (message, start, min(start + max_codepoints, len(content))) \
164-        for start in range(0, len(content), max_codepoints) \
165-    ] \
166- \
167- \
168-def build_chunk_records( \
169-    \*, \
170-    document_record: Mapping[str, Any], \
171-    graph_record: Mapping[str, Any], \
172-    node_records: Iterable[Mapping[str, Any]], \
173-    message_records: Iterable[Mapping[str, Any]], \
174-    chunker_id: str, \
175-    chunker_version: str, \
176-    max_chunk_codepoints: int, \
177-    max_overlap_codepoints: int, \
178-    chunk_policy_hash: str, \
179-) -> tuple[dict[str, Any], ...]\:\
&#x20;\
&#x20;

## Assistant

Confirmed. The failure point is line 131: `.get("end_turn")` assumes `metadata` is a mapping. A `None`, string, or list would cause an `AttributeError`.

Before changing the function, inspect the existing turn-boundary tests so the correction follows the established test structure.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -A100 -B10 'conversational_turns' tests/unit/test_chunking.py
```

## User

152-def turn_message(message_id, role, end_turn_marker=...): \
153-    record = message(message_id, role, 0) \
154-    metadata = {} \
155-    if end_turn_marker is not ...: \
156-        metadata["end_turn"] = end_turn_marker \
157-    record["metadata"] = metadata \
158-    return record \
159- \
160- \
161-def test_assistant_end_turn_true_closes_turn(): \
162:    from cics.corpus.chunking import **conversational_turns** \
163- \
164-    messages = [ \
165-        turn_message("u1", "user"), \
166-        turn_message("a1", "assistant", True), \
167-        turn_message("u2", "user"), \
168-        turn_message("a2", "assistant", True), \
169-    ] \
170- \
171-    assert [ \
172-        [item["message_id"] for item in turn] \
173:        for turn in **conversational_turns**(messages) \
174-    ] == [["u1", "a1"], ["u2", "a2"]] \
175- \
176- \
177-def test_assistant_end_turn_false_keeps_next_user_in_same_turn(): \
178:    from cics.corpus.chunking import **conversational_turns** \
179- \
180-    messages = [ \
181-        turn_message("u1", "user"), \
182-        turn_message("a1", "assistant", False), \
183-        turn_message("u2", "user"), \
184-        turn_message("a2", "assistant", True), \
185-    ] \
186- \
187-    assert [ \
188-        [item["message_id"] for item in turn] \
189:        for turn in **conversational_turns**(messages) \
190-    ] == [["u1", "a1", "u2", "a2"]] \
191- \
192- \
193-@pytest.mark.parametrize("marker", [None, "true", 1, ...]) \
194-def test_missing_or_non_boolean_end_turn_uses_next_user_boundary(marker): \
195:    from cics.corpus.chunking import **conversational_turns** \
196- \
197-    messages = [ \
198-        turn_message("u1", "user"), \
199-        turn_message("a1", "assistant", marker), \
200-        turn_message("u2", "user"), \
201-        turn_message("a2", "assistant", True), \
202-    ] \
203- \
204-    assert [ \
205-        [item["message_id"] for item in turn] \
206:        for turn in **conversational_turns**(messages) \
207-    ] == [["u1", "a1"], ["u2", "a2"]] \
208- \
209- \
210-def test_multiple_assistant_continuations_preserve_turn_until_fallback_user(): \
211:    from cics.corpus.chunking import **conversational_turns** \
212- \
213-    messages = [ \
214-        turn_message("u1", "user"), \
215-        turn_message("a1", "assistant", False), \
216-        turn_message("a2", "assistant"), \
217-        turn_message("u2", "user"), \
218-        turn_message("a3", "assistant", True), \
219-    ] \
220- \
221-    assert [ \
222-        [item["message_id"] for item in turn] \
223:        for turn in **conversational_turns**(messages) \
224-    ] == [["u1", "a1", "a2"], ["u2", "a3"]] \
225- \
226- \
227-def test_non_conversational_roles_do_not_interrupt_turns(): \
228:    from cics.corpus.chunking import **conversational_turns** \
229- \
230-    messages = [ \
231-        turn_message("u1", "user"), \
232-        turn_message("tool", "tool"), \
233-        turn_message("a1", "assistant", True), \
234-    ] \
235- \
236-    assert [ \
237-        [item["message_id"] for item in turn] \
238:        for turn in **conversational_turns**(messages) \
239-    ] == [["u1", "a1"]] \
240- \
241- \
242-def test_empty_message_sequence_has_no_turns(): \
243:    from cics.corpus.chunking import **conversational_turns** \
244- \
245:    assert **conversational_turns**([]) == () \
246- \
247- \
248-def chunk_fixture(messages, \*, current="n-last"): \
249-    from cics.provenance.identity import node_id \
250- \
251-    nodes = [] \
252-    records = [] \
253-    parent = None \
254-    for index, item in enumerate(messages): \
255-        node_identifier = f"n-{index}" \
256-        message_identifier = f"m-{index}" \
257-        nodes.append(node(node_identifier, parent, message_identifier)) \
258-        record = { \
259-            "message_id": message_identifier, \
260-            "document_id": DOCUMENT_ID, \
261-            "role": item["role"], \
262-            "content": item["content"], \
263-            "metadata": item.get("metadata", {}), \
264-            "source_order": index, \
265-        } \
266-        records.append(record) \
267-        parent = node_identifier \
268- \
269-    if current == "n-last": \
270-        current = f"n-{len(messages) - 1}" if messages else None \
271- \
272-    return ( \
273-        { \
274-            "document_id": DOCUMENT_ID, \
275-            "source_id": "src\_" + "b" \* 64, \
276-        }, \
277-        graph(current), \
278-        nodes, \
279-        records, \
280-    ) \
281- \
282- \
283-def make_chunks(messages, \*, maximum=4000, overlap=400): \
284-    from cics.corpus.chunking import build_chunk_records \
285- \
286-    document, graph_record, nodes, records = chunk_fixture(messages) \
287-    return build_chunk_records( \
288-        document_record=document, \
289-        graph_record=graph_record, \
290-        node_records=nodes, \
291-        message_records=records, \
292-        chunker_id="cics.chat_chunker", \
293-        chunker_version="1", \
294-        max_chunk_codepoints=maximum, \
295-        max_overlap_codepoints=min(overlap, max(0, maximum - 1)), \
296-        chunk_policy_hash="c" \* 64, \
297-    ) \
298- \
299- \
300-def test_build_chunk_records_preserves_complete_turns(): \
301-    chunks = make_chunks([ \
302-        {"role": "user", "content": "Question", "metadata": {}}, \
303-        {"role": "assistant", "content": "Answer", "metadata": {"end_turn": True}}, \
304-        {"role": "user", "content": "Next question", "metadata": {}}, \
305-        {"role": "assistant", "content": "Next answer", "metadata": {"end_turn": True}}, \
306-    ], maximum=41) \
307- \
308-    assert len(chunks) == 1 \
309-    assert chunks[0]["content"] == ( \
310-        "Question\nAnswer\nNext question\nNext answer" \
311-    ) \
312-    assert chunks[0]["chunk_ordinal"] == 0 \
313- \
314- \
315-def test_build_chunk_records_starts_new_chunk_between_complete_turns(): \
316-    chunks = make_chunks([ \
317-        {"role": "user", "content": "Question one", "metadata": {}}, \
318-        {"role": "assistant", "content": "Answer one", "metadata": {"end_turn": True}}, \
319-        {"role": "user", "content": "Question two", "metadata": {}}, \
320-        {"role": "assistant", "content": "Answer two", "metadata": {"end_turn": True}}, \
321-    ], maximum=25) \
322- \
323-    assert [item["content"] for item in chunks] == [ \
324-        "Question one\nAnswer one", \
325-        "Question two\nAnswer two", \
326-    ] \
327- \
328- \
329-def test_build_chunk_records_splits_oversized_message_at_codepoint_offsets(): \
330-    chunks = make_chunks([ \
331-        {"role": "user", "content": "abcdefghij", "metadata": {}}, \
332-    ], maximum=4) \
333- \
334-    assert [item["content"] for item in chunks] == ["abcd", "efgh", "ij"] \
335-    assert [ \
336-        ( \
337-            item["source_spans"][0]["start_offset"], \
338-            item["source_spans"][0]["end_offset"], \
339-        ) \
340-        for item in chunks \
341-    ] == [(0, 4), (4, 8), (8, 10)] \
342- \
343- \
344-def test_build_chunk_records_uses_unicode_codepoint_offsets(): \
345-    chunks = make_chunks([\
&#x20;\
&#x20;

## Assistant

The existing tests already define the intended fallback behavior: missing or invalid `end_turn` metadata uses the next user message as the turn boundary.

I'll preserve that behavior and extend it to malformed metadata containers (`None`, strings, and lists), rather than allowing an accidental `AttributeError`.

Run this single command to apply the defensive change and add regression tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -c 'from pathlib import Path; p=Path("src/cics/corpus/chunking.py"); s=p.read_text(); old="            end_turn = message.get(\"metadata\", {}).get(\"end_turn\")"; new="            metadata = message.get(\"metadata\")\n            end_turn = metadata.get(\"end_turn\") if isinstance(metadata, Mapping) else None"; assert old in s; p.write_text(s.replace(old,new,1)); p=Path("tests/unit/test_chunking.py"); s=p.read_text(); test="\n\n@pytest.mark.parametrize(\"metadata\", [None, \"invalid\", []])\ndef test_malformed_metadata_uses_next_user_fallback_boundary(metadata):\n    from cics.corpus.chunking import conversational_turns\n\n    messages = [\n        turn_message(\"u1\", \"user\"),\n        {\"message_id\": \"a1\", \"role\": \"assistant\", \"metadata\": metadata},\n        turn_message(\"u2\", \"user\"),\n        turn_message(\"a2\", \"assistant\", True),\n    ]\n\n    assert [\n        [item[\"message_id\"] for item in turn]\n        for turn in conversational_turns(messages)\n    ] == [[\"u1\", \"a1\"], [\"u2\", \"a2\"]]\n"; assert "test_malformed_metadata_uses_next_user_fallback_boundary" not in s; p.write_text(s+test)'
```

Then run the focused tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

## User

(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_syste\
m && .venv/bin/python -c 'from pathlib import Path; p=Path("src/cics/corpus/chunking.py"); s=p.read_text(); old="            end_turn = message.get(\\"metada\
ta\\", {}).get(\\"end_turn\\")"; new="            metadata = message.get(\\"metadata\\")\n            end_turn = metadata.get(\\"end_turn\\") if isinstance(metadat\
a, Mapping) else None"; assert old in s; p.write_text(s.replace(old,new,1)); p=Path("tests/unit/test_chunking.py"); s=p.read_text(); test="\n\n@pytest.mark.\
parametrize(\\"metadata\\", [None, \\"invalid\\", []])\ndef test_malformed_metadata_uses_next_user_fallback_boundary(metadata):\n    from cics.corpus.chunking i\
mport conversational_turns\n\n    messages = [\n        turn_message(\\"u1\\", \\"user\\"),\n        {\\"message_id\\": \\"a1\\", \\"role\\": \\"assistant\\", \\"metadat\
a\\": metadata},\n        turn_message(\\"u2\\", \\"user\\"),\n        turn_message(\\"a2\\", \\"assistant\\", True),\n    ]\n\n    assert [\n        [item[\\"message\
\_id\\"] for item in turn]\n        for turn in conversational_turns(messages)\n    ] == [[\\"u1\\", \\"a1\\"], [\\"u2\\", \\"a2\\"]]\n"; assert "test_malformed_metad\
ata_uses_next_user_fallback_boundary" not in s; p.write_text(s+test)' \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The edit completed without an assertion error. The metadata guard now treats non-mapping metadata as a missing `end_turn` marker, preserving the existing fallback behavior.

Run the focused tests:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -m pytest tests/unit/test_chunking.py -q
```

## User

............................                                                                                                                         [100%] \
**28 passed** in 0.15s\
&#x20;\
&#x20;

## Assistant

All **28 chunking tests pass**, including the three malformed-metadata regression cases.

Next, run the full suite and check the final working-tree changes:

```bash id="f8n2qk"
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && .venv/bin/python -m pytest -q && git diff --check && git status --short
```

After that, I want to inspect the chunk record schema against the manifest validator for any gaps in required fields, provenance, or deterministic identity.

## User

.................................................................................................................................................... [ 55%] \
.......................................................................................................................                              [100%] \
**267 passed** in 6.14s \
&#x20;M src/cics/config/models.py \
&#x20;M src/cics/corpus/\_\_init\_\_.py \
&#x20;M src/cics/corpus/validation.py \
&#x20;M tests/unit/test_chunk_manifest.py \
&#x20;M tests/unit/test_config.py \
&#x20;M tests/unit/test_corpus_validation.py \
?? src/cics/corpus/chunking.py \
?? src/cics/corpus/chunking_policy.py \
?? tests/unit/test_chunking.py\
&#x20;\
&#x20;

## Assistant

The full suite is clean: **267 passed**. The malformed-metadata fix is covered, whitespace checks are clean, and no commit has been made.

Next is the schema/provenance review. I want to compare the fields emitted by `build_chunk_records()` with the fields required by the chunk-manifest validator.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '168,330p' src/cics/corpus/chunking.py && grep -n -A180 -B10 'def validate_chunk_manifest' src/cics/corpus/chunk_manifest.py
```

This will let us identify any contract gaps before wiring chunk generation into a larger corpus workflow.

## User

def build_chunk_records( \
&#x20;   \*, \
&#x20;   document_record: Mapping[str, Any], \
&#x20;   graph_record: Mapping[str, Any], \
&#x20;   node_records: Iterable[Mapping[str, Any]], \
&#x20;   message_records: Iterable[Mapping[str, Any]], \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   max_chunk_codepoints: int, \
&#x20;   max_overlap_codepoints: int, \
&#x20;   chunk_policy_hash: str, \
) -> tuple[dict[str, Any], ...]\: \
&#x20;   """Build deterministic chunk records from one parsed conversation. \
&#x20;\
&#x20;   Complete turns are kept together when they fit. Oversized turns are split \
&#x20;   at message boundaries, then at content boundaries. This initial version \
&#x20;   uses no overlap; the configured overlap is treated as a maximum. \
&#x20;   """ \
&#x20;\
&#x20;   from cics.provenance.hashing import blake3_hex \
&#x20;   from cics.provenance.identity import chunk_id \
&#x20;\
&#x20;   if max_chunk_codepoints < 1: \
&#x20;       raise ChunkingError("max_chunk_codepoints must be positive") \
&#x20;   if max_overlap_codepoints < 0 or max_overlap_codepoints >= max_chunk_codepoints: \
&#x20;       raise ChunkingError("max_overlap_codepoints must be less than max_chunk_codepoints") \
&#x20;   if not chunker_id or not chunker_version or not chunk_policy_hash: \
&#x20;       raise ChunkingError("Chunker identity and policy hash must be non-empty") \
&#x20;\
&#x20;   document_id = document_record.get("document_id") \
&#x20;   if graph_record.get("document_id") != document_id: \
&#x20;       raise ChunkingError("Graph and document IDs do not match") \
&#x20;\
&#x20;   active_messages = active_branch_messages( \
&#x20;       graph_record=graph_record, \
&#x20;       node_records=node_records, \
&#x20;       message_records=message_records, \
&#x20;   ) \
&#x20;   turns = conversational_turns(active_messages) \
&#x20;\
&#x20;   completed: list[list[tuple[Mapping[str, Any], int, int]]] = [] \
&#x20;   current: list[tuple[Mapping[str, Any], int, int]] = [] \
&#x20;\
&#x20;   def flush() -> None: \
&#x20;       nonlocal current \
&#x20;       if current: \
&#x20;           completed.append(current) \
&#x20;           current = [] \
&#x20;\
&#x20;   for turn in turns: \
&#x20;       turn_segments: list[tuple[Mapping[str, Any], int, int]] = [] \
&#x20;       for message in turn: \
&#x20;           content = message.get("content") \
&#x20;           if not isinstance(content, str): \
&#x20;               raise ChunkingError("Message content must be a string") \
&#x20;           if content: \
&#x20;               turn_segments.append((message, 0, len(content))) \
&#x20;\
&#x20;       if not turn_segments: \
&#x20;           continue \
&#x20;\
&#x20;       turn_size = len(\_render_segments(turn_segments)) \
&#x20;       if turn_size <= max_chunk_codepoints: \
&#x20;           if current and len(\_render_segments(current + turn_segments)) > max_chunk_codepoints: \
&#x20;               flush() \
&#x20;           current.extend(turn_segments) \
&#x20;           continue \
&#x20;\
&#x20;       # An oversized turn starts a new chunk sequence. Keep each complete \
&#x20;       # message intact where possible; split only messages that exceed the \
&#x20;       # configured content limit. \
&#x20;       flush() \
&#x20;       for message, start, end in turn_segments: \
&#x20;           message_size = end - start \
&#x20;           if message_size > max_chunk_codepoints: \
&#x20;               flush() \
&#x20;               for piece_start in range(start, end, max_chunk_codepoints): \
&#x20;                   completed.append([( \
&#x20;                       message, \
&#x20;                       piece_start, \
&#x20;                       min(piece_start + max_chunk_codepoints, end), \
&#x20;                   )]) \
&#x20;               continue \
&#x20;\
&#x20;           candidate = current + [(message, start, end)] \
&#x20;           if current and len(\_render_segments(candidate)) > max_chunk_codepoints: \
&#x20;               flush() \
&#x20;           current.append((message, start, end)) \
&#x20;\
&#x20;   flush() \
&#x20;\
&#x20;   records: list[dict[str, Any]] = [] \
&#x20;   for ordinal, segments in enumerate(completed): \
&#x20;       content = \_render_segments(segments) \
&#x20;       if not content: \
&#x20;           continue \
&#x20;\
&#x20;       source_spans = [ \
&#x20;           { \
&#x20;               "message_id": message["message_id"], \
&#x20;               "start_offset": start, \
&#x20;               "end_offset": end, \
&#x20;           } \
&#x20;           for message, start, end in segments \
&#x20;       ] \
&#x20;       content_hash = blake3_hex(content.encode("utf-8")) \
&#x20;       identifier = chunk_id( \
&#x20;           document_id=document_id, \
&#x20;           source_spans=source_spans, \
&#x20;           content_hash=content_hash, \
&#x20;           chunker_id=chunker_id, \
&#x20;           chunker_version=chunker_version, \
&#x20;           chunk_policy_hash=chunk_policy_hash, \
&#x20;       ) \
&#x20;\
&#x20;       record: dict[str, Any] = { \
&#x20;           "schema_id": "cics.chunk_record.v1", \
&#x20;           "schema_version": 1, \
&#x20;           "chunk_id": identifier, \
&#x20;           "document_id": document_id, \
&#x20;           "chunk_ordinal": len(records), \
&#x20;           "source_spans": source_spans, \
&#x20;           "content": content, \
&#x20;           "content_hash": content_hash, \
&#x20;           "chunker_id": chunker_id, \
&#x20;           "chunker_version": chunker_version, \
&#x20;           "chunk_policy_hash": chunk_policy_hash, \
&#x20;           "character_count": len(content), \
&#x20;       } \
&#x20;       source_id = document_record.get("source_id") \
&#x20;       if source_id is not None: \
&#x20;           record["source_id"] = source_id \
&#x20;       records.append(record) \
&#x20;\
&#x20;   return tuple(records) \
175-        except (UnicodeDecodeError, json.JSONDecodeError) as exc: \
176-            raise ChunkManifestValidationError( \
177-                [f"invalid JSONL record at line {index + 1}: {exc}"] \
178-            ) from exc \
179-        if not isinstance(value, dict): \
180-            raise ChunkManifestValidationError([f"line {index + 1} must contain a JSON object"]) \
181-        records.append(value) \
182-    return records \
183- \
184- \
185:**def validate_chunk_manifest**( \
186-    metadata: Mapping[str, Any], \
187-    manifest_bytes: bytes, \
188-    \*, \
189-    schema_root: str | Path | None = None, \
190-) -> None: \
191-    """Validate chunk sidecar metadata, canonical JSONL, records, and identity.""" \
192-    errors: list[str] = [] \
193-    try: \
194-        validators = load_validators( \
195-            schema_root, \
196-            names=("chunk", "chunk_manifest_metadata"), \
197-        ) \
198-        if not isinstance(metadata, Mapping): \
199-            raise ChunkManifestValidationError(["metadata must be an object"]) \
200-        metadata_record = dict(metadata) \
201-        validate_record( \
202-            validators["chunk_manifest_metadata"], \
203-            metadata_record, \
204-            "metadata", \
205-        ) \
206- \
207-        records = \_parse_jsonl(manifest_bytes) \
208-        canonical_bytes = serialize_chunk_manifest_records( \
209-            records, \
210-            schema_root=schema_root, \
211-        ) \
212-        if canonical_bytes != manifest_bytes: \
213-            errors.append("manifest bytes are not in canonical JSONL form") \
214-        if metadata_record["record_count"] != len(records): \
215-            errors.append("record_count does not match the JSONL record count") \
216-        if metadata_record["manifest_hash"] != chunk_manifest_hash(manifest_bytes): \
217-            errors.append("manifest_hash does not match the exact JSONL bytes") \
218- \
219-        expected_id = chunk_manifest_id( \
220-            source_manifest_id=metadata_record["source_manifest_id"], \
221-            source_manifest_hash=metadata_record["source_manifest_hash"], \
222-            document_manifest_id=metadata_record["document_manifest_id"], \
223-            document_manifest_hash=metadata_record["document_manifest_hash"], \
224-            message_manifest_id=metadata_record["message_manifest_id"], \
225-            message_manifest_hash=metadata_record["message_manifest_hash"], \
226-            chunker_id=metadata_record["chunker_id"], \
227-            chunker_version=metadata_record["chunker_version"], \
228-            chunk_policy_hash=metadata_record["chunk_policy_hash"], \
229-            record_schema_id=metadata_record["record_schema_id"], \
230-            manifest_schema_id=metadata_record["manifest_schema_id"], \
231-            manifest_version=metadata_record["manifest_version"], \
232-        ) \
233-        if metadata_record["manifest_id"] != expected_id: \
234-            errors.append("manifest_id does not match its identity projection") \
235- \
236-        for index, record in enumerate(records): \
237-            if ( \
238-                record["chunker_id"] != metadata_record["chunker_id"] \
239-                or record["chunker_version"] != metadata_record["chunker_version"] \
240-                or record["chunk_policy_hash"] != metadata_record["chunk_policy_hash"] \
241-            ): \
242-                errors.append(f"record[{index}] chunker or policy does not match metadata") \
243- \
244-    except ChunkManifestValidationError: \
245-        raise \
246-    except (KeyError, TypeError, ValueError) as exc: \
247-        raise ChunkManifestValidationError([str(exc)]) from exc \
248- \
249-    if errors: \
250-        raise ChunkManifestValidationError(errors) \
251- \
252- \
253:**def validate_chunk_manifest**\_lineage( \
254-    metadata: Mapping[str, Any], \
255-    manifest_bytes: bytes, \
256-    message_records: Sequence[Mapping[str, Any]], \
257-    \*, \
258-    schema_root: str | Path | None = None, \
259-) -> None: \
260-    """Validate chunk spans and reconstruct content from normalized messages. \
261- \
262-    Source offsets are Unicode code-point indices. Multiple source slices \
263-    are joined with exactly one LF character, which is not attributed to \
264-    any source message. \
265-    """ \
266-    validate_chunk_manifest(metadata, manifest_bytes, schema_root=schema_root) \
267- \
268-    try: \
269-        validators = load_validators(schema_root, names=("chunk", "message")) \
270-        chunks = \_parse_jsonl(manifest_bytes) \
271-        messages: dict[str, dict[str, Any]] = {} \
272-        errors: list[str] = [] \
273- \
274-        for index, raw_message in enumerate(message_records): \
275-            if not isinstance(raw_message, Mapping): \
276-                errors.append(f"message_records[{index}] must be an object") \
277-                continue \
278-            message = dict(raw_message) \
279-            try: \
280-                validate_record(validators["message"], message, f"message_records[{index}]") \
281-            except ValueError as exc: \
282-                errors.append(str(exc)) \
283-                continue \
284- \
285-            expected_message_hash = blake3_hex(message["content"].encode("utf-8")) \
286-            if message["content_hash"] != expected_message_hash: \
287-                errors.append( \
288-                    f"message_records[{index}] content_hash does not match content" \
289-                ) \
290- \
291-            message_id = message["message_id"] \
292-            if message_id in messages: \
293-                errors.append(f"duplicate message_id {message_id!r}") \
294-            else: \
295-                messages[message_id] = message \
296- \
297-        for chunk_index, chunk in enumerate(chunks): \
298-            reconstructed_slices: list[str] = [] \
299-            previous_order: tuple[int, int, int, str] | None = None \
300-            previous_end_by_message: dict[str, int] = {} \
301-            valid_spans = True \
302- \
303-            for span_index, span in enumerate(chunk["source_spans"]): \
304-                message_id = span["message_id"] \
305-                label = f"chunk[{chunk_index}].source_spans[{span_index}]" \
306-                message = messages.get(message_id) \
307- \
308-                if message is None: \
309-                    errors.append(f"{label} references missing message {message_id!r}") \
310-                    valid_spans = False \
311-                    continue \
312- \
313-                if message["document_id"] != chunk["document_id"]\: \
314-                    errors.append(f"{label} references a message from another document") \
315-                    valid_spans = False \
316-                    continue \
317- \
318-                start = span["start_offset"] \
319-                end = span["end_offset"] \
320- \
321-                if end > len(message["content"]): \
322-                    errors.append(f"{label} end_offset exceeds message content length") \
323-                    valid_spans = False \
324-                    continue \
325- \
326-                if start >= end: \
327-                    errors.append(f"{label} has an empty or reversed source range") \
328-                    valid_spans = False \
329-                    continue \
330- \
331-                order_key = ( \
332-                    message["source_order"], \
333-                    start, \
334-                    end, \
335-                    message_id, \
336-                ) \
337-                if previous_order is not None and order_key < previous_order: \
338-                    errors.append(f"{label} is out of source order") \
339-                    valid_spans = False \
340-                previous_order = order_key \
341- \
342-                previous_end = previous_end_by_message.get(message_id) \
343-                if previous_end is not None and start < previous_end: \
344-                    errors.append(f"{label} overlaps an earlier span from the same message") \
345-                    valid_spans = False \
346-                previous_end_by_message[message_id] = end \
347- \
348-                reconstructed_slices.append(message["content"][start:end]) \
349- \
350-            if valid_spans and len(reconstructed_slices) == len(chunk["source_spans"]): \
351-                reconstructed_content = "\n".join(reconstructed_slices) \
352-                if reconstructed_content != chunk["content"]\: \
353-                    errors.append( \
354-                        f"chunk[{chunk_index}] content does not match reconstructed source spans" \
355-                    ) \
356- \
357-        if errors: \
358-            raise ChunkManifestValidationError(errors) \
359-    except ChunkManifestValidationError: \
360-        raise \
361-    except (KeyError, TypeError, ValueError) as exc: \
362-        raise ChunkManifestValidationError([str(exc)]) from exc\
&#x20;\
&#x20;

## Assistant

The emitted record appears to carry the core fields required for deterministic identity and lineage:

- **Identity:** `chunk_id`, `document_id`, `chunker_id`, `chunker_version`, `chunk_policy_hash`
- **Content integrity:** `content`, `content_hash`, `character_count`
- **Provenance:** `source_spans`, with message IDs and Unicode code-point offsets
- **Ordering/schema:** `chunk_ordinal`, `schema_id`, `schema_version`

The lineage validator independently reconstructs chunk content from the original message records, checks source ordering, and rejects overlapping source ranges.

One important gap remains to verify: whether the chunk schema requires additional fields or imposes constraints that the builder does not currently enforce. Let's inspect the schema and the chunk identity function before changing code.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && find schemas -type f | sort | grep -i chunk && grep -R -n -A65 -B5 '"cics.chunk_record.v1"' schemas && grep -R -n -A45 -B5 'def chunk_id' src/cics
```

## User

schemas/**chunk**\_manifest_metadata_v1.json \
schemas/**chunk**\_record_v1.json \
schemas/chunk_record_v1.json-1-{ \
schemas/chunk_record_v1.json-2-  "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
schemas/chunk_record_v1.json-3-  "title": "CICS Chunk Record v1", \
schemas/chunk_record_v1.json-4-  "type": "object", \
schemas/chunk_record_v1.json-5-  "properties": { \
schemas/chunk_record_v1.json:6:    "schema_id": {"const": **"cics.chunk_record.v1"**}, \
schemas/chunk_record_v1.json-7-    "schema_version": {"const": 1}, \
schemas/chunk_record_v1.json-8-    "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
schemas/chunk_record_v1.json-9-    "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
schemas/chunk_record_v1.json-10-    "chunk_ordinal": {"type": "integer", "minimum": 0}, \
schemas/chunk_record_v1.json-11-    "source_spans": { \
schemas/chunk_record_v1.json-12-      "type": "array", \
schemas/chunk_record_v1.json-13-      "minItems": 1, \
schemas/chunk_record_v1.json-14-      "items": { \
schemas/chunk_record_v1.json-15-        "type": "object", \
schemas/chunk_record_v1.json-16-        "required": ["message_id", "start_offset", "end_offset"], \
schemas/chunk_record_v1.json-17-        "properties": { \
schemas/chunk_record_v1.json-18-          "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
schemas/chunk_record_v1.json-19-          "start_offset": {"type": "integer", "minimum": 0}, \
schemas/chunk_record_v1.json-20-          "end_offset": {"type": "integer", "minimum": 0} \
schemas/chunk_record_v1.json-21-        }, \
schemas/chunk_record_v1.json-22-        "additionalProperties": false \
schemas/chunk_record_v1.json-23-      } \
schemas/chunk_record_v1.json-24-    }, \
schemas/chunk_record_v1.json-25-    "content": {"type": "string"}, \
schemas/chunk_record_v1.json-26-    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
schemas/chunk_record_v1.json-27-    "chunker_id": {"type": "string", "minLength": 1}, \
schemas/chunk_record_v1.json-28-    "chunker_version": {"type": "string", "minLength": 1}, \
schemas/chunk_record_v1.json-29-    "chunk_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
schemas/chunk_record_v1.json-30-    "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
schemas/chunk_record_v1.json-31-    "language": {"type": "string", "minLength": 1}, \
schemas/chunk_record_v1.json-32-    "section": {"type": "string", "minLength": 1}, \
schemas/chunk_record_v1.json-33-    "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": tr\
ue}, \
schemas/chunk_record_v1.json-34-    "token_count": {"type": "integer", "minimum": 0}, \
schemas/chunk_record_v1.json-35-    "character_count": {"type": "integer", "minimum": 0}, \
schemas/chunk_record_v1.json-36-    "metadata": {"type": "object", "additionalProperties": true} \
schemas/chunk_record_v1.json-37-  }, \
schemas/chunk_record_v1.json-38-  "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "conten\
t_hash", "chunker_id", "chunker_version", "chunk_policy_hash"], \
schemas/chunk_record_v1.json-39-  "additionalProperties": false \
schemas/chunk_record_v1.json-40-} \
\-- \
schemas/chunk_manifest_metadata_v1.json-22-    "record_count": { \
schemas/chunk_manifest_metadata_v1.json-23-      "type": "integer", \
schemas/chunk_manifest_metadata_v1.json-24-      "minimum": 0 \
schemas/chunk_manifest_metadata_v1.json-25-    }, \
schemas/chunk_manifest_metadata_v1.json-26-    "record_schema_id": { \
schemas/chunk_manifest_metadata_v1.json:27:      "const": **"cics.chunk_record.v1"** \
schemas/chunk_manifest_metadata_v1.json-28-    }, \
schemas/chunk_manifest_metadata_v1.json-29-    "source_manifest_id": { \
schemas/chunk_manifest_metadata_v1.json-30-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-31-      "pattern": "^mft\_[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-32-    }, \
schemas/chunk_manifest_metadata_v1.json-33-    "source_manifest_hash": { \
schemas/chunk_manifest_metadata_v1.json-34-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-35-      "pattern": "^[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-36-    }, \
schemas/chunk_manifest_metadata_v1.json-37-    "document_manifest_id": { \
schemas/chunk_manifest_metadata_v1.json-38-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-39-      "pattern": "^mft\_[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-40-    }, \
schemas/chunk_manifest_metadata_v1.json-41-    "document_manifest_hash": { \
schemas/chunk_manifest_metadata_v1.json-42-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-43-      "pattern": "^[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-44-    }, \
schemas/chunk_manifest_metadata_v1.json-45-    "message_manifest_id": { \
schemas/chunk_manifest_metadata_v1.json-46-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-47-      "pattern": "^mft\_[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-48-    }, \
schemas/chunk_manifest_metadata_v1.json-49-    "message_manifest_hash": { \
schemas/chunk_manifest_metadata_v1.json-50-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-51-      "pattern": "^[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-52-    }, \
schemas/chunk_manifest_metadata_v1.json-53-    "chunker_id": { \
schemas/chunk_manifest_metadata_v1.json-54-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-55-      "minLength": 1 \
schemas/chunk_manifest_metadata_v1.json-56-    }, \
schemas/chunk_manifest_metadata_v1.json-57-    "chunker_version": { \
schemas/chunk_manifest_metadata_v1.json-58-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-59-      "minLength": 1 \
schemas/chunk_manifest_metadata_v1.json-60-    }, \
schemas/chunk_manifest_metadata_v1.json-61-    "chunk_policy_hash": { \
schemas/chunk_manifest_metadata_v1.json-62-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-63-      "pattern": "^[a-f0-9]{64}$" \
schemas/chunk_manifest_metadata_v1.json-64-    }, \
schemas/chunk_manifest_metadata_v1.json-65-    "created_at_utc": { \
schemas/chunk_manifest_metadata_v1.json-66-      "type": "string", \
schemas/chunk_manifest_metadata_v1.json-67-      "format": "date-time" \
schemas/chunk_manifest_metadata_v1.json-68-    } \
schemas/chunk_manifest_metadata_v1.json-69-  }, \
schemas/chunk_manifest_metadata_v1.json-70-  "required": [ \
schemas/chunk_manifest_metadata_v1.json-71-    "manifest_id", \
schemas/chunk_manifest_metadata_v1.json-72-    "manifest_schema_id", \
schemas/chunk_manifest_metadata_v1.json-73-    "manifest_version", \
schemas/chunk_manifest_metadata_v1.json-74-    "manifest_hash", \
schemas/chunk_manifest_metadata_v1.json-75-    "record_count", \
schemas/chunk_manifest_metadata_v1.json-76-    "record_schema_id", \
schemas/chunk_manifest_metadata_v1.json-77-    "source_manifest_id", \
schemas/chunk_manifest_metadata_v1.json-78-    "source_manifest_hash", \
schemas/chunk_manifest_metadata_v1.json-79-    "document_manifest_id", \
schemas/chunk_manifest_metadata_v1.json-80-    "document_manifest_hash", \
schemas/chunk_manifest_metadata_v1.json-81-    "message_manifest_id", \
schemas/chunk_manifest_metadata_v1.json-82-    "message_manifest_hash", \
schemas/chunk_manifest_metadata_v1.json-83-    "chunker_id", \
schemas/chunk_manifest_metadata_v1.json-84-    "chunker_version", \
schemas/chunk_manifest_metadata_v1.json-85-    "chunk_policy_hash", \
schemas/chunk_manifest_metadata_v1.json-86-    "created_at_utc" \
schemas/chunk_manifest_metadata_v1.json-87-  ] \
schemas/chunk_manifest_metadata_v1.json-88-} \
src/cics/provenance/identity.py-127-        raise ValueError("message locator must be non-empty") \
src/cics/provenance/identity.py-128-    payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
src/cics/provenance/identity.py-129-    return \_hash_id("msg", payload) \
src/cics/provenance/identity.py-130- \
src/cics/provenance/identity.py-131- \
src/cics/provenance/identity.py:132:**def chunk_id**( \
src/cics/provenance/identity.py-133-    \*, \
src/cics/provenance/identity.py-134-    document_id: str, \
src/cics/provenance/identity.py-135-    source_spans: Sequence[Mapping[str, Any]], \
src/cics/provenance/identity.py-136-    content_hash: str, \
src/cics/provenance/identity.py-137-    chunker_id: str, \
src/cics/provenance/identity.py-138-    chunker_version: str, \
src/cics/provenance/identity.py-139-    chunk_policy_hash: str, \
src/cics/provenance/identity.py-140-) -> str: \
src/cics/provenance/identity.py-141-    validate_hash_id(document_id, expected_prefix="doc") \
src/cics/provenance/identity.py-142-    if not source_spans: \
src/cics/provenance/identity.py-143-        raise ValueError("source_spans must be non-empty") \
src/cics/provenance/identity.py-144-    for value, name in ( \
src/cics/provenance/identity.py-145-        (content_hash, "content_hash"), \
src/cics/provenance/identity.py-146-        (chunker_id, "chunker_id"), \
src/cics/provenance/identity.py-147-        (chunker_version, "chunker_version"), \
src/cics/provenance/identity.py-148-        (chunk_policy_hash, "chunk_policy_hash"), \
src/cics/provenance/identity.py-149-    ): \
src/cics/provenance/identity.py-150-        if not value.strip(): \
src/cics/provenance/identity.py-151-            raise ValueError(f"{name} must be non-empty") \
src/cics/provenance/identity.py-152- \
src/cics/provenance/identity.py-153-    projection = { \
src/cics/provenance/identity.py-154-        "document_id": document_id, \
src/cics/provenance/identity.py-155-        "source_spans": list(source_spans), \
src/cics/provenance/identity.py-156-        "content_hash": content_hash, \
src/cics/provenance/identity.py-157-        "chunker_id": chunker_id, \
src/cics/provenance/identity.py-158-        "chunker_version": chunker_version, \
src/cics/provenance/identity.py-159-        "chunk_policy_hash": chunk_policy_hash, \
src/cics/provenance/identity.py-160-    } \
src/cics/provenance/identity.py-161-    return \_hash_id("chk", canonical_json_bytes(projection)) \
src/cics/provenance/identity.py-162- \
src/cics/provenance/identity.py-163- \
src/cics/provenance/identity.py-164-def embedding_build_id( \
src/cics/provenance/identity.py-165-    \*, \
src/cics/provenance/identity.py-166-    chunk_manifest_hash: str, \
src/cics/provenance/identity.py-167-    model_id: str, \
src/cics/provenance/identity.py-168-    model_revision: str | None, \
src/cics/provenance/identity.py-169-    vector_dimension: int, \
src/cics/provenance/identity.py-170-    vector_dtype: str, \
src/cics/provenance/identity.py-171-    embedding_policy_hash: str, \
src/cics/provenance/identity.py-172-    implementation_id: str, \
src/cics/provenance/identity.py-173-    implementation_version: str, \
src/cics/provenance/identity.py-174-) -> str: \
src/cics/provenance/identity.py-175-    if ( \
src/cics/provenance/identity.py-176-        isinstance(vector_dimension, bool) \
src/cics/provenance/identity.py-177-        or not isinstance(vector_dimension, int)\
&#x20;\
&#x20;

## Assistant

The schema review confirms that `build_chunk_records()` emits **all 11 required fields** in `chunk_record_v1.json`. The optional `source_id` is copied when available; optional fields such as `token_count`, `language`, `section`, and `entity_refs` are correctly omitted rather than fabricated.

The identity projection is also consistent: `chunk_id` incorporates the document ID, source spans, content hash, chunker identity/version, and policy hash.

One distinction matters: the builder creates records, while the manifest validator verifies serialized records and their relationship to the source messages. The existing integration test exercises that boundary.

**Next step:** inspect the chunk-manifest module's serialization and metadata construction so we can determine whether the chunking workflow has a complete, reproducible manifest-generation path.

Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '1,175p' src/cics/corpus/chunk_manifest.py
```

## User

"""Specialized serialization and validation for chunk manifests."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import chunk_id, chunk_manifest_id
from cics.schemas import load_validators, validate_record


class ChunkManifestValidationError(ValueError):
    """Raised when a chunk manifest or its lineage is invalid."""

    def __init__(self, errors: list[str] | tuple[str, ...]) -> None:
        self.errors = tuple(errors)
        super().__init__("Chunk manifest validation failed:\\n- " + "\\n- ".join(self.errors))


def _ordered_value(value: Any, schema: Mapping[str, Any] | None = None) -> Any:
    """Order schema-defined object fields and sort free-form object keys."""
    if isinstance(value, Mapping):
        properties = schema.get("properties", {}) if schema else {}
        result: dict[str, Any] = {}
        for key in properties:
            if key in value:
                result[key] = _ordered_value(value[key], properties[key])
        for key in sorted(set(value) - set(properties)):
            child_schema = schema.get("additionalProperties") if schema else None
            result[key] = _ordered_value(value[key], child_schema if isinstance(child_schema, Mapping) else None)
        return result
    if isinstance(value, list):
        item_schema = schema.get("items") if schema else None
        return [_ordered_value(item, item_schema) for item in value]
    return value


def _validate_record_set(
    records: Sequence[Mapping[str, Any]],
    validator: Any,
) -> list[dict[str, Any]]:
    errors: list[str] = []
    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    previous_key: tuple[str, int, str] | None = None
    next_ordinal: dict[str, int] = {}
    contract: tuple[str, str, str] | None = None

    for index, raw_record in enumerate(records):
        if not isinstance(raw_record, Mapping):
            errors.append(f"record[{index}] must be an object")
            continue
        record = dict(raw_record)
        try:
            validate_record(validator, record, f"record[{index}]")
        except ValueError as exc:
            errors.append(str(exc))
            continue

        chunk_identifier = record["chunk_id"]
        document_identifier = record["document_id"]
        key = (document_identifier, record["chunk_ordinal"], chunk_identifier)

        if previous_key is not None and key <= previous_key:
            errors.append(f"record[{index}] is not in strict canonical order")
        previous_key = key

        if chunk_identifier in seen_ids:
            errors.append(f"duplicate chunk_id {chunk_identifier!r}")
        seen_ids.add(chunk_identifier)

        expected_ordinal = next_ordinal.get(document_identifier, 0)
        if record["chunk_ordinal"] != expected_ordinal:
            errors.append(
                f"document {document_identifier!r} has chunk_ordinal "
                f"{record['chunk_ordinal']}; expected {expected_ordinal}"
            )
        next_ordinal[document_identifier] = record["chunk_ordinal"] + 1

        current_contract = (
            record["chunker_id"],
            record["chunker_version"],
            record["chunk_policy_hash"],
        )
        if contract is None:
            contract = current_contract
        elif current_contract != contract:
            errors.append("chunk records contain inconsistent chunker or policy values")

        for span_index, span in enumerate(record["source_spans"]):
            if span["end_offset"] <= span["start_offset"]:
                errors.append(
                    f"record[{index}].source_spans[{span_index}] must have "
                    "end_offset greater than start_offset"
                )

        expected_content_hash = blake3_hex(record["content"].encode("utf-8"))
        if record["content_hash"] != expected_content_hash:
            errors.append(f"record[{index}] content_hash does not match content")

        try:
            expected_chunk_id = chunk_id(
                document_id=document_identifier,
                source_spans=record["source_spans"],
                content_hash=record["content_hash"],
                chunker_id=record["chunker_id"],
                chunker_version=record["chunker_version"],
                chunk_policy_hash=record["chunk_policy_hash"],
            )
            if chunk_identifier != expected_chunk_id:
                errors.append(f"record[{index}] chunk_id does not match its identity projection")
        except (TypeError, ValueError) as exc:
            errors.append(f"record[{index}] chunk identity is invalid: {exc}")

        normalized.append(record)

    if errors:
        raise ChunkManifestValidationError(errors)
    return normalized


def serialize_chunk_manifest_records(
    records: Sequence[Mapping[str, Any]],
    *,
    schema_root: str | Path | None = None,
) -> bytes:
    """Serialize validated chunk records as canonical UTF-8 JSONL."""
    try:
        validator = load_validators(schema_root, names=("chunk",))["chunk"]
        normalized = _validate_record_set(records, validator)
        lines = [
            json.dumps(
                _ordered_value(record, validator.schema),
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            )
            for record in normalized
        ]
        return (("\n".join(lines) + "\n") if lines else "").encode("utf-8")
    except ChunkManifestValidationError:
        raise
    except (TypeError, ValueError) as exc:
        raise ChunkManifestValidationError([str(exc)]) from exc


def chunk_manifest_hash(manifest_bytes: bytes) -> str:
    """Return the BLAKE3 digest of the exact canonical JSONL bytes."""
    if not isinstance(manifest_bytes, bytes):
        raise TypeError("manifest_bytes must be bytes")
    return blake3_hex(manifest_bytes)


def _parse_jsonl(data: bytes) -> list[dict[str, Any]]:
    if not isinstance(data, bytes):
        raise ChunkManifestValidationError(["manifest bytes must be bytes"])
    if data.startswith(b"\xef\xbb\xbf"):
        raise ChunkManifestValidationError(["UTF-8 BOM is not permitted"])
    if b"\r" in data:
        raise ChunkManifestValidationError(["manifest must use LF line endings only"])
    if data and not data.endswith(b"\n"):
        raise ChunkManifestValidationError(["each JSONL record must end with LF"])
    if not data:
        return []

    records: list[dict[str, Any]] = []
    for index, line in enumerate(data[:-1].split(b"\n")):
        if not line:
            raise ChunkManifestValidationError([f"blank JSONL record at line {index + 1}"])
        try:
            value = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:

## Assistant

The serialization layer already enforces canonical JSONL, record ordering, contiguous per-document ordinals, consistent chunker/policy identity, content hashes, and deterministic chunk IDs.

The remaining question is whether the module constructs and validates manifest metadata, or whether that workflow is still missing. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && sed -n '175,420p' src/cics/corpus/chunk_manifest.py
```
