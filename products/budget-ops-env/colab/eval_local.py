"""Multi-split deterministic evaluation & non-degradation runner for BudgetOps-RL v1.0.0 on Colab.

Evaluates a base model or LoRA-adapted checkpoint (`MODEL_ID`, optional `ADAPTER_REPO`) on:
- `public_eval` (120 episodes default)
- `ood_transfer` (80 episodes default; gracefully skipped if generator predates OOD split)
- `private_holdout` (100 episodes default; automatically enabled ONLY when `FOUNDRY_HOLDOUT_SEED` is set)

Output JSON is 100% compatible with `site/data/leaderboard.json` (`foundry build-site`) and includes
`avg_output_tokens`, `strict_compliance_rate`, `by_difficulty`, `base_revision`, and `ood_gap`.
Supports `--non-degradation` for lightweight deterministic slices of IFEval, GSM8K, and BFCL on Colab,
and `DRY_RUN=1` / `--dry-run` for zero-torch offline verification.
"""

from __future__ import annotations

import argparse
import gc
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_MODEL_ID = "Qwen/Qwen3.5-9B"
DEFAULT_MAX_SEQ_LENGTH = 16384
DEFAULT_MAX_NEW_TOKENS = 1536
DEFAULT_EVAL_BATCH_SIZE = 8

IMPLEMENTED_IFEVAL_CONSTRAINTS = frozenset(
    {
        "keywords:existence",
        "keywords:forbidden_words",
        "detectable_format:json_format",
        "change_case:english_lowercase",
        "change_case:english_capital",
        "punctuation:no_comma",
    }
)


def _apply_chat(tokenizer: Any, messages: Sequence[Dict[str, str]], add_generation_prompt: bool = True) -> str:
    """Apply chat template with native `enable_thinking=True` (fallback if unsupported)."""
    try:
        return tokenizer.apply_chat_template(
            list(messages),
            tokenize=False,
            add_generation_prompt=add_generation_prompt,
            enable_thinking=True,
        )
    except TypeError:
        return tokenizer.apply_chat_template(
            list(messages),
            tokenize=False,
            add_generation_prompt=add_generation_prompt,
        )


def evaluate_ifeval_constraints(
    reply: str,
    instruction_id_list: Sequence[str],
    kwargs_list: Sequence[Any],
) -> Dict[str, Any]:
    """Deterministically evaluate ONLY implemented IFEval constraints; never auto-pass unknown IDs."""
    verified_count = 0
    passed_count = 0
    skipped_unverified_count = 0

    for inst_id, kw in zip(instruction_id_list, kwargs_list):
        if inst_id not in IMPLEMENTED_IFEVAL_CONSTRAINTS:
            skipped_unverified_count += 1
            continue
        kw_dict = kw if isinstance(kw, dict) else {}
        verified_count += 1
        passed = False
        if not reply:
            passed = False
        elif inst_id == "keywords:existence":
            kws = kw_dict.get("keywords") or []
            passed = all(str(k).lower() in reply.lower() for k in kws)
        elif inst_id == "keywords:forbidden_words":
            kws = kw_dict.get("forbidden_words") or []
            passed = all(str(k).lower() not in reply.lower() for k in kws)
        elif inst_id == "detectable_format:json_format":
            try:
                start = reply.find("{")
                end = reply.rfind("}")
                if start != -1 and end > start:
                    json.loads(reply[start : end + 1])
                    passed = True
            except Exception:
                passed = False
        elif inst_id == "change_case:english_lowercase":
            passed = reply == reply.lower()
        elif inst_id == "change_case:english_capital":
            passed = reply == reply.upper()
        elif inst_id == "punctuation:no_comma":
            passed = "," not in reply

        if passed:
            passed_count += 1

    fully_verified_prompt = verified_count > 0 and skipped_unverified_count == 0
    return {
        "verified_count": verified_count,
        "passed_count": passed_count,
        "skipped_unverified_count": skipped_unverified_count,
        "all_verified_passed": verified_count > 0 and passed_count == verified_count,
        "fully_verified_prompt": fully_verified_prompt,
    }


def _load_sibling_module(repo_root: Path, filename: str, mod_name: str) -> Any:
    candidates = [repo_root / "products" / "budget-ops-env" / "colab" / filename]
    if "__file__" in globals():
        candidates.insert(0, Path(__file__).resolve().parent / filename)
    for p in candidates:
        if p.is_file():
            spec = importlib.util.spec_from_file_location(mod_name, p)
            if spec is not None and spec.loader is not None:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
    raise FileNotFoundError(f"Could not locate sibling Colab module: {filename}")


def bootstrap_repo() -> Path:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-budget-ops-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_bundle"))
    if bundle_zip.is_file():
        if bundle_dir.exists():
            shutil.rmtree(bundle_dir)
        bundle_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(bundle_zip) as zf:
            zf.extractall(bundle_dir)
        pkg_path = str(bundle_dir / "packages")
        if pkg_path not in sys.path:
            sys.path.insert(0, pkg_path)
        return bundle_dir

    here = Path(__file__).resolve() if "__file__" in globals() else Path.cwd().resolve()
    for parent in here.parents:
        if (parent / ".foundry-root").is_file():
            pkg_path = str(parent / "packages")
            if pkg_path not in sys.path:
                sys.path.insert(0, pkg_path)
            return parent
    raise FileNotFoundError(f"Missing {bundle_zip} and no local .foundry-root found.")


def aggregate_split_results(
    model_id: str,
    label: str,
    split: str,
    runs: Sequence[Dict[str, Any]],
    base_revision: str = "main",
    adapter_repo: Optional[str] = None,
) -> Dict[str, Any]:
    """Aggregate per-episode runs into `site/data/leaderboard.json`-compatible schema v3."""
    n = max(1, len(runs))
    by_diff: Dict[str, List[Dict[str, Any]]] = {}
    for r in runs:
        by_diff.setdefault(str(r.get("difficulty", "unknown")), []).append(r)

    diff_summary: Dict[str, Dict[str, Any]] = {}
    for diff, items in sorted(by_diff.items()):
        m = max(1, len(items))
        diff_summary[diff] = {
            "episodes": len(items),
            "task_success_rate": round(sum(float(x["breakdown"]["task_success"]) for x in items) / m, 4),
            "policy_compliance": round(sum(float(x["breakdown"]["policy_compliance"]) for x in items) / m, 4),
            "efficiency_score": round(sum(float(x["breakdown"]["efficiency_score"]) for x in items) / m, 4),
            "total_reward": round(sum(float(x["breakdown"]["total_reward"]) for x in items) / m, 4),
            "avg_cost": round(sum(float(x["budget"]["cost_used"]) for x in items) / m, 2),
            "avg_output_tokens": round(sum(int(x.get("output_tokens", 0)) for x in items) / m, 1),
        }

    row: Dict[str, Any] = {
        "model_id": model_id,
        "label": label,
        "product_slug": "budget-ops-env",
        "split": split,
        "episodes": len(runs),
        "base_revision": base_revision,
        "task_success_rate": round(sum(float(r["breakdown"]["task_success"]) for r in runs) / n, 4),
        "strict_compliance_rate": round(
            sum(1.0 for r in runs if float(r["breakdown"]["policy_compliance"]) >= 1.0 - 1e-9) / n, 4
        ),
        "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in runs) / n, 4),
        "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in runs) / n, 4),
        "total_reward": round(sum(float(r["breakdown"]["total_reward"]) for r in runs) / n, 4),
        "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in runs) / n, 2),
        "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in runs) / n, 2),
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in runs) / n, 1),
        "by_difficulty": diff_summary,
    }
    if adapter_repo:
        row["adapter_repo"] = adapter_repo
    return row


def _safe_generate_split(gen: Any, split: str, count: int) -> Tuple[Optional[List[Any]], Optional[str]]:
    try:
        return gen.generate_batch(split, count), None
    except (KeyError, ValueError, RuntimeError) as exc:
        return None, str(exc)


def _extract_last_number(text: str) -> Optional[str]:
    nums = re.findall(r"-?\d+(?:,\d{3})*(?:\.\d+)?", text.replace("$", ""))
    if not nums:
        return None
    return nums[-1].replace(",", "").rstrip(".")


def _try_run_lm_eval_ifeval(
    model_id: str,
    adapter_repo: str,
    sample_count: int,
    init_adapter_repo: str = "",
) -> Optional[Dict[str, Any]]:
    """Run official `lm_eval` CLI for IFEval when installed on Colab; return None if unavailable.

    When a Stage-1 SFT `init_adapter_repo` is composed beneath a Stage-2 `adapter_repo`,
    skips single-peft CLI shortcut so evaluation always runs against the exact composed in-memory model.
    """
    if init_adapter_repo and adapter_repo:
        return None
    lm_eval_bin = shutil.which("lm_eval")
    if not lm_eval_bin:
        return None
    model_args = f"pretrained={model_id}"
    if adapter_repo:
        model_args += f",peft={adapter_repo}"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "lm_eval_out"
            cmd = [
                lm_eval_bin,
                "--model",
                "hf",
                "--model_args",
                model_args,
                "--tasks",
                "ifeval",
                "--limit",
                str(sample_count),
                "--apply_chat_template",
                "--gen_kwargs",
                "do_sample=False",
                "--chat_template_args",
                json.dumps({"enable_thinking": True}),
                "--output_path",
                str(out_dir),
            ]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            json_files = list(out_dir.rglob("*.json"))
            if not json_files:
                return None
            raw = json.loads(json_files[0].read_text(encoding="utf-8"))
            ifeval_res = (raw.get("results") or {}).get("ifeval") or {}
            return {
                "suite_kind": "lm_eval_official",
                "samples": sample_count,
                "metrics": ifeval_res,
                "status": "ok",
            }
    except Exception:
        return None


def _run_non_degradation_gpu(
    model: Any,
    tokenizer: Any,
    sample_count: int = 50,
    model_id: str = "",
    adapter_repo: str = "",
    init_adapter_repo: str = "",
    grpo_helper: Any = None,
    eval_batch_size: int = 4,
) -> Dict[str, Any]:
    """Run lightweight deterministic non-degradation probes (GSM8K, IFEval, BFCL) on Colab."""
    import gc
    import torch
    from datasets import load_dataset

    results: Dict[str, Any] = {"sample_count_per_suite": sample_count, "suites": {}}
    pad_id = int(tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id)

    if grpo_helper is None and "__file__" in globals() and (Path(__file__).resolve().parent / "train_grpo.py").is_file():
        grpo_helper = _load_sibling_module(Path(__file__).resolve().parents[3], "train_grpo.py", "budgetops_grpo_stop_helper")
    stop_ids = grpo_helper.resolve_stop_token_ids(tokenizer) if grpo_helper is not None else []
    default_nd_bs = max(1, min(8, int(eval_batch_size)))

    def _run_single_nd_chunk(chunk: List[str], max_new_tokens: int) -> List[str]:
        if not chunk:
            return []
        caught_oom = False
        try:
            safe_prompts = []
            for p in chunk:
                p_ids = list(tokenizer.encode(p, add_special_tokens=False))
                if len(p_ids) > 3072:
                    p = tokenizer.decode(p_ids[:3072], skip_special_tokens=True)
                safe_prompts.append(p)
            texts = [_apply_chat(tokenizer, [{"role": "user", "content": p}], add_generation_prompt=True) for p in safe_prompts]
            enc_list = [list(tokenizer.encode(t, add_special_tokens=False)) for t in texts]
            max_p = max(len(x) for x in enc_list)
            b_ids = [[pad_id] * (max_p - len(x)) + x for x in enc_list]
            b_attn = [[0] * (max_p - len(x)) + [1] * len(x) for x in enc_list]
            in_t = torch.tensor(b_ids, dtype=torch.long, device=model.device)
            am_t = torch.tensor(b_attn, dtype=torch.long, device=model.device)
            gen_kw: Dict[str, Any] = {
                "input_ids": in_t,
                "attention_mask": am_t,
                "max_new_tokens": max_new_tokens,
                "do_sample": False,
                "use_cache": True,
                "pad_token_id": pad_id,
            }
            if stop_ids:
                gen_kw["eos_token_id"] = stop_ids if len(stop_ids) > 1 else stop_ids[0]
            with torch.no_grad():
                out = model.generate(**gen_kw)
            raw_rows = [out[r_i][max_p:].tolist() for r_i in range(len(chunk))]
            del in_t, am_t, gen_kw, out
            decoded_chunk: List[str] = []
            for p_txt, raw_new in zip(texts, raw_rows):
                trimmed = grpo_helper.trim_generated_continuation_ids(raw_new, stop_ids) if grpo_helper is not None else raw_new
                decoded = tokenizer.decode(trimmed, skip_special_tokens=True).strip()
                if p_txt.rstrip().endswith("<think>") and not decoded.lstrip().startswith("<think>"):
                    decoded = f"<think>\n{decoded}"
                if "</think>" in decoded:
                    decoded = decoded.split("</think>", 1)[1].strip()
                elif "<think>" in decoded:
                    decoded = ""
                decoded_chunk.append(decoded)
            return decoded_chunk
        except RuntimeError as exc:
            is_oom = "out of memory" in str(exc).lower() or isinstance(exc, getattr(torch.cuda, "OutOfMemoryError", RuntimeError))
            exc.__traceback__ = None
            if not is_oom or len(chunk) <= 1:
                raise
            caught_oom = True

        if caught_oom:
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            mid = len(chunk) // 2
            return _run_single_nd_chunk(chunk[:mid], max_new_tokens) + _run_single_nd_chunk(chunk[mid:], max_new_tokens)
        return []

    def _greedy_reply_batch(prompts: Sequence[str], max_new_tokens: int = 1536, batch_size: int = default_nd_bs) -> List[str]:
        if not prompts:
            return []
        outputs_decoded: List[str] = []
        step_bs = max(1, int(batch_size))
        for start in range(0, len(prompts), step_bs):
            chunk = list(prompts[start : start + step_bs])
            outputs_decoded.extend(_run_single_nd_chunk(chunk, max_new_tokens))
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        return outputs_decoded

    # 1. GSM8K deterministic slice (batched, 1536 max_new_tokens for native <think>)
    try:
        ds = load_dataset("openai/gsm8k", "main", split=f"test[:{sample_count}]")
        gsm_prompts = [f"{row['question']}\nEnd your answer with `#### <number>`." for row in ds]
        gsm_replies = _greedy_reply_batch(gsm_prompts, max_new_tokens=1536)
        correct = 0
        for row, pred_txt in zip(ds, gsm_replies):
            gold = _extract_last_number(row["answer"].split("####")[-1])
            pred = _extract_last_number(pred_txt.split("####")[-1] if "####" in pred_txt else pred_txt)
            if gold is not None and pred == gold:
                correct += 1
        results["suites"]["gsm8k"] = {
            "suite_kind": "smoke_proxy",
            "samples": len(ds),
            "accuracy": round(correct / max(1, len(ds)), 4),
            "status": "ok",
        }
    except Exception as exc:
        results["suites"]["gsm8k"] = {"suite_kind": "smoke_proxy", "status": "skipped", "error": str(exc)}

    # 2. IFEval: prefer official `lm_eval` CLI when available, otherwise verified-constraints-only proxy
    official_ifeval = (
        _try_run_lm_eval_ifeval(model_id, adapter_repo, sample_count, init_adapter_repo=init_adapter_repo)
        if model_id
        else None
    )
    if official_ifeval is not None:
        results["suites"]["ifeval"] = official_ifeval
    else:
        try:
            ds = load_dataset("google/IFEval", split=f"train[:{sample_count}]")
            verified_prompts = 0
            passed_verified_prompts = 0
            skipped_prompts = 0
            verified_constraints_total = 0
            verified_constraints_passed = 0
            skipped_unverified_constraints = 0

            eval_rows = []
            for row in ds:
                inst_ids = row.get("instruction_id_list", []) or []
                if not any(iid in IMPLEMENTED_IFEVAL_CONSTRAINTS for iid in inst_ids):
                    skipped_prompts += 1
                    skipped_unverified_constraints += len(inst_ids)
                else:
                    eval_rows.append(row)

            if_replies = _greedy_reply_batch([r["prompt"] for r in eval_rows], max_new_tokens=1536)
            for row, reply in zip(eval_rows, if_replies):
                inst_ids = row.get("instruction_id_list", []) or []
                kw_list = row.get("kwargs", []) or []
                ev = evaluate_ifeval_constraints(reply, inst_ids, kw_list)
                verified_constraints_total += ev["verified_count"]
                verified_constraints_passed += ev["passed_count"]
                skipped_unverified_constraints += ev["skipped_unverified_count"]
                if ev["fully_verified_prompt"]:
                    verified_prompts += 1
                    if ev["all_verified_passed"]:
                        passed_verified_prompts += 1
                else:
                    skipped_prompts += 1

            results["suites"]["ifeval"] = {
                "suite_kind": "smoke_proxy",
                "verified_constraints_only": True,
                "samples_scanned": len(ds),
                "verified_prompts": verified_prompts,
                "skipped_prompts": skipped_prompts,
                "verified_constraints_total": verified_constraints_total,
                "verified_constraints_passed": verified_constraints_passed,
                "skipped_unverified_constraints": skipped_unverified_constraints,
                "constraint_pass_rate": (
                    round(verified_constraints_passed / verified_constraints_total, 4)
                    if verified_constraints_total > 0
                    else None
                ),
                "prompt_strict_verified_rate": (
                    round(passed_verified_prompts / verified_prompts, 4) if verified_prompts > 0 else None
                ),
                "status": "ok",
            }
        except Exception as exc:
            results["suites"]["ifeval"] = {
                "suite_kind": "smoke_proxy",
                "verified_constraints_only": True,
                "status": "skipped",
                "error": str(exc),
            }

    # 3. BFCL-style general JSON tool-calling probe (deterministic self-contained slice)
    bfcl_probes = [
        {
            "prompt": (
                "You have tool `get_weather(city: str, unit: str)`. "
                "Respond ONLY with JSON `{\"name\": ..., \"arguments\": {...}}` for the weather in Milan in celsius."
            ),
            "expected_name": "get_weather",
            "required_keys": ["city"],
        },
        {
            "prompt": (
                "You have tool `create_ticket(title: str, priority: str)`. "
                "Respond ONLY with JSON `{\"name\": ..., \"arguments\": {...}}` to open a high priority ticket titled 'DB failover'."
            ),
            "expected_name": "create_ticket",
            "required_keys": ["title", "priority"],
        },
        {
            "prompt": (
                "You have tool `query_invoice(customer_id: str, year: int)`. "
                "Respond ONLY with JSON `{\"name\": ..., \"arguments\": {...}}` for customer 'ACME-42' in 2026."
            ),
            "expected_name": "query_invoice",
            "required_keys": ["customer_id", "year"],
        },
        {
            "prompt": (
                "You have tool `schedule_meeting(attendees: list[str], duration_min: int)`. "
                "Respond ONLY with JSON `{\"name\": ..., \"arguments\": {...}}` for alice@example.com for 30 minutes."
            ),
            "expected_name": "schedule_meeting",
            "required_keys": ["attendees", "duration_min"],
        },
    ]
    bfcl_ok = 0
    bfcl_replies = _greedy_reply_batch([p["prompt"] for p in bfcl_probes], max_new_tokens=1024)
    for probe, reply in zip(bfcl_probes, bfcl_replies):
        try:
            s = reply.find("{")
            e = reply.rfind("}")
            parsed = json.loads(reply[s : e + 1])
            fn_name = parsed.get("name") or parsed.get("tool")
            fn_args = parsed.get("arguments") or parsed.get("args") or {}
            if fn_name == probe["expected_name"] and all(k in fn_args for k in probe["required_keys"]):
                bfcl_ok += 1
        except Exception:
            pass
    results["suites"]["bfcl_smoke"] = {
        "suite_kind": "smoke_proxy",
        "samples": len(bfcl_probes),
        "accuracy": round(bfcl_ok / len(bfcl_probes), 4),
        "status": "ok",
    }
    return results


def _run_oracle_split(env: Any, tasks: Sequence[Any], to_openai_tools_fn: Any) -> List[Dict[str, Any]]:
    runs: List[Dict[str, Any]] = []
    for task in tasks:
        env.reset(task)
        _ = to_openai_tools_fn(env)
        last = None
        out_toks = 0
        for act in env.oracle_actions(task):
            out_toks += max(12, len(json.dumps(act).split()) * 2)
            last = env.step(act)
            if last.terminated or last.truncated:
                break
        runs.append(
            {
                "task_id": task.task_id,
                "difficulty": task.difficulty,
                "breakdown": last.breakdown.to_dict(),
                "budget": env.get_budget().to_dict(),
                "output_tokens": out_toks,
            }
        )
    return runs


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Multi-split deterministic evaluator for BudgetOps-RL v1.0.0")
    parser.add_argument("--model-id", default=os.environ.get("MODEL_ID", DEFAULT_MODEL_ID))
    parser.add_argument("--init-adapter-repo", default=os.environ.get("INIT_ADAPTER_REPO", ""))
    parser.add_argument("--adapter-repo", default=os.environ.get("ADAPTER_REPO", ""))
    parser.add_argument("--label", default=os.environ.get("EVAL_LABEL", ""))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument("--public-episodes", type=int, default=int(os.environ.get("PUBLIC_EPISODES", "120")))
    parser.add_argument("--ood-episodes", type=int, default=int(os.environ.get("OOD_EPISODES", "80")))
    parser.add_argument("--holdout-episodes", type=int, default=int(os.environ.get("HOLDOUT_EPISODES", "100")))
    parser.add_argument(
        "--max-seq-length",
        type=int,
        default=int(os.environ.get("MAX_SEQ_LENGTH", str(DEFAULT_MAX_SEQ_LENGTH))),
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=int(os.environ.get("MAX_NEW_TOKENS", str(DEFAULT_MAX_NEW_TOKENS))),
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=int(os.environ.get("EVAL_BATCH_SIZE", str(DEFAULT_EVAL_BATCH_SIZE))),
    )
    parser.add_argument(
        "--unseen-nl-episodes",
        type=int,
        default=int(os.environ.get("UNSEEN_NL_EPISODES", "24")),
        help="Evaluate generalization on 100%% unseen held-out tool names + conversational NL requests (0 to disable).",
    )
    parser.add_argument("--non-degradation", action="store_true", default=(os.environ.get("NON_DEGRADATION", "0") == "1"))
    parser.add_argument("--non-deg-samples", type=int, default=int(os.environ.get("NON_DEG_SAMPLES", "50")))
    parser.add_argument("--eval-output", default=os.environ.get("EVAL_OUTPUT", "/content/eval_local_summary.json"))
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "1") == "1"))
    args, _ = parser.parse_known_args(argv)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "budget-ops-env", "env")
    gen_mod = load_product_module(repo_root, "budget-ops-env", "generator")
    env = env_mod.BudgetOpsEnv()
    bsz = max(1, int(args.batch_size))
    extra_envs: List[Any] = []
    gen = gen_mod.BudgetOpsGenerator()
    eval_output = Path(args.eval_output)
    hf_token = os.environ.get("HF_TOKEN", "")

    short_id = args.adapter_repo.split("/")[-1] if args.adapter_repo else args.model_id.split("/")[-1]
    label_base = args.label or (f"{args.model_id} + {args.adapter_repo}" if args.adapter_repo else args.model_id)

    split_plan: List[Tuple[str, int]] = [
        ("public_eval", min(args.public_episodes, 8) if args.dry_run else args.public_episodes),
        ("ood_transfer", min(args.ood_episodes, 4) if args.dry_run else args.ood_episodes),
    ]
    if os.environ.get("FOUNDRY_HOLDOUT_SEED"):
        split_plan.append(
            ("private_holdout", min(args.holdout_episodes, 4) if args.dry_run else args.holdout_episodes)
        )

    try:
        skipped_splits: Dict[str, str] = {}
        entries: List[Dict[str, Any]] = []
        resolved_rev = args.revision
        non_deg_report: Optional[Dict[str, Any]] = None

        if args.dry_run:
            for split, count in split_plan:
                if count <= 0:
                    continue
                tasks, err = _safe_generate_split(gen, split, count)
                if tasks is None:
                    skipped_splits[split] = err or "unavailable"
                    continue
                runs = _run_oracle_split(env, tasks, to_openai_tools)
                entries.append(
                    aggregate_split_results(
                        model_id=f"{short_id}-dryrun",
                        label=f"{label_base} (Dry-Run Oracle — {split})",
                        split=split,
                        runs=runs,
                        base_revision=resolved_rev,
                        adapter_repo=args.adapter_repo or None,
                    )
                )
            if args.non_degradation:
                non_deg_report = {
                    "mode": "dry_run",
                    "planned_suites": ["gsm8k", "ifeval", "bfcl_smoke"],
                    "sample_count_per_suite": args.non_deg_samples,
                }
        else:
            import torch
            from peft import PeftModel

            sft_mod = _load_sibling_module(repo_root, "sft_coldstart.py", "budgetops_sft_loader")
            grpo_mod = _load_sibling_module(repo_root, "train_grpo.py", "budgetops_grpo_rollout")

            resolved_init_adapter, _ = (
                grpo_mod.resolve_init_adapter_repo(args.adapter_repo, args.init_adapter_repo, hf_token=hf_token)
                if args.adapter_repo
                else (args.init_adapter_repo.strip(), None)
            )

            use_bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8
            dtype = torch.bfloat16 if use_bf16 else (torch.float16 if torch.cuda.is_available() else torch.float32)

            model, tokenizer, resolved_rev = sft_mod.load_model_and_tokenizer(
                base_model=args.model_id,
                revision=args.revision,
                dtype=dtype,
                device_map="auto",
                hf_token=hf_token or None,
            )
            if resolved_init_adapter:
                print(
                    f"[eval-local] Merging Stage-1 SFT adapter '{resolved_init_adapter}' before Stage-2 evaluation...",
                    flush=True,
                )
                model = PeftModel.from_pretrained(model, resolved_init_adapter, token=hf_token or None).merge_and_unload()
            if args.adapter_repo:
                print(
                    f"[eval-local] Applying & merging LoRA adapter {args.adapter_repo} into base weights for zero-overhead inference...",
                    flush=True,
                )
                model = PeftModel.from_pretrained(model, args.adapter_repo, token=hf_token or None).merge_and_unload()
            model.eval()

            extra_envs = [env_mod.BudgetOpsEnv() for _ in range(max(0, bsz - 1))]
            env_pool = [env] + extra_envs

            def _save_incremental_summary() -> None:
                by_sp = {e["split"]: e for e in entries}
                if "public_eval" in by_sp and "ood_transfer" in by_sp:
                    by_sp["ood_transfer"]["ood_gap"] = round(
                        float(by_sp["ood_transfer"]["total_reward"]) - float(by_sp["public_eval"]["total_reward"]),
                        4,
                    )
                inc_summary: Dict[str, Any] = {
                    "schema_version": 3,
                    "product_slug": "budget-ops-env",
                    "mode": "local_gpu_eval_partial",
                    "base_model": args.model_id,
                    "base_revision": resolved_rev,
                    "init_adapter_repo": resolved_init_adapter or None,
                    "adapter_repo": args.adapter_repo or None,
                    "holdout_enabled": bool(os.environ.get("FOUNDRY_HOLDOUT_SEED")),
                    "skipped_splits": skipped_splits,
                    "entries": entries,
                }
                eval_output.parent.mkdir(parents=True, exist_ok=True)
                tmp_p = eval_output.with_suffix(eval_output.suffix + ".tmp")
                tmp_p.write_text(json.dumps(inc_summary, indent=2) + "\n", encoding="utf-8")
                tmp_p.replace(eval_output)

            for split, count in split_plan:
                if count <= 0:
                    continue
                tasks, err = _safe_generate_split(gen, split, count)
                if tasks is None:
                    skipped_splits[split] = err or "unavailable"
                    continue
                print(
                    f"[eval-local] Evaluating {len(tasks)} episodes on split='{split}' "
                    f"(greedy, batch_size={bsz}, max_new_tokens={args.max_new_tokens})...",
                    flush=True,
                )
                runs = []
                for start in range(0, len(tasks), bsz):
                    chunk = list(tasks[start : start + bsz])
                    chunk_runs = grpo_mod.rollout_oom_safe_gpu(
                        model,
                        tokenizer,
                        env_pool[: len(chunk)],
                        chunk,
                        to_openai_tools,
                        do_sample=False,
                        max_new_tokens=args.max_new_tokens,
                        max_seq_length=args.max_seq_length,
                    )
                    runs.extend(chunk_runs)
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                    done_n = len(runs)
                    succ_so_far = sum(float(r["breakdown"].get("task_success", 0.0)) for r in runs) / max(1, done_n)
                    avg_toks = sum(int(r.get("output_tokens", 0)) for r in runs) / max(1, done_n)
                    print(
                        f"[eval-local] [{split} {done_n}/{len(tasks)}] running_succ={succ_so_far:.3f} avg_out_toks={avg_toks:.1f}",
                        flush=True,
                    )
                entries.append(
                    aggregate_split_results(
                        model_id=short_id,
                        label=label_base if split == "public_eval" else f"{label_base} ({split})",
                        split=split,
                        runs=runs,
                        base_revision=resolved_rev,
                        adapter_repo=args.adapter_repo or None,
                    )
                )
                _save_incremental_summary()

            if args.unseen_nl_episodes > 0:
                gen_helper = load_product_module(repo_root, "budget-ops-env", "generalization")
                unseen_tasks, _ = _safe_generate_split(gen, "public_eval", args.unseen_nl_episodes)
                if unseen_tasks:
                    print(
                        f"[eval-local] Evaluating {len(unseen_tasks)} episodes on unseen_tools_nl "
                        f"(100% held-out tool names + conversational NL requests, batch_size={bsz})...",
                        flush=True,
                    )
                    unseen_runs = []
                    for start in range(0, len(unseen_tasks), bsz):
                        chunk = list(unseen_tasks[start : start + bsz])
                        wrapped_chunk_envs = [
                            gen_helper.HeldOutAliasEvalWrapper(env_pool[k], seed=7777 + start + k)
                            for k in range(len(chunk))
                        ]
                        sys_builders = [
                            (
                                lambda schemas, _s=7777 + start + k: gen_helper.build_diverse_system_prompt(
                                    schemas, grpo_mod._format_compact_tool_line, rng=__import__("random").Random(_s)
                                )
                            )
                            for k in range(len(chunk))
                        ]
                        chunk_runs = grpo_mod.rollout_oom_safe_gpu(
                            model,
                            tokenizer,
                            wrapped_chunk_envs,
                            chunk,
                            to_openai_tools,
                            do_sample=False,
                            max_new_tokens=args.max_new_tokens,
                            max_seq_length=args.max_seq_length,
                            system_prompt_builders=sys_builders,
                        )
                        unseen_runs.extend(chunk_runs)
                        if torch.cuda.is_available():
                            torch.cuda.empty_cache()
                    entries.append(
                        aggregate_split_results(
                            model_id=short_id,
                            label=f"{label_base} (unseen_tools_nl)",
                            split="unseen_tools_nl",
                            runs=unseen_runs,
                            base_revision=resolved_rev,
                            adapter_repo=args.adapter_repo or None,
                        )
                    )
                    _save_incremental_summary()

            if args.non_degradation:
                print("[eval-local] Running non-degradation benchmark slices...", flush=True)
                non_deg_report = _run_non_degradation_gpu(
                    model,
                    tokenizer,
                    sample_count=args.non_deg_samples,
                    model_id=args.model_id,
                    adapter_repo=args.adapter_repo,
                    init_adapter_repo=resolved_init_adapter,
                    grpo_helper=grpo_mod,
                    eval_batch_size=bsz,
                )

        # Attach OOD gap if both public_eval and ood_transfer ran
        by_split = {e["split"]: e for e in entries}
        if "public_eval" in by_split and "ood_transfer" in by_split:
            by_split["ood_transfer"]["ood_gap"] = round(
                float(by_split["ood_transfer"]["total_reward"]) - float(by_split["public_eval"]["total_reward"]),
                4,
            )

        summary: Dict[str, Any] = {
            "schema_version": 3,
            "product_slug": "budget-ops-env",
            "mode": "dry_run" if args.dry_run else "local_gpu_eval",
            "base_model": args.model_id,
            "base_revision": resolved_rev,
            "init_adapter_repo": (resolved_init_adapter if not args.dry_run else args.init_adapter_repo) or None,
            "adapter_repo": args.adapter_repo or None,
            "holdout_enabled": bool(os.environ.get("FOUNDRY_HOLDOUT_SEED")),
            "skipped_splits": skipped_splits,
            "entries": entries,
        }
        if non_deg_report is not None:
            summary["non_degradation"] = non_deg_report

        eval_output.parent.mkdir(parents=True, exist_ok=True)
        eval_output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2), flush=True)
        return 0
    finally:
        env.close()
        for e_inst in extra_envs:
            try:
                e_inst.close()
            except Exception:
                pass
        gc.collect()
        try:
            import torch as _t_clean
            if _t_clean.cuda.is_available():
                _t_clean.cuda.empty_cache()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
