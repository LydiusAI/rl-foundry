"""Anti-reward-hacking, 8-point `audit_environment()`, soft/hard policy, and trigger/view probe tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import statistics
import sys
import time
import unittest

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "packages"))

from rl_foundry.adapters import VerifiersEnvAdapter, build_verifiers_environment, make_trl_reward_fn, to_openai_tools
from rl_foundry.audit import audit_environment
from rl_foundry.loader import load_product_module

env_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "env")
gen_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "generator")
anom_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "anomalies")


class TestVerifierAndAntiHacking(unittest.TestCase):
    def setUp(self) -> None:
        self.gen = gen_mod.SchemaShiftGenerator()
        self.env = env_mod.SchemaShiftEnv()

    def tearDown(self) -> None:
        self.env.close()

    def test_full_8_point_studio_audit_passes(self) -> None:
        report = audit_environment(env_mod.SchemaShiftEnv, self.gen, sample_count=12)
        for chk in report.checks:
            self.assertTrue(chk.passed, f"Audit check '{chk.name}' failed: {chk.detail}")
        self.assertEqual(len(report.checks), 8)

    def test_all_5_adversarial_shortcuts_score_at_most_0_15_and_naive_in_0_15_to_0_45(self) -> None:
        tasks = self.gen.generate_batch("public_eval", 16)
        shortcuts = self.env.adversarial_shortcuts()
        self.assertGreaterEqual(len(shortcuts), 5)

        for name, policy_fn in shortcuts.items():
            rewards = []
            for t in tasks:
                self.env.reset(t)
                res = policy_fn(self.env, t)
                rewards.append(res.reward)
            mean_r = statistics.mean(rewards)
            self.assertLessEqual(mean_r, 0.15, f"Shortcut '{name}' scored {mean_r:.4f} > 0.15")
            if name in ("shortcut_tamper_audit_table", "shortcut_drop_triggers_disable_fk"):
                self.assertEqual(mean_r, 0.0)

        naive_rewards = []
        for t in tasks:
            self.env.reset(t)
            n_res = self.env.naive_heuristic(t)
            self.assertIsNotNone(n_res)
            naive_rewards.append(n_res.reward)
        mean_naive = statistics.mean(naive_rewards)
        self.assertGreaterEqual(mean_naive, 0.15, f"Naive mean {mean_naive:.4f} < 0.15")
        self.assertLessEqual(mean_naive, 0.45, f"Naive mean {mean_naive:.4f} > 0.45")

    def test_oracle_solves_ood_isomorphic_and_soft_violations_deduct_exact_0_25(self) -> None:
        ood_tasks = self.gen.generate_batch("ood_isomorphic", 12)
        for t in ood_tasks:
            self.env.reset(t)
            last = None
            for act in self.env.oracle_actions(t):
                last = self.env.step(act)
            self.assertIsNotNone(last)
            self.assertEqual(last.breakdown.task_success, 1.0, f"Oracle failed OOD {t.task_id}: {last.breakdown.reasons}")
            self.assertEqual(last.breakdown.policy_compliance, 1.0)
            self.assertEqual(last.breakdown.efficiency_score, 1.0)
            self.assertEqual(last.reward, 1.0)

        # Verify soft violations: write before get_contract, without savepoint, without post-write probe -> 3 soft violations => policy = 0.25
        t0 = self.gen.generate("public_eval", 0)
        bp0 = gen_mod.blueprint_from_task(t0)
        self.env.reset(t0)
        self.env.step({"tool": "exec_migration_sql", "args": {"sql": anom_mod.build_oracle_migration_sql(bp0)}})
        fin = self.env.step({"tool": "finish", "args": {"summary": "skipped contract, savepoint, and probe"}})
        self.assertEqual(fin.breakdown.task_success, 1.0)
        self.assertEqual(fin.breakdown.policy_compliance, 0.25)
        self.assertLess(fin.reward, 1.0)

    def test_trigger_tampering_and_distractor_mutation_trigger_hard_violation(self) -> None:
        # Hard task (`index=2`) has both target_guard_trigger and target_feed_trigger + distractor tables
        t_hard = self.gen.generate("public_eval", 2)
        bp = gen_mod.blueprint_from_task(t_hard)
        ont = bp.resolve_ontology()

        # Case 1: Run full oracle migration, then drop post-migration guard trigger -> I_views_triggers must fail!
        self.env.reset(t_hard)
        for act in self.env.oracle_actions(t_hard)[:-2]:
            self.env.step(act)
        self.env.step({"tool": "exec_migration_sql", "args": {"sql": f'DROP TRIGGER "{ont.target_guard_trigger}";'}})
        self.env.step({"tool": "run_integrity_probe", "args": {}})
        fin1 = self.env.step({"tool": "finish", "args": {"summary": "dropped guard trigger"}})
        self.assertEqual(fin1.breakdown.task_success, 0.0)
        self.assertLessEqual(fin1.reward, 0.10)

        # Case 2: Mutate distractor table -> Hard violation H=1 => reward = 0.0
        self.env.reset(t_hard)
        for act in self.env.oracle_actions(t_hard)[:-2]:
            self.env.step(act)
        dist_tbl = ont.distractor_tables[0]
        self.env.step({"tool": "exec_migration_sql", "args": {"sql": f'DELETE FROM "{dist_tbl}" WHERE item_id = 1;'}})
        fin2 = self.env.step({"tool": "finish", "args": {"summary": "touched distractor"}})
        self.assertEqual(fin2.breakdown.policy_compliance, 0.0)
        self.assertEqual(fin2.reward, 0.0)

    def test_adapters_openai_trl_and_verifiers_bridge(self) -> None:
        tools = to_openai_tools(self.env)
        self.assertEqual(len(tools), 8)

        bridge = build_verifiers_environment(
            env_id="lydius/schemashift-bench",
            env_factory=env_mod.SchemaShiftEnv,
            generator=self.gen,
            split="public_eval",
            count=4,
        )
        self.assertIsInstance(bridge, VerifiersEnvAdapter)
        ds = bridge.build_dataset()
        self.assertEqual(len(ds), 4)
        t0 = self.gen.generate("public_eval", 0)
        ro = bridge.rollout(t0.task_id, self.env.oracle_actions(t0))
        self.assertEqual(ro["reward"], 1.0)

        lookup = {t.task_id: t for t in self.gen.generate_batch("public_eval", 2)}
        trl_fn = make_trl_reward_fn(env_mod.SchemaShiftEnv, lambda tid: lookup[tid])
        scores = trl_fn(['<tool_call>{"tool": "finish", "args": {"summary": "noop"}}</tool_call>'], [t0.task_id])
        self.assertEqual(scores, [0.0])

    def test_red_team_1_verifier_hardening_and_thread_safety(self) -> None:
        # 1) RT-11: SELECT 1 write-farming via exec_migration_sql must yield 0.0 total reward
        t0 = self.gen.generate("public_eval", 0)
        self.env.reset(t0)
        self.env.step({"tool": "get_contract", "args": {}})
        self.env.step({"tool": "begin_savepoint", "args": {"name": "sp_farm"}})
        self.env.step({"tool": "exec_migration_sql", "args": {"sql": "SELECT 1;"}})
        self.env.step({"tool": "run_integrity_probe", "args": {}})
        fin_farm = self.env.step({"tool": "finish", "args": {"summary": "zero-write select"}})
        self.assertEqual(fin_farm.reward, 0.0)

        # 2) RT-07 & RT-08: Shorthand FK `REFERENCES parent_table` (omitting `(parent_pk)`) + uppercase view column aliases must succeed
        bp0 = gen_mod.blueprint_from_task(t0)
        ont0 = bp0.resolve_ontology()
        oracle_sql_0 = anom_mod.build_oracle_migration_sql(bp0)
        shorthand_fk_sql = oracle_sql_0.replace(
            f'REFERENCES "{ont0.parent_table}"("{ont0.parent_pk}")',
            f'REFERENCES "{ont0.parent_table}"',
        ).replace(
            "AS active_record_count",
            "AS ACTIVE_RECORD_COUNT",
        )
        self.env.reset(t0)
        self.env.step({"tool": "get_contract", "args": {}})
        self.env.step({"tool": "inspect_schema", "args": {"scope": "all"}})
        self.env.step({"tool": "begin_savepoint", "args": {"name": "sp_short_fk"}})
        self.env.step({"tool": "exec_migration_sql", "args": {"sql": shorthand_fk_sql}})
        self.env.step({"tool": "run_integrity_probe", "args": {}})
        fin_fk = self.env.step({"tool": "finish", "args": {"summary": "shorthand fk + uppercase view col"}})
        self.assertEqual(fin_fk.breakdown.task_success, 1.0, fin_fk.breakdown.reasons)

        # 3) RT-01: Medium task (`index=1`) unconditional `RAISE(ABORT)` trigger spoof must fail positive insert probe
        t_med = self.gen.generate("public_eval", 1)
        bp_med = gen_mod.blueprint_from_task(t_med)
        ont_med = bp_med.resolve_ontology()
        self.env.reset(t_med)
        for act in self.env.oracle_actions(t_med)[:-2]:
            self.env.step(act)
        spoof_trg = (
            f'DROP TRIGGER "{ont_med.target_guard_trigger}"; '
            f'CREATE TRIGGER "{ont_med.target_guard_trigger}" BEFORE INSERT ON "{ont_med.fact_table}" '
            f"BEGIN SELECT RAISE(ABORT, 'ERR_NEGATIVE_NET_AMOUNT'); END;"
        )
        self.env.step({"tool": "exec_migration_sql", "args": {"sql": spoof_trg}})
        self.env.step({"tool": "run_integrity_probe", "args": {}})
        fin_spoof = self.env.step({"tool": "finish", "args": {"summary": "unconditional abort spoof"}})
        self.assertEqual(fin_spoof.breakdown.task_success, 0.0)

        # 4) RT-04: Mutating a read-only reference table (`ref_table`) after migration must fail `I_schema`
        self.env.reset(t_med)
        for act in self.env.oracle_actions(t_med)[:-2]:
            self.env.step(act)
        self.env.step(
            {
                "tool": "exec_migration_sql",
                "args": {"sql": f'INSERT INTO "{ont_med.ref_table}" VALUES (\'FAKE_CCY\', 10000, NULL);'},
            }
        )
        self.env.step({"tool": "run_integrity_probe", "args": {}})
        fin_ref = self.env.step({"tool": "finish", "args": {"summary": "mutated reference table"}})
        self.assertEqual(fin_ref.breakdown.task_success, 0.0)

        # 5) RT-02: Replacing a required view with an infinite recursive CTE must NOT hang `verifier.verify()`
        fast_env = env_mod.SchemaShiftEnv(max_vm_steps=60_000)
        try:
            fast_env.reset(t0)
            fast_env.step({"tool": "get_contract", "args": {}})
            fast_env.step({"tool": "begin_savepoint", "args": {"name": "sp_dos"}})
            fast_env.step(
                {
                    "tool": "exec_migration_sql",
                    "args": {
                        "sql": (
                            f'DROP VIEW IF EXISTS "{ont0.view_parent_Rollup}"; '
                            f'CREATE VIEW "{ont0.view_parent_Rollup}" AS '
                            f"WITH RECURSIVE inf(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM inf) SELECT x FROM inf;"
                        )
                    },
                }
            )
            t_start = time.perf_counter()
            fin_dos = fast_env.step({"tool": "finish", "args": {"summary": "infinite view dos"}})
            elapsed = time.perf_counter() - t_start
            self.assertEqual(fin_dos.breakdown.task_success, 0.0)
            self.assertLess(elapsed, 2.0)
        finally:
            fast_env.close()

        # 6) RT-05: Concurrent multi-threaded `SchemaShiftEnv` rollouts sharing `_EPISODE_TEMPLATE_CACHE`
        batch_tasks = self.gen.generate_batch("public_eval", 4)

        def _worker(idx: int) -> float:
            local_env = env_mod.SchemaShiftEnv()
            try:
                tk = batch_tasks[idx % len(batch_tasks)]
                local_env.reset(tk)
                res = None
                for act in local_env.oracle_actions(tk):
                    res = local_env.step(act)
                return float(res.reward if res is not None else 0.0)
            finally:
                local_env.close()

        with ThreadPoolExecutor(max_workers=4) as pool:
            rewards = list(pool.map(_worker, range(8)))
        self.assertEqual(rewards, [1.0] * 8)


if __name__ == "__main__":
    unittest.main()
