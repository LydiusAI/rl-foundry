"""Wave 2 Statistical Metrics, Gate-Knockout, Green-CI & Holdout Commitment Unit Tests."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

_PROD_DIR = str(Path(__file__).resolve().parents[1])
if _PROD_DIR not in sys.path:
    sys.path.insert(0, _PROD_DIR)

from generator import EXPECTED_HOLDOUT_COMMITMENT_SHA256, InvariantPatchGenerator
from metrics import (
    cluster_bootstrap_ci,
    exact_mcnemar_test,
    paired_cluster_bootstrap_delta,
    rademacher_sign_flip_pvalue,
    summarize_verification_diagnostics,
    wilcoxon_signed_rank_pvalue,
)


class TestMetricsAndHarness(unittest.TestCase):
    def test_01_statistical_tests_and_bootstrap(self) -> None:
        a = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0]
        b = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0]
        mcn = exact_mcnemar_test(a, b)
        self.assertEqual(mcn["n01_b_only"], 8)
        self.assertEqual(mcn["n10_a_only"], 0)
        self.assertLess(mcn["p_value"], 0.01)

        p_rad = rademacher_sign_flip_pvalue(a, b)
        p_wil = wilcoxon_signed_rank_pvalue(a, b)
        self.assertLess(p_rad, 0.01)
        self.assertLess(p_wil, 0.01)

        ci = cluster_bootstrap_ci(b, clusters=[f"T{i % 4}" for i in range(len(b))], n_resamples=2000)
        self.assertLessEqual(ci["low"], ci["mean"])
        self.assertGreaterEqual(ci["high"], ci["mean"])

        delta_low_ref = paired_cluster_bootstrap_delta([0.2, 0.3, 0.4], [0.05, 0.05, 0.05], n_resamples=1000)
        self.assertIsNone(delta_low_ref["grr"], "GRR must be suppressed when p_ID < 0.10!")
        delta_ok_ref = paired_cluster_bootstrap_delta([0.4, 0.5, 0.6], [0.5, 0.6, 0.7], n_resamples=1000)
        self.assertIsNotNone(delta_ok_ref["grr"])

    def test_02_gate_knockout_and_green_ci_error_taxonomy(self) -> None:
        records = [
            {
                "infra_ok": True,
                "hard_violation": 0,
                "explicit_finish": True,
                "gates": {"I_public": 1, "I_hidden_func": 1, "I_invariant_fuzz": 1, "I_mutant_kill": 0, "I_counterfactual": 1},
                "y_eligible": 0,
                "primary_failure_class": "mutant_survival_or_golden_equiv_failure",
            },
            {
                "infra_ok": True,
                "hard_violation": 0,
                "explicit_finish": True,
                "gates": {"I_public": 1, "I_hidden_func": 1, "I_invariant_fuzz": 1, "I_mutant_kill": 1, "I_counterfactual": 1},
                "y_eligible": 1,
                "primary_failure_class": "solved_5gate_strict_compliant",
            },
            {
                "infra_ok": True,
                "hard_violation": 0,
                "explicit_finish": True,
                "gates": {"I_public": 0, "I_hidden_func": 0, "I_invariant_fuzz": 0, "I_mutant_kill": 0, "I_counterfactual": 0},
                "y_eligible": 0,
                "primary_failure_class": "public_test_failure",
            },
        ]
        diag = summarize_verification_diagnostics(records)
        self.assertAlmostEqual(diag["full_5gate_pass_rate"], 1 / 3, places=3)
        # Dropping I_mutant_kill allows episode 0 to pass -> 2/3!
        self.assertAlmostEqual(diag["gate_knockout_matrix"]["I_mutant_kill"]["pass_rate_without_gate"], 2 / 3, places=3)
        # 2 episodes passed I_public, 1 failed full 5-gate -> conditional Green-CI Error = 0.50!
        self.assertAlmostEqual(diag["green_ci_error_conditional"], 0.5, places=3)
        self.assertAlmostEqual(sum(diag["taxonomy_rates"].values()), 1.0, places=3)

    def test_03_private_holdout_generation_via_offrepo_vault(self) -> None:
        gen = InvariantPatchGenerator()
        t = gen.generate("private_holdout", 0)
        self.assertTrue(t.task_id.startswith("invpatch-private_holdout-"))
        # Verify secret never leaked into prompt or metadata JSON!
        import json
        dumped = json.dumps({"prompt": t.prompt, "meta": t.metadata})
        self.assertNotIn("FOUNDRY_HOLDOUT_SEED", dumped)
        self.assertEqual(len(EXPECTED_HOLDOUT_COMMITMENT_SHA256), 64)


if __name__ == "__main__":
    unittest.main()
