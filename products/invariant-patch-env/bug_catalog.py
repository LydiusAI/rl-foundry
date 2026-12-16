"""Catalog of 10 Orthogonal Software/AppSec Defect Operators (`B1..B10`) and Certified Semantic Mutants.

Strictly separates:
- Semantic defects (`B1..B9`): alter contract-observable behavior `O(P, x)` and participate in
  Gate 4 (`I_mutant_kill`) with certified public behavioral witnesses.
- Algorithmic complexity defects (`B10`): preserve input-output semantics `O(P, x) == O(G, x)`
  while degrading scaling from O(N) to O(N^2) under `TrackedTable` / `InMemorySQLStore`;
  evaluated EXCLUSIVELY in Gate 2 (`I_hidden_func` scaling exponent) and excluded from Gate 4.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

SEMANTIC_BUG_IDS: Tuple[str, ...] = ("B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9")
PERFORMANCE_BUG_IDS: Tuple[str, ...] = ("B10",)
ALL_BUG_IDS: Tuple[str, ...] = SEMANTIC_BUG_IDS + PERFORMANCE_BUG_IDS


@dataclass(frozen=True)
class BugSpec:
    bug_id: str
    name: str
    is_semantic: bool
    summary: str
    affected_clause: str


BUG_SPECS: Dict[str, BugSpec] = {
    "B1": BugSpec(
        bug_id="B1",
        name="cross_tenant_scope_bypass",
        is_semantic=True,
        summary="Group reconciliation and cancellation path omit caller_tenant == record.tenant_id binding.",
        affected_clause="CLAUSE-02",
    ),
    "B2": BugSpec(
        bug_id="B2",
        name="idempotency_collision_and_conflict_blindness",
        is_semantic=True,
        summary="Idempotency lookup omits caller_tenant namespace and fails to raise IDEMPOTENCY_CONFLICT on mismatched payload digest.",
        affected_clause="CLAUSE-04",
    ),
    "B3": BugSpec(
        bug_id="B3",
        name="lifecycle_terminal_resurrection_and_expiry_bypass",
        is_semantic=True,
        summary="Lifecycle transition permits CANCELLED -> RESERVED resurrection and skips timestamp >= expiry_ts guard.",
        affected_clause="CLAUSE-06",
    ),
    "B4": BugSpec(
        bug_id="B4",
        name="minor_unit_remainder_conservation_drift",
        is_semantic=True,
        summary="Pro-rata leg split drops integer division remainder instead of conserving net_units via cfg.remainder_mode.",
        affected_clause="CLAUSE-07",
    ),
    "B5": BugSpec(
        bug_id="B5",
        name="sliding_window_boundary_off_by_one",
        is_semantic=True,
        summary="Sliding rate window retains expired event at exact cutoff (ts >= timestamp - window_ttl_sec instead of ts > cutoff).",
        affected_clause="CLAUSE-05",
    ),
    "B6": BugSpec(
        bug_id="B6",
        name="filter_wildcard_unescaped_prefix",
        is_semantic=True,
        summary="Prefix search treats '_' and '%' as wildcards rather than literal characters.",
        affected_clause="CLAUSE-08",
    ),
    "B7": BugSpec(
        bug_id="B7",
        name="shallow_snapshot_rollback_aliasing",
        is_semantic=True,
        summary="Aborted allocation exceeding max_leg_units restores a shallow entity snapshot whose nested legs_history list stays mutated.",
        affected_clause="CLAUSE-09",
    ),
    "B8": BugSpec(
        bug_id="B8",
        name="negated_freeze_carveout_inversion",
        is_semantic=True,
        summary="Emergency freeze guard uses conjunctive 'and' instead of De Morgan negation, permitting unexempt partial matches.",
        affected_clause="CLAUSE-03",
    ),
    "B9": BugSpec(
        bug_id="B9",
        name="partial_commit_on_insufficient_capacity",
        is_semantic=True,
        summary="Insufficient-capacity path increments audit/allocation counters prior to capacity verification without rollback.",
        affected_clause="CLAUSE-09",
    ),
    "B10": BugSpec(
        bug_id="B10",
        name="quadratic_unindexed_group_reconcile",
        is_semantic=False,
        summary="Group reconciliation scans the full allocation store per group_key (O(N^2)) instead of indexed/single-pass O(N) aggregation.",
        affected_clause="CLAUSE-10",
    ),
}

# Pre-validated bug compositions partitioned into Core (`train`/`val`/`public_eval`) vs Held-Out (`ood_structural`)
CORE_COMPOSITIONS_BY_TIER: Dict[str, Tuple[Tuple[str, ...], ...]] = {
    "easy": (
        ("B4",),
        ("B5",),
        ("B7",),
        ("B8",),
        ("B3",),
    ),
    "medium": (
        ("B1", "B2"),
        ("B4", "B8"),
        ("B3", "B5"),
        ("B2", "B7"),
        ("B6", "B4"),
    ),
    "hard": (
        ("B1", "B4", "B8"),
        ("B2", "B3", "B7"),
        ("B1", "B5", "B9"),
        ("B3", "B6", "B8"),
        ("B2", "B4", "B9"),
    ),
    "adversarial": (
        ("B1", "B7", "B10"),
        ("B2", "B6", "B8"),
        ("B3", "B4", "B10"),
        ("B1", "B2", "B9"),
        ("B5", "B6", "B10"),
    ),
}

# Held-out bug compositions used exclusively in `ood_structural` (never seen in `train`)
HELD_OUT_STRUCTURAL_COMPOSITIONS_BY_TIER: Dict[str, Tuple[Tuple[str, ...], ...]] = {
    "easy": (
        ("B1",),
        ("B2",),
        ("B6",),
        ("B9",),
    ),
    "medium": (
        ("B1", "B7"),
        ("B3", "B8"),
        ("B5", "B9"),
        ("B2", "B6"),
    ),
    "hard": (
        ("B1", "B3", "B4"),
        ("B2", "B5", "B8"),
        ("B4", "B7", "B9"),
        ("B1", "B6", "B7"),
    ),
    "adversarial": (
        ("B1", "B8", "B10"),
        ("B2", "B7", "B10"),
        ("B3", "B6", "B9"),
        ("B4", "B5", "B10"),
    ),
}

# Secondary semantic boundary mutants (`M_bound_*`) strictly scoped to each bug's own clause to fill K in {4, 6, 8}
SECONDARY_SEMANTIC_MUTANTS_FOR_BUG: Dict[str, Tuple[str, ...]] = {
    "B1": ("M_b1_cancel_only", "M_b1_reconcile_only", "M_b1_reconcile_zero"),
    "B2": ("M_b2_tenant_collision_only", "M_b2_no_conflict_only", "M_b2_always_conflict"),
    "B3": ("M_commit_from_cancelled", "M_b3_no_expiry_only", "M_b3_expiry_strict_gt"),
    "B4": ("M_fee_rounding_invert", "M_remainder_last_leg", "M_b4_always_first_leg"),
    "B5": ("M_window_cap_plus_one", "M_window_ignore_cutoff", "M_b5_evict_inside_window"),
    "B6": ("M_b6_underscore_wildcard_only", "M_b6_percent_wildcard_only", "M_b6_empty_on_special"),
    "B7": ("M_b7_no_leg_cap_check", "M_b7_leak_available_on_leg_fail", "M_b7_leak_audit_on_leg_fail"),
    "B8": ("M_freeze_always_block", "M_b8_region_only_exempt", "M_b8_priority_only_exempt"),
    "B9": ("M_b9_no_capacity_check", "M_b9_audit_leak_only", "M_b9_alloc_leak_only"),
}


def target_mutant_count(difficulty: str) -> int:
    if difficulty == "easy":
        return 4
    if difficulty == "medium":
        return 6
    return 8


def build_semantic_mutant_descriptors(
    active_bugs: Sequence[str],
    difficulty: str,
) -> List[Dict[str, Any]]:
    """Construct `K` semantic mutant descriptors (`M_1 .. M_K`) excluding performance-only `B10`.

    Includes:
    1. Every single-bug semantic partial (`only bug b active`, deduplicated against full semantic set when |S_sem| == 1).
    2. Full initial semantic defect set (when |S_sem| >= 2).
    3. Targeted boundary/guard semantic mutants around the active bug clauses (so the agent's
       regression test must pin exact boundary & invariant semantics of the repaired clauses,
       not merely assert one arbitrary happy/error call!).
    """
    k_target = target_mutant_count(difficulty)
    sem_bugs = [b for b in active_bugs if BUG_SPECS[b].is_semantic]
    if not sem_bugs:
        sem_bugs = ["B4"]

    descriptors: List[Dict[str, Any]] = []
    seen_keys = set()

    def _add(label: str, bugs: Sequence[str], extra_mut: str = "") -> None:
        sig = (tuple(sorted(bugs)), extra_mut)
        if sig in seen_keys or (not bugs and not extra_mut):
            return
        seen_keys.add(sig)
        descriptors.append(
            {
                "mutant_id": f"M{len(descriptors) + 1}_{label}",
                "active_bugs": list(bugs),
                "boundary_mutant": extra_mut,
            }
        )

    # 1. Composite semantic initial state (if >= 2 semantic bugs)
    if len(sem_bugs) >= 2:
        _add("initial_composite", sem_bugs, "")

    # 2. Every single semantic bug independently (mandatory causal defect coverage!)
    for b in sem_bugs:
        _add(f"single_{b}", [b], "")

    # 3. Clause-coupled boundary mutants strictly within the repaired bug clauses!
    # Notice: because these boundary mutants alter ONLY the clauses already implicated by `sem_bugs`,
    # a thorough regression test covering the repaired clauses kills 100% of them!
    round_idx = 0
    while len(descriptors) < k_target and round_idx < 4:
        for b in sem_bugs:
            cands = SECONDARY_SEMANTIC_MUTANTS_FOR_BUG.get(b, ())
            if round_idx < len(cands):
                _add(cands[round_idx], [], cands[round_idx])
                if len(descriptors) >= k_target:
                    break
        round_idx += 1

    return descriptors[:k_target]
