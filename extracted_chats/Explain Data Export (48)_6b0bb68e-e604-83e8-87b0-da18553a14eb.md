# Explain Data Export (48)

- Conversation ID: `6b0bb68e-e604-83e8-87b0-da18553a14eb`
- Exported: 2026-12-08T21:59:21.242Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

R3 `metadata_validator.py` is **REBUILD as a validator, salvage only its JSONL iteration concept**.

Its limitations are substantive:

- It implements only a subset of JSON Schema: required fields, extra fields, enums, patterns, integers, and strings.
- It does not correctly enforce all JSON Schema semantics, including nested objects, arrays, references, formats, numeric constraints, and composition.
- `validate_pattern()` uses `re.match()` rather than full-string matching.
- Its type checks can produce secondary errors when a value has the wrong type.
- Blank JSONL lines are silently ignored.
- It validates records individually but performs no cross-record or cross-manifest integrity checks.
- It is hardcoded to a legacy schema and machine-specific directory.

The canonical parser already demonstrates the correct direction with `Draft202012Validator` and `FormatChecker`. We should build shared validation around that standard rather than port this validator.

**Next inspect R3's determinism verifier.** This is likely the most directly salvageable remaining component.

```bash
sed -n '1,260p' recovery/donor_snapshots/R3/determinism_verifier.py
```

We need to see whether it can be adapted to verify canonical manifest bytes and portable identities across corpus relocation.

## User

#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

from manifest_builder import build_manifest


class DeterminismError(Exception):
    pass


def verify_manifest_determinism(base_root: Path) -> Path:
    manifest_path = build_manifest(base_root=base_root)
    first_bytes = manifest_path.read_bytes()

    manifest_path = build_manifest(base_root=base_root)
    second_bytes = manifest_path.read_bytes()

    if first_bytes != second_bytes:
        raise DeterminismError("Manifest determinism verification failed: byte contents differ between runs")

    return manifest_path


def main() -> None:
    base_root = Path("/home/kimberly/cics_v2")
    manifest_path = verify_manifest_determinism(base_root)
    print(f"[OK] Determinism verified for manifest: {manifest_path}")


if __name__ == "__main__":
    main()

## Assistant

R3 `determinism_verifier.py` is **ADAPT**. Its core test is valid: build twice, compare exact output bytes, and fail if they differ.

However, it verifies only repeatability under the same filesystem layout. It does not establish:
- Portable source/document IDs after a corpus move.
- Canonical record ordering independent of filesystem paths.
- Correct manifest metadata and upstream dependency references.
- That the output bytes conform to the canonical manifest serialization contract.

We should retain the repeat-build byte-comparison test as a concept, then extend it with relocation tests and manifest hash verification.

### R3 assessment so far

| Component | Disposition | Reason |
|---|---|---|
| `manifest_builder.py` | ADAPT | Serialization concept useful; identity and record model incompatible |
| `hashing.py` | ADAPT | BLAKE3 primitives useful; path identity rejected |
| `metadata_validator.py` | REBUILD | Partial schema validation is insufficient |
| `determinism_verifier.py` | ADAPT | Repeat-build comparison useful; coverage incomplete |

Next inspect the R3 audit report. It may contain useful corpus diagnostics, but the contract requires it to report canonical manifest integrity and referential validity—not just content distributions.

```bash id="7v3k2m"
sed -n '1,280p' recovery/donor_snapshots/R3/audit_report.py
```

We are still assessing donors. No promotion, manifest generation, chunking, embedding, or Qdrant operations have been performed.

## User

#!/usr/bin/env python3
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from metadata_validator import validate_entry, load_json


class AuditError(Exception):
    pass


def iter_manifest_entries(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip():
                continue
            yield i, json.loads(line)


def build_audit(manifest_path: Path, schema_path: Path) -> dict:
    schema = load_json(schema_path)

    total_files = 0
    valid_files = 0
    invalid_files = 0

    per_section_counts: Counter[str] = Counter()
    authority_distribution: Counter[str] = Counter()
    language_distribution: Counter[str] = Counter()

    invalid_entries: list[dict] = []

    for line_num, entry in iter_manifest_entries(manifest_path):
        total_files += 1

        section = entry.get("section")
        authority = entry.get("authority_level")
        language = entry.get("language")

        if isinstance(section, str):
            per_section_counts[section] += 1
        if isinstance(authority, str):
            authority_distribution[authority] += 1
        if isinstance(language, str):
            language_distribution[language] += 1

        errors = validate_entry(entry, schema)
        if errors:
            invalid_files += 1
            invalid_entries.append(
                {
                    "line": line_num,
                    "errors": errors,
                }
            )
        else:
            valid_files += 1

    return {
        "total_files": total_files,
        "valid_files": valid_files,
        "invalid_files": invalid_files,
        "per_section_counts": dict(sorted(per_section_counts.items())),
        "authority_distribution": dict(sorted(authority_distribution.items())),
        "language_distribution": dict(sorted(language_distribution.items())),
        "status": "pass" if invalid_files == 0 else "fail",
        "invalid_entries": invalid_entries,
    }


def write_json_report(report: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def write_text_report(report: dict, output_path: Path) -> None:
    lines: list[str] = []
    lines.append("CONTROL LAYER AUDIT REPORT")
    lines.append(f"status: {report['status']}")
    lines.append(f"total_files: {report['total_files']}")
    lines.append(f"valid_files: {report['valid_files']}")
    lines.append(f"invalid_files: {report['invalid_files']}")
    lines.append("")
    lines.append("per_section_counts:")
    for key, value in report["per_section_counts"].items():
        lines.append(f"  {key}: {value}")
    lines.append("")
    lines.append("authority_distribution:")
    for key, value in report["authority_distribution"].items():
        lines.append(f"  {key}: {value}")
    lines.append("")
    lines.append("language_distribution:")
    for key, value in report["language_distribution"].items():
        lines.append(f"  {key}: {value}")

    if report["invalid_entries"]:
        lines.append("")
        lines.append("invalid_entries:")
        for item in report["invalid_entries"]:
            lines.append(f"  line {item['line']}:")
            for err in item["errors"]:
                lines.append(f"    - {err}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    base = Path("/home/kimberly/cics_v2")
    manifest_path = base / "sources_manifest.jsonl"
    schema_path = base / "metadata_schema_v1.json"

    json_report_path = base / "audit_report.json"
    text_report_path = base / "audit_report.txt"

    report = build_audit(manifest_path, schema_path)
    write_json_report(report, json_report_path)
    write_text_report(report, text_report_path)

    if report["status"] != "pass":
        raise AuditError("[FAIL] Audit report generated with invalid entries")

    print(f"[OK] Wrote audit reports: {json_report_path} | {text_report_path}")


if __name__ == "__main__":
    main()

## Assistant

R3 `audit_report.py` is **ADAPT at the reporting layer, REBUILD at the audit logic layer**.

It has a useful separation between audit computation and report rendering, and its sorted distribution counters produce stable summaries. But it audits a single legacy source manifest against the partial validator.

The canonical audit needs to cover:

- Record-schema validity for every manifest family.
- Duplicate and missing IDs.
- Referential integrity across source, document, message, graph-node, and graph-edge manifests.
- Sequence and ordering constraints.
- Manifest byte hashes and record counts.
- Exact upstream manifest/build references.
- Portability checks and runtime-locator separation.

The distribution summaries—section, authority, language—may remain useful as optional diagnostics, but they are not acceptance criteria.

### Updated R3 disposition

| Component | Disposition |
|---|---|
| `manifest_builder.py` | ADAPT |
| `hashing.py` | ADAPT; canonical primitives already exist |
| `metadata_validator.py` | REBUILD |
| `determinism_verifier.py` | ADAPT |
| `audit_report.py` | ADAPT reporting; rebuild audit logic |

### What this establishes

The R3 donor is not a complete corpus-control subsystem ready to promote. It is a collection of useful patterns whose legacy data model conflicts with the canonical contract. The existing `src/cics/provenance/` layer already provides the identity and hashing foundation, so R3 should build on that rather than replace it.

Next, inspect the remaining R3 component: `directory_builder.py`. It determines how the old controlled corpus layout and configuration were enforced. That will help us decide whether any of its policy-validation behavior belongs in canonical configuration or should remain a legacy corpus-specific concern.

```bash
sed -n '1,280p' recovery/donor_snapshots/R3/directory_builder.py
```

Still read-only.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Iterable \
&#x20;\
&#x20;\
CONFIG_PATH = Path("/home/kimberly/cics_v2/canonical_control_layer_config.json") \
&#x20;\
&#x20;\
class DirectoryStructureError(Exception): \
&#x20;   pass \
&#x20;\
&#x20;\
def load_config(config_path: Path = CONFIG_PATH) -> dict: \
&#x20;   return json.loads(config_path.read_text(encoding="utf-8")) \
&#x20;\
&#x20;\
def sources_root(base_root: Path) -> Path: \
&#x20;   return base_root.expanduser().resolve() / "corpora" / "coding" / "sources" \
&#x20;\
&#x20;\
def required_section_paths(root: Path, config: dict) -> list[Path]\: \
&#x20;   paths: list[Path] = [] \
&#x20;\
&#x20;   split_sections = set(config["authority_split_sections"]) \
&#x20;   non_split_sections = set(config["non_split_sections"]) \
&#x20;   cloud_children = list(config["cloud_provider_children"]) \
&#x20;\
&#x20;   for section in config["sections"]\: \
&#x20;       section_root = root / section \
&#x20;\
&#x20;       if section == "cloud_providers": \
&#x20;           for authority in ("official", "community"): \
&#x20;               for child in cloud_children: \
&#x20;                   paths.append(section_root / authority / child) \
&#x20;       elif section in split_sections: \
&#x20;           paths.append(section_root / "official") \
&#x20;           paths.append(section_root / "community") \
&#x20;       elif section in non_split_sections: \
&#x20;           paths.append(section_root) \
&#x20;       else: \
&#x20;           raise DirectoryStructureError(f"Section classification missing for: {section}") \
&#x20;\
&#x20;   return paths \
&#x20;\
&#x20;\
def allowed_controlled_children(section: str, config: dict) -> set[str]\: \
&#x20;   split_sections = set(config["authority_split_sections"]) \
&#x20;   non_split_sections = set(config["non_split_sections"]) \
&#x20;\
&#x20;   if section == "cloud_providers": \
&#x20;       return {"official", "community"} \
&#x20;\
&#x20;   if section in split_sections: \
&#x20;       return {"official", "community"} \
&#x20;\
&#x20;   if section in non_split_sections: \
&#x20;       return set() \
&#x20;\
&#x20;   raise DirectoryStructureError(f"Unknown section: {section}") \
&#x20;\
&#x20;\
def validate_controlled_layer(root: Path, config: dict) -> list[str]\: \
&#x20;   errors: list[str] = [] \
&#x20;\
&#x20;   if not root.exists(): \
&#x20;       errors.append(f"Missing sources root: {root}") \
&#x20;       return errors \
&#x20;\
&#x20;   expected_sections = set(config["sections"]) \
&#x20;   actual_top_level = {p.name for p in root.iterdir() if p.is_dir()} \
&#x20;\
&#x20;   missing_sections = sorted(expected_sections - actual_top_level) \
&#x20;   extra_sections = sorted(actual_top_level - expected_sections) \
&#x20;\
&#x20;   for name in missing_sections: \
&#x20;       errors.append(f"Missing required section directory: {root / name}") \
&#x20;   for name in extra_sections: \
&#x20;       errors.append(f"Unexpected top-level section directory: {root / name}") \
&#x20;\
&#x20;   split_sections = set(config["authority_split_sections"]) \
&#x20;   non_split_sections = set(config["non_split_sections"]) \
&#x20;   cloud_children = set(config["cloud_provider_children"]) \
&#x20;\
&#x20;   for section in sorted(expected_sections & actual_top_level): \
&#x20;       section_root = root / section \
&#x20;       child_dirs = {p.name for p in section_root.iterdir() if p.is_dir()} \
&#x20;       allowed_children = allowed_controlled_children(section, config) \
&#x20;\
&#x20;       if section == "cloud_providers": \
&#x20;           unexpected = sorted(child_dirs - allowed_children) \
&#x20;           missing = sorted(allowed_children - child_dirs) \
&#x20;\
&#x20;           for name in missing: \
&#x20;               errors.append(f"Missing required authority directory: {section_root / name}") \
&#x20;           for name in unexpected: \
&#x20;               errors.append(f"Unexpected controlled child in cloud_providers: {section_root / name}") \
&#x20;\
&#x20;           for authority in sorted(allowed_children & child_dirs): \
&#x20;               authority_root = section_root / authority \
&#x20;               provider_dirs = {p.name for p in authority_root.iterdir() if p.is_dir()} \
&#x20;               missing_providers = sorted(cloud_children - provider_dirs) \
&#x20;               extra_providers = sorted(provider_dirs - cloud_children) \
&#x20;\
&#x20;               for name in missing_providers: \
&#x20;                   errors.append(f"Missing required cloud provider directory: {authority_root / name}") \
&#x20;               for name in extra_providers: \
&#x20;                   errors.append(f"Unexpected cloud provider directory: {authority_root / name}") \
&#x20;\
&#x20;       elif section in split_sections: \
&#x20;           unexpected = sorted(child_dirs - allowed_children) \
&#x20;           missing = sorted(allowed_children - child_dirs) \
&#x20;\
&#x20;           for name in missing: \
&#x20;               errors.append(f"Missing required authority directory: {section_root / name}") \
&#x20;           for name in unexpected: \
&#x20;               errors.append(f"Unexpected controlled child in split section: {section_root / name}") \
&#x20;\
&#x20;       elif section in non_split_sections: \
&#x20;           if child_dirs: \
&#x20;               errors.append( \
&#x20;                   f"Non-split section has controlled-layer subdirectories but must not: {section_root}" \
&#x20;               ) \
&#x20;       else: \
&#x20;           errors.append(f"Unknown section classification: {section}") \
&#x20;\
&#x20;   return errors \
&#x20;\
&#x20;\
def create_required_structure(base_root: Path, config: dict) -> Path: \
&#x20;   root = sources_root(base_root) \
&#x20;   root.mkdir(parents=True, exist_ok=True) \
&#x20;\
&#x20;   for path in required_section_paths(root, config): \
&#x20;       path.mkdir(parents=True, exist_ok=True) \
&#x20;\
&#x20;   return root \
&#x20;\
&#x20;\
def build_and_validate(base_root: Path, config_path: Path = CONFIG_PATH) -> Path: \
&#x20;   config = load_config(config_path) \
&#x20;   root = create_required_structure(base_root, config) \
&#x20;   errors = validate_controlled_layer(root, config) \
&#x20;\
&#x20;   if errors: \
&#x20;       raise DirectoryStructureError("\\\n".join(errors)) \
&#x20;\
&#x20;   return root \
&#x20;\
&#x20;\
def main() -> None: \
&#x20;   base_root = Path("/home/kimberly/cics_v2") \
&#x20;   root = build_and_validate(base_root) \
&#x20;   print(f"[OK] Directory structure ready: {root}") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main() \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

R3 `directory_builder.py` is **KEEP as a reference for corpus-specific policy validation, but do not promote it into the universal CICS intake layer**.

It contains useful behavior:
- Declarative section classification.
- Explicit validation of required and unexpected directories.
- Authority-split versus non-split section handling.
- Cloud-provider directory validation.
- Separation between structure creation and validation.

There are two important concerns:

1. `build_and_validate()` creates directories before validating them. That is appropriate for an explicit initialization operation, but canonical intake must not silently mutate a source corpus to make it pass validation.
2. The absolute `CONFIG_PATH` and hard-coded `sources_root()` layout are specific to the recovered coding corpus. They should not become universal CICS assumptions.

The section/authority taxonomy belongs in versioned corpus policy, consistent with the contract. The generic manifest layer should consume policy decisions without hard-coding them.

### R3 corpus-control assessment

| Component | Disposition |
|---|---|
| Manifest serialization | ADAPT |
| BLAKE3 helpers | Already superseded by canonical provenance |
| Path-derived identity | REJECT |
| Partial metadata validator | REBUILD |
| Repeat-build verifier | ADAPT |
| Audit report | ADAPT reporting; rebuild audit logic |
| Directory builder | KEEP as corpus-policy reference |

**R3 is now sufficiently assessed to define its promotion boundary.** We should not start implementing it until we finish the dependency review: R1 artifact lifecycle is next in the contract's promotion order.

Inspect the R1 artifact metadata and state-machine implementation together:

```bash id="c9w3pz"
printf '%s\n' '--- ARTIFACT METADATA ---'
sed -n '1,260p' recovery/donor_snapshots/R1/artifact_meta.py
printf '\n%s\n' '--- ARTIFACT STATE ---'
sed -n '1,300p' recovery/donor_snapshots/R1/artifact_state.py
```

This will establish whether R1's lifecycle can be adapted to the canonical `artifact_metadata_v1` and append-only `artifact_event_v1` schemas. No artifact operations will be executed.

## User

--- ARTIFACT METADATA ---
#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path


def meta_path_for(artifact_path: Path) -> Path:
    return artifact_path.with_suffix(artifact_path.suffix + ".meta.json")


def load_metadata(meta_path: Path) -> dict:
    return json.loads(meta_path.read_text(encoding="utf-8"))


def save_metadata(meta_path: Path, data: dict) -> None:
    meta_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
--- ARTIFACT STATE ---
#!/usr/bin/env python3
from __future__ import annotations


VALID_STATES = {
    "STAGED",
    "APPROVED",
    "REJECTED",
    "COMMITTED",
}

ALLOWED_TRANSITIONS = {
    "STAGED": {"APPROVED", "REJECTED"},
    "APPROVED": {"COMMITTED"},
    "REJECTED": set(),
    "COMMITTED": set(),
}


def is_valid_state(state: str) -> bool:
    return state in VALID_STATES


def can_transition(current: str, target: str) -> bool:
    if current not in ALLOWED_TRANSITIONS:
        return False
    return target in ALLOWED_TRANSITIONS[current]

## Assistant

R1 `artifact_meta.py` and `artifact_state.py` are **KEEP as lifecycle references, ADAPT for canonical persistence**.

### `artifact_meta.py`

Useful:
- Metadata is stored separately from the artifact payload.
- Metadata path derivation is deterministic.
- Load/save responsibilities are isolated.

Not suitable as canonical persistence:
- Sidecar naming ties metadata to a filesystem artifact path.
- No schema validation.
- Pretty-printed JSON is not a canonical serialization contract.
- No explicit revision, content hash, lifecycle event, or portable identity enforcement.

Retain the separation of payload and metadata. Replace the sidecar persistence contract with `artifact_metadata_v1`, keeping filesystem locations as deployment/runtime attributes.

### `artifact_state.py`

<badge color="success">KEEP the state-machine model</badge>

The transition graph is simple and consistent with the intended lifecycle:

```text
STAGED ──► APPROVED ──► COMMITTED
   │
   └─────► REJECTED
```

Terminal states cannot transition further. This is a useful invariant to preserve.

However, `can_transition()` only answers whether a transition is allowed. It does not record who authorized it, when it happened, why it happened, or which metadata revision was affected.

Canonical implementation needs:
- Current state in `artifact_metadata_v1`.
- Every accepted transition appended to `artifact_event_v1`.
- Immutable artifact ID across revisions.
- Explicit revision increments.
- Validation that current state agrees with the event history.

**R1 disposition so far:** preserve the state machine; adapt metadata persistence; do not promote the sidecar implementation unchanged.

### Next: inspect the lifecycle operations

We need to see how the donor actually performs transitions and whether operations mutate metadata before or after recording them. Inspect the approval and rejection paths:

```bash
printf '%s\n' '--- APPROVE ---'
sed -n '1,280p' recovery/donor_snapshots/R1/approve_artifact.py
printf '\n%s\n' '--- REJECT ---'
sed -n '1,280p' recovery/donor_snapshots/R1/reject_artifact.py
```

Read-only inspection.

## User

--- APPROVE ---
#!/usr/bin/env python3
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata, meta_path_for, save_metadata  # noqa: E402
from artifact_paths import STAGING_ROOT, resolve_staging_artifact  # noqa: E402
from artifact_state import can_transition  # noqa: E402


TARGET_STATE = "APPROVED"


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def resolve_meta_path(raw_path: str) -> Path:
    try:
        artifact_path = resolve_staging_artifact(raw_path)
    except ValueError:
        fail(f"Artifact must be inside staging root: {STAGING_ROOT}")

    return meta_path_for(artifact_path)


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python ~/cics/approve_artifact.py <staged_artifact_path>")

    meta_path = resolve_meta_path(sys.argv[1])

    if not meta_path.exists():
        fail(f"Metadata file not found: {meta_path}")

    data = load_metadata(meta_path)
    current_state = data.get("status")

    if not can_transition(current_state, TARGET_STATE):
        fail(f"Invalid state transition: {current_state} -> {TARGET_STATE}")

    data["status"] = TARGET_STATE
    data["approved_utc"] = datetime.now(timezone.utc).isoformat()

    save_metadata(meta_path, data)

    print(f"[OK] Approved artifact: {meta_path}")


if __name__ == "__main__":
    main()
--- REJECT ---
#!/usr/bin/env python3
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata, meta_path_for, save_metadata  # noqa: E402
from artifact_paths import STAGING_ROOT, resolve_staging_artifact  # noqa: E402
from artifact_state import can_transition  # noqa: E402


TARGET_STATE = "REJECTED"


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def resolve_meta_path(raw_path: str) -> Path:
    try:
        artifact_path = resolve_staging_artifact(raw_path)
    except ValueError:
        fail(f"Artifact must be inside staging root: {STAGING_ROOT}")

    return meta_path_for(artifact_path)


def main() -> None:
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        fail("Usage: python ~/cics/reject_artifact.py <staged_artifact_path> [reason]")

    meta_path = resolve_meta_path(sys.argv[1])

    if not meta_path.exists():
        fail(f"Metadata file not found: {meta_path}")

    reason = sys.argv[2] if len(sys.argv) == 3 else "No reason provided."

    data = load_metadata(meta_path)
    current_state = data.get("status")

    if not can_transition(current_state, TARGET_STATE):
        fail(f"Invalid state transition: {current_state} -> {TARGET_STATE}")

    data["status"] = TARGET_STATE
    data["rejected_utc"] = datetime.now(timezone.utc).isoformat()
    data["rejection_reason"] = reason

    save_metadata(meta_path, data)

    print(f"[OK] Rejected artifact: {meta_path}")


if __name__ == "__main__":
    main()

## Assistant

These operations confirm that R1 has a usable lifecycle concept, but its persistence model is not sufficient for the canonical contract.

### Approval and rejection assessment

| Behavior | Assessment |
|---|---|
| Resolve artifact within staging root | KEEP as a security boundary |
| Check allowed state transition | KEEP |
| Change current status | ADAPT |
| Record UTC timestamp | KEEP the evidence; move it into an event |
| Record rejection reason | KEEP the evidence; move it into an event |
| Rewrite sidecar metadata | REPLACE with governed metadata and append-only events |

**Two important gaps:**

1. Approval and rejection overwrite the previous metadata state. There is no durable transition history.
2. Neither operation records an actor, authorization evidence, or metadata revision. A timestamp alone does not establish an auditable authorization.

The canonical event should capture at least the artifact ID, event ID, transition, timestamp, actor/authority, reason or decision evidence, and applicable revision, subject to the actual schema.

### R1 disposition

The lifecycle state machine is salvageable. The operational scripts are not suitable for direct promotion. We should preserve their policy behavior while implementing transitions through a single canonical lifecycle service that validates metadata, appends events, and updates current state consistently.

### Next: inspect commit and promotion

These determine whether the donor has additional lifecycle safeguards around the transition from approval to committed storage.

```bash
printf '%s\n' '--- PROMOTE ---'
sed -n '1,320p' recovery/donor_snapshots/R1/promote_artifact.py
printf '\n%s\n' '--- DELETE COMMITTED ---'
sed -n '1,280p' recovery/donor_snapshots/R1/delete_committed_artifact.py
```

Read-only inspection.

## User

--- PROMOTE ---
#!/usr/bin/env python3
from __future__ import annotations

import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata, meta_path_for, save_metadata  # noqa: E402
from artifact_paths import COMMITTED_ROOT, STAGING_ROOT, resolve_staging_artifact  # noqa: E402
from artifact_state import can_transition  # noqa: E402


TARGET_STATE = "COMMITTED"


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def resolve_staged_artifact_path(raw_path: str) -> Path:
    try:
        artifact_path = resolve_staging_artifact(raw_path)
    except ValueError:
        fail(f"Artifact must be inside staging root: {STAGING_ROOT}")

    if not artifact_path.exists():
        fail(f"Artifact not found: {artifact_path}")

    return artifact_path


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python ~/cics/promote_artifact.py <staged_artifact_path>")

    staged_artifact = resolve_staged_artifact_path(sys.argv[1])
    staged_meta = meta_path_for(staged_artifact)

    if not staged_meta.exists():
        fail(f"Metadata file not found: {staged_meta}")

    data = load_metadata(staged_meta)
    current_state = data.get("status")

    if not can_transition(current_state, TARGET_STATE):
        fail(f"Invalid state transition: {current_state} -> {TARGET_STATE}")

    relative_path = staged_artifact.relative_to(STAGING_ROOT)
    committed_artifact = COMMITTED_ROOT / relative_path
    committed_meta = meta_path_for(committed_artifact)

    committed_artifact.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(staged_artifact, committed_artifact)

    data["status"] = TARGET_STATE
    data["committed_utc"] = datetime.now(timezone.utc).isoformat()
    data["committed_path"] = str(committed_artifact)

    save_metadata(committed_meta, data)

    print(f"[OK] Promoted artifact: {committed_artifact}")
    print(f"[OK] Wrote committed metadata: {committed_meta}")


if __name__ == "__main__":
    main()
--- DELETE COMMITTED ---
#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata, meta_path_for  # noqa: E402
from artifact_paths import COMMITTED_ROOT, resolve_path  # noqa: E402


REQUIRED_STATUS = "COMMITTED"


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def resolve_committed_artifact(raw_path: str) -> Path:
    artifact_path = resolve_path(raw_path)

    try:
        artifact_path.relative_to(COMMITTED_ROOT)
    except ValueError:
        fail(f"Artifact must be inside committed root: {COMMITTED_ROOT}")

    if not artifact_path.exists():
        fail(f"Committed artifact not found: {artifact_path}")

    return artifact_path


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python ~/cics/delete_committed_artifact.py <committed_artifact_path>")

    artifact_path = resolve_committed_artifact(sys.argv[1])
    meta_path = meta_path_for(artifact_path)

    if not meta_path.exists():
        fail(f"Metadata file not found: {meta_path}")

    data = load_metadata(meta_path)
    status = data.get("status")

    if status != REQUIRED_STATUS:
        fail(f"Refusing to delete committed artifact in status {status}. Required status: {REQUIRED_STATUS}")

    meta_path.unlink()
    artifact_path.unlink()

    print(f"[OK] Deleted committed artifact: {artifact_path}")
    print(f"[OK] Deleted metadata: {meta_path}")


if __name__ == "__main__":
    main()

## Assistant

The promotion script exposes a significant lifecycle issue: **the donor copies an artifact into committed storage and creates a new metadata sidecar, but does not preserve an append-only transition history.**

### Promotion assessment

**KEEP / ADAPT**
- Staging-root containment check.
- Requirement that the artifact exists.
- Approval prerequisite for commitment.
- Preservation of relative directory organization.
- Copying the artifact into committed storage.

**REBUILD**
- Metadata transition and persistence.
- Commit operation's failure handling and consistency guarantees.
- Lifecycle event recording.

Specific problems:

1. `shutil.copy2()` is followed by metadata writing without atomic promotion or rollback handling. A failure can leave an orphaned committed artifact.
2. The committed path is written into metadata as an absolute path, violating portable identity requirements.
3. No content hash is verified before or after copying.
4. The staged metadata remains in place with its previous state. There is no explicit reconciliation between staging and committed records.
5. `delete_committed_artifact.py` deletes both metadata and payload. That destroys the historical record rather than preserving an auditable lifecycle.

### Revised R1 disposition

| Component | Disposition |
|---|---|
| State transition graph | KEEP |
| Metadata separation | ADAPT |
| Approval/rejection policy | KEEP as policy behavior |
| Promotion workflow | REBUILD around canonical lifecycle service |
| Committed deletion | REBUILD; preserve metadata and event history |
| Append-only event history | Required new canonical behavior |

The canonical contract's separation between current artifact state and append-only events is essential here. Deletion should be represented as a governed lifecycle event or tombstone, not silent erasure of the record.

### Next: inspect staging

We need to establish how artifact IDs, initial metadata, and content hashes are assigned. Inspect the staging operation and its input preparation:

```bash
printf '%s\n' '--- STAGE ---'
sed -n '1,320p' recovery/donor_snapshots/R1/stage_artifact.py
printf '\n%s\n' '--- ARTIFACT INPUT ---'
sed -n '1,280p' recovery/donor_snapshots/R1/artifact_input.py
```

Read-only. This completes the core R1 identity-to-lifecycle path.

## User

--- STAGE ---
#!/usr/bin/env python3
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_input import parse_file_spec  # noqa: E402
from artifact_meta import meta_path_for, save_metadata  # noqa: E402
from artifact_paths import STAGING_ROOT, resolve_staging_artifact  # noqa: E402


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def build_metadata(output_path: Path, content: str) -> dict:
    return {
        "file_path": str(output_path),
        "staging_root": str(STAGING_ROOT),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "size_bytes": len(content.encode("utf-8")),
        "status": "STAGED",
    }


def main() -> None:
    raw = sys.stdin.read()
    if not raw.strip():
        fail("No input received on stdin.")

    try:
        raw_path, content = parse_file_spec(raw)
    except ValueError as exc:
        fail(str(exc))

    try:
        output_path = resolve_staging_artifact(raw_path)
    except ValueError:
        fail(f"Refusing to write outside staging root: {STAGING_ROOT}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")

    meta = build_metadata(output_path, content)
    meta_path = meta_path_for(output_path)
    save_metadata(meta_path, meta)

    print(f"[OK] Wrote staged file: {output_path}")
    print(f"[OK] Wrote metadata: {meta_path}")


if __name__ == "__main__":
    main()
--- ARTIFACT INPUT ---
#!/usr/bin/env python3
from __future__ import annotations

import re


PATTERN = re.compile(r"^FILE_PATH:\s*(.+?)\nCONTENT:\n(.*)\Z", re.DOTALL)


def parse_file_spec(raw: str) -> tuple[str, str]:
    match = PATTERN.match(raw)
    if not match:
        raise ValueError(
            "Input did not match expected format:\n"
            "FILE_PATH: <path>\n"
            "CONTENT:\n"
            "<file contents>"
        )
    return match.group(1), match.group(2)

## Assistant

R1 staging confirms that the donor's lifecycle begins without a canonical artifact identity.

### Staging assessment

**Useful behavior to retain**
- Explicit input envelope (`FILE_PATH` and `CONTENT`).
- Staging-root containment.
- UTF-8 content handling.
- Initial `STAGED` state.
- Recording creation time and byte size.

**Problems requiring replacement**
1. No artifact ID is assigned.
2. No BLAKE3 content hash is recorded.
3. `file_path` and `staging_root` are absolute filesystem paths in metadata.
4. The payload is written before metadata, without atomicity or cleanup if metadata writing fails.
5. Re-staging an existing path can overwrite its payload and sidecar without a revision or event.
6. `parse_file_spec()` is a minimal transport parser, not a validated artifact-registration contract.

The canonical artifact identity must be assigned at staging and remain unchanged through approval, rejection, commitment, revision, and governed deletion. Content hashes must describe the actual staged bytes, not merely an in-memory string's calculated size.

### R1 lifecycle conclusion

<badge color="success">Donor concepts salvageable</badge>

| Area | Final disposition |
|---|---|
| State machine | KEEP |
| Input-envelope concept | ADAPT |
| Staging-root containment | KEEP as runtime security policy |
| Metadata sidecar | REPLACE |
| Initial metadata construction | REBUILD |
| Approval/rejection operations | ADAPT through canonical lifecycle service |
| Promotion | REBUILD |
| Deletion | REBUILD with retained audit history |

R1 is not a promotion-ready implementation. Its state machine and policy behavior are useful donors, but the operational lifecycle must be rebuilt around the existing canonical identity helpers and the two artifact schemas.

### Next: inspect the canonical artifact schemas

This is the point where we should stop inferring fields from donor code and compare it directly with the canonical contract.

```bash id="u7p9q2"
printf '%s\n' '--- ARTIFACT METADATA SCHEMA ---'
cat schemas/artifact_metadata_v1.json
printf '\n%s\n' '--- ARTIFACT EVENT SCHEMA ---'
cat schemas/artifact_event_v1.json
```

Read-only. After this, we can define the exact R1-to-CICS adaptation boundary rather than continue reviewing scripts individually.

## User

\--- ARTIFACT METADATA SCHEMA --- \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Metadata v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_metadata.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "status": {"enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED"]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "created_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "created_by": {"type": "string", "minLength": 1}, \
&#x20;   "current_revision": {"type": "integer", "minimum": 1}, \
&#x20;   "filename": {"type": "string", "minLength": 1}, \
&#x20;   "media_type": {"type": "string", "minLength": 1}, \
&#x20;   "staging_locator": {"type": ["string", "null"]}, \
&#x20;   "committed_locator": {"type": ["string", "null"]}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "notes": {"type": "string"} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "artifact_id", "status", "content_hash", "created_at_utc", "created_by", "current_revision"], \
&#x20; "additionalProperties": false \
} \
&#x20;\
\--- ARTIFACT EVENT SCHEMA --- \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Artifact Event v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.artifact_event.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "event_id": {"type": "string", "minLength": 1}, \
&#x20;   "artifact_id": {"type": "string", "pattern": "^art\_[a-f0-9]{32}$"}, \
&#x20;   "event_type": {"enum": ["STAGED", "APPROVED", "REJECTED", "PROMOTED", "CONTENT_REVISED", "DELETED_FROM_STAGING", "DELETED_FROM_COMMITTED", "PURGED"]}, \
&#x20;   "occurred_at_utc": {"type": "string", "format": "date-time"}, \
&#x20;   "actor": {"type": "string", "minLength": 1}, \
&#x20;   "from_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "to_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "reason": {"type": "string"}, \
&#x20;   "revision": {"type": "integer", "minimum": 1}, \
&#x20;   "previous_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true}, \
&#x20;   "operation_metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "event_id", "artifact_id", "event_type", "occurred_at_utc", "actor", "from_status", "to_status", "content_hash\
"], \
&#x20; "additionalProperties": false \
} \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The canonical schemas clarify the intended R1 replacement. They also expose a few contract details that need attention before implementation.

### 1. Metadata schema: `artifact_metadata_v1`

The canonical record provides the durable identity and current state:

- `artifact_id`: immutable `art_` identifier.
- `content_hash`: BLAKE3 hash of the current governed content.
- `current_revision`: starts at 1 and changes only for an explicit content revision.
- `status`: current lifecycle state.
- `created_at_utc` and `created_by`: creation provenance.
- `filename`, `media_type`: descriptive metadata.
- `staging_locator` and `committed_locator`: nullable deployment locators, not identity.
- `source_evidence_refs`: provenance references.

This replaces the donor's path-based sidecar metadata model.

### 2. Event schema: `artifact_event_v1`

The event record provides the historical audit trail:

- `event_id` and `artifact_id`.
- `event_type`.
- `occurred_at_utc` and `actor`.
- `from_status` and `to_status`.
- `content_hash` and optional revision/change evidence.
- `reason`, `source_evidence_refs`, and `operation_metadata`.

The event types cover staging, approval, rejection, promotion, content revision, deletion from either storage tier, and purging.

### 3. Schema issues to resolve

I see three points worth addressing before implementing the lifecycle service:

1. **Revision evidence:** `previous_content_hash` is optional, but the schema does not require it for `CONTENT_REVISED`. That relationship should be enforced by semantic validation.
2. **Event sequencing:** the schema does not enforce legal transitions or require event revisions to agree with current metadata. That belongs in lifecycle validation.
3. **Event identity:** `event_id` only requires a nonempty string. We should decide whether it needs a canonical ID format and uniqueness enforcement.

One additional distinction: `DELETED_FROM_COMMITTED` and `PURGED` are event types, but the metadata status enum has no deleted or purged state. That can work if deletion is represented as a separate lifecycle/tombstone condition, but the contract must explicitly define how current state and storage locators behave afterward.

### 4. R1-to-CICS promotion boundary

| Donor behavior | Canonical replacement |
|---|---|
| Initial staging metadata | `artifact_metadata_v1` + `STAGED` event |
| Approval timestamp | `APPROVED` event |
| Rejection timestamp/reason | `REJECTED` event |
| Committed path | `committed_locator` |
| Promotion timestamp | `PROMOTED` event |
| Content modification | Revision increment + `CONTENT_REVISED` event |
| Physical deletion | Governed deletion/purge event; retain audit history |

**Assessment:** R1's lifecycle policy is salvageable, but its persistence and operational implementation are not. The canonical schemas are the authority.

### Next: verify the canonical schema tests

Before deciding whether the schemas themselves need changes, inspect their existing tests:

```bash
sed -n '1,320p' tests/unit/test_schemas.py
```

This is the last targeted inspection needed for the R1 schema boundary. After that, I can consolidate the R1 and R3 findings into a promotion plan, identify any contract gaps, and distinguish required implementation from optional enhancements.

## User

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError


SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"

EXPECTED_SCHEMAS = {
    "source_record_v1.json",
    "document_record_v1.json",
    "message_record_v1.json",
    "conversation_graph_record_v1.json",
    "graph_node_record_v1.json",
    "graph_edge_record_v1.json",
    "chunk_record_v1.json",
    "embedding_manifest_record_v1.json",
    "vector_payload_v1.json",
    "artifact_metadata_v1.json",
    "artifact_event_v1.json",
    "entity_v1.json",
}


def load_schema(filename: str) -> dict:
    return json.loads(
        (SCHEMA_ROOT / filename).read_text(encoding="utf-8")
    )


def graph_node_record() -> dict:
    return {
        "schema_id": "cics.graph_node_record.v1",
        "schema_version": 1,
        "node_id": "node_" + "a" * 64,
        "document_id": "doc_" + "b" * 64,
        "native_node_id": "native-node-1",
        "parent_node_id": None,
        "child_node_ids": [],
        "message_id": None,
        "source_locator": {
            "locator_type": "conversation_graph_node",
            "value": "native-node-1",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }


def conversation_graph_record() -> dict:
    return {
        "schema_id": "cics.conversation_graph_record.v1",
        "schema_version": 1,
        "document_id": "doc_" + "b" * 64,
        "current_node_id": "node_" + "a" * 64,
        "source_locator": {
            "locator_type": "conversation",
            "value": "native-conversation-1",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }



def graph_edge_record() -> dict:
    return {
        "schema_id": "cics.graph_edge_record.v1",
        "schema_version": 1,
        "edge_id": "edge_" + "a" * 64,
        "document_id": "doc_" + "b" * 64,
        "relationship_type": "parent_child",
        "source_endpoint": {
            "native_node_id": "native-parent",
            "node_id": "node_" + "c" * 64,
            "resolution_status": "resolved",
            "candidate_node_ids": [],
        },
        "target_endpoint": {
            "native_node_id": "native-missing",
            "node_id": None,
            "resolution_status": "unresolved",
            "candidate_node_ids": [],
        },
        "edge_ordinal": 0,
        "source_locator": {
            "locator_type": "mapping_edge",
            "value": "native-parent/children/0",
        },
        "parser_id": "chatgpt_export",
        "parser_version": "1.0.0",
    }


def test_graph_edge_record_preserves_unresolved_endpoint() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    Draft202012Validator(schema).validate(graph_edge_record())


def test_graph_edge_record_preserves_ambiguous_endpoint_candidates() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    record = graph_edge_record()
    record["target_endpoint"] = {
        "native_node_id": "native-ambiguous",
        "node_id": None,
        "resolution_status": "ambiguous",
        "candidate_node_ids": ["node_" + "d" * 64, "node_" + "e" * 64],
    }

    Draft202012Validator(schema).validate(record)


def test_graph_edge_record_rejects_invalid_endpoint_identity() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    record = graph_edge_record()
    record["source_endpoint"]["node_id"] = "msg_" + "c" * 64

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_graph_edge_record_rejects_undeclared_properties() -> None:
    schema = load_schema("graph_edge_record_v1.json")
    record = graph_edge_record()
    record["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_required_schema_family_exists() -> None:
    actual = {path.name for path in SCHEMA_ROOT.glob("*.json")}
    assert EXPECTED_SCHEMAS <= actual


def test_schema_family_is_valid_draft_2020_12() -> None:
    for path in sorted(SCHEMA_ROOT.glob("*.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        assert schema["additionalProperties"] is False


def test_graph_node_record_accepts_root_without_message() -> None:
    schema = load_schema("graph_node_record_v1.json")
    Draft202012Validator(schema).validate(graph_node_record())


def test_graph_node_record_accepts_ordered_children_and_message() -> None:
    schema = load_schema("graph_node_record_v1.json")
    record = graph_node_record()
    record.update(
        {
            "parent_node_id": "node_" + "c" * 64,
            "child_node_ids": [
                "node_" + "d" * 64,
                "node_" + "e" * 64,
            ],
            "message_id": "msg_" + "f" * 64,
        }
    )

    Draft202012Validator(schema).validate(record)


def test_graph_node_record_requires_explicit_nullable_fields() -> None:
    schema = load_schema("graph_node_record_v1.json")

    for field in ("parent_node_id", "child_node_ids", "message_id"):
        record = graph_node_record()
        del record[field]

        with pytest.raises(ValidationError):
            Draft202012Validator(schema).validate(record)


def test_graph_node_record_rejects_invalid_references() -> None:
    schema = load_schema("graph_node_record_v1.json")

    invalid_cases = (
        ("node_id", "msg_" + "a" * 64),
        ("parent_node_id", "doc_" + "b" * 64),
        ("message_id", "node_" + "c" * 64),
        ("child_node_ids", ["node_invalid"]),
    )

    for field, value in invalid_cases:
        record = graph_node_record()
        record[field] = value

        with pytest.raises(ValidationError):
            Draft202012Validator(schema).validate(record)


def test_graph_node_record_rejects_duplicate_children() -> None:
    schema = load_schema("graph_node_record_v1.json")
    record = graph_node_record()
    child_id = "node_" + "d" * 64
    record["child_node_ids"] = [child_id, child_id]

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_graph_node_record_rejects_undeclared_properties() -> None:
    schema = load_schema("graph_node_record_v1.json")
    record = graph_node_record()
    record["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_accepts_current_node() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    Draft202012Validator(schema).validate(conversation_graph_record())


def test_conversation_graph_record_accepts_null_current_node() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    record["current_node_id"] = None

    Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_requires_explicit_current_node() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    del record["current_node_id"]

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_rejects_invalid_current_node_id() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    record["current_node_id"] = "msg_" + "a" * 64

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)


def test_conversation_graph_record_rejects_undeclared_properties() -> None:
    schema = load_schema("conversation_graph_record_v1.json")
    record = conversation_graph_record()
    record["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(record)

## Assistant

The schema tests confirm that the canonical schema layer is already using the correct validation engine: **JSON Schema Draft 2020-12**. They also provide useful coverage of structural graph records and unresolved/ambiguous edge endpoints.

However, there is an important distinction between schema validity and system-level integrity.

## 1. What the tests establish

| Area | Assessment |
|---|---|
| Required schema family | Tested |
| Draft 2020-12 compatibility | Tested |
| Undeclared properties | Rejected |
| Graph nodes without messages | Supported |
| Explicit nullable graph references | Tested |
| Ordered child references | Tested |
| Duplicate child references | Rejected |
| Unresolved graph endpoints | Supported |
| Ambiguous graph endpoints | Supported |
| Invalid endpoint identity types | Rejected |

The tests are meaningful, not merely schema-presence checks.

## 2. Remaining test gaps

These are not reasons to discard the schemas. They identify work for the next validation layer.

- Artifact metadata and event schemas have no corresponding behavior tests in this file.
- No event-sequence tests enforce the artifact state machine.
- No referential-integrity tests connect records across manifests.
- No manifest serialization, hash, ordering, or relocation tests.
- No test verifies that an artifact's current metadata agrees with its event history.
- The graph tests validate individual records, not complete graph relationships.

The existing graph validator's tree-projection limitations also remain relevant: accepting graph-edge records does not yet establish general graph integrity.

## 3. Consolidated donor assessment

<box border radius="lg" gap={3} padding={3}>
  **R3 — Corpus control**

  <badge color="success">Assessment complete</badge>
  - Adapt canonical manifest serialization concepts.
  - Reuse canonical BLAKE3 infrastructure.
  - Rebuild metadata validation around Draft 2020-12.
  - Adapt determinism verification and reporting.
  - Keep directory taxonomy as corpus-specific policy.

  <divider color="subtle"/>
  **R1 — Artifact lifecycle**

  <badge color="success">Core assessment complete</badge>
  - Keep the state-transition policy.
  - Adapt staging, approval, rejection, and promotion behavior.
  - Replace sidecar persistence with canonical metadata.
  - Rebuild lifecycle operations around append-only events.
  - Preserve historical records during deletion and purging.
</box>

## 4. What this means for CICS

The existing canonical foundation is stronger than either donor's implementation. We should not import their legacy identity, serialization, or validation systems.

The remaining implementation work falls into these areas:

1. Shared schema registry and validation infrastructure.
2. Canonical manifest writer/reader and companion metadata.
3. Cross-manifest referential and sequence validation.
4. General graph-edge emission and integrity validation.
5. R3 corpus-control integration.
6. R1 artifact lifecycle integration.
7. Acceptance tests for portability, determinism, and auditability.

Chunking, embeddings, and Qdrant remain downstream and blocked until the consolidation gates pass.

## 5. Next step: verify current canonical artifact identity support

Before defining the implementation plan, I want to confirm how the existing identity module generates artifact IDs. This avoids designing a second identity mechanism.

Run:

```bash
grep -n -A45 -B12 -E 'artifact_id|new_artifact|validate_artifact' src/cics/provenance/identity.py
```

This is the final targeted inspection I need before presenting the implementation sequence and explicit acceptance gates. No files need to be changed yet.

## User

194-        "implementation_version": implementation_version, \
195-    } \
196- \
197-    for key, value in projection.items(): \
198-        if key == "model_revision" or key == "vector_dimension": \
199-            continue \
200-        if not isinstance(value, str) or not value.strip(): \
201-            raise ValueError(f"{key} must be non-empty") \
202- \
203-    return \_hash_id("emb", canonical_json_bytes(projection)) \
204- \
205- \
206:def **new_artifact**\_id() -> str: \
207-    return f"art\_{uuid.uuid4().hex}" \
208- \
209- \
210-def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
211-    match = \_HASH_ID_RE.fullmatch(value) \
212-    if not match: \
213-        raise ValueError(f"Invalid canonical hash ID: {value!r}") \
214-    if expected_prefix is not None and match.group(1) != expected_prefix: \
215-        raise ValueError(f"Expected {expected_prefix}\_ ID, got {value!r}") \
216-    return value \
217- \
218- \
219:def **validate_artifact**\_id(value: str) -> str: \
220-    if not \_ARTIFACT_ID_RE.fullmatch(value): \
221-        raise ValueError(f"Invalid artifact ID: {value!r}") \
222-    return value \
223- \
224- \
225-def validate_entity_id(value: str) -> str: \
226-    if not \_ENTITY_ID_RE.fullmatch(value): \
227-        raise ValueError(f"Invalid governed entity ID: {value!r}") \
228-    return value\
&#x20;\
&#x20;

## Assistant

The canonical identity layer already supports R1's artifact identity requirements.

- `new_artifact_id()` generates UUID-based `art_` identifiers.
- `validate_artifact_id()` enforces the artifact ID format.
- This matches the `artifact_metadata_v1` and `artifact_event_v1` schemas.
- No new artifact identity mechanism is needed.

One important distinction: artifact IDs are intentionally UUID-based rather than content-addressed. The content hash identifies the current governed content; the artifact ID identifies the persistent artifact across revisions.

## Consolidation assessment

The donor review establishes that CICS should preserve selected behavior, not promote either donor system wholesale.

| Foundation | Current position | Remaining work |
|---|---|---|
| Provenance identity and hashing | Implemented | Reuse |
| Canonical record schemas | Implemented | Expand tests |
| ChatGPT export parser | Implemented and tested | Graph-edge emission |
| Graph validation | Partial | General edge integrity |
| Configuration projections | Implemented locally | Retain and test |
| Schema registry | Not established | Implement |
| Manifest serialization and metadata | Not established | Implement |
| Cross-manifest validation | Not established | Implement |
| R3 corpus controls | Donor assessed | Integrate as policy |
| R1 artifact lifecycle | Donor assessed | Implement canonical service |

The parser has already passed the real-corpus structural check, and the full test suite previously passed 113 tests. Those are useful milestones, but they do not satisfy the manifest and referential-integrity acceptance gates.

## Recommended implementation sequence

1. **Shared schema infrastructure:** centralize Draft 2020-12 schema loading, validation, and format checking.
2. **Canonical manifests:** implement schema-ordered JSONL serialization, deterministic record ordering, BLAKE3 byte hashes, and companion metadata.
3. **Corpus controls:** integrate R3's useful policy behavior without its path-derived identity or hard-coded paths.
4. **Referential integrity:** validate source/document/message/graph relationships, including unresolved and ambiguous edge evidence.
5. **Artifact lifecycle:** implement R1's state machine through canonical metadata and append-only events.
6. **Acceptance testing:** test deterministic rebuilds, relocation portability, manifest hashes, event sequencing, and cross-manifest integrity.

Chunking, embeddings, and Qdrant remain out of scope until these gates pass.

## Proposed next action

I recommend starting with the shared schema infrastructure. It is the lowest-level missing dependency and will support both manifest validation and the artifact lifecycle.

No implementation has been performed as part of this review.

**Do you authorize beginning that implementation, with the existing CICS consolidation constraints and one command at a time?**
