# Phase 32D governed historical artifact reconciliation

Phase 32D builds a private candidate and findings ledger from pinned Phase 32A preserved objects, Phase 32B normalized records, and Phase 32C attribution. The runner verifies the three input chains and binds every historical observation to an exact source object SHA-256 and line. It scans the full corpus, including records whose repository or project ownership remains unresolved. [Preservation contract](CODEX_SESSION_PRESERVATION.md) · [Normalization contract](CODEX_SESSION_NORMALIZATION.md) · [Attribution contract](CODEX_PROJECT_ATTRIBUTION.md)

## Architecture and authority

CICS's existing reconciliation documents define the distinction between historical requirements, proposals, recovered implementation, missing standalone candidates, and unresolved evidence. They cover a different chat export inventory. Phase 32D applies the evidence model to the preserved Codex corpus. The canonical `art_` identifier and the artifact metadata and event schemas represent governed staging, approval, promotion, and revision. The R1 donor lifecycle implements a subset of those transitions. This phase allocates versioned candidate, observation, and finding identifiers. It leaves governed artifact identity and lifecycle state to the existing contracts. [Historical artifact reconciliation](reconstruction/CICS_ARTIFACT_RECONCILIATION.md) · [Canonical artifact identity and provenance](reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md)

The adapter reuses source ordering, message roles, exact source locators, normalized tool observations, and scoped repository evidence. It keeps native lifecycle observations as a set of independent facts and claims. Claim interpretation and semantic authority checks remain downstream. The local GACP contracts require an identifiable authority and distinguish exact preservation, approved adaptation, reconstruction, and publication verification. The local ACMP verification contract records evidence, scope, uncertainty, and human decisions separately. These boundaries support a review queue for authorization and completion rather than automated governance transitions.

## Candidate identities and observations

| Concept | Evidence and scope |
| --- | --- |
| Historical operation | Versioned ID from the normalized record and observation ordinal, with preserved object SHA-256, source line, pointer and, where available, message ID |
| Artifact candidate | Versioned repository plus repository-relative path key where direct evidence supplies that scope. Snapshot plus preserved path elsewhere. Unnamed observations use a source-local key |
| Repository and project | Phase 32C repository evidence and attribution references. Repository scope can support reconciliation while project ownership remains unresolved |
| Content and Git identities | Historical checksum evidence, current filesystem SHA-256, and Git tree blob OIDs carry separate origins and qualifiers |
| Artifact version | A checksum or Git blob observation within candidate scope. Git deltas retain before and after OIDs and paths |
| Possible lineage | Explicit native move or copy targets are recorded as candidates. An exact Git rename or verified commit delta can corroborate a bounded version relationship |

A shared filename is insufficient for a cross-repository or cross-snapshot merge. Relative text references under inherited context remain separate candidate identities. An earlier recorded repository revision can anchor a historical tree probe, with that revision and scope recorded separately from the date of later events. Candidate versions and findings can coexist.

The extraction rules recognize bounded filename and path mentions, user requests and scoped authorization-language markers, assistant proposals and completion claims, and explicit unresolved or supersession wording. They recognize native file changes, patch requests, selected command forms and output redirects, observed checksum outputs, Git index status observations, reported commits, and media references. Compound commands, unrecognized tool payloads, ambiguous text, and unsupported paths remain in the preserved record and can be reviewed later. The ledger preserves source lines even when a rule produces zero observations. Every command remains data during collection.

Successful native patch telemetry contributes observed create, modify, or delete evidence. An unsuccessful or incomplete change contributes attempt evidence. A Git commit report can be linked to changed artifact paths when a sampled local checkout resolves the revision and returns its bounded delta. Git index observations and push attempts remain separate. An explicit user authorization marker routes the exact source scope to review. Escalation requests, assistant claims, and tool exit codes carry their original evidentiary limits. Independently verified content identity is a byte-identity comparison and does not establish requirements completion or remote synchronization.

## Read-only evidence and findings

Collection freezes the exact historical operation projection, the pinned Phase 32C inventory, current checkout observations, filesystem hashes, Git tree results at current HEAD or evidenced revisions, and local blob availability. It inspects at most two known current checkouts per repository, with stable checkout selection. Targeted filesystem reads are limited to available discovery roots or explicitly supplied roots. The probe rejects symlink traversal, excludes credential-sensitive paths, and caps filesystem hashing at 64 MiB per file. Git commands use fixed read-only operations, literal pathspecs, validated revision tokens, and disabled lazy fetching. Git object checks record metadata and availability without materializing blob bytes.

| Finding family | Meaning |
| --- | --- |
| Verified current content or Git identity | Current filesystem SHA-256 matches a recorded checksum or exact encoded native content. Alternatively, a verified historical blob matches an available current Git tree blob |
| Present, unverified or differing | The path or current Git entry exists, with no comparable historical identity or with a current checksum differing from the recorded evidence |
| Historical Git content absent from the current tree | An evidenced historical blob is available locally and the inspected current tree lacks the path |
| Corroborated rename, supersession, or deletion | A verified parent-to-commit delta demonstrates exact same-blob rename, a changed blob at the same path, or removal of a previously identified tree entry. Supersession here is a Git version relationship |
| Scope or evidence exception | Targeted absence, unavailable repository, conflicting current origin, unresolved ownership, intent without observed creation, reported completion without verification, or insufficient evidence |

The review queue covers missing or differing evidence, unresolved ownership and authorization, explicit requests or reports, semantic follow-up, and possible recovery or reconstruction. Recovery candidates point to existing local Git objects. Reconstruction review covers proposed work that could require new content assembled from historical evidence. A candidate can carry several findings or review reasons. The source accounting and coverage reports distinguish observations from candidates and inspected targets from unavailable or outside-scope targets.

## Collection, replay, and verification

Use the repository's existing Python environment with `PYTHONPATH=src`. The CLI `cics.reconciliation.codex_reconciliation` exposes three commands. Use `--help` for their flags.

1. Run `collect` against the pinned inputs with a fresh output filename in an owner-only directory. Record the frozen evidence SHA-256 it returns.
2. Run `reconcile` with the same upstream pins and frozen evidence digest. Supply an existing owner-only output parent disjoint from the authoritative inputs. Each run creates a fresh bundle.
3. Run `verify --output BUNDLE --expect-manifest DIGEST` and independently run `sha256sum --strict -c SHA256SUMS` from that bundle. Repeat reconciliation with the same frozen evidence and compare the deterministic hashes and file bytes.

The manifest binds frozen evidence, version, upstream pins, and deterministic outputs. Those outputs include historical observations, lifecycle and candidate ledgers, findings, review and ownership queues, repository summaries, complete source-line coverage, accounting, and carried Phase 32B and 32C findings. A bundle's execution log carries run timestamps. The complete checksum list includes that log and can therefore differ between valid replays.

The scan is deterministic and bounded. It neither performs semantic interpretation of every discussion nor searches every revision or filesystem location. At risk items include relative paths with unclear scope, unrecognized command shapes, merge deltas, unavailable checkout or Git objects, encrypted or truncated telemetry, and external publication state. Those limitations apply when carrying findings into future governance review.

Adapter 1.0.1 accounted for all 56,758 source records across 60 snapshots. It retained 9,898 historical observations on 2,517 source lines and produced 6,455 candidates, 12,982 findings, and 11,603 review entries. Of 1,598 frozen filesystem targets, 615 had a presence or absence observation, eight were nonregular or symlink entries, and 975 lay outside the inspection scope. The run checked 21 available checkouts across 15 repository scopes. Ten local commit reports resolved and supplied 79 verified Git deltas. Seven commit reports remained unavailable in the tested checkouts.

The 118 independently verified candidates comprise 83 with a current content match and 56 with a current Git object match, with overlap between those sets. One observed historical Git artifact was absent from the current Git tree. Another 190 candidates were absent within the inspected scope. The review queue identifies 34 candidates with potential existing Git content recovery and 233 potential reconstruction reviews. The latter remain subject to evidence, ownership, and human authorization review. Project ownership remains unresolved for all candidates. The selected rules found no scoped authorization declarations, staged index observations, or verified remote synchronizations in this corpus.

Both authoritative bundles use frozen evidence SHA-256 `ff09831fab9c50bfc62987b2dc65a5576213e835c2ea9da37a7b35cd0cce9085` and manifest SHA-256 `1857a63eaf2a28914c378ebfa0a92f5182e99076225ae7b8cc03de5914cca565`. Independent replay matched all 14 deterministic artifacts byte for byte. Each bundle passed 15 checksum checks.

## Follow-up

Keep incremental preservation keyed to exact observed source snapshots and record identities. Reconcile new snapshots against a newly frozen, versioned evidence inventory. Review artifact ownership and authorization first, then verify any specifically authorized recovery target by exact object ID or bytes before copying it into a separately governed destination. Route reconstruction review separately with explicit source gaps and artifact provenance.
