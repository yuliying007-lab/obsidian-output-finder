#!/usr/bin/env python3
"""Optional MCP server for Obsidian Output Finder.

Run this only in environments where the Python `mcp` package is installed and
the Codex app is configured to load this server. The skill works without MCP;
this server exposes the same index/search/archive operations as MCP tools.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


def run_python(script: str, args: list[str]) -> str:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / script), *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stdout


def main() -> int:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        print("Missing dependency: install the Python `mcp` package to run this optional server.", file=sys.stderr)
        return 1

    mcp = FastMCP("obsidian-output-finder")

    @mcp.tool()
    def index_outputs(vault: str, codex_root: str = "", index: str = "") -> str:
        args = ["--vault", vault]
        if codex_root:
            args.extend(["--codex-root", codex_root])
        if index:
            args.extend(["--index", index])
        return run_python("index_codex_outputs.py", args)

    @mcp.tool()
    def search_outputs(query: str, index: str = "", limit: int = 5, kind: str = "") -> str:
        args = ["--query", query, "--limit", str(limit), "--json"]
        if index:
            args.extend(["--index", index])
        if kind:
            args.extend(["--kind", kind])
        raw = run_python("search_outputs.py", args)
        return json.dumps(json.loads(raw), ensure_ascii=False, indent=2)

    @mcp.tool()
    def archive_output(vault: str, title: str, sources: list[str], thread_id: str = "", original_path: str = "", goal: str = "", next_instruction: str = "") -> str:
        args = ["--vault", vault, "--title", title, "--source", *sources]
        if thread_id:
            args.extend(["--thread-id", thread_id])
        if original_path:
            args.extend(["--original-path", original_path])
        if goal:
            args.extend(["--goal", goal])
        if next_instruction:
            args.extend(["--next", next_instruction])
        return run_python("archive_codex_output.py", args)

    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
