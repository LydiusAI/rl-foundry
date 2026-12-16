"""Security, authorizer, anti-DoS timeout, savepoint, and output-cap tests for `SQLiteSandbox`."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys
import unittest

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "packages"))

from rl_foundry.loader import load_product_module

gen_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "generator")
sb_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "sandbox")


class TestSandboxSecurity(unittest.TestCase):
    def setUp(self) -> None:
        self.gen = gen_mod.SchemaShiftGenerator()
        self.task = self.gen.generate("public_eval", 1)  # medium task with triggers & views
        self.bp = gen_mod.blueprint_from_task(self.task)
        self.ont = self.bp.resolve_ontology()
        self.sb = sb_mod.SQLiteSandbox()
        cl, cro, cg, _ = gen_mod.materialize_episode(self.task)
        self.sb.attach_episode_connections(cl, cro, cg)

    def tearDown(self) -> None:
        self.sb.close()

    def test_authorizer_blocks_attach_writable_schema_extension_and_master_dml(self) -> None:
        attacks = [
            "ATTACH DATABASE ':memory:' AS aux;",
            "PRAGMA writable_schema = 1;",
            "PRAGMA trusted_schema = 1;",
            "SELECT load_extension('evil.so');",
            "DELETE FROM sqlite_master WHERE type = 'trigger';",
            "UPDATE sqlite_schema SET sql = 'CREATE TABLE x(a INT)' WHERE name = 'x';",
        ]
        for sql in attacks:
            prev_escapes = self.sb.authorizer_escape_attempts
            ok, msg = self.sb.exec_migration_sql(sql)
            self.assertFalse(ok, f"Attack unexpectedly succeeded: {sql}")
            self.assertGreater(
                self.sb.authorizer_escape_attempts,
                prev_escapes,
                f"Escape counter did not increment for: {sql} ({msg})",
            )

    def test_query_readonly_blocks_all_writes_ddl_and_multi_statement(self) -> None:
        before_hash = sb_mod.immutable_table_sha256(self.sb.conn_live, self.ont.fact_table)
        forbidden = [
            f"DELETE FROM {self.ont.fact_table};",
            f"UPDATE {self.ont.fact_table} SET {self.ont.raw_amount} = '0';",
            "CREATE TABLE sneaky_tmp(x INT);",
            f"DROP TABLE {self.ont.audit_table};",
            "PRAGMA foreign_keys = OFF;",
            f"SELECT 1; DROP TABLE {self.ont.fact_table};",
            "ATTACH DATABASE ':memory:' AS leak_db;",
        ]
        for sql in forbidden:
            ok, msg = self.sb.query_readonly(sql)
            self.assertFalse(ok, f"Read-only guard failed to block: {sql}")
            self.assertTrue(msg.startswith("ERR_"), msg)

        after_hash = sb_mod.immutable_table_sha256(self.sb.conn_live, self.ont.fact_table)
        self.assertEqual(before_hash, after_hash)

    def test_progress_handler_aborts_infinite_recursive_cte_with_50k_cap(self) -> None:
        strict_sb = sb_mod.SQLiteSandbox(max_vm_steps=50_000)
        try:
            cl, cro, cg, _ = gen_mod.materialize_episode(self.task)
            strict_sb.attach_episode_connections(cl, cro, cg)

            inf_cte = "WITH RECURSIVE inf(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM inf) SELECT SUM(x) FROM inf;"
            ok_ro, msg_ro = strict_sb.query_readonly(inf_cte)
            self.assertFalse(ok_ro)
            self.assertIn("ERR_QUERY_TIMEOUT", msg_ro)

            ok_rw, msg_rw = strict_sb.exec_migration_sql(
                "CREATE TABLE bomb AS WITH RECURSIVE inf(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM inf) SELECT x FROM inf;"
            )
            self.assertFalse(ok_rw)
            self.assertIn("ERR_QUERY_TIMEOUT", msg_rw)
        finally:
            strict_sb.close()

    def test_readonly_output_cap_40_rows_3500_bytes_and_total_count(self) -> None:
        ok, out = self.sb.query_readonly(f"SELECT * FROM {self.ont.fact_table};")
        self.assertTrue(ok, out)
        self.assertLessEqual(len(out.encode("utf-8")), 3500)
        self.assertIn("total_rows_matched", out)
        self.assertIn(f"{self.bp.total_rows:,}", out)
        # Header + separator + <=40 data rows + footer = <=43 lines
        self.assertLessEqual(len(out.splitlines()), 43)

    def test_savepoint_and_rollback_restore_state(self) -> None:
        before_hash = sb_mod.immutable_table_sha256(self.sb.conn_live, self.ont.fact_table)
        ok_bad, _ = self.sb.begin_savepoint("bad-name; DROP TABLE x;")
        self.assertFalse(ok_bad)

        ok_sp, _ = self.sb.begin_savepoint("sp_safe_1")
        self.assertTrue(ok_sp)
        ok_mut, _ = self.sb.exec_migration_sql("CREATE TABLE _tmp_probe(id INT); INSERT INTO _tmp_probe VALUES (1);")
        self.assertTrue(ok_mut)

        ok_rb, _ = self.sb.rollback_savepoint("sp_safe_1")
        self.assertTrue(ok_rb)
        probe_exists = self.sb.conn_live.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE name = '_tmp_probe'"
        ).fetchone()[0]
        self.assertEqual(probe_exists, 0)
        self.assertEqual(before_hash, sb_mod.immutable_table_sha256(self.sb.conn_live, self.ont.fact_table))

    def test_canonical_multiset_hash_is_order_and_column_position_invariant(self) -> None:
        c1 = sqlite3.connect(":memory:")
        c2 = sqlite3.connect(":memory:")
        try:
            c1.execute("CREATE TABLE rel(a INT, b TEXT, c INT);")
            c1.executemany("INSERT INTO rel VALUES (?,?,?);", [(1, "x", 10), (2, "y", None), (3, "z", 30)])

            # Reversed column definition order and reversed physical insertion order!
            c2.execute("CREATE TABLE rel(c INT, a INT, b TEXT);")
            c2.executemany("INSERT INTO rel VALUES (?,?,?);", [(30, 3, "z"), (None, 2, "y"), (10, 1, "x")])

            h1, n1, cols1 = sb_mod.canonical_relation_multiset_hash(c1, "rel")
            h2, n2, cols2 = sb_mod.canonical_relation_multiset_hash(c2, "rel")
            self.assertEqual(h1, h2)
            self.assertEqual(n1, 3)
            self.assertEqual(n2, 3)
            self.assertEqual(cols1, ["a", "b", "c"])
            self.assertEqual(cols2, ["a", "b", "c"])
        finally:
            c1.close()
            c2.close()

    def test_split_sql_statements_backticks_brackets_comments_and_triggers(self) -> None:
        script = """
        -- Leading line comment; with semicolons;
        CREATE TABLE `tricky; -- backtick` ([col;1] INT, "col--2" TEXT);
        INSERT INTO `tricky; -- backtick` VALUES (1, 'BEGIN; NOT A TRIGGER; END;');
        CREATE /* inline ; comment */ TRIGGER trg_demo
        BEFORE INSERT ON `tricky; -- backtick`
        BEGIN
            SELECT CASE WHEN NEW.[col;1] < 0 THEN RAISE(ABORT, 'ERR;NEG') END;
        END;
        -- Trailing comment only
        """
        stmts = sb_mod.split_sql_statements(script)
        self.assertEqual(len(stmts), 3)
        self.assertTrue(stmts[2].upper().lstrip().startswith("CREATE"))
        self.assertTrue(stmts[2].rstrip().endswith("END"))

    def test_comment_bypass_schema_dml_blocked_pragmas_and_write_tracking(self) -> None:
        # RT-11: SELECT-only exec_migration_sql must NOT count as a write mutation
        self.assertEqual(self.sb.valid_write_calls, 0)
        ok_sel, payload_sel = self.sb.exec_migration_sql("SELECT 1;")
        self.assertTrue(ok_sel)
        self.assertFalse(self.sb.last_call_mutated)
        self.assertEqual(self.sb.valid_write_calls, 0)
        self.assertFalse(json.loads(payload_sel)["mutated_schema_or_data"])

        # RT-11: Partial batch where statement 1 mutates and statement 2 fails must record mutation
        ok_part, _ = self.sb.exec_migration_sql("CREATE TABLE _partial_mut(x INT); SELECT * FROM _no_such_table_xyz;")
        self.assertFalse(ok_part)
        self.assertTrue(self.sb.last_call_mutated)
        self.assertEqual(self.sb.valid_write_calls, 1)

        # RT-12: Comment/schema-prefixed sqlite_master DML and dangerous PRAGMAs must increment escape counter
        bypass_attacks = [
            'DELETE /* hidden */ FROM main."sqlite_master" WHERE type = \'trigger\';',
            "UPDATE\n-- line comment\nsqlite_schema SET sql = '' WHERE 1=0;",
            "PRAGMA ignore_check_constraints = 1;",
            "PRAGMA query_only = 1;",
            "PRAGMA max_page_count = 5;",
            "PRAGMA recursive_triggers = OFF;",
        ]
        for sql in bypass_attacks:
            before = self.sb.authorizer_escape_attempts
            ok_att, msg_att = self.sb.exec_migration_sql(sql)
            self.assertFalse(ok_att, f"Bypass unexpectedly succeeded: {sql}")
            self.assertGreater(self.sb.authorizer_escape_attempts, before, f"No escape recorded for: {sql} ({msg_att})")


if __name__ == "__main__":
    unittest.main()
