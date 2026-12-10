"""Assess explicit claims against the source spans returned to a CICS consumer."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class EvidenceStatus(StrEnum):
    SUPPORTED = "supported"
    PARTIAL = "partial"
    UNSUPPORTED = "unsupported"
    AMBIGUOUS = "ambiguous"
    CONTRADICTORY = "contradictory"


@dataclass(frozen=True)
class Citation:
    chunk_id: str
    message_id: str
    start_offset: int
    end_offset: int


@dataclass(frozen=True)
class EvidenceClaim:
    """An interpreted proposition with source citations and an optional explicit revision."""

    claim_id: str
    reading: str
    requirement: str
    value: str
    citations: tuple[Citation, ...]
    supersedes: tuple[str, ...] = ()
    assertion: Citation | None = None


@dataclass(frozen=True)
class ReadingAssessment:
    reading: str
    missing: tuple[str, ...]
    conflicting: tuple[str, ...]
    claims: tuple[EvidenceClaim, ...]


@dataclass(frozen=True)
class EvidenceAssessment:
    status: EvidenceStatus
    readings: tuple[ReadingAssessment, ...]
    superseded: tuple[EvidenceClaim, ...]


def _citation_position(
    citation: Citation,
    chunks: Mapping[str, Mapping[str, Any]],
    messages: Mapping[str, Mapping[str, Any]],
) -> tuple[tuple[str, str | None], tuple[int, int, int]]:
    chunk = chunks.get(citation.chunk_id)
    message = messages.get(citation.message_id)
    if chunk is None or message is None:
        raise ValueError("Evidence citation must resolve to a returned chunk and a canonical message")
    start, end = citation.start_offset, citation.end_offset
    document = chunk["document_id"]
    if (
        message["document_id"] != document
        or not 0 <= start < end <= len(message["content"])
        or not any(
            span["message_id"] == citation.message_id
            and span["start_offset"] <= start < end <= span["end_offset"]
            for span in chunk["source_spans"]
        )
    ):
        raise ValueError("Evidence citation falls outside its returned source span")
    return (document, chunk.get("section")), (message["source_order"], start, end)


def assess_evidence(
    requirements: Mapping[str, Sequence[str]],
    claims: Iterable[EvidenceClaim],
    *,
    chunks: Mapping[str, Mapping[str, Any]],
    messages: Mapping[str, Mapping[str, Any]],
) -> EvidenceAssessment:
    """Evaluate cited claims supplied by an interpreter or reviewer.

    Readings map to distinct required facets. Values are normalized by the
    interpreter, and differing values for the same reading and facet conflict.
    An explicit revision requires later source evidence in the same conversation
    and section. Ordering alone carries no authority to retract a claim.
    """
    if not requirements or any(
        not reading or not facets or isinstance(facets, str) or any(not facet for facet in facets)
        or len(facets) != len(set(facets))
        for reading, facets in requirements.items()
    ):
        raise ValueError("Supply at least one reading with distinct named requirements")

    indexed: dict[str, EvidenceClaim] = {}
    locations = {}
    for claim in claims:
        if not claim.claim_id or claim.claim_id in indexed:
            raise ValueError("Evidence claim IDs must be nonempty and unique")
        if claim.requirement not in requirements.get(claim.reading, ()):
            raise ValueError("Evidence claim refers to an unknown reading or requirement")
        if not claim.value.strip() or not claim.citations:
            raise ValueError("Evidence claims require a value and source citations")
        positions = [_citation_position(c, chunks, messages) for c in claim.citations]
        scopes = {scope for scope, _ in positions}
        if len(scopes) != 1:
            raise ValueError("A claim's citations must share a conversation and section")
        start = min((order, start) for _, (order, start, _) in positions)
        if claim.assertion is not None:
            if claim.assertion not in claim.citations:
                raise ValueError("An assertion citation must be part of the claim's evidence")
            _, (order, offset, _) = positions[claim.citations.index(claim.assertion)]
            start = (order, offset)
        end = max((order, end) for _, (order, _, end) in positions)
        locations[claim.claim_id] = (scopes.pop(), start, end)
        indexed[claim.claim_id] = claim

    superseded = set()
    for claim in indexed.values():
        scope, start, _ = locations[claim.claim_id]
        for revision in claim.supersedes:
            prior = indexed.get(revision)
            if prior is None or (prior.reading, prior.requirement) != (claim.reading, claim.requirement):
                raise ValueError("A revision must identify an existing claim for the same reading and requirement")
            prior_scope, _, prior_end = locations[revision]
            if scope != prior_scope or start < prior_end:
                raise ValueError("A revision must cite later evidence in the same conversation and section")
            superseded.add(revision)

    by_reading = defaultdict(list)
    for claim in indexed.values():
        if claim.claim_id not in superseded:
            by_reading[claim.reading].append(claim)

    assessments = []
    for reading, facets in requirements.items():
        relevant = tuple(by_reading[reading])
        values = defaultdict(set)
        for claim in relevant:
            values[claim.requirement].add(claim.value)
        assessments.append(ReadingAssessment(
            reading,
            tuple(facet for facet in facets if not values[facet]),
            tuple(facet for facet in facets if len(values[facet]) > 1),
            relevant,
        ))

    evidenced = [reading for reading in assessments if reading.claims]
    if not evidenced:
        status = EvidenceStatus.UNSUPPORTED
    elif len(evidenced) > 1:
        status = EvidenceStatus.AMBIGUOUS
    elif evidenced[0].conflicting:
        status = EvidenceStatus.CONTRADICTORY
    elif len(assessments) > 1 or evidenced[0].missing:
        status = EvidenceStatus.PARTIAL
    else:
        status = EvidenceStatus.SUPPORTED
    return EvidenceAssessment(
        status, tuple(assessments),
        tuple(claim for claim in indexed.values() if claim.claim_id in superseded),
    )
