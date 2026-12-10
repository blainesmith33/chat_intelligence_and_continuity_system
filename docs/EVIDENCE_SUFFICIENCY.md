# Bounded evidence-sufficiency evaluation

CICS can assess explicit claims from an interpreter or reviewer through [assess_evidence](../src/cics/evidence.py). The caller supplies the question's required facets, plausible readings, and claims with citations into returned canonical chunks. Each citation resolves to an original message and exact Unicode offsets. A claim's citations stay within one conversation and section. The assessment retains the original citations, missing requirements and conflicting claims.

| Status | Criteria |
|---|---|
| Supported | One scoped reading is settled. Every required facet has cited support and its active claims agree. |
| Partial | At least one facet is evidenced. A required facet or the scope choice remains open. |
| Unsupported | The returned material contains no validated claim for any required facet. |
| Ambiguous | Cited claims support multiple readings of the question. |
| Contradictory | Within a reading, incompatible active values address the same required facet. |

A correction may explicitly supersede a claim for the same reading and facet when its source is later and from the same conversation and section. Both claims remain in the assessment record. A later timestamp alone does not withdraw an older statement. Historical comparison questions can retain both statements to show disagreement. The assessment checks the citations and combines the submitted interpretations. An interpreter still needs to establish what each passage means and normalize equivalent values.

## Frozen benchmark

The benchmark contains 20 new questions, four in each category above. Questions came from seven conversations that served as distractors in the previous 50-conversation pilot. The author read the source messages to define exact evidence spans before running retrieval. The freeze records the questions, judgments, criteria, corpus selection, and file hashes. The same frozen query vectors, top-five window budget, and candidate depth of 80 apply at both corpus sizes.

The larger corpus retains the 50 original conversations and adds 25 from three metadata-based conversation length bands. The previous pilot built 4,174 chunks, spent 222 seconds embedding, peaked at about 1.12 GiB for embedding, and used about 70 MB of core persistent storage. An additional 25 conversations increased search competition while fitting the machine's eight available CPUs, roughly 8 GiB available memory, and archive space. Existing passage vectors were kept byte-identical by chunk ID. The extension verified 6,012 Qdrant points after reopening, including 1,838 new vectors from 2,583 windows. It used 23.2 seconds for canonical corpus build, 178.3 seconds for embedding and model loading, and 4.9 seconds for index build and reopen verification. Peak build RSS was 1.16 GiB, with 90.7 MB of generated files.

## Retrieval and evidence availability

Completeness measures the fraction of predeclared evidence groups found in the union of the top five results, averaged over the 16 questions with some source evidence. Missing facets on partial questions stay in the denominator. Context counts unique returned chunks per question. Search timing is warm, includes context reconstruction, and uses the same precomputed question batch. Each measurement uses 60 searches per method and size. Process peak RSS includes validation, index opening, and evaluation. Standalone interactive BGE encoding took 7.6 ms median and 9.8 ms p95.

| Conversations | Method | Complete supported | Mean completeness | Mean best-window completeness | Mean context codepoints | Search median / p95 ms | Peak RSS MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 50 | Wider keyword | 4/4 | 69.8% | 66.7% | 33,004 | 2.5 / 3.2 | 419 |
| 50 | Source-aware hybrid | 4/4 | 69.8% | 66.7% | 29,194 | 10.9 / 11.9 | 494 |
| 50 | Adaptive hybrid | 4/4 | 69.8% | 69.8% | 25,382 | 22.3 / 27.4 | 494 |
| 75 | Wider keyword | 4/4 | 69.8% | 66.7% | 41,566 | 3.3 / 4.6 | 593 |
| 75 | Source-aware hybrid | 4/4 | 69.8% | 66.7% | 32,397 | 15.1 / 16.4 | 699 |
| 75 | Adaptive hybrid | 4/4 | 72.9% | 72.9% | 27,270 | 26.1 / 31.2 | 699 |

All six runs recovered the complete supported evidence for four questions, the available partial evidence for four, both readings for two ambiguous questions, and both accounts for three contradictory questions under the frozen span judgments. The 75-conversation adaptive run retrieved the user's Rust acquisition update on the fourth contradictory question and missed the original completion claim. All methods missed the frozen proof spans for the documentation-count referent and the website-hostname referent. In post-run inspection, an adaptive result contained a later summary giving both documentation counts. The frozen metric gave credit only for the predeclared terminal excerpts. A second adjudicator and alternate-span review would make the next benchmark less sensitive to that choice.

## Automatic acceptance screens

The hit-only baseline accepted every question. The topical screen uses overlap of query terms with a returned window. The structured screen checks topical coverage along with generic field and format cues within one conversation and section. It routes explicit requests to compare accounts and matches spanning multiple qualifying scopes to review. It does not consume the private judgments or use a similarity-score threshold.

| Screen | Supported retained | Unsupported rejected | False rejections | False acceptances among 16 non-supported cases |
|---|---:|---:|---:|---:|
| Any ranked hit | 4/4 | 0/4 | 0 | 16 |
| Topical | 4/4 | 4/4 | 0 | 7–9 |
| Structured | 4/4 | 4/4 | 0 | 3–4 |

The structured screen accepted three ambiguous questions at both sizes regardless of retrieval method. At 75 conversations, wider keyword also let through a partially supported deployment question that asked for a verified HTTP status after a proposed fix. Field-shaped text can describe a suggestion, an earlier check, or another interpretation. These fixed screens are experimental. The canonical assessment uses explicit interpreted claims and source spans. The span-scored benchmark measures the availability of the frozen evidence rather than automated interpretation accuracy. The test set is small and judgment came from one reviewer.

## Replay

The private bundle is `/run/media/deck/WD5T/data_archive/project_data/cics-evidence-sufficiency-2026-12-09`. Its `freeze/` directory has the authored cases, question plans, expected claims, exact proof spans, resource selection, and manifest hashes. The bundle also contains the build receipt, per-query reports, code hashes, and the replay verification receipt. The tools read the prior pilot in place and use fresh storage for generated artifacts.

A second run matched all six reports across the 600 ranked contexts, including scores, span coordinates, evidence decisions, and screen decisions. The timing and memory readings were measured separately on each run.

From the CICS checkout, run the following with the permanent Python 3.12 runtime.

```bash
archive=/run/media/deck/WD5T/data_archive
bundle="$archive/project_data/cics-evidence-sufficiency-2026-12-09"
py="$archive/runtimes/cics-semantic-work/python312/bin/python3.12"
run=$(mktemp -d /tmp/cics-evidence-replay.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1
sha256sum --quiet -c "$bundle/evaluation-code.sha256"
"$py" tools/evidence_pilot_build.py --archive "$archive" --freeze "$bundle/freeze" --out "$run/expanded"
for size in 50 75; do
    for method in keyword_wide hybrid_source hybrid_adaptive; do
        "$py" tools/evidence_pilot_eval.py --archive "$archive" --freeze "$bundle/freeze" \
            --expanded "$run/expanded" --size "$size" --method "$method" --out "$run/$size-$method.json"
    done
done
"$py" tools/evidence_pilot_eval.py --archive "$archive" --freeze "$bundle/freeze" \
    --encode-only --out "$run/singleton-encoding.json"
```

The next checkpoint is to evaluate an interpreter that turns retrieved passages into cited claims, verifies that statuses represent observed events, and keeps plausible scope choices visible. Use development fixtures to improve that interpreter and freeze another independently reviewed set before measuring it. Retain wider keyword as a comparison.
