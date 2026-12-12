import json

import pytest

from tools.distributed_inference import verify_token_correlation as witness


TRACE_ID = "a" * 32
UTC = "2026-12-11T09:42:10.183350+00:00"
PORTS = {"pixel": 35969, "xps": 42425, "s21": 58067}
PIDS = {"pixel": 7467, "xps": 1874900, "s21": 13098}


def counters(name, graph):
    return dict(pid=PIDS[name], graphs=graph, matmuls=7 * graph, nodes=40 * graph, cpu_us=20_000 * graph,
                rx=1_000_000 + 500 * graph, tx=900_000 + 300 * graph, weights=900_000, live=1_000_000)


def event(kind, endpoint, counts):
    fields = " ".join(f"{key}={value}" for key, value in counts.items())
    return f"CICS_TRACE event={kind} id={TRACE_ID} endpoint={endpoint} {fields}"


@pytest.fixture
def completed_request(tmp_path):
    baseline = {name: counters(name, 1) for name in PORTS}
    (tmp_path / "request.json").write_text(json.dumps({
        "trace_id": TRACE_ID, "rpc_ports": PORTS, "request_started_utc": UTC,
        "startup_counters": baseline, "deck_log_offset": 1,
    }))
    (tmp_path / "result.json").write_text(json.dumps({
        "trace_id": TRACE_ID, "request_started_utc": UTC, "content": " Paris. This",
        "timings": {"predicted_n": 3, "predicted_per_second": 0.00712},
    }))
    log = ["model initialization and startup output"]
    worker_lines = {name: [event("computed", "-", counts)] for name, counts in baseline.items()}
    for ordinal, token in enumerate((12095, 13, 1096), 1):
        log += [
            f"srv  update_slots: decoding batch, n_tokens = {6 if ordinal == 1 else 1}",
            event("deck_computed", "-", {"matmuls": 399, "cpu_us": 20_000_000}),
        ]
        for name, port in PORTS.items():
            snapshot = counters(name, ordinal + 1)
            log.append(event("graph_ack", f"127.0.0.1:{port}", snapshot))
            worker_lines[name].append(event("computed", "-", dict(snapshot, rx=snapshot["rx"] - 9)))
        log.append(f"slot process_toke: id  0 | task 0 | n_decoded = {ordinal}, n_remaining = {3-ordinal}, "
                   f"next token:    {token}")
    (tmp_path / "deck.log").write_text("\n".join(log) + "\n")
    for name, lines in worker_lines.items():
        (tmp_path / f"{name}.trace.log").write_text("\n".join(lines) + "\n")
    return tmp_path


def test_reproduces_the_complete_sample_sequence(completed_request, capsys):
    assert witness.main([str(completed_request)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["verification"] == "VERIFIED_COMPLETE"
    assert result["response_complete"]
    assert result["request_id"] == TRACE_ID
    assert result["request_started_utc"] == UTC
    assert result["reported_generated_tokens"] == 3
    assert result["reported_tokens_per_second"] == 0.00712
    assert result["visible_text_observed"] == " Paris. This"
    assert [sample["token_id"] for sample in result["samples"]] == [12095, 13, 1096]
    assert result["corroborated_samples"] == 3
    assert result["corroborated_single_token_decode_samples"] == 2
    assert result["native_wall_clock_timestamps"] is None


@pytest.mark.parametrize("missing", ["rpc_ack", "native_compute", "deck_compute", "decode"])
def test_rejects_missing_compute_evidence(completed_request, missing):
    path = completed_request / ("xps.trace.log" if missing == "native_compute" else "deck.log")
    lines = path.read_text().splitlines()
    if missing in {"rpc_ack", "native_compute"}:
        target = next(i for i, line in enumerate(lines) if " pid=1874900 graphs=3 " in line)
    else:
        event_text = "event=deck_computed" if missing == "deck_compute" else "decoding batch, n_tokens = 1"
        target = next(i for i, line in enumerate(lines) if event_text in line)
    del lines[target]
    path.write_text("\n".join(lines) + "\n")
    result = witness.corroborate(completed_request)
    assert result["verification"] == "PARTIALLY_VERIFIED"
    assert result["response_complete"]
    assert result["corroborated_samples"] < 3


def test_rejects_mismatched_native_counters(completed_request):
    path = completed_request / "pixel.trace.log"
    path.write_text(path.read_text().replace(" graphs=3 matmuls=21 ", " graphs=3 matmuls=20 "))
    result = witness.corroborate(completed_request)
    row, = result["samples"][1]["workers"]["pixel"]
    assert not row["native_counters_match"]
    assert result["verification"] == "PARTIALLY_VERIFIED"


@pytest.mark.parametrize("removed", [1, 2, 3])
def test_rejects_partial_sample_sequence_even_if_every_found_token_matches(completed_request, removed):
    log = completed_request / "deck.log"
    log.write_text("".join(line for line in log.read_text().splitlines(keepends=True)
                           if f"n_decoded = {removed}," not in line))
    result = witness.corroborate(completed_request)
    assert result["corroborated_samples"] == result["sampled_tokens"] == 2
    assert result["reported_generated_tokens"] == 3
    assert result["verification"] == "PARTIALLY_VERIFIED"


def test_rejects_duplicate_token_ordinal_at_the_correct_total(completed_request):
    log = completed_request / "deck.log"
    log.write_text(log.read_text().replace("n_decoded = 2,", "n_decoded = 1,"))
    result = witness.corroborate(completed_request)
    assert result["corroborated_samples"] == result["reported_generated_tokens"] == 3
    assert result["verification"] == "PARTIALLY_VERIFIED"


@pytest.mark.parametrize("key,value", [("trace_id", "b" * 32), ("request_started_utc", "different"), ("content", "")])
def test_requires_matching_completed_response(completed_request, key, value):
    path = completed_request / "result.json"
    result = json.loads(path.read_text())
    result[key] = value
    path.write_text(json.dumps(result))
    assert witness.corroborate(completed_request)["verification"] == "UNVERIFIED"


def test_cli_returns_nonzero_for_incomplete_response(completed_request, capsys):
    (completed_request / "result.json").unlink()
    (completed_request / "assessment.txt").write_text(" Paris.")
    assert witness.main([str(completed_request)]) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["corroborated_samples"] == 3
    assert result["verification"] == "PARTIALLY_VERIFIED"
    assert not result["response_complete"]
    assert result["visible_text_observed"] == " Paris."


def test_preserves_a_complete_answer_with_a_missing_worker_log(completed_request):
    (completed_request / "s21.trace.log").unlink()
    result = witness.corroborate(completed_request)
    assert result["verification"] == "UNVERIFIED"
    assert result["response_complete"]
    assert result["corroborated_samples"] == 0
    assert result["visible_text_observed"] == " Paris. This"


@pytest.mark.parametrize("source", ["generated_tokens", "predicted_n", "completion_tokens"])
def test_rejects_conflicting_generated_token_counts(completed_request, source):
    path = completed_request / "result.json"
    result = json.loads(path.read_text())
    result["generated_tokens"] = 4 if source == "generated_tokens" else 3
    result["timings"]["predicted_n"] = 4 if source == "predicted_n" else 3
    result["usage"] = {"completion_tokens": 4 if source == "completion_tokens" else 3}
    path.write_text(json.dumps(result))
    result = witness.corroborate(completed_request)
    assert result["verification"] == "PARTIALLY_VERIFIED"
    assert not result["response_complete"]


def test_rejects_a_response_reporting_zero_generated_tokens(completed_request):
    path = completed_request / "result.json"
    result = json.loads(path.read_text())
    result["generated_tokens"] = result["timings"]["predicted_n"] = 0
    result["usage"] = {"completion_tokens": 0}
    path.write_text(json.dumps(result))
    report = witness.corroborate(completed_request)
    assert report["reported_generated_tokens"] == 0
    assert report["verification"] != "VERIFIED_COMPLETE"
    assert not report["response_complete"]


def test_streamed_response_requires_the_wire_completion_marker(completed_request):
    stream = completed_request / "response.sse"
    stream.write_text('data: {"choices":[]}\n\n')
    assert witness.corroborate(completed_request)["verification"] == "PARTIALLY_VERIFIED"
    with stream.open("a") as output:
        output.write("data: [DONE]\n\n")
    assert witness.corroborate(completed_request)["verification"] == "VERIFIED_COMPLETE"
