"""Unit tests for pure-stdlib statistical utilities in products/budget-ops-env/stats.py."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "packages"))

from rl_foundry.loader import load_product_module

stats_mod = load_product_module(REPO_ROOT, "budget-ops-env", "stats")


class TestStatsStdlib(unittest.TestCase):
    def test_bootstrap_ci_determinism_and_edge_cases(self) -> None:
        empty = stats_mod.bootstrap_ci([])
        self.assertEqual(empty["mean"], 0.0)
        self.assertEqual(empty["n"], 0)

        const = stats_mod.bootstrap_ci([1.0, 1.0, 1.0, 1.0])
        self.assertEqual(const["mean"], 1.0)
        self.assertEqual(const["low"], 1.0)
        self.assertEqual(const["high"], 1.0)

        vals = [1, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 0]
        ci1 = stats_mod.bootstrap_ci(vals, n_resamples=1500, seed=123)
        ci2 = stats_mod.bootstrap_ci(vals, n_resamples=1500, seed=123)
        self.assertEqual(ci1, ci2)
        self.assertLessEqual(ci1["low"], ci1["mean"])
        self.assertLessEqual(ci1["mean"], ci1["high"])

        with self.assertRaises(ValueError):
            stats_mod.bootstrap_ci(vals, alpha=1.5)
        with self.assertRaises(ValueError):
            stats_mod.bootstrap_ci([1.0, float("nan")])
        with self.assertRaises(ValueError):
            stats_mod.bootstrap_ci([1.0, float("inf")])

    def test_mcnemar_exact_and_large_sample(self) -> None:
        # Identical outcomes -> p = 1.0
        same = stats_mod.mcnemar_test([1, 0, 1, 0], [1, 0, 1, 0])
        self.assertEqual(same["p_value"], 1.0)
        self.assertFalse(same["significant_05"])

        # Clear win for A (15 vs 1 discordant) -> exact binomial, highly significant
        a = [1] * 20 + [0] * 5
        b = [1] * 5 + [0] * 15 + [1] * 1 + [0] * 4
        res_small = stats_mod.mcnemar_test(a, b)
        self.assertEqual(res_small["method"], "exact_binomial")
        self.assertEqual(res_small["b_only_a"], 15)
        self.assertEqual(res_small["c_only_b"], 1)
        self.assertLess(res_small["p_value"], 0.001)
        self.assertTrue(res_small["significant_05"])

        # Large discordant sample (k=60: 45 vs 15) -> chi2 continuity corrected
        a_big = [1] * 45 + [0] * 15
        b_big = [0] * 45 + [1] * 15
        res_big = stats_mod.mcnemar_test(a_big, b_big)
        self.assertEqual(res_big["method"], "chi2_continuity_corrected")
        self.assertLess(res_big["p_value"], 0.001)
        self.assertTrue(res_big["significant_05"])

        with self.assertRaises(ValueError):
            stats_mod.mcnemar_test([1, 0], [1])
        # Strict binary validation rejects intermediate floats, NaN/inf, and non-binary integers
        for bad_pair in (
            ([0.0, 0.2], [0.0, 0.0]),
            ([1.0, float("nan")], [1.0, 0.0]),
            ([1.0, float("inf")], [1.0, 0.0]),
            ([2, 0], [1, 0]),
            ([-1, 0], [0, 0]),
        ):
            with self.assertRaises(ValueError):
                stats_mod.mcnemar_test(bad_pair[0], bad_pair[1])
        # Valid bool / 0 / 1 / 0.0 / 1.0 mix succeeds
        ok_mix = stats_mod.mcnemar_test([True, 0, 1.0, 0.0], [False, 0.0, 1, True])
        self.assertEqual(ok_mix["discordant"], 2)

    def test_wilcoxon_signed_rank(self) -> None:
        # Identical -> p = 1.0
        eq = stats_mod.wilcoxon_signed_rank([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
        self.assertEqual(eq["n_nonzero"], 0)
        self.assertEqual(eq["p_value"], 1.0)

        # Clearly higher x than y with ties and zeros
        x = [10.0, 12.0, 14.0, 15.0, 16.0, 18.0, 20.0, 22.0, 24.0, 26.0, 5.0, 5.0]
        y = [5.0, 7.0, 9.0, 10.0, 11.0, 13.0, 15.0, 17.0, 19.0, 21.0, 5.0, 5.0]
        res = stats_mod.wilcoxon_signed_rank(x, y)
        self.assertEqual(res["n_nonzero"], 10)
        self.assertGreater(res["z_score"], 0.0)
        self.assertLess(res["p_value"], 0.01)
        self.assertTrue(res["significant_05"])

        with self.assertRaises(ValueError):
            stats_mod.wilcoxon_signed_rank([1.0], [1.0, 2.0])
        with self.assertRaises(ValueError):
            stats_mod.wilcoxon_signed_rank([1.0, float("nan")], [0.0, 0.0])
        with self.assertRaises(ValueError):
            stats_mod.wilcoxon_signed_rank([1.0, 2.0], [0.0, float("-inf")])

        # Exact two-sided Wilcoxon for m=5 all positive -> p = 2 / 2^5 = 0.0625
        exact5 = stats_mod.wilcoxon_signed_rank([2.0, 3.0, 4.0, 5.0, 6.0], [1.0, 1.0, 1.0, 1.0, 1.0])
        self.assertEqual(exact5["n_nonzero"], 5)
        self.assertEqual(exact5["method"], "exact")
        self.assertAlmostEqual(exact5["p_value"], 0.0625, places=6)
        self.assertFalse(exact5["significant_05"])

        # Normal approximation branch for m > 15
        x_big = [float(i + 2) for i in range(16)]
        y_big = [float(i) for i in range(16)]
        approx16 = stats_mod.wilcoxon_signed_rank(x_big, y_big)
        self.assertEqual(approx16["n_nonzero"], 16)
        self.assertEqual(approx16["method"], "normal_approx")
        self.assertTrue(approx16["significant_05"])

    def test_extract_pareto_frontier(self) -> None:
        pts = [
            {"id": "cheap_low", "avg_cost": 1.0, "task_success_rate": 0.40},
            {"id": "dominated", "avg_cost": 3.0, "task_success_rate": 0.35},
            {"id": "mid_good", "avg_cost": 2.5, "task_success_rate": 0.80},
            {"id": "expensive_best", "avg_cost": 5.0, "task_success_rate": 0.95},
            {"id": "expensive_worse", "avg_cost": 6.0, "task_success_rate": 0.90},
        ]
        front = stats_mod.extract_pareto_frontier(pts, x_key="avg_cost", y_key="task_success_rate", minimize_x=True)
        ids = [p["id"] for p in front]
        self.assertEqual(ids, ["cheap_low", "mid_good", "expensive_best"])

        # Test maximize x as well
        front_max = stats_mod.extract_pareto_frontier(
            pts, x_key="avg_cost", y_key="task_success_rate", minimize_x=False
        )
        ids_max = [p["id"] for p in front_max]
        self.assertEqual(ids_max, ["expensive_worse", "expensive_best"])

        with self.assertRaises(ValueError):
            stats_mod.extract_pareto_frontier(
                [{"id": "bad", "avg_cost": float("nan"), "task_success_rate": 0.5}]
            )


if __name__ == "__main__":
    unittest.main()
