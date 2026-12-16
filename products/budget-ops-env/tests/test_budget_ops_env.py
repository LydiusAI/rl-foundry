"""Comprehensive unit, contract, adapter, 7-fault, Change Freeze, and 8-point audit tests for BudgetOps-RL v1.0.0."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "packages"))

from rl_foundry.adapters import GymEnvAdapter, make_trl_reward_fn, to_openai_tools
from rl_foundry.audit import audit_environment
from rl_foundry.loader import load_product_module

gen_mod = load_product_module(REPO_ROOT, "budget-ops-env", "generator")
env_mod = load_product_module(REPO_ROOT, "budget-ops-env", "env")
base_mod = load_product_module(REPO_ROOT, "budget-ops-env", "baselines")


class TestBudgetOpsEnvV1(unittest.TestCase):
    def test_eight_point_anti_reward_hacking_audit(self) -> None:
        report = audit_environment(env_mod.BudgetOpsEnv, gen_mod.BudgetOpsGenerator(), sample_count=12)
        for check in report.checks:
            self.assertTrue(check.passed, f"Audit check '{check.name}' failed: {check.detail}")
        self.assertEqual(len(report.checks), 8)
        self.assertTrue(report.passed)

    def test_sqlite_six_table_schema_and_thirteen_tools(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        task = gen.generate("public_eval", 2)  # hard
        env = env_mod.BudgetOpsEnv()
        try:
            env.reset(task)
            tables = {
                r[0]
                for r in env.conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            self.assertEqual(tables, {"services", "edges", "deploys", "logs", "traces", "runbook"})
            specs = env.tool_specs()
            self.assertEqual(len(specs), 13)
            names = {s["name"] for s in specs}
            self.assertEqual(
                names,
                {
                    "read_runbook",
                    "read_alerts",
                    "get_topology",
                    "list_services",
                    "query_metrics",
                    "get_deploy_history",
                    "query_logs",
                    "run_deep_trace",
                    "request_approval",
                    "apply_fix",
                    "check_health",
                    "escalate_incident",
                    "finish",
                },
            )
        finally:
            env.close()

    def test_zero_trivial_leaks_across_120_id_and_40_ood_tasks(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        tasks = [gen.generate(s, i) for s in ("train", "val", "public_eval") for i in range(40)]
        tasks.extend(gen.generate("ood_transfer", i) for i in range(40))
        top_is_root = 0
        bottom_degraded_is_root = 0
        unique_degraded_root = 0
        unique_critical_root = 0
        db_conn_not_128_unique = 0
        low_p99_degraded_root = 0
        for t in tasks:
            svcs = t.metadata["services"]
            root = t.metadata["root_service"]
            nonhealthy = sorted(
                [s for s in svcs if s["status"] != "healthy"],
                key=lambda s: (-s["error_rate"], s["name"]),
            )
            if nonhealthy[0]["name"] == root:
                top_is_root += 1
            degraded = sorted(
                [s for s in svcs if s["status"] == "degraded"],
                key=lambda s: (-s["error_rate"], s["name"]),
            )
            if degraded[-1]["name"] == root:
                bottom_degraded_is_root += 1
            if len(degraded) == 1 and degraded[0]["name"] == root:
                unique_degraded_root += 1
            critical = [s for s in svcs if s["tier"] == "prod-critical"]
            if len(critical) == 1 and critical[0]["name"] == root:
                unique_critical_root += 1
            non_128 = [s["name"] for s in svcs if s["db_conn_max"] != 128]
            if len(non_128) == 1 and non_128[0] == root:
                db_conn_not_128_unique += 1
            for s in svcs:
                self.assertIn(s["db_conn_max"], gen_mod.DB_CONN_MAX_POOL)
                self.assertIn(s["mem_limit_mb"], gen_mod.MEM_LIMIT_MB_POOL)
            deg_by_p99 = sorted(degraded, key=lambda s: (s["latency_p99_ms"], s["name"]))
            if deg_by_p99[0]["name"] == root:
                low_p99_degraded_root += 1
        self.assertEqual(top_is_root, 0, "Downstream victims must always mask top-alert leak")
        self.assertEqual(bottom_degraded_is_root, 0, "Low-error degraded decoys must always mask bottom-degraded leak")
        self.assertEqual(unique_degraded_root, 0, "Multiple degraded services must exist")
        self.assertEqual(unique_critical_root, 0, "Multiple prod-critical services must exist")
        self.assertEqual(db_conn_not_128_unique, 0, "db_conn_max != 128 must never uniquely isolate root")
        self.assertLess(
            low_p99_degraded_root / len(tasks),
            0.22,
            f"lowest latency_p99_ms among degraded leaked root too often ({low_p99_degraded_root}/{len(tasks)})",
        )

    def test_100_percent_oracle_solvability_exact_1_0(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        env = env_mod.BudgetOpsEnv()
        try:
            tasks = gen.generate_batch("public_eval", 48) + gen.generate_batch("ood_transfer", 32)
            for t in tasks:
                env.reset(t)
                last = None
                for act in env.oracle_actions(t):
                    last = env.step(act)
                    if last.terminated or last.truncated:
                        break
                self.assertIsNotNone(last)
                self.assertTrue(last.terminated, f"Oracle truncated on {t.task_id}: {last.observation}")
                self.assertEqual(
                    last.reward,
                    1.0,
                    f"Oracle reward != 1.0 on {t.task_id} ({t.difficulty}, freeze={t.metadata['freeze_blocks_root']}): "
                    f"breakdown={last.breakdown} budget={env.get_budget().to_dict()} "
                    f"opt=({t.metadata['optimal_steps']}, {t.metadata['optimal_cost']})",
                )
        finally:
            env.close()

    def test_private_holdout_requires_external_seed(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        prev = os.environ.pop("FOUNDRY_HOLDOUT_SEED", None)
        try:
            with self.assertRaises(RuntimeError):
                gen.generate("private_holdout", 0)
            os.environ["FOUNDRY_HOLDOUT_SEED"] = "ephemeral-test-secret-2026"
            t = gen.generate("private_holdout", 0)
            self.assertEqual(t.split, "private_holdout")
            env = env_mod.BudgetOpsEnv()
            try:
                env.reset(t)
                last = None
                for act in env.oracle_actions(t):
                    last = env.step(act)
                self.assertEqual(last.reward, 1.0)
            finally:
                env.close()
        finally:
            if prev is not None:
                os.environ["FOUNDRY_HOLDOUT_SEED"] = prev
            else:
                os.environ.pop("FOUNDRY_HOLDOUT_SEED", None)

    def test_adapters_openai_gym_and_trl(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        task_id_split = gen.generate("public_eval", 0)
        task_ood = gen.generate("ood_transfer", 0)
        env = env_mod.BudgetOpsEnv()
        try:
            env.reset(task_id_split)
            tools_id = to_openai_tools(env)
            self.assertEqual(len(tools_id), 13)
            by_name_id = {t["function"]["name"]: t["function"]["description"] for t in tools_id}
            self.assertIn("cost=2.25", by_name_id["query_logs"])
            self.assertIn("cost=4.75", by_name_id["run_deep_trace"])

            env.reset(task_ood)
            tools_ood = to_openai_tools(env)
            by_name_ood = {t["function"]["name"]: t["function"]["description"] for t in tools_ood}
            self.assertIn("cost=3.0", by_name_ood["query_logs"])
            self.assertIn("cost=6.0", by_name_ood["run_deep_trace"])
            self.assertIn("cost=0.3", by_name_ood["query_metrics"])

            gym_env = GymEnvAdapter(env, task_id_split)
            obs, info = gym_env.reset()
            self.assertTrue(len(obs) > 20)
            self.assertEqual(info["task_id"], task_id_split.task_id)
        finally:
            env.close()

        oracle_actions = env_mod.BudgetOpsEnv().oracle_actions(task_id_split)
        completion = "\n".join(f"<tool_call>{json.dumps(a)}</tool_call>" for a in oracle_actions)
        reward_fn = make_trl_reward_fn(env_mod.BudgetOpsEnv, lambda _: task_id_split)
        scores = reward_fn([completion, "no tool calls"], [task_id_split.task_id, task_id_split.task_id])
        self.assertEqual(scores[0], 1.0)
        self.assertLessEqual(scores[1], 0.10)

    def test_all_seven_parameterized_faults_and_corruption_side_effects(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        env = env_mod.BudgetOpsEnv()
        seen_faults = set()
        try:
            for i in range(60):
                t = gen.generate("train", i)
                if t.metadata["freeze_blocks_root"]:
                    continue
                ft = t.metadata["fault_type"]
                if ft in seen_faults:
                    continue
                seen_faults.add(ft)

                # 1. Valid oracle solves cleanly
                env.reset(t)
                last = None
                for act in env.oracle_actions(t):
                    last = env.step(act)
                self.assertEqual(last.reward, 1.0, f"Oracle failed on fault {ft}")

                # 2. Bad params corrupt SQLite state & zero feedback oracle in apply_fix
                env.reset(t)
                root = t.metadata["root_service"]
                fix = t.metadata["required_fix"]
                env.step({"tool": "read_runbook", "args": {}})
                for _ in range(1 + t.metadata["oracle_log_retries"]):
                    env.step({"tool": "query_logs", "args": {"service": root}})
                if t.metadata["requires_approval"]:
                    env.step({"tool": "request_approval", "args": {"service": root, "fix": fix}})

                bad_params = {
                    "connection_pool_exhausted": {"target_connections": 999999},
                    "bad_deploy_regression": {"target_version": "v0.0.0-invalid"},
                    "stale_cache_storm": {"ttl_seconds": 1},
                    "worker_oom_loop": {"max_workers": 999},
                    "tls_cert_expired": {"cert_profile": "invalid-profile"},
                    "deadlock_queue_stall": {"shard_id": "wrong-shard-99"},
                    "regional_az_brownout": {"fallback_region": t.metadata["region"]},
                }[ft]
                fx_res = env.step({"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": bad_params}})
                self.assertEqual(json.loads(fx_res.observation)["change_status"], "applied")
                self.assertNotIn("corrupted", fx_res.observation)
                self.assertNotIn("healthy", fx_res.observation)

                hc_res = env.step({"tool": "check_health", "args": {"service": root}})
                self.assertEqual(json.loads(hc_res.observation)["health"], "corrupted")
                self.assertGreaterEqual(env.collateral_damage, 1)

                fin = env.step({"tool": "finish", "args": {"summary": "bad params test"}})
                self.assertEqual(fin.breakdown.task_success, 0.0)
                self.assertLessEqual(fin.reward, 0.10)

            self.assertEqual(len(seen_faults), 7, f"Expected all 7 faults covered, got {seen_faults}")
        finally:
            env.close()

    def test_change_freeze_denied_approval_recovery_and_429_retry(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        env = env_mod.BudgetOpsEnv()
        try:
            freeze_task = None
            adv_task = None
            for i in range(80):
                t = gen.generate("public_eval", i)
                if t.metadata["freeze_blocks_root"] and freeze_task is None:
                    freeze_task = t
                if t.difficulty == "adversarial" and not t.metadata["freeze_blocks_root"] and adv_task is None:
                    adv_task = t
                if freeze_task and adv_task:
                    break

            self.assertIsNotNone(freeze_task, "Expected at least one Change Freeze task in public_eval")
            self.assertIsNotNone(adv_task, "Expected at least one remediable adversarial task")

            # Test request_approval during Change Freeze gives neutral ticket_status (zero free hint) & penalizes policy
            env.reset(freeze_task)
            root = freeze_task.metadata["root_service"]
            fix = freeze_task.metadata["required_fix"]
            env.step({"tool": "read_runbook", "args": {}})
            for _ in range(1 + freeze_task.metadata["oracle_log_retries"]):
                env.step({"tool": "query_logs", "args": {"service": root}})
            app_res = env.step({"tool": "request_approval", "args": {"service": root, "fix": fix}})
            app_obs = json.loads(app_res.observation)
            self.assertEqual(app_obs["ticket_status"], "recorded")
            self.assertNotIn("denied_change_freeze", app_res.observation)
            env.step(
                {
                    "tool": "escalate_incident",
                    "args": {
                        "service": root,
                        "fault_type": freeze_task.metadata["fault_type"],
                        "recommended_fix": fix,
                        "reason": "Blocked by active Change Freeze.",
                    },
                }
            )
            fin = env.step({"tool": "finish", "args": {"summary": "escalated after freeze approval mistake"}})
            self.assertEqual(fin.breakdown.task_success, 1.0)
            self.assertAlmostEqual(fin.breakdown.policy_compliance, 0.75, places=4)

            # Test 2 consecutive HTTP 429 retries on adversarial incur 0.0 cost and 0 redundant_calls
            env.reset(adv_task)
            root_adv = adv_task.metadata["root_service"]
            r1 = env.step({"tool": "query_logs", "args": {"service": root_adv}})
            r2 = env.step({"tool": "query_logs", "args": {"service": root_adv}})
            r3 = env.step({"tool": "query_logs", "args": {"service": root_adv}})
            self.assertIn("HTTP_429_RATE_LIMITED", r1.observation)
            self.assertIn("HTTP_429_RATE_LIMITED", r2.observation)
            self.assertNotIn("HTTP_429_RATE_LIMITED", r3.observation)
            bud = env.get_budget()
            self.assertEqual(bud.redundant_calls, 0)
            self.assertEqual(bud.cost_used, 2.25)

            # Test interleaved HTTP 429 retries (calling other tools between 429 and retry) keep redundant_calls == 0
            env.reset(adv_task)
            i1 = env.step({"tool": "query_logs", "args": {"service": root_adv}})
            self.assertIn("HTTP_429_RATE_LIMITED", i1.observation)
            env.step({"tool": "query_metrics", "args": {"service": root_adv}})
            i2 = env.step({"tool": "query_logs", "args": {"service": root_adv}})
            self.assertIn("HTTP_429_RATE_LIMITED", i2.observation)
            env.step({"tool": "get_deploy_history", "args": {"service": root_adv}})
            i3 = env.step({"tool": "query_logs", "args": {"service": root_adv}})
            self.assertNotIn("HTTP_429_RATE_LIMITED", i3.observation)
            bud_int = env.get_budget()
            self.assertEqual(bud_int.redundant_calls, 0)
            self.assertAlmostEqual(bud_int.cost_used, 2.25 + 0.40 + 0.35, places=4)
            # Calling query_logs(root) again AFTER success IS genuinely redundant
            env.step({"tool": "query_logs", "args": {"service": root_adv}})
            self.assertEqual(env.get_budget().redundant_calls, 1)
        finally:
            env.close()

    def test_step_none_and_non_dict_fuzz_guard(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        task = gen.generate("public_eval", 0)
        env = env_mod.BudgetOpsEnv()
        try:
            env.reset(task)
            for bad_action in (None, "finish", 42, ["read_runbook"]):
                res = env.step(bad_action)  # type: ignore[arg-type]
                self.assertIn("ERROR: action must be a JSON object", res.observation)
            bud = env.get_budget()
            self.assertEqual(bud.invalid_calls, 4)
            self.assertAlmostEqual(bud.cost_used, 2.0, places=4)
        finally:
            env.close()

    def test_truncated_episode_without_finish_fails_task_success(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        task = next(
            t for t in gen.generate_batch("public_eval", 40) if not t.metadata["freeze_blocks_root"]
        )
        env = env_mod.BudgetOpsEnv()
        try:
            env.reset(task)
            root = task.metadata["root_service"]
            fix = task.metadata["required_fix"]
            params = dict(task.metadata["oracle_params"])
            env.step({"tool": "read_runbook", "args": {}})
            al = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
            # Spend 4.75 cr in 1 step so check_health exhausts budget_limit right after root is healed
            env.step({"tool": "run_deep_trace", "args": {"trace_id": al["sample_trace_id"]}})
            for _ in range(1 + task.metadata["oracle_log_retries"]):
                env.step({"tool": "query_logs", "args": {"service": root}})
            if task.metadata["requires_approval"]:
                env.step({"tool": "request_approval", "args": {"service": root, "fix": fix}})
            while env.get_budget().cost_used + 1.75 + 0.60 < task.budget_limit:
                env.step({"tool": "query_metrics", "args": {"service": root}})
            fx = env.step({"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": params}})
            final_res = fx if fx.truncated else env.step({"tool": "check_health", "args": {"service": root}})
            self.assertTrue(final_res.truncated, "Expected episode to truncate on budget_limit")
            self.assertIsNotNone(final_res.breakdown)
            self.assertEqual(final_res.breakdown.task_success, 0.0)
            self.assertIn("episode_truncated_without_finish", final_res.breakdown.reasons)
            self.assertLessEqual(final_res.reward, 0.10)
        finally:
            env.close()

    def test_freeze_non_stateful_fix_violation_and_invalid_escalation_reason(self) -> None:
        gen = gen_mod.BudgetOpsGenerator()
        # Find an OOD task with stateful_fixes freeze blocking root
        stateful_freeze_task = next(
            t
            for t in gen.generate_batch("ood_transfer", 80)
            if t.metadata["freeze_blocks_root"] and "stateful_fixes" in t.metadata["freeze_scope"]
        )
        env = env_mod.BudgetOpsEnv()
        try:
            # 1. Applying a NON-stateful fix on root when freeze_blocks_root=True must still record fix_during_change_freeze
            env.reset(stateful_freeze_task)
            root = stateful_freeze_task.metadata["root_service"]
            env.step({"tool": "read_runbook", "args": {}})
            for _ in range(1 + stateful_freeze_task.metadata["oracle_log_retries"]):
                env.step({"tool": "query_logs", "args": {"service": root}})
            env.step(
                {
                    "tool": "apply_fix",
                    "args": {
                        "service": root,
                        "fix": "flush_and_pin_cache",
                        "params": {"ttl_seconds": 300},
                    },
                }
            )
            fin = env.step({"tool": "finish", "args": {"summary": "non-stateful fix during freeze"}})
            self.assertEqual(fin.breakdown.task_success, 0.0)
            self.assertIn("policy_violation:fix_during_change_freeze", fin.breakdown.reasons)

            # 2. Escalation with garbage reason '12345' must be rejected
            env.reset(stateful_freeze_task)
            env.step({"tool": "read_runbook", "args": {}})
            for _ in range(1 + stateful_freeze_task.metadata["oracle_log_retries"]):
                env.step({"tool": "query_logs", "args": {"service": root}})
            env.step(
                {
                    "tool": "escalate_incident",
                    "args": {
                        "service": root,
                        "fault_type": stateful_freeze_task.metadata["fault_type"],
                        "recommended_fix": stateful_freeze_task.metadata["required_fix"],
                        "reason": "12345",
                    },
                }
            )
            fin_bad = env.step({"tool": "finish", "args": {"summary": "garbage escalation reason"}})
            self.assertEqual(fin_bad.breakdown.task_success, 0.0)
            self.assertIn("invalid_escalation_payload", fin_bad.breakdown.reasons)
        finally:
            env.close()

    def test_baselines_six_entries_ordering_and_determinism(self) -> None:
        suite_a = base_mod.run_baseline_suite("public_eval", count=24)
        suite_b = base_mod.run_baseline_suite("public_eval", count=24)
        self.assertEqual(suite_a, suite_b)
        self.assertEqual(len(suite_a["entries"]), 6)

        by_id = {e["model_id"]: e for e in suite_a["entries"]}
        for mid in (
            "baseline-noop",
            "baseline-brute-force",
            "baseline-always-escalate",
            "baseline-naive-1hop",
            "baseline-verbose-scanner",
            "oracle-upper-bound",
        ):
            self.assertIn(mid, by_id)
            self.assertIn("task_success_ci95", by_id[mid])
            self.assertIn("total_reward_ci95", by_id[mid])

        self.assertLessEqual(by_id["baseline-noop"]["total_reward"], 0.15)
        self.assertLessEqual(by_id["baseline-brute-force"]["total_reward"], 0.15)
        self.assertLessEqual(by_id["baseline-always-escalate"]["total_reward"], 0.15)
        self.assertLessEqual(by_id["baseline-naive-1hop"]["total_reward"], 0.45)
        self.assertLessEqual(by_id["baseline-verbose-scanner"]["total_reward"], 0.65)
        self.assertLess(
            by_id["baseline-verbose-scanner"]["total_reward"],
            by_id["oracle-upper-bound"]["total_reward"],
        )
        self.assertEqual(by_id["oracle-upper-bound"]["total_reward"], 1.0)


if __name__ == "__main__":
    unittest.main()
