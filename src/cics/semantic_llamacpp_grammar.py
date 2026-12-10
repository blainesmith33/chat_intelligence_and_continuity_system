"""Request-specific semantic candidate generation grammar."""

import hashlib
import json

from cics.semantic_candidates import (
    SCHEMA_VERSION,
    AbstentionReason,
    AssertionMode,
    Polarity,
    RelationKind,
)

from cics.semantic_llamacpp import (
    LlamaCppError,
    LlamaCppInferenceBackend,
)


GRAMMAR_VERSION = "cics.semantic-gbnf.v1"


def literal(value):
    return json.dumps(value, ensure_ascii=True)


def json_string(value):
    return literal(json.dumps(
        value, ensure_ascii=False
    ))


def alternatives(values):
    values = tuple(dict.fromkeys(values))

    if not values:
        raise ValueError("Empty grammar alternatives")

    return " | ".join(
        json_string(value) for value in values
    )


def field(name, rule):
    return (
        json_string(name)
        + ' ws ":" ws '
        + rule
    )


def object_rule(fields):
    return (
        '"{" ws '
        + ' ws "," ws '.join(
            field(name, rule)
            for name, rule in fields
        )
        + ' ws "}"'
    )


def array_rule(rule):
    return (
        '"[" ws ('
        + rule
        + ' (ws "," ws '
        + rule
        + ')*)? ws "]"'
    )


def build_semantic_grammar(prepared):
    request = prepared.request

    rules = {
        "root": object_rule([
            ("schema_version", json_string(SCHEMA_VERSION)),
            ("request_digest", json_string(request.digest)),
            ("backend_id", json_string(prepared.backend_id)),
            ("candidates", "candidates"),
            ("abstentions", "abstentions"),
        ]) + " ws",
        "ws": r"[ \t\n\r]*",
        "string": r'"\"" char* "\""',

        "char": (
            r'[^"\\\x00-\x1F] | "\\" '
            r'(["\\/bfnrt] | "u" '
            r'[0-9a-fA-F] [0-9a-fA-F] '
            r'[0-9a-fA-F] [0-9a-fA-F])'
        ),

        "strings": array_rule("string"),
        "polarity": alternatives(
            item.value for item in Polarity
        ),
        "assertion-mode": alternatives(
            item.value for item in AssertionMode
        ),
        "abstention-reason": alternatives(
            item.value for item in AbstentionReason
        ),
        "relation-kind": alternatives(
            item.value for item in RelationKind
        ),
        "event-time": '"null" | string',
    }

    handles = tuple(
        span.handle for span in request.evidence.spans
    )

    if handles:
        rules["handle"] = alternatives(handles)
        rules["handles"] = array_rule("handle")

        rules["relation"] = (
            '"null" | '
            + object_rule([
                ("kind", "relation-kind"),
                ("earlier_candidate_id", "string"),
                ("supporting_handles", "handles"),
            ])
        )

    candidate_rules = []
    abstention_rules = []

    for reading in request.readings:
        for facet in reading.facets:
            index = len(abstention_rules)

            abstention_name = f"abstention-{index}"

            rules[abstention_name] = object_rule([
                ("reading", json_string(reading.name)),
                ("facet", json_string(facet.name)),
                ("reason", "abstention-reason"),
                ("detail", "string"),
            ])

            abstention_rules.append(abstention_name)

            if handles:
                candidate_name = f"candidate-{index}"

                rules[candidate_name] = object_rule([
                    ("reading", json_string(reading.name)),
                    ("facet", json_string(facet.name)),
                    ("kind", json_string(facet.kind.value)),
                    ("proposition", "string"),
                    ("polarity", "polarity"),
                    ("actor", "string"),
                    ("scope", "string"),
                    ("assertion_mode", "assertion-mode"),
                    ("assertion_handle", "handle"),
                    ("supporting_handles", "handles"),
                    ("qualifications", "strings"),
                    ("event_time", "event-time"),
                    ("relation", "relation"),
                ])

                candidate_rules.append(candidate_name)

    if candidate_rules:
        rules["candidate"] = " | ".join(candidate_rules)
        rules["candidates"] = array_rule("candidate")
    else:
        rules["candidates"] = '"[" ws "]"'

    if abstention_rules:
        rules["abstention"] = " | ".join(abstention_rules)
        rules["abstentions"] = array_rule("abstention")
    else:
        rules["abstentions"] = '"[" ws "]"'

    grammar = "\n".join(
        name + " ::= " + rule
        for name, rule in rules.items()
    )

    if len(grammar.encode("utf-8")) > 262144:
        raise LlamaCppError("Semantic grammar too large")

    return grammar


class SemanticGrammarBackend(LlamaCppInferenceBackend):
    """Generate semantic batches with request-bound structure."""

    @property
    def identity(self):
        return (
            super().identity
            + ":"
            + GRAMMAR_VERSION
        )

    def generation_grammar(self, prepared):
        return build_semantic_grammar(prepared)
