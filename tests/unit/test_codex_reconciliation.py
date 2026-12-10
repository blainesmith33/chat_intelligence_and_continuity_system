import hashlib
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from cics.attribution import codex_attribution as attribution
from cics.attribution import repository_evidence
from cics.ingestion import codex_normalization as normalization
from cics.ingestion import codex_preservation as preservation
from cics.reconciliation import codex_reconciliation as runner
from cics.reconciliation.codex_evidence import Locator, artifact_path, extract, record_operations
from cics.reconciliation.reconciliation_rules import evaluate, expand_commits
from cics.reconciliation.repository_probe import collect, observe_file


ORIGIN = "github.com/unit/repo"


def native(kind, **payload):
    return {"type": kind, "payload": payload}


def event(doc="doc-a", line=1, subtype=None):
    return {
        "document_id": doc, "record_id": f"record-{doc}-{line}", "native_subtype": subtype,
        "source": {"object_sha256": "a" * 64, "line": line, "line_sha256": "b" * 64},
        "provenance": {"object_sha256": "a" * 64, "line": line, "line_sha256": "b" * 64},
    }


def checkout(path, origin=ORIGIN):
    return repository_evidence._observation(
        "current_checkout", str(path), remotes=[
            {"name": "origin", "identity": origin, "configuration": "network"},
        ], head=None, branch=None, documents=[], source={"locator": str(path / ".git")},
    )


def inventory(*rows):
    return {
        "schema_id": repository_evidence.SCHEMA, "repository_observations": list(rows),
        "registry_entities": [], "roots": [], "registry_sources": [],
    }


def operations(row, evidence=(), *, doc="doc-a", line=1, subtype=None, message=None):
    return record_operations(event(doc, line, subtype), row, message, [], Locator(inventory(*evidence)))


def message(text, role="assistant"):
    return {"role": role, "content": text, "message_id": "msg-test"}


def status(candidate):
    return set(candidate["findings"])


def empty(*, repositories=None, files=None):
    return {"repositories": repositories or {}, "files": files or {}, "commit_checks": {}}


def summarize(rows, frozen):
    return evaluate(rows[0]["artifact"]["candidate_id"], rows, frozen, {})[0]


@pytest.mark.parametrize(("text","role","stage"), [
    ("Discuss report.md", "user", "discussed"),
    ("Please create report.md.", "user", "requested"),
    ("I propose creating report.md.", "assistant", "proposed"),
    ("I authorize you to create report.md.", "user", "authorization_declared"),
    ("I authorize you to create report.md.", "assistant", "discussed"),
    ("I created report.md.", "assistant", "reported_complete"),
    ("report.md is still missing.", "assistant", "unresolved"),
    ("report.md was not created.", "assistant", "unresolved"),
    ("report.md superseded the earlier file.", "assistant", "supersession_reported"),
])
def test_text_lifecycle_keeps_evidence_and_scope(text, role, stage):
    row, = operations(native("response_item"), message=message(text, role))
    assert row["observation"]["kind"] == stage
    assert row["observation"]["native_path"] == "report.md"
    assert row["source"]["line"] == 1
    candidate, _, queue = evaluate(row["artifact"]["candidate_id"], [row], empty(), {})
    if stage == "reported_complete":
        assert "reported_creation_without_independent_verification" in candidate["findings"]
        assert "potential_reconstruction_review" in {r["reason"] for r in queue}
    assert "independently_verified" not in candidate["lifecycle_stages"]


@pytest.mark.parametrize(("native_success","stage"), [(False,"attempted"), (True,"created")])
def test_native_patch_records_failure_and_exact_recorded_text(native_success, stage):
    one, = operations(native("event_msg", type="patch_apply_end", success=native_success,
                             changes={"/tmp/test.md":{"type":"add","content":"recorded\n"}}),
                      subtype="patch_apply_end")
    assert one["observation"]["kind"] == stage
    assert one["observation"]["checksum"]["hex"] == hashlib.sha256(b"recorded\n").hexdigest()
    assert one["observation"]["observed_success"] is native_success


def test_command_does_not_turn_exit_status_into_created_file_or_run_commands(tmp_path):
    path = tmp_path/"output.md"
    raw = native("event_msg", item={"type":"CommandExecution","cwd":tmp_path.as_uri(),
               "command":["/bin/sh","-lc",f"touch {path}"],"exit_code":0})
    row, = operations(raw)
    assert row["observation"]["kind"] == "attempted"
    assert row["observation"]["observed_success"]
    assert not path.exists()


def test_output_redirect_and_delete_intent_remain_scoped(tmp_path):
    path = tmp_path / "report.md"
    raw = native("event_msg", item={
        "type": "CommandExecution", "cwd": tmp_path.as_uri(),
        "command": ["/bin/sh", "-lc", f"printf example > {path}"], "exit_code": 0,
    })
    observation, = operations(raw)
    assert observation["observation"]["kind"] == "attempted"
    assert observation["observation"]["native_path"] == str(path)
    assert not path.exists()
    deletion, = operations(native("response_item"), message=message("Please delete report.md.", "user"))
    assert deletion["observation"]["text_action"] == "delete"
    assert "intent_without_observed_creation" not in status(summarize([deletion], empty()))
    dangerous = native("event_msg", item={"type":"CommandExecution","cwd":tmp_path.as_uri(),
                     "command":["/bin/sh","-lc",f"cat < /etc/passwd; touch {path}"],"exit_code":0})
    assert extract(event(), dangerous, None) == []
    assert not path.exists()


@pytest.mark.parametrize(("current","expected"), [
    (b"recorded\n","present_verified_content_identity"),
    (b"changed\n","present_content_differs"),
])
def test_checked_filesystem_content(tmp_path, current, expected):
    observed = tmp_path/"proof.md"
    observed.write_bytes(current)
    rows = operations(native("event_msg", type="patch_apply_end", success=True,
                             changes={str(observed):{"type":"add","content":"recorded\n"}}),
                      subtype="patch_apply_end")
    frozen = empty(files={str(observed):{**observe_file(str(observed)), "observation_id":"file-oid"}})
    candidate = summarize(rows, frozen)
    assert expected in status(candidate)


def test_filesystem_only_match_is_unverified_and_symlink_never_followed(tmp_path):
    path = tmp_path/"report.md"
    path.write_bytes(b"content")
    alias = tmp_path/"alias.md"
    alias.symlink_to(path)
    assert observe_file(str(alias))["state"]=="nonregular_or_symlink"
    ref, = operations(native("response_item"), message=message(f"Discuss {path}", "user"))
    candidate = summarize([ref], empty(files={str(path):{
        **observe_file(str(path)), "observation_id":"observed",
    }}))
    assert "present_at_observed_path_identity_unverified" in status(candidate)
    assert "ownership_unresolved" in status(candidate)
    assert artifact_path("../../secret.md") is None and artifact_path("/safe/.git/config") is None


def _git(path, *args):
    return subprocess.check_output(["git","-C",str(path),*args],text=True).strip()


def test_real_git_rename_supersession_deletion_and_recovery_candidate(tmp_path):
    repo=tmp_path/"repo"
    repo.mkdir()
    _git(repo,"init","-q")
    _git(repo,"config","user.email","fixture@example.test")
    _git(repo,"config","user.name","Fixture")
    _git(repo,"remote","add","origin","https://"+ORIGIN)
    (repo/"old.md").write_text("original\n")
    _git(repo,"add","old.md")
    _git(repo,"commit","-qm","initial")
    (repo/"old.md").rename(repo/"new.md")
    _git(repo,"add","-A")
    _git(repo,"commit","-qm","rename")
    rename=_git(repo,"rev-parse","HEAD")
    (repo/"new.md").write_text("new version\n")
    _git(repo,"commit","-qam","new version")
    modified=_git(repo,"rev-parse","HEAD")
    (repo/"new.md").unlink()
    _git(repo,"commit","-qam","delete")
    deleted=_git(repo,"rev-parse","HEAD")
    observed=checkout(repo)
    rows=[]
    for line,revision in enumerate([rename,modified,deleted],1):
        payload=native("event_msg",item={
            "type":"CommandExecution","cwd":str(repo),"command":["git","commit","-m","example"],
            "exit_code":0,"stdout":f"[local {revision[:10]}] example\n",
        })
        rows.extend(operations(payload, [observed],line=line))
    frozen=collect(rows,inventory(observed),[str(tmp_path)],{}, {})
    changes=expand_commits(rows,frozen)
    assert len(changes)==3
    candidate, _, queue=evaluate(changes[0]["artifact"]["candidate_id"], changes, frozen, {})
    assert {"corroborated_relocation_or_rename","corroborated_supersession","corroborated_deletion",
            "historical_git_present_absent_current_tree"} <= status(candidate)
    assert len(candidate["history"]["git_oids"])==2
    reasons={row["reason"] for row in queue}
    assert "potential_existing_git_content_recovery" in reasons
    assert "potential_reconstruction_review" not in reasons
    assert not (repo/"new.md").exists()


def test_current_git_identity_requires_available_blob(tmp_path):
    repo=tmp_path/"repo"
    observed=checkout(repo)
    path=repo/"artifact.md"
    fact=operations(native("event_msg",item={
        "type":"CommandExecution","cwd":str(repo),"command":["git","hash-object","artifact.md"],
        "exit_code":0,"stdout":"c"*40,
    }), [observed])
    scope={"path":str(repo),"state":"available","head":"d"*40,
           "trees":{"d"*40:{"artifact.md":{"state":"present","git_type":"blob","oid":"c"*40}}},
           "available_objects":{"c"*40:{"git_type":"blob","byte_length":3}}}
    frozen=empty(repositories={observed["repository_id"]:{"checkout_sample":[scope]}})
    assert "present_verified_git_object_identity" in status(summarize(fact,frozen))
    scope["available_objects"]={}
    assert "present_verified_git_object_identity" not in status(summarize(fact,frozen))


def test_unavailable_repository_is_not_a_missing_artifact(tmp_path):
    observed=checkout(tmp_path/"unavailable")
    path=tmp_path/"unavailable"/"x.md"
    row,=operations(native("response_item"), [observed], message=message(f"Please create {path}", "user"))
    frozen=empty(repositories={observed["repository_id"]:{"checkout_sample":[{"state":"unavailable"}]}},
                 files={str(path):{"state":"absent","observation_id":"scoped"}})
    result=summarize([row],frozen)
    assert "repository_unavailable" in status(result)
    assert "not_found_within_inspected_scope" not in status(result)


def test_duplicate_names_and_competing_repository_origins(tmp_path):
    one=checkout(tmp_path/"one")
    two=checkout(tmp_path/"two", "github.com/unit/other")
    first,=operations(native("response_item"),[one,two],message=message(f"Discuss {tmp_path}/one/same.md"))
    second,=operations(native("response_item"),[one,two],message=message(f"Discuss {tmp_path}/two/same.md"))
    assert first["artifact"]["candidate_id"] != second["artifact"]["candidate_id"]
    frozen=empty(repositories={one["repository_id"]:{"checkout_sample":[{
        "path":str(tmp_path/"one"),"state":"current_origin_differs","origin_candidates":["github.com/unit/other"],
    }]}})
    candidate, findings, _=evaluate(first["artifact"]["candidate_id"],[first],frozen,{})
    assert "conflicting_evidence" in status(candidate)
    assert any(row["contradictory"] for row in findings if row["status"]=="conflicting_evidence")


def test_observed_staging_requires_porcelain_and_push_remains_attempt(tmp_path):
    event1=native("event_msg",item={
        "type":"CommandExecution","cwd":str(tmp_path),"command":["git","status","--porcelain"],
        "exit_code":0,"stdout":"A  new.md\n M existing.md\n",
    })
    assert [r["observation"]["kind"] for r in operations(event1)]==["staged"]
    event2=native("event_msg",item={
        "type":"CommandExecution","cwd":str(tmp_path),"command":["git","push"],"exit_code":0,
    })
    assert [r["observation"]["kind"] for r in operations(event2)]==["attempted"]


@pytest.fixture
def inputs(tmp_path):
    private=[]
    for name in ("archive","normalization","attribution","output"):
        path=tmp_path/name
        if name!="archive":
            path.mkdir(mode=0o700)
        private.append(path)
    archive,norm,attr,output=private
    home=tmp_path/"codex"
    (home/"sessions").mkdir(parents=True)
    (home/"archived_sessions").mkdir()
    observed=tmp_path/"test.md"
    observed.write_bytes(b"original\n")
    data=[
        native("session_meta",id="a"),
        native("response_item",type="message",role="user",content=[{
            "type":"input_text","text":f"Please create {observed}."
        }]),
        native("event_msg",type="patch_apply_end",success=True,changes={
            str(observed):{"type":"add","content":"original\n"}
        }),
    ]
    (home/"sessions"/"one.jsonl").write_bytes(b"".join(json.dumps(x).encode()+b"\n" for x in data))
    preserv,_=preservation.capture(home,archive)
    normed=normalization.normalize(archive,preserv,norm)
    evidence=tmp_path/"inventory.json"
    evidence.write_bytes(preservation._manifest_bytes(inventory()))
    evidence.chmod(0o400)
    sha=hashlib.sha256(evidence.read_bytes()).hexdigest()
    attributed=attribution.run(normalization=normed["output"],normalization_sha=normed["catalog_sha256"],
        preservation=archive,preservation_sha=preserv,evidence=evidence,evidence_sha=sha,output_parent=attr)
    attr_path=Path(attributed["output"])
    args=SimpleNamespace(
        attribution=str(attr_path),attribution_sha=attributed["manifest_sha256"],
        repository_evidence_sha=sha,
        attribution_ledger_sha=hashlib.sha256((attr_path/"attribution-ledger.jsonl").read_bytes()).hexdigest(),
        normalization=normed["output"],normalization_sha=normed["catalog_sha256"],
        preservation=str(archive),preservation_sha=preserv,
    )
    home.rename(tmp_path/"offline")
    return args, output, observed


def test_pinned_full_flow_freezes_replay_and_rejects_tampering(inputs):
    args, parent, file=inputs
    pins, paths, upstream, normalized=runner._transport(args)
    discovered=runner._discover(pins,paths[2],upstream,normalized)
    raw_ops=discovered[0]
    assert discovered[3]["source_lines"]==3
    frozen=collect(raw_ops,upstream["inventory"],[str(file.parent)],discovered[2],pins)
    frozen["source_operations_sha256"]=discovered[4]
    evidence=preservation._manifest_bytes(frozen)
    observed=file.read_bytes()
    file.write_bytes(b"later state\n")
    for name in ("first","replay"):
        bundle=parent/name
        bundle.mkdir(mode=0o700)
        with preservation._directory(bundle) as fd:
            result=runner._findings(fd,pins,upstream,normalized,discovered,frozen,evidence,"synthetic")
        assert runner.verify(bundle,result["manifest_sha256"])["source_lines"]==3
    for name in runner.DETERMINISTIC|{"reconciliation.json"}:
        assert (parent/"first"/name).read_bytes()==(parent/"replay"/name).read_bytes()
    findings=(parent/"first"/"reconciliation-findings.jsonl").read_bytes()
    assert b"present_verified_content_identity" in findings
    target=parent/"first"/"source-coverage.jsonl"
    target.chmod(0o600)
    target.write_bytes(b"{}\n")
    target.chmod(0o400)
    with pytest.raises(preservation.PreservationError,match="checksums mismatch"):
        runner.verify(target.parent)
    assert observed==b"original\n" and file.read_bytes()==b"later state\n"


@pytest.mark.parametrize("field",["attribution_sha","normalization_sha","preservation_sha","attribution_ledger_sha"])
def test_bad_input_pins_fail_closed(inputs,field):
    args,_,_=inputs
    setattr(args,field,"0"*64)
    with pytest.raises((preservation.PreservationError,FileNotFoundError)):
        runner._transport(args)


def test_bad_frozen_evidence_checksum_rejected(tmp_path):
    path=tmp_path/"evidence.json"
    path.write_bytes(b"{}\n")
    path.chmod(0o400)
    with pytest.raises(preservation.PreservationError,match="checksum mismatch"):
        runner._read_frozen(path,"0"*64)
