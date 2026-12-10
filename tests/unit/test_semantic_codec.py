"""Strict candidate serialization and recovery tests."""

import json
from dataclasses import replace

import pytest

from cics.claim_language import ClaimKind
from cics.semantic_candidates import (
    AbstentionReason,
    AssertionMode,
    CandidateAbstention,
    CandidateBatch,
    CandidateRelation,
    Polarity,
    RelationKind,
    SemanticCandidate,
)
from cics.semantic_codec import (
    CandidateDecodeError,
    decode_candidate_batch,
    encode_candidate_batch,
    recover_recorded_batch,
)
from cics.semantic_shadow import (
    RecordedSemanticAdapter,
    run_semantic_shadow,
    serialize_shadow_record,
)
from test_semantic_shadow import inputs


@pytest.fixture
def batch():
    candidate = SemanticCandidate(
        reading="project",
        facet="export",
        kind=ClaimKind.AUTHORIZATION,
        proposition="The archive export was authorized.",
        polarity=Polarity.POSITIVE,
        actor="user",
        scope="archive export",
        assertion_mode=AssertionMode.DIRECT,
        assertion_handle="evidence-1",
        supporting_handles=("evidence-1",),
        qualifications=("Local archive only.",),
    )

    return CandidateBatch(
        request_digest="request-1",
        backend_id="controlled-test",
        candidates=(candidate,),
    )


def payload(batch):
    return json.loads(encode_candidate_batch(batch))


def decode(value, **kwargs):
    return decode_candidate_batch(
        json.dumps(value),
        **kwargs,
    )


def test_roundtrip_preserves_batch(batch):
    assert decode_candidate_batch(
        encode_candidate_batch(batch)
    ) == batch


def test_roundtrip_preserves_digest(batch):
    decoded = decode_candidate_batch(
        encode_candidate_batch(batch)
    )

    assert decoded.digest == batch.digest


def test_bytes_input(batch):
    assert decode_candidate_batch(
        encode_candidate_batch(batch).encode()
    ) == batch


def test_encoding_is_deterministic(batch):
    assert encode_candidate_batch(
        batch
    ) == encode_candidate_batch(replace(batch))


def test_unicode_roundtrip(batch):
    candidate = replace(
        batch.candidates[0],
        proposition="Exportación autorizada — 日本語",
    )

    changed = replace(
        batch, candidates=(candidate,),
    )

    assert decode_candidate_batch(
        encode_candidate_batch(changed)
    ) == changed


def test_relation_roundtrip(batch):
    earlier = batch.candidates[0]

    later = replace(
        earlier,
        polarity=Polarity.NEGATIVE,
        assertion_handle="evidence-2",
        supporting_handles=("evidence-2",),
        relation=CandidateRelation(
            kind=RelationKind.CORRECTION,
            earlier_candidate_id=earlier.candidate_id,
            supporting_handles=(
                "evidence-1", "evidence-2",
            ),
        ),
    )

    changed = replace(
        batch, candidates=(earlier, later),
    )

    assert decode_candidate_batch(
        encode_candidate_batch(changed)
    ) == changed


def test_abstention_roundtrip(batch):
    changed = replace(
        batch,
        candidates=(),
        abstentions=(
            CandidateAbstention(
                reading="project",
                facet="export",
                reason=AbstentionReason.INSUFFICIENT_EVIDENCE,
                detail="Insufficient historical evidence.",
            ),
        ),
    )

    assert decode_candidate_batch(
        encode_candidate_batch(changed)
    ) == changed


def test_unknown_top_level_property(batch):
    value = payload(batch)
    value["execute"] = True

    with pytest.raises(
        CandidateDecodeError, match="Unknown",
    ):
        decode(value)


def test_unknown_candidate_property(batch):
    value = payload(batch)
    value["candidates"][0]["command"] = "run"

    with pytest.raises(
        CandidateDecodeError, match="Unknown",
    ):
        decode(value)


def test_missing_required_property(batch):
    value = payload(batch)
    del value["candidates"][0]["assertion_handle"]

    with pytest.raises(
        CandidateDecodeError, match="Missing",
    ):
        decode(value)


def test_optional_properties_can_be_omitted(batch):
    value = payload(batch)
    candidate = value["candidates"][0]

    for key in (
        "qualifications", "event_time", "relation",
    ):
        del candidate[key]

    result = decode(value)

    assert result.candidates[0].qualifications == ()


@pytest.mark.parametrize("field", [
    "kind", "polarity", "assertion_mode",
])
def test_unknown_enum_rejected(batch, field):
    value = payload(batch)
    value["candidates"][0][field] = "invented"

    with pytest.raises(CandidateDecodeError):
        decode(value)


@pytest.mark.parametrize("value", [
    True, 42, None, [], {},
])
def test_invalid_string_types(batch, value):
    data = payload(batch)
    data["candidates"][0]["actor"] = value

    with pytest.raises(CandidateDecodeError):
        decode(data)


def test_invalid_array_type(batch):
    value = payload(batch)
    value["candidates"] = {}

    with pytest.raises(CandidateDecodeError):
        decode(value)


def test_array_limit(batch):
    value = payload(batch)
    value["candidates"] *= 129

    with pytest.raises(
        CandidateDecodeError, match="array limit",
    ):
        decode(value)


def test_duplicate_json_property():
    with pytest.raises(
        CandidateDecodeError, match="Duplicate",
    ):
        decode_candidate_batch(
            '{"backend_id":"a","backend_id":"b"}'
        )


def test_duplicate_nested_property():
    with pytest.raises(
        CandidateDecodeError, match="Duplicate",
    ):
        decode_candidate_batch(
            '{"candidates":[{"actor":"a","actor":"b"}]}'
        )


@pytest.mark.parametrize("constant", [
    "NaN", "Infinity", "-Infinity",
])
def test_nonfinite_constants(constant):
    with pytest.raises(
        CandidateDecodeError, match="Non-finite",
    ):
        decode_candidate_batch(
            '{"value":' + constant + '}'
        )


def test_request_identity_mismatch(batch):
    with pytest.raises(
        CandidateDecodeError, match="Request identity",
    ):
        decode_candidate_batch(
            encode_candidate_batch(batch),
            expected_request_digest="different",
        )


def test_backend_identity_mismatch(batch):
    with pytest.raises(
        CandidateDecodeError, match="Backend identity",
    ):
        decode_candidate_batch(
            encode_candidate_batch(batch),
            expected_backend_id="different",
        )


def test_schema_version_mismatch(batch):
    value = payload(batch)
    value["schema_version"] = "unknown"

    with pytest.raises(
        CandidateDecodeError, match="Unsupported",
    ):
        decode(value)


def test_payload_byte_limit(batch):
    with pytest.raises(
        CandidateDecodeError, match="byte limit",
    ):
        decode_candidate_batch(
            encode_candidate_batch(batch),
            max_bytes=10,
        )


def test_invalid_utf8():
    with pytest.raises(CandidateDecodeError):
        decode_candidate_batch(b"\xff")


def test_invalid_unicode_surrogate(batch):
    value = payload(batch)
    value["candidates"][0]["actor"] = "\ud800"

    with pytest.raises(CandidateDecodeError):
        decode(value)


def test_markdown_wrapped_json_rejected(batch):
    with pytest.raises(CandidateDecodeError):
        decode_candidate_batch(
            "```json\n"
            + encode_candidate_batch(batch)
            + "\n```"
        )


def test_trailing_text_rejected(batch):
    with pytest.raises(CandidateDecodeError):
        decode_candidate_batch(
            encode_candidate_batch(batch) + " extra"
        )


def test_deeply_nested_payload_rejected():
    with pytest.raises(CandidateDecodeError):
        decode_candidate_batch(
            "[" * 2000 + "]" * 2000
        )


def test_forged_handle_remains_untrusted(batch):
    candidate = replace(
        batch.candidates[0],
        assertion_handle="forged",
        supporting_handles=("forged",),
    )

    changed = replace(
        batch, candidates=(candidate,),
    )

    assert decode_candidate_batch(
        encode_candidate_batch(changed)
    ) == changed


def test_recorded_batch_recovery(inputs):
    result = run_semantic_shadow(**inputs)

    recovered = recover_recorded_batch(
        serialize_shadow_record(result),
        expected_request_digest=result.request.digest,
    )

    assert recovered == result.batch


def test_recorded_batch_replays_identically(inputs):
    original = run_semantic_shadow(**inputs)

    recovered = recover_recorded_batch(
        serialize_shadow_record(original),
        expected_request_digest=original.request.digest,
    )

    inputs["adapter"] = RecordedSemanticAdapter(
        recovered,
    )

    replay = run_semantic_shadow(**inputs)

    assert replay.receipt == original.receipt
    assert replay.validation == original.validation


def test_tampered_recorded_candidate_rejected(inputs):
    original = run_semantic_shadow(**inputs)

    record = json.loads(
        serialize_shadow_record(original)
    )

    record["batch"]["candidates"][0]["proposition"] = (
        "An unrelated claim."
    )

    with pytest.raises(
        CandidateDecodeError,
        match="Recorded candidate identity",
    ):
        recover_recorded_batch(
            json.dumps(record),
            expected_request_digest=original.request.digest,
        )


def test_missing_recorded_batch_rejected(inputs):
    original = run_semantic_shadow(**inputs)

    record = json.loads(
        serialize_shadow_record(original)
    )

    record["batch"] = None

    with pytest.raises(
        CandidateDecodeError, match="no candidate batch",
    ):
        recover_recorded_batch(
            json.dumps(record),
            expected_request_digest=original.request.digest,
        )
