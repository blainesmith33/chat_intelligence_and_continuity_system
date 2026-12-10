"""Model-independent budgeting of complete inference prompts.

The supplied counter must measure the exact rendered input
using the intended backend's tokenizer and special-token
policy. Character counts are not model token counts.
"""

from dataclasses import dataclass
from typing import Protocol

from cics.semantic_candidates import canonical_digest


TOKEN_BUDGET_VERSION = "cics.semantic-token-budget.v1"


class TokenBudgetError(ValueError):
    """A request cannot satisfy its token budget."""


class TokenCounter(Protocol):
    @property
    def identity(self) -> str:
        ...

    def count(self, prompt: str) -> int:
        ...


@dataclass(frozen=True)
class TokenLimits:
    context_tokens: int = 4096
    output_tokens: int = 384
    safety_tokens: int = 128

    def __post_init__(self):
        for name in (
            "context_tokens",
            "output_tokens",
            "safety_tokens",
        ):
            value = getattr(self, name)

            if type(value) is not int:
                raise TokenBudgetError(
                    f"Invalid integer limit: {name}"
                )

        if self.context_tokens <= 0:
            raise TokenBudgetError(
                "Context limit must be positive"
            )

        if self.output_tokens <= 0:
            raise TokenBudgetError(
                "Output reservation must be positive"
            )

        if self.safety_tokens < 0:
            raise TokenBudgetError(
                "Safety margin cannot be negative"
            )

        if self.input_tokens <= 0:
            raise TokenBudgetError(
                "No input token capacity remains"
            )

    @property
    def input_tokens(self):
        return (
            self.context_tokens
            - self.output_tokens
            - self.safety_tokens
        )


@dataclass(frozen=True)
class TokenMeasurement:
    schema_version: str
    counter_identity: str
    prompt_digest: str
    prompt_tokens: int
    limits: TokenLimits

    @property
    def fits(self):
        return (
            self.prompt_tokens
            <= self.limits.input_tokens
        )

    @property
    def remaining_input_tokens(self):
        return (
            self.limits.input_tokens
            - self.prompt_tokens
        )


@dataclass(frozen=True)
class BudgetedPrompt:
    prompt: str
    measurement: TokenMeasurement
    admitted_handles: tuple[str, ...]
    omitted_handles: tuple[str, ...]


def measure_prompt(prompt, *, counter, limits):
    if type(prompt) is not str:
        raise TokenBudgetError(
            "Rendered prompt must be text"
        )

    identity = counter.identity

    if type(identity) is not str or not identity.strip():
        raise TokenBudgetError(
            "Token counter identity is required"
        )

    count = counter.count(prompt)

    if type(count) is not int or count < 0:
        raise TokenBudgetError(
            "Invalid token measurement"
        )

    return TokenMeasurement(
        schema_version=TOKEN_BUDGET_VERSION,
        counter_identity=identity,
        prompt_digest=canonical_digest(prompt),
        prompt_tokens=count,
        limits=limits,
    )


def require_prompt_fit(prompt, *, counter, limits):
    measurement = measure_prompt(
        prompt,
        counter=counter,
        limits=limits,
    )

    if not measurement.fits:
        raise TokenBudgetError(
            "Complete prompt exceeds input token capacity"
        )

    return measurement


def budget_prompt(
    evidence,
    *,
    render,
    counter,
    limits=None,
):
    """Greedily admit complete evidence spans in input order.

    Render and measure the entire candidate prompt for every
    admission decision. Never estimate the final count by
    adding independently tokenized fragments.

    The renderer must preserve evidence text and include all
    mandatory instructions and request metadata.
    """

    limits = limits or TokenLimits()
    inventory = tuple(evidence)

    handles = tuple(
        span.handle for span in inventory
    )

    if len(handles) != len(set(handles)):
        raise TokenBudgetError(
            "Duplicate evidence handles"
        )

    admitted = []
    omitted = []

    prompt = render(())

    measurement = require_prompt_fit(
        prompt,
        counter=counter,
        limits=limits,
    )

    identity = measurement.counter_identity

    for span in inventory:
        candidate = tuple(admitted) + (span,)
        candidate_prompt = render(candidate)

        candidate_measurement = measure_prompt(
            candidate_prompt,
            counter=counter,
            limits=limits,
        )

        if (
            candidate_measurement.counter_identity
            != identity
        ):
            raise TokenBudgetError(
                "Token counter identity changed"
            )

        if candidate_measurement.fits:
            admitted.append(span)
            prompt = candidate_prompt
            measurement = candidate_measurement
        else:
            omitted.append(span.handle)

    final_prompt = render(tuple(admitted))

    if final_prompt != prompt:
        raise TokenBudgetError(
            "Non-reproducible prompt renderer"
        )

    final_measurement = require_prompt_fit(
        final_prompt,
        counter=counter,
        limits=limits,
    )

    if final_measurement != measurement:
        raise TokenBudgetError(
            "Non-reproducible token measurement"
        )

    return BudgetedPrompt(
        prompt=final_prompt,
        measurement=final_measurement,
        admitted_handles=tuple(
            span.handle for span in admitted
        ),
        omitted_handles=tuple(omitted),
    )


def verify_budgeted_prompt(
    result,
    evidence,
    *,
    render,
    counter,
):
    rebuilt = budget_prompt(
        evidence,
        render=render,
        counter=counter,
        limits=result.measurement.limits,
    )

    if rebuilt != result:
        raise TokenBudgetError(
            "Budgeted prompt integrity mismatch"
        )

    return rebuilt
