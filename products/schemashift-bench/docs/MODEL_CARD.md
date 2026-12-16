---
license: apache-2.0
base_model:
  - Qwen/Qwen3.5-9B
  - Qwen/Qwen3.5-4B
tags:
  - lydius
  - grpo
  - dr-grpo
  - rlvr
  - agentic-rl
  - sqlite
  - schema-migration
---

# Lydius SchemaShift Post-Trained Checkpoints (`Qwen3.5-9B` & `Qwen3.5-4B`)

## Summary

Open-weight multi-turn SQL migration agents post-trained with two-stage deterministic RLVR (Stage-1 Value-of-Information + Multi-Format Generalist SFT cold start, followed by Stage-2 Online Multi-Turn Dr.GRPO with chunked 128-token log-probabilities and zero-VRAM `disable_adapter()` exact KL) on `schemashift-bench` v`1.0.0`. Demonstrated on `4B` and `9B` Apache-2.0 `Qwen3.5` weights for single-GPU reproducibility (`NVIDIA L4 24 GB`, `A100 40 GB`, or `T4 16 GB`); the underlying environment, 5-gate SQLite state verifier, and training pipeline apply across model scales.

Six checkpoints were trained strictly on the `train` split (the 4 core ontologies only, with `ood_leakage_verified_zero: true` verified before every run):
1. **`schemashift-qwen35-9b-rl-ood`** (`Qwen/Qwen3.5-9B`, Flagship 9B Identifier-Invariant + Synthetic Ontology Augmentation + `32.47%` Generalist Replay + Stage-2 Full Dr.GRPO): Reaches **`80.00%`** on `public_eval` (`0.8075` reward, `80.00%` on `adversarial`, matching `Claude Sonnet 5.5` `80.63%`, McNemar $p = 1.0000$, and outperforming `Claude Opus 5.5` `0.7302` on total reward, Wilcoxon $p = 0.006868$), **`57.50%`** on held-out `ood_isomorphic` (`+46.88 pp` / `5.41x` over domain-literal `9B-RL`, `0/160` OOD hard violations, `97.66%` policy compliance), **`80.00%`** on unseen tool schemas (`unseen_tools_nl`, `90.00%` on `adversarial`), **`65.83%`** on blind cryptographic `private_holdout` (`N=120`), and **`95.65%`** on `IFEval` verified constraints.
2. **`schemashift-qwen35-4b-rl-ood`** (`Qwen/Qwen3.5-4B`, Identifier-Invariant v2 + Synthetic Ontology Augmentation + Grounded `KEEP distractor` `<think>` + `32.47%` Generalist Replay + Stage-2 Full Dr.GRPO): Reaches **`78.12%`** on `public_eval` (`0.7919` reward, outperforming `Claude Opus 5.5` on total reward, Wilcoxon $p = 0.001341$), **`66.25%`** on held-out `ood_isomorphic` ($\text{GRR} = 0.8480$, `+59.38 pp` / `9.63x` over domain-literal `4B-RL`, McNemar $p < 0.0001$, edging proprietary `Claude Opus 5.5` `65.00%`, McNemar $p = 0.8714$, and beating `Claude Haiku 5.5` `19.38%` by `+46.88 pp`, $p < 0.0001$, with `0/160` OOD hard violations), **`80.00%`** on `unseen_tools_nl`, **`67.50%`** on blind `private_holdout`, and **`95.65%`** on `IFEval` (`+8.69 pp` above `4B-Base`, `0.00 pp` drop).
3. **`schemashift-qwen35-4b-rl`** (`Qwen/Qwen3.5-4B`, Domain-Literal SFT + Stage-2 Full Dr.GRPO): Highest in-domain open checkpoint at **`86.88%`** on `public_eval` (`0.8731` reward, `100.00%` on `adversarial`, `99.38%` policy compliance) and **`87.50%`** on `unseen_tools_nl`, but drops to `6.88%` on `ood_isomorphic` due to core-ontology literal overfitting.
4. **`schemashift-qwen35-9b-grpo-binary`** (`Qwen/Qwen3.5-9B`, Domain-Literal SFT + Stage-2 Binary-Only Dr.GRPO ablation): Reaches `78.12%` on `public_eval` (`0.7897` reward) and `10.00%` on `ood_isomorphic`.
5. **`schemashift-qwen35-9b-sft`** (`Qwen/Qwen3.5-9B`, Domain-Literal Stage-1 SFT cold start): Reaches `76.88%` on `public_eval` (`0.7773` reward, `93.59%` policy compliance) and `10.62%` on `ood_isomorphic`.
6. **`schemashift-qwen35-9b-rl`** (`Qwen/Qwen3.5-9B`, Domain-Literal SFT + Stage-2 Full Dr.GRPO): Reaches `76.88%` on `public_eval` (`0.7761` reward, `94.22%` policy compliance), `75.00%` on `unseen_tools_nl`, `53.33%` on blind `private_holdout`, and `10.62%` on `ood_isomorphic`.

## Before vs. After Verified Results

All numbers below come verbatim from `products/schemashift-bench/evals/colab_eval.json` and `products/schemashift-bench/evals/holdout_summary.json`.

### 1. In-Distribution (`public_eval`, `N=160`) & Unseen Tool Schemas (`unseen_tools_nl`, `N=40`)

| Model | Split | Episodes | Total Reward | Task Success | Policy Compliance | Efficiency | Avg Steps | Avg Cost | Avg Out Toks |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen3.5-4b-base` (`BF16`) | `public_eval` | `160` | `0.0000` | `0.00%` | `100.00%` | `50.81%` | `10.94` | `7.44` | `523.0` |
| **`schemashift-qwen35-4b-rl`** | `public_eval` | `160` | **`0.8731`** | **`86.88%`** | `99.38%` | `93.80%` | `8.36` | `5.67` | `2,761.0` |
| `schemashift-qwen35-4b-rl` | `unseen_tools_nl` | `40` | **`0.8838`** | **`87.50%`** | `98.75%` | `96.85%` | `8.30` | `5.55` | `2,628.6` |
| **`schemashift-qwen35-4b-rl-ood`** | `public_eval` | `160` | **`0.7919`** | **`78.12%`** | `95.63%` | `90.60%` | `8.32` | `5.71` | `3,141.3` |
| `schemashift-qwen35-4b-rl-ood` | `unseen_tools_nl` | `40` | **`0.8094`** | **`80.00%`** | `96.88%` | `91.39%` | `8.32` | `5.71` | `3,076.7` |
| `qwen3.5-9b-base` (`BF16`) | `public_eval` | `160` | `0.0000` | `0.00%` | `100.00%` | `59.62%` | `11.16` | `7.61` | `423.7` |
| `schemashift-qwen35-9b-sft` | `public_eval` | `160` | `0.7773` | `76.88%` | `93.59%` | `86.62%` | `8.56` | `5.76` | `2,898.1` |
| `schemashift-qwen35-9b-grpo-binary` | `public_eval` | `160` | `0.7897` | `78.12%` | `94.06%` | `88.17%` | `8.47` | `5.66` | `2,828.6` |
| `schemashift-qwen35-9b-rl` | `public_eval` | `160` | `0.7761` | `76.88%` | `94.22%` | `87.71%` | `8.48` | `5.66` | `2,964.9` |
| `schemashift-qwen35-9b-rl` | `unseen_tools_nl` | `40` | `0.7588` | `75.00%` | `93.75%` | `88.96%` | `8.32` | `5.48` | `3,217.8` |
| **`schemashift-qwen35-9b-rl-ood`** | `public_eval` | `160` | **`0.8075`** | **`80.00%`** | **`97.50%`** | **`93.53%`** | `8.37` | `5.66` | `2,788.5` |
| `schemashift-qwen35-9b-rl-ood` | `unseen_tools_nl` | `40` | **`0.8075`** | **`80.00%`** | **`97.50%`** | `89.92%` | `8.43` | `5.69` | `2,889.3` |

### 2. Isomorphic Out-of-Distribution (`ood_isomorphic`, `N=160`) & Blind `private_holdout` (`N=120`)

| Model | Split | Episodes | Total Reward | Task Success | Policy Compliance | Efficiency | $\Delta_{\text{contam}}$ | $\text{GRR}$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen3.5-4b-base` (`BF16`) | `ood_isomorphic` | `160` | `0.0000` | `0.00%` | `100.00%` | `43.90%` | `0.00 pp` | `-` |
| `schemashift-qwen35-4b-rl` | `ood_isomorphic` | `160` | `0.1072` | `6.88%` | `95.94%` | `62.61%` | `+80.00 pp` | `0.0791` |
| **`schemashift-qwen35-4b-rl-ood`** | `ood_isomorphic` | `160` | **`0.6744`** | **`66.25%`** | `95.31%` | `85.13%` | **`+11.88 pp`** | **`0.8480`** |
| `qwen3.5-9b-base` (`BF16`) | `ood_isomorphic` | `160` | `0.0005` | `0.00%` | `99.84%` | `52.90%` | `0.00 pp` | `-` |
| `schemashift-qwen35-9b-sft` | `ood_isomorphic` | `160` | `0.1570` | `10.62%` | `93.91%` | `75.21%` | `+66.25 pp` | `0.1382` |
| `schemashift-qwen35-9b-grpo-binary` | `ood_isomorphic` | `160` | `0.1508` | `10.00%` | `92.66%` | `74.74%` | `+68.12 pp` | `0.1280` |
| `schemashift-qwen35-9b-rl` | `ood_isomorphic` | `160` | `0.1556` | `10.62%` | `93.13%` | `76.21%` | `+66.25 pp` | `0.1382` |
| **`schemashift-qwen35-9b-rl-ood`** | `ood_isomorphic` | `160` | **`0.5908`** | **`57.50%`** | **`97.66%`** | `82.39%` | `+22.50 pp` | **`0.7187`** |
| `qwen3.5-9b-base` (`BF16`) | `private_holdout` | `120` | `0.0006` | `0.00%` | `99.79%` | `59.15%` | `-` | `-` |
| `schemashift-qwen35-9b-rl` | `private_holdout` | `120` | `0.5569` | `53.33%` | `96.04%` | `82.15%` | `-` | `-` |
| **`schemashift-qwen35-9b-rl-ood`** | `private_holdout` | `120` | **`0.6587`** | **`65.83%`** | **`97.08%`** | `85.11%` | `-` | `-` |
| **`schemashift-qwen35-4b-rl-ood`** | `private_holdout` | `120` | **`0.6804`** | **`67.50%`** | `94.58%` | **`85.20%`** | `-` | `-` |

### 3. General-Capability Non-Degradation Gates (`GSM8K`, `IFEval`, `BFCL`, `N=40` / `N=4`)

| Checkpoint Pair (`evals/colab_eval.json`) | `BFCL` Tool JSON | `IFEval` Verified Constraints (`Prompt Strict`) | `GSM8K` Math (`N=40`) |
| :--- | :---: | :---: | :---: |
| `qwen3.5-4b-base -> schemashift-qwen35-4b-rl` (`16.8%` replay) | `100.0% -> 100.0%` (`0.00 pp`) | `86.96% -> 26.09%` (`-60.87 pp`) | `97.50% -> 80.00%` (`-17.50 pp`) |
| **`qwen3.5-4b-base -> schemashift-qwen35-4b-rl-ood`** (`32.5%` replay) | **`100.0% -> 100.0%` (`0.00 pp`)** | **`86.96% -> 95.65%` (`+8.69 pp`, `100.0%` strict)** | `97.50% -> 82.50%` (`-15.00 pp`) |
| `qwen3.5-9b-base -> schemashift-qwen35-9b-rl` (`16.8%` replay) | `100.0% -> 100.0%` (`0.00 pp`) | `100.0% -> 26.09%` (`-73.91 pp`) | `95.00% -> 75.00%` (`-20.00 pp`) |
| **`qwen3.5-9b-base -> schemashift-qwen35-9b-rl-ood`** (`32.5%` replay) | **`100.0% -> 100.0%` (`0.00 pp`)** | **`100.0% -> 95.65%` (`-4.35 pp`, `91.67%` strict)** | `95.00% -> 75.00%` (`-20.00 pp`) |

## Training Recipe & Memory Optimizations

1. **Stage-1 VoI + Multi-Format Generalist SFT Cold Start (`colab/sft_coldstart.py`):**
   - For the identifier-invariant OOD arms (`schemashift-qwen35-9b-rl-ood` and `schemashift-qwen35-4b-rl-ood`), `260` multi-turn migration trajectories sampled strictly from `train` (the 4 core ontologies, augmented dynamically onto 4 clean-room training-only synthetic domain vocabularies, `insurance_claims`, `aviation_mro`, `maritime_port`, and `manufacturing_mes`, plus opaque column renamings, universal alphabetic `TRIM` currency parsing, and explicit `KEEP distractor ... untouched` diagnostic `<think>` traces; `ood_leakage_verified_zero: true`) are interleaved with `125` bare-user-prompt 6-family generalist replay rows (`385` total SFT examples, `32.47%` replay; strict `-100` loss masking on `system`, `user`, and `<tool_response>` tokens).
   - LoRA `r=16, lora_alpha=32, dropout=0.0` across `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` in native `BF16` (`1.5` epochs; `max_seq_length=12288` with `0` truncated examples and `train_loss=0.0902` on `4B-RL-OOD`; `max_seq_length=9216` with `64` truncated examples and `train_loss=0.0974` on `9B-RL-OOD` to fit single-GPU `L4 22.03 GiB` VRAM).
2. **Stage-2 Online Multi-Turn Dr.GRPO (`colab/train_sft_grpo.py`):**
   - Stage-1 LoRA is merged into `BF16` base weights (`merge_and_unload()`), and a fresh Stage-2 LoRA adapter (`r=16, alpha=32`) is initialized on top (`trainer_state.json` records `init_adapter_repo` for deterministic two-stage composition at inference and GGUF export; `12` online Dr.GRPO steps on `9B-RL-OOD` [`max_seq_length=11264`] and `4B-RL-OOD` [`max_seq_length=16384`], `18` steps on domain-literal `9B-RL`).
   - `_sequence_token_logprobs` slices hidden states strictly on assistant tokens (`env_mask == 1`) and projects `lm_head` in `128`-token gradient-checkpointed chunks, saving ~`3.3 GiB` of peak VRAM on the `248k` `Qwen3.5` vocabulary.
   - Exact token-level KL divergence against $\pi_{\text{SFT}}$ is computed via `with model.disable_adapter():` at zero extra reference-model VRAM cost, combined with Dr.GRPO centered group advantages (`G=4`, fixed `1024.0` token normalization), DAPO dynamic zero-variance group filtering, asymmetric clipping (`0.20 / 0.28`), and a success-gated brevity bonus (`target_tokens=3600`).

## Reproducibility & GGUF Artifacts

- Base models: `Qwen/Qwen3.5-9B` (`revision: main`) and `Qwen/Qwen3.5-4B` (`revision: main`), Apache-2.0.
- Eval JSON sources: `products/schemashift-bench/evals/colab_eval.json`, `products/schemashift-bench/evals/holdout_summary.json`, and `products/schemashift-bench/evals/leaderboard_eval.json`.
- Training and export scripts: `products/schemashift-bench/colab/sft_coldstart.py`, `products/schemashift-bench/colab/train_sft_grpo.py`, `products/schemashift-bench/colab/eval_open_models.py`, and `products/schemashift-bench/colab/export_gguf_and_check.py`.
- Compute accounted (`registry/cu_runs/`): **`728.88 CU`** total across all `37` logged Colab GPU runs (`568.08 CU` on `NVIDIA L4 24 GB` + `87.20 CU` on `A100 40 GB` + `73.60 CU` on `T4 16 GB`, `21.12 CU` below the `750.00 CU` studio hard cap).
- Staging & GGUF artifacts:
  - LoRA adapters: `LydiusAI/schemashift-qwen35-{9b-sft,9b-rl,9b-grpo-binary,9b-sft-ood,9b-rl-ood,4b-rl,4b-sft-ood-v2,4b-rl-ood-v2}-staging` (and vaulted `.tar.gz` archives in the studio Drive mirror).
  - Merged `9B-RL` GGUF (`ctx_size=16384`, verified on 8-episode multi-turn `llama-server` parity against `75.00%` / `0.7562` native `BF16`): **`schemashift-qwen35-9b-rl-Q8_0.gguf`** (`9,086.13 MB`, **`75.00%` success / `0.7562` reward, `0.00 pp` drift, `parity_passed: true`, recommended**) and `schemashift-qwen35-9b-rl-Q4_K_M.gguf` (`5,417.83 MB`, `25.00%` success / `0.2625` reward, `parity_passed: false`).

## Limitations & What Still Fails

1. **Single-GPU `22 GiB` sequence-length cap vs OOD `hard` ceiling:** On a single `22.03 GiB` `L4` GPU, `4B-RL-OOD` fits full `12,288` SFT / `16,384` Dr.GRPO contexts with zero truncation and reaches `66.25%` OOD ($\text{GRR} = 0.8480$, matching `Claude Opus 5.5` `65.00%`), whereas `9B-RL-OOD` required `9,216` SFT / `11,264` GRPO sequence caps (`64` truncated long SFT traces), resulting in `57.50%` OOD ($\text{GRR} = 0.7187$) despite leading on `public_eval` (`80.00%`) and policy compliance (`97.66%` OOD). Both checkpoints eliminate OOD hard violations (`0/160`), but still trail top frontier models (`GRR >= 0.9535`) on multi-hop cyclic OOD `hard` migrations (`22.50%-27.50%`).
2. **Non-degradation gate disclosure (`GSM8K`, `IFEval`, `BFCL`):** Stripping `</think>` boundaries and training with `32.47%` bare-user-prompt generalist replay restores `IFEval` verified constraint pass rate to `95.65%` (`22/23`) on both `4B-RL-OOD` (`+8.69 pp` over `4B-Base`, passing the `<= 2.0 pp` gate) and `9B-RL-OOD` (`22/23` vs `23/23` `9B-Base`, `-4.35 pp`), while `BFCL` holds at `100.00%` (`0.00 pp` drop). Standalone plain-text `GSM8K` (`N=40`) still drops `15.00 pp` on `4B-RL-OOD` (`97.50% -> 82.50%`) and `20.00 pp` on `9B-RL-OOD` (`95.00% -> 75.00%`), so `all_suites_passed` remains `false` in `evals/colab_eval.json`; route these checkpoints to SQL and tool-execution pipelines rather than standalone math chat.
3. **4-bit `Q4_K_M` GGUF recurrence drift on `Qwen3.5-9B`:** On the 8-episode `val` GGUF parity check (`evals/colab_eval.json`), 4-bit `Q4_K_M` drops to `25.00%` (`0.2625` reward, `parity_passed: false`) due to 4-bit quantization noise accumulating across `Qwen3.5` hybrid `GatedDeltaNet` (`ssm_*`) recurrent states over long multi-turn SQL traces, whereas 8-bit `Q8_0` (`9.09 GB`) preserves `100%` parity (`75.00%`, `0.7562` reward, `0.00 pp` drift). Serve native `BF16` or `Q8_0`.

## Built By

**`Lydius`** (operated by `SD TECH S.r.l.`, Rome, Italy): deterministic RL environments, anti-contamination benchmarks, custom post-training pipelines (any model scale), and verifiable agentic systems.
