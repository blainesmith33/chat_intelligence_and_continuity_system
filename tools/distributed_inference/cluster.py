#!/usr/bin/env python3
"""Run llama.cpp on the Deck with bounded RPC workers."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import http.client
import json
import math
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


MIB = 1024 * 1024
LOCAL = "127.0.0.1"
PHONE_RPC_PORT = 50052
REMOTE_RUNTIME = ".local/share/cics-inference"
ADB_RUNTIME = "/data/local/tmp/cics-inference"


@dataclass(frozen=True)
class Worker:
    name: str
    ssh_port: int
    login: str
    serial: str | None = None
    host: str = LOCAL
    rpc_port: int = PHONE_RPC_PORT
    identities: tuple[str, ...] = ()
    host_key_alias: str | None = None


PHONES = {
    "pixel": Worker("pixel", 18022, "u0_a299", "47041JEKB14359"),
    "s21": Worker("s21", 18023, "u0_a385", "RFCRB18F82Z"),
}


class ClusterError(RuntimeError):
    pass


def free_port():
    with socket.socket() as listener:
        listener.bind((LOCAL, 0))
        return listener.getsockname()[1]


def read_exact(connection, length):
    data = bytearray()
    while len(data) < length:
        fragment = connection.recv(length - len(data))
        if not fragment:
            raise ClusterError("worker closed the RPC connection")
        data.extend(fragment)
    return bytes(data)


def rpc_call(connection, command, payload, response_size):
    # This subset of the pinned ggml wire protocol is used for readiness.
    connection.sendall(struct.pack("<BQ", command, len(payload)) + payload)
    (size,) = struct.unpack("<Q", read_exact(connection, 8))
    if size != response_size:
        raise ClusterError(f"worker returned {size} bytes, expected {response_size}")
    return read_exact(connection, size)


def rpc_capacity(port):
    with socket.create_connection((LOCAL, port), timeout=2) as conn:
        rpc_call(conn, 14, b"", 3)  # HELLO
        (device_count,) = struct.unpack("<I", rpc_call(conn, 15, b"", 4))
        if device_count != 1:
            raise ClusterError(f"expected one worker device, got {device_count}")
        return struct.unpack("<QQ", rpc_call(conn, 11, struct.pack("<I", 0), 16))


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def worker_shell(runtime, args):
    return (
        f'cd "{runtime}" && ulimit -c 0 && '
        f'exec env LD_LIBRARY_PATH="$PWD" CICS_RPC_MAX_MIB={args.worker_mib} '
        f'CICS_RPC_RESERVE_MIB={args.reserve_mib} ./rpc-server'
        f' --host {LOCAL} --port {PHONE_RPC_PORT} --device CPU --threads {args.worker_threads}'
    )


def ssh_command(worker):
    command = [
        "ssh", "-F", "/dev/null", "-p", str(worker.ssh_port),
        "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
        "-o", "ConnectTimeout=5", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
    ]
    if worker.identities:
        command += ["-o", "IdentitiesOnly=yes"]
        for identity in worker.identities:
            command += ["-i", identity]
    if worker.host_key_alias:
        command += ["-o", f"HostKeyAlias={worker.host_key_alias}"]
    return command


def worker_control(worker, *command):
    remote = f'cd "$HOME/{REMOTE_RUNTIME}" && exec python3 worker_service.py ' + " ".join(map(str, command))
    result = subprocess.run(
        [*ssh_command(worker), "-T", f"{worker.login}@{worker.host}", remote],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=16,
    )
    if result.returncode:
        raise ClusterError(f"{worker.name} worker control failed: {result.stderr.strip()}")
    return result.stdout


def worker_memory(args, name):
    return args.xps_worker_mib if name == "xps" else args.worker_mib


@contextmanager
def run_worker(phone, args, log):
    forwarded = None
    if args.persistent:
        parameters = [worker_memory(args, phone.name), args.reserve_mib, args.worker_threads]
        if phone.rpc_port != PHONE_RPC_PORT:
            parameters.append(phone.rpc_port)
        state = json.loads(worker_control(phone, "ensure", *parameters))
        log.with_suffix(".service.json").write_text(json.dumps(state) + "\n", encoding="utf-8")
        port = free_port()
        command = [
            *ssh_command(phone), "-NT", "-o", "ExitOnForwardFailure=yes",
            "-L", f"{LOCAL}:{port}:{LOCAL}:{phone.rpc_port}", f"{phone.login}@{phone.host}",
        ]
    elif phone.name in args.adb_worker:
        adb = ["adb", "-s", phone.serial]
        setup = subprocess.run(
            [*adb, "forward", "tcp:0", f"tcp:{PHONE_RPC_PORT}"],
            capture_output=True, text=True, timeout=10, check=True,
        )
        port = int(setup.stdout.strip())
        forwarded = [*adb, "forward", "--remove", f"tcp:{port}"]
        command = [*adb, "shell", "-ntt", worker_shell(ADB_RUNTIME, args)]
    else:
        port = free_port()
        command = [
            "ssh", "-F", "/dev/null", "-ntt", "-p", str(phone.ssh_port),
            "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "ExitOnForwardFailure=yes", "-o", "ConnectTimeout=5",
            "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
            "-L", f"{LOCAL}:{port}:{LOCAL}:{PHONE_RPC_PORT}",
            f"{phone.login}@{LOCAL}", worker_shell(f"$HOME/{REMOTE_RUNTIME}", args),
        ]
    try:
        with log.open("wb") as output:
            process = subprocess.Popen(
                command, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
            )
            try:
                yield port, process
            finally:
                stop(process)
    finally:
        if forwarded:
            subprocess.run(forwarded, capture_output=True, timeout=10, check=False)


def await_worker(port, process, expected_cap):
    deadline = time.monotonic() + 12
    error = None
    while time.monotonic() < deadline and process.poll() is None:
        try:
            available, cap = rpc_capacity(port)
        except (OSError, ClusterError) as exc:
            error = exc
            time.sleep(0.25)
            continue
        if cap != expected_cap or not available:
            raise ClusterError(f"worker memory admission failed (available {available}, cap {cap})")
        return available
    raise ClusterError(f"worker unavailable (process status {process.poll()}, last error {error})")


def await_server(port, server, workers, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise ClusterError(f"llama-server exited with status {server.returncode}")
        if any(process.poll() is not None for _, process in workers.values()):
            raise ClusterError("a worker disconnected during model loading")
        try:
            with urlopen(f"http://{LOCAL}:{port}/health", timeout=1) as response:
                if json.load(response).get("status") == "ok":
                    return
        except (URLError, OSError, ValueError, http.client.HTTPException):
            pass
        time.sleep(0.5)
    raise ClusterError("model did not become ready before the deadline")


def server_command(args, port, endpoints):
    command = [
        str(args.runtime / "install/bin/llama-server"), "--model", str(args.model),
        "--alias", args.model.name, "--host", LOCAL, "--port", str(port), "--ctx-size", str(args.context),
        "--parallel", "1", "--threads", str(args.threads), "--threads-batch", str(args.threads),
        "--batch-size", "128", "--ubatch-size", "64", "--no-warmup",
    ]
    if endpoints:
        command += [
            "--rpc", ",".join(f"{LOCAL}:{port}" for port, _ in endpoints.values()),
            "--split-mode", "layer", "--tensor-split", args.split or ",".join("1" for _ in endpoints),
            "--n-gpu-layers", str(args.layers),
        ]
    else:
        command += ["--n-gpu-layers", "0"]
    if args.no_mmap:
        command += ["--no-mmap"]
    if getattr(args, "no_repack", False):
        command += ["--no-repack"]
    if getattr(args, "verify_compute", False):
        command += ["--log-verbosity", "4", "--fit", "off"]
    limits = ["prlimit", "--core=0:0"]
    if args.deck_limit_mib:
        limit = args.deck_limit_mib * MIB
        limits += [f"--as={limit}:{limit}"]
    return [*limits, "--", *command]


def generate(port, args, *, drop=None, logs=None):
    request = Request(
        f"http://{LOCAL}:{port}/completion",
        data=json.dumps({
            "prompt": args.prompt, "n_predict": args.tokens, "temperature": 0, "cache_prompt": False,
            "stream": drop is not None,
        }).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=args.timeout) as response:
            if drop:
                disconnect_generation(response, drop, logs)
            result = json.load(response)
    except (HTTPError, URLError, OSError, ValueError, http.client.HTTPException) as exc:
        raise ClusterError(f"completion failed: {exc}") from exc
    if not isinstance(result.get("content"), str) or not result.get("tokens_predicted"):
        raise ClusterError("completion returned no generated tokens")
    return result


def disconnect_generation(response, drop, logs):
    name, tunnel = drop
    interrupted = None
    failure = None
    completed = False
    try:
        for line in response:
            if not line.startswith(b"data: "):
                continue
            event = json.loads(line[6:])
            if interrupted is None and event.get("content") and not event.get("stop"):
                interrupted = event["content"]
                stop(tunnel)
            if event.get("stop"):
                completed = True
                break
    except (OSError, ValueError, http.client.HTTPException) as exc:
        failure = f"{type(exc).__name__}: {exc}"
    if interrupted is None:
        raise ClusterError("disconnect test did not see a generated token before injection")
    record = {"phone": name, "first_content": interrupted, "completed": completed, "stream_error": failure}
    (logs / "disconnect.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
    if completed:
        raise ClusterError("disconnect test received a completed response")
    raise ClusterError(f"{name} RPC tunnel disconnected during generation; incomplete request")


def trace_events(lines, trace_id, event):
    for line in lines.splitlines():
        if "CICS_TRACE " not in line:
            continue
        fields = dict(field.split("=", 1) for field in line.split("CICS_TRACE ", 1)[1].split())
        if fields.get("id") == trace_id and fields.get("event") == event:
            yield fields


COUNTERS = ("pid", "graphs", "matmuls", "nodes", "cpu_us", "rx", "tx", "writes", "reads", "weights", "live", "rss_kib")


def counters(event):
    return {name: int(event[name]) for name in COUNTERS}


def graph_acks(log, port, trace_id):
    return [
        counters(event)
        for event in trace_events(log.read_text(errors="replace"), trace_id, "graph_ack")
        if event["endpoint"] == f"{LOCAL}:{port}"
    ]


def verify_graphs(log, workers, trace_id, hosts=PHONES, baseline=None):
    baseline = baseline or {}
    evidence = {}
    for name, (port, _) in workers.items():
        before = baseline.get(name, {})
        first_generation_graph = before.get("graphs", 0)
        matching = [event for event in graph_acks(log, port, trace_id) if event["graphs"] > first_generation_graph]
        if not matching:
            raise ClusterError(f"{name} returned no graph acknowledgments")
        latest = matching[-1]
        native = worker_control(hosts[name], "trace", trace_id)
        (log.parent / f"{name}.trace.log").write_text(native, encoding="utf-8")
        computed = [
            counters(event) for event in trace_events(native, trace_id, "computed")
            if int(event["graphs"]) > first_generation_graph and int(event["pid"]) == latest["pid"]
        ]
        compared = ("pid", "graphs", "matmuls", "nodes", "cpu_us")
        if (latest["graphs"] - first_generation_graph < 2
                or latest["cpu_us"] <= before.get("cpu_us", 0) or latest["matmuls"] <= before.get("matmuls", 0)
                or not latest["weights"] or not latest["reads"] or len(computed) != len(matching)
                or before.get("pid", latest["pid"]) != latest["pid"]
                or any(ack[key] != event[key] for ack, event in zip(matching, computed) for key in compared)):
            raise ClusterError(f"{name} graph acknowledgments did not match native compute counters")
        evidence[name] = dict(
            latest, generation={
                key: latest[key] - before.get(key, 0)
                for key in ("graphs", "matmuls", "nodes", "cpu_us", "rx", "tx")
            },
        )
    return evidence


def deck_process(pid):
    proc = Path(f"/proc/{pid}")
    fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
    status = (proc / "status").read_text()
    io = dict(line.split(": ", 1) for line in (proc / "io").read_text().splitlines())
    memory = {
        key: int(value) for key, value in
        re.findall(r"^(VmRSS|VmHWM|VmSwap|RssAnon|RssFile):\s+(\d+) kB", status, re.MULTILINE)
    }
    return {
        "pid": pid,
        "cpu_seconds": (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK"),
        "major_faults": int(fields[9]), "storage_read_bytes": int(io["read_bytes"]),
        "memory_kib": memory,
    }


def deck_operations(log, trace_id, startup_count):
    events = list(trace_events(log.read_text(errors="replace"), trace_id, "deck_computed"))[startup_count:]
    result = {name: sum(int(event[name]) for event in events) for name in ("nodes", "matmuls", "cpu_us")}
    if not events or not result["matmuls"]:
        raise ClusterError("no Deck CPU matrix operations were recorded during generation")
    return dict(result, graphs=len(events))


def verify_recovery(root, recovered_logs, names):
    first = root / "attempt-1"
    if not (first / "disconnect.json").is_file():
        raise ClusterError("recovery test did not inject the requested disconnect")
    interrupted = json.loads((first / "disconnect.json").read_text())
    initial = json.loads((first / "request.json").read_text())
    outcome = json.loads((recovered_logs / "result.json").read_text())
    if interrupted["completed"] or initial["id"] == outcome["trace_id"]:
        raise ClusterError("recovery did not restart an interrupted request")
    reclaimed = {}
    for name in names:
        closed = list(trace_events((first / f"{name}.trace.log").read_text(), initial["id"], "closed"))
        active = json.loads((first / f"{name}.service.json").read_text())["worker"]["pid"]
        if (not any(event["live"] == "0" and int(event["pid"]) == active and int(event["weights"]) > 0
                    for event in closed) or outcome["verified_worker_compute"][name]["pid"] != active):
            raise ClusterError(f"{name} did not prove cleanup and reconnection on its original worker")
        reclaimed[name] = active
    record = {
        "interrupted": interrupted, "interrupted_trace": initial["id"], "restarted_trace": outcome["trace_id"],
        "reconnected_worker_pids": reclaimed,
    }
    (root / "recovery.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def observe_buffers(log, workers):
    devices = {port: name for name, (port, _) in workers.items()}
    observed = {name: {} for name in workers}
    for line in log.read_text(errors="replace").splitlines():
        match = re.search(
            r"RPC\d*\[127\.0\.0\.1:(\d+)\].*?\b(model|KV|compute) buffer size\s*=\s*([\d.]+)\s*MiB",
            line,
        )
        if match and (name := devices.get(int(match[1]))):
            observed[name][match[2]] = float(match[3])
    return observed


def supervise(server, workers):
    while server.poll() is None:
        if any(process.poll() is not None for _, process in workers.values()):
            raise ClusterError("a worker disconnected from the live model")
        time.sleep(0.5)
    if server.returncode:
        raise ClusterError(f"llama-server exited with status {server.returncode}")


def run_attempt(args, logs, attempt):
    logs.mkdir()
    trace_id = uuid4().hex if args.verify_compute else None
    try:
        execute_attempt(args, logs, trace_id, attempt)
    finally:
        if trace_id:
            for name, worker in args.workers.items():
                try:
                    native = worker_control(worker, "trace", trace_id)
                    (logs / f"{name}.trace.log").write_text(native, encoding="utf-8")
                    state = worker_control(worker, "status")
                    (logs / f"{name}.after.json").write_text(state, encoding="utf-8")
                except (ClusterError, OSError, subprocess.SubprocessError) as exc:
                    (logs / f"{name}.diagnostic-error.txt").write_text(str(exc), encoding="utf-8")


def execute_attempt(args, logs, trace_id, attempt):
    workers = {}
    with ExitStack() as stack:
        for name, worker in args.workers.items():
            workers[name] = stack.enter_context(run_worker(worker, args, logs / f"{name}.log"))
        with ThreadPoolExecutor(max_workers=max(1, len(workers))) as pool:
            checks = {
                name: pool.submit(await_worker, port, process, worker_memory(args, name) * MIB)
                for name, (port, process) in workers.items()
            }
            capacities = {name: check.result() for name, check in checks.items()}
        port = args.port or free_port()
        log = logs / "deck.log"
        lib_paths = (str(args.deck_overlay), str(args.runtime / "install/lib"))
        env = dict(os.environ, LD_LIBRARY_PATH=":".join(lib_paths), CICS_RPC_VERIFY_WRITES="1")
        if trace_id:
            env["CICS_RPC_TRACE_ID"] = trace_id
        if args.lazy_mmap:
            env["CICS_LLAMA_LAZY_MMAP"] = "1"
        command = server_command(args, port, workers)
        if trace_id:
            record = {
                "id": trace_id, "model": str(args.model), "prompt": args.prompt, "tokens": args.tokens,
                "argv": command, "rpc_ports": {name: port for name, (port, _) in workers.items()},
            }
            (logs / "request.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
        started = time.monotonic()
        with log.open("wb") as output:
            server = subprocess.Popen(
                command, env=env, stdout=output, stderr=subprocess.STDOUT,
            )
            stack.callback(stop, server)
            await_server(port, server, workers, args.timeout)
            buffers = observe_buffers(log, workers)
            if any(not sizes.get("model") for sizes in buffers.values()):
                raise ClusterError("model startup did not report weights on every selected worker")
            status = {
                "endpoint": f"http://{LOCAL}:{port}", "available_bytes": capacities,
                "worker_buffers_mib": buffers,
                "phone_buffers_mib": {name: sizes for name, sizes in buffers.items() if name in PHONES},
                "load_seconds": round(time.monotonic() - started, 2),
            }
            if args.prompt is not None:
                drop = (args.drop_worker_once, workers[args.drop_worker_once][1]) if attempt == 0 and args.drop_worker_once else None
                if trace_id:
                    before = deck_process(server.pid)
                    request_time = datetime.now(timezone.utc).isoformat()
                    startup_deck = len(list(trace_events(log.read_text(errors="replace"), trace_id, "deck_computed")))
                    baseline = {
                        name: (acks[-1] if (acks := graph_acks(log, rpc_port, trace_id)) else {})
                        for name, (rpc_port, _) in workers.items()
                    }
                    record.update(
                        request_started_utc=request_time, startup_counters=baseline,
                        startup_deck_graphs=startup_deck, deck_before=before,
                    )
                    (logs / "request.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
                result = generate(port, args, drop=drop, logs=logs)
                status.update(content=result["content"], timings=result.get("timings"))
                if trace_id:
                    after = deck_process(server.pid)
                    status.update(
                        trace_id=trace_id, request_started_utc=request_time, deck_pid=server.pid,
                        deck_cpu_seconds=round(after["cpu_seconds"] - before["cpu_seconds"], 3),
                        deck_major_faults=after["major_faults"] - before["major_faults"],
                        deck_storage_read_bytes=after["storage_read_bytes"] - before["storage_read_bytes"],
                        deck_memory_kib=after["memory_kib"], deck_compute=deck_operations(log, trace_id, startup_deck),
                        verified_worker_compute=verify_graphs(log, workers, trace_id, args.workers, baseline),
                    )
            record = json.dumps(status)
            (logs / "result.json").write_text(record + "\n", encoding="utf-8")
            print(record, flush=True)
            if args.prompt is None:
                supervise(server, workers)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path, help="Pinned Deck llama.cpp runtime.")
    parser.add_argument("--deck-overlay", required=True, type=Path, help="Directory of the patched RPC library.")
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--log-dir", required=True, type=Path, help="New directory for the run logs.")
    parser.add_argument("--prompt", help="Run one completion. Omit to serve the CICS HTTP API.")
    parser.add_argument("--port", type=int, default=0, help="Deck HTTP port. Zero chooses a free port.")
    parser.add_argument("--phone", choices=PHONES, action="append", help="Repeat to select multiple phones.")
    parser.add_argument("--xps-host", help="Include the XPS as an additional persistent RPC worker.")
    parser.add_argument("--xps-ssh-port", type=int, default=22)
    parser.add_argument("--xps-host-key", default="192.168.1.6", help="Known SSH host identity for the XPS.")
    parser.add_argument("--xps-rpc-port", type=int, default=PHONE_RPC_PORT)
    parser.add_argument("--xps-worker-mib", type=int, default=4096)
    parser.add_argument("--worker-order", help="Comma-separated placement order of the selected workers.")
    parser.add_argument("--adb-worker", choices=PHONES, default=[], action="append",
                        help="Use authorized ADB shell for an already deployed worker when SSH is unavailable.")
    parser.add_argument("--local-only", action="store_true", help="Run the Deck-only control.")
    parser.add_argument("--persistent", action="store_true", help="Use the deployed Termux worker supervisors.")
    parser.add_argument("--verify-compute", action="store_true", help="Require matched native graph counters for one completion.")
    parser.add_argument("--drop-worker-once", choices=(*PHONES, "xps"), help="Terminate one tunnel after the first streamed content, then retry.")
    parser.add_argument("--layers", type=int, default=6, help="Model layers to distribute across selected phones.")
    parser.add_argument("--split", help="Comma-separated relative layer shares in the selected phone order.")
    parser.add_argument("--worker-mib", type=int, default=768)
    parser.add_argument("--reserve-mib", type=int, default=768)
    parser.add_argument("--deck-limit-mib", type=int, help="Optional Deck address-space cap for controlled comparisons.")
    parser.add_argument("--no-mmap", action="store_true", help="Read weights directly into the selected backend buffers.")
    parser.add_argument("--no-repack", action="store_true", help="Keep Deck weights file-backed when mmap is enabled.")
    parser.add_argument("--lazy-mmap", action="store_true", help="Fault in model pages on demand instead of eager prefetch.")
    parser.add_argument("--context", type=int, default=512)
    parser.add_argument("--tokens", type=int, default=16)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--worker-threads", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--retries", type=int, default=1)
    args = parser.parse_args(argv)
    args.phone = list(dict.fromkeys(args.phone or PHONES))
    args.workers = {} if args.local_only else {name: PHONES[name] for name in args.phone}
    if args.xps_host:
        if not args.persistent or args.local_only:
            parser.error("--xps-host requires persistent workers")
        if not all(0 < port <= 65535 for port in (args.xps_ssh_port, args.xps_rpc_port)):
            parser.error("invalid XPS port")
        args.workers["xps"] = Worker(
            "xps", args.xps_ssh_port, "kimberly", host=args.xps_host, rpc_port=args.xps_rpc_port,
            identities=(str(Path.home() / ".ssh/xps_peis"), str(Path.home() / ".ssh/id_ed25519")),
            host_key_alias=args.xps_host_key,
        )
    if args.worker_order:
        names = args.worker_order.split(",")
        if len(names) != len(args.workers) or set(names) != set(args.workers):
            parser.error("--worker-order must list every selected worker once")
        args.workers = {name: args.workers[name] for name in names}
    if args.layers < len(args.workers):
        parser.error("--layers must be at least the number of selected workers")
    if args.split:
        try:
            shares = [float(share) for share in args.split.split(",")]
        except ValueError:
            parser.error("--split requires numeric shares")
        if len(shares) != len(args.workers) or any(not math.isfinite(share) or share <= 0 for share in shares):
            parser.error("--split requires one finite positive share per selected worker")
    if not set(args.adb_worker).issubset(args.phone):
        parser.error("--adb-worker must name a selected phone")
    if args.persistent and (args.adb_worker or args.local_only):
        parser.error("--persistent requires SSH phone workers")
    if args.verify_compute and (not args.persistent or args.prompt is None or args.tokens < 2):
        parser.error("--verify-compute requires persistent workers and one completion of at least two tokens")
    if args.drop_worker_once and (
        not args.verify_compute or args.drop_worker_once not in args.workers or not args.retries
    ):
        parser.error("--drop-worker-once requires verification, a selected worker, and a retry")
    if min(args.worker_mib, args.xps_worker_mib, args.reserve_mib, args.context, args.tokens, args.threads,
           args.worker_threads, args.timeout) <= 0 or args.retries < 0 or not 0 <= args.port <= 65535:
        parser.error("sizes and timeouts must be positive and the port must be valid")
    if args.deck_limit_mib is not None and args.deck_limit_mib <= 0:
        parser.error("--deck-limit-mib must be positive")
    if args.prompt is None and args.port == 0:
        parser.error("serving requires a fixed --port so clients can reconnect")
    if not args.model.is_file() or not (args.deck_overlay / "libggml-rpc.so.0").is_file():
        parser.error("model and patched Deck RPC library must exist")
    if args.verify_compute and not (args.deck_overlay / "libggml-cpu.so.0").is_file():
        parser.error("compute verification requires the instrumented Deck CPU library")
    if args.lazy_mmap and (args.no_mmap or not (args.deck_overlay / "libllama.so.0").is_file()):
        parser.error("--lazy-mmap requires mmap and the patched Deck model loader")
    args.log_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    for attempt in range(args.retries + 1):
        logs = args.log_dir / f"attempt-{attempt + 1}"
        try:
            run_attempt(args, logs, attempt)
            if args.drop_worker_once:
                verify_recovery(args.log_dir, logs, args.workers)
            return 0
        except (ClusterError, OSError, subprocess.SubprocessError) as exc:
            print(f"{logs}: {exc}", file=sys.stderr, flush=True)
            if attempt < args.retries:
                time.sleep(2)
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
