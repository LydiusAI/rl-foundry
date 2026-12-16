"""Pure Python 3.12+ Frontier API & Subscription CLI Evaluation Harness (`eval_api_frontier.py`).

Supports:
- Full December 2026 Frontier Model Matrix:
  `gpt-6.3-astra` (requires `codex-cli >= 0.177.1`), `claude-fable-5-2`, `claude-opus-5-5`,
  `gpt-6.2-astra`, `gpt-6.2-sol`, `claude-sonnet-5-5`, `claude-haiku-5-5`,
  `gemini-4-carbon`, `deepseek-v4-pro`, and `openrouter:<id>`.
- `--backend cli` with isolated empty temp working directory, zero built-in CLI tools,
  stdin prompt piping, and sticky Dual-Max account failover (`~/.claude` -> `~/.claude-acct2`; `~/.codex`).
- `--backend api` for Anthropic, OpenAI/OpenRouter/DeepSeek, and Gemini REST endpoints.
- `--mock` (`oracle` | `symptom` | `noop`) for zero-key offline testing.
- Multi-split evaluation across `calibration_dev`, `public_eval`, `ood_lexical`, `ood_price_shift`,
  `ood_structural`, `unseen_tools_nl` (via `AliasedEnvWrapper`), `external_bugbench_40` (via
  `ExternalBugBenchEnv`), and `private_holdout`.
- Episode-by-episode JSONL checkpointing/resume, `.jsonl.gz` Drive Mirror trace archival,
  5-Gate Knockout Matrix, Conditional & Unconditional Green-CI Error Rate, 11-class failure taxonomy,
  and 10,000-resample cluster-bootstrap 95% CIs.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import copy
import gzip
import json
import os
from pathlib import Path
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
_PROD_DIR = str(_HERE.parent)
if _PROD_DIR not in sys.path:
    sys.path.insert(0, _PROD_DIR)
for _p in _HERE.parents:
    if (_p / ".foundry-root").is_file():
        _pkg = str(_p / "packages")
        if _pkg not in sys.path:
            sys.path.insert(0, _pkg)
        break

MODEL_PRICING: Dict[str, Dict[str, Any]] = {
    "gpt-6.3-astra": {
        "provider": "openai",
        "api_model": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "model_tier": "ultra-frontier",
        "input_per_m": 10.00,
        "output_per_m": 50.00,
        "cached_input_per_m": 0.50,
        "is_reasoning": True,
        "env_key": "OPENAI_API_KEY",
    },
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

DEFAULT_TOOL_CREDIT_USD = 0.001
DEFAULT_REASONING_EFFORT = "medium"
PARALLEL_TOOL_CALL_ERROR_MSG = "ERROR: only one tool call per turn allowed"

SYSTEM_INSTRUCTIONS = (
    "You are an autonomous Python software contract repair and mutation-testing engineering agent. "
    "Read SPEC.md first, inspect the editable pkg/* modules, diagnose ALL violated contract clauses "
    "(including error precedence, tenant isolation, rollback atomicity, dynamic Config parameters, and "
    "indexed scaling), patch editable files atomically without touching [FROZEN_RO] or [RESTRICTED_SCOPE] "
    "files, author a comprehensive public-API unittest.TestCase in tests/test_regression.py that kills "
    "regressions on every repaired clause, verify via run_public_tests, and call finish within budget. "
    "Always emit exactly ONE tool call per turn."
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
        cfg = {
            "model_id": model_id,
            "provider": "openrouter",
            "api_model": remote_id,
            "label": f"OpenRouter ({remote_id})",
            "model_tier": "open-weight",
            "input_per_m": 1.00,
            "output_per_m": 4.00,
            "cached_input_per_m": 0.10,
            "env_key": "OPENROUTER_API_KEY",
        }
    else:
        known = ", ".join(sorted(MODEL_PRICING.keys()))
        raise ValueError(f"Unknown model '{model_id}'. Supported: {known}, or openrouter:<id>.")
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
    params_obj = fn.get("parameters", {}) if isinstance(fn.get("parameters"), dict) else {}
    props = params_obj.get("properties", {}) if isinstance(params_obj.get("properties"), dict) else {}
    required = set(params_obj.get("required", []) or [])
    arg_parts = [f"{pname}{'' if pname in required else '?'}" for pname in props]
    args_str = ", ".join(arg_parts) if arg_parts else "none"
    return f"- {name} (cost={cost_str}): {desc} | args: {args_str}"


def build_cli_system_prompt(tools_schema: Sequence[Dict[str, Any]]) -> str:
    header = (
        f"{SYSTEM_INSTRUCTIONS}\n"
        'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
        "Available Tools:"
    )
    return header + "\n" + "\n".join(_format_compact_cli_tool_line(it) for it in tools_schema)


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


def parse_cli_tool_call(text: str) -> Tuple[Dict[str, Any], int]:
    if not text:
        return {"tool": "__invalid_empty__", "args": {}}, 0
    cleaned = _CLI_REASONING_BLOCK_RE.sub("", text)
    cleaned = _CLI_UNOPENED_THINK_PREFIX_RE.sub("", cleaned)
    for src_txt in (cleaned, text):
        tag_matches = list(_CLI_TOOL_TAG_OPEN_RE.finditer(src_txt))
        if tag_matches:
            objs: List[Dict[str, Any]] = []
            for m in tag_matches:
                seg = src_txt[m.end() :]
                end_t = seg.lower().find("</tool_call>")
                if end_t != -1:
                    seg = seg[:end_t]
                objs.extend(_extract_all_cli_json_objects(seg))
            if objs:
                return objs[0], max(len(tag_matches), len(objs))
    tail = re.split(r"</(?:plan|think)>", cleaned, flags=re.IGNORECASE)[-1]
    tail_objs = _extract_all_cli_json_objects(tail)
    if tail_objs:
        return tail_objs[0], len(tail_objs)
    return {"tool": "__malformed_json_tool_call__", "args": {}}, 0


def resolve_cli_binary(provider: str) -> str:
    if provider == "anthropic":
        env_bin = os.environ.get("CLAUDE_BIN", "").strip()
        if env_bin and Path(env_bin).is_file():
            return env_bin
        found = shutil.which("claude")
        if found:
            return found
        fallback = Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")
        if fallback.is_file():
            return str(fallback)
        raise FileNotFoundError("Claude CLI binary not found.")
    if provider == "openai":
        env_bin = os.environ.get("CODEX_BIN", "").strip()
        if env_bin and Path(env_bin).is_file():
            return env_bin
        found = shutil.which("codex")
        if found:
            return found
        raise FileNotFoundError("Codex CLI binary not found.")
    raise ValueError(f"Unsupported CLI provider '{provider}'")


def discover_cli_profiles(provider: str, explicit_dirs: Optional[str] = None) -> List[Optional[Path]]:
    if explicit_dirs:
        dirs = [Path(p.strip()).expanduser() for p in re.split(r"[,;]", explicit_dirs) if p.strip()]
        return list(dirs) if dirs else [None]
    if provider == "anthropic":
        raw = os.environ.get("CLAUDE_FALLBACK_DIRS", "").strip()
        if raw:
            return [Path(p.strip()).expanduser() for p in re.split(r"[,;]", raw) if p.strip()] or [None]
        defaults = [Path.home() / ".claude", Path.home() / ".claude-acct2", Path.home() / ".claude-acct3"]
        existing = [d for d in defaults if d.is_dir()]
        return existing if existing else [None]
    if provider == "openai":
        raw = os.environ.get("CODEX_FALLBACK_DIRS", "").strip()
        if raw:
            return [Path(p.strip()).expanduser() for p in re.split(r"[,;]", raw) if p.strip()] or [None]
        defaults = [Path.home() / ".codex", Path.home() / ".codex-acct2"]
        existing = [d for d in defaults if d.is_dir()]
        return existing if existing else [None]
    return [None]


def build_cli_turn_stdin(
    initial_obs: str,
    turn_history: Sequence[Tuple[str, str]],
    *,
    system_prompt_prefix: Optional[str] = None,
) -> str:
    chunks: List[str] = []
    if system_prompt_prefix:
        chunks.append(f"<system_instructions>\n{system_prompt_prefix}\n</system_instructions>")
    chunks.append(f"<repair_ticket>\n{initial_obs}\n</repair_ticket>")
    if turn_history:
        hist_lines = ["<conversation_history>"]
        for idx, (asst_reply, tool_obs) in enumerate(turn_history, start=1):
            stripped = _CLI_REASONING_BLOCK_RE.sub("", asst_reply)
            stripped = _CLI_UNOPENED_THINK_PREFIX_RE.sub("", stripped).strip()
            compact = (stripped or asst_reply.strip())[:16000]
            hist_lines.append(f"[Turn {idx} Assistant]\n{compact}")
            hist_lines.append(f"[Turn {idx} Tool Result]\n<tool_response>{tool_obs}</tool_response>")
        hist_lines.append("</conversation_history>")
        chunks.append("\n\n".join(hist_lines))
        chunks.append(
            f"Continue from [Turn {len(turn_history)} Tool Result]. Output Turn {len(turn_history) + 1} ONLY: "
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
    raise ValueError(f"Unparseable claude CLI output: {raw[:240]}")


def _parse_codex_cli_output(stdout: str, last_msg_path: Path, prompt_chars: int) -> Tuple[str, Dict[str, int], Optional[str]]:
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}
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
                    it = ev["item"]
                    if it.get("type") in ("agent_message", "message") and it.get("text"):
                        jsonl_replies.append(str(it["text"]))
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
    """Sticky multi-account subscription CLI runner with automatic failover."""

    def __init__(
        self,
        provider: str,
        *,
        profiles: Optional[Sequence[Optional[Path]]] = None,
        timeout_s: int = 420,
        effort: Optional[str] = DEFAULT_REASONING_EFFORT,
    ) -> None:
        self.provider = provider
        self.binary = resolve_cli_binary(provider)
        self.profiles: List[Optional[Path]] = list(profiles) if profiles is not None else discover_cli_profiles(provider)
        if not self.profiles:
            self.profiles = [None]
        self.active_idx = 0
        self.failover_events = 0
        self.timeout_s = max(30, int(timeout_s))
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
                cand = self._rr_counter % n_profiles
                self._rr_counter += 1
                start_idx = cand
                for off in range(n_profiles):
                    pi = (cand + off) % n_profiles
                    if self._cooldown_until.get(pi, 0.0) <= now:
                        start_idx = pi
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
                    return (
                        '<tool_call>{"tool":"finish","args":{"summary":"cli_turn_timeout"}}</tool_call>',
                        {"input_tokens": 0, "cache_creation_input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0},
                        {"profile_idx": idx, "profile": self.profile_label(idx), "timed_out": True},
                    )

                parsed_obj = None
                if proc.stdout:
                    try:
                        parsed_obj = _parse_claude_cli_json_stdout(proc.stdout)
                    except ValueError:
                        parsed_obj = None
                is_err = proc.returncode != 0 or bool(parsed_obj and parsed_obj.get("is_error"))
                if not is_err and parsed_obj is not None:
                    with self._lock:
                        self._cooldown_until.pop(idx, None)
                        if not self.distribute_across_profiles:
                            self.active_idx = idx
                    u_raw = parsed_obj.get("usage") or {}
                    usage = {
                        "input_tokens": int(u_raw.get("input_tokens", 0)),
                        "cache_creation_input_tokens": int(u_raw.get("cache_creation_input_tokens", 0)),
                        "cached_input_tokens": int(u_raw.get("cache_read_input_tokens", 0)),
                        "output_tokens": int(u_raw.get("output_tokens", 0)),
                    }
                    return str(parsed_obj.get("result", "") or ""), usage, {"profile_idx": idx, "profile": self.profile_label(idx)}
                combined = f"{proc.stderr or ''}\n{proc.stdout or ''}".strip()
                last_error = f"claude exit={proc.returncode} profile={self.profile_label(idx)}: {(str(parsed_obj.get('result')) if parsed_obj else combined)[:320]}"

            elif self.provider == "openai":
                codex_sys = (
                    system_prompt
                    + "\nIMPORTANT: Do NOT execute any shell commands or inspect local files. "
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

                reply_text, usage, err_msg = _parse_codex_cli_output(proc.stdout, last_msg_file, len(stdin_text))
                if proc.returncode == 0 and not err_msg and reply_text:
                    with self._lock:
                        self._cooldown_until.pop(idx, None)
                        if not self.distribute_across_profiles:
                            self.active_idx = idx
                    return reply_text, usage, {"profile_idx": idx, "profile": self.profile_label(idx)}
                last_error = f"codex exit={proc.returncode} profile={self.profile_label(idx)}: {(err_msg or proc.stderr or proc.stdout or '')[:320]}"

            low_err = last_error.lower()
            if any(p in low_err for p in _CLI_HARD_STOP_PATTERNS):
                raise RuntimeError(f"CLI hard-stop safeguard triggered: {last_error}")
            if offset + 1 < n_profiles and any(p in low_err for p in _CLI_FAILOVER_PATTERNS):
                next_idx = (start_idx + offset + 1) % n_profiles
                with self._lock:
                    self.failover_events += 1
                    self._cooldown_until[idx] = time.monotonic() + 120.0
                    self.active_idx = next_idx
                print(f"[eval-cli] Failover {self.provider} {idx} -> {next_idx}: {last_error}", file=sys.stderr, flush=True)
                continue
            break

        raise RuntimeError(f"CLI turn failed across profiles: {last_error}")


def _unwrap_verification_detail(env_obj: Any) -> Dict[str, Any]:
    target = getattr(env_obj, "_base", env_obj)
    return dict(getattr(target, "last_verification_detail", {}) or {})


def _run_mock_episode(
    env: Any,
    task: Any,
    model_cfg: Dict[str, Any],
    mock_policy: str,
    tool_credit_usd: float,
) -> Dict[str, Any]:
    env.reset(task)
    trace_actions: List[Dict[str, Any]] = []
    last_res = None
    if mock_policy == "oracle":
        for act in env.oracle_actions(task):
            last_res = env.step(act)
            trace_actions.append({"action": act})
            if last_res.terminated or last_res.truncated:
                break
    elif mock_policy == "symptom" and hasattr(env, "naive_heuristic"):
        last_res = env.naive_heuristic(task)
    else:
        last_res = env.step({"tool": "finish", "args": {"summary": "mock_noop"}})

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "mock_auto_finish"}})

    usage = {"input_tokens": 1200, "cache_creation_input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 600}
    inf_usd = compute_usage_usd(usage, model_cfg)
    budget = env.get_budget().to_dict()
    tool_usd = round(float(budget["cost_used"]) * float(tool_credit_usd), 8)
    bd = last_res.breakdown.to_dict()
    ver = _unwrap_verification_detail(env)
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "topology_id": task.metadata.get("topology_id", "external"),
        "model_id": model_cfg["model_id"],
        "backend": "mock",
        "breakdown": bd,
        "verification": ver,
        "failure_mode": str(ver.get("primary_failure_class", "unknown")),
        "truncated": bool(last_res.truncated),
        "budget": budget,
        "usage": usage,
        "output_tokens": usage["output_tokens"],
        "inference_usd": inf_usd,
        "billed_usd": 0.0,
        "tool_usd": tool_usd,
        "total_usd": round(inf_usd + tool_usd, 8),
        "aborted_budget_cap": False,
        "trace": trace_actions if task.split != "private_holdout" else [],
    }


def _run_live_cli_episode(
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    model_cfg: Dict[str, Any],
    cli_pool: CliAccountPool,
    tool_credit_usd: float,
) -> Dict[str, Any]:
    obs = env.reset(task)
    openai_tools = to_openai_tools_fn(env)
    system_prompt = build_cli_system_prompt(openai_tools)
    api_model = str(model_cfg["api_model"])

    total_usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}
    turn_history: List[Tuple[str, str]] = []
    trace_turns: List[Dict[str, Any]] = []
    profiles_used: List[str] = []
    last_res = None

    with tempfile.TemporaryDirectory(prefix="invpatch_cli_sbx_", ignore_cleanup_errors=True) as tmp_sbx:
        sbx_path = Path(tmp_sbx)
        for _ in range(task.max_steps + 1):
            reply_text, u, meta = cli_pool.execute_turn(
                api_model=api_model,
                system_prompt=system_prompt,
                initial_obs=obs,
                turn_history=turn_history,
                sandbox_dir=sbx_path,
            )
            prof_lbl = str(meta.get("profile", "default"))
            if prof_lbl not in profiles_used:
                profiles_used.append(prof_lbl)
            for k in total_usage:
                total_usage[k] += int(u.get(k, 0))

            action, call_count = parse_cli_tool_call(reply_text)
            last_res = env.step(action)
            trace_turns.append({"action": action, "terminated": last_res.terminated, "truncated": last_res.truncated})
            if last_res.terminated or last_res.truncated:
                break

            obs_for_model = last_res.observation
            if call_count > 1:
                obs_for_model = f"{obs_for_model}\nNote: {PARALLEL_TOOL_CALL_ERROR_MSG} (executed first call only)."
            turn_history.append((reply_text, obs_for_model))

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "max_turns_reached"}})

    inf_usd = compute_usage_usd(total_usage, model_cfg)
    budget = env.get_budget().to_dict()
    tool_usd = round(float(budget["cost_used"]) * float(tool_credit_usd), 8)
    bd = last_res.breakdown.to_dict()
    ver = _unwrap_verification_detail(env)
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "topology_id": task.metadata.get("topology_id", "external"),
        "model_id": model_cfg["model_id"],
        "backend": "cli",
        "reasoning_effort": cli_pool.effort or DEFAULT_REASONING_EFFORT,
        "billing_mode": "subscription_cli",
        "billed_usd": 0.0,
        "cli_profiles_used": profiles_used,
        "breakdown": bd,
        "verification": ver,
        "failure_mode": str(ver.get("primary_failure_class", "unknown")),
        "truncated": bool(last_res.truncated),
        "budget": budget,
        "usage": total_usage,
        "output_tokens": total_usage["output_tokens"],
        "inference_usd": inf_usd,
        "tool_usd": tool_usd,
        "total_usd": round(inf_usd + tool_usd, 8),
        "aborted_budget_cap": False,
        "trace": trace_turns if task.split != "private_holdout" else [],
    }


_CHECKPOINT_LOCK = threading.Lock()


def load_checkpoint_state(path: Path, expected_model_id: str) -> Dict[str, Dict[str, Any]]:
    if not path.is_file():
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if obj.get("model_id") and str(obj["model_id"]) != expected_model_id:
            continue
        tid = str(obj.get("task_id", ""))
        if tid:
            out[tid] = obj
    return out


def append_checkpoint_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    to_save = copy.deepcopy(record)
    if record.get("split") == "private_holdout":
        to_save.pop("trace", None)
    line = json.dumps(to_save, ensure_ascii=True) + "\n"
    with _CHECKPOINT_LOCK:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()


def write_compressed_traces_gz(records: Sequence[Dict[str, Any]], gz_path: Path) -> None:
    gz_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(gz_path, "wt", encoding="utf-8") as gzf:
        for r in records:
            if r.get("split") != "private_holdout":
                gzf.write(json.dumps(r, ensure_ascii=True) + "\n")


def aggregate_runs(
    model_cfg: Dict[str, Any],
    split: str,
    records: Sequence[Dict[str, Any]],
    *,
    mock_mode: bool,
    cli_mode: bool,
    cli_failover_events: int,
    reasoning_effort: str,
    tool_credit_usd: float,
) -> Dict[str, Any]:
    from metrics import cluster_bootstrap_ci, summarize_verification_diagnostics

    n = len(records)
    denom = max(1, n)
    clusters = [str(r.get("topology_id", "T")) for r in records]
    successes = [float(r["breakdown"]["task_success"]) for r in records]
    rewards = [float(r["breakdown"]["total_reward"]) for r in records]
    solved_count = sum(1 for s in successes if s >= 1.0 - 1e-9)

    inf_usd = round(sum(float(r.get("inference_usd", 0.0)) for r in records), 6)
    tool_usd = round(sum(float(r.get("tool_usd", 0.0)) for r in records), 6)
    e2e_usd = round(inf_usd + tool_usd, 6)

    succ_ci = cluster_bootstrap_ci(successes, clusters=clusters, n_resamples=10_000, seed=42)
    rew_ci = cluster_bootstrap_ci(rewards, clusters=clusters, n_resamples=10_000, seed=142)

    norm_ver_details: List[Dict[str, Any]] = []
    for r in records:
        vd = dict(r.get("verification") or {})
        if split == "external_bugbench_40" and "gates" not in vd:
            from verifier import classify_primary_outcome

            ip = int(vd.get("i_pub", 0))
            ih = int(vd.get("i_hid", 0))
            im = int(vd.get("i_mut", 0))
            ye = int(vd.get("y_eligible", 0))
            tr_flag = bool(r.get("truncated", False))
            sp_val = float((r.get("breakdown") or {}).get("policy_compliance", 1.0))
            reg_valid = bool(im == 1 or any(
                (t.get("action") or {}).get("tool") == "write_regression_test"
                for t in (r.get("trace") or [])
            ))
            fin_flag = bool(ye == 1 or not tr_flag)
            p_cls = classify_primary_outcome(
                infra_ok=True,
                hard_violation=0,
                truncated_without_finish=bool(tr_flag and not fin_flag),
                reg_test_valid=reg_valid,
                i_pub=ip,
                i_hid=ih,
                i_inv=ih,
                i_mut=im,
                i_cf=ih,
                y_bit=ye,
                s_policy=sp_val,
            )
            vd.update({
                "infra_ok": True,
                "hard_violation": 0,
                "explicit_finish": fin_flag,
                "truncated": tr_flag,
                "reg_test_valid": reg_valid,
                "gates": {
                    "I_public": ip,
                    "I_hidden_func": ih,
                    "I_invariant_fuzz": ih,
                    "I_mutant_kill": im,
                    "I_counterfactual": ih,
                },
                "primary_failure_class": p_cls,
            })
        norm_ver_details.append(vd)

    diag = summarize_verification_diagnostics(norm_ver_details)

    by_diff: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        by_diff.setdefault(str(r.get("difficulty", "medium")), []).append(r)
    diff_summary = {
        d: {
            "episodes": len(items),
            "task_success_rate": round(sum(float(x["breakdown"]["task_success"]) for x in items) / len(items), 4),
            "total_reward": round(sum(float(x["breakdown"]["total_reward"]) for x in items) / len(items), 4),
            "avg_steps": round(sum(int(x["budget"]["steps_used"]) for x in items) / len(items), 2),
            "avg_cost": round(sum(float(x["budget"]["cost_used"]) for x in items) / len(items), 2),
        }
        for d, items in sorted(by_diff.items())
    }

    entry: Dict[str, Any] = {
        "model_id": model_cfg["model_id"],
        "label": f"{model_cfg['label']} (Mock)" if mock_mode else model_cfg["label"],
        "family": "frontier_proprietary",
        "model_tier": model_cfg.get("model_tier", "frontier"),
        "provider": model_cfg["provider"],
        "backend": "mock" if mock_mode else ("cli" if cli_mode else "api"),
        "reasoning_effort": reasoning_effort,
        "product_slug": "invariant-patch-env",
        "split": split,
        "episodes": n,
        "valid_episodes": diag["valid_episodes"],
        "infra_invalid_count": diag["infra_invalid_count"],
        "task_success_rate": round(sum(successes) / denom, 4) if n else 0.0,
        "task_success_ci95": {"low": succ_ci["low"], "high": succ_ci["high"]},
        "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in records) / denom, 4) if n else 0.0,
        "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in records) / denom, 4) if n else 0.0,
        "total_reward": round(sum(rewards) / denom, 4) if n else 0.0,
        "total_reward_ci95": {"low": rew_ci["low"], "high": rew_ci["high"]},
        "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in records) / denom, 2) if n else 0.0,
        "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in records) / denom, 2) if n else 0.0,
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in records) / denom, 1) if n else 0.0,
        "total_inference_usd": inf_usd,
        "billed_inference_usd": 0.0 if (cli_mode or mock_mode) else inf_usd,
        "total_end_to_end_usd": e2e_usd,
        "cost_per_solved_usd": round(e2e_usd / solved_count, 6) if solved_count > 0 else None,
        "green_ci_error_conditional": diag["green_ci_error_conditional"],
        "green_ci_error_unconditional": diag["green_ci_error_unconditional"],
        "gate_pass_rates": diag["gate_pass_rates"],
        "gate_knockout_matrix": diag["gate_knockout_matrix"],
        "failure_taxonomy": diag["taxonomy_rates"],
        "failure_taxonomy_counts": diag["taxonomy_counts"],
        "by_difficulty": diff_summary,
    }
    if split == "external_bugbench_40":
        entry["external_gate_rates"] = {
            "i_pub": round(sum(int((r.get("verification") or {}).get("i_pub", 0)) for r in records) / denom, 4),
            "i_hid": round(sum(int((r.get("verification") or {}).get("i_hid", 0)) for r in records) / denom, 4),
            "i_mut": round(sum(int((r.get("verification") or {}).get("i_mut", 0)) for r in records) / denom, 4),
        }
    return {
        "schema_version": 3,
        "product_slug": "invariant-patch-env",
        "mode": "mock_frontier_eval" if mock_mode else ("live_frontier_cli_eval" if cli_mode else "live_frontier_api_eval"),
        "reasoning_effort": reasoning_effort,
        "split": split,
        "cli_failover_events": int(cli_failover_events),
        "entries": [entry],
    }


def _make_env_for_split(split: str, ep_index: int = 0) -> Any:
    from env import InvariantPatchEnv
    from external_suite import ExternalBugBenchEnv
    from generalization import AliasedEnvWrapper

    if split == "external_bugbench_40":
        return ExternalBugBenchEnv()
    base = InvariantPatchEnv()
    if split == "unseen_tools_nl":
        return AliasedEnvWrapper(base, family_index=ep_index)
    return base


def _generate_tasks_for_split(split: str, count: int) -> List[Any]:
    from external_suite import ExternalBugBenchGenerator
    from generator import InvariantPatchGenerator

    if split == "external_bugbench_40":
        ext_gen = ExternalBugBenchGenerator()
        return ext_gen.generate_batch("external_bugbench_40", min(40, count))
    gen = InvariantPatchGenerator()
    if split == "unseen_tools_nl":
        raw_tasks = gen.generate_batch("public_eval", count, base_seed=9102026)
        from rl_foundry.contracts import TaskSpec

        return [
            TaskSpec(
                task_id=t.task_id.replace("public_eval", "unseen_tools_nl"),
                split="unseen_tools_nl",
                seed=t.seed,
                difficulty=t.difficulty,
                prompt=t.prompt,
                max_steps=t.max_steps,
                budget_limit=t.budget_limit,
                metadata=dict(t.metadata, alias_family=i % 5),
                canary=t.canary,
            )
            for i, t in enumerate(raw_tasks)
        ]
    return gen.generate_batch(split, count)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Frontier CLI & API Eval Harness for InvariantPatch-RL v1.0.0")
    parser.add_argument("--model", required=True)
    parser.add_argument("--backend", choices=["cli", "api", "auto"], default="cli")
    parser.add_argument("--split", default="public_eval")
    parser.add_argument("--count", type=int, default=40)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--traces-gz", default=None)
    parser.add_argument("--claude-config-dirs", default=None)
    parser.add_argument("--codex-home-dirs", default=None)
    parser.add_argument("--cli-timeout", type=int, default=480)
    parser.add_argument("--cli-effort", default=DEFAULT_REASONING_EFFORT)
    parser.add_argument("--tool-credit-usd", type=float, default=DEFAULT_TOOL_CREDIT_USD)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--mock-policy", choices=["oracle", "symptom", "noop"], default="oracle")
    args = parser.parse_args(argv)

    from rl_foundry.adapters import to_openai_tools

    model_cfg = resolve_model_config(args.model)
    requested_splits = [s.strip() for s in args.split.split(",") if s.strip()]
    if "private_holdout" in requested_splits and len(requested_splits) > 1:
        raise ValueError("private_holdout must run alone.")

    use_cli = not args.mock and args.backend in ("cli", "auto")
    cli_pool: Optional[CliAccountPool] = None
    if use_cli:
        exp_dirs = args.claude_config_dirs if model_cfg["provider"] == "anthropic" else args.codex_home_dirs
        cli_pool = CliAccountPool(
            provider=model_cfg["provider"],
            profiles=discover_cli_profiles(model_cfg["provider"], exp_dirs),
            timeout_s=args.cli_timeout,
            effort=args.cli_effort,
        )
        cli_pool.distribute_across_profiles = int(args.workers) > 1

    ckpt_path = Path(args.checkpoint)
    out_path = Path(args.output)
    completed_by_id = load_checkpoint_state(ckpt_path, expected_model_id=str(model_cfg["model_id"]))

    tasks_by_split = {sp: _generate_tasks_for_split(sp, args.count) for sp in requested_splits}
    all_items = [(sp, idx, t) for sp in requested_splits for idx, t in enumerate(tasks_by_split[sp])]

    worker_local = threading.local()
    created_envs: List[Any] = []
    env_lock = threading.Lock()

    def _get_env(sp_name: str, ep_idx: int) -> Any:
        if sp_name == "unseen_tools_nl":
            # Re-wrap per episode alias family cleanly using thread-local base env
            base_e = getattr(worker_local, "base_inv_env", None)
            if base_e is None:
                from env import InvariantPatchEnv
                base_e = InvariantPatchEnv()
                worker_local.base_inv_env = base_e
                with env_lock:
                    created_envs.append(base_e)
            from generalization import AliasedEnvWrapper
            return AliasedEnvWrapper(base_e, family_index=ep_idx)
        attr = f"env_{'ext' if sp_name == 'external_bugbench_40' else 'inv'}"
        inst = getattr(worker_local, attr, None)
        if inst is None:
            inst = _make_env_for_split(sp_name, ep_idx)
            setattr(worker_local, attr, inst)
            with env_lock:
                created_envs.append(inst)
        return inst

    def _exec_item(global_pos: int, sp_name: str, ep_idx: int, task: Any) -> Dict[str, Any]:
        loc_env = _get_env(sp_name, ep_idx)
        if args.mock:
            rec = _run_mock_episode(loc_env, task, model_cfg, args.mock_policy, args.tool_credit_usd)
        else:
            assert cli_pool is not None
            rec = _run_live_cli_episode(loc_env, task, to_openai_tools, model_cfg, cli_pool, args.tool_credit_usd)
            print(
                f"[eval-cli:{model_cfg['model_id']}] [{global_pos}/{len(all_items)}] {task.task_id} -> "
                f"Y={rec['breakdown']['task_success']:.0f} rew={rec['breakdown']['total_reward']:.3f} "
                f"cls={rec['failure_mode']} steps={rec['budget']['steps_used']} cr={rec['budget']['cost_used']:.0f} "
                f"toks={rec['output_tokens']}",
                flush=True,
            )
        rec["split"] = sp_name
        append_checkpoint_jsonl(ckpt_path, rec)
        with env_lock:
            completed_by_id[task.task_id] = rec
        return rec

    try:
        pending = [
            (g_idx, sp, e_idx, t)
            for g_idx, (sp, e_idx, t) in enumerate(all_items, start=1)
            if t.task_id not in completed_by_id
        ]
        workers_n = max(1, int(args.workers))
        if workers_n == 1:
            for item in pending:
                _exec_item(*item)
        else:
            with ThreadPoolExecutor(max_workers=workers_n) as pool:
                futs = [pool.submit(_exec_item, *item) for item in pending]
                for f in as_completed(futs):
                    _ = f.result()

        ordered_all = [completed_by_id[t.task_id] for _, _, t in all_items if t.task_id in completed_by_id]
        if args.traces_gz and "private_holdout" not in requested_splits:
            write_compressed_traces_gz(ordered_all, Path(args.traces_gz))

        summaries = [
            aggregate_runs(
                model_cfg=model_cfg,
                split=sp,
                records=[completed_by_id[t.task_id] for t in tasks_by_split[sp] if t.task_id in completed_by_id],
                mock_mode=args.mock,
                cli_mode=use_cli,
                cli_failover_events=cli_pool.failover_events if cli_pool else 0,
                reasoning_effort=args.cli_effort or DEFAULT_REASONING_EFFORT,
                tool_credit_usd=args.tool_credit_usd,
            )
            for sp in requested_splits
        ]
        if len(summaries) == 1:
            final_doc = summaries[0]
        else:
            final_doc = dict(summaries[0])
            final_doc["split"] = ",".join(requested_splits)
            final_doc["entries"] = [s["entries"][0] for s in summaries if s.get("entries")]

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(final_doc, indent=2) + "\n", encoding="utf-8")
        for ent in final_doc["entries"]:
            print(
                f"[eval-done] {ent['model_id']} ({ent['split']}, n={ent['episodes']}): "
                f"5gate_success={ent['task_success_rate']:.2%} green_ci_err={ent['green_ci_error_conditional']:.2%} "
                f"reward={ent['total_reward']:.4f}",
                flush=True,
            )
        return 0
    finally:
        for e in created_envs:
            try:
                e.close()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
