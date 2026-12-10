"""Strict external serialization boundary for semantic candidates.

Decoding establishes contract validity only. Decoded candidates
remain untrusted until independently validated.
"""

from __future__ import annotations

import json
from dataclasses import asdict

from cics.claim_language import ClaimKind
from cics.semantic_candidates import (
    SCHEMA_VERSION,
    AbstentionReason,
    AssertionMode,
    CandidateAbstention,
    CandidateBatch,
    CandidateRelation,
    Polarity,
    RelationKind,
    SemanticCandidate,
)


DEFAULT_MAX_BYTES = 262144


class CandidateDecodeError(ValueError):
    """External candidate data violates the decoding contract."""


def _unique_object(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise CandidateDecodeError(
                "Duplicate JSON property"
            )

        result[key] = value

    return result


def _reject_constant(value):
    raise CandidateDecodeError(
        "Non-finite JSON constant"
    )


def _object(value, required, optional=()):
    if type(value) is not dict:
        raise CandidateDecodeError(
            "Expected JSON object"
        )

    keys = set(value)
    required = set(required)
    allowed = required | set(optional)

    if required - keys:
        raise CandidateDecodeError(
            "Missing required properties"
        )

    if keys - allowed:
        raise CandidateDecodeError(
            "Unknown properties"
        )

    return value


def _array(value, limit=128):
    if type(value) is not list:
        raise CandidateDecodeError(
            "Expected JSON array"
        )

    if len(value) > limit:
        raise CandidateDecodeError(
            "JSON array limit exceeded"
        )

    return value


def _text(value):
    if type(value) is not str:
        raise CandidateDecodeError(
            "Expected JSON string"
        )

    try:
        value.encode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise CandidateDecodeError(
            "Invalid Unicode string"
        ) from exc

    return value


def _strings(value, limit=128):
    return tuple(
        _text(item)
        for item in _array(value, limit)
    )


def _enum(enum_type, value):
    return enum_type(_text(value))


def _relation(value):
    if value is None:
        return None

    value = _object(value, (
        "kind",
        "earlier_candidate_id",
        "supporting_handles",
    ))

    return CandidateRelation(
        kind=_enum(RelationKind, value["kind"]),
        earlier_candidate_id=_text(
            value["earlier_candidate_id"],
        ),
        supporting_handles=_strings(
            value["supporting_handles"],
        ),
    )


def _candidate(value):
    value = _object(
        value,
        required=(
            "reading",
            "facet",
            "kind",
            "proposition",
            "polarity",
            "actor",
            "scope",
            "assertion_mode",
            "assertion_handle",
            "supporting_handles",
        ),
        optional=(
            "qualifications",
            "event_time",
            "relation",
        ),
    )

    event_time = value.get("event_time")

    return SemanticCandidate(
        reading=_text(value["reading"]),
        facet=_text(value["facet"]),
        kind=_enum(ClaimKind, value["kind"]),
        proposition=_text(value["proposition"]),
        polarity=_enum(Polarity, value["polarity"]),
        actor=_text(value["actor"]),
        scope=_text(value["scope"]),
        assertion_mode=_enum(
            AssertionMode,
            value["assertion_mode"],
        ),
        assertion_handle=_text(
            value["assertion_handle"],
        ),
        supporting_handles=_strings(
            value["supporting_handles"],
        ),
        qualifications=_strings(
            value.get("qualifications", []),
            limit=32,
        ),
        event_time=(
            None if event_time is None
            else _text(event_time)
        ),
        relation=_relation(value.get("relation")),
    )


def _abstention(value):
    value = _object(value, (
        "reading",
        "facet",
        "reason",
        "detail",
    ))

    return CandidateAbstention(
        reading=_text(value["reading"]),
        facet=_text(value["facet"]),
        reason=_enum(
            AbstentionReason,
            value["reason"],
        ),
        detail=_text(value["detail"]),
    )


def decode_candidate_batch(
    payload: str | bytes,
    *,
    expected_request_digest: str | None = None,
    expected_backend_id: str | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> CandidateBatch:
    """Decode bounded JSON into the internal candidate contract."""

    if type(max_bytes) is not int or max_bytes < 1:
        raise ValueError("Invalid decoding byte limit")

    try:
        if type(payload) is str:
            if len(payload) > max_bytes:
                raise CandidateDecodeError(
                    "Candidate payload exceeds byte limit"
                )

            raw = payload.encode(
                "utf-8", errors="strict",
            )

        elif type(payload) is bytes:
            raw = payload

        else:
            raise CandidateDecodeError(
                "Expected JSON text or bytes"
            )

        if len(raw) > max_bytes:
            raise CandidateDecodeError(
                "Candidate payload exceeds byte limit"
            )

        value = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )

        value = _object(value, (
            "schema_version",
            "request_digest",
            "backend_id",
            "candidates",
            "abstentions",
        ))

        version = _text(value["schema_version"])

        if version != SCHEMA_VERSION:
            raise CandidateDecodeError(
                "Unsupported candidate schema"
            )

        request_digest = _text(
            value["request_digest"],
        )

        backend_id = _text(value["backend_id"])

        if (
            expected_request_digest is not None
            and request_digest != expected_request_digest
        ):
            raise CandidateDecodeError(
                "Request identity mismatch"
            )

        if (
            expected_backend_id is not None
            and backend_id != expected_backend_id
        ):
            raise CandidateDecodeError(
                "Backend identity mismatch"
            )

        return CandidateBatch(
            schema_version=version,
            request_digest=request_digest,
            backend_id=backend_id,
            candidates=tuple(
                _candidate(item)
                for item in _array(value["candidates"])
            ),
            abstentions=tuple(
                _abstention(item)
                for item in _array(value["abstentions"])
            ),
        )

    except CandidateDecodeError:
        raise

    except (
        ValueError,
        TypeError,
        UnicodeError,
        RecursionError,
        OverflowError,
    ) as exc:
        raise CandidateDecodeError(
            "Invalid candidate payload"
        ) from exc


def encode_candidate_batch(batch: CandidateBatch) -> str:
    if not isinstance(batch, CandidateBatch):
        raise TypeError("Expected CandidateBatch")

    return json.dumps(
        asdict(batch),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def recover_recorded_batch(
    payload: str | bytes,
    *,
    expected_request_digest: str,
    max_bytes: int = 4194304,
) -> CandidateBatch:
    """Recover a candidate batch from a local shadow record.

    Checks recorded batch identity, not the authenticity or
    integrity of the complete shadow record.
    """

    if type(max_bytes) is not int or max_bytes < 1:
        raise ValueError("Invalid record byte limit")

    try:
        if type(payload) is str:
            if len(payload) > max_bytes:
                raise CandidateDecodeError(
                    "Shadow record exceeds byte limit"
                )

            raw = payload.encode("utf-8")

        elif type(payload) is bytes:
            raw = payload

        else:
            raise CandidateDecodeError(
                "Expected shadow record text or bytes"
            )

        if len(raw) > max_bytes:
            raise CandidateDecodeError(
                "Shadow record exceeds byte limit"
            )

        record = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )

        record = _object(record, (
            "schema_version",
            "receipt",
            "receipt_digest",
            "context",
            "request",
            "batch",
            "validation",
        ))

        if (
            record["schema_version"]
            != "cics.semantic-shadow.v1"
        ):
            raise CandidateDecodeError(
                "Unsupported shadow record schema"
            )

        receipt = record["receipt"]

        if type(receipt) is not dict:
            raise CandidateDecodeError(
                "Invalid shadow receipt"
            )

        if record["batch"] is None:
            raise CandidateDecodeError(
                "Shadow record has no candidate batch"
            )

        batch = decode_candidate_batch(
            json.dumps(
                record["batch"],
                ensure_ascii=False,
                allow_nan=False,
            ),
            expected_request_digest=expected_request_digest,
        )

        if (
            receipt.get("request_digest")
            != expected_request_digest
            or receipt.get("batch_digest")
            != batch.digest
        ):
            raise CandidateDecodeError(
                "Recorded candidate identity mismatch"
            )

        return batch

    except CandidateDecodeError:
        raise

    except (
        ValueError,
        TypeError,
        UnicodeError,
        RecursionError,
        OverflowError,
    ) as exc:
        raise CandidateDecodeError(
            "Invalid shadow record"
        ) from exc
