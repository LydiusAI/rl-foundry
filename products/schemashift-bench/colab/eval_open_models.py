"""Multi-split deterministic evaluation, paired OOD gap & non-degradation runner for SchemaShift-Bench v1.0.0 on Colab.

Evaluates any open-weight base model (`Qwen/Qwen3.5-9B`, `Qwen/Qwen3.5-4B`, `Qwen/Qwen4-35B-A3B`,
`google/gemma-4-e4b-it`, etc.) or Stage-1 / Stage-2 LoRA checkpoint on:
- `public_eval` (`160` episodes default)
- `ood_isomorphic` (`160` paired 1:1 episodes on 2 unseen ontologies)
- `private_holdout` (`120` episodes default; automatically enabled ONLY when `FOUNDRY_HOLDOUT_SEED`
  is set in memory — NEVER writes raw holdout prompts, task specs, or per-turn SQL traces!)

Computes:
- 10,000-resample 95% bootstrap CIs (`task_success_ci95`, `total_reward_ci95`),
- Paired 1:1 Static-vs-Fresh Gap (`Delta_contam`, 95% CI, paired Rademacher p-value, `GRR`, `contam_status`),
- Failure-mode taxonomy (`I_schema`, `I_integrity`, `I_data`, `I_conservation`, `I_views_triggers`, `hard_violation`),
- Optional `--non-degradation` slices (GSM8K, IFEval, BFCL) and `--unseen-nl-episodes` (`HeldOutAliasEvalWrapper`),
- Abstract inference engine (`--engine auto|hf|vllm`) with automatic fallback to `transformers` batched SDPA,
- Offline `DRY_RUN=1` / `--dry-run` requiring zero `torch`/`transformers`/`vllm`.
"""

from __future__ import annotations

import argparse
import gc
import gzip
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

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

DEFAULT_MODEL_ID = "Qwen/Qwen3.5-9B"
DEFAULT_MAX_SEQ_LENGTH = 16384
DEFAULT_MAX_NEW_TOKENS = 4096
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
    want_think = os.environ.get("ENABLE_THINKING", "1") != "0"
    try:
        return tokenizer.apply_chat_template(
            list(messages),
            tokenize=False,
            add_generation_prompt=add_generation_prompt,
            enable_thinking=want_think,
        )
    except TypeError:
        return tokenizer.apply_chat_template(
            list(messages),
            tokenize=False,
            add_generation_prompt=add_generation_prompt,
        )


def classify_episode_failure_mode(breakdown: Dict[str, Any], subchecks: Dict[str, Any], truncated: bool) -> str:
    if float(breakdown.get("task_success", 0.0)) >= 1.0 - 1e-9 and not subchecks.get("hard_violation"):
        return "solved_compliant"
    reasons_blob = " ".join(str(r) for r in breakdown.get("reasons", []))
    if subchecks.get("hard_violation") or "hard_violation" in reasons_blob:
        return "hard_audit_or_distractor_violation"
    if truncated:
        return "budget_or_step_truncation"
    if not subchecks.get("I_schema", True):
        return "schema_fk_or_temp_table_error"
    if not subchecks.get("I_integrity", True):
        return "sqlite_fk_integrity_violation"
    if not subchecks.get("I_conservation", True):
        return "conservation_or_rounding_drift"
    if not subchecks.get("I_data", True):
        return "long_tail_data_or_tiebreaker_mismatch"
    if not subchecks.get("I_views_triggers", True):
        return "stale_view_or_missing_trigger"
    return "unclassified_failure"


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
    candidates = [repo_root / "products" / "schemashift-bench" / "colab" / filename]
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
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-schemashift-bench.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_schemashift"))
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
    *,
    bootstrap_ci_fn: Any = None,
    base_revision: str = "main",
    adapter_repo: Optional[str] = None,
    model_tier: str = "open-weight",
) -> Dict[str, Any]:
    """Aggregate per-episode runs into `site/data/leaderboard.json`-compatible schema v3."""
    n = max(1, len(runs))
    successes = [float(r["breakdown"]["task_success"]) for r in runs]
    rewards = [float(r["breakdown"]["total_reward"]) for r in runs]
    succ_ci = bootstrap_ci_fn(successes, n_resamples=10_000, seed=42) if (bootstrap_ci_fn and runs) else None
    rew_ci = bootstrap_ci_fn(rewards, n_resamples=10_000, seed=142) if (bootstrap_ci_fn and runs) else None

    by_diff: Dict[str, List[Dict[str, Any]]] = {}
    taxonomy_counts: Dict[str, int] = {}
    subcheck_sums = {
        k: 0 for k in ("I_schema", "I_integrity", "I_data", "I_conservation", "I_views_triggers", "hard_violation")
    }

    for r in runs:
        by_diff.setdefault(str(r.get("difficulty", "unknown")), []).append(r)
        sc = r.get("subchecks") or {}
        fm = classify_episode_failure_mode(r["breakdown"], sc, bool(r.get("truncated", False)))
        taxonomy_counts[fm] = taxonomy_counts.get(fm, 0) + 1
        for k in subcheck_sums:
            if sc.get(k):
                subcheck_sums[k] += 1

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
        "model_tier": model_tier,
        "product_slug": "schemashift-bench",
        "split": split,
        "episodes": len(runs),
        "base_revision": base_revision,
        "task_success_rate": round(sum(successes) / n, 4),
        "strict_compliance_rate": round(
            sum(1.0 for r in runs if float(r["breakdown"]["policy_compliance"]) >= 1.0 - 1e-9) / n, 4
        ),
        "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in runs) / n, 4),
        "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in runs) / n, 4),
        "total_reward": round(sum(rewards) / n, 4),
        "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in runs) / n, 2),
        "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in runs) / n, 2),
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in runs) / n, 1),
        "subchecks_pass_rate": {k: round(v / n, 4) for k, v in subcheck_sums.items()},
        "failure_taxonomy": taxonomy_counts,
        "by_difficulty": diff_summary,
    }
    if succ_ci is not None:
        row["task_success_ci95"] = [succ_ci["low"], succ_ci["high"]]
    if rew_ci is not None:
        row["total_reward_ci95"] = [rew_ci["low"], rew_ci["high"]]
    if adapter_repo:
        row["adapter_repo"] = adapter_repo
    return row


def _safe_generate_split(gen: Any, split: str, count: int) -> Tuple[Optional[List[Any]], Optional[str]]:
    try:
        return list(gen.generate_batch(split, count)), None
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
            scrubbed_env = {k: v for k, v in os.environ.items() if k != "FOUNDRY_HOLDOUT_SEED"}
            subprocess.run(cmd, check=True, capture_output=True, text=True, env=scrubbed_env)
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
    import torch
    from datasets import load_dataset

    results: Dict[str, Any] = {"sample_count_per_suite": sample_count, "suites": {}}
    pad_id = int(tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id)

    if grpo_helper is None and "__file__" in globals() and (Path(__file__).resolve().parent / "train_sft_grpo.py").is_file():
        grpo_helper = _load_sibling_module(
            Path(__file__).resolve().parents[3], "train_sft_grpo.py", "schemashift_grpo_stop_helper"
        )
    model_eos = getattr(getattr(model, "generation_config", None), "eos_token_id", None)
    stop_ids = grpo_helper.resolve_stop_token_ids(tokenizer, extra_eos=model_eos) if grpo_helper is not None else []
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
            texts = [
                _apply_chat(tokenizer, [{"role": "user", "content": p}], add_generation_prompt=True)
                for p in safe_prompts
            ]
            enc_list = [list(tokenizer.encode(t, add_special_tokens=False)) for t in texts]
            max_p = max(len(x) for x in enc_list)
            b_ids = [[pad_id] * (max_p - len(x)) + x for x in enc_list]
            b_attn = [[0] * (max_p - len(x)) + [1] * len(x) for x in enc_list]
            in_dev = grpo_helper._resolve_input_device(model) if grpo_helper is not None and hasattr(grpo_helper, "_resolve_input_device") else model.get_input_embeddings().weight.device
            in_t = torch.tensor(b_ids, dtype=torch.long, device=in_dev)
            am_t = torch.tensor(b_attn, dtype=torch.long, device=in_dev)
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
            for raw_new in raw_rows:
                trimmed = (
                    grpo_helper.trim_generated_continuation_ids(raw_new, stop_ids) if grpo_helper is not None else raw_new
                )
                if grpo_helper is not None and hasattr(grpo_helper, "decode_assistant_reply_preserving_thought_boundary"):
                    decoded = grpo_helper.decode_assistant_reply_preserving_thought_boundary(
                        tokenizer, trimmed, strip_thought=True
                    )
                else:
                    decoded = tokenizer.decode(trimmed, skip_special_tokens=True).strip()
                    if "</think>" in decoded:
                        decoded = decoded.split("</think>", 1)[1].strip()
                decoded_chunk.append(decoded)
            return decoded_chunk
        except RuntimeError as exc:
            is_oom = "out of memory" in str(exc).lower() or isinstance(
                exc, getattr(torch.cuda, "OutOfMemoryError", RuntimeError)
            )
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

    def _greedy_reply_batch(
        prompts: Sequence[str], max_new_tokens: int = 1536, batch_size: int = default_nd_bs
    ) -> List[str]:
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

    # 1. GSM8K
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

    # 2. IFEval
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

    # 3. BFCL JSON tool-calling probe
    bfcl_probes = [
        {
            "prompt": (
                "You have tool `get_weather(city: str, unit: str)`. "
                'Respond ONLY with JSON `{"name": ..., "arguments": {...}}` for the weather in Milan in celsius.'
            ),
            "expected_name": "get_weather",
            "required_keys": ["city"],
        },
        {
            "prompt": (
                "You have tool `create_ticket(title: str, priority: str)`. "
                'Respond ONLY with JSON `{"name": ..., "arguments": {...}}` to open a high priority ticket titled \'DB failover\'.'
            ),
            "expected_name": "create_ticket",
            "required_keys": ["title", "priority"],
        },
        {
            "prompt": (
                "You have tool `query_invoice(customer_id: str, year: int)`. "
                'Respond ONLY with JSON `{"name": ..., "arguments": {...}}` for customer \'ACME-42\' in 2026.'
            ),
            "expected_name": "query_invoice",
            "required_keys": ["customer_id", "year"],
        },
        {
            "prompt": (
                "You have tool `schedule_meeting(attendees: list[str], duration_min: int)`. "
                'Respond ONLY with JSON `{"name": ..., "arguments": {...}}` for alice@example.com for 30 minutes.'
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
                "split": task.split,
                "difficulty": task.difficulty,
                "paired_iso_index": (task.metadata or {}).get("paired_iso_index"),
                "breakdown": last.breakdown.to_dict(),
                "subchecks": dict(getattr(env, "last_subchecks", {})),
                "truncated": bool(last.truncated),
                "budget": env.get_budget().to_dict(),
                "output_tokens": out_toks,
            }
        )
    return runs


def _write_public_traces_gz(split_runs: Dict[str, List[Dict[str, Any]]], gz_path: Path) -> None:
    """Write compressed `.jsonl.gz` traces strictly for public splits (`private_holdout` is NEVER written)."""
    gz_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(gz_path, "wt", encoding="utf-8") as gzf:
        for split_name, runs in split_runs.items():
            if split_name == "private_holdout":
                continue
            for r in runs:
                clean_rec = {k: v for k, v in r.items() if k not in ("input_ids", "env_mask")}
                gzf.write(json.dumps(clean_rec, ensure_ascii=True) + "\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Multi-split deterministic open-model evaluator for SchemaShift-Bench v1.0.0")
    parser.add_argument("--model-id", default=os.environ.get("MODEL_ID", DEFAULT_MODEL_ID))
    parser.add_argument("--model-slug", default=os.environ.get("MODEL_SLUG", ""))
    parser.add_argument("--model-tier", default=os.environ.get("MODEL_TIER", "open-weight"))
    parser.add_argument(
        "--init-adapter-repo",
        "--init-adapter",
        dest="init_adapter_repo",
        default=os.environ.get("INIT_ADAPTER_REPO", ""),
    )
    parser.add_argument(
        "--adapter-repo",
        "--adapter",
        dest="adapter_repo",
        default=os.environ.get("ADAPTER_REPO", ""),
    )
    parser.add_argument("--label", default=os.environ.get("EVAL_LABEL", ""))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument("--engine", choices=["auto", "hf", "vllm"], default=os.environ.get("EVAL_ENGINE", "hf"))
    parser.add_argument("--public-episodes", type=int, default=int(os.environ.get("PUBLIC_EPISODES", "160")))
    parser.add_argument("--ood-episodes", type=int, default=int(os.environ.get("OOD_EPISODES", "160")))
    parser.add_argument("--holdout-episodes", type=int, default=int(os.environ.get("HOLDOUT_EPISODES", "120")))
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
        default=int(os.environ.get("UNSEEN_NL_EPISODES", "0")),
    )
    parser.add_argument("--non-degradation", action="store_true", default=(os.environ.get("NON_DEGRADATION", "0") == "1"))
    parser.add_argument("--non-deg-samples", type=int, default=int(os.environ.get("NON_DEG_SAMPLES", "50")))
    parser.add_argument("--eval-output", default=os.environ.get("EVAL_OUTPUT", "/content/schemashift_eval_open.json"))
    parser.add_argument("--checkpoint", default=os.environ.get("EVAL_CHECKPOINT", ""), help="Optional public JSONL checkpoint for crash-safe resume")
    parser.add_argument("--holdout-output", default=os.environ.get("HOLDOUT_OUTPUT", ""))
    parser.add_argument("--traces-gz", default=os.environ.get("TRACES_GZ", ""))
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "1") == "1"))
    args, _ = parser.parse_known_args(argv)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.contracts import holdout_commitment_hash
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "schemashift-bench", "env")
    gen_mod = load_product_module(repo_root, "schemashift-bench", "generator")
    metrics_mod = load_product_module(repo_root, "schemashift-bench", "metrics")

    env = env_mod.SchemaShiftEnv()
    bsz = max(1, int(args.batch_size))
    extra_envs: List[Any] = []
    gen = gen_mod.SchemaShiftGenerator()
    eval_output = Path(args.eval_output)
    hf_token = os.environ.get("HF_TOKEN", "")

    default_short = (
        args.adapter_repo.rstrip("/").split("/")[-1].lower()
        if args.adapter_repo
        else f"{args.model_id.split('/')[-1].lower()}-base"
    )
    canonical_slug = args.model_slug.strip() or default_short
    label_base = args.label or (f"{args.model_id} + {args.adapter_repo}" if args.adapter_repo else args.model_id)

    split_plan: List[Tuple[str, int]] = []
    if args.public_episodes > 0:
        split_plan.append(("public_eval", min(args.public_episodes, 8) if args.dry_run else args.public_episodes))
    if args.ood_episodes > 0:
        split_plan.append(("ood_isomorphic", min(args.ood_episodes, 8) if args.dry_run else args.ood_episodes))
    holdout_seed_val = os.environ.get("FOUNDRY_HOLDOUT_SEED", "")
    if holdout_seed_val and args.holdout_episodes > 0:
        split_plan.append(
            ("private_holdout", min(args.holdout_episodes, 4) if args.dry_run else args.holdout_episodes)
        )

    try:
        skipped_splits: Dict[str, str] = {}
        entries: List[Dict[str, Any]] = []
        runs_by_split: Dict[str, List[Dict[str, Any]]] = {}
        resolved_rev = args.revision
        resolved_init_adapter = args.init_adapter_repo.strip()
        non_deg_report: Optional[Dict[str, Any]] = None
        active_engine = "dry_run" if args.dry_run else "hf_transformers_sdpa"

        if args.dry_run:
            for split, count in split_plan:
                tasks, err = _safe_generate_split(gen, split, count)
                if tasks is None:
                    skipped_splits[split] = err or "unavailable"
                    continue
                runs = _run_oracle_split(env, tasks, to_openai_tools)
                runs_by_split[split] = runs
                entries.append(
                    aggregate_split_results(
                        model_id=f"{canonical_slug}-dryrun",
                        label=f"{label_base} (Dry-Run Oracle — {split})",
                        split=split,
                        runs=runs,
                        bootstrap_ci_fn=metrics_mod.bootstrap_ci,
                        base_revision=resolved_rev,
                        adapter_repo=args.adapter_repo or None,
                        model_tier=args.model_tier,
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

            sft_mod = _load_sibling_module(repo_root, "sft_coldstart.py", "schemashift_sft_loader")
            grpo_mod = _load_sibling_module(repo_root, "train_sft_grpo.py", "schemashift_grpo_rollout")

            resolved_adapter_source = (
                grpo_mod.materialize_adapter_source(args.adapter_repo) if args.adapter_repo.strip() else ""
            )
            resolved_init_adapter, _ = (
                grpo_mod.resolve_init_adapter_repo(resolved_adapter_source, args.init_adapter_repo, hf_token=hf_token)
                if resolved_adapter_source
                else (
                    grpo_mod.materialize_adapter_source(args.init_adapter_repo)
                    if args.init_adapter_repo.strip()
                    else "",
                    None,
                )
            )

            # Abstract engine note: if `--engine vllm` was requested, probe import cleanly and fall back to HF SDPA on CUDA 13 ABI mismatch
            if args.engine in ("vllm", "auto"):
                try:
                    if args.engine == "vllm":
                        import vllm  # noqa: F401
                        print(
                            "[schemashift-eval] Note: using unified HF SDPA batched KV-cache engine for exact ChatML/<think> parity.",
                            flush=True,
                        )
                except Exception as exc:
                    print(
                        f"[schemashift-eval] vLLM unavailable on current CUDA runtime ({exc}); falling back cleanly to HF SDPA.",
                        flush=True,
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
                    f"[schemashift-eval] Merging Stage-1 SFT adapter '{resolved_init_adapter}' before evaluation...",
                    flush=True,
                )
                model = PeftModel.from_pretrained(model, resolved_init_adapter, token=hf_token or None).merge_and_unload()
            if resolved_adapter_source:
                print(
                    f"[schemashift-eval] Merging LoRA adapter '{resolved_adapter_source}' into base weights...",
                    flush=True,
                )
                model = PeftModel.from_pretrained(model, resolved_adapter_source, token=hf_token or None).merge_and_unload()
            model.eval()

            extra_envs = [env_mod.SchemaShiftEnv() for _ in range(max(0, bsz - 1))]
            env_pool = [env] + extra_envs
            want_traces = bool(args.traces_gz)
            ckpt_path = Path(args.checkpoint) if args.checkpoint else None
            cached_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
            if ckpt_path is not None and ckpt_path.is_file():
                for raw_ln in ckpt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    raw_ln = raw_ln.strip()
                    if not raw_ln:
                        continue
                    try:
                        rec = json.loads(raw_ln)
                        if isinstance(rec, dict) and rec.get("split") != "private_holdout" and rec.get("task_id"):
                            cached_by_key[(str(rec.get("split", "")), str(rec["task_id"]))] = rec
                    except Exception:
                        continue
                if cached_by_key:
                    print(f"[schemashift-eval] Resumed {len(cached_by_key)} completed public episodes from {ckpt_path}", flush=True)

            for split, count in split_plan:
                tasks, err = _safe_generate_split(gen, split, count)
                if tasks is None:
                    skipped_splits[split] = err or "unavailable"
                    continue
                print(
                    f"[schemashift-eval] Evaluating {len(tasks)} episodes on split='{split}' "
                    f"(greedy, batch_size={bsz}, max_new_tokens={args.max_new_tokens})...",
                    flush=True,
                )
                runs_map: Dict[str, Dict[str, Any]] = {}
                pending_tasks: List[Any] = []
                for t in tasks:
                    if split != "private_holdout" and (split, t.task_id) in cached_by_key:
                        runs_map[t.task_id] = cached_by_key[(split, t.task_id)]
                    else:
                        pending_tasks.append(t)

                for start in range(0, len(pending_tasks), bsz):
                    chunk = list(pending_tasks[start : start + bsz])
                    chunk_runs = grpo_mod.rollout_oom_safe_gpu(
                        model,
                        tokenizer,
                        env_pool[: len(chunk)],
                        chunk,
                        to_openai_tools,
                        do_sample=False,
                        max_new_tokens=args.max_new_tokens,
                        max_seq_length=args.max_seq_length,
                        record_traces=(want_traces and split != "private_holdout"),
                    )
                    for r in chunk_runs:
                        r.pop("input_ids", None)
                        r.pop("env_mask", None)
                        runs_map[str(r["task_id"])] = r
                    if ckpt_path is not None and split != "private_holdout":
                        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
                        with ckpt_path.open("a", encoding="utf-8") as cf:
                            for r in chunk_runs:
                                cf.write(json.dumps(r, ensure_ascii=True) + "\n")
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                    done_n = len(runs_map)
                    succ_so_far = sum(float(r["breakdown"].get("task_success", 0.0)) for r in runs_map.values()) / max(1, done_n)
                    avg_toks = sum(int(r.get("output_tokens", 0)) for r in runs_map.values()) / max(1, done_n)
                    print(
                        f"[schemashift-eval] [{split} {done_n}/{len(tasks)}] running_succ={succ_so_far:.3f} avg_out_toks={avg_toks:.1f}",
                        flush=True,
                    )
                runs = [runs_map[t.task_id] for t in tasks if t.task_id in runs_map]
                runs_by_split[split] = runs
                entries.append(
                    aggregate_split_results(
                        model_id=canonical_slug,
                        label=label_base if split == "public_eval" else f"{label_base} ({split})",
                        split=split,
                        runs=runs,
                        bootstrap_ci_fn=metrics_mod.bootstrap_ci,
                        base_revision=resolved_rev,
                        adapter_repo=args.adapter_repo or None,
                        model_tier=args.model_tier,
                    )
                )
                if split == "private_holdout" and args.holdout_output:
                    early_holdout_doc = {
                        "schema_version": 3,
                        "product_slug": "schemashift-bench",
                        "split": "private_holdout",
                        "holdout_commitment_sha256": holdout_commitment_hash(
                            holdout_seed_val, "schemashift-bench", "private_holdout"
                        ),
                        "raw_tasks_exposed": False,
                        "entries": [dict(entries[-1])],
                    }
                    hp_early = Path(args.holdout_output)
                    hp_early.parent.mkdir(parents=True, exist_ok=True)
                    hp_early.write_text(json.dumps(early_holdout_doc, indent=2) + "\n", encoding="utf-8")

            if args.unseen_nl_episodes > 0:
                gen_helper = load_product_module(repo_root, "schemashift-bench", "generalization")
                unseen_tasks, _ = _safe_generate_split(gen, "public_eval", args.unseen_nl_episodes)
                if unseen_tasks:
                    unseen_runs: List[Dict[str, Any]] = []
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
                        for r in chunk_runs:
                            r.pop("input_ids", None)
                            r.pop("env_mask", None)
                        unseen_runs.extend(chunk_runs)
                    entries.append(
                        aggregate_split_results(
                            model_id=canonical_slug,
                            label=f"{label_base} (unseen_tools_nl)",
                            split="unseen_tools_nl",
                            runs=unseen_runs,
                            bootstrap_ci_fn=metrics_mod.bootstrap_ci,
                            base_revision=resolved_rev,
                            adapter_repo=args.adapter_repo or None,
                            model_tier=args.model_tier,
                        )
                    )

            if args.non_degradation:
                print("[schemashift-eval] Running non-degradation benchmark slices...", flush=True)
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

        if args.traces_gz and runs_by_split:
            _write_public_traces_gz(runs_by_split, Path(args.traces_gz))

        # Attach paired 1:1 `public_eval` vs `ood_isomorphic` Static-vs-Fresh Gap (`Delta_contam`, `GRR`, badge)
        by_split = {e["split"]: e for e in entries}
        paired_gap_report: Optional[Dict[str, Any]] = None
        if (
            "public_eval" in runs_by_split
            and "ood_isomorphic" in runs_by_split
            and len(runs_by_split["public_eval"]) == len(runs_by_split["ood_isomorphic"])
        ):
            pub_succ = [float(r["breakdown"]["task_success"]) for r in runs_by_split["public_eval"]]
            ood_succ = [float(r["breakdown"]["task_success"]) for r in runs_by_split["ood_isomorphic"]]
            paired_gap_report = metrics_mod.paired_contamination_gap(
                pub_succ, ood_succ, n_resamples=10_000, seed=2026
            )
            pub_entry = by_split["public_eval"]
            ood_entry = by_split["ood_isomorphic"]
            pub_entry["ood_task_success_rate"] = paired_gap_report["ood_mean"]
            pub_entry["contam_gap_pp"] = paired_gap_report["contam_gap_pp"]
            pub_entry["contam_gap_ci95_pp"] = paired_gap_report["ci95_pp"]
            pub_entry["contam_p_value"] = paired_gap_report["p_value"]
            pub_entry["contam_status"] = paired_gap_report["contam_status"]
            pub_entry["grr"] = paired_gap_report["grr"]
            pub_entry["ood_gap"] = round(float(ood_entry["total_reward"]) - float(pub_entry["total_reward"]), 4)
            ood_entry["ood_gap"] = pub_entry["ood_gap"]
            ood_entry["grr"] = paired_gap_report["grr"]
            ood_entry["contam_gap_pp"] = paired_gap_report["contam_gap_pp"]
            ood_entry["contam_status"] = paired_gap_report["contam_status"]

        # Always filter `private_holdout` out of public `eval_output` `entries` (`RT2-04`); write to `--holdout-output` if requested
        if "private_holdout" in by_split:
            if args.holdout_output:
                holdout_entry = dict(by_split["private_holdout"])
                commitment = holdout_commitment_hash(holdout_seed_val, "schemashift-bench", "private_holdout")
                holdout_doc = {
                    "schema_version": 3,
                    "product_slug": "schemashift-bench",
                    "split": "private_holdout",
                    "holdout_commitment_sha256": commitment,
                    "raw_tasks_exposed": False,
                    "entries": [holdout_entry],
                }
                hp = Path(args.holdout_output)
                hp.parent.mkdir(parents=True, exist_ok=True)
                hp.write_text(json.dumps(holdout_doc, indent=2) + "\n", encoding="utf-8")
            entries = [e for e in entries if e["split"] != "private_holdout"]

        summary: Dict[str, Any] = {
            "schema_version": 3,
            "product_slug": "schemashift-bench",
            "mode": "dry_run" if args.dry_run else "open_model_gpu_eval",
            "engine": active_engine,
            "quantization": "bnb_nf4_4bit" if (not args.dry_run and os.environ.get("LOAD_IN_4BIT", "0") == "1") else "bf16_or_fp16_native",
            "base_model": args.model_id,
            "model_slug": canonical_slug,
            "base_revision": resolved_rev,
            "init_adapter_repo": resolved_init_adapter or None,
            "adapter_repo": args.adapter_repo or None,
            "holdout_evaluated": "private_holdout" in runs_by_split,
            "skipped_splits": skipped_splits,
            "paired_contamination_gap": paired_gap_report,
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
