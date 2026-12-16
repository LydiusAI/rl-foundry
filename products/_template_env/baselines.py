"""Baseline runner stub for __NAME__."""

from __future__ import annotations

from typing import Any, Dict


def run_baseline_suite(split: str = "public_eval", count: int = 12) -> Dict[str, Any]:
    return {"schema_version": 2, "product_slug": "__SLUG__", "split": split, "episodes": count, "entries": []}
