"""Bounded extraction of artifact observations from preserved Codex records."""

from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
import re
import shlex

from cics.attribution.codex_rules import EvidenceIndex, _runtime_path
from cics.attribution.repository_evidence import OID
from cics.ingestion.codex_records import derived_id


VERSION = "1.0.1"
FILE_SUFFIXES = (
    "md|rst|txt|py|sh|js|jsx|ts|tsx|html|css|yaml|yml|jsonl?|toml|ini|conf|cfg|"
    "sql|csv|tsv|xml|c|cpp|h|hpp|rs|go|java|rb|lua|ps1|lock|log|pdf|png|jpe?g|svg|"
    "gif|webp|mp3|wav|flac|mp4|mkv|webm|zip|tar|gz|xz|zst|7z|gguf|safetensors|"
    "parquet|npy|onnx|bin|sha256"
)
TEXT_PATH = re.compile(
    rf"(?<![\w:/@])(?:\.?/)?(?:[\w.~-]+/)*[\w.~-]+\.(?:{FILE_SUFFIXES})\b"
    r"|(?<![\w./])(?:README|Makefile|Dockerfile|LICENSE|SHA256SUMS|AGENTS\.md)\b",
    re.I,
)
ARTIFACT_WORDS = re.compile(
    r"\b(?:artifact|deliverable|report|runbook|manifest|archive|dataset|document|"
    r"config(?:uration)?|patch|image|audio|video|test suite)s?\b", re.I
)
USER_REQUEST = re.compile(r"\b(?:please|can you|you should|must|need to|i want)\b|"
                          r"^\s*(?:create|write|add|update|delete|rename|move|save|generate|verify)\b", re.I)
PROPOSAL = re.compile(r"\b(?:propos(?:e|ed)|i(?:'ll| will| would)|plan to|could create|recommend)\b", re.I)
COMPLETE = re.compile(
    r"\b(?:i (?:created|wrote|updated|saved|generated|deleted|verified|committed)|"
    r"(?:was|were|has been|have been|successfully) (?:created|written|updated|saved|"
    r"generated|deleted|verified|committed)|completed|implemented)\b", re.I,
)
OPEN = re.compile(
    r"\b(?:todo|unresolved|missing|not yet|still need|left incomplete|pending)\b|"
    r"\b(?:not|never) (?:been )?(?:created|written|updated|generated|deleted|"
    r"committed|verified|completed|implemented)\b", re.I,
)
TEXT_ACTIONS = (
    ("delete", re.compile(r"\b(?:delet\w*|remov\w*)\b", re.I)),
    ("relocate", re.compile(r"\b(?:renam\w*|relocat\w*|mov(?:e|ed|ing))\b", re.I)),
    ("modify", re.compile(r"\b(?:updat\w*|modif\w*|edit\w*|revis\w*)\b", re.I)),
    ("create", re.compile(r"\b(?:creat\w*|writ(?:e|es|ing|ten)|wrote|generat\w*|"
                         r"save[ds]?|produc\w*|add(?:ed|ing)?)\b", re.I)),
)
SUPERSESSION = re.compile(r"\b(?:superseded|supersedes|replacement for|replaced by)\b", re.I)
AUTHORIZATION = re.compile(
    r"^\s*(?:(?:i\s+)?authoriz(?:e|ing)(?:\s+you\s+to)?|you are authorized to|"
    r"(?:i\s+)?approve\s+(?:the\s+)?)\s*(?:creat\w*|writ\w*|edit\w*|"
    r"modif\w*|updat\w*|delet\w*|renam\w*|mov\w*)\b", re.I,
)
PATCH_HEADER = re.compile(r"^\*\*\* (Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)
GIT_COMMIT = re.compile(r"^\[[^\]\r\n]+? ([0-9a-f]{7,64})\](?: |$)", re.M)
HASH_LINE = re.compile(r"^([0-9a-f]{64}) [ *](.+)$")
REPOSITORY_SCOPES = frozenset({
    "working_context", "prior_working_context", "development_activity", "repository_inspection",
    "observed_execution_environment", "requested_activity",
})


def mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def artifact_path(value: object) -> str | None:
    if not isinstance(value, str) or not value or len(value) > 4096:
        return None
    if value.startswith("file:") or value.startswith("/"):
        result = _runtime_path(value)
    elif "://" not in value and not any(char in value for char in ("\\", "*", "?", "$", "~")):
        path = PurePosixPath(value)
        result = str(path) if ".." not in path.parts else None
    else:
        result = None
    if (not result or result in {".", "/"} or any(ord(char) < 32 for char in result)
            or any(part in {".git", ".aws", ".ssh", ".codex"} for part in PurePosixPath(result).parts)):
        return None
    name = PurePosixPath(result).name
    if name in {".env", "id_rsa", "id_ed25519", "credentials", ".netrc"} or name.startswith(".env."):
        return None
    return result


def _path_tokens(argument: str) -> str | None:
    if argument.startswith("-") or argument in {"HEAD", "origin", "main", "master"}:
        return None
    return artifact_path(argument)


def _shell_body(value: object) -> str | None:
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        if len(value) == 3 and PurePosixPath(value[0]).name in {"bash", "sh", "zsh"} and value[1] in {"-c", "-lc", "-cl"}:
            return value[2]
    return value if isinstance(value, str) else None


def _simple_command(value: object) -> list[str]:
    body = _shell_body(value)
    if body is None and isinstance(value, list) and all(isinstance(x, str) for x in value):
        return value
    value = body
    if (not isinstance(value, str) or len(value) > 8192
            or re.search(r"[\n\r;&|<>`$]", value)):
        return []
    try:
        return shlex.split(value)
    except ValueError:
        return []


def _artifact_kind(path: str | None) -> str:
    if not path:
        return "unnamed"
    ext = PurePosixPath(path).suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".mp4", ".mkv", ".webm", ".mp3", ".wav", ".flac"}:
        return "media"
    if ext in {".zip", ".tar", ".gz", ".xz", ".zst", ".7z"}:
        return "archive"
    if ext in {".gguf", ".onnx", ".safetensors", ".parquet", ".npy"}:
        return "model_or_data"
    if ext in {".md", ".rst", ".pdf", ".txt"}:
        return "documentation_or_text"
    if "test" in PurePosixPath(path).parts or PurePosixPath(path).name.startswith("test_"):
        return "test"
    if ext in {".yaml", ".yml", ".json", ".jsonl", ".ini", ".toml", ".cfg", ".conf"}:
        return "configuration_or_manifest"
    if ext in {".py", ".sh", ".js", ".jsx", ".ts", ".tsx", ".c", ".cpp", ".h", ".rs", ".go", ".sql", ".lua"}:
        return "source_code"
    return "other"


def _observation(kind: str, pointer: str, path: str | None = None, **details) -> dict:
    return {"kind": kind, "pointer": pointer, "native_path": path, **details}


def _message_observations(message: dict) -> list[dict]:
    role = message["role"]
    if role not in {"assistant", "user"}:
        return []
    observations = []
    text = message["content"]
    for line_no, line in enumerate(text.split("\n"), 1):
        paths = list(dict.fromkeys(
            value for match in TEXT_PATH.finditer(line) if (value := artifact_path(match.group()))
        ))
        if not paths and not ARTIFACT_WORDS.search(line):
            continue
        if role == "user" and AUTHORIZATION.search(line) and paths:
            kind = "authorization_declared"
        elif role == "user" and USER_REQUEST.search(line):
            kind = "requested"
        elif OPEN.search(line):
            kind = "unresolved"
        elif SUPERSESSION.search(line):
            kind = "supersession_reported"
        elif role == "assistant" and COMPLETE.search(line):
            kind = "reported_complete"
        elif role == "assistant" and PROPOSAL.search(line):
            kind = "proposed"
        else:
            kind = "discussed"
        for path in paths or [None]:
            action = next((kind for kind, pattern in TEXT_ACTIONS if pattern.search(line)), None)
            observations.append(_observation(
                kind, f"canonical_message:content:line:{line_no}", path,
                basis="bounded_text_pattern", role=role, message_id=message["message_id"],
                text_action=action,
            ))
    return observations


def _changes(payload: dict, pointer: str, success: bool | None) -> list[dict]:
    out = []
    for name, raw in sorted(mapping(payload.get("changes")).items()):
        path = artifact_path(name)
        if not path:
            continue
        item = mapping(raw)
        kind = {"add": "created", "update": "modified", "delete": "deleted"}.get(item.get("type"))
        field = pointer + "/changes/" + name.replace("~", "~0").replace("/", "~1")
        facts = {"basis": "native_file_change", "observed_success": success,
                 "native_change_type": item.get("type")}
        target = artifact_path(item.get("move_path"))
        if target:
            facts["destination"] = target
        if isinstance(item.get("content"), str) and item.get("type") in {"add", "delete"}:
            try:
                content = item["content"].encode("utf-8")
            except UnicodeEncodeError:
                content = None
            if content is not None:
                facts["checksum"] = {"algorithm": "sha256", "hex": hashlib.sha256(content).hexdigest(),
                                     "basis": f"native_{item['type']}_content_utf8"}
        out.append(_observation(kind if success is True and kind else "attempted", field, path, **facts))
    return out


def _output_paths(argv: list[str], *, start: int = 1) -> list[str]:
    return list(dict.fromkeys(
        path for value in argv[start:] if (path := _path_tokens(value))
        and (value.startswith("/") or "/" in value or "." in value or TEXT_PATH.fullmatch(value))
    ))


def _commands(value: object, cwd: str | None, pointer: str, *, completed: bool | None,
              stdout: object = None) -> list[dict]:
    argv = _simple_command(value)
    if not argv or not argv[0]:
        body = _shell_body(value)
        # A single literal output redirect contributes a target hypothesis.
        # Compound and dynamically constructed shell commands remain opaque.
        if (body and len(body) <= 8192 and not re.search(r"[\n\r;&|<`$]", body)
                and (redirect := re.search(r"\s(>{1,2})\s*([^>]+)$", body))
                and ">" not in body[:redirect.start()]):
            try:
                target = shlex.split(redirect[2])
            except ValueError:
                target = []
            if len(target) == 1 and (path := _path_tokens(target[0])) and path != "/dev/null":
                return [_observation("attempted", pointer, path, basis="literal_output_redirect",
                                     cwd=cwd, observed_success=completed, operation="shell_output_redirect")]
        return []
    name = PurePosixPath(argv[0]).name
    output = stdout if isinstance(stdout, str) else ""
    qualification = {"basis": "native_command", "cwd": cwd, "observed_success": completed}
    def emit(stage, path=None, **extra):
        return _observation(stage, pointer, path, **{**qualification, **extra})

    if name == "git":
        if argv[1:2] == ["-C"] and len(argv) > 3:
            qualification["cwd"] = cwd = _runtime_path(argv[2])
            argv = [argv[0], *argv[3:]]
        operation = argv[1] if len(argv) > 1 else ""
        if operation == "commit":
            match = GIT_COMMIT.search(output) if completed else None
            return [emit("commit_reported" if match else "attempted", revision=match.group(1) if match else None,
                         operation="git_commit")]
        if operation in {"push", "add"}:
            targets = _output_paths(argv, start=2)
            return [emit("attempted", path, operation=f"git_{operation}") for path in targets or [None]]
        if operation == "status" and completed and any(token in {"--porcelain", "--porcelain=v1", "--short", "-s"} for token in argv):
            facts = []
            for line in output.splitlines():
                match = re.fullmatch(r"([ MADRCUT?!][ MADRCUT?!]) (.+)", line)
                if match and match[1][0] in "MADRC" and '"' not in match[2] and " -> " not in match[2]:
                    if path := artifact_path(match[2]):
                        facts.append(emit("staged", path, basis="native_git_porcelain_index"))
            return facts
        if operation in {"show", "rev-parse"} and len(argv) == 3 and ":" in argv[2]:
            revision, target = argv[2].split(":", 1)
            if OID.fullmatch(revision) and (path := artifact_path(target)) and not path.startswith("/"):
                proof = {"revision": revision, "operation": "git_tree_reference"}
                if operation == "rev-parse" and completed and OID.fullmatch(output.strip()):
                    proof["git_oid"] = output.strip()
                return [emit("inspected", path, **proof)]
        if operation == "hash-object" and len(argv) == 3 and (path := _path_tokens(argv[2])):
            proof = {"git_oid": output.strip()} if completed and OID.fullmatch(output.strip()) else {}
            return [emit("inspected" if completed else "attempted", path, operation="git_hash_object", **proof)]
        if operation in {"rm", "mv"}:
            paths = _output_paths(argv, start=2)
            return [
                emit("attempted", path, operation=f"git_{operation}",
                     destination=paths[1] if operation == "mv" and pos == 0 and len(paths) == 2 else None)
                for pos, path in enumerate(paths)
            ]
        return []

    if name == "sha256sum":
        paths = _output_paths(argv)
        results = []
        for line in output.splitlines() if completed else ():
            if (match := HASH_LINE.fullmatch(line)) and (path := artifact_path(match[2])) in paths:
                results.append(emit("checksum_recorded", path, checksum={
                    "algorithm": "sha256", "hex": match[1], "basis": "observed_sha256sum_stdout",
                }))
        return results or [emit("inspected" if completed else "attempted", path, operation="sha256sum")
                           for path in paths]
    read_tools = {"cat", "head", "tail", "stat", "file", "ls", "readlink", "wc"}
    write_tools = {"cp", "mv", "rm", "touch", "mkdir", "install", "tee", "tar", "zip", "unzip"}
    if name in read_tools or name in write_tools:
        paths = _output_paths(argv)
        return [
            emit("inspected" if name in read_tools and completed else "attempted", path, operation=name,
                 destination=paths[1] if name in {"cp", "mv"} and pos == 0 and len(paths) == 2 else None)
            for pos, path in enumerate(paths)
        ]
    return []


def extract(event: dict, raw: dict, message: dict | None) -> list[dict]:
    payload = mapping(raw.get("payload"))
    nested = mapping(payload.get("item"))
    subtype = event.get("native_subtype")
    facts = _message_observations(message) if message else []
    if subtype == "patch_apply_end":
        result = payload.get("success")
        facts.extend(_changes(payload, "/payload", result if type(result) is bool else None))
    if nested.get("type") == "FileChange":
        state = nested.get("status")
        success = True if state in {"completed", "success", "Completed", "Success"} else (
            False if state in {"failed", "declined", "Failed", "Declined"} else None
        )
        facts.extend(_changes(nested, "/payload/item", success))
    if nested.get("type") == "CommandExecution":
        output = nested.get("stdout") if isinstance(nested.get("stdout"), str) else nested.get("aggregated_output")
        code = nested.get("exit_code")
        found = _commands(nested.get("command"), _runtime_path(nested.get("cwd")), "/payload/item",
                          completed=code == 0 if type(code) is int else None, stdout=output)
        for item in found:
            item["exit_code"] = code if type(code) is int else None
        facts.extend(found)
    if subtype in {"custom_tool_call", "function_call"} and payload.get("name") == "apply_patch":
        patch = payload.get("input")
        if not isinstance(patch, str) and isinstance(payload.get("arguments"), str):
            try:
                patch = mapping(json.loads(payload["arguments"])).get("patch")
            except (ValueError, RecursionError):
                patch = None
        if isinstance(patch, str):
            for match in PATCH_HEADER.finditer(patch):
                op, name = match.groups()
                if path := artifact_path(name):
                    facts.append(_observation("attempted", "/payload", path,
                                              basis="native_patch_request", operation=op))
    if subtype == "function_call" and payload.get("name") in {"exec_command", "shell_command"}:
        try:
            arguments = mapping(json.loads(payload.get("arguments", "")))
        except (ValueError, TypeError, RecursionError):
            arguments = {}
        facts.extend(_commands(arguments.get("cmd"), _runtime_path(arguments.get("workdir")),
                               "/payload/arguments", completed=None))
    if nested.get("type") == "ImageView" and (path := artifact_path(nested.get("path"))):
        facts.append(_observation("inspected", "/payload/item/path", path, basis="native_image_view"))
    if event.get("approval", {}).get("evidence") == "escalation_requested":
        facts.append(_observation("escalation_requested", "/payload/arguments", basis="normalized_scope"))
    if event.get("kind") == "approval_response":
        facts.append(_observation("authorization_scope_unresolved", "/payload", basis="native_decision_observation"))
    return facts


class Locator:
    def __init__(self, frozen: dict):
        self.index = EvidenceIndex(frozen)

    def identify(self, event: dict, fact: dict, attributions: list[dict]) -> dict:
        path = fact["native_path"]
        cwd = fact.get("cwd")
        target = path
        if path and not path.startswith("/") and cwd:
            target = artifact_path(str(PurePosixPath(cwd, path)))
        target = target if (target and target.startswith("/")) else None
        path_source = target or (cwd if cwd and cwd.startswith("/") else None)
        matches = self.index.matching_path(path_source) if path_source else []
        compatible = {row["repository_id"] for row in matches}
        attribution_matches = [row for row in attributions if row["relationship"] in REPOSITORY_SCOPES
                               and row["repository_id"]]
        basis = "exact_or_containing_frozen_path" if matches else None
        if len(compatible) > 1:
            exact = {row["repository_id"] for row in attribution_matches
                     if row["status"] == "corroborated" and row["repository_id"] in compatible
                     and row["relationship"] != "prior_working_context"}
            if len(exact) == 1:
                compatible = exact
        if not target and not matches:
            compatible = {row["repository_id"] for row in attribution_matches
                          if row["status"] in {"corroborated", "provisional"}}
            if compatible:
                basis = "phase_32c_context_hypothesis"
        repo = next(iter(compatible)) if len(compatible) == 1 else None
        relative = None
        if repo and target:
            for match in matches:
                if match["repository_id"] == repo:
                    relative = str(PurePosixPath(target).relative_to(match["path"]))
                    relative = relative if relative != "." else None
                    break
        elif repo and path and not path.startswith("/"):
            relative = path
        if repo and relative and basis != "phase_32c_context_hypothesis":
            subject = ["repository_path", repo, relative]
        elif path:
            subject = ["snapshot_path", event["document_id"], target or path]
        else:
            subject = ["unlocated", event["record_id"], fact["pointer"], fact.get("revision"), fact["kind"]]
        return {
            "candidate_id": derived_id("codex_artifact_candidate", subject),
            "identity_basis": subject[0], "repository_id": repo,
            "candidate_repository_ids": sorted(compatible),
            "repository_relative_path": relative, "historical_absolute_path": target,
            "native_path": path, "repository_binding_basis": basis if repo else None,
            "attribution_ids": [r["attribution_id"] for r in attribution_matches],
            "repository_observation_ids": [r["evidence_id"] for r in matches],
            "artifact_kind": _artifact_kind(path),
        }


def record_operations(event: dict, native: dict, message: dict | None, attributions: list[dict],
                      locator: Locator) -> list[dict]:
    facts = extract(event, native, message)
    results = []
    for ordinal, fact in enumerate(facts):
        identity = locator.identify(event, fact, attributions)
        destination = None
        if fact.get("destination"):
            destination = locator.identify(event, {**fact, "native_path": fact["destination"]}, attributions)
        results.append({
            "_key": ordinal,
            "operation_id": derived_id("codex_artifact_operation", [VERSION, event["record_id"], ordinal]),
            "source_record_id": event["record_id"], "source_snapshot_document_id": event["document_id"],
            "source": event["provenance"], "native_timestamp": event.get("timestamp"),
            "observation": fact, "artifact": identity, "destination_candidate": destination,
        })
    return results
