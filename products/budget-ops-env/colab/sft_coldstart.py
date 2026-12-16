"""Stage 1 Calibrated Multi-Turn SFT Cold-Start for BudgetOps-RL v1.0.0.

Key guarantees:
- Pure-Python importable & offline-testable (`DRY_RUN=1` requires zero torch/transformers).
- Strict assistant-only loss masking via `build_assistant_only_labels(...)`: every system,
  user, and `<tool_response>` token receives label `-100` so the model never learns to
  predict simulator outputs.
- Smart Qwen3.5 / Qwen3 loader (`load_model_and_tokenizer`) that uses `AutoModelForCausalLM`
  and falls back cleanly to `AutoModelForMultimodalLM` when required by Qwen3.5 configs,
  while always clearing sampling fields on `generation_config` for warning-free greedy eval.
- Native BF16 + LoRA (`r=32, alpha=64, dropout=0.05` across all linear projections) +
  gradient checkpointing (zero `bitsandbytes`, CUDA 13.0 safe).

Workflow on Colab (A100/L4):
    python tools/foundry.py pack-colab budget-ops-env
    colab upload -s budgetops-sft "$env:TEMP\\rl-foundry-budget-ops-env.zip" /content/rl-foundry-budget-ops-env.zip
    colab install -s budgetops-sft -r products/budget-ops-env/colab/requirements.txt
    colab exec -s budgetops-sft -f products/budget-ops-env/colab/sft_coldstart.py --timeout 0 \\
        --env DRY_RUN=0 --env BASE_MODEL=Qwen/Qwen3.5-9B --env SFT_TASKS=500 \\
        --env HF_TOKEN=$env:HF_TOKEN --env HF_STAGING_REPO=your-org-staging/budgetops-qwen35-9b-sft
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import sys
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_BASE_MODEL = "Qwen/Qwen3.5-9B"
DEFAULT_MAX_SEQ_LENGTH = 8192
_COST_SUFFIX_RE = re.compile(r"\s*\(cost=([^)]+)\)\s*$")
DEFAULT_LORA_TARGET_MODULES = [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
]


def _resolve_paths() -> Tuple[Path, Path, Path]:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-budget-ops-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_bundle"))
    default_out = os.environ.get("EVAL_OUTPUT", "/content/sft_dryrun_summary.json")
    return bundle_zip, bundle_dir, Path(default_out)


def bootstrap_repo() -> Path:
    """Unpack uploaded Colab zip bundle or locate local repository checkout."""
    bundle_zip, bundle_dir, _ = _resolve_paths()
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

    raise FileNotFoundError(
        f"Missing {bundle_zip} and no local .foundry-root found. "
        "Run `python tools/foundry.py pack-colab budget-ops-env` and upload the bundle first."
    )


def _apply_chat(tokenizer: Any, messages: Sequence[Dict[str, str]], add_generation_prompt: bool) -> str:
    """Apply tokenizer chat template with native `enable_thinking=True` (fallback if unsupported)."""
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


def _format_compact_tool_line(tool_item: Dict[str, Any]) -> str:
    """Format an OpenAI tool schema entry into a single compact prompt line."""
    fn = tool_item.get("function", tool_item) if isinstance(tool_item, dict) else {}
    name = str(fn.get("name", "")).strip()
    raw_desc = " ".join(str(fn.get("description", "")).split())
    cost_match = _COST_SUFFIX_RE.search(raw_desc)
    if cost_match:
        cost_str = cost_match.group(1).strip()
        desc = raw_desc[: cost_match.start()].strip()
    else:
        cost_str = str(fn.get("cost", "0.0"))
        desc = raw_desc

    # Keep first sentence for compactness while surfacing nested params & primary enums
    if ". " in desc:
        desc = desc.split(". ", 1)[0].strip() + "."
    if len(desc) > 68:
        desc = desc[:65].rsplit(" ", 1)[0].rstrip(",;:") + "..."

    params_obj = fn.get("parameters", {}) if isinstance(fn.get("parameters"), dict) else {}
    props = params_obj.get("properties", {}) if isinstance(params_obj.get("properties"), dict) else {}
    required = set(params_obj.get("required", []) or [])
    arg_parts: List[str] = []
    for pname, pspec in props.items():
        opt = "" if pname in required else "?"
        enum_vals = pspec.get("enum") if isinstance(pspec, dict) else None
        sub_props = pspec.get("properties") if isinstance(pspec, dict) else None
        if enum_vals and not (pname in ("fix", "recommended_fix") and "params" not in props):
            arg_parts.append(f"{pname}{opt}[{'|'.join(str(v) for v in enum_vals)}]")
        elif isinstance(sub_props, dict) and sub_props:
            arg_parts.append(f"{pname}{opt}{{{'|'.join(str(k) for k in sub_props.keys())}}}")
        else:
            arg_parts.append(f"{pname}{opt}")
    args_str = ", ".join(arg_parts) if arg_parts else "none"
    return f"- {name} (cost={cost_str}): {desc} | args: {args_str}"


def build_system_prompt(tools_schema: Sequence[Dict[str, Any]]) -> str:
    """Construct compact canonical BudgetOps-RL system prompt dynamically from current tool specs.

    Uses native `<think>...</think>` reasoning tags (preserved across multi-turn `<tool_response>`
    steps by Qwen3.5 `chat_template.jinja` with `enable_thinking=True`) and a compact tool table (<= 2,200 chars).
    """
    header = (
        "You are an SRE & FinOps incident agent. Isolate the upstream root cause, obey runbook/approval "
        "rules, escalate during Change Freezes (never mutate), minimize credits/turns, and verify health post-fix.\n"
        'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
        "Tools (live costs):"
    )
    tool_lines = [_format_compact_tool_line(item) for item in tools_schema]
    return header + "\n" + "\n".join(tool_lines)


def build_assistant_only_labels(
    input_ids: Sequence[int],
    assistant_spans: Sequence[Tuple[int, int]],
    ignore_index: int = -100,
) -> List[int]:
    """Mask all non-assistant tokens (`system`, `user`, `<tool_response>`) with `ignore_index`.

    Args:
        input_ids: Full tokenized multi-turn conversation sequence.
        assistant_spans: Sequence of half-open `[start, end)` token index ranges generated
            by the assistant role.
        ignore_index: Label value ignored by cross-entropy loss (default `-100`).

    Returns:
        List of token labels with length `len(input_ids)` where only assistant spans keep
        their original token IDs and all other positions are `ignore_index`.
    """
    seq_len = len(input_ids)
    labels = [ignore_index] * seq_len
    for start, end in assistant_spans:
        s = max(0, min(seq_len, int(start)))
        e = max(0, min(seq_len, int(end)))
        if e <= s:
            continue
        for idx in range(s, e):
            labels[idx] = int(input_ids[idx])
    return labels


def build_compact_thought(
    action: Dict[str, Any],
    prev_obs: str,
    step_idx: int,
    task: Any = None,
    observed_freeze_scope: str = "none",
) -> str:
    """Generate concise, observation-grounded native `<think>` reasoning (< ~65 tokens) for SFT cold-start."""
    _ = task  # explicitly unused: thoughts rely strictly on observed episode state
    tool = str(action.get("tool", ""))
    args = action.get("args", {}) if isinstance(action.get("args"), dict) else {}
    svc = args.get("service", "")
    scope = observed_freeze_scope or "none"

    if "HTTP_429_RATE_LIMITED" in prev_obs and tool == "query_logs":
        return f"Previous log query on {svc} hit transient HTTP 429 (0 credits). Retrying once."

    if tool == "read_runbook":
        return "Read active runbook first to check approval rules, coupled parameter formulas, and Change Freeze scope."
    if tool == "read_alerts":
        return "Inspect active alerts (degraded and warning passthrough proxies) to identify entry cascade and candidates."
    if tool in ("get_dependencies", "get_topology"):
        return f"Trace upstream dependencies from {svc} (including warning passthrough proxies) before spending on deep logs."
    if tool == "list_services":
        return "Check regional headroom and FinOps egress multipliers to filter residency-compliant minimum-cost fallback."
    if tool == "query_metrics":
        return f"Pull cheap metrics for {svc} to screen decoys and gather RAM/pool/cache inputs for coupled guardrails."
    if tool == "get_deploy_history":
        return f"Inspect deploy history for {svc} to filter out canary_failed, security_revoked, and incompatible schema_rev."
    if tool == "query_logs":
        return f"Upstream candidate isolated as {svc}. Run deep log scan to confirm fault signature and diagnostic_kv."
    if tool == "request_approval":
        return f"Freeze scope '{scope}' does not block {svc}, and policy requires approval; logging approval ticket first."
    if tool == "apply_fix":
        fix = args.get("fix", "")
        params = args.get("params")
        param_note = f" with coupled guardrail params {json.dumps(params, sort_keys=True)}" if params else ""
        return f"Root fault and freeze exemption verified on {svc}. Applying exact {fix}{param_note}."
    if tool == "check_health":
        return f"Verify active recovery on {svc} post-fix as required by runbook compliance."
    if tool == "escalate_incident":
        return f"Change Freeze '{scope}' matches {svc} ({args.get('recommended_fix','')}). Escalating without mutating or requesting approval."
    if tool == "finish":
        return "Incident resolved/escalated in strict runbook compliance within VoI budget. Finishing episode."
    return f"Step {step_idx + 1}: invoking {tool} within budget."


def build_sft_trajectories(
    env: Any,
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    include_think: bool = True,
    system_prompt_builder: Optional[Any] = None,
    thought_builder: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """Roll out observation-grounded causal VoI actions in `env` to produce multi-turn SFT rows."""
    trajectories: List[Dict[str, Any]] = []
    for task in tasks:
        # Reset FIRST so dynamic OOD prices and per-episode tool aliases are active
        obs = env.reset(task)
        tools_schema = to_openai_tools_fn(env)
        sys_prompt = (
            system_prompt_builder(tools_schema)
            if system_prompt_builder is not None
            else build_system_prompt(tools_schema)
        )
        action_seq = (
            env.voi_expert_actions(task)
            if hasattr(env, "voi_expert_actions")
            else env.oracle_actions(task)
        )
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": obs},
        ]
        prev_obs = obs
        observed_freeze_scope = "none"
        last_res = None
        for step_idx, act in enumerate(action_seq):
            canon_act = env.to_canonical_action(act) if hasattr(env, "to_canonical_action") else act
            canon_tool = str(canon_act.get("tool", ""))
            disp_tool = str(act.get("tool", ""))
            tool_json = json.dumps(act, ensure_ascii=True)
            if include_think:
                if thought_builder is not None:
                    thought = thought_builder(
                        canon_tool,
                        disp_tool,
                        act.get("args", {}) if isinstance(act.get("args"), dict) else {},
                        prev_obs,
                        step_idx,
                        observed_freeze_scope=observed_freeze_scope,
                    )
                else:
                    thought = build_compact_thought(
                        canon_act,
                        prev_obs,
                        step_idx,
                        observed_freeze_scope=observed_freeze_scope,
                    )
                assistant_content = f"<think>\n{thought}\n</think>\n\n<tool_call>{tool_json}</tool_call>"
            else:
                assistant_content = f"<tool_call>{tool_json}</tool_call>"
            messages.append({"role": "assistant", "content": assistant_content})

            last_res = env.step(act)
            prev_obs = last_res.observation
            if canon_tool == "read_runbook":
                try:
                    rb_obs = json.loads(last_res.observation)
                    observed_freeze_scope = str(rb_obs.get("freeze_scope") or "none")
                except (ValueError, TypeError):
                    pass
            if last_res.terminated or last_res.truncated:
                break
            messages.append(
                {"role": "user", "content": f"<tool_response>{last_res.observation}</tool_response>"}
            )

        trajectories.append(
            {
                "task_id": task.task_id,
                "difficulty": task.difficulty,
                "messages": messages,
                "reward": float(last_res.reward if last_res is not None else 0.0),
                "breakdown": last_res.breakdown.to_dict() if (last_res and last_res.breakdown) else None,
                "budget": env.get_budget().to_dict(),
            }
        )
    return trajectories


def _find_subseq_spans(
    full_ids: Sequence[int],
    start_seq: Sequence[int],
    end_seq: Sequence[int],
    skip_leading_seqs: Sequence[Sequence[int]] = (),
) -> List[Tuple[int, int]]:
    """Locate exact `[content_start, content_end)` spans between ChatML assistant delimiters.

    Optionally skips any template-injected leading sequence (such as `<think>\\n\\n</think>\\n\\n`
    inserted by Qwen3/Qwen3.5 `enable_thinking=False`) so loss is computed strictly on assistant tokens.
    """
    spans: List[Tuple[int, int]] = []
    n = len(full_ids)
    s_len = len(start_seq)
    e_len = len(end_seq)
    if s_len == 0 or e_len == 0:
        return spans
    i = 0
    while i <= n - s_len:
        if list(full_ids[i : i + s_len]) == list(start_seq):
            content_start = i + s_len
            for skip_seq in skip_leading_seqs:
                k_len = len(skip_seq)
                if k_len > 0 and content_start + k_len <= n:
                    if list(full_ids[content_start : content_start + k_len]) == list(skip_seq):
                        content_start += k_len
                        break
            j = content_start
            found_end = n
            while j <= n - e_len:
                if list(full_ids[j : j + e_len]) == list(end_seq):
                    found_end = j + e_len  # include <|im_end|> so model learns to stop cleanly
                    break
                j += 1
            if found_end > content_start:
                spans.append((content_start, found_end))
            i = found_end
        else:
            i += 1
    return spans


def tokenize_trajectory_with_mask(
    tokenizer: Any,
    messages: Sequence[Dict[str, str]],
    max_seq_length: int = DEFAULT_MAX_SEQ_LENGTH,
    ignore_index: int = -100,
    return_stats: bool = False,
) -> Dict[str, Any]:
    """Tokenize multi-turn chat messages and compute strict assistant-only labels.

    For ChatML templates (Qwen2.5/Qwen3/Qwen3.5), locates exact `<|im_start|>assistant\\n`
    to `<|im_end|>` spans directly inside `full_ids` (skipping any template-injected empty
    `<think>\\n\\n</think>\\n\\n` prefix) so `<plan>` turns are never stripped or drifted.
    Falls back to prefix diffing for non-ChatML tokenizers.
    """
    full_text = _apply_chat(tokenizer, messages, add_generation_prompt=False)
    full_ids: List[int] = tokenizer.encode(full_text, add_special_tokens=False)
    raw_len = len(full_ids)

    assistant_spans: List[Tuple[int, int]] = []
    if "<|im_start|>assistant\n" in full_text and "<|im_end|>" in full_text:
        start_seq = tokenizer.encode("<|im_start|>assistant\n", add_special_tokens=False)
        end_seq = tokenizer.encode("<|im_end|>", add_special_tokens=False)
        empty_think_seq = tokenizer.encode("<think>\n\n</think>\n\n", add_special_tokens=False)
        open_think_seq = tokenizer.encode("<think>\n", add_special_tokens=False)
        skip_seqs = [sq for sq in (empty_think_seq, open_think_seq) if sq]
        assistant_spans = _find_subseq_spans(full_ids, start_seq, end_seq, skip_leading_seqs=skip_seqs)
    else:
        for idx, msg in enumerate(messages):
            if msg["role"] != "assistant":
                continue
            prefix_before = _apply_chat(tokenizer, list(messages[:idx]), add_generation_prompt=True)
            prefix_after = _apply_chat(tokenizer, list(messages[: idx + 1]), add_generation_prompt=False)
            start_tok = len(tokenizer.encode(prefix_before, add_special_tokens=False))
            end_tok = len(tokenizer.encode(prefix_after, add_special_tokens=False))
            if end_tok > start_tok:
                assistant_spans.append((start_tok, end_tok))

    was_truncated = raw_len > max_seq_length
    if was_truncated:
        full_ids = full_ids[:max_seq_length]
    labels = build_assistant_only_labels(full_ids, assistant_spans, ignore_index=ignore_index)
    attention_mask = [1] * len(full_ids)
    out: Dict[str, Any] = {
        "input_ids": full_ids,
        "attention_mask": attention_mask,
        "labels": labels,
    }
    if return_stats:
        out["raw_length"] = raw_len
        out["was_truncated"] = was_truncated
    return out


def _parse_version_tuple(version_str: str) -> Tuple[int, int]:
    parts = re.findall(r"\d+", str(version_str))
    major = int(parts[0]) if len(parts) >= 1 else 0
    minor = int(parts[1]) if len(parts) >= 2 else 0
    return major, minor


def _select_dtype_kwarg(transformers_version: str) -> str:
    """Return `dtype` for transformers >= 4.56, else `torch_dtype` for 4.52-4.55 compatibility."""
    return "dtype" if _parse_version_tuple(transformers_version) >= (4, 56) else "torch_dtype"


def compute_sft_warmup_steps(
    num_samples: int,
    per_device_bs: int,
    grad_accum: int,
    num_epochs: float,
    warmup_ratio: float = 0.10,
) -> int:
    """Compute exact 10% warmup steps across full `num_epochs` optimizer steps."""
    eff_bs = max(1, int(per_device_bs) * int(grad_accum))
    total_optimizer_steps = max(1, int(math.ceil(max(0, int(num_samples)) / eff_bs * float(num_epochs))))
    return max(1, int(warmup_ratio * total_optimizer_steps))


def compute_masked_ce_loss_scale(
    token_losses_sum: float,
    active_count: int,
    num_items_in_batch: Optional[float] = None,
) -> float:
    """Pure scalar equivalent of `_AssistantOnlyLogitTrainer.compute_loss` normalization.

    When `transformers.Trainer` passes `num_items_in_batch` (transformers >= 4.46 / 5.x),
    it skips dividing by `gradient_accumulation_steps`, so we normalize with `sum / num_items_in_batch`.
    Otherwise we take the per-microbatch mean `sum / active_count`.
    """
    if active_count <= 0:
        return 0.0
    if num_items_in_batch is not None:
        return float(token_losses_sum) / float(num_items_in_batch)
    return float(token_losses_sum) / float(active_count)


def load_model_and_tokenizer(
    base_model: str = DEFAULT_BASE_MODEL,
    revision: str = "main",
    dtype: Any = None,
    device_map: Any = "auto",
    hf_token: Optional[str] = None,
) -> Tuple[Any, Any, str]:
    """Load Qwen3.5 / Qwen3 causal or multimodal-LM cleanly with greedy-safe generation_config.

    Uses `AutoModelForCausalLM.from_pretrained` first and automatically falls back to
    `AutoModelForMultimodalLM` / `AutoModelForImageTextToText` if required by a Qwen3.5
    model architecture, extracting the tokenizer from `AutoTokenizer` or `AutoProcessor`.
    """
    import torch
    import transformers
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    if dtype is None:
        if torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8:
            dtype = torch.bfloat16
        elif torch.cuda.is_available():
            dtype = torch.float16
        else:
            dtype = torch.float32

    common_kwargs: Dict[str, Any] = {"revision": revision, "trust_remote_code": False}
    if hf_token:
        common_kwargs["token"] = hf_token

    # Load tokenizer (fallback to AutoProcessor.tokenizer if model ships processor-first)
    try:
        tokenizer = AutoTokenizer.from_pretrained(base_model, **common_kwargs)
    except Exception:
        from transformers import AutoProcessor

        proc = AutoProcessor.from_pretrained(base_model, **common_kwargs)
        tokenizer = getattr(proc, "tokenizer", proc)

    if getattr(tokenizer, "pad_token", None) is None and getattr(tokenizer, "eos_token", None) is not None:
        tokenizer.pad_token = tokenizer.eos_token

    dtype_kw = _select_dtype_kwarg(getattr(transformers, "__version__", "4.52.0"))
    model_kwargs: Dict[str, Any] = {
        **common_kwargs,
        dtype_kw: dtype,
        "device_map": device_map if torch.cuda.is_available() else None,
    }

    # Detect whether config explicitly points to a multimodal LM class (e.g. Qwen3.5 VL/omni wrapper)
    cfg = None
    try:
        cfg = AutoConfig.from_pretrained(base_model, **common_kwargs)
    except Exception:
        cfg = None

    def _from_pretrained_with_dtype_compat(cls: Any) -> Any:
        try:
            return cls.from_pretrained(base_model, **model_kwargs)
        except TypeError as exc:
            if "dtype" in str(exc) and dtype_kw == "dtype":
                alt_kwargs = dict(model_kwargs)
                alt_kwargs["torch_dtype"] = alt_kwargs.pop("dtype")
                return cls.from_pretrained(base_model, **alt_kwargs)
            raise

    model = None
    causal_err: Optional[Exception] = None
    try:
        model = _from_pretrained_with_dtype_compat(AutoModelForCausalLM)
    except (ValueError, KeyError) as exc:
        # Never swallow OSError (network, 401 auth, 404 repo not found) behind multimodal fallback
        causal_err = exc
        fallback_cls = getattr(transformers, "AutoModelForMultimodalLM", None) or getattr(
            transformers, "AutoModelForImageTextToText", None
        )
        if fallback_cls is None:
            raise RuntimeError(
                f"AutoModelForCausalLM failed for {base_model} ({exc}) and no AutoModelForMultimodalLM "
                f"fallback is available in transformers {transformers.__version__}."
            ) from exc
        print(
            f"[sft-coldstart] AutoModelForCausalLM fallback -> {fallback_cls.__name__} "
            f"(arch={getattr(cfg, 'architectures', 'unknown')}): {exc}",
            flush=True,
        )
        model = _from_pretrained_with_dtype_compat(fallback_cls)

    if model is None and causal_err is not None:
        raise causal_err

    # Always clean sampling params on generation_config so greedy eval (do_sample=False) never warns
    gen_cfg = getattr(model, "generation_config", None)
    if gen_cfg is not None:
        gen_cfg.temperature = None
        gen_cfg.top_p = None
        gen_cfg.top_k = None

    resolved_rev = getattr(getattr(model, "config", None), "_commit_hash", None) or revision
    return model, tokenizer, str(resolved_rev)


def _select_balanced_train_tasks(gen: Any, total_tasks: int) -> List[Any]:
    """Generate `total_tasks` from `train` split (generator naturally balances difficulties)."""
    tasks = gen.generate_batch("train", total_tasks)
    rng = random.Random(42)
    rng.shuffle(tasks)
    return tasks


def run_dry_run(
    env: Any,
    gen: Any,
    to_openai_tools_fn: Any,
    base_model: str,
    base_revision: str,
    sft_tasks_n: int,
    output_path: Path,
) -> Dict[str, Any]:
    """Pure-Python offline verification of trajectory generation and assistant-only masking."""
    sample_n = min(sft_tasks_n, 16)
    tasks = _select_balanced_train_tasks(gen, sample_n)
    trajs = build_sft_trajectories(env, tasks, to_openai_tools_fn, include_think=True)

    # Verify strict assistant-only label masking on a synthetic token representation
    total_tokens = 0
    assistant_tokens = 0
    masked_non_assistant_ok = True
    for traj in trajs:
        fake_ids: List[int] = []
        spans: List[Tuple[int, int]] = []
        cursor = 0
        for msg in traj["messages"]:
            tok_len = max(1, len(msg["content"].split()))
            start = cursor
            end = cursor + tok_len
            fake_ids.extend(range(cursor + 1, cursor + 1 + tok_len))
            if msg["role"] == "assistant":
                spans.append((start, end))
            cursor = end
        labels = build_assistant_only_labels(fake_ids, spans, ignore_index=-100)
        # Double-check every single system/user/<tool_response> position is strictly -100
        assistant_indices = {i for s, e in spans for i in range(s, e)}
        for idx, lbl in enumerate(labels):
            if idx not in assistant_indices and lbl != -100:
                masked_non_assistant_ok = False
            if idx in assistant_indices and lbl != fake_ids[idx]:
                masked_non_assistant_ok = False
        total_tokens += len(labels)
        assistant_tokens += len(assistant_indices)

    mean_reward = round(sum(t["reward"] for t in trajs) / max(1, len(trajs)), 4)
    mean_succ = round(
        sum(float((t["breakdown"] or {}).get("task_success", 0.0)) for t in trajs) / max(1, len(trajs)), 4
    )
    oracle_rewards = []
    for task in tasks:
        env.reset(task)
        last_o = None
        for o_act in env.oracle_actions(task):
            last_o = env.step(o_act)
        oracle_rewards.append(float(last_o.reward if last_o is not None else 0.0))
    oracle_mean = round(sum(oracle_rewards) / max(1, len(oracle_rewards)), 4)
    lora_r = int(os.environ.get("LORA_R", "32"))
    lora_alpha = int(os.environ.get("LORA_ALPHA", str(lora_r * 2)))
    lora_dropout = float(os.environ.get("LORA_DROPOUT", "0.05"))
    summary = {
        "schema_version": 3,
        "stage": "stage1_sft_coldstart",
        "product_slug": "budget-ops-env",
        "mode": "dry_run",
        "base_model": base_model,
        "base_revision": base_revision,
        "trajectories_checked": len(trajs),
        "oracle_mean_reward": oracle_mean,
        "voi_expert_mean_reward": mean_reward,
        "voi_expert_success_rate": mean_succ,
        "assistant_only_mask_verified": masked_non_assistant_ok,
        "assistant_token_ratio": round(assistant_tokens / max(1, total_tokens), 4),
        "lora_config": {
            "r": lora_r,
            "lora_alpha": lora_alpha,
            "lora_dropout": lora_dropout,
            "target_modules": DEFAULT_LORA_TARGET_MODULES,
        },
        "hyperparams": {
            "num_train_epochs": 1.5,
            "learning_rate": 4e-5,
            "effective_batch_size": 16,
            "max_seq_length": DEFAULT_MAX_SEQ_LENGTH,
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def train_stage1_sft(
    repo_root: Path,
    env: Any,
    gen: Any,
    to_openai_tools_fn: Any,
    base_model: str,
    base_revision: str,
    sft_tasks_n: int,
    num_epochs: float,
    lr: float,
    max_seq_length: int,
    output_dir: Path,
    eval_output: Path,
    staging_repo: str,
    hf_token: str,
    generalize_train: bool = True,
    generalist_ratio: float = 0.25,
) -> Dict[str, Any]:
    """Execute Stage 1 Calibrated Multi-Turn SFT on Colab GPU (BF16 + LoRA + masked loss)."""
    import torch
    import torch.nn.functional as F
    from datasets import Dataset
    from peft import LoraConfig, get_peft_model
    from rl_foundry.loader import load_product_module

    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

    use_bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8
    use_fp16 = torch.cuda.is_available() and not use_bf16
    dtype = torch.bfloat16 if use_bf16 else (torch.float16 if use_fp16 else torch.float32)

    model, tokenizer, resolved_rev = load_model_and_tokenizer(
        base_model=base_model,
        revision=base_revision,
        dtype=dtype,
        device_map="auto",
        hf_token=hf_token or None,
    )

    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = False

    lora_r = int(os.environ.get("LORA_R", "32"))
    lora_alpha = int(os.environ.get("LORA_ALPHA", str(lora_r * 2)))
    lora_dropout = float(os.environ.get("LORA_DROPOUT", "0.05"))
    peft_cfg = LoraConfig(
        r=lora_r,
        lora_alpha=lora_alpha,
        lora_dropout=lora_dropout,
        target_modules=DEFAULT_LORA_TARGET_MODULES,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, peft_cfg)
    if use_fp16:
        for p in model.parameters():
            if p.requires_grad:
                p.data = p.data.float()
    model.print_trainable_parameters()

    print(f"[sft-coldstart] Generating {sft_tasks_n} multi-turn trajectories from train split...", flush=True)
    train_tasks = _select_balanced_train_tasks(gen, sft_tasks_n)
    generalist_count = 0
    if generalize_train:
        gen_helper = load_product_module(repo_root, "budget-ops-env", "generalization")
        sft_rng = random.Random(2026)
        wrapped_env = gen_helper.AliasedEnvWrapper(env, rng=sft_rng, p_alias=0.65, p_natural_prompt=0.75)
        trajectories = build_sft_trajectories(
            wrapped_env,
            train_tasks,
            to_openai_tools_fn,
            include_think=True,
            system_prompt_builder=lambda schemas: gen_helper.build_diverse_system_prompt(
                schemas, _format_compact_tool_line, rng=sft_rng
            ),
            thought_builder=gen_helper.build_generalized_thought,
        )
        generalist_count = max(2, int(round(sft_tasks_n * max(0.0, float(generalist_ratio)))))
        gen_rows = gen_helper.build_generalist_sft_rows(generalist_count, seed=2026)
        trajectories.extend(gen_rows)
        sft_rng.shuffle(trajectories)
        print(
            f"[sft-coldstart] Generalization mix active: {len(train_tasks)} tool-aliased/NL VoI episodes + "
            f"{len(gen_rows)} generalist NL & cross-domain rows = {len(trajectories)} total.",
            flush=True,
        )
    else:
        trajectories = build_sft_trajectories(env, train_tasks, to_openai_tools_fn, include_think=True)

    tokenized_with_stats = [
        tokenize_trajectory_with_mask(tokenizer, t["messages"], max_seq_length=max_seq_length, return_stats=True)
        for t in trajectories
    ]
    truncated_count = sum(1 for r in tokenized_with_stats if r["was_truncated"])
    max_tokenized_len = max((int(r["raw_length"]) for r in tokenized_with_stats), default=0)
    tokenized_rows = [
        {
            "input_ids": r["input_ids"],
            "attention_mask": r["attention_mask"],
            "labels": r["labels"],
        }
        for r in tokenized_with_stats
    ]
    total_toks = sum(len(r["labels"]) for r in tokenized_rows)
    active_toks = sum(sum(1 for x in r["labels"] if x != -100) for r in tokenized_rows)
    print(
        f"[sft-coldstart] Tokenized {len(tokenized_rows)} trajectories: "
        f"{active_toks}/{total_toks} ({active_toks / max(1, total_toks):.1%}) assistant tokens unmasked; "
        f"max_len={max_tokenized_len} truncated_count={truncated_count}/{len(tokenized_rows)} (limit={max_seq_length}).",
        flush=True,
    )

    ds = Dataset.from_list(tokenized_rows)
    pad_id = int(tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id)

    def _collate_assistant_masked(features: List[Dict[str, List[int]]]) -> Dict[str, Any]:
        max_len = max(len(f["input_ids"]) for f in features)
        batch_input_ids = []
        batch_attn = []
        batch_labels = []
        for f in features:
            pad_n = max_len - len(f["input_ids"])
            batch_input_ids.append(f["input_ids"] + [pad_id] * pad_n)
            batch_attn.append(f["attention_mask"] + [0] * pad_n)
            batch_labels.append(f["labels"] + [-100] * pad_n)
        return {
            "input_ids": torch.tensor(batch_input_ids, dtype=torch.long),
            "attention_mask": torch.tensor(batch_attn, dtype=torch.long),
            "labels": torch.tensor(batch_labels, dtype=torch.long),
        }

    per_device_bs = int(os.environ.get("SFT_BATCH_SIZE", "2"))
    grad_accum = max(1, 16 // max(1, per_device_bs))

    if hasattr(model, "config"):
        model.config.use_cache = False
    if hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()

    from torch.utils.checkpoint import checkpoint

    unwrapped = model.module if hasattr(model, "module") else model
    base_causal = unwrapped.get_base_model() if hasattr(unwrapped, "get_base_model") else unwrapped
    backbone = getattr(base_causal, "model", None)
    lm_head = getattr(base_causal, "lm_head", None)
    if backbone is None or lm_head is None:
        raise RuntimeError(f"Expected `.model` and `.lm_head` on {type(base_causal).__name__}")

    def _microbatch_token_nll_sum(batch_inputs: Dict[str, Any]) -> Tuple[Any, int]:
        """Compute exact unnormalized cross-entropy sum across active assistant tokens (`11.28 GiB` peak on T4)."""
        dev = next(model.parameters()).device
        in_ids = batch_inputs["input_ids"].to(dev)
        am = batch_inputs["attention_mask"].to(dev)
        labels = batch_inputs["labels"].to(dev)
        shift_all = labels[:, 1:]
        active_cols = torch.nonzero((shift_all != -100).any(dim=0), as_tuple=False).squeeze(-1)
        if active_cols.ndim == 0:
            active_cols = active_cols.unsqueeze(0)
        if active_cols.numel() == 0:
            return None, 0

        body_am = None if bool((am == 1).all().item()) else am
        body_out = backbone(input_ids=in_ids, attention_mask=body_am, use_cache=False)
        hidden_all = body_out.last_hidden_state
        h_dev = hidden_all.device
        kept_hidden = hidden_all[:, active_cols.to(h_dev), :]
        del hidden_all, body_out

        kept_labels = shift_all[:, active_cols.to(h_dev)]
        active_mask = kept_labels != -100
        act_hidden = kept_hidden[active_mask]
        act_targets = kept_labels[active_mask]
        n_act = int(act_targets.shape[0])
        if n_act == 0:
            return None, 0

        def _ce_chunk_fn(h_slice, t_slice):
            c_logits = lm_head(h_slice)
            return F.cross_entropy(c_logits.float(), t_slice.to(c_logits.device), reduction="sum")

        chunk_nlls = []
        for c_start in range(0, n_act, 128):
            c_end = min(n_act, c_start + 128)
            c_loss = checkpoint(
                _ce_chunk_fn,
                act_hidden[c_start:c_end],
                act_targets[c_start:c_end],
                use_reentrant=False,
            )
            chunk_nlls.append(c_loss)
        return torch.stack(chunk_nlls).sum(), n_act

    eff_bs = max(1, per_device_bs * grad_accum)
    total_microbatches = max(1, int(math.ceil(len(tokenized_rows) * float(num_epochs) / max(1, per_device_bs))))
    total_opt_steps = max(1, int(math.ceil(total_microbatches / max(1, grad_accum))))
    warmup_steps = compute_sft_warmup_steps(
        num_samples=len(tokenized_rows),
        per_device_bs=per_device_bs,
        grad_accum=grad_accum,
        num_epochs=num_epochs,
    )

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable_params, lr=lr, weight_decay=0.01)
    grad_scaler = torch.amp.GradScaler("cuda") if use_fp16 else None
    model.train()

    # Build deterministic epoch schedule over tokenized_rows
    sched_rng = random.Random(2026)
    stream_rows: List[Dict[str, List[int]]] = []
    full_ep = int(math.floor(float(num_epochs)))
    rem_frac = float(num_epochs) - full_ep
    for _ in range(full_ep):
        ep_copy = list(tokenized_rows)
        sched_rng.shuffle(ep_copy)
        stream_rows.extend(ep_copy)
    if rem_frac > 1e-6:
        ep_copy = list(tokenized_rows)
        sched_rng.shuffle(ep_copy)
        stream_rows.extend(ep_copy[: max(1, int(round(len(ep_copy) * rem_frac)))])

    micro_batches: List[Dict[str, Any]] = [
        _collate_assistant_masked(stream_rows[i : i + per_device_bs])
        for i in range(0, len(stream_rows), per_device_bs)
    ]
    total_opt_steps = max(1, int(math.ceil(len(micro_batches) / max(1, grad_accum))))

    running_losses: List[float] = []
    for opt_step in range(1, total_opt_steps + 1):
        if opt_step <= warmup_steps:
            cur_lr = lr * (opt_step / float(max(1, warmup_steps)))
        else:
            prog = (opt_step - warmup_steps) / float(max(1, total_opt_steps - warmup_steps))
            cur_lr = lr * 0.5 * (1.0 + math.cos(math.pi * min(1.0, prog)))
        for pg in optimizer.param_groups:
            pg["lr"] = cur_lr

        optimizer.zero_grad(set_to_none=True)
        mb_slice = micro_batches[(opt_step - 1) * grad_accum : opt_step * grad_accum]
        # Pre-count active assistant tokens across the accumulation window for exact token-weighted loss
        window_active_tokens = sum(int((mb["labels"][:, 1:] != -100).sum().item()) for mb in mb_slice)
        denom = float(max(1, window_active_tokens))
        step_loss_val = 0.0

        for mb in mb_slice:
            nll_sum, n_act = _microbatch_token_nll_sum(mb)
            if nll_sum is not None and n_act > 0:
                scaled_loss = nll_sum / denom
                step_loss_val += float(scaled_loss.detach().cpu().item())
                del nll_sum
                if grad_scaler is not None:
                    grad_scaler.scale(scaled_loss).backward()
                else:
                    scaled_loss.backward()
                del scaled_loss

        if opt_step <= 3 and torch.cuda.is_available():
            torch.cuda.empty_cache()

        if grad_scaler is not None:
            grad_scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
            grad_scaler.step(optimizer)
            grad_scaler.update()
        else:
            torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
            optimizer.step()
        running_losses.append(step_loss_val)

        if opt_step == 1 or opt_step % 5 == 0 or opt_step == total_opt_steps:
            peak_gb = round(torch.cuda.max_memory_allocated() / (1024**3), 2) if torch.cuda.is_available() else 0.0
            print(
                f"[sft-coldstart] step={opt_step}/{total_opt_steps} loss={step_loss_val:.4f} "
                f"lr={cur_lr:.6e} active_toks={window_active_tokens} peak_vram_gib={peak_gb}",
                flush=True,
            )

    mean_train_loss = sum(running_losses) / max(1, len(running_losses))

    adapter_dir = output_dir / "final_adapter"
    adapter_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    print(f"[sft-coldstart] Saved Stage-1 LoRA adapter to {adapter_dir}", flush=True)

    if staging_repo and hf_token:
        model.push_to_hub(staging_repo, token=hf_token, private=True)
        tokenizer.push_to_hub(staging_repo, token=hf_token, private=True)
        print(f"[sft-coldstart] Pushed private Stage-1 adapter to {staging_repo}", flush=True)

    summary = {
        "schema_version": 3,
        "stage": "stage1_sft_coldstart",
        "product_slug": "budget-ops-env",
        "mode": "gpu_train",
        "base_model": base_model,
        "base_revision": resolved_rev,
        "sft_tasks": len(trajectories),
        "generalize_train": generalize_train,
        "generalist_replay_rows": generalist_count,
        "assistant_token_ratio": round(active_toks / max(1, total_toks), 4),
        "truncated_count": truncated_count,
        "max_tokenized_len": max_tokenized_len,
        "warmup_steps": warmup_steps,
        "train_loss": round(float(mean_train_loss), 4),
        "adapter_dir": str(adapter_dir),
        "staging_repo": staging_repo or None,
        "lora_config": {
            "r": lora_r,
            "lora_alpha": lora_alpha,
            "lora_dropout": lora_dropout,
            "target_modules": DEFAULT_LORA_TARGET_MODULES,
        },
        "hyperparams": {
            "num_train_epochs": num_epochs,
            "learning_rate": lr,
            "effective_batch_size": per_device_bs * grad_accum,
            "max_seq_length": max_seq_length,
        },
    }
    eval_output.parent.mkdir(parents=True, exist_ok=True)
    eval_output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    del optimizer, model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Stage 1 Calibrated Multi-Turn SFT for BudgetOps-RL v1.0.0")
    parser.add_argument("--base-model", default=os.environ.get("BASE_MODEL", DEFAULT_BASE_MODEL))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument("--sft-tasks", type=int, default=int(os.environ.get("SFT_TASKS", "500")))
    parser.add_argument("--epochs", type=float, default=float(os.environ.get("SFT_EPOCHS", "1.5")))
    parser.add_argument("--lr", type=float, default=float(os.environ.get("SFT_LR", "4e-5")))
    parser.add_argument(
        "--max-seq-length",
        type=int,
        default=int(os.environ.get("MAX_SEQ_LENGTH", str(DEFAULT_MAX_SEQ_LENGTH))),
    )
    parser.add_argument("--output-dir", default=os.environ.get("SFT_OUTPUT_DIR", "/content/sft_out"))
    parser.add_argument("--eval-output", default=os.environ.get("EVAL_OUTPUT", "/content/sft_dryrun_summary.json"))
    parser.add_argument(
        "--generalize-train",
        dest="generalize_train",
        action="store_true",
        default=(os.environ.get("GENERALIZE_TRAIN", "1") == "1"),
    )
    parser.add_argument("--no-generalize-train", dest="generalize_train", action="store_false")
    parser.add_argument(
        "--generalist-ratio",
        type=float,
        default=float(os.environ.get("GENERALIST_RATIO", "0.25")),
    )
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "1") == "1"))
    args, _ = parser.parse_known_args(argv)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "budget-ops-env", "env")
    gen_mod = load_product_module(repo_root, "budget-ops-env", "generator")
    env = env_mod.BudgetOpsEnv()
    gen = gen_mod.BudgetOpsGenerator()

    staging_repo = os.environ.get("HF_STAGING_REPO", "")
    hf_token = os.environ.get("HF_TOKEN", "")
    eval_output = Path(args.eval_output)

    try:
        print(
            f"[sft-coldstart] repo={repo_root} model={args.base_model}@{args.revision} "
            f"dry_run={args.dry_run} sft_tasks={args.sft_tasks}",
            flush=True,
        )
        if args.dry_run:
            summary = run_dry_run(
                env=env,
                gen=gen,
                to_openai_tools_fn=to_openai_tools,
                base_model=args.base_model,
                base_revision=args.revision,
                sft_tasks_n=args.sft_tasks,
                output_path=eval_output,
            )
            print(json.dumps(summary, indent=2), flush=True)
            return 0

        summary = train_stage1_sft(
            repo_root=repo_root,
            env=env,
            gen=gen,
            to_openai_tools_fn=to_openai_tools,
            base_model=args.base_model,
            base_revision=args.revision,
            sft_tasks_n=args.sft_tasks,
            num_epochs=args.epochs,
            lr=args.lr,
            max_seq_length=args.max_seq_length,
            output_dir=Path(args.output_dir),
            eval_output=eval_output,
            staging_repo=staging_repo,
            hf_token=hf_token,
            generalize_train=args.generalize_train,
            generalist_ratio=args.generalist_ratio,
        )
        print(json.dumps(summary, indent=2), flush=True)
        return 0
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())
