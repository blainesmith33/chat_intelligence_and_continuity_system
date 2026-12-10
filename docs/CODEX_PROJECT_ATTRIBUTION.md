# Phase 32C governed Codex project attribution

Phase 32C uses the pinned Phase 32B catalog and Phase 32A preservation manifest to build a separate, private attribution ledger. The runner verifies both inputs, reads only preserved objects, checks every event's exact source-line digest, and binds the output to a frozen repository evidence inventory. The normalizer and its output schemas remain the intake boundary. [Preservation contract](CODEX_SESSION_PRESERVATION.md) · [Normalization contract](CODEX_SESSION_NORMALIZATION.md)

## Architecture and identity

CICS reserves `ent_` IDs for explicitly governed entities. Entity authority describes the authority of the registry entry. Attribution status describes the support for a particular relationship in a particular source scope. The donor R2 registry builder and heuristic extraction scripts are recovery evidence. The canonical entity schema and explicit repository evidence references provide the registry interface for this phase. Existing conversation documents and native source records supply snapshot and event identities. Project relationships can be attached to those identifiers without using chronological order as a conversation or project graph. [CICS identity contract](reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md#11-entity--project-identity) · [Registry manifest contract](reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md#20-entity-registry-manifest)

ACMP's local ingestion and shared data specifications preserve evidence and distinguish authority from integrity. GACP's local repository registry design separates the project, repository, account, branch, and authorized destination. Its publication and transition checks require separate evidence and authority. The attribution ledger preserves candidate relationships for further review and does not perform those transitions. Relevant local specifications and reports are identified by path and SHA-256 in the frozen inventory.

| Identity | Evidence and scope |
| --- | --- |
| Governed project | Existing CICS `formal_project` entity ID, aliases, and explicit repository references in a supplied registry |
| Repository | Normalized network Git origin. Local-only and ambiguous-origin checkouts have location-scoped identifiers |
| Domain or infrastructure | Explicit CICS registry entity and repository binding where available. Stored separately from formal projects |
| Session and source record | Phase 32B snapshot document, record identity, object checksum, and one-based source line |
| Unregistered project candidate | Versioned review identifier over an observed repository or an exact unregistered name or path hint |

Project and repository bindings can be many-to-many. A shared origin identifies an endpoint across observed checkouts. It does not prove shared project ownership. A project name can refer to a project, a repository, or multiple candidates. A separate relationship key supports reassessment across runs when an entity registry is expanded. The detailed attribution ID includes the candidate binding and rule version. New runs retain their own frozen inputs and checksums.

## Evidence inventory

Discovery inspects at most five directory levels below each supplied root, looks for real Git directories and gitfiles, skips symlinks and designated cache, build, data, and export directories, and records unavailable roots and encountered errors. Read-only Git commands consult local configuration without includes, current HEAD, and the current symbolic branch. Remote values are normalized without URL user information or parameters. Current checkout observations are labelled separately from the August 25 historical CSV rows. Titles from bounded local README and charter files are aliases and supporting observations. Their original path and digest remain available for review.

The discovery run used the WD5T archive, Samsung checkout tree, and old-drive import tree. The proposed `WD5T_ARC/Repositories` location was unavailable. The frozen evidence includes 338 present checkout observations and 277 accepted historical CSV observations. Fourteen invalid historical rows were omitted and counted. The bounded review located project documentation and repository inventory reports and supplied no governed entity registry. Future runs can accept CICS `entity_v1` JSONL and validate its shape; the caller is responsible for supplying the governed registry version.

## Rules and statuses

Historical evidence comes from declared working directories and workspace roots, native Git origin, branch and revision, checkout paths and explicit arguments in recorded Git or shell observations, changed-file paths, and project or repository references in user and assistant messages. Attribution 1.0.1 recognizes local file-URI execution directories and shell argv wrappers used in the corpus. It extracts a small subset of unambiguous Git operations as data. A preceding working directory may be shown as a separate context relationship. Direct activity uses the execution or change record's own evidence. Current checkout and historical inventory rows stay labelled by origin of evidence. A matching local revision adds evidence within an already observed candidate scope.

| Status | Meaning in scope |
| --- | --- |
| `corroborated` | A historical Git origin declaration or narrowly recognized origin observation matches an independent frozen repository origin. Project corroboration additionally requires a single authoritative CICS entity binding |
| `provisional` | A path, alias, known repository name, declared project intent, or otherwise limited evidence contributes a candidate for review |
| `ambiguous` | One observation matches multiple candidates in the same scope |
| `conflicting` | An observed Git origin and an exact repository-path observation give disjoint candidates. A current observation can conflict with the historical hint without proving a historical contradiction |
| `unregistered_project_candidate` | A repository, repository-shaped path, or explicit project name lacks a governed project binding |
| `insufficient_evidence` | No usable candidate is available in the evidence for that scope |
| `unattributed_activity` | An execution, inspection, or change observation lacks a usable repository candidate |

The ledger separates working context, workspace context, requests, direct execution and change observations, repository inspection, dependency interactions, project references, and explicit primary, secondary, or integration declarations. A textual declaration expresses intent. The snapshot summary leaves the primary project unset. Multiple activity candidates are counted even when the evidence has insufficient support to choose among them. Snapshot and record coverage use the statuses in the ledger with a documented display order: conflict, ambiguity, corroboration, provisional, unregistered, unattributed, then insufficient. Repository and project rolls are computed separately. Totals for individual relationship rows remain available independently of the display order.

Scope labels, command text, and tool results are historical evidence treated as data. Matching a tool request to a repository or reading an exit status does not verify completion. The normalized metadata disagreements, unresolved parent and fork references, 395 unmatched tool observations, and 190 explicit escalation requests are retained verbatim as structured findings and source pointers. Escalation requests carry their original request semantics.

## Outputs and replay

Use the existing CICS Python environment with `PYTHONPATH=src`. The CLI exposes `inventory`, `attribute`, and `verify`. Use `--help` on each command for exact arguments. The inventory output's directory and attribution output parent must be owner-only. Pin the repository evidence SHA-256 separately. Reuse the same pinned inventory for replay, so repository discovery runs once per evidence snapshot.

The attribution manifest records version, upstream normalization and preservation pins, CICS canonical manifest IDs, frozen repository evidence checksum, and deterministic artifact checksums. The output directory includes the attribution ledger, record and snapshot summaries, unregistered candidates, ambiguous or conflicting findings, unattributed activity findings, copied repository evidence, source accounting, and carried Phase 32B findings. `execution.log` and the directory name are run-specific. Each run's `SHA256SUMS` includes the execution log and verifies the sealed file set. A successful `verify` checks the output checksums and record, ledger, and snapshot accounting.

The authoritative 1.0.1 run accounted for 56,758 records across 60 snapshots and emitted 67,611 attribution decisions. All 3,007 native command-execution records have a directly scoped decision. Observed activity has repository candidates in 2,193 records across 26 snapshots. Ten snapshots have multiple observed activity repository candidates. The ledger contains 18 corroborated repository decisions, 8,841 ambiguous decisions, four conflicting decisions, and 107 unregistered project candidates. There were zero corroborated project decisions. The primary and replay catalog SHA-256 is `a481befad7010fc3d942d8f6219238129afe8a985325a68a15543600cd925ca2`.

The inventory provides local and historical observation coverage. Path-only matches remain provisional, prose mentions remain references, and the scan is bounded by available roots and its traversal policy. Further work requires a governed project registry with explicit repository bindings, and review of unresolved aliases, checkout relocations, uncertain scopes, and unmatched activity. A record-level status may summarize several candidate rows. Use the ledger to inspect the exact evidence and opposing candidates.

## Phase 32D approach

Start artifact reconciliation from reviewed attribution candidates and the exact preserved file-change and execution locators. Keep artifact identity, observed path, expected repository, and observed file or Git object hash separate. Use read-only evidence to compare recorded revisions with available local trees. Carry unresolved attribution, missing artifacts, and approval scope into an exception queue for human review before any reconstruction or promotion.
