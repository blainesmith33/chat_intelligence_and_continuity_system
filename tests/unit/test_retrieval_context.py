from cics.corpus.retrieval_context import adjacent_chunks


def chunk(ordinal, *, document="chat", section="section", language="prose"):
    return {
        "document_id": document,
        "section": section,
        "language": language,
        "chunk_ordinal": ordinal,
        "source_spans": [{"message_id": f"m-{ordinal}", "start_offset": 0, "end_offset": 2}],
    }


def test_retrieval_context_keeps_original_language_and_source_order():
    original = [chunk(0), chunk(1, language="bash"), chunk(2, language="json"), chunk(3)]
    lookup = {("chat", item["chunk_ordinal"]): item for item in original}
    assert adjacent_chunks(original[1], lookup, radius=2) == tuple(original)


def test_retrieval_context_stops_at_missing_or_foreign_boundaries():
    anchor = chunk(3)
    usable = chunk(2)
    lookup = {
        ("chat", 0): chunk(0),
        ("chat", 1): chunk(1, section="outside"),
        ("chat", 2): usable,
        ("chat", 5): chunk(5),
        ("other", 4): chunk(4, document="other"),
    }
    assert adjacent_chunks(anchor, lookup, radius=5) == (usable, anchor)


def test_source_context_extends_through_one_turn_and_preserves_language_boundaries():
    from cics.corpus.retrieval_context import source_context

    original = [
        {**chunk(0), "content": "Question"},
        {**chunk(1, language="bash"), "content": "Command"},
        {**chunk(2), "content": "Explanation"},
        {**chunk(3, section="another"), "content": "Unrelated"},
    ]
    by_position = {("chat", r["chunk_ordinal"]): r for r in original}
    turns = {f"m-{n}": 0 for n in range(4)}
    recovered = source_context(
        original[1], by_position, turns, max_chunks=5, max_codepoints=80, adjacent_radius=0,
    )
    assert recovered == tuple(original[:3])
    assert recovered[1]["language"] == "bash"


def test_source_context_prefers_same_technical_block_under_character_budget():
    from cics.corpus.retrieval_context import source_context

    block_metadata = {"block_start_offset": 0, "block_end_offset": 20}
    original = [
        {**chunk(0), "content": "Other."},
        {**chunk(1, language="python"), "content": "first", "metadata": block_metadata},
        {**chunk(2, language="python"), "content": "next!", "metadata": block_metadata},
    ]
    for ordinal in (1, 2):
        original[ordinal]["source_spans"][0]["message_id"] = "same-block"
    by_position = {("chat", r["chunk_ordinal"]): r for r in original}
    turns = {"m-0": 0, "same-block": 0}
    recovered = source_context(original[1], by_position, turns, max_chunks=3, max_codepoints=11)
    assert recovered == tuple(original[1:])
    assert source_context(original[1], by_position, turns, max_chunks=3, max_codepoints=1) == (
        original[1],
    )


def test_adaptive_context_recovers_a_ranked_distant_turn_with_original_labels():
    from cics.corpus.retrieval_context import adaptive_source_context

    anchor = {**chunk(2), "chunk_id": "anchor", "content": "early"}
    remote = {**chunk(45, language="bash"), "chunk_id": "remote", "content": "later"}
    foreign_section = {**chunk(44, section="other"), "chunk_id": "foreign", "content": "reject"}
    lookup = {r["chunk_id"]: r for r in (anchor, remote, foreign_section)}
    context = adaptive_source_context(
        anchor, [foreign_section, remote], lookup, {"anchor": ["anchor"], "remote": ["remote"]},
        {"anchor": [1], "remote": [12], "foreign": [28]}, max_chunks=3, max_codepoints=20,
    )
    assert context == (anchor, remote)
    assert context[1]["source_spans"] == remote["source_spans"]


def test_adaptive_code_context_keeps_the_same_original_block_within_budget():
    from cics.corpus.retrieval_context import adaptive_source_context

    anchor = {**chunk(0, language="python"), "chunk_id": "first", "content": "aaaa"}
    peer = {**chunk(5, language="python"), "chunk_id": "second", "content": "bbbb"}
    other = {**chunk(6, language="python"), "chunk_id": "another", "content": "cccc"}
    for item in (anchor, peer):
        item["source_spans"][0]["message_id"] = "same"
        item["metadata"] = {"block_start_offset": 0, "block_end_offset": 25}
    other["metadata"] = {"block_start_offset": 0, "block_end_offset": 25}
    lookup = {r["chunk_id"]: r for r in (anchor, peer, other)}
    context = adaptive_source_context(
        anchor, [other, peer], lookup, {"first": [], "second": ["another"]}, {},
        max_chunks=3, max_codepoints=8, lock_technical_block=True,
    )
    assert context == (anchor, peer)
