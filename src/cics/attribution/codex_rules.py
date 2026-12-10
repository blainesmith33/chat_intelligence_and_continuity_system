"""Versioned, evidence-only Codex repository and project attribution rules."""

from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath
import re
import shlex
from urllib.parse import unquote, urlsplit

from cics.ingestion.codex_records import derived_id

from .repository_evidence import OID, absolute_locator, alias_key, repository_key, repository_remote


VERSION = "1.0.1"
STATUSES = (
    "corroborated", "provisional", "ambiguous", "conflicting", "unregistered_project_candidate",
    "insufficient_evidence", "unattributed_activity",
)
SCOPE_LABELS = {
    "primary development project": "primary_development_activity",
    "secondary development project": "secondary_development_activity",
    "dependency project": "dependency_interaction",
    "integration project": "cross_project_integration",
    "project": "project_reference",
}
GIT_READ = {"branch", "diff", "log", "ls-files", "remote", "rev-parse", "show", "status"}
GIT_CHANGE = {"add", "apply", "commit", "merge", "mv", "rebase", "restore", "rm", "switch"}
PATH_MARKERS = {"repositories", "repos", "project_repositories"}
REMOTE_IN_TEXT = re.compile(r"(?:https?://|ssh://|git@)[^\s`<>\x22\x27]+")
EXPLICIT_SCOPE = re.compile(
    r"^(primary development project|secondary development project|dependency project|integration project|project)"
    r"\s*:\s*([^\r\n]{1,160})$", re.IGNORECASE | re.MULTILINE
)


def _object(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _path_root(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip("/") + "/")


def _signal(event: dict, kind: str, value: str | None, pointer: str,
            relation: str, *, note: str | None = None) -> dict | None:
    if not value:
        return None
    signal = {
        "kind": kind, "value": value, "record_id": event["record_id"],
        "source": event["provenance"], "pointer": pointer, "relationship": relation,
    }
    if note:
        signal["qualification"] = note
    return signal


def _runtime_path(value: object) -> str | None:
    if isinstance(value, str) and value.startswith("file:"):
        try:
            parsed = urlsplit(value)
            if parsed.netloc not in ("", "localhost") or parsed.query or parsed.fragment:
                return None
            return absolute_locator(unquote(parsed.path, encoding="utf-8", errors="strict"))
        except (ValueError, UnicodeError):
            return None
    return absolute_locator(value)


def _git_command(command: object) -> tuple[str | None, list[str]]:
    """Recognize one simple Git invocation as data. Never execute the command."""
    if isinstance(command, list) and len(command) == 3 and all(isinstance(token, str) for token in command):
        shell, flags, body = command
        if PurePosixPath(shell).name in {"bash", "sh", "zsh"} and flags in {"-c", "-lc", "-cl"}:
            command = body
    if not isinstance(command, str) or len(command) > 8192 or re.search(r"[\n\r;&|<>`$]", command):
        return None, []
    try:
        tokens = shlex.split(command)
    except ValueError:
        return None, []
    if not tokens or tokens[0] not in ("git", "/usr/bin/git"):
        return None, []
    if len(tokens) > 3 and tokens[1] == "-C":
        explicit = absolute_locator(tokens[2])
        return (explicit, tokens[3:]) if explicit else (None, [])
    if tokens[1:2] and not tokens[1].startswith("-"):
        return None, tokens[1:]
    return None, []


def _command_signals(event: dict, item: dict, prefix: str, *, request: bool = False) -> list[dict]:
    explicit, argv = _git_command(item.get("command", item.get("cmd")))
    relation = "requested_activity" if request else "observed_execution_environment"
    if argv and not request:
        if argv[0] in GIT_READ:
            relation = "repository_inspection"
        elif argv[0] in GIT_CHANGE:
            relation = "development_activity"
        elif argv[0] == "submodule":
            relation = "dependency_interaction"
    pointer = prefix + ("/command" if "command" in item else "/cmd")
    directory = prefix + ("/cwd" if "cwd" in item else "/workdir")
    location = _runtime_path(item.get("cwd", item.get("workdir")))
    signals = [_signal(event, "git_command_path" if explicit else "execution_cwd",
                       explicit or location, pointer if explicit else directory, relation)]
    if not request and not (explicit or location):
        signals.append(_signal(event, "execution_location_unresolved", "unresolved", directory, relation))
    if not request and item.get("exit_code") == 0:
        field = "stdout" if isinstance(item.get("stdout"), str) else "aggregated_output"
        value = item.get(field)
        if isinstance(value, str):
            value = value.strip()
            if argv == ["remote", "get-url", "origin"]:
                signals.append(_signal(event, "observed_git_remote", repository_remote(value),
                                       prefix + "/" + field, relation))
            if argv == ["rev-parse", "HEAD"] and OID.fullmatch(value):
                signals.append(_signal(event, "revision", value, prefix + "/" + field, relation))
    return [signal for signal in signals if signal]


def _record_signals(event: dict, raw: dict, message: dict | None, index: EvidenceIndex) -> list[dict]:
    typ = event.get("native_type")
    subtype = event.get("native_subtype")
    payload = _object(raw.get("payload"))
    item = _object(payload.get("item"))
    signals = []
    if typ in {"session_meta", "turn_context"}:
        signals.append(_signal(event, "declared_cwd", absolute_locator(payload.get("cwd")),
                               "/payload/cwd", "working_context"))
        for field in ("workspace_roots", "runtime_workspace_roots"):
            roots = payload.get(field)
            if isinstance(roots, list):
                signals.extend(_signal(event, "workspace_root", absolute_locator(path),
                                       f"/payload/{field}/{pos}", "workspace_context")
                               for pos, path in enumerate(roots))
    if typ == "session_meta":
        git = _object(payload.get("git"))
        signals.append(_signal(event, "declared_git_remote", repository_remote(git.get("repository_url")),
                               "/payload/git/repository_url", "working_context"))
        oid = git.get("commit_hash")
        if isinstance(oid, str) and OID.fullmatch(oid):
            signals.append(_signal(event, "revision", oid, "/payload/git/commit_hash", "working_context"))
        branch = git.get("branch")
        if isinstance(branch, str) and re.fullmatch(r"[A-Za-z0-9_./-]{1,180}", branch):
            signals.append(_signal(event, "branch", branch, "/payload/git/branch", "working_context"))
    if subtype == "item_completed" and item.get("type") == "CommandExecution":
        signals.extend(_command_signals(event, item, "/payload/item"))
    if subtype == "function_call" and isinstance(payload.get("arguments"), str):
        # Parse only known structured tool arguments. The job never runs a historical command.
        import json
        try:
            args = _object(json.loads(payload["arguments"]))
        except (ValueError, RecursionError):
            args = {}
        if payload.get("name") in {"exec_command", "shell_command"}:
            signals.extend(_command_signals(event, args, "/payload/arguments", request=True))
        if payload.get("name") in {"parallel", "multi_tool_use.parallel"} and isinstance(args.get("tool_uses"), list):
            for pos, entry in enumerate(args["tool_uses"]):
                entry = _object(entry)
                if entry.get("recipient_name") in {"functions.exec_command", "functions.shell_command",
                                                    "exec_command", "shell_command"}:
                    signals.extend(_command_signals(event, _object(entry.get("parameters")),
                                                   f"/payload/arguments/tool_uses/{pos}/parameters", request=True))
    if subtype == "patch_apply_end" or (subtype == "item_completed" and item.get("type") == "FileChange"):
        changes = _object((item if item else payload).get("changes"))
        pointer = "/payload/item/changes" if item else "/payload/changes"
        for value in sorted(changes):
            # Relative paths stay tied to the native record. No current filesystem join.
            path = _runtime_path(value)
            relative = isinstance(value, str) and value and not path and ".." not in value.split("/")
            if path or relative:
                escaped = value.replace("~", "~0").replace("/", "~1")
                signals.append(_signal(event, "changed_file" if path else "relative_activity_path",
                                       path or value, f"{pointer}/{escaped}", "development_activity"))
    if message and message["role"] in {"user", "assistant"}:
        content = message["content"]
        for match in REMOTE_IN_TEXT.finditer(content):
            token = match.group().rstrip(".,:;)]}")
            remote = repository_remote(token)
            if remote and (
                remote in index.origins or token.endswith(".git")
                or remote.startswith(("github.com/", "gitlab.com/", "bitbucket.org/"))
                and remote.count("/") == 2
            ):
                signals.append(_signal(event, "mentioned_remote", remote, "canonical_message:content",
                                       "project_reference", note=message["role"]))
        if message["role"] == "user":
            for match in EXPLICIT_SCOPE.finditer(content):
                label, value = match.groups()
                signals.append(_signal(event, "named_scope", alias_key(value), "canonical_message:content",
                                       SCOPE_LABELS[label.casefold()], note="declared_intent"))
        # Match declared aliases, repository names, and README aliases as references only.
        names = index.mentioned_names(content)
        signals.extend(_signal(event, "mentioned_alias", name, "canonical_message:content",
                               "project_reference", note=message["role"]) for name in names)
    distinct = {}
    for signal in signals:
        if signal:
            key = (signal["kind"], signal["value"], signal["pointer"], signal["relationship"])
            distinct[key] = signal
    return list(distinct.values())


class EvidenceIndex:
    def __init__(self, inventory: dict):
        paths = defaultdict(list)
        self.repositories = defaultdict(list)
        self.origins = defaultdict(set)
        self.revisions = defaultdict(set)
        self.repository_aliases = defaultdict(set)
        self.entity_aliases = defaultdict(set)
        self.repo_entities = defaultdict(set)
        self.entity_evidence = {}
        self.roots = [root["path"] for root in inventory["roots"]]
        for row in inventory["repository_observations"]:
            key = row["repository_id"]
            paths[row["path"]].append(row)
            self.repositories[key].append(row)
            for origin in row["origin_candidates"]:
                self.origins[origin].add(repository_key(origin))
            if row["head"]:
                self.revisions[row["head"]].add(key)
            for alias in row["aliases"]:
                if label := alias_key(alias):
                    self.repository_aliases[label].add(key)
        self.paths = dict(paths)
        for row in inventory["registry_entities"]:
            entity = row["entity"]
            key = entity["entity_id"]
            self.entity_evidence[key] = row
            for alias in [entity["canonical_name"], *entity.get("aliases", [])]:
                self.entity_aliases[alias_key(alias)].add(key)
            for ref in entity["evidence_refs"]:
                if ref["ref_type"] != "repository":
                    continue
                remote = repository_remote(ref["ref"])
                path = absolute_locator(ref["ref"])
                if remote:
                    self.repo_entities[repository_key(remote)].add(key)
                if path:
                    for match in self.paths.get(path, ()):
                        self.repo_entities[match["repository_id"]].add(key)
        # Normalize only isolated known names. Bare short or generic names need
        # an explicit Project: declaration, where ambiguity is still retained.
        names = {name for name in set(self.repository_aliases) | set(self.entity_aliases)
                 if len(name) >= 5 and (" " in name or len(name) >= 8)}
        self._mentions = re.compile(
            r"(?<![\w])(?:" + "|".join(map(re.escape, sorted(names, key=lambda x: (-len(x), x))))
            + r")(?![\w])"
        ) if names else None

    def mentioned_names(self, content: str) -> list[str]:
        if not self._mentions:
            return []
        return sorted({match.group() for match in self._mentions.finditer(alias_key(content))})

    def matching_path(self, value: str) -> list:
        # Longest matching repository boundary handles nested checkouts.
        for path in (PurePosixPath(value), *PurePosixPath(value).parents):
            if str(path) in self.paths:
                return self.paths[str(path)]
        return []

    def locator_hint(self, path: str) -> tuple[str, str] | None:
        for root in sorted(self.roots, key=lambda value: (-len(value), value)):
            if path != root and _path_root(path, root):
                name = PurePosixPath(path).relative_to(root).parts[0]
                return str(PurePosixPath(root) / name), name
        parts = PurePosixPath(path).parts
        for pos in range(len(parts) - 2, -1, -1):
            if parts[pos].casefold() in PATH_MARKERS:
                return str(PurePosixPath(*parts[:pos + 2])), parts[pos + 1]
        return None

    def bindings(self, repo: str | None) -> tuple[list, list]:
        entities = [self.entity_evidence[key] for key in sorted(self.repo_entities[repo])]
        return ([item for item in entities if item["entity"]["entity_type"] == "formal_project"],
                [item for item in entities if item["entity"]["entity_type"] in {
                    "corpus_section", "non_project_corpus", "archive_bucket", "infrastructure_component",
                }])

    def observations(self, key: str) -> list:
        return [row["evidence_id"] for row in self.repositories.get(key, ())]


def _targets(index: EvidenceIndex, signal: dict) -> list[tuple]:
    kind, value = signal["kind"], signal["value"]
    if kind in {"declared_git_remote", "observed_git_remote", "mentioned_remote"}:
        repo = repository_key(value)
        evidence = index.observations(repo)
        return [(repo, None, None if evidence else ["remote", value],
                 "exact_network_origin" if evidence else "unavailable_network_origin", evidence)]
    if kind == "revision":
        return [(key, None, None, "matching_local_or_archived_revision", index.observations(key))
                for key in sorted(index.revisions.get(value, ()))]
    if kind in {"mentioned_alias", "named_scope"}:
        entities = sorted(index.entity_aliases.get(value, ()))
        repos = sorted(index.repository_aliases.get(value, ()))
        # An exact governed name can coexist with repositories of the same name.
        # Emit independently, preserving ambiguous name matches.
        return (
            [(None, key, None, "declared_entity_alias", []) for key in entities]
            + [(key, None, None, "repository_display_alias", index.observations(key)) for key in repos]
            or [(None, None, ["name", value], "unregistered_explicit_name", [])]
        )
    if kind in {"declared_cwd", "workspace_root", "execution_cwd", "git_command_path",
                "changed_file", "inherited_cwd"}:
        observations = index.matching_path(value)
        if observations:
            nested = str(PurePosixPath(value)) != observations[0]["path"]
            return [
                (key, None, None, "containing_repository_path" if nested else "exact_repository_path",
                 [row["evidence_id"] for row in observations if row["repository_id"] == key])
                for key in sorted({row["repository_id"] for row in observations})
            ]
        if hint := index.locator_hint(value):
            path, name = hint
            aliases = sorted(index.repository_aliases.get(alias_key(name), ()))
            return (
                [(key, None, None, "directory_name_hint", index.observations(key)) for key in aliases]
                or [(None, None, ["path", path], "unregistered_repository_path", [])]
            )
    return []


def _record_relationships(event: dict, signals: list[dict], index: EvidenceIndex) -> list[dict]:
    groups = defaultdict(list)
    for signal in signals:
        groups[signal["relationship"]].append(signal)
    if not groups:
        groups["unresolved_relationship"] = []
    results = []
    for relation, evidence in groups.items():
        matches = defaultdict(list)
        remote_repos = set()
        exact_paths = set()
        ambiguous_targets = set()
        for signal in evidence:
            if signal["kind"] == "revision":
                continue
            targets = _targets(index, signal)
            if signal["kind"] in {"declared_git_remote", "observed_git_remote"}:
                remote_repos.update(item[0] for item in targets)
            if signal["kind"] in {"declared_cwd", "execution_cwd", "git_command_path"}:
                exact_paths.update(item[0] for item in targets
                                   if item[3] in {"exact_repository_path", "containing_repository_path"})
            if len(targets) > 1:
                ambiguous_targets.update((repo, entity) for repo, entity, *_ in targets)
            for repo, entity, hint, basis, refs in targets:
                key = (repo, entity, tuple(hint) if hint else None)
                matches[key].append({"signal": signal, "match_basis": basis,
                                     "repository_observation_ids": refs})
        for signal in evidence:
            if signal["kind"] != "revision":
                continue
            for key in matches:
                if key[0] in index.revisions.get(signal["value"], ()):
                    exact = [
                        row["evidence_id"] for row in index.repositories[key[0]]
                        if row["head"] == signal["value"]
                    ]
                    matches[key].append({"signal": signal, "match_basis": "matching_observed_revision",
                                         "repository_observation_ids": exact})
        conflict = bool(remote_repos and exact_paths and remote_repos.isdisjoint(exact_paths))
        for (repo, entity, hint), supporting in matches.items():
            primary_remote = any(entry["match_basis"] == "exact_network_origin" and
                                 entry["signal"]["kind"] in {"declared_git_remote", "observed_git_remote"}
                                 for entry in supporting)
            status = "provisional"
            if conflict:
                status = "conflicting"
            elif (repo, entity) in ambiguous_targets and not primary_remote:
                status = "ambiguous"
            elif primary_remote:
                status = "corroborated"
            elif hint:
                status = "unregistered_project_candidate"
            candidates, domains = index.bindings(repo) if repo else ([], [])
            if entity:
                selected = index.entity_evidence[entity]
                if selected["entity"]["entity_type"] == "formal_project":
                    candidates = [selected]
                else:
                    domains = [selected]
            project = None
            if not candidates and not domains:
                project = derived_id("codex_project_candidate", list(hint) if hint else ["repository", repo])
            ids = [row["entity"]["entity_id"] for row in candidates]
            project_status = (
                "conflicting" if conflict else
                "ambiguous" if len(ids) > 1 or status == "ambiguous" else
                "corroborated" if ids and status == "corroborated" and
                candidates[0]["entity"]["authority_level"] == "authoritative" else
                "provisional" if ids else
                "unregistered_project_candidate" if project else "insufficient_evidence"
            )
            opposing = [
                entry for target, entries in matches.items() if conflict and target[0] != repo
                for entry in entries if entry["signal"]["kind"] in {
                    "declared_git_remote", "observed_git_remote", "declared_cwd",
                    "execution_cwd", "git_command_path",
                }
            ]
            decision = _decision(
                event, relation, status, repo, {"entity_ids": ids, "candidate_id": project,
                                               "status": project_status, "hint": hint},
                [row["entity"]["entity_id"] for row in domains], supporting, opposing, evidence,
            )
            if repo:
                observations = index.repositories.get(repo, ())
                decision["repository_availability"] = (
                    "current_checkout_observed" if any(row["kind"] == "current_checkout" for row in observations)
                    else "historical_inventory_only" if observations else "current_availability_unknown"
                )
            results.append(decision)
        if not matches:
            infra = any(signal["kind"] in {"execution_cwd", "git_command_path", "changed_file"}
                        and ("/project_data/" in signal["value"] or "/runtimes/" in signal["value"]
                             or _path_root(signal["value"], "/tmp")) for signal in evidence)
            observed_activity = relation in {"observed_execution_environment", "repository_inspection",
                                             "development_activity", "dependency_interaction"}
            status = "unattributed_activity" if observed_activity else "insufficient_evidence"
            results.append(_decision(
                event, "infrastructure_activity" if infra else relation, status, None,
                {"entity_ids": [], "candidate_id": None, "status": status, "hint": None},
                [], [], [], evidence,
            ))
    return results


def _decision(event: dict, relation: str, status: str, repo: str | None, project: dict,
              domains: list, supporting: list, opposing: list, observations: list) -> dict:
    return {
        "schema_id": "cics.codex_attribution_record.v1",
        "attribution_id": derived_id("codex_attribution", [
            VERSION, event["record_id"], relation, repo, project["entity_ids"],
            project["candidate_id"], domains,
        ]),
        "relationship_key": derived_id("codex_relationship", [
            event["record_id"], relation, ["repository", repo] if repo else
            (project["hint"] or [project["entity_ids"], domains]),
        ]),
        "source_snapshot_document_id": event["document_id"], "source_record_id": event["record_id"],
        "source": event["provenance"], "scope": "record", "relationship": relation,
        "rule_version": VERSION, "status": status, "repository_id": repo,
        "project": project, "domain_entity_ids": domains, "supporting_evidence": supporting,
        "contradictory_evidence": opposing, "observations": observations,
        "open_questions": [
            question for condition, question in (
                (status == "conflicting", "Which repository did the historical environment represent?"),
                (status == "ambiguous" or project["status"] == "ambiguous", "Which candidate is supported?"),
                (project["status"] == "unregistered_project_candidate", "Is there a governed project binding?"),
                (status in {"insufficient_evidence", "unattributed_activity"}, "Is stronger source evidence available?"),
            ) if condition
        ],
    }


class SnapshotRules:
    def __init__(self, index: EvidenceIndex):
        self.index = index
        self.cwd = []

    def attribute(self, event: dict, native: dict, message: dict | None) -> list[dict]:
        signals = _record_signals(event, native, message, self.index)
        directly_declared = [item for item in signals if item["kind"] == "declared_cwd"]
        if event.get("native_type") == "session_meta":
            self.cwd = []
        if directly_declared:
            self.cwd = directly_declared
        # Inherited context is a separately labelled scope. It never becomes
        # the target of a command, file modification, or discussion by inference.
        if not directly_declared:
            signals.extend({**entry, "kind": "inherited_cwd", "relationship": "prior_working_context"}
                           for entry in self.cwd)
        return _record_relationships(event, signals, self.index)
