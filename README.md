# CICS — Chat Intelligence & Continuity System

**Preserving intellectual and operational continuity across human–AI collaboration.**

CICS is a local-first, human-governed intelligence and continuity system designed to address the fragmentation of knowledge, context, decisions, and ongoing work across AI conversations, models, machines, and projects.

Long-running human–AI collaboration generates substantial intellectual and technical knowledge. Requirements evolve, architectures are developed, decisions are revised, implementations are attempted, problems are investigated, and evidence accumulates. Yet conversational AI environments do not inherently preserve the complete continuity of that work.

CICS is intended to transform fragmented conversational history into a durable, retrievable, provenance-backed foundation for continuing intellectual and technical work. Its purpose is not merely to recover what was said, but to help establish what was decided, why, by whom, what evidence supported it, whether it remains valid, and what is necessary to continue the work accurately.

CICS uses reusable retrieval infrastructure provided by the separate [Retrieval Augmented Generation System (RAGS)](https://github.com/blainesmith33/retrieval_augmented_generation_system). Retrieval is a foundational capability, not the complete purpose of CICS.

**Development status.** Phase 32D examined all 56,758 preserved Codex source records and produced 6,455 historical artifact candidates and 12,982 reconciliation findings. Read-only checks verified content or Git object identity for 118 candidates. Replay from frozen evidence reproduced all 14 deterministic artifacts byte for byte. Project ownership and decisions about recovery remain open. CICS also has governed project attribution, deterministic chunking, bounded retrieval, and an experimental two-worker semantic inference pilot. [Verified checkpoint and bundle identities](PROJECT_STATUS.md#phase-32d-governed-historical-artifact-reconciliation)

## Collaborative research proposal

A proposed three-party investigation of authority and knowledge continuity across interrupted AI execution is documented in [the research directory](docs/research/authority_knowledge_continuity/README.md). CICS, Open Workbench and ArquivoNulo Global retain independent research responsibilities. Version 0.1.0 is awaiting collaborative review; no joint experiment has been approved or executed.

## The human–AI continuity problem

Long-running technical work becomes fragmented across conversations, handoffs, repositories, machines and changing model context. The human repeatedly has to reconstruct context that is unavailable to the receiving AI. Important decisions can be buried; earlier proposals can be mistaken for current decisions; project names and boundaries can be conflated; and generated code or instructions can be reported as completed work without evidence.

Search alone cannot establish the significance, authority or current validity of a retrieved statement. A summary can help transfer context, but may omit the correction that invalidates an earlier conclusion. A highly ranked passage can be relevant without containing enough evidence to answer a question.

CICS addresses these distinctions by preserving source evidence and its relationships rather than treating history as an undifferentiated collection of text.

## What CICS is — and is not

| Capability | Generic retrieval or memory alone | Intended CICS |
|---|---|---|
| Recover relevant historical information | Core retrieval capability | Foundational capability |
| Preserve source provenance and conversation relationships | Depends on implementation | Required |
| Distinguish proposals, decisions and verified work | Not inherent | Required |
| Track corrections, reversals and unresolved commitments | Not inherent | Continuity objective |
| Establish authoritative project identity | Not inherent | Governed registry objective |
| Reconstruct context for continuing work | May supply relevant passages or summaries | Primary objective |
| Review and promote derived artifacts | Not inherent | Human-governed lifecycle objective |

CICS is not a generic RAG engine, a replacement for engineering source repositories, an autonomous authority over project state, or a claim that all historical conversation content is true. These distinctions describe design intent, not a feature-completion checklist.

## A practical continuity use case

A real manual workflow motivating this architecture is the transfer of technical context between two project conversations: development and validation occur in one conversation; a second conversation needs to understand the project; the human requests a deep reconstruction of the earlier work; repository documentation is updated; and relevant context is transferred into the receiving conversation.

The intended CICS workflow would make this process more systematic:

1. Preserve the original conversation evidence and its provenance.
2. Retrieve evidence relevant to the receiving task.
3. Evaluate project identity, chronology, decisions, contradictions and authority.
4. Assemble a reviewable continuity package with source references, verified state, uncertainty and outstanding work.
5. Supply the relevant context to the receiving AI, retaining human review and decision authority.

This is a motivating use case, not a demonstration of an implemented automated handoff.

## Conceptual architecture

```mermaid
flowchart TD
    H["Human authority: direction, decisions, approval"] --> C
    subgraph CICS["CICS — intelligence and continuity"]
        C["Conversation interpretation"] --> I["Decisions, claims, chronology and contradictions"]
        I --> P["Project identity and continuity reconstruction"]
        P --> A["Reviewable artifacts and context handoffs"]
    end
    C <--> R["RAGS — shared retrieval infrastructure"]
    R <--> CH["Chat RAG — conversation evidence"]
    R <--> E["Engineering RAG — separate technical corpus"]
    K["Authoritative project and internal records"] --> P
    A --> H
```

This is a conceptual target architecture, not a deployed topology. The Engineering RAG corpus remains independent; the depicted retrieval relationships represent intended interfaces. Authoritative project records retain their authority independently of retrieval infrastructure.

The intended processing lifecycle is:

1. Preserve source exports and establish stable source identity.
2. Normalize conversation data while retaining native identifiers, roles, timestamps, graph relationships and provenance.
3. Segment content deterministically with exact references to originating message spans.
4. Build indexes and retrieve relevant evidence using shared RAG capabilities.
5. Interpret evidence for continuity, including decisions, reversals, tasks, commitments, claims, contradictions, timelines and unresolved work.
6. Relate evidence to authoritative project and repository records.
7. Produce reviewable artifacts with explicit provenance, status and uncertainty.
8. Stage, review, approve or reject, and promote artifacts through a governed lifecycle.

## Core operating principles

- **Human authority:** the user retains decision-making authority. Models may retrieve, analyze, propose, implement under direction, and critique; they do not silently approve or redefine project state.
- **Evidence and provenance:** derived claims must remain traceable to source conversations, messages, files, or other evidence.
- **Explicit status:** proposals, plans, attempted actions, completed work, and verified results must not be conflated.
- **Contradictions are preserved:** reversals, disagreements, uncertainty, and conflicting historical accounts are evidence to retain and resolve—not noise to discard.
- **Project boundaries matter:** related projects may exchange evidence through defined interfaces without being collapsed into one system.
- **Local-first operation:** durable data and operational state should be under the user's control, with deployment paths and machine-specific details supplied through configuration.
- **Governed artifacts:** model-generated artifacts remain provisional until they pass the required human review and approval process.

## Intended knowledge domains

CICS work distinguishes three related but separate knowledge domains:

1. **Chat RAG:** conversation exports and their normalized conversation/message content. This is the source layer for recovering what was said, decided, proposed, questioned, and changed.
2. **Engineering RAG:** engineering documentation, code, technical references, and other domain-specific technical material. It provides technical evidence and is a separate corpus/system.
3. **Project and internal knowledge:** authoritative project identities, repository and filesystem facts, project relationships, governed decisions, and accepted artifacts. This layer supplies the authority and context needed to interpret retrieved material.

These domains may be linked where justified, but their records, authority, and corpus boundaries must remain explicit. A conversation mentioning a project is evidence about that project; it is not by itself authoritative proof of the project's identity, current implementation state, or ownership.

## Continuity intelligence and project identity

The intended intelligence layer must distinguish what a human explicitly decided from what an AI proposed or inferred; what was implemented from what was verified; and what remains current from what was superseded. It must preserve contradictory evidence rather than manufacture a clean narrative.

### Project identity and registry

Project identity must be grounded in authoritative evidence such as the user's repository and filesystem organization and explicitly governed registry records. Conversation text, filename pattern matching, or model inference may provide clues, but must not independently establish project identity or merge projects. This distinction became important after earlier text-extraction experiments produced false positives.

## Shared RAGS infrastructure boundary

CICS is a **consumer of reusable RAG capabilities**, not the owner of the generic RAG engine. Generic corpus mechanics, chunk execution, embedding generation, vector-store adapters, retrieval execution, deterministic corpus validation, and reusable build auditing belong in a shared RAG system.

CICS owns its conversation-specific semantics, source interpretation, continuity logic, project/entity and alias rules, CICS-specific policies and queries, and artifact governance. It should interact with shared RAG through a stable interface and should not spread knowledge of a particular embedding model or vector database throughout its continuity logic.

The boundary decision is documented in [CICS_RAG_BOUNDARY_DECISION.md](docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md). Some hashing, identity, and schema files currently in this repository were introduced before that boundary was settled; their presence is transitional and does not establish final ownership.

## Human, local AI and cloud AI collaboration

The conversations describe a collaboration model in which the user directs the work, local AI supports retrieval and persistent context, and cloud AI contributes reasoning, synthesis, and implementation assistance. The intended interaction includes explicit handoffs, scoped responsibilities, reviewable outputs, and a human-controlled stop/approval point.

This is an architectural direction, not a claim that CICS currently operates an automated multi-model orchestrator. Historical collaboration relied substantially on manual or UI-mediated coordination. A complete automated collaboration loop and its integrations remain unimplemented.

## Relationship to adjacent projects

- **Shared RAG system:** owns reusable corpus processing, embedding, vector-store, retrieval, and corpus-validation infrastructure. CICS queries the shared runtime through its conversation retriever.
- **Engineering RAG:** a separate technical knowledge corpus/system. It can provide technical evidence to CICS, but it is not a CICS subsystem and its corpus should not be absorbed into Chat RAG.
- **PEIS — Personal Engineering Intelligence System:** a separate governed engineering environment for planning, executing, evaluating, and improving technical work. CICS may provide continuity or knowledge services to PEIS through an explicit interface; a completed integration is not present here.
- **KGI:** a separate knowledge-governance initiative with conceptual overlap around authoritative records and evidence lifecycle. Ownership and integration should remain explicit rather than assumed.
- **Other projects discussed in conversations:** subjects represented in the evidence, not automatically CICS components.

## What currently exists in this repository

The current canonical repository contains tested implementation foundations and a bounded end-to-end retrieval pilot:

- **Configuration and policy:** typed configuration models and a strict TOML loader in `src/cics/config/`, including deterministic semantic policy projections for chunking and downstream processing. The loader requires an explicit configuration file or `CICS_CONFIG`, rejects unknown keys, and resolves relative paths against the selected configuration file.
- **Schema registry and record contracts:** a shared registry loads and validates all 12 canonical JSON Schemas; record contracts cover source, document, message, chunk, embedding-manifest, vector-payload, artifact, and entity data.
- **Codex session preservation.** A local capture and verification CLI preserves exact JSONL bytes, records active and archived source paths, and retains metadata observations in checksummed manifests. The verifier operates from the archive alone. [Preservation contract and runbook](docs/CODEX_SESSION_PRESERVATION.md)
- **Codex session normalization.** The adapter reuses the canonical CICS source, document, and message schemas and retains native line-level evidence in a separate ledger. The local ACMP contract review corroborated its preservation, lineage, and authority boundaries. Identity disagreements and unmatched tool observations remain visible for later review. [Normalization contract and runbook](docs/CODEX_SESSION_NORMALIZATION.md)
- **Governed project attribution.** A separate ledger links record and snapshot scopes to repository evidence and governed project candidates where supported. Project, repository, domain, and session identities have separate scopes. The rules retain provisional, ambiguous, conflicting, unregistered, and unattributed observations for review. [Attribution contract and runbook](docs/CODEX_PROJECT_ATTRIBUTION.md)
- **Historical artifact reconciliation.** A private candidate ledger binds artifact observations to exact preserved source lines. Read-only probes compare evidence against frozen filesystem and Git observations, with distinct findings for content identity, historical Git availability, and scoped absence. Recovery and reconstruction remain separate review categories. [Reconciliation contract and runbook](docs/CODEX_ARTIFACT_RECONCILIATION.md)
- **Native conversation ingestion:** `src/cics/ingestion/chatgpt_export.py` parses native ChatGPT export JSON and emits source, document, message, conversation-graph, graph-node, and graph-edge records while retaining source provenance and original content metadata. The parser and graph validation were exercised against 28 real exports.
- **Provenance and manifests:** BLAKE3 hashing, canonical JSON serialization, namespaced identities, canonical intake manifests, and chunk-manifest lineage validation provide deterministic record and build provenance.
- **Deterministic conversation chunking:** `src/cics/corpus/chunking.py` applies active-branch selection, a versioned fail-closed retrieval-eligibility policy, and configured size/overlap rules. Parsed source messages remain preserved even when a message is excluded from retrieval chunks.
- **Retrieval consumer:** [ConversationRetriever](src/cics/retrieval/__init__.py) validates the selected corpus manifests, calls RAGS for keyword search and fusion, and accepts a dense search callback from RAGS. It returns the original chunk records and source spans using the existing CICS context policies.
- **Historical claim interpreter:** [CICS claim interpretation](docs/CLAIM_HISTORY.md) uses speaker role, reply ancestry, and cited source spans to resolve some short instructions, qualified reports, corrections, and compound questions.
- **Reconstruction evidence:** project, architecture, implementation-status, evidence-index, and ownership-boundary documents are maintained in `docs/reconstruction/`.

## Bounded implementation and validation

| Area | Evidence |
|---|---|
| Archive | 880 conversations, 64,804 graph nodes; native export IDs matched SQLite |
| Expanded pilot | 50 conversations, 2,913 preserved messages, 2,033 eligible messages, 4,174 chunks |
| Chunking | v3 section/language-aware segmentation, exact source spans, active-branch policy |
| Embedding | Quantized BGE small English, ONNX CPU, 384-dimensional normalized vectors, 4,980 windows |
| Index | Persistent local Qdrant exact cosine and SQLite FTS5 |
| Retrieval | Keyword, dense, RRF hybrid, fixed and adaptive source context |
| Tests | 379 CICS tests and 2 RAGS tests passed |
| Expanded retrieval benchmark | 24 supported and 6 unsupported questions; wider keyword Hit@5 24/24, adaptive hybrid 23/24 |
| Readiness | All methods returned hits for all six unsupported questions; legacy ranking degradation and context cost remain |
| Scale | 73,000–93,000 chunks projected; full corpus not built |

CICS remains partially implemented. The bounded pilot demonstrates ingestion through retrieval, not a production-ready continuity platform or automated governed project-state extraction. See [PROJECT_STATUS.md](PROJECT_STATUS.md) for detailed measurements, lineage, replay and limitations. Historical reconstruction documents remain historical evidence.

The integration builds on CICS commit `663a1ef` and RAGS commit `fe54a6e`. RAGS reproduced the expanded pilot's embedding artifacts, dense rankings, and both frozen reports byte for byte. The CICS consumer matched the ordered chunk IDs and contexts for all 52 frozen questions across 14 methods. See [PROJECT_STATUS.md](PROJECT_STATUS.md) for the replay scope and runtime provenance.

Integration verification uses the permanent runtime at `/run/media/deck/WD5T/data_archive/runtimes/cics-semantic-work`. Its `RECOVERY.md`, `wheelhouse/SHA256SUMS`, and `validation-2026-12-09/README.md` record the offline recovery, artifact hashes, and bounded replay commands.

### Query the bounded pilot

The recovered local runtime includes both packages. This example uses the expanded pilot's canonical manifests and the wider keyword policy.

```bash
archive=/run/media/deck/WD5T/data_archive
"$archive/runtimes/cics-semantic-work/python312/bin/python3.12" - \
  "$archive/project_data/cics-expanded-pilot-2026-12-08/chunks" <<'PY'
import sys

from cics.retrieval import ConversationRetriever

with ConversationRetriever(sys.argv[1]) as retriever:
    for hit in retriever.search("How was the corpus chunked?", method="keyword_wide"):
        print(hit.anchor["chunk_id"], hit.score)
        for chunk in hit.context:
            print(chunk["source_spans"], chunk["content"])
PY
```

For semantic and hybrid retrieval, pass a dense callback bound to the corresponding RAGS collection, for example `functools.partial(rags.vector_store.dense, store, collection)`. Pass a sealed vector as `query_vector` or provide an `encode_query` callback that uses the collection's model and query policy. The RAGS store is caller-owned.

## Limitations and development roadmap

CICS interprets structured historical questions against returned canonical source spans. The reply-linked interpreter checks who spoke, what a short reply refers to, and whether independently required facts belong to the same conversation lineage. In a fresh 21-question historical evaluation, wider keyword and source-aware hybrid each classified 7 correctly. Adaptive hybrid classified 6 correctly. Each accepted 3 of 13 supported questions and made zero false acceptances across eight other cases. The benchmark has single-author judgments and is ready for separate review. Historical retention and recognition of superseding decisions remain development priorities. [Results and replay](docs/CLAIM_HISTORY.md)

An architectural diagnostic replay found that supplying all indexed evidence from the scoped conversations repaired only one of the 43 method/case errors. The later two-worker pilot exercised an optional semantic candidate backend behind CICS provenance, citation, and authority checks. The deterministic interpreter remains the operational interpretation path. [Historical architecture assessment](docs/CLAIM_INTERPRETER_ARCHITECTURE.md) · [Two-worker pilot](docs/SEMANTIC_INTERPRETATION.md#phase-31g-two-worker-live-evaluation)

### Broader reconstruction and development priorities

The repository's reconstruction work identifies the following priorities:

1. Complete the inventory and ownership classification of historical RAG and CICS implementation lineages before promoting more generic RAG code into this repository.
2. Resolve and document canonical source, document, message, and chunk identity contracts, including which contracts belong to CICS versus shared RAG.
3. Define a portable conversation-import and normalization boundary that preserves source fidelity and provenance.
4. Establish the CICS interface to shared RAG without coupling continuity logic to a specific vector database or embedding implementation.
5. Build the authoritative project/entity registry and explicit alias/relationship rules.
6. Implement and validate continuity extraction for decisions, reversals, tasks, claims, contradictions, timelines, and unresolved work.
7. Complete artifact lifecycle and audit integration, including human approval and promotion controls.
8. Add integration tests, reproducible deployment instructions, backup/restore procedures, and end-to-end verification.

These are reconstruction and development priorities, not assertions that the capabilities are already implemented.

## Historical implementation evidence and limitations

The recovered conversations document several historical implementation efforts, including local chat parsing/chunking, embedding generation, Qdrant indexing and retrieval, engineering-corpus experiments, artifact-governance utilities, and deterministic corpus-control work. They also document changing corpus counts, integration defects, machine-specific paths, incomplete work, rejected approaches, and differences between intended architecture and delivered behavior.

Reported historical counts and demonstrations are tied to particular points in time and should not be treated as the current state of this checkout or as proof of a reproducible deployment. The reconstruction documents distinguish direct implementation evidence, user reports, architectural decisions, and unresolved claims.

## Documentation hierarchy

| Document | Responsibility |
|---|---|
| README.md | Project identity, purpose, architecture and concise implementation checkpoint |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | Current implementation, validation, benchmarks, blockers and next gates |
| [Project reconstruction](docs/reconstruction/CICS_PROJECT_RECONSTRUCTION.md) | Origins, evolution and recovered project intent |
| [Architecture reconstruction](docs/reconstruction/CICS_ARCHITECTURE_RECONSTRUCTION.md) | Architectural evidence and historical decisions |
| [Implementation reconstruction](docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md) | Historical implementation evidence and limitations |
| [Evidence index](docs/reconstruction/CICS_EVIDENCE_INDEX.md) | Traceability to supporting source material |
| [RAG boundary decision](docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md) | Ownership and separation between CICS and shared RAG |

## Repository guide

- [Project reconstruction](docs/reconstruction/CICS_PROJECT_RECONSTRUCTION.md)
- [Architecture reconstruction](docs/reconstruction/CICS_ARCHITECTURE_RECONSTRUCTION.md)
- [Implementation status](docs/reconstruction/CICS_IMPLEMENTATION_STATUS.md)
- [Evidence index](docs/reconstruction/CICS_EVIDENCE_INDEX.md)
- [RAG ownership boundary](docs/reconstruction/CICS_RAG_BOUNDARY_DECISION.md)
- [Configuration implementation](src/cics/config/)
- [Conversation ingestion](src/cics/ingestion/)
- [Chunking and retrieval policy](src/cics/corpus/)
- [Provenance implementation](src/cics/provenance/)
- [Record schemas](schemas/)
- [Unit tests](tests/unit/)
- [Recovered conversation exports](extracted_chats/)

The `extracted_chats/` directory preserves the recovered Markdown exports and associated raw JSON archives used to reconstruct project intent, decisions, implementation history, and unresolved questions.

## Development and authorship context

The recovered records show the user defining project objectives, architecture boundaries, preservation requirements, machine roles, governance expectations, and acceptance criteria, while using AI systems extensively for implementation assistance, troubleshooting, analysis, and documentation. The records also show the user correcting project attribution, rejecting unsupported completion claims, and requiring evidence before historical work is treated as current capability.

This is best described as a human-directed, AI-assisted engineering effort. The repository should distinguish user-approved decisions from AI-generated proposals and should not imply that every implementation detail was independently authored by the user.

---

**Retrieval makes historical knowledge accessible. Intelligence makes it interpretable. Governance establishes its authority. Continuity makes it useful for carrying work forward.**

## Governed semantic inference pilot

CICS ran bounded inference on Steam Deck with Meta Llama 3.1 8B Instruct and on XPS with Phi-3.5 Mini Instruct. Each worker measured complete prompts with its own chat template and tokenizer, then generated candidates or abstentions under a request-specific grammar. Prompt v2 distinguishes field instructions from literal output values. Execution receipts bind the selected contract, and historical v1 prompts and execution records remain replayable. Independent CICS validation checks the authority and provenance of cited evidence before a candidate can reach human review. [Semantic inference architecture and compatibility](docs/SEMANTIC_INTERPRETATION.md#versioned-native-inference)

All six live executions completed, passed persistent record integrity checks, and replayed identically. Both positive runs produced a supported authorization candidate, and XPS resolved the actor and scope placeholders from its v1 run. Neither worker abstained in either negative control. Model semantic accuracy was **2/6 on these controls**. CICS rejected all four unsupported candidates, and zero unsupported candidates reached review. Closure verified all 95 new experiment artifacts and preserved all 32 previous experiment artifacts. [Six outcomes and archive identity](docs/SEMANTIC_INTERPRETATION.md#phase-31g-two-worker-live-evaluation)

Authority eligibility and semantic entailment require separate assessment. Unsupported propositions citing an eligible user turn remain untested by this pilot. A shared backend interface supports different models with independently verified accounting. The observed token counts, latency, and generation choices differ by worker. Six synthetic evaluations cannot establish general semantic accuracy or production readiness. The development checkpoint passed 925 CICS tests and 2 RAGS tests. [Checkpoint and future work](PROJECT_STATUS.md#phase-31h-governed-semantic-pilot-closure)

## USB distributed inference

The Deck can run a single GGUF model across its own CPU and the CPU workers on the Pixel 8a and Galaxy S21+. The Qwen3 14B checkpoint placed 1.57 GiB of model weights on the phones and generated a completion. The Deck exposes the existing llama.cpp HTTP interface to CICS. [Implementation, deployment, and test results](docs/DISTRIBUTED_INFERENCE.md)
