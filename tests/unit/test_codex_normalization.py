import hashlib
import json
from pathlib import Path

import pytest

from cics.ingestion import codex_normalization as normalization
from cics.ingestion import codex_preservation as preservation


STAMP = "2026-01-02T03:04:05.123Z"


def event(native_type, subtype=None, *, timestamp=STAMP, **fields):
    payload = fields if subtype is None else {"type": subtype, **fields}
    envelope = {"type": native_type, "payload": payload}
    if timestamp is not None:
        envelope["timestamp"] = timestamp
    return json.dumps(envelope).encode() + b"\n"


@pytest.fixture
def paths(tmp_path):
    source = tmp_path / "codex"
    for kind in preservation.SESSION_ROOTS:
        (source / kind).mkdir(parents=True)
    output = tmp_path / "output"
    output.mkdir(mode=0o700)
    return source, tmp_path / "preservation", output


def capture(paths, raw):
    source, archive, _ = paths
    (source / "sessions" / "rollout.jsonl").write_bytes(raw)
    return preservation.capture(source, archive)[0]


def run(paths, pin):
    _, archive, output = paths
    result = normalization.normalize(archive, pin, output)
    return Path(result["output"])


def read_rows(bundle, name):
    return [json.loads(line) for line in (bundle / name).read_bytes().splitlines()]


def read_report(bundle, name):
    return json.loads((bundle / name).read_bytes())


def test_pinned_replay_orders_rows_and_uses_no_live_sources(paths):
    raw = (
        event("session_meta", id="native", session_id="native")
        + event("response_item", "message", role="user", content=[{"type": "input_text", "text": "hello"}])
        + event("response_item", "message", timestamp=None, role="assistant",
                content=[{"type": "output_text", "text": "I completed it."}])
    )
    pin = capture(paths, raw)
    source, _, _ = paths
    source.rename(source.with_name("unavailable"))
    first, second = run(paths, pin), run(paths, pin)
    left, right = normalization.verify(first), normalization.verify(second)
    assert left == right
    assert left["source_lines"] == 3 and left["messages"] == 2
    assert (first / "normalization.json").read_bytes() == (second / "normalization.json").read_bytes()
    for filename in left["deterministic_sha256"]:
        assert (first / filename).read_bytes() == (second / filename).read_bytes()
    ledger = read_rows(first, "source-events.jsonl")
    messages = read_rows(first, "messages_manifest.jsonl")
    sha = hashlib.sha256(raw).hexdigest()
    assert [r["provenance"]["line"] for r in ledger] == [1, 2, 3]
    assert all(r["provenance"]["object_sha256"] == sha for r in ledger)
    assert ledger[1]["provenance"]["line_sha256"] == hashlib.sha256(raw.splitlines(keepends=True)[1]).hexdigest()
    assert messages[0]["source_locator"]["value"] == sha + ":2"
    assert messages[0]["created_at"] == STAMP
    assert "created_at" not in messages[1]
    assert ledger[2]["timestamp"] == {"state": "missing"}
    assert ledger[2]["speaker_class"] == "assistant_generated"
    assert "completion_evidence" not in ledger[2]


def test_metadata_conflict_and_branch_remain_unresolved(paths):
    raw = (
        event("session_meta", id="original", session_id="original")
        + event("session_meta", id="child", session_id="alternate",
                parent_thread_id="alternate", forked_from_id="original")
    )
    source, _, _ = paths
    (source / "archived_sessions" / "another.jsonl").write_bytes(
        event("session_meta", id="original", session_id="original")
    )
    bundle = run(paths, capture(paths, raw))
    report = read_report(bundle, "identity-reconciliation.json")
    assert report["unresolved_counts"] == {
        "multiple_metadata_records": 1, "id_session_id_disagreement": 1,
    }
    copy = next(row for row in report["snapshots"] if len(row["metadata_declarations"]) == 2)
    assert [r["line"] for r in copy["metadata_declarations"]] == [1, 2]
    assert copy["metadata_declarations"][1]["identifiers"]["session_id"] == "alternate"
    assert len({row["derived_session_id"] for row in report["snapshots"]}) == 2
    parent, fork = report["declared_relationships"]
    assert parent["status"] == fork["status"] == "unresolved"
    assert parent["self_alias_match"] and parent["candidate_declarations"] == []
    assert {ref["line"] for ref in fork["candidate_declarations"]} == {1}
    assert len(fork["candidate_declarations"]) == 2
    assert "native_document_id" not in read_rows(bundle, "documents_manifest.jsonl")[0]


def test_repeated_snapshots_retain_path_lineage_without_merging(paths):
    first_raw = event("session_meta", id="shared")
    first_pin = capture(paths, first_raw)
    first = run(paths, first_pin)
    next_pin = capture(paths, first_raw + event("turn_context", turn_id="turn"))
    next_version = run(paths, next_pin)
    first_identity, = read_report(first, "identity-reconciliation.json")["snapshots"]
    next_identity, = read_report(next_version, "identity-reconciliation.json")["snapshots"]
    assert first_identity["source_path_id"] == next_identity["source_path_id"]
    assert first_identity["snapshot_id"] != next_identity["snapshot_id"]
    assert first_identity["derived_session_id"] != next_identity["derived_session_id"]
    old_line = read_rows(first, "source-events.jsonl")[0]
    new_line = read_rows(next_version, "source-events.jsonl")[0]
    assert old_line["provenance"]["line_sha256"] == new_line["provenance"]["line_sha256"]
    assert old_line["record_id"] != new_line["record_id"]


def test_repeated_object_at_different_paths_shares_only_registered_source(paths):
    raw = event("session_meta", id="shared")
    paths[0].joinpath("archived_sessions", "copy.jsonl").write_bytes(raw)
    bundle = run(paths, capture(paths, raw))
    assert len(read_rows(bundle, "sources_manifest.jsonl")) == 1
    ledger = read_rows(bundle, "source-events.jsonl")
    assert len(ledger) == 2
    assert ledger[0]["provenance"] == ledger[1]["provenance"]
    assert ledger[0]["record_id"] != ledger[1]["record_id"]


def test_tool_correlations_and_approval_scope_are_observational(paths):
    raw = b"".join((
        event("response_item", "function_call_output", call_id="same", output="reported output"),
        event("response_item", "function_call", call_id="same", name="run",
              arguments='{"sandbox_permissions":"require_escalated","cmd":"never executed"}'),
        event("response_item", "custom_tool_call", call_id="same", input="other family"),
        event("event_msg", "approval_response", call_id="same", approved=True, scope="this request"),
        event("response_item", "function_call_output", call_id="same", output="reported output"),
        event("event_msg", "item_completed",
              item={"type": "CommandExecution", "id": "runtime", "exit_code": 0}),
        event("event_msg", "task_complete", last_agent_message="I completed the project"),
    ))
    ledger = read_rows(run(paths, capture(paths, raw)), "source-events.jsonl")
    assert ledger[0]["call_relationship"]["status"] == "unmatched"
    assert ledger[1]["kind"] == "tool_request"
    assert ledger[1]["approval"]["evidence"] == "escalation_requested"
    assert ledger[3]["approval"]["native_fields"] == {"approved": True, "scope": "this request"}
    assert ledger[3]["call_relationship"]["status"] == "ambiguous"
    assert ledger[4]["call_relationship"]["candidate_request_record_ids"] == [ledger[1]["record_id"]]
    assert ledger[5]["outcome"] == {"exit_code": 0}
    assert ledger[5]["completion_evidence"] == "recorded_runtime_event"
    assert ledger[6]["completion_evidence"] == "reported_turn_completion"
    assert b"never executed" not in json.dumps(ledger).encode()


def test_compaction_unknown_malformed_and_all_lines_accounted(paths):
    raw = (
        event("compacted", window_id="window", previous_window_id="previous",
              replacement_history=[{"type": "unprojected"}])
        + event("event_msg", "context_compacted")
        + event("event_msg", "item_completed", item={"type": "FutureItem"})
        + event("future_runtime_record", timestamp="unfamiliar", counter=3)
        + b'{"type":"bad","type":"ambiguous"}\n\xff'
    )
    bundle = run(paths, capture(paths, raw))
    ledger = read_rows(bundle, "source-events.jsonl")
    accounting = read_report(bundle, "record-accounting.json")
    assert accounting["dispositions"] == {"normalized": 2, "malformed": 2, "unsupported": 2}
    assert accounting["accounted_line_count"] == 6
    assert accounting["excluded_line_count"] == 0
    assert [row["kind"] for row in ledger[:2]] == ["compaction", "compaction"]
    assert ledger[0]["native_identifiers"]["previous_window_id"] == "previous"
    assert ledger[0]["retained_history_pointer"] == "/payload/replacement_history"
    assert ledger[0]["replacement_history_count"] == 1
    assert ledger[2]["native_item_type"] == "FutureItem"
    assert ledger[3]["timestamp"]["native_value"] == "unfamiliar"
    assert read_rows(bundle, "unsupported-records.jsonl") == ledger[2:]
    assert normalization.verify(bundle)["source_lines"] == 6


def test_canonical_text_escapes_controls_and_preserves_unsupported_source(paths):
    raw = (
        event("response_item", "message", role="user",
              content=[{"type": "input_text", "text": "first\rsecond"}])
        + event("response_item", "message", role="user",
                content=[{"type": "input_text", "text": "first\u2028second"}])
    )
    bundle = run(paths, capture(paths, raw))
    messages = read_rows(bundle, "messages_manifest.jsonl")
    assert [message["content"] for message in messages] == ["first\rsecond"]
    unsupported, = read_rows(bundle, "unsupported-records.jsonl")
    assert unsupported["message_projection"] == "canonical_encoding_limit"
    assert unsupported["provenance"]["line"] == 2
    assert unsupported["message_parts"][0]["text_pointer"] == "/payload/content/0/text"
    assert normalization.verify(bundle)["source_lines"] == 2


@pytest.mark.parametrize("target", ["manifest", "object", "missing_pin"])
def test_integrity_failure_publishes_no_bundle(paths, target):
    _, archive, output = paths
    raw = event("session_meta", id="native")
    pin = capture(paths, raw)
    if target == "missing_pin":
        pin = "0" * 64
        error = FileNotFoundError
    else:
        path = (archive / "manifests" / f"{pin}.json" if target == "manifest"
                else archive / "objects" / hashlib.sha256(raw).hexdigest())
        damaged = path.read_bytes().replace(b"native", b"other!")
        path.chmod(0o600)
        path.write_bytes(damaged)
        path.chmod(0o400)
        error = preservation.PreservationError
    with pytest.raises(error):
        normalization.normalize(archive, pin, output)
    assert list(output.iterdir()) == []


def test_bundle_verification_rejects_corrupted_derived_record(paths):
    bundle = run(paths, capture(paths, event("session_meta", id="native")))
    assert normalization.verify(bundle)["checksums_verified"] > 1
    ledger = bundle / "source-events.jsonl"
    ledger.chmod(0o600)
    ledger.write_bytes(ledger.read_bytes().replace(b"native", b"edited"))
    ledger.chmod(0o400)
    with pytest.raises(preservation.PreservationError, match="checksum mismatch"):
        normalization.verify(bundle)
