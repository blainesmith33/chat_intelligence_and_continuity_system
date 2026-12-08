# Explain Data Export (74)

- Conversation ID: `6b0c7cff-5bbc-83e8-a4a2-5df77ee47fb3`
- Exported: 2026-12-08T22:06:16.477Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

The main trade-off is between **implementation simplicity and retrieval quality**. Character-based chunking is easier to make deterministic and test, but token-based chunking aligns more closely with the limits and behavior of embedding models.

## 1. Character-based windows

Proposed: 4,000 characters, 400-character overlap.

**Pros**
- No additional dependencies or tokenizer downloads.
- Deterministic across machines and environments.
- Fast and straightforward to test.
- Exact character offsets map naturally to your `source_spans`.
- Easy to reproduce and audit.
- Chunk policy remains relatively simple.

**Cons**
- Characters are not tokens. 4,000 characters can represent substantially different token counts depending on content.
- Code, URLs, JSON, and non-English text have different token densities.
- A chunk can exceed an embedding model's input limit.
- Character boundaries can split sentences, code blocks, or semantic units.
- A fixed overlap may be too large or too small for different content.

**Best suited for:** an initial reliable chunking implementation where deterministic provenance is the priority.

## 2. Token-based windows

For example, 1,000 tokens with 100-token overlap.

**Pros**
- Aligns chunk size with embedding model input limits.
- More consistent semantic payload size.
- Better control over embedding truncation.
- More predictable retrieval payloads.

**Cons**
- Requires a tokenizer and its version to be managed.
- Tokenization can differ between embedding models.
- More complex offset mapping: token boundaries must map back to character offsets in original message content.
- Additional dependencies and potentially larger installations.
- Changing tokenizer versions can change chunk identities.

**Best suited for:** a mature pipeline where the embedding model and tokenizer are established.

## 3. Hybrid turn windows

This is the approach I recommend retaining regardless of the size metric.

Rather than simply slicing a conversation into consecutive windows:

1. Identify the active conversation branch.
2. Group messages into conversational turns.
3. Keep complete turns together when they fit.
4. Combine adjacent turns into a chunk up to the configured limit.
5. Split oversized turns only when necessary.
6. Include controlled overlap to retain context.

**Pros**
- Preserves question-and-answer relationships.
- Better conversational context for retrieval.
- Avoids arbitrary boundaries between a user's question and the assistant's answer.
- Supports precise message-level provenance.
- Works with either character or token limits.

**Cons**
- More complicated than fixed windows.
- Requires explicit rules for tool messages, consecutive user messages, and assistant continuations.
- Large assistant responses may still need splitting.
- Overlap can create redundant retrieval results.

## 4. Comparison

| Criterion | Character | Token | Hybrid turn structure |
|---|---|---|---|
| Determinism | Excellent | Excellent if tokenizer pinned | Excellent if rules fixed |
| Implementation complexity | Low | Medium-high | Medium-high |
| Embedding limit control | Indirect | Direct | Depends on metric |
| Conversation context | Weak alone | Weak alone | Strong |
| Provenance accuracy | Strong | Strong, more complex offsets | Strong |
| Dependency burden | Minimal | Tokenizer required | Minimal additional burden |

## My recommendation for CICS

<badge color="success">Recommended</badge> **Hybrid turn windows with character-based limits for the first version.**

Use:

- 4,000-character maximum
- 400-character overlap
- Complete-turn preservation where possible
- Message-boundary splitting before intra-message splitting
- End-exclusive Unicode codepoint offsets
- A versioned policy containing every setting that affects chunk output

There is one adjustment I'd make to the earlier proposal: don't blindly overlap 400 characters across every chunk. Prefer overlap at meaningful message or sentence boundaries, with a hard maximum. That avoids carrying half a sentence or an unrelated assistant response into the next chunk.

### Longer-term architecture

Keep the segmentation algorithm independent of its size metric:

```text
Active branch
     ↓
Turn construction
     ↓
Window planner
     ↓
Character or token budget
     ↓
Source span projection
     ↓
Chunk identity
     ↓
Canonical chunk manifest
```

That lets us introduce token-based sizing later without rebuilding active-branch selection, turn construction, provenance, or manifest handling.

**One important consideration:** before embedding begins, we should verify actual chunk token counts against the selected embedding model's context limit. Character-based sizing is not sufficient protection against truncation.

## User

lets go with hybrid

## Assistant

We'll use **hybrid turn-window chunking** for CICS.

The initial v1 policy will be:

- Preserve complete conversational turns whenever they fit.
- Combine adjacent turns until the chunk budget is reached.
- Split oversized turns at message boundaries first, then within messages when necessary.
- Use a 4,000-codepoint maximum and 400-codepoint maximum overlap initially.
- Preserve exact message-level source spans and deterministic chunk identities.
- Keep active-branch selection based on graph ancestry, not message order or filesystem order.

The character limits are initial policy settings, not permanent architectural constraints. Token-based sizing can be introduced later as a versioned policy change.

**Next, let's recover any remaining details of the original hybrid-window design before implementing it.** Run this single command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && grep -n -i -C 8 'hybrid turn windows\|turn window\|token-sized windows\|overlap\|oversized turn' 'extracted_chats/CICS RAG Node chat chunking_69b62acb-5f80-8325-b28f-a01953307b98.md'
```

## User

1355-
1356-The next thing we should do is design the **chat chunking rules**, because chat RAG chunking is **very different from document chunking**. If done wrong, retrieval quality drops dramatically.
1357-
1358-The key decision is whether chunks should be based on:
1359-
1360-1. **conversation turns**
1361-2. **token windows**
1362-3. **topic blocks**
1363:4. **hybrid turn windows**
1364-
1365:The right choice for ChatGPT exports is **hybrid turn windows**.
1366-
1367-I can show you the exact structure in about 2 minutes once the script file exists.
1368-
1369-## User
1370-
1371-[Image attachment]
1372-
1373-## Assistant
--
1450-
1451----
1452-
1453-# What the Chat Chunker Will Do
1454-
1455-The script will:
1456-
1457-1. Read each chat file
1458:2. Split it into **token-sized windows**
1459-3. Preserve **conversation context**
1460-4. Write chunks like:
1461-
1462-```
1463-chat_<conversation_id>_chunk_000001.txt
1464-chat_<conversation_id>_chunk_000002.txt
1465-```
1466-
--
1691-import textwrap
1692-
1693-# ---- CONFIG ----
1694-
1695-SOURCE_DIR = "/home/deck/chat_exports"   # <-- where your chat files live
1696-OUTPUT_DIR = "/mnt/xps_cics/corpora/chats/chunks"
1697-
1698-CHUNK_SIZE = 1200       # characters
1699:CHUNK_OVERLAP = 200
1700-
1701-# ----------------
1702-
1703-
1704:def chunk_text(text, size, overlap):
1705-    start = 0
1706-    chunks = []
1707-
1708-    while start < len(text):
1709-        end = start + size
1710-        chunks.append(text[start:end])
1711:        start += size - overlap
1712-
1713-    return chunks
1714-
1715-
1716-def process_file(file_path):
1717-    with open(file_path, "r", encoding="utf-8") as f:
1718-        text = f.read()
1719-
1720:    chunks = chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
1721-
1722-    base = pathlib.Path(file_path).stem
1723-
1724-    for i, chunk in enumerate(chunks):
1725-        out_name = f"{base}_chunk_{i:06d}.txt"
1726-        out_path = os.path.join(OUTPUT_DIR, out_name)
1727-
1728-        with open(out_path, "w", encoding="utf-8") as out:
--
2386-# Writes chunk files to:
2387-#   /home/deck/mnt/xps_cics/corpora/chats/chunks
2388-#
2389-# Design goals:
2390-# - deterministic output
2391-# - safe re-runs
2392-# - recursive source traversal
2393-# - plain-text input handling
2394:# - overlap between chunks for retrieval continuity
2395-# - stable, traceable filenames
2396-# ============================================================
2397-
2398-SOURCE_ROOT = Path("/home/deck/mnt/xps_cics/imports/raw")
2399-OUTPUT_ROOT = Path("/home/deck/mnt/xps_cics/corpora/chats/chunks")
2400-
2401-FILE_GLOB = "*.txt"
2402-
2403-# Character-based first-pass chunking.
2404-# This is appropriate for your current corpus because the source
2405-# files are already exported plain text conversations.
2406-CHUNK_SIZE = 4000
2407:CHUNK_OVERLAP = 500
2408-
2409-# Optional cleanup behavior.
2410-NORMALIZE_LINE_ENDINGS = True
2411-STRIP_TRAILING_WHITESPACE = True
2412-COLLAPSE_EXCESSIVE_BLANK_LINES = True
2413-
2414-# Safety: avoid writing duplicate output names if two source files
2415-# share the same basename in different folders.
--
2443-def sanitize_stem(file_path: Path) -> str:
2444-    stem = file_path.stem
2445-    stem = re.sub(r"\s+", "_", stem)
2446-    stem = re.sub(r"[^A-Za-z0-9._-]", "_", stem)
2447-    stem = re.sub(r"_+", "_", stem)
2448-    return stem.strip("_") or "untitled"
2449-
2450-
2451:def chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
2452-    if chunk_size <= 0:
2453-        raise ValueError("chunk_size must be > 0")
2454:    if overlap < 0:
2455:        raise ValueError("overlap must be >= 0")
2456:    if overlap >= chunk_size:
2457:        raise ValueError("overlap must be smaller than chunk_size")
2458-
2459-    if not text:
2460-        return []
2461-
2462-    chunks: List[str] = []
2463:    step = chunk_size - overlap
2464-    start = 0
2465-    text_len = len(text)
2466-
2467-    while start < text_len:
2468-        end = min(start + chunk_size, text_len)
2469-        chunk = text[start:end].strip()
2470-        if chunk:
2471-            chunks.append(chunk + "\n")
--
2492-    output_root.mkdir(parents=True, exist_ok=True)
2493-    for old_file in output_root.glob("*.txt"):
2494-        old_file.unlink()
2495-
2496-
2497-def process_file(source_root: Path, output_root: Path, file_path: Path) -> int:
2498-    raw_text = file_path.read_text(encoding="utf-8")
2499-    text = normalize_text(raw_text)
2500:    chunks = chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
2501-
2502-    for idx, chunk in enumerate(chunks):
2503-        out_name = build_chunk_filename(source_root, file_path, idx)
2504-        out_path = output_root / out_name
2505-        out_path.write_text(chunk, encoding="utf-8")
2506-
2507-    return len(chunks)
2508-
--
2517-    if not source_files:
2518-        raise SystemExit(f"No source files found under: {SOURCE_ROOT}")
2519-
2520-    print("=== CICS Chat Corpus Chunker ===")
2521-    print(f"Source root : {SOURCE_ROOT}")
2522-    print(f"Output root : {OUTPUT_ROOT}")
2523-    print(f"Source files: {len(source_files)}")
2524-    print(f"Chunk size  : {CHUNK_SIZE}")
2525:    print(f"Overlap     : {CHUNK_OVERLAP}")
2526-    print()
2527-
2528-    # Full rebuild behavior for determinism.
2529-    print("Clearing existing chunk files...")
2530-    clear_existing_chunks(OUTPUT_ROOT)
2531-
2532-    total_chunks = 0
2533-
--
2576----
2577-
2578-# What this script does
2579-
2580-It will:
2581-
2582-- recursively read all `.txt` files under `imports/raw`
2583-- normalize the text
2584:- chunk deterministically using a fixed size and overlap
2585-- clear old chunk files first for reproducibility
2586-- write all chunks into:
2587-
2588-```bash
2589-/home/deck/mnt/xps_cics/corpora/chats/chunks
2590-```
2591-
2592----
--
2636-## User
2637-
2638-(deck@steamdeck ~)$ python /home/deck/mnt/xps_cics/scripts/chunk_chat_corpus.py
2639-=== CICS Chat Corpus Chunker ===
2640-Source root : /home/deck/mnt/xps_cics/imports/raw
2641-Output root : /home/deck/mnt/xps_cics/corpora/chats/chunks
2642-Source files: 157
2643-Chunk size  : 4000
2644:Overlap     : 500
2645-
2646-Clearing existing chunk files...
2647-[1/157] ALIP-AI_Infrastructure_Provisioning_Platform/ALIP_Project_Index.txt -> 3 chunks
2648-[2/157] ALIP-AI_Lab_Infrastructure_Program/S0a_Project_Index.txt -> 57 chunks
2649-[3/157] ARCHIVE/GSLF-0004_GOV_Grant_Strategy_Lab_Formation.txt -> 52 chunks
2650-[4/157] ARCHIVE/GSLF-0005_GOV_Grant_Strategy_Lab_Formation.txt -> 54 chunks
2651-[5/157] ARCHIVE/GSLF-0006_GOV_Grant_Strategy_Lab_Formation.txt -> 47 chunks
2652-[6/157] ARCHIVE/UMB_GOV_Grant_Strategy_Lab_Formation_Continuity.txt -> 99 chunks
--
3430-
3431-That gets most of the value.
3432-
3433-### Stage 3 — Chunk within each language block
3434-Then chunk each block type separately with type-appropriate sizing.
3435-
3436-Example:
3437-
3438:- prose: larger chunks with overlap
3439:- code: smaller chunks, lower overlap, preserve line structure
3440-
3441-## Practical consequence
3442-
3443-Yes — the current output should be discarded and rebuilt.
3444-
3445-The good news is that the expensive part was not done yet. You have **not** embedded the wrong chunks. So correction is cheap right now.
3446-
3447-## Immediate cleanup command
--
3690-# Writes chunk files to:
3691-#   /home/deck/mnt/xps_cics/corpora/chats/chunks
3692-#
3693-# Design goals:
3694-# - deterministic output
3695-# - safe re-runs
3696-# - recursive source traversal
3697-# - plain-text input handling
3698:# - overlap between chunks for retrieval continuity
3699-# - stable, traceable filenames
3700-# ============================================================
3701-
3702-SOURCE_ROOT = Path("/home/deck/mnt/xps_cics/imports/raw")
3703-OUTPUT_ROOT = Path("/home/deck/mnt/xps_cics/corpora/chats/chunks")
3704-
3705-FILE_GLOB = "*.txt"
3706-
3707-# Character-based first-pass chunking.
3708-# This is appropriate for your current corpus because the source
3709-# files are already exported plain text conversations.
3710-CHUNK_SIZE = 4000
3711:CHUNK_OVERLAP = 500
3712-
3713-# Optional cleanup behavior.
3714-NORMALIZE_LINE_ENDINGS = True
3715-STRIP_TRAILING_WHITESPACE = True
3716-COLLAPSE_EXCESSIVE_BLANK_LINES = True
3717-
3718-# Safety: avoid writing duplicate output names if two source files
3719-# share the same basename in different folders.
--
3747-def sanitize_stem(file_path: Path) -> str:
3748-    stem = file_path.stem
3749-    stem = re.sub(r"\s+", "_", stem)
3750-    stem = re.sub(r"[^A-Za-z0-9._-]", "_", stem)
3751-    stem = re.sub(r"_+", "_", stem)
3752-    return stem.strip("_") or "untitled"
3753-
3754-
3755:def chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
3756-    if chunk_size <= 0:
3757-        raise ValueError("chunk_size must be > 0")
3758:    if overlap < 0:
3759:        raise ValueError("overlap must be >= 0")
3760:    if overlap >= chunk_size:
3761:        raise ValueError("overlap must be smaller than chunk_size")
3762-
3763-    if not text:
3764-        return []
3765-
3766-    chunks: List[str] = []
3767:    step = chunk_size - overlap
3768-    start = 0
3769-    text_len = len(text)
3770-
3771-    while start < text_len:
3772-        end = min(start + chunk_size, text_len)
3773-        chunk = text[start:end].strip()
3774-        if chunk:
3775-            chunks.append(chunk + "\n")
--
3796-    output_root.mkdir(parents=True, exist_ok=True)
3797-    for old_file in output_root.glob("*.txt"):
3798-        old_file.unlink()
3799-
3800-
3801-def process_file(source_root: Path, output_root: Path, file_path: Path) -> int:
3802-    raw_text = file_path.read_text(encoding="utf-8")
3803-    text = normalize_text(raw_text)
3804:    chunks = chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
3805-
3806-    for idx, chunk in enumerate(chunks):
3807-        out_name = build_chunk_filename(source_root, file_path, idx)
3808-        out_path = output_root / out_name
3809-        out_path.write_text(chunk, encoding="utf-8")
3810-
3811-    return len(chunks)
3812-
--
3821-    if not source_files:
3822-        raise SystemExit(f"No source files found under: {SOURCE_ROOT}")
3823-
3824-    print("=== CICS Chat Corpus Chunker ===")
3825-    print(f"Source root : {SOURCE_ROOT}")
3826-    print(f"Output root : {OUTPUT_ROOT}")
3827-    print(f"Source files: {len(source_files)}")
3828-    print(f"Chunk size  : {CHUNK_SIZE}")
3829:    print(f"Overlap     : {CHUNK_OVERLAP}")
3830-    print()
3831-
3832-    # Full rebuild behavior for determinism.
3833-    print("Clearing existing chunk files...")
3834-    clear_existing_chunks(OUTPUT_ROOT)
3835-
3836-    total_chunks = 0
3837-
--
3879-#   /home/deck/mnt/xps_cics/corpora/chats/chunks/<section>/<language>/
3880-#
3881-# Design goals:
3882-# - deterministic output
3883-# - safe re-runs
3884-# - recursive source traversal
3885-# - section-based output
3886-# - language-aware block routing
3887:# - overlap between chunks for retrieval continuity
3888-# - stable, traceable filenames
3889-# ============================================================
3890-
3891-SOURCE_ROOT = Path("/home/deck/mnt/xps_cics/imports/raw")
3892-OUTPUT_ROOT = Path("/home/deck/mnt/xps_cics/corpora/chats/chunks")
3893-
3894-FILE_GLOB = "*.txt"
3895-
3896-ENGLISH_CHUNK_SIZE = 4000
3897:ENGLISH_CHUNK_OVERLAP = 500
3898-
3899-CODE_CHUNK_SIZE = 2500
3900:CODE_CHUNK_OVERLAP = 250
3901-
3902-NORMALIZE_LINE_ENDINGS = True
3903-STRIP_TRAILING_WHITESPACE = True
3904-COLLAPSE_EXCESSIVE_BLANK_LINES = True
3905-
3906-SHORT_HASH_LEN = 10
3907-
3908-SECTION_MAP = {
--
3963-
3964-    top = rel_parts[0]
3965-    if top not in SECTION_MAP:
3966-        raise RuntimeError(f"Unmapped source section: {top}")
3967-
3968-    return SECTION_MAP[top]
3969-
3970-
3971:def chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
3972-    if chunk_size <= 0:
3973-        raise ValueError("chunk_size must be > 0")
3974:    if overlap < 0:
3975:        raise ValueError("overlap must be >= 0")
3976:    if overlap >= chunk_size:
3977:        raise ValueError("overlap must be smaller than chunk_size")
3978-
3979-    if not text.strip():
3980-        return []
3981-
3982-    chunks: List[str] = []
3983:    step = chunk_size - overlap
3984-    start = 0
3985-    text_len = len(text)
3986-
3987-    while start < text_len:
3988-        end = min(start + chunk_size, text_len)
3989-        chunk = text[start:end].strip()
3990-        if chunk:
3991-            chunks.append(chunk + "\n")
--
4129-def clear_existing_chunks(output_root: Path) -> None:
4130-    output_root.mkdir(parents=True, exist_ok=True)
4131-    for old_file in output_root.rglob("*.txt"):
4132-        old_file.unlink()
4133-
4134-
4135-def chunk_for_language(language: str, text: str) -> List[str]:
4136-    if language == "english":
4137:        return chunk_text(text, ENGLISH_CHUNK_SIZE, ENGLISH_CHUNK_OVERLAP)
4138:    return chunk_text(text, CODE_CHUNK_SIZE, CODE_CHUNK_OVERLAP)
4139-
4140-
4141-def process_file(source_root: Path, output_root: Path, file_path: Path) -> int:
4142-    raw_text = file_path.read_text(encoding="utf-8")
4143-    text = normalize_text(raw_text)
4144-
4145-    if not text.strip():
4146-        return 0
--
4184-    if not source_files:
4185-        raise SystemExit(f"No source files found under: {SOURCE_ROOT}")
4186-
4187-    print("=== CICS Chat Corpus Chunker ===")
4188-    print(f"Source root          : {SOURCE_ROOT}")
4189-    print(f"Output root          : {OUTPUT_ROOT}")
4190-    print(f"Source files         : {len(source_files)}")
4191-    print(f"English chunk size   : {ENGLISH_CHUNK_SIZE}")
4192:    print(f"English overlap      : {ENGLISH_CHUNK_OVERLAP}")
4193-    print(f"Code chunk size      : {CODE_CHUNK_SIZE}")
4194:    print(f"Code overlap         : {CODE_CHUNK_OVERLAP}")
4195-    print()
4196-
4197-    print("Clearing existing chunk files recursively...")
4198-    clear_existing_chunks(OUTPUT_ROOT)
4199-
4200-    total_chunks = 0
4201-
4202-    for index, file_path in enumerate(source_files, start=1):
--
4239-
4240-bash  config  english  json  other  python
4241-(deck@steamdeck ~)$ python /home/deck/mnt/xps_cics/scripts/chunk_chat_corpus.py
4242-=== CICS Chat Corpus Chunker ===
4243-Source root          : /home/deck/mnt/xps_cics/imports/raw
4244-Output root          : /home/deck/mnt/xps_cics/corpora/chats/chunks
4245-Source files         : 156
4246-English chunk size   : 4000
4247:English overlap      : 500
4248-Code chunk size      : 2500
4249:Code overlap         : 250
4250-
4251-Clearing existing chunk files recursively...
4252-[1/156] ALIP-AI_Infrastructure_Provisioning_Platform/ALIP_Project_Index.txt -> 4 chunks
4253-[2/156] ALIP-AI_Lab_Infrastructure_Program/S0a_Project_Index.txt -> 88 chunks
4254-[3/156] ARCHIVE/GSLF-0004_GOV_Grant_Strategy_Lab_Formation.txt -> 80 chunks
4255-[4/156] ARCHIVE/GSLF-0005_GOV_Grant_Strategy_Lab_Formation.txt -> 84 chunks
4256-[5/156] ARCHIVE/GSLF-0006_GOV_Grant_Strategy_Lab_Formation.txt -> 73 chunks
4257-[6/156] ARCHIVE/UMB_GOV_Grant_Strategy_Lab_Formation_Continuity.txt -> 154 chunks
--
4415-
4416-Good. The chunking stage is **correct and complete**.
4417-
4418-Key results:
4419-
4420-- Source files processed: **156**
4421-- Total chunks produced: **11,659**
4422-- Chunk strategy:
4423:  - English text → **4000 / 500 overlap**
4424:  - Code sections → **2500 / 250 overlap**
4425-- Output structure already matches the **section → language** hierarchy you created.
4426-
4427-This is the correct architecture for the chat corpus.
4428-
4429----
4430-
4431-# Next Step (single action)
4432-
--
7429-
7430----
7431-
7432-## 1. Your corpus size in real terms
7433-
7434-Your chunk parameters were roughly:
7435-
7436-- English chunks: **~4000 characters**
7437:- Overlap: **500 characters**
7438-
7439-A rough approximation:
7440-
7441-```
7442-11,659 chunks × ~3,500 effective characters
7443-≈ 40 million characters
7444-```
7445-
--
7471-- **Deterministic AI Infrastructure**
7472-- **CICS**
7473-- **Governance frameworks**
7474-
7475-These chats are often **tens of thousands of words each**.
7476-
7477----
7478-
7479:### Overlap chunking
7480-
7481:Your pipeline uses overlap:
7482-
7483-```
7484-chunk_size = 4000
7485:overlap = 500
7486-```
7487-
7488-That means each chunk shares context with the previous chunk.
7489-
7490-This increases total chunks by about **15–20%**, but improves retrieval quality.
7491-
7492----
7493-
--
8315-- duplicated decisions across chats
8316-- content that appears misplaced
8317-
8318-So it can absolutely surface:
8319-
8320-> “These passages belong under Subsystem 3.”
8321-> “These decisions should be transferred to Governance.”
8322-> “These implementation notes belong in Execution, not Architecture.”
8323:> “These three chats contain overlapping authority and should be consolidated.”
8324-
8325-That is very feasible.
8326-
8327-## Why this reduces drift
8328-
8329-Project drift happens because information ends up:
8330-
8331-- scattered across chats

## Assistant

The recovered material confirms two things:

- The original design explicitly selected **hybrid turn windows**.
- The later working prototype used **4,000-character chunks with 500-character overlap**.

It does not contain the promised detailed hybrid-window algorithm. We should therefore treat the original selection as architectural guidance, not pretend the missing implementation rules were documented.

For CICS, I'll retain the hybrid design we agreed on: complete turns where possible, adjacent-turn grouping, and controlled splitting of oversized turns. We'll use **4,000 codepoints maximum and 400 codepoints maximum overlap** as the initial v1 policy. The older 500-character overlap is useful historical evidence, but not a binding requirement.

Next I want to inspect the existing configuration loader and specialized identity contract before changing files. Run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== CONFIG LOADER ===' && sed -n '1,260p' src/cics/config/loader.py && printf '%s\n' '=== IDENTITY CONTRACT: CHUNK / SPECIALIZED MANIFEST ===' && grep -n -i -A35 -B12 'chunk identity\|chunk manifest identity\|specialized.*identity\|chunking-policy identity' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

We'll use that to make the policy explicit and ensure the chunk manifest identity follows the contract rather than borrowing intake-manifest rules.

## User

\=== CONFIG LOADER === \
from \_\_future\_\_ import annotations \
&#x20;\
import os \
import tomllib \
from pathlib import Path \
from typing import Any, Mapping \
&#x20;\
from .models import ( \
&#x20;   ArtifactsConfig, \
&#x20;   ChunkingConfig, \
&#x20;   CICSConfig, \
&#x20;   CorpusConfig, \
&#x20;   EmbeddingsConfig, \
&#x20;   PathsConfig, \
&#x20;   RegistryConfig, \
&#x20;   RuntimeConfig, \
&#x20;   VectorStoreConfig, \
) \
&#x20;\
&#x20;\
class ConfigError(ValueError): \
&#x20;   """Raised when deployment configuration violates the canonical contract.""" \
&#x20;\
&#x20;\
\_TOP_LEVEL_KEYS = { \
&#x20;   "paths", \
&#x20;   "artifacts", \
&#x20;   "corpus", \
&#x20;   "chunking", \
&#x20;   "embeddings", \
&#x20;   "vector_store", \
&#x20;   "registry", \
&#x20;   "runtime", \
} \
&#x20;\
\_SECTION_KEYS = { \
&#x20;   "paths": {"data_root", "runtime_root"}, \
&#x20;   "artifacts": {"staging_root", "committed_root"}, \
&#x20;   "corpus": {"manifests_root"}, \
&#x20;   "chunking": {"chunker_id", "chunker_version"}, \
&#x20;   "embeddings": { \
&#x20;       "model_id", \
&#x20;       "model_revision", \
&#x20;       "vector_dimension", \
&#x20;       "vector_dtype", \
&#x20;       "device", \
&#x20;       "normalize", \
&#x20;   }, \
&#x20;   "vector_store": { \
&#x20;       "provider", \
&#x20;       "host", \
&#x20;       "port", \
&#x20;       "collection_logical_name", \
&#x20;       "distance_metric", \
&#x20;   }, \
&#x20;   "registry": {"policy_path"}, \
&#x20;   "runtime": {"checkpoint_root", "log_root"}, \
} \
&#x20;\
&#x20;\
def \_reject_unknown_keys(data: Mapping[str, Any], allowed: set[str], where: str) -> None: \
&#x20;   unknown = sorted(set(data) - allowed) \
&#x20;   if unknown: \
&#x20;       raise ConfigError(f"Unknown configuration keys in {where}: {unknown}") \
&#x20;\
&#x20;\
def \_require_section(data: Mapping[str, Any], section: str) -> Mapping[str, Any]\: \
&#x20;   value = data.get(section) \
&#x20;   if not isinstance(value, Mapping): \
&#x20;       raise ConfigError(f"Missing or invalid [{section}] configuration section") \
&#x20;   \_reject_unknown_keys(value, \_SECTION_KEYS[section], f"[{section}]") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_str(section: Mapping[str, Any], key: str, where: str) -> str: \
&#x20;   value = section.get(key) \
&#x20;   if not isinstance(value, str) or not value.strip(): \
&#x20;       raise ConfigError(f"{where}.{key} must be a non-empty string") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_optional_str(section: Mapping[str, Any], key: str, where: str) -> str | None: \
&#x20;   value = section.get(key) \
&#x20;   if value is None: \
&#x20;       return None \
&#x20;   if not isinstance(value, str) or not value.strip(): \
&#x20;       raise ConfigError(f"{where}.{key} must be null/omitted or a non-empty string") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_int(section: Mapping[str, Any], key: str, where: str, \*, minimum: int = 0) -> int: \
&#x20;   value = section.get(key) \
&#x20;   if isinstance(value, bool) or not isinstance(value, int) or value < minimum: \
&#x20;       raise ConfigError(f"{where}.{key} must be an integer >= {minimum}") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_require_bool(section: Mapping[str, Any], key: str, where: str) -> bool: \
&#x20;   value = section.get(key) \
&#x20;   if not isinstance(value, bool): \
&#x20;       raise ConfigError(f"{where}.{key} must be a boolean") \
&#x20;   return value \
&#x20;\
&#x20;\
def \_resolve_path(raw: str, base_dir: Path) -> Path: \
&#x20;   path = Path(raw).expanduser() \
&#x20;   if not path.is_absolute(): \
&#x20;       path = base_dir / path \
&#x20;   return path.resolve() \
&#x20;\
&#x20;\
def \_path(section: Mapping[str, Any], key: str, where: str, base_dir: Path) -> Path: \
&#x20;   return \_resolve_path(\_require_str(section, key, where), base_dir) \
&#x20;\
&#x20;\
def load_config(path: str | Path | None = None) -> CICSConfig: \
&#x20;   """Load strict TOML deployment configuration. \
&#x20;\
&#x20;   If \*path\* is omitted, \`\`CICS_CONFIG\`\` selects the deployment file. There is \
&#x20;   intentionally no fallback to a historical \`\`\~/cics\`\` or machine-specific \
&#x20;   directory. \
&#x20;   """ \
&#x20;\
&#x20;   selected = Path(path).expanduser() if path is not None else None \
&#x20;   if selected is None: \
&#x20;       env_value = os.environ.get("CICS_CONFIG") \
&#x20;       if not env_value: \
&#x20;           raise ConfigError("No configuration path supplied and CICS_CONFIG is unset") \
&#x20;       selected = Path(env_value).expanduser() \
&#x20;\
&#x20;   selected = selected.resolve() \
&#x20;   if not selected.is_file(): \
&#x20;       raise ConfigError(f"Configuration file not found: {selected}") \
&#x20;\
&#x20;   try: \
&#x20;       with selected.open("rb") as handle: \
&#x20;           raw = tomllib.load(handle) \
&#x20;   except tomllib.TOMLDecodeError as exc: \
&#x20;       raise ConfigError(f"Invalid TOML in {selected}: {exc}") from exc \
&#x20;\
&#x20;   if not isinstance(raw, Mapping): \
&#x20;       raise ConfigError("Configuration root must be a TOML table") \
&#x20;\
&#x20;   \_reject_unknown_keys(raw, \_TOP_LEVEL_KEYS, "root") \
&#x20;   missing_sections = sorted(\_TOP_LEVEL_KEYS - set(raw)) \
&#x20;   if missing_sections: \
&#x20;       raise ConfigError(f"Missing required configuration sections: {missing_sections}") \
&#x20;\
&#x20;   base_dir = selected.parent \
&#x20;\
&#x20;   paths = \_require_section(raw, "paths") \
&#x20;   artifacts = \_require_section(raw, "artifacts") \
&#x20;   corpus = \_require_section(raw, "corpus") \
&#x20;   chunking = \_require_section(raw, "chunking") \
&#x20;   embeddings = \_require_section(raw, "embeddings") \
&#x20;   vector_store = \_require_section(raw, "vector_store") \
&#x20;   registry = \_require_section(raw, "registry") \
&#x20;   runtime = \_require_section(raw, "runtime") \
&#x20;\
&#x20;   return CICSConfig( \
&#x20;       paths=PathsConfig( \
&#x20;           data_root=\_path(paths, "data_root", "paths", base_dir), \
&#x20;           runtime_root=\_path(paths, "runtime_root", "paths", base_dir), \
&#x20;       ), \
&#x20;       artifacts=ArtifactsConfig( \
&#x20;           staging_root=\_path(artifacts, "staging_root", "artifacts", base_dir), \
&#x20;           committed_root=\_path(artifacts, "committed_root", "artifacts", base_dir), \
&#x20;       ), \
&#x20;       corpus=CorpusConfig( \
&#x20;           manifests_root=\_path(corpus, "manifests_root", "corpus", base_dir), \
&#x20;       ), \
&#x20;       chunking=ChunkingConfig( \
&#x20;           chunker_id=\_require_str(chunking, "chunker_id", "chunking"), \
&#x20;           chunker_version=\_require_str(chunking, "chunker_version", "chunking"), \
&#x20;       ), \
&#x20;       embeddings=EmbeddingsConfig( \
&#x20;           model_id=\_require_str(embeddings, "model_id", "embeddings"), \
&#x20;           model_revision=\_optional_str(embeddings, "model_revision", "embeddings"), \
&#x20;           vector_dimension=\_require_int(embeddings, "vector_dimension", "embeddings", minimum=1), \
&#x20;           vector_dtype=\_require_str(embeddings, "vector_dtype", "embeddings"), \
&#x20;           device=\_require_str(embeddings, "device", "embeddings"), \
&#x20;           normalize=\_require_bool(embeddings, "normalize", "embeddings"), \
&#x20;       ), \
&#x20;       vector_store=VectorStoreConfig( \
&#x20;           provider=\_require_str(vector_store, "provider", "vector_store"), \
&#x20;           host=\_require_str(vector_store, "host", "vector_store"), \
&#x20;           port=\_require_int(vector_store, "port", "vector_store", minimum=1), \
&#x20;           collection_logical_name=\_require_str( \
&#x20;               vector_store, "collection_logical_name", "vector_store" \
&#x20;           ), \
&#x20;           distance_metric=\_require_str(vector_store, "distance_metric", "vector_store"), \
&#x20;       ), \
&#x20;       registry=RegistryConfig( \
&#x20;           policy_path=\_path(registry, "policy_path", "registry", base_dir), \
&#x20;       ), \
&#x20;       runtime=RuntimeConfig( \
&#x20;           checkpoint_root=\_path(runtime, "checkpoint_root", "runtime", base_dir), \
&#x20;           log_root=\_path(runtime, "log_root", "runtime", base_dir), \
&#x20;       ), \
&#x20;   ) \
\=== IDENTITY CONTRACT: CHUNK / SPECIALIZED MANIFEST === \
175- \
176-### D. Content integrity \
177- \
178-Message content hash is separate from message identity so metadata/content integrity can be checked without confusing edits or parser changes with objec\
t identity. \
179- \
180-### E. Relationship preservation \
181- \
182-Graph topology is represented by a conversation-graph envelope, graph-node records, and explicit graph-edge records. Message records remain independent \
normalized source units. \
183- \
184-Graph-node parent/child projections and explicit graph edges must not be inferred from message parent relationships, and message relationships must not \
be substituted for source graph topology. Unresolved native edge endpoints remain preserved as unresolved relationships rather than being discarded. \
185- \
186- \
187:## 7. **Chunk identity** \
188- \
189-A chunk is a derived processing object and its identity must bind both content and provenance. \
190- \
191-Canonical \`chunk_id\` must be derived from all of the following: \
192- \
193-- parent \`document_id\`; \
194-- ordered source-unit/message span references used to construct the chunk; \
195-- exact canonical chunk content hash; \
196-- chunking algorithm/version; \
197-- canonical chunking-policy hash. \
198- \
199-Conceptually: \
200- \
201-\`\`\`text \
202-chunk_id = BLAKE3( \
203-    document_id \
204-    + ordered_source_spans \
205-    + content_hash \
206-    + chunker_version \
207-    + chunk_policy_hash \
208-) \
209-\`\`\` \
210- \
211-Consequences: \
212- \
213-- moving chunk files does not change identity; \
214-- filesystem enumeration order does not change identity; \
215-- changing segmentation policy intentionally creates new chunk identities; \
216-- identical text copied from two different source locations does not silently collapse into one provenance object; \
217:- vector-store point IDs and embedding row numbers are not **chunk identity**. \
218- \
219-The canonical chunk manifest, not a directory scan, defines processing order. \
220- \
221-## 8. Embedding build identity \
222- \
223-Individual vectors are addressed by canonical \`chunk_id\`; they do not need a second logical identifier merely because they occupy an array row. \
224- \
225-An \*\*embedding build/manifest\*\* does require a durable ID. \
226- \
227-Canonical \`embedding_build_id\` is derived from: \
228- \
229-- canonical chunk-manifest hash/ID; \
230-- embedding model identity; \
231-- model revision when available; \
232-- vector dimension; \
233-- canonical embedding-policy hash; \
234-- implementation/contract version where it affects output semantics. \
235- \
236-Runtime choices that do not affect semantic output, such as a temporary checkpoint path or log path, must not enter the build identity. \
237- \
238-Each embedding-manifest row must explicitly contain its \`chunk_id\` and embedding row index. The row index is an operational locator only. \
239- \
240- \
241-## 9. Vector payload identity \
242- \
243-Qdrant or another vector store may use implementation-specific point IDs, but canonical identity resides in the payload. \
244- \
245-Every canonical vector payload must include at minimum: \
246- \
247-- \`chunk_id\`; \
248-- \`document_id\`; \
249-- chunk-manifest/build reference; \
250-- embedding-build reference; \
251-- source/provenance reference sufficient for retrieval reconstruction; \
252-- text or an immutable text/content reference according to the final payload schema. \
\-- \
313- \
314-### A. Deployment configuration \
315- \
316-Describes where and how this installation runs: \
317- \
318-- filesystem/runtime roots; \
319-- Qdrant host/port/collection; \
320-- runtime/checkpoint/log directories; \
321-- model cache/device preferences; \
322-- machine-specific external source locations; \
323-- service endpoints. \
324- \
325:Deployment configuration may differ between machines without changing logical corpus/document/**chunk identity**. \
326- \
327-### B. Processing policy \
328- \
329-Describes choices that materially affect generated data: \
330- \
331-- source/parser format versions; \
332-- chunk sizes/overlap/segmentation rules; \
333-- supported corpus taxonomy and authority policy; \
334-- embedding model/revision and normalization settings; \
335-- vector dimension and distance metric where required for compatibility; \
336-- canonical serialization/version rules; \
337-- schema versions; \
338-- registry policy versions. \
339- \
340-Processing policy is hashable and versioned. Policy values that affect generated output must participate in the appropriate build/derived-object identit\
y. \
341- \
342-## 14. Canonical configuration file \
343- \
344-The repository should contain only safe example configuration, initially represented by: \
345- \
346-\`\`\`text \
347-config/examples/cics.example.toml \
348-\`\`\` \
349- \
350-A real deployment may use an external TOML configuration file outside Git. \
351- \
352-The example file is documentation and a validated configuration example, not machine authority. \
353- \
354-Suggested top-level sections: \
355- \
356-\`\`\`toml \
357-[paths] \
358- \
359-[artifacts] \
360- \
\-- \
477-- exact embedding-manifest file format; \
478-- Qdrant collection migration procedure; \
479-- artifact audit-event schema; \
480-- registry authority-file format. \
481- \
482-Those decisions belong to the next schema/manifest consolidation gate. \
483- \
484-## 22. Acceptance gate \
485- \
486-Portable identity and configuration are considered consolidated when subsequent canonical schemas and component promotions obey all of the following: \
487- \
488-- no durable ID is based solely on an absolute machine path; \
489:- source/document/**chunk identity** survives path moves; \
490-- content hashes are distinct from logical identity where lifecycle semantics require it; \
491-- manifests explicitly carry IDs rather than requiring filename inference; \
492-- embedding rows explicitly bind to \`chunk_id\`; \
493-- vector retrieval resolves by payload identity rather than filesystem order; \
494-- artifact identity survives state/path transitions; \
495-- entity identity survives alias/display-name changes; \
496-- machine paths/services are configuration, not source constants; \
497-- processing-policy hashes exclude machine-local placement values; \
498-- secrets and mutable runtime state remain outside canonical Git source. \
499- \
500-With this document committed, the next consolidation step is the \*\*schema and manifest contract\*\*. Canonical \`src/\` remains gated until those cross-modu\
le schemas are resolved.\
&#x20;\
&#x20;

## Assistant

The identity contract confirms that chunk IDs must bind document identity, ordered message spans, exact content hash, chunker algorithm/version, and policy hash. The existing `chunk_id()` helper already implements those inputs, including `chunker_id`, so we can preserve it.

The configuration loader is strict. I'll add explicit hybrid-window settings to `ChunkingConfig` and its policy projection rather than hiding the limits inside the implementation. That ensures changing the limits changes chunk identity.

One contract detail is still unresolved: the specialized chunk-manifest ID derivation. The intake `manifest_id()` must not be reused until we verify the chunk-manifest rules.

Run this single inspection command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== CHUNK MANIFEST CONTRACT ===' && grep -n -i -A45 -B12 'chunks_manifest\|chunk manifest\|source_manifest_hash\|chunk_policy_hash' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md && printf '%s\n' '=== IDENTITY IMPLEMENTATIONS ===' && grep -n -A100 '^def manifest_id\|^def chunk_id' src/cics/provenance/identity.py && printf '%s\n' '=== CONFIG TEST REFERENCES ===' && grep -R -n 'chunker_id\|chunker_version\|ChunkingConfig' tests config/examples/cics.example.toml
```

This will establish the manifest contract and show exactly which configuration tests and fixtures need updating before implementation.

## User

=== CHUNK MANIFEST CONTRACT ===
7-This document resolves the cross-module record and manifest contracts required before recovered donor code may be promoted into canonical `src/`.
8-
9-It does **not** implement ingestion, chunking, embeddings, Qdrant, retrieval, artifact services, or registry construction. It defines the records those implementations must consume and produce.
10-
11-## 1. Contract objectives
12-
13-The schema/manifest layer must eliminate the historical failure modes found across R1/R2/R3:
14-
15-- source identity inferred from filesystem paths;
16-- document identity changing when a corpus moves;
17-- independently sorted directory scans defining downstream row correspondence;
18-- chunk identity encoded only in filenames;
19:- embedding matrices with no durable row-to-chunk manifest;
20-- vector loader/query disagreement over `chunk_id` type and meaning;
21-- artifact state stored only in mutable sidecars without an append-only event model;
22-- entity IDs regenerated from display names;
23-- corpus taxonomies embedded directly in validation code;
24-- generated runtime state being mistaken for authoritative source records.
25-
26-The canonical rule is:
27-
28-> **Every cross-subsystem handoff is an explicit versioned record or manifest. No downstream component is allowed to reconstruct identity from path order, filenames, array position, or mutable display names.**
29-
30-## 2. Schema family
31-
32-Canonical CICS requires the following schema family before source promotion:
33-
34-```text
35-schemas/
36-├── source_record_v1.json
37-├── document_record_v1.json
38-├── message_record_v1.json
39-├── conversation_graph_record_v1.json
40-├── graph_node_record_v1.json
41-├── graph_edge_record_v1.json
42-├── chunk_record_v1.json
43-├── embedding_manifest_record_v1.json
44-├── vector_payload_v1.json
45-├── artifact_metadata_v1.json
46-├── artifact_event_v1.json
47-└── entity_v1.json
48-```
49-
50-The source-tree design previously used broader placeholder names such as `corpus_metadata_v1.json`. This contract refines that placeholder into distinct source/document/message records because one schema cannot safely represent all three identity layers.
51-
52-Schema files already present during reconstruction are provisional until their field definitions and validators conform to this contract. The contract, not the mere existence of a JSON file, is the schema authority.
53-
54-## 3. Schema conventions
55-
56-All canonical record schemas must follow these rules:
57-
58-- explicit `schema_id` field;
59-- explicit `schema_version` integer;
60-- `additionalProperties: false` unless a future schema explicitly documents an extension object;
61-- IDs serialized as opaque strings using the namespace prefixes defined by the identity contract (`src_`, `doc_`, `msg_`, `node_`, `edge_`, `chk_`, `emb_`, `art_`, `ent_`);
62-- content hashes serialized separately from logical IDs;
63-- no required machine-specific absolute path field;
64-- timestamps, where present, use UTC RFC 3339 / ISO-8601 form;
--
89-
90-A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.
91-
92-## 5. Manifest ordering rule
93-
94-Filesystem path sorting is rejected as canonical ordering.
95-
96-For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:
97-
98-- source manifest: `source_id`;
99-- document manifest: `document_id`;
100-- message manifest: `(document_id, source_order, message_id)`;
101:- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
102-- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
103-- entity registry: `entity_id`.
104-
105-`source_order`, `chunk_ordinal`, and `row_index` are operational sequence fields. They never replace canonical identity.
106-
107-## 6. `source_record_v1`
108-
109-A source record represents one immutable registered input object.
110-
111-### Required fields
112-
113-```text
114-schema_id
115-schema_version
116-source_id
117-source_format
118-content_hash
119-byte_length
120-```
121-
122-### Optional fields
123-
124-```text
125-media_type
126-observed_name
127-created_at_source
128-registration_notes
129-```
130-
131-### Semantics
132-
133-- `source_id` follows the content-addressed source rule in the identity contract.
134-- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
135-- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
136-- `observed_name` may record the filename presented at registration but is not identity or location authority.
137-- `byte_length` is the exact registered byte count.
138-
139-### Explicit exclusions
140-
141-The canonical source record does not require:
142-
143-- absolute path;
144-- machine name;
145-- mount point;
146-- import working directory;
--
408-
409-```text
410-schema_id
411-schema_version
412-chunk_id
413-document_id
414-chunk_ordinal
415-source_spans
416-content
417-content_hash
418-chunker_id
419-chunker_version
420:chunk_policy_hash
421-```
422-
423-### Optional fields
424-
425-```text
426-source_id
427-language
428-section
429-entity_refs
430-token_count
431-character_count
432-metadata
433-```
434-
435-### `source_spans`
436-
437-`source_spans` is an ordered, non-empty array. Each span contains:
438-
439-```text
440-message_id
441-start_offset
442-end_offset
443-```
444-
445-For non-message source formats, a future schema version may permit a typed document/source-unit span object. The v1 chat path uses message IDs.
446-
447-Offsets are defined against the canonical normalized message `content`, not raw file byte offsets.
448-
449-### Semantics
450-
451-- `chunk_id` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash.
452-- `chunk_ordinal` is a deterministic position inside one document build and is not identity.
453-- `content` is canonical retrieval/embedding text for the chunk.
454-- `section`, `language`, and `entity_refs` are descriptive/classification metadata and may not replace source provenance.
455-
456-### Historical correction
457-
458-The recovered R2 filename format:
459-
460-```text
461-<stem>__<sourceid>__<language>_chunk_<index>.txt
462-```
463-
464-is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative.
465-
466:## 11. Chunk manifest
467-
468-Canonical chunk output is represented by:
469-
470-```text
471:chunks_manifest.jsonl
472:chunks_manifest.meta.json
473-```
474-
475-The metadata record requires:
476-
477-```text
478-manifest_id
479-manifest_hash
480-record_count
481-record_schema_id
482:source_manifest_hash
483-document_manifest_hash
484-message_manifest_hash
485-chunker_id
486-chunker_version
487:chunk_policy_hash
488-created_at_utc
489-```
490-
491-`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.
492-
493-A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.
494-
495-## 12. `embedding_manifest_record_v1`
496-
497-The embedding manifest binds array rows to canonical chunk identity.
498-
499-### Required fields
500-
501-```text
502-schema_id
503-schema_version
504-embedding_build_id
505-row_index
506-chunk_id
507-vector_dimension
508-vector_dtype
509-model_id
510-embedding_policy_hash
511-```
512-
513-### Optional fields
514-
515-```text
516-model_revision
517-vector_content_hash
518-metadata
519-```
520-
521-### Semantics
522-
523-- `row_index` is zero-based and unique within one embedding build.
524-- `chunk_id` is the canonical identity of the exact chunk represented by that row.
525-- `vector_dimension` and `vector_dtype` must agree with the physical matrix.
526-- `model_id` is the canonical model identifier; `model_revision` is required when the model provider exposes a revision necessary for reproducibility.
527-- `vector_content_hash`, if enabled, hashes the canonical byte representation of that row and provides stronger matrix integrity checking.
528-
529-## 13. Embedding manifest metadata
530-
531-Embedding generation produces:
532-
--
552-implementation_id
553-implementation_version
554-completed
555-created_at_utc
556-```
557-
558-`completed` is only true after:
559-
560-- every manifest row exists;
561-- every row index from `0..record_count-1` appears exactly once;
562-- physical matrix row count matches `record_count`;
563-- physical matrix dimension/dtype match metadata;
564:- every `chunk_id` exists in the referenced chunk manifest;
565-- no duplicate `chunk_id` exists unless a future policy explicitly allows multiple vectors per chunk.
566-
567-A correctly shaped `.npy` file alone is never proof of completion.
568-
569-Runtime checkpoint files are not part of this canonical manifest family.
570-
571-## 14. `vector_payload_v1`
572-
573-The vector payload is the contract shared by loader and retrieval.
574-
575-### Required fields
576-
577-```text
578-schema_id
579-schema_version
580-chunk_id
581-document_id
582-chunk_manifest_id
583-embedding_build_id
584-content_hash
585-```
586-
587-### Required retrieval material
588-
589-At least one of the following must be present according to deployment policy:
590-
591-```text
592-text
593-content_ref
594-```
595-
596-### Optional fields
597-
598-```text
599-source_id
600-message_ids
601-section
602-language
603-entity_refs
604-chunk_ordinal
605-metadata
606-```
607-
608-### Semantics
609-
--
837-A chunk/source/document schema may contain values such as `section` or `language`, but validation against a particular allowed vocabulary belongs to the selected corpus policy version unless the vocabulary is truly universal.
838-
839-This prevents the 28-section engineering taxonomy from becoming a permanent hard-coded requirement for chat corpora or future source types.
840-
841-## 22. Content location and runtime locator records
842-
843-Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live.
844-
845-CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, for example:
846-
847-```text
848-source_id -> /mounted/archive/file.json
849:chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl
850-embedding_build_id -> /runtime/builds/.../embeddings.npy
851-artifact_id -> configured staging/committed path
852-```
853-
854-Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity.
855-
856-## 23. Manifest dependency graph
857-
858-The canonical intake and retrieval path is:
859-
860-```text
861-registered source bytes
862-       |
863-       v
864-sources_manifest
865-       |
866-       v
867-documents_manifest
868-       |
869-       +------------------------------+
870-       |                              |
871-       v                              v
872-messages_manifest           conversation_graphs_manifest
873-       |                              |
874-       |                              v
875-       |                       graph_nodes_manifest
876-       |                              |
877-       |                              v
878-       |                       graph_edges_manifest
879-       |                              |
880-       +---------------+--------------+
881-                       |
882-                       v
883:                chunks_manifest
884-                       |
885-                       v
886-          embeddings_manifest + embeddings.npy
887-                       |
888-                       v
889-          vector build receipt / vector payloads
890-                       |
891-                       v
892-          retrieval results by canonical chunk_id
893-```
894-
895-Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force generic RAG chunking to interpret every relationship.
896-
897-Dependency rules:
898-
899-- The source manifest is the registration boundary.
900-- The document manifest references the source manifest.
901-- The message manifest references the document manifest.
902-- The conversation-graph manifest references the document manifest.
903-- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest.
904-- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguous endpoints retain native identifiers and resolution evidence.
905:- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory for source formats without graph topology.
906:- The embedding manifest references the chunk manifest.
907-- Vector build receipts and payloads reference their corresponding embedding and chunk builds.
908-
909-Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream manifest.
910-
911-## 24. Rebuild semantics
912-
913-A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged.
914-
915-A rebuild is expected to produce a different manifest/build identity when any of the following changes materially:
916-
917-- registered source bytes;
918-- parser/canonicalization version;
919-- normalized source-unit structure;
920-- chunking algorithm/version or policy;
921-- embedding model/revision or semantic embedding policy;
922-- schema version where canonical record meaning changes;
923-- registry policy/evidence set.
924-
925-Machine path moves, Qdrant host changes, checkpoint location changes, log location changes, and other deployment-only changes must not create new logical source/document/chunk IDs.
926-
927-## 25. Validation requirements
928-
929-Canonical validators must enforce the complete selected schema rather than a hand-written subset that silently ignores constraints.
930-
931-Validation gates include:
932-
933-### Structural validation
934-
935-- required fields;
936-- field types;
937-- enum/pattern/const constraints;
938-- additional-property policy;
939-- ID namespace prefix;
940-- timestamp format.
941-
942-### Referential validation
943-
944-- Every `document.source_id` references an existing source.
945-- Every `message.document_id` references an existing document.
946-- Every conversation-graph record references an existing document; at most one graph envelope exists per document.
947-- Every graph-node record references the graph envelope and document to which it belongs.
948-- Every non-null graph current-node reference resolves to a node in the same document.
949-- Every non-null graph-node message reference resolves to a message in the same document; a message is associated with at most one graph node within a document.
950-- For the declared ChatGPT mapping-tree projection, every non-null parent and child reference resolves within the same document, parent/child references are reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles.
951-- Those single-root/acyclic constraints apply only to the mapping-tree projection. They are not universal constraints on graph-edge records.
--
968-
969-### Integrity validation
970-
971-- content hashes match content;
972-- manifest metadata hash matches exact manifest bytes;
973-- matrix dimensions/counts match embedding manifest;
974-- build references match upstream manifest IDs/hashes.
975-
976-## 26. Generated state versus canonical records
977-
978-The following are canonical portable records or receipts and may be preserved when appropriate:
979-
980:- source/document/message/chunk manifests;
981-- manifest metadata/receipts;
982-- entity registry and policy;
983-- artifact metadata/event exports;
984-- safe schemas;
985-- build receipts containing no secrets or machine-private information.
986-
987-The following remain runtime/generated state and are not automatically committed to the source repository:
988-
989-- raw private chat exports;
990-- generated chunk payload directories when the manifest can reproduce/reference them;
991-- embedding `.npy` matrices;
992-- Qdrant database files;
993-- mutable checkpoint files;
994-- logs;
995-- caches;
996-- virtual environments;
997-- machine locator mappings containing private paths/endpoints.
998-
999-## 27. Donor promotion consequences
1000-
1001-This contract resolves the adaptation requirements for the recovered components.
1002-
1003-### R3 `manifest_builder.py`
1004-
1005-Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering.
1006-
1007-### R3 `metadata_validator.py`
1008-
1009-Do not preserve its partial schema implementation as the canonical validator. Canonical validation must enforce the complete selected schema.
1010-
1011-### R3 `determinism_verifier.py`
1012-
1013-Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across location moves in integration tests.
1014-
1015-### R3 `audit_report.py`
1016-
1017-Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions.
1018-
1019-### R2 `chunk_chat_corpus.py`
1020-
1021-Adapt it to consume normalized message/document manifests and emit `chunk_record_v1`; do not preserve filename-derived identity or destructive directory clearing as the contract.
1022-
1023-### R2 `create_embeddings.py`
1024-
1025:Adapt it to consume `chunks_manifest.jsonl` and emit `embedding_manifest_record_v1` plus build metadata. Filesystem sorting is removed as row authority.
1026-
1027-### R2 Qdrant loader
1028-
1029:Adapt it to validate embedding/chunk manifests and emit `vector_payload_v1` payloads. Absolute `chunk_path` is not canonical payload identity.
1030-
1031-### R2 query
1032-
1033-Rewrite its interface against `vector_payload_v1`; it consumes `chunk_id` directly and never treats it as a list index.
1034-
1035-### R1 artifact lifecycle
1036-
1037-Preserve state-machine behavior, but current metadata uses `artifact_metadata_v1` and all state/destructive operations emit `artifact_event_v1`.
1038-
1039-### R2 registry builder
1040-
1041-Retain the explicit-authority direction but emit `entity_v1` records from declarative policy/evidence with immutable declared IDs.
1042-
1043-## 28. Proposed schema-to-source mapping
1044-
1045-When source promotion begins, schema ownership maps to modules as follows:
1046-
1047-```text
1048-schemas/source_record_v1.json
1049-schemas/document_record_v1.json
1050-schemas/message_record_v1.json
1051-schemas/conversation_graph_record_v1.json
1052-schemas/graph_node_record_v1.json
1053-schemas/graph_edge_record_v1.json
1054-    -> src/cics/corpus/manifest.py + validation.py
1055-       src/cics/graph/validation.py
1056-
1057-schemas/chunk_record_v1.json
1058-    -> src/cics/corpus/chat_chunking.py + manifest.py
1059-
1060-schemas/embedding_manifest_record_v1.json
1061-    -> src/cics/embeddings/generator.py + manifest.py
1062-
1063-schemas/vector_payload_v1.json
1064-    -> src/cics/vector/interface.py + qdrant_store.py
1065-       src/cics/retrieval/query.py
1066-
1067-schemas/artifact_metadata_v1.json
1068-schemas/artifact_event_v1.json
1069-    -> src/cics/artifacts/metadata.py + service.py + reporting.py
1070-
1071-schemas/entity_v1.json
1072-    -> src/cics/registry/builder.py + policy.py
1073-```
1074-
=== IDENTITY IMPLEMENTATIONS ===
132:def chunk_id(
133-    *,
134-    document_id: str,
135-    source_spans: Sequence[Mapping[str, Any]],
136-    content_hash: str,
137-    chunker_id: str,
138-    chunker_version: str,
139-    chunk_policy_hash: str,
140-) -> str:
141-    validate_hash_id(document_id, expected_prefix="doc")
142-    if not source_spans:
143-        raise ValueError("source_spans must be non-empty")
144-    for value, name in (
145-        (content_hash, "content_hash"),
146-        (chunker_id, "chunker_id"),
147-        (chunker_version, "chunker_version"),
148-        (chunk_policy_hash, "chunk_policy_hash"),
149-    ):
150-        if not value.strip():
151-            raise ValueError(f"{name} must be non-empty")
152-
153-    projection = {
154-        "document_id": document_id,
155-        "source_spans": list(source_spans),
156-        "content_hash": content_hash,
157-        "chunker_id": chunker_id,
158-        "chunker_version": chunker_version,
159-        "chunk_policy_hash": chunk_policy_hash,
160-    }
161-    return _hash_id("chk", canonical_json_bytes(projection))
162-
163-
164-def embedding_build_id(
165-    *,
166-    chunk_manifest_hash: str,
167-    model_id: str,
168-    model_revision: str | None,
169-    vector_dimension: int,
170-    vector_dtype: str,
171-    embedding_policy_hash: str,
172-    implementation_id: str,
173-    implementation_version: str,
174-) -> str:
175-    if (
176-        isinstance(vector_dimension, bool)
177-        or not isinstance(vector_dimension, int)
178-        or vector_dimension <= 0
179-    ):
180-        raise ValueError("vector_dimension must be a positive integer")
181-
182-    _validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash")
183-    _validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash")
184-
185-    projection = {
186-        "chunk_manifest_hash": chunk_manifest_hash,
187-        "model_id": model_id,
188-        "model_revision": model_revision,
189-        "vector_dimension": vector_dimension,
190-        "vector_dtype": vector_dtype,
191-        "embedding_policy_hash": embedding_policy_hash,
192-        "implementation_id": implementation_id,
193-        "implementation_version": implementation_version,
194-    }
195-
196-    for key, value in projection.items():
197-        if key == "model_revision" or key == "vector_dimension":
198-            continue
199-        if not isinstance(value, str) or not value.strip():
200-            raise ValueError(f"{key} must be non-empty")
201-
202-    return _hash_id("emb", canonical_json_bytes(projection))
203-
204-
205-
206:def manifest_id(
207-    *,
208-    manifest_schema_id: str,
209-    manifest_version: str,
210-    record_schema_id: str,
211-    manifest_hash: str,
212-    input_manifest_refs: Sequence[Mapping[str, Any]],
213-    policy_hash: str,
214-) -> str:
215-    """Return a deterministic identity for a canonical intake manifest."""
216-    for name, value in (
217-        ("manifest_schema_id", manifest_schema_id),
218-        ("manifest_version", manifest_version),
219-        ("record_schema_id", record_schema_id),
220-    ):
221-        if not isinstance(value, str) or not value.strip():
222-            raise ValueError(f"{name} must be a non-empty string")
223-
224-    _validate_raw_hash(manifest_hash, field="manifest_hash")
225-    _validate_raw_hash(policy_hash, field="policy_hash")
226-
227-    if isinstance(input_manifest_refs, (str, bytes)) or not isinstance(
228-        input_manifest_refs, Sequence
229-    ):
230-        raise ValueError("input_manifest_refs must be a sequence of references")
231-
232-    normalized_refs = []
233-    required_fields = {"manifest_family", "manifest_id", "manifest_hash"}
234-
235-    for index, reference in enumerate(input_manifest_refs):
236-        if not isinstance(reference, Mapping):
237-            raise ValueError(f"input_manifest_refs[{index}] must be a mapping")
238-        if set(reference) != required_fields:
239-            raise ValueError(
240-                f"input_manifest_refs[{index}] must contain exactly "
241-                "manifest_family, manifest_id, and manifest_hash"
242-            )
243-
244-        family = reference["manifest_family"]
245-        upstream_id = reference["manifest_id"]
246-        upstream_hash = reference["manifest_hash"]
247-
248-        if not isinstance(family, str) or not family.strip():
249-            raise ValueError(
250-                f"input_manifest_refs[{index}].manifest_family must be non-empty"
251-            )
252-
253-        validate_hash_id(upstream_id, expected_prefix="mft")
254-        _validate_raw_hash(
255-            upstream_hash,
256-            field=f"input_manifest_refs[{index}].manifest_hash",
257-        )
258-
259-        normalized_refs.append({
260-            "manifest_family": family,
261-            "manifest_id": upstream_id,
262-            "manifest_hash": upstream_hash,
263-        })
264-
265-    normalized_refs.sort(
266-        key=lambda ref: (
267-            ref["manifest_family"],
268-            ref["manifest_id"],
269-            ref["manifest_hash"],
270-        )
271-    )
272-
273-    if len({
274-        (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"])
275-        for ref in normalized_refs
276-    }) != len(normalized_refs):
277-        raise ValueError("input_manifest_refs must not contain duplicates")
278-
279-    projection = {
280-        "manifest_schema_id": manifest_schema_id,
281-        "manifest_version": manifest_version,
282-        "record_schema_id": record_schema_id,
283-        "manifest_hash": manifest_hash,
284-        "input_manifest_refs": normalized_refs,
285-        "policy_hash": policy_hash,
286-    }
287-
288-    return _hash_id("mft", canonical_json_bytes(projection))
289-
290-def new_artifact_id() -> str:
291-    return f"art_{uuid.uuid4().hex}"
292-
293-
294-def validate_hash_id(value: str, *, expected_prefix: str | None = None) -> str:
295-    match = _HASH_ID_RE.fullmatch(value)
296-    if not match:
297-        raise ValueError(f"Invalid canonical hash ID: {value!r}")
298-    if expected_prefix is not None and match.group(1) != expected_prefix:
299-        raise ValueError(f"Expected {expected_prefix}_ ID, got {value!r}")
300-    return value
301-
302-
303-def validate_artifact_id(value: str) -> str:
304-    if not _ARTIFACT_ID_RE.fullmatch(value):
305-        raise ValueError(f"Invalid artifact ID: {value!r}")
306-    return value
=== CONFIG TEST REFERENCES ===
tests/unit/test_identity.py:150:        chunker_id="cics.chat_chunker",
tests/unit/test_identity.py:151:        chunker_version="1",
tests/unit/test_identity.py:161:        chunker_id="cics.chat_chunker",
tests/unit/test_identity.py:162:        chunker_version="1",
grep: tests/unit/__pycache__/test_identity.cpython-314-pytest-9.2.0.pyc: binary file matches
grep: tests/unit/__pycache__/test_config.cpython-313-pytest-9.1.1.pyc: binary file matches
grep: tests/unit/__pycache__/test_identity.cpython-313-pytest-9.1.1.pyc: binary file matches
grep: tests/unit/__pycache__/test_config.cpython-314-pytest-9.2.0.pyc: binary file matches
tests/unit/test_config.py:21:chunker_id = "cics.chat_chunker"
tests/unit/test_config.py:22:chunker_version = "1"
tests/unit/test_config.py:87:        VALID_CONFIG.replace('chunker_version = "1"', ""),
tests/unit/test_config.py:137:            "chunker_id": "cics.chat_chunker",
tests/unit/test_config.py:138:            "chunker_version": "1",
tests/unit/test_config.py:177:        ('chunker_version = "1"', 'chunker_version = "2"'),
tests/unit/test_config.py:206:        "chunker_id": "cics.chat_chunker",
tests/unit/test_config.py:207:        "chunker_version": "1",
config/examples/cics.example.toml:16:chunker_id = "cics.chat_chunker"
config/examples/cics.example.toml:17:chunker_version = "1"

## Assistant

The chunk-manifest contract confirms the required metadata fields and ordering, but it does **not** define the specialized manifest ID formula or its namespace. The existing `manifest_id()` is explicitly for intake manifests and enforces `mft_`, so reusing it would silently impose the wrong identity contract.

I’ll keep that distinction intact and inspect the current manifest module and repository references for any already-established chunk-manifest identity convention before defining one.The contract establishes the chunk manifest's required fields, upstream dependencies, and canonical ordering. It leaves the specialized ID derivation unspecified, so we should document and test that formula explicitly rather than infer it from the intake implementation.

Please run this next inspection:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== EXISTING CHUNK MANIFEST REFERENCES ===' && grep -R -n -i --exclude-dir=.git --exclude='*.pyc' 'chunk_manifest_id\|chunk_manifest.*identity\|chunks_manifest.meta\|source_manifest_hash' docs src schemas tests
printf '%s\n' '=== CURRENT CORPUS MANIFEST MODULE ===' && sed -n '1,320p' src/cics/corpus/manifest.py
printf '%s\n' '=== SCHEMA REGISTRY ===' && sed -n '1,240p' src/cics/schemas.py
```

This is inspection only; no files will be changed.

## User

\=== EXISTING CHUNK MANIFEST REFERENCES === \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:472:**chunks_manifest.meta**.json \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:482:**source_manifest_hash** \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:544:**chunk_manifest_id** \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:582:**chunk_manifest_id** \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:625:**chunk_manifest_id** \
docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md:849:**chunk_manifest_id** -> /runtime/builds/.../chunks_manifest.jsonl \
schemas/vector_payload_v1.json:10:    "**chunk_manifest_id**": {"type": "string", "minLength": 1}, \
schemas/vector_payload_v1.json:23:  "required": ["schema_id", "schema_version", "chunk_id", "document_id", "**chunk_manifest_id**", "embedding_build_id", "conte\
nt_hash"], \
\=== CURRENT CORPUS MANIFEST MODULE === \
"""Canonical intake-manifest serialization and integrity validation.""" \
&#x20;\
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from collections.abc import Iterable, Mapping \
from pathlib import Path \
from typing import Any \
&#x20;\
from cics.provenance import blake3_hex, manifest_id \
from cics.schemas import ( \
&#x20;   SchemaValidationError, \
&#x20;   default_schema_root, \
&#x20;   load_validators, \
&#x20;   validate_record, \
) \
&#x20;\
MANIFEST_FAMILIES = { \
&#x20;   "sources": ("source", "cics.sources_manifest.v1"), \
&#x20;   "documents": ("document", "cics.documents_manifest.v1"), \
&#x20;   "messages": ("message", "cics.messages_manifest.v1"), \
&#x20;   "conversation_graphs": ( \
&#x20;       "conversation_graph", "cics.conversation_graphs_manifest.v1" \
&#x20;   ), \
&#x20;   "graph_nodes": ("graph_node", "cics.graph_nodes_manifest.v1"), \
&#x20;   "graph_edges": ("graph_edge", "cics.graph_edges_manifest.v1"), \
} \
&#x20;\
EXPECTED_INPUT_FAMILIES = { \
&#x20;   "sources": (), \
&#x20;   "documents": ("sources",), \
&#x20;   "messages": ("documents",), \
&#x20;   "conversation_graphs": ("documents",), \
&#x20;   "graph_nodes": ("conversation_graphs", "documents"), \
&#x20;   "graph_edges": ("conversation_graphs", "documents", "graph_nodes"), \
} \
&#x20;\
&#x20;\
class ManifestValidationError(ValueError): \
&#x20;   """Raised when manifest bytes or metadata violate the manifest contract.""" \
&#x20;\
&#x20;\
def \_resolve_schema(schema: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]\: \
&#x20;   ref = schema.get("$ref") \
&#x20;   if ref is None: \
&#x20;       return schema \
&#x20;   if not ref.startswith("#/"): \
&#x20;       raise ManifestValidationError(f"Unsupported schema reference: {ref}") \
&#x20;   resolved: Any = root \
&#x20;   for part in ref[2:].split("/"): \
&#x20;       resolved = resolved[part.replace("\~1", "/").replace("\~0", "\~")] \
&#x20;   return resolved \
&#x20;\
&#x20;\
def \_ordered_value( \
&#x20;   value: Any, \
&#x20;   schema: Any, \
&#x20;   root: dict[str, Any], \
) -> Any: \
&#x20;   if not isinstance(schema, dict): \
&#x20;       if isinstance(value, Mapping): \
&#x20;           return { \
&#x20;               key: \_ordered_value(value[key], {}, root) \
&#x20;               for key in sorted(value) \
&#x20;           } \
&#x20;       if isinstance(value, (list, tuple)): \
&#x20;           return [\_ordered_value(item, {}, root) for item in value] \
&#x20;       return value \
&#x20;\
&#x20;   schema = \_resolve_schema(schema, root) \
&#x20;   if isinstance(value, Mapping): \
&#x20;       properties = schema.get("properties", {}) \
&#x20;       ordered: dict[str, Any] = {} \
&#x20;       for key in properties: \
&#x20;           if key in value: \
&#x20;               ordered[key] = \_ordered_value(value[key], properties[key], root) \
&#x20;       for key in sorted(set(value) - set(properties)): \
&#x20;           ordered[key] = \_ordered_value( \
&#x20;               value[key], schema.get("additionalProperties", {}), root \
&#x20;           ) \
&#x20;       return ordered \
&#x20;   if isinstance(value, (list, tuple)): \
&#x20;       item_schema = schema.get("items", {}) \
&#x20;       return [\_ordered_value(item, item_schema, root) for item in value] \
&#x20;   return value \
&#x20;\
&#x20;\
def serialize_manifest_records( \
&#x20;   records: Iterable[Mapping[str, Any]], \
&#x20;   family: str, \
&#x20;   \*, \
&#x20;   schema_root: str | Path | None = None, \
) -> bytes: \
&#x20;   """Serialize validated records to canonical UTF-8 JSONL bytes. \
&#x20;\
&#x20;   Record order and array order are preserved. Object keys follow schema \
&#x20;   property order; free-form object keys are sorted recursively. \
&#x20;   """ \
&#x20;   if family not in MANIFEST_FAMILIES: \
&#x20;       raise ValueError(f"Unknown intake manifest family: {family}") \
&#x20;\
&#x20;   schema_name, \_ = MANIFEST_FAMILIES[family] \
&#x20;   root_path = Path(schema_root) if schema_root is not None else default_schema_root() \
&#x20;   schema_path = root_path / { \
&#x20;       "source": "source_record_v1.json", \
&#x20;       "document": "document_record_v1.json", \
&#x20;       "message": "message_record_v1.json", \
&#x20;       "conversation_graph": "conversation_graph_record_v1.json", \
&#x20;       "graph_node": "graph_node_record_v1.json", \
&#x20;       "graph_edge": "graph_edge_record_v1.json", \
&#x20;   }[schema_name] \
&#x20;   schema = json.loads(schema_path.read_text(encoding="utf-8")) \
&#x20;   validators = load_validators(root_path, names=(schema_name,)) \
&#x20;   lines: list[str] = [] \
&#x20;\
&#x20;   for index, record in enumerate(records): \
&#x20;       if not isinstance(record, Mapping): \
&#x20;           raise ManifestValidationError( \
&#x20;               f"{family} record {index} must be an object" \
&#x20;           ) \
&#x20;       materialized = dict(record) \
&#x20;       try: \
&#x20;           validate_record(validators[schema_name], materialized, f"{family}[{index}]") \
&#x20;           ordered = \_ordered_value(materialized, schema, schema) \
&#x20;           lines.append(json.dumps( \
&#x20;               ordered, \
&#x20;               ensure_ascii=False, \
&#x20;               separators=(",", ":"), \
&#x20;               allow_nan=False, \
&#x20;           )) \
&#x20;       except (SchemaValidationError, TypeError, ValueError) as exc: \
&#x20;           raise ManifestValidationError( \
&#x20;               f"Invalid {family} record at index {index}: {exc}" \
&#x20;           ) from exc \
&#x20;\
&#x20;   if not lines: \
&#x20;       return b"" \
&#x20;   return ("\n".join(lines) + "\n").encode("utf-8") \
&#x20;\
&#x20;\
def manifest_hash(manifest_bytes: bytes) -> str: \
&#x20;   """Return the BLAKE3 hash of exact manifest bytes.""" \
&#x20;   if not isinstance(manifest_bytes, bytes): \
&#x20;       raise TypeError("manifest_bytes must be bytes") \
&#x20;   return blake3_hex(manifest_bytes) \
&#x20;\
&#x20;\
def validate_manifest( \
&#x20;   metadata: Mapping[str, Any], \
&#x20;   manifest_bytes: bytes, \
&#x20;   family: str, \
&#x20;   \*, \
&#x20;   schema_root: str | Path | None = None, \
) -> None: \
&#x20;   """Validate sidecar metadata against canonical JSONL bytes and lineage.""" \
&#x20;   if family not in MANIFEST_FAMILIES: \
&#x20;       raise ManifestValidationError(f"Unknown intake manifest family: {family}") \
&#x20;   if not isinstance(metadata, Mapping): \
&#x20;       raise ManifestValidationError("Manifest metadata must be an object") \
&#x20;   if not isinstance(manifest_bytes, bytes): \
&#x20;       raise ManifestValidationError("Manifest content must be bytes") \
&#x20;\
&#x20;   schema_name, expected_manifest_schema_id = MANIFEST_FAMILIES[family] \
&#x20;   expected_record_schema_id = { \
&#x20;       "source": "cics.source_record.v1", \
&#x20;       "document": "cics.document_record.v1", \
&#x20;       "message": "cics.message_record.v1", \
&#x20;       "conversation_graph": "cics.conversation_graph_record.v1", \
&#x20;       "graph_node": "cics.graph_node_record.v1", \
&#x20;       "graph_edge": "cics.graph_edge_record.v1", \
&#x20;   }[schema_name] \
&#x20;\
&#x20;   root = Path(schema_root) if schema_root is not None else default_schema_root() \
&#x20;   validators = load_validators(root, names=("manifest_metadata", schema_name)) \
&#x20;   try: \
&#x20;       validate_record( \
&#x20;           validators["manifest_metadata"], dict(metadata), "manifest_metadata" \
&#x20;       ) \
&#x20;   except SchemaValidationError as exc: \
&#x20;       raise ManifestValidationError(str(exc)) from exc \
&#x20;\
&#x20;   if metadata["manifest_schema_id"] != expected_manifest_schema_id: \
&#x20;       raise ManifestValidationError("manifest_schema_id does not match family") \
&#x20;   if metadata["record_schema_id"] != expected_record_schema_id: \
&#x20;       raise ManifestValidationError("record_schema_id does not match family") \
&#x20;\
&#x20;   if manifest_bytes and ( \
&#x20;       not manifest_bytes.endswith(b"\n") \
&#x20;       or manifest_bytes.endswith(b"\n\n") \
&#x20;       or manifest_bytes.startswith(b"\xef\xbb\xbf") \
&#x20;   ): \
&#x20;       raise ManifestValidationError( \
&#x20;           "JSONL must be UTF-8 without BOM and end in exactly one LF per record" \
&#x20;       ) \
&#x20;\
&#x20;   try: \
&#x20;       text = manifest_bytes.decode("utf-8") \
&#x20;       if "\r" in text or any( \
&#x20;           char in text for char in ("\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029") \
&#x20;       ): \
&#x20;           raise ManifestValidationError("JSONL records must be delimited only by LF") \
&#x20;       records = [json.loads(line) for line in text[:-1].split("\n")] if text else [] \
&#x20;   except (UnicodeDecodeError, json.JSONDecodeError) as exc: \
&#x20;       raise ManifestValidationError(f"Invalid UTF-8 JSONL: {exc}") from exc \
&#x20;\
&#x20;   canonical = serialize_manifest_records(records, family, schema_root=root) \
&#x20;   if canonical != manifest_bytes: \
&#x20;       raise ManifestValidationError("Manifest bytes are not canonical JSONL") \
&#x20;\
&#x20;   if metadata["record_count"] != len(records): \
&#x20;       raise ManifestValidationError("record_count does not match JSONL records") \
&#x20;\
&#x20;   actual_hash = manifest_hash(manifest_bytes) \
&#x20;   if metadata["manifest_hash"] != actual_hash: \
&#x20;       raise ManifestValidationError("manifest_hash does not match exact JSONL bytes") \
&#x20;\
&#x20;   refs = metadata["input_manifest_refs"] \
&#x20;   expected_order = sorted( \
&#x20;       refs, \
&#x20;       key=lambda ref: ( \
&#x20;           ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"] \
&#x20;       ), \
&#x20;   ) \
&#x20;   if refs != expected_order: \
&#x20;       raise ManifestValidationError("input_manifest_refs are not canonically ordered") \
&#x20;   if len({ \
&#x20;       (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]) \
&#x20;       for ref in refs \
&#x20;   }) != len(refs): \
&#x20;       raise ManifestValidationError("input_manifest_refs contain duplicates") \
&#x20;   actual_families = [ref["manifest_family"] for ref in refs] \
&#x20;   if len(actual_families) != len(set(actual_families)): \
&#x20;       raise ManifestValidationError( \
&#x20;           "input_manifest_refs must contain one reference per upstream family" \
&#x20;       ) \
&#x20;   actual_input_families = tuple(sorted(actual_families)) \
&#x20;   expected_input_families = tuple(sorted(EXPECTED_INPUT_FAMILIES[family])) \
&#x20;   if actual_input_families != expected_input_families: \
&#x20;       raise ManifestValidationError( \
&#x20;           f"{family} manifest requires upstream families " \
&#x20;           f"{list(expected_input_families)}, got {list(actual_input_families)}" \
&#x20;       ) \
&#x20;\
&#x20;   expected_id = manifest_id( \
&#x20;       manifest_schema_id=metadata["manifest_schema_id"], \
&#x20;       manifest_version=str(metadata["manifest_version"]), \
&#x20;       record_schema_id=metadata["record_schema_id"], \
&#x20;       manifest_hash=metadata["manifest_hash"], \
&#x20;       input_manifest_refs=refs, \
&#x20;       policy_hash=metadata["policy_hash"], \
&#x20;   ) \
&#x20;   if metadata["manifest_id"] != expected_id: \
&#x20;       raise ManifestValidationError("manifest_id does not match identity projection") \
\=== SCHEMA REGISTRY === \
"""Shared loading and validation for canonical CICS JSON schemas.""" \
&#x20;\
from \_\_future\_\_ import annotations \
&#x20;\
import json \
from pathlib import Path \
from typing import Any, Iterable \
&#x20;\
from jsonschema import Draft202012Validator, FormatChecker \
&#x20;\
&#x20;\
SCHEMA_FILES = { \
&#x20;   "source": "source_record_v1.json", \
&#x20;   "document": "document_record_v1.json", \
&#x20;   "message": "message_record_v1.json", \
&#x20;   "conversation_graph": "conversation_graph_record_v1.json", \
&#x20;   "graph_node": "graph_node_record_v1.json", \
&#x20;   "graph_edge": "graph_edge_record_v1.json", \
&#x20;   "chunk": "chunk_record_v1.json", \
&#x20;   "embedding_manifest": "embedding_manifest_record_v1.json", \
&#x20;   "vector_payload": "vector_payload_v1.json", \
&#x20;   "artifact_metadata": "artifact_metadata_v1.json", \
&#x20;   "artifact_event": "artifact_event_v1.json", \
&#x20;   "entity": "entity_v1.json", \
&#x20;   "manifest_metadata": "manifest_metadata_v1.json", \
} \
&#x20;\
&#x20;\
class SchemaValidationError(ValueError): \
&#x20;   """Raised when a record does not satisfy its canonical JSON schema.""" \
&#x20;\
&#x20;\
def default_schema_root() -> Path: \
&#x20;   """Return the repository's canonical schemas directory.""" \
&#x20;   return Path(\_\_file\_\_).resolve().parents[2] / "schemas" \
&#x20;\
&#x20;\
def load_validators( \
&#x20;   schema_root: str | Path | None = None, \
&#x20;   \*, \
&#x20;   names: Iterable[str] | None = None, \
) -> dict[str, Draft202012Validator]\: \
&#x20;   """Load and compile selected canonical schemas. \
&#x20;\
&#x20;   An explicit schema root supports isolated tests and controlled schema \
&#x20;   directories. If names is omitted, all registered schemas are loaded. \
&#x20;   """ \
&#x20;   root = Path(schema_root) if schema_root is not None else default_schema_root() \
&#x20;   selected = tuple(SCHEMA_FILES if names is None else names) \
&#x20;   unknown = sorted(set(selected) - SCHEMA_FILES.keys()) \
&#x20;   if unknown: \
&#x20;       raise KeyError(f"Unknown CICS schema names: {unknown}") \
&#x20;\
&#x20;   validators: dict[str, Draft202012Validator] = {} \
&#x20;   for name in selected: \
&#x20;       schema_path = root / SCHEMA_FILES[name] \
&#x20;       schema = json.loads(schema_path.read_text(encoding="utf-8")) \
&#x20;       Draft202012Validator.check_schema(schema) \
&#x20;       validators[name] = Draft202012Validator( \
&#x20;           schema, \
&#x20;           format_checker=FormatChecker(), \
&#x20;       ) \
&#x20;   return validators \
&#x20;\
&#x20;\
def validate_record( \
&#x20;   validator: Draft202012Validator, \
&#x20;   record: dict[str, Any], \
&#x20;   label: str = "record", \
) -> None: \
&#x20;   """Validate one record and report all errors in deterministic path order.""" \
&#x20;   errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path)) \
&#x20;   if errors: \
&#x20;       details = "; ".join( \
&#x20;           f"{label}{list(error.path)}: {error.message}" for error in errors \
&#x20;       ) \
&#x20;       raise SchemaValidationError(details)\
&#x20;\
&#x20;

## Assistant

The current implementation confirms that intake manifests are a separate contract: their metadata includes `manifest_schema_id`, `manifest_version`, `input_manifest_refs`, and `policy_hash`, none of which appear in the chunk metadata field list.

There is one remaining contract question before implementation: the chunk manifest's downstream consumers require `chunk_manifest_id`, but the listed chunk metadata stores only the three upstream hashes—not their manifest IDs. I won't invent a way to derive or persist those IDs without checking the adjacent identity and embedding-manifest sections.The chunk metadata schema should remain specialized rather than being forced into the intake metadata schema. The next inspection will establish whether the embedding contract already defines the required `chunk_manifest_id` relationship and whether the identity contract specifies the upstream ID inputs.

Please run:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== EMBEDDING MANIFEST CONTRACT ===' && sed -n '529,640p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md && printf '%s\n' '=== IDENTITY CONTRACT SECTION 7 ===' && grep -n -A100 -B8 '^## 7' docs/reconstruction/CICS_IDENTITY_AND_CONFIGURATION_CONTRACT.md
```

No edits yet.

## User

\=== EMBEDDING MANIFEST CONTRACT === \
\## 13. Embedding manifest metadata \
&#x20;\
Embedding generation produces: \
&#x20;\
\`\`\`text \
embeddings.npy \
embeddings_manifest.jsonl \
embeddings_manifest.meta.json \
\`\`\` \
&#x20;\
The metadata record requires: \
&#x20;\
\`\`\`text \
embedding_build_id \
record_count \
chunk_manifest_id \
chunk_manifest_hash \
embedding_manifest_hash \
model_id \
model_revision \
vector_dimension \
vector_dtype \
embedding_policy_hash \
implementation_id \
implementation_version \
completed \
created_at_utc \
\`\`\` \
&#x20;\
\`completed\` is only true after: \
&#x20;\
\- every manifest row exists; \
\- every row index from \`0..record_count-1\` appears exactly once; \
\- physical matrix row count matches \`record_count\`; \
\- physical matrix dimension/dtype match metadata; \
\- every \`chunk_id\` exists in the referenced chunk manifest; \
\- no duplicate \`chunk_id\` exists unless a future policy explicitly allows multiple vectors per chunk. \
&#x20;\
A correctly shaped \`.npy\` file alone is never proof of completion. \
&#x20;\
Runtime checkpoint files are not part of this canonical manifest family. \
&#x20;\
\## 14. \`vector_payload_v1\` \
&#x20;\
The vector payload is the contract shared by loader and retrieval. \
&#x20;\
\### Required fields \
&#x20;\
\`\`\`text \
schema_id \
schema_version \
chunk_id \
document_id \
chunk_manifest_id \
embedding_build_id \
content_hash \
\`\`\` \
&#x20;\
\### Required retrieval material \
&#x20;\
At least one of the following must be present according to deployment policy: \
&#x20;\
\`\`\`text \
text \
content_ref \
\`\`\` \
&#x20;\
\### Optional fields \
&#x20;\
\`\`\`text \
source_id \
message_ids \
section \
language \
entity_refs \
chunk_ordinal \
metadata \
\`\`\` \
&#x20;\
\### Semantics \
&#x20;\
\- \`chunk_id\` is always a string canonical CICS ID. \
\- vector-store point ID may be integer, UUID, or store-specific, but is not canonical identity. \
\- \`content_ref\`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path. \
\- retrieval must never re-scan or re-sort local chunk files to resolve a hit. \
\- loader and query validate the same schema version. \
&#x20;\
This directly eliminates the recovered R2 defect where the loader emitted a string \`chunk_id\` while the query treated it as an integer filesystem index. \
&#x20;\
\## 15. Vector collection build metadata \
&#x20;\
A vector-store rebuild produces a portable build receipt outside the database itself containing at least: \
&#x20;\
\`\`\`text \
vector_build_id \
vector_payload_schema_id \
chunk_manifest_id \
chunk_manifest_hash \
embedding_build_id \
embedding_manifest_hash \
collection_logical_name \
vector_dimension \
distance_metric \
record_count \
created_at_utc \
status \
\`\`\` \
&#x20;\
Deployment-specific host, port, container ID, physical collection UUID, or filesystem state may be recorded separately but does not participate in portable \
data identity unless required by a future receipt version. \
&#x20;\
\## 16. \`artifact_metadata_v1\` \
&#x20;\
\=== IDENTITY CONTRACT SECTION 7 === \
179- \
180-### E. Relationship preservation \
181- \
182-Graph topology is represented by a conversation-graph envelope, graph-node records, and explicit graph-edge records. Message records remain independent \
normalized source units. \
183- \
184-Graph-node parent/child projections and explicit graph edges must not be inferred from message parent relationships, and message relationships must not \
be substituted for source graph topology. Unresolved native edge endpoints remain preserved as unresolved relationships rather than being discarded. \
185- \
186- \
187:**## 7**. Chunk identity \
188- \
189-A chunk is a derived processing object and its identity must bind both content and provenance. \
190- \
191-Canonical \`chunk_id\` must be derived from all of the following: \
192- \
193-- parent \`document_id\`; \
194-- ordered source-unit/message span references used to construct the chunk; \
195-- exact canonical chunk content hash; \
196-- chunking algorithm/version; \
197-- canonical chunking-policy hash. \
198- \
199-Conceptually: \
200- \
201-\`\`\`text \
202-chunk_id = BLAKE3( \
203-    document_id \
204-    + ordered_source_spans \
205-    + content_hash \
206-    + chunker_version \
207-    + chunk_policy_hash \
208-) \
209-\`\`\` \
210- \
211-Consequences: \
212- \
213-- moving chunk files does not change identity; \
214-- filesystem enumeration order does not change identity; \
215-- changing segmentation policy intentionally creates new chunk identities; \
216-- identical text copied from two different source locations does not silently collapse into one provenance object; \
217-- vector-store point IDs and embedding row numbers are not chunk identity. \
218- \
219-The canonical chunk manifest, not a directory scan, defines processing order. \
220- \
221-## 8. Embedding build identity \
222- \
223-Individual vectors are addressed by canonical \`chunk_id\`; they do not need a second logical identifier merely because they occupy an array row. \
224- \
225-An \*\*embedding build/manifest\*\* does require a durable ID. \
226- \
227-Canonical \`embedding_build_id\` is derived from: \
228- \
229-- canonical chunk-manifest hash/ID; \
230-- embedding model identity; \
231-- model revision when available; \
232-- vector dimension; \
233-- canonical embedding-policy hash; \
234-- implementation/contract version where it affects output semantics. \
235- \
236-Runtime choices that do not affect semantic output, such as a temporary checkpoint path or log path, must not enter the build identity. \
237- \
238-Each embedding-manifest row must explicitly contain its \`chunk_id\` and embedding row index. The row index is an operational locator only. \
239- \
240- \
241-## 9. Vector payload identity \
242- \
243-Qdrant or another vector store may use implementation-specific point IDs, but canonical identity resides in the payload. \
244- \
245-Every canonical vector payload must include at minimum: \
246- \
247-- \`chunk_id\`; \
248-- \`document_id\`; \
249-- chunk-manifest/build reference; \
250-- embedding-build reference; \
251-- source/provenance reference sufficient for retrieval reconstruction; \
252-- text or an immutable text/content reference according to the final payload schema. \
253- \
254-Absolute local \`chunk_path\` must not be required to resolve a result. \
255- \
256-The recovered R2 integer row-index/string-\`chunk_id\` mismatch is therefore eliminated structurally: retrieval consumes canonical \`chunk_id\`, never an in\
ferred filesystem index. \
257- \
258- \
259- \
260- \
261-## 10. Artifact identity \
262- \
263-Artifacts differ from derived corpus objects because their lifecycle state may change while they remain the same governed artifact. \
264- \
265-Canonical \`artifact_id\` must therefore be an explicitly assigned opaque identifier created when the artifact first enters governed staging. It must rema\
in unchanged through: \
266- \
267-\`\`\`text \
268-STAGED -> APPROVED -> COMMITTED \
269-       -> REJECTED \
270-\`\`\` \
271- \
272-Artifact content has a separate BLAKE3 content hash. If artifact content changes after creation, the metadata/audit contract must record that change exp\
licitly rather than silently changing artifact identity. \
273- \
274-Paths, staging roots, committed roots, filenames, status, timestamps, and approval metadata are attributes/provenance, not artifact identity. \
275- \
276-## 11. Entity / project identity \
277- \
278-Registry entities require stable IDs that survive display-name and alias changes. \
279- \
280-Canonical \`entity_id\` must be explicitly declared by the authoritative registry/policy and treated as immutable after assignment. It must \*\*not\*\* be reg\
enerated automatically from the current canonical display name. \
281- \
282-A human-readable stable key is acceptable when explicitly governed, for example: \
283- \
284-\`\`\`text \
285-ent_project_cics \
286-\`\`\` \
287-\
&#x20;\
&#x20;

## Assistant

The contracts establish a clear distinction:

- `chunk_id` identifies an individual chunk using document identity, ordered message spans, exact content hash, and chunking policy.
- `chunk_manifest_id` identifies the complete chunk build using the upstream source/document/message manifest identities and hashes plus the chunking-policy identity.
- Embedding and vector metadata use `chunk_manifest_id` as a durable reference.

The chunk metadata field list currently stores the three upstream hashes but omits their manifest IDs. That is insufficient to meet the stated identity rule. I recommend adding `source_manifest_id`, `document_manifest_id`, and `message_manifest_id` to the specialized chunk metadata schema, then deriving its `mft_` ID from those six upstream values plus `chunker_id`, `chunker_version`, and `chunk_policy_hash`. The generated chunk-manifest hash remains an integrity check, not an input to its own identity. `created_at_utc` remains excluded.

Next, I need the exact config model and loader structure so the hybrid limits can be added without disturbing existing policy handling.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== CONFIG MODELS ===' && sed -n '1,280p' src/cics/config/models.py && printf '%s\n' '=== CONFIG LOADER ===' && sed -n '1,360p' src/cics/config/loader.py && printf '%s\n' '=== CONFIG TESTS ===' && sed -n '1,260p' tests/unit/test_config.py
```

No edits yet.

## User

=== CONFIG MODELS ===
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PathsConfig:
    data_root: Path
    runtime_root: Path


@dataclass(frozen=True)
class ArtifactsConfig:
    staging_root: Path
    committed_root: Path


@dataclass(frozen=True)
class CorpusConfig:
    manifests_root: Path


@dataclass(frozen=True)
class ChunkingConfig:
    chunker_id: str
    chunker_version: str


@dataclass(frozen=True)
class EmbeddingsConfig:
    model_id: str
    model_revision: str | None
    vector_dimension: int
    vector_dtype: str
    device: str
    normalize: bool


@dataclass(frozen=True)
class VectorStoreConfig:
    provider: str
    host: str
    port: int
    collection_logical_name: str
    distance_metric: str


@dataclass(frozen=True)
class RegistryConfig:
    policy_path: Path


@dataclass(frozen=True)
class RuntimeConfig:
    checkpoint_root: Path
    log_root: Path


@dataclass(frozen=True)
class CICSConfig:
    paths: PathsConfig
    artifacts: ArtifactsConfig
    corpus: CorpusConfig
    chunking: ChunkingConfig
    embeddings: EmbeddingsConfig
    vector_store: VectorStoreConfig
    registry: RegistryConfig
    runtime: RuntimeConfig

    def chunking_policy_projection(self) -> dict[str, object]:
        """Return chunking settings that affect chunk output identity."""

        return {
            "chunker_id": self.chunking.chunker_id,
            "chunker_version": self.chunking.chunker_version,
        }

    def embedding_policy_projection(self) -> dict[str, object]:
        """Return embedding settings that affect generated vector identity."""

        return {
            "model_id": self.embeddings.model_id,
            "model_revision": self.embeddings.model_revision,
            "vector_dimension": self.embeddings.vector_dimension,
            "vector_dtype": self.embeddings.vector_dtype,
            "normalize": self.embeddings.normalize,
        }

    def vector_store_policy_projection(self) -> dict[str, object]:
        """Return vector-store semantics that affect retrieval behavior."""

        return {
            "distance_metric": self.vector_store.distance_metric,
        }

    def processing_policy_projection(self) -> dict[str, object]:
        """Return the composed output-semantic policy for canonical hashing.

        Deployment paths, hosts, ports, device selection, checkpoints, and logs
        are deliberately excluded.
        """

        return {
            "chunking": self.chunking_policy_projection(),
            "embeddings": self.embedding_policy_projection(),
            "vector_store": self.vector_store_policy_projection(),
        }
=== CONFIG LOADER ===
from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any, Mapping

from .models import (
    ArtifactsConfig,
    ChunkingConfig,
    CICSConfig,
    CorpusConfig,
    EmbeddingsConfig,
    PathsConfig,
    RegistryConfig,
    RuntimeConfig,
    VectorStoreConfig,
)


class ConfigError(ValueError):
    """Raised when deployment configuration violates the canonical contract."""


_TOP_LEVEL_KEYS = {
    "paths",
    "artifacts",
    "corpus",
    "chunking",
    "embeddings",
    "vector_store",
    "registry",
    "runtime",
}

_SECTION_KEYS = {
    "paths": {"data_root", "runtime_root"},
    "artifacts": {"staging_root", "committed_root"},
    "corpus": {"manifests_root"},
    "chunking": {"chunker_id", "chunker_version"},
    "embeddings": {
        "model_id",
        "model_revision",
        "vector_dimension",
        "vector_dtype",
        "device",
        "normalize",
    },
    "vector_store": {
        "provider",
        "host",
        "port",
        "collection_logical_name",
        "distance_metric",
    },
    "registry": {"policy_path"},
    "runtime": {"checkpoint_root", "log_root"},
}


def _reject_unknown_keys(data: Mapping[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ConfigError(f"Unknown configuration keys in {where}: {unknown}")


def _require_section(data: Mapping[str, Any], section: str) -> Mapping[str, Any]:
    value = data.get(section)
    if not isinstance(value, Mapping):
        raise ConfigError(f"Missing or invalid [{section}] configuration section")
    _reject_unknown_keys(value, _SECTION_KEYS[section], f"[{section}]")
    return value


def _require_str(section: Mapping[str, Any], key: str, where: str) -> str:
    value = section.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}.{key} must be a non-empty string")
    return value


def _optional_str(section: Mapping[str, Any], key: str, where: str) -> str | None:
    value = section.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}.{key} must be null/omitted or a non-empty string")
    return value


def _require_int(section: Mapping[str, Any], key: str, where: str, *, minimum: int = 0) -> int:
    value = section.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ConfigError(f"{where}.{key} must be an integer >= {minimum}")
    return value


def _require_bool(section: Mapping[str, Any], key: str, where: str) -> bool:
    value = section.get(key)
    if not isinstance(value, bool):
        raise ConfigError(f"{where}.{key} must be a boolean")
    return value


def _resolve_path(raw: str, base_dir: Path) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = base_dir / path
    return path.resolve()


def _path(section: Mapping[str, Any], key: str, where: str, base_dir: Path) -> Path:
    return _resolve_path(_require_str(section, key, where), base_dir)


def load_config(path: str | Path | None = None) -> CICSConfig:
    """Load strict TOML deployment configuration.

    If *path* is omitted, ``CICS_CONFIG`` selects the deployment file. There is
    intentionally no fallback to a historical ``~/cics`` or machine-specific
    directory.
    """

    selected = Path(path).expanduser() if path is not None else None
    if selected is None:
        env_value = os.environ.get("CICS_CONFIG")
        if not env_value:
            raise ConfigError("No configuration path supplied and CICS_CONFIG is unset")
        selected = Path(env_value).expanduser()

    selected = selected.resolve()
    if not selected.is_file():
        raise ConfigError(f"Configuration file not found: {selected}")

    try:
        with selected.open("rb") as handle:
            raw = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML in {selected}: {exc}") from exc

    if not isinstance(raw, Mapping):
        raise ConfigError("Configuration root must be a TOML table")

    _reject_unknown_keys(raw, _TOP_LEVEL_KEYS, "root")
    missing_sections = sorted(_TOP_LEVEL_KEYS - set(raw))
    if missing_sections:
        raise ConfigError(f"Missing required configuration sections: {missing_sections}")

    base_dir = selected.parent

    paths = _require_section(raw, "paths")
    artifacts = _require_section(raw, "artifacts")
    corpus = _require_section(raw, "corpus")
    chunking = _require_section(raw, "chunking")
    embeddings = _require_section(raw, "embeddings")
    vector_store = _require_section(raw, "vector_store")
    registry = _require_section(raw, "registry")
    runtime = _require_section(raw, "runtime")

    return CICSConfig(
        paths=PathsConfig(
            data_root=_path(paths, "data_root", "paths", base_dir),
            runtime_root=_path(paths, "runtime_root", "paths", base_dir),
        ),
        artifacts=ArtifactsConfig(
            staging_root=_path(artifacts, "staging_root", "artifacts", base_dir),
            committed_root=_path(artifacts, "committed_root", "artifacts", base_dir),
        ),
        corpus=CorpusConfig(
            manifests_root=_path(corpus, "manifests_root", "corpus", base_dir),
        ),
        chunking=ChunkingConfig(
            chunker_id=_require_str(chunking, "chunker_id", "chunking"),
            chunker_version=_require_str(chunking, "chunker_version", "chunking"),
        ),
        embeddings=EmbeddingsConfig(
            model_id=_require_str(embeddings, "model_id", "embeddings"),
            model_revision=_optional_str(embeddings, "model_revision", "embeddings"),
            vector_dimension=_require_int(embeddings, "vector_dimension", "embeddings", minimum=1),
            vector_dtype=_require_str(embeddings, "vector_dtype", "embeddings"),
            device=_require_str(embeddings, "device", "embeddings"),
            normalize=_require_bool(embeddings, "normalize", "embeddings"),
        ),
        vector_store=VectorStoreConfig(
            provider=_require_str(vector_store, "provider", "vector_store"),
            host=_require_str(vector_store, "host", "vector_store"),
            port=_require_int(vector_store, "port", "vector_store", minimum=1),
            collection_logical_name=_require_str(
                vector_store, "collection_logical_name", "vector_store"
            ),
            distance_metric=_require_str(vector_store, "distance_metric", "vector_store"),
        ),
        registry=RegistryConfig(
            policy_path=_path(registry, "policy_path", "registry", base_dir),
        ),
        runtime=RuntimeConfig(
            checkpoint_root=_path(runtime, "checkpoint_root", "runtime", base_dir),
            log_root=_path(runtime, "log_root", "runtime", base_dir),
        ),
    )
=== CONFIG TESTS ===
from pathlib import Path

import pytest

from cics.config import ConfigError, load_config


VALID_CONFIG = """
[paths]
data_root = "data"
runtime_root = "runtime"

[artifacts]
staging_root = "runtime/artifacts/staging"
committed_root = "runtime/artifacts/committed"

[corpus]
manifests_root = "runtime/manifests"

[chunking]
chunker_id = "cics.chat_chunker"
chunker_version = "1"

[embeddings]
model_id = "nomic-ai/nomic-embed-text-v1.5"
vector_dimension = 768
vector_dtype = "float32"
device = "cpu"
normalize = false

[vector_store]
provider = "qdrant"
host = "127.0.0.1"
port = 6333
collection_logical_name = "chat_rag"
distance_metric = "cosine"

[registry]
policy_path = "config/registry_policy.json"

[runtime]
checkpoint_root = "runtime/checkpoints"
log_root = "runtime/logs"
"""


def test_relative_paths_resolve_against_config_file(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")

    config = load_config(config_path)

    assert config.paths.data_root == (tmp_path / "data").resolve()
    assert config.runtime.log_root == (tmp_path / "runtime/logs").resolve()


def test_unknown_keys_fail_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG + "\n[paths.extra]\nfoo = 'bar'\n", encoding="utf-8")

    with pytest.raises(ConfigError):
        load_config(config_path)


def test_no_hidden_default_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CICS_CONFIG", raising=False)
    with pytest.raises(ConfigError):
        load_config(None)



def test_missing_required_section_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_without_runtime = VALID_CONFIG.replace(
        '[runtime]\ncheckpoint_root = "runtime/checkpoints"\nlog_root = "runtime/logs"\n',
        "",
    )
    assert config_without_runtime != VALID_CONFIG
    config_path.write_text(config_without_runtime, encoding="utf-8")

    with pytest.raises(ConfigError, match="Missing required configuration sections"):
        load_config(config_path)

def test_missing_required_key_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(
        VALID_CONFIG.replace('chunker_version = "1"', ""),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError):
        load_config(config_path)

def test_invalid_toml_fails_closed(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text("[paths\\ndata_root = ", encoding="utf-8")

    with pytest.raises(ConfigError, match="Invalid TOML"):
        load_config(config_path)


def test_missing_configuration_file_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Configuration file not found"):
        load_config(tmp_path / "missing.toml")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("vector_dimension = 768", "vector_dimension = true"),
        ("vector_dimension = 768", "vector_dimension = 0"),
        ("port = 6333", "port = false"),
        ("port = 6333", "port = 0"),
        ("normalize = false", 'normalize = "false"'),
    ],
)
def test_invalid_configuration_types_and_bounds_fail_closed(
    tmp_path: Path,
    old: str,
    new: str,
) -> None:
    config_path = tmp_path / "invalid.toml"
    assert VALID_CONFIG.count(old) == 1
    config_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8")

    with pytest.raises(ConfigError):
        load_config(config_path)

def test_processing_policy_projection_contains_expected_fields(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")

    projection = load_config(config_path).processing_policy_projection()

    assert projection == {
        "chunking": {
            "chunker_id": "cics.chat_chunker",
            "chunker_version": "1",
        },
        "embeddings": {
            "model_id": "nomic-ai/nomic-embed-text-v1.5",
            "model_revision": None,
            "vector_dimension": 768,
            "vector_dtype": "float32",
            "normalize": False,
        },
        "vector_store": {
            "distance_metric": "cosine",
        },
    }


def test_processing_policy_projection_excludes_deployment_settings(tmp_path: Path) -> None:
    original_path = tmp_path / "original.toml"
    deployment_path = tmp_path / "deployment.toml"

    original_path.write_text(VALID_CONFIG, encoding="utf-8")
    deployment_config = (
        VALID_CONFIG
        .replace('data_root = "data"', 'data_root = "/srv/cics/data"')
        .replace('runtime_root = "runtime"', 'runtime_root = "/var/lib/cics"')
        .replace('host = "127.0.0.1"', 'host = "192.0.2.10"')
        .replace("port = 6333", "port = 7444")
        .replace('device = "cpu"', 'device = "cuda:0"')
    )
    deployment_path.write_text(deployment_config, encoding="utf-8")

    original = load_config(original_path).processing_policy_projection()
    deployment = load_config(deployment_path).processing_policy_projection()

    assert original == deployment


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('chunker_version = "1"', 'chunker_version = "2"'),
        ('vector_dtype = "float32"', 'vector_dtype = "float64"'),
        ("normalize = false", "normalize = true"),
        ('distance_metric = "cosine"', 'distance_metric = "dot"'),
    ],
)
def test_processing_policy_projection_changes_with_semantic_settings(
    tmp_path: Path,
    old: str,
    new: str,
) -> None:
    original_path = tmp_path / "original.toml"
    changed_path = tmp_path / "changed.toml"

    original_path.write_text(VALID_CONFIG, encoding="utf-8")
    assert VALID_CONFIG.count(old) == 1
    changed_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8")

    original = load_config(original_path).processing_policy_projection()
    changed = load_config(changed_path).processing_policy_projection()

    assert original != changed

def test_subsystem_policy_projections(tmp_path: Path) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    config = load_config(config_path)

    assert config.chunking_policy_projection() == {
        "chunker_id": "cics.chat_chunker",
        "chunker_version": "1",
    }
    assert config.embedding_policy_projection() == {
        "model_id": "nomic-ai/nomic-embed-text-v1.5",
        "model_revision": None,
        "vector_dimension": 768,
        "vector_dtype": "float32",
        "normalize": False,
    }
    assert config.vector_store_policy_projection() == {
        "distance_metric": "cosine",
    }


def test_processing_policy_projection_composes_subsystem_projections(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / "cics.toml"
    config_path.write_text(VALID_CONFIG, encoding="utf-8")
    config = load_config(config_path)

    assert config.processing_policy_projection() == {
        "chunking": config.chunking_policy_projection(),
        "embeddings": config.embedding_policy_projection(),
        "vector_store": config.vector_store_policy_projection(),
    }

## Assistant

The config structure supports this cleanly. I’ll make the chunk limits explicit semantic policy values:

- `max_chunk_codepoints = 4000`
- `max_overlap_codepoints = 400`

Both will be required, positive/nonnegative integers respectively, with booleans rejected by the existing integer validator. They will participate in `chunking_policy_projection()`, so changing either value changes the policy hash and therefore chunk identities. Device, paths, and deployment settings remain excluded.

Before editing, inspect the current schema conventions, example configuration, and identity helper signatures so the new chunk-manifest contract fits the existing architecture.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== MANIFEST IDENTITY HELPERS ===' && grep -n -A100 -B12 'def manifest_id\|def embedding_build_id\|def chunk_id' src/cics/provenance/identity.py && printf '%s\n' '=== MANIFEST METADATA SCHEMA ===' && cat schemas/manifest_metadata_v1.json && printf '%s\n' '=== CHUNK RECORD SCHEMA ===' && cat schemas/chunk_record_v1.json && printf '%s\n' '=== CONFIG EXAMPLES ===' && find . -maxdepth 3 -type f \( -name '*.toml' -o -name '*config*example*' \) -not -path './.venv/*' -print
```

No edits or generated artifacts yet.

## User

\=== MANIFEST IDENTITY HELPERS === \
120-    payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection) \
121-    return \_hash_id("edge", payload) \
122- \
123- \
124-def message_id(document_id: str, native_or_deterministic_locator: str) -> str: \
125-    validate_hash_id(document_id, expected_prefix="doc") \
126-    if not native_or_deterministic_locator.strip(): \
127-        raise ValueError("message locator must be non-empty") \
128-    payload = document_id.encode("ascii") + b"\0" + native_or_deterministic_locator.encode("utf-8") \
129-    return \_hash_id("msg", payload) \
130- \
131- \
132:**def chunk_id**( \
133-    \*, \
134-    document_id: str, \
135-    source_spans: Sequence[Mapping[str, Any]], \
136-    content_hash: str, \
137-    chunker_id: str, \
138-    chunker_version: str, \
139-    chunk_policy_hash: str, \
140-) -> str: \
141-    validate_hash_id(document_id, expected_prefix="doc") \
142-    if not source_spans: \
143-        raise ValueError("source_spans must be non-empty") \
144-    for value, name in ( \
145-        (content_hash, "content_hash"), \
146-        (chunker_id, "chunker_id"), \
147-        (chunker_version, "chunker_version"), \
148-        (chunk_policy_hash, "chunk_policy_hash"), \
149-    ): \
150-        if not value.strip(): \
151-            raise ValueError(f"{name} must be non-empty") \
152- \
153-    projection = { \
154-        "document_id": document_id, \
155-        "source_spans": list(source_spans), \
156-        "content_hash": content_hash, \
157-        "chunker_id": chunker_id, \
158-        "chunker_version": chunker_version, \
159-        "chunk_policy_hash": chunk_policy_hash, \
160-    } \
161-    return \_hash_id("chk", canonical_json_bytes(projection)) \
162- \
163- \
164:**def embedding_build_id**( \
165-    \*, \
166-    chunk_manifest_hash: str, \
167-    model_id: str, \
168-    model_revision: str | None, \
169-    vector_dimension: int, \
170-    vector_dtype: str, \
171-    embedding_policy_hash: str, \
172-    implementation_id: str, \
173-    implementation_version: str, \
174-) -> str: \
175-    if ( \
176-        isinstance(vector_dimension, bool) \
177-        or not isinstance(vector_dimension, int) \
178-        or vector_dimension <= 0 \
179-    ): \
180-        raise ValueError("vector_dimension must be a positive integer") \
181- \
182-    \_validate_raw_hash(chunk_manifest_hash, field="chunk_manifest_hash") \
183-    \_validate_raw_hash(embedding_policy_hash, field="embedding_policy_hash") \
184- \
185-    projection = { \
186-        "chunk_manifest_hash": chunk_manifest_hash, \
187-        "model_id": model_id, \
188-        "model_revision": model_revision, \
189-        "vector_dimension": vector_dimension, \
190-        "vector_dtype": vector_dtype, \
191-        "embedding_policy_hash": embedding_policy_hash, \
192-        "implementation_id": implementation_id, \
193-        "implementation_version": implementation_version, \
194-    } \
195- \
196-    for key, value in projection.items(): \
197-        if key == "model_revision" or key == "vector_dimension": \
198-            continue \
199-        if not isinstance(value, str) or not value.strip(): \
200-            raise ValueError(f"{key} must be non-empty") \
201- \
202-    return \_hash_id("emb", canonical_json_bytes(projection)) \
203- \
204- \
205- \
206:**def manifest_id**( \
207-    \*, \
208-    manifest_schema_id: str, \
209-    manifest_version: str, \
210-    record_schema_id: str, \
211-    manifest_hash: str, \
212-    input_manifest_refs: Sequence[Mapping[str, Any]], \
213-    policy_hash: str, \
214-) -> str: \
215-    """Return a deterministic identity for a canonical intake manifest.""" \
216-    for name, value in ( \
217-        ("manifest_schema_id", manifest_schema_id), \
218-        ("manifest_version", manifest_version), \
219-        ("record_schema_id", record_schema_id), \
220-    ): \
221-        if not isinstance(value, str) or not value.strip(): \
222-            raise ValueError(f"{name} must be a non-empty string") \
223- \
224-    \_validate_raw_hash(manifest_hash, field="manifest_hash") \
225-    \_validate_raw_hash(policy_hash, field="policy_hash") \
226- \
227-    if isinstance(input_manifest_refs, (str, bytes)) or not isinstance( \
228-        input_manifest_refs, Sequence \
229-    ): \
230-        raise ValueError("input_manifest_refs must be a sequence of references") \
231- \
232-    normalized_refs = [] \
233-    required_fields = {"manifest_family", "manifest_id", "manifest_hash"} \
234- \
235-    for index, reference in enumerate(input_manifest_refs): \
236-        if not isinstance(reference, Mapping): \
237-            raise ValueError(f"input_manifest_refs[{index}] must be a mapping") \
238-        if set(reference) != required_fields: \
239-            raise ValueError( \
240-                f"input_manifest_refs[{index}] must contain exactly " \
241-                "manifest_family, manifest_id, and manifest_hash" \
242-            ) \
243- \
244-        family = reference["manifest_family"] \
245-        upstream_id = reference["manifest_id"] \
246-        upstream_hash = reference["manifest_hash"] \
247- \
248-        if not isinstance(family, str) or not family.strip(): \
249-            raise ValueError( \
250-                f"input_manifest_refs[{index}].manifest_family must be non-empty" \
251-            ) \
252- \
253-        validate_hash_id(upstream_id, expected_prefix="mft") \
254-        \_validate_raw_hash( \
255-            upstream_hash, \
256-            field=f"input_manifest_refs[{index}].manifest_hash", \
257-        ) \
258- \
259-        normalized_refs.append({ \
260-            "manifest_family": family, \
261-            "manifest_id": upstream_id, \
262-            "manifest_hash": upstream_hash, \
263-        }) \
264- \
265-    normalized_refs.sort( \
266-        key=lambda ref: ( \
267-            ref["manifest_family"], \
268-            ref["manifest_id"], \
269-            ref["manifest_hash"], \
270-        ) \
271-    ) \
272- \
273-    if len({ \
274-        (ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]) \
275-        for ref in normalized_refs \
276-    }) != len(normalized_refs): \
277-        raise ValueError("input_manifest_refs must not contain duplicates") \
278- \
279-    projection = { \
280-        "manifest_schema_id": manifest_schema_id, \
281-        "manifest_version": manifest_version, \
282-        "record_schema_id": record_schema_id, \
283-        "manifest_hash": manifest_hash, \
284-        "input_manifest_refs": normalized_refs, \
285-        "policy_hash": policy_hash, \
286-    } \
287- \
288-    return \_hash_id("mft", canonical_json_bytes(projection)) \
289- \
290-def new_artifact_id() -> str: \
291-    return f"art\_{uuid.uuid4().hex}" \
292- \
293- \
294-def validate_hash_id(value: str, \*, expected_prefix: str | None = None) -> str: \
295-    match = \_HASH_ID_RE.fullmatch(value) \
296-    if not match: \
297-        raise ValueError(f"Invalid canonical hash ID: {value!r}") \
298-    if expected_prefix is not None and match.group(1) != expected_prefix: \
299-        raise ValueError(f"Expected {expected_prefix}\_ ID, got {value!r}") \
300-    return value \
301- \
302- \
303-def validate_artifact_id(value: str) -> str: \
304-    if not \_ARTIFACT_ID_RE.fullmatch(value): \
305-        raise ValueError(f"Invalid artifact ID: {value!r}") \
306-    return value \
\=== MANIFEST METADATA SCHEMA === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "$id": "cics.manifest_metadata.v1", \
&#x20; "title": "CICS Manifest Metadata v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "manifest_id": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^mft\_[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "manifest_schema_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "manifest_version": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "record_schema_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "record_count": { \
&#x20;     "type": "integer", \
&#x20;     "minimum": 0 \
&#x20;   }, \
&#x20;   "manifest_hash": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^[a-f0-9]{64}$" \
&#x20;   }, \
&#x20;   "created_at_utc": { \
&#x20;     "type": "string", \
&#x20;     "format": "date-time" \
&#x20;   }, \
&#x20;   "producer_id": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "producer_version": { \
&#x20;     "type": "string", \
&#x20;     "minLength": 1 \
&#x20;   }, \
&#x20;   "input_manifest_refs": { \
&#x20;     "type": "array", \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "properties": { \
&#x20;         "manifest_family": { \
&#x20;           "type": "string", \
&#x20;           "minLength": 1 \
&#x20;         }, \
&#x20;         "manifest_id": { \
&#x20;           "type": "string", \
&#x20;           "pattern": "^mft\_[a-f0-9]{64}$" \
&#x20;         }, \
&#x20;         "manifest_hash": { \
&#x20;           "type": "string", \
&#x20;           "pattern": "^[a-f0-9]{64}$" \
&#x20;         } \
&#x20;       }, \
&#x20;       "required": [ \
&#x20;         "manifest_family", \
&#x20;         "manifest_id", \
&#x20;         "manifest_hash" \
&#x20;       ], \
&#x20;       "additionalProperties": false \
&#x20;     }, \
&#x20;     "uniqueItems": true \
&#x20;   }, \
&#x20;   "policy_hash": { \
&#x20;     "type": "string", \
&#x20;     "pattern": "^[a-f0-9]{64}$" \
&#x20;   } \
&#x20; }, \
&#x20; "required": [ \
&#x20;   "manifest_id", \
&#x20;   "manifest_schema_id", \
&#x20;   "manifest_version", \
&#x20;   "record_schema_id", \
&#x20;   "record_count", \
&#x20;   "manifest_hash", \
&#x20;   "created_at_utc", \
&#x20;   "producer_id", \
&#x20;   "producer_version", \
&#x20;   "input_manifest_refs", \
&#x20;   "policy_hash" \
&#x20; ], \
&#x20; "additionalProperties": false \
} \
\=== CHUNK RECORD SCHEMA === \
{ \
&#x20; "$schema": "[https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)", \
&#x20; "title": "CICS Chunk Record v1", \
&#x20; "type": "object", \
&#x20; "properties": { \
&#x20;   "schema_id": {"const": "cics.chunk_record.v1"}, \
&#x20;   "schema_version": {"const": 1}, \
&#x20;   "chunk_id": {"type": "string", "pattern": "^chk\_[a-f0-9]{64}$"}, \
&#x20;   "document_id": {"type": "string", "pattern": "^doc\_[a-f0-9]{64}$"}, \
&#x20;   "chunk_ordinal": {"type": "integer", "minimum": 0}, \
&#x20;   "source_spans": { \
&#x20;     "type": "array", \
&#x20;     "minItems": 1, \
&#x20;     "items": { \
&#x20;       "type": "object", \
&#x20;       "required": ["message_id", "start_offset", "end_offset"], \
&#x20;       "properties": { \
&#x20;         "message_id": {"type": "string", "pattern": "^msg\_[a-f0-9]{64}$"}, \
&#x20;         "start_offset": {"type": "integer", "minimum": 0}, \
&#x20;         "end_offset": {"type": "integer", "minimum": 0} \
&#x20;       }, \
&#x20;       "additionalProperties": false \
&#x20;     } \
&#x20;   }, \
&#x20;   "content": {"type": "string"}, \
&#x20;   "content_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "chunker_id": {"type": "string", "minLength": 1}, \
&#x20;   "chunker_version": {"type": "string", "minLength": 1}, \
&#x20;   "chunk_policy_hash": {"type": "string", "pattern": "^[a-f0-9]{64}$"}, \
&#x20;   "source_id": {"type": "string", "pattern": "^src\_[a-f0-9]{64}$"}, \
&#x20;   "language": {"type": "string", "minLength": 1}, \
&#x20;   "section": {"type": "string", "minLength": 1}, \
&#x20;   "entity_refs": {"type": "array", "items": {"type": "string", "pattern": "^ent\_[a-z0-9][a-z0-9.\_-]\*$"}, "uniqueItems": true}, \
&#x20;   "token_count": {"type": "integer", "minimum": 0}, \
&#x20;   "character_count": {"type": "integer", "minimum": 0}, \
&#x20;   "metadata": {"type": "object", "additionalProperties": true} \
&#x20; }, \
&#x20; "required": ["schema_id", "schema_version", "chunk_id", "document_id", "chunk_ordinal", "source_spans", "content", "content_hash", "chunker_id", "chunker\_\
version", "chunk_policy_hash"], \
&#x20; "additionalProperties": false \
} \
\=== CONFIG EXAMPLES === \
./pyproject.toml \
./config/examples/cics.example.toml\
&#x20;\
&#x20;

## Assistant

The existing `manifest_id()` helper is specifically designed for canonical manifests with upstream references and a policy hash. Rather than inventing a second identity algorithm, the chunk manifest should use that established projection with three explicit input references:

- `sources`
- `documents`
- `messages`

The chunk-specific metadata can retain the contract’s named hash fields while also carrying the upstream IDs needed to reproduce and validate identity. I’ll inspect the schema registry and example TOML before making the coordinated changes.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== SCHEMA REGISTRY ===' && sed -n '1,280p' src/cics/schemas.py && printf '%s\n' '=== EXAMPLE TOML ===' && cat config/examples/cics.example.toml && printf '%s\n' '=== IDENTITY MODULE TOP ===' && sed -n '1,125p' src/cics/provenance/identity.py && printf '%s\n' '=== MANIFEST TESTS ===' && sed -n '1,320p' tests/unit/test_manifest.py
```

## User

=== SCHEMA REGISTRY ===
"""Shared loading and validation for canonical CICS JSON schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


SCHEMA_FILES = {
    "source": "source_record_v1.json",
    "document": "document_record_v1.json",
    "message": "message_record_v1.json",
    "conversation_graph": "conversation_graph_record_v1.json",
    "graph_node": "graph_node_record_v1.json",
    "graph_edge": "graph_edge_record_v1.json",
    "chunk": "chunk_record_v1.json",
    "embedding_manifest": "embedding_manifest_record_v1.json",
    "vector_payload": "vector_payload_v1.json",
    "artifact_metadata": "artifact_metadata_v1.json",
    "artifact_event": "artifact_event_v1.json",
    "entity": "entity_v1.json",
    "manifest_metadata": "manifest_metadata_v1.json",
}


class SchemaValidationError(ValueError):
    """Raised when a record does not satisfy its canonical JSON schema."""


def default_schema_root() -> Path:
    """Return the repository's canonical schemas directory."""
    return Path(__file__).resolve().parents[2] / "schemas"


def load_validators(
    schema_root: str | Path | None = None,
    *,
    names: Iterable[str] | None = None,
) -> dict[str, Draft202012Validator]:
    """Load and compile selected canonical schemas.

    An explicit schema root supports isolated tests and controlled schema
    directories. If names is omitted, all registered schemas are loaded.
    """
    root = Path(schema_root) if schema_root is not None else default_schema_root()
    selected = tuple(SCHEMA_FILES if names is None else names)
    unknown = sorted(set(selected) - SCHEMA_FILES.keys())
    if unknown:
        raise KeyError(f"Unknown CICS schema names: {unknown}")

    validators: dict[str, Draft202012Validator] = {}
    for name in selected:
        schema_path = root / SCHEMA_FILES[name]
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )
    return validators


def validate_record(
    validator: Draft202012Validator,
    record: dict[str, Any],
    label: str = "record",
) -> None:
    """Validate one record and report all errors in deterministic path order."""
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{label}{list(error.path)}: {error.message}" for error in errors
        )
        raise SchemaValidationError(details)
=== EXAMPLE TOML ===
# Safe example only. Real deployment configuration may live outside Git.
# Relative paths resolve against the directory containing the selected TOML file.

[paths]
data_root = "../../data"
runtime_root = "../../runtime"

[artifacts]
staging_root = "../../runtime/artifacts/staging"
committed_root = "../../runtime/artifacts/committed"

[corpus]
manifests_root = "../../runtime/manifests"

[chunking]
chunker_id = "cics.chat_chunker"
chunker_version = "1"

[embeddings]
model_id = "nomic-ai/nomic-embed-text-v1.5"
vector_dimension = 768
vector_dtype = "float32"
device = "cpu"
normalize = false

[vector_store]
provider = "qdrant"
host = "127.0.0.1"
port = 6333
collection_logical_name = "chat_rag"
distance_metric = "cosine"

[registry]
policy_path = "../../config/registry_policy.json"

[runtime]
checkpoint_root = "../../runtime/checkpoints"
log_root = "../../runtime/logs"
=== IDENTITY MODULE TOP ===
from __future__ import annotations

import re
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from .hashing import HASH_HEX_LENGTH, blake3_hex, canonical_json_bytes


_HASH_ID_PREFIXES = {"src", "doc", "node", "edge", "msg", "chk", "emb", "mft"}
_HASH_ID_RE = re.compile(r"^(src|doc|node|edge|msg|chk|emb|mft)_[a-f0-9]{64}$")
_ARTIFACT_ID_RE = re.compile(r"^art_[a-f0-9]{32}$")
_ENTITY_ID_RE = re.compile(r"^ent_[a-z0-9][a-z0-9._-]*$")

_RAW_HASH_RE = re.compile(rf"^[a-f0-9]{{{HASH_HEX_LENGTH}}}$")


def _validate_raw_hash(value: str, *, field: str) -> None:
    if not isinstance(value, str) or not _RAW_HASH_RE.fullmatch(value):
        raise ValueError(
            f"{field} must be a {HASH_HEX_LENGTH}-character lowercase hex hash"
        )



def _hash_id(prefix: str, payload: bytes) -> str:
    if prefix not in _HASH_ID_PREFIXES:
        raise ValueError(f"Unsupported hash ID prefix: {prefix}")
    return f"{prefix}_{blake3_hex(payload)}"


def source_id(source_format: str, exact_source_bytes: bytes) -> str:
    if not source_format.strip():
        raise ValueError("source_format must be non-empty")
    return _hash_id("src", source_format.encode("utf-8") + b"\0" + exact_source_bytes)


def document_id_from_native(
    source_format: str,
    native_object_type: str,
    native_document_id: str,
) -> str:
    parts = (source_format, native_object_type, native_document_id)
    if any(not part.strip() for part in parts):
        raise ValueError("Native document identity fields must be non-empty")
    payload = b"\0".join(part.encode("utf-8") for part in parts)
    return _hash_id("doc", payload)


def document_id_from_fingerprint(
    source_format: str,
    canonicalization_version: str,
    canonical_document: Mapping[str, Any] | Sequence[Any],
) -> str:
    if not source_format.strip() or not canonicalization_version.strip():
        raise ValueError("source_format and canonicalization_version must be non-empty")
    payload = (
        source_format.encode("utf-8")
        + b"\0"
        + canonicalization_version.encode("utf-8")
        + b"\0"
        + canonical_json_bytes(canonical_document)
    )
    return _hash_id("doc", payload)

def node_id(document_id: str, native_node_id: str) -> str:
    """Return a deterministic identity for a graph node within a document."""
    validate_hash_id(document_id, expected_prefix="doc")

    if not isinstance(native_node_id, str) or not native_node_id.strip():
        raise ValueError("native_node_id must be a non-empty string")

    payload = (
        document_id.encode("ascii")
        + b"\0"
        + native_node_id.encode("utf-8")
    )
    return _hash_id("node", payload)



def edge_id(
    document_id: str,
    *,
    relationship_type: str,
    source_native_node_id: str,
    target_native_node_id: str,
    source_locator: Mapping[str, Any],
    edge_ordinal: int,
    native_edge_id: str | None = None,
) -> str:
    """Return a deterministic, document-scoped identity for a graph edge."""
    validate_hash_id(document_id, expected_prefix="doc")
    required = {
        "relationship_type": relationship_type,
        "source_native_node_id": source_native_node_id,
        "target_native_node_id": target_native_node_id,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if not isinstance(source_locator, Mapping) or not source_locator:
        raise ValueError("source_locator must be a non-empty mapping")
    if isinstance(edge_ordinal, bool) or not isinstance(edge_ordinal, int) or edge_ordinal < 0:
        raise ValueError("edge_ordinal must be a non-negative integer")

    if native_edge_id is not None:
        if not isinstance(native_edge_id, str) or not native_edge_id.strip():
            raise ValueError("native_edge_id must be a non-empty string when provided")
        projection = {"native_edge_id": native_edge_id}
    else:
        projection = {
            "relationship_type": relationship_type,
            "source_native_node_id": source_native_node_id,
            "target_native_node_id": target_native_node_id,
            "source_locator": dict(source_locator),
        }

    payload = document_id.encode("ascii") + b"\0" + canonical_json_bytes(projection)
    return _hash_id("edge", payload)


def message_id(document_id: str, native_or_deterministic_locator: str) -> str:
    validate_hash_id(document_id, expected_prefix="doc")
=== MANIFEST TESTS ===
import json

import pytest

from cics.corpus.manifest import (
    ManifestValidationError,
    manifest_hash,
    serialize_manifest_records,
    validate_manifest,
)
from cics.provenance import manifest_id


def source_record():
    return {
        "schema_id": "cics.source_record.v1",
        "schema_version": 1,
        "source_id": "src_" + "a" * 64,
        "source_format": "chatgpt_export",
        "content_hash": "b" * 64,
        "byte_length": 12,
    }


def metadata_for(data):
    digest = manifest_hash(data)
    fields = {
        "manifest_schema_id": "cics.sources_manifest.v1",
        "manifest_version": "1",
        "record_schema_id": "cics.source_record.v1",
        "manifest_hash": digest,
        "input_manifest_refs": [],
        "policy_hash": "c" * 64,
    }
    return {
        "manifest_id": manifest_id(**fields),
        "manifest_schema_id": fields["manifest_schema_id"],
        "manifest_version": "1",
        "record_schema_id": fields["record_schema_id"],
        "record_count": 1,
        "manifest_hash": digest,
        "created_at_utc": "2026-11-29T12:00:00Z",
        "producer_id": "cics",
        "producer_version": "1.0.0",
        "input_manifest_refs": [],
        "policy_hash": fields["policy_hash"],
    }


def test_jsonl_serialization_uses_schema_order_and_one_newline():
    data = serialize_manifest_records([source_record()], "sources")
    assert data.startswith(b'{"schema_id":"cics.source_record.v1"')
    assert data.endswith(b"\n")
    assert not data.endswith(b"\n\n")
    assert data.count(b"\n") == 1


def test_jsonl_serialization_preserves_unicode_and_record_order():
    first = source_record()
    first["observed_name"] = "café"
    second = source_record()
    second["source_id"] = "src_" + "d" * 64
    data = serialize_manifest_records([first, second], "sources")
    assert "café".encode() in data
    assert data.index(first["source_id"].encode()) < data.index(
        second["source_id"].encode()
    )
    assert data.count(b"\n") == 2


def test_jsonl_serialization_is_deterministic_for_nested_object_keys():
    record = source_record()
    record["registration_notes"] = "note"
    first = serialize_manifest_records([record], "sources")
    second = serialize_manifest_records([dict(reversed(list(record.items())))], "sources")
    assert first == second


def test_jsonl_serializer_rejects_invalid_record():
    record = source_record()
    record["unknown"] = "not allowed"
    with pytest.raises(ManifestValidationError):
        serialize_manifest_records([record], "sources")


def test_empty_manifest_is_empty_bytes():
    assert serialize_manifest_records([], "sources") == b""


def test_manifest_hash_uses_exact_bytes():
    assert manifest_hash(b'{"a":1}\n') != manifest_hash(b'{ "a": 1 }\n')


def test_validate_manifest_accepts_matching_sidecar_and_bytes():
    data = serialize_manifest_records([source_record()], "sources")
    validate_manifest(metadata_for(data), data, "sources")


@pytest.mark.parametrize("separator", [b"\\r\\n", b"\\xe2\\x80\\xa8"])
def test_validate_manifest_rejects_non_lf_record_separators(separator):
    data = serialize_manifest_records([source_record()], "sources")
    metadata = metadata_for(data)
    malformed = data[:-1] + separator
    metadata["manifest_hash"] = manifest_hash(malformed)
    metadata["manifest_id"] = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version=metadata["manifest_version"],
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=[],
        policy_hash=metadata["policy_hash"],
    )
    with pytest.raises(ManifestValidationError, match="LF"):
        validate_manifest(metadata, malformed, "sources")


@pytest.mark.parametrize("mutation", ["hash", "count", "id", "noncanonical"])
def test_validate_manifest_rejects_integrity_mismatch(mutation):
    data = serialize_manifest_records([source_record()], "sources")
    metadata = metadata_for(data)
    if mutation == "hash":
        metadata["manifest_hash"] = "d" * 64
    elif mutation == "count":
        metadata["record_count"] = 2
    elif mutation == "id":
        metadata["manifest_id"] = "mft_" + "e" * 64
    else:
        data = data.replace(b',', b', ')
    with pytest.raises(ManifestValidationError):
        validate_manifest(metadata, data, "sources")


def lineage_metadata(family, refs):
    from cics.corpus.manifest import MANIFEST_FAMILIES

    schema_name, manifest_schema_id = MANIFEST_FAMILIES[family]
    record_schema_id = {
        "source": "cics.source_record.v1",
        "document": "cics.document_record.v1",
        "message": "cics.message_record.v1",
        "conversation_graph": "cics.conversation_graph_record.v1",
        "graph_node": "cics.graph_node_record.v1",
        "graph_edge": "cics.graph_edge_record.v1",
    }[schema_name]
    refs = sorted(
        refs,
        key=lambda ref: (
            ref["manifest_family"], ref["manifest_id"], ref["manifest_hash"]
        ),
    )
    digest = manifest_hash(b"")
    fields = {
        "manifest_schema_id": manifest_schema_id,
        "manifest_version": "1",
        "record_schema_id": record_schema_id,
        "manifest_hash": digest,
        "input_manifest_refs": refs,
        "policy_hash": "c" * 64,
    }
    return {
        "manifest_id": manifest_id(**fields),
        "manifest_schema_id": manifest_schema_id,
        "manifest_version": "1",
        "record_schema_id": record_schema_id,
        "record_count": 0,
        "manifest_hash": digest,
        "created_at_utc": "2026-11-29T12:00:00Z",
        "producer_id": "cics",
        "producer_version": "1.0.0",
        "input_manifest_refs": refs,
        "policy_hash": fields["policy_hash"],
    }


def lineage_ref(family, suffix):
    return {
        "manifest_family": family,
        "manifest_id": "mft_" + suffix * 64,
        "manifest_hash": suffix * 64,
    }


@pytest.mark.parametrize(
    ("family", "required"),
    [
        ("sources", ()),
        ("documents", ("sources",)),
        ("messages", ("documents",)),
        ("conversation_graphs", ("documents",)),
        ("graph_nodes", ("documents", "conversation_graphs")),
        ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")),
    ],
)
def test_manifest_accepts_exact_required_lineage(family, required):
    refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)]
    metadata = lineage_metadata(family, refs)
    validate_manifest(metadata, b"", family)


@pytest.mark.parametrize(
    ("family", "required"),
    [
        ("documents", ("sources",)),
        ("messages", ("documents",)),
        ("conversation_graphs", ("documents",)),
        ("graph_nodes", ("documents", "conversation_graphs")),
        ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")),
    ],
)
def test_manifest_rejects_missing_required_lineage(family, required):
    refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required[:-1])]
    metadata = lineage_metadata(family, refs)
    with pytest.raises(ManifestValidationError, match="requires upstream families"):
        validate_manifest(metadata, b"", family)


@pytest.mark.parametrize(
    ("family", "required"),
    [
        ("documents", ("sources",)),
        ("messages", ("documents",)),
        ("conversation_graphs", ("documents",)),
        ("graph_nodes", ("documents", "conversation_graphs")),
        ("graph_edges", ("documents", "conversation_graphs", "graph_nodes")),
    ],
)
def test_manifest_rejects_unexpected_lineage(family, required):
    refs = [lineage_ref(name, chr(97 + index)) for index, name in enumerate(required)]
    unexpected = "messages" if "messages" not in required else "sources"
    refs.append(lineage_ref(unexpected, "f"))
    metadata = lineage_metadata(family, refs)
    with pytest.raises(ManifestValidationError, match="requires upstream families"):
        validate_manifest(metadata, b"", family)


def test_manifest_rejects_duplicate_upstream_family():
    refs = [
        lineage_ref("documents", "a"),
        lineage_ref("documents", "b"),
    ]
    metadata = lineage_metadata("messages", refs)
    with pytest.raises(ManifestValidationError, match="one reference per upstream family"):
        validate_manifest(metadata, b"", "messages")


def test_validate_manifest_rejects_source_lineage():
    data = serialize_manifest_records([source_record()], "sources")
    metadata = metadata_for(data)
    ref = {
        "manifest_family": "documents",
        "manifest_id": "mft_" + "d" * 64,
        "manifest_hash": "e" * 64,
    }
    metadata["input_manifest_refs"] = [ref]
    metadata["manifest_id"] = manifest_id(
        manifest_schema_id=metadata["manifest_schema_id"],
        manifest_version="1",
        record_schema_id=metadata["record_schema_id"],
        manifest_hash=metadata["manifest_hash"],
        input_manifest_refs=[ref],
        policy_hash=metadata["policy_hash"],
    )
    with pytest.raises(ManifestValidationError, match="sources manifest requires upstream families"):
        validate_manifest(metadata, data, "sources")

## Assistant

One important correction from the helper review: the existing generic `manifest_id()` includes the manifest’s own content hash in its identity projection. The chunk-manifest contract instead describes identity as a function of upstream manifest identities/hashes and chunking policy. I will keep the generic intake-manifest behavior unchanged and add a dedicated `chunk_manifest_id()` helper so chunk identity follows its own contract rather than inheriting an unintended dependency on output serialization.

I need the existing identity-test patterns and documentation context before adding that specialized helper.

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && printf '%s\n' '=== IDENTITY TESTS ===' && sed -n '1,360p' tests/unit/test_identity.py && printf '%s\n' '=== PROVENANCE EXPORTS ===' && cat src/cics/provenance/__init__.py && printf '%s\n' '=== SCHEMA REGISTRY TESTS ===' && sed -n '1,300p' tests/unit/test_schema_registry.py && printf '%s\n' '=== CHUNK MANIFEST CONTRACT ===' && sed -n '450,525p' docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

## User

=== IDENTITY TESTS ===
import re

import pytest

from cics.provenance import (
    chunk_id,
    document_id_from_native,
    edge_id,
    embedding_build_id,
    message_id,
    new_artifact_id,
    node_id,
    source_id,
    validate_entity_id,
    validate_hash_id,
)
from cics.provenance.hashing import blake3_hex
from cics.provenance.identity import manifest_id



def test_source_identity_depends_on_format_and_exact_bytes() -> None:
    payload = b'{"conversation":"same bytes"}'
    first = source_id("chatgpt_export_json", payload)
    second = source_id("chatgpt_export_json", payload)
    different_format = source_id("other_json", payload)

    assert first == second
    assert first != different_format
    assert re.fullmatch(r"src_[a-f0-9]{64}", first)


def test_native_document_identity_is_location_independent() -> None:
    first = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    second = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")

    assert first == second
    assert re.fullmatch(r"doc_[a-f0-9]{64}", first)


def test_graph_node_identity_is_stable_and_document_scoped() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")

    first = node_id(doc, "native-node-1")

    assert first == node_id(doc, "native-node-1")
    assert first != node_id(doc, "native-node-2")
    assert first != node_id(other_doc, "native-node-1")
    assert re.fullmatch(r"node_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="node") == first



def test_graph_edge_identity_is_stable_and_document_scoped() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    other_doc = document_id_from_native("chatgpt_export_json", "conversation", "xyz-789")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "native-parent/children/0"},
        "edge_ordinal": 0,
    }

    first = edge_id(doc, **arguments)

    assert first == edge_id(doc, **arguments)
    assert first != edge_id(other_doc, **arguments)
    assert re.fullmatch(r"edge_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="edge") == first


def test_native_graph_edge_identity_survives_endpoint_resolution() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"},
        "edge_ordinal": 0,
        "native_edge_id": "native-edge-7",
    }

    assert edge_id(doc, **arguments) == edge_id(
        doc,
        **{**arguments, "source_locator": {"locator_type": "other", "value": "moved"}, "edge_ordinal": 9},
    )


def test_fallback_graph_edge_identity_binds_relationship_and_locator() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    arguments = {
        "relationship_type": "parent_child",
        "source_native_node_id": "native-parent",
        "target_native_node_id": "native-child",
        "source_locator": {"locator_type": "mapping_edge", "value": "edge/0"},
        "edge_ordinal": 0,
    }

    first = edge_id(doc, **arguments)

    # Source order is preserved in the record, but is not part of edge identity.
    assert first == edge_id(doc, **{**arguments, "edge_ordinal": 1})
    assert first != edge_id(
        doc,
        **{
            **arguments,
            "source_locator": {"locator_type": "mapping_edge", "value": "edge/1"},
        },
    )
    assert first != edge_id(doc, **{**arguments, "relationship_type": "alternate"})



def test_graph_node_and_message_identities_are_distinct() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    native_id = "same-native-id"

    assert node_id(doc, native_id) != message_id(doc, native_id)


@pytest.mark.parametrize("invalid", ["", "   ", None, 123])
def test_graph_node_identity_rejects_invalid_native_ids(invalid: object) -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")

    with pytest.raises(ValueError):
        node_id(doc, invalid)


def test_graph_node_identity_rejects_non_document_identity() -> None:
    with pytest.raises(ValueError):
        node_id("msg_" + "0" * 64, "native-node-1")


def test_chunk_identity_binds_span_order_and_policy() -> None:
    doc = document_id_from_native("chatgpt_export_json", "conversation", "abc-123")
    msg1 = message_id(doc, "node-a")
    msg2 = message_id(doc, "node-b")
    content_hash = blake3_hex(b"hello world")
    policy_hash = blake3_hex(b"chunk policy")

    first = chunk_id(
        document_id=doc,
        source_spans=[
            {"message_id": msg1, "start_offset": 0, "end_offset": 5},
            {"message_id": msg2, "start_offset": 0, "end_offset": 5},
        ],
        content_hash=content_hash,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        chunk_policy_hash=policy_hash,
    )
    reordered = chunk_id(
        document_id=doc,
        source_spans=[
            {"message_id": msg2, "start_offset": 0, "end_offset": 5},
            {"message_id": msg1, "start_offset": 0, "end_offset": 5},
        ],
        content_hash=content_hash,
        chunker_id="cics.chat_chunker",
        chunker_version="1",
        chunk_policy_hash=policy_hash,
    )

    assert first != reordered
    assert re.fullmatch(r"chk_[a-f0-9]{64}", first)


def test_artifact_ids_are_assigned_and_namespaced() -> None:
    first = new_artifact_id()
    second = new_artifact_id()

    assert first != second
    assert re.fullmatch(r"art_[a-f0-9]{32}", first)


def test_entity_ids_are_declared_stable_keys() -> None:
    assert validate_entity_id("ent_project_cics") == "ent_project_cics"


def test_embedding_build_identity_binds_dtype() -> None:
    arguments = {
        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
        "model_id": "test-model",
        "model_revision": "revision-1",
        "vector_dimension": 1024,
        "vector_dtype": "float32",
        "embedding_policy_hash": blake3_hex(b"embedding policy"),
        "implementation_id": "cics.embedding",
        "implementation_version": "1",
    }

    float32_id = embedding_build_id(**arguments)
    repeated_id = embedding_build_id(**arguments)
    float64_id = embedding_build_id(
        **{**arguments, "vector_dtype": "float64"}
    )

    assert float32_id == repeated_id
    assert float32_id != float64_id
    assert re.fullmatch(r"emb_[a-f0-9]{64}", float32_id)

@pytest.mark.parametrize(
    "field",
    ["chunk_manifest_hash", "embedding_policy_hash"],
)
@pytest.mark.parametrize(
    "invalid_hash",
    [
        "",
        "a" * 63,
        "a" * 65,
        "A" * 64,
        "g" * 64,
        "emb_" + "a" * 64,
        None,
    ],
)
def test_embedding_build_identity_rejects_malformed_hashes(
    field: str,
    invalid_hash: object,
) -> None:
    arguments = {
        "chunk_manifest_hash": blake3_hex(b"chunk manifest"),
        "model_id": "test-model",
        "model_revision": "revision-1",
        "vector_dimension": 1024,
        "vector_dtype": "float32",
        "embedding_policy_hash": blake3_hex(b"embedding policy"),
        "implementation_id": "cics.embedding",
        "implementation_version": "1",
    }
    arguments[field] = invalid_hash

    with pytest.raises(ValueError):
        embedding_build_id(**arguments)


def test_manifest_identity_is_deterministic_and_namespaced() -> None:
    arguments = {
        "manifest_schema_id": "cics.sources_manifest",
        "manifest_version": "1",
        "record_schema_id": "source_record_v1",
        "manifest_hash": blake3_hex(b"canonical manifest bytes"),
        "input_manifest_refs": [],
        "policy_hash": blake3_hex(b"intake policy"),
    }

    first = manifest_id(**arguments)

    assert first == manifest_id(**arguments)
    assert re.fullmatch(r"mft_[a-f0-9]{64}", first)
    assert validate_hash_id(first, expected_prefix="mft") == first


def test_manifest_identity_sorts_upstream_references() -> None:
    ref_a = {
        "manifest_family": "documents",
        "manifest_id": "mft_" + "a" * 64,
        "manifest_hash": blake3_hex(b"documents"),
    }
    ref_b = {
        "manifest_family": "sources",
        "manifest_id": "mft_" + "b" * 64,
        "manifest_hash": blake3_hex(b"sources"),
    }
    arguments = {
        "manifest_schema_id": "cics.messages_manifest",
        "manifest_version": "1",
        "record_schema_id": "message_record_v1",
        "manifest_hash": blake3_hex(b"messages"),
        "input_manifest_refs": [ref_a, ref_b],
        "policy_hash": blake3_hex(b"policy"),
    }

    assert manifest_id(**arguments) == manifest_id(
        **{**arguments, "input_manifest_refs": [ref_b, ref_a]}
    )


def test_manifest_identity_changes_with_lineage_or_policy() -> None:
    base = {
        "manifest_schema_id": "cics.messages_manifest",
        "manifest_version": "1",
        "record_schema_id": "message_record_v1",
        "manifest_hash": blake3_hex(b"messages"),
        "input_manifest_refs": [],
        "policy_hash": blake3_hex(b"policy"),
    }

    original = manifest_id(**base)
    changed_policy = manifest_id(
        **{**base, "policy_hash": blake3_hex(b"different policy")}
    )
    changed_lineage = manifest_id(
        **{
            **base,
            "input_manifest_refs": [{
                "manifest_family": "documents",
                "manifest_id": "mft_" + "a" * 64,
                "manifest_hash": blake3_hex(b"documents"),
            }],
        }
    )

    assert original != changed_policy
    assert original != changed_lineage


@pytest.mark.parametrize(
    "references",
    [
        [{"manifest_family": "sources", "manifest_id": "bad", "manifest_hash": "a" * 64}],
        [{"manifest_family": "", "manifest_id": "mft_" + "a" * 64, "manifest_hash": "a" * 64}],
        [{"manifest_family": "sources", "manifest_id": "mft_" + "a" * 64, "manifest_hash": "bad"}],
        [{"manifest_family": "sources", "manifest_id": "mft_" + "a" * 64}],
    ],
)
def test_manifest_identity_rejects_malformed_upstream_references(references) -> None:
    with pytest.raises(ValueError):
        manifest_id(
            manifest_schema_id="cics.messages_manifest",
            manifest_version="1",
            record_schema_id="message_record_v1",
            manifest_hash=blake3_hex(b"messages"),
            input_manifest_refs=references,
            policy_hash=blake3_hex(b"policy"),
        )
=== PROVENANCE EXPORTS ===
from .hashing import blake3_hex, canonical_json_bytes, hash_canonical_json, hash_file
from .identity import (
    chunk_id,
    document_id_from_fingerprint,
    document_id_from_native,
    edge_id,
    embedding_build_id,
    message_id,
    manifest_id,
    new_artifact_id,
    node_id,
    source_id,
    validate_artifact_id,
    validate_entity_id,
    validate_hash_id,
)

__all__ = [
    "blake3_hex",
    "canonical_json_bytes",
    "chunk_id",
    "document_id_from_fingerprint",
    "document_id_from_native",
    "edge_id",
    "embedding_build_id",
    "hash_canonical_json",
    "hash_file",
    "message_id",
    "manifest_id",
    "new_artifact_id",
    "node_id",
    "source_id",
    "validate_artifact_id",
    "validate_entity_id",
    "validate_hash_id",
]
=== SCHEMA REGISTRY TESTS ===
import json
import shutil
from pathlib import Path

import pytest

from cics.schemas import (
    SCHEMA_FILES,
    SchemaValidationError,
    load_validators,
    validate_record,
)


SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"


def test_load_validators_loads_all_registered_schemas() -> None:
    validators = load_validators()

    assert set(validators) == set(SCHEMA_FILES)
    assert len(validators) == 13


def test_load_validators_supports_custom_schema_root(tmp_path: Path) -> None:
    shutil.copy2(
        SCHEMA_ROOT / SCHEMA_FILES["source"],
        tmp_path / SCHEMA_FILES["source"],
    )

    validators = load_validators(tmp_path, names=("source",))

    assert set(validators) == {"source"}


def test_load_validators_rejects_unknown_schema_names() -> None:
    with pytest.raises(KeyError, match="Unknown CICS schema names"):
        load_validators(names=("not_registered",))


def test_validate_record_enforces_datetime_format() -> None:
    validator = load_validators(names=("artifact_metadata",))[
        "artifact_metadata"
    ]
    record = {
        "schema_id": "cics.artifact_metadata.v1",
        "schema_version": 1,
        "artifact_id": "art_" + "a" * 32,
        "status": "STAGED",
        "content_hash": "a" * 64,
        "created_at_utc": "not-a-date",
        "created_by": "registry-test",
        "current_revision": 1,
    }

    with pytest.raises(SchemaValidationError, match="created_at_utc"):
        validate_record(validator, record, "artifact")
=== CHUNK MANIFEST CONTRACT ===

- `chunk_id` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash.
- `chunk_ordinal` is a deterministic position inside one document build and is not identity.
- `content` is canonical retrieval/embedding text for the chunk.
- `section`, `language`, and `entity_refs` are descriptive/classification metadata and may not replace source provenance.

### Historical correction

The recovered R2 filename format:

```text
<stem>__<sourceid>__<language>_chunk_<index>.txt
```

is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative.

## 11. Chunk manifest

Canonical chunk output is represented by:

```text
chunks_manifest.jsonl
chunks_manifest.meta.json
```

The metadata record requires:

```text
manifest_id
manifest_hash
record_count
record_schema_id
source_manifest_hash
document_manifest_hash
message_manifest_hash
chunker_id
chunker_version
chunk_policy_hash
created_at_utc
```

`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.

A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.

## 12. `embedding_manifest_record_v1`

The embedding manifest binds array rows to canonical chunk identity.

### Required fields

```text
schema_id
schema_version
embedding_build_id
row_index
chunk_id
vector_dimension
vector_dtype
model_id
embedding_policy_hash
```

### Optional fields

```text
model_revision
vector_content_hash
metadata
```

### Semantics

- `row_index` is zero-based and unique within one embedding build.
- `chunk_id` is the canonical identity of the exact chunk represented by that row.
- `vector_dimension` and `vector_dtype` must agree with the physical matrix.

## Assistant

The identity tests confirm we can add a dedicated helper without changing existing intake-manifest IDs. The chunk-manifest identity will bind exactly three upstream manifest references—sources, documents, and messages—and the chunking policy. Its output JSONL hash will be validated separately against the metadata.

I’m starting with the config change as an isolated step. It will update the model, strict loader, example TOML, and config tests together; no existing manifest or parser behavior will be touched in this step.Run this single guarded edit command:

```bash
cd /run/media/deck/blAIne-476GB-SAM/blAIne/repositories/chat_intelligence_and_continuity_system && python - <<'PY'
from pathlib import Path

changes = {
    "src/cics/config/models.py": [
        (
            "class ChunkingConfig:\n    chunker_id: str\n    chunker_version: str\n",
            "class ChunkingConfig:\n"
            "    chunker_id: str\n"
            "    chunker_version: str\n"
            "    max_chunk_codepoints: int\n"
            "    max_overlap_codepoints: int\n",
        ),
        (
            '            "chunker_version": self.chunking.chunker_version,\n',
            '            "chunker_version": self.chunking.chunker_version,\n'
            '            "max_chunk_codepoints": self.chunking.max_chunk_codepoints,\n'
            '            "max_overlap_codepoints": self.chunking.max_overlap_codepoints,\n',
        ),
    ],
    "src/cics/config/loader.py": [
        (
            '"chunking": {"chunker_id", "chunker_version"},',
            '"chunking": {\n'
            '        "chunker_id",\n'
            '        "chunker_version",\n'
            '        "max_chunk_codepoints",\n'
            '        "max_overlap_codepoints",\n'
            '    },',
        ),
        (
            '    base_dir = selected.parent\n',
            '    base_dir = selected.parent\n'
            '    max_chunk_codepoints = _require_int(\n'
            '        chunking, "max_chunk_codepoints", "chunking", minimum=1\n'
            '    )\n'
            '    max_overlap_codepoints = _require_int(\n'
            '        chunking, "max_overlap_codepoints", "chunking", minimum=0\n'
            '    )\n'
            '    if max_overlap_codepoints >= max_chunk_codepoints:\n'
            '        raise ConfigError(\n'
            '            "chunking.max_overlap_codepoints must be less than "\n'
            '            "chunking.max_chunk_codepoints"\n'
            '        )\n',
        ),
        (
            '            chunker_version=_require_str(chunking, "chunker_version", "chunking"),\n'
            '        ),',
            '            chunker_version=_require_str(chunking, "chunker_version", "chunking"),\n'
            '            max_chunk_codepoints=max_chunk_codepoints,\n'
            '            max_overlap_codepoints=max_overlap_codepoints,\n'
            '        ),',
        ),
    ],
    "config/examples/cics.example.toml": [
        (
            'chunker_version = "1"\n',
            'chunker_version = "1"\n'
            'max_chunk_codepoints = 4000\n'
            'max_overlap_codepoints = 400\n',
        ),
    ],
    "tests/unit/test_config.py": [
        (
            'chunker_version = "1"\n',
            'chunker_version = "1"\n'
            'max_chunk_codepoints = 4000\n'
            'max_overlap_codepoints = 400\n',
        ),
        (
            '            "chunker_version": "1",\n',
            '            "chunker_version": "1",\n'
            '            "max_chunk_codepoints": 4000,\n'
            '            "max_overlap_codepoints": 400,\n',
        ),
        (
            '        "chunker_version": "1",\n',
            '        "chunker_version": "1",\n'
            '        "max_chunk_codepoints": 4000,\n'
            '        "max_overlap_codepoints": 400,\n',
        ),
        (
            '        (\'chunker_version = "1"\', \'chunker_version = "2"\'),\n',
            '        (\'chunker_version = "1"\', \'chunker_version = "2"\'),\n'
            '        ("max_chunk_codepoints = 4000", "max_chunk_codepoints = 3500"),\n'
            '        ("max_overlap_codepoints = 400", "max_overlap_codepoints = 300"),\n',
        ),
    ],
}

for filename, replacements in changes.items():
    path = Path(filename)
    original = path.read_text(encoding="utf-8")
    updated = original
    for old, new in replacements:
        count = updated.count(old)
        expected = 1
        if filename.endswith("test_config.py") and old in {
            'chunker_version = "1"\n',
            '            "chunker_version": "1",\n',
            '        "chunker_version": "1",\n',
        }:
            expected = 1
        if count != expected:
            raise SystemExit(
                f"ABORT: {filename}: expected {expected} occurrence(s), found {count} "
                f"for anchor {old!r}"
            )
        updated = updated.replace(old, new, expected)
    if updated == original:
        raise SystemExit(f"ABORT: no changes produced for {filename}")
    path.write_text(updated, encoding="utf-8")
    print(f"UPDATED {filename}")

print("Config edits applied. No tests run.")
PY
```

This script aborts if any expected anchor is missing or duplicated. After it runs, send me the output; I’ll check the diff before moving on.
