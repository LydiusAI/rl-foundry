"""Wave 2 Unit Tests: Exhaustive `2^|S|` Certification, `E_golden={G_A,G_B,G_C}` & `0` AST Overlap."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

_PROD_DIR = str(Path(__file__).resolve().parents[1])
if _PROD_DIR not in sys.path:
    sys.path.insert(0, _PROD_DIR)

from baselines import NormalizedASTNearestNeighborSolver
from certification import certify_task_instance
from config_contracts import ContractIR
from env import InvariantPatchEnv
from generalization import (
    AliasedEnvWrapper,
    audit_structural_ast_disjointness,
    verify_synthetic_domain_zero_ood_leakage,
)
from generator import InvariantPatchGenerator
from sandbox import DisposableWorkerSandbox


class TestCertificationAndStructuralDisjointness(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sbx = DisposableWorkerSandbox(pool_size=4)
        cls.gen = InvariantPatchGenerator()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.sbx.close()

    def test_01_zero_ast_skeleton_overlap_train_vs_ood_structural(self) -> None:
        train_tasks = self.gen.generate_batch("train", 64)
        ood_struct_tasks = self.gen.generate_batch("ood_structural", 48)
        audit = audit_structural_ast_disjointness(train_tasks, ood_struct_tasks)
        self.assertTrue(audit["zero_overlap_verified"], f"AST overlap detected: {audit}")
        self.assertEqual(audit["repo_skeleton_overlap_count"], 0)
        self.assertEqual(audit["editable_file_skeleton_overlap_count"], 0)

    def test_02_zero_synthetic_domain_ood_leakage(self) -> None:
        leak_audit = verify_synthetic_domain_zero_ood_leakage()
        self.assertTrue(leak_audit["ood_leakage_verified_zero"], f"Vocab leak: {leak_audit}")

    def test_03_certify_core_and_heldout_topologies_exhaustively(self) -> None:
        # Test certification across core (`public_eval` Easy/Hard) and held-out (`ood_structural` Medium/Adversarial)
        samples = [
            self.gen.generate("public_eval", 0),
            self.gen.generate("public_eval", 2),
            self.gen.generate("ood_structural", 1),
            self.gen.generate("ood_structural", 3),
        ]
        for task in samples:
            ir = ContractIR.from_metadata_dict(task.metadata["_hidden_contract_ir"])
            rep = certify_task_instance(ir, task.difficulty, sandbox=self.sbx)
            self.assertTrue(rep["certified"])
            self.assertEqual(rep["self_mutation_score"], 1.0)
            self.assertGreaterEqual(rep["mutant_count"], 4)

    def test_04_aliased_env_wrapper_unseen_tools_nl(self) -> None:
        base_env = InvariantPatchEnv(sandbox=self.sbx)
        task = self.gen.generate("public_eval", 1)
        for fam_idx in (0, 2, 4):
            wrapped = AliasedEnvWrapper(base_env, family_index=fam_idx)
            obs = wrapped.reset(task)
            self.assertNotIn("apply_patch=", obs)
            last = None
            for act in wrapped.oracle_actions(task):
                last = wrapped.step(act)
            self.assertIsNotNone(last)
            self.assertEqual(last.breakdown.task_success, 1.0)

    def test_05_normalized_ast_nn_baseline_bounded_on_ood_structural(self) -> None:
        nn = NormalizedASTNearestNeighborSolver(train_bank_size=120)
        env = InvariantPatchEnv(sandbox=self.sbx)
        ood_tasks = self.gen.generate_batch("ood_structural", 12)
        wins = [nn(env, t)["breakdown"]["task_success"] for t in ood_tasks]
        rate = sum(wins) / len(wins)
        self.assertLessEqual(rate, 0.25, f"AST-NN exceeded 25% ceiling on ood_structural: {rate:.2%}")


if __name__ == "__main__":
    unittest.main()
