"""Opt-in question-aware evidence selection.

Original retrieval ordering remains available.
Selection does not modify source chunks or evidence text.
"""

from dataclasses import dataclass

from cics.semantic_candidates import canonical_digest
from cics.semantic_evidence import (
    EvidenceEnvelope,
    EvidenceLimits,
    build_evidence_envelope,
)
from cics.semantic_selection import (
    SELECTION_VERSION,
    STRATEGIES,
    order_chunks,
)


@dataclass(frozen=True)
class SelectionReceipt:
    schema_version: str
    strategy: str
    question_digest: str
    input_chunk_ids: tuple[str, ...]
    ordered_chunk_ids: tuple[str, ...]
    envelope_digest: str

    @property
    def digest(self):
        return canonical_digest({
            "schema_version": self.schema_version,
            "strategy": self.strategy,
            "question_digest": self.question_digest,
            "input_chunk_ids": self.input_chunk_ids,
            "ordered_chunk_ids": self.ordered_chunk_ids,
            "envelope_digest": self.envelope_digest,
        })


@dataclass(frozen=True)
class SelectedEvidence:
    envelope: EvidenceEnvelope
    receipt: SelectionReceipt


def select_evidence(
    question,
    chunks,
    *,
    messages,
    strategy="original",
    limits=None,
):
    if type(question) is not str or not question.strip():
        raise ValueError("Invalid selection question")

    if strategy not in STRATEGIES:
        raise ValueError("Unknown selection strategy")

    inventory = tuple(chunks)

    ordered = order_chunks(
        question,
        inventory,
        strategy,
    )

    envelope = build_evidence_envelope(
        ordered,
        messages=messages,
        limits=limits,
    )

    receipt = SelectionReceipt(
        schema_version=SELECTION_VERSION,
        strategy=strategy,
        question_digest=canonical_digest(question),
        input_chunk_ids=tuple(
            chunk["chunk_id"] for chunk in inventory
        ),
        ordered_chunk_ids=tuple(
            chunk["chunk_id"] for chunk in ordered
        ),
        envelope_digest=envelope.digest,
    )

    return SelectedEvidence(
        envelope=envelope,
        receipt=receipt,
    )


def verify_selected_evidence(
    selected,
    question,
    chunks,
    *,
    messages,
):
    rebuilt = select_evidence(
        question,
        chunks,
        messages=messages,
        strategy=selected.receipt.strategy,
        limits=selected.envelope.limits,
    )

    if rebuilt != selected:
        raise ValueError(
            "Selected evidence integrity mismatch"
        )

    return rebuilt
