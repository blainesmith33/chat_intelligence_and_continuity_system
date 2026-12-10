"""Derive bounded findings from historical observations and frozen local evidence."""

from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath

from cics.ingestion.codex_records import derived_id

from .codex_evidence import VERSION, _artifact_kind


def expand_commits(operations: list[dict], frozen: dict) -> list[dict]:
    results = []
    for entry in operations:
        evidence = frozen["commit_checks"].get(entry["operation_id"], {})
        commit = evidence.get("selected")
        if not commit:
            continue
        repo = evidence["repository_id"]
        for ordinal, change in enumerate(commit["changes"]):
            old, new = change["before_path"], change["after_path"]
            path = new
            def candidate(name):
                return {
                    "candidate_id": derived_id("codex_artifact_candidate", ["repository_path", repo, name]),
                    "identity_basis": "repository_path", "repository_id": repo, "candidate_repository_ids": [repo],
                    "repository_relative_path": name, "historical_absolute_path": None,
                    "native_path": name, "repository_binding_basis": "verified_local_commit_delta",
                    "attribution_ids": entry["artifact"]["attribution_ids"], "repository_observation_ids": [],
                    "artifact_kind": _artifact_kind(name),
                }
            activated = candidate(path)
            results.append({
                "operation_id": derived_id("codex_artifact_commit_operation", [VERSION, entry["operation_id"], ordinal]),
                "source_record_id": entry["source_record_id"],
                "source_snapshot_document_id": entry["source_snapshot_document_id"],
                "source": entry["source"], "native_timestamp": entry["native_timestamp"],
                "artifact": activated, "destination_candidate": None,
                "observation": {
                    "kind": "committed", "basis": "verified_local_commit_delta",
                    "pointer": entry["observation"]["pointer"], "native_path": path,
                    "revision": commit["revision"], "commit_delta": change,
                    "commit_evidence_operation_id": entry["operation_id"],
                    "previous_candidate_id": candidate(old)["candidate_id"] if old != new else None,
                    "checkout": commit["checkout"], "parents": commit["parents"],
                    "git_oid": change["after_oid"],
                },
            })
    return results


def _claims(rows: list[dict], release: dict) -> tuple[dict, dict, dict, set]:
    sha, git, versions = {}, {}, {}
    history = set()
    repo, path = release["repository_id"], release["repository_relative_path"]
    for row in rows:
        fact = row["observation"]
        operation = row["operation_id"]
        if check := fact.get("checksum"):
            sha.setdefault(check["hex"], []).append({"operation_id": operation, **check})
        if oid := fact.get("git_oid"):
            git.setdefault(oid, []).append(operation)
        if change := fact.get("commit_delta"):
            oid = (change["before_oid"] if change["status"] == "D" else change["after_oid"])
            if oid:
                git.setdefault(oid, []).append(operation)
            for label in ("before_oid", "after_oid"):
                if change[label]:
                    versions.setdefault(change[label], set()).add(operation)
        if repo and path:
            for item in release.get("historical_git", []):
                if item["entry"]["state"] == "present" and item["entry"]["git_type"] == "blob":
                    history.add(item["entry"]["oid"])
    return sha, git, versions, history


def _candidate_scope(artifact: dict, rows: list[dict], frozen: dict, heads: dict) -> dict:
    repo, path = artifact["repository_id"], artifact["repository_relative_path"]
    historical_paths = {
        row["artifact"]["historical_absolute_path"] for row in rows if row["artifact"]["historical_absolute_path"]
    }
    checkout_report = frozen["repositories"].get(repo, {})
    files = set(historical_paths)
    current, old, local_objects = [], [], {}
    tested_revisions = {
        row["observation"].get("revision") for row in rows if row["observation"].get("revision")
    } | {
        heads.get(row["source_snapshot_document_id"], {}).get(repo) for row in rows
    }
    relevant_oids = {row["observation"]["git_oid"] for row in rows if row["observation"].get("git_oid")}
    for row in rows:
        delta = row["observation"].get("commit_delta", {})
        relevant_oids.update(delta[key] for key in ("before_oid", "after_oid") if delta.get(key))
    for item in checkout_report.get("checkout_sample", []):
        if item["state"] != "available":
            continue
        root = item["path"]
        if path:
            files.add(str(PurePosixPath(root, path)))
        head = item["head"]
        current_tree = item["trees"].get(head, {})
        if path in current_tree:
            current.append({"checkout": root, "revision": head, "entry": current_tree[path]})
        for rev, tree in item["trees"].items():
            if path in tree and rev in tested_revisions:
                old.append({"checkout": root, "revision": rev, "entry": tree[path]})
        local_ids = relevant_oids | {row["entry"]["oid"] for row in old if "oid" in row["entry"]}
        for oid in sorted(local_ids):
            if item["available_objects"].get(oid, {}).get("git_type") == "blob":
                local_objects.setdefault(oid, []).append(root)
    return {
        "repository_id": repo, "repository_relative_path": path,
        "current_checkout_observations": [
            {key: value for key, value in item.items() if key not in {"trees", "available_objects"}}
            for item in checkout_report.get("checkout_sample", [])
        ],
        "out_of_sample_checkouts": max(0, len(checkout_report.get("checkout_candidates", ()))
                                         - len(checkout_report.get("checkout_sample", ()))),
        "historical_absolute_paths": sorted(historical_paths),
        "filesystem": [frozen["files"][path] for path in sorted(files) if path in frozen["files"]],
        "current_git": current, "historical_git": old, "locally_available_blobs": local_objects,
    }


def evaluate(candidate_id: str, rows: list[dict], frozen: dict, heads: dict) -> tuple[dict, list[dict], list[dict]]:
    artifact = rows[0]["artifact"]
    evidence = _candidate_scope(artifact, rows, frozen, heads)
    sha, git, versions, history = _claims(rows, evidence)
    stages = set(row["observation"]["kind"] for row in rows)
    findings, reviews = [], []
    operation_ids = [row["operation_id"] for row in rows]
    known_blobs = set(git) | set(versions) | history
    available = known_blobs & set(evidence["locally_available_blobs"])
    def add(status, supporting=(), opposing=()):
        findings.append({
            "finding_id": derived_id("codex_artifact_finding", [VERSION, candidate_id, status]),
            "candidate_id": candidate_id, "rule_version": VERSION, "status": status,
            "operation_ids": operation_ids,
            "source_references": [
                {"operation_id": row["operation_id"], "source_snapshot_document_id": row["source_snapshot_document_id"],
                 "source_record_id": row["source_record_id"], **row["source"]} for row in rows
            ],
            "attribution_ids": sorted({aid for row in rows for aid in row["artifact"]["attribution_ids"]}),
            "repository_id": evidence["repository_id"], "supporting": list(supporting),
            "contradictory": list(opposing),
            "investigation_scope": {"candidate_id": candidate_id, "basis": "pinned_targeted_read_only_probe"},
        })
    def review(reason):
        reviews.append({
            "review_id": derived_id("codex_artifact_review", [VERSION, candidate_id, reason]),
            "candidate_id": candidate_id, "reason": reason, "operation_ids": operation_ids,
            "finding_ids": [item["finding_id"] for item in findings],
            "source_references": [
                {"source_snapshot_document_id": row["source_snapshot_document_id"],
                 "source_record_id": row["source_record_id"], **row["source"]} for row in rows
            ],
            "scope": "targeted_probe_and_pinned_source_evidence",
        })
    fingerprint = {"sha256": sha, "git_oids": {key: sorted(set(git.get(key, ())) | versions.get(key, set()))
                                             for key in sorted(known_blobs)}}
    present_bytes = [row for row in evidence["filesystem"] if row["state"] == "present"]
    equal = [row for row in present_bytes if row["sha256"] and row["sha256"] in sha]
    unequal = [row for row in present_bytes if row["sha256"] and sha and row["sha256"] not in sha]
    current_blobs = [row for row in evidence["current_git"] if row["entry"]["state"] == "present"]
    matching_git = [row for row in current_blobs if row["entry"]["oid"] in known_blobs
                    and row["entry"]["oid"] in available]
    if equal:
        add("present_verified_content_identity", [
            {"filesystem_observation_id": row["observation_id"], "checksum_evidence": sha[row["sha256"]]}
            for row in equal
        ])
    if matching_git:
        add("present_verified_git_object_identity", matching_git)
    if unequal:
        add("present_content_differs", [{"expected_sha256": sorted(sha)}],
            [{"filesystem_observation_id": row["observation_id"], "observed_sha256": row["sha256"]}
             for row in unequal])
    if (present_bytes or current_blobs) and not (equal or matching_git or unequal):
        add("present_at_observed_path_identity_unverified",
            [*({"filesystem_observation_id": row["observation_id"]} for row in present_bytes), *current_blobs])
    current_absent = bool(evidence["current_git"]) and all(
        row["entry"]["state"] == "absent" for row in evidence["current_git"]
    )
    if current_absent and available:
        add("historical_git_present_absent_current_tree", [
            {"available_blob": oid, "checkout_paths": evidence["locally_available_blobs"][oid]}
            for oid in sorted(available)
        ])
    elif (evidence["filesystem"] and all(row["state"] == "absent" for row in evidence["filesystem"])
          and (not evidence["repository_id"] or any(
              row["state"] == "available" for row in evidence["current_checkout_observations"]
          ))
          and not current_blobs and all(row["entry"]["state"] == "absent" for row in evidence["current_git"])):
        add("not_found_within_inspected_scope", [
            {"filesystem_observation_id": row["observation_id"]} for row in evidence["filesystem"]
        ])
    if evidence["repository_id"] and not any(row["state"] == "available"
                                              for row in evidence["current_checkout_observations"]):
        add("repository_unavailable", evidence["current_checkout_observations"])
    if any(row["state"] == "current_origin_differs" for row in evidence["current_checkout_observations"]):
        add("conflicting_evidence", (), [row for row in evidence["current_checkout_observations"]
                                         if row["state"] == "current_origin_differs"])
    for status, condition in (
        ("corroborated_relocation_or_rename", lambda change: change["status"] == "R100"
         and change["before_oid"] and change["before_oid"] == change["after_oid"]),
        ("corroborated_supersession", lambda change: change["status"] == "M"
         and change["before_oid"] and change["after_oid"] and change["before_oid"] != change["after_oid"]),
        ("corroborated_deletion", lambda change: change["status"] == "D"
         and change["before_oid"] and not change["after_oid"]),
    ):
        witnesses = [{"operation_id": row["operation_id"], "revision": row["observation"]["revision"],
                      "delta": row["observation"]["commit_delta"]}
                     for row in rows if "commit_delta" in row["observation"] and condition(row["observation"]["commit_delta"])]
        if witnesses:
            add(status, witnesses)
    created = "created" in stages or any(row["observation"].get("commit_delta", {}).get("status") == "A"
                                         for row in rows)
    missing_request = not created and any(
        row["observation"]["kind"] in {"requested", "proposed", "authorization_declared"}
        and row["observation"].get("text_action") in {None, "create"}
        for row in rows
    )
    reported_unverified = "reported_complete" in stages and not (equal or matching_git)
    if missing_request:
        add("intent_without_observed_creation")
    if reported_unverified:
        reported_actions = {
            row["observation"].get("text_action") for row in rows
            if row["observation"]["kind"] == "reported_complete"
        }
        if "create" in reported_actions:
            add("reported_creation_without_independent_verification")
        if reported_actions - {"create"}:
            add("reported_completion_without_independent_verification")
    substantial = bool(findings)
    add("ownership_unresolved", [{"scope": "project", "repository_id": evidence["repository_id"]}])
    if not substantial:
        add("insufficient_evidence")
    states = {finding["status"] for finding in findings}
    if missing_request and "requested" in stages:
        review("requested_without_observed_creation")
    if reported_unverified:
        review("reported_completion_requires_verification")
    if {"not_found_within_inspected_scope", "historical_git_present_absent_current_tree"} & states:
        review("absent_in_inspected_scope")
    if unequal:
        review("content_identity_differs")
    if not evidence["repository_id"] or "repository_unavailable" in states:
        review("repository_or_project_ownership_unresolved")
    if "conflicting_evidence" in states or any(len(row["artifact"]["candidate_repository_ids"]) > 1 for row in rows):
        review("conflicting_or_ambiguous_scope")
    if available and (current_absent or not matching_git):
        review("potential_existing_git_content_recovery")
    if {"authorization_declared", "authorization_scope_unresolved", "escalation_requested"} & stages:
        review("authorization_scope_requires_review")
    if any(row["observation"]["basis"] == "bounded_text_pattern" for row in rows):
        review("semantic_interpretation_required")
    if (missing_request or reported_unverified) and not (available or sha or present_bytes or current_blobs):
        review("potential_reconstruction_review")
    lifecycle = sorted(stages | ({"independently_verified"} if equal or matching_git else set()))
    return {
        "candidate_id": candidate_id, "artifact": artifact,
        "operation_ids": operation_ids, "source_snapshots": sorted({r["source_snapshot_document_id"] for r in rows}),
        "history": fingerprint, "investigation": evidence, "lifecycle_stages": lifecycle,
        "findings": sorted(states), "findings_ids": [item["finding_id"] for item in findings],
        "unresolved_questions": [item["reason"] for item in reviews],
    }, findings, reviews


def group_candidates(operations: list[dict], frozen: dict, heads: dict):
    partition = defaultdict(list)
    for row in operations:
        partition[row["artifact"]["candidate_id"]].append(row)
    for candidate_id in sorted(partition):
        yield evaluate(candidate_id, partition[candidate_id], frozen, heads)
