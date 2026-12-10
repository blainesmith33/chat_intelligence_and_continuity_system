"""Validate candidate output against the actual inference prompt."""

from cics.semantic_codec import decode_candidate_batch
from cics.semantic_validation import validate_semantic_batch


def validate_prepared_output(
    payload,
    *,
    prepared,
    original_request,
    counter,
    chunks,
    messages,
    graph_nodes=(),
    max_bytes=262144,
):
    """Decode and independently validate bounded inference output.

    This interface does not execute a model or promote candidates.
    """

    batch = decode_candidate_batch(
        payload,
        expected_request_digest=prepared.request.digest,
        expected_backend_id=prepared.backend_id,
        max_bytes=max_bytes,
    )

    validation = validate_semantic_batch(
        prepared.request,
        batch,
        chunks=chunks,
        messages=messages,
        graph_nodes=graph_nodes,
        original_request=original_request,
        prepared=prepared,
        counter=counter,
    )

    return batch, validation
