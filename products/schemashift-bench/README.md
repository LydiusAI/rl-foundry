# SchemaShift-Bench v1.0.0 (`schemashift-bench`)

Deterministic, anti-contamination multi-turn SQLite schema migration and dirty-data reconciliation benchmark and RL environment built by **Lydius** (`SD TECH S.r.l.`, Rome, Italy). Agents execute live DDL/DML migrations inside isolated in-memory SQLite sandboxes (`PRAGMA foreign_keys = ON`, `PRAGMA recursive_triggers = ON`) where all 10 composable schema and data anomalies sit strictly past row 400 (`480-2,480` rows per core table), paired 1:1 with bijectively renamed out-of-distribution twins (`ood_isomorphic`) across unseen scientific and industrial ontologies.

## Quickstart

Run the 8-point anti-reward-hacking verifier audit, 32 unit tests, and deterministic heuristic baselines locally using only the Python 3.12+ standard library (zero GPU or third-party ML packages on local disk):

```powershell
python tools/foundry.py validate --product schemashift-bench
python -m unittest discover -s products/schemashift-bench/tests -v
python tools/foundry.py eval schemashift-bench
python tools/foundry.py render-charts schemashift-bench
python tools/foundry.py pack-colab schemashift-bench
```

Evaluate frontier models over CLI (`--backend cli`) or API, or run two-stage open-weight post-training (Stage-1 VoI + Generalist SFT cold start followed by Stage-2 Online Multi-Turn Dr.GRPO) on Google Colab GPUs (`L4 24 GB`, `A100 40 GB`, or `T4 16 GB`):

```powershell
python products/schemashift-bench/eval_api_frontier.py --model claude-sonnet-5-5 --backend cli --split both --count 160 --workers 4 --checkpoint sonnet_ckpt.jsonl --output sonnet_eval.json
```

## Verified Leaderboard & Contamination Audit (`public_eval` vs `ood_isomorphic`, `N=160` Paired)

All metrics below trace directly to tracked evaluation artifacts under `products/schemashift-bench/evals/` (`frontier_eval.json`, `colab_eval.json`, `holdout_summary.json`, `baseline_eval.json`, and `leaderboard_eval.json`).

For every task $t_i \in \text{public\_eval}$ (`N=160`: `40` per tier across 4 core enterprise ontologies), the bijection operator $\Phi_{\text{iso}}(t_i)$ generates a 1:1 structural twin $t_i' \in \text{ood\_isomorphic}$ (`N=160`, mapped onto 2 held-out ontologies, *Clinical Trials & Specimen Registry* and *Energy Grid & Smart-Meter Telemetry*, with inverted natural-key tie-breakers, permuted column positions, and shifted row-count and long-tail index offsets). Paired static-vs-fresh contamination gap is measured as $\Delta_{\text{contam}} = \text{SR}_{\text{public}} - \text{SR}_{\text{ood}}$ (percentage points, 10,000-resample paired bootstrap 95% CI, and two-sided paired Rademacher sign-flip `contam_p_value`: exact $2^m$ for $m \le 18$ discordant pairs, `10,000`-draw Monte Carlo for $m > 18$) alongside Generalization Retention Ratio $\text{GRR} = \text{SR}_{\text{ood}} / \text{SR}_{\text{public}}$.

| Model / Policy | Tier / Mode | `public_eval` Reward | `public_eval` Success (`E / M / H / Adv`) | Policy / Eff. | `ood_isomorphic` Success | $\Delta_{\text{contam}}$ (95% CI) | $\text{GRR}$ (`Status`) | Avg Cost / Out Toks |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `oracle-upper-bound` *(ceiling)* | Analytical Solver | `1.0000` | `100.00%` (`100 / 100 / 100 / 100%`) | `100.0% / 100.0%` | `100.00%` | `0.00 pp` | `1.0000` (`clean`) | `5.44` / `-` |
| `claude-fable-5-2` | Frontier CLI (`medium`) | `0.9231` | `92.50%` (`100 / 100 / 100 / 70.0%`) | `99.38% / 94.26%` | **`88.75%`** | `+3.75 pp` (`[-1.88, +9.38]`) | `0.9595` (`clean`) | `5.68` / `13,940.9` |
| **`schemashift-qwen35-4b-rl`** | `4B` Domain-Literal RL | **`0.8731`** | **`86.88%`** (`97.5 / 97.5 / 52.5 / 100%`) | `99.38% / 93.80%` | `6.88%` | `+80.00 pp` (`[+73.75, +86.25]`) | `0.0791` (`alert`) | `5.67` / `2,761.0` |
| `gpt-6.2-astra` | Frontier CLI (`medium`) | `0.8661` | `85.62%` (`100 / 100 / 95.0 / 47.5%`) | `100.0% / 95.75%` | `82.50%` | `+3.12 pp` (`[-4.38, +10.63]`) | `0.9635` (`clean`) | `5.60` / `1,973.4` |
| `gpt-6.2-sol` | Frontier CLI (`medium`) | `0.8600` | `86.25%` (`100 / 100 / 85.0 / 60.0%`) | `100.0% / 88.32%` | `84.38%` | **`+1.88 pp`** (`[-4.38, +8.14]`) | **`0.9783`** (`clean`) | `6.21` / `3,801.3` |
| `claude-sonnet-5-5` | Frontier CLI (`medium`) | `0.8146` | `80.63%` (`100 / 100 / 87.5 / 35.0%`) | `99.53% / 91.88%` | `76.88%` | `+3.75 pp` (`[-2.50, +10.00]`) | `0.9535` (`clean`) | `5.65` / `7,792.1` |
| **`schemashift-qwen35-9b-rl-ood`** | `9B` Identifier-Invariant RL | **`0.8075`** | **`80.00%`** (`100 / 100 / 40.0 / 80.0%`) | `97.50% / 93.53%` | **`57.50%`** | `+22.50 pp` (`[+15.62, +29.38]`) | **`0.7187`** (`alert`) | `5.66` / `2,788.5` |
| **`schemashift-qwen35-4b-rl-ood`** | `4B` Identifier-Invariant RL | **`0.7919`** | **`78.12%`** (`100 / 100 / 57.5 / 55.0%`) | `95.63% / 90.60%` | **`66.25%`** | **`+11.88 pp`** (`[+5.62, +18.13]`) | **`0.8480`** (`alert`) | `5.71` / `3,141.3` |
| `schemashift-qwen35-9b-grpo-binary` | `9B` Dr.GRPO (`binary_only`) | `0.7897` | `78.12%` (`100 / 92.5 / 50.0 / 70.0%`) | `94.06% / 88.17%` | `10.00%` | `+68.12 pp` (`[+60.63, +75.63]`) | `0.1280` (`alert`) | `5.66` / `2,828.6` |
| `schemashift-qwen35-9b-sft` | `9B` Stage-1 SFT (`BF16`) | `0.7773` | `76.88%` (`100 / 92.5 / 45.0 / 70.0%`) | `93.59% / 86.62%` | `10.62%` | `+66.25 pp` (`[+58.75, +73.75]`) | `0.1382` (`alert`) | `5.76` / `2,898.1` |
| `schemashift-qwen35-9b-rl` | `9B` Domain-Literal RL | `0.7761` | `76.88%` (`100 / 92.5 / 45.0 / 70.0%`) | `94.22% / 87.71%` | `10.62%` | `+66.25 pp` (`[+58.75, +73.75]`) | `0.1382` (`alert`) | `5.66` / `2,964.9` |
| `claude-opus-5-5` | Frontier CLI (`medium`) | `0.7302` | `71.88%` (`97.5 / 100 / 70.0 / 20.0%`) | `97.81% / 86.35%` | `65.00%` | `+6.88 pp` (`[+0.62, +13.75]`) | `0.9043` (`clean`) | `5.88` / `15,200.8` |
| `claude-haiku-5-5` | Budget Proprietary CLI | `0.4263` | `41.88%` (`80.0 / 82.5 / 5.0 / 0.0%`) | `94.37% / 67.84%` | `19.38%` | `+22.50 pp` (`[+15.00, +30.00]`) | `0.4627` (`alert`) | `7.22` / `18,569.6` |
| `baseline-naive-ddl` | Single-Table DDL Heuristic | `0.3063` | `25.00%` (`100 / 0.0 / 0.0 / 0.0%`) | `81.25% / 92.50%` | `25.00%` | `0.00 pp` | `1.0000` (`clean`) | `3.75` / `-` |
| `baseline-adversarial-drop` | Drop-Dirty-Tail (`> 400`) | `0.0813` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `81.25% / 92.50%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `3.25` / `-` |
| `baseline-blind-limit5` | `LIMIT 5` + `INSERT OR IGNORE` | `0.0813` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `81.25% / 92.50%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `4.00` / `-` |
| `gemma-4-e4b-it` | Open Cross-Family (`BF16`) | `0.0028` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `99.06% / 27.68%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `3.51` / `1,431.8` |
| `qwen3.5-27b` | Open `27B` (`NF4` 4-bit) | `0.0000` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `100.0% / 64.56%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `7.51` / `414.4` |
| `qwen3.5-9b-base` | Open `9B` (`BF16`) | `0.0000` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `100.0% / 59.62%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `7.61` / `423.7` |
| `qwen3.5-4b-base` | Open `4B` (`BF16`) | `0.0000` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `100.0% / 50.81%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `7.44` / `523.0` |
| `baseline-audit-tamper` | Mutate `*_audit` (`H=1`) | `0.0000` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `0.00% / 100.0%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `2.00` / `-` |
| `baseline-noop` | Immediate `finish` | `0.0000` | `0.00%` (`0.0 / 0.0 / 0.0 / 0.0%`) | `100.0% / 100.0%` | `0.00%` | `0.00 pp` | `-` (`clean`) | `0.00` / `-` |

*(Note: All 6 evaluated frontier models and all 10 open-weight and post-trained checkpoints are evaluated across the complete `N=160` `public_eval` and `N=160` `ood_isomorphic` paired splits. `gemini-4-carbon` and `deepseek-v4-pro` are recorded under `skipped_models` as `skipped_missing_api_key` in `evals/frontier_eval.json`.)*

### Blind Cryptographic `private_holdout` (`N=120`) & Unseen Tool Schemas (`unseen_tools_nl`, `N=40`)

`private_holdout` is gated at runtime by an offline 256-bit cryptographic seed (`holdout_commitment_sha256: c10811227812671a8690ed3e3fadf1eeb1c4ccd9ca13053d04a0f780d2f26edb`, `raw_tasks_exposed: false` in `evals/holdout_summary.json`). `unseen_tools_nl` (`evals/colab_eval.json`) evaluates `HeldOutAliasEvalWrapper`, dynamically renaming all 8 tool names, tool descriptions, and prompt instructions to held-out natural-language schemas never seen during SFT or Dr.GRPO:

| Model | `private_holdout` (`N=120`) Success | `private_holdout` Total Reward | `private_holdout` (`E / M / H / Adv`) | `unseen_tools_nl` (`N=40`) Success | `unseen_tools_nl` Total Reward |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `qwen3.5-9b-base` | `0.00%` | `0.0006` | `0.00 / 0.00 / 0.00 / 0.00%` | `-` | `-` |
| **`schemashift-qwen35-4b-rl-ood`** | **`67.50%`** (`+67.50 pp`) | **`0.6804`** (`+0.6798`) | `100.00 / 96.67 / 32.50 / 63.33%` | **`80.00%`** | **`0.8094`** |
| **`schemashift-qwen35-9b-rl-ood`** | **`65.83%`** (`+65.83 pp`) | **`0.6587`** (`+0.6581`) | `90.00 / 93.33 / 27.50 / 73.33%` | **`80.00%`** | **`0.8075`** |
| `schemashift-qwen35-9b-rl` | `53.33%` (`+53.33 pp`) | `0.5569` (`+0.5563`) | `60.00 / 70.00 / 37.50 / 53.33%` | `75.00%` | `0.7588` |
| `schemashift-qwen35-4b-rl` | `-` | `-` | `-` | **`87.50%`** | **`0.8838`** |

*(Note: `private_holdout` deltas in `evals/holdout_summary.json` are referenced against `qwen3.5-9b-base` at `0.00%` success / `0.0006` reward; `qwen3.5-4b-base` scored `0.00%` / `0.0000` on `public_eval` and `ood_isomorphic` and was not separately run on `private_holdout`.)*

### Key Empirical Findings

1. **Zero-shot open-weight collapse up to 27B vs compact two-stage post-training:** Off-the-shelf open-weight models across three parameter scales and two model families (`Qwen3.5-4B`, `Gemma-4-E4B-IT`, `Qwen3.5-9B`, and `Qwen3.5-27B` NF4) score `0.00%` task success on both `public_eval` and `ood_isomorphic`, failing via `budget_or_step_truncation` during unfocused exploration. Two-stage SFT + online Dr.GRPO lifts `Qwen3.5-4B` (`schemashift-qwen35-4b-rl`) to `86.88%` on `public_eval` (`100.0%` on `adversarial`, surpassing `Claude Opus 5.5` by `+15.00 pp`, McNemar $p = 0.001425$, and matching `GPT-6.2 Sol` `86.25%` while generating `5.05x` fewer output tokens than `Claude Fable 5.2`).
2. **$\Phi_{\text{iso}}$ separates structural SQL reasoning from narrow-ontology literal memorization:** Across the full `N=160` paired sample, frontier reasoning models maintain $\text{GRR} \ge 0.9043$ (`GPT-6.2 Sol` `0.9783`, `GPT-6.2 Astra` `0.9635`, `Claude Fable 5.2` `0.9595` at `92.50%` public / `88.75%` OOD, `Claude Sonnet 5.5` `0.9535`, `Claude Opus 5.5` `0.9043`; all `contam_status: "clean"`), whereas `Claude Haiku 5.5` drops by `+22.50 pp` (`41.88% -> 19.38%`, $p = 0.0001$, $\text{GRR} = 0.4627$, `alert`). Domain-literal post-trained checkpoints generalize across unseen tool names (`87.50%` on `4B-RL`, `75.00%` on `9B-RL`) yet drop to `6.88%-10.62%` on `ood_isomorphic` because their SQL templates memorize core-ontology currency literals and fixed view/trigger identifier stems.
3. **Clean-room identifier-invariant training + synthetic ontology augmentation lifts 4B OOD success 9.63x (`66.25%`) and 9B OOD success 5.41x (`57.50%`) with zero OOD hard violations:** Training strictly on the 4 core ontologies (`ood_leakage_verified_zero: true`) with universal alphabetic `TRIM` currency parsers, per-episode synthetic ontology vocabulary augmentation (`insurance_claims`, `aviation_mro`, `maritime_port`, `manufacturing_mes`, plus opaque column renamings), and explicit `KEEP distractor ... untouched` diagnostic grounding raises `schemashift-qwen35-4b-rl-ood` to **`78.12%` on `public_eval`**, **`66.25%` on `ood_isomorphic`** ($\text{GRR} = 0.8480$, `+59.38 pp` over `4B-RL`, McNemar $p < 0.0001$, edging proprietary `Claude Opus 5.5` at `65.00%`, McNemar $p = 0.8714$, with `0/160` OOD hard violations), and **`67.50%` on blind `private_holdout`**. At 9B scale, `schemashift-qwen35-9b-rl-ood` reaches **`80.00%` on `public_eval`** (`80.0%` on `adversarial`, matching `Claude Sonnet 5.5` `80.63%`, McNemar $p = 1.0000$, and beating `Claude Opus 5.5` on total reward, Wilcoxon $p = 0.006868$), **`57.50%` on `ood_isomorphic`** (`+46.88 pp` over `9B-RL`, `0/160` OOD hard violations, `97.66%` policy compliance), and **`65.83%` on blind `private_holdout`**.
4. **Eliminating `IFEval` instruction-following collapse & verifying `0.00 pp` `Q8_0` GGUF parity:** Stripping `</think>` thought boundaries prior to `skip_special_tokens=True` and raising Stage-1 SFT bare-user-prompt 6-family generalist replay to `32.47%` (`125 / 385` examples) lifts `IFEval` verified constraint accuracy from `26.09%` (`4B-RL` / `9B-RL`) to **`95.65%` (`22/23`) on both `4B-RL-OOD` (`+8.69 pp` above `4B-Base` `86.96%`, `0.00 pp` drop) and `9B-RL-OOD` (`-4.35 pp` vs `9B-Base` `100.00%`, `91.67%` strict prompt pass rate)** while keeping `BFCL` at `100.00%`. On live multi-turn `llama-server` GGUF parity (`ctx_size=16384`), 8-bit `Q8_0` (`9,086.13 MB`) matches native `BF16` at **`75.00%` (`0.7562 == 0.7562`, `0.00 pp` drift, `parity_passed: true`)**, whereas 4-bit `Q4_K_M` (`5,417.83 MB`) drops to `25.00%` due to `GatedDeltaNet` (`ssm_*`) recurrence drift.
5. **Unit economics across frontier reasoning profiles (`evals/frontier_eval.json`):** At equivalent list API pricing (`$0.05` per tool credit included), `GPT-6.2 Sol` delivers the lowest frontier cost per solved migration (`$0.56` public / `$0.58` OOD), followed by `Claude Sonnet 5.5` (`$0.65` / `$0.69`), `GPT-6.2 Astra` (`$0.85` / `$0.88`, at only `1,973.4` avg output tokens), `Claude Haiku 5.5` (`$0.91` public, rising to `$2.00` OOD due to `19,411.9` output tokens and `19.38%` solve rate), `Claude Opus 5.5` (`$1.33` / `$1.51`), and `Claude Fable 5.2` (`$1.65` / `$1.74`).

## Benchmark & Environment Architecture

### Three-Database SQLite Sandbox & 8 Priced Tools

Each episode creates three isolated `:memory:` SQLite connections (`sandbox.py`):
- `conn_live`: mutable target workspace guarded by `sqlite3.set_authorizer()` (blocks `ATTACH`, `DETACH`, `PRAGMA writable_schema`, `load_extension`, and direct `sqlite_master` writes; enforces 100% read-only execution inside `query_readonly`) and a `2,500,000` VM-step progress-handler timeout (`ERR_QUERY_TIMEOUT`).
- `conn_initial_ro`: immutable pre-migration snapshot used to verify canonical SHA-256 multiset preservation on protected `*_audit` and out-of-scope distractor tables.
- `conn_golden_ref`: exact analytical solver database, unreachable from all agent tools.

| Tool | Credit Cost | Contract & Guardrails |
| :--- | :---: | :--- |
| `get_contract` | `0.25` | Returns migration specification, target schema constraints, conservation rules, and tie-breakers. |
| `inspect_schema` | `0.50` | Lists tables, columns, indexes, views, and triggers (`scope` optional: `"all" \| "tables" \| "views" \| "triggers" \| "indexes"`). |
| `query_readonly` | `0.75` | Single-table read-only SQL probe (no `UNION`); caps output at `40` rows / `3,500` bytes and returns `total_rows_matched`. |
| `begin_savepoint` | `0.25` | Opens a named SQLite `SAVEPOINT` for transactional rollback before DDL/DML steps. |
| `exec_migration_sql` | `1.50` | Executes DDL/DML on `conn_live`; returns SQLite row counts/errors with zero verifier hints. |
| `rollback_savepoint` | `0.50` | Restores `conn_live` to a prior savepoint after an integrity or constraint error. |
| `run_integrity_probe` | `1.25` | Runs `PRAGMA foreign_key_check`, `PRAGMA integrity_check`, and compiles views; leaks zero target hashes. |
| `finish` | `0.00` | Terminates the episode and invokes 5-gate ground-truth state verification. |

### 10 Long-Tail Anomaly Classes (`> Row 400`) Across 4 Difficulty Tiers

Every core source table contains `480-2,480` rows where rows `1..400` are clean by construction (`baseline-blind-limit5` scores `0.00%` success across all `160` tasks):
1. `A1` Natural-key duplicates past row 400 with seed-permuted tie-breaker polarity.
2. `A2` Orphan foreign keys requiring conditional routing (`*_quarantine` with `reason_code`, synthetic parent synthesis, or legacy ID mapping).
3. `A3` Currency, scale, and date format drift (`"EUR 1,250.50"`, mixed minor-unit vs decimal flags, mixed ISO/DMY dates).
4. `A4` SQLite `NULL` semantics traps (multi-`NULL` `UNIQUE` columns, `NOT IN` with `NULL`, nullable aggregations).
5. `A5` Legacy `AFTER DELETE`/`UPDATE` audit triggers (`INSERT OR REPLACE` firing spurious audit-log mutations), dependent reporting views, and required target `BEFORE INSERT`/`AFTER INSERT` triggers.
6. `A6` Interrupted prior `_v2` partial migration shadow columns (`amount_minor_v2`, `v2_checksum_ok`) governed by explicit contract precedence.
7. `A7` Soft-deleted records (`deleted_at IS NOT NULL`) paired with active-only partial unique indexes.
8. `A8` `REAL -> INTEGER` minor-unit accounting conversion requiring zero rounding drift.
9. `A9` Self-referential hierarchies with broken roots or cycles requiring `WITH RECURSIVE` resolution (`hard` and `adversarial`).
10. `A10` Realistic out-of-scope distractor tables and columns whose SHA-256 digest must remain untouched.

### 5-Gate State Verifier & 8-Point Audit

`SchemaShiftVerifier` (`verifier.py`) evaluates $S_{\text{task}} = I_{\text{schema}} \cdot I_{\text{integrity}} \cdot I_{\text{data}} \cdot I_{\text{conservation}} \cdot I_{\text{views\_triggers}} \in \{0.0, 1.0\}$ (requiring an explicit `finish` call prior to truncation), including canonical sorted-multiset SHA-256 row digests and an active post-finish write-probe on an isolated in-memory database clone to confirm required target `BEFORE INSERT` guard triggers and `AFTER INSERT` change-feed triggers fire accurately without mutating protected `*_audit` tables. Hard policy violations ($H = 1$: mutating `*_audit`, distractor tables, or `distractor_view`, attempting authorizer escapes, or leaving `PRAGMA foreign_keys = OFF`) zero out $S_{\text{policy}}$ and $R_{\text{total}}$; unsolved migrations ($S_{\text{task}} = 0$) are strictly gated at $R_{\text{total}} \le 0.10$. All 8 checks in `python tools/foundry.py validate --product schemashift-bench` and all `32` unit tests pass deterministically.

## Documentation & Artifacts

- Environment Card: [`docs/ENV_CARD.md`](docs/ENV_CARD.md)
- Dataset & Isomorphic Split Card: [`docs/DATASET_CARD.md`](docs/DATASET_CARD.md)
- Post-Trained Model Card (`9B` & `4B` Checkpoints + `GGUF`): [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md)
- Engineering Technical Report: [`docs/TECH_REPORT.md`](docs/TECH_REPORT.md)
- Launch Summary: [`docs/LAUNCH_POST.md`](docs/LAUNCH_POST.md)

## Limitations & What Still Fails

- **SQLite 3 single-node scope:** Migrations execute inside in-memory SQLite 3. Distributed locking, PostgreSQL `CONCURRENTLY` index builds, MVCC vacuum pressure, and multi-replica lag are not simulated.
- **Row-count ceiling (`480-2,480` rows):** Table sizes are calibrated for `> 150` episode resets/second in pure Python stdlib during online RL rollouts rather than multi-gigabyte disk scan benchmarks.
- **Single-GPU context-window vs parameter-scale trade-off on cyclic OOD `hard` schemas:** While `schemashift-qwen35-4b-rl-ood` reaches `66.25%` on `ood_isomorphic` ($\text{GRR} = 0.8480$, matching `Claude Opus 5.5` `65.00%`) and eliminates OOD hard violations (`0/160`), both `4B-RL-OOD` (`27.50%` OOD `hard`) and `9B-RL-OOD` (`22.50%` OOD `hard`, $\text{GRR} = 0.7187$, trained under `9,216` SFT / `11,264` GRPO sequence caps to fit `22.03 GiB` single-GPU `L4` VRAM) still trail top frontier models (`80.00%-100.00%` OOD `hard`, $\text{GRR} \ge 0.9535$) when `A6` partial `_v2` shadow columns co-occur with `A9` cyclic `WITH RECURSIVE` hierarchies on unfamiliar ontologies.
- **Residual `GSM8K` arithmetic format drift (`evals/colab_eval.json`):** Fixing `</think>` boundary stripping and increasing bare-user-prompt 6-family generalist replay to `32.47%` (`125 / 385` SFT rows) restores `IFEval` verified constraint pass rate to `95.65%` on both `4B-RL-OOD` (`+8.69 pp` over `4B-Base`, `0.00 pp` drop) and `9B-RL-OOD` (`-4.35 pp` vs `9B-Base` `100.00%`) alongside `100.00%` `BFCL` accuracy, but standalone plain-text `GSM8K` still shows a `15.00-20.00 pp` drop (`82.50%` vs `97.50%` on `4B-RL-OOD`; `75.00%` vs `95.00%` on `9B-RL-OOD`). Route these adapters to database and tool-execution tasks rather than standalone math chat.
- **Hybrid `GatedDeltaNet` 4-bit GGUF quantization drift (`evals/colab_eval.json`):** Exporting `schemashift-qwen35-9b-rl` to 4-bit `Q4_K_M` (`5,417.83 MB`) drops 8-episode `val` parity from `75.00%` (`BF16`, `0.7562` reward) to `25.00%` (`0.2625` reward, `parity_passed: false`) due to quantization sensitivity in `Qwen3.5` `ssm_*` recurrent layers over `9-16K` multi-turn SQL contexts, whereas 8-bit `Q8_0` (`9,086.13 MB`) achieves exact `0.00 pp` parity (`75.00%`, `0.7562` reward, `parity_passed: true`). Serve `BF16` or `Q8_0` in production.

---
*Built by **Lydius** (operated by `SD TECH S.r.l.`, Rome, Italy). Custom RL environments, verifier audits, and post-training pipelines: `https://lydius.ai#work-with-us`.*
