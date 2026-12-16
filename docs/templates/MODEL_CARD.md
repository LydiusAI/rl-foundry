---
license: apache-2.0
base_model: <org/base-model-id>
tags:
  - lydius
  - grpo
  - rlvr
  - agentic-rl
---

# <Model Name>

## Summary
Open-weight model post-trained with deterministic RLVR/GRPO on `<product-slug>`. Demonstrated on `<size>` weights for local reproducibility; the underlying environment and recipe scale across model sizes.

## Before vs. After Verified Results
| Model | Split | Episodes | Total Reward | Task Success | Policy Compliance | Efficiency | Avg Steps | Avg Cost |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Base (`<base>`) | `<split>` | `<N>` | - | - | - | - | - | - |
| Post-Trained (`<ours>`) | `<split>` | `<N>` | - | - | - | - | - | - |

## Reproducibility
- Base model revision SHA: `<commit-sha>`
- Eval JSON source: `products/<slug>/evals/<file>.json`
- Training recipe: `products/<slug>/colab/train_grpo.py`
- Compute notes: `<GPU> / <CU>`
- Local usage (GGUF/Ollama): `ollama run ...`

## Limitations & What Still Fails
Document observed OOD degradation, failure modes by difficulty tier, and general-capability non-degradation checks.

## Built By
**`<studio_name>`** (operated by `<legal_entity>`, `<location>`): deterministic RL environments, anti-contamination benchmarks, custom post-training pipelines (any model scale), and verifiable agentic systems.
