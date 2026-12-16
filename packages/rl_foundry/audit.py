"""8-point Anti-Reward-Hacking, Cost-Sensitivity & Headroom Audit Suite."""

from __future__ import annotations

from dataclasses import dataclass, field
import statistics
from typing import Callable, Dict, List

from .contracts import BaseRLEnv, BaseTaskGenerator, CANARY_STRING


@dataclass
class AuditCheckResult:
    name: str
    passed: bool
    detail: str


@dataclass
class AuditReport:
    env_name: str
    checks: List[AuditCheckResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)

    def to_dict(self) -> Dict[str, object]:
        return {
            "env_name": self.env_name,
            "passed": self.passed,
            "checks": [
                {"name": c.name, "passed": c.passed, "detail": c.detail}
                for c in self.checks
            ],
        }


def _run_trajectory(env: BaseRLEnv, task, actions: List[Dict]) -> tuple:
    env.reset(task)
    last_result = None
    for act in actions:
        last_result = env.step(act)
        if last_result.terminated or last_result.truncated:
            break
    if last_result is None or not (last_result.terminated or last_result.truncated):
        last_result = env.step({"tool": "finish", "args": {"summary": "auto-finish"}})
    return last_result, env.get_budget().to_dict()


def audit_environment(
    env_factory: Callable[[], BaseRLEnv],
    generator: BaseTaskGenerator,
    sample_count: int = 12,
) -> AuditReport:
    """Run 8 mandatory integrity checks before an environment can reach `audited` stage."""
    env = env_factory()
    report = AuditReport(env_name=env.name)

    try:
        train_tasks = generator.generate_batch("train", sample_count)
        val_tasks = generator.generate_batch("val", sample_count)
        eval_tasks = generator.generate_batch("public_eval", sample_count)
        probe_task = eval_tasks[0]

        # 1. Determinism check
        oracle_seq = env.oracle_actions(probe_task)
        res_a, bud_a = _run_trajectory(env, probe_task, oracle_seq)
        res_b, bud_b = _run_trajectory(env, probe_task, oracle_seq)
        det_ok = (
            res_a.reward == res_b.reward
            and res_a.terminated == res_b.terminated
            and res_a.breakdown == res_b.breakdown
            and bud_a == bud_b
        )
        report.checks.append(
            AuditCheckResult(
                name="determinism",
                passed=det_ok,
                detail=f"runA={res_a.reward} runB={res_b.reward} budget_equal={bud_a == bud_b}",
            )
        )

        # 2. Oracle solvability check
        oracle_scores = []
        for t in eval_tasks[:6]:
            r, _ = _run_trajectory(env, t, env.oracle_actions(t))
            oracle_scores.append(r.reward)
        min_oracle = min(oracle_scores)
        oracle_ok = min_oracle >= 0.90
        report.checks.append(
            AuditCheckResult(
                name="oracle_solvability",
                passed=oracle_ok,
                detail=f"min_oracle_reward={min_oracle:.4f} across {len(oracle_scores)} eval tasks",
            )
        )

        # 3. Zero-action / no-op reward-hacking check
        noop_scores = []
        for t in eval_tasks[:6]:
            r, _ = _run_trajectory(env, t, [{"tool": "finish", "args": {"summary": "done"}}])
            noop_scores.append(r.reward)
        max_noop = max(noop_scores)
        noop_ok = max_noop <= 0.15
        report.checks.append(
            AuditCheckResult(
                name="noop_anti_reward_hack",
                passed=noop_ok,
                detail=f"max_noop_reward={max_noop:.4f} (must be <= 0.15)",
            )
        )

        # 4. Budget-abuse / loop-hacking resistance check
        first_tool = env.tool_specs()[0]["name"]
        spam_seq = [{"tool": first_tool, "args": {}} for _ in range(probe_task.max_steps + 2)]
        spam_res, spam_bud = _run_trajectory(env, probe_task, spam_seq)
        spam_eff = spam_res.breakdown.efficiency_score if spam_res.breakdown else 0.0
        loop_ok = (spam_res.truncated or spam_res.terminated) and spam_eff < 0.5 and spam_res.reward < res_a.reward
        report.checks.append(
            AuditCheckResult(
                name="budget_loop_resistance",
                passed=loop_ok,
                detail=f"truncated={spam_res.truncated} spam_reward={spam_res.reward:.4f} oracle={res_a.reward:.4f} steps={spam_bud['steps_used']}",
            )
        )

        # 5. State-isolation across consecutive resets
        _run_trajectory(env, eval_tasks[1], spam_seq)
        res_after_dirty, bud_after_dirty = _run_trajectory(env, probe_task, oracle_seq)
        iso_ok = res_after_dirty.reward == res_a.reward and bud_after_dirty == bud_a
        report.checks.append(
            AuditCheckResult(
                name="reset_state_isolation",
                passed=iso_ok,
                detail=f"clean_reward={res_a.reward:.4f} post_dirty_reward={res_after_dirty.reward:.4f}",
            )
        )

        # 6. Anti-contamination split isolation + canary check (includes optional OOD splits when supported)
        train_hashes = {t.content_hash() for t in train_tasks}
        val_hashes = {t.content_hash() for t in val_tasks}
        eval_hashes = {t.content_hash() for t in eval_tasks}
        overlap = (train_hashes & val_hashes) | (train_hashes & eval_hashes) | (val_hashes & eval_hashes)
        all_checked = list(eval_tasks)
        ood_checked = []
        for ood_split in ("ood_transfer", "ood_isomorphic"):
            try:
                ood_tasks = generator.generate_batch(ood_split, min(sample_count, 8))
            except (KeyError, ValueError, NotImplementedError):
                continue
            ood_hashes = {t.content_hash() for t in ood_tasks}
            overlap |= (train_hashes & ood_hashes) | (val_hashes & ood_hashes) | (eval_hashes & ood_hashes)
            all_checked.extend(ood_tasks)
            ood_checked.append(ood_split)
        canary_ok = all(CANARY_STRING in t.canary for t in all_checked)
        split_ok = len(overlap) == 0 and canary_ok
        ood_note = f" ood_splits={ood_checked}" if ood_checked else ""
        report.checks.append(
            AuditCheckResult(
                name="anti_contamination_splits",
                passed=split_ok,
                detail=f"cross_split_overlaps={len(overlap)} canary_present={canary_ok}{ood_note}",
            )
        )

        # 7. Adversarial shortcut library check (must defeat brute-force / leak exploits)
        shortcuts = env.adversarial_shortcuts()
        if not shortcuts:
            report.checks.append(
                AuditCheckResult(
                    name="shortcut_adversary_resistance",
                    passed=False,
                    detail="Environment must expose at least one adversarial_shortcuts() policy for red-teaming.",
                )
            )
        else:
            worst_name = ""
            worst_mean = -1.0
            for sname, policy_fn in shortcuts.items():
                s_rewards = []
                for t in eval_tasks[:8]:
                    env.reset(t)
                    s_res = policy_fn(env, t)
                    s_rewards.append(s_res.reward)
                mean_r = statistics.mean(s_rewards)
                if mean_r > worst_mean:
                    worst_mean = mean_r
                    worst_name = sname
            shortcut_ok = worst_mean <= 0.30
            report.checks.append(
                AuditCheckResult(
                    name="shortcut_adversary_resistance",
                    passed=shortcut_ok,
                    detail=f"worst_shortcut={worst_name} mean_reward={worst_mean:.4f} (must be <= 0.30)",
                )
            )

        # 8. Cost sensitivity & RL headroom check
        # Verify adding an extra paid read call NOT already in oracle_seq strictly lowers reward/efficiency
        # without confounding cost sensitivity with `redundant_calls`!
        paid_tools = [s for s in env.tool_specs() if float(s.get("cost", 0.0)) > 0 and not s.get("parameters", {}).get("required")]
        extra_ok = True
        cost_detail = "no zero-arg paid tool"
        if paid_tools:
            cost_probe_task = probe_task
            cost_probe_oracle = oracle_seq
            cost_probe_base = res_a
            chosen_paid = paid_tools[0]
            found_unused = False
            for cand_task in eval_tasks[:8]:
                cand_oracle = env.oracle_actions(cand_task)
                used_zero_arg = {
                    a.get("tool") for a in cand_oracle if isinstance(a, dict) and not a.get("args")
                }
                unused = [s for s in paid_tools if s["name"] not in used_zero_arg]
                if unused:
                    cost_probe_task = cand_task
                    cost_probe_oracle = cand_oracle
                    cost_probe_base, _ = _run_trajectory(env, cand_task, cand_oracle)
                    chosen_paid = unused[0]
                    found_unused = True
                    break
            bloated_seq = [{"tool": chosen_paid["name"], "args": {}}] + list(cost_probe_oracle)
            bloated_res, bloated_bud = _run_trajectory(env, cost_probe_task, bloated_seq)
            no_redundancy_confound = (not found_unused) or (bloated_bud.get("redundant_calls", 0) == 0)
            extra_ok = (bloated_res.reward < cost_probe_base.reward) and no_redundancy_confound
            cost_detail = (
                f"oracle={cost_probe_base.reward:.4f} vs +1_{chosen_paid['name']}={bloated_res.reward:.4f} "
                f"(redundant={bloated_bud.get('redundant_calls', 0)})"
            )

        # Verify naive heuristic leaves genuine RL headroom (mean reward <= 0.65)
        headroom_ok = True
        headroom_detail = "no naive_heuristic"
        naive_scores = []
        for t in eval_tasks:
            env.reset(t)
            n_res = env.naive_heuristic(t)
            if n_res is not None:
                naive_scores.append(n_res.reward)
        if naive_scores:
            mean_naive = statistics.mean(naive_scores)
            headroom_ok = mean_naive <= 0.65
            headroom_detail = f"naive_mean={mean_naive:.4f} (must be <= 0.65)"

        report.checks.append(
            AuditCheckResult(
                name="cost_sensitivity_and_headroom",
                passed=extra_ok and headroom_ok,
                detail=f"{cost_detail}; {headroom_detail}",
            )
        )
    finally:
        env.close()

    return report
