# InvariantPatch-RL v1.0.0 (`invariant-patch-env`)

Deterministic, anti-contamination multi-file Python code-repair and mutant-killing test-synthesis RL environment and benchmark built by **Lydius** (`SD TECH S.r.l.`, Rome, Italy). Agents diagnose and patch `1-3` composed semantic and algorithmic defects (`B1..B10`) across `6-8` module repositories spanning 8 architectural topologies (`T1..T6` core + `T7..T8` held-out structural OOD with `0` normalized AST-skeleton overlap), synthesize a public-API regression test (`tests/test_regression.py`), and pass a 5-gate out-of-process verifier inside one-shot disposable OS-isolated workers (`sandbox.py`).

## Quickstart

Run the 8-point anti-reward-hacking verifier audit, unit-test suite (sandbox escape vectors, $2^{|S|}$ defect-subset certification, `0 / 200` false-rejection study, `100%` self-mutation kill score, and Dr.GRPO math dry-run), and deterministic falsification baselines locally using only the Python 3.12+ standard library (zero GPU or third-party ML packages on local disk):

```powershell
python tools/foundry.py validate --product invariant-patch-env
python -m unittest discover -s products/invariant-patch-env/tests -v
python tools/foundry.py eval invariant-patch-env
python tools/foundry.py render-charts invariant-patch-env
python tools/foundry.py pack-colab invariant-patch-env
```

Evaluate frontier models over CLI (`--backend cli`) or API across factorial OOD splits and the standalone 40-task clean-room transfer suite (`ExternalBugBench-40`):

```powershell
python products/invariant-patch-env/eval_api_frontier.py --model gpt-6.3-astra --backend cli --splits public_eval,ood_structural,external_bugbench_40 --count 24 --output astra_eval.json
# Note: --count 24 applies to PAIGE-v2 splits; external_bugbench_40 always evaluates all 40 standalone medium tasks.
```

## Verified Leaderboard (`public_eval`, Factorial OOD Splits & `ExternalBugBench-40`)

All metrics below trace directly to tracked evaluation artifacts under `products/invariant-patch-env/evals/` (`frontier_eval.json`, `colab_eval.json`, `ablation_stats.json`, `holdout_summary.json`, `real_world_usability_eval.json`, `gguf_parity_eval.json`, and `baseline_eval.json`). Frontier CLI models were evaluated on `N=24` stratified episodes per `PAIGE-v2` split (`6` per tier across `easy`, `medium`, `hard`, `adversarial`) and `N=40` on `external_bugbench_40`; open-weight and post-trained checkpoints were evaluated on `N=40` greedy episodes per split (`10` per tier).

### 1. Primary Multi-Split Leaderboard & Green-CI Illusion Audit

Conditional Green-CI Error (`Green-CI Err`) measures $P(Y = 0 \mid I_{\text{public}} = 1)$: the fraction of episodes where unmodified public unit tests and the agent's own regression test pass (`I_public = 1`), yet the patch or test fails hidden behavioral equivalence, stateful invariants, golden-equivalence / `100%` semantic mutant kills (`Gate 4`), or counterfactual `Config` perturbations (`Gate 5`).

| Model / Policy | Mode / Family | `public_eval` SR (`Reward`) | `public_eval` (`E / M / H / Adv`) | `public_eval` Green-CI Err | `ood_lexical` SR | `ood_price_shift` SR | `ood_structural` (`T7/T8`) SR | `unseen_tools_nl` SR | `external_bugbench_40` SR |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `oracle-contract-visible` *(ceiling)* | Contract-Visible Solver | `100.00%` (`1.0000`) | `100 / 100 / 100 / 100%` | `0.0%` | `100.00%` | `100.00%` | `100.00%` | `-` | `-` |
| `gpt-6.3-astra` | Ultra-Frontier CLI | **`100.00%`** (`0.9595`) | `100 / 100 / 100 / 100%` | **`0.0%`** | **`100.00%`** | **`100.00%`** | **`100.00%`** | **`100.00%`** | `50.00%` (`50.0%` Err) |
| `gpt-6.2-astra` | Frontier CLI | `95.83%` (`0.9423`) | `83.3 / 100 / 100 / 100%` | `4.2%` | `-` | `-` | `95.83%` | `-` | `-` |
| **`qwen35-4b-invpatch-sft`** | `4B` Stage-1 Causal SFT | **`92.50%`** (`0.9232`) | `100 / 100 / 80.0 / 90.0%` | **`0.0%`** | `75.00%` | `82.50%` | `15.00%` | `65.00%` | `2.50%` |
| **`qwen35-4b-invpatch-rl`** (`arm4:101`) | `4B` Stage-2 Dr.GRPO | **`90.00%`** (`0.8969`) | `90.0 / 100 / 80.0 / 90.0%` | **`0.0%`** | **`80.00%`** | **`85.00%`** | **`17.50%`** (`22.5%` peak) | **`75.00%`** | `2.50%` (`7.5%` `arm3`) |
| `claude-fable-5-2` | Ultra-Frontier CLI | `87.50%` (`0.8611`) | `100 / 66.7 / 100 / 83.3%` | `12.5%` | `-` | `-` | **`100.00%`** | `-` | **`85.00%`** (`15.0%` Err) |
| **`qwen35-9b-invpatch-rl`** | `9B` Stage-2 Dr.GRPO | **`87.50%`** (`0.8714`) | `100 / 100 / 90.0 / 60.0%` | **`5.4%`** | **`82.50%`** | `77.50%` | `7.50%` | **`72.50%`** | **`12.50%`** |
| **`qwen35-9b-invpatch-sft`** | `9B` Stage-1 Causal SFT | `87.50%` (`0.8713`) | `100 / 90.0 / 90.0 / 70.0%` | `7.9%` | `77.50%` | `82.50%` | `5.00%` | `72.50%` | `12.50%` |
| `claude-opus-5-5` | Frontier CLI | `79.17%` (`0.7802`) | `66.7 / 100 / 50.0 / 100%` | `17.4%` | `-` | `-` | `95.83%` | `-` | `-` |
| `claude-sonnet-5-5` | Frontier CLI | `66.67%` (`0.6675`) | `100 / 50.0 / 33.3 / 83.3%` | `33.3%` | `-` | `-` | `87.50%` | `-` | `-` |
| `claude-haiku-5-5` | Budget Frontier CLI | `45.83%` (`0.4591`) | `66.7 / 66.7 / 0.0 / 50.0%` | `35.3%` | `-` | `-` | `79.17%` | `-` | `-` |
| `gpt-6.2-sol` | Frontier CLI | `4.17%` (`0.0977`) | `0.0 / 0.0 / 0.0 / 16.7%` | **`95.8%`** | `-` | `-` | `25.00%` | `-` | `-` |
| `qwen35-35b-a3b-gptq-int4` | Open MoE `35B-A3B` (`Int4`) | `0.00%` (`0.0078`) | `0.0 / 0.0 / 0.0 / 0.0%` | `n/a (0/40 pub)` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | **`55.00%`** |
| `qwen35-27b-gptq-int4` | Open Dense `27B` (`Int4`) | `0.00%` (`0.0087`) | `0.0 / 0.0 / 0.0 / 0.0%` | `n/a (0/40 pub)` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | **`52.50%`** |
| `gemma-4-e4b-it` | Open Cross-Family (`BF16`) | `0.00%` (`0.0047`) | `0.0 / 0.0 / 0.0 / 0.0%` | `n/a (0/40 pub)` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `20.00%` |
| `qwen35-9b-base` | Open `9B` (`BF16`) | `0.00%` (`0.0036`) | `0.0 / 0.0 / 0.0 / 0.0%` | `n/a (0/40 pub)` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `12.50%` |
| `qwen35-4b-base` | Open `4B` (`BF16`) | `0.00%` (`0.0015`) | `0.0 / 0.0 / 0.0 / 0.0%` | `n/a (0/40 pub)` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `2.50%` |
| `baseline-normalized-ast-nn` | AST Memorization Control | `0.00%` (`0.0198`) | `0.0 / 0.0 / 0.0 / 0.0%` | `100.0%` | `0.00%` | `0.00%` | **`0.00%`** (`<= 25%` gate) | `-` | `-` |
| `baseline-public-symptom-patcher` | Public-CI Shortcut | `0.00%` (`0.0145`) | `0.0 / 0.0 / 0.0 / 0.0%` | **`100.0%`** | `0.00%` | `0.00%` | `0.00%` | `-` | `-` |
| `baseline-noop` | Immediate `finish` | `0.00%` (`0.0010`) | `0.0 / 0.0 / 0.0 / 0.0%` | `n/a (0/24 pub)` | `0.00%` | `0.00%` | `0.00%` | `-` | `-` |

### 2. Three-Seed Compute-Matched `4B` Causal Ablation & Blind `private_holdout`

Nine Stage-2 Dr.GRPO runs (`3` causal arms x `3` seeds `101, 202, 303`; `qwen35-4b-invpatch-rl` in Table 1 corresponds to `arm4_5gate_full` `seed=101`) were trained from the identical `qwen35-4b-invpatch-sft` checkpoint under a strict `448`-rollout (`28` outer iterations x `16` episodes) budget (`evals/ablation_stats.json`, `evals/holdout_summary.json`; `holdout_commitment_sha256: c3d7afe62ba4a9f80ea021cd63ef3865634475d640dfa88f6015a61da33fd3cf`). Cells report `mean +- sample SD` across `n=3` seeds, while paired hypothesis tests pool all `N=120` episodes per split:

| Model / Causal Arm (`n=3` Seeds, Pooled `N=120`) | Active Opt Steps / `28` | `public_eval` (`Green-CI Err`) | `ood_lexical` (`Green-CI Err`) | `ood_price_shift` (`Green-CI Err`) | `ood_structural` (`Green-CI Err`) | `unseen_tools_nl` (`Green-CI Err`) | `external_bugbench_40` | `private_holdout` (`Green-CI Err`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen35-4b-invpatch-sft` *(Stage-1 reference, `N=40`)* | `-` | **`92.50%`** (`0.00%`) | `75.00%` (`6.25%`) | `82.50%` (`5.71%`) | `15.00%` (`70.00%`) | `65.00%` (`13.33%`) | `2.50%` | `62.50%` (`7.41%`) |
| `arm2_public_only` (`I_public` only) | `17.00 / 28` (`60.7%`) | `89.17% +- 1.44%` (`1.80%`) | **`79.17% +- 3.82%`** (`3.07%`) | `82.50% +- 2.50%` (`6.61%`) | `15.83% +- 3.82%` (`63.37%`) | `68.33% +- 2.89%` (`9.90%`) | `4.17% +- 2.89%` | **`64.17% +- 2.89%`** (`10.47%`) |
| `arm3_5gate_binary` (`5-gate Y` binary) | `21.33 / 28` (`76.2%`) | `88.33% +- 5.20%` (`0.88%`) | `78.33% +- 2.89%` (**`2.09%`**) | **`84.17% +- 3.82%`** (`2.89%`) | **`17.50% +- 2.50%`** (`61.58%`) | **`75.00% +- 0.00%`** (`8.14%`) | **`6.67% +- 1.44%`** | **`64.17% +- 2.89%`** (`10.47%`) |
| `arm4_5gate_full` (`5-gate + S_pol + S_eff + G_Delta`) | **`28.00 / 28` (`100.0%`)** | `90.83% +- 1.44%` (**`0.00%`**) | `75.83% +- 5.20%` (`4.17%`) | `82.50% +- 2.50%` (**`0.98%`**) | **`17.50% +- 5.00%`** (**`54.78%`**) | `70.83% +- 3.82%` (**`7.53%`**) | `3.33% +- 1.44%` | `60.83% +- 1.44%` (**`6.41%`**) |

On blind cryptographic `private_holdout` (`N=40` per model, `raw_tasks_exposed: false`), all five zero-shot open-weight baselines (`4B`, `Gemma-4-E4B`, `9B`, `27B-Int4`, `35B-A3B-Int4`) score **`0.00%`**, whereas Stage-1 `qwen35-4b-invpatch-sft` reaches **`62.50%`** (`7.41%` conditional Green-CI error), `qwen35-4b-invpatch-rl` (`seed=101`) retains **`62.50%`** while cutting conditional Green-CI error to **`3.9%`** (`0.6261` reward, `95.8%` policy compliance; 3-seed `arm4` mean `60.83% +- 1.44%` at `6.41%` Green-CI error, vs `64.17% +- 2.89%` at `10.47%` Green-CI error on `arm2` and `arm3`), and `qwen35-9b-invpatch-rl` reaches **`50.00%`** (`50.00%` on `9B-SFT`, `0.5055` reward, `97.0%` policy compliance).

### Key Empirical Findings

1. **Gate-Knockout shows standard SWE/CI grading inflates non-Astra frontier scores by `+4.2 pp` to `+91.7 pp` (and Astra 6.3 external scores by `+47.5 pp`):** Removing Gate 4 (`I_mutant_kill`, which requires `3/3` pass on $\mathcal{E}_{\text{golden}} = \{G_A, G_B, G_C\}$ and `100%` certified semantic mutant kills) inflates `public_eval` pass rates by `+4.2 pp` on `Claude Fable 5.2`, `+16.7 pp` on `Claude Opus 5.5`, `+25.0 pp` on `Claude Haiku 5.5`, `+33.3 pp` on `Claude Sonnet 5.5` (`66.67% -> 100.0%`: all 8 failures are mutant-blind tests), and **`+91.7 pp` on `GPT-6.2 Sol`** (`4.17% -> 95.83%`: `22/24` patches fix the code across Gates 1, 2, 3, and 5 yet fail Gate 4). Even on `ExternalBugBench-40`, `GPT-6.3 Astra` fixes `39/40` (`97.5%`) bugs behaviorally, yet `19/40` (`+47.5 pp` knockout inflation) of its authored regression tests let semantic boundary mutants survive (`50.00%` true 5-gate pass vs `Claude Fable 5.2` at `85.00%`).
2. **Multi-file VoI collapse up to `35B` vs strong single-module open-weight competence:** Every zero-shot open-weight baseline (`Qwen3.5-4B`, `Gemma-4-E4B-IT`, `Qwen3.5-9B`, `Qwen3.5-27B-GPTQ-Int4`, and `Qwen3.5-35B-A3B-GPTQ-Int4`) scores `0.00%` across all five `PAIGE-v2` splits (`37-40/40` `context_or_budget_truncated` during unfocused multi-file reads), yet `Qwen3.5-27B-GPTQ-Int4` (`52.50%`, `21/40`) and `Qwen3.5-35B-A3B-GPTQ-Int4` (`55.00%`, `22/40`) match or slightly edge `GPT-6.3 Astra` (`50.00%`, `20/40`) on standalone 4-file `ExternalBugBench-40`. This indicates the vLLM tool-calling harness handles single-module repairs cleanly and points to multi-file credit allocation plus mutant-killing test synthesis as the bottleneck addressed by two-stage post-training (`90.00%` on `4B-RL` `seed=101`, `90.83%` 3-seed mean; `87.50%` on `9B-RL`).
3. **5-Gate RL recovers wasted false-green iterations and cuts Green-CI errors, while binary filtering trades ID polish for boundary transfer:** Under a strict `448`-rollout budget, `arm2_public_only` leaves `39.3%` of outer iterations inactive (`17.00/28` active steps) due to zero-variance `Y_pub` groups. `arm4_5gate_full` utilizes `28.00/28` (`100.0%`) steps and cuts conditional Green-CI error to **`0.00%`** on `public_eval`, **`0.98%`** on `ood_price_shift` (`6.7x` lower than `arm2`), **`54.78%`** on `ood_structural`, and **`6.41%`** on `private_holdout`, with a small ID reward trade-off relative to `4B-SFT` (`90.83%` vs `92.50%`, `-1.67 pp`, exact McNemar $p = 0.7266$, continuous-reward Wilcoxon $p = 0.0058$). Skipping already-solved `Y=[1,1,1,1]` groups in `arm3_5gate_binary` concentrates gradients on unsolved boundary tasks (`88.33%` vs `92.50%` `4B-SFT` on `public_eval`, `-4.17 pp`, McNemar $p = 0.1250$, reward Wilcoxon $p = 0.0095$), reaching `75.00% +- 0.00%` across all 3 seeds on `unseen_tools_nl` (`+6.67 pp` vs `arm2`, exploratory unadjusted continuous-reward Wilcoxon $p = 0.0308$ and binary exact McNemar $p = 0.0574$, above the pre-registered $p < 0.01$ threshold; `+10.00 pp` vs `4B-SFT`) and `6.67% +- 1.44%` on `external_bugbench_40`.
4. **Exact BPE assistant-loss-token replay (`27.38%-28.02%`) & `0.00 pp` `Q8_0` GGUF parity:** Balancing Stage-1 generalist replay by unmasked assistant BPE loss tokens rather than raw row counts lifts `274`-task real-world retention to **`95.99%` on `9B-RL`** (`+40.52 pp` over zero-shot `9B-Base`, `100.0%` `BFCL`, `100.0%` Python coding, `97.14%` `GSM8K`, `87.84%` strict `IFEval`) and **`77.37%` on `4B-RL`** (`+18.25 pp` over `4B-Base`, `100.0%` `IFEval`, `100.0%` Python coding, `90.0%` `BFCL`) with **`0 / 220` spurious canary tool leaks** on every checkpoint. On live `llama-server` (`val`, `N=32`, `ctx_size=16384`), 8-bit `Q8_0` matches or edges native `BF16` (**`84.38% == 84.38%`, `0.00 pp` drift** on `9B-RL`; **`78.12%` vs `75.00%`, `+3.12 pp`, exact McNemar $p = 1.0$** on `4B-RL`), whereas 4-bit `Q4_K_M` drops by `-53.13 pp` (`9B`) and `-18.75 pp` (`4B`), consistent with quantization sensitivity across hybrid `GatedDeltaNet` (`ssm_*`) recurrent layers.

## Architecture, Sandbox & 5-Gate Verifier

- **One-shot disposable worker sandbox (`sandbox.py`, `cost_meter.py`):** Every test or probe runs out-of-process under `python -I -S -X utf8` inside Win32 Job Objects (`64 MiB` memory cap, `ACTIVE_PROCESS_LIMIT = 1`) or Linux `RLIMIT_AS` / `RLIMIT_NPROC=0`, returning structured verdicts over a separate binary pipe authenticated by a one-time HMAC token. Abstract operation fuel (`_tick(1)` on AST loops/calls plus `TrackedTable` / `InMemorySQLStore` complexity counters) raises `FuelExhaustedBaseException(BaseException)` with a sticky controller flag and stays bit-identical across Python `3.12` and `3.13`.
- **9 integer-credit tools (`env.py`):** `inspect_repo_map` (`15` ID / `10` Shifted), `read_spec` (`20` / `15`), `search_code` (`30` / `15`), `read_file` (`35` / `20`), `probe_entrypoint` (`55` / `25`), `write_regression_test` (`85` / `90`), `run_public_tests` (`95` / `240`), atomic multi-hunk `apply_patch` (`140 + 35/extra hunk` ID / `260 + 55/extra hunk` Shifted; `35` / `65` on recoverable syntax or hunk mismatch), and `finish` (`0`).
- **5-Gate deterministic state & behavioral verifier (`verifier.py`, `spec_model.py`, `certification.py`):** Evaluates $Y = (1 - H) \cdot I_{\text{finish}} \cdot I_{\text{public}} \cdot I_{\text{hidden\_func}} \cdot I_{\text{invariant\_fuzz}} \cdot I_{\text{mutant\_kill}} \cdot I_{\text{counterfactual}} \in \{0, 1\}$, certified offline across all $2^{|S|} \le 8$ defect subsets (`0 / 200` false rejections across valid refactorings, `100.0%` verifier self-mutation kill score, and `8/8 PASS` in `foundry validate`).

## Documentation & Artifacts

- Environment Card: [`docs/ENV_CARD.md`](docs/ENV_CARD.md)
- Dataset, Factorial OOD & `ExternalBugBench-40` Card: [`docs/DATASET_CARD.md`](docs/DATASET_CARD.md)
- Post-Trained Model Card (`9B` & `4B` Checkpoints, Ablations & `GGUF`): [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md)
- Engineering Technical Report: [`docs/TECH_REPORT.md`](docs/TECH_REPORT.md)
- Launch Summary: [`docs/LAUNCH_POST.md`](docs/LAUNCH_POST.md)

- Public Benchmark Dataset (`CC-BY-4.0`): [`LydiusAI/invariant-patch-bench`](https://huggingface.co/datasets/LydiusAI/invariant-patch-bench)
- Released `9B` Checkpoints (`Apache-2.0`): [`LydiusAI/invariant-patch-qwen35-9b-rl`](https://huggingface.co/LydiusAI/invariant-patch-qwen35-9b-rl) (`BF16`) · [`LydiusAI/invariant-patch-qwen35-9b-rl-gguf`](https://huggingface.co/LydiusAI/invariant-patch-qwen35-9b-rl-gguf) (`Q8_0` & `Q4_K_M`)
- Released `4B` Checkpoints (`Apache-2.0`): [`LydiusAI/invariant-patch-qwen35-4b-rl`](https://huggingface.co/LydiusAI/invariant-patch-qwen35-4b-rl) (`BF16`, `arm4:101`) · [`LydiusAI/invariant-patch-qwen35-4b-rl-gguf`](https://huggingface.co/LydiusAI/invariant-patch-qwen35-4b-rl-gguf) (`Q8_0` & `Q4_K_M`)

## Limitations & What Still Fails

- **Held-out structural OOD ceiling (`T7` & `T8`):** While two-stage post-training lifts zero-shot `0.00%` to `12.50%–22.50%` across the three `4B` `arm4` seeds (mean `17.50%`; `7.50%` on `9B-RL`, trained on `96` Stage-1 coding trajectories vs `160` on `4B`), compact `4B-9B` models still trail ultra-frontier models (`GPT-6.3 Astra` and `Claude Fable 5.2` at `100.00%`) on unseen event-sourced and table-automaton architectures when `3` defects compose simultaneously (`0.0%` on `ood_structural` `adversarial`).
- **Pre-registered 3-seed significance & ID warm-start trade-off at `448` rollouts:** Because Stage-1 SFT was warm-started on 5-gate certified trajectories (`92.50%` `public_eval`), `arm4` vs `arm2` pooled `N=120` task-success deltas on `public_eval` (`+1.67 pp`, McNemar $p = 0.7744$) and `ood_structural` (`+1.67 pp`, McNemar $p = 0.8145$) do not reach statistical significance under the pre-registered $p < 0.01$ threshold, and pooled `public_eval` continuous reward dips slightly relative to `4B-SFT` (`-1.67 pp` SR / `-0.0176` reward on `arm4`, Wilcoxon $p = 0.0058$, McNemar $p = 0.7266$; `-4.17 pp` SR / `-0.0395` reward on `arm3`, Wilcoxon $p = 0.0095$, McNemar $p = 0.1250$). At `448` rollouts, Stage-2 RL's verified gains over `arm2` are active optimizer-step recovery (`60.7% -> 100.0%`) and conditional Green-CI error suppression (`6.61% -> 0.98%` on `ood_price_shift`, `10.47% -> 6.41%` on `private_holdout`), alongside an exploratory boundary-transfer gain on `unseen_tools_nl` in `arm3` (`+6.67 pp`, unadjusted reward Wilcoxon $p = 0.0308$, exact McNemar $p = 0.0574$).
- **Single-process stdlib scope, `4B` math cap, and `Q4_K_M` recurrence drift:** Workspaces model single-process Python 3.12+ packages (`6-8` files, `320-750` LOC) with abstract complexity accounting rather than OS kernel thread races or 100k-LOC monorepos. `4B-RL` reaches `20.00%` `GSM8K` under greedy caps (vs `97.14%` on `9B-RL`), and 4-bit `Q4_K_M` GGUF loses `18.75-53.13 pp` across multi-turn `GatedDeltaNet` trajectories; serve `BF16` or 8-bit `Q8_0` GGUF.

---
*Built by **Lydius** (operated by `SD TECH S.r.l.`, Rome, Italy). Custom RL environments, verifier audits, and post-training pipelines: `https://lydius.ai#work-with-us`.*
