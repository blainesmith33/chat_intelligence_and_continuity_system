# Explain Data Export (42)

- Conversation ID: `6b0b5901-f4c0-83e8-a748-37f28a40d6de`
- Exported: 2026-12-08T21:58:51.646Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

`stage_artifact.py` implements the basic staging operation, but it is not safe to promote unchanged into CICS.

### What is reusable

- A dedicated staging entry point.
- Explicit rejection of paths outside the staging root.
- Creation of parent directories when needed.
- Metadata creation at the time of staging.
- Clear failure messages and nonzero exit behavior.

### Problems to address

1. **The policy loader is bypassed.** The script imports `STAGING_ROOT` from `artifact_paths.py`, which hardcodes `~/cics/staging`. It never loads or validates `policies/roots.json`. The matching paths in the supplied policy file are coincidental, not a working policy integration.

2. **Existing artifacts can be overwritten.** `write_text()` silently replaces an existing staged artifact. There is no collision check or immutable artifact identity.

3. **Content and metadata are not written transactionally.** The content is written first and metadata second. A failure between those operations leaves an incomplete staged artifact.

4. **Metadata lacks integrity evidence.** It records a path, timestamp, size, and status, but no content hash, artifact ID, metadata schema version, or corresponding artifact event.

5. **Path containment needs stronger enforcement.** Resolving the path before checking containment is useful, but a separate check followed by a write leaves a possible symlink or filesystem race.

6. **Staging is not yet an authorization boundary.** Writing an artifact with `status: STAGED` is not itself a recorded, auditable lifecycle event.

**Disposition:** Retain the staging workflow concept. Replace its storage-policy integration, write semantics, metadata contract, and event handling.

## Next: inspect the input parser

```bash
sed -n '1,200p' recovery/donor_snapshots/R1/artifact_input.py
```

That will establish the donor's input format and whether it has any parsing behavior worth retaining.

## User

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

`artifact_input.py` is a deliberately narrow parser for a simple stdin envelope.

### Assessment

<badge color="success">Retain the input-envelope concept</badge>

It accepts:

```text
FILE_PATH: <path>
CONTENT:
<file contents>
```

The regular expression uses `re.DOTALL`, so multiline content is preserved. The non-greedy path capture also separates the path from the content at the first matching `CONTENT:` delimiter.

**Limitations:**

- No validation that the path is nonempty beyond the regex match.
- No explicit handling of carriage-return line endings.
- The envelope cannot safely represent arbitrary content that needs to preserve the delimiter structure without an escaping convention.
- It has no content encoding or size policy.
- It is not a general artifact-ingestion format.

**Disposition:** Retain only if this stdin envelope remains useful as an operator interface. It should not become a canonical CICS artifact format.

## R1 review: current findings

| Area | Disposition |
|---|---|
| State transitions | Adapt |
| Metadata sidecars | Adapt |
| Storage-root policy | Adapt |
| Path containment | Adapt |
| Staging workflow | Adapt substantially |
| Input envelope | Optional reuse |

The donor has a recognizable lifecycle design, but the pieces are not consistently integrated. In particular, staging bypasses the roots policy and writes content and metadata separately without atomicity or integrity verification.

## Next: inspect approval

```bash
sed -n '1,240p' recovery/donor_snapshots/R1/approve_artifact.py
```

We need to determine whether approval is an actual authorization operation or merely a metadata status change.

## User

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

## Assistant

Approval is currently a metadata mutation, not a durable authorization record.

### Assessment

<badge color="warning">Adapt; authorization mechanics are incomplete</badge>

The script does enforce two useful conditions:

- The target artifact must resolve inside the staging root.
- The current state must permit the `STAGED → APPROVED` transition.

It also records an approval timestamp.

However, it does not establish who authorized the operation, what exact artifact content was approved, or whether that content changed after approval.

### Specific deficiencies

1. **No content-hash verification:** approval trusts the metadata status without verifying the staged artifact.
2. **No actor identity:** `approved_utc` records when, not who.
3. **No authorization rationale:** no reason, decision reference, or policy basis.
4. **No append-only event:** the existing metadata is overwritten.
5. **No atomic update or concurrency protection:** simultaneous operations could produce inconsistent state.
6. **No schema validation:** arbitrary metadata can be approved if its `status` field passes the transition check.

The CICS design requires approval to be an explicit, attributable event bound to an immutable artifact identity and content hash.

**Disposition:** Retain the transition check and timestamp concept. Replace metadata mutation with validated authorization plus an append-only artifact event.

## Next: inspect rejection

```bash id="j8x6v2"
sed -n '1,240p' recovery/donor_snapshots/R1/reject_artifact.py
```

This completes the review of the two initial decision branches before we examine promotion and commitment.

## User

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

Rejection follows the same implementation pattern as approval: it validates the transition, then overwrites the metadata sidecar.

### Assessment

<badge color="warning">Adapt; rejection evidence is incomplete</badge>

Useful:
- Rejection is an explicit terminal state.
- A rejection timestamp is recorded.
- An optional reason is captured.
- Invalid transitions are refused.

Missing:
- Actor identity and authorization context.
- Required, structured rejection rationale.
- Content-hash verification.
- Append-only rejection event.
- Atomic state/event persistence.
- Schema validation.

One important policy question: the donor makes rejection terminal. That is a reasonable default for an immutable decision record, but reconsideration should happen through a new artifact or an explicitly governed supersession process—not by silently reopening the rejected artifact.

**Disposition:** Retain terminal rejection and reason capture; represent rejection as an append-only event.

## Next: inspect promotion

```bash id="8p6c2m"
sed -n '1,280p' recovery/donor_snapshots/R1/promote_artifact.py
```

Promotion is the critical boundary: it moves an approved artifact into committed storage. We need to establish whether that operation preserves identity, verifies content, and handles partial failure safely.

## User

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

## Assistant

This is the most consequential weakness found in R1 so far. The promotion operation copies an approved artifact into committed storage, but does not complete a safe, verifiable state transition.

### Assessment

<badge color="danger">Do not promote unchanged</badge>

### What it does correctly

- Requires the artifact to exist in staging.
- Requires a metadata sidecar.
- Checks that `APPROVED → COMMITTED` is allowed.
- Preserves the relative directory structure under the committed root.
- Uses `shutil.copy2()` to preserve basic filesystem metadata.

### Critical deficiencies

1. **No content integrity verification.** The source artifact is not hashed before or after copying. The committed copy is never compared with the approved content.

2. **The staging artifact remains in place.** The operation copies rather than moves. There is no explicit lifecycle policy for the remaining staged copy.

3. **No collision protection.** An existing committed artifact can be overwritten.

4. **No transactional promotion.** The committed content is written before its metadata. A failure can leave an orphaned artifact.

5. **The source metadata is not updated.** The staged sidecar remains `APPROVED`, while the committed sidecar becomes `COMMITTED`. Two conflicting representations of the same artifact can persist.

6. **The committed path is embedded in metadata.** That is a runtime locator, not portable artifact identity.

7. **No append-only commit event.** The operation records a timestamp in mutable metadata, not an auditable commitment event.

### CICS promotion requirement

Promotion should be a controlled transaction:

1. Validate the approved artifact and metadata against their schemas.
2. Verify the artifact's content hash.
3. Allocate a unique committed artifact destination without overwriting existing content.
4. Stage the copy in a temporary destination.
5. Verify the copied content hash.
6. Atomically publish the committed artifact and its validated metadata.
7. Record the commit event with artifact identity, content hash, actor, timestamp, and authorization evidence.
8. Reconcile lifecycle state against the event history.

A failed promotion must not leave an artifact that appears committed when it is not.

**Disposition:** Retain the relative-path preservation and copy-based staging concept. Replace the promotion procedure substantially.

## Next: inspect the remaining lifecycle operations

Let's inspect the explicit committed-artifact approval/deletion protections next:

```bash id="x3b6r8"
sed -n '1,240p' recovery/donor_snapshots/R1/delete_committed_artifact.py
```

This will tell us whether committed artifacts are treated as immutable or whether the donor permits direct destruction.

## User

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

This script confirms that R1 does not actually enforce committed-artifact immutability.

### Assessment

<badge color="danger">Reject direct deletion model</badge>

The script does one useful thing: it refuses deletion unless the metadata says `COMMITTED`, and it checks that the artifact is under the committed root.

But the operation then deletes both the metadata and the artifact:

```python
meta_path.unlink()
artifact_path.unlink()
```

This destroys the very evidence needed to audit the artifact's lifecycle.

### CICS implications

The contract separates artifact content, metadata, and append-only lifecycle events. Deletion should not erase that history.

A better model:

- Committed artifacts are immutable by default.
- Retirement or removal requires a separately authorized lifecycle operation.
- The operation records an append-only event.
- The artifact's identity, hash, and prior state remain auditable.
- Physical deletion, if ever permitted, follows a separate retention and authorization policy.

This matters especially for manifests, embedding builds, and vector-store receipts. Removing a physical artifact must not erase the record that it existed or what depended on it.

**Disposition:** Reject the deletion behavior. Retain only the root-containment and state-check concepts.

## Next: inspect staged-artifact deletion

```bash id="b8k2f4"
sed -n '1,240p' recovery/donor_snapshots/R1/delete_staged_artifact.py
```

We need to distinguish cleanup of uncommitted work from destruction of committed evidence.

## User

#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata, meta_path_for  # noqa: E402
from artifact_paths import STAGING_ROOT, resolve_path  # noqa: E402


ALLOWED_DELETE_STATES = {"STAGED", "REJECTED"}


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def resolve_staged_artifact(raw_path: str) -> Path:
    artifact_path = resolve_path(raw_path)

    try:
        artifact_path.relative_to(STAGING_ROOT)
    except ValueError:
        fail(f"Artifact must be inside staging root: {STAGING_ROOT}")

    if not artifact_path.exists():
        fail(f"Staged artifact not found: {artifact_path}")

    return artifact_path


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python ~/cics/delete_staged_artifact.py <staged_artifact_path>")

    artifact_path = resolve_staged_artifact(sys.argv[1])
    meta_path = meta_path_for(artifact_path)

    if not meta_path.exists():
        fail(f"Metadata file not found: {meta_path}")

    data = load_metadata(meta_path)
    status = data.get("status")

    if status not in ALLOWED_DELETE_STATES:
        fail(
            f"Refusing to delete staged artifact in status {status}. "
            f"Allowed delete states: {sorted(ALLOWED_DELETE_STATES)}"
        )

    meta_path.unlink()
    artifact_path.unlink()

    print(f"[OK] Deleted staged artifact: {artifact_path}")
    print(f"[OK] Deleted metadata: {meta_path}")


if __name__ == "__main__":
    main()

## Assistant

This operation makes a useful distinction between disposable staging material and committed artifacts, but it still destroys lifecycle evidence.

### Assessment

<badge color="warning">Adapt cleanup policy; replace deletion mechanics</badge>

**Useful:**
- Only permits deletion inside the staging root.
- Restricts deletion to `STAGED` and `REJECTED`.
- Refuses to delete approved artifacts.
- Keeps staging cleanup separate from committed-artifact handling.

**Missing:**
- Append-only deletion or purge event.
- Content-hash verification before deletion.
- Actor and authorization evidence.
- Retention policy and recovery mechanism.
- Atomic handling of artifact and sidecar deletion.
- Schema validation.

### Important distinction

A rejected artifact may need to remain available for audit, even when its content is no longer retained. Its rejection event and artifact identity should survive any authorized purge.

For CICS, I would separate:

- **Lifecycle decision:** reject, retire, or supersede.
- **Retention decision:** preserve or purge physical content.
- **Audit evidence:** retain the immutable record of what happened.

These should not be one destructive operation.

**Disposition:** Retain the state-based cleanup eligibility concept. Replace direct deletion with governed retention and purge operations.

## Next: inspect artifact status reporting

```bash id="m6v2k9"
sed -n '1,240p' recovery/donor_snapshots/R1/show_artifact_status.py
```

This will show whether R1 has a useful read-only view of artifact state and history.

## User

#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata, meta_path_for  # noqa: E402
from artifact_paths import resolve_path  # noqa: E402


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def resolve_meta(raw_path: str) -> Path:
    artifact_path = resolve_path(raw_path)
    meta_path = meta_path_for(artifact_path)

    if meta_path.exists():
        return meta_path

    fail(f"Metadata file not found: {meta_path}")


def display_artifact_path(data: dict) -> str:
    if data.get("status") == "COMMITTED" and data.get("committed_path"):
        return str(data["committed_path"])
    return str(data.get("file_path"))


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python ~/cics/show_artifact_status.py <artifact_path>")

    meta_path = resolve_meta(sys.argv[1])
    data = load_metadata(meta_path)

    print(f"artifact_path: {display_artifact_path(data)}")
    print(f"status: {data.get('status')}")
    print(f"metadata_path: {meta_path}")

    if "approved_utc" in data:
        print(f"approved_utc: {data['approved_utc']}")
    if "rejected_utc" in data:
        print(f"rejected_utc: {data['rejected_utc']}")
    if "rejection_reason" in data:
        print(f"rejection_reason: {data['rejection_reason']}")
    if "committed_utc" in data:
        print(f"committed_utc: {data['committed_utc']}")
    if "committed_path" in data:
        print(f"committed_path: {data['committed_path']}")


if __name__ == "__main__":
    main()

## Assistant

`show_artifact_status.py` provides a useful read-only operator view, but it reports the mutable metadata sidecar rather than reconstructing the artifact's lifecycle.

### Assessment

<badge color="success">Retain the reporting concept</badge>

Useful:
- Displays current artifact status.
- Shows approval, rejection, and commitment timestamps.
- Displays rejection rationale.
- Distinguishes staged and committed paths.

Missing:
- Artifact ID and content hash.
- Metadata schema validation.
- Append-only event history.
- Actor and authorization details.
- Verification that the reported artifact actually exists and matches its recorded hash.
- Detection of conflicting state between staged and committed copies.

The CICS equivalent should derive current state from validated artifact metadata and its event history, then report discrepancies rather than silently trusting one source.

**Disposition:** Retain the read-only status-reporting interface; replace its data source and integrity checks.

## Next: inspect artifact listing

```bash id="n9f3w2"
sed -n '1,240p' recovery/donor_snapshots/R1/list_artifacts.py
```

This will establish whether R1 has a reusable inventory/reporting mechanism beyond individual artifact inspection.

## User

#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_meta import load_metadata  # noqa: E402
from artifact_paths import COMMITTED_ROOT, STAGING_ROOT  # noqa: E402


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def iter_metadata_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(root.rglob("*.meta.json"))


def display_path(data: dict) -> str:
    status = data.get("status")
    if status == "COMMITTED" and data.get("committed_path"):
        return str(data["committed_path"])
    return str(data.get("file_path"))


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python ~/cics/list_artifacts.py <staging|committed>")

    area = sys.argv[1].strip().lower()

    if area == "staging":
        root = STAGING_ROOT
    elif area == "committed":
        root = COMMITTED_ROOT
    else:
        fail("Area must be one of: staging, committed")

    meta_files = iter_metadata_files(root)

    if not meta_files:
        print(f"[OK] No artifacts found in {root}")
        return

    for meta_path in meta_files:
        data = load_metadata(meta_path)
        print(f"status={data.get('status')} path={display_path(data)}")


if __name__ == "__main__":
    main()

## Assistant

`list_artifacts.py` adds a basic inventory view over the staging and committed roots.

### Assessment

<badge color="success">Retain inventory concept</badge>

Useful:
- Separates staging and committed inventories.
- Recursively discovers metadata sidecars.
- Sorts results for deterministic presentation.
- Reports status and artifact location.

Limitations:
- Treats sidecar discovery as proof that an artifact exists.
- Does not validate metadata against a schema.
- Does not detect missing artifacts, orphaned content, duplicate identities, or hash mismatches.
- Does not reconcile current state with lifecycle events.
- Uses hardcoded roots rather than the policy loader.

**Disposition:** Retain recursive inventory and deterministic reporting. Replace discovery and validation with a schema-aware artifact registry or inventory index, while retaining filesystem reconciliation as an integrity check.

## R1 review: where we stand

We have inspected the core state, metadata, path, staging, approval, rejection, promotion, deletion, status, and listing mechanisms.

The recurring weakness is now clear: R1 uses a mutable JSON sidecar as both artifact metadata and lifecycle history. CICS requires those responsibilities to be separated:

- `artifact_metadata_v1`: validated artifact description.
- `artifact_event_v1`: append-only lifecycle history.
- Current state: derived or reconciled from validated events.
- Storage locator: runtime-only mapping.
- Retention/purge: separate governed operation.

The donor offers useful workflow concepts, but no complete subsystem is directly promotable.

## Next: inspect the artifact event schema

We already know the canonical schema exists. Before inspecting more R1 scripts, let's verify its actual required fields and constraints so we can compare the donor's lifecycle model against the real contract.

```bash id="s2v8k4"
cat schemas/artifact_event_v1.json
```

This is more useful now than continuing through every small R1 wrapper independently.

## User

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Artifact Event v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.artifact_event.v1"},
    "schema_version": {"const": 1},
    "event_id": {"type": "string", "minLength": 1},
    "artifact_id": {"type": "string", "pattern": "^art_[a-f0-9]{32}$"},
    "event_type": {"enum": ["STAGED", "APPROVED", "REJECTED", "PROMOTED", "CONTENT_REVISED", "DELETED_FROM_STAGING", "DELETED_FROM_COMMITTED", "PURGED"]},
    "occurred_at_utc": {"type": "string", "format": "date-time"},
    "actor": {"type": "string", "minLength": 1},
    "from_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]},
    "to_status": {"type": ["string", "null"], "enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED", null]},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "reason": {"type": "string"},
    "revision": {"type": "integer", "minimum": 1},
    "previous_content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true},
    "operation_metadata": {"type": "object", "additionalProperties": true}
  },
  "required": ["schema_id", "schema_version", "event_id", "artifact_id", "event_type", "occurred_at_utc", "actor", "from_status", "to_status", "content_hash"],
  "additionalProperties": false
}

## Assistant

This schema makes the intended lifecycle model much clearer. It already provides the structure that R1's mutable sidecars lack.

### What `artifact_event_v1` establishes

| Field | Governance purpose |
|---|---|
| `event_id` | Identifies an individual event |
| `artifact_id` | Binds the event to an artifact |
| `event_type` | Identifies the lifecycle operation |
| `occurred_at_utc` | Records when it happened |
| `actor` | Attributes the operation |
| `from_status` / `to_status` | Records the transition |
| `content_hash` | Binds the event to artifact content |
| `reason` | Captures decision rationale |
| `revision` | Supports artifact revision history |
| `previous_content_hash` | Links content revisions |
| `source_evidence_refs` | Connects decisions to evidence |
| `operation_metadata` | Holds operation-specific details |

The event vocabulary also explicitly distinguishes `PROMOTED` from `COMMITTED`. That distinction should be preserved: promotion is an operation; committed is a resulting lifecycle state.

### Comparison with R1

| Capability | R1 donor | CICS schema |
|---|---|---|
| Artifact identity | Path-based | Immutable `artifact_id` |
| Event identity | None | `event_id` |
| Actor | None | Required |
| Timestamp | Partial | Required per event |
| Content integrity | Size only | Content hash |
| Transition history | Mutable status | Explicit from/to |
| Revisions | None | Revision and prior hash |
| Evidence references | None | Supported |
| Operation metadata | Unstructured sidecar | Explicit event field |

### One schema-level observation

The schema requires `content_hash` for every event, including deletion events. That is a good choice: deletion must not erase the identity of the content that was removed.

There are also two validation details to preserve in the implementation:

- `format: date-time` requires a format checker when using `jsonschema`; declaring the format alone does not necessarily enforce it.
- `reason`, `revision`, `previous_content_hash`, and `source_evidence_refs` are optional in the schema. The lifecycle policy should determine when particular event types require them.

**Conclusion:** R1's lifecycle concepts are salvageable, but the CICS event schema—not the donor's metadata format—must govern the implementation.

## Next: inspect `artifact_metadata_v1`

```bash
cat schemas/artifact_metadata_v1.json
```

We now have the event contract. The metadata schema will complete the comparison between artifact identity, current description, and lifecycle history.

## User

{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CICS Artifact Metadata v1",
  "type": "object",
  "properties": {
    "schema_id": {"const": "cics.artifact_metadata.v1"},
    "schema_version": {"const": 1},
    "artifact_id": {"type": "string", "pattern": "^art_[a-f0-9]{32}$"},
    "status": {"enum": ["STAGED", "APPROVED", "REJECTED", "COMMITTED"]},
    "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "created_at_utc": {"type": "string", "format": "date-time"},
    "created_by": {"type": "string", "minLength": 1},
    "current_revision": {"type": "integer", "minimum": 1},
    "filename": {"type": "string", "minLength": 1},
    "media_type": {"type": "string", "minLength": 1},
    "staging_locator": {"type": ["string", "null"]},
    "committed_locator": {"type": ["string", "null"]},
    "source_evidence_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true},
    "notes": {"type": "string"}
  },
  "required": ["schema_id", "schema_version", "artifact_id", "status", "content_hash", "created_at_utc", "created_by", "current_revision"],
  "additionalProperties": false
}

## Assistant

This completes the artifact contract comparison. CICS already has a much stronger metadata model than R1.

### What `artifact_metadata_v1` establishes

The metadata record binds an artifact to:

- A stable `artifact_id`, independent of its physical location.
- A validated lifecycle status.
- A BLAKE3 content hash.
- Creation time and creator.
- A revision number.
- Optional descriptive information and source evidence.
- Separate staging and committed locators.

The distinction between identity and location is particularly important. Moving an artifact from staging to committed storage must not change its `artifact_id` or content identity.

### Metadata and event responsibilities

| Concern | Metadata record | Event record |
|---|---|---|
| Artifact identity | Authoritative | References identity |
| Current status | Current projection | Records transitions |
| Current content hash | Authoritative | Hash at event time |
| Creation information | Current description | Creation event |
| Revision | Current revision | Revision history |
| Physical locators | Runtime references | Operation evidence |
| Approval/rejection history | No | Yes |
| Authorization actor | Creator only | Each event |
| Historical reasons | No | Yes |

One design rule follows: **metadata is not the audit log.** The event stream records what happened; metadata describes the current artifact state.

### Important implementation details

1. Both schemas permit optional fields, but the implementation should enforce event-specific requirements.
2. Both use `format: date-time`; validation must explicitly enable format checking.
3. `current_revision` must agree with the event history.
4. `content_hash` in metadata must match the current physical artifact.
5. A committed artifact must not depend on its staging locator remaining available.
6. Locator values must not leak into portable manifests or artifact identity derivation.

---

## R1 review: completed architectural assessment

We have enough evidence to establish the R1 promotion boundary.

<badge color="success">Design concepts salvageable</badge>

| R1 capability | CICS disposition |
|---|---|
| State machine | Adapt |
| Metadata sidecars | Replace format, retain separation |
| Root policy | Adapt |
| Path containment | Adapt |
| Staging | Reimplement with integrity controls |
| Approval/rejection | Reimplement as events |
| Promotion | Reimplement transactionally |
| Deletion/purge | Reimplement under retention policy |
| Status reporting | Retain interface concept |
| Inventory | Retain reporting concept |

The important finding is that **we do not need to invent an artifact lifecycle**. The CICS schemas already define its essential data structures. R1 supplies some operational patterns, but not a trustworthy implementation.

## Where this leaves the shortest path to chunking

The artifact lifecycle is a supporting governance subsystem. It should protect generated artifacts, but it should not become an unnecessary prerequisite that delays the first valid chunks.

The immediate dependency remains:

1. Source and document registration.
2. Message normalization and canonical message records.
3. Graph preservation and validation.
4. Canonical chunk records with exact message source spans.
5. Chunk manifest and integrity validation.

Embedding and Qdrant remain downstream.

## Next: inspect the R1 parser-and-writer entry point

```bash
sed -n '1,220p' recovery/donor_snapshots/R1/parse_and_write.py
```

This is the last useful R1 intake boundary to inspect before consolidating the donor findings and deciding the implementation order.

## User

#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("~/cics").expanduser()))
from artifact_input import parse_file_spec  # noqa: E402
from artifact_paths import resolve_path  # noqa: E402


def fail(message: str, code: int = 1) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
    raise SystemExit(code)


def main() -> None:
    raw = sys.stdin.read()
    if not raw.strip():
        fail("No input received on stdin.")

    try:
        raw_path, content = parse_file_spec(raw)
    except ValueError as exc:
        fail(str(exc))

    output_path = resolve_path(raw_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")

    print(f"[OK] Wrote file: {output_path}")


if __name__ == "__main__":
    main()

## Assistant

`parse_and_write.py` is a generic file-writing wrapper around the input parser. It adds no artifact governance.

### Assessment

<badge color="danger">Do not promote</badge>

It:
- Reads the stdin envelope.
- Parses a destination path and content.
- Creates parent directories.
- Writes the content directly.

It does not:
- Enforce staging or committed-root containment.
- Require an artifact state.
- Generate an artifact identity or content hash.
- Validate metadata or events.
- Protect existing files from overwrite.
- Write atomically.
- Record an audit event.

In fact, it bypasses the safeguards that `stage_artifact.py` attempts to provide.

**Disposition:** Reject as an artifact lifecycle entry point. The stdin parser can remain an optional operator interface, but all writes must go through governed operations.

## R1 review is now sufficiently complete

We have inspected the important lifecycle operations and compared their data model against both canonical CICS artifact schemas.

The architectural conclusion is stable:

- R1 contains reusable workflow ideas.
- R1 does not contain a directly promotable artifact lifecycle.
- CICS already has the stronger metadata and event contracts.
- We should implement against those contracts rather than retrofit the donor's mutable sidecar model.

I would stop inspecting small R1 wrappers now. The next valuable step is to examine the existing CICS contract's source-to-chunk implementation mapping and identify the smallest missing production component needed to generate the first valid chunk manifest.

**No files have been changed.**

## User

I

## User

I'll wait here

## Assistant

Understood. We can pause here. The R1 review is complete, and no files have been changed.

## User

that was sarcasm. I'm sitting here staring at my screen

## Assistant

You're right. I misread that. You were waiting for me to give you the next step, not asking to pause.

Let's keep moving toward the first valid CICS chunk manifest.

**Next command — inspect the current source-to-chunk implementation mapping:**

```bash
sed -n '1,280p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

We've already reviewed much of this document, so don't rerun it if you still have the relevant sections available. Instead, send me the section that maps schemas to source modules and identifies the remaining implementation gaps.

I'll use what we've already established and avoid making you repeat work.
