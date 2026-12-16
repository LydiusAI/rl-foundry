"""Pure Python 3.12 stdlib Frontier API & Subscription CLI evaluation harness for SchemaShift-Bench v1.0.0.

Supports:
- Unified December 2026 model battery (`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`,
  `claude-haiku-5-5`, `gpt-6.2-astra`, `gpt-6.2-sol`, `gemini-4-carbon`, `deepseek-v4-pro`, `openrouter:<id>`).
- `--backend cli` with isolated temp-directory sandbox, zero built-in CLI tools, `stdin` piping, and
  sticky Dual-Max account failover (`~/.claude` -> `~/.claude-acct2`; `~/.codex`).
- `--backend api` with Anthropic ephemeral prompt caching, OpenAI/DeepSeek/OpenRouter function calling,
  and Google Gemini v1beta function declarations.
- `--mock` (`oracle` | `naive` | `noop`) for zero-key offline testing.
- Episode-by-episode JSONL checkpointing/resume, optional `.jsonl.gz` trace archival to Tier 1 Drive Mirror,
  sub-check failure-mode taxonomy (`I_schema`, `I_integrity`, `I_data`, `I_conservation`, `I_views_triggers`,
  `hard_violation`), 10,000-resample 95% bootstrap CIs, and paired `public_eval` vs `ood_isomorphic`
  Static-vs-Fresh contamination gap (`Delta_contam`, `GRR`, McNemar, Wilcoxon).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse
import copy
import gzip
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple

_HERE = Path(__file__).resolve()
for _p in _HERE.parents:
    if (_p / ".foundry-root").is_file():
        _pkg = str(_p / "packages")
        if _pkg not in sys.path:
            sys.path.insert(0, _pkg)
        break

MODEL_PRICING: Dict[str, Dict[str, Any]] = {
    "claude-fable-5-2": {
        "provider": "anthropic",
        "api_model": "claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "model_tier": "ultra-frontier",
        "input_per_m": 8.00,
        "output_per_m": 40.00,
        "cached_input_per_m": 0.80,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "claude-opus-5-5": {
        "provider": "anthropic",
        "api_model": "claude-opus-5-5",
        "label": "Claude Opus 5.5",
        "model_tier": "ultra-frontier",
        "input_per_m": 4.00,
        "output_per_m": 20.00,
        "cached_input_per_m": 0.20,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "claude-sonnet-5-5": {
        "provider": "anthropic",
        "api_model": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5",
        "model_tier": "near-frontier",
        "input_per_m": 2.00,
        "output_per_m": 10.00,
        "cached_input_per_m": 0.20,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "claude-haiku-5-5": {
        "provider": "anthropic",
        "api_model": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5",
        "model_tier": "budget-proprietary",
        "input_per_m": 0.10,
        "output_per_m": 0.50,
        "cached_input_per_m": 0.01,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "gpt-6.2-astra": {
        "provider": "openai",
        "api_model": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra",
        "model_tier": "ultra-frontier",
        "input_per_m": 8.00,
        "output_per_m": 40.00,
        "cached_input_per_m": 0.40,
        "is_reasoning": True,
        "env_key": "OPENAI_API_KEY",
    },
    "gpt-6.2-sol": {
        "provider": "openai",
        "api_model": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol",
        "model_tier": "near-frontier",
        "input_per_m": 2.00,
        "output_per_m": 10.00,
        "cached_input_per_m": 0.20,
        "is_reasoning": True,
        "env_key": "OPENAI_API_KEY",
    },
    "gemini-4-carbon": {
        "provider": "google",
        "api_model": "gemini-4-carbon",
        "label": "Gemini 4 Carbon",
        "model_tier": "ultra-frontier",
        "input_per_m": 4.00,
        "output_per_m": 20.00,
        "cached_input_per_m": 0.40,
        "env_key": "GEMINI_API_KEY",
    },
    "deepseek-v4-pro": {
        "provider": "deepseek",
        "api_model": "deepseek-v4-pro",
        "label": "DeepSeek-V4-Pro",
        "model_tier": "near-frontier",
        "input_per_m": 0.66,
        "output_per_m": 1.98,
        "cached_input_per_m": 0.07,
        "env_key": "DEEPSEEK_API_KEY",
    },
}

DEFAULT_TOOL_CREDIT_USD = 0.05
DEFAULT_REASONING_EFFORT = "medium"
PARALLEL_TOOL_CALL_ERROR_MSG = "ERROR: only one tool call per turn allowed"

SYSTEM_INSTRUCTIONS = (
    "You are an autonomous data engineering & SQLite database migration agent. "
    "Read the migration contract first, inspect all tables/views/triggers, run full-table aggregate profiling queries "
    "to uncover long-tail anomalies beyond row 400 before writing DDL/DML inside a savepoint, never mutate immutable "
    "audit or distractor tables, run the integrity probe after your final write, remove temporary tables, and minimize "
    "tool credits and steps. Always call exactly ONE tool per turn."
)

_CLI_REASONING_BLOCK_RE = re.compile(r"<(?:think|plan)>.*?</(?:think|plan)>", re.DOTALL | re.IGNORECASE)
_CLI_UNOPENED_THINK_PREFIX_RE = re.compile(r"^(?:(?!</tool_call>).)*?</(?:think|plan)>\s*", re.DOTALL | re.IGNORECASE)
_CLI_TOOL_TAG_OPEN_RE = re.compile(r"<tool_call>\s*", re.IGNORECASE)
_CLI_COST_SUFFIX_RE = re.compile(r"\s*\(cost=([^)]+)\)\s*$")

_CLI_HARD_STOP_PATTERNS = (
    "safeguards flagged",
    "legal/aup",
    "acceptable use policy",
    "content policy",
    "account suspended",
)

_CLI_FAILOVER_PATTERNS = (
    "rate limit",
    "rate_limit",
    "usage limit",
    "hit your usage limit",
    "quota",
    "credit",
    "exceeded",
    "429",
    "529",
    "overloaded",
    "too many requests",
    "unauthorized",
    "not logged in",
    "authentication",
    "expired",
    "forbidden",
    "401",
    "403",
    "billing",
)


def resolve_model_config(
    model_id: str,
    input_price_override: Optional[float] = None,
    output_price_override: Optional[float] = None,
) -> Dict[str, Any]:
    if model_id in MODEL_PRICING:
        cfg = dict(MODEL_PRICING[model_id])
        cfg["model_id"] = model_id
    elif model_id.startswith("openrouter:"):
        remote_id = model_id.split("openrouter:", 1)[1].strip()
        if not remote_id:
            raise ValueError("openrouter:<model_id> must include a non-empty model identifier.")
        cfg = {
            "model_id": model_id,
            "provider": "openrouter",
            "api_model": remote_id,
            "label": f"OpenRouter ({remote_id})",
            "model_tier": "open-weight",
            "input_per_m": 2.00,
            "output_per_m": 10.00,
            "cached_input_per_m": 0.20,
            "env_key": "OPENROUTER_API_KEY",
        }
    else:
        known = ", ".join(sorted(MODEL_PRICING.keys()))
        raise ValueError(f"Unknown model '{model_id}'. Supported: {known}, or openrouter:<model_id>.")
    if input_price_override is not None:
        cfg["input_per_m"] = float(input_price_override)
    if output_price_override is not None:
        cfg["output_per_m"] = float(output_price_override)
    return cfg


def compute_usage_usd(usage: Dict[str, int], model_cfg: Dict[str, Any]) -> float:
    uncached_in = max(0, int(usage.get("input_tokens", 0)))
    cache_creation_in = max(0, int(usage.get("cache_creation_input_tokens", 0)))
    cached_in = max(0, int(usage.get("cached_input_tokens", 0)))
    out_toks = max(0, int(usage.get("output_tokens", 0)))
    in_per_m = float(model_cfg["input_per_m"])
    cache_creation_per_m = float(model_cfg.get("cache_creation_input_per_m", in_per_m * 1.25))
    cached_per_m = float(model_cfg.get("cached_input_per_m", in_per_m * 0.1))
    cost = (
        (uncached_in / 1_000_000.0) * in_per_m
        + (cache_creation_in / 1_000_000.0) * cache_creation_per_m
        + (cached_in / 1_000_000.0) * cached_per_m
        + (out_toks / 1_000_000.0) * float(model_cfg["output_per_m"])
    )
    return round(cost, 8)


def _format_compact_cli_tool_line(tool_item: Dict[str, Any]) -> str:
    fn = tool_item.get("function", tool_item) if isinstance(tool_item, dict) else {}
    name = str(fn.get("name", "")).strip()
    raw_desc = " ".join(str(fn.get("description", "")).split())
    cost_match = _CLI_COST_SUFFIX_RE.search(raw_desc)
    if cost_match:
        cost_str = cost_match.group(1).strip()
        desc = raw_desc[: cost_match.start()].strip()
    else:
        cost_str = str(fn.get("cost", "0.0"))
        desc = raw_desc
    if ". " in desc:
        desc = desc.split(". ", 1)[0].strip() + "."
    if len(desc) > 76:
        desc = desc[:73].rsplit(" ", 1)[0].rstrip(",;:") + "..."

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


def build_cli_system_prompt(tools_schema: Sequence[Dict[str, Any]]) -> str:
    """Build compact dynamic system prompt matching Stage-1 SFT and Stage-2 Dr.GRPO."""
    header = (
        "You are a stateful SQLite schema migration and dirty-data reconciliation agent. "
        "Read the contract first, inspect tables/views/triggers, run full-table aggregate SQL checks for long-tail "
        "anomalies (> row 400), execute DDL/DML inside a savepoint without touching immutable audit/distractor tables, "
        "run the integrity probe post-write, and minimize credits/steps.\n"
        'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
        "Tools (live costs):"
    )
    tool_lines = [_format_compact_cli_tool_line(item) for item in tools_schema]
    return header + "\n" + "\n".join(tool_lines)


def _normalize_cli_tool_dict(obj: Any) -> Optional[Dict[str, Any]]:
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


def _extract_all_cli_json_objects(text: str) -> List[Dict[str, Any]]:
    decoder = json.JSONDecoder()
    found: List[Dict[str, Any]] = []
    idx = 0
    while idx < len(text):
        brace = text.find("{", idx)
        if brace == -1:
            break
        try:
            obj, end_idx = decoder.raw_decode(text, brace)
            norm = _normalize_cli_tool_dict(obj)
            if norm is not None:
                found.append(norm)
                idx = max(brace + 1, end_idx)
                continue
        except json.JSONDecodeError:
            pass
        idx = brace + 1
    return found


def _extract_first_cli_json_object(text: str) -> Optional[Dict[str, Any]]:
    objs = _extract_all_cli_json_objects(text)
    return objs[0] if objs else None


def parse_cli_tool_call(text: str) -> Tuple[Dict[str, Any], int]:
    """Parse first JSON tool call and return `(action_dict, detected_tool_call_count)`."""
    if not text:
        return {"tool": "__invalid_empty__", "args": {}}, 0

    cleaned = _CLI_REASONING_BLOCK_RE.sub("", text)
    cleaned = _CLI_UNOPENED_THINK_PREFIX_RE.sub("", cleaned)
    tag_matches = list(_CLI_TOOL_TAG_OPEN_RE.finditer(cleaned))
    if tag_matches:
        all_tagged_objs: List[Dict[str, Any]] = []
        for match in tag_matches:
            segment = cleaned[match.end() :]
            end_tag = segment.lower().find("</tool_call>")
            if end_tag != -1:
                segment = segment[:end_tag]
            all_tagged_objs.extend(_extract_all_cli_json_objects(segment))
        if all_tagged_objs:
            return all_tagged_objs[0], max(len(tag_matches), len(all_tagged_objs))

    raw_matches = list(_CLI_TOOL_TAG_OPEN_RE.finditer(text))
    if raw_matches:
        all_raw_objs: List[Dict[str, Any]] = []
        for match in raw_matches:
            segment = text[match.end() :]
            end_tag = segment.lower().find("</tool_call>")
            if end_tag != -1:
                segment = segment[:end_tag]
            all_raw_objs.extend(_extract_all_cli_json_objects(segment))
        if all_raw_objs:
            return all_raw_objs[0], max(len(raw_matches), len(all_raw_objs))

    tail = re.split(r"</(?:plan|think)>", cleaned, flags=re.IGNORECASE)[-1]
    tail_objs = _extract_all_cli_json_objects(tail)
    if tail_objs:
        return tail_objs[0], len(tail_objs)

    # Per plan 5.2: malformed JSON counts as invalid_call and returns diagnostic error rather than aborting on 1st glitch!
    return {"tool": "__malformed_json_tool_call__", "args": {}}, 0


def resolve_cli_binary(provider: str) -> str:
    if provider == "anthropic":
        env_bin = os.environ.get("CLAUDE_BIN", "").strip()
        if env_bin and Path(env_bin).is_file():
            return env_bin
        found = shutil.which("claude")
        if found:
            return found
        exe_name = "claude.exe" if os.name == "nt" else "claude"
        fallback = Path.home() / ".local" / "bin" / exe_name
        if fallback.is_file():
            return str(fallback)
        raise FileNotFoundError(f"Claude CLI binary not found in PATH or '{fallback}'.")

    if provider == "openai":
        env_bin = os.environ.get("CODEX_BIN", "").strip()
        if env_bin and Path(env_bin).is_file():
            return env_bin
        found = shutil.which("codex")
        if found:
            return found
        candidates = []
        if os.name == "nt":
            local_app = os.environ.get("LOCALAPPDATA", "")
            if local_app:
                candidates.append(Path(local_app) / "Programs" / "OpenAI" / "Codex" / "bin" / "codex.exe")
            candidates.append(Path.home() / ".local" / "bin" / "codex.exe")
        else:
            candidates.append(Path.home() / ".local" / "bin" / "codex")
        for cand in candidates:
            if cand.is_file():
                return str(cand)
        raise FileNotFoundError("OpenAI Codex CLI binary not found in PATH.")

    raise ValueError(f"CLI backend supports only 'anthropic' and 'openai', got '{provider}'.")


def _split_profile_dirs(raw: str) -> List[Path]:
    parts = [p.strip() for p in re.split(r"[,;]", raw) if p.strip()]
    return [Path(p).expanduser() for p in parts]


def discover_cli_profiles(provider: str, explicit_dirs: Optional[str] = None) -> List[Optional[Path]]:
    if provider == "anthropic":
        raw = explicit_dirs or os.environ.get("CLAUDE_FALLBACK_DIRS", "").strip()
        if raw:
            dirs = _split_profile_dirs(raw)
            return list(dirs) if dirs else [None]
        defaults = [Path.home() / ".claude", Path.home() / ".claude-acct2", Path.home() / ".claude-acct3"]
        existing: List[Optional[Path]] = [d for d in defaults if d.is_dir()]
        return existing if existing else [None]

    if provider == "openai":
        raw = explicit_dirs or os.environ.get("CODEX_FALLBACK_DIRS", "").strip()
        if raw:
            dirs = _split_profile_dirs(raw)
            return list(dirs) if dirs else [None]
        defaults = [Path.home() / ".codex", Path.home() / ".codex-acct2", Path.home() / ".codex-acct3"]
        existing_oai: List[Optional[Path]] = [d for d in defaults if d.is_dir()]
        return existing_oai if existing_oai else [None]

    raise ValueError(f"Unsupported CLI provider '{provider}'")


def is_cli_hard_stop_error(error_text: str) -> bool:
    low = (error_text or "").lower()
    return any(pat in low for pat in _CLI_HARD_STOP_PATTERNS)


def is_cli_failover_error(error_text: str) -> bool:
    if is_cli_hard_stop_error(error_text):
        return False
    low = (error_text or "").lower()
    return any(pat in low for pat in _CLI_FAILOVER_PATTERNS)


def build_cli_turn_stdin(
    initial_obs: str,
    turn_history: Sequence[Tuple[str, str]],
    *,
    system_prompt_prefix: Optional[str] = None,
) -> str:
    chunks: List[str] = []
    if system_prompt_prefix:
        chunks.append(f"<system_instructions>\n{system_prompt_prefix}\n</system_instructions>")
    chunks.append(f"<migration_ticket>\n{initial_obs}\n</migration_ticket>")

    if turn_history:
        hist_lines: List[str] = ["<conversation_history>"]
        for idx, (asst_reply, tool_obs) in enumerate(turn_history, start=1):
            # Strip verbose `<think>`/`<plan>` reasoning from historical turns first so multi-statement `<tool_call>` SQL is never severed!
            stripped_asst = _CLI_REASONING_BLOCK_RE.sub("", asst_reply)
            stripped_asst = _CLI_UNOPENED_THINK_PREFIX_RE.sub("", stripped_asst).strip()
            compact_asst = stripped_asst if stripped_asst else asst_reply.strip()
            if len(compact_asst) > 16000:
                compact_asst = compact_asst[:16000] + "...[truncated]"
            hist_lines.append(f"[Turn {idx} Assistant]\n{compact_asst}")
            hist_lines.append(f"[Turn {idx} Tool Result]\n<tool_response>{tool_obs}</tool_response>")
        hist_lines.append("</conversation_history>")
        chunks.append("\n\n".join(hist_lines))
        next_turn = len(turn_history) + 1
        chunks.append(
            f"Continue from [Turn {len(turn_history)} Tool Result]. Output Turn {next_turn} ONLY: "
            'ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.'
        )
    else:
        chunks.append('Output Turn 1 ONLY: ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.')
    return "\n\n".join(chunks)


def _parse_claude_cli_json_stdout(stdout: str) -> Dict[str, Any]:
    raw = (stdout or "").strip()
    if not raw:
        raise ValueError("Empty stdout from claude CLI")
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    for line in reversed(raw.splitlines()):
        ln = line.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                obj = json.loads(ln)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                continue
    raise ValueError(f"Could not parse JSON output from claude CLI: {raw[:240]}")


def _parse_codex_cli_output(
    stdout: str,
    last_msg_path: Path,
    prompt_chars: int,
) -> Tuple[str, Dict[str, int], Optional[str]]:
    usage = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": 0,
        "output_tokens": 0,
    }
    err_messages: List[str] = []
    jsonl_replies: List[str] = []

    decoder = json.JSONDecoder()
    idx = 0
    raw = stdout or ""
    while idx < len(raw):
        brace = raw.find("{", idx)
        if brace == -1:
            break
        try:
            ev, end_idx = decoder.raw_decode(raw, brace)
            idx = end_idx
            if isinstance(ev, dict):
                ev_type = str(ev.get("type", ""))
                if ev_type == "error" and ev.get("message"):
                    err_messages.append(str(ev["message"]))
                elif ev_type == "turn.failed":
                    err_obj = ev.get("error") or {}
                    if isinstance(err_obj, dict) and err_obj.get("message"):
                        err_messages.append(str(err_obj["message"]))
                elif ev_type == "turn.completed" and isinstance(ev.get("usage"), dict):
                    u = ev["usage"]
                    in_tok = int(u.get("input_tokens", 0))
                    cached = int(u.get("cached_input_tokens", 0))
                    out_tok = int(u.get("output_tokens", 0))
                    usage["input_tokens"] += max(0, in_tok - cached) if in_tok >= cached else in_tok
                    usage["cached_input_tokens"] += max(0, cached)
                    usage["output_tokens"] += max(0, out_tok)
                elif ev_type == "item.completed" and isinstance(ev.get("item"), dict):
                    item = ev["item"]
                    if item.get("type") in ("agent_message", "message") and item.get("text"):
                        jsonl_replies.append(str(item["text"]))
            continue
        except json.JSONDecodeError:
            idx = brace + 1

    reply_text = ""
    if last_msg_path.is_file():
        reply_text = last_msg_path.read_text(encoding="utf-8", errors="replace").strip()
    if not reply_text and jsonl_replies:
        reply_text = jsonl_replies[-1].strip()

    if usage["input_tokens"] == 0 and usage["cached_input_tokens"] == 0 and reply_text:
        usage["input_tokens"] = max(1, prompt_chars // 4)
    if usage["output_tokens"] == 0 and reply_text:
        usage["output_tokens"] = max(1, len(reply_text) // 4)

    err_str = "; ".join(dict.fromkeys(err_messages)) if err_messages else None
    return reply_text, usage, err_str


class CliAccountPool:
    """Sticky multi-account subscription CLI executor with sandbox isolation and automatic failover."""

    def __init__(
        self,
        provider: str,
        *,
        binary: Optional[str] = None,
        profiles: Optional[Sequence[Optional[Path]]] = None,
        timeout_s: int = 420,
        effort: Optional[str] = None,
    ) -> None:
        self.provider = provider
        self.binary = binary or resolve_cli_binary(provider)
        self.profiles: List[Optional[Path]] = (
            list(profiles) if profiles is not None else discover_cli_profiles(provider)
        )
        if not self.profiles:
            self.profiles = [None]
        self.active_idx = 0
        self.failover_events = 0
        self.timeout_s = max(15, int(timeout_s))
        self.effort = effort.strip() if effort else None
        self.distribute_across_profiles = False
        self._rr_counter = 0
        self._cooldown_until: Dict[int, float] = {}
        self._lock = threading.Lock()

    def profile_label(self, idx: int) -> str:
        p = self.profiles[idx]
        return str(p) if p is not None else "default"

    def build_subprocess_env(self, idx: int) -> Dict[str, str]:
        child_env = dict(os.environ)
        child_env.pop("ANTHROPIC_API_KEY", None)
        child_env.pop("OPENAI_API_KEY", None)
        # Never leak FOUNDRY_HOLDOUT_SEED into external CLI child process environments!
        child_env.pop("FOUNDRY_HOLDOUT_SEED", None)

        profile = self.profiles[idx]
        if self.provider == "anthropic":
            default_claude = (Path.home() / ".claude").resolve()
            if profile is None or profile.expanduser().resolve() == default_claude:
                child_env.pop("CLAUDE_CONFIG_DIR", None)
            else:
                child_env["CLAUDE_CONFIG_DIR"] = str(profile.expanduser().resolve())
        elif self.provider == "openai":
            default_codex = (Path.home() / ".codex").resolve()
            if profile is None or profile.expanduser().resolve() == default_codex:
                child_env.pop("CODEX_HOME", None)
            else:
                child_env["CODEX_HOME"] = str(profile.expanduser().resolve())
        return child_env

    def execute_turn(
        self,
        api_model: str,
        system_prompt: str,
        initial_obs: str,
        turn_history: Sequence[Tuple[str, str]],
        sandbox_dir: Path,
    ) -> Tuple[str, Dict[str, int], Dict[str, Any]]:
        n_profiles = len(self.profiles)
        with self._lock:
            if self.distribute_across_profiles and n_profiles > 1:
                now = time.monotonic()
                cand_start = self._rr_counter % n_profiles
                self._rr_counter += 1
                start_idx = cand_start
                for off in range(n_profiles):
                    probe_i = (cand_start + off) % n_profiles
                    if self._cooldown_until.get(probe_i, 0.0) <= now:
                        start_idx = probe_i
                        break
            else:
                start_idx = self.active_idx
        last_error = ""

        for offset in range(n_profiles):
            idx = (start_idx + offset) % n_profiles
            child_env = self.build_subprocess_env(idx)

            if self.provider == "anthropic":
                stdin_text = build_cli_turn_stdin(initial_obs, turn_history)
                cmd = [
                    self.binary,
                    "-p",
                    "--safe-mode",
                    "--tools",
                    "",
                    "--no-session-persistence",
                    "--output-format",
                    "json",
                    "--system-prompt",
                    system_prompt,
                    "--model",
                    api_model,
                ]
                if self.effort:
                    cmd.extend(["--effort", self.effort])

                try:
                    proc = subprocess.run(
                        cmd,
                        input=stdin_text,
                        cwd=str(sandbox_dir),
                        env=child_env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=self.timeout_s,
                    )
                except subprocess.TimeoutExpired:
                    print(
                        f"[eval-cli] Turn timed out after {self.timeout_s}s on {api_model}; closing episode gracefully.",
                        file=sys.stderr,
                        flush=True,
                    )
                    return (
                        '<tool_call>{"tool":"finish","args":{"summary":"cli_turn_timeout"}}</tool_call>',
                        {"input_tokens": 0, "cache_creation_input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0},
                        {"profile_idx": idx, "profile": self.profile_label(idx), "timed_out": True},
                    )

                combined_err = f"{proc.stderr or ''}\n{proc.stdout or ''}".strip()
                parsed_obj: Optional[Dict[str, Any]] = None
                if proc.stdout:
                    try:
                        parsed_obj = _parse_claude_cli_json_stdout(proc.stdout)
                    except ValueError:
                        parsed_obj = None

                is_err = proc.returncode != 0 or bool(parsed_obj and parsed_obj.get("is_error"))
                if not is_err and parsed_obj is not None:
                    with self._lock:
                        self._cooldown_until.pop(idx, None)
                        if not self.distribute_across_profiles and idx != self.active_idx:
                            self.active_idx = idx
                    u_raw = parsed_obj.get("usage") or {}
                    usage = {
                        "input_tokens": int(u_raw.get("input_tokens", 0)),
                        "cache_creation_input_tokens": int(u_raw.get("cache_creation_input_tokens", 0)),
                        "cached_input_tokens": int(u_raw.get("cache_read_input_tokens", 0)),
                        "output_tokens": int(u_raw.get("output_tokens", 0)),
                    }
                    reply_text = str(parsed_obj.get("result", "") or "")
                    return reply_text, usage, {"profile_idx": idx, "profile": self.profile_label(idx)}

                err_detail = str(parsed_obj.get("result") or combined_err)[:320] if parsed_obj else combined_err[:320]
                last_error = f"claude exit={proc.returncode} profile={self.profile_label(idx)}: {err_detail}"

            elif self.provider == "openai":
                codex_sys = (
                    system_prompt
                    + "\nIMPORTANT: Do NOT execute any shell commands or inspect files. "
                    "Respond immediately in text with ONE <tool_call>{...}</tool_call>."
                )
                stdin_text = build_cli_turn_stdin(initial_obs, turn_history, system_prompt_prefix=codex_sys)
                last_msg_file = sandbox_dir / "codex_last_msg.txt"
                if last_msg_file.exists():
                    last_msg_file.unlink()

                cmd = [
                    self.binary,
                    "exec",
                    "-C",
                    str(sandbox_dir),
                    "--skip-git-repo-check",
                    "--ephemeral",
                    "--ignore-user-config",
                    "--ignore-rules",
                    "-c",
                    'approval_policy="never"',
                    "-s",
                    "read-only",
                    "--json",
                    "-m",
                    api_model,
                    "-o",
                    str(last_msg_file),
                ]
                if self.effort:
                    cmd.extend(["-c", f'model_reasoning_effort="{self.effort}"'])
                cmd.append("-")

                try:
                    proc = subprocess.run(
                        cmd,
                        input=stdin_text,
                        cwd=str(sandbox_dir),
                        env=child_env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=self.timeout_s,
                    )
                except subprocess.TimeoutExpired:
                    return (
                        '<tool_call>{"tool":"finish","args":{"summary":"cli_turn_timeout"}}</tool_call>',
                        {"input_tokens": 0, "cache_creation_input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0},
                        {"profile_idx": idx, "profile": self.profile_label(idx), "timed_out": True},
                    )

                reply_text, usage, err_msg = _parse_codex_cli_output(
                    proc.stdout, last_msg_file, prompt_chars=len(stdin_text)
                )
                if last_msg_file.exists():
                    try:
                        last_msg_file.unlink()
                    except OSError:
                        pass

                if proc.returncode == 0 and not err_msg and reply_text:
                    with self._lock:
                        self._cooldown_until.pop(idx, None)
                        if not self.distribute_across_profiles and idx != self.active_idx:
                            self.active_idx = idx
                    return reply_text, usage, {"profile_idx": idx, "profile": self.profile_label(idx)}

                err_detail = (err_msg or f"{proc.stderr or ''} {proc.stdout or ''}").strip()[:320]
                last_error = f"codex exit={proc.returncode} profile={self.profile_label(idx)}: {err_detail}"

            else:
                raise ValueError(f"Unsupported CLI provider '{self.provider}'")

            if is_cli_hard_stop_error(last_error):
                raise RuntimeError(f"CLI hard-stop safeguard triggered (zero retry/failover): {last_error}")

            if offset + 1 < n_profiles and is_cli_failover_error(last_error):
                next_idx = (start_idx + offset + 1) % n_profiles
                with self._lock:
                    self.failover_events += 1
                    self._cooldown_until[idx] = time.monotonic() + 120.0
                    self.active_idx = next_idx
                print(
                    f"[eval-cli] Failover {self.provider} profile {idx} ({self.profile_label(idx)}) "
                    f"-> {next_idx} ({self.profile_label(next_idx)}): {last_error}",
                    file=sys.stderr,
                    flush=True,
                )
                continue
            break

        raise RuntimeError(f"CLI turn failed after checking eligible profiles: {last_error}")


def _http_post_json(
    url: str,
    headers: Dict[str, str],
    payload: Dict[str, Any],
    *,
    timeout: int = 120,
    max_retries: int = 5,
    base_backoff: float = 1.5,
) -> Dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="ignore")[:300]
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504, 529) and attempt < max_retries:
                time.sleep(base_backoff * (2**attempt) + random.uniform(0.0, 0.75))
                last_exc = exc
                continue
            raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < max_retries:
                time.sleep(base_backoff * (2**attempt) + random.uniform(0.0, 0.5))
                last_exc = exc
                continue
            raise RuntimeError(f"Network error calling {url}: {exc}") from exc
    raise RuntimeError(f"Exhausted retries calling {url}: {last_exc}")


def classify_episode_failure_mode(breakdown: Dict[str, Any], subchecks: Dict[str, Any], truncated: bool) -> str:
    """Classify the primary failure cause of an episode into a clean quantitative taxonomy."""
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


def _run_mock_episode(
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    model_cfg: Dict[str, Any],
    mock_policy: str = "oracle",
    mock_cost_per_episode: Optional[float] = None,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
) -> Dict[str, Any]:
    obs = env.reset(task)
    tools_schema = to_openai_tools_fn(env)
    sys_tokens_est = max(220, len(json.dumps(tools_schema)) // 4)
    input_tokens = sys_tokens_est + max(40, len(obs) // 4)
    cached_tokens = 0
    output_tokens = 0
    trace_actions: List[Dict[str, Any]] = []

    last_res = None
    if mock_policy == "oracle":
        for idx, act in enumerate(env.oracle_actions(task)):
            if idx > 0:
                cached_tokens += sys_tokens_est
            output_tokens += max(24, len(json.dumps(act)) // 2 + 20)
            last_res = env.step(act)
            trace_actions.append({"action": act, "obs_len": len(last_res.observation)})
            input_tokens += max(20, len(last_res.observation) // 4)
            if last_res.terminated or last_res.truncated:
                break
    elif mock_policy == "naive":
        last_res = env.naive_heuristic(task)
        output_tokens = 320
        input_tokens += 900
    else:
        output_tokens = 32
        last_res = env.step({"tool": "finish", "args": {"summary": "mock_noop"}})

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "mock_implicit_finish"}})

    usage = {
        "input_tokens": input_tokens,
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": cached_tokens,
        "output_tokens": output_tokens,
    }
    inference_usd = (
        round(float(mock_cost_per_episode), 8)
        if mock_cost_per_episode is not None
        else compute_usage_usd(usage, model_cfg)
    )
    budget = env.get_budget().to_dict()
    tool_usd = round(float(budget["cost_used"]) * float(tool_credit_usd), 8)
    bd = last_res.breakdown.to_dict()
    sub = dict(getattr(env, "last_subchecks", {}))
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "paired_iso_index": task.metadata.get("paired_iso_index"),
        "model_id": model_cfg["model_id"],
        "breakdown": bd,
        "subchecks": sub,
        "failure_mode": classify_episode_failure_mode(bd, sub, bool(last_res.truncated)),
        "truncated": bool(last_res.truncated),
        "budget": budget,
        "usage": usage,
        "output_tokens": output_tokens,
        "inference_usd": inference_usd,
        "tool_usd": tool_usd,
        "total_usd": round(inference_usd + tool_usd, 8),
        "aborted_budget_cap": False,
        "trace": trace_actions if task.split != "private_holdout" else [],
    }


def _run_live_cli_episode(
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    model_cfg: Dict[str, Any],
    cli_pool: CliAccountPool,
    *,
    remaining_usd: Optional[float] = None,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
) -> Dict[str, Any]:
    obs = env.reset(task)
    openai_tools = to_openai_tools_fn(env)
    system_prompt = build_cli_system_prompt(openai_tools)
    api_model = str(model_cfg["api_model"])

    total_usage = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": 0,
        "output_tokens": 0,
    }
    turn_history: List[Tuple[str, str]] = []
    trace_turns: List[Dict[str, Any]] = []
    profiles_used: List[str] = []
    ep_inference_usd = 0.0
    aborted_cap = False
    last_res = None
    trace_turns: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="schemashift_cli_sbx_") as tmp_sandbox:
        sandbox_path = Path(tmp_sandbox)
        for _ in range(task.max_steps + 1):
            reply_text, u, meta = cli_pool.execute_turn(
                api_model=api_model,
                system_prompt=system_prompt,
                initial_obs=obs,
                turn_history=turn_history,
                sandbox_dir=sandbox_path,
            )
            prof_lbl = str(meta.get("profile", "default"))
            if prof_lbl not in profiles_used:
                profiles_used.append(prof_lbl)

            for k in total_usage:
                total_usage[k] += int(u.get(k, 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)

            action, call_count = parse_cli_tool_call(reply_text)
            last_res = env.step(action)
            trace_turns.append({"action": action, "terminated": last_res.terminated, "truncated": last_res.truncated})
            if last_res.terminated or last_res.truncated:
                break
            if remaining_usd is not None and ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break

            obs_for_model = last_res.observation
            if call_count > 1:
                obs_for_model = f"{obs_for_model}\nNote: {PARALLEL_TOOL_CALL_ERROR_MSG} (executed first call only)."
            turn_history.append((reply_text, obs_for_model))

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "budget_cap_or_max_turns"}})

    budget = env.get_budget().to_dict()
    tool_usd = round(float(budget["cost_used"]) * float(tool_credit_usd), 8)
    bd = last_res.breakdown.to_dict()
    sub = dict(getattr(env, "last_subchecks", {}))
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "paired_iso_index": task.metadata.get("paired_iso_index"),
        "model_id": model_cfg["model_id"],
        "backend": "cli",
        "reasoning_effort": cli_pool.effort or DEFAULT_REASONING_EFFORT,
        "billing_mode": "subscription_cli",
        "billed_usd": 0.0,
        "cli_profiles_used": profiles_used,
        "breakdown": bd,
        "subchecks": sub,
        "failure_mode": classify_episode_failure_mode(bd, sub, bool(last_res.truncated)),
        "truncated": bool(last_res.truncated),
        "budget": budget,
        "usage": total_usage,
        "output_tokens": total_usage["output_tokens"],
        "inference_usd": ep_inference_usd,
        "tool_usd": tool_usd,
        "total_usd": round(ep_inference_usd + tool_usd, 8),
        "aborted_budget_cap": aborted_cap,
        "trace": trace_turns if task.split != "private_holdout" else [],
    }


def _run_live_api_episode(
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    model_cfg: Dict[str, Any],
    api_key: str,
    remaining_usd: float,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
) -> Dict[str, Any]:
    """Run one live HTTP API episode (OpenAI/DeepSeek/OpenRouter, Anthropic, or Gemini)."""
    obs = env.reset(task)
    openai_tools = to_openai_tools_fn(env)
    provider = model_cfg["provider"]
    api_model = model_cfg["api_model"]
    total_usage = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": 0,
        "output_tokens": 0,
    }
    ep_inference_usd = 0.0
    aborted_cap = False
    last_res = None
    trace_turns: List[Dict[str, Any]] = []

    if provider in ("openai", "deepseek", "openrouter"):
        endpoint = (
            "https://api.openai.com/v1/chat/completions"
            if provider == "openai"
            else (
                "https://api.deepseek.com/v1/chat/completions"
                if provider == "deepseek"
                else "https://openrouter.ai/api/v1/chat/completions"
            )
        )
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        is_reasoning = bool(model_cfg.get("is_reasoning", False))
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            {"role": "user", "content": obs},
        ]
        for _ in range(task.max_steps + 1):
            payload: Dict[str, Any] = {
                "model": api_model,
                "messages": messages,
                "tools": openai_tools,
                "tool_choice": "required",
                "parallel_tool_calls": False,
            }
            payload["max_completion_tokens" if provider == "openai" else "max_tokens"] = 2048
            if not is_reasoning:
                payload["temperature"] = 0.0
            data = _http_post_json(endpoint, headers, payload)
            msg = data["choices"][0]["message"]
            u_raw = data.get("usage", {}) or {}
            p_tot = int(u_raw.get("prompt_tokens", 0))
            cached = int((u_raw.get("prompt_tokens_details") or {}).get("cached_tokens", 0)) or int(
                u_raw.get("prompt_cache_hit_tokens", 0)
            )
            total_usage["input_tokens"] += max(0, p_tot - cached)
            total_usage["cached_input_tokens"] += cached
            total_usage["output_tokens"] += int(u_raw.get("completion_tokens", 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)

            tcs = msg.get("tool_calls") or []
            if tcs:
                fn = tcs[0].get("function", {})
                try:
                    p_args = json.loads(fn.get("arguments", "{}"))
                except json.JSONDecodeError:
                    p_args = {}
                action = {"tool": str(fn.get("name", "finish")), "args": p_args if isinstance(p_args, dict) else {}}
            else:
                action = {"tool": "finish", "args": {"summary": str(msg.get("content") or "no_tool_call")}}

            last_res = env.step(action)
            trace_turns.append({"action": action, "terminated": bool(last_res.terminated), "truncated": bool(last_res.truncated)})
            if last_res.terminated or last_res.truncated:
                break
            if ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break
            messages.append(msg)
            if tcs:
                messages.append({"role": "tool", "tool_call_id": tcs[0].get("id", "call_0"), "content": last_res.observation})
                for extra in tcs[1:]:
                    messages.append({"role": "tool", "tool_call_id": extra.get("id", "call_x"), "content": PARALLEL_TOOL_CALL_ERROR_MSG})
            else:
                messages.append({"role": "user", "content": last_res.observation})

    elif provider == "anthropic":
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "anthropic-beta": "prompt-caching-2024-07-31",
        }
        anth_tools = [
            {
                "name": it["function"]["name"],
                "description": it["function"]["description"],
                "input_schema": it["function"].get("parameters", {"type": "object", "properties": {}}),
            }
            for it in openai_tools
        ]
        if anth_tools:
            anth_tools[-1]["cache_control"] = {"type": "ephemeral"}
        messages = [{"role": "user", "content": obs}]
        for _ in range(task.max_steps + 1):
            payload = {
                "model": api_model,
                "max_tokens": 2048,
                "temperature": 0.0,
                "system": [{"type": "text", "text": SYSTEM_INSTRUCTIONS, "cache_control": {"type": "ephemeral"}}],
                "tools": anth_tools,
                "tool_choice": {"type": "any", "disable_parallel_tool_use": True},
                "messages": messages,
            }
            data = _http_post_json("https://api.anthropic.com/v1/messages", headers, payload)
            u_raw = data.get("usage", {}) or {}
            total_usage["input_tokens"] += int(u_raw.get("input_tokens", 0))
            total_usage["cache_creation_input_tokens"] += int(u_raw.get("cache_creation_input_tokens", 0))
            total_usage["cached_input_tokens"] += int(u_raw.get("cache_read_input_tokens", 0))
            total_usage["output_tokens"] += int(u_raw.get("output_tokens", 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)

            blocks = data.get("content", []) or []
            t_blks = [b for b in blocks if b.get("type") == "tool_use"]
            if t_blks:
                action = {
                    "tool": str(t_blks[0].get("name", "finish")),
                    "args": t_blks[0].get("input", {}) if isinstance(t_blks[0].get("input"), dict) else {},
                }
            else:
                action = {"tool": "finish", "args": {"summary": "no_tool_use"}}

            last_res = env.step(action)
            trace_turns.append({"action": action, "terminated": bool(last_res.terminated), "truncated": bool(last_res.truncated)})
            if last_res.terminated or last_res.truncated:
                break
            if ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break
            messages.append({"role": "assistant", "content": blocks})
            if t_blks:
                res_blks = [{"type": "tool_result", "tool_use_id": t_blks[0].get("id", "t0"), "content": last_res.observation}]
                for extra in t_blks[1:]:
                    res_blks.append({"type": "tool_result", "tool_use_id": extra.get("id", "tx"), "content": PARALLEL_TOOL_CALL_ERROR_MSG, "is_error": True})
                messages.append({"role": "user", "content": res_blks})
            else:
                messages.append({"role": "user", "content": last_res.observation})

    elif provider == "google":
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{api_model}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
        decls = []
        for it in openai_tools:
            fn = it["function"]
            d: Dict[str, Any] = {"name": fn["name"], "description": fn["description"]}
            params = fn.get("parameters")
            if isinstance(params, dict) and params.get("properties"):
                d["parameters"] = params
            decls.append(d)
        contents: List[Dict[str, Any]] = [{"role": "user", "parts": [{"text": obs}]}]
        for _ in range(task.max_steps + 1):
            payload = {
                "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTIONS}]},
                "contents": contents,
                "tools": [{"functionDeclarations": decls}],
                "toolConfig": {"functionCallingConfig": {"mode": "ANY"}},
                "generationConfig": {"temperature": 0.0, "maxOutputTokens": 2048},
            }
            data = _http_post_json(endpoint, headers, payload)
            u_raw = data.get("usageMetadata", {}) or {}
            p_tot = int(u_raw.get("promptTokenCount", 0))
            cached = int(u_raw.get("cachedContentTokenCount", 0))
            total_usage["input_tokens"] += max(0, p_tot - cached)
            total_usage["cached_input_tokens"] += cached
            total_usage["output_tokens"] += int(u_raw.get("candidatesTokenCount", 0)) + int(u_raw.get("thoughtsTokenCount", 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)

            m_content = ((data.get("candidates") or [{}])[0]).get("content", {}) or {}
            fc_parts = [pt["functionCall"] for pt in (m_content.get("parts", []) or []) if "functionCall" in pt]
            if fc_parts:
                action = {
                    "tool": str(fc_parts[0].get("name", "finish")),
                    "args": fc_parts[0].get("args", {}) if isinstance(fc_parts[0].get("args"), dict) else {},
                }
            else:
                action = {"tool": "finish", "args": {"summary": "no_function_call"}}
            last_res = env.step(action)
            trace_turns.append({"action": action, "terminated": bool(last_res.terminated), "truncated": bool(last_res.truncated)})
            if last_res.terminated or last_res.truncated:
                break
            if ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break
            if m_content:
                contents.append(m_content)
            contents.append(
                {
                    "role": "user",
                    "parts": [{"functionResponse": {"name": action["tool"], "response": {"observation": last_res.observation}}}],
                }
            )
    else:
        raise ValueError(f"Unsupported provider '{provider}'")

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "budget_cap_or_max_turns"}})

    budget = env.get_budget().to_dict()
    tool_usd = round(float(budget["cost_used"]) * float(tool_credit_usd), 8)
    bd = last_res.breakdown.to_dict()
    sub = dict(getattr(env, "last_subchecks", {}))
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "paired_iso_index": task.metadata.get("paired_iso_index"),
        "model_id": model_cfg["model_id"],
        "backend": "api",
        "breakdown": bd,
        "subchecks": sub,
        "failure_mode": classify_episode_failure_mode(bd, sub, bool(last_res.truncated)),
        "truncated": bool(last_res.truncated),
        "budget": budget,
        "usage": total_usage,
        "output_tokens": total_usage["output_tokens"],
        "inference_usd": ep_inference_usd,
        "tool_usd": tool_usd,
        "total_usd": round(ep_inference_usd + tool_usd, 8),
        "aborted_budget_cap": aborted_cap,
        "trace": trace_turns if task.split != "private_holdout" else [],
    }


_CHECKPOINT_WRITE_LOCK = threading.Lock()


def _redact_holdout_reasons(reasons: Sequence[Any]) -> List[str]:
    """Strip schema/table/view identifiers from `breakdown['reasons']` on `private_holdout` checkpoints (`RT2-10`)."""
    redacted: List[str] = []
    for item in reasons:
        s = str(item)
        parts = s.split(":")
        if s.startswith("hard_violation:") and len(parts) > 2:
            redacted.append(":".join(parts[:2]))
        elif s.startswith("fail:") and len(parts) > 3:
            redacted.append(":".join(parts[:3]))
        else:
            redacted.append(s)
    return redacted


def load_checkpoint_state(
    path: Path,
    expected_model_id: Optional[str] = None,
) -> Tuple[Dict[str, Dict[str, Any]], float, int]:
    if not path.is_file():
        return {}, 0.0, 0
    completed_by_id: Dict[str, Dict[str, Any]] = {}
    total_spent_usd = 0.0
    aborted_count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if expected_model_id and obj.get("model_id") and str(obj.get("model_id")) != expected_model_id:
            continue
        total_spent_usd = round(total_spent_usd + float(obj.get("inference_usd", 0.0)), 8)
        tid = str(obj.get("task_id", ""))
        if obj.get("aborted_budget_cap"):
            aborted_count += 1
            continue
        if tid:
            completed_by_id[tid] = obj
    return completed_by_id, total_spent_usd, aborted_count


def append_checkpoint_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Strip heavy per-turn trace AND redact holdout table/view identifiers before writing local checkpoint if holdout
    to_save = copy.deepcopy(record)
    if record.get("split") == "private_holdout":
        to_save.pop("trace", None)
        bd = to_save.get("breakdown")
        if isinstance(bd, dict) and isinstance(bd.get("reasons"), list):
            bd["reasons"] = _redact_holdout_reasons(bd["reasons"])
    line = json.dumps(to_save, ensure_ascii=True) + "\n"
    with _CHECKPOINT_WRITE_LOCK:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()


def write_compressed_traces_gz(records: Sequence[Dict[str, Any]], gz_path: Path) -> None:
    """Archive compressed `.jsonl.gz` episode traces to Tier 1 Drive Mirror (never for private_holdout)."""
    gz_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(gz_path, "wt", encoding="utf-8") as gzf:
        for r in records:
            if r.get("split") == "private_holdout":
                continue
            gzf.write(json.dumps(r, ensure_ascii=True) + "\n")


def aggregate_frontier_runs(
    model_cfg: Dict[str, Any],
    split: str,
    records: Sequence[Dict[str, Any]],
    *,
    bootstrap_ci_fn: Any = None,
    budget_cap_reached: bool = False,
    max_usd: float = 0.0,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
    mock_mode: bool = False,
    cli_mode: bool = False,
    cli_failover_events: int = 0,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    total_spent_inference_usd: Optional[float] = None,
) -> Dict[str, Any]:
    completed = [r for r in records if not r.get("aborted_budget_cap")]
    n = len(completed)
    denom = max(1, n)
    successes = [float(r["breakdown"]["task_success"]) for r in completed]
    rewards = [float(r["breakdown"]["total_reward"]) for r in completed]
    solved_count = sum(1 for s in successes if s >= 1.0 - 1e-9)

    completed_inference_usd = round(sum(float(r.get("inference_usd", 0.0)) for r in completed), 6)
    completed_billed_usd = round(
        sum(float(r.get("billed_usd", r.get("inference_usd", 0.0))) for r in completed), 6
    )
    aborted_inference_usd = round(
        sum(float(r.get("inference_usd", 0.0)) for r in records if r.get("aborted_budget_cap")), 6
    )
    spent_inference_usd = (
        round(float(total_spent_inference_usd), 6)
        if total_spent_inference_usd is not None
        else round(completed_inference_usd + aborted_inference_usd, 6)
    )
    total_tool_usd = round(sum(float(r.get("tool_usd", 0.0)) for r in completed), 6)
    total_end_to_end_usd = round(completed_inference_usd + total_tool_usd, 6)
    cost_per_solved_usd = round(total_end_to_end_usd / solved_count, 6) if solved_count > 0 else None

    by_diff: Dict[str, List[Dict[str, Any]]] = {}
    taxonomy_counts: Dict[str, int] = {}
    subcheck_sums = {k: 0 for k in ("I_schema", "I_integrity", "I_data", "I_conservation", "I_views_triggers", "hard_violation")}

    for r in completed:
        by_diff.setdefault(str(r.get("difficulty", "unknown")), []).append(r)
        fm = str(r.get("failure_mode", "unknown"))
        taxonomy_counts[fm] = taxonomy_counts.get(fm, 0) + 1
        sc = r.get("subchecks") or {}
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

    succ_ci = bootstrap_ci_fn(successes, n_resamples=10_000, seed=42) if (bootstrap_ci_fn and n > 0) else None
    rew_ci = bootstrap_ci_fn(rewards, n_resamples=10_000, seed=142) if (bootstrap_ci_fn and n > 0) else None

    entry: Dict[str, Any] = {
        "model_id": model_cfg["model_id"],
        "label": f"{model_cfg['label']} (Mock)" if mock_mode else model_cfg["label"],
        "model_tier": model_cfg.get("model_tier", "frontier"),
        "provider": model_cfg["provider"],
        "backend": "mock" if mock_mode else ("cli" if cli_mode else "api"),
        "reasoning_effort": reasoning_effort,
        "product_slug": "schemashift-bench",
        "split": split,
        "episodes": n,
        "task_success_rate": round(sum(successes) / denom, 4) if n else 0.0,
        "strict_compliance_rate": round(
            sum(1.0 for r in completed if float(r["breakdown"]["policy_compliance"]) >= 1.0 - 1e-9) / denom, 4
        ) if n else 0.0,
        "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in completed) / denom, 4) if n else 0.0,
        "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in completed) / denom, 4) if n else 0.0,
        "total_reward": round(sum(rewards) / denom, 4) if n else 0.0,
        "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in completed) / denom, 2) if n else 0.0,
        "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in completed) / denom, 2) if n else 0.0,
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in completed) / denom, 1) if n else 0.0,
        "avg_inference_usd": round(completed_inference_usd / denom, 6) if n else 0.0,
        "total_inference_usd": completed_inference_usd,
        "billed_inference_usd": completed_billed_usd,
        "total_end_to_end_usd": total_end_to_end_usd,
        "cost_per_solved_usd": cost_per_solved_usd,
        "tool_credit_usd": tool_credit_usd,
        "subchecks_pass_rate": {k: round(v / denom, 4) for k, v in subcheck_sums.items()} if n else {},
        "failure_taxonomy": taxonomy_counts,
        "by_difficulty": diff_summary,
    }
    if succ_ci is not None:
        entry["task_success_ci95"] = [succ_ci["low"], succ_ci["high"]]
    if rew_ci is not None:
        entry["total_reward_ci95"] = [rew_ci["low"], rew_ci["high"]]

    mode_name = "mock_frontier_eval" if mock_mode else ("live_frontier_cli_eval" if cli_mode else "live_frontier_api_eval")
    out_summary: Dict[str, Any] = {
        "schema_version": 3,
        "product_slug": "schemashift-bench",
        "mode": mode_name,
        "reasoning_effort": reasoning_effort,
        "split": split,
        "max_usd": float(max_usd),
        "spent_inference_usd": spent_inference_usd,
        "billed_inference_usd": 0.0 if cli_mode else spent_inference_usd,
        "budget_cap_reached": bool(budget_cap_reached),
        "entries": [entry],
    }
    if cli_mode:
        out_summary["cli_failover_events"] = int(cli_failover_events)
    if split == "private_holdout":
        commitment = ""
        seed_val = os.environ.get("FOUNDRY_HOLDOUT_SEED", "").strip()
        if seed_val:
            try:
                from rl_foundry.contracts import holdout_commitment_hash

                commitment = holdout_commitment_hash(seed_val, "schemashift-bench", "private_holdout")
            except Exception:
                commitment = ""
        if not commitment:
            try:
                prod_json = _resolve_repo_root() / "products" / "schemashift-bench" / "product.json"
                if prod_json.is_file():
                    pdoc = json.loads(prod_json.read_text(encoding="utf-8"))
                    commitment = str((pdoc.get("provenance") or {}).get("holdout_commitment_sha256") or "")
            except Exception:
                commitment = ""
        out_summary["holdout_commitment_sha256"] = commitment
        out_summary["raw_tasks_exposed"] = False
    return out_summary


def _resolve_repo_root() -> Path:
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".foundry-root").is_file():
            return p
    return here.parents[2]


def _resolve_provider_and_api_key(model_cfg: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    cfg = dict(model_cfg)
    env_key = str(cfg["env_key"])
    key = os.environ.get(env_key, "")
    if not key and cfg["provider"] == "google":
        key = os.environ.get("GOOGLE_API_KEY", "")
    if not key and cfg["provider"] == "deepseek":
        or_key = os.environ.get("OPENROUTER_API_KEY", "")
        if or_key:
            api_model = str(cfg["api_model"])
            if not api_model.startswith("deepseek/"):
                api_model = f"deepseek/{api_model}"
            cfg["provider"] = "openrouter"
            cfg["api_model"] = api_model
            cfg["env_key"] = "OPENROUTER_API_KEY"
            return cfg, or_key
    if not key:
        raise RuntimeError(f"Missing API key environment variable '{env_key}' for model '{cfg['model_id']}'.")
    return cfg, key


def _select_tasks(gen: Any, split: str, count: int, difficulties_csv: Optional[str] = None) -> List[Any]:
    if not difficulties_csv:
        return list(gen.generate_batch(split, count))
    allowed = {d.strip().lower() for d in difficulties_csv.split(",") if d.strip()}
    if not allowed:
        return list(gen.generate_batch(split, count))
    pool = gen.generate_batch(split, max(160, count * 6))
    selected = [t for t in pool if str(t.difficulty).lower() in allowed]
    return list(selected[:count])


def _parse_requested_splits(split_arg: str) -> List[str]:
    raw = str(split_arg or "public_eval").strip()
    if raw.lower() == "both":
        return ["public_eval", "ood_isomorphic"]
    parts = [s.strip() for s in raw.split(",") if s.strip()]
    return parts if parts else ["public_eval"]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Stdlib Frontier API & Subscription CLI eval harness for SchemaShift-Bench v1.0.0")
    parser.add_argument("--model", required=True, help="Model ID (e.g. claude-fable-5-2, claude-sonnet-5-5, gpt-6.2-astra)")
    parser.add_argument("--backend", choices=["api", "cli", "auto"], default="api")
    parser.add_argument(
        "--split",
        default="public_eval",
        help="Split: public_eval | ood_isomorphic | both | public_eval,ood_isomorphic | val | private_holdout",
    )
    parser.add_argument("--count", type=int, default=160)
    parser.add_argument("--difficulties", default=None, help="Optional comma-separated filter (e.g. hard,adversarial)")
    parser.add_argument("--workers", type=int, default=1, help="Parallel episode worker threads (safe for --backend cli/mock)")
    parser.add_argument("--max-usd", type=float, default=50.0)
    parser.add_argument("--enforce-max-usd-on-cli", action="store_true")
    parser.add_argument("--tool-credit-usd", type=float, default=DEFAULT_TOOL_CREDIT_USD)
    parser.add_argument("--checkpoint", required=True, help="Path to episode JSONL checkpoint")
    parser.add_argument("--output", required=True, help="Path to write aggregated JSON")
    parser.add_argument("--traces-gz", default=None, help="Optional `.jsonl.gz` path on Tier 1 Drive Mirror")
    parser.add_argument("--input-price", type=float, default=None)
    parser.add_argument("--output-price", type=float, default=None)
    parser.add_argument("--claude-config-dirs", default=None)
    parser.add_argument("--codex-home-dirs", default=None)
    parser.add_argument("--cli-timeout", type=int, default=420)
    parser.add_argument("--cli-effort", default=DEFAULT_REASONING_EFFORT)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--mock-policy", choices=["oracle", "naive", "noop"], default="oracle")
    parser.add_argument("--mock-cost-per-episode", type=float, default=None)
    args = parser.parse_args(argv)

    model_cfg = resolve_model_config(args.model, args.input_price, args.output_price)
    repo_root = _resolve_repo_root()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "schemashift-bench", "env")
    gen_mod = load_product_module(repo_root, "schemashift-bench", "generator")
    metrics_mod = load_product_module(repo_root, "schemashift-bench", "metrics")
    env = env_mod.SchemaShiftEnv()
    gen = gen_mod.SchemaShiftGenerator()

    ckpt_path = Path(args.checkpoint)
    out_path = Path(args.output)
    requested_splits = _parse_requested_splits(args.split)
    if "private_holdout" in requested_splits and len(requested_splits) > 1:
        raise ValueError("private_holdout must be evaluated in an isolated single-split invocation.")

    use_cli = False
    cli_pool: Optional[CliAccountPool] = None
    api_key = ""
    if not args.mock:
        if args.backend == "cli":
            use_cli = True
        elif args.backend == "auto":
            env_key = str(model_cfg["env_key"])
            if not os.environ.get(env_key, "") and model_cfg["provider"] in ("anthropic", "openai"):
                use_cli = True

        if use_cli:
            explicit_dirs = args.claude_config_dirs if model_cfg["provider"] == "anthropic" else args.codex_home_dirs
            profiles = discover_cli_profiles(model_cfg["provider"], explicit_dirs)
            cli_pool = CliAccountPool(
                provider=model_cfg["provider"],
                profiles=profiles,
                timeout_s=args.cli_timeout,
                effort=args.cli_effort,
            )
            cli_pool.distribute_across_profiles = int(args.workers) > 1
        else:
            model_cfg, api_key = _resolve_provider_and_api_key(model_cfg)

    enforce_cap = (not use_cli) or bool(args.enforce_max_usd_on_cli)
    workers_n = 1 if enforce_cap else max(1, int(args.workers))
    worker_envs: List[Any] = []
    worker_local = threading.local()
    worker_env_lock = threading.Lock()

    def _get_thread_env() -> Any:
        inst = getattr(worker_local, "env", None)
        if inst is None:
            inst = env_mod.SchemaShiftEnv()
            worker_local.env = inst
            with worker_env_lock:
                worker_envs.append(inst)
        return inst

    try:
        tasks_by_split: Dict[str, List[Any]] = {
            sp: _select_tasks(gen, sp, args.count, args.difficulties) for sp in requested_splits
        }
        all_tasks: List[Tuple[str, Any]] = [
            (sp, t) for sp in requested_splits for t in tasks_by_split[sp]
        ]
        completed_by_id, spent_usd, _ = load_checkpoint_state(ckpt_path, expected_model_id=str(model_cfg["model_id"]))
        budget_cap_reached = False
        state_lock = threading.Lock()

        def _execute_one(ep_idx: int, sp_name: str, task: Any) -> Optional[Dict[str, Any]]:
            nonlocal spent_usd, budget_cap_reached
            local_env = env if workers_n == 1 else _get_thread_env()
            remaining = max(0.0, float(args.max_usd) - spent_usd) if enforce_cap else None
            if args.mock:
                rec = _run_mock_episode(
                    env=local_env,
                    task=task,
                    to_openai_tools_fn=to_openai_tools,
                    model_cfg=model_cfg,
                    mock_policy=args.mock_policy,
                    mock_cost_per_episode=args.mock_cost_per_episode,
                    tool_credit_usd=args.tool_credit_usd,
                )
            elif use_cli:
                assert cli_pool is not None
                rec = _run_live_cli_episode(
                    env=local_env,
                    task=task,
                    to_openai_tools_fn=to_openai_tools,
                    model_cfg=model_cfg,
                    cli_pool=cli_pool,
                    remaining_usd=remaining,
                    tool_credit_usd=args.tool_credit_usd,
                )
                print(
                    f"[eval-cli] [{ep_idx}/{len(all_tasks)}] {task.task_id} ({sp_name}/{task.difficulty}) -> "
                    f"succ={rec['breakdown']['task_success']:.0f} "
                    f"pol={rec['breakdown']['policy_compliance']:.2f} "
                    f"eff={rec['breakdown']['efficiency_score']:.2f} "
                    f"rew={rec['breakdown']['total_reward']:.3f} "
                    f"mode={rec['failure_mode']} "
                    f"steps={rec['budget']['steps_used']} cost={rec['budget']['cost_used']:.2f} "
                    f"out_toks={rec['output_tokens']}",
                    flush=True,
                )
            else:
                assert remaining is not None
                rec = _run_live_api_episode(
                    env=local_env,
                    task=task,
                    to_openai_tools_fn=to_openai_tools,
                    model_cfg=model_cfg,
                    api_key=api_key,
                    remaining_usd=remaining,
                    tool_credit_usd=args.tool_credit_usd,
                )
            rec["split"] = sp_name
            append_checkpoint_jsonl(ckpt_path, rec)
            with state_lock:
                spent_usd = round(spent_usd + float(rec["inference_usd"]), 8)
                if not rec.get("aborted_budget_cap"):
                    completed_by_id[task.task_id] = rec
            return rec

        if workers_n <= 1:
            for ep_idx, (sp_name, task) in enumerate(all_tasks, start=1):
                if task.task_id in completed_by_id:
                    continue
                if enforce_cap:
                    if args.max_usd <= 0.0 or spent_usd >= args.max_usd - 1e-9:
                        budget_cap_reached = True
                        break
                    if args.mock and args.mock_cost_per_episode is not None:
                        if spent_usd + float(args.mock_cost_per_episode) > args.max_usd + 1e-9:
                            budget_cap_reached = True
                            break
                    elif completed_by_id:
                        completed_spend = sum(float(r.get("inference_usd", 0.0)) for r in completed_by_id.values())
                        avg_ep_usd = completed_spend / len(completed_by_id)
                        if spent_usd + avg_ep_usd > args.max_usd + 1e-9:
                            budget_cap_reached = True
                            break
                rec = _execute_one(ep_idx, sp_name, task)
                if rec is not None and enforce_cap and (rec.get("aborted_budget_cap") or spent_usd >= args.max_usd - 1e-9):
                    if len(completed_by_id) < len(all_tasks):
                        budget_cap_reached = True
                        break
        else:
            pending_items = [
                (ep_idx, sp_name, task)
                for ep_idx, (sp_name, task) in enumerate(all_tasks, start=1)
                if task.task_id not in completed_by_id
            ]
            with ThreadPoolExecutor(max_workers=workers_n) as pool:
                futures = [pool.submit(_execute_one, ep_idx, sp_name, task) for ep_idx, sp_name, task in pending_items]
                for fut in as_completed(futures):
                    _ = fut.result()

        ordered_all_records = [
            completed_by_id[t.task_id] for _, t in all_tasks if t.task_id in completed_by_id
        ]
        if args.traces_gz and "private_holdout" not in requested_splits:
            write_compressed_traces_gz(ordered_all_records, Path(args.traces_gz))

        split_summaries: List[Dict[str, Any]] = []
        ordered_by_split: Dict[str, List[Dict[str, Any]]] = {}
        for sp_name in requested_splits:
            sp_records = [completed_by_id[t.task_id] for t in tasks_by_split[sp_name] if t.task_id in completed_by_id]
            ordered_by_split[sp_name] = sp_records
            sp_sum = aggregate_frontier_runs(
                model_cfg=model_cfg,
                split=sp_name,
                records=sp_records,
                bootstrap_ci_fn=metrics_mod.bootstrap_ci,
                budget_cap_reached=budget_cap_reached,
                max_usd=args.max_usd,
                tool_credit_usd=args.tool_credit_usd,
                mock_mode=args.mock,
                cli_mode=use_cli,
                cli_failover_events=cli_pool.failover_events if cli_pool is not None else 0,
                reasoning_effort=args.cli_effort or DEFAULT_REASONING_EFFORT,
                total_spent_inference_usd=spent_usd,
            )
            if len(requested_splits) > 1 and sp_name != "public_eval" and sp_sum["entries"]:
                sp_sum["entries"][0]["label"] = f"{sp_sum['entries'][0]['label']} ({sp_name})"
            split_summaries.append(sp_sum)

        if len(split_summaries) == 1:
            summary = split_summaries[0]
        else:
            entries = [s["entries"][0] for s in split_summaries if s.get("entries")]
            by_sp_entry = {e["split"]: e for e in entries}
            paired_gap_report: Optional[Dict[str, Any]] = None
            paired_tests: Optional[Dict[str, Any]] = None
            if (
                "public_eval" in ordered_by_split
                and "ood_isomorphic" in ordered_by_split
                and len(ordered_by_split["public_eval"]) == len(ordered_by_split["ood_isomorphic"])
                and len(ordered_by_split["public_eval"]) > 0
            ):
                pub_recs = ordered_by_split["public_eval"]
                ood_recs = ordered_by_split["ood_isomorphic"]
                pub_succ = [float(r["breakdown"]["task_success"]) for r in pub_recs]
                ood_succ = [float(r["breakdown"]["task_success"]) for r in ood_recs]
                pub_rew = [float(r["breakdown"]["total_reward"]) for r in pub_recs]
                ood_rew = [float(r["breakdown"]["total_reward"]) for r in ood_recs]
                paired_gap_report = metrics_mod.paired_contamination_gap(
                    pub_succ, ood_succ, n_resamples=10_000, seed=2026
                )
                paired_tests = {
                    "mcnemar_task_success": metrics_mod.mcnemar_test(pub_succ, ood_succ),
                    "wilcoxon_total_reward": metrics_mod.wilcoxon_signed_rank(pub_rew, ood_rew),
                }
                pub_e = by_sp_entry["public_eval"]
                ood_e = by_sp_entry["ood_isomorphic"]
                pub_e["ood_task_success_rate"] = paired_gap_report["ood_mean"]
                pub_e["contam_gap_pp"] = paired_gap_report["contam_gap_pp"]
                pub_e["contam_gap_ci95_pp"] = paired_gap_report["ci95_pp"]
                pub_e["contam_p_value"] = paired_gap_report["p_value"]
                pub_e["contam_status"] = paired_gap_report["contam_status"]
                pub_e["grr"] = paired_gap_report["grr"]
                pub_e["ood_gap"] = round(float(ood_e["total_reward"]) - float(pub_e["total_reward"]), 4)
                ood_e["ood_gap"] = pub_e["ood_gap"]
                ood_e["grr"] = paired_gap_report["grr"]
                ood_e["contam_gap_pp"] = paired_gap_report["contam_gap_pp"]
                ood_e["contam_status"] = paired_gap_report["contam_status"]

            base_s = dict(split_summaries[0])
            base_s["split"] = ",".join(requested_splits)
            base_s["paired_contamination_gap"] = paired_gap_report
            base_s["paired_tests"] = paired_tests
            base_s["entries"] = entries
            summary = base_s

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(
            f"[eval-api-frontier] model={args.model} backend={'mock' if args.mock else ('cli' if use_cli else 'api')} "
            f"split={args.split} episodes={len(ordered_all_records)}/{len(all_tasks)} "
            f"success={summary['entries'][0]['task_success_rate']:.2%} reward={summary['entries'][0]['total_reward']:.4f}",
            flush=True,
        )
        return 0
    finally:
        env.close()
        for w_env in worker_envs:
            try:
                w_env.close()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
