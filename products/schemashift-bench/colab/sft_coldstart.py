"""Stage 1 Calibrated Multi-Turn SFT Cold-Start for SchemaShift-Bench v1.0.0.

Key guarantees:
- Pure-Python importable & offline-testable (`DRY_RUN=1` requires zero `torch`/`transformers`).
- Strict anti-contamination guard: trains EXCLUSIVELY on `split="train"` (4 core ontologies) +
  OOD-free generalist rows, verified by `assert_zero_ood_leakage(...)` against `get_ood_forbidden_tokens()`.
- Strict assistant-only loss masking via `build_assistant_only_labels(...)`: every `system`, `user`,
  and `<tool_response>` token receives label `-100` so the policy never learns to predict SQLite outputs.
- Chunked 128-token `lm_head` cross-entropy (`_microbatch_token_nll_sum` with `torch.utils.checkpoint`),
  preventing `[B, T, 248320]` full-sequence logits allocation on `Qwen3.5` (~3.3 GiB VRAM saved).
- Works both WITHOUT `HF_TOKEN` (packing `/content/*.tar.gz` via `--archive-tar-gz` for direct download
  to Tier 1 offline artifact mirror `<DRIVE_MIRROR_DIR>/artifacts/schemashift-bench/checkpoints/`)
  and WITH optional `HF_TOKEN` + `HF_STAGING_REPO` (`private=True`).
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import sys
import tarfile
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Must be set BEFORE importing `torch` so the CUDA caching allocator honors expandable segments (~0.6 GiB less fragmentation)
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

DEFAULT_BASE_MODEL = "Qwen/Qwen3.5-9B"
DEFAULT_MAX_SEQ_LENGTH = 12288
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
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-schemashift-bench.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_schemashift"))
    default_out = os.environ.get("EVAL_OUTPUT", "/content/schemashift_sft_summary.json")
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
        "Run `python tools/foundry.py pack-colab schemashift-bench` and upload the bundle first."
    )


def _apply_chat(tokenizer: Any, messages: Sequence[Dict[str, str]], add_generation_prompt: bool) -> str:
    """Apply tokenizer chat template with `enable_thinking` controlled by `ENABLE_THINKING` (default `1`)."""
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


def _format_compact_tool_line(tool_item: Dict[str, Any]) -> str:
    """Format an OpenAI tool schema entry into a single compact prompt line matching `train_sft_grpo.py`."""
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

    if len(desc) > 84 and ". " in desc:
        desc = desc.split(". ", 1)[0].strip() + "."
    if len(desc) > 80:
        desc = desc[:77].rsplit(" ", 1)[0].rstrip(",;:") + "..."

    params_obj = fn.get("parameters", {}) if isinstance(fn.get("parameters"), dict) else {}
    props = params_obj.get("properties", {}) if isinstance(params_obj.get("properties"), dict) else {}
    required = set(params_obj.get("required", []) or [])
    arg_parts: List[str] = []
    for pname, pspec in props.items():
        opt = "" if pname in required else "?"
        enum_vals = pspec.get("enum") if isinstance(pspec, dict) else None
        if enum_vals:
            arg_parts.append(f"{pname}{opt}[{'|'.join(str(v) for v in enum_vals)}]")
        else:
            arg_parts.append(f"{pname}{opt}")
    args_str = ", ".join(arg_parts) if arg_parts else "none"
    return f"- {name} (cost={cost_str}): {desc} | args: {args_str}"


def build_system_prompt(tools_schema: Sequence[Dict[str, Any]]) -> str:
    """Construct compact canonical SchemaShift-Bench system prompt dynamically from active tool specs."""
    header = (
        "You are a stateful SQLite schema migration and dirty-data reconciliation agent. "
        "Read the contract first, inspect tables/views/triggers, run full-table aggregate SQL checks for long-tail "
        "anomalies (> row 400), execute DDL/DML inside a savepoint without touching immutable audit/distractor tables, "
        "run the integrity probe post-write, and minimize credits/steps.\n"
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
    """Mask all non-assistant tokens (`system`, `user`, `<tool_response>`) with `ignore_index` (`-100`)."""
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


def build_compact_thought(action: Dict[str, Any], prev_obs: str, step_idx: int) -> str:
    """Generate concise, grounded `<think>` reasoning (< ~45 tokens) for SFT cold-start."""
    _ = prev_obs
    tool = str(action.get("tool", ""))
    args = action.get("args", {}) if isinstance(action.get("args"), dict) else {}

    if tool == "get_contract":
        return "Read formal migration contract first to verify target DDL, 5-step precedence, and protected tables."
    if tool == "inspect_schema":
        return "Inspect live sqlite_master tables, views, and legacy audit triggers before touching any fact rows."
    if tool == "query_readonly":
        sql_head = " ".join(str(args.get("sql", "")).split())[:68]
        return f"Profile full table via aggregate read-only SQL (`{sql_head}...`) to uncover long-tail anomalies > row 400."
    if tool == "begin_savepoint":
        return f"Open transactional savepoint `{args.get('name', 'sp_reconcile_v1')}` before running DDL/DML."
    if tool == "exec_migration_sql":
        return (
            "Execute atomic table rebuild: drop dependent views/legacy triggers safely, apply exact half-up integer "
            "basis-point conversion and 1->2->3 quarantine routing, swap target table, and recreate views/triggers."
        )
    if tool == "rollback_savepoint":
        return f"Roll back to `{args.get('name', 'sp_reconcile_v1')}` to recover cleanly from migration error."
    if tool == "run_integrity_probe":
        return "Run post-write integrity probe to verify zero FK errors, compiling views, and zero leftover temp tables."
    if tool == "finish":
        return "All schema, conservation, view, trigger, and policy checks verified within budget. Closing episode."
    return f"Step {step_idx + 1}: invoking `{tool}` within remaining budget."


_ORACLE_CLEAN_AMT_PAT3 = re.compile(
    r"TRIM\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(TRIM\((\"[^\"]+\", ' ' \|\| CHAR\(9, 10, 13\))\),\s*'[^']+',\s*''\),\s*'[^']+',\s*''\),\s*'[^']+',\s*''\),\s*'\$',\s*''\),\s*',',\s*''\),\s*' '\s*\|\|\s*CHAR\(9, 10, 13\)\)"
)
_ORACLE_CLEAN_AMT_PAT12 = re.compile(
    r"TRIM\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(REPLACE\(UPPER\(TRIM\((\"[^\"]+\", ' ' \|\| CHAR\(9, 10, 13\))\)\),\s*'[^']+',\s*''\),\s*'[^']+',\s*''\),\s*'[^']+',\s*''\),\s*'DR',\s*''\),\s*'CR',\s*''\),\s*'\(',\s*''\),\s*'\)',\s*''\),\s*'\+',\s*''\),\s*'-',\s*''\),\s*'\$',\s*''\),\s*',',\s*''\),\s*' ',\s*''\),\s*' '\s*\|\|\s*CHAR\(9, 10, 13\)\)"
)
_SYN_VIEW_STEMS_A = ("alpha", "beta", "delta", "omega", "core", "daily", "region", "batch")
_SYN_VIEW_STEMS_B = ("rollup", "summary", "digest", "snapshot", "totals", "projection", "balance", "index")


def _generalize_oracle_clean_amt_sql(sql_text: str) -> str:
    """Replace domain-literal currency chains with universal SQLite alphabetic unit stripping."""
    out = _ORACLE_CLEAN_AMT_PAT12.sub(
        r"TRIM(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(UPPER(TRIM(\1)), '(', ''), ')', ''), '+', ''), '-', ''), ',', ''), ' ', ''), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ$ ' || CHAR(9, 10, 13))",
        sql_text,
    )
    out = _ORACLE_CLEAN_AMT_PAT3.sub(
        r"TRIM(REPLACE(REPLACE(UPPER(TRIM(\1)), ',', ''), ' ', ''), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ$ ' || CHAR(9, 10, 13))",
        out,
    )
    return out


def _augment_view_and_trigger_identifiers(
    messages: List[Dict[str, str]],
    task_id: str,
    p_augment: float = 0.80,
) -> List[Dict[str, str]]:
    """Randomize view & legacy-trigger identifiers consistently across SFT messages to force in-context copying."""
    seed_int = int.from_bytes(task_id.encode("utf-8"), "big") % (2**31 - 1)
    rng = random.Random(seed_int)
    if rng.random() > p_augment:
        return messages

    full_blob = "\n".join(m.get("content", "") for m in messages)
    m_prot = re.search(r"OUT-OF-SCOPE DISTRACTOR TABLES & VIEWS[^\n]*\+\s*`([^`]+)`", full_blob)
    prot_view = m_prot.group(1) if m_prot else ""
    views = sorted(v for v in set(re.findall(r"\bv_[a-z0-9_]+\b", full_blob)) if v != prot_view)
    triggers = sorted(set(re.findall(r"\btrg_legacy_[a-z0-9_]+\b", full_blob)))
    if not views and not triggers:
        return messages

    mapping: Dict[str, str] = {}
    used: set[str] = set()
    for idx, v_old in enumerate(views):
        for _ in range(16):
            cand = f"v_{rng.choice(_SYN_VIEW_STEMS_A)}_{rng.choice(_SYN_VIEW_STEMS_B)}_{rng.randint(10, 99)}_{idx}"
            if cand not in used:
                used.add(cand)
                mapping[v_old] = cand
                break
    for idx, t_old in enumerate(triggers):
        suffix = "del" if t_old.endswith("_del") else ("upd" if t_old.endswith("_upd") else f"op{idx}")
        cand = f"trg_legacy_{rng.choice(_SYN_VIEW_STEMS_A)}_guard_{rng.randint(10, 99)}_{suffix}"
        mapping[t_old] = cand

    # Apply longest-first exact identifier token substitution across all turns
    ordered_pairs = sorted(mapping.items(), key=lambda kv: len(kv[0]), reverse=True)
    out_msgs: List[Dict[str, str]] = []
    for m in messages:
        txt = m.get("content", "")
        for old_id, new_id in ordered_pairs:
            txt = re.sub(rf"\b{re.escape(old_id)}\b", new_id, txt)
        out_msgs.append({"role": m["role"], "content": txt})
    return out_msgs


def build_sft_trajectories(
    env: Any,
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    include_think: bool = True,
    system_prompt_builder: Optional[Any] = None,
    thought_builder: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """Roll out oracle actions in `env` to produce real observation-grounded multi-turn SFT rows."""
    trajectories: List[Dict[str, Any]] = []
    for task in tasks:
        if getattr(task, "split", "train") != "train":
            raise ValueError(f"Anti-contamination error: SFT forbidden on non-train split='{task.split}'.")
        obs = env.reset(task)
        tools_schema = to_openai_tools_fn(env)
        sys_prompt = (
            system_prompt_builder(tools_schema)
            if system_prompt_builder is not None
            else build_system_prompt(tools_schema)
        )
        action_seq = env.oracle_actions(task)
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": obs},
        ]
        prev_obs = obs
        last_res = None
        for step_idx, act in enumerate(action_seq):
            canon_act = env.to_canonical_action(act) if hasattr(env, "to_canonical_action") else act
            canon_tool = str(canon_act.get("tool", ""))
            if canon_tool == "exec_migration_sql" and isinstance(act.get("args"), dict) and "sql" in act["args"]:
                gen_sql = _generalize_oracle_clean_amt_sql(str(act["args"]["sql"]))
                act = {"tool": act["tool"], "args": {**act["args"], "sql": gen_sql}}
                canon_act = env.to_canonical_action(act) if hasattr(env, "to_canonical_action") else act
            disp_tool = str(act.get("tool", ""))
            tool_json = json.dumps(act, ensure_ascii=True)
            if include_think:
                if thought_builder is not None:
                    act_args = act.get("args", {}) if isinstance(act.get("args"), dict) else {}
                    try:
                        thought = thought_builder(
                            canon_tool,
                            disp_tool,
                            act_args,
                            prev_obs,
                            step_idx,
                            messages,
                        )
                    except TypeError:
                        thought = thought_builder(
                            canon_tool,
                            disp_tool,
                            act_args,
                            prev_obs,
                            step_idx,
                        )
                else:
                    thought = build_compact_thought(canon_act, prev_obs, step_idx)
                assistant_content = f"<think>\n{thought}\n</think>\n\n<tool_call>{tool_json}</tool_call>"
            else:
                assistant_content = f"<tool_call>{tool_json}</tool_call>"
            messages.append({"role": "assistant", "content": assistant_content})

            last_res = env.step(act)
            prev_obs = last_res.observation
            if last_res.terminated or last_res.truncated:
                break
            messages.append({"role": "user", "content": f"<tool_response>{last_res.observation}</tool_response>"})

        messages = _augment_view_and_trigger_identifiers(messages, str(task.task_id))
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


def assert_zero_ood_leakage(trajectories: Sequence[Dict[str, Any]], forbidden_tokens: Sequence[str]) -> None:
    """Verify zero unseen OOD ontology tokens appear anywhere in SFT messages."""
    lowered_forbidden = [str(t).lower() for t in forbidden_tokens if str(t).strip()]
    for traj in trajectories:
        blob = json.dumps(traj.get("messages", []), ensure_ascii=True).lower()
        for tok in lowered_forbidden:
            if tok in blob:
                raise RuntimeError(
                    f"Anti-contamination violation: OOD forbidden token '{tok}' leaked into SFT row '{traj.get('task_id')}'."
                )


def _find_subseq_spans(
    full_ids: Sequence[int],
    start_seq: Sequence[int],
    end_seq: Sequence[int],
    skip_leading_seqs: Sequence[Sequence[int]] = (),
) -> List[Tuple[int, int]]:
    """Locate exact `[content_start, content_end)` spans between ChatML assistant delimiters."""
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
                    found_end = j + e_len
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
    """Tokenize multi-turn chat messages and compute strict assistant-only labels (`-100` elsewhere)."""
    full_text = _apply_chat(tokenizer, messages, add_generation_prompt=False)
    gen_probe = _apply_chat(tokenizer, [{"role": "user", "content": "x"}], add_generation_prompt=True)
    if gen_probe.endswith("<think>\n") and "<|im_start|>assistant\n<think>\n\n</think>\n\n<think>\n" in full_text:
        full_text = full_text.replace(
            "<|im_start|>assistant\n<think>\n\n</think>\n\n<think>\n",
            "<|im_start|>assistant\n<think>\n",
        )
    full_ids: List[int] = list(tokenizer.encode(full_text, add_special_tokens=False))
    raw_len = len(full_ids)

    assistant_spans: List[Tuple[int, int]] = []
    if "<|im_start|>assistant\n" in full_text and "<|im_end|>" in full_text:
        start_seq = tokenizer.encode("<|im_start|>assistant\n", add_special_tokens=False)
        end_seq = tokenizer.encode("<|im_end|>", add_special_tokens=False)
        empty_think_seq = tokenizer.encode("<think>\n\n</think>\n\n", add_special_tokens=False)
        skip_candidates = [empty_think_seq]
        if gen_probe.endswith("<think>\n"):
            skip_candidates.append(tokenizer.encode("<think>\n", add_special_tokens=False))
        skip_seqs = [sq for sq in skip_candidates if sq]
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
    return "dtype" if _parse_version_tuple(transformers_version) >= (4, 56) else "torch_dtype"


def compute_sft_warmup_steps(
    num_samples: int,
    per_device_bs: int,
    grad_accum: int,
    num_epochs: float,
    warmup_ratio: float = 0.10,
) -> int:
    eff_bs = max(1, int(per_device_bs) * int(grad_accum))
    total_optimizer_steps = max(1, int(math.ceil(max(0, int(num_samples)) / eff_bs * float(num_epochs))))
    return max(1, int(warmup_ratio * total_optimizer_steps))


def compute_masked_ce_loss_scale(
    token_losses_sum: float,
    active_count: int,
    num_items_in_batch: Optional[float] = None,
) -> float:
    if active_count <= 0:
        return 0.0
    if num_items_in_batch is not None:
        return float(token_losses_sum) / float(num_items_in_batch)
    return float(token_losses_sum) / float(active_count)


def resolve_causal_backbone_and_lm_head(model: Any) -> Tuple[Optional[Any], Optional[Any]]:
    """Locate `(backbone, lm_head)` across standard CausalLM and multimodal-wrapped Qwen3.5/Gemma architectures."""
    unwrapped = model.module if hasattr(model, "module") else model
    base_causal = unwrapped.get_base_model() if hasattr(unwrapped, "get_base_model") else unwrapped

    lm_head = getattr(base_causal, "lm_head", None)
    direct_model = getattr(base_causal, "model", None)
    if direct_model is not None and lm_head is not None and hasattr(direct_model, "layers"):
        return direct_model, lm_head

    # Multimodal wrapper case 1: `base_causal.language_model.{model, lm_head}`
    lang = getattr(base_causal, "language_model", None)
    if lang is not None:
        l_body = getattr(lang, "model", None)
        l_head = getattr(lang, "lm_head", None) or lm_head
        if l_body is not None and l_head is not None:
            return l_body, l_head

    # Multimodal wrapper case 2: `base_causal.model.language_model` + `base_causal.lm_head`
    if direct_model is not None:
        inner_lang = getattr(direct_model, "language_model", None)
        if inner_lang is not None and lm_head is not None:
            return inner_lang, lm_head

    return None, None


def archive_directory_tar_gz(source_dir: Path, tar_gz_path: Path) -> Path:
    """Create a deterministic `.tar.gz` archive of a LoRA adapter directory for direct Drive Mirror download."""
    tar_gz_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_gz_path, "w:gz") as tf:
        for item in sorted(source_dir.rglob("*")):
            if item.is_file():
                tf.add(item, arcname=item.relative_to(source_dir).as_posix())
    return tar_gz_path


def resolve_model_input_device(model: Any) -> Any:
    """Return the active input-embedding device (never tricked by CPU-offloaded vision towers)."""
    try:
        emb = model.get_input_embeddings()
        if emb is not None and hasattr(emb, "weight") and emb.weight is not None:
            return emb.weight.device
    except Exception:
        pass
    for p in model.parameters():
        if getattr(p, "device", None) is not None and str(p.device) != "cpu":
            return p.device
    return next(model.parameters()).device


@contextlib.contextmanager
def maybe_save_activations_on_cpu(model: Any):
    """Stream saved forward-to-backward activation tensors to pinned host RAM for >6B models on <32 GiB GPUs."""
    import torch

    mode = os.environ.get("SAVE_ACT_ON_CPU", "auto").strip().lower()
    use_cpu_act = False
    if torch.cuda.is_available():
        if mode in ("1", "true", "yes"):
            use_cpu_act = True
        elif mode == "auto":
            vram_gib = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
            n_params = sum(p.numel() for p in model.parameters())
            use_cpu_act = vram_gib < 32.0 and n_params > 6_000_000_000
    if use_cpu_act:
        with torch.autograd.graph.save_on_cpu(pin_memory=True):
            yield
    else:
        yield


def load_model_and_tokenizer(
    base_model: str = DEFAULT_BASE_MODEL,
    revision: str = "main",
    dtype: Any = None,
    device_map: Any = "auto",
    hf_token: Optional[str] = None,
    *,
    offload_unused_vision: Optional[bool] = None,
    load_in_4bit: Optional[bool] = None,
) -> Tuple[Any, Any, str]:
    """Load Qwen3.5 / Qwen4 / Gemma4 / Qwen3 causal or multimodal-LM cleanly with optional `HF_TOKEN`."""
    import torch
    import transformers
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    if offload_unused_vision is None:
        offload_unused_vision = os.environ.get("OFFLOAD_VISION_TO_CPU", "0") == "1"
    if load_in_4bit is None:
        load_in_4bit = os.environ.get("LOAD_IN_4BIT", "0") == "1"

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
    if load_in_4bit and torch.cuda.is_available():
        from transformers import BitsAndBytesConfig

        allow_cpu_offload = os.environ.get("ALLOW_4BIT_CPU_OFFLOAD", "0") == "1"
        skip_mods = ["visual", "vision_tower", "vision_model", "audio_tower", "embed_vision"]
        if os.environ.get("QUANTIZE_LM_HEAD", "0") != "1":
            skip_mods.append("lm_head")
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=dtype,
            llm_int8_enable_fp32_cpu_offload=allow_cpu_offload,
            llm_int8_skip_modules=skip_mods,
        )
        if device_map == "auto":
            if allow_cpu_offload:
                vram_mib = int(torch.cuda.get_device_properties(0).total_memory // (1024 * 1024))
                model_kwargs["max_memory"] = {0: f"{max(2048, vram_mib - 1400)}MiB", "cpu": "48GiB"}
            else:
                model_kwargs["device_map"] = {"": 0}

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
        if isinstance(exc, ValueError) and "Unrecognized configuration class" not in str(exc):
            raise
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
            f"[schemashift-sft] AutoModelForCausalLM fallback -> {fallback_cls.__name__} "
            f"(arch={getattr(cfg, 'architectures', 'unknown')}): {exc}",
            flush=True,
        )
        model = _from_pretrained_with_dtype_compat(fallback_cls)

    if model is None and causal_err is not None:
        raise causal_err

    if offload_unused_vision and torch.cuda.is_available():
        offloaded_names: List[str] = []
        for holder in (model, getattr(model, "model", None)):
            if holder is None:
                continue
            for attr in ("visual", "vision_tower", "vision_model", "audio_tower", "embed_vision"):
                sub = getattr(holder, attr, None)
                if sub is not None and isinstance(sub, torch.nn.Module):
                    try:
                        from accelerate.hooks import remove_hook_from_module

                        remove_hook_from_module(sub, recurse=True)
                    except Exception:
                        pass
                    sub.to("cpu")
                    sub.requires_grad_(False)
                    offloaded_names.append(attr)
        if offloaded_names:
            gc.collect()
            torch.cuda.empty_cache()
            print(
                f"[schemashift-sft] Offloaded unused multimodal encoder(s) {offloaded_names} to CPU "
                f"(VRAM allocated: {torch.cuda.memory_allocated() / (1024 ** 3):.2f} GiB).",
                flush=True,
            )

    gen_cfg = getattr(model, "generation_config", None)
    if gen_cfg is not None:
        gen_cfg.temperature = None
        gen_cfg.top_p = None
        gen_cfg.top_k = None

    resolved_rev = getattr(getattr(model, "config", None), "_commit_hash", None) or revision
    return model, tokenizer, str(resolved_rev)


def _select_balanced_train_tasks(gen: Any, total_tasks: int, task_offset: int = 0) -> List[Any]:
    if task_offset <= 0:
        tasks = list(gen.generate_batch("train", total_tasks))
    else:
        tasks = [gen.generate("train", idx) for idx in range(task_offset, task_offset + total_tasks)]
    rng = random.Random(42 + max(0, int(task_offset)))
    rng.shuffle(tasks)
    return tasks


def run_dry_run(
    repo_root: Path,
    env: Any,
    gen: Any,
    to_openai_tools_fn: Any,
    base_model: str,
    base_revision: str,
    sft_tasks_n: int,
    output_path: Path,
) -> Dict[str, Any]:
    """Pure-Python offline verification of trajectory generation, OOD firewall, and `-100` label masking."""
    from rl_foundry.loader import load_product_module

    ont_mod = load_product_module(repo_root, "schemashift-bench", "ontologies")
    gen_helper = load_product_module(repo_root, "schemashift-bench", "generalization")

    sample_n = min(sft_tasks_n, 16)
    tasks = _select_balanced_train_tasks(gen, sample_n)
    sft_rng = random.Random(2026)
    if hasattr(gen_helper, "augment_train_task_ontology"):
        tasks = [gen_helper.augment_train_task_ontology(t, sft_rng, p_schema_aug=0.65, p_opaque_cols=0.45) for t in tasks]
    wrapped_env = gen_helper.AliasedEnvWrapper(env, rng=sft_rng, p_alias=0.65, p_natural_prompt=0.75)
    trajs = build_sft_trajectories(
        wrapped_env,
        tasks,
        to_openai_tools_fn,
        include_think=True,
        system_prompt_builder=lambda schemas: gen_helper.build_diverse_system_prompt(
            schemas, _format_compact_tool_line, rng=sft_rng
        ),
        thought_builder=gen_helper.build_generalized_thought,
    )
    gen_rows = gen_helper.build_generalist_sft_rows(4, seed=2026)
    all_rows = list(trajs) + list(gen_rows)
    assert_zero_ood_leakage(all_rows, ont_mod.get_ood_forbidden_tokens())

    total_tokens = 0
    assistant_tokens = 0
    masked_non_assistant_ok = True
    for traj in all_rows:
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
    lora_r = int(os.environ.get("LORA_R", "32"))
    lora_alpha = int(os.environ.get("LORA_ALPHA", str(lora_r * 2)))
    lora_dropout = float(os.environ.get("LORA_DROPOUT", "0.05"))
    summary = {
        "schema_version": 3,
        "stage": "stage1_sft_coldstart",
        "product_slug": "schemashift-bench",
        "mode": "dry_run",
        "base_model": base_model,
        "base_revision": base_revision,
        "trajectories_checked": len(trajs),
        "generalist_rows_checked": len(gen_rows),
        "oracle_mean_reward": mean_reward,
        "oracle_success_rate": mean_succ,
        "ood_leakage_verified_zero": True,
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
    archive_tar_gz: str = "",
    generalize_train: bool = True,
    generalist_ratio: float = 0.20,
    init_adapter: str = "",
    task_offset: int = 0,
) -> Dict[str, Any]:
    """Execute Stage 1 Calibrated Multi-Turn SFT on Colab GPU (BF16 + LoRA + chunked 128-token CE loss)."""
    import torch
    import torch.nn.functional as F
    from peft import LoraConfig, PeftModel, get_peft_model
    from torch.utils.checkpoint import checkpoint
    from rl_foundry.loader import load_product_module

    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

    use_bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8
    use_fp16 = torch.cuda.is_available() and not use_bf16
    if use_fp16:
        # Turing SM75 (e.g. T4, 64 KB SRAM) overflows `fla` chunk_gated_delta_rule backward (72 KB SRAM);
        # force transformers' exact PyTorch `torch_chunk_gated_delta_rule` autograd implementation.
        for _fla_key in ("fla", "fla.ops", "fla.ops.gated_delta_rule", "fla.modules"):
            sys.modules.setdefault(_fla_key, None)  # type: ignore[arg-type]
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
    import inspect as _inspect

    lora_extra: Dict[str, Any] = {}
    if "exclude_modules" in _inspect.signature(LoraConfig.__init__).parameters:
        lora_extra["exclude_modules"] = r".*(?:visual|vision_tower|vision_model|audio_tower|embed_vision).*"
    if init_adapter and str(init_adapter).strip():
        print(f"[schemashift-sft] Warm-starting trainable Stage-1 LoRA from '{init_adapter}'...", flush=True)
        model = PeftModel.from_pretrained(model, str(init_adapter).strip(), is_trainable=True, token=hf_token or None)
    else:
        peft_cfg = LoraConfig(
            r=lora_r,
            lora_alpha=lora_alpha,
            lora_dropout=lora_dropout,
            target_modules=DEFAULT_LORA_TARGET_MODULES,
            bias="none",
            task_type="CAUSAL_LM",
            **lora_extra,
        )
        model = get_peft_model(model, peft_cfg)
    if use_fp16:
        for p in model.parameters():
            if p.requires_grad:
                p.data = p.data.float()
    model.print_trainable_parameters()

    ont_mod = load_product_module(repo_root, "schemashift-bench", "ontologies")
    print(
        f"[schemashift-sft] Generating {sft_tasks_n} multi-turn trajectories strictly from train split (offset={task_offset})...",
        flush=True,
    )
    train_tasks = _select_balanced_train_tasks(gen, sft_tasks_n, task_offset=task_offset)
    generalist_count = 0
    if generalize_train:
        gen_helper = load_product_module(repo_root, "schemashift-bench", "generalization")
        sft_rng = random.Random(2026 + max(0, int(task_offset)))
        p_schema_aug = float(os.environ.get("SFT_SCHEMA_AUG_PROB", "0.65"))
        p_opaque_cols = float(os.environ.get("SFT_OPAQUE_COL_PROB", "0.45"))
        if hasattr(gen_helper, "augment_train_task_ontology") and (p_schema_aug > 0 or p_opaque_cols > 0):
            train_tasks = [
                gen_helper.augment_train_task_ontology(
                    t, sft_rng, p_schema_aug=p_schema_aug, p_opaque_cols=p_opaque_cols
                )
                for t in train_tasks
            ]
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
    else:
        trajectories = build_sft_trajectories(env, train_tasks, to_openai_tools_fn, include_think=True)

    assert_zero_ood_leakage(trajectories, ont_mod.get_ood_forbidden_tokens())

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
        f"[schemashift-sft] Tokenized {len(tokenized_rows)} trajectories: "
        f"{active_toks}/{total_toks} ({active_toks / max(1, total_toks):.1%}) assistant tokens unmasked; "
        f"max_len={max_tokenized_len} truncated_count={truncated_count}/{len(tokenized_rows)} (limit={max_seq_length}).",
        flush=True,
    )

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
    eff_target_bs = int(os.environ.get("SFT_EFF_BATCH_SIZE", "16"))
    grad_accum = max(1, eff_target_bs // max(1, per_device_bs))

    if hasattr(model, "config"):
        model.config.use_cache = False
    if hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()

    backbone, lm_head = resolve_causal_backbone_and_lm_head(model)

    def _microbatch_token_nll_sum(batch_inputs: Dict[str, Any]) -> Tuple[Any, int]:
        dev = resolve_model_input_device(model)
        in_ids = batch_inputs["input_ids"].to(dev)
        am = batch_inputs["attention_mask"].to(dev)
        labels = batch_inputs["labels"].to(dev)
        shift_all = labels[:, 1:]
        active_cols = torch.nonzero((shift_all != -100).any(dim=0), as_tuple=False).squeeze(-1)
        if active_cols.ndim == 0:
            active_cols = active_cols.unsqueeze(0)
        if active_cols.numel() == 0:
            return None, 0

        if backbone is not None and lm_head is not None:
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

        # Generic fallback if architecture uses custom head layout
        out = model(input_ids=in_ids, attention_mask=am, use_cache=False)
        l_dev = out.logits.device
        kept_logits = out.logits[:, active_cols.to(l_dev), :]
        kept_labels = shift_all[:, active_cols.to(l_dev)]
        active_mask = kept_labels != -100
        act_logits = kept_logits[active_mask]
        act_targets = kept_labels[active_mask]
        n_act = int(act_targets.shape[0])
        if n_act == 0:
            return None, 0
        chunk_nlls = [
            F.cross_entropy(act_logits[c : c + 128].float(), act_targets[c : c + 128], reduction="sum")
            for c in range(0, n_act, 128)
        ]
        return torch.stack(chunk_nlls).sum(), n_act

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
        window_active_tokens = sum(int((mb["labels"][:, 1:] != -100).sum().item()) for mb in mb_slice)
        denom = float(max(1, window_active_tokens))
        step_loss_val = 0.0

        for mb in mb_slice:
            with maybe_save_activations_on_cpu(model):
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
                f"[schemashift-sft] step={opt_step}/{total_opt_steps} loss={step_loss_val:.4f} "
                f"lr={cur_lr:.6e} active_toks={window_active_tokens} peak_vram_gib={peak_gb}",
                flush=True,
            )

    mean_train_loss = sum(running_losses) / max(1, len(running_losses))

    adapter_dir = output_dir / "final_adapter"
    adapter_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    print(f"[schemashift-sft] Saved Stage-1 LoRA adapter to {adapter_dir}", flush=True)

    archived_path: Optional[str] = None
    if archive_tar_gz:
        tar_out = archive_directory_tar_gz(adapter_dir, Path(archive_tar_gz))
        archived_path = str(tar_out)
        print(f"[schemashift-sft] Packed adapter archive for Drive Mirror staging: {tar_out}", flush=True)

    if staging_repo and hf_token:
        model.push_to_hub(staging_repo, token=hf_token, private=True)
        tokenizer.push_to_hub(staging_repo, token=hf_token, private=True)
        print(f"[schemashift-sft] Pushed private Stage-1 adapter to {staging_repo}", flush=True)

    summary = {
        "schema_version": 3,
        "stage": "stage1_sft_coldstart",
        "product_slug": "schemashift-bench",
        "mode": "gpu_train",
        "base_model": base_model,
        "base_revision": resolved_rev,
        "sft_tasks": len(trajectories),
        "generalize_train": generalize_train,
        "generalist_replay_rows": generalist_count,
        "ood_leakage_verified_zero": True,
        "assistant_token_ratio": round(active_toks / max(1, total_toks), 4),
        "truncated_count": truncated_count,
        "max_tokenized_len": max_tokenized_len,
        "warmup_steps": warmup_steps,
        "train_loss": round(float(mean_train_loss), 4),
        "adapter_dir": str(adapter_dir),
        "archive_tar_gz": archived_path,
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
    parser = argparse.ArgumentParser(description="Stage 1 Calibrated Multi-Turn SFT for SchemaShift-Bench v1.0.0")
    parser.add_argument("--base-model", default=os.environ.get("BASE_MODEL", DEFAULT_BASE_MODEL))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument("--sft-tasks", type=int, default=int(os.environ.get("SFT_TASKS", "480")))
    parser.add_argument("--task-offset", type=int, default=int(os.environ.get("SFT_TASK_OFFSET", "0")))
    parser.add_argument("--init-adapter", default=os.environ.get("SFT_INIT_ADAPTER", ""))
    parser.add_argument("--epochs", type=float, default=float(os.environ.get("SFT_EPOCHS", "1.5")))
    parser.add_argument("--lr", type=float, default=float(os.environ.get("SFT_LR", "4e-5")))
    parser.add_argument(
        "--max-seq-length",
        type=int,
        default=int(os.environ.get("MAX_SEQ_LENGTH", str(DEFAULT_MAX_SEQ_LENGTH))),
    )
    parser.add_argument("--output-dir", default=os.environ.get("SFT_OUTPUT_DIR", "/content/schemashift_sft_out"))
    parser.add_argument("--archive-tar-gz", default=os.environ.get("ARCHIVE_TAR_GZ", ""))
    parser.add_argument("--eval-output", default=os.environ.get("EVAL_OUTPUT", "/content/schemashift_sft_summary.json"))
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
        default=float(os.environ.get("GENERALIST_RATIO", "0.48")),
    )
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "1") == "1"))
    args, _ = parser.parse_known_args(argv)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "schemashift-bench", "env")
    gen_mod = load_product_module(repo_root, "schemashift-bench", "generator")
    env = env_mod.SchemaShiftEnv()
    gen = gen_mod.SchemaShiftGenerator()

    staging_repo = os.environ.get("HF_STAGING_REPO", "")
    hf_token = os.environ.get("HF_TOKEN", "")
    eval_output = Path(args.eval_output)

    try:
        print(
            f"[schemashift-sft] repo={repo_root} model={args.base_model}@{args.revision} "
            f"dry_run={args.dry_run} sft_tasks={args.sft_tasks}",
            flush=True,
        )
        if args.dry_run:
            summary = run_dry_run(
                repo_root=repo_root,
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
            archive_tar_gz=args.archive_tar_gz,
            generalize_train=args.generalize_train,
            generalist_ratio=args.generalist_ratio,
            init_adapter=args.init_adapter,
            task_offset=args.task_offset,
        )
        print(json.dumps(summary, indent=2), flush=True)
        return 0
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())
