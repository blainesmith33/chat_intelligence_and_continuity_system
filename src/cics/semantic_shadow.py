"""Experimental shadow-mode semantic interpretation.

The deterministic baseline remains the effective result.
Experimental candidates cannot promote state or authorize execution.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, is_dataclass
from enum import StrEnum
from typing import Any

from cics.semantic_candidates import (
    CandidateBatch,
    SemanticAdapter,
    SemanticRequest,
    canonical_digest,
)
from cics.semantic_context import (
    ExpandedEvidence,
    ExpansionLimits,
    expand_semantic_evidence,
)
from cics.semantic_evidence import EvidenceLimits
from cics.semantic_validation import (
    ValidationReport,
    validate_semantic_batch,
)

from dataclasses import replace
from cics.semantic_selected_evidence import (
    select_evidence,
    verify_selected_evidence,
    SelectedEvidence,
)


SHADOW_VERSION = "cics.semantic-shadow.v1"


class ShadowStatus(StrEnum):
    COMPLETED = "completed"
    DISABLED = "disabled"
    CONTEXT_FAILURE = "context_failure"
    BACKEND_FAILURE = "backend_failure"
    VALIDATION_FAILURE = "validation_failure"


@dataclass(frozen=True)
class ShadowReceipt:
    schema_version: str
    status: ShadowStatus
    baseline_digest: str
    request_digest: str | None = None
    evidence_digest: str | None = None
    expansion_digest: str | None = None
    batch_digest: str | None = None
    validation_digest: str | None = None
    backend_id: str | None = None
    failure_type: str | None = None

    @property
    def digest(self):
        return canonical_digest(asdict(self))


@dataclass(frozen=True)
class ShadowResult:
    baseline: Any
    receipt: ShadowReceipt
    context: ExpandedEvidence | None = None
    request: SemanticRequest | None = None
    batch: CandidateBatch | None = None
    validation: ValidationReport | None = None

    @property
    def effective_result(self):
        """Experimental output never replaces the baseline."""
        return self.baseline


def _baseline_digest(baseline):
    value = (
        asdict(baseline)
        if is_dataclass(baseline)
        else baseline
    )

    return canonical_digest(value)


def _context_payload(context):
    """Preserve legacy serialization when selection is disabled."""
    payload = asdict(context)

    if payload.get("selection") is None:
        payload.pop("selection", None)

    return payload


def _receipt(
    status,
    baseline_digest,
    *,
    context=None,
    request=None,
    batch=None,
    validation=None,
    failure=None,
):
    return ShadowReceipt(
        schema_version=SHADOW_VERSION,
        status=status,
        baseline_digest=baseline_digest,
        request_digest=(
            request.digest if request is not None else None
        ),
        evidence_digest=(
            context.envelope.digest
            if context is not None else None
        ),
        expansion_digest=(
            canonical_digest(_context_payload(context))
            if context is not None else None
        ),
        batch_digest=(
            batch.digest if batch is not None else None
        ),
        validation_digest=(
            canonical_digest(asdict(validation))
            if validation is not None else None
        ),
        backend_id=(
            batch.backend_id if batch is not None else None
        ),
        failure_type=(
            type(failure).__name__
            if failure is not None else None
        ),
    )


def run_semantic_shadow(
    *,
    baseline_runner: Callable[[], Any],
    question: str,
    readings,
    retrieved_chunks,
    indexed_chunks,
    messages,
    graph_nodes=(),
    adapter: SemanticAdapter | None = None,
    expansion_limits: ExpansionLimits | None = None,
    evidence_limits: EvidenceLimits | None = None,
    selection_strategy: str = "original",
):
    """Run baseline first and isolate experimental failures.

    The adapter is a trusted Python integration component.
    Its returned candidates are untrusted interpretations.

    This function is not a process sandbox and does not enforce
    inference timeouts.
    """

    baseline = baseline_runner()
    baseline_digest = _baseline_digest(baseline)

    if adapter is None:
        return ShadowResult(
            baseline=baseline,
            receipt=_receipt(
                ShadowStatus.DISABLED,
                baseline_digest,
            ),
        )

    context = None
    request = None
    batch = None
    validation = None

    try:
        indexed = tuple(indexed_chunks)
        ranked = tuple(retrieved_chunks)
        graph = tuple(graph_nodes)

        context = expand_semantic_evidence(
            ranked,
            indexed_chunks=indexed,
            messages=messages,
            graph_nodes=graph,
            expansion_limits=expansion_limits,
            evidence_limits=evidence_limits,
        )

        inventory = {
            chunk["chunk_id"]: chunk
            for chunk in indexed
        }

        selected = tuple(
            inventory[identifier]
            for identifier in (
                context.ranked_chunk_ids
                + context.added_chunk_ids
            )
        )

        if selection_strategy != "original":
            selection = select_evidence(
                question,
                selected,
                messages=messages,
                strategy=selection_strategy,
                limits=evidence_limits,
            )

            context = replace(
                context,
                envelope=selection.envelope,
                selection=selection.receipt,
            )

        request = SemanticRequest(
            question=question,
            readings=tuple(readings),
            evidence=context.envelope,
        )

    except Exception as exc:
        return ShadowResult(
            baseline=baseline,
            context=context,
            request=request,
            receipt=_receipt(
                ShadowStatus.CONTEXT_FAILURE,
                baseline_digest,
                context=context,
                request=request,
                failure=exc,
            ),
        )

    try:
        proposed = adapter.propose(request)

        if not isinstance(proposed, CandidateBatch):
            raise TypeError(
                "Adapter returned an invalid candidate batch"
            )

        # Ensure the batch can be serialized before accepting it.
        proposed.digest
        batch = proposed

    except Exception as exc:
        return ShadowResult(
            baseline=baseline,
            context=context,
            request=request,
            receipt=_receipt(
                ShadowStatus.BACKEND_FAILURE,
                baseline_digest,
                context=context,
                request=request,
                failure=exc,
            ),
        )

    try:
        validation_chunks = selected

        if context.selection is not None:
            verified = verify_selected_evidence(
                SelectedEvidence(
                    envelope=request.evidence,
                    receipt=context.selection,
                ),
                request.question,
                selected,
                messages=messages,
            )

            validation_chunks = tuple(
                inventory[identifier]
                for identifier in
                verified.receipt.ordered_chunk_ids
            )

        validation = validate_semantic_batch(
            request,
            batch,
            chunks=validation_chunks,
            messages=messages,
            graph_nodes=graph,
        )

        receipt = _receipt(
            ShadowStatus.COMPLETED,
            baseline_digest,
            context=context,
            request=request,
            batch=batch,
            validation=validation,
        )

    except Exception as exc:
        return ShadowResult(
            baseline=baseline,
            context=context,
            request=request,
            batch=batch,
            receipt=_receipt(
                ShadowStatus.VALIDATION_FAILURE,
                baseline_digest,
                context=context,
                request=request,
                batch=batch,
                failure=exc,
            ),
        )

    return ShadowResult(
        baseline=baseline,
        context=context,
        request=request,
        batch=batch,
        validation=validation,
        receipt=receipt,
    )


@dataclass(frozen=True)
class RecordedSemanticAdapter:
    """Replay a recorded batch against its original request."""

    batch: CandidateBatch

    def propose(self, request: SemanticRequest):
        if self.batch.request_digest != request.digest:
            raise ValueError(
                "Recorded batch belongs to a different request"
            )

        return self.batch


def serialize_shadow_record(result: ShadowResult):
    """Serialize experimental results for local replay storage.

    The record may contain private historical evidence.
    It must not be automatically committed or uploaded.
    """

    payload = {
        "schema_version": SHADOW_VERSION,
        "receipt": asdict(result.receipt),
        "receipt_digest": result.receipt.digest,
        "context": (
            _context_payload(result.context)
            if result.context is not None else None
        ),
        "request": (
            asdict(result.request)
            if result.request is not None else None
        ),
        "batch": (
            asdict(result.batch)
            if result.batch is not None else None
        ),
        "validation": (
            asdict(result.validation)
            if result.validation is not None else None
        ),
    }

    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
