#!/usr/bin/env python3
"""Compatibility wrapper for the old script name."""

from __future__ import annotations

import runpy
from pathlib import Path


if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("search_outputs.py")), run_name="__main__")
