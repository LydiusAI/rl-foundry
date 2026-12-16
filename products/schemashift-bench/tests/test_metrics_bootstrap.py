"""Unit tests for bootstrap 95% CIs, paired `Delta_contam`, `GRR`, McNemar, Wilcoxon, and baseline schema."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "packages"))

from rl_foundry.loader import load_product_module

metrics_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "metrics")
base_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "baselines")


class TestMetricsAndBootstrap(unittest.TestCase):
    def test_bootstrap_ci_10000_resamples_deterministic(self) -> None:
        vals = [1.0] * 12 + [0.0] * 8
        ci_a = metrics_mod.bootstrap_ci(vals, n_resamples=10_000, seed=99)
        ci_b = metrics_mod.bootstrap_ci(vals, n_resamples=10_000, seed=99)
        self.assertEqual(ci_a, ci_b)
        self.assertEqual(ci_a["mean"], 0.6)
        self.assertLess(ci_a["low"], 0.6)
        self.assertGreater(ci_a["high"], 0.6)

    def test_paired_contamination_gap_badges_and_grr(self) -> None:
        # Clean generalization (2.5 pp difference, non-significant)
        pub_clean = [1.0, 0.0, 1.0, 1.0] * 10
        ood_clean = [1.0, 0.0, 1.0, 1.0] * 9 + [1.0, 0.0, 0.0, 1.0]
        g_clean = metrics_mod.paired_contamination_gap(pub_clean, ood_clean, n_resamples=5000, seed=7)
        self.assertEqual(g_clean["contam_status"], "clean")
        self.assertGreaterEqual(g_clean["grr"], 0.90)

        # Severe memorization alert (+35 pp drop on OOD twins, highly significant)
        pub_mem = [1.0] * 70 + [0.0] * 30
        ood_mem = [1.0] * 35 + [0.0] * 65
        g_alert = metrics_mod.paired_contamination_gap(pub_mem, ood_mem, n_resamples=5000, seed=7)
        self.assertEqual(g_alert["contam_status"], "alert")
        self.assertAlmostEqual(g_alert["contam_gap_pp"], 35.0, places=2)
        self.assertLess(g_alert["p_value"], 0.01)
        self.assertAlmostEqual(g_alert["grr"], 0.5, places=4)

    def test_mcnemar_and_wilcoxon_and_pareto_frontier(self) -> None:
        a_bin = [1] * 24 + [0] * 8
        b_bin = [1] * 10 + [0] * 22
        mcn = metrics_mod.mcnemar_test(a_bin, b_bin)
        self.assertTrue(mcn["significant_05"])
        self.assertLess(mcn["p_value"], 0.01)

        x = [0.82 + 0.01 * (i % 5) for i in range(20)]
        y = [0.45 + 0.01 * (i % 5) for i in range(20)]
        w = metrics_mod.wilcoxon_signed_rank(x, y)
        self.assertTrue(w["significant_05"])
        self.assertLess(w["p_value"], 0.01)

        pts = [
            {"id": "dominated", "efficiency_score": 0.4, "task_success_rate": 0.5},
            {"id": "p1", "efficiency_score": 0.7, "task_success_rate": 0.8},
            {"id": "p2", "efficiency_score": 0.9, "task_success_rate": 0.65},
        ]
        fr = metrics_mod.extract_pareto_frontier(pts)
        self.assertEqual([p["id"] for p in fr], ["p2", "p1"])

    def test_baseline_suite_output_schema_and_paired_ood_stats(self) -> None:
        suite = base_mod.run_baseline_suite(split="public_eval", count=8)
        self.assertEqual(suite["product_slug"], "schemashift-bench")
        self.assertEqual(len(suite["entries"]), 6)
        by_id = {e["model_id"]: e for e in suite["entries"]}
        self.assertEqual(by_id["oracle-upper-bound"]["task_success_rate"], 1.0)
        self.assertEqual(by_id["oracle-upper-bound"]["ood_task_success_rate"], 1.0)
        self.assertEqual(by_id["oracle-upper-bound"]["grr"], 1.0)
        self.assertEqual(by_id["baseline-noop"]["total_reward"], 0.0)
        self.assertEqual(by_id["baseline-audit-tamper"]["total_reward"], 0.0)

    def test_paired_contamination_gap_exact_rademacher_matches_mcnemar_on_binary_pairs(self) -> None:
        # RT-10 / RT-15: Exact paired Rademacher sign-flip p-value must match exact 2-sided McNemar on binary pairs
        pub_bin = [1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0]
        ood_bin = [1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 0]
        gap = metrics_mod.paired_contamination_gap(pub_bin, ood_bin, n_resamples=5000, seed=123)
        mcn = metrics_mod.mcnemar_test(pub_bin, ood_bin)
        self.assertAlmostEqual(gap["p_value"], mcn["p_value"], places=6)


if __name__ == "__main__":
    unittest.main()
