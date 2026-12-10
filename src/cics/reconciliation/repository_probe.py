"""Collect frozen, read-only filesystem and Git observations for artifact targets."""

from __future__ import annotations

from collections import defaultdict
import errno
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess

from cics.attribution.repository_evidence import OID, _git, repository_remote
from cics.ingestion.codex_preservation import _directory, _regular
from cics.ingestion.codex_records import derived_id

from .codex_evidence import artifact_path


SCHEMA = "cics.codex_artifact_probe.v1"
MAX_CHECKOUTS = 2
MAX_HASH_BYTES = 64 * 1024 * 1024
SHORT_REVISION = re.compile(r"[0-9a-f]{7,64}")


def within(path: str, root: str) -> bool:
    return PurePosixPath(path).is_relative_to(root)


def observe_file(path: str) -> dict:
    candidate = Path(path)
    try:
        with _directory(candidate.parent) as fd:
            first = os.stat(candidate.name, dir_fd=fd, follow_symlinks=False)
            if not stat.S_ISREG(first.st_mode):
                return {"path": path, "state": "nonregular_or_symlink"}
            with _regular(fd, candidate.name) as stream:
                before = os.fstat(stream.fileno())
                digest = (hashlib.file_digest(stream, "sha256").hexdigest()
                          if before.st_size <= MAX_HASH_BYTES else None)
                after = os.fstat(stream.fileno())
            last = os.stat(candidate.name, dir_fd=fd, follow_symlinks=False)
            def stamp(info):
                return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
            if not stamp(first) == stamp(before) == stamp(after) == stamp(last):
                return {"path": path, "state": "changed_during_read"}
    except OSError as exc:
        state = "absent" if exc.errno == errno.ENOENT else "inaccessible_or_unsafe"
        return {"path": path, "state": state, "errno": exc.errno}
    return {"path": path, "state": "present", "byte_length": after.st_size,
            "sha256": digest, "hash_limit_bytes": MAX_HASH_BYTES}


def _run(path: str, *args: str) -> bytes | None:
    try:
        result = _git(Path(path), *args)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None if result.returncode else result.stdout


def _resolve(path: str, revision: str) -> str | None:
    if revision != "HEAD" and not SHORT_REVISION.fullmatch(revision):
        return None
    raw = _run(path, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}")
    value = raw.decode("ascii", "replace").strip() if raw else ""
    return value if OID.fullmatch(value) else None


def _probe_checkout(evidence: dict) -> dict:
    path = evidence["path"]
    try:
        with _directory(Path(path)):
            pass
    except OSError as exc:
        return {"path": path, "state": "unavailable", "errno": exc.errno}
    top = _run(path, "rev-parse", "--show-toplevel")
    if top is None or os.fsdecode(top.rstrip(b"\n")) != path:
        return {"path": path, "state": "repository_unavailable"}
    raw = _run(path, "config", "--local", "--no-includes", "--null", "--get-all", "remote.origin.url")
    origins = {repo for value in (raw or b"").split(b"\0") if value
               and (repo := repository_remote(value.decode("utf-8", "replace")))}
    expected = evidence["origin"]
    if (expected and origins != {expected}) or (not expected and origins):
        return {"path": path, "state": "current_origin_differs", "origin_candidates": sorted(origins)}
    current = _resolve(path, "HEAD")
    return {"path": path, "state": "available", "head": current,
            "origin": expected, "frozen_checkout_evidence_id": evidence["evidence_id"]}


def _diff(path: str, revision: str) -> dict:
    raw = _run(path, "rev-list", "--parents", "-n", "1", revision, "--")
    if not raw:
        return {"state": "commit_history_unavailable", "revision": revision, "changes": []}
    parents = raw.decode("ascii", "replace").split()[1:]
    if len(parents) > 1:
        return {"state": "merge_diff_deferred", "revision": revision, "parents": parents, "changes": []}
    raw = _run(path, "diff-tree", "--root", "-r", "-M100%", "--no-commit-id", "--no-abbrev",
               "--raw", "-z", "--no-ext-diff", "--no-textconv", revision, "--")
    if raw is None:
        return {"state": "commit_history_unavailable", "revision": revision, "changes": []}
    changes = []
    tokens = iter(raw.rstrip(b"\0").split(b"\0")) if raw else iter(())
    for token in tokens:
        fields = token.decode("ascii", "replace").split(" ")
        if len(fields) != 5 or not fields[0].startswith(":"):
            return {"state": "unrecognized_git_diff", "revision": revision, "changes": []}
        old_mode, new_mode, old, new, status = fields
        source = artifact_path(os.fsdecode(next(tokens, b"")))
        target = artifact_path(os.fsdecode(next(tokens, b""))) if status.startswith(("R", "C")) else source
        if source and target and not source.startswith("/") and not target.startswith("/"):
            if old_mode.removeprefix(":").startswith("100") or new_mode.startswith("100"):
                changes.append({
                    "before_path": source, "after_path": target, "status": status,
                    "before_oid": old if OID.fullmatch(old) and set(old) != {"0"} else None,
                    "after_oid": new if OID.fullmatch(new) and set(new) != {"0"} else None,
                })
    return {"state": "verified_local_commit", "revision": revision, "parents": parents, "changes": changes}


def _tree(path: str, revision: str, paths: set[str]) -> dict:
    records = {}
    ordered = sorted(paths)
    for offset in range(0, len(ordered), 128):
        batch = ordered[offset:offset + 128]
        raw = _run(path, "--literal-pathspecs", "ls-tree", "-r", "--full-tree", "-z", revision, "--", *batch)
        for name in batch:
            records[name] = {"state": "absent" if raw is not None else "tree_unavailable"}
        if raw is None:
            continue
        for token in raw.split(b"\0"):
            if not token:
                continue
            head, _, name = token.partition(b"\t")
            loc = os.fsdecode(name)
            fields = head.decode("ascii", "replace").split(" ")
            if loc in records and len(fields) == 3 and OID.fullmatch(fields[2]):
                mode, kind, oid = fields
                records[loc] = {"state": "present", "mode": mode, "git_type": kind, "oid": oid}
    return records


def _available_objects(path: str, identifiers: set[str]) -> dict:
    if not identifiers:
        return {}
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    safe = sorted(value for value in identifiers if OID.fullmatch(value))
    try:
        call = subprocess.run(
            ["git", "-C", path, "cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)"],
            input=("\n".join(safe) + "\n").encode("ascii"), capture_output=True,
            check=False, env=env, timeout=45,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {}
    result = {}
    if call.returncode == 0:
        for row in call.stdout.decode("ascii", "replace").splitlines():
            fields = row.split()
            if len(fields) == 3 and fields[0] in identifiers and fields[2].isdigit():
                result[fields[0]] = {"git_type": fields[1], "byte_length": int(fields[2])}
    return result


def _commit_paths(repo: str, evidence: dict) -> set[tuple[str, str]]:
    return {(repo, row[key]) for row in evidence.get("changes", ())
            for key in ("before_path", "after_path")}


def collect(operations: list[dict], frozen: dict, roots: list[str], heads: dict[str, dict],
            input_pins: dict) -> dict:
    """Inspect only paths and revisions evidenced by input observations."""
    candidates = defaultdict(dict)
    wanted = defaultdict(set)
    historical_files = set()
    known = defaultdict(set)
    recorded_oids = defaultdict(set)
    commits = defaultdict(list)
    for row in frozen["repository_observations"]:
        if row["kind"] == "current_checkout":
            candidates[row["repository_id"]][row["path"]] = row
    for row in operations:
        fact = row["observation"]
        for artifact in (row["artifact"], row["destination_candidate"]):
            if not artifact:
                continue
            repo = artifact["repository_id"]
            path = artifact["repository_relative_path"]
            absolute = artifact["historical_absolute_path"]
            if absolute:
                historical_files.add(absolute)
            if repo and path:
                wanted[repo].add(path)
                if fact.get("git_oid") and OID.fullmatch(fact["git_oid"]):
                    recorded_oids[repo].add(fact["git_oid"])
                if fact.get("revision") and OID.fullmatch(fact["revision"]):
                    known[repo, fact["revision"]].add(path)
                anchor = heads.get(row["source_snapshot_document_id"], {}).get(repo)
                if anchor:
                    known[repo, anchor].add(path)
            if repo and artifact is row["artifact"] and fact["kind"] == "commit_reported":
                commits[repo].append((row["operation_id"], fact["revision"]))

    approved_roots = sorted(set(roots) | {root["path"] for root in frozen["roots"] if root["status"] == "available"})
    repository_facts = {}
    commit_facts = {}
    for repo in sorted(set(wanted) | set(commits)):
        # Prefer existing checkout observations under the central archive, then
        # a stable lexical order. Record the exact bounded sample for review.
        paths = sorted(candidates[repo], key=lambda path: ("WD5T/data_archive/repositories/" not in path, path))
        sampled = [_probe_checkout(candidates[repo][path]) for path in paths[:MAX_CHECKOUTS]]
        for item in sampled:
            item.update(trees={}, available_objects={})
        repository_facts[repo] = {
            "checkout_sample": sampled, "checkout_candidates": paths, "sample_limit": MAX_CHECKOUTS,
        }
        for operation_id, token in commits[repo]:
            checks = []
            for item in sampled:
                revision = _resolve(item["path"], token) if item["state"] == "available" else None
                if revision:
                    check = _diff(item["path"], revision)
                    checks.append({"checkout": item["path"], **check})
                else:
                    checks.append({"checkout": item["path"], "state": "revision_unavailable", "changes": []})
            # An abbreviated historical ID remains ambiguous if sampled
            # checkouts resolve it to more than one full revision.
            successful = [row for row in checks if row["state"] == "verified_local_commit"]
            revisions = {row["revision"] for row in successful}
            commit_facts[operation_id] = {
                "repository_id": repo, "reported_revision": token, "checks": checks,
                "selected": successful[0] if len(revisions) == 1 else None,
                "state": ("conflicting_revisions" if len(revisions) > 1 else
                          "verified_local_commit" if successful else "revision_unavailable"),
            }
            if selected := commit_facts[operation_id]["selected"]:
                wanted[repo].update(path for _, path in _commit_paths(repo, selected))
        for item in sampled:
            if item["state"] != "available":
                continue
            check_path = item["path"]
            for revision, targets in [
                *([(item["head"], wanted[repo])] if item["head"] else []),
                *[(rev, names) for (key, rev), names in sorted(known.items()) if key == repo],
            ]:
                if revision in item["trees"]:
                    targets = targets | set(item["trees"][revision])
                item["trees"][revision] = _tree(check_path, revision, targets)
            identifiers = {
                value["oid"] for tree in item["trees"].values() for value in tree.values()
                if value["state"] == "present" and value["git_type"] == "blob"
            }
            identifiers.update(recorded_oids[repo])
            for fact in commit_facts.values():
                for check in fact["checks"]:
                    if check["checkout"] == check_path:
                        identifiers.update(change[k] for change in check["changes"]
                                           for k in ("before_oid", "after_oid") if change[k])
            item["available_objects"] = _available_objects(check_path, identifiers)
            historical_files.update(str(PurePosixPath(check_path, path)) for path in wanted[repo])
    files = {}
    for path in sorted(historical_files):
        # Deny symlinks in the original path walk, and restrict probes to the
        # explicitly supplied filesystem roots or available discovery roots.
        value = (observe_file(path) if any(within(path, root) for root in approved_roots)
                 else {"path": path, "state": "outside_inspection_scope"})
        value["observation_id"] = derived_id("codex_file_observation", value)
        files[path] = value
    return {
        "schema_id": SCHEMA, "input_pins": input_pins, "policy": {
            "max_checkouts": MAX_CHECKOUTS, "max_hash_bytes": MAX_HASH_BYTES, "filesystem_roots": approved_roots,
        }, "repositories": repository_facts, "files": files, "commit_checks": commit_facts,
    }
