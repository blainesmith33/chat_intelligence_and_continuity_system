#!/usr/bin/env python3
"""Run a detached, dossier-only architectural assessment with the audited 32B split."""

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from urllib.request import Request, urlopen
from uuid import uuid4

if __package__:
    from . import cluster, compare_14b as evidence
else:
    import cluster
    import compare_14b as evidence


PIDS = {"pixel": 7467, "xps": 1874900, "s21": 13098}
MODEL = "Qwen3-32B-Q4_K_M.gguf"
CONTEXT = 2048
MAX_TOKENS = 250


def post(url, name, body):
    with urlopen(Request(url + name, data=json.dumps(body).encode(),
                         headers={"Content-Type": "application/json"}), timeout=40) as result:
        return json.load(result)


def monitor(done, server, hosts, trace, directory):
    with (directory / "resource-samples.jsonl").open("a", encoding="utf-8", buffering=1) as output:
        while not done.is_set():
            try:
                record = {"utc": evidence.utc_now(), "devices": evidence.resources(server, hosts, PIDS)}
            except (OSError, ValueError, subprocess.SubprocessError, cluster.ClusterError) as exc:
                record = {"utc": evidence.utc_now(), "error": str(exc)}
            output.write(json.dumps(record) + "\n")
            for name, worker in hosts.items():
                if done.is_set():
                    return
                try:
                    native = cluster.worker_control(worker, "trace", trace)
                    destination = directory / f"{name}.trace.live.log"
                    temporary = destination.with_suffix(".tmp")
                    temporary.write_text(native, encoding="utf-8")
                    temporary.replace(destination)
                except (OSError, subprocess.SubprocessError, cluster.ClusterError):
                    continue
            done.wait(45)


def streamed_assessment(url, payload, directory, on_progress):
    start = time.monotonic()
    first = None
    answer, reasoning = [], []
    timings, usage, finish = {}, {}, None
    completed = False
    try:
        with (directory / "response.sse").open("wb", buffering=0) as stream_log, (
            directory / "assessment.txt"
        ).open("w", encoding="utf-8", buffering=1) as text, (
            directory / "reasoning.txt"
        ).open("w", encoding="utf-8", buffering=1) as thoughts, evidence.request_alarm(14 * 3600):
            req = Request(url + "/v1/chat/completions", data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
            with urlopen(req, timeout=1800) as stream:
                for line in stream:
                    stream_log.write(line)
                    if not line.startswith(b"data: "):
                        continue
                    value = line[6:].strip()
                    if value == b"[DONE]":
                        completed = True
                        break
                    event = json.loads(value)
                    if "error" in event:
                        raise cluster.ClusterError(str(event["error"]))
                    timings = event.get("timings") or timings
                    usage = event.get("usage") or usage
                    for choice in event.get("choices", ()):
                        delta = choice.get("delta") or {}
                        for key, pieces, handle in (("content", answer, text), ("reasoning_content", reasoning, thoughts)):
                            if delta.get(key):
                                pieces.append(delta[key])
                                handle.write(delta[key])
                                handle.flush()
                                if first is None:
                                    first = time.monotonic() - start
                                on_progress(first, timings, len(answer))
                        finish = choice.get("finish_reason") or finish
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    else:
        error = None if completed and finish else "incomplete assessment response"
    return {
        "content": "".join(answer), "reasoning_content": "".join(reasoning), "timings": timings,
        "usage": usage, "generated_tokens": timings.get("predicted_n") or usage.get("completion_tokens"),
        "ttft_seconds": first, "request_seconds": time.monotonic() - start, "finish_reason": finish,
        "error": error, "historical_memory_retrieval": "dossier only; no live CICS/RAGS",
    }


def run(args, directory, hosts, trace, status):
    log = directory / "deck.log"
    with ExitStack() as stack:
        tunnels = {}
        for name, worker in hosts.items():
            probe = json.loads(cluster.worker_control(worker, "status"))
            if probe["worker"]["pid"] != PIDS[name] or probe["rpc_connected"] or probe["allocated_bytes"]:
                raise cluster.ClusterError(f"{name} no longer matches the idle audited worker preflight")
            port = cluster.free_port()
            output = stack.enter_context((directory / f"{name}.tunnel.log").open("wb"))
            transport = subprocess.Popen([
                *cluster.ssh_command(worker), "-NT", "-o", "ExitOnForwardFailure=yes",
                "-L", f"127.0.0.1:{port}:127.0.0.1:{worker.rpc_port}", f"{worker.login}@{worker.host}",
            ], stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
            stack.callback(cluster.stop, transport)
            tunnels[name] = (port, transport)
        for name, (rpc_port, transport) in tunnels.items():
            cluster.await_worker(rpc_port, transport, cluster.worker_memory(args, name) * cluster.MIB)
        port = cluster.free_port()
        url = f"http://127.0.0.1:{port}"
        command = cluster.server_command(args, port, tunnels)
        evidence.save(directory / "launch.json", {
            "argv": command, "trace_id": trace, "rpc_ports": {name: item[0] for name, item in tunnels.items()},
            "worker_pids": PIDS, "full_weight_readback": True, "context": CONTEXT, "max_tokens": MAX_TOKENS,
            "load_deadline_seconds": 1800, "request_deadline_seconds": 50400,
        })
        output = stack.enter_context(log.open("wb"))
        env = dict(os.environ, LD_LIBRARY_PATH=f"{args.deck_overlay}:{args.runtime/'install/lib'}",
                   CICS_RPC_TRACE_ID=trace, CICS_RPC_VERIFY_WRITES="1", CICS_LLAMA_LAZY_MMAP="1")
        server = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT, env=env)
        stack.callback(cluster.stop, server)
        started = time.monotonic()
        stopping = threading.Event()
        polling = threading.Thread(target=monitor, args=(stopping, server, hosts, trace, directory), daemon=True)
        polling.start()

        def stop_sampling():
            stopping.set()
            polling.join(timeout=20)

        stack.callback(stop_sampling)
        status("loading", server_pid=server.pid)
        cluster.await_server(port, server, tunnels, 1800)
        buffers = cluster.observe_buffers(log, tunnels)
        inventory = json.loads(args.placement.read_text())
        observed = evidence.placement(log, tunnels, buffers, inventory)
        load_seconds = time.monotonic() - started
        evidence.save(directory / "observed-placement.json", observed)
        status("model_loaded", server_pid=server.pid, load_seconds=load_seconds)
        dossier = (directory / "dossier.md").read_text()
        messages = [{"role": "user", "content": dossier}]
        template_args = {"enable_thinking": False}
        rendered = post(url, "/apply-template", {"messages": messages, "chat_template_kwargs": template_args})
        tokenized = post(url, "/tokenize", {"content": rendered["prompt"], "add_special": True, "parse_special": True})
        count = len(tokenized["tokens"])
        if not 0 < count <= CONTEXT - MAX_TOKENS - 32:
            raise cluster.ClusterError(f"rendered dossier does not leave enough context ({count} prompt tokens)")
        (directory / "rendered-prompt.txt").write_text(rendered["prompt"], encoding="utf-8")
        evidence.save(directory / "actual-token-budget.json", {"prompt_tokens": count, "context": CONTEXT,
                                                               "generation_cap": MAX_TOKENS})
        before = {name: (acks[-1] if (acks := cluster.graph_acks(log, rpc_port, trace)) else {})
                  for name, (rpc_port, _) in tunnels.items()}
        resources_before = evidence.resources(server, hosts, PIDS)
        startup = len(list(cluster.trace_events(log.read_text(errors="replace"), trace, "deck_computed")))
        offset = len(log.read_text(errors="replace").splitlines())
        payload = {"model": MODEL, "messages": messages, "chat_template_kwargs": template_args, "temperature": 0,
                   "seed": 42, "max_tokens": MAX_TOKENS, "stream": True, "cache_prompt": False,
                   "timings_per_token": True, "stream_options": {"include_usage": True}}
        utc = evidence.utc_now()
        evidence.save(directory / "request.json", {"trace_id":trace, "request_started_utc":utc,
            "payload":payload, "deck_log_offset":offset, "startup_deck_graphs":startup, "startup_counters":before})
        status("prompt_submitted", prompt_tokens=count, request_started_utc=utc, server_pid=server.pid)

        def progress(ttft, timings, chunks):
            status("streaming", prompt_tokens=count, request_started_utc=utc, server_pid=server.pid,
                   first_delta_seconds=ttft, visible_chunks=chunks, generated_tokens=timings.get("predicted_n"))

        response = streamed_assessment(url, payload, directory, progress)
        response.update(trace_id=trace, prompt_tokens=count, load_seconds=load_seconds,
                        request_started_utc=utc, placement=observed, verified_four_device_generation=False)
        evidence.save(directory / "result.json", response)
        response["resources_before"] = resources_before
        try:
            response["resources_after"] = evidence.resources(server, hosts, PIDS)
        except (OSError, ValueError, subprocess.SubprocessError, cluster.ClusterError) as exc:
            response["resources_error"] = str(exc)
        links = evidence.sample_links(log, offset, trace, tunnels)
        response["token_samples"] = links
        try:
            response.update(
                deck_compute=cluster.deck_operations(log, trace, startup),
                remote_compute=cluster.verify_graphs(log, tunnels, trace, hosts, before),
            )
            if (response["error"] or not response["content"] or not links
                or len(links) != response["generated_tokens"]
                or not all(sample["all_devices_acknowledged"] for sample in links)):
                raise cluster.ClusterError("the completed response and four-device sampled-token evidence do not match")
            response["verified_four_device_generation"] = True
        except (OSError, ValueError, cluster.ClusterError) as exc:
            response["evidence_error"] = str(exc)
        evidence.save(directory / "result.json", response)
        return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for item in ("runtime", "deck-overlay", "directory", "model", "placement"):
        parser.add_argument(f"--{item}", required=True, type=Path)
    parser.add_argument("--xps-host", required=True)
    args = parser.parse_args()
    args.context, args.threads, args.layers, args.split = CONTEXT, 4, 8, "4,1,3"
    args.verify_compute, args.no_repack, args.no_mmap, args.deck_limit_mib = True, True, False, None
    args.worker_mib, args.xps_worker_mib = 1536, 640
    root = args.directory
    preflight = json.loads((root / "memory-native-readiness.json").read_text())
    if args.model.name != MODEL or not all(x["admitted"] for x in preflight["devices"].values()):
        parser.error("the audited 32B model and a passing four-device memory gate are required")
    xps = cluster.Worker(
        "xps", 22, "kimberly", host=args.xps_host, rpc_port=50054,
        host_key_alias="192.168.1.6", identities=(str(Path.home()/".ssh/xps_peis"),),
    )
    hosts = {"pixel": cluster.PHONES["pixel"], "xps": xps, "s21": cluster.PHONES["s21"]}
    trace = uuid4().hex

    def status(phase, **details):
        evidence.save(root / "status.json", {"phase": phase, "pid": os.getpid(), "trace_id": trace,
                                             "updated_utc": evidence.utc_now(), **details})

    try:
        response = run(args, root, hosts, trace, status)
        phase = "completed" if response["verified_four_device_generation"] else "completed_without_full_evidence"
        status(phase, generated_tokens=response["generated_tokens"], error=response["error"],
               evidence_error=response.get("evidence_error"))
    except (Exception, KeyboardInterrupt) as exc:
        status("failed", error=f"{type(exc).__name__}: {exc}")
        phase = "failed"
    finally:
        for name, worker in hosts.items():
            try:
                native = cluster.worker_control(worker, "trace", trace)
                (root / f"{name}.trace.log").write_text(native, encoding="utf-8")
            except (OSError, ValueError, subprocess.SubprocessError, cluster.ClusterError) as exc:
                (root / f"{name}.trace-error.txt").write_text(str(exc), encoding="utf-8")
        files = sorted(p for p in root.iterdir() if p.is_file() and p.name not in {"job.log", "SHA256SUMS"})
        (root / "SHA256SUMS").write_text("".join(
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files
        ), encoding="utf-8")
    return 0 if phase == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
