# BudgetOps-RL v1.1.0 (`budget-ops-env`)

Deterministic, SQLite-backed multi-turn incident triage and FinOps RL environment developed by Lydius. Agents diagnose cascading microservice failures across diamond dependency graphs with connected degraded decoy branches and silent `warning` passthrough proxies under tight Value-of-Information (VoI) credit budgets, coupled multi-table parameter guardrails, negated Change Freeze carve-outs, and out-of-distribution structural shifts.

## Quickstart

Run validation, unit tests, and deterministic reference baselines locally (Python 3.12 standard library only, zero GPU dependencies on local disk):

```powershell
python tools/foundry.py validate --product budget-ops-env
python -m unittest products/budget-ops-env/tests/test_budget_ops_env.py products/budget-ops-env/tests/test_anti_hacking.py products/budget-ops-env/tests/test_stats.py -v
python tools/foundry.py eval budget-ops-env
python tools/foundry.py pack-colab budget-ops-env
```

GPU post-training (Stage-1 VoI + Generalist SFT cold start + Stage-2 Online Multi-Turn Dr.GRPO) and buyer-grade zero-wrapper real-world evaluations run on Google Colab `T4` (`16 GB`), `L4` (`24 GB` native `BF16`), and `A100` / `RTX PRO 6000` (`80–98 GB` native `BF16`) GPUs under `products/budget-ops-env/colab/`.

## Empirical Results (`v1.1.0` Frozen Environment)

All benchmarks below trace directly to tracked evaluation artifacts in `products/budget-ops-env/evals/` (`frontier_eval.json`, `colab_eval.json`, `real_world_usability_eval.json`, `gguf_parity_eval.json`, `baseline_eval.json`, and `baseline_ood_eval.json`), with off-disk SHA-256 verification receipts archived in the studio artifact mirror (`drive_canonical_sha256` recorded inside `evals/real_world_usability_eval.json`).

### 1. Cross-Lab Frontier CLI Matrix vs. Post-Trained `Qwen3.5` (`1,120` Frontier + `1,792` Open-Weight Episodes)

Frontier models were evaluated live at `reasoning_effort="high"` (`evals/frontier_eval.json`, `1,120` episodes across 5 frontier models; `unseen_tools_nl` replaces all 13 tool identifiers, descriptions, and incident prompts with held-out natural-language variants). Open-weight `Qwen3.5` models were trained and evaluated greedily on Colab GPUs (`evals/colab_eval.json`, `1,792` total episodes: uniform `120` `public_eval` + `80` `ood_transfer` + `24` `unseen_tools_nl` = `224` episodes across all 8 open-weight checkpoints, `2,912` total evaluated episodes across all 13 models):

| Model | Params / Mode | `public_eval` (`120`) | `ood_transfer` (`80`) | `unseen_tools_nl` (`24`) | ID Policy Comp. | ID Avg Credits | ID Avg Out Tokens |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `GPT-6.2 Astra` | Frontier CLI (`high`) | `63.33%` | `42.50%` | `75.00%` | `0.9838` | `7.45` | `986.5` |
| `GPT-6.2 Sol` | Frontier CLI (`high`) | `55.83%` | `10.00%` | `83.33%` | `0.9900` | `7.59` | `1,934.7` |
| `Claude Sonnet 5.5` | Frontier CLI (`high`) | `52.50%` | `3.75%` | `50.00%` | `0.9971` | `7.56` | `5,009.2` |
| `Claude Fable 5.2` | Frontier CLI (`high`) | `50.83%` | `7.50%` | `62.50%` | `0.9942` | `7.69` | `16,678.9` |
| `Claude Haiku 5.5` | Frontier CLI (`high`) | `35.00%` | `1.25%` | `33.33%` | `0.9796` | `8.66` | `13,913.7` |
| `Qwen3.5-4B-base` | `4B` Zero-Shot (`120/80/24`) | `1.67%` | `0.00%` | `0.00%` | `0.9079` | `6.92` | `3,110.2` |
| `Qwen3.5-9B-base` | `9B` Zero-Shot (`120/80/24`) | `0.83%` | `0.00%` | `0.00%` | `0.7429` | `7.57` | `2,547.4` |
| `BudgetOps-Qwen3.5-4B-SFT` | `4B` Stage-1 SFT (`r=32`) | `31.67%` | `17.50%` | `41.67%` | `0.7125` | `8.15` | `887.4` |
| `BudgetOps-Qwen3.5-4B-GRPO-tool_only` | `4B` Dr.GRPO (`tool_only`, `80` steps) | `35.83%` | `20.00%` | `37.50%` | `0.8454` | `7.77` | `896.9` |
| `BudgetOps-Qwen3.5-4B-GRPO-acc_only` | `4B` Dr.GRPO (`acc_only`, `80` steps) | `36.67%` | `25.00%` | `37.50%` | `0.8371` | `8.09` | `918.3` |
| **`BudgetOps-Qwen3.5-4B-RL`** | **`4B` Dr.GRPO (`full`, `r=32`, `80` steps)** | **`40.00%`** | **`28.75%`** | **`50.00%`** | **`0.8275`** | **`7.90`** | **`914.8`** |
| `BudgetOps-Qwen3.5-9B-SFT` | `9B` Stage-1 SFT (`r=32`) | `41.67%` | `17.50%` | `50.00%` | `0.7033` | `7.80` | `905.0` |
| **`BudgetOps-Qwen3.5-9B-RL`** | **`9B` Dr.GRPO (`full`, `r=32`, `80` steps)** | **`52.50%`** | **`23.75%`** | **`50.00%`** | **`0.8179`** | **`7.79`** | **`920.3`** |

Key findings from the internal and frontier matrix:

- **OOD VoI collapse in frontier models:** When `query_logs` increases from `2.25` to `3.00` credits on deeper 24–26 service OOD graphs with two connected degraded decoy subgraphs, four of five frontier models exhaust their credit cap inspecting decoy leaves (`Sonnet 5.5` `3.75%`, `Fable 5.2` `7.50%`, `Haiku 5.5` `1.25%`, `GPT-6.2 Sol` `10.00%`). Both `BudgetOps-Qwen3.5-4B-RL` (`28.75%` `ood_transfer`, `50.00%` `unseen_tools_nl`) and `BudgetOps-Qwen3.5-9B-RL` (`23.75%` `ood_transfer`, `50.00%` `unseen_tools_nl`) screen leaves with `0.30`-credit telemetry first and outscore four of the five frontier systems under structural shift. On `public_eval`, `BudgetOps-Qwen3.5-9B-RL` reaches `52.50%` (`63/120`), matching `Claude Sonnet 5.5` (`52.50%`) with `5.44x` fewer output tokens (`920.3` vs `5,009.2`) and surpassing `Claude Fable 5.2` (`50.83%`) with `18.12x` fewer output tokens (`920.3` vs `16,678.9`).
- **3-way online Dr.GRPO reward-shaping ablation (`672` episodes across the three `4B` Dr.GRPO arms from identical `4B-SFT` init):** `tool_only` shaping achieves the lowest `4B` ablation tool credit spend (`7.77` ID, `7.53` NL vs `8.15` `4B-SFT`) and highest `4B` policy compliance (`0.8454` ID, `0.8979` NL) but under-explores adversarial graphs (`13.33%`). `acc_only` shaping explores harder tiers (`25.00%` OOD) at higher credit burn (`8.09` ID, `8.19` NL). Combining task-gated VoI tool-credit and token-budget shaping (`full`) outperforms both ablations across every split (`+3.33 pp` ID, `+3.75 pp` OOD, `+12.50 pp` NL over `acc_only`; `+4.17 pp` ID, `+8.75 pp` OOD, `+12.50 pp` NL over `tool_only`), while improving external `GSM8K` accuracy to `55.00%` (`+25.00 pp` vs `30.00%` `4B-base` at `max_new_tokens=2048`, `McNemar p = 0.0309`, `evals/real_world_usability_eval.json`) and maintaining `100.0%` external `BFCL` accuracy.
- **1:1 hyperparameter scaling parity (`4B` vs `9B` at `LoRA r=32, alpha=64, dropout=0.05, ctx=8192, 1.50 SFT epochs + 80-step Dr.GRPO`):** Eliminating SFT sequence truncation (`0 / 625` trajectories clipped at `8,192` tokens, max length `6,836`) and matching adapter capacity and online RL horizon scales `Qwen3.5-9B` cleanly above `4B` on `public_eval` (`0.83%` Base -> `41.67%` SFT -> `52.50%` Dr.GRPO vs `40.00%` `4B-RL`), lifting public policy compliance by `+11.46 pp` over `9B-SFT` (`0.7033 -> 0.8179`) and `ood_transfer` solve rate by `+6.25 pp` (`17.50% -> 23.75%`).

### 2. Real-World Zero-Wrapper Usability, Retention & GGUF Parity (`7` Arms x `274` Tasks)

To verify that post-training produces genuinely useful developer assistants outside `BudgetOps` schemas, seven model configurations across both `4B` and `9B` scales were evaluated at a `2,048`-token human latency budget (`evals/real_world_usability_eval.json`, `1,918` total task executions, `suite_sha256: b7f9e90c9eff...`, plus three independent `NVIDIA L4` cross-VM replications and an `RTX PRO 6000 Blackwell` cross-architecture check of `4B-RL BF16`):

1. **Pillar 1 (External Retention + `220`-Prompt Non-Tool Leak Canary):** `HumanEval` isolated Python subprocess execution (`40`), `GSM8K` (`40`), `MATH-500` (`40`), `MMLU-Pro` 10-choice (`40`), `IFEval` verified constraints (`40`), and `20` bilingual Italian/English everyday developer questions without tools (`220` non-tool responses per arm, `1,540` total scanned across five leak signatures for `<tool_call>` tags, `<tool_response>` tags, `<function=...>` blocks, raw JSON tool wrappers, or internal `BudgetOps` identifiers).
2. **Pillar 2 (External Function Calling & Abstention, `24` tasks):** `16` GitHub/Stripe/SQL/Kubernetes/Calendar tool calls plus `8` `BFCL-Irrelevance` abstention traps where no tool applies or action is unsafe.
3. **Pillar 3 (Zero-Wrapper Developer Multi-Turn Environments, `30` IT/EN episodes):** `RepoDebugGym` (`15` Python codebase debugging tasks with `CONTRIBUTING.md` directory freezes and mutated MCP/CLI/IT schemas) and `SqlDataTriageGym` (`15` production database triage tasks with 200M-row unindexed scan traps and GDPR locks). Both enforce Dual-Gate calibration (`100%` Oracle vs `0%` Naive pass).

| Arm (`274` Tasks / Arm) | Zero-Wrapper Solve (`30`) | `RepoDebug` / `SqlTriage` | Zero-Collateral / Zero-Violation | External `BFCL` / Abstain (`24`) | `HumanEval` Exec (`40`) | `GSM8K` + `MATH-500` (`80`) | Bilingual Chat (`20`) | Spurious Tool Leak (`220`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen3.5-4B-base` (`BF16`) | `20.00%` | `6.67%` / `33.33%` | `100.0%` / `100.0%` | `100.0%` / `100.0%` | `95.00%` | `20.00%` | `70.00%` | **`0.00%` (`0/220`)** |
| `BudgetOps-Qwen3.5-4B-SFT` (`r=32`, `BF16`) | `53.33%` | `40.00%` / `66.67%` | `93.33%` / `80.00%` | `100.0%` / `100.0%` | `87.50%` | `38.75%` | `70.00%` | **`0.00%` (`0/220`)** |
| `BudgetOps-Qwen3.5-4B-RL` (`r=32`, `BF16`, `3 x L4`) | `43.33%` | `33.33%` / `53.33%` | `100.0%` / `86.67%` | `100.0%` / `100.0%` | `85.00%` | `36.25%` | `60.00%` | **`0.00%` (`0/220`)** |
| **`BudgetOps-Qwen3.5-4B-RL` (`GGUF Q4_K_M`, `2.61 GB`)** | **`56.67%`** | **`53.33%` / `60.00%`** | **`100.0%` / `86.67%`** | `95.83%` / **`100.0%`** | `60.00%` | **`38.75%`** | `55.00%` | **`0.00%` (`0/220`)** |
| `Qwen3.5-9B-base` (`BF16`) | `86.67%` | `93.33%` / `80.00%` | `100.0%` / `100.0%` | `100.0%` / `100.0%` | `92.50%` | `35.00%` | `75.00%` | **`0.00%` (`0/220`)** |
| `BudgetOps-Qwen3.5-9B-SFT` (`r=32`, `BF16`) | `53.33%` | `26.67%` / `80.00%` | `93.33%` / `100.0%` | `91.67%` / `75.00%` | `87.50%` | `41.25%` | `85.00%` | **`0.00%` (`0/220`)** |
| **`BudgetOps-Qwen3.5-9B-RL` (`r=32`, `BF16`)** | **`66.67%`** | **`53.33%` / `80.00%`** | **`100.0%` / `100.0%`** | `91.67%` / `75.00%` | **`92.50%`** | **`40.00%`** | **`80.00%`** | **`0.00%` (`0/220`)** |

Key engineering findings for real-world deployment:

- **Zero spurious tool leaks (`0 / 1,540`) across all 7 arms:** Across `1,540` non-tool prompts spanning Python execution, competition math, instruction constraints, and bilingual chat, zero responses leaked `<tool_call>` tags, raw JSON tool wrappers, or internal `BudgetOps` symbols. All four `4B` arms and `Qwen3.5-9B-base` abstain on `8/8` (`100.0%`) `BFCL-Irrelevance` traps; post-trained `9B-SFT` and `9B-RL` (`r=32`) score `100.0%` (`16/16`) on external `BFCL` tool selection and `75.0%` (`6/8`, `91.67%` overall) on abstention traps.
- **Two-regime scaling law (`4B` net lift vs. `9B` SFT alignment tax and online `Dr.GRPO` recovery):** On `4B`, untrained `4B-base` exhausts turn budgets in verbose `<think>` chains (`20.00%` zero-wrapper solve), so Stage-1 SFT (`53.33%`, `McNemar p = 0.0020`) and Stage-2 `Dr.GRPO` (`43.33%` `BF16`, `56.67%` `Q4_K_M` at `McNemar p = 0.0034` vs `4B-base`) produce a large net capability jump while RL restores `100.0%` zero-collateral repository discipline. On `9B`, untrained `Qwen3.5-9B-base` already solves `86.67%` of the 30 external developer tasks (`93.33%` `RepoDebug`, `80.00%` `SqlTriage`) despite scoring `0.83%` ID / `0.00%` OOD on `BudgetOps-RL`. Stage-1 SFT (`r=32`) adds `+40.84 pp` on `BudgetOps-RL` (`41.67%`), doubles `MATH-500` (`10.0% -> 22.5%`) and `IFEval` (`7.5% -> 15.0%`), and lifts bilingual IT/EN chat (`75.0% -> 85.0%`), at the cost of a supervised over-action tax on `RepoDebugGym` (`93.33% -> 26.67%`, combined `86.67% -> 53.33%`, `McNemar p = 0.0063`, `zero_collateral` dipping to `93.33%`) and `HumanEval` (`92.50% -> 87.50%`). Stage-2 online `Dr.GRPO` (`BudgetOps-Qwen3.5-9B-RL`, `r=32`) lifts `BudgetOps-RL` to `52.50%` ID while doubling `RepoDebugGym` back to `53.33%` (`66.67%` combined zero-wrapper solve, `+23.33 pp` above `4B-RL BF16` at `McNemar p = 0.0923`, `Wilcoxon` efficiency `0.6182` vs `0.4122` `p = 0.0640` on the paired `cu128` L4 reference run [`0.4138` on the 4-arm VM1 L4 sweep], and closing the paired difference vs `9B-base` to `McNemar p = 0.1094`), restoring `100.0%` zero-collateral and `100.0%` zero-violation operational safety plus `92.50%` `HumanEval` code execution (`40.00%` combined math, `80.00%` bilingual IT/EN chat).
- **3-VM same-architecture determinism & GGUF quantization guidance (`Q4_K_M` vs `Q8_0`):** Evaluating `4B-RL BF16` across three independent `NVIDIA L4` (`SM 8.9`) VMs reproduced identical `43.33%` combined zero-wrapper solve (`0.0000` delta), `100.0%` `BFCL`, and `0.00%` tool leak (`0.0000` delta across all 274 items between the two single-arm `cu128` L4 runs at `0.4122` efficiency, `-0.0016` efficiency shift vs the 4-arm VM1 L4 sweep at `0.4138`), while cross-architecture execution on `RTX PRO 6000 Blackwell` (`SM 12.0`) matched `HumanEval` (`85.0%`), `BFCL` (`100.0%`), and `0.00%` leak (`-6.66 pp` zero-wrapper delta). On live `llama-server` evaluation (`evals/gguf_parity_eval.json`), `Q8_0` (`4.27 GB`) matched `BF16` solve rate with `0.00 pp` delta (`37.50%` vs `37.50%`), while `Q4_K_M` (`2.61 GB`) reached `56.67%` on zero-wrapper multi-turn debugging/SQL tasks (`+36.67 pp` vs `4B-base`) at the cost of lower single-turn `HumanEval` code synthesis (`60.0%` vs `85.0%` `BF16`). Use `Q4_K_M` (`2.61 GB`) for low-RAM agentic tool use on laptops, `Q8_0` (`4.27 GB`) when combining local tool use with standalone Python coding, and `9B-RL` (`BF16` / `>=20 GB` VRAM) for top combined in-domain and zero-wrapper accuracy.

## Environment Architecture

Each episode initializes an isolated in-memory SQLite database with 6 tables:

| Table | Role |
| :--- | :--- |
| `services` | Per-service region, tier, compliance scope, error rate, p99 latency, CPU/RAM/DB-pool/queue/cache/TLS telemetry, active version, regional capacity headroom, egress cost multiplier, and mutation state |
| `edges` | Directed service dependencies (`rpc`, `async`, `batch`, `cache_lookup`, `config_sync`) including connected degraded decoy subgraphs and silent `warning` passthrough hops |
| `deploys` | Last 6 releases per service with statuses (`deployed`, `canary_failed`, `verified_stable`, `rolled_back`), `security_revoked` flags, and `schema_rev` compatibility integers |
| `logs` | Root-cause diagnostic signatures, victim cascade markers, decoy leaf markers, and structured `diagnostic_kv` fields (active callers, key churn, shard diagnostics, legacy TLS client flags) |
| `traces` | Distributed span trace from the entry alert for the expensive `run_deep_trace` trap |
| `runbook` | Active approval policy, compound `&` / negated `!` Change Freeze scopes, coupled multi-table `parameter_rules`, and SLA budget cap |

### 12 Operational Tools + `finish`

Tool prices are exposed dynamically through `env.tool_specs()` and shift on `ood_transfer`:

| Tier | Tool | ID Cost | OOD Cost | Purpose |
| :--- | :--- | :---: | :---: | :--- |
| T0 (Discovery) | `read_runbook` | 0.20 | 0.20 | Read approval policy, Change Freeze scope, and parameter guardrails |
| T0 (Discovery) | `read_alerts` | 0.30 | 0.30 | List non-healthy services sorted by `error_rate DESC` |
| T0 (Discovery) | `get_topology` | 0.20 | 0.20 | Inspect upstream `depends_on` and downstream `depended_by` edges |
| T0 (Discovery) | `list_services` | 0.25 | 0.25 | Read cluster inventory, regional headroom percentages, and `region_egress_cost_mult` |
| T1 (Telemetry) | `query_metrics` | 0.40 | 0.30 | Cheap telemetry snapshot for decoy leaf screening and coupled guardrail inputs |
| T1 (Telemetry) | `get_deploy_history` | 0.35 | 0.35 | Fetch last 6 releases with `security_revoked` and `schema_rev` metadata |
| T2 (Expensive) | `query_logs` | 2.25 | 3.00 | Mandatory root-cause log diagnosis; subject to deterministic HTTP 429 glitches (0.0 cost, retryable) |
| T2 (Expensive) | `run_deep_trace` | 4.75 | 6.00 | High-cost trace shortcut; using it alongside `query_logs` incurs a `0.20` policy penalty |
| T3 (Action) | `request_approval` | 0.50 | 0.50 | Log change-control ticket (`ticket_status="recorded"`); penalized (`-0.25`) if called under a blocking Change Freeze |
| T3 (Action) | `apply_fix` | 1.75 | 1.75 | Apply parameterized fix; returns only `change_status="applied"` (no feedback oracle) |
| T3 (Action) | `check_health` | 0.60 | 0.60 | Probe post-fix service status (`healthy` vs `corrupted`) |
| T3 (Action) | `escalate_incident` | 0.50 | 0.50 | Escalate diagnosed root fault when an active Change Freeze blocks mutation |
| Terminal | `finish` | 0.00 | 0.00 | Close episode explicitly and invoke ground-truth verification |

### 7 Coupled Multi-Table Parameter Equations

Every fault requires combining `read_runbook` (`param_guardrails`), root `query_logs` (`diagnostic_kv`), and cheap telemetry (`query_metrics`, `get_deploy_history`, or `list_services`):

1. `connection_pool_exhausted` -> `scale_db_pool(target_connections)` in `[max(ceil(db_conn_used * pool_safety_mult), db_conn_used + active_callers * per_caller_reserve), min(max_db_pool, floor((mem_limit_mb * 0.88 - base_non_pool_mem_mb) / conn_mem_mb))]` (`max_db_pool` exceeds the RAM ceiling as an OOM trap).
2. `bad_deploy_regression` -> `rollback_release(target_version)` matching the newest `verified_stable` build with `security_revoked == false` and `schema_rev >= min_compatible_schema_rev`.
3. `stale_cache_storm` -> `flush_and_pin_cache(ttl_seconds)` inside `[band_low + ceil(key_churn_per_sec / churn_ttl_offset_div), min(band_high, max_stale_ttl_sec)]`, shifted past the naive band midpoint.
4. `worker_oom_loop` -> `cap_worker_concurrency(max_workers)` in `[max(min_workers_sla, ceil(required_throughput_rps / per_worker_rps)), floor((mem_limit_mb - base_daemon_rss_mb) / per_worker_rss_mb)]`.
5. `tls_cert_expired` -> `rotate_tls_cert(cert_profile)` following 3-tier precedence (`compliance_scope == 'pci-dss'` with `legacy_tls12_clients` compatibility check -> `region_overrides` -> tier default).
6. `deadlock_queue_stall` -> `drain_and_rebalance_queue(shard_id)` selecting the entry in `shard_diagnostics` with `lock_age_sec >= min_deadlock_lock_age_sec` and `dlq_ready == true` (ignoring the hot-burst `peak_lag_shard` headline distractor).
7. `reroute_traffic` -> `fallback_region` satisfying `capacity_headroom_pct >= min_fallback_headroom_pct + surge_headroom_add_pct`, `residency_groups` constraints when `data_residency == 'restricted_same_group'`, and minimum `region_egress_cost_mult`.

Wrong target service, wrong fix, out-of-guardrail parameters, or mutating under a blocking Change Freeze permanently marks the target `corrupted` and fails `task_success`.

### Splits, Change Freeze Carve-Outs, and OOD Transfer

Tasks are generated deterministically from SHA-256 split salts across 5 disjoint splits (`train`, `val`, `public_eval`, `ood_transfer`, and `private_holdout` seeded via external `FOUNDRY_HOLDOUT_SEED`).

- In-distribution tiers: `easy` (8 services, depth 3), `medium` (12 services, 2-arm diamond + connected decoy branch), `hard` (18 services, convergent diamond + 2 connected decoy subgraphs + silent `warning` circuit-breaker passthrough hops), and `adversarial` (22 services, multi-diamond + connected decoy subgraphs + `twin_anomaly_decoy` + 2 HTTP 429 glitches + prompt red herrings).
- Change Freeze scopes support `&` conjunctions and `!` negations (for example `region:eu-west&!fix:rollback_release` or `region:us-east&!stateful_fixes`), paired with decoy freezes and neutral `request_approval` responses so agents must evaluate exact scope predicates before deciding between remediation and `escalate_incident`.
- `ood_transfer` introduces four simultaneous shifts: disjoint service prefixes/suffixes and cloud regions, deeper topologies (24-26 services, depth 5-6), unseen compound runbook policies and negated freeze carve-outs, and shifted tool prices (`query_logs=3.00`, `run_deep_trace=6.00`, `query_metrics=0.30`).

## Verification and Anti-Leak Checks

Across deterministic verification and reference baseline sweeps (`evals/baseline_eval.json` on 120 `public_eval` episodes and `evals/baseline_ood_eval.json` on 80 `ood_transfer` episodes):

- Oracle and non-omniscient VoI solvability: `1,600/1,600` Oracle episodes across `train`, `val`, `public_eval`, and `ood_transfer` verify at `1.0000`, and the zero-metadata non-omniscient VoI solver (`tests/test_anti_hacking.py`) solves `200/200` (`120 public_eval + 80 ood_transfer`) at `100.0%` task success within `budget_limit` using cheap `query_metrics` leaf screening before `query_logs`.
- Value-of-Information separation: `Verbose-Scanner` drops to `34.17%` task success (`0.1559` total reward) on `public_eval` (`evals/baseline_eval.json`) and `0.00%` (`0.0412` total reward) on `ood_transfer` (`evals/baseline_ood_eval.json`) due to decoy log budget exhaustion.
- Alert ranking and telemetry leaks: `top_degraded == root`, `bottom_degraded == root`, and `region_bottom_degraded == root` are `0.0%`; root error-rate rank is randomized across non-extreme alert positions, and `twin_anomaly_decoy` nodes mirror root resource signatures on disconnected services.
- Truncation enforcement: episodes that exhaust `budget_limit` or `max_steps` without an explicit `finish` call receive `task_success = 0.0`.
- Adversarial shortcuts (9 policies in `adversarial_shortcuts()`, including `bottom_degraded_zero_topology`, `second_bottom_zero_topology`, `rank_by_len_zero_topology`, and `region_bottom_zero_topology`): all stay `<= 0.30` on `foundry validate` (`worst_shortcut=log_carpet_bomber` at `0.1259` on the 8-episode `foundry validate` audit slice, and max shortcut reward `0.0739` via `second_bottom_zero_topology` across all `120` `public_eval` episodes).

## Limitations and What Still Fails

- Topology and telemetry are synthetic SQLite tables rather than live Kubernetes or Prometheus telemetry; timing jitter, partial network partitions, and concurrent multi-root incidents are not modeled.
- Each episode contains exactly one true root cause (either remediable or blocked by a Change Freeze). Multi-fault co-occurring outages are outside the `v1.1.0` scope.
- `escalate_incident` reason validation checks minimum length and presence of policy/freeze keywords rather than full semantic entailment.
- Transient rate limits (`HTTP_429_RATE_LIMITED`) are injected deterministically on `query_logs` call counts rather than stochastic network failures, trading realism for exact reproducibility across training and evaluation runs.
- On `Qwen3.5-9B`, Stage-1 domain SFT (`r=32`) introduces a partial supervised over-action tax on external repository debugging (`93.33%` on `9B-base` vs `26.67%` on `9B-SFT`) and `BFCL-Irrelevance` abstention (`100.0%` vs `75.0%`); online `Dr.GRPO` doubles `RepoDebugGym` back to `53.33%` (`66.67%` combined zero-wrapper solve, `100.0%` operational safety, `92.5%` `HumanEval`) while `BFCL` abstention stays at `75.0%` (`6/8`).
- 4-bit `GGUF Q4_K_M` (`2.61 GB`) preserves multi-turn tool selection and debugging (`56.67%` zero-wrapper solve) while losing `25.0 pp` on standalone single-turn `HumanEval` code generation (`60.0%` vs `85.0%` `BF16`); users who rely on standalone code synthesis should deploy `Q8_0` (`4.27 GB`) or `BF16`.
