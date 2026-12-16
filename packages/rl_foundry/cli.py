"""Packaged RL Foundry studio CLI (`rl-foundry` / `python tools/foundry.py`)."""

from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional
import zipfile

from .atlas import (
    VALID_DOMAINS,
    VALID_KINDS as ATLAS_VALID_KINDS,
    VALID_PRIORITIES as ATLAS_VALID_PRIORITIES,
    VALID_STAGES as ATLAS_VALID_STAGES,
    VALID_STATUSES as ATLAS_VALID_STATUSES,
    atlas_status_summary,
    build_atlas,
    build_stage_context,
    format_agent_directives_block,
    format_stage_context_block,
    harvest_sources,
    load_all_entries,
    load_atlas_state,
    normalize_and_validate_entry,
    save_atlas_entry,
    save_atlas_state,
    search_atlas,
    triage_atlas_entry,
)
from .audit import audit_environment
from .charts import load_product_eval_entries, render_product_charts, safe_float
from .comms import build_comms_pack
from .hygiene import lint_editorial_voice, scan_paths, scan_repository, validate_brand_config
from .loader import load_entrypoint, load_product_module
from .registry import (
    AUDIT_REQUIRED_STATUSES,
    atomic_write_text,
    discover_products,
    record_cu_run,
    summarize_cu_spend,
    sync_catalog,
    validate_product_manifest,
)
from .storage import StorageManager, resolve_github_token, resolve_hf_token
from .colab_pool import probe_colab_pool


def resolve_repo_root() -> Path:
    env_root = os.environ.get("RL_FOUNDRY_ROOT")
    if env_root:
        return Path(env_root).resolve()
    cwd = Path.cwd().resolve()
    for cand in [cwd, *cwd.parents, Path(__file__).resolve().parents[2]]:
        if (cand / ".foundry-root").is_file():
            return cand
    return Path(__file__).resolve().parents[2]


def _validate_agent_customizations(repo_root: Path) -> List[str]:
    errors: List[str] = []
    agents_dir = repo_root / ".agents"

    hooks_file = agents_dir / "hooks.json"
    if hooks_file.is_file():
        try:
            hooks_cfg = json.loads(hooks_file.read_text(encoding="utf-8"))
            if not isinstance(hooks_cfg, dict):
                errors.append(".agents/hooks.json must be a JSON object")
        except json.JSONDecodeError as exc:
            errors.append(f".agents/hooks.json invalid JSON: {exc}")

    for py_file in (agents_dir / "hooks").glob("*.py") if (agents_dir / "hooks").is_dir() else []:
        try:
            ast.parse(py_file.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            errors.append(f"Hook syntax error in {py_file.name}: {exc}")

    valid_triggers = {"always_on", "model_decision", "glob", "manual"}
    rules_dir = agents_dir / "rules"
    if rules_dir.is_dir():
        for md in rules_dir.glob("*.md"):
            text = md.read_text(encoding="utf-8")
            if not text.startswith("---"):
                errors.append(f"Rule {md.name} missing required YAML frontmatter")
                continue
            parts = text.split("---", 2)
            fm = parts[1] if len(parts) >= 3 else ""
            trig_lines = [ln.split(":", 1)[1].strip() for ln in fm.splitlines() if ln.strip().startswith("trigger:")]
            if not trig_lines:
                errors.append(f"Rule {md.name} missing required 'trigger:' field")
            elif trig_lines[0] not in valid_triggers:
                errors.append(f"Rule {md.name} has invalid trigger '{trig_lines[0]}'")

    skills_dir = agents_dir / "skills"
    if skills_dir.is_dir():
        for skill_md in skills_dir.glob("*/SKILL.md"):
            text = skill_md.read_text(encoding="utf-8")
            if not text.startswith("---") or "description:" not in text.split("---", 2)[1]:
                errors.append(f"Skill {skill_md.parent.name}/SKILL.md missing frontmatter or description")
            if len(text.encode("utf-8")) > 24000:
                errors.append(f"Skill {skill_md.parent.name}/SKILL.md exceeds 24 KB preloaded body limit")

    return errors


def _audit_product(repo_root: Path, prod: Dict[str, Any]) -> List[str]:
    failures: List[str] = []
    slug = prod["slug"]
    kind = prod.get("kind")
    status = prod.get("status")
    eps = prod.get("entrypoints", {})

    has_eps = isinstance(eps, dict) and bool(eps.get("env_module")) and bool(eps.get("generator_module"))
    if not has_eps:
        if kind in ("environment", "benchmark") and status in AUDIT_REQUIRED_STATUSES:
            failures.append(f"AUDIT({slug}): status='{status}' requires env_module & generator_module entrypoints")
        return failures

    env_cls = load_entrypoint(repo_root, slug, eps["env_module"])
    gen_cls = load_entrypoint(repo_root, slug, eps["generator_module"])
    report = audit_environment(env_cls, gen_cls(), sample_count=12)
    for chk in report.checks:
        tag = "PASS" if chk.passed else "FAIL"
        print(f"      [{tag}] {slug}/{chk.name}: {chk.detail}")
        if not chk.passed:
            failures.append(f"AUDIT({slug}/{chk.name}): {chk.detail}")
    return failures


def cmd_new_product(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    slug = args.slug.strip().lower().replace("_", "-")
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in slug):
        print(f"Invalid slug '{slug}'. Use lowercase alphanumeric + hyphens.", file=sys.stderr)
        return 1

    target = repo_root / "products" / slug
    if target.exists():
        print(f"Product '{slug}' already exists at {target}", file=sys.stderr)
        return 1

    brand_path = repo_root / "config" / "brand.json"
    brand_cfg = json.loads(brand_path.read_text(encoding="utf-8")) if brand_path.is_file() else {}
    studio_name = str(brand_cfg.get("studio_name", "Lydius"))
    github_base = str(brand_cfg.get("github_org", "https://github.com/your-org/rl-foundry")).rstrip("/")

    display_name = args.name or slug.replace("-", " ").title()
    summary = args.summary or f"{studio_name} {args.kind}: {slug}."
    template_dir = repo_root / "products" / "_template_env"

    if args.kind in ("environment", "benchmark") and template_dir.is_dir():
        shutil.copytree(template_dir, target)
        for p in target.rglob("*"):
            if p.is_file() and p.suffix in (".py", ".md", ".json", ".txt"):
                txt = p.read_text(encoding="utf-8")
                txt = (
                    txt.replace("__SLUG__", slug)
                    .replace("__NAME__", display_name)
                    .replace("__SUMMARY__", summary)
                    .replace("__KIND__", args.kind)
                    .replace("https://github.com/your-org/rl-foundry", github_base)
                )
                if p.name == "product.json":
                    txt = txt.replace('"rl-foundry"', f'"{studio_name.lower()}"')
                p.write_text(txt, encoding="utf-8")
    else:
        for sub in ("colab", "evals", "tests"):
            (target / sub).mkdir(parents=True)
        manifest = {
            "slug": slug,
            "name": display_name,
            "kind": args.kind,
            "version": "0.1.0",
            "status": "idea",
            "summary": summary,
            "tags": [args.kind, studio_name.lower()],
            "license_code": "Apache-2.0",
            "license_data": "CC-BY-4.0",
            "verifier_type": "deterministic_state",
            "provenance": {
                "clean_room_attested": True,
                "origin": "In-house clean-room authoring",
                "external_datasets_used": [],
                "holdout_commitment_sha256": "pending-private-seed",
            },
            "entrypoints": {},
            "colab": {"recommended_gpu": "T4", "estimated_cu_per_run": 15},
            "links": {
                "github": f"{github_base}/tree/main/products/{slug}",
                "huggingface_dataset": "",
                "huggingface_model": "",
            },
        }
        atomic_write_text(target / "product.json", json.dumps(manifest, indent=2) + "\n")
        atomic_write_text(target / "__init__.py", f'"""{display_name} product package."""\n')
        atomic_write_text(target / "README.md", f"# {display_name} (`{slug}`)\n\n{summary}\n")

    storage = StorageManager(repo_root)
    art_dir = storage.artifacts_dir(slug, create=True)
    sync_catalog(repo_root, check_only=False)
    print(f"[foundry] Created product '{slug}' at {target}")
    print(f"[foundry] Provisioned Drive/artifact folder at {art_dir}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    failures: List[str] = []

    print("[1/4] Checking repository disk hygiene, secrets, NDA blocklist, brand config, and editorial voice...")
    hygiene = scan_repository(repo_root)
    print(f"      files={hygiene.file_count} total_size={hygiene.total_size_mb:.3f} MB")
    for w in hygiene.warnings:
        print(f"      WARNING: {w}")
    for v in hygiene.violations:
        failures.append(f"HYGIENE: {v}")

    print("[2/4] Checking Antigravity rules, skills, and hooks...")
    for err in _validate_agent_customizations(repo_root):
        failures.append(f"AGENTS: {err}")

    print("[3/4] Validating product manifests and catalog sync...")
    products = discover_products(repo_root)
    if args.product:
        products = [p for p in products if p.get("slug") == args.product]
        if not products:
            failures.append(f"Product '{args.product}' not found")

    for prod in products:
        slug = prod.get("slug", "unknown")
        for err in validate_product_manifest(prod):
            failures.append(f"MANIFEST({slug}): {err}")

    _, drifted = sync_catalog(repo_root, check_only=not args.sync)
    if drifted and not args.sync:
        failures.append("CATALOG: registry/catalog.json is out of date. Run `python tools/foundry.py build-site`.")

    print("[4/5] Running 8-point Anti-Reward-Hacking & Headroom audits...")
    for prod in products:
        failures.extend(_audit_product(repo_root, prod))

    print("[5/5] Validating Agent Knowledge Atlas schema & build sync...")
    failures.extend(_validate_atlas(repo_root))

    if failures:
        print("\nVALIDATION FAILED:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    print("\nVALIDATION PASSED: all hygiene, agent customization, manifest, and 8-point RL audit checks green.")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    """Fast git-diff-scoped hygiene + changed-product audit (ideal for pre-commit)."""
    repo_root = resolve_repo_root()
    if not args.changed:
        return cmd_validate(argparse.Namespace(product=None, sync=False))

    proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", "status", "--porcelain", "-uall"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(f"FAST CHECK FAILED: git status exited with {proc.returncode}: {proc.stderr.strip()}", file=sys.stderr)
        return 1
    changed_paths: List[Path] = []
    touched_products: set[str] = set()
    touched_agents = False
    touched_brand = False
    touched_evals = False
    touched_atlas = False
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        rel_str = line[3:].strip().split(" -> ")[-1].strip('"')
        rel_posix = rel_str.replace("\\", "/")
        p = repo_root / rel_str
        if p.is_file():
            changed_paths.append(p)
        parts = Path(rel_str).parts
        if len(parts) >= 2 and parts[0] == "products" and not parts[1].startswith("_"):
            touched_products.add(parts[1])
            if len(parts) >= 3 and parts[2] == "evals":
                touched_evals = True
        if parts and parts[0] == ".agents":
            touched_agents = True
        if rel_posix == "config/brand.json":
            touched_brand = True
        if rel_posix == "config/atlas_sources.json" or (len(parts) >= 2 and parts[0] == "docs" and parts[1] == "atlas"):
            touched_atlas = True

    failures: List[str] = []
    if changed_paths:
        rep = scan_paths(repo_root, changed_paths)
        failures.extend(f"HYGIENE: {v}" for v in rep.violations)
    if touched_brand:
        b_errs, b_warns = validate_brand_config(repo_root, strict_placeholders=False)
        for w in b_warns:
            print(f"  WARNING: {w}")
        failures.extend(f"BRAND: {e}" for e in b_errs)
    if touched_brand or touched_evals:
        # Non-blocking reminder (per parallel-work.md, site regeneration happens post-merge; release-check enforces it).
        if cmd_build_site(argparse.Namespace(check=True)) != 0:
            print(
                "  WARNING: generated site/charts out of sync with brand.json or evals/*.json. "
                "Run `python tools/foundry.py build-site` after merging.",
                file=sys.stderr,
            )
    if touched_agents:
        failures.extend(f"AGENTS: {e}" for e in _validate_agent_customizations(repo_root))
    if touched_atlas:
        failures.extend(_validate_atlas(repo_root))

    if touched_products:
        by_slug = {p["slug"]: p for p in discover_products(repo_root)}
        for slug in sorted(touched_products):
            if slug in by_slug:
                failures.extend(f"MANIFEST({slug}): {e}" for e in validate_product_manifest(by_slug[slug]))
                failures.extend(_audit_product(repo_root, by_slug[slug]))

    if failures:
        print("FAST CHECK FAILED:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print(f"[foundry check --changed] PASS ({len(changed_paths)} changed file(s), {len(touched_products)} product(s)).")
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    """Run studio and product unittest suites in parallel processes."""
    repo_root = resolve_repo_root()
    suites: List[tuple[str, Path]] = []
    if (repo_root / "tests").is_dir():
        suites.append(("studio", repo_root / "tests"))
    for pdir in sorted((repo_root / "products").iterdir()) if (repo_root / "products").is_dir() else []:
        if pdir.is_dir() and not pdir.name.startswith("_") and (pdir / "tests").is_dir():
            suites.append((pdir.name, pdir / "tests"))

    def _run_suite(name: str, folder: Path) -> tuple[str, int, str]:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", str(folder)]
        if args.verbose:
            cmd.append("-v")
        p = subprocess.run(cmd, cwd=str(repo_root), capture_output=True, text=True)
        return name, p.returncode, (p.stdout + p.stderr).strip()

    overall = 0
    with ThreadPoolExecutor(max_workers=max(1, min(4, len(suites)))) as pool:
        futs = [pool.submit(_run_suite, name, folder) for name, folder in suites]
        for fut in as_completed(futs):
            name, code, output = fut.result()
            status = "PASS" if code == 0 else "FAIL"
            print(f"=== TEST SUITE [{status}]: {name} ===")
            print(output)
            if code != 0:
                overall = 1
    return overall


def cmd_eval(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    slug = args.product
    manifest = json.loads((repo_root / "products" / slug / "product.json").read_text(encoding="utf-8"))
    eval_ep = manifest.get("entrypoints", {}).get("eval_runner", "baselines:run_baseline_suite")
    runner = load_entrypoint(repo_root, slug, eval_ep)
    suite = runner(split=args.split, count=args.count)
    out_file = Path(args.output) if args.output else (repo_root / "products" / slug / "evals" / "baseline_eval.json")
    atomic_write_text(out_file, json.dumps(suite, indent=2) + "\n")
    print(f"[foundry] Wrote deterministic eval ({len(suite['entries'])} models) to {out_file}")
    for row in suite["entries"]:
        print(
            f"  - {row['model_id']:28s} reward={row['total_reward']:.4f} "
            f"success={row['task_success_rate']:.2%} policy={row['policy_compliance']:.2%} "
            f"eff={row['efficiency_score']:.2%} steps={row['avg_steps']} cost={row['avg_cost']}"
        )
    return 0


def cmd_build_site(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    catalog, cat_drifted = sync_catalog(repo_root, check_only=args.check)
    brand = json.loads((repo_root / "config" / "brand.json").read_text(encoding="utf-8"))
    cu_summary = summarize_cu_spend(repo_root)

    leaderboard_entries: List[Dict[str, Any]] = []
    for prod in catalog["products"]:
        leaderboard_entries.extend(load_product_eval_entries(repo_root, prod["slug"], warn_duplicates=True))

    # Sort deterministically by (product_slug, split, -total_reward, model_id)
    leaderboard_entries.sort(
        key=lambda r: (
            str(r.get("product_slug", "")),
            str(r.get("split", "public_eval")),
            -safe_float(r.get("total_reward"), 0.0),
            str(r.get("model_id", "")),
        )
    )
    leaderboard = {
        "schema_version": 1,
        "entry_count": len(leaderboard_entries),
        "entries": leaderboard_entries,
    }
    data_dir = repo_root / "site" / "data"
    charts_root = data_dir / "charts"
    charts_manifest: Dict[str, Dict[str, str]] = {}
    real_world_suites: Dict[str, Any] = {}
    gguf_parity_suites: Dict[str, Any] = {}
    eval_meta_suites: Dict[str, Any] = {}
    chart_drifted: List[str] = []
    active_chart_slugs: set[str] = set()
    for prod in catalog["products"]:
        slug = prod["slug"]
        evals_dir = repo_root / prod["path"] / "evals"
        has_evals = evals_dir.is_dir() and any(not f.name.startswith(".") for f in evals_dir.glob("*.json"))
        if has_evals:
            active_chart_slugs.add(slug)
            out_chart_dir = charts_root / slug
            chart_paths, c_drift = render_product_charts(
                repo_root, slug, out_chart_dir, split=None, check_only=args.check
            )
            if c_drift:
                chart_drifted.append(f"site/data/charts/{slug}")
            charts_manifest[slug] = {
                p.stem: f"data/charts/{slug}/{p.name}" for p in chart_paths
            }
            rw_path = evals_dir / "real_world_usability_eval.json"
            if rw_path.is_file():
                rw_raw = json.loads(rw_path.read_text(encoding="utf-8"))
                if isinstance(rw_raw, dict):
                    rw_compact = {k: v for k, v in rw_raw.items() if k != "paired_vectors"}
                    if isinstance(rw_compact.get("arms"), list):
                        rw_compact["arms"] = [
                            {ak: av for ak, av in arm.items() if ak != "paired_vectors"}
                            if isinstance(arm, dict) else arm
                            for arm in rw_compact["arms"]
                        ]
                    real_world_suites[slug] = rw_compact
            gguf_path = evals_dir / "gguf_parity_eval.json"
            if gguf_path.is_file():
                gguf_raw = json.loads(gguf_path.read_text(encoding="utf-8"))
                if isinstance(gguf_raw, dict):
                    gguf_parity_suites[slug] = gguf_raw
            colab_path = evals_dir / "colab_eval.json"
            colab_raw = json.loads(colab_path.read_text(encoding="utf-8")) if colab_path.is_file() else None
            if slug not in gguf_parity_suites and isinstance(colab_raw, dict) and isinstance(colab_raw.get("gguf_export"), dict):
                gguf_parity_suites[slug] = colab_raw["gguf_export"]
            meta_obj: Dict[str, Any] = {}
            if isinstance(colab_raw, dict):
                for mk in ("non_degradation_gates", "gguf_export", "training_runs_summary"):
                    if mk in colab_raw:
                        meta_obj[mk] = colab_raw[mk]
            lb_meta_path = evals_dir / "leaderboard_eval.json"
            if lb_meta_path.is_file():
                lb_raw = json.loads(lb_meta_path.read_text(encoding="utf-8"))
                if isinstance(lb_raw, dict):
                    for mk in (
                        "contamination_audit",
                        "pairwise_hypothesis_tests",
                        "ablation_progression_9b",
                        "ablation_progression_4b_ood_cleanroom",
                    ):
                        if mk in lb_raw:
                            meta_obj[mk] = lb_raw[mk]
            ab_path = evals_dir / "ablation_stats.json"
            if ab_path.is_file():
                ab_raw = json.loads(ab_path.read_text(encoding="utf-8"))
                if isinstance(ab_raw, dict):
                    for mk in (
                        "strict_rollout_budget_per_run",
                        "seeds",
                        "arms",
                        "arm_aggregates",
                        "pairwise_hypothesis_tests",
                        "training_summaries",
                    ):
                        if mk in ab_raw:
                            meta_obj[mk] = ab_raw[mk]
            ho_path = evals_dir / "holdout_summary.json"
            if ho_path.is_file():
                ho_raw = json.loads(ho_path.read_text(encoding="utf-8"))
                if isinstance(ho_raw, dict):
                    for mk in (
                        "holdout_commitment_sha256",
                        "composite_holdout_commitment_sha256",
                        "before_after_delta",
                        "before_after_delta_4b",
                        "before_after_delta_9b_ood",
                        "before_after_delta_4b_ood",
                    ):
                        if mk in ho_raw:
                            meta_obj[mk] = ho_raw[mk]
            fr_path = evals_dir / "frontier_eval.json"
            if fr_path.is_file():
                fr_raw = json.loads(fr_path.read_text(encoding="utf-8"))
                if isinstance(fr_raw, dict):
                    for mk in ("list_price_equivalent_usd", "cli_failover_events", "skipped_models"):
                        if mk in fr_raw:
                            meta_obj[mk] = fr_raw[mk]
            if meta_obj:
                eval_meta_suites[slug] = meta_obj

    if charts_root.is_dir():
        for child in sorted(charts_root.iterdir()):
            if child.is_dir() and child.name not in active_chart_slugs:
                chart_drifted.append(f"site/data/charts/{child.name} (orphaned)")
                if not args.check:
                    shutil.rmtree(child)

    bundle_payload = {
        "brand": brand,
        "catalog": catalog,
        "leaderboard": leaderboard,
        "cu_summary": cu_summary,
        "charts": charts_manifest,
        "real_world_usability": real_world_suites,
        "gguf_parity": gguf_parity_suites,
        "eval_meta": eval_meta_suites,
    }

    targets = {
        data_dir / "catalog.json": json.dumps(catalog, indent=2) + "\n",
        data_dir / "leaderboard.json": json.dumps(leaderboard, indent=2) + "\n",
        data_dir / "bundle.js": "window.__RL_FOUNDRY_DATA__ = " + json.dumps(bundle_payload, indent=2) + ";\n",
    }

    if args.check:
        drifted = [str(p.relative_to(repo_root)) for p, txt in targets.items() if not p.is_file() or p.read_text(encoding="utf-8") != txt]
        if cat_drifted:
            drifted.append("registry/catalog.json")
        drifted.extend(chart_drifted)
        if drifted:
            print(f"[foundry build-site --check] DRIFT detected in: {drifted}", file=sys.stderr)
            return 1
        print("[foundry build-site --check] PASS: generated site, charts & catalog files are up to date.")
        return 0

    for p, txt in targets.items():
        atomic_write_text(p, txt)
    print(f"[foundry] Built site data & charts: {catalog['product_count']} product(s), {leaderboard['entry_count']} leaderboard row(s), {len(charts_manifest)} chart set(s).")
    return 0


def cmd_render_charts(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    slug = args.product
    if not (repo_root / "products" / slug / "product.json").is_file():
        print(f"Product '{slug}' not found.", file=sys.stderr)
        return 1
    out_dir = Path(args.output_dir) if args.output_dir else (repo_root / "site" / "data" / "charts" / slug)
    paths, _ = render_product_charts(repo_root, slug, out_dir, split=args.split, check_only=False)
    print(f"[foundry] Rendered {len(paths)} Lydius SVG chart(s) for '{slug}' in {out_dir}:")
    for p in paths:
        print(f"  - {p.name}")
    return 0


def cmd_build_comms(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    slug = args.product
    if not (repo_root / "products" / slug / "product.json").is_file():
        print(f"Product '{slug}' not found.", file=sys.stderr)
        return 1
    out_dir = Path(args.output_dir) if args.output_dir else None
    try:
        result = build_comms_pack(
            repo_root,
            slug=slug,
            out_dir=out_dir,
            split=args.split,
            date_tag=args.date,
        )
    except (ValueError, FileNotFoundError) as exc:
        print(f"[foundry build-comms] {exc}", file=sys.stderr)
        return 1
    print(f"[foundry] Built AI-tell-free Comms Pack for '{slug}' ({result['split']}) at {result['out_dir']}:")
    for f in result["markdown_files"]:
        print(f"  - {Path(f).name}")
    for c in result["chart_files"]:
        print(f"  - charts/{Path(c).name}")
    return 0


def cmd_pack_colab(args: argparse.Namespace) -> int:
    """Create a tiny self-contained zip bundle in %TEMP% for `colab upload` (zero C:\\ repo bloat)."""
    repo_root = resolve_repo_root()
    slug = args.product
    prod_dir = repo_root / "products" / slug
    if not prod_dir.is_dir():
        print(f"Product '{slug}' not found.", file=sys.stderr)
        return 1

    out_path = Path(args.output) if args.output else (Path(tempfile.gettempdir()) / f"rl-foundry-{slug}.zip")
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(repo_root / ".foundry-root", ".foundry-root")
        zf.write(repo_root / "config" / "storage.json", "config/storage.json")
        for base_rel in [Path("packages/rl_foundry"), Path("products") / slug]:
            base_abs = repo_root / base_rel
            for p in base_abs.rglob("*"):
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                    zf.write(p, p.relative_to(repo_root).as_posix())
    size_kb = out_path.stat().st_size / 1024
    print(f"[foundry] Packed Colab bundle ({size_kb:.1f} KB): {out_path}")
    return 0


def cmd_cu_log(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    try:
        path = record_cu_run(
            repo_root,
            product_slug=args.product,
            gpu=args.gpu,
            cu_estimated=args.estimated,
            cu_actual=args.actual,
            notes=args.notes or "",
            run_id=args.run_id,
            max_cu=args.max_cu,
        )
    except ValueError as exc:
        print(f"[foundry cu-log] {exc}", file=sys.stderr)
        return 1
    summary = summarize_cu_spend(repo_root)
    print(f"[foundry] Logged CU run: {path.stem} (total accounted CU: {summary['total_cu_accounted']})")
    return 0


def cmd_release_check(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    slug = args.product
    prod_dir = repo_root / "products" / slug
    manifest_file = prod_dir / "product.json"
    if not manifest_file.is_file():
        print(f"Product '{slug}' not found.", file=sys.stderr)
        return 1

    val_code = cmd_validate(argparse.Namespace(product=slug, sync=False))
    if val_code != 0:
        return val_code

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    strict_brand = bool(getattr(args, "strict_brand", False))
    b_errs, b_warns = validate_brand_config(repo_root, strict_placeholders=strict_brand)
    for w in b_warns:
        print(f"  [WARN] {w}")
    has_evals = (prod_dir / "evals").is_dir() and any(
        not f.name.startswith(".") for f in (prod_dir / "evals").glob("*.json")
    )
    site_synced = cmd_build_site(argparse.Namespace(check=True)) == 0
    summary_voice_hits = lint_editorial_voice(str(manifest.get("summary", "")), f"products/{slug}/product.json#summary")
    checks = [
        ("README.md exists", (prod_dir / "README.md").is_file()),
        ("At least one eval JSON exists", has_evals),
        ("Clean-room provenance attested", manifest.get("provenance", {}).get("clean_room_attested") is True),
        ("Version matches target", manifest.get("version") == args.version),
        ("Product summary passes editorial voice lint", len(summary_voice_hits) == 0),
        ("Brand config valid", len(b_errs) == 0),
        ("Site & charts up to date (build-site --check)", site_synced),
    ]
    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    if failed:
        print(f"\nRelease check failed for {slug} v{args.version}: {failed}", file=sys.stderr)
        return 1
    print(f"\nRelease check PASSED for {slug} v{args.version}. Ready to tag & publish!")
    return 0


def cmd_hf_status(args: argparse.Namespace) -> int:
    """Check Hugging Face token availability and optional online whoami (never prints the token)."""
    repo_root = resolve_repo_root()
    tok = resolve_hf_token(repo_root, export_env=True)
    if not tok:
        print("[foundry hf-status] NOT CONFIGURED (no HF_TOKEN in env, ~/.cache/huggingface/token, User Registry, or Drive vault).", file=sys.stderr)
        return 1
    info: Dict[str, Any] = {
        "configured": True,
        "starts_with_hf": tok.startswith("hf_"),
        "length": len(tok),
    }
    if args.online:
        import urllib.request

        req = urllib.request.Request(
            "https://huggingface.co/api/whoami-v2",
            headers={"Authorization": f"Bearer {tok}"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        auth = data.get("auth", {}).get("accessToken", {})
        info["account"] = data.get("name")
        info["role"] = auth.get("role")
        info["orgs"] = [o.get("name") for o in data.get("orgs", [])]
    print(f"[foundry hf-status] READY: {json.dumps(info)}")
    return 0


def cmd_gh_status(args: argparse.Namespace) -> int:
    """Check GitHub token availability and optional online /user status (never prints the token)."""
    repo_root = resolve_repo_root()
    tok = resolve_github_token(repo_root, export_env=True)
    if not tok:
        print("[foundry gh-status] NOT CONFIGURED (no GH_TOKEN/GITHUB_TOKEN in env, User Registry, or Drive vault).", file=sys.stderr)
        return 1
    info: Dict[str, Any] = {
        "configured": True,
        "valid_prefix": tok.startswith(("ghp_", "gho_", "github_pat_")),
        "length": len(tok),
    }
    if args.online:
        import urllib.request

        req = urllib.request.Request(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {tok}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "Lydius-Studio",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            scopes = resp.headers.get("X-OAuth-Scopes", "")
            data = json.loads(resp.read().decode("utf-8"))
        info["account"] = data.get("login")
        info["type"] = data.get("type")
        info["scopes"] = scopes
    print(f"[foundry gh-status] READY: {json.dumps(info)}")
    return 0


def cmd_colab_status(args: argparse.Namespace) -> int:
    """Inspect multi-account Google Colab pool, free GPU slots, CU balance, and automatic failover recommendation."""
    repo_root = resolve_repo_root()
    report = probe_colab_pool(
        repo_root,
        online=bool(args.online),
        min_slots=int(args.min_slots),
        min_cu=float(args.min_cu),
    )
    print(f"[foundry colab-status] {json.dumps(report, indent=2)}")
    if args.online and not report.get("recommended_account"):
        return 1
    return 0


def _validate_atlas(repo_root: Path) -> List[str]:
    errs: List[str] = []
    src_cfg = repo_root / "config" / "atlas_sources.json"
    if src_cfg.is_file():
        try:
            parsed = json.loads(src_cfg.read_text(encoding="utf-8"))
            if not isinstance(parsed, dict) or not isinstance(parsed.get("sources"), list):
                errs.append("ATLAS: config/atlas_sources.json must define a 'sources' list")
        except json.JSONDecodeError as exc:
            errs.append(f"ATLAS: config/atlas_sources.json invalid JSON: {exc}")

    atlas_root = repo_root / "docs" / "atlas"
    if not atlas_root.is_dir():
        return errs

    entries_dir = atlas_root / "entries"
    seen_ids: set[str] = set()
    if entries_dir.is_dir():
        for ef in sorted(entries_dir.rglob("*.json")):
            try:
                raw = json.loads(ef.read_text(encoding="utf-8"))
                _, v_errs = normalize_and_validate_entry(repo_root, raw)
                for ve in v_errs:
                    errs.append(f"ATLAS({ef.name}): {ve}")
                eid = str(raw.get("id", ""))
                if eid in seen_ids:
                    errs.append(f"ATLAS({ef.name}): duplicate entry id '{eid}'")
                seen_ids.add(eid)
            except Exception as exc:
                errs.append(f"ATLAS({ef.name}): {exc}")

    if (atlas_root / "ATLAS.md").is_file() or (entries_dir.is_dir() and any(entries_dir.rglob("*.json"))):
        res = build_atlas(repo_root, check_only=True)
        if res["drifted_files"]:
            errs.append(
                f"ATLAS: compiled outputs out of sync ({res['drifted_files']}). "
                "Run `python tools/foundry.py atlas build`."
            )
    return errs


def cmd_atlas(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    act = args.atlas_action

    if act == "status":
        summary = atlas_status_summary(repo_root)
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(
                f"[foundry atlas] entries={summary['entry_count']} "
                f"queued_experiments={summary['queued_experiment_count']} "
                f"ATLAS.md={summary['master_atlas_kb']} KB "
                f"seen_ids={summary['seen_ids_tracked']} "
                f"last_harvest={summary['last_harvest_utc'] or 'never'}"
            )
            for dom, cnt in summary.get("by_domain_counts", {}).items():
                print(f"  - {dom:34s}: {cnt}")
        return 0

    if act == "harvest":
        src_filter = [s.strip() for s in args.source.split(",") if s.strip()] if args.source else None
        report = harvest_sources(
            repo_root,
            lookback_days=args.lookback_days,
            top_k=args.top_k,
            min_score=args.min_score,
            force_refresh=bool(args.force),
            source_filter=src_filter,
        )
        if args.output:
            atomic_write_text(Path(args.output), json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(
                f"[foundry atlas harvest] lookback={report['lookback_days']}d "
                f"raw_fetched={report['raw_total_fetched']} qualified={report['qualified_total']} "
                f"top_returned={report['returned_count']} sources_ok={report['sources_ok']} "
                f"sources_err={report['sources_error']}"
            )
            print(f"  raw_archive: {report['archive_path']}")
            for idx, c in enumerate(report["candidates"], start=1):
                print(
                    f"  [{idx:02d}] score={c['score']:5.2f} | {c['published_date']} | "
                    f"[{c['lang']}:{c['source_name']}] {c['title']}"
                )
                print(f"       uid={c['uid']} | domain={c['inferred_domain']} | url={c['url']}")
                if c.get("summary"):
                    print(f"       abstract: {c['summary'][:280]}")
            if report.get("web_search_targets"):
                print("  [targeted search_web queries for JS-only / multilingual frontier portals]:")
                for wt in report["web_search_targets"]:
                    print(f"    - ({wt['lang']}) {wt['name']}: {wt['query']}")
        return 0

    if act == "add":
        if args.stdin:
            raw_text = sys.stdin.read()
        elif args.file:
            raw_text = Path(args.file).read_text(encoding="utf-8")
        else:
            print("[foundry atlas add] Provide --file <json_path> or --stdin.", file=sys.stderr)
            return 1
        payload = json.loads(raw_text)
        batch = payload if isinstance(payload, list) else [payload]
        saved_paths: List[Path] = []
        for item in batch:
            saved_paths.append(save_atlas_entry(repo_root, item, overwrite=not args.no_overwrite))
        if args.file and getattr(args, "delete_file", False):
            try:
                Path(args.file).unlink()
            except OSError:
                pass
        print(f"[foundry atlas add] Saved {len(saved_paths)} entry file(s).")
        if not args.no_build:
            bres = build_atlas(repo_root, check_only=False)
            print(
                f"[foundry atlas build] Compiled {bres['entry_count']} entries "
                f"({bres['queued_experiment_count']} active experiments, ATLAS.md={bres['master_bytes'] / 1024:.1f} KB)."
            )
        return 0

    if act == "learn":
        cfg_obj: Any = {}
        if args.config:
            try:
                cfg_obj = json.loads(args.config)
            except json.JSONDecodeError:
                cfg_obj = args.config
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        entry_dict = {
            "id": args.id,
            "title": args.title,
            "kind": args.kind,
            "domain": args.domain,
            "lang_origin": args.lang,
            "applicable_stages": [s.strip() for s in args.stages.split(",") if s.strip()],
            "priority": args.priority,
            "experiment_status": args.status,
            "source_name": args.source_name,
            "source_url": args.source_url,
            "published_date": args.date or today,
            "agent_directive": args.directive,
            "mechanism_and_math": args.mechanism,
            "hyperparams_or_config": cfg_obj,
            "empirical_evidence": args.evidence,
            "failure_modes": args.failures,
            "foundry_targets": [t.strip() for t in args.targets.split(",") if t.strip()] if args.targets else [],
            "experiment_spec": args.experiment,
            "est_cu": args.est_cu,
            "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
        }
        out = save_atlas_entry(repo_root, entry_dict, overwrite=True)
        bres = build_atlas(repo_root, check_only=False)
        print(f"[foundry atlas learn] Saved {out.relative_to(repo_root).as_posix()} and rebuilt ATLAS.md ({bres['entry_count']} entries).")
        return 0

    if act == "mark-seen":
        uids = [u.strip() for u in args.uids.split(",") if u.strip()]
        st = load_atlas_state(repo_root)
        existing = set(st.get("seen_ids", []))
        added = 0
        for u in uids:
            if u not in existing:
                st.setdefault("seen_ids", []).append(u)
                existing.add(u)
                added += 1
        save_atlas_state(repo_root, st)
        print(f"[foundry atlas mark-seen] Added {added} UID(s) to seen ledger (total={len(st['seen_ids'])}).")
        return 0

    if act == "build":
        bres = build_atlas(repo_root, check_only=bool(args.check))
        if args.check:
            if bres["drifted_files"]:
                print(f"[foundry atlas build --check] DRIFT DETECTED: {bres['drifted_files']}", file=sys.stderr)
                return 1
            print(f"[foundry atlas build --check] UP TO DATE ({bres['entry_count']} entries).")
            return 0
        print(
            f"[foundry atlas build] Compiled {bres['entry_count']} entries "
            f"({bres['queued_experiment_count']} active experiments, ATLAS.md={bres['master_bytes'] / 1024:.1f} KB)."
        )
        return 0

    if act == "triage":
        out = triage_atlas_entry(
            repo_root,
            entry_id=args.entry_id,
            status=args.status,
            priority=args.priority,
            notes=args.notes or "",
        )
        msg = f"[foundry atlas triage] Updated {out.relative_to(repo_root).as_posix()} -> status={args.status}"
        if not args.no_build:
            bres = build_atlas(repo_root, check_only=False)
            msg += f" and rebuilt ATLAS.md ({bres['entry_count']} entries, {bres['queued_experiment_count']} active experiments)."
        print(msg)
        return 0

    if act == "context":
        ctx = build_stage_context(
            repo_root,
            stage=args.stage,
            product_slug=args.product,
            query=args.query or "",
            domain=args.domain,
            validated_k=int(args.top),
            frontier_k=int(args.frontier_top),
        )
        if args.json:
            print(json.dumps(ctx, indent=2, ensure_ascii=False))
        else:
            print(format_stage_context_block(repo_root, ctx))
        return 0

    if act in ("search", "experiments"):
        query = getattr(args, "query", "") or ""
        stage = getattr(args, "stage", None)
        domain = getattr(args, "domain", None)
        status = getattr(args, "status", None)
        kind = getattr(args, "kind", None)
        product = getattr(args, "product", None)
        top_k = int(getattr(args, "top", 8))
        if act == "experiments" and not status:
            status = "queued"
        hits = search_atlas(
            repo_root,
            query=query,
            domain=domain,
            stage=stage,
            status=status,
            kind=kind,
            product_slug=product,
            top_k=top_k,
        )
        if args.json:
            print(json.dumps(hits, indent=2, ensure_ascii=False))
        else:
            hdr = f"ATLAS_{act.upper()}"
            print(format_agent_directives_block(repo_root, hits, header=hdr))
        return 0

    print(f"Unknown atlas action '{act}'", file=sys.stderr)
    return 1


def cmd_backup(args: argparse.Namespace) -> int:
    repo_root = resolve_repo_root()
    script = repo_root / "ops" / "backup" / "sync_to_drive.ps1"
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    if args.restore_drill:
        cmd.append("-RestoreDrill")
    if args.force_bundle:
        cmd.append("-ForceBundle")
    proc = subprocess.run(cmd)
    return proc.returncode


def main(argv: Optional[List[str]] = None) -> int:
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    resolve_hf_token(export_env=True)
    resolve_github_token(export_env=True)
    parser = argparse.ArgumentParser(prog="rl-foundry", description="Lydius Studio CLI (rl-foundry)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new-product", help="Scaffold a new RL environment/benchmark/dataset/model")
    p_new.add_argument("slug")
    p_new.add_argument("--kind", choices=["environment", "benchmark", "dataset", "model"], default="environment")
    p_new.add_argument("--name", default="")
    p_new.add_argument("--summary", default="")
    p_new.set_defaults(func=cmd_new_product)

    p_val = sub.add_parser("validate", help="Run hygiene, agent customization, manifest, and 8-point RL audit checks")
    p_val.add_argument("--product", default=None)
    p_val.add_argument("--sync", action="store_true", help="Rewrite registry/catalog.json if drifted")
    p_val.set_defaults(func=cmd_validate)

    p_chk = sub.add_parser("check", help="Run fast git-diff-scoped hygiene + touched-product audit")
    p_chk.add_argument("--changed", action="store_true")
    p_chk.set_defaults(func=cmd_check)

    p_tst = sub.add_parser("test", help="Run studio and product unittest suites in parallel")
    p_tst.add_argument("-v", "--verbose", action="store_true")
    p_tst.set_defaults(func=cmd_test)

    p_eval = sub.add_parser("eval", help="Run deterministic baseline evaluation suite for a product")
    p_eval.add_argument("product")
    p_eval.add_argument("--split", default="public_eval")
    p_eval.add_argument("--count", type=int, default=24)
    p_eval.add_argument("--output", default=None, help="Optional output path (avoids dirtying tracked eval file)")
    p_eval.set_defaults(func=cmd_eval)

    p_site = sub.add_parser("build-site", help="Regenerate or drift-check static showcase, charts & leaderboard data")
    p_site.add_argument("--check", action="store_true", help="Exit non-zero if generated files differ")
    p_site.set_defaults(func=cmd_build_site)

    p_charts = sub.add_parser("render-charts", help="Render Lydius Visual Signature SVG charts from product eval JSONs")
    p_charts.add_argument("product")
    p_charts.add_argument("--split", default=None)
    p_charts.add_argument("--output-dir", default=None)
    p_charts.set_defaults(func=cmd_render_charts)

    p_comms = sub.add_parser("build-comms", help="Generate verified, AI-tell-free Comms Pack + charts in comms/queue/")
    p_comms.add_argument("product")
    p_comms.add_argument("--split", default=None)
    p_comms.add_argument("--output-dir", default=None)
    p_comms.add_argument("--date", default=None, help="Optional YYYY-MM-DD folder stamp")
    p_comms.set_defaults(func=cmd_build_comms)

    p_pack = sub.add_parser("pack-colab", help="Build tiny zip bundle in %TEMP% for headless `colab upload`")
    p_pack.add_argument("product")
    p_pack.add_argument("--output", default=None)
    p_pack.set_defaults(func=cmd_pack_colab)

    p_cu = sub.add_parser("cu-log", help="Record or update an atomic Colab Compute Unit run")
    p_cu.add_argument("product")
    p_cu.add_argument("--gpu", required=True)
    p_cu.add_argument("--estimated", type=float, required=True)
    p_cu.add_argument("--actual", type=float, default=None)
    p_cu.add_argument("--run-id", default=None, help="Update an existing run ID instead of creating a duplicate")
    p_cu.add_argument("--max-cu", type=float, default=None, help="Hard pre-flight CU cap for this run")
    p_cu.add_argument("--notes", default="")
    p_cu.set_defaults(func=cmd_cu_log)

    p_rel = sub.add_parser("release-check", help="Run pre-release checklist for a product version")
    p_rel.add_argument("product")
    p_rel.add_argument("version")
    p_rel.add_argument("--strict-brand", action="store_true", help="Fail if config/brand.json still contains placeholder URLs/emails")
    p_rel.set_defaults(func=cmd_release_check)

    p_hf = sub.add_parser("hf-status", help="Verify Hugging Face token resolution without exposing the secret")
    p_hf.add_argument("--online", action="store_true", help="Verify account & permissions via Hugging Face whoami API")
    p_hf.set_defaults(func=cmd_hf_status)

    p_gh = sub.add_parser("gh-status", help="Verify GitHub token resolution without exposing the secret")
    p_gh.add_argument("--online", action="store_true", help="Verify account & scopes via GitHub /user API")
    p_gh.set_defaults(func=cmd_gh_status)

    p_col = sub.add_parser("colab-status", help="Inspect multi-account Colab GPU pool and recommend account with automatic failover")
    p_col.add_argument("--online", action="store_true", help="Query live CU balances and active GPU assignments across all configured accounts")
    p_col.add_argument("--min-slots", type=int, default=1, help="Minimum free GPU slots required on recommended account")
    p_col.add_argument("--min-cu", type=float, default=25.0, help="Minimum Compute Units required on recommended account")
    p_col.set_defaults(func=cmd_colab_status)

    p_bak = sub.add_parser("backup", help="Trigger Google Drive incremental mirror + verified git bundle")
    p_bak.add_argument("--restore-drill", action="store_true")
    p_bak.add_argument("--force-bundle", action="store_true")
    p_bak.set_defaults(func=cmd_backup)

    p_atl = sub.add_parser("atlas", help="Agent-first RL Knowledge & Research Atlas (harvest, build, FTS5 search, learn)")
    atl_sub = p_atl.add_subparsers(dest="atlas_action", required=True)

    p_atl_st = atl_sub.add_parser("status", help="Show Atlas entry counts, domain breakdown, and last sync timestamps")
    p_atl_st.add_argument("--json", action="store_true")
    p_atl_st.set_defaults(func=cmd_atlas)

    p_atl_hv = atl_sub.add_parser("harvest", help="Parallel multi-protocol harvest across global & multilingual RL sources")
    p_atl_hv.add_argument("--lookback-days", type=int, default=3, help="Days to look back (use 60 for 2-month backfill)")
    p_atl_hv.add_argument("--top-k", type=int, default=35)
    p_atl_hv.add_argument("--min-score", type=float, default=4.5)
    p_atl_hv.add_argument("--force", action="store_true", help="Ignore ETag cache and re-scan seen feed windows")
    p_atl_hv.add_argument("--source", default=None, help="Comma-separated source IDs to harvest selectively")
    p_atl_hv.add_argument("--output", default=None, help="Optional file path to write JSON harvest digest")
    p_atl_hv.add_argument("--json", action="store_true")
    p_atl_hv.set_defaults(func=cmd_atlas)

    p_atl_add = atl_sub.add_parser("add", help="Ingest one or a JSON list of structured Atlas entries and rebuild ATLAS.md")
    p_atl_add.add_argument("--file", default=None, help="Path to JSON entry or list of entries")
    p_atl_add.add_argument("--stdin", action="store_true", help="Read JSON entry/list from stdin")
    p_atl_add.add_argument("--delete-file", action="store_true", help="Delete --file staging JSON after successful ingestion")
    p_atl_add.add_argument("--no-overwrite", action="store_true")
    p_atl_add.add_argument("--no-build", action="store_true")
    p_atl_add.set_defaults(func=cmd_atlas)

    p_atl_lrn = atl_sub.add_parser("learn", help="Record an empirical lesson or paper card directly from CLI and rebuild")
    p_atl_lrn.add_argument("--id", required=True, help="Slug id, e.g. 20261208-lesson-grpo-masking")
    p_atl_lrn.add_argument("--title", required=True)
    p_atl_lrn.add_argument("--domain", choices=list(VALID_DOMAINS), default="internal-lab-lessons")
    p_atl_lrn.add_argument("--kind", choices=list(ATLAS_VALID_KINDS), default="internal_lesson")
    p_atl_lrn.add_argument("--lang", default="en")
    p_atl_lrn.add_argument("--stages", required=True, help=f"Comma-separated from {list(ATLAS_VALID_STAGES)}")
    p_atl_lrn.add_argument("--priority", choices=list(ATLAS_VALID_PRIORITIES), default="P0")
    p_atl_lrn.add_argument("--status", choices=list(ATLAS_VALID_STATUSES), default="validated")
    p_atl_lrn.add_argument("--directive", required=True, help="Imperative DO / DO NOT directive for agents")
    p_atl_lrn.add_argument("--mechanism", required=True, help="Technical mechanism, formula, or root-cause analysis")
    p_atl_lrn.add_argument("--tags", required=True, help="Comma-separated lowercase keywords")
    p_atl_lrn.add_argument("--config", default="", help="Optional JSON dict or config snippet")
    p_atl_lrn.add_argument("--evidence", default="", help="Measured metrics, model scale, split, or episode count")
    p_atl_lrn.add_argument("--failures", default="", help="Failure modes or anti-patterns to avoid")
    p_atl_lrn.add_argument("--targets", default="", help="Comma-separated repo target paths/globs")
    p_atl_lrn.add_argument("--experiment", default="", help="Concrete follow-up experiment spec")
    p_atl_lrn.add_argument("--est-cu", default="", help="Estimated Colab Compute Units")
    p_atl_lrn.add_argument("--source-name", default="Lydius Internal")
    p_atl_lrn.add_argument("--source-url", default="local://rl-foundry/internal-lab")
    p_atl_lrn.add_argument("--date", default=None, help="YYYY-MM-DD (defaults to today UTC)")
    p_atl_lrn.set_defaults(func=cmd_atlas)

    p_atl_ms = atl_sub.add_parser("mark-seen", help="Record discarded candidate UIDs in state.json so future harvests skip them")
    p_atl_ms.add_argument("--uids", required=True, help="Comma-separated UIDs (e.g. arxiv:2503.01234,url:abcd1234)")
    p_atl_ms.set_defaults(func=cmd_atlas)

    p_atl_bld = atl_sub.add_parser("build", help="Compile docs/atlas/ATLAS.md, domain shards, and index.json")
    p_atl_bld.add_argument("--check", action="store_true", help="Exit non-zero if compiled files differ from entries")
    p_atl_bld.set_defaults(func=cmd_atlas)

    p_atl_srch = atl_sub.add_parser("search", help="Hybrid SQLite FTS5 BM25 + stage/domain/product-tag search for agents")
    p_atl_srch.add_argument("query", nargs="?", default="")
    p_atl_srch.add_argument("--domain", choices=list(VALID_DOMAINS), default=None)
    p_atl_srch.add_argument("--stage", choices=list(ATLAS_VALID_STAGES), default=None)
    p_atl_srch.add_argument("--status", choices=list(ATLAS_VALID_STATUSES), default=None)
    p_atl_srch.add_argument("--kind", choices=list(ATLAS_VALID_KINDS), default=None)
    p_atl_srch.add_argument("--product", default=None)
    p_atl_srch.add_argument("--top", type=int, default=8)
    p_atl_srch.add_argument("--json", action="store_true")
    p_atl_srch.set_defaults(func=cmd_atlas)

    p_atl_ctx = atl_sub.add_parser("context", help="Inject validated guardrails + frontier radar candidates for an agent stage")
    p_atl_ctx.add_argument("--stage", choices=list(ATLAS_VALID_STAGES), required=True)
    p_atl_ctx.add_argument("--product", default=None)
    p_atl_ctx.add_argument("--query", default="")
    p_atl_ctx.add_argument("--domain", choices=list(VALID_DOMAINS), default=None)
    p_atl_ctx.add_argument("--top", type=int, default=6, help="Number of canonical/validated directives to return")
    p_atl_ctx.add_argument("--frontier-top", type=int, default=4, help="Number of recent external frontier candidates to surface for autonomous evaluation (0 to disable)")
    p_atl_ctx.add_argument("--json", action="store_true")
    p_atl_ctx.set_defaults(func=cmd_atlas)

    p_atl_tri = atl_sub.add_parser("triage", help="Update an existing entry's experiment_status after empirical testing and rebuild")
    p_atl_tri.add_argument("entry_id", help="Atlas entry ID (e.g. 20261211-unsloth-fp8-grpo-long-context)")
    p_atl_tri.add_argument("--status", choices=list(ATLAS_VALID_STATUSES), required=True)
    p_atl_tri.add_argument("--priority", choices=list(ATLAS_VALID_PRIORITIES), default=None)
    p_atl_tri.add_argument("--notes", default="", help="Measured empirical outcome or concise engineering rationale")
    p_atl_tri.add_argument("--no-build", action="store_true")
    p_atl_tri.set_defaults(func=cmd_atlas)

    p_atl_exp = atl_sub.add_parser("experiments", help="Query prioritized experimental techniques queued for testing")
    p_atl_exp.add_argument("--status", choices=list(ATLAS_VALID_STATUSES), default="queued")
    p_atl_exp.add_argument("--domain", choices=list(VALID_DOMAINS), default=None)
    p_atl_exp.add_argument("--stage", choices=list(ATLAS_VALID_STAGES), default=None)
    p_atl_exp.add_argument("--product", default=None)
    p_atl_exp.add_argument("--query", default="")
    p_atl_exp.add_argument("--top", type=int, default=15)
    p_atl_exp.add_argument("--json", action="store_true")
    p_atl_exp.set_defaults(func=cmd_atlas)

    ns = parser.parse_args(argv)
    return int(ns.func(ns))
