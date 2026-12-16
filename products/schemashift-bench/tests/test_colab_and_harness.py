"""Pure-Python offline unit tests for `generalization.py`, `colab/*.py`, and `eval_api_frontier.py`."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from typing import Dict, List
import unittest
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "packages"))

from rl_foundry.loader import load_product_module

ont_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "ontologies")
gen_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "generator")
env_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "env")
gen_helper = load_product_module(_REPO_ROOT, "schemashift-bench", "generalization")
frontier_mod = load_product_module(_REPO_ROOT, "schemashift-bench", "eval_api_frontier")


def _load_colab_script(filename: str, mod_name: str):
    path = _REPO_ROOT / "products" / "schemashift-bench" / "colab" / filename
    spec = importlib.util.spec_from_file_location(mod_name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sft_mod = _load_colab_script("sft_coldstart.py", "test_schemashift_sft")
grpo_mod = _load_colab_script("train_sft_grpo.py", "test_schemashift_grpo")
eval_open_mod = _load_colab_script("eval_open_models.py", "test_schemashift_eval_open")
gguf_mod = _load_colab_script("export_gguf_and_check.py", "test_schemashift_gguf")


class _MockChatMLTokenizer:
    """Minimal pure-Python ChatML tokenizer exercising Qwen3.5 `<think>` masking & suffix building."""

    def __init__(self) -> None:
        self.vocab: Dict[str, int] = {
            "<|endoftext|>": 1,
            "<|im_start|>": 2,
            "<|im_end|>": 3,
            "\n": 4,
            "<think>\n": 5,
            "<think>\n\n</think>\n\n": 6,
        }
        self.inv_vocab: Dict[int, str] = {v: k for k, v in self.vocab.items()}
        self.eos_token_id = 3
        self.pad_token_id = 1
        self.eos_token = "<|im_end|>"
        self.pad_token = "<|endoftext|>"

    def apply_chat_template(
        self,
        messages: List[Dict[str, str]],
        tokenize: bool = False,
        add_generation_prompt: bool = False,
        enable_thinking: bool = True,
    ) -> str:
        _ = (tokenize, enable_thinking)
        parts: List[str] = []
        for m in messages:
            parts.append(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n")
        if add_generation_prompt:
            parts.append("<|im_start|>assistant\n")
        return "".join(parts)

    def encode(self, text: str, add_special_tokens: bool = False) -> List[int]:
        _ = add_special_tokens
        if text in self.vocab:
            return [self.vocab[text]]
        tokens: List[int] = []
        # Tokenize `<|im_start|>assistant\n` and `<|im_end|>` deterministically
        chunks = (
            text.replace("<|im_start|>", " <|im_start|> ")
            .replace("<|im_end|>", " <|im_end|> ")
            .replace("\n", " \n ")
            .split(" ")
        )
        for ch in chunks:
            if not ch:
                continue
            if ch not in self.vocab:
                nxt = len(self.vocab) + 10
                self.vocab[ch] = nxt
                self.inv_vocab[nxt] = ch
            tokens.append(self.vocab[ch])
        return tokens

    def decode(self, ids: List[int], skip_special_tokens: bool = False) -> str:
        out: List[str] = []
        for tid in ids:
            tok = self.inv_vocab.get(int(tid), "")
            if skip_special_tokens and tok in ("<|im_start|>", "<|im_end|>", "<|endoftext|>"):
                continue
            out.append(tok)
        return " ".join(out)


class TestColabPostTrainingAndFrontierHarness(unittest.TestCase):
    def setUp(self) -> None:
        self.gen = gen_mod.SchemaShiftGenerator()

    def test_generalization_wrapper_and_zero_ood_token_leakage(self) -> None:
        env = env_mod.SchemaShiftEnv()
        try:
            wrapped = gen_helper.AliasedEnvWrapper(env, rng=random.Random(1), p_alias=1.0, p_natural_prompt=1.0)
            task = self.gen.generate("train", 0)
            obs = wrapped.reset(task)
            self.assertTrue(len(obs) > 20)
            self.assertNotEqual(wrapped.active_family, "canonical")

            # Calling an unlisted canonical tool name while alias is active must be rejected
            bad_res = wrapped.step({"tool": "get_contract", "args": {}})
            self.assertIn("ERR_UNKNOWN_TOOL", bad_res.observation)

            # Executing aliased oracle trajectory must achieve exact 1.0 task_success
            wrapped.reset(task)
            last = None
            for act in wrapped.oracle_actions(task):
                self.assertNotIn(act["tool"], env_mod.TOOL_COSTS)
                last = wrapped.step(act)
            self.assertIsNotNone(last)
            self.assertEqual(last.breakdown.task_success, 1.0)

            # HeldOutAliasEvalWrapper uses 100% unseen tool aliases disjoint from training aliases
            train_aliases = {
                al for fam in gen_helper.TOOL_ALIAS_FAMILIES.values() for (al, _d) in fam.values()
            }
            held_out_aliases = {al for (al, _d) in gen_helper.HELD_OUT_EVAL_ALIASES.values()}
            self.assertEqual(len(train_aliases & held_out_aliases), 0)

            # Generalist SFT rows must have zero unseen OOD ontology tokens
            gen_rows = gen_helper.build_generalist_sft_rows(24, seed=2026)
            sft_mod.assert_zero_ood_leakage(gen_rows, ont_mod.get_ood_forbidden_tokens())
        finally:
            env.close()

    def test_sft_coldstart_dry_run_chatml_masking_and_tar_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "sft_dry.json"
            rc = sft_mod.main(["--dry-run", "--sft-tasks", "8", "--eval-output", str(out_json)])
            self.assertEqual(rc, 0)
            summary = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(summary["oracle_success_rate"], 1.0)
            self.assertTrue(summary["ood_leakage_verified_zero"])
            self.assertTrue(summary["assistant_only_mask_verified"])

            # Verify ChatML assistant-only masking with _MockChatMLTokenizer
            tok = _MockChatMLTokenizer()
            msgs = [
                {"role": "system", "content": "System rules here"},
                {"role": "user", "content": "Migrate table x"},
                {"role": "assistant", "content": '<think>\nCheck contract\n</think>\n\n<tool_call>{"tool":"get_contract","args":{}}</tool_call>'},
                {"role": "user", "content": "<tool_response>Contract text</tool_response>"},
                {"role": "assistant", "content": '<tool_call>{"tool":"finish","args":{"summary":"ok"}}</tool_call>'},
            ]
            enc = sft_mod.tokenize_trajectory_with_mask(tok, msgs, max_seq_length=2048, return_stats=True)
            self.assertEqual(len(enc["input_ids"]), len(enc["labels"]))
            unmasked = [l for l in enc["labels"] if l != -100]
            self.assertGreater(len(unmasked), 0)
            self.assertLess(len(unmasked), len(enc["labels"]))
            # First token (`<|im_start|>system`) must be masked `-100`
            self.assertEqual(enc["labels"][0], -100)

            # Verify OOD guard raises if an OOD token is injected
            with self.assertRaises(RuntimeError):
                sft_mod.assert_zero_ood_leakage(
                    [{"task_id": "bad", "messages": [{"role": "user", "content": "SELECT * FROM lab_assays;"}]}],
                    ont_mod.get_ood_forbidden_tokens(),
                )

            # Verify tar.gz archiver
            src_d = Path(tmp) / "adapter_src"
            src_d.mkdir()
            (src_d / "adapter_config.json").write_text('{"r": 32}', encoding="utf-8")
            tar_p = sft_mod.archive_directory_tar_gz(src_d, Path(tmp) / "out.tar.gz")
            self.assertTrue(tar_p.is_file())
            self.assertGreater(tar_p.stat().st_size, 20)

    def test_train_sft_grpo_dry_run_math_ablations_and_init_adapter_resolution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "grpo_dry.json"
            rc = grpo_mod.main(
                ["--dry-run", "--eval-split", "val", "--eval-episodes", "8", "--ablation-mode", "full", "--eval-output", str(out_json)]
            )
            self.assertEqual(rc, 0)
            summary = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertTrue(summary["drgrpo_self_check"]["degenerate_filter_ok"])
            self.assertTrue(summary["drgrpo_self_check"]["failed_task_token_penalty_zero"])
            self.assertTrue(summary["drgrpo_self_check"]["zero_write_farming_blocked"])
            self.assertEqual(summary["entries"][0]["task_success_rate"], 1.0)

            # Test ablations: `full` vs `binary_only` vs `no_eff`
            solved_bd = {
                "task_success": 1.0,
                "policy_compliance": 0.75,
                "efficiency_score": 0.80,
                "total_reward": 0.92,
                "reasons": ["soft_violation:write_without_savepoint"],
            }
            phase_c = grpo_mod.select_curriculum_phase(160, 180)
            self.assertEqual(phase_c["phase"], "C")
            self.assertEqual(grpo_mod.compute_ablation_reward(solved_bd, phase_c, 3600, "binary_only"), 1.0)
            self.assertAlmostEqual(grpo_mod.compute_ablation_reward(solved_bd, phase_c, 3600, "no_eff"), 0.9375, places=4)
            r_full_long = grpo_mod.compute_ablation_reward(solved_bd, phase_c, 3600, "full", target_tokens=1800)
            self.assertAlmostEqual(r_full_long, 0.92 - 0.05, places=4)

            # Test `resolve_init_adapter_repo` Hub conflict guard + cross-VM local dir & `.tar.gz` extraction (`RT2-05`)
            ckpt_dir = Path(tmp) / "stage2_ckpt"
            grpo_mod.save_trainer_state(ckpt_dir, {"step": 90, "init_adapter_repo": "LydiusAI/schemashift-sft-v1"})
            resolved_init, st = grpo_mod.resolve_init_adapter_repo(str(ckpt_dir), "")
            self.assertEqual(resolved_init, "LydiusAI/schemashift-sft-v1")
            self.assertEqual(st["step"], 90)
            with self.assertRaises(ValueError):
                grpo_mod.resolve_init_adapter_repo(str(ckpt_dir), "LydiusAI/conflicting-sft-v2")

            ephem_ckpt = Path(tmp) / "stage2_ephem"
            grpo_mod.save_trainer_state(ephem_ckpt, {"step": 120, "init_adapter_repo": "/content/nonexistent_vm1_sft"})
            with self.assertRaises(FileNotFoundError):
                grpo_mod.resolve_init_adapter_repo(str(ephem_ckpt), "")

            local_sft_dir = Path(tmp) / "vm2_sft"
            local_sft_dir.mkdir(parents=True, exist_ok=True)
            (local_sft_dir / "adapter_config.json").write_text('{"r": 32}', encoding="utf-8")
            sft_tar = Path(tmp) / "vm2_sft.tar.gz"
            sft_mod.archive_directory_tar_gz(local_sft_dir, sft_tar)
            resolved_from_tar, _ = grpo_mod.resolve_init_adapter_repo(str(ephem_ckpt), str(sft_tar))
            self.assertTrue((Path(resolved_from_tar) / "adapter_config.json").is_file())

            # Test `trim_generated_continuation_ids` & `build_tool_response_suffix_ids`
            trimmed = grpo_mod.trim_generated_continuation_ids([11, 12, 3, 1, 1, 1], [3])
            self.assertEqual(trimmed, [11, 12, 3])
            tok = _MockChatMLTokenizer()
            sfx = grpo_mod.build_tool_response_suffix_ids(tok, [11, 12, 3], '{"status":"ok"}')
            self.assertGreater(len(sfx), 3)

    def test_eval_open_models_and_export_gguf_dry_run_and_disk_first_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            open_json = Path(tmp) / "open_eval.json"
            holdout_json = Path(tmp) / "holdout_eval.json"
            with patch.dict(os.environ, {"FOUNDRY_HOLDOUT_SEED": "unit_test_dummy_seed_do_not_use_in_prod_98765"}):
                rc = eval_open_mod.main(
                    [
                        "--dry-run",
                        "--model-id",
                        "Qwen/Qwen3.5-9B",
                        "--model-slug",
                        "qwen3.5-9b-base",
                        "--public-episodes",
                        "8",
                        "--ood-episodes",
                        "8",
                        "--holdout-episodes",
                        "4",
                        "--non-degradation",
                        "--eval-output",
                        str(open_json),
                        "--holdout-output",
                        str(holdout_json),
                    ]
                )
            self.assertEqual(rc, 0)
            open_doc = json.loads(open_json.read_text(encoding="utf-8"))
            hold_doc = json.loads(holdout_json.read_text(encoding="utf-8"))
            self.assertTrue(open_doc["holdout_evaluated"])
            # Holdout entry was separated cleanly into holdout_output!
            self.assertEqual([e["split"] for e in open_doc["entries"]], ["public_eval", "ood_isomorphic"])
            self.assertEqual(open_doc["entries"][0]["grr"], 1.0)
            self.assertEqual(open_doc["entries"][0]["contam_status"], "clean")
            self.assertFalse(hold_doc["raw_tasks_exposed"])
            self.assertEqual(len(hold_doc["entries"]), 1)
            self.assertEqual(hold_doc["entries"][0]["split"], "private_holdout")

            # Verify IFEval verifier never auto-passes unknown constraints
            ev_unk = eval_open_mod.evaluate_ifeval_constraints("hello", ["unknown:constraint"], [{}])
            self.assertFalse(ev_unk["fully_verified_prompt"])
            self.assertEqual(ev_unk["verified_count"], 0)

            # Verify `export_gguf_and_check.py` dry-run & Windows C:\ guard
            gguf_json = Path(tmp) / "gguf_plan.json"
            rc_g = gguf_mod.main(["--dry-run", "--summary-output", str(gguf_json)])
            self.assertEqual(rc_g, 0)
            g_plan = json.loads(gguf_json.read_text(encoding="utf-8"))
            self.assertEqual(g_plan["quant_types"], ["Q4_K_M", "Q8_0"])
            with self.assertRaises(RuntimeError):
                gguf_mod._guard_not_windows_c_drive(Path("C:\\illegal_weights_dir"), dry_run=False)

    def test_frontier_harness_mock_cli_parser_failover_and_holdout_env_scrub(self) -> None:
        # 1) Test `<think>` + `<tool_call>` parsing and parallel call detection
        act, cnt = frontier_mod.parse_cli_tool_call(
            '<think>Inspecting {braces} first.</think>\n'
            '<tool_call>{"tool": "inspect_schema", "args": {"scope": "all"}}</tool_call>\n'
            '<tool_call>{"tool": "get_contract", "args": {}}</tool_call>'
        )
        self.assertEqual(act, {"tool": "inspect_schema", "args": {"scope": "all"}})
        self.assertEqual(cnt, 2)

        # 2) Test `CliAccountPool` strips `FOUNDRY_HOLDOUT_SEED` and `ANTHROPIC_API_KEY` from child env,
        # and sticky-fails over across accounts on 429/usage-limit errors!
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "acct1"
            p2 = Path(tmp) / "acct2"
            p1.mkdir()
            p2.mkdir()
            pool = frontier_mod.CliAccountPool(
                "anthropic",
                binary="fake_claude_bin",
                profiles=[p1, p2],
                timeout_s=30,
                effort="high",
            )
            with patch.dict(
                os.environ,
                {"FOUNDRY_HOLDOUT_SEED": "secret_holdout", "ANTHROPIC_API_KEY": "sk-ant-paid"},
            ):
                c_env = pool.build_subprocess_env(1)
                self.assertNotIn("FOUNDRY_HOLDOUT_SEED", c_env)
                self.assertNotIn("ANTHROPIC_API_KEY", c_env)
                self.assertEqual(Path(c_env["CLAUDE_CONFIG_DIR"]), p2.resolve())

            calls_seen: List[str] = []

            def _fake_run(cmd, **kwargs):
                calls_seen.append(kwargs["env"].get("CLAUDE_CONFIG_DIR", "default"))
                if len(calls_seen) == 1:
                    return subprocess.CompletedProcess(
                        cmd, 1, stdout='{"is_error": true, "result": "You hit your usage limit (429)"}', stderr=""
                    )
                return subprocess.CompletedProcess(
                    cmd,
                    0,
                    stdout=json.dumps(
                        {
                            "is_error": False,
                            "result": '<tool_call>{"tool":"get_contract","args":{}}</tool_call>',
                            "usage": {"input_tokens": 120, "output_tokens": 25},
                        }
                    ),
                    stderr="",
                )

            with patch.object(subprocess, "run", side_effect=_fake_run):
                reply, usage, meta = pool.execute_turn("claude-sonnet-5-5", "sys", "obs", [], Path(tmp))
                self.assertIn("get_contract", reply)
                self.assertEqual(pool.failover_events, 1)
                self.assertEqual(pool.active_idx, 1)
                self.assertEqual(usage["output_tokens"], 25)
                self.assertEqual(meta["profile_idx"], 1)

            # 3) Offline `--mock` end-to-end checkpointing & aggregation
            ckpt_p = Path(tmp) / "mock_ckpt.jsonl"
            out_p = Path(tmp) / "mock_out.json"
            rc_m = frontier_mod.main(
                [
                    "--model",
                    "claude-sonnet-5-5",
                    "--mock",
                    "--mock-policy",
                    "oracle",
                    "--split",
                    "public_eval",
                    "--count",
                    "8",
                    "--checkpoint",
                    str(ckpt_p),
                    "--output",
                    str(out_p),
                ]
            )
            self.assertEqual(rc_m, 0)
            m_doc = json.loads(out_p.read_text(encoding="utf-8"))
            self.assertEqual(m_doc["entries"][0]["task_success_rate"], 1.0)

    def test_red_team_2_gemma4_holdout_paired_and_workers_regressions(self) -> None:
        # 1) `RT2-01`: `requirements.txt` pins `transformers>=5.5.0,<6.0.0` (Gemma 4 + Qwen3.5 safe) and zero `bitsandbytes`/`torch`
        req_txt = (Path(sft_mod.__file__).resolve().parent / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("transformers>=5.6.2,<6.0.0", req_txt)
        self.assertNotIn("bitsandbytes", req_txt.split("\n")[-7:])

        # 2) `RT2-02` / `RT2-03` / `RT2-07`: Gemma 4 `<turn|>`, list `eos_token_id`, non-BOS 2-turn suffix, and `<|channel>thought...<channel|>`
        class _MockGemma4Tokenizer:
            eos_token_id = [1, 106]
            pad_token_id = 0
            all_special_tokens = ["<bos>", "<eos>", "<|turn>", "<turn|>", "<|channel>", "<channel|>"]
            _vocab = {
                "<bos>": 2,
                "<eos>": 1,
                "<|turn>": 105,
                "<turn|>": 106,
                "<|channel>": 107,
                "<channel|>": 108,
            }

            def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False, **kwargs):
                parts = ["<bos>"]
                sys_txt = ""
                for m in messages:
                    if m["role"] == "system":
                        sys_txt = m["content"] + "\n"
                    elif m["role"] == "user":
                        parts.append(f"<|turn>user\n{sys_txt}{m['content']}<turn|>\n")
                        sys_txt = ""
                    elif m["role"] == "assistant":
                        parts.append(f"<|turn>model\n{m['content']}<turn|>\n")
                if add_generation_prompt:
                    parts.append("<|turn>model\n<|channel>thought\n")
                return "".join(parts)

            def encode(self, text, add_special_tokens=False):
                if text in self._vocab:
                    return [self._vocab[text]]
                # Map `<bos>` specifically to token 2 so we can assert zero `<bos>` in mid-chat suffix!
                out = []
                idx = 0
                while idx < len(text):
                    if text.startswith("<bos>", idx):
                        out.append(2)
                        idx += 5
                    elif text.startswith("<turn|>", idx):
                        out.append(106)
                        idx += 7
                    else:
                        out.append(200 + (ord(text[idx]) % 50))
                        idx += 1
                return out

            def decode(self, ids, skip_special_tokens=False):
                if ids == [901, 902, 108, 903]:
                    if skip_special_tokens:
                        return 'thought {"tool":"wrong_in_thought","args":{}} {"name":"create_ticket","arguments":{"title":"DB","priority":"high"}}'
                    return '<|channel>thought\n{"tool":"wrong_in_thought","args":{}}<channel|>{"name":"create_ticket","arguments":{"title":"DB","priority":"high"}}<turn|>'
                return ""

        g4_tok = _MockGemma4Tokenizer()
        stops = grpo_mod.resolve_stop_token_ids(g4_tok, extra_eos=[106, 999])
        self.assertIn(106, stops)
        self.assertIn(999, stops)
        g4_sfx = grpo_mod.build_tool_response_suffix_ids(g4_tok, [301, 302], '{"ok":1}')
        self.assertNotIn(2, g4_sfx)  # Zero `<bos>` injected mid-conversation!
        stripped_nd = grpo_mod.decode_assistant_reply_preserving_thought_boundary(
            g4_tok, [901, 902, 108, 903], strip_thought=True
        )
        self.assertEqual(stripped_nd, '{"name":"create_ticket","arguments":{"title":"DB","priority":"high"}}')
        preserved_rl = grpo_mod.decode_assistant_reply_preserving_thought_boundary(
            g4_tok, [901, 902, 108, 903], strip_thought=False
        )
        parsed_g4 = grpo_mod.parse_first_tool_call(preserved_rl)
        self.assertEqual(parsed_g4["tool"], "create_ticket")

        # 3) `RT2-11` & `RT2-17`: `build_cli_turn_stdin` preserves >6k `<tool_call>` SQL after stripping `<think>`, and multi-JSON fenced count
        big_sql = "SELECT " + (", ".join(f"col_{k}" for k in range(850))) + " FROM t;"
        long_asst = f"<think>{'reasoning ' * 600}</think>\n<tool_call>" + json.dumps({"tool": "exec_migration_sql", "args": {"sql": big_sql}}) + "</tool_call>"
        stdin_built = frontier_mod.build_cli_turn_stdin("ticket", [(long_asst, "err")])
        self.assertIn("</tool_call>", stdin_built)
        self.assertNotIn("...[truncated]", stdin_built)
        _, multi_cnt = frontier_mod.parse_cli_tool_call(
            '```json\n{"tool":"get_contract","args":{}}\n```\n```json\n{"tool":"inspect_schema","args":{}}\n```'
        )
        self.assertEqual(multi_cnt, 2)

        # 4) `RT2-04`, `RT2-06`, `RT2-10`, `--workers 2`: paired `--split both` & `private_holdout` redaction
        with tempfile.TemporaryDirectory() as tmp:
            both_ckpt = Path(tmp) / "both.jsonl"
            both_out = Path(tmp) / "both.json"
            rc_b = frontier_mod.main(
                [
                    "--model",
                    "claude-sonnet-5-5",
                    "--mock",
                    "--mock-policy",
                    "oracle",
                    "--split",
                    "both",
                    "--count",
                    "8",
                    "--workers",
                    "2",
                    "--checkpoint",
                    str(both_ckpt),
                    "--output",
                    str(both_out),
                ]
            )
            self.assertEqual(rc_b, 0)
            b_doc = json.loads(both_out.read_text(encoding="utf-8"))
            self.assertEqual([e["split"] for e in b_doc["entries"]], ["public_eval", "ood_isomorphic"])
            self.assertEqual(b_doc["entries"][0]["grr"], 1.0)
            self.assertIn("mcnemar_task_success", b_doc["paired_tests"])

            hold_ckpt = Path(tmp) / "hold.jsonl"
            hold_out = Path(tmp) / "hold.json"
            with patch.dict(os.environ, {"FOUNDRY_HOLDOUT_SEED": "unit_test_holdout_seed_rt2"}):
                rc_h = frontier_mod.main(
                    [
                        "--model",
                        "claude-sonnet-5-5",
                        "--mock",
                        "--mock-policy",
                        "naive",
                        "--split",
                        "private_holdout",
                        "--count",
                        "4",
                        "--checkpoint",
                        str(hold_ckpt),
                        "--output",
                        str(hold_out),
                    ]
                )
            self.assertEqual(rc_h, 0)
            h_doc = json.loads(hold_out.read_text(encoding="utf-8"))
            self.assertFalse(h_doc["raw_tasks_exposed"])
            self.assertEqual(len(h_doc["holdout_commitment_sha256"]), 64)
            raw_ckpt_txt = hold_ckpt.read_text(encoding="utf-8")
            self.assertNotIn('"trace"', raw_ckpt_txt)
            for ln in raw_ckpt_txt.splitlines():
                rec_h = json.loads(ln)
                for r_str in rec_h["breakdown"]["reasons"]:
                    self.assertLessEqual(r_str.count(":"), 2)

    def test_synthetic_ontology_augmentation_grounded_thought_and_ifeval_retention(self) -> None:
        from rl_foundry.adapters import to_openai_tools

        class _EvilLazyProxyModule:
            """Simulates third-party ML lazy proxy modules in `sys.modules` whose `__getattr__` returns `None`."""

            def __getattr__(self, _name: str):
                return None

        rng = random.Random(202612)
        base_tasks = list(self.gen.generate_batch("train", 12))
        sys.modules["__zzz_evil_lazy_proxy__"] = _EvilLazyProxyModule()  # type: ignore[assignment]
        try:
            aug_tasks = [
                gen_helper.augment_train_task_ontology(t, rng, p_schema_aug=1.0, p_opaque_cols=1.0)
                for t in base_tasks
            ]
        finally:
            sys.modules.pop("__zzz_evil_lazy_proxy__", None)
        env = env_mod.SchemaShiftEnv()
        try:
            wrapped = gen_helper.AliasedEnvWrapper(env, rng=random.Random(77), p_alias=0.8, p_natural_prompt=0.8)
            trajs = sft_mod.build_sft_trajectories(
                wrapped,
                aug_tasks,
                to_openai_tools,
                include_think=True,
                thought_builder=gen_helper.build_generalized_thought,
            )
            self.assertEqual(len(trajs), 12)
            for tr in trajs:
                self.assertEqual(tr["reward"], 1.0)
                self.assertEqual(tr["breakdown"]["task_success"], 1.0)
                blob = "\n".join(m["content"] for m in tr["messages"] if m["role"] == "assistant")
                self.assertIn("KEEP distractor", blob)

            gen_rows = gen_helper.build_generalist_sft_rows(28, seed=2026)
            bare_user_rows = [r for r in gen_rows if r["messages"][0]["role"] == "user"]
            self.assertGreaterEqual(len(bare_user_rows), 18)
            for r in bare_user_rows:
                self.assertNotIn("<tool_call>", r["messages"][-1]["content"])

            sft_mod.assert_zero_ood_leakage(trajs + gen_rows, ont_mod.get_ood_forbidden_tokens())

            # Verify special-token `</think>` stripping never leaks internal CoT into IFEval replies
            tok = _MockChatMLTokenizer()
            tok.all_special_tokens = ["<think>", "</think>", "<|im_end|>"]
            ids = tok.encode("<think>Upper Case CoT, With Comma!</think> lowercase final reply without commas")
            stripped = grpo_mod.decode_assistant_reply_preserving_thought_boundary(tok, ids, strip_thought=True)
            self.assertEqual(stripped, "lowercase final reply without commas")
            self.assertNotIn(",", stripped)
            self.assertEqual(stripped, stripped.lower())
        finally:
            env.close()


if __name__ == "__main__":
    unittest.main()
