"""Independent validation of experimental semantic interpretation.

This layer checks canonical evidence integrity, source eligibility,
candidate relationships and batch coverage.

Successful validation does not establish semantic entailment or
authorize execution.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from enum import StrEnum

from cics.semantic_admission import (
    AdmissionReport,
    AdmissionStatus,
    admit_candidates,
)
from cics.semantic_candidates import (
    CandidateBatch,
    RelationKind,
    SemanticRequest,
)
from cics.semantic_context import ReplyGraph
from cics.semantic_evidence import build_evidence_envelope


class ValidationReason(StrEnum):
    INTERNAL_SOURCE = "internal_source"
    QUOTED_SOURCE = "quoted_source"
    CODE_SOURCE = "code_source"
    POSSIBLE_DRAFT = "possible_draft"
    POSSIBLE_CONDITIONAL = "possible_conditional"
    INVALID_GRAPH = "invalid_graph"
    ALTERNATIVE_BRANCH = "alternative_branch"
    REJECTED_ENDPOINT = "rejected_endpoint"
    INCOMPLETE_RELATION_EVIDENCE = "incomplete_relation_evidence"
    UNKNOWN_ABSTENTION_TARGET = "unknown_abstention_target"
    DUPLICATE_ABSTENTION = "duplicate_abstention"
    CONFLICTING_ABSTENTION = "conflicting_abstention"
    MISSING_FACET_COVERAGE = "missing_facet_coverage"
    REQUEST_MISMATCH = "request_mismatch"


@dataclass(frozen=True)
class ValidationFinding:
    reason: ValidationReason
    candidate_id: str | None = None
    reading: str | None = None
    facet: str | None = None
    blocking: bool = True


@dataclass(frozen=True)
class ValidationReport:
    admission: AdmissionReport
    findings: tuple[ValidationFinding, ...]

    @property
    def blocked_candidate_ids(self):
        return frozenset(
            f.candidate_id
            for f in self.findings
            if f.blocking and f.candidate_id is not None
        )

    @property
    def reviewable(self):
        blocked = self.blocked_candidate_ids

        if any(
            f.blocking and f.candidate_id is None
            for f in self.findings
        ):
            return ()

        return tuple(
            decision
            for decision in self.admission.review_required
            if decision.candidate_id not in blocked
        )


def verify_envelope(
    request,
    *,
    chunks,
    messages,
    original_request=None,
    prepared=None,
    counter=None,
):
    """Reconstruct the envelope from trusted canonical inputs."""

    if prepared is not None:
        from cics.semantic_prompt import (
            verify_prepared_inference,
        )

        if original_request is None or counter is None:
            raise ValueError(
                "Missing prepared inference verification inputs"
            )

        verify_envelope(
            original_request,
            chunks=chunks,
            messages=messages,
        )

        verified = verify_prepared_inference(
            prepared,
            original_request,
            counter=counter,
        )

        if verified.request != request:
            raise ValueError(
                "Restricted request integrity mismatch"
            )

        return verified.request.evidence

    if original_request is not None or counter is not None:
        raise ValueError(
            "Incomplete prepared inference verification"
        )

    rebuilt = build_evidence_envelope(
        chunks,
        messages=messages,
        limits=request.evidence.limits,
    )

    if rebuilt != request.evidence:
        raise ValueError(
            "Semantic evidence envelope integrity mismatch"
        )

    return rebuilt


_FENCE = re.compile(
    r"^[ \t]*(?P<marker>`{3,}|~{3,})(?P<tail>[^\r\n]*)"
)

_DRAFT = re.compile(
    r"\b(?:draft|sample|example|template|"
    r"suggested wording|proposed wording|"
    r"use this status update|you could say)\b",
    re.I,
)

_CONDITIONAL = re.compile(
    r"\b(?:if|unless|assuming|provided that|"
    r"in the event that|pending approval)\b",
    re.I,
)


def _source_findings(span, message):
    """Conservative source-context screening.

    Textual indicators are not a complete semantic classifier.
    Draft and conditional indicators require additional review.
    """

    if (
        message.get("content_type")
        in {"thoughts", "reasoning_recap"}
        or message.get("metadata", {}).get("channel")
        == "analysis"
    ):
        yield ValidationReason.INTERNAL_SOURCE, True

    content = message["content"]
    start = span.citation.start_offset
    end = span.citation.end_offset

    fence = None
    offset = 0
    quoted = False
    code = False

    for line in content.splitlines(keepends=True):
        line_end = offset + len(line)
        overlaps = offset < end and line_end > start
        marker = _FENCE.match(line)

        if marker:
            token = marker["marker"]

            if overlaps:
                code = True

            if fence is None:
                fence = token
            elif (
                token[0] == fence[0]
                and len(token) >= len(fence)
                and not marker["tail"].strip()
            ):
                fence = None

        elif overlaps:
            if fence is not None:
                code = True

            if line.lstrip().startswith(">"):
                quoted = True

        offset = line_end

    if quoted:
        yield ValidationReason.QUOTED_SOURCE, True

    if code and span.role != "tool":
        yield ValidationReason.CODE_SOURCE, True

    # Inspect preceding context as well as the cited text.
    # This catches citations clipped out of a drafted message.
    context = content[:end]

    if _DRAFT.search(context):
        yield ValidationReason.POSSIBLE_DRAFT, False

    if _CONDITIONAL.search(context):
        yield ValidationReason.POSSIBLE_CONDITIONAL, False


def validate_semantic_batch(
    request: SemanticRequest,
    batch: CandidateBatch,
    *,
    chunks,
    messages,
    graph_nodes=(),
    max_ancestor_depth=128,
    original_request=None,
    prepared=None,
    counter=None,
):
    """Validate against canonical inputs, not backend assertions."""

    if (
        type(max_ancestor_depth) is not int
        or max_ancestor_depth < 1
    ):
        raise ValueError("Invalid ancestry validation limit")

    verify_envelope(
        request,
        chunks=chunks,
        messages=messages,
        original_request=original_request,
        prepared=prepared,
        counter=counter,
    )

    if prepared is not None:
        if batch.backend_id != prepared.backend_id:
            raise ValueError(
                "Prepared inference backend mismatch"
            )

    admission = admit_candidates(request, batch)
    findings = []

    if batch.request_digest != request.digest:
        findings.append(ValidationFinding(
            ValidationReason.REQUEST_MISMATCH,
        ))

        return ValidationReport(
            admission, tuple(findings),
        )

    targets = {
        (reading.name, facet.name)
        for reading in request.readings
        for facet in reading.facets
    }

    candidate_targets = {
        (candidate.reading, candidate.facet)
        for candidate in batch.candidates
    }

    abstention_targets = set()

    for abstention in batch.abstentions:
        target = (abstention.reading, abstention.facet)

        if target not in targets:
            reason = ValidationReason.UNKNOWN_ABSTENTION_TARGET
        elif target in abstention_targets:
            reason = ValidationReason.DUPLICATE_ABSTENTION
        elif target in candidate_targets:
            reason = ValidationReason.CONFLICTING_ABSTENTION
        else:
            reason = None

        if reason is not None:
            findings.append(ValidationFinding(
                reason,
                reading=target[0],
                facet=target[1],
            ))

        abstention_targets.add(target)

    for reading, facet in sorted(
        targets - candidate_targets - abstention_targets
    ):
        findings.append(ValidationFinding(
            ValidationReason.MISSING_FACET_COVERAGE,
            reading=reading,
            facet=facet,
        ))

    graph = ReplyGraph(messages, graph_nodes)

    candidates = {
        c.candidate_id: c for c in batch.candidates
    }

    blocked = {
        d.candidate_id for d in admission.rejected
    }

    for decision in admission.review_required:
        candidate = candidates[decision.candidate_id]

        assertion = request.evidence.resolve(
            candidate.assertion_handle,
        )

        # Examine every supporting source independently.
        for span in decision.evidence:
            message = messages[span.citation.message_id]

            for reason, blocking in _source_findings(
                span, message,
            ):
                findings.append(ValidationFinding(
                    reason,
                    candidate_id=candidate.candidate_id,
                    blocking=blocking,
                ))

                if blocking:
                    blocked.add(candidate.candidate_id)

        relation = candidate.relation

        if relation is None:
            continue

        earlier = candidates[relation.earlier_candidate_id]

        prior = request.evidence.resolve(
            earlier.assertion_handle,
        )

        if not {
            candidate.assertion_handle,
            earlier.assertion_handle,
        }.issubset(relation.supporting_handles):
            findings.append(ValidationFinding(
                ValidationReason.INCOMPLETE_RELATION_EVIDENCE,
                candidate_id=candidate.candidate_id,
            ))
            blocked.add(candidate.candidate_id)

        if relation.kind in {
            RelationKind.CORRECTION,
            RelationKind.TRANSITION,
            RelationKind.CONTRADICTION,
        }:
            try:
                ancestors = graph.ancestors(
                    assertion.citation.message_id,
                    max_ancestor_depth,
                )
            except ValueError:
                findings.append(ValidationFinding(
                    ValidationReason.INVALID_GRAPH,
                    candidate_id=candidate.candidate_id,
                ))
                blocked.add(candidate.candidate_id)
                continue

            if prior.citation.message_id not in ancestors:
                findings.append(ValidationFinding(
                    ValidationReason.ALTERNATIVE_BRANCH,
                    candidate_id=candidate.candidate_id,
                ))
                blocked.add(candidate.candidate_id)

    # Propagate rejected endpoints independently of batch order.
    changed = True

    while changed:
        changed = False

        for candidate in batch.candidates:
            relation = candidate.relation

            if (
                relation is not None
                and candidate.candidate_id not in blocked
                and relation.earlier_candidate_id in blocked
            ):
                findings.append(ValidationFinding(
                    ValidationReason.REJECTED_ENDPOINT,
                    candidate_id=candidate.candidate_id,
                ))

                blocked.add(candidate.candidate_id)
                changed = True

    return ValidationReport(
        admission=admission,
        findings=tuple(dict.fromkeys(findings)),
    )
