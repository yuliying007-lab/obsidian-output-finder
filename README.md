# Obsidian Output Finder

A Codex skill for using Obsidian as the long-term source of truth for Codex outputs.

It helps Codex:

- archive finished outputs into an Obsidian vault
- move outputs instead of keeping duplicate large files in Codex workspaces
- create an `index.md` memory card for each archived project
- maintain a searchable `codex-obsidian-index.json`
- find previous outputs by natural language
- continue work from archived memory cards and attachments

## Default Behavior

For this workflow:

- `archive to Obsidian` means move mode
- `move to Obsidian` means move mode
- `copy to Obsidian` means copy mode

Move mode makes Obsidian the only full archive and leaves only a tiny pointer file in the original Codex location.

## Installation

Copy this folder into your Codex skills directory:

```powershell
Copy-Item -Recurse .\obsidian-output-finder "$env:USERPROFILE\.codex\skills\obsidian-output-finder"
```

Then use natural language such as:

```text
Archive this to Obsidian.
Move this to Obsidian, no duplicate files.
Find the previous course comparison.
Continue the previous logo project.
```

Or invoke explicitly:

```text
$obsidian-output-finder Find the previous course comparison.
```

## Scripts

Build or refresh the index:

```bash
python scripts/index_codex_outputs.py --vault "C:\Path\To\Vault" --codex-root "C:\Users\...\Documents\Codex"
```

Search the index:

```bash
python scripts/search_outputs.py --query "course comparison" --index "C:\Path\To\Vault\Codex Archive\codex-obsidian-index.json"
```

Archive by moving:

```bash
python scripts/archive_codex_output.py --mode move --vault "C:\Path\To\Vault" --title "Project title" --source "C:\Path\To\output.docx"
```

Archive by copying:

```bash
python scripts/archive_codex_output.py --mode copy --vault "C:\Path\To\Vault" --title "Project title" --source "C:\Path\To\output.docx"
```

## Memory Cards

Each archive creates a project folder:

```text
Codex Archive/
  2026-06-06_project-title/
    index.md
    attachments/
      output.docx
```

The `index.md` file stores the original goal, user requirements, key decisions, future continuation instructions, provenance, and attachment links.

## Optional OCR And Transcription

`scripts/extract_sidecar_text.py` can create sidecar text files for indexing images, PDFs, audio, and video when optional dependencies are installed:

- `pypdf` for PDFs
- `pillow` + `pytesseract` for image OCR
- `faster-whisper` for audio/video transcription

## Optional MCP Server

`scripts/mcp_server.py` exposes indexing, search, and archive operations as MCP tools when the Python `mcp` package is installed and your Codex environment is configured to load it.

The skill still works without MCP.

## License

MIT
