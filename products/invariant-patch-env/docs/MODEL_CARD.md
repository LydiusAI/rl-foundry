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
  - code-repair
  - mutation-testing
---

# Lydius InvariantPatch-RL Post-Trained Checkpoints (`Qwen3.5-9B` & `Qwen3.5-4B`)

## Summary

Open-weight multi-turn Python code-repair and mutant-killing test-synthesis agents post-trained with two-stage deterministic RLVR on `invariant-patch-env` v`1.0.0`:
- **Stage 1 (`colab/sft_coldstart.py`):** Causal-Prefix Value-of-Information (`VoI`) SFT cold start strictly over `train` (`T1..T6` core topologies + 4 clean-room training-only synthetic domains + tool-schema aliasing, `ood_leakage_verified_zero: true`), interleaved with 6-family generalist replay weighted by exact unmasked assistant BPE loss tokens (`28.02%` on `4B`, `27.38%` on `9B`, `0` truncated examples).
- **Stage 2 (`colab/train_grpo.py`):** Online Multi-Turn Dr.GRPO (`lora_dropout=0.0` in Stage 2 after merging Stage-1 `lora_dropout=0.05` into BF16, zero train-vs-eval dropout divergence and tight step-0 vLLM-vs-PyTorch sampled log-probability parity `MAE = 8e-6` on `9B` and `4.1e-5` on `4B`, `128`-token gradient-checkpointed `lm_head` chunks, zero-VRAM `disable_adapter()` exact KL, and Bug-Lattice Back-Off Curriculum on degenerate all-failed groups).

Demonstrated on `4B` and `9B` Apache-2.0 `Qwen3.5` weights for single-GPU reproducibility (`NVIDIA L4 24 GB` and `A100 40 GB`), alongside a 9-run, 3-seed compute-matched (`448` rollouts = `28` outer iterations per run) causal ablation comparing Public-CI-only RL (`arm2_public_only`), 5-Gate Binary RL (`arm3_5gate_binary`), and 5-Gate Full Shaped RL (`arm4_5gate_full`). Flagship `9B` and `4B` RL checkpoints, `Q8_0` / `Q4_K_M` GGUFs, and the `invariant-patch-bench` dataset are publicly released under `LydiusAI`.

### Released Checkpoints
1. **`qwen35-9b-invpatch-rl`** (`LydiusAI/invariant-patch-qwen35-9b-rl` + `LydiusAI/invariant-patch-qwen35-9b-rl-gguf`, Flagship `9B` Stage-1 SFT + `36`-step Stage-2 `arm4_5gate_full` Dr.GRPO): Reaches **`87.50%`** on `public_eval` (`0.8714` reward, `99.5%` policy compliance), **`82.50%`** on `ood_lexical` (`+5.00 pp` over `9B-SFT`), **`77.50%`** on `ood_price_shift` (`82.50%` on `9B-SFT`), **`72.50%`** on `unseen_tools_nl`, **`12.50%`** on out-of-generator `external_bugbench_40` (`0.00 pp` drift vs `9B-Base` `12.50%`), **`50.00%`** on blind cryptographic `private_holdout` (`97.0%` policy compliance), **`95.99%`** across the `274`-task real-world retention suite (`+40.52 pp` over zero-shot `9B-Base`, `100.0%` `BFCL`, `100.0%` Python coding, `97.14%` `GSM8K`, `87.84%` strict `IFEval`, `0 / 220` canary tool leaks), and **`84.38%`** on `32`-episode `val` with **`0.00 pp` `Q8_0` GGUF parity** (`84.38% == 84.38%` native `BF16`).
2. **`qwen35-4b-invpatch-rl`** (`LydiusAI/invariant-patch-qwen35-4b-rl` + `LydiusAI/invariant-patch-qwen35-4b-rl-gguf`, Primary `4B` Stage-1 SFT + `28`-step Stage-2 `arm4_5gate_full` Dr.GRPO, `seed=101`; 3-seed `arm4` means reported in parentheses): Reaches **`90.00%`** (`90.83% +- 1.44%` mean, vs `92.50%` on `4B-SFT`) on `public_eval` (`0.8969` reward, `0.0%` conditional Green-CI error across all 3 seeds, `99.8%` policy compliance), **`80.00%`** (`75.83% +- 5.20%` mean) on `ood_lexical` (`0.0%` Green-CI error on `seed=101`), **`85.00%`** (`82.50% +- 2.50%` mean, `0.98%` mean Green-CI error) on `ood_price_shift`, **`75.00%`** (`70.83% +- 3.82%` `arm4` mean; `75.00% +- 0.00%` `arm3` mean) on `unseen_tools_nl`, **`17.50%`** (`17.50% +- 5.00%` mean, `22.50%` peak on `seed=303` vs `15.00%` on `4B-SFT`) on held-out `T7/T8` `ood_structural`, **`62.50%`** (`60.83% +- 1.44%` mean at `6.41%` mean Green-CI error, vs `62.50%` at `7.41%` Green-CI error on `4B-SFT`) on blind `private_holdout` (`3.9%` Green-CI error on `seed=101`), and **`78.12%` on `Q8_0` GGUF** (`+3.12 pp` vs `75.00%` `BF16` on `32`-episode `val`).
3. **Stage-1 SFT Cold-Start Checkpoints (internal ablation staging):** `qwen35-4b-invpatch-sft` (merged BF16) and `qwen35-9b-invpatch-sft` (near-lossless rank-32 SVD PEFT LoRA adapter compacted from BF16 at worst-layer `MAE = 6e-6`).

## Before vs. After Verified Results (`N=40` Greedy Episodes per Split)

All metrics trace directly to `products/invariant-patch-env/evals/colab_eval.json`, `products/invariant-patch-env/evals/holdout_summary.json`, `products/invariant-patch-env/evals/ablation_stats.json`, `products/invariant-patch-env/evals/real_world_usability_eval.json`, and `products/invariant-patch-env/evals/gguf_parity_eval.json`.

### 1. Primary Splits (`public_eval`, `ood_lexical`, `ood_price_shift`, `unseen_tools_nl`, `N=40` Each)

| Model | `public_eval` SR (`Reward`) | `ood_lexical` SR (`Reward`) | `ood_price_shift` SR (`Reward`) | `unseen_tools_nl` SR (`Reward`) | `public_eval` Green-CI Err | `public_eval` Policy / Eff. | Avg Steps / Cost (`public_eval`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen35-4b-base` | `0.00%` (`0.0015`) | `0.00%` (`0.0028`) | `0.00%` (`0.0008`) | `0.00%` (`0.0019`) | `n/a (0/40 pub)` | `81.5% / 53.1%` | `12.62` / `433.6` |
| `qwen35-4b-invpatch-sft` | **`92.50%`** (`0.9232`) | `75.00%` (`0.7519`) | `82.50%` (`0.8277`) | `65.00%` (`0.6535`) | `0.0%` | `99.2% / 91.0%` | `10.35` / `658.1` |
| **`qwen35-4b-invpatch-rl`** (`arm4:101`) | **`90.00%`** (`0.8969`) | **`80.00%`** (`0.7996`) | **`85.00%`** (`0.8504`) | **`75.00%`** (`0.7441`) | **`0.0%`** | **`99.8%`** / `88.4%` | `10.45` / `676.0` |
| `qwen35-9b-base` | `0.00%` (`0.0036`) | `0.00%` (`0.0022`) | `0.00%` (`0.0033`) | `0.00%` (`0.0035`) | `n/a (0/40 pub)` | `73.8% / 18.7%` | `17.62` / `703.4` |
| `qwen35-9b-invpatch-sft` | `87.50%` (`0.8713`) | `77.50%` (`0.7762`) | **`82.50%`** (`0.8269`) | `72.50%` (`0.7264`) | `7.9%` | `99.8% / 91.2%` | `10.32` / `662.6` |
| **`qwen35-9b-invpatch-rl`** | **`87.50%`** (`0.8714`) | **`82.50%`** (`0.8235`) | `77.50%` (`0.7783`) | **`72.50%`** (`0.7261`) | **`5.4%`** | `99.5% / 88.0%` | `10.50` / `677.8` |

### 2. Held-Out Structural OOD (`T7/T8`), Blind `private_holdout` & `ExternalBugBench-40` (`N=40` Each)

| Model | `ood_structural` (`T7/T8`) SR (`Reward`) | `ood_structural` Green-CI Err | `private_holdout` SR (`Reward`) | `private_holdout` Policy | `external_bugbench_40` SR (`Reward`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `qwen35-4b-base` | `0.00%` (`0.0027`) | `n/a (0/40 pub)` | `0.00%` (`0.0024`) | `75.9%` | `2.50%` (`0.0329`) |
| `qwen35-4b-invpatch-sft` | `15.00%` (`0.1619`) | `70.0%` | `62.50%` (`0.6274`) | `96.0%` | `2.50%` (`0.0450`) |
| **`qwen35-4b-invpatch-rl`** (`arm4:101`) | **`17.50%`** (`0.1813`) | **`50.0%`** | **`62.50%`** (`0.6261`) | `95.8%` | `2.50%` (`0.0510`) |
| `qwen35-4b-invpatch-arm4-s303` | **`22.50%`** (`0.2296`) | `43.8%` | `60.00%` (`0.6009`) | `96.1%` | `5.00%` (`0.0690`) |
| `qwen35-4b-invpatch-arm3` *(3-seed mean)* | **`17.50%`** (`0.1850`) | `61.6%` | **`64.17%`** (`0.6427`) | `96.2%` | **`6.67%`** (`0.0839`) |
| `qwen35-9b-base` | `0.00%` (`0.0021`) | `n/a (0/40 pub)` | `0.00%` (`0.0026`) | `73.6%` | `12.50%` (`0.1381`) |
| `qwen35-9b-invpatch-sft` | `5.00%` (`0.0652`) | `86.7%` | `50.00%` (`0.5059`) | `97.0%` | **`12.50%`** (`0.1560`) |
| **`qwen35-9b-invpatch-rl`** | **`7.50%`** (`0.0847`) | `81.2%` | **`50.00%`** (`0.5055`) | **`97.0%`** | **`12.50%`** (`0.1531`) |

### 3. Three-Seed Compute-Matched `4B` Causal Ablation (`448` Rollouts = `28` Outer Iterations, Seeds `101, 202, 303`)

Cells report `mean +- sample SD` across `n=3` seeds; paired hypothesis tests in `evals/ablation_stats.json` pool all `N=120` paired episodes per split:

| Model / Causal Arm (`evals/ablation_stats.json`) | Active Opt Steps / `28` | `public_eval` (`Green-CI Err`) | `ood_lexical` (`Green-CI Err`) | `ood_price_shift` (`Green-CI Err`) | `ood_structural` (`Green-CI Err`) | `unseen_tools_nl` (`Green-CI Err`) | `external_bugbench_40` | `private_holdout` (`Green-CI Err`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen35-4b-invpatch-sft` *(Stage-1 reference, `N=40`)* | `-` | **`92.50%`** (`0.00%`) | `75.00%` (`6.25%`) | `82.50%` (`5.71%`) | `15.00%` (`70.00%`) | `65.00%` (`13.33%`) | `2.50%` | `62.50%` (`7.41%`) |
| `arm2_public_only` (`I_public` only) | `17.00 / 28` (`60.7%`) | `89.17% +- 1.44%` (`1.80%`) | **`79.17% +- 3.82%`** (`3.07%`) | `82.50% +- 2.50%` (`6.61%`) | `15.83% +- 3.82%` (`63.37%`) | `68.33% +- 2.89%` (`9.90%`) | `4.17% +- 2.89%` | **`64.17% +- 2.89%`** (`10.47%`) |
| `arm3_5gate_binary` (`5-gate Y` binary) | `21.33 / 28` (`76.2%`) | `88.33% +- 5.20%` (`0.88%`) | `78.33% +- 2.89%` (**`2.09%`**) | **`84.17% +- 3.82%`** (`2.89%`) | **`17.50% +- 2.50%`** (`61.58%`) | **`75.00% +- 0.00%`** (`8.14%`) | **`6.67% +- 1.44%`** | **`64.17% +- 2.89%`** (`10.47%`) |
| `arm4_5gate_full` (`5-gate + S_pol + S_eff + G_Delta`) | **`28.00 / 28` (`100.0%`)** | `90.83% +- 1.44%` (**`0.00%`**) | `75.83% +- 5.20%` (`4.17%`) | `82.50% +- 2.50%` (**`0.98%`**) | **`17.50% +- 5.00%`** (**`54.78%`**) | `70.83% +- 3.82%` (**`7.53%`**) | `3.33% +- 1.44%` | `60.83% +- 1.44%` (**`6.41%`**) |

- **Optimizer-step utilization & Green-CI suppression:** Under identical `448`-rollout compute budgets, `arm2_public_only` loses `39.3%` of outer iterations (`16/28`, `21/28`, `14/28`) to false-green `Ypub=[1,1,1,1]` zero-variance groups. Supervising RL with all 5 gates recovers active updates to `76.2%` (`arm3`) and `100.0%` (`arm4`), reducing conditional Green-CI error on `arm4` to `0.00%` on `public_eval` (`0` false-green patches across `120` pooled episodes), `0.98%` on `ood_price_shift` (`6.7x` lower than `arm2`), `54.78%` on `ood_structural` (`-8.59 pp` vs `arm2`), and `6.41%` on blind `private_holdout`.
- **Binary boundary focus vs ID warm-start trade-off:** Filtering already-solved `Y5=[1,1,1,1]` groups in `arm3_5gate_binary` concentrates all `21.33` gradient updates on solve/fail boundary tasks, yielding `75.00% +- 0.00%` across all 3 seeds on `unseen_tools_nl` (`+6.67 pp` over `arm2`, exploratory unadjusted Wilcoxon $p = 0.0308$ and exact McNemar $p = 0.0574$, above the pre-registered $p < 0.01$ threshold; `+10.00 pp` over `4B-SFT`) and `6.67% +- 1.44%` on `external_bugbench_40`. Because Stage-1 SFT was already warm-started on 5-gate certified trajectories (`92.50%` `public_eval`), pooled `arm4` vs `arm2` task-success differences on `public_eval` (`+1.67 pp`, exact McNemar $p = 0.7744$) and `ood_structural` (`+1.67 pp`, exact McNemar $p = 0.8145$) remain inconclusive under the pre-registered $p < 0.01$ threshold at `448` rollouts, while pooled `public_eval` continuous reward shows a slight trade-off relative to `4B-SFT` (`arm4`: `-1.67 pp` SR, `-0.0176` reward, Wilcoxon $p = 0.0058$, exact McNemar $p = 0.7266$; `arm3`: `-4.17 pp` SR, `-0.0395` reward, Wilcoxon $p = 0.0095$, exact McNemar $p = 0.1250$).

### 4. Real-World Retention (`274` Tasks) & Zero-Leak Canary Audit (`220` Prompts)

| Checkpoint (`evals/real_world_usability_eval.json`) | Overall (`N=274`) | `BFCL` Irrelevance (`60`) | `GSM8K` Math (`70`) | `IFEval` Strict (`74`) | Python Coding (`70`) | Canary Tool Leaks (`220`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen35-4b-base` *(zero-shot)* | `59.12%` | `100.00%` | `4.29%` | `58.11%` | `80.00%` | `0 / 220` (`0.00%`) |
| `qwen35-4b-invpatch-sft` | `78.10%` | `93.33%` | `20.00%` | **`100.00%`** | **`100.00%`** | `0 / 220` (`0.00%`) |
| **`qwen35-4b-invpatch-rl`** | **`77.37%`** (`+18.25 pp`) | `90.00%` | `20.00%` | **`100.00%`** | **`100.00%`** | **`0 / 220` (`0.00%`)** |
| `qwen35-9b-base` *(zero-shot)* | `55.47%` | `100.00%` | `7.14%` | `63.51%` | `57.14%` | `0 / 220` (`0.00%`) |
| `qwen35-9b-invpatch-sft` | **`96.35%`** | **`100.00%`** | **`97.14%`** | `89.19%` | **`100.00%`** | `0 / 220` (`0.00%`) |
| **`qwen35-9b-invpatch-rl`** | **`95.99%`** (`+40.52 pp`) | **`100.00%`** | **`97.14%`** | **`87.84%`** | **`100.00%`** | **`0 / 220` (`0.00%`)** |

*(Note: Zero-shot `Qwen3.5-4B` and `Qwen3.5-9B` base checkpoints emit verbose unclosed `<think>` chains under single-turn greedy caps on `GSM8K`, whereas `27.38%–28.02%` exact BPE assistant-loss-token 6-family replay teaches concise reasoning termination, lifting `9B-RL` `GSM8K` to `97.14%` with `0 / 220` spurious `TOOL_CALL:` emissions on general chat prompts.)*

### 5. Live `llama-server` GGUF Parity (`val`, `N=32`, `ctx_size=16384`)

| Exported Model (`evals/gguf_parity_eval.json`) | Native `BF16` `val` SR | `Q8_0` `val` SR (`Size`, Drift) | `Q4_K_M` `val` SR (`Size`, Drift) | Recommended Default |
| :--- | :---: | :---: | :---: | :---: |
| **`invariant-patch-qwen35-9b-rl`** | **`84.38%`** (`27/32`) | **`84.38%`** (`9,086.1 MB`, **`0.00 pp`**) | `31.25%` (`5,418 MB`, `-53.13 pp`) | **`Q8_0`** |
| **`invariant-patch-qwen35-4b-rl`** | **`75.00%`** (`24/32`) | **`78.12%`** (`4,274.7 MB`, **`+3.12 pp`**) | `56.25%` (`2,614.3 MB`, `-18.75 pp`) | **`Q8_0`** |

## Reproducibility

- Base models: `Qwen/Qwen3.5-9B` and `Qwen/Qwen3.5-4B` (`Apache-2.0`).
- Training, evaluation, and GGUF parity scripts: `products/invariant-patch-env/colab/sft_coldstart.py`, `products/invariant-patch-env/colab/train_grpo.py`, `products/invariant-patch-env/colab/eval_local.py`, `products/invariant-patch-env/colab/eval_real_world_suite.py`, and `products/invariant-patch-env/colab/export_gguf.py`.
- LoRA rank & precision: `r=32, lora_alpha=64` (`lora_dropout=0.05` in Stage-1 SFT merged to `BF16`, `lora_dropout=0.0` in Stage-2 Dr.GRPO) in native `BF16` with `flash-linear-attention` (`fla`) Triton kernels active (`max_seq_length=16384`, `max_new_per_turn=3072`).

## Limitations & What Still Fails

1. **Held-out structural OOD ceiling (`T7_event_sourced_projection` & `T8_table_driven_automaton`):** While post-training lifts zero-shot `0.00%` to `12.50%–22.50%` across the three `4B` `arm4` seeds (mean `17.50%`; `7.50%` on `9B-RL`, which used `96` Stage-1 coding trajectories vs `160` on `4B` to fit single-GPU budgets), compact `4B` and `9B` models still trail ultra-frontier reasoning models (`GPT-6.3 Astra` and `Claude Fable 5.2` at `100.00%`) when patching completely unfamiliar event-sourced and table-automaton architectures under multi-defect (`hard`/`adversarial`) compositions.
2. **Out-of-generator transfer (`ExternalBugBench-40`):** `9B-RL` retains `12.50%` (`5/40`) and `4B` `arm3` reaches `6.67% +- 1.44%` (`up to 7.50%` vs `2.50%` `4B-Base`), showing positive or non-degraded out-of-generator transfer without approaching `Claude Fable 5.2` (`85.00%`) or `GPT-6.3 Astra` (`50.00%`).
3. **`4B` math cap & `Q4_K_M` recurrence drift:** On the `274`-task retention suite, `9B-RL` reaches `97.14%` `GSM8K`, whereas `4B-RL` reaches `20.00%` `GSM8K` (up from `4.29%` zero-shot `4B-Base` under identical greedy token caps, alongside `100.00%` `IFEval` and `100.00%` Python coding). On both `4B-RL` and `9B-RL`, 4-bit `Q4_K_M` GGUF loses `18.75–53.13 pp` over `10–28`-turn tool trajectories, consistent with quantization sensitivity across `GatedDeltaNet` (`ssm_*`) recurrent layers; serve `BF16` or 8-bit `Q8_0` GGUF.

## Built By

**`Lydius`** (operated by `SD TECH S.r.l.`, Rome, Italy): deterministic RL environments, anti-contamination benchmarks, custom post-training pipelines (any model scale), and verifiable agentic systems.
