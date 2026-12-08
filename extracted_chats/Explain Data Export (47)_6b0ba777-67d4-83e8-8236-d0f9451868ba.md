# Explain Data Export (47)

- Conversation ID: `6b0ba777-67d4-83e8-8236-d0f9451868ba`
- Exported: 2026-12-08T21:59:12.321Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

We're past the initial foundation work, but **we are not at the point where chunking can safely begin yet**.

The progress is real. The remaining work is primarily contract integration and artifact lifecycle—not rebuilding the foundations.

## Current position

| Area | Status |
|---|---|
| Canonical schemas | <badge color="success">Implemented</badge> |
| Provenance and deterministic identity | <badge color="success">Implemented</badge> |
| Graph integrity validation | <badge color="success">Implemented</badge> |
| Configuration and policy projections | <badge color="success">Implemented; integration review needed</badge> |
| ChatGPT export parser | <badge color="success">Validated against 28 exports</badge> |
| R3 corpus controls and deterministic manifest ordering | <badge color="warning">Remaining</badge> |
| R1 artifact lifecycle and audit controls | <badge color="warning">Remaining</badge> |
| R2 chunker contract | <badge color="warning">Remaining</badge> |
| Embedding manifest, vector payload, retrieval contracts | <badge color="warning">Remaining</badge> |
| Registry authority and final readiness review | <badge color="warning">Remaining</badge> |

These are the gates from the previously established CICS sequence, not a new process. <MemoryCite />

## How much remains?

I would describe our position as:

- **Foundation:** substantially complete.
- **Consolidation:** underway.
- **Chunking readiness:** not yet established.

The biggest remaining work is R3 and R1: making sure corpus membership, ordering, artifact identity, lifecycle, and auditability are settled before derived data is created.

Then we resolve the R2 chunking contract and its downstream embedding/vector dependencies.

## My recommended next step

Inspect the existing `CICS_SCHEMA_AND_MANIFEST_CONTRACT.md` and the R1/R2/R3 donor artifacts. We should reconcile what already exists against the contracts, promote only what meets the agreed standards, and avoid duplicating completed work.

**Bottom line:** We're considerably closer than when we started, but I would not call us one step away from chunking. We have a defined, finite sequence of remaining gates. The parser milestone removes one significant uncertainty; it doesn't bypass the corpus and artifact controls.

## User

## **My recommended next step**

Inspect the existing `CICS_SCHEMA_AND_MANIFEST_CONTRACT.md` and the R1/R2/R3 donor artifacts. We should reconcile what already exists against the contracts, promote only what meets the agreed standards, and avoid duplicating completed work.



**Bottom line:** We're considerably closer than when we started, but I would not call us one step away from chunking. We have a defined, finite sequence of remaining gates. The parser milestone removes one significant uncertainty; it doesn't bypass the corpus and artifact controls.





lets do it

## Assistant

Let's resume the established CICS sequence, using the existing contract as the authority—not creating a parallel set of requirements.

I have the locations and prior decisions:

- **Contract:** `docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md`
- **R1 donors:** `recovery/donor_snapshots/R1/` — artifact lifecycle and promotion
- **R2 donors:** `recovery/donor_snapshots/R2/` — chunking, embeddings, vectors, retrieval, registry
- **R3 donors:** `recovery/donor_snapshots/R3/` — corpus manifests, hashing, validation, determinism
- **Inventory:** `recovery/manifests/CICS_DONOR_SOURCE_INVENTORY.tsv`

One important prior finding: R3's `manifest_builder.py` is a useful serialization and determinism reference, but it is not suitable for wholesale promotion. Its path-derived document IDs and legacy record fields conflict with the current identity and schema contracts.

## Step 1 — inspect the authority and donor inventory

From the CICS repository root, run this single command:

```bash
printf '%s\n' '--- CONTRACT ---' &&
sed -n '1,280p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md &&
printf '\n%s\n' '--- DONOR INVENTORY ---' &&
cat recovery/manifests/CICS_DONOR_SOURCE_INVENTORY.tsv &&
printf '\n%s\n' '--- DONOR FILES ---' &&
find recovery/donor_snapshots/R1 recovery/donor_snapshots/R2 recovery/donor_snapshots/R3 -type f -printf '%p\n' | sort
```

We'll use that output to map each donor to its contract requirements, identify what's already implemented, and select the first actual promotion candidate. **No file changes in this inspection step.**

## User

R2      metadata/doc_11573_chunk_5.json 185     d824c66cbb25c7bec7d6c56a7c4c6d9b94ea9ee61f711b15fdfa3af706397db8 \
R2      metadata/doc_11573_chunk_60.json        186     c9084408f49c88307dcad93a724f1f806f4c90aff18c57c8fc96156fa8f624f7 \
R2      metadata/doc_11573_chunk_61.json        186     2b7a2e464d2f07404c1235c262b5a12823f27a78294c462e5a8d5307aa9f6a38 \
R2      metadata/doc_11573_chunk_70.json        186     396bf40280c9e2bbc7c20f3ab04c8bc9b25d49f95a5b5aa66b8b8e04ca34b271 \
R2      metadata/doc_11573_chunk_79.json        186     d806adcb50fcf83dc363c87d1ffbac9ff7707d364d0720c81ff9aee43ec4c499 \
R2      metadata/doc_11573_chunk_80.json        186     cc380977d4fb556bcdd82c08f5e835d9d67fba9ba5e483b872823374edc72c00 \
R2      metadata/doc_11573_chunk_81.json        186     caa2719c46ae7aee69354e8c897ebf2b1f4dd9c6ceab21245aabe66e48292825 \
R2      metadata/doc_11573_chunk_82.json        186     d8dc00f929dd758da9109c906610e9511ae52e2649fa1e0d595398348985d3bb \
R2      metadata/doc_11573_chunk_83.json        186     c2dfbcaa11beff66e1d9c561e9b71e0e529ff284374eb9784d3c79ab5ba605c3 \
R2      metadata/doc_11573_chunk_87.json        186     b0086b8cd9bb5c21607375f7f72d58e893a7ef0cca4db667a7964c49516f77a1 \
R2      metadata/doc_11573_chunk_91.json        186     5687afd9d03e3de8e96b7cc5d83cfcbd2fec4712d77389eb63e260f614c81f5a \
R2      metadata/doc_11573_chunk_93.json        186     e42f7fc170fa5148bcd4b35c931c065893e7ca2ad2fc615cd359a3ec8eb1814c \
R2      runtime/chat_embedding_checkpoint.json  206     4b8620ecc9edea1432674a69ba993b982dbfeb0b1c15b7351ee5d022acb723cb \
R2      runtime/embedding_checkpoint.json       211     26d49a60c9c8b63ccf8b8777ad14e415cf38de7c6531a0a7f2c9e0c579a49536 \
R2      schemas/entity_schema.json      2242    27f1296c1930f6542f32b2917c401dfcb3ff92bbd97ddf40ba0846accfbffae0 \
R2      scripts/arena_mode.sh   1519    4eccff064ff8c032898231c0c89b14cf0201964a8c7eee187b7eb19720dade88 \
R2      scripts/build_authoritative_registry.py 16452   721cdcfd1200a9d05a484d37154d7bb702abb7f43ed0a9f45a11e4a3ded40489 \
R2      scripts/chunk_chat_corpus.py    10426   61599ff322013659525d0803bbd1aebbffd948a5aef34a12e0b989e47a204af1 \
R2      scripts/chunk_coding_corpus.py  1290    aa14cfeed513f6dcb7cc2d03fb493d6bb0b0b5e1986bb7ae1dfd5519a5398d6f \
R2      scripts/create_embeddings.py    13072   61730deefdfc57042d6c52a1f31b81976789220bf818c59d9e1c7cd749bdbc98 \
R2      scripts/embedding_guard.sh      3040    7d0730a7a00bcfd9355dbd60b774510eaa0c5e5cfd80798552e486905158a97d \
R2      scripts/extract_projects.py     3990    4ff4d298108deba936d9ba4a2e39272bd8b06c85262adb2f6c7e20aae5fdbd1d \
R2      scripts/load_chat_embeddings_to_qdrant.py       4493    ad9b2ae7f8b9487babce78496590dd390438fc2307aa223735bba75b6a757238 \
R2      scripts/normalize_projects.py   7450    e8051e782a414411a688c6c56c7672a7be5c8884bed694a2e22ad5a1998d9110 \
R2      scripts/qualify_projects.py     6968    80c8372e6d7de598b45556789ae32e92efe0f277708fe9cc13535fcc8ce503bb \
R2      scripts/query_chat_rag.py       1103    deea6275dfc4bd34a64961fffec7f79129ae291c41efe86ed43a752043c3f406 \
R2      vector_store/qdrant/aliases/data.json   2       44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a \
R2      vector_store/qdrant/collections/chat_rag/0/newest_clocks.json   101     4ef19e49211a449dad4dcfc8bea15c65c4bc3df97a253d3731fb368b10ff824b \
R2      vector_store/qdrant/collections/chat_rag/0/replica_state.json   87      d0146c03bc5d22ea80a6376d13001f7c83ffaa2b0853d22bd4fbd51e30b98a77 \
R2      vector_store/qdrant/collections/chat_rag/0/shard_config.json    21      65066de734166009a72a33b3e77c38e0c61565edae6492fbce864738e2f38328 \
R2      vector_store/qdrant/collections/chat_rag/config.json    639     3bf30ee1775dceaa02a15be2200d3e8af8848782e7cb32b7da27846b6772490f \
R2      vector_store/qdrant/collections/chat_rag/shard_key_mapping.json 2       4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945 \
R2      vector_store/qdrant/collections/coding_chunks_v1/0/newest_clocks.json   100     a2e6d3be1cb80480a3c2ee8f6767b50abf41dc02e9c1224a9503111d829aea9e \
R2      vector_store/qdrant/collections/coding_chunks_v1/0/replica_state.json   87      d0146c03bc5d22ea80a6376d13001f7c83ffaa2b0853d22bd4fbd51e30b98a77 \
R2      vector_store/qdrant/collections/coding_chunks_v1/0/shard_config.json    21      65066de734166009a72a33b3e77c38e0c61565edae6492fbce864738e2f38328 \
R2      vector_store/qdrant/collections/coding_chunks_v1/config.json    639     3bf30ee1775dceaa02a15be2200d3e8af8848782e7cb32b7da27846b6772490f \
R2      vector_store/qdrant/collections/coding_chunks_v1/shard_key_mapping.json 2       4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945 \
R2      vector_store/qdrant/raft_state.json     355     46d774c9edf00f61159701c0995523b8bf8ee53343f828f72870cd392cc625c0 \
R3      audit_report.json       260     b52a36e811db4562e4c0917cb2a6e116e5d2a5f0bfeab0bc21cce54190985e18 \
R3      audit_report.py 4285    8be2dea335f280c13c18417330f759ce1c8a7a6e3e7f6a592751076421d7bd9e \
R3      canonical_control_layer_config.json     5769    39650205f5cd15e8fbc5f3e9f0f90e027aefb6defa77217a7da53d5536e8111d \
R3      determinism_verifier.py 850     bc81972893acd0937b990522a1092a133e8087d59dfc218c30319c0060587cb9 \
R3      directory_builder.py    5667    a4195aff3540bd70ab2b040ea910ab3cf52adc435eda19cb211f753bba80c5f2 \
R3      hashing.py      2537    4d7521701140ac5297354c7277adf61af10be01a86c38744f2c230e909343fb3 \
R3      manifest_builder.py     5446    0c340730e8649bb18fb12b352701f4476919152d8be41cebc9224b956d0bdd26 \
R3      metadata_schema_v1.json 2366    00b568cbaddf6a5a609c9e0af2a138ac517585231f0a4ad22041ae93623cf313 \
R3      metadata_validator.py   3168    f7924d131079521d4519d8fbb7b315bc4a86f267ea1b5329c70ac15c98a588aa \
&#x20;\
\--- DONOR FILES --- \
recovery/donor_snapshots/R1/approve_artifact.py \
recovery/donor_snapshots/R1/artifact_input.py \
recovery/donor_snapshots/R1/artifact_meta.py \
recovery/donor_snapshots/R1/artifact_paths.py \
recovery/donor_snapshots/R1/artifact_state.py \
recovery/donor_snapshots/R1/COMMANDS.md \
recovery/donor_snapshots/R1/config/paths.json \
recovery/donor_snapshots/R1/delete_committed_artifact.py \
recovery/donor_snapshots/R1/delete_staged_artifact.py \
recovery/donor_snapshots/R1/list_artifacts.py \
recovery/donor_snapshots/R1/parse_and_write.py \
recovery/donor_snapshots/R1/policies/roots.json \
recovery/donor_snapshots/R1/policy_loader.py \
recovery/donor_snapshots/R1/promote_artifact.py \
recovery/donor_snapshots/R1/purge_approved_staging.py \
recovery/donor_snapshots/R1/purge_rejected_staging.py \
recovery/donor_snapshots/R1/reject_artifact.py \
recovery/donor_snapshots/R1/scripts/chunk_documents.py \
recovery/donor_snapshots/R1/scripts/create_embeddings.py \
recovery/donor_snapshots/R1/show_artifact_status.py \
recovery/donor_snapshots/R1/stage_artifact.py \
recovery/donor_snapshots/R1/status_report.py \
recovery/donor_snapshots/R1/summarize_artifacts.py \
recovery/donor_snapshots/R1/write_file.py \
recovery/donor_snapshots/R2/config/paths.json \
recovery/donor_snapshots/R2/runtime/chat_embedding_checkpoint.json \
recovery/donor_snapshots/R2/runtime/embedding_checkpoint.json \
recovery/donor_snapshots/R2/schemas/entity_schema.json \
recovery/donor_snapshots/R2/scripts/arena_mode.sh \
recovery/donor_snapshots/R2/scripts/build_authoritative_registry.py \
recovery/donor_snapshots/R2/scripts/chunk_chat_corpus.py \
recovery/donor_snapshots/R2/scripts/chunk_coding_corpus.py \
recovery/donor_snapshots/R2/scripts/create_embeddings.py \
recovery/donor_snapshots/R2/scripts/embedding_guard.sh \
recovery/donor_snapshots/R2/scripts/extract_projects.py \
recovery/donor_snapshots/R2/scripts/load_chat_embeddings_to_qdrant.py \
recovery/donor_snapshots/R2/scripts/normalize_projects.py \
recovery/donor_snapshots/R2/scripts/qualify_projects.py \
recovery/donor_snapshots/R2/scripts/query_chat_rag.py \
recovery/donor_snapshots/R3/audit_report.json \
recovery/donor_snapshots/R3/audit_report.py \
recovery/donor_snapshots/R3/canonical_control_layer_config.json \
recovery/donor_snapshots/R3/determinism_verifier.py \
recovery/donor_snapshots/R3/directory_builder.py \
recovery/donor_snapshots/R3/hashing.py \
recovery/donor_snapshots/R3/manifest_builder.py \
recovery/donor_snapshots/R3/metadata_schema_v1.json \
recovery/donor_snapshots/R3/metadata_validator.py \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;&#x20;

the metadata extends out of the screen

## Assistant

That's fine. The output is truncated at the bottom, and the contract section and beginning of the inventory aren't visible in what you pasted. We have the donor file inventory, but not enough to reconcile it against the contract yet.

Let's retrieve the contract in smaller sections, starting with its headings and opening section. Run this one command:

```bash
printf '%s\n' '--- CONTRACT HEADINGS ---'
grep -nE '^(#|[-*] )' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '\n%s\n' '--- CONTRACT: LINES 1–140 ---'
sed -n '1,140p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

Paste that output. We'll inspect R1, R2, and R3 in focused sections afterward, rather than dumping the entire inventory into the terminal at once.

## User

--- CONTRACT HEADINGS ---
1:# CICS Schema and Manifest Contract
11:## 1. Contract objectives
15:- source identity inferred from filesystem paths;
16:- document identity changing when a corpus moves;
17:- independently sorted directory scans defining downstream row correspondence;
18:- chunk identity encoded only in filenames;
19:- embedding matrices with no durable row-to-chunk manifest;
20:- vector loader/query disagreement over `chunk_id` type and meaning;
21:- artifact state stored only in mutable sidecars without an append-only event model;
22:- entity IDs regenerated from display names;
23:- corpus taxonomies embedded directly in validation code;
24:- generated runtime state being mistaken for authoritative source records.
30:## 2. Schema family
54:## 3. Schema conventions
58:- explicit `schema_id` field;
59:- explicit `schema_version` integer;
60:- `additionalProperties: false` unless a future schema explicitly documents an extension object;
61:- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (`src_`, `doc_`, `msg_`, `node_`, `edge_`, `chk_`, `emb_`, `art_`, `ent_`);
62:- content hashes serialized separately from logical IDs;
63:- no required machine-specific absolute path field;
64:- timestamps, where present, use UTC RFC 3339 / ISO-8601 form;
65:- arrays whose order is semantically meaningful preserve order explicitly;
66:- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing;
67:- nullable fields are explicit rather than represented by missing/ambiguous sentinel strings;
68:- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation.
72:## 4. Canonical serialization and manifest hashing
78:- UTF-8, no BOM;
79:- one JSON object per line;
80:- `\n` newline;
81:- fixed canonical field order per record type;
82:- compact separators `,` and `:`;
83:- no insignificant whitespace;
84:- deterministic array ordering where the array is defined as order-insensitive;
85:- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding;
86:- exactly one trailing newline at end of file.
92:## 5. Manifest ordering rule
98:- source manifest: `source_id`;
99:- document manifest: `document_id`;
100:- message manifest: `(document_id, source_order, message_id)`;
101:- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
102:- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
103:- entity registry: `entity_id`.
107:## 6. `source_record_v1`
111:### Required fields
122:### Optional fields
131:### Semantics
133:- `source_id` follows the content-addressed source rule in the identity contract.
134:- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
135:- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
136:- `observed_name` may record the filename presented at registration but is not identity or location authority.
137:- `byte_length` is the exact registered byte count.
139:### Explicit exclusions
143:- absolute path;
144:- machine name;
145:- mount point;
146:- import working directory;
147:- current storage URI.
151:## 7. `document_record_v1`
155:### Required fields
168:### Optional fields
179:### `source_locator`
183:### Semantics
185:- `document_id` follows the native-ID-preferred/fallback rule already established.
186:- `native_document_id`, when present, preserves the provider/export identifier verbatim.
187:- parser identity/version is required because parser behavior can change normalized interpretation without altering raw source bytes.
188:- `content_hash`, when present, hashes the canonical normalized document representation, not the raw source file.
190:## 8. `message_record_v1`
194:### Required fields
210:### Optional fields
222:### Semantics
224:- `source_order` is deterministic within the normalized document view.
225:- `role` must use a controlled vocabulary defined by the parser/source-format contract; unknown provider-specific roles must not silently become `user` or `assistant`.
226:- `content_hash` hashes the canonical normalized message content.
227:- `source_locator` preserves enough source-local detail to trace the normalized message to the registered source.
228:- branch/mapping relationships may be preserved without forcing every source format into one tree model.
232:### Graph record family
236:#### 8.1 `conversation_graph_record_v1`
260:- `document_id` identifies the containing canonical document.
261:- `current_node_id` identifies the current graph node, or is null when the source provides no current-node pointer.
262:- `source_locator` identifies the source location from which the graph was parsed.
263:- The envelope owns the current-node pointer; it does not duplicate node or edge topology.
265:#### 8.2 `graph_node_record_v1`
293:- `node_id` is the canonical document-scoped node identity.
294:- `native_node_id` preserves the native graph-node identifier.
295:- `parent_node_id` and `child_node_ids` preserve the source mapping's parent/child projection where that projection is directly available.
296:- `message_id` identifies the independently normalized message associated with the node, or is null for structural nodes.
297:- Parent/child fields are a projection, not a universal substitute for all graph relationships.
298:- A node may exist without a message. A message remains independently addressable.
300:#### 8.3 `graph_edge_record_v1`
338:- `native_node_id` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails.
339:- `node_id` is the canonical graph-node ID when resolution is unique; otherwise it is null.
340:- `resolution_status` is one of `resolved`, `unresolved`, or `ambiguous`.
341:- `candidate_node_ids` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints.
342:- An unresolved or ambiguous endpoint does not invalidate or delete the edge.
343:- `relationship_type` preserves the native relationship semantics; it must not be silently rewritten as parent/child.
344:- `edge_ordinal` preserves deterministic source order within the containing document and is not identity.
345:- `edge_id` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship locator and ordinal when it is not.
350:## 9. Source/document/message/graph manifests
365:### Manifest responsibilities
367:- `sources_manifest.jsonl` registers original source objects.
368:- `documents_manifest.jsonl` identifies canonical logical documents derived from registered sources.
369:- `messages_manifest.jsonl` contains normalized message records.
370:- `conversation_graphs_manifest.jsonl` contains one graph envelope per document with graph topology.
371:- `graph_nodes_manifest.jsonl` contains every native graph node, including nodes without messages.
372:- `graph_edges_manifest.jsonl` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints.
376:### Manifest metadata
397:## 10. `chunk_record_v1`
401:### Required fields
417:### Optional fields
429:### `source_spans`
443:### Semantics
445:- `chunk_id` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash.
446:- `chunk_ordinal` is a deterministic position inside one document build and is not identity.
447:- `content` is canonical retrieval/embedding text for the chunk.
448:- `section`, `language`, and `entity_refs` are descriptive/classification metadata and may not replace source provenance.
450:### Historical correction
460:## 11. Chunk manifest
489:## 12. `embedding_manifest_record_v1`
493:### Required fields
507:### Optional fields
515:### Semantics
517:- `row_index` is zero-based and unique within one embedding build.
518:- `chunk_id` is the canonical identity of the exact chunk represented by that row.
519:- `vector_dimension` and `vector_dtype` must agree with the physical matrix.
520:- `model_id` is the canonical model identifier; `model_revision` is required when the model provider exposes a revision necessary for reproducibility.
521:- `vector_content_hash`, if enabled, hashes the canonical byte representation of that row and provides stronger matrix integrity checking.
523:## 13. Embedding manifest metadata
554:- every manifest row exists;
555:- every row index from `0..record_count-1` appears exactly once;
556:- physical matrix row count matches `record_count`;
557:- physical matrix dimension/dtype match metadata;
558:- every `chunk_id` exists in the referenced chunk manifest;
559:- no duplicate `chunk_id` exists unless a future policy explicitly allows multiple vectors per chunk.
565:## 14. `vector_payload_v1`
569:### Required fields
581:### Required retrieval material
590:### Optional fields
602:### Semantics
604:- `chunk_id` is always a string canonical CICS ID.
605:- vector-store point ID may be integer, UUID, or store-specific, but is not canonical identity.
606:- `content_ref`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path.
607:- retrieval must never re-scan or re-sort local chunk files to resolve a hit.
608:- loader and query validate the same schema version.
612:## 15. Vector collection build metadata
633:## 16. `artifact_metadata_v1`
637:### Required fields
650:### Optional fields
661:### Semantics
663:- `artifact_id` is assigned once at staging and never changes through state transitions.
664:- `content_hash` describes the current governed content revision.
665:- `current_revision` starts at 1 and increments only under an explicit revision operation defined by a future artifact service contract.
666:- filesystem locators are deployment attributes and are not identity.
667:- state must be one of the artifact lifecycle states approved by the consolidated state machine.
669:## 17. `artifact_event_v1`
673:### Required fields
688:### Optional fields
698:### Event types
717:## 18. Artifact event log
725:## 19. `entity_v1`
729:### Required fields
742:### Optional fields
752:### Identity rule
756:### Authority levels
766:### Evidence references
793:### Historical correction
797:## 20. Entity registry manifest
822:## 21. Corpus taxonomy and classification
828:- structural identity/provenance fields defined in schemas;
829:- corpus-specific classification vocabularies defined by versioned processing policy.
835:## 22. Content location and runtime locator records
850:## 23. Manifest dependency graph
893:- The source manifest is the registration boundary.
894:- The document manifest references the source manifest.
895:- The message manifest references the document manifest.
896:- The conversation-graph manifest references the document manifest.
897:- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest.
898:- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguous endpoints retain native identifiers and resolution evidence.
899:- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory for source formats without graph topology.
900:- The embedding manifest references the chunk manifest.
901:- Vector build receipts and payloads reference their corresponding embedding and chunk builds.
905:## 24. Rebuild semantics
911:- registered source bytes;
912:- parser/canonicalization version;
913:- normalized source-unit structure;
914:- chunking algorithm/version or policy;
915:- embedding model/revision or semantic embedding policy;
916:- schema version where canonical record meaning changes;
917:- registry policy/evidence set.
921:## 25. Validation requirements
927:### Structural validation
929:- required fields;
930:- field types;
931:- enum/pattern/const constraints;
932:- additional-property policy;
933:- ID namespace prefix;
934:- timestamp format.
936:### Referential validation
938:- Every `document.source_id` references an existing source.
939:- Every `message.document_id` references an existing document.
940:- Every conversation-graph record references an existing document; at most one graph envelope exists per document.
941:- Every graph-node record references the graph envelope and document to which it belongs.
942:- Every non-null graph current-node reference resolves to a node in the same document.
943:- Every non-null graph-node message reference resolves to a message in the same document; a message is associated with at most one graph node within a document.
944:- For the declared ChatGPT mapping-tree projection, every non-null parent and child reference resolves within the same document, parent/child references are reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles.
945:- Those single-root/acyclic constraints apply only to the mapping-tree projection. They are not universal constraints on graph-edge records.
946:- Every graph-edge record references an existing document and graph envelope.
947:- Every resolved graph-edge endpoint references a graph node in the same document.
948:- A resolved endpoint has a non-null `node_id` and no candidate list; an unresolved endpoint has a null `node_id` and no candidates; an ambiguous endpoint has a null `node_id` and retains its candidate node IDs.
949:- Unresolved and ambiguous graph-edge endpoints remain valid preserved evidence and must not be rejected or discarded solely because they do not resolve.
950:- Every chunk source span references an existing message/source unit.
951:- Every embedding record references an existing chunk.
952:- Every vector payload references an existing chunk and embedding build.
953:- Every artifact event references an existing artifact.
954:- Entity relationships reference known entities or explicitly permitted external references.
956:### Sequence validation
958:- `source_order` deterministic/unique within document where required;
959:- `chunk_ordinal` contiguous according to selected chunk policy;
960:- embedding `row_index` unique and contiguous;
961:- manifest record order matches canonical ordering rule.
963:### Integrity validation
965:- content hashes match content;
966:- manifest metadata hash matches exact manifest bytes;
967:- matrix dimensions/counts match embedding manifest;
968:- build references match upstream manifest IDs/hashes.
970:## 26. Generated state versus canonical records
974:- source/document/message/chunk manifests;
975:- manifest metadata/receipts;
976:- entity registry and policy;
977:- artifact metadata/event exports;
978:- safe schemas;
979:- build receipts containing no secrets or machine-private information.
983:- raw private chat exports;
984:- generated chunk payload directories when the manifest can reproduce/reference them;
985:- embedding `.npy` matrices;
986:- Qdrant database files;
987:- mutable checkpoint files;
988:- logs;
989:- caches;
990:- virtual environments;
991:- machine locator mappings containing private paths/endpoints.
993:## 27. Donor promotion consequences
997:### R3 `manifest_builder.py`
1001:### R3 `metadata_validator.py`
1005:### R3 `determinism_verifier.py`
1009:### R3 `audit_report.py`
1013:### R2 `chunk_chat_corpus.py`
1017:### R2 `create_embeddings.py`
1021:### R2 Qdrant loader
1025:### R2 query
1029:### R1 artifact lifecycle
1033:### R2 registry builder
1037:## 28. Proposed schema-to-source mapping
1071:## 29. Acceptance gate
1075:- source, document, message, graph-node, graph-edge, and chunk identities are explicit fields;
1076:- graph-node records preserve structural nodes independently of message records;
1077:- graph-edge records preserve observed relationship types and unresolved/ambiguous endpoints;
1078:- tree-only constraints are applied only to an explicitly selected mapping-tree projection;
1079:- no canonical record requires an absolute machine path;
1080:- every derived stage identifies the upstream manifest/build it consumed;
1081:- manifest hashing uses canonical serialized bytes;
1082:- record order is canonical and independent of filesystem path order;
1083:- chunk records preserve message/source spans and content hash;
1084:- embedding rows explicitly bind `row_index` to `chunk_id`;
1085:- vector loader/query share exactly one payload schema;
1086:- artifact current state is separate from append-only audit events;
1087:- entity IDs are immutable declared keys, not display-name slugs;
1088:- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions;
1089:- full structural, referential, sequence, and integrity validation exists before downstream processing;
1090:- runtime locators/state remain separate from portable manifests.
1092:### Graph implementation status
1096:## 30. Gate after this document

--- CONTRACT: LINES 1–140 ---
# CICS Schema and Manifest Contract

Status: reconstruction/consolidation design gate  
Prepared: 2026-08-25  
Basis: `CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md`, recovered R1/R2/R3 schemas and manifests, and `CICS_CANONICAL_SOURCE_TREE_DESIGN.md`

This document resolves the cross-module record and manifest contracts required before recovered donor code may be promoted into canonical `src/`.

It does **not** implement ingestion, chunking, embeddings, Qdrant, retrieval, artifact services, or registry construction. It defines the records those implementations must consume and produce.

## 1. Contract objectives

The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3:

- source identity inferred from filesystem paths;
- document identity changing when a corpus moves;
- independently sorted directory scans defining downstream row correspondence;
- chunk identity encoded only in filenames;
- embedding matrices with no durable row-to-chunk manifest;
- vector loader/query disagreement over `chunk_id` type and meaning;
- artifact state stored only in mutable sidecars without an append-only event model;
- entity IDs regenerated from display names;
- corpus taxonomies embedded directly in validation code;
- generated runtime state being mistaken for authoritative source records.

The canonical rule is:

> **Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, filenames, array position, or mutable display names.**

## 2. Schema family

Canonical CICS requires the following schema family before source promotion:

```text
schemas/
├── source_record_v1.json
├── document_record_v1.json
├── message_record_v1.json
├── conversation_graph_record_v1.json
├── graph_node_record_v1.json
├── graph_edge_record_v1.json
├── chunk_record_v1.json
├── embedding_manifest_record_v1.json
├── vector_payload_v1.json
├── artifact_metadata_v1.json
├── artifact_event_v1.json
└── entity_v1.json
```

The source-tree design previously used broader placeholder names such as `corpus_metadata_v1.json`. This contract refines that placeholder into distinct source/document/message records because one schema cannot safely represent all three identity layers.

Schema files already present during reconstruction are provisional until their field definitions and validators conform to this contract. The contract, not the mere existence of a JSON file, is the schema authority.

## 3. Schema conventions

All canonical record schemas must follow these rules:

- explicit `schema_id` field;
- explicit `schema_version` integer;
- `additionalProperties: false` unless a future schema explicitly documents an extension object;
- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (`src_`, `doc_`, `msg_`, `node_`, `edge_`, `chk_`, `emb_`, `art_`, `ent_`);
- content hashes serialized separately from logical IDs;
- no required machine-specific absolute path field;
- timestamps, where present, use UTC RFC 3339 / ISO-8601 form;
- arrays whose order is semantically meaningful preserve order explicitly;
- arrays whose order is not semantically meaningful must be canonicalized before manifest hashing;
- nullable fields are explicit rather than represented by missing/ambiguous sentinel strings;
- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation.

A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change.

## 4. Canonical serialization and manifest hashing

Canonical manifests use UTF-8 JSON Lines (`.jsonl`) unless a later component contract explicitly requires another representation.

Canonical JSONL serialization rules:

- UTF-8, no BOM;
- one JSON object per line;
- `\n` newline;
- fixed canonical field order per record type;
- compact separators `,` and `:`;
- no insignificant whitespace;
- deterministic array ordering where the array is defined as order-insensitive;
- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding;
- exactly one trailing newline at end of file.

`manifest_hash` is BLAKE3 over the exact canonical manifest bytes.

A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.

## 5. Manifest ordering rule

Filesystem path sorting is rejected as canonical ordering.

For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:

- source manifest: `source_id`;
- document manifest: `document_id`;
- message manifest: `(document_id, source_order, message_id)`;
- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
- entity registry: `entity_id`.

`source_order`, `chunk_ordinal`, and `row_index` are operational sequence fields. They never replace canonical identity.

## 6. `source_record_v1`

A source record represents one immutable registered input object.

### Required fields

```text
schema_id
schema_version
source_id
source_format
content_hash
byte_length
```

### Optional fields

```text
media_type
observed_name
created_at_source
registration_notes
```

### Semantics

- `source_id` follows the content-addressed source rule in the identity contract.
- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
- `observed_name` may record the filename presented at registration but is not identity or location authority.
- `byte_length` is the exact registered byte count.

### Explicit exclusions

(deck@ExosSteamDeck chat_intelligence_and_continuity_system)$

## Assistant

The contract confirms an important distinction: **having all 12 schemas and a working parser does not mean the manifest layer is complete.** It explicitly requires canonical JSONL serialization, deterministic record ordering, referential validation, and integrity checks before downstream processing.

It also contains a donor-by-donor promotion assessment in section 27 and a final gate in sections 29–30. Those are the next authority points to inspect. We should follow those assessments rather than assume every R1/R2/R3 file needs to be rebuilt or promoted.

Run this focused read:

```bash
printf '%s\n' '--- DONOR PROMOTION CONSEQUENCES ---'
sed -n '993,1045p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '\n%s\n' '--- ACCEPTANCE GATE AND GRAPH STATUS ---'
sed -n '1070,1125p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
printf '\n%s\n' '--- MANIFEST RESPONSIBILITIES ---'
sed -n '350,395p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

After that, we'll compare the stated donor assessments with the actual R1/R2/R3 files. We'll start with the highest-leverage R3 manifest and validation components, then R1 lifecycle, then R2 chunking contract. No promotion or edits until the comparison identifies a concrete gap.

## User

\--- DONOR PROMOTION CONSEQUENCES --- \
\## 27. Donor promotion consequences \
&#x20;\
This contract resolves the adaptation requirements for the recovered components. \
&#x20;\
\### R3 \`manifest_builder.py\` \
&#x20;\
Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering. \
&#x20;\
\### R3 \`metadata_validator.py\` \
&#x20;\
Do not preserve its partial schema implementation as the canonical validator. Canonical validation must enforce the complete selected schema. \
&#x20;\
\### R3 \`determinism_verifier.py\` \
&#x20;\
Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across loca\
tion moves in integration tests. \
&#x20;\
\### R3 \`audit_report.py\` \
&#x20;\
Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions. \
&#x20;\
\### R2 \`chunk_chat_corpus.py\` \
&#x20;\
Adapt it to consume normalized message/document manifests and emit \`chunk_record_v1\`; do not preserve filename-derived identity or destructive directory cle\
aring as the contract. \
&#x20;\
\### R2 \`create_embeddings.py\` \
&#x20;\
Adapt it to consume \`chunks_manifest.jsonl\` and emit \`embedding_manifest_record_v1\` plus build metadata. Filesystem sorting is removed as row authority. \
&#x20;\
\### R2 Qdrant loader \
&#x20;\
Adapt it to validate embedding/chunk manifests and emit \`vector_payload_v1\` payloads. Absolute \`chunk_path\` is not canonical payload identity. \
&#x20;\
\### R2 query \
&#x20;\
Rewrite its interface against \`vector_payload_v1\`; it consumes \`chunk_id\` directly and never treats it as a list index. \
&#x20;\
\### R1 artifact lifecycle \
&#x20;\
Preserve state-machine behavior, but current metadata uses \`artifact_metadata_v1\` and all state/destructive operations emit \`artifact_event_v1\`. \
&#x20;\
\### R2 registry builder \
&#x20;\
Retain the explicit-authority direction but emit \`entity_v1\` records from declarative policy/evidence with immutable declared IDs. \
&#x20;\
\## 28. Proposed schema-to-source mapping \
&#x20;\
When source promotion begins, schema ownership maps to modules as follows: \
&#x20;\
\`\`\`text \
schemas/source_record_v1.json \
schemas/document_record_v1.json \
schemas/message_record_v1.json \
schemas/conversation_graph_record_v1.json \
&#x20;\
\--- ACCEPTANCE GATE AND GRAPH STATUS --- \
&#x20;\
\## 29. Acceptance gate \
&#x20;\
The schema/manifest contract is considered consolidated when canonical implementation obeys all of the following: \
&#x20;\
\- source, document, message, graph-node, graph-edge, and chunk identities are explicit fields; \
\- graph-node records preserve structural nodes independently of message records; \
\- graph-edge records preserve observed relationship types and unresolved/ambiguous endpoints; \
\- tree-only constraints are applied only to an explicitly selected mapping-tree projection; \
\- no canonical record requires an absolute machine path; \
\- every derived stage identifies the upstream manifest/build it consumed; \
\- manifest hashing uses canonical serialized bytes; \
\- record order is canonical and independent of filesystem path order; \
\- chunk records preserve message/source spans and content hash; \
\- embedding rows explicitly bind \`row_index\` to \`chunk_id\`; \
\- vector loader/query share exactly one payload schema; \
\- artifact current state is separate from append-only audit events; \
\- entity IDs are immutable declared keys, not display-name slugs; \
\- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions; \
\- full structural, referential, sequence, and integrity validation exists before downstream processing; \
\- runtime locators/state remain separate from portable manifests. \
&#x20;\
\### Graph implementation status \
&#x20;\
The current \`validate_conversation_graph\` implementation validates a strict, resolved parent/child tree projection: one root, reciprocal parent/child refere\
nces, complete reachability, and no cycles. It does not yet validate the general graph-edge record family or unresolved/ambiguous endpoints. The graph-edge \
schema, document-scoped edge identity helper, and schema tests now exist. Parser emission of graph-edge records and an edge-integrity validator remain unimp\
lemented. Full export-domain graph preservation and the source-promotion gate remain blocked until those pieces exist and are tested. \
&#x20;\
\## 30. Gate after this document \
&#x20;\
With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin \*\*controlled source promotion\*\* from \
the KEEP/ADAPT donor set. \
&#x20;\
Promotion must still follow dependency order: \
&#x20;\
1\. canonical configuration/provenance foundation; \
2\. schema files and validation infrastructure; \
3\. R3 corpus-control foundation; \
4\. R1 artifact lifecycle; \
5\. R2 chat chunking; \
6\. R2 embeddings; \
7\. R2 vector/retrieval; \
8\. R2 registry. \
&#x20;\
No missing feature should be invented merely to make the promoted donor code appear complete. After salvageable donor implementation is consolidated and tes\
ted, remaining gaps are reassessed as actual rebuild work. \
&#x20;\
The repository already contains a limited canonical \`src/\` foundation, including provenance identity and graph-tree validation. This document does not autho\
rize wholesale donor promotion; each additional donor component remains gated by the dependency order and acceptance criteria above. \
\--- MANIFEST RESPONSIBILITIES --- \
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
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The contract gives us a clear promotion sequence. We are authorized to begin controlled source promotion, but **not** to jump directly to chunking.

Two points materially affect readiness:

1. **Graph preservation is still an explicit blocker.** The parser currently handles the export structure, but it does not yet emit canonical graph-edge records or validate edge integrity, including unresolved and ambiguous endpoints.
2. **R3 corpus-control comes before R1 and R2.** We should adapt the manifest builder and determinism checks to portable source/document identities and canonical manifest bytes before touching artifact lifecycle or chunking.

The manifest dependencies are also explicit: derived manifests must record their exact upstream manifest references and hashes. Graph nodes and edges must preserve source-observed topology rather than forcing every export into a strict tree.

Next, inspect the recovered R3 manifest builder. We need to distinguish reusable serialization and ordering logic from the path-derived identity logic the contract rejects.

Run this single read-only command:

```bash
sed -n '1,240p' recovery/donor_snapshots/R3/manifest_builder.py
```

I’ll assess its record construction, identity derivation, ordering, serialization, and hashing against the contract. No donor code will be copied or modified at this stage.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Iterable \
&#x20;\
from directory_builder import CONFIG_PATH, load_config, sources_root, validate_controlled_layer \
from hashing import doc_id_from_path, file_hash_from_path, file_size_bytes, normalize_path \
&#x20;\
&#x20;\
class ManifestBuildError(Exception): \
&#x20;   pass \
&#x20;\
&#x20;\
CANONICAL_MANIFEST_FIELDS = [ \
&#x20;   "schema_id", \
&#x20;   "section", \
&#x20;   "authority_level", \
&#x20;   "language", \
&#x20;   "project", \
&#x20;   "source_path", \
&#x20;   "filename", \
&#x20;   "doc_id", \
&#x20;   "file_hash", \
&#x20;   "file_size_bytes", \
&#x20;   "corpus", \
] \
&#x20;\
&#x20;\
def detect_language(path: Path, config: dict) -> str: \
&#x20;   mapping = config["extension_language_map"] \
&#x20;   filename = path.name \
&#x20;\
&#x20;   if filename in mapping: \
&#x20;       return mapping[filename] \
&#x20;\
&#x20;   suffix = path.suffix \
&#x20;   if suffix in mapping: \
&#x20;       return mapping[suffix] \
&#x20;\
&#x20;   raise ManifestBuildError(f"Unknown extension / language mapping for file: {path}") \
&#x20;\
&#x20;\
def derive_authority_and_project(path: Path, root: Path, config: dict) -> tuple[str, str, str]\: \
&#x20;   rel = path.relative_to(root) \
&#x20;   parts = rel.parts \
&#x20;\
&#x20;   if len(parts) < 2: \
&#x20;       raise ManifestBuildError(f"Invalid file placement under sources root: {path}") \
&#x20;\
&#x20;   section = parts[0] \
&#x20;   split_sections = set(config["authority_split_sections"]) \
&#x20;   non_split_sections = set(config["non_split_sections"]) \
&#x20;\
&#x20;   if section == "cloud_providers": \
&#x20;       if len(parts) < 4: \
&#x20;           raise ManifestBuildError(f"Cloud provider file missing required structure: {path}") \
&#x20;       authority = parts[1] \
&#x20;       provider = parts[2] \
&#x20;       if authority not in {"official", "community"}: \
&#x20;           raise ManifestBuildError(f"Invalid cloud authority directory for file: {path}") \
&#x20;       if provider not in set(config["cloud_provider_children"]): \
&#x20;           raise ManifestBuildError(f"Invalid cloud provider directory for file: {path}") \
&#x20;       project = provider \
&#x20;       return section, authority, project \
&#x20;\
&#x20;   if section in split_sections: \
&#x20;       authority = parts[1] \
&#x20;       if authority not in {"official", "community"}: \
&#x20;           raise ManifestBuildError(f"Invalid authority directory for file: {path}") \
&#x20;\
&#x20;       remaining = parts[2:-1] \
&#x20;       project = remaining[0] if remaining else section \
&#x20;       return section, authority, project \
&#x20;\
&#x20;   if section in non_split_sections: \
&#x20;       authority = "n/a" \
&#x20;       remaining = parts[1:-1] \
&#x20;       project = remaining[0] if remaining else section \
&#x20;       return section, authority, project \
&#x20;\
&#x20;   raise ManifestBuildError(f"Unknown section for file: {path}") \
&#x20;\
&#x20;\
def iter_source_files(root: Path) -> Iterable[Path]\: \
&#x20;   files = [p for p in root.rglob("\*") if p.is_file()] \
&#x20;   files.sort(key=lambda p: normalize_path(p)) \
&#x20;   for path in files: \
&#x20;       yield path \
&#x20;\
&#x20;\
def build_manifest_entry(path: Path, root: Path, config: dict) -> dict: \
&#x20;   section, authority_level, project = derive_authority_and_project(path, root, config) \
&#x20;   language = detect_language(path, config) \
&#x20;\
&#x20;   entry = { \
&#x20;       "schema_id": config["metadata_schema_id"], \
&#x20;       "section": section, \
&#x20;       "authority_level": authority_level, \
&#x20;       "language": language, \
&#x20;       "project": project, \
&#x20;       "source_path": normalize_path(path), \
&#x20;       "filename": path.name, \
&#x20;       "doc_id": doc_id_from_path(path), \
&#x20;       "file_hash": file_hash_from_path(path), \
&#x20;       "file_size_bytes": file_size_bytes(path), \
&#x20;       "corpus": config["corpus_id"], \
&#x20;   } \
&#x20;\
&#x20;   return entry \
&#x20;\
&#x20;\
def canonicalize_manifest_entry(entry: dict) -> dict: \
&#x20;   missing = [k for k in CANONICAL_MANIFEST_FIELDS if k not in entry] \
&#x20;   extra = [k for k in entry if k not in CANONICAL_MANIFEST_FIELDS] \
&#x20;\
&#x20;   if missing: \
&#x20;       raise ManifestBuildError(f"Manifest entry missing canonical fields: {missing}") \
&#x20;   if extra: \
&#x20;       raise ManifestBuildError(f"Manifest entry has unexpected fields: {extra}") \
&#x20;\
&#x20;   return {key: entry[key] for key in CANONICAL_MANIFEST_FIELDS} \
&#x20;\
&#x20;\
def write_manifest(entries: list[dict], output_path: Path) -> None: \
&#x20;   output_path.parent.mkdir(parents=True, exist_ok=True) \
&#x20;\
&#x20;   with output_path.open("w", encoding="utf-8", newline="\n") as f: \
&#x20;       for entry in entries: \
&#x20;           canonical = canonicalize_manifest_entry(entry) \
&#x20;           line = json.dumps( \
&#x20;               canonical, \
&#x20;               ensure_ascii=False, \
&#x20;               separators=(",", ":"), \
&#x20;           ) \
&#x20;           f.write(line) \
&#x20;           f.write("\n") \
&#x20;\
&#x20;\
def build_manifest( \
&#x20;   base_root: Path = Path("/home/kimberly/cics_v2"), \
&#x20;   config_path: Path = CONFIG_PATH, \
) -> Path: \
&#x20;   config = load_config(config_path) \
&#x20;   root = sources_root(base_root) \
&#x20;\
&#x20;   structure_errors = validate_controlled_layer(root, config) \
&#x20;   if structure_errors: \
&#x20;       raise ManifestBuildError("Controlled-layer validation failed:\n" + "\n".join(structure_errors)) \
&#x20;\
&#x20;   entries: list[dict] = [] \
&#x20;   seen_doc_ids: set[str] = set() \
&#x20;\
&#x20;   for path in iter_source_files(root): \
&#x20;       entry = build_manifest_entry(path, root, config) \
&#x20;       doc_id = entry["doc_id"] \
&#x20;\
&#x20;       if doc_id in seen_doc_ids: \
&#x20;           raise ManifestBuildError(f"Duplicate doc_id detected: {doc_id} for {path}") \
&#x20;       seen_doc_ids.add(doc_id) \
&#x20;\
&#x20;       entries.append(entry) \
&#x20;\
&#x20;   output_path = base_root.expanduser().resolve() / "sources_manifest.jsonl" \
&#x20;   write_manifest(entries, output_path) \
&#x20;   return output_path \
&#x20;\
&#x20;\
def main() -> None: \
&#x20;   output_path = build_manifest() \
&#x20;   print(f"[OK] Wrote manifest: {output_path}") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main() \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

R3 `manifest_builder.py` is **ADAPT**, not promotable as-is. It has a useful deterministic JSONL serialization core, but its record model is a legacy corpus inventory rather than the canonical source/document manifest chain.

**Reusable concepts**
- Explicit field ordering through `CANONICAL_MANIFEST_FIELDS`.
- Compact UTF-8 JSON serialization with stable separators and one newline per record.
- Duplicate-ID detection before writing.
- Separating file discovery, record construction, canonicalization, and writing.

**Contract violations to remove**
- `doc_id_from_path(path)` makes document identity dependent on filesystem location.
- `source_path` is embedded in the record, violating portable canonical identity.
- `iter_source_files()` sorts by normalized path, not canonical source/document IDs.
- The record mixes source registration, document metadata, and corpus policy fields (`section`, `authority_level`, `language`, `project`) into one legacy record.
- No canonical BLAKE3 manifest hash or companion metadata record.
- No upstream manifest references, producer/build metadata, or policy hash.
- The default base path is machine-specific.

The important salvage is the serialization approach—not the schema, identity scheme, or ordering policy. We should preserve this distinction rather than promote the file wholesale.

Next inspect the R3 hashing helpers, because the contract requires exact-byte BLAKE3 hashes and portable identity. We need to establish whether the donor already has reusable hashing primitives or whether canonical provenance has superseded them.

Run:

```bash
sed -n '1,220p' recovery/donor_snapshots/R3/hashing.py
```

No changes yet.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
from pathlib import Path \
from typing import Union \
&#x20;\
import blake3 \
&#x20;\
&#x20;\
PathLike = Union[str, Path] \
&#x20;\
&#x20;\
def \_to_path(p: PathLike) -> Path: \
&#x20;   if isinstance(p, Path): \
&#x20;       return p \
&#x20;   return Path(p) \
&#x20;\
&#x20;\
def normalize_path(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   Apply canonical path normalization rules: \
&#x20;\
&#x20;   - absolute path REQUIRED \
&#x20;   - resolve symlinks \
&#x20;   - normalize separators to '/' \
&#x20;   - preserve case \
&#x20;   - remove trailing slash \
&#x20;   - no relative paths allowed \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_absolute(): \
&#x20;       raise ValueError(f"Path must be absolute: {p}") \
&#x20;\
&#x20;   normalized = path.as_posix() \
&#x20;\
&#x20;   if normalized != "/" and normalized.endswith("/"): \
&#x20;       normalized = normalized.rstrip("/") \
&#x20;\
&#x20;   return normalized \
&#x20;\
&#x20;\
def blake3_hex(data: bytes) -> str: \
&#x20;   return blake3.blake3(data).hexdigest() \
&#x20;\
&#x20;\
def doc_id_from_path(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   doc_id = blake3(normalized_absolute_path) \
&#x20;   """ \
&#x20;   normalized = normalize_path(p) \
&#x20;   return blake3_hex(normalized.encode("utf-8")) \
&#x20;\
&#x20;\
def file_hash_from_path(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   file_hash = blake3(file_bytes) \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Not a file: {p}") \
&#x20;\
&#x20;   h = blake3.blake3() \
&#x20;   with path.open("rb") as f: \
&#x20;       for chunk in iter(lambda: f.read(1024 \* 1024), b""): \
&#x20;           h.update(chunk) \
&#x20;   return h.hexdigest() \
&#x20;\
&#x20;\
def file_size_bytes(p: PathLike) -> int: \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Not a file: {p}") \
&#x20;\
&#x20;   return path.stat().st_size \
&#x20;\
&#x20;\
def manifest_hash_from_file(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   manifest_hash = blake3(bytes_of_sources_manifest.jsonl) \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Manifest not found: {p}") \
&#x20;\
&#x20;   data = path.read_bytes() \
&#x20;   return blake3_hex(data) \
&#x20;\
&#x20;\
def config_hash_from_file(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   config_hash = blake3(bytes_of_canonical_control_layer_config.json) \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Config not found: {p}") \
&#x20;\
&#x20;   data = path.read_bytes() \
&#x20;   return blake3_hex(data) \
&#x20;\
&#x20;\
def snapshot_id(manifest_hash: str, config_hash: str) -> str: \
&#x20;   """ \
&#x20;   snapshot_id = blake3(manifest_hash + ":" + config_hash) \
&#x20;   """ \
&#x20;   combined = f"{manifest_hash}:{config_hash}".encode("utf-8") \
&#x20;   return blake3_hex(combined) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The R3 hashing module is also **ADAPT**.

It contains two useful primitives:
- `blake3_hex(data)` correctly computes BLAKE3 over supplied bytes.
- `manifest_hash_from_file()` hashes the exact serialized manifest bytes, matching the contract’s hash basis.

The path-derived `doc_id_from_path()` is explicitly incompatible with portable identity: moving an otherwise identical corpus changes its document IDs. `normalize_path()` is useful only for runtime locators, not canonical identity. `snapshot_id()` may be useful as a historical build concept, but its inputs and semantics need comparison with the current provenance/build identity contract before reuse.

One important distinction: hashing a manifest file is not the same as proving its serialization is canonical. Both serialization and hash verification must be tested.

Now compare this donor with the canonical provenance implementation already in `src/`. Run:

```bash
sed -n '1,260p' src/cics/provenance/identity.py
```

That will tell us which identity and hashing behavior is already authoritative, so we don't duplicate or regress it.

## User

from \_\_future\_\_ import annotations \
&#x20;\
import re \
import uuid \
from collections.abc import Mapping, Sequence \
from typing import Any \
&#x20;\
from .hashing import HASH_HEX_LENGTH, blake3_hex, canonical_json_bytes \
&#x20;\
&#x20;\
\_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb"} \
\_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb)\_[a-f0-9]{64}$") \
\_ARTIFACT_ID_RE = re.compile(r"^art\_[a-f0-9]{32}$") \
\_ENTITY_ID_RE = re.compile(r"^ent\_[a-z0-9][a-z0-9.\_-]\*$") \
&#x20;\
\_RAW_HASH_RE = re.compile(rf"^[a-f0-9]{{{HASH_HEX_LENGTH}}}$") \
&#x20;\
&#x20;\
def \_validate_raw_hash(value: str, \*, field: str) -> None: \
&#x20;   if not isinstance(value, str) or not \_RAW_HASH_RE.fullmatch(value): \
&#x20;       raise ValueError( \
&#x20;           f"{field} must be a {HASH_HEX_LENGTH}-character lowercase hex hash" \
&#x20;       ) \
&#x20;\
&#x20;\
&#x20;\
def \_hash_id(prefix: str, payload: bytes) -> str: \
&#x20;   if prefix not in \_HASH_ID_PREFIXES: \
&#x20;       raise ValueError(f"Unsupported hash ID prefix: {prefix}") \
&#x20;   return f"{prefix}\_{blake3_hex(payload)}" \
&#x20;\
&#x20;\
def source_id(source_format: str, exact_source_bytes: bytes) -> str: \
&#x20;   if not source_format.strip(): \
&#x20;       raise ValueError("source_format must be non-empty") \
&#x20;   return \_hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes) \
&#x20;\
&#x20;\
def document_id_from_native( \
&#x20;   source_format: str, \
&#x20;   native_object_type: str, \
&#x20;   native_document_id: str, \
) -> str: \
&#x20;   parts = (source_format, native_object_type, native_document_id) \
&#x20;   if any(not part.strip() for part in parts): \
&#x20;       raise ValueError("Native document identity fields must be non-empty") \
&#x20;   payload = b"\0".join(part.encode("utf-8") for part in parts) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
&#x20;\
def document_id_from_fingerprint( \
&#x20;   source_format: str, \
&#x20;   canonicalization_version: str, \
&#x20;   canonical_document: Mapping[str, Any] | Sequence[Any], \
) -> str: \
&#x20;   if not source_format.strip() or not canonicalization_version.strip(): \
&#x20;       raise ValueError("source_format and canonicalization_version must be non-empty") \
&#x20;   payload = ( \
&#x20;       source_format.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonicalization_version.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonical_json_bytes(canonical_document) \
&#x20;   ) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
def node_id(document_id: str, native_node_id: str) -> str: \
&#x20;   """Return a deterministic identity for a graph node within a document.""" \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;\
&#x20;   if not isinstance(native_node_id, str) or not native_node_id.strip(): \
&#x20;       raise ValueError("native_node_id must be a non-empty string") \
&#x20;\
&#x20;   payload = ( \
&#x20;       document_id.encode("ascii") \
&#x20;       + b"\0" \
&#x20;       + native_node_id.encode("utf-8") \
&#x20;   ) \
&#x20;   return \_hash_id("node", payload) \
&#x20;\
&#x20;\
&#x20;\
def edge_id( \
&#x20;   document_id: str, \
&#x20;   \*, \
&#x20;   relationship_type: str, \
&#x20;   source_native_node_id: str, \
&#x20;   target_native_node_id: str, \
&#x20;   source_locator: Mapping[str, Any], \
&#x20;   edge_ordinal: int, \
&#x20;   native_edge_id: str | None = None, \
) -> str: \
&#x20;   """Return a deterministic, document-scoped identity for a graph edge.""" \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   required = { \
&#x20;       "relationship_type": relationship_type, \
&#x20;       "source_native_node_id": source_native_node_id, \
&#x20;       "target_native_node_id": target_native_node_id, \
&#x20;   } \
&#x20;   for name, value in required.items(): \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{name} must be a non-empty string") \
&#x20;   if not isinstance(source_locator, Mapping) or not source_locator: \
&#x20;       raise ValueError("source_locator must be a non-empty mapping") \
&#x20;   if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0: \
&#x20;       raise ValueError("edge_ordinal must be a non-negative integer") \
&#x20;\
&#x20;   if native_edge_id is not None: \
&#x20;       if not isinstance(native_edge_id, str) or not native_edge_id.strip(): \
&#x20;           raise ValueError("native_edge_id must be a non-empty string when provided") \
&#x20;       projection = {"native_edge_id": native_edge_id} \
&#x20;   else: \
&#x20;       projection = { \
&#x20;           "relationship_type": relationship_type, \
&#x20;           "source_native_node_id": source_native_node_id, \
&#x20;           "target_native_node_id": target_native_node_id, \
&#x20;           "source_locator": dict(source_locator), \
&#x20;           "edge_ordinal": edge_ordinal, \
&#x20;       } \
&#x20;\
&#x20;   payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection) \
&#x20;   return \_hash_id("edge", payload) \
&#x20;\
&#x20;\
def message_id(document_id: str, native_or_deterministic_locator: str) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not native_or_deterministic_locator.strip(): \
&#x20;       raise ValueError("message locator must be non-empty") \
&#x20;   payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
&#x20;   return \_hash_id("msg", payload) \
&#x20;\
&#x20;\
def chunk_id( \
&#x20;   \*, \
&#x20;   document_id: str, \
&#x20;   source_spans: Sequence[Mapping[str, Any]], \
&#x20;   content_hash: str, \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   chunk_policy_hash: str, \
) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not source_spans: \
&#x20;       raise ValueError("source_spans must be non-empty") \
&#x20;   for value, name in ( \
&#x20;       (content_hash, "content_hash"), \
&#x20;       (chunker_id, "chunker_id"), \
&#x20;       (chunker_version, "chunker_version"), \
&#x20;       (chunk_policy_hash, "chunk_policy_hash"), \
&#x20;   ): \
&#x20;       if not value.strip(): \
&#x20;           raise ValueError(f"{name} must be non-empty") \
&#x20;\
&#x20;   projection = { \
&#x20;       "document_id": document_id, \
&#x20;       "source_spans": list(source_spans), \
&#x20;       "content_hash": content_hash, \
&#x20;       "chunker_id": chunker_id, \
&#x20;       "chunker_version": chunker_version, \
&#x20;       "chunk_policy_hash": chunk_policy_hash, \
&#x20;   } \
&#x20;   return \_hash_id("chk", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def embedding_build_id( \
&#x20;   \*, \
&#x20;   chunk_manifest_hash: str, \
&#x20;   model_id: str, \
&#x20;   model_revision: str | None, \
&#x20;   vector_dimension: int, \
&#x20;   vector_dtype: str, \
&#x20;   embedding_policy_hash: str, \
&#x20;   implementation_id: str, \
&#x20;   implementation_version: str, \
) -> str: \
&#x20;   if ( \
&#x20;       isinstance(vector_dimension, bool) \
&#x20;       or not isinstance(vector_dimension, int) \
&#x20;       or vector_dimension <= 0 \
&#x20;   ): \
&#x20;       raise ValueError("vector_dimension must be a positive integer") \
&#x20;\
&#x20;   \_validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash") \
&#x20;   \_validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash") \
&#x20;\
&#x20;   projection = { \
&#x20;       "chunk_manifest_hash": chunk_manifest_hash, \
&#x20;       "model_id": model_id, \
&#x20;       "model_revision": model_revision, \
&#x20;       "vector_dimension": vector_dimension, \
&#x20;       "vector_dtype": vector_dtype, \
&#x20;       "embedding_policy_hash": embedding_policy_hash, \
&#x20;       "implementation_id": implementation_id, \
&#x20;       "implementation_version": implementation_version, \
&#x20;   } \
&#x20;\
&#x20;   for key, value in projection.items(): \
&#x20;       if key == "model_revision" or key == "vector_dimension": \
&#x20;           continue \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{key} must be non-empty") \
&#x20;\
&#x20;   return \_hash_id("emb", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def new_artifact_id() -> str: \
&#x20;   return f"art\_{uuid.uuid4().hex}" \
&#x20;\
&#x20;\
def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;   match = \_HASH_ID_RE.fullmatch(value) \
&#x20;   if not match: \
&#x20;       raise ValueError(f"Invalid canonical hash ID: {value!r}") \
&#x20;   if expected_prefix is not None and match.group(1) != expected_prefix: \
&#x20;       raise ValueError(f"Expected {expected_prefix}\_ ID, got {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_artifact_id(value: str) -> str: \
&#x20;   if not \_ARTIFACT_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid artifact ID: {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_entity_id(value: str) -> str: \
&#x20;   if not \_ENTITY_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid governed entity ID: {value!r}") \
&#x20;   return value \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This confirms that the canonical provenance layer already supersedes most of R3's identity logic.

**Already implemented in canonical `identity.py`:**
- Content-derived source IDs from source format plus exact source bytes.
- Document IDs from native identity or a canonical document fingerprint.
- Document-scoped node, edge, and message IDs.
- Chunk IDs incorporating source spans, content hash, chunker version, and policy hash.
- Embedding build IDs incorporating the chunk manifest hash, model configuration, implementation identity, and vector dtype.
- Strict ID-prefix and raw-hash validation.

That means we should not import R3's path-based ID functions or create a second identity system. Its `blake3_hex` concept is already represented by the canonical hashing module.

**Remaining R3 work is therefore narrower:** canonical manifest serialization, deterministic record ordering, manifest metadata and dependency references, repeat-build verification, and portability tests. The current graph-edge ID helper is a useful foundation, but it does not itself emit or validate edge records.

Next inspect the canonical hashing implementation to verify its byte-level serialization and hash behavior.

Run:

```bash
sed -n '1,240p' src/cics/provenance/hashing.py
```

This is the last prerequisite before we can define the exact reusable R3 corpus-control components without duplicating existing provenance code.

## User

from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Any \
&#x20;\
import blake3 \
&#x20;\
&#x20;\
HASH_HEX_LENGTH = 64 \
&#x20;\
&#x20;\
def blake3_hex(data: bytes) -> str: \
&#x20;   return blake3.blake3(data).hexdigest() \
&#x20;\
&#x20;\
def hash_file(path: str | Path, \*, chunk_size: int = 1024 \* 1024) -> str: \
&#x20;   resolved = Path(path).expanduser().resolve() \
&#x20;   if not resolved.is_file(): \
&#x20;       raise ValueError(f"Not a file: {resolved}") \
&#x20;\
&#x20;   digest = blake3.blake3() \
&#x20;   with resolved.open("rb") as handle: \
&#x20;       for chunk in iter(lambda: handle.read(chunk_size), b""): \
&#x20;           digest.update(chunk) \
&#x20;   return digest.hexdigest() \
&#x20;\
&#x20;\
def canonical_json_bytes(value: Any) -> bytes: \
&#x20;   """Serialize a policy/identity projection deterministically. \
&#x20;\
&#x20;   Record manifests use their schema-defined field order. This helper is for \
&#x20;   hash projections whose contract declares object-key order insignificant. \
&#x20;   """ \
&#x20;\
&#x20;   return ( \
&#x20;       json.dumps( \
&#x20;           value, \
&#x20;           ensure_ascii=False, \
&#x20;           sort_keys=True, \
&#x20;           separators=(",", ":"), \
&#x20;           allow_nan=False, \
&#x20;       ) \
&#x20;       + "\n" \
&#x20;   ).encode("utf-8") \
&#x20;\
&#x20;\
def hash_canonical_json(value: Any) -> str: \
&#x20;   return blake3_hex(canonical_json_bytes(value)) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The canonical hashing module is sound for its stated purpose, with one important boundary:

- `canonical_json_bytes()` sorts object keys and appends a newline. It is appropriate for identity/policy projections where object-key order is insignificant.
- The contract requires manifest records to use **schema-defined field order**, so manifest serialization must not simply reuse this helper.
- `hash_file()` streams file bytes through BLAKE3 and is suitable for large source objects.
- `allow_nan=False` prevents non-standard JSON numeric values from entering canonical projections.

We now have enough evidence to define the R3 salvage boundary: reuse the deterministic serialization *concept*, retain the canonical BLAKE3 primitives, and implement manifest-specific serialization and metadata against the established schemas.

Next we need to verify the second dependency in the promotion sequence: canonical schema ownership and validation infrastructure. The contract explicitly rejects R3's partial metadata validator, so we should establish what already exists before designing its replacement.

Run:

```bash
printf '%s\n' '--- CANONICAL SCHEMAS ---'
find schemas -maxdepth 1 -type f -printf '%f\n' | sort
printf '\n%s\n' '--- CANONICAL SOURCE MODULES ---'
find src/cics -maxdepth 2 -type f -printf '%P\n' | sort
printf '\n%s\n' '--- VALIDATION REFERENCES ---'
grep -RInE 'jsonschema|Draft202012Validator|validate_schema|check_schema' src tests
```

This is an inventory only; it does not modify files or run downstream processing.

## User

\--- CANONICAL SCHEMAS --- \
artifact_event_v1.json \
artifact_metadata_v1.json \
chunk_record_v1.json \
conversation_graph_record_v1.json \
document_record_v1.json \
embedding_manifest_record_v1.json \
entity_v1.json \
graph_edge_record_v1.json \
graph_node_record_v1.json \
message_record_v1.json \
source_record_v1.json \
vector_payload_v1.json \
&#x20;\
\--- CANONICAL SOURCE MODULES --- \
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
\_\_pycache\_\_/\_\_init\_\_.cpython-313.pyc \
\_\_pycache\_\_/\_\_init\_\_.cpython-314.pyc \
&#x20;\
\--- VALIDATION REFERENCES --- \
src/chat_intelligence_and_continuity_system.egg-info/requires.txt:2:**jsonschema**<5,>=4.23 \
src/chat_intelligence_and_continuity_system.egg-info/PKG-INFO:7:Requires-Dist: **jsonschema**<5,>=4.23 \
src/cics/ingestion/chatgpt_export.py:13:from **jsonschema** import **Draft202012Validator**, FormatChecker \
src/cics/ingestion/chatgpt_export.py:60:def \_schema_validators(schema_root: Path) -> dict[str, **Draft202012Validator**]\: \
src/cics/ingestion/chatgpt_export.py:64:        **Draft202012Validator**.**check_schema**(schema) \
src/cics/ingestion/chatgpt_export.py:65:        validators[name] = **Draft202012Validator**( \
src/cics/ingestion/chatgpt_export.py:73:    validator: **Draft202012Validator**, \
tests/unit/test_schemas.py:6:from **jsonschema** import **Draft202012Validator**, ValidationError \
tests/unit/test_schemas.py:99:    **Draft202012Validator**(schema).validate(graph_edge_record()) \
tests/unit/test_schemas.py:112:    **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:121:        **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:130:        **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:141:        **Draft202012Validator**.**check_schema**(schema) \
tests/unit/test_schemas.py:147:    **Draft202012Validator**(schema).validate(graph_node_record()) \
tests/unit/test_schemas.py:164:    **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:175:            **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:193:            **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:203:        **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:212:        **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:217:    **Draft202012Validator**(schema).validate(conversation_graph_record()) \
tests/unit/test_schemas.py:225:    **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:234:        **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:243:        **Draft202012Validator**(schema).validate(record) \
tests/unit/test_schemas.py:252:        **Draft202012Validator**(schema).validate(record) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The schema inventory is complete: all **12 contract-defined schemas exist** in the canonical `schemas/` directory. The project also has `jsonschema` installed and uses Draft 2020-12 validation.

However, the inventory reveals a distinction:

| Capability | Current status |
|---|---|
| Canonical schema files | <badge color="success">Present — 12/12</badge> |
| Schema validation dependency | <badge color="success">Present</badge> |
| Parser-specific schema loading | <badge color="success">Present</badge> |
| Central schema registry/validator | <badge color="warning">Not evident</badge> |
| Full manifest referential validation | <badge color="warning">Not established</badge> |
| Graph-edge integrity validation | <badge color="warning">Incomplete</badge> |

The parser's private schema loader is not yet a shared validation infrastructure. We should avoid building a duplicate until we inspect the R3 validator and compare it with the existing parser implementation.

**Next: inspect the R3 metadata validator.**

```bash
sed -n '1,260p' recovery/donor_snapshots/R3/metadata_validator.py
```

The goal is to identify reusable validation mechanics, not retain its legacy metadata schema.

## User

#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable


class MetadataValidationError(Exception):
    pass


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_required_fields(entry: dict, required: list[str]) -> list[str]:
    errors = []
    for field in required:
        if field not in entry:
            errors.append(f"Missing required field: {field}")
    return errors


def validate_no_extra_fields(entry: dict, allowed: set[str]) -> list[str]:
    return [f"Unexpected field: {k}" for k in entry.keys() if k not in allowed]


def validate_enum(value: str, allowed: list[str], field: str) -> list[str]:
    if value not in allowed:
        return [f"Invalid value for {field}: {value}"]
    return []


def validate_pattern(value: str, pattern: str, field: str) -> list[str]:
    import re

    if not re.match(pattern, value):
        return [f"Invalid pattern for {field}: {value}"]
    return []


def validate_entry(entry: dict, schema: dict) -> list[str]:
    errors = []

    required = schema["required"]
    properties = schema["properties"]
    allowed_fields = set(properties.keys())

    errors.extend(validate_required_fields(entry, required))
    errors.extend(validate_no_extra_fields(entry, allowed_fields))

    for field, rules in properties.items():
        if field not in entry:
            continue

        value = entry[field]

        if "enum" in rules:
            errors.extend(validate_enum(value, rules["enum"], field))

        if "pattern" in rules:
            errors.extend(validate_pattern(value, rules["pattern"], field))

        if rules.get("type") == "integer":
            if not isinstance(value, int):
                errors.append(f"Field {field} must be integer")

        if rules.get("type") == "string":
            if not isinstance(value, str):
                errors.append(f"Field {field} must be string")
            if "minLength" in rules and len(value) < rules["minLength"]:
                errors.append(f"Field {field} must have minLength {rules['minLength']}")

    return errors


def iter_manifest_entries(path: Path) -> Iterable[tuple[int, dict]]:
    with path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip():
                continue
            yield i, json.loads(line)


def validate_manifest(
    manifest_path: Path,
    schema_path: Path,
) -> None:
    schema = load_json(schema_path)

    all_errors: list[str] = []

    for line_num, entry in iter_manifest_entries(manifest_path):
        errors = validate_entry(entry, schema)
        for err in errors:
            all_errors.append(f"[line {line_num}] {err}")

    if all_errors:
        raise MetadataValidationError("\n".join(all_errors))


def main() -> None:
    base = Path("/home/kimberly/cics_v2")
    manifest_path = base / "sources_manifest.jsonl"
    schema_path = base / "metadata_schema_v1.json"

    validate_manifest(manifest_path, schema_path)
    print("[OK] Metadata validation passed")


if __name__ == "__main__":
    main()

## Assistant

R3 `metadata_validator.py` is **REBUILD as a validator, salvage only its JSONL iteration concept**.

Its limitations are substantive:

- It implements only a subset of JSON Schema: required fields, extra fields, enums, patterns, integers, and strings.
- It does not correctly enforce all JSON Schema semantics, including nested objects, arrays, references, formats, numeric constraints, and composition.
- `validate_pattern()` uses `re.match()` rather than full-string matching.
- Its type checks can produce secondary errors when a value has the wrong type.
- Blank JSONL lines are silently ignored.
- It validates records individually but performs no cross-record or cross-manifest integrity checks.
- It is hardcoded to a legacy schema and machine-specific directory.

The canonical parser already demonstrates the correct direction with `Draft202012Validator` and `FormatChecker`. We should build shared validation around that standard rather than port this validator.

**Next inspect R3's determinism verifier.** This is likely the most directly salvageable remaining component.

```bash
sed -n '1,260p' recovery/donor_snapshots/R3/determinism_verifier.py
```

We need to see whether it can be adapted to verify canonical manifest bytes and portable identities across corpus relocation.
