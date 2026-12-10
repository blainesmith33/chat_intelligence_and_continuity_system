"""Question-aware ordering contract tests."""

import pytest

from tools.semantic_selection_eval import (
    STRATEGIES,
    order_chunks,
    terms,
)


def fixture_chunks():
    return (
        {
            "chunk_id": "a",
            "content": "Unrelated interface discussion.",
        },
        {
            "chunk_id": "b",
            "content": "Archive export authorization.",
        },
        {
            "chunk_id": "c",
            "content": "Other unrelated information.",
        },
    )


def test_terms_normalized():
    assert terms("Was the ARCHIVE exported?") == (
        "archive", "exported",
    )


def test_original_order():
    chunks = fixture_chunks()

    assert order_chunks(
        "archive export", chunks, "original"
    ) == chunks


@pytest.mark.parametrize(
    "strategy", STRATEGIES[1:]
)
def test_relevant_chunk_prioritized(strategy):
    ordered = order_chunks(
        "archive export",
        fixture_chunks(),
        strategy,
    )

    assert ordered[0]["chunk_id"] == "b"


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_inventory_preserved(strategy):
    chunks = fixture_chunks()

    ordered = order_chunks(
        "archive export", chunks, strategy
    )

    assert sorted(
        c["chunk_id"] for c in ordered
    ) == sorted(
        c["chunk_id"] for c in chunks
    )


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_deterministic(strategy):
    chunks = fixture_chunks()

    assert order_chunks(
        "archive export", chunks, strategy
    ) == order_chunks(
        "archive export", chunks, strategy
    )


def test_empty_query_preserves_order():
    chunks = fixture_chunks()

    assert order_chunks(
        "the", chunks, "hybrid"
    ) == chunks


def test_empty_inventory():
    assert order_chunks(
        "archive", (), "hybrid"
    ) == ()


def test_unknown_strategy():
    with pytest.raises(ValueError):
        order_chunks(
            "archive",
            fixture_chunks(),
            "unknown",
        )
