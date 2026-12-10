"""Interpret explicit conversation claims within returned canonical source spans."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from cics.claim_language import (
    Change, ClaimKind, clause_spans, decompose_clause, has_multiple_actions, is_reference,
    kind_is_status, normalize, object_name, reply_signal, subject_name,
)
from cics.evidence import Citation, EvidenceAssessment, EvidenceClaim, EvidenceStatus, assess_evidence
from cics.provenance import blake3_hex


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
    allow_cross_scope: bool = False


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
    linked_to: str | None = None
    change: Change = Change.NONE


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
    change: Change = Change.NONE
    setting: tuple[str, str] | None = None
    asks_permission: bool = False
    linked_to: str | None = None

    @property
    def assertion(self) -> SourcePassage:
        final_message = self.passages[-1].citation.message_id
        return next(p for p in self.passages if p.citation.message_id == final_message)


_TOOL_CHECK = re.compile(
    r"check:\s*(?P<subject>[^\r\n]+)\r?\n"
    r"(?:command|test):\s*[^\r\n]+\r?\n"
    r"exit code:\s*0\r?\nresult:\s*(?:pass|passed|ok)\s*",
    re.I,
)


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


def _statements(message, spans):
    role = message["role"]
    content = message["content"]
    if role == "tool" and message.get("content_type") == "execution_output":
        check = _TOOL_CHECK.fullmatch(content)
        proof = _passages(message, spans, 0, len(content)) if check else ()
        if proof:
            yield _Statement(ClaimKind.VERIFIED_COMPLETION, normalize(check["subject"]), "yes", proof)
        return
    if role not in {"user", "assistant"}:
        return
    for start, end in clause_spans(content):
        pieces = decompose_clause(content[start:end], role)
        if not pieces or not _passages(message, spans, start, end):
            continue
        for left, right, parsed in pieces:
            proof = _passages(message, spans, start + left, start + right)
            yield _Statement(
                parsed.kind, parsed.argument, parsed.value, proof,
                parsed.change, parsed.setting, parsed.asks_permission,
            )


class _ConversationLinks:
    def __init__(self, messages, graph_nodes):
        self.messages = messages
        self.nodes = {}
        self.by_message = {}
        for node in graph_nodes:
            node_id = node["node_id"]
            message_id = node.get("message_id")
            if node_id in self.nodes or (message_id is not None and message_id in self.by_message):
                raise ValueError("Conversation graph identifiers must be unique")
            self.nodes[node_id] = node
            if message_id is not None:
                self.by_message[message_id] = node
        self._lineage = {}

    def _parent(self, identifier):
        current = self.messages[identifier]
        node = self.by_message.get(identifier)
        if node is None:
            candidate = current.get("parent_message_id")
        else:
            candidate = None
            seen = {node["node_id"]}
            while node["parent_node_id"] is not None:
                key = node["parent_node_id"]
                node = self.nodes.get(key)
                if key in seen or node is None or node["document_id"] != current["document_id"]:
                    return None
                seen.add(key)
                candidate = node.get("message_id")
                if candidate is not None:
                    break
        parent = self.messages.get(candidate)
        if parent is None or parent["document_id"] != current["document_id"]:
            return None
        return candidate if parent["source_order"] < current["source_order"] else None

    def ancestors(self, identifier):
        if identifier not in self._lineage:
            lineage = []
            parent = self._parent(identifier)
            while parent is not None:
                lineage.append(parent)
                parent = self._parent(parent)
            self._lineage[identifier] = tuple(lineage)
        return self._lineage[identifier]

    def visible_parent(self, identifier):
        for parent in self.ancestors(identifier):
            msg = self.messages[parent]
            internal = msg["role"] == "assistant" and (
                msg.get("content_type") in {"thoughts", "reasoning_recap"}
                or msg.get("metadata", {}).get("channel") == "analysis"
            )
            if not internal:
                return parent
        return None


def _reply_statement(message, spans, parents, parent_message, parent_spans, direct):
    # Require a fully covered, unique grammatical antecedent within the reply's section.
    if len(parents) != 1:
        return None
    parent, = parents
    single_clause = "".join(p.text for p in parent.passages).strip() == parent_message["content"].strip()
    if not single_clause and parent.linked_to is None and not (
        kind_is_status(parent.kind) and _passages(parent_message, parent_spans, 0, len(parent_message["content"]))
    ):
        return None
    identifier = parent_message["message_id"]
    approval = reply_signal(message["content"])
    if approval and message["role"] == "user":
        proof = _passages(message, spans, 0, len(message["content"]))
        if not proof:
            return None
        if parent.kind in {ClaimKind.PROPOSAL, ClaimKind.RECOMMENDATION} and parent_message["role"] == "assistant":
            if has_multiple_actions(parent.argument):
                return None
            if approval == "instruct":
                kind = ClaimKind.INSTRUCTION
            elif approval == "approve" or (approval == "assent" and parent.asks_permission):
                kind = ClaimKind.AUTHORIZATION
            else:
                return None
            return _Statement(kind, parent.argument, "yes", parent.passages + proof,
                              setting=parent.setting, linked_to=identifier)
        if kind_is_status(parent.kind) and approval in {"negative", "positive", "transition"}:
            value = "no" if approval == "negative" else "yes"
            change = Change.TRANSITION if approval == "transition" else Change.CORRECTION
            return _Statement(parent.kind, parent.argument, value, parent.passages + proof,
                              change, linked_to=identifier)

    if len(direct) == 1 and is_reference(direct[0].argument):
        statement = direct[0]
        if "".join(p.text for p in statement.passages).strip() != message["content"].strip():
            return None
        if kind_is_status(parent.kind) and kind_is_status(statement.kind):
            return replace(statement, argument=parent.argument,
                           passages=parent.passages + statement.passages, linked_to=identifier)
        if statement.kind is ClaimKind.INSTRUCTION and parent.kind in {
            ClaimKind.PROPOSAL, ClaimKind.RECOMMENDATION, ClaimKind.INSTRUCTION,
        } and not has_multiple_actions(parent.argument):
            return replace(statement, argument=parent.argument,
                           passages=parent.passages + statement.passages, linked_to=identifier)
    return None


def _gather(chunks, messages, links):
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
    by_message_scope = {}
    ordered_scopes = sorted(by_scope, key=lambda scope: (
        messages[scope[0]]["document_id"], messages[scope[0]]["source_order"], scope[1] or "",
    ))
    for identifier, section in ordered_scopes:
        spans = by_scope[identifier, section]
        spans.sort(key=lambda span: (span[0], -span[1], span[2]["chunk_id"]))
        message = messages[identifier]
        statements = list(_statements(message, spans))
        parent_id = links.visible_parent(identifier)
        if parent_id is not None:
            resolved = _reply_statement(
                message, spans, by_message_scope.get((parent_id, section), ()),
                messages[parent_id], by_scope.get((parent_id, section), []), statements,
            )
            if resolved:
                statements = [resolved]
        statements = [statement for statement in statements if not is_reference(statement.argument)]
        by_message_scope[identifier, section] = statements
        observations.extend(statements)
    return observations


def _compare_scopes(assessment, source_by_claim, links):
    """Incompatible values require a common conversational scope to conflict."""
    if assessment.status is not EvidenceStatus.CONTRADICTORY:
        return assessment
    by_reading = []
    for reading in assessment.readings:
        conflicts = []
        for facet in reading.conflicting:
            candidates = [claim for claim in reading.claims if claim.requirement == facet]
            for index, first in enumerate(candidates):
                a = source_by_claim[first.claim_id]
                for second in candidates[index + 1:]:
                    b = source_by_claim[second.claim_id]
                    if first.value == second.value or (a.document_id, a.section) != (b.document_id, b.section):
                        continue
                    aid, bid = a.citation.message_id, b.citation.message_id
                    if aid == bid or aid in links.ancestors(bid) or bid in links.ancestors(aid):
                        conflicts.append(facet)
                        break
                else:
                    continue
                break
        by_reading.append(replace(reading, conflicting=tuple(conflicts)))
    status = EvidenceStatus.CONTRADICTORY if any(r.conflicting for r in by_reading) else EvidenceStatus.AMBIGUOUS
    return replace(assessment, status=status, readings=tuple(by_reading))


def _coherent_coverage(reading, source_by_claim, links, facets):
    for claim in reading.claims:
        leaf = source_by_claim[claim.claim_id]
        path = {leaf.citation.message_id, *links.ancestors(leaf.citation.message_id)}
        covered = {
            other.requirement for other in reading.claims
            if (source := source_by_claim[other.claim_id]).citation.message_id in path
            and (source.document_id, source.section) == (leaf.document_id, leaf.section)
        }
        if facets <= covered:
            return True
    return False


def interpret_claims(
    readings: Iterable[ClaimReading],
    retrieved_chunks: Iterable[Mapping[str, Any]],
    *,
    messages: Mapping[str, Mapping[str, Any]],
    current: bool = True,
    graph_nodes: Iterable[Mapping[str, Any]] = (),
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
    links = _ConversationLinks(messages, graph_nodes)
    statements = _gather(chunks, messages, links)
    statements.sort(key=lambda statement: (
        statement.assertion.document_id, statement.assertion.source_order,
        statement.assertion.citation.start_offset, statement.kind.value,
    ))
    requirements, claims, observations = {}, [], []
    source_by_claim = {}
    for reading in plan:
        requirements[reading.name] = tuple(facet.name for facet in reading.facets)
        for facet in reading.facets:
            aliases = {subject_name(normalize(name)) for name in facet.subjects}
            if not aliases or not all(aliases):
                raise ValueError("Each question facet requires a subject")
            previous = defaultdict(list)
            for statement in statements:
                first = statement.assertion
                if reading.documents and first.document_id not in reading.documents:
                    continue
                if reading.section is not None and reading.section != first.section:
                    continue
                setting_subject, setting_value = statement.setting or ("", "")
                setting_subject = subject_name(setting_subject)
                targets = {object_name(statement.argument), subject_name(statement.argument), setting_subject}
                if aliases.isdisjoint(targets):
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
                    earlier = previous[scope]
                    replace_old = statement.change is Change.TRANSITION or (
                        current and statement.change is Change.CORRECTION
                    )
                    ancestor_ids = set(links.ancestors(first.citation.message_id)) if replace_old else set()
                    revised = tuple(
                        claim_id for last, claim_id in earlier
                        if last.citation.message_id in ancestor_ids
                        and (statement.linked_to is None or last.citation.message_id == statement.linked_to)
                        and (
                            last.role == first.role
                            or (first.role == "user" and statement.linked_to == last.citation.message_id)
                        )
                    )
                    claim = EvidenceClaim(
                        f"claim-{len(claims) + 1}", reading.name, facet.name, value,
                        tuple(p.citation for p in statement.passages), revised, first.citation,
                    )
                    claims.append(claim)
                    source_by_claim[claim.claim_id] = first
                    earlier.append((first, claim.claim_id))
                observations.append(Observation(
                    reading.name, facet.name, statement.kind, value, statement.passages,
                    statement.change is Change.CORRECTION, claim.claim_id if claim else None,
                    statement.linked_to, statement.change,
                ))
    assessment = assess_evidence(requirements, claims, chunks=chunks, messages=messages)
    assessment = _compare_scopes(assessment, source_by_claim, links)
    if assessment.status is EvidenceStatus.SUPPORTED and len(plan[0].facets) > 1 and not plan[0].allow_cross_scope:
        if not _coherent_coverage(assessment.readings[0], source_by_claim, links, set(requirements[plan[0].name])):
            assessment = replace(assessment, status=EvidenceStatus.PARTIAL)
    return ClaimInterpretation(assessment, tuple(observations))
