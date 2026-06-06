---
name: obsidian-output-finder
description: Use when a user wants Codex to find, read, reuse, continue, migrate, archive, index, move, deduplicate, or organize previous Codex outputs in an Obsidian vault or local archive. Trigger on requests such as "archive to Obsidian", "move output to Obsidian", "find old output", "continue from Obsidian", "no duplicate output files", "Obsidian as source of truth", vault search, prompt/output retrieval, and Codex-to-Obsidian workflows.
---

# Obsidian Output Finder

Use Obsidian as the local long-term source of truth for Codex results without requiring an official Obsidian connector. The best experience is: archive outputs into Obsidian with a memory card, maintain a JSON index, search by natural language, then read the matched memory card and files before continuing work.

## Non-Negotiables

- Never move or delete `.codex` runtime data, skills, rules, plugins, auth, sqlite databases, logs, or session indexes unless the user explicitly asks for that exact system-data operation.
- Prefer filesystem tools and the JSON index before Obsidian UI automation.
- Keep provenance: note path, attachment path, original Codex path, thread id if known, and modified time.
- In this user's workflow, `archive to Obsidian`, `move to Obsidian`, and similar archive/migrate wording default to `move` mode: Obsidian keeps the only full archive and Codex keeps only a small pointer. Use `copy` mode only when the user explicitly says copy/duplicate/keep a Codex copy.
- For large media, images, PDFs, and office files, return exact paths first. Extract text only when needed.

## Default Workflow

1. Classify the request:
   - **Find/reuse**: "find the old output", "continue from Obsidian", "use the previous file".
   - **Archive/move**: "save this output to Obsidian", "archive this Codex result", "move this output to Obsidian", "do not keep duplicates in Codex".
   - **Archive/copy**: "copy this output to Obsidian", "keep a Codex copy too".
   - **Refresh index**: "make Obsidian easier to search", "rebuild index".
2. If finding/reusing:
   - Search `codex-obsidian-index.json` with `scripts/search_outputs.py`.
   - If no index exists, run `scripts/index_codex_outputs.py` with the likely vault/Codex roots, then search again.
   - Present at most 3 likely candidates if ambiguous.
   - Read the chosen `index.md` memory card first, then read relevant attachments.
3. If archiving:
   - Use `scripts/archive_codex_output.py` with the vault, title, source files/folders, and known thread/original path.
   - For archive/move requests, pass `--mode move`.
   - Use copy mode only when the user explicitly asks to copy or keep duplicate files.
   - The script creates an Obsidian memory-card note, archives attachments, updates the index, and in move mode leaves a tiny pointer at the Codex origin.
4. If refreshing:
   - Run `scripts/index_codex_outputs.py` against the vault and optional Codex root.

## Commands

Build or refresh an index:

```bash
python scripts/index_codex_outputs.py --vault "C:\Path\To\Vault" --codex-root "C:\Users\...\Documents\Codex"
```

Search old outputs:

```bash
python scripts/search_outputs.py --query "TESOL Word" --index "C:\Path\To\Vault\Codex Archive\codex-obsidian-index.json" --limit 5
```

Archive current outputs by moving, so Obsidian becomes the only full archive:

```bash
python scripts/archive_codex_output.py --mode move --vault "C:\Path\To\Vault" --title "Project title" --source "C:\Path\To\output.docx" --goal "..." --requirements "..." --decisions "..." --next "..."
```

Archive current outputs by copying only when explicitly requested:

```bash
python scripts/archive_codex_output.py --mode copy --vault "C:\Path\To\Vault" --title "Project title" --source "C:\Path\To\output.docx" --thread-id "..." --original-path "C:\Users\...\Documents\Codex\..."
```

## Memory Card Standard

Every archive note must contain enough context to keep future Codex runs capable:

```markdown
# Project title

## Memory Card

### Original Goal

### User Requirements

### Key Decisions And Version Notes

### Next Continuation Instruction

## Codex Provenance
- Thread ID:
- Original Codex path:
- Archived at:
- Archive mode:

Original source paths:

## Outputs
- [file.ext](attachments/file.ext)

## Future Use
Load this memory card first, then the relevant attachments.
```

## OCR And Transcription

This skill supports OCR/video transcription through sidecar text files. If an image, PDF scan, or video has extracted text beside it, the indexer reads it automatically:

- `filename.ocr.txt`
- `filename.transcript.txt`
- `filename.srt`
- `filename.vtt`
- `filename.txt`

If no sidecar exists and the user needs content-level search for media, create the sidecar first with an OCR/transcription tool available in the current environment, then rebuild the index.

Bundled helper:

```bash
python scripts/extract_sidecar_text.py "C:\Path\To\video.mp4"
python scripts/extract_sidecar_text.py "C:\Path\To\image.png"
```

This helper uses optional dependencies when available: `faster-whisper` for media, `pypdf` for PDFs, and `pillow` + `pytesseract` for images. If dependencies are missing, report that text extraction needs those dependencies instead of pretending the media was indexed.

## Computer Use And MCP

Use Computer Use only when file search is insufficient or the user wants Obsidian UI actions:

- Open Obsidian and search visually.
- Confirm the active vault.
- Copy an Obsidian internal link.
- Inspect backlinks, graph, or tags visible only in the UI.

If an Obsidian MCP server is configured in a future session, prefer MCP read/search/write tools over UI automation. The skill still keeps the JSON index as a portable fallback.

Bundled optional MCP server:

```bash
python scripts/mcp_server.py
```

Only use it when the Python `mcp` package is installed and Codex is configured to load this server. It exposes `index_outputs`, `search_outputs`, and `archive_output` tools. The skill must remain useful without MCP.

## User-Facing Behavior

When search returns multiple plausible matches, respond like:

```text
I found 2 likely old outputs:

1. Title
   Type: Word + memory card
   Time:
   Path:

2. Title
   Type: video + transcript
   Time:
   Path:

I recommend #1 for this request.
```

Do not overwhelm the user with raw search dumps unless they ask for all matches.

## Common Mistakes

- Treating Obsidian as an official connected app. It is a local vault unless MCP or another connector is explicitly available.
- Searching the whole disk before checking the index.
- Archiving only a summary and losing the actual output files.
- Moving files out of Codex without leaving a traceable memory card and pointer.
