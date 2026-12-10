"""Conservative admission boundary for semantic candidates.

Structural admission does not establish semantic entailment.
This module cannot authorize execution or promote project state.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from cics.claim_language import ClaimKind
from cics.semantic_candidates import (
    AssertionMode,
    CandidateBatch,
    Polarity,
    SemanticCandidate,
    SemanticRequest,
)
from cics.semantic_evidence import EvidenceSpan


class AdmissionStatus(StrEnum):
    REJECTED = "rejected"
    REVIEW_REQUIRED = "review_required"


class AdmissionReason(StrEnum):
    REQUEST_MISMATCH = "request_mismatch"
    UNKNOWN_READING = "unknown_reading"
    UNKNOWN_FACET = "unknown_facet"
    CLAIM_KIND_MISMATCH = "claim_kind_mismatch"
    UNKNOWN_HANDLE = "unknown_handle"
    DOCUMENT_SCOPE_MISMATCH = "document_scope_mismatch"
    SECTION_SCOPE_MISMATCH = "section_scope_mismatch"
    INVALID_AUTHORITY = "invalid_authority"
    ACTOR_MISMATCH = "actor_mismatch"
    INVALID_VERIFICATION_SOURCE = "invalid_verification_source"
    NON_ASSERTIVE_SOURCE = "non_assertive_source"
    UNKNOWN_ASSERTION_MODE = "unknown_assertion_mode"
    UNCERTAIN_POLARITY = "uncertain_polarity"
    INELIGIBLE_SOURCE = "ineligible_source"
    UNRESOLVED_RELATION = "unresolved_relation"
    INVALID_RELATION_ORDER = "invalid_relation_order"
    INVALID_RELATION_SCOPE = "invalid_relation_scope"
    GRAPH_REVIEW_REQUIRED = "graph_review_required"
    SEMANTIC_REVIEW_REQUIRED = "semantic_review_required"


@dataclass(frozen=True)
class AdmissionDecision:
    candidate_id: str
    status: AdmissionStatus
    reasons: tuple[AdmissionReason, ...]
    evidence: tuple[EvidenceSpan, ...] = ()


@dataclass(frozen=True)
class AdmissionReport:
    request_digest: str
    batch_digest: str
    decisions: tuple[AdmissionDecision, ...]

    @property
    def rejected(self) -> tuple[AdmissionDecision, ...]:
        return tuple(
            d for d in self.decisions
            if d.status is AdmissionStatus.REJECTED
        )

    @property
    def review_required(self) -> tuple[AdmissionDecision, ...]:
        return tuple(
            d for d in self.decisions
            if d.status is AdmissionStatus.REVIEW_REQUIRED
        )


_AUTHORITY_KINDS = {
    ClaimKind.AUTHORIZATION,
    ClaimKind.DECISION,
    ClaimKind.INSTRUCTION,
}

_NON_ASSERTIVE_MODES = {
    AssertionMode.QUOTED,
    AssertionMode.DRAFT,
    AssertionMode.CONDITIONAL,
    AssertionMode.HYPOTHETICAL,
}

_INTERNAL_CONTENT = {
    "thoughts",
    "reasoning_recap",
}


def _reject(candidate, reason):
    return AdmissionDecision(
        candidate_id=candidate.candidate_id,
        status=AdmissionStatus.REJECTED,
        reasons=(reason,),
    )


def _validate_candidate(
    request: SemanticRequest,
    candidate: SemanticCandidate,
    candidates: dict[str, SemanticCandidate],
) -> AdmissionDecision:
    reading = next(
        (
            r for r in request.readings
            if r.name == candidate.reading
        ),
        None,
    )

    if reading is None:
        return _reject(
            candidate, AdmissionReason.UNKNOWN_READING,
        )

    facet = next(
        (
            f for f in reading.facets
            if f.name == candidate.facet
        ),
        None,
    )

    if facet is None:
        return _reject(
            candidate, AdmissionReason.UNKNOWN_FACET,
        )

    if candidate.kind != facet.kind:
        return _reject(
            candidate, AdmissionReason.CLAIM_KIND_MISMATCH,
        )

    try:
        evidence = tuple(
            request.evidence.resolve(handle)
            for handle in candidate.supporting_handles
        )
        assertion = request.evidence.resolve(
            candidate.assertion_handle,
        )
    except ValueError:
        return _reject(
            candidate, AdmissionReason.UNKNOWN_HANDLE,
        )

    for span in evidence:
        if (
            reading.documents
            and span.document_id not in reading.documents
        ):
            return _reject(
                candidate,
                AdmissionReason.DOCUMENT_SCOPE_MISMATCH,
            )

        if (
            reading.section is not None
            and span.section != reading.section
        ):
            return _reject(
                candidate,
                AdmissionReason.SECTION_SCOPE_MISMATCH,
            )

        if (
            span.role not in {"user", "assistant", "tool"}
            or span.content_type in _INTERNAL_CONTENT
        ):
            return _reject(
                candidate, AdmissionReason.INELIGIBLE_SOURCE,
            )

    if candidate.kind in _AUTHORITY_KINDS:
        if assertion.role != "user":
            return _reject(
                candidate, AdmissionReason.INVALID_AUTHORITY,
            )

        if candidate.actor != "user":
            return _reject(
                candidate, AdmissionReason.ACTOR_MISMATCH,
            )

        if candidate.assertion_mode is not AssertionMode.DIRECT:
            return _reject(
                candidate, AdmissionReason.NON_ASSERTIVE_SOURCE,
            )

    if candidate.kind is ClaimKind.VERIFIED_COMPLETION:
        if (
            assertion.role != "tool"
            or assertion.content_type != "execution_output"
        ):
            return _reject(
                candidate,
                AdmissionReason.INVALID_VERIFICATION_SOURCE,
            )

    if candidate.assertion_mode in _NON_ASSERTIVE_MODES:
        return _reject(
            candidate, AdmissionReason.NON_ASSERTIVE_SOURCE,
        )

    reasons = []

    if candidate.assertion_mode is AssertionMode.UNKNOWN:
        reasons.append(
            AdmissionReason.UNKNOWN_ASSERTION_MODE,
        )

    if candidate.polarity is Polarity.UNCERTAIN:
        reasons.append(
            AdmissionReason.UNCERTAIN_POLARITY,
        )

    relation = candidate.relation

    if relation is not None:
        earlier = candidates.get(
            relation.earlier_candidate_id,
        )

        if earlier is None:
            return _reject(
                candidate,
                AdmissionReason.UNRESOLVED_RELATION,
            )

        try:
            prior = request.evidence.resolve(
                earlier.assertion_handle,
            )
            relation_evidence = tuple(
                request.evidence.resolve(handle)
                for handle in relation.supporting_handles
            )
        except ValueError:
            return _reject(
                candidate, AdmissionReason.UNKNOWN_HANDLE,
            )

        if not set(relation.supporting_handles).issubset(
            set(candidate.supporting_handles)
            | set(earlier.supporting_handles)
        ):
            return _reject(
                candidate,
                AdmissionReason.INVALID_RELATION_SCOPE,
            )

        if (
            prior.document_id != assertion.document_id
            or prior.section != assertion.section
            or earlier.reading != candidate.reading
            or earlier.facet != candidate.facet
            or earlier.kind != candidate.kind
            or any(
                span.document_id != assertion.document_id
                or span.section != assertion.section
                for span in relation_evidence
            )
        ):
            return _reject(
                candidate,
                AdmissionReason.INVALID_RELATION_SCOPE,
            )

        if prior.source_order >= assertion.source_order:
            return _reject(
                candidate,
                AdmissionReason.INVALID_RELATION_ORDER,
            )

        # Source order alone does not establish graph ancestry,
        # semantic equivalence, or a valid state transition.
        reasons.append(
            AdmissionReason.GRAPH_REVIEW_REQUIRED,
        )

    reasons.append(
        AdmissionReason.SEMANTIC_REVIEW_REQUIRED,
    )

    return AdmissionDecision(
        candidate_id=candidate.candidate_id,
        status=AdmissionStatus.REVIEW_REQUIRED,
        reasons=tuple(reasons),
        evidence=evidence,
    )


def admit_candidates(
    request: SemanticRequest,
    batch: CandidateBatch,
) -> AdmissionReport:
    """Reject invalid candidates and retain uncertain ones for review."""

    if batch.request_digest != request.digest:
        decisions = tuple(
            _reject(c, AdmissionReason.REQUEST_MISMATCH)
            for c in batch.candidates
        )
    else:
        candidates = {
            c.candidate_id: c for c in batch.candidates
        }

        decisions = tuple(
            _validate_candidate(request, c, candidates)
            for c in batch.candidates
        )

    return AdmissionReport(
        request_digest=request.digest,
        batch_digest=batch.digest,
        decisions=decisions,
    )
