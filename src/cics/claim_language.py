"""Conservative language rules for explicit and reply-dependent claims."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


class ClaimKind(StrEnum):
    DISCUSSION = "discussion"
    PROPOSAL = "proposal"
    RECOMMENDATION = "recommendation"
    INSTRUCTION = "instruction"
    AUTHORIZATION = "authorization"
    DECISION = "decision"
    PLAN = "plan"
    IMPLEMENTATION = "implementation"
    PARTIAL_IMPLEMENTATION = "partial_implementation"
    REPORTED_COMPLETION = "reported_completion"
    VERIFIED_COMPLETION = "verified_completion"
    UNRESOLVED_BLOCKER = "unresolved_blocker"


class Change(StrEnum):
    NONE = "none"
    CORRECTION = "correction"
    TRANSITION = "transition"


@dataclass(frozen=True)
class Clause:
    kind: ClaimKind
    argument: str
    value: str = "yes"
    change: Change = Change.NONE
    setting: tuple[str, str] | None = None
    asks_permission: bool = False


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().replace("’", "'").split())


_VERBS = (
    r"use|keep|set|add|enable|install|build|remove|run|save|create|update|deploy|"
    r"switch to|leave|implement|verify|complete|import|export|copy|paste|rename|"
    r"write|inspect|check|prepare|draft|give|provide|show|rerun|re-run|stop|start|"
    r"resume|continue|perform|do|archive|restore|rebuild|word|include"
)
_ACTION = re.compile(rf"^(?:to )?(?:{_VERBS})\s+")
_ARTICLES = re.compile(r"^(?:me\s+)?(?:the|a|an)\s+")
_LIST = re.compile(r"^\s*(?:[-+*]\s+|\d+[.)]\s+)")
_EMPHASIS = re.compile(r"(?<!\w)(\*{1,3}|_{1,3})(\S(?:.*?\S)?)\1(?!\w)")
_SENTENCE_BREAK = re.compile(r"[.!?](?:\*{1,3}|_{1,3})?[ \t]+(?=[^\s])")
_FENCE = re.compile(r"^\s*(?:`{3,}|~{3,})")
_CLAUSE_JOIN = re.compile(
    rf"(?:\s+and(?: then)?\s+|;\s+|,\s+(?=please\s+))"
    rf"(?=(?:please\s+)?(?:(?:{_VERBS})\s+|(?:i|we)\s+))",
    re.I,
)
_REVISION = re.compile(r"^(correction|revision|updated decision|change of plan|actually)\s*[:,]\s*")
_TRANSITION = re.compile(r"^(?:update|status update)\s*:\s*")
_CONDITIONAL = re.compile(r"\b(?:if|unless|assuming|pending approval|should we|would we|could we)\b")
_AUTH_QUESTION = re.compile(rf"(?:shall i|may i|should i|do you want me to|can i|would you like me to)\s+(?P<arg>(?:{_VERBS}) .+)")
_REQUEST_QUESTION = re.compile(rf"(?:could|can|would) you (?:please )?(?P<arg>(?:{_VERBS}) .+)")
_SETTING = (
    re.compile(r"^set\s+(.+?)\s+to\s+(.+)$"),
    re.compile(r"^(?:use\s+)?(.+?)\s+for\s+(.+)$"),
)
_SHORT_REPLY = {
    re.compile(r"(?:approved|i approve(?: it| that)?|i authorize it|(?:yes,? )?go ahead(?: with (?:it|that))?|please do)"): "approve",
    re.compile(r"(?:yes(?:,? please)?|sounds good|agreed)"): "assent",
    re.compile(r"(?:do (?:it|that)|(?:please )?(?:continue|proceed)(?: with (?:it|that))?)"): "instruct",
    re.compile(r"(?:no,? (?:not yet|it (?:did not|didn't) work)|not yet|it (?:did not|didn't) work|still failing)"): "negative",
    re.compile(r"(?:actually,? (?:it|that) worked|(?:never mind|nevermind|nvm),? it worked|no,? (?:it|that) worked)"): "positive",
    re.compile(r"(?:it|that) (?:worked|is now complete|is now done)|(?:it|that) works now"): "transition",
}
_REFERENCE = re.compile(r"(?:(?:for|with|to) )?(?:it|that|this|the same|that (?:change|step|one))")
_TRAILING = re.compile(r"\s*(?:,\s*)?(?:please|thanks|thank you)$")
_LEAD_IN = re.compile(r"^(?:at this point|for now|as of now|good|to clarify)[, ]+")
_QUALIFIER = re.compile(r"(?:,?\s+)(?P<tail>(?:but|except|although|with)\s+.+)$")
_NARROWED = re.compile(r"\b(?:only|partially|in part|prototype|remaining|unfinished|still pending|blocked|pending)\b")
_PENDING_CHECK = re.compile(r"\b(?:test(?:s|ing)?|verification|validation|deploy(?:ment)?) (?:is |are |remains? )?(?:still )?pending\b|\b(?:not|haven't|hasn't)\s+(?:yet\s+)?(?:tested|verified|deployed)\b")
_PLAIN_COMPLETE = r"complete|finished|done|working|verified"
_PASSIVE = re.compile(
    r"(?P<subject>.+?) (?:is|are|was|were|has been|have been) "
    r"(?P<now>now )?(?P<negative>not |never )?(?P<degree>actually |fully |partly |partially )?"
    rf"(?P<state>{_PLAIN_COMPLETE}|implemented|installed|enabled|deployed)"
    r"(?P<tail> yet| now| successfully| and safe to .+| and ready (?:for|to) .+| and verified(?: and locked)?|, verified, and locked)?"
)
_BLOCKER = re.compile(r"(?P<subject>.+?) (?:is|are|remains?) (?:still )?(?:blocked|pending|unresolved)(?: (?:by|on|until|because) .+)?")
_TEST_RESULT = re.compile(r"(?P<arg>.+?) (?P<neg>did not |didn't )?(?:passed|pass|failed)")
_SPEECH = (
    (ClaimKind.AUTHORIZATION, r"(?:i|we) (?P<neg>do not |don't |did not |didn't )?(?:approve|approved|authorize|authorized|permit|permitted) (?P<arg>.+)"),
    (ClaimKind.DECISION, r"(?:(?:i|we) (?:decided to|chose to|choose to|chose|choose|settled on)|(?:final )?decision:) (?P<arg>.+)"),
    (ClaimKind.PLAN, r"(?:(?:i|we) (?:plan to|will|intend to|am going to|are going to)|i'll|we'll) (?P<arg>.+)"),
    (ClaimKind.PROPOSAL, r"(?:(?:i|we) (?:propose|suggest|would like to|want to|could)|proposal:|maybe (?:i|we) should(?: just)?) (?P<arg>.+)"),
    (ClaimKind.RECOMMENDATION, r"(?:(?:i|we) recommend|my recommendation is(?: to)?|recommendation:) (?P<arg>.+)"),
    (ClaimKind.DISCUSSION, r"(?:(?:i|we) (?:discussed|talked about|considered)|what about) (?P<arg>.+)"),
    (ClaimKind.REPORTED_COMPLETION, r"(?:i|we) (?P<neg>did not |didn't |haven't )?(?:have )?(?:completed|complete|finished|finish|verified|tested|confirmed) (?P<arg>.+)"),
    (ClaimKind.IMPLEMENTATION, r"(?:i|we) (?P<neg>did not |didn't |haven't )?(?:have )?(?:successfully )?(?:implemented|implement|added|add|created|create|built|build|enabled|enable|fixed|fix|set up) (?P<arg>.+)"),
    (ClaimKind.INSTRUCTION, rf"(?:(?:okay|ok|yes|sure)[, ]+)?(?:(?:please|(?:let's |lets )?go ahead and|you must|i want you to|could you|can you|let's(?: just)?|lets(?: just)?) )?(?P<neg>do not |don't )?(?P<arg>(?:{_VERBS}) .+)"),
    (ClaimKind.INSTRUCTION, r"(?:what we need next is|we need next) (?P<arg>.+)"),
)
_PATTERNS = tuple((kind, re.compile(pattern)) for kind, pattern in _SPEECH)
_USER_AUTHORITY = {ClaimKind.AUTHORIZATION, ClaimKind.DECISION}


def object_name(argument: str) -> str:
    return subject_name(_ACTION.sub("", _TRAILING.sub("", argument)))


def subject_name(argument: str) -> str:
    return _ARTICLES.sub("", argument)


def _plain(text: str) -> str:
    text = _LIST.sub("", text).replace("`", "")
    return _EMPHASIS.sub(r"\2", _EMPHASIS.sub(r"\2", text)).strip()


def clause_spans(content: str):
    fence = None
    for line in re.finditer(r"[^\r\n]+", content):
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
        # Preserve quoted or inline code material as part of its enclosing clause.
        boundaries = [0]
        for match in _SENTENCE_BREAK.finditer(text):
            prefix = text[:match.start()]
            if prefix.count('"') % 2 or prefix.count("“") > prefix.count("”") or prefix.count("`") % 2:
                continue
            if re.search(r"\b(?:e\.g|i\.e|etc|vs|mr|dr)$", prefix, re.I):
                continue
            boundaries.append(match.end())
        boundaries.append(len(text))
        for first, last in zip(boundaries, boundaries[1:]):
            part = text[first:last]
            start = line.start() + first + len(part) - len(part.lstrip())
            end = line.start() + first + len(part.rstrip())
            if start < end:
                yield start, end


def parse_clause(text: str, role: str) -> Clause | None:
    body = _LEAD_IN.sub("", normalize(_plain(text)))
    marker = _REVISION.match(body) or _TRANSITION.match(body)
    change = Change.NONE
    if marker:
        body = body[marker.end():]
        change = Change.CORRECTION if marker.re is _REVISION else Change.TRANSITION
    if not body or _CONDITIONAL.search(body):
        return None
    if body.endswith("?"):
        ask = _AUTH_QUESTION.fullmatch(body[:-1]) if role == "assistant" else None
        if ask:
            return Clause(ClaimKind.PROPOSAL, ask["arg"], asks_permission=True)
        request = _REQUEST_QUESTION.fullmatch(body[:-1]) if role == "user" else None
        return Clause(ClaimKind.INSTRUCTION, request["arg"]) if request else None
    body = body.rstrip(".!:")
    qualifier = _QUALIFIER.search(body)
    head = body[:qualifier.start()] if qualifier else body
    passive = _PASSIVE.fullmatch(head)
    if passive:
        kind = ClaimKind.REPORTED_COMPLETION if passive["state"] in _PLAIN_COMPLETE.split("|") else ClaimKind.IMPLEMENTATION
        if passive["degree"] in {"partly ", "partially "}:
            kind = ClaimKind.PARTIAL_IMPLEMENTATION
        if qualifier and kind_is_status(kind):
            if kind is ClaimKind.IMPLEMENTATION and _PENDING_CHECK.search(qualifier["tail"]):
                pass
            elif _NARROWED.search(qualifier["tail"]):
                kind = ClaimKind.PARTIAL_IMPLEMENTATION
            else:
                return None
        if passive["now"] or passive["tail"] == " now":
            change = Change.TRANSITION if change is Change.NONE else change
        return Clause(kind, passive["subject"], "no" if passive["negative"] else "yes", change)

    if (blocker := _BLOCKER.fullmatch(head)):
        return Clause(ClaimKind.UNRESOLVED_BLOCKER, blocker["subject"], change=change)
    if (result := _TEST_RESULT.fullmatch(body)):
        value = "no" if result["neg"] or body.endswith(" failed") else "yes"
        return Clause(ClaimKind.REPORTED_COMPLETION, result["arg"], value, change)
    for kind, pattern in _PATTERNS:
        match = pattern.fullmatch(head if kind_is_status(kind) else body)
        if not match:
            continue
        if kind in _USER_AUTHORITY and role != "user":
            return None
        if kind is ClaimKind.INSTRUCTION and role == "assistant":
            kind = ClaimKind.RECOMMENDATION
        argument = match["arg"]
        if kind_is_status(kind) and qualifier and not _PENDING_CHECK.search(qualifier["tail"]):
            if _NARROWED.search(qualifier["tail"]):
                kind = ClaimKind.PARTIAL_IMPLEMENTATION
            else:
                return None
        if kind_is_status(kind) and argument.startswith(("only ", "partially ", "partly ")):
            argument = argument.split(" ", 1)[1]
            kind = ClaimKind.PARTIAL_IMPLEMENTATION
        setting = None
        if kind in {ClaimKind.DECISION, ClaimKind.INSTRUCTION, ClaimKind.RECOMMENDATION}:
            setter, choice = (pattern.fullmatch(argument) for pattern in _SETTING)
            if setter:
                setting = (setter[1], setter[2])
            elif choice:
                setting = (choice[2], choice[1])
        return Clause(kind, argument, "no" if match.groupdict().get("neg") else "yes", change, setting)
    return None


def kind_is_status(kind: ClaimKind) -> bool:
    return kind in {ClaimKind.IMPLEMENTATION, ClaimKind.REPORTED_COMPLETION}


def reply_signal(text: str) -> str | None:
    body = normalize(_plain(text)).rstrip(".!")
    return next((signal for pattern, signal in _SHORT_REPLY.items() if pattern.fullmatch(body)), None)


def is_reference(argument: str) -> bool:
    return bool(_REFERENCE.fullmatch(object_name(argument)))


def has_multiple_actions(argument: str) -> bool:
    return bool(_CLAUSE_JOIN.search(argument) or re.search(r"\b(?:and|or|then)\b|[,;]", argument))


def decompose_clause(text: str, role: str) -> list[tuple[int, int, Clause]]:
    original = parse_clause(text, role)
    if original is None:
        return []
    splits = list(_CLAUSE_JOIN.finditer(text))
    if splits and original.kind in {ClaimKind.INSTRUCTION, ClaimKind.RECOMMENDATION}:
        pieces = []
        starts = [0, *(match.end() for match in splits)]
        ends = [*(match.start() for match in splits), len(text)]
        for start, end in zip(starts, ends, strict=True):
            parsed = parse_clause(text[start:end], role)
            if parsed is None or parsed.kind != original.kind:
                break
            pieces.append((start, end, parsed))
        else:
            return pieces
    return [(0, len(text), original)]
