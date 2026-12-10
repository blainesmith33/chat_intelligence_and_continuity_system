"""Token budget contract tests using synthetic counters.

Synthetic character counters test control flow only.
They do not measure any real model's tokenization.
"""

from dataclasses import dataclass, replace

import pytest

from cics.semantic_token_budget import (
    TokenBudgetError,
    TokenLimits,
    budget_prompt,
    measure_prompt,
    require_prompt_fit,
    verify_budgeted_prompt,
)


@dataclass(frozen=True)
class Span:
    handle: str
    text: str


class SyntheticCounter:
    identity = "test.synthetic-character-counter.v1"

    def count(self, prompt):
        return len(prompt)


def render(spans):
    return "Instructions:" + "".join(
        f"[{span.text}]" for span in spans
    )


@pytest.fixture
def counter():
    return SyntheticCounter()


@pytest.fixture
def limits():
    return TokenLimits(
        context_tokens=40,
        output_tokens=8,
        safety_tokens=2,
    )


@pytest.fixture
def evidence():
    return (
        Span("a", "12345678"),
        Span("b", "12345678901234567890"),
        Span("c", "12345"),
    )


def test_default_capacity():
    assert TokenLimits().input_tokens == 3584


@pytest.mark.parametrize(
    "values",
    [
        (0, 1, 0),
        (10, 0, 0),
        (10, 1, -1),
        (10, 10, 0),
        (10, 8, 2),
        (True, 1, 0),
        (10, 1.5, 0),
        (10, 1, False),
    ],
)
def test_invalid_limits(values):
    with pytest.raises(TokenBudgetError):
        TokenLimits(*values)


def test_complete_prompt_measurement(counter, limits):
    result = measure_prompt(
        "complete request",
        counter=counter,
        limits=limits,
    )

    assert result.prompt_tokens == 16
    assert result.fits
    assert result.remaining_input_tokens == 14


def test_exact_boundary(counter, limits):
    result = require_prompt_fit(
        "x" * 30,
        counter=counter,
        limits=limits,
    )

    assert result.fits
    assert result.remaining_input_tokens == 0


def test_over_budget_rejected(counter, limits):
    with pytest.raises(TokenBudgetError):
        require_prompt_fit(
            "x" * 31,
            counter=counter,
            limits=limits,
        )


def test_complete_span_admission(
    evidence, counter, limits
):
    result = budget_prompt(
        evidence,
        render=render,
        counter=counter,
        limits=limits,
    )

    assert result.admitted_handles == ("a", "c")
    assert result.omitted_handles == ("b",)
    assert result.prompt == render(
        (evidence[0], evidence[2])
    )
    assert result.measurement.prompt_tokens == 30


def test_mandatory_content_overflow(counter, limits):
    with pytest.raises(TokenBudgetError):
        budget_prompt(
            (),
            render=lambda spans: "x" * 31,
            counter=counter,
            limits=limits,
        )


def test_empty_evidence(counter, limits):
    result = budget_prompt(
        (),
        render=render,
        counter=counter,
        limits=limits,
    )

    assert result.admitted_handles == ()
    assert result.omitted_handles == ()
    assert result.prompt == "Instructions:"


def test_duplicate_handles_rejected(counter, limits):
    with pytest.raises(TokenBudgetError):
        budget_prompt(
            (
                Span("a", "one"),
                Span("a", "two"),
            ),
            render=render,
            counter=counter,
            limits=limits,
        )


def test_generator_inventory(
    evidence, counter, limits
):
    arguments = {
        "render": render,
        "counter": counter,
        "limits": limits,
    }

    assert budget_prompt(
        evidence, **arguments
    ) == budget_prompt(
        iter(evidence), **arguments
    )


def test_replay(evidence, counter, limits):
    result = budget_prompt(
        evidence,
        render=render,
        counter=counter,
        limits=limits,
    )

    assert verify_budgeted_prompt(
        result,
        evidence,
        render=render,
        counter=counter,
    ) == result


def test_modified_prompt_rejected(
    evidence, counter, limits
):
    result = budget_prompt(
        evidence,
        render=render,
        counter=counter,
        limits=limits,
    )

    modified = replace(
        result, prompt="different prompt"
    )

    with pytest.raises(TokenBudgetError):
        verify_budgeted_prompt(
            modified,
            evidence,
            render=render,
            counter=counter,
        )


def test_counter_identity_bound(counter, limits):
    first = measure_prompt(
        "request",
        counter=counter,
        limits=limits,
    )

    class OtherCounter(SyntheticCounter):
        identity = "test.other-counter.v1"

    second = measure_prompt(
        "request",
        counter=OtherCounter(),
        limits=limits,
    )

    assert first != second


@pytest.mark.parametrize(
    "value", [-1, True, 1.5, None]
)
def test_invalid_counter_results(value, limits):
    class InvalidCounter(SyntheticCounter):
        def count(self, prompt):
            return value

    with pytest.raises(TokenBudgetError):
        measure_prompt(
            "request",
            counter=InvalidCounter(),
            limits=limits,
        )


def test_missing_counter_identity(limits):
    class InvalidCounter(SyntheticCounter):
        identity = ""

    with pytest.raises(TokenBudgetError):
        measure_prompt(
            "request",
            counter=InvalidCounter(),
            limits=limits,
        )


def test_nondeterministic_renderer(counter, limits):
    calls = 0

    def unstable(spans):
        nonlocal calls
        calls += 1
        return str(calls)

    with pytest.raises(
        TokenBudgetError,
        match="Non-reproducible prompt renderer",
    ):
        budget_prompt(
            (),
            render=unstable,
            counter=counter,
            limits=limits,
        )


def test_nondeterministic_counter(limits):
    class UnstableCounter(SyntheticCounter):
        calls = 0

        def count(self, prompt):
            self.calls += 1
            return self.calls

    with pytest.raises(
        TokenBudgetError,
        match="Non-reproducible token measurement",
    ):
        budget_prompt(
            (),
            render=render,
            counter=UnstableCounter(),
            limits=limits,
        )


def test_complete_rendering_overhead(counter, limits):
    result = budget_prompt(
        (Span("a", "12345"),),
        render=lambda spans: (
            "x" * 25
            + "".join(
                "[" + span.text + "]"
                for span in spans
            )
        ),
        counter=counter,
        limits=limits,
    )

    assert result.admitted_handles == ()
    assert result.omitted_handles == ("a",)
    assert result.measurement.prompt_tokens == 25


def test_invalid_prompt_type(counter, limits):
    with pytest.raises(TokenBudgetError):
        measure_prompt(
            b"request",
            counter=counter,
            limits=limits,
        )


def test_zero_safety_margin():
    assert TokenLimits(100, 20, 0).input_tokens == 80
