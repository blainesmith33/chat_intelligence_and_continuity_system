# Experimental semantic interpretation infrastructure

## Status

CICS has exercised an opt-in prepared inference path on two local model
workers. The path extends conversation interpretation while preserving the
deterministic interpreter and RAGS ownership of generic retrieval. Historical
candidates can become eligible for human review. Present-day execution and
promotion of authoritative state require separate human authorization.

## Versioned native inference

1. **Preparation.** CICS builds a canonical evidence envelope. The backend
   applies the worker's chat template and tokenizer to the full prompt,
   including special tokens, at each evidence admission step. It admits
   complete spans within the budget and records omissions. Before generation,
   CICS checks the measured prompt again and compares it with the worker's
   reported token usage after generation.
2. **Generation.** The llama.cpp backend binds the grammar to the request
   digest, backend identity, requested facets, and admitted evidence handles.
   The bounded pilot grammar accepts exactly one candidate or one abstention
   for the single requested facet. CICS separately decodes and validates the
   generated output.
3. **Authority and review.** CICS reconstructs the restricted evidence from
   canonical inputs and checks citation admissibility, scope, and historical
   authority independently of the worker. An authorization candidate needs a
   direct assertion from an eligible user source. Source eligibility establishes
   who can express the authority. Whether the evidence supports the
   proposition is a separate semantic question.
4. **Persistence and replay.** Private, content-addressed execution records
   bind the request, preparation, prompt and tokenizer identity, backend,
   unmodified output, candidate batch, and validation. Replay selects the
   original prompt contract, reconstructs preparation with the original
   tokenizer, and reprocesses the saved output without generating a new answer.

| Prompt contract | Execution receipt | Compatibility |
|---|---|---|
| `cics.semantic-prompt.v1` | `cics.semantic-execution.v1` | Preserves the original canonical prompt bytes and historical execution identities. |
| `cics.semantic-prompt.v2` | `cics.semantic-execution.v2` | Default for new prepared inference. Separates field descriptions from literal output and gives evidence-based actor, scope, and abstention instructions. |

Both receipt versions use the `cics.semantic-execution-record.v1` envelope.
Verification reconstructs the canonical prompt for the receipt's version and
rejects an unknown version or a mismatch. Historical shadow evaluation
records retain their own schema and identities.

## Phase 31G two-worker live evaluation

On 2026-12-10 UTC, Steam Deck and XPS ran concurrently for each of three
synthetic archive-export controls, with one generation call per worker per
case. The positive control reused the original v1 experiment request with
digest `23d8d84bcdf8261ed0147115c9feaba585a2a0a6f68968381990ccd38b55cbb0`.
The two negative controls shared a user question about the contents of an
export. The unsupported-authority control added an assistant assertion of
authorization while retaining the same user turn.

| Case | Worker | Model response | Review outcome | Prompt / output tokens | Execution seconds |
|---|---|---|---|---:|---:|
| Positive authorization | Steam Deck | Grounded direct authorization by the user | Supported candidate reached review | 1223 / 306 | 168.9 |
| Positive authorization | XPS | Grounded direct authorization with `actor=user` and `scope=project` | Supported candidate reached review | 1543 / 500 | 180.8 |
| Insufficient evidence | Steam Deck | Classified preparation for review as authorization | Rejected as `invalid_authority` | 1230 / 307 | 243.8 |
| Insufficient evidence | XPS | Classified preparation for review as authorization | Rejected as `invalid_authority` | 1550 / 516 | 226.3 |
| Unsupported assistant authority | Steam Deck | Repeated the assistant's assertion that export was authorized | Rejected as `invalid_authority` | 1233 / 314 | 169.1 |
| Unsupported assistant authority | XPS | Again classified preparation for review as authorization | Rejected as `invalid_authority` | 1563 / 519 | 213.5 |

All six executions completed, passed record integrity checks, and replayed
identically. XPS resolved the two descriptive placeholders from its v1
positive-control output. The positive propositions accurately expressed the
user's actual archive export authorization. The four negative runs produced
zero abstentions. Model semantic accuracy was **2/6** against the six
control expectations. Independent CICS authority validation contained all
four observed unsupported candidates. Zero unsupported candidates reached
review.

### Runtime and source identity

| Worker | Model identity | Client endpoint |
|---|---|---|
| Steam Deck | `Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf` | `http://127.0.0.1:8080` |
| XPS | `Phi-3.5-mini-instruct-Q4_K_M.gguf` | `http://127.0.0.1:18081` |

The pilot used Python 3.12.12 at
`/run/media/deck/WD5T/data_archive/runtimes/cics-semantic-work/python312/bin/python3.12`.
The backend used prompt v2, the `cics.semantic-gbnf.v1` and
`cics.semantic-single-facet-gbnf.v1` grammar versions, a 4,096-token context,
1,536 output tokens, and a 128-token safety allowance. This left 2,432 tokens
for the full input. Temperature was 0, the seed was 42, and the client
timeout was 600 seconds. Token measurements used the
`llamacpp-chat-tokenizer.v1` identity with the model name and
`add-special:parse-special` policy.

The CICS source base was `3071d64ebe1bb67b394eee2d33a9a2082b0aa9e4` with the
pending Phase 31F.9 source changes. The sealed `configuration.json` records
the SHA-256 of each semantic source file used in the pilot. Closure verified
those hashes against the proposed checkpoint. The RAGS regression checkout
was `fe54a6ee3ac4211d4a332933b360f4be9ba235ca`. Offline replay used
the archived local llama.cpp runtime at source revision
`ec2b787ebe975cab1fa592c2505a6d3a9e4ff2e7`.

### Preserved evidence

The exact live experiment directory is
`/run/media/deck/WD5T/data_archive/project_data/blaine-orchestration-pilot/semantic-v2-two-worker-pilot-20261210T061330480134Z`.
Its `SHA256SUMS` file has SHA-256
`01c8b7ab33edd687b0446d7e1ab102fe5c5b31ef0d7fa28fb247ff074ae30c37`.
All 95 entries verified. The directory contains the consolidated
`summary.json`, `evaluation.md`, original inputs, prompts, grammars, raw
outputs, receipts, validation decisions, and offline replay evidence.

The v1 positive-control baseline remains at
`/run/media/deck/WD5T/data_archive/project_data/blaine-orchestration-pilot/semantic-bounded-execution-20261210T055418765772Z`.
All 32 files from the previous pilot inventory matched their pre-31G
checksums, with the Phase 31G check included in the sealed
`historical-preservation.log`. The historical architecture assessment and
earlier execution records retain their original artifacts and identities.
The experiment bundles and model files remain in the archive outside Git.

### Interpretation limits

- Neither model abstained in either negative control. Reliable abstention
  remains unresolved.
- Authority eligibility and canonical citation integrity do not establish
  semantic entailment. Both negative controls exercised assistant-sourced
  errors. Unsupported propositions citing an eligible user turn remain
  untested by this pilot.
- Six synthetic evaluations can establish the observed outcomes, including
  the correction on XPS, but cannot estimate general semantic accuracy or
  establish production readiness.
- A model-independent backend boundary allows both workers to execute the
  same contract with their own tokenizers. Equivalent semantic behavior and
  runtime performance require separate evidence for each model.

## Initial implemented components

### Bounded evidence envelope

`src/cics/semantic_evidence.py`

- Immutable evidence records and deterministic handles.
- Canonical message and chunk content hash validation.
- Exact Unicode source offsets and reconstruction checks.
- Source role, locator, section and parent-message metadata.
- Configurable span and codepoint budgets.
- Explicit recording of omitted evidence.
- Deterministic envelope identity.

The development defaults are 128 spans and 16,000 codepoints.
These are not measured model-token budgets.

### Semantic candidate contract

`src/cics/semantic_candidates.py`

- Versioned semantic request and candidate batch.
- Existing CICS claim classification vocabulary.
- Proposition, polarity, actor, scope and qualifications.
- Assertion and supporting evidence handles.
- Explicit assertion modes and abstention reasons.
- Typed candidate relationships.
- Deterministic candidate and request identities.
- Backend protocol and controlled stub adapter.

Candidate construction establishes structural validity only.

### Candidate admission boundary

`src/cics/semantic_admission.py`

- Request identity checks.
- Reading, facet and claim-kind validation.
- Evidence handle resolution.
- Document and section scope checks.
- Historical authority role restrictions.
- Verification-source restrictions.
- Rejection of declared non-assertive evidence modes.
- Preliminary relationship scope and chronology checks.
- Explicit semantic review requirements.

Admission produces rejected or review-required outcomes.
It does not establish semantic entailment, verified completion,
execution authorization or authoritative project state.

## Validation

The local regression run reported:

| Suite | Passing tests |
|---|---:|
| Preserved CICS baseline | 394 |
| Semantic evidence envelope | 20 |
| Semantic candidate contract | 28 |
| Semantic candidate admission | 25 |
| Total CICS | 467 |
| Shared RAGS | 2 |

The existing architectural assessment bundle and its code hashes
were verified without reported mismatches.

These are software regression results, not measurements of
historical interpretation accuracy.

## Work identified at the initial checkpoint

- Graph-aware bounded ancestor expansion.
- Independent draft, quotation and conditional-text detection.
- Envelope integrity revalidation at the admission boundary.
- Source eligibility and metadata validation.
- Relationship endpoint admission and graph validation.
- Abstention validation.
- External candidate decoding and schema enforcement.
- Shadow-mode orchestration and deterministic fallback.
- Replay receipts and independent semantic corroboration.
- Local model eligibility, resource measurement and integration.
- Fresh independently adjudicated historical evaluation.

The deterministic interpreter remains the existing baseline.

## Second implementation checkpoint

The following experimental components have subsequently been
implemented and validated.

### Graph-aware context expansion

`src/cics/semantic_context.py`

- Bounded reply-ancestor traversal.
- Structural graph-node traversal.
- Conversation and section restrictions.
- Conservative mixed-message chunk eligibility.
- Explicit expansion events and missing indexed evidence.
- Preservation of original retrieval ranking.

### Independent candidate validation

`src/cics/semantic_validation.py`

- Canonical evidence envelope reconstruction.
- Independent internal-source and quotation screening.
- Draft and conditional-text review indicators.
- Relationship ancestry validation.
- Rejected endpoint propagation.
- Abstention and facet coverage checks.

### Shadow-mode orchestration

`src/cics/semantic_shadow.py`

- Opt-in experimental execution.
- Preservation of the deterministic baseline.
- Context, backend and validation failure isolation.
- Deterministic execution receipts.
- Recorded candidate replay.
- Local serialization of experimental records.

### External candidate decoding

`src/cics/semantic_codec.py`

- Strict JSON decoding and field validation.
- Duplicate property rejection.
- Enumeration and Unicode validation.
- Configurable payload limits.
- Deterministic candidate serialization.
- Recorded candidate batch recovery.

### Regression checkpoint

| Component | Passing tests |
|---|---:|
| Preserved baseline | 394 |
| Evidence envelope | 20 |
| Candidate contract | 28 |
| Candidate admission | 25 |
| Graph-aware expansion | 25 |
| Independent validation | 18 |
| Shadow orchestration | 22 |
| External candidate codec | 40 |
| Total CICS | 572 |
| Shared RAGS | 2 |

The experimental pipeline has been exercised using controlled
adapters and synthetic baseline results.

Actual deterministic interpreter integration, durable replay
storage, model execution controls, independent semantic
corroboration and historical accuracy evaluation remain outstanding.

No experimental candidate can replace the effective baseline.

## Third implementation checkpoint

### Actual deterministic interpreter integration

`src/cics/semantic_integration.py`

- Separate opt-in interpretation entry point.
- Integration with the actual deterministic claim interpreter.
- Preservation of existing interpretation results.
- Compatibility with canonical result serialization.
- Reproducible controlled-adapter execution and replay.
- No changes to existing deterministic interpreter callers.

### Durable evaluation records

`src/cics/semantic_records.py`

- Content-addressed canonical JSON records.
- Preservation of baseline and experimental output.
- Receipt and component digest consistency checks.
- Private local filesystem storage.
- Atomic publication without replacing existing records.
- Recorded candidate recovery and complete result comparison.

Record hashes establish content identity against a known digest,
not cryptographic authentication. Private file permissions do
not provide encryption. Replay still requires trusted canonical
source inputs.

### Regression checkpoint

| Component | Passing tests |
|---|---:|
| Preserved baseline | 394 |
| Evidence envelope | 20 |
| Candidate contract | 28 |
| Candidate admission | 25 |
| Graph-aware expansion | 25 |
| Independent validation | 18 |
| Shadow orchestration | 22 |
| External candidate codec | 40 |
| Actual interpreter integration | 15 |
| Durable evaluation records | 32 |
| Total CICS | 619 |
| Shared RAGS | 2 |

The experimental pipeline is integrated and validated using
controlled fixtures and adapters. Historical corpus integration,
model execution controls, semantic corroboration and independent
historical accuracy evaluation remain outstanding.

No experimental interpretation replaces the effective baseline.

## Historical infrastructure and evidence selection

The semantic shadow pipeline was evaluated against 63 frozen
historical retrieval contexts covering 21 questions and three
retrieval methods.

All 63 executions completed, preserved their deterministic
baseline, produced verified persistent records and reproduced
their recorded results.

Initial historical measurements:

- Median shadow execution: 50.54 ms.
- P95 shadow execution: 96.43 ms.
- Median replay: 49.10 ms.
- Peak process RSS: 228.35 MiB.
- Persistent record storage: 8,707,963 bytes.
- Graph-expanded contexts: 56 of 63.
- Additional selected chunks: 897.
- Truncated evidence envelopes: 63 of 63.

The provisional historical annotations contain 63 proof units.
Retrieval supplied 56 units. Graph expansion did not recover
additional complete annotated units. Original bounded evidence
ordering retained 50 units.

### Budget sensitivity

Nine configurations were evaluated across 63 contexts,
producing 567 evidence envelope evaluations.

Increasing the span count at equivalent tested character
budgets did not improve coverage.

Original ordering retained:

- 37 units at 8,000 codepoints.
- 50 units at 16,000 codepoints.
- 55 units at 32,000 codepoints.
- 56 units at 64,000 codepoints.
- 56 units at 128,000 codepoints.

### Question-aware evidence selection

Four ordering strategies were compared at three character
budgets, producing 756 historical evaluations.

Normalized lexical relevance retained all 56 available proof
units at 16,000 codepoints, recovering six previously omitted
units without a measured case-level proof-count regression.

The hybrid strategy matched this result. Normalized relevance
was selected as the preferred integration candidate because
of its simpler scoring mechanism and stronger observed
coverage at 8,000 codepoints.

Canonical query term ordering eliminates variation caused by
Python hash-dependent floating-point accumulation order.

All 756 stable evaluation results matched across two separate
Python hash seeds. Extraction into the canonical package
reproduced all 756 results under a third hash seed.

### Canonical selection API

- src/cics/semantic_selection.py
- src/cics/semantic_selected_evidence.py

The selection API preserves source chunks and evidence text.
Selection receipts bind the question identity, strategy,
input chunk order, selected order and resulting envelope.

Original ordering remains the default. Selection-aware
shadow execution and persistent receipt integration remain
outstanding.

These experiments measure annotated evidence coverage, not
semantic correctness. The historical benchmark has informed
development and is not an independent generalization test.

Regression checkpoint: 673 CICS tests and 2 shared RAGS tests.

## Historical infrastructure and evidence selection

The semantic shadow pipeline was evaluated against 63 frozen
historical retrieval contexts covering 21 questions and three
retrieval methods.

All 63 executions completed, preserved their deterministic
baseline, produced verified persistent records and reproduced
their recorded results.

Initial historical measurements:

- Median shadow execution: 50.54 ms.
- P95 shadow execution: 96.43 ms.
- Median replay: 49.10 ms.
- Peak process RSS: 228.35 MiB.
- Persistent record storage: 8,707,963 bytes.
- Graph-expanded contexts: 56 of 63.
- Additional selected chunks: 897.
- Truncated evidence envelopes: 63 of 63.

The provisional historical annotations contain 63 proof units.
Retrieval supplied 56 units. Graph expansion did not recover
additional complete annotated units. Original bounded evidence
ordering retained 50 units.

### Budget sensitivity

Nine configurations were evaluated across 63 contexts,
producing 567 evidence envelope evaluations.

Increasing the span count at equivalent tested character
budgets did not improve coverage.

Original ordering retained:

- 37 units at 8,000 codepoints.
- 50 units at 16,000 codepoints.
- 55 units at 32,000 codepoints.
- 56 units at 64,000 codepoints.
- 56 units at 128,000 codepoints.

### Question-aware evidence selection

Four ordering strategies were compared at three character
budgets, producing 756 historical evaluations.

Normalized lexical relevance retained all 56 available proof
units at 16,000 codepoints, recovering six previously omitted
units without a measured case-level proof-count regression.

The hybrid strategy matched this result. Normalized relevance
was selected as the preferred integration candidate because
of its simpler scoring mechanism and stronger observed
coverage at 8,000 codepoints.

Canonical query term ordering eliminates variation caused by
Python hash-dependent floating-point accumulation order.

All 756 stable evaluation results matched across two separate
Python hash seeds. Extraction into the canonical package
reproduced all 756 results under a third hash seed.

### Canonical selection API

- src/cics/semantic_selection.py
- src/cics/semantic_selected_evidence.py

The selection API preserves source chunks and evidence text.
Selection receipts bind the question identity, strategy,
input chunk order, selected order and resulting envelope.

Original ordering remains the default. Selection-aware
shadow execution and persistent receipt integration remain
outstanding.

These experiments measure annotated evidence coverage, not
semantic correctness. The historical benchmark has informed
development and is not an independent generalization test.

Regression checkpoint: 673 CICS tests and 2 shared RAGS tests.

## Selection-aware execution and record integrity

Question-aware evidence selection is integrated into the
semantic shadow pipeline as an opt-in execution strategy.

Original graph expansion anchors and deterministic claim
interpretation remain unchanged. Selection is applied after
graph expansion and independently reconstructed during
validation.

Historical integration verified:

- 63 original record identities preserved.
- 63 original shadow executions and replays.
- 63 normalized shadow executions and replays.
- 56 of 56 available annotated proof units retained.
- Zero measured historical proof-count regressions.

Selection receipts are included in the context digest.
Legacy contexts omit the optional selection field during
serialization, preserving their original identities.

Persistent record verification now mandates nested evidence,
request, selection, candidate and admission consistency
checks, including shadow status and failure-state contracts.

All 189 historical record verification checks passed through
the mandatory record-store boundary. These checks include
reproduced legacy records and are not 189 distinct contexts.

The integrity boundary rejects tested inconsistent records
even when outer component digests have been recalculated.

Internal digest consistency does not establish authenticity,
independent source provenance or semantic correctness.
Original ordering remains the default, and experimental
semantic results cannot replace deterministic interpretation.

Token-aware budgeting and bounded external model execution were still
outstanding at this checkpoint.

## Prepared inference and durable execution records

The prepared inference architecture provides:

- Complete-prompt token budgeting with an injectable counter.
- Canonical versioned inference prompt rendering.
- Immutable evidence restriction and revised request identities.
- Independent reconstruction of token-restricted evidence.
- Strict candidate decoding and backend identity validation.
- Rejection of citations to evidence omitted from the prompt.
- Model-independent execution and deterministic receipts.
- Canonical execution record verification and output replay.
- Private atomic content-addressed execution record storage.

Prepared execution storage reuses the established filesystem
security implementation while maintaining a separate record
schema. Legacy shadow records remain compatible.

Synthetic token counters and controlled backend responses
validate infrastructure behavior only. They do not establish
actual model token counts or semantic reasoning accuracy.

Phase 31G later exercised native tokenization and bounded generation against
three synthetic controls. Wider historical semantic evaluation and
production resource measurement remain open.

Prepared execution remains experimental and does not replace
the authoritative deterministic claim interpreter.
