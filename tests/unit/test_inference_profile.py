import json
from pathlib import Path
import signal
import subprocess
import sys
from types import SimpleNamespace

import pytest

from tools.distributed_inference import profile


def process_stat(pid, ticks, state="S"):
    fields = ["0"] * 20
    fields[0] = state
    fields[19] = str(ticks)
    return f"{pid} (application) {' '.join(fields)}"


@pytest.mark.parametrize(
    ("queued_second", "active_second", "own_listener", "final_ticks", "expected_signal"),
    [(0, False, True, 77, True), (2, False, True, 77, False), (0, True, True, 77, False),
     (0, False, False, 77, False), (0, False, True, 78, False)],
)
def test_idle_listener_uses_recv_queue_and_rechecks_clients(
    monkeypatch, queued_second, active_second, own_listener, final_ticks, expected_signal,
):
    listener_queues = iter((0, 0, queued_second))
    established = iter(("", "ESTAB 0 0 127.0.0.1:9090 127.0.0.1:41000" if active_second else ""))
    generations = iter((77, final_ticks))
    sent = []
    monkeypatch.setattr(sys, "argv", ["guard", "123", "77"])
    monkeypatch.setattr(Path, "read_text", lambda self: process_stat(123, next(generations)))
    monkeypatch.setattr(profile.os, "pidfd_open", lambda pid: 99, raising=False)
    monkeypatch.setattr(profile.os, "close", lambda fd: None)
    monkeypatch.setattr(profile.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(signal, "pidfd_send_signal", lambda fd, sig: sent.append((fd, sig)), raising=False)

    def fake_ss(command, text):
        if command[1] == "-Hlnpt":
            assert command == ["ss", "-Hlnpt"]
            unrelated = 'LISTEN 2 1 127.0.0.1:50054 0.0.0.0:* users:(("rpc-server",pid=124,fd=3))'
            owner = 123 if own_listener else 125
            return unrelated + (
                f'\nLISTEN {next(listener_queues)} 512 127.0.0.1:9090 0.0.0.0:* users:(("llama-server",pid={owner},fd=3))'
            )
        assert command == ["ss", "-Hnt", "( sport = :9090 )"]
        return next(established)

    monkeypatch.setattr(profile.subprocess, "check_output", fake_ss)
    if expected_signal:
        exec(profile.STOP_IDLE_MODEL, {})
    else:
        with pytest.raises(SystemExit, match="queued connections|active TCP client|No TCP listener|identity changed"):
            exec(profile.STOP_IDLE_MODEL, {})
    assert sent == ([(99, signal.SIGTERM)] if expected_signal else [])


class FakeCluster:
    def __init__(self):
        self.calls = []
        self.states = {"example.app": {"stopped": False, "enabled": 0}}
        self.mem = 1000
        self.live_ticks = 77
        self.exit = 0

    def memory(self, device):
        return {"MemAvailable": self.mem}

    def run(self, device, argv, check=True):
        self.calls.append((device, argv))
        output = ""
        result = self.exit
        if argv[:2] == ["cat", "/proc/123/stat"]:
            output = process_stat(123, self.live_ticks)
            result = 0
        elif argv[:2] == ["am", "force-stop"]:
            self.states["example.app"]["stopped"] = True
            self.mem += 300
        elif argv[:2] == ["am", "start"]:
            self.states["example.app"]["stopped"] = False
            result = 0
        return SimpleNamespace(returncode=result, stdout=output, stderr="")


def test_apply_records_memory_and_restores_package_order(tmp_path, monkeypatch):
    cluster = FakeCluster()
    monkeypatch.setattr(profile.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(profile, "snapshots", lambda cluster: {})
    monkeypatch.setattr(profile, "package_state", lambda c, n, p: c.states[p].copy())
    state = {"groups": []}
    path = tmp_path / "state.json"
    original = {"example.app": {"original_user_state": cluster.states["example.app"].copy()}}
    profile.run_actions(
        cluster, "pixel", [("example.app", ["am", "force-stop", "example.app"], ["am", "start"])],
        state, path, "Android apps", original,
    )
    receipt = json.loads(path.read_text())["groups"][0]
    assert receipt["available_delta_kib"] == 300
    assert receipt["actions"][0]["android_original"] == {"stopped": False, "enabled": 0}
    assert profile.restore_profile(cluster, tmp_path) == 0
    assert cluster.states["example.app"] == {"stopped": False, "enabled": 0}


def test_failed_apply_retains_rollback_when_operation_took_effect(tmp_path, monkeypatch):
    cluster = FakeCluster()
    cluster.exit = 1
    monkeypatch.setattr(profile.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(profile, "snapshots", lambda cluster: {})
    monkeypatch.setattr(profile, "package_state", lambda c, n, p: c.states[p].copy())
    original = {"example.app": {"original_user_state": {"stopped": False, "enabled": 0}}}
    path = tmp_path / "state.json"
    profile.run_actions(
        cluster, "s21", [("example.app", ["am", "force-stop", "example.app"], ["am", "start"])],
        {"groups": []}, path, "Android apps", original,
    )
    assert json.loads(path.read_text())["groups"][0]["actions"][0]["state"] == "check-rollback"
    assert profile.restore_profile(cluster, tmp_path) == 0
    assert cluster.states["example.app"]["stopped"] is False


@pytest.mark.parametrize("ticks,should_restart", [(77, False), (78, True)])
def test_interrupted_chrome_shutdown_does_not_duplicate_original(tmp_path, monkeypatch, ticks, should_restart):
    cluster = FakeCluster()
    cluster.live_ticks = ticks
    monkeypatch.setattr(profile, "snapshots", lambda cluster: {})
    before = cluster.run

    def interrupt(device, argv, check=True):
        if argv[0] == "kill":
            raise KeyboardInterrupt
        return before(device, argv, check)

    monkeypatch.setattr(cluster, "run", interrupt)
    path = tmp_path / "state.json"
    restart = ["python3", "-c", profile.RESTART, json.dumps({"pid": 123, "start_ticks": 77})]
    with pytest.raises(KeyboardInterrupt):
        profile.run_actions(cluster, "xps", [("Chrome browser", ["kill", "-TERM", "123"], restart)],
                            {"groups": []}, path, "Desktop applications")
    assert json.loads(path.read_text())["groups"][0]["actions"][0]["state"] == "pending"
    assert profile.restore_profile(cluster, tmp_path) == 0
    assert profile.restore_profile(cluster, tmp_path) == 0
    assert cluster.calls.count(("xps", restart)) == int(should_restart)


def test_skip_android_app_without_verified_relaunch():
    class Nonlaunchable:
        def sh(self, device, script):
            return "com.example.background 100\n"

        def run(self, device, argv, check=True):
            if argv[0] == "dumpsys":
                return SimpleNamespace(stdout="User 0: installed=true stopped=false enabled=0\n")
            return SimpleNamespace(stdout="No activity found\n")

    actions, receipts = profile.android_actions(Nonlaunchable(), "pixel", ["com.example.background"])
    assert not actions
    assert "no launch activity" in receipts["com.example.background"]["skipped"]


def test_linux_inventory_can_be_passed_as_a_real_process_argument():
    assert "\x00" not in profile.FIND_PROCESSES
    result = subprocess.run(
        [sys.executable, "-c", profile.FIND_PROCESSES, "cics-fixture-process", ""],
        capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout) == []


def test_resume_preserves_original_baseline_and_completed_android_group(tmp_path, monkeypatch):
    state = {"name": "CICS-INFERENCE-MAX", "status": "applying", "groups": [
        {"device": "pixel", "group": "Android apps", "after_kib": {}, "actions": []},
    ]}
    profile.save(tmp_path / "state.json", state)
    original_journal = (tmp_path / "state.json").read_bytes()
    profile.save(tmp_path / "before.json", {"original": True})
    configured = {"name": "CICS-INFERENCE-MAX", "android_apps": {"pixel": [], "s21": []},
                  "linux_services": {"deck": [], "xps": []}}
    calls = []
    monkeypatch.setattr(profile, "android_actions", lambda c, name, apps: (calls.append(name) or [], {}))
    monkeypatch.setattr(profile, "termux_actions", lambda *args: [])
    monkeypatch.setattr(profile, "linux_apps", lambda *args: [])
    monkeypatch.setattr(profile, "linux_services", lambda *args: [])
    monkeypatch.setattr(profile, "performance", lambda *args: [])
    monkeypatch.setattr(profile, "snapshots", lambda c: {"measurement": True})
    cluster = SimpleNamespace(sh=lambda *args: "")
    profile.apply_profile(cluster, configured, tmp_path, resume=True)
    assert calls == ["s21"]
    assert json.loads((tmp_path / "before.json").read_text()) == {"original": True}
    assert (tmp_path / "state.json").read_bytes() == original_journal
    assert json.loads((tmp_path / "state-continuation.json").read_text())["status"] == "active"


def test_optional_power_utility_without_fallback_privileges_changes_nothing():
    class Unprivileged:
        def __init__(self):
            self.calls = []

        def run(self, target, argv, check=False):
            self.calls.append(argv)
            assert argv in [
                ["sh", "-c", "command -v powerprofilesctl >/dev/null && powerprofilesctl get"],
                ["sudo", "-n", "true"],
            ]
            return SimpleNamespace(returncode=1, stdout="")

    deck = Unprivileged()
    assert list(profile.performance(deck, "deck")) == []
    assert deck.calls[-1] == ["sudo", "-n", "true"]
