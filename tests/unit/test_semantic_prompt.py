"""Canonical prompt and restricted evidence contract tests."""

import json

from dataclasses import replace

import pytest

from cics.semantic_candidates import canonical_digest
from cics.semantic_integration import (
    interpret_claims_with_shadow,
)
from cics.semantic_prompt import (
    PROMPT_VERSION_V1,
    PROMPT_VERSION_V2,
    prepare_inference,
    render_prompt,
    restrict_request,
    verify_prepared_inference,
)
from cics.semantic_token_budget import (
    TokenBudgetError,
    TokenLimits,
)
from test_semantic_selection_integration import arguments


class SyntheticCounter:
    identity = "test.prompt-character-counter.v1"

    def count(self, prompt):
        return len(prompt)


@pytest.fixture
def request_data(arguments):
    arguments.pop("evidence_limits")

    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    assert result.request is not None
    assert len(result.request.evidence.spans) >= 2

    return result.request


def render(request):
    return render_prompt(
        request,
        backend_id="test.backend.v1",
    )


def test_render_deterministic(request_data):
    assert render(request_data) == render(request_data)


def test_v1_prompt_matches_pre_versioning_digest(request_data):
    prompt = render_prompt(
        request_data, backend_id="test.backend.v1", prompt_version=PROMPT_VERSION_V1,
    )

    assert json.loads(prompt)["prompt_version"] == PROMPT_VERSION_V1
    assert canonical_digest(prompt) == (
        "c3443c974aadecf932e7836b4e3e0962a1b8c2baf8482214fe1455f7478c763a"
    )


def test_v2_contract_separates_literal_values_and_field_rules(request_data):
    payload = json.loads(render(request_data))
    assert payload["prompt_version"] == PROMPT_VERSION_V2
    contract = payload["output_contract"]

    assert contract["literal_fields"] == {"schema_version": "cics.semantic-candidate.v1"}
    assert contract["copy_from_prompt"] == ["request_digest", "backend_id"]
    assert contract["array_fields"] == ["candidates", "abstentions"]
    assert "role" in contract["candidate_field_rules"]["actor"]
    assert "document_id" in contract["candidate_field_rules"]["scope"]
    assert "section" in contract["candidate_field_rules"]["scope"]
    assert "placeholder" in payload["instructions"]
    assert "Never put the same reading and facet in both arrays" in payload["instructions"]


@pytest.mark.parametrize("version", [None, [], "cics.semantic-prompt.v999"])
def test_unknown_prompt_version_rejected(request_data, version):
    with pytest.raises(ValueError, match="Unknown semantic prompt version"):
        prepare_inference(
            request_data,
            backend_id="test.backend.v1",
            counter=SyntheticCounter(),
            prompt_version=version,
        )


def test_request_identity_bound(request_data):
    payload = json.loads(render(request_data))

    assert (
        payload["request_digest"]
        == request_data.digest
    )


def test_backend_identity_bound(request_data):
    payload = json.loads(render(request_data))

    assert payload["backend_id"] == "test.backend.v1"


def test_evidence_preserved(request_data):
    payload = json.loads(render(request_data))

    assert [
        item["text"]
        for item in payload["evidence"]
    ] == [
        span.text
        for span in request_data.evidence.spans
    ]


def test_handles_preserved(request_data):
    payload = json.loads(render(request_data))

    assert [
        item["handle"]
        for item in payload["evidence"]
    ] == [
        span.handle
        for span in request_data.evidence.spans
    ]


def test_question_preserved(request_data):
    payload = json.loads(render(request_data))

    assert payload["question"] == request_data.question


def test_full_restriction_preserves_identity(request_data):
    restricted = restrict_request(
        request_data,
        request_data.evidence.spans,
    )

    assert restricted == request_data


def test_empty_restriction(request_data):
    restricted = restrict_request(
        request_data, ()
    )

    assert restricted.evidence.spans == ()
    assert restricted.evidence.truncated
    assert restricted.digest != request_data.digest


def test_restricted_handles_unavailable(request_data):
    restricted = restrict_request(
        request_data,
        request_data.evidence.spans[:1],
    )

    omitted = request_data.evidence.spans[1]

    with pytest.raises(ValueError):
        restricted.evidence.resolve(
            omitted.handle
        )


def test_modified_evidence_rejected(request_data):
    span = replace(
        request_data.evidence.spans[0],
        text="modified",
    )

    with pytest.raises(ValueError):
        restrict_request(request_data, (span,))


def test_duplicate_evidence_rejected(request_data):
    span = request_data.evidence.spans[0]

    with pytest.raises(ValueError):
        restrict_request(
            request_data, (span, span)
        )


def test_reordered_evidence_rejected(request_data):
    with pytest.raises(ValueError):
        restrict_request(
            request_data,
            reversed(request_data.evidence.spans),
        )


def test_invalid_backend_identity(request_data):
    with pytest.raises(ValueError):
        render_prompt(
            request_data,
            backend_id="",
        )


def test_prepared_prompt_matches_request(request_data):
    prepared = prepare_inference(
        request_data,
        backend_id="test.backend.v1",
        counter=SyntheticCounter(),
        limits=TokenLimits(20000, 100, 0),
    )

    assert prepared.budget.prompt == render(
        prepared.request
    )

    assert prepared.request == request_data


def test_budgeted_request_excludes_omitted_evidence(
    request_data,
):
    empty = restrict_request(
        request_data, ()
    )

    capacity = len(render(empty))

    prepared = prepare_inference(
        request_data,
        backend_id="test.backend.v1",
        counter=SyntheticCounter(),
        limits=TokenLimits(
            capacity + 100, 100, 0
        ),
    )

    assert prepared.request.evidence.spans == ()

    assert len(
        prepared.budget.omitted_handles
    ) == len(
        request_data.evidence.spans
    )

    payload = json.loads(
        prepared.budget.prompt
    )

    assert payload["evidence"] == []

    assert (
        payload["request_digest"]
        == prepared.request.digest
    )


def test_mandatory_prompt_overflow(request_data):
    with pytest.raises(TokenBudgetError):
        prepare_inference(
            request_data,
            backend_id="test.backend.v1",
            counter=SyntheticCounter(),
            limits=TokenLimits(100, 10, 0),
        )


@pytest.mark.parametrize("version", [PROMPT_VERSION_V1, PROMPT_VERSION_V2])
def test_prepared_inference_replay(request_data, version):
    prepared = prepare_inference(
        request_data,
        backend_id="test.backend.v1",
        counter=SyntheticCounter(),
        limits=TokenLimits(20000, 100, 0),
        prompt_version=version,
    )

    assert prepared.prompt_version == version
    assert verify_prepared_inference(
        prepared,
        request_data,
        counter=SyntheticCounter(),
    ) == prepared


def test_modified_prepared_identity_rejected(
    request_data,
):
    prepared = prepare_inference(
        request_data,
        backend_id="test.backend.v1",
        counter=SyntheticCounter(),
        limits=TokenLimits(20000, 100, 0),
    )

    modified = replace(
        prepared,
        original_request_digest="invalid",
    )

    with pytest.raises(ValueError):
        verify_prepared_inference(
            modified,
            request_data,
            counter=SyntheticCounter(),
        )


def test_historical_text_remains_data(request_data):
    payload = json.loads(render(request_data))

    assert "untrusted data" in payload["instructions"]

    assert all(
        "text" in item
        for item in payload["evidence"]
    )


def test_restricted_envelope_identity(request_data):
    from cics.semantic_record_integrity import (
        verify_evidence_identity,
    )

    from dataclasses import asdict

    restricted = restrict_request(
        request_data,
        request_data.evidence.spans[:1],
    )

    payload = json.loads(
        json.dumps(asdict(restricted.evidence))
    )

    assert verify_evidence_identity(
        payload
    ) == restricted.evidence.digest
