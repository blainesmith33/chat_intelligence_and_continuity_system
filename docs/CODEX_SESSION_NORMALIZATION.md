# Phase 32B Codex normalization

Phase 32B projects one pinned Phase 32A manifest into existing CICS intake records and a private line-level evidence ledger. The adapter verifies each referenced preservation object before creating a bundle and checks the bytes again when reading them for normalization. Its input is the archive and the manifest SHA-256. Mutable Codex session directories are outside that read path. [Preservation contract](CODEX_SESSION_PRESERVATION.md)

## Architecture

CICS already defines separate source, document, message, and conversation graph records. This adapter uses the canonical source, document, and message schemas, BLAKE3 source and record identities, deterministic manifest serialization, and upstream manifest bindings. Codex JSONL is a new input format to those existing records. The native ledger records operational observations such as tool calls and compaction alongside the message projection. A canonical message requires a speaker and text. A canonical conversation graph can express explicit intra-document edges, but the rollout chronology alone supplies no reply graph or authoritative active branch. This phase keeps native turn, call, fork, and compaction observations as evidence for later graph construction. [Schema and manifest contract](reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md) · [Identity and configuration contract](reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md)

The local ACMP 0.1.0 checkout at `0b059abf59bc842bba8aab7d4e3aedf5373690b8` supplies prose contracts for source preservation, reference and lineage, exact-byte integrity, and scope of authority. Its accepted minimum ingestion plan targets a Git commit-tree adapter. The checkout has documentation and a docs bootstrap script, with executable normalization and conformance tooling still gated. CICS follows those shared boundaries through pinned input, origin-preserving locators, explicit unresolved relations, and checksummed projections. The normalization bundle uses CICS schema and identity conventions. [Semantic interpretation governance](SEMANTIC_INTERPRETATION.md)

## Source observations and projection

| Native envelope | Lines | Observed structures and treatment |
| --- | ---: | --- |
| `response_item` | 31,911 | Messages, reasoning, tool configuration, function and custom calls and outputs, and a web search call |
| `event_msg` | 22,705 | User and agent observations, task and turn events, compaction, settings, token counts, and execution telemetry. Nested item types include command execution, file changes, MCP calls, image views, compaction, reasoning, and extensions |
| `session_meta` | 61 | Session declarations, timestamps, fork and parent identifiers, source variants, and local runtime metadata |
| `turn_context` | 303 | Model and environment context, permission and approval policy shapes, and native turn identifiers |
| `world_state` | 285 | Environment state observations |
| `token_usage_record` | 1,447 | Usage scoped to native response, turn, thread, and session, with counters alongside related token-count events |
| `compacted` | 46 | Replacement history, window identifiers, retained context, and native counters, retained as boundary observations with exact source pointers |

The canonical projection uses `response_item/message` and keeps its native role, timestamp when valid, and text parts joined in native order by LF. These records include 346 user, 2,226 assistant, and 393 developer messages. Event mirrors stay in the ledger with their roles and source lines. The role records observed authorship. Whether an utterance is an instruction, proposal, authorization, or completion claim requires later evidence assessment. Runtime results preserve observed status and exit codes, while task-completion events remain recorded completion reports. An observed exit code applies to that runtime event; verified completion of a broader task requires independent evidence.

Tool responses correlate to earlier requests in the same snapshot by explicit native call ID. Function and custom response families must match their request family. Explicit incompatible turn IDs block a match. Multiple candidates remain ambiguous and missing candidates remain unmatched. Scope for approval evidence stays at its source event or argument pointer. This corpus yielded 190 explicit escalation requests in recognized call arguments, with no structured approval response on the recognized event routes. Runtime policy fields describe configuration. This projection derives no grant from those fields or from message or tool-output prose.

The ledger covers every one-based source line in manifest order, including malformed lines and unsupported envelopes. Each row carries exact source object and line SHA-256, a disposition, native type and structural fields when readable, and typed evidence annotations as applicable. Boundary records keep their native pointers. Sensitive payloads, full tool commands and output, reasoning, media, and nested vendor fields remain addressable in the preserved bytes. The `unsupported-records.jsonl` report also flags messages that lack projectable text or contain code points the canonical JSONL serializer and validator cannot represent together. Such lines retain their raw locators. The qualified corpus contains 56,758 ledger lines, zero malformed or unsupported envelopes, zero excluded lines, and all 2,965 direct messages projected. The native inventory records 108 observed route and field-type shapes.

## Identity and reconciliation

| Identity | Derivation and meaning |
| --- | --- |
| Registered source | CICS BLAKE3 `src_` ID over the format namespace and exact object bytes. The object SHA-256 remains the Phase 32A integrity locator |
| Source path | Versioned local key over the recorded Codex root, regular or archived directory kind, and exact relative path |
| Snapshot | Versioned key over the path key and object SHA-256. A repeated capture of the same path and bytes keeps its snapshot key |
| Derived session | Canonical `doc_` ID over the snapshot key. Each document represents one provisional observed snapshot |
| Declared identifiers | Native values retained by field and metadata line, including both `id` and `session_id` |
| Source event and message | Stable versioned ledger ID over document and one-based line, and existing CICS message ID over document and source locator |

One snapshot has two metadata declarations at lines 1 and 2. Both `id` values differ, as do both `session_id` values. Another snapshot has one metadata declaration with conflicting `id` and `session_id`. The parent field in that declaration equals its `session_id` alias. The observed fork reference has two candidate declarations across its own and another snapshot. The parent reference has one external candidate and a self-alias match. Both relationships remain unresolved. Two exact native aliases recur across declarations. The audit preserves each declaration, its candidates, and exact locators. Identical source bytes may share a registered source while their observed paths remain distinct. Future reconciliation can compare repeated paths and line digests with identity declarations and other evidence.

## Execution and verification

Run the CLI from CICS with its existing Python environment. The output parent must be an existing owner-only directory disjoint from the preservation archive.

```bash
project_data=/run/media/deck/WD5T/data_archive/project_data
py=/run/media/deck/WD5T/data_archive/runtimes/cics-semantic-work/python312/bin/python3.12
pin=a6c63c35e816f374fe350606715e85830d68ce0984baee2c5bfa62e24edd259c
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
result=$("$py" -m cics.ingestion.codex_normalization normalize \
  --archive "$project_data/codex-session-preservation" --manifest-sha256 "$pin" \
  --output-parent "$project_data/codex-session-normalization")
bundle=$("$py" -c 'import json, sys; print(json.load(sys.stdin)["output"])' <<< "$result")
"$py" -m cics.ingestion.codex_normalization verify --output "$bundle"
(cd "$bundle" && sha256sum --strict -c SHA256SUMS)
```

Each invocation creates a fresh private bundle. The presence of a verified `SHA256SUMS` is the completion check. The catalog `normalization.json` pins the input manifest, adapter version, policy identity, deterministic artifact digests, and canonical manifest identities. The three `*_manifest.jsonl` files use standard CICS contracts. The other deterministic files are `source-events.jsonl`, `record-accounting.json`, `identity-reconciliation.json`, `native-inventory.json`, and `unsupported-records.jsonl`.

The deterministic replay compares those eight artifacts and the catalog byte for byte. The three standard `*_manifest.meta.json` sidecars carry the real production time and are audit files alongside `execution.log`. The full `SHA256SUMS` list binds every file in each bundle and varies with those run-specific artifacts. Keep bundles, identity observations, tool details, and receipts in the private archive. Only implementation, synthetic tests, and aggregate documentation belong in Git.

Normalization reads one preserved object at a time and retains the canonical message collection in memory for manifest validation. Larger archives may require streaming canonical validation. Correlation is scoped to one observed snapshot, and the checksums attest to recorded bytes and outputs. Broader real-world outcome verification remains an evidence task.

## Phase 32C approach

Start from a verified 32B catalog and build a separate attribution ledger with explicit evidence and review status. Use repository and registry anchors, corroborate working-directory hints, and carry unresolved session relationships forward. Include negative tests for shared workspaces, forks, partial snapshots, and references to repositories absent from the local registry.
