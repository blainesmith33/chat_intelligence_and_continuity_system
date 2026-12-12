#!/usr/bin/env python3
"""Run the fixed three-question comparison on the existing four-device cluster."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from urllib.request import Request, urlopen
from uuid import uuid4

if __package__:
    from . import cluster
else:
    import cluster


MODELS = (
    "Qwen3-14B-Q4_K_M",
    "Qwen2.5-Coder-14B-Instruct-Q4_K_M",
    "DeepSeek-R1-Distill-Qwen-14B-Q4_K_M",
    "phi-4-Q4_K_M",
)
PROMPTS = (
    "Explain why running four independent AI inference nodes is different from distributing one AI model across four devices. Give one advantage and one disadvantage of each approach.",
    "We have a Steam Deck, Dell XPS 13, Pixel 8a and Galaxy S21+. Explain how you would distribute a 14B language model across these devices while minimizing network overhead.",
    "Explain your proposed architecture in exactly four numbered points. Each point must contain no more than 20 words.",
)
DECODE = re.compile(r"decoding batch, n_tokens = (\d+)")
SAMPLE = re.compile(r"task (\d+) \| n_decoded = (\d+), n_remaining = \d+, next token:\s+(\d+)")


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def request_alarm(seconds):
    def expired(_signal, _frame):
        raise TimeoutError("request reached its wall-clock time limit")

    old_handler = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)


def run_probe(command):
    try:
        result = subprocess.run(command, text=True, capture_output=True, timeout=8)
        return result.stdout if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def temperatures(worker=None):
    if worker and worker.serial:
        raw = run_probe(["adb", "-s", worker.serial, "shell", "dumpsys thermalservice"])
        readings = {
            label: float(value) for value, label in re.findall(
                r"Temperature\{mValue=(-?[\d.]+), mType=0, mName=([^,}]+)", raw,
            ) if float(value) > 0
        }
        status = re.search(r"Thermal Status:\s*(\d+)", raw)
        return {"cpu_c": readings, "android_thermal_status": int(status[1]) if status else None}
    remote = [
        *cluster.ssh_command(worker), "-T", f"{worker.login}@{worker.host}",
        'for d in /sys/class/thermal/thermal_zone*; do '
        'if [ "$(cat "$d/type" 2>/dev/null)" = x86_pkg_temp ]; then cat "$d/temp"; fi; done',
    ] if worker else None
    if remote:
        raw = run_probe(remote).strip().splitlines()
        return {"cpu_c": {"x86_pkg_temp": float(raw[0])/1000} if raw and raw[0].isdigit() else {}}
    for sensor in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (sensor / "name").read_text().strip() == "k10temp":
                return {"cpu_c": {"k10temp": int((sensor / "temp1_input").read_text()) / 1000}}
        except OSError:
            continue
    return {"cpu_c": {}}


def resource_sample(pid, worker=None):
    if worker is None:
        data = cluster.deck_process(pid)
        mem = re.search(r"^MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text(), re.MULTILINE)
        data["mem_available_kib"] = int(mem[1]) if mem else None
    else:
        remote = (
            f"cat /proc/{pid}/stat; getconf CLK_TCK; "
            f"grep -E '^(VmRSS|VmHWM|VmSwap):' /proc/{pid}/status; "
            "grep '^MemAvailable:' /proc/meminfo"
        )
        raw = run_probe([*cluster.ssh_command(worker), "-T", f"{worker.login}@{worker.host}", remote])
        data = {"pid": pid}
        lines = raw.splitlines()
        if len(lines) >= 2 and lines[1].isdigit():
            stat = lines[0].rsplit(")", 1)[1].split()
            data["cpu_seconds"] = (int(stat[11]) + int(stat[12])) / int(lines[1])
            data["memory_kib"] = {key: int(value) for key, value in
                                  re.findall(r"^(VmRSS|VmHWM|VmSwap):\s+(\d+)", raw, re.MULTILINE)}
            mem = re.search(r"^MemAvailable:\s+(\d+)", raw, re.MULTILINE)
            data["mem_available_kib"] = int(mem[1]) if mem else None
    data["sample_monotonic"] = time.monotonic()
    data.update(temperatures(worker))
    return data


def resources(server, hosts, pids):
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {"deck": pool.submit(resource_sample, server.pid)}
        futures.update({name: pool.submit(resource_sample, pids[name], worker) for name, worker in hosts.items()})
        return {name: result.result() for name, result in futures.items()}


def chat(port, payload, limit, path):
    started = time.monotonic()
    initial = visible = None
    content, reasoning = [], []
    timings, usage, reason = {}, {}, None
    complete = False
    try:
        with request_alarm(limit), urlopen(Request(
            f"http://{cluster.LOCAL}:{port}/v1/chat/completions", data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        ), timeout=limit) as stream, path.open("wb") as raw:
            for line in stream:
                raw.write(line)
                if not line.startswith(b"data: "):
                    continue
                event = line[6:].strip()
                if event == b"[DONE]":
                    complete = True
                    break
                item = json.loads(event)
                if "error" in item:
                    raise cluster.ClusterError(str(item["error"]))
                timings = item.get("timings") or timings
                usage = item.get("usage") or usage
                for choice in item.get("choices", []):
                    delta = choice.get("delta") or {}
                    if delta.get("content") or delta.get("reasoning_content"):
                        first = time.monotonic() - started
                        initial = initial if initial is not None else first
                        if delta.get("content"):
                            visible = visible if visible is not None else first
                            content.append(delta["content"])
                        if delta.get("reasoning_content"):
                            reasoning.append(delta["reasoning_content"])
                    reason = choice.get("finish_reason") or reason
    except (OSError, ValueError, http.client.HTTPException, cluster.ClusterError) as exc:
        error = f"{type(exc).__name__}: {exc}"
    else:
        error = None if complete and reason is not None else "incomplete response stream"
    return dict(content="".join(content), reasoning_content="".join(reasoning), timings=timings, usage=usage,
                received_first_token_s=initial, first_visible_text_s=visible, total_seconds=time.monotonic()-started,
                finish_reason=reason, error=error)


def all_devices_acknowledged(trace, endpoints, lines):
    acknowledgments = [line for line in lines if "event=graph_ack " in line and f" id={trace} " in line]
    if not all(
        any(f"endpoint=127.0.0.1:{port} " in line for line in acknowledgments)
        for port, _ in endpoints.values()
    ):
        return False
    return any("event=deck_computed " in line and f" id={trace} " in line for line in lines)


def sample_links(log, start, trace, endpoints):
    batch_start = None
    links = []
    lines = log.read_text(errors="replace").splitlines()
    for index, line in enumerate(lines[start:], start + 1):
        if DECODE.search(line):
            batch_start = index
        sample = SAMPLE.search(line)
        if sample and batch_start is not None:
            task, ordinal, token = (int(value) for value in sample.groups())
            links.append(dict(task=task, ordinal=ordinal, token_id=token, decode_line=batch_start,
                              sample_line=index, all_devices_acknowledged=all_devices_acknowledged(
                                  trace, endpoints, lines[batch_start:index - 1],
                              )))
            batch_start = None
    return links


def placement(log, endpoints, buffers, inventory):
    text = log.read_text(errors="replace")
    ids = {name: index for index, name in enumerate(endpoints)}
    count = inventory["repeating_blocks"]
    assignments = {"CPU": "deck", **{f"RPC{i}": name for name, i in ids.items()}}
    layers = {name: [] for name in assignments.values()}
    for block, device in re.findall(r"load_tensors: layer\s+(\d+) assigned to device (\w+)", text):
        layers[assignments[device]].append(int(block))
    if sum(map(len, layers.values())) != count + 1 or any(not values for values in layers.values()):
        raise cluster.ClusterError("layer placement did not include all four devices")
    if any(layers[name] != inventory["placement_estimate"][name]["blocks"] for name in endpoints):
        raise cluster.ClusterError("runtime placement differs from the verified placement manifest")
    return dict(layers=layers, output_block=count, phone_and_xps_buffers_mib=buffers,
                quantization=re.search(r"file type\s*=\s*(.*)", text)[1].strip(),
                deck_model_mib=float(re.search(r"CPU_Mapped model buffer size\s*=\s*([\d.]+)", text)[1]))


def run_question(args, server, port, hosts, tunnels, log, trace, deadline, directory, prompt):
    directory.mkdir()
    baseline = {name: (acks[-1] if (acks := cluster.graph_acks(log, rpc_port, trace)) else {})
                for name, (rpc_port, _) in tunnels.items()}
    startup = len(list(cluster.trace_events(log.read_text(errors="replace"), trace, "deck_computed")))
    pids = {name: event["pid"] if event else json.loads(cluster.worker_control(hosts[name], "status"))["worker"]["pid"]
            for name, event in baseline.items()}
    before = resources(server, hosts, pids)
    offset = len(log.read_text(errors="replace").splitlines())
    payload = {"model": args.model.name, "messages": [{"role": "user", "content": prompt}],
               "stream": True, "stream_options": {"include_usage": True}, "timings_per_token": True,
               "max_tokens": args.tokens, "temperature": 0, "seed": 42, "cache_prompt": False,
               "chat_template_kwargs": {"enable_thinking": False}}
    save(directory / "request.json", dict(trace_id=trace, utc_start=utc_now(), log_lines_before=offset,
                                          startup_counters=baseline, payload=payload))
    result = chat(port, payload, min(args.question_timeout, max(0.1, deadline-time.monotonic())),
                  directory / "response.sse")
    save(directory / "result.json", result)
    if result["error"]:
        return result
    after = resources(server, hosts, pids)
    for name, state in after.items():
        if "cpu_seconds" in before[name] and "cpu_seconds" in state:
            elapsed = state["sample_monotonic"] - before[name]["sample_monotonic"]
            state["process_cpu_percent_one_core"] = (
                (state["cpu_seconds"] - before[name]["cpu_seconds"]) / elapsed * 100
            )
    links = sample_links(log, offset, trace, tunnels)
    count = result["timings"].get("predicted_n") or result["usage"].get("completion_tokens")
    result.update(generated_tokens=count, token_samples=links, resources_before=before, resources_after=after)
    try:
        result.update(deck_compute=cluster.deck_operations(log, trace, startup),
                      remote_compute=cluster.verify_graphs(log, tunnels, trace, hosts, baseline))
        if not count or len(links) != count or not all(link["all_devices_acknowledged"] for link in links):
            raise cluster.ClusterError("not every sampled token had a matching four-device decode batch")
        result["verified_four_device_generation"] = True
    except cluster.ClusterError as exc:
        result.update(verified_four_device_generation=False, evidence_error=str(exc))
    save(directory / "result.json", result)
    return result


def run_model(args, hosts, directory, inventory):
    directory.mkdir()
    trace = uuid4().hex
    log = directory / "deck.log"
    deadline = time.monotonic() + args.model_timeout
    summary = {"model": args.model.name, "trace_id": trace, "loaded": False, "questions": []}
    with ExitStack() as stack:
        try:
            tunnels = {name: stack.enter_context(cluster.run_worker(worker, args, directory / f"{name}.log"))
                       for name, worker in hosts.items()}
            for name, (rpc_port, process) in tunnels.items():
                cluster.await_worker(rpc_port, process, cluster.worker_memory(args, name) * cluster.MIB)
            port = cluster.free_port()
            command = cluster.server_command(args, port, tunnels)
            env = dict(os.environ, LD_LIBRARY_PATH=f"{args.deck_overlay}:{args.runtime / 'install/lib'}",
                       CICS_RPC_TRACE_ID=trace, CICS_LLAMA_LAZY_MMAP="1")
            env.pop("CICS_RPC_VERIFY_WRITES", None)
            if not args.skip_weight_readback:
                env["CICS_RPC_VERIFY_WRITES"] = "1"
            save(directory / "launch.json", dict(trace_id=trace, argv=command, rpc_ports={
                name: value[0] for name, value in tunnels.items()
            }, model_write_readback=not args.skip_weight_readback))
            output = stack.enter_context(log.open("wb"))
            started = time.monotonic()
            server = subprocess.Popen(command, env=env, stdout=output, stderr=subprocess.STDOUT)
            stack.callback(cluster.stop, server)
            cluster.await_server(port, server, tunnels, min(args.load_timeout, deadline-started))
            summary.update(loaded=True, load_seconds=time.monotonic()-started,
                           **placement(log, tunnels, cluster.observe_buffers(log, tunnels), inventory))
            save(directory / "model.json", summary)
            print(f"{args.model.name}: loaded in {summary['load_seconds']:.1f}s", flush=True)
            for index, prompt in enumerate(PROMPTS, 1):
                if time.monotonic() >= deadline:
                    break
                response = run_question(args, server, port, hosts, tunnels, log, trace, deadline,
                                        directory / f"test-{index}", prompt)
                summary["questions"].append({key: response.get(key) for key in (
                    "content", "reasoning_content", "received_first_token_s", "first_visible_text_s",
                    "total_seconds", "timings", "finish_reason", "generated_tokens",
                    "verified_four_device_generation", "error", "evidence_error",
                )})
                save(directory / "model.json", summary)
                print(f"  test {index}: {response.get('generated_tokens', 0)} tokens, "
                      f"{response['total_seconds']:.1f}s, verified={response.get('verified_four_device_generation', False)}",
                      flush=True)
                if response["error"]:
                    break
        except (OSError, ValueError, KeyError, AttributeError, subprocess.SubprocessError, cluster.ClusterError) as exc:
            summary["error"] = f"{type(exc).__name__}: {exc}"
    for name, worker in hosts.items():
        try:
            trace_log = cluster.worker_control(worker, "trace", trace)
            (directory / f"{name}.trace.log").write_text(trace_log, encoding="utf-8")
        except (cluster.ClusterError, OSError, subprocess.SubprocessError) as exc:
            (directory / f"{name}.diagnostic-error.txt").write_text(str(exc), encoding="utf-8")
    save(directory / "model.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--deck-overlay", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--inventory", type=Path, help="Use the verified inventory from a separate directory.")
    parser.add_argument("--models", required=True, type=Path)
    parser.add_argument("--xps-host", required=True)
    parser.add_argument("--tokens", type=int, default=80)
    parser.add_argument("--question-timeout", type=int, default=115)
    parser.add_argument("--load-timeout", type=int, default=180)
    parser.add_argument("--model-timeout", type=int, default=470)
    parser.add_argument("--skip-weight-readback", action="store_true", help="Time checksum-verified model loads without a duplicate RPC read-back.")
    args = parser.parse_args()
    args.context, args.threads, args.worker_threads = 512, 4, 4
    args.persistent, args.verify_compute, args.no_repack, args.no_mmap = True, True, True, False
    args.layers, args.split, args.deck_limit_mib = 4, "1,1,2", None
    args.worker_mib, args.reserve_mib, args.xps_worker_mib = 1536, 768, 640
    xps = cluster.Worker("xps", 22, "kimberly", host=args.xps_host, rpc_port=50054,
                         host_key_alias="192.168.1.6", identities=(str(Path.home()/".ssh/xps_peis"),))
    hosts = {"pixel": cluster.PHONES["pixel"], "xps": xps, "s21": cluster.PHONES["s21"]}
    records = []
    inventory_directory = args.inventory or args.archive / "inventory"
    for name in MODELS:
        signed = inventory_directory / f"{name}.verified.sha256"
        metadata = inventory_directory / f"{name}.json"
        args.model = args.models / f"{name}.gguf"
        if not (signed.is_file() and metadata.is_file() and args.model.is_file()):
            records.append(dict(model=f"{name}.gguf", error="the existing file has no verified inventory entry"))
            continue
        inventory = json.loads(metadata.read_text())
        if args.model.stat().st_size != inventory["file_bytes"]:
            records.append(dict(model=f"{name}.gguf", error="model size differs from the verified inventory"))
            continue
        records.append(run_model(args, hosts, args.archive / name, inventory))
        save(args.archive / "comparison.json", records)
    manifest = []
    for file in sorted(args.archive.rglob("*")):
        if file.is_file() and file.name != "SHA256SUMS":
            manifest.append(f"{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.relative_to(args.archive)}")
    (args.archive / "SHA256SUMS").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
