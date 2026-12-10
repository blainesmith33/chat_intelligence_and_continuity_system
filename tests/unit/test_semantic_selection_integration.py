"""Selection-aware shadow execution and durable replay."""

import json

import pytest

from cics.claim_interpreter import ClaimFacet
from cics.claim_language import ClaimKind
from cics.claim_interpreter import ClaimReading
from cics.semantic_candidates import (
    AbstentionReason,
    CandidateAbstention,
    CandidateBatch,
)
from cics.semantic_evidence import EvidenceLimits
from cics.semantic_integration import (
    interpret_claims_with_shadow,
)
from cics.semantic_records import (
    EvaluationRecordStore,
    verify_replay,
)
from cics.semantic_shadow import (
    ShadowStatus,
    serialize_shadow_record,
)
from test_claim_interpreter import conversation


class AbstainingAdapter:
    def propose(self, request):
        return CandidateBatch(
            request_digest=request.digest,
            backend_id="test.selection.v1",
            abstentions=tuple(
                CandidateAbstention(
                    reading.name,
                    facet.name,
                    AbstentionReason.UNCERTAIN_ENTAILMENT,
                    "Test abstention.",
                )
                for reading in request.readings
                for facet in reading.facets
            ),
        )


@pytest.fixture
def arguments():
    messages, chunks = conversation([
        ("assistant", "Unrelated interface discussion."),
        ("user", "I authorize the archive export."),
        ("assistant", "Other unrelated information."),
    ])

    return {
        "readings": (
            ClaimReading(
                "archive",
                (
                    ClaimFacet(
                        "export",
                        ("archive export",),
                        ClaimKind.AUTHORIZATION,
                    ),
                ),
            ),
        ),
        "retrieved_chunks": chunks,
        "indexed_chunks": chunks,
        "messages": messages,
        "question": "archive export",
        "adapter": AbstainingAdapter(),
        "evidence_limits": EvidenceLimits(
            max_spans=1,
        ),
    }


def test_original_record_shape_preserved(arguments):
    result = interpret_claims_with_shadow(**arguments)

    assert result.receipt.status is ShadowStatus.COMPLETED

    payload = json.loads(
        serialize_shadow_record(result)
    )

    assert "selection" not in payload["context"]


def test_normalized_selection_completed(arguments):
    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    assert result.receipt.status is ShadowStatus.COMPLETED
    assert result.context.selection.strategy == "normalized"
    assert result.request.evidence.spans[0].role == "user"


def test_selection_preserves_baseline(arguments):
    original = interpret_claims_with_shadow(**arguments)

    selected = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    assert original.effective_result == selected.effective_result

    assert (
        original.receipt.baseline_digest
        == selected.receipt.baseline_digest
    )


def test_selection_receipt_serialized(arguments):
    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    payload = json.loads(
        serialize_shadow_record(result)
    )

    receipt = payload["context"]["selection"]

    assert receipt["strategy"] == "normalized"

    assert (
        receipt["envelope_digest"]
        == payload["receipt"]["evidence_digest"]
    )


def test_selection_durable_replay(arguments, tmp_path):
    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    store = EvaluationRecordStore(
        tmp_path / "records"
    )

    saved = store.save(result)
    record = store.load(saved.digest)

    arguments["adapter"] = store.recorded_adapter(
        saved.digest,
        expected_request_digest=result.request.digest,
    )

    replay = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    verify_replay(record, replay)


def test_invalid_selection_preserves_baseline(arguments):
    original = interpret_claims_with_shadow(**arguments)

    failed = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="invalid",
    )

    assert failed.receipt.status is ShadowStatus.CONTEXT_FAILURE
    assert failed.effective_result == original.effective_result


def test_disabled_shadow_ignores_selection(arguments):
    arguments["adapter"] = None

    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    assert result.receipt.status is ShadowStatus.DISABLED
    assert result.context is None


def test_selection_validation_has_no_blockers(arguments):
    result = interpret_claims_with_shadow(
        **arguments,
        selection_strategy="normalized",
    )

    assert result.receipt.status is ShadowStatus.COMPLETED

    assert not any(
        finding.blocking
        for finding in result.validation.findings
    )


@pytest.mark.parametrize(
    "strategy", ["lexical", "normalized", "hybrid"]
)
def test_strategy_reproducible(arguments, strategy):
    first = interpret_claims_with_shadow(
        **arguments,
        selection_strategy=strategy,
    )

    second = interpret_claims_with_shadow(
        **arguments,
        selection_strategy=strategy,
    )

    assert first.receipt.status is ShadowStatus.COMPLETED
    assert first.receipt.digest == second.receipt.digest
