"""Collect, reconcile, and verify historical artifact evidence without recovery."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import sys
import uuid

from cics.attribution import codex_attribution as attribution
from cics.attribution.repository_evidence import OID, repository_key, repository_remote
from cics.ingestion import codex_normalization as normalization
from cics.ingestion.codex_preservation import (
    PreservationError, _absolute, _check_private, _decode, _directory, _manifest_bytes, _regular,
    open_verified_manifest, summarize,
)
from cics.ingestion.codex_records import derived_id

from .codex_evidence import VERSION, Locator, mapping, record_operations
from .reconciliation_rules import expand_commits, group_candidates
from .repository_probe import SCHEMA as PROBE_SCHEMA, collect


SCHEMA = "cics.codex_artifact_reconciliation.v1"
STAGES = (
    "discussed", "proposed", "requested", "authorization_declared", "authorization_scope_unresolved",
    "escalation_requested", "attempted", "created", "modified", "reported_complete", "independently_verified",
    "staged", "commit_reported", "committed", "remotely_synchronized", "supersession_reported",
    "deleted", "unresolved", "inspected", "checksum_recorded",
)
STREAMS = (
    "artifact-candidates.jsonl", "historical-observations.jsonl", "artifact-lifecycle.jsonl",
    "reconciliation-findings.jsonl", "human-review-queue.jsonl", "unresolved-ownership.jsonl",
    "source-coverage.jsonl", "carried-observations.jsonl",
)
DETERMINISTIC = set(STREAMS) | {
    "frozen-evidence.json", "source-accounting.json", "repository-summary.json", "carried-findings.json",
    "investigation-coverage.json",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise PreservationError(message)


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _artifact_input(path: Path, pins: dict) -> dict:
    report = attribution.verify(path, pins["attribution"])
    require(report["manifest_sha256"] == pins["attribution"], "Pinned attribution verification mismatch")
    with _directory(path) as directory:
        manifest = json.loads(attribution._read(directory, "attribution.json", pins["attribution"]))
        hashes = manifest["deterministic_sha256"]
        require(
            manifest["attribution_version"] == "1.0.1"
            and manifest["preservation_manifest_sha256"] == pins["preservation"]
            and manifest["normalization_catalog_sha256"] == pins["normalization"]
            and manifest["repository_evidence_sha256"] == pins["repository_evidence"]
            and hashes["attribution-ledger.jsonl"] == pins["attribution_ledger"],
            "Attribution chain pins disagree",
        )
        def read(name):
            return attribution._read(directory, name, hashes[name])
        repos = json.loads(read("repository-evidence.json"))
        ledger = defaultdict(list)
        for row in attribution._jsonl(read("attribution-ledger.jsonl")):
            if row["repository_id"]:
                ledger[row["source_record_id"]].append({
                    key: row[key] for key in ("attribution_id", "relationship", "repository_id", "status")
                })
        return {
            "report": report, "manifest": manifest, "inventory": repos, "ledger": dict(ledger),
            "carried_identity": json.loads(read("carried-identity-findings.json")),
            "carried_observations": read("carried-observations.jsonl"),
            "unregistered_projects": json.loads(read("unregistered-candidates.json")),
            "accounting": json.loads(read("source-accounting.json")),
        }


def _transport(args) -> tuple:
    pins = {
        "attribution": args.attribution_sha, "repository_evidence": args.repository_evidence_sha,
        "attribution_ledger": args.attribution_ledger_sha, "normalization": args.normalization_sha,
        "preservation": args.preservation_sha,
    }
    paths = list(map(_absolute, (args.attribution, args.normalization, args.preservation)))
    attributed = _artifact_input(paths[0], pins)
    normalized = attribution._input_bundle(paths[1], pins["normalization"], pins["preservation"])
    require(attributed["manifest"]["normalization_manifest_ids"] == {
        key: value["manifest_id"] for key, value in normalized["catalog"]["canonical_manifests"].items()
    }, "Canonical normalized manifest identities disagree")
    return pins, paths, attributed, normalized


def _discover(pins: dict, archive: Path, attributed: dict, normalized: dict) -> tuple:
    candidates = Locator(attributed["inventory"])
    operations, coverage = [], []
    events = attribution._jsonl(normalized["events"])
    snapshots = normalized["identity"]["snapshots"]
    heads = defaultdict(dict)
    counters = Counter()
    digest = hashlib.sha256()
    with open_verified_manifest(archive, pins["preservation"]) as preservation:
        catalog = summarize(preservation.manifest)
        require(catalog == normalized["catalog"]["preservation_inventory"], "Preservation accounting mismatch")
        for observed, snapshot in zip(preservation.manifest["files"], snapshots, strict=True):
            obj = observed["sha256"]
            doc = snapshot["document_id"]
            require(obj == snapshot["object_sha256"]
                    and observed["relative_path"] == snapshot["relative_path"]
                    and observed["source"] == snapshot["source"], "Snapshot source path mismatch")
            raw = preservation.read_object(obj)
            current = itertools.islice(events, observed["line_count"])
            for line, (source, event) in enumerate(zip(io.BytesIO(raw), current, strict=True), 1):
                require(event["document_id"] == doc and event["provenance"] == {
                    "object_sha256": obj, "line": line, "line_sha256": _sha(source),
                }, "Source-line evidence fails pinned verification")
                native = {} if event["disposition"] == "malformed" else _decode(source)
                require(isinstance(native, dict), "Invalid normalized envelope")
                message = normalized["messages"].get(event.get("canonical_message_id"))
                if event.get("native_type") == "session_meta":
                    git = mapping(mapping(native.get("payload")).get("git"))
                    remote = repository_remote(git.get("repository_url"))
                    revision = git.get("commit_hash")
                    if remote and isinstance(revision, str) and OID.fullmatch(revision):
                        repo = repository_key(remote)
                        current_head = heads[doc].get(repo, revision)
                        heads[doc][repo] = revision if current_head == revision else None
                rows = record_operations(event, native, message,
                                         attributed["ledger"].get(event["record_id"], []), candidates)
                for row in rows:
                    digest.update(_manifest_bytes(row))
                operations.extend(rows)
                counters["source_lines"] += 1
                counters["canonical_messages"] += message is not None
                counters["command_executions"] += event.get("native_item_type") == "CommandExecution"
                counters["lines_with_artifact_evidence"] += bool(rows)
                counters["metadata_declarations"] += event.get("native_type") == "session_meta"
                coverage.append({
                    "source_record_id": event["record_id"], "source_snapshot_document_id": doc,
                    "source": event["provenance"], "native_type": event.get("native_type"),
                    "native_subtype": event.get("native_subtype"), "native_item_type": event.get("native_item_type"),
                    "native_disposition": event["disposition"],
                    "operation_ids": [row["operation_id"] for row in rows],
                })
            counters["snapshots"] += 1
    require(next(events, None) is None
            and counters["source_lines"] == attributed["report"]["source_lines"]
            and counters["canonical_messages"] == normalized["report"]["messages"]
            and counters["snapshots"] == normalized["report"]["snapshot_count"],
            "Incomplete corpus accounting")
    return operations, coverage, dict(heads), dict(counters), digest.hexdigest()


def _read_frozen(path: Path, pin: str) -> tuple[dict, bytes]:
    with _directory(path.parent) as fd:
        raw = attribution._read(fd, path.name, pin)
    evidence = json.loads(raw)
    require(evidence["schema_id"] == PROBE_SCHEMA and _manifest_bytes(evidence) == raw,
            "Frozen probe evidence is unsupported or noncanonical")
    return evidence, raw


def _disjoint(path: Path, inputs: list[Path]) -> None:
    require(not any(path.is_relative_to(source) or source.is_relative_to(path) for source in inputs),
            "Output and authoritative input locations must be disjoint")


def _findings(directory: int, pins: dict, attributed: dict, normalized: dict,
              discovered: tuple, frozen: dict, raw_frozen: bytes, started: str) -> dict:
    operations, coverage, heads, accounting, operation_sha = discovered
    require(frozen["input_pins"] == pins and frozen["source_operations_sha256"] == operation_sha,
            "Frozen probe evidence does not bind to extracted historical observations")
    extensions = expand_commits(operations, frozen)
    all_operations = operations + extensions
    rollup = defaultdict(Counter)
    findings, reviews, stage_totals, kind_totals, covered = (Counter() for _ in range(5))
    verification = Counter()
    with ExitStack() as stack:
        output = {name: attribution._stream_writer(stack, directory, name) for name in STREAMS}
        for row in operations:
            attribution._write(output["historical-observations.jsonl"], row)
        for row in all_operations:
            attribution._write(output["artifact-lifecycle.jsonl"], row)
            stage_totals[row["observation"]["kind"]] += 1
        for row in coverage:
            attribution._write(output["source-coverage.jsonl"], row)
        for row in attribution._jsonl(attributed["carried_observations"]):
            attribution._write(output["carried-observations.jsonl"], row)
        for candidate, rows, queue in group_candidates(all_operations, frozen, heads):
            repo = candidate["artifact"]["repository_id"]
            category = repo or "unresolved_repository"
            rollup[category]["candidates"] += 1
            kind_totals[candidate["artifact"]["artifact_kind"]] += 1
            scope = candidate["investigation"]
            covered["candidates"] += 1
            covered["candidates_with_repository"] += bool(repo)
            covered["candidates_with_filesystem_observation"] += any(
                row["state"] in {"absent", "present"} for row in scope["filesystem"]
            )
            covered["candidates_with_current_tree_observation"] += any(
                row["entry"]["state"] in {"absent", "present"} for row in scope["current_git"]
            )
            covered["candidates_with_historical_tree_probe"] += bool(scope["historical_git"])
            if "independently_verified" in candidate["lifecycle_stages"]:
                verification["independently_verified_candidates"] += 1
                verified_findings = [
                    row for row in rows if row["status"] in {
                        "present_verified_content_identity", "present_verified_git_object_identity",
                    }
                ]
                source = verified_findings[0]["source_references"][0]
                candidate_id = candidate["candidate_id"]
                attribution._write(output["artifact-lifecycle.jsonl"], {
                    "operation_id": derived_id("codex_artifact_verification", [VERSION, candidate_id]),
                    "source_snapshot_document_id": source["source_snapshot_document_id"],
                    "source_record_id": source["source_record_id"],
                    "source": {key: source[key] for key in ("object_sha256", "line", "line_sha256")},
                    "artifact": candidate["artifact"],
                    "observation": {
                        "kind": "independently_verified", "basis": "frozen_local_content_or_git_identity",
                        "finding_ids": [row["finding_id"] for row in verified_findings],
                    },
                })
                stage_totals["independently_verified"] += 1
            attribution._write(output["artifact-candidates.jsonl"], candidate)
            for row in rows:
                status = row["status"]
                findings[status] += 1
                rollup[category][status] += 1
                attribution._write(output["reconciliation-findings.jsonl"], row)
                if status == "ownership_unresolved":
                    attribution._write(output["unresolved-ownership.jsonl"], row)
            for row in queue:
                reviews[row["reason"]] += 1
                attribution._write(output["human-review-queue.jsonl"], row)
        for stream in output.values():
            stream.flush()
            os.fchmod(stream.fileno(), 0o400)
            os.fsync(stream.fileno())

    identity = attributed["carried_identity"]
    coverage_report = {
        "artifact_candidates": dict(covered), "repository_scopes": len(frozen["repositories"]),
        "filesystem_targets": len(frozen["files"]),
        "filesystem_states": dict(Counter(row["state"] for row in frozen["files"].values())),
        "checkout_states": dict(Counter(row["state"] for value in frozen["repositories"].values()
                                        for row in value["checkout_sample"])),
        "commit_probe_states": dict(Counter(x["state"] for x in frozen["commit_checks"].values())),
        "policy": frozen["policy"],
    }
    accounting.update(
        source_files=accounting["snapshots"], source_records_without_extracted_evidence=(
            accounting["source_lines"] - accounting["lines_with_artifact_evidence"]
        ), historical_operations=len(operations), verified_commit_delta_operations=len(extensions),
        lifecycle_events=len(all_operations) + stage_totals["independently_verified"],
        candidate_count=covered["candidates"],
        artifact_kinds=dict(kind_totals), finding_statuses=dict(findings), review_reasons=dict(reviews),
        lifecycle_stages={key: stage_totals[key] for key in STAGES},
        independent_verification=dict(verification),
    )
    normalization._write(directory, "frozen-evidence.json", raw_frozen)
    for name, content in (
        ("source-accounting.json", accounting), ("investigation-coverage.json", coverage_report),
        ("repository-summary.json", {"repositories": {key: dict(value) for key, value in sorted(rollup.items())}}),
        ("carried-findings.json", {
            "phase_32b_identity": identity, "phase_32c_project_candidates": attributed["unregistered_projects"],
            "registry_entity_count": len(attributed["inventory"]["registry_entities"]),
            "unavailable_roots": [row for row in attributed["inventory"]["roots"] if row["status"] != "available"],
            "cross_snapshot_tool_correlation": "deferred",
        }),
    ):
        normalization._write(directory, name, _manifest_bytes(content))
    manifest = {
        "schema_id": SCHEMA, "version": VERSION, "input_pins": pins,
        "normalization_manifest_ids": attributed["manifest"]["normalization_manifest_ids"],
        "source_operations_sha256": operation_sha, "frozen_evidence_sha256": _sha(raw_frozen),
        "deterministic_sha256": attribution._checksums(directory, DETERMINISTIC),
    }
    pin = normalization._write(directory, "reconciliation.json", _manifest_bytes(manifest))
    normalization._write(directory, "execution.log", (
        f"Started UTC {started}\nAccounted source records {accounting['source_lines']}\n"
        f"Typed historical operations {len(operations)}\nReconciliation manifest SHA-256 {pin}\n"
        f"Finished UTC {datetime.now(timezone.utc).isoformat()}\n"
    ).encode("ascii"))
    normalization._write(directory, "SHA256SUMS", normalization._checksum_list(
        attribution._checksums(directory, DETERMINISTIC | {"reconciliation.json", "execution.log"})
    ))
    os.fsync(directory)
    return {"manifest_sha256": pin, "source_lines": accounting["source_lines"],
            "candidate_count": covered["candidates"], "finding_count": findings.total()}


def verify(path: str | Path, expected: str | None = None) -> dict:
    members = DETERMINISTIC | {"reconciliation.json", "execution.log"}
    with _directory(_absolute(path)) as fd:
        _check_private(fd, {0o700})
        require(set(os.listdir(fd)) == members | {"SHA256SUMS"}, "Reconciliation bundle inventory mismatch")
        hashes = attribution._checksums(fd, members)
        require(attribution._read(fd, "SHA256SUMS") == normalization._checksum_list(hashes),
                "Reconciliation checksums mismatch")
        raw = attribution._read(fd, "reconciliation.json", expected)
        manifest = json.loads(raw)
        require(manifest["schema_id"] == SCHEMA and manifest["deterministic_sha256"] == {
            key: hashes[key] for key in DETERMINISTIC
        } and manifest["frozen_evidence_sha256"] == hashes["frozen-evidence.json"],
                "Reconciliation manifest evidence bindings invalid")
        accounting = json.loads(attribution._read(fd, "source-accounting.json"))
        with ExitStack() as stack:
            def rows(name):
                return map(json.loads, stack.enter_context(_regular(fd, name)))
            events = {}
            for row in rows("historical-observations.jsonl"):
                require(row["operation_id"] not in events, "Duplicate original operation")
                events[row["operation_id"]] = (row["source_record_id"], row["source"])
            identifiers = set(events)
            lines = 0
            for row in rows("source-coverage.jsonl"):
                lines += 1
                for identifier in row["operation_ids"]:
                    require(identifier in identifiers and events[identifier] == (
                        row["source_record_id"], row["source"],
                    ), "History and source-line coverage disagree")
                    identifiers.remove(identifier)
            require(not identifiers and lines == accounting["source_lines"], "Incomplete source coverage")
            operations = {row["operation_id"] for row in rows("artifact-lifecycle.jsonl")}
            candidates = {}
            for row in rows("artifact-candidates.jsonl"):
                require(set(row["operation_ids"]) <= operations, "Candidate operation is absent")
                candidates[row["candidate_id"]] = set(row["findings_ids"])
            tally = Counter()
            for row in rows("reconciliation-findings.jsonl"):
                require(row["finding_id"] in candidates[row["candidate_id"]]
                        and set(row["operation_ids"]) <= operations, "Finding provenance is incomplete")
                tally[row["status"]] += 1
            require(dict(tally) == accounting["finding_statuses"] and len(candidates) == accounting["candidate_count"],
                    "Reconciliation finding accounting mismatch")
    return {"verified": True, "manifest_sha256": hashes["reconciliation.json"], "checksum_count": len(hashes),
            "source_lines": lines, "candidate_count": len(candidates), "finding_count": tally.total()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create, reconcile = (commands.add_parser(name) for name in ("collect", "reconcile"))
    for action in (create, reconcile):
        for argument in (
            "attribution", "attribution-sha", "repository-evidence-sha", "attribution-ledger-sha",
            "normalization", "normalization-sha", "preservation", "preservation-sha",
        ):
            action.add_argument("--" + argument, required=True)
    create.add_argument("--filesystem-root", action="append", default=[])
    create.add_argument("--output", required=True)
    reconcile.add_argument("--frozen-evidence", required=True)
    reconcile.add_argument("--frozen-evidence-sha", required=True)
    reconcile.add_argument("--output-parent", required=True)
    check = commands.add_parser("verify")
    check.add_argument("--output", required=True)
    check.add_argument("--expect-manifest")
    args = parser.parse_args(argv)
    try:
        if args.action == "verify":
            result = verify(args.output, args.expect_manifest)
        else:
            started = datetime.now(timezone.utc).isoformat()
            pins, paths, attributed, normalized = _transport(args)
            discovered = _discover(pins, paths[2], attributed, normalized)
            if args.action == "collect":
                output = _absolute(args.output)
                _disjoint(output, paths)
                data = collect(discovered[0], attributed["inventory"],
                               [str(_absolute(root)) for root in args.filesystem_root], discovered[2], pins)
                data["source_operations_sha256"] = discovered[4]
                with _directory(output.parent) as fd:
                    _check_private(fd, {0o700})
                    digest = normalization._write(fd, output.name, _manifest_bytes(data))
                    os.fsync(fd)
                result = {"frozen_evidence_sha256": digest, "file_targets": len(data["files"]),
                          "repository_scopes": len(data["repositories"]), "output": str(output)}
            else:
                frozen_path = _absolute(args.frozen_evidence)
                frozen, raw_frozen = _read_frozen(frozen_path, args.frozen_evidence_sha)
                parent = _absolute(args.output_parent)
                _disjoint(parent, paths)
                name = f"phase-32d-{uuid.uuid4().hex}"
                output = parent / name
                with _directory(parent) as fd:
                    _check_private(fd, {0o700})
                    os.mkdir(name, 0o700, dir_fd=fd)
                    os.fsync(fd)
                with _directory(output) as fd:
                    _check_private(fd, {0o700})
                    result = _findings(fd, pins, attributed, normalized, discovered, frozen, raw_frozen, started)
                result["output"] = str(output)
    except PreservationError as exc:
        print(f"{args.action}: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        print(f"{args.action}: invalid or unavailable scope, evidence, or output", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
