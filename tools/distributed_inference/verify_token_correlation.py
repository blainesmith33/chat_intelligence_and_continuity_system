#!/usr/bin/env python3
"""Correlate sampled tokens with native Deck and worker logs without touching devices."""

import argparse
import json
from pathlib import Path
import sys

if __package__:
    from .compare_14b import DECODE, SAMPLE
else:
    from compare_14b import DECODE, SAMPLE

NATIVE_KEYS = ("pid", "graphs", "matmuls", "nodes", "cpu_us", "tx", "weights", "live")
DELTA_KEYS = ("graphs", "matmuls", "nodes", "cpu_us", "rx", "tx")
WORKERS = {"pixel", "xps", "s21"}
VERIFIED_COMPLETE = "VERIFIED_COMPLETE"
PARTIALLY_VERIFIED = "PARTIALLY_VERIFIED"
UNVERIFIED = "UNVERIFIED"


def trace(line, request_id):
    if "CICS_TRACE " not in line:
        return {}
    fields = dict(item.split("=", 1) for item in line.split("CICS_TRACE ", 1)[1].split() if "=" in item)
    return fields if fields.get("id") == request_id else {}


def native_records(directory, request_id, worker):
    path = directory / f"{worker}.trace.log"
    if not path.exists():
        path = directory / f"{worker}.trace.live.log"
    found = {}
    if path.exists():
        for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            event = trace(line, request_id)
            if event.get("event") == "computed" and all(key in event for key in NATIVE_KEYS):
                found[int(event["pid"]), int(event["graphs"])] = (number, event)
    return path.name, found


def response_evidence(directory, request, request_id):
    result_path = directory / "result.json"
    result = json.loads(result_path.read_text()) if result_path.exists() else {}
    visible = directory / "assessment.txt"
    output = visible.read_text(errors="replace") if visible.exists() else result.get("content", "")
    timings = result.get("timings", {})
    counts = [count for count in (result.get("generated_tokens"), timings.get("predicted_n"),
                                  result.get("usage", {}).get("completion_tokens")) if count is not None]
    reported = counts[0] if counts else None
    matches_request = (result.get("trace_id") == request_id
                       and result.get("request_started_utc") == request["request_started_utc"])
    stream = directory / "response.sse"
    stream_finished = not stream.exists() or any(line.strip() == b"data: [DONE]" for line in stream.read_bytes().splitlines())
    complete = bool(matches_request and output.strip() and result.get("content") == output and not result.get("error")
                    and stream_finished and type(reported) is int and reported > 0
                    and all(type(count) is int and count == reported for count in counts))
    return output, reported, timings.get("predicted_per_second"), complete, not result or matches_request


def corroborate(directory):
    request = json.loads((directory / "request.json").read_text())
    request_id = request.get("trace_id") or request["id"]
    launch_path = directory / "launch.json"
    launch = json.loads(launch_path.read_text()) if launch_path.exists() else request
    ports = launch["rpc_ports"]
    if set(ports) != WORKERS or len(set(ports.values())) != len(WORKERS):
        raise ValueError("expected distinct endpoints for Pixel, XPS, and S21+")
    if launch.get("trace_id", request_id) != request_id:
        raise ValueError("launch and request IDs differ")
    baseline = request["startup_counters"]
    expected_pids = {name: baseline[name].get("pid", launch.get("worker_pids", {}).get(name)) for name in ports}
    native = {worker: native_records(directory, request_id, worker) for worker in ports}
    endpoint_names = {f"127.0.0.1:{port}": name for name, port in ports.items()}
    previous = {name: {key: int(baseline[name].get(key, 0)) for key in DELTA_KEYS} for name in ports}
    start_line = request.get("deck_log_offset", 0)
    checks = []
    deck = []
    workers = {}
    batch = None

    for number, line in enumerate((directory / "deck.log").read_text(errors="replace").splitlines(), 1):
        if number <= start_line:
            continue
        if info := DECODE.search(line):
            batch = number, int(info[1])
            deck = []
            workers = {}
            continue
        event = trace(line, request_id)
        if event.get("event") == "deck_computed" and batch:
            deck.append({"line": number, "matmuls": int(event["matmuls"]), "cpu_us": int(event["cpu_us"])})
        if event.get("event") == "graph_ack" and event["endpoint"] in endpoint_names:
            name = endpoint_names[event["endpoint"]]
            pid, graph = int(event["pid"]), int(event["graphs"])
            if graph > previous[name]["graphs"]:
                values = {key: int(event[key]) for key in DELTA_KEYS}
                delta = {key: value - previous[name][key] for key, value in values.items()}
                previous[name] = values
                if batch:
                    path, evidence = native[name]
                    native_line, independent = evidence.get((pid, graph), (None, {}))
                    matched = bool(independent and all(independent[key] == event[key] for key in NATIVE_KEYS))
                    row = {"rpc_ack_log_line": number, "native_file": path, "native_worker_log_line": native_line,
                           "pid": pid, "graph_sequence": graph, "deltas": delta, "native_counters_match": matched,
                           "pid_matches_startup": pid == expected_pids[name]}
                    workers.setdefault(name, []).append(row)
        if (sample := SAMPLE.search(line)) and batch:
            task_id, token_index, token_id = (int(value) for value in sample.groups())
            complete = (all(workers.get(name) and all(
                                row["native_counters_match"] and row["pid_matches_startup"]
                                and row["deltas"]["graphs"] == 1
                                and all(row["deltas"][key] > 0 for key in ("matmuls", "cpu_us", "rx", "tx"))
                                for row in workers[name]) for name in ports)
                        and any(row["matmuls"] > 0 and row["cpu_us"] > 0 for row in deck))
            checks.append({"task_id": task_id, "sampled_token_index": token_index, "token_id": token_id,
                           "sample_log_line": number, "batch_log_line": batch[0], "batch_tokens": batch[1],
                           "deck": deck, "workers": workers, "four_devices_corroborated": complete})
            batch = None

    output, reported, throughput, response_complete, response_matches = response_evidence(directory, request, request_id)
    correlated = sum(sample["four_devices_corroborated"] for sample in checks)
    complete = (
        response_complete and correlated == len(checks) == reported
        and all(sample["sampled_token_index"] == ordinal for ordinal, sample in enumerate(checks, 1))
        and len({sample["task_id"] for sample in checks}) == 1
    )
    verification = UNVERIFIED
    if complete:
        verification = VERIFIED_COMPLETE
    elif correlated and output.strip() and response_matches:
        verification = PARTIALLY_VERIFIED
    return {"request_id": request_id, "request_started_utc": request["request_started_utc"],
            "startup_counters": baseline, "native_wall_clock_timestamps": None, "visible_text_observed": output,
            "verification": verification, "response_complete": response_complete,
            "reported_generated_tokens": reported, "reported_tokens_per_second": throughput,
            "sampled_tokens": len(checks), "corroborated_samples": correlated,
            "corroborated_single_token_decode_samples": sum(
                c["four_devices_corroborated"] and c["batch_tokens"] == 1 and c["sampled_token_index"] > 1 for c in checks
            ), "samples": checks}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    try:
        report = corroborate(args.directory)
    except (OSError, KeyError, ValueError) as exc:
        print(f"Cannot read token evidence: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["verification"] == VERIFIED_COMPLETE else 1


if __name__ == "__main__":
    raise SystemExit(main())
