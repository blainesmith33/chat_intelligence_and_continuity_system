"""Deterministic question-aware evidence ordering."""

import math
import re
from collections import Counter

SELECTION_VERSION = "cics.semantic-selection.v1"

STOP_WORDS = frozenset("""
a an the is are was were be been being
of to in on at by for from with as and or
what which who when where why how
did does do has have had it its this that
these those there their they them
""".split())


STRATEGIES = (
    "original",
    "lexical",
    "normalized",
    "hybrid",
)


def terms(text):
    return tuple(
        token
        for token in re.findall(
            r"\w+", text.casefold()
        )
        if token not in STOP_WORDS
        and len(token) > 1
    )


def order_chunks(question, selected, strategy):
    selected = tuple(selected)

    if strategy == "original":
        return selected

    if strategy not in STRATEGIES:
        raise ValueError("Unknown selection strategy")

    query = tuple(sorted(set(terms(question))))

    if not query:
        return selected

    documents = [
        Counter(terms(chunk["content"]))
        for chunk in selected
    ]

    frequencies = Counter(
        term
        for document in documents
        for term in document
        if term in query
    )

    weights = {
        term: math.log(
            1 + (len(documents) + 1)
            / (frequencies[term] + 1)
        )
        for term in query
    }

    lexical = [
        sum(
            weights[term]
            for term in query
            if term in document
        )
        for document in documents
    ]

    normalized = [
        score / math.sqrt(
            max(1, sum(document.values()))
        )
        for score, document in zip(
            lexical, documents, strict=True
        )
    ]

    if strategy == "lexical":
        scores = lexical

    elif strategy == "normalized":
        scores = normalized

    else:
        maximum = max(normalized, default=0) or 1

        scores = [
            0.7 * score / maximum
            + 0.3 / (1 + rank / 10)
            for rank, score in enumerate(normalized)
        ]

    ordering = sorted(
        range(len(selected)),
        key=lambda index: (
            -scores[index],
            index,
        ),
    )

    return tuple(
        selected[index] for index in ordering
    )
