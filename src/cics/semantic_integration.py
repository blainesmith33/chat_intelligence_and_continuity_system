"""Experimental integration with the canonical claim interpreter.

The existing deterministic interpreter remains the effective
interpretation path. Experimental results are evaluation-only.
"""

from __future__ import annotations

from cics.claim_interpreter import interpret_claims
from cics.semantic_shadow import run_semantic_shadow


def interpret_claims_with_shadow(
    readings,
    retrieved_chunks,
    *,
    question,
    messages,
    indexed_chunks,
    graph_nodes=(),
    current=True,
    adapter=None,
    expansion_limits=None,
    evidence_limits=None,
    selection_strategy="original",
):
    """Run canonical interpretation alongside optional shadow analysis."""

    readings = tuple(readings)
    retrieved = tuple(retrieved_chunks)
    graph = tuple(graph_nodes)

    def baseline():
        return interpret_claims(
            readings,
            retrieved,
            messages=messages,
            current=current,
            graph_nodes=graph,
        )

    return run_semantic_shadow(
        baseline_runner=baseline,
        question=question,
        readings=readings,
        retrieved_chunks=retrieved,
        indexed_chunks=indexed_chunks,
        messages=messages,
        graph_nodes=graph,
        adapter=adapter,
        expansion_limits=expansion_limits,
        evidence_limits=evidence_limits,
        selection_strategy=selection_strategy,
    )
