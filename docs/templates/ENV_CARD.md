# <Environment Name> (`<slug>`)

## Problem & Failure Mode
Describe the specific multi-turn agent failure mode this environment targets (e.g., silent policy violations, redundant tool loops, schema drift).

## State, Tools & Budget Accounting
List available tools, per-call costs, and step/credit limits.

## Deterministic Verifier & 8-Point Anti-Reward-Hacking Guarantees
Explain exact ground-truth state checks and summarize results from the 8-point audit (determinism, oracle solvability, no-op cap, loop truncation, reset isolation, split disjointness, shortcut-adversary cap, and +1 call cost sensitivity).

## Ecosystem Adapters
- Pure Python stdlib (`BaseRLEnv`)
- OpenAI/vLLM tool schemas (`to_openai_tools`)
- TRL GRPO reward function (`make_trl_reward_fn`)
- Zero-dependency data/rubric bridge toward Prime Intellect `verifiers` (`VerifiersEnvAdapter`)

## Quickstart & Audit
```powershell
python tools/foundry.py validate --product <slug>
python tools/foundry.py eval <slug>
python tools/foundry.py render-charts <slug>
```

## Limitations & What Still Fails
List known simulator boundaries, unmodeled production side effects, and edge cases explicitly.

---
*Built by `<studio_name>` (operated by `<legal_entity>`, `<location>`). Need a private RL environment, verifier audit, or custom benchmark? See our request templates on `<site_url>#work-with-us`.*
