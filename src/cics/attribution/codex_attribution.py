"""Run deterministic project attribution against verified historical Codex evidence."""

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

from cics.ingestion import codex_normalization
from cics.ingestion.codex_preservation import (
    DIGEST, PreservationError, _absolute, _check_private, _decode, _directory, _manifest_bytes,
    _regular, open_verified_manifest, summarize,
)
from cics.ingestion.codex_records import derived_id

from .codex_rules import EvidenceIndex, SnapshotRules, STATUSES, VERSION
from .repository_evidence import SCHEMA as EVIDENCE_SCHEMA
from .repository_evidence import inventory


SCHEMA = "cics.codex_project_attribution.v1"
PARSER_VERSION = "1.0.1"
STREAMS = (
    "attribution-ledger.jsonl", "record-summary.jsonl", "session-summary.jsonl",
    "review-findings.jsonl", "carried-observations.jsonl",
)
DETERMINISTIC_FILES = set(STREAMS) | {
    "repository-evidence.json", "unregistered-candidates.json", "source-accounting.json",
    "carried-identity-findings.json",
}
ORDER = (
    "conflicting", "ambiguous", "corroborated", "provisional", "unregistered_project_candidate",
    "unattributed_activity", "insufficient_evidence",
)
ACTIVITY = {
    "development_activity", "primary_development_activity", "secondary_development_activity",
    "observed_execution_environment", "repository_inspection", "dependency_interaction",
    "cross_project_integration", "requested_activity",
}
OBSERVED_ACTIVITY = ACTIVITY - {
    "primary_development_activity", "secondary_development_activity", "requested_activity",
}


def _require(check: bool, message: str) -> None:
    if not check:
        raise PreservationError(message)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read(directory: int, filename: str, expected: str | None = None) -> bytes:
    with _regular(directory, filename) as stream:
        _check_private(stream.fileno(), {0o400})
        raw = stream.read()
    if expected is not None:
        _require(_sha(raw) == expected, "Pinned attribution input checksum mismatch")
    return raw


def _jsonl(raw: bytes):
    return map(json.loads, io.BytesIO(raw))


def _canonical_sha(path: Path) -> tuple[str, bytes]:
    with _directory(path.parent) as fd:
        raw = _read(fd, path.name)
    return _sha(raw), raw


def _input_bundle(path: Path, pinned: str, preservation_sha: str) -> dict:
    _require(bool(DIGEST.fullmatch(pinned)), "Invalid pinned normalization catalog SHA-256")
    with _directory(path) as directory:
        _check_private(directory, {0o700})
        catalog = json.loads(_read(directory, "normalization.json", pinned))
        _require(catalog["parser_version"] == PARSER_VERSION
                 and catalog["preservation_manifest_sha256"] == preservation_sha,
                 "Normalization version or preservation binding mismatch")
        report = codex_normalization.verify(path)
        _require(report["catalog_sha256"] == pinned, "Normalization catalog changed during verification")
        files = {
            name: _read(directory, name, catalog["deterministic_sha256"][name])
            for name in ("documents_manifest.jsonl", "messages_manifest.jsonl", "source-events.jsonl",
                         "identity-reconciliation.json", "record-accounting.json")
        }
    return {
        "catalog": catalog, "report": report,
        "documents": {row["document_id"]: row for row in _jsonl(files["documents_manifest.jsonl"])},
        "messages": {row["message_id"]: row for row in _jsonl(files["messages_manifest.jsonl"])},
        "events": files["source-events.jsonl"],
        "identity": json.loads(files["identity-reconciliation.json"]),
        "accounting": json.loads(files["record-accounting.json"]),
    }


def _stream_writer(stack: ExitStack, directory: int, name: str):
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
    return stack.enter_context(os.fdopen(fd, "wb"))


def _write(stream, record: dict) -> None:
    stream.write(_manifest_bytes(record))


def _checksums(directory: int, files: set) -> dict:
    result = {}
    for name in sorted(files):
        with _regular(directory, name) as stream:
            _check_private(stream.fileno(), {0o400})
            result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def _count_statuses(rows: list, selector) -> dict:
    return dict(Counter(selector(row) for row in rows))


def _dominant(values: set | dict) -> str:
    return next((status for status in ORDER if status in values), "insufficient_evidence")


def _record_summary(event: dict, rows: list) -> dict:
    statuses = _count_statuses(rows, lambda row: row["status"])
    project_statuses = _count_statuses(rows, lambda row: row["project"]["status"])
    targets = sorted({row["repository_id"] for row in rows if row["repository_id"]})
    direct = sorted({row["repository_id"] for row in rows
                     if row["repository_id"] and row["relationship"] in ACTIVITY})
    observed = sorted({row["repository_id"] for row in rows
                       if row["repository_id"] and row["relationship"] in OBSERVED_ACTIVITY})
    return {
        "source_snapshot_document_id": event["document_id"],
        "source_record_id": event["record_id"], "source": event["provenance"],
        "attribution_ids": [row["attribution_id"] for row in rows],
        "status": _dominant(statuses), "statuses": statuses,
        "project_status": _dominant(project_statuses), "project_statuses": project_statuses,
        "repository_ids": targets, "activity_repository_candidates": direct,
        "observed_activity_repository_candidates": observed,
        "project_entity_ids": sorted({key for row in rows for key in row["project"]["entity_ids"]}),
        "unregistered_project_candidate_ids": sorted({
            row["project"]["candidate_id"] for row in rows if row["project"]["candidate_id"]
        }),
    }


def _carried_event(event: dict) -> list:
    categories = []
    if event.get("call_relationship", {}).get("status") == "unmatched":
        categories.append("unmatched_tool_observation")
    if event.get("approval", {}).get("evidence") == "escalation_requested":
        categories.append("explicit_escalation_request")
    return [{
        "finding": category, "source": event["provenance"], "source_record_id": event["record_id"],
        "source_snapshot_document_id": event["document_id"],
        "referenced_evidence": (event["call_relationship"] if category == "unmatched_tool_observation"
                                else event["approval"]),
    } for category in categories]


def _attributes(
    directory: int, bundle: dict, archive, inventory_data: dict, inventory_raw: bytes,
    pinned: str, preservation_sha: str, started: str,
) -> dict:
    index = EvidenceIndex(inventory_data)
    trusted = archive.manifest
    observed_inventory = summarize(trusted)
    _require(bundle["catalog"]["preservation_inventory"] == observed_inventory,
             "Preservation inventory disagrees with the normalized catalog")
    events = _jsonl(bundle["events"])
    snapshots = bundle["identity"]["snapshots"]
    ordinary = bundle["accounting"]
    totals, record_status, project_record_status, attribution_status, project_status = (Counter() for _ in range(5))
    session_status, project_session_status, relationship_counts, carried_counts = (Counter() for _ in range(4))
    candidate_counts = Counter()
    candidate_examples = {}

    with ExitStack() as stack:
        writers = {name: _stream_writer(stack, directory, name) for name in STREAMS}
        for observation, snapshot in zip(trusted["files"], snapshots, strict=True):
            doc = bundle["documents"][snapshot["document_id"]]
            digest = observation["sha256"]
            _require(digest == snapshot["object_sha256"] == doc["source_locator"]["value"]
                     and observation["relative_path"] == snapshot["relative_path"]
                     and observation["source"] == snapshot["source"]
                     and observation["line_count"] == snapshot["source_lines"],
                     "Snapshot provenance differs from pinned preservation")
            raw = archive.read_object(digest)
            rules = SnapshotRules(index)
            session_records, session_projects = Counter(), Counter()
            repo_candidates, direct_candidates, execution_candidates, governed, unregistered = (
                set() for _ in range(5)
            )
            context_boundaries = {}
            summary_meta = []
            limited_events = itertools.islice(events, observation["line_count"])
            for line, (data, event) in enumerate(zip(io.BytesIO(raw), limited_events, strict=True), 1):
                _require(event["document_id"] == doc["document_id"] and event["provenance"] == {
                    "object_sha256": digest, "line": line, "line_sha256": _sha(data),
                }, "Normalized source line fails preserved-byte verification")
                if event["disposition"] == "malformed":
                    native = {}
                else:
                    native = _decode(data)
                    _require(isinstance(native, dict), "Normalized source envelope is invalid")
                message = bundle["messages"].get(event.get("canonical_message_id"))
                if message:
                    totals["messages"] += 1
                if event.get("native_type") == "session_meta":
                    summary_meta.append({"record_id": event["record_id"], "source": event["provenance"]})
                    totals["metadata_declarations"] += 1
                rows = rules.attribute(event, native, message)
                summary = _record_summary(event, rows)
                for entry in rows:
                    _write(writers["attribution-ledger.jsonl"], entry)
                    project = entry["project"]
                    attribution_status[entry["status"]] += 1
                    project_status[project["status"]] += 1
                    relationship_counts[entry["relationship"]] += 1
                    totals["attributions"] += 1
                    if entry["relationship"] in {"working_context", "workspace_context"}:
                        for signal in entry["observations"]:
                            if signal["kind"] in {"declared_cwd", "workspace_root"}:
                                context_boundaries.setdefault(signal["value"], signal)
                    if candidate := project["candidate_id"]:
                        candidate_counts[candidate] += 1
                        candidate_examples.setdefault(candidate, {
                            "candidate_id": candidate, "repository_id": entry["repository_id"],
                            "hint": project["hint"], "first_evidence": entry["source"],
                            "first_attribution_id": entry["attribution_id"],
                        })
                    if (entry["status"] in {"ambiguous", "conflicting", "unattributed_activity"}
                            or project["status"] in {"ambiguous", "conflicting"}):
                        _write(writers["review-findings.jsonl"], {
                            "attribution_id": entry["attribution_id"], "scope": "record",
                            "status": entry["status"], "project_status": project["status"],
                            "source": entry["source"], "source_snapshot_document_id": doc["document_id"],
                            "repository_id": entry["repository_id"], "relationship": entry["relationship"],
                        })
                _write(writers["record-summary.jsonl"], summary)
                for carried in _carried_event(event):
                    _write(writers["carried-observations.jsonl"], carried)
                    carried_counts[carried["finding"]] += 1
                session_records[summary["status"]] += 1
                session_projects[summary["project_status"]] += 1
                repo_candidates.update(summary["repository_ids"])
                direct_candidates.update(summary["activity_repository_candidates"])
                execution_candidates.update(summary["observed_activity_repository_candidates"])
                governed.update(summary["project_entity_ids"])
                unregistered.update(summary["unregistered_project_candidate_ids"])
                totals["accounted_source_lines"] += 1
                totals["records_with_repository_candidate"] += bool(summary["repository_ids"])
                totals["records_with_activity_repository_candidate"] += bool(summary["activity_repository_candidates"])
                totals["records_with_observed_activity_repository_candidate"] += bool(
                    summary["observed_activity_repository_candidates"])
                totals["records_with_governed_project_candidate"] += bool(summary["project_entity_ids"])
                totals["records_with_multiple_activity_repository_candidates"] += (
                    len(summary["activity_repository_candidates"]) > 1
                )
            status, proj_status = _dominant(session_records), _dominant(session_projects)
            session_status[status] += 1
            project_session_status[proj_status] += 1
            totals["snapshots"] += 1
            totals["snapshots_with_repository_candidate"] += bool(repo_candidates)
            totals["snapshots_with_activity_repository_candidate"] += bool(direct_candidates)
            totals["snapshots_with_observed_activity_repository_candidate"] += bool(execution_candidates)
            totals["snapshots_with_governed_project_candidate"] += bool(governed)
            totals["snapshots_with_multiple_repositories"] += len(repo_candidates) > 1
            totals["snapshots_with_multiple_activity_repository_candidates"] += len(direct_candidates) > 1
            totals["snapshots_with_multiple_observed_activity_repository_candidates"] += len(execution_candidates) > 1
            context = list(context_boundaries.values())
            totals["snapshots_with_multiple_declared_environment_paths"] += len(context) > 1
            _write(writers["session-summary.jsonl"], {
                "source_snapshot_document_id": doc["document_id"],
                "snapshot_id": snapshot["snapshot_id"], "object_sha256": digest,
                "identity_status": snapshot["identity_status"], "identity_disagreements": snapshot["unresolved"],
                "metadata_references": summary_meta, "source_line_count": sum(session_records.values()),
                "record_statuses": dict(session_records), "project_record_statuses": dict(session_projects),
                "coverage_status": status, "project_coverage_status": proj_status,
                "repository_candidates": sorted(repo_candidates), "activity_repository_candidates": sorted(direct_candidates),
                "observed_activity_repository_candidates": sorted(execution_candidates),
                "project_entity_ids": sorted(governed), "unregistered_project_candidate_ids": sorted(unregistered),
                "observed_environment_paths": context, "primary_project_entity_id": None,
                "scope": "snapshot_rollup",
            })
            record_status.update(session_records)
            project_record_status.update(session_projects)
        _require(next(events, None) is None
                 and totals["accounted_source_lines"] == ordinary["input_line_count"]
                 and totals["messages"] == bundle["report"]["messages"]
                 and totals["snapshots"] == len(bundle["documents"])
                 and totals["metadata_declarations"] == sum(
                     len(row["session_metadata"]) for row in trusted["files"]
                 ), "Attribution source accounting mismatch")
        _require(carried_counts["unmatched_tool_observation"] == ordinary["call_relationships"].get("unmatched", 0)
                 and carried_counts["explicit_escalation_request"]
                 == ordinary["approval_evidence"].get("escalation_requested", 0),
                 "Carried Phase 32B observations do not reconcile")
        for stream in writers.values():
            stream.flush()
            os.fchmod(stream.fileno(), 0o400)
            os.fsync(stream.fileno())

    def status_totals(counts: Counter) -> dict:
        return {status: counts[status] for status in STATUSES}

    identity = bundle["identity"]
    carried = {
        "schema_id": "cics.codex_carried_identity_findings.v1",
        "normalization_identity_sha256": bundle["catalog"]["deterministic_sha256"]["identity-reconciliation.json"],
        "unresolved_snapshots": [row for row in snapshots if row["unresolved"]],
        "unresolved_counts": identity["unresolved_counts"],
        "declared_relationships": identity["declared_relationships"],
        "repeated_declared_aliases": identity["repeated_declared_aliases"],
        "carried_observation_counts": dict(carried_counts),
    }
    accounting = {
        "schema_id": "cics.codex_attribution_accounting.v1",
        "source_files": len(trusted["files"]), "source_bytes": sum(row["byte_length"] for row in trusted["files"]),
        "primary_ids_in_preservation_inventory": observed_inventory["distinct_primary_session_ids"],
        "verified_source_lines": ordinary["input_line_count"],
        "coverage": {"accounted_source_lines": 0, "attributions": 0, "snapshots": 0, **totals},
        "record_statuses": status_totals(record_status), "project_record_statuses": status_totals(project_record_status),
        "snapshot_statuses": status_totals(session_status), "project_snapshot_statuses": status_totals(project_session_status),
        "attribution_statuses": status_totals(attribution_status), "project_attribution_statuses": status_totals(project_status),
        "relationships": dict(relationship_counts), "unregistered_project_candidates": len(candidate_counts),
    }
    codex_normalization._write(directory, "repository-evidence.json", inventory_raw)
    for name, data in (
        ("source-accounting.json", accounting), ("carried-identity-findings.json", carried),
        ("unregistered-candidates.json", {
            "schema_id": "cics.codex_unregistered_project_candidates.v1",
            "candidates": [{**candidate_examples[key], "attribution_count": candidate_counts[key]}
                           for key in sorted(candidate_counts)],
        }),
    ):
        codex_normalization._write(directory, name, _manifest_bytes(data))
    manifest = {
        "schema_id": SCHEMA, "attribution_version": VERSION,
        "normalization_catalog_sha256": pinned, "normalization_adapter_version": PARSER_VERSION,
        "normalization_manifest_ids": {
            key: value["manifest_id"] for key, value in bundle["catalog"]["canonical_manifests"].items()
        },
        "preservation_manifest_sha256": preservation_sha, "repository_evidence_sha256": _sha(inventory_raw),
        "deterministic_sha256": _checksums(directory, DETERMINISTIC_FILES),
    }
    digest = codex_normalization._write(directory, "attribution.json", _manifest_bytes(manifest))
    codex_normalization._write(directory, "execution.log", (
        f"Started UTC {started}\nNormalization catalog SHA-256 {pinned}\n"
        f"Verified and accounted source lines {totals['accounted_source_lines']}\n"
        f"Attribution manifest SHA-256 {digest}\nFinished UTC {datetime.now(timezone.utc).isoformat()}\n"
    ).encode("ascii"))
    codex_normalization._write(
        directory, "SHA256SUMS",
        codex_normalization._checksum_list(_checksums(directory, DETERMINISTIC_FILES | {
            "attribution.json", "execution.log",
        })),
    )
    os.fsync(directory)
    return {"manifest_sha256": digest, "snapshots": totals["snapshots"],
            "source_lines": totals["accounted_source_lines"], "attributions": totals["attributions"]}


def run(*, normalization: str | Path, normalization_sha: str, preservation: str | Path,
        preservation_sha: str, evidence: str | Path, evidence_sha: str, output_parent: str | Path) -> dict:
    normalized, preserved, output = map(_absolute, (normalization, preservation, output_parent))
    for protected in (normalized, preserved):
        _require(not output.is_relative_to(protected) and not protected.is_relative_to(output),
                 "Attribution output and input archives must be disjoint")
    started = datetime.now(timezone.utc).isoformat()
    actual_sha, raw = _canonical_sha(_absolute(evidence))
    _require(actual_sha == evidence_sha, "Repository evidence does not match its pinned checksum")
    evidence_data = json.loads(raw)
    _require(evidence_data["schema_id"] == EVIDENCE_SCHEMA and raw == _manifest_bytes(evidence_data),
             "Unsupported or noncanonical repository evidence")
    bundle = _input_bundle(normalized, normalization_sha, preservation_sha)
    with open_verified_manifest(preserved, preservation_sha) as preservation_reader, _directory(output) as parent:
        _check_private(parent, {0o700})
        name = f"phase-32c-{uuid.uuid4().hex}"
        os.mkdir(name, 0o700, dir_fd=parent)
        os.fsync(parent)
        destination = output / name
        with _directory(destination) as directory:
            _check_private(directory, {0o700})
            result = _attributes(directory, bundle, preservation_reader, evidence_data, raw, normalization_sha,
                                 preservation_sha, started)
    return {"output": str(destination), **result}


def verify(path: str | Path, expected: str | None = None) -> dict:
    """Verify outputs, ledger accounting and relationships against recorded manifests."""
    with _directory(_absolute(path)) as fd:
        _check_private(fd, {0o700})
        members = DETERMINISTIC_FILES | {"attribution.json", "execution.log"}
        _require(set(os.listdir(fd)) == members | {"SHA256SUMS"}, "Invalid attribution output inventory")
        digests = _checksums(fd, members)
        _require(_read(fd, "SHA256SUMS") == codex_normalization._checksum_list(digests),
                 "Attribution output checksum mismatch")
        raw = _read(fd, "attribution.json", expected)
        manifest = json.loads(raw)
        _require(manifest["schema_id"] == SCHEMA and manifest["deterministic_sha256"] == {
            name: digests[name] for name in DETERMINISTIC_FILES
        } and manifest["repository_evidence_sha256"] == digests["repository-evidence.json"],
                 "Invalid attribution manifest")
        accounting = json.loads(_read(fd, "source-accounting.json"))
        source_status, project_status, line_counts = Counter(), Counter(), Counter()
        relations, candidate_statuses = Counter(), Counter()
        with _regular(fd, "attribution-ledger.jsonl") as ledger, _regular(fd, "record-summary.jsonl") as records:
            attribution_count = 0
            for data in records:
                record = json.loads(data)
                doc = record["source_snapshot_document_id"]
                _require(record["source"]["line"] == line_counts[doc] + 1, "Invalid record line order")
                line_counts[doc] += 1
                source_status[record["status"]] += 1
                project_status[record["project_status"]] += 1
                _require(bool(record["attribution_ids"]), "Record without attribution accounting")
                for identifier in record["attribution_ids"]:
                    raw = ledger.readline()
                    _require(bool(raw), "Missing attribution ledger row")
                    row = json.loads(raw)
                    _require(row["attribution_id"] == identifier and row["source"] == record["source"]
                             and row["source_record_id"] == record["source_record_id"]
                             and row["source_snapshot_document_id"] == doc,
                             "Ledger and record summaries disagree")
                    relations[row["relationship"]] += 1
                    candidate_statuses[row["status"]] += 1
                    attribution_count += 1
            _require(not ledger.read(1), "Unaccounted attribution ledger row")
        snapshots = list(_jsonl(_read(fd, "session-summary.jsonl")))
        _require({row["source_snapshot_document_id"]: row["source_line_count"] for row in snapshots}
                 == {doc: line_counts[doc] for doc in (row["source_snapshot_document_id"] for row in snapshots)}
                 and set(line_counts) <= {row["source_snapshot_document_id"] for row in snapshots}
                 and len(snapshots) == accounting["coverage"]["snapshots"],
                 "Snapshot source accounting mismatch")
        _require(
            line_counts.total() == accounting["verified_source_lines"] == accounting["coverage"]["accounted_source_lines"]
            and attribution_count == accounting["coverage"]["attributions"]
            and source_status == Counter(accounting["record_statuses"])
            and project_status == Counter(accounting["project_record_statuses"])
            and candidate_statuses == Counter(accounting["attribution_statuses"])
            and relations == Counter(accounting["relationships"]),
            "Attribution accounting does not match the ledger",
        )
        return {"verified": True, "manifest_sha256": digests["attribution.json"],
                "checked_artifacts": len(digests), "source_lines": line_counts.total(),
                "attributions": attribution_count}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    discover = commands.add_parser("inventory")
    discover.add_argument("--root", action="append", required=True)
    discover.add_argument("--historical-inventory", action="append", default=[])
    discover.add_argument("--registry", action="append", default=[])
    discover.add_argument("--context-document", action="append", default=[])
    discover.add_argument("--output", required=True)
    attribute = commands.add_parser("attribute")
    for flag in ("normalization", "normalization-sha", "preservation", "preservation-sha",
                 "evidence", "evidence-sha", "output-parent"):
        attribute.add_argument("--" + flag, required=True)
    check = commands.add_parser("verify")
    check.add_argument("--output", required=True)
    check.add_argument("--expect-manifest")
    args = parser.parse_args(argv)
    try:
        if args.command == "inventory":
            result = inventory(args.root, args.historical_inventory, args.registry, args.context_document)
            path = _absolute(args.output)
            with _directory(path.parent) as fd:
                # mktemp's per-run directory and the official WD5T output parent are private.
                _check_private(fd, {0o700})
                digest = codex_normalization._write(fd, path.name, _manifest_bytes(result))
                os.fsync(fd)
            result = {"inventory": str(path), "sha256": digest,
                      "repository_observations": len(result["repository_observations"])}
        elif args.command == "attribute":
            params = {key: value for key, value in vars(args).items() if key != "command"}
            result = run(**params)
        else:
            result = verify(args.output, args.expect_manifest)
    except PreservationError as exc:
        print(f"{args.command}: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        print(f"{args.command}: invalid or unavailable evidence, input, or output", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
