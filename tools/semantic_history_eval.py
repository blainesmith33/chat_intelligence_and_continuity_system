"""Evaluate semantic shadow infrastructure on frozen history.

This harness measures infrastructure compatibility and replay,
not semantic accuracy. The adapter explicitly abstains.
"""

import argparse
import json
import resource
import statistics
from collections import Counter
from pathlib import Path
from time import perf_counter

from cics.claim_interpreter import interpret_claims
from cics.semantic_candidates import (
    AbstentionReason,
    CandidateAbstention,
    CandidateBatch,
)
from cics.semantic_integration import (
    interpret_claims_with_shadow,
)
from cics.semantic_records import (
    EvaluationRecordStore,
    verify_replay,
)
from cics.semantic_shadow import ShadowStatus

from claim_history_eval import _relationship_score
from claim_interpreter_eval import _plans, _score
from evidence_pilot_build import read, rows, verify_freeze


class HistoricalAbstentionAdapter:
    """Produce no unsupported semantic assertions."""

    def propose(self, request):
        return CandidateBatch(
            request_digest=request.digest,
            backend_id="cics.history-abstention.v1",
            abstentions=tuple(
                CandidateAbstention(
                    reading=reading.name,
                    facet=facet.name,
                    reason=(
                        AbstentionReason.UNCERTAIN_ENTAILMENT
                    ),
                    detail=(
                        "Infrastructure evaluation only; "
                        "semantic inference disabled."
                    ),
                )
                for reading in request.readings
                for facet in reading.facets
            ),
        )


def percentile95(values):
    ordered = sorted(values)
    index = (95 * len(ordered) + 99) // 100 - 1
    return ordered[index]


def evaluate(corpus, history, output, strategy="original"):
    frozen = history / "freeze"
    verify_freeze(frozen)

    manifest = read(
        corpus / "chunks_manifest.meta.json"
    )

    freeze = read(frozen / "frozen-at.json")

    if (
        manifest["manifest_hash"]
        != freeze["chunk_manifest_hash"]
    ):
        raise ValueError("Frozen corpus mismatch")

    questions = read(frozen / "questions.json")
    judgments = read(frozen / "judgments.json")
    relationships = read(frozen / "supersession.json")

    graph = rows(
        corpus / "graph_nodes_manifest.jsonl"
    )

    messages = {
        item["message_id"]: item
        for item in rows(
            corpus / "messages_manifest.jsonl"
        )
    }

    chunks = {
        item["chunk_id"]: item
        for item in rows(
            corpus / "chunks_manifest.jsonl"
        )
    }

    output.mkdir(mode=0o700, exist_ok=False)

    store = EvaluationRecordStore(
        output / "records"
    )

    cases = []
    timings = []
    replay_timings = []

    methods = (
        "keyword_wide",
        "hybrid_source",
        "hybrid_adaptive",
    )

    for method in methods:
        sealed_results = read(
            history / "reports" / f"{method}.json"
        )["results"]

        for question, sealed in zip(
            questions, sealed_results, strict=True,
        ):
            identifier = question["id"]

            if identifier != sealed["id"]:
                raise ValueError("Case alignment mismatch")

            context = {
                key: chunks[key]
                for _, window in sealed["ranked_context"]
                for key in window
            }

            readings = _plans(question)

            baseline = interpret_claims(
                readings,
                context.values(),
                messages=messages,
                graph_nodes=graph,
                current=question["current"],
            )

            score = _score(
                baseline,
                judgments[identifier],
                context,
                messages,
                question,
            )

            edges = _relationship_score(
                baseline,
                relationships[identifier],
            )

            for key in ("expected", "predicted"):
                edges[key] = [
                    list(edge) for edge in edges[key]
                ]

            score["supersession"] = edges

            differences = sorted(
                key for key in sealed
                if key not in {
                    "ranked_context", "failure_reason",
                }
                and score[key] != sealed[key]
            )

            if differences:
                raise ValueError(
                    f"Baseline mismatch: {method} "
                    f"{identifier}: {differences}"
                )

            arguments = {
                "readings": readings,
                "retrieved_chunks": tuple(
                    context.values()
                ),
                "question": question["query"],
                "messages": messages,
                "indexed_chunks": tuple(chunks.values()),
                "graph_nodes": graph,
                "current": question["current"],
                "adapter": HistoricalAbstentionAdapter(),
                "selection_strategy": strategy,
            }

            start = perf_counter()

            result = interpret_claims_with_shadow(
                **arguments
            )

            elapsed = (
                perf_counter() - start
            ) * 1000

            timings.append(elapsed)

            if result.effective_result != baseline:
                raise ValueError(
                    "Shadow changed effective baseline"
                )

            saved = store.save(result)
            record = store.load(saved.digest)

            entry = {
                "method": method,
                "id": identifier,
                "status": result.receipt.status.value,
                "baseline_preserved": True,
                "record_digest": saved.digest,
                "record_bytes": saved.size,
                "retrieved_chunks": len(context),
                "execution_ms": elapsed,
                "replay_verified": False,
            }

            if result.context is not None:
                envelope = result.context.envelope

                entry.update({
                    "added_chunks": len(
                        result.context.added_chunk_ids
                    ),
                    "evidence_spans": len(
                        envelope.spans
                    ),
                    "evidence_codepoints": (
                        envelope.codepoints
                    ),
                    "omitted_spans": len(
                        envelope.omitted_handles
                    ),
                    "truncated": envelope.truncated,
                })

            if (
                result.receipt.status
                is ShadowStatus.COMPLETED
            ):
                if any(
                    finding.blocking
                    for finding in result.validation.findings
                ):
                    raise ValueError(
                        "Blocking historical validation finding"
                    )

                if result.batch.candidates:
                    raise ValueError(
                        "Abstention adapter emitted claims"
                    )

                arguments["adapter"] = (
                    store.recorded_adapter(
                        saved.digest,
                        expected_request_digest=(
                            result.request.digest
                        ),
                    )
                )

                start = perf_counter()

                replay = interpret_claims_with_shadow(
                    **arguments
                )

                replay_ms = (
                    perf_counter() - start
                ) * 1000

                replay_timings.append(replay_ms)

                verify_replay(record, replay)

                entry["replay_verified"] = True
                entry["replay_ms"] = replay_ms

            cases.append(entry)

            # Persist progress after every completed case.
            with (output / "cases.jsonl").open(
                "a", encoding="utf-8",
            ) as stream:
                stream.write(
                    json.dumps(
                        entry,
                        sort_keys=True,
                        allow_nan=False,
                    ) + "\n"
                )

        print(
            f"{method}: "
            f"{len(sealed_results)} cases processed",
            flush=True,
        )

    summary = {
        "selection_strategy": strategy,
        "questions": len(questions),
        "contexts": len(cases),
        "statuses": dict(
            Counter(c["status"] for c in cases)
        ),
        "baseline_preserved": sum(
            c["baseline_preserved"] for c in cases
        ),
        "verified_records": len(cases),
        "verified_replays": sum(
            c["replay_verified"] for c in cases
        ),
        "contexts_expanded": sum(
            c.get("added_chunks", 0) > 0
            for c in cases
        ),
        "added_chunks": sum(
            c.get("added_chunks", 0)
            for c in cases
        ),
        "truncated_contexts": sum(
            c.get("truncated", False)
            for c in cases
        ),
        "omitted_spans": sum(
            c.get("omitted_spans", 0)
            for c in cases
        ),
        "unique_records": len(
            list(store.root.glob("*.json"))
        ),
        "storage_bytes": sum(
            p.stat().st_size
            for p in store.root.glob("*.json")
        ),
        "execution_median_ms": round(
            statistics.median(timings), 2
        ),
        "execution_p95_ms": round(
            percentile95(timings), 2
        ),
        "replay_median_ms": (
            round(statistics.median(replay_timings), 2)
            if replay_timings else None
        ),
        "peak_rss_mib": round(
            resource.getrusage(
                resource.RUSAGE_SELF
            ).ru_maxrss / 1024,
            2,
        ),
        "semantic_accuracy_evaluated": False,
    }

    with (output / "summary.json").open(
        "x", encoding="utf-8",
    ) as stream:
        json.dump(
            summary,
            stream,
            indent=2,
            sort_keys=True,
        )
        stream.write("\n")

    print(json.dumps(summary, indent=2))

    if len(cases) != 63:
        raise ValueError("Incomplete historical cohort")

    if summary["verified_replays"] != len(cases):
        raise ValueError(
            "Historical shadow failures require review"
        )

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    for name in ("corpus", "history", "output"):
        parser.add_argument(
            f"--{name}",
            type=Path,
            required=True,
        )

    parser.add_argument(
        "--strategy",
        choices=("original", "normalized"),
        default="original",
    )

    args = parser.parse_args()

    evaluate(
        args.corpus,
        args.history,
        args.output,
        strategy=args.strategy,
    )
