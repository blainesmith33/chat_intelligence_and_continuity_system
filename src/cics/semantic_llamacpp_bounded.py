"""Bounded single-facet semantic inference experiment."""

from cics.semantic_llamacpp_grammar import (
    SemanticGrammarBackend,
    build_semantic_grammar,
    field,
    json_string,
)

from cics.semantic_candidates import SCHEMA_VERSION


GRAMMAR_VERSION = "cics.semantic-single-facet-gbnf.v1"


def build_bounded_grammar(prepared):
    readings = prepared.request.readings

    if len(readings) != 1 or len(readings[0].facets) != 1:
        raise ValueError(
            "Bounded pilot requires exactly one facet"
        )

    grammar = build_semantic_grammar(prepared)

    rules = dict(
        line.split(" ::= ", 1)
        for line in grammar.splitlines()
    )

    prefix = (
        '"{" ws '
        + ' ws "," ws '.join([
            field(
                "schema_version",
                json_string(SCHEMA_VERSION),
            ),
            field(
                "request_digest",
                json_string(prepared.request.digest),
            ),
            field(
                "backend_id",
                json_string(prepared.backend_id),
            ),
        ])
        + ' ws "," ws '
    )

    abstention = (
        field("candidates", '"[" ws "]"')
        + ' ws "," ws '
        + field(
            "abstentions",
            '"[" ws abstention-0 ws "]"',
        )
    )

    choices = [abstention]

    if "candidate-0" in rules:
        candidate = (
            field(
                "candidates",
                '"[" ws candidate-0 ws "]"',
            )
            + ' ws "," ws '
            + field("abstentions", '"[" ws "]"')
        )

        choices.insert(0, candidate)

        rules["handles"] = (
            '"[" ws handle '
            '(ws "," ws handle){0,2} ws "]"'
        )

        rules["strings"] = (
            '"[" ws '
            '(string (ws "," ws string){0,2})? '
            'ws "]"'
        )

        # This pilot contains no relationship endpoints.
        rules["relation"] = '"null"'

    rules["root"] = (
        prefix
        + "("
        + " | ".join(choices)
        + ') ws "}" ws'
    )

    rules["ws"] = r"[ \t\n\r]{0,1}"
    rules["string"] = r'"\"" char{1,160} "\""'

    for name in (
        "candidates",
        "abstentions",
        "candidate",
        "abstention",
    ):
        rules.pop(name, None)

    return "\n".join(
        name + " ::= " + rule
        for name, rule in rules.items()
    )


class BoundedSemanticBackend(SemanticGrammarBackend):

    @property
    def identity(self):
        return super().identity + ":" + GRAMMAR_VERSION

    def generation_grammar(self, prepared):
        return build_bounded_grammar(prepared)
