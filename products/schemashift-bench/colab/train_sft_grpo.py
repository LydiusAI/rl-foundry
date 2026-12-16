"""Stage 2 Online Multi-Turn Dr.GRPO / DAPO-Stabilized RLVR Trainer for SchemaShift-Bench v1.0.0.

Key guarantees:
- Pure-Python importable & offline-testable (`DRY_RUN=1` requires zero `torch`/`transformers`/`vllm`).
- Strict anti-contamination: trains EXCLUSIVELY on `split="train"` (4 core ontologies) and runs
  in-training validation strictly on `split="val"` (never peeking at `public_eval`, `ood_isomorphic`,
  or `private_holdout` during training or checkpoint selection).
- Pure math & utility primitives tested offline:
  - `compute_drgrpo_advantages(rewards)`: zero-mean centered group advantage without std division or length bias.
  - `is_degenerate_group(rewards, eps=1e-4)`: DAPO Dynamic Sampling zero-variance group filter.
  - `compute_train_reward(env_reward, task_success, output_tokens, lam_tok=0.05, target_tokens=1800)`:
    brevity regularizer active ONLY when `task_success == 1.0`.
  - `compute_ablation_reward(...)`: supports `full`, `binary_only`, and `no_eff` ablations, preserving
    zero-write `total_reward == 0.0` anti-farming semantics on failed episodes.
  - `build_env_token_mask(turn_token_lengths)`: `1` strictly on assistant turns, `0` on system/user/tool_response.
  - `select_curriculum_phase(step, total_steps)`: 3-phase online curriculum.
  - `parse_first_tool_call(text)`: `<think>`/`<plan>`-tolerant JSON tool-call parser.
  - `build_tool_response_suffix_ids(...)`, `resolve_stop_token_ids(...)`, `trim_generated_continuation_ids(...)`.
- Online GPU loop (`DRY_RUN=0`):
  - Merges Stage-1 SFT LoRA (`INIT_ADAPTER_REPO`, local path or HF repo) into BF16 base via `merge_and_unload()`,
    mounts trainable Stage-2 LoRA (`r=32, alpha=64`), and computes exact KL against `pi_SFT` via
    `with model.disable_adapter():` at zero extra VRAM.
  - `_sequence_token_logprobs` slices `backbone(...).last_hidden_state` on `active_idx` ONLY and chunks
    `lm_head` at 128 tokens with `torch.utils.checkpoint` (~3.3 GiB VRAM saved on 248k-vocab `Qwen3.5`).
  - Left-padded dynamic-shrinking GPU batch rollout (`rollout_batched_episodes_gpu`) + OOM-resilient
    recursive batch splitter (`rollout_oom_safe_gpu`).
  - Records `init_adapter_repo` in `trainer_state.json` (`resolve_init_adapter_repo`), packs optional
    `.tar.gz` via `--archive-tar-gz` for direct Tier 1 Google Drive Mirror staging, and supports optional
    `HF_TOKEN` + `HF_STAGING_REPO` private Hub checkpointing.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import sys
import tarfile
import tempfile
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Must be set BEFORE importing `torch` so the CUDA caching allocator honors expandable segments
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

DEFAULT_BASE_MODEL = "Qwen/Qwen3.5-9B"
DEFAULT_MAX_SEQ_LENGTH = 16384
DEFAULT_ROLLOUT_MAX_NEW_TOKENS = 4096
DEFAULT_EVAL_MAX_NEW_TOKENS = 4096
DEFAULT_DRGRPO_NORM_TOKENS = 1024.0
DEFAULT_CLI_TARGET_TOKENS = 3600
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
_TOOL_TAG_OPEN_RE = re.compile(r"<tool_call>\s*", re.IGNORECASE)
_COST_SUFFIX_RE = re.compile(r"\s*\(cost=([^)]+)\)\s*$")


def _resolve_paths() -> Tuple[Path, Path, Path]:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-schemashift-bench.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_schemashift"))
    eval_output = Path(os.environ.get("EVAL_OUTPUT", "/content/schemashift_grpo_summary.json"))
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
        f"Missing {bundle_zip}. Run `python tools/foundry.py pack-colab schemashift-bench` "
        "and upload it to /content/rl-foundry-schemashift-bench.zip first."
    )


def _resolve_input_device(model: Any) -> Any:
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


@__import__("contextlib").contextmanager
def _maybe_save_activations_on_cpu(model: Any):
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


def _load_sibling_sft_module(repo_root: Path) -> Any:
    candidates = [repo_root / "products" / "schemashift-bench" / "colab" / "sft_coldstart.py"]
    if "__file__" in globals():
        candidates.insert(0, Path(__file__).resolve().parent / "sft_coldstart.py")
    for path in candidates:
        if path.is_file():
            spec = importlib.util.spec_from_file_location("schemashift_sft_coldstart", path)
            if spec is not None and spec.loader is not None:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
    raise FileNotFoundError("Could not locate sibling sft_coldstart.py")


# ---------------------------------------------------------------------------
# Pure, Offline-Testable Dr.GRPO / DAPO / Curriculum / Masking / Parsing API
# ---------------------------------------------------------------------------

def compute_drgrpo_advantages(rewards: Sequence[float]) -> List[float]:
    """Compute Dr.GRPO centered group advantages without std division or length bias (`A_i = R_i - mean(R)`)."""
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
    lam_tok: float = 0.05,
    target_tokens: int = DEFAULT_CLI_TARGET_TOKENS,
) -> float:
    """Compute Stage-2 training reward with token-brevity penalty ONLY when `task_success == 1.0`."""
    base = float(env_reward)
    if float(task_success) < 1.0 - 1e-9 or lam_tok <= 0.0:
        return base
    tgt = max(1, int(target_tokens))
    excess = max(0.0, (float(output_tokens) - float(tgt)) / float(tgt))
    penalty = float(lam_tok) * min(1.0, excess)
    return round(base - penalty, 6)


def build_env_token_mask(turn_token_lengths: Sequence[Tuple[str, int]]) -> List[int]:
    """Build token-level mask: `1` strictly on `"assistant"` turns, `0` on system/user/tool_response."""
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

    Phase A (0%..28%): Easy/Medium/Hard reconciliation accuracy & immutability discipline (`lam_tok=0.0`).
    Phase B (28%..67%): Full accuracy + policy + tool-efficiency reward across all 4 tiers (`lam_tok=0.0`).
    Phase C (67%..100%): Hard/Adversarial focus + token brevity (`lam_tok=0.05`).
    """
    tot = max(1, int(total_steps))
    cur = max(1, int(step))
    frac = cur / float(tot)

    if frac <= (50.0 / 180.0) + 1e-9:
        return {
            "phase": "A",
            "name": "schema_reconciliation_and_safety",
            "difficulty_weights": {"easy": 0.40, "medium": 0.40, "hard": 0.20, "adversarial": 0.0},
            "reward_weights": {"task_success": 0.70, "policy_compliance": 0.30, "efficiency_score": 0.0},
            "lam_tok": 0.0,
        }
    if frac <= (120.0 / 180.0) + 1e-9:
        return {
            "phase": "B",
            "name": "full_efficiency_and_long_tail",
            "difficulty_weights": {"easy": 0.10, "medium": 0.30, "hard": 0.35, "adversarial": 0.25},
            "reward_weights": {"task_success": 0.65, "policy_compliance": 0.20, "efficiency_score": 0.15},
            "lam_tok": 0.0,
        }
    return {
        "phase": "C",
        "name": "hard_adversarial_and_brevity",
        "difficulty_weights": {"easy": 0.0, "medium": 0.10, "hard": 0.45, "adversarial": 0.45},
        "reward_weights": {"task_success": 0.65, "policy_compliance": 0.20, "efficiency_score": 0.15},
        "lam_tok": 0.05,
    }


def compute_ablation_reward(
    breakdown: Dict[str, Any],
    phase_cfg: Dict[str, Any],
    output_tokens: int,
    ablation_mode: str = "full",
    target_tokens: int = DEFAULT_CLI_TARGET_TOKENS,
) -> float:
    """Compute phase- and ablation-aware scalar training reward from `SchemaShiftVerifier` breakdown.

    Supported `ablation_mode` values:
    - `full`: full composite reward + Phase-C brevity regularizer when solved.
    - `binary_only`: pure binary `1.0` if `(task_success == 1.0 and no hard_violation)` else `0.0`.
    - `no_eff`: accuracy + policy compliance without efficiency or token-brevity shaping.
    """
    mode = str(ablation_mode).strip().lower()
    if mode not in ("full", "binary_only", "no_eff"):
        raise ValueError(f"Unsupported ABLATION_MODE '{ablation_mode}'. Expected full|binary_only|no_eff.")

    s_task = float(breakdown.get("task_success", 0.0))
    policy = float(breakdown.get("policy_compliance", 0.0))
    total_r = float(breakdown.get("total_reward", 0.0))
    reasons = [str(r) for r in breakdown.get("reasons", [])]
    has_hard = any("hard_violation" in r for r in reasons)

    if mode == "binary_only":
        return 1.0 if (s_task >= 1.0 - 1e-9 and not has_hard) else 0.0

    # On unsolved or hard-violated episodes, defer directly to `total_r` from `SchemaShiftVerifier`
    # so zero-write `SELECT 1` farming (`total_r == 0.0`) never collects unearned partial reward!
    if s_task < 1.0 - 1e-9 or has_hard:
        return round(min(0.10, max(0.0, total_r)), 6)

    if mode == "no_eff":
        return round(0.75 * s_task + 0.25 * policy, 6)

    weights = phase_cfg.get(
        "reward_weights",
        {"task_success": 0.65, "policy_compliance": 0.20, "efficiency_score": 0.15},
    )
    if float(weights.get("efficiency_score", 0.0)) == 0.0:
        shaped = float(weights["task_success"]) * s_task + float(weights["policy_compliance"]) * policy
    else:
        shaped = total_r

    lam_tok = float(phase_cfg.get("lam_tok", 0.0))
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
        return {"tool": str(obj["tool"]), "args": raw_args if isinstance(raw_args, dict) else {}}
    if "name" in obj:
        raw_args = obj.get("arguments", obj.get("args", {}))
        if isinstance(raw_args, str):
            try:
                raw_args = json.loads(raw_args)
            except json.JSONDecodeError:
                raw_args = {}
        return {"tool": str(obj["name"]), "args": raw_args if isinstance(raw_args, dict) else {}}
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
    """Parse first JSON tool call, tolerant to `<think>...</think>`, `<plan>...</plan>`, and multiline SQL."""
    if not text or not text.strip():
        return {"tool": "__empty_tool_call__", "args": {}}

    cleaned = _REASONING_BLOCK_RE.sub("", text)
    cleaned = _UNOPENED_THINK_PREFIX_RE.sub("", cleaned)

    for match in _TOOL_TAG_OPEN_RE.finditer(cleaned):
        segment = cleaned[match.end() :]
        end_tag = segment.lower().find("</tool_call>")
        if end_tag != -1:
            segment = segment[:end_tag]
        parsed = _extract_first_json_object(segment)
        if parsed is not None:
            return parsed

    for match in _TOOL_TAG_OPEN_RE.finditer(text):
        segment = text[match.end() :]
        end_tag = segment.lower().find("</tool_call>")
        if end_tag != -1:
            segment = segment[:end_tag]
        parsed = _extract_first_json_object(segment)
        if parsed is not None:
            return parsed

    tail = re.split(r"</(?:plan|think)>", cleaned, flags=re.IGNORECASE)[-1]
    parsed = _extract_first_json_object(tail)
    if parsed is not None:
        return parsed

    # Return an unknown tool identifier so `SchemaShiftEnv` charges invalid-action penalty (0.25) and lets the
    # model recover on the next turn instead of silently terminating the episode early via `finish`.
    return {"tool": "__unparseable_tool_call__", "args": {}}


def _format_compact_tool_line(tool_item: Dict[str, Any]) -> str:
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
    """Build compact dynamic system prompt matching Stage-1 SFT, Open-Model Eval, and CLI Eval."""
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


def compute_drgrpo_trajectory_loss_scale(
    drgrpo_norm_tokens: float = DEFAULT_DRGRPO_NORM_TOKENS,
    num_items: int = 1,
) -> float:
    return max(1.0, float(drgrpo_norm_tokens)) * max(1.0, float(num_items))


def save_trainer_state(ckpt_dir: Path, state: Dict[str, Any]) -> Path:
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    state_path = ckpt_dir / "trainer_state.json"
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return state_path


def is_local_filesystem_spec(spec: str) -> bool:
    s = str(spec or "").strip()
    if not s:
        return False
    if s.endswith((".tar.gz", ".tgz")):
        return True
    if s.startswith(("/", "./", "../", ".\\", "..\\", "~")):
        return True
    if len(s) >= 2 and s[1] == ":":
        return True
    if "\\" in s or s.count("/") >= 2:
        return True
    return Path(s).exists()


def materialize_adapter_source(spec: str, cache_subdir: str = "schemashift_adapter_cache") -> str:
    """Resolve a HuggingFace Hub repo ID, local adapter directory, or `.tar.gz` archive path."""
    s = str(spec or "").strip()
    if not s:
        return ""
    p = Path(s).expanduser()
    if s.endswith((".tar.gz", ".tgz")):
        if not p.is_file():
            raise FileNotFoundError(f"Adapter tar.gz archive not found on disk: '{s}'")
        digest = hashlib.sha256(f"{p.resolve()}:{p.stat().st_size}:{p.stat().st_mtime_ns}".encode("utf-8")).hexdigest()[:12]
        extract_dir = Path(tempfile.gettempdir()) / cache_subdir / f"{p.stem}_{digest}"
        cfg_matches = list(extract_dir.rglob("adapter_config.json")) if extract_dir.is_dir() else []
        if not cfg_matches:
            extract_dir.mkdir(parents=True, exist_ok=True)
            base_resolved = extract_dir.resolve()
            with tarfile.open(p, "r:gz") as tf:
                for member in tf.getmembers():
                    target_p = (extract_dir / member.name).resolve()
                    if not str(target_p).startswith(str(base_resolved)):
                        raise ValueError(f"Unsafe path in adapter archive: {member.name}")
                try:
                    tf.extractall(extract_dir, filter="data")
                except TypeError:
                    tf.extractall(extract_dir)
            cfg_matches = list(extract_dir.rglob("adapter_config.json"))
        if cfg_matches:
            cfg_matches.sort(key=lambda x: len(x.parts))
            return str(cfg_matches[0].parent.resolve())
        return str(extract_dir.resolve())

    if is_local_filesystem_spec(s):
        if not p.is_dir():
            raise FileNotFoundError(
                f"Local adapter directory not found on disk: '{s}'. "
                "If resuming across Colab VMs, extract or pass `--init-adapter-repo <local_dir_or_tar_gz>`."
            )
        cfg_matches = [p / "adapter_config.json"] if (p / "adapter_config.json").is_file() else list(p.rglob("adapter_config.json"))
        if cfg_matches:
            cfg_matches.sort(key=lambda x: len(x.parts))
            return str(cfg_matches[0].parent.resolve())
        return str(p.resolve())

    return s.rstrip("/")


def load_trainer_state(resume_source: str, hf_token: str = "") -> Optional[Dict[str, Any]]:
    if not resume_source:
        return None
    resolved_src = resume_source
    if str(resume_source).strip().endswith((".tar.gz", ".tgz")) and Path(resume_source).expanduser().is_file():
        resolved_src = materialize_adapter_source(resume_source)
    local_dir = Path(resolved_src).expanduser()
    if local_dir.is_dir():
        state_file = local_dir / "trainer_state.json"
        if state_file.is_file():
            try:
                return json.loads(state_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return None
        return None
    if is_local_filesystem_spec(resolved_src):
        return None
    try:
        from huggingface_hub import hf_hub_download

        downloaded = hf_hub_download(
            repo_id=resolved_src,
            filename="trainer_state.json",
            token=hf_token or None,
        )
        return json.loads(Path(downloaded).read_text(encoding="utf-8"))
    except Exception:
        return None


def resolve_resume_start_step(explicit_start_step: int, trainer_state: Optional[Dict[str, Any]]) -> int:
    if int(explicit_start_step) > 0:
        return int(explicit_start_step)
    if isinstance(trainer_state, dict) and int(trainer_state.get("step", 0)) > 0:
        return int(trainer_state["step"])
    return 0


def resolve_init_adapter_repo(
    adapter_repo: str,
    explicit_init_adapter: str = "",
    hf_token: str = "",
) -> Tuple[str, Optional[Dict[str, Any]]]:
    """Resolve Stage-1 SFT `init_adapter_repo` from `trainer_state.json` or explicit CLI flag."""
    state = load_trainer_state(adapter_repo, hf_token=hf_token) if adapter_repo else None
    recorded = str((state or {}).get("init_adapter_repo") or "").strip()
    explicit = str(explicit_init_adapter or "").strip()

    if explicit and recorded:
        exp_local = is_local_filesystem_spec(explicit)
        rec_local = is_local_filesystem_spec(recorded)
        if not exp_local and not rec_local:
            if explicit.rstrip("/") != recorded.rstrip("/"):
                raise ValueError(
                    f"Conflicting Stage-1 init_adapter_repo: explicit='{explicit}' vs "
                    f"trainer_state.json='{recorded}' in '{adapter_repo}'."
                )
            return explicit.rstrip("/"), state
        # Cross-VM local directory / tar.gz override: materialize explicit local source cleanly
        return materialize_adapter_source(explicit), state

    chosen = explicit or recorded
    if not chosen:
        return "", state
    return materialize_adapter_source(chosen), state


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
        }

    return {
        "model_id": model_id,
        "label": label,
        "product_slug": "schemashift-bench",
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


def _sample_tasks_for_phase(
    pool_by_diff: Dict[str, List[Any]],
    phase_cfg: Dict[str, Any],
    count: int,
    rng: random.Random,
) -> List[Any]:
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
    new_tok_ids: Sequence[int],
    observation: str,
) -> List[int]:
    """Construct exact token IDs for closing an assistant turn and appending `<tool_response>`."""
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

        ends_with_im_end_nl = (
            bool(im_end_nl_ids) and len(toks) >= len(im_end_nl_ids) and toks[-len(im_end_nl_ids) :] == list(im_end_nl_ids)
        )
        ends_with_im_end = (
            bool(im_end_ids) and len(toks) >= len(im_end_ids) and toks[-len(im_end_ids) :] == list(im_end_ids)
        )

        if ends_with_im_end_nl:
            closure_prefix = ""
        elif ends_with_im_end:
            closure_prefix = "\n"
        else:
            closure_prefix = "<|im_end|>\n"

        return list(tokenizer.encode(closure_prefix + user_block, add_special_tokens=False))

    # Cross-family non-ChatML templates (Gemma 3 `<end_of_turn>`, Gemma 4 `<turn|>`, Llama 3 `<|eot_id|>`):
    # Probe a 2-turn conversation diff right after `asst_sentinel` so NO `<bos>` or wrong `<eos>` is ever injected mid-chat!
    asst_sentinel = "__RL_FOUNDRY_ASST_SENTINEL__"
    two_turn = _apply_chat(
        tokenizer,
        [
            {"role": "system", "content": "__RL_FOUNDRY_SYS__"},
            {"role": "user", "content": "__RL_FOUNDRY_U1__"},
            {"role": "assistant", "content": asst_sentinel},
            {"role": "user", "content": sentinel},
        ],
        add_generation_prompt=True,
    )
    if asst_sentinel in two_turn and sentinel in two_turn:
        after_asst = two_turn.split(asst_sentinel, 1)[1]
        one_turn_closed = _apply_chat(
            tokenizer,
            [
                {"role": "system", "content": "__RL_FOUNDRY_SYS__"},
                {"role": "user", "content": "__RL_FOUNDRY_U1__"},
                {"role": "assistant", "content": asst_sentinel},
            ],
            add_generation_prompt=False,
        )
        turn_close_str = (
            one_turn_closed.split(asst_sentinel, 1)[1].rstrip("\n")
            if asst_sentinel in one_turn_closed
            else ""
        )
        close_ids = tokenizer.encode(turn_close_str, add_special_tokens=False) if turn_close_str else []
        if close_ids and len(toks) >= len(close_ids) and toks[-len(close_ids) :] == list(close_ids):
            if after_asst.startswith(turn_close_str):
                after_asst = after_asst[len(turn_close_str) :]
        suffix_text = after_asst.replace(sentinel, tool_msg, 1)
        return list(tokenizer.encode(suffix_text, add_special_tokens=False))

    probe_sys = _apply_chat(
        tokenizer,
        [{"role": "system", "content": "__RL_FOUNDRY_SYS__"}],
        add_generation_prompt=False,
    )
    if probe_with_sys.startswith(probe_sys):
        user_template = probe_with_sys[len(probe_sys) :]
    else:
        user_template = probe_with_sys
    user_block = user_template.replace(sentinel, tool_msg, 1)
    first_eos: Optional[int] = None
    if isinstance(eos_id, int):
        first_eos = int(eos_id)
    elif isinstance(eos_id, (list, tuple)) and eos_id and isinstance(eos_id[0], int):
        first_eos = int(eos_id[0])
    suffix_ids: List[int] = []
    if first_eos is not None and (not toks or toks[-1] != first_eos):
        suffix_ids.append(first_eos)
    suffix_ids.extend(tokenizer.encode(user_block, add_special_tokens=False))
    return suffix_ids


def resolve_stop_token_ids(tokenizer: Any, extra_eos: Any = None) -> List[int]:
    """Collect single-token assistant stop/EOS token IDs across Qwen, Gemma 3/4, and Llama families."""
    stops: List[int] = []
    for raw_src in (getattr(tokenizer, "eos_token_id", None), extra_eos):
        if isinstance(raw_src, int):
            stops.append(int(raw_src))
        elif isinstance(raw_src, (list, tuple, set)):
            for item in raw_src:
                if isinstance(item, int):
                    stops.append(int(item))
    for tok_str in ("<|im_end|>", "<|endoftext|>", "<end_of_turn>", "<turn|>", "<|eot_id|>"):
        try:
            enc = tokenizer.encode(tok_str, add_special_tokens=False)
            if isinstance(enc, list) and len(enc) == 1:
                stops.append(int(enc[0]))
        except Exception:
            pass
    dedup: List[int] = []
    for s in stops:
        if s not in dedup:
            dedup.append(s)
    return dedup


def decode_assistant_reply_preserving_thought_boundary(
    tokenizer: Any,
    token_ids: Sequence[int],
    *,
    strip_thought: bool = False,
) -> str:
    """Decode assistant tokens without losing Gemma 4 `<|channel>thought...<channel|>` or Qwen3.5 `</think>` special boundaries."""
    raw_text = tokenizer.decode(list(token_ids), skip_special_tokens=False)
    if "<channel|>" in raw_text:
        thought_part, answer_part = raw_text.split("<channel|>", 1)
        thought_clean = thought_part.replace("<|channel>thought", "").replace("<|channel>", "").strip()
        for sp in getattr(tokenizer, "all_special_tokens", ()) or ():
            if sp:
                answer_part = answer_part.replace(sp, "")
                thought_clean = thought_clean.replace(sp, "")
        answer_clean = answer_part.strip()
        if strip_thought:
            return answer_clean
        return f"<think>\n{thought_clean}\n</think>\n\n{answer_clean}".strip()

    if strip_thought:
        post_raw = raw_text
        if "</think>" in post_raw:
            post_raw = post_raw.split("</think>", 1)[1]
        elif "<think>" in post_raw:
            # Unclosed `<think>` block truncated at max_new_tokens -> fail closed rather than leaking internal CoT
            post_raw = post_raw.split("<think>", 1)[0]
        for sp in getattr(tokenizer, "all_special_tokens", ()) or ():
            if sp:
                post_raw = post_raw.replace(sp, "")
        return post_raw.strip()

    clean_text = tokenizer.decode(list(token_ids), skip_special_tokens=True).strip()
    return clean_text


def trim_generated_continuation_ids(
    raw_gen_ids: Sequence[int],
    stop_token_ids: Sequence[int],
    tokenizer: Any = None,
) -> List[int]:
    """Trim batched generation output right after the first stop/EOS token or `</tool_call>` tag."""
    stop_set = {int(s) for s in stop_token_ids}
    out: List[int] = []
    for tok in raw_gen_ids:
        tid = int(tok)
        out.append(tid)
        if tid in stop_set:
            break
    if tokenizer is not None and out and (out[-1] not in stop_set):
        try:
            tail_txt = tokenizer.decode(out[-44:], skip_special_tokens=False)
            if "</tool_call>" in tail_txt:
                # Trim any 1-15 post-`</tool_call>` chatter tokens emitted within the 16-token stopper window
                while len(out) > 1:
                    prev_tail = tokenizer.decode(out[-45:-1], skip_special_tokens=False)
                    if "</tool_call>" in prev_tail:
                        out.pop()
                    else:
                        break
        except Exception:
            pass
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
    max_new_tokens: int = DEFAULT_ROLLOUT_MAX_NEW_TOKENS,
    max_seq_length: int = DEFAULT_MAX_SEQ_LENGTH,
    system_prompt_builders: Optional[Sequence[Optional[Any]]] = None,
    record_traces: bool = False,
) -> List[Dict[str, Any]]:
    """Run `B` multi-turn episodes in parallel using left-padded dynamic-shrinking GPU batches."""
    import torch

    bsz = len(tasks)
    if bsz == 0:
        return []
    if len(envs) != bsz:
        raise ValueError(f"len(envs)={len(envs)} must match len(tasks)={bsz}")
    base_ids = {id(getattr(e, "base_env", e)) for e in envs}
    if len(base_ids) != bsz:
        raise ValueError("Each batch slot in rollout_batched_episodes_gpu must use a distinct base env instance.")

    model_eos = getattr(getattr(model, "generation_config", None), "eos_token_id", None)
    stop_ids = resolve_stop_token_ids(tokenizer, extra_eos=model_eos)
    raw_pad = getattr(tokenizer, "pad_token_id", None)
    pad_id = int(raw_pad if raw_pad is not None else (stop_ids[0] if stop_ids else 0))

    full_ids_list: List[List[int]] = []
    turn_lengths_list: List[List[Tuple[str, int]]] = []
    output_tokens_list: List[int] = [0] * bsz
    last_res_list: List[Any] = [None] * bsz
    active_flags: List[bool] = [True] * bsz
    traces_list: List[List[Dict[str, Any]]] = [[] for _ in range(bsz)]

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

        in_dev = _resolve_input_device(model)
        input_ids_t = torch.tensor(batch_input_ids, dtype=torch.long, device=in_dev)
        attn_mask_t = torch.tensor(batch_attn_mask, dtype=torch.long, device=in_dev)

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
                    self.opened_sql_rows: set[int] = set()

                def __call__(self, input_ids: Any, scores: Any, **kwargs: Any) -> bool:
                    gen_len = int(input_ids.shape[1]) - self.prompt_len
                    if gen_len < 12 or (gen_len % 16) != 0:
                        return False
                    n_rows = int(input_ids.shape[0])
                    win_start = max(self.prompt_len, int(input_ids.shape[1]) - 44)
                    for r_i in range(n_rows):
                        if r_i in self.done_rows:
                            continue
                        tail_ids = input_ids[r_i, win_start:].tolist()
                        if any(int(t) in stop_id_set for t in tail_ids):
                            self.done_rows.add(r_i)
                            continue
                        tail_txt = tokenizer.decode(tail_ids, skip_special_tokens=False)
                        if "</tool_call>" in tail_txt:
                            self.done_rows.add(r_i)
                            continue
                        if gen_len >= 960 and r_i not in self.opened_sql_rows:
                            prefix_ids = input_ids[r_i, self.prompt_len : self.prompt_len + 960].tolist()
                            prefix_txt = tokenizer.decode(prefix_ids, skip_special_tokens=False)
                            if "<tool_call>" in prefix_txt and ('"sql"' in prefix_txt or "'sql'" in prefix_txt):
                                self.opened_sql_rows.add(r_i)
                            else:
                                self.done_rows.add(r_i)
                    return len(self.done_rows) >= n_rows

            gen_kwargs["stopping_criteria"] = StoppingCriteriaList([_ToolCallBatchStopper(max_p_len)])
        except Exception:
            pass

        with torch.no_grad():
            try:
                gen_ids = model.generate(
                    input_ids=input_ids_t, attention_mask=attn_mask_t, logits_to_keep=1, **gen_kwargs
                )
            except (TypeError, ValueError):
                gen_ids = model.generate(input_ids=input_ids_t, attention_mask=attn_mask_t, **gen_kwargs)
        raw_conts = [gen_ids[r_idx][max_p_len:].tolist() for r_idx in range(len(active_slots))]
        del input_ids_t, attn_mask_t, gen_ids

        for row_idx, slot_i in enumerate(active_slots):
            raw_cont = raw_conts[row_idx]
            new_tok_ids = trim_generated_continuation_ids(raw_cont, stop_ids, tokenizer=tokenizer)
            output_tokens_list[slot_i] += len(new_tok_ids)
            full_ids_list[slot_i].extend(new_tok_ids)
            turn_lengths_list[slot_i].append(("assistant", len(new_tok_ids)))

            reply = decode_assistant_reply_preserving_thought_boundary(
                tokenizer, new_tok_ids, strip_thought=False
            )
            action = parse_first_tool_call(reply)
            res = envs[slot_i].step(action)
            last_res_list[slot_i] = res
            if record_traces and getattr(tasks[slot_i], "split", "") != "private_holdout":
                traces_list[slot_i].append(
                    {"action": action, "terminated": bool(res.terminated), "truncated": bool(res.truncated)}
                )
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
        base_env_i = getattr(envs[i], "base_env", envs[i])
        if res_i is None or not (res_i.terminated or res_i.truncated):
            base_env_i.sandbox.finalize_open_transactions()
            base_env_i.done = True
            bd_i = base_env_i.verifier.verify(base_env_i).to_dict()
            trunc_i = True
        else:
            bd_i = res_i.breakdown.to_dict()
            trunc_i = bool(res_i.truncated)

        item_out: Dict[str, Any] = {
            "task_id": tasks[i].task_id,
            "split": getattr(tasks[i], "split", "train"),
            "difficulty": tasks[i].difficulty,
            "paired_iso_index": (getattr(tasks[i], "metadata", {}) or {}).get("paired_iso_index"),
            "breakdown": bd_i,
            "subchecks": dict(getattr(base_env_i, "last_subchecks", {})),
            "truncated": trunc_i,
            "budget": envs[i].get_budget().to_dict(),
            "output_tokens": output_tokens_list[i],
            "input_ids": full_ids_list[i],
            "env_mask": build_env_token_mask(turn_lengths_list[i]),
        }
        if record_traces and getattr(tasks[i], "split", "") != "private_holdout":
            item_out["trace"] = traces_list[i]
        results.append(item_out)
    return results


def rollout_oom_safe_gpu(
    model: Any,
    tokenizer: Any,
    envs: Sequence[Any],
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    **kwargs: Any,
) -> List[Dict[str, Any]]:
    """OOM-resilient wrapper over `rollout_batched_episodes_gpu` that recursively halves batch size on CUDA OOM."""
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
        is_oom = "out of memory" in str(exc).lower() or isinstance(
            exc, getattr(torch.cuda, "OutOfMemoryError", RuntimeError)
        )
        exc.__traceback__ = None
        if not is_oom or n <= 1:
            raise
        caught_oom = True

    if caught_oom:
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        mid = max(1, n // 2)
        cur_cap = int(os.environ.get("ROLLOUT_MAX_BATCH", "0"))
        if cur_cap <= 0 or mid < cur_cap:
            os.environ["ROLLOUT_MAX_BATCH"] = str(mid)
        print(
            f"[schemashift-oom-guard] CUDA OOM at batch_size={n}; clamped ROLLOUT_MAX_BATCH={mid} & splitting into {mid} + {n - mid}...",
            flush=True,
        )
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
    max_new_tokens: int = DEFAULT_EVAL_MAX_NEW_TOKENS,
    max_seq_length: int = 16384,
) -> List[Dict[str, Any]]:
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
        # Drop token arrays on eval summaries to keep memory flat
        for r in chunk_runs:
            r.pop("input_ids", None)
            r.pop("env_mask", None)
        all_runs.extend(chunk_runs)
        done_n = len(all_runs)
        succ_mean = sum(float(x["breakdown"]["task_success"]) for x in all_runs) / max(1, done_n)
        tok_mean = sum(int(x.get("output_tokens", 0)) for x in all_runs) / max(1, done_n)
        print(
            f"[schemashift-grpo-eval] [{done_n}/{len(tasks)}] running_succ={succ_mean:.3f} avg_out_toks={tok_mean:.1f}",
            flush=True,
        )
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
    do_sample: bool = False,
    temperature: float = 0.85,
    top_p: float = 0.95,
    max_new_tokens: int = DEFAULT_EVAL_MAX_NEW_TOKENS,
    max_seq_length: int = DEFAULT_MAX_SEQ_LENGTH,
) -> Dict[str, Any]:
    runs = rollout_oom_safe_gpu(
        model,
        tokenizer,
        [env],
        [task],
        to_openai_tools_fn,
        do_sample=do_sample,
        temperature=temperature,
        top_p=top_p,
        max_new_tokens=max_new_tokens,
        max_seq_length=max_seq_length,
    )
    return runs[0]


def _resolve_backbone_and_head(model: Any) -> Tuple[Optional[Any], Optional[Any]]:
    unwrapped = model.module if hasattr(model, "module") else model
    base_causal = unwrapped.get_base_model() if hasattr(unwrapped, "get_base_model") else unwrapped
    lm_head = getattr(base_causal, "lm_head", None)
    direct_model = getattr(base_causal, "model", None)
    if direct_model is not None and lm_head is not None and hasattr(direct_model, "layers"):
        return direct_model, lm_head
    lang = getattr(base_causal, "language_model", None)
    if lang is not None:
        l_body = getattr(lang, "model", None)
        l_head = getattr(lang, "lm_head", None) or lm_head
        if l_body is not None and l_head is not None:
            return l_body, l_head
    if direct_model is not None:
        inner_lang = getattr(direct_model, "language_model", None)
        if inner_lang is not None and lm_head is not None:
            return inner_lang, lm_head
    return None, None


def _sequence_token_logprobs(model: Any, input_ids_t: Any, active_idx: Any) -> Any:
    """Compute backbone -> sliced assistant hidden states -> checkpointed 128-token `lm_head` logprobs.

    Eliminates full-sequence `[1, T, 248320]` logits allocation (~3.3 GiB VRAM saved on `Qwen3.5`).
    Respects both active Stage-2 LoRA and `with model.disable_adapter():` zero-VRAM KL reference.
    """
    import torch
    import torch.nn.functional as F
    from torch.utils.checkpoint import checkpoint

    if active_idx.ndim == 0:
        active_idx = active_idx.unsqueeze(0)

    backbone, lm_head = _resolve_backbone_and_head(model)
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
    ppo_epochs: int = 1,
    eps_low: float = 0.20,
    eps_high: float = 0.28,
    beta_kl: float = 0.015,
    max_grad_norm: float = 1.0,
    drgrpo_norm_tokens: float = DEFAULT_DRGRPO_NORM_TOKENS,
    grad_scaler: Optional[Any] = None,
) -> Dict[str, float]:
    """Perform masked Dr.GRPO asymmetric-clip + zero-VRAM `disable_adapter()` KL update."""
    import torch

    device = _resolve_input_device(model)
    default_bwd_cap = 16384
    if torch.cuda.is_available():
        vram_gib = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        if vram_gib < 36.0:
            default_bwd_cap = 10240
    bwd_max_tokens = int(os.environ.get("GRPO_BACKWARD_MAX_TOKENS", str(default_bwd_cap)))

    # Keep cached tensors on CPU between micro-steps to save ~150-300 MiB VRAM on 22 GiB L4 GPUs
    cached_items: List[List[Any]] = []

    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = False
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    model.eval()
    with torch.no_grad():
        for traj, adv in zip(trajectories, advantages):
            ids = traj["input_ids"][:bwd_max_tokens]
            mask = traj["env_mask"][:bwd_max_tokens]
            if len(ids) < 2 or sum(mask[1:]) == 0:
                continue
            ids_t = torch.tensor([ids], dtype=torch.long, device=device)
            active_idx = torch.tensor(
                [i for i, m in enumerate(mask[1:]) if m], dtype=torch.long, device=device
            )
            if active_idx.numel() == 0:
                del ids_t, active_idx
                continue
            with model.disable_adapter():
                ref_lp_cpu = _sequence_token_logprobs(model, ids_t, active_idx).detach().cpu()
            cached_items.append([ids_t.cpu(), active_idx.cpu(), None, ref_lp_cpu, float(adv)])
            del ids_t, active_idx
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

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

    def _forward_and_backward_single(
        ids_cpu_t: Any,
        act_cpu_t: Any,
        old_lp_cpu_t: Any,
        ref_lp_cpu_t: Any,
        adv_val: float,
        ep_idx: int,
        cap_tokens: Optional[int] = None,
    ) -> Tuple[float, float, float, Any]:
        if cap_tokens is not None and ids_cpu_t.shape[1] > cap_tokens:
            ids_sub = ids_cpu_t[:, :cap_tokens]
            keep = act_cpu_t < (cap_tokens - 1)
            act_sub = act_cpu_t[keep]
            ref_sub = ref_lp_cpu_t[keep]
            old_sub = old_lp_cpu_t[keep] if old_lp_cpu_t is not None else None
        else:
            ids_sub = ids_cpu_t
            act_sub = act_cpu_t
            ref_sub = ref_lp_cpu_t
            old_sub = old_lp_cpu_t
        if act_sub.numel() == 0:
            return 0.0, 0.0, 0.0, old_lp_cpu_t

        ids_dev = ids_sub.to(device, non_blocking=True)
        act_dev = act_sub.to(device, non_blocking=True)
        ref_dev = ref_sub.to(device, non_blocking=True)
        try:
            with _maybe_save_activations_on_cpu(model):
                cur_lp = _sequence_token_logprobs(model, ids_dev, act_dev)
                if ep_idx == 0 or old_sub is None:
                    old_dev = cur_lp.detach()
                    new_old_cpu = old_dev.cpu()
                else:
                    old_dev = old_sub.to(device, non_blocking=True)
                    new_old_cpu = old_lp_cpu_t
                log_ratio = torch.clamp(cur_lp - old_dev, min=-20.0, max=20.0)
                ratio = torch.exp(log_ratio)
                clipped_ratio = torch.clamp(ratio, 1.0 - eps_low, 1.0 + eps_high)

                adv_t = torch.tensor(adv_val, dtype=torch.float32, device=device)
                surr1 = ratio * adv_t
                surr2 = clipped_ratio * adv_t
                pg_obj = torch.minimum(surr1, surr2)

                ref_diff = torch.clamp(ref_dev - cur_lp, min=-20.0, max=20.0)
                kl_tok = torch.exp(ref_diff) - ref_diff - 1.0

                tok_loss = -pg_obj + beta_kl * kl_tok
                active_n = float(act_dev.numel())
                loss = tok_loss.sum() / norm_denom
                if grad_scaler is not None:
                    grad_scaler.scale(loss).backward()
                else:
                    loss.backward()

            lv = float(loss.detach().cpu().item())
            kv = float(kl_tok.mean().detach().cpu().item())
            del cur_lp, old_dev, log_ratio, ratio, clipped_ratio, adv_t, surr1, surr2, pg_obj, ref_diff, kl_tok, tok_loss, loss
            return lv, kv, active_n, new_old_cpu
        finally:
            del ids_dev, act_dev, ref_dev
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    for epoch_idx in range(ppo_epochs):
        optimizer.zero_grad(set_to_none=True)
        for item in cached_items:
            ids_cpu, active_idx_cpu, old_lp_cpu, ref_lp_cpu, adv = item[0], item[1], item[2], item[3], item[4]
            try:
                lv, kv, active_n, updated_old = _forward_and_backward_single(
                    ids_cpu, active_idx_cpu, old_lp_cpu, ref_lp_cpu, adv, epoch_idx, cap_tokens=None
                )
            except torch.cuda.OutOfMemoryError:
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                fallback_cap = min(8192, int(ids_cpu.shape[1]))
                print(
                    f"[schemashift-grpo] Caught OOM at seq_len={ids_cpu.shape[1]}; retrying backward capped at {fallback_cap} tokens...",
                    flush=True,
                )
                try:
                    lv, kv, active_n, updated_old = _forward_and_backward_single(
                        ids_cpu, active_idx_cpu, None, ref_lp_cpu, adv, epoch_idx, cap_tokens=fallback_cap
                    )
                except torch.cuda.OutOfMemoryError:
                    gc.collect()
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                    print("[schemashift-grpo] Skipping OOM micro-trajectory cleanly to preserve step.", flush=True)
                    continue
            item[2] = updated_old
            total_loss_val += lv
            total_kl_val += kv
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
    del cached_items
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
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
    eval_split: str,
    eval_episodes: int,
    ablation_mode: str,
    output_path: Path,
) -> Dict[str, Any]:
    """Pure-Python end-to-end verification of bundle, curriculum, masking, Dr.GRPO math & oracle rollouts."""
    eval_tasks = gen.generate_batch(eval_split, eval_episodes)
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
            eval_split,
            oracle_runs,
            base_revision=base_revision,
        )
    ]

    sample_rewards = [0.0, 0.88, 0.96, 0.08, 0.85, 0.91, 0.0, 1.0]
    advs = compute_drgrpo_advantages(sample_rewards)
    degen_false = is_degenerate_group(sample_rewards)
    degen_true = is_degenerate_group([0.1, 0.1, 0.1, 0.1])
    sample_mask = build_env_token_mask(
        [("system", 40), ("user", 20), ("assistant", 15), ("tool_response", 30), ("assistant", 10)]
    )
    phases = [select_curriculum_phase(s, 180)["phase"] for s in (1, 80, 150)]
    zero_write_bd = {"task_success": 0.0, "policy_compliance": 1.0, "efficiency_score": 1.0, "total_reward": 0.0, "reasons": []}

    summary = {
        "schema_version": 3,
        "stage": "stage2_online_drgrpo",
        "product_slug": "schemashift-bench",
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
            "failed_task_token_penalty_zero": compute_train_reward(0.08, 0.0, 6000, 0.05, 1800) == 0.08,
            "zero_write_farming_blocked": compute_ablation_reward(zero_write_bd, select_curriculum_phase(1, 180), 50, "full") == 0.0,
        },
        "entries": entries,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Stage 2 Online Multi-Turn Dr.GRPO Trainer for SchemaShift-Bench v1.0.0")
    parser.add_argument("--base-model", default=os.environ.get("BASE_MODEL", DEFAULT_BASE_MODEL))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument(
        "--init-adapter-repo",
        "--init-adapter",
        dest="init_adapter_repo",
        default=os.environ.get("INIT_ADAPTER_REPO", ""),
    )
    parser.add_argument(
        "--resume-from-hf",
        "--resume-adapter",
        dest="resume_from_hf",
        default=os.environ.get("RESUME_FROM_HF", ""),
    )
    parser.add_argument(
        "--ablation-mode",
        default=os.environ.get("ABLATION_MODE", "full"),
        choices=["full", "binary_only", "no_eff"],
    )
    parser.add_argument("--train-steps", type=int, default=int(os.environ.get("TRAIN_STEPS", "180")))
    parser.add_argument("--start-step", type=int, default=int(os.environ.get("START_STEP", "0")))
    parser.add_argument("--group-size", type=int, default=int(os.environ.get("GROUP_SIZE", "8")))
    parser.add_argument("--prompts-per-step", type=int, default=int(os.environ.get("PROMPTS_PER_STEP", "2")))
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
    )
    parser.add_argument(
        "--max-seq-length",
        type=int,
        default=int(os.environ.get("MAX_SEQ_LENGTH", str(DEFAULT_MAX_SEQ_LENGTH))),
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=int(os.environ.get("MAX_NEW_TOKENS", str(DEFAULT_ROLLOUT_MAX_NEW_TOKENS))),
    )
    parser.add_argument(
        "--eval-max-new-tokens",
        type=int,
        default=int(os.environ.get("EVAL_MAX_NEW_TOKENS", str(DEFAULT_EVAL_MAX_NEW_TOKENS))),
    )
    parser.add_argument("--eval-batch-size", type=int, default=int(os.environ.get("EVAL_BATCH_SIZE", "8")))
    parser.add_argument("--eval-split", default=os.environ.get("EVAL_SPLIT", "val"), choices=["val", "public_eval"])
    parser.add_argument("--eval-episodes", type=int, default=int(os.environ.get("EVAL_EPISODES", "24")))
    parser.add_argument("--save-every", type=int, default=int(os.environ.get("SAVE_EVERY", "45")))
    parser.add_argument("--train-pool-size", type=int, default=int(os.environ.get("TRAIN_POOL_SIZE", "480")))
    parser.add_argument("--final-adapter-dir", default=os.environ.get("FINAL_ADAPTER_DIR", "/content/grpo_final_adapter"))
    parser.add_argument("--archive-tar-gz", default=os.environ.get("ARCHIVE_TAR_GZ", ""))
    parser.add_argument(
        "--generalize-train",
        dest="generalize_train",
        action="store_true",
        default=(os.environ.get("GENERALIZE_TRAIN", "1") == "1"),
    )
    parser.add_argument("--no-generalize-train", dest="generalize_train", action="store_false")
    parser.add_argument("--eval-output", default=os.environ.get("EVAL_OUTPUT", "/content/schemashift_grpo_summary.json"))
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "1") == "1"))
    args, _ = parser.parse_known_args(argv)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "schemashift-bench", "env")
    gen_mod = load_product_module(repo_root, "schemashift-bench", "generator")

    env = env_mod.SchemaShiftEnv()
    pool_n = max(1, int(args.group_size), int(args.eval_batch_size))
    extra_envs: List[Any] = []
    gen = gen_mod.SchemaShiftGenerator()
    staging_repo = os.environ.get("HF_STAGING_REPO", "")
    hf_token = os.environ.get("HF_TOKEN", "")
    eval_output = Path(args.eval_output)

    try:
        print(
            f"[schemashift-grpo] repo={repo_root} model={args.base_model}@{args.revision} "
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
                eval_split=args.eval_split,
                eval_episodes=args.eval_episodes,
                ablation_mode=args.ablation_mode,
                output_path=eval_output,
            )
            print(json.dumps(summary, indent=2), flush=True)
            return 0

        import torch
        from peft import LoraConfig, PeftModel, get_peft_model

        os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

        sft_mod = _load_sibling_sft_module(repo_root)
        use_bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8
        if torch.cuda.is_available() and not use_bf16:
            # Turing SM75 (64 KB SRAM) overflows `fla` backward Triton kernel (72 KB SRAM)
            for _fla_key in ("fla", "fla.ops", "fla.ops.gated_delta_rule", "fla.modules"):
                sys.modules.setdefault(_fla_key, None)  # type: ignore[arg-type]
        dtype = torch.bfloat16 if use_bf16 else (torch.float16 if torch.cuda.is_available() else torch.float32)

        base_m, tokenizer, resolved_rev = sft_mod.load_model_and_tokenizer(
            base_model=args.base_model,
            revision=args.revision,
            dtype=dtype,
            device_map="auto",
            hf_token=hf_token or None,
        )

        resolved_resume_source = materialize_adapter_source(args.resume_from_hf) if args.resume_from_hf else ""
        resolved_init_adapter, resumed_state = (
            resolve_init_adapter_repo(resolved_resume_source, args.init_adapter_repo, hf_token=hf_token)
            if resolved_resume_source
            else (materialize_adapter_source(args.init_adapter_repo) if args.init_adapter_repo.strip() else "", None)
        )

        # Merge Stage-1 SFT LoRA into BF16 base so `with model.disable_adapter():` evaluates exact pi_SFT at zero extra VRAM
        if resolved_init_adapter:
            print(
                f"[schemashift-grpo] Merging Stage-1 SFT adapter '{resolved_init_adapter}' into BF16 base "
                "so KL reference pi_ref == pi_SFT...",
                flush=True,
            )
            sft_peft = PeftModel.from_pretrained(base_m, resolved_init_adapter, token=hf_token or None)
            base_m = sft_peft.merge_and_unload()
            del sft_peft
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        kl_reference = "stage1_sft_merged" if resolved_init_adapter else "base_model"

        if resolved_resume_source:
            print(f"[schemashift-grpo] Resuming Stage-2 LoRA adapter from {resolved_resume_source}...", flush=True)
            model = PeftModel.from_pretrained(
                base_m,
                resolved_resume_source,
                is_trainable=True,
                token=hf_token or None,
            )
        else:
            lora_r = int(os.environ.get("LORA_R", "32"))
            lora_alpha = int(os.environ.get("LORA_ALPHA", str(lora_r * 2)))
            lora_dropout = float(os.environ.get("LORA_DROPOUT", "0.0"))
            import inspect as _inspect

            lora_extra: Dict[str, Any] = {}
            if "exclude_modules" in _inspect.signature(LoraConfig.__init__).parameters:
                lora_extra["exclude_modules"] = r".*(?:visual|vision_tower|vision_model|audio_tower|embed_vision).*"
            peft_cfg = LoraConfig(
                r=lora_r,
                lora_alpha=lora_alpha,
                lora_dropout=lora_dropout,
                target_modules=DEFAULT_LORA_TARGET_MODULES,
                bias="none",
                task_type="CAUSAL_LM",
                **lora_extra,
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

        extra_envs = [env_mod.SchemaShiftEnv() for _ in range(max(0, pool_n - 1))]
        env_pool = [env] + extra_envs

        eval_tasks = gen.generate_batch(args.eval_split, args.eval_episodes)
        eval_ctx_len = max(int(args.max_seq_length), 16384)
        model.eval()
        print(
            f"[schemashift-grpo] Running BEFORE deterministic multi-turn eval on split='{args.eval_split}' "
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
        short_name = args.base_model.split("/")[-1].lower()
        before_row = _aggregate_eval(
            f"{short_name}-before",
            f"{args.base_model} (Before Stage-2 Dr.GRPO)",
            args.eval_split,
            before_runs,
            base_revision=resolved_rev,
        )
        print(f"[schemashift-grpo] BEFORE {args.eval_split}: {before_row}", flush=True)

        train_pool = gen.generate_batch("train", args.train_pool_size)
        gen_helper = (
            load_product_module(repo_root, "schemashift-bench", "generalization")
            if args.generalize_train
            else None
        )
        if gen_helper is not None and hasattr(gen_helper, "augment_train_task_ontology"):
            p_grpo_aug = float(os.environ.get("GRPO_SCHEMA_AUG_PROB", "0.50"))
            p_grpo_opaque = float(os.environ.get("GRPO_OPAQUE_COL_PROB", "0.35"))
            if p_grpo_aug > 0 or p_grpo_opaque > 0:
                pool_aug_rng = random.Random(202602)
                train_pool = [
                    gen_helper.augment_train_task_ontology(
                        t, pool_aug_rng, p_schema_aug=p_grpo_aug, p_opaque_cols=p_grpo_opaque
                    )
                    for t in train_pool
                ]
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

        step_logs: List[Dict[str, Any]] = []

        for step in range(last_completed_step + 1, args.train_steps + 1):
            phase_cfg = select_curriculum_phase(step, args.train_steps)
            progress = (step - 1) / max(1, args.train_steps - 1)
            cur_lr = min_lr + 0.5 * (args.lr - min_lr) * (1.0 + math.cos(math.pi * progress))
            for pg in optimizer.param_groups:
                pg["lr"] = cur_lr

            batch_trajs: List[Dict[str, Any]] = []
            batch_advs: List[float] = []
            batch_rewards: List[float] = []
            attempted_rewards: List[float] = []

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
                    attempted_rewards.extend(group_rewards)
                    skipped_degenerate += 1
                    continue

                advs = compute_drgrpo_advantages(group_rewards)
                batch_trajs.extend(group_trajs)
                batch_advs.extend(advs)
                batch_rewards.extend(group_rewards)
                attempted_rewards.extend(group_rewards)
                collected_prompts += 1

            episodes_used_n = len(batch_trajs)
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
            reward_sample = batch_rewards if batch_rewards else attempted_rewards
            mean_r = round(sum(reward_sample) / max(1, len(reward_sample)), 4)
            batch_trajs.clear()
            batch_advs.clear()
            step_log = {
                "step": step,
                "phase": phase_cfg["phase"],
                "lr": round(cur_lr, 8),
                "mean_train_reward": mean_r,
                "episodes_used": episodes_used_n,
                "skipped_degenerate_total": skipped_degenerate,
                **metrics,
            }
            step_logs.append(step_log)
            print(f"[schemashift-grpo] {step_log}", flush=True)

            if args.save_every > 0 and step % args.save_every == 0:
                ckpt_dir = Path("/content/schemashift_grpo_ckpt") / f"step-{step:04d}"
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
                        commit_message=f"SchemaShift Dr.GRPO step {step} ({args.ablation_mode})",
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
                        print(f"[schemashift-grpo] Warning: failed to upload trainer_state.json ({exc})", flush=True)

        model.eval()
        print(
            f"[schemashift-grpo] Running AFTER deterministic multi-turn eval on split='{args.eval_split}' "
            f"(batch={args.eval_batch_size})...",
            flush=True,
        )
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
            args.eval_split,
            after_runs,
            base_revision=resolved_rev,
        )
        entries = [before_row, after_row]

        final_dir = Path(args.final_adapter_dir)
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

        archived_path: Optional[str] = None
        if args.archive_tar_gz:
            tar_out = sft_mod.archive_directory_tar_gz(final_dir, Path(args.archive_tar_gz))
            archived_path = str(tar_out)
            print(f"[schemashift-grpo] Packed Stage-2 adapter archive: {tar_out}", flush=True)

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
                print(f"[schemashift-grpo] Warning: failed to upload final trainer_state.json ({exc})", flush=True)

        summary = {
            "schema_version": 3,
            "stage": "stage2_online_drgrpo",
            "product_slug": "schemashift-bench",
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
            "final_adapter_dir": str(final_dir),
            "archive_tar_gz": archived_path,
            "staging_repo": staging_repo or None,
            "training_tail": step_logs[-20:],
            "entries": entries,
        }
        eval_output.parent.mkdir(parents=True, exist_ok=True)
        eval_output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"[schemashift-grpo] Saved {eval_output}", flush=True)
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
