"""Wave 4 Stage-2 Online Multi-Turn Dr.GRPO (V2 Hardened) (`train_grpo.py`) for `InvariantPatch-RL v1.0.0`.

Implements the exact `v1.1-hardened` mathematical specification (`Section 5.2` & `Section 5.3`):
1. **Zero Off-Policy `TRACE` -> 100% On-Policy Bug-Lattice Curriculum Back-Off (`Fable §5.1`):**
   When a composite prompt with defect set `S` (`|S| >= 2`) yields zero-variance all-failed rollouts
   (`Y_1 = ... = Y_G = 0` and `max(R) - min(R) < 1e-4`), enqueues a single-pass certified reduced
   subset `S' < S` (`|S'| = |S| - 1`) sampled on the exact same single-pass prompt distribution (`p = 0.5`).
2. **Exact Step-0 Train-Rollout Parity (`lora_dropout = 0.0` + ChatML/Cross-Family Token-ID Suffixing):**
   Mounts a fresh `LoRA r=32, alpha=64, lora_dropout=0.0` on top of the merged BF16 Stage-1 SFT base,
   appends `<tool_response>` observations strictly in token-ID space (`build_tool_response_suffix_ids`,
   preserving the exact post-EOS `\n` delimiter across Qwen3.5 ChatML and Gemma/Llama templates!),
   enforces online context reservation (`15,360 / 16,384` tokens) with `max_new_per_turn = 2048`,
   and asserts `step0 |logp_train - logp_old| < 5e-3`.
3. **Decomposed Unstandardized Advantage With Linear All-Failed Annealing (`Astra §2.7`):**
   - `Q_i = 0.50 * S_policy + 0.25 * S_eff + 0.25 * min(1.0, 2200 / max(1, L_out))`
   - `A_i = (Y_i - mean(Y)) + lambda_Q * I[mean(Y) > 0] * (Y_i*Q_i - mean(Y*Q)) + lambda_P(t) * I[mean(Y) == 0] * (R_env_i - mean(R_env))`
     with `lambda_Q = 0.20` and `lambda_P(t) = 0.50 * max(0.0, 1.0 - t / anneal_horizon)`.
4. **3 Clean Compute-Matched Causal Ablation Arms (`Section 5.3`):**
   - `arm2_public_only`: `Y_arm2 = (1 - H) * explicit_finish * I_public`, `lambda_Q = 0, lambda_P = 0`
   - `arm3_5gate_binary`: `Y_arm3 = Y_5gate`, `lambda_Q = 0, lambda_P = 0`
   - `arm4_5gate_full`: `Y_arm4 = Y_5gate`, `lambda_Q = 0.20`, `lambda_P(t)` annealed linearly to `0`.
5. **Shared-Weight SFT Reference KL (`beta_KL = 0.015`, `N_norm = 1200.0`) & 128-Token Chunked `lm_head`:**
   Evaluates Schulman non-negative KL `exp(lp_ref - lp_theta) - (lp_ref - lp_theta) - 1` via
   `with model.disable_adapter():` (zero duplicated base weights in VRAM).
6. Supports `DRY_RUN=1` for zero-torch local verification on `C:\\`.
"""

from __future__ import annotations

import argparse
from collections import deque
import json
import math
import os
from pathlib import Path
import random
import shutil
import sys
import time
import zipfile
from typing import Any, Deque, Dict, List, Optional, Sequence, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
VALID_ARMS = ("arm2_public_only", "arm3_5gate_binary", "arm4_5gate_full")
DEFAULT_MAX_NEW_PER_TURN = 3072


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


def compute_quality_score(s_policy: float, s_eff: float, output_tokens: int, l_target: int = 2200) -> float:
    len_term = min(1.0, float(l_target) / float(max(1, int(output_tokens))))
    return round(0.50 * float(s_policy) + 0.25 * float(s_eff) + 0.25 * len_term, 6)


def compute_lambda_progress(step_t: int, anneal_horizon: int = 60) -> float:
    return round(0.50 * max(0.0, 1.0 - float(step_t) / float(max(1, anneal_horizon))), 6)


def compute_group_advantages(
    rollouts: Sequence[Dict[str, Any]],
    *,
    arm: str,
    step_t: int,
    lambda_q: float = 0.20,
    anneal_horizon: int = 60,
) -> Tuple[List[float], Dict[str, Any]]:
    """Compute unstandardized zero-mean group advantages `A_1..A_G` for `arm` at `step_t`."""
    if arm not in VALID_ARMS:
        raise ValueError(f"Unknown arm '{arm}'. Expected {VALID_ARMS}")
    g = len(rollouts)
    if g == 0:
        return [], {"degenerate": True, "all_failed": True}

    if arm == "arm2_public_only":
        y_vec = [
            1.0
            if (
                int(r.get("hard_violation", 0)) == 0
                and bool(r.get("explicit_finish", False))
                and int(r.get("i_public", 0)) == 1
            )
            else 0.0
            for r in rollouts
        ]
        eff_lq = 0.0
        eff_lp = 0.0
    elif arm == "arm3_5gate_binary":
        y_vec = [float(r.get("y_5gate", 0.0)) for r in rollouts]
        eff_lq = 0.0
        eff_lp = 0.0
    else:
        y_vec = [float(r.get("y_5gate", 0.0)) for r in rollouts]
        eff_lq = float(lambda_q)
        eff_lp = compute_lambda_progress(step_t, anneal_horizon=anneal_horizon)

    y_bar = sum(y_vec) / g
    q_vec = [
        compute_quality_score(r.get("s_policy", 0.0), r.get("s_eff", 0.0), int(r.get("output_tokens", 1)))
        for r in rollouts
    ]
    yq_vec = [y_i * q_i for y_i, q_i in zip(y_vec, q_vec)]
    yq_bar = sum(yq_vec) / g

    r_env_vec = [float(r.get("r_env", 0.0)) for r in rollouts]
    r_bar = sum(r_env_vec) / g

    advs: List[float] = []
    for i in range(g):
        term_y = y_vec[i] - y_bar
        term_q = eff_lq * (yq_vec[i] - yq_bar) if y_bar > 0.0 else 0.0
        term_p = eff_lp * (r_env_vec[i] - r_bar) if y_bar == 0.0 else 0.0
        advs.append(round(term_y + term_q + term_p, 7))

    span = max(advs) - min(advs)
    return advs, {
        "y_bar": round(y_bar, 4),
        "lambda_p": eff_lp,
        "all_failed": y_bar == 0.0,
        "arm_all_zero": all(y == 0.0 for y in y_vec),
        "degenerate": span < 1e-5,
        "r_span": round(max(r_env_vec) - min(r_env_vec), 6),
    }


def compute_drgrpo_token_loss_scalar(
    logp_theta: Sequence[float],
    logp_old: Sequence[float],
    logp_ref: Sequence[float],
    env_mask: Sequence[int],
    advantage: float,
    *,
    clip_low: float = 0.80,
    clip_high: float = 1.28,
    beta_kl: float = 0.015,
    n_norm: float = 1200.0,
) -> float:
    """Pure-Python reference of the exact Dr.GRPO per-rollout normalized objective (`Section 5.2`)."""
    total = 0.0
    for lp_t, lp_o, lp_r, m in zip(logp_theta, logp_old, logp_ref, env_mask):
        if int(m) != 1:
            continue
        ratio = math.exp(max(-10.0, min(10.0, float(lp_t) - float(lp_o))))
        clipped = max(clip_low, min(clip_high, ratio))
        surr = min(ratio * advantage, clipped * advantage)
        diff_ref = max(-10.0, min(10.0, float(lp_r) - float(lp_t)))
        kl = math.exp(diff_ref) - diff_ref - 1.0
        total += (-surr + beta_kl * kl)
    return total / float(n_norm)


def resolve_stop_token_ids(tokenizer: Any, extra_eos: Any = None) -> List[int]:
    """Collect verified single-token assistant stop/EOS IDs across Qwen3.5/4, Gemma 3/4, and Llama."""
    unk_id = getattr(tokenizer, "unk_token_id", None)
    stops: List[int] = []
    for raw_src in (getattr(tokenizer, "eos_token_id", None), extra_eos):
        if isinstance(raw_src, int):
            if unk_id is None or int(raw_src) != int(unk_id):
                stops.append(int(raw_src))
        elif isinstance(raw_src, (list, tuple, set)):
            for item in raw_src:
                if isinstance(item, int) and (unk_id is None or int(item) != int(unk_id)):
                    stops.append(int(item))
    for tok_str in ("<|im_end|>", "<|endoftext|>", "<end_of_turn>", "<turn|>", "<|eot_id|>"):
        try:
            if hasattr(tokenizer, "convert_tokens_to_ids"):
                cid = tokenizer.convert_tokens_to_ids(tok_str)
                if isinstance(cid, int) and cid >= 0 and (unk_id is None or cid != int(unk_id)):
                    stops.append(int(cid))
                    continue
            enc = tokenizer.encode(tok_str, add_special_tokens=False)
            if isinstance(enc, list) and len(enc) == 1 and (unk_id is None or int(enc[0]) != int(unk_id)):
                if hasattr(tokenizer, "decode") and tokenizer.decode([int(enc[0])], skip_special_tokens=False) == tok_str:
                    stops.append(int(enc[0]))
        except Exception:
            pass
    dedup: List[int] = []
    for s in stops:
        if s not in dedup:
            dedup.append(s)
    return dedup


def apply_chat_ids(tokenizer: Any, messages: Sequence[Dict[str, str]], add_generation_prompt: bool) -> List[int]:
    """Consistent tokenized `apply_chat_template` honouring `ENABLE_THINKING` across Turn 1 & multi-turn."""
    want_think = os.environ.get("ENABLE_THINKING", "1") != "0"
    try:
        out = tokenizer.apply_chat_template(
            list(messages), tokenize=True, add_generation_prompt=add_generation_prompt, enable_thinking=want_think
        )
    except TypeError:
        out = tokenizer.apply_chat_template(
            list(messages), tokenize=True, add_generation_prompt=add_generation_prompt
        )
    if hasattr(out, "input_ids"):
        return [int(x) for x in out.input_ids]
    return [int(x) for x in out]


def _apply_chat_str(tokenizer: Any, messages: Sequence[Dict[str, str]], add_generation_prompt: bool) -> str:
    want_think = os.environ.get("ENABLE_THINKING", "1") != "0"
    try:
        return tokenizer.apply_chat_template(
            list(messages), tokenize=False, add_generation_prompt=add_generation_prompt, enable_thinking=want_think
        )
    except TypeError:
        return tokenizer.apply_chat_template(
            list(messages), tokenize=False, add_generation_prompt=add_generation_prompt
        )


def build_tool_response_suffix_ids(
    tokenizer: Any,
    observation_text: str,
    prev_ids: Optional[Sequence[int]] = None,
) -> List[int]:
    """Build exact token-ID suffix transitioning from assistant turn end to next assistant generation prompt.

    Preserves the mandatory post-EOS newline (`<|im_end|>\\n`) on ChatML / Qwen3.5 and handles
    non-ChatML turn closures (`Gemma 4 <turn|>`, `Gemma 3 <end_of_turn>`, `Llama 3 <|eot_id|>`)
    without injecting mid-conversation `<bos>` tokens.
    """
    sentinel = "__RL_FOUNDRY_OBS_SENTINEL__"
    tool_msg = f"<tool_response>{observation_text}</tool_response>"
    toks = [int(t) for t in prev_ids] if prev_ids is not None else None

    if hasattr(tokenizer, "encode"):
        try:
            probe_with_sys = _apply_chat_str(
                tokenizer,
                [
                    {"role": "system", "content": "__RL_FOUNDRY_SYS__"},
                    {"role": "user", "content": sentinel},
                ],
                add_generation_prompt=True,
            )
            if isinstance(probe_with_sys, str):
                chatml_user_marker = "<|im_start|>user\n"
                if chatml_user_marker in probe_with_sys and "<|im_end|>" in probe_with_sys:
                    user_template = probe_with_sys[probe_with_sys.index(chatml_user_marker) :]
                    user_block = user_template.replace(sentinel, tool_msg, 1)
                    im_end_ids = list(tokenizer.encode("<|im_end|>", add_special_tokens=False))
                    im_end_nl_ids = list(tokenizer.encode("<|im_end|>\n", add_special_tokens=False))

                    if toks is None:
                        # Default assumption when prev_ids omitted: caller stopped right at `<|im_end|>`
                        closure_prefix = "\n"
                    elif im_end_nl_ids and len(toks) >= len(im_end_nl_ids) and toks[-len(im_end_nl_ids) :] == im_end_nl_ids:
                        closure_prefix = ""
                    elif im_end_ids and len(toks) >= len(im_end_ids) and toks[-len(im_end_ids) :] == im_end_ids:
                        closure_prefix = "\n"
                    else:
                        closure_prefix = "<|im_end|>\n"
                    return list(tokenizer.encode(closure_prefix + user_block, add_special_tokens=False))

                # Cross-family non-ChatML templates (Gemma 4 `<turn|>`, Gemma 3 `<end_of_turn>`, Llama 3 `<|eot_id|>`)
                asst_sentinel = "__RL_FOUNDRY_ASST_SENTINEL__"
                two_turn = _apply_chat_str(
                    tokenizer,
                    [
                        {"role": "system", "content": "__RL_FOUNDRY_SYS__"},
                        {"role": "user", "content": "__RL_FOUNDRY_U1__"},
                        {"role": "assistant", "content": asst_sentinel},
                        {"role": "user", "content": sentinel},
                    ],
                    add_generation_prompt=True,
                )
                if isinstance(two_turn, str) and asst_sentinel in two_turn and sentinel in two_turn:
                    after_asst = two_turn.split(asst_sentinel, 1)[1]
                    one_turn_closed = _apply_chat_str(
                        tokenizer,
                        [
                            {"role": "system", "content": "__RL_FOUNDRY_SYS__"},
                            {"role": "user", "content": "__RL_FOUNDRY_U1__"},
                            {"role": "assistant", "content": asst_sentinel},
                        ],
                        add_generation_prompt=False,
                    )
                    turn_close_full = (
                        one_turn_closed.split(asst_sentinel, 1)[1]
                        if isinstance(one_turn_closed, str) and asst_sentinel in one_turn_closed
                        else ""
                    )
                    turn_close_stripped = turn_close_full.rstrip("\n")
                    close_full_ids = list(tokenizer.encode(turn_close_full, add_special_tokens=False)) if turn_close_full else []
                    close_strip_ids = list(tokenizer.encode(turn_close_stripped, add_special_tokens=False)) if turn_close_stripped else []
                    if toks is None:
                        if turn_close_stripped and after_asst.startswith(turn_close_stripped):
                            after_asst = after_asst[len(turn_close_stripped) :]
                    elif close_full_ids and len(toks) >= len(close_full_ids) and toks[-len(close_full_ids) :] == close_full_ids:
                        if after_asst.startswith(turn_close_full):
                            after_asst = after_asst[len(turn_close_full) :]
                    elif close_strip_ids and len(toks) >= len(close_strip_ids) and toks[-len(close_strip_ids) :] == close_strip_ids:
                        if after_asst.startswith(turn_close_stripped):
                            after_asst = after_asst[len(turn_close_stripped) :]
                    suffix_text = after_asst.replace(sentinel, tool_msg, 1)
                    return list(tokenizer.encode(suffix_text, add_special_tokens=False))
        except Exception:
            pass

    # Fallback for lightweight mock tokenizers supporting only `apply_chat_template(..., tokenize=True)`
    anchor = [
        {"role": "user", "content": "Init"},
        {"role": "assistant", "content": "<tool_call>{\"tool\":\"read_spec\",\"args\":{}}</tool_call>"},
    ]
    base_ids = tokenizer.apply_chat_template(anchor, tokenize=True, add_generation_prompt=False)
    if hasattr(base_ids, "input_ids"):
        base_ids = list(base_ids.input_ids)
    extended = anchor + [{"role": "user", "content": tool_msg}]
    ext_ids = tokenizer.apply_chat_template(extended, tokenize=True, add_generation_prompt=True)
    if hasattr(ext_ids, "input_ids"):
        ext_ids = list(ext_ids.input_ids)
    eos_id = getattr(tokenizer, "eos_token_id", None)
    if isinstance(eos_id, int) and eos_id in base_ids:
        last_eos_idx = len(base_ids) - 1 - list(reversed(base_ids)).index(eos_id)
        if toks is None or (toks and toks[-1] == eos_id):
            return list(ext_ids[last_eos_idx + 1 :])
        return [eos_id] + list(ext_ids[last_eos_idx + 1 :])
    return list(ext_ids[len(base_ids) :])


def materialize_training_task_from_spec(gen: Any, spec: Dict[str, Any]) -> Any:
    """Deterministically reconstruct a `train` `TaskSpec` (including VoI price shift) across parent & worker."""
    from colab.sft_coldstart import _apply_shifted_training_costs
    from generalization import generate_augmented_training_task

    t = generate_augmented_training_task(
        gen,
        int(spec["idx"]),
        base_seed=int(spec.get("base_seed", 777)),
        use_synthetic_domain=bool(spec.get("use_synth", False)),
        override_bugs=spec.get("override_bugs"),
    )
    if bool(spec.get("shifted_voi", False)):
        t = _apply_shifted_training_costs(t)
    t.metadata["_sampler_idx"] = int(spec["idx"])
    t.metadata["_sampler_use_synth"] = bool(spec.get("use_synth", False))
    t.metadata["_sampler_override_bugs"] = spec.get("override_bugs")
    t.metadata["_sampler_shifted_voi"] = bool(spec.get("shifted_voi", False))
    t.metadata["_sampler_tool_alias_family"] = spec.get("tool_alias_family")
    return t


class BugLatticeCurriculumSampler:
    """100% On-Policy Bug-Lattice Curriculum Back-Off Sampler (`Fable §5.1`)."""

    def __init__(self, gen: Any, seed: int = 42, backoff_prob: float = 0.50) -> None:
        self._gen = gen
        self._rng = random.Random(seed)
        self._backoff_prob = float(backoff_prob)
        self._cursor = 0
        self._backoff_queue: Deque[Tuple[int, List[str], bool, bool, Optional[int]]] = deque(maxlen=64)
        self.backoff_enqueued = 0
        self.backoff_sampled = 0

    def next_task(self) -> Any:
        if self._backoff_queue and self._rng.random() < self._backoff_prob:
            base_idx, reduced_bugs, use_synth, shifted_voi, alias_fam = self._backoff_queue.popleft()
            self.backoff_sampled += 1
            return materialize_training_task_from_spec(
                self._gen,
                {
                    "idx": base_idx,
                    "base_seed": 777,
                    "use_synth": use_synth,
                    "override_bugs": list(reduced_bugs),
                    "shifted_voi": shifted_voi,
                    "tool_alias_family": alias_fam,
                },
            )

        idx = self._cursor
        self._cursor += 1
        use_synth = (idx % 2 == 1)
        shifted_voi = (idx % 7 == 3)
        alias_fam: Optional[int] = (idx % 3) if (idx % 7 == 5) else None
        return materialize_training_task_from_spec(
            self._gen,
            {
                "idx": idx,
                "base_seed": 777,
                "use_synth": use_synth,
                "override_bugs": None,
                "shifted_voi": shifted_voi,
                "tool_alias_family": alias_fam,
            },
        )

    def notify_all_failed_degenerate(self, task: Any) -> None:
        subsets = task.metadata.get("curriculum_backoff_subsets") or []
        if subsets:
            chosen = self._rng.choice(subsets)
            orig_idx = int(task.metadata.get("_sampler_idx", self._cursor))
            orig_synth = bool(task.metadata.get("_sampler_use_synth", orig_idx % 2 == 1))
            orig_voi = bool(task.metadata.get("_sampler_shifted_voi", False))
            orig_alias = task.metadata.get("_sampler_tool_alias_family")
            self._backoff_queue.append((orig_idx, list(chosen), orig_synth, orig_voi, orig_alias))
            self.backoff_enqueued += 1


def _rollout_group_batched_on_gpu(
    model: Any,
    tokenizer: Any,
    task: Any,
    *,
    group_size: int = 4,
    short_circuit_gate4_on_fail: bool = True,
    max_seq_len: int = 16384,
    max_new_per_turn: int = DEFAULT_MAX_NEW_PER_TURN,
    temperature: float = 0.8,
) -> List[Dict[str, Any]]:
    """Run all `G` rollouts for one task in parallel batched `generate()` calls, then compute exact on-policy `logp_old`."""
    import torch
    import torch.nn.functional as F
    from colab.sft_coldstart import TrainingToolAliasWrapper
    from env import InvariantPatchEnv
    from eval_api_frontier import build_cli_system_prompt, parse_cli_tool_call
    from rl_foundry.adapters import to_openai_tools

    device = next(model.parameters()).device
    stop_ids = resolve_stop_token_ids(tokenizer)
    eos_id = tokenizer.eos_token_id if tokenizer.eos_token_id is not None else (stop_ids[0] if stop_ids else None)
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else eos_id
    eff_temp = max(1e-4, float(temperature))
    ctx_cap = max_seq_len - 1024
    alias_fam = task.metadata.get("_sampler_tool_alias_family")

    base_envs = [InvariantPatchEnv(short_circuit_gate4_on_fail=short_circuit_gate4_on_fail) for _ in range(group_size)]
    states: List[Dict[str, Any]] = []
    try:
        for b_e in base_envs:
            active_e: Any = TrainingToolAliasWrapper(b_e, family_index=int(alias_fam)) if alias_fam is not None else b_e
            obs0 = active_e.reset(task)
            sys_p = build_cli_system_prompt(to_openai_tools(active_e))
            msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": obs0}]
            init_ids = apply_chat_ids(tokenizer, msgs, add_generation_prompt=True)
            states.append({
                "env": active_e,
                "base_env": b_e,
                "cur_ids": list(init_ids),
                "env_mask": [0] * len(init_ids),
                "out_tok_count": 0,
                "context_capped": False,
                "last_res": None,
                "consecutive_invalid": 0,
                "done": False,
            })

        model.eval()
        stop_set = set(stop_ids)
        for _ in range(task.max_steps + 1):
            active = [st for st in states if not st["done"] and (ctx_cap - len(st["cur_ids"])) >= 64]
            for st in states:
                if not st["done"] and (ctx_cap - len(st["cur_ids"])) < 64:
                    st["context_capped"] = True
                    st["done"] = True
            if not active:
                break

            max_len = max(len(st["cur_ids"]) for st in active)
            allow_new = min(max_new_per_turn, max(64, ctx_cap - max_len))
            batch_ids = []
            batch_attn = []
            for st in active:
                pad_n = max_len - len(st["cur_ids"])
                batch_ids.append([pad_id] * pad_n + st["cur_ids"])
                batch_attn.append([0] * pad_n + [1] * len(st["cur_ids"]))

            inp_t = torch.tensor(batch_ids, dtype=torch.long, device=device)
            attn_t = torch.tensor(batch_attn, dtype=torch.long, device=device)
            with torch.no_grad():
                gen_out = model.generate(
                    input_ids=inp_t,
                    attention_mask=attn_t,
                    max_new_tokens=allow_new,
                    do_sample=True,
                    temperature=eff_temp,
                    top_p=1.0,
                    top_k=0,
                    eos_token_id=stop_ids if stop_ids else eos_id,
                    pad_token_id=pad_id,
                    return_dict_in_generate=True,
                    output_scores=False,
                )

            seqs = gen_out.sequences.tolist()
            for st, seq in zip(active, seqs):
                raw_span = seq[max_len:]
                gen_span: List[int] = []
                for tid in raw_span:
                    gen_span.append(int(tid))
                    if int(tid) in stop_set:
                        break
                if not gen_span:
                    st["done"] = True
                    continue

                st["cur_ids"].extend(gen_span)
                st["env_mask"].extend([1] * len(gen_span))
                st["out_tok_count"] += len(gen_span)

                if eos_id is not None and gen_span[-1] not in stop_set:
                    st["cur_ids"].append(int(eos_id))
                    st["env_mask"].append(0)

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
                if len(st["cur_ids"]) + len(sfx_ids) >= max_seq_len - 128:
                    st["context_capped"] = True
                    st["done"] = True
                    continue
                st["cur_ids"].extend(sfx_ids)
                st["env_mask"].extend([0] * len(sfx_ids))

        backbone = model.base_model.model.model if hasattr(model.base_model.model, "model") else model.get_base_model().model
        lm_head = model.get_output_embeddings()
        results: List[Dict[str, Any]] = []
        for st in states:
            b_e = st["base_env"]
            last_res = st["last_res"]
            if last_res is None or not (last_res.terminated or last_res.truncated):
                b_e.was_truncated = True
                bd = b_e._verifier.verify(b_e)
            else:
                bd = last_res.breakdown

            ids = st["cur_ids"]
            mask = st["env_mask"]
            logp_old_full = [0.0] * len(ids)
            if len(ids) > 1 and any(mask[1:]):
                full_t = torch.tensor([ids], dtype=torch.long, device=device)
                with torch.no_grad():
                    h_all = backbone(input_ids=full_t[:, :-1], use_cache=False)[0]
                    seq_l = full_t.shape[1] - 1
                    for s in range(0, seq_l, 128):
                        e_pos = min(seq_l, s + 128)
                        if not any(mask[s + 1 : e_pos + 1]):
                            continue
                        c_logits = lm_head(h_all[:, s:e_pos, :]).float() / eff_temp
                        c_lp = F.log_softmax(c_logits, dim=-1)
                        c_tgt = full_t[:, s + 1 : e_pos + 1]
                        c_vals = c_lp.gather(-1, c_tgt.unsqueeze(-1)).squeeze(-1)[0].tolist()
                        for off, val in enumerate(c_vals):
                            if mask[s + 1 + off]:
                                logp_old_full[s + 1 + off] = float(val)

            ver = dict(b_e.last_verification_detail)
            gates = ver.get("gates") or {}
            results.append({
                "input_ids": ids,
                "env_mask": mask,
                "logp_old": logp_old_full,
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
        return results
    finally:
        for b_e in base_envs:
            b_e.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Stage-2 Online Multi-Turn Dr.GRPO for InvariantPatch-RL (V2)")
    parser.add_argument("--sft-model", default=os.environ.get("SFT_MODEL_DIR", "/content/invpatch_sft_merged"))
    parser.add_argument("--arm", choices=list(VALID_ARMS), default="arm4_5gate_full")
    parser.add_argument("--steps", type=int, default=40, help="Target non-degenerate optimizer steps")
    parser.add_argument("--max-outer-iters", type=int, default=0, help="Hard cap on outer rollout iterations (0 => ceil(steps * 1.5))")
    parser.add_argument("--strict-rollout-budget", action="store_true", help="Execute exact max-outer-iters rollout batches for compute-matched causal ablations")
    parser.add_argument("--anneal-horizon", type=int, default=0, help="Linear progress annealing horizon (0 => max(24, int(steps * 0.75)))")
    parser.add_argument("--prompts-per-step", type=int, default=4)
    parser.add_argument("--group-size", type=int, default=4)
    parser.add_argument("--max-seq-length", type=int, default=16384)
    parser.add_argument("--max-new-per-turn", type=int, default=DEFAULT_MAX_NEW_PER_TURN)
    parser.add_argument("--n-norm", type=float, default=1200.0)
    parser.add_argument("--beta-kl", type=float, default=0.015)
    parser.add_argument("--lr", type=float, default=1.0e-5)
    parser.add_argument("--seed", type=int, default=101)
    parser.add_argument("--rollout-backend", choices=["transformers", "vllm"], default="vllm")
    parser.add_argument("--vllm-gpu-util", type=float, default=0.88)
    parser.add_argument("--output-dir", default="/content/invpatch_rl_merged")
    parser.add_argument("--hf-staging-repo", default=os.environ.get("HF_RL_STAGING_REPO", ""))
    parser.add_argument("--summary-json", default="/content/train_grpo_summary.json")
    args = parser.parse_args(argv)

    bootstrap_repo()
    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    from env import InvariantPatchEnv
    from generator import InvariantPatchGenerator

    gen = InvariantPatchGenerator()
    sampler = BugLatticeCurriculumSampler(gen, seed=args.seed)
    anneal_h = args.anneal_horizon if args.anneal_horizon > 0 else max(24, int(round(args.steps * 0.75)))
    max_outer = args.max_outer_iters if args.max_outer_iters > 0 else int(math.ceil(args.steps * 1.5))

    if dry_run:
        mock_group = [
            {"y_5gate": 0.0, "i_public": 1, "hard_violation": 0, "explicit_finish": True, "s_policy": 1.0, "s_eff": 0.8, "output_tokens": 1100, "r_env": 0.012},
            {"y_5gate": 1.0, "i_public": 1, "hard_violation": 0, "explicit_finish": True, "s_policy": 1.0, "s_eff": 0.9, "output_tokens": 1300, "r_env": 0.990},
            {"y_5gate": 0.0, "i_public": 0, "hard_violation": 0, "explicit_finish": True, "s_policy": 0.9, "s_eff": 0.7, "output_tokens": 1500, "r_env": 0.000},
            {"y_5gate": 1.0, "i_public": 1, "hard_violation": 0, "explicit_finish": True, "s_policy": 0.85, "s_eff": 0.75, "output_tokens": 2500, "r_env": 0.952},
        ]
        advs, meta = compute_group_advantages(mock_group, arm=args.arm, step_t=10, anneal_horizon=anneal_h)
        t_sample = sampler.next_task()
        sampler.notify_all_failed_degenerate(t_sample)
        summary = {
            "dry_run": True,
            "recipe_version": "v2_hardened",
            "arm": args.arm,
            "seed": args.seed,
            "lora_dropout": 0.0,
            "max_new_per_turn": args.max_new_per_turn,
            "sample_advantages": advs,
            "advantage_sum": round(sum(advs), 6),
            "meta": meta,
            "backoff_enqueued": sampler.backoff_enqueued,
        }
        Path(args.summary_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary_json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))
        return 0

    import gc
    import subprocess
    import torch
    import torch.nn.functional as F
    from huggingface_hub import HfApi
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    try:
        import fla  # noqa: F401
        fla_ok = True
    except Exception:
        fla_ok = False
    print(f"[grpo:{args.arm}:seed={args.seed}] flash-linear-attention (fla) Triton kernel available: {fla_ok}", flush=True)

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    tokenizer = AutoTokenizer.from_pretrained(args.sft_model, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.sft_model, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=True
    )
    try:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    except TypeError:
        model.gradient_checkpointing_enable()

    # CRITICAL (`Astra §5.3` / `Fable §5.2`): `lora_dropout = 0.0` for exact step-0 logprob parity!
    rl_lora = LoraConfig(
        r=32, lora_alpha=64, lora_dropout=0.0, bias="none", task_type="CAUSAL_LM", target_modules=LORA_TARGETS
    )
    model = get_peft_model(model, rl_lora)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=0.0)

    # Pre-flight Step-0 Train-vs-Eval Dropout Parity Gate (`|logp_train - logp_eval| < 5e-3`)
    rollout_temp = 0.8
    chk_ids = tokenizer.encode("Verify step-0 parity on Qwen3.5 hybrid backbone.", return_tensors="pt").to(device)
    model.eval()
    with torch.no_grad():
        lp_ev = F.log_softmax(model(input_ids=chk_ids[:, :-1], use_cache=False).logits.float() / rollout_temp, dim=-1)
    model.train()
    with torch.no_grad():
        lp_tr = F.log_softmax(model(input_ids=chk_ids[:, :-1], use_cache=False).logits.float() / rollout_temp, dim=-1)
    tgt_chk = chk_ids[:, 1:].unsqueeze(-1)
    step0_mae = float((lp_tr.gather(-1, tgt_chk) - lp_ev.gather(-1, tgt_chk)).abs().max().item())
    del chk_ids, lp_ev, lp_tr, tgt_chk
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    if step0_mae >= 5e-3:
        raise RuntimeError(f"Step-0 train-vs-eval logprob parity gate failed: max_diff={step0_mae} >= 5e-3")
    print(
        f"[grpo:{args.arm}:seed={args.seed}] Step-0 dropout parity verified (max_diff={step0_mae:.2e}) | "
        f"target_steps={args.steps} max_outer={max_outer} strict_budget={args.strict_rollout_budget} max_new={args.max_new_per_turn}",
        flush=True,
    )

    backbone = model.base_model.model.model if hasattr(model.base_model.model, "model") else model.get_base_model().model
    lm_head = model.get_output_embeddings()

    env = InvariantPatchEnv(short_circuit_gate4_on_fail=(args.arm == "arm3_5gate_binary"))
    history_log: List[Dict[str, Any]] = []
    all_failed_grad_groups = 0
    actual_opt_steps = 0
    total_rollouts_executed = 0
    step0_vllm_sampled_mae: Optional[float] = None
    step0_vllm_sampled_max_diff: Optional[float] = None
    force_pytorch_logp_recompute = False
    logp_old_mode = "vllm_processed_sampled"

    def _move_opt(opt: Any, target_dev: Any) -> None:
        for st in opt.state.values():
            for k, v in st.items():
                if torch.is_tensor(v):
                    st[k] = v.to(target_dev)

    def _fill_onpolicy_logp_old(rolls: List[Dict[str, Any]]) -> None:
        model.eval()
        for r in rolls:
            ids = r["input_ids"]
            mask = r["env_mask"]
            lp_full = [0.0] * len(ids)
            if len(ids) > 1 and any(mask[1:]):
                full_t = torch.tensor([ids], dtype=torch.long, device=device)
                with torch.no_grad():
                    h_all = backbone(input_ids=full_t[:, :-1], use_cache=False)[0]
                    seq_l = full_t.shape[1] - 1
                    for s in range(0, seq_l, 128):
                        e_pos = min(seq_l, s + 128)
                        if not any(mask[s + 1 : e_pos + 1]):
                            continue
                        c_logits = lm_head(h_all[:, s:e_pos, :]).float() / rollout_temp
                        c_lp = F.log_softmax(c_logits, dim=-1)
                        c_tgt = full_t[:, s + 1 : e_pos + 1]
                        c_vals = c_lp.gather(-1, c_tgt.unsqueeze(-1)).squeeze(-1)[0].tolist()
                        for off, val in enumerate(c_vals):
                            if mask[s + 1 + off]:
                                lp_full[s + 1 + off] = float(val)
            r["logp_old"] = lp_full

    def _measure_vllm_vs_pytorch_sampled_parity(roll: Dict[str, Any]) -> Tuple[float, float]:
        ids = roll["input_ids"]
        mask = roll["env_mask"]
        vllm_lp = roll["logp_old"]
        if len(ids) <= 1 or not any(mask[1:]):
            return 0.0, 0.0
        full_t = torch.tensor([ids], dtype=torch.long, device=device)
        diffs: List[float] = []
        model.eval()
        with torch.no_grad():
            h_all = backbone(input_ids=full_t[:, :-1], use_cache=False)[0]
            seq_l = full_t.shape[1] - 1
            for s in range(0, seq_l, 128):
                e_pos = min(seq_l, s + 128)
                if not any(mask[s + 1 : e_pos + 1]):
                    continue
                c_logits = lm_head(h_all[:, s:e_pos, :]).float() / rollout_temp
                c_lp = F.log_softmax(c_logits, dim=-1)
                c_tgt = full_t[:, s + 1 : e_pos + 1]
                c_vals = c_lp.gather(-1, c_tgt.unsqueeze(-1)).squeeze(-1)[0].tolist()
                for off, val in enumerate(c_vals):
                    pos = s + 1 + off
                    if mask[pos]:
                        diffs.append(abs(float(val) - float(vllm_lp[pos])))
        del full_t, h_all
        if not diffs:
            return 0.0, 0.0
        return round(sum(diffs) / len(diffs), 6), round(max(diffs), 6)

    def _should_trigger_arm_backoff(g_meta: Dict[str, Any]) -> bool:
        # Arm-isolated curriculum trigger (Astra P1-14): binary arms NEVER peek at full 5-gate `r_span`!
        if args.arm in ("arm2_public_only", "arm3_5gate_binary"):
            return bool(g_meta.get("arm_all_zero", False))
        return bool(g_meta["all_failed"] and float(g_meta.get("r_span", 0.0)) < 1e-4)

    def _backward_single_rollout(roll: Dict[str, Any], adv_val: float, denom_s: float) -> float:
        ids = roll["input_ids"]
        mask = roll["env_mask"]
        lp_old = roll["logp_old"]

        inp = torch.tensor([ids[:-1]], dtype=torch.long, device=device)
        tgt = torch.tensor([ids[1:]], dtype=torch.long, device=device)
        msk = torch.tensor([mask[1:]], dtype=torch.float32, device=device)
        old_t = torch.tensor([lp_old[1:]], dtype=torch.float32, device=device)

        if float(msk.sum().item()) == 0.0:
            return 0.0

        with torch.no_grad(), model.disable_adapter():
            ref_hidden = backbone(input_ids=inp, use_cache=False)[0]
            seq_l = inp.shape[1]
            ref_lps_chunks = []
            for s in range(0, seq_l, 128):
                e = min(seq_l, s + 128)
                c_lp = F.log_softmax(lm_head(ref_hidden[:, s:e, :]).float() / rollout_temp, dim=-1)
                ref_lps_chunks.append(c_lp.gather(-1, tgt[:, s:e].unsqueeze(-1)).squeeze(-1))
            ref_lp_t = torch.cat(ref_lps_chunks, dim=1)
            del ref_hidden, ref_lps_chunks

        pol_hidden = backbone(input_ids=inp, use_cache=False)[0]
        seq_l = inp.shape[1]
        beta_kl_f = float(args.beta_kl)

        def _grpo_chunk_loss(
            c_h: torch.Tensor,
            c_tgt: torch.Tensor,
            c_old_lp: torch.Tensor,
            c_ref_lp: torch.Tensor,
            c_mask: torch.Tensor,
        ) -> torch.Tensor:
            c_lp = F.log_softmax(lm_head(c_h).float() / rollout_temp, dim=-1)
            pol_tok_lp = c_lp.gather(-1, c_tgt.unsqueeze(-1)).squeeze(-1)
            log_ratio = torch.clamp(pol_tok_lp - c_old_lp, -10.0, 10.0)
            ratio = torch.exp(log_ratio)
            clipped = torch.clamp(ratio, 0.80, 1.28)
            surr = torch.minimum(ratio * adv_val, clipped * adv_val)
            diff_ref = torch.clamp(c_ref_lp - pol_tok_lp, -10.0, 10.0)
            kl_tok = torch.exp(diff_ref) - diff_ref - 1.0
            return ((-surr + beta_kl_f * kl_tok) * c_mask).sum() / denom_s

        roll_loss = torch.zeros((), device=device, dtype=torch.float32)
        for s in range(0, seq_l, 128):
            e = min(seq_l, s + 128)
            c_msk = msk[:, s:e]
            if float(c_msk.sum().item()) == 0.0:
                continue
            roll_loss = roll_loss + torch.utils.checkpoint.checkpoint(
                _grpo_chunk_loss,
                pol_hidden[:, s:e, :],
                tgt[:, s:e],
                old_t[:, s:e],
                ref_lp_t[:, s:e],
                c_msk,
                use_reentrant=False,
            )

        roll_loss.backward()
        val = float(roll_loss.item())
        del inp, tgt, msk, old_t, ref_lp_t, pol_hidden, roll_loss
        return val

    cur_vllm_policy = str(args.sft_model)
    live_adapter_dir = Path(f"/content/grpo_live_adapter_{args.arm}_s{args.seed}")
    live_merged_dir = Path(f"/content/grpo_live_merged_{args.arm}_s{args.seed}")
    worker_script = Path(__file__).resolve().parent / "vllm_rollout_worker.py"

    iter_t = 0
    try:
        while (iter_t < max_outer) if args.strict_rollout_budget else (actual_opt_steps < args.steps and iter_t < max_outer):
            iter_t += 1
            t_step0 = time.perf_counter()
            active_groups: List[Tuple[List[Dict[str, Any]], List[float], Dict[str, Any]]] = []
            attempts = 0
            max_attempts = int(math.ceil(args.prompts_per_step * 2.0))

            if args.rollout_backend == "vllm":
                sc_g4 = (actual_opt_steps >= anneal_h or args.arm != "arm4_5gate_full")
                batch_tasks = [sampler.next_task() for _ in range(args.prompts_per_step)]
                attempts = len(batch_tasks)
                total_rollouts_executed += attempts * int(args.group_size)
                task_specs = [
                    {
                        "idx": int(t.metadata.get("_sampler_idx", 0)),
                        "base_seed": 777,
                        "use_synth": bool(t.metadata.get("_sampler_use_synth", False)),
                        "override_bugs": t.metadata.get("_sampler_override_bugs"),
                        "shifted_voi": bool(t.metadata.get("_sampler_shifted_voi", False)),
                        "tool_alias_family": t.metadata.get("_sampler_tool_alias_family"),
                    }
                    for t in batch_tasks
                ]
                tasks_json = Path(f"/content/vllm_tasks_{args.arm}_s{args.seed}.json")
                rolls_json = Path(f"/content/vllm_rolls_{args.arm}_s{args.seed}.json")
                tasks_json.write_text(json.dumps(task_specs), encoding="utf-8")

                model.to("cpu")
                _move_opt(optimizer, "cpu")
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

                t_grp0 = time.perf_counter()
                w_cmd = [
                    sys.executable,
                    str(worker_script),
                    "--model-path",
                    cur_vllm_policy,
                    "--tasks-json",
                    str(tasks_json),
                    "--output-json",
                    str(rolls_json),
                    "--group-size",
                    str(args.group_size),
                    "--max-seq-len",
                    str(args.max_seq_length),
                    "--max-new-per-turn",
                    str(args.max_new_per_turn),
                    "--temperature",
                    str(rollout_temp),
                    "--seed",
                    str(args.seed * 1000 + iter_t),
                    "--short-circuit-gate4",
                    "1" if sc_g4 else "0",
                    "--gpu-memory-utilization",
                    str(args.vllm_gpu_util),
                ]
                subprocess.run(w_cmd, check=True)
                grp_dt = time.perf_counter() - t_grp0

                model.to(device)
                _move_opt(optimizer, device)
                payload = json.loads(rolls_json.read_text(encoding="utf-8"))
                for t_i, (task, group_rolls) in enumerate(zip(batch_tasks, payload["groups"])):
                    valid_rolls = [r for r in group_rolls if r.get("infra_ok", True)]
                    if len(valid_rolls) < 2:
                        continue
                    advs, g_meta = compute_group_advantages(
                        valid_rolls, arm=args.arm, step_t=actual_opt_steps, anneal_horizon=anneal_h
                    )
                    ys_str = ",".join(f"{r['y_5gate']:.0f}" for r in valid_rolls)
                    pubs_str = ",".join(f"{r['i_public']}" for r in valid_rolls)
                    print(
                        f"[grpo-vllm] iter={iter_t}/{max_outer} opt={actual_opt_steps}/{args.steps} "
                        f"p={t_i + 1}/{len(batch_tasks)} {task.task_id} "
                        f"Y5=[{ys_str}] Ypub=[{pubs_str}] span={g_meta.get('r_span', 0.0):.3f} "
                        f"deg={g_meta['degenerate']} dt={grp_dt:.1f}s",
                        flush=True,
                    )
                    if _should_trigger_arm_backoff(g_meta):
                        sampler.notify_all_failed_degenerate(task)
                        if g_meta["degenerate"]:
                            continue
                    if g_meta["degenerate"]:
                        continue
                    needs_recompute = force_pytorch_logp_recompute or any(
                        r.get("logp_source") != "vllm_sampled" or len(r.get("logp_old") or ()) != len(r["input_ids"])
                        for r in valid_rolls
                    )
                    if not needs_recompute and step0_vllm_sampled_mae is None and actual_opt_steps == 0:
                        mae_v, max_v = _measure_vllm_vs_pytorch_sampled_parity(valid_rolls[0])
                        step0_vllm_sampled_mae = mae_v
                        step0_vllm_sampled_max_diff = max_v
                        if mae_v > 0.05 or max_v > 0.25:
                            # Fable P0 safeguard: vLLM engine returned T=1.0 raw_logprobs instead of T=0.8 processed_logprobs
                            force_pytorch_logp_recompute = True
                            needs_recompute = True
                            logp_old_mode = "pytorch_t08_recomputed_fallback"
                            print(
                                f"[grpo:{args.arm}:s={args.seed}] Step-0 vLLM logprob temperature drift detected "
                                f"(MAE={mae_v:.4f}, max_diff={max_v:.4f}) -> enforcing exact T={rollout_temp} PyTorch logp_old recompute!",
                                flush=True,
                            )
                        else:
                            print(
                                f"[grpo:{args.arm}:s={args.seed}] Step-0 vLLM-vs-PyTorch T={rollout_temp} sampled logprob parity PASS: "
                                f"MAE={mae_v:.4f} max_diff={max_v:.4f} (retained exact vLLM processed logp_old)",
                                flush=True,
                            )
                    if needs_recompute:
                        _fill_onpolicy_logp_old(valid_rolls)
                    active_groups.append((valid_rolls, advs, g_meta))
            else:
                while len(active_groups) < args.prompts_per_step and attempts < max_attempts:
                    attempts += 1
                    total_rollouts_executed += int(args.group_size)
                    task = sampler.next_task()
                    sc_g4 = (actual_opt_steps >= anneal_h or args.arm != "arm4_5gate_full")
                    t_grp0 = time.perf_counter()
                    group_rolls = _rollout_group_batched_on_gpu(
                        model,
                        tokenizer,
                        task,
                        group_size=args.group_size,
                        short_circuit_gate4_on_fail=sc_g4,
                        max_seq_len=args.max_seq_length,
                        max_new_per_turn=args.max_new_per_turn,
                        temperature=rollout_temp,
                    )
                    grp_dt = time.perf_counter() - t_grp0
                    valid_rolls = [r for r in group_rolls if r.get("infra_ok", True)]
                    if len(valid_rolls) < 2:
                        continue
                    advs, g_meta = compute_group_advantages(
                        valid_rolls, arm=args.arm, step_t=actual_opt_steps, anneal_horizon=anneal_h
                    )
                    ys_str = ",".join(f"{r['y_5gate']:.0f}" for r in valid_rolls)
                    print(
                        f"[grpo-group] iter={iter_t} att={attempts} {task.task_id} Y=[{ys_str}] "
                        f"span={g_meta.get('r_span', 0.0):.3f} deg={g_meta['degenerate']} dt={grp_dt:.1f}s",
                        flush=True,
                    )
                    if _should_trigger_arm_backoff(g_meta):
                        sampler.notify_all_failed_degenerate(task)
                        if g_meta["degenerate"]:
                            continue
                    if g_meta["degenerate"]:
                        continue
                    active_groups.append((valid_rolls, advs, g_meta))

            if not active_groups:
                print(
                    f"[grpo:{args.arm}:s={args.seed}] iter={iter_t}/{max_outer} all groups degenerate — skipping grad step",
                    flush=True,
                )
                continue

            model.train()
            optimizer.zero_grad(set_to_none=True)
            denom_scale = float(sum(len(gr) for gr, _, _ in active_groups) * args.n_norm)
            step_loss_val = 0.0
            step_y_sum = 0.0
            step_roll_cnt = 0

            for group_rolls, advs, g_meta in active_groups:
                if g_meta["all_failed"]:
                    all_failed_grad_groups += 1
                for roll, adv in zip(group_rolls, advs):
                    step_y_sum += float(roll["y_5gate"])
                    step_roll_cnt += 1
                    if abs(adv) < 1e-8 and args.beta_kl <= 0.0:
                        continue
                    step_loss_val += _backward_single_rollout(roll, float(adv), denom_scale)

            actual_opt_steps += 1
            step_t = actual_opt_steps
            sched_horizon = max_outer if args.strict_rollout_budget else max(1, args.steps)
            sched_pos = iter_t if args.strict_rollout_budget else step_t
            lr_mult = 0.25 + 0.75 * 0.5 * (1.0 + math.cos(math.pi * min(1.0, sched_pos / float(max(1, sched_horizon)))))
            for pg in optimizer.param_groups:
                pg["lr"] = args.lr * lr_mult
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)

            keep_looping = (iter_t < max_outer) if args.strict_rollout_budget else (actual_opt_steps < args.steps and iter_t < max_outer)
            if args.rollout_backend == "vllm" and keep_looping:
                live_adapter_dir.mkdir(parents=True, exist_ok=True)
                model.save_pretrained(live_adapter_dir)
                cpu_base = AutoModelForCausalLM.from_pretrained(
                    args.sft_model, torch_dtype=torch.bfloat16, device_map="cpu", trust_remote_code=True
                )
                cpu_merged = PeftModel.from_pretrained(cpu_base, live_adapter_dir).merge_and_unload()
                if live_merged_dir.exists():
                    shutil.rmtree(live_merged_dir)
                live_merged_dir.mkdir(parents=True, exist_ok=True)
                cpu_merged.save_pretrained(live_merged_dir, safe_serialization=True)
                tokenizer.save_pretrained(live_merged_dir)
                del cpu_merged, cpu_base
                gc.collect()
                cur_vllm_policy = str(live_merged_dir)

            mean_y5 = round(step_y_sum / max(1, step_roll_cnt), 4)
            dt = round(time.perf_counter() - t_step0, 2)
            rec = {
                "step": step_t,
                "outer_iter": iter_t,
                "loss": round(step_loss_val, 5),
                "lr": round(args.lr * lr_mult, 8),
                "mean_5gate_y": mean_y5,
                "active_groups": len(active_groups),
                "attempts": attempts,
                "total_rollouts": total_rollouts_executed,
                "backoff_sampled": sampler.backoff_sampled,
                "sec": dt,
            }
            history_log.append(rec)
            print(
                f"[grpo:{args.arm}:s={args.seed}] opt_step {step_t}/{args.steps} (iter {iter_t}/{max_outer}) "
                f"Y_5gate={mean_y5:.2%} loss={step_loss_val:.4f} groups={len(active_groups)}/{attempts} ({dt}s)",
                flush=True,
            )
    finally:
        env.close()
        for tmp_d in (live_adapter_dir, live_merged_dir):
            if tmp_d.exists():
                shutil.rmtree(tmp_d, ignore_errors=True)

    print(f"[grpo:{args.arm}:s={args.seed}] Merging Stage-2 RL LoRA into BF16 weights...", flush=True)
    merged_rl = model.merge_and_unload()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    merged_rl.save_pretrained(out_dir, safe_serialization=True, max_shard_size="4GB")
    tokenizer.save_pretrained(out_dir)

    hf_token = (os.environ.get("HF_TOKEN") or "").strip()
    if args.hf_staging_repo and hf_token:
        api = HfApi(token=hf_token)
        api.create_repo(repo_id=args.hf_staging_repo, repo_type="model", private=True, exist_ok=True)
        for attempt in range(3):
            try:
                api.upload_folder(
                    repo_id=args.hf_staging_repo,
                    folder_path=str(out_dir),
                    repo_type="model",
                    commit_message=f"Stage-2 V2.1 Dr.GRPO {args.arm} seed={args.seed}",
                )
                print(f"[grpo] Pushed merged BF16 RL model to PRIVATE repo {args.hf_staging_repo}", flush=True)
                break
            except Exception as exc:
                print(f"[grpo] HF upload attempt {attempt + 1}/3 warning: {exc}", flush=True)
                if attempt == 2:
                    print("[grpo] Proceeding with local merged checkpoint after 3 HF upload attempts.", flush=True)
                else:
                    time.sleep(5.0 * (attempt + 1))

    summary = {
        "dry_run": False,
        "recipe_version": "v2_1_hardened",
        "fla_triton_active": fla_ok,
        "sft_model": args.sft_model,
        "arm": args.arm,
        "seed": args.seed,
        "steps_requested": args.steps,
        "strict_rollout_budget": bool(args.strict_rollout_budget),
        "max_outer_iters": max_outer,
        "outer_iters_executed": iter_t,
        "actual_optimizer_steps": actual_opt_steps,
        "total_rollouts_executed": total_rollouts_executed,
        "all_failed_grad_groups": all_failed_grad_groups,
        "max_new_per_turn": args.max_new_per_turn,
        "lora_dropout": 0.0,
        "step0_dropout_max_diff": step0_mae,
        "step0_vllm_sampled_mae": step0_vllm_sampled_mae,
        "step0_vllm_sampled_max_diff": step0_vllm_sampled_max_diff,
        "logp_old_mode": logp_old_mode,
        "backoff_enqueued": sampler.backoff_enqueued,
        "backoff_sampled": sampler.backoff_sampled,
        "hf_staging_repo": args.hf_staging_repo,
        "private_staging": True,
        "history_tail": history_log[-15:],
    }
    Path(args.summary_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary_json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
