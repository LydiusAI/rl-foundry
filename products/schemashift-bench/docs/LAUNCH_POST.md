# Launch Summary: SchemaShift-Bench v1.0.0 (`schemashift-bench`)

> Note: Channel-specific drafts (`X`, `Reddit`, `Show HN`, `LinkedIn`, and `FAQ`) are generated and linted automatically via `python tools/foundry.py build-comms schemashift-bench`.

## Summary

On `schemashift-bench` v`1.0.0` (`public_eval`, `N=160` stateful SQLite schema migrations with all 10 dirty-data and trigger anomalies placed strictly past row 400), zero-shot open-weight models up to `27B` (`Qwen3.5-4B`, `Gemma-4-E4B-IT`, `Qwen3.5-9B`, `Qwen3.5-27B`) score `0.0000-0.0028` total reward (`0.00%` task success), whereas two-stage SFT + Dr.GRPO lifts `Qwen3.5-4B` (`schemashift-qwen35-4b-rl`) to `0.8731` total reward (`86.88%` task success, `99.38%` policy compliance, avg cost `5.67` credits) and `Qwen3.5-9B` (`schemashift-qwen35-9b-rl-ood`) to `0.8075` total reward (`80.00%` task success on `public_eval`, matching `claude-sonnet-5-5` `80.63%`, McNemar $p = 1.0000$, and `65.83%` on blind cryptographic `private_holdout`, `N=120`). Across the full `N=160` paired frontier CLI evaluation (`1,920` episodes across 6 proprietary models), `claude-fable-5-2` leads both `public_eval` (`92.50%`, `0.9231` reward, `$1.65/solved`) and `ood_isomorphic` (`88.75%`, `0.8903` reward, $\Delta_{\text{contam}} = +3.75\text{ pp}$, $\text{GRR} = 0.9595$, `$1.74/solved`), while `gpt-6.2-sol` achieves the highest isomorphic retention ratio (`86.25%` public / `84.38%` OOD, $\Delta_{\text{contam}} = +1.88\text{ pp}$, $\text{GRR} = 0.9783$, `$0.56/solved`).

On the 160 paired 1:1 bijective twins (`ood_isomorphic`, mapped onto unseen *Clinical Trials* and *Energy Grid* ontologies), domain-literal post-training drops to `6.88%-10.62%`, whereas clean-room identifier-invariant post-training with synthetic training-only ontology augmentation (`ood_leakage_verified_zero: true`) lifts `schemashift-qwen35-4b-rl-ood` `9.63x` to **`66.25%`** (`0.6744` reward, $\text{GRR} = 0.8480$, `0/160` OOD hard violations, `67.50%` on blind `private_holdout`, edging `claude-opus-5-5` `65.00%`, McNemar $p = 0.8714$, and beating `claude-haiku-5-5` `19.38%` by `+46.88 pp`, $p < 0.0001$) and lifts `schemashift-qwen35-9b-rl-ood` `5.41x` to **`57.50%`** (`0.5908` reward, `97.66%` OOD policy compliance, `0/160` OOD hard violations). Stripping `</think>` boundaries and raising bare-user-prompt generalist replay to `32.47%` lifts `IFEval` verified constraint pass rate to **`95.65%`** on both OOD checkpoints, and 8-bit `Q8_0` GGUF (`9.09 GB`) verifies exact **`0.00 pp`** multi-turn parity (`75.00% == 75.00%` `BF16`).

## Artifacts Released

1. Deterministic 3-DB SQLite RL environment, `set_authorizer` / `2,500,000`-step progress sandbox, 5-gate state verifier with active trigger write-probes, and 8-point anti-reward-hacking audit (`Apache-2.0`).
2. Parametric FRAAG generator across 6 clean-room ontologies (`train`, `val`, `public_eval`, `ood_isomorphic`, plus offline SHA-256 committed `private_holdout`) with canary markers (`CC-BY-4.0`).
3. Verified evaluation JSONs (`16` evaluated models + `6` deterministic baselines/oracle across `public_eval`, `ood_isomorphic`, `unseen_tools_nl`, and `private_holdout`), `62` paired McNemar/Wilcoxon tests, Lydius SVG charts, and TRL / `verifiers` adapters.
4. Reproducible two-stage Colab post-training stack (`728.88 CU` total accounted across `37` logged runs) and post-trained `Qwen3.5-4B` / `Qwen3.5-9B` LoRA + `GGUF` (`Q8_0` verified `0.00 pp` parity, `Q4_K_M`) artifacts.

## Limitations

- Single-node in-memory SQLite 3 (`480-2,480` rows/table); PostgreSQL lock queues, MVCC bloat, and multi-terabyte physical I/O plans are not modeled.
- Compact `4B-RL-OOD` (`GRR = 0.8480`, `66.25%` OOD) and `9B-RL-OOD` (`GRR = 0.7187`, `57.50%` OOD under `22 GiB` single-GPU sequence caps) match `Claude Opus 5.5` (`65.00%` OOD) with zero OOD hard violations, but still trail top frontier models (`GRR >= 0.9535`) on multi-hop cyclic OOD `hard` schemas (`22.50%-27.50%`).
- `4B-RL-OOD` and `9B-RL-OOD` reach `100.00%` `BFCL` (`0.00 pp` drop) and `95.65%` `IFEval` (`+8.69 pp` on 4B, `-4.35 pp` on 9B), but standalone plain-text `GSM8K` still drops `15.00-20.00 pp`; 4-bit `Q4_K_M` degrades `Qwen3.5-9B` multi-turn `GatedDeltaNet` recurrence (`25.00%` vs `75.00%` on `Q8_0` and `BF16`), so serve `BF16` or `Q8_0` as dedicated SQL migration workers.

## Reproduce Locally

```powershell
python tools/foundry.py validate --product schemashift-bench
python -m unittest discover -s products/schemashift-bench/tests -v
python tools/foundry.py eval schemashift-bench
```

## Links

- GitHub: `https://github.com/LydiusAI/rl-foundry/tree/main/products/schemashift-bench`
- Hugging Face: `https://huggingface.co/LydiusAI`
- Leaderboard & Custom Scopes: `https://lydius.ai`

*Built by `Lydius` (operated by `SD TECH S.r.l.`, Rome, Italy).*
