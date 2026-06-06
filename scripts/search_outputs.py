#!/usr/bin/env python3
"""Search a codex-obsidian-index.json file with natural-language keywords."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def default_index_candidates() -> list[Path]:
    home = Path.home()
    return [
        home / "Documents" / "Obsidian" / "Codex Archive" / "codex-obsidian-index.json",
        home / "Documents" / "Obsidian Vault" / "Codex Archive" / "codex-obsidian-index.json",
        home / "Documents" / "ObsidianVault" / "Codex Archive" / "codex-obsidian-index.json",
        Path.cwd() / "codex-obsidian-index.json",
    ]


def find_index(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.exists():
            raise SystemExit(f"Index not found: {path}")
        return path
    for candidate in default_index_candidates():
        if candidate.exists():
            return candidate
    docs = Path.home() / "Documents"
    try:
        for path in docs.rglob("codex-obsidian-index.json"):
            return path
    except (OSError, PermissionError):
        pass
    raise SystemExit("No index found. Run index_codex_outputs.py first or pass --index.")


def terms_for(query: str) -> list[str]:
    return re.findall(r"[\w\u4e00-\u9fff]{2,}", query.lower())


def score(entry: dict, terms: list[str]) -> tuple[int, list[str]]:
    fields = {
        "title": str(entry.get("title", "")).lower(),
        "name": str(entry.get("name", "")).lower(),
        "path": str(entry.get("path", "")).lower(),
        "keywords": " ".join(entry.get("keywords", [])).lower(),
        "text": str(entry.get("text_sample", "")).lower(),
        "kind": str(entry.get("kind", "")).lower(),
    }
    weights = {"title": 35, "name": 25, "path": 10, "keywords": 18, "text": 5, "kind": 8}
    total = 0
    reasons = []
    for term in terms:
        for field, haystack in fields.items():
            count = haystack.count(term)
            if count:
                add = min(weights[field] * count, weights[field] * 3)
                total += add
                reasons.append(f"{field}:{term}x{count}")
    if entry.get("root") == "vault":
        total += 8
    if entry.get("kind") == "note":
        total += 4
    return total, reasons


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Search Codex outputs indexed from Obsidian and local folders.")
    parser.add_argument("--query", required=True)
    parser.add_argument("--index", help="Path to codex-obsidian-index.json.")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--kind", help="Filter by kind: note, document, media, image, file.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    index_path = find_index(args.index)
    data = json.loads(index_path.read_text(encoding="utf-8"))
    terms = terms_for(args.query)
    if not terms:
        raise SystemExit("--query must include searchable terms")

    matches = []
    for entry in data.get("entries", []):
        if args.kind and entry.get("kind") != args.kind:
            continue
        entry_score, reasons = score(entry, terms)
        if entry_score <= 0:
            continue
        matches.append({**entry, "score": entry_score, "reasons": reasons})
    matches.sort(key=lambda item: (item["score"], item.get("modified", 0)), reverse=True)
    matches = matches[: max(args.limit, 0)]

    if args.json:
        print(json.dumps({"index": str(index_path), "query": args.query, "matches": matches}, ensure_ascii=False, indent=2))
        return 0

    print(f"Index: {index_path}")
    print(f"Query: {args.query}")
    print(f"Matches: {len(matches)}")
    for i, item in enumerate(matches, 1):
        size_mb = item.get("size_bytes", 0) / (1024 * 1024)
        print(f"\n{i}. score={item['score']} kind={item.get('kind')} size={size_mb:.2f}MB")
        print(f"   title: {item.get('title')}")
        print(f"   path: {item.get('path')}")
        if item.get("keywords"):
            print(f"   keywords: {', '.join(item['keywords'][:10])}")
        sample = " ".join(str(item.get("text_sample", "")).replace("\ufeff", "").split())[:280]
        if sample:
            print(f"   sample: {sample}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
