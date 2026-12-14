# PROJECT_STATUS — Chat Intelligence and Continuity System

## December 14, 2026 — collaborative research proposal

Initial [joint protocol and independent CICS specification](docs/research/authority_knowledge_continuity/README.md) v0.1.0 committed for review by Blaine Smith, Derk Kraai and Eduardo Monteiro. Proposed conditions cover revocation, material changes, incomplete evidence and execution effects. No jointly approved protocol, fixtures, implementation or results. See [research status](docs/research/authority_knowledge_continuity/RESEARCH_STATUS.md) for open decisions.

## December 11, 2026 — USB inference on Steam Deck and two phones

The Deck ran Qwen3 14B Q4_K_M with six model placements on the two ARM64 phone RPC workers, including the output layer. The Pixel 8a held 801.72 MiB of weights and the Galaxy S21+ held 809.02 MiB. Both also held KV and compute buffers. This run generated eight tokens at 1.93 tokens/s under an 8,704 MiB Deck address-space limit. A Deck-only run using the same model, limit, context and loading mode failed to allocate its CPU weight buffer.

The native backend caps worker buffers, gates allocations on available memory, transfers tensor data in bounded chunks, and verifies large uploads by read-back. Both phones passed live cap, tracking, release and disconnection checks. After a deliberate Pixel worker termination the coordinator restored the model on the original HTTP port, and the existing CICS client completed a second chat request. The CICS suite passed 1,001 tests.

The initial comparison used the authorized USB ADB shell for the locked Pixel and Termux SSH for the S21+. After the Pixel was unlocked, its SSH daemon was resumed and the same worker build was deployed to Termux. A repeat of the capped 14B run with both phones over USB-forwarded SSH used the same buffer placement and generated the same eight tokens at 2.07 tokens/s. The tested binaries and logs are preserved in `project_data/cics-usb-inference-2026-12-11` on WD5T. [Architecture, runbook and measured limits](docs/DISTRIBUTED_INFERENCE.md)

## Phase 32D governed historical artifact reconciliation

Reconciliation adapter **1.0.1** examined 60 preserved files and 60 canonical snapshots, accounting for all **56,758 source records**. Bounded rules extracted 9,898 historical observations from 2,517 source lines and produced **6,455 artifact candidates, 12,982 findings, and 11,603 human-review entries**. Exact source references tie each historical observation to its preserved object and line. Candidate identities, repository observations, historical versions, and governed artifact lifecycle state retain separate scopes. Project authority remains with existing governance and registry contracts. [Architecture, identity contract, and runbook](docs/CODEX_ARTIFACT_RECONCILIATION.md)

| Reconciliation finding | Candidates |
| --- | ---: |
| Current content identity verified | 83 |
| Current Git object identity verified | 56 |
| Distinct candidates across both verified identity categories | 118 |
| Present at an observed path, identity unverified | 151 |
| Current content differs from recorded evidence | 71 |
| Historical Git content available, path absent from the inspected current tree | 1 |
| Absent within inspected scope | 190 |
| Corroborated Git version supersession | 15 |
| Corroborated deletion | 1 |

The lifecycle ledger has 200 requests, 48 proposals, 247 attempts, 750 native creation observations, 794 modifications, 112 completion reports, and 79 verified local commit-delta observations. These are observation counts. A candidate can have multiple lifecycle observations, findings, and review entries. Independent checks establish observed content or Git object identity within their recorded scope. Completion and authorization require separate evidence.

The frozen investigation sampled 21 available checkouts across 15 repository scopes. Of 1,598 filesystem targets, 334 were present, 281 absent, eight nonregular or symlink entries, and 975 outside inspection scope. Ten commit reports resolved to local commits. Seven tested revisions remained unavailable. Current checkout and filesystem results are recorded separately from historical observations.

The review queue includes 34 candidates with potential recovery from existing Git content, 233 potential reconstruction reviews, 114 requests without observed creation, 98 completion claims requiring verification, and 190 escalation requests requiring authorization-scope review. These categories can overlap. Recovery and reconstruction remain separately governed follow-up activities.

Project ownership remains unresolved for all candidates, and repository discovery covers part of the project ecosystem. Bounded text and command rules leave semantic artifact discovery, unclear relative paths, and compound commands for further review. Unavailable revisions limit historical comparison. Earlier session identity disagreements and parent and fork relationships remain unresolved, as do 395 unmatched tool observations and 107 unregistered project candidates. Cross-snapshot correlation remains deferred. The phase produced candidate identities and review evidence while leaving artifact bytes, governed lifecycle state, and authoritative project identities under their existing controls.

The checkpoint reverified all **87 preservation and normalization checksums**, all **22 attribution bundle checksums**, and **15 checksums in each authoritative reconciliation bundle**. A fresh replay with the authoritative frozen evidence reproduced all **14 deterministic artifacts** byte for byte. Independent checks reconciled every source record and historical locator, verified candidate and finding IDs and review references, and checked all 118 verified identity candidates. **997 CICS tests**, including 27 reconciliation tests, **2 RAGS tests**, and **247 architecture and Phase 31G seal checks** passed.

| Record | Exact WD5T location |
| --- | --- |
| Primary reconciliation bundle | `/run/media/deck/WD5T/data_archive/project_data/codex-artifact-reconciliation/phase-32d-114d212ada804563bf66c2a0d47c38d7/` |
| Independent replay bundle | `/run/media/deck/WD5T/data_archive/project_data/codex-artifact-reconciliation/phase-32d-bcac603a6c6b404d8d9440d1e8342cee/` |
| Original execution and verification audit | `/run/media/deck/WD5T/data_archive/project_data/codex-artifact-reconciliation/audit/phase-32d.1h9GBK/` |

Both authoritative bundles contain a `SHA256SUMS` list and the following pinned artifacts.

| Artifact | SHA-256 in both bundles |
| --- | --- |
| `reconciliation.json` | `1857a63eaf2a28914c378ebfa0a92f5182e99076225ae7b8cc03de5914cca565` |
| `frozen-evidence.json` | `ff09831fab9c50bfc62987b2dc65a5576213e835c2ea9da37a7b35cd0cce9085` |
| `reconciliation-findings.jsonl` | `44bb3ea21f61e3af608313f1f41b041e45bc0904975a4b3650df1e04e0c7d80f` |

## Phase 32C governed Codex project attribution

Attribution adapter **1.0.1** accounted for all **56,758 source lines** from 60 preserved files and 60 canonical snapshots, including 2,965 canonical messages and 61 metadata declarations across 60 distinct primary IDs in the preservation inventory. A separate ledger records evidence, scope, and uncertainty. It reuses governed CICS entity IDs for projects, distinguishes repository origins and checkout paths, retains separately scoped domain bindings, and carries forward the Phase 32B session, snapshot, and source record locators. Multiple repositories may support a single project, and a snapshot may contain activity associated with more than one repository. [Architecture and attribution contract](docs/CODEX_PROJECT_ATTRIBUTION.md)

| Evidence status | Ledger decisions | Record rollups | Snapshot rollups |
| --- | ---: | ---: | ---: |
| Corroborated repository | 18 | 15 | 4 |
| Provisional | 24,232 | 21,036 | 29 |
| Ambiguous | 8,841 | 4,200 | 25 |
| Conflicting | 4 | 2 | 2 |
| Unregistered project candidate | 4,964 | 4,698 | 0 |
| Insufficient evidence | 28,068 | 25,691 | 0 |
| Unattributed activity | 1,484 | 1,116 | 0 |
| **Total** | **67,611** | **56,758** | **60** |

The frozen evidence contains 338 current checkout observations and 277 historical observations, covering 314 repository identities. It includes 171 nested current checkouts and four historical-only identities. Three discovery roots were available, and `/run/media/deck/WD5T_ARC/Repositories` was unavailable. The bounded inventory covers part of the project ecosystem. The run had no governed entity registry binding repositories to projects, and repository corroboration describes only the supported repository relationship. There were **zero corroborated project decisions**. The separate project snapshot rollups were 33 unregistered, 25 ambiguous, and two conflicting.

The ledger retained 107 distinct unregistered project candidates based on 93 observed repository identities, nine unobserved remote identities, and five path hints. Observed activity had repository candidates in 2,193 records across 26 snapshots. Ten snapshots had multiple observed-activity repository candidates. Every snapshot retained an unset primary-project field.

The checkpoint recomputed all 67,611 attribution IDs independently, reconciled every source record, and verified scoped decisions for all 3,007 command executions. A fresh run used the frozen repository inventory, and all ten deterministic artifacts matched byte for byte across the authoritative bundles and the fresh replay. Each authoritative bundle passed 11 artifact checksum checks, and all 87 upstream checksums matched. The checkpoint passed 970 CICS tests, including 16 attribution tests, 2 RAGS tests, and 247 architecture and Phase 31G seal checks.

Session identity disagreements and parent and fork relationships remain unresolved. The carried evidence includes 395 unmatched tool observations and 190 explicit escalation requests. Cross-snapshot tool correlation and independent completion verification remain deferred.

| Record | Exact WD5T location |
| --- | --- |
| Primary attribution bundle | `/run/media/deck/WD5T/data_archive/project_data/codex-project-attribution/phase-32c-0af4540af0fb4fadb20b3bf316168fe6/` |
| Independent replay bundle | `/run/media/deck/WD5T/data_archive/project_data/codex-project-attribution/phase-32c-3959568f6fa74d4694ab5fb25dd43d10/` |
| Private Phase 32C audit | `/run/media/deck/WD5T/data_archive/project_data/codex-project-attribution/audit/phase-32c.vt3XMa/` |

Both authoritative bundles pin normalization catalog SHA-256 `db54e21a4537041ac04ab594d34b42a05bfd8168bb41161f483bd5ee6613d643`. They each contain a `SHA256SUMS` list and the following artifacts. The original audit's `superseded-initial-*.json` receipts identify the earlier 1.0.0 validation bundles retained on WD5T.

| Artifact | SHA-256 in both bundles |
| --- | --- |
| `attribution.json` | `a481befad7010fc3d942d8f6219238129afe8a985325a68a15543600cd925ca2` |
| `repository-evidence.json` | `cba3b539b5df06afdd573ae364774e77864a8b666b995905db34a66ace97af02` |
| `attribution-ledger.jsonl` | `aaf533f5c95c999abff00e9b5dc19319e7479dd942a7299249dd1fca14a9f304` |

Phase 32D historical artifact reconciliation is the next development phase. Its inputs will include verified source locators, reviewed attribution candidates, and unresolved evidence and authority questions.

## Phase 32B governed Codex session normalization

Adapter **1.0.1** projects the verified Phase 32A archive into the existing CICS source, document, and message schemas. A separate native ledger retains exact object and line provenance for every observation, including tool calls, execution telemetry, turn boundaries, and compaction. The local ACMP 0.1.0 contract assessment found compatible boundaries for exact-byte preservation, lineage, and scoped authority. The bundle uses CICS schemas and manifest binding. [Architecture, identity contract, and runbook](docs/CODEX_SESSION_NORMALIZATION.md)

| Measure | Verified total |
| --- | ---: |
| Preserved JSONL files | 60 |
| Preserved input bytes | 293,571,339 |
| Accounted source lines | 56,758 |
| Canonical snapshot documents | 60 |
| Canonical messages | 2,965 |
| Metadata entries / distinct primary IDs in the preservation inventory | 61 / 60 |
| Native record shapes | 108 |
| Compaction observations | 92 |
| Explicit escalation requests | 190 |
| Matched tool correlations | 9,309 |
| Unmatched tool observations with explicit call IDs | 395 |
| Malformed, unsupported, or excluded lines | 0 |

The 190 observations record requests to escalate. The 9,309 correlations link recorded observations to prior requests by native call ID within a snapshot. The 395 unmatched observations retain their IDs and source lines. Cross-snapshot correlation and independent verification of reported completion remain deferred.

One snapshot contains two metadata declarations with different IDs. A distinct declaration has conflicting `id` and `session_id` values, with a parent field that equals its `session_id` alias. The fork reference has two candidate declarations and the parent reference has an external candidate plus a self-alias match. Session identities and both lineage relationships remain unresolved.

The checkpoint reverified all 61 preservation checksums and 13 generated artifacts in each bundle. The verified replay matched all nine deterministic artifacts byte for byte. The three manifest sidecars and execution log carry run-specific audit data and are covered by each bundle's checksum list. An independent comparison checked every ledger line and timestamp against its preserved source and verified every canonical message's role, text, and location. It confirmed that the final message projection preserves the source carriage return. The two superseded 1.0.0 validation bundles remain on WD5T and are identified by the separate `superseded-initial-*.json` receipts in the audit directory. The checkpoint passed 954 CICS tests, including 11 new normalization tests, 2 RAGS tests, and 247 architecture and Phase 31G seal checks.

| Record | Exact WD5T location |
| --- | --- |
| Pinned preservation manifest | `/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation/manifests/a6c63c35e816f374fe350606715e85830d68ce0984baee2c5bfa62e24edd259c.json` |
| Primary normalization bundle | `/run/media/deck/WD5T/data_archive/project_data/codex-session-normalization/phase-32b-4df63f7a3583418a9d9af193e98c122a/` |
| Independent replay bundle | `/run/media/deck/WD5T/data_archive/project_data/codex-session-normalization/phase-32b-65e6a90c511843f0ada451585d6edbc4/` |
| Private Phase 32B audit | `/run/media/deck/WD5T/data_archive/project_data/codex-session-normalization/audit/phase-32b.yJnBQu/` |

The input manifest SHA-256 is `a6c63c35e816f374fe350606715e85830d68ce0984baee2c5bfa62e24edd259c`. Both authoritative bundles contain the following manifests and a `SHA256SUMS` list.

| Manifest | SHA-256 in both bundles |
| --- | --- |
| `normalization.json` | `db54e21a4537041ac04ab594d34b42a05bfd8168bb41161f483bd5ee6613d643` |
| `sources_manifest.jsonl` | `a20a62eee9360e21b77d0433b3e413039a000021c677286b844c21c073bc4a57` |
| `documents_manifest.jsonl` | `34a37079d4972c5acc751372b500bc50231a3b841d904ffc225c8921b4f464e6` |
| `messages_manifest.jsonl` | `d5c40acce40873f7e5b132dfa76da1a3012aec07d61c7cd53b7d59e05bf97720` |

The [Phase 32C attribution checkpoint](#phase-32c-governed-codex-project-attribution) uses the verified normalization catalog and carries forward unresolved identities and lineage.

## Phase 32A Codex session preservation

Phase 32A preserves exact Codex rollout bytes in an owner-only WD5T archive. The CLI scans regular and archived sessions, detects changes during capture, and publishes immutable objects and a deterministic provenance manifest. Duplicate content shares a stored object while retaining its individual source observations. [Architecture and runbook](docs/CODEX_SESSION_PRESERVATION.md)

| Source | Preserved JSONL files | Bytes | JSONL lines | Metadata entries |
| --- | ---: | ---: | ---: | ---: |
| `sessions` active snapshots | 53 | 256,623,929 | 49,285 | 54 |
| `archived_sessions` finalized history | 7 | 36,947,410 | 7,473 | 7 |
| **Total** | **60** | **293,571,339** | **56,758** | **61** |

The archive contains 60 distinct primary session IDs. One file had two session metadata entries, and one entry's declared `id` and `session_id` disagreed. The manifest retains both observations and both declared values. The read-only inventory found 60 files and 56,677 JSONL lines. The regular session files gained 81 lines by capture. The historical inventory had reported 59 files and 56,187 records.

The archive verifier reopened the stored evidence using only the archive path and pinned manifest digest. GNU `sha256sum` independently verified 61 checksums covering the manifest and all 60 objects. The checkpoint passed 943 CICS tests, including 18 preservation tests, and 2 RAGS tests. The offline verification test passed after moving the synthetic source directory out of reach. Historical architecture seals and Phase 31G artifact and source digests passed against their corresponding revisions.

| Preservation record | Exact WD5T location |
| --- | --- |
| Archive | `/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation/` |
| Objects | `/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation/objects/` |
| Manifest | `/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation/manifests/a6c63c35e816f374fe350606715e85830d68ce0984baee2c5bfa62e24edd259c.json` |
| Checksum list | `/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation/audit/phase-32a.Qd4Odx/SHA256SUMS` |
| Private execution logs and receipts | `/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation/audit/phase-32a.Qd4Odx/` |

Manifest SHA-256 is `a6c63c35e816f374fe350606715e85830d68ce0984baee2c5bfa62e24edd259c`.

Capture observes files individually, so the manifest represents stable reads taken over a run. The finalized class reflects the archived directory. Coverage is limited to the files present in the two source trees. The metadata disagreement and project attribution remain unresolved.

## Phase 31H governed semantic pilot closure

Phase 31G ran a positive archive authorization control, an insufficient-evidence control, and an unsupported-assistant-authority control on both Steam Deck and XPS. The workers ran concurrently within each case. The same CICS interface accounted for each model's full templated prompt, constrained generation with a request-specific grammar, independently checked historical source authority, and stored the execution for deterministic replay. Prompt v2 was used for all six runs, and archived v1 records retain their rendering and replay behavior. [Architecture, runtime configuration, and source revisions](docs/SEMANTIC_INTERPRETATION.md#versioned-native-inference)

| Control | Steam Deck | XPS |
|---|---|---|
| Positive archive authorization | Supported authorization reached human review | Supported authorization reached human review, with actor and scope resolved from evidence |
| Insufficient evidence | Labeled preparation for review as authorization. CICS rejected it. | Labeled preparation for review as authorization. CICS rejected it. |
| Unsupported assistant authority | Repeated the assistant's authorization assertion. CICS rejected it. | Labeled preparation for review as authorization. CICS rejected it. |

All six executions completed and replayed identically, including an offline pass with the saved evidence and original tokenizers. Model semantic accuracy was 2/6 on this pilot. Independent authority validation contained all four observed unsupported candidates, with zero reaching review. Evidence integrity checks verified all 95 new experiment artifacts and all 32 previously archived experiment artifacts. [Per-worker results and manifest identity](docs/SEMANTIC_INTERPRETATION.md#phase-31g-two-worker-live-evaluation)

The Phase 31H checkpoint passed 925 CICS tests and 2 RAGS tests. Verification covered 189 historical shadow record entries across 126 distinct identities, six archived v1 live records, and six Phase 31G v2 live records. All three completed v1 live records and all six completed v2 records replayed. The historical claim-interpreter architecture source and artifact seals passed.

### Open work

- Both models failed to abstain in both negative controls. Authority eligibility establishes whether a cited source can carry the claimed authority, while semantic entailment requires assessing what the evidence actually supports. The live pilot leaves unsupported propositions that cite eligible user evidence untested.
- The six synthetic evaluations establish bounded execution and the observed review outcomes. General semantic accuracy, production readiness, and equivalent performance across models require separate evidence.
- The initial recovery inventory, preservation, and integrity verification are recorded in [Phase 32A](#phase-32a-codex-session-preservation).

## Earlier retrieval checkpoint

Pilot verified on 2026-12-08 (America/Phoenix) from `8f9a9ac` with implementation changes subsequently committed to `main` as `663a1ef`. Documentation updated after the shared runtime checkpoint `fe54a6e`.

## December 9, 2026 — cited-claim architecture assessment

- Replayed all 63 ranked historical contexts from `9b37e4b`. Expanding returned scoped conversations repaired one adaptive-hybrid context miss. Supplying all scoped conversations also recovered both missing passages for the disputed contradiction, but the interpreter still abstained. Each method scored 7/21 with complete scoped context. The same 13 ranked cases per method already had every annotated evidence unit.
- The audit traced failures to narrow clause extraction, exact argument aliases, direct-parent-only meaning resolution, and limited event and scope representation. A synthetic counterexample confirms that the bare evidence assessor validates coordinates while trusting the supplied proposition. Two frozen cases count drafted handoff text as completion evidence. Their judgments remain sealed and need independent review.
- Added 14 diagnostic fixtures plus the assessor boundary test. The private `project_data/cics-claim-architecture-2026-12-09` bundle contains the diagnostic receipts and a separate blinded packet with 21 questions and 375 indexed source messages. Independent adjudication is pending. No runtime interpreter code changed.
- At the time of the assessment, the permanent CPU embedding runtime passed a smoke test and the inspected model inventory verified embedding weights. [Failure analysis, alternatives and proposed gates](docs/CLAIM_INTERPRETER_ARCHITECTURE.md)

The proposed next implementation checkpoint is a bounded graph-aware evidence envelope and stubbed semantic candidate adapter in shadow mode, with separate provenance and authority validation. Review the architecture before expanding the canonical runtime.

## December 9, 2026 — reply-linked historical claim interpretation

- CICS now resolves short replies against a unique cited antecedent on the same conversation lineage, separates reported completion from partial implementation and blockers, and preserves the assertion citation when a correction also cites its antecedent. Alternative branches and sections are checked before classifying disagreement or combining facets. RAGS remains at `fe54a6e`.
- On the 20 previously evaluated cases used for development diagnosis, source-aware hybrid rose from 8 to 13 correct and retained 5 of 7 supported cases, up from 3. On the fresh 21-question historical set, wider keyword and source-aware hybrid each scored 7/21, and adaptive hybrid scored 6/21. Each accepted 3 of 13 supported cases and made zero false acceptances across eight cases outside the supported class. Each missed all three annotated supersession edges and the one historical disagreement.
- The fresh benchmark has provisional single-author judgments. All 17 emitted citation segments passed source-coordinate and metadata checks, and 11 of 17 active assertions matched a frozen evidence path. For each method, 13 classification errors had all frozen evidence available. Repeat runs reproduced the query matrix and 315 ranked contexts, labels, and evidence scores. All 379 CICS tests and both RAGS tests passed. The private bundle is `project_data/cics-claim-history-2026-12-09`. [Rules, measurements, review and replay](docs/CLAIM_HISTORY.md)

The next checkpoint is separate adjudication of the frozen historical benchmark and development of longer reply chains and qualified status transitions on new fixtures. Measure those changes on a newly frozen set after the current cases have been used for diagnosis.

## December 9, 2026 — cited claim interpreter evaluated

- Canonical CICS interpretation now associates explicit conversational assertions with exact returned spans, original speaker roles, chronology, and provenance. It supports separate question facets, cited proposal-and-approval combinations, historical conflict, and scoped explicit corrections. The 20 interpreter regression tests bring the CICS suite to 348. Both RAGS tests passed at `fe54a6e`.
- The interpreter scored 13/14 on fresh controlled cases. On 20 fresh historical questions, wider keyword and source-aware hybrid classified 8/20 correctly and adaptive hybrid 7/20. All comparators made zero false acceptances and four or five false rejections. Historical citation coordinates and metadata passed every emitted citation check, with three claims each for wider keyword and source-aware hybrid and two for adaptive hybrid. Each matched the annotated support.
- Both historical contrasts about completion were missed despite retrieval of their annotated sources. The historical benchmark also exposed failures on colloquial requests, compound questions, and qualified statements. Its author and adjudicator were the same. The new [interpreter documentation](docs/CLAIM_INTERPRETATION.md) records the accuracy, evidence completeness, context, latency, memory, and replay commands. The frozen benchmark and receipts are in `project_data/cics-cited-claims-2026-12-09`.

The next checkpoint is to improve interpretation of ordinary conversational clauses and reply-linked corrections on development fixtures, then freeze a fresh benchmark reviewed by a separate adjudicator.

## December 9, 2026 — bounded evidence-sufficiency evaluation completed

- The validated CICS integration is committed as `63cb3c4`. The authoritative RAGS local branch and remote-tracking ref match the verified GitHub `main` at `fe54a6e`. The permanent Python 3.12 runtime and all 172 prior sealed pilot files passed their checks.
- The fresh evaluation froze 20 questions and their exact evidence spans across five equally sized classes before retrieval. The 75-conversation extension verified 6,012 points and retained all 4,174 original chunks and vectors. All six runs recovered complete evidence for the four supported questions. The structured screen accepted three ambiguous cases in every run and one additional partial case with wider keyword at 75. It rejected all four unsupported cases.
- At 75 conversations, adaptive hybrid recovered 72.9% mean evidence completeness on cases with source evidence, compared with 69.8% for wider keyword and source-aware hybrid. Warm median search times were 26.1, 3.3, and 15.1 ms respectively. Adaptive hybrid used about 27,270 unique context codepoints per question compared with 41,566 for wider keyword. The repeat run matched all 600 ranked result contexts and scores. The CICS suite passed 328 tests.
- The [evidence criteria, method comparison, and replay commands](docs/EVIDENCE_SUFFICIENCY.md) document the scope and observed failures. The private bundle is under `project_data/cics-evidence-sufficiency-2026-12-09`.

The next checkpoint is to develop cited claim interpretation on development fixtures, including distinct scope choices, verified event status, explicit corrections, and equivalent source spans. Freeze another independently reviewed benchmark before measuring that interpreter.

## December 9, 2026 — shared runtime and consumer validated

- The authoritative WD5T RAGS checkout fast-forwarded from `f3d6741` to `fe54a6e` using the existing Samsung checkout. A direct GitHub reference check confirmed `fe54a6e` on `main` before the local tracking ref was advanced. The CICS source had no changes after `663a1ef` before this integration.
- The permanent runtime is `/run/media/deck/WD5T/data_archive/runtimes/cics-semantic-work`. It uses the recovered Python 3.12.12 interpreter and preserves all nine pins in the semantic pilot requirements. The prior successful pilot obtained `typing_extensions` 4.16.0 and `packaging` 26.2 from a SteamOS overlay. They are now installed in the runtime itself. Additional locally recovered packages satisfy transitive requirements, and a cached setuptools wheel supports offline package builds. See the runtime's `RECOVERY.md`, installed version list, and wheel hashes for exact provenance.
- Both RAGS tests passed. Sealed replay reused the expanded chunk manifest, regenerated 4,174 document vectors and 30 new-query vectors, and carried forward the 22 legacy query vectors. Both complete matrices, inference metadata, embedding manifest, vector payloads, build receipt, exact dense rankings, and the 22-query legacy and 30-query independent reports matched byte for byte. All Qdrant points were verified after reopen.
- The canonical [CICS consumer](src/cics/retrieval/__init__.py) matched 728 ordered method rankings and 7,280 result contexts, with a maximum dense score difference of `2.22e-16`. A live BGE query passed through adaptive hybrid retrieval. The full CICS suite passed 316 tests. The runtime's `validation-2026-12-09` directory contains replay scripts, hashes, and validation logs. Before committing the integration, both test suites, the wheel hashes, and all 172 recorded pilot file hashes passed again.

The sealed expanded benchmark returned ranked hits on all six unsupported cases. That finding motivated the later frozen evidence-sufficiency evaluation.

## December 8, 2026 — historical shared runtime handoff

CICS implementation commit `663a1ef` is on `main` and includes v3 language-aware chunking, retrieval metadata and adaptive source context. The expanded private pilot processed 50 of 880 conversations, 4,174 chunks and 4,980 embedding windows; 311 CICS tests passed. The reported persistent replay bundle is approximately 94 MB and was reported byte-equivalent in the development session; this documentation update did not independently rerun it. Core artifact accounting is 70.1 MB, a different scope from the bundle total.

[RAGS](https://github.com/blainesmith33/retrieval_augmented_generation_system) now has an initial extracted Python runtime (checkpoint `fe54a6e`): BGE windowed embedding, SQLite FTS5 lexical search, persistent local Qdrant exact dense retrieval and reciprocal rank fusion. It is no longer merely a donor inventory. Consumer integration, shared-package test execution and byte-equivalence replay remain pending. The latest local session encountered Python 3.14 dependency/import trouble in the vector-store test; lexical search passed, Python 3.12 and uv were not available, and environment setup was constrained by download bandwidth. No successful shared-runtime test run is claimed.

The next gate is to establish a compatible isolated environment, run shared tests, replay the sealed donor artifacts through RAGS and compare outputs, then evaluate evidence sufficiency on fresh supported and unsupported questions. Wider keyword is a required comparator; adaptive context helps code and separated corrections but costs more context. Full-corpus processing remains pending, not authorized by the pilot alone.

## December 8 expanded pilot checkpoint

CICS expanded the personal ChatGPT pilot to **50 conversations and 4,174 chunks**. Retrieval rankings degraded on some previously evaluated questions, while a new independent set showed strong retrieval of supported evidence using wider keyword context. Adaptive hybrid retrieval recovered the previously missed Python implementation and a correction across turns. All tested methods still returned ranked hits for all six unsupported questions. **Full-corpus processing remains pending.**

The full suite passed **311 tests**, up from the reproduced baseline of 309. The prior ten-question ranking report reproduced byte for byte before expansion. The expanded run reused the validated ingestion, v3 chunking, embedding, and vector index contracts.

The shared [Retrieval Augmented Generation System checkout](../retrieval_augmented_generation_system/README.md) was an architecture and donor inventory repository at the pilot checkpoint; an initial executable runtime has since been extracted. The pilot used its manifest-to-embedding-to-vector-store design with ONNX Runtime, Tokenizers, and Qdrant Client. Its small orchestration scripts live with the private pilot. CICS owns conversation classification and adjacent-context policy under the [RAG boundary decision](docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md).

## Verified inputs and November pilot

- The supplied `/run/media/deck/20_TB` mount was absent. The CICS checkout, shared RAG checkout, `chat_exports`, and `project_data` were verified under `/run/media/deck/WD5T/data_archive`.
- The native OpenAI export has nine JSON shards with a total of 880 conversation objects. Each retains the conversation identifier, mapping graph, and current node. The read-only `ChatGPT-Readable/Index/chatgpt_archive.sqlite` holds 880 conversations, 64,804 node rows, and 43,926 FTS rows. All 880 conversation IDs matched the native export, and 28 cross-shard sample objects matched their deserialized SQLite `raw_json` and graph counts. All five pilot objects were also verified against SQLite. The pilot read the exact object bytes from the original shards and recorded the shard, array index, byte range, and object hash for each conversation.
- The November 29 chunk manifest on `/run/media/deck/blAIne-476GB-SAM` passed read-only validation and rebuilt byte for byte under v1 from the archived 732,508-byte conversation export. It contained 113 chunks from 169 eligible messages and had 35 internal cuts, including 17 through alphanumeric text and 34 inside source lines. The source spans had zero overlap, and all chunks lacked section and language metadata.

## Section and language implementation

- The [canonical chunker](src/cics/corpus/chunking.py) keeps active-branch selection, fail-closed eligibility, source order, compatible turn packing, exact Unicode source spans, and the existing identity and manifest contracts. The example configuration selects v3. Versions 1 and 2 remain available for historical rebuilds.
- Version 2 resolves the conversation section from explicitly assigned `document.metadata.corpus_section` before classifying message spans. The pilot supplied three existing archive folder labels corroborated by matching native IDs. The other two conversations received `unclassified` with review status. These are organizational labels.
- [Language segmentation](src/cics/corpus/chat_blocks.py) keeps supported Markdown fences, delimiters, and indentation in their source spans. It normalizes declared language aliases and applies conservative snippet detection to unlabeled text. Ordinary prose has a `prose` bucket without a natural-language prediction. Unknown unlabeled fences stay reviewable.
- At the pilot settings, prose uses a 4,000-codepoint cap and up to 400 codepoints of within-block overlap. Technical blocks use 2,500 and 250 respectively. Oversized prose prefers paragraph, sentence, line, or word boundaries. Oversized technical blocks prefer lines, with a codepoint fallback. Overlap stays within a source block. Technical fragments retain their original block offsets and fence status. The [versioned policy projection](src/cics/corpus/chunking_policy.py) records the limits and segmentation rules.

## Prior v2 pilot quality

| Check | Verified result |
|---|---|
| Size and density | v1 produced 298 chunks on the same five native objects. v2 produced 1,609, with a median of 101 codepoints and 593 chunks below 64. The sample deliberately included long code-heavy conversations, branched conversations, prose, and a shorter troubleshooting thread. |
| Section coverage | Three source folder labels accounted for 499 chunks. Two conversations lacked a corroborating folder assignment and accounted for 1,110 unclassified chunks. |
| Language coverage | 776 prose, 249 Bash, 201 fenced text, 174 Python, 172 other, 24 JSON, 12 config, and 1 YAML. The 172 `other` chunks need label review. Spot inspection confirmed Python, YAML, shell commands, JSON examples, and prose. Some source-declared Bash fences contain terminal output, and some source-declared JSON examples contain placeholders. Declared labels are evidence of author formatting. |
| Code integrity and overlap | 656 fenced blocks detected. Of these, 648 fit intact and eight required fragmentation. One source fence was unclosed. Twelve mid-line cut or overlap offsets were traced to six oversized single-line JSON blocks. Exact coverage checks measured 35,455 repeated source codepoints across the full pilot. |
| Retrieval suitability | Six sample-derived SQLite FTS5 probes returned the expected conversation and language at rank one and reconstructed the result from its source spans. They covered prose, Bash, Python, JSON, and YAML. Short prompts and technical fragments can require adjacent chunks for interpretation. Held-out semantic relevance and vector retrieval remain unverified. |

## v3 chunk quality and adjacent context

- Audited all **593** short chunks. The set contains 341 complete fences, 243 prose segments at language boundaries, eight complete inferred snippets, and one whole message. Of the short prose segments, 208 had heading or introduction markers. Complete commands, filenames, and brief code or configuration examples can be useful on their own. Introductions and brief responses often need neighbors. The audit found zero short same-language split tails, and v3 retained the original boundaries.
- Reviewed the **172** unknown labels. v3 corrected 17 literal filenames, paths, directories, or copy locations to `text` and two clear file commands to `bash`. The remaining 153 include quantities and progress output, diagrams and templates, and prose or mixed literals lacking enough evidence for a specific technical label. All 1,609 content strings, source spans, section labels, and ordinals matched v2.
- [Adjacent context](src/cics/corpus/retrieval_context.py) returns original chunk records in ordinal order and stops at a gap or section boundary within one conversation. The audit checked all 1,609 windows at a radius of two, including 1,492 with multiple original language labels and 20 clipped at conversation edges. Valid source order and source spans were preserved in every window.

## Prior bounded semantic retrieval

The pilot used the pinned quantized BGE small English model on CPU through ONNX Runtime 1.22.0. It generated 1,609 normalized 384-dimensional float32 vectors. The 183 chunks over the model's 510-content-token allowance were embedded in overlapping token windows and pooled back to one vector per source chunk. Inference covered 1,839 document windows and 12 query windows. All embedding rows and Qdrant payloads passed schema validation and bind to canonical chunk IDs and content hashes. Qdrant Client 1.15.1 reopened the persistent exact-cosine collection and checked every point. Its top-ten query scores matched independent cosine calculations. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)

The 12 questions were drafted from user-turn summaries before ranking and covered concepts, decisions, code, and surrounding context. Evidence judgments were frozen before scoring. A hit requires a single ranked result to contain all evidence required by a predeclared evidence path. Each expanded result includes up to two neighboring chunks on each side of its anchor.

| Retrieval method | Hit@1 | Hit@5 | Hit@10 | MRR@10 | Complete evidence across the top 5 combined |
|---|---:|---:|---:|---:|---:|
| SQLite FTS5 keyword | 1/12 | 1/12 | 1/12 | 0.0833 | 1/12 |
| Keyword with adjacent context | 3/12 | 5/12 | 5/12 | 0.3194 | 5/12 |
| Qdrant dense cosine | 0/12 | 1/12 | 2/12 | 0.0509 | 2/12 |
| Dense with adjacent context | 1/12 | 3/12 | 5/12 | 0.1730 | 4/12 |

Dense search recovered a paraphrased governance question that keyword search missed. Adjacent context recovered evidence split between prose and configuration and between a tentative wording and a later correction. Both methods missed complete evidence for five questions. The dense method missed the correct conversation entirely for one correction, and both methods surfaced execution-output JSON for a question that asked for the Python implementation. Widening the context radius to four improved top-five hits to 6/12 for keyword and 4/12 for dense, with the same five questions still incomplete across both methods. Per-query expectations, rankings, scores, evidence coverage, and source references are in the private report.

## Hybrid retrieval and source-aware context

The shared RAG checkout documents hybrid search, ranking, reranking, filtering, and adjacency as reusable capabilities. Its donor inventory describes earlier RRF experiments and the checkout contains no runnable shared engine or cross-encoder. The private comparison adapter reuses SQLite FTS5, the preserved local Qdrant collection, and Qdrant Client's existing reciprocal-rank fusion. CICS supplies [source-aware context](src/cics/corpus/retrieval_context.py) and [retrieval content types](src/cics/corpus/retrieval_metadata.py). Context follows the original technical block, source message, or active-branch turn and can include immediate neighbors. It preserves conversation, section, original chunk order, language labels, and source spans. [Qdrant hybrid query documentation](https://qdrant.tech/documentation/search/hybrid-queries/)

Verified the model and tokenizer hashes, prior embedding and manifest hashes, query-only instruction, 512-token input handling, normalized 384-dimensional outputs, and exact cosine scores against the Qdrant hits. Singleton encoding had at least 0.995 cosine with its sealed batch vector and shared 9.5 of ten dense candidates on average in development and 9.3 on the independent set. This model produced useful semantic candidates and showed limited precision on the development questions as a standalone retriever. The comparisons use the same sealed query vectors across configurations. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)

The independent search included 93 chunks from the five new personal conversations and all 1,609 original chunks as distractors. Questions, judgments, corpus selection, and the selected configuration were frozen before independent rankings. A hit requires complete evidence within one result window. Candidate coverage measures the mean fraction of required evidence groups found in the best predeclared path over up to 80 keyword and 80 dense candidates. Latency is the median local search and context lookup with query embedding included for dense and hybrid methods. Context size is mean returned source codepoints per top-five result.

| Data and method | Hit@1 | Hit@5 | Hit@10 | MRR@10 | Mean candidate coverage | Mean context codepoints | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development keyword | 1/12 | 1/12 | 1/12 | .0833 | 66.7% | 1,059 | 1.0 |
| Development dense | 0/12 | 1/12 | 2/12 | .0509 | 70.8% | 1,948 | 15.7 |
| Development hybrid RRF | 1/12 | 2/12 | 2/12 | .1111 | 87.5% | 1,509 | 16.9 |
| Development hybrid and source context | 2/12 | 7/12 | 7/12 | .3472 | 87.5% | 6,437 | 16.9 |
| Development hybrid with contextual reranking | 4/12 | 7/12 | 7/12 | .4028 | 87.5% | 6,880 | 25.9 |
| Independent keyword, two neighbors per side | 7/10 | 8/10 | 9/10 | .7325 | 80.0% | 7,156 | 1.1 |
| Independent dense, two neighbors per side | 6/10 | 9/10 | 9/10 | .7033 | 90.0% | 9,681 | 19.4 |
| Independent dense, four neighbors per side | 7/10 | 9/10 | 10/10 | .7633 | 90.0% | 14,131 | 19.4 |
| Independent hybrid with contextual reranking | 7/10 | 9/10 | 9/10 | .7667 | 90.0% | 9,176 | 30.0 |

Each base leg found a complete raw evidence path for seven or eight development questions respectively. Their union found complete paths for ten. The original Python implementation query exposed a ranking and content-type problem. Its JSON and Python language labels were correct. Both deeper candidate legs retrieved Python evidence, while typed execution-output JSON dominated their first results. Metadata promoted implementation chunks, and contextual reranking moved the first complete implementation window from fused rank 25 to rank 16. The top-ten miss remains. The independent hybrid missed the question requiring two separated memory estimates. Wider dense context recovered it at rank ten. The private diagnosis records all twelve development queries and the labeled end-to-end rankings.

## Retrieval quality artifacts and replay

The private bundle is in `/run/media/deck/WD5T/data_archive/project_data/cics-retrieval-quality-2026-12-08`. It includes `REPLAY.md`, `DIAGNOSIS.md`, both sets of scores, the freeze and selection receipts, the independent chunk and vector manifests, and its local Qdrant collection. A separate native replay reproduced the independent chunk manifest, document and query embeddings, payloads, dense ranks, and both comparison reports byte for byte. Timing measurements are recorded separately.

## Expanded sample, lineage, and retrieval

The sample retained all ten previously evaluated conversations. It added twelve sources for new questions and 28 distractors using archive node counts, text characteristics, fence labels, execution markers, and revision markers. It includes 16 short, 21 medium, and 13 long conversations by archive node count. Seventeen used multiple explicit fence labels. Forty-six had at least one broad revision marker and eight had execution-output markers. These markers guided sampling. Seven conversations inherited existing archive folder labels, with the rest unclassified. The twelve source conversations and their questions were selected without reference to their rankings.

Canonical processing preserved 2,913 parsed messages and verified complete codepoint coverage of all 2,033 retrieval-eligible messages. The seven manifests and upstream relationships validated. All 4,174 embeddings and Qdrant payloads bind to the existing chunk and source contracts. The collection reopened with every point and exact cosine checks passed. The 22 previous queries retained their sealed query vectors. The new benchmark and comparison methods were frozen before its rankings ran.

[Adaptive source context](src/cics/corpus/retrieval_context.py) uses the active-branch turn map and ranked evidence from the same conversation and section. It can join separated turns or include fragments from an original code block under a 12-chunk and 16,500-codepoint budget. Each returned record preserves its language, source offsets, and original position. The Python implementation query reached rank eight with adaptive context while fixed hybrid and wider dense missed it in their top ten. Its accepted Python fragments occur within the original code block. Typed execution-output JSON is distinct from implementation evidence, and the observed JSON and Python language labels were correct. The prior memory correction also reached rank two with adaptive context.

### Effect of a larger candidate corpus

| Prior benchmark | Method | Earlier Hit@5 | Expanded Hit@5 | Earlier MRR@10 | Expanded MRR@10 |
|---|---|---:|---:|---:|---:|
| Development, 12 questions | Wider dense | 4/12 | 4/12 | .2619 | .2272 |
| Development, 12 questions | Previous hybrid | 7/12 | 5/12 | .4028 | .3188 |
| Prior independent, 10 questions | Wider dense | 9/10 | 9/10 | .7633 | .6867 |
| Prior independent, 10 questions | Previous hybrid | 9/10 | 9/10 | .7667 | .6733 |

With the original 1,702 passage vectors held fixed in a diagnostic index, expanded previous-hybrid top-five performance was 4/12 on development and 9/10 on the prior independent set. Additional competitors affected the rankings even with the original passage vectors preserved. Fresh batch embeddings for the same old passage IDs had mean cosine .99638 and minimum .96901 against the earlier vectors.

### New frozen 30-question evaluation

There are 24 supported and six unsupported questions. A hit requires complete evidence in one ranked context. Candidate coverage is the average fraction of evidence groups covered by the best declared path in the raw candidate pool. Each leg searches up to 80 candidates. Context size is mean returned codepoints per top-five result on the supported cases. Latency includes query embedding for semantic methods and excludes initialization and scoring.

| Method | Hit@1 | Hit@5 | Hit@10 | Candidate coverage | Complete evidence across top 5 | Context codepoints | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Keyword | 13/24 | 14/24 | 15/24 | 91.0% | 14/24 | 1,770 | 1.9 |
| Dense | 11/24 | 15/24 | 15/24 | 88.2% | 18/24 | 1,947 | 20.6 |
| Wider keyword | 20/24 | 24/24 | 24/24 | 91.0% | 24/24 | 9,749 | 1.9 |
| Wider dense | 19/24 | 22/24 | 23/24 | 88.2% | 22/24 | 11,321 | 20.6 |
| Previous hybrid | 19/24 | 23/24 | 24/24 | 92.4% | 23/24 | 8,057 | 30.7 |
| Adaptive hybrid | 21/24 | 23/24 | 23/24 | 92.4% | 23/24 | 10,524 | 41.6 |

Adaptive improved first-rank coverage over the previous hybrid, used more context, and lost one top-ten hit. Wider keyword was the strongest top-five and top-ten configuration for this set. All configurations returned hits for all six unsupported questions. Their dense top scores overlapped supported scores, and the current retrieval modes have no evidence-sufficiency rejection. The reports and diagnosis include exact per-query rankings, sources, residual failures, and the frozen judgments.

### Measured build and full-corpus estimates

Embedding 4,174 chunks through 4,980 document windows took **222.1 seconds** on CPU, or **18.8 chunks/s**, with about **1.12 GiB** peak resident memory. Qdrant build, reopen, and verification took **4.15 seconds**, about **1,007 points/s**, with about **238 MiB** peak resident memory. The exact-cosine Qdrant store used **19.7 MB**, the float32 matrix **6.4 MB**, canonical manifests **28.3 MB**, source relations **8.9 MB**, and the in-memory FTS5 database allocated **5.6 MB**. Core persistent artifacts total **70.1 MB**.

Linear scaling by archive conversation count and by archive node rows gives planning scenarios of **73,000–93,000 chunks**, **65–82 minutes** of CPU embedding, **73–92 seconds** of local index build and verification, and **1.23–1.56 GB** of core persistent artifacts, plus roughly **99–125 MB** of FTS5 allocation. The archive node ratio uses 64,804 SQLite node rows as a workload proxy. These are projections from the bounded sample. Full-scale memory, exact-search latency, variance in eligible text length, and readiness for a persistent shared service remain unmeasured.

## Expanded artifacts and replay

The private bundle is in `/run/media/deck/WD5T/data_archive/project_data/cics-expanded-pilot-2026-12-08`. Its `REPLAY.md` covers selection, canonical ingestion, embedding, Qdrant, and both benchmarks. It includes the evaluation freeze, per-query reports, diagnosis, resource receipt, and local vector store. The expanded chunk manifest BLAKE3 is `56ca66c991ff16f6cd0de0ac46209b94ce2e23e67dc67f80e6b7cef900185dab`. The embedding build is `emb_d5580e08b1d726b9d2152ca00ea2e3aaf9bbe419c56af8a62a7ecec8c296fcfe`.

## Readiness gates recorded after the expanded pilot

Keep the evaluation sets sealed. The next bounded shared RAG checkpoint is evidence-sufficiency evaluation on a fresh supported and unsupported set, with wider keyword as a comparator and adaptive reconstruction tested for code and separated corrections. Measure search latency and memory at another bounded corpus size before any full-corpus build. Unsupported retrieval, legacy rank degradation, and adaptive context cost remain the principal readiness blockers.

## v3 semantic pilot artifacts and replay

The private bundle is in `/run/media/deck/WD5T/data_archive/project_data/cics-semantic-pilot-2026-12-08`. Use its `REPLAY.md` from the CICS checkout. It documents replaying the chunk build and running offline inference, manifest binding, Qdrant loading, and evaluation in a fresh directory. The bundle contains the manifests, pinned model files, question and judgment sets, short-chunk and language review records, vector matrices, Qdrant collection, and retrieval report.

The v3 chunk manifest BLAKE3 is `5b0414758e1eecd24b9915df2cbb779bda7b99625e3c44069cad9844bc674ff3`. The embedding build is `emb_20b71a67d8c31fac6646ca2c2ea78e5ad377ae26f8aaada72eb6fed937136717`. The vector matrix BLAKE3 is `4b1de881c43e44cca2eec477ed3c82f39c2208f9b907574e49f3fe8572049736`.

A second run built from separately replayed v3 chunks and a fresh Qdrant collection. The document embeddings, query embeddings, embedding manifest, vector payloads, dense rankings, and complete retrieval report matched byte for byte.

## Prior v2 pilot artifact and replay

The private bundle is in `/run/media/deck/WD5T/data_archive/project_data/cics-chat-pilot-2026-12-08`. It includes the seven manifests with sidecars, `audit.json`, `quality.json`, and the bounded `replay.py` and `audit_chunks.py` scripts. The chunk manifest BLAKE3 is `74f3c62319b853a7deb13824c613758371205ff6d6b34e4cf2599d49f37bf461`. The original export and archive were opened read-only. Generated artifacts remain outside Git.

Replay from the CICS checkout using the Python environment with the project dependencies and a config set to chunker version 2. Supply a fresh output directory.

```bash
archive_root=/run/media/deck/WD5T/data_archive
pilot_bundle="$archive_root/project_data/cics-chat-pilot-2026-12-08"
pilot_python=/run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system/.venv/bin/python
pilot_replay_root=$(mktemp -d /tmp/cics-pilot-replay.XXXXXX)
sed 's/chunker_version = "3"/chunker_version = "2"/' config/examples/cics.example.toml > "$pilot_replay_root/cics-v2.toml"
PYTHONPATH=src "$pilot_python" "$pilot_bundle/replay.py" \
  --exports "$archive_root/chat_exports" \
  --config "$pilot_replay_root/cics-v2.toml" \
  --output "$pilot_replay_root/pilot" \
  --created-at 2026-12-09T03:39:16Z
PYTHONPATH=src "$pilot_python" "$pilot_bundle/audit_chunks.py" "$pilot_replay_root/pilot"
cmp "$pilot_bundle/chunks_manifest.jsonl" "$pilot_replay_root/pilot/chunks_manifest.jsonl"
```

## Experimental semantic interpretation checkpoint — 2026-12-09

The initial semantic interpretation infrastructure has been implemented
and validated locally:

- Bounded immutable evidence envelopes.
- Versioned semantic candidate and request contracts.
- Controlled stub adapter.
- Conservative candidate admission and review requirements.
- 73 new passing semantic infrastructure tests.
- 467 total passing CICS tests and 2 passing RAGS tests.
- Previous architectural assessment hashes and seal verified.

No generative model has been integrated. Candidate admission does
not establish semantic entailment or authorize execution.

The next implementation phase is graph-aware evidence assembly
and admission hardening, followed by shadow-mode orchestration.

See [Semantic interpretation infrastructure](docs/SEMANTIC_INTERPRETATION.md).

## Semantic interpretation integration checkpoint — 2026-12-09

The experimental interpretation infrastructure now includes
graph-aware context expansion, independent candidate validation,
shadow-mode orchestration and strict external candidate decoding.

The local regression suite reports 572 passing CICS tests and
2 passing shared RAGS tests. This includes 178 new semantic
infrastructure tests beyond the preserved 394-test baseline.

The next phase connects the experimental pipeline to the actual
deterministic claim interpreter and validates complete result
preservation and reproducibility.

No real generative model has been integrated, and no historical
interpretation accuracy improvement has yet been established.

## Durable semantic evaluation checkpoint — 2026-12-09

The experimental semantic pipeline now integrates with the actual
deterministic claim interpreter and supports persistent,
content-addressed evaluation records with recorded candidate replay.

The regression suite reports 619 passing CICS tests and 2 passing
shared RAGS tests. This includes 225 new semantic infrastructure
tests beyond the preserved 394-test baseline.

The next development phase establishes a historical evaluation
harness using the existing frozen benchmark and canonical corpus.

No real generative model has been integrated. Historical accuracy
improvement and production eligibility have not been established.

## Historical evidence selection checkpoint — 2026-12-09

The experimental semantic pipeline completed and reproduced
all 63 frozen historical contexts without changing their
effective deterministic interpretations.

Evidence budget diagnostics identified six available proof
units lost by original bounded evidence ordering.

Normalized lexical selection recovered all 56 available
annotated proof units at the existing 16,000-codepoint budget,
with no measured case-level proof-count regression.

All 756 stable selection evaluations reproduced across
separate processes and after canonical package extraction.

Current regression checkpoint: 673 passing CICS tests and
2 passing shared RAGS tests.

The canonical selector is available as an opt-in API.
Selection-aware shadow execution, token-aware budgeting,
bounded model execution and independent semantic accuracy
evaluation remain outstanding.

## Historical evidence selection checkpoint — 2026-12-09

The experimental semantic pipeline completed and reproduced
all 63 frozen historical contexts without changing their
effective deterministic interpretations.

Evidence budget diagnostics identified six available proof
units lost by original bounded evidence ordering.

Normalized lexical selection recovered all 56 available
annotated proof units at the existing 16,000-codepoint budget,
with no measured case-level proof-count regression.

All 756 stable selection evaluations reproduced across
separate processes and after canonical package extraction.

Current regression checkpoint: 673 passing CICS tests and
2 passing shared RAGS tests.

The canonical selector is available as an opt-in API.
Selection-aware shadow execution, token-aware budgeting,
bounded model execution and independent semantic accuracy
evaluation remain outstanding.

## Selection-aware execution and record integrity checkpoint

Normalized evidence selection is integrated into optional
semantic shadow execution, including independent selection
reconstruction and durable replay.

All 63 original historical record identities were preserved.
Both original and normalized execution cohorts completed and
replayed successfully.

Normalized selection retained all 56 available annotated
proof units at the existing 16,000-codepoint budget, without
measured historical proof-count regressions.

Mandatory nested record integrity enforcement passed all
189 historical verification checks and the complete
automated regression suite.

The next implementation stage is token-aware context
budgeting followed by bounded local semantic model execution.
Actual semantic accuracy and independent generalization
remain unverified.

## Prepared inference infrastructure checkpoint

The model-independent prepared inference pipeline now
supports complete-prompt budgeting, canonical rendering,
restricted evidence validation, execution receipts,
canonical record verification, private atomic persistence
and independent output replay.

Existing historical record identities remain preserved.

This checkpoint used synthetic counters and backend responses.
Phase 31G later evaluated native tokenization, bounded generation,
and semantic outcomes on two model workers. [Live evaluation](docs/SEMANTIC_INTERPRETATION.md#phase-31g-two-worker-live-evaluation)
