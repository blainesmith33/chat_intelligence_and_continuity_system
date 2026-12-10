"""Canonical prepared inference records and independent replay.

Records contain private historical evidence and model output.
They must not be published or committed as evaluation data.
"""

import json

from dataclasses import asdict

from cics.semantic_candidates import canonical_digest
from cics.semantic_execution import (
    ExecutionStatus,
    RecordedInferenceBackend,
    execute_prepared_inference,
)
from cics.semantic_prompt import canonical_json


RECORD_VERSION = "cics.semantic-execution-record.v1"
MAX_RECORD_BYTES = 8388608


class ExecutionRecordError(ValueError):
    """Invalid or inconsistent execution record."""


def require(condition, message):
    if not condition:
        raise ExecutionRecordError(message)


def unique_object(pairs):
    result = {}

    for key, value in pairs:
        require(
            key not in result,
            "Duplicate JSON field",
        )
        result[key] = value

    return result


def reject_constant(value):
    raise ExecutionRecordError(
        "Invalid JSON constant"
    )


def build_execution_record(original_request, result):
    record = {
        "schema_version": RECORD_VERSION,
        "original_request": asdict(original_request),
        "execution": asdict(result),
        "receipt_digest": result.receipt.digest,
    }

    return json.loads(canonical_json(record))


def request_digest(request):
    from cics.semantic_candidates import SCHEMA_VERSION
    from cics.semantic_record_integrity import (
        verify_evidence_identity,
    )

    evidence_digest = verify_evidence_identity(
        request["evidence"]
    )

    return canonical_digest({
        "schema_version": SCHEMA_VERSION,
        "question": request["question"],
        "readings": request["readings"],
        "evidence_digest": evidence_digest,
    })


def verify_execution_record(record, expected_digest=None):
    try:
        require(
            type(record) is dict
            and set(record) == {
                "schema_version",
                "original_request",
                "execution",
                "receipt_digest",
            },
            "Invalid execution record fields",
        )

        require(
            record["schema_version"] == RECORD_VERSION,
            "Unknown execution record schema",
        )

        digest = canonical_digest(record)

        if expected_digest is not None:
            require(
                digest == expected_digest,
                "Execution record digest mismatch",
            )

        execution = record["execution"]
        receipt = execution["receipt"]
        original = record["original_request"]
        prepared = execution["prepared"]

        require(
            receipt["schema_version"]
            == "cics.semantic-execution.v1",
            "Unknown execution receipt schema",
        )

        require(
            canonical_digest(receipt)
            == record["receipt_digest"],
            "Execution receipt digest mismatch",
        )

        original_digest = request_digest(original)

        require(
            original_digest
            == receipt["original_request_digest"],
            "Original request identity mismatch",
        )

        for component, field in (
            ("prepared", "preparation_digest"),
            ("output", "output_digest"),
            ("batch", "batch_digest"),
            ("validation", "validation_digest"),
        ):
            value = execution[component]

            actual = (
                canonical_digest(value)
                if value is not None else None
            )

            require(
                actual == receipt[field],
                f"{component} identity mismatch",
            )

        if prepared is not None:
            verify_preparation(
                original, prepared, receipt,
            )
        else:
            require(
                receipt["prepared_request_digest"] is None
                and receipt["prompt_digest"] is None,
                "Missing preparation payload",
            )

        verify_execution_state(execution)

        batch = execution["batch"]
        validation = execution["validation"]

        if batch is not None:
            from cics.semantic_codec import (
                decode_candidate_batch,
            )

            decoded = decode_candidate_batch(
                execution["output"],
                expected_request_digest=(
                    receipt["prepared_request_digest"]
                ),
                expected_backend_id=receipt["backend_id"],
            )

            require(
                canonical_digest(asdict(decoded))
                == canonical_digest(batch),
                "Decoded output differs from recorded batch",
            )

        if validation is not None:
            admission = validation["admission"]

            require(
                admission["request_digest"]
                == receipt["prepared_request_digest"],
                "Admission request identity mismatch",
            )

            require(
                admission["batch_digest"]
                == receipt["batch_digest"],
                "Admission batch identity mismatch",
            )

        return digest

    except ExecutionRecordError:
        raise

    except (
        KeyError,
        TypeError,
        ValueError,
        UnicodeError,
        RecursionError,
    ) as exc:
        raise ExecutionRecordError(
            "Invalid execution record"
        ) from exc


def verify_preparation(original, prepared, receipt):
    restricted = prepared["request"]
    budget = prepared["budget"]
    measurement = budget["measurement"]

    require(
        request_digest(restricted)
        == receipt["prepared_request_digest"],
        "Restricted request identity mismatch",
    )

    require(
        prepared["original_request_digest"]
        == receipt["original_request_digest"],
        "Preparation original identity mismatch",
    )

    require(
        prepared["backend_id"] == receipt["backend_id"],
        "Preparation backend identity mismatch",
    )

    require(
        restricted["question"] == original["question"]
        and restricted["readings"] == original["readings"],
        "Restricted request changed claim definitions",
    )

    source = original["evidence"]
    selected = restricted["evidence"]

    require(
        selected["limits"] == source["limits"]
        and selected["schema_version"]
        == source["schema_version"],
        "Restricted evidence contract changed",
    )

    admitted = budget["admitted_handles"]
    omitted = budget["omitted_handles"]

    require(
        len(admitted) == len(set(admitted))
        and len(omitted) == len(set(omitted)),
        "Duplicate budget handles",
    )

    require(
        not set(admitted).intersection(omitted),
        "Budget handle overlap",
    )

    expected_spans = [
        span for span in source["spans"]
        if span["handle"] in admitted
    ]

    expected_omitted = [
        span["handle"] for span in source["spans"]
        if span["handle"] not in admitted
    ]

    require(
        selected["spans"] == expected_spans,
        "Restricted evidence text or order changed",
    )

    require(
        admitted == [
            span["handle"] for span in expected_spans
        ],
        "Admitted handle inventory mismatch",
    )

    require(
        omitted == expected_omitted,
        "Omitted handle inventory mismatch",
    )

    require(
        selected["omitted_handles"]
        == source["omitted_handles"] + omitted,
        "Restricted omission history mismatch",
    )

    require(
        canonical_digest(budget["prompt"])
        == measurement["prompt_digest"]
        == receipt["prompt_digest"],
        "Prompt identity mismatch",
    )

    from cics.semantic_token_budget import TokenLimits

    limits = TokenLimits(**measurement["limits"])
    count = measurement["prompt_tokens"]

    require(
        measurement["schema_version"]
        == "cics.semantic-token-budget.v1",
        "Unknown token measurement schema",
    )

    require(
        type(measurement["counter_identity"]) is str
        and bool(measurement["counter_identity"].strip()),
        "Missing tokenizer identity",
    )

    require(
        type(count) is int
        and 0 <= count <= limits.input_tokens,
        "Invalid recorded token budget",
    )

    # Reconstruct the exact canonical prompt from the
    # serialized restricted request without a model.

    from cics.semantic_prompt import (
        PROMPT_VERSION,
        INSTRUCTIONS,
        OUTPUT_CONTRACT,
    )

    evidence = [
        {
            "handle": span["handle"],
            "role": span["role"],
            "document_id": span["document_id"],
            "section": span["section"],
            "source_order": span["source_order"],
            "content_type": span["content_type"],
            "message_id": span["citation"]["message_id"],
            "parent_message_id": span["parent_message_id"],
            "text": span["text"],
        }
        for span in selected["spans"]
    ]

    expected_prompt = canonical_json({
        "prompt_version": PROMPT_VERSION,
        "instructions": INSTRUCTIONS,
        "request_digest": receipt["prepared_request_digest"],
        "backend_id": receipt["backend_id"],
        "question": restricted["question"],
        "readings": restricted["readings"],
        "context_truncated": bool(
            selected["omitted_handles"]
        ),
        "evidence": evidence,
        "output_contract": OUTPUT_CONTRACT,
    })

    require(
        expected_prompt == budget["prompt"],
        "Canonical prompt reconstruction mismatch",
    )


def verify_execution_state(execution):
    receipt = execution["receipt"]
    status = ExecutionStatus(receipt["status"])

    actual = tuple(
        execution[key] is not None
        for key in (
            "prepared", "output", "batch", "validation",
        )
    )

    expected = {
        ExecutionStatus.COMPLETED:
            (True, True, True, True),
        ExecutionStatus.PREPARATION_FAILURE:
            (False, False, False, False),
        ExecutionStatus.BACKEND_FAILURE:
            (True, False, False, False),
        ExecutionStatus.VALIDATION_FAILURE:
            (True, True, False, False),
    }

    require(
        actual == expected[status],
        "Execution state payload mismatch",
    )

    failure = receipt["failure_type"]

    if status is ExecutionStatus.COMPLETED:
        require(
            failure is None,
            "Completed execution reports failure",
        )
    else:
        require(
            type(failure) is str and bool(failure),
            "Missing execution failure identity",
        )


def encode_execution_record(record):
    verify_execution_record(record)

    payload = canonical_json(record).encode("utf-8")

    require(
        len(payload) <= MAX_RECORD_BYTES,
        "Execution record exceeds byte limit",
    )

    return payload


def decode_execution_record(
    payload,
    *,
    expected_digest=None,
    max_bytes=MAX_RECORD_BYTES,
):
    try:
        require(
            type(max_bytes) is int and max_bytes > 0,
            "Invalid record byte limit",
        )

        require(
            type(payload) is bytes,
            "Execution record must contain bytes",
        )

        require(
            len(payload) <= max_bytes,
            "Execution record exceeds byte limit",
        )

        record = json.loads(
            payload.decode("utf-8", errors="strict"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )

        verify_execution_record(
            record, expected_digest,
        )

        require(
            canonical_json(record).encode("utf-8")
            == payload,
            "Noncanonical execution record encoding",
        )

        return record

    except ExecutionRecordError:
        raise

    except (
        TypeError,
        ValueError,
        UnicodeError,
        RecursionError,
    ) as exc:
        raise ExecutionRecordError(
            "Invalid execution record encoding"
        ) from exc


def replay_execution_record(
    record,
    *,
    original_request,
    counter,
    chunks,
    messages,
    graph_nodes=(),
):
    verify_execution_record(record)

    execution = record["execution"]
    receipt = execution["receipt"]

    require(
        receipt["status"] == ExecutionStatus.COMPLETED,
        "Only completed executions support output replay",
    )

    require(
        original_request.digest
        == receipt["original_request_digest"],
        "Replay original request mismatch",
    )

    from cics.semantic_token_budget import TokenLimits

    limits = TokenLimits(
        **execution["prepared"]["budget"]
        ["measurement"]["limits"]
    )

    backend = RecordedInferenceBackend(
        identity=receipt["backend_id"],
        preparation_digest=receipt["preparation_digest"],
        output=execution["output"],
    )

    result = execute_prepared_inference(
        original_request,
        backend=backend,
        counter=counter,
        chunks=chunks,
        messages=messages,
        graph_nodes=graph_nodes,
        limits=limits,
    )

    rebuilt = build_execution_record(
        original_request, result,
    )

    require(
        rebuilt == record,
        "Independent execution replay mismatch",
    )

    return result
