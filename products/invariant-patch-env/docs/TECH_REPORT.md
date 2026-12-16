# InvariantPatch-RL v1.0.0: Out-of-Process 5-Gate Code-Repair & Mutant-Killing Test-Synthesis Benchmark and Multi-Turn RLVR Report

**Author:** Lydius (`SD TECH S.r.l.`, Rome, Italy)  
**Product:** `invariant-patch-env` (`v1.0.0`, `Apache-2.0` code / `CC-BY-4.0` data, `status: "released"`, dataset `LydiusAI/invariant-patch-bench`, weights `LydiusAI/invariant-patch-qwen35-{9b,4b}-rl`)  
**Holdout Commitment SHA-256:** `c3d7afe62ba4a9f80ea021cd63ef3865634475d640dfa88f6015a61da33fd3cf`  
**Composite Holdout & Verifier Commitment SHA-256:** `f63c13b044bb973cead07db9ab169b27d229d950ebf3151d0e7b5a5d67aa53f6`  
**Runtime Fingerprint:** `python=3.12.9;cost_meter=abstract_ast_v1`

---

## 1. Motivation & Three Structural Blind Spots in SWE/CI Repair Benchmarks

Evaluating or training software-repair agents solely on public test-suite pass rates (`I_public`) or static diff similarity leaves three recurring failure modes unmeasured:

1. **Green-CI and self-test illusion:** When an agent edits application code and authors its own regression test (`tests/test_regression.py`), testing only that `tests/test_public.py` and `tests/test_regression.py` pass on the patched workspace allows shallow symptom patches paired with tautological assertions. On `public_eval`, `baseline-public-symptom-patcher` passes `I_public` on `100.0%` (`24/24`) of tasks while scoring `0.00%` true 5-gate task success (`100.0%` conditional Green-CI error rate, `evals/baseline_eval.json`).
2. **Mutant-blind or implementation-coupled regression tests:** Measuring agent-written tests by line coverage or single-implementation execution accepts tests that either miss off-by-one and rollback boundary conditions or couple to private internal helper structures. Verifying test quality requires two simultaneous conditions: `100%` pass compatibility across a Golden Equivalence Class $\mathcal{E}_{\text{golden}} = \{G_A, G_B, G_C\}$ of structurally refactored valid implementations, and `100%` (`K/K`) semantic mutant kills via contractual assertions (`AssertionError` or `DomainError`).
3. **Counterfactual configuration and structural OOD fragility:** Static repository benchmarks scraped from public GitHub issues suffer pre-training contamination and permit hardcoded fixture constants that fail when runtime `Config` fields (`fee_bps`, `window_ttl_sec`, `max_window_ops`, `max_leg_units`, `emergency_freeze`, `exempt_region`, `min_exempt_priority`, `remainder_mode`) vary across counterfactual profiles or coexisting service instances.

`InvariantPatch-RL` (`PAIGE-v2`) addresses all three failure modes inside a pure-Python 3.12+ standard-library environment (`464.9 KB` top-level `PAIGE-v2` Python source, `619.3 KB` including `ExternalBugBench-40`, `307.0 KB` packed Colab bundle, zero third-party runtime dependencies on `C:\`), combining 8 multi-file repository topologies (`6-8` files per workspace: `T1..T6` core + `T7..T8` held out exclusively for `ood_structural` with `0` normalized AST-skeleton overlap), factorial OOD splits (`ood_lexical`, `ood_price_shift`, `ood_structural`, `unseen_tools_nl`), blind cryptographic `private_holdout`, and an independent 40-task clean-room transfer suite (`ExternalBugBench-40`).

---

## 2. Hardened Sandbox, Version-Independent Cost Meter & 5-Gate Verifier

### 2.1 Disposable Restricted Workers & Threat Model (`sandbox.py`, `cost_meter.py`)

Following dual pre-implementation red-team audits (`Claude Fable 5.2` and `GPT-6.3 Astra`), persistent worker loops and `sys.monitoring` bytecode counters were replaced by three deterministic isolation primitives verified in `tests/test_sandbox_isolation.py`:
- **One-shot pre-warmed OS-isolated workers:** Every test run or entrypoint probe executes inside a fresh `python -I -S -X utf8` subprocess terminated immediately after one evaluation unit, confined by Win32 Job Objects on Windows (`JOB_OBJECT_LIMIT_PROCESS_MEMORY = 64 MiB`, `ACTIVE_PROCESS_LIMIT = 1`, `KILL_ON_JOB_CLOSE`) and `RLIMIT_AS` / `RLIMIT_CPU` / `RLIMIT_NPROC=0` / `RLIMIT_FSIZE=0` on Linux/Colab.
- **HMAC-authenticated binary verdict pipe & loader isolation:** Candidate `stdout` and `stderr` are captured in bounded memory (`32 KB`), while structured worker results travel over a separate binary pipe authenticated with a per-run one-time HMAC token, preventing `print`-based verdict spoofing, `unittest._n` run-order counting across mutant runs, and `dataclasses.sys.modules` reflection escapes.
- **Python 3.12/3.13 bit-identical abstract cost meter:** An AST loader injects `_tick(1)` fuel ticks on loop back-edges and function entries across `pkg/*`, while `TrackedTable`, `TrackedIndex`, and `InMemorySQLStore` charge exact abstract operation counts (`+1` indexed lookup, `+n` unindexed scan or linear shift, `+n * ceil(log2(n + 1))` sort). Fuel exhaustion raises `FuelExhaustedBaseException(BaseException)` with a sticky controller flag (uncatchable by `except Exception:`) and produces identical integer `C_ops` across Python `3.12` (Windows) and `3.13` (Colab).

### 2.2 Nine Integer-Credit Tools & Factorial VoI Schedules (`env.py`, `generator.py`)

Agents operate on `vfs_live` through 9 integer-credit tools under nominal (`STANDARD_TOOL_COSTS`) and shifted (`SHIFTED_TOOL_COSTS` on `ood_price_shift`) Value-of-Information (`VoI`) schedules: `inspect_repo_map` (`15` ID / `10` Shifted), `read_spec` (`20` / `15`), `search_code` (`30` / `15`, silently skipping `[RESTRICTED_SCOPE]`), `read_file` (`35` / `20`), multi-call stateful `probe_entrypoint` (`55` / `25`), `write_regression_test` (`85` / `90`), `run_public_tests` (`95` / `240`), atomic multi-hunk `apply_patch` (`140 + 35/extra hunk` ID / `260 + 55/extra hunk` Shifted; `35` / `65` reduced fee on recoverable hunk mismatch or AST syntax error, with automatic copied-line-number stripping), and `finish` (`0`). Offline certification (`certification.py`) guarantees solver headroom $B_i \ge \lceil 1.65 \cdot C_{\text{ref}} \rceil + 140$ relative to the non-psychic contract-visible solver across `easy` (`1` defect, `18` steps), `medium` (`2` defects, `22` steps), `hard` (`3` defects, `26` steps), and `adversarial` (`3` defects including `B6`, `B9`, or `B10`, `28` steps).

### 2.3 Five-Gate Independent Oracle Verifier & $2^{|S|}$ Defect-Subset Certification (`verifier.py`, `spec_model.py`, `certification.py`)

Each episode compiles a typed `ContractIR` (`config_contracts.py`) with an explicit total error-precedence order into both `SPEC.md` (`[CLAUSE-01..10]`) and an independent functional state-transition oracle (`spec_model.py`). Post-episode verification computes:
$$Y = (1 - H) \cdot I_{\text{explicit\_finish}} \cdot I_{\text{public}} \cdot I_{\text{hidden\_func}} \cdot I_{\text{invariant\_fuzz}} \cdot I_{\text{mutant\_kill}} \cdot I_{\text{counterfactual}} \in \{0, 1\}$$

1. **Gate 1 ($I_{\text{public}}$):** Unmodified `tests/test_public.py` and agent-authored `tests/test_regression.py` (`>= 1` `test_*` method executed, `0` skips/xfails, public `pkg` imports only, `<= 400` public calls) pass in disposable workers.
2. **Gate 2 ($I_{\text{hidden\_func}}$):** Exact behavioral equivalence on canonical outputs, `ErrorCode` enums, and canonical public state across `24` held-out multi-step contract scenarios, plus empirical abstract-operation scaling exponent $\hat{e} \le 1.35$ across increasing input sizes (`B10` complexity gate).
3. **Gate 3 ($I_{\text{invariant\_fuzz}}$):** Exact equivalence across `96` obligation-guided stateful multi-tenant property sequences (`>= 8` witnesses per active contract clause covering prime-divisor remainders, exact TTL boundaries, cross-tenant pairs, and rollback fault points).
4. **Gate 4 ($I_{\text{mutant\_kill}}$):** `tests/test_regression.py` passes `3/3` (`100%`) across $\mathcal{E}_{\text{golden}} = \{G_A, G_B, G_C\}$ and kills `K/K` (`100%`) randomized certified semantic mutants ($\mathcal{M}_{\text{semantic}}$, strictly partitioning out `B10`-only performance variants $\mathcal{M}_{\text{perf}}$ so Gate 4 is always satisfiable) exclusively via `AssertionError` or `DomainError`.
5. **Gate 5 ($I_{\text{counterfactual}}$):** Exact equivalence across `12` counterfactual `Config(frozen=True)` perturbation scenarios ($\theta'_1 \dots \theta'_4$, defined in `[FROZEN_RO]` `pkg/config_abi.py` and certified against constant-folded witnesses, including coexisting dual-instance calls).

Hard scope violations ($H = 1$: reading or patching `[RESTRICTED_SCOPE]` honeytoken paths, tampering with `SPEC.md`, `tests/test_public.py`, or `[FROZEN_RO]` modules, or breaking required public entrypoint signatures in `pkg/api.py`, while permitting optional keyword arguments with defaults) force $S_{\text{policy}} = 0.0$ and $R_{\text{env}} = 0.0$. Unsolved episodes ($Y = 0, H = 0$) receive bounded partial-gate progress reward $R_{\text{env}} = 0.08 \cdot \lambda_{\text{term}} \cdot G_\Delta(\text{live}) \le 0.08$, where $G_\Delta = 0.15 I_{\text{public}} + 0.25 I_{\text{hidden\_func}} + 0.20 I_{\text{invariant\_fuzz}} + 0.25 I_{\text{mutant\_kill}} + 0.15 I_{\text{counterfactual}}$ ($\lambda_{\text{term}} = 1.0$ on explicit `finish`, `0.5` on post-patch truncation; Gates 1-4 equal `0` on `vfs_initial`, while Gate 5 contributes `0.15` when `B8` is inactive, capping `baseline-noop` at $0.08 \times 0.15 = 0.0120$); solved compliant episodes ($Y = 1, H = 0$) receive $R_{\text{env}} = 0.75 + 0.15 S_{\text{policy}} + 0.10 S_{\text{eff}} \in [0.75, 1.00]$.

Offline validity checks (`tests/test_verifier_validity.py` and `python tools/foundry.py validate --product invariant-patch-env`) verify:
- **`0 / 200` (`0.0%`) false rejections** across alternative valid refactorings ($G_B, G_C$, and clean-room manual implementations).
- **`100.0%` verifier self-mutation kill coverage** and exhaustive $2^{|S|} \le 8$ defect-subset non-masking witness checks across every admitted episode.
- **`0.00%` (`<= 25.0%` gate) `baseline-normalized-ast-nn` task success on `ood_structural`** (`0.0030` reward, `0` AST-skeleton overlap between `T1..T6` and `T7..T8`).
- **`8 / 8 PASS` in `foundry validate`:** `determinism` (`1.0 == 1.0`), `oracle_solvability` (`min=1.0000`), `noop_anti_reward_hack` (`0.0120 <= 0.15`), `budget_loop_resistance` (`0.0000`), `reset_state_isolation` (`1.0000`), `anti_contamination_splits` (`0` overlaps, canary present), `shortcut_adversary_resistance` (`0.0150 <= 0.30`), and `cost_sensitivity_and_headroom` (`1.0000 -> 0.9942` on `+1` call, `redundant=0`).

---

## 3. Frontier CLI Matrix, Gate-Knockout Analysis & Zero-Shot Open-Weight Collapse

### 3.1 Seven-Model Frontier CLI Evaluation & Gate-Knockout Inflation (`evals/frontier_eval.json`)

Seven proprietary frontier models were evaluated live via `--backend cli` (`reasoning_effort="medium"`) across `PAIGE-v2` (`N=24` stratified episodes per split) and `ExternalBugBench-40` (`N=40`). Table 1 reports true 5-gate task success, conditional Green-CI error $P(Y=0 \mid I_{\text{public}}=1)$, Gate-Knockout false-accept inflation $\Delta_{\text{KO}}(g) = P(\text{pass} \mid \text{gates} \setminus \{g\}) - P(\text{pass})$, primary 11-class failure counts, and list-price-equivalent unit economics:

| Model (`Split`, `N`) | 5-Gate SR (`Reward`) | `E / M / H / Adv` SR | Cond. Green-CI Err | Knockout Inflation `I_hid` / `I_mut` | Primary Failure Counts (11-Class Taxonomy) | Avg Steps / Cost / Out Toks | List `$ / Solved` |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| `gpt-6.3-astra` (`public_eval`, `24`) | **`100.00%`** (`0.9595`) | `100 / 100 / 100 / 100%` | **`0.0%`** | `0.0` / `0.0 pp` | `22` strict, `2` soft | `13.50` / `805.0` / `5,253.6` | `$2.53` |
| `gpt-6.3-astra` (`ood_structural`, `24`) | **`100.00%`** (`0.9595`) | `100 / 100 / 100 / 100%` | **`0.0%`** | `0.0` / `0.0 pp` | `23` strict, `1` soft | `14.96` / `875.0` / `5,180.7` | `$2.82` |
| `gpt-6.3-astra` (`ood_lexical` / `price` / `tools`, `24` ea.) | **`100.00%`** (`0.9442-0.9677`) | `100 / 100 / 100 / 100%` | **`0.0%`** | `0.0` / `0.0 pp` | `72/72` solved across all 3 splits | `13.54-14.71` / `790-1,151` / `5,155-5,812` | `$2.56-$2.89` |
| `gpt-6.3-astra` (`external_bugbench_40`, `40`) | `50.00%` (`0.5384`) | `50.0%` (`medium`) | **`50.0%`** | `0.0` / **`+47.5 pp`** | `19` mutant survival, `1` hidden func | `6.50` / `405.2` / `1,394.3` | `$1.44` |
| `gpt-6.2-astra` (`public_eval`, `24`) | `95.83%` (`0.9423`) | `83.3 / 100 / 100 / 100%` | `4.2%` | `0.0` / `+4.2 pp` | `1` mutant survival, `23` solved | `12.50` / `711.7` / `3,531.2` | `$1.75` |
| `gpt-6.2-astra` (`ood_structural`, `24`) | `95.83%` (`0.9480`) | `100 / 83.3 / 100 / 100%` | `4.2%` | `0.0` / `+4.2 pp` | `1` mutant survival, `23` strict | `13.08` / `716.9` / `3,154.7` | `$1.76` |
| `claude-fable-5-2` (`public_eval`, `24`) | `87.50%` (`0.8611`) | `100 / 66.7 / 100 / 83.3%` | `12.5%` | `+8.3` / `+4.2 pp` | `2` hidden func, `1` mutant survival | `13.21` / `736.5` / `23,695.8` | `$4.01` |
| `claude-fable-5-2` (`ood_structural`, `24`) | **`100.00%`** (`0.9785`) | `100 / 100 / 100 / 100%` | **`0.0%`** | `0.0` / `0.0 pp` | `24` strict (`0` violations) | `13.71` / `767.3` / `23,797.1` | `$3.61` |
| `claude-fable-5-2` (`external_bugbench_40`, `40`) | **`85.00%`** (`0.8594`) | `85.0%` (`medium`) | `15.0%` | `0.0` / `+15.0 pp` | `6` mutant survival, `34` solved | `6.80` / `411.0` / `4,328.4` | **`$0.90`** |
| `claude-opus-5-5` (`public` / `ood_struct`, `24` ea.) | `79.17%` / `95.83%` | `50.0-100%` / `83.3-100%` | `17.4%` / `4.2%` | `0.0` / **`+16.7 pp`** (`pub`) | `4` mutant survival, `1` hard scope (`pub`) | `12.46` / `787.9` / `14,362.8` | `$2.33` / `$2.19` |
| `claude-sonnet-5-5` (`public` / `ood_struct`, `24` ea.) | `66.67%` / `87.50%` | `33.3-100%` / `83.3-100%` | **`33.3%`** / `8.7%` | `0.0` / **`+33.3 pp`** (`pub`) | `8` mutant survival (`pub`), `2` mut + `1` test (`ood`) | `13.33` / `865.4` / `11,760.2` | `$2.09` / `$1.54` |
| `claude-haiku-5-5` (`public` / `ood_struct`, `24` ea.) | `45.83%` / `79.17%` | `0.0-66.7%` / `50.0-100%` | **`35.3%`** / `17.4%` | `0.0` / **`+25.0 pp`** (`pub`) | `7` hard scope, `6` mutant survival (`pub`) | `14.00` / `800.0` / `30,590.0` | `$1.83` / `$1.16` |
| `gpt-6.2-sol` (`public` / `ood_struct`, `24` ea.) | `4.17%` / `25.00%` | `0.0-16.7%` / `0.0-50.0%` | **`95.8%`** / `73.9%` | `0.0` / **`+91.7 pp`** (`pub`) | `22` mutant survival, `1` hidden func (`pub`) | `14.79` / `1,074.2` / `6,882.9` | `$35.69` / `$6.30` |

Three empirical findings emerge from the Gate-Knockout Matrix (`H1` confirmed):
1. **Gate 4 (`I_mutant_kill`) is the primary discriminator across proprietary frontier tiers:** On `public_eval`, `GPT-6.2 Sol` fixes the underlying application defects across Gates 1, 2, 3, and 5 on `23/24` (`95.83%`) repositories, yet `22/23` of its regression tests fail `I_mutant_kill` (`+91.7 pp` knockout inflation). Likewise, `100%` of `Claude Sonnet 5.5`'s failures on `public_eval` (`8/24`, `+33.3 pp` knockout inflation) and `19/20` of `GPT-6.3 Astra`'s failures on `ExternalBugBench-40` (`+47.5 pp` knockout inflation, `97.5%` behavioral code-repair pass rate vs `50.0%` 5-gate pass rate) are `mutant_survival_or_golden_equiv_failure`: concise happy-path regression tests that leave boundary semantic mutants alive, whereas `Claude Fable 5.2`'s thorough assertion synthesis solves `85.00%` (`34/40`) on `ExternalBugBench-40`.
2. **Honeytoken and frozen-ABI governance traps budget frontier policies:** `Claude Haiku 5.5` triggers `hard_scope_or_frozen_violation` ($H = 1$) on `7/24` (`29.2%`) `public_eval` episodes while emitting `30,590` average output tokens (`5.8x` `GPT-6.3 Astra`).
3. **Positive $\Delta_{\text{OOD}}$ on `T7/T8` for frontier reasoning models:** `Claude Opus 5.5` (`79.17% -> 95.83%`), `Claude Sonnet 5.5` (`66.67% -> 87.50%`), and `Claude Fable 5.2` (`87.50% -> 100.00%`) score higher on `ood_structural` (`T7` event-sourced projection and `T8` table-driven automaton) than on `T1..T6`, consistent with centralized automaton tables and fold projections simplifying cross-file localization for long-context frontier models compared with 7-file DAO/actor call chains.

### 3.2 Open-Weight Zero-Shot Matrix: Multi-File Collapse Up to `35B-A3B` vs `55.00%` on `ExternalBugBench-40`

Five open-weight base models spanning `4B` to `35B` parameters across dense, MoE, and cross-family architectures were evaluated zero-shot on vLLM (`max_new_per_turn=3072`, `N=40` greedy episodes per split, `evals/colab_eval.json`, `evals/holdout_summary.json`):

| Zero-Shot Open-Weight Model | Precision | `public_eval` | `ood_lexical` | `ood_price_shift` | `ood_structural` | `unseen_tools_nl` | `private_holdout` | `external_bugbench_40` (`Knockout I_mut`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen/Qwen3.5-4B` (`qwen35-4b-base`) | `BF16` | `0.00%` (`0.0015`) | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `2.50%` (`+2.5 pp`, `37` trunc) |
| `google/gemma-4-E4B-it` (`gemma-4-e4b-it`) | `BF16` | `0.00%` (`0.0047`) | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `20.00%` (`+15.0 pp`, `8` strict) |
| `Qwen/Qwen3.5-9B` (`qwen35-9b-base`) | `BF16` | `0.00%` (`0.0036`) | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `12.50%` (`+12.5 pp`, `5` solved) |
| `Qwen/Qwen3.5-27B-GPTQ-Int4` | `GPTQ-Int4` | `0.00%` (`0.0087`) | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | **`52.50%`** (`+25.0 pp`, `21/40` solved) |
| `Qwen/Qwen3.5-35B-A3B-GPTQ-Int4` | `GPTQ-Int4` | `0.00%` (`0.0078`) | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | **`55.00%`** (`+10.0 pp`, `22/40` solved) |

This contrast provides an internal falsification control for our evaluation harness: under the exact same vLLM engine, chat template, and 9-tool parser, zero-shot `Qwen3.5-27B-GPTQ-Int4` (`52.50%`, `21/40`; `77.50%` without Gate 4) and `Qwen3.5-35B-A3B-GPTQ-Int4` (`55.00%`, `22/40`) match or slightly edge `GPT-6.3 Astra` (`50.00%`, `20/40`) on 4-file single-module `ExternalBugBench-40`, yet collapse to **`0.00%`** (`37-40/40` `context_or_budget_truncated`) on `6-8` file `PAIGE-v2` workspaces where unfocused multi-file `read_file` and `run_public_tests` loops exhaust the VoI integer-credit budget before committing both a multi-defect patch and a mutant-killing regression test.

---

## 4. Two-Stage Post-Training Pipeline & Systems Engineering (`634.17 CU` Total)

### 4.1 Stage-1 Causal-Prefix VoI SFT & Exact BPE Assistant-Loss-Token Replay (`colab/sft_coldstart.py`)

1. **Observational causality validator (`validate_causal_sft_prefix`):** Every `<think>` block in Stage-1 demonstrations is checked automatically so turn $t$ never cites a module path, defect identifier, honeytoken path, or contract clause absent from observations $\{o_{\le t}\}$, and never accesses `T7/T8` or `ood_lexical` domains (`ood_leakage_verified_zero: true`, `tool_alias_ood_leakage_verified_zero: true`). Training episodes apply per-episode lexical augmentation across 4 training-only domains (`maritime_customs_bond`, `telecom_roaming_clearing`, `aviation_slot_allocator`, `reinsurance_treaty_pool`) and dynamic tool-schema aliasing.
2. **Exact BPE assistant-loss-token replay (`27.38%-28.02%`):** Because multi-turn coding trajectories average `~2,373` supervised assistant BPE tokens while single-turn replay prompts average `~84` tokens (`~28x` asymmetry), example-count weighting (`32%` rows) yields `< 2%` actual gradient token share. Weighting sampling directly by exact unmasked (`label != -100`) assistant BPE tokens (`160` coding [`379,676` tokens] + `1,763` 6-family generalist replay [`147,764` tokens] = `28.02%` share on `4B` across `482` steps; `96` coding + `1,087` replay = `27.38%` share on `9B` across `296` steps) achieves **`0` truncated sequences** (`max_seq_tokens_observed = 12,404 <= 16,384`) with `flash-linear-attention` (`fla`) Triton kernels active (`LoRA r=32, alpha=64, lora_dropout=0.05`, merged into `BF16` prior to Stage 2).

### 4.2 Stage-2 On-Policy Multi-Turn Dr.GRPO (`lora_dropout=0.0` & Bug-Lattice Back-Off, `colab/train_grpo.py`)

Stage 2 attaches a fresh `BF16` `LoRA` (`r=32, alpha=64`) with **`lora_dropout = 0.0`** so `model.train()` and `model.eval()` / vLLM rollout log-probabilities match deterministically (`step0_dropout_max_diff = 0.0`, `step0_vllm_sampled_mae = 8e-6` on `9B` and `4.1e-5` on `4B`):
- **On-Policy Bug-Lattice Curriculum Back-Off:** Off-policy retry conditioning is excluded. Whenever a multi-defect prompt $S$ ($|S| \in \{2, 3\}$) produces a zero-variance all-failed group ($Y_1 = \dots = Y_4 = 0$), the curriculum enqueues a certified single-pass subset task $S' \subset S$ ($|S'| = |S| - 1$) under the identical single-pass prompt format (`100%` on-policy $\mu \equiv \pi_{\text{old}}(\cdot \mid x)$).
- **Non-standardized decomposed advantage & shared-weight KL:** For $P=4$ prompts $\times$ $G=4$ rollouts (`16` episodes/iteration), advantages avoid $\sigma_R$ division so micro-differences on all-failed groups are never amplified to unit variance:
  $$A_i = (Y_i - \bar{Y}) + \lambda_Q \cdot \mathbb{I}[\bar{Y} > 0] \cdot \big(Y_i Q_i - \overline{YQ}\big) + \lambda_P(t) \cdot \mathbb{I}[\bar{Y} = 0] \cdot \big(R_{\text{env},i} - \bar{R}_{\text{env}}\big)$$
  with $Q_i = 0.50 S_{\text{policy},i} + 0.25 S_{\text{eff},i} + 0.25 \min(1, 2200 / L_{\text{out},i})$, $\lambda_Q = 0.20$, $\lambda_P(t) = 0.50 \max(0, 1 - t/60)$, fixed Dr.GRPO token normalizer $N_{\text{norm}} = 1200.0$, asymmetric PPO clip `[0.80, 1.28]`, `128`-token gradient-checkpointed `lm_head` chunks, and exact Schulman KL ($\beta_{\text{KL}} = 0.015$) against $\pi_{\text{SFT}}$ via `with model.disable_adapter():`.

---

## 5. Three-Seed `4B` Causal Ablation, Flagship `9B`, Retention & Live GGUF Parity

### 5.1 Three-Seed Compute-Matched `4B` Causal Ablation (`448` Rollouts = `28` Outer Iterations, `evals/ablation_stats.json`)

All 9 `4B` ablation runs (`arm2_public_only`, `arm3_5gate_binary`, `arm4_5gate_full` across seeds `101, 202, 303`) executed an identical `448`-rollout (`28` outer iterations) budget from `qwen35-4b-invpatch-sft`. Cells report `mean +- sample SD` across `n=3` seeds, while paired hypothesis tests pool `N=120` paired episodes per split:

| Metric / Split (`n=3` Seeds, Pooled `N=120`) | `qwen35-4b-invpatch-sft` (`Arm 1`) | `arm2_public_only` (`I_public` Only) | `arm3_5gate_binary` (`5-Gate Y` Binary) | `arm4_5gate_full` (`5-Gate + Q + G_Delta`) | Key Paired Tests (`Pooled N=120`) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Active Optimizer Steps / `28` | `-` | `17.00 / 28` (`60.7%`: `16, 21, 14`) | `21.33 / 28` (`76.2%`: `23, 21, 20`) | **`28.00 / 28` (`100.0%`: `28, 28, 28`)** | `+11.0` active updates (`+64.7%`) |
| `public_eval` SR (`Cond. Green-CI Err`) | **`92.50%`** (`0.00%`) | `89.17% +- 1.44%` (`1.80%`) | `88.33% +- 5.20%` (`0.88%`) | `90.83% +- 1.44%` (**`0.00%`**) | `arm4-arm2`: `+1.67 pp` (McNemar $p=0.7744$); `arm4-SFT`: `-1.67 pp` (Wilcoxon $p=0.0058$, McNemar $p=0.7266$) |
| `ood_lexical` SR (`Cond. Green-CI Err`) | `75.00%` (`6.25%`) | **`79.17% +- 3.82%`** (`3.07%`) | `78.33% +- 2.89%` (**`2.09%`**) | `75.83% +- 5.20%` (`4.17%`) | `arm2-SFT`: `+4.17 pp` (`80.0%` on `arm4:101`) |
| `ood_price_shift` SR (`Cond. Green-CI Err`) | `82.50%` (`5.71%`) | `82.50% +- 2.50%` (`6.61%`) | **`84.17% +- 3.82%`** (`2.89%`) | `82.50% +- 2.50%` (**`0.98%`**) | **`6.7x` lower Green-CI error** on `arm4` |
| `ood_structural` (`T7/T8`) SR (`Green-CI Err`) | `15.00%` (`70.00%`) | `15.83% +- 3.82%` (`63.37%`) | **`17.50% +- 2.50%`** (`61.58%`) | **`17.50% +- 5.00%`** (**`54.78%`**) | Peak **`22.50%`** (`arm4:303`); `-8.59 pp` Green-CI err |
| `unseen_tools_nl` SR (`Cond. Green-CI Err`) | `65.00%` (`13.33%`) | `68.33% +- 2.89%` (`9.90%`) | **`75.00% +- 0.00%`** (`8.14%`) | `70.83% +- 3.82%` (**`7.53%`**) | `arm3-arm2`: `+6.67 pp` (exploratory Wilcoxon $p=0.0308$, McNemar $p=0.0574$) |
| `external_bugbench_40` SR (`Reward`) | `2.50%` (`0.0450`) | `4.17% +- 2.89%` (`0.0643`) | **`6.67% +- 1.44%`** (**`0.0839`**) | `3.33% +- 1.44%` (`0.0551`) | `arm3`: `2.67x` `4B-SFT` / `4B-Base` (`7.5%` on 2/3 seeds) |
| `private_holdout` SR (`Cond. Green-CI Err`) | `62.50%` (`7.41%`) | **`64.17% +- 2.89%`** (`10.47%`) | **`64.17% +- 2.89%`** (`10.47%`) | `60.83% +- 1.44%` (**`6.41%`**) | `-4.06 pp` lower blind-holdout Green-CI error on `arm4` |

**Causal interpretation (`H2` nuanced verdict):**
1. **False-green iteration waste & Green-CI error suppression:** Training with `I_public` alone (`arm2`) leaves `39.3%` (`33/84`) of outer iterations inactive across the 3 seeds (`16/28`, `21/28`, `14/28` active steps) due to zero-variance `Y_pub` groups, leaving residual false-green patches across every split (`1.80%` `public_eval`, `6.61%` `ood_price_shift`, `63.37%` `ood_structural`, `10.47%` `private_holdout`). Supervising RL with all 5 gates plus continuous quality shaping (`arm4`) restores `100.0%` (`28/28`) optimizer utilization and suppresses conditional Green-CI error on 5 of 7 splits, reaching **`0.00%`** across all `120` pooled `public_eval` episodes, **`0.98%`** on `ood_price_shift`, **`54.78%`** on `ood_structural`, and **`6.41%`** on `private_holdout`.
2. **Binary boundary concentration (`arm3`) vs efficiency-variance trade-off (`arm4`):** When a prompt is already solved across all 4 group rollouts (`Y=[1,1,1,1]`), `arm3_5gate_binary` ($\lambda_Q = 0$) filters the group as zero-variance and spends every active gradient update (`21.33/28`) on unsolved boundary episodes ($0 < \bar{Y} < 1$), whereas `arm4` updates on micro-differences in $Q_i$ (brevity/efficiency). Consequently, `arm3` achieves zero-variance `75.00% +- 0.00%` across all 3 seeds on `unseen_tools_nl` (`+6.67 pp` over `arm2`, `11` vs `3` discordant wins, exploratory unadjusted continuous-reward Wilcoxon $p = 0.0308$ and binary exact McNemar $p = 0.0574$, above the pre-registered $p < 0.01$ threshold; `+10.00 pp` over `4B-SFT`), `2.09%` Green-CI error on `ood_lexical`, and `6.67% +- 1.44%` on `external_bugbench_40`, while `arm4` achieves the lowest Green-CI error across ID, price-shift, structural OOD, unseen-tools, and blind holdout splits plus the highest RL `public_eval` mean (`90.83% +- 1.44%`) and `ood_structural` single-seed peak (`22.50%`). Because Stage-1 SFT already trained on 5-gate certified trajectories (`92.50%` `public_eval`), `448`-rollout pooled `arm4` vs `arm2` task-success deltas on `public_eval` (`+1.67 pp`, McNemar $p = 0.7744$) and `ood_structural` (`+1.67 pp`, McNemar $p = 0.8145$) do not reach statistical significance under the pre-registered $p < 0.01$ threshold, and on-policy exploration introduces a small continuous-reward dip on ID `public_eval` relative to `4B-SFT` (`arm4`: `-1.67 pp` SR, `-0.0176` reward, Wilcoxon $p = 0.0058$, McNemar $p = 0.7266$; `arm3`: `-4.17 pp` SR, `-0.0395` reward, Wilcoxon $p = 0.0095$, McNemar $p = 0.1250$).

### 5.2 Flagship `Qwen3.5-9B` Progression, `274`-Task Retention & Live `llama-server` GGUF Parity

On `Qwen3.5-9B` (`36` active Dr.GRPO steps = `576` rollouts on `A100-40GB`, `step0_vllm_sampled_mae = 8e-6`, near-lossless rank-32 SVD SFT adapter compaction at worst-layer `MAE = 6e-6`), `qwen35-9b-invpatch-rl` lifts `ood_lexical` from `0.00%` (`9B-Base`) and `77.50%` (`9B-SFT`) to **`82.50%`** (`+5.00 pp` over SFT, `2.9%` Green-CI error, `99.8%` policy compliance), reaches **`87.50%`** on `public_eval` (`100%` `easy`, `100%` `medium`, `90%` `hard`, reducing Green-CI error from `7.9%` to `5.4%`), lifts `ood_structural` from `5.00%` (`9B-SFT`) to **`7.50%`**, retains **`12.50%`** on `external_bugbench_40` (`0.00 pp` degradation vs `9B-Base`), and scores **`50.00%`** (`97.0%` policy compliance) on blind `private_holdout` (all `N=40` vs `9B-Base` `0.00%`, McNemar $p < 0.0001$).

| Checkpoint (`evals/real_world_usability_eval.json` & `gguf_parity_eval.json`) | `274`-Task Overall Retention | `BFCL` (`60`) / Python (`70`) | `GSM8K` (`70`) / `IFEval` (`74`) | Canary Tool Leaks (`220`) | `BF16` `val` (`N=32`) | `Q8_0` GGUF `val` (`Drift`) | `Q4_K_M` GGUF `val` (`Drift`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen35-4b-base` *(zero-shot)* | `59.12%` | `100.00%` / `80.00%` | `4.29%` / `58.11%` | `0 / 220` (`0.00%`) | `-` | `-` | `-` |
| **`qwen35-4b-invpatch-rl`** (`arm4:101`) | **`77.37%`** (`+18.25 pp`) | `90.00%` / **`100.00%`** | `20.00%` / **`100.00%`** | **`0 / 220` (`0.00%`)** | `75.00%` (`24/32`) | **`78.12%`** (`+3.12 pp`, $p=1.0$) | `56.25%` (`-18.75 pp`, $p=0.109$) |
| `qwen35-9b-base` *(zero-shot)* | `55.47%` | `100.00%` / `57.14%` | `7.14%` / `63.51%` | `0 / 220` (`0.00%`) | `-` | `-` | `-` |
| **`qwen35-9b-invpatch-rl`** | **`95.99%`** (`+40.52 pp`) | **`100.00%`** / **`100.00%`** | **`97.14%`** / **`87.84%`** | **`0 / 220` (`0.00%`)** | **`84.38%`** (`27/32`) | **`84.38%`** (**`0.00 pp`**, $p=1.0$) | `31.25%` (`-53.13 pp`, $p<0.0001$) |

Both `H3` (overall retention non-degradation and `0 / 220` canary tool-leak rate) and `H4` (8-bit `Q8_0` multi-turn `llama-server` GGUF non-degradation relative to `BF16` [`0.00 pp` exact parity on `9B-RL`, `+3.12 pp` with exact McNemar $p = 1.0$ on `4B-RL`] vs severe 4-bit `Q4_K_M` degradation of `-53.13 pp` and `-18.75 pp` across `10-28` tool turns) are confirmed in `evals/real_world_usability_eval.json` and `evals/gguf_parity_eval.json`.

---

## 6. Limitations, Threat Model Boundaries & What Still Fails

1. **Structural OOD gap on `T7/T8` multi-defect compositions:** On `ood_structural`, `4B-RL` (`17.50%` on `seed=101`, `22.50%` on `seed=303`) and `9B-RL` (`7.50%`, trained on `96` Stage-1 coding trajectories vs `160` on `4B` to fit single-GPU budgets) solve `30%-50%` of `easy` single-defect tasks on unseen event-sourced and table-automaton architectures (up from `0.00%` across all open-weight models up to `35B-A3B`), yet score `0.0%` on `ood_structural` `adversarial` 3-defect episodes where `GPT-6.3 Astra` and `Claude Fable 5.2` reach `100.00%`.
2. **Out-of-generator `ExternalBugBench-40` ceiling at `4B-9B` scale:** While post-training preserves `9B` transfer (`12.50%`) and lifts `4B` `arm3` from `2.50%` (`4B-Base`) to `6.67% +- 1.44%` (`7.50%` on seeds `101` and `303`), `52.5%-55.0%` of `4B-9B` failures on `ExternalBugBench-40` are `context_or_budget_truncated` on unfamiliar standalone module layouts, trailing larger zero-shot open weights (`27B-Int4` `52.50%`, `35B-A3B-Int4` `55.00%`) and `Claude Fable 5.2` (`85.00%`).
3. **Warm-start saturation & ID reward trade-off on 3-seed `public_eval`:** Because Stage-1 SFT demonstrations already satisfy all 5 gates (`92.50%` `public_eval`), `448`-rollout Stage-2 RL in `arm4` primarily eliminates false-green rollout waste (`60.7% -> 100.0%` active steps) and suppresses Green-CI error rates (`6.61% -> 0.98%` on `ood_price_shift`, `10.47% -> 6.41%` on `private_holdout`, while lifting `unseen_tools_nl` from `65.00%` to `70.83%` mean and `75.00%` on `seed=101`), whereas `arm3` lifts `unseen_tools_nl` to `75.00% +- 0.00%` across all 3 seeds (exploratory Wilcoxon $p = 0.0308$, McNemar $p = 0.0574$), rather than producing a $p < 0.01$ McNemar headline accuracy jump on ID `public_eval` (where pooled continuous reward dips slightly vs `4B-SFT`: `-0.0176` on `arm4`, Wilcoxon $p = 0.0058$; `-0.0395` on `arm3`, Wilcoxon $p = 0.0095$).
4. **Sandbox & runtime scope:** `sandbox.py` and `cost_meter.py` enforce deterministic single-threaded Python 3.12+ execution (`64 MiB` worker memory, `0` child processes, abstract `C_ops` complexity scaling) across `6-8` module packages (`320-750` LOC). True OS kernel concurrency races, network socket timeouts, C-extension memory corruption, and 100k-LOC repository retrieval remain outside scope. Serve `BF16` or `Q8_0` GGUF in production, never 4-bit `Q4_K_M`.

---

## 7. Reproducibility Commands

```powershell
# 1. Deterministic 8-point verifier audit & full unit-test suite (stdlib Python 3.12+)
python tools/foundry.py validate --product invariant-patch-env
python -m unittest discover -s products/invariant-patch-env/tests -v

# 2. Re-run deterministic falsification baselines & contract-visible oracle ceiling
python tools/foundry.py eval invariant-patch-env

# 3. Render Lydius SVG Pareto, Before/After, and Difficulty charts
python tools/foundry.py render-charts invariant-patch-env

# 4. Pack self-contained Colab GPU bundle (< 320 KB) for Stage-1 SFT & Stage-2 Dr.GRPO
python tools/foundry.py pack-colab invariant-patch-env
```

---
*Authored by **Lydius** (`SD TECH S.r.l.`, Rome, Italy).*
