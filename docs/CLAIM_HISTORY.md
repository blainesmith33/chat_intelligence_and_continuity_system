# Reply-linked historical claim interpretation

CICS accepts a structured question with named readings and one or more required facets per reading. Each facet specifies the subject and the kind of assertion needed. The returned assessment classifies the cited evidence as supported, partial, ambiguous, contradictory, or unsupported. Wider keyword, source-aware hybrid, and adaptive hybrid still use the RAGS retrieval infrastructure.

## Interpretation and citation rules

- Direct requests and commands use the speaker's role. An assistant imperative can recommend an action. User replies such as “do it” and “go ahead” can supply instruction or authorization when the cited conversation establishes what they refer to. Bare assent requires a clear request for permission. Conditional, quoted, and unresolved references are handled conservatively.
- Reply resolution uses the canonical graph when caller-supplied graph nodes are available, and canonical parent-message IDs otherwise. It can traverse structural nodes and preserved internal assistant turns to find the preceding visible message. A reply-dependent claim requires exact spans for both turns and a unique antecedent in the same section. The claim retains its own assertion citation separately from its supporting citations.
- The interpreter distinguishes implementation reports, reported completion, partial implementation, and outstanding blockers. Speaker reports retain their reported status even when they say verification succeeded. Verified completion requires a returned canonical execution-output record with a scoped check, command or test, zero exit status, and success result.
- An incompatible value conflicts when it belongs to the same section and an ancestor or the same message. Incompatible values across scopes or sibling branches are ambiguous. A revision can supersede an earlier assertion in the current view. A recognized state transition also keeps the obsolete assertion in the superseded history without treating the two stages as a contradiction. Historical comparisons can request `current=False` to inspect explicit disagreements.
- Independently required facets need independently cited evidence. By default a complete multi-facet reading needs support on one lineage and in the same section. A caller can explicitly allow cross-scope composition via `ClaimReading.allow_cross_scope`. This allows intentional cross-source questions while keeping unrelated facts from filling parts of a single narrative.
- Returned chunks must reconstruct from original content at verified canonical offsets. Cited segments retain conversation and message identity, speaker role, chronology, language, section, source locator, and content hash. The scorer allows alternative paths and paths made from multiple spans. Each path must support the same reading, facet, and value.

```python
from cics.claim_interpreter import ClaimFacet, ClaimKind, ClaimReading, interpret_claims

claim = ClaimReading(
    "migration",
    (
        ClaimFacet("authorized", ("archive migration",), ClaimKind.AUTHORIZATION),
        ClaimFacet("implemented", ("archive migration",), ClaimKind.IMPLEMENTATION),
    ),
    documents=(document_id,),
)
result = interpret_claims(
    (claim,),
    (chunk for hit in hits for chunk in hit.context),
    messages=canonical_messages_by_id,
    graph_nodes=canonical_graph_nodes,
)
```

## Development evidence and fresh benchmark

Development fixtures cover ordinary commands, short replies, Markdown status statements, corrections through preserved graph nodes, branch alternatives, incomplete coverage, and multiple required facets. The earlier 20 historical questions served as diagnostics. Source-aware hybrid went from 8/20 to 13/20 correct, accepted 5/7 supported questions compared with 3/7 previously, and made zero false acceptances in both runs. The former two historical contradiction cases yielded one recognized conflict. The diagnostic run contributed to development and has no independent validation standing.

After development, the interpreter and evaluation files were hashed. A fresh 21-question historical benchmark was then authored, compiled to canonical source coordinates, and frozen before query encoding or retrieval. Its 11 conversations came from the same sealed 75-conversation corpus and had no overlap with conversations adjudicated in the preceding two benchmarks. It covers 13 supported, three partial, three unsupported, one ambiguous, and one contradictory case. Three cases include annotated supersession edges. The same author supplied the question plans, scopes, and evidence judgments. Separate adjudication was unavailable. The bundle includes a procedure for blind adjudication, including review of whether the annotated contradiction is better explained by a change in scope.

## Fresh historical results

| Method | Labels correct | Supported accepted / 13 | False rejected / 13 | False accepted / 8 | Wrong labels with missing evidence | Wrong labels with evidence available |
|---|---:|---:|---:|---:|---:|---:|
| Wider keyword | 7/21 | 3 | 10 | 0 | 1 | 13 |
| Source-aware hybrid | 7/21 | 3 | 10 | 0 | 1 | 13 |
| Adaptive hybrid | 6/21 | 3 | 10 | 0 | 2 | 13 |

Every comparator missed the single annotated disagreement and all three supersession edges. All comparators missed the short reply whose antecedent was a long operational plan. Wider keyword and source-aware hybrid correctly handled one of five multi-facet cases. Adaptive hybrid missed all five. Each method labeled one supported case correctly while omitting an antecedent from the citation path. False acceptance in the table measures label errors, so citation omissions are reported separately.

| Method | Mean evidence retrieved | Mean evidence cited | Valid citation segments | Reference-backed active assertions | Mean context codepoints |
|---|---:|---:|---:|---:|---:|
| Wider keyword | 94.4% | 16.7% | 6/6 | 4/6 | 53,859 |
| Source-aware hybrid | 94.4% | 16.7% | 6/6 | 4/6 | 38,393 |
| Adaptive hybrid | 88.9% | 11.1% | 5/5 | 3/5 | 37,793 |

Evidence completeness is the mean fraction of frozen evidence units covered in cases with annotated units. Reference backing requires at least one complete annotated path for an assertion. The annotated paths can omit valid alternatives, which a blinded reviewer can add in a separate receipt. An error counts as retrieval-limited when its context lacks a full annotated evidence path. When all annotated evidence is present, the reported limitation is the interpreter or structured plan.

| Method | Warm search median / p95 ms | Interpretation median / p95 ms | Process peak RSS MiB |
|---|---:|---:|---:|
| Wider keyword | 3.6 / 4.9 | 28.9 / 50.9 | 606 |
| Source-aware hybrid | 13.5 / 14.9 | 21.9 / 36.7 | 713 |
| Adaptive hybrid | 25.7 / 29.5 | 21.0 / 40.4 | 712 |

The comparators used five result windows, candidate depth 80, and 63 warm observations per timing stage. Context size counts codepoints in unique chunk records per question. Search includes context reconstruction. Interpretation includes graph lookup and provenance checks. Peak process RSS includes corpus validation and local index opening. The existing BGE runtime encoded the single shared query batch in 131 ms.

The results identify a coverage problem even when retrieval supplies the annotated evidence. Rule-based clause extraction still misses implicit subjects in longer messages, qualified status across clauses, and historical directions withdrawn across multiple turns. Exact subject aliases and supplied question plans limit the results' applicability to free-form questions. There were too few adjudicated disagreements, supersessions, or supported emissions to conclude that false acceptance is rare in broader use. The existing pilot chunk selection covers the active branch, so sibling-branch behavior is tested through controlled canonical fixtures.

## Replay and review

The private bundle is `/run/media/deck/WD5T/data_archive/project_data/cics-claim-history-2026-12-09`. It includes the frozen question plans, exact evidence paths, supersession edges, review guide, code hashes, original and repeated reports, query matrices, runtime receipt, and regression logs. The SHA-256 of `freeze/SHA256SUMS` is `182ffea1bdac0ddda9b40af0e657f13a4f9fa2a68c2ced12ddeebfe25c0a223c`. The previous pilot supplies the sealed chunk manifests and local vector index. Evaluation opens a scratch copy of that index. The repeat matched the full query matrix and all 315 ranked contexts, labels, and evidence scores. Timings and RSS are recorded for each run.

Run from the CICS checkout at this implementation checkpoint.

```bash
archive=/run/media/deck/WD5T/data_archive
pilot="$archive/project_data/cics-evidence-sufficiency-2026-12-09"
history="$archive/project_data/cics-claim-history-2026-12-09"
py="$archive/runtimes/cics-semantic-work/python312/bin/python3.12"
run=$(mktemp -d /tmp/cics-history-replay.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1
(cd "$history" && sha256sum --quiet -c SHA256SUMS)
sha256sum --quiet -c "$history/evaluation-code.sha256"
"$py" tools/claim_history_eval.py encode --bundle "$pilot" --freeze "$history/freeze" --out "$run/encoded"
cmp "$history/encoded/queries.npy" "$run/encoded/queries.npy"
for method in keyword_wide hybrid_source hybrid_adaptive; do
    "$py" tools/claim_history_eval.py evaluate --bundle "$pilot" --freeze "$history/freeze" \
        --encoded "$run/encoded" --method "$method" --out "$run/$method.json"
done
```

For separate adjudication, start with `freeze/REVIEW_GUIDE.md` and the sealed sources before opening the predictions. Develop longer reply chains, explicit evidence requirements for supersession, and qualified status reports with new development fixtures. After using the present historical cases for diagnosis, freeze a different benchmark to test those changes.
