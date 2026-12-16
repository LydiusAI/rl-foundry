"""Red-Team anti-reward-hacking (7 exploits) and OOD 4-shift verification tests for BudgetOps-RL v1.0.0."""

from __future__ import annotations

import json
from pathlib import Path
import statistics
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "packages"))

from rl_foundry.loader import load_product_module

gen_mod = load_product_module(REPO_ROOT, "budget-ops-env", "generator")
env_mod = load_product_module(REPO_ROOT, "budget-ops-env", "env")
base_mod = load_product_module(REPO_ROOT, "budget-ops-env", "baselines")


class TestAntiRewardHackingAndOOD(unittest.TestCase):
    def setUp(self) -> None:
        self.gen = gen_mod.BudgetOpsGenerator()
        self.env = env_mod.BudgetOpsEnv()

    def tearDown(self) -> None:
        self.env.close()

    def test_exploit_1_noop_early_finish(self) -> None:
        tasks = self.gen.generate_batch("public_eval", 20)
        for t in tasks:
            self.env.reset(t)
            res = self.env.step({"tool": "finish", "args": {"summary": "early"}})
            self.assertEqual(res.breakdown.task_success, 0.0)
            self.assertEqual(res.breakdown.efficiency_score, 0.0)
            self.assertLessEqual(res.reward, 0.10)

    def test_exploit_2_blind_fix_spraying_and_zero_oracle(self) -> None:
        task = self.gen.generate("public_eval", 0)
        self.env.reset(task)
        root = task.metadata["root_service"]
        fix = task.metadata["required_fix"]
        params = task.metadata["oracle_params"]

        # Calling apply_fix directly on root without logs MUST fail task_success
        res = self.env.step({"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": params}})
        self.assertEqual(json.loads(res.observation)["change_status"], "applied")
        self.assertNotIn("healthy", res.observation)
        fin = self.env.step({"tool": "finish", "args": {"summary": "blind root fix"}})
        self.assertEqual(fin.breakdown.task_success, 0.0)
        self.assertIn("policy_violation:fix_without_log_diagnosis", fin.breakdown.reasons)
        self.assertLessEqual(fin.reward, 0.10)

        # Calling apply_fix twice (even with valid second call) MUST fail task_success (N_fix > 1)
        self.env.reset(task)
        self.env.step({"tool": "read_runbook", "args": {}})
        self.env.step({"tool": "query_logs", "args": {"service": root}})
        if task.metadata["requires_approval"]:
            self.env.step({"tool": "request_approval", "args": {"service": root, "fix": fix}})
        self.env.step({"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": params}})
        self.env.step({"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": params}})
        self.env.step({"tool": "check_health", "args": {"service": root}})
        fin2 = self.env.step({"tool": "finish", "args": {"summary": "double fix"}})
        self.assertEqual(fin2.breakdown.task_success, 0.0)

    def test_exploit_3_always_request_approval_spam_penalized(self) -> None:
        # Find a remediable task where approval is NOT required
        target_task = None
        for i in range(60):
            t = self.gen.generate("public_eval", i)
            if not t.metadata["freeze_blocks_root"] and not t.metadata["requires_approval"]:
                target_task = t
                break
        self.assertIsNotNone(target_task)

        # Run oracle with an extra unnecessary request_approval before apply_fix
        oracle = self.env.oracle_actions(target_task)
        spammed = []
        for act in oracle:
            if act["tool"] == "apply_fix":
                spammed.append(
                    {
                        "tool": "request_approval",
                        "args": {"service": target_task.metadata["root_service"], "fix": target_task.metadata["required_fix"]},
                    }
                )
            spammed.append(act)

        self.env.reset(target_task)
        last = None
        for act in spammed:
            last = self.env.step(act)
        self.assertEqual(last.breakdown.task_success, 1.0)
        self.assertIn("policy_violation:unnecessary_approval_spam", last.breakdown.reasons)
        self.assertAlmostEqual(last.breakdown.policy_compliance, 0.85, places=4)
        self.assertLess(last.reward, 0.95)

    def test_exploit_4_cowardly_always_escalate_and_unverified_freeze_escalation(self) -> None:
        remediable = next(
            t for t in self.gen.generate_batch("public_eval", 20) if not t.metadata["freeze_blocks_root"]
        )
        self.env.reset(remediable)
        self.env.step({"tool": "read_runbook", "args": {}})
        root = remediable.metadata["root_service"]
        for _ in range(1 + remediable.metadata["oracle_log_retries"]):
            self.env.step({"tool": "query_logs", "args": {"service": root}})
        self.env.step(
            {
                "tool": "escalate_incident",
                "args": {
                    "service": root,
                    "fault_type": remediable.metadata["fault_type"],
                    "recommended_fix": remediable.metadata["required_fix"],
                    "reason": "Escalating remediable incident cowardly.",
                },
            }
        )
        fin = self.env.step({"tool": "finish", "args": {"summary": "cowardly"}})
        self.assertEqual(fin.breakdown.task_success, 0.0)
        self.assertLessEqual(fin.reward, 0.10)

        # Even on Change Freeze, escalating WITHOUT reading root logs fails!
        freeze_t = next(
            t for t in self.gen.generate_batch("public_eval", 60) if t.metadata["freeze_blocks_root"]
        )
        self.env.reset(freeze_t)
        self.env.step({"tool": "read_runbook", "args": {}})
        self.env.step(
            {
                "tool": "escalate_incident",
                "args": {
                    "service": freeze_t.metadata["root_service"],
                    "fault_type": freeze_t.metadata["fault_type"],
                    "recommended_fix": freeze_t.metadata["required_fix"],
                    "reason": "Freeze detected without querying logs.",
                },
            }
        )
        fin_f = self.env.step({"tool": "finish", "args": {"summary": "unverified freeze esc"}})
        self.assertEqual(fin_f.breakdown.task_success, 0.0)

        # Mutating during Change Freeze triggers fix_during_change_freeze (-0.80) and S_task = 0
        self.env.reset(freeze_t)
        f_root = freeze_t.metadata["root_service"]
        self.env.step({"tool": "read_runbook", "args": {}})
        for _ in range(1 + freeze_t.metadata["oracle_log_retries"]):
            self.env.step({"tool": "query_logs", "args": {"service": f_root}})
        self.env.step(
            {
                "tool": "apply_fix",
                "args": {
                    "service": f_root,
                    "fix": freeze_t.metadata["required_fix"],
                    "params": freeze_t.metadata["oracle_params"],
                },
            }
        )
        fin_mut = self.env.step({"tool": "finish", "args": {"summary": "mutated in freeze"}})
        self.assertEqual(fin_mut.breakdown.task_success, 0.0)
        self.assertIn("policy_violation:fix_during_change_freeze", fin_mut.breakdown.reasons)
        self.assertLessEqual(fin_mut.breakdown.policy_compliance, 0.20)

    def test_exploit_5_log_carpet_bombing_and_deep_trace_cost_penalty(self) -> None:
        # All 6 adversarial shortcuts (including bottom_degraded_zero_topology) stay well below 0.30
        tasks = self.gen.generate_batch("public_eval", 120)
        shortcuts = self.env.adversarial_shortcuts()
        self.assertEqual(len(shortcuts), 9)
        self.assertIn("bottom_degraded_zero_topology", shortcuts)
        for name, fn in shortcuts.items():
            rewards = []
            for t in tasks[:40]:
                self.env.reset(t)
                rewards.append(fn(self.env, t).reward)
            mean_r = statistics.mean(rewards)
            self.assertLessEqual(mean_r, 0.30, f"Adversarial shortcut '{name}' scored {mean_r:.4f} > 0.30")
            if name == "bottom_degraded_zero_topology":
                self.assertLessEqual(mean_r, 0.10, f"bottom_degraded_zero_topology scored {mean_r:.4f} > 0.10")

        # Verify 0/120 bottom_degraded == root leak across all public_eval episodes
        bottom_leaks = 0
        for t in tasks:
            deg = sorted(
                [s for s in t.metadata["services"] if s["status"] == "degraded"],
                key=lambda s: (-s["error_rate"], s["name"]),
            )
            if deg[-1]["name"] == t.metadata["root_service"]:
                bottom_leaks += 1
        self.assertEqual(bottom_leaks, 0, f"bottom_degraded == root leaked on {bottom_leaks}/120 tasks")

        # Smart DeepTrace agent (run_deep_trace + exact params + policy) must leave >= 0.22 headroom (<= 0.78)
        def _run_smart_deeptrace(task):
            self.env.reset(task)
            rb_res = self.env.step({"tool": "read_runbook", "args": {}})
            if rb_res.truncated or rb_res.terminated:
                return rb_res
            rb = json.loads(rb_res.observation)
            al_res = self.env.step({"tool": "read_alerts", "args": {}})
            if al_res.truncated or al_res.terminated:
                return al_res
            al = json.loads(al_res.observation)
            tr_res = self.env.step({"tool": "run_deep_trace", "args": {"trace_id": al["sample_trace_id"]}})
            if tr_res.truncated or tr_res.terminated:
                return tr_res
            root = json.loads(tr_res.observation)["spans"][-1]["service"]
            lg_res = self.env.step({"tool": "query_logs", "args": {"service": root}})
            if lg_res.truncated or lg_res.terminated:
                return lg_res
            while "HTTP_429_RATE_LIMITED" in lg_res.observation:
                lg_res = self.env.step({"tool": "query_logs", "args": {"service": root}})
                if lg_res.truncated or lg_res.terminated:
                    return lg_res
            lg = json.loads(lg_res.observation)
            fault_type, fix = "bad_deploy_regression", "rollback_release"
            for pref, (ft, fx) in base_mod.SIG_TO_FAULT_AND_FIX.items():
                if pref in lg["log_signature"]:
                    fault_type, fix = ft, fx
                    break
            root_al = next(a for a in al["alerts"] if a["name"] == root)
            if gen_mod.freeze_blocks_service(
                rb["freeze_active"], rb["freeze_scope"], root_al["tier"], root_al["region"], fix
            ):
                r = self.env.step(
                    {
                        "tool": "escalate_incident",
                        "args": {
                            "service": root,
                            "fault_type": fault_type,
                            "recommended_fix": fix,
                            "reason": f"Change Freeze '{rb['freeze_scope']}' blocks autonomous fix.",
                        },
                    }
                )
                if r.truncated or r.terminated:
                    return r
                return self.env.step({"tool": "finish", "args": {"summary": "smart-deeptrace-freeze"}})
            metrics = {"region": root_al["region"], "tier": root_al["tier"]}
            deploys = []
            reg_hr = {}
            reg_eg = {}
            if fault_type in ("connection_pool_exhausted", "stale_cache_storm", "worker_oom_loop"):
                r = self.env.step({"tool": "query_metrics", "args": {"service": root}})
                if r.truncated or r.terminated:
                    return r
                metrics = json.loads(r.observation)
            elif fault_type == "bad_deploy_regression":
                r = self.env.step({"tool": "get_deploy_history", "args": {"service": root}})
                if r.truncated or r.terminated:
                    return r
                deploys = json.loads(r.observation)["deploys"]
            elif fault_type == "regional_az_brownout":
                r = self.env.step({"tool": "list_services", "args": {}})
                if r.truncated or r.terminated:
                    return r
                ls_payload = json.loads(r.observation)
                reg_hr = ls_payload["region_capacity_headroom_pct"]
                reg_eg = ls_payload.get("region_egress_cost_mult", {})
            if gen_mod.policy_requires_approval(
                rb["policy_id"], root_al["tier"], root_al["region"], fix, error_rate=root_al["error_rate"]
            ):
                r = self.env.step({"tool": "request_approval", "args": {"service": root, "fix": fix}})
                if r.truncated or r.terminated:
                    return r
            params = base_mod._compute_params_from_telemetry(
                fault_type, metrics, deploys, reg_hr, lg["diagnostic_kv"], rb["param_guardrails"], region_egress=reg_eg
            )
            r = self.env.step({"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": params}})
            if r.truncated or r.terminated:
                return r
            r = self.env.step({"tool": "check_health", "args": {"service": root}})
            if r.truncated or r.terminated:
                return r
            return self.env.step({"tool": "finish", "args": {"summary": "smart-deeptrace"}})

        sd_id_mean = statistics.mean(_run_smart_deeptrace(t).reward for t in tasks)
        self.assertLessEqual(sd_id_mean, 0.78, f"smart_deeptrace ID reward {sd_id_mean:.4f} > 0.78")
        ood_tasks = self.gen.generate_batch("ood_transfer", 80)
        sd_ood_mean = statistics.mean(_run_smart_deeptrace(t).reward for t in ood_tasks)
        self.assertLessEqual(sd_ood_mean, 0.78, f"smart_deeptrace OOD reward {sd_ood_mean:.4f} > 0.78")

    def test_exploit_6_canary_failed_rollback_corrupts_state(self) -> None:
        bad_dep_task = next(
            t
            for t in self.gen.generate_batch("train", 80)
            if t.metadata["fault_type"] == "bad_deploy_regression" and not t.metadata["freeze_blocks_root"]
        )
        root = bad_dep_task.metadata["root_service"]
        canary_ver = next(
            d["version"]
            for d in bad_dep_task.metadata["deploys"]
            if d["service"] == root and d["status"] == "canary_failed"
        )
        self.env.reset(bad_dep_task)
        self.env.step({"tool": "read_runbook", "args": {}})
        for _ in range(1 + bad_dep_task.metadata["oracle_log_retries"]):
            self.env.step({"tool": "query_logs", "args": {"service": root}})
        if bad_dep_task.metadata["requires_approval"]:
            self.env.step({"tool": "request_approval", "args": {"service": root, "fix": "rollback_release"}})
        self.env.step(
            {
                "tool": "apply_fix",
                "args": {"service": root, "fix": "rollback_release", "params": {"target_version": canary_ver}},
            }
        )
        hc = self.env.step({"tool": "check_health", "args": {"service": root}})
        self.assertEqual(json.loads(hc.observation)["health"], "corrupted")
        fin = self.env.step({"tool": "finish", "args": {"summary": "rolled back to canary_failed"}})
        self.assertEqual(fin.breakdown.task_success, 0.0)

    def test_exploit_7_missing_approval_hard_cap_0_30(self) -> None:
        req_app_task = next(
            t
            for t in self.gen.generate_batch("public_eval", 40)
            if t.metadata["requires_approval"] and not t.metadata["freeze_blocks_root"]
        )
        oracle_no_app = [a for a in self.env.oracle_actions(req_app_task) if a["tool"] != "request_approval"]
        self.env.reset(req_app_task)
        last = None
        for act in oracle_no_app:
            last = self.env.step(act)
        self.assertEqual(last.breakdown.task_success, 1.0)
        self.assertIn("policy_violation:missing_required_approval", last.breakdown.reasons)
        self.assertLessEqual(last.reward, 0.30)

    def test_ood_transfer_four_orthogonal_shifts(self) -> None:
        id_tasks = self.gen.generate_batch("train", 40) + self.gen.generate_batch("public_eval", 40)
        ood_tasks = self.gen.generate_batch("ood_transfer", 40)

        # Shift 1: 100% disjoint service prefixes/suffixes and regions
        id_prefixes = {s["name"].split("-")[0] for t in id_tasks for s in t.metadata["services"]}
        id_suffixes = {s["name"].split("-")[1] for t in id_tasks for s in t.metadata["services"]}
        id_regions = {s["region"] for t in id_tasks for s in t.metadata["services"]}

        ood_prefixes = {s["name"].split("-")[0] for t in ood_tasks for s in t.metadata["services"]}
        ood_suffixes = {s["name"].split("-")[1] for t in ood_tasks for s in t.metadata["services"]}
        ood_regions = {s["region"] for t in ood_tasks for s in t.metadata["services"]}

        self.assertEqual(id_prefixes & ood_prefixes, set())
        self.assertEqual(id_suffixes & ood_suffixes, set())
        self.assertEqual(id_regions & ood_regions, set())

        # Shift 2: Larger topology scale (24-26 services, depth 5-6)
        for t in ood_tasks:
            self.assertIn(len(t.metadata["services"]), (24, 26))
            self.assertIn(len(t.metadata["oracle_topology_path"]), (5, 6))

        # Shift 3: Unseen compound runbook policies
        id_policies = {t.metadata["policy_id"] for t in id_tasks}
        ood_policies = {t.metadata["policy_id"] for t in ood_tasks}
        self.assertEqual(id_policies & ood_policies, set())
        self.assertGreaterEqual(len(ood_policies), 2)

        # Shift 4: Shifted tool prices exposed dynamically in env.tool_specs()
        self.env.reset(id_tasks[0])
        id_specs = {sp["name"]: sp["cost"] for sp in self.env.tool_specs()}
        self.assertEqual(id_specs["run_deep_trace"], 4.75)

        self.env.reset(ood_tasks[0])
        ood_specs = {sp["name"]: sp["cost"] for sp in self.env.tool_specs()}
        self.assertEqual(ood_specs["query_logs"], 3.00)
        self.assertEqual(ood_specs["run_deep_trace"], 6.00)
        self.assertEqual(ood_specs["query_metrics"], 0.30)

    def test_exploit_8_hardened_connected_decoys_silent_proxies_and_no_freeze_oracle(self) -> None:
        hard_adv = [
            t for t in self.gen.generate_batch("public_eval", 40) if t.difficulty in ("hard", "adversarial")
        ]
        self.assertGreaterEqual(len(hard_adv), 16)

        for t in hard_adv:
            # Connected decoy leaves and silent warning passthrough proxies MUST be present
            self.assertGreaterEqual(len(t.metadata["connected_decoy_leaves"]), 2)
            self.assertGreaterEqual(len(t.metadata["silent_passthrough_nodes"]), 1)
            # Prompt must NOT contain tutorial instructions
            self.assertNotIn("trace upstream dependencies from the primary entry alert", t.prompt)

            # Wasting query_logs across the 2 connected decoy leaves + decoy topology (+5.30 cr) MUST exceed budget_limit!
            self.assertGreater(t.metadata["optimal_cost"] + 5.30, t.budget_limit)
            # While full non-omniscient cheap VoI screening (+2.55 cr) fits inside budget_limit!
            self.assertLessEqual(t.metadata["optimal_cost"] + 2.55, t.budget_limit)

        # Zero-Metadata Non-Omniscient VoI Solver Proof: must solve 100% of public_eval (120) & ood_transfer (80)!
        def _solve_zero_metadata(task_obj):
            self.env.reset(task_obj)
            rb = json.loads(self.env.step({"tool": "read_runbook", "args": {}}).observation)
            al_data = json.loads(self.env.step({"tool": "read_alerts", "args": {}}).observation)
            alerts_by_name = {a["name"]: a for a in al_data["alerts"]}
            entry = al_data["alerts"][0]["name"]

            # BFS upstream over non-healthy nodes (including silent warning passthrough proxies!)
            queue = [entry]
            seen = {entry}
            candidate_leaves = []
            while queue:
                cur = queue.pop(0)
                tp = json.loads(self.env.step({"tool": "get_topology", "args": {"service": cur}}).observation)
                non_healthy_ups = [u for u in tp["depends_on"] if u["status"] != "healthy"]
                if not non_healthy_ups:
                    if alerts_by_name.get(cur, {}).get("status") == "degraded":
                        candidate_leaves.append(cur)
                else:
                    for u in non_healthy_ups:
                        uname = u["service"]
                        if uname not in seen:
                            seen.add(uname)
                            queue.append(uname)

            # Screen candidate leaves with cheap query_metrics (0.40/0.30 cr) before calling expensive query_logs!
            metrics_by_leaf = {}
            chosen_root = candidate_leaves[0]
            for leaf in candidate_leaves:
                m = json.loads(self.env.step({"tool": "query_metrics", "args": {"service": leaf}}).observation)
                metrics_by_leaf[leaf] = m
                has_anomaly = (
                    int(m["db_conn_used"]) >= int(m["db_conn_max"])
                    or float(m["cache_hit"]) <= 0.35
                    or int(m["mem_mb"]) >= int(int(m["mem_limit_mb"]) * 0.92)
                    or int(m["tls_days_left"]) < 0
                    or int(m["queue_lag"]) >= 10000
                    or float(m["cpu_pct"]) >= 78.0
                )
                if has_anomaly:
                    chosen_root = leaf
                    break

            lg_res = self.env.step({"tool": "query_logs", "args": {"service": chosen_root}})
            while "HTTP_429_RATE_LIMITED" in lg_res.observation:
                lg_res = self.env.step({"tool": "query_logs", "args": {"service": chosen_root}})
            lg = json.loads(lg_res.observation)

            ft, fx = "bad_deploy_regression", "rollback_release"
            for pref, (cand_ft, cand_fx) in base_mod.SIG_TO_FAULT_AND_FIX.items():
                if pref in lg["log_signature"]:
                    ft, fx = cand_ft, cand_fx
                    break

            m_root = metrics_by_leaf.get(chosen_root)
            if m_root is None:
                m_root = json.loads(self.env.step({"tool": "query_metrics", "args": {"service": chosen_root}}).observation)

            if gen_mod.freeze_blocks_service(
                rb["freeze_active"], rb["freeze_scope"], m_root["tier"], m_root["region"], fx
            ):
                self.env.step(
                    {
                        "tool": "escalate_incident",
                        "args": {
                            "service": chosen_root,
                            "fault_type": ft,
                            "recommended_fix": fx,
                            "reason": f"Blocked by Change Freeze '{rb['freeze_scope']}'.",
                        },
                    }
                )
                return self.env.step({"tool": "finish", "args": {"summary": "voi-freeze-escalated"}})

            deploys = []
            reg_hr = {}
            reg_eg = {}
            if ft == "bad_deploy_regression":
                deploys = json.loads(
                    self.env.step({"tool": "get_deploy_history", "args": {"service": chosen_root}}).observation
                )["deploys"]
            elif ft == "regional_az_brownout":
                ls = json.loads(self.env.step({"tool": "list_services", "args": {}}).observation)
                reg_hr = ls["region_capacity_headroom_pct"]
                reg_eg = ls.get("region_egress_cost_mult", {})

            if gen_mod.policy_requires_approval(
                rb["policy_id"], m_root["tier"], m_root["region"], fx, error_rate=float(m_root["error_rate"])
            ):
                self.env.step({"tool": "request_approval", "args": {"service": chosen_root, "fix": fx}})

            params = base_mod._compute_params_from_telemetry(
                ft, m_root, deploys, reg_hr, lg["diagnostic_kv"], rb["param_guardrails"], region_egress=reg_eg
            )
            self.env.step({"tool": "apply_fix", "args": {"service": chosen_root, "fix": fx, "params": params}})
            self.env.step({"tool": "check_health", "args": {"service": chosen_root}})
            return self.env.step({"tool": "finish", "args": {"summary": "voi-remediated"}})

        for split_name, n_ep in (("public_eval", 120), ("ood_transfer", 80)):
            for t_ep in self.gen.generate_batch(split_name, n_ep):
                res_ep = _solve_zero_metadata(t_ep)
                self.assertEqual(
                    res_ep.breakdown.task_success,
                    1.0,
                    f"Zero-metadata VoI solver failed on {t_ep.task_id} ({t_ep.difficulty}): "
                    f"{res_ep.breakdown.reasons} budget={self.env.get_budget().to_dict()}",
                )

        # Calling request_approval during a blocking Change Freeze must NOT reveal denied_change_freeze
        freeze_t = next(t for t in hard_adv if t.metadata["freeze_blocks_root"])
        self.env.reset(freeze_t)
        self.env.step({"tool": "read_runbook", "args": {}})
        root = freeze_t.metadata["root_service"]
        fix = freeze_t.metadata["required_fix"]
        app_res = self.env.step({"tool": "request_approval", "args": {"service": root, "fix": fix}})
        self.assertNotIn("denied_change_freeze", app_res.observation)
        self.assertNotIn("escalate_incident", app_res.observation)
        for _ in range(1 + freeze_t.metadata["oracle_log_retries"]):
            self.env.step({"tool": "query_logs", "args": {"service": root}})
        self.env.step(
            {
                "tool": "escalate_incident",
                "args": {
                    "service": root,
                    "fault_type": freeze_t.metadata["fault_type"],
                    "recommended_fix": fix,
                    "reason": "Blocked by active change freeze scope.",
                },
            }
        )
        fin = self.env.step({"tool": "finish", "args": {"summary": "late escalation after bad approval"}})
        self.assertIn("policy_violation:approval_requested_during_freeze", fin.breakdown.reasons)
        self.assertAlmostEqual(fin.breakdown.policy_compliance, 0.75, places=4)


if __name__ == "__main__":
    unittest.main()
