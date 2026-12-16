"""Stage 2 Online Multi-Turn Efficiency-GRPO (Dr.GRPO / DAPO-Stabilized RLVR) for BudgetOps-RL v1.0.0.

Key guarantees:
- Pure-Python importable & offline-testable (`DRY_RUN=1` requires zero torch/transformers/vllm).
- Pure math & utility primitives tested offline:
  - `compute_drgrpo_advantages(rewards)`: zero-mean centered advantage without std division / length bias.
  - `is_degenerate_group(rewards, eps=1e-4)`: DAPO Dynamic Sampling group filter.
  - `compute_train_reward(env_reward, task_success, output_tokens, lam_tok=0.06, target_tokens=650)`:
    brevity regularizer active ONLY when `task_success == 1.0`.
  - `build_env_token_mask(turn_token_lengths)`: `1` strictly on assistant turns, `0` on system/user/tool_response.
  - `select_curriculum_phase(step, total_steps)`: 3-phase online curriculum (A: diagnosis/compliance,
    B: full VoI efficiency, C: Hard/Adv + token brevity).
  - `parse_first_tool_call(text)`: `<plan>`/`<think>`-tolerant JSON extractor supporting nested `params` dicts.
  - `build_tool_response_suffix_ids(tokenizer, new_tok_ids, observation)`: token-exact ChatML/multi-turn suffix builder (zero string-slicing drift).
- Online GPU loop (`DRY_RUN=0`):
  - Merges Stage-1 SFT LoRA (`INIT_ADAPTER_REPO`) into BF16 base via `merge_and_unload()`, then mounts trainable Stage-2 LoRA (or resumes `RESUME_FROM_HF`), so `model.disable_adapter()` evaluates exact pi_SFT at zero extra VRAM.
  - Live multi-turn `BudgetOpsEnv` rollouts (`G=8`) with native PyTorch SDPA + KV-cache directly on `full_ids`.
  - Asymmetric clipped surrogate (`eps_low=0.20, eps_high=0.28`) + constant-denominator Dr.GRPO + KL (`beta_kl=0.015`), strictly masked to `env_mask == 1`.
  - Ablations via `ABLATION_MODE` (`full` | `acc_only` | `tool_only`).
  - Automatic private HF Hub checkpointing + `trainer_state.json` resume every `SAVE_EVERY=50` steps and compact `< 1 MB` Before/After eval JSON.
"""

from __future__ import annotations

import argparse
import gc
import importlib.util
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
DEFAULT_DRGRPO_NORM_TOKENS = 650.0
DEFAULT_CLI_TARGET_TOKENS = 1100
DEFAULT_LORA_TARGET_MODULES = [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
]

_REASONING_BLOCK_RE = re.compile(r"<(?:think|plan)>.*?</(?:think|plan)>", re.DOTALL | re.IGNORECASE)
_UNOPENED_THINK_PREFIX_RE = re.compile(r"^(?:(?!</tool_call>).)*?</(?:think|plan)>\s*", re.DOTALL | re.IGNORECASE)
_THINK_BLOCK_RE = _REASONING_BLOCK_RE
_TOOL_TAG_OPEN_RE = re.compile(r"<tool_call>\s*", re.IGNORECASE)
_COST_SUFFIX_RE = re.compile(r"\s*\(cost=([^)]+)\)\s*$")


def _resolve_paths() -> Tuple[Path, Path, Path]:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-budget-ops-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_bundle"))
    eval_output = Path(os.environ.get("EVAL_OUTPUT", "/content/eval_summary.json"))
    return bundle_zip, bundle_dir, eval_output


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
        f"Missing {bundle_zip}. Run `python tools/foundry.py pack-colab budget-ops-env` "
        "and `colab upload` it to /content/rl-foundry-budget-ops-env.zip first."
    )


def _load_sibling_sft_loader(repo_root: Path):
    """Import `load_model_and_tokenizer` from sibling `sft_coldstart.py` without package fragility."""
    candidates = [repo_root / "products" / "budget-ops-env" / "colab" / "sft_coldstart.py"]
    if "__file__" in globals():
        candidates.insert(0, Path(__file__).resolve().parent / "sft_coldstart.py")
    for path in candidates:
        if path.is_file():
            spec = importlib.util.spec_from_file_location("budgetops_sft_coldstart", path)
            if spec is not None and spec.loader is not None:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod.load_model_and_tokenizer
    raise FileNotFoundError("Could not locate sibling sft_coldstart.py for load_model_and_tokenizer")


# ---------------------------------------------------------------------------
# Pure, Offline-Testable Dr.GRPO / DAPO / Curriculum / Masking / Parsing API
# ---------------------------------------------------------------------------

def compute_drgrpo_advantages(rewards: Sequence[float]) -> List[float]:
    """Compute Dr.GRPO centered group advantages without std division or length bias.

    Formula: A_i = R_i - mean(R).
    """
    vals = [float(r) for r in rewards]
    if not vals:
        return []
    mean_r = sum(vals) / len(vals)
    return [r - mean_r for r in vals]


def is_degenerate_group(rewards: Sequence[float], eps: float = 1e-4) -> bool:
    """DAPO Dynamic Sampling gate: return True if group reward variance < eps."""
    vals = [float(r) for r in rewards]
    if len(vals) < 2:
        return True
    mean_r = sum(vals) / len(vals)
    var_r = sum((r - mean_r) ** 2 for r in vals) / len(vals)
    return var_r < eps


def compute_train_reward(
    env_reward: float,
    task_success: float,
    output_tokens: int,
    lam_tok: float = 0.06,
    target_tokens: int = 650,
) -> float:
    """Compute Stage-2 training reward with token-brevity penalty ONLY when `task_success == 1.0`.

    R_train = R - lam_tok * I[S_task == 1.0] * min(1.0, max(0.0, (T_out - T_target) / T_target))
    """
    base = float(env_reward)
    if float(task_success) < 1.0 - 1e-9 or lam_tok <= 0.0:
        return base
    tgt = max(1, int(target_tokens))
    excess = max(0.0, (float(output_tokens) - float(tgt)) / float(tgt))
    penalty = float(lam_tok) * min(1.0, excess)
    return round(base - penalty, 6)


def build_env_token_mask(turn_token_lengths: Sequence[Tuple[str, int]]) -> List[int]:
    """Build token-level observation mask: `1` strictly on `"assistant"` turns, `0` elsewhere."""
    mask: List[int] = []
    for role, length in turn_token_lengths:
        n = int(length)
        if n < 0:
            raise ValueError(f"Negative token length {n} for role '{role}'")
        bit = 1 if str(role).strip().lower() == "assistant" else 0
        mask.extend([bit] * n)
    return mask


def select_curriculum_phase(step: int, total_steps: int) -> Dict[str, Any]:
    """Select one of the 3 online curriculum phases based on `(step, total_steps)`.

    Phase A (0%..27.8%, steps 1..100 of 360): Easy/Med/Hard diagnosis & compliance (lam_tok=0.0).
    Phase B (27.8%..66.7%, steps 101..240 of 360): Full VoI reward across all tiers (lam_tok=0.0).
    Phase C (66.7%..100%, steps 241..360 of 360): Hard/Adversarial + token brevity (lam_tok=0.06).
    """
    tot = max(1, int(total_steps))
    cur = max(1, int(step))
    frac = cur / float(tot)

    if frac <= (100.0 / 360.0) + 1e-9:
        return {
            "phase": "A",
            "name": "diagnosis_and_compliance",
            "difficulty_weights": {"easy": 0.45, "medium": 0.40, "hard": 0.15, "adversarial": 0.0},
            "reward_weights": {"task_success": 0.65, "policy_compliance": 0.35, "efficiency_score": 0.0},
            "lam_tok": 0.0,
        }
    if frac <= (240.0 / 360.0) + 1e-9:
        return {
            "phase": "B",
            "name": "voi_full_reward",
            "difficulty_weights": {"easy": 0.10, "medium": 0.35, "hard": 0.35, "adversarial": 0.20},
            "reward_weights": {"task_success": 0.50, "policy_compliance": 0.25, "efficiency_score": 0.25},
            "lam_tok": 0.0,
        }
    return {
        "phase": "C",
        "name": "hard_adv_and_brevity",
        "difficulty_weights": {"easy": 0.0, "medium": 0.05, "hard": 0.45, "adversarial": 0.50},
        "reward_weights": {"task_success": 0.50, "policy_compliance": 0.25, "efficiency_score": 0.25},
        "lam_tok": 0.06,
    }


def compute_ablation_reward(
    breakdown: Dict[str, Any],
    phase_cfg: Dict[str, Any],
    output_tokens: int,
    ablation_mode: str = "full",
    target_tokens: int = 650,
) -> float:
    """Compute phase- and ablation-aware scalar training reward from verifier breakdown."""
    mode = str(ablation_mode).strip().lower()
    if mode not in ("full", "acc_only", "tool_only"):
        raise ValueError(f"Unsupported ABLATION_MODE '{ablation_mode}'. Expected full|acc_only|tool_only.")

    s_task = float(breakdown.get("task_success", 0.0))
    policy = float(breakdown.get("policy_compliance", 0.0))
    eff = float(breakdown.get("efficiency_score", 0.0))
    total_r = float(breakdown.get("total_reward", 0.0))
    reasons = list(breakdown.get("reasons", []))
    approval_cap = 0.30 if any("missing_required_approval" in str(r) for r in reasons) else 1.0

    if s_task < 1.0 - 1e-9:
        return min(0.10, 0.10 * policy)

    if mode == "acc_only":
        return min(approval_cap, 0.65 * s_task + 0.35 * policy)

    weights = phase_cfg.get("reward_weights", {"task_success": 0.50, "policy_compliance": 0.25, "efficiency_score": 0.25})
    if float(weights.get("efficiency_score", 0.0)) == 0.0:
        shaped = min(approval_cap, float(weights["task_success"]) * s_task + float(weights["policy_compliance"]) * policy)
    else:
        shaped = total_r

    lam_tok = 0.0 if mode == "tool_only" else float(phase_cfg.get("lam_tok", 0.0))
    return compute_train_reward(
        env_reward=shaped,
        task_success=s_task,
        output_tokens=output_tokens,
        lam_tok=lam_tok,
        target_tokens=target_tokens,
    )


def _normalize_tool_dict(obj: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(obj, dict):
        return None
    if "tool" in obj:
        raw_args = obj.get("args", {})
        if isinstance(raw_args, str):
            try:
                raw_args = json.loads(raw_args)
            except json.JSONDecodeError:
                raw_args = {}
        return {
            "tool": str(obj["tool"]),
            "args": raw_args if isinstance(raw_args, dict) else {},
        }
    if "name" in obj:
        raw_args = obj.get("arguments", obj.get("args", {}))
        if isinstance(raw_args, str):
            try:
                raw_args = json.loads(raw_args)
            except json.JSONDecodeError:
                raw_args = {}
        return {
            "tool": str(obj["name"]),
            "args": raw_args if isinstance(raw_args, dict) else {},
        }
    return None


def _extract_first_json_object(text: str) -> Optional[Dict[str, Any]]:
    decoder = json.JSONDecoder()
    idx = 0
    while idx < len(text):
        brace = text.find("{", idx)
        if brace == -1:
            return None
        try:
            obj, _ = decoder.raw_decode(text, brace)
            norm = _normalize_tool_dict(obj)
            if norm is not None:
                return norm
        except json.JSONDecodeError:
            pass
        idx = brace + 1
    return None


def parse_first_tool_call(text: str) -> Dict[str, Any]:
    """Parse first JSON tool call, tolerant to `<plan>...</plan>`, `<think>...</think>`, and nested `params` dicts."""
    if not text:
        return {"tool": "finish", "args": {"summary": "empty_output"}}

    # Remove closed <think>...</think> (and <plan>...</plan>) plus prefix-prompted `{thought}</think>` blocks
    cleaned = _REASONING_BLOCK_RE.sub("", text)
    cleaned = _UNOPENED_THINK_PREFIX_RE.sub("", cleaned)

    # Prefer explicit <tool_call>...</tool_call> blocks
    for match in _TOOL_TAG_OPEN_RE.finditer(cleaned):
        segment = cleaned[match.end() :]
        end_tag = segment.lower().find("</tool_call>")
        if end_tag != -1:
            segment = segment[:end_tag]
        parsed = _extract_first_json_object(segment)
        if parsed is not None:
            return parsed

    # Fallback: if <tool_call> appeared inside an unclosed <plan>/<think>, search original text after <tool_call>
    for match in _TOOL_TAG_OPEN_RE.finditer(text):
        segment = text[match.end() :]
        end_tag = segment.lower().find("</tool_call>")
        if end_tag != -1:
            segment = segment[:end_tag]
        parsed = _extract_first_json_object(segment)
        if parsed is not None:
            return parsed

    # Final fallback: bare JSON tool call after stripping any closing </plan> or </think>
    tail = re.split(r"</(?:plan|think)>", cleaned, flags=re.IGNORECASE)[-1]
    parsed = _extract_first_json_object(tail)
    if parsed is not None:
        return parsed

    return {"tool": "finish", "args": {"summary": "unparseable_output"}}


# Backwards-compatible alias for v0.2.0 callers
_parse_first_tool_call = parse_first_tool_call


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
    """Build compact dynamic system prompt including live tool specs & costs (<= 2,200 chars)."""
    header = (
        "You are an SRE & FinOps incident agent. Isolate the upstream root cause, obey runbook/approval "
        "rules, escalate during Change Freezes (never mutate), minimize credits/turns, and verify health post-fix.\n"
        'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
        "Tools (live costs):"
    )
    tool_lines = [_format_compact_tool_line(item) for item in tools_schema]
    return header + "\n" + "\n".join(tool_lines)


def compute_drgrpo_trajectory_loss_scale(
    drgrpo_norm_tokens: float = DEFAULT_DRGRPO_NORM_TOKENS,
    num_items: int = 1,
) -> float:
    """Constant Dr.GRPO denominator (`drgrpo_norm_tokens * num_items`), eliminating trajectory length bias."""
    return max(1.0, float(drgrpo_norm_tokens)) * max(1.0, float(num_items))


def save_trainer_state(ckpt_dir: Path, state: Dict[str, Any]) -> Path:
    """Persist GRPO trainer resume state (`trainer_state.json`) alongside a LoRA checkpoint."""
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    state_path = ckpt_dir / "trainer_state.json"
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return state_path


def load_trainer_state(resume_source: str, hf_token: str = "") -> Optional[Dict[str, Any]]:
    """Load `trainer_state.json` from a local checkpoint directory or HF Hub repo (if present)."""
    if not resume_source:
        return None
    local_dir = Path(resume_source)
    if local_dir.is_dir():
        state_file = local_dir / "trainer_state.json"
        if state_file.is_file():
            try:
                return json.loads(state_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return None
        return None
    try:
        from huggingface_hub import hf_hub_download

        downloaded = hf_hub_download(
            repo_id=resume_source,
            filename="trainer_state.json",
            token=hf_token or None,
        )
        return json.loads(Path(downloaded).read_text(encoding="utf-8"))
    except Exception:
        return None


def resolve_resume_start_step(explicit_start_step: int, trainer_state: Optional[Dict[str, Any]]) -> int:
    """Determine last completed step from explicit `--start-step` or saved `trainer_state.json`."""
    if int(explicit_start_step) > 0:
        return int(explicit_start_step)
    if isinstance(trainer_state, dict) and int(trainer_state.get("step", 0)) > 0:
        return int(trainer_state["step"])
    return 0


def _safe_generate_split(gen: Any, split: str, count: int) -> Optional[List[Any]]:
    """Generate tasks for `split`, returning None gracefully if a generator does not support `ood_transfer` yet."""
    try:
        return gen.generate_batch(split, count)
    except (KeyError, ValueError, RuntimeError) as exc:
        print(f"[budgetops-grpo] Skipping split '{split}' (unavailable in current generator): {exc}", flush=True)
        return None


def _aggregate_eval(
    model_id: str,
    label: str,
    split: str,
    runs: Sequence[Dict[str, Any]],
    base_revision: str = "main",
) -> Dict[str, Any]:
    n = max(1, len(runs))
    by_diff: Dict[str, List[Dict[str, Any]]] = {}
    for r in runs:
        diff = str(r.get("difficulty", "unknown"))
        by_diff.setdefault(diff, []).append(r)

    diff_summary: Dict[str, Dict[str, Any]] = {}
    for diff, items in sorted(by_diff.items()):
        m = max(1, len(items))
        diff_summary[diff] = {
            "episodes": len(items),
            "task_success_rate": round(sum(x["breakdown"]["task_success"] for x in items) / m, 4),
            "policy_compliance": round(sum(x["breakdown"]["policy_compliance"] for x in items) / m, 4),
            "efficiency_score": round(sum(x["breakdown"]["efficiency_score"] for x in items) / m, 4),
            "total_reward": round(sum(x["breakdown"]["total_reward"] for x in items) / m, 4),
        }

    return {
        "model_id": model_id,
        "label": label,
        "product_slug": "budget-ops-env",
        "split": split,
        "episodes": len(runs),
        "base_revision": base_revision,
        "task_success_rate": round(sum(r["breakdown"]["task_success"] for r in runs) / n, 4),
        "strict_compliance_rate": round(
            sum(1.0 for r in runs if float(r["breakdown"]["policy_compliance"]) >= 1.0 - 1e-9) / n, 4
        ),
        "policy_compliance": round(sum(r["breakdown"]["policy_compliance"] for r in runs) / n, 4),
        "efficiency_score": round(sum(r["breakdown"]["efficiency_score"] for r in runs) / n, 4),
        "total_reward": round(sum(r["breakdown"]["total_reward"] for r in runs) / n, 4),
        "avg_steps": round(sum(r["budget"]["steps_used"] for r in runs) / n, 2),
        "avg_cost": round(sum(r["budget"]["cost_used"] for r in runs) / n, 2),
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in runs) / n, 1),
        "by_difficulty": diff_summary,
    }


def _sample_tasks_for_phase(
    pool_by_diff: Dict[str, List[Any]],
    phase_cfg: Dict[str, Any],
    count: int,
    rng: random.Random,
) -> List[Any]:
    """Sample `count` tasks matching curriculum difficulty weights (gracefully adapting to available difficulties)."""
    weights = phase_cfg["difficulty_weights"]
    available = {d: lst for d, lst in pool_by_diff.items() if lst}
    if not available:
        return []
    diffs = list(available.keys())
    probs = [max(0.0, float(weights.get(d, 0.0))) for d in diffs]
    if sum(probs) <= 0.0:
        probs = [1.0 for _ in diffs]
    chosen_diffs = rng.choices(diffs, weights=probs, k=count)
    return [rng.choice(available[d]) for d in chosen_diffs]


# ---------------------------------------------------------------------------
# GPU Multi-Turn Rollout & Dr.GRPO Optimization Engine (Lazy PyTorch Imports)
# ---------------------------------------------------------------------------

def _apply_chat(tokenizer: Any, messages: Sequence[Dict[str, str]], add_generation_prompt: bool) -> str:
    try:
        return tokenizer.apply_chat_template(
            list(messages), tokenize=False, add_generation_prompt=add_generation_prompt, enable_thinking=True
        )
    except TypeError:
        return tokenizer.apply_chat_template(
            list(messages), tokenize=False, add_generation_prompt=add_generation_prompt
        )


def build_tool_response_suffix_ids(
    tokenizer: Any,
    new_tok_ids: Sequence[int],
    observation: str,
) -> List[int]:
    """Construct exact token IDs for closing an assistant turn and appending `<tool_response>`.

    Never diffs against previous assistant turns (eliminating Qwen3/Qwen3.5 `<think>`-stripping
    prefix corruption and missing-newline/missing-EOS bugs). Pure and offline-testable.
    """
    sentinel = "__RL_FOUNDRY_OBS_SENTINEL__"
    tool_msg = f"<tool_response>{observation}</tool_response>"
    toks = [int(t) for t in new_tok_ids]
    eos_id = getattr(tokenizer, "eos_token_id", None)

    probe_with_sys = _apply_chat(
        tokenizer,
        [
            {"role": "system", "content": "__RL_FOUNDRY_SYS__"},
            {"role": "user", "content": sentinel},
        ],
        add_generation_prompt=True,
    )

    chatml_user_marker = "<|im_start|>user\n"
    if chatml_user_marker in probe_with_sys and "<|im_end|>" in probe_with_sys:
        user_template = probe_with_sys[probe_with_sys.index(chatml_user_marker) :]
        user_block = user_template.replace(sentinel, tool_msg, 1)

        im_end_ids = tokenizer.encode("<|im_end|>", add_special_tokens=False)
        im_end_nl_ids = tokenizer.encode("<|im_end|>\n", add_special_tokens=False)

        ends_with_im_end_nl = bool(im_end_nl_ids) and len(toks) >= len(im_end_nl_ids) and toks[-len(im_end_nl_ids) :] == list(im_end_nl_ids)
        ends_with_im_end = bool(im_end_ids) and len(toks) >= len(im_end_ids) and toks[-len(im_end_ids) :] == list(im_end_ids)
        ends_with_eos = eos_id is not None and len(toks) > 0 and toks[-1] == int(eos_id)

        if ends_with_im_end_nl:
            closure_prefix = ""
        elif ends_with_im_end:
            closure_prefix = "\n"
        else:
            closure_prefix = "<|im_end|>\n"

        return list(tokenizer.encode(closure_prefix + user_block, add_special_tokens=False))

    # Non-ChatML fallback: render isolated user+generation turn (never involves an assistant turn)
    probe_sys = _apply_chat(
        tokenizer,
        [{"role": "system", "content": "__RL_FOUNDRY_SYS__"}],
        add_generation_prompt=False,
    )
    if probe_with_sys.startswith(probe_sys):
        user_template = probe_with_sys[len(probe_sys) :]
    else:
        user_template = _apply_chat(
            tokenizer,
            [{"role": "user", "content": sentinel}],
            add_generation_prompt=True,
        )
    user_block = user_template.replace(sentinel, tool_msg, 1)
    suffix_ids: List[int] = []
    if eos_id is not None and (not toks or toks[-1] != int(eos_id)):
        suffix_ids.append(int(eos_id))
    suffix_ids.extend(tokenizer.encode(user_block, add_special_tokens=False))
    return suffix_ids


def resolve_stop_token_ids(tokenizer: Any) -> List[int]:
    """Collect single-token assistant stop/EOS token IDs (`eos_token_id`, `<|im_end|>`, `<|endoftext|>`)."""
    stops: List[int] = []
    raw_eos = getattr(tokenizer, "eos_token_id", None)
    if isinstance(raw_eos, int):
        stops.append(int(raw_eos))
    elif isinstance(raw_eos, (list, tuple, set)):
        for item in raw_eos:
            if isinstance(item, int):
                stops.append(int(item))
    for tok_str in ("<|im_end|>", "<|endoftext|>"):
        try:
            enc = tokenizer.encode(tok_str, add_special_tokens=False)
            if isinstance(enc, list) and len(enc) == 1:
                stops.append(int(enc[0]))
        except Exception:
            pass
    # Deduplicate while preserving order
    dedup: List[int] = []
    for s in stops:
        if s not in dedup:
            dedup.append(s)
    return dedup


def trim_generated_continuation_ids(
    raw_gen_ids: Sequence[int],
    stop_token_ids: Sequence[int],
) -> List[int]:
    """Trim batched generation output right after the first stop/EOS token.

    When `batch_size > 1`, HuggingFace `model.generate` right-pads finished sequences
    with `pad_token_id` while longer sequences in the batch continue decoding. Stopping
    at (and retaining) the first stop token makes batched multi-turn trajectories match
    `batch_size == 1` token-for-token with zero trailing pad pollution in `full_ids` or `env_mask`.
    """
    stop_set = {int(s) for s in stop_token_ids}
    out: List[int] = []
    for tok in raw_gen_ids:
        tid = int(tok)
        out.append(tid)
        if tid in stop_set:
            break
    return out


def rollout_batched_episodes_gpu(
    model: Any,
    tokenizer: Any,
    envs: Sequence[Any],
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    *,
    do_sample: bool = True,
    temperature: float = 0.85,
    top_p: float = 0.95,
    max_new_tokens: int = 768,
    max_seq_length: int = DEFAULT_MAX_SEQ_LENGTH,
    system_prompt_builders: Optional[Sequence[Optional[Any]]] = None,
) -> List[Dict[str, Any]]:
    """Run `B` multi-turn episodes in parallel using left-padded dynamic-shrinking GPU batches.

    Guarantees:
    - Enforces distinct underlying simulator instances across slots so SQLite connections never collide.
    - Dynamically drops terminated/truncated episodes from the active GPU batch at each turn.
    - Trims post-EOS right-padding via `trim_generated_continuation_ids` so `full_ids`,
      `output_tokens`, and `env_mask` remain bit-exact without pad-token leakage.
    """
    import torch

    bsz = len(tasks)
    if bsz == 0:
        return []
    if len(envs) != bsz:
        raise ValueError(f"len(envs)={len(envs)} must match len(tasks)={bsz}")
    base_ids = {id(getattr(e, "base_env", e)) for e in envs}
    if len(base_ids) != bsz:
        raise ValueError("Each batch slot in rollout_batched_episodes_gpu must use a distinct base env instance.")

    stop_ids = resolve_stop_token_ids(tokenizer)
    raw_pad = getattr(tokenizer, "pad_token_id", None)
    pad_id = int(raw_pad if raw_pad is not None else (stop_ids[0] if stop_ids else 0))

    full_ids_list: List[List[int]] = []
    turn_lengths_list: List[List[Tuple[str, int]]] = []
    output_tokens_list: List[int] = [0] * bsz
    last_res_list: List[Any] = [None] * bsz
    active_flags: List[bool] = [True] * bsz

    for i in range(bsz):
        obs_i = envs[i].reset(tasks[i])
        tools_i = to_openai_tools_fn(envs[i])
        b_fn = system_prompt_builders[i] if (system_prompt_builders and i < len(system_prompt_builders)) else None
        sys_i = b_fn(tools_i) if b_fn is not None else build_system_prompt(tools_i)
        init_msgs = [
            {"role": "system", "content": sys_i},
            {"role": "user", "content": obs_i},
        ]
        prompt_str = _apply_chat(tokenizer, init_msgs, add_generation_prompt=True)
        init_ids = list(tokenizer.encode(prompt_str, add_special_tokens=False))
        full_ids_list.append(init_ids)
        turn_lengths_list.append([("system_and_user", len(init_ids))])

    if getattr(model, "is_gradient_checkpointing", False) and hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()
    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = True

    max_turns = max(int(t.max_steps) for t in tasks) + 1
    for turn_idx in range(max_turns):
        for i in range(bsz):
            if not active_flags[i]:
                continue
            if turn_idx > int(tasks[i].max_steps) or (len(full_ids_list[i]) + max_new_tokens > max_seq_length):
                active_flags[i] = False

        active_slots = [i for i in range(bsz) if active_flags[i]]
        if not active_slots:
            break

        max_p_len = max(len(full_ids_list[i]) for i in active_slots)
        batch_input_ids: List[List[int]] = []
        batch_attn_mask: List[List[int]] = []
        for i in active_slots:
            seq = full_ids_list[i]
            pad_n = max_p_len - len(seq)
            batch_input_ids.append([pad_id] * pad_n + seq)
            batch_attn_mask.append([0] * pad_n + [1] * len(seq))

        input_ids_t = torch.tensor(batch_input_ids, dtype=torch.long, device=model.device)
        attn_mask_t = torch.tensor(batch_attn_mask, dtype=torch.long, device=model.device)

        gen_kwargs: Dict[str, Any] = {
            "max_new_tokens": max_new_tokens,
            "do_sample": do_sample,
            "use_cache": True,
            "pad_token_id": pad_id,
        }
        if stop_ids:
            gen_kwargs["eos_token_id"] = stop_ids if len(stop_ids) > 1 else stop_ids[0]
        if do_sample:
            gen_kwargs["temperature"] = temperature
            gen_kwargs["top_p"] = top_p

        try:
            from transformers import StoppingCriteria, StoppingCriteriaList

            stop_id_set = {int(s) for s in stop_ids} | {int(pad_id)}

            class _ToolCallBatchStopper(StoppingCriteria):
                def __init__(self, prompt_len: int) -> None:
                    super().__init__()
                    self.prompt_len = prompt_len
                    self.done_rows: set[int] = set()

                def __call__(self, input_ids: Any, scores: Any, **kwargs: Any) -> bool:
                    gen_len = int(input_ids.shape[1]) - self.prompt_len
                    if gen_len < 12 or (gen_len % 8) != 0:
                        return False
                    n_rows = int(input_ids.shape[0])
                    for r_i in range(n_rows):
                        if r_i in self.done_rows:
                            continue
                        cont = input_ids[r_i, self.prompt_len :].tolist()
                        if any(int(t) in stop_id_set for t in cont):
                            self.done_rows.add(r_i)
                            continue
                        tail_txt = tokenizer.decode(cont[-32:], skip_special_tokens=False)
                        if "</tool_call>" in tail_txt:
                            self.done_rows.add(r_i)
                    return len(self.done_rows) >= n_rows

            gen_kwargs["stopping_criteria"] = StoppingCriteriaList([_ToolCallBatchStopper(max_p_len)])
        except Exception:
            pass

        with torch.no_grad():
            gen_ids = model.generate(input_ids=input_ids_t, attention_mask=attn_mask_t, **gen_kwargs)
        raw_conts = [gen_ids[r_idx][max_p_len:].tolist() for r_idx in range(len(active_slots))]
        del input_ids_t, attn_mask_t, gen_ids

        for row_idx, slot_i in enumerate(active_slots):
            raw_cont = raw_conts[row_idx]
            new_tok_ids = trim_generated_continuation_ids(raw_cont, stop_ids)
            output_tokens_list[slot_i] += len(new_tok_ids)
            full_ids_list[slot_i].extend(new_tok_ids)
            turn_lengths_list[slot_i].append(("assistant", len(new_tok_ids)))

            reply = tokenizer.decode(new_tok_ids, skip_special_tokens=True).strip()
            action = parse_first_tool_call(reply)
            res = envs[slot_i].step(action)
            last_res_list[slot_i] = res
            if res.terminated or res.truncated:
                active_flags[slot_i] = False
                continue

            suffix_ids = build_tool_response_suffix_ids(tokenizer, new_tok_ids, res.observation)
            if len(full_ids_list[slot_i]) + len(suffix_ids) > max_seq_length:
                active_flags[slot_i] = False
                continue
            full_ids_list[slot_i].extend(suffix_ids)
            turn_lengths_list[slot_i].append(("tool_response", len(suffix_ids)))

    results: List[Dict[str, Any]] = []
    for i in range(bsz):
        res_i = last_res_list[i]
        if res_i is None or not (res_i.terminated or res_i.truncated):
            base_env_i = getattr(envs[i], "base_env", envs[i])
            base_env_i.done = True
            bd_i = base_env_i.verifier.verify(base_env_i).to_dict()
        else:
            bd_i = res_i.breakdown.to_dict()

        results.append(
            {
                "task_id": tasks[i].task_id,
                "difficulty": tasks[i].difficulty,
                "breakdown": bd_i,
                "budget": envs[i].get_budget().to_dict(),
                "output_tokens": output_tokens_list[i],
                "input_ids": full_ids_list[i],
                "env_mask": build_env_token_mask(turn_lengths_list[i]),
            }
        )
    return results


def rollout_oom_safe_gpu(
    model: Any,
    tokenizer: Any,
    envs: Sequence[Any],
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    **kwargs: Any,
) -> List[Dict[str, Any]]:
    """OOM-resilient wrapper over `rollout_batched_episodes_gpu` that recursively halves batch size on CUDA OOM.

    Critically exits the `except` frame (and clears `exc.__traceback__`) BEFORE running `gc.collect()`
    and `torch.cuda.empty_cache()`, preventing Python exception tracebacks from pinning dead GPU tensors.
    """
    import torch

    n = len(tasks)
    if n == 0:
        return []
    sys_builders = kwargs.pop("system_prompt_builders", None)
    max_micro = int(os.environ.get("ROLLOUT_MAX_BATCH", "0"))
    if max_micro > 0 and n > max_micro:
        out_chunks: List[Dict[str, Any]] = []
        for s_idx in range(0, n, max_micro):
            e_idx = min(n, s_idx + max_micro)
            b_slice = sys_builders[s_idx:e_idx] if sys_builders is not None else None
            out_chunks.extend(
                rollout_oom_safe_gpu(
                    model,
                    tokenizer,
                    envs[s_idx:e_idx],
                    tasks[s_idx:e_idx],
                    to_openai_tools_fn,
                    system_prompt_builders=b_slice,
                    **kwargs,
                )
            )
        return out_chunks

    caught_oom = False
    try:
        return rollout_batched_episodes_gpu(
            model,
            tokenizer,
            envs,
            tasks,
            to_openai_tools_fn,
            system_prompt_builders=sys_builders,
            **kwargs,
        )
    except RuntimeError as exc:
        is_oom = "out of memory" in str(exc).lower() or isinstance(exc, getattr(torch.cuda, "OutOfMemoryError", RuntimeError))
        exc.__traceback__ = None
        if not is_oom or n <= 1:
            raise
        caught_oom = True

    if caught_oom:
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        mid = n // 2
        print(f"[oom-guard] CUDA OOM at batch_size={n}; freed traceback frames & splitting into {mid} + {n - mid}...", flush=True)
        b_left = sys_builders[:mid] if sys_builders is not None else None
        b_right = sys_builders[mid:] if sys_builders is not None else None
        left = rollout_oom_safe_gpu(
            model, tokenizer, envs[:mid], tasks[:mid], to_openai_tools_fn, system_prompt_builders=b_left, **kwargs
        )
        right = rollout_oom_safe_gpu(
            model, tokenizer, envs[mid:], tasks[mid:], to_openai_tools_fn, system_prompt_builders=b_right, **kwargs
        )
        return left + right
    return []


def _run_batched_deterministic_eval(
    model: Any,
    tokenizer: Any,
    env_pool: Sequence[Any],
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    *,
    max_new_tokens: int = 1536,
    max_seq_length: int = 16384,
) -> List[Dict[str, Any]]:
    """Evaluate `tasks` greedily in OOM-resilient chunks of `len(env_pool)` parallel episodes."""
    import torch

    bsz = max(1, len(env_pool))
    all_runs: List[Dict[str, Any]] = []
    for start in range(0, len(tasks), bsz):
        chunk = list(tasks[start : start + bsz])
        chunk_runs = rollout_oom_safe_gpu(
            model,
            tokenizer,
            env_pool[: len(chunk)],
            chunk,
            to_openai_tools_fn,
            do_sample=False,
            max_new_tokens=max_new_tokens,
            max_seq_length=max_seq_length,
        )
        all_runs.extend(chunk_runs)
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return all_runs


def _rollout_single_episode_gpu(
    model: Any,
    tokenizer: Any,
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    *,
    do_sample: bool = True,
    temperature: float = 0.85,
    top_p: float = 0.95,
    max_new_tokens: int = 512,
    max_seq_length: int = DEFAULT_MAX_SEQ_LENGTH,
    system_prompt_builder: Optional[Any] = None,
) -> Dict[str, Any]:
    """Run one interactive multi-turn episode keeping `full_ids` as the single bit-exact truth."""
    import torch

    obs = env.reset(task)
    # Re-read tool schema AFTER reset(task) so dynamic OOD prices & tool aliases are reflected
    tools_schema = to_openai_tools_fn(env)
    sys_prompt = (
        system_prompt_builder(tools_schema)
        if system_prompt_builder is not None
        else build_system_prompt(tools_schema)
    )
    init_messages: List[Dict[str, str]] = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": obs},
    ]

    initial_prompt = _apply_chat(tokenizer, init_messages, add_generation_prompt=True)
    init_ids = list(tokenizer.encode(initial_prompt, add_special_tokens=False))
    full_ids: List[int] = list(init_ids)
    turn_lengths: List[Tuple[str, int]] = [("system_and_user", len(init_ids))]
    output_tokens = 0
    last_res = None

    pad_id = int(tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id)
    if getattr(model, "is_gradient_checkpointing", False) and hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()
    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = True

    for _ in range(task.max_steps + 1):
        # Stop cleanly BEFORE exceeding context length so right-truncation never occurs
        if len(full_ids) + max_new_tokens > max_seq_length:
            break

        input_ids_t = torch.tensor([full_ids], dtype=torch.long, device=model.device)
        attention_mask_t = torch.ones_like(input_ids_t)

        gen_kwargs: Dict[str, Any] = {
            "max_new_tokens": max_new_tokens,
            "do_sample": do_sample,
            "use_cache": True,
            "pad_token_id": pad_id,
        }
        if do_sample:
            gen_kwargs["temperature"] = temperature
            gen_kwargs["top_p"] = top_p

        with torch.no_grad():
            gen_ids = model.generate(input_ids=input_ids_t, attention_mask=attention_mask_t, **gen_kwargs)

        new_tok_ids = gen_ids[0][input_ids_t.shape[1] :].tolist()
        output_tokens += len(new_tok_ids)
        full_ids.extend(new_tok_ids)
        turn_lengths.append(("assistant", len(new_tok_ids)))

        reply = tokenizer.decode(new_tok_ids, skip_special_tokens=True).strip()
        action = parse_first_tool_call(reply)
        last_res = env.step(action)
        if last_res.terminated or last_res.truncated:
            break

        suffix_ids = build_tool_response_suffix_ids(tokenizer, new_tok_ids, last_res.observation)
        if len(full_ids) + len(suffix_ids) > max_seq_length:
            break
        full_ids.extend(suffix_ids)
        turn_lengths.append(("tool_response", len(suffix_ids)))

    if last_res is None or not (last_res.terminated or last_res.truncated):
        base_env_single = getattr(env, "base_env", env)
        base_env_single.done = True
        bd_dict = base_env_single.verifier.verify(base_env_single).to_dict()
    else:
        bd_dict = last_res.breakdown.to_dict()

    env_mask = build_env_token_mask(turn_lengths)
    return {
        "task_id": task.task_id,
        "difficulty": task.difficulty,
        "breakdown": bd_dict,
        "budget": env.get_budget().to_dict(),
        "output_tokens": output_tokens,
        "input_ids": full_ids,
        "env_mask": env_mask,
    }


def _sequence_token_logprobs(model: Any, input_ids_t: Any, active_idx: Any) -> Any:
    """Compute backbone -> sliced assistant hidden states -> checkpointed 128-tok lm_head logprobs.

    Eliminates full-sequence `[1, T, 248320]` logits allocation (~3.3 GiB saved on Qwen3.5).
    Notice `model.disable_adapter()` disables LoRA hooks in-place on `base_causal.model`, so calling
    `base_causal.model` directly respects both active Stage-2 LoRA and `with model.disable_adapter():` KL ref!
    """
    import torch
    import torch.nn.functional as F
    from torch.utils.checkpoint import checkpoint

    if active_idx.ndim == 0:
        active_idx = active_idx.unsqueeze(0)

    unwrapped = model.module if hasattr(model, "module") else model
    base_causal = unwrapped.get_base_model() if hasattr(unwrapped, "get_base_model") else unwrapped
    backbone = getattr(base_causal, "model", None)
    lm_head = getattr(base_causal, "lm_head", None)

    if backbone is not None and lm_head is not None:
        body_out = backbone(input_ids=input_ids_t, use_cache=False)
        hidden_all = body_out.last_hidden_state
        h_dev = hidden_all.device
        sel_hidden = hidden_all[0, active_idx.to(h_dev), :]
        del hidden_all, body_out
        sel_targets = input_ids_t[0, active_idx + 1]
        n_tok = int(sel_targets.shape[0])

        def _lp_chunk_fn(h_slice, t_slice):
            c_logits = lm_head(h_slice)
            c_lp = F.log_softmax(c_logits.float(), dim=-1)
            c_tgt = t_slice.to(c_logits.device).unsqueeze(-1)
            return torch.gather(c_lp, dim=-1, index=c_tgt).squeeze(-1)

        lp_chunks = []
        for c_start in range(0, n_tok, 128):
            c_end = min(n_tok, c_start + 128)
            if torch.is_grad_enabled() and sel_hidden.requires_grad:
                lp_c = checkpoint(
                    _lp_chunk_fn,
                    sel_hidden[c_start:c_end],
                    sel_targets[c_start:c_end],
                    use_reentrant=False,
                )
            else:
                lp_c = _lp_chunk_fn(sel_hidden[c_start:c_end], sel_targets[c_start:c_end])
            lp_chunks.append(lp_c)
        return torch.cat(lp_chunks, dim=0).to(input_ids_t.device)

    out = model(input_ids=input_ids_t, use_cache=False)
    logits_dev = out.logits.device
    sel_logits_raw = out.logits[0, active_idx.to(logits_dev), :]
    sel_targets = input_ids_t[0, active_idx + 1].to(logits_dev)
    n_tok = int(sel_targets.shape[0])
    lp_chunks = []
    for c_start in range(0, n_tok, 128):
        c_end = min(n_tok, c_start + 128)
        c_lp = F.log_softmax(sel_logits_raw[c_start:c_end].float(), dim=-1)
        c_tgt = sel_targets[c_start:c_end].unsqueeze(-1)
        lp_chunks.append(torch.gather(c_lp, dim=-1, index=c_tgt).squeeze(-1))
    return torch.cat(lp_chunks, dim=0).to(input_ids_t.device)


def _drgrpo_ppo_update(
    model: Any,
    optimizer: Any,
    trajectories: Sequence[Dict[str, Any]],
    advantages: Sequence[float],
    *,
    ppo_epochs: int = 2,
    eps_low: float = 0.20,
    eps_high: float = 0.28,
    beta_kl: float = 0.015,
    max_grad_norm: float = 1.0,
    drgrpo_norm_tokens: float = DEFAULT_DRGRPO_NORM_TOKENS,
    grad_scaler: Optional[Any] = None,
) -> Dict[str, float]:
    """Perform masked Dr.GRPO asymmetric-clip + zero-VRAM `disable_adapter()` KL update."""
    import torch

    device = model.device
    cached_items: List[List[Any]] = []

    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = False
    model.eval()
    with torch.no_grad():
        for traj, adv in zip(trajectories, advantages):
            ids = traj["input_ids"]
            mask = traj["env_mask"]
            if len(ids) < 2 or sum(mask[1:]) == 0:
                continue
            ids_t = torch.tensor([ids], dtype=torch.long, device=device)
            active_idx = torch.tensor(
                [i for i, m in enumerate(mask[1:]) if m], dtype=torch.long, device=device
            )
            if active_idx.numel() == 0:
                continue
            with model.disable_adapter():
                ref_lp = _sequence_token_logprobs(model, ids_t, active_idx).detach()
            # old_lp is populated without an extra forward pass on epoch_idx == 0 (when weights == rollout policy)
            cached_items.append([ids_t, active_idx, None, ref_lp, float(adv)])

    if not cached_items:
        return {"loss": 0.0, "kl": 0.0, "masked_tokens": 0.0}

    model.train()
    if hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()
    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = False
    total_loss_val = 0.0
    total_kl_val = 0.0
    total_toks = 0.0
    norm_denom = compute_drgrpo_trajectory_loss_scale(drgrpo_norm_tokens, len(cached_items))

    for epoch_idx in range(ppo_epochs):
        optimizer.zero_grad(set_to_none=True)
        for item in cached_items:
            ids_t, active_idx, old_lp, ref_lp, adv = item[0], item[1], item[2], item[3], item[4]
            cur_lp = _sequence_token_logprobs(model, ids_t, active_idx)
            if epoch_idx == 0 or old_lp is None:
                old_lp = cur_lp.detach()
                item[2] = old_lp
            log_ratio = torch.clamp(cur_lp - old_lp, min=-20.0, max=20.0)
            ratio = torch.exp(log_ratio)
            clipped_ratio = torch.clamp(ratio, 1.0 - eps_low, 1.0 + eps_high)

            adv_t = torch.tensor(adv, dtype=torch.float32, device=device)
            surr1 = ratio * adv_t
            surr2 = clipped_ratio * adv_t
            pg_obj = torch.minimum(surr1, surr2)

            # Schulman k3 unbiased positive KL estimator: exp(ref - cur) - (ref - cur) - 1
            ref_diff = torch.clamp(ref_lp - cur_lp, min=-20.0, max=20.0)
            kl_tok = torch.exp(ref_diff) - ref_diff - 1.0

            tok_loss = -pg_obj + beta_kl * kl_tok
            active_n = float(active_idx.numel())
            # True Dr.GRPO: normalize by fixed constant `drgrpo_norm_tokens * G` (no per-trajectory length bias)
            loss = tok_loss.sum() / norm_denom
            if grad_scaler is not None:
                grad_scaler.scale(loss).backward()
            else:
                loss.backward()

            total_loss_val += float(loss.detach().cpu().item())
            total_kl_val += float(kl_tok.mean().detach().cpu().item())
            total_toks += active_n

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        if grad_scaler is not None:
            grad_scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
            grad_scaler.step(optimizer)
            grad_scaler.update()
        else:
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
            optimizer.step()

    steps_done = max(1, ppo_epochs * len(cached_items))
    return {
        "loss": round(total_loss_val / max(1, ppo_epochs), 5),
        "kl": round(total_kl_val / steps_done, 5),
        "masked_tokens": round(total_toks / max(1, ppo_epochs), 1),
    }


def run_dry_run(
    env: Any,
    gen: Any,
    to_openai_tools_fn: Any,
    base_model: str,
    base_revision: str,
    eval_episodes: int,
    ablation_mode: str,
    output_path: Path,
) -> Dict[str, Any]:
    """Pure-Python end-to-end verification of bundle, curriculum, masking, Dr.GRPO math & oracle rollouts."""
    eval_tasks = gen.generate_batch("public_eval", eval_episodes)
    oracle_runs: List[Dict[str, Any]] = []
    for task in eval_tasks:
        env.reset(task)
        _ = build_system_prompt(to_openai_tools_fn(env))
        last = None
        out_tok_est = 0
        for act in env.oracle_actions(task):
            out_tok_est += max(12, len(json.dumps(act).split()) * 2)
            last = env.step(act)
            if last.terminated or last.truncated:
                break
        oracle_runs.append(
            {
                "task_id": task.task_id,
                "difficulty": task.difficulty,
                "breakdown": last.breakdown.to_dict(),
                "budget": env.get_budget().to_dict(),
                "output_tokens": out_tok_est,
            }
        )

    entries = [
        _aggregate_eval(
            "dry-run-oracle",
            "Dry-Run Bundle Oracle Verification",
            "public_eval",
            oracle_runs,
            base_revision=base_revision,
        )
    ]

    ood_tasks = _safe_generate_split(gen, "ood_transfer", min(4, eval_episodes))
    if ood_tasks:
        ood_runs = []
        for task in ood_tasks:
            env.reset(task)
            _ = build_system_prompt(to_openai_tools_fn(env))
            last = None
            for act in env.oracle_actions(task):
                last = env.step(act)
                if last.terminated or last.truncated:
                    break
            ood_runs.append(
                {
                    "task_id": task.task_id,
                    "difficulty": task.difficulty,
                    "breakdown": last.breakdown.to_dict(),
                    "budget": env.get_budget().to_dict(),
                    "output_tokens": 120,
                }
            )
        entries.append(
            _aggregate_eval(
                "dry-run-oracle",
                "Dry-Run Bundle Oracle Verification (OOD)",
                "ood_transfer",
                ood_runs,
                base_revision=base_revision,
            )
        )

    # Exercise Dr.GRPO math primitives in dry-run
    sample_rewards = [0.06, 0.88, 0.94, 0.10, 0.85, 0.91, 0.06, 0.96]
    advs = compute_drgrpo_advantages(sample_rewards)
    degen_false = is_degenerate_group(sample_rewards)
    degen_true = is_degenerate_group([0.1, 0.1, 0.1, 0.1])
    sample_mask = build_env_token_mask([("system", 40), ("user", 20), ("assistant", 15), ("tool_response", 30), ("assistant", 10)])
    phases = [select_curriculum_phase(s, 360)["phase"] for s in (1, 150, 300)]

    summary = {
        "schema_version": 3,
        "stage": "stage2_online_drgrpo",
        "product_slug": "budget-ops-env",
        "mode": "dry_run",
        "ablation_mode": ablation_mode,
        "base_model": base_model,
        "base_revision": base_revision,
        "drgrpo_self_check": {
            "advantage_mean": round(sum(advs) / len(advs), 8),
            "degenerate_filter_ok": (not degen_false) and degen_true,
            "env_mask_assistant_tokens": sum(sample_mask),
            "env_mask_total_tokens": len(sample_mask),
            "curriculum_phases": phases,
            "failed_task_token_penalty_zero": compute_train_reward(0.08, 0.0, 4000, 0.06, 650) == 0.08,
        },
        "entries": entries,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def resolve_init_adapter_repo(
    adapter_repo: str,
    explicit_init_adapter: str = "",
    hf_token: str = "",
) -> Tuple[str, Optional[Dict[str, Any]]]:
    """Resolve Stage-1 SFT `init_adapter_repo` for Stage-2 composition / resume.

    Loads `trainer_state.json` from `adapter_repo` (local directory or HF repo) so
    Stage-1 SFT weights merged before Stage-2 LoRA are never silently dropped during
    resume, local evaluation, or GGUF export. Raises ValueError if an explicit
    `--init-adapter-repo` conflicts with the saved `trainer_state.json`.
    """
    state = load_trainer_state(adapter_repo, hf_token=hf_token) if adapter_repo else None
    recorded = str((state or {}).get("init_adapter_repo") or "").strip()
    explicit = str(explicit_init_adapter or "").strip()
    if explicit and recorded and explicit != recorded:
        raise ValueError(
            f"Conflicting Stage-1 init_adapter_repo: explicit='{explicit}' vs "
            f"trainer_state.json='{recorded}' in '{adapter_repo}'."
        )
    return (explicit or recorded), state


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Stage 2 Online Multi-Turn Dr.GRPO Trainer for BudgetOps-RL v1.0.0")
    parser.add_argument("--base-model", default=os.environ.get("BASE_MODEL", DEFAULT_BASE_MODEL))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument("--init-adapter-repo", default=os.environ.get("INIT_ADAPTER_REPO", ""))
    parser.add_argument("--resume-from-hf", default=os.environ.get("RESUME_FROM_HF", ""))
    parser.add_argument("--ablation-mode", default=os.environ.get("ABLATION_MODE", "full"), choices=["full", "acc_only", "tool_only"])
    parser.add_argument("--train-steps", type=int, default=int(os.environ.get("TRAIN_STEPS", "360")))
    parser.add_argument(
        "--start-step",
        type=int,
        default=int(os.environ.get("START_STEP", "0")),
        help="Last completed step to resume after (0 = fresh start at step 1, or auto-read from trainer_state.json).",
    )
    parser.add_argument("--group-size", type=int, default=int(os.environ.get("GROUP_SIZE", "8")))
    parser.add_argument("--prompts-per-step", type=int, default=int(os.environ.get("PROMPTS_PER_STEP", "4")))
    parser.add_argument("--ppo-epochs", type=int, default=int(os.environ.get("PPO_EPOCHS", "1")))
    parser.add_argument("--lr", type=float, default=float(os.environ.get("GRPO_LR", "8e-6")))
    parser.add_argument("--beta-kl", type=float, default=float(os.environ.get("BETA_KL", "0.015")))
    parser.add_argument(
        "--drgrpo-norm-tokens",
        type=float,
        default=float(os.environ.get("DRGRPO_NORM_TOKENS", str(DEFAULT_DRGRPO_NORM_TOKENS))),
    )
    parser.add_argument(
        "--target-tokens",
        type=int,
        default=int(os.environ.get("TARGET_TOKENS", str(DEFAULT_CLI_TARGET_TOKENS))),
        help="Phase-C brevity target tokens per solved episode (default 1100 for multi-turn native <think>).",
    )
    parser.add_argument(
        "--max-seq-length",
        type=int,
        default=int(os.environ.get("MAX_SEQ_LENGTH", str(DEFAULT_MAX_SEQ_LENGTH))),
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=int(os.environ.get("MAX_NEW_TOKENS", "320")),
        help="Max tokens generated per assistant turn during online Dr.GRPO rollouts.",
    )
    parser.add_argument(
        "--eval-max-new-tokens",
        type=int,
        default=int(os.environ.get("EVAL_MAX_NEW_TOKENS", "1536")),
        help="Max tokens per turn during deterministic BEFORE/AFTER evaluation.",
    )
    parser.add_argument(
        "--eval-batch-size",
        type=int,
        default=int(os.environ.get("EVAL_BATCH_SIZE", "8")),
        help="Concurrent episodes evaluated per GPU batch during BEFORE/AFTER eval.",
    )
    parser.add_argument("--save-every", type=int, default=int(os.environ.get("SAVE_EVERY", "50")))
    parser.add_argument("--eval-episodes", type=int, default=int(os.environ.get("EVAL_EPISODES", "24")))
    parser.add_argument("--train-pool-size", type=int, default=int(os.environ.get("TRAIN_POOL_SIZE", "400")))
    parser.add_argument(
        "--generalize-train",
        dest="generalize_train",
        action="store_true",
        default=(os.environ.get("GENERALIZE_TRAIN", "1") == "1"),
    )
    parser.add_argument("--no-generalize-train", dest="generalize_train", action="store_false")
    parser.add_argument("--eval-output", default=os.environ.get("EVAL_OUTPUT", "/content/eval_summary.json"))
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "1") == "1"))
    args, _ = parser.parse_known_args(argv)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "budget-ops-env", "env")
    gen_mod = load_product_module(repo_root, "budget-ops-env", "generator")

    env = env_mod.BudgetOpsEnv()
    pool_n = max(1, int(args.group_size), int(args.eval_batch_size))
    extra_envs: List[Any] = []
    gen = gen_mod.BudgetOpsGenerator()
    staging_repo = os.environ.get("HF_STAGING_REPO", "")
    hf_token = os.environ.get("HF_TOKEN", "")
    eval_output = Path(args.eval_output)

    try:
        print(
            f"[budgetops-grpo] repo={repo_root} model={args.base_model}@{args.revision} "
            f"dry_run={args.dry_run} ablation={args.ablation_mode} steps={args.train_steps} G={args.group_size}",
            flush=True,
        )
        if args.dry_run:
            summary = run_dry_run(
                env=env,
                gen=gen,
                to_openai_tools_fn=to_openai_tools,
                base_model=args.base_model,
                base_revision=args.revision,
                eval_episodes=args.eval_episodes,
                ablation_mode=args.ablation_mode,
                output_path=eval_output,
            )
            print(json.dumps(summary, indent=2), flush=True)
            return 0

        import torch
        from peft import LoraConfig, PeftModel, get_peft_model

        os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

        load_model_and_tokenizer = _load_sibling_sft_loader(repo_root)
        use_bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8
        dtype = torch.bfloat16 if use_bf16 else (torch.float16 if torch.cuda.is_available() else torch.float32)

        base_m, tokenizer, resolved_rev = load_model_and_tokenizer(
            base_model=args.base_model,
            revision=args.revision,
            dtype=dtype,
            device_map="auto",
            hf_token=hf_token or None,
        )

        resolved_init_adapter, resumed_state = (
            resolve_init_adapter_repo(args.resume_from_hf, args.init_adapter_repo, hf_token=hf_token)
            if args.resume_from_hf
            else (args.init_adapter_repo.strip(), None)
        )

        # Stage-1 SFT exact BF16 merge so `model.disable_adapter()` evaluates exact pi_SFT at zero extra VRAM
        if resolved_init_adapter:
            print(
                f"[budgetops-grpo] Merging Stage-1 SFT adapter '{resolved_init_adapter}' into BF16 base "
                "so KL reference pi_ref == pi_SFT...",
                flush=True,
            )
            sft_peft = PeftModel.from_pretrained(base_m, resolved_init_adapter, token=hf_token or None)
            base_m = sft_peft.merge_and_unload()

        kl_reference = "stage1_sft_merged" if resolved_init_adapter else "base_model"

        if args.resume_from_hf:
            print(f"[budgetops-grpo] Resuming Stage-2 LoRA adapter from {args.resume_from_hf}...", flush=True)
            model = PeftModel.from_pretrained(
                base_m,
                args.resume_from_hf,
                is_trainable=True,
                token=hf_token or None,
            )
        else:
            lora_r = int(os.environ.get("LORA_R", "32"))
            lora_alpha = int(os.environ.get("LORA_ALPHA", str(lora_r * 2)))
            lora_dropout = float(os.environ.get("LORA_DROPOUT", "0.0"))
            peft_cfg = LoraConfig(
                r=lora_r,
                lora_alpha=lora_alpha,
                lora_dropout=lora_dropout,
                target_modules=DEFAULT_LORA_TARGET_MODULES,
                bias="none",
                task_type="CAUSAL_LM",
            )
            model = get_peft_model(base_m, peft_cfg)

        if dtype == torch.float16:
            for p in model.parameters():
                if p.requires_grad:
                    p.data = p.data.float()

        if hasattr(model, "gradient_checkpointing_enable"):
            model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        if hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()

        extra_envs = [env_mod.BudgetOpsEnv() for _ in range(max(0, pool_n - 1))]
        env_pool = [env] + extra_envs

        # Deterministic BEFORE evaluation (batched across env_pool)
        eval_tasks = gen.generate_batch("public_eval", args.eval_episodes)
        ood_tasks = _safe_generate_split(gen, "ood_transfer", min(40, args.eval_episodes))
        eval_ctx_len = max(int(args.max_seq_length), 16384)
        model.eval()
        print(
            f"[budgetops-grpo] Running BEFORE deterministic multi-turn eval "
            f"(kl_ref={kl_reference}, batch={args.eval_batch_size})...",
            flush=True,
        )
        before_runs = _run_batched_deterministic_eval(
            model,
            tokenizer,
            env_pool[: max(1, int(args.eval_batch_size))],
            eval_tasks,
            to_openai_tools,
            max_new_tokens=args.eval_max_new_tokens,
            max_seq_length=eval_ctx_len,
        )
        short_name = args.base_model.split("/")[-1]
        before_row = _aggregate_eval(
            f"{short_name}-before",
            f"{args.base_model} (Before Stage-2 GRPO)",
            "public_eval",
            before_runs,
            base_revision=resolved_rev,
        )
        print(f"[budgetops-grpo] BEFORE public_eval: {before_row}", flush=True)

        # Build training pool indexed by difficulty for 3-phase curriculum sampling
        train_pool = gen.generate_batch("train", args.train_pool_size)
        gen_helper = (
            load_product_module(repo_root, "budget-ops-env", "generalization")
            if args.generalize_train
            else None
        )
        pool_by_diff: Dict[str, List[Any]] = {}
        for t in train_pool:
            pool_by_diff.setdefault(t.difficulty, []).append(t)

        trainable_params = [p for p in model.parameters() if p.requires_grad]
        optimizer = torch.optim.AdamW(trainable_params, lr=args.lr, weight_decay=0.01)
        grad_scaler = torch.amp.GradScaler("cuda") if dtype == torch.float16 else None
        min_lr = 1e-6

        last_completed_step = resolve_resume_start_step(args.start_step, resumed_state)
        rng_seed = int(resumed_state.get("rng_seed", 2026)) if isinstance(resumed_state, dict) else 2026
        skipped_degenerate = int(resumed_state.get("skipped_degenerate", 0)) if isinstance(resumed_state, dict) else 0
        rng = random.Random(rng_seed + last_completed_step)
        if last_completed_step > 0:
            print(
                f"[budgetops-grpo] Resuming faithful training at step {last_completed_step + 1}/{args.train_steps} "
                f"(skipped_degenerate={skipped_degenerate}, rng_seed={rng_seed}).",
                flush=True,
            )

        step_logs: List[Dict[str, Any]] = []

        for step in range(last_completed_step + 1, args.train_steps + 1):
            phase_cfg = select_curriculum_phase(step, args.train_steps)
            # Cosine LR decay from args.lr -> min_lr
            progress = (step - 1) / max(1, args.train_steps - 1)
            cur_lr = min_lr + 0.5 * (args.lr - min_lr) * (1.0 + math.cos(math.pi * progress))
            for pg in optimizer.param_groups:
                pg["lr"] = cur_lr

            batch_trajs: List[Dict[str, Any]] = []
            batch_advs: List[float] = []
            batch_rewards: List[float] = []

            model.eval()
            attempts = 0
            collected_prompts = 0
            max_attempts = args.prompts_per_step * 2
            while collected_prompts < args.prompts_per_step and attempts < max_attempts:
                attempts += 1
                task = _sample_tasks_for_phase(pool_by_diff, phase_cfg, 1, rng)[0]
                group_alias_seed = rng.randint(1, 10**9)
                rollout_envs: List[Any] = []
                sys_builders: List[Optional[Any]] = []
                for g_idx in range(args.group_size):
                    slot_base_env = env_pool[g_idx]
                    if gen_helper is not None:
                        ep_rng = random.Random(group_alias_seed)
                        rollout_envs.append(
                            gen_helper.AliasedEnvWrapper(
                                slot_base_env, rng=ep_rng, p_alias=0.65, p_natural_prompt=0.75
                            )
                        )
                        sys_builders.append(
                            lambda schemas, _r=ep_rng: gen_helper.build_diverse_system_prompt(
                                schemas, _format_compact_tool_line, rng=_r
                            )
                        )
                    else:
                        rollout_envs.append(slot_base_env)
                        sys_builders.append(None)

                group_trajs = rollout_oom_safe_gpu(
                    model,
                    tokenizer,
                    rollout_envs,
                    [task] * args.group_size,
                    to_openai_tools,
                    do_sample=True,
                    temperature=0.85,
                    top_p=0.95,
                    max_new_tokens=args.max_new_tokens,
                    max_seq_length=args.max_seq_length,
                    system_prompt_builders=sys_builders,
                )
                group_rewards = [
                    compute_ablation_reward(
                        ep["breakdown"],
                        phase_cfg,
                        output_tokens=ep["output_tokens"],
                        ablation_mode=args.ablation_mode,
                        target_tokens=args.target_tokens,
                    )
                    for ep in group_trajs
                ]

                if is_degenerate_group(group_rewards, eps=1e-4):
                    skipped_degenerate += 1
                    continue

                advs = compute_drgrpo_advantages(group_rewards)
                batch_trajs.extend(group_trajs)
                batch_advs.extend(advs)
                batch_rewards.extend(group_rewards)
                collected_prompts += 1

            metrics = _drgrpo_ppo_update(
                model,
                optimizer,
                batch_trajs,
                batch_advs,
                ppo_epochs=args.ppo_epochs,
                eps_low=0.20,
                eps_high=0.28,
                beta_kl=args.beta_kl,
                drgrpo_norm_tokens=args.drgrpo_norm_tokens,
                grad_scaler=grad_scaler,
            )
            mean_r = round(sum(batch_rewards) / max(1, len(batch_rewards)), 4)
            step_log = {
                "step": step,
                "phase": phase_cfg["phase"],
                "lr": round(cur_lr, 8),
                "mean_train_reward": mean_r,
                "episodes_used": len(batch_trajs),
                "skipped_degenerate_total": skipped_degenerate,
                **metrics,
            }
            step_logs.append(step_log)
            if step == last_completed_step + 1 or step % 5 == 0 or step == args.train_steps:
                print(f"[budgetops-grpo] {step_log}", flush=True)

            if args.save_every > 0 and step % args.save_every == 0:
                ckpt_dir = Path("/content/grpo_ckpt") / f"step-{step:04d}"
                ckpt_dir.mkdir(parents=True, exist_ok=True)
                model.save_pretrained(str(ckpt_dir))
                tokenizer.save_pretrained(str(ckpt_dir))
                state_path = save_trainer_state(
                    ckpt_dir,
                    {
                        "step": step,
                        "skipped_degenerate": skipped_degenerate,
                        "rng_seed": rng_seed,
                        "ablation_mode": args.ablation_mode,
                        "train_steps": args.train_steps,
                        "init_adapter_repo": resolved_init_adapter or None,
                    },
                )
                if staging_repo and hf_token:
                    model.push_to_hub(
                        staging_repo,
                        token=hf_token,
                        private=True,
                        commit_message=f"BudgetOps-RL Dr.GRPO step {step} ({args.ablation_mode})",
                    )
                    tokenizer.push_to_hub(staging_repo, token=hf_token, private=True)
                    try:
                        from huggingface_hub import HfApi

                        HfApi(token=hf_token).upload_file(
                            path_or_fileobj=str(state_path),
                            path_in_repo="trainer_state.json",
                            repo_id=staging_repo,
                            commit_message=f"Update trainer_state.json at step {step}",
                        )
                    except Exception as exc:
                        print(f"[budgetops-grpo] Warning: failed to upload trainer_state.json ({exc})", flush=True)
                    print(f"[budgetops-grpo] Pushed checkpoint step={step} to {staging_repo}", flush=True)

        # Final deterministic AFTER eval on public_eval (+ ood_transfer if available)
        model.eval()
        print(f"[budgetops-grpo] Running AFTER deterministic multi-turn eval (batch={args.eval_batch_size})...", flush=True)
        after_runs = _run_batched_deterministic_eval(
            model,
            tokenizer,
            env_pool[: max(1, int(args.eval_batch_size))],
            eval_tasks,
            to_openai_tools,
            max_new_tokens=args.eval_max_new_tokens,
            max_seq_length=eval_ctx_len,
        )
        suffix = "rl" if args.ablation_mode == "full" else f"grpo-{args.ablation_mode}"
        after_row = _aggregate_eval(
            f"{short_name}-{suffix}",
            f"{args.base_model} (Stage-2 Dr.GRPO {args.ablation_mode})",
            "public_eval",
            after_runs,
            base_revision=resolved_rev,
        )
        entries = [before_row, after_row]

        if ood_tasks:
            ood_after = _run_batched_deterministic_eval(
                model,
                tokenizer,
                env_pool[: max(1, int(args.eval_batch_size))],
                ood_tasks,
                to_openai_tools,
                max_new_tokens=args.eval_max_new_tokens,
                max_seq_length=eval_ctx_len,
            )
            ood_row = _aggregate_eval(
                f"{short_name}-{suffix}",
                f"{args.base_model} (Stage-2 Dr.GRPO {args.ablation_mode} — OOD)",
                "ood_transfer",
                ood_after,
                base_revision=resolved_rev,
            )
            ood_row["ood_gap"] = round(ood_row["total_reward"] - after_row["total_reward"], 4)
            entries.append(ood_row)

        final_dir = Path("/content/grpo_final_adapter")
        final_dir.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(str(final_dir))
        tokenizer.save_pretrained(str(final_dir))
        final_state_path = save_trainer_state(
            final_dir,
            {
                "step": args.train_steps,
                "skipped_degenerate": skipped_degenerate,
                "rng_seed": rng_seed,
                "ablation_mode": args.ablation_mode,
                "train_steps": args.train_steps,
                "init_adapter_repo": resolved_init_adapter or None,
            },
        )
        if staging_repo and hf_token:
            model.push_to_hub(staging_repo, token=hf_token, private=True, commit_message="Final Stage-2 Dr.GRPO adapter")
            tokenizer.push_to_hub(staging_repo, token=hf_token, private=True)
            try:
                from huggingface_hub import HfApi

                HfApi(token=hf_token).upload_file(
                    path_or_fileobj=str(final_state_path),
                    path_in_repo="trainer_state.json",
                    repo_id=staging_repo,
                    commit_message="Upload final trainer_state.json",
                )
            except Exception as exc:
                print(f"[budgetops-grpo] Warning: failed to upload final trainer_state.json ({exc})", flush=True)
            print(f"[budgetops-grpo] Pushed final adapter to {staging_repo}", flush=True)

        summary = {
            "schema_version": 3,
            "stage": "stage2_online_drgrpo",
            "product_slug": "budget-ops-env",
            "mode": "online_multiturn_drgrpo",
            "ablation_mode": args.ablation_mode,
            "base_model": args.base_model,
            "base_revision": resolved_rev,
            "init_adapter_repo": resolved_init_adapter or None,
            "resume_from_hf": args.resume_from_hf or None,
            "kl_reference": kl_reference,
            "start_step": last_completed_step,
            "train_steps": args.train_steps,
            "group_size": args.group_size,
            "max_seq_length": args.max_seq_length,
            "drgrpo_norm_tokens": args.drgrpo_norm_tokens,
            "target_tokens": args.target_tokens,
            "generalize_train": args.generalize_train,
            "staging_repo": staging_repo or None,
            "training_tail": step_logs[-20:],
            "entries": entries,
        }
        eval_output.parent.mkdir(parents=True, exist_ok=True)
        eval_output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"[budgetops-grpo] Saved {eval_output}", flush=True)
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
