# Explain Data Export (30)

- Conversation ID: `6b0b38a7-8e78-83e8-96b7-c00ebd16712e`
- Exported: 2026-12-08T21:56:48.195Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## User

def build_manifest_entry(path: Path, root: Path, config: dict) -> dict: \
&#x20;   section, authority_level, project = derive_authority_and_project(path, root, config) \
&#x20;   language = detect_language(path, config) \
&#x20;\
&#x20;   entry = { \
&#x20;       "schema_id": config["metadata_schema_id"], \
&#x20;       "section": section, \
&#x20;       "authority_level": authority_level, \
&#x20;       "language": language, \
&#x20;       "project": project, \
&#x20;       "source_path": normalize_path(path), \
&#x20;       "filename": path.name, \
&#x20;       "doc_id": doc_id_from_path(path), \
&#x20;       "file_hash": file_hash_from_path(path), \
&#x20;       "file_size_bytes": file_size_bytes(path), \
&#x20;       "corpus": config["corpus_id"], \
&#x20;   } \
&#x20;\
&#x20;   return entry \
&#x20;\
&#x20;\
def canonicalize_manifest_entry(entry: dict) -> dict: \
&#x20;   missing = [k for k in CANONICAL_MANIFEST_FIELDS if k not in entry] \
&#x20;   extra = [k for k in entry if k not in CANONICAL_MANIFEST_FIELDS] \
&#x20;\
&#x20;   if missing: \
&#x20;       raise ManifestBuildError(f"Manifest entry missing canonical fields: {missing}") \
&#x20;   if extra: \
&#x20;       raise ManifestBuildError(f"Manifest entry has unexpected fields: {extra}") \
&#x20;\
&#x20;   return {key: entry[key] for key in CANONICAL_MANIFEST_FIELDS} \
&#x20;\
&#x20;\
def write_manifest(entries: list[dict], output_path: Path) -> None: \
&#x20;   output_path.parent.mkdir(parents=True, exist_ok=True) \
&#x20;\
&#x20;   with output_path.open("w", encoding="utf-8", newline="\n") as f: \
&#x20;       for entry in entries: \
&#x20;           canonical = canonicalize_manifest_entry(entry) \
&#x20;           line = json.dumps( \
&#x20;               canonical, \
&#x20;               ensure_ascii=False, \
&#x20;               separators=(",", ":"), \
&#x20;           ) \
&#x20;           f.write(line) \
&#x20;           f.write("\n") \
&#x20;\
&#x20;\
def build_manifest( \
&#x20;   base_root: Path = Path("/home/kimberly/cics_v2"), \
&#x20;   config_path: Path = CONFIG_PATH, \
) -> Path: \
&#x20;   config = load_config(config_path) \
&#x20;   root = sources_root(base_root) \
&#x20;\
&#x20;   structure_errors = validate_controlled_layer(root, config) \
&#x20;   if structure_errors: \
&#x20;       raise ManifestBuildError("Controlled-layer validation failed:\n" + "\n".join(structure_errors)) \
&#x20;\
&#x20;   entries: list[dict] = [] \
&#x20;   seen_doc_ids: set[str] = set() \
&#x20;\
&#x20;   for path in iter_source_files(root): \
&#x20;       entry = build_manifest_entry(path, root, config) \
&#x20;       doc_id = entry["doc_id"] \
&#x20;\
&#x20;       if doc_id in seen_doc_ids: \
&#x20;           raise ManifestBuildError(f"Duplicate doc_id detected: {doc_id} for {path}") \
&#x20;       seen_doc_ids.add(doc_id) \
&#x20;\
&#x20;       entries.append(entry) \
&#x20;\
&#x20;   output_path = base_root.expanduser().resolve() / "sources_manifest.jsonl" \
&#x20;   write_manifest(entries, output_path) \
&#x20;   return output_path \
&#x20;\
&#x20;\
def main() -> None: \
&#x20;   output_path = build_manifest() \
&#x20;   print(f"[OK] Wrote manifest: {output_path}") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main() \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## User

160 recovery/donor_snapshots/R3/directory_builder.py \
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

This reveals an important distinction between the two donor modules.

`manifest_builder.py` is a deterministic file-manifest generator. `directory_builder.py` is a controlled directory-taxonomy manager. They are related in R3, but they should not become inseparable parts of CICS.

### Assessment of `directory_builder.py`

| Function | Assessment | Reason |
|---|---|---|
| `load_config()` | Adapt | Configuration loading belongs in the existing CICS config layer. |
| `sources_root()` | Reject as universal behavior | Hardcodes the donor's coding-corpus layout. |
| `required_section_paths()` | Retain as policy-specific logic | Useful only if a controlled corpus layout is explicitly required. |
| `allowed_controlled_children()` | Retain as policy-specific logic | Encodes authority taxonomy, not universal CICS rules. |
| `validate_controlled_layer()` | Adapt | Useful structural validation, but it assumes an exact directory taxonomy. |
| `create_required_structure()` | Separate from validation | A validator should not silently create or modify the structure it validates. |
| `build_and_validate()` | Reject as a general entry point | Combines filesystem mutation, configuration, and validation. |

### Important implications for CICS

1. **CICS should register sources, not enforce a coding-project directory layout.** ChatGPT exports, documents, archives, and other source types may have different internal structures.
2. **Source discovery and directory creation must be separate operations.** A manifest build should not create missing source directories or alter the corpus being inspected.
3. **Authority, project, section, and language should be policy metadata.** They must not become mandatory fields on every canonical document.
4. **The donor's absolute-path assumptions must be removed from identity and portable records.**

I would not promote either donor module wholesale. The useful functionality should be separated into corpus discovery, configurable classification, metadata validation, and deterministic manifest construction.

### Next: inspect the donor hashing implementation

This is the critical dependency because it determines whether source identity survives a directory move.

Run:

```bash
sed -n '1,220p' recovery/donor_snapshots/R3/hashing.py
```

We need to compare its identity and hashing behavior against the existing `src/cics/provenance/identity.py` and `hashing.py` before designing the promotion boundary. No files need to be changed yet.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
from pathlib import Path \
from typing import Union \
&#x20;\
import blake3 \
&#x20;\
&#x20;\
PathLike = Union[str, Path] \
&#x20;\
&#x20;\
def \_to_path(p: PathLike) -> Path: \
&#x20;   if isinstance(p, Path): \
&#x20;       return p \
&#x20;   return Path(p) \
&#x20;\
&#x20;\
def normalize_path(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   Apply canonical path normalization rules: \
&#x20;\
&#x20;   - absolute path REQUIRED \
&#x20;   - resolve symlinks \
&#x20;   - normalize separators to '/' \
&#x20;   - preserve case \
&#x20;   - remove trailing slash \
&#x20;   - no relative paths allowed \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_absolute(): \
&#x20;       raise ValueError(f"Path must be absolute: {p}") \
&#x20;\
&#x20;   normalized = path.as_posix() \
&#x20;\
&#x20;   if normalized != "/" and normalized.endswith("/"): \
&#x20;       normalized = normalized.rstrip("/") \
&#x20;\
&#x20;   return normalized \
&#x20;\
&#x20;\
def blake3_hex(data: bytes) -> str: \
&#x20;   return blake3.blake3(data).hexdigest() \
&#x20;\
&#x20;\
def doc_id_from_path(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   doc_id = blake3(normalized_absolute_path) \
&#x20;   """ \
&#x20;   normalized = normalize_path(p) \
&#x20;   return blake3_hex(normalized.encode("utf-8")) \
&#x20;\
&#x20;\
def file_hash_from_path(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   file_hash = blake3(file_bytes) \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Not a file: {p}") \
&#x20;\
&#x20;   h = blake3.blake3() \
&#x20;   with path.open("rb") as f: \
&#x20;       for chunk in iter(lambda: f.read(1024 \* 1024), b""): \
&#x20;           h.update(chunk) \
&#x20;   return h.hexdigest() \
&#x20;\
&#x20;\
def file_size_bytes(p: PathLike) -> int: \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Not a file: {p}") \
&#x20;\
&#x20;   return path.stat().st_size \
&#x20;\
&#x20;\
def manifest_hash_from_file(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   manifest_hash = blake3(bytes_of_sources_manifest.jsonl) \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Manifest not found: {p}") \
&#x20;\
&#x20;   data = path.read_bytes() \
&#x20;   return blake3_hex(data) \
&#x20;\
&#x20;\
def config_hash_from_file(p: PathLike) -> str: \
&#x20;   """ \
&#x20;   config_hash = blake3(bytes_of_canonical_control_layer_config.json) \
&#x20;   """ \
&#x20;   path = \_to_path(p).expanduser().resolve() \
&#x20;\
&#x20;   if not path.is_file(): \
&#x20;       raise ValueError(f"Config not found: {p}") \
&#x20;\
&#x20;   data = path.read_bytes() \
&#x20;   return blake3_hex(data) \
&#x20;\
&#x20;\
def snapshot_id(manifest_hash: str, config_hash: str) -> str: \
&#x20;   """ \
&#x20;   snapshot_id = blake3(manifest_hash + ":" + config_hash) \
&#x20;   """ \
&#x20;   combined = f"{manifest_hash}:{config_hash}".encode("utf-8") \
&#x20;   return blake3_hex(combined) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The hashing donor contains both reusable primitives and one identity design that conflicts with CICS.

### Hashing assessment

| Function | Decision | Rationale |
|---|---|---|
| `blake3_hex()` | Keep/adapt | Generic deterministic content hashing. |
| `normalize_path()` | Adapt | Useful for runtime filesystem operations, but not portable record identity. |
| `doc_id_from_path()` | Reject | Absolute-path-derived IDs change when the corpus moves. |
| `file_hash_from_path()` | Keep/adapt | Content hash is independent of the file's location. |
| `file_size_bytes()` | Keep/adapt | Useful source metadata. |
| `manifest_hash_from_file()` | Keep/adapt | Hashes exact serialized manifest bytes. |
| `config_hash_from_file()` | Adapt | Hashes exact config bytes; distinguish raw config hash from canonical semantic config hash. |
| `snapshot_id()` | Adapt | Useful deterministic composition, but its input contract needs to be formalized. |

**The critical distinction is between content identity and document identity.**

A file's content hash answers: *Are these bytes identical?*

A document ID answers: *Is this the same logical source document?*

Those are not interchangeable. Two different documents can have identical bytes, and one logical document can change bytes over time. CICS must preserve that distinction.

Also, the donor's `normalize_path()` resolves the path before checking whether it is absolute. Consequently, a relative path is converted into an absolute path rather than rejected as the docstring promises. That is a donor defect, though it does not require preserving the donor's path policy.

### Next: compare with the existing CICS implementation

Run:

```bash
sed -n '1,240p' src/cics/provenance/identity.py && printf '\n--- CICS HASHING ---\n' && sed -n '1,240p' src/cics/provenance/hashing.py
```

This comparison will establish what CICS already owns, which donor functions are redundant, and whether any identity behavior still needs to be specified. We should extend the existing provenance foundation rather than introduce a competing identity system.

## User

from \_\_future\_\_ import annotations \
&#x20;\
import re \
import uuid \
from collections.abc import Mapping, Sequence \
from typing import Any \
&#x20;\
from .hashing import blake3_hex, canonical_json_bytes \
&#x20;\
&#x20;\
\_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb"} \
\_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb)\_[a-f0-9]{64}$") \
\_ARTIFACT_ID_RE = re.compile(r"^art\_[a-f0-9]{32}$") \
\_ENTITY_ID_RE = re.compile(r"^ent\_[a-z0-9][a-z0-9.\_-]\*$") \
&#x20;\
&#x20;\
def \_hash_id(prefix: str, payload: bytes) -> str: \
&#x20;   if prefix not in \_HASH_ID_PREFIXES: \
&#x20;       raise ValueError(f"Unsupported hash ID prefix: {prefix}") \
&#x20;   return f"{prefix}\_{blake3_hex(payload)}" \
&#x20;\
&#x20;\
def source_id(source_format: str, exact_source_bytes: bytes) -> str: \
&#x20;   if not source_format.strip(): \
&#x20;       raise ValueError("source_format must be non-empty") \
&#x20;   return \_hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes) \
&#x20;\
&#x20;\
def document_id_from_native( \
&#x20;   source_format: str, \
&#x20;   native_object_type: str, \
&#x20;   native_document_id: str, \
) -> str: \
&#x20;   parts = (source_format, native_object_type, native_document_id) \
&#x20;   if any(not part.strip() for part in parts): \
&#x20;       raise ValueError("Native document identity fields must be non-empty") \
&#x20;   payload = b"\0".join(part.encode("utf-8") for part in parts) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
&#x20;\
def document_id_from_fingerprint( \
&#x20;   source_format: str, \
&#x20;   canonicalization_version: str, \
&#x20;   canonical_document: Mapping[str, Any] | Sequence[Any], \
) -> str: \
&#x20;   if not source_format.strip() or not canonicalization_version.strip(): \
&#x20;       raise ValueError("source_format and canonicalization_version must be non-empty") \
&#x20;   payload = ( \
&#x20;       source_format.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonicalization_version.encode("utf-8") \
&#x20;       + b"\0" \
&#x20;       + canonical_json_bytes(canonical_document) \
&#x20;   ) \
&#x20;   return \_hash_id("doc", payload) \
&#x20;\
def node_id(document_id: str, native_node_id: str) -> str: \
&#x20;   """Return a deterministic identity for a graph node within a document.""" \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;\
&#x20;   if not isinstance(native_node_id, str) or not native_node_id.strip(): \
&#x20;       raise ValueError("native_node_id must be a non-empty string") \
&#x20;\
&#x20;   payload = ( \
&#x20;       document_id.encode("ascii") \
&#x20;       + b"\0" \
&#x20;       + native_node_id.encode("utf-8") \
&#x20;   ) \
&#x20;   return \_hash_id("node", payload) \
&#x20;\
&#x20;\
&#x20;\
def edge_id( \
&#x20;   document_id: str, \
&#x20;   \*, \
&#x20;   relationship_type: str, \
&#x20;   source_native_node_id: str, \
&#x20;   target_native_node_id: str, \
&#x20;   source_locator: Mapping[str, Any], \
&#x20;   edge_ordinal: int, \
&#x20;   native_edge_id: str | None = None, \
) -> str: \
&#x20;   """Return a deterministic, document-scoped identity for a graph edge.""" \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   required = { \
&#x20;       "relationship_type": relationship_type, \
&#x20;       "source_native_node_id": source_native_node_id, \
&#x20;       "target_native_node_id": target_native_node_id, \
&#x20;   } \
&#x20;   for name, value in required.items(): \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{name} must be a non-empty string") \
&#x20;   if not isinstance(source_locator, Mapping) or not source_locator: \
&#x20;       raise ValueError("source_locator must be a non-empty mapping") \
&#x20;   if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0: \
&#x20;       raise ValueError("edge_ordinal must be a non-negative integer") \
&#x20;\
&#x20;   if native_edge_id is not None: \
&#x20;       if not isinstance(native_edge_id, str) or not native_edge_id.strip(): \
&#x20;           raise ValueError("native_edge_id must be a non-empty string when provided") \
&#x20;       projection = {"native_edge_id": native_edge_id} \
&#x20;   else: \
&#x20;       projection = { \
&#x20;           "relationship_type": relationship_type, \
&#x20;           "source_native_node_id": source_native_node_id, \
&#x20;           "target_native_node_id": target_native_node_id, \
&#x20;           "source_locator": dict(source_locator), \
&#x20;           "edge_ordinal": edge_ordinal, \
&#x20;       } \
&#x20;\
&#x20;   payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection) \
&#x20;   return \_hash_id("edge", payload) \
&#x20;\
&#x20;\
def message_id(document_id: str, native_or_deterministic_locator: str) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not native_or_deterministic_locator.strip(): \
&#x20;       raise ValueError("message locator must be non-empty") \
&#x20;   payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
&#x20;   return \_hash_id("msg", payload) \
&#x20;\
&#x20;\
def chunk_id( \
&#x20;   \*, \
&#x20;   document_id: str, \
&#x20;   source_spans: Sequence[Mapping[str, Any]], \
&#x20;   content_hash: str, \
&#x20;   chunker_id: str, \
&#x20;   chunker_version: str, \
&#x20;   chunk_policy_hash: str, \
) -> str: \
&#x20;   validate_hash_id(document_id, expected_prefix="doc") \
&#x20;   if not source_spans: \
&#x20;       raise ValueError("source_spans must be non-empty") \
&#x20;   for value, name in ( \
&#x20;       (content_hash, "content_hash"), \
&#x20;       (chunker_id, "chunker_id"), \
&#x20;       (chunker_version, "chunker_version"), \
&#x20;       (chunk_policy_hash, "chunk_policy_hash"), \
&#x20;   ): \
&#x20;       if not value.strip(): \
&#x20;           raise ValueError(f"{name} must be non-empty") \
&#x20;\
&#x20;   projection = { \
&#x20;       "document_id": document_id, \
&#x20;       "source_spans": list(source_spans), \
&#x20;       "content_hash": content_hash, \
&#x20;       "chunker_id": chunker_id, \
&#x20;       "chunker_version": chunker_version, \
&#x20;       "chunk_policy_hash": chunk_policy_hash, \
&#x20;   } \
&#x20;   return \_hash_id("chk", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def embedding_build_id( \
&#x20;   \*, \
&#x20;   chunk_manifest_hash: str, \
&#x20;   model_id: str, \
&#x20;   model_revision: str | None, \
&#x20;   vector_dimension: int, \
&#x20;   embedding_policy_hash: str, \
&#x20;   implementation_id: str, \
&#x20;   implementation_version: str, \
) -> str: \
&#x20;   if vector_dimension <= 0: \
&#x20;       raise ValueError("vector_dimension must be > 0") \
&#x20;   projection = { \
&#x20;       "chunk_manifest_hash": chunk_manifest_hash, \
&#x20;       "model_id": model_id, \
&#x20;       "model_revision": model_revision, \
&#x20;       "vector_dimension": vector_dimension, \
&#x20;       "embedding_policy_hash": embedding_policy_hash, \
&#x20;       "implementation_id": implementation_id, \
&#x20;       "implementation_version": implementation_version, \
&#x20;   } \
&#x20;   for key, value in projection.items(): \
&#x20;       if key == "model_revision" or key == "vector_dimension": \
&#x20;           continue \
&#x20;       if not isinstance(value, str) or not value.strip(): \
&#x20;           raise ValueError(f"{key} must be non-empty") \
&#x20;   return \_hash_id("emb", canonical_json_bytes(projection)) \
&#x20;\
&#x20;\
def new_artifact_id() -> str: \
&#x20;   return f"art\_{uuid.uuid4().hex}" \
&#x20;\
&#x20;\
def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
&#x20;   match = \_HASH_ID_RE.fullmatch(value) \
&#x20;   if not match: \
&#x20;       raise ValueError(f"Invalid canonical hash ID: {value!r}") \
&#x20;   if expected_prefix is not None and match.group(1) != expected_prefix: \
&#x20;       raise ValueError(f"Expected {expected_prefix}\_ ID, got {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_artifact_id(value: str) -> str: \
&#x20;   if not \_ARTIFACT_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid artifact ID: {value!r}") \
&#x20;   return value \
&#x20;\
&#x20;\
def validate_entity_id(value: str) -> str: \
&#x20;   if not \_ENTITY_ID_RE.fullmatch(value): \
&#x20;       raise ValueError(f"Invalid governed entity ID: {value!r}") \
&#x20;   return value \
&#x20;\
\--- CICS HASHING --- \
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Any \
&#x20;\
import blake3 \
&#x20;\
&#x20;\
HASH_HEX_LENGTH = 64 \
&#x20;\
&#x20;\
def blake3_hex(data: bytes) -> str: \
&#x20;   return blake3.blake3(data).hexdigest() \
&#x20;\
&#x20;\
def hash_file(path: str | Path, \*, chunk_size: int = 1024 \* 1024) -> str: \
&#x20;   resolved = Path(path).expanduser().resolve() \
&#x20;   if not resolved.is_file(): \
&#x20;       raise ValueError(f"Not a file: {resolved}") \
&#x20;\
&#x20;   digest = blake3.blake3() \
&#x20;   with resolved.open("rb") as handle: \
&#x20;       for chunk in iter(lambda: handle.read(chunk_size), b""): \
&#x20;           digest.update(chunk) \
&#x20;   return digest.hexdigest() \
&#x20;\
&#x20;\
def canonical_json_bytes(value: Any) -> bytes: \
&#x20;   """Serialize a policy/identity projection deterministically. \
&#x20;\
&#x20;   Record manifests use their schema-defined field order. This helper is for \
&#x20;   hash projections whose contract declares object-key order insignificant. \
&#x20;   """ \
&#x20;\
&#x20;   return ( \
&#x20;       json.dumps( \
&#x20;           value, \
&#x20;           ensure_ascii=False, \
&#x20;           sort_keys=True, \
&#x20;           separators=(",", ":"), \
&#x20;           allow_nan=False, \
&#x20;       ) \
&#x20;       + "\n" \
&#x20;   ).encode("utf-8") \
&#x20;\
&#x20;\
def hash_canonical_json(value: Any) -> str: \
&#x20;   return blake3_hex(canonical_json_bytes(value)) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The comparison confirms that CICS already has a substantially more mature provenance and identity foundation than the R3 donor.

**We should not import R3's `hashing.py` or create a second hashing module.**

### Existing CICS capabilities

| Capability | Existing CICS implementation |
|---|---|
| BLAKE3 content hashing | `blake3_hex()` |
| Streaming file hashing | `hash_file()` |
| Canonical JSON serialization | `canonical_json_bytes()` |
| Canonical source identity | `source_id()` |
| Native document identity | `document_id_from_native()` |
| Fingerprint-based document identity | `document_id_from_fingerprint()` |
| Graph node identity | `node_id()` |
| Graph edge identity | `edge_id()` |
| Message identity | `message_id()` |
| Chunk identity | `chunk_id()` |
| Embedding build identity | `embedding_build_id()` |
| Artifact/entity IDs and validation | Existing dedicated functions |

This already addresses the central R3 problem: CICS can derive document identity from source-native identity or a canonical document fingerprint rather than a machine-specific absolute path.

### One important distinction to preserve

The CICS `canonical_json_bytes()` helper sorts object keys and appends a newline. The R3 manifest writer instead serializes record fields in a fixed schema-defined order without sorting keys.

Those are different serialization contracts, not interchangeable implementations. We should retain the existing distinction:

- **Identity/hash projections:** canonical JSON serialization.
- **Canonical records:** schema-defined field ordering and deterministic manifest serialization.
- **Manifest integrity:** hash the exact bytes actually written.

The next donor worth inspecting is `metadata_validator.py`. Its implementation may contain reusable validation behavior, but we need to determine whether CICS already has the required JSON Schema dependency and validation conventions.

Run:

```bash
sed -n '1,240p' recovery/donor_snapshots/R3/metadata_validator.py
```

After that, we'll compare its rules with the canonical CICS schemas. The goal is complete schema enforcement, not another partial hand-written validator. No source changes yet.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Iterable \
&#x20;\
&#x20;\
class MetadataValidationError(Exception): \
&#x20;   pass \
&#x20;\
&#x20;\
def load_json(path: Path) -> dict: \
&#x20;   return json.loads(path.read_text(encoding="utf-8")) \
&#x20;\
&#x20;\
def validate_required_fields(entry: dict, required: list[str]) -> list[str]\: \
&#x20;   errors = [] \
&#x20;   for field in required: \
&#x20;       if field not in entry: \
&#x20;           errors.append(f"Missing required field: {field}") \
&#x20;   return errors \
&#x20;\
&#x20;\
def validate_no_extra_fields(entry: dict, allowed: set[str]) -> list[str]\: \
&#x20;   return [f"Unexpected field: {k}" for k in entry.keys() if k not in allowed] \
&#x20;\
&#x20;\
def validate_enum(value: str, allowed: list[str], field: str) -> list[str]\: \
&#x20;   if value not in allowed: \
&#x20;       return [f"Invalid value for {field}: {value}"] \
&#x20;   return [] \
&#x20;\
&#x20;\
def validate_pattern(value: str, pattern: str, field: str) -> list[str]\: \
&#x20;   import re \
&#x20;\
&#x20;   if not re.match(pattern, value): \
&#x20;       return [f"Invalid pattern for {field}: {value}"] \
&#x20;   return [] \
&#x20;\
&#x20;\
def validate_entry(entry: dict, schema: dict) -> list[str]\: \
&#x20;   errors = [] \
&#x20;\
&#x20;   required = schema["required"] \
&#x20;   properties = schema["properties"] \
&#x20;   allowed_fields = set(properties.keys()) \
&#x20;\
&#x20;   errors.extend(validate_required_fields(entry, required)) \
&#x20;   errors.extend(validate_no_extra_fields(entry, allowed_fields)) \
&#x20;\
&#x20;   for field, rules in properties.items(): \
&#x20;       if field not in entry: \
&#x20;           continue \
&#x20;\
&#x20;       value = entry[field] \
&#x20;\
&#x20;       if "enum" in rules: \
&#x20;           errors.extend(validate_enum(value, rules["enum"], field)) \
&#x20;\
&#x20;       if "pattern" in rules: \
&#x20;           errors.extend(validate_pattern(value, rules["pattern"], field)) \
&#x20;\
&#x20;       if rules.get("type") == "integer": \
&#x20;           if not isinstance(value, int): \
&#x20;               errors.append(f"Field {field} must be integer") \
&#x20;\
&#x20;       if rules.get("type") == "string": \
&#x20;           if not isinstance(value, str): \
&#x20;               errors.append(f"Field {field} must be string") \
&#x20;           if "minLength" in rules and len(value) < rules["minLength"]\: \
&#x20;               errors.append(f"Field {field} must have minLength {rules['minLength']}") \
&#x20;\
&#x20;   return errors \
&#x20;\
&#x20;\
def iter_manifest_entries(path: Path) -> Iterable[tuple[int, dict]]\: \
&#x20;   with path.open("r", encoding="utf-8") as f: \
&#x20;       for i, line in enumerate(f, start=1): \
&#x20;           if not line.strip(): \
&#x20;               continue \
&#x20;           yield i, json.loads(line) \
&#x20;\
&#x20;\
def validate_manifest( \
&#x20;   manifest_path: Path, \
&#x20;   schema_path: Path, \
) -> None: \
&#x20;   schema = load_json(schema_path) \
&#x20;\
&#x20;   all_errors: list[str] = [] \
&#x20;\
&#x20;   for line_num, entry in iter_manifest_entries(manifest_path): \
&#x20;       errors = validate_entry(entry, schema) \
&#x20;       for err in errors: \
&#x20;           all_errors.append(f"[line {line_num}] {err}") \
&#x20;\
&#x20;   if all_errors: \
&#x20;       raise MetadataValidationError("\n".join(all_errors)) \
&#x20;\
&#x20;\
def main() -> None: \
&#x20;   base = Path("/home/kimberly/cics_v2") \
&#x20;   manifest_path = base / "sources_manifest.jsonl" \
&#x20;   schema_path = base / "metadata_schema_v1.json" \
&#x20;\
&#x20;   validate_manifest(manifest_path, schema_path) \
&#x20;   print("[OK] Metadata validation passed") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main() \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The donor `metadata_validator.py` confirms the matrix's ADAPT decision. It is a useful prototype, but it is not a complete JSON Schema validator.

### Specific defects

1. **Incomplete keyword support:** it checks `required`, `properties`, `enum`, `pattern`, `integer`, `string`, and `minLength`, but omits `const`, numeric bounds, arrays, nested objects, references, formats, and other schema constraints.
2. **Incorrect type handling:** Python considers `bool` a subclass of `int`, so `True` can pass its integer check.
3. **Potential type errors:** it evaluates `len(value)` after detecting a non-string value, which can itself raise an exception.
4. **Pattern handling:** `re.match()` does not enforce a full-string match unless the schema pattern itself is anchored.
5. **Missing semantic validation:** it does not resolve document references, enforce graph relationships, verify manifest dependencies, or check sequence and integrity constraints.
6. **Hardcoded execution paths:** its CLI is tied to the donor's original machine.

The useful behavior worth retaining is the general workflow: load a schema, validate records, report errors with record locations, and fail the validation stage when errors exist.

CICS already has graph-specific semantic validation. The missing piece is a shared structural validation layer that enforces the actual schemas before semantic checks run.

### Next: verify the project's validation dependencies

Before selecting an implementation, we need to know whether the repository already declares a JSON Schema library. We should reuse an existing dependency if one is present rather than add another.

Run:

```bash
rg -n "jsonschema|fastjsonschema|referencing" pyproject.toml requirements* 2>/dev/null || true
```

If the output is empty, we'll inspect the project dependency configuration and `.venv` before deciding how to implement full schema validation. No dependency changes yet.

## User

pyproject.toml \
12:  "**jsonschema**>=4.23,<5", \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

Good. CICS already declares `jsonschema>=4.23,<5`. There is no reason to adopt the donor's partial validator or introduce another dependency.

**This resolves the structural-validation implementation choice:** use the existing `jsonschema` library against the canonical files under `schemas/`, then run CICS semantic validators for cross-record constraints.

The intended validation layers are:

1. **Structural:** JSON Schema enforcement, including types, required fields, constants, patterns, nested structures, and additional-property rules.
2. **Referential:** IDs and references resolve to the correct records and documents.
3. **Sequence:** ordering and ordinal constraints.
4. **Integrity:** content hashes, manifest hashes, and upstream build references.

Next, let's inspect the donor's determinism verifier. It may provide a reusable test pattern for proving repeatable manifest output.

```bash
sed -n '1,240p' recovery/donor_snapshots/R3/determinism_verifier.py
```

We should distinguish repeatability at one filesystem location from actual path-independent reproducibility.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
from pathlib import Path \
&#x20;\
from manifest_builder import build_manifest \
&#x20;\
&#x20;\
class DeterminismError(Exception): \
&#x20;   pass \
&#x20;\
&#x20;\
def verify_manifest_determinism(base_root: Path) -> Path: \
&#x20;   manifest_path = build_manifest(base_root=base_root) \
&#x20;   first_bytes = manifest_path.read_bytes() \
&#x20;\
&#x20;   manifest_path = build_manifest(base_root=base_root) \
&#x20;   second_bytes = manifest_path.read_bytes() \
&#x20;\
&#x20;   if first_bytes != second_bytes: \
&#x20;       raise DeterminismError("Manifest determinism verification failed: byte contents differ between runs") \
&#x20;\
&#x20;   return manifest_path \
&#x20;\
&#x20;\
def main() -> None: \
&#x20;   base_root = Path("/home/kimberly/cics_v2") \
&#x20;   manifest_path = verify_manifest_determinism(base_root) \
&#x20;   print(f"[OK] Determinism verified for manifest: {manifest_path}") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main() \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The determinism verifier is small and conceptually useful, but its current test is weaker than its name suggests.

### What it actually proves

It builds the same manifest twice, at the same location, using the same configuration and source files, then compares the exact bytes.

That tests **same-input repeatability**. It does not establish:

- Stable document IDs after moving the corpus.
- Stable manifest bytes when the source root changes.
- Stability when filesystem enumeration order changes.
- Correct invalidation when source bytes or processing policy change.
- That the build avoids modifying source data.

There is also a design concern: `build_manifest()` writes to the canonical output path both times. A verifier should ideally build into isolated temporary destinations and compare outputs without overwriting production artifacts.

**Decision: KEEP the determinism test concept, ADAPT its implementation.** It belongs in CICS tests and build verification, not as a second manifest-building implementation.

### Next: inspect the donor audit/reporting component

This is the last major R3 implementation component. We need to determine whether it provides useful corpus-level diagnostics beyond structural validation.

Run:

```bash
sed -n '1,260p' recovery/donor_snapshots/R3/audit_report.py
```

We'll assess whether its reporting logic belongs in CICS's corpus audit layer, and separate useful diagnostics from coding-corpus-specific metrics. No files have been modified or promoted.

## User

\#!/usr/bin/env python3 \
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from collections import Counter \
from pathlib import Path \
&#x20;\
from metadata_validator import validate_entry, load_json \
&#x20;\
&#x20;\
class AuditError(Exception): \
&#x20;   pass \
&#x20;\
&#x20;\
def iter_manifest_entries(path: Path): \
&#x20;   with path.open("r", encoding="utf-8") as f: \
&#x20;       for i, line in enumerate(f, start=1): \
&#x20;           if not line.strip(): \
&#x20;               continue \
&#x20;           yield i, json.loads(line) \
&#x20;\
&#x20;\
def build_audit(manifest_path: Path, schema_path: Path) -> dict: \
&#x20;   schema = load_json(schema_path) \
&#x20;\
&#x20;   total_files = 0 \
&#x20;   valid_files = 0 \
&#x20;   invalid_files = 0 \
&#x20;\
&#x20;   per_section_counts: Counter[str] = Counter() \
&#x20;   authority_distribution: Counter[str] = Counter() \
&#x20;   language_distribution: Counter[str] = Counter() \
&#x20;\
&#x20;   invalid_entries: list[dict] = [] \
&#x20;\
&#x20;   for line_num, entry in iter_manifest_entries(manifest_path): \
&#x20;       total_files += 1 \
&#x20;\
&#x20;       section = entry.get("section") \
&#x20;       authority = entry.get("authority_level") \
&#x20;       language = entry.get("language") \
&#x20;\
&#x20;       if isinstance(section, str): \
&#x20;           per_section_counts[section] += 1 \
&#x20;       if isinstance(authority, str): \
&#x20;           authority_distribution[authority] += 1 \
&#x20;       if isinstance(language, str): \
&#x20;           language_distribution[language] += 1 \
&#x20;\
&#x20;       errors = validate_entry(entry, schema) \
&#x20;       if errors: \
&#x20;           invalid_files += 1 \
&#x20;           invalid_entries.append( \
&#x20;               { \
&#x20;                   "line": line_num, \
&#x20;                   "errors": errors, \
&#x20;               } \
&#x20;           ) \
&#x20;       else: \
&#x20;           valid_files += 1 \
&#x20;\
&#x20;   return { \
&#x20;       "total_files": total_files, \
&#x20;       "valid_files": valid_files, \
&#x20;       "invalid_files": invalid_files, \
&#x20;       "per_section_counts": dict(sorted(per_section_counts.items())), \
&#x20;       "authority_distribution": dict(sorted(authority_distribution.items())), \
&#x20;       "language_distribution": dict(sorted(language_distribution.items())), \
&#x20;       "status": "pass" if invalid_files == 0 else "fail", \
&#x20;       "invalid_entries": invalid_entries, \
&#x20;   } \
&#x20;\
&#x20;\
def write_json_report(report: dict, output_path: Path) -> None: \
&#x20;   output_path.parent.mkdir(parents=True, exist_ok=True) \
&#x20;   output_path.write_text( \
&#x20;       json.dumps(report, indent=2, ensure_ascii=False) + "\n", \
&#x20;       encoding="utf-8", \
&#x20;       newline="\n", \
&#x20;   ) \
&#x20;\
&#x20;\
def write_text_report(report: dict, output_path: Path) -> None: \
&#x20;   lines: list[str] = [] \
&#x20;   lines.append("CONTROL LAYER AUDIT REPORT") \
&#x20;   lines.append(f"status: {report['status']}") \
&#x20;   lines.append(f"total_files: {report['total_files']}") \
&#x20;   lines.append(f"valid_files: {report['valid_files']}") \
&#x20;   lines.append(f"invalid_files: {report['invalid_files']}") \
&#x20;   lines.append("") \
&#x20;   lines.append("per_section_counts:") \
&#x20;   for key, value in report["per_section_counts"].items(): \
&#x20;       lines.append(f"  {key}: {value}") \
&#x20;   lines.append("") \
&#x20;   lines.append("authority_distribution:") \
&#x20;   for key, value in report["authority_distribution"].items(): \
&#x20;       lines.append(f"  {key}: {value}") \
&#x20;   lines.append("") \
&#x20;   lines.append("language_distribution:") \
&#x20;   for key, value in report["language_distribution"].items(): \
&#x20;       lines.append(f"  {key}: {value}") \
&#x20;\
&#x20;   if report["invalid_entries"]\: \
&#x20;       lines.append("") \
&#x20;       lines.append("invalid_entries:") \
&#x20;       for item in report["invalid_entries"]\: \
&#x20;           lines.append(f"  line {item['line']}:") \
&#x20;           for err in item["errors"]\: \
&#x20;               lines.append(f"    - {err}") \
&#x20;\
&#x20;   output_path.parent.mkdir(parents=True, exist_ok=True) \
&#x20;   output_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n") \
&#x20;\
&#x20;\
def main() -> None: \
&#x20;   base = Path("/home/kimberly/cics_v2") \
&#x20;   manifest_path = base / "sources_manifest.jsonl" \
&#x20;   schema_path = base / "metadata_schema_v1.json" \
&#x20;\
&#x20;   json_report_path = base / "audit_report.json" \
&#x20;   text_report_path = base / "audit_report.txt" \
&#x20;\
&#x20;   report = build_audit(manifest_path, schema_path) \
&#x20;   write_json_report(report, json_report_path) \
&#x20;   write_text_report(report, text_report_path) \
&#x20;\
&#x20;   if report["status"] != "pass": \
&#x20;       raise AuditError("[FAIL] Audit report generated with invalid entries") \
&#x20;\
&#x20;   print(f"[OK] Wrote audit reports: {json_report_path} | {text_report_path}") \
&#x20;\
&#x20;\
if \_\_name\_\_ == "\_\_main\_\_": \
&#x20;   main() \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The audit donor has a useful reporting pattern, but it inherits the limitations of `metadata_validator.py` and is tightly coupled to the R3 coding-corpus manifest.

### Audit component assessment

| Capability | Decision | Reason |
|---|---|---|
| Record totals and validation counts | Keep/adapt | Useful for any corpus audit. |
| Invalid-record details | Keep/adapt | Essential for actionable diagnostics. |
| Section distribution | Policy-specific | Not universal CICS metadata. |
| Authority distribution | Policy-specific | Useful only when authority classification is configured. |
| Language distribution | Keep/adapt | Useful when language metadata exists. |
| JSON and text reports | Keep/adapt | Useful output formats. |
| Hardcoded report destinations | Reject | Output paths must be configured or supplied by the caller. |
| Revalidating with donor validator | Reject | Must use the canonical JSON Schema and CICS semantic validation layers. |

There is another issue: the donor counts distributions before validating records. That can be useful for diagnostics, but the report should distinguish observed values from validated values so malformed metadata is not presented as authoritative.

The historical `audit_report.json` should remain evidence of the donor's previous run, not become a live CICS audit result.

### Next: inspect the donor metadata schema

We have now reviewed the R3 implementation modules. Before deciding what to promote, we need to understand the donor's metadata contract and compare it with CICS's existing canonical schemas.

Run:

```bash
cat recovery/donor_snapshots/R3/metadata_schema_v1.json
```

This should be short enough to inspect as a whole. After that, we'll examine `canonical_control_layer_config.json`, then reconcile the donor's actual capabilities with the CICS reconstruction documents. We should finish that reconciliation before promoting code.

## User

{ \
&#x20; "schema_id": "metadata_schema_v1", \
&#x20; "type": "object", \
&#x20; "required": [ \
&#x20;   "schema_id", \
&#x20;   "section", \
&#x20;   "authority_level", \
&#x20;   "language", \
&#x20;   "project", \
&#x20;   "source_path", \
&#x20;   "filename", \
&#x20;   "doc_id", \
&#x20;   "file_hash", \
&#x20;   "file_size_bytes", \
&#x20;   "corpus" \
&#x20; ], \
&#x20; "properties": { \
&#x20;   "schema_id": { \
&#x20;     "type": "string", \
&#x20;     "const": "metadata_schema_v1" \
&#x20;   }, \
&#x20;   "section": { \
&#x20;     "type": "string", \
&#x20;     "enum": [ \
&#x20;       "my_projects", \
&#x20;       "addon_examples", \
&#x20;       "wow_ui_source", \
&#x20;       "wow_api", \
&#x20;       "lua_docs", \
&#x20;       "python_docs", \
&#x20;       "yaml_docs", \
&#x20;       "git_docs", \
&#x20;       "github_docs", \
&#x20;       "docker_docs", \
&#x20;       "kubernetes_docs", \
&#x20;       "terraform_docs", \
&#x20;       "cloudflare_docs", \
&#x20;       "cloud_providers", \
&#x20;       "linux_ops", \
&#x20;       "steamos_ops", \
&#x20;       "networking_ops", \
&#x20;       "hardware_manuals", \
&#x20;       "vector_db_docs", \
&#x20;       "database_docs", \
&#x20;       "ci_cd_docs", \
&#x20;       "build_systems", \
&#x20;       "package_managers", \
&#x20;       "shell_docs", \
&#x20;       "csharp_docs", \
&#x20;       "cpp_docs", \
&#x20;       "coding_principles", \
&#x20;       "notes" \
&#x20;     ] \
&#x20;   }, \
&#x20;   "authority_level": { \
&#x20;     "type": "string", \
&#x20;     "enum": [ \
&#x20;       "official", \
&#x20;       "community", \
&#x20;       "n/a" \
&#x20;     ] \
&#x20;   }, \
&#x20;   "language": { \
&#x20;     "type": "string", \
&#x20;     "enum": [ \
&#x20;       "lua", \
&#x20;       "python", \
&#x20;       "bash", \
&#x20;       "yaml", \
&#x20;       "json", \
&#x20;       "terraform", \
&#x20;       "xml", \
&#x20;       "text", \
&#x20;       "dockerfile", \
&#x20;       "csharp", \
&#x20;       "cpp", \
&#x20;       "c", \
&#x20;       "toml", \
&#x20;       "ini", \
&#x20;       "conf", \
&#x20;       "powershell", \
&#x20;       "rust", \
&#x20;       "go", \
&#x20;       "javascript", \
&#x20;       "typescript", \
&#x20;       "javascriptreact", \
&#x20;       "typescriptreact", \
&#x20;       "java", \
&#x20;       "kotlin", \
&#x20;       "swift", \
&#x20;       "php", \
&#x20;       "sql", \
&#x20;       "unknown" \
&#x20;     ] \
&#x20;   }, \
&#x20;   "project": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "source_path": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "filename": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "doc_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^[a-f0-9]+$" \
&#x20;   }, \
&#x20;   "file_hash": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^[a-f0-9]+$" \
&#x20;   }, \
&#x20;   "file_size_bytes": { \
&#x20;     "type": "integer", \
&#x20;     "minimum": 0 \
&#x20;   }, \
&#x20;   "corpus": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   } \
&#x20; }, \
&#x20; "additionalProperties": false \
} \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_sys**\
&#x20;

## Assistant

This schema confirms that R3's metadata contract is specific to its original engineering corpus. It is not a suitable replacement or extension of CICS's canonical document schema.

### Schema assessment

| Field | CICS disposition |
|---|---|
| `schema_id` | Retain schema identification, using canonical CICS IDs. |
| `section` | Optional classification policy. |
| `authority_level` | Optional provenance/classification metadata. |
| `language` | Optional descriptive metadata. |
| `project` | Optional project classification. |
| `source_path` | Replace with portable source-locator semantics. |
| `filename` | Descriptive metadata, not identity. |
| `doc_id` | Replace with canonical CICS document identity. |
| `file_hash` | Map to content-integrity hashing, not document identity. |
| `file_size_bytes` | Optional source metadata. |
| `corpus` | Resolve through CICS source/corpus configuration. |

The donor schema also illustrates why the existing partial validator was inadequate: it does not enforce the `const` value or `minimum` constraint, even though both are present in this schema.

**Decision:** preserve this schema as historical donor evidence. Do not merge its fields into `document_record_v1.json`. Any useful classifications should be represented through explicitly governed optional metadata or policy-specific records.

### Next: inspect the donor configuration

Run:

```bash
cat recovery/donor_snapshots/R3/canonical_control_layer_config.json
```

This will show which policies are genuinely configurable and which are embedded assumptions in the donor implementation.

## User

{ \
&#x20; "schema_id": "control_layer_config_v1", \
&#x20; "metadata_schema_id": "metadata_schema_v1", \
&#x20; "corpus_id": "coding_v2", \
&#x20; "hash_algorithms": { \
&#x20;   "doc_id": "blake3", \
&#x20;   "file_hash": "blake3", \
&#x20;   "manifest_hash": "blake3", \
&#x20;   "config_hash": "blake3", \
&#x20;   "snapshot_id": "blake3" \
&#x20; }, \
&#x20; "sections": [ \
&#x20;   "my_projects", \
&#x20;   "addon_examples", \
&#x20;   "wow_ui_source", \
&#x20;   "wow_api", \
&#x20;   "lua_docs", \
&#x20;   "python_docs", \
&#x20;   "yaml_docs", \
&#x20;   "git_docs", \
&#x20;   "github_docs", \
&#x20;   "docker_docs", \
&#x20;   "kubernetes_docs", \
&#x20;   "terraform_docs", \
&#x20;   "cloudflare_docs", \
&#x20;   "cloud_providers", \
&#x20;   "linux_ops", \
&#x20;   "steamos_ops", \
&#x20;   "networking_ops", \
&#x20;   "hardware_manuals", \
&#x20;   "vector_db_docs", \
&#x20;   "database_docs", \
&#x20;   "ci_cd_docs", \
&#x20;   "build_systems", \
&#x20;   "package_managers", \
&#x20;   "shell_docs", \
&#x20;   "csharp_docs", \
&#x20;   "cpp_docs", \
&#x20;   "coding_principles", \
&#x20;   "notes" \
&#x20; ], \
&#x20; "authority_levels": [ \
&#x20;   "official", \
&#x20;   "community", \
&#x20;   "n/a" \
&#x20; ], \
&#x20; "authority_split_sections": [ \
&#x20;   "git_docs", \
&#x20;   "github_docs", \
&#x20;   "docker_docs", \
&#x20;   "kubernetes_docs", \
&#x20;   "terraform_docs", \
&#x20;   "cloudflare_docs", \
&#x20;   "cloud_providers", \
&#x20;   "linux_ops", \
&#x20;   "steamos_ops", \
&#x20;   "networking_ops", \
&#x20;   "vector_db_docs", \
&#x20;   "database_docs", \
&#x20;   "ci_cd_docs", \
&#x20;   "build_systems", \
&#x20;   "package_managers", \
&#x20;   "shell_docs", \
&#x20;   "csharp_docs", \
&#x20;   "cpp_docs" \
&#x20; ], \
&#x20; "non_split_sections": [ \
&#x20;   "my_projects", \
&#x20;   "addon_examples", \
&#x20;   "wow_ui_source", \
&#x20;   "wow_api", \
&#x20;   "lua_docs", \
&#x20;   "python_docs", \
&#x20;   "yaml_docs", \
&#x20;   "hardware_manuals", \
&#x20;   "coding_principles", \
&#x20;   "notes" \
&#x20; ], \
&#x20; "cloud_provider_children": [ \
&#x20;   "aws", \
&#x20;   "azure", \
&#x20;   "gcp" \
&#x20; ], \
&#x20; "languages": [ \
&#x20;   "lua", \
&#x20;   "python", \
&#x20;   "bash", \
&#x20;   "yaml", \
&#x20;   "json", \
&#x20;   "terraform", \
&#x20;   "xml", \
&#x20;   "text", \
&#x20;   "dockerfile", \
&#x20;   "csharp", \
&#x20;   "cpp", \
&#x20;   "c", \
&#x20;   "toml", \
&#x20;   "ini", \
&#x20;   "conf", \
&#x20;   "powershell", \
&#x20;   "rust", \
&#x20;   "go", \
&#x20;   "javascript", \
&#x20;   "typescript", \
&#x20;   "javascriptreact", \
&#x20;   "typescriptreact", \
&#x20;   "java", \
&#x20;   "kotlin", \
&#x20;   "swift", \
&#x20;   "php", \
&#x20;   "sql", \
&#x20;   "unknown" \
&#x20; ], \
&#x20; "extension_language_map": { \
&#x20;   ".lua": "lua", \
&#x20;   ".py": "python", \
&#x20;   ".sh": "bash", \
&#x20;   ".bash": "bash", \
&#x20;   ".zsh": "bash", \
&#x20;   ".yaml": "yaml", \
&#x20;   ".yml": "yaml", \
&#x20;   ".json": "json", \
&#x20;   ".tf": "terraform", \
&#x20;   ".tfvars": "terraform", \
&#x20;   ".xml": "xml", \
&#x20;   ".md": "text", \
&#x20;   ".txt": "text", \
&#x20;   ".rst": "text", \
&#x20;   ".dockerfile": "dockerfile", \
&#x20;   "Dockerfile": "dockerfile", \
&#x20;   ".cs": "csharp", \
&#x20;   ".cpp": "cpp", \
&#x20;   ".cc": "cpp", \
&#x20;   ".cxx": "cpp", \
&#x20;   ".hpp": "cpp", \
&#x20;   ".hh": "cpp", \
&#x20;   ".hxx": "cpp", \
&#x20;   ".c": "c", \
&#x20;   ".h": "c", \
&#x20;   ".toml": "toml", \
&#x20;   ".ini": "ini", \
&#x20;   ".conf": "conf", \
&#x20;   ".ps1": "powershell", \
&#x20;   ".rs": "rust", \
&#x20;   ".go": "go", \
&#x20;   ".js": "javascript", \
&#x20;   ".mjs": "javascript", \
&#x20;   ".cjs": "javascript", \
&#x20;   ".ts": "typescript", \
&#x20;   ".jsx": "javascriptreact", \
&#x20;   ".tsx": "typescriptreact", \
&#x20;   ".java": "java", \
&#x20;   ".kt": "kotlin", \
&#x20;   ".kts": "kotlin", \
&#x20;   ".swift": "swift", \
&#x20;   ".php": "php", \
&#x20;   ".sql": "sql" \
&#x20; }, \
&#x20; "unknown_extension_policy": "hard_fail", \
&#x20; "no_extension_policy": { \
&#x20;   "allowed_literals": [ \
&#x20;     "Dockerfile" \
&#x20;   ], \
&#x20;   "default": "hard_fail" \
&#x20; }, \
&#x20; "path_normalization": { \
&#x20;   "absolute_path_required": true, \
&#x20;   "resolve_symlinks": true, \
&#x20;   "normalize_separators_to_forward_slash": true, \
&#x20;   "preserve_case": true, \
&#x20;   "remove_trailing_slash": true, \
&#x20;   "allow_relative_paths": false \
&#x20; }, \
&#x20; "doc_id_rule": { \
&#x20;   "type": "path_based", \
&#x20;   "input": "normalized_absolute_path", \
&#x20;   "stability_on_move": "changes" \
&#x20; }, \
&#x20; "manifest": { \
&#x20;   "filename": "sources_manifest.jsonl", \
&#x20;   "format": "jsonl", \
&#x20;   "entry_granularity": "one_per_file", \
&#x20;   "canonical_field_order": [ \
&#x20;     "schema_id", \
&#x20;     "section", \
&#x20;     "authority_level", \
&#x20;     "language", \
&#x20;     "project", \
&#x20;     "source_path", \
&#x20;     "filename", \
&#x20;     "doc_id", \
&#x20;     "file_hash", \
&#x20;     "file_size_bytes", \
&#x20;     "corpus" \
&#x20;   ], \
&#x20;   "ordering_rule": "sorted_by_normalized_absolute_path", \
&#x20;   "canonical_serialization": { \
&#x20;     "encoding": "utf-8", \
&#x20;     "bom": false, \
&#x20;     "newline": "\\\n", \
&#x20;     "compact_json": true, \
&#x20;     "fixed_key_order": true, \
&#x20;     "nulls_allowed": false, \
&#x20;     "floats_allowed": false \
&#x20;   }, \
&#x20;   "manifest_hash_rule": "blake3(bytes_of_sources_manifest.jsonl)" \
&#x20; }, \
&#x20; "validation": { \
&#x20;   "unknown_metadata_policy": "hard_fail", \
&#x20;   "overrides_allowed": false, \
&#x20;   "warnings_allowed": false, \
&#x20;   "collect_all_errors_then_fail": true, \
&#x20;   "exit_codes": { \
&#x20;     "success": 0, \
&#x20;     "failure": 1 \
&#x20;   }, \
&#x20;   "hard_fail_conditions": [ \
&#x20;     "missing_field", \
&#x20;     "invalid_enum", \
&#x20;     "duplicate_doc_id", \
&#x20;     "invalid_path", \
&#x20;     "unknown_language", \
&#x20;     "structure_violation" \
&#x20;   ] \
&#x20; }, \
&#x20; "audit": { \
&#x20;   "required_before_chunking": true, \
&#x20;   "formats": [ \
&#x20;     "json", \
&#x20;     "text" \
&#x20;   ], \
&#x20;   "required_metrics": [ \
&#x20;     "total_files", \
&#x20;     "valid_files", \
&#x20;     "invalid_files", \
&#x20;     "per_section_counts", \
&#x20;     "authority_distribution", \
&#x20;     "language_distribution" \
&#x20;   ] \
&#x20; }, \
&#x20; "dry_run": { \
&#x20;   "required": true, \
&#x20;   "subset_size_min": 10, \
&#x20;   "subset_size_max": 50, \
&#x20;   "mode": "same_pipeline_subset_input", \
&#x20;   "required_checks": [ \
&#x20;     "metadata_completeness", \
&#x20;     "doc_id_stability", \
&#x20;     "chunk_integrity", \
&#x20;     "count_match" \
&#x20;   ], \
&#x20;   "result_artifact_required": true \
&#x20; }, \
&#x20; "snapshot": { \
&#x20;   "snapshot_type": "control_layer_snapshot_v1", \
&#x20;   "status_lifecycle": [ \
&#x20;     "candidate", \
&#x20;     "active", \
&#x20;     "archived" \
&#x20;   ], \
&#x20;   "snapshot_id_rule": "blake3(manifest_hash + \\":\\" + config_hash)", \
&#x20;   "config_hash_rule": "blake3(bytes_of_canonical_control_layer_config.json)", \
&#x20;   "minimum_metadata_fields": [ \
&#x20;     "snapshot_id", \
&#x20;     "snapshot_type", \
&#x20;     "created_at_utc", \
&#x20;     "manifest_hash", \
&#x20;     "config_hash", \
&#x20;     "status", \
&#x20;     "payload_paths" \
&#x20;   ] \
&#x20; } \
} \
(**deck@ExosSteamDeck chat_intelligence_and_contin**\
&#x20;

## Assistant

The configuration makes the donor's original purpose clear: it was designed as a governed, deterministic control layer for a curated engineering-document corpus. It is more than a file scanner, but its policies are not universally applicable to CICS.

### Configuration assessment

| Area | Decision | CICS interpretation |
|---|---|---|
| Hash algorithm declarations | Adapt | Keep algorithm and version policy explicit; CICS already uses BLAKE3. |
| Section taxonomy | Reject as universal policy | Preserve only as an optional corpus classification. |
| Authority levels | Adapt | Retain as optional metadata where source authority is meaningful. |
| Extension/language mapping | Adapt | Configurable metadata extraction, not a mandatory ingestion gate. |
| Unknown-extension hard failure | Reject as universal policy | Unknown formats must be reportable and handled according to source/parser policy. |
| Absolute-path normalization | Adapt | Runtime locator handling only; never canonical identity. |
| Path-based document IDs | Reject | Explicitly unstable across corpus moves. |
| One record per file | Reject as universal granularity | CICS distinguishes source, document, message, and graph record granularity. |
| Fixed field order and compact JSONL | Adapt | Preserve deterministic serialization under each canonical record/manifest contract. |
| Collect-all-errors validation | Keep/adapt | Useful for complete diagnostics. |
| No overrides or warnings | Reconsider | CICS needs explicit, auditable policy for exceptions rather than silent acceptance or unconditional failure. |
| Audit before chunking | Keep | Fits the CICS stage boundary. |
| Dry-run subset | Adapt | Useful, but the donor's checks must be replaced with CICS-specific integrity and count checks. |
| Snapshot lifecycle | Adapt | Potentially useful, but must align with CICS manifest/build receipts and artifact lifecycle rather than create a parallel snapshot model. |

### R3 disposition so far

The recovered R3 implementation has genuine value, but its components should be treated as donors, not as a subsystem to copy wholesale.

- **Keep/adapt:** deterministic hashing primitives, byte-level manifest hashing, repeatability testing, audit reporting, and configurable metadata classification.
- **Do not duplicate:** CICS provenance identity, JSON Schema validation, or graph validation.
- **Reject:** path-derived document IDs, hardcoded corpus paths, mandatory engineering-corpus taxonomy, and one-file/one-document assumptions.
- **Preserve as evidence:** the original configuration, schema, audit output, and donor source files.

One detail deserves attention: the donor's `dry_run` policy includes `chunk_integrity`. That check belongs to a pipeline-level integration test, not necessarily the corpus-control stage. We should not let a donor configuration dictate CICS stage boundaries.

### Reconcile the canonical source-tree design before promotion

The reconstruction documents already contain a canonical source-tree design. We need to compare it with the R3 promotion sequence and the schema/manifest contract before writing production code.

Run:

```bash
wc -l docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md && rg -n "^#{1,4} " docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

We'll use its actual section headings to inspect the relevant parts without dumping the entire document. No code or configuration has been changed.

## User

361 docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md \
1:**#&#x20;**&#x43;ICS Canonical Source Tree Design \
11:**##&#x20;**&#x44;esign rules \
22:**##&#x20;**&#x50;roposed canonical repository shape \
100:**##&#x20;**&#x4D;odule ownership and donor mapping \
102:**###&#x20;**\`src/cics/config/\` \
121:**###&#x20;**\`src/cics/provenance/\` \
138:**###&#x20;**\`src/cics/artifacts/\` \
160:**###&#x20;**\`src/cics/corpus/\` \
183:**###&#x20;**\`src/cics/embeddings/\` \
201:**###&#x20;**\`src/cics/vector/\` \
216:**###&#x20;**\`src/cics/retrieval/\` \
231:**###&#x20;**\`src/cics/registry/\` \
250:**##&#x20;**&#x52;oot-level schemas \
254:**###&#x20;**&#x52;ecovered/adapted schemas \
259:**###&#x20;**&#x52;equired consolidation schemas \
269:**##&#x20;**&#x43;ross-cutting contracts that must be resolved before promotion \
271:**###&#x20;**&#x31;. Portable identity \
285:**###&#x20;**&#x32;. Configuration ownership \
289:**###&#x20;**&#x33;. Manifest ordering \
293:**###&#x20;**&#x34;. Chunk ↔ embedding binding \
297:**###&#x20;**&#x35;. Vector payload contract \
301:**###&#x20;**&#x36;. Artifact audit/provenance \
305:**###&#x20;**&#x37;. Registry authority \
309:**###&#x20;**&#x38;. Source/runtime separation \
313:**##&#x20;**&#x43;onsolidation order \
330:**##&#x20;**&#x45;xplicit exclusions from canonical source \
348:**##&#x20;**&#x47;ate before creating canonical \`src/\` \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The design document already defines the intended package ownership and explicitly identifies cross-cutting contracts that must be resolved before promotion. That gives us a useful baseline for checking whether R3 belongs in `src/cics/corpus/` or should contribute to existing configuration and provenance modules.

First, inspect the design rules and proposed repository shape:

```bash
sed -n '1,100p' docs/reconstruction/CICS_CANONICAL_SOURCE_TREE_DESIGN.md
```

I want to verify the intended package boundaries before comparing the module-level donor mapping and promotion sequence.
