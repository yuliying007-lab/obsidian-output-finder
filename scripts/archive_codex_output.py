#!/usr/bin/env python3
"""Archive Codex outputs into an Obsidian vault with provenance."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path


def slugify(value: str) -> str:
    tokens = re.findall(r"[\w\u4e00-\u9fff]+", value.lower())
    return "-".join(tokens)[:80] or "codex-output"


def transfer_source(source: Path, attachments_dir: Path, mode: str) -> list[Path]:
    archived: list[Path] = []
    if source.is_file():
        dest = unique_path(attachments_dir / source.name)
        if mode == "move":
            shutil.move(str(source), str(dest))
        else:
            shutil.copy2(source, dest)
        archived.append(dest)
    elif source.is_dir():
        dest_dir = unique_path(attachments_dir / source.name)
        if mode == "move":
            shutil.move(str(source), str(dest_dir))
        else:
            shutil.copytree(source, dest_dir)
        archived.extend(path for path in dest_dir.rglob("*") if path.is_file())
    else:
        raise FileNotFoundError(str(source))
    return archived


def write_pointer(source: Path, note_path: Path, project_dir: Path, title: str) -> Path:
    pointer = f"""# Archived to Obsidian

This Codex output was moved to the Obsidian archive.

- Title: {title}
- Archive note: {note_path}
- Archive folder: {project_dir}

Future Codex continuation instruction:
Read the Obsidian archive note above first, then read the listed attachments and continue from the latest version.
"""
    if source.is_dir():
        pointer_path = source / "README.md"
        source.mkdir(parents=True, exist_ok=True)
    else:
        pointer_path = source.parent / f"{source.name}.archived-to-obsidian.md"
    pointer_path.write_text(pointer, encoding="utf-8")
    return pointer_path


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    for i in range(2, 1000):
        candidate = parent / f"{stem}-{i}{suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not create unique path for {path}")


def make_relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


def append_or_update_index(vault: Path, note_path: Path, title: str, files: list[Path], thread_id: str | None) -> Path:
    archive_root = note_path.parent.parent if note_path.parent.name == "attachments" else vault / "Codex Archive"
    index_path = archive_root / "codex-obsidian-index.json"
    if index_path.exists():
        try:
            data = json.loads(index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {"schema": "obsidian-output-finder.v1", "entries": []}
    else:
        data = {"schema": "obsidian-output-finder.v1", "created_at": time.time(), "roots": [str(vault)], "entries": []}

    now = time.time()
    entries = data.setdefault("entries", [])
    note_entry = {
        "path": str(note_path),
        "name": note_path.name,
        "title": title,
        "kind": "note",
        "extension": ".md",
        "root": "vault",
        "size_bytes": note_path.stat().st_size,
        "modified": note_path.stat().st_mtime,
        "keywords": [slugify(title), "codex", "archive", "output"],
        "text_sample": note_path.read_text(encoding="utf-8", errors="ignore")[:20000],
        "thread_id": thread_id,
        "indexed_at": now,
    }
    file_entries = []
    for path in files:
        suffix = path.suffix.lower()
        if suffix in {".mp4", ".mov", ".m4a", ".mp3"}:
            kind = "media"
        elif suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
            kind = "image"
        elif suffix == ".md":
            kind = "note"
        elif suffix in {".pdf", ".docx", ".pptx", ".xlsx"}:
            kind = "document"
        else:
            kind = "file"
        file_entries.append(
            {
                "path": str(path),
                "name": path.name,
                "title": path.stem,
                "kind": kind,
                "extension": suffix,
                "root": "vault",
                "size_bytes": path.stat().st_size,
                "modified": path.stat().st_mtime,
                "keywords": [slugify(title), slugify(path.stem), "codex", "output"],
                "text_sample": "",
                "thread_id": thread_id,
                "indexed_at": now,
            }
        )

    new_paths = {item["path"] for item in [note_entry, *file_entries]}
    entries[:] = [item for item in entries if item.get("path") not in new_paths]
    entries.extend([note_entry, *file_entries])
    data["updated_at"] = now
    index_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return index_path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Archive Codex output files into an Obsidian vault.")
    parser.add_argument("--vault", required=True, help="Obsidian vault root.")
    parser.add_argument("--title", required=True, help="Archive note title.")
    parser.add_argument("--source", nargs="+", required=True, help="Files or folders to archive into attachments.")
    parser.add_argument("--mode", choices=["copy", "move"], default="copy", help="copy keeps Codex originals; move makes Obsidian the only full archive.")
    parser.add_argument("--thread-id", help="Codex thread id.")
    parser.add_argument("--original-path", help="Original Codex workspace/output path.")
    parser.add_argument("--goal", default="", help="Short project goal.")
    parser.add_argument("--requirements", default="", help="User's explicit requirements or constraints.")
    parser.add_argument("--decisions", default="", help="Important decisions, rejected directions, or version notes.")
    parser.add_argument("--next", default="", help="Continuation instruction for future Codex runs.")
    parser.add_argument("--archive-dir", default="Codex Archive")
    parser.add_argument("--no-pointer", action="store_true", help="In move mode, do not leave a small pointer file at the original location.")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser()
    if not vault.exists() or not vault.is_dir():
        raise SystemExit(f"Vault not found: {vault}")
    archive_root = vault / args.archive_dir
    stamp = datetime.now().strftime("%Y-%m-%d")
    project_dir = unique_path(archive_root / f"{stamp}_{slugify(args.title)}")
    attachments_dir = project_dir / "attachments"
    attachments_dir.mkdir(parents=True, exist_ok=True)

    source_paths = [Path(source_raw).expanduser() for source_raw in args.source]
    archived_files: list[Path] = []
    for source in source_paths:
        archived_files.extend(transfer_source(source, attachments_dir, args.mode))

    note_path = project_dir / "index.md"
    output_links = "\n".join(
        f"- [{path.name}]({make_relative(path, project_dir)})" for path in archived_files
    )
    source_lines = "\n".join(f"- {path}" for path in source_paths)
    note = f"""# {args.title}

## Memory Card

### Original Goal
{args.goal or "Not specified."}

### User Requirements
{args.requirements or "Not specified."}

### Key Decisions And Version Notes
{args.decisions or "Not specified."}

### Next Continuation Instruction
{args.next or "Read this note and listed outputs, then continue from the latest version. Do not restart from scratch."}

## Codex Provenance
- Thread ID: {args.thread_id or ""}
- Original Codex path: {args.original_path or ""}
- Archived at: {datetime.now().isoformat(timespec="seconds")}
- Archive mode: {args.mode}

Original source paths:
{source_lines}

## Outputs
{output_links}

## Future Use
When this project is reused, load this memory card first, then load the relevant attachments. Treat Obsidian as the source of truth for archived outputs.
"""
    note_path.write_text(note, encoding="utf-8")
    pointer_paths: list[Path] = []
    if args.mode == "move" and not args.no_pointer:
        for source in source_paths:
            pointer_paths.append(write_pointer(source, note_path, project_dir, args.title))
    index_path = append_or_update_index(vault, note_path, args.title, archived_files, args.thread_id)

    print(f"Archived: {note_path}")
    print(f"Attachments: {attachments_dir}")
    print(f"Index: {index_path}")
    if pointer_paths:
        print("Pointers:")
        for pointer_path in pointer_paths:
            print(f"  {pointer_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
