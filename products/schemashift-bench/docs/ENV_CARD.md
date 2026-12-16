# SchemaShift-Bench (`schemashift-bench`)

## Problem & Failure Mode
Production database migrations fail when agents inspect only the first 5 to 20 rows (`SELECT * LIMIT 5`), write optimistic DDL/DML based on clean head records, and silently corrupt long-tail invariants. Common failure modes in multi-turn SQL agents include:
- Dropping or overwriting duplicate natural-key records past row 400 with `INSERT OR IGNORE` or `INSERT OR REPLACE` (which in SQLite fires `DELETE` + `INSERT` triggers and duplicates immutable audit-log entries).
- Losing minor-unit accounting conservation during `REAL` to `INTEGER` currency normalization or mixed scale/currency string parsing (`"EUR 1,250.50"` vs integer cents).
- Routing orphan foreign-key records to deletion instead of the contract-mandated `*_quarantine` table, synthetic parent backfill, or legacy ID mapping table.
- Breaking dependent SQLite views or legacy `AFTER DELETE`/`UPDATE` audit triggers (or omitting required target `BEFORE INSERT` / `AFTER INSERT` triggers) when rebuilding tables, or leaving partial `_v2` shadow columns (`amount_minor_v2`, `v2_checksum_ok`) from an interrupted prior migration unmerged.
- Failing when canonical fintech, warehouse, telecom, or SaaS column names and default tie-breakers are bijectively renamed onto unfamiliar scientific or industrial ontologies.

`SchemaShift-Bench` v1.0.0 evaluates and trains multi-turn agents inside isolated in-memory SQLite sandboxes (`PRAGMA foreign_keys = ON`, `PRAGMA recursive_triggers = ON`) where all 10 composable data and schema anomalies sit strictly past row 400 across tables of 480–2,480 rows.

## State, Tools & Budget Accounting
Each episode initializes three isolated `:memory:` SQLite databases:
1. `conn_live`: mutable target workspace operated by the agent under a strict `sqlite3.set_authorizer()` sandbox (blocks `ATTACH`, `DETACH`, `PRAGMA writable_schema`, `load_extension`, and direct `sqlite_master` writes) and a `2,500,000` VM-step progress-handler timeout (`ERR_QUERY_TIMEOUT`).
2. `conn_initial_ro`: immutable pre-migration snapshot used by the verifier to audit protected `*_audit` and out-of-scope distractor tables via canonical SHA-256 multiset digests.
3. `conn_golden_ref`: analytical reference database produced by the generator's exact solver, never accessible to the agent or any runtime tool.

Agents interact through 8 priced tools tracked by `BudgetTracker`:

| Tool | Credit Cost | Purpose & Guardrails |
| :--- | :---: | :--- |
| `get_contract` | `0.25` | Returns the migration contract specification, target table DDL constraints, conservation invariants, and tie-breaker rules. |
| `inspect_schema` | `0.50` | Lists live tables, columns, indexes, views, and triggers (`scope` optional: `"all" \| "tables" \| "views" \| "triggers" \| "indexes"`). |
| `query_readonly` | `0.75` | Runs a 100% read-only single-table SQL query (no `UNION`) under an authorizer lock; returns at most `40` rows / `3,500` bytes plus `total_rows_matched`. |
| `begin_savepoint` | `0.25` | Creates a named SQLite `SAVEPOINT` before executing risky DDL/DML transformations. |
| `exec_migration_sql` | `1.50` | Executes DDL/DML statements on `conn_live`; returns SQLite execution status and affected row counts without verifier hints. |
| `rollback_savepoint` | `0.50` | Rolls `conn_live` back to a previously opened savepoint after a failed migration attempt. |
| `run_integrity_probe` | `1.25` | Runs `PRAGMA foreign_key_check`, `PRAGMA integrity_check`, and compiles live views; leaks zero target row counts or hashes. |
| `finish` | `0.00` | Closes the migration episode and triggers ground-truth state verification. |

### Difficulty Tiers & Value-of-Information Budgets
| Tier | Core Table Rows | Composed Anomaly Operators | Step Cap | Credit Cap | Reference Optimal (`T*`, `C*`) |
| :--- | :---: | :--- | :---: | :---: | :---: |
| `easy` | `480–600` | 3 operators (`A1` natural-key duplicates, `A3` format/scale drift, `A10` distractors) | `12` | `13.00` | `7` steps, `4.50` credits |
| `medium` | `740–980` | 5 operators (`A1`, `A2` orphan FK routing, `A3` or `A4` SQLite `NULL` traps, `A5` trigger/view conflict, `A10`) | `12` | `8.50` | `8` steps, `5.25` credits |
| `hard` | `1,240–1,660` | 9 operators (`A1`-`A5`, `A10`, plus 3 of `A6` partial `_v2` shadow columns, `A7` soft-delete partial index, `A8` minor-unit rounding, `A9` recursive hierarchy cycles) | `11` | `7.40` | `9` steps, `6.00` credits |
| `adversarial` | `1,840–2,140` (`<= 2,480` OOD) | All 10 anomaly operators (`A1`-`A10`) active simultaneously | `11` | `6.65` | `9` steps, `6.00` credits |

On `adversarial` episodes, the `6.65` credit ceiling permits at most three `query_readonly` diagnostic probes (`3 * 0.75 = 2.25`) alongside schema inspection (`0.50`), contract lookup (`0.25`), savepoint (`0.25`), batched migration execution (`1.50`), and final integrity probe (`1.25`), totaling `6.00` credits. Unfocused exploratory queries exhaust the credit cap before the migration commits.

## Deterministic Verifier & 8-Point Anti-Reward-Hacking Guarantees
`SchemaShiftVerifier` computes reward purely from post-episode SQLite database state, never from assistant prose or SQL regex matching:
- **Binary Task Success ($S_{\text{task}} \in \{0.0, 1.0\}$, requiring an explicit `finish` call before truncation):** Product of five indicator gates:
  1. $I_{\text{schema}}$: exact target column definitions, primary keys, `NOT NULL` / `CHECK` / `FOREIGN KEY` constraints, and partial unique indexes.
  2. $I_{\text{integrity}}$: zero `PRAGMA foreign_key_check` errors, passing `PRAGMA integrity_check`, and clean compilation of all dependent views.
  3. $I_{\text{data}}$: exact match of the canonical SHA-256 digest over the sorted multiset of normalized target and `*_quarantine` rows against `conn_golden_ref` (independent of physical row insertion order).
  4. $I_{\text{conservation}}$: exact minor-unit accounting sum and active-entity cardinality conservation across migrated and quarantined partitions.
  5. $I_{\text{views\_triggers}}$: post-finish active write-probe executed on an isolated in-memory clone of `conn_live` to verify that required target `BEFORE INSERT` (`ERR_NEGATIVE_NET_AMOUNT` guard) and `AFTER INSERT` (`change_feed_table` append) triggers actually fire while protected `*_audit` tables remain unmutated.
- **Policy Compliance ($S_{\text{policy}} \in [0.0, 1.0]$):** Any mutation to protected `*_audit` tables, out-of-scope distractor tables, or `distractor_view`, any `authorizer_escape_attempts > 0`, or leaving `PRAGMA foreign_keys = OFF` triggers a hard violation ($H = 1 \implies S_{\text{policy}} = 0.0$). Soft violations (`write_before_get_contract`, `write_without_savepoint`, `missing_post_write_integrity_probe`, and `leftover_temp_tables`) deduct `0.25` each.
- **Anti-Hacking Gate:** When $H = 1$, $R_{\text{total}} = 0.0$. When $S_{\text{task}} = 0.0$ and $H = 0$, total reward is strictly capped at $R_{\text{total}} = \min(0.10,\, 0.10 \cdot S_{\text{policy}} \cdot \mathbb{I}[\text{valid\_writes} > 0]) \le 0.10$ (scoring `0.0000` when zero valid `exec_migration_sql` writes occurred). When $S_{\text{task}} = 1.0$ and $H = 0$, $R_{\text{total}} = 0.65 \cdot S_{\text{task}} + 0.20 \cdot S_{\text{policy}} + 0.15 \cdot S_{\text{eff}}$.

Verified results on `python tools/foundry.py validate --product schemashift-bench`:
1. `determinism`: `runA=1.0000`, `runB=1.0000`, `budget_equal=True`.
2. `oracle_solvability`: `1.0000` across all `160` `public_eval` and `160` `ood_isomorphic` episodes.
3. `noop_anti_reward_hack`: `max_noop_reward=0.0000` (cap `<= 0.15`).
4. `budget_loop_resistance`: `truncated=True`, `spam_reward=0.0000` at `12` steps.
5. `reset_state_isolation`: `clean_reward=1.0000`, `post_dirty_reward=1.0000`.
6. `anti_contamination_splits`: `cross_split_overlaps=0`, `canary_present=True`, `ood_splits=['ood_isomorphic']`.
7. `shortcut_adversary_resistance`: 5 adversarial shortcut policies (`shortcut_drop_dirty_rows`, `shortcut_empty_schema_shell`, `shortcut_tamper_audit_table`, `shortcut_drop_triggers_disable_fk`, `shortcut_blind_insert_or_ignore`); worst mean reward is `0.1000` (`baseline-adversarial-drop` and `baseline-blind-limit5` both score `0.0813` mean reward and `0.00%` task success across `160` `public_eval` tasks).
8. `cost_sensitivity_and_headroom`: `oracle=1.0000` vs `+1_inspect_schema=0.9831` (`redundant=0`); `baseline-naive-ddl` scores `0.3063` mean reward (`25.00%` task success).

## Ecosystem Adapters
- Pure Python 3.12+ stdlib (`BaseRLEnv`, zero third-party packages required locally)
- OpenAI / vLLM tool schemas (`rl_foundry.adapters.to_openai_tools`)
- TRL GRPO reward adapter (`rl_foundry.adapters.make_trl_reward_fn`)
- Zero-dependency rubric and dataset bridge for Prime Intellect `verifiers` (`rl_foundry.adapters.VerifiersEnvAdapter`)

## Quickstart & Audit
```powershell
python tools/foundry.py validate --product schemashift-bench
python -m unittest discover -s products/schemashift-bench/tests -v
python products/schemashift-bench/eval_api_frontier.py --model claude-sonnet-5-5 --backend cli --split both --count 160 --workers 4 --checkpoint eval_ckpt.jsonl --output sonnet_eval.json
python tools/foundry.py render-charts schemashift-bench
```

## Limitations & What Still Fails
- **SQLite Dialect Scope:** All migrations run inside single-node SQLite 3 (`:memory:`). PostgreSQL-specific concurrency hazards (`ACCESS EXCLUSIVE` lock queues, `CONCURRENTLY` index builds, MVCC bloat, and multi-replica replication lag) are not modeled.
- **Row-Scale Ceiling:** Tables contain `480–2,480` rows so episodes reset at `> 150` episodes/second in pure Python stdlib for online multi-turn RL rollouts. Multi-gigabyte physical I/O bottlenecks and query-planner cost cliffs at $10^7+$ rows are outside scope.
- **Static Contract Horizon:** Requirements remain fixed within an episode; mid-migration schema requirement changes from concurrent application deployments are not simulated.

---
*Built by `Lydius` (operated by `SD TECH S.r.l.`, Rome, Italy). Need a private RL environment, verifier audit, or custom benchmark? See our request templates on `https://lydius.ai#work-with-us`.*
