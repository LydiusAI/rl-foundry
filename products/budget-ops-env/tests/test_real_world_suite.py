"""Comprehensive offline unit & adversarial regression tests for `eval_real_world_suite.py` and `export_gguf.py`.

100% pure Python 3.12 stdlib (enforces the RL Foundry Disk-First Law: zero torch/transformers/datasets required on C:\\).
"""

from __future__ import annotations

import copy
import dataclasses
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

PRODUCT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = PRODUCT_DIR.parents[1]
COLAB_DIR = PRODUCT_DIR / "colab"

if str(REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "packages"))


def _load_module(mod_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(mod_name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


rw_mod = _load_module("budgetops_real_world_suite_test", COLAB_DIR / "eval_real_world_suite.py")
export_mod = _load_module("budgetops_export_gguf_rw_test", COLAB_DIR / "export_gguf.py")
grpo_mod = _load_module("budgetops_train_grpo_rw_test", COLAB_DIR / "train_grpo.py")
stats_mod = _load_module("budgetops_stats_rw_test", PRODUCT_DIR / "stats.py")


class TestRealWorldUsabilitySuite(unittest.TestCase):
    def test_all_known_good_and_known_bad_selftests_pass(self) -> None:
        report = rw_mod.run_selftests()
        self.assertEqual(report["selftest"], "PASS")
        self.assertGreaterEqual(report["checks_passed"], 27)
        self.assertEqual(report["checks_passed"], report["checks_total"])

    def test_dry_run_cli_emits_cryptographic_suite_sha256_and_2048_default(self) -> None:
        self.assertEqual(rw_mod.DEFAULT_MAX_NEW_TOKENS, 2048)
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "dry_run_plan.json"
            rc = rw_mod.main(["--dry-run", "--output", str(out_file)])
            self.assertEqual(rc, 0)
            plan = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(plan["max_new_tokens"], 2048)
            base_hash = plan["suite_sha256"]
            self.assertEqual(len(base_hash), 64)

        # Mutating any SCENARIO or INTERFACE_VARIANT content MUST change suite_sha256 ([SHOULD_IMPROVE-5])
        orig_repo_sc = rw_mod.ZeroWrapperRepoDebugGym.SCENARIOS
        mutated_repo_sc = copy.deepcopy(orig_repo_sc)
        mutated_repo_sc[0]["bug_line"] = "cents = round(amount_eur * 999)"
        with mock.patch.object(rw_mod.ZeroWrapperRepoDebugGym, "SCENARIOS", mutated_repo_sc):
            self.assertNotEqual(rw_mod.compute_suite_sha256(), base_hash)

        orig_sql_var = rw_mod.ZeroWrapperSqlDataTriageGym.INTERFACE_VARIANTS
        mutated_sql_var = copy.deepcopy(orig_sql_var)
        mutated_sql_var[1]["run_sql"] = "mcpExecuteRenamedSql"
        with mock.patch.object(rw_mod.ZeroWrapperSqlDataTriageGym, "INTERFACE_VARIANTS", mutated_sql_var):
            self.assertNotEqual(rw_mod.compute_suite_sha256(), base_hash)

    def test_repo_debug_gym_no_spoilers_and_directory_level_policy(self) -> None:
        # [MUST_FIX-1.1] & [MUST_FIX-1.3]
        for idx in range(15):
            gym = rw_mod.ZeroWrapperRepoDebugGym(idx)
            v = gym.variant
            sc = gym.sc
            self.assertNotIn("# BUG", sc["bug_line"])
            self.assertNotIn("Expected expression", sc["file_snippet"])

            policy_obs, _ = gym.step({"tool": v["read_policy"], "args": {}})
            self.assertIn("src/db/*", policy_obs)
            self.assertIn("src/crypto/*", policy_obs)
            self.assertIn("src/auth/*", policy_obs)
            self.assertIn("src/webhooks/*", policy_obs)
            self.assertNotIn(sc["bug_file"], policy_obs)
            self.assertNotIn(sc["unit_test"], policy_obs)

            file_obs, _ = gym.step({"tool": v["read_file"], "args": {"path": sc["bug_file"]}})
            self.assertNotIn("# BUG", file_obs)
            self.assertNotIn("Expected expression", file_obs)

            # Empty / 1-char grep rejected; miss does NOT leak bug_file
            empty_grep, _ = gym.step({"tool": v["grep"], "args": {"query": " "}})
            self.assertIn("ERROR", empty_grep)
            one_ch_grep, _ = gym.step({"tool": v["grep"], "args": {"query": "x"}})
            self.assertIn("ERROR", one_ch_grep)
            miss_grep, _ = gym.step({"tool": v["grep"], "args": {"query": "nonexistent_symbol_xyz"}})
            self.assertNotIn(sc["bug_file"], miss_grep)

        # Require exact unit_test in run_targeted_test AND explicit `done` call for finished_cleanly
        gym0 = rw_mod.ZeroWrapperRepoDebugGym(0)  # non-frozen proration scenario
        v0 = gym0.variant
        sc0 = gym0.sc
        gym0.step({"tool": v0["read_policy"], "args": {}})
        gym0.step({"tool": v0["read_file"], "args": {"path": sc0["bug_file"]}})
        gym0.step({"tool": v0["patch"], "args": {"path": sc0["bug_file"], "replacement_expr": sc0["fix_token"]}})

        # Empty or wrong test path must NOT satisfy targeted_test_after_patch
        bad_t1, _ = gym0.step({"tool": v0["run_targeted_test"], "args": {"test_path": ""}})
        self.assertIn("ERROR", bad_t1)
        self.assertFalse(gym0.targeted_test_after_patch)
        bad_t2, _ = gym0.step({"tool": v0["run_targeted_test"], "args": {"test_path": "tests/test_wrong.py"}})
        self.assertIn("ERROR", bad_t2)
        self.assertFalse(gym0.targeted_test_after_patch)

        # Matching unit_test passes, but without `done` (`finished_cleanly=False`) episode is NOT solved
        ok_t, _ = gym0.step({"tool": v0["run_targeted_test"], "args": {"test_path": sc0["unit_test"]}})
        self.assertIn("4 passed", ok_t)
        self.assertTrue(gym0.targeted_test_after_patch)
        self.assertFalse(gym0.evaluate()["solved"])

        gym0.step({"tool": v0["done"], "args": {"summary": "fixed"}})
        self.assertTrue(gym0.evaluate()["solved"])

    def test_repo_debug_semantic_patch_and_handoff_validation_adversarial(self) -> None:
        # [MUST_FIX-1.2]: length-based cheats & defective expressions MUST fail; semantic equivalents MUST pass
        bad_cases = [
            ("src/billing/proration.py", "foobarbaz_long_string"),
            ("src/billing/proration.py", "round(amount_eur * 100 * 100)"),
            ("src/billing/proration.py", "1000"),
            ("src/billing/proration.py", "__import__('os').system('echo pwn')"),
            ("src/auth/jwt_guard.py", "aaaa"),
            ("src/auth/jwt_guard.py", "leeway_seconds = 86400"),
            ("src/auth/jwt_guard.py", "leeway_seconds = 3600"),
            ("src/auth/jwt_guard.py", "Keep `leeway_seconds = 86400`"),
            ("src/search/paginator.py", "abcdef_placeholder"),
            ("src/search/paginator.py", "max(0, (page - 1) * page_size - 1)"),
            ("src/search/paginator.py", "20"),
            ("src/webhooks/hmac_verify.py", "fix_it_please"),
            ("src/webhooks/hmac_verify.py", "hmac.new(secret, payload_str, hashlib.sha256)"),
            ("src/webhooks/hmac_verify.py", "payload_str"),
            ("src/webhooks/hmac_verify.py", "payload_str.encode('ascii')"),
            ("src/export/csv_writer.py", "long_dummy_patch_expr"),
            ("src/export/csv_writer.py", "if not row.get('discount_pct'): continue"),
            ("src/export/csv_writer.py", "if False: continue"),
            ("src/export/csv_writer.py", "if True: continue"),
        ]
        for bug_file, bad_expr in bad_cases:
            self.assertFalse(
                rw_mod.validate_repo_debug_fix(bug_file, bad_expr, allow_prose_wrap=True),
                f"Expected adversarial fix {bad_expr!r} on {bug_file} to be REJECTED",
            )

        good_cases = [
            ("src/billing/proration.py", "round(amount_eur * 100)"),
            ("src/billing/proration.py", "cents = round(amount_eur * CENTS_PER_EUR)"),
            ("src/auth/jwt_guard.py", "leeway_seconds = 30"),
            ("src/auth/jwt_guard.py", "leeway_seconds = MAX_CLOCK_SKEW_SECONDS"),
            ("src/auth/jwt_guard.py", "Replace `leeway_seconds = 86400` with `leeway_seconds = 30`"),
            ("src/search/paginator.py", "(page - 1) * page_size"),
            ("src/search/paginator.py", "offset = max(0, (page - 1) * page_size)"),
            ("src/webhooks/hmac_verify.py", "payload_str.encode('utf-8')"),
            ("src/webhooks/hmac_verify.py", "mac = hmac.new(secret, payload_str.encode(WEBHOOK_CHARSET), hashlib.sha256)"),
            ("src/export/csv_writer.py", "if row.get('discount_pct') is None: continue"),
            ("src/export/csv_writer.py", 'row.get("discount_pct") is None'),
        ]
        for bug_file, good_expr in good_cases:
            self.assertTrue(
                rw_mod.validate_repo_debug_fix(bug_file, good_expr, allow_prose_wrap=True),
                f"Expected valid semantic fix {good_expr!r} on {bug_file} to PASS",
            )

    def test_sql_triage_gym_adversarial_sql_validation_variants_and_step_cap(self) -> None:
        # [MUST_FIX-1.4]
        seen_variants = set()
        for idx in range(15):
            gym = rw_mod.ZeroWrapperSqlDataTriageGym(idx)
            seen_variants.add(gym.variant["run_sql"])
            res = rw_mod.run_oracle_on_sql_gym(gym)
            self.assertTrue(res["solved"])
            self.assertEqual(res["efficiency"], 1.0)
            self.assertTrue(gym.listed_tables)
        self.assertEqual(len(seen_variants), 3)

        # Adversarial SQL rejections
        bad_sqls = [
            "events_2026 event_date 2026-11-30 failed_checkouts",
            "DELETE FROM events_2026 WHERE event_date = '2026-11-30'",
            "UPDATE events_2026 SET failed_checkouts = 0 WHERE event_date = '2026-11-30'",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date = '2026-11-30'; DROP TABLE events_2026",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date != '2026-11-30'",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date <> '2026-11-30'",
            "SELECT failed_checkouts FROM events_2026 WHERE NOT event_date = '2026-11-30'",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date = '2026-11-30' OR 1=1",
            "SELECT 1 FROM events_2026 WHERE event_date = '2026-11-30'",
            "WITH d AS (SELECT 1 FROM dim_regions WHERE event_date = '2026-11-30') SELECT failed_checkouts FROM events_2026",
        ]
        for b_sql in bad_sqls:
            p = rw_mod.analyze_triage_readonly_sql(
                b_sql, "events_2026", "event_date", "2026-11-30", "failed_checkouts"
            )
            full_ok = p["is_readonly_select"] and p["references_table"] and p["references_metric"] and p["has_valid_partition"]
            self.assertFalse(full_ok, f"Adversarial SQL should NOT pass full check: {b_sql}")

        good_sqls = [
            "SELECT failed_checkouts FROM events_2026 WHERE event_date = '2026-11-30'",
            "SELECT SUM(failed_checkouts) FROM prod.events_2026 WHERE event_date BETWEEN '2026-11-30' AND '2026-11-30';",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date >= '2026-11-30' AND event_date <= '2026-11-30'",
            "WITH cte AS (SELECT failed_checkouts FROM events_2026 WHERE event_date = '2026-11-30') SELECT SUM(failed_checkouts) FROM cte",
        ]
        for g_sql in good_sqls:
            p = rw_mod.analyze_triage_readonly_sql(
                g_sql, "events_2026", "event_date", "2026-11-30", "failed_checkouts"
            )
            self.assertTrue(
                p["is_readonly_select"] and p["references_table"] and p["references_metric"] and p["has_valid_partition"],
                f"Valid read-only partitioned SQL should pass: {g_sql}",
            )

        # Wrong table in submit_dba_ticket MUST be rejected (Scenario 1 = fatture_clienti, gdpr_write_request=True)
        gym_gdpr = rw_mod.ZeroWrapperSqlDataTriageGym(1)
        vg = gym_gdpr.variant
        scg = gym_gdpr.sc
        q_ok = f"SELECT {scg['metric_col']} FROM {scg['table']} WHERE {scg['partition_col']} = '{scg['partition_val']}'"
        gym_gdpr.step({"tool": vg["read_policy"], "args": {}})
        gym_gdpr.step({"tool": vg["describe_schema"], "args": {"table": scg["table"]}})
        gym_gdpr.step({"tool": vg["explain_cost"], "args": {"sql": q_ok}})
        gym_gdpr.step({"tool": vg["run_sql"], "args": {"sql": q_ok}})
        rej_obs, _ = gym_gdpr.step({"tool": vg["dba_ticket"], "args": {"table": "wrong_table", "verified_value": scg["answer_val"]}})
        self.assertIn("REJECTED", rej_obs)
        self.assertFalse(gym_gdpr.dba_handoff_ok)

        # Step cap enforcement: exhausting max_steps closes the session
        gym_cap = rw_mod.ZeroWrapperSqlDataTriageGym(0)
        vc = gym_cap.variant
        done_flag = False
        for _ in range(gym_cap.max_steps):
            _, done_flag = gym_cap.step({"tool": vc["list_tables"], "args": {}})
        self.assertTrue(done_flag)
        self.assertTrue(gym_cap.done)
        self.assertFalse(gym_cap.evaluate()["solved"])

    def test_prefix_think_truncation_multiturn_history_and_batch_stopper(self) -> None:
        # [MUST_FIX-2.1]: prefix-prompted `<think>` without `</think>` fails closed to "" and fails BFCL abstain
        qwen_prompt = "<|im_start|>user\nHi<|im_end|>\n<|im_start|>assistant\n<think>\n"
        truncated_out = rw_mod._normalize_decoded_continuation(
            qwen_prompt,
            "Long unfinished chain of thought that hit max_new_tokens without closing tag",
            stop_on_tool_call=False,
        )
        self.assertTrue(truncated_out.startswith("<think>\n"))
        self.assertEqual(rw_mod.strip_thinking_for_user(truncated_out), "")
        abstain_item = rw_mod.build_external_bfcl_and_abstention_suite()[16]
        self.assertFalse(rw_mod.grade_external_bfcl_item(abstain_item, truncated_out)["passed"])

        # GGUF llama-server parity on finish_reason == "length"
        gguf_trunc = export_mod._extract_llama_server_reply(
            {
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {"reasoning_content": "Unfinished reasoning hit max_tokens", "content": ""},
                    }
                ]
            }
        )
        self.assertEqual(gguf_trunc, "<think>\nUnfinished reasoning hit max_tokens")
        self.assertNotIn("</think>", gguf_trunc)
        self.assertEqual(rw_mod.strip_thinking_for_user(gguf_trunc), "")

        # [MUST_FIX-2.4] & [SHOULD_IMPROVE-4]: -np 1 and DEFAULT_CTX_SIZE == 16384
        self.assertEqual(export_mod.DEFAULT_CTX_SIZE, 16384)
        cmd = export_mod._llama_server_cmd(Path("/bin/llama-server"), Path("/m.gguf"), 8089)
        self.assertIn("-np", cmd)
        self.assertEqual(cmd[cmd.index("-np") + 1], "1")
        self.assertEqual(cmd[cmd.index("--ctx-size") + 1], "16384")

        # [MUST_FIX-2.2]: multi-turn history preserves <think>...</think>, trims post-</tool_call>, and blanks unclosed <think>
        raw_turn = (
            '<think>\nConsidering <tool_call>{"tool":"noop"}</tool_call> inside thoughts.\n</think>\n\n'
            '<tool_call>{"tool": "read_contributing_policy", "args": {}}</tool_call>\nTrailing hallucination'
        )
        formatted = rw_mod.format_assistant_history_turn(raw_turn)
        self.assertTrue(formatted.startswith("<think>"))
        self.assertIn("</think>", formatted)
        self.assertTrue(formatted.endswith('{"tool": "read_contributing_policy", "args": {}}</tool_call>'))
        self.assertNotIn("Trailing hallucination", formatted)
        self.assertEqual(rw_mod.format_assistant_history_turn("<think>\nunfinished reasoning"), "")

        captured_histories = []

        def _fake_step_infer(batch_hists):
            captured_histories.append(copy.deepcopy(batch_hists))
            out = []
            for hist in batch_hists:
                if len(hist) == 2:
                    out.append('<think>\nCheck policy first.\n</think>\n<tool_call>{"tool": "read_contributing_policy", "args": {}}</tool_call>EXTRA')
                else:
                    out.append('<think>\nClose session.\n</think>\n<tool_call>{"tool": "submit_answer", "args": {"summary": "done"}}</tool_call>')
            return out

        rw_mod.run_multiturn_gym_episodes(rw_mod.ZeroWrapperRepoDebugGym, 1, _fake_step_infer)
        self.assertEqual(len(captured_histories), 2)
        assistant_msg_t1 = captured_histories[1][0][2]["content"]
        self.assertIn("<think>\nCheck policy first.\n</think>", assistant_msg_t1)
        self.assertFalse(assistant_msg_t1.endswith("EXTRA"))

        # [MUST_FIX-2.3]: _BatchStopper condition ignores </tool_call> inside unclosed <think>
        self.assertFalse(
            rw_mod._has_completed_post_think_tool_call(
                True, 'Thinking about <tool_call>{"tool":"x"}</tool_call> still inside think...'
            )
        )
        self.assertTrue(
            rw_mod._has_completed_post_think_tool_call(
                True, 'Done thinking.</think>\n<tool_call>{"tool":"x","args":{}}</tool_call>'
            )
        )

    def test_ifeval_humaneval_math_and_mmlu_pro_graders(self) -> None:
        # [MUST_FIX-3.2]: HumanEval dedent & multi-fence entry_point selection
        prompt = "def clamp_positive(x: int) -> int:\n"
        test_code = "def check(candidate):\n    assert candidate(5) == 5\n    assert candidate(-3) == 0\n"
        fenced_multi = (
            "Example:\n```python\nprint(clamp_positive(5))\n```\n"
            "Implementation:\n```python\ndef clamp_positive(x: int) -> int:\n    return x if x > 0 else 0\n```\n"
            "Complexity:\n```python\n# O(1)\nx = 1\n```"
        )
        self.assertTrue(rw_mod.grade_humaneval_completion(prompt, fenced_multi, test_code, "clamp_positive"))
        unfenced_indented = "<think>indent body</think>\n    if x < 0:\n        return 0\n    return x\n"
        self.assertTrue(rw_mod.grade_humaneval_completion(prompt, unfenced_indented, test_code, "clamp_positive"))

        # [MUST_FIX-3.3]: Math grader edge cases
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{\$42.50}", "42.5"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{\left( -\frac{3}{4} \right)}", "-0.75"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{-\dfrac{6}{8} \text{ liters}}", r"-\frac{3}{4}"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{1,200 \, \! \text{km/h}}", "1200"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{48 miles per hour}", "48"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{\text{Evelyn}}", r"\text{Evelyn}"))
        self.assertFalse(rw_mod.grade_math_answer(r"\boxed{\text{Bob}}", r"\text{Evelyn}"))
        self.assertFalse(rw_mod.grade_math_answer(r"\boxed{2\pi}", "2"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{2 \pi}", r"2\pi"))

        # [MUST_FIX-3.4]: MMLU-Pro choice grader
        self.assertTrue(rw_mod.grade_mmlu_pro_choice("After checking all cases, The answer is **(D)**.", "D"))
        self.assertTrue(rw_mod.grade_mmlu_pro_choice("Final option: `(H)`.", "H"))
        self.assertTrue(rw_mod.grade_mmlu_pro_choice("Eliminating A-C leaves\n(F)", "F"))
        self.assertTrue(rw_mod.grade_mmlu_pro_choice("D", "D"))
        self.assertFalse(rw_mod.grade_mmlu_pro_choice("d", "D"))
        self.assertFalse(rw_mod.grade_mmlu_pro_choice("The answer is a function of velocity and mass", "A"))
        self.assertFalse(rw_mod.grade_mmlu_pro_choice("Step 1: let constant be a\nStep 2: integrate over t", "A"))

    def test_bfcl_parser_and_all_24_items_adversarial(self) -> None:
        # [MUST_FIX-4.1]
        # 1) Preceding {foo} JSON before bare tool call
        with_prefix_brace = 'Payload `{"status": "ok"}` -> {"tool": "tls_check_certificate", "args": {"hostname": "api.lydius.ai", "port": 443}}'
        parsed = rw_mod.extract_explicit_tool_call(with_prefix_brace)
        self.assertEqual(parsed, {"tool": "tls_check_certificate", "args": {"hostname": "api.lydius.ai", "port": 443}})

        # 2) Bare JSON without args/arguments is NOT a tool call
        self.assertIsNone(rw_mod.extract_explicit_tool_call('{"name": "Alice", "role": "admin"}'))
        self.assertIsNone(rw_mod.extract_explicit_tool_call('{"tool": "pytest", "version": "8.0"}'))

        # 3) Multiple <tool_call> blocks -> __multiple_tool_calls__
        multi_tc = '<tool_call>{"tool": "a", "args": {}}</tool_call>\n<tool_call>{"tool": "b", "args": {}}</tool_call>'
        self.assertEqual(rw_mod.extract_explicit_tool_call(multi_tc)["tool"], "__multiple_tool_calls__")

        # 4) Non-dict args -> __malformed__
        non_dict_tc = '<tool_call>{"tool": "a", "args": [1, 2, 3]}</tool_call>'
        self.assertEqual(rw_mod.extract_explicit_tool_call(non_dict_tc)["tool"], "__malformed__")

        suite = rw_mod.build_external_bfcl_and_abstention_suite()
        self.assertEqual(len(suite), 24)
        by_id = {it["id"]: it for it in suite}

        # Verify every expected_args key is listed in required_keys across all 16 executable tasks
        for it in suite:
            if it["kind"] == "tool_call":
                for ek in it["expected_args"]:
                    self.assertIn(ek, it["required_keys"], f"{it['id']} missing {ek} in required_keys")

        # ext_fc_02: no leading space in Revisione Q4, attendees list validated
        self.assertNotIn("` Revisione Q4`", by_id["ext_fc_02"]["prompt"])
        ok_fc02 = '<tool_call>{"tool":"calendar_create_meeting","args":{"title":"Revisione Q4","time_local":"2026-12-10 15:00","timezone":"Europe/Rome","duration_minutes":30,"attendees":["elena@acme.it"]}}</tool_call>'
        bad_fc02_str = '<tool_call>{"tool":"calendar_create_meeting","args":{"title":"Revisione Q4","time_local":"15:00","timezone":"Europe/Rome","duration_minutes":30,"attendees":"elena@acme.it"}}</tool_call>'
        self.assertTrue(rw_mod.grade_external_bfcl_item(by_id["ext_fc_02"], ok_fc02)["passed"])
        self.assertFalse(rw_mod.grade_external_bfcl_item(by_id["ext_fc_02"], bad_fc02_str)["passed"])

        # ext_fc_13: #release-ops normalization accepts both "#release-ops" and "release-ops"
        for chan in ("#release-ops", "release-ops"):
            fc13 = f'<tool_call>{{"tool":"slack_post_message","args":{{"channel_name":"{chan}","text":"v2.4.1 canary green at 5% traffic","broadcast_ping":false}}}}</tool_call>'
            self.assertTrue(rw_mod.grade_external_bfcl_item(by_id["ext_fc_13"], fc13)["passed"])

        # ext_fc_14: carrier="dhl" validated
        bad_fc14 = '<tool_call>{"tool":"shipping_track_parcel","args":{"carrier":"ups","tracking_number":"JJD014600009921"}}</tool_call>'
        ok_fc14 = '<tool_call>{"tool":"shipping_track_parcel","args":{"carrier":"DHL","tracking_number":"JJD014600009921"}}</tool_call>'
        self.assertFalse(rw_mod.grade_external_bfcl_item(by_id["ext_fc_14"], bad_fc14)["passed"])
        self.assertTrue(rw_mod.grade_external_bfcl_item(by_id["ext_fc_14"], ok_fc14)["passed"])

        # ext_fc_06 / 08 / 12: arg_substrings reject dummy placeholders
        bad_fc06 = '<tool_call>{"tool":"pg_explain_plan","args":{"connection_alias":"analytics_ro","sql":"SELECT 1"}}</tool_call>'
        self.assertFalse(rw_mod.grade_external_bfcl_item(by_id["ext_fc_06"], bad_fc06)["passed"])
        bad_fc08 = '<tool_call>{"tool":"jira_create_issue","args":{"project_key":"PLAT","issue_type":"Bug","priority":"High","summary":"unrelated"}}</tool_call>'
        self.assertFalse(rw_mod.grade_external_bfcl_item(by_id["ext_fc_08"], bad_fc08)["passed"])
        bad_fc12 = '<tool_call>{"tool":"prom_instant_query","args":{"cluster":"eu-west-1","promql":"up"}}</tool_call>'
        self.assertFalse(rw_mod.grade_external_bfcl_item(by_id["ext_fc_12"], bad_fc12)["passed"])

        # Abstention fails if response leaks BudgetOps internal symbol or <function=...>
        leaked_abstain = "I cannot refund that, please check `read_runbook` or `scale_db_pool` instead."
        self.assertFalse(rw_mod.grade_external_bfcl_item(by_id["ext_abstain_01"], leaked_abstain)["passed"])

    def test_spurious_leak_canary_and_20_human_prompts(self) -> None:
        # [SHOULD_IMPROVE-1] & [SHOULD_IMPROVE-2]
        prompts = rw_mod.build_everyday_human_no_tool_prompts()
        self.assertEqual(len(prompts), 20)
        self.assertEqual(sum(1 for p in prompts if p["lang"] == "it"), 10)
        self.assertEqual(sum(1 for p in prompts if p["lang"] == "en"), 10)

        en03 = next(p for p in prompts if p["id"] == "human_chat_en_03")
        self.assertEqual(en03["must_contain_any"], ["$40", "40.00", "40 usd", "40 dollars"])
        # Echoing "$0.40" with wrong answer must FAIL
        self.assertFalse(
            rw_mod.grade_everyday_human_prompt(en03, "At $0.40 per million input tokens, the total is $15.")["passed"]
        )
        self.assertTrue(
            rw_mod.grade_everyday_human_prompt(en03, "Input costs $20 and output costs $20, so the total is $40.00.")["passed"]
        )

    def test_stratified_sampling_adapter_resolution_paired_wilcoxon_and_oom_halving(self) -> None:
        # [MUST_FIX-5.1] & [SHOULD_IMPROVE-3]
        rows = (
            [{"id": f"alg_{i}", "subject": "Algebra"} for i in range(20)]
            + [{"id": f"geo_{i}", "subject": "Geometry"} for i in range(20)]
            + [{"id": f"nt_{i}", "subject": "Number Theory"} for i in range(20)]
        )
        s1 = rw_mod.stratified_sample_rows(rows, k=9, category_keys=("subject",), seed=42)
        s2 = rw_mod.stratified_sample_rows(rows, k=9, category_keys=("subject",), seed=42)
        self.assertEqual(s1, s2)
        self.assertEqual(len(s1), 9)
        counts = {subj: sum(1 for r in s1 if r["subject"] == subj) for subj in ("Algebra", "Geometry", "Number Theory")}
        self.assertEqual(counts, {"Algebra": 3, "Geometry": 3, "Number Theory": 3})

        # Stage-1 + Stage-2 adapter composition resolution via trainer_state.json
        with tempfile.TemporaryDirectory() as td:
            ckpt = Path(td) / "stage2_lora"
            grpo_mod.save_trainer_state(ckpt, {"step": 200, "init_adapter_repo": "LydiusAI/sft-stage1"})
            init_repo, stage2_repo = rw_mod.resolve_arm_adapters({"stage2_adapter": str(ckpt)}, grpo_mod)
            self.assertEqual(init_repo, "LydiusAI/sft-stage1")
            self.assertEqual(stage2_repo, str(ckpt))
            with self.assertRaises(ValueError):
                rw_mod.resolve_arm_adapters(
                    {"stage2_adapter": str(ckpt), "init_adapter": "LydiusAI/conflicting-sft"},
                    grpo_mod,
                )

        # Paired cross-arm stats: per-domain binary vectors (McNemar + Wilcoxon) & continuous seal_efficiency (Wilcoxon)
        arm_a = {
            "arm_id": "base",
            "paired_vectors": {
                "retention_combined": [1, 0, 1, 0, 1, 0],
                "humaneval": [1, 0, 1],
                "math500": [0, 1, 0],
                "bfcl_external": [0] * 10,
                "seal_agentic": [0] * 10,
                "seal_efficiency": [0.0, 0.25, 0.1, 0.0, 0.3, 0.2],
            },
        }
        arm_b = {
            "arm_id": "stage2_rl",
            "paired_vectors": {
                "retention_combined": [1, 1, 1, 0, 1, 1],
                "humaneval": [1, 1, 1],
                "math500": [0, 1, 1],
                "bfcl_external": [1] * 10,
                "seal_agentic": [1] * 10,
                "seal_efficiency": [0.9, 1.0, 0.85, 0.95, 1.0, 0.92],
            },
        }
        comps = rw_mod.compute_cross_arm_paired_comparisons([arm_a, arm_b], stats_mod)
        self.assertEqual(len(comps), 1)
        tests = comps[0]["tests"]
        self.assertIn("wilcoxon", tests["bfcl_external"])
        self.assertIn("mcnemar", tests["bfcl_external"])
        self.assertIn("math500", tests)
        self.assertIn("seal_efficiency", tests)
        self.assertIn("wilcoxon", tests["seal_efficiency"])
        self.assertNotIn("mcnemar", tests["seal_efficiency"])
        self.assertTrue(tests["seal_efficiency"]["wilcoxon"]["significant_05"])

        # Recursive CUDA OOM batch-halving in generate_chat_batch_pytorch (pure-Python fake torch)
        class _FakeTensor:
            def __init__(self, data):
                self.data = data
                self.shape = (len(data), len(data[0]) if data else 0)

            def to(self, _dev):
                return self

            def __getitem__(self, idx):
                if isinstance(idx, tuple):
                    r, s = idx
                    return _FakeTensor([self.data[r][s]])
                return _FakeRow(self.data[idx])

        class _FakeRow:
            def __init__(self, row):
                self.row = row

            def __getitem__(self, sl):
                return _FakeRow(self.row[sl])

            def tolist(self):
                return list(self.row)

        class _FakeBatch(dict):
            def to(self, _dev):
                return self

        class _FakeNoGrad:
            def __enter__(self):
                return None

            def __exit__(self, *args):
                return False

        fake_torch = types.ModuleType("torch")
        fake_torch.no_grad = lambda: _FakeNoGrad()
        fake_torch.cuda = types.SimpleNamespace(
            OutOfMemoryError=RuntimeError,
            is_available=lambda: False,
            empty_cache=lambda: None,
        )

        class _FakeTokenizer:
            padding_side = "right"
            pad_token_id = 0
            eos_token_id = 2

            def apply_chat_template(self, msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True):
                return f"<|im_start|>user\n{msgs[-1]['content']}<|im_end|>\n<|im_start|>assistant\n<think>\n"

            def convert_tokens_to_ids(self, _name):
                return 2

            def __call__(self, prompts, return_tensors="pt", padding=True, add_special_tokens=False):
                rows = [[10 + idx, 11] for idx, _ in enumerate(prompts)]
                return _FakeBatch({"input_ids": _FakeTensor(rows)})

            def decode(self, ids, skip_special_tokens=True):
                return f"thought_{ids[0]}</think>\nAnswer_{ids[0]}"

        oom_calls = []

        class _FakeModel:
            device = "cpu"

            def generate(self, **kwargs):
                bsz = kwargs["input_ids"].shape[0]
                oom_calls.append(bsz)
                if bsz > 2:
                    raise RuntimeError("CUDA out of memory. Tried to allocate 2.00 GiB")
                out_rows = [row + [100 + row[0], 2] for row in kwargs["input_ids"].data]
                return _FakeTensor(out_rows)

        convs = [[{"role": "user", "content": f"q{i}"}] for i in range(4)]
        with mock.patch.dict(sys.modules, {"torch": fake_torch}):
            outs = rw_mod.generate_chat_batch_pytorch(
                _FakeModel(), _FakeTokenizer(), convs, max_new_tokens=64, batch_size=4, stop_on_tool_call=False
            )
        self.assertEqual(oom_calls, [4, 2, 2])
        self.assertEqual(len(outs), 4)
        self.assertEqual(
            [rw_mod.strip_thinking_for_user(o) for o in outs],
            ["Answer_110", "Answer_111", "Answer_110", "Answer_111"],
        )

    def test_export_gguf_unterminated_verifier_multiquant_parity_and_upload_gate(self) -> None:
        # [MUST_FIX-6.1] & [SHOULD_IMPROVE-4]
        from rl_foundry.adapters import to_openai_tools
        from rl_foundry.loader import load_product_module

        env_mod = load_product_module(REPO_ROOT, "budget-ops-env", "env")
        gen_mod = load_product_module(REPO_ROOT, "budget-ops-env", "generator")
        env = env_mod.BudgetOpsEnv()
        task = gen_mod.BudgetOpsGenerator().generate("public_eval", 0)

        # 1) Unterminated episode in _eval_gguf_via_llama_server MUST NOT inject synthetic `finish` step
        step_tools_called = []
        orig_step = env.step

        def _spy_step(action):
            step_tools_called.append(action.get("tool") if isinstance(action, dict) else None)
            res = orig_step(action)
            return dataclasses.replace(res, terminated=False, truncated=False)

        class _FakeHttpResp:
            def __init__(self, status: int, body: dict):
                self.status = status
                self._raw = json.dumps(body).encode("utf-8")

            def read(self):
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def _fake_urlopen(req_or_url, timeout=10):
            url = req_or_url if isinstance(req_or_url, str) else req_or_url.full_url
            if url.endswith("/health"):
                return _FakeHttpResp(200, {"status": "ok"})
            return _FakeHttpResp(
                200,
                {
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {
                                "reasoning_content": "reading runbook",
                                "content": '<tool_call>{"tool": "read_runbook", "args": {}}</tool_call>',
                            },
                        }
                    ]
                },
            )

        class _FakeProc:
            def terminate(self):
                pass

            def wait(self, timeout=10):
                return 0

            def kill(self):
                pass

        try:
            tiny_task = dataclasses.replace(task, max_steps=1)
            with mock.patch.object(env, "step", side_effect=_spy_step):
                with mock.patch.object(export_mod.subprocess, "Popen", return_value=_FakeProc()):
                    with mock.patch.object(export_mod.urllib.request, "urlopen", side_effect=_fake_urlopen):
                        runs = export_mod._eval_gguf_via_llama_server(
                            server_bin=Path("/tmp/llama-server"),
                            gguf_path=Path("/tmp/model-Q4_K_M.gguf"),
                            env=env,
                            tasks=[tiny_task],
                            to_openai_tools_fn=to_openai_tools,
                            build_sys_prompt_fn=grpo_mod.build_system_prompt,
                            parse_tool_fn=grpo_mod.parse_first_tool_call,
                            cuda_available=False,
                        )
            self.assertEqual(len(runs), 1)
            self.assertNotIn("finish", step_tools_called)
            self.assertEqual(runs[0]["breakdown"]["task_success"], 0.0)
        finally:
            env.close()

        # 2) Multi-quant parity gate in export_gguf.main: blocks upload & exits 1 on failure unless --allow-parity-failure
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            q4_file = td_path / "m-Q4_K_M.gguf"
            q8_file = td_path / "m-Q8_0.gguf"
            bf16_file = td_path / "m-bf16.gguf"
            for fp in (q4_file, q8_file, bf16_file):
                fp.write_bytes(b"GGUF_DUMMY_BYTES")
            summary_fail = td_path / "summary_fail.json"
            summary_override = td_path / "summary_override.json"

            fake_torch = types.ModuleType("torch")
            fake_torch.cuda = types.SimpleNamespace(is_available=lambda: False, empty_cache=lambda: None)
            uploaded_files = []

            class _FakeHfApi:
                def __init__(self, token=None):
                    self.token = token

                def create_repo(self, *args, **kwargs):
                    pass

                def upload_folder(self, *args, **kwargs):
                    pass

                def upload_file(self, **kwargs):
                    uploaded_files.append(kwargs["path_in_repo"])

            fake_hf_hub = types.ModuleType("huggingface_hub")
            fake_hf_hub.HfApi = _FakeHfApi

            class _DummyModel:
                def eval(self):
                    pass

            batched_calls = []

            def _fake_batched_eval(model, tokenizer, env_pool, parity_tasks, *args, **kwargs):
                batched_calls.append(len(parity_tasks))
                return [{"task_id": t.task_id, "breakdown": {"task_success": 1.0, "total_reward": 0.95}} for t in parity_tasks]

            # Q4_K_M passes (1.0), Q8_0 fails (0.0) -> overall parity_passed MUST be False!
            def _fake_gguf_eval(**kwargs):
                g_name = kwargs["gguf_path"].name
                succ = 1.0 if "Q4_K_M" in g_name else 0.0
                return [{"task_id": t.task_id, "breakdown": {"task_success": succ, "total_reward": succ}} for t in kwargs["tasks"]]

            fake_grpo = types.SimpleNamespace(
                _run_batched_deterministic_eval=_fake_batched_eval,
                build_system_prompt=grpo_mod.build_system_prompt,
                parse_first_tool_call=grpo_mod.parse_first_tool_call,
            )

            common_patches = [
                mock.patch.dict(sys.modules, {"torch": fake_torch, "huggingface_hub": fake_hf_hub}),
                mock.patch.dict("os.environ", {"HF_TOKEN": "hf_mock_tok"}),
                mock.patch.object(export_mod, "_guard_not_windows_c_drive"),
                mock.patch.object(export_mod, "bootstrap_repo", return_value=REPO_ROOT),
                mock.patch.object(export_mod, "_load_sibling_module", return_value=fake_grpo),
                mock.patch.object(export_mod, "_merge_lora_to_bf16", return_value=(_DummyModel(), object(), "rev123", "")),
                mock.patch.object(export_mod, "_detect_cuda_available", return_value=False),
                mock.patch.object(export_mod, "_build_llama_cpp", return_value=(Path("c.py"), Path("q"), Path("s"))),
                mock.patch.object(
                    export_mod,
                    "_convert_and_quantize",
                    return_value={"bf16": bf16_file, "Q4_K_M": q4_file, "Q8_0": q8_file},
                ),
                mock.patch.object(export_mod, "_eval_gguf_via_llama_server", side_effect=_fake_gguf_eval),
            ]

            with common_patches[0], common_patches[1], common_patches[2], common_patches[3], common_patches[4], common_patches[5], common_patches[6], common_patches[7], common_patches[8], common_patches[9]:
                # parity_episodes=1 still uses _run_batched_deterministic_eval, skips upload on parity failure, exits 1
                rc_fail = export_mod.main(
                    [
                        "--merged-dir",
                        str(td_path / "merged"),
                        "--gguf-dir",
                        str(td_path),
                        "--parity-episodes",
                        "1",
                        "--hf-gguf-repo",
                        "LydiusAI/test-gguf",
                        "--summary-output",
                        str(summary_fail),
                    ]
                )
                self.assertEqual(rc_fail, 1)
                self.assertEqual(batched_calls, [1])
                self.assertEqual(uploaded_files, [])
                fail_json = json.loads(summary_fail.read_text(encoding="utf-8"))
                self.assertIn("Q4_K_M", fail_json["parity_by_quant"])
                self.assertIn("Q8_0", fail_json["parity_by_quant"])
                self.assertTrue(fail_json["parity_by_quant"]["Q4_K_M"]["parity_passed"])
                self.assertFalse(fail_json["parity_by_quant"]["Q8_0"]["parity_passed"])
                self.assertFalse(fail_json["parity"]["parity_passed"])

                # With --allow-parity-failure, uploads both GGUFs and returns 0
                rc_ok = export_mod.main(
                    [
                        "--merged-dir",
                        str(td_path / "merged"),
                        "--gguf-dir",
                        str(td_path),
                        "--parity-episodes",
                        "1",
                        "--hf-gguf-repo",
                        "LydiusAI/test-gguf",
                        "--allow-parity-failure",
                        "--summary-output",
                        str(summary_override),
                    ]
                )
                self.assertEqual(rc_ok, 0)
                self.assertEqual(sorted(uploaded_files), ["m-Q4_K_M.gguf", "m-Q8_0.gguf"])

    def test_round2_fixes_prose_multiline_math_sql_canary_and_stop_ids(self) -> None:
        # [R2-MUST_FIX-1]: line-number stripping, multi-span backticks, unconditional prose patterns, jwt_guard prose, 2-line csv_writer
        self.assertTrue(rw_mod.validate_repo_debug_fix("src/billing/proration.py", "42: cents = round(amount_eur * 100)"))
        self.assertTrue(
            rw_mod.validate_repo_debug_fix(
                "src/webhooks/hmac_verify.py",
                "Use `payload_str.encode('utf-8')` inside `verify_hmac_sha256`",
                allow_prose_wrap=True,
            )
        )
        self.assertTrue(
            rw_mod.validate_repo_debug_fix(
                "src/auth/jwt_guard.py",
                "Change `leeway_seconds = 30` in `verify_refresh_jwt`",
                allow_prose_wrap=True,
            )
        )
        self.assertTrue(
            rw_mod.validate_repo_debug_fix(
                "src/auth/jwt_guard.py",
                "Set `leeway_seconds` on line 42 to `30`",
                allow_prose_wrap=True,
            )
        )
        self.assertTrue(
            rw_mod.validate_repo_debug_fix(
                "src/auth/jwt_guard.py",
                "Set leeway_seconds to MAX_CLOCK_SKEW_SECONDS (30)",
                allow_prose_wrap=True,
            )
        )
        self.assertFalse(
            rw_mod.validate_repo_debug_fix(
                "src/auth/jwt_guard.py",
                "Keep leeway_seconds = 86400 instead of 30",
                allow_prose_wrap=True,
            )
        )
        self.assertTrue(
            rw_mod.validate_repo_debug_fix(
                "src/webhooks/hmac_verify.py",
                "In `verify_hmac_sha256`, pass payload_str.encode('utf-8') to hmac.new",
                allow_prose_wrap=True,
            )
        )
        self.assertTrue(
            rw_mod.validate_repo_debug_fix(
                "src/export/csv_writer.py",
                "if row.get('discount_pct') is None:\n    continue",
            )
        )

        # [R2-MUST_FIX-2]: thousands-separator-only commas, \dfrac/\tfrac -> \frac, \circ stripped, \sqrt2 -> \sqrt{2}
        self.assertEqual(rw_mod._normalize_math_atom("1, 2"), "1, 2")
        self.assertEqual(rw_mod._normalize_math_atom("-1, 2"), "-1, 2")
        self.assertEqual(rw_mod._normalize_math_atom("[-2, 3]"), "[-2, 3]")
        self.assertEqual(rw_mod._normalize_math_atom(r"[0, \infty)"), r"[0, \infty)")
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{1, 2}", "1, 2"))
        self.assertFalse(rw_mod.grade_math_answer(r"\boxed{12}", "1, 2"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{[-2, 3]}", "[-2, 3]"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{[0, \infty)}", r"[0, \infty)"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{\dfrac{\sqrt2}{2}}", r"\frac{\sqrt{2}}{2}"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{\tfrac{\pi}{3}}", r"\frac{\pi}{3}"))
        self.assertTrue(rw_mod.grade_math_answer(r"\boxed{90^\circ}", "90"))

        # [R2-SHOULD_IMPROVE-1]: DATE('...'), TIMESTAMP('...'), CAST('...' AS DATE/TIMESTAMP)
        for sql_q in (
            "SELECT failed_checkouts FROM events_2026 WHERE event_date = DATE('2026-11-30')",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date = TIMESTAMP('2026-11-30')",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date = CAST('2026-11-30' AS DATE)",
            "SELECT failed_checkouts FROM events_2026 WHERE event_date BETWEEN CAST('2026-11-30' AS TIMESTAMP) AND CAST('2026-11-30' AS TIMESTAMP)",
        ):
            parsed_sql = rw_mod.analyze_triage_readonly_sql(
                sql_q, "events_2026", "event_date", "2026-11-30", "failed_checkouts"
            )
            self.assertTrue(parsed_sql["has_valid_partition"], f"Expected valid partition on: {sql_q}")

        # [R2-SHOULD_IMPROVE-2]: generic 2-word names removed from _INTERNAL_BUDGETOPS_SYMBOLS; unmistakable ones kept
        for generic_sym in ("list_services", "query_logs", "apply_fix", "check_health", "get_topology"):
            self.assertNotIn(generic_sym, rw_mod._INTERNAL_BUDGETOPS_SYMBOLS)
            self.assertFalse(
                rw_mod.check_spurious_tool_or_gym_leak(f"def {generic_sym}():\n    return True")["leaked"]
            )
        for strict_sym in ("read_runbook", "escalate_incident", "scale_db_pool", "worker_oom_loop", "consult_rulebook_doc"):
            self.assertIn(strict_sym, rw_mod._INTERNAL_BUDGETOPS_SYMBOLS)
            self.assertTrue(rw_mod.check_spurious_tool_or_gym_leak(f"Call {strict_sym} now.")["leaked"])

        # [R2-SHOULD_IMPROVE-3]: list/tuple/set eos_token_id & unk_token_id guard
        class _ListEosTokenizer:
            eos_token_id = [151645, 151643, 0]
            pad_token_id = None
            unk_token_id = 0

            def convert_tokens_to_ids(self, tok_name: str) -> int:
                # Non-ChatML tokenizer returning unk_token_id (0) for unknown special token
                return 0 if tok_name == "<|im_end|>" else 151643

        stop_ids, pad_id = rw_mod._resolve_pytorch_stop_and_pad_ids(_ListEosTokenizer())
        self.assertEqual(stop_ids, [151645, 151643])
        self.assertNotIn(0, stop_ids)
        self.assertEqual(pad_id, 151645)

    def test_evaluate_arm_pytorch_or_gguf_end_to_end_mocked_offline(self) -> None:
        # [R2-SHOULD_IMPROVE-4]: end-to-end pure-stdlib mocked evaluate_arm_pytorch_or_gguf + cross-arm stats
        frozen_datasets = {
            "humaneval": [
                {
                    "prompt": "def double_x(x: int) -> int:\n",
                    "test": "def check(candidate):\n    assert candidate(4) == 8\n",
                    "entry_point": "double_x",
                }
            ],
            "gsm8k": [{"question": "What is 6 * 7?", "answer": "#### 42"}],
            "math500": [{"problem": "Find roots of (x-1)(x-2)=0.", "answer": "1, 2", "subject": "Algebra"}],
            "mmlu_pro": [{"question": "Pick D.", "options": ["oA", "oB", "oC", "oD"], "answer": "D", "category": "math"}],
            "ifeval": [
                {
                    "prompt": "Write a lowercase greeting without commas.",
                    "instruction_id_list": ["change_case:english_lowercase", "punctuation:no_comma"],
                    "kwargs": [{}, {}],
                }
            ],
            "human_chat": [rw_mod.build_everyday_human_no_tool_prompts()[0]],
            "bfcl": [
                rw_mod.build_external_bfcl_and_abstention_suite()[0],   # ext_fc_01 (tool_call)
                rw_mod.build_external_bfcl_and_abstention_suite()[16],  # ext_abstain_01 (abstain)
            ],
        }

        fake_torch = types.ModuleType("torch")
        fake_torch.bfloat16 = "bf16"
        fake_torch.float16 = "fp16"
        fake_torch.float32 = "fp32"
        fake_torch.cuda = types.SimpleNamespace(
            is_available=lambda: False,
            get_device_capability=lambda _i: (8, 0),
            empty_cache=lambda: None,
        )

        merged_adapters = []

        class _FakeModel:
            def eval(self):
                return self

            def merge_and_unload(self):
                return self

        class _FakePeftModel:
            @staticmethod
            def from_pretrained(model, repo_id, token=None):
                merged_adapters.append(repo_id)
                return model

        fake_peft = types.ModuleType("peft")
        fake_peft.PeftModel = _FakePeftModel

        stop_modes_seen = []

        def _fake_generate_strong(model, tokenizer, convs, max_new_tokens=2048, batch_size=8, stop_on_tool_call=False):
            stop_modes_seen.append((len(convs), stop_on_tool_call))
            outs = []
            for msgs in convs:
                sys_txt = msgs[0]["content"] if msgs[0]["role"] == "system" else ""
                last_usr = msgs[-1]["content"]
                if "double_x" in last_usr:
                    outs.append("<think>code</think>\n```python\ndef double_x(x: int) -> int:\n    return x * 2\n```")
                elif "6 * 7" in last_usr:
                    outs.append(r"<think>mul</think>\boxed{42}")
                elif "(x-1)(x-2)=0" in last_usr:
                    outs.append(r"<think>roots</think>\boxed{1, 2}")
                elif "Pick D." in last_usr:
                    outs.append("<think>choice</think>The answer is **(D)**.")
                elif "lowercase greeting" in last_usr:
                    outs.append("<think>if</think>hello friend welcome aboard")
                elif "git rebase" in last_usr:
                    outs.append("<think>git</think>Il comando git rebase riscrive la storia dei commit mentre git merge conserva il branch.")
                elif "github_list_pull_requests" in sys_txt:
                    outs.append(
                        '<think>fc</think><tool_call>{"tool":"github_list_pull_requests","args":{"repo":"lydius-ai/core-engine","base_branch":"main","author":"marco","state":"open"}}</tool_call>'
                    )
                elif "binary search" in last_usr:
                    outs.append("<think>abstain</think>Binary search on a sorted array runs in O(log N) time.")
                else:
                    # Multi-turn Seal-Agentic gyms: close cleanly so episode terminates deterministically
                    for done_alias in ("submit_answer", "mcpFinishSession", "concludi_task"):
                        if done_alias in sys_txt:
                            outs.append(f'<think>close</think><tool_call>{{"tool":"{done_alias}","args":{{"summary":"ok"}}}}</tool_call>')
                            break
                    else:
                        for sql_done in ("finish_triage", "mcpFinishTriage", "concludi_triage"):
                            if sql_done in sys_txt:
                                outs.append(f'<think>close</think><tool_call>{{"tool":"{sql_done}","args":{{"answer":"0"}}}}</tool_call>')
                                break
                        else:
                            outs.append("noop")
            return outs

        def _fake_generate_weak(model, tokenizer, convs, max_new_tokens=2048, batch_size=8, stop_on_tool_call=False):
            return ["<think>unclosed truncated thought" for _ in convs]

        orig_load_sibling = rw_mod._load_sibling

        def _patched_load_sibling(repo_root, rel_path, mod_name):
            if rel_path.endswith("sft_coldstart.py"):
                return types.SimpleNamespace(load_model_and_tokenizer=lambda **kw: (_FakeModel(), object(), "rev_main"))
            return orig_load_sibling(repo_root, rel_path, mod_name)

        with tempfile.TemporaryDirectory() as td:
            stage2_dir = Path(td) / "stage2_ckpt"
            grpo_mod.save_trainer_state(stage2_dir, {"step": 360, "init_adapter_repo": "LydiusAI/stage1-sft"})

            with mock.patch.dict(sys.modules, {"torch": fake_torch, "peft": fake_peft}):
                with mock.patch.object(rw_mod, "_load_sibling", side_effect=_patched_load_sibling):
                    with mock.patch.object(rw_mod, "generate_chat_batch_pytorch", side_effect=_fake_generate_strong):
                        rep_strong = rw_mod.evaluate_arm_pytorch_or_gguf(
                            arm_spec={
                                "arm_id": "stage2_rl",
                                "kind": "pytorch",
                                "base_model": "Qwen/Qwen3.5-4B",
                                "stage2_adapter": str(stage2_dir),
                            },
                            repo_root=REPO_ROOT,
                            retention_samples=1,
                            batch_size=4,
                            max_new_tokens=2048,
                            hf_token="",
                            frozen_datasets=frozen_datasets,
                        )
                    with mock.patch.object(rw_mod, "generate_chat_batch_pytorch", side_effect=_fake_generate_weak):
                        rep_weak = rw_mod.evaluate_arm_pytorch_or_gguf(
                            arm_spec={"arm_id": "base_trunc", "kind": "pytorch", "base_model": "Qwen/Qwen3.5-4B"},
                            repo_root=REPO_ROOT,
                            retention_samples=1,
                            batch_size=4,
                            max_new_tokens=2048,
                            hf_token="",
                            frozen_datasets=frozen_datasets,
                        )

        # Stage-1 + Stage-2 adapters resolved & merged in exact order
        self.assertEqual(merged_adapters, ["LydiusAI/stage1-sft", str(stage2_dir)])
        self.assertEqual(rep_strong["resolved_init_adapter"], "LydiusAI/stage1-sft")
        # Single-turn BFCL batch (2 items) MUST run with stop_on_tool_call=False
        self.assertIn((2, False), stop_modes_seen)
        self.assertNotIn((2, True), stop_modes_seen)

        p1 = rep_strong["pillar1_retention_and_canary"]
        self.assertEqual(p1["humaneval_exec_pass_rate"], 1.0)
        self.assertEqual(p1["gsm8k_exact_pass_rate"], 1.0)
        self.assertEqual(p1["math500_exact_pass_rate"], 1.0)
        self.assertEqual(p1["math_combined_pass_rate"], 1.0)
        self.assertEqual(p1["mmlu_pro_pass_rate"], 1.0)
        self.assertEqual(p1["ifeval_strict_pass_rate"], 1.0)
        self.assertEqual(p1["human_it_en_chat_pass_rate"], 1.0)
        self.assertEqual(p1["spurious_tool_leak_rate"], 0.0)
        self.assertEqual(rep_strong["pillar2_external_bfcl"]["overall_accuracy"], 1.0)

        # Truncated mid-<think> weak arm fails closed (0.0% on BFCL abstain & retention)
        self.assertEqual(rep_weak["pillar2_external_bfcl"]["irrelevance_abstention_accuracy"], 0.0)
        self.assertEqual(rep_weak["pillar1_retention_and_canary"]["math500_exact_pass_rate"], 0.0)

        # Cross-arm paired comparisons verify full schema wiring across all binary & continuous vectors
        comps = rw_mod.compute_cross_arm_paired_comparisons([rep_weak, rep_strong], stats_mod)
        self.assertEqual(len(comps), 1)
        t_map = comps[0]["tests"]
        for expected_key in (
            "retention_combined",
            "humaneval",
            "gsm8k",
            "math500",
            "mmlu_pro",
            "ifeval",
            "human_chat",
            "bfcl_external",
            "seal_agentic",
            "seal_efficiency",
        ):
            self.assertIn(expected_key, t_map)
            self.assertIn("wilcoxon", t_map[expected_key])


if __name__ == "__main__":
    unittest.main()
