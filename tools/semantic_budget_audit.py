"""Measure proof coverage at each semantic context boundary."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from cics.semantic_records import EvaluationRecordStore
from evidence_pilot_build import read, rows, verify_freeze


def coverage(spans):
    grouped = defaultdict(list)

    for span in spans:
        grouped[span["message_id"]].append((
            span["start_offset"],
            span["end_offset"],
        ))

    merged = {}

    for identifier, intervals in grouped.items():
        result = []

        for start, end in sorted(intervals):
            if result and start <= result[-1][1]:
                result[-1][1] = max(
                    result[-1][1], end,
                )
            else:
                result.append([start, end])

        merged[identifier] = result

    return merged


def contains(index, reference):
    return any(
        start <= reference["start"]
        and end >= reference["end"]
        for start, end in index.get(
            reference["message_id"], ()
        )
    )


def count_units(index, judgment):
    return sum(
        any(
            all(
                contains(index, reference)
                for reference in path
            )
            for path in unit["alternatives"]
        )
        for unit in judgment["units"]
    )


def chunk_coverage(identifiers, chunks):
    return coverage(
        span
        for identifier in identifiers
        for span in chunks[identifier]["source_spans"]
    )


def audit(corpus, history, evaluation):
    frozen = history / "freeze"
    verify_freeze(frozen)

    judgments = read(frozen / "judgments.json")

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
        envelope = context["envelope"]

        ranked = context["ranked_chunk_ids"]
        added = context["added_chunk_ids"]

        ranked_index = chunk_coverage(
            ranked, chunks,
        )

        expanded_index = chunk_coverage(
            ranked + added, chunks,
        )

        admitted_index = coverage(
            span["citation"]
            for span in envelope["spans"]
        )

        judgment = judgments[entry["id"]]

        gold = len(judgment["units"])

        ranked_units = count_units(
            ranked_index, judgment,
        )

        expanded_units = count_units(
            expanded_index, judgment,
        )

        admitted_units = count_units(
            admitted_index, judgment,
        )

        if not (
            0 <= ranked_units <= expanded_units <= gold
            and 0 <= admitted_units <= expanded_units
        ):
            raise ValueError(
                "Inconsistent evidence coverage"
            )

        admitted_chunks = {
            span["citation"]["chunk_id"]
            for span in envelope["spans"]
        }

        cases.append({
            "method": entry["method"],
            "id": entry["id"],
            "gold_units": gold,
            "ranked_units": ranked_units,
            "expanded_units": expanded_units,
            "admitted_units": admitted_units,
            "expansion_gain": (
                expanded_units - ranked_units
            ),
            "budget_loss": (
                expanded_units - admitted_units
            ),
            "added_chunks": len(added),
            "admitted_added_chunks": sum(
                identifier in admitted_chunks
                for identifier in added
            ),
            "admitted_spans": len(envelope["spans"]),
            "omitted_spans": len(
                envelope["omitted_handles"]
            ),
            "codepoints": entry["evidence_codepoints"],
        })

    if len(cases) != 63:
        raise ValueError("Incomplete cohort")

    return cases


def summarize(cases):
    totals = {
        key: sum(case[key] for case in cases)
        for key in (
            "gold_units",
            "ranked_units",
            "expanded_units",
            "admitted_units",
            "expansion_gain",
            "budget_loss",
            "added_chunks",
            "admitted_added_chunks",
            "admitted_spans",
            "omitted_spans",
        )
    }

    totals["cases"] = len(cases)

    totals["cases_losing_proof"] = sum(
        case["budget_loss"] > 0
        for case in cases
    )

    totals["complete_ranked"] = sum(
        case["gold_units"] > 0
        and case["ranked_units"] == case["gold_units"]
        for case in cases
    )

    totals["complete_expanded"] = sum(
        case["gold_units"] > 0
        and case["expanded_units"] == case["gold_units"]
        for case in cases
    )

    totals["complete_admitted"] = sum(
        case["gold_units"] > 0
        and case["admitted_units"] == case["gold_units"]
        for case in cases
    )

    return totals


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

    cases = audit(
        args.corpus,
        args.history,
        args.evaluation,
    )

    summary = summarize(cases)

    report = {
        "summary": summary,
        "methods": {
            method: summarize([
                case for case in cases
                if case["method"] == method
            ])
            for method in sorted({
                case["method"] for case in cases
            })
        },
        "cases": cases,
    }

    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")

    print("\n=== PROOF COVERAGE ===")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\n=== CASES LOSING PROOF ===")

    for case in cases:
        if case["budget_loss"]:
            print(
                case["method"],
                case["id"],
                f"lost={case['budget_loss']}",
            )
