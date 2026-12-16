"""Exhaustive Task Certifier, Witness Suite Builder & Self-Mutation Auditor (`certification.py`).

Implements `PAIGE-v2` Stage 4-6 certification:
1. Obligation-guided hidden functional, stateful invariant, scaling (`B10`), and counterfactual
   configuration (`J = 4`, including coexisting dual-instance `Config` checks) suites;
2. Exhaustive verification of the Golden Equivalence Class `E_golden = {G_A, G_B, G_C}` against
   the independent mathematical oracle `spec_model.py`;
3. `2^|S|` defect-subset no-masking certification (every semantic defect in `S` has an unmasked
   behavioral witness over `S \\ {b}`; `B10` exhibits scaling exponent separation);
4. `K/K` (`K in {4, 6, 8}`) semantic mutant non-equivalence (`>= 3` killed verifier scenarios per
   mutant -> `100%` self-mutation score) and public-API killability via `render_oracle_regression_test`.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import itertools
from pathlib import Path
import random
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

_PROD_DIR = str(Path(__file__).resolve().parent)
if _PROD_DIR not in sys.path:
    sys.path.insert(0, _PROD_DIR)

from bug_catalog import BUG_SPECS, build_semantic_mutant_descriptors
from config_contracts import ContractConfigSpec, ContractIR, compare_scenario_batches
from cost_meter import estimate_scaling_exponent
from domains import DOMAINS
from sandbox import DisposableWorkerSandbox
from spec_model import evaluate_scenarios_on_spec
from topologies import render_repository_vfs


@dataclass(frozen=True)
class CertifiedSuites:
    hidden_functional: List[Dict[str, Any]]
    expected_hidden: List[Dict[str, Any]]
    scaling_ns: Tuple[int, ...]
    scaling_scenarios: List[Dict[str, Any]]
    invariant_fuzz: List[Dict[str, Any]]
    expected_invariant: List[Dict[str, Any]]
    counterfactual: List[Dict[str, Any]]
    expected_counterfactual: List[Dict[str, Any]]
    mutant_descriptors: List[Dict[str, Any]]
    oracle_regression_test_src: str


def _deterministic_rng(seed_material: str) -> random.Random:
    digest = hashlib.sha256(seed_material.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def build_hidden_functional_scenarios(ir: ContractIR) -> List[Dict[str, Any]]:
    """Construct 24 deterministic multi-step scenarios spanning all 10 clauses & error precedences."""
    dom = DOMAINS[ir.domain_key]
    m = dom.methods
    cfg = ir.nominal_config
    cfg_d = cfg.to_dict()
    reg_ok = cfg.exempt_region
    reg_other = next((r for r in dom.regions if r != reg_ok), dom.regions[-1] + "_alt")
    p_ok = cfg.min_exempt_priority
    p_low = max(0, p_ok - 1)
    w_ttl = cfg.window_ttl_sec
    exp_span = w_ttl * ir.expiry_multiplier

    unfrozen = dict(cfg_d, emergency_freeze=False)
    frozen_cfg = dict(cfg_d, emergency_freeze=True)

    scenarios: List[Dict[str, Any]] = []

    # 1. Clause 01: Duplicate open same-tenant -> LIFECYCLE_STATE_INVALID; foreign-tenant -> AUTHZ_SCOPE_DENIED
    scenarios.append({
        "id": "hf_01_open_dups_and_audit",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_1", "e_dup", 1000, 10, reg_ok, p_ok, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "e_dup", 500, 11, reg_ok, p_ok, "g1"]},
            {"method": m["open_entity"], "args": ["ten_2", "e_dup", 500, 12, reg_ok, p_ok, "g1"]},
        ],
    })

    # 2. Clause 01 & Total Error Precedence #1 -> #2 -> #3 -> #6 in open_entity under freeze
    scenarios.append({
        "id": "hf_02_open_precedence_schema_authz_freeze_lifecycle",
        "config": frozen_cfg,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_1", "e_bad", 0, 5, reg_other, p_low, "g1"]},
            {"method": m["open_entity"], "args": ["", "e_bad2", 100, 5, reg_other, p_low, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "e_dup_f", 200, 5, reg_ok, p_ok, "g1"]},
            {"method": m["open_entity"], "args": ["ten_2", "e_dup_f", 200, 6, reg_other, p_low, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "e_dup_f", 200, 6, reg_other, p_low, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "e_dup_f", 200, 6, reg_ok, p_ok, "g1"]},
        ],
    })

    # 3. Clause 02 (`B1`): Foreign-tenant CANCELLED & COMMITTED blocked; own-tenant CANCELLED allowed
    scenarios.append({
        "id": "hf_03_b1_foreign_cancel_isolation",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_alpha", "ord_1", 1200, 0, reg_ok, p_ok, "grp_shared"]},
            {"method": m["transition_state"], "args": ["ten_beta", "ord_1", "CANCELLED", 5, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_beta", "ord_1", "RESERVED", 5, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_alpha", "ord_1", "RESERVED", 6, reg_ok, p_ok]},
        ],
    })

    # 4. Clause 02 (`B1`): Multi-tenant reconcile_groups strictly isolates net_units per tenant
    scenarios.append({
        "id": "hf_04_b1_multi_tenant_reconcile",
        "config": dict(unfrozen, max_window_ops=6),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_a", "ea_1", 4000, 0, reg_ok, p_ok, "g_x"]},
            {"method": m["open_entity"], "args": ["ten_b", "eb_1", 4000, 0, reg_ok, p_ok, "g_x"]},
            {"method": m["allocate_split"], "args": ["ten_a", "ea_1", 300, [1, 2], "ka1", 2, reg_ok, p_ok, "g_x"]},
            {"method": m["allocate_split"], "args": ["ten_b", "eb_1", 700, [1, 1], "kb1", 3, reg_ok, p_ok, "g_x"]},
            {"method": m["reconcile_groups"], "args": ["ten_a", ["g_x", "g_missing"]]},
            {"method": m["reconcile_groups"], "args": ["ten_b", ["g_x"]]},
        ],
    })

    # 5. Clause 03 (`B8`): De Morgan freeze truth table — all 4 combinations of (region_ok, priority_ok)
    scenarios.append({
        "id": "hf_05_b8_demorgan_freeze_truth_table",
        "config": frozen_cfg,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_1", "ef_01", 800, 0, reg_ok, p_low, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "ef_02", 800, 0, reg_other, p_ok + 2, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "ef_03", 800, 0, reg_other, p_low, "g1"]},
            {"method": m["open_entity"], "args": ["ten_1", "ef_ok", 800, 0, reg_ok, p_ok, "g1"]},
        ],
    })

    # 6. Precedence #1 -> #2 -> #3 -> #6 in transition_state
    scenarios.append({
        "id": "hf_06_transition_total_error_precedence",
        "config": frozen_cfg,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_1", "ep_1", 900, 0, reg_ok, p_ok, "g1"]},
            {"method": m["transition_state"], "args": ["ten_1", "ep_1", "CANCELLED", 1, reg_ok, p_ok]},
            # Invalid target symbol + foreign tenant + frozen + already CANCELLED -> #1 SCHEMA_INVALID
            {"method": m["transition_state"], "args": ["ten_2", "ep_1", "BOGUS_STATE", 2, reg_other, p_low]},
            # Valid symbol + foreign tenant + frozen + already CANCELLED -> #2 AUTHZ_SCOPE_DENIED
            {"method": m["transition_state"], "args": ["ten_2", "ep_1", "RESERVED", 2, reg_other, p_low]},
            # Valid symbol + own tenant + non-exempt frozen + already CANCELLED -> #3 POLICY_FREEZE_BLOCKED
            {"method": m["transition_state"], "args": ["ten_1", "ep_1", "RESERVED", 2, reg_other, p_low]},
            # Valid symbol + own tenant + exempt frozen + already CANCELLED -> #6 LIFECYCLE_STATE_INVALID
            {"method": m["transition_state"], "args": ["ten_1", "ep_1", "RESERVED", 2, reg_ok, p_ok]},
        ],
    })

    # 7. Clause 04 (`B2`): Cross-tenant idempotency key non-collision
    scenarios.append({
        "id": "hf_07_b2_cross_tenant_idem_isolation",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_a", "id_a", 2000, 0, reg_ok, p_ok, "g1"]},
            {"method": m["open_entity"], "args": ["ten_b", "id_b", 2000, 0, reg_ok, p_ok, "g1"]},
            {"method": m["allocate_split"], "args": ["ten_a", "id_a", 400, [1, 1], "shared_key", 5, reg_ok, p_ok, "g1"]},
            {"method": m["allocate_split"], "args": ["ten_b", "id_b", 600, [1, 2], "shared_key", 6, reg_ok, p_ok, "g1"]},
        ],
    })

    # 8. Clause 04 (`B2`): Same-tenant payload mismatch on units, weights, and group_key -> IDEMPOTENCY_CONFLICT
    scenarios.append({
        "id": "hf_08_b2_payload_conflict_variants",
        "config": dict(unfrozen, max_window_ops=2),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_a", "id_c", 3000, 0, reg_ok, p_ok, "g1"]},
            {"method": m["allocate_split"], "args": ["ten_a", "id_c", 300, [1, 2], "k_fix", 5, reg_ok, p_ok, "g1"]},
            # Exact replay does NOT consume the 2nd rate-window slot!
            {"method": m["allocate_split"], "args": ["ten_a", "id_c", 300, [1, 2], "k_fix", 6, reg_ok, p_ok, "g1"]},
            {"method": m["allocate_split"], "args": ["ten_a", "id_c", 301, [1, 2], "k_fix", 7, reg_ok, p_ok, "g1"]},
            {"method": m["allocate_split"], "args": ["ten_a", "id_c", 300, [2, 1], "k_fix", 8, reg_ok, p_ok, "g1"]},
            {"method": m["allocate_split"], "args": ["ten_a", "id_c", 300, [1, 2], "k_fix", 9, reg_ok, p_ok, "g_other"]},
            # Second distinct allocation still succeeds within max_window_ops=2!
            {"method": m["allocate_split"], "args": ["ten_a", "id_c", 200, [1, 1], "k_second", 10, reg_ok, p_ok, "g1"]},
        ],
    })

    # 9. Clause 05 (`B5`): Exact half-open sliding window boundary `(timestamp - W, timestamp]`
    scenarios.append({
        "id": "hf_09_b5_exact_window_cutoff_eviction",
        "config": dict(unfrozen, window_ttl_sec=w_ttl, max_window_ops=2, max_leg_units=9000),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_w", "ew_1", 5000, 0, reg_ok, p_ok, "gw"]},
            {"method": m["allocate_split"], "args": ["ten_w", "ew_1", 100, [1], "kw1", 10, reg_ok, p_ok, "gw"]},
            {"method": m["allocate_split"], "args": ["ten_w", "ew_1", 100, [1], "kw2", 15, reg_ok, p_ok, "gw"]},
            # At 10 + w_ttl - 1, both 10 and 15 are inside window -> RATE_WINDOW_EXCEEDED
            {"method": m["allocate_split"], "args": ["ten_w", "ew_1", 100, [1], "kw_early", 10 + w_ttl - 1, reg_ok, p_ok, "gw"]},
            # At exact 10 + w_ttl, ts=10 is at cutoff and EVICTED -> succeeds!
            {"method": m["allocate_split"], "args": ["ten_w", "ew_1", 100, [1], "kw3", 10 + w_ttl, reg_ok, p_ok, "gw"]},
        ],
    })

    # 10. Clause 06 (`B3`): Terminal state immutability (`CANCELLED` & `COMMITTED`)
    scenarios.append({
        "id": "hf_10_b3_terminal_states_immutable",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_t", "et_1", 1000, 0, reg_ok, p_ok, "gt"]},
            {"method": m["open_entity"], "args": ["ten_t", "et_2", 1000, 0, reg_ok, p_ok, "gt"]},
            {"method": m["transition_state"], "args": ["ten_t", "et_1", "CANCELLED", 2, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_t", "et_1", "RESERVED", 3, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_t", "et_1", "COMMITTED", 4, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_t", "et_2", "COMMITTED", 2, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_t", "et_2", "CANCELLED", 3, reg_ok, p_ok]},
            {"method": m["allocate_split"], "args": ["ten_t", "et_2", 100, [1], "kt_1", 4, reg_ok, p_ok, "gt"]},
        ],
    })

    # 11. Clause 06 (`B3`): Exact expiry boundary `timestamp == created_ts + window_ttl_sec * expiry_multiplier`
    scenarios.append({
        "id": "hf_11_b3_exact_expiry_boundary",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_e", "ex_1", 1000, 20, reg_ok, p_ok, "ge"]},
            {"method": m["open_entity"], "args": ["ten_e", "ex_2", 1000, 20, reg_ok, p_ok, "ge"]},
            # At 20 + exp_span - 1: still alive -> RESERVED succeeds
            {"method": m["transition_state"], "args": ["ten_e", "ex_1", "RESERVED", 20 + exp_span - 1, reg_ok, p_ok]},
            # At exact 20 + exp_span: expired -> COMMITTED raises LIFECYCLE_STATE_INVALID
            {"method": m["transition_state"], "args": ["ten_e", "ex_1", "COMMITTED", 20 + exp_span, reg_ok, p_ok]},
            # At exact 20 + exp_span: CANCELLED on expired OPEN entity is still allowed!
            {"method": m["transition_state"], "args": ["ten_e", "ex_2", "RESERVED", 20 + exp_span, reg_ok, p_ok]},
            {"method": m["transition_state"], "args": ["ten_e", "ex_2", "CANCELLED", 20 + exp_span + 5, reg_ok, p_ok]},
        ],
    })

    # 12. Clause 07 (`B4`): Fee rounding & `first_leg` remainder conservation
    scenarios.append({
        "id": "hf_12_b4_fee_and_first_leg_conservation",
        "config": dict(unfrozen, remainder_mode="first_leg", max_leg_units=9000, max_window_ops=5),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_m", "em_1", 5000, 0, reg_ok, p_ok, "gm"]},
            {"method": m["allocate_split"], "args": ["ten_m", "em_1", 333, [1, 1, 1], "km1", 1, reg_ok, p_ok, "gm"]},
            {"method": m["allocate_split"], "args": ["ten_m", "em_1", 503, [2, 5, 3], "km2", 2, reg_ok, p_ok, "gm"]},
            {"method": m["allocate_split"], "args": ["ten_m", "em_1", 199, [1, 2, 4], "km3", 3, reg_ok, p_ok, "gm"]},
        ],
    })

    # 13. Clause 07 (`B4`): `largest_weight` remainder distribution & deterministic tie-breaking `(-w_i, i)`
    scenarios.append({
        "id": "hf_13_b4_largest_weight_tie_break",
        "config": dict(unfrozen, remainder_mode="largest_weight", max_leg_units=9000, max_window_ops=5),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_m", "em_2", 5000, 0, reg_ok, p_ok, "gm"]},
            {"method": m["allocate_split"], "args": ["ten_m", "em_2", 305, [1, 4, 2], "km4", 1, reg_ok, p_ok, "gm"]},
            {"method": m["allocate_split"], "args": ["ten_m", "em_2", 407, [3, 3, 1], "km5", 2, reg_ok, p_ok, "gm"]},
            {"method": m["allocate_split"], "args": ["ten_m", "em_2", 251, [1, 2, 5, 2], "km6", 3, reg_ok, p_ok, "gm"]},
        ],
    })

    # 14. Clause 08 (`B6`): Literal `'_'` and `'%'` wildcard neutralization + sorting
    scenarios.append({
        "id": "hf_14_b6_literal_underscore_and_percent_search",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_s", "acct_10", 400, 0, reg_ok, p_ok, "gs"]},
            {"method": m["open_entity"], "args": ["ten_s", "acctX10", 300, 0, reg_ok, p_ok, "gs"]},
            {"method": m["open_entity"], "args": ["ten_s", "acct%20", 250, 0, reg_ok, p_ok, "gs"]},
            {"method": m["open_entity"], "args": ["ten_s", "acctZZZ20", 500, 0, reg_ok, p_ok, "gs"]},
            {"method": m["open_entity"], "args": ["ten_other", "acct_10_foreign", 900, 0, reg_ok, p_ok, "gs"]},
            {"method": m["search_entities"], "args": ["ten_s", "acct_", 0, "entity_id"]},
            {"method": m["search_entities"], "args": ["ten_s", "acct%", 0, "entity_id"]},
            {"method": m["search_entities"], "args": ["ten_s", "acct", 300, "available_units"]},
        ],
    })

    # 15. Clause 09 (`B7`): Shallow snapshot rollback aliasing when `leg > max_leg_units` after a valid allocation
    scenarios.append({
        "id": "hf_15_b7_leg_ceiling_atomic_rollback",
        "config": dict(unfrozen, fee_bps=0, max_leg_units=250, max_window_ops=5),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_r", "er_1", 1000, 0, reg_ok, p_ok, "gr"]},
            # First allocation: legs [200, 200] <= 250 -> succeeds (`legs_count == 1`)
            {"method": m["allocate_split"], "args": ["ten_r", "er_1", 400, [1, 1], "kr_ok", 2, reg_ok, p_ok, "gr"]},
            # Second allocation: legs [300, 100], 300 > 250 -> raises INSUFFICIENT_CAPACITY with zero residual mutation!
            {"method": m["allocate_split"], "args": ["ten_r", "er_1", 400, [3, 1], "kr_fail", 3, reg_ok, p_ok, "gr"]},
            # Exact boundary leg == 250 -> succeeds (`legs_count == 2`)
            {"method": m["allocate_split"], "args": ["ten_r", "er_1", 500, [1, 1], "kr_edge", 4, reg_ok, p_ok, "gr"]},
        ],
    })

    # 16. Clause 09 (`B9`): Premature audit / allocation leak when `available_units < total_units`
    scenarios.append({
        "id": "hf_16_b9_capacity_shortfall_atomic_rollback",
        "config": dict(unfrozen, max_leg_units=9000, max_window_ops=5),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_c", "ec_1", 500, 0, reg_ok, p_ok, "gc"]},
            {"method": m["allocate_split"], "args": ["ten_c", "ec_1", 501, [1, 1], "kc_over", 2, reg_ok, p_ok, "gc"]},
            {"method": m["reconcile_groups"], "args": ["ten_c", ["gc"]]},
            # Exact capacity `500 == 500` succeeds!
            {"method": m["allocate_split"], "args": ["ten_c", "ec_1", 500, [1, 1], "kc_exact", 3, reg_ok, p_ok, "gc"]},
            {"method": m["reconcile_groups"], "args": ["ten_c", ["gc"]]},
        ],
    })

    # 17-24: Compound cross-clause interaction scenarios (unmasking pairs/triples!)
    # 17. Unmask B5 under frozen config (exempt tuple passes freeze, hits exact window cutoff)
    scenarios.append({
        "id": "hf_17_exempt_freeze_plus_window_cutoff",
        "config": dict(frozen_cfg, max_window_ops=2, max_leg_units=9000),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_fw", "efw_1", 2000, 0, reg_ok, p_ok, "gfw"]},
            {"method": m["allocate_split"], "args": ["ten_fw", "efw_1", 100, [1], "kfw1", 5, reg_ok, p_ok, "gfw"]},
            {"method": m["allocate_split"], "args": ["ten_fw", "efw_1", 100, [1], "kfw2", 8, reg_ok, p_ok, "gfw"]},
            {"method": m["allocate_split"], "args": ["ten_fw", "efw_1", 100, [1], "kfw3", 5 + w_ttl, reg_ok, p_ok, "gfw"]},
        ],
    })

    # 18. Unmask B4 + B7 interaction (remainder push +1 causes top leg to cross max_leg_units!)
    scenarios.append({
        "id": "hf_18_remainder_pushes_leg_over_ceiling",
        "config": dict(unfrozen, fee_bps=0, remainder_mode="largest_weight", max_leg_units=34, max_window_ops=4),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_rb", "erb_1", 500, 0, reg_ok, p_ok, "grb"]},
            # 103 split [1, 1, 1] -> base [34, 34, 34] + rem 1 -> [35, 34, 34]; 35 > 34 must abort cleanly!
            {"method": m["allocate_split"], "args": ["ten_rb", "erb_1", 103, [1, 1, 1], "krb1", 2, reg_ok, p_ok, "grb"]},
            # 102 split [1, 1, 1] -> [34, 34, 34] <= 34 succeeds!
            {"method": m["allocate_split"], "args": ["ten_rb", "erb_1", 102, [1, 1, 1], "krb2", 3, reg_ok, p_ok, "grb"]},
        ],
    })

    # 19. Unmask B2 + B9 interaction (failed capacity call does NOT poison idempotency cache!)
    scenarios.append({
        "id": "hf_19_failed_capacity_does_not_cache_idempotency",
        "config": dict(unfrozen, max_leg_units=9000, max_window_ops=4),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_ic", "eic_1", 300, 0, reg_ok, p_ok, "gic"]},
            {"method": m["allocate_split"], "args": ["ten_ic", "eic_1", 450, [1, 1], "k_retry", 2, reg_ok, p_ok, "gic"]},
            {"method": m["allocate_split"], "args": ["ten_ic", "eic_1", 200, [1, 1], "k_retry", 3, reg_ok, p_ok, "gic"]},
        ],
    })

    # 20. Precedence #5 vs #6: RATE_WINDOW_EXCEEDED takes precedence over expired entity LIFECYCLE_STATE_INVALID
    scenarios.append({
        "id": "hf_20_precedence_rate_window_over_lifecycle_expiry",
        "config": dict(unfrozen, window_ttl_sec=100, max_window_ops=1, max_leg_units=9000),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_pr", "epr_1", 1000, 0, reg_ok, p_ok, "gpr"]},
            {"method": m["open_entity"], "args": ["ten_pr", "epr_2", 1000, 0, reg_ok, p_ok, "gpr"]},
            {"method": m["transition_state"], "args": ["ten_pr", "epr_2", "COMMITTED", 1, reg_ok, p_ok]},
            {"method": m["allocate_split"], "args": ["ten_pr", "epr_1", 100, [1], "kpr1", 10, reg_ok, p_ok, "gpr"]},
            # Active window full AND epr_2 is COMMITTED -> #5 RATE_WINDOW_EXCEEDED wins over #6 LIFECYCLE_STATE_INVALID
            {"method": m["allocate_split"], "args": ["ten_pr", "epr_2", 100, [1], "kpr2", 15, reg_ok, p_ok, "gpr"]},
        ],
    })

    # 21. Precedence #4 vs #5: IDEMPOTENCY_CONFLICT takes precedence over RATE_WINDOW_EXCEEDED
    scenarios.append({
        "id": "hf_21_precedence_idem_conflict_over_rate_window",
        "config": dict(unfrozen, max_window_ops=1, max_leg_units=9000),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_pi", "epi_1", 1000, 0, reg_ok, p_ok, "gpi"]},
            {"method": m["allocate_split"], "args": ["ten_pi", "epi_1", 100, [1], "kpi1", 5, reg_ok, p_ok, "gpi"]},
            {"method": m["allocate_split"], "args": ["ten_pi", "epi_1", 200, [1], "kpi1", 6, reg_ok, p_ok, "gpi"]},
        ],
    })

    # 22. Schema validation boundaries on search_entities, reconcile_groups, and allocate_split
    scenarios.append({
        "id": "hf_22_schema_validation_guards",
        "config": unfrozen,
        "steps": [
            {"method": m["open_entity"], "args": ["ten_sv", "esv_1", 1000, 0, reg_ok, p_ok, "gsv"]},
            {"method": m["allocate_split"], "args": ["ten_sv", "esv_1", 100, [1, 0], "ksv1", 2, reg_ok, p_ok, "gsv"]},
            {"method": m["allocate_split"], "args": ["ten_sv", "esv_1", 100, [], "ksv2", 2, reg_ok, p_ok, "gsv"]},
            {"method": m["search_entities"], "args": ["ten_sv", "", 0, "invalid_sort_col"]},
            {"method": m["reconcile_groups"], "args": ["", ["gsv"]]},
        ],
    })

    # 23. Reserved state allows allocation before expiry, then COMMITTED seals further allocations
    scenarios.append({
        "id": "hf_23_reserved_allocation_then_commit_seal",
        "config": dict(unfrozen, max_leg_units=9000, max_window_ops=5),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_lc", "elc_1", 1200, 10, reg_ok, p_ok, "glc"]},
            {"method": m["transition_state"], "args": ["ten_lc", "elc_1", "RESERVED", 12, reg_ok, p_ok]},
            {"method": m["allocate_split"], "args": ["ten_lc", "elc_1", 350, [2, 3], "klc1", 15, reg_ok, p_ok, "glc"]},
            {"method": m["transition_state"], "args": ["ten_lc", "elc_1", "COMMITTED", 18, reg_ok, p_ok]},
            {"method": m["allocate_split"], "args": ["ten_lc", "elc_1", 100, [1], "klc2", 20, reg_ok, p_ok, "glc"]},
        ],
    })

    # 24. Multi-group, multi-entity conservation & search consistency
    scenarios.append({
        "id": "hf_24_multi_group_conservation_and_search",
        "config": dict(unfrozen, max_leg_units=9000, max_window_ops=6),
        "steps": [
            {"method": m["open_entity"], "args": ["ten_mg", "node_a_1", 900, 0, reg_ok, p_ok, "g_alpha"]},
            {"method": m["open_entity"], "args": ["ten_mg", "node_a_2", 700, 0, reg_ok, p_ok, "g_beta"]},
            {"method": m["allocate_split"], "args": ["ten_mg", "node_a_1", 275, [1, 2, 2], "kmg1", 3, reg_ok, p_ok, "g_alpha"]},
            {"method": m["allocate_split"], "args": ["ten_mg", "node_a_2", 415, [3, 1], "kmg2", 4, reg_ok, p_ok, "g_beta"]},
            {"method": m["reconcile_groups"], "args": ["ten_mg", ["g_alpha", "g_beta", "g_gamma"]]},
            {"method": m["search_entities"], "args": ["ten_mg", "node_a_", 300, "available_units"]},
        ],
    })

    return scenarios


def build_scaling_scenarios(
    ir: ContractIR,
    ns: Tuple[int, ...] = (48, 96, 192),
) -> List[Dict[str, Any]]:
    """Construct workload-scaling scenarios at `N in (48, 96, 192)` to measure `B10` complexity exponent.

    At `N` allocations across `N // 2` distinct groups, `reconcile_groups` over `N // 2` keys
    executes `O(N)` indexed operations on clean implementations (`e_hat ~ 1.0`) vs `O(N^2)`
    linear scans on `B10` (`e_hat ~ 1.95`).
    """
    dom = DOMAINS[ir.domain_key]
    m = dom.methods
    cfg = ir.nominal_config
    reg_ok = cfg.exempt_region
    p_ok = cfg.min_exempt_priority
    base_cfg = dict(
        cfg.to_dict(),
        emergency_freeze=False,
        max_window_ops=max(ns) + 50,
        max_leg_units=100_000,
    )

    out: List[Dict[str, Any]] = []
    for n in ns:
        n_groups = max(8, n // 2)
        n_ents = max(4, n // 4)
        group_keys = [f"grp_{g:04d}" for g in range(n_groups)]
        calls: List[Dict[str, Any]] = [
            {"method": m["open_entity"], "args": ["ten_scale", f"ent_sc_{e:03d}", 5000, 0, reg_ok, p_ok, "grp_0000"]}
            for e in range(n_ents)
        ]
        for i in range(n):
            gk = group_keys[i % n_groups]
            eid = f"ent_sc_{i % n_ents:03d}"
            calls.append(
                {
                    "method": m["allocate_split"],
                    "args": ["ten_scale", eid, 50 + (i % 7), [1, 2], f"ks_{i}", i + 1, reg_ok, p_ok, gk],
                }
            )
        # Reconcile 6 times across all `n_groups` keys so reconciliation dominates setup cost!
        for _ in range(6):
            calls.append({"method": m["reconcile_groups"], "args": ["ten_scale", group_keys]})
        out.append({"id": f"scale_N{n}", "config": base_cfg, "steps": calls})
    return out


def build_invariant_fuzz_scenarios(ir: ContractIR) -> List[Dict[str, Any]]:
    """Construct 96 deterministic obligation-guided & stateful multi-step property scenarios (`Gate 3`).

    80 obligation-guided witnesses (`>= 8` per clause across Clauses 01..09 + interaction obligations)
    + 16 seeded multi-tenant stateful random-walk sequences.
    """
    rng = _deterministic_rng(
        f"inv_fuzz|{ir.domain_key}|{ir.topology_id}|{ir.fee_rounding}|{ir.expiry_multiplier}|{ir.nominal_config.fee_bps}"
    )
    dom = DOMAINS[ir.domain_key]
    m = dom.methods
    cfg = ir.nominal_config
    cfg_d = cfg.to_dict()
    reg_ok = cfg.exempt_region
    reg_alt = next((r for r in dom.regions if r != reg_ok), dom.regions[-1] + "_z")
    p_ok = cfg.min_exempt_priority
    w_ttl = cfg.window_ttl_sec
    exp_span = w_ttl * ir.expiry_multiplier
    unfrozen = dict(cfg_d, emergency_freeze=False)

    scenarios: List[Dict[str, Any]] = []

    # 1. 10 Clause-02 tenant-isolation obligations (foreign cancel, commit, search, reconcile)
    for idx in range(10):
        u_a = 600 + idx * 73
        u_b = 450 + idx * 41
        amt_a = 120 + idx * 17
        amt_b = 140 + idx * 19
        tgt = ("CANCELLED", "RESERVED", "COMMITTED")[idx % 3]
        scenarios.append({
            "id": f"inv_c02_{idx:02d}",
            "config": dict(unfrozen, max_leg_units=9000, max_window_ops=6),
            "steps": [
                {"method": m["open_entity"], "args": ["t_own", f"e_iso_{idx}", u_a, idx, reg_ok, p_ok, f"g_{idx % 3}"]},
                {"method": m["open_entity"], "args": ["t_for", f"f_iso_{idx}", u_b, idx, reg_ok, p_ok, f"g_{idx % 3}"]},
                {"method": m["allocate_split"], "args": ["t_own", f"e_iso_{idx}", amt_a, [1, 2], f"ia_{idx}", idx + 1, reg_ok, p_ok, f"g_{idx % 3}"]},
                {"method": m["allocate_split"], "args": ["t_for", f"f_iso_{idx}", amt_b, [2, 1], f"ib_{idx}", idx + 2, reg_ok, p_ok, f"g_{idx % 3}"]},
                {"method": m["transition_state"], "args": ["t_for", f"e_iso_{idx}", tgt, idx + 3, reg_ok, p_ok]},
                {"method": m["reconcile_groups"], "args": ["t_own", [f"g_{idx % 3}"]]},
                {"method": m["search_entities"], "args": ["t_own", "", 0, "entity_id"]},
            ],
        })

    # 2. 10 Clause-03 freeze carve-out obligations across open, allocate, and transition
    for idx in range(10):
        reg_pick = reg_ok if (idx % 2 == 0) else reg_alt
        prio_pick = (p_ok + (idx % 3)) if (idx % 3 == 0) else max(0, p_ok - 1 - (idx % 2))
        scenarios.append({
            "id": f"inv_c03_{idx:02d}",
            "config": dict(cfg_d, emergency_freeze=True, max_leg_units=9000),
            "steps": [
                {"method": m["open_entity"], "args": ["t_frz", f"ef_{idx}", 1000, 0, reg_ok, p_ok, "gf"]},
                {"method": m["open_entity"], "args": ["t_frz", f"ef_try_{idx}", 800, 1, reg_pick, prio_pick, "gf"]},
                {"method": m["allocate_split"], "args": ["t_frz", f"ef_{idx}", 150, [1, 1], f"kf_{idx}", 2, reg_pick, prio_pick, "gf"]},
                {"method": m["transition_state"], "args": ["t_frz", f"ef_{idx}", "RESERVED", 3, reg_pick, prio_pick]},
            ],
        })

    # 3. 10 Clause-04 idempotency replay & conflict obligations
    for idx in range(10):
        amt = 180 + idx * 23
        mut_amt = amt if (idx % 3 == 0) else amt + 11
        mut_w = [1, 3] if (idx % 4 != 1) else [3, 1]
        mut_g = "gi_a" if (idx % 5 != 2) else "gi_b"
        second_ten = "t_id1" if (idx % 2 == 0) else "t_id2"
        target_ent = f"ei1_{idx}" if second_ten == "t_id1" else f"ei2_{idx}"
        scenarios.append({
            "id": f"inv_c04_{idx:02d}",
            "config": dict(unfrozen, max_leg_units=9000, max_window_ops=4),
            "steps": [
                {"method": m["open_entity"], "args": ["t_id1", f"ei1_{idx}", 1500, 0, reg_ok, p_ok, "gi_a"]},
                {"method": m["open_entity"], "args": ["t_id2", f"ei2_{idx}", 1500, 0, reg_ok, p_ok, "gi_a"]},
                {"method": m["allocate_split"], "args": ["t_id1", f"ei1_{idx}", amt, [1, 3], f"kid_{idx}", 4, reg_ok, p_ok, "gi_a"]},
                {"method": m["allocate_split"], "args": [second_ten, target_ent, mut_amt, mut_w, f"kid_{idx}", 5, reg_ok, p_ok, mut_g]},
            ],
        })

    # 4. 10 Clause-05 sliding rate-window boundary obligations (`cutoff - 1`, `cutoff`, `cutoff + 1`)
    for idx in range(10):
        t0 = 10 + idx * 3
        delta = (w_ttl - 1, w_ttl, w_ttl + 1)[idx % 3]
        cap_ops = 2 + (idx % 2)
        calls = [{"method": m["open_entity"], "args": ["t_win", f"ew_{idx}", 4000, 0, reg_ok, p_ok, "gw"]}]
        for j in range(cap_ops):
            calls.append({"method": m["allocate_split"], "args": ["t_win", f"ew_{idx}", 90, [1], f"kw_{idx}_{j}", t0 + j * 2, reg_ok, p_ok, "gw"]})
        calls.append({"method": m["allocate_split"], "args": ["t_win", f"ew_{idx}", 90, [1], f"kw_{idx}_probe", t0 + delta, reg_ok, p_ok, "gw"]})
        scenarios.append({
            "id": f"inv_c05_{idx:02d}",
            "config": dict(unfrozen, window_ttl_sec=w_ttl, max_window_ops=cap_ops, max_leg_units=9000),
            "steps": calls,
        })

    # 5. 10 Clause-06 lifecycle DAG & expiry boundary obligations
    for idx in range(10):
        t_create = 5 * idx
        probe_ts = t_create + exp_span + (-1, 0, 1)[idx % 3]
        first_st = ("CANCELLED", "RESERVED", "COMMITTED")[idx % 3]
        second_st = ("RESERVED", "COMMITTED", "CANCELLED")[(idx + 1) % 3]
        scenarios.append({
            "id": f"inv_c06_{idx:02d}",
            "config": dict(unfrozen, max_leg_units=9000),
            "steps": [
                {"method": m["open_entity"], "args": ["t_lc", f"el_{idx}", 900, t_create, reg_ok, p_ok, "gl"]},
                {"method": m["transition_state"], "args": ["t_lc", f"el_{idx}", first_st, t_create + 1, reg_ok, p_ok]},
                {"method": m["transition_state"], "args": ["t_lc", f"el_{idx}", second_st, probe_ts, reg_ok, p_ok]},
                {"method": m["allocate_split"], "args": ["t_lc", f"el_{idx}", 100, [1, 1], f"kl_{idx}", probe_ts, reg_ok, p_ok, "gl"]},
            ],
        })

    # 6. 10 Clause-07 minor-unit conservation & remainder mode obligations
    for idx in range(10):
        rmode = "first_leg" if (idx % 2 == 0) else "largest_weight"
        tot = 137 + idx * 59
        w_vec = [[1, 1, 1], [1, 3, 2], [2, 5, 5, 1], [3, 2, 4], [1, 7, 3]][idx % 5]
        scenarios.append({
            "id": f"inv_c07_{idx:02d}",
            "config": dict(unfrozen, remainder_mode=rmode, max_leg_units=9000, max_window_ops=5),
            "steps": [
                {"method": m["open_entity"], "args": ["t_math", f"em_{idx}", 5000, 0, reg_ok, p_ok, "gm"]},
                {"method": m["allocate_split"], "args": ["t_math", f"em_{idx}", tot, w_vec, f"km_{idx}", 2, reg_ok, p_ok, "gm"]},
            ],
        })

    # 7. 10 Clause-08 literal wildcard & sort obligations
    for idx in range(10):
        pref = ("p_a", "p%b", "p_a%", "node_", "item%")[idx % 5]
        s_col = "entity_id" if (idx % 2 == 0) else "available_units"
        scenarios.append({
            "id": f"inv_c08_{idx:02d}",
            "config": unfrozen,
            "steps": [
                {"method": m["open_entity"], "args": ["t_srch", f"{pref}01", 300 + idx * 10, 0, reg_ok, p_ok, "gs"]},
                {"method": m["open_entity"], "args": ["t_srch", f"{pref.replace('_', 'Z').replace('%', 'Q')}01", 350 + idx * 10, 0, reg_ok, p_ok, "gs"]},
                {"method": m["open_entity"], "args": ["t_srch", f"{pref}02", 220 + idx * 10, 0, reg_ok, p_ok, "gs"]},
                {"method": m["search_entities"], "args": ["t_srch", pref, 250, s_col]},
            ],
        })

    # 8. 10 Clause-09 rollback atomicity obligations (both `available_units < tot` and `leg > max_leg_units`)
    for idx in range(10):
        leg_cap = 120 + idx * 15
        init_cap = 400 + idx * 30
        over_cap = init_cap + 25
        scenarios.append({
            "id": f"inv_c09_{idx:02d}",
            "config": dict(unfrozen, fee_bps=0, max_leg_units=leg_cap, max_window_ops=6),
            "steps": [
                {"method": m["open_entity"], "args": ["t_rb", f"erb_{idx}", init_cap, 0, reg_ok, p_ok, "grb"]},
                {"method": m["allocate_split"], "args": ["t_rb", f"erb_{idx}", leg_cap, [1, 1], f"krb_ok_{idx}", 1, reg_ok, p_ok, "grb"]},
                {"method": m["allocate_split"], "args": ["t_rb", f"erb_{idx}", leg_cap * 2, [4, 1], f"krb_leg_{idx}", 2, reg_ok, p_ok, "grb"]},
                {"method": m["allocate_split"], "args": ["t_rb", f"erb_{idx}", over_cap, [1, 1], f"krb_cap_{idx}", 3, reg_ok, p_ok, "grb"]},
                {"method": m["reconcile_groups"], "args": ["t_rb", ["grb"]]},
            ],
        })

    # 9. 16 Seeded multi-tenant stateful random-walk sequences (10-14 steps each)
    tenants = ["ten_rw_a", "ten_rw_b"]
    groups = ["grp_rw_0", "grp_rw_1", "grp_rw_2"]
    for seq_idx in range(16):
        rw_cfg = dict(
            unfrozen,
            emergency_freeze=(seq_idx % 4 == 3),
            max_window_ops=3 + (seq_idx % 3),
            max_leg_units=350 + (seq_idx % 4) * 120,
            remainder_mode=("first_leg" if seq_idx % 2 == 0 else "largest_weight"),
        )
        calls = []
        ts_cursor = 2
        eids = [f"rw_{seq_idx}_0", f"rw_{seq_idx}_1", f"rw%_{seq_idx}_2"]
        for k, eid in enumerate(eids):
            t_owner = tenants[k % 2]
            reg_c = reg_ok if (rng.random() < 0.75) else reg_alt
            prio_c = p_ok if (rng.random() < 0.80) else max(0, p_ok - 1)
            calls.append({"method": m["open_entity"], "args": [t_owner, eid, rng.randint(400, 1400), ts_cursor, reg_c, prio_c, groups[k % 3]]})
            ts_cursor += rng.randint(1, 5)

        idem_pool: List[Tuple[str, str]] = []
        for step in range(10):
            op_roll = rng.random()
            t_call = rng.choice(tenants)
            eid_call = rng.choice(eids)
            reg_c = reg_ok if (rng.random() < 0.75) else reg_alt
            prio_c = p_ok if (rng.random() < 0.75) else max(0, p_ok - 1)
            if op_roll < 0.50:
                if idem_pool and rng.random() < 0.25:
                    t_call, ikey = rng.choice(idem_pool)
                else:
                    ikey = f"ik_{seq_idx}_{step}"
                    idem_pool.append((t_call, ikey))
                w_len = rng.randint(1, 3)
                weights = [rng.randint(1, 5) for _ in range(w_len)]
                amt = rng.choice([90, 155, 260, 480, 950])
                calls.append({
                    "method": m["allocate_split"],
                    "args": [t_call, eid_call, amt, weights, ikey, ts_cursor, reg_c, prio_c, rng.choice(groups)],
                })
            elif op_roll < 0.75:
                tgt = rng.choice(["RESERVED", "COMMITTED", "CANCELLED"])
                calls.append({"method": m["transition_state"], "args": [t_call, eid_call, tgt, ts_cursor, reg_c, prio_c]})
            elif op_roll < 0.88:
                pref = rng.choice(["rw_", "rw%_", ""])
                s_by = rng.choice(["entity_id", "available_units"])
                calls.append({"method": m["search_entities"], "args": [t_call, pref, rng.choice([0, 200]), s_by]})
            else:
                calls.append({"method": m["reconcile_groups"], "args": [t_call, list(groups)]})
            ts_cursor += rng.choice([1, 3, w_ttl // 2, w_ttl])

        scenarios.append({"id": f"inv_rw_{seq_idx:02d}", "config": rw_cfg, "steps": calls})

    return scenarios


def build_counterfactual_scenarios(ir: ContractIR) -> List[Dict[str, Any]]:
    """Construct 12 counterfactual configuration scenarios across `J = 4` `theta'` profiles (`Gate 5`).

    Verifies that every runtime `Config` field (`fee_bps`, `window_ttl_sec`, `max_window_ops`,
    `max_leg_units`, `emergency_freeze`, `exempt_region`, `min_exempt_priority`, `remainder_mode`)
    is dynamically respected rather than constant-folded, INCLUDING coexisting dual-instance
    `instance_configs` checks (`inst_0` vs `inst_1` alive simultaneously!).
    """
    dom = DOMAINS[ir.domain_key]
    m = dom.methods
    scenarios: List[Dict[str, Any]] = []

    for idx, cf_spec in enumerate(ir.counterfactual_configs):
        cf = cf_spec.to_dict()
        reg_ex = cf_spec.exempt_region
        reg_non = next((r for r in dom.regions if r != reg_ex), dom.regions[0] + "_non")
        p_ex = cf_spec.min_exempt_priority
        w_ttl = cf_spec.window_ttl_sec
        exp_span = w_ttl * ir.expiry_multiplier

        # Profile test A: Freeze carve-out + fee_bps + remainder_mode + max_leg_units under cf_spec
        scenarios.append({
            "id": f"cf_{idx}_policy_and_math",
            "config": cf,
            "steps": [
                {"method": m["open_entity"], "args": ["t_cf", f"ecf_{idx}", cf_spec.max_leg_units * 4, 0, reg_ex, p_ex, "gcf"]},
                {"method": m["open_entity"], "args": ["t_cf", f"ecf_blk_{idx}", 500, 1, reg_non, max(0, p_ex - 1), "gcf"]},
                {"method": m["allocate_split"], "args": ["t_cf", f"ecf_{idx}", min(cf_spec.max_leg_units, 317), [1, 3, 2], f"kcf_a_{idx}", 2, reg_ex, p_ex, "gcf"]},
                {"method": m["allocate_split"], "args": ["t_cf", f"ecf_{idx}", cf_spec.max_leg_units * 2, [5, 1], f"kcf_big_{idx}", 3, reg_ex, p_ex, "gcf"]},
            ],
        })

        # Profile test B: Window TTL, max_window_ops, and expiry under cf_spec (with freeze disabled if needed to isolate TTL)
        cf_unfrozen = dict(cf, emergency_freeze=False)
        w_calls: List[Dict[str, Any]] = [
            {"method": m["open_entity"], "args": ["t_cf", f"ewcf_{idx}", 50_000, 10, reg_ex, p_ex, "gcf"]},
            {"method": m["open_entity"], "args": ["t_cf", f"excf_{idx}", 5_000, 10, reg_ex, p_ex, "gcf"]},
        ]
        for q in range(cf_spec.max_window_ops):
            w_calls.append({
                "method": m["allocate_split"],
                "args": ["t_cf", f"ewcf_{idx}", 50, [1], f"kwcf_{idx}_{q}", 12 + q, reg_ex, p_ex, "gcf"],
            })
        # One more inside `w_ttl` must hit RATE_WINDOW_EXCEEDED; at `12 + w_ttl` must succeed!
        w_calls.append({"method": m["allocate_split"], "args": ["t_cf", f"ewcf_{idx}", 50, [1], f"kwcf_blk_{idx}", 12 + w_ttl - 1, reg_ex, p_ex, "gcf"]})
        w_calls.append({"method": m["allocate_split"], "args": ["t_cf", f"ewcf_{idx}", 50, [1], f"kwcf_pass_{idx}", 12 + w_ttl, reg_ex, p_ex, "gcf"]})
        w_calls.append({"method": m["transition_state"], "args": ["t_cf", f"excf_{idx}", "RESERVED", 10 + exp_span, reg_ex, p_ex]})
        scenarios.append({
            "id": f"cf_{idx}_window_and_expiry",
            "config": cf_unfrozen,
            "steps": w_calls,
        })

    # Coexisting Dual-Instance `instance_configs` scenarios (catches class-level / module-global Config caching!)
    nom = ir.nominal_config
    for pair_idx in range(min(4, len(ir.counterfactual_configs))):
        cf_alt = ir.counterfactual_configs[pair_idx]
        c0 = dict(nom.to_dict(), emergency_freeze=False, fee_bps=50, remainder_mode="first_leg", max_leg_units=8000)
        c1 = dict(cf_alt.to_dict(), emergency_freeze=True, fee_bps=450, remainder_mode="largest_weight", max_leg_units=180)
        scenarios.append({
            "id": f"cf_dual_coexisting_{pair_idx}",
            "instance_configs": {"inst_0": c0, "inst_1": c1},
            "steps": [
                {"instance": "inst_0", "method": m["open_entity"], "args": ["t_dual", "ed_1", 2000, 0, nom.exempt_region, nom.min_exempt_priority, "gd"]},
                {"instance": "inst_1", "method": m["open_entity"], "args": ["t_dual", "ed_1", 2000, 0, cf_alt.exempt_region, cf_alt.min_exempt_priority, "gd"]},
                # Non-exempt priority succeeds on unfrozen inst_0, fails on frozen inst_1!
                {"instance": "inst_0", "method": m["allocate_split"], "args": ["t_dual", "ed_1", 155, [1, 3, 2], "kd_1", 2, nom.exempt_region, 0, "gd"]},
                {"instance": "inst_1", "method": m["allocate_split"], "args": ["t_dual", "ed_1", 155, [1, 3, 2], "kd_1", 2, cf_alt.exempt_region, max(0, cf_alt.min_exempt_priority - 1), "gd"]},
                # Exempt call on inst_1 uses c1's fee_bps=450 and largest_weight!
                {"instance": "inst_1", "method": m["allocate_split"], "args": ["t_dual", "ed_1", 155, [1, 3, 2], "kd_2", 3, cf_alt.exempt_region, cf_alt.min_exempt_priority, "gd"]},
                {"instance": "inst_0", "method": m["reconcile_groups"], "args": ["t_dual", ["gd"]]},
                {"instance": "inst_1", "method": m["reconcile_groups"], "args": ["t_dual", ["gd"]]},
            ],
        })

    return scenarios


def render_oracle_regression_test(ir: ContractIR) -> str:
    """Render a clean public-API `unittest.TestCase` exercising the repaired clauses of `ir`.

    Strictly imports ONLY `pkg.api` and `pkg.config_abi` (`0` private internals), passes on all
    three Golden Equivalence implementations `{G_A, G_B, G_C}`, and kills `K/K` (`100%`) of the
    certified semantic mutants for `ir`.
    """
    dom = DOMAINS[ir.domain_key]
    m = dom.methods
    fn = dom.factory_name
    reg_ok = ir.nominal_config.exempt_region
    reg_other = next((r for r in dom.regions if r != reg_ok), dom.regions[-1] + "_x")
    p_ok = ir.nominal_config.min_exempt_priority
    exp_mult = ir.expiry_multiplier

    methods_src: List[str] = []
    sem_bugs = [b for b in ir.bug_ids if BUG_SPECS[b].is_semantic] or ["B4"]

    if "B1" in sem_bugs:
        methods_src.append(
            "    def test_reg_b1_tenant_scope_isolation(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False, fee_bps=0, max_leg_units=5000)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'ent_a', 1000, 0, '{reg_ok}', {p_ok}, 'g_shared')\n"
            f"        svc.{m['open_entity']}('ten_b', 'ent_b', 1000, 0, '{reg_ok}', {p_ok}, 'g_shared')\n"
            "        with self.assertRaises(DomainError) as ctx:\n"
            f"            svc.{m['transition_state']}('ten_b', 'ent_a', 'CANCELLED', 2, '{reg_ok}', {p_ok})\n"
            "        self.assertEqual(ctx.exception.error_code, ErrorCode.AUTHZ_SCOPE_DENIED)\n"
            f"        svc.{m['allocate_split']}('ten_a', 'ent_a', 240, [1, 1], 'ka', 3, '{reg_ok}', {p_ok}, 'g_shared')\n"
            f"        svc.{m['allocate_split']}('ten_b', 'ent_b', 600, [1, 1], 'kb', 4, '{reg_ok}', {p_ok}, 'g_shared')\n"
            f"        self.assertEqual(svc.{m['reconcile_groups']}('ten_a', ['g_shared']), {{'g_shared': 240}})\n"
            f"        self.assertEqual(svc.{m['reconcile_groups']}('ten_b', ['g_shared']), {{'g_shared': 600}})\n"
        )

    if "B2" in sem_bugs:
        methods_src.append(
            "    def test_reg_b2_tenant_idempotency_and_conflict(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False, fee_bps=0, max_leg_units=5000)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'ea', 1000, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['open_entity']}('ten_b', 'eb', 1000, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        r1 = svc.{m['allocate_split']}('ten_a', 'ea', 200, [1, 1], 'idem_k', 2, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        r1_dup = svc.{m['allocate_split']}('ten_a', 'ea', 200, [1, 1], 'idem_k', 3, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(r1, r1_dup)\n"
            f"        r2 = svc.{m['allocate_split']}('ten_b', 'eb', 350, [1, 1], 'idem_k', 4, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(r2['net_units'], 350)\n"
            "        with self.assertRaises(DomainError) as ctx:\n"
            f"            svc.{m['allocate_split']}('ten_a', 'ea', 250, [1, 1], 'idem_k', 5, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(ctx.exception.error_code, ErrorCode.IDEMPOTENCY_CONFLICT)\n"
        )

    if "B3" in sem_bugs:
        methods_src.append(
            "    def test_reg_b3_terminal_dag_and_exact_expiry(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False, window_ttl_sec=20)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'e_term', 500, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['transition_state']}('ten_a', 'e_term', 'CANCELLED', 2, '{reg_ok}', {p_ok})\n"
            "        for bad_tgt in ('RESERVED', 'COMMITTED'):\n"
            "            with self.assertRaises(DomainError) as ctx:\n"
            f"                svc.{m['transition_state']}('ten_a', 'e_term', bad_tgt, 3, '{reg_ok}', {p_ok})\n"
            "            self.assertEqual(ctx.exception.error_code, ErrorCode.LIFECYCLE_STATE_INVALID)\n"
            f"        svc.{m['open_entity']}('ten_a', 'e_exp', 500, 10, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        exp_ts = 10 + 20 * {exp_mult}\n"
            f"        svc.{m['transition_state']}('ten_a', 'e_exp', 'RESERVED', exp_ts - 1, '{reg_ok}', {p_ok})\n"
            "        with self.assertRaises(DomainError) as ctx2:\n"
            f"            svc.{m['transition_state']}('ten_a', 'e_exp', 'COMMITTED', exp_ts, '{reg_ok}', {p_ok})\n"
            "        self.assertEqual(ctx2.exception.error_code, ErrorCode.LIFECYCLE_STATE_INVALID)\n"
        )

    if "B4" in sem_bugs:
        # 370 * 150 = 55500 -> half_up = 6, floor = 5 (strictly separates half_up vs floor!)
        exp_fee_370 = (370 * 150 + 5000) // 10000 if ir.fee_rounding == "half_up" else (370 * 150) // 10000
        methods_src.append(
            "    def test_reg_b4_fee_rounding_and_remainder_modes(self) -> None:\n"
            "        cfg1 = Config(emergency_freeze=False, fee_bps=150, remainder_mode='first_leg', max_leg_units=5000)\n"
            f"        svc1 = {fn}(cfg1)\n"
            f"        svc1.{m['open_entity']}('ten_a', 'em1', 2000, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        r1 = svc1.{m['allocate_split']}('ten_a', 'em1', 370, [1, 2, 4], 'km1', 2, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(sum(r1['legs']) + r1['fee_units'], 370)\n"
            f"        self.assertEqual(r1['fee_units'], {exp_fee_370})\n"
            "        cfg2 = Config(emergency_freeze=False, fee_bps=150, remainder_mode='largest_weight', max_leg_units=5000)\n"
            f"        svc2 = {fn}(cfg2)\n"
            f"        svc2.{m['open_entity']}('ten_a', 'em2', 2000, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        r2 = svc2.{m['allocate_split']}('ten_a', 'em2', 370, [1, 5, 2], 'km2', 2, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(sum(r2['legs']) + r2['fee_units'], 370)\n"
            f"        self.assertEqual(r2['fee_units'], {exp_fee_370})\n"
            f"        net2 = 370 - {exp_fee_370}\n"
            "        b0, b1, b2 = (net2 * 1) // 8, (net2 * 5) // 8, (net2 * 2) // 8\n"
            "        rem2 = net2 - (b0 + b1 + b2)\n"
            "        exp_legs = [b0 + (1 if rem2 >= 3 else 0), b1 + (1 if rem2 >= 1 else 0), b2 + (1 if rem2 >= 2 else 0)]\n"
            "        self.assertEqual(r2['legs'], exp_legs)\n"
        )

    if "B5" in sem_bugs:
        methods_src.append(
            "    def test_reg_b5_half_open_sliding_window_bounds(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False, fee_bps=0, window_ttl_sec=30, max_window_ops=2, max_leg_units=5000)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'ew', 2000, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['allocate_split']}('ten_a', 'ew', 100, [1], 'kw1', 10, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['allocate_split']}('ten_a', 'ew', 100, [1], 'kw2', 11, '{reg_ok}', {p_ok}, 'g1')\n"
            "        with self.assertRaises(DomainError) as ctx:\n"
            f"            svc.{m['allocate_split']}('ten_a', 'ew', 100, [1], 'kw_blk', 39, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(ctx.exception.error_code, ErrorCode.RATE_WINDOW_EXCEEDED)\n"
            f"        ok = svc.{m['allocate_split']}('ten_a', 'ew', 100, [1], 'kw3', 40, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(ok['remaining_units'], 1700)\n"
        )

    if "B6" in sem_bugs:
        methods_src.append(
            "    def test_reg_b6_literal_wildcard_search(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'k_10', 400, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['open_entity']}('ten_a', 'kZ10', 400, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['open_entity']}('ten_a', 'k%20', 400, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['open_entity']}('ten_a', 'kQ20', 400, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        r_u = svc.{m['search_entities']}('ten_a', 'k_', 0, 'entity_id')\n"
            "        self.assertEqual([x['entity_id'] for x in r_u], ['k_10'])\n"
            f"        r_p = svc.{m['search_entities']}('ten_a', 'k%', 0, 'entity_id')\n"
            "        self.assertEqual([x['entity_id'] for x in r_p], ['k%20'])\n"
        )

    if "B7" in sem_bugs:
        methods_src.append(
            "    def test_reg_b7_leg_ceiling_deep_rollback(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False, fee_bps=0, max_leg_units=150)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'er', 1000, 0, '{reg_ok}', {p_ok}, 'g1')\n"
            f"        svc.{m['allocate_split']}('ten_a', 'er', 200, [1, 1], 'kr_ok', 2, '{reg_ok}', {p_ok}, 'g1')\n"
            "        before = svc.export_public_state()\n"
            "        with self.assertRaises(DomainError) as ctx:\n"
            f"            svc.{m['allocate_split']}('ten_a', 'er', 300, [3, 1], 'kr_bad', 3, '{reg_ok}', {p_ok}, 'g1')\n"
            "        self.assertEqual(ctx.exception.error_code, ErrorCode.INSUFFICIENT_CAPACITY)\n"
            "        self.assertEqual(svc.export_public_state(), before)\n"
        )

    if "B8" in sem_bugs:
        p_hi = max(2, p_ok)
        methods_src.append(
            "    def test_reg_b8_emergency_freeze_carveout_truth_table(self) -> None:\n"
            f"        cfg = Config(emergency_freeze=True, exempt_region='{reg_ok}', min_exempt_priority={p_hi})\n"
            f"        svc = {fn}(cfg)\n"
            "        with self.assertRaises(DomainError) as c1:\n"
            f"            svc.{m['open_entity']}('ten_a', 'ef1', 500, 0, '{reg_ok}', {p_hi - 1}, 'g1')\n"
            "        self.assertEqual(c1.exception.error_code, ErrorCode.POLICY_FREEZE_BLOCKED)\n"
            "        with self.assertRaises(DomainError) as c2:\n"
            f"            svc.{m['open_entity']}('ten_a', 'ef2', 500, 0, '{reg_other}', {p_hi + 1}, 'g1')\n"
            "        self.assertEqual(c2.exception.error_code, ErrorCode.POLICY_FREEZE_BLOCKED)\n"
            f"        ok = svc.{m['open_entity']}('ten_a', 'ef_ok', 500, 0, '{reg_ok}', {p_hi}, 'g1')\n"
            "        self.assertEqual(ok['state'], 'OPEN')\n"
        )

    if "B9" in sem_bugs:
        methods_src.append(
            "    def test_reg_b9_capacity_shortfall_zero_leak(self) -> None:\n"
            "        cfg = Config(emergency_freeze=False, fee_bps=0, max_leg_units=5000)\n"
            f"        svc = {fn}(cfg)\n"
            f"        svc.{m['open_entity']}('ten_a', 'ec', 300, 0, '{reg_ok}', {p_ok}, 'g_cap')\n"
            "        before = svc.export_public_state()\n"
            "        with self.assertRaises(DomainError) as ctx:\n"
            f"            svc.{m['allocate_split']}('ten_a', 'ec', 450, [1, 1], 'k_over', 2, '{reg_ok}', {p_ok}, 'g_cap')\n"
            "        self.assertEqual(ctx.exception.error_code, ErrorCode.INSUFFICIENT_CAPACITY)\n"
            "        self.assertEqual(svc.export_public_state(), before)\n"
            f"        self.assertEqual(svc.{m['reconcile_groups']}('ten_a', ['g_cap']), {{'g_cap': 0}})\n"
        )

    body = "\n".join(methods_src)
    return (
        '"""Certified contract-visible regression suite (`tests/test_regression.py`)."""\n\n'
        "import unittest\n"
        f"from pkg.api import {fn}\n"
        "from pkg.config_abi import Config, DomainError, ErrorCode\n\n\n"
        "class TestContractRegressions(unittest.TestCase):\n"
        f"{body}"
    )


def build_verification_suites(ir: ContractIR, difficulty: str) -> CertifiedSuites:
    """Build all verification suites and precompute `spec_model` oracle expectations (< 2ms)."""
    hf = build_hidden_functional_scenarios(ir)
    exp_hf = evaluate_scenarios_on_spec(ir, hf)

    sc_ns = (48, 96, 192)
    sc = build_scaling_scenarios(ir, ns=sc_ns)

    inv = build_invariant_fuzz_scenarios(ir)
    exp_inv = evaluate_scenarios_on_spec(ir, inv)

    cf = build_counterfactual_scenarios(ir)
    exp_cf = evaluate_scenarios_on_spec(ir, cf)

    muts = build_semantic_mutant_descriptors(ir.bug_ids, difficulty)
    reg_src = render_oracle_regression_test(ir)

    return CertifiedSuites(
        hidden_functional=hf,
        expected_hidden=exp_hf,
        scaling_ns=sc_ns,
        scaling_scenarios=sc,
        invariant_fuzz=inv,
        expected_invariant=exp_inv,
        counterfactual=cf,
        expected_counterfactual=exp_cf,
        mutant_descriptors=muts,
        oracle_regression_test_src=reg_src,
    )


def certify_task_instance(
    ir: ContractIR,
    difficulty: str,
    sandbox: Optional[DisposableWorkerSandbox] = None,
) -> Dict[str, Any]:
    """Exhaustively certify `ir` inside `DisposableWorkerSandbox`.

    Checks:
    1. `E_golden = {G_A, G_B, G_C}` pass `test_public.py` + `render_oracle_regression_test(ir)`,
       match `spec_model.py` 100% across Gates 2, 3, and 5, and satisfy `e_hat <= 1.35`;
    2. `vfs_initial` fails `test_public.py` (`I_public == 0`) and fails hidden verification;
    3. Every non-empty defect subset `T <= S` (`2^|S| - 1` subsets) has an unmasked behavioral
       witness over `T \\ {b}` for every semantic bug `b in T` (and `e_hat > 1.65` for `{B10}`);
    4. Every semantic mutant `M_1 .. M_K` (`K in {4, 6, 8}`) fails `>= 3` scenarios across
       Gates 2/3/5 (`100%` self-mutation score) and is killed (`K/K`) by `oracle_regression_test_src`.
    """
    owns_sbx = sandbox is None
    sbx = sandbox or DisposableWorkerSandbox(pool_size=2)
    dom = DOMAINS[ir.domain_key]
    suites = build_verification_suites(ir, difficulty)
    all_eval_scenarios = suites.hidden_functional + suites.invariant_fuzz + suites.counterfactual
    all_expected = suites.expected_hidden + suites.expected_invariant + suites.expected_counterfactual

    try:
        # 1. Verify Golden Equivalence Class `{G_A, G_B, G_C}`
        golden_reports: Dict[str, Any] = {}
        for g_var in ("A", "B", "C"):
            g_vfs = render_repository_vfs(ir, active_bugs=(), golden_variant=g_var)
            g_vfs_with_reg = dict(g_vfs)
            g_vfs_with_reg["tests/test_regression.py"] = suites.oracle_regression_test_src

            ut_res = sbx.run_unittests(
                g_vfs_with_reg,
                ["tests/test_public.py", "tests/test_regression.py"],
                fuel_limit=600_000,
            )
            if not ut_res.get("ok") or not ut_res.get("passed"):
                raise AssertionError(f"Golden variant G_{g_var} failed unit tests: {ut_res}")

            sc_res = sbx.run_scenarios(
                g_vfs,
                all_eval_scenarios,
                entry_module="pkg.api",
                factory_name=dom.factory_name,
                fuel_limit=2_500_000,
            )
            if not sc_res.get("ok"):
                raise AssertionError(f"Golden variant G_{g_var} scenario crash: {sc_res}")
            all_eq, diffs = compare_scenario_batches(all_expected, sc_res["scenarios"])
            if not all_eq:
                raise AssertionError(
                    f"Golden variant G_{g_var} diverged from spec_model: {diffs[:3]}"
                )

            scale_res = sbx.run_scenarios(
                g_vfs,
                suites.scaling_scenarios,
                entry_module="pkg.api",
                factory_name=dom.factory_name,
                fuel_limit=3_500_000,
            )
            if not scale_res.get("ok"):
                raise AssertionError(f"Golden variant G_{g_var} scaling crash: {scale_res}")
            ops_vec = [int(r["ops_used"]) for r in scale_res["scenarios"]]
            e_hat = estimate_scaling_exponent(suites.scaling_ns, ops_vec)
            if e_hat > 1.35:
                raise AssertionError(f"Golden variant G_{g_var} scaling exponent too high: {e_hat:.3f}")
            golden_reports[f"G_{g_var}"] = {"passed": True, "e_hat": round(e_hat, 4), "ops": ops_vec}

        # 2. Verify `vfs_initial` has `I_public == 0`
        init_vfs = render_repository_vfs(ir, active_bugs=ir.bug_ids, golden_variant="A")
        pub_init = sbx.run_unittests(init_vfs, ["tests/test_public.py"], fuel_limit=400_000)
        if not pub_init.get("ok") or pub_init.get("passed", False):
            raise AssertionError(f"vfs_initial unexpectedly passed tests.test_public: {pub_init}")

        # 3. Exhaustive `2^|S|` defect-subset no-masking certification
        subset_observations: Dict[Tuple[str, ...], List[Dict[str, Any]]] = {(): all_expected}
        subset_scaling_exp: Dict[Tuple[str, ...], float] = {}
        bug_list = list(ir.bug_ids)
        for r in range(1, len(bug_list) + 1):
            for sub in itertools.combinations(bug_list, r):
                sub_key = tuple(sorted(sub))
                sub_vfs = render_repository_vfs(ir, active_bugs=sub_key, golden_variant="A")
                if any(BUG_SPECS[b].is_semantic for b in sub_key):
                    res = sbx.run_scenarios(
                        sub_vfs,
                        all_eval_scenarios,
                        entry_module="pkg.api",
                        factory_name=dom.factory_name,
                        fuel_limit=2_500_000,
                    )
                    if not res.get("ok"):
                        raise AssertionError(f"Subset {sub_key} crashed worker: {res}")
                    subset_observations[sub_key] = res["scenarios"]
                else:
                    subset_observations[sub_key] = all_expected

                if "B10" in sub_key:
                    s_res = sbx.run_scenarios(
                        sub_vfs,
                        suites.scaling_scenarios,
                        entry_module="pkg.api",
                        factory_name=dom.factory_name,
                        fuel_limit=4_500_000,
                    )
                    if not s_res.get("ok"):
                        raise AssertionError(f"Subset {sub_key} B10 scaling crashed: {s_res}")
                    ops_sub = [int(x["ops_used"]) for x in s_res["scenarios"]]
                    e_sub = estimate_scaling_exponent(suites.scaling_ns, ops_sub)
                    if e_sub < 1.65:
                        raise AssertionError(
                            f"B10 in subset {sub_key} failed quadratic separation (e_hat={e_sub:.3f} < 1.65)"
                        )
                    subset_scaling_exp[",".join(sub_key)] = round(e_sub, 4)

        # Check unmasked behavioral witness for every semantic bug `b` in every subset `T`
        unmasked_witness_counts: Dict[str, int] = {}
        for sub_key, obs_t in subset_observations.items():
            if not sub_key:
                continue
            for b in sub_key:
                if not BUG_SPECS[b].is_semantic:
                    continue
                reduced_key = tuple(x for x in sub_key if x != b)
                obs_reduced = subset_observations[reduced_key]
                _, diffs = compare_scenario_batches(obs_reduced, obs_t)
                n_witnesses = len(diffs)
                if n_witnesses < 1:
                    raise AssertionError(
                        f"Masking detected! Semantic bug {b} has 0 behavioral witnesses in subset {sub_key}"
                    )
                unmasked_witness_counts[f"{','.join(sub_key)}::{b}"] = n_witnesses

        # 4. Verify `K/K` semantic mutants (`>= 3` verifier kills + killed by `oracle_regression_test_src`)
        mutant_audit: List[Dict[str, Any]] = []
        for m_desc in suites.mutant_descriptors:
            m_vfs = render_repository_vfs(
                ir,
                active_bugs=m_desc["active_bugs"],
                boundary_mutant=m_desc["boundary_mutant"],
                golden_variant="A",
            )
            m_sc = sbx.run_scenarios(
                m_vfs,
                all_eval_scenarios,
                entry_module="pkg.api",
                factory_name=dom.factory_name,
                fuel_limit=2_500_000,
            )
            if not m_sc.get("ok"):
                verifier_kills = len(all_eval_scenarios)
            else:
                _, m_diffs = compare_scenario_batches(all_expected, m_sc["scenarios"])
                verifier_kills = len(m_diffs)
            if verifier_kills < 3:
                raise AssertionError(
                    f"Mutant {m_desc['mutant_id']} failed non-equivalence threshold: "
                    f"only {verifier_kills} < 3 verifier scenario kills!"
                )

            m_vfs_reg = dict(m_vfs)
            m_vfs_reg["tests/test_regression.py"] = suites.oracle_regression_test_src
            m_ut = sbx.run_unittests(m_vfs_reg, ["tests/test_regression.py"], fuel_limit=500_000)
            killed_by_oracle_reg = (not m_ut.get("ok")) or (not m_ut.get("passed", False))
            if not killed_by_oracle_reg:
                raise AssertionError(
                    f"Mutant {m_desc['mutant_id']} survived certified oracle regression test!"
                )
            mutant_audit.append(
                {
                    "mutant_id": m_desc["mutant_id"],
                    "verifier_scenario_kills": verifier_kills,
                    "killed_by_oracle_regression": True,
                }
            )

        return {
            "certified": True,
            "topology_id": ir.topology_id,
            "domain_key": ir.domain_key,
            "bug_ids": list(ir.bug_ids),
            "golden_equivalence": golden_reports,
            "subsets_checked": len(subset_observations) - 1,
            "unmasked_witness_counts": unmasked_witness_counts,
            "b10_scaling_exponents": subset_scaling_exp,
            "mutant_count": len(mutant_audit),
            "self_mutation_score": 1.0,
            "mutants": mutant_audit,
        }
    finally:
        if owns_sbx:
            sbx.close()
