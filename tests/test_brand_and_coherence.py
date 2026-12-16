"""Self-contained, side-effect-free unit tests for Lydius brand config, editorial lint, charts, comms, and verifiers adapter."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "tools" / "foundry.py"
sys.path.insert(0, str(REPO_ROOT / "packages"))

from rl_foundry.adapters import VerifiersEnvAdapter, build_verifiers_environment, parse_tool_actions
from rl_foundry.charts import (
    _compute_pareto_frontier,
    render_comparison_diff_svg,
    render_difficulty_svg,
    render_pareto_svg,
    render_product_charts,
    select_summary_entries,
)
from rl_foundry.comms import build_comms_pack
from rl_foundry.contracts import BaseRLEnv, BaseTaskGenerator, BudgetTracker, RewardBreakdown, StepResult, TaskSpec
from rl_foundry.hygiene import lint_editorial_voice, scan_editorial_voice, validate_brand_config


class _DummyGenerator(BaseTaskGenerator):
    def generate(self, split: str, index: int, base_seed=None) -> TaskSpec:
        return TaskSpec(
            task_id=f"dummy-{split}-{index}",
            split=split,
            seed=(base_seed or 100) + index,
            difficulty="easy" if index % 2 == 0 else "hard",
            prompt=f"Inspect item {index} and finish cleanly.",
            max_steps=4,
            budget_limit=5.0,
            metadata={"target": index},
        )


class _DummyEnv(BaseRLEnv):
    name = "dummy-env"

    def __init__(self) -> None:
        self._budget = BudgetTracker(max_steps=4, budget_limit=5.0)
        self._inspected = False
        self._target = 0

    def tool_specs(self):
        return [
            {
                "name": "inspect",
                "description": "Inspect item state",
                "cost": 0.5,
                "parameters": {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]},
            },
            {
                "name": "finish",
                "description": "Submit final result",
                "cost": 0.0,
                "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]},
            },
        ]

    def reset(self, task: TaskSpec) -> str:
        self._budget = BudgetTracker(max_steps=task.max_steps, budget_limit=task.budget_limit)
        self._inspected = False
        self._target = int(task.metadata["target"])
        return task.prompt

    def step(self, action):
        tool = action.get("tool")
        args = action.get("args", {})
        if tool == "inspect":
            self._budget.record("inspect", args, cost=0.5)
            if args.get("id") == self._target:
                self._inspected = True
                return StepResult(observation="ok", reward=0.0, terminated=False, truncated=self._budget.exhausted)
            return StepResult(observation="wrong id", reward=0.0, terminated=False, truncated=self._budget.exhausted)
        self._budget.record("finish", args, cost=0.0)
        succ = 1.0 if self._inspected else 0.0
        eff = self._budget.efficiency_score(optimal_steps=2, optimal_cost=0.5) if succ else 0.0
        total = round(0.7 * succ + 0.3 * eff, 4)
        bd = RewardBreakdown(task_success=succ, policy_compliance=1.0, efficiency_score=eff, total_reward=total)
        return StepResult(observation="done", reward=total, terminated=True, truncated=False, breakdown=bd)

    def oracle_actions(self, task: TaskSpec):
        return [
            {"tool": "inspect", "args": {"id": task.metadata["target"]}},
            {"tool": "finish", "args": {"summary": "verified"}},
        ]

    def get_budget(self) -> BudgetTracker:
        return self._budget


def _make_fixture_repo(root: Path, summary: str = "Deterministic test gym.", entries=None) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / ".foundry-root").write_text("", encoding="utf-8")
    (root / "config").mkdir(parents=True, exist_ok=True)
    brand = json.loads((REPO_ROOT / "config" / "brand.json").read_text(encoding="utf-8"))
    (root / "config" / "brand.json").write_text(json.dumps(brand, indent=2), encoding="utf-8")
    (root / "config" / "storage.json").write_text(
        (REPO_ROOT / "config" / "storage.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    pdir = root / "products" / "demo-env"
    (pdir / "evals").mkdir(parents=True, exist_ok=True)
    manifest = {
        "slug": "demo-env",
        "name": "Demo Env",
        "kind": "environment",
        "version": "1.0.0",
        "status": "alpha",
        "summary": summary,
        "tags": ["environment", "lydius"],
        "license_code": "Apache-2.0",
        "license_data": "CC-BY-4.0",
        "verifier_type": "deterministic_state",
        "provenance": {"clean_room_attested": True},
        "links": {"github": "https://github.com/lydius-test/demo-env"},
    }
    (pdir / "product.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    if entries is None:
        entries = [
            {
                "model_id": "base-9b",
                "label": "Base 9B",
                "episodes": 40,
                "task_success_rate": 0.30,
                "policy_compliance": 0.65,
                "efficiency_score": 0.40,
                "total_reward": 0.42,
                "avg_steps": 11.0,
                "avg_cost": 8.4,
            },
            {
                "model_id": "lydius-rlvr-9b",
                "label": "Lydius RLVR 9B",
                "episodes": 40,
                "task_success_rate": 0.85,
                "policy_compliance": 0.95,
                "efficiency_score": 0.88,
                "total_reward": 0.90,
                "avg_steps": 6.2,
                "avg_cost": 3.1,
                "by_difficulty": {
                    "easy": {"task_success_rate": 0.95, "total_reward": 0.94},
                    "hard": {"task_success_rate": 0.75, "total_reward": 0.82},
                },
            },
        ]
    eval_doc = {
        "schema_version": 2,
        "product_slug": "demo-env",
        "split": "public_eval",
        "episodes": 40,
        "entries": entries,
    }
    (pdir / "evals" / "baseline_eval.json").write_text(json.dumps(eval_doc, indent=2), encoding="utf-8")


class TestLydiusBrandAndCoherence(unittest.TestCase):
    def test_brand_config_validation_and_edge_cases(self) -> None:
        errs, warns = validate_brand_config(REPO_ROOT, strict_placeholders=False)
        self.assertEqual(errs, [], f"Unexpected brand.json errors: {errs}")
        # Consolidated single warning for placeholders (not 10 noisy warnings)
        self.assertLessEqual(len(warns), 1)

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "config").mkdir()
            # Non-dict JSON root must return clean error, never AttributeError
            (tmp / "config" / "brand.json").write_text('["not-an-object"]', encoding="utf-8")
            bad_errs, _ = validate_brand_config(tmp, strict_placeholders=False)
            self.assertTrue(any("JSON object" in e for e in bad_errs))

            # Drift between accent_color and visual_signature.gold + empty website_url in strict mode
            brand = json.loads((REPO_ROOT / "config" / "brand.json").read_text(encoding="utf-8"))
            brand["accent_color"] = "#123456"
            brand["website_url"] = "   "
            brand["contact_email"] = "not-an-email"
            (tmp / "config" / "brand.json").write_text(json.dumps(brand), encoding="utf-8")
            drift_errs, _ = validate_brand_config(tmp, strict_placeholders=True)
            self.assertTrue(any("accent_color must match visual_signature.gold" in e for e in drift_errs))
            self.assertTrue(any("website_url" in e for e in drift_errs))
            self.assertTrue(any("valid email" in e for e in drift_errs))

    def test_editorial_voice_lint_catches_ai_tells_and_exempts_symbols(self) -> None:
        bad = "We are thrilled to announce a revolutionary beacon to elevate and delve into AI! 🚀"
        hits = lint_editorial_voice(bad, "comms/queue/sample/x_thread.md")
        self.assertTrue(any("hype_opener" in h for h in hits))
        self.assertTrue(any("buzzword_revolutionary" in h for h in hits))
        self.assertTrue(any("buzzword_beacon" in h for h in hits))
        self.assertTrue(any("buzzword_elevate" in h for h in hits))
        self.assertTrue(any("buzzword_delve" in h for h in hits))
        self.assertTrue(any("emoji_in_technical_copy" in h for h in hits))

        self.assertEqual(lint_editorial_voice(bad, ".agents/rules/editorial-voice.md"), [])
        # Common AI-tell dingbat emojis MUST be caught
        for sym in ("\u2705", "\u2728", "\u274c", "\u27a1\ufe0f", "\u2b50"):
            self.assertTrue(
                any("emoji_in_technical_copy" in h for h in lint_editorial_voice(f"Item {sym}", "README.md")),
                f"Expected emoji lint hit for {sym!r}",
            )
        # Plain technical checkmarks and SRE phrase 'elevated error rate' must NOT false-positive
        self.assertEqual(lint_editorial_voice("Audit status: ✓ deterministic, ✗ unverified.", "README.md"), [])
        self.assertEqual(lint_editorial_voice("Detected elevated error rate on checkout-api.", "README.md"), [])
        # Em dashes and artificial contrast formulas MUST be caught; en dash numeric ranges must NOT
        self.assertTrue(any("em_dash" in h for h in lint_editorial_voice("Lydius \u2014 RL environments", "site/index.html")))
        self.assertTrue(any("contrast_not_just" in h for h in lint_editorial_voice("It's not just a benchmark, it's a standard.", "README.md")))
        self.assertTrue(any("buzzword_leverage" in h for h in lint_editorial_voice("We leverage SQLite.", "README.md")))
        self.assertEqual(lint_editorial_voice("Open checkpoints from 4B\u20139B.", "README.md"), [])
        self.assertEqual(scan_editorial_voice(REPO_ROOT), [])

    def test_adapters_parsing_edge_cases_and_verifiers_adapter(self) -> None:
        # Malformed preceding <tool_call> must NOT swallow subsequent valid calls; args=null must coerce to {}
        tricky = (
            "<tool_call>{broken json</tool_call> some text "
            '<tool_call>{"tool": "inspect", "args": null}</tool_call>'
            '<tool_call>{"tool": "finish", "args": {"summary": "ok"}}</tool_call>'
        )
        actions = parse_tool_actions(tricky)
        self.assertEqual(len(actions), 2)
        self.assertEqual(actions[0], {"tool": "inspect", "args": {}})
        self.assertEqual(actions[1]["tool"], "finish")

        adapter = build_verifiers_environment(
            env_id="lydius/dummy-env",
            env_factory=_DummyEnv,
            generator=_DummyGenerator(),
            split="public_eval",
            count=3,
            base_seed=42,
        )
        self.assertIsInstance(adapter, VerifiersEnvAdapter)
        good = (
            '<tool_call>{"tool": "inspect", "args": {"id": 0}}</tool_call>'
            '<tool_call>{"tool": "finish", "args": {"summary": "done"}}</tool_call>'
        )
        batch = adapter.score_batch([good, "no tools"], ["dummy-public_eval-0", "dummy-public_eval-1"])
        self.assertAlmostEqual(batch["total_reward"][0], 1.0)
        self.assertAlmostEqual(batch["total_reward"][1], 0.0)

        # Length mismatch raises ValueError (strict=True)
        with self.assertRaises(ValueError):
            adapter.score_batch([good], ["dummy-public_eval-0", "dummy-public_eval-1"])

        # Duplicate task_id rejected
        dup_task = _DummyGenerator().generate("public_eval", 0)
        with self.assertRaises(ValueError):
            VerifiersEnvAdapter("lydius/dup", _DummyEnv, [dup_task, dup_task])

    def test_svg_charts_sorting_unclamped_values_and_empty_states(self) -> None:
        palette = json.loads((REPO_ROOT / "config" / "brand.json").read_text(encoding="utf-8"))["visual_signature"]
        # Deliberately pass worse model FIRST and negative/over-1.0 reward to verify sorting & non-clamping
        rows = [
            {
                "model_id": "base-negative",
                "label": "Base Negative",
                "split": "public_eval",
                "episodes": 20,
                "task_success_rate": 0.10,
                "policy_compliance": 0.20,
                "efficiency_score": 0.10,
                "total_reward": -0.25,
                "avg_steps": 15.0,
                "avg_cost": 12.0,
            },
            {
                "model_id": "lydius-winner",
                "label": "Lydius Winner",
                "split": "public_eval",
                "episodes": 20,
                "task_success_rate": 0.90,
                "policy_compliance": 0.98,
                "efficiency_score": 0.92,
                "total_reward": 1.15,
                "avg_steps": 5.0,
                "avg_cost": 2.0,
                "by_difficulty": {"easy": {"task_success_rate": 0.95, "total_reward": 0.96}},
            },
        ]
        pareto_svg = render_pareto_svg(rows, "demo-env", "public_eval", palette)
        ET.fromstring(pareto_svg)
        # Winner must appear BEFORE base-negative in the Ranked by Reward section
        self.assertLess(pareto_svg.find("lydius-winner"), pareto_svg.find("base-negative"))

        # Comparison SVG must display true unclamped -0.250 and 1.150 (not 0.000 / 1.000)
        diff_svg = render_comparison_diff_svg(rows, "demo-env", "public_eval", palette)
        ET.fromstring(diff_svg)
        self.assertIn("-0.250", diff_svg)
        self.assertIn("1.150", diff_svg)

        # Single-entry comparison must NOT invent Reference: None or fake delta
        single_svg = render_comparison_diff_svg([rows[1]], "demo-env", "public_eval", palette)
        ET.fromstring(single_svg)
        self.assertNotIn("Reference: None", single_svg)

        # Missing split must render empty state cleanly (never mislabel public_eval as ood_transfer)
        empty_svg = render_pareto_svg(rows, "demo-env", "ood_transfer", palette)
        ET.fromstring(empty_svg)
        self.assertIn("No evaluation rows found for split=ood_transfer", empty_svg)
        self.assertIn("LYDIUS", empty_svg)

        # Strict Pareto frontier drops x-dominated tie
        frontier = _compute_pareto_frontier([(0.9, 1.0, {}), (0.5, 1.0, {}), (0.9, 1.0, {})])
        self.assertEqual(frontier, [(0.9, 1.0)])

        # Difficulty chart includes legend
        tier_svg = render_difficulty_svg(rows, "demo-env", "public_eval", palette)
        self.assertIsNotNone(tier_svg)
        ET.fromstring(tier_svg)
        self.assertIn("Task Success Rate", tier_svg)
        self.assertIn("Total Reward", tier_svg)

        # Base model selection must prefer qwen3.5-9b-base over baseline-* and keep oracle separate as ceiling
        mixed = [
            {"model_id": "oracle-upper-bound", "total_reward": 1.0},
            {"model_id": "lydius-rlvr-9b", "total_reward": 0.90},
            {"model_id": "baseline-verbose-scanner", "total_reward": 0.33},
            {"model_id": "qwen3.5-9b-base", "total_reward": 0.25},
        ]
        ref, best, oracle = select_summary_entries(mixed)
        self.assertEqual(best["model_id"], "lydius-rlvr-9b")
        self.assertEqual(ref["model_id"], "qwen3.5-9b-base")
        self.assertEqual(oracle["model_id"], "oracle-upper-bound")

    def test_comms_pack_isolated_fixture_atomic_lint_and_cli_drift(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_fixture_repo(root)

            # Happy path on isolated fixture repo (zero dependency on live products/)
            comms_dir = root / "comms" / "queue" / "2026-12-07-demo-env"
            res = build_comms_pack(root, "demo-env", out_dir=comms_dir, date_tag="2026-12-07")
            self.assertTrue(res["lint_passed"])
            # Enforce X (<=280) and HN title (<=80) platform caps
            self.assertTrue(all(n <= 280 for n in res["x_post_lengths"]), f"X post exceeded 280 chars: {res['x_post_lengths']}")
            self.assertLessEqual(res["hn_title_length"], 80)
            for fname in ("x_thread.md", "reddit_post.md", "hn_post.md", "linkedin_post.md", "faq_cheat_sheet.md"):
                fpath = comms_dir / fname
                self.assertTrue(fpath.is_file())
                self.assertEqual(lint_editorial_voice(fpath.read_text(encoding="utf-8"), fname), [])
            self.assertTrue((comms_dir / "charts" / "pareto.svg").is_file())

            # Heuristics + oracle only: must never label oracle-upper-bound as a top evaluated model
            oracle_only_root = root / "oracle_repo"
            _make_fixture_repo(
                oracle_only_root,
                entries=[
                    {
                        "model_id": "baseline-verbose-scanner",
                        "episodes": 40,
                        "task_success_rate": 0.50,
                        "policy_compliance": 0.20,
                        "efficiency_score": 0.15,
                        "total_reward": 0.30,
                        "avg_steps": 12.0,
                        "avg_cost": 7.0,
                    },
                    {
                        "model_id": "oracle-upper-bound",
                        "episodes": 40,
                        "task_success_rate": 1.0,
                        "policy_compliance": 1.0,
                        "efficiency_score": 1.0,
                        "total_reward": 1.0,
                        "avg_steps": 6.0,
                        "avg_cost": 3.0,
                    },
                ],
            )
            o_out = oracle_only_root / "comms" / "queue" / "2026-12-07-demo-env"
            build_comms_pack(oracle_only_root, "demo-env", out_dir=o_out, date_tag="2026-12-07")
            x_txt = (o_out / "x_thread.md").read_text(encoding="utf-8")
            self.assertNotIn("Top verified `oracle-upper-bound`", x_txt)
            self.assertIn("Oracle ceiling", x_txt)

            # Requesting missing split must fail cleanly
            with self.assertRaises(ValueError):
                build_comms_pack(root, "demo-env", out_dir=root / "bad_split", split="ood_transfer")

            # Path traversal in date_tag must fail cleanly
            with self.assertRaises(ValueError):
                build_comms_pack(root, "demo-env", date_tag="../escape")

            # Atomic rollback on lint failure: ZERO files written if summary contains banned AI tell
            bad_root = root / "bad_repo"
            _make_fixture_repo(bad_root, summary="A revolutionary game-changer environment.")
            bad_out = bad_root / "comms" / "queue" / "should-not-exist"
            with self.assertRaises(ValueError):
                build_comms_pack(bad_root, "demo-env", out_dir=bad_out, date_tag="2026-12-07")
            self.assertFalse(bad_out.exists(), "Failed comms pack must not write partial files to disk")

            # render-charts must NEVER delete unrelated SVGs in target directory
            shared_dir = root / "shared_svgs"
            shared_dir.mkdir()
            custom_svg = shared_dir / "favicon.svg"
            custom_svg.write_text("<svg/>", encoding="utf-8")
            render_product_charts(root, "demo-env", shared_dir, split="public_eval", check_only=False)
            self.assertTrue(custom_svg.is_file(), "render_product_charts deleted an unrelated SVG!")

            # CLI build-site + --check + managed stale SVG pruning against isolated RL_FOUNDRY_ROOT
            env = dict(os.environ, RL_FOUNDRY_ROOT=str(root))
            subprocess.run([sys.executable, str(CLI), "build-site"], cwd=str(root), env=env, check=True, capture_output=True)
            subprocess.run([sys.executable, str(CLI), "build-site", "--check"], cwd=str(root), env=env, check=True, capture_output=True)
            # Remove by_difficulty from eval so difficulty.svg becomes a stale managed chart
            eval_file = root / "products" / "demo-env" / "evals" / "baseline_eval.json"
            ed = json.loads(eval_file.read_text(encoding="utf-8"))
            for row in ed["entries"]:
                row.pop("by_difficulty", None)
            eval_file.write_text(json.dumps(ed, indent=2), encoding="utf-8")
            p_drift = subprocess.run([sys.executable, str(CLI), "build-site", "--check"], cwd=str(root), env=env, capture_output=True, text=True)
            self.assertNotEqual(p_drift.returncode, 0)
            # Rebuilding prunes stale managed difficulty.svg and passes --check again
            subprocess.run([sys.executable, str(CLI), "build-site"], cwd=str(root), env=env, check=True, capture_output=True)
            self.assertFalse((root / "site" / "data" / "charts" / "demo-env" / "difficulty.svg").exists())
            subprocess.run([sys.executable, str(CLI), "build-site", "--check"], cwd=str(root), env=env, check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
