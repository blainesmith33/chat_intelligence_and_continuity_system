"""Experimental semantic candidate contract.

Candidates are untrusted interpretations, not admitted evidence,
authoritative project state, or present-day execution authorization.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Protocol

from cics.claim_language import ClaimKind
from cics.claim_interpreter import ClaimReading
from cics.provenance import blake3_hex
from cics.semantic_evidence import EvidenceEnvelope


SCHEMA_VERSION = "cics.semantic-candidate.v1"


def canonical_digest(value) -> str:
    return blake3_hex(json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8"))


def require_text(value, name, limit=4096):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > limit
    ):
        raise ValueError(f"Invalid {name}")


class Polarity(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    UNCERTAIN = "uncertain"


class AssertionMode(StrEnum):
    DIRECT = "direct"
    REPORTED = "reported"
    QUOTED = "quoted"
    DRAFT = "draft"
    CONDITIONAL = "conditional"
    HYPOTHETICAL = "hypothetical"
    UNKNOWN = "unknown"


class RelationKind(StrEnum):
    CONTRADICTION = "contradiction"
    CORRECTION = "correction"
    TRANSITION = "transition"
    DIFFERENT_SCOPE = "different_scope"
    DIFFERENT_ATTEMPT = "different_attempt"


class AbstentionReason(StrEnum):
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    AMBIGUOUS_REFERENCE = "ambiguous_reference"
    AMBIGUOUS_SCOPE = "ambiguous_scope"
    UNCERTAIN_ENTAILMENT = "uncertain_entailment"
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    CONTEXT_TRUNCATED = "context_truncated"
    BACKEND_FAILURE = "backend_failure"


@dataclass(frozen=True)
class CandidateRelation:
    kind: RelationKind
    earlier_candidate_id: str
    supporting_handles: tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.kind, RelationKind):
            raise ValueError("Invalid relation kind")

        require_text(
            self.earlier_candidate_id,
            "earlier candidate ID",
            128,
        )

        validate_handles(self.supporting_handles)


def validate_handles(handles):
    if (
        type(handles) is not tuple
        or not handles
        or len(handles) > 128
    ):
        raise ValueError("Invalid evidence handle collection")

    for handle in handles:
        require_text(handle, "evidence handle", 128)

    if len(set(handles)) != len(handles):
        raise ValueError("Duplicate evidence handles")


@dataclass(frozen=True)
class SemanticCandidate:
    reading: str
    facet: str
    kind: ClaimKind
    proposition: str
    polarity: Polarity
    actor: str
    scope: str
    assertion_mode: AssertionMode
    assertion_handle: str
    supporting_handles: tuple[str, ...]
    qualifications: tuple[str, ...] = ()
    event_time: str | None = None
    relation: CandidateRelation | None = None

    def __post_init__(self):
        for name in (
            "reading", "facet", "proposition", "actor",
            "scope", "assertion_handle",
        ):
            require_text(getattr(self, name), name)

        if not isinstance(self.kind, ClaimKind):
            raise ValueError("Invalid claim kind")

        if not isinstance(self.polarity, Polarity):
            raise ValueError("Invalid polarity")

        if not isinstance(self.assertion_mode, AssertionMode):
            raise ValueError("Invalid assertion mode")

        validate_handles(self.supporting_handles)

        if self.assertion_handle not in self.supporting_handles:
            raise ValueError("Assertion handle must be supported")

        if (
            type(self.qualifications) is not tuple
            or len(self.qualifications) > 32
        ):
            raise ValueError("Invalid qualifications")

        for qualification in self.qualifications:
            require_text(qualification, "qualification")

        if self.event_time is not None:
            require_text(self.event_time, "event time", 256)

        if (
            self.relation is not None
            and not isinstance(self.relation, CandidateRelation)
        ):
            raise ValueError("Invalid candidate relation")

    @property
    def candidate_id(self) -> str:
        return "candidate-" + canonical_digest(asdict(self))


@dataclass(frozen=True)
class CandidateAbstention:
    reading: str
    facet: str
    reason: AbstentionReason
    detail: str

    def __post_init__(self):
        require_text(self.reading, "reading")
        require_text(self.facet, "facet")
        require_text(self.detail, "abstention detail")

        if not isinstance(self.reason, AbstentionReason):
            raise ValueError("Invalid abstention reason")


@dataclass(frozen=True)
class SemanticRequest:
    question: str
    readings: tuple[ClaimReading, ...]
    evidence: EvidenceEnvelope

    def __post_init__(self):
        require_text(self.question, "question")

        if (
            type(self.readings) is not tuple
            or not self.readings
            or not all(
                isinstance(r, ClaimReading)
                for r in self.readings
            )
        ):
            raise ValueError("Invalid question readings")

        if len({r.name for r in self.readings}) != len(self.readings):
            raise ValueError("Duplicate reading names")

        for reading in self.readings:
            if (
                not reading.facets
                or len({f.name for f in reading.facets})
                != len(reading.facets)
            ):
                raise ValueError("Invalid reading facets")

        if not isinstance(self.evidence, EvidenceEnvelope):
            raise ValueError("Invalid evidence envelope")

    @property
    def digest(self) -> str:
        return canonical_digest({
            "schema_version": SCHEMA_VERSION,
            "question": self.question,
            "readings": [asdict(r) for r in self.readings],
            "evidence_digest": self.evidence.digest,
        })


@dataclass(frozen=True)
class CandidateBatch:
    request_digest: str
    backend_id: str
    candidates: tuple[SemanticCandidate, ...] = ()
    abstentions: tuple[CandidateAbstention, ...] = ()
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self):
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError("Unsupported candidate schema")

        require_text(self.request_digest, "request digest", 128)
        require_text(self.backend_id, "backend ID", 256)

        if (
            type(self.candidates) is not tuple
            or len(self.candidates) > 128
            or not all(
                isinstance(c, SemanticCandidate)
                for c in self.candidates
            )
        ):
            raise ValueError("Invalid candidate collection")

        if (
            type(self.abstentions) is not tuple
            or len(self.abstentions) > 128
            or not all(
                isinstance(a, CandidateAbstention)
                for a in self.abstentions
            )
        ):
            raise ValueError("Invalid abstention collection")

        identifiers = [c.candidate_id for c in self.candidates]

        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Duplicate semantic candidates")

    @property
    def digest(self) -> str:
        return canonical_digest(asdict(self))


class SemanticAdapter(Protocol):
    """Backend interface; outputs remain untrusted."""

    def propose(self, request: SemanticRequest) -> CandidateBatch:
        ...


@dataclass(frozen=True)
class StubSemanticAdapter:
    """Controlled candidate producer for development and replay."""

    candidates: tuple[SemanticCandidate, ...] = ()
    abstentions: tuple[CandidateAbstention, ...] = ()
    backend_id: str = "cics.stub.v1"

    def propose(self, request: SemanticRequest) -> CandidateBatch:
        return CandidateBatch(
            request_digest=request.digest,
            backend_id=self.backend_id,
            candidates=self.candidates,
            abstentions=self.abstentions,
        )
