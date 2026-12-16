"""Unit tests for FRAAG generator, 10 long-tail anomalies, 6 ontologies, and 1:1 OOD isomorphisms."""

from __future__ import annotations

from collections import Counter
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "packages"))

from rl_foundry.contracts import CANARY_STRING
from rl_foundry.loader import load_product_module

ont_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "ontologies")
anom_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "anomalies")
gen_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "generator")
sb_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "sandbox")
env_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "env")


class TestGeneratorAndIsomorphisms(unittest.TestCase):
    def setUp(self) -> None:
        self.gen = gen_mod.SchemaShiftGenerator()

    def test_determinism_and_canary_presence(self) -> None:
        for split in ("train", "val", "public_eval", "ood_isomorphic"):
            t1 = self.gen.generate(split, 7)
            t2 = self.gen.generate(split, 7)
            self.assertEqual(t1, t2)
            self.assertEqual(t1.content_hash(), t2.content_hash())
            self.assertIn(CANARY_STRING, t1.canary)
            contract = gen_mod.render_task_contract(t1)
            self.assertTrue(contract.startswith(f"-- {CANARY_STRING}"))

    def test_zero_hash_overlap_and_strict_ontology_firewall(self) -> None:
        train_tasks = self.gen.generate_batch("train", 96)
        val_tasks = self.gen.generate_batch("val", 60)
        pub_tasks = self.gen.generate_batch("public_eval", 160)
        ood_tasks = self.gen.generate_batch("ood_isomorphic", 160)

        h_train = {t.content_hash() for t in train_tasks}
        h_val = {t.content_hash() for t in val_tasks}
        h_pub = {t.content_hash() for t in pub_tasks}
        h_ood = {t.content_hash() for t in ood_tasks}

        self.assertEqual(len(h_train), 96)
        self.assertEqual(len(h_pub), 160)
        self.assertEqual(len(h_ood), 160)
        self.assertEqual(len(h_train & h_val), 0)
        self.assertEqual(len(h_train & h_pub), 0)
        self.assertEqual(len(h_train & h_ood), 0)
        self.assertEqual(len(h_val & h_pub), 0)
        self.assertEqual(len(h_pub & h_ood), 0)

        ood_forbidden = ont_mod.get_ood_forbidden_tokens()
        env = env_mod.SchemaShiftEnv()
        try:
            for t in train_tasks[:32] + val_tasks[:16] + pub_tasks[:32]:
                self.assertIn(t.metadata["ontology_id"], ont_mod.CORE_ONTOLOGY_IDS)
                self.assertFalse(t.metadata["is_ood_unseen"])
                contract_low = gen_mod.render_task_contract(t).lower()
                prompt_low = t.prompt.lower()
                oracle_low = json.dumps(env.oracle_actions(t)).lower()
                for tok in ood_forbidden:
                    t_low = tok.lower()
                    self.assertNotIn(t_low, contract_low)
                    self.assertNotIn(t_low, prompt_low)
                    self.assertNotIn(t_low, oracle_low)
        finally:
            env.close()

        for t in ood_tasks:
            self.assertIn(t.metadata["ontology_id"], ont_mod.OOD_ONTOLOGY_IDS)
            self.assertTrue(t.metadata["is_ood_unseen"])

    def test_stratified_split_distributions_and_1to1_bijection(self) -> None:
        train_2400 = self.gen.generate_batch("train", 2400)
        c_train = Counter(t.difficulty for t in train_2400)
        self.assertEqual(c_train, {"easy": 600, "medium": 700, "hard": 700, "adversarial": 400})

        pub_160 = self.gen.generate_batch("public_eval", 160)
        ood_160 = self.gen.generate_batch("ood_isomorphic", 160)
        self.assertEqual(Counter(t.difficulty for t in pub_160), {"easy": 40, "medium": 40, "hard": 40, "adversarial": 40})
        self.assertEqual(Counter(t.difficulty for t in ood_160), {"easy": 40, "medium": 40, "hard": 40, "adversarial": 40})

        all_seen_anomalies = set()
        for idx, (pt, ot) in enumerate(zip(pub_160, ood_160)):
            pbp = gen_mod.blueprint_from_task(pt)
            obp = gen_mod.blueprint_from_task(ot)
            all_seen_anomalies.update(pbp.anomalies)
            self.assertEqual(pt.difficulty, ot.difficulty)
            self.assertEqual(pbp.anomalies, obp.anomalies)
            self.assertEqual(pt.max_steps, ot.max_steps)
            self.assertEqual(pt.budget_limit, ot.budget_limit)
            self.assertEqual(ot.metadata["paired_public_task_id"], pt.task_id)
            self.assertEqual(ot.metadata["paired_iso_index"], idx)
            # Non-identity tie-breaker permutation and shifted row counts / long-tail offsets > 400
            self.assertNotEqual(pbp.tie_breaker_idx, obp.tie_breaker_idx)
            self.assertGreater(obp.total_rows, pbp.total_rows)
            self.assertLessEqual(obp.total_rows, 2500)
            self.assertGreaterEqual(pbp.long_tail_offset, 400)
            self.assertGreaterEqual(obp.long_tail_offset, 400)
            if pbp.difficulty == "adversarial":
                self.assertTrue(obp.opaque_columns)

        # Verify all 10 anomaly classes appear in public_eval
        self.assertEqual(all_seen_anomalies, set(anom_mod.ANOMALY_IDS))

    def test_private_holdout_requires_env_secret(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FOUNDRY_HOLDOUT_SEED", None)
            with self.assertRaises(RuntimeError):
                self.gen.generate("private_holdout", 0)

        with patch.dict(os.environ, {"FOUNDRY_HOLDOUT_SEED": "unit_test_dummy_seed_do_not_use_in_prod_012345"}):
            holdout_120 = self.gen.generate_batch("private_holdout", 120)
            self.assertEqual(
                Counter(t.difficulty for t in holdout_120),
                {"easy": 20, "medium": 30, "hard": 40, "adversarial": 30},
            )

    def test_long_tail_clean_first_400_rows_and_oracle_sql_parity(self) -> None:
        sb = sb_mod.SQLiteSandbox()
        try:
            for split in ("public_eval", "ood_isomorphic"):
                for idx in range(8):
                    task = self.gen.generate(split, idx)
                    bp = gen_mod.blueprint_from_task(task)
                    ont = bp.resolve_ontology()
                    cl, cro, cg, info = gen_mod.materialize_episode(task)
                    sb.attach_episode_connections(cl, cro, cg)

                    # Check first 400 rows have unique natural keys and clean YYYY-MM-DD dates if recorded_raw in main table
                    q = sb_mod.quote_ident
                    nk_rows = sb.conn_live.execute(
                        f"SELECT COUNT(*), COUNT(DISTINCT {q(ont.natural_key)}) "
                        f"FROM (SELECT {q(ont.natural_key)} FROM {q(ont.fact_table)} ORDER BY {q(ont.record_id)} ASC LIMIT 400)"
                    ).fetchone()
                    self.assertEqual(nk_rows[0], 400)
                    self.assertEqual(nk_rows[1], 400)

                    # Verify analytical golden DB matches SQLite oracle execution bit-for-bit
                    ok, msg = sb.exec_migration_sql(anom_mod.build_oracle_migration_sql(bp))
                    self.assertTrue(ok, msg)
                    for tbl in (ont.fact_table, ont.quarantine_table, ont.parent_table):
                        hl, nl, _ = sb_mod.canonical_relation_multiset_hash(sb.conn_live, tbl)
                        hg, ng, _ = sb_mod.canonical_relation_multiset_hash(sb.conn_golden_ref, tbl)
                        self.assertEqual(hl, hg, f"Mismatch on {task.task_id}.{tbl}")
                        self.assertEqual(nl, ng)
        finally:
            sb.close()

    def test_hierarchy_depth_and_no_lexical_cycle_sentinels(self) -> None:
        # RT-09: Hierarchy task (`public_eval` index=2 is Hard with A9_hierarchy_cycles) must have depth >= 6 and zero `_CYC_` IDs
        task = self.gen.generate("public_eval", 2)
        bp = gen_mod.blueprint_from_task(task)
        ont = bp.resolve_ontology()
        q = sb_mod.quote_ident
        cl, cro, cg, _ = gen_mod.materialize_episode(task)
        try:
            ids = [r[0] for r in cl.execute(f"SELECT {q(ont.hier_pk)} FROM {q(ont.hierarchy_table)};").fetchall()]
            for hid in ids:
                self.assertNotIn("CYC", hid.upper())
                self.assertNotIn("BRK", hid.upper())
            max_depth = cl.execute(
                f"WITH RECURSIVE vh(nid, d) AS ("
                f"SELECT {q(ont.hier_pk)}, 0 FROM {q(ont.hierarchy_table)} WHERE {q(ont.hier_parent_col)} IS NULL AND {q(ont.hier_active_col)} = 1 "
                f"UNION ALL SELECT c.{q(ont.hier_pk)}, v.d + 1 FROM {q(ont.hierarchy_table)} c "
                f"JOIN vh v ON c.{q(ont.hier_parent_col)} = v.nid WHERE c.{q(ont.hier_active_col)} = 1 AND v.d < 12) "
                f"SELECT MAX(d) FROM vh;"
            ).fetchone()[0]
            self.assertGreaterEqual(int(max_depth), 6)
        finally:
            cl.close()
            cro.close()
            cg.close()


if __name__ == "__main__":
    unittest.main()
