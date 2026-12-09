from cics.corpus.retrieval_metadata import retrieval_content_kind


def test_structured_execution_output_distinguishes_json_examples_and_implementation():
    chunk = {"language": "json", "content": '{"artifact_type":"execution_result_record"}',
             "source_spans": [{"message_id": "msg"}]}
    assert retrieval_content_kind(chunk, {}) == "execution_output"
    example = {**chunk, "content": '{"artifact_type":"configuration","timeout":10}'}
    assert retrieval_content_kind(example, {}) == "structured_example"
    bash_error = {**chunk, "language": "bash", "content": "bash: command not found"}
    assert retrieval_content_kind(bash_error, {}) == "execution_output"
    python_code = {**chunk, "language": "python", "content": "def run():\n    return 0"}
    assert retrieval_content_kind(python_code, {}) == "implementation"


def test_execution_metadata_can_be_in_an_earlier_fragment_of_the_same_block():
    text = '{"artifact_type":"execution_result", "status":"passed"}'
    chunk = {
        "language": "json",
        "content": '"status":"passed"}',
        "source_spans": [{"message_id": "msg"}],
        "metadata": {"block_fragment": True, "block_start_offset": 0, "block_end_offset": len(text)},
    }
    assert retrieval_content_kind(chunk, {"msg": {"content": text}}) == "execution_output"
