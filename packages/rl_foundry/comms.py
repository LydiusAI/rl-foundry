"""Automated Comms Pack generator for Lydius (`foundry build-comms <slug>`).

Builds ready-to-review channel drafts in `comms/queue/YYYY-MM-DD-<slug>/` strictly
grounded in verified `evals/*.json` numbers, respecting X (<=280 char) and HN (<=80 char)
limits, separating oracle ceilings from evaluated policies, and linting against
`.agents/rules/editorial-voice.md` BEFORE writing any files to disk.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from .charts import (
    is_heuristic_baseline,
    load_product_eval_entries,
    render_product_charts,
    safe_float,
    select_summary_entries,
)
from .hygiene import lint_editorial_voice
from .registry import atomic_write_text

_SAFE_STAMP_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
X_MAX_CHARS = 280
HN_TITLE_MAX_CHARS = 80


def _fmt_pct(val: Any) -> str:
    return f"{safe_float(val, 0.0) * 100:.1f}%"


def _fmt_num(val: Any, digits: int = 3) -> str:
    return f"{safe_float(val, 0.0):.{digits}f}"


def _clean_link(url: Any, fallback: str) -> str:
    raw = str(url or "").strip()
    if not raw or "example.org" in raw or "your-org" in raw:
        return fallback
    return raw


def _fit_text(text: str, max_chars: int) -> str:
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 1].rstrip() + "…"


def _build_hn_title(name: str) -> str:
    full = f"Show HN: {name} – Deterministic RL env & 8-point verifier audit"
    if len(full) <= HN_TITLE_MAX_CHARS:
        return full
    short = f"Show HN: {name} – Deterministic RL env & verifier audit"
    return _fit_text(short, HN_TITLE_MAX_CHARS)


def build_comms_pack(
    repo_root: Path,
    slug: str,
    out_dir: Optional[Path] = None,
    split: Optional[str] = None,
    date_tag: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a verified, AI-tell-free Comms Pack + Lydius SVG charts for `slug`."""
    brand = json.loads((repo_root / "config" / "brand.json").read_text(encoding="utf-8"))
    manifest_path = repo_root / "products" / slug / "product.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Product manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    entries = load_product_eval_entries(repo_root, slug)
    if not entries:
        raise ValueError(f"No evaluation JSON entries found for product '{slug}'. Run eval before build-comms.")

    splits = sorted({str(e.get("split", "public_eval")) for e in entries})
    primary_split = split or ("public_eval" if "public_eval" in splits else splits[0])
    primary_rows = [e for e in entries if str(e.get("split", "public_eval")) == primary_split]
    if not primary_rows:
        raise ValueError(
            f"Requested split '{primary_split}' has no eval entries for '{slug}' (available: {splits})."
        )
    ood_splits = sorted({str(e.get("split", "")) for e in entries if str(e.get("split", "")).startswith("ood") and e.get("split") != primary_split})
    preferred_ood = next((cand for cand in ("ood_structural", "ood_isomorphic", "ood_transfer") if cand in ood_splits), ood_splits[0] if ood_splits else "")
    ood_rows = [e for e in entries if str(e.get("split", "")) == preferred_ood] if preferred_ood else []

    ref, best, oracle = select_summary_entries(primary_rows)
    ood_ref, ood_best, ood_oracle = select_summary_entries(ood_rows) if ood_rows else (None, None, None)

    stamp = date_tag or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if not _SAFE_STAMP_RE.match(stamp):
        raise ValueError(f"Invalid --date stamp '{stamp}'. Use only letters, digits, hyphens, or underscores.")
    target_dir = out_dir if out_dir is not None else (repo_root / "comms" / "queue" / f"{stamp}-{slug}")

    studio = str(brand.get("studio_name", "Lydius"))
    legal = str(brand.get("legal_entity", "SD TECH S.r.l."))
    location = str(brand.get("location", "Rome, Italy (EU)"))
    channels = brand.get("channels") if isinstance(brand.get("channels"), dict) else {}
    site_url = _clean_link(brand.get("website_url"), "<SITE_URL>")
    github_url = _clean_link(
        manifest.get("links", {}).get("github") or channels.get("github") or brand.get("github_org"),
        "<GITHUB_URL>",
    )
    hf_url = _clean_link(
        manifest.get("links", {}).get("huggingface_model")
        or manifest.get("links", {}).get("huggingface_dataset")
        or channels.get("huggingface")
        or brand.get("huggingface_org"),
        "<HF_URL>",
    )
    contact_email = _clean_link(brand.get("contact_email"), "<CONTACT_EMAIL>")

    name = str(manifest.get("name", slug))
    version = str(manifest.get("version", "0.1.0"))
    summary = str(manifest.get("summary", ""))
    license_code = str(manifest.get("license_code", "Apache-2.0"))
    license_data = str(manifest.get("license_data", "CC-BY-4.0"))
    ep_vals = sorted({int(e["episodes"]) for e in primary_rows if isinstance(e.get("episodes"), (int, float)) and int(e["episodes"]) > 0})
    episodes = (str(ep_vals[0]) if len(ep_vals) == 1 else f"{ep_vals[0]}-{ep_vals[-1]}") if ep_vals else "?"

    if best is None and oracle is None:
        raise ValueError(f"No usable evaluation rows found for '{slug}' on split '{primary_split}'.")

    # Classify whether we have real evaluated models or only pre-training heuristic baselines + oracle ceiling
    non_oracle_count = sum(1 for r in primary_rows if r is not oracle)
    heuristics_only = best is not None and is_heuristic_baseline(best)

    oracle_clause = (
        f"Oracle upper bound: reward {_fmt_num(oracle.get('total_reward'), 4)} "
        f"(avg cost {oracle.get('avg_cost', '-')})."
        if oracle is not None
        else ""
    )

    if best is not None:
        best_id = str(best.get("model_id", "unknown"))
        best_rew = _fmt_num(best.get("total_reward"), 4)
        best_succ = _fmt_pct(best.get("task_success_rate"))
        best_pol = _fmt_pct(best.get("policy_compliance"))
        best_eff = _fmt_pct(best.get("efficiency_score"))
        best_steps = str(best.get("avg_steps", "-"))
        best_cost = str(best.get("avg_cost", "-"))
        best_kind = "Top heuristic baseline" if heuristics_only else "Top evaluated model"
    else:
        best_id = best_rew = best_succ = best_pol = best_eff = best_steps = best_cost = "-"
        best_kind = "Evaluated policy"

    if best is not None and ref is not None:
        ref_id = str(ref.get("model_id", "unknown"))
        ref_rew = _fmt_num(ref.get("total_reward"), 4)
        ref_succ = _fmt_pct(ref.get("task_success_rate"))
        ref_pol = _fmt_pct(ref.get("policy_compliance"))
        ref_steps = str(ref.get("avg_steps", "-"))
        ref_cost = str(ref.get("avg_cost", "-"))
        hn_score_sentence = (
            f"On `{primary_split}` (N={episodes}), `{ref_id}` scores {ref_rew} total reward "
            f"({ref_succ} success, avg cost {ref_cost}) vs. `{best_id}` at {best_rew} "
            f"({best_succ} success, {best_pol} policy, avg cost {best_cost})."
        )
        li_score_block = (
            f"-> Reference (`{ref_id}`): {ref_succ} success, {ref_pol} policy, avg {ref_steps} steps, avg cost {ref_cost}.\n"
            f"-> {best_kind} (`{best_id}`): {best_succ} success, {best_pol} policy, {best_eff} efficiency, avg cost {best_cost}."
        )
    elif best is not None:
        hn_score_sentence = (
            f"On `{primary_split}` (N={episodes}), `{best_id}` scores {best_rew} total reward "
            f"({best_succ} success, {best_pol} policy, avg cost {best_cost})."
        )
        li_score_block = (
            f"-> {best_kind} (`{best_id}`): {best_succ} success, {best_pol} policy, "
            f"{best_eff} efficiency, avg {best_steps} steps, avg cost {best_cost}."
        )
    else:
        hn_score_sentence = f"On `{primary_split}` (N={episodes}), only the deterministic oracle ceiling has been recorded so far."
        li_score_block = f"-> {oracle_clause}"

    if oracle_clause and best is not None:
        hn_score_sentence = f"{hn_score_sentence} {oracle_clause}"
        li_score_block = f"{li_score_block}\n-> {oracle_clause} (theoretical ceiling, not a trained model)."

    ood_note = ""
    if ood_best is not None:
        ood_split_name = str(ood_best.get("split", "ood"))
        ood_ep = ood_best.get("episodes", "?")
        ood_note = (
            f"On held-out `{ood_split_name}` (N={ood_ep}), `{ood_best.get('model_id')}` scores "
            f"reward={_fmt_num(ood_best.get('total_reward'), 4)} "
            f"(success={_fmt_pct(ood_best.get('task_success_rate'))}, "
            f"policy={_fmt_pct(ood_best.get('policy_compliance'))})."
        )
        if ood_ref is not None:
            ood_note += (
                f" Reference `{ood_ref.get('model_id')}` scores "
                f"reward={_fmt_num(ood_ref.get('total_reward'), 4)}."
            )
        if ood_oracle is not None:
            ood_note += f" Oracle ceiling: {_fmt_num(ood_oracle.get('total_reward'), 4)}."
    elif ood_oracle is not None:
        ood_split_name = str(ood_oracle.get("split", "ood"))
        ood_note = f"Held-out `{ood_split_name}` oracle ceiling verified at {_fmt_num(ood_oracle.get('total_reward'), 4)}."

    # Build 4 compact X posts strictly <= 280 chars each
    if best is not None and ref is not None:
        p1_core = (
            f"{slug} v{version} ({primary_split}, N={episodes}):\n"
            f"- {ref_id}: rew {ref_rew}, succ {ref_succ}\n"
            f"- {best_id}: rew {best_rew}, succ {best_succ}, pol {best_pol}\n"
            + (f"- Oracle ceiling: {_fmt_num(oracle.get('total_reward'), 2)}\n" if oracle is not None else "")
            + f"Code ({license_code}): {github_url}"
        )
    elif best is not None:
        p1_core = (
            f"{slug} v{version} ({primary_split}, N={episodes}):\n"
            f"- {best_id}: rew {best_rew}, succ {best_succ}, pol {best_pol}\n"
            + (f"- Oracle ceiling: {_fmt_num(oracle.get('total_reward'), 2)}\n" if oracle is not None else "")
            + f"Code ({license_code}): {github_url}"
        )
    else:
        p1_core = f"{slug} v{version} ({primary_split}, N={episodes}): {oracle_clause}\nCode ({license_code}): {github_url}"

    x_post_1 = _fit_text(p1_core, X_MAX_CHARS)
    x_post_2 = _fit_text(
        f"Scope: {_fit_text(summary, 165)}\n\n"
        f"Scored by a deterministic state verifier audited across 8 anti-reward-hacking checks.",
        X_MAX_CHARS,
    )
    x_post_3 = _fit_text(
        (
            f"OOD: {ood_best.get('model_id')} rew={_fmt_num(ood_best.get('total_reward'), 4)} "
            f"(succ {_fmt_pct(ood_best.get('task_success_rate'))}) on {ood_best.get('split')}.\n\n"
            if ood_best is not None
            else ""
        )
        + "Limits: local simulator (not live cloud APIs); private holdout seeds stay offline behind SHA-256 commitments.",
        X_MAX_CHARS,
    )
    x_post_4 = _fit_text(
        f"Reproduce with stdlib Python:\n"
        f"python tools/foundry.py validate --product {slug}\n"
        f"python tools/foundry.py eval {slug}\n\n"
        f"Leaderboard & custom scopes: {site_url}",
        X_MAX_CHARS,
    )

    table_lines = [
        "| Model / Policy | Split | Total Reward | Task Success | Policy | Efficiency | Avg Steps | Avg Cost |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in primary_rows:
        tag = " *(ceiling)*" if r is oracle else ""
        table_lines.append(
            f"| `{r.get('model_id')}`{tag} | `{r.get('split')}` | {_fmt_num(r.get('total_reward'), 4)} | "
            f"{_fmt_pct(r.get('task_success_rate'))} | {_fmt_pct(r.get('policy_compliance'))} | "
            f"{_fmt_pct(r.get('efficiency_score'))} | {r.get('avg_steps', '-')} | {r.get('avg_cost', '-')} |"
        )
    metrics_table = "\n".join(table_lines)

    hn_title = _build_hn_title(name)
    pretraining_disclaimer = (
        "\n> Note: Current eval JSONs contain heuristic baselines plus the deterministic oracle ceiling (no trained model checkpoints committed yet).\n"
        if heuristics_only
        else ""
    )

    x_thread = f"""# X Thread Draft: {name} v{version} ({studio})

> Review checklist: verify numbers against `products/{slug}/evals/`, export `charts/pareto.svg` and `charts/comparison_diff.svg` to PNG before uploading (X rejects raw SVG uploads), then post manually from the {studio} account. All posts below fit within the standard 280-character limit.
{pretraining_disclaimer}
## Post 1 (Attach PNG export of `charts/pareto.svg`)
{x_post_1}

## Post 2 (Attach PNG export of `charts/comparison_diff.svg`)
{x_post_2}

## Post 3 (OOD & Limitations)
{x_post_3}

## Post 4 (Reproduce & Links)
{x_post_4}
"""

    reddit_post = f"""# Reddit Draft (`r/LocalLLaMA` / `r/MachineLearning`): {name} v{version}

**Suggested title:** `{name} v{version}: deterministic RL environment & anti-reward-hacking eval harness ({primary_split}, N={episodes})`
{pretraining_disclaimer}
We are a small independent research studio ({studio}, based in Rome) working on deterministic RL environments and verifiable agent benchmarks.

Today we are sharing `{slug}` v{version} ({license_code} code / {license_data} data): {summary}

### Verified numbers (`{primary_split}`, N={episodes}, {non_oracle_count} evaluated polic{'y' if non_oracle_count == 1 else 'ies'})

{metrics_table}

{ood_note}

### Anti-reward-hacking checks included
Before running any training or model comparison, the environment runs an automated 8-point deterministic audit:
- Replay determinism and reset state isolation
- Oracle solvability across sampled eval tasks
- No-op, budget/loop spam, and shortcut-adversary caps
- Zero hash overlap across `train` / `val` / `public_eval` / OOD splits plus canary markers
- Cost sensitivity (+1 extra call strictly lowers reward) and headroom verification

### Reproduce locally (no GPU or heavy ML packages required for eval)
```bash
python tools/foundry.py validate --product {slug}
python tools/foundry.py eval {slug}
```

### Limitations
- Current tool calls run against a deterministic local simulator rather than live cloud infrastructure.
- Local numbers above reflect the eval files committed in `products/{slug}/evals/` (`oracle-upper-bound` is a theoretical ceiling, not a trained model); frontier and post-trained checkpoints are added to the same leaderboard schema as runs complete.

Links:
- Code & harness: {github_url}
- Hugging Face: {hf_url}
- Leaderboard: {site_url}
"""

    hn_post = f"""# Hacker News Draft (`Show HN`): {name} v{version}

**Title:** `{hn_title}`
**URL:** {github_url}
{pretraining_disclaimer}
**First comment (paste right after submitting):**
Hi HN,

We built `{slug}` (v{version}, {license_code}) because evaluating multi-turn agents on static prompts hides two recurring failure modes: reward hacking against weak graders and unnecessary tool-call loops that inflate latency and cost.

`{slug}` runs on pure Python stdlib with a deterministic state verifier and parametric split generation (`train`, `val`, `public_eval`, plus OOD splits with zero content-hash overlap). {hn_score_sentence} {ood_note}

The same verification harness works across model scales (from local 4B-9B checkpoints to larger open or frontier models) and exposes a zero-dependency data/rubric bridge for TRL and `verifiers`-style runtimes.

Known limitations: the environment models constrained tool state deterministically rather than live external services, `oracle-upper-bound` represents a theoretical ceiling rather than a model result, and we publish only aggregated metrics plus SHA-256 commitments for private holdout seeds.

Reproduce locally: `python tools/foundry.py validate --product {slug}` and `python tools/foundry.py eval {slug}`.

Happy to answer technical questions about the verifier design, shortcut adversaries, or split isolation.
"""

    linkedin_post = f"""# LinkedIn Company Page Draft ({studio}): {name} v{version}

> Note: export `charts/pareto.svg` or `charts/comparison_diff.svg` to PNG before attaching on LinkedIn.
{pretraining_disclaimer}
When teams put multi-turn AI agents into production, accuracy alone hides operational cost and policy violations. An agent that solves a task by looping through redundant API calls or ignoring approval guardrails breaks unit economics and compliance.

We released `{name}` v{version} ({license_code}), an open-source deterministic environment and evaluation harness built to measure task success, policy compliance, and tool-cost efficiency together.

From our verified `{primary_split}` run (N={episodes} episodes):
{li_score_block}
{f"-> {ood_note}" if ood_note else ""}

Why this matters for engineering teams:
1. Deterministic state grading catches silent failures and reward shortcuts before deployment.
2. Parametric task generation separates public benchmarks from unseen OOD evaluations.
3. The same verification and post-training stack applies across model scales, whether you run compact 4B-9B self-hosted models or larger private/frontier architectures.

Full code, eval JSONs, and live leaderboard:
- GitHub: {github_url}
- Leaderboard & custom scopes: {site_url}

({studio} is operated by {legal}, {location}.)
"""

    faq_cheat_sheet = f"""# FAQ & Anticipated Technical Objections: {name} v{version}

1. **How do you prevent models from gaming the reward function?**
   Every environment passes an automated 8-point audit (`python tools/foundry.py validate --product {slug}`) testing no-op policies, budget-exhaustion loops, shortcut adversaries (capped at <= 0.30 reward), reset state isolation, and strict +1 call cost sensitivity.

2. **How do you guard against benchmark contamination?**
   Tasks are generated parametrically per split with SHA-256 content-hash overlap checks across `train`, `val`, `public_eval`, and OOD splits, canary strings embedded in task specs, and offline private holdout seeds committed via public SHA-256 hashes.

3. **Does {studio} only work with 4B-9B models?**
   No. Open-source showcases often demonstrate on 4B-9B models for reproducibility and local GGUF accessibility, but our environments, verifiers, benchmarks, and post-training pipelines are model-scale agnostic (4B to 70B+, MoE, or frontier orchestration).

4. **Can this environment plug into TRL or Prime Intellect `verifiers`?**
   Yes. `packages/rl_foundry/adapters.py` provides OpenAI tool schemas, a Gymnasium wrapper, a TRL `GRPOTrainer` reward function, and `VerifiersEnvAdapter`, a zero-dependency data/tool/rubric bridge ready to mount inside a `verifiers` runtime wrapper on GPU/Colab.

5. **Can {studio} build a private environment, benchmark, or custom agentic system for our stack?**
   Yes. Example scopes and request templates are listed on {site_url} (or email {contact_email}). Commercial contracts are executed through {legal} ({location}).
"""

    files_to_write = {
        target_dir / "x_thread.md": x_thread,
        target_dir / "reddit_post.md": reddit_post,
        target_dir / "hn_post.md": hn_post,
        target_dir / "linkedin_post.md": linkedin_post,
        target_dir / "faq_cheat_sheet.md": faq_cheat_sheet,
    }

    # Lint ALL drafts BEFORE writing any files or charts to disk (fail atomically).
    lint_errors: List[str] = []
    for path, content in files_to_write.items():
        hits = lint_editorial_voice(content, path.name)
        if hits:
            lint_errors.extend(f"{path.name}: {h}" for h in hits)
    if lint_errors:
        raise ValueError(f"Generated Comms Pack failed editorial voice lint (no files written): {lint_errors}")

    charts_dir = target_dir / "charts"
    chart_paths, _ = render_product_charts(repo_root, slug, charts_dir, split=primary_split, check_only=False)
    for path, content in files_to_write.items():
        atomic_write_text(path, content)

    return {
        "out_dir": str(target_dir),
        "split": primary_split,
        "x_post_lengths": [len(x_post_1), len(x_post_2), len(x_post_3), len(x_post_4)],
        "hn_title_length": len(hn_title),
        "markdown_files": [str(p) for p in files_to_write.keys()],
        "chart_files": [str(p) for p in chart_paths],
        "lint_passed": True,
    }
