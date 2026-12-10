"""Interpret explicit conversation claims within returned canonical source spans."""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from cics.evidence import Citation, EvidenceAssessment, EvidenceClaim, assess_evidence
from cics.provenance import blake3_hex


class ClaimKind(StrEnum):
    DISCUSSION = "discussion"
    PROPOSAL = "proposal"
    RECOMMENDATION = "recommendation"
    INSTRUCTION = "instruction"
    AUTHORIZATION = "authorization"
    DECISION = "decision"
    PLAN = "plan"
    IMPLEMENTATION = "implementation"
    REPORTED_COMPLETION = "reported_completion"
    VERIFIED_COMPLETION = "verified_completion"


@dataclass(frozen=True)
class ClaimFacet:
    name: str
    subjects: tuple[str, ...]
    kind: ClaimKind
    choice: bool = False


@dataclass(frozen=True)
class ClaimReading:
    name: str
    facets: tuple[ClaimFacet, ...]
    documents: tuple[str, ...] = ()
    section: str | None = None


@dataclass(frozen=True)
class SourcePassage:
    citation: Citation
    text: str
    document_id: str
    section: str | None
    language: str | None
    chunk_ordinal: int
    role: str
    source_order: int
    created_at: str | None
    source_locator: tuple[str, str]
    content_hash: str


@dataclass(frozen=True)
class Observation:
    reading: str
    facet: str
    kind: ClaimKind
    value: str
    passages: tuple[SourcePassage, ...]
    correction: bool
    claim_id: str | None


@dataclass(frozen=True)
class ClaimInterpretation:
    assessment: EvidenceAssessment
    observations: tuple[Observation, ...]


@dataclass(frozen=True)
class _Statement:
    kind: ClaimKind
    argument: str
    value: str
    passages: tuple[SourcePassage, ...]
    correction: bool = False
    setting: tuple[str, str] | None = None


def _normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


_ACTION_OBJECT = re.compile(
    r"^(?:to )?(?:use|keep|set|add|enable|install|build|remove|run|save|create|"
    r"update|deploy|switch to|leave|implement|verify|complete)\s+"
)


def _object(argument: str) -> str:
    argument = _ACTION_OBJECT.sub("", argument)
    return re.sub(r"^(?:the|a|an)\s+", "", argument)


_FENCE = re.compile(r"^\s*(?:`{3,}|~{3,})")
_SENTENCES = re.compile(r"[^\r\n]+")
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])[ \t]+(?=[A-Z*])")
_LIST_PREFIX = re.compile(r"^\s*(?:[-+*]\s+|\d+[.)]\s+)")
_CORRECTION = re.compile(r"^(?:correction|revision|updated decision|change of plan)\s*:\s*", re.I)
_CONDITIONAL = re.compile(r"\b(?:if|unless|assuming|should we|would we|could we)\b", re.I)
_BARE_APPROVAL = re.compile(r"(?:approved|i approve|i authorize it)[.!]?", re.I)
_COORDINATED_ACTION = re.compile(r"\b(?:and|or|then)\b|[,;]", re.I)
_SETTING = (
    re.compile(r"^set\s+(.+?)\s+to\s+(.+)$"),
    re.compile(r"^(?:use\s+)?(.+?)\s+for\s+(.+)$"),
)
_TOOL_CHECK = re.compile(
    r"check:\s*(?P<subject>[^\r\n]+)\r?\n"
    r"(?:command|test):\s*[^\r\n]+\r?\n"
    r"exit code:\s*0\r?\nresult:\s*(?:pass|passed|ok)\s*",
    re.I,
)
_SPEECH = (
    (ClaimKind.AUTHORIZATION, r"(?:i|we) (?P<neg>do not |don't )?(?:approve|authorize|permit) (?P<arg>.+)"),
    (ClaimKind.DECISION, r"(?:(?:i|we) (?:decided to|chose to|choose to|chose|choose|settled on)|(?:final )?decision:) (?P<arg>.+)"),
    (ClaimKind.PLAN, r"(?:i|we) (?:plan to|will|intend to|am going to|are going to) (?P<arg>.+)"),
    (ClaimKind.PLAN, r"(?:i'll|we'll) (?P<arg>.+)"),
    (ClaimKind.PROPOSAL, r"(?:(?:i|we) (?:propose|suggest|would like to|want to|could)|proposal:) (?P<arg>.+)"),
    (ClaimKind.RECOMMENDATION, r"(?:(?:i|we) recommend|my recommendation is(?: to)?|recommendation:) (?P<arg>.+)"),
    (ClaimKind.DISCUSSION, r"(?:(?:i|we) (?:discussed|talked about|considered)|what about) (?P<arg>.+)"),
    (ClaimKind.REPORTED_COMPLETION, r"(?:i|we) (?P<neg>did not |didn't )?(?:completed|complete|finished|finish|verified|tested|confirmed) (?P<arg>.+)"),
    (ClaimKind.REPORTED_COMPLETION, r"(?P<arg>.+?) (?:is|are|was|were) (?P<neg>not )?(?:complete|finished|done|working|verified)"),
    (ClaimKind.REPORTED_COMPLETION, r"(?P<arg>.+?) (?P<neg>did not |didn't )?(?:passed|pass|failed)"),
    (ClaimKind.IMPLEMENTATION, r"(?:i|we) (?P<neg>did not |didn't )?(?:implemented|implement|added|add|created|create|built|build|enabled|enable|fixed|fix|set up) (?P<arg>.+)"),
    (ClaimKind.IMPLEMENTATION, r"(?P<arg>.+?) (?:is|are|was|were) (?P<neg>not )?(?:implemented|installed|enabled|deployed)"),
    (ClaimKind.INSTRUCTION, r"(?:please |(?:let's )?go ahead and |you must )?(?P<arg>(?:use|keep|set|add|enable|install|build|remove|run|save|create|update|deploy|switch|leave) .+)"),
)
_PATTERNS = tuple((kind, re.compile(pattern)) for kind, pattern in _SPEECH)
_USER_AUTHORITY = {ClaimKind.AUTHORIZATION, ClaimKind.DECISION}


def _clauses(content: str):
    fence = None
    for line in _SENTENCES.finditer(content):
        text = line[0]
        anchor = _FENCE.match(text)
        if anchor:
            marker = anchor[0].strip()
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not text[anchor.end():].strip():
                fence = None
            continue
        if fence or not text.strip() or text.lstrip().startswith((">", "#", "|", '"', "“", "'")):
            continue
        offsets = [0, *(match.end() for match in _SENTENCE_BREAK.finditer(text)), len(text)]
        for first, last in zip(offsets, offsets[1:]):
            part = text[first:last]
            start = line.start() + first + len(part) - len(part.lstrip())
            end = line.start() + first + len(part.rstrip())
            if start < end:
                yield start, end


def _passages(
    message: Mapping[str, Any],
    spans: list[tuple[int, int, Mapping[str, Any]]],
    start: int,
    end: int,
) -> tuple[SourcePassage, ...]:
    """Cover a whole clause with one or more returned intervals."""
    cursor = start
    passages = []
    locator = message["source_locator"]
    for left, right, chunk in spans:
        if left > cursor:
            break
        if right <= cursor:
            continue
        stop = min(right, end)
        passages.append(SourcePassage(
            Citation(chunk["chunk_id"], message["message_id"], cursor, stop),
            message["content"][cursor:stop], message["document_id"], chunk.get("section"),
            chunk.get("language"), chunk["chunk_ordinal"], message["role"],
            message["source_order"], message.get("created_at"),
            (locator["locator_type"], locator["value"]), message["content_hash"],
        ))
        if stop == end:
            return tuple(passages)
        cursor = stop
    return ()


def _plain(text: str) -> str:
    return _LIST_PREFIX.sub("", text).replace("**", "").replace("`", "").replace("’", "'").strip()


def _statements(message, spans):
    role = message["role"]
    content = message["content"]
    if role == "tool" and message.get("content_type") == "execution_output":
        check = _TOOL_CHECK.fullmatch(content)
        proof = _passages(message, spans, 0, len(content)) if check else ()
        if proof:
            yield _Statement(ClaimKind.VERIFIED_COMPLETION, _normalize(check["subject"]), "yes", proof)
        return
    if role not in {"user", "assistant"}:
        return
    for start, end in _clauses(content):
        clause = _plain(content[start:end])
        if not clause or clause.endswith("?") or _CONDITIONAL.search(clause):
            continue
        revised = _CORRECTION.match(clause)
        body = _normalize(clause[revised.end():] if revised else clause).rstrip(".!")
        for kind, pattern in _PATTERNS:
            match = pattern.fullmatch(body)
            if match is None:
                continue
            proof = _passages(message, spans, start, end)
            if not proof:
                break
            if kind in _USER_AUTHORITY and role != "user":
                break
            if kind is ClaimKind.INSTRUCTION and role == "assistant":
                kind = ClaimKind.RECOMMENDATION
            argument = match["arg"]
            negative = bool(match.groupdict().get("neg")) or body.endswith(" failed")
            setting = None
            if kind in {ClaimKind.DECISION, ClaimKind.INSTRUCTION, ClaimKind.RECOMMENDATION}:
                setter, choice = (pattern.fullmatch(argument) for pattern in _SETTING)
                if setter:
                    setting = (setter[1], setter[2])
                elif choice:
                    setting = (choice[2], choice[1])
            yield _Statement(kind, argument, "no" if negative else "yes", proof, bool(revised), setting)
            break


def _gather(chunks, messages):
    by_scope = defaultdict(list)
    checked_messages = set()
    for chunk in chunks.values():
        parts = []
        for span in chunk["source_spans"]:
            identifier = span["message_id"]
            message = messages.get(identifier)
            if message is None or message["document_id"] != chunk["document_id"]:
                raise ValueError("Returned span does not identify a message in its conversation")
            start, end = span["start_offset"], span["end_offset"]
            if not 0 <= start < end <= len(message["content"]):
                raise ValueError("Returned span exceeds its canonical message")
            if identifier not in checked_messages:
                if blake3_hex(message["content"].encode()) != message["content_hash"]:
                    raise ValueError("Canonical message content hash mismatch")
                checked_messages.add(identifier)
            by_scope[identifier, chunk.get("section")].append((start, end, chunk))
            parts.append(message["content"][start:end])
        if "\n".join(parts) != chunk["content"] or blake3_hex(chunk["content"].encode()) != chunk["content_hash"]:
            raise ValueError("Returned chunk content does not match its canonical spans")
    observations = []
    for (identifier, section), spans in by_scope.items():
        spans.sort(key=lambda span: (span[0], -span[1], span[2]["chunk_id"]))
        message = messages[identifier]
        statements = list(_statements(message, spans))
        observations.extend(statements)
        if message["role"] != "user" or not _BARE_APPROVAL.fullmatch(message["content"].strip()):
            continue
        parent_id = message.get("parent_message_id")
        parent_spans = by_scope.get((parent_id, section))
        parent = messages.get(parent_id)
        if parent_spans is None or parent is None or parent["role"] != "assistant":
            continue
        if parent["document_id"] != message["document_id"] or parent["source_order"] >= message["source_order"]:
            continue
        parent_spans.sort(key=lambda span: (span[0], -span[1], span[2]["chunk_id"]))
        parent_claims = list(_statements(parent, parent_spans))
        approval = _passages(message, spans, 0, len(message["content"]))
        if len(parent_claims) != 1 or not approval:
            continue
        proposal, = parent_claims
        parent_text = parent["content"].strip()
        if (
            proposal.kind not in {ClaimKind.PROPOSAL, ClaimKind.RECOMMENDATION}
            or "".join(p.text for p in proposal.passages).strip() != parent_text
            or _COORDINATED_ACTION.search(proposal.argument)
        ):
            continue
        observations.append(_Statement(
            ClaimKind.AUTHORIZATION, proposal.argument, "yes", proposal.passages + approval,
        ))
    return observations


def interpret_claims(
    readings: Iterable[ClaimReading],
    retrieved_chunks: Iterable[Mapping[str, Any]],
    *,
    messages: Mapping[str, Mapping[str, Any]],
    current: bool = True,
) -> ClaimInterpretation:
    """Interpret explicitly framed clauses for a structured, possibly multi-facet question."""
    plan = tuple(readings)
    if not plan or len({reading.name for reading in plan}) != len(plan):
        raise ValueError("Supply distinct question readings")
    chunks = {}
    for chunk in retrieved_chunks:
        identifier = chunk["chunk_id"]
        if identifier in chunks and chunk != chunks[identifier]:
            raise ValueError("Retrieved chunk records disagree for one canonical ID")
        chunks[identifier] = chunk
    statements = _gather(chunks, messages)
    statements.sort(key=lambda statement: (
        statement.passages[0].document_id, statement.passages[-1].source_order,
        statement.passages[-1].citation.start_offset, statement.kind.value,
    ))
    requirements, claims, observations = {}, [], []
    for reading in plan:
        requirements[reading.name] = tuple(facet.name for facet in reading.facets)
        for facet in reading.facets:
            aliases = {_object(_normalize(name)) for name in facet.subjects}
            if not aliases or not all(aliases):
                raise ValueError("Each question facet requires a subject")
            previous = defaultdict(list)
            for statement in statements:
                first = statement.passages[0]
                if reading.documents and first.document_id not in reading.documents:
                    continue
                if reading.section is not None and reading.section != first.section:
                    continue
                setting_subject, setting_value = statement.setting or ("", "")
                setting_subject = _object(setting_subject)
                if not (_object(statement.argument) in aliases or setting_subject in aliases):
                    continue
                value = statement.value
                applicable = statement.kind == facet.kind
                if facet.choice:
                    applicable = applicable and setting_subject in aliases
                    if applicable:
                        value = setting_value
                claim = None
                if applicable:
                    scope = (first.document_id, first.section)
                    # A speaker can correct their own earlier assertion in the same scope.
                    earlier = previous[scope, statement.passages[-1].role]
                    revised = tuple(
                        claim_id for last, claim_id in earlier
                        if last <= (first.source_order, first.citation.start_offset)
                    ) if current and statement.correction else ()
                    claim = EvidenceClaim(
                        f"claim-{len(claims) + 1}", reading.name, facet.name, value,
                        tuple(p.citation for p in statement.passages), revised,
                    )
                    claims.append(claim)
                    last = statement.passages[-1]
                    earlier.append(((last.source_order, last.citation.end_offset), claim.claim_id))
                observations.append(Observation(
                    reading.name, facet.name, statement.kind, value, statement.passages,
                    statement.correction, claim.claim_id if claim else None,
                ))
    return ClaimInterpretation(
        assess_evidence(requirements, claims, chunks=chunks, messages=messages),
        tuple(observations),
    )
