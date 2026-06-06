#!/usr/bin/env python3
"""Build a local index for Codex outputs archived in Obsidian.

The index is a plain JSON file so Codex can search it quickly before falling
back to slower full-disk scans. This script is dependency-free.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import zipfile
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree


DEFAULT_EXTENSIONS = {
    ".md",
    ".txt",
    ".json",
    ".csv",
    ".yaml",
    ".yml",
    ".docx",
    ".pdf",
    ".pptx",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".mp4",
    ".mov",
    ".m4a",
    ".mp3",
    ".srt",
    ".vtt",
}

TEXT_EXTENSIONS = {".md", ".txt", ".json", ".csv", ".yaml", ".yml", ".srt", ".vtt"}
MEDIA_EXTENSIONS = {".mp4", ".mov", ".m4a", ".mp3"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
SKIP_DIRS = {".git", ".trash", ".obsidian", "node_modules", "__pycache__", ".venv", "venv"}


def default_codex_root() -> Path:
    return Path.home() / "Documents" / "Codex"


def discover_vaults(search_roots: Iterable[Path]) -> list[Path]:
    vaults: list[Path] = []
    seen: set[Path] = set()
    for root in search_roots:
        if not root.exists():
            continue
        if (root / ".obsidian").is_dir():
            resolved = root.resolve()
            if resolved not in seen:
                vaults.append(root)
                seen.add(resolved)
            continue
        try:
            for marker in root.rglob(".obsidian"):
                parent = marker.parent
                resolved = parent.resolve()
                if resolved not in seen:
                    vaults.append(parent)
                    seen.add(resolved)
        except (OSError, PermissionError):
            continue
    return vaults


def default_search_roots() -> list[Path]:
    home = Path.home()
    roots = [
        home / "Documents" / "Obsidian",
        home / "Documents" / "Obsidian Vault",
        home / "Documents" / "ObsidianVault",
        home / "Documents" / "Vault",
        home / "Documents",
        home / "Desktop",
    ]
    return [root for root in roots if root.exists()]


def parse_extensions(raw: str | None) -> set[str]:
    if not raw:
        return DEFAULT_EXTENSIONS
    exts = set()
    for item in raw.split(","):
        item = item.strip().lower()
        if item:
            exts.add(item if item.startswith(".") else f".{item}")
    return exts


def iter_files(roots: Iterable[Path], extensions: set[str]) -> Iterable[Path]:
    seen: set[Path] = set()
    for root in roots:
        if not root.exists():
            continue
        if root.is_file():
            if root.suffix.lower() in extensions:
                resolved = root.resolve()
                if resolved not in seen:
                    yield root
                    seen.add(resolved)
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
            base = Path(dirpath)
            for filename in filenames:
                if filename == "codex-obsidian-index.json":
                    continue
                path = base / filename
                if path.suffix.lower() not in extensions:
                    continue
                try:
                    resolved = path.resolve()
                except OSError:
                    continue
                if resolved in seen:
                    continue
                yield path
                seen.add(resolved)


def read_text(path: Path, max_chars: int) -> str:
    suffix = path.suffix.lower()
    if suffix in TEXT_EXTENSIONS:
        try:
            return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]
        except (OSError, UnicodeError):
            return ""
    if suffix == ".docx":
        return read_docx_text(path, max_chars)
    return read_sidecar_text(path, max_chars)


def read_docx_text(path: Path, max_chars: int) -> str:
    try:
        with zipfile.ZipFile(path) as docx:
            xml = docx.read("word/document.xml")
    except (OSError, KeyError, zipfile.BadZipFile):
        return ""
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError:
        return ""
    texts = []
    for node in root.iter():
        if node.tag.endswith("}t") and node.text:
            texts.append(node.text)
    return " ".join(texts)[:max_chars]


def read_sidecar_text(path: Path, max_chars: int) -> str:
    candidates = [
        path.with_suffix(".txt"),
        path.with_suffix(".md"),
        path.with_suffix(".srt"),
        path.with_suffix(".vtt"),
        path.parent / f"{path.stem}.transcript.txt",
        path.parent / f"{path.stem}.ocr.txt",
    ]
    chunks = []
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            try:
                chunks.append(candidate.read_text(encoding="utf-8", errors="ignore"))
            except (OSError, UnicodeError):
                pass
    return "\n".join(chunks)[:max_chars]


def title_from_text_or_path(path: Path, text: str) -> str:
    if text:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                return stripped[2:].strip()[:120]
    return path.stem.replace("_", " ").replace("-", " ")[:120]


def detect_kind(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".md":
        return "note"
    if suffix in {".docx", ".pdf", ".pptx", ".xlsx"}:
        return "document"
    if suffix in MEDIA_EXTENSIONS:
        return "media"
    if suffix in IMAGE_EXTENSIONS:
        return "image"
    return "file"


def keywords_for(path: Path, text: str) -> list[str]:
    raw = " ".join([path.stem, path.parent.name, text[:1000]])
    tokens = re.findall(r"[\w\u4e00-\u9fff]{2,}", raw.lower())
    stop = {"the", "and", "with", "from", "output", "codex", "work", "file", "data"}
    counts: dict[str, int] = {}
    for token in tokens:
        if token in stop:
            continue
        counts[token] = counts.get(token, 0) + 1
    return [token for token, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:24]]


def make_entry(path: Path, root_labels: dict[Path, str], max_chars: int) -> dict:
    text = read_text(path, max_chars)
    stat = path.stat()
    root_label = "unknown"
    for root, label in root_labels.items():
        try:
            path.resolve().relative_to(root.resolve())
            root_label = label
            break
        except ValueError:
            continue
    return {
        "path": str(path),
        "name": path.name,
        "title": title_from_text_or_path(path, text),
        "kind": detect_kind(path),
        "extension": path.suffix.lower(),
        "root": root_label,
        "size_bytes": stat.st_size,
        "modified": stat.st_mtime,
        "keywords": keywords_for(path, text),
        "text_sample": text[:max_chars],
        "sidecar_text_found": bool(text and path.suffix.lower() not in TEXT_EXTENSIONS | {".docx"}),
    }


def choose_index_path(vaults: list[Path], explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    if vaults:
        archive_dir = vaults[0] / "Codex Archive"
        archive_dir.mkdir(parents=True, exist_ok=True)
        return archive_dir / "codex-obsidian-index.json"
    return Path.cwd() / "codex-obsidian-index.json"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Build an index of Codex outputs and Obsidian archive notes.")
    parser.add_argument("--vault", nargs="*", help="Obsidian vault root(s).")
    parser.add_argument("--codex-root", default=str(default_codex_root()), help="Codex output root to index.")
    parser.add_argument("--index", help="Output index JSON path.")
    parser.add_argument("--types", help="Comma-separated extensions to include.")
    parser.add_argument("--max-text-chars", type=int, default=20000)
    parser.add_argument("--no-codex", action="store_true", help="Only index vault roots.")
    args = parser.parse_args()

    explicit_vaults = [Path(item).expanduser() for item in args.vault] if args.vault else []
    vaults = explicit_vaults or discover_vaults(default_search_roots())
    roots: list[Path] = list(vaults)
    codex_root = Path(args.codex_root).expanduser()
    if not args.no_codex and codex_root.exists():
        roots.append(codex_root)
    if not roots:
        raise SystemExit("No roots found. Pass --vault or --codex-root.")

    root_labels = {root: ("vault" if root in vaults else "codex") for root in roots}
    extensions = parse_extensions(args.types)
    entries = []
    for path in iter_files(roots, extensions):
        try:
            entries.append(make_entry(path, root_labels, args.max_text_chars))
        except OSError:
            continue

    index = {
        "schema": "obsidian-output-finder.v1",
        "created_at": time.time(),
        "roots": [str(root) for root in roots],
        "entries": entries,
    }
    index_path = choose_index_path(vaults, args.index)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Indexed {len(entries)} files")
    print(f"Index: {index_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
