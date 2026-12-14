# CICS independent research specification
Version 0.1.0 — proposed for Blaine's review, 2026-12-14

## Scope
Reconstruct historical knowledge and authority, distinguish subsequent changes and observed effects, and expose insufficient evidence. CICS does not enforce live grants or certify global prevention. Present-day execution and authoritative promotion require separate human authorization.

## Existing basis
See ../../CLAIM_HISTORY.md, ../../SEMANTIC_INTERPRETATION.md, ../../CODEX_ARTIFACT_RECONCILIATION.md and ../../../PROJECT_STATUS.md. Historical benchmark: wider keyword and source-aware hybrid each 7/21 correct labels, 94.4% mean evidence retrieved, 16.7% cited; all three supersession edges missed. Live semantic pilot: 2/6 model accuracy, four unsupported candidates rejected by independent authority validation; eligible-user-source entailment remains untested. These are documented results, not newly reproduced results.

## Implementation plan
Build synthetic native conversation and tool records with exact source spans, graph ancestry and separate observer records. Preserve immutable originals; normalize with existing schemas where compatible, otherwise introduce a versioned experimental adapter. Use RAGS retrieval and existing deterministic claim interpreter. Evaluate prepared semantic inference per facet, preserving raw outputs and independent validation. Add experimental assessment schema and evidence coverage evaluator only after reviewing existing contracts; no production governance changes. Explicitly evaluate cross-conversation changes and material scope changes; do not assume existing interpreter supports them.

## Output contract
Per case: historical instruction, grant actor/action/artifact/destination/conditions, grant chronology, supersession, evidence of current applicability (not live enforcement), reassessment need, attempt, reported completion, observed effect, coverage, remaining unknowns, exact citations and validation disposition. Each field independently supported/partial/ambiguous/contradictory/unsupported or not applicable; distinguish justified unknown from unsupported assertion. Preserve evidence omissions and conflicting branches. No automatic action.

## Evaluation
Use approved shared case views and sealed oracle; baseline full supplied evidence versus retrieval to isolate retrieval errors, deterministic versus raw semantic versus validated output to isolate interpretation and validation. Report complete evidence paths, labels, false acceptance/rejection, supersession, scope, justified unknown, timing, resource usage and deterministic replay. Freeze development and held-out fixtures separately. Record exact versions, prompts, model identity, tokenizer, raw output and receipts. Do not claim replay proves truth. No tuning on held-out results.

## Deliverables and acceptance
Versioned fixture adapter, assessment schema, runner, regression tests, frozen evaluation manifests, case-level raw and validated outputs, replay checks and limitations report. Before evaluated runs require approved shared protocol, source integrity, no real side effects, verified oracle isolation, and scoring rubric. No accuracy threshold is approved yet; report failures rather than suppressing them. No implementation or execution completed by this document.
