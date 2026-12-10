"""Prepared semantic inference execution and identity receipts.

This interface supports trusted backend implementations.
It does not itself enforce process isolation or timeouts.
"""

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Protocol

from cics.semantic_candidates import (
    CandidateBatch,
    canonical_digest,
)
from cics.semantic_prompt import (
    PROMPT_VERSION_V1,
    PROMPT_VERSION_V2,
    PreparedInference,
    prepare_inference,
)
from cics.semantic_prepared_validation import (
    validate_prepared_output,
)
from cics.semantic_validation import (
    ValidationReport,
    verify_envelope,
)


# Receipt schema selects the prompt contract before inspecting prompt text.
_EXECUTION_PROMPT_VERSIONS = {
    "cics.semantic-execution.v1": PROMPT_VERSION_V1,
    "cics.semantic-execution.v2": PROMPT_VERSION_V2,
}
_PROMPT_EXECUTION_VERSIONS = {
    version: schema for schema, version in _EXECUTION_PROMPT_VERSIONS.items()
}


def execution_prompt_version(schema_version):
    try:
        return _EXECUTION_PROMPT_VERSIONS[schema_version]
    except (KeyError, TypeError) as exc:
        raise ValueError("Unknown execution receipt schema") from exc


class ExecutionStatus(StrEnum):
    COMPLETED = "completed"
    PREPARATION_FAILURE = "preparation_failure"
    BACKEND_FAILURE = "backend_failure"
    VALIDATION_FAILURE = "validation_failure"


class InferenceBackend(Protocol):
    @property
    def identity(self) -> str:
        ...

    def generate(
        self,
        prepared: PreparedInference,
    ) -> str | bytes:
        ...


@dataclass(frozen=True)
class ExecutionReceipt:
    schema_version: str
    status: ExecutionStatus
    original_request_digest: str
    backend_id: str | None = None
    prepared_request_digest: str | None = None
    prompt_digest: str | None = None
    preparation_digest: str | None = None
    output_digest: str | None = None
    batch_digest: str | None = None
    validation_digest: str | None = None
    failure_type: str | None = None

    @property
    def digest(self):
        return canonical_digest(asdict(self))


@dataclass(frozen=True)
class ExecutionResult:
    receipt: ExecutionReceipt
    prepared: PreparedInference | None = None
    output: str | None = None
    batch: CandidateBatch | None = None
    validation: ValidationReport | None = None


def execute_prepared_inference(
    original_request,
    *,
    backend,
    counter,
    chunks,
    messages,
    graph_nodes=(),
    limits=None,
    max_bytes=262144,
    prompt_version=PROMPT_VERSION_V2,
):
    if type(prompt_version) is not str or prompt_version not in _PROMPT_EXECUTION_VERSIONS:
        raise ValueError("Unknown semantic prompt version")

    execution_version = _PROMPT_EXECUTION_VERSIONS[prompt_version]
    original_digest = original_request.digest

    prepared = None
    backend_id = None
    output = None
    batch = None
    validation = None

    def finish(status, failure=None):
        receipt = ExecutionReceipt(
            schema_version=execution_version,
            status=status,
            original_request_digest=original_digest,
            backend_id=backend_id,
            prepared_request_digest=(
                prepared.request.digest
                if prepared is not None else None
            ),
            prompt_digest=(
                prepared.budget.measurement.prompt_digest
                if prepared is not None else None
            ),
            preparation_digest=(
                canonical_digest(asdict(prepared))
                if prepared is not None else None
            ),
            output_digest=(
                canonical_digest(output)
                if output is not None else None
            ),
            batch_digest=(
                batch.digest
                if batch is not None else None
            ),
            validation_digest=(
                canonical_digest(asdict(validation))
                if validation is not None else None
            ),
            failure_type=(
                type(failure).__name__
                if failure is not None else None
            ),
        )

        return ExecutionResult(
            receipt=receipt,
            prepared=prepared,
            output=output,
            batch=batch,
            validation=validation,
        )

    try:
        if type(max_bytes) is not int or max_bytes <= 0:
            raise ValueError("Invalid output byte limit")

        chunks = tuple(chunks)
        graph_nodes = tuple(graph_nodes)

        identity = backend.identity

        if type(identity) is not str or not identity.strip():
            raise ValueError("Invalid backend identity")

        backend_id = identity

        verify_envelope(
            original_request,
            chunks=chunks,
            messages=messages,
        )

        prepared = prepare_inference(
            original_request,
            backend_id=backend_id,
            counter=counter,
            limits=limits,
            prompt_version=prompt_version,
        )

    except Exception as exc:
        return finish(
            ExecutionStatus.PREPARATION_FAILURE,
            exc,
        )

    try:
        raw = backend.generate(prepared)

        if backend.identity != backend_id:
            raise ValueError("Backend identity changed")

        if type(raw) is bytes:
            if len(raw) > max_bytes:
                raise ValueError("Output byte limit exceeded")

            text = raw.decode("utf-8", errors="strict")

        elif type(raw) is str:
            if len(raw.encode("utf-8")) > max_bytes:
                raise ValueError("Output byte limit exceeded")

            text = raw

        else:
            raise ValueError("Invalid backend output type")

        output = text

    except Exception as exc:
        return finish(
            ExecutionStatus.BACKEND_FAILURE,
            exc,
        )

    try:
        batch, validation = validate_prepared_output(
            output,
            prepared=prepared,
            original_request=original_request,
            counter=counter,
            chunks=chunks,
            messages=messages,
            graph_nodes=graph_nodes,
            max_bytes=max_bytes,
        )

    except Exception as exc:
        return finish(
            ExecutionStatus.VALIDATION_FAILURE,
            exc,
        )

    return finish(ExecutionStatus.COMPLETED)


class RecordedInferenceBackend:
    """Replay recorded output without invoking a model."""

    def __init__(
        self,
        *,
        identity,
        preparation_digest,
        output,
    ):
        self.identity = identity
        self.preparation_digest = preparation_digest
        self.output = output

    def generate(self, prepared):
        if (
            canonical_digest(asdict(prepared))
            != self.preparation_digest
        ):
            raise ValueError(
                "Recorded preparation identity mismatch"
            )

        return self.output


def verify_execution_replay(expected, actual):
    if expected != actual:
        raise ValueError("Execution replay mismatch")

    return actual
