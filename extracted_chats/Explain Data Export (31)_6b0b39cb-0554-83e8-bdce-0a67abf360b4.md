# Explain Data Export (31)

- Conversation ID: `6b0b39cb-0554-83e8-bdce-0a67abf360b4`
- Exported: 2026-12-08T21:56:57.716Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The design document already defines the intended package ownership and explicitly identifies cross-cutting contracts that must be resolved before promotion. That gives us a useful baseline for checking whether R3 belongs in `src/cics/corpus/` or should contribute to existing configuration and provenance modules.

First, inspect the design rules and proposed repository shape:

```bash
sed -n '1,100p' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

I want to verify the intended package boundaries before comparing the module-level donor mapping and promotion sequence.

## User

\# CICS Canonical Source Tree Design \
&#x20;\
Status: reconstruction/consolidation design only   \
Prepared: 2026-08-25   \
Basis: \`CICS_COMPONENT_CONSOLIDATION_MATRIX.md\`, \`CICS_ARCHITECTURE_RECONSTRUCTION.md\`, \`CICS_IMPLEMENTATION_STATUS.md\` \
&#x20;\
This document defines the proposed canonical repository/source layout after component-by-component analysis of recovered R1/R2/R3 implementations. It does \*\
\*not\*\* authorize implementation of missing CICS features and does \*\*not\*\* promote donor code into \`src/\`. \
&#x20;\
The donor snapshots under \`recovery/donor_snapshots/\` remain preservation evidence until each KEEP/ADAPT component is deliberately promoted or rewritten aga\
inst the contracts below. \
&#x20;\
\## Design rules \
&#x20;\
1\. \*\*Do not mirror donor directory structure.\*\* R1, R2, and R3 are historical lineages, not architectural boundaries. \
2\. \*\*Identity precedes processing.\*\* Source, document, chunk, embedding, vector payload, and artifact identities must not depend on absolute machine paths o\
r transient filesystem sort order. \
3\. \*\*Manifest is the processing boundary.\*\* Chunking, embeddings, vector loading, and retrieval must bind to explicit manifests rather than re-derive orderi\
ng from directory scans. \
4\. \*\*Configuration owns paths.\*\* Product modules must not contain \`/home/deck\`, \`/home/kimberly\`, \`\~/cics\`, \`D:\\...\`, hostnames, ports, collection names, or\
&#x20;machine-specific process assumptions as embedded authority. \
5\. \*\*Generated/runtime state is not source.\*\* Embedding arrays, Qdrant state, checkpoints, logs, generated chunks, audit outputs, caches, and corpus payload\
s must not be treated as canonical Git source. \
6\. \*\*Historical defects are not compatibility requirements.\*\* Recovered loader/query incompatibility, path-derived IDs, regex project extraction, and unrest\
ricted artifact writes must not be preserved merely because they existed historically. \
7\. \*\*KEEP means logic preservation, not necessarily file preservation.\*\* Packaging/import cleanup and interface normalization are allowed when the behavior \
is otherwise sound. \
8\. \*\*ADAPT components are promoted only after their required shared contracts exist.\*\* \
&#x20;\
\## Proposed canonical repository shape \
&#x20;\
\`\`\`text \
chat_intelligence_and_continuity_system/ \
├── README.md \
├── docs/ \
│   └── reconstruction/ \
│       ├── CICS_ARCHITECTURE_RECONSTRUCTION.md \
│       ├── CICS_EVIDENCE_INDEX.md \
│       ├── CICS_IMPLEMENTATION_STATUS.md \
│       ├── CICS_PROJECT_RECONSTRUCTION.md \
│       ├── CICS_COMPONENT_CONSOLIDATION_MATRIX.md \
│       └── CICS_CANONICAL_SOURCE_TREE_DESIGN.md \
├── recovery/ \
│   ├── manifests/ \
│   └── donor_snapshots/ \
│       ├── R1/ \
│       ├── R2/ \
│       └── R3/ \
├── config/ \
│   └── examples/ \
│       └── cics.example.toml \
├── schemas/ \
│   ├── artifact_metadata_v1.json \
│   ├── corpus_metadata_v1.json \
│   ├── entity_v1.json \
│   ├── chunk_record_v1.json \
│   └── vector_payload_v1.json \
├── src/ \
│   └── cics/ \
│       ├── \_\_init\_\_.py \
│       ├── config/ \
│       │   ├── \_\_init\_\_.py \
│       │   ├── loader.py \
│       │   └── models.py \
│       ├── provenance/ \
│       │   ├── \_\_init\_\_.py \
│       │   ├── hashing.py \
│       │   └── identity.py \
│       ├── artifacts/ \
│       │   ├── \_\_init\_\_.py \
│       │   ├── input.py \
│       │   ├── metadata.py \
│       │   ├── state.py \
│       │   ├── service.py \
│       │   ├── reporting.py \
│       │   └── maintenance.py \
│       ├── corpus/ \
│       │   ├── \_\_init\_\_.py \
│       │   ├── layout.py \
│       │   ├── manifest.py \
│       │   ├── validation.py \
│       │   ├── determinism.py \
│       │   ├── audit.py \
│       │   └── chat_chunking.py \
│       ├── embeddings/ \
│       │   ├── \_\_init\_\_.py \
│       │   ├── generator.py \
│       │   └── manifest.py \
│       ├── vector/ \
│       │   ├── \_\_init\_\_.py \
│       │   ├── interface.py \
│       │   └── qdrant_store.py \
│       ├── retrieval/ \
│       │   ├── \_\_init\_\_.py \
│       │   └── query.py \
│       └── registry/ \
│           ├── \_\_init\_\_.py \
│           ├── builder.py \
│           └── policy.py \
└── tests/ \
&#x20;   ├── unit/ \
&#x20;   ├── integration/ \
&#x20;   └── fixtures/ \
\`\`\` \
&#x20;\
The tree above is a destination design, not a command to create every empty file immediately. Directories/modules should appear only when the associated con\
solidation step begins. \
&#x20;\
\## Module ownership and donor mapping \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This confirms an important distinction: **the canonical source-tree design is a destination architecture, not implementation authorization.** Its opening explicitly prohibits promoting donor code or creating missing features merely to fill out the proposed tree.

It also resolves the apparent conflict between the design and the schema/manifest contract:

- The schema/manifest contract establishes what CICS must guarantee.
- The source-tree design establishes where those responsibilities belong.
- The consolidation matrix establishes which recovered components can satisfy those responsibilities.
- Donor code is promoted only after the required shared contracts exist.

### What this means for R3

The proposed `src/cics/corpus/` ownership is already defined:

| Module | Intended responsibility |
|---|---|
| `layout.py` | Configurable corpus layout policy |
| `manifest.py` | Canonical source/document manifest construction |
| `validation.py` | Structural and semantic validation |
| `determinism.py` | Reproducibility verification |
| `audit.py` | Corpus audit reporting |
| `chat_chunking.py` | Chat-specific chunk construction |

R3 maps naturally into these responsibilities, but it does not establish their canonical interfaces. In particular, `manifest.py` must respect the CICS source/document distinction, and `validation.py` must use the complete schema and semantic contracts.

### Next: inspect the module ownership and donor mapping

We need the rest of the design document, especially its cross-cutting contracts and consolidation order. Start with:

```bash
sed -n '100,182p' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

This covers configuration, provenance, artifact ownership, and corpus ownership. After that, we'll inspect the remaining sections in order and reconcile the promotion sequence.

No code has been promoted or modified.

## User

\## Module ownership and donor mapping \
&#x20;\
\### \`src/cics/config/\` \
&#x20;\
Owns all portable configuration loading and validation. \
&#x20;\
Recovered basis: \
&#x20;\
\- R1 \`policies/roots.json\` — ADAPT \
\- R1 \`policy_loader.py\` — ADAPT \
\- R3 \`canonical_control_layer_config.json\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- no machine-specific absolute path is authoritative in source; \
\- deploy-time paths/services are supplied through explicit configuration; \
\- configuration is validated before downstream modules run; \
\- corpus policy and artifact-root policy may remain distinct logical sections while sharing one loading mechanism. \
&#x20;\
The recovered R1/R2 \`config/paths.json\` files are REJECT and must not be promoted. \
&#x20;\
\### \`src/cics/provenance/\` \
&#x20;\
Owns hashing and durable identity semantics shared by all subsystems. \
&#x20;\
Recovered basis: \
&#x20;\
\- R3 \`hashing.py\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- preserve useful BLAKE3 hashing functions; \
\- replace \`doc_id = blake3(normalized_absolute_path)\` with a portable identity rule; \
\- distinguish content hash from identity hash; \
\- define stable source/document/chunk IDs before corpus, embedding, vector, and retrieval promotion. \
&#x20;\
This module is the first source-level consolidation dependency. \
&#x20;\
\### \`src/cics/artifacts/\` \
&#x20;\
Owns the recovered artifact lifecycle as one coherent subsystem. \
&#x20;\
Recovered basis: \
&#x20;\
\- R1 \`artifact_input.py\` — KEEP \
\- R1 \`artifact_meta.py\` — KEEP \
\- R1 \`artifact_state.py\` — KEEP \
\- R1 \`artifact_paths.py\` — ADAPT \
\- R1 lifecycle scripts — ADAPT \
\- R1 reporting/maintenance scripts — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- preserve the validated state transition concept; \
\- consolidate standalone scripts behind a service/API layer; \
\- use configured bounded roots; \
\- use portable artifact identity rather than absolute path as the primary reference; \
\- add integrity/audit semantics before destructive operations are promoted; \
\- do not restore unrestricted \`write_file.py\` or \`parse_and_write.py\` behavior. \
&#x20;\
\### \`src/cics/corpus/\` \
&#x20;\
Owns controlled corpus layout, source manifests, validation, deterministic rebuild checks, audits, and chat segmentation. \
&#x20;\
Recovered basis: \
&#x20;\
\- R3 \`directory_builder.py\` — ADAPT \
\- R3 \`manifest_builder.py\` — ADAPT \
\- R3 \`metadata_validator.py\` — ADAPT \
\- R3 \`determinism_verifier.py\` — KEEP \
\- R3 \`audit_report.py\` — ADAPT \
\- R2 \`chunk_chat_corpus.py\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- manifest records are authoritative inputs to downstream processing; \
\- ordering derives from manifest identity, not absolute-path sorting; \
\- chat chunking operates on an explicit normalized source/message contract rather than only arbitrary \`.txt\` trees; \
\- the recovered R3 engineering taxonomy becomes configurable corpus policy, not a universal hard-coded CICS directory structure; \
\- schema validation must enforce the actual canonical schema completely. \
&#x20;\
The R1/R2 byte-identical naive coding chunker is REJECT and does not enter this subsystem. \
&#x20;\
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This section establishes the ownership boundaries and, importantly, confirms that **provenance is the first source-level consolidation dependency**.

There is one sequencing distinction worth preserving:

- Provenance identity and hashing already exist in `src/cics/provenance/`.
- The graph validation work has been consolidated and pushed.
- The remaining R3 corpus-control implementation has not been promoted.
- Configuration must be reconciled with provenance so corpus policy cannot override durable identity semantics.

### Findings from this section

**1. Configuration**

R1 and R3 configuration donors are to be adapted into the existing configuration layer. Corpus policy and artifact-root policy can remain separate logical sections, but share a loader. Machine-specific paths must never become portable configuration authority.

**2. Provenance**

The current CICS implementation already provides BLAKE3 hashing, canonical JSON serialization, and source/document/node/edge/message/chunk identity functions. This is materially ahead of R3.

The next provenance review should verify the identity contracts against the design requirements, rather than import R3's hashing module.

**3. Artifacts**

R1 artifact lifecycle is a separate subsystem. It should not be mixed into corpus-control promotion.

**4. Corpus**

The R3 donor mapping is now explicit:

- `directory_builder.py` → configurable layout policy.
- `manifest_builder.py` → canonical manifest construction.
- `metadata_validator.py` → complete schema and semantic validation.
- `determinism_verifier.py` → reproducibility checks.
- `audit_report.py` → corpus audit reporting.

The recovered engineering taxonomy is optional policy, not CICS architecture.

### Next: inspect embeddings and downstream ownership

Run:

```bash
sed -n '183,249p' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

This covers embeddings, vector storage, retrieval, and registry ownership. We need these boundaries because the manifest contract must remain authoritative all the way through retrieval—not just through corpus ingestion.

## User

\### \`src/cics/embeddings/\` \
&#x20;\
Owns semantic vector generation and its binding to canonical chunk identity. \
&#x20;\
Recovered basis: \
&#x20;\
\- R2 \`create_embeddings.py\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- preserve real SentenceTransformer batching/checkpoint concepts; \
\- remove sorted-filesystem ordering as the implicit row contract; \
\- create an explicit embedding manifest binding each row to a canonical \`chunk_id\` and model/config identity; \
\- checkpoint state is runtime data, not Git source; \
\- model name, vector dimension, device, batch sizing, and paths are configuration. \
&#x20;\
R1 placeholder embedding generation is REJECT. \
&#x20;\
\### \`src/cics/vector/\` \
&#x20;\
Owns vector-store persistence independently of retrieval behavior. \
&#x20;\
Recovered basis: \
&#x20;\
\- R2 \`load_chat_embeddings_to_qdrant.py\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- define a store interface before the Qdrant adapter; \
\- payload identity uses canonical \`chunk_id\`, not row index or absolute \`chunk_path\`; \
\- collection/service settings are configuration; \
\- rebuild validates chunk manifest, embedding manifest, row count, vector dimension, and model compatibility. \
&#x20;\
\### \`src/cics/retrieval/\` \
&#x20;\
Owns query embedding, vector search, and source-grounded result reconstruction. \
&#x20;\
Recovered basis: \
&#x20;\
\- R2 \`query_chat_rag.py\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- query results are resolved directly from durable payload/manifest identity; \
\- no filesystem re-scan is used to map vector hits back to content; \
\- loader and query share one payload schema; \
\- the recovered string-\`chunk_id\` versus integer-index incompatibility is eliminated by contract, not patched ad hoc. \
&#x20;\
\### \`src/cics/registry/\` \
&#x20;\
Owns authoritative project/entity registry construction and policy. \
&#x20;\
Recovered basis: \
&#x20;\
\- R2 \`schemas/entity_schema.json\` — ADAPT \
\- R2 \`build_authoritative_registry.py\` — ADAPT \
&#x20;\
Required outcome: \
&#x20;\
\- preserve the move away from broad regex inference toward explicit authority; \
\- move historical project/folder taxonomy out of Python source into declarative policy/evidence; \
\- fix syntax and portability defects during promotion rather than preserving the broken file; \
\- authority may use folder/repository/project evidence, but folder existence alone must not silently become universal project truth; \
\- entity IDs must follow the canonical provenance/identity contract. \
&#x20;\
The R2 \`extract_projects.py\` → \`normalize_projects.py\` → \`qualify_projects.py\` heuristic lineage is REJECT and must not be restored as the authoritative reg\
istry mechanism. \
&#x20;\
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This section confirms that the canonical architecture deliberately separates three stages that the recovered R2 implementation had partially coupled:

1. **Embeddings:** generate vectors and bind every row to a canonical `chunk_id`.
2. **Vector storage:** persist vectors through a defined store interface, with canonical identity in the payload.
3. **Retrieval:** resolve search results through durable identities and manifests, never by rescanning directories.

That separation is important. A vector's row number is a storage position, not an identity. A filesystem path is a locator, not an identity. The canonical `chunk_id` is the link across all three stages.

### Consolidation implications

- Embedding checkpoints remain runtime state.
- Model and execution settings belong in configuration.
- Qdrant is an adapter, not the vector-storage architecture itself.
- Loader and query must consume the same payload contract.
- Registry authority must come from explicit evidence and policy, not broad filename or folder inference.

The registry is also distinct from corpus classification. A document's location in a folder does not, by itself, prove that it represents an authoritative project or entity.

### Next: inspect schemas and cross-cutting contracts

Run:

```bash id="d8m1ts"
sed -n '250,312p' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

This is the critical contract section. It should tell us whether the proposed package boundaries are fully supported by the existing schemas and whether any unresolved interfaces still block controlled promotion.

## User

\## Root-level schemas \
&#x20;\
Schemas live at repository root rather than inside one runtime subsystem because they define cross-module contracts. \
&#x20;\
\### Recovered/adapted schemas \
&#x20;\
\- \`schemas/entity_v1.json\` ← R2 \`entity_schema.json\` \
\- \`schemas/corpus_metadata_v1.json\` ← R3 \`metadata_schema_v1.json\` \
&#x20;\
\### Required consolidation schemas \
&#x20;\
These do not represent recovered completed implementations; they are required to prevent the historical interface failures from recurring: \
&#x20;\
\- \`artifact_metadata_v1.json\` — artifact lifecycle/state/provenance contract; \
\- \`chunk_record_v1.json\` — canonical chunk identity, source spans, content/provenance metadata; \
\- \`vector_payload_v1.json\` — shared loader/query payload contract. \
&#x20;\
Their exact fields must be decided before corresponding ADAPT code is promoted. \
&#x20;\
\## Cross-cutting contracts that must be resolved before promotion \
&#x20;\
\### 1. Portable identity \
&#x20;\
At minimum CICS needs distinct durable identities for: \
&#x20;\
\- registered source; \
\- document/conversation; \
\- message or normalized source unit where applicable; \
\- chunk; \
\- embedding build/manifest; \
\- artifact; \
\- entity/project. \
&#x20;\
Absolute filesystem paths may be recorded as observations or deployment locations, but must not be the durable identity input. \
&#x20;\
\### 2. Configuration ownership \
&#x20;\
Canonical modules receive resolved settings through the configuration layer. Donor scripts must not continue to discover authority from hard-coded paths or \
mutate \`sys.path\` to \`\~/cics\`. \
&#x20;\
\### 3. Manifest ordering \
&#x20;\
A manifest establishes the authoritative record sequence. Downstream components consume that sequence and its identity/hash. Re-sorting filesystem paths ind\
ependently at each stage is prohibited because it recreates the historical row/payload mismatch risk. \
&#x20;\
\### 4. Chunk ↔ embedding binding \
&#x20;\
Every embedding row must have an explicit canonical chunk identity. Completion means more than a correctly shaped \`.npy\` file: the embedding manifest must p\
rove model/config, row count, chunk-manifest identity, and row-to-chunk mapping. \
&#x20;\
\### 5. Vector payload contract \
&#x20;\
Qdrant point IDs may be operational IDs, but canonical chunk identity belongs in the payload. Loader and retrieval code must consume the same schema. Absolu\
te local chunk paths are not canonical payload references. \
&#x20;\
\### 6. Artifact audit/provenance \
&#x20;\
State transition behavior from R1 is retained, but destructive and approval operations require durable event/audit semantics before canonical promotion. \
&#x20;\
\### 7. Registry authority \
&#x20;\
RAG/regex mention frequency cannot create authoritative project identity. Registry authority must come from explicit governed evidence/policy, with inferenc\
e clearly labeled separately. \
&#x20;\
\### 8. Source/runtime separation \
&#x20;\
The canonical Git repository may contain source, schemas, tests, reconstruction documentation, recovery snapshots, and safe example configuration. It must n\
ot absorb mutable Qdrant state, embedding matrices, generated chunk corpora, runtime checkpoints, logs, caches, private raw chats, virtual environments, or \
machine-specific secrets. \
&#x20;\
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This section identifies the actual architectural gates. It also gives us a way to distinguish completed consolidation from merely having a collection of modules that pass unit tests.

### Contract reconciliation

| Contract | Current CICS position | Remaining requirement |
|---|---|---|
| Portable identity | Provenance identity module exists | Verify all identity types and policy against the design. |
| Configuration ownership | Loader and models exist | Verify corpus and artifact settings are governed through it. |
| Manifest ordering | Canonical contract documented | Implement authoritative sequence and manifest binding. |
| Chunk ↔ embedding | Identity primitives exist | Explicit embedding manifest and row mapping. |
| Vector payload | Schema exists | Verify loader/query compatibility against it. |
| Artifact audit | R1 donor preserved | Lifecycle events and destructive-operation audit. |
| Registry authority | R2 donor preserved | Declarative evidence and explicit authority policy. |
| Source/runtime separation | Repository design documented | Enforce through implementation and repository hygiene. |

One important correction to the earlier schema discussion: `corpus_metadata_v1.json` is explicitly identified here as an adapted R3 schema. That does not mean the old R3 schema should be copied unchanged. Its classification fields and assumptions still need to be reconciled with CICS source and document records.

### Existing schemas versus required schemas

The design identifies three required cross-module contracts:

- `artifact_metadata_v1.json`
- `chunk_record_v1.json`
- `vector_payload_v1.json`

The current repository already has schemas with those filenames, according to our earlier inventory. This means the design's original schema-creation requirement has progressed: the schemas exist. Their existence alone does not establish that their fields, references, and semantics satisfy the contracts.

We should validate them against the design before promoting dependent code.

### Next: inspect the consolidation order and implementation gate

Run:

```bash
sed -n '313,361p' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

That will let us reconcile the intended promotion order with the schema/manifest contract and the graph validator work already completed. Then we can establish the exact next implementation step rather than continuing donor review without a decision point.

## User

\## Consolidation order \
&#x20;\
Promotion should follow dependency order rather than donor order: \
&#x20;\
1\. \*\*Configuration contract\*\* — define portable settings ownership and example configuration. \
2\. \*\*Provenance/identity contract\*\* — correct R3 path-based identity and define source/document/chunk IDs. \
3\. \*\*Schemas\*\* — finalize corpus, chunk, entity, artifact, and vector payload contracts needed by recovered components. \
4\. \*\*R3 corpus-control foundation\*\* — manifest, validation, determinism, audit, configurable layout. \
5\. \*\*R1 artifact lifecycle\*\* — package KEEP helpers and ADAPT service/reporting/maintenance behavior against configuration/provenance. \
6\. \*\*R2 chat chunker\*\* — adapt to canonical source/manifest identity without starting a new ingestion implementation. \
7\. \*\*R2 embedding generator\*\* — bind embeddings to canonical chunk manifest and runtime checkpoint policy. \
8\. \*\*R2 vector loader + retrieval\*\* — establish one shared payload interface and eliminate filesystem-index coupling. \
9\. \*\*R2 authoritative registry concept\*\* — adapt schema/builder/policy after identity and authority rules are settled. \
10\. \*\*Reassess gaps\*\* — only after all salvageable donor components are consolidated determine what CICS functionality genuinely requires new implementation\
. \
&#x20;\
This ordering specifically prevents the accidental \`rebuild/cics-phase1\` work from becoming the architecture by default. \
&#x20;\
\## Explicit exclusions from canonical source \
&#x20;\
Do not promote: \
&#x20;\
\- R1 \`write_file.py\`; \
\- R1 \`parse_and_write.py\` as an unrestricted writer; \
\- R1/R2 naive coding chunker copies; \
\- R1 placeholder \`create_embeddings.py\`; \
\- R2 regex project extraction/normalization/qualification pipeline; \
\- R1/R2 obsolete \`config/paths.json\`; \
\- R2 runtime checkpoint files; \
\- R2 \`arena_mode.sh\`; \
\- R2 \`embedding_guard.sh\` as product source; \
\- R3 generated \`audit_report.json\` as product source; \
\- R4/R5 corpus/runtime trees wholesale. \
&#x20;\
All remain available as historical evidence in recovery material where already preserved. \
&#x20;\
\## Gate before creating canonical \`src/\` \
&#x20;\
The repository is ready for source promotion only after the following design decisions are recorded and internally consistent: \
&#x20;\
\- portable source/document/chunk identity rule; \
\- canonical configuration shape and root ownership; \
\- canonical manifest record and ordering rule; \
\- chunk record schema; \
\- embedding manifest contract; \
\- vector payload schema shared by loader/retrieval; \
\- artifact metadata/audit contract; \
\- entity registry authority policy. \
&#x20;\
Until those contracts are resolved, \`src/\` should remain absent on \`main\`. The next reconstruction task is therefore \*\*contract consolidation\*\*, beginning w\
ith portable identity and configuration, not code movement or new Phase-1 feature implementation. \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

This final section exposes a significant issue: **the source-tree design's promotion sequence and its final readiness gate are not fully reconciled with the repository's current state.**

The document says `src/` should remain absent until the contracts are resolved. But `src/` now exists and contains configuration, provenance, and graph validation code. The graph validator has also been committed and pushed.

That does not mean the work was wrong. It means the reconstruction documents need to reflect the actual controlled progress instead of continuing to describe an earlier repository state.

## Consolidation status after reviewing the complete design

| Stage | Current state | Assessment |
|---|---|---|
| Configuration | Loader/models exist | Contract review required |
| Provenance | Identity and hashing exist | Contract review required |
| Schemas | Canonical schemas exist | Contract verification required |
| Graph validation | Consolidated, tested, pushed | Completed for current graph scope |
| R3 corpus control | Donors reviewed, not promoted | Pending |
| R1 artifact lifecycle | Donors preserved | Pending |
| R2 chunking | Donors preserved | Pending |
| R2 embeddings | Donors preserved | Pending |
| R2 vector/retrieval | Donors preserved | Pending |
| R2 registry | Donors preserved | Pending |

The R3 review is now complete. Its strongest contributions are deterministic manifest construction concepts, validation/reporting patterns, repeatability checks, and configurable corpus policy. Its path-based identity and coding-corpus assumptions must not enter CICS.

## The next step should be contract reconciliation, not code promotion

The design explicitly says to begin with portable identity and configuration. We should honor that order.

I recommend the following sequence:

1. Compare `CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md` with the canonical source-tree design.
2. Inspect the existing `src/cics/config/` and `src/cics/provenance/` implementations against those decisions.
3. Resolve discrepancies in the contract documents first.
4. Verify the canonical source/document schemas.
5. Finalize the manifest record and ordering contract.
6. Then promote the R3 corpus-control foundation in dependency order.

There is also a documentation correction to make: the schema/manifest contract's graph-validation status must reflect the completed general-graph and strict-tree separation in commit `87ccae7`.

## One next command

Let's start with the identity/configuration contract, which should be the authority for the first two consolidation stages.

```bash
cat docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

We have now finished reviewing the complete canonical source-tree design and R3 donor. No donor code has been promoted, and no files have been changed during this review.

## User

\# CICS Identity and Configuration Contract \
&#x20;\
Status: reconstruction/consolidation design gate   \
Prepared: 2026-08-25   \
Basis: recovered R1/R2/R3 components and the canonical source-tree design \
&#x20;\
This document resolves the first two cross-cutting contracts required before donor code may be promoted into canonical \`src/\`: \*\*portable identity\*\* and \*\*c\
onfiguration ownership\*\*. \
&#x20;\
It does not implement ingestion, chunking, embeddings, Qdrant, retrieval, registry construction, or artifact services. It defines the interfaces those recov\
ered components must obey when they are consolidated. \
&#x20;\
\## 1. Contract goals \
&#x20;\
The canonical contracts must prevent the defects found in the recovered lineages: \
&#x20;\
\- absolute filesystem paths changing document identity; \
\- independently sorted directories defining chunk/embedding/vector correspondence; \
\- machine/user paths embedded in product source; \
\- collection names, hosts, ports, model names, and runtime roots embedded in scripts; \
\- artifact metadata using paths as primary identity; \
\- registry IDs being regenerated from mutable display names; \
\- generated runtime/checkpoint state being mistaken for source configuration. \
&#x20;\
The central rule is: \
&#x20;\
\> \*\*Identity describes the logical object. Location describes where one observed copy currently exists. They are not the same thing.\*\* \
&#x20;\
\## 2. Hashing baseline \
&#x20;\
BLAKE3 remains the preferred recovered hashing primitive from R3. \
&#x20;\
Canonical code must distinguish the following concepts rather than using one hash for all purposes: \
&#x20;\
\- \*\*content hash\*\* — hash of exact bytes or a formally canonicalized record; \
\- \*\*identity value\*\* — stable identifier for a logical object; \
\- \*\*manifest hash\*\* — hash of canonical serialized manifest bytes; \
\- \*\*policy/config hash\*\* — hash of canonical processing policy, excluding machine-local deployment values and secrets; \
\- \*\*snapshot/build ID\*\* — identifier derived from the authoritative input manifest plus processing-policy identity where deterministic derivation is appropr\
iate. \
&#x20;\
A filesystem path may be stored in provenance as an observed location but must never be the sole input to a durable identity. \
&#x20;\
\## 3. Identifier representation \
&#x20;\
Canonical IDs should be serialized as opaque strings with a type prefix so values from different namespaces cannot be confused. \
&#x20;\
Recommended representation: \
&#x20;\
\`\`\`text \
src\_\<value> \
doc\_\<value> \
msg\_\<value> \
node\_\<value> \
edge\_\<value> \
chk\_\<value> \
emb\_\<value> \
art\_\<value> \
ent\_\<value> \
\`\`\` \
&#x20;\
The prefix is part of the public identifier string. The value behind the prefix may be deterministic or assigned depending on the object type below. \
&#x20;\
The exact encoded length is an implementation detail, but canonical IDs must not be shortened so aggressively that collision handling becomes a practical co\
ncern. The recovered R2 ten-hex source token is therefore not sufficient as the canonical identifier. \
&#x20;\
\## 4. Source identity \
&#x20;\
A \*\*registered source\*\* is the immutable input object supplied to CICS, such as a raw exported conversation file or another registered evidence file. \
&#x20;\
\### Canonical rule \
&#x20;\
\`source_id\` is content-addressed from the exact registered source bytes plus an explicit source-format namespace. \
&#x20;\
Conceptually: \
&#x20;\
\`\`\`text \
source_id = BLAKE3(source_format + NUL + exact_source_bytes) \
\`\`\` \
&#x20;\
Properties: \
&#x20;\
\- moving or renaming the source does not change \`source_id\`; \
\- two byte-identical copies of the same source format resolve to the same source identity; \
\- modifying any source byte produces a different identity; \
\- source format is included so equal byte strings under materially different input contracts do not silently collapse. \
&#x20;\
Observed filename, absolute path, machine, mount point, import time, and storage URI are provenance fields, not identity inputs. \
&#x20;\
\## 5. Document / conversation identity \
&#x20;\
A \*\*document\*\* is the logical unit parsed from a registered source. For ChatGPT exports this normally means a conversation. \
&#x20;\
\### Preferred rule \
&#x20;\
When the source format contains a stable native object ID, canonical \`document_id\` is derived from: \
&#x20;\
\`\`\`text \
source_format namespace + native object type + native object ID \
\`\`\` \
&#x20;\
The registered \`source_id\` remains a provenance link but is not required to be part of the document identity when the native ID is authoritative and stable.\
&#x20;This allows the same logical exported conversation to remain the same document across repeated archive exports. \
&#x20;\
\### Fallback rule \
&#x20;\
When no stable native ID exists, derive \`document_id\` from a canonical document fingerprint based on normalized logical content and stable source-local stru\
cture, not path or filename. \
&#x20;\
Fallback identity must be versioned because changes to canonicalization rules can change the resulting identifier. \
&#x20;\
\### Required provenance fields \
&#x20;\
A document record must retain at least: \
&#x20;\
\- \`document_id\`; \
\- \`source_id\`; \
\- source format/type; \
\- native source ID when available; \
\- observed title/name when available; \
\- parser/canonicalization version; \
\- source locator information sufficient to trace back into the registered source. \
&#x20;\
&#x20;\
\## 6. Message, graph-node, and graph-edge identity \
&#x20;\
CICS distinguishes a source-format graph node from the message optionally contained by that node. These are separate canonical objects with separate identit\
y namespaces. \
&#x20;\
\### A. Graph-node identity \
&#x20;\
Where the source format exposes stable native graph-node IDs, CICS preserves them through the canonical \`node_id\` namespace, scoped to the containing docume\
nt. \
&#x20;\
Conceptually: \
&#x20;\
&#x20;   node_id = BLAKE3(document_id + NUL + native_node_id) \
&#x20;\
The graph-node identity represents the source-format topology object, whether or not that node contains a message. \
&#x20;\
Graph-node identity must not be derived from message identity. A graph node may have no message, and a message is not itself the graph node. \
&#x20;\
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
&#x20;\
Graph topology is represented by a conversation-graph envelope, graph-node records, and explicit graph-edge records. Message records remain independent norm\
alized source units. \
&#x20;\
Graph-node parent/child projections and explicit graph edges must not be inferred from message parent relationships, and message relationships must not be s\
ubstituted for source graph topology. Unresolved native edge endpoints remain preserved as unresolved relationships rather than being discarded. \
&#x20;\
&#x20;\
\## 7. Chunk identity \
&#x20;\
A chunk is a derived processing object and its identity must bind both content and provenance. \
&#x20;\
Canonical \`chunk_id\` must be derived from all of the following: \
&#x20;\
\- parent \`document_id\`; \
\- ordered source-unit/message span references used to construct the chunk; \
\- exact canonical chunk content hash; \
\- chunking algorithm/version; \
\- canonical chunking-policy hash. \
&#x20;\
Conceptually: \
&#x20;\
\`\`\`text \
chunk_id = BLAKE3( \
&#x20;   document_id \
&#x20;   + ordered_source_spans \
&#x20;   + content_hash \
&#x20;   + chunker_version \
&#x20;   + chunk_policy_hash \
) \
\`\`\` \
&#x20;\
Consequences: \
&#x20;\
\- moving chunk files does not change identity; \
\- filesystem enumeration order does not change identity; \
\- changing segmentation policy intentionally creates new chunk identities; \
\- identical text copied from two different source locations does not silently collapse into one provenance object; \
\- vector-store point IDs and embedding row numbers are not chunk identity. \
&#x20;\
The canonical chunk manifest, not a directory scan, defines processing order. \
&#x20;\
\## 8. Embedding build identity \
&#x20;\
Individual vectors are addressed by canonical \`chunk_id\`; they do not need a second logical identifier merely because they occupy an array row. \
&#x20;\
An \*\*embedding build/manifest\*\* does require a durable ID. \
&#x20;\
Canonical \`embedding_build_id\` is derived from: \
&#x20;\
\- canonical chunk-manifest hash/ID; \
\- embedding model identity; \
\- model revision when available; \
\- vector dimension; \
\- canonical embedding-policy hash; \
\- implementation/contract version where it affects output semantics. \
&#x20;\
Runtime choices that do not affect semantic output, such as a temporary checkpoint path or log path, must not enter the build identity. \
&#x20;\
Each embedding-manifest row must explicitly contain its \`chunk_id\` and embedding row index. The row index is an operational locator only. \
&#x20;\
&#x20;\
\## 9. Vector payload identity \
&#x20;\
Qdrant or another vector store may use implementation-specific point IDs, but canonical identity resides in the payload. \
&#x20;\
Every canonical vector payload must include at minimum: \
&#x20;\
\- \`chunk_id\`; \
\- \`document_id\`; \
\- chunk-manifest/build reference; \
\- embedding-build reference; \
\- source/provenance reference sufficient for retrieval reconstruction; \
\- text or an immutable text/content reference according to the final payload schema. \
&#x20;\
Absolute local \`chunk_path\` must not be required to resolve a result. \
&#x20;\
The recovered R2 integer row-index/string-\`chunk_id\` mismatch is therefore eliminated structurally: retrieval consumes canonical \`chunk_id\`, never an inferr\
ed filesystem index. \
&#x20;\
&#x20;\
&#x20;\
&#x20;\
\## 10. Artifact identity \
&#x20;\
Artifacts differ from derived corpus objects because their lifecycle state may change while they remain the same governed artifact. \
&#x20;\
Canonical \`artifact_id\` must therefore be an explicitly assigned opaque identifier created when the artifact first enters governed staging. It must remain u\
nchanged through: \
&#x20;\
\`\`\`text \
STAGED -> APPROVED -> COMMITTED \
&#x20;      -> REJECTED \
\`\`\` \
&#x20;\
Artifact content has a separate BLAKE3 content hash. If artifact content changes after creation, the metadata/audit contract must record that change explici\
tly rather than silently changing artifact identity. \
&#x20;\
Paths, staging roots, committed roots, filenames, status, timestamps, and approval metadata are attributes/provenance, not artifact identity. \
&#x20;\
\## 11. Entity / project identity \
&#x20;\
Registry entities require stable IDs that survive display-name and alias changes. \
&#x20;\
Canonical \`entity_id\` must be explicitly declared by the authoritative registry/policy and treated as immutable after assignment. It must \*\*not\*\* be regener\
ated automatically from the current canonical display name. \
&#x20;\
A human-readable stable key is acceptable when explicitly governed, for example: \
&#x20;\
\`\`\`text \
ent_project_cics \
\`\`\` \
&#x20;\
Changing the display name or adding aliases must not change the entity ID. \
&#x20;\
Regex/RAG inference may propose relationships or candidate entities in later work, but it may not allocate authoritative entity identity by itself. \
&#x20;\
\## 12. Identity relationships \
&#x20;\
The minimum identity chain for the recovered RAG lineage is: \
&#x20;\
\`\`\`text \
source_id \
&#x20;  -> document_id \
&#x20;     -> message IDs and graph-node IDs \
&#x20;        -> graph-edge relationships (where present) \
&#x20;        -> chunk_id \
&#x20;           -> embedding manifest row \
&#x20;              -> vector payload \
\`\`\` \
&#x20;\
The relationship is explicit in records/manifests. It must never be reconstructed indirectly from matching filenames or independently sorted directory listi\
ngs. \
&#x20;\
Artifacts and registry entities have separate identity namespaces but may reference any of the evidence IDs above. \
&#x20;\
\## 13. Configuration ownership \
&#x20;\
Canonical configuration is divided into two classes because the recovered systems mixed machine placement with processing semantics. \
&#x20;\
\### A. Deployment configuration \
&#x20;\
Describes where and how this installation runs: \
&#x20;\
\- filesystem/runtime roots; \
\- Qdrant host/port/collection; \
\- runtime/checkpoint/log directories; \
\- model cache/device preferences; \
\- machine-specific external source locations; \
\- service endpoints. \
&#x20;\
Deployment configuration may differ between machines without changing logical corpus/document/chunk identity. \
&#x20;\
\### B. Processing policy \
&#x20;\
Describes choices that materially affect generated data: \
&#x20;\
\- source/parser format versions; \
\- chunk sizes/overlap/segmentation rules; \
\- supported corpus taxonomy and authority policy; \
\- embedding model/revision and normalization settings; \
\- vector dimension and distance metric where required for compatibility; \
\- canonical serialization/version rules; \
\- schema versions; \
\- registry policy versions. \
&#x20;\
Processing policy is hashable and versioned. Policy values that affect generated output must participate in the appropriate build/derived-object identity. \
&#x20;\
\## 14. Canonical configuration file \
&#x20;\
The repository should contain only safe example configuration, initially represented by: \
&#x20;\
\`\`\`text \
config/examples/cics.example.toml \
\`\`\` \
&#x20;\
A real deployment may use an external TOML configuration file outside Git. \
&#x20;\
The example file is documentation and a validated configuration example, not machine authority. \
&#x20;\
Suggested top-level sections: \
&#x20;\
\`\`\`toml \
[paths] \
&#x20;\
[artifacts] \
&#x20;\
[corpus] \
&#x20;\
[chunking] \
&#x20;\
[embeddings] \
&#x20;\
[vector_store] \
&#x20;\
[registry] \
&#x20;\
[runtime] \
\`\`\` \
&#x20;\
Exact fields are finalized when the corresponding schemas/contracts are consolidated. The configuration loader should reject unknown keys rather than silent\
ly ignoring misspellings in authoritative configuration. \
&#x20;\
\## 15. Configuration precedence \
&#x20;\
The canonical precedence order is: \
&#x20;\
1\. explicit command/API argument for the current operation; \
2\. environment variable where that setting is intentionally environment-overridable; \
3\. selected deployment configuration file; \
4\. safe documented default, only when the value is genuinely portable and non-authoritative. \
&#x20;\
There must be no hidden fallback to \`/home/deck\`, \`/home/kimberly\`, \`\~/cics\`, \`D:\\...\`, or another historical location. \
&#x20;\
A required path/service setting without a valid value must fail clearly instead of guessing. \
&#x20;\
\## 16. Path resolution \
&#x20;\
Paths may be supplied as absolute or explicitly documented relative values. \
&#x20;\
Relative paths are resolved against a defined configuration base, not the caller's accidental current working directory. After resolution, runtime code may \
use absolute paths internally for filesystem access. \
&#x20;\
Resolved absolute paths remain deployment observations only and do not enter portable IDs unless a future contract explicitly identifies a path itself as th\
e governed object. \
&#x20;\
Before mutation, modules must validate that configured writable paths are within the appropriate configured root and that source/read-only roots are not acc\
identally treated as output roots. \
&#x20;\
\## 17. Secrets and private endpoints \
&#x20;\
Secrets are never stored in repository configuration or hashed into public policy IDs. \
&#x20;\
API keys, tunnel tokens, credentials, and other secrets must come from protected environment/secret mechanisms available at deployment time. \
&#x20;\
Configuration may contain non-secret service coordinates when appropriate, but example configuration must use non-sensitive placeholders or loopback example\
s. \
&#x20;\
\## 18. Configuration hashing \
&#x20;\
Do not hash one giant resolved runtime configuration and call it the processing identity. \
&#x20;\
Instead, each reproducibility-sensitive subsystem receives a canonical policy projection containing only fields that affect its output semantics. \
&#x20;\
Examples: \
&#x20;\
\- \`chunk_policy_hash\` excludes source/output filesystem roots but includes segmentation parameters and algorithm version; \
\- \`embedding_policy_hash\` excludes checkpoint/log paths but includes model/revision/normalization settings; \
\- corpus-manifest policy includes schema/taxonomy/serialization rules but excludes the machine mount point; \
\- vector deployment host/port do not alter \`chunk_id\` or embedding build identity. \
&#x20;\
Policy projections must use canonical serialization before hashing. \
&#x20;\
\## 19. Runtime/generated state \
&#x20;\
The following are not configuration authority and must remain outside canonical source: \
&#x20;\
\- embedding checkpoint JSON; \
\- \`.npy\` embedding matrices; \
\- generated chunk files/records; \
\- Qdrant database state; \
\- audit output from real runs; \
\- logs; \
\- temporary manifests created during incomplete builds; \
\- caches and virtual environments. \
&#x20;\
Where such state needs durable provenance, it references canonical IDs/hashes defined by this contract. \
&#x20;\
\## 20. Donor disposition consequences \
&#x20;\
This contract resolves how key recovered components must be adapted: \
&#x20;\
\### R3 \`hashing.py\` \
&#x20;\
Retain BLAKE3 content/config/manifest hashing concepts. Reject path-derived \`doc_id\` as canonical identity. Path normalization remains a filesystem utility,\
&#x20;not the identity algorithm. \
&#x20;\
\### R3 \`manifest_builder.py\` \
&#x20;\
Manifest rows will use portable IDs and canonical record ordering rather than normalized absolute path as identity/order authority. \
&#x20;\
\### R2 \`chunk_chat_corpus.py\` \
&#x20;\
Its relative-path ten-hex source token is historical traceability only. Canonical chunk IDs come from registered source/document/span/content/policy identit\
y. \
&#x20;\
\### R2 \`create_embeddings.py\` \
&#x20;\
The generator must consume an authoritative chunk manifest and produce an embedding manifest. Sorted filesystem enumeration is not the row contract. \
&#x20;\
\### R2 Qdrant loader/query \
&#x20;\
Both must consume the same vector-payload contract and canonical \`chunk_id\`; neither may remap results by re-sorting local chunk files. \
&#x20;\
\### R1 artifact lifecycle \
&#x20;\
Artifact paths become configured bounded locations; \`artifact_id\` is independent of staging/committed path. Content hash and audit events are separate metad\
ata. \
&#x20;\
\### R2 registry builder \
&#x20;\
Entity IDs become explicitly governed immutable registry keys rather than display-name slugs generated at runtime. \
&#x20;\
\## 21. Decisions intentionally deferred \
&#x20;\
This contract does \*\*not\*\* yet decide: \
&#x20;\
\- exact JSON Schema fields for chunk, artifact, entity, vector, or corpus records; \
\- the final ChatGPT JSON parser or importer implementation; \
\- exact message-span representation for every supported source format; \
\- whether generated chunks are stored as JSONL only, files plus manifest, or another representation; \
\- exact embedding-manifest file format; \
\- Qdrant collection migration procedure; \
\- artifact audit-event schema; \
\- registry authority-file format. \
&#x20;\
Those decisions belong to the next schema/manifest consolidation gate. \
&#x20;\
\## 22. Acceptance gate \
&#x20;\
Portable identity and configuration are considered consolidated when subsequent canonical schemas and component promotions obey all of the following: \
&#x20;\
\- no durable ID is based solely on an absolute machine path; \
\- source/document/chunk identity survives path moves; \
\- content hashes are distinct from logical identity where lifecycle semantics require it; \
\- manifests explicitly carry IDs rather than requiring filename inference; \
\- embedding rows explicitly bind to \`chunk_id\`; \
\- vector retrieval resolves by payload identity rather than filesystem order; \
\- artifact identity survives state/path transitions; \
\- entity identity survives alias/display-name changes; \
\- machine paths/services are configuration, not source constants; \
\- processing-policy hashes exclude machine-local placement values; \
\- secrets and mutable runtime state remain outside canonical Git source. \
&#x20;\
With this document committed, the next consolidation step is the \*\*schema and manifest contract\*\*. Canonical \`src/\` remains gated until those cross-module s\
chemas are resolved.(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The identity/configuration contract is substantially complete at the design level. It establishes the correct separation between durable identity, content integrity, processing policy, and machine deployment.

However, there is a critical distinction between **a documented contract and a verified implementation**. We should not mark these gates complete merely because the design is explicit.

## 1. Contract reconciliation

The existing provenance implementation already has several important pieces:

| Requirement | Existing implementation | Assessment |
|---|---|---|
| Source identity | `source_id()` | Implements content-addressed source identity. |
| Native document identity | `document_id_from_native()` | Matches the native-ID rule. |
| Fallback document identity | `document_id_from_fingerprint()` | Supports versioned canonical fingerprints. |
| Graph-node identity | `node_id()` | Document-scoped identity. |
| Edge identity | `edge_id()` | Preserves relationship and endpoint evidence. |
| Message identity | `message_id()` | Document-scoped deterministic identity. |
| Chunk identity | `chunk_id()` | Exists; must be checked against the full policy/span contract. |
| Embedding build identity | `embedding_build_id()` | Exists; must be checked against model and manifest requirements. |
| Artifact identity | `new_artifact_id()` | Explicitly assigned identity. |
| Entity identity | ID validation exists | Governed immutable assignment remains a registry responsibility. |

The BLAKE3 and canonical JSON utilities also already exist. There is no justification for importing R3's duplicate hashing module.

## 2. Two issues to resolve

**First: configuration and provenance are not yet demonstrated to be fully integrated.**

The contract specifies policy projections, environment precedence, configuration-relative path resolution, bounded writable roots, and exclusion of deployment values from processing hashes. The existence of `config/loader.py` and `config/models.py` does not prove all of those behaviors.

**Second: the schema/manifest contract is the next formal design gate.**

The identity/configuration contract explicitly defers exact record schemas and manifest formats to that gate. We should not promote R3's manifest builder before resolving those details.

## 3. Next inspection: configuration implementation

Let's verify the actual configuration layer before deciding whether its contract needs revision.

Run:

```bash
sed -n '1,280p' src/cics/config/loader.py
```

We'll inspect `models.py` immediately afterward, then compare both implementations against sections 13–18 of the contract.

**No edits yet.** The objective is to identify exactly which requirements are already implemented, which are only documented, and which need a contract decision. Once that is established, we can move to the schema and manifest consolidation gate without duplicating existing functionality.

## User

from \_\_future\_\_ import annotations \
&#x20;\
import os \
import tomllib \
from pathlib import Path \
from typing import Any, Mapping \
&#x20;\
from .models import ( \
&#x20;   ArtifactsConfig, \
&#x20;   ChunkingConfig, \
&#x20;   CICSConfig, \
&#x20;   CorpusConfig, \
&#x20;   EmbeddingsConfig, \
&#x20;   PathsConfig, \
&#x20;   RegistryConfig, \
&#x20;   RuntimeConfig, \
&#x20;   VectorStoreConfig, \
) \
&#x20;\
&#x20;\
class ConfigError(ValueError): \
&#x20;   """Raised when deployment configuration violates the canonical contract.""" \
&#x20;\
&#x20;\
\_TOP_LEVEL_KEYS = { \
&#x20;   "paths", \
&#x20;   "artifacts", \
&#x20;   "corpus", \
&#x20;   "chunking", \
&#x20;   "embeddings", \
&#x20;   "vector_store", \
&#x20;   "registry", \
&#x20;   "runtime", \
} \
&#x20;\
\_SECTION_KEYS = { \
&#x20;   "paths": {"data_root", "runtime_root"}, \
&#x20;   "artifacts": {"staging_root", "committed_root"}, \
&#x20;   "corpus": {"manifests_root"}, \
&#x20;   "chunking": {"chunker_id", "chunker_version"}, \
&#x20;   "embeddings": { \
&#x20;       "model_id", \
&#x20;       "model_revision", \
&#x20;       "vector_dimension", \
&#x20;       "vector_dtype", \
&#x20;       "device", \
&#x20;       "normalize", \
&#x20;   }, \
&#x20;   "vector_store": { \
&#x20;       "provider", \
&#x20;       "host", \
&#x20;       "port", \
&#x20;       "collection_logical_name", \
&#x20;       "distance_metric", \
&#x20;   }, \
&#x20;   "registry": {"policy_path"}, \
&#x20;   "runtime": {"checkpoint_root", "log_root"}, \
} \
&#x20;\
&#x20;\
def \_reject_unknown_keys(data: Mapping[str, Any], allowed: set[str], where: str) -> None: \
&#x20;   unknown = sorted(set(data) - allowed) \
&#x20;   if unknown: \
&#x20;       raise ConfigError(f"Unknown configuration keys in {where}: {unknown}") \
&#x20;\
&#x20;\
def \_require_section(data: Mapping[str, Any], section: str) -> Mapping[str, Any]\: \
&#x20;   value = data.get(section) \
&#x20;   if not isinstance(value, Mapping): \
&#x20;       raise ConfigError(f"Missing or invalid [{section}] configuration section") \
&#x20;   \_reject_unknown_keys(value, \_SECTION_KEYS[section], f"[{section}]") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_str(section: Mapping[str, Any], key: str, where: str) -> str: \
&#x20;   value = section.get(key) \
&#x20;   if not isinstance(value, str) or not value.strip(): \
&#x20;       raise ConfigError(f"{where}.{key} must be a non-empty string") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_optional_str(section: Mapping[str, Any], key: str, where: str) -> str | None: \
&#x20;   value = section.get(key) \
&#x20;   if value is None: \
&#x20;       return None \
&#x20;   if not isinstance(value, str) or not value.strip(): \
&#x20;       raise ConfigError(f"{where}.{key} must be null/omitted or a non-empty string") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_int(section: Mapping[str, Any], key: str, where: str, \*, minimum: int = 0) -> int: \
&#x20;   value = section.get(key) \
&#x20;   if isinstance(value, bool) or not isinstance(value, int) or value < minimum: \
&#x20;       raise ConfigError(f"{where}.{key} must be an integer >= {minimum}") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_bool(section: Mapping[str, Any], key: str, where: str) -> bool: \
&#x20;   value = section.get(key) \
&#x20;   if not isinstance(value, bool): \
&#x20;       raise ConfigError(f"{where}.{key} must be a boolean") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_resolve_path(raw: str, base_dir: Path) -> Path: \
&#x20;   path = Path(raw).expanduser() \
&#x20;   if not path.is_absolute(): \
&#x20;       path = base_dir / path \
&#x20;   return path.resolve() \
&#x20;\
&#x20;\
def \_path(section: Mapping[str, Any], key: str, where: str, base_dir: Path) -> Path: \
&#x20;   return \_resolve_path(\_require_str(section, key, where), base_dir) \
&#x20;\
&#x20;\
def load_config(path: str | Path | None = None) -> CICSConfig: \
&#x20;   """Load strict TOML deployment configuration. \
&#x20;\
&#x20;   If \*path\* is omitted, \`\`CICS_CONFIG\`\` selects the deployment file. There is \
&#x20;   intentionally no fallback to a historical \`\`\~/cics\`\` or machine-specific \
&#x20;   directory. \
&#x20;   """ \
&#x20;\
&#x20;   selected = Path(path).expanduser() if path is not None else None \
&#x20;   if selected is None: \
&#x20;       env_value = os.environ.get("CICS_CONFIG") \
&#x20;       if not env_value: \
&#x20;           raise ConfigError("No configuration path supplied and CICS_CONFIG is unset") \
&#x20;       selected = Path(env_value).expanduser() \
&#x20;\
&#x20;   selected = selected.resolve() \
&#x20;   if not selected.is_file(): \
&#x20;       raise ConfigError(f"Configuration file not found: {selected}") \
&#x20;\
&#x20;   try: \
&#x20;       with selected.open("rb") as handle: \
&#x20;           raw = tomllib.load(handle) \
&#x20;   except tomllib.TOMLDecodeError as exc: \
&#x20;       raise ConfigError(f"Invalid TOML in {selected}: {exc}") from exc \
&#x20;\
&#x20;   if not isinstance(raw, Mapping): \
&#x20;       raise ConfigError("Configuration root must be a TOML table") \
&#x20;\
&#x20;   \_reject_unknown_keys(raw, \_TOP_LEVEL_KEYS, "root") \
&#x20;   missing_sections = sorted(\_TOP_LEVEL_KEYS - set(raw)) \
&#x20;   if missing_sections: \
&#x20;       raise ConfigError(f"Missing required configuration sections: {missing_sections}") \
&#x20;\
&#x20;   base_dir = selected.parent \
&#x20;\
&#x20;   paths = \_require_section(raw, "paths") \
&#x20;   artifacts = \_require_section(raw, "artifacts") \
&#x20;   corpus = \_require_section(raw, "corpus") \
&#x20;   chunking = \_require_section(raw, "chunking") \
&#x20;   embeddings = \_require_section(raw, "embeddings") \
&#x20;   vector_store = \_require_section(raw, "vector_store") \
&#x20;   registry = \_require_section(raw, "registry") \
&#x20;   runtime = \_require_section(raw, "runtime") \
&#x20;\
&#x20;   return CICSConfig( \
&#x20;       paths=PathsConfig( \
&#x20;           data_root=\_path(paths, "data_root", "paths", base_dir), \
&#x20;           runtime_root=\_path(paths, "runtime_root", "paths", base_dir), \
&#x20;       ), \
&#x20;       artifacts=ArtifactsConfig( \
&#x20;           staging_root=\_path(artifacts, "staging_root", "artifacts", base_dir), \
&#x20;           committed_root=\_path(artifacts, "committed_root", "artifacts", base_dir), \
&#x20;       ), \
&#x20;       corpus=CorpusConfig( \
&#x20;           manifests_root=\_path(corpus, "manifests_root", "corpus", base_dir), \
&#x20;       ), \
&#x20;       chunking=ChunkingConfig( \
&#x20;           chunker_id=\_require_str(chunking, "chunker_id", "chunking"), \
&#x20;           chunker_version=\_require_str(chunking, "chunker_version", "chunking"), \
&#x20;       ), \
&#x20;       embeddings=EmbeddingsConfig( \
&#x20;           model_id=\_require_str(embeddings, "model_id", "embeddings"), \
&#x20;           model_revision=\_optional_str(embeddings, "model_revision", "embeddings"), \
&#x20;           vector_dimension=\_require_int(embeddings, "vector_dimension", "embeddings", minimum=1), \
&#x20;           vector_dtype=\_require_str(embeddings, "vector_dtype", "embeddings"), \
&#x20;           device=\_require_str(embeddings, "device", "embeddings"), \
&#x20;           normalize=\_require_bool(embeddings, "normalize", "embeddings"), \
&#x20;       ), \
&#x20;       vector_store=VectorStoreConfig( \
&#x20;           provider=\_require_str(vector_store, "provider", "vector_store"), \
&#x20;           host=\_require_str(vector_store, "host", "vector_store"), \
&#x20;           port=\_require_int(vector_store, "port", "vector_store", minimum=1), \
&#x20;           collection_logical_name=\_require_str( \
&#x20;               vector_store, "collection_logical_name", "vector_store" \
&#x20;           ), \
&#x20;           distance_metric=\_require_str(vector_store, "distance_metric", "vector_store"), \
&#x20;       ), \
&#x20;       registry=RegistryConfig( \
&#x20;           policy_path=\_path(registry, "policy_path", "registry", base_dir), \
&#x20;       ), \
&#x20;       runtime=RuntimeConfig( \
&#x20;           checkpoint_root=\_path(runtime, "checkpoint_root", "runtime", base_dir), \
&#x20;           log_root=\_path(runtime, "log_root", "runtime", base_dir), \
&#x20;       ), \
&#x20;   ) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The loader implements several important parts of the configuration contract correctly. It is not just a placeholder.

## What `loader.py` already satisfies

- **Strict TOML parsing:** malformed TOML raises `ConfigError`.
- **Unknown-key rejection:** both top-level and section-level keys are checked.
- **No historical path fallback:** configuration must be explicitly supplied or selected through `CICS_CONFIG`.
- **Configuration-relative paths:** relative paths resolve against the selected TOML file's parent, not the caller's working directory.
- **Deployment path resolution:** filesystem paths are expanded and resolved before being passed into the configuration models.
- **Type validation:** strings, integers, and booleans are checked; booleans are explicitly excluded from integer fields.
- **Separation of configuration sections:** paths, artifacts, corpus, chunking, embeddings, vector store, registry, and runtime have distinct sections.

These are substantive implementations of contract sections 14–16.

## What remains unproven or incomplete

| Contract requirement | Finding |
|---|---|
| Configuration precedence | Explicit argument and `CICS_CONFIG` are implemented. Other environment overrides are not shown. |
| Safe defaults | No implicit configuration-file fallback, which is appropriate. |
| Deployment vs. processing policy | Sections are separated, but policy projections are not implemented here. |
| Configuration hashing | Not implemented in this loader. |
| Writable-root boundaries | No containment checks are visible. |
| Read-only source roots | No source-root ownership or mutation protection is visible. |
| Secret handling | No secret values are visible in this loader, but deployment handling still needs review. |
| Example configuration | Not established by this file. |

One subtle point: `Path.resolve()` resolves filesystem paths; it does not establish that a writable directory is safely contained inside an authorized root. That requires a separate validation layer before mutation.

**Current conclusion:** the loader is a viable canonical foundation. I see no reason to replace it or import R3 configuration-loading code. We should verify the models before deciding whether the configuration contract needs amendments.

## Next inspection

Run:

```bash
sed -n '1,320p' src/cics/config/models.py
```

That will let us check whether the models enforce the same boundaries as the loader, particularly required fields, policy/deployment separation, and validation constraints.

## User

from \_\_future\_\_ import annotations \
&#x20;\
from dataclasses import dataclass \
from pathlib import Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class PathsConfig: \
&#x20;   data_root: Path \
&#x20;   runtime_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class ArtifactsConfig: \
&#x20;   staging_root: Path \
&#x20;   committed_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class CorpusConfig: \
&#x20;   manifests_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class ChunkingConfig: \
&#x20;   chunker_id: str \
&#x20;   chunker_version: str \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class EmbeddingsConfig: \
&#x20;   model_id: str \
&#x20;   model_revision: str | None \
&#x20;   vector_dimension: int \
&#x20;   vector_dtype: str \
&#x20;   device: str \
&#x20;   normalize: bool \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class VectorStoreConfig: \
&#x20;   provider: str \
&#x20;   host: str \
&#x20;   port: int \
&#x20;   collection_logical_name: str \
&#x20;   distance_metric: str \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class RegistryConfig: \
&#x20;   policy_path: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class RuntimeConfig: \
&#x20;   checkpoint_root: Path \
&#x20;   log_root: Path \
&#x20;\
&#x20;\
@dataclass(frozen=True) \
class CICSConfig: \
&#x20;   paths: PathsConfig \
&#x20;   artifacts: ArtifactsConfig \
&#x20;   corpus: CorpusConfig \
&#x20;   chunking: ChunkingConfig \
&#x20;   embeddings: EmbeddingsConfig \
&#x20;   vector_store: VectorStoreConfig \
&#x20;   registry: RegistryConfig \
&#x20;   runtime: RuntimeConfig \
&#x20;\
&#x20;   def processing_policy_projection(self) -> dict[str, object]\: \
&#x20;       """Return only output-semantic settings suitable for canonical hashing. \
&#x20;\
&#x20;       Deployment paths, hosts, ports, device selection, checkpoints, and logs \
&#x20;       are deliberately excluded. \
&#x20;       """ \
&#x20;\
&#x20;       return { \
&#x20;           "chunking": { \
&#x20;               "chunker_id": self.chunking.chunker_id, \
&#x20;               "chunker_version": self.chunking.chunker_version, \
&#x20;           }, \
&#x20;           "embeddings": { \
&#x20;               "model_id": self.embeddings.model_id, \
&#x20;               "model_revision": self.embeddings.model_revision, \
&#x20;               "vector_dimension": self.embeddings.vector_dimension, \
&#x20;               "vector_dtype": self.embeddings.vector_dtype, \
&#x20;               "normalize": self.embeddings.normalize, \
&#x20;           }, \
&#x20;           "vector_store": { \
&#x20;               "distance_metric": self.vector_store.distance_metric, \
&#x20;           }, \
&#x20;       } \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The models confirm that the configuration layer is further along than the loader alone suggested. It already has an explicit processing-policy projection.

## 1. What the models establish

- All configuration dataclasses are `frozen=True`, preventing ordinary field reassignment after construction.
- Deployment paths, runtime locations, and service coordinates have distinct model fields.
- Chunking and embedding settings are represented independently.
- `processing_policy_projection()` deliberately excludes machine-specific paths, vector-store host/port, device selection, checkpoint paths, and log paths.
- Output-relevant settings such as chunker version, model identity, vector dimension, normalization, and distance metric are included.

This is consistent with the identity/configuration contract's central separation.

## 2. Remaining contract gaps

There are several details worth resolving before declaring configuration consolidated.

| Issue | Why it matters |
|---|---|
| One combined policy projection | The contract calls for subsystem-specific projections and hashes. Chunking, embeddings, corpus, and vector compatibility should not share one undifferentiated policy identity. |
| Corpus policy absent | Taxonomy, parser/canonicalization versions, schema versions, and manifest serialization rules are not represented. |
| Registry policy absent | `policy_path` is deployment configuration, but the contents and version of the authoritative registry policy must have a reproducible identity. |
| Validation boundaries | Frozen dataclasses do not validate values themselves. The loader performs some validation, but semantic constraints such as supported distance metrics and dtype values are not shown. |
| Root ownership | No model-level relationship establishes which roots are writable, read-only, or contained within another configured root. |

One important distinction: excluding `registry.policy_path` from a processing hash is correct. Excluding the *registry policy's contents and version* from the appropriate registry build identity would not be.

## 3. Updated assessment

<badge color="success">Foundation exists</badge> Configuration loading and immutable configuration models are already present.

<badge color="warning">Contract consolidation pending</badge> The policy projection needs to be decomposed and expanded as the corpus and registry contracts are finalized.

I would not rewrite either file now. The correct approach is to preserve the existing foundation and make targeted changes when the policy contracts are settled.

## Next inspection: configuration tests

Let's establish which of these behaviors are already covered by tests before recording any gaps as implementation work.

Run:

```bash
rg -n "load_config|processing_policy_projection|ConfigError|unknown configuration|CICS_CONFIG" tests
```

That will help distinguish missing implementation from missing test coverage.

## User

tests/unit/test_config.py \
5:from cics.config import **ConfigError**, **load_config** \
51:    config = **load_config**(config_path) \
61:    with pytest.raises(**ConfigError**): \
62:        **load_config**(config_path) \
66:    monkeypatch.delenv("**CICS_CONFIG**", raising=False) \
67:    with pytest.raises(**ConfigError**): \
68:        **load_config**(None) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;

## Assistant

The search found `tests/unit/test_config.py` and only three matching test areas:

- Successful configuration loading.
- Configuration failure handling.
- Failure when `CICS_CONFIG` is unset and no explicit path is supplied.

It did not find tests explicitly referencing `processing_policy_projection()` or unknown-key rejection. That does not prove those behaviors are untested; they may be covered indirectly.

**Next command:** inspect the complete test file.

```bash
cat tests/unit/test_config.py
```

I want to establish the actual coverage before identifying required test additions. We should not mistake a missing search match for a missing test.

## User

from pathlib import Path \
&#x20;\
import pytest \
&#x20;\
from cics.config import ConfigError, load_config \
&#x20;\
&#x20;\
VALID_CONFIG = """ \
[paths] \
data_root = "data" \
runtime_root = "runtime" \
&#x20;\
[artifacts] \
staging_root = "runtime/artifacts/staging" \
committed_root = "runtime/artifacts/committed" \
&#x20;\
[corpus] \
manifests_root = "runtime/manifests" \
&#x20;\
[chunking] \
chunker_id = "cics.chat_chunker" \
chunker_version = "1" \
&#x20;\
[embeddings] \
model_id = "nomic-ai/nomic-embed-text-v1.5" \
vector_dimension = 768 \
vector_dtype = "float32" \
device = "cpu" \
normalize = false \
&#x20;\
[vector_store] \
provider = "qdrant" \
host = "127.0.0.1" \
port = 6333 \
collection_logical_name = "chat_rag" \
distance_metric = "cosine" \
&#x20;\
[registry] \
policy_path = "config/registry_policy.json" \
&#x20;\
[runtime] \
checkpoint_root = "runtime/checkpoints" \
log_root = "runtime/logs" \
""" \
&#x20;\
&#x20;\
def test_relative_paths_resolve_against_config_file(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;\
&#x20;   config = load_config(config_path) \
&#x20;\
&#x20;   assert config.paths.data_root == (tmp_path / "data").resolve() \
&#x20;   assert config.runtime.log_root == (tmp_path / "runtime/logs").resolve() \
&#x20;\
&#x20;\
def test_unknown_keys_fail_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG + "\n[paths.extra]\nfoo = 'bar'\n", encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(config_path) \
&#x20;\
&#x20;\
def test_no_hidden_default_configuration(monkeypatch: pytest.MonkeyPatch) -> None: \
&#x20;   monkeypatch.delenv("CICS_CONFIG", raising=False) \
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(None) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The test file confirms three tests, all useful, but coverage is still narrow.

## Configuration test coverage

| Behavior | Tested? |
|---|---|
| Relative paths resolve against configuration location | Yes |
| Unknown nested configuration keys rejected | Yes |
| No hidden default configuration | Yes |
| Explicit configuration loading | Yes, through the relative-path test |
| Environment-based `CICS_CONFIG` selection | No |
| Missing required sections or fields | No |
| Invalid field types and values | No |
| Unknown top-level keys | Not explicitly |
| Processing-policy projection | No |
| Deployment changes excluded from policy identity | No |
| Processing changes alter policy identity | No |
| Writable-root containment | No |

## Important architectural finding

The existing implementation is a sound foundation, but the tests do not yet establish the full configuration contract.

I would record these as the next test requirements:

1. Verify `CICS_CONFIG` successfully selects a configuration file.
2. Verify missing sections and required fields fail closed.
3. Verify invalid types, including booleans supplied as integers, fail.
4. Verify policy projection excludes deployment-only settings.
5. Verify policy-relevant changes alter the canonical policy hash.
6. Verify configured writable paths cannot escape their authorized roots.

One correction to my earlier assessment: `processing_policy_projection()` is already implemented. The missing part is its verification and the eventual subsystem-specific policy projections—not the existence of a policy projection.

## Next step: inspect the schema/manifest contract

Configuration has enough design and implementation evidence for us to move to the next formal gate. We should now reconcile its decisions with the actual schema contracts before changing code.

Run:

```bash id="p8q6nw"
sed -n '1,240p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

We'll work through the existing contract rather than create a competing one.
