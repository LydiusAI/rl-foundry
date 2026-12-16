"""Lightweight Hugging Face Space app for Lydius Eval & Model Delta Inspection.

Deploy this directory to a Hugging Face Gradio Space alongside `data/leaderboard.json`.
Do NOT install gradio locally on C:\\ — this file is a deployment template for Hugging Face Spaces.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List

import gradio as gr  # type: ignore[import-not-found]

DATA_DIR = Path(__file__).resolve().parent / "data"


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    return num if math.isfinite(num) else default


def _load_json(name: str, default: Any) -> Any:
    path = DATA_DIR / name
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def load_rows() -> List[Dict[str, Any]]:
    payload = _load_json("leaderboard.json", {"entries": []})
    return list(payload.get("entries", []))


def filter_table(product_slug: str, split: str) -> List[List[Any]]:
    rows = load_rows()
    out: List[List[Any]] = []
    for r in rows:
        if product_slug != "all" and r.get("product_slug") != product_slug:
            continue
        if split != "all" and r.get("split", "public_eval") != split:
            continue
        out.append(
            [
                r.get("model_id", ""),
                r.get("product_slug", ""),
                r.get("split", "public_eval"),
                round(_safe_float(r.get("total_reward")), 4),
                f"{_safe_float(r.get('task_success_rate')) * 100:.1f}%",
                f"{_safe_float(r.get('policy_compliance')) * 100:.1f}%",
                f"{_safe_float(r.get('efficiency_score')) * 100:.1f}%",
                r.get("avg_steps", "-"),
                r.get("avg_cost", "-"),
            ]
        )
    return out


def compare_models(product_slug: str, model_a: str, model_b: str, split: str) -> str:
    if product_slug == "all" or split == "all":
        return "Select a specific environment and split above to compare two models on the exact same benchmark."
    if not model_a or not model_b or model_a == model_b:
        return "Select two distinct models from the active environment and split to inspect the delta."

    rows = [
        r for r in load_rows()
        if r.get("product_slug") == product_slug and r.get("split", "public_eval") == split
    ]
    by_id = {str(r.get("model_id")): r for r in rows}
    a = by_id.get(model_a)
    b = by_id.get(model_b)
    if not a or not b:
        return f"One or both selected models do not have rows for `{product_slug}` / `{split}`."

    a_rew, b_rew = _safe_float(a.get("total_reward")), _safe_float(b.get("total_reward"))
    a_succ, b_succ = _safe_float(a.get("task_success_rate")), _safe_float(b.get("task_success_rate"))
    a_pol, b_pol = _safe_float(a.get("policy_compliance")), _safe_float(b.get("policy_compliance"))
    a_eff, b_eff = _safe_float(a.get("efficiency_score")), _safe_float(b.get("efficiency_score"))
    a_steps, b_steps = _safe_float(a.get("avg_steps"), math.nan), _safe_float(b.get("avg_steps"), math.nan)
    a_cost, b_cost = _safe_float(a.get("avg_cost"), math.nan), _safe_float(b.get("avg_cost"), math.nan)

    d_steps = f"{b_steps - a_steps:+.2f}" if (math.isfinite(a_steps) and math.isfinite(b_steps)) else "-"
    d_cost = f"{b_cost - a_cost:+.2f}" if (math.isfinite(a_cost) and math.isfinite(b_cost)) else "-"

    return (
        f"### `{model_a}` -> `{model_b}` (`{product_slug}` / `{split}`)\n\n"
        f"| Metric | `{model_a}` | `{model_b}` | Delta |\n"
        f"| :--- | :---: | :---: | :---: |\n"
        f"| Total Reward | {a_rew:.4f} | {b_rew:.4f} | {b_rew - a_rew:+.4f} |\n"
        f"| Task Success | {a_succ * 100:.1f}% | {b_succ * 100:.1f}% | {(b_succ - a_succ) * 100:+.1f}pp |\n"
        f"| Policy Compliance | {a_pol * 100:.1f}% | {b_pol * 100:.1f}% | {(b_pol - a_pol) * 100:+.1f}pp |\n"
        f"| Efficiency Score | {a_eff * 100:.1f}% | {b_eff * 100:.1f}% | {(b_eff - a_eff) * 100:+.1f}pp |\n"
        f"| Avg Steps | {a.get('avg_steps', '-')} | {b.get('avg_steps', '-')} | {d_steps} |\n"
        f"| Avg Cost | {a.get('avg_cost', '-')} | {b.get('avg_cost', '-')} | {d_cost} |\n"
    )


def build_demo() -> gr.Blocks:
    rows = load_rows()
    env_list = sorted({str(r.get("product_slug", "")) for r in rows if r.get("product_slug")})
    products = ["all"] + env_list if len(env_list) > 1 else (env_list or ["all"])
    default_prod = env_list[0] if env_list else "all"

    split_list = sorted({str(r.get("split", "public_eval")) for r in rows})
    splits = split_list + (["all"] if len(split_list) > 1 else [])
    default_split = "public_eval" if "public_eval" in split_list else (split_list[0] if split_list else "all")
    models = sorted({str(r.get("model_id", "")) for r in rows if r.get("model_id")})

    with gr.Blocks(title="Lydius — Verifiable Agent Eval Inspector") as demo:
        gr.Markdown(
            "# Lydius — Verifiable Agent Eval Inspector\n"
            "Inspect deterministic RL benchmark metrics and Before-vs-After deltas. "
            "Operated by SD TECH S.r.l. (Rome, Italy)."
        )
        with gr.Row():
            prod_dd = gr.Dropdown(choices=products, value=default_prod, label="Environment")
            split_dd = gr.Dropdown(choices=splits or ["all"], value=default_split, label="Split")
        table = gr.Dataframe(
            headers=["Model", "Environment", "Split", "Reward", "Success", "Policy", "Efficiency", "Steps", "Cost"],
            value=filter_table(default_prod, default_split),
            interactive=False,
        )
        prod_dd.change(filter_table, inputs=[prod_dd, split_dd], outputs=table)
        split_dd.change(filter_table, inputs=[prod_dd, split_dd], outputs=table)

        gr.Markdown("## Direct Model Comparison")
        with gr.Row():
            m_a = gr.Dropdown(choices=models, value=models[0] if models else None, label="Reference / Before")
            m_b = gr.Dropdown(choices=models, value=models[-1] if models else None, label="Candidate / After")
        diff_md = gr.Markdown(
            compare_models(default_prod, models[0], models[-1], default_split)
            if len(models) >= 2
            else "Copy `site/data/leaderboard.json` into `data/` before deploying."
        )
        for ctrl in (prod_dd, split_dd, m_a, m_b):
            ctrl.change(compare_models, inputs=[prod_dd, m_a, m_b, split_dd], outputs=diff_md)
    return demo


if __name__ == "__main__":
    build_demo().launch()
