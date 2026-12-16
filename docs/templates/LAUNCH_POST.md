# Launch Draft Template: <Product Name> (`<slug>`)

> Note: Prefer generating verified channel drafts automatically via `python tools/foundry.py build-comms <slug>`. Follow `.agents/rules/editorial-voice.md` (no AI tells, no unverified claims, explicit limitations).

## Summary
On `<slug>` v`<version>` (`<split>`, N=`<episodes>`), `<reference_model>` scored `<before_reward>` total reward (`<before_success>` task success, avg cost `<before_cost>`) vs. `<candidate_model>` at `<after_reward>` (`<after_success>` task success, avg cost `<after_cost>`).

## Artifacts Released
1. Deterministic RL environment and 8-point anti-reward-hacking audit (`Apache-2.0`)
2. Parametric train/val/public_eval/OOD splits with canary and external holdout SHA-256 commitment (`CC-BY-4.0`)
3. Evaluation JSONs, Pareto SVG charts, and `verifiers` / TRL adapters
4. Optional post-trained checkpoint (`safetensors` + GGUF) and reproducible training script

## Limitations
- State what the simulator does not model and where evaluated models still fail.

## Reproduce Locally
```bash
python tools/foundry.py validate --product <slug>
python tools/foundry.py eval <slug>
```

## Links
- GitHub: `<github_url>`
- Hugging Face: `<hf_url>`
- Leaderboard & Custom Scopes: `<site_url>`

*Built by `<studio_name>` (operated by `<legal_entity>`, `<location>`).*
