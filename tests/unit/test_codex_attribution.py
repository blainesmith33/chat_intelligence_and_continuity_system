from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from cics.attribution import codex_attribution as attribution
from cics.attribution import repository_evidence as repos
from cics.attribution.codex_rules import EvidenceIndex, SnapshotRules
from cics.ingestion import codex_normalization as normalization
from cics.ingestion import codex_preservation as preservation


A = "github.com/owner/project-a"
B = "github.com/owner/project-b"


def checkout(path, origin=A, *, title=None, kind="current_checkout", head=None):
    return repos._observation(
        kind, path, remotes=[{"name": "origin", "identity": origin, "configuration": "network"}],
        head=head, branch="main", documents=(
            [{"path": path + "/README.md", "sha256": "1" * 64, "heading": title}] if title else []
        ), source={"locator": path + "/.git"},
    )


def entity(repo=A, code="ent_project_a", alias="Legacy Project Alpha"):
    return {
        "entity": {
            "schema_id": "cics.entity.v1", "schema_version": 1, "entity_id": code,
            "entity_type": "formal_project", "canonical_name": "Governed Project Alpha",
            "authority_level": "authoritative", "status": "active",
            "evidence_refs": [{"ref_type": "repository", "ref": "https://" + repo, "role": "governed binding"}],
            "aliases": [alias],
        },
        "sources": [{"registry_sha256": "1" * 64, "line": 1}],
    }


def inventory(*observations, entities=()):
    return {
        "schema_id": repos.SCHEMA, "discovery_policy": {},
        "roots": [{"path": "/work/repositories", "status": "available"}],
        "historical_sources": [], "registry_sources": [], "context_documents": [],
        "repository_observations": list(observations), "registry_entities": list(entities),
    }


def event(rules, typ, payload, *, line=1, text=None, role="user"):
    native = {"type": typ, "payload": payload}
    normalized = {
        "native_type": typ, "native_subtype": payload.get("type"), "document_id": "snapshot",
        "record_id": f"record-{line}",
        "provenance": {"object_sha256": "0" * 64, "line": line, "line_sha256": "1" * 64},
    }
    message = {"role": role, "content": text} if text is not None else None
    return rules.attribute(normalized, native, message)


def test_exact_native_remote_matches_only_repository_without_registry():
    index = EvidenceIndex(inventory(checkout("/work/repositories/project-a", head="a" * 40)))
    rows = event(SnapshotRules(index), "session_meta", {
        "cwd": "/work/repositories/project-a",
        "git": {"repository_url": "git@GitHub.com:Owner/Project-A.git", "commit_hash": "a" * 40},
    })
    row, = rows
    assert row["status"] == "corroborated"
    assert row["repository_id"] == repos.repository_key(A)
    assert row["project"]["status"] == "unregistered_project_candidate"
    assert row["project"]["entity_ids"] == []
    assert {entry["match_basis"] for entry in row["supporting_evidence"]} == {
        "exact_network_origin", "exact_repository_path", "matching_observed_revision",
    }
    assert all(entry["signal"]["source"]["line"] == 1 for entry in row["supporting_evidence"])
    assert repos.repository_remote("https://test:credential@github.com/OWNER/PROJECT-A.git?token=x") == A
    assert repos.repository_remote("file:///work/repositories/project-a") is None


def test_working_directory_is_provisional_and_inheritance_remains_context_only():
    rules = SnapshotRules(EvidenceIndex(inventory(checkout("/work/repositories/project-a"), entities=[entity()])))
    row, = event(rules, "session_meta", {"cwd": "/work/repositories/project-a"})
    assert row["status"] == row["project"]["status"] == "provisional"
    assert row["project"]["entity_ids"] == ["ent_project_a"]
    carried, = event(rules, "response_item", {"type": "message"}, line=2, text="Keep going")
    assert carried["relationship"] == "prior_working_context"
    assert carried["source"]["line"] == 2
    assert carried["supporting_evidence"][0]["signal"]["source"]["line"] == 1


def test_relocation_groups_exact_origins_and_keeps_historical_observation_kind():
    frozen = inventory(checkout("/work/repositories/project-a"),
                       checkout("/old/repositories/project-alpha", kind="historical_inventory"))
    rules = SnapshotRules(EvidenceIndex(frozen))
    row, = event(rules, "session_meta", {"cwd": "/old/repositories/project-alpha/src",
                                         "git": {"repository_url": "https://" + A}})
    assert row["repository_id"] == repos.repository_key(A)
    assert row["repository_availability"] == "current_checkout_observed"
    path, = [e for e in row["supporting_evidence"] if e["signal"]["kind"] == "declared_cwd"]
    assert path["match_basis"] == "containing_repository_path"
    assert path["repository_observation_ids"] == [frozen["repository_observations"][1]["evidence_id"]]


def test_conflicting_environment_keeps_both_candidates_and_opposing_evidence():
    rules = SnapshotRules(EvidenceIndex(inventory(checkout("/work/repositories/project-b", B),
                                                  checkout("/work/repositories/project-a"))))
    rows = event(rules, "session_meta", {"cwd": "/work/repositories/project-a",
                                         "git": {"repository_url": "https://" + B}})
    assert {r["repository_id"] for r in rows} == {repos.repository_key(A), repos.repository_key(B)}
    assert all(r["status"] == "conflicting" and r["contradictory_evidence"] for r in rows)


def test_nested_activity_and_context_change_do_not_assign_an_exclusive_project():
    index = EvidenceIndex(inventory(checkout("/work/repositories/project-a"),
                                    checkout("/work/repositories/project-a/nested", B)))
    rules = SnapshotRules(index)
    event(rules, "session_meta", {"cwd": "/work/repositories/project-a"})
    change = {"type": "patch_apply_end", "changes": {
        "/work/repositories/project-a/main.py": {},
        "/work/repositories/project-a/nested/other.py": {},
    }}
    rows = event(rules, "event_msg", change, line=2)
    assert {r["repository_id"] for r in rows if r["relationship"] == "development_activity"} == {
        repos.repository_key(A), repos.repository_key(B),
    }
    new, = event(rules, "turn_context", {"cwd": "/work/repositories/project-a/nested"}, line=3)
    assert new["repository_id"] == repos.repository_key(B)
    after, = event(rules, "response_item", {"type": "message"}, line=4, text="Continue")
    assert after["repository_id"] == repos.repository_key(B)
    assert after["supporting_evidence"][0]["signal"]["source"]["line"] == 3


def test_registered_and_ambiguous_aliases_remain_references():
    frozen = inventory(checkout("/work/repositories/project-a", title="Shared Display Name"),
                       checkout("/work/repositories/project-b", B, title="Shared Display Name"),
                       entities=[entity()])
    rules = SnapshotRules(EvidenceIndex(frozen))
    rows = event(rules, "response_item", {"type": "message"},
                 text="Discuss Shared Display Name and Legacy Project Alpha.")
    assert all(row["relationship"] == "project_reference" for row in rows)
    assert {row["repository_id"] for row in rows if row["status"] == "ambiguous"} == {
        repos.repository_key(A), repos.repository_key(B),
    }
    alias, = [row for row in rows if row["project"]["entity_ids"] == ["ent_project_a"] and row["repository_id"] is None]
    assert alias["project"]["status"] == "provisional"
    without = event(rules, "response_item", {"type": "message"},
                    text="Read https://docs.example.net/guide/chapter")
    assert without[0]["status"] == "insufficient_evidence"


def test_unavailable_and_unregistered_candidates_keep_immutable_hints():
    rules = SnapshotRules(EvidenceIndex(inventory(checkout(
        "/old/repositories/project-a", kind="historical_inventory",
    ))))
    row, = event(rules, "session_meta", {"cwd": "/old/repositories/project-a",
                                         "git": {"repository_url": "https://" + A}})
    assert row["repository_availability"] == "historical_inventory_only"
    row, = event(rules, "turn_context", {"cwd": "/work/repositories/project-not-imported/src"}, line=2)
    assert row["status"] == "unregistered_project_candidate"
    assert row["repository_id"] is None and row["project"]["hint"] == ("path", "/work/repositories/project-not-imported")
    unknown, = event(rules, "session_meta", {"git": {"repository_url": "https://github.com/owner/unknown"}}, line=3)
    assert unknown["repository_availability"] == "current_availability_unknown"
    assert unknown["project"]["status"] == "unregistered_project_candidate"


def test_missing_metadata_and_unattributed_execution_are_explicit():
    rules = SnapshotRules(EvidenceIndex(inventory()))
    no_evidence, = event(rules, "response_item", {"type": "message"}, text="Hello")
    assert no_evidence["status"] == "insufficient_evidence"
    row, = event(rules, "event_msg", {"type": "item_completed", "item": {
        "type": "CommandExecution", "cwd": "/tmp/work", "command": "ls",
    }}, line=2)
    assert row["status"] == "unattributed_activity" and row["relationship"] == "infrastructure_activity"
    absent, = event(rules, "event_msg", {"type": "item_completed", "item": {
        "type": "CommandExecution", "cwd": "file://remote.example/tmp/work", "command": ["ls"],
    }}, line=3)
    assert absent["status"] == "unattributed_activity"
    assert absent["observations"][0]["kind"] == "execution_location_unresolved"


def test_file_uri_workdir_and_wrapped_git_origin_observation_are_read_as_data():
    checkout_a = checkout("/work/repositories/project a")
    rules = SnapshotRules(EvidenceIndex(inventory(checkout_a)))
    row, = event(rules, "event_msg", {"type": "item_completed", "item": {
        "type": "CommandExecution", "cwd": "file:///work/repositories/project%20a",
        "command": ["/usr/bin/bash", "-lc", "git remote get-url origin"],
        "stdout": "https://" + A + "\n", "exit_code": 0,
    }})
    assert row["relationship"] == "repository_inspection"
    assert row["status"] == "corroborated"
    assert row["repository_id"] == repos.repository_key(A)
    assert {entry["signal"]["kind"] for entry in row["supporting_evidence"]} == {
        "execution_cwd", "observed_git_remote",
    }


def test_registry_expansion_changes_decision_and_retains_reassessment_key():
    checkout_a = checkout("/work/repositories/project-a")
    payload = {"git": {"repository_url": "https://" + A}}
    before, = event(SnapshotRules(EvidenceIndex(inventory(checkout_a))), "session_meta", payload)
    after, = event(SnapshotRules(EvidenceIndex(inventory(checkout_a, entities=[entity()]))), "session_meta", payload)
    repeat, = event(SnapshotRules(EvidenceIndex(inventory(checkout_a, entities=[entity()]))), "session_meta", payload)
    assert before["project"]["status"] == "unregistered_project_candidate"
    assert after["project"]["status"] == "corroborated"
    assert before["relationship_key"] == after["relationship_key"]
    assert before["attribution_id"] != after["attribution_id"]
    assert after["attribution_id"] == repeat["attribution_id"]


def test_read_only_inventory_retains_unavailable_roots_and_nested_git_markers(tmp_path, monkeypatch):
    root = tmp_path / "repositories"
    for path in (root / "outer", root / "outer" / "native"):
        (path / ".git").mkdir(parents=True)
    def mock_git(path, *args):
        output = str(path).encode() + b"\n" if "--show-toplevel" in args else b""
        return subprocess.CompletedProcess(args, 0, output, b"")
    monkeypatch.setattr(repos, "_git", mock_git)
    frozen = repos.inventory([root, tmp_path / "unmounted"])
    assert {r["path"] for r in frozen["repository_observations"]} == {
        str(root / "outer"), str(root / "outer" / "native"),
    }
    assert [r["status"] for r in frozen["roots"]] == ["available", "unavailable"]


def _write_event(typ, **payload):
    return json.dumps({"type": typ, "payload": payload}).encode() + b"\n"


@pytest.fixture
def run_parameters(tmp_path):
    home = tmp_path / "codex"
    archive = tmp_path / "preservation"
    normalized = tmp_path / "normalization"
    output = tmp_path / "attribution"
    (home / "archived_sessions").mkdir(parents=True)
    (home / "sessions").mkdir()
    normalized.mkdir(mode=0o700)
    output.mkdir(mode=0o700)
    (home / "sessions" / "a.jsonl").write_bytes(
        _write_event("session_meta", id="first", session_id="old", parent_thread_id="old",
                     cwd="/work/repositories/project-a", git={"repository_url": "https://" + A})
        + _write_event("session_meta", id="other", session_id="other", forked_from_id="first")
        + _write_event("response_item", type="function_call_output", call_id="missing")
        + _write_event("response_item", type="function_call", call_id="another", name="exec_command",
                       arguments='{"sandbox_permissions":"require_escalated","workdir":"/work/repositories/project-a"}')
    )
    pin, _ = preservation.capture(home, archive)
    bundle = normalization.normalize(archive, pin, normalized)
    evidence = tmp_path / "repository-evidence.json"
    data = preservation._manifest_bytes(inventory(checkout("/work/repositories/project-a")))
    evidence.write_bytes(data)
    evidence.chmod(0o400)
    home.rename(home.with_name("unavailable"))
    return {"normalization": bundle["output"], "normalization_sha": bundle["catalog_sha256"],
            "preservation": archive, "preservation_sha": pin, "evidence": evidence,
            "evidence_sha": hashlib.sha256(data).hexdigest(), "output_parent": output}


def test_complete_bundle_replay_and_unresolved_findings(run_parameters):
    one, two = (attribution.run(**run_parameters) for _ in range(2))
    first, second = Path(one["output"]), Path(two["output"])
    assert one["manifest_sha256"] == two["manifest_sha256"]
    assert attribution.verify(first, one["manifest_sha256"]) == attribution.verify(second)
    for name in attribution.DETERMINISTIC_FILES | {"attribution.json"}:
        assert (first / name).read_bytes() == (second / name).read_bytes()
    accounting = json.loads((first / "source-accounting.json").read_bytes())
    assert accounting["verified_source_lines"] == accounting["coverage"]["accounted_source_lines"] == 4
    assert accounting["project_attribution_statuses"]["corroborated"] == 0
    carry = json.loads((first / "carried-identity-findings.json").read_bytes())
    assert carry["unresolved_counts"] == {"id_session_id_disagreement": 1, "multiple_metadata_records": 1}
    assert all(r["status"] == "unresolved" for r in carry["declared_relationships"])
    assert carry["carried_observation_counts"] == {"explicit_escalation_request": 1, "unmatched_tool_observation": 1}
    ledger = [json.loads(row) for row in (first / "attribution-ledger.jsonl").read_bytes().splitlines()]
    assert all(row["source"]["object_sha256"] and row["source_record_id"] for row in ledger)
    assert Counter(r["source"]["line"] for r in ledger).keys() == {1, 2, 3, 4}


@pytest.mark.parametrize("pin", ["normalization_sha", "preservation_sha", "evidence_sha"])
def test_bad_pins_fail_closed_before_output(run_parameters, pin):
    run_parameters[pin] = "0" * 64
    with pytest.raises((preservation.PreservationError, FileNotFoundError)):
        attribution.run(**run_parameters)
    assert list(run_parameters["output_parent"].iterdir()) == []


def test_corrupt_referenced_output_is_rejected(run_parameters):
    bundle = Path(run_parameters["normalization"])
    target = bundle / "messages_manifest.jsonl"
    target.chmod(0o600)
    target.write_bytes(b"{}\n")
    target.chmod(0o400)
    with pytest.raises(preservation.PreservationError, match="checksum"):
        attribution.run(**run_parameters)
    assert list(run_parameters["output_parent"].iterdir()) == []
