# Experimental semantic interpretation infrastructure

## Status

Initial infrastructure implemented and locally validated.

This experiment extends CICS conversation interpretation without
replacing the deterministic interpreter or changing RAGS ownership
of generic retrieval.

No generative model is integrated. No historical candidate can
authorize present-day execution or promote authoritative state.

## Implemented components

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

## Remaining implementation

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

Token-aware budgeting and bounded external model execution
remain outstanding.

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

Actual backend tokenization, bounded generation, runtime
resource measurement and historical semantic evaluation
remain outstanding.

Prepared execution remains experimental and does not replace
the authoritative deterministic claim interpreter.
