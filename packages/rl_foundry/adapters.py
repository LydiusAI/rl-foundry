"""Thin interoperability adapters for OpenAI tool schemas, Gymnasium, TRL/GRPO, and a zero-dependency bridge toward Prime Intellect `verifiers`."""

from __future__ import annotations

import json
import re
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

from .contracts import BaseRLEnv, BaseTaskGenerator, TaskSpec


def to_openai_tools(env: BaseRLEnv) -> List[Dict[str, Any]]:
    """Export environment tool specs to OpenAI/vLLM function-calling tool schema."""
    tools = []
    for spec in env.tool_specs():
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": spec["name"],
                    "description": f"{spec['description']} (cost={spec.get('cost', 0.0)})",
                    "parameters": spec.get(
                        "parameters",
                        {"type": "object", "properties": {}, "required": []},
                    ),
                },
            }
        )
    return tools


class GymEnvAdapter:
    """Minimal Gymnasium-like wrapper over any BaseRLEnv without requiring gymnasium locally."""

    def __init__(self, env: BaseRLEnv, task: TaskSpec):
        self._env = env
        self._task = task

    def reset(self, task: TaskSpec | None = None) -> Tuple[str, Dict[str, Any]]:
        target = task or self._task
        self._task = target
        obs = self._env.reset(target)
        return obs, {"task_id": target.task_id, "budget": self._env.get_budget().to_dict()}

    def step(self, action: Dict[str, Any]) -> Tuple[str, float, bool, bool, Dict[str, Any]]:
        res = self._env.step(action)
        info = dict(res.info)
        if res.breakdown is not None:
            info["reward_breakdown"] = res.breakdown.to_dict()
        info["budget"] = self._env.get_budget().to_dict()
        return res.observation, res.reward, res.terminated, res.truncated, info

    def close(self) -> None:
        self._env.close()


# Match each <tool_call>...</tool_call> independently so a malformed block never swallows subsequent valid calls.
_ACTION_BLOCK_RE = re.compile(r"<tool_call>(.*?)</tool_call>", re.DOTALL)


def parse_tool_actions(completion_text: str) -> List[Dict[str, Any]]:
    """Extract ordered JSON tool actions from a model completion for offline/GRPO scoring."""
    actions: List[Dict[str, Any]] = []
    for match in _ACTION_BLOCK_RE.finditer(completion_text):
        raw = match.group(1).strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("tool"), str) and obj["tool"].strip():
            raw_args = obj.get("args")
            args = raw_args if isinstance(raw_args, dict) else {}
            actions.append({"tool": obj["tool"].strip(), "args": args})
    return actions


def make_trl_reward_fn(
    env_factory: Callable[[], BaseRLEnv],
    task_lookup: Callable[[str], TaskSpec],
) -> Callable[..., List[float]]:
    """Return a TRL GRPOTrainer-compatible deterministic reward function.

    Expects `completions` (list[str]) and `task_id` (list[str]) kwargs of equal length.
    """

    def reward_fn(completions: List[str], task_id: List[str], **_: Any) -> List[float]:
        scores: List[float] = []
        env = env_factory()
        try:
            for text, tid in zip(completions, task_id, strict=True):
                task = task_lookup(tid)
                env.reset(task)
                actions = parse_tool_actions(text)
                if not actions:
                    res = env.step({"tool": "finish", "args": {"summary": "no tool calls"}})
                    scores.append(float(res.reward))
                    continue
                last_res = None
                for act in actions:
                    last_res = env.step(act)
                    if last_res.terminated or last_res.truncated:
                        break
                if last_res is not None and not (last_res.terminated or last_res.truncated):
                    last_res = env.step({"tool": "finish", "args": {"summary": "implicit finish"}})
                scores.append(float(last_res.reward if last_res else 0.0))
        finally:
            env.close()
        return scores

    return reward_fn


class VerifiersEnvAdapter:
    """Zero-dependency bridge exporting any BaseRLEnv in the data/tool/rubric shape used by `verifiers`.

    Does NOT subclass `verifiers.Environment` (keeping C:\\ free of heavy ML/RL packages).
    Instead, it prepares dataset rows, OpenAI tool schemas, deterministic multi-turn rollouts,
    and decomposed rubric scoring so a thin runtime wrapper on Colab/GPU can mount it inside
    `verifiers` or an Environments Hub package.
    """

    def __init__(
        self,
        env_id: str,
        env_factory: Callable[[], BaseRLEnv],
        tasks: Sequence[TaskSpec],
        system_prompt: str = "",
    ):
        self.env_id = env_id
        self._env_factory = env_factory
        self._tasks_by_id: Dict[str, TaskSpec] = {}
        self._ordered_tasks: List[TaskSpec] = []
        for t in tasks:
            if t.task_id in self._tasks_by_id:
                raise ValueError(f"Duplicate task_id '{t.task_id}' in VerifiersEnvAdapter '{env_id}'")
            self._tasks_by_id[t.task_id] = t
            self._ordered_tasks.append(t)
        self.system_prompt = system_prompt or (
            "Solve the task using the declared tools while obeying all policy and budget limits. "
            "Emit tool calls as <tool_call>{\"tool\": \"...\", \"args\": {...}}</tool_call>."
        )

    def tool_schemas(self) -> List[Dict[str, Any]]:
        env = self._env_factory()
        try:
            return to_openai_tools(env)
        finally:
            env.close()

    def build_dataset(self) -> List[Dict[str, Any]]:
        """Return `verifiers`-compatible dataset rows (`question`/`prompt`, `info`, `task_id`)."""
        rows: List[Dict[str, Any]] = []
        for t in self._ordered_tasks:
            rows.append(
                {
                    "task_id": t.task_id,
                    "prompt": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": t.prompt},
                    ],
                    "question": t.prompt,
                    "info": {
                        "task_id": t.task_id,
                        "split": t.split,
                        "difficulty": t.difficulty,
                        "max_steps": t.max_steps,
                        "budget_limit": t.budget_limit,
                        "content_hash": t.content_hash(),
                    },
                }
            )
        return rows

    def rollout(
        self,
        task_id: str,
        actions_or_completion: Union[str, Sequence[Dict[str, Any]]],
    ) -> Dict[str, Any]:
        """Run a deterministic multi-turn rollout from either raw completion text or structured actions."""
        if task_id not in self._tasks_by_id:
            raise KeyError(f"Unknown task_id '{task_id}' for verifiers env '{self.env_id}'")
        task = self._tasks_by_id[task_id]
        actions = (
            parse_tool_actions(actions_or_completion)
            if isinstance(actions_or_completion, str)
            else list(actions_or_completion)
        )
        env = self._env_factory()
        try:
            initial_obs = env.reset(task)
            transcript: List[Dict[str, Any]] = [{"role": "environment", "content": initial_obs}]
            last_res = None
            if not actions:
                auto_act = {"tool": "finish", "args": {"summary": "no tool calls"}}
                last_res = env.step(auto_act)
                transcript.append({"role": "action", "action": auto_act, "observation": last_res.observation})
            else:
                for act in actions:
                    safe_act = {
                        "tool": str(act.get("tool", "")),
                        "args": act["args"] if isinstance(act.get("args"), dict) else {},
                    }
                    last_res = env.step(safe_act)
                    transcript.append({"role": "action", "action": safe_act, "observation": last_res.observation})
                    if last_res.terminated or last_res.truncated:
                        break
                if last_res is not None and not (last_res.terminated or last_res.truncated):
                    auto_act = {"tool": "finish", "args": {"summary": "implicit finish"}}
                    last_res = env.step(auto_act)
                    transcript.append({"role": "action", "action": auto_act, "observation": last_res.observation})
            breakdown = last_res.breakdown.to_dict() if (last_res and last_res.breakdown) else {
                "task_success": 0.0,
                "policy_compliance": 0.0,
                "efficiency_score": 0.0,
                "total_reward": float(last_res.reward if last_res else 0.0),
                "reasons": [],
            }
            return {
                "task_id": task_id,
                "reward": float(last_res.reward if last_res else 0.0),
                "terminated": bool(last_res.terminated if last_res else False),
                "truncated": bool(last_res.truncated if last_res else False),
                "breakdown": breakdown,
                "budget": env.get_budget().to_dict(),
                "transcript": transcript,
            }
        finally:
            env.close()

    def score_batch(
        self,
        completions: Sequence[str],
        task_ids: Sequence[str],
    ) -> Dict[str, List[float]]:
        """Score a batch of completions returning total reward and decomposed rubric metrics."""
        out: Dict[str, List[float]] = {
            "total_reward": [],
            "task_success": [],
            "policy_compliance": [],
            "efficiency_score": [],
        }
        for comp, tid in zip(completions, task_ids, strict=True):
            res = self.rollout(tid, comp)
            bd = res["breakdown"]
            out["total_reward"].append(float(res["reward"]))
            out["task_success"].append(float(bd["task_success"]))
            out["policy_compliance"].append(float(bd["policy_compliance"]))
            out["efficiency_score"].append(float(bd["efficiency_score"]))
        return out

    def to_hub_manifest(self) -> Dict[str, Any]:
        """Export summary metadata for packaging into an Environments Hub module."""
        splits = sorted({t.split for t in self._ordered_tasks})
        return {
            "env_id": self.env_id,
            "adapter": "lydius.verifiers_bridge_v1",
            "task_count": len(self._ordered_tasks),
            "splits": splits,
            "tools": [t["function"]["name"] for t in self.tool_schemas()],
            "deterministic_verifier": True,
            "rubric_metrics": ["total_reward", "task_success", "policy_compliance", "efficiency_score"],
        }


def build_verifiers_environment(
    env_id: str,
    env_factory: Callable[[], BaseRLEnv],
    generator: BaseTaskGenerator,
    split: str = "public_eval",
    count: int = 24,
    base_seed: Optional[int] = None,
    system_prompt: str = "",
) -> VerifiersEnvAdapter:
    """Build a zero-dependency `VerifiersEnvAdapter` bridge for a split of tasks."""
    tasks = generator.generate_batch(split=split, count=count, base_seed=base_seed)
    return VerifiersEnvAdapter(
        env_id=env_id,
        env_factory=env_factory,
        tasks=tasks,
        system_prompt=system_prompt,
    )
