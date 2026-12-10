"""Measure evidence coverage under controlled budget changes."""

import argparse
import json
import statistics
from pathlib import Path
from time import perf_counter

from cics.semantic_evidence import (
    EvidenceLimits,
    build_evidence_envelope,
)
from cics.semantic_records import EvaluationRecordStore

from evidence_pilot_build import read, rows, verify_freeze
from semantic_budget_audit import coverage, count_units


CONFIGURATIONS = (
    (64, 8000),
    (128, 8000),
    (64, 16000),
    (128, 16000),
    (256, 16000),
    (128, 32000),
    (256, 32000),
    (256, 64000),
    (512, 128000),
)


def evaluate(corpus, history, evaluation):
    frozen = history / "freeze"
    verify_freeze(frozen)

    judgments = read(frozen / "judgments.json")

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

    store = EvaluationRecordStore(
        evaluation / "records"
    )

    cases = []

    for entry in rows(evaluation / "cases.jsonl"):
        record = store.load(entry["record_digest"])
        context = record["shadow"]["context"]

        ranked = context["ranked_chunk_ids"]
        added = context["added_chunk_ids"]

        selected = tuple(
            chunks[key] for key in ranked + added
        )

        judgment = judgments[entry["id"]]

        for max_spans, max_codepoints in CONFIGURATIONS:
            limits = EvidenceLimits(
                max_spans=max_spans,
                max_codepoints=max_codepoints,
            )

            start = perf_counter()

            envelope = build_evidence_envelope(
                selected,
                messages=messages,
                limits=limits,
            )

            elapsed = (
                perf_counter() - start
            ) * 1000

            index = coverage(
                {
                    "message_id": span.citation.message_id,
                    "start_offset": span.citation.start_offset,
                    "end_offset": span.citation.end_offset,
                }
                for span in envelope.spans
            )

            admitted_chunks = {
                span.citation.chunk_id
                for span in envelope.spans
            }

            if (max_spans, max_codepoints) == (128, 16000):
                if (
                    envelope.digest
                    != context["envelope"]["digest"]
                ):
                    raise ValueError(
                        "Original envelope replay mismatch"
                    )

            cases.append({
                "method": entry["method"],
                "id": entry["id"],
                "max_spans": max_spans,
                "max_codepoints": max_codepoints,
                "gold_units": len(judgment["units"]),
                "admitted_units": count_units(
                    index, judgment,
                ),
                "admitted_spans": len(envelope.spans),
                "omitted_spans": len(
                    envelope.omitted_handles
                ),
                "admitted_added_chunks": sum(
                    key in admitted_chunks
                    for key in added
                ),
                "codepoints": envelope.codepoints,
                "truncated": envelope.truncated,
                "elapsed_ms": elapsed,
            })

    if len(cases) != 63 * len(CONFIGURATIONS):
        raise ValueError("Incomplete evaluation")

    return cases


def summarize(cases):
    results = []

    for spans, codepoints in CONFIGURATIONS:
        cohort = [
            case for case in cases
            if case["max_spans"] == spans
            and case["max_codepoints"] == codepoints
        ]

        results.append({
            "max_spans": spans,
            "max_codepoints": codepoints,
            "contexts": len(cohort),
            "proof_units": sum(
                c["admitted_units"] for c in cohort
            ),
            "complete_contexts": sum(
                c["gold_units"] > 0
                and c["admitted_units"] == c["gold_units"]
                for c in cohort
            ),
            "truncated_contexts": sum(
                c["truncated"] for c in cohort
            ),
            "admitted_added_chunks": sum(
                c["admitted_added_chunks"]
                for c in cohort
            ),
            "omitted_spans": sum(
                c["omitted_spans"] for c in cohort
            ),
            "mean_codepoints": round(
                statistics.mean(
                    c["codepoints"] for c in cohort
                )
            ),
            "median_ms": round(
                statistics.median(
                    c["elapsed_ms"] for c in cohort
                ), 2
            ),
        })

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    for name in (
        "corpus", "history", "evaluation", "output",
    ):
        parser.add_argument(
            f"--{name}",
            type=Path,
            required=True,
        )

    args = parser.parse_args()

    cases = evaluate(
        args.corpus,
        args.history,
        args.evaluation,
    )

    summary = summarize(cases)

    with args.output.open("x") as stream:
        json.dump({
            "summary": summary,
            "cases": cases,
        }, stream, indent=2)
        stream.write("\n")

    print("\n=== BUDGET SENSITIVITY ===")
    print("Spans / Characters / Proof / Complete / Truncated")

    for result in summary:
        print(
            result["max_spans"],
            result["max_codepoints"],
            result["proof_units"],
            result["complete_contexts"],
            result["truncated_contexts"],
            sep=" / ",
        )

    print("\n=== EXPANSION ADMISSION ===")
    print("Spans / Characters / Added admitted / Omitted")

    for result in summary:
        print(
            result["max_spans"],
            result["max_codepoints"],
            result["admitted_added_chunks"],
            result["omitted_spans"],
            sep=" / ",
        )

    print(f"\nEvaluated configurations: {len(summary)}")
    print(f"Total context evaluations: {len(cases)}")
