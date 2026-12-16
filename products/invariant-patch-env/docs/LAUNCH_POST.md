# Launch Summary: InvariantPatch-RL v1.0.0 (`invariant-patch-env`)

> Note: Channel-specific drafts (`X`, `Reddit`, `Show HN`, `LinkedIn`, and `FAQ`) are generated and linted automatically via `python tools/foundry.py build-comms invariant-patch-env`. Flagship `9B` and `4B` checkpoints, `Q8_0` / `Q4_K_M` GGUFs, and the `invariant-patch-bench` dataset are publicly released under `LydiusAI` (`status: "released"`).

## Summary

On `invariant-patch-env` v`1.0.0` (`PAIGE-v2`, `6-8` module Python repositories across 8 architectural topologies plus standalone `ExternalBugBench-40`), Gate-Knockout analysis across 7 proprietary frontier models (`evals/frontier_eval.json`) demonstrates that evaluating code repair without golden-equivalence and `100%` semantic mutant-kill verification (`Gate 4: I_mutant_kill`) inflates apparent `public_eval` (`N=24`) pass rates by `+33.3 pp` on `claude-sonnet-5-5` (`66.67% -> 100.0%`), `+25.0 pp` on `claude-haiku-5-5` (`45.83% -> 70.83%`), `+16.7 pp` on `claude-opus-5-5` (`79.17% -> 95.83%`), and **`+91.7 pp` on `gpt-6.2-sol`** (`4.17% -> 95.83%`). On out-of-generator `ExternalBugBench-40` (`N=40`), `gpt-6.3-astra` (`100.00%` across all five `PAIGE-v2` splits) fixes `39/40` (`97.5%`) bugs behaviorally across Gates 1, 2, 3, and 5, yet `19/40` (`+47.5 pp` knockout inflation) of its authored regression tests allow certified semantic boundary mutants to survive (`50.00%` true 5-gate pass vs `claude-fable-5-2` at **`85.00%`**).

Across 5 zero-shot open-weight baselines up to `35B` (`Qwen3.5-4B`, `Gemma-4-E4B-IT`, `Qwen3.5-9B`, `Qwen3.5-27B-GPTQ-Int4`, and `Qwen3.5-35B-A3B-GPTQ-Int4`), every model scores **`0.00%`** across `public_eval`, `ood_lexical`, `ood_price_shift`, `ood_structural`, and blind `private_holdout` (`N=40` each), even though `Qwen3.5-27B-GPTQ-Int4` (`52.50%`, `21/40`) and `Qwen3.5-35B-A3B-GPTQ-Int4` (`55.00%`, `22/40`) match or slightly edge `gpt-6.3-astra` (`50.00%`, `20/40`) on standalone 4-file `ExternalBugBench-40`. Two-stage Causal-Prefix VoI SFT (`92.50%` ID on `4B-SFT`, `87.50%` on `9B-SFT`) + Online Multi-Turn Dr.GRPO (`lora_dropout=0.0`, Bug-Lattice Back-Off) brings `Qwen3.5-4B` (`qwen35-4b-invpatch-rl`, `seed=101`) to **`90.00%`** on `public_eval` (`0.8969` reward, `0.0%` conditional Green-CI error, `99.8%` policy compliance; 3-seed mean **`90.83% +- 1.44%`**), **`80.00%`** on `ood_lexical` (`75.83%` 3-seed mean), **`85.00%`** on `ood_price_shift` (`82.50%` mean), **`75.00%`** on `unseen_tools_nl` (`70.83%` `arm4` mean; **`75.00% +- 0.00%`** `arm3` mean), **`17.50%`** (`12.50%–22.50%` 3-seed range) on held-out `T7/T8` `ood_structural`, and **`62.50%`** on blind `private_holdout` (`60.83%` `arm4` mean; `62.50%` on `4B-SFT`). `Qwen3.5-9B` (`qwen35-9b-invpatch-rl`) reaches **`87.50%`** `public_eval`, **`82.50%`** `ood_lexical` (`+5.00 pp` over `9B-SFT`), **`77.50%`** `ood_price_shift` (`82.50%` on `9B-SFT`), **`72.50%`** `unseen_tools_nl`, **`12.50%`** `external_bugbench_40`, **`50.00%`** `private_holdout`, **`95.99%`** across the `274`-task retention suite (`0 / 220` canary tool leaks), and **`84.38% == 84.38%` (`0.00 pp` drift)** live `Q8_0` GGUF parity (`N=32` `val`).

## Artifacts Released (`status: "released"`)

1. Hardened one-shot disposable sandbox (`python -I -S -X utf8`, Win32 Job Objects / Linux `RLIMIT`, HMAC-authenticated binary verdict pipe), Python-3.12/3.13 bit-identical abstract cost meter (`cost_meter.py`), 5-gate `InvariantPatchVerifier` (`0 / 200` false rejections, `100.0%` self-mutation kill score), and `8/8` passing `foundry validate` audit (`Apache-2.0`).
2. `ContractIR` specification compiler, 8-topology `PAIGE-v2` generator (`T1..T6` core + `T7..T8` held-out structural OOD with `0` AST-skeleton overlap and `0.00%` AST-Nearest-Neighbor memorization control), exhaustive $2^{|S|}$ defect-subset certifier, and standalone `ExternalBugBench-40` transfer suite (`CC-BY-4.0`).
3. Verified evaluation JSONs (`7` frontier CLI models, `5` zero-shot open-weight models up to `35B-A3B`, and `12` distinct post-trained checkpoints: `2` Stage-1 SFT, `1` `9B` Stage-2 RL, and `9` three-seed `4B` causal ablation runs across `7` splits where `arm4:101` serves as `qwen35-4b-invpatch-rl`, plus `6` `274`-task/`220`-canary retention evaluations and `2` live `llama-server` GGUF parity suites), paired McNemar/Wilcoxon/bootstrap tests, and Lydius SVG charts.
4. Reproducible two-stage Colab post-training stack (`634.17 CU` accounted across `36` logged runs under the `940.00 CU` hard cap) and publicly released `Qwen3.5-4B` / `Qwen3.5-9B` `safetensors` + `GGUF` (`Q8_0` verified parity, `Q4_K_M`) checkpoints and `invariant-patch-bench` dataset under `LydiusAI`.

## Limitations

- Single-process deterministic Python 3.12+ workspaces (`6-8` files, `320-750` LOC) with abstract complexity metering (`C_ops`, $\hat{e} \le 1.35$); kernel thread races, distributed network sockets, and 100k-LOC monorepo retrieval are not modeled.
- Compact `4B-RL` (`12.50%–22.50%` across 3 seeds, mean `17.50%`) and `9B-RL` (`7.50%`) lift held-out `T7/T8` `ood_structural` above `0.00%` zero-shot baselines (`0.00%` up to `35B-A3B`), yet remain far below ultra-frontier models (`100.00%` on `GPT-6.3 Astra` and `Claude Fable 5.2`) when 3 unfamiliar architectural defects compose simultaneously.
- Warm-starting from 5-gate certified Stage-1 SFT (`92.50%` `public_eval`) means pooled `N=120` `arm4` vs `arm2` task-success deltas on `public_eval` (`+1.67 pp`, exact McNemar $p = 0.7744$) do not reach statistical significance under the pre-registered $p < 0.01$ threshold at `448` rollouts (with a minor ID continuous-reward dip vs `4B-SFT`: `-1.67 pp` SR / `-0.0176` reward on `arm4`, Wilcoxon $p = 0.0058$, McNemar $p = 0.7266$; `-4.17 pp` SR / `-0.0395` reward on `arm3`, Wilcoxon $p = 0.0095$, McNemar $p = 0.1250$), while 4-bit `Q4_K_M` GGUF degrades multi-turn `GatedDeltaNet` recurrence (`-18.75 pp` on `4B`, `-53.13 pp` on `9B`); deploy `BF16` or 8-bit `Q8_0`.

## Reproduce Locally

```powershell
python tools/foundry.py validate --product invariant-patch-env
python -m unittest discover -s products/invariant-patch-env/tests -v
python tools/foundry.py eval invariant-patch-env
```

## Links

- GitHub: `https://github.com/LydiusAI/rl-foundry/tree/main/products/invariant-patch-env`
- Hugging Face Dataset (`CC-BY-4.0`): `https://huggingface.co/datasets/LydiusAI/invariant-patch-bench`
- Hugging Face Models (`9B` & `4B`, `BF16` + `GGUF`): `https://huggingface.co/LydiusAI/invariant-patch-qwen35-9b-rl` · `https://huggingface.co/LydiusAI/invariant-patch-qwen35-9b-rl-gguf` · `https://huggingface.co/LydiusAI/invariant-patch-qwen35-4b-rl` · `https://huggingface.co/LydiusAI/invariant-patch-qwen35-4b-rl-gguf`
- Leaderboard & Custom Scopes: `https://lydius.ai`

*Built by `Lydius` (operated by `SD TECH S.r.l.`, Rome, Italy).*
