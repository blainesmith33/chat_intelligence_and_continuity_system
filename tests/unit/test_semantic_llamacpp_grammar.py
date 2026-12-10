"""Regression tests for request-specific llama.cpp generation rules."""

import json
from dataclasses import asdict, replace

import pytest

from cics.semantic_candidates import (
    AssertionMode,
    Polarity,
    SemanticCandidate,
)
from cics.semantic_codec import encode_candidate_batch
from cics.semantic_llamacpp import LlamaCppError, LlamaCppInferenceBackend
from cics.semantic_llamacpp_bounded import (
    BoundedSemanticBackend,
    build_bounded_grammar,
)
from cics.semantic_llamacpp_grammar import (
    SemanticGrammarBackend,
    build_semantic_grammar,
    json_string,
)
from cics.semantic_prepared_validation import validate_prepared_output
from cics.semantic_prompt import prepare_inference, restrict_request
from cics.semantic_token_budget import TokenLimits
from cics.semantic_validation import ValidationReason
from test_semantic_llamacpp import FakeWorker
from test_semantic_prepared_validation import make_batch, prepared_inputs
from test_semantic_selection_integration import arguments


def grammar_rules(grammar):
    return dict(line.split(" ::= ", 1) for line in grammar.splitlines())


@pytest.mark.parametrize("backend_type", [SemanticGrammarBackend, BoundedSemanticBackend])
def test_generation_uses_request_bound_grammar_and_output_budget(prepared_inputs, backend_type):
    worker = FakeWorker()
    backend = backend_type(worker)
    prepared = prepare_inference(
        prepared_inputs["original_request"],
        backend_id=backend.identity,
        counter=backend.counter,
        limits=TokenLimits(4096, 128, 128),
    )
    batch = make_batch(prepared)
    output = json.dumps({
        "schema_version": batch.schema_version,
        "request_digest": batch.request_digest,
        "backend_id": batch.backend_id,
        "candidates": [],
        "abstentions": [asdict(item) for item in batch.abstentions],
    }, separators=(",", ":"))
    worker.response["choices"][0]["message"]["content"] = output

    assert backend.generate(prepared) == output
    (_, payload), = worker.calls
    assert payload["grammar"] == backend.generation_grammar(prepared)
    assert payload["messages"] == [{"role": "user", "content": prepared.budget.prompt}]
    assert payload["max_tokens"] == 128
    assert payload["temperature"] == 0
    assert payload["stream"] is False
    assert worker.model in backend.identity
    root = grammar_rules(payload["grammar"])["root"]
    assert json_string(backend.identity) in root
    assert json_string(prepared.request.digest) in root

    other = (
        BoundedSemanticBackend(worker)
        if backend_type is SemanticGrammarBackend else SemanticGrammarBackend(worker)
    )
    base = LlamaCppInferenceBackend(worker)
    assert len({base.identity, backend.identity, other.identity}) == 3
    with pytest.raises(LlamaCppError, match="Prepared backend mismatch"):
        other.generate(prepared)
    assert len(worker.calls) == 1


@pytest.mark.parametrize("builder", [build_semantic_grammar, build_bounded_grammar])
def test_only_admitted_handles_can_be_generated(prepared_inputs, builder):
    prepared = prepared_inputs["prepared"]
    original = prepared_inputs["original_request"]
    admitted, *omitted = original.evidence.spans
    restricted = restrict_request(original, (admitted,))
    rules = grammar_rules(builder(replace(prepared, request=restricted)))

    assert rules["handle"] == json_string(admitted.handle)
    for span in omitted:
        assert all(span.handle not in rule for rule in rules.values())
    assert f'{json_string("assertion_handle")} ws ":" ws handle' in rules["candidate-0"]
    assert f'{json_string("supporting_handles")} ws ":" ws handles' in rules["candidate-0"]


@pytest.mark.parametrize("builder", [build_semantic_grammar, build_bounded_grammar])
def test_no_evidence_disables_candidate_generation(prepared_inputs, builder):
    rules = grammar_rules(builder(prepared_inputs["prepared"]))

    assert "candidate-0" not in rules
    assert "handle" not in rules
    assert "abstention-0" in rules


@pytest.mark.parametrize("different_reading", [False, True])
def test_bounded_rejects_multiple_facets_general_preserves_them(prepared_inputs, different_reading):
    prepared = prepared_inputs["prepared"]
    original = prepared_inputs["original_request"]
    reading, = original.readings
    facet, = reading.facets
    if different_reading:
        readings = (reading, replace(reading, name="another reading"))
    else:
        readings = (replace(reading, facets=(facet, replace(facet, name="another facet"))),)
    prepared = replace(prepared, request=replace(original, readings=readings))

    rules = grammar_rules(build_semantic_grammar(prepared))
    assert rules["candidate"] == "candidate-0 | candidate-1"
    assert rules["abstention"] == "abstention-0 | abstention-1"
    with pytest.raises(ValueError, match="exactly one facet"):
        build_bounded_grammar(prepared)


def test_bounded_grammar_generation_limits(prepared_inputs):
    prepared = replace(
        prepared_inputs["prepared"], request=prepared_inputs["original_request"],
    )
    rules = grammar_rules(build_bounded_grammar(prepared))

    assert rules["ws"] == r"[ \t\n\r]{0,1}"
    assert rules["string"] == r'"\"" char{1,160} "\""'
    assert rules["handles"] == '"[" ws handle (ws "," ws handle){0,2} ws "]"'
    assert rules["strings"] == '"[" ws (string (ws "," ws string){0,2})? ws "]"'
    assert rules["relation"] == '"null"'


def test_bounded_root_requires_candidate_or_abstention(prepared_inputs):
    prepared = replace(
        prepared_inputs["prepared"], request=prepared_inputs["original_request"],
    )
    root = grammar_rules(build_bounded_grammar(prepared))["root"]
    choices = root[root.index("(") :].split(" | ")
    candidates = json_string("candidates") + ' ws ":" ws '
    abstentions = json_string("abstentions") + ' ws ":" ws '

    assert choices == [
        "(" + candidates + '"[" ws candidate-0 ws "]" ws "," ws '
        + abstentions + '"[" ws "]"',
        candidates + '"[" ws "]" ws "," ws '
        + abstentions + '"[" ws abstention-0 ws "]") ws "}" ws',
    ]


def test_general_grammar_leaves_facet_exclusivity_to_validation(prepared_inputs):
    original = prepared_inputs["original_request"]
    previously_prepared = prepared_inputs["prepared"]
    prepared = prepare_inference(
        original,
        backend_id=previously_prepared.backend_id,
        counter=prepared_inputs["counter"],
        limits=TokenLimits(20000, 128, 128),
    )
    prepared_inputs["prepared"] = prepared
    rules = grammar_rules(build_semantic_grammar(prepared))
    assert f'{json_string("candidates")} ws ":" ws candidates' in rules["root"]
    assert f'{json_string("abstentions")} ws ":" ws abstentions' in rules["root"]
    assert rules["candidates"] == '"[" ws (candidate (ws "," ws candidate)*)? ws "]"'
    assert rules["abstentions"] == '"[" ws (abstention (ws "," ws abstention)*)? ws "]"'
    reading, = prepared.request.readings
    facet, = reading.facets
    span = next(span for span in prepared.request.evidence.spans if span.role == "user")
    candidate = SemanticCandidate(
        reading.name, facet.name, facet.kind, span.text, Polarity.POSITIVE,
        span.role, span.section, AssertionMode.DIRECT, span.handle, (span.handle,),
    )
    batch = replace(make_batch(prepared), candidates=(candidate,))

    _, validation = validate_prepared_output(encode_candidate_batch(batch), **prepared_inputs)

    assert [finding.reason for finding in validation.findings] == [
        ValidationReason.CONFLICTING_ABSTENTION,
    ]
    assert not validation.reviewable
