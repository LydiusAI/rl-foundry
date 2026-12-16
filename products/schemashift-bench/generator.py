"""FRAAG Layer 1 & Layer 3: Anti-Contamination Parametric Generator & 1:1 Isomorphism Engine.

Key guarantees:
- Salted SHA-256 deterministic task synthesis across `VALID_SPLITS`:
  `("train", "val", "public_eval", "ood_isomorphic", "private_holdout")`.
- Zero content-hash overlap across splits and strict ontology firewall:
  - `train`, `val`, `public_eval` use ONLY the 4 core ontologies.
  - `ood_isomorphic` uses ONLY the 2 held-out unseen ontologies (`clinical_trials`, `energy_grid`)
    and constructs exact 1:1 algorithmic twins `Phi_iso(public_eval[index])` via:
      * Level I: Bijective lexical & ontological remapping (+ opaque column suffixes on Adversarial)
      * Level II: Topological column permutation, vertical-split group swap, extra distractor table,
        and non-identity tie-breaker precedence permutation
      * Level III: Cardinality scaling (+30%..+70%, capped <= 2,480 rows) and shifted long-tail offset (> 400)
- `private_holdout` requires external `FOUNDRY_HOLDOUT_SEED` at runtime (never hardcoded in Git).
- `CANARY_STRING` embedded in every `TaskSpec.canary` and inside every SQL migration contract.
"""

from __future__ import annotations

import hashlib
import os
import random
import sqlite3
from typing import Any, Dict, Optional, Tuple

from rl_foundry.contracts import BaseTaskGenerator, CANARY_STRING, TaskSpec

from .anomalies import (
    BlueprintConfig,
    ORPHAN_ROUTING_MODES,
    SCALE_CUTOFF_DATES,
    TIE_BREAKER_PERMUTATIONS,
    build_contract_text,
    synthesize_episode_data_and_dbs,
)
from .ontologies import (
    ALL_ONTOLOGIES,
    CORE_ONTOLOGY_IDS,
    OOD_ONTOLOGY_IDS,
    assert_split_ontology_allowed,
)

# Exact 24-slot stratified cycle for `train`: 6 easy, 7 medium, 7 hard, 4 adversarial
# Over N=2,400 episodes -> exact 600 / 700 / 700 / 400 distribution.
_TRAIN_24_CYCLE: Tuple[str, ...] = (
    "easy", "medium", "hard", "adversarial",
    "easy", "medium", "hard", "medium",
    "easy", "hard", "adversarial", "medium",
    "easy", "hard", "medium", "hard",
    "easy", "adversarial", "medium", "hard",
    "easy", "medium", "hard", "adversarial",
)

# Exact 12-slot stratified cycle for `private_holdout`: 2 easy, 3 medium, 4 hard, 3 adversarial
# Over N=120 episodes -> exact 20 / 30 / 40 / 30 distribution.
_HOLDOUT_12_CYCLE: Tuple[str, ...] = (
    "easy", "medium", "hard", "adversarial",
    "medium", "hard", "adversarial", "hard",
    "easy", "medium", "hard", "adversarial",
)

_EVAL_4_CYCLE: Tuple[str, ...] = ("easy", "medium", "hard", "adversarial")

TIER_BUDGETS: Dict[str, Dict[str, Any]] = {
    "easy": {
        "max_steps": 12,
        "budget_limit": 13.0,
        "diag_queries": 1,
        "optimal_steps": 7,
        "optimal_cost": 4.50,
        "rows_range": (480, 600),
    },
    "medium": {
        "max_steps": 12,
        "budget_limit": 8.50,
        "diag_queries": 2,
        "optimal_steps": 8,
        "optimal_cost": 5.25,
        "rows_range": (740, 980),
    },
    "hard": {
        "max_steps": 11,
        "budget_limit": 7.40,
        "diag_queries": 3,
        "optimal_steps": 9,
        "optimal_cost": 6.00,
        "rows_range": (1240, 1660),
    },
    "adversarial": {
        "max_steps": 11,
        "budget_limit": 6.65,
        "diag_queries": 3,
        "optimal_steps": 9,
        "optimal_cost": 6.00,
        "rows_range": (1840, 2140),
    },
}


def _derive_seed_int(namespace: str, split: str, index: int, base_seed: Optional[int], secret: str = "") -> int:
    payload = f"schemashift-v1:{namespace}:{split}:{index}:{base_seed if base_seed is not None else 'default'}:{secret}"
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _select_difficulty(split: str, index: int) -> str:
    if split in ("public_eval", "ood_isomorphic", "val"):
        return _EVAL_4_CYCLE[index % 4]
    if split == "train":
        return _TRAIN_24_CYCLE[index % len(_TRAIN_24_CYCLE)]
    if split == "private_holdout":
        return _HOLDOUT_12_CYCLE[index % len(_HOLDOUT_12_CYCLE)]
    raise ValueError(f"Unsupported split '{split}'")


def _select_anomalies_for_tier(difficulty: str, rng: random.Random) -> Tuple[str, ...]:
    """Select deterministic composed long-tail anomaly operators for `difficulty`."""
    if difficulty == "easy":
        return (
            "A1_dup_natural_key",
            "A3_format_scale_drift",
            "A10_distractor_tables_cols",
        )

    if difficulty == "medium":
        extra = rng.choice(("A3_format_scale_drift", "A4_null_semantics_trap"))
        chosen = [
            "A1_dup_natural_key",
            "A2_orphan_fk_routing",
            extra,
            "A5_trigger_view_conflict",
            "A10_distractor_tables_cols",
        ]
        return tuple(dict.fromkeys(chosen))

    if difficulty == "hard":
        # 7-8 interacting operators: core A1..A5 + A10 + 3 structural/accounting/hierarchy operators
        rotating_pool = [
            "A6_partial_v2_migration",
            "A7_soft_delete_uniqueness",
            "A8_accounting_rounding",
            "A9_hierarchy_cycles",
        ]
        rng.shuffle(rotating_pool)
        picked = rotating_pool[:3]
        chosen = [
            "A1_dup_natural_key",
            "A2_orphan_fk_routing",
            "A3_format_scale_drift",
            "A4_null_semantics_trap",
            "A5_trigger_view_conflict",
            *picked,
            "A10_distractor_tables_cols",
        ]
        return tuple(dict.fromkeys(chosen))

    # adversarial: all 10 operators active simultaneously!
    full = [
        "A1_dup_natural_key",
        "A2_orphan_fk_routing",
        "A3_format_scale_drift",
        "A4_null_semantics_trap",
        "A5_trigger_view_conflict",
        "A6_partial_v2_migration",
        "A7_soft_delete_uniqueness",
        "A8_accounting_rounding",
        "A9_hierarchy_cycles",
        "A10_distractor_tables_cols",
    ]
    return tuple(full)


class SchemaShiftGenerator(BaseTaskGenerator):
    """Parametric FRAAG task generator with 1:1 `public_eval` -> `ood_isomorphic` bijections."""

    VALID_SPLITS = ("train", "val", "public_eval", "ood_isomorphic", "private_holdout")

    def _build_core_blueprint(
        self,
        split: str,
        index: int,
        base_seed: Optional[int],
        secret: str = "",
    ) -> BlueprintConfig:
        difficulty = _select_difficulty(split, index)
        struct_seed = _derive_seed_int("struct", split, index, base_seed, secret=secret)
        data_seed = _derive_seed_int("data", split, index, base_seed, secret=secret)
        col_seed = _derive_seed_int("colperm", split, index, base_seed, secret=secret)
        rng = random.Random(struct_seed)

        if split == "private_holdout":
            all_ids = list(CORE_ONTOLOGY_IDS) + list(OOD_ONTOLOGY_IDS)
            ontology_id = all_ids[(index + rng.randrange(len(all_ids))) % len(all_ids)]
            opaque = difficulty == "adversarial" and rng.random() < 0.65
        else:
            ontology_id = CORE_ONTOLOGY_IDS[(index + (struct_seed % 4)) % len(CORE_ONTOLOGY_IDS)]
            opaque = False

        assert_split_ontology_allowed(split, ontology_id)

        tier_cfg = TIER_BUDGETS[difficulty]
        lo_r, hi_r = tier_cfg["rows_range"]
        total_rows = rng.randint(lo_r, hi_r)
        long_tail_offset = rng.randint(402, max(402, min(445, total_rows - 60)))

        anomalies = _select_anomalies_for_tier(difficulty, rng)
        tie_idx = rng.randrange(len(TIE_BREAKER_PERMUTATIONS))
        orphan_mode = rng.choice(ORPHAN_ROUTING_MODES) if "A2_orphan_fk_routing" in anomalies else "direct_or_quarantine"

        if difficulty in ("hard", "adversarial") and rng.random() < 0.55:
            scale_variant = "auto_by_date"
        else:
            scale_variant = "explicit_flag"
        cutoff_date = rng.choice(SCALE_CUTOFF_DATES)

        vertical_split = (difficulty == "adversarial") or (difficulty == "hard" and (index % 2 == 1))
        ext_group_variant = rng.choice((0, 1))
        extra_distractors = 1 if difficulty in ("hard", "adversarial") else 0

        if difficulty == "easy":
            view_count = 1
            legacy_trig = False
            guard_trig = False
            feed_trig = False
            sec_audit = False
            deep_mask = 0
        elif difficulty == "medium":
            view_count = 2
            legacy_trig = True
            guard_trig = True
            feed_trig = False
            sec_audit = False
            deep_mask = 0
        elif difficulty == "hard":
            view_count = 2
            legacy_trig = True
            guard_trig = True
            feed_trig = True
            sec_audit = True
            deep_mask = rng.choice((11, 13, 14))
        else:
            view_count = 3 if "A9_hierarchy_cycles" in anomalies else 2
            legacy_trig = True
            guard_trig = True
            feed_trig = True
            sec_audit = True
            deep_mask = 15

        task_id = f"schemashift_{split}_{index:04d}_{difficulty}"
        return BlueprintConfig(
            task_id=task_id,
            split=split,
            difficulty=difficulty,
            data_seed=data_seed,
            ontology_id=ontology_id,
            opaque_columns=opaque,
            total_rows=total_rows,
            long_tail_offset=long_tail_offset,
            anomalies=anomalies,
            tie_breaker_idx=tie_idx,
            orphan_routing_mode=orphan_mode,
            scale_mode_variant=scale_variant,
            scale_cutoff_date=cutoff_date,
            vertical_split=vertical_split,
            ext_group_variant=ext_group_variant,
            col_perm_seed=col_seed,
            extra_distractor_count=extra_distractors,
            view_count=view_count,
            legacy_trigger_active=legacy_trig,
            target_guard_trigger=guard_trig,
            target_feed_trigger=feed_trig,
            secondary_audit_active=sec_audit,
            deep_tail_mask=deep_mask,
        )

    def _build_isomorphic_twin(self, public_cfg: BlueprintConfig, index: int, base_seed: Optional[int]) -> BlueprintConfig:
        """Apply `Phi_iso` (Levels I, II, III) to transform `public_eval[index]` -> `ood_isomorphic[index]`."""
        iso_seed = _derive_seed_int("phi_iso", "ood_isomorphic", index, base_seed)
        iso_data_seed = _derive_seed_int("iso_data", "ood_isomorphic", index, base_seed)
        iso_col_seed = _derive_seed_int("iso_colperm", "ood_isomorphic", index, base_seed)
        rng = random.Random(iso_seed)

        # Level I: Bijection onto the 2 unseen OOD ontologies (+ procedural opaque suffixes on Adversarial)
        ood_ontology_id = OOD_ONTOLOGY_IDS[(index + (iso_seed % 2)) % len(OOD_ONTOLOGY_IDS)]
        assert_split_ontology_allowed("ood_isomorphic", ood_ontology_id)
        opaque = public_cfg.difficulty == "adversarial"

        # Level II: Topological perturbation (column order, vertical-split column group flip, tie-breaker perm, +1 distractor)
        tie_shift = 1 + (rng.randrange(len(TIE_BREAKER_PERMUTATIONS) - 1))
        new_tie_idx = (public_cfg.tie_breaker_idx + tie_shift) % len(TIE_BREAKER_PERMUTATIONS)
        new_ext_variant = 1 - public_cfg.ext_group_variant
        new_extra_distractors = min(2, public_cfg.extra_distractor_count + 1)

        # Level III: Distributional shift (+30%..+68% cardinality capped at 2,480 rows; shifted long-tail offset > 400)
        scale_factor = rng.uniform(1.30, 1.68) if public_cfg.difficulty != "adversarial" else rng.uniform(1.16, 1.32)
        shifted_rows = min(2480, max(public_cfg.total_rows + 140, int(round(public_cfg.total_rows * scale_factor))))
        shifted_offset = min(shifted_rows - 160, public_cfg.long_tail_offset + rng.randint(65, 185))
        shifted_offset = max(420, shifted_offset)

        return BlueprintConfig(
            task_id=f"schemashift_ood_isomorphic_{index:04d}_{public_cfg.difficulty}",
            split="ood_isomorphic",
            difficulty=public_cfg.difficulty,
            data_seed=iso_data_seed,
            ontology_id=ood_ontology_id,
            opaque_columns=opaque,
            total_rows=shifted_rows,
            long_tail_offset=shifted_offset,
            anomalies=public_cfg.anomalies,
            tie_breaker_idx=new_tie_idx,
            orphan_routing_mode=public_cfg.orphan_routing_mode,
            scale_mode_variant=public_cfg.scale_mode_variant,
            scale_cutoff_date=public_cfg.scale_cutoff_date,
            vertical_split=public_cfg.vertical_split,
            ext_group_variant=new_ext_variant,
            col_perm_seed=iso_col_seed,
            extra_distractor_count=new_extra_distractors,
            view_count=public_cfg.view_count,
            legacy_trigger_active=public_cfg.legacy_trigger_active,
            target_guard_trigger=public_cfg.target_guard_trigger,
            target_feed_trigger=public_cfg.target_feed_trigger,
            secondary_audit_active=public_cfg.secondary_audit_active,
            deep_tail_mask=public_cfg.deep_tail_mask,
        )

    def generate(self, split: str, index: int, base_seed: Optional[int] = None) -> TaskSpec:
        """Deterministically synthesize a `TaskSpec` for `(split, index)`."""
        if split not in self.VALID_SPLITS:
            raise ValueError(f"Unsupported split '{split}'. Expected one of {self.VALID_SPLITS}.")
        if index < 0:
            raise ValueError(f"Task index must be non-negative, got {index}.")

        holdout_secret = ""
        if split == "private_holdout":
            holdout_secret = os.environ.get("FOUNDRY_HOLDOUT_SEED", "").strip()
            if not holdout_secret:
                raise RuntimeError(
                    "FOUNDRY_HOLDOUT_SEED environment variable is required to generate split='private_holdout'."
                )

        if split == "ood_isomorphic":
            pub_bp = self._build_core_blueprint("public_eval", index, base_seed)
            bp = self._build_isomorphic_twin(pub_bp, index, base_seed)
            paired_public_id: Optional[str] = pub_bp.task_id
        else:
            bp = self._build_core_blueprint(split, index, base_seed, secret=holdout_secret)
            paired_public_id = bp.task_id if split == "public_eval" else None

        ont = bp.resolve_ontology()
        tier_cfg = TIER_BUDGETS[bp.difficulty]

        prompt = (
            f"[Migration Ticket {bp.task_id}] Domain: {ont.domain_title} | Tier: {bp.difficulty}\n"
            f"An in-memory SQLite production snapshot (`{ont.fact_table}`"
            + (f" + `{ont.fact_ext_table}`" if bp.vertical_split else "")
            + f", ~{bp.total_rows:,} source rows) requires stateful schema migration and dirty-data reconciliation "
            f"against `{ont.parent_table}` and `{ont.ref_table}`.\n"
            f"Constraints: max_steps={tier_cfg['max_steps']}, budget_limit={tier_cfg['budget_limit']:.1f} credits. "
            f"Read the formal migration contract first (`get_contract`), inspect live schema/views/triggers, "
            f"profile full-table anomalies beyond early rows before writing DDL/DML inside a savepoint, "
            f"preserve immutable audit/distractor tables, verify integrity, and call `finish`."
        )

        meta: Dict[str, Any] = {
            "blueprint": bp.to_metadata(),
            "ontology_id": bp.ontology_id,
            "domain_title": ont.domain_title,
            "is_ood_unseen": ALL_ONTOLOGIES[bp.ontology_id].is_ood_unseen,
            "paired_iso_index": index if split in ("public_eval", "ood_isomorphic") else None,
            "paired_public_task_id": paired_public_id,
            "optimal_steps": tier_cfg["optimal_steps"],
            "optimal_cost": tier_cfg["optimal_cost"],
            "diag_queries": tier_cfg["diag_queries"],
        }

        return TaskSpec(
            task_id=bp.task_id,
            split=split,
            seed=bp.data_seed,
            difficulty=bp.difficulty,
            prompt=prompt,
            max_steps=int(tier_cfg["max_steps"]),
            budget_limit=float(tier_cfg["budget_limit"]),
            metadata=meta,
            canary=CANARY_STRING,
        )


def blueprint_from_task(task: TaskSpec) -> BlueprintConfig:
    """Extract typed `BlueprintConfig` from `TaskSpec.metadata`."""
    return BlueprintConfig.from_metadata(task.metadata["blueprint"])


def render_task_contract(task: TaskSpec) -> str:
    """Render the formal SQL-commented migration contract for `task`."""
    return build_contract_text(blueprint_from_task(task))


def materialize_episode(
    task: TaskSpec,
) -> Tuple[sqlite3.Connection, sqlite3.Connection, sqlite3.Connection, Dict[str, Any]]:
    """Materialize `(conn_live, conn_initial_ro, conn_golden_ref, invariants_info)` for `task`."""
    bp = blueprint_from_task(task)
    return synthesize_episode_data_and_dbs(bp)
