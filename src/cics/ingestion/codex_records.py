"""Evidence-only projection of one preserved Codex rollout."""

from __future__ import annotations

from collections import defaultdict
import hashlib
import io
from typing import Any

from rfc3339_validator import validate_rfc3339

from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import document_id_from_fingerprint, message_id, source_id
from .codex_preservation import PreservationError, _decode, _manifest_bytes


SOURCE_FORMAT = "codex_rollout_jsonl"
PARSER = {"parser_id": "cics.codex_rollout", "parser_version": "1.0.1"}
ROUTES = {
    "session_meta": "session_metadata",
    "turn_context": "runtime_context",
    "world_state": "environment_state",
    "token_usage_record": "token_usage",
    "compacted": "compaction",
}
RESPONSE_ROUTES = {
    "message": "message",
    "reasoning": "reasoning_record",
    "additional_tools": "tool_configuration",
    "custom_tool_call": "tool_request",
    "function_call": "tool_request",
    "web_search_call": "tool_request",
    "custom_tool_call_output": "tool_result",
    "function_call_output": "tool_result",
}
EVENT_ROUTES = {
    "agent_message": "message_observation",
    "user_message": "message_observation",
    "context_compacted": "compaction",
    "task_started": "turn_start",
    "task_complete": "turn_completion_report",
    "turn_aborted": "turn_abort",
    "thread_settings_applied": "runtime_context",
    "token_count": "token_usage",
    "mcp_tool_call_end": "tool_result",
    "patch_apply_end": "execution_result",
    "web_search_end": "tool_result",
    "item_completed": "item_observation",
    "approval_request": "approval_request",
    "approval_response": "approval_response",
    "approval_decision": "approval_response",
}
ITEM_ROUTES = {
    "AgentMessage": "message_observation",
    "UserMessage": "message_observation",
    "CommandExecution": "execution_result",
    "ContextCompaction": "compaction",
    "FileChange": "execution_result",
    "McpToolCall": "tool_result",
    "Reasoning": "reasoning_record",
    "ImageView": "item_observation",
    "Extension": "extension_observation",
}
# The canonical serializer already escapes C0 control characters. These
# separators remain literal under its UTF-8 encoding and fail validation.
UNESCAPED_JSONL_SEPARATORS = frozenset("\x85\u2028\u2029")
LINK_ROUTES = {"tool_result", "execution_result", "approval_request", "approval_response"}
OUTCOME_FIELDS = ("status", "success", "exit_code", "reason")
TOKEN_FIELDS = (
    "input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens",
    "total_tokens", "model_context_window", "last_usage_includes_reasoning",
)


def derived_id(kind: str, value: Any) -> str:
    return f"{kind}_{blake3_hex(_manifest_bytes([kind, 1, value]))}"


def source_locator(digest: str, line: int) -> dict:
    return {"locator_type": "codex_object_sha256_line", "value": f"{digest}:{line}"}


def _object(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _string(value: Any) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _scalars(obj: dict, keys: tuple, kinds: tuple = (str, bool, int)) -> dict:
    return {key: obj[key] for key in keys if type(obj.get(key)) in kinds}


def _fields(obj: dict) -> dict:
    return {key: type(value).__name__ for key, value in obj.items()}


def _identifiers(obj: dict) -> dict:
    return {
        key: value for key, value in obj.items()
        if (key == "id" or key.endswith("_id") or key.endswith("Id")) and _string(value)
    }


def _native_timestamp(value: Any) -> dict:
    if value is None:
        return {"state": "missing"}
    if isinstance(value, str) and validate_rfc3339(value):
        return {"state": "rfc3339", "value": value}
    result = {"state": "unsupported", "native_type": type(value).__name__}
    if type(value) in (str, bool, int, float):
        result["native_value"] = value if not isinstance(value, float) else str(value)
    return result


def _canonical_text(value: str) -> bool:
    return not any(char in UNESCAPED_JSONL_SEPARATORS or 0xD800 <= ord(char) <= 0xDFFF for char in value)


def _project_message(event: dict, payload: dict) -> dict | None:
    event["native_role"] = role = _string(payload.get("role"))
    event["speaker_class"] = {
        "user": "user_authored", "assistant": "assistant_generated",
        "developer": "developer_context", "system": "system_context",
    }.get(role, "unclassified")
    content = payload.get("content")
    if not isinstance(content, list) or role is None:
        event["message_projection"] = "unsupported_shape"
        return None
    parts = []
    text = []
    for index, part in enumerate(content):
        item = _object(part)
        kind = _string(item.get("type"))
        entry = {"index": index, "native_type": kind, "fields": _fields(item)}
        if kind in ("input_text", "output_text", "text") and isinstance(item.get("text"), str):
            text.append(item["text"])
            entry["text_pointer"] = f"/payload/content/{index}/text"
        parts.append(entry)
    event["message_parts"] = parts
    if not text:
        event["message_projection"] = "no_supported_text"
        return None
    content = "\n".join(text)
    if not _canonical_text(content) or not _canonical_text(role):
        event["message_projection"] = "canonical_encoding_limit"
        return None
    loc = event["provenance"]
    locator = source_locator(loc["object_sha256"], loc["line"])
    message = {
        "schema_id": "cics.message_record.v1", "schema_version": 1, **PARSER,
        "message_id": message_id(event["document_id"], locator["value"]),
        "document_id": event["document_id"],
        "source_order": loc["line"] - 1,
        "role": role, "content": content,
        "content_hash": blake3_hex(content.encode("utf-8")), "source_locator": locator,
        "metadata": {
            "codex_record_id": event["record_id"],
            "projection": "native_text_parts_lf_join.v1",
            "evidence_status": "recorded_utterance",
        },
    }
    native_id = event["native_identifiers"].get("id")
    if native_id and _canonical_text(native_id):
        message["native_message_id"] = native_id
    if event["timestamp"]["state"] == "rfc3339":
        message["created_at"] = event["timestamp"]["value"]
    event["message_projection"] = "canonical_message"
    event["canonical_message_id"] = message["message_id"]
    return message


def _tool_annotation(event: dict, payload: dict, item: dict) -> None:
    kind = event["kind"]
    if kind == "tool_request":
        event["tool"] = _scalars(payload, ("name", "namespace", "status"), (str,))
        if event["native_subtype"] == "function_call" and isinstance(payload.get("arguments"), str):
            try:
                arguments = _object(_decode(payload["arguments"].encode("utf-8")))
            except (ValueError, RecursionError):
                arguments = {}
            if arguments.get("sandbox_permissions") == "require_escalated":
                event["approval"] = {"evidence": "escalation_requested", "scope_pointer": "/payload/arguments"}
    if kind in ("tool_result", "execution_result", "turn_completion_report", "turn_abort"):
        event["outcome"] = _scalars(item or payload, OUTCOME_FIELDS)
        event["completion_evidence"] = (
            "reported_turn_completion" if kind == "turn_completion_report" else "recorded_runtime_event"
        )
    if kind in ("approval_request", "approval_response"):
        event["approval"] = {
            "evidence": "recorded_approval_event",
            "native_fields": _scalars(payload, ("decision", "status", "scope", "approved")),
            "scope_pointer": "/payload",
        }


def _token_annotation(payload: dict) -> dict:
    containers = ("usage", "turn_token_usage", "thread_token_usage")
    result = {key: _scalars(_object(payload.get(key)), TOKEN_FIELDS, (int, bool))
              for key in containers if isinstance(payload.get(key), dict)}
    info = _object(payload.get("info"))
    for key in ("last_token_usage", "total_token_usage"):
        if isinstance(info.get(key), dict):
            result[key] = _scalars(info[key], TOKEN_FIELDS, (int, bool))
    result.update(_scalars(info, TOKEN_FIELDS, (int, bool)))
    return result


def _record(raw: bytes, line: int, digest: str, document_id: str) -> tuple[dict, dict | None]:
    event: dict = {
        "schema_id": "cics.codex_source_event.v1",
        "record_id": derived_id("codex_record", [document_id, line]),
        "document_id": document_id,
        "provenance": {
            "object_sha256": digest, "line": line,
            "line_sha256": hashlib.sha256(raw).hexdigest(),
        },
    }
    try:
        envelope = _decode(raw)
        if not isinstance(envelope, dict):
            raise ValueError("non-object envelope")
    except (ValueError, RecursionError):
        event.update(kind="malformed", disposition="malformed")
        return event, None
    payload = _object(envelope.get("payload"))
    native_type = _string(envelope.get("type"))
    subtype = _string(payload.get("type"))
    item = _object(payload.get("item")) if subtype == "item_completed" else {}
    item_type = _string(item.get("type"))
    kind = ROUTES.get(native_type)
    if native_type == "response_item":
        kind = RESPONSE_ROUTES.get(subtype)
    elif native_type == "event_msg":
        kind = ITEM_ROUTES.get(item_type) if subtype == "item_completed" else EVENT_ROUTES.get(subtype)
    if not isinstance(envelope.get("payload"), dict):
        kind = None
    event.update(
        native_type=native_type, native_subtype=subtype, native_item_type=item_type,
        kind=kind or "unsupported", disposition="normalized" if kind else "unsupported",
        timestamp=(_native_timestamp(envelope["timestamp"]) if envelope.get("timestamp") is not None
                   else {"state": "null"} if "timestamp" in envelope else {"state": "missing"}),
        native_identifiers=_identifiers(payload),
        envelope_fields=_fields(envelope), payload_fields=_fields(payload),
    )
    if item:
        event["item_fields"] = _fields(item)
        event["item_native_identifiers"] = _identifiers(item)
    if kind == "session_metadata":
        event["declared_timestamp"] = _native_timestamp(payload.get("timestamp"))
    timings = _scalars(payload, ("started_at", "completed_at", "started_at_ms", "completed_at_ms"), (int, str))
    if timings:
        event["native_timing"] = timings
    if kind == "message_observation":
        event["native_role"] = (
            "user" if subtype == "user_message" or item_type == "UserMessage" else "assistant"
        )
        event["message_projection"] = "native_observation_only"
    if kind == "compaction":
        event["retained_history_pointer"] = (
            "/payload/replacement_history" if "replacement_history" in payload else None
        )
        if isinstance(payload.get("replacement_history"), list):
            event["replacement_history_count"] = len(payload["replacement_history"])
        event.update(_scalars(payload, ("window_number",), (int,)))
    if kind == "runtime_context" and "approval_policy" in payload:
        event["approval_policy_pointer"] = "/payload/approval_policy"
    if kind == "token_usage":
        event["token_counters"] = _token_annotation(payload)
    _tool_annotation(event, payload, item)
    message = _project_message(event, payload) if kind == "message" else None
    return event, message


def _call_relationships(events: list[dict]) -> None:
    requests = defaultdict(list)
    for event in events:
        identifiers = event.get("native_identifiers", {})
        call_id = identifiers.get("call_id")
        if event["kind"] == "tool_request" and call_id:
            requests[call_id].append(event)
        if event["kind"] not in LINK_ROUTES or not call_id:
            continue
        subtype = event["native_subtype"]
        expected_request = (
            subtype.removesuffix("_output") if subtype in ("function_call_output", "custom_tool_call_output")
            else None
        )
        turn = identifiers.get("turn_id")
        candidates = [
            candidate["record_id"] for candidate in requests[call_id]
            if (expected_request is None or expected_request == candidate["native_subtype"])
            and (not turn or candidate["native_identifiers"].get("turn_id") in (None, turn))
        ]
        event["call_relationship"] = {
            "basis": "prior_matching_native_call_id",
            "status": {0: "unmatched", 1: "correlated"}.get(len(candidates), "ambiguous"),
            "candidate_request_record_ids": candidates,
        }


def project_observation(raw: bytes, observation: dict, codex_home: str) -> tuple:
    digest = observation["sha256"]
    registered_id = source_id(SOURCE_FORMAT, raw)
    source = {
        "schema_id": "cics.source_record.v1", "schema_version": 1,
        "source_id": registered_id, "source_format": SOURCE_FORMAT,
        "content_hash": blake3_hex(raw), "byte_length": len(raw), "media_type": "application/x-ndjson",
    }
    path_id = derived_id("codex_path", [codex_home, observation["source"], observation["relative_path"]])
    snapshot_id = derived_id("codex_snapshot", [path_id, digest])
    document_id = document_id_from_fingerprint(SOURCE_FORMAT, "codex_snapshot_v1", {"snapshot_id": snapshot_id})
    events = []
    messages = []
    for line, record in enumerate(io.BytesIO(raw), start=1):
        event, message = _record(record, line, digest, document_id)
        events.append(event)
        if message is not None:
            messages.append(message)
    _call_relationships(events)
    metadata = [
        {"line": event["provenance"]["line"], "record_id": event["record_id"],
         "identifiers": event["native_identifiers"]}
        for event in events if event.get("native_type") == "session_meta"
    ]
    # A session_meta envelope with an invalid payload still belongs in the metadata inventory.
    metadata_count = len(metadata)
    if (len(events) != observation["line_count"]
            or metadata_count != len(observation["session_metadata"])
            or sum(event["disposition"] == "malformed" for event in events)
            != observation["malformed_line_count"]):
        raise PreservationError("Source accounting differs from the pinned observation")
    document = {
        "schema_id": "cics.document_record.v1", "schema_version": 1, **PARSER,
        "source_id": registered_id, "document_id": document_id, "document_type": "codex_session_snapshot",
        "source_locator": {"locator_type": "codex_object_sha256", "value": digest},
        "metadata": {"snapshot_id": snapshot_id, "source_path_id": path_id,
                     "identity_status": "provisional_snapshot_scope"},
    }
    unresolved = []
    declared_pairs = [(entry["identifiers"].get("id"), entry["identifiers"].get("session_id"))
                      for entry in metadata]
    if any(native_id and session_id and native_id != session_id for native_id, session_id in declared_pairs):
        unresolved.append("id_session_id_disagreement")
    if not any(native_id or session_id for native_id, session_id in declared_pairs):
        unresolved.append("missing_declared_id")
    if metadata_count > 1:
        unresolved.append("multiple_metadata_records")
    identity = {
        "document_id": document_id, "derived_session_id": document_id,
        "source_id": registered_id, "object_sha256": digest,
        "snapshot_id": snapshot_id, "source_path_id": path_id,
        "source": observation["source"], "relative_path": observation["relative_path"],
        "capture_class": observation["capture_class"],
        "source_lines": len(events), "metadata_declarations": metadata,
        "identity_status": "provisional_snapshot_scope",
        "unresolved": sorted(unresolved),
    }
    return source, document, messages, events, identity
