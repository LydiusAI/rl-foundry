# __NAME__ (`__SLUG__`)

__SUMMARY__

## Checklist Before Moving to `audited`
- [ ] Disjoint `train` / `val` / `public_eval` splits + external `FOUNDRY_HOLDOUT_SEED`
- [ ] Deterministic ground-truth verifier with zero feedback oracle leaks
- [ ] `adversarial_shortcuts()` + `naive_heuristic()` implemented
- [ ] Wire `entrypoints` in `product.json` and pass `python tools/foundry.py validate --product __SLUG__`
