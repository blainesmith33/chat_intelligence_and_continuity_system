# Phase 32A Codex session preservation

CICS preserves the exact bytes of each observed Codex JSONL file before creating conversation, message, or project records. The preservation manifest binds each observation to its Codex directory, relative path, byte length, and SHA-256. The byte digest identifies the stored object across paths and runs. Native identifiers describe sessions and can repeat across observations.

## Architecture and storage

The canonical intake architecture already distinguishes source bytes, parsed documents, and source locators. Its BLAKE3 identities and JSONL corpus manifests apply when an input is registered for normalization. Phase 32A uses the existing canonical JSON serializer and follows the semantic record store's file sync, hard-link publication, and directory sync pattern. The preservation manifest is a separate, versioned JSON observation record with SHA-256 binding the exact bytes required by this phase. [Identity and configuration](reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md) · [Schema and manifest contract](reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md)

WD5T centralizes private CICS data under `data_archive/project_data/`. Use a dedicated `codex-session-preservation/` directory there with owner-only access. The caller supplies the archive path, and the parent must already exist. The Codex home defaults to `~/.codex`. Source reads use Linux no-follow and no-atime opens. The archive requires Linux directory descriptors and a local filesystem that supports hard links and directory sync. Filesystem permissions limit access to the current owner and privileged users. Encryption and backup are deployment properties.

| Item | Location relative to the archive | Integrity binding |
| --- | --- | --- |
| Preserved JSONL bytes | `objects/<sha256>` | The object filename and each referencing row's `sha256` and `byte_length` |
| Capture manifest | `manifests/<sha256>.json` | SHA-256 of the exact canonical manifest bytes |
| Capture and verification receipts | Separate private run logs | Pin the manifest digest outside the manifest directory to detect its disappearance |

Capture publishes owner-read-only files under owner-only directories. It checks a new file for changes before, during, and after reading using the file descriptor, the current path, and a second SHA-256 pass when making a new copy. Two paths that reference identical bytes retain their own manifest rows. A changed file can be captured as another object on a later run. Unchanged observations reuse the existing manifest and objects. An interrupted run may leave a verified unreferenced object or a private staging file. Verification reports those counts and capture can be rerun.

## Observation fields and scope

- `sessions/` entries have capture class `active_snapshot`, including older files in that tree. `archived_sessions/` entries have class `finalized_history` when stable during the read. These are location-based classes. An archive entry may still be rewritten later by an external process.
- Each row preserves the original relative path, byte length, SHA-256, JSONL line count, malformed line count, and trailing-newline state. A final line without LF still counts as a line. An empty file has zero lines and a null newline state. Malformed JSON, invalid UTF-8, duplicate JSON keys, non-object lines, and truncated lines remain in the object.
- Each valid `session_meta` record has its one-based line number and any declared `id`, `session_id`, `forked_from_id`, and `parent_thread_id` strings. Multiple metadata records and disagreements between identifiers remain visible. Other metadata stays in the raw object. The aggregate primary session count prefers `id` and uses `session_id` when `id` is absent. Project attribution requires independent corroboration.
- Manifests are ordered by source directory and relative path. They omit clock time and use deterministic encoding, including JSON escapes for Linux paths with undecodable filename bytes. Operational timing belongs in separate receipts.
- The scan covers case-sensitive `.jsonl` files reached through real directories. It records skipped unsafe entries, unavailable source locations, and files that change during capture. A run with issues can be verified for the entries it captured. The scan observes one file at a time, and files can appear, move, or change between observations. Rerun during a quiet interval if complete coverage of a changing tree is needed. Inspection uses memory proportional to the largest JSONL line.

## Running and verifying

Use the existing CICS Python environment from the repository. Capture and verification only print counts and manifest digests. Keep manifests, receipts, and raw objects outside Git.

```bash
archive=/run/media/deck/WD5T/data_archive/project_data/codex-session-preservation
py=/run/media/deck/WD5T/data_archive/runtimes/cics-semantic-work/python312/bin/python3.12
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
"$py" -m cics.ingestion.codex_preservation inventory
"$py" -m cics.ingestion.codex_preservation capture --archive "$archive"
"$py" -m cics.ingestion.codex_preservation verify --archive "$archive"
```

For a pinned check, pass the `manifest_sha256` from the capture receipt as `verify --expect-manifest DIGEST`. The verifier reopens the archive independently of the sources, hashes object and manifest bytes, recomputes the metadata projection and counts, validates locators, and checks every referenced object. The checksum can detect corruption or divergence from a previously pinned digest. It does not authenticate the original filesystem or defend against a privileged actor who controls both the archive and the independent receipt.

Inventory and capture exit with status 0 when no source issues were observed, 1 when the resulting inventory contains source issues, and 2 when the operation fails. Verification exits with status 0 when the committed evidence passes and 2 when the check fails. Its report retains the source-issue counts of each historical manifest.

## Next phase

Define a deterministic Codex normalization contract against a pinned, verified preservation manifest. Tie derived records to object SHA-256 and source line offsets. Resolve multiple metadata records and conflicting IDs explicitly in the fixtures before using paths or other hints to propose project attribution.
