# CICS Export Domain Model

**Version:** 0.1  
**Status:** Proposed — Architecture Review  
**System:** Chat Intelligence and Continuity System (CICS)

## 1. Purpose

This specification defines how CICS interprets, preserves, normalizes, and relates information from a ChatGPT data export.

The objective is to establish a reliable source model that preserves conversational structure, message identity, asset provenance, references, and temporal relationships while supporting reproducible construction of a retrieval-augmented generation (RAG) corpus.

The normalized model is authoritative for CICS interpretation, but it does not replace the original export. Original source records and payloads remain the evidence against which normalized records can be validated.

## 2. Design principles

### 2.1 Source preservation
- Preserve original archive contents without modification.
- Preserve native identifiers and source metadata.
- Retain source structures even when normalized representations are created.
- Never silently discard unresolved or unsupported records.

### 2.2 Identity separation
- Distinguish native identifiers from CICS-generated identifiers.
- Distinguish logical assets from physical payloads.
- Distinguish reference occurrences from their targets.
- Distinguish content fingerprints from ownership and provenance.

### 2.3 Relationship preservation
- Preserve conversation graph topology.
- Preserve relationships between messages, references, assets, and source artifacts.
- Do not infer relationships solely from chronological proximity, filenames, or similar content.

### 2.4 Explicit uncertainty
- Represent missing, unresolved, ambiguous, and partially resolved information explicitly.
- Retain the evidence supporting inferred or corroborated relationships.
- Never represent an inference as a directly observed source fact.

### 2.5 Reproducibility
- Normalization must be deterministic and idempotent.
- Parser identity and version must be recorded.
- Derived documents, chunks, and indexes must be reproducible from preserved source records and declared processing policies.

### 2.6 Human authority
- CICS may identify patterns, relationships, contradictions, and candidate decisions.
- CICS must distinguish observed statements from interpretations.
- Automated classification must not silently promote suggestions, repeated statements, or inferred conclusions into authoritative decisions.

## 3. Domain boundaries

CICS export processing is divided into six logical layers:

1. Source archive and archive-member preservation.
2. Native source entities and structures.
3. Normalized CICS entities and relationships.
4. Content interpretation and extraction.
5. RAG corpus construction and retrieval.
6. CICS intelligence, continuity, and governance.

The export adapter is responsible for layers 1–3 and for supplying source material to layer 4.

The generic RAG system owns corpus construction, chunking, embeddings, vector storage, retrieval, and corpus validation.

CICS owns the interpretation of conversational meaning, continuity, project relationships, decisions, claims, timelines, and evidence relationships.

The RAG corpus is a derived representation, not the authoritative archive.

## 4. Entity definitions

### 4.1 Source entities

**Archive**
- Represents one source export package.
- Records archive identity, source fingerprint, format, and discovery metadata.
- Must support nested archive structures.

**ArchiveMember**
- Represents a physical member of an archive.
- Records its archive-relative locator, byte length, detected format, and content fingerprint.
- Must not use local absolute filesystem paths as permanent identity.

### 4.2 Conversation entities

**Conversation**
- Represents one native conversation or thread.
- Preserves the native conversation identifier, title, timestamps, and source locator.
- Acts as the container for message nodes.

**MessageNode**
- Represents a node in the original conversation graph.
- Preserves native message identity when available.
- May represent a structural node without user-visible content.
- Must support deterministic fallback identity when a native identifier is absent or unusable.

**MessageContent**
- Represents content associated with a message node.
- Must preserve content-part structure and ordering.
- Must distinguish text, structured content, tool-related content, and external references.
- Must retain the original source locator.

**GraphEdge**
- Represents an explicitly observed relationship between graph nodes.
- Supports parent/child relationships and other native graph relationships.
- Must permit unresolved endpoints without discarding the edge.

### 4.3 Asset entities

**Asset**
- Represents a logical file or uploaded asset identity.
- Preserves native file identifiers and associated metadata.
- May exist without an available physical payload.

**PayloadBlob**
- Represents an exact sequence of file bytes.
- Identified by a content fingerprint and byte length.
- May be associated with multiple logical assets.
- Must remain distinct from the identity of any individual asset.

**LibraryRecord**
- Represents a native library metadata record.
- Preserves its `libfile_...` identifier independently from its `file_...` identifier.
- Retains state, visibility, provenance, timestamps, and other available native metadata.

**AssetIndexEntry**
- Represents an entry in the export's asset filename/index mapping.
- Retains its original key and filename value.
- Must not be treated as a complete inventory of all assets.

**ReferenceOccurrence**
- Represents one occurrence of a reference to an asset or another source object.
- Records the containing conversation/message, reference type, source JSON location, ordinal, native target identifier, and resolution status.
- Remains independently addressable even when its target cannot be resolved.

### 4.4 Citation and content-reference entities

**CitationRecord**
- Preserves the original citation structure associated with a message.
- Retains native identifiers, citation type, metadata, and source location.

**ContentReferenceRecord**
- Preserves the original content-reference structure associated with a message.
- Retains identifiers, source information, matched text, input pointers, and source location.

Citation and content-reference records must remain independently represented even when both identify the same underlying target.

### 4.5 Derived content entities

**Document**
- Represents a parsed content unit derived from a message, asset, or other source.
- Retains source identity, parser information, extraction outcome, and content fingerprint.

**Chunk**
- Represents a segment of a document created under a declared chunking policy.
- Retains document identity, source spans, ordinal, content fingerprint, and chunking version.

## 5. Identifier policy

Native identifiers must be preserved exactly as supplied.

The following namespaces are distinct:

| Namespace | Meaning |
|---|---|
| Native conversation UUID | Conversation identity |
| Native message UUID | Message-node identity |
| `file_...` | Native file/asset identity |
| `libfile_...` | Native library-record identity |
| Content hash | Exact byte-content fingerprint |
| CICS-generated ID | Normalized entity identity |

CICS-generated identities must use deterministic identity rules and must not depend on local absolute paths.

The existing BLAKE3 identity approach may be used for normalized records, provided the canonical input projection and version are documented.

Native identifiers must never be overwritten by CICS-generated identifiers.

### 5.1 Library-to-asset relationship

Where an attachment contains a `library_file_id` that matches a library record's nested `id.id`, CICS may establish the following relationship:

`ReferenceOccurrence.library_file_id` → `LibraryRecord.id.id`

The library record's `file_id` may then identify the corresponding native asset.

Both identifiers and both relationships must be retained.

A failed mapping must be recorded as unresolved rather than repaired through filename or size matching.

### 5.2 Content deduplication

Payload deduplication is performed using exact content fingerprints.

Multiple assets may reference the same payload blob.

Deduplication must not merge:
- Native asset identities.
- Upload occurrences.
- Conversation provenance.
- Library records.
- Reference occurrences.

## 6. Relationship definitions

| Source | Relationship | Target |
|---|---|---|
| Archive | contains | ArchiveMember |
| ArchiveMember | contains | Native source record |
| Conversation | contains | MessageNode |
| MessageNode | has content | MessageContent |
| MessageNode | participates in | GraphEdge |
| MessageNode | contains reference | ReferenceOccurrence |
| MessageNode | contains citation | CitationRecord |
| MessageNode | contains content reference | ContentReferenceRecord |
| ReferenceOccurrence | targets | Asset or other referenced object |
| Asset | described by | LibraryRecord |
| Asset | indexed by | AssetIndexEntry |
| Asset | backed by | PayloadBlob |
| PayloadBlob | backs | One or more Assets |
| MessageContent | produces | Document |
| PayloadBlob | produces | Document through parsing |
| Document | divided into | Chunk |
| Chunk | derived from | Document |

Relationships must have their own provenance and resolution information where necessary.

The model must support one-to-many and many-to-many relationships without duplicating native source identities.

## 7. Conversation graph requirements

CICS must preserve the distinction between:

- Conversation membership.
- Native graph topology.
- Source record ordering.
- Message chronology.
- Branch identity.
- Current-node information.

Timestamps must not be used as substitutes for graph relationships.

Array position must not be treated as a substitute for native message identity.

Structural nodes must remain representable even when they contain no message content.

Missing graph endpoints must be represented as unresolved relationships.

A normalized graph must be reconstructable and comparable against the original source graph.

## 8. Reference extraction requirements

Recognized structural reference types must be extracted separately.

Initial supported reference categories:

- Message attachment.
- Asset pointer.
- Dictation asset pointer.
- Citation.
- Content reference.
- Conversation-context citation.
- Original file identifier.
- Other explicitly recognized native reference structures.

An identifier embedded in ordinary text must not automatically be treated as a structural reference.

Each extracted reference must retain:
- Native target identifier.
- Reference type.
- Containing source entity.
- Source JSON path or equivalent locator.
- Original ordinal.
- Raw source representation.
- Resolution status.
- Resolution evidence.

## 9. Asset resolution model

Asset resolution must be multidimensional.

### Payload state
- Available.
- Unavailable.
- Not inspected.

### Library state
- Matched.
- Unmatched.
- Absent.

### Asset-index state
- Matched.
- Unmatched.
- Absent.

### Format state
- Confirmed.
- Mismatch.
- Unknown.

### Reference state
- Resolved.
- Unresolved.
- Ambiguous.

### Provenance state
- Direct.
- Corroborated.
- Inferred.
- Unknown.

These dimensions must not be collapsed into a single availability flag.

Absence from an export inventory does not prove deletion from the original service.

Filename, size, MIME type, dimensions, and timestamps may contribute to candidate matching, but do not independently establish asset identity.

Any inferred or corroborated relationship must retain the observations supporting it.

## 10. Provenance requirements

Every normalized entity and relationship must be traceable to its source.

Minimum provenance information:

- Source archive identity.
- Archive-member locator.
- Native source identifier, when present.
- Source record locator.
- Source timestamp, when supplied.
- Parser identity and version.
- Processing timestamp.
- Evidence basis.
- Resolution status.
- Supporting observations.

Raw source structures must remain available for inspection.

Confidence values, if implemented, must supplement rather than replace explicit evidence.

## 11. Content interpretation requirements

Declared format metadata and observed format characteristics must be stored separately.

CICS must preserve:
- Declared filename.
- Declared extension.
- Declared MIME type.
- Detected file signature.
- Detected format.
- Detected text encoding.
- Parser identity and version.
- Extraction result.
- Extraction errors or warnings.

Parsing must not modify original payload bytes.

A failed parser must not cause the source asset to be discarded.

Unsupported formats must remain represented as source assets with an explicit extraction status.

## 12. RAG corpus boundary

The normalized CICS model supplies source material to the generic RAG system.

The initial document construction strategy supports:

1. Conversation-level documents.
2. Message-level documents.
3. File-level documents.

Documents must retain source relationships.

Chunks must retain:
- Document identity.
- Source identity.
- Source spans or structural locators.
- Chunk ordinal.
- Content fingerprint.
- Chunking policy and version.
- Relevant entity references.

Conversation context expansion should use the normalized graph rather than flattening entire conversations into individual chunks.

Embeddings and vector indexes are disposable derived artifacts and must be reproducible from the declared corpus build inputs.

## 13. Preservation versus retrieval policy

Preservation and retrieval visibility are separate concerns.

All source records must be represented according to the archive preservation policy.

Not all records are automatically eligible for ordinary semantic retrieval.

Retrieval policy must account for:
- User-authored content.
- Assistant-generated content.
- Tool output.
- Imported or quoted content.
- Structural metadata.
- Internal or non-user-facing message types.
- Sensitive or restricted source material.

Internal message types must not become ordinary retrieval content merely because they exist in the archive.

Access control and privacy policy must be enforced independently of ingestion completeness.

## 14. Uncertainty register

The following questions remain open and must not be treated as settled assumptions:

1. Explanation of the difference between the 63,827 indexed message IDs and 63,924 content-bearing messages.
2. Complete inventory of native message types and their content structures.
3. Full structural reference-type coverage.
4. Handling of missing or duplicate native message identifiers.
5. Complete interpretation of asset-index and library-record lifecycle metadata.
6. Detailed handling of non-text and multimodal message content.
7. Retrieval eligibility rules for internal and sensitive content.
8. Parser coverage and validation requirements for all observed file formats.

These questions do not prevent adoption of the core domain model.

## 15. Validation and acceptance criteria

The export adapter and normalized model will be considered structurally validated when:

1. Archive members can be enumerated and located reproducibly.
2. Conversation records can be reconstructed from native source records.
3. Message nodes and graph relationships can be compared against the original graph.
4. Structural reference occurrences are preserved and traceable.
5. Native asset, library, index, and payload identities remain distinct.
6. Unresolved and ambiguous references remain represented.
7. Payload fingerprints are reproducible.
8. Declared and detected formats are independently retained.
9. Derived documents and chunks can be regenerated without modifying source records.
10. Validation failures and unsupported structures are reported explicitly.

Acceptance must be based on reproducible tests, not on successful execution alone.

## 16. Versioning and change control

Changes to identity rules, source interpretation, relationship semantics, or preservation requirements require explicit schema and architecture versioning.

Existing normalized records must not be silently reinterpreted under changed rules.

Parser changes must be identifiable and reproducible.

A new export format or previously unknown source structure must trigger a documented compatibility assessment.

## 17. Architectural conclusion

CICS will treat the ChatGPT export as a connected source dataset rather than a collection of independent conversation transcripts.

The normalized model will preserve native identities, source structures, relationships, provenance, and uncertainty.

The RAG corpus will be a derived and reproducible retrieval representation of that model.

The resulting architecture is intended to support accurate conversational continuity, historical reconstruction, project knowledge, decision traceability, and evidence-backed retrieval without sacrificing the integrity of the original source material.

**Status:** Proposed for architecture review. Not yet approved for implementation.
