"""Independent verification of nested semantic record identities.

These checks establish internal consistency, not authenticity
or semantic correctness.
"""

from cics.semantic_candidates import (
    SCHEMA_VERSION,
    canonical_digest,
)
from cics.semantic_selection import (
    SELECTION_VERSION,
    STRATEGIES,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_evidence_identity(envelope):
    require(
        type(envelope) is dict,
        "Invalid evidence envelope",
    )

    require(
        envelope["schema_version"]
        == "cics.semantic-evidence.v1",
        "Unknown evidence schema",
    )

    payload = {
        key: value
        for key, value in envelope.items()
        if key != "digest"
    }

    require(
        canonical_digest(payload)
        == envelope["digest"],
        "Evidence digest mismatch",
    )

    limits = envelope["limits"]

    for key in ("max_spans", "max_codepoints"):
        require(
            type(limits[key]) is int
            and limits[key] > 0,
            "Invalid evidence limits",
        )

    spans = envelope["spans"]
    omitted = envelope["omitted_handles"]

    require(
        len(spans) <= limits["max_spans"],
        "Evidence span limit exceeded",
    )

    require(
        sum(len(span["text"]) for span in spans)
        <= limits["max_codepoints"],
        "Evidence codepoint limit exceeded",
    )

    handles = [span["handle"] for span in spans]

    require(
        len(handles) == len(set(handles)),
        "Duplicate admitted evidence handles",
    )

    require(
        len(omitted) == len(set(omitted)),
        "Duplicate omitted evidence handles",
    )

    require(
        not set(handles).intersection(omitted),
        "Admitted and omitted evidence overlap",
    )

    return envelope["digest"]


def verify_request_identity(request, receipt):
    evidence_digest = verify_evidence_identity(
        request["evidence"]
    )

    require(
        evidence_digest == receipt["evidence_digest"],
        "Request evidence identity mismatch",
    )

    digest = canonical_digest({
        "schema_version": SCHEMA_VERSION,
        "question": request["question"],
        "readings": request["readings"],
        "evidence_digest": evidence_digest,
    })

    require(
        digest == receipt["request_digest"],
        "Request digest mismatch",
    )

    return digest


def verify_selection_identity(context, request):
    selection = context.get("selection")

    if selection is None:
        return

    require(
        selection["schema_version"]
        == SELECTION_VERSION,
        "Unknown selection schema",
    )

    require(
        selection["strategy"] in STRATEGIES,
        "Unknown selection strategy",
    )

    require(
        selection["question_digest"]
        == canonical_digest(request["question"]),
        "Selection question mismatch",
    )

    require(
        selection["envelope_digest"]
        == context["envelope"]["digest"],
        "Selection envelope mismatch",
    )

    expected = (
        context["ranked_chunk_ids"]
        + context["added_chunk_ids"]
    )

    require(
        selection["input_chunk_ids"] == expected,
        "Selection inventory mismatch",
    )

    require(
        sorted(selection["ordered_chunk_ids"])
        == sorted(expected),
        "Selection ordering inventory mismatch",
    )


def verify_nested_identities(record):
    shadow = record["shadow"]
    receipt = shadow["receipt"]
    context = shadow["context"]
    request = shadow["request"]
    batch = shadow["batch"]
    validation = shadow["validation"]

    if context is not None:
        verify_evidence_identity(
            context["envelope"]
        )

    if request is not None:
        require(
            context is not None,
            "Request has no evidence context",
        )

        verify_request_identity(
            request, receipt,
        )

        require(
            request["evidence"] == context["envelope"],
            "Request and context evidence differ",
        )

        verify_selection_identity(
            context, request,
        )

    else:
        require(
            receipt["request_digest"] is None,
            "Missing request payload",
        )

    if batch is not None:
        require(
            request is not None,
            "Candidate batch has no request",
        )

        require(
            batch["request_digest"]
            == receipt["request_digest"],
            "Candidate request mismatch",
        )

        require(
            batch["backend_id"]
            == receipt["backend_id"],
            "Candidate backend mismatch",
        )

        require(
            canonical_digest(batch)
            == receipt["batch_digest"],
            "Candidate batch digest mismatch",
        )

    if validation is not None:
        require(
            batch is not None,
            "Validation has no candidate batch",
        )

        admission = validation["admission"]

        require(
            admission["request_digest"]
            == receipt["request_digest"],
            "Admission request mismatch",
        )

        require(
            admission["batch_digest"]
            == receipt["batch_digest"],
            "Admission batch mismatch",
        )

    status = receipt["status"]

    require(
        status in {
            "completed",
            "disabled",
            "context_failure",
            "backend_failure",
            "validation_failure",
        },
        "Unknown shadow status",
    )

    if status == "completed":
        require(
            all(
                item is not None
                for item in (
                    context, request, batch, validation,
                )
            ),
            "Incomplete completed record",
        )

        require(
            receipt["failure_type"] is None,
            "Completed record reports failure",
        )

    elif status == "disabled":
        require(
            all(
                item is None
                for item in (
                    context, request, batch, validation,
                )
            ),
            "Disabled record contains shadow payload",
        )

        require(
            receipt["failure_type"] is None,
            "Disabled record reports failure",
        )

    else:
        require(
            type(receipt["failure_type"]) is str
            and bool(receipt["failure_type"]),
            "Failure record lacks failure identity",
        )

        require(
            validation is None,
            "Failed record contains validation result",
        )

        if status == "context_failure":
            require(
                batch is None,
                "Context failure contains candidate batch",
            )

        elif status == "backend_failure":
            require(
                context is not None
                and request is not None
                and batch is None,
                "Invalid backend failure payload",
            )

        elif status == "validation_failure":
            require(
                context is not None
                and request is not None
                and batch is not None,
                "Invalid validation failure payload",
            )

    require(
        receipt["schema_version"]
        == shadow["schema_version"],
        "Receipt schema mismatch",
    )

    return True
