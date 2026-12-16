"""Offline unit and end-to-end tests for BudgetOps-RL v1.0.0 Colab pipeline & Frontier API harness.

Strictly pure Python 3.12 stdlib (zero torch / transformers / network required).
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

PRODUCT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = PRODUCT_DIR.parents[1]
COLAB_DIR = PRODUCT_DIR / "colab"

if str(REPO_ROOT / "packages") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "packages"))


def _load_module_from_path(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sft_mod = _load_module_from_path("test_budgetops_sft_coldstart", COLAB_DIR / "sft_coldstart.py")
grpo_mod = _load_module_from_path("test_budgetops_train_grpo", COLAB_DIR / "train_grpo.py")
eval_local_mod = _load_module_from_path("test_budgetops_eval_local", COLAB_DIR / "eval_local.py")
export_mod = _load_module_from_path("test_budgetops_export_gguf", COLAB_DIR / "export_gguf.py")
frontier_mod = _load_module_from_path("test_budgetops_eval_api_frontier", PRODUCT_DIR / "eval_api_frontier.py")


class TestColabRequirements(unittest.TestCase):
    def test_no_torch_or_bitsandbytes_pins(self) -> None:
        text = (COLAB_DIR / "requirements.txt").read_text(encoding="utf-8")
        active_lines = [
            ln.strip().lower()
            for ln in text.splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        self.assertTrue(len(active_lines) >= 5)
        for ln in active_lines:
            pkg = ln.split("==")[0].split(">=")[0].split("<")[0].strip()
            self.assertNotEqual(pkg, "torch", "requirements.txt must NEVER pin torch")
            self.assertNotEqual(pkg, "bitsandbytes", "requirements.txt must NEVER include bitsandbytes")
            self.assertNotEqual(pkg, "trl", "requirements.txt must not include unused trl dependency")


class TestSftAssistantMasking(unittest.TestCase):
    def test_build_assistant_only_labels_masks_system_user_and_tool_response(self) -> None:
        # Layout: [0..5) system, [5..10) user, [10..15) assistant_1, [15..22) tool_response, [22..26) assistant_2
        input_ids = list(range(100, 126))
        assistant_spans = [(10, 15), (22, 26)]
        labels = sft_mod.build_assistant_only_labels(input_ids, assistant_spans, ignore_index=-100)

        self.assertEqual(len(labels), len(input_ids))
        # System + user masked
        self.assertEqual(labels[0:10], [-100] * 10)
        # Assistant turn 1 unmasked
        self.assertEqual(labels[10:15], input_ids[10:15])
        # <tool_response> strictly masked
        self.assertEqual(labels[15:22], [-100] * 7)
        # Assistant turn 2 unmasked
        self.assertEqual(labels[22:26], input_ids[22:26])

    def test_build_assistant_only_labels_clamps_bounds(self) -> None:
        ids = [10, 20, 30, 40]
        labels = sft_mod.build_assistant_only_labels(ids, [(-5, 2), (3, 99), (2, 2)])
        self.assertEqual(labels, [10, 20, -100, 40])


class TestDrGrpoPrimitives(unittest.TestCase):
    def test_build_env_token_mask(self) -> None:
        turns = [
            ("system", 4),
            ("user", 3),
            ("assistant", 5),
            ("tool_response", 6),
            ("assistant", 2),
        ]
        mask = grpo_mod.build_env_token_mask(turns)
        self.assertEqual(len(mask), 20)
        self.assertEqual(mask[0:7], [0] * 7)
        self.assertEqual(mask[7:12], [1] * 5)
        self.assertEqual(mask[12:18], [0] * 6)
        self.assertEqual(mask[18:20], [1] * 2)
        with self.assertRaises(ValueError):
            grpo_mod.build_env_token_mask([("assistant", -1)])

    def test_compute_drgrpo_advantages_zero_mean_no_std_norm(self) -> None:
        rewards = [0.2, 0.4, 0.8, 1.0]
        advs = grpo_mod.compute_drgrpo_advantages(rewards)
        self.assertAlmostEqual(sum(advs), 0.0, places=9)
        self.assertAlmostEqual(advs[0], -0.4, places=9)
        self.assertAlmostEqual(advs[-1], 0.4, places=9)

        # Scaling rewards by 2x scales Dr.GRPO advantages by 2x (proves no std division!)
        scaled_advs = grpo_mod.compute_drgrpo_advantages([2.0 * r for r in rewards])
        for a, sa in zip(advs, scaled_advs):
            self.assertAlmostEqual(sa, 2.0 * a, places=9)

        self.assertEqual(grpo_mod.compute_drgrpo_advantages([]), [])

    def test_is_degenerate_group(self) -> None:
        self.assertTrue(grpo_mod.is_degenerate_group([0.1, 0.1, 0.1, 0.1]))
        self.assertTrue(grpo_mod.is_degenerate_group([0.5]))
        self.assertTrue(grpo_mod.is_degenerate_group([0.5, 0.5001, 0.5, 0.5], eps=1e-4))
        self.assertFalse(grpo_mod.is_degenerate_group([0.06, 0.90, 0.85, 0.10], eps=1e-4))

    def test_compute_train_reward_brevity_only_on_success(self) -> None:
        # CRITICAL: failed task (task_success == 0.0) gets ZERO token penalty regardless of length
        self.assertEqual(
            grpo_mod.compute_train_reward(env_reward=0.08, task_success=0.0, output_tokens=9999, lam_tok=0.06, target_tokens=650),
            0.08,
        )
        # Solved task under target_tokens gets ZERO penalty
        self.assertEqual(
            grpo_mod.compute_train_reward(env_reward=0.95, task_success=1.0, output_tokens=500, lam_tok=0.06, target_tokens=650),
            0.95,
        )
        # Solved task at 1.5x target_tokens gets half lam_tok penalty (0.03)
        self.assertAlmostEqual(
            grpo_mod.compute_train_reward(env_reward=0.95, task_success=1.0, output_tokens=975, lam_tok=0.06, target_tokens=650),
            0.92,
            places=5,
        )
        # Solved task far above 2x target_tokens is capped at full lam_tok penalty (0.06)
        self.assertAlmostEqual(
            grpo_mod.compute_train_reward(env_reward=0.95, task_success=1.0, output_tokens=5000, lam_tok=0.06, target_tokens=650),
            0.89,
            places=5,
        )

    def test_select_curriculum_phase(self) -> None:
        p_a = grpo_mod.select_curriculum_phase(step=1, total_steps=360)
        p_b = grpo_mod.select_curriculum_phase(step=150, total_steps=360)
        p_c = grpo_mod.select_curriculum_phase(step=300, total_steps=360)
        self.assertEqual(p_a["phase"], "A")
        self.assertEqual(p_a["lam_tok"], 0.0)
        self.assertEqual(p_b["phase"], "B")
        self.assertEqual(p_b["lam_tok"], 0.0)
        self.assertEqual(p_c["phase"], "C")
        self.assertAlmostEqual(p_c["lam_tok"], 0.06)

    def test_parse_first_tool_call_variants(self) -> None:
        # Prefix-prompted unopened `{thought}</think>` (generated after `<|im_start|>assistant\n<think>\n`)
        txt_unopened = (
            "Checking {db_conn_used: 96, ram_cap: 150}; need scale_db_pool.\n</think>\n\n"
            '<tool_call>{"tool": "apply_fix", "args": {"service": "orders-db-12", "fix": "scale_db_pool", "params": {"target_connections": 148}}}</tool_call>'
        )
        parsed_unopened = grpo_mod.parse_first_tool_call(txt_unopened)
        self.assertEqual(parsed_unopened["tool"], "apply_fix")
        self.assertEqual(parsed_unopened["args"]["params"]["target_connections"], 148)

        # With <plan> containing stray JSON braces + nested params dict
        txt_plan = (
            "<plan>Checking {db_conn_used: 90}; need scale_db_pool with params.</plan>\n"
            '<tool_call>{"tool": "apply_fix", "args": {"service": "orders-db-12", "fix": "scale_db_pool", "params": {"target_connections": 140}}}</tool_call>'
        )
        parsed_plan = grpo_mod.parse_first_tool_call(txt_plan)
        self.assertEqual(parsed_plan["tool"], "apply_fix")
        self.assertEqual(parsed_plan["args"]["params"]["target_connections"], 140)

        # With legacy <think> containing stray JSON braces + nested params dict
        txt_think = (
            "<think>Checking {db_conn_used: 90}; need scale_db_pool with params.</think>\n"
            '<tool_call>{"tool": "apply_fix", "args": {"service": "orders-db-12", "fix": "scale_db_pool", "params": {"target_connections": 140}}}</tool_call>'
        )
        parsed = grpo_mod.parse_first_tool_call(txt_think)
        self.assertEqual(parsed["tool"], "apply_fix")
        self.assertEqual(parsed["args"]["service"], "orders-db-12")
        self.assertEqual(parsed["args"]["params"]["target_connections"], 140)

        # Bare JSON without tags
        txt_bare = '{"tool": "check_health", "args": {"service": "orders-db-12"}}'
        self.assertEqual(
            grpo_mod.parse_first_tool_call(txt_bare),
            {"tool": "check_health", "args": {"service": "orders-db-12"}},
        )

        # Without <think>
        txt_plain = '<tool_call>{"tool": "read_runbook", "args": {}}</tool_call>'
        self.assertEqual(grpo_mod.parse_first_tool_call(txt_plain), {"tool": "read_runbook", "args": {}})

        # Native OpenAI/Qwen {"name", "arguments"} format
        txt_native = '<tool_call>{"name": "query_metrics", "arguments": {"service": "auth-api-42"}}</tool_call>'
        self.assertEqual(
            grpo_mod.parse_first_tool_call(txt_native),
            {"tool": "query_metrics", "args": {"service": "auth-api-42"}},
        )

        # Unparseable output falls back safely to finish
        fallback = grpo_mod.parse_first_tool_call("I am not sure what to do next.")
        self.assertEqual(fallback["tool"], "finish")


class TestColabDryRuns(unittest.TestCase):
    def test_sft_coldstart_dry_run_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "sft_dryrun.json"
            env = dict(os.environ)
            env["DRY_RUN"] = "1"
            env["EVAL_OUTPUT"] = str(out_path)
            env["SFT_TASKS"] = "6"
            proc = subprocess.run(
                [sys.executable, str(COLAB_DIR / "sft_coldstart.py")],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(out_path.is_file(), proc.stderr)
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(data["mode"], "dry_run")
            self.assertTrue(data["assistant_only_mask_verified"])
            self.assertEqual(data["oracle_mean_reward"], 1.0)
            self.assertEqual(data["lora_config"]["r"], 32)
            self.assertEqual(data["lora_config"]["lora_alpha"], 64)

    def test_train_grpo_dry_run_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "grpo_dryrun.json"
            env = dict(os.environ)
            env["DRY_RUN"] = "1"
            env["EVAL_OUTPUT"] = str(out_path)
            env["EVAL_EPISODES"] = "6"
            proc = subprocess.run(
                [sys.executable, str(COLAB_DIR / "train_grpo.py")],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(out_path.is_file(), proc.stderr)
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(data["mode"], "dry_run")
            self.assertTrue(data["drgrpo_self_check"]["degenerate_filter_ok"])
            self.assertTrue(data["drgrpo_self_check"]["failed_task_token_penalty_zero"])
            self.assertEqual(data["drgrpo_self_check"]["curriculum_phases"], ["A", "B", "C"])
            self.assertGreaterEqual(len(data["entries"]), 1)
            self.assertEqual(data["entries"][0]["total_reward"], 1.0)

    def test_eval_local_and_export_gguf_dry_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eval_out = Path(tmp) / "eval_local.json"
            rc = eval_local_mod.main(
                ["--dry-run", "--public-episodes", "6", "--non-degradation", "--eval-output", str(eval_out)]
            )
            self.assertEqual(rc, 0)
            eval_data = json.loads(eval_out.read_text(encoding="utf-8"))
            self.assertEqual(eval_data["product_slug"], "budget-ops-env")
            self.assertIn("non_degradation", eval_data)
            entry = eval_data["entries"][0]
            self.assertIn("avg_output_tokens", entry)
            self.assertIn("by_difficulty", entry)
            self.assertIn("base_revision", entry)

            export_out = Path(tmp) / "export_plan.json"
            rc2 = export_mod.main(["--dry-run", "--summary-output", str(export_out)])
            self.assertEqual(rc2, 0)
            exp_data = json.loads(export_out.read_text(encoding="utf-8"))
            self.assertEqual(exp_data["quant_types"], ["Q4_K_M", "Q8_0"])
            self.assertTrue(exp_data["disk_first_compliant"])

            # Guard blocks real writes to Windows C:\ when dry_run=False
            if os.name == "nt":
                with self.assertRaises(RuntimeError):
                    export_mod._guard_not_windows_c_drive(Path("C:\\tmp_forbidden"), dry_run=False)


class TestFrontierApiHarness(unittest.TestCase):
    def test_pricing_table_december_2026_models(self) -> None:
        required = {
            "claude-fable-5-2": (8.00, 40.00),
            "claude-opus-5-5": (4.00, 20.00),
            "claude-sonnet-5-5": (2.00, 10.00),
            "claude-haiku-5-5": (0.10, 0.50),
            "gpt-6.2-astra": (8.00, 40.00),
            "gpt-6.2-sol": (2.00, 10.00),
            "gemini-4-carbon": (4.00, 20.00),
            "deepseek-v4-pro": (0.66, 1.98),
        }
        for mid, (in_p, out_p) in required.items():
            self.assertIn(mid, frontier_mod.MODEL_PRICING)
            cfg = frontier_mod.resolve_model_config(mid)
            self.assertAlmostEqual(cfg["input_per_m"], in_p)
            self.assertAlmostEqual(cfg["output_per_m"], out_p)

        or_cfg = frontier_mod.resolve_model_config("openrouter:qwen/qwen4-35b-a3b")
        self.assertEqual(or_cfg["provider"], "openrouter")
        self.assertEqual(or_cfg["api_model"], "qwen/qwen4-35b-a3b")

        # Anthropic prompt caching attaches ephemeral cache_control
        sample_tools = [{"type": "function", "function": {"name": "read_runbook", "description": "d", "parameters": {}}}]
        anth_tools = frontier_mod._anthropic_tools_from_openai(sample_tools)
        self.assertEqual(anth_tools[-1]["cache_control"], {"type": "ephemeral"})

    def test_mock_checkpoint_resume_and_aggregated_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ckpt = Path(tmp) / "fable_ckpt.jsonl"
            out = Path(tmp) / "fable_eval.json"

            # First pass: 3 episodes
            rc1 = frontier_mod.main(
                [
                    "--model", "claude-fable-5-2",
                    "--split", "public_eval",
                    "--count", "3",
                    "--max-usd", "10.0",
                    "--checkpoint", str(ckpt),
                    "--output", str(out),
                    "--mock",
                    "--mock-policy", "oracle",
                ]
            )
            self.assertEqual(rc1, 0)
            lines_pass1 = [ln for ln in ckpt.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines_pass1), 3)

            # Second pass (resume): expand to 6 episodes — first 3 must be reused, not duplicated
            rc2 = frontier_mod.main(
                [
                    "--model", "claude-fable-5-2",
                    "--split", "public_eval",
                    "--count", "6",
                    "--max-usd", "10.0",
                    "--checkpoint", str(ckpt),
                    "--output", str(out),
                    "--mock",
                    "--mock-policy", "oracle",
                ]
            )
            self.assertEqual(rc2, 0)
            lines_pass2 = [ln for ln in ckpt.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines_pass2), 6)
            task_ids = [json.loads(ln)["task_id"] for ln in lines_pass2]
            self.assertEqual(len(set(task_ids)), 6)

            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(summary["schema_version"], 3)
            self.assertFalse(summary["budget_cap_reached"])
            entry = summary["entries"][0]
            self.assertEqual(entry["model_id"], "claude-fable-5-2")
            self.assertEqual(entry["episodes"], 6)
            self.assertEqual(entry["task_success_rate"], 1.0)
            self.assertIsNotNone(entry["cost_per_solved_usd"])
            self.assertGreater(entry["cost_per_solved_usd"], 0.0)
            self.assertGreater(entry["avg_output_tokens"], 0.0)
            self.assertIn("by_difficulty", entry)

    def test_mock_hard_budget_cap_stops_before_overspending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ckpt = Path(tmp) / "astra_cap.jsonl"
            out = Path(tmp) / "astra_cap.json"
            rc = frontier_mod.main(
                [
                    "--model", "gpt-6.2-astra",
                    "--split", "public_eval",
                    "--count", "10",
                    "--max-usd", "0.12",
                    "--checkpoint", str(ckpt),
                    "--output", str(out),
                    "--mock",
                    "--mock-policy", "oracle",
                    "--mock-cost-per-episode", "0.05",
                ]
            )
            self.assertEqual(rc, 0)
            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(summary["budget_cap_reached"])
            self.assertLessEqual(summary["spent_inference_usd"], 0.12)
            # At $0.05/ep and max $0.12, exactly 2 episodes fit ($0.10 <= $0.12, 3rd would be $0.15 > $0.12)
            self.assertEqual(summary["entries"][0]["episodes"], 2)


class _MockQwen35ChatMLTokenizer:
    """Faithful mock of Qwen3/Qwen3.5 ChatML Jinja tokenizer behavior.

    - Strips `<think>...</think>` blocks from non-final assistant turns (the exact trigger of bug C2).
    - Never strips `<plan>...</plan>` blocks.
    - Injects `<think>\\n\\n</think>\\n\\n` on `enable_thinking=False` generation prompts and final assistant turns.
    - Preserves special ChatML markers as distinct integer token IDs.
    """

    _SPECIAL_TOKENS = (
        "<|im_start|>",
        "<|im_end|>",
        "<think>",
        "</think>",
        "<plan>",
        "</plan>",
        "<tool_call>",
        "</tool_call>",
        "<tool_response>",
        "</tool_response>",
        "\n",
    )

    def __init__(self) -> None:
        self._vocab: dict[str, int] = {}
        self._id_to_tok: dict[int, str] = {}
        for tok in self._SPECIAL_TOKENS:
            self._intern(tok)
        self.eos_token_id = self._vocab["<|im_end|>"]
        self.pad_token_id = self.eos_token_id
        self.last_enable_thinking: object = None
        escaped = sorted((re.escape(t) for t in self._SPECIAL_TOKENS), key=len, reverse=True)
        self._split_re = re.compile("(" + "|".join(escaped) + r"|\s+|[^\s<>]+|[<>])")

    def _intern(self, tok: str) -> int:
        if tok not in self._vocab:
            idx = len(self._vocab) + 1
            self._vocab[tok] = idx
            self._id_to_tok[idx] = tok
        return self._vocab[tok]

    def apply_chat_template(
        self,
        messages,
        *,
        tokenize: bool = False,
        add_generation_prompt: bool = False,
        enable_thinking: bool = True,
    ) -> str:
        assert not tokenize
        self.last_enable_thinking = enable_thinking
        # Faithful to Qwen/Qwen3.5 chat_template.jinja `ns.last_query_index`:
        # finds last `user` message that is NOT a `<tool_response>...</tool_response>` block!
        last_query_idx = len(messages) - 1
        for i in range(len(messages) - 1, -1, -1):
            if messages[i]["role"] == "user":
                c_trim = messages[i]["content"].strip()
                if not (c_trim.startswith("<tool_response>") and c_trim.endswith("</tool_response>")):
                    last_query_idx = i
                    break

        parts = []
        for i, m in enumerate(messages):
            role = m["role"]
            content = m["content"]
            if role == "assistant":
                reasoning = ""
                if "</think>" in content:
                    reasoning = content.split("</think>")[0].rstrip("\n").split("<think>")[-1].lstrip("\n").strip()
                    content = content.split("</think>")[-1].lstrip("\n")
                if i > last_query_idx:
                    if enable_thinking:
                        content = f"<think>\n{reasoning}\n</think>\n\n{content}"
                    elif "<think>" not in content:
                        content = "<think>\n\n</think>\n\n" + content
            parts.append(f"<|im_start|>{role}\n{content}<|im_end|>\n")

        if add_generation_prompt:
            if not enable_thinking:
                parts.append("<|im_start|>assistant\n<think>\n\n</think>\n\n")
            else:
                parts.append("<|im_start|>assistant\n<think>\n")
        return "".join(parts)

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        if not text:
            return []
        return [self._intern(tok) for tok in self._split_re.findall(text) if tok]

    def decode(self, ids, skip_special_tokens: bool = False) -> str:
        out = []
        for idx in ids:
            tok = self._id_to_tok[int(idx)]
            if skip_special_tokens and tok in ("<|im_start|>", "<|im_end|>"):
                continue
            out.append(tok)
        return "".join(out)


class TestAuditRegressionsColab(unittest.TestCase):
    def test_qwen35_tokenize_trajectory_preserves_plan_and_masks_strictly(self) -> None:
        tok = _MockQwen35ChatMLTokenizer()
        messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "incident prompt"},
            {
                "role": "assistant",
                "content": '<think>\nread runbook first\n</think>\n\n<tool_call>{"tool":"read_runbook","args":{}}</tool_call>',
            },
            {"role": "user", "content": "<tool_response>RB_OK</tool_response>"},
            {
                "role": "assistant",
                "content": '<think>\nclose incident\n</think>\n\n<tool_call>{"tool":"finish","args":{"summary":"ok"}}</tool_call>',
            },
        ]
        out = sft_mod.tokenize_trajectory_with_mask(tok, messages, max_seq_length=8192, return_stats=True)
        self.assertFalse(out["was_truncated"])
        self.assertEqual(tok.last_enable_thinking, True)

        ids = out["input_ids"]
        labels = out["labels"]
        full_decoded = tok.decode(ids, skip_special_tokens=False)
        # Both native <think> blocks MUST survive Qwen3.5 multi-turn `<tool_response>` rendering
        self.assertIn("<think>\nread runbook first\n</think>", full_decoded)
        self.assertIn("<think>\nclose incident\n</think>", full_decoded)

        unmasked_text = tok.decode([i for i, l in zip(ids, labels) if l != -100], skip_special_tokens=False)
        masked_text = tok.decode([i for i, l in zip(ids, labels) if l == -100], skip_special_tokens=False)
        # Assistant generated thought body + </think> + tool calls + <|im_end|> are unmasked
        self.assertIn("read runbook first\n</think>", unmasked_text)
        self.assertIn("close incident\n</think>", unmasked_text)
        self.assertIn("<|im_end|>", unmasked_text)
        # System, user, tool_response, and generation-prompt prefix `<|im_start|>assistant\n<think>\n` are masked (-100)
        self.assertNotIn("RB_OK", unmasked_text)
        self.assertNotIn("incident prompt", unmasked_text)
        self.assertNotIn("<think>", unmasked_text)
        self.assertIn("<tool_response>RB_OK</tool_response>", masked_text)

    def test_build_tool_response_suffix_ids_bit_exact_on_qwen35_and_truncated_eos(self) -> None:
        tok = _MockQwen35ChatMLTokenizer()
        init_msgs = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "start incident"},
        ]
        full_ids = tok.encode(grpo_mod._apply_chat(tok, init_msgs, add_generation_prompt=True), add_special_tokens=False)
        turns = [("system_and_user", len(full_ids))]

        # Turn 1: clean assistant reply generated after `<|im_start|>assistant\n<think>\n`
        turn1_ids = tok.encode(
            'step1\n</think>\n\n<tool_call>{"tool":"read_runbook","args":{}}</tool_call><|im_end|>',
            add_special_tokens=False,
        )
        full_ids.extend(turn1_ids)
        turns.append(("assistant", len(turn1_ids)))

        suf1 = grpo_mod.build_tool_response_suffix_ids(tok, turn1_ids, "RB_OK")
        full_ids.extend(suf1)
        turns.append(("tool_response", len(suf1)))

        decoded_after_t1 = tok.decode(full_ids, skip_special_tokens=False)
        self.assertIn("<|im_end|>\n<|im_start|>user\n<tool_response>RB_OK</tool_response><|im_end|>\n<|im_start|>assistant\n<think>\n", decoded_after_t1)
        self.assertNotIn("<|im_end|><|im_start|>", decoded_after_t1)

        # Turn 2: truncated generation hitting max_new_tokens WITHOUT <|im_end|>
        turn2_ids = tok.encode('step2 truncated\n</think>\n\n<tool_call>{"tool":"read_alerts"', add_special_tokens=False)
        full_ids.extend(turn2_ids)
        turns.append(("assistant", len(turn2_ids)))

        suf2 = grpo_mod.build_tool_response_suffix_ids(tok, turn2_ids, "OBS_2")
        full_ids.extend(suf2)
        turns.append(("tool_response", len(suf2)))

        decoded_after_t2 = tok.decode(full_ids, skip_special_tokens=False)
        self.assertIn('{"tool":"read_alerts"<|im_end|>\n<|im_start|>user\n<tool_response>OBS_2</tool_response><|im_end|>\n<|im_start|>assistant\n<think>\n', decoded_after_t2)

        # Verify mask covers strictly assistant generated tokens
        mask = grpo_mod.build_env_token_mask(turns)
        self.assertEqual(len(mask), len(full_ids))
        assistant_decoded = tok.decode([i for i, m in zip(full_ids, mask) if m == 1], skip_special_tokens=False)
        self.assertNotIn("RB_OK", assistant_decoded)
        self.assertNotIn("OBS_2", assistant_decoded)
        self.assertIn("step1\n</think>", assistant_decoded)
        self.assertIn("step2 truncated\n</think>", assistant_decoded)

    def test_compact_system_prompt_and_8192_defaults(self) -> None:
        from rl_foundry.adapters import to_openai_tools
        from rl_foundry.loader import load_product_module

        env = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv()
        try:
            tools_schema = to_openai_tools(env)
            sft_prompt = sft_mod.build_system_prompt(tools_schema)
            grpo_prompt = grpo_mod.build_system_prompt(tools_schema)
            self.assertEqual(sft_prompt, grpo_prompt)
            self.assertLessEqual(len(sft_prompt), 2200)
            self.assertIn("<tool_call>", sft_prompt)
            self.assertIn("scale_db_pool", sft_prompt)
            self.assertIn("reroute_traffic", sft_prompt)
        finally:
            env.close()

        self.assertEqual(sft_mod.DEFAULT_MAX_SEQ_LENGTH, 8192)
        self.assertEqual(grpo_mod.DEFAULT_MAX_SEQ_LENGTH, 8192)
        self.assertEqual(eval_local_mod.DEFAULT_MAX_SEQ_LENGTH, 16384)
        self.assertEqual(export_mod.DEFAULT_CTX_SIZE, 16384)

    def test_sft_num_items_in_batch_scaling_warmup_and_dtype_compat(self) -> None:
        # 8 microbatches with varying active counts summing to num_items_in_batch
        microbatch_nlls = [[1.0, 2.0, 3.0], [4.0, 5.0], [2.0, 2.0, 2.0, 2.0]]
        total_items = sum(len(mb) for mb in microbatch_nlls)
        expected_mean = sum(sum(mb) for mb in microbatch_nlls) / total_items
        accumulated = sum(
            sft_mod.compute_masked_ce_loss_scale(sum(mb), len(mb), num_items_in_batch=total_items)
            for mb in microbatch_nlls
        )
        self.assertAlmostEqual(accumulated, expected_mean, places=9)
        # Without num_items_in_batch, falls back to standard microbatch mean
        self.assertAlmostEqual(
            sft_mod.compute_masked_ce_loss_scale(6.0, 3, num_items_in_batch=None),
            2.0,
            places=9,
        )

        # Warmup steps accounts for full num_epochs (e.g., 500 samples, eff_bs=16, epochs=1.5 -> 47 steps -> 4 warmup)
        self.assertEqual(sft_mod.compute_sft_warmup_steps(500, 2, 8, 1.5), 4)
        self.assertEqual(sft_mod._select_dtype_kwarg("4.52.0"), "torch_dtype")
        self.assertEqual(sft_mod._select_dtype_kwarg("4.55.4"), "torch_dtype")
        self.assertEqual(sft_mod._select_dtype_kwarg("4.56.0"), "dtype")
        self.assertEqual(sft_mod._select_dtype_kwarg("5.4.0"), "dtype")

    def test_drgrpo_constant_denominator_and_resume_state(self) -> None:
        # Constant Dr.GRPO denominator is independent of individual trajectory token counts
        scale_short = grpo_mod.compute_drgrpo_trajectory_loss_scale(650.0, num_items=8)
        scale_long = grpo_mod.compute_drgrpo_trajectory_loss_scale(650.0, num_items=8)
        self.assertEqual(scale_short, 5200.0)
        self.assertEqual(scale_short, scale_long)
        self.assertFalse(hasattr(grpo_mod, "_init_optional_vllm"))

        with tempfile.TemporaryDirectory() as tmp:
            ckpt_dir = Path(tmp) / "step-0150"
            grpo_mod.save_trainer_state(
                ckpt_dir,
                {"step": 150, "skipped_degenerate": 7, "rng_seed": 2026, "ablation_mode": "full"},
            )
            loaded = grpo_mod.load_trainer_state(str(ckpt_dir))
            self.assertIsNotNone(loaded)
            self.assertEqual(grpo_mod.resolve_resume_start_step(0, loaded), 150)
            self.assertEqual(grpo_mod.resolve_resume_start_step(200, loaded), 200)

    def test_eval_local_ifeval_never_auto_passes_unimplemented_and_export_gguf_helpers(self) -> None:
        # Unimplemented IFEval constraints must be skipped, NEVER marked passed
        res = eval_local_mod.evaluate_ifeval_constraints(
            "hello world",
            ["length_constraints:number_paragraphs", "detectable_content:postscript"],
            [{"num_paragraphs": 3}, {"postscript_marker": "P.S."}],
        )
        self.assertEqual(res["verified_count"], 0)
        self.assertEqual(res["skipped_unverified_count"], 2)
        self.assertFalse(res["fully_verified_prompt"])
        self.assertFalse(res["all_verified_passed"])

        # Implemented constraint passes accurately when satisfied
        res_ok = eval_local_mod.evaluate_ifeval_constraints(
            "hello world",
            ["change_case:english_lowercase", "punctuation:no_comma"],
            [{}, {}],
        )
        self.assertTrue(res_ok["fully_verified_prompt"])
        self.assertTrue(res_ok["all_verified_passed"])

        # export_gguf helpers: CUDA cmake + -ngl 99 + --ctx-size 8192 + --jinja + enable_thinking=False + content=None guard
        self.assertIn("-DGGML_CUDA=ON", export_mod._cmake_configure_cmd(Path("/tmp/b"), True))
        self.assertIn("-DGGML_CUDA=OFF", export_mod._cmake_configure_cmd(Path("/tmp/b"), False))
        srv_cmd = export_mod._llama_server_cmd(Path("/tmp/llama-server"), Path("/tmp/m.gguf"), 8089, 16384, True)
        self.assertIn("--ctx-size", srv_cmd)
        self.assertIn("16384", srv_cmd)
        self.assertIn("-np", srv_cmd)
        self.assertEqual(srv_cmd[srv_cmd.index("-np") + 1], "1")
        self.assertIn("--jinja", srv_cmd)
        self.assertIn("-ngl", srv_cmd)
        self.assertIn("99", srv_cmd)
        payload = export_mod._build_llama_server_payload("m.gguf", [{"role": "user", "content": "hi"}])
        self.assertEqual(payload["chat_template_kwargs"], {"enable_thinking": True})
        self.assertEqual(export_mod._extract_llama_server_reply({"choices": [{"message": {"content": None}}]}), "")
        self.assertIn(
            "<think>\ncheck pool\n</think>",
            export_mod._extract_llama_server_reply(
                {"choices": [{"message": {"reasoning_content": "check pool", "content": "<tool_call>{}</tool_call>"}}]}
            ),
        )


class TestAuditRegressionsFrontierApi(unittest.TestCase):
    def _make_env_and_task(self):
        from rl_foundry.adapters import to_openai_tools
        from rl_foundry.loader import load_product_module

        env = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv()
        gen = load_product_module(REPO_ROOT, "budget-ops-env", "generator").BudgetOpsGenerator()
        task = gen.generate_batch("public_eval", 1)[0]
        return env, task, to_openai_tools

    def test_gemini_tools_omits_empty_parameters_for_read_runbook(self) -> None:
        env, task, to_openai_tools = self._make_env_and_task()
        try:
            env.reset(task)
            decls = frontier_mod._gemini_tools_from_openai(to_openai_tools(env))[0]["functionDeclarations"]
            by_name = {d["name"]: d for d in decls}
            self.assertNotIn("parameters", by_name["read_runbook"])
            self.assertIn("parameters", by_name["get_topology"])
            self.assertIn("parameters", by_name["apply_fix"])
        finally:
            env.close()

    def test_deepseek_routes_to_openrouter_when_only_openrouter_key_present(self) -> None:
        cfg = frontier_mod.resolve_model_config("deepseek-v4-pro")
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "or-test-key"}, clear=True):
            routed_cfg, key = frontier_mod._resolve_provider_and_api_key(cfg)
            self.assertEqual(key, "or-test-key")
            self.assertEqual(routed_cfg["provider"], "openrouter")
            self.assertEqual(routed_cfg["api_model"], "deepseek/deepseek-v4-pro")

            captured_urls = []

            def _fake_post(url, headers, payload, **kwargs):
                captured_urls.append((url, payload["model"], payload.get("parallel_tool_calls")))
                return {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "tool_calls": [
                                    {
                                        "id": "call_fin",
                                        "type": "function",
                                        "function": {"name": "finish", "arguments": '{"summary":"done"}'},
                                    }
                                ],
                            }
                        }
                    ],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 10},
                }

            env, task, to_openai_tools = self._make_env_and_task()
            try:
                with mock.patch.object(frontier_mod, "_http_post_json", side_effect=_fake_post):
                    frontier_mod._run_live_api_episode(env, task, to_openai_tools, routed_cfg, key, remaining_usd=5.0)
            finally:
                env.close()

            self.assertEqual(len(captured_urls), 1)
            self.assertEqual(captured_urls[0][0], "https://openrouter.ai/api/v1/chat/completions")
            self.assertEqual(captured_urls[0][1], "deepseek/deepseek-v4-pro")
            self.assertEqual(captured_urls[0][2], False)

    def test_parallel_tool_calls_handled_defensively_across_openai_anthropic_gemini(self) -> None:
        env, task, to_openai_tools = self._make_env_and_task()
        try:
            # 1) OpenAI reasoning model (gpt-6.2-astra): max_completion_tokens=2048, no temperature, parallel_tool_calls=False
            openai_payloads = []
            openai_responses = iter(
                [
                    {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "tool_calls": [
                                        {
                                            "id": "call_1",
                                            "type": "function",
                                            "function": {"name": "read_runbook", "arguments": "{}"},
                                        },
                                        {
                                            "id": "call_2",
                                            "type": "function",
                                            "function": {"name": "read_alerts", "arguments": "{}"},
                                        },
                                    ],
                                }
                            }
                        ],
                        "usage": {"prompt_tokens": 200, "completion_tokens": 40},
                    },
                    {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "tool_calls": [
                                        {
                                            "id": "call_3",
                                            "type": "function",
                                            "function": {"name": "finish", "arguments": '{"summary":"done"}'},
                                        }
                                    ],
                                }
                            }
                        ],
                        "usage": {"prompt_tokens": 250, "completion_tokens": 20},
                    },
                ]
            )

            def _mock_openai(url, headers, payload, **kwargs):
                openai_payloads.append(json.loads(json.dumps(payload)))
                return next(openai_responses)

            cfg_oai = frontier_mod.resolve_model_config("gpt-6.2-astra")
            with mock.patch.object(frontier_mod, "_http_post_json", side_effect=_mock_openai):
                frontier_mod._run_live_api_episode(env, task, to_openai_tools, cfg_oai, "sk-test", remaining_usd=5.0)

            self.assertEqual(len(openai_payloads), 2)
            self.assertEqual(openai_payloads[0]["parallel_tool_calls"], False)
            self.assertEqual(openai_payloads[0]["max_completion_tokens"], 2048)
            self.assertNotIn("max_tokens", openai_payloads[0])
            self.assertNotIn("temperature", openai_payloads[0])
            turn2_tool_msgs = [m for m in openai_payloads[1]["messages"] if m.get("role") == "tool"]
            self.assertEqual([m["tool_call_id"] for m in turn2_tool_msgs], ["call_1", "call_2"])
            self.assertIn("ERROR: only one tool call per turn allowed", turn2_tool_msgs[1]["content"])

            # 2) Anthropic: disable_parallel_tool_use=True, cache_control on last user msg, cache_creation 1.25x pricing
            anth_payloads = []
            anth_responses = iter(
                [
                    {
                        "content": [
                            {"type": "tool_use", "id": "toolu_1", "name": "read_runbook", "input": {}},
                            {"type": "tool_use", "id": "toolu_2", "name": "read_alerts", "input": {}},
                        ],
                        "usage": {
                            "input_tokens": 1000,
                            "cache_creation_input_tokens": 2000,
                            "cache_read_input_tokens": 500,
                            "output_tokens": 50,
                        },
                    },
                    {
                        "content": [
                            {"type": "tool_use", "id": "toolu_3", "name": "finish", "input": {"summary": "done"}},
                        ],
                        "usage": {
                            "input_tokens": 100,
                            "cache_creation_input_tokens": 0,
                            "cache_read_input_tokens": 3000,
                            "output_tokens": 20,
                        },
                    },
                ]
            )

            def _mock_anth(url, headers, payload, **kwargs):
                anth_payloads.append(json.loads(json.dumps(payload)))
                return next(anth_responses)

            cfg_anth = frontier_mod.resolve_model_config("claude-sonnet-5-5")
            with mock.patch.object(frontier_mod, "_http_post_json", side_effect=_mock_anth):
                rec_anth = frontier_mod._run_live_api_episode(env, task, to_openai_tools, cfg_anth, "ant-key", remaining_usd=5.0)

            self.assertEqual(len(anth_payloads), 2)
            self.assertEqual(anth_payloads[0]["tool_choice"], {"type": "any", "disable_parallel_tool_use": True})
            self.assertEqual(anth_payloads[0]["max_tokens"], 2048)
            # Ephemeral cache_control breakpoint on last user message
            last_user_t1 = anth_payloads[0]["messages"][-1]["content"]
            self.assertEqual(last_user_t1[-1]["cache_control"], {"type": "ephemeral"})
            turn2_user_blocks = anth_payloads[1]["messages"][-1]["content"]
            self.assertEqual([b["tool_use_id"] for b in turn2_user_blocks], ["toolu_1", "toolu_2"])
            self.assertTrue(turn2_user_blocks[1]["is_error"])
            self.assertEqual(turn2_user_blocks[-1]["cache_control"], {"type": "ephemeral"})
            # Verify 1.25x cache_creation_input_tokens pricing:
            # input=1100 @ $2/M, cache_creation=2000 @ $2.50/M, cached=3500 @ $0.20/M, output=70 @ $10/M
            expected_anth_usd = round(
                (1100 / 1e6) * 2.0 + (2000 / 1e6) * 2.5 + (3500 / 1e6) * 0.2 + (70 / 1e6) * 10.0, 8
            )
            self.assertAlmostEqual(rec_anth["inference_usd"], expected_anth_usd, places=8)

            # 3) Gemini: multi-functionCall defense + thoughtsTokenCount summed into output_tokens
            gem_payloads = []
            gem_responses = iter(
                [
                    {
                        "candidates": [
                            {
                                "content": {
                                    "role": "model",
                                    "parts": [
                                        {"functionCall": {"name": "read_runbook", "args": {}}},
                                        {"functionCall": {"name": "read_alerts", "args": {}}},
                                    ],
                                }
                            }
                        ],
                        "usageMetadata": {
                            "promptTokenCount": 500,
                            "cachedContentTokenCount": 100,
                            "candidatesTokenCount": 40,
                            "thoughtsTokenCount": 160,
                        },
                    },
                    {
                        "candidates": [
                            {
                                "content": {
                                    "role": "model",
                                    "parts": [{"functionCall": {"name": "finish", "args": {"summary": "done"}}}],
                                }
                            }
                        ],
                        "usageMetadata": {
                            "promptTokenCount": 600,
                            "cachedContentTokenCount": 200,
                            "candidatesTokenCount": 20,
                            "thoughtsTokenCount": 80,
                        },
                    },
                ]
            )

            def _mock_gem(url, headers, payload, **kwargs):
                gem_payloads.append(json.loads(json.dumps(payload)))
                return next(gem_responses)

            cfg_gem = frontier_mod.resolve_model_config("gemini-4-carbon")
            with mock.patch.object(frontier_mod, "_http_post_json", side_effect=_mock_gem):
                rec_gem = frontier_mod._run_live_api_episode(env, task, to_openai_tools, cfg_gem, "gem-key", remaining_usd=5.0)

            self.assertEqual(len(gem_payloads), 2)
            self.assertEqual(gem_payloads[0]["generationConfig"]["maxOutputTokens"], 2048)
            turn2_parts = gem_payloads[1]["contents"][-1]["parts"]
            self.assertEqual(len(turn2_parts), 2)
            self.assertEqual(turn2_parts[0]["functionResponse"]["name"], "read_runbook")
            self.assertEqual(turn2_parts[1]["functionResponse"]["name"], "read_alerts")
            self.assertIn("error", turn2_parts[1]["functionResponse"]["response"])
            # Output tokens MUST include thoughtsTokenCount (40+160 + 20+80 = 300)
            self.assertEqual(rec_gem["output_tokens"], 300)
            expected_gem_usd = round(
                (800 / 1e6) * 4.0 + (300 / 1e6) * 0.4 + (300 / 1e6) * 20.0, 8
            )
            self.assertAlmostEqual(rec_gem["inference_usd"], expected_gem_usd, places=8)
        finally:
            env.close()

    def test_aborted_budget_cap_episodes_not_completed_and_reexecuted_on_resume(self) -> None:
        from rl_foundry.loader import load_product_module

        gen = load_product_module(REPO_ROOT, "budget-ops-env", "generator").BudgetOpsGenerator()
        tasks = gen.generate_batch("public_eval", 3)

        with tempfile.TemporaryDirectory() as tmp:
            ckpt = Path(tmp) / "resume_ckpt.jsonl"
            out = Path(tmp) / "resume_eval.json"

            # Seed checkpoint with task[0] aborted mid-episode (task_success=0.0, spent $0.04)
            aborted_rec = {
                "task_id": tasks[0].task_id,
                "split": "public_eval",
                "difficulty": tasks[0].difficulty,
                "model_id": "claude-sonnet-5-5",
                "breakdown": {
                    "task_success": 0.0,
                    "policy_compliance": 1.0,
                    "efficiency_score": 0.0,
                    "total_reward": 0.1,
                },
                "budget": {"steps_used": 2, "cost_used": 0.5},
                "usage": {"input_tokens": 500, "cached_input_tokens": 0, "output_tokens": 30},
                "output_tokens": 30,
                "inference_usd": 0.04,
                "tool_usd": 0.05,
                "total_usd": 0.09,
                "aborted_budget_cap": True,
            }
            frontier_mod.append_checkpoint_jsonl(ckpt, aborted_rec)

            completed, spent, aborted_n = frontier_mod.load_checkpoint_state(ckpt)
            self.assertEqual(len(completed), 0)
            self.assertEqual(aborted_n, 1)
            self.assertAlmostEqual(spent, 0.04, places=6)

            # Resume with higher --max-usd: task[0] MUST be re-executed, metrics stay 100% clean, spend includes $0.04
            rc = frontier_mod.main(
                [
                    "--model", "claude-sonnet-5-5",
                    "--split", "public_eval",
                    "--count", "3",
                    "--max-usd", "5.0",
                    "--checkpoint", str(ckpt),
                    "--output", str(out),
                    "--mock",
                    "--mock-policy", "oracle",
                    "--mock-cost-per-episode", "0.05",
                ]
            )
            self.assertEqual(rc, 0)
            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(summary["budget_cap_reached"])
            entry = summary["entries"][0]
            self.assertEqual(entry["episodes"], 3)
            self.assertEqual(entry["task_success_rate"], 1.0)
            self.assertEqual(entry["total_reward"], 1.0)
            # Spent USD accounts for aborted attempt ($0.04) + 3 completed episodes ($0.15) = $0.19
            self.assertAlmostEqual(summary["spent_inference_usd"], 0.19, places=6)

    def test_stage1_stage2_adapter_composition_and_init_resolution(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ckpt = Path(td) / "stage2_ckpt"
            grpo_mod.save_trainer_state(
                ckpt,
                {
                    "step": 100,
                    "skipped_degenerate": 4,
                    "rng_seed": 2026,
                    "ablation_mode": "full",
                    "train_steps": 360,
                    "init_adapter_repo": "lydius-staging/budgetops-sft-stage1",
                },
            )
            # Auto-detects Stage-1 SFT adapter from trainer_state.json when explicit arg omitted
            resolved, state = grpo_mod.resolve_init_adapter_repo(str(ckpt), "")
            self.assertEqual(resolved, "lydius-staging/budgetops-sft-stage1")
            self.assertEqual(state["step"], 100)

            # Matching explicit arg succeeds
            resolved2, _ = grpo_mod.resolve_init_adapter_repo(str(ckpt), "lydius-staging/budgetops-sft-stage1")
            self.assertEqual(resolved2, "lydius-staging/budgetops-sft-stage1")

            # Conflicting explicit arg raises ValueError loudly
            with self.assertRaises(ValueError):
                grpo_mod.resolve_init_adapter_repo(str(ckpt), "lydius-staging/wrong-sft")

            # export_gguf dry-run surfaces init_adapter_repo in plan
            out_gguf = Path(td) / "gguf_plan.json"
            rc = export_mod.main(
                [
                    "--dry-run",
                    "--init-adapter-repo",
                    "lydius-staging/budgetops-sft-stage1",
                    "--adapter-repo",
                    str(ckpt),
                    "--summary-output",
                    str(out_gguf),
                ]
            )
            self.assertEqual(rc, 0)
            plan = json.loads(out_gguf.read_text(encoding="utf-8"))
            self.assertEqual(plan["init_adapter_repo"], "lydius-staging/budgetops-sft-stage1")

            # eval_local dry-run surfaces init_adapter_repo in summary
            out_eval = Path(td) / "eval_local.json"
            rc2 = eval_local_mod.main(
                [
                    "--dry-run",
                    "--init-adapter-repo",
                    "lydius-staging/budgetops-sft-stage1",
                    "--adapter-repo",
                    str(ckpt),
                    "--eval-output",
                    str(out_eval),
                ]
            )
            self.assertEqual(rc2, 0)
            ev = json.loads(out_eval.read_text(encoding="utf-8"))
            self.assertEqual(ev["init_adapter_repo"], "lydius-staging/budgetops-sft-stage1")

            # _try_run_lm_eval_ifeval skips single-peft CLI shortcut when Stage-1 + Stage-2 are composed
            self.assertIsNone(
                eval_local_mod._try_run_lm_eval_ifeval(
                    "Qwen/Qwen3.5-9B", str(ckpt), 10, init_adapter_repo="lydius-staging/budgetops-sft-stage1"
                )
            )

    def test_chatml_suffix_when_eos_differs_from_im_end(self) -> None:
        tok = _MockQwen35ChatMLTokenizer()
        # Simulate a tokenizer whose eos_token_id is <|endoftext|>, distinct from <|im_end|>
        tok.eos_token_id = tok.encode("<|endoftext|>", add_special_tokens=False)[0]
        new_ids = tok.encode('<plan>step</plan>\n<tool_call>{"tool":"read_alerts","args":{}}</tool_call><|endoftext|>')
        suffix_ids = grpo_mod.build_tool_response_suffix_ids(tok, new_ids, '{"alerts":[]}')
        suffix_text = tok.decode(suffix_ids, skip_special_tokens=False)
        self.assertTrue(suffix_text.startswith("<|im_end|>\n<|im_start|>user\n<tool_response>"))


class TestSubscriptionCliHarness(unittest.TestCase):
    def test_cli_system_prompt_matches_colab_and_exposes_all_param_keys_and_fault_enums(self) -> None:
        from rl_foundry.adapters import to_openai_tools
        from rl_foundry.loader import load_product_module

        env = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv()
        try:
            tools_schema = to_openai_tools(env)
            cli_prompt = frontier_mod.build_cli_system_prompt(tools_schema)
            sft_prompt = sft_mod.build_system_prompt(tools_schema)
            grpo_prompt = grpo_mod.build_system_prompt(tools_schema)
            self.assertEqual(cli_prompt, sft_prompt)
            self.assertEqual(cli_prompt, grpo_prompt)
            self.assertLessEqual(len(cli_prompt), 2200)

            for param_key in (
                "target_connections",
                "target_version",
                "ttl_seconds",
                "max_workers",
                "cert_profile",
                "shard_id",
                "fallback_region",
            ):
                self.assertIn(param_key, cli_prompt)
            for fault_name in (
                "connection_pool_exhausted",
                "bad_deploy_regression",
                "stale_cache_storm",
                "worker_oom_loop",
                "tls_cert_expired",
                "deadlock_queue_stall",
                "regional_az_brownout",
            ):
                self.assertIn(fault_name, cli_prompt)
        finally:
            env.close()

    def test_claude_cli_sandbox_isolation_and_sticky_dual_account_failover(self) -> None:
        from rl_foundry.loader import load_product_module

        env_cls = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv
        gen = load_product_module(REPO_ROOT, "budget-ops-env", "generator").BudgetOpsGenerator()
        task = gen.generate_batch("public_eval", 1)[0]
        probe_env = env_cls()
        try:
            oracle_seq = list(probe_env.oracle_actions(task))
        finally:
            probe_env.close()

        with tempfile.TemporaryDirectory() as td:
            acct2_dir = Path(td) / ".claude-acct2"
            acct2_dir.mkdir(parents=True, exist_ok=True)
            default_claude_dir = Path.home() / ".claude"
            ckpt = Path(td) / "claude_cli_ckpt.jsonl"
            out = Path(td) / "claude_cli_eval.json"

            recorded_calls = []
            action_iter = iter(oracle_seq)

            def _fake_claude_run(cmd, **kwargs):
                cwd_path = Path(kwargs["cwd"]).resolve()
                child_env = kwargs["env"]
                stdin_text = kwargs["input"]
                cfg_dir = child_env.get("CLAUDE_CONFIG_DIR")
                recorded_calls.append(
                    {
                        "cmd": list(cmd),
                        "cwd": cwd_path,
                        "cfg_dir": cfg_dir,
                        "has_api_key": "ANTHROPIC_API_KEY" in child_env,
                        "stdin_len": len(stdin_text),
                    }
                )
                # Verify strict anti-cheating sandbox isolation outside REPO_ROOT
                self.assertNotEqual(cwd_path, REPO_ROOT.resolve())
                self.assertNotIn(REPO_ROOT.resolve(), cwd_path.parents)
                self.assertIn("--safe-mode", cmd)
                self.assertIn("--no-session-persistence", cmd)
                self.assertIn("--effort", cmd)
                self.assertEqual(cmd[cmd.index("--effort") + 1], "high")
                tools_flag_idx = cmd.index("--tools")
                self.assertEqual(cmd[tools_flag_idx + 1], "")

                # Simulate Account 1 (default ~/.claude, CLAUDE_CONFIG_DIR unset) hitting usage quota
                if cfg_dir is None:
                    quota_json = json.dumps(
                        {
                            "is_error": True,
                            "result": "Claude AI usage limit reached (429 rate_limit). Try again later.",
                        }
                    )
                    return subprocess.CompletedProcess(cmd, returncode=1, stdout=quota_json, stderr="")

                # Account 2 succeeds across all turns
                act = next(action_iter, {"tool": "finish", "args": {"summary": "done"}})
                reply = f"<plan>step</plan>\n<tool_call>{json.dumps(act)}</tool_call>"
                ok_json = json.dumps(
                    {
                        "is_error": False,
                        "result": reply,
                        "usage": {
                            "input_tokens": 50,
                            "cache_creation_input_tokens": 200,
                            "cache_read_input_tokens": 600,
                            "output_tokens": 35,
                        },
                    }
                )
                return subprocess.CompletedProcess(cmd, returncode=0, stdout=ok_json, stderr="")

            with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "should-be-stripped"}):
                with mock.patch.object(frontier_mod, "resolve_cli_binary", return_value="claude-mock"):
                    with mock.patch.object(frontier_mod.subprocess, "run", side_effect=_fake_claude_run):
                        rc = frontier_mod.main(
                            [
                                "--model",
                                "claude-fable-5-2",
                                "--backend",
                                "cli",
                                "--split",
                                "public_eval",
                                "--count",
                                "1",
                                "--claude-config-dirs",
                                f"{default_claude_dir},{acct2_dir}",
                                "--checkpoint",
                                str(ckpt),
                                "--output",
                                str(out),
                            ]
                        )

            self.assertEqual(rc, 0)
            # First call hit Account 1 (cfg_dir=None), failed over to Account 2, and stayed sticky on Account 2!
            self.assertGreaterEqual(len(recorded_calls), 3)
            self.assertIsNone(recorded_calls[0]["cfg_dir"])
            for call_rec in recorded_calls[1:]:
                self.assertEqual(call_rec["cfg_dir"], str(acct2_dir.resolve()))
                self.assertFalse(call_rec["has_api_key"])
                self.assertGreater(call_rec["stdin_len"], 50)

            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(summary["mode"], "live_frontier_cli_eval")
            self.assertEqual(summary["reasoning_effort"], "high")
            self.assertEqual(summary["cli_failover_events"], 1)
            self.assertEqual(summary["billed_inference_usd"], 0.0)
            self.assertGreater(summary["spent_inference_usd"], 0.0)
            entry = summary["entries"][0]
            self.assertEqual(entry["backend"], "cli")
            self.assertEqual(entry["task_success_rate"], 1.0)
            self.assertEqual(entry["total_reward"], 1.0)

    def test_codex_cli_execution_failover_and_difficulty_filter(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            codex1 = Path(td) / ".codex-primary"
            codex2 = Path(td) / ".codex-backup"
            codex1.mkdir()
            codex2.mkdir()
            ckpt = Path(td) / "codex_cli_ckpt.jsonl"
            out = Path(td) / "codex_cli_eval.json"

            seen_homes = []

            def _fake_codex_run(cmd, **kwargs):
                child_env = kwargs["env"]
                home_used = child_env.get("CODEX_HOME")
                seen_homes.append(home_used)
                self.assertFalse("OPENAI_API_KEY" in child_env)
                self.assertIn("--skip-git-repo-check", cmd)
                self.assertIn("--ephemeral", cmd)
                self.assertEqual(cmd[-1], "-")

                if home_used == str(codex1.resolve()):
                    err_jsonl = (
                        '{"type":"thread.started"} '
                        '{"type":"error","message":"You’ve hit your usage limit. Try again at Dec 10th, 2026 8:41 AM."} '
                        '{"type":"turn.failed","error":{"message":"You’ve hit your usage limit."}}'
                    )
                    return subprocess.CompletedProcess(cmd, returncode=1, stdout=err_jsonl, stderr="")

                out_idx = cmd.index("-o")
                last_msg_path = Path(cmd[out_idx + 1])
                reply = '<plan>close</plan>\n<tool_call>{"tool":"finish","args":{"summary":"done"}}</tool_call>'
                last_msg_path.write_text(reply, encoding="utf-8")
                ok_jsonl = (
                    '{"type":"thread.started"}\n'
                    '{"type":"turn.completed","usage":{"input_tokens":400,"cached_input_tokens":100,"output_tokens":28}}\n'
                )
                return subprocess.CompletedProcess(cmd, returncode=0, stdout=ok_jsonl, stderr="")

            with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "should-be-stripped"}):
                with mock.patch.object(frontier_mod, "resolve_cli_binary", return_value="codex-mock"):
                    with mock.patch.object(frontier_mod.subprocess, "run", side_effect=_fake_codex_run):
                        rc = frontier_mod.main(
                            [
                                "--model",
                                "gpt-6.2-astra",
                                "--backend",
                                "cli",
                                "--split",
                                "public_eval",
                                "--difficulties",
                                "hard,adversarial",
                                "--count",
                                "4",
                                "--codex-home-dirs",
                                f"{codex1},{codex2}",
                                "--checkpoint",
                                str(ckpt),
                                "--output",
                                str(out),
                            ]
                        )

            self.assertEqual(rc, 0)
            self.assertEqual(seen_homes[0], str(codex1.resolve()))
            self.assertTrue(all(h == str(codex2.resolve()) for h in seen_homes[1:]))

            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(summary["cli_failover_events"], 1)
            self.assertEqual(summary["billed_inference_usd"], 0.0)
            entry = summary["entries"][0]
            self.assertEqual(entry["episodes"], 4)
            self.assertTrue(set(entry["by_difficulty"].keys()).issubset({"hard", "adversarial"}))
            self.assertEqual(sum(d["episodes"] for d in entry["by_difficulty"].values()), 4)

    def test_safeguard_aup_error_triggers_instant_hard_stop_without_failover(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            acct1 = Path(td) / ".claude-a1"
            acct2 = Path(td) / ".claude-a2"
            acct1.mkdir()
            acct2.mkdir()
            sandbox = Path(td) / "sb"
            sandbox.mkdir()
            called_dirs = []

            def _flagged_claude(cmd, **kwargs):
                called_dirs.append(kwargs["env"].get("CLAUDE_CONFIG_DIR"))
                flagged = json.dumps(
                    {
                        "is_error": True,
                        "result": "API Error: Fable 5.2's safeguards flagged this message (https://www.anthropic.com/legal/aup). 429 credit",
                    }
                )
                return subprocess.CompletedProcess(cmd, returncode=1, stdout=flagged, stderr="")

            pool = frontier_mod.CliAccountPool("anthropic", binary="claude-mock", profiles=[acct1, acct2])
            with mock.patch.object(frontier_mod.subprocess, "run", side_effect=_flagged_claude):
                with self.assertRaises(RuntimeError) as ctx:
                    pool.execute_turn("claude-fable-5-2", "sys", "obs", [], sandbox)
            self.assertIn("hard-stop safeguard", str(ctx.exception))
            self.assertEqual(len(called_dirs), 1)
            self.assertEqual(pool.failover_events, 0)


class TestDomainAgnosticGeneralization(unittest.TestCase):
    def test_aliased_env_rejects_memorized_names_and_solves_sft_voi_100_percent(self) -> None:
        from rl_foundry.adapters import to_openai_tools
        from rl_foundry.loader import load_product_module
        import random

        env_cls = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv
        gen_cls = load_product_module(REPO_ROOT, "budget-ops-env", "generator").BudgetOpsGenerator
        gen_helper = load_product_module(REPO_ROOT, "budget-ops-env", "generalization")

        base_env = env_cls()
        gen = gen_cls()
        try:
            tasks = gen.generate_batch("train", 8)
            rng = random.Random(42)
            wrapped = gen_helper.AliasedEnvWrapper(base_env, rng=rng, p_alias=1.0, p_natural_prompt=1.0)

            # Verify memorized canonical tool string is rejected when p_alias=1.0
            obs0 = wrapped.reset(tasks[0])
            self.assertNotIn("SEV-1 Incident", obs0)
            specs0 = wrapped.tool_specs()
            spec_names0 = {s["name"] for s in specs0}
            self.assertNotIn("read_runbook", spec_names0)
            bad_step = wrapped.step({"tool": "read_runbook", "args": {}})
            self.assertIn("unknown tool", bad_step.observation.lower())

            # Verify generalized SFT trajectories achieve 100% task_success across aliased episodes
            trajs = sft_mod.build_sft_trajectories(
                wrapped,
                tasks,
                to_openai_tools,
                include_think=True,
                system_prompt_builder=lambda schemas: gen_helper.build_diverse_system_prompt(
                    schemas, sft_mod._format_compact_tool_line, rng=rng
                ),
                thought_builder=gen_helper.build_generalized_thought,
            )
            self.assertEqual(len(trajs), 8)
            for tr in trajs:
                self.assertEqual(tr["breakdown"]["task_success"], 1.0)
                self.assertGreaterEqual(tr["reward"], 0.85)
        finally:
            base_env.close()

    def test_drgrpo_group_seed_consistency_and_generalist_replay_masking(self) -> None:
        from rl_foundry.adapters import to_openai_tools
        from rl_foundry.loader import load_product_module
        import random

        env_cls = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv
        gen_cls = load_product_module(REPO_ROOT, "budget-ops-env", "generator").BudgetOpsGenerator
        gen_helper = load_product_module(REPO_ROOT, "budget-ops-env", "generalization")

        base_env = env_cls()
        task = gen_cls().generate("train", 3)
        try:
            # All G=4 rollouts sharing group_seed MUST get identical system prompt, user obs, and tool aliases
            group_seed = 987654
            renders = []
            for _ in range(4):
                ep_rng = random.Random(group_seed)
                w = gen_helper.AliasedEnvWrapper(base_env, rng=ep_rng, p_alias=1.0, p_natural_prompt=1.0)
                obs = w.reset(task)
                schemas = to_openai_tools(w)
                sys_p = gen_helper.build_diverse_system_prompt(schemas, grpo_mod._format_compact_tool_line, rng=ep_rng)
                renders.append((sys_p, obs, tuple(s["function"]["name"] for s in schemas)))
            self.assertEqual(len(set(renders)), 1)

            # Generalist SFT replay rows: 50% pure natural-language (no <tool_call>), 50% non-SRE cross-domain VoI tools
            rows = gen_helper.build_generalist_sft_rows(6, seed=2026)
            self.assertEqual(len(rows), 6)
            nl_rows = [r for r in rows if r["difficulty"] == "generalist_nl"]
            xd_rows = [r for r in rows if r["difficulty"] == "generalist_cross_domain"]
            self.assertEqual(len(nl_rows), 3)
            self.assertEqual(len(xd_rows), 3)
            for r in nl_rows:
                self.assertNotIn("<tool_call>", r["messages"][-1]["content"])
                self.assertIn("<think>", r["messages"][-1]["content"])
            for r in xd_rows:
                self.assertIn("<tool_call>", r["messages"][2]["content"])

            tok = _MockQwen35ChatMLTokenizer()
            for r in rows:
                t_out = sft_mod.tokenize_trajectory_with_mask(tok, r["messages"], max_seq_length=4096, return_stats=True)
                active_n = sum(1 for x in t_out["labels"] if x != -100)
                self.assertGreater(active_n, 10)
                self.assertLess(active_n, len(t_out["input_ids"]))
        finally:
            base_env.close()

    def test_held_out_eval_aliases_disjoint_and_batched_continuation_trimming(self) -> None:
        from rl_foundry.loader import load_product_module

        gen_helper = load_product_module(REPO_ROOT, "budget-ops-env", "generalization")
        env_cls = load_product_module(REPO_ROOT, "budget-ops-env", "env").BudgetOpsEnv
        gen_cls = load_product_module(REPO_ROOT, "budget-ops-env", "generator").BudgetOpsGenerator

        train_aliases = {
            alias_name
            for fam in gen_helper.TOOL_ALIAS_FAMILIES.values()
            for alias_name, _ in fam.values()
        }
        canon_names = set(gen_helper.HELD_OUT_EVAL_ALIASES.keys())
        held_out_names = {alias_name for alias_name, _ in gen_helper.HELD_OUT_EVAL_ALIASES.values()}

        # Held-out evaluation tool names MUST have zero overlap with training aliases or canonical names
        self.assertEqual(len(held_out_names & train_aliases), 0)
        self.assertEqual(len(held_out_names & canon_names), 0)

        # HeldOutAliasEvalWrapper solves 100% via voi_expert_actions and rewrites runbook observations + keeps fix[...] enum
        from rl_foundry.adapters import to_openai_tools

        base_env = env_cls()
        try:
            task = gen_cls().generate("public_eval", 2)
            w = gen_helper.HeldOutAliasEvalWrapper(base_env, seed=7777)
            _ = w.reset(task)
            aliased_sys = grpo_mod.build_system_prompt(to_openai_tools(w))
            self.assertIn("scale_db_pool", aliased_sys)
            self.assertIn("reroute_traffic", aliased_sys)
            rb_step = w.step({"tool": "consult_rulebook_doc", "args": {}})
            self.assertNotIn("request_approval", rb_step.observation)
            self.assertNotIn("apply_fix(", rb_step.observation)
            self.assertNotIn("check_health", rb_step.observation)

            _ = w.reset(task)
            last = None
            for act in w.voi_expert_actions(task):
                last = w.step(act)
            self.assertEqual(last.breakdown.task_success, 1.0)
        finally:
            base_env.close()

        # Batched post-EOS right-padding trimmer retains up to first stop token and drops trailing pads
        tok = _MockQwen35ChatMLTokenizer()
        stops = grpo_mod.resolve_stop_token_ids(tok)
        self.assertGreaterEqual(len(stops), 1)
        im_end_id = stops[0]
        raw_batched = [11, 22, 33, im_end_id, 0, 0, 0, im_end_id, 0]
        trimmed = grpo_mod.trim_generated_continuation_ids(raw_batched, stops)
        self.assertEqual(trimmed, [11, 22, 33, im_end_id])
        # Unstopped max_new_tokens sequence stays intact
        unstopped = [11, 22, 33, 44]
        self.assertEqual(grpo_mod.trim_generated_continuation_ids(unstopped, stops), [11, 22, 33, 44])

    def test_frontier_eval_unseen_tools_nl_parity(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ckpt = Path(td) / "unseen_nl_ckpt.jsonl"
            out = Path(td) / "unseen_nl_out.json"
            rc = frontier_mod.main(
                [
                    "--model",
                    "claude-fable-5-2",
                    "--split",
                    "unseen_tools_nl",
                    "--count",
                    "4",
                    "--checkpoint",
                    str(ckpt),
                    "--output",
                    str(out),
                    "--mock",
                    "--mock-policy",
                    "oracle",
                ]
            )
            self.assertEqual(rc, 0)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["split"], "unseen_tools_nl")
            entry = payload["entries"][0]
            self.assertEqual(entry["split"], "unseen_tools_nl")
            self.assertEqual(entry["episodes"], 4)
            self.assertEqual(entry["task_success_rate"], 1.0)
            self.assertEqual(entry["strict_compliance_rate"], 1.0)
            self.assertEqual(entry["total_reward"], 1.0)


if __name__ == "__main__":
    unittest.main()
