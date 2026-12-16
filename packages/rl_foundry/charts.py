"""Pure-Python SVG chart generator enforcing the Lydius Visual Signature.

Generates deterministic, publication-ready vector charts directly from `evals/*.json`
and `config/brand.json` with zero third-party dependencies on C:\\.
"""

from __future__ import annotations

from html import escape as _esc
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

from .registry import atomic_write_text

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{3}(?:[0-9A-Fa-f]{3})?(?:[0-9A-Fa-f]{2})?$")
_BASE_MODEL_TOKEN_RE = re.compile(r"(?:^|[-_])base(?:$|[-_])", re.IGNORECASE)
MANAGED_CHART_FILENAMES = frozenset({"pareto.svg", "comparison_diff.svg", "difficulty.svg"})

DEFAULT_PALETTE: Dict[str, str] = {
    "bg": "#120D0C",
    "panel": "#1A1312",
    "panel_alt": "#241A18",
    "border": "#3D2723",
    "grid": "#2C1E1B",
    "text": "#F2E7D4",
    "muted": "#B09D87",
    "gold": "#E8BA4E",
    "gold_dim": "#916E32",
    "cinnabar": "#842119",
    "steel": "#A89480",
    "success": "#47B881",
    "danger": "#E05A47",
    "watermark": "lydius",
    "font_sans": "Inter, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    "font_mono": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
}

_COLOR_KEYS = {
    "bg", "panel", "panel_alt", "border", "grid", "text", "muted", "gold", "gold_dim", "cinnabar", "steel", "success", "danger"
}


def safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    return num if math.isfinite(num) else default


def _sanitize_palette(raw_palette: Dict[str, Any]) -> Dict[str, str]:
    out = dict(DEFAULT_PALETTE)
    for k, v in raw_palette.items():
        if not isinstance(v, str) or not v.strip():
            continue
        s = v.strip()
        if k in _COLOR_KEYS:
            if HEX_COLOR_RE.match(s):
                out[k] = s
        else:
            out[k] = s
    return out


def load_visual_signature(repo_root: Path) -> Dict[str, str]:
    palette = dict(DEFAULT_PALETTE)
    brand_path = repo_root / "config" / "brand.json"
    if brand_path.is_file():
        brand = json.loads(brand_path.read_text(encoding="utf-8"))
        if isinstance(brand, dict):
            vs = brand.get("visual_signature")
            if isinstance(vs, dict):
                palette = _sanitize_palette(vs)
            if brand.get("studio_name"):
                wm = vs.get("watermark") if isinstance(vs, dict) else None
                palette["watermark"] = str(wm or brand["studio_name"]).lower()
    return palette


def load_product_eval_entries(
    repo_root: Path,
    slug: str,
    warn_duplicates: bool = False,
) -> List[Dict[str, Any]]:
    """Canonical loader: deduplicates and normalizes eval JSON rows for `slug`."""
    evals_dir = repo_root / "products" / slug / "evals"
    dedup: Dict[Tuple[str, str], Dict[str, Any]] = {}
    if evals_dir.is_dir():
        for ef in sorted(evals_dir.glob("*.json")):
            if ef.name.startswith("."):
                continue
            payload = json.loads(ef.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                continue
            file_split = str(payload.get("split") or "public_eval")
            file_slug = str(payload.get("product_slug") or slug)
            for row in payload.get("entries", []):
                if not isinstance(row, dict):
                    continue
                sp = str(row.get("split") or file_split)
                mid = str(row.get("model_id") or "")
                enriched = dict(row)
                enriched["product_slug"] = str(row.get("product_slug") or file_slug)
                enriched["split"] = sp
                if not enriched.get("label"):
                    enriched["label"] = mid
                key = (mid, sp)
                if warn_duplicates and key in dedup:
                    print(
                        f"[foundry] WARNING: duplicate eval entry ({enriched['product_slug']}, {mid}, {sp}) in {ef.name} (overwriting previous).",
                        file=sys.stderr,
                    )
                dedup[key] = enriched
    entries = list(dedup.values())
    entries.sort(
        key=lambda r: (
            str(r.get("split", "")),
            -safe_float(r.get("total_reward"), 0.0),
            str(r.get("model_id", "")),
        )
    )
    return entries


def is_oracle_entry(row: Dict[str, Any]) -> bool:
    mid = str(row.get("model_id", "")).lower()
    return "oracle" in mid


def is_heuristic_baseline(row: Dict[str, Any]) -> bool:
    mid = str(row.get("model_id", "")).lower()
    return mid.startswith("baseline-")


def select_summary_entries(
    rows: List[Dict[str, Any]],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Select `(reference, best_evaluated, oracle_ceiling)` without confusing oracles with real policies."""
    if not rows:
        return None, None, None
    ordered = sorted(rows, key=lambda r: (-safe_float(r.get("total_reward"), 0.0), str(r.get("model_id", ""))))
    oracles = [r for r in ordered if is_oracle_entry(r)]
    non_oracles = [r for r in ordered if not is_oracle_entry(r)]
    oracle = oracles[0] if oracles else None

    if not non_oracles:
        return None, None, oracle

    best = non_oracles[0]
    others = non_oracles[1:]
    if not others:
        return None, best, oracle

    # 1) Prefer an actual base model (e.g. `qwen3.5-9b-base`, `base-9b`), never matching `baseline-*`
    for cand in others:
        mid = str(cand.get("model_id", ""))
        if not is_heuristic_baseline(cand) and _BASE_MODEL_TOKEN_RE.search(mid):
            return cand, best, oracle

    # 2) Otherwise prefer another evaluated non-heuristic model
    non_heur = [c for c in others if not is_heuristic_baseline(c)]
    if non_heur:
        return non_heur[-1], best, oracle

    # 3) Fallback to meaningful heuristic reference baselines (skip trivial no-op if a richer baseline exists)
    for tok in ("naive", "verbose", "always-escalate"):
        for cand in others:
            if tok in str(cand.get("model_id", "")).lower():
                return cand, best, oracle
    return others[-1], best, oracle


def _parse_ci(ci: Any) -> Optional[Tuple[float, float]]:
    if isinstance(ci, (list, tuple)) and len(ci) == 2:
        lo, hi = safe_float(ci[0], math.nan), safe_float(ci[1], math.nan)
        return (lo, hi) if (math.isfinite(lo) and math.isfinite(hi)) else None
    if isinstance(ci, dict) and "low" in ci and "high" in ci:
        lo, hi = safe_float(ci["low"], math.nan), safe_float(ci["high"], math.nan)
        return (lo, hi) if (math.isfinite(lo) and math.isfinite(hi)) else None
    return None


def _compute_pareto_frontier(points: List[Tuple[float, float, Dict[str, Any]]]) -> List[Tuple[float, float]]:
    """Return strictly non-dominated frontier points sorted by ascending x (higher x & higher y = better)."""
    ordered = sorted(points, key=lambda p: (-p[0], -p[1]))
    frontier: List[Tuple[float, float]] = []
    max_y = -math.inf
    for x, y, _ in ordered:
        if y > max_y + 1e-9:
            frontier.append((x, y))
            max_y = y
    frontier.sort(key=lambda p: p[0])
    return frontier


def _truncate(text: str, limit: int = 28) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def render_pareto_svg(
    entries: List[Dict[str, Any]],
    slug: str,
    split: str,
    palette: Dict[str, str],
) -> str:
    """Render a 960x540 Pareto SVG (Task Success Rate vs Efficiency Score) strictly for `split`."""
    pal = _sanitize_palette(palette)
    W, H = 960, 540
    pad_l, pad_r, pad_t, pad_b = 86, 220, 88, 84
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    rows = [r for r in entries if str(r.get("split", "public_eval")) == split]
    rows.sort(key=lambda r: (-safe_float(r.get("total_reward"), 0.0), str(r.get("model_id", ""))))
    episodes = rows[0].get("episodes", "?") if rows else 0

    series_colors = [
        pal["gold"],
        pal["success"],
        pal["steel"],
        "#6CA6CD",
        "#B088D6",
        pal["danger"],
    ]

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Pareto frontier chart for {_esc(slug)}">',
        f'  <rect width="{W}" height="{H}" fill="{_esc(pal["bg"])}" />',
        f'  <rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="12" fill="{_esc(pal["panel"])}" stroke="{_esc(pal["border"])}" stroke-width="1" />',
        f'  <rect x="44" y="42" width="4" height="28" rx="2" fill="{_esc(pal["gold"])}" />',
        f'  <text x="58" y="54" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_sans"])}" font-size="18" font-weight="700">{_esc(slug)}: Accuracy vs. Efficiency Pareto Plane</text>',
        f'  <text x="58" y="72" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11">split={_esc(split)}  |  episodes={_esc(str(episodes))}  |  upper-right = higher accuracy with lower step/cost waste</text>',
    ]

    if not rows:
        parts.append(
            f'  <text x="{W / 2:.1f}" y="{H / 2:.1f}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="14" text-anchor="middle">No evaluation rows found for split={_esc(split)}.</text>'
        )
        parts.append(
            f'  <text x="{W - 38}" y="{H - 32}" fill="{_esc(pal["gold_dim"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" font-weight="700" letter-spacing="0.14em" text-anchor="end">{_esc(pal["watermark"].upper())}</text>'
        )
        parts.append("</svg>\n")
        return "\n".join(parts)

    # Grid & axis ticks
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gx = pad_l + frac * plot_w
        gy = pad_t + (1.0 - frac) * plot_h
        if frac > 0.0:
            parts.append(
                f'  <line x1="{gx:.1f}" y1="{pad_t}" x2="{gx:.1f}" y2="{pad_t + plot_h}" stroke="{_esc(pal["grid"])}" stroke-dasharray="3,4" />'
            )
            parts.append(
                f'  <line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l + plot_w}" y2="{gy:.1f}" stroke="{_esc(pal["grid"])}" stroke-dasharray="3,4" />'
            )
        pct = f"{int(round(frac * 100))}%"
        parts.append(
            f'  <text x="{gx:.1f}" y="{pad_t + plot_h + 20}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" text-anchor="middle">{pct}</text>'
        )
        parts.append(
            f'  <text x="{pad_l - 12}" y="{gy + 4:.1f}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" text-anchor="end">{pct}</text>'
        )

    # Axes
    parts.append(
        f'  <line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{pad_l + plot_w}" y2="{pad_t + plot_h}" stroke="{_esc(pal["border"])}" stroke-width="1.5" />'
    )
    parts.append(
        f'  <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="{_esc(pal["border"])}" stroke-width="1.5" />'
    )
    parts.append(
        f'  <text x="{pad_l + plot_w / 2:.1f}" y="{H - 36}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_sans"])}" font-size="12" text-anchor="middle">Efficiency Score (Step + Tool Cost Ratio)</text>'
    )
    parts.append(
        f'  <text x="42" y="{pad_t + plot_h / 2:.1f}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_sans"])}" font-size="12" text-anchor="middle" transform="rotate(-90 42 {pad_t + plot_h / 2:.1f})">Task Success Rate</text>'
    )

    coords: List[Tuple[float, float, Dict[str, Any]]] = []
    for r in rows:
        eff = max(0.0, min(1.0, safe_float(r.get("efficiency_score"), 0.0)))
        succ = max(0.0, min(1.0, safe_float(r.get("task_success_rate"), 0.0)))
        coords.append((eff, succ, r))

    frontier = _compute_pareto_frontier(coords)
    if len(frontier) >= 2:
        poly_pts = " ".join(
            f"{pad_l + fx * plot_w:.1f},{pad_t + (1.0 - fy) * plot_h:.1f}"
            for fx, fy in frontier
        )
        parts.append(
            f'  <polyline points="{poly_pts}" fill="none" stroke="{_esc(pal["gold"])}" stroke-width="2" stroke-dasharray="6,4" opacity="0.75" />'
        )

    placed_labels: List[Tuple[float, float]] = []
    for idx, (eff, succ, r) in enumerate(coords):
        px = pad_l + eff * plot_w
        py = pad_t + (1.0 - succ) * plot_h
        is_top = idx == 0
        color = pal["gold"] if is_top else series_colors[((idx - 1) % (len(series_colors) - 1)) + 1]

        ci = _parse_ci(r.get("task_success_ci95"))
        if ci is not None:
            y_low = pad_t + (1.0 - max(0.0, min(1.0, ci[0]))) * plot_h
            y_high = pad_t + (1.0 - max(0.0, min(1.0, ci[1]))) * plot_h
            if abs(y_high - y_low) > 1.0:
                parts.append(
                    f'  <line x1="{px:.1f}" y1="{y_low:.1f}" x2="{px:.1f}" y2="{y_high:.1f}" stroke="{_esc(color)}" stroke-width="1.5" opacity="0.65" />'
                )

        lx = px + 12
        anchor = "start"
        if px > pad_l + plot_w - 110:
            lx = px - 12
            anchor = "end"
        ly = py + 4
        for prev_x, prev_y in placed_labels:
            if abs(prev_x - lx) < 140 and abs(prev_y - ly) < 16:
                ly = prev_y - 16 if py > pad_t + plot_h / 2 else prev_y + 16
        ly = max(pad_t + 14, min(pad_t + plot_h - 6, ly))
        placed_labels.append((lx, ly))

        mid = _truncate(str(r.get("model_id", "model")), 26)
        parts.append(
            f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="{7 if is_top else 5.5}" fill="{_esc(color)}" stroke="{_esc(pal["bg"])}" stroke-width="2" />'
        )
        parts.append(
            f'  <text x="{lx:.1f}" y="{ly:.1f}" fill="{_esc(pal["text"] if is_top else pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" font-weight="{700 if is_top else 400}" text-anchor="{anchor}">{_esc(mid)}</text>'
        )

    sb_x = pad_l + plot_w + 26
    parts.append(
        f'  <text x="{sb_x}" y="{pad_t + 6}" fill="{_esc(pal["gold"])}" font-family="{_esc(pal["font_mono"])}" font-size="10" font-weight="700" letter-spacing="0.08em">RANKED BY REWARD</text>'
    )
    for idx, (_, _, r) in enumerate(coords[:8]):
        ry = pad_t + 28 + idx * 42
        mid = _truncate(str(r.get("model_id", "model")), 22)
        rew = safe_float(r.get("total_reward"), 0.0)
        cost = r.get("avg_cost", "-")
        dot_color = pal["gold"] if idx == 0 else series_colors[((idx - 1) % (len(series_colors) - 1)) + 1]
        parts.append(f'  <circle cx="{sb_x + 5}" cy="{ry - 3}" r="4" fill="{_esc(dot_color)}" />')
        parts.append(
            f'  <text x="{sb_x + 15}" y="{ry}" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="10.5">{_esc(mid)}</text>'
        )
        parts.append(
            f'  <text x="{sb_x + 15}" y="{ry + 14}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="9.5">rew={rew:.3f}  cost={_esc(str(cost))}</text>'
        )

    parts.append(
        f'  <text x="{W - 38}" y="{H - 32}" fill="{_esc(pal["gold_dim"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" font-weight="700" letter-spacing="0.14em" text-anchor="end">{_esc(pal["watermark"].upper())}</text>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def _select_comparison_pair(rows: List[Dict[str, Any]]) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Pick `(reference, top_policy)` separating real evaluated policies from oracle ceilings."""
    ref, best, oracle = select_summary_entries(rows)
    if best is not None:
        return ref, best
    return None, oracle


def render_comparison_diff_svg(
    entries: List[Dict[str, Any]],
    slug: str,
    split: str,
    palette: Dict[str, str],
) -> str:
    """Render a 960x540 Reference-vs-Top metric comparison card strictly for `split`."""
    pal = _sanitize_palette(palette)
    W, H = 960, 540
    rows = [r for r in entries if str(r.get("split", "public_eval")) == split]
    ref, best = _select_comparison_pair(rows)

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Metric comparison card for {_esc(slug)}">',
        f'  <rect width="{W}" height="{H}" fill="{_esc(pal["bg"])}" />',
        f'  <rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="12" fill="{_esc(pal["panel"])}" stroke="{_esc(pal["border"])}" stroke-width="1" />',
        f'  <rect x="44" y="42" width="4" height="28" rx="2" fill="{_esc(pal["gold"])}" />',
        f'  <text x="58" y="54" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_sans"])}" font-size="18" font-weight="700">{_esc(slug)}: Reference vs. Top Verified Policy</text>',
        f'  <text x="58" y="72" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11">split={_esc(split)}  |  deterministic state verifier metrics</text>',
    ]

    if best is None:
        parts.append(
            f'  <text x="{W / 2:.1f}" y="{H / 2:.1f}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="14" text-anchor="middle">No evaluation rows found for split={_esc(split)}.</text>'
        )
        parts.append(
            f'  <text x="{W - 38}" y="{H - 32}" fill="{_esc(pal["gold_dim"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" font-weight="700" letter-spacing="0.14em" text-anchor="end">{_esc(pal["watermark"].upper())}</text>'
        )
        parts.append("</svg>\n")
        return "\n".join(parts)

    best_label = _truncate(str(best.get("label") or best.get("model_id")), 36)
    if ref is not None:
        ref_label = _truncate(str(ref.get("label") or ref.get("model_id")), 36)
        parts.append(f'  <rect x="58" y="92" width="12" height="12" rx="2" fill="{_esc(pal["steel"])}" />')
        parts.append(
            f'  <text x="78" y="102" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11.5">Reference: {_esc(ref_label)}</text>'
        )
        parts.append(f'  <rect x="490" y="92" width="12" height="12" rx="2" fill="{_esc(pal["gold"])}" />')
        parts.append(
            f'  <text x="510" y="102" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="11.5" font-weight="700">Top: {_esc(best_label)}</text>'
        )
    else:
        parts.append(f'  <rect x="58" y="92" width="12" height="12" rx="2" fill="{_esc(pal["gold"])}" />')
        parts.append(
            f'  <text x="78" y="102" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="11.5" font-weight="700">Evaluated Policy: {_esc(best_label)} (single entry, no reference diff)</text>'
        )

    metrics = [
        ("Total Reward", "total_reward", False),
        ("Task Success Rate", "task_success_rate", True),
        ("Policy Compliance", "policy_compliance", True),
        ("Efficiency Score", "efficiency_score", True),
    ]

    bar_x = 240
    bar_max_w = 540
    start_y = 148
    row_gap = 74

    for idx, (label, key, as_pct) in enumerate(metrics):
        y = start_y + idx * row_gap
        best_raw = safe_float(best.get(key), 0.0)
        best_fill = max(0.0, min(1.0, best_raw))
        best_txt = f"{best_raw * 100:.1f}%" if as_pct else f"{best_raw:.3f}"

        parts.append(
            f'  <text x="58" y="{y + 18}" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_sans"])}" font-size="13" font-weight="600">{_esc(label)}</text>'
        )

        if ref is not None:
            ref_raw = safe_float(ref.get(key), 0.0)
            ref_fill = max(0.0, min(1.0, ref_raw))
            ref_txt = f"{ref_raw * 100:.1f}%" if as_pct else f"{ref_raw:.3f}"
            delta = best_raw - ref_raw
            delta_txt = (
                f"+{delta * 100:.1f}pp" if (as_pct and delta >= 0) else
                f"{delta * 100:.1f}pp" if as_pct else
                f"{delta:+.3f}"
            )
            parts.append(
                f'  <rect x="{bar_x}" y="{y}" width="{bar_max_w}" height="14" rx="4" fill="{_esc(pal["panel_alt"])}" />'
            )
            parts.append(
                f'  <rect x="{bar_x}" y="{y + 20}" width="{bar_max_w}" height="16" rx="4" fill="{_esc(pal["panel_alt"])}" />'
            )
            parts.append(
                f'  <rect x="{bar_x}" y="{y}" width="{max(2.0, ref_fill * bar_max_w):.1f}" height="14" rx="4" fill="{_esc(pal["steel"])}" opacity="0.85" />'
            )
            parts.append(
                f'  <rect x="{bar_x}" y="{y + 20}" width="{max(2.0, best_fill * bar_max_w):.1f}" height="16" rx="4" fill="{_esc(pal["gold"])}" />'
            )
            parts.append(
                f'  <text x="{bar_x + bar_max_w + 14}" y="{y + 11}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11">{_esc(ref_txt)}</text>'
            )
            parts.append(
                f'  <text x="{bar_x + bar_max_w + 14}" y="{y + 32}" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="12" font-weight="700">{_esc(best_txt)} <tspan fill="{_esc(pal["success"] if delta >= 0 else pal["danger"])}">({_esc(delta_txt)})</tspan></text>'
            )
        else:
            parts.append(
                f'  <rect x="{bar_x}" y="{y + 10}" width="{bar_max_w}" height="18" rx="4" fill="{_esc(pal["panel_alt"])}" />'
            )
            parts.append(
                f'  <rect x="{bar_x}" y="{y + 10}" width="{max(2.0, best_fill * bar_max_w):.1f}" height="18" rx="4" fill="{_esc(pal["gold"])}" />'
            )
            parts.append(
                f'  <text x="{bar_x + bar_max_w + 14}" y="{y + 23}" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="12" font-weight="700">{_esc(best_txt)}</text>'
            )

    strip_y = 446
    parts.append(
        f'  <rect x="44" y="{strip_y}" width="{W - 88}" height="46" rx="8" fill="{_esc(pal["panel_alt"])}" stroke="{_esc(pal["border"])}" />'
    )
    best_steps = best.get("avg_steps", "-")
    best_cost = best.get("avg_cost", "-")
    if ref is not None:
        ref_steps = ref.get("avg_steps", "-")
        ref_cost = ref.get("avg_cost", "-")
        strip_txt = f'Avg Steps: <tspan fill="{_esc(pal["text"])}">{_esc(str(ref_steps))} -&gt; {_esc(str(best_steps))}</tspan>    |    Avg Tool Cost: <tspan fill="{_esc(pal["text"])}">{_esc(str(ref_cost))} -&gt; {_esc(str(best_cost))}</tspan>'
    else:
        strip_txt = f'Avg Steps: <tspan fill="{_esc(pal["text"])}">{_esc(str(best_steps))}</tspan>    |    Avg Tool Cost: <tspan fill="{_esc(pal["text"])}">{_esc(str(best_cost))}</tspan>'
    parts.append(
        f'  <text x="64" y="{strip_y + 28}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11.5">{strip_txt}</text>'
    )
    parts.append(
        f'  <text x="{W - 60}" y="{strip_y + 28}" fill="{_esc(pal["gold_dim"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" font-weight="700" letter-spacing="0.14em" text-anchor="end">{_esc(pal["watermark"].upper())}</text>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def render_difficulty_svg(
    entries: List[Dict[str, Any]],
    slug: str,
    split: str,
    palette: Dict[str, str],
) -> Optional[str]:
    """Render a 960x480 difficulty breakdown SVG if any entry in `split` exposes `by_difficulty`."""
    pal = _sanitize_palette(palette)
    rows = [r for r in entries if str(r.get("split", "public_eval")) == split and isinstance(r.get("by_difficulty"), dict)]
    if not rows:
        return None
    top = sorted(rows, key=lambda r: (-safe_float(r.get("total_reward"), 0.0), str(r.get("model_id", ""))))[0]
    by_diff: Dict[str, Dict[str, Any]] = top["by_difficulty"]
    tiers = list(by_diff.keys())
    if not tiers:
        return None

    W, H = 960, 480
    pad_l, pad_r, pad_t, pad_b = 86, 56, 114, 86
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Difficulty breakdown for {_esc(slug)}">',
        f'  <rect width="{W}" height="{H}" fill="{_esc(pal["bg"])}" />',
        f'  <rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="12" fill="{_esc(pal["panel"])}" stroke="{_esc(pal["border"])}" stroke-width="1" />',
        f'  <rect x="44" y="42" width="4" height="28" rx="2" fill="{_esc(pal["gold"])}" />',
        f'  <text x="58" y="54" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_sans"])}" font-size="18" font-weight="700">{_esc(slug)}: Difficulty Tier Breakdown</text>',
        f'  <text x="58" y="72" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11">model={_esc(str(top.get("model_id", "")))}  |  split={_esc(split)}  |  normalized 0.0-1.0 scale</text>',
        # Legend
        f'  <rect x="58" y="86" width="12" height="12" rx="2" fill="{_esc(pal["gold"])}" />',
        f'  <text x="76" y="96" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="11">Task Success Rate</text>',
        f'  <rect x="230" y="86" width="12" height="12" rx="2" fill="{_esc(pal["steel"])}" />',
        f'  <text x="248" y="96" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11">Total Reward</text>',
    ]

    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = pad_t + (1.0 - frac) * plot_h
        if frac > 0.0:
            parts.append(
                f'  <line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l + plot_w}" y2="{gy:.1f}" stroke="{_esc(pal["grid"])}" stroke-dasharray="3,4" />'
            )
        parts.append(
            f'  <text x="{pad_l - 12}" y="{gy + 4:.1f}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" text-anchor="end">{frac:.2f}</text>'
        )

    slot_w = plot_w / max(1, len(tiers))
    bar_w = min(46.0, slot_w * 0.28)
    for idx, tier in enumerate(tiers):
        m = by_diff[tier] if isinstance(by_diff[tier], dict) else {}
        cx = pad_l + (idx + 0.5) * slot_w
        succ_raw = safe_float(m.get("task_success_rate"), 0.0)
        rew_raw = safe_float(m.get("total_reward"), 0.0)
        h_succ = max(0.0, min(1.0, succ_raw)) * plot_h
        h_rew = max(0.0, min(1.0, rew_raw)) * plot_h

        sx = cx - bar_w - 3
        rx = cx + 3
        sy = pad_t + plot_h - h_succ
        ry = pad_t + plot_h - h_rew

        parts.append(
            f'  <rect x="{sx:.1f}" y="{sy:.1f}" width="{bar_w:.1f}" height="{max(2.0, h_succ):.1f}" rx="4" fill="{_esc(pal["gold"])}" />'
        )
        parts.append(
            f'  <text x="{sx + bar_w / 2:.1f}" y="{max(pad_t + 10, sy - 6):.1f}" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="9.5" text-anchor="middle">{succ_raw * 100:.0f}%</text>'
        )
        parts.append(
            f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{bar_w:.1f}" height="{max(2.0, h_rew):.1f}" rx="4" fill="{_esc(pal["steel"])}" />'
        )
        parts.append(
            f'  <text x="{rx + bar_w / 2:.1f}" y="{max(pad_t + 10, ry - 6):.1f}" fill="{_esc(pal["muted"])}" font-family="{_esc(pal["font_mono"])}" font-size="9.5" text-anchor="middle">{rew_raw:.2f}</text>'
        )
        parts.append(
            f'  <text x="{cx:.1f}" y="{pad_t + plot_h + 22}" fill="{_esc(pal["text"])}" font-family="{_esc(pal["font_mono"])}" font-size="11.5" text-anchor="middle">{_esc(tier)}</text>'
        )

    parts.append(
        f'  <text x="{W - 38}" y="{H - 30}" fill="{_esc(pal["gold_dim"])}" font-family="{_esc(pal["font_mono"])}" font-size="11" font-weight="700" letter-spacing="0.14em" text-anchor="end">{_esc(pal["watermark"].upper())}</text>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def render_product_charts(
    repo_root: Path,
    slug: str,
    out_dir: Path,
    split: Optional[str] = None,
    check_only: bool = False,
) -> Tuple[List[Path], bool]:
    """Render Lydius SVG charts for `slug` into `out_dir`; detects and prunes stale SVGs."""
    palette = load_visual_signature(repo_root)
    entries = load_product_eval_entries(repo_root, slug)
    available_splits = sorted({str(e.get("split", "public_eval")) for e in entries})
    chosen_split = split or ("public_eval" if "public_eval" in available_splits else (available_splits[0] if available_splits else "public_eval"))

    rendered: Dict[Path, str] = {
        out_dir / "pareto.svg": render_pareto_svg(entries, slug, chosen_split, palette),
        out_dir / "comparison_diff.svg": render_comparison_diff_svg(entries, slug, chosen_split, palette),
    }
    diff_svg = render_difficulty_svg(entries, slug, chosen_split, palette)
    if diff_svg is not None:
        rendered[out_dir / "difficulty.svg"] = diff_svg

    drifted = False
    expected_names = {p.name for p in rendered}
    # Prune ONLY managed chart filenames that are no longer emitted; never delete unrelated SVGs.
    if out_dir.is_dir():
        for existing_svg in sorted(out_dir.glob("*.svg")):
            if existing_svg.name in MANAGED_CHART_FILENAMES and existing_svg.name not in expected_names:
                drifted = True
                if not check_only:
                    existing_svg.unlink()

    for path, content in rendered.items():
        existing = path.read_text(encoding="utf-8") if path.is_file() else ""
        if existing != content:
            drifted = True
            if not check_only:
                atomic_write_text(path, content)
    return list(rendered.keys()), drifted
