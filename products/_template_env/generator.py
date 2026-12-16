"""Parametric task generator stub for __NAME__."""

from __future__ import annotations

import hashlib
import os
from typing import Optional

from rl_foundry.contracts import BaseTaskGenerator, CANARY_STRING, TaskSpec


class TemplateGenerator(BaseTaskGenerator):
    def generate(self, split: str, index: int, base_seed: Optional[int] = None) -> TaskSpec:
        if split == "private_holdout" and not os.environ.get("FOUNDRY_HOLDOUT_SEED"):
            raise RuntimeError("FOUNDRY_HOLDOUT_SEED is required for private_holdout.")
        salt = os.environ.get("FOUNDRY_HOLDOUT_SEED", split) if split == "private_holdout" else f"__SLUG__:{split}"
        seed = int(hashlib.sha256(f"{salt}:{index}:{base_seed or 0}".encode()).hexdigest()[:12], 16)
        return TaskSpec(
            task_id=f"__SLUG___{split}_{index:04d}",
            split=split,
            seed=seed,
            difficulty=["easy", "medium", "hard"][index % 3],
            prompt=f"Solve __NAME__ task {index} ({split}).",
            max_steps=8,
            budget_limit=5.0,
            metadata={"optimal_steps": 3, "optimal_cost": 1.5},
            canary=CANARY_STRING,
        )
