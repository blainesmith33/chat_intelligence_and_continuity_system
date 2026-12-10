# Cited claim interpretation

The CICS interpreter takes named readings of a question, a set of concrete requirements for each reading, and returned canonical chunks. A requirement identifies a subject, the type of event or assertion being asked about, and whether the answer requires a particular recorded choice. Related material can appear as an observation even when it addresses a different requirement. The existing evidence assessor combines the supported claims and returns supported, partial, ambiguous, contradictory, or unsupported.

## Authority and citations

The interpreter recognizes explicit conversational forms for discussions, proposals, recommendations, instructions, authorizations, decisions, plans, implementation reports, and completion reports. User authorization and decisions require a user utterance. An assistant's imperative is a recommendation. A bare approval can authorize a single assistant proposal when both the complete proposal and its direct user reply are returned. The claim cites both messages. Proposals containing multiple actions require explicit approval that names the action.

The rule for verified completion requires a full canonical tool message of type `execution_output` containing a named check, a command or test, exit code zero, and an explicit successful result. A sentence that says a check passed and a pasted terminal transcript are reports with their original speaker role. The benchmark corpus contains user and assistant records, so the positive native-tool path is exercised with controlled records.

In the current view, an explicit correction can supersede an earlier claim for the same facet, conversation, section, and speaker role. The original remains accessible in the assessment's superseded claims. Historical comparisons can preserve both active statements with `current=False`. For scoped decisions with different values, the evidence assessor preserves disagreement and its citations.

The interpreter checks the canonical message hash, original offsets, and reconstruction of each returned chunk. It only interprets a complete clause covered by returned spans. Coverage may come from adjacent chunks, and distinct passages can support the same claim. Each cited segment carries the original document and message identities, role, source order, creation time where recorded, section, language, locator, and hash. The frozen benchmark uses alternatives within each evidence unit and permits combinations of passages across independent units.

### Optional model-generated candidates

The separate Phase 31G live pilot generated candidates from bounded canonical evidence using a versioned prompt and a request-specific grammar. CICS independently checked the evidence and the original speaker's authority before allowing review. Both workers cited direct user authorization in the positive control, producing reviewable candidates. Neither worker abstained in the negative controls, and the independent gate rejected all four assistant-sourced candidates. All six executions were recorded and replayed. [Live evaluation and archived evidence](SEMANTIC_INTERPRETATION.md#phase-31g-two-worker-live-evaluation)

These six synthetic runs measure a separate experimental path from the deterministic historical evaluation below. Source authority establishes eligibility to make the claim. Entailment requires assessing whether the cited text actually supports the proposition. The pilot leaves unsupported propositions citing eligible user evidence untested.

## Question decomposition

Callers provide the question plan. Each answer component gets its own facet, and competing scopes get their own readings. This keeps an authorization requirement distinct from a completion requirement even when both mention the same artifact. The public interpreter is independent of the retrieval method. The query plan in this study was supplied by the benchmark author, both for the requested claim type and for document scope. Free-form question decomposition and broader linguistic interpretation remain separate engineering work.

```python
from cics.claim_interpreter import ClaimFacet, ClaimKind, ClaimReading, interpret_claims

reading = ClaimReading(
    "archive",
    (
        ClaimFacet("approved", ("archive migration",), ClaimKind.AUTHORIZATION),
        ClaimFacet("checked", ("archive migration",), ClaimKind.VERIFIED_COMPLETION),
    ),
    documents=(document_id,),
)
result = interpret_claims(
    (reading,),
    (chunk for hit in hits for chunk in hit.context),
    messages=canonical_messages_by_id,
)
```

## Frozen exploratory results

The interpreter was developed using separate synthetic fixtures. The exploratory evaluation froze 20 new historical questions on previously unjudged conversations in the 75-conversation corpus, plus 14 new controlled cases. The same author prepared the plans and judgments. Independent review was unavailable. Wider keyword, source-aware hybrid, and adaptive hybrid used the same five result windows and candidate depth of 80. The 20 BGE queries were encoded once with the existing model. The controlled suite supplied its complete source passages directly.

| Method | Historical labels correct | False accepts / 13 | False rejects / 7 | Available evidence | Correctly cited evidence | Mean context codepoints |
|---|---:|---:|---:|---:|---:|---:|
| Wider keyword | 8/20 | 0 | 4 | 66.7% | 20.0% | 55,834 |
| Source-aware hybrid | 8/20 | 0 | 4 | 70.0% | 20.0% | 39,928 |
| Adaptive hybrid | 7/20 | 0 | 5 | 63.3% | 13.3% | 34,626 |

Availability measures whether the retrieved union contains a frozen alternative for each reference unit. Correctly cited evidence requires an active emitted claim for the same reading, facet, and value with an acceptable citation path. Both are mean evidence completeness over cases with reference support. All eight historical citation segments passed coordinate and metadata checks across the three method runs. All eight corresponding assertions matched the reference evidence. These small denominators reflect the interpreter's high abstention rate.

| Method | Search median / p95 ms | Interpretation median / p95 ms | Process peak RSS MiB |
|---|---:|---:|---:|
| Wider keyword | 3.5 / 4.5 | 11.1 / 33.4 | 593 |
| Source-aware hybrid | 13.9 / 14.9 | 10.7 / 18.3 | 700 |
| Adaptive hybrid | 24.9 / 29.3 | 9.4 / 15.9 | 700 |

Each timing stage used 60 warm observations. Search includes reconstruction and excludes the shared query batch and interpretation. The query batch took 157.8 ms. Process peak RSS includes corpus validation, local index opening, search, and interpretation.

The controlled suite classified 13/14 cases correctly. It retained six of seven supported cases, classified every controlled partial, ambiguous, contradictory and unsupported case correctly, and matched 15/15 citation segments and 14/14 emitted claims. The missed support used “have implemented,” which the explicit grammar did not recognize. All four controlled multi-facet cases passed. All six historical multi-facet cases were missed by every comparator.

Two historical contradictions had both annotated evidence units in the returned context for all comparators. The interpreter still abstained on each. It also missed retrieved colloquial instructions and longer completion statements with Markdown emphasis and qualifications. Other cases lacked an acceptable proof span in the top five windows. The archived results distinguish those retrieval misses from extraction misses. The historical benchmark gives a better account of the current parser's limitations than the controlled cases.

## Replay

The frozen cases, judgment paths, code hashes, query matrix, per-method reports, and replay receipt reside in `/run/media/deck/WD5T/data_archive/project_data/cics-cited-claims-2026-12-09`. The preceding evidence pilot supplies the corpus and dense index. Dense search opens a scratch copy. The evaluation runs from the CICS checkout using the permanent offline runtime.

```bash
archive=/run/media/deck/WD5T/data_archive
pilot="$archive/project_data/cics-evidence-sufficiency-2026-12-09"
claims="$archive/project_data/cics-cited-claims-2026-12-09"
py="$archive/runtimes/cics-semantic-work/python312/bin/python3.12"
run=$(mktemp -d /tmp/cics-claim-replay.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1
sha256sum --quiet -c "$claims/evaluation-code.sha256"
"$py" tools/claim_interpreter_eval.py encode --bundle "$pilot" --freeze "$claims/freeze" --out "$run/encoded"
"$py" tools/claim_interpreter_eval.py controlled --bundle "$pilot" --freeze "$claims/freeze" --out "$run/controlled.json"
for method in keyword_wide hybrid_source hybrid_adaptive; do
    "$py" tools/claim_interpreter_eval.py evaluate --bundle "$pilot" --freeze "$claims/freeze" \
        --encoded "$run/encoded" --method "$method" --out "$run/$method.json"
done
```

The next checkpoint is to expand clause recognition and resolve short replies and status corrections on development-only examples, then evaluate a newly frozen benchmark with a separate reviewer. Include realistic completion reports and authenticated observations, plus alternate proof paths and multi-part questions.
