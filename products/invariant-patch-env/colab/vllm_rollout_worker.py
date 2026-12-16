"""Subprocess vLLM Batched Multi-Turn Rollout Worker for Stage-2 Online Dr.GRPO (V2 Hardened).

Runs in an isolated child process so 100% of vLLM GPU memory is released cleanly on exit
before the PyTorch Dr.GRPO optimizer step runs on the same L4/A100 GPU.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List


def _bootstrap_paths() -> None:
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_invpatch"))
    if bundle_dir.is_dir():
        for p in (bundle_dir / "packages", bundle_dir / "products" / "invariant-patch-env"):
            sp = str(p)
            if sp not in sys.path:
                sys.path.insert(0, sp)
        return
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".foundry-root").is_file():
            for p in (parent / "packages", parent / "products" / "invariant-patch-env"):
                sp = str(p)
                if sp not in sys.path:
                    sys.path.insert(0, sp)
            return


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Isolated vLLM batched rollout worker for Dr.GRPO (V2)")
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--tasks-json", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--group-size", type=int, default=4)
    parser.add_argument("--max-seq-len", type=int, default=16384)
    parser.add_argument("--max-new-per-turn", type=int, default=3072)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=101)
    parser.add_argument("--short-circuit-gate4", type=int, default=1)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.88)
    args = parser.parse_args(argv)

    _bootstrap_paths()
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams
    from vllm.inputs import TokensPrompt

    from colab.sft_coldstart import TrainingToolAliasWrapper
    from colab.train_grpo import (
        apply_chat_ids,
        build_tool_response_suffix_ids,
        materialize_training_task_from_spec,
        resolve_stop_token_ids,
    )
    from env import InvariantPatchEnv
    from eval_api_frontier import build_cli_system_prompt, parse_cli_tool_call
    from generator import InvariantPatchGenerator
    from rl_foundry.adapters import to_openai_tools

    task_specs = json.loads(Path(args.tasks_json).read_text(encoding="utf-8"))
    gen = InvariantPatchGenerator()
    tasks = [materialize_training_task_from_spec(gen, spec) for spec in task_specs]

    tokenizer = AutoTokenizer.from_pretrained(args.model_path, trust_remote_code=True)
    stop_ids = resolve_stop_token_ids(tokenizer)
    stop_set = set(stop_ids)
    eos_id = tokenizer.eos_token_id if tokenizer.eos_token_id is not None else (stop_ids[0] if stop_ids else None)

    total_seqs = len(tasks) * int(args.group_size)
    llm_kwargs: Dict[str, Any] = {
        "model": args.model_path,
        "dtype": "bfloat16",
        "max_model_len": args.max_seq_len,
        "max_num_seqs": max(8, min(32, total_seqs)),
        "gpu_memory_utilization": args.gpu_memory_utilization,
        "enforce_eager": True,
        "trust_remote_code": True,
    }
    try:
        llm = LLM(**llm_kwargs, logprobs_mode="processed_logprobs")
    except TypeError:
        llm = LLM(**llm_kwargs)

    sc_g4 = bool(args.short_circuit_gate4)
    ctx_cap = args.max_seq_len - 1024
    base_envs: List[InvariantPatchEnv] = []
    states: List[Dict[str, Any]] = []
    try:
        for t_i, task in enumerate(tasks):
            alias_fam = task.metadata.get("_sampler_tool_alias_family")
            for g_i in range(int(args.group_size)):
                b_e = InvariantPatchEnv(short_circuit_gate4_on_fail=sc_g4)
                base_envs.append(b_e)
                active_e: Any = (
                    TrainingToolAliasWrapper(b_e, family_index=int(alias_fam))
                    if alias_fam is not None
                    else b_e
                )
                obs0 = active_e.reset(task)
                sys_p = build_cli_system_prompt(to_openai_tools(active_e))
                msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": obs0}]
                init_ids = apply_chat_ids(tokenizer, msgs, add_generation_prompt=True)
                states.append({
                    "t_i": t_i,
                    "g_i": g_i,
                    "task": task,
                    "env": active_e,
                    "base_env": b_e,
                    "cur_ids": list(init_ids),
                    "env_mask": [0] * len(init_ids),
                    "logp_old": [0.0] * len(init_ids),
                    "out_tok_count": 0,
                    "context_capped": False,
                    "last_res": None,
                    "consecutive_invalid": 0,
                    "done": False,
                })

        max_turns = max(int(t.max_steps) for t in tasks) + 1
        for turn_i in range(max_turns):
            active = [st for st in states if not st["done"] and (ctx_cap - len(st["cur_ids"])) >= 64]
            for st in states:
                if not st["done"] and (ctx_cap - len(st["cur_ids"])) < 64:
                    st["context_capped"] = True
                    st["done"] = True
            if not active:
                break

            prompts = [TokensPrompt(prompt_token_ids=st["cur_ids"]) for st in active]
            sp_list = [
                SamplingParams(
                    temperature=float(args.temperature),
                    top_p=1.0,
                    top_k=-1,
                    max_tokens=min(args.max_new_per_turn, ctx_cap - len(st["cur_ids"])),
                    stop_token_ids=stop_ids if stop_ids else None,
                    seed=int(args.seed) * 100003 + turn_i * 997 + st["t_i"] * 31 + st["g_i"],
                    skip_special_tokens=False,
                    logprobs=1,
                )
                for st in active
            ]
            outputs = llm.generate(prompts, sp_list, use_tqdm=False)
            for st, out in zip(active, outputs):
                if not out.outputs:
                    st["done"] = True
                    continue
                seq_out = out.outputs[0]
                gen_span = [int(x) for x in seq_out.token_ids]
                if not gen_span:
                    st["done"] = True
                    continue
                lp_entries = seq_out.logprobs or []
                span_lps: List[float] = []
                for k_idx, tid in enumerate(gen_span):
                    lp_val = 0.0
                    if k_idx < len(lp_entries) and lp_entries[k_idx]:
                        d_lp = lp_entries[k_idx]
                        if tid in d_lp:
                            obj = d_lp[tid]
                            lp_val = float(obj.logprob if hasattr(obj, "logprob") else obj)
                        else:
                            first_obj = next(iter(d_lp.values()))
                            lp_val = float(first_obj.logprob if hasattr(first_obj, "logprob") else first_obj)
                    span_lps.append(lp_val)

                st["cur_ids"].extend(gen_span)
                st["env_mask"].extend([1] * len(gen_span))
                st["logp_old"].extend(span_lps)
                st["out_tok_count"] += len(gen_span)
                if eos_id is not None and gen_span[-1] not in stop_set:
                    st["cur_ids"].append(int(eos_id))
                    st["env_mask"].append(0)
                    st["logp_old"].append(0.0)

                reply_txt = tokenizer.decode(gen_span, skip_special_tokens=False)
                action, _ = parse_cli_tool_call(reply_txt)
                if str(action.get("tool", "")).startswith("__"):
                    st["consecutive_invalid"] += 1
                else:
                    st["consecutive_invalid"] = 0
                res = st["env"].step(action)
                st["last_res"] = res
                if res.terminated or res.truncated or st["consecutive_invalid"] >= 4:
                    st["done"] = True
                    continue

                sfx_ids = build_tool_response_suffix_ids(tokenizer, res.observation, prev_ids=st["cur_ids"])
                if len(st["cur_ids"]) + len(sfx_ids) >= args.max_seq_len - 128:
                    st["context_capped"] = True
                    st["done"] = True
                    continue
                st["cur_ids"].extend(sfx_ids)
                st["env_mask"].extend([0] * len(sfx_ids))
                st["logp_old"].extend([0.0] * len(sfx_ids))

        grouped: List[List[Dict[str, Any]]] = [[] for _ in range(len(tasks))]
        for st in states:
            b_e = st["base_env"]
            last_res = st["last_res"]
            if last_res is None or not (last_res.terminated or last_res.truncated):
                b_e.was_truncated = True
                bd = b_e._verifier.verify(b_e)
            else:
                bd = last_res.breakdown
            ver = dict(b_e.last_verification_detail)
            gates = ver.get("gates") or {}
            grouped[st["t_i"]].append({
                "input_ids": st["cur_ids"],
                "env_mask": st["env_mask"],
                "logp_old": st["logp_old"],
                "logp_source": "vllm_sampled",
                "output_tokens": st["out_tok_count"],
                "context_window_capped": st["context_capped"],
                "infra_ok": bool(ver.get("infra_ok", True)),
                "y_5gate": float(ver.get("y_eligible", 0)),
                "i_public": int(gates.get("I_public", 0)),
                "hard_violation": int(ver.get("hard_violation", 0)),
                "explicit_finish": bool(ver.get("explicit_finish", False)),
                "s_policy": float(bd.policy_compliance),
                "s_eff": float(bd.efficiency_score),
                "r_env": float(bd.total_reward),
            })
        Path(args.output_json).write_text(json.dumps({"groups": grouped}), encoding="utf-8")
        return 0
    finally:
        for b_e in base_envs:
            b_e.close()


if __name__ == "__main__":
    raise SystemExit(main())
