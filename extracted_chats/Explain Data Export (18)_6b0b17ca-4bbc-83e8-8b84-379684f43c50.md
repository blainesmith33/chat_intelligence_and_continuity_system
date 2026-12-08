# Explain Data Export (18)

- Conversation ID: `6b0b17ca-4bbc-83e8-8b84-379684f43c50`
- Exported: 2026-12-08T21:54:08.388Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

do it

## User

DATABASE INTEGRITY: \
ok \
&#x20;\
ROW COUNTS: \
conversations: 880 \
messages: 64,804 \
message_search: 43,926 \
&#x20;\
CURRENT DATABASE SHA-256: b0edb62dd8175d8dcb6fa7ef7cc1f027e601eadbd9eca63413d467ff4630cbc5 \
DATABASE SIZE: 915,435,520 bytes \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

The database checks passed:

- SQLite integrity: `ok`
- Conversations: 880
- Message nodes: 64,804
- FTS records: 43,926
- Database size: 915,435,520 bytes

These counts match the previously validated database. The Markdown regeneration did not invoke the database-writing code. However, because we did not record a pre-regeneration SHA-256, we cannot prove byte-for-byte that the database remained unchanged.

**One additional check remains:** SQLite's general integrity check does not independently verify the FTS5 index's internal consistency.

Run this:

```bash
python3 - <<'PY'
import sqlite3

db_path = "/home/deck/Documents/ChatGPT-Readable/Index/chatgpt_archive.sqlite"
db = sqlite3.connect(db_path)

try:
    db.execute("INSERT INTO message_search(message_search) VALUES('integrity-check')")
    print("FTS5 INTEGRITY: OK")
except sqlite3.DatabaseError as exc:
    print("FTS5 INTEGRITY: FAILED")
    print(exc)
finally:
    db.rollback()
    db.close()
PY
```

This invokes the FTS5 integrity check and rolls back the transaction. It does not rebuild the index.

## User

FTS5 INTEGRITY: OK \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

<badge color="success">Validation passed</badge>

The FTS5 integrity check also passed. That completes the database validation.

### Final validation results

| Component | Result |
|---|---|
| Source conversations | 880 |
| Markdown files | 880 |
| Rendered messages | 45,131 |
| Restored assistant messages | 609 |
| Omitted internal/empty messages | 18,793 |
| Total messages reconciled | 63,924 |
| SQLite integrity | OK |
| FTS5 integrity | OK |
| Database conversations | 880 |
| Database message nodes | 64,804 |
| FTS records | 43,926 |

### What is now established

- The Markdown visibility defect is corrected.
- The regenerated transcripts reconcile exactly with the source message population.
- SQLite and FTS5 are structurally sound.
- The database row counts remain consistent with the earlier validation.
- Byte-for-byte preservation of the database remains unproven because no pre-regeneration hash was captured.

**I consider the Markdown visibility correction and its validation complete.**

The next useful phase is converter fidelity validation beyond message visibility: attachments, citations, multimodal content, and graph-branch representation. That will help establish whether the readable archive is a faithful representation of the export rather than merely a complete message count.

## User

do it

## Assistant

We'll extend the fidelity audit across four areas: **attachments, citations, multimodal content, and conversation branches**.

The key distinction is that SQLite already passed exact source-JSON comparisons. Now we need to establish what the Markdown transcripts preserve, what they represent with placeholders, and what remains available only in the database.

First, we'll measure the original export and the regenerated Markdown corpus together. This is read-only; it will not modify either.

Run this single command:

```bash
python3 - <<'PY'
import os
import json
import zipfile
from collections import Counter
from pathlib import Path

source = (
    "/home/deck/Documents/OpenAI-export/Conversations/"
    "f9e6c17ed48e8b0d015b48c5c300d62fc06d045f188407b2b5479542daacee65"
    "-chatgpt-0001-part-0001.zip"
)
markdown_root = Path("/home/deck/Documents/ChatGPT-Readable/Conversations")

stats = Counter()
part_shapes = Counter()
part_types = Counter()
attachment_shapes = Counter()
citation_shapes = Counter()
reference_shapes = Counter()

with zipfile.ZipFile(source) as archive:
    files = sorted(
        n for n in archive.namelist()
        if os.path.basename(n).startswith("conversations-")
        and n.endswith(".json")
    )

    for filename in files:
        for conv in json.loads(archive.read(filename)):
            mapping = conv.get("mapping") or {}
            stats["conversations"] += 1
            stats["graph_nodes"] += len(mapping)
            stats["branch_points"] += sum(
                len(n.get("children") or []) > 1
                for n in mapping.values()
            )
            stats["branch_edges"] += sum(
                len(n.get("children") or [])
                for n in mapping.values()
                if len(n.get("children") or []) > 1
            )

            for node in mapping.values():
                msg = node.get("message")
                if not msg:
                    continue

                stats["messages"] += 1
                content = msg.get("content") or {}
                metadata = msg.get("metadata") or {}

                attachments = metadata.get("attachments") or []
                citations = metadata.get("citations") or []
                references = metadata.get("content_references") or []
                parts = content.get("parts") or []

                stats["attachment_occurrences"] += len(attachments)
                stats["citation_occurrences"] += len(citations)
                stats["content_reference_occurrences"] += len(references)
                stats["content_parts"] += len(parts)

                if attachments:
                    stats["messages_with_attachments"] += 1
                if citations:
                    stats["messages_with_citations"] += 1
                if references:
                    stats["messages_with_content_references"] += 1

                for item in attachments:
                    attachment_shapes[",".join(sorted(item.keys())) if isinstance(item, dict) else type(item).__name__] += 1

                for item in citations:
                    citation_shapes[",".join(sorted(item.keys())) if isinstance(item, dict) else type(item).__name__] += 1

                for item in references:
                    reference_shapes[",".join(sorted(item.keys())) if isinstance(item, dict) else type(item).__name__] += 1

                for part in parts:
                    if isinstance(part, str):
                        part_shapes["string"] += 1
                        part_types["string"] += 1
                    elif isinstance(part, dict):
                        part_shapes[",".join(sorted(part.keys()))] += 1
                        part_types[str(part.get("content_type") or part.get("type") or "untyped")] += 1
                        if part.get("asset_pointer"):
                            stats["asset_pointer_parts"] += 1
                        if part.get("image_asset_pointer"):
                            stats["image_asset_pointer_parts"] += 1
                        if part.get("audio"):
                            stats["audio_parts"] += 1
                        if part.get("video"):
                            stats["video_parts"] += 1
                    else:
                        part_shapes[type(part).__name__] += 1

md_files = list(markdown_root.rglob("*.md"))
stats["markdown_files"] = len(md_files)

for path in md_files:
    text = path.read_text(encoding="utf-8")
    stats["markdown_attachment_markers"] += text.count("[ATTACHMENT REFERENCE:")
    stats["markdown_omission_markers"] += text.count(
        "[Non-user-facing message omitted from transcript;"
    )

print("=== SOURCE COUNTS ===")
for key, value in sorted(stats.items()):
    print(f"{key}: {value}")

print("\n=== CONTENT PART TYPES ===")
for key, value in part_types.most_common():
    print(f"{value:>7}  {key}")

print("\n=== CONTENT PART SHAPES ===")
for key, value in part_shapes.most_common(20):
    print(f"{value:>7}  {key}")

print("\n=== ATTACHMENT METADATA SHAPES ===")
for key, value in attachment_shapes.most_common(15):
    print(f"{value:>7}  {key}")

print("\n=== CITATION METADATA SHAPES ===")
for key, value in citation_shapes.most_common(15):
    print(f"{value:>7}  {key}")

print("\n=== CONTENT REFERENCE METADATA SHAPES ===")
for key, value in reference_shapes.most_common(15):
    print(f"{value:>7}  {key}")
PY
```

This will tell us exactly which source structures the readable transcripts represent and which require a separate preservation or rendering decision.

## User

\=== SOURCE COUNTS === \
asset_pointer_parts: 2970 \
attachment_occurrences: 3810 \
branch_edges: 715 \
branch_points: 349 \
citation_occurrences: 3333 \
content_parts: 47902 \
content_reference_occurrences: 11080 \
conversations: 880 \
graph_nodes: 64804 \
markdown_attachment_markers: 2970 \
markdown_files: 880 \
markdown_omission_markers: 18793 \
messages: 63924 \
messages_with_attachments: 2598 \
messages_with_citations: 1199 \
messages_with_content_references: 4451 \
&#x20;\
\=== CONTENT PART TYPES === \
&#x20; 44932  string \
&#x20;  2970  image_asset_pointer \
&#x20;\
\=== CONTENT PART SHAPES === \
&#x20; 44932  string \
&#x20;  2634  asset_pointer,content_type,fovea,height,metadata,size_bytes,width \
&#x20;   336  asset_pointer,content_type,fovea,height,metadata,mime_type,size_bytes,width \
&#x20;\
\=== ATTACHMENT METADATA SHAPES === \
&#x20;  1050  id,mime_type,name,size \
&#x20;   945  height,id,is_big_paste,mime_type,name,size,source,width \
&#x20;   646  height,id,is_big_paste,library_file_id,mime_type,name,size,source,width \
&#x20;   313  id,is_big_paste,library_file_id,mime_type,name,size,source \
&#x20;   214  file_token_size,id,is_big_paste,mime_type,name,size,source \
&#x20;   209  file_token_size,id,is_big_paste,name,size,source \
&#x20;   184  id,is_big_paste,name,non_library_my_files_injest_upload,size,source \
&#x20;   104  access_kind,id,mime_type,name,size \
&#x20;    66  height,id,library_file_id,mime_type,name,size,width \
&#x20;    14  id,is_big_paste,library_persistence_reason,library_persistence_result,mime_type,name,size,source \
&#x20;    13  height,id,library_persistence_reason,library_persistence_result,mime_type,name,size,width \
&#x20;    13  access_kind,id,library_persistence_reason,library_persistence_result,mime_type,name,size \
&#x20;    12  id,is_big_paste,mime_type,name,size,source \
&#x20;    11  id,library_file_id,mime_type,name,size \
&#x20;    10  height,id,library_persistence_reason,library_persistence_result,mime_type,name,size,source,width \
&#x20;\
\=== CITATION METADATA SHAPES === \
&#x20;  3141  citation_format_type,end_ix,metadata,start_ix \
&#x20;   191  citation_format_type,end_ix,invalid_reason,start_ix \
&#x20;     1  citation_format_type,end_ix,start_ix \
&#x20;\
\=== CONTENT REFERENCE METADATA SHAPES === \
&#x20;  1698  alt,end_idx,error,fallback_items,items,matched_text,prefix,prompt_text,refs,safe_urls,start_idx,status,style,type \
&#x20;  1553  alt,cloud_doc_url,connector_id,drug_file_reference,end_idx,fff_metadata,id,input_pointer,library_artifact_type,library_file_id,matched_text,medical\
\_file_reference,name,page_range_end,page_range_start,snippet,source,start_idx,type \
&#x20;  1487  alt,category,data,end_idx,matched_text,prompt_text,refs,safe_urls,start_idx,type \
&#x20;  1443  alt,cloud_doc_url,connector_id,drug_file_reference,end_idx,fff_metadata,id,input_pointer,matched_text,medical_file_reference,name,page_range_end,pa\
ge_range_start,snippet,source,start_idx,type \
&#x20;   833  alt,end_idx,has_images,matched_text,prefix,prompt_text,refs,safe_urls,sources,start_idx,type \
&#x20;   741  alt,category,end_idx,entity_data,entity_index,extra_params,id,matched_text,metadata,name,notes,prefix,priority,prompt_text,refs,safe_urls,start_idx\
,status,type \
&#x20;   622  alt,end_idx,invalid,matched_text,prefix,prompt_text,refs,safe_urls,start_idx,type \
&#x20;   569  end_idx,matched_text,safe_urls,start_idx,type \
&#x20;   311  alt,end_idx,error,fallback_items,items,matched_text,prompt_text,refs,safe_urls,start_idx,status,style,type \
&#x20;   298  alt,end_idx,has_images,items,matched_text,prefix,prompt_text,refs,safe_urls,start_idx,style,type \
&#x20;   270  alt,end_idx,matched_text,prefix,prompt_text,refs,render_as,safe_urls,start_idx,type \
&#x20;   143  alt,end_idx,has_images,matched_text,prompt_text,refs,safe_urls,sources,start_idx,type \
&#x20;   128  alt,end_idx,item,layout,logo,matched_text,prefix,prompt_text,refs,safe_urls,start_idx,title,type \
&#x20;   126  alt,end_idx,matched_text,prefix,product,prompt_text,refs,render_as,safe_urls,start_idx,type \
&#x20;   110  alt,end_idx,markdown_context,matched_text,prefix,product,prompt_obj,prompt_text,refs,safe_urls,start_idx,type \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

This audit establishes several important results.

## 1. Attachments: exact occurrence-count match

<badge color="success">2,970 / 2,970 matched</badge>

- Original export: 2,970 asset-pointer parts.
- Regenerated Markdown: 2,970 attachment-reference markers.
- Attachment metadata: 3,810 occurrences across 2,598 messages.

The Markdown renderer preserves every asset pointer found in message content. However, the 3,810 attachment metadata records are a separate population; we have not yet verified that every metadata record is represented in the transcript.

## 2. Conversation branches: preserved in the source model

- 349 branch points.
- 715 outgoing edges from those branch points.
- 64,804 graph nodes.

The converter's Markdown renderer iterates through the mapping, so it represents alternate nodes. We still need to verify that the Markdown output makes parent-child relationships and branch structure sufficiently explicit for downstream reconstruction.

## 3. Citations and content references: not yet proven in Markdown

- 3,333 citation occurrences.
- 11,080 content-reference occurrences.
- 1,199 messages with citations.
- 4,451 messages with content references.

These structures are stored in the original message metadata and SQLite JSON fields. The Markdown renderer does not explicitly serialize those metadata structures. We should treat this as a known limitation rather than assume the citations are recoverable from the readable transcripts.

## 4. What remains to be tested

The important distinction is between preserving the underlying data and making that data usable in the readable archive.

| Data | SQLite | Markdown |
|---|---|---|
| Message content | Preserved | Rendered |
| Image/attachment pointers | Preserved | Rendered as markers |
| Attachment metadata | Preserved | Not explicitly rendered |
| Citation metadata | Preserved | Not explicitly rendered |
| Content-reference metadata | Preserved | Not explicitly rendered |
| Branch relationships | Preserved | Not explicitly explicit |

I would not change the converter yet. First, we should establish exactly how it traverses and renders the conversation graph.

Run:

```bash
sed -n '105,165p' \
  "/home/deck/Documents/OpenAI-export/tools/convert_chatgpt_export.py"
```

That will establish whether Markdown preserves graph ordering, node identity, and parent-child relationships, or merely emits all nodes in mapping order.

**My current assessment:** the SQLite archive is the authoritative preservation layer. Markdown is a readable derivative, but it is not yet demonstrated to be a lossless representation of the conversation structure.

## User

if not visible_transcript_message(msg): \
&#x20;       return ( \
&#x20;           f"[Non-user-facing message omitted from transcript; " \
&#x20;           f"role={role}, channel={channel}, " \
&#x20;           f"content_type={content_type}. Original retained in database.]" \
&#x20;       ) \
&#x20;\
&#x20;   heading = role.upper() \
&#x20;   if name: \
&#x20;       heading += f" ({name})" \
&#x20;\
&#x20;   body = message_text(msg) \
&#x20;   return f"\*\*{heading}\*\*\n\n{body or '[No plain-text content]'}" \
&#x20;\
def conversation_markdown(conv): \
&#x20;   mapping = conv.get("mapping") or {} \
&#x20;   current_node = conv.get("current_node") \
&#x20;\
&#x20;   lines = [ \
&#x20;       f"# {conv.get('title') or 'Untitled conversation'}", \
&#x20;       "", \
&#x20;       f"- Conversation ID: \`{conv.get('id')}\`", \
&#x20;       f"- Created (UTC): {timestamp(conv.get('create_time'))}", \
&#x20;       f"- Updated (UTC): {timestamp(conv.get('update_time'))}", \
&#x20;       f"- Current node: \`{current_node}\`", \
&#x20;       f"- Mapping nodes: {len(mapping)}", \
&#x20;       "", \
&#x20;       "---", \
&#x20;       "", \
&#x20;       "## Conversation graph", \
&#x20;       "", \
&#x20;       "All graph nodes are represented below. Alternate continuations " \
&#x20;       "are preserved as separate branches.", \
&#x20;       "" \
&#x20;   ] \
&#x20;\
&#x20;   roots = [ \
&#x20;       (node_id, node) \
&#x20;       for node_id, node in mapping.items() \
&#x20;       if node.get("parent") is None \
&#x20;   ] \
&#x20;\
&#x20;   visited = set() \
&#x20;\
&#x20;   def walk(node_id, depth=0, branch_label=None): \
&#x20;       if node_id in visited: \
&#x20;           lines.append( \
&#x20;               f"{'  ' \* depth}[Already represented node: \`{node_id}\`]" \
&#x20;           ) \
&#x20;           return \
&#x20;\
&#x20;       node = mapping.get(node_id) \
&#x20;       if node is None: \
&#x20;           lines.append(f"{'  ' \* depth}[Missing node: \`{node_id}\`]") \
&#x20;           return \
&#x20;\
&#x20;       visited.add(node_id) \
&#x20;       msg = node.get("message") or {} \
&#x20;       indent = "  " \* depth \
&#x20;\
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

This changes the assessment: the Markdown renderer does use a graph traversal, starting from root nodes, rather than simply iterating over mapping order.

One detail needs attention: `visited` prevents a node from being rendered twice, and `branch_label` is passed into `walk()`. We need to see how child nodes are traversed and whether branch identity is actually recorded.

Run the next section:

```bash
sed -n '155,225p' \
  "/home/deck/Documents/OpenAI-export/tools/convert_chatgpt_export.py"
```

I want to verify three things before judging graph fidelity:

1. Whether parent-child relationships are explicit in the output.
2. Whether sibling branches are distinguishable.
3. Whether every node is reached, including disconnected or malformed graph components.

No code changes yet.

## User

return \
&#x20;\
&#x20;       node = mapping.get(node_id) \
&#x20;       if node is None: \
&#x20;           lines.append(f"{'  ' \* depth}[Missing node: \`{node_id}\`]") \
&#x20;           return \
&#x20;\
&#x20;       visited.add(node_id) \
&#x20;       msg = node.get("message") or {} \
&#x20;       indent = "  " \* depth \
&#x20;\
&#x20;       if branch_label: \
&#x20;           lines.append(f"{indent}### {branch_label}") \
&#x20;           lines.append("") \
&#x20;\
&#x20;       lines.append(f"{indent}#### Node \`{node_id}\`") \
&#x20;       lines.append("") \
&#x20;\
&#x20;       if msg: \
&#x20;           lines.append( \
&#x20;               f"{indent}- Role: {(msg.get('author') or {}).get('role', 'unknown')}" \
&#x20;           ) \
&#x20;           lines.append(f"{indent}- Channel: {msg.get('channel')}") \
&#x20;           lines.append(f"{indent}- Timestamp (UTC): {timestamp(msg.get('create_time'))}") \
&#x20;           lines.append(f"{indent}- Status: {msg.get('status')}") \
&#x20;           lines.append("") \
&#x20;\
&#x20;       rendered = render_message(node) \
&#x20;       lines.append(indent + rendered.replace("\n", "\n" + indent)) \
&#x20;       lines.append("") \
&#x20;\
&#x20;       children = node.get("children") or [] \
&#x20;\
&#x20;       for index, child_id in enumerate(children): \
&#x20;           if len(children) > 1: \
&#x20;               label = f"Branch {index + 1}" \
&#x20;           else: \
&#x20;               label = None \
&#x20;\
&#x20;           walk(child_id, depth + 1, label) \
&#x20;\
&#x20;   for root_id, root in roots: \
&#x20;       walk(root_id) \
&#x20;\
&#x20;   # Preserve any disconnected or otherwise unreachable nodes. \
&#x20;   disconnected = [ \
&#x20;       node_id for node_id in mapping \
&#x20;       if node_id not in visited \
&#x20;   ] \
&#x20;\
&#x20;   if disconnected: \
&#x20;       lines.extend([ \
&#x20;           "---", \
&#x20;           "", \
&#x20;           "## Disconnected or unreachable nodes", \
&#x20;           "" \
&#x20;       ]) \
&#x20;       for node_id in disconnected: \
&#x20;           walk(node_id) \
&#x20;\
&#x20;   lines.extend([ \
&#x20;       "---", \
&#x20;       "", \
&#x20;       "## Transcript notes", \
&#x20;       "", \
&#x20;       "- Message IDs and graph relationships are retained in SQLite.", \
&#x20;       "- Alternate branches are not discarded.", \
&#x20;       "- Non-user-facing content is represented by omission markers.", \
&#x20;       "- Original message data and metadata are retained in SQLite.", \
&#x20;       "" \
&#x20;   ]) \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

Now we have the complete graph-rendering logic. The earlier concern about simple mapping-order output was incorrect.

The renderer does the following:

- Starts at every root node.
- Recursively follows each node's `children`.
- Indents descendants to represent graph depth.
- Labels sibling continuations `Branch 1`, `Branch 2`, etc.
- Tracks visited nodes to prevent duplicate rendering.
- Preserves disconnected or unreachable nodes in a separate section.
- Writes node IDs, roles, channels, timestamps, and statuses.
- Retains a reference to the authoritative SQLite graph.

This is a meaningful structural representation, not merely a flattened transcript.

There is one limitation: branch labels are positional, not semantic. `Branch 1` does not establish why a branch occurred or whether it was selected by the user.

The remaining fidelity gap is metadata serialization. The current Markdown renderer emits message content and image pointers, but not the full attachment, citation, or content-reference metadata. Those records remain preserved in SQLite.

Next, let's quantify that gap rather than assume all metadata is lost from the readable layer. This read-only audit checks whether attachment IDs, citation IDs, and content-reference IDs appear in their corresponding Markdown files.

Run:

```bash
python3 - <<'PY'
import os
import json
import zipfile
from pathlib import Path
from collections import Counter

source = (
    "/home/deck/Documents/OpenAI-export/Conversations/"
    "f9e6c17ed48e8b0d015b48c5c300d62fc06d045f188407b2b5479542daacee65"
    "-chatgpt-0001-part-0001.zip"
)
root = Path("/home/deck/Documents/ChatGPT-Readable/Conversations")

def ids_from_items(items, field):
    result = []
    for item in items or []:
        if isinstance(item, dict):
            value = item.get(field)
            if isinstance(value, str) and value:
                result.append(value)
            if field == "id" and isinstance(item.get("metadata"), dict):
                value = item["metadata"].get("id")
                if isinstance(value, str) and value:
                    result.append(value)
    return result

totals = Counter()
unique = {"attachments": set(), "citations": set(), "references": set()}
found = {"attachments": set(), "citations": set(), "references": set()}

with zipfile.ZipFile(source) as archive:
    files = sorted(
        n for n in archive.namelist()
        if os.path.basename(n).startswith("conversations-")
        and n.endswith(".json")
    )

    for filename in files:
        for conv in json.loads(archive.read(filename)):
            cid = conv.get("id")
            if not cid:
                continue

            try:
                year = __import__("datetime").datetime.fromtimestamp(
                    float(conv.get("create_time")),
                    __import__("datetime").timezone.utc
                ).strftime("%Y")
            except (ValueError, TypeError, OverflowError):
                year = "Unknown-Year"

            md_path = root / year / (
                f"{__import__('re').sub(r'[\\\\/:*?\"<>|]', '_', str(conv.get('title') or 'Untitled'))[:90].strip(' .') or 'Untitled'} [{cid}].md"
            )
            if not md_path.is_file():
                totals["markdown_file_missing"] += 1
                continue

            md = md_path.read_text(encoding="utf-8")

            for node in (conv.get("mapping") or {}).values():
                msg = node.get("message")
                if not msg:
                    continue
                meta = msg.get("metadata") or {}

                groups = {
                    "attachments": ids_from_items(meta.get("attachments"), "id"),
                    "citations": ids_from_items(meta.get("citations"), "id"),
                    "references": ids_from_items(meta.get("content_references"), "id"),
                }

                for group, values in groups.items():
                    totals[group + "_id_occurrences"] += len(values)
                    for value in values:
                        unique[group].add(value)
                        if value in md:
                            found[group].add(value)

for group in ("attachments", "citations", "references"):
    print(f"\n{group.upper()}")
    print("Unique metadata IDs:", len(unique[group]))
    print("IDs appearing in corresponding Markdown:", len(found[group]))
    print("IDs not found in corresponding Markdown:", len(unique[group] - found[group]))

print("\nMISSING MARKDOWN FILES:", totals["markdown_file_missing"])
PY
```

This will tell us how much of the metadata is directly discoverable in Markdown, separately from the fact that the complete source JSON is preserved in SQLite.

## User

ATTACHMENTS \
Unique metadata IDs: 3808 \
IDs appearing in corresponding Markdown: 2846 \
IDs not found in corresponding Markdown: 962 \
&#x20;\
CITATIONS \
Unique metadata IDs: 739 \
IDs appearing in corresponding Markdown: 0 \
IDs not found in corresponding Markdown: 739 \
&#x20;\
REFERENCES \
Unique metadata IDs: 1025 \
IDs appearing in corresponding Markdown: 6 \
IDs not found in corresponding Markdown: 1019 \
&#x20;\
MISSING MARKDOWN FILES: 0 \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

This confirms a significant limitation in the Markdown derivative. The underlying records are preserved in SQLite, but they are not consistently discoverable in the readable archive.

## Metadata discoverability results

| Metadata | Unique IDs | Found in Markdown | Not found |
|---|---:|---:|---:|
| Attachments | 3,808 | 2,846 | 962 |
| Citations | 739 | 0 | 739 |
| Content references | 1,025 | 6 | 1,019 |

All 880 Markdown files were found. The missing IDs are not caused by missing conversation files.

### Important qualification

These are identifier-presence measurements, not proof that 962 attachment records are missing from the archive.

- Attachment IDs can be represented by `asset_pointer` markers rather than metadata IDs.
- Citation IDs are not emitted by the current renderer.
- Content-reference IDs are not emitted as structured metadata.
- Some metadata IDs may be embedded in other fields or may not have a direct Markdown equivalent.

The findings establish that Markdown alone is not a reliable metadata reconstruction source.

## My recommendation

Keep the two-layer architecture:

1. **SQLite:** authoritative preservation of original messages, graph structure, metadata, citations, and references.
2. **Markdown:** human-readable conversation presentation, with explicit links back to source node IDs and metadata.

I recommend improving Markdown with structured metadata sections rather than trying to cram all source JSON into the conversation text.

Before designing that change, we should inspect the database schema and confirm that the relevant metadata fields can be retrieved directly and reliably.

Run this read-only command:

```bash
python3 - <<'PY'
import sqlite3

path = "/home/deck/Documents/ChatGPT-Readable/Index/chatgpt_archive.sqlite"
db = sqlite3.connect(path)

for table in ("messages", "conversations"):
    print(f"\n=== {table.upper()} ===")
    for row in db.execute(f"PRAGMA table_info({table})"):
        print(row[1], row[2])

print("\n=== MESSAGE METADATA SAMPLE ===")
row = db.execute("""
    SELECT conversation_id, node_id, metadata_json, content_json
    FROM messages
    WHERE metadata_json != '{}'
    LIMIT 1
""").fetchone()

if row:
    print("Conversation:", row[0])
    print("Node:", row[1])
    print("Metadata:", row[2][:3000])
    print("Content:", row[3][:1500])

db.close()
PY
```

We should not modify the converter until we know exactly which source structures can be rendered without losing information or introducing misleading interpretations.

## User

\=== MESSAGES === \
conversation_id TEXT \
node_id TEXT \
parent_id TEXT \
children_json TEXT \
message_id TEXT \
role TEXT \
author_name TEXT \
channel TEXT \
recipient TEXT \
status TEXT \
create_time REAL \
update_time REAL \
content_type TEXT \
text_content TEXT \
metadata_json TEXT \
content_json TEXT \
raw_json TEXT \
&#x20;\
\=== CONVERSATIONS === \
conversation_id TEXT \
title TEXT \
create_time REAL \
update_time REAL \
current_node TEXT \
message_count INTEGER \
branch_count INTEGER \
raw_json TEXT \
&#x20;\
\=== MESSAGE METADATA SAMPLE === \
Conversation: 696d35a6-8f34-832c-8736-988423ecbb5c \
Node: 03c0b872-d5ed-4927-b94c-21e8aecf96f0 \
Metadata: {"can_save":false,"developer_mode_connector_ids":[],"message_source":null,"request_id":"81dd7b75-163e-42f5-84a7-4497e6acc584","selected_github_rep\
os":[],"selected_sources":[],"serialization_metadata":{"custom_symbol_offsets":[]},"turn_exchange_id":"5fa70ea2-ef4d-48ff-b6c7-cc96efd29793"} \
Content: {"content_type":"text","parts":["AI Diagnostician – Project Index"]} \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

The schema confirms that the SQLite database preserves substantially more than the readable Markdown export.

**The important distinction is that the database has three preservation layers per message:**

- `content_json` — structured message content, including heterogeneous parts and multimodal payload references.
- `metadata_json` — message-level metadata, including citations, content references, and other annotations.
- `raw_json` — the original serialized message object, providing a source-level fallback.

The sample also confirms that `text_content` is a derived convenience field, not a complete representation of the message. The schema separately preserves `role`, `channel`, `recipient`, `status`, timestamps, and graph relationships.

This is a sound foundation for a loss-aware archive. It does not yet prove that every source field is faithfully populated in every row; that requires comparing selected database records against their original export objects.

**Next check: verify what `raw_json` actually contains.** We need to establish whether it retains the complete original message object or a transformed subset.

Run this read-only command:

```bash
python3 - <<'PY'
import sqlite3

path = "/home/deck/Documents/ChatGPT-Readable/Index/chatgpt_archive.sqlite"
db = sqlite3.connect(path)

row = db.execute("""
    SELECT role, channel, content_type, metadata_json,
           content_json, raw_json
    FROM messages
    WHERE raw_json IS NOT NULL
      AND raw_json != '{}'
    LIMIT 1
""").fetchone()

if row:
    for name, value in zip(
        ("ROLE", "CHANNEL", "CONTENT TYPE", "METADATA JSON",
         "CONTENT JSON", "RAW JSON"),
        row
    ):
        print(f"\n=== {name} ===")
        print(str(value)[:4000])

db.close()
PY
```

The key comparison is whether `raw_json` contains the same original `author`, `content`, `metadata`, and other source fields represented by the database columns.

## User

\=== ROLE === \
user \
&#x20;\
\=== CHANNEL === \
None \
&#x20;\
\=== CONTENT TYPE === \
text \
&#x20;\
\=== METADATA JSON === \
{"can_save":false,"developer_mode_connector_ids":[],"message_source":null,"request_id":"81dd7b75-163e-42f5-84a7-4497e6acc584","selected_github_repos":[],"se\
lected_sources":[],"serialization_metadata":{"custom_symbol_offsets":[]},"turn_exchange_id":"5fa70ea2-ef4d-48ff-b6c7-cc96efd29793"} \
&#x20;\
\=== CONTENT JSON === \
{"content_type":"text","parts":["AI Diagnostician – Project Index"]} \
&#x20;\
\=== RAW JSON === \
{"children":["6d9f4499-3075-466d-8e09-fa01a4dba471"],"id":"03c0b872-d5ed-4927-b94c-21e8aecf96f0","message":{"author":{"metadata":{},"name":null,"role":"user\
"},"channel":null,"content":{"content_type":"text","parts":["AI Diagnostician – Project Index"]},"create_time":1768764840.521,"end_turn":null,"id":"03c0b872\
-d5ed-4927-b94c-21e8aecf96f0","metadata":{"can_save":false,"developer_mode_connector_ids":[],"message_source":null,"request_id":"81dd7b75-163e-42f5-84a7-449\
7e6acc584","selected_github_repos":[],"selected_sources":[],"serialization_metadata":{"custom_symbol_offsets":[]},"turn_exchange_id":"5fa70ea2-ef4d-48ff-b6c\
7-cc96efd29793"},"recipient":"all","status":"finished_successfully","update_time":null,"weight":1.0},"parent":"client-created-root"} \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

This sample confirms that `raw_json` retains the original **graph node wrapper**, not merely a copy of the normalized message columns.

It contains:

- Node-level `id`, `parent`, and `children`.
- The nested original `message` object.
- Original `author` structure, including `name`, `role`, and author metadata.
- Original `content`, `metadata`, `recipient`, `status`, timestamps, `end_turn`, and `weight`.

The database therefore preserves both the normalized fields for querying and the source structure for reconstruction. In this sample, the normalized `node_id`, `children_json`, `content_json`, and `metadata_json` correspond to values inside `raw_json`.

One important qualification: this is one sample, not a corpus-wide equivalence test. Also, the sample's parent is `client-created-root`, which confirms that structural graph information is retained rather than flattened into a simple transcript.

**Next: run a corpus-wide consistency check.** This will test whether the normalized message columns agree with the corresponding fields inside `raw_json` across all 63,924 messages, rather than relying on a single example.

Run this read-only audit:

```bash
python3 - <<'PY'
import sqlite3, json
from collections import Counter

path = "/home/deck/Documents/ChatGPT-Readable/Index/chatgpt_archive.sqlite"
db = sqlite3.connect(path)

checks = Counter()
examples = {}

fields = {
    "node_id": lambda r: r.get("id"),
    "parent_id": lambda r: r.get("parent"),
    "children_json": lambda r: r.get("children"),
    "message_id": lambda r: (r.get("message") or {}).get("id"),
    "role": lambda r: ((r.get("message") or {}).get("author") or {}).get("role"),
    "author_name": lambda r: ((r.get("message") or {}).get("author") or {}).get("name"),
    "channel": lambda r: (r.get("message") or {}).get("channel"),
    "recipient": lambda r: (r.get("message") or {}).get("recipient"),
    "status": lambda r: (r.get("message") or {}).get("status"),
    "create_time": lambda r: (r.get("message") or {}).get("create_time"),
    "update_time": lambda r: (r.get("message") or {}).get("update_time"),
    "content_type": lambda r: ((r.get("message") or {}).get("content") or {}).get("content_type"),
    "metadata_json": lambda r: (r.get("message") or {}).get("metadata") or {},
    "content_json": lambda r: (r.get("message") or {}).get("content") or {},
}

columns = list(fields)
query = "SELECT " + ", ".join(columns) + ", raw_json FROM messages"

total = 0
missing_raw = 0
invalid_raw = 0

for row in db.execute(query):
    total += 1
    values = dict(zip(columns, row[:-1]))
    raw_text = row[-1]

    if not raw_text:
        missing_raw += 1
        continue

    try:
        raw = json.loads(raw_text)
    except Exception:
        invalid_raw += 1
        continue

    for col, extract in fields.items():
        expected = extract(raw)
        actual = values[col]

        if col in ("children_json", "metadata_json", "content_json"):
            try:
                actual = json.loads(actual) if actual else None
            except Exception:
                actual = "<INVALID JSON>"

        if actual != expected:
            checks[col] += 1
            if col not in examples:
                examples[col] = {
                    "node_id": values["node_id"],
                    "database": str(actual)[:300],
                    "raw_json": str(expected)[:300],
                }

print("MESSAGES:", total)
print("MISSING RAW JSON:", missing_raw)
print("INVALID RAW JSON:", invalid_raw)
print("\nCOLUMN MISMATCH COUNTS:")
for col in fields:
    print(f"{col}: {checks[col]}")

print("\nFIRST MISMATCH EXAMPLES:")
for col, example in examples.items():
    print(col, example)

db.close()
PY
```

This will tell us which normalized columns are exact copies of source fields and whether any discrepancies need investigation.

## User

MESSAGES: 64804 \
MISSING RAW JSON: 0 \
INVALID RAW JSON: 0 \
&#x20;\
COLUMN MISMATCH COUNTS: \
node_id: 0 \
parent_id: 0 \
children_json: 0 \
message_id: 0 \
role: 0 \
author_name: 0 \
channel: 0 \
recipient: 0 \
status: 0 \
create_time: 0 \
update_time: 0 \
content_type: 0 \
metadata_json: 0 \
content_json: 0 \
&#x20;\
FIRST MISMATCH EXAMPLES: \
(**deck@ExosSteamDeck Documents**)$ \
&#x20;\
&#x20;

## Assistant

<badge color="success">All 64,804 rows passed</badge>

This is a strong result: **zero missing raw records, zero invalid JSON records, and zero mismatches across all 14 normalized fields tested.**

That establishes a verified property of this database:

- Every message row has parseable `raw_json`.
- Every tested normalized field exactly matches its corresponding value in the raw graph node.
- Nested `metadata_json` and `content_json` also match exactly.
- Node identity and parent-child graph relationships agree with the raw source representation.

The normalized database is not silently drifting from its retained source objects in these tested fields.

The remaining stronger test is source-to-database fidelity: compare every stored `raw_json` node against the actual node object in the original export. That would establish whether the retained raw records are faithful to the export itself, not just internally consistent with the normalized columns.

Run this read-only comparison:

```bash
python3 - <<'PY'
import sqlite3, json, zipfile
from pathlib import Path
from collections import Counter

source = Path("/home/deck/Documents/OpenAI-export/Conversations")
db_path = "/home/deck/Documents/ChatGPT-Readable/Index/chatgpt_archive.sqlite"

db = sqlite3.connect(db_path)

counts = Counter()
examples = []

for archive in sorted(source.rglob("*.zip")):
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            if not Path(member).name.startswith("conversations-") or not member.endswith(".json"):
                continue

            conversations = json.loads(z.read(member))

            for conv in conversations:
                cid = conv.get("id")
                mapping = conv.get("mapping") or {}
                counts["source_conversations"] += 1
                counts["source_nodes"] += len(mapping)

                rows = db.execute(
                    "SELECT node_id, raw_json FROM messages WHERE conversation_id = ?",
                    (cid,)
                ).fetchall()

                stored = {node_id: json.loads(raw) for node_id, raw in rows}

                if not rows:
                    counts["conversations_without_db_rows"] += 1

                for node_id, source_node in mapping.items():
                    if node_id not in stored:
                        counts["source_nodes_missing_from_db"] += 1
                        if len(examples) < 10:
                            examples.append(("MISSING", cid, node_id))
                    elif source_node != stored[node_id]:
                        counts["raw_node_mismatches"] += 1
                        if len(examples) < 10:
                            examples.append(("MISMATCH", cid, node_id))

                for node_id in stored.keys() - mapping.keys():
                    counts["extra_db_nodes"] += 1
                    if len(examples) < 10:
                        examples.append(("EXTRA", cid, node_id))

print("=== SOURCE-TO-DATABASE FIDELITY ===")
for key, value in counts.items():
    print(f"{key}: {value}")

print("\nEXAMPLES:")
for item in examples:
    print(item)

db.close()
PY
```

This is the decisive raw-node comparison. A zero-mismatch result would establish exact structural equality for every graph node tested.
