#!/usr/bin/env python3
"""Measure, apply and restore a named inference profile on the cluster."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import time

if __package__:
    from .cluster import PHONES, Worker, ssh_command
else:
    from cluster import PHONES, Worker, ssh_command


ENDPOINTS = ("deck", "xps", "pixel", "s21")
BASELINE = """
grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo
head -1 /proc/stat
for p in /sys/devices/system/cpu/cpufreq/policy*; do
  [ -d "$p" ] || continue
  for k in scaling_governor scaling_cur_freq scaling_max_freq energy_performance_preference; do
    if [ -r "$p/$k" ]; then printf '%s %s\n' "$p/$k" "$(cat "$p/$k" 2>/dev/null)"; fi
  done
done
"""
THERMAL_LINUX = """
for z in /sys/class/thermal/thermal_zone*; do
  if [ -r "$z/temp" ]; then printf 'thermal %s %s\n' "$(cat "$z/type")" "$(cat "$z/temp")"; fi
done
for z in /sys/class/hwmon/hwmon*; do
  for t in "$z"/temp*_input; do
    if [ -r "$t" ]; then printf 'hwmon %s %s %s\n' "$(cat "$z/name")" "${t##*/}" "$(cat "$t")"; fi
  done
done
for t in /sys/devices/system/cpu/cpu*/thermal_throttle/*_throttle_count; do
  if [ -r "$t" ]; then printf 'throttle %s %s\n' "$t" "$(cat "$t")"; fi
done
"""
THERMAL_ANDROID = r"""
dumpsys thermalservice | grep -E 'Thermal Status|Temperature\{.*mType=(0|2|3)\b' | head -24
dumpsys battery | grep -m 1 '^  temperature:'
"""
FIND_PROCESSES = r"""
import json, os
from pathlib import Path
import sys
target, model = sys.argv[1:]
out = []
for proc in Path('/proc').glob('[0-9]*'):
    try:
        if proc.stat().st_uid != os.getuid() or (proc / 'comm').read_text().strip() != target:
            continue
        args = (proc / 'cmdline').read_bytes().decode(errors='surrogateescape').rstrip('\0').split('\0')
        if not args or (target == 'chrome' and any(arg.startswith('--type=') for arg in args)):
            continue
        if model and not any(arg.endswith('/' + model) for arg in args):
            continue
        env = {}
        for item in (proc / 'environ').read_bytes().decode(errors='surrogateescape').split('\0'):
            key, _, value = item.partition('=')
            if key in ('DISPLAY', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR', 'DBUS_SESSION_BUS_ADDRESS', 'LD_LIBRARY_PATH'):
                env[key] = value
        ticks = int((proc / 'stat').read_text().rsplit(')', 1)[1].split()[19])
        out.append(dict(pid=int(proc.name), start_ticks=ticks, argv=args, cwd=os.readlink(proc / 'cwd'), env=env))
    except OSError:
        continue
print(json.dumps(out))
"""
RESTART = """
import json, os, subprocess, sys
info = json.loads(sys.argv[1])
env = dict(os.environ, **info['env'])
with open(os.devnull, 'wb') as output:
    subprocess.Popen(info['argv'], cwd=info['cwd'], env=env, stdin=subprocess.DEVNULL,
                     stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
"""
STOP_IDLE_MODEL = """
import json, os, re, signal, subprocess, sys, time
from pathlib import Path

pid, ticks = map(int, sys.argv[1:])
def listeners():
    table = subprocess.check_output(['ss', '-Hlnpt'], text=True)
    result = {}
    for row in table.splitlines():
        columns = row.split()
        if len(columns) >= 5 and columns[0] == 'LISTEN' and re.search(r'\\bpid=' + str(pid) + r',', row):
            port = int(columns[3].rsplit(':', 1)[1])
            recv_queue = int(columns[1])
            result[port] = max(result.get(port, 0), recv_queue)
    return result

def verify_identity():
    fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
    if fields[0] == 'Z' or int(fields[19]) != ticks:
        sys.exit('The recorded Phi process identity changed.')

descriptor = os.pidfd_open(pid)
try:
    verify_identity()
    initial = listeners()
    if not initial:
        sys.exit('No TCP listener belongs to the recorded Phi process.')
    for iteration in range(2):
        current = listeners()
        if current.keys() != initial.keys() or any(current.values()):
            sys.exit('The Phi listener changed or has queued connections.')
        for port in current:
            table = subprocess.check_output(['ss', '-Hnt', f'( sport = :{port} )'], text=True)
            if any(line.split()[0] in ('ESTAB', 'SYN-RECV', 'CLOSE-WAIT', 'FIN-WAIT-1', 'FIN-WAIT-2')
                   for line in table.splitlines() if line.split()):
                sys.exit(f'Phi has an active TCP client on port {port}; no signal sent.')
        if iteration == 0:
            time.sleep(0.6)
    verify_identity()
    signal.pidfd_send_signal(descriptor, signal.SIGTERM)
finally:
    os.close(descriptor)
print(json.dumps({'pid': pid, 'verified_idle_ports': sorted(initial)}))
"""


def now():
    return datetime.now(timezone.utc).isoformat()


class Cluster:
    def __init__(self, xps_host):
        self.xps = Worker(
            "xps", 22, "kimberly", host=xps_host, host_key_alias="192.168.1.6",
            identities=(str(Path.home() / ".ssh/xps_peis"),),
        )

    def command(self, name, argv):
        if name == "deck":
            return argv
        if name == "xps":
            return [*ssh_command(self.xps), "-T", f"{self.xps.login}@{self.xps.host}", shlex.join(argv)]
        return ["adb", "-s", PHONES[name].serial, "shell", shlex.join(argv)]

    def run(self, name, argv, check=True):
        call = self.command(name, argv)
        result = subprocess.run(call, text=True, capture_output=True, timeout=30)
        if check and result.returncode:
            raise RuntimeError(f"{name} {shlex.join(argv)}: {(result.stderr or result.stdout).strip()}")
        return result

    def sh(self, name, script):
        return self.run(name, ["sh", "-c", script]).stdout

    def memory(self, name):
        text = self.sh(name, "grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo")
        return {key: int(value) for key, value in re.findall(r"(\w+):\s+(\d+)", text)}

    def capture(self, name, background=True):
        android = name in PHONES
        if android:
            commands = THERMAL_ANDROID
            if background:
                commands += "\nps -A -o PID,NAME,RSS | sort -k3,3nr | head -35\n"
        else:
            commands = THERMAL_LINUX
            if background:
                commands += "\nps -eo pid,uid,%cpu,rss,comm --sort=-rss | head -35\n"
        raw = self.sh(name, BASELINE + commands)
        return {"at": now(), "snapshot": raw}


def save(path, value):
    partial = path.with_suffix(".tmp")
    partial.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    partial.replace(path)


def snapshots(cluster, background=True):
    with ThreadPoolExecutor(max_workers=len(ENDPOINTS)) as pool:
        return dict(zip(ENDPOINTS, pool.map(lambda name: cluster.capture(name, background), ENDPOINTS)))


def run_actions(cluster, name, actions, state, path, label, original=None):
    if not actions:
        return
    record = {"device": name, "group": label, "before_kib": cluster.memory(name), "actions": []}
    state["groups"].append(record)
    for label, apply, undo in actions:
        action = {"name": label, "apply": apply, "rollback": undo, "state": "pending"}
        if original and label in original:
            action["android_original"] = original[label]["original_user_state"]
        record["actions"].append(action)
        save(path, state)
        if apply:
            result = cluster.run(name, apply, check=False)
            action.update(exit=result.returncode, detail=(result.stderr or result.stdout).strip(),
                          state="applied" if result.returncode == 0 else "check-rollback")
        else:
            action.update(state="already-configured")
        save(path, state)
    time.sleep(2)
    record["after_kib"] = cluster.memory(name)
    record["available_delta_kib"] = record["after_kib"]["MemAvailable"] - record["before_kib"]["MemAvailable"]
    save(path, state)


def package_state(cluster, name, package):
    raw = cluster.run(name, ["dumpsys", "package", package]).stdout
    user = re.search(r"^\s*User 0:.*installed=true.*stopped=(true|false).*enabled=(\d+)\b", raw, re.MULTILINE)
    if user:
        return {"stopped": user[1] == "true", "enabled": int(user[2])}
    return None


def android_actions(cluster, name, candidates):
    ps = cluster.sh(name, "ps -A -o NAME,RSS")
    actions = []
    verification = {}
    for package in candidates:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.]+", package) or package == "com.termux":
            raise ValueError(f"invalid Android app allowlist entry: {package}")
        processes = [line for line in ps.splitlines() if line.split() and
                     line.split()[0].split(":", 1)[0] == package]
        if not processes:
            continue
        previous = package_state(cluster, name, package)
        if not previous or previous["stopped"] or previous["enabled"] not in (0, 1):
            verification[package] = {"original_user_state": previous, "processes_before": processes,
                                     "skipped": "package is not in a restorable running state"}
            continue
        launcher = cluster.run(name, ["cmd", "package", "resolve-activity", "--brief", "-a",
                                     "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", package],
                               check=False).stdout.splitlines()
        component = next((line.strip() for line in reversed(launcher) if line.startswith(package + "/")), None)
        if not component:
            verification[package] = {"original_user_state": previous, "processes_before": processes,
                                     "skipped": "no launch activity for verified restoration"}
            continue
        stop = ["am", "force-stop", "--user", "0", package]
        restart = ["am", "start", "-W", "--user", "0", "-a", "android.intent.action.MAIN",
                   "-c", "android.intent.category.LAUNCHER", "-n", component]
        verification[package] = {"original_user_state": previous, "processes_before": processes}
        actions.append((package, stop, restart))
    return actions, verification


def termux_actions(cluster, name):
    whitelist = cluster.run(name, ["cmd", "deviceidle", "whitelist"]).stdout
    actions = []
    if ",com.termux," not in whitelist:
        actions.append(("Termux battery exemption", ["cmd", "deviceidle", "whitelist", "+com.termux"],
                        ["cmd", "deviceidle", "whitelist", "-com.termux"]))
    for option in ("RUN_ANY_IN_BACKGROUND", "RUN_IN_BACKGROUND"):
        value = cluster.run(name, ["cmd", "appops", "get", "com.termux", option]).stdout
        match = re.search(rf"^{option}:\s+(\w+)", value, re.MULTILINE)
        if match and match[1] in {"deny", "ignore", "foreground", "errored"}:
            base = ["cmd", "appops", "set", "com.termux", option]
            actions.append((option, [*base, "allow"], [*base, match[1]]))
    return actions


def linux_services(cluster, name, units):
    for unit in units:
        alive = cluster.run(name, ["systemctl", "--user", "is-active", unit], check=False).stdout.strip()
        if alive == "active":
            yield unit, ["systemctl", "--user", "stop", unit], ["systemctl", "--user", "start", unit]


def linux_apps(cluster, name, profile):
    if name == "xps":
        current = cluster.run(name, ["python3", "-c", FIND_PROCESSES, "llama-server",
                                     profile["xps_pause_idle_model"]]).stdout
        for process in json.loads(current):
            yield "idle XPS Phi server", [
                "python3", "-c", STOP_IDLE_MODEL, str(process["pid"]), str(process["start_ticks"]),
            ], ["python3", "-c", RESTART, json.dumps(process)]
    if name in profile["pause_chrome"]:
        found = cluster.run(name, ["python3", "-c", FIND_PROCESSES, "chrome", ""]).stdout
        main = json.loads(found)
        if main:
            process = main[0]
            process["original_instances"] = [
                {"pid": item["pid"], "start_ticks": item["start_ticks"]} for item in main
            ]
            process["argv"] = (
                ["flatpak", "run", "com.google.Chrome", "--restore-last-session"] if name == "deck"
                else ["google-chrome", "--restore-last-session"]
            )
            yield "Chrome browser", ["kill", "-TERM", *(str(item["pid"]) for item in main)], [
                "python3", "-c", RESTART, json.dumps(process),
            ]


def performance(cluster, target):
    result = cluster.run(target, ["sh", "-c", "command -v powerprofilesctl >/dev/null && powerprofilesctl get"], check=False)
    if result.returncode == 0:
        prior = result.stdout.strip()
        available = cluster.run(target, ["powerprofilesctl", "list"]).stdout
        if prior and prior != "performance" and re.search(r"^\s*\*?\s*performance:", available, re.MULTILINE):
            yield "power profile", ["powerprofilesctl", "set", "performance"], ["powerprofilesctl", "set", prior]
        return
    if target != "deck":
        return
    writable = cluster.run(target, ["sudo", "-n", "true"], check=False).returncode == 0
    if writable:
        for path in sorted(Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_governor")):
            previous = path.read_text().strip()
            if previous != "performance" and "performance" in path.with_name("scaling_available_governors").read_text().split():
                base = ["sudo", "-n", "sh", "-c", 'printf "%s\n" "$1" > "$2"', "cics-profile"]
                yield str(path), [*base, "performance", str(path)], [*base, previous, str(path)]


def apply_profile(cluster, profile, directory, resume=False):
    if not resume:
        directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (directory / "profile.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        activate_profile(cluster, profile, directory, resume)


def activate_profile(cluster, profile, directory, resume=False):
    path = directory / "state.json"
    if resume:
        continuation = directory / "state-continuation.json"
        if continuation.exists():
            path = continuation
        state = json.loads(path.read_text())
        if state["name"] != profile["name"] or state["status"] != "applying":
            raise RuntimeError("only an interrupted activation of the same named profile can resume")
        if any("after_kib" not in group for group in state["groups"]):
            raise RuntimeError("restore the journal before retrying an interrupted action group")
        completed = {(group["device"], group["group"]) for group in state["groups"]}
        path = continuation
        save(path, state)
    else:
        state = {"name": profile["name"], "activated_at": now(), "status": "applying", "groups": []}
        save(path, state)
        completed = set()
    if not (directory / "before.json").exists():
        save(directory / "before.json", snapshots(cluster))
    for name in PHONES:
        if (name, "Android apps") not in completed:
            actions, apps = android_actions(cluster, name, profile["android_apps"][name])
            run_actions(cluster, name, actions, state, path, "Android apps", apps)
            processes = cluster.sh(name, "ps -A -o NAME,RSS")
            for package, evidence in apps.items():
                evidence["processes_after"] = [
                    row for row in processes.splitlines() if row.split() and row.split()[0].split(":", 1)[0] == package
                ]
                evidence["after_user_state"] = package_state(cluster, name, package)
            save(directory / f"{name}-app-states.json", apps)
        if (name, "Termux power exemptions") not in completed:
            run_actions(cluster, name, termux_actions(cluster, name), state, path, "Termux power exemptions")
    for name in ("deck", "xps"):
        if (name, "Desktop applications") not in completed:
            run_actions(cluster, name, list(linux_apps(cluster, name, profile)), state, path, "Desktop applications")
        if (name, "Background services") not in completed:
            run_actions(cluster, name, list(linux_services(cluster, name, profile["linux_services"][name])),
                        state, path, "Background services")
        if (name, "CPU performance") not in completed:
            run_actions(cluster, name, list(performance(cluster, name)), state, path, "CPU performance")
    save(directory / "after.json", snapshots(cluster))
    if any(action["state"] == "check-rollback" for group in state["groups"] for action in group["actions"]):
        state["status"] = "active-with-errors"
    else:
        state["status"] = "active"
    save(path, state)
    print(json.dumps(state))


def still_running(cluster, name, process):
    existing = cluster.run(name, ["cat", f"/proc/{process['pid']}/stat"], check=False)
    if existing.returncode:
        return False
    fields = existing.stdout.rsplit(")", 1)[1].split()
    return fields[0] != "Z" and int(fields[19]) == process["start_ticks"]


def restore_profile(cluster, directory):
    continuation = directory / "state-continuation.json"
    path = continuation if continuation.exists() else directory / "state.json"
    state = json.loads(path.read_text())
    failures = 0
    for group in reversed(state["groups"]):
        for action in reversed(group["actions"]):
            if not action["rollback"] or action["state"] == "restored":
                continue
            name = group["device"]
            original = action.get("android_original")
            if original and package_state(cluster, name, action["name"]) == original:
                action.update(state="restored", restoration="original package state already present")
                save(path, state)
                continue
            if action["name"] in {"idle XPS Phi server", "Chrome browser"}:
                process = json.loads(action["rollback"][-1])
                originals = process.get("original_instances", [process])
                if any(still_running(cluster, name, instance) for instance in originals):
                    action.update(state="restored", restoration="original application process already present")
                    save(path, state)
                    continue
            result = cluster.run(name, action["rollback"], check=False)
            action["restoration"] = (result.stderr or result.stdout).strip()
            matches = not original or package_state(cluster, name, action["name"]) == original
            action["state"] = "restored" if result.returncode == 0 and matches else "rollback-failed"
            failures += action["state"] == "rollback-failed"
            save(path, state)
    state["status"] = "restore-with-errors" if failures else "restored"
    state["restored_at"] = now()
    save(path, state)
    save(directory / "restored.json", snapshots(cluster))
    return failures


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("apply", "resume", "restore", "measure", "monitor"))
    parser.add_argument("--xps-host", required=True)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--profile", default=Path(__file__).with_name("CICS-INFERENCE-MAX.json"), type=Path)
    parser.add_argument("--seconds", type=int, default=120)
    args = parser.parse_args()
    cluster = Cluster(args.xps_host)
    if args.action in {"apply", "resume"}:
        apply_profile(cluster, json.loads(args.profile.read_text()), args.directory, args.action == "resume")
    elif args.action == "restore":
        with (args.directory / "profile.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return bool(restore_profile(cluster, args.directory))
    elif args.action == "measure":
        print(json.dumps(snapshots(cluster), indent=2))
    else:
        deadline = time.monotonic() + args.seconds
        with (args.directory / "thermal-samples.jsonl").open("a", encoding="utf-8") as stream:
            while time.monotonic() < deadline:
                stream.write(json.dumps(snapshots(cluster, background=False)) + "\n")
                stream.flush()
                time.sleep(8)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
