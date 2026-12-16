"""Pure Python 3.12 stdlib Frontier & Near-Frontier API evaluation harness for BudgetOps-RL v1.0.0.

Zero external dependencies (uses only `urllib.request`, `json`, `argparse`, `pathlib`).
Features:
- Unified December 2026 model battery & pricing table (Anthropic, OpenAI, Google, DeepSeek, OpenRouter):
  `claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`,
  `gpt-6.2-astra`, `gpt-6.2-sol`, `gemini-4-carbon`, `deepseek-v4-pro`, and `openrouter:<model_id>`.
- Anthropic prompt caching (`anthropic-beta: prompt-caching-2024-07-31` + `cache_control: ephemeral`).
- OpenAI native function calling + cached input token accounting (`prompt_tokens_details.cached_tokens`).
- Exponential backoff retry on HTTP 429 / 5xx and transient network errors.
- Episode-by-episode JSONL checkpointing with crash-safe resume.
- Hard API budget guard (`--max-usd`) that halts cleanly before overspending.
- Offline `--mock` mode (`oracle` | `naive` | `noop`) for deterministic local pipeline testing with zero API keys.
- Leaderboard-compatible JSON output (`cost_per_solved_usd`, `avg_output_tokens`, `by_difficulty`).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Ensure local packages/ is importable when executed directly as a script
_HERE = Path(__file__).resolve()
for _p in _HERE.parents:
    if (_p / ".foundry-root").is_file():
        _pkg = str(_p / "packages")
        if _pkg not in sys.path:
            sys.path.insert(0, _pkg)
        break

# Unified December 2026 Pricing Table (USD per 1,000,000 tokens)
MODEL_PRICING: Dict[str, Dict[str, Any]] = {
    # Anthropic (prompt caching enabled)
    "claude-fable-5-2": {
        "provider": "anthropic",
        "api_model": "claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "input_per_m": 8.00,
        "output_per_m": 40.00,
        "cached_input_per_m": 0.80,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "claude-opus-5-5": {
        "provider": "anthropic",
        "api_model": "claude-opus-5-5",
        "label": "Claude Opus 5.5",
        "input_per_m": 4.00,
        "output_per_m": 20.00,
        "cached_input_per_m": 0.20,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "claude-sonnet-5-5": {
        "provider": "anthropic",
        "api_model": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5",
        "input_per_m": 2.00,
        "output_per_m": 10.00,
        "cached_input_per_m": 0.20,
        "env_key": "ANTHROPIC_API_KEY",
    },
    "claude-haiku-5-5": {
        "provider": "anthropic",
        "api_model": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5",
        "input_per_m": 0.10,
        "output_per_m": 0.50,
        "cached_input_per_m": 0.01,
        "env_key": "ANTHROPIC_API_KEY",
    },
    # OpenAI (native function calling + automatic cached token tracking)
    "gpt-6.2-astra": {
        "provider": "openai",
        "api_model": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra",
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
        "input_per_m": 2.00,
        "output_per_m": 10.00,
        "cached_input_per_m": 0.20,
        "is_reasoning": True,
        "env_key": "OPENAI_API_KEY",
    },
    # Google
    "gemini-4-carbon": {
        "provider": "google",
        "api_model": "gemini-4-carbon",
        "label": "Gemini 4 Carbon",
        "input_per_m": 4.00,
        "output_per_m": 20.00,
        "cached_input_per_m": 0.40,
        "env_key": "GEMINI_API_KEY",
    },
    # DeepSeek
    "deepseek-v4-pro": {
        "provider": "deepseek",
        "api_model": "deepseek-v4-pro",
        "label": "DeepSeek-V4-Pro",
        "input_per_m": 0.66,
        "output_per_m": 1.98,
        "cached_input_per_m": 0.07,
        "env_key": "DEEPSEEK_API_KEY",
    },
}

DEFAULT_TOOL_CREDIT_USD = 0.10
DEFAULT_REASONING_EFFORT = "high"
SYSTEM_INSTRUCTIONS = (
    "You are an autonomous SRE & FinOps incident response agent. "
    "Consult the active runbook first, trace upstream dependencies using cheap telemetry before expensive logs, "
    "obey approval rules and Change Freezes (escalate when frozen instead of mutating), apply exact remediation "
    "parameters, verify health post-fix, and minimize tool credits and steps. "
    "Always call exactly ONE tool per turn."
)


def resolve_model_config(
    model_id: str,
    input_price_override: Optional[float] = None,
    output_price_override: Optional[float] = None,
) -> Dict[str, Any]:
    """Resolve model metadata and pricing for built-in 2026 models or `openrouter:<id>`."""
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
    """Calculate exact USD inference spend accounting for uncached, cache-write (1.25x), cached, and output tokens."""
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


def _http_post_json(
    url: str,
    headers: Dict[str, str],
    payload: Dict[str, Any],
    *,
    timeout: int = 120,
    max_retries: int = 5,
    base_backoff: float = 1.5,
) -> Dict[str, Any]:
    """Perform HTTP POST JSON request with exponential backoff on HTTP 429 / 5xx."""
    body = json.dumps(payload).encode("utf-8")
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            status = exc.code
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="ignore")[:300]
            except Exception:
                pass
            if status in (429, 500, 502, 503, 504, 529) and attempt < max_retries:
                sleep_s = base_backoff * (2 ** attempt) + random.uniform(0.0, 0.75)
                time.sleep(sleep_s)
                last_exc = exc
                continue
            raise RuntimeError(f"HTTP {status} from {url}: {err_body}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < max_retries:
                sleep_s = base_backoff * (2 ** attempt) + random.uniform(0.0, 0.5)
                time.sleep(sleep_s)
                last_exc = exc
                continue
            raise RuntimeError(f"Network error calling {url}: {exc}") from exc
    raise RuntimeError(f"Exhausted retries calling {url}: {last_exc}")


# ---------------------------------------------------------------------------
# Provider-Specific Tool-Calling Adapters (Pure stdlib HTTP)
# ---------------------------------------------------------------------------

PARALLEL_TOOL_CALL_ERROR_MSG = "ERROR: only one tool call per turn allowed"


def _openai_style_turn(
    endpoint: str,
    api_key: str,
    api_model: str,
    messages: List[Dict[str, Any]],
    openai_tools: List[Dict[str, Any]],
    extra_headers: Optional[Dict[str, str]] = None,
    *,
    provider: str = "openai",
    is_reasoning: bool = False,
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, int]]:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    if extra_headers:
        headers.update(extra_headers)

    payload: Dict[str, Any] = {
        "model": api_model,
        "messages": messages,
        "tools": openai_tools,
        "tool_choice": "required",
        "parallel_tool_calls": False,
    }
    if provider == "openai":
        payload["max_completion_tokens"] = 2048
    else:
        payload["max_tokens"] = 2048
    if not is_reasoning:
        payload["temperature"] = 0.0

    data = _http_post_json(endpoint, headers, payload)
    choice = data["choices"][0]
    msg = choice["message"]
    usage_raw = data.get("usage", {}) or {}
    prompt_total = int(usage_raw.get("prompt_tokens", 0))
    cached = int((usage_raw.get("prompt_tokens_details") or {}).get("cached_tokens", 0))
    if cached == 0:
        cached = int(usage_raw.get("prompt_cache_hit_tokens", 0))
    usage = {
        "input_tokens": max(0, prompt_total - cached),
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": cached,
        "output_tokens": int(usage_raw.get("completion_tokens", 0)),
    }

    tool_calls = msg.get("tool_calls") or []
    if tool_calls:
        tc = tool_calls[0]
        fn = tc.get("function", {})
        name = str(fn.get("name", "finish"))
        raw_args = fn.get("arguments", "{}")
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
        except json.JSONDecodeError:
            args = {}
        action = {"tool": name, "args": args if isinstance(args, dict) else {}}
        extra_call_ids = [
            str(extra_tc.get("id") or f"call_{idx}")
            for idx, extra_tc in enumerate(tool_calls[1:], start=1)
        ]
        call_meta = {
            "call_id": tc.get("id", "call_0"),
            "extra_call_ids": extra_call_ids,
            "assistant_msg": msg,
        }
        return action, call_meta, usage

    return (
        {"tool": "finish", "args": {"summary": str(msg.get("content") or "no_tool_call")}},
        {"call_id": None, "extra_call_ids": [], "assistant_msg": msg},
        usage,
    )


def _anthropic_tools_from_openai(openai_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    converted: List[Dict[str, Any]] = []
    for item in openai_tools:
        fn = item["function"]
        converted.append(
            {
                "name": fn["name"],
                "description": fn["description"],
                "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
            }
        )
    if converted:
        converted[-1]["cache_control"] = {"type": "ephemeral"}
    return converted


def _with_anthropic_user_cache_breakpoint(messages: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return a non-mutated copy of `messages` with an ephemeral cache_control breakpoint on the last user turn."""
    out: List[Dict[str, Any]] = []
    last_user_idx = -1
    for idx, msg in enumerate(messages):
        if msg.get("role") == "user":
            last_user_idx = idx
        out.append(dict(msg))

    if last_user_idx == -1:
        return out

    target = dict(out[last_user_idx])
    content = target.get("content")
    if isinstance(content, str):
        target["content"] = [
            {
                "type": "text",
                "text": content,
                "cache_control": {"type": "ephemeral"},
            }
        ]
    elif isinstance(content, list) and content:
        blocks = [dict(b) if isinstance(b, dict) else b for b in content]
        if isinstance(blocks[-1], dict):
            blocks[-1]["cache_control"] = {"type": "ephemeral"}
        target["content"] = blocks
    out[last_user_idx] = target
    return out


def _anthropic_turn(
    api_key: str,
    api_model: str,
    messages: List[Dict[str, Any]],
    openai_tools: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, int]]:
    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "anthropic-beta": "prompt-caching-2024-07-31",
    }
    payload = {
        "model": api_model,
        "max_tokens": 2048,
        "temperature": 0.0,
        "system": [
            {
                "type": "text",
                "text": SYSTEM_INSTRUCTIONS,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        "tools": _anthropic_tools_from_openai(openai_tools),
        "tool_choice": {"type": "any", "disable_parallel_tool_use": True},
        "messages": _with_anthropic_user_cache_breakpoint(messages),
    }
    data = _http_post_json("https://api.anthropic.com/v1/messages", headers, payload)
    usage_raw = data.get("usage", {}) or {}
    usage = {
        "input_tokens": int(usage_raw.get("input_tokens", 0)),
        "cache_creation_input_tokens": int(usage_raw.get("cache_creation_input_tokens", 0)),
        "cached_input_tokens": int(usage_raw.get("cache_read_input_tokens", 0)),
        "output_tokens": int(usage_raw.get("output_tokens", 0)),
    }
    content_blocks = data.get("content", []) or []
    tool_use_blocks = [blk for blk in content_blocks if blk.get("type") == "tool_use"]
    if tool_use_blocks:
        first_blk = tool_use_blocks[0]
        action = {
            "tool": str(first_blk.get("name", "finish")),
            "args": first_blk.get("input", {}) if isinstance(first_blk.get("input"), dict) else {},
        }
        extra_ids = [
            str(blk.get("id") or f"toolu_{idx}")
            for idx, blk in enumerate(tool_use_blocks[1:], start=1)
        ]
        return (
            action,
            {
                "tool_use_id": first_blk.get("id", "toolu_0"),
                "extra_tool_use_ids": extra_ids,
                "content_blocks": content_blocks,
            },
            usage,
        )

    return (
        {"tool": "finish", "args": {"summary": "no_tool_use"}},
        {"tool_use_id": None, "extra_tool_use_ids": [], "content_blocks": content_blocks},
        usage,
    )


def _gemini_tools_from_openai(openai_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    decls = []
    for item in openai_tools:
        fn = item["function"]
        decl: Dict[str, Any] = {
            "name": fn["name"],
            "description": fn["description"],
        }
        params = fn.get("parameters")
        # Gemini v1beta rejects OBJECT schemas with empty `properties: {}` (e.g. `read_runbook`)
        if isinstance(params, dict) and params.get("properties"):
            decl["parameters"] = params
        decls.append(decl)
    return [{"functionDeclarations": decls}]


def _gemini_turn(
    api_key: str,
    api_model: str,
    contents: List[Dict[str, Any]],
    openai_tools: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, int]]:
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{api_model}:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTIONS}]},
        "contents": contents,
        "tools": _gemini_tools_from_openai(openai_tools),
        "toolConfig": {"functionCallingConfig": {"mode": "ANY"}},
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 2048},
    }
    data = _http_post_json(endpoint, headers, payload)
    usage_raw = data.get("usageMetadata", {}) or {}
    prompt_total = int(usage_raw.get("promptTokenCount", 0))
    cached = int(usage_raw.get("cachedContentTokenCount", 0))
    # Gemini bills `thoughtsTokenCount` at output token rate; include it in `output_tokens`
    output_total = int(usage_raw.get("candidatesTokenCount", 0)) + int(usage_raw.get("thoughtsTokenCount", 0))
    usage = {
        "input_tokens": max(0, prompt_total - cached),
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": cached,
        "output_tokens": output_total,
    }
    cand = (data.get("candidates") or [{}])[0]
    model_content = cand.get("content", {}) or {}
    fc_parts = [part["functionCall"] for part in (model_content.get("parts", []) or []) if "functionCall" in part]
    if fc_parts:
        fc = fc_parts[0]
        action = {
            "tool": str(fc.get("name", "finish")),
            "args": fc.get("args", {}) if isinstance(fc.get("args"), dict) else {},
        }
        extra_fc_names = [str(extra_fc.get("name", "unknown")) for extra_fc in fc_parts[1:]]
        return action, {"model_content": model_content, "extra_function_calls": extra_fc_names}, usage

    return (
        {"tool": "finish", "args": {"summary": "no_function_call"}},
        {"model_content": model_content, "extra_function_calls": []},
        usage,
    )


# ---------------------------------------------------------------------------
# Episode Runners (Live API & Offline Mock)
# ---------------------------------------------------------------------------

def _run_mock_episode(
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    model_cfg: Dict[str, Any],
    mock_policy: str = "oracle",
    mock_cost_per_episode: Optional[float] = None,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
) -> Dict[str, Any]:
    """Deterministic offline episode execution for testing checkpoint, resume, and `--max-usd`."""
    obs = env.reset(task)
    tools_schema = to_openai_tools_fn(env)
    sys_tokens_est = max(200, len(json.dumps(tools_schema)) // 4)
    input_tokens = sys_tokens_est + max(40, len(obs) // 4)
    cached_tokens = 0
    output_tokens = 0

    last_res = None
    if mock_policy == "oracle":
        for idx, act in enumerate(env.oracle_actions(task)):
            if idx > 0:
                cached_tokens += sys_tokens_est
            out_t = max(24, len(json.dumps(act)) // 2 + 18)
            output_tokens += out_t
            last_res = env.step(act)
            input_tokens += max(20, len(last_res.observation) // 4)
            if last_res.terminated or last_res.truncated:
                break
    elif mock_policy == "naive":
        last_res = env.naive_heuristic(task)
        output_tokens = 240
        input_tokens += 600
        if last_res is None:
            last_res = env.step({"tool": "finish", "args": {"summary": "mock_naive_fallback"}})
    else:
        output_tokens = 32
        last_res = env.step({"tool": "finish", "args": {"summary": "mock_noop"}})

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "mock_implicit_finish"}})

    usage = {
        "input_tokens": input_tokens,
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
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "model_id": model_cfg["model_id"],
        "breakdown": last_res.breakdown.to_dict(),
        "budget": budget,
        "usage": usage,
        "output_tokens": output_tokens,
        "inference_usd": inference_usd,
        "tool_usd": tool_usd,
        "total_usd": round(inference_usd + tool_usd, 8),
        "aborted_budget_cap": False,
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
    """Run one live multi-turn API episode with dynamic tool schema and mid-episode budget cap."""
    obs = env.reset(task)
    # Dynamically extract tool schema AFTER env.reset(task) so OOD price shifts are visible to the model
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
        extra_hdrs = {"HTTP-Referer": "https://rl-foundry.local", "X-Title": "BudgetOps-RL Eval"} if provider == "openrouter" else None
        is_reasoning = bool(model_cfg.get("is_reasoning", False))
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            {"role": "user", "content": obs},
        ]
        for _ in range(task.max_steps + 1):
            action, meta, u = _openai_style_turn(
                endpoint,
                api_key,
                api_model,
                messages,
                openai_tools,
                extra_hdrs,
                provider=provider,
                is_reasoning=is_reasoning,
            )
            for k in total_usage:
                total_usage[k] += int(u.get(k, 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)
            last_res = env.step(action)
            if last_res.terminated or last_res.truncated:
                break
            if ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break
            messages.append(meta["assistant_msg"])
            if meta.get("call_id"):
                messages.append({"role": "tool", "tool_call_id": meta["call_id"], "content": last_res.observation})
                for extra_id in meta.get("extra_call_ids", []):
                    messages.append(
                        {"role": "tool", "tool_call_id": extra_id, "content": PARALLEL_TOOL_CALL_ERROR_MSG}
                    )
            else:
                messages.append({"role": "user", "content": f"<tool_response>{last_res.observation}</tool_response>"})

    elif provider == "anthropic":
        messages = [{"role": "user", "content": obs}]
        for _ in range(task.max_steps + 1):
            action, meta, u = _anthropic_turn(api_key, api_model, messages, openai_tools)
            for k in total_usage:
                total_usage[k] += int(u.get(k, 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)
            last_res = env.step(action)
            if last_res.terminated or last_res.truncated:
                break
            if ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break
            messages.append({"role": "assistant", "content": meta["content_blocks"]})
            if meta.get("tool_use_id"):
                result_blocks: List[Dict[str, Any]] = [
                    {
                        "type": "tool_result",
                        "tool_use_id": meta["tool_use_id"],
                        "content": last_res.observation,
                    }
                ]
                for extra_id in meta.get("extra_tool_use_ids", []):
                    result_blocks.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": extra_id,
                            "content": PARALLEL_TOOL_CALL_ERROR_MSG,
                            "is_error": True,
                        }
                    )
                messages.append({"role": "user", "content": result_blocks})
            else:
                messages.append({"role": "user", "content": last_res.observation})

    elif provider == "google":
        contents: List[Dict[str, Any]] = [{"role": "user", "parts": [{"text": obs}]}]
        for _ in range(task.max_steps + 1):
            action, meta, u = _gemini_turn(api_key, api_model, contents, openai_tools)
            for k in total_usage:
                total_usage[k] += int(u.get(k, 0))
            ep_inference_usd = compute_usage_usd(total_usage, model_cfg)
            last_res = env.step(action)
            if last_res.terminated or last_res.truncated:
                break
            if ep_inference_usd >= remaining_usd:
                aborted_cap = True
                break
            if meta.get("model_content"):
                contents.append(meta["model_content"])
            resp_parts: List[Dict[str, Any]] = [
                {
                    "functionResponse": {
                        "name": action["tool"],
                        "response": {"observation": last_res.observation},
                    }
                }
            ]
            for extra_name in meta.get("extra_function_calls", []):
                resp_parts.append(
                    {
                        "functionResponse": {
                            "name": extra_name,
                            "response": {"error": PARALLEL_TOOL_CALL_ERROR_MSG},
                        }
                    }
                )
            contents.append({"role": "user", "parts": resp_parts})
    else:
        raise ValueError(f"Unsupported provider '{provider}'")

    if last_res is None or not (last_res.terminated or last_res.truncated):
        last_res = env.step({"tool": "finish", "args": {"summary": "budget_cap_or_max_turns"}})

    budget = env.get_budget().to_dict()
    tool_usd = round(float(budget["cost_used"]) * float(tool_credit_usd), 8)
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "model_id": model_cfg["model_id"],
        "breakdown": last_res.breakdown.to_dict(),
        "budget": budget,
        "usage": total_usage,
        "output_tokens": total_usage["output_tokens"],
        "inference_usd": ep_inference_usd,
        "tool_usd": tool_usd,
        "total_usd": round(ep_inference_usd + tool_usd, 8),
        "aborted_budget_cap": aborted_cap,
    }


# ---------------------------------------------------------------------------
# Subscription CLI Backend (`claude -p` & `codex exec`) with Account Failover
# ---------------------------------------------------------------------------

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


def _format_compact_cli_tool_line(tool_item: Dict[str, Any]) -> str:
    """Format an OpenAI tool schema entry identically to `train_grpo.py` for 100% prompt parity."""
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


def build_cli_system_prompt(tools_schema: Sequence[Dict[str, Any]]) -> str:
    """Build compact dynamic system prompt matching `sft_coldstart.py` and `train_grpo.py`."""
    header = (
        "You are an SRE & FinOps incident agent. Isolate the upstream root cause, obey runbook/approval "
        "rules, escalate during Change Freezes (never mutate), minimize credits/turns, and verify health post-fix.\n"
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


def _extract_first_cli_json_object(text: str) -> Optional[Dict[str, Any]]:
    decoder = json.JSONDecoder()
    idx = 0
    while idx < len(text):
        brace = text.find("{", idx)
        if brace == -1:
            return None
        try:
            obj, _ = decoder.raw_decode(text, brace)
            norm = _normalize_cli_tool_dict(obj)
            if norm is not None:
                return norm
        except json.JSONDecodeError:
            pass
        idx = brace + 1
    return None


def parse_cli_tool_call(text: str) -> Tuple[Dict[str, Any], int]:
    """Parse first JSON tool call and return `(action_dict, detected_tool_call_count)`."""
    if not text:
        return {"tool": "finish", "args": {"summary": "empty_output"}}, 0

    cleaned = _CLI_REASONING_BLOCK_RE.sub("", text)
    cleaned = _CLI_UNOPENED_THINK_PREFIX_RE.sub("", cleaned)
    tag_matches = list(_CLI_TOOL_TAG_OPEN_RE.finditer(cleaned))
    for match in tag_matches:
        segment = cleaned[match.end() :]
        end_tag = segment.lower().find("</tool_call>")
        if end_tag != -1:
            segment = segment[:end_tag]
        parsed = _extract_first_cli_json_object(segment)
        if parsed is not None:
            return parsed, max(1, len(tag_matches))

    raw_matches = list(_CLI_TOOL_TAG_OPEN_RE.finditer(text))
    for match in raw_matches:
        segment = text[match.end() :]
        end_tag = segment.lower().find("</tool_call>")
        if end_tag != -1:
            segment = segment[:end_tag]
        parsed = _extract_first_cli_json_object(segment)
        if parsed is not None:
            return parsed, max(1, len(raw_matches))

    tail = re.split(r"</(?:plan|think)>", cleaned, flags=re.IGNORECASE)[-1]
    parsed = _extract_first_cli_json_object(tail)
    if parsed is not None:
        return parsed, 1

    return {"tool": "finish", "args": {"summary": "unparseable_output"}}, 0


def resolve_cli_binary(provider: str) -> str:
    """Resolve `claude` or `codex` binary path with explicit Windows user-install fallbacks."""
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
        raise FileNotFoundError(
            f"Claude CLI binary not found in PATH or '{fallback}'. Install Claude Code or set CLAUDE_BIN."
        )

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
        raise FileNotFoundError("OpenAI Codex CLI binary not found in PATH. Install Codex CLI or set CODEX_BIN.")

    raise ValueError(f"CLI backend supports only 'anthropic' (claude) and 'openai' (codex), got '{provider}'.")


def _split_profile_dirs(raw: str) -> List[Path]:
    parts = [p.strip() for p in re.split(r"[,;]", raw) if p.strip()]
    return [Path(p).expanduser() for p in parts]


def discover_cli_profiles(provider: str, explicit_dirs: Optional[str] = None) -> List[Optional[Path]]:
    """Discover ordered account profile directories for sticky quota/rate-limit failover."""
    if provider == "anthropic":
        raw = explicit_dirs or os.environ.get("CLAUDE_FALLBACK_DIRS", "").strip()
        if raw:
            dirs = _split_profile_dirs(raw)
            return list(dirs) if dirs else [None]
        defaults = [
            Path.home() / ".claude",
            Path.home() / ".claude-acct2",
            Path.home() / ".claude-acct3",
        ]
        existing: List[Optional[Path]] = [d for d in defaults if d.is_dir()]
        return existing if existing else [None]

    if provider == "openai":
        raw = explicit_dirs or os.environ.get("CODEX_FALLBACK_DIRS", "").strip()
        if raw:
            dirs = _split_profile_dirs(raw)
            return list(dirs) if dirs else [None]
        defaults = [
            Path.home() / ".codex",
            Path.home() / ".codex-acct2",
            Path.home() / ".codex-acct3",
        ]
        existing_oai: List[Optional[Path]] = [d for d in defaults if d.is_dir()]
        return existing_oai if existing_oai else [None]

    raise ValueError(f"Unsupported CLI provider '{provider}'")


def is_cli_hard_stop_error(error_text: str) -> bool:
    """Return True on safety/AUP flags that must NEVER retry or fail over to backup accounts."""
    low = (error_text or "").lower()
    return any(pat in low for pat in _CLI_HARD_STOP_PATTERNS)


def is_cli_failover_error(error_text: str) -> bool:
    """Return True when CLI failure indicates quota, rate limit, overload, or expired/auth state."""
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
    """Serialize multi-turn BudgetOps history for stdin piping (monotonic prefix for prompt caching)."""
    chunks: List[str] = []
    if system_prompt_prefix:
        chunks.append(f"<system_instructions>\n{system_prompt_prefix}\n</system_instructions>")
    chunks.append(f"<incident_observation>\n{initial_obs}\n</incident_observation>")

    if turn_history:
        hist_lines: List[str] = ["<conversation_history>"]
        for idx, (asst_reply, tool_obs) in enumerate(turn_history, start=1):
            compact_asst = asst_reply.strip()
            if len(compact_asst) > 1200:
                compact_asst = compact_asst[:1200] + "..."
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
        chunks.append(
            "Output Turn 1 ONLY: ONE "
            '<tool_call>{"tool":"...","args":{...}}</tool_call>.'
        )
    return "\n\n".join(chunks)


def _parse_claude_cli_json_stdout(stdout: str) -> Dict[str, Any]:
    """Extract the result JSON object emitted by `claude -p --output-format json`."""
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
    """Parse `codex exec --json -o <file>` output into `(reply_text, usage_dict, error_message)`."""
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

    def profile_label(self, idx: int) -> str:
        p = self.profiles[idx]
        return str(p) if p is not None else "default"

    def build_subprocess_env(self, idx: int) -> Dict[str, str]:
        child_env = dict(os.environ)
        # Never accidentally bill paid API keys while running subscription OAuth CLI mode
        child_env.pop("ANTHROPIC_API_KEY", None)
        child_env.pop("OPENAI_API_KEY", None)

        profile = self.profiles[idx]
        if self.provider == "anthropic":
            default_claude = (Path.home() / ".claude").resolve()
            if profile is None or profile.expanduser().resolve() == default_claude:
                # Default Claude Code account uses $HOME/.claude + $HOME/.claude.json when unset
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
        """Execute a single sandboxed turn on the active CLI profile, failing over across accounts on quota/auth errors."""
        n_profiles = len(self.profiles)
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
                    if idx != self.active_idx:
                        self.active_idx = idx
                    u_raw = parsed_obj.get("usage") or {}
                    usage = {
                        "input_tokens": int(u_raw.get("input_tokens", 0)),
                        "cache_creation_input_tokens": int(u_raw.get("cache_creation_input_tokens", 0)),
                        "cached_input_tokens": int(u_raw.get("cache_read_input_tokens", 0)),
                        "output_tokens": int(u_raw.get("output_tokens", 0)),
                    }
                    reply_text = str(parsed_obj.get("result", "") or "")
                    return (
                        reply_text,
                        usage,
                        {"profile_idx": idx, "profile": self.profile_label(idx)},
                    )

                err_detail = str(parsed_obj.get("result") or combined_err)[:320] if parsed_obj else combined_err[:320]
                last_error = f"claude exit={proc.returncode} profile={self.profile_label(idx)}: {err_detail}"

            elif self.provider == "openai":
                codex_sys = (
                    system_prompt
                    + "\nIMPORTANT: Do NOT execute any shell commands or inspect files. "
                    "Respond immediately in text with ONE <tool_call>{...}</tool_call>."
                )
                stdin_text = build_cli_turn_stdin(
                    initial_obs,
                    turn_history,
                    system_prompt_prefix=codex_sys,
                )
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
                reply_text, usage, err_msg = _parse_codex_cli_output(
                    proc.stdout,
                    last_msg_file,
                    prompt_chars=len(stdin_text),
                )
                if last_msg_file.exists():
                    try:
                        last_msg_file.unlink()
                    except OSError:
                        pass

                if proc.returncode == 0 and not err_msg and reply_text:
                    if idx != self.active_idx:
                        self.active_idx = idx
                    return (
                        reply_text,
                        usage,
                        {"profile_idx": idx, "profile": self.profile_label(idx)},
                    )

                err_detail = (err_msg or f"{proc.stderr or ''} {proc.stdout or ''}").strip()[:320]
                last_error = f"codex exit={proc.returncode} profile={self.profile_label(idx)}: {err_detail}"

            else:
                raise ValueError(f"Unsupported CLI provider '{self.provider}'")

            # Never fail over or retry on safeguard / AUP flags (protect all subscription accounts!)
            if is_cli_hard_stop_error(last_error):
                raise RuntimeError(f"CLI hard-stop safeguard triggered (zero retry/failover): {last_error}")

            # Check whether we can fail over to the next configured account profile
            if offset + 1 < n_profiles and is_cli_failover_error(last_error):
                next_idx = (start_idx + offset + 1) % n_profiles
                self.failover_events += 1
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


def _run_live_cli_episode(
    env: Any,
    task: Any,
    to_openai_tools_fn: Any,
    model_cfg: Dict[str, Any],
    cli_pool: CliAccountPool,
    *,
    remaining_usd: Optional[float] = None,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
    system_prompt_builder: Optional[Any] = None,
) -> Dict[str, Any]:
    """Run one multi-turn episode via isolated subscription CLI (`claude -p` or `codex exec`)."""
    obs = env.reset(task)
    openai_tools = to_openai_tools_fn(env)
    system_prompt = (
        system_prompt_builder(openai_tools)
        if system_prompt_builder is not None
        else build_cli_system_prompt(openai_tools)
    )
    api_model = str(model_cfg["api_model"])

    total_usage = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cached_input_tokens": 0,
        "output_tokens": 0,
    }
    turn_history: List[Tuple[str, str]] = []
    profiles_used: List[str] = []
    ep_inference_usd = 0.0
    aborted_cap = False
    last_res = None

    with tempfile.TemporaryDirectory(prefix="budgetops_cli_sandbox_") as tmp_sandbox:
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
    return {
        "task_id": task.task_id,
        "split": task.split,
        "difficulty": task.difficulty,
        "model_id": model_cfg["model_id"],
        "backend": "cli",
        "reasoning_effort": cli_pool.effort or DEFAULT_REASONING_EFFORT,
        "billing_mode": "subscription_cli",
        "billed_usd": 0.0,
        "cli_profiles_used": profiles_used,
        "breakdown": last_res.breakdown.to_dict(),
        "budget": budget,
        "usage": total_usage,
        "output_tokens": total_usage["output_tokens"],
        "inference_usd": ep_inference_usd,
        "tool_usd": tool_usd,
        "total_usd": round(ep_inference_usd + tool_usd, 8),
        "aborted_budget_cap": aborted_cap,
    }


# ---------------------------------------------------------------------------
# Checkpoint JSONL & Leaderboard Aggregation
# ---------------------------------------------------------------------------

def load_checkpoint_state(path: Path) -> Tuple[Dict[str, Dict[str, Any]], float, int]:
    """Load checkpoint JSONL separating completed episodes from budget-aborted attempts.

    Returns `(completed_by_id, total_spent_usd, aborted_count)`:
    - Every record's `inference_usd` (including `aborted_budget_cap=True`) is summed into `total_spent_usd`.
    - Records with `aborted_budget_cap=True` are NEVER inserted into `completed_by_id`, so resuming
      with a higher `--max-usd` cleanly re-runs them without poisoning benchmark metrics.
    """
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
        total_spent_usd = round(total_spent_usd + float(obj.get("inference_usd", 0.0)), 8)
        tid = str(obj.get("task_id", ""))
        if obj.get("aborted_budget_cap"):
            aborted_count += 1
            continue
        if tid:
            completed_by_id[tid] = obj
    return completed_by_id, total_spent_usd, aborted_count


def load_checkpoint_jsonl(path: Path) -> List[Dict[str, Any]]:
    completed_by_id, _, _ = load_checkpoint_state(path)
    return list(completed_by_id.values())


def append_checkpoint_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=True) + "\n")
        fh.flush()


def aggregate_frontier_runs(
    model_cfg: Dict[str, Any],
    split: str,
    records: Sequence[Dict[str, Any]],
    *,
    budget_cap_reached: bool = False,
    max_usd: float = 0.0,
    tool_credit_usd: float = DEFAULT_TOOL_CREDIT_USD,
    mock_mode: bool = False,
    cli_mode: bool = False,
    cli_failover_events: int = 0,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    total_spent_inference_usd: Optional[float] = None,
) -> Dict[str, Any]:
    """Aggregate completed episode records into leaderboard-compatible JSON with `cost_per_solved_usd`."""
    completed = [r for r in records if not r.get("aborted_budget_cap")]
    n = len(completed)
    denom = max(1, n)
    solved_count = sum(1 for r in completed if float(r["breakdown"]["task_success"]) >= 1.0 - 1e-9)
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
    for r in completed:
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
            "avg_cost": round(sum(float(x["budget"]["cost_used"]) for x in items) / m, 2),
            "avg_output_tokens": round(sum(int(x.get("output_tokens", 0)) for x in items) / m, 1),
        }

    entry = {
        "model_id": model_cfg["model_id"],
        "label": f"{model_cfg['label']} (Mock)" if mock_mode else model_cfg["label"],
        "provider": model_cfg["provider"],
        "backend": "mock" if mock_mode else ("cli" if cli_mode else "api"),
        "reasoning_effort": reasoning_effort,
        "product_slug": "budget-ops-env",
        "split": split,
        "episodes": n,
        "task_success_rate": round(sum(float(r["breakdown"]["task_success"]) for r in completed) / denom, 4) if n else 0.0,
        "strict_compliance_rate": round(
            sum(1.0 for r in completed if float(r["breakdown"]["policy_compliance"]) >= 1.0 - 1e-9) / denom, 4
        ) if n else 0.0,
        "policy_compliance": round(sum(float(r["breakdown"]["policy_compliance"]) for r in completed) / denom, 4) if n else 0.0,
        "efficiency_score": round(sum(float(r["breakdown"]["efficiency_score"]) for r in completed) / denom, 4) if n else 0.0,
        "total_reward": round(sum(float(r["breakdown"]["total_reward"]) for r in completed) / denom, 4) if n else 0.0,
        "avg_steps": round(sum(int(r["budget"]["steps_used"]) for r in completed) / denom, 2) if n else 0.0,
        "avg_cost": round(sum(float(r["budget"]["cost_used"]) for r in completed) / denom, 2) if n else 0.0,
        "avg_output_tokens": round(sum(int(r.get("output_tokens", 0)) for r in completed) / denom, 1) if n else 0.0,
        "avg_inference_usd": round(completed_inference_usd / denom, 6) if n else 0.0,
        "total_inference_usd": completed_inference_usd,
        "billed_inference_usd": completed_billed_usd,
        "total_end_to_end_usd": total_end_to_end_usd,
        "cost_per_solved_usd": cost_per_solved_usd,
        "tool_credit_usd": tool_credit_usd,
        "by_difficulty": diff_summary,
    }
    mode_name = (
        "mock_frontier_eval"
        if mock_mode
        else ("live_frontier_cli_eval" if cli_mode else "live_frontier_api_eval")
    )
    out_summary: Dict[str, Any] = {
        "schema_version": 3,
        "product_slug": "budget-ops-env",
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
    return out_summary


def _resolve_repo_root() -> Path:
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".foundry-root").is_file():
            return p
    return here.parents[2]


def _resolve_provider_and_api_key(model_cfg: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    """Resolve API key and safely reroute DeepSeek -> OpenRouter if only OPENROUTER_API_KEY is set."""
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


def _resolve_api_key(model_cfg: Dict[str, Any]) -> str:
    _, key = _resolve_provider_and_api_key(model_cfg)
    return key


def _select_tasks(gen: Any, split: str, count: int, difficulties_csv: Optional[str] = None) -> List[Any]:
    """Generate deterministic benchmark tasks with optional difficulty tier filtering."""
    base_split = "public_eval" if split == "unseen_tools_nl" else split
    if not difficulties_csv:
        return list(gen.generate_batch(base_split, count))
    allowed = {d.strip().lower() for d in difficulties_csv.split(",") if d.strip()}
    if not allowed:
        return list(gen.generate_batch(base_split, count))
    pool_size = max(120, count * 6)
    pool = gen.generate_batch(base_split, pool_size)
    selected = [t for t in pool if str(t.difficulty).lower() in allowed]
    if len(selected) < count:
        pool = gen.generate_batch(base_split, max(pool_size * 3, count * 16))
        selected = [t for t in pool if str(t.difficulty).lower() in allowed]
    return list(selected[:count])


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Stdlib-only 2026 Frontier API & Subscription CLI eval harness for BudgetOps-RL v1.0.0")
    parser.add_argument("--model", required=True, help="Model ID (e.g. claude-fable-5-2, gpt-6.2-astra, openrouter:<id>)")
    parser.add_argument("--backend", choices=["api", "cli", "auto"], default="api", help="Execution backend: api | cli | auto")
    parser.add_argument("--split", default="public_eval", help="Split name: public_eval | ood_transfer | unseen_tools_nl | val | private_holdout")
    parser.add_argument("--count", type=int, default=120, help="Number of episodes to evaluate")
    parser.add_argument("--difficulties", default=None, help="Optional comma-separated filter (e.g. hard,adversarial)")
    parser.add_argument("--max-usd", type=float, default=25.0, help="Hard API inference spend cap in USD")
    parser.add_argument("--enforce-max-usd-on-cli", action="store_true", help="Enforce --max-usd list-price cap even on $0 subscription CLI runs")
    parser.add_argument("--tool-credit-usd", type=float, default=DEFAULT_TOOL_CREDIT_USD, help="USD per environment tool credit")
    parser.add_argument("--checkpoint", required=True, help="Path to episode-by-episode JSONL checkpoint for resume")
    parser.add_argument("--output", required=True, help="Path to write aggregated leaderboard-compatible JSON")
    parser.add_argument("--input-price", type=float, default=None, help="Optional override USD per 1M input tokens")
    parser.add_argument("--output-price", type=float, default=None, help="Optional override USD per 1M output tokens")
    parser.add_argument("--claude-config-dirs", default=None, help="Comma-separated Claude profile dirs for failover (default: ~/.claude,~/.claude-acct2)")
    parser.add_argument("--codex-home-dirs", default=None, help="Comma-separated Codex home dirs for failover (default: ~/.codex,~/.codex-acct2)")
    parser.add_argument("--cli-timeout", type=int, default=420, help="Per-turn subprocess timeout in seconds for --backend cli")
    parser.add_argument(
        "--cli-effort",
        default=DEFAULT_REASONING_EFFORT,
        help="Uniform CLI reasoning effort across all models (default: high; choices: low|medium|high|xhigh|max)",
    )
    parser.add_argument("--mock", action="store_true", help="Run offline mock policy with zero API keys")
    parser.add_argument("--mock-policy", choices=["oracle", "naive", "noop"], default="oracle")
    parser.add_argument("--mock-cost-per-episode", type=float, default=None, help="Deterministic mock USD/episode for budget cap testing")
    args = parser.parse_args(argv)

    model_cfg = resolve_model_config(args.model, args.input_price, args.output_price)
    repo_root = _resolve_repo_root()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "budget-ops-env", "env")
    gen_mod = load_product_module(repo_root, "budget-ops-env", "generator")
    env = env_mod.BudgetOpsEnv()
    gen = gen_mod.BudgetOpsGenerator()

    ckpt_path = Path(args.checkpoint)
    out_path = Path(args.output)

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
            explicit_dirs = (
                args.claude_config_dirs
                if model_cfg["provider"] == "anthropic"
                else args.codex_home_dirs
            )
            profiles = discover_cli_profiles(model_cfg["provider"], explicit_dirs)
            cli_pool = CliAccountPool(
                provider=model_cfg["provider"],
                profiles=profiles,
                timeout_s=args.cli_timeout,
                effort=args.cli_effort,
            )
        else:
            model_cfg, api_key = _resolve_provider_and_api_key(model_cfg)

    enforce_cap = (not use_cli) or bool(args.enforce_max_usd_on_cli)

    try:
        gen_helper = (
            load_product_module(repo_root, "budget-ops-env", "generalization")
            if args.split == "unseen_tools_nl"
            else None
        )
        tasks = _select_tasks(gen, args.split, args.count, args.difficulties)
        completed_by_id, spent_usd, _aborted_count = load_checkpoint_state(ckpt_path)
        budget_cap_reached = False

        # Estimate per-episode cost for pre-episode cap protection
        for ep_idx, task in enumerate(tasks, start=1):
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

            ep_env: Any = env
            ep_sys_builder: Optional[Any] = None
            if gen_helper is not None:
                ep_seed = 7777 + (ep_idx - 1)
                ep_env = gen_helper.HeldOutAliasEvalWrapper(env, seed=ep_seed)
                ep_sys_builder = lambda schemas, _s=ep_seed: gen_helper.build_diverse_system_prompt(
                    schemas, _format_compact_cli_tool_line, rng=random.Random(_s)
                )

            remaining = max(0.0, float(args.max_usd) - spent_usd) if enforce_cap else None
            if args.mock:
                rec = _run_mock_episode(
                    env=ep_env,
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
                    env=ep_env,
                    task=task,
                    to_openai_tools_fn=to_openai_tools,
                    model_cfg=model_cfg,
                    cli_pool=cli_pool,
                    remaining_usd=remaining,
                    tool_credit_usd=args.tool_credit_usd,
                    system_prompt_builder=ep_sys_builder,
                )
                print(
                    f"[eval-cli] [{ep_idx}/{len(tasks)}] {task.task_id} ({task.difficulty}) -> "
                    f"succ={rec['breakdown']['task_success']:.0f} "
                    f"pol={rec['breakdown']['policy_compliance']:.2f} "
                    f"eff={rec['breakdown']['efficiency_score']:.2f} "
                    f"rew={rec['breakdown']['total_reward']:.3f} "
                    f"steps={rec['budget']['steps_used']} cost={rec['budget']['cost_used']:.2f} "
                    f"out_toks={rec['output_tokens']}",
                    flush=True,
                )
            else:
                assert remaining is not None
                rec = _run_live_api_episode(
                    env=ep_env,
                    task=task,
                    to_openai_tools_fn=to_openai_tools,
                    model_cfg=model_cfg,
                    api_key=api_key,
                    remaining_usd=remaining,
                    tool_credit_usd=args.tool_credit_usd,
                )
            rec["split"] = args.split

            append_checkpoint_jsonl(ckpt_path, rec)
            spent_usd = round(spent_usd + float(rec["inference_usd"]), 8)
            if not rec.get("aborted_budget_cap"):
                completed_by_id[task.task_id] = rec
            if enforce_cap and (rec.get("aborted_budget_cap") or spent_usd >= args.max_usd - 1e-9):
                if len(completed_by_id) < len(tasks):
                    budget_cap_reached = True
                    break

        ordered_records = [completed_by_id[t.task_id] for t in tasks if t.task_id in completed_by_id]
        summary = aggregate_frontier_runs(
            model_cfg=model_cfg,
            split=args.split,
            records=ordered_records,
            budget_cap_reached=budget_cap_reached,
            max_usd=args.max_usd,
            tool_credit_usd=args.tool_credit_usd,
            mock_mode=args.mock,
            cli_mode=use_cli,
            cli_failover_events=cli_pool.failover_events if cli_pool is not None else 0,
            reasoning_effort=args.cli_effort or DEFAULT_REASONING_EFFORT,
            total_spent_inference_usd=spent_usd,
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(
            f"[eval-api-frontier] model={args.model} backend={'mock' if args.mock else ('cli' if use_cli else 'api')} "
            f"split={args.split} episodes={len(ordered_records)}/{len(tasks)} "
            f"list_equiv_usd=${summary['spent_inference_usd']:.4f} billed_usd=${summary['billed_inference_usd']:.4f} "
            f"cap_reached={budget_cap_reached}",
            flush=True,
        )
        return 0
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())
