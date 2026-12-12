#!/usr/bin/env python3
"""Control a persistent, loopback-only Termux RPC worker."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import resource
import signal
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent
LOG = ROOT / "worker.log"
STATE = ROOT / "worker.json"
BINARY = ROOT / "rpc-server-audited"


def process_info(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        if fields[0] == "Z":
            return {}
        status = Path(f"/proc/{pid}/status").read_text()
        memory = {}
        for name, value in re.findall(r"^(VmRSS|VmHWM|VmSwap):\s+(\d+) kB", status, re.MULTILINE):
            memory[name] = int(value)
        return {"pid": pid, "start_ticks": int(fields[19]), "memory_kib": memory}
    except (OSError, IndexError, ValueError):
        return {}


def saved_state():
    try:
        state = json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}
    current = process_info(state["supervisor"]["pid"])
    return state if current.get("start_ticks") == state["supervisor"]["start_ticks"] else {}


def log_tail():
    try:
        with LOG.open("rb") as stream:
            stream.seek(max(0, LOG.stat().st_size - 256 * 1024))
            return stream.read().decode(errors="replace").splitlines()
    except FileNotFoundError:
        return []


def status():
    state = saved_state()
    if not state:
        return {"health": "stopped"}
    native = process_info(state["worker"]["pid"])
    state["worker"] = native if native.get("start_ticks") == state["worker"]["start_ticks"] else {}
    state["health"] = "running" if state["worker"] else "restarting"
    lines = log_tail()
    pid = state["worker"].get("pid")
    boundary = f"CICS_WORKER started pid={pid} "
    recent = next((index for index, line in reversed(list(enumerate(lines))) if line.startswith(boundary)), None)
    if recent is not None:
        lines = lines[recent + 1:]
    connection = next((
        line for line in reversed(lines) if line in {"Accepted client connection", "Client connection closed"}
    ), "")
    state["rpc_connected"] = bool(pid and connection == "Accepted client connection")
    memory = next((line for line in reversed(lines) if line.startswith("CICS RPC ") and " live=" in line), "")
    state["allocated_bytes"] = int(memory.rsplit(" live=", 1)[1]) if pid and memory else 0
    trace = next((line for line in reversed(lines) if line.startswith("CICS_TRACE ")), "")
    if trace:
        fields = dict(field.split("=", 1) for field in trace.split()[1:])
        if int(fields["pid"]) == state["worker"].get("pid"):
            state["last_rpc"] = fields
    return state


def configuration(cap, reserve, threads, port):
    return [cap, reserve, threads] if port == 50052 else [cap, reserve, threads, port]


def supervise(cap, reserve, threads, port):
    def terminate(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, terminate)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with (ROOT / "worker.run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        generation = 0
        while True:
            generation += 1
            env = dict(os.environ, CICS_RPC_MAX_MIB=str(cap), CICS_RPC_RESERVE_MIB=str(reserve))
            worker = subprocess.Popen(
                [str(BINARY), "--host", "127.0.0.1", "--port", str(port), "--device", "CPU",
                 "--threads", str(threads)], stdin=subprocess.DEVNULL, env=env, cwd=ROOT,
            )
            try:
                state = {
                    "supervisor": process_info(os.getpid()), "worker": process_info(worker.pid),
                    "generation": generation, "configuration": configuration(cap, reserve, threads, port),
                    "started_at": time.time(),
                }
                if state["worker"]:
                    pending = STATE.with_suffix(".tmp")
                    pending.write_text(json.dumps(state) + "\n")
                    pending.replace(STATE)
                print(f"CICS_WORKER started pid={worker.pid} generation={generation}", flush=True)
                code = worker.wait()
                print(f"CICS_WORKER exited pid={worker.pid} status={code}; restarting", flush=True)
                time.sleep(2)
            finally:
                if worker.poll() is None:
                    worker.terminate()
                    try:
                        worker.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        worker.kill()
                        worker.wait()


def ensure(cap, reserve, threads, port):
    with (ROOT / "worker.control.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # The supervisor holds this lock for its lifetime, including restart intervals.
        with (ROOT / "worker.run.lock").open("a") as running:
            try:
                fcntl.flock(running, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                fcntl.flock(running, fcntl.LOCK_UN)
            else:
                fcntl.flock(running, fcntl.LOCK_UN)
                with LOG.open("ab") as output:
                    subprocess.Popen(
                        [sys.executable, str(Path(__file__).resolve()), "run",
                         *map(str, configuration(cap, reserve, threads, port))],
                        stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True,
                    )
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            state = status()
            if state.get("configuration") not in (None, configuration(cap, reserve, threads, port)):
                raise RuntimeError(f"active worker configuration is {state['configuration']}; stop it before changing limits")
            if state["health"] == "running":
                return state
            time.sleep(0.2)
        raise RuntimeError(f"worker did not start; inspect {LOG}")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("ensure", "run"):
        command = actions.add_parser(action)
        for name in ("cap", "reserve", "threads"):
            command.add_argument(name, type=int)
        command.add_argument("port", type=int, nargs="?", default=50052)
    actions.add_parser("status")
    actions.add_parser("stop")
    actions.add_parser("trace").add_argument("id")
    args = parser.parse_args()
    try:
        if args.action == "run":
            supervise(args.cap, args.reserve, args.threads, args.port)
        elif args.action == "ensure":
            print(json.dumps(ensure(args.cap, args.reserve, args.threads, args.port)))
        elif args.action == "trace":
            if not re.fullmatch(r"[a-f0-9]{32}", args.id):
                parser.error("trace ID must be 32 lowercase hex digits")
            if LOG.exists():
                with LOG.open() as log:
                    for line in log:
                        if line.startswith("CICS_TRACE ") and f" id={args.id} " in line:
                            print(line, end="")
        elif args.action == "stop":
            with (ROOT / "worker.control.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                state = saved_state()
                if state:
                    os.kill(state["supervisor"]["pid"], signal.SIGTERM)
                deadline = time.monotonic() + 8
                while saved_state() and time.monotonic() < deadline:
                    time.sleep(0.2)
                if saved_state():
                    raise RuntimeError("worker supervisor did not stop")
                print(json.dumps(status()))
        else:
            print(json.dumps(status()))
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
