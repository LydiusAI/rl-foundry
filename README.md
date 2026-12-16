# Lydius

Deterministic RL environments, anti-contamination parametric benchmarks, curated trajectory datasets, and verifiable agentic systems across model scales.

Named after the *Lydius lapis*, the Roman touchstone used to verify the purity of gold ([origin story](docs/brand/origin-story.md)), Lydius is an independent AI research and engineering studio based in Rome, operated by **SD TECH S.r.l.**

Open-source showcases often run on compact 4B–9B models for local GGUF reproducibility; the environments, verifiers, benchmarks, and post-training pipelines are model-scale agnostic (from edge 4B checkpoints up to 70B+, MoE, or frontier systems).

## Environments, Benchmarks & Technical Reports
- **BudgetOps-RL v1.1.0 (`budget-ops-env`):** [README](products/budget-ops-env/README.md) · [Technical Report](products/budget-ops-env/docs/TECH_REPORT.md) · [Environment Card](products/budget-ops-env/docs/ENV_CARD.md)
- **SchemaShift-Bench v1.0.0 (`schemashift-bench`):** [README](products/schemashift-bench/README.md) · [Technical Report](products/schemashift-bench/docs/TECH_REPORT.md) · [Environment Card](products/schemashift-bench/docs/ENV_CARD.md)
- **InvariantPatch-RL v1.0.0 (`invariant-patch-env`):** [README](products/invariant-patch-env/README.md) · [Technical Report](products/invariant-patch-env/docs/TECH_REPORT.md) · [Environment Card](products/invariant-patch-env/docs/ENV_CARD.md)
- **Name Origin & Copy Variants:** [docs/brand/origin-story.md](docs/brand/origin-story.md)

## Architecture
- **Code-Only Local Workspace (Tier 0):** Pure Python 3.12 stdlib + zero-build static showcase site (`< 50 MB` local cap).
- **Off-Disk Backups & Artifact Mirror (Tier 1):** Automated incremental mirror and verified `git bundle` snapshots stored outside the code workspace.
- **Colab GPU Training -> Hugging Face Staging (Tier 2):** Headless Colab scripts push weights directly to Hugging Face repos; only compact eval JSONs return locally.
- **8-Point Anti-Reward-Hacking & Headroom Audit:** Replay determinism, oracle solvability, no-op cap, budget/loop resistance, reset state isolation, cross-split anti-contamination, shortcut-adversary caps, and strict cost sensitivity.
- **Single Source of Truth (`config/brand.json`):** Brand metadata, visual signature, channels, and request templates propagate into `site/`, SVG charts, and `comms/queue/` drafts, with automated editorial-voice linting.
- **Ecosystem Adapters:** OpenAI tool schemas, Gymnasium wrapper, TRL `GRPOTrainer` reward function, and a zero-dependency data/rubric bridge toward Prime Intellect `verifiers` (`packages/rl_foundry/adapters.py`).

## Daily Commands
```powershell
# Run full studio validation (hygiene, brand config, editorial voice lint, rules, manifests, 8-point audits)
python tools/foundry.py validate

# Scaffold a new RL environment / benchmark / dataset / model
python tools/foundry.py new-product sql-ops-env --kind environment

# Run baseline evaluation suite, regenerate Lydius site + SVG charts, and build a Comms Pack
python tools/foundry.py eval budget-ops-env
python tools/foundry.py build-site
python tools/foundry.py render-charts budget-ops-env
python tools/foundry.py build-comms budget-ops-env

# Trigger manual Google Drive backup + verified git bundle snapshot
python tools/foundry.py backup

# Run all automated test suites in parallel
python tools/foundry.py test
```

## Work With Us
We build private deterministic RL environments, anti-contamination benchmarks, custom post-training pipelines (any model scale), and verifiable agentic systems. Example request templates are published on the static showcase site (`site/index.html#work-with-us`).

*Lydius is operated by SD TECH S.r.l. (Rome, Italy, EU).*
