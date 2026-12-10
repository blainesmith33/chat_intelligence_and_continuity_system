"""Bounded, immutable evidence envelopes for semantic interpretation.

This experimental module does not authorize execution, interpret claims,
or replace the deterministic claim interpreter.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from cics.evidence import Citation
from cics.provenance import blake3_hex


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return blake3_hex(encoded)


@dataclass(frozen=True)
class EvidenceLimits:
    max_spans: int = 128
    max_codepoints: int = 16000

    def __post_init__(self):
        for value in (self.max_spans, self.max_codepoints):
            if type(value) is not int or value < 1:
                raise ValueError("Evidence limits must be positive integers")


@dataclass(frozen=True)
class EvidenceSpan:
    handle: str
    citation: Citation
    document_id: str
    section: str | None
    language: str | None
    role: str
    source_order: int
    content_type: str | None
    parent_message_id: str | None
    source_locator: tuple[str, str]
    message_hash: str
    span_hash: str
    text: str


@dataclass(frozen=True)
class EvidenceEnvelope:
    schema_version: str
    spans: tuple[EvidenceSpan, ...]
    limits: EvidenceLimits
    omitted_handles: tuple[str, ...]
    digest: str

    @property
    def codepoints(self) -> int:
        return sum(len(span.text) for span in self.spans)

    @property
    def truncated(self) -> bool:
        return bool(self.omitted_handles)

    def resolve(self, handle: str) -> EvidenceSpan:
        for span in self.spans:
            if span.handle == handle:
                return span
        raise ValueError("Unknown or omitted evidence handle")


def build_evidence_envelope(
    retrieved_chunks: Iterable[Mapping[str, Any]],
    *,
    messages: Mapping[str, Mapping[str, Any]],
    limits: EvidenceLimits | None = None,
) -> EvidenceEnvelope:
    """Validate canonical spans and admit them within explicit limits.

    Input ranking order is preserved. Spans are never silently clipped.
    Duplicate chunk records are admitted only once.
    All supplied chunks are validated, including those omitted by limits.
    """
    limits = limits if limits is not None else EvidenceLimits()
    chunks = {}
    validated = []
    handles = set()

    for chunk in retrieved_chunks:
        chunk_id = chunk["chunk_id"]

        if chunk_id in chunks:
            if chunk != chunks[chunk_id]:
                raise ValueError("Conflicting canonical chunk records")
            continue

        chunks[chunk_id] = chunk
        parts = []

        if not chunk["source_spans"]:
            raise ValueError("Evidence chunk has no source spans")

        for source in chunk["source_spans"]:
            message_id = source["message_id"]
            message = messages.get(message_id)

            if (
                message is None
                or message["message_id"] != message_id
                or message["document_id"] != chunk["document_id"]
            ):
                raise ValueError("Invalid canonical message identity")

            content = message["content"]

            if blake3_hex(content.encode("utf-8")) != message["content_hash"]:
                raise ValueError("Canonical message hash mismatch")

            start = source["start_offset"]
            end = source["end_offset"]

            if (
                type(start) is not int
                or type(end) is not int
                or not 0 <= start < end <= len(content)
            ):
                raise ValueError("Invalid canonical source offsets")

            text = content[start:end]
            parts.append(text)
            locator = message["source_locator"]

            identity = {
                "chunk_id": chunk_id,
                "message_id": message_id,
                "document_id": message["document_id"],
                "start": start,
                "end": end,
                "section": chunk.get("section"),
                "language": chunk.get("language"),
                "role": message["role"],
                "source_order": message["source_order"],
                "content_type": message.get("content_type"),
                "parent_message_id": message.get("parent_message_id"),
                "source_locator": (
                    locator["locator_type"],
                    locator["value"],
                ),
                "message_hash": message["content_hash"],
                "span_hash": blake3_hex(text.encode("utf-8")),
            }

            handle = "evidence-" + _digest(identity)

            if handle in handles:
                continue

            handles.add(handle)

            validated.append(EvidenceSpan(
                handle=handle,
                citation=Citation(chunk_id, message_id, start, end),
                document_id=identity["document_id"],
                section=identity["section"],
                language=identity["language"],
                role=identity["role"],
                source_order=identity["source_order"],
                content_type=identity["content_type"],
                parent_message_id=identity["parent_message_id"],
                source_locator=identity["source_locator"],
                message_hash=identity["message_hash"],
                span_hash=identity["span_hash"],
                text=text,
            ))

        reconstructed = "\n".join(parts)

        if (
            reconstructed != chunk["content"]
            or blake3_hex(reconstructed.encode("utf-8"))
            != chunk["content_hash"]
        ):
            raise ValueError("Canonical chunk reconstruction mismatch")

    admitted = []
    omitted = []
    used = 0

    for span in validated:
        if (
            len(admitted) >= limits.max_spans
            or used + len(span.text) > limits.max_codepoints
        ):
            omitted.append(span.handle)
            continue

        admitted.append(span)
        used += len(span.text)

    payload = {
        "schema_version": "cics.semantic-evidence.v1",
        "limits": asdict(limits),
        "spans": [asdict(span) for span in admitted],
        "omitted_handles": omitted,
    }

    return EvidenceEnvelope(
        schema_version=payload["schema_version"],
        spans=tuple(admitted),
        limits=limits,
        omitted_handles=tuple(omitted),
        digest=_digest(payload),
    )
