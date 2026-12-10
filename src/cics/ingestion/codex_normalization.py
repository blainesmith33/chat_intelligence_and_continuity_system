"""Build and verify a private CICS intake bundle from a pinned Codex manifest."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

from cics.corpus.manifest import manifest_hash, serialize_manifest_records, validate_manifest
from cics.provenance.hashing import hash_canonical_json
from cics.provenance.identity import manifest_id

from .codex_preservation import (
    PreservationError, _check_private, _directory, _manifest_bytes, _paths, _regular,
    open_verified_manifest, summarize,
)
from .codex_records import PARSER, derived_id, project_observation, source_locator


BUNDLE_SCHEMA = "cics.codex_normalization.v1"
FAMILIES = {
    "sources": ("source", ("source_id",), ()),
    "documents": ("document", ("document_id",), ("sources",)),
    "messages": ("message", ("document_id", "source_order", "message_id"), ("documents",)),
}
CORE_FILES = {
    *(f"{family}_manifest.jsonl" for family in FAMILIES),
    "source-events.jsonl", "identity-reconciliation.json", "record-accounting.json",
    "native-inventory.json", "unsupported-records.jsonl",
}
AUDIT_FILES = {
    *(f"{family}_manifest.meta.json" for family in FAMILIES),
    "execution.log",
}
POLICY_HASH = hash_canonical_json({
    "schema_id": BUNDLE_SCHEMA, **PARSER,
    "record_scope": "exact_object_and_observed_path",
    "message_projection": "native_text_parts_lf_join.v1",
    "authority": "observations_only",
})


def _write(directory: int, filename: str, raw: bytes) -> str:
    fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600,
                 dir_fd=directory)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    return hashlib.sha256(raw).hexdigest()


def _stored(directory: int, name: str) -> bytes:
    with _regular(directory, name) as stream:
        _check_private(stream.fileno(), {0o400})
        return stream.read()


def _identity_report(snapshots: list[dict]) -> dict:
    index = defaultdict(dict)
    for snapshot in snapshots:
        for entry in snapshot["metadata_declarations"]:
            ids = entry["identifiers"]
            for native_id in (ids.get("id"), ids.get("session_id")):
                if native_id:
                    index[native_id][entry["record_id"]] = {
                        "document_id": snapshot["document_id"],
                        "record_id": entry["record_id"], "line": entry["line"],
                        "object_sha256": snapshot["object_sha256"],
                    }
    relationships = []
    for snapshot in snapshots:
        for entry in snapshot["metadata_declarations"]:
            for field in ("parent_thread_id", "forked_from_id"):
                target = entry["identifiers"].get(field)
                if not target:
                    continue
                candidates = sorted(index[target].values(), key=lambda row: row["record_id"])
                relationships.append({
                    "declared_in": {
                        "object_sha256": snapshot["object_sha256"], "line": entry["line"],
                        "record_id": entry["record_id"], "document_id": snapshot["document_id"],
                    },
                    "field": field, "native_target": target, "status": "unresolved",
                    "self_alias_match": any(row["record_id"] == entry["record_id"] for row in candidates),
                    "candidate_declarations": [
                        row for row in candidates if row["record_id"] != entry["record_id"]
                    ],
                })
    return {
        "schema_id": "cics.codex_identity_reconciliation.v1",
        "snapshots": snapshots, "declared_relationships": relationships,
        "repeated_declared_aliases": [
            {"native_id": key, "declarations": sorted(values.values(), key=lambda row: row["record_id"])}
            for key, values in sorted(index.items()) if len(values) > 1
        ],
        "unresolved_counts": dict(Counter(reason for item in snapshots for reason in item["unresolved"])),
    }


def _write_families(directory: int, records: dict, created_at: str) -> tuple[dict, dict, dict]:
    bindings, core, audit = {}, {}, {}
    for family, (schema, key_order, upstream_families) in FAMILIES.items():
        rows = sorted(records[family], key=lambda row: tuple(row[key] for key in key_order))
        contents = serialize_manifest_records(rows, family)
        binding = {
            "manifest_schema_id": f"cics.{family}_manifest.v1",
            "manifest_version": "1",
            "record_schema_id": f"cics.{schema}_record.v1",
            "record_count": len(rows),
            "manifest_hash": manifest_hash(contents),
            "producer_id": PARSER["parser_id"], "producer_version": PARSER["parser_version"],
            "input_manifest_refs": [
                {"manifest_family": parent, "manifest_id": bindings[parent]["manifest_id"],
                 "manifest_hash": bindings[parent]["manifest_hash"]}
                for parent in upstream_families
            ],
            "policy_hash": POLICY_HASH,
        }
        binding["manifest_id"] = manifest_id(**{
            key: binding[key] for key in (
                "manifest_schema_id", "manifest_version", "record_schema_id", "manifest_hash",
                "input_manifest_refs", "policy_hash",
            )
        })
        metadata = {**binding, "created_at_utc": created_at}
        validate_manifest(metadata, contents, family)
        core[f"{family}_manifest.jsonl"] = _write(directory, f"{family}_manifest.jsonl", contents)
        audit[f"{family}_manifest.meta.json"] = _write(
            directory, f"{family}_manifest.meta.json", _manifest_bytes(metadata)
        )
        bindings[family] = binding
    return bindings, core, audit


def _account_snapshot(identity: dict, events: list[dict], messages: list[dict]) -> dict:
    expected = identity["source_lines"]
    dispositions = Counter(row["disposition"] for row in events)
    if sum(dispositions.values()) != expected:
        raise PreservationError("Incomplete snapshot accounting")
    return {
        "document_id": identity["document_id"], "object_sha256": identity["object_sha256"],
        "source_line_count": expected, "canonical_message_count": len(messages),
        "dispositions": dict(dispositions),
    }


def _unsupported(row: dict) -> bool:
    return row["disposition"] != "normalized" or row.get("message_projection") in {
        "unsupported_shape", "no_supported_text", "canonical_encoding_limit",
    }


def _normalize(directory: int, reader, pinned: str, started: str) -> dict:
    manifest = reader.manifest
    sources, documents, messages, identities, accounts = {}, [], [], [], []
    dispositions, kinds, projections, links, roles, approvals = (Counter() for _ in range(6))
    route_counts = Counter()
    shape_counts = Counter()
    bucket_names = ("envelope_fields", "payload_fields", "item_fields")

    # Private, exclusive output streams. Their checksums are taken over the
    # actual serialized rows while writing. Publication completes with SHA256SUMS.
    core = {}
    with _EventFiles(directory) as event_files:
        for observation in manifest["files"]:
            raw = reader.read_object(observation["sha256"])
            source, doc, observations, events, identity = project_observation(
                raw, observation, manifest["codex_home"]
            )
            sources[source["source_id"]] = source
            documents.append(doc)
            messages.extend(observations)
            identities.append(identity)
            accounts.append(_account_snapshot(identity, events, observations))
            for event in events:
                event_files.add(event)
                dispositions[event["disposition"]] += 1
                kinds[event["kind"]] += 1
                if "message_projection" in event:
                    projections[event["message_projection"]] += 1
                if event.get("native_role"):
                    roles[event["native_role"]] += 1
                if "call_relationship" in event:
                    links[event["call_relationship"]["status"]] += 1
                if "approval" in event:
                    approvals[event["approval"]["evidence"]] += 1
                route = tuple(event.get(key) for key in ("native_type", "native_subtype", "native_item_type"))
                route_counts[route] += 1
                shape = _manifest_bytes([route, *[event.get(name, {}) for name in bucket_names]])
                shape_counts[shape] += 1
        core.update(event_files.checksums())

    total = sum(row["line_count"] for row in manifest["files"])
    if sum(dispositions.values()) != total:
        raise PreservationError("Normalization failed complete input accounting")
    accounting = {
        "schema_id": "cics.codex_record_accounting.v1",
        "input_line_count": total, "accounted_line_count": sum(dispositions.values()),
        "excluded_line_count": 0, "dispositions": dict(dispositions),
        "event_kinds": dict(kinds), "message_projections": dict(projections),
        "call_relationships": dict(links), "approval_evidence": dict(approvals),
        "snapshots": accounts,
    }
    inventory = {
        "schema_id": "cics.codex_native_inventory.v1", "roles": dict(roles),
        "routes": [{"route": route, "count": route_counts[route]}
                   for route in sorted(route_counts, key=_manifest_bytes)],
        "observed_shapes": [
            {"route_and_field_types": json.loads(shape), "count": shape_counts[shape]}
            for shape in sorted(shape_counts)
        ],
    }
    identity_report = _identity_report(identities)
    for name, value in (
        ("record-accounting.json", accounting), ("native-inventory.json", inventory),
        ("identity-reconciliation.json", identity_report),
    ):
        core[name] = _write(directory, name, _manifest_bytes(value))

    bindings, canonical, audit = _write_families(
        directory, {"sources": sources.values(), "documents": documents, "messages": messages}, started
    )
    core.update(canonical)
    catalog = {
        "schema_id": BUNDLE_SCHEMA, **PARSER, "policy_blake3": POLICY_HASH,
        "preservation_manifest_sha256": pinned,
        "preservation_inventory": summarize(manifest),
        "catalog_id": derived_id("codex_normalization", [pinned, POLICY_HASH]),
        "deterministic_sha256": core, "canonical_manifests": bindings,
    }
    catalog_sha = _write(directory, "normalization.json", _manifest_bytes(catalog))
    audit["execution.log"] = _write(directory, "execution.log", (
        f"Started UTC {started}\n"
        f"Pinned preservation verified {pinned}\n"
        f"Accounted lines {total}\n"
        f"Canonical families serialized and validated {len(bindings)}\n"
        f"Catalog SHA-256 {catalog_sha}\n"
        f"Finished UTC {datetime.now(timezone.utc).isoformat()}\n"
    ).encode("ascii"))
    digests = {**core, **audit, "normalization.json": catalog_sha}
    _write(directory, "SHA256SUMS", _checksum_list(digests))
    os.fsync(directory)
    return {"catalog_sha256": catalog_sha, "source_lines": total,
            "messages": len(messages), "snapshot_count": len(documents)}


class _EventFiles:
    """Write ledger files incrementally without retaining the complete corpus."""

    def __init__(self, directory: int):
        self.directory = directory
        self.streams = {}

    def __enter__(self):
        try:
            for name in ("source-events.jsonl", "unsupported-records.jsonl"):
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600,
                             dir_fd=self.directory)
                self.streams[name] = (os.fdopen(fd, "wb"), hashlib.sha256())
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        for stream, _ in self.streams.values():
            stream.close()

    def add(self, event: dict) -> None:
        raw = _manifest_bytes(event)
        stream, digest = self.streams["source-events.jsonl"]
        stream.write(raw)
        digest.update(raw)
        if _unsupported(event):
            stream, digest = self.streams["unsupported-records.jsonl"]
            stream.write(raw)
            digest.update(raw)

    def checksums(self) -> dict:
        result = {}
        for name, (stream, digest) in self.streams.items():
            stream.flush()
            os.fchmod(stream.fileno(), 0o400)
            os.fsync(stream.fileno())
            result[name] = digest.hexdigest()
        return result


def _checksum_list(digests: dict[str, str]) -> bytes:
    return "".join(f"{digests[name]}  {name}\n" for name in sorted(digests)).encode("ascii")


def normalize(archive: str | Path, pinned: str, parent: str | Path) -> dict:
    """Normalize exactly one preserved manifest into a fresh private bundle."""
    _, output = _paths(archive, parent)
    started = datetime.now(timezone.utc).isoformat()
    with open_verified_manifest(archive, pinned) as reader, _directory(output) as root:
        _check_private(root, {0o700})
        run_name = f"phase-32b-{uuid.uuid4().hex}"
        os.mkdir(run_name, 0o700, dir_fd=root)
        os.fsync(root)
        path = output / run_name
        with _directory(path) as directory:
            _check_private(directory, {0o700})
            result = _normalize(directory, reader, pinned, started)
    return {"output": str(path), **result}


def _require(check: bool, label: str) -> None:
    if not check:
        raise PreservationError(label)


def _verify_ledger(directory: int, accounting: dict, messages: dict, documents: dict) -> None:
    counts = Counter()
    item_counts = defaultdict(Counter)
    line_counts = Counter()
    message_counts = Counter()
    seen_messages = set()
    unsupported = hashlib.sha256()
    with _regular(directory, "source-events.jsonl") as stream:
        for raw in stream:
            row = json.loads(raw)
            document = row["document_id"]
            line_counts[document] += 1
            loc = row["provenance"]
            _require(document in documents and loc["line"] == line_counts[document]
                     and loc["object_sha256"] == documents[document]["source_locator"]["value"]
                     and row["record_id"] == derived_id("codex_record", [document, loc["line"]]),
                     "Invalid ledger source-line reference")
            counts[row["disposition"]] += 1
            item_counts[document][row["disposition"]] += 1
            if "canonical_message_id" in row:
                identifier = row["canonical_message_id"]
                message = messages.get(identifier)
                _require(identifier not in seen_messages and message is not None
                         and message["document_id"] == document
                         and message["source_order"] == loc["line"] - 1
                         and message["source_locator"] == source_locator(loc["object_sha256"], loc["line"])
                         and message["metadata"]["codex_record_id"] == row["record_id"],
                         "Invalid canonical message provenance")
                seen_messages.add(identifier)
                message_counts[document] += 1
            if _unsupported(row):
                unsupported.update(raw)
    rows = accounting["snapshots"]
    _require(len(rows) == len(documents) and {row["document_id"] for row in rows} == set(documents)
             and all(
                 row["source_line_count"] == line_counts[row["document_id"]]
                 and row["canonical_message_count"] == message_counts[row["document_id"]]
                 and row["dispositions"] == dict(item_counts[row["document_id"]])
                 and row["object_sha256"] == documents[row["document_id"]]["source_locator"]["value"]
                 for row in rows
             ), "Snapshot accounting mismatch")
    _require(accounting["input_line_count"] == accounting["accounted_line_count"] == counts.total()
             and accounting["excluded_line_count"] == 0
             and accounting["dispositions"] == dict(counts) and seen_messages == set(messages),
             "Corpus accounting mismatch")
    _require(hashlib.sha256(_stored(directory, "unsupported-records.jsonl")).digest()
             == unsupported.digest(), "Unsupported record report mismatch")


def verify(output: str | Path) -> dict:
    """Reopen an output bundle and validate checksums, canonical schemas, and accounting."""
    with _directory(Path(output).absolute()) as directory:
        _check_private(directory, {0o700})
        expected = CORE_FILES | AUDIT_FILES | {"normalization.json"}
        _require(set(os.listdir(directory)) == expected | {"SHA256SUMS"}, "Invalid bundle inventory")
        digests = {}
        for name in sorted(expected):
            with _regular(directory, name) as stream:
                _check_private(stream.fileno(), {0o400})
                digests[name] = hashlib.file_digest(stream, "sha256").hexdigest()
        _require(_stored(directory, "SHA256SUMS") == _checksum_list(digests), "Bundle checksum mismatch")
        catalog = json.loads(_stored(directory, "normalization.json"))
        _require(catalog["schema_id"] == BUNDLE_SCHEMA
                 and catalog["deterministic_sha256"] == {name: digests[name] for name in CORE_FILES},
                 "Invalid deterministic catalog")
        records = {}
        for family, (_, key_order, parents) in FAMILIES.items():
            contents = _stored(directory, f"{family}_manifest.jsonl")
            metadata = json.loads(_stored(directory, f"{family}_manifest.meta.json"))
            validate_manifest(metadata, contents, family)
            bindings = catalog["canonical_manifests"]
            _require(bindings[family] == {key: value for key, value in metadata.items() if key != "created_at_utc"}
                     and metadata["input_manifest_refs"] == [
                         {"manifest_family": parent, **{
                             key: bindings[parent][key] for key in ("manifest_id", "manifest_hash")
                         }} for parent in parents
                     ], "Invalid canonical lineage binding")
            rows = [json.loads(line) for line in contents.splitlines()]
            keys = [tuple(row[key] for key in key_order) for row in rows]
            _require(keys == sorted(set(keys)), "Canonical record order mismatch")
            records[family] = rows
        accounting = json.loads(_stored(directory, "record-accounting.json"))
        documents = {row["document_id"]: row for row in records["documents"]}
        messages = {row["message_id"]: row for row in records["messages"]}
        source_ids = {row["source_id"] for row in records["sources"]}
        _require(all(doc["source_id"] in source_ids for doc in documents.values()), "Missing registered source")
        _verify_ledger(directory, accounting, messages, documents)
        return {
            "verified": True, "catalog_sha256": digests["normalization.json"],
            "checksums_verified": len(digests), "source_lines": accounting["accounted_line_count"],
            "messages": len(messages), "snapshot_count": len(documents),
            "deterministic_sha256": catalog["deterministic_sha256"],
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("normalize")
    create.add_argument("--archive", required=True)
    create.add_argument("--manifest-sha256", required=True)
    create.add_argument("--output-parent", required=True)
    check = commands.add_parser("verify")
    check.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "normalize":
            result = normalize(args.archive, args.manifest_sha256, args.output_parent)
        else:
            result = verify(args.output)
    except PreservationError as exc:
        print(f"{args.command}: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        print(f"{args.command}: input, output or canonical manifest validation failed", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
