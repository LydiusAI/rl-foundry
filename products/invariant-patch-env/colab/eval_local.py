"""Wave 4 & 5 Greedy Multi-Split + ExternalBugBench-40 GPU Evaluator (V2 Hardened) (`eval_local.py`).

Evaluates any HuggingFace causal LM (Base Open-Weight zero-shot, Stage-1 SFT, or Stage-2 Dr.GRPO)
with greedy decoding (`temperature=0.0`), exact ChatML / cross-family token-ID tool-response appending
(`build_tool_response_suffix_ids` with `prev_ids` + `resolve_stop_token_ids`), `max_new_per_turn = 2048`
(eliminating mid-JSON and mid-`<think>` truncation), full 5-gate non-short-circuited diagnostics,
paired binary episode outcome vectors for exact McNemar/Wilcoxon tests, and 10,000-resample
cluster-bootstrap 95% CIs across:
`public_eval`, `ood_lexical`, `ood_price_shift`, `ood_structural`, `unseen_tools_nl`,
`private_holdout`, and `external_bugbench_40`.

Supports `DRY_RUN=1` for zero-torch local verification on `C:\\`.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import zipfile
from typing import Any, Dict, List, Sequence

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
DEFAULT_EVAL_MAX_NEW_PER_TURN = 3072


def bootstrap_repo() -> Path:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-invariant-patch-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_invpatch"))
    if bundle_zip.is_file():
        if bundle_dir.exists():
            shutil.rmtree(bundle_dir)
        bundle_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(bundle_zip) as zf:
            zf.extractall(bundle_dir)
        for p in (bundle_dir / "packages", bundle_dir / "products" / "invariant-patch-env"):
            sp = str(p)
            if sp not in sys.path:
                sys.path.insert(0, sp)
        return bundle_dir
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".foundry-root").is_file():
            for p in (parent / "packages", parent / "products" / "invariant-patch-env"):
                sp = str(p)
                if sp not in sys.path:
                    sys.path.insert(0, sp)
            return parent
    raise FileNotFoundError("Cannot locate rl-foundry bundle or .foundry-root")


def run_greedy_episode(
    model: Any,
    tokenizer: Any,
    env: Any,
    task: Any,
    *,
    max_seq_len: int = 16384,
    max_new_per_turn: int = DEFAULT_EVAL_MAX_NEW_PER_TURN,
) -> Dict[str, Any]:
    import torch
    from colab.train_grpo import apply_chat_ids, build_tool_response_suffix_ids, resolve_stop_token_ids
    from eval_api_frontier import _unwrap_verification_detail, build_cli_system_prompt, parse_cli_tool_call
    from rl_foundry.adapters import to_openai_tools

    device = next(model.parameters()).device
    stop_ids = resolve_stop_token_ids(tokenizer)
    obs0 = env.reset(task)
    sys_p = build_cli_system_prompt(to_openai_tools(env))
    msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": obs0}]
    cur_ids = apply_chat_ids(tokenizer, msgs, add_generation_prompt=True)

    out_toks = 0
    ctx_cap = max_seq_len - 1024
    last_res = None
    consecutive_invalid = 0

    for _ in range(task.max_steps + 1):
        if (ctx_cap - len(cur_ids)) < 64:
            break
        inp = torch.tensor([cur_ids], dtype=torch.long, device=device)
        with torch.no_grad():
            gen_out = model.generate(
                input_ids=inp,
                max_new_tokens=min(max_new_per_turn, ctx_cap - len(cur_ids)),
                do_sample=False,
                eos_token_id=stop_ids if stop_ids else tokenizer.eos_token_id,
                pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
            )
        seq = gen_out[0].tolist()
        span = seq[len(cur_ids) :]
        if not span:
            break
        cur_ids.extend(span)
        out_toks += len(span)
        reply = tokenizer.decode(span, skip_special_tokens=False)
        action, _ = parse_cli_tool_call(reply)
        if str(action.get("tool", "")).startswith("__"):
            consecutive_invalid += 1
        else:
            consecutive_invalid = 0
        last_res = env.step(action)
        if last_res.terminated or last_res.truncated:
            break
        if consecutive_invalid >= 4:
            break
        sfx = build_tool_response_suffix_ids(tokenizer, last_res.observation, prev_ids=cur_ids)
        if len(cur_ids) + len(sfx) >= max_seq_len - 128:
            break
        cur_ids.extend(sfx)

    if last_res is None or not (last_res.terminated or last_res.truncated):
        target = getattr(env, "_base", env)
        setattr(target, "was_truncated", True)
        bd = target._verifier.verify(target) if hasattr(target, "_verifier") else target._verify()
    else:
        bd = last_res.breakdown

    ver = _unwrap_verification_detail(env)
    return {
        "task_id": task.task_id,
        "difficulty": task.difficulty,
        "topology_id": task.metadata.get("topology_id", "external"),
        "breakdown": bd.to_dict(),
        "budget": env.get_budget().to_dict(),
        "verification": ver,
        "output_tokens": out_toks,
    }


def run_greedy_split_vllm(
    llm: Any,
    tokenizer: Any,
    split: str,
    tasks: Sequence[Any],
    *,
    model_id: str,
    batch_size: int = 12,
    max_seq_len: int = 16384,
    max_new_per_turn: int = DEFAULT_EVAL_MAX_NEW_PER_TURN,
) -> List[Dict[str, Any]]:
    from vllm import SamplingParams
    from vllm.inputs import TokensPrompt
    from colab.train_grpo import apply_chat_ids, build_tool_response_suffix_ids, resolve_stop_token_ids
    from env import InvariantPatchEnv
    from eval_api_frontier import _unwrap_verification_detail, build_cli_system_prompt, parse_cli_tool_call
    from external_suite import ExternalBugBenchEnv
    from generalization import AliasedEnvWrapper
    from rl_foundry.adapters import to_openai_tools

    recs: List[Dict[str, Any]] = []
    ctx_cap = max_seq_len - 1024
    stop_ids = resolve_stop_token_ids(tokenizer)

    for b_start in range(0, len(tasks), max(1, batch_size)):
        batch = list(tasks[b_start : b_start + max(1, batch_size)])
        states: List[Dict[str, Any]] = []
        base_envs: List[Any] = []
        try:
            for offset, task in enumerate(batch):
                idx = b_start + offset
                if split == "external_bugbench_40":
                    b_env = ExternalBugBenchEnv()
                    active_env = b_env
                else:
                    b_env = InvariantPatchEnv(short_circuit_gate4_on_fail=False)
                    active_env = AliasedEnvWrapper(b_env, family_index=idx) if split == "unseen_tools_nl" else b_env
                base_envs.append(b_env)
                obs0 = active_env.reset(task)
                sys_p = build_cli_system_prompt(to_openai_tools(active_env))
                msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": obs0}]
                cur_ids = apply_chat_ids(tokenizer, msgs, add_generation_prompt=True)
                states.append({
                    "task": task,
                    "env": active_env,
                    "cur_ids": list(cur_ids),
                    "out_toks": 0,
                    "last_res": None,
                    "consecutive_invalid": 0,
                    "done": False,
                })

            max_turns = max(int(t.max_steps) for t in batch) + 1
            for _ in range(max_turns):
                active = [st for st in states if not st["done"] and (ctx_cap - len(st["cur_ids"])) >= 64]
                if not active:
                    break
                prompts = [TokensPrompt(prompt_token_ids=st["cur_ids"]) for st in active]
                sp_list = [
                    SamplingParams(
                        temperature=0.0,
                        max_tokens=min(max_new_per_turn, ctx_cap - len(st["cur_ids"])),
                        stop_token_ids=stop_ids if stop_ids else None,
                        skip_special_tokens=False,
                    )
                    for st in active
                ]
                outputs = llm.generate(prompts, sp_list, use_tqdm=False)
                for st, out in zip(active, outputs):
                    if not out.outputs:
                        st["done"] = True
                        continue
                    span = [int(x) for x in out.outputs[0].token_ids]
                    if not span:
                        st["done"] = True
                        continue
                    st["cur_ids"].extend(span)
                    st["out_toks"] += len(span)
                    reply = tokenizer.decode(span, skip_special_tokens=False)
                    action, _ = parse_cli_tool_call(reply)
                    if str(action.get("tool", "")).startswith("__"):
                        st["consecutive_invalid"] += 1
                    else:
                        st["consecutive_invalid"] = 0
                    res = st["env"].step(action)
                    st["last_res"] = res
                    if res.terminated or res.truncated or st["consecutive_invalid"] >= 4:
                        st["done"] = True
                        continue
                    sfx = build_tool_response_suffix_ids(tokenizer, res.observation, prev_ids=st["cur_ids"])
                    if len(st["cur_ids"]) + len(sfx) >= max_seq_len - 128:
                        st["done"] = True
                        continue
                    st["cur_ids"].extend(sfx)

            for st in states:
                env = st["env"]
                task = st["task"]
                last_res = st["last_res"]
                if last_res is None or not (last_res.terminated or last_res.truncated):
                    target = getattr(env, "_base", env)
                    setattr(target, "was_truncated", True)
                    bd = target._verifier.verify(target) if hasattr(target, "_verifier") else target._verify()
                else:
                    bd = last_res.breakdown
                ver = _unwrap_verification_detail(env)
                r = {
                    "task_id": task.task_id,
                    "difficulty": task.difficulty,
                    "topology_id": task.metadata.get("topology_id", "external"),
                    "breakdown": bd.to_dict(),
                    "budget": env.get_budget().to_dict(),
                    "verification": ver,
                    "output_tokens": st["out_toks"],
                }
                recs.append(r)
            cur_sr = sum(float(x["breakdown"]["task_success"]) for x in recs) / len(recs)
            print(
                f"[eval-vllm:{model_id}:{split}] {len(recs)}/{len(tasks)} "
                f"batch_done running_sr={cur_sr:.2%}",
                flush=True,
            )
        finally:
            for b_env in base_envs:
                b_env.close()
    return recs


def summarize_split_records(
    model_id: str,
    label: str,
    family: str,
    split: str,
    records: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    from metrics import cluster_bootstrap_ci, summarize_verification_diagnostics

    n = len(records)
    denom = max(1, n)
    clusters = [str(r.get("topology_id", "T")) for r in records]
    succ = [float(r["breakdown"]["task_success"]) for r in records]
    rews = [float(r["breakdown"]["total_reward"]) for r in records]
    s_ci = cluster_bootstrap_ci(succ, clusters=clusters, n_resamples=10_000, seed=42)
    r_ci = cluster_bootstrap_ci(rews, clusters=clusters, n_resamples=10_000, seed=142)

    diag = summarize_verification_diagnostics([r.get("verification") or {} for r in records])
    diag_fields: Dict[str, Any] = {
        "valid_episodes": diag["valid_episodes"],
        "infra_invalid_count": diag["infra_invalid_count"],
        "green_ci_error_conditional": diag["green_ci_error_conditional"],
        "green_ci_error_unconditional": diag["green_ci_error_unconditional"],
        "gate_pass_rates": diag["gate_pass_rates"],
        "gate_knockout_matrix": diag["gate_knockout_matrix"],
        "failure_taxonomy": diag["taxonomy_rates"],
        "failure_taxonomy_counts": diag["taxonomy_counts"],
    }
    if split == "external_bugbench_40":
        pub_pass = sum(int((r.get("verification") or {}).get("i_pub", 0)) for r in records)
        diag_fields["external_gate_rates"] = {
            "i_pub": round(pub_pass / denom, 4),
            "i_hid": round(sum(int((r.get("verification") or {}).get("i_hid", 0)) for r in records) / denom, 4),
            "i_mut": round(sum(int((r.get("verification") or {}).get("i_mut", 0)) for r in records) / denom, 4),
        }

    by_diff: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        by_diff.setdefault(str(r.get("difficulty", "medium")), []).append(r)
    diff_summary = {
        d: {
            "episodes": len(items),
            "task_success_rate": round(sum(float(x["breakdown"]["task_success"]) for x in items) / len(items), 4),
            "total_reward": round(sum(float(x["breakdown"]["total_reward"]) for x in items) / len(items), 4),
            "avg_output_tokens": round(sum(int(x.get("output_tokens", 0)) for x in items) / len(items), 1),
        }
        for d, items in sorted(by_diff.items())
    }

    # Paired binary outcome & full-precision reward vectors (zero task text/seed leak on `private_holdout`!) for exact McNemar & Wilcoxon
    paired_binary = [1 if float(r["breakdown"]["task_success"]) >= 0.5 else 0 for r in records]
    paired_rewards = [round(float(r["breakdown"]["total_reward"]), 8) for r in records]

    return {
        "model_id": model_id,
        "label": label,
        "family": family,
        "product_slug": "invariant-patch-env",
        "split": split,
        "episodes": n,
        "task_success_rate": round(sum(succ) / denom, 4),
        "task_success_ci95": {"low": s_ci["low"], "high": s_ci["high"]},
        "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in records) / denom, 4),
        "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in records) / denom, 4),
        "total_reward": round(sum(rews) / denom, 4),
        "total_reward_ci95": {"low": r_ci["low"], "high": r_ci["high"]},
        "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in records) / denom, 2),
        "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in records) / denom, 2),
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in records) / denom, 1),
        "by_difficulty": diff_summary,
        "paired_binary_outcomes": paired_binary,
        "paired_episode_rewards": paired_rewards,
        **diag_fields,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Multi-Split Greedy GPU Evaluator for InvariantPatch-RL (V2)")
    parser.add_argument("--model-path", required=True, help="Local merged dir or HF repo ID")
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--family", default="open_weight")
    parser.add_argument("--splits", default="public_eval,ood_lexical,ood_price_shift,ood_structural,unseen_tools_nl,external_bugbench_40")
    parser.add_argument("--count", type=int, default=40)
    parser.add_argument("--backend", choices=["transformers", "vllm"], default="vllm")
    parser.add_argument("--batch-size", type=int, default=12)
    parser.add_argument("--max-seq-len", type=int, default=16384)
    parser.add_argument("--max-new-per-turn", type=int, default=DEFAULT_EVAL_MAX_NEW_PER_TURN)
    parser.add_argument("--dtype", default="auto", help="vLLM dtype (auto, bfloat16, float16)")
    parser.add_argument("--quantization", default="", help="Optional vLLM quantization (e.g. fp8, bitsandbytes, awq)")
    parser.add_argument("--tensor-parallel-size", type=int, default=1)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)

    bootstrap_repo()
    from env import InvariantPatchEnv
    from eval_api_frontier import _generate_tasks_for_split
    from external_suite import ExternalBugBenchEnv
    from generalization import AliasedEnvWrapper

    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    splits = [s.strip() for s in args.splits.split(",") if s.strip()]

    if dry_run:
        env = InvariantPatchEnv()
        entries = []
        try:
            for sp in splits:
                tasks = _generate_tasks_for_split(sp, 4)
                recs = []
                for idx, t in enumerate(tasks):
                    active_env = ExternalBugBenchEnv() if sp == "external_bugbench_40" else (AliasedEnvWrapper(env, idx) if sp == "unseen_tools_nl" else env)
                    active_env.reset(t)
                    for act in active_env.oracle_actions(t):
                        res = active_env.step(act)
                    target = getattr(active_env, "_base", active_env)
                    recs.append({
                        "task_id": t.task_id,
                        "difficulty": t.difficulty,
                        "topology_id": t.metadata.get("topology_id", "ext"),
                        "breakdown": res.breakdown.to_dict(),
                        "budget": active_env.get_budget().to_dict(),
                        "verification": dict(getattr(target, "last_verification_detail", {})),
                        "output_tokens": 900,
                    })
                    if sp == "external_bugbench_40":
                        active_env.close()
                entries.append(summarize_split_records(args.model_id, args.label, args.family, sp, recs))
        finally:
            env.close()
        doc = {"schema_version": 3, "product_slug": "invariant-patch-env", "dry_run": True, "entries": entries}
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(doc, indent=2))
        return 0

    hf_token = (os.environ.get("HF_TOKEN") or "").strip() or None
    if args.backend == "vllm":
        from transformers import AutoTokenizer
        from vllm import LLM

        if hf_token:
            os.environ["HF_TOKEN"] = hf_token
        tokenizer = AutoTokenizer.from_pretrained(args.model_path, token=hf_token, trust_remote_code=True)
        llm_kwargs: Dict[str, Any] = {
            "model": args.model_path,
            "dtype": args.dtype,
            "max_model_len": args.max_seq_len,
            "max_num_seqs": max(4, args.batch_size),
            "tensor_parallel_size": max(1, int(args.tensor_parallel_size)),
            "gpu_memory_utilization": args.gpu_memory_utilization,
            "enforce_eager": True,
            "trust_remote_code": True,
        }
        if args.quantization:
            llm_kwargs["quantization"] = args.quantization
        llm = LLM(**llm_kwargs)
        out_p = Path(args.output)
        eval_ver_tag = f"v2_1_hardened_{args.max_new_per_turn}"
        existing_entries: Dict[str, Dict[str, Any]] = {}
        if out_p.is_file():
            try:
                prev = json.loads(out_p.read_text(encoding="utf-8"))
                same_fingerprint = (
                    prev.get("model_path") == args.model_path
                    and prev.get("eval_version") == eval_ver_tag
                    and int(prev.get("max_new_per_turn", -1)) == int(args.max_new_per_turn)
                    and str(prev.get("quantization", "")) == str(args.quantization)
                )
                if same_fingerprint:
                    for ent in prev.get("entries") or []:
                        if isinstance(ent, dict) and ent.get("split") and ent.get("model_id") == args.model_id:
                            existing_entries[str(ent["split"])] = ent
            except Exception:
                pass
        entries = []
        for sp in splits:
            sp_count = 40 if sp == "external_bugbench_40" else args.count
            if sp in existing_entries and int(existing_entries[sp].get("episodes", 0)) == sp_count:
                print(f"[eval-vllm:{args.model_id}:{sp}] resumed verified fingerprint (n={sp_count})", flush=True)
                entries.append(existing_entries[sp])
                continue
            tasks = _generate_tasks_for_split(sp, sp_count)
            recs = run_greedy_split_vllm(
                llm,
                tokenizer,
                sp,
                tasks,
                model_id=args.model_id,
                batch_size=args.batch_size,
                max_seq_len=args.max_seq_len,
                max_new_per_turn=args.max_new_per_turn,
            )
            ent = summarize_split_records(args.model_id, args.label, args.family, sp, recs)
            entries.append(ent)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(
                json.dumps(
                    {
                        "schema_version": 3,
                        "product_slug": "invariant-patch-env",
                        "eval_version": eval_ver_tag,
                        "model_path": args.model_path,
                        "quantization": args.quantization,
                        "max_new_per_turn": args.max_new_per_turn,
                        "entries": entries,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
    else:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(args.model_path, token=hf_token, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            args.model_path,
            token=hf_token,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            trust_remote_code=True,
        )
        model.eval()

        inv_env = InvariantPatchEnv(short_circuit_gate4_on_fail=False)
        ext_env = ExternalBugBenchEnv()
        entries = []

        try:
            for sp in splits:
                sp_count = 40 if sp == "external_bugbench_40" else args.count
                tasks = _generate_tasks_for_split(sp, sp_count)
                recs = []
                for idx, task in enumerate(tasks):
                    if sp == "external_bugbench_40":
                        active_env = ext_env
                    elif sp == "unseen_tools_nl":
                        active_env = AliasedEnvWrapper(inv_env, family_index=idx)
                    else:
                        active_env = inv_env
                    r = run_greedy_episode(
                        model,
                        tokenizer,
                        active_env,
                        task,
                        max_seq_len=args.max_seq_len,
                        max_new_per_turn=args.max_new_per_turn,
                    )
                    recs.append(r)
                    cur_sr = sum(float(x["breakdown"]["task_success"]) for x in recs) / len(recs)
                    print(
                        f"[eval:{args.model_id}:{sp}] {idx + 1}/{len(tasks)} "
                        f"Y={r['breakdown']['task_success']:.0f} rew={r['breakdown']['total_reward']:.3f} "
                        f"toks={r['output_tokens']} running_sr={cur_sr:.2%}",
                        flush=True,
                    )
                entries.append(summarize_split_records(args.model_id, args.label, args.family, sp, recs))
        finally:
            inv_env.close()
            ext_env.close()

    doc = {
        "schema_version": 3,
        "product_slug": "invariant-patch-env",
        "eval_version": f"v2_1_hardened_{args.max_new_per_turn}",
        "model_path": args.model_path,
        "quantization": args.quantization,
        "max_new_per_turn": args.max_new_per_turn,
        "entries": entries,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"completed_entries": len(entries), "output": args.output}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
