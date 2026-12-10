"""Compare question-aware evidence ordering strategies."""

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
from cics.semantic_selection import (
    STRATEGIES, order_chunks, terms,
)

from evidence_pilot_build import read, rows, verify_freeze
from semantic_budget_audit import coverage, count_units




BUDGETS = (8000, 16000, 32000)






def evaluate(corpus, history, evaluation):
    frozen = history / "freeze"
    verify_freeze(frozen)

    questions = {
        item["id"]: item
        for item in read(frozen / "questions.json")
    }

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

        question = questions[entry["id"]]["query"]
        judgment = judgments[entry["id"]]

        for strategy in STRATEGIES:
            start = perf_counter()

            ordered = order_chunks(
                question, selected, strategy
            )

            ordering_ms = (
                perf_counter() - start
            ) * 1000

            for budget in BUDGETS:
                start = perf_counter()

                envelope = build_evidence_envelope(
                    ordered,
                    messages=messages,
                    limits=EvidenceLimits(
                        max_spans=128,
                        max_codepoints=budget,
                    ),
                )

                elapsed = (
                    perf_counter() - start
                ) * 1000

                if (
                    strategy == "original"
                    and budget == 16000
                    and envelope.digest
                    != context["envelope"]["digest"]
                ):
                    raise ValueError(
                        "Baseline envelope mismatch"
                    )

                index = coverage(
                    {
                        "message_id":
                            span.citation.message_id,
                        "start_offset":
                            span.citation.start_offset,
                        "end_offset":
                            span.citation.end_offset,
                    }
                    for span in envelope.spans
                )

                cases.append({
                    "method": entry["method"],
                    "id": entry["id"],
                    "strategy": strategy,
                    "budget": budget,
                    "gold_units": len(
                        judgment["units"]
                    ),
                    "proof_units": count_units(
                        index, judgment
                    ),
                    "codepoints": envelope.codepoints,
                    "spans": len(envelope.spans),
                    "omitted": len(
                        envelope.omitted_handles
                    ),
                    "ordering_ms": ordering_ms,
                    "envelope_ms": elapsed,
                    "envelope_digest": envelope.digest,
                })

    expected = 63 * len(STRATEGIES) * len(BUDGETS)

    if len(cases) != expected:
        raise ValueError("Incomplete evaluation")

    return cases


def summarize(cases):
    summary = []

    baseline = {
        (c["method"], c["id"], c["budget"]): c
        for c in cases
        if c["strategy"] == "original"
    }

    for budget in BUDGETS:
        for strategy in STRATEGIES:
            cohort = [
                c for c in cases
                if c["budget"] == budget
                and c["strategy"] == strategy
            ]

            changes = [
                c["proof_units"]
                - baseline[
                    c["method"], c["id"], budget
                ]["proof_units"]
                for c in cohort
            ]

            summary.append({
                "budget": budget,
                "strategy": strategy,
                "proof_units": sum(
                    c["proof_units"] for c in cohort
                ),
                "complete": sum(
                    c["gold_units"] > 0
                    and c["proof_units"]
                    == c["gold_units"]
                    for c in cohort
                ),
                "improved": sum(
                    change > 0 for change in changes
                ),
                "regressed": sum(
                    change < 0 for change in changes
                ),
                "mean_codepoints": round(
                    statistics.mean(
                        c["codepoints"] for c in cohort
                    )
                ),
                "median_ms": round(
                    statistics.median(
                        c["ordering_ms"]
                        + c["envelope_ms"]
                        for c in cohort
                    ), 2
                ),
            })

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    for name in (
        "corpus", "history", "evaluation", "output"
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

    for budget in BUDGETS:
        print(f"\nBudget: {budget} characters")
        print("Strategy / Proof / Gains / Losses")

        for result in summary:
            if result["budget"] == budget:
                print(
                    result["strategy"],
                    result["proof_units"],
                    result["improved"],
                    result["regressed"],
                    sep=" / ",
                )

    print(f"\nTotal evaluations: {len(cases)}")
