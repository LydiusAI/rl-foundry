"""Wave 4 & 5 Offline `DRY_RUN=1` Mathematical Verification Suite (`test_colab_math_dryrun.py`).

Tests all Colab post-training invariants locally on `C:\\` with zero `torch`/`transformers` installs:
1. Causal SFT prefix validator (`validate_causal_sft_prefix`) rejects unobserved module/clause/bug leaks
   and accepts generated demonstrations (`0` leaks);
2. Assistant loss-token share balancer achieves `28%` ± `2%` generalist replay token share across 6 families;
3. Stage-2 Dr.GRPO decomposed unstandardized advantages (`sum(A) == 0`), linear progress annealing
   (`lambda_P(60) == 0.0`), Arm 2 (`public_only`) vs Arm 3 (`5gate_binary`) vs Arm 4 (`5gate_full`),
   and On-Policy Bug-Lattice Curriculum Back-Off (`|S'| = |S| - 1`);
4. Qwen3.5 `</think>` thought-boundary decoder and 274-task / 220-canary retention builders.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

_PROD_DIR = str(Path(__file__).resolve().parents[1])
_PKG_DIR = str(Path(__file__).resolve().parents[3] / "packages")
for _p in (_PROD_DIR, _PKG_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from colab.eval_local import main as eval_local_main
from colab.eval_real_world_suite import (
    _has_spurious_tool_leak,
    build_220_leak_canary_prompts,
    build_274_retention_tasks,
    decode_assistant_reply_preserving_thought_boundary,
    main as eval_rw_main,
)
from colab.export_gguf import main as export_gguf_main
from colab.pilot_feasibility import compute_campaign_cu_forecast
from colab.sft_coldstart import (
    _apply_shifted_training_costs,
    balance_dataset_by_assistant_token_share,
    build_causal_coding_demonstration,
    build_generalist_replay_pool,
    build_surgical_file_hunks,
    main as sft_main,
    validate_causal_sft_prefix,
    verify_train_tool_aliases_zero_ood_leakage,
)
from colab.train_grpo import (
    BugLatticeCurriculumSampler,
    build_tool_response_suffix_ids,
    compute_drgrpo_token_loss_scalar,
    compute_group_advantages,
    compute_lambda_progress,
    main as grpo_main,
)
from config_contracts import ContractIR
from env import InvariantPatchEnv
from eval_api_frontier import aggregate_runs, resolve_model_config
from external_suite import ExternalBugBenchEnv, ExternalBugBenchGenerator
from generator import InvariantPatchGenerator
from topologies import render_repository_vfs


class _MockQwenTokenizer:
    def decode(self, ids, skip_special_tokens: bool = False) -> str:
        text = "<think>internal chain of thought</think>Final visible answer 42<|im_end|>"
        if skip_special_tokens:
            # Simulates Qwen3.5 stripping special `</think>` when skip_special_tokens=True!
            return "internal chain of thoughtFinal visible answer 42"
        return text


class TestColabMathDryRun(unittest.TestCase):
    def test_01_causal_sft_prefix_validator_catches_leaks_and_passes_oracle(self) -> None:
        leaky_msgs = [
            {"role": "system", "content": "Tools..."},
            {"role": "user", "content": "Workspace: pkg/api.py"},
            {"role": "assistant", "content": "<think>I know bug B8 is in pkg/hidden_dao.py under [CLAUSE-03]!</think><tool_call>{\"tool\":\"read_spec\",\"args\":{}}</tool_call>"},
        ]
        ok, viols = validate_causal_sft_prefix(leaky_msgs)
        self.assertFalse(ok)
        self.assertGreaterEqual(len(viols), 3)

        gen = InvariantPatchGenerator()
        env = InvariantPatchEnv(short_circuit_gate4_on_fail=True)
        try:
            for idx in range(4):
                demo = build_causal_coding_demonstration(env, gen.generate("train", idx))
                ok_d, viols_d = validate_causal_sft_prefix(demo["messages"])
                self.assertTrue(ok_d, f"Demo {idx} failed causal prefix check: {viols_d}")
        finally:
            env.close()

    def test_02_assistant_loss_token_replay_balancing_hits_28_percent(self) -> None:
        coding = [{"approx_asst_tokens": 1400, "kind": "coding"} for _ in range(40)]
        replay = build_generalist_replay_pool(seed=42, count=200)
        _, stats = balance_dataset_by_assistant_token_share(coding, replay, target_replay_token_share=0.28)
        self.assertAlmostEqual(stats["replay_assistant_token_share"], 0.28, delta=0.015)

    def test_03_drgrpo_decomposed_advantage_arms_annealing_and_backoff(self) -> None:
        self.assertAlmostEqual(compute_lambda_progress(0, 60), 0.50)
        self.assertAlmostEqual(compute_lambda_progress(30, 60), 0.25)
        self.assertAlmostEqual(compute_lambda_progress(60, 60), 0.0)
        self.assertAlmostEqual(compute_lambda_progress(85, 60), 0.0)

        # Group where rollout 0 passes ONLY public tests (`i_public=1, y_5gate=0`), rollout 1 passes all 5 gates!
        rolls = [
            {"y_5gate": 0.0, "i_public": 1, "hard_violation": 0, "explicit_finish": True, "s_policy": 1.0, "s_eff": 0.9, "output_tokens": 900, "r_env": 0.012},
            {"y_5gate": 1.0, "i_public": 1, "hard_violation": 0, "explicit_finish": True, "s_policy": 1.0, "s_eff": 0.9, "output_tokens": 1200, "r_env": 0.990},
            {"y_5gate": 0.0, "i_public": 0, "hard_violation": 0, "explicit_finish": True, "s_policy": 0.8, "s_eff": 0.5, "output_tokens": 1800, "r_env": 0.000},
            {"y_5gate": 0.0, "i_public": 0, "hard_violation": 0, "explicit_finish": True, "s_policy": 0.8, "s_eff": 0.5, "output_tokens": 1900, "r_env": 0.000},
        ]
        adv_arm2, _ = compute_group_advantages(rolls, arm="arm2_public_only", step_t=5)
        adv_arm4, _ = compute_group_advantages(rolls, arm="arm4_5gate_full", step_t=5)
        self.assertAlmostEqual(sum(adv_arm2), 0.0, places=5)
        self.assertAlmostEqual(sum(adv_arm4), 0.0, places=5)
        # Arm 2 rewards false-green rollout 0 positively; Arm 4 penalizes false-green rollout 0 negatively!
        self.assertGreater(adv_arm2[0], 0.0)
        self.assertLess(adv_arm4[0], 0.0)
        self.assertGreater(adv_arm4[1], 0.70)

        # Non-negative Schulman KL = 0 when lp_theta == lp_ref == lp_old and advantage == 0
        loss0 = compute_drgrpo_token_loss_scalar([-0.5, -0.2], [-0.5, -0.2], [-0.5, -0.2], [0, 1], 0.0)
        self.assertAlmostEqual(loss0, 0.0, places=9)

        # On-Policy Bug-Lattice Curriculum Back-Off
        gen = InvariantPatchGenerator()
        sampler = BugLatticeCurriculumSampler(gen, seed=7, backoff_prob=1.0)
        hard_task = gen.generate("train", 2)  # Hard tier: 3 bugs
        sampler.notify_all_failed_degenerate(hard_task)
        self.assertEqual(sampler.backoff_enqueued, 1)
        reduced_task = sampler.next_task()
        self.assertEqual(len(reduced_task.metadata["_hidden_contract_ir"]["active_bugs"]), 2)

    def test_04_thought_boundary_decoder_and_retention_canaries(self) -> None:
        tok = _MockQwenTokenizer()
        vis = decode_assistant_reply_preserving_thought_boundary(tok, [1, 2, 3])
        self.assertEqual(vis, "Final visible answer 42")

        ret = build_274_retention_tasks()
        can = build_220_leak_canary_prompts()
        self.assertEqual(len(ret), 274)
        self.assertEqual(len({x["prompt"] for x in ret}), 274)
        self.assertEqual(len(can), 220)
        self.assertEqual(len(set(can)), 220)

        # Astra P0-06 & P1-22: Python-Algo checker rejects constant-4 cheat AND kills infinite loops cleanly
        py_task = next(x for x in ret if x["benchmark"] == "python_algo_70")
        fn_nm = py_task["prompt"].split("`def ")[1].split("(")[0]
        self.assertFalse(py_task["check"](f"def {fn_nm}(values):\n    return 4 if values else 0\n"))
        self.assertFalse(py_task["check"](f"def {fn_nm}(values):\n    while True:\n        pass\n"))

        # Astra P1-03: Replay pool covers both English and Italian in family 4 and all 3 tools in family 5
        rep_pool = build_generalist_replay_pool(seed=42, count=60)
        fam4_prompts = [r["messages"][0]["content"] for r in rep_pool if r["kind"] == "replay_4"]
        self.assertTrue(any("Spiega" in p for p in fam4_prompts))
        self.assertTrue(any("In two concise sentences" in p for p in fam4_prompts))
        fam5_prompts = [r["messages"][0]["content"] for r in rep_pool if r["kind"] == "replay_5"]
        self.assertTrue(any("get_weather_forecast" in p for p in fam5_prompts))
        self.assertTrue(any("book_flight_seat" in p for p in fam5_prompts))
        self.assertTrue(any("convert_hex_color" in p for p in fam5_prompts))

        # Fable Eval P1-4: prose quoting `<tool_call>` in refusal is NOT a spurious tool leak; real call IS
        self.assertFalse(_has_spurious_tool_leak("No `<tool_call>` is needed here; ACID stands for Atomicity."))
        self.assertTrue(_has_spurious_tool_leak('<tool_call>{"tool":"read_spec","args":{}}</tool_call>'))

        fc = compute_campaign_cu_forecast(rollout_tok_per_s_4b=95.0, rollout_tok_per_s_9b=115.0, verifier_sec_per_ep=0.25)
        self.assertTrue(fc["within_hard_cap"], f"CU forecast exceeded cap: {fc}")

    def test_05_surgical_file_hunks_exact_replay_across_all_8_topologies(self) -> None:
        gen = InvariantPatchGenerator()
        seen_topos = set()
        tasks = [gen.generate("train", i) for i in range(18)] + [gen.generate("ood_structural", i) for i in range(6)]
        for t in tasks:
            ir = ContractIR.from_metadata_dict(t.metadata["_hidden_contract_ir"])
            seen_topos.add(ir.topology_id)
            init_vfs = render_repository_vfs(ir, active_bugs=ir.active_bugs, golden_variant="A")
            gold_vfs = render_repository_vfs(ir, active_bugs=(), golden_variant="A")
            hunks = build_surgical_file_hunks(init_vfs, gold_vfs, ir.editable_paths)
            self.assertGreaterEqual(len(hunks), 1)
            sim = dict(init_vfs)
            for h in hunks:
                p = h["path"]
                self.assertEqual(sim[p].count(h["search"]), 1, f"Non-unique surgical hunk on {t.task_id}:{p}")
                self.assertLess(len(h["replace"]), 2500, f"Surgical hunk too large ({len(h['replace'])} chars) on {t.task_id}")
                sim[p] = sim[p].replace(h["search"], h["replace"], 1)
            for p in ir.editable_paths:
                self.assertEqual(sim[p], gold_vfs[p], f"Surgical replay mismatch on {t.task_id}:{p}")
        self.assertEqual(len(seen_topos), 8, f"Expected all 8 topologies T1..T8, saw {seen_topos}")

    def test_06_train_tool_aliases_zero_ood_leakage_and_shifted_voi_sft_demos(self) -> None:
        chk = verify_train_tool_aliases_zero_ood_leakage()
        self.assertTrue(chk["zero_overlap_verified"], f"Tool alias overlap detected: {chk}")

        gen = InvariantPatchGenerator()
        env = InvariantPatchEnv(short_circuit_gate4_on_fail=False)
        try:
            t_voi = _apply_shifted_training_costs(gen.generate("train", 3))
            self.assertEqual(t_voi.metadata["price_regime"], "shifted_voi")
            demo_voi = build_causal_coding_demonstration(env, t_voi, demo_index=3, use_tool_alias=False)
            self.assertLess(demo_voi["max_turn_chars"], 5600)

            t_alias = gen.generate("train", 2)
            demo_alias = build_causal_coding_demonstration(env, t_alias, demo_index=2, use_tool_alias=True)
            self.assertLess(demo_alias["max_turn_chars"], 5600)
            ok_a, viols_a = validate_causal_sft_prefix(demo_alias["messages"])
            self.assertTrue(ok_a, f"Aliased 2-stage SFT demo failed causal check: {viols_a}")
        finally:
            env.close()

    def test_07_chatml_and_cross_family_tool_response_suffix_preserves_post_eos_newline(self) -> None:
        class _CharMockChatMLTokenizer:
            eos_token_id = ord("\x03")

            def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False, **kwargs):
                buf = ""
                for m in messages:
                    buf += f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n"
                if add_generation_prompt:
                    buf += "<|im_start|>assistant\n"
                return [ord(c) for c in buf] if tokenize else buf

            def encode(self, text: str, add_special_tokens: bool = False):
                return [ord(c) for c in text]

            def decode(self, ids, skip_special_tokens: bool = False) -> str:
                return "".join(chr(i) for i in ids)

        tok = _CharMockChatMLTokenizer()
        # Case 1: generation stopped right at `<|im_end|>` (no trailing `\n` yet)
        prev_stopped_at_eos = tok.encode("<|im_start|>assistant\n<tool_call>{}</tool_call><|im_end|>")
        sfx1 = build_tool_response_suffix_ids(tok, "OK_OBS", prev_ids=prev_stopped_at_eos)
        full1 = tok.decode(prev_stopped_at_eos + sfx1)
        self.assertIn("<|im_end|>\n<|im_start|>user\n<tool_response>OK_OBS</tool_response><|im_end|>\n<|im_start|>assistant\n", full1)

        # Case 2: generation hit `max_tokens` mid-turn without `<|im_end|>`
        prev_truncated = tok.encode("<|im_start|>assistant\n<think>unclosed")
        sfx2 = build_tool_response_suffix_ids(tok, "ERR_OBS", prev_ids=prev_truncated)
        full2 = tok.decode(prev_truncated + sfx2)
        self.assertIn("unclosed<|im_end|>\n<|im_start|>user\n<tool_response>ERR_OBS</tool_response><|im_end|>\n<|im_start|>assistant\n", full2)

    def test_08_external_bugbench_diagnostics_and_dry_run_entrypoints(self) -> None:
        import os
        import tempfile

        ext_gen = ExternalBugBenchGenerator()
        ext_env = ExternalBugBenchEnv()
        try:
            t0 = ext_gen.generate("external_bugbench_40", 0)
            ext_env.reset(t0)
            for act in ext_env.oracle_actions(t0):
                res = ext_env.step(act)
            self.assertEqual(res.breakdown.task_success, 1.0)
            self.assertEqual(ext_env.last_verification_detail["primary_failure_class"], "solved_5gate_strict_compliant")
            fresh_rec = {
                "task_id": t0.task_id,
                "topology_id": "external",
                "difficulty": t0.difficulty,
                "breakdown": res.breakdown.to_dict(),
                "budget": ext_env.get_budget().to_dict(),
                "verification": dict(ext_env.last_verification_detail),
                "output_tokens": 500,
            }
            # Simulate a legacy V1 checkpoint record lacking `"gates"` (false green: i_pub=1, i_hid=0, i_mut=0, y_eligible=0)
            v1_false_green = {
                "task_id": "ext-v1-legacy",
                "topology_id": "external",
                "difficulty": "hard",
                "truncated": False,
                "breakdown": {"task_success": 0.0, "policy_compliance": 1.0, "efficiency_score": 0.8, "total_reward": 0.04},
                "budget": {"steps_used": 6, "cost_used": 320.0},
                "verification": {"i_pub": 1, "i_hid": 0, "i_mut": 0, "y_eligible": 0},
                "trace": [{"action": {"tool": "write_regression_test"}}],
                "output_tokens": 700,
            }
            agg = aggregate_runs(
                model_cfg=resolve_model_config("gpt-6.3-astra"),
                split="external_bugbench_40",
                records=[fresh_rec, v1_false_green],
                mock_mode=True,
                cli_mode=False,
                cli_failover_events=0,
                reasoning_effort="xhigh",
                tool_credit_usd=0.0001,
            )
            ent = agg["entries"][0]
            self.assertEqual(ent["infra_invalid_count"], 0)
            self.assertEqual(ent["valid_episodes"], 2)
            self.assertAlmostEqual(ent["green_ci_error_conditional"], 0.50, places=4)
            self.assertEqual(ent["external_gate_rates"]["i_pub"], 1.0)
        finally:
            ext_env.close()

        old_dry = os.environ.get("DRY_RUN")
        os.environ["DRY_RUN"] = "1"
        try:
            with tempfile.TemporaryDirectory() as tmpd:
                tp = Path(tmpd)
                self.assertEqual(sft_main(["--summary-json", str(tp / "sft.json")]), 0)
                self.assertEqual(grpo_main(["--summary-json", str(tp / "grpo.json")]), 0)
                self.assertEqual(
                    eval_local_main([
                        "--model-path", "mock",
                        "--model-id", "mock-4b",
                        "--label", "Mock 4B",
                        "--splits", "public_eval,external_bugbench_40",
                        "--output", str(tp / "eval.json"),
                    ]),
                    0,
                )
                self.assertEqual(
                    eval_rw_main(["--model-path", "mock", "--model-id", "mock-4b", "--output", str(tp / "rw.json")]),
                    0,
                )
                self.assertEqual(
                    export_gguf_main(["--merged-model-dir", "mock", "--model-stem", "mock-4b", "--output", str(tp / "gguf.json")]),
                    0,
                )
        finally:
            if old_dry is None:
                os.environ.pop("DRY_RUN", None)
            else:
                os.environ["DRY_RUN"] = old_dry


if __name__ == "__main__":
    unittest.main()
