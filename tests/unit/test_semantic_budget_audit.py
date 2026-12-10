"""Evidence coverage diagnostic contract tests."""

from tools.semantic_budget_audit import (
    contains,
    count_units,
    coverage,
    summarize,
)


def span(message, start, end):
    return {
        "message_id": message,
        "start_offset": start,
        "end_offset": end,
    }


def reference(message, start, end):
    return {
        "message_id": message,
        "start": start,
        "end": end,
    }


def test_empty_coverage():
    assert coverage(()) == {}


def test_adjacent_spans_merge():
    index = coverage([
        span("a", 0, 10),
        span("a", 10, 20),
    ])

    assert index == {"a": [[0, 20]]}


def test_overlapping_spans_merge():
    index = coverage([
        span("a", 5, 20),
        span("a", 0, 10),
    ])

    assert index == {"a": [[0, 20]]}


def test_duplicate_spans_merge():
    index = coverage([
        span("a", 0, 10),
        span("a", 0, 10),
    ])

    assert index == {"a": [[0, 10]]}


def test_gap_not_bridged():
    index = coverage([
        span("a", 0, 10),
        span("a", 11, 20),
    ])

    assert not contains(
        index, reference("a", 0, 20)
    )


def test_message_boundaries_preserved():
    index = coverage([
        span("a", 0, 10),
        span("b", 10, 20),
    ])

    assert not contains(
        index, reference("a", 0, 20)
    )


def test_exact_reference_covered():
    index = coverage([span("a", 0, 10)])

    assert contains(
        index, reference("a", 0, 10)
    )


def test_partial_reference_not_covered():
    index = coverage([span("a", 0, 10)])

    assert not contains(
        index, reference("a", 5, 15)
    )


def test_missing_message_not_covered():
    assert not contains(
        {}, reference("missing", 0, 10)
    )


def test_complete_multi_span_proof():
    index = coverage([
        span("a", 0, 10),
        span("b", 0, 10),
    ])

    judgment = {
        "units": [{
            "alternatives": [[
                reference("a", 0, 10),
                reference("b", 0, 10),
            ]]
        }]
    }

    assert count_units(index, judgment) == 1


def test_incomplete_multi_span_proof():
    index = coverage([
        span("a", 0, 10),
    ])

    judgment = {
        "units": [{
            "alternatives": [[
                reference("a", 0, 10),
                reference("b", 0, 10),
            ]]
        }]
    }

    assert count_units(index, judgment) == 0


def test_alternative_proof_path():
    index = coverage([
        span("b", 0, 10),
    ])

    judgment = {
        "units": [{
            "alternatives": [
                [reference("a", 0, 10)],
                [reference("b", 0, 10)],
            ]
        }]
    }

    assert count_units(index, judgment) == 1


def test_multiple_alternatives_count_once():
    index = coverage([
        span("a", 0, 10),
        span("b", 0, 10),
    ])

    judgment = {
        "units": [{
            "alternatives": [
                [reference("a", 0, 10)],
                [reference("b", 0, 10)],
            ]
        }]
    }

    assert count_units(index, judgment) == 1


def test_no_gold_units():
    assert count_units(
        {}, {"units": []}
    ) == 0


def test_independent_proof_units():
    index = coverage([
        span("a", 0, 10),
    ])

    judgment = {
        "units": [
            {
                "alternatives": [
                    [reference("a", 0, 10)]
                ]
            },
            {
                "alternatives": [
                    [reference("b", 0, 10)]
                ]
            },
        ]
    }

    assert count_units(index, judgment) == 1


def test_summary_budget_loss():
    case = {
        "gold_units": 2,
        "ranked_units": 2,
        "expanded_units": 2,
        "admitted_units": 1,
        "expansion_gain": 0,
        "budget_loss": 1,
        "added_chunks": 3,
        "admitted_added_chunks": 1,
        "admitted_spans": 2,
        "omitted_spans": 4,
    }

    result = summarize([case])

    assert result["cases_losing_proof"] == 1
    assert result["complete_ranked"] == 1
    assert result["complete_expanded"] == 1
    assert result["complete_admitted"] == 0
