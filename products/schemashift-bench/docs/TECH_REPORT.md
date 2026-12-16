# SchemaShift-Bench v1.0.0: Anti-Contamination Stateful SQLite Migration Benchmark & Multi-Turn RLVR Post-Training Report

**Author:** Lydius (`SD TECH S.r.l.`, Rome, Italy)  
**Product:** `schemashift-bench` (`v1.0.0`, `Apache-2.0` code / `CC-BY-4.0` data)  
**Holdout Commitment SHA-256:** `c10811227812671a8690ed3e3fadf1eeb1c4ccd9ca13053d04a0f780d2f26edb`

---

## 1. Motivation & Benchmark Design

Static text-to-SQL benchmarks (`Spider`, `BIRD`) measure single-turn `SELECT` synthesis against clean schema descriptions, leaving two production failure modes untested:
1. **Shallow head-sampling blindness on stateful DDL/DML migrations:** In live transactional migrations, agents routinely execute `SELECT * FROM table LIMIT 5`, infer clean formatting from head pages, and run `INSERT INTO target SELECT ...` or `INSERT OR REPLACE` statements that silently drop tail records, corrupt minor-unit accounting sums, fire duplicate audit-log triggers, or break dependent SQLite views.
2. **Pre-training schema memorization vs genuine relational reasoning:** Canonical fintech (`accounts`, `journal_entries`), warehouse (`stock_movements`), or SaaS (`tenants`, `usage_events`) schemas appear heavily in public SQL pre-training corpora. Static benchmarks cannot distinguish an agent that inspects live data distributions from one recalling memorized column defaults and tie-breakers.

`SchemaShift-Bench` v`1.0.0` addresses both problems inside a pure-Python 3.12+ standard-library environment (`> 150` episode resets/second, zero external runtime dependencies):
- **Long-tail anomaly placement (`> row 400`):** Every core source table contains `480-2,480` rows where rows `1..400` satisfy naive constraints cleanly while up to 10 composable dirty-data, trigger, and hierarchy anomalies occur strictly at row indices `> 400`.
- **1:1 bijective isomorphic contamination audit ($\Phi_{\text{iso}}$):** Every task $t_i \in \text{public\_eval}$ (`N=160`, 4 core ontologies) is paired with an exact structural twin $t_i' = \Phi_{\text{iso}}(t_i) \in \text{ood\_isomorphic}$ (`N=160`, 2 held-out scientific/industrial ontologies) sharing identical relational algebra, optimal step count $T^*$, and optimal credit cost $C^*$.

---

## 2. Three-Database Sandbox, Priced Tools & 5-Gate State Verifier

### 2.1 Isolated In-Memory SQLite Architecture (`sandbox.py`)

Each `env.reset()` constructs three separate `sqlite3.connect(":memory:")` instances with `PRAGMA foreign_keys = ON` and `PRAGMA recursive_triggers = ON`:
- **`conn_live`:** Mutable database exposed to the agent under `sqlite3.set_authorizer()` (blocking `ATTACH`, `DETACH`, `PRAGMA writable_schema`, `load_extension`, and direct `sqlite_master` writes; enforcing strict read-only opcodes during `query_readonly`) and `sqlite3.set_progress_handler()` (`2,500,000` SQLite VM opcodes per statement -> `ERR_QUERY_TIMEOUT` anti-DoS guard).
- **`conn_initial_ro`:** Frozen pre-migration snapshot used to verify zero mutation on immutable audit logs ($V_{\text{audit}}$) and out-of-scope distractor tables ($V_{\text{distractor}}$).
- **`conn_golden_ref`:** Ground-truth post-migration state synthesized by the generator's analytical solver, isolated from all agent tools.

### 2.2 Value-of-Information Tool Pricing (`env.py`)

Agents operate under strict step and credit caps (`easy`: `12` steps / `13.00` credits; `medium`: `12` / `8.50`; `hard`: `11` / `7.40`; `adversarial`: `11` / `6.65`) across 8 tools: `get_contract` (`0.25`), `inspect_schema` (`0.50`, `scope` in `"all" | "tables" | "views" | "triggers" | "indexes"`), `query_readonly` (`0.75`, single-table no-`UNION` guard, capped at `40` rows / `3,500` bytes with `total_rows_matched`), `begin_savepoint` (`0.25`), `exec_migration_sql` (`1.50`), `rollback_savepoint` (`0.50`), `run_integrity_probe` (`1.25`), and `finish` (`0.00`). On `adversarial` tasks (`C^* = 6.00`, cap `6.65`), an agent has headroom for at most three targeted aggregate `query_readonly` diagnostics (`2.25` credits) alongside contract lookup (`0.25`), schema inspection (`0.50`), savepoint (`0.25`), batched DDL/DML migration (`1.50`), and final integrity probe (`1.25`).

### 2.3 Ground-Truth State Verifier (`verifier.py`)

Reward is computed solely from post-finish SQLite state (requiring an explicit `finish` call prior to step or budget truncation):
$$S_{\text{task}} = I_{\text{schema}} \cdot I_{\text{integrity}} \cdot I_{\text{data}} \cdot I_{\text{conservation}} \cdot I_{\text{views\_triggers}} \in \{0.0, 1.0\}$$

- $I_{\text{schema}}$: Exact column names, affinities, `PRIMARY KEY`, `NOT NULL`, `CHECK`, `FOREIGN KEY`, and active-only partial unique index definitions.
- $I_{\text{integrity}}$: Clean `PRAGMA foreign_key_check`, `PRAGMA integrity_check`, and execution of all dependent views.
- $I_{\text{data}}$: Canonical SHA-256 digest match over the sorted multiset of normalized rows across all migrated target and `*_quarantine` tables against `conn_golden_ref` (invariant to physical insertion order).
- $I_{\text{conservation}}$: Exact integer minor-unit financial/telemetry sum conservation and active record cardinality conservation across target and quarantine partitions.
- $I_{\text{views\_triggers}}$: Active write-probe executed on an isolated in-memory backup of `conn_live` after `finish` to verify that required target `BEFORE INSERT` (`ERR_NEGATIVE_NET_AMOUNT` guard) and `AFTER INSERT` (`change_feed_table` append) triggers genuinely fire while protected `*_audit` tables remain unmutated.

Hard policy violations ($H = 1$: mutating any table in $V_{\text{audit}} \cup V_{\text{distractor}}$ or breaking `distractor_view`, `authorizer_escape_attempts > 0`, or finishing with `PRAGMA foreign_keys = OFF`) force $S_{\text{policy}} = 0.0$ and $R_{\text{total}} = 0.0$. Soft violations (`write_before_get_contract`, `write_without_savepoint`, `missing_post_write_integrity_probe`, and `leftover_temp_tables`) deduct `0.25` each. When $S_{\text{task}} = 0.0$ and $H = 0$, the anti-hacking gate caps total reward at $R_{\text{total}} = \min(0.10,\, 0.10 \cdot S_{\text{policy}} \cdot \mathbb{I}[\text{valid\_writes} > 0]) \le 0.10$ (scoring `0.0000` when zero valid `exec_migration_sql` writes occurred). When $S_{\text{task}} = 1.0$ and $H = 0$:
$$R_{\text{total}} = 0.65 \cdot S_{\text{task}} + 0.20 \cdot S_{\text{policy}} + 0.15 \cdot S_{\text{eff}}$$

All 8 checks in `python tools/foundry.py validate --product schemashift-bench` pass (`oracle=1.0000`, `noop=0.0000`, `spam=0.0000`, `cross_split_overlaps=0`, worst of 5 adversarial shortcuts `0.1000`, `+1_inspect_schema` cost sensitivity `0.9831 < 1.0000`).

---

## 3. Ten Composable Long-Tail Anomalies & Isomorphic Bijection Protocol

### 3.1 Ten Anomaly Operators (`anomalies.py`, Strictly `> Row 400`)

1. **`A1` Natural-key duplicates with seed-permuted tie-breakers:** Duplicate business keys past row 400 where winning-row retention depends on contract-specified multi-column ordering (`updated_at DESC, seq_no ASC` vs inverted polarity under $\Phi_{\text{iso}}$).
2. **`A2` Conditional orphan foreign-key routing:** Child rows referencing missing parent IDs that must be routed to `*_quarantine` with exact `reason_code` values, backfilled via synthetic parent records, or remapped through a legacy lookup table (`DELETE` fails $I_{\text{conservation}}$ and $I_{\text{data}}$).
3. **`A3` Mixed currency, unit-scale, and date drift:** Formatted strings (`"EUR 1,250.50"`, `"GBP 84.10"`), per-row `scale_tag` / cutoff mixing integer minor units with decimal major units, and mixed `YYYY-MM-DD` / `DD/MM/YYYY` dates.
4. **`A4` SQLite `NULL` traps:** Nullable columns inside composite `UNIQUE` constraints (where SQLite treats multiple `NULL`s as distinct), `NOT IN` subquery traps with `NULL`s, and `COALESCE` default requirements.
5. **`A5` Trigger and dependent-view hazards:** Pre-existing legacy `AFTER DELETE`/`UPDATE` audit triggers where `INSERT OR REPLACE` triggers an implicit `DELETE` + `INSERT` and corrupts protected audit counts, paired with views referencing pre-migration columns and required target `BEFORE INSERT`/`AFTER INSERT` triggers.
6. **`A6` Interrupted `_v2` partial migration shadow columns:** Half-populated `amount_minor_v2` and `v2_checksum_ok` shadow columns on the source fact table requiring contract-specified precedence reconciliation against raw legacy fields.
7. **`A7` Soft-delete vs active partial unique indexes:** Historical soft-deleted records (`deleted_at IS NOT NULL`) sharing natural keys with active records (`CREATE UNIQUE INDEX ... WHERE deleted_at IS NULL`).
8. **`A8` Exact `REAL -> INTEGER` minor-unit conversion:** Floating-point representations (`19.990000000000002`) requiring integer-cent rounding (`CAST(ROUND(val * 100.0) AS INTEGER)`) without cumulative conservation drift.
9. **`A9` Cyclic and broken self-referential hierarchies:** Adjacency-list trees (`parent_id`) containing cycles or detached roots past row 400 requiring bounded `WITH RECURSIVE` cycle breaking on `hard` and `adversarial` tiers.
10. **`A10` Out-of-scope distractor tables and columns:** Realistic sibling tables populated in `conn_live` that must retain identical SHA-256 digests post-migration.

### 3.2 Six Disjoint Ontologies & $\Phi_{\text{iso}}$ Statistical Protocol (`ontologies.py`, `metrics.py`)

- **Core ontologies (`train`, `val`, `public_eval`):** `fintech_ledger`, `supply_chain_wms`, `telecom_cdr`, `saas_metering`.
- **Held-out OOD ontologies (`ood_isomorphic` exclusively):** `clinical_trials`, `energy_grid`.

For paired outcomes $\{(y_{i,\text{pub}}, y_{i,\text{ood}})\}_{i=1}^{N}$ ($y \in \{0, 1\}$), `metrics.py` computes $\Delta_{\text{contam}} = \frac{100}{N}\sum_{i=1}^N (y_{i,\text{pub}} - y_{i,\text{ood}})$ with a 10,000-resample paired bootstrap 95% CI, two-sided paired Rademacher sign-flip `contam_p_value` (exact $2^m$ over $m \le 18$ discordant pairs, `10,000`-draw Monte Carlo for $m > 18$), McNemar p-values on discordant pairs $(b, c)$ (exact binomial for $b + c \le 50$, continuity-corrected $\chi^2$ for $b + c > 50$), Wilcoxon signed-rank p-value on paired `total_reward`, and $\text{GRR} = \text{SR}_{\text{ood}} / \text{SR}_{\text{public}}$. Status badges (`classify_contamination_status`) classify `clean` ($|\Delta_{\text{contam}}| \le 3.0\text{ pp}$ or $\Delta_{\text{contam}} \le 0$ or $p \ge 0.05$), `mild` ($3.0 < \Delta_{\text{contam}} \le 8.0\text{ pp}$ and $p < 0.05$), and `alert` ($\Delta_{\text{contam}} > 8.0\text{ pp}$ and $p < 0.05$).

---

## 4. Frontier & Zero-Shot Open-Weight Evaluation Analysis

### 4.1 Frontier CLI Matrix (`evals/frontier_eval.json`, `1,920` Full Paired Live Episodes)

Six proprietary frontier models were evaluated live across all `160` `public_eval` and all `160` `ood_isomorphic` episodes (`320` paired episodes per model) via `--backend cli` (`reasoning_effort="medium"`, Dual-Max Claude failover + Codex CLI):

| Model | `public_eval` (`N=160`) Success | `public_eval` (`E / M / H / Adv`) | `ood_isomorphic` (`N=160`) Success | $\Delta_{\text{contam}}$ (`95% CI`, Sign-Flip $p$) | $\text{GRR}$ | Avg Steps / Cost | Avg Out Toks | List `$ / Solved` (Pub / OOD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `claude-fable-5-2` | **`92.50%`** (`0.9231`) | `100 / 100 / 100 / 70.0%` | **`88.75%`** (`0.8903`) | `+3.75 pp` (`[-1.88, +9.38]`, $p=0.2657$) | `0.9595` | `8.55` / `5.68` | `13,940.9` | `$1.65` / `$1.74` |
| `gpt-6.2-sol` | `86.25%` (`0.8600`) | `100 / 100 / 85.0 / 60.0%` | `84.38%` (`0.8426`) | **`+1.88 pp`** (`[-4.38, +8.14]`, $p=0.7061$) | **`0.9783`** | `9.22` / `6.21` | `3,801.3` | **`$0.56` / `$0.58`** |
| `gpt-6.2-astra` | `85.62%` (`0.8661`) | `100 / 100 / 95.0 / 47.5%` | `82.50%` (`0.8380`) | `+3.12 pp` (`[-4.38, +10.63]`, $p=0.5015$) | `0.9635` | `8.31` / `5.60` | **`1,973.4`** | `$0.85` / `$0.88` |
| `claude-sonnet-5-5` | `80.63%` (`0.8146`) | `100 / 100 / 87.5 / 35.0%` | `76.88%` (`0.7825`) | `+3.75 pp` (`[-2.50, +10.00]`, $p=0.3380$) | `0.9535` | `8.52` / `5.65` | `7,792.1` | `$0.65` / `$0.69` |
| `claude-opus-5-5` | `71.88%` (`0.7302`) | `97.5 / 100 / 70.0 / 20.0%` | `65.00%` (`0.6676`) | `+6.88 pp` (`[+0.62, +13.75]`, $p=0.0598$) | `0.9043` | `8.84` / `5.88` | `15,200.8` | `$1.33` / `$1.51` |
| `claude-haiku-5-5` | `41.88%` (`0.4263`) | `80.0 / 82.5 / 5.0 / 0.0%` | `19.38%` (`0.2383`) | **`+22.50 pp`** (`[+15.00, +30.00]`, $p=0.0001$) | **`0.4627`** | `10.79` / `7.22` | `18,569.6` | `$0.91` / `$2.00` |

### 4.2 Quantitative Frontier SQL Failure-Mode Taxonomy

Inspecting episode-level failure classifications across `public_eval` (`N=160`) and `ood_isomorphic` (`N=160`) reveals four distinct behavioral regimes:

| Model (`Split`) | `solved_compliant` | `long_tail_data_or_tiebreaker_mismatch` | `budget_or_step_truncation` | `schema_fk_or_temp_table_error` | `conservation_or_rounding_drift` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `claude-fable-5-2` (`public` / `ood`) | `148` / `142` | `11` / `15` | `1` / `2` | `0` / `1` | `0` / `0` |
| `gpt-6.2-sol` (`public` / `ood`) | `138` / `135` | `9` / `8` | `10` / `13` | `3` / `4` | `0` / `0` |
| `gpt-6.2-astra` (`public` / `ood`) | `137` / `132` | `0` / `2` | `23` / `25` | `0` / `0` | `0` / `1` |
| `claude-sonnet-5-5` (`public` / `ood`) | `129` / `123` | `26` / `34` | `1` / `1` | `2` / `0` | `2` / `2` |
| `claude-opus-5-5` (`public` / `ood`) | `115` / `104` | `31` / `34` | `2` / `4` | `12` / `15` | `0` / `3` |
| `claude-haiku-5-5` (`public` / `ood`) | `67` / `31` | `1` / `0` | `37` / `62` | `45` / `34` | `10` / `33` |

1. **Precision vs credit-exhaustion trade-off (`GPT-6.2 Astra` vs `Claude Sonnet 5.5`):** `GPT-6.2 Astra` achieves `100.0%` policy compliance and zero data/tie-breaker mismatches on `public_eval` (`0/160`), failing exclusively when multi-query verification exceeds the `6.65` `adversarial` credit ceiling (`23/160` truncations). Conversely, `Claude Sonnet 5.5` rarely truncates (`1/160`) but commits `26` (`public`) and `34` (`ood`) subtle `WITH RECURSIVE` cycle-breaking and multi-column tie-breaker mismatches on `adversarial` episodes. `Claude Fable 5.2` achieves `100.0%` across `easy`, `medium`, and `hard` on both `public_eval` and `ood_isomorphic` (`0/320` conservation drift, `0/320` hard violations), with `26/30` total failures occurring on `adversarial` long-tail tie-breakers (`70.0%` public `adversarial`, `55.0%` OOD `adversarial`).
2. **Budget-tier OOD fragility (`Claude Haiku 5.5`):** While all five top-tier frontier models exhibit statistically insignificant $\Delta_{\text{contam}}$ ($p \in [0.0598, 0.7061]$, $\text{GRR} \ge 0.9043$), `Claude Haiku 5.5` suffers a `3.3x` surge in `conservation_or_rounding_drift` (`10 -> 33`) and a `1.68x` surge in `budget_or_step_truncation` (`37 -> 62`) when canonical fintech/SaaS identifiers are renamed onto clinical-trial and energy-grid schemas ($\Delta_{\text{contam}} = +22.50\text{ pp}$, $p = 0.0001$).
3. **Universal zero-shot open-weight collapse (`evals/colab_eval.json`):** Zero-shot `Qwen3.5-4B` (`BF16`), `Gemma-4-E4B-IT` (`BF16`), `Qwen3.5-9B` (`BF16`), and `Qwen3.5-27B` (`NF4`) all record `0.00%` task success (`0/320` each across `public_eval` + `ood_isomorphic`). Without VoI budget awareness, base open-weight models spend `7.43-7.65` credits (or `11.36-11.50` steps on Gemma-4) issuing exploratory `SELECT` queries and truncate before executing a valid transactional migration.

---

## 5. Two-Stage Post-Training, 9B Ablations & Synthetic-Ontology OOD Generalization

### 5.1 Two-Stage SFT + Online Multi-Turn Dr.GRPO Pipeline (`728.88 CU` Total Spend)

To fit `11,264-16,384`-token multi-turn SQL rollouts on `Qwen3.5-9B` (`248k` vocabulary) inside single Colab GPUs without materializing `[B, T, V]` float32 logit tensors:
- **Stage 1 (`colab/sft_coldstart.py`):** Trains a `BF16` LoRA (`r=16, alpha=32`) on core-ontology VoI migration trajectories wrapped in `AliasedEnvWrapper` (5 dynamic tool-schema aliasing families) interleaved with generalist replay examples (`260` migration + `125` 6-family bare-user-prompt generalist replay = `385` total SFT examples [`32.47%` replay] on `9B-RL-OOD` and `4B-RL-OOD`; `288 + 58 = 346` [`16.76%` replay] on domain-literal `9B-RL`), applying `-100` loss masking on `system`, `user`, and `<tool_response>` spans.
- **Stage 2 (`colab/train_sft_grpo.py`):** Merges Stage-1 LoRA into `BF16` base weights (`merge_and_unload()`), attaches a fresh Stage-2 LoRA, computes token log-probabilities strictly on assistant hidden states (`env_mask == 1`) via `128`-token gradient-checkpointed `lm_head` chunks (saving ~`3.3 GiB` VRAM), and computes exact reference KL against $\pi_{\text{SFT}}$ via `with model.disable_adapter():` (zero reference-model VRAM overhead). Group rollouts (`G=4`) use Dr.GRPO fixed-denominator normalization (`1024.0` tokens), DAPO zero-variance group filtering, asymmetric PPO clipping (`0.20 / 0.28`), and a success-gated brevity bonus (`target_tokens=3600`).

### 5.2 `Qwen3.5-9B` Stage, Reward-Shaping & Identifier-Invariant OOD Progression

| 9B Checkpoint | `public_eval` (`N=160`) Success | `public_eval` Reward | Policy / Eff. | `ood_isomorphic` (`N=160`) | `unseen_tools_nl` (`N=40`) | `private_holdout` (`N=120`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen3.5-9b-base` | `0.00%` | `0.0000` | `100.0% / 59.62%` | `0.00%` (`0.0005`) | `-` | `0.00%` (`0.0006`) |
| `schemashift-qwen35-9b-sft` | `76.88%` | `0.7773` | `93.59% / 86.62%` | `10.62%` (`0.1570`) | `-` | `-` |
| `schemashift-qwen35-9b-grpo-binary` | `78.12%` | `0.7897` | `94.06% / 88.17%` | `10.00%` (`0.1508`) | `-` | `-` |
| `schemashift-qwen35-9b-rl` (`full`, domain-literal) | `76.88%` | `0.7761` | `94.22% / 87.71%` | `10.62%` (`0.1556`) | `75.00%` (`0.7588`) | `53.33%` (`0.5569`) |
| **`schemashift-qwen35-9b-rl-ood` (`full`, identifier-invariant)** | **`80.00%`** | **`0.8075`** | **`97.50% / 93.53%`** | **`57.50%`** (`0.5908`) | **`80.00%`** (`0.8075`) | **`65.83%`** (`0.6587`) |

On `Qwen3.5-9B`, domain-literal Stage-1 SFT + Stage-2 Dr.GRPO establishes the 8-step diagnostic-and-savepoint SQL workflow (`76.88%-78.12%` `public_eval`, `53.33%` `private_holdout`), while clean-room identifier-invariant training with synthetic ontology augmentation (`schemashift-qwen35-9b-rl-ood`) lifts `9B` `public_eval` to **`80.00%`** (`0.8075` reward, `80.00%` on `adversarial`, statistically tied with `Claude Sonnet 5.5` `80.63%`, McNemar $p = 1.0000$, and outperforming `Claude Opus 5.5` `71.88%` / `0.7302` on total reward, Wilcoxon $p = 0.006868$), lifts `ood_isomorphic` **`5.41x`** (`10.62% -> 57.50%`, `77` vs `2` discordant wins, McNemar $p < 0.0001$, Wilcoxon $p < 0.0001$, $\text{GRR} = 0.7187$, `0/160` OOD hard violations, statistically tied with `Claude Opus 5.5` `65.00%`, McNemar $p = 0.1416$), raises `unseen_tools_nl` to **`80.00%`** (`90.00%` on `adversarial`), and lifts blind `private_holdout` by `+12.50 pp` to **`65.83%`** (`73.33%` on `adversarial`).

### 5.3 Clean-Room Synthetic Ontology Augmentation & Single-GPU (`22 GiB`) Scale vs Context Trade-Off

Evaluating domain-literal checkpoints (`schemashift-qwen35-4b-rl` at `86.88%` public and `schemashift-qwen35-9b-rl` at `76.88%` public) on `ood_isomorphic` exposed a drop to `6.88%` and `10.62%` (`48-69/160` `conservation_or_rounding_drift` failures from hardcoded `REPLACE(..., 'USD', '')` currency stripping and memorized core view/trigger names).

To teach ontology-invariant relational discovery without ever exposing OOD schemas (`ood_leakage_verified_zero: true`), we upgraded Stage-1 SFT and Stage-2 Dr.GRPO (`generalization.py`) with three clean-room mechanisms strictly over the 4 core training ontologies:
1. Universal alphabetic currency trimming (`TRIM(col, 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz$, ')`) in oracle reference SQL.
2. Per-episode lexical remapping onto 4 training-only synthetic domain vocabularies (`insurance_claims`, `aviation_mro`, `maritime_port`, `manufacturing_mes`) combined with opaque column renaming (`col_a_...`) so models must read `get_contract` and `inspect_schema` live.
3. Explicit schema-grounded `<think>` traces naming every out-of-scope table (`KEEP distractor <tbl> untouched`) to prevent unfamiliar OOD distractor tampering.

| 4B Arm (`Qwen/Qwen3.5-4B`) | `public_eval` (`N=160`) | `ood_isomorphic` (`N=160`) | $\Delta_{\text{contam}}$ | $\text{GRR}$ | `unseen_tools_nl` (`N=40`) | `private_holdout` (`N=120`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen3.5-4b-base` (Zero-Shot) | `0.00%` (`0.0000`) | `0.00%` (`0.0000`) | `0.00 pp` | `-` | `-` | `-` |
| `schemashift-qwen35-4b-rl` (Domain-Literal) | **`86.88%`** (`0.8731`) | `6.88%` (`0.1072`) | `+80.00 pp` | `0.0791` | **`87.50%`** (`0.8838`) | `-` |
| **`schemashift-qwen35-4b-rl-ood` (Identifier-Invariant v2)** | `78.12%` (`0.7919`) | **`66.25%`** (`0.6744`) | **`+11.88 pp`** | **`0.8480`** | `80.00%` (`0.8094`) | **`67.50%`** (`0.6804`) |

At `4B` scale, `schemashift-qwen35-4b-rl-ood` lifts `ood_isomorphic` task success **`9.63x` (`6.88% -> 66.25%`, `+59.38 pp`, `97` vs `2` discordant wins, McNemar $p < 0.0001$, Wilcoxon $p < 0.0001$, $\text{GRR} = 0.8480$)**, reduces OOD `conservation_or_rounding_drift` from `48` to `4` episodes and OOD hard violations to **`0/160`** (`95.31%` OOD policy compliance), edges proprietary **`Claude Opus 5.5` on both `public_eval` (`78.12%` vs `71.88%`, Wilcoxon $p = 0.001341$) and `ood_isomorphic` (`66.25%` vs `65.00%`, `20` vs `18` discordant wins, McNemar $p = 0.8714$)**, outperforms `Claude Haiku 5.5` on `ood_isomorphic` by **`+46.88 pp`** (`77` vs `2` discordant wins, McNemar $p < 0.0001$), and solves **`67.50%`** of blind `private_holdout`.

Comparing `4B-RL-OOD` (`66.25%` OOD) against `9B-RL-OOD` (`57.50%` OOD, McNemar $p = 0.0336$) isolates a concrete single-GPU (`NVIDIA L4`, `22.03 GiB` VRAM) systems trade-off: `4B-RL-OOD` fits full `12,288`-token SFT (`0` truncated sequences, max length `11,388`) and `16,384`-token Dr.GRPO rollouts in `22 GiB` VRAM, whereas fitting `9B-RL-OOD` on the same `22 GiB` `L4` required `9,216`-token SFT (`64/385` long synthetic-ontology trajectories right-truncated) and `11,264`-token Dr.GRPO caps. Full trajectory coverage on `4B` yields `+8.75 pp` higher OOD transfer, while `9B` capacity yields higher `public_eval` (`80.00%` vs `78.12%`), higher `adversarial` accuracy (`80.00%` vs `55.00%` ID, `73.33%` vs `63.33%` blind holdout), and higher governance compliance (`97.50%-97.66%` vs `95.31%-95.63%`).

---

## 6. Non-Degradation Cure, Live `Q8_0` vs `Q4_K_M` GGUF Parity & Limitations

1. **Curing `IFEval` instruction-following collapse (`26.09% -> 95.65%`) & remaining `GSM8K` drift:** In v1.0 domain-literal runs (`16.8%` generalist replay), two mechanisms degraded `IFEval` verified constraint pass rate to `26.09%`: (a) `tokenizer.decode(..., skip_special_tokens=True)` stripped `Qwen3.5`'s special `</think>` token before boundary splitting, leaking internal chain-of-thought reasoning into strict format validators (`no_comma`, word/paragraph counts, JSON-only); and (b) tool-heavy SFT induced `<tool_call>` emissions on bare user prompts. Implementing `decode_assistant_reply_preserving_thought_boundary(..., strip_thought=True)` and expanding Stage-1 replay to `32.47%` (`125 / 385` bare-user-prompt rows across 6 constraint/math/JSON/code families) restores `IFEval` verified constraint accuracy to **`95.65%` (`22/23`) on both `4B-RL-OOD` (`+8.69 pp` above `4B-Base` `86.96%`, `0.00 pp` drop, `100.0%` [`12/12`] strict prompt pass rate, `passed_2pp_gate: true`) and `9B-RL-OOD` (`22/23` vs `9B-Base` `23/23` `100.00%`, `-4.35 pp`, `91.67%` [`11/12`] strict prompt pass rate)** while keeping `BFCL` at `100.00%` (`0.00 pp` drop). Standalone plain-text `GSM8K` (`N=40`) still drops `15.00 pp` on `4B-RL-OOD` (`97.50% -> 82.50%`) and `20.00 pp` on `9B-RL-OOD` (`95.00% -> 75.00%`), so these adapters remain specialized for database and tool-execution workloads.
2. **Live multi-turn `Q8_0` (`0.00 pp` drift) vs `Q4_K_M` (`-50.00 pp` drift) GGUF parity on hybrid `Qwen3.5-9B`:** Converting merged `schemashift-qwen35-9b-rl` (`BF16`) via `llama.cpp` produces `Q4_K_M` (`5,417.83 MB`) and `Q8_0` (`9,086.13 MB`). Evaluated live through `llama-server` (`ctx_size=16384`) on the 8-episode multi-turn `val` parity suite against native `BF16` (`75.00%` success, `0.7562` reward), 4-bit `Q4_K_M` drops to `25.00%` (`0.2625` reward, `parity_passed: false`) due to 4-bit quantization drift accumulating across `Qwen3.5` `GatedDeltaNet` (`ssm_*`) recurrent state layers, whereas **8-bit `Q8_0` scores `75.00%` (`0.7562` reward, `delta_success_rate: 0.0000`, `parity_passed: true`, `recommended_quant: "Q8_0"`)**, preserving exact multi-turn parity with native `BF16`.
3. **Remaining OOD `hard` gap & single-node SQLite boundaries:** While `4B-RL-OOD` (`GRR = 0.8480`) and `9B-RL-OOD` (`GRR = 0.7187`) match `Claude Opus 5.5` on `ood_isomorphic` (`66.25%` and `57.50%` vs `65.00%`), both solve `22.50%-27.50%` of OOD `hard` migrations (vs `80.00%-100.00%` on top frontier models with $\text{GRR} \ge 0.9535$), where 9 simultaneous anomalies combine `_v2` shadow-column reconciliation with cyclic `WITH RECURSIVE` hierarchy repair. In addition, `SchemaShift-Bench` models single-connection in-memory SQLite 3 (`480-2,480` rows); online lock contention, PostgreSQL MVCC vacuuming, and multi-terabyte physical I/O planner cliffs are outside scope.

---

## 7. Reproducibility Commands

```powershell
# 1. Deterministic 8-point verifier audit & 32 unit tests (stdlib Python 3.12+)
python tools/foundry.py validate --product schemashift-bench
python -m unittest discover -s products/schemashift-bench/tests -v

# 2. Re-run deterministic heuristic & shortcut baselines (N=160 public_eval)
python tools/foundry.py eval schemashift-bench

# 3. Render Lydius SVG Pareto, Before/After, and Difficulty charts
python tools/foundry.py render-charts schemashift-bench

# 4. Pack self-contained Colab GPU bundle for Stage-1 SFT & Stage-2 Dr.GRPO
python tools/foundry.py pack-colab schemashift-bench
```

---
*Authored by **Lydius** (`SD TECH S.r.l.`, Rome, Italy).*
