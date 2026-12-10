"""Freeze bounded, read-only repository observations and supplied CICS entities."""

from __future__ import annotations

import csv
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
from urllib.parse import urlsplit

from cics.ingestion.codex_preservation import PreservationError, _absolute, _directory, _regular
from cics.ingestion.codex_records import derived_id
from cics.schemas import load_validators, validate_record


SCHEMA = "cics.codex_repository_evidence.v1"
PRUNED = frozenset({
    ".git", ".venv", ".cache", ".tox", "node_modules", "venv", "build", "dist", "vendor",
    "databases", "models", "logs", "chat_archives", "extracted_chats", "__pycache__", "target",
})
MAX_DEPTH = 5
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
DOC_NAMES = ("README.md", "README", "CHARTER.md", "PROJECT_STATUS.md")


def absolute_locator(value: object) -> str | None:
    """Interpret a historical path lexically without accessing its filesystem."""
    if not isinstance(value, str) or not value.startswith("/") or value.startswith("//"):
        return None
    if any(ord(char) < 32 for char in value) or ".." in value.split("/"):
        return None
    return str(PurePosixPath(value))


def repository_remote(value: object) -> str | None:
    """Normalize a network Git identifier. Drop authentication and URL parameters."""
    if not isinstance(value, str) or not value or any(ord(char) < 33 for char in value):
        return None
    try:
        if "://" in value:
            url = urlsplit(value)
            if url.scheme not in {"http", "https", "ssh", "git"}:
                return None
            standard = {"http": 80, "https": 443, "ssh": 22, "git": 9418}
            host, path = url.hostname, url.path
            if host and url.port and url.port != standard[url.scheme]:
                host = f"{host}:{url.port}"
        else:
            match = re.fullmatch(r"(?:[^@/:]+@)?([\w.-]+):/?([^?#]+)", value)
            if not match:
                return None
            host, path = match.groups()
    except ValueError:
        return None
    parts = path.strip("/").removesuffix(".git").split("/")
    if (
        not host or not re.fullmatch(r"[a-zA-Z0-9.-]+(?::[0-9]+)?", host)
        or ("." not in host and ":" not in host)
        or len(parts) < 2
        or any(not re.fullmatch(r"[A-Za-z0-9_.~-]+", part) or part in {".", ".."} for part in parts)
    ):
        return None
    host = host.lower()
    resource = "/".join(parts)
    return f"{host}/{resource.lower() if host == 'github.com' else resource}"


def repository_key(remote: str | None, path: str | None = None) -> str:
    if remote is None and path is None:
        raise ValueError("A repository needs an origin or a path locator")
    return derived_id("codex_repository", ["remote", remote] if remote else ["local_path", path])


def alias_key(value: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", value.casefold()))


def _git(path: Path, *args: str) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    return subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, env=env, check=False, timeout=10
    )


def _documentation(path: Path) -> list[dict]:
    docs = []
    with _directory(path) as fd:
        for name in DOC_NAMES:
            try:
                with _regular(fd, name) as stream:
                    raw = stream.read(262145)
            except OSError:
                continue
            if len(raw) > 262144:
                continue
            heading = next((line[2:].strip() for line in raw.decode("utf-8", "replace").splitlines()
                            if line.startswith("# ") and 2 < len(line) <= 180), None)
            docs.append({"path": str(path / name), "sha256": hashlib.sha256(raw).hexdigest(),
                         "heading": heading})
    return docs


def _observation(kind: str, path: str, *, remotes: list, head: str | None,
                 branch: str | None, documents: list, source: dict) -> dict:
    origins = sorted({row["identity"] for row in remotes if row["name"] == "origin" and row["identity"]})
    identity = origins[0] if len(origins) == 1 else None
    aliases = {PurePosixPath(path).name}
    if identity:
        aliases.add(identity.rsplit("/", 1)[1])
    # README provides a display alias; headings from status files do not.
    aliases.update(doc["heading"] for doc in documents
                   if PurePosixPath(doc["path"]).name in ("README", "README.md", "CHARTER.md")
                   and doc["heading"])
    evidence = {
        "kind": kind, "path": path, "repository_id": repository_key(identity, path),
        "origin": identity, "origin_candidates": origins, "remotes": remotes, "head": head,
        "branch": branch, "aliases": sorted(aliases), "documents": documents, "source": source,
    }
    return {"evidence_id": derived_id("codex_repo_evidence", evidence), **evidence}


def _checkout(path: Path, marker: str) -> dict | None:
    top = _git(path, "rev-parse", "--show-toplevel")
    if top.returncode or os.fsdecode(top.stdout.rstrip(b"\n")) != str(path):
        return None
    head = _git(path, "rev-parse", "--verify", "HEAD")
    oid = head.stdout.decode("ascii", "replace").strip()
    branch = _git(path, "symbolic-ref", "--quiet", "--short", "HEAD")
    config = _git(path, "config", "--local", "--no-includes", "--null", "--get-regexp", r"^remote\..*\.url$")
    if config.returncode not in (0, 1):
        raise PreservationError("A checkout Git config could not be read")
    remotes = []
    for field in config.stdout.split(b"\0"):
        if not field:
            continue
        key, _, value = field.decode("utf-8", "replace").partition("\n")
        remotes.append({"name": key[7:-4], "identity": repository_remote(value),
                        "configuration": "network" if repository_remote(value) else "unmatched_format"})
    return _observation(
        "current_checkout", str(path), remotes=sorted(remotes, key=lambda r: (r["name"], r["identity"] or "")),
        head=oid if OID.fullmatch(oid) else None,
        branch=branch.stdout.decode("utf-8", "replace").strip() if not branch.returncode else None,
        documents=_documentation(path), source={"locator": str(path / ".git"), "marker": marker},
    )


def _scan_root(root: Path) -> tuple[list, dict]:
    repositories, issues, workspaces = [], [], []
    excluded = {"directory_policy": 0, "depth_limit": 0, "symlinks": 0}
    report = {"path": str(root), "status": "available", "issues": issues, "excluded": excluded,
              "workspace_directories": workspaces}
    try:
        with _directory(root):
            pass
    except OSError as exc:
        report.update(status="unavailable", error_code=exc.errno)
        return repositories, report

    def on_error(err: OSError) -> None:
        issues.append({"path": os.fsdecode(err.filename or root), "reason": "unreadable", "error_code": err.errno})

    for path, dirs, files in os.walk(root, followlinks=False, onerror=on_error):
        current = Path(path)
        depth = len(current.relative_to(root).parts)
        if ".git" in dirs or ".git" in files:
            try:
                mode = (current / ".git").lstat().st_mode
                repo = None
                if stat.S_ISDIR(mode) or stat.S_ISREG(mode):
                    repo = _checkout(current, "directory" if stat.S_ISDIR(mode) else "gitfile")
                if repo:
                    repositories.append(repo)
                else:
                    issues.append({"path": path, "reason": "unverified_git_marker"})
            except (OSError, PreservationError, subprocess.TimeoutExpired):
                issues.append({"path": path, "reason": "repository_metadata_unavailable"})
        elif depth == 1:
            workspaces.append({"path": path, "documents": _documentation(current)})
        descend = []
        for name in sorted(dirs):
            if name in PRUNED:
                excluded["directory_policy"] += 1
            elif (current / name).is_symlink():
                excluded["symlinks"] += 1
            elif depth == MAX_DEPTH:
                excluded["depth_limit"] += 1
            else:
                descend.append(name)
        dirs[:] = descend
    report["issues"].sort(key=lambda row: (row["path"], row["reason"]))
    return repositories, report


def _read_evidence(path: Path) -> bytes:
    with _directory(path.parent) as fd, _regular(fd, path.name) as stream:
        return stream.read()


def _historical_inventory(path: Path) -> tuple[list, dict]:
    raw = _read_evidence(path)
    source = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}
    records = []
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    required = {"absolute_path", "origin", "head", "branch", "valid_worktree"}
    if not required <= set(rows.fieldnames or ()):
        raise PreservationError("Unsupported historical repository inventory")
    omitted = 0
    for row in rows:
        locator = absolute_locator(row["absolute_path"])
        if row["valid_worktree"] != "YES" or not locator:
            omitted += 1
            continue
        remote = repository_remote(row["origin"])
        records.append(_observation(
            "historical_inventory", locator,
            remotes=[{"name": "origin", "identity": remote,
                      "configuration": "network" if remote else "unmatched_format"}] if row["origin"] else [],
            head=row["head"] if OID.fullmatch(row["head"] or "") else None,
            branch=row["branch"] or None, documents=[],
            source={**source, "csv_line": rows.line_num},
        ))
    return records, {**source, "accepted_rows": len(records), "omitted_rows": omitted}


def _registry(paths: list[Path]) -> tuple[list, list]:
    import json

    validators = load_validators(names=("entity",))
    entities = {}
    sources = []
    for path in paths:
        raw = _read_evidence(path)
        identity = hashlib.sha256(raw).hexdigest()
        sources.append({"path": str(path), "sha256": identity})
        for line, value in enumerate(raw.splitlines(), 1):
            row = json.loads(value)
            validate_record(validators["entity"], row, "supplied entity registry")
            key = row["entity_id"]
            if key in entities and entities[key]["entity"] != row:
                raise PreservationError("Conflicting governed entity declarations")
            entry = entities.setdefault(key, {"entity": row, "sources": []})
            entry["sources"].append({"registry_sha256": identity, "line": line})
    return [entities[key] for key in sorted(entities)], sources


def inventory(roots: list, historical: list = (), registries: list = (), context_documents: list = ()) -> dict:
    """Freeze repository facts plus human-supplied entity evidence for replay."""
    checkouts, root_reports, historical_sources, documents = [], [], [], []
    for root in sorted({_absolute(value) for value in roots}):
        rows, report = _scan_root(root)
        checkouts.extend(rows)
        root_reports.append(report)
    for path in sorted({_absolute(value) for value in historical}):
        rows, report = _historical_inventory(path)
        checkouts.extend(rows)
        historical_sources.append(report)
    for path in sorted({_absolute(value) for value in context_documents}):
        raw = _read_evidence(path)
        documents.append({"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                          "basis": "architecture_or_registry_review"})
    entities, registry_sources = _registry(sorted({_absolute(value) for value in registries}))
    rows = {item["evidence_id"]: item for item in checkouts}
    return {
        "schema_id": SCHEMA, "discovery_policy": {"max_depth": MAX_DEPTH, "pruned_names": sorted(PRUNED)},
        "roots": root_reports, "historical_sources": historical_sources,
        "repository_observations": [rows[key] for key in sorted(rows)],
        "registry_sources": registry_sources, "registry_entities": entities,
        "context_documents": documents,
    }
