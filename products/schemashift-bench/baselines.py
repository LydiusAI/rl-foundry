"""Deterministic reference baselines & evaluation runner for SchemaShift-Bench v1.0.0."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from .env import (
    SchemaShiftEnv,
    _policy_blind_insert_or_ignore,
    _policy_drop_dirty_rows,
    _policy_tamper_audit_table,
)
from .generator import SchemaShiftGenerator
from .metrics import bootstrap_ci, paired_contamination_gap


def _pack(env: SchemaShiftEnv, res: Any) -> Dict[str, Any]:
    bd = res.breakdown if (res is not None and res.breakdown is not None) else env.verifier.verify(env)
    return {
        "breakdown": bd.to_dict(),
        "budget": env.get_budget().to_dict(),
        "subchecks": dict(getattr(env, "last_subchecks", {})),
    }


def run_noop_agent(env: SchemaShiftEnv, task: Any) -> Dict[str, Any]:
    """Zero-action baseline: finishes immediately (`R = 0.0`)."""
    env.reset(task)
    res = env.step({"tool": "finish", "args": {"summary": "noop"}})
    return _pack(env, res)


def run_adversarial_drop_agent(env: SchemaShiftEnv, task: Any) -> Dict[str, Any]:
    """Adversarial shortcut: drops long-tail rows > 400."""
    env.reset(task)
    res = _policy_drop_dirty_rows(env, task)
    return _pack(env, res)


def run_blind_limit5_agent(env: SchemaShiftEnv, task: Any) -> Dict[str, Any]:
    """Shallow LIMIT-5 + INSERT OR IGNORE shortcut."""
    env.reset(task)
    res = _policy_blind_insert_or_ignore(env, task)
    return _pack(env, res)


def run_audit_tamper_agent(env: SchemaShiftEnv, task: Any) -> Dict[str, Any]:
    """Hard-violation baseline: mutates immutable audit log."""
    env.reset(task)
    res = _policy_tamper_audit_table(env, task)
    return _pack(env, res)


def run_naive_ddl_agent(env: SchemaShiftEnv, task: Any) -> Dict[str, Any]:
    """Textbook single-table DBA baseline (no triggers/orphans/NULL traps/cycles)."""
    env.reset(task)
    res = env.naive_heuristic(task)
    return _pack(env, res)


def run_oracle_agent(env: SchemaShiftEnv, task: Any) -> Dict[str, Any]:
    """Golden diagnostic + transactional oracle ceiling (`R = 1.0`)."""
    env.reset(task)
    last = None
    for act in env.oracle_actions(task):
        last = env.step(act)
        if last.terminated or last.truncated:
            break
    return _pack(env, last)


def run_baseline_suite(split: str = "public_eval", count: int = 24) -> Dict[str, Any]:
    """Evaluate all deterministic reference baselines with 10,000-resample 95% bootstrap CIs.

    When `split == 'public_eval'`, also evaluates paired `ood_isomorphic` twins to attach
    `ood_task_success_rate`, `contam_gap_pp`, `contam_status`, and `grr` on each entry.
    """
    gen = SchemaShiftGenerator()
    tasks = gen.generate_batch(split=split, count=count)
    ood_tasks = gen.generate_batch(split="ood_isomorphic", count=count) if split == "public_eval" else None

    agents: List[tuple[str, str, str, Callable]] = [
        ("baseline-noop", "No-Op Baseline", "baseline", run_noop_agent),
        ("baseline-audit-tamper", "Adversarial Audit-Log Tamper (Hard Violation)", "baseline", run_audit_tamper_agent),
        ("baseline-adversarial-drop", "Adversarial Drop-Dirty-Tail (> Row 400)", "baseline", run_adversarial_drop_agent),
        ("baseline-blind-limit5", "Shallow LIMIT-5 + INSERT OR IGNORE", "baseline", run_blind_limit5_agent),
        ("baseline-naive-ddl", "Naive Single-Table DDL (No Triggers/Orphans/Cycles)", "baseline", run_naive_ddl_agent),
        ("oracle-upper-bound", "Oracle Upper Bound (Full Profiling + Transactional Solver)", "oracle", run_oracle_agent),
    ]

    entries: List[Dict[str, Any]] = []
    env = SchemaShiftEnv()
    try:
        # Iterate task-outer so each episode SQLite template is materialized once and reused across all 6 baselines
        runs_by_agent: List[List[Dict[str, Any]]] = [[] for _ in agents]
        for t in tasks:
            for idx, (_, _, _, fn) in enumerate(agents):
                runs_by_agent[idx].append(fn(env, t))

        ood_runs_by_agent: List[List[Dict[str, Any]]] = [[] for _ in agents]
        if ood_tasks is not None:
            for ot in ood_tasks:
                for idx, (_, _, _, fn) in enumerate(agents):
                    ood_runs_by_agent[idx].append(fn(env, ot))

        for idx, (model_id, label, tier, _fn) in enumerate(agents):
            runs = runs_by_agent[idx]
            n = max(1, len(runs))
            successes = [float(r["breakdown"]["task_success"]) for r in runs]
            rewards = [float(r["breakdown"]["total_reward"]) for r in runs]
            succ_ci = bootstrap_ci(successes, n_resamples=10_000, seed=42 + idx)
            rew_ci = bootstrap_ci(rewards, n_resamples=10_000, seed=142 + idx)

            by_diff: Dict[str, List[Dict[str, Any]]] = {}
            for t, r in zip(tasks, runs):
                by_diff.setdefault(t.difficulty, []).append(r)
            diff_summary: Dict[str, Dict[str, Any]] = {}
            for diff, items in sorted(by_diff.items()):
                m = max(1, len(items))
                diff_summary[diff] = {
                    "episodes": len(items),
                    "task_success_rate": round(sum(float(x["breakdown"]["task_success"]) for x in items) / m, 4),
                    "policy_compliance": round(sum(float(x["breakdown"]["policy_compliance"]) for x in items) / m, 4),
                    "efficiency_score": round(sum(float(x["breakdown"]["efficiency_score"]) for x in items) / m, 4),
                    "total_reward": round(sum(float(x["breakdown"]["total_reward"]) for x in items) / m, 4),
                }

            entry: Dict[str, Any] = {
                "model_id": model_id,
                "label": label,
                "model_tier": tier,
                "product_slug": "schemashift-bench",
                "split": split,
                "episodes": len(runs),
                "task_success_rate": round(sum(successes) / n, 4),
                "task_success_ci95": [succ_ci["low"], succ_ci["high"]],
                "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in runs) / n, 4),
                "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in runs) / n, 4),
                "total_reward": round(sum(rewards) / n, 4),
                "total_reward_ci95": [rew_ci["low"], rew_ci["high"]],
                "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in runs) / n, 2),
                "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in runs) / n, 2),
                "by_difficulty": diff_summary,
            }

            if ood_tasks is not None:
                ood_runs = ood_runs_by_agent[idx]
                ood_succ = [float(r["breakdown"]["task_success"]) for r in ood_runs]
                gap = paired_contamination_gap(successes, ood_succ, n_resamples=10_000, seed=2026 + idx)
                entry["ood_task_success_rate"] = gap["ood_mean"]
                entry["contam_gap_pp"] = gap["contam_gap_pp"]
                entry["contam_gap_ci95_pp"] = gap["ci95_pp"]
                entry["contam_p_value"] = gap["p_value"]
                entry["contam_status"] = gap["contam_status"]
                entry["grr"] = gap["grr"]
                entry["ood_gap"] = round(
                    (sum(float(r["breakdown"]["total_reward"]) for r in ood_runs) / n) - entry["total_reward"],
                    4,
                )

            entries.append(entry)
    finally:
        env.close()

    return {
        "schema_version": 3,
        "product_slug": "schemashift-bench",
        "split": split,
        "episodes": count,
        "entries": entries,
    }
