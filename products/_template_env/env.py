"""Environment stub for __NAME__."""

from __future__ import annotations

from typing import Any, Dict, List

from rl_foundry.contracts import BaseRLEnv, BudgetTracker, StepResult, TaskSpec
from .verifier import TemplateVerifier


class TemplateEnv(BaseRLEnv):
    name = "__SLUG__"

    def __init__(self) -> None:
        self.budget: BudgetTracker | None = None
        self.verifier = TemplateVerifier()

    def tool_specs(self) -> List[Dict[str, Any]]:
        return [{"name": "finish", "description": "Finish episode.", "cost": 0.0, "parameters": {"type": "object", "properties": {}, "required": []}}]

    def reset(self, task: TaskSpec) -> str:
        self.budget = BudgetTracker(max_steps=task.max_steps, budget_limit=task.budget_limit)
        return task.prompt

    def get_budget(self) -> BudgetTracker:
        assert self.budget is not None
        return self.budget

    def step(self, action: Dict[str, Any]) -> StepResult:
        assert self.budget is not None
        self.budget.record(str(action.get("tool", "")), action.get("args", {}), cost=0.0)
        bd = self.verifier.verify(self)
        return StepResult("done", bd.total_reward, True, False, {}, bd)

    def oracle_actions(self, task: TaskSpec) -> List[Dict[str, Any]]:
        return [{"tool": "finish", "args": {}}]
