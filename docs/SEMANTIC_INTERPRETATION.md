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
