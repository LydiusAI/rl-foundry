#!/usr/bin/env python3
"""Thin local wrapper for the packaged `rl_foundry.cli` entrypoint."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages"))

from rl_foundry.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
