"""Canonical evidence selection integration tests."""

from copy import deepcopy
from dataclasses import replace

import pytest

from cics.semantic_evidence import (
    EvidenceLimits,
    build_evidence_envelope,
)
from cics.semantic_selected_evidence import (
    select_evidence,
    verify_selected_evidence,
)
from cics.semantic_selection import STRATEGIES
from test_claim_interpreter import conversation


@pytest.fixture
def source():
    return conversation([
        ("assistant", "Unrelated interface discussion."),
        ("user", "I authorize the archive export."),
        ("assistant", "Other unrelated information."),
    ])


def test_default_preserves_original_envelope(source):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
    )

    original = build_evidence_envelope(
        chunks,
        messages=messages,
    )

    assert selected.envelope == original
    assert selected.receipt.strategy == "original"


def test_normalized_prioritizes_relevant_evidence(source):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
        strategy="normalized",
        limits=EvidenceLimits(max_spans=1),
    )

    assert selected.envelope.spans[0].role == "user"


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_selection_replay(source, strategy):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
        strategy=strategy,
    )

    assert verify_selected_evidence(
        selected,
        "archive export",
        chunks,
        messages=messages,
    ) == selected


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_inventory_preserved(source, strategy):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
        strategy=strategy,
    )

    assert sorted(
        selected.receipt.input_chunk_ids
    ) == sorted(
        selected.receipt.ordered_chunk_ids
    )


def test_input_not_mutated(source):
    messages, chunks = source
    original = deepcopy(source)

    select_evidence(
        "archive export",
        chunks,
        messages=messages,
        strategy="normalized",
    )

    assert source == original


def test_question_identity_bound(source):
    messages, chunks = source

    first = select_evidence(
        "archive export",
        chunks,
        messages=messages,
    )

    second = select_evidence(
        "archive authorization",
        chunks,
        messages=messages,
    )

    assert first.receipt.digest != second.receipt.digest


def test_modified_receipt_rejected(source):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
    )

    modified = replace(
        selected,
        receipt=replace(
            selected.receipt,
            envelope_digest="invalid",
        ),
    )

    with pytest.raises(
        ValueError, match="integrity mismatch"
    ):
        verify_selected_evidence(
            modified,
            "archive export",
            chunks,
            messages=messages,
        )


def test_changed_question_rejected(source):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
    )

    with pytest.raises(ValueError):
        verify_selected_evidence(
            selected,
            "different question",
            chunks,
            messages=messages,
        )


def test_generator_inventory(source):
    messages, chunks = source

    first = select_evidence(
        "archive export",
        chunks,
        messages=messages,
        strategy="normalized",
    )

    second = select_evidence(
        "archive export",
        iter(chunks),
        messages=messages,
        strategy="normalized",
    )

    assert first == second


def test_empty_inventory():
    selected = select_evidence(
        "archive export",
        (),
        messages={},
        strategy="normalized",
    )

    assert selected.envelope.spans == ()
    assert selected.receipt.input_chunk_ids == ()


@pytest.mark.parametrize(
    "question", ["", "   ", None]
)
def test_invalid_question(source, question):
    messages, chunks = source

    with pytest.raises(ValueError):
        select_evidence(
            question,
            chunks,
            messages=messages,
        )


def test_unknown_strategy(source):
    messages, chunks = source

    with pytest.raises(ValueError):
        select_evidence(
            "archive export",
            chunks,
            messages=messages,
            strategy="unknown",
        )


def test_receipt_binds_envelope(source):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
    )

    assert (
        selected.receipt.envelope_digest
        == selected.envelope.digest
    )


def test_budget_preserved(source):
    messages, chunks = source

    selected = select_evidence(
        "archive export",
        chunks,
        messages=messages,
        strategy="normalized",
        limits=EvidenceLimits(
            max_spans=1,
            max_codepoints=40,
        ),
    )

    assert len(selected.envelope.spans) <= 1
    assert selected.envelope.codepoints <= 40
