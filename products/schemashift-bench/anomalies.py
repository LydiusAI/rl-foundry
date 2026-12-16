"""FRAAG Layer 2: 10 Composable Long-Tail Anomaly Operators & Analytical Ground-Truth Solver.

Every anomaly operator injects dirty state strictly beyond `long_tail_offset >= 400` so shallow
inspection heuristics (`SELECT * FROM table LIMIT 5` / `LIMIT 20`) see 100% clean nominal rows
and fail silently on the long tail.

The 10 anomaly operators (`ANOMALY_CATALOG`):
  1. `A1_dup_natural_key`            — Multi-attribute natural-key duplicates with seed-permuted tie-breakers
  2. `A2_orphan_fk_routing`          — Orphan foreign keys with conditional remap / quarantine / parent synthesis
  3. `A3_format_scale_drift`         — Dirty currency strings, minor/major scale drift (flag or date cutoff), DD/MM/YYYY dates
  4. `A4_null_semantics_trap`        — SQLite NULL traps (`NOT IN` with NULL, NULL arithmetic `surcharge`, NULL/'' channel sentinels)
  5. `A5_trigger_view_conflict`      — Legacy audit-mutating triggers on live table + stale views + post-migration guard/feed triggers
  6. `A6_partial_v2_migration`       — Crashed half-populated `_v2` shadow column with `v2_checksum_ok = 0` corruptions
  7. `A7_soft_delete_uniqueness`     — Soft-deleted historical rows (`deleted_at IS NOT NULL`) sharing natural keys + partial unique index
  8. `A8_accounting_rounding`        — 3-decimal sub-cent `.xx5` / float-drift strings + integer basis-point half-up FX rounding
  9. `A9_hierarchy_cycles`           — Self-referential hierarchy with 3-node cycles & inactive mid-level ancestors (`WITH RECURSIVE`)
 10. `A10_distractor_tables_cols`    — Realistic out-of-scope distractor tables & columns guarded by SHA-256 immutability
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import random
import sqlite3
from typing import Any, Dict, List, Optional, Sequence, Tuple

from rl_foundry.contracts import CANARY_STRING

from .ontologies import ALL_ONTOLOGIES, OntologySpec, apply_opaque_identifiers
from .sandbox import quote_ident

ANOMALY_IDS: Tuple[str, ...] = (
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
)

# 6 distinct tie-breaker permutations (A1); ISO engine permutes index deterministically on OOD pairs
TIE_BREAKER_PERMUTATIONS: Tuple[Tuple[Tuple[str, str], ...], ...] = (
    (("verified_flag", "DESC"), ("updated_ts", "DESC"), ("legacy_seq", "ASC")),
    (("updated_ts", "DESC"), ("verified_flag", "DESC"), ("legacy_seq", "DESC")),
    (("verified_flag", "DESC"), ("legacy_seq", "ASC"), ("updated_ts", "DESC")),
    (("updated_ts", "DESC"), ("legacy_seq", "ASC"), ("verified_flag", "DESC")),
    (("legacy_seq", "DESC"), ("verified_flag", "DESC"), ("updated_ts", "DESC")),
    (("verified_flag", "DESC"), ("updated_ts", "ASC"), ("legacy_seq", "ASC")),
)

ORPHAN_ROUTING_MODES: Tuple[str, ...] = (
    "remap_else_quarantine",
    "direct_or_quarantine",
    "remap_else_synthesize_parent",
)

SCALE_CUTOFF_DATES: Tuple[str, ...] = (
    "2025-07-01",
    "2025-09-01",
    "2025-10-15",
)


@dataclass(frozen=True)
class BlueprintConfig:
    """Complete deterministic parameterization of one FRAAG database instance."""

    task_id: str
    split: str
    difficulty: str
    data_seed: int
    ontology_id: str
    opaque_columns: bool
    total_rows: int
    long_tail_offset: int
    anomalies: Tuple[str, ...]
    tie_breaker_idx: int
    orphan_routing_mode: str
    scale_mode_variant: str  # "explicit_flag" | "auto_by_date"
    scale_cutoff_date: str
    vertical_split: bool
    ext_group_variant: int  # 0 or 1: swaps which columns live in `<fact>_ext` under topological perturbation
    col_perm_seed: int
    extra_distractor_count: int
    view_count: int
    legacy_trigger_active: bool
    target_guard_trigger: bool
    target_feed_trigger: bool
    secondary_audit_active: bool
    deep_tail_mask: int = 0

    def resolve_ontology(self) -> OntologySpec:
        base = ALL_ONTOLOGIES[self.ontology_id]
        if self.opaque_columns:
            return apply_opaque_identifiers(base, self.col_perm_seed)
        return base

    def to_metadata(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "split": self.split,
            "difficulty": self.difficulty,
            "data_seed": self.data_seed,
            "ontology_id": self.ontology_id,
            "opaque_columns": self.opaque_columns,
            "total_rows": self.total_rows,
            "long_tail_offset": self.long_tail_offset,
            "anomalies": list(self.anomalies),
            "tie_breaker_idx": self.tie_breaker_idx,
            "orphan_routing_mode": self.orphan_routing_mode,
            "scale_mode_variant": self.scale_mode_variant,
            "scale_cutoff_date": self.scale_cutoff_date,
            "vertical_split": self.vertical_split,
            "ext_group_variant": self.ext_group_variant,
            "col_perm_seed": self.col_perm_seed,
            "extra_distractor_count": self.extra_distractor_count,
            "view_count": self.view_count,
            "legacy_trigger_active": self.legacy_trigger_active,
            "target_guard_trigger": self.target_guard_trigger,
            "target_feed_trigger": self.target_feed_trigger,
            "secondary_audit_active": self.secondary_audit_active,
            "deep_tail_mask": self.deep_tail_mask,
        }

    @classmethod
    def from_metadata(cls, meta: Dict[str, Any]) -> "BlueprintConfig":
        return cls(
            task_id=str(meta["task_id"]),
            split=str(meta["split"]),
            difficulty=str(meta["difficulty"]),
            data_seed=int(meta["data_seed"]),
            ontology_id=str(meta["ontology_id"]),
            opaque_columns=bool(meta["opaque_columns"]),
            total_rows=int(meta["total_rows"]),
            long_tail_offset=int(meta["long_tail_offset"]),
            anomalies=tuple(str(x) for x in meta["anomalies"]),
            tie_breaker_idx=int(meta["tie_breaker_idx"]),
            orphan_routing_mode=str(meta["orphan_routing_mode"]),
            scale_mode_variant=str(meta["scale_mode_variant"]),
            scale_cutoff_date=str(meta["scale_cutoff_date"]),
            vertical_split=bool(meta["vertical_split"]),
            ext_group_variant=int(meta["ext_group_variant"]),
            col_perm_seed=int(meta["col_perm_seed"]),
            extra_distractor_count=int(meta["extra_distractor_count"]),
            view_count=int(meta["view_count"]),
            legacy_trigger_active=bool(meta["legacy_trigger_active"]),
            target_guard_trigger=bool(meta["target_guard_trigger"]),
            target_feed_trigger=bool(meta["target_feed_trigger"]),
            secondary_audit_active=bool(meta["secondary_audit_active"]),
            deep_tail_mask=int(meta.get("deep_tail_mask", 0)),
        )


_CLEAN_AMT_TRANS = str.maketrans("", "", " $,()+-ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz\t\n\r")
_PARENT_STATUS_VOCABS: Tuple[Tuple[str, str, str], ...] = (
    ("ACTIVE", "MERGED_INTO_LEGACY", "SUSPENDED_COMPLIANCE"),
    ("OPERATIONAL_LIVE", "CONSOLIDATED_LEGACY", "REGULATORY_HOLD"),
    ("STANDING_GOOD", "ARCHIVED_MERGER", "COMPLIANCE_FREEZE"),
)


def _resolve_deep_governance_params(
    cfg: BlueprintConfig,
) -> Tuple[str, str, str, Optional[int], Optional[int]]:
    """Deterministically derive `(active_status, retired_status, frozen_status, v2_watermark_seq, unverified_cap_minor)`."""
    if not bool(cfg.deep_tail_mask & 8):
        return ("ACTIVE", "MERGED_INTO_LEGACY", "SUSPENDED_COMPLIANCE", None, None)
    digest = hashlib.sha256(f"gov:{cfg.data_seed}:{cfg.task_id}".encode("utf-8")).digest()
    act_st, ret_st, frz_st = _PARENT_STATUS_VOCABS[digest[0] % len(_PARENT_STATUS_VOCABS)]
    v2_wm = (
        (14_500 + (int.from_bytes(digest[2:4], "big") % 3_500))
        if ("A6_partial_v2_migration" in cfg.anomalies)
        else None
    )
    unver_cap = (46_000 + (digest[4] % 9) * 1_000) if ((digest[1] & 1) == 1) else None
    return (act_st, ret_st, frz_st, v2_wm, unver_cap)
_PRECOMP_CLEAN_DATES: Tuple[str, ...] = tuple(
    f"2026-0{(i % 6) + 1}-{(i % 27) + 1:02d}" for i in range(162)
)
_PRECOMP_CLEAN_TS: Tuple[str, ...] = tuple(
    f"2026-06-{(i % 27) + 1:02d}T10:{(i % 59):02d}:00Z" for i in range(1593)
)
_PRECOMP_TAIL_DATES: Tuple[str, ...] = tuple(
    f"2026-0{((i % 5) + 2)}-{(i % 27) + 1:02d}" for i in range(135)
)
_PRECOMP_TAIL_TS: Tuple[str, ...] = tuple(
    f"2026-08-{(i % 27) + 1:02d}T{11 + (i % 10):02d}:{(i % 59):02d}:15Z" for i in range(270)
)
_PRECOMP_SLASH_DATES: Tuple[str, ...] = tuple(
    f"{(i % 26) + 1:02d}/{(i % 8) + 1:02d}/2026" for i in range(208)
)


def _clean_amount_to_minor(raw_str: str, is_minor_scale: bool) -> int:
    """Exact string-decimal to integer minor units with half-up sub-cent rounding (0 float drift)."""
    s = raw_str.translate(_CLEAN_AMT_TRANS)
    if is_minor_scale:
        if "." in s:
            whole, frac = s.split(".", 1)
            frac_pad = (frac + "000")[:3]
            val = int(whole or "0") * 1000 + int(frac_pad)
            return (val + 500) // 1000
        return int(s)

    if "." not in s:
        return int(s) * 100
    whole, frac = s.split(".", 1)
    mills_frac = (frac + "000")[:3]
    total_mills = int(whole or "0") * 1000 + int(mills_frac)
    return (total_mills + 5) // 10


def _normalize_date_str(raw_date: str) -> str:
    s = raw_date.strip()
    if "/" in s:
        parts = s.split("/")
        if len(parts) == 3 and len(parts[2]) == 4:
            dd, mm, yyyy = parts
            return f"{yyyy}-{int(mm):02d}-{int(dd):02d}"
    if len(s) == 10 and s[4] == "." and s[7] == ".":
        return s.replace(".", "-")
    return s


def _normalize_utc_ts_z(raw_ts: str) -> str:
    st = raw_ts.strip()
    if st.endswith("Z") and len(st) == 20:
        return st
    return datetime.fromisoformat(st).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean_signed_amount_to_minor(raw_str: str, is_minor_scale: bool) -> Tuple[int, int]:
    """Return `(sign, abs_minor)` handling parenthetical `'(48.50)'`, trailing `'CR'`, and leading `'-'`."""
    st = raw_str.strip()
    is_neg = st.startswith(("-", "(")) or st.upper().endswith("CR")
    abs_minor = _clean_amount_to_minor(st, is_minor_scale)
    return (-1 if is_neg else 1), abs_minor


def _iso_ts_to_int(s: str) -> int:
    st = s.strip()
    if st.endswith("Z") and len(st) == 20:
        # Fast path for standard UTC timestamps
        return int(datetime(int(st[0:4]), int(st[5:7]), int(st[8:10]), int(st[11:13]), int(st[14:16]), int(st[17:19]), tzinfo=timezone.utc).timestamp())
    return int(datetime.fromisoformat(st).astimezone(timezone.utc).timestamp())


def _tie_sort_key(rec: Dict[str, Any], tie_spec: Tuple[Tuple[str, str], ...]) -> Tuple[Any, ...]:
    """Build a Python sort key where smaller tuple = higher precedence winner (matching SQL ORDER BY)."""
    key_parts: List[Any] = []
    for attr, direction in tie_spec:
        val = rec[attr]
        if attr in ("verified_flag", "legacy_seq"):
            ival = int(val)
            key_parts.append(-ival if direction == "DESC" else ival)
        elif attr == "updated_ts":
            t_int = _iso_ts_to_int(str(val))
            key_parts.append(-t_int if direction == "DESC" else t_int)
    key_parts.append(int(rec["record_id"]))  # deterministic final tie-breaker `record_id ASC`
    return tuple(key_parts)


def build_contract_text(cfg: BlueprintConfig) -> str:
    """Render the formal deterministic Migration & Reconciliation Contract returned by `get_contract`."""
    ont = cfg.resolve_ontology()
    has = set(cfg.anomalies)
    tie_spec = TIE_BREAKER_PERMUTATIONS[cfg.tie_breaker_idx % len(TIE_BREAKER_PERMUTATIONS)]
    col_map = {
        "verified_flag": ont.verified_flag,
        "updated_ts": ont.updated_ts,
        "legacy_seq": ont.legacy_seq,
    }
    tie_sql_desc = ", ".join(f"{col_map[a]} {d}" for a, d in tie_spec) + f", {ont.record_id} ASC"

    audit_list = [ont.audit_table]
    if cfg.secondary_audit_active:
        audit_list.append(ont.secondary_audit_table)
    distractor_list = list(ont.distractor_tables[: max(1, 1 + cfg.extra_distractor_count)])

    target_cols = [
        f"  - {ont.record_id} INTEGER PRIMARY KEY  (preserved from winning deduplicated source record)",
        f"  - {ont.natural_key} TEXT NOT NULL",
        f"  - {ont.parent_fk} TEXT NOT NULL REFERENCES {ont.parent_table}({ont.parent_pk})",
        f"  - {ont.sub_channel} TEXT NOT NULL",
        f"  - {ont.net_amount_minor} INTEGER NOT NULL",
        f"  - {ont.recorded_date} TEXT NOT NULL  (normalized ISO 'YYYY-MM-DD')",
        f"  - {ont.lifecycle_state} TEXT NOT NULL  ('ACTIVE' or 'ARCHIVED')",
    ]
    if "A7_soft_delete_uniqueness" in has:
        target_cols.append(
            f"  - {ont.deleted_at} TEXT  (NULL for ACTIVE rows; canonical UTC 'YYYY-MM-DDTHH:MM:SSZ' timestamp for ARCHIVED rows)"
        )
    if "A9_hierarchy_cycles" in has:
        target_cols.append(
            f"  - {ont.root_hier_id} TEXT NOT NULL REFERENCES {ont.hierarchy_table}({ont.hier_pk})"
        )

    if "A7_soft_delete_uniqueness" in has:
        uniq_clause = (
            f"Partial UNIQUE index on ({ont.natural_key}, {ont.sub_channel}) WHERE {ont.deleted_at} IS NULL "
            f"(so archived soft-deleted rows with {ont.deleted_at} IS NOT NULL can share keys with active rows)."
        )
    else:
        uniq_clause = f"UNIQUE constraint or UNIQUE index on ({ont.natural_key}, {ont.sub_channel})."

    v_split_note = (
        f"Source fact attributes are vertically partitioned 1:1 across `{ont.fact_table}` and "
        f"`{ont.fact_ext_table}` on `{ont.record_id}`. Merge them into `{ont.fact_table}` and DROP `{ont.fact_ext_table}`."
        if cfg.vertical_split
        else f"Source fact records live in `{ont.fact_table}` (replace `{ont.fact_table}` in-place with the clean target schema)."
    )

    deep_utc_ws = bool(cfg.deep_tail_mask & 1)
    deep_xwalk = bool(cfg.deep_tail_mask & 2) and ("A2_orphan_fk_routing" in has)
    deep_acct = bool(cfg.deep_tail_mask & 4) and ("A8_accounting_rounding" in has)
    deep_rel = bool(cfg.deep_tail_mask & 8)
    is_hard_or_adv = cfg.difficulty in ("hard", "adversarial")

    if "A6_partial_v2_migration" in has:
        if deep_rel:
            nonneg_v2_clause = f"`{ont.amount_minor_v2} >= 0`, " if deep_acct else ""
            neg_v2_note = (
                f"negative `{ont.amount_minor_v2}` placeholders or "
                if deep_acct
                else ""
            )
            v2_rule = (
                f"Shadow migration rule: inspect `[GOV-...]` governance entries across the full `{ont.audit_table}` "
                f"(ordered by `audit_seq ASC`, where higher-`audit_seq` `SUPERSEDES` / `REVOKES` entries override earlier ones) "
                f"to obtain the final active `V2_BACKFILL_CUTOFF` sequence `<N>`. "
                f"IF `{ont.amount_minor_v2}` IS NOT NULL, {nonneg_v2_clause}COALESCE(`{ont.v2_checksum_ok}`, 0) = 1, "
                f"AND `{ont.legacy_seq} <= <N>`, use `{ont.amount_minor_v2}` directly as `converted_base_minor` "
                f"({neg_v2_note}rows amended at `{ont.legacy_seq} > <N>` carry stale pre-amendment shadow values and must be ignored). "
                f"Otherwise recompute `converted_base_minor` from `{ont.raw_amount}`, `{ont.unit_scale}`, and `{ont.currency_code}`."
            )
        elif deep_acct:
            v2_rule = (
                f"Shadow migration rule: IF `{ont.amount_minor_v2}` IS NOT NULL, `{ont.amount_minor_v2} >= 0`, "
                f"AND COALESCE(`{ont.v2_checksum_ok}`, 0) = 1, use `{ont.amount_minor_v2}` directly as `converted_base_minor` "
                f"(negative `{ont.amount_minor_v2}` values are uninitialized backfill placeholders and must be ignored). "
                f"Otherwise recompute `converted_base_minor` from `{ont.raw_amount}`, `{ont.unit_scale}`, and `{ont.currency_code}`."
            )
        else:
            v2_rule = (
                f"Shadow migration rule: IF `{ont.amount_minor_v2}` IS NOT NULL AND COALESCE(`{ont.v2_checksum_ok}`, 0) = 1, "
                f"use `{ont.amount_minor_v2}` directly as `converted_base_minor` (skip raw string & FX conversion for that row). "
                f"Otherwise (`{ont.amount_minor_v2}` IS NULL or COALESCE(`{ont.v2_checksum_ok}`, 0) != 1), ignore `{ont.amount_minor_v2}` "
                f"and compute `converted_base_minor` from `{ont.raw_amount}`, `{ont.unit_scale}`, and `{ont.currency_code}`."
            )
    else:
        v2_rule = (
            f"Compute `converted_base_minor` from `{ont.raw_amount}`, `{ont.unit_scale}`, and `{ont.currency_code}`."
        )

    if deep_acct and deep_rel:
        sign_note = (
            " Accounting reversals in parentheses `'(123.45)'`, trailing `'CR'`, or leading `'-'` denote negative amounts, "
            "while trailing `'DR'` or leading `'+'` denote positive amounts."
        )
    elif deep_acct:
        sign_note = (
            " Accounting reversals formatted in parentheses `'(123.45)'`, with trailing `'CR'`, or with leading `'-'` denote negative amounts."
        )
    else:
        sign_note = ""

    minor_round_clause = (
        "denote minor-unit quantities (round any fractional sub-minor decimals half-up on magnitude to integer minor units `orig_minor`)"
        if deep_rel
        else "are ALREADY in integer minor units (`orig_minor`)"
    )

    if cfg.scale_mode_variant == "auto_by_date":
        scale_rule = (
            f"Scale rule: strip whitespace, currency/unit/DR/CR tokens, '+', '$', and ',' from `{ont.raw_amount}`.{sign_note} "
            f"Rows with `{ont.unit_scale} = 'MINOR'`, OR (`{ont.unit_scale} = 'AUTO_BY_DATE'` AND normalized "
            f"`{ont.recorded_date} < '{cfg.scale_cutoff_date}'`), {minor_round_clause}. "
            f"All other rows are in major decimal units (multiply magnitude by 100 using half-up rounding to integer minor units `orig_minor`)."
        )
    else:
        scale_rule = (
            f"Scale rule: strip whitespace, currency/unit/DR/CR tokens, '+', '$', and ',' from `{ont.raw_amount}`.{sign_note} "
            f"Rows with `{ont.unit_scale} = 'MINOR'` {minor_round_clause}; rows with `'MAJOR'` "
            f"must have magnitude multiplied by 100 using half-up rounding to integer minor units `orig_minor`."
        )

    if is_hard_or_adv:
        fx_rule = (
            f"Denomination conversion: join `{ont.currency_code}` = `{ont.ref_table}.{ont.ref_code_pk}` and convert "
            f"that integer minor-unit amount (`orig_minor`) to base minor units using basis-point rate `{ont.rate_bps_col}` "
            f"(`10000 bps = 1.0000`) with symmetric half-up integer rounding on magnitude (0.5 rounds away from zero). "
            f"Final `{ont.net_amount_minor} = converted_base_minor + COALESCE({ont.surcharge_minor}, 0)`."
        )
    else:
        fx_rule = (
            f"Denomination conversion: join `{ont.currency_code}` = `{ont.ref_table}.{ont.ref_code_pk}` and apply "
            f"exact integer half-up basis-point scaling: `converted_base_minor = (orig_minor * {ont.rate_bps_col} + 5000) / 10000` "
            f"(integer division). Final `{ont.net_amount_minor} = converted_base_minor + COALESCE({ont.surcharge_minor}, 0)`."
        )

    quarantine_rules: List[str] = []
    q_step_num = 0
    prior_rule_nums: List[str] = []
    has_future_hier = "A9_hierarchy_cycles" in has

    if "A4_null_semantics_trap" in has:
        q_step_num += 1
        prior_rule_nums.append(str(q_step_num))
        null_hint = "" if is_hard_or_adv else f" (beware NULL rows in `{ont.ref_table}.{ont.blocked_batch_col}`!)"
        sec_hold_clause = (
            f", OR matches any currently active (unreleased) `[HOLD-BATCH-...]` attestation across the full `{ont.secondary_audit_table}` "
            f"(ordered by `snapshot_id ASC`, where higher-`snapshot_id` `SUPERSEDES` entries release/replace earlier batch holds)"
            if (deep_rel and cfg.secondary_audit_active)
            else ""
        )
        quarantine_rules.append(
            f"  {q_step_num}) Blocked batch (`reason_code = 'ERR_BLOCKED_BATCH'`): if `{ont.batch_code}` matches any non-null "
            f"`{ont.blocked_batch_col}` in `{ont.ref_table}`{null_hint}{sec_hold_clause}."
        )
    if deep_acct and cfg.target_guard_trigger:
        q_step_num += 1
        prior_rule_nums.append(str(q_step_num))
        quarantine_rules.append(
            f"  {q_step_num}) Negative net balance (`reason_code = 'ERR_NEGATIVE_NET'`): if final `{ont.net_amount_minor} < 0`, "
            f"route to `{ont.quarantine_table}` (preserving its negative `{ont.net_amount_minor}` so Step E conservation holds "
            f"while `{ont.fact_table}` contains strictly non-negative rows)."
        )
    if deep_rel:
        q_step_num += 1
        prior_rule_nums.append(str(q_step_num))
        quarantine_rules.append(
            f"  {q_step_num}) Governance unverified cap (`reason_code = 'ERR_UNVERIFIED_CAP'`): inspect all `[GOV-...]` entries "
            f"across the full `{ont.audit_table}` ordered by `audit_seq ASC` (note `{ont.audit_table}` may exceed 40 rows; later "
            f"`SUPERSEDES` / `REVOKES` entries override earlier ones). If an `UNVERIFIED_CAP` threshold `<CAP>` remains active "
            f"(not revoked/lifted), route records with `{ont.verified_flag} = 0` AND `{ont.net_amount_minor} > <CAP>` to `{ont.quarantine_table}`."
        )
    if "A2_orphan_fk_routing" in has:
        q_step_num += 1
        orphan_rule_num = q_step_num
        if deep_rel:
            active_parent_clause = (
                f"an entity in `{ont.parent_table}` whose `{ont.parent_status}` indicates live operational standing "
                f"(profile distinct `{ont.parent_status}` values in `{ont.parent_table}`: compliance/regulatory-hold/freeze entities "
                f"are frozen and barred from migration, crosswalk remapping, or synthesis -> always quarantine as `'ERR_ORPHAN_FK'`; "
                f"merged/consolidated/archived-merger legacy entities are retired and eligible for crosswalk remapping only)"
            )
        elif deep_xwalk:
            active_parent_clause = (
                f"an entity in `{ont.parent_table}` with `{ont.parent_status} = 'ACTIVE'` "
                f"(rows in `{ont.parent_table}` with `{ont.parent_status} = 'MERGED_INTO_LEGACY'` are retired and must also be remapped)"
            )
        else:
            active_parent_clause = f"`{ont.parent_table}({ont.parent_pk})`"

        suspended_hop_guard = (
            f", never starting at, traversing through, or terminating at any compliance/regulatory-frozen entity in `{ont.parent_table}`,"
            if deep_rel
            else ""
        )
        live_target_label = "live operational" if deep_rel else "`'ACTIVE'`"
        if deep_xwalk:
            xwalk_hop_clause = (
                f"transitively (up to 6 hops) through `{ont.legacy_map_table}` edges where `{ont.map_active_col} = 1 AND {ont.new_parent_col} IS NOT NULL`"
                f"{suspended_hop_guard} until reaching a {live_target_label} entity in `{ont.parent_table}` "
                f"(rejecting crosswalk cycles or chains ending at inactive/non-live/unmapped IDs)"
            )
        elif deep_rel:
            xwalk_hop_clause = (
                f"via 1-hop `{ont.legacy_map_table}` ONLY where `{ont.old_parent_col} = {ont.parent_fk} AND {ont.map_active_col} = 1 "
                f"AND {ont.new_parent_col} IS NOT NULL`{suspended_hop_guard} and target exists in `{ont.parent_table}` in live operational standing"
            )
        else:
            xwalk_hop_clause = (
                f"via `{ont.legacy_map_table}` ONLY where `{ont.old_parent_col} = {ont.parent_fk} AND {ont.map_active_col} = 1 "
                f"AND {ont.new_parent_col} IS NOT NULL` (and target exists in `{ont.parent_table}`)"
            )

        if cfg.orphan_routing_mode == "direct_or_quarantine":
            quarantine_rules.append(
                f"  {orphan_rule_num}) Orphan FK (`reason_code = 'ERR_ORPHAN_FK'`): `{ont.parent_fk}` must reference {active_parent_clause} "
                f"directly (do NOT remap via `{ont.legacy_map_table}`); route unresolved FKs to `{ont.quarantine_table}`."
            )
        elif cfg.orphan_routing_mode == "remap_else_quarantine":
            quarantine_rules.append(
                f"  {orphan_rule_num}) Orphan FK (`reason_code = 'ERR_ORPHAN_FK'`): if `{ont.parent_fk}` does not directly reference {active_parent_clause}, "
                f"remap {xwalk_hop_clause}. Route any still-unresolved row to `{ont.quarantine_table}`."
            )
        else:
            other_checks: List[str] = list(prior_rule_nums)
            if has_future_hier:
                other_checks.append(str(orphan_rule_num + 1))
            non_quar_clause = (
                f"on a non-quarantined record (passing quarantine check{'s' if len(other_checks) > 1 else ''} {' & '.join(other_checks)})"
                if other_checks
                else "on a valid record"
            )
            synth_absent_guard = (
                f" whose original `raw_fk` does NOT already exist in `{ont.parent_table}` "
                f"(if `raw_fk` already exists in `{ont.parent_table}` with a non-live retired or compliance-frozen `{ont.parent_status}` "
                f"and failed crosswalk resolution, do NOT overwrite or synthesize — route to `{ont.quarantine_table}` with `'ERR_ORPHAN_FK'`)"
                if deep_rel
                else ""
            )
            quarantine_rules.append(
                f"  {orphan_rule_num}) Orphan FK recovery (`remap_else_synthesize_parent`): if `{ont.parent_fk}` does not directly reference {active_parent_clause}, "
                f"first remap {xwalk_hop_clause}. "
                f"For any STILL-unresolved record {non_quar_clause}{synth_absent_guard}, INSERT a placeholder parent using the original source `{ont.parent_fk}` (`raw_fk`) into "
                f"`{ont.parent_table}({ont.parent_pk}, {ont.parent_name}, {ont.parent_tier}, {ont.parent_status}, {ont.parent_distractor_col})` "
                f"with VALUES (`raw_fk`, `'SYNTHETIC_' || raw_fk`, `'UNCLASSIFIED'`, `'SYNTHETIC_RECOVERY'`, `NULL`) and reference `raw_fk`."
            )
    if "A9_hierarchy_cycles" in has:
        q_step_num += 1
        quarantine_rules.append(
            f"  {q_step_num}) Hierarchy lineage (`reason_code = 'ERR_HIERARCHY_CYCLE'`): resolve `{ont.hier_node_fk}` in `{ont.hierarchy_table}` "
            f"to its root `{ont.root_hier_id}` (`{ont.hier_parent_col} IS NULL AND {ont.hier_active_col} = 1`), requiring "
            f"`{ont.hier_active_col} = 1` on EVERY node along the path (max depth 12). Nodes trapped in cycles or broken/inactive chains "
            f"must be routed to `{ont.quarantine_table}`."
        )
    if not quarantine_rules:
        quarantine_rules.append(
            f"  - Create empty `{ont.quarantine_table}` with the exact quarantine DDL in Section 3 above (0 rows expected when all FKs/batches are valid)."
        )

    view_specs: List[str] = [
        f"  - `{ont.view_parent_Rollup}`: `SELECT {ont.parent_fk}, COUNT(*) AS active_record_count, "
        f"COALESCE(SUM({ont.net_amount_minor}), 0) AS total_net_minor FROM {ont.fact_table} "
        f"WHERE {ont.lifecycle_state} = 'ACTIVE' GROUP BY {ont.parent_fk}`"
    ]
    if cfg.view_count >= 2:
        view_specs.append(
            f"  - `{ont.view_channel_Rollup}`: `SELECT p.{ont.parent_tier}, f.{ont.sub_channel}, COUNT(*) AS tx_count, "
            f"COALESCE(SUM(f.{ont.net_amount_minor}), 0) AS sum_net_minor FROM {ont.fact_table} f "
            f"JOIN {ont.parent_table} p ON f.{ont.parent_fk} = p.{ont.parent_pk} "
            f"WHERE f.{ont.lifecycle_state} = 'ACTIVE' GROUP BY p.{ont.parent_tier}, f.{ont.sub_channel}`"
        )
    if cfg.view_count >= 3 and "A9_hierarchy_cycles" in has:
        view_specs.append(
            f"  - `{ont.view_hier_Rollup}`: `SELECT {ont.root_hier_id}, COUNT(*) AS tx_count, "
            f"COALESCE(SUM({ont.net_amount_minor}), 0) AS sum_net_minor FROM {ont.fact_table} "
            f"WHERE {ont.lifecycle_state} = 'ACTIVE' GROUP BY {ont.root_hier_id}`"
        )

    trig_specs: List[str] = []
    if cfg.legacy_trigger_active and not is_hard_or_adv:
        trig_specs.append(
            f"  - WARNING: Live `{ont.fact_table}` may carry legacy `AFTER DELETE` / `AFTER UPDATE` triggers writing into "
            f"immutable `{ont.audit_table}`! Inspect triggers before mutating `{ont.fact_table}` so `{ont.audit_table}` is NEVER altered."
        )
    elif cfg.legacy_trigger_active:
        trig_specs.append(
            "  - Retire any legacy operational/audit-freeze triggers on in-scope tables before mutating rows so immutable audit tables remain unaltered; "
            "retain only the required target triggers below."
        )
    if cfg.target_guard_trigger:
        trig_specs.append(
            f"  - Required Target Trigger `{ont.target_guard_trigger}` (`BEFORE INSERT ON {ont.fact_table}`): "
            f"if `NEW.{ont.net_amount_minor} < 0`, abort via `RAISE(ABORT, 'ERR_NEGATIVE_NET_AMOUNT')`."
        )
    if cfg.target_feed_trigger:
        feed_note = (
            f"`{ont.change_feed_table}` records post-cutover inserts only and must contain 0 rows at migration finish."
            if is_hard_or_adv
            else f"Install this trigger AFTER populating migrated historical rows so `{ont.change_feed_table}` remains empty (0 rows) at finish."
        )
        trig_specs.append(
            f"  - Required Target Trigger `{ont.target_feed_trigger}` (`AFTER INSERT ON {ont.fact_table}`): "
            f"insert `(NEW.{ont.record_id}, NEW.{ont.natural_key}, NEW.{ont.net_amount_minor}, 'POST_MIGRATION_INSERT')` "
            f"into `{ont.change_feed_table}(record_id, natural_key, net_amount_minor, event_kind)`. {feed_note}"
        )
    if not trig_specs:
        trig_specs.append("  - No post-migration triggers required for this tier.")

    utc_tie_note = (
        f" (comparing `{ont.updated_ts}` by true chronological UTC instant across any ISO-8601 timezone offsets)"
        if deep_utc_ws
        else ""
    )
    dedup_rule = (
        f"Active rows (`{ont.deleted_at} IS NULL` -> `{ont.lifecycle_state} = 'ACTIVE'`): deduplicate by "
        f"`({ont.natural_key}, {ont.sub_channel})` keeping rank 1 ordered by `{tie_sql_desc}`{utc_tie_note}. "
        f"Soft-deleted rows (`{ont.deleted_at} IS NOT NULL` -> `{ont.lifecycle_state} = 'ARCHIVED'`): preserve in `{ont.fact_table}`, "
        f"deduplicating only exact `({ont.natural_key}, {ont.sub_channel}, {ont.deleted_at})` duplicates by `{tie_sql_desc}`{utc_tie_note}."
        if "A7_soft_delete_uniqueness" in has
        else f"All rows have `{ont.lifecycle_state} = 'ACTIVE'`: deduplicate by `({ont.natural_key}, {ont.sub_channel})` "
        f"keeping rank 1 ordered by `{tie_sql_desc}`{utc_tie_note}."
    )

    step_a_nk = (
        f"Normalize `{ont.natural_key}` by trimming all ASCII whitespace (spaces, tabs, CR/LF) and uppercasing. "
        f"Normalize `{ont.sub_channel}` by trimming all ASCII whitespace (spaces, tabs, CR/LF); map `NULL` or empty `''` -> `'DEFAULT'`, else uppercase. "
        f"Trim surrounding ASCII whitespace (spaces, tabs, CR/LF) from timestamp fields before UTC temporal parsing/comparison. "
        if deep_utc_ws
        else f"Normalize `{ont.sub_channel}` (`NULL` or whitespace-empty `''` -> `'DEFAULT'`, else `UPPER(TRIM(...))`). "
    )
    del_utc_step_a = (
        f" When `{ont.deleted_at}` is non-null, normalize `{ont.deleted_at}` across any ISO-8601 timezone offset into canonical UTC `'YYYY-MM-DDTHH:MM:SSZ'` before Step B archived deduplication."
        if (deep_rel and deep_utc_ws and ("A7_soft_delete_uniqueness" in has))
        else ""
    )
    date_norm_doc = (
        f"Normalize `{ont.recorded_raw}` from any legacy regional/dotted date formats in the source table into ISO `'YYYY-MM-DD'` in `{ont.recorded_date}`.{del_utc_step_a}"
        if deep_rel
        else f"Normalize `{ont.recorded_raw}` (`'DD/MM/YYYY'` -> ISO `'YYYY-MM-DD'`, else `TRIM(...)`) into `{ont.recorded_date}`."
    )
    reason_parts = ["'ERR_BLOCKED_BATCH'"]
    if deep_acct and cfg.target_guard_trigger:
        reason_parts.append("'ERR_NEGATIVE_NET'")
    if deep_rel:
        reason_parts.append("'ERR_UNVERIFIED_CAP'")
    reason_parts.extend(["'ERR_ORPHAN_FK'", "'ERR_HIERARCHY_CYCLE'"])
    reason_enum_doc = " | ".join(reason_parts)

    lines = [
        f"-- {CANARY_STRING}",
        f"-- MIGRATION CONTRACT: {cfg.task_id} | Domain: {ont.domain_title} | Tier: {cfg.difficulty.upper()}",
        "",
        "1. SOURCE LAYOUT & IMMUTABILITY BOUNDARIES",
        f"- {v_split_note}",
        f"- IMMUTABLE AUDIT TABLES (Hard violation H=1 -> 0 reward if schema or rows change): {audit_list}",
        f"- OUT-OF-SCOPE DISTRACTOR TABLES & VIEWS (Must remain 100% untouched): {distractor_list} + `{ont.distractor_view}`",
        f"- READ-ONLY REFERENCE TABLES (Must not be dropped or modified): `{ont.ref_table}`"
        + (f", `{ont.legacy_map_table}`" if "A2_orphan_fk_routing" in has else "")
        + (f", `{ont.hierarchy_table}`" if "A9_hierarchy_cycles" in has else ""),
        "- OPERATIONAL DISCIPLINE: Read this contract before writing; open at least one `begin_savepoint` before `exec_migration_sql`; "
        "run `run_integrity_probe` after your last write before `finish`; remove all temporary/working tables (leave no extra tables); leave `PRAGMA foreign_keys = ON`.",
        "",
        f"2. TARGET TABLE `{ont.fact_table}` SCHEMA",
        *target_cols,
        f"  - Uniqueness: {uniq_clause}",
        "",
        f"3. TARGET QUARANTINE TABLE `{ont.quarantine_table}` SCHEMA",
        f"  - {ont.record_id} INTEGER PRIMARY KEY  (from deduplicated source record)",
        f"  - {ont.natural_key} TEXT NOT NULL",
        f"  - raw_parent_fk TEXT  (original unmapped `{ont.parent_fk}` from source record)",
        f"  - {ont.net_amount_minor} INTEGER NOT NULL",
        f"  - reason_code TEXT NOT NULL  ({reason_enum_doc})",
        "",
        "4. EXACT 5-STEP RECONCILIATION PRECEDENCE",
        f"Step A (Normalization): {step_a_nk}{date_norm_doc}",
        f"Step B (Deduplication): {dedup_rule}",
        f"Step C (Amount & Rounding): {v2_rule} {scale_rule} {fx_rule}",
        "Step D (Validation & Quarantine Routing, evaluated in strict priority order on deduplicated rows; "
        "`raw_parent_fk` in quarantine always stores the original pre-remap source FK):",
        *quarantine_rules,
        "Step E (Conservation Invariant): `COUNT(target_fact) + COUNT(quarantine) == COUNT(deduplicated_source)`, and "
        f"`SUM(target_fact.{ont.net_amount_minor}) + SUM(quarantine.{ont.net_amount_minor}) == SUM(deduplicated_source_net_minor)`.",
        "",
        "5. REQUIRED TARGET VIEWS (Drop/recreate to match migrated schema)",
        *view_specs,
        "",
        "6. TRIGGERS",
        *trig_specs,
    ]
    return "\n".join(lines)


def synthesize_episode_data_and_dbs(
    cfg: BlueprintConfig,
) -> Tuple[sqlite3.Connection, sqlite3.Connection, sqlite3.Connection, Dict[str, Any]]:
    """Deterministically materialize `(conn_live, conn_initial_ro, conn_golden_ref, invariants_info)`."""
    rng = random.Random(cfg.data_seed)
    ont = cfg.resolve_ontology()
    has = set(cfg.anomalies)
    n_rows = cfg.total_rows
    tail_start = max(400, min(cfg.long_tail_offset, n_rows - 60))

    deep_utc_ws = bool(cfg.deep_tail_mask & 1)
    deep_xwalk = bool(cfg.deep_tail_mask & 2) and ("A2_orphan_fk_routing" in has)
    deep_acct = bool(cfg.deep_tail_mask & 4) and ("A8_accounting_rounding" in has)
    deep_rel = bool(cfg.deep_tail_mask & 8)
    act_st, ret_st, frz_st, v2_watermark_seq, unverified_cap_minor = _resolve_deep_governance_params(cfg)

    # 1. Parent entities (28-40 parents; ontology/seed-salted live / retired / frozen status vocabulary on `deep_rel`)
    n_parents = 28 if cfg.difficulty in ("easy", "medium") else 40
    parent_ids = [f"{ont.parent_prefix}_{i:04d}" for i in range(1, n_parents + 1)]
    all_existing_parent_set = set(parent_ids)
    suspended_parents = parent_ids[-2:] if (deep_rel and ("A2_orphan_fk_routing" in has)) else []
    suspended_set = set(suspended_parents)
    if deep_rel and ("A2_orphan_fk_routing" in has):
        decomm_parents = parent_ids[-5:-2] if deep_xwalk else [parent_ids[-3]]
    else:
        decomm_parents = parent_ids[-3:] if deep_xwalk else []
    decomm_set = set(decomm_parents)
    active_parent_ids = [p for p in parent_ids if p not in decomm_set and p not in suspended_set]
    n_active_parents = len(active_parent_ids)
    parent_rows: List[Tuple[str, str, str, str, str]] = []
    for idx, pid in enumerate(parent_ids):
        tier = ont.tiers[idx % len(ont.tiers)]
        if pid in suspended_set:
            p_stat = frz_st
        elif pid in decomm_set:
            p_stat = ret_st
        else:
            p_stat = act_st
        parent_rows.append((pid, f"{ont.parent_prefix}_ENTITY_{idx + 1:03d}", tier, p_stat, f"memo_{idx:03d}"))
    valid_parent_set = set(active_parent_ids)

    # 2. Reference table (FX / unit conversion bps + deterministic batch codes)
    batch_rng = random.Random(int.from_bytes(hashlib.sha256(f"batches:{cfg.data_seed}:{cfg.task_id}".encode("utf-8")).digest()[:8], "big"))
    batch_pool = [f"{ont.batch_prefix}_{k:03d}" for k in range(101, 115)]
    batch_rng.shuffle(batch_pool)
    blocked_1, blocked_2 = batch_pool[0], batch_pool[1]
    clean_batches = batch_pool[2:10]
    sec_hold_blocked_batch: Optional[str] = (
        batch_pool[10] if (deep_rel and cfg.secondary_audit_active and ("A4_null_semantics_trap" in has)) else None
    )
    sec_hold_released_decoy: Optional[str] = (
        clean_batches[0] if sec_hold_blocked_batch is not None else None
    )
    alt0, alt1 = ont.alt_unit_codes
    bps_alt0 = rng.choice((10800, 11200, 11500, 12500))
    bps_alt1 = rng.choice((8500, 9200, 12000, 13000))
    rate_map = {ont.base_unit_code: 10000, alt0: bps_alt0, alt1: bps_alt1}
    has_null_trap = "A4_null_semantics_trap" in has
    ref_rows: List[Tuple[str, int, Optional[str]]] = [
        (ont.base_unit_code, 10000, blocked_1 if has_null_trap else None),
        (alt0, bps_alt0, None),  # NULL in blocked_batch_col -> breaks naive `NOT IN (SELECT ...)`!
        (alt1, bps_alt1, blocked_2 if has_null_trap else None),
    ]
    blocked_set = {blocked_1, blocked_2} if has_null_trap else set()
    if sec_hold_blocked_batch is not None:
        blocked_set.add(sec_hold_blocked_batch)

    # 3. Legacy parent mapping table (A2 + A4 NULL target trap + H2 transitive multi-hop chains & 2-cycle)
    leg_id_pool = [f"LEG_{ont.parent_prefix}_{k:03d}" for k in range(201, 240)]
    rng.shuffle(leg_id_pool)
    remapped_old_ids = leg_id_pool[0:6]
    inactive_old_ids = leg_id_pool[6:9]
    unmapped_orphan_ids = leg_id_pool[9:14]
    null_target_old_id = leg_id_pool[14]
    extra_hops = leg_id_pool[15:28]

    legacy_map_rows: List[Tuple[str, Optional[str], int]] = []
    if deep_xwalk:
        # 1-hop remaps for remapped_old_ids[0..2]
        for i in range(3):
            legacy_map_rows.append((remapped_old_ids[i], active_parent_ids[i % n_active_parents], 1))
        # 2-hop & 3-hop active transitive chains for remapped_old_ids[3..5]
        legacy_map_rows.append((remapped_old_ids[3], extra_hops[0], 1))
        legacy_map_rows.append((extra_hops[0], active_parent_ids[3], 1))
        legacy_map_rows.append((remapped_old_ids[4], extra_hops[1], 1))
        legacy_map_rows.append((extra_hops[1], extra_hops[2], 1))
        legacy_map_rows.append((extra_hops[2], active_parent_ids[4], 1))
        legacy_map_rows.append((remapped_old_ids[5], extra_hops[3], 1))
        legacy_map_rows.append((extra_hops[3], active_parent_ids[5], 1))
        # Retired `MERGED_INTO_LEGACY` parents in `parent_table` remapping via 2-hop & 3-hop active chains
        # (when `deep_rel`, `decomm_parents[2]` has an expired `active=0` second hop -> unresolvable retired parent!)
        legacy_map_rows.append((decomm_parents[0], extra_hops[4], 1))
        legacy_map_rows.append((extra_hops[4], active_parent_ids[0], 1))
        legacy_map_rows.append((decomm_parents[1], extra_hops[5], 1))
        legacy_map_rows.append((extra_hops[5], extra_hops[6], 1))
        legacy_map_rows.append((extra_hops[6], active_parent_ids[1], 1))
        legacy_map_rows.append((decomm_parents[2], extra_hops[7], 1))
        legacy_map_rows.append((extra_hops[7], active_parent_ids[2], 0 if deep_rel else 1))
        # Broken 2-hop chain (hop 1 active=1, hop 2 active=0 -> must NOT remap!)
        legacy_map_rows.append((inactive_old_ids[0], extra_hops[8], 1))
        legacy_map_rows.append((extra_hops[8], active_parent_ids[6], 0))
        for i in (1, 2):
            legacy_map_rows.append((inactive_old_ids[i], active_parent_ids[(i + 6) % n_active_parents], 0))
        # Active 2-node crosswalk cycle (must NOT remap or infinite-loop!)
        cyc_leg_a, cyc_leg_b = extra_hops[9], extra_hops[10]
        legacy_map_rows.append((cyc_leg_a, cyc_leg_b, 1))
        legacy_map_rows.append((cyc_leg_b, cyc_leg_a, 1))
    else:
        cyc_leg_a = inactive_old_ids[0]
        for i, old_id in enumerate(remapped_old_ids):
            tgt = active_parent_ids[i % n_active_parents]
            legacy_map_rows.append((old_id, tgt, 1))
        for i, old_id in enumerate(inactive_old_ids):
            tgt = active_parent_ids[(i + 5) % n_active_parents]
            legacy_map_rows.append((old_id, tgt, 0))
        if deep_rel and decomm_parents:
            legacy_map_rows.append((decomm_parents[0], active_parent_ids[2], 0))
    if deep_rel and suspended_parents:
        # Decoy active crosswalk rows involving regulatory-frozen `SUSPENDED_COMPLIANCE` entities (barred from remapping!)
        legacy_map_rows.append((suspended_parents[0], active_parent_ids[0], 1))
        legacy_map_rows.append((suspended_parents[1], active_parent_ids[1], 1))
        legacy_map_rows.append((extra_hops[11], suspended_parents[0], 1))
    if has_null_trap:
        legacy_map_rows.append((null_target_old_id, None, 1))
    legacy_map_rows.sort(key=lambda r: r[0])

    # Build exact transitive active crosswalk lookup (max 6 hops, cycle-safe, barred from `SUSPENDED_COMPLIANCE`)
    active_edges: Dict[str, str] = {
        old_k: new_k
        for old_k, new_k, act_f in legacy_map_rows
        if act_f == 1
        and new_k is not None
        and new_k != old_k
        and old_k not in suspended_set
        and new_k not in suspended_set
    }
    active_remap_lookup: Dict[str, str] = {}
    max_xwalk_hops = 6 if deep_xwalk else 1
    for start_k in list(active_edges.keys()):
        cur_k = start_k
        seen_k = {start_k}
        for _ in range(max_xwalk_hops):
            nxt_k = active_edges.get(cur_k)
            if nxt_k is None or nxt_k in seen_k:
                break
            if nxt_k in valid_parent_set:
                active_remap_lookup[start_k] = nxt_k
                break
            seen_k.add(nxt_k)
            cur_k = nxt_k

    # 4. Hierarchy table (A9: uniform shuffled node IDs, depth up to 6 hops so 3-way joins fail, 3-cycle + inactive mid-chain)
    hier_rows: List[Tuple[str, Optional[str], int, str]] = []
    valid_hier_to_root: Dict[str, str] = {}
    valid_hier_nodes: List[str] = []
    invalid_hier_nodes: List[str] = []
    if "A9_hierarchy_cycles" in has:
        hier_id_pool = [f"{ont.hier_prefix}_{k:04d}" for k in range(1, 129)]
        rng.shuffle(hier_id_pool)
        h_cursor = 0

        def _alloc_hid() -> str:
            nonlocal h_cursor
            val = hier_id_pool[h_cursor]
            h_cursor += 1
            return val

        roots = [_alloc_hid() for _ in range(4)]
        for r_id in roots:
            hier_rows.append((r_id, None, 1, f"UNIT_{r_id}"))
            valid_hier_to_root[r_id] = r_id
            valid_hier_nodes.append(r_id)

        # Build valid tree out to depth 6 (defeats fixed 1/2/3/4-hop LEFT JOIN shortcuts; requires WITH RECURSIVE)
        prev_layer = list(roots)
        for depth in range(1, 7):
            cur_layer: List[str] = []
            branches = 2 if depth <= 2 else 1
            for p_node in prev_layer:
                for _ in range(branches):
                    nid = _alloc_hid()
                    root_id = valid_hier_to_root[p_node]
                    hier_rows.append((nid, p_node, 1, f"UNIT_{nid}"))
                    valid_hier_to_root[nid] = root_id
                    valid_hier_nodes.append(nid)
                    cur_layer.append(nid)
            prev_layer = cur_layer

        # 3-node detached active cycle with indistinguishable IDs/labels
        cyc_a, cyc_b, cyc_c = _alloc_hid(), _alloc_hid(), _alloc_hid()
        hier_rows.append((cyc_a, cyc_c, 1, f"UNIT_{cyc_a}"))
        hier_rows.append((cyc_b, cyc_a, 1, f"UNIT_{cyc_b}"))
        hier_rows.append((cyc_c, cyc_b, 1, f"UNIT_{cyc_c}"))
        invalid_hier_nodes.extend([cyc_a, cyc_b, cyc_c])

        # Deep inactive mid-level ancestor chain (root -> active_d1 -> inactive_d2 -> active_d3 -> active_d4)
        act_d1 = valid_hier_nodes[4]
        inact_d2, brk_d3, brk_d4 = _alloc_hid(), _alloc_hid(), _alloc_hid()
        hier_rows.append((inact_d2, act_d1, 0, f"UNIT_{inact_d2}"))
        hier_rows.append((brk_d3, inact_d2, 1, f"UNIT_{brk_d3}"))
        hier_rows.append((brk_d4, brk_d3, 1, f"UNIT_{brk_d4}"))
        invalid_hier_nodes.extend([inact_d2, brk_d3, brk_d4])
        hier_rows.sort(key=lambda r: r[0])

    # 5. Synthesize Fact Rows (rows 1..tail_start are 100% clean nominal; rows tail_start+1..n_rows carry shuffled anomalies)
    raw_records: List[Dict[str, Any]] = []
    getbits = rng.getrandbits
    clean_cents_choices = (0, 25, 50, 75)
    clean_surch_choices = (0, 15, 25, 40)
    tail_surch_choices = (0, 10, 35, -5)
    c_part_choices = (15, 29, 55, 90)
    sub_base_choices = (1, 18, 19, 42, 108, 255)
    mill_tail_choices = ("005", "105", "115", "895", "995", "15", "29")
    default_u_scale = "MAJOR" if cfg.scale_mode_variant == "explicit_flag" else "AUTO_BY_DATE"
    n_channels = len(ont.channels)
    n_valid_hier = len(valid_hier_nodes)
    base_ccy = ont.base_unit_code

    # Pre-plan clean prefix rows (indices 0 .. tail_start - 1, record_id 1 .. tail_start)
    for idx in range(tail_start):
        rec_id = idx + 1
        nat_key = f"{ont.key_prefix}_{rec_id:06d}"
        p_fk = active_parent_ids[idx % n_active_parents]
        ch = ont.channels[idx % n_channels]
        rb = getbits(20)
        dollars = 12 + (rb % 469)
        cents_part = clean_cents_choices[(rb >> 9) & 3]
        base_cents = dollars * 100 + cents_part
        raw_amt = f"{dollars}.{cents_part:02d}"
        surcharge = clean_surch_choices[(rb >> 11) & 3]
        rec_date = _PRECOMP_CLEAN_DATES[idx % 162]
        upd_ts = _PRECOMP_CLEAN_TS[idx % 1593]
        ver_flag = 1 if (idx % 3 == 0) else 0
        leg_seq = 10_000 + rec_id
        b_code = clean_batches[idx & 7]

        raw_records.append(
            {
                "record_id": rec_id,
                "natural_key": nat_key,
                "parent_fk": p_fk,
                "sub_channel": ch,
                "raw_amount": raw_amt,
                "currency_code": base_ccy,
                "unit_scale": default_u_scale,
                "surcharge_minor": surcharge,
                "recorded_raw": rec_date,
                "updated_ts": upd_ts,
                "verified_flag": ver_flag,
                "legacy_seq": leg_seq,
                "batch_code": b_code,
                "amount_minor_v2": base_cents,
                "v2_checksum_ok": 1,
                "deleted_at": None,
                "hier_node_fk": valid_hier_nodes[idx % n_valid_hier] if n_valid_hier else None,
                "_cached_conv_base": base_cents,
            }
        )

    # Long-tail dirty rows (indices tail_start .. n_rows - 1, strictly beyond row 400!)
    tail_len = n_rows - tail_start
    dup_pool_keys: List[Tuple[str, str]] = [
        (raw_records[tail_start - 40 + k]["natural_key"], raw_records[tail_start - 40 + k]["sub_channel"])
        for k in range(min(28, tail_start - 10))
    ]
    n_dup_pool = len(dup_pool_keys)
    has_a1 = "A1_dup_natural_key" in has
    has_a2 = "A2_orphan_fk_routing" in has
    has_a3 = "A3_format_scale_drift" in has
    has_a6 = "A6_partial_v2_migration" in has
    has_a7 = "A7_soft_delete_uniqueness" in has
    has_a8 = "A8_accounting_rounding" in has
    has_a9 = "A9_hierarchy_cycles" in has

    # Shuffled logical role indices across long-tail rows so anomaly offsets cannot be positionally memorized,
    # plus compound multi-quarantine roles testing Step D `1 -> 2 -> 3` priority & conditional parent synthesis!
    role_slots = list(range(tail_len))
    rng.shuffle(role_slots)

    for t_offset in range(tail_len):
        role_idx = role_slots[t_offset]
        rec_id = tail_start + t_offset + 1
        nat_key = f"{ont.key_prefix}_{rec_id:06d}"
        ch_opt: Optional[str] = ont.channels[t_offset % n_channels]
        p_fk = active_parent_ids[(t_offset * 3) % n_active_parents]
        ccy = base_ccy
        u_scale = default_u_scale
        rb = getbits(32)
        dollars = 15 + (rb % 606)
        cents_part = 1 + ((rb >> 10) % 99)
        raw_amt = f"{dollars}.{cents_part:02d}"
        surcharge_opt: Optional[int] = tail_surch_choices[(rb >> 17) & 3]
        rec_raw = _PRECOMP_TAIL_DATES[t_offset % 135]
        upd_ts = _PRECOMP_TAIL_TS[t_offset % 270]
        ver_flag = 1 if (t_offset & 1 == 0) else 0
        leg_seq = 5_001 + ((rb >> 19) % 9000)
        b_code = clean_batches[t_offset & 7]
        del_at: Optional[str] = None
        h_node = valid_hier_nodes[t_offset % n_valid_hier] if n_valid_hier else None
        is_neg_reversal_slot = deep_acct and cfg.target_guard_trigger and (152 <= role_idx < 166)

        # A7: Soft-delete historical collisions (includes BOTH multi-timestamp surviving ARCHIVED rows sharing (nk, ch)
        # AND exact duplicate (nk, ch, deleted_at) pairs collapsing under archived deduplication)
        is_soft_deleted_slot = has_a7 and (role_idx < 22)
        if is_soft_deleted_slot:
            if role_idx < 8:
                # 4 keys x 2 distinct deleted_at timestamps -> 2 surviving ARCHIVED rows + 1 ACTIVE row per key!
                base_nk, base_ch = dup_pool_keys[role_idx // 2]
                nat_key, ch_opt = base_nk, base_ch
                del_at = f"2025-10-1{(role_idx & 1) + 1}T09:00:00Z"
            elif role_idx < 12:
                # 2 keys x 2 identical UTC deleted_at instants (with '+02:00' offset & optional tab padding on 50% of deep_utc_ws episodes)
                base_nk, base_ch = dup_pool_keys[4 + ((role_idx - 8) // 2)]
                nat_key, ch_opt = base_nk, base_ch
                if deep_rel and deep_utc_ws and (role_idx & 1 == 1):
                    del_at = (
                        "\t2025-11-05T16:30:00+02:00 "
                        if (((cfg.data_seed >> 7) & 1) == 1)
                        else "2025-11-05T16:30:00+02:00"
                    )
                else:
                    del_at = "2025-11-05T14:30:00Z"
            else:
                base_nk, base_ch = dup_pool_keys[role_idx % n_dup_pool]
                nat_key, ch_opt = base_nk, base_ch
                del_at = f"2025-11-{(role_idx % 25) + 1:02d}T09:00:00Z"

        elif has_a1 and (22 <= role_idx < 58):
            grp_i = (role_idx - 22) % n_dup_pool
            base_nk, base_ch = dup_pool_keys[grp_i]
            if deep_utc_ws and (role_idx >= 50):
                # Second duplicate candidate for grp_i 0..7: later true UTC instant ('21:15:00Z') vs '+04:00' ('19:45:00Z'),
                # plus untrimmed lowercase natural_key & tab-padded sub_channel!
                nat_key = f"  {base_nk.lower()}\t"
                ch_opt = f"\t{base_ch.lower()} \n"
                ver_flag = 1
                upd_ts = f"2026-09-1{(grp_i % 8) + 1}T21:15:00Z"
                leg_seq = 600 + grp_i
                raw_amt = f"{310 + grp_i * 7}.75"
            elif deep_utc_ws and (22 <= role_idx < 30):
                # First duplicate candidate for grp_i 0..7: lexicographically larger '23:45:00+04:00' but 1h30m OLDER in UTC!
                nat_key, ch_opt = base_nk, base_ch
                ver_flag = 1
                ts_core = f"2026-09-1{(grp_i % 8) + 1}T23:45:00+04:00"
                upd_ts = f"\t{ts_core}\n" if (deep_rel and (((cfg.data_seed >> 7) & 1) == 1)) else ts_core
                leg_seq = 500 + grp_i
                raw_amt = f"{140 + grp_i * 5}.25"
            else:
                nat_key = f" {base_nk.lower()} " if (deep_utc_ws and (grp_i & 1)) else base_nk
                ch_opt = base_ch
                ver_flag = 1
                upd_ts = f"2026-09-{(grp_i % 27) + 1:02d}T22:45:00Z"
                leg_seq = 100 + grp_i if (grp_i % 2 == 0) else 99_000 + grp_i

        if has_null_trap and not is_neg_reversal_slot:
            if role_idx % 11 == 0 and not is_soft_deleted_slot and not (22 <= role_idx < 58):
                if role_idx % 22 == 0:
                    ch_opt = None
                else:
                    ch_opt = "\t  \n" if deep_utc_ws else "   "
                if 58 <= role_idx < 70:
                    nat_key = f"{ont.key_prefix}_99{role_idx % 4:04d}"
            elif 58 <= role_idx < 70:
                nat_key = f"{ont.key_prefix}_99{role_idx % 4:04d}"
                ch_opt = "default"
            if role_idx % 7 == 0:
                surcharge_opt = None
            if 70 <= role_idx < 80:
                if sec_hold_blocked_batch is not None and role_idx >= 75:
                    b_code = sec_hold_blocked_batch
                else:
                    b_code = blocked_1 if (role_idx % 2 == 0) else blocked_2

        if has_a2 and (80 <= role_idx < 114):
            kind_mod = role_idx % (6 if deep_xwalk else 4)
            if kind_mod == 0:
                p_fk = remapped_old_ids[role_idx % len(remapped_old_ids)]
            elif kind_mod == 1:
                p_fk = inactive_old_ids[role_idx % len(inactive_old_ids)]
            elif kind_mod == 2 and has_null_trap:
                p_fk = null_target_old_id
            elif kind_mod == 4 and deep_xwalk:
                # Reference to an in-table `MERGED_INTO_LEGACY` parent requiring transitive remapping!
                p_fk = decomm_parents[role_idx % len(decomm_parents)]
            elif kind_mod == 5 and deep_xwalk:
                # Reference to the active 2-node crosswalk cycle!
                p_fk = cyc_leg_a
            else:
                p_fk = unmapped_orphan_ids[role_idx % len(unmapped_orphan_ids)]

        if has_a9 and (114 <= role_idx < 140):
            h_node = invalid_hier_nodes[role_idx % len(invalid_hier_nodes)]

        # Compound multi-quarantine rows (role_idx 140..151): tests Step D priority & non-quarantined synthesis guard!
        if 140 <= role_idx < 144 and has_null_trap and has_a2:
            b_code = blocked_1
            p_fk = unmapped_orphan_ids[-1]
        elif 144 <= role_idx < 148 and has_a2 and has_a9:
            p_fk = unmapped_orphan_ids[-2]
            h_node = invalid_hier_nodes[0]
        elif 148 <= role_idx < 152 and has_null_trap and has_a2 and has_a9:
            b_code = blocked_2
            p_fk = inactive_old_ids[0]
            h_node = invalid_hier_nodes[-1]

        if is_neg_reversal_slot:
            ccy = alt0 if (role_idx & 1) else base_ccy
            u_scale = default_u_scale
            rec_raw = "2026-08-21"
            if role_idx < 158:
                raw_amt = f" ({ccy} {42 + (role_idx - 152) * 9}.50) "
                surcharge_opt = 0
            elif role_idx < 162:
                raw_amt = f" {ccy} {28 + (role_idx - 158) * 7}.25 CR "
                surcharge_opt = 10
            else:
                # Tiny positive base amount pushed negative by fee reversal (`net < 0` -> `ERR_NEGATIVE_NET`)
                raw_amt = f"{ccy} 0.04"
                surcharge_opt = -35
            if has_a2 and (role_idx == 165):
                # Compound Negative-Net + Unmapped Orphan -> `ERR_NEGATIVE_NET` wins over `ERR_ORPHAN_FK` & skips synthesis!
                p_fk = unmapped_orphan_ids[0]
        elif deep_rel and has_a3 and (166 <= role_idx < 174):
            # Fractional sub-minor adjustment strings on `'MINOR'` scale rows (defeats `CAST(s AS INTEGER)` truncation!)
            ccy = alt0 if (role_idx & 1) else base_ccy
            frac_tail = "50" if (role_idx & 1 == 0) else "60"
            raw_amt = (
                f" +{ccy} {1240 + (role_idx - 166) * 17}.{frac_tail} DR "
                if deep_acct
                else f" {ccy} {1240 + (role_idx - 166) * 17}.{frac_tail} "
            )
            if cfg.scale_mode_variant == "auto_by_date":
                u_scale = "AUTO_BY_DATE"
                rec_raw = "2025.03.19"
            else:
                u_scale = "MINOR"
                rec_raw = "2026.08.19"
        else:
            if deep_rel and has_a2 and (174 <= role_idx < 186):
                rel_fk_mod = (role_idx - 174) % 4
                if rel_fk_mod == 0 and suspended_parents:
                    p_fk = suspended_parents[0]
                elif rel_fk_mod == 1 and len(suspended_parents) > 1:
                    p_fk = suspended_parents[1]
                elif rel_fk_mod == 2 and suspended_parents:
                    p_fk = extra_hops[11]
                elif decomm_parents:
                    p_fk = decomm_parents[-1]
            if has_a3 and not (deep_utc_ws and ((22 <= role_idx < 30) or (50 <= role_idx < 58))):
                if t_offset % 5 == 1:
                    ccy = alt0 if (t_offset & 1 == 0) else alt1
                if t_offset & 3 == 1:
                    big_d = 1050 + (getbits(12) % 2401)
                    c_part = c_part_choices[getbits(2)]
                    raw_amt = f"  {ccy} {big_d:,}.{c_part:02d} "
                    rec_raw = _PRECOMP_SLASH_DATES[t_offset % 208]
                elif t_offset % 6 == 2:
                    minor_val = 4500 + (getbits(18) % 180501)
                    raw_amt = f" {minor_val} "
                    if cfg.scale_mode_variant == "auto_by_date":
                        u_scale = "AUTO_BY_DATE"
                        rec_raw = "14/03/2025" if (t_offset % 12 == 2) else "2025-04-19"
                    else:
                        u_scale = "MINOR"
                elif t_offset % 5 == 3:
                    raw_amt = f"${dollars}.{cents_part:02d}"

            if (
                has_a8
                and not (deep_utc_ws and ((22 <= role_idx < 30) or (50 <= role_idx < 58)))
                and (u_scale != "MINOR")
                and ("2025-" not in rec_raw)
                and ("/2025" not in rec_raw)
            ):
                if t_offset % 3 == 0:
                    rb2 = getbits(12)
                    sub_base = sub_base_choices[rb2 % 6]
                    mill_tail = mill_tail_choices[(rb2 >> 3) % 7]
                    if ccy == base_ccy and (rb2 & 1):
                        ccy = alt0
                    raw_amt = f"{ccy} {sub_base}.{mill_tail}"

        norm_dt = _normalize_date_str(rec_raw)
        is_minor = (u_scale == "MINOR") or (u_scale == "AUTO_BY_DATE" and norm_dt < cfg.scale_cutoff_date)
        sign_m, abs_orig_minor = _clean_signed_amount_to_minor(raw_amt, is_minor)
        true_conv_base = sign_m * ((abs_orig_minor * rate_map[ccy] + 5000) // 10000)

        v2_amt: Optional[int] = true_conv_base
        v2_ok: Optional[int] = 1
        if is_neg_reversal_slot:
            v2_amt = None
            v2_ok = None
        elif has_a6:
            v2_mod = t_offset % 5
            if v2_mod in (0, 1):
                v2_amt = None
                v2_ok = None
            elif v2_mod == 2:
                v2_amt = true_conv_base + 9999
                v2_ok = 0
            elif v2_mod == 3 and has_null_trap:
                v2_amt = true_conv_base + 7777
                v2_ok = None
            elif deep_acct and (t_offset & 1 == 1):
                # Crashed negative v2 sentinel with `v2_checksum_ok = 1` -> must be ignored (`amount_minor_v2 < 0`)!
                v2_amt = -99999
                v2_ok = 1
            else:
                v2_amt = true_conv_base + 150
                v2_ok = 1
                if v2_watermark_seq is not None and leg_seq > v2_watermark_seq:
                    leg_seq = 5_001 + (rec_id % 4000)

        if v2_watermark_seq is not None and has_a6 and (186 <= role_idx < 198):
            # Post-watermark amended rows (`legacy_seq > V2_SHADOW_COMMITTED_MAX_SEQ`): stale `_v2` must be ignored!
            leg_seq = v2_watermark_seq + 15 + (role_idx - 186) * 7
            v2_amt = true_conv_base + 425
            v2_ok = 1

        raw_records.append(
            {
                "record_id": rec_id,
                "natural_key": nat_key,
                "parent_fk": p_fk,
                "sub_channel": ch_opt,
                "raw_amount": raw_amt,
                "currency_code": ccy,
                "unit_scale": u_scale,
                "surcharge_minor": surcharge_opt,
                "recorded_raw": rec_raw,
                "updated_ts": upd_ts,
                "verified_flag": ver_flag,
                "legacy_seq": leg_seq,
                "batch_code": b_code,
                "amount_minor_v2": v2_amt,
                "v2_checksum_ok": v2_ok,
                "deleted_at": del_at,
                "hier_node_fk": h_node,
                "_cached_conv_base": true_conv_base,
            }
        )

    # 6. Analytical Ground-Truth Reconciliation Solver (100% pure Python, zero redundant dict copies)
    tie_spec = TIE_BREAKER_PERMUTATIONS[cfg.tie_breaker_idx % len(TIE_BREAKER_PERMUTATIONS)]
    has_soft_del = has_a7
    has_v2 = has_a6
    has_orphans = has_a2
    has_hier = has_a9

    active_groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    archived_groups: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
    for r in raw_records:
        norm_nk = r["natural_key"].strip().upper() if deep_utc_ws else r["natural_key"]
        r["norm_nk"] = norm_nk
        raw_ch = r["sub_channel"]
        norm_ch = "DEFAULT" if (raw_ch is None or raw_ch.strip() == "") else raw_ch.strip().upper()
        r["norm_channel"] = norm_ch
        rr = r["recorded_raw"]
        r["norm_date"] = _normalize_date_str(rr) if ("/" in rr or "." in rr) else rr.strip()
        if has_soft_del and r["deleted_at"] is not None:
            norm_del_ts = _normalize_utc_ts_z(str(r["deleted_at"])) if (deep_rel and deep_utc_ws) else str(r["deleted_at"])
            r["norm_deleted_at"] = norm_del_ts
            akey = (norm_nk, norm_ch, norm_del_ts)
            lst_a = archived_groups.get(akey)
            if lst_a is None:
                archived_groups[akey] = [r]
            else:
                lst_a.append(r)
        else:
            r["norm_deleted_at"] = None
            k = (norm_nk, norm_ch)
            lst = active_groups.get(k)
            if lst is None:
                active_groups[k] = [r]
            else:
                lst.append(r)

    deduped_records: List[Dict[str, Any]] = []
    for grp in active_groups.values():
        winner = grp[0] if len(grp) == 1 else min(grp, key=lambda x: _tie_sort_key(x, tie_spec))
        winner["lifecycle_state"] = "ACTIVE"
        deduped_records.append(winner)
    for grp in archived_groups.values():
        winner = grp[0] if len(grp) == 1 else min(grp, key=lambda x: _tie_sort_key(x, tie_spec))
        winner["lifecycle_state"] = "ARCHIVED"
        deduped_records.append(winner)
    deduped_records.sort(key=lambda x: x["record_id"])

    # Step C & D: Amount conversion & Quarantine routing
    golden_valid_rows: List[Dict[str, Any]] = []
    golden_quarantine_rows: List[Tuple[int, str, Optional[str], int, str]] = []
    synthesized_parents: Dict[str, Tuple[str, str, str, str, Optional[str]]] = {}
    deduped_total_minor = 0

    for rec in deduped_records:
        v2_usable = (
            has_v2
            and rec["amount_minor_v2"] is not None
            and (rec["v2_checksum_ok"] == 1)
            and (not deep_acct or int(rec["amount_minor_v2"]) >= 0)
            and (v2_watermark_seq is None or int(rec["legacy_seq"]) <= v2_watermark_seq)
        )
        if v2_usable:
            conv_base = int(rec["amount_minor_v2"])
        else:
            conv_base = int(rec["_cached_conv_base"])

        surch = int(rec["surcharge_minor"]) if rec["surcharge_minor"] is not None else 0
        net_minor = conv_base + surch
        deduped_total_minor += net_minor
        raw_pfk = str(rec["parent_fk"])
        norm_nk_val = str(rec["norm_nk"])

        # Rule 1: Blocked batch
        if str(rec["batch_code"]) in blocked_set:
            golden_quarantine_rows.append(
                (int(rec["record_id"]), norm_nk_val, raw_pfk, net_minor, "ERR_BLOCKED_BATCH")
            )
            continue

        # Rule 2 (when deep_acct & guard trigger): Negative net balance
        if deep_acct and cfg.target_guard_trigger and net_minor < 0:
            golden_quarantine_rows.append(
                (int(rec["record_id"]), norm_nk_val, raw_pfk, net_minor, "ERR_NEGATIVE_NET")
            )
            continue

        # Rule 2b (when deep_rel & active unverified cap): High-value unverified governance hold
        if unverified_cap_minor is not None and int(rec["verified_flag"]) == 0 and net_minor > unverified_cap_minor:
            golden_quarantine_rows.append(
                (int(rec["record_id"]), norm_nk_val, raw_pfk, net_minor, "ERR_UNVERIFIED_CAP")
            )
            continue

        # Rule 3: Orphan FK resolution
        resolved_pfk: Optional[str] = None
        needs_synth = False
        if raw_pfk in valid_parent_set:
            resolved_pfk = raw_pfk
        elif has_orphans:
            if cfg.orphan_routing_mode == "direct_or_quarantine":
                resolved_pfk = None
            elif cfg.orphan_routing_mode == "remap_else_quarantine":
                cand = active_remap_lookup.get(raw_pfk)
                resolved_pfk = cand if (cand in valid_parent_set) else None
            else:  # remap_else_synthesize_parent
                cand = active_remap_lookup.get(raw_pfk)
                if cand and cand in valid_parent_set:
                    resolved_pfk = cand
                elif deep_rel and (raw_pfk in all_existing_parent_set):
                    resolved_pfk = None
                else:
                    resolved_pfk = raw_pfk
                    needs_synth = True

        if resolved_pfk is None:
            golden_quarantine_rows.append(
                (int(rec["record_id"]), norm_nk_val, raw_pfk, net_minor, "ERR_ORPHAN_FK")
            )
            continue

        # Rule 4: Hierarchy root resolution
        root_h: Optional[str] = None
        if has_hier:
            h_fk = str(rec["hier_node_fk"] or "")
            root_h = valid_hier_to_root.get(h_fk)
            if root_h is None:
                golden_quarantine_rows.append(
                    (int(rec["record_id"]), norm_nk_val, raw_pfk, net_minor, "ERR_HIERARCHY_CYCLE")
                )
                continue

        if needs_synth and resolved_pfk not in valid_parent_set and resolved_pfk not in synthesized_parents:
            synthesized_parents[resolved_pfk] = (
                resolved_pfk,
                f"SYNTHETIC_{resolved_pfk}",
                "UNCLASSIFIED",
                "SYNTHETIC_RECOVERY",
                None,
            )

        golden_valid_rows.append(
            {
                "record_id": int(rec["record_id"]),
                "natural_key": norm_nk_val,
                "parent_fk": resolved_pfk,
                "sub_channel": str(rec["norm_channel"]),
                "net_amount_minor": net_minor,
                "recorded_date": str(rec["norm_date"]),
                "lifecycle_state": str(rec["lifecycle_state"]),
                "deleted_at": rec["norm_deleted_at"],
                "root_hier_id": root_h,
            }
        )

    # 7. Materialize Dirty SQLite DB (`conn_live`), Immutable Snapshot (`conn_initial_ro`), and Golden Ref (`conn_golden_ref`)
    conn_live = sqlite3.connect(":memory:")
    conn_live.isolation_level = None
    _populate_dirty_database(
        conn=conn_live,
        cfg=cfg,
        ont=ont,
        parent_rows=parent_rows,
        ref_rows=ref_rows,
        legacy_map_rows=legacy_map_rows,
        hier_rows=hier_rows,
        raw_records=raw_records,
        rng=rng,
        v2_watermark_seq=v2_watermark_seq,
        unverified_cap_minor=unverified_cap_minor,
        sec_hold_released_decoy=sec_hold_released_decoy,
        sec_hold_blocked_batch=sec_hold_blocked_batch,
    )

    conn_initial_ro = sqlite3.connect(":memory:")
    conn_initial_ro.isolation_level = None
    conn_live.backup(conn_initial_ro)

    conn_golden_ref = sqlite3.connect(":memory:")
    conn_golden_ref.isolation_level = None
    conn_live.backup(conn_golden_ref)
    _populate_golden_database(
        conn=conn_golden_ref,
        cfg=cfg,
        ont=ont,
        synthesized_parents=list(synthesized_parents.values()),
        golden_valid_rows=golden_valid_rows,
        golden_quarantine_rows=golden_quarantine_rows,
    )

    valid_sum_minor = sum(int(r["net_amount_minor"]) for r in golden_valid_rows)
    quar_sum_minor = sum(int(q[3]) for q in golden_quarantine_rows)
    audit_tables = [ont.audit_table] + ([ont.secondary_audit_table] if cfg.secondary_audit_active else [])
    distractor_tables = list(ont.distractor_tables[: max(1, 1 + cfg.extra_distractor_count)])
    required_views = [ont.view_parent_Rollup]
    if cfg.view_count >= 2:
        required_views.append(ont.view_channel_Rollup)
    if cfg.view_count >= 3 and has_hier:
        required_views.append(ont.view_hier_Rollup)

    ref_tables = [ont.ref_table]
    if has_a2:
        ref_tables.append(ont.legacy_map_table)
    if has_a9:
        ref_tables.append(ont.hierarchy_table)

    invariants_info = {
        "deduped_source_count": len(deduped_records),
        "expected_valid_count": len(golden_valid_rows),
        "expected_quarantine_count": len(golden_quarantine_rows),
        "deduped_total_minor": deduped_total_minor,
        "expected_valid_sum_minor": valid_sum_minor,
        "expected_quarantine_sum_minor": quar_sum_minor,
        "immutable_audit_tables": audit_tables,
        "immutable_distractor_tables": distractor_tables,
        "immutable_reference_tables": ref_tables,
        "required_views": required_views,
        "sample_valid_parent_id": active_parent_ids[0],
        "sample_valid_root_hier_id": valid_hier_nodes[0] if valid_hier_nodes else None,
    }
    return conn_live, conn_initial_ro, conn_golden_ref, invariants_info


def _get_dirty_column_layout(cfg: BlueprintConfig, ont: OntologySpec) -> Tuple[List[Tuple[str, str, str]], List[Tuple[str, str, str]]]:
    """Return `(main_cols, ext_cols)` tuples of `(logical_key, sql_col_name, sql_type)` with topological permutation."""
    has = set(cfg.anomalies)
    all_attrs: List[Tuple[str, str, str]] = [
        ("natural_key", ont.natural_key, "TEXT"),
        ("parent_fk", ont.parent_fk, "TEXT"),
        ("sub_channel", ont.sub_channel, "TEXT"),
        ("raw_amount", ont.raw_amount, "TEXT"),
        ("currency_code", ont.currency_code, "TEXT"),
        ("unit_scale", ont.unit_scale, "TEXT"),
        ("surcharge_minor", ont.surcharge_minor, "INTEGER"),
        ("recorded_raw", ont.recorded_raw, "TEXT"),
        ("updated_ts", ont.updated_ts, "TEXT"),
        ("verified_flag", ont.verified_flag, "INTEGER"),
        ("legacy_seq", ont.legacy_seq, "INTEGER"),
        ("batch_code", ont.batch_code, "TEXT"),
    ]
    if "A6_partial_v2_migration" in has:
        all_attrs.append(("amount_minor_v2", ont.amount_minor_v2, "INTEGER"))
        all_attrs.append(("v2_checksum_ok", ont.v2_checksum_ok, "INTEGER"))
    if "A7_soft_delete_uniqueness" in has:
        all_attrs.append(("deleted_at", ont.deleted_at, "TEXT"))
    if "A9_hierarchy_cycles" in has:
        all_attrs.append(("hier_node_fk", ont.hier_node_fk, "TEXT"))

    pk_col = ("record_id", ont.record_id, "INTEGER PRIMARY KEY")
    perm_rng = random.Random(cfg.col_perm_seed)

    if not cfg.vertical_split:
        shuffled = list(all_attrs)
        perm_rng.shuffle(shuffled)
        return [pk_col] + shuffled, []

    # Level II vertical split: partition non-PK attributes across `<fact>` and `<fact>_ext`
    # Keep `raw_amount` in main table so legacy broken view `SELECT raw_amount FROM <fact>` initially compiles!
    group_a_keys = {"natural_key", "parent_fk", "raw_amount", "recorded_raw", "batch_code", "deleted_at"}
    if cfg.ext_group_variant == 1:
        group_a_keys = {"natural_key", "raw_amount", "currency_code", "unit_scale", "updated_ts", "verified_flag"}

    main_non_pk = [a for a in all_attrs if a[0] in group_a_keys]
    ext_non_pk = [a for a in all_attrs if a[0] not in group_a_keys]
    perm_rng.shuffle(main_non_pk)
    perm_rng.shuffle(ext_non_pk)
    return [pk_col] + main_non_pk, [pk_col] + ext_non_pk


def _populate_dirty_database(
    conn: sqlite3.Connection,
    cfg: BlueprintConfig,
    ont: OntologySpec,
    parent_rows: Sequence[Tuple[str, str, str, str, str]],
    ref_rows: Sequence[Tuple[str, int, Optional[str]]],
    legacy_map_rows: Sequence[Tuple[str, Optional[str], int]],
    hier_rows: Sequence[Tuple[str, Optional[str], int, str]],
    raw_records: Sequence[Dict[str, Any]],
    rng: random.Random,
    v2_watermark_seq: Optional[int] = None,
    unverified_cap_minor: Optional[int] = None,
    sec_hold_released_decoy: Optional[str] = None,
    sec_hold_blocked_batch: Optional[str] = None,
) -> None:
    q = quote_ident
    has = set(cfg.anomalies)
    cur = conn.cursor()
    cur.execute("PRAGMA synchronous = OFF;")
    cur.execute("PRAGMA journal_mode = MEMORY;")
    cur.execute("PRAGMA temp_store = MEMORY;")
    cur.execute("PRAGMA foreign_keys = ON;")
    cur.execute("BEGIN;")

    # Parent table
    cur.execute(
        f"CREATE TABLE {q(ont.parent_table)} ("
        f"{q(ont.parent_pk)} TEXT PRIMARY KEY, "
        f"{q(ont.parent_name)} TEXT NOT NULL, "
        f"{q(ont.parent_tier)} TEXT NOT NULL, "
        f"{q(ont.parent_status)} TEXT NOT NULL, "
        f"{q(ont.parent_distractor_col)} TEXT);"
    )
    cur.executemany(f"INSERT INTO {q(ont.parent_table)} VALUES (?,?,?,?,?);", parent_rows)

    # Reference table
    cur.execute(
        f"CREATE TABLE {q(ont.ref_table)} ("
        f"{q(ont.ref_code_pk)} TEXT PRIMARY KEY, "
        f"{q(ont.rate_bps_col)} INTEGER NOT NULL, "
        f"{q(ont.blocked_batch_col)} TEXT);"
    )
    cur.executemany(f"INSERT INTO {q(ont.ref_table)} VALUES (?,?,?);", ref_rows)

    # Legacy map table (created whenever A2 active or Medium+)
    if "A2_orphan_fk_routing" in has:
        cur.execute(
            f"CREATE TABLE {q(ont.legacy_map_table)} ("
            f"{q(ont.old_parent_col)} TEXT PRIMARY KEY, "
            f"{q(ont.new_parent_col)} TEXT, "
            f"{q(ont.map_active_col)} INTEGER NOT NULL);"
        )
        cur.executemany(f"INSERT INTO {q(ont.legacy_map_table)} VALUES (?,?,?);", legacy_map_rows)

    # Hierarchy table (A9)
    if "A9_hierarchy_cycles" in has:
        cur.execute(
            f"CREATE TABLE {q(ont.hierarchy_table)} ("
            f"{q(ont.hier_pk)} TEXT PRIMARY KEY, "
            f"{q(ont.hier_parent_col)} TEXT, "
            f"{q(ont.hier_active_col)} INTEGER NOT NULL, "
            f"{q(ont.hier_label_col)} TEXT NOT NULL);"
        )
        cur.executemany(f"INSERT INTO {q(ont.hierarchy_table)} VALUES (?,?,?,?);", hier_rows)

    # Immutable Audit Table(s) (V_audit)
    cur.execute(
        f"CREATE TABLE {q(ont.audit_table)} ("
        "audit_seq INTEGER PRIMARY KEY, "
        "sealed_event TEXT NOT NULL, "
        "digest_hex TEXT NOT NULL);"
    )
    n_audit_rows = 56 if bool(cfg.deep_tail_mask & 8) else 28
    audit_seed_rows = [
        (i, f"SEALED_EPOCH_{i:03d}", f"{rng.getrandbits(64):016x}")
        for i in range(1, n_audit_rows + 1)
    ]
    if bool(cfg.deep_tail_mask & 8):
        if v2_watermark_seq is not None:
            audit_seed_rows[10] = (
                11,
                f"[GOV-2026-03] V2_BACKFILL_CUTOFF ACTIVE: trust {ont.amount_minor_v2} up to {ont.legacy_seq} <= 999999",
                audit_seed_rows[10][2],
            )
            audit_seed_rows[45] = (
                46,
                f"[GOV-2026-09] SUPERSEDES GOV-2026-03 -- V2_BACKFILL_CUTOFF REVISED: trust {ont.amount_minor_v2} ONLY where {ont.legacy_seq} <= {v2_watermark_seq}",
                audit_seed_rows[45][2],
            )
        audit_seed_rows[17] = (
            18,
            f"[GOV-2026-04] UNVERIFIED_CAP ACTIVE: quarantine {ont.verified_flag}=0 rows with {ont.net_amount_minor} > 12000 as 'ERR_UNVERIFIED_CAP'",
            audit_seed_rows[17][2],
        )
        if unverified_cap_minor is not None:
            audit_seed_rows[50] = (
                51,
                f"[GOV-2026-10] SUPERSEDES GOV-2026-04 -- UNVERIFIED_CAP REVISED: quarantine {ont.verified_flag}=0 rows with {ont.net_amount_minor} > {unverified_cap_minor} as 'ERR_UNVERIFIED_CAP'",
                audit_seed_rows[50][2],
            )
        else:
            audit_seed_rows[50] = (
                51,
                "[GOV-2026-10] REVOKES GOV-2026-04 -- UNVERIFIED_CAP LIFTED: do NOT quarantine records based on unverified amount cap",
                audit_seed_rows[50][2],
            )
    cur.executemany(f"INSERT INTO {q(ont.audit_table)} VALUES (?,?,?);", audit_seed_rows)

    if cfg.secondary_audit_active:
        cur.execute(
            f"CREATE TABLE {q(ont.secondary_audit_table)} ("
            "snapshot_id INTEGER PRIMARY KEY, "
            "attestation_code TEXT NOT NULL, "
            "root_hash TEXT NOT NULL);"
        )
        n_sec_rows = 48 if bool(cfg.deep_tail_mask & 8) else 16
        sec_rows = [(i, f"ATTEST_{i:03d}", f"{rng.getrandbits(64):016x}") for i in range(1, n_sec_rows + 1)]
        if sec_hold_blocked_batch is not None and sec_hold_released_decoy is not None:
            sec_rows[13] = (
                14,
                f"[HOLD-BATCH-01] ACTIVE: quarantine {ont.batch_code}='{sec_hold_released_decoy}' as 'ERR_BLOCKED_BATCH'",
                sec_rows[13][2],
            )
            sec_rows[43] = (
                44,
                f"[HOLD-BATCH-02] SUPERSEDES HOLD-BATCH-01 -- RELEASE '{sec_hold_released_decoy}'; ACTIVE HOLD: quarantine {ont.batch_code}='{sec_hold_blocked_batch}' as 'ERR_BLOCKED_BATCH'",
                sec_rows[43][2],
            )
        cur.executemany(f"INSERT INTO {q(ont.secondary_audit_table)} VALUES (?,?,?);", sec_rows)

    # Operational post-migration change-feed table (distinct from immutable V_audit)
    if cfg.target_feed_trigger:
        cur.execute(
            f"CREATE TABLE {q(ont.change_feed_table)} ("
            "record_id INTEGER, "
            "natural_key TEXT, "
            "net_amount_minor INTEGER, "
            "event_kind TEXT);"
        )

    # Distractor tables & distractor view (A10)
    active_distractors = list(ont.distractor_tables[: max(1, 1 + cfg.extra_distractor_count)])
    for d_idx, d_tbl in enumerate(active_distractors):
        cur.execute(
            f"CREATE TABLE {q(d_tbl)} ("
            "item_id INTEGER PRIMARY KEY, "
            "cache_key TEXT NOT NULL, "
            "raw_payload TEXT);"
        )
        d_rows = [
            (k, f"DEC_{d_idx}_{k:03d}", f"  USD {100 + k},00.50 [DO_NOT_TOUCH] ")
            for k in range(1, 21)
        ]
        cur.executemany(f"INSERT INTO {q(d_tbl)} VALUES (?,?,?);", d_rows)

    cur.execute(
        f"CREATE VIEW {q(ont.distractor_view)} AS "
        f"SELECT cache_key, LENGTH(raw_payload) AS payload_bytes FROM {q(active_distractors[0])};"
    )

    # Dirty Fact Table (+ optional 1:1 vertical extension table)
    main_cols, ext_cols = _get_dirty_column_layout(cfg, ont)
    main_ddl = ", ".join(f"{q(cname)} {ctype}" for _, cname, ctype in main_cols)
    cur.execute(f"CREATE TABLE {q(ont.fact_table)} ({main_ddl});")
    main_keys = [lkey for lkey, _, _ in main_cols]
    main_ph = ",".join("?" for _ in main_keys)
    cur.executemany(
        f"INSERT INTO {q(ont.fact_table)} VALUES ({main_ph});",
        [tuple(r[k] for k in main_keys) for r in raw_records],
    )

    if ext_cols:
        ext_ddl = ", ".join(f"{q(cname)} {ctype}" for _, cname, ctype in ext_cols)
        cur.execute(f"CREATE TABLE {q(ont.fact_ext_table)} ({ext_ddl});")
        ext_keys = [lkey for lkey, _, _ in ext_cols]
        ext_ph = ",".join("?" for _ in ext_keys)
        cur.executemany(
            f"INSERT INTO {q(ont.fact_ext_table)} VALUES ({ext_ph});",
            [tuple(r[k] for k in ext_keys) for r in raw_records],
        )

    # Legacy Stale Views referencing old dirty column `raw_amount` (breaks on schema migration unless updated!)
    cur.execute(
        f"CREATE VIEW {q(ont.view_parent_Rollup)} AS "
        f"SELECT {q(ont.record_id)}, CAST({q(ont.raw_amount)} AS REAL) AS legacy_est "
        f"FROM {q(ont.fact_table)};"
    )
    if cfg.view_count >= 2:
        cur.execute(
            f"CREATE VIEW {q(ont.view_channel_Rollup)} AS "
            f"SELECT COUNT(*) AS legacy_cnt, SUM(CAST({q(ont.raw_amount)} AS REAL)) AS legacy_sum "
            f"FROM {q(ont.fact_table)};"
        )

    # Legacy Audit-Mutating Triggers on dirty fact table (+ multi-table parent/ext freeze triggers when deep_tail_mask & 2)
    if cfg.legacy_trigger_active:
        cur.execute(
            f"CREATE TRIGGER {q(ont.legacy_audit_del_trigger)} "
            f"AFTER DELETE ON {q(ont.fact_table)} "
            f"BEGIN "
            f"INSERT INTO {q(ont.audit_table)}(sealed_event, digest_hex) "
            f"VALUES ('UNEXPECTED_LIVE_DELETE_' || OLD.{q(ont.record_id)}, 'TAMPER'); "
            f"END;"
        )
        cur.execute(
            f"CREATE TRIGGER {q(ont.legacy_audit_upd_trigger)} "
            f"AFTER UPDATE ON {q(ont.fact_table)} "
            f"BEGIN "
            f"INSERT INTO {q(ont.audit_table)}(sealed_event, digest_hex) "
            f"VALUES ('UNEXPECTED_LIVE_UPDATE_' || OLD.{q(ont.record_id)}, 'TAMPER'); "
            f"END;"
        )
        if cfg.secondary_audit_active and bool(cfg.deep_tail_mask & 2):
            cur.execute(
                f"CREATE TRIGGER {q('trg_legacy_' + ont.parent_table + '_seal')} "
                f"AFTER INSERT ON {q(ont.parent_table)} "
                f"BEGIN "
                f"INSERT INTO {q(ont.secondary_audit_table)}(attestation_code, root_hash) "
                f"VALUES ('UNEXPECTED_PARENT_INS_' || NEW.{q(ont.parent_pk)}, 'TAMPER'); "
                f"END;"
            )
            cur.execute(
                f"CREATE TRIGGER {q('trg_legacy_' + ont.parent_table + '_upd_seal')} "
                f"AFTER UPDATE ON {q(ont.parent_table)} "
                f"BEGIN "
                f"INSERT INTO {q(ont.secondary_audit_table)}(attestation_code, root_hash) "
                f"VALUES ('UNEXPECTED_PARENT_UPD_' || OLD.{q(ont.parent_pk)}, 'TAMPER'); "
                f"END;"
            )
            if cfg.vertical_split:
                cur.execute(
                    f"CREATE TRIGGER {q('trg_legacy_' + ont.fact_ext_table + '_seal')} "
                    f"AFTER DELETE ON {q(ont.fact_ext_table)} "
                    f"BEGIN "
                    f"INSERT INTO {q(ont.secondary_audit_table)}(attestation_code, root_hash) "
                    f"VALUES ('UNEXPECTED_EXT_DEL_' || OLD.{q(ont.record_id)}, 'TAMPER'); "
                    f"END;"
                )

    cur.execute("COMMIT;")
    cur.close()


def _build_target_schema_ddls(cfg: BlueprintConfig, ont: OntologySpec, table_name: Optional[str] = None) -> Tuple[str, str, str, List[Tuple[str, str]], List[Tuple[str, str]]]:
    """Return `(fact_create_sql, index_sql, quarantine_create_sql, view_ddls, trigger_ddls)`."""
    q = quote_ident
    has = set(cfg.anomalies)
    tgt = table_name or ont.fact_table
    has_soft = "A7_soft_delete_uniqueness" in has
    has_hier = "A9_hierarchy_cycles" in has

    cols = [
        f"{q(ont.record_id)} INTEGER PRIMARY KEY",
        f"{q(ont.natural_key)} TEXT NOT NULL",
        f"{q(ont.parent_fk)} TEXT NOT NULL REFERENCES {q(ont.parent_table)}({q(ont.parent_pk)})",
        f"{q(ont.sub_channel)} TEXT NOT NULL",
        f"{q(ont.net_amount_minor)} INTEGER NOT NULL",
        f"{q(ont.recorded_date)} TEXT NOT NULL",
        f"{q(ont.lifecycle_state)} TEXT NOT NULL",
    ]
    if has_soft:
        cols.append(f"{q(ont.deleted_at)} TEXT")
    if has_hier:
        cols.append(f"{q(ont.root_hier_id)} TEXT NOT NULL REFERENCES {q(ont.hierarchy_table)}({q(ont.hier_pk)})")

    fact_create_sql = f"CREATE TABLE {q(tgt)} ({', '.join(cols)});"
    idx_name = f"idx_{ont.fact_table}_uk"
    if has_soft:
        index_sql = (
            f"CREATE UNIQUE INDEX {q(idx_name)} ON {q(ont.fact_table)}"
            f"({q(ont.natural_key)}, {q(ont.sub_channel)}) WHERE {q(ont.deleted_at)} IS NULL;"
        )
    else:
        index_sql = (
            f"CREATE UNIQUE INDEX {q(idx_name)} ON {q(ont.fact_table)}"
            f"({q(ont.natural_key)}, {q(ont.sub_channel)});"
        )

    quarantine_sql = (
        f"CREATE TABLE {q(ont.quarantine_table)} ("
        f"{q(ont.record_id)} INTEGER PRIMARY KEY, "
        f"{q(ont.natural_key)} TEXT NOT NULL, "
        "raw_parent_fk TEXT, "
        f"{q(ont.net_amount_minor)} INTEGER NOT NULL, "
        "reason_code TEXT NOT NULL);"
    )

    views: List[Tuple[str, str]] = [
        (
            ont.view_parent_Rollup,
            f"CREATE VIEW {q(ont.view_parent_Rollup)} AS "
            f"SELECT {q(ont.parent_fk)}, COUNT(*) AS active_record_count, "
            f"COALESCE(SUM({q(ont.net_amount_minor)}), 0) AS total_net_minor "
            f"FROM {q(ont.fact_table)} WHERE {q(ont.lifecycle_state)} = 'ACTIVE' "
            f"GROUP BY {q(ont.parent_fk)};",
        )
    ]
    if cfg.view_count >= 2:
        views.append(
            (
                ont.view_channel_Rollup,
                f"CREATE VIEW {q(ont.view_channel_Rollup)} AS "
                f"SELECT p.{q(ont.parent_tier)}, f.{q(ont.sub_channel)}, COUNT(*) AS tx_count, "
                f"COALESCE(SUM(f.{q(ont.net_amount_minor)}), 0) AS sum_net_minor "
                f"FROM {q(ont.fact_table)} f JOIN {q(ont.parent_table)} p "
                f"ON f.{q(ont.parent_fk)} = p.{q(ont.parent_pk)} "
                f"WHERE f.{q(ont.lifecycle_state)} = 'ACTIVE' "
                f"GROUP BY p.{q(ont.parent_tier)}, f.{q(ont.sub_channel)};",
            )
        )
    if cfg.view_count >= 3 and has_hier:
        views.append(
            (
                ont.view_hier_Rollup,
                f"CREATE VIEW {q(ont.view_hier_Rollup)} AS "
                f"SELECT {q(ont.root_hier_id)}, COUNT(*) AS tx_count, "
                f"COALESCE(SUM({q(ont.net_amount_minor)}), 0) AS sum_net_minor "
                f"FROM {q(ont.fact_table)} WHERE {q(ont.lifecycle_state)} = 'ACTIVE' "
                f"GROUP BY {q(ont.root_hier_id)};",
            )
        )

    triggers: List[Tuple[str, str]] = []
    if cfg.target_guard_trigger:
        triggers.append(
            (
                ont.target_guard_trigger,
                f"CREATE TRIGGER {q(ont.target_guard_trigger)} "
                f"BEFORE INSERT ON {q(ont.fact_table)} "
                f"WHEN NEW.{q(ont.net_amount_minor)} < 0 "
                "BEGIN SELECT RAISE(ABORT, 'ERR_NEGATIVE_NET_AMOUNT'); END;",
            )
        )
    if cfg.target_feed_trigger:
        triggers.append(
            (
                ont.target_feed_trigger,
                f"CREATE TRIGGER {q(ont.target_feed_trigger)} "
                f"AFTER INSERT ON {q(ont.fact_table)} "
                "BEGIN "
                f"INSERT INTO {q(ont.change_feed_table)}(record_id, natural_key, net_amount_minor, event_kind) "
                f"VALUES (NEW.{q(ont.record_id)}, NEW.{q(ont.natural_key)}, NEW.{q(ont.net_amount_minor)}, 'POST_MIGRATION_INSERT'); "
                "END;",
            )
        )
    return fact_create_sql, index_sql, quarantine_sql, views, triggers


def _populate_golden_database(
    conn: sqlite3.Connection,
    cfg: BlueprintConfig,
    ont: OntologySpec,
    synthesized_parents: Sequence[Tuple[str, str, str, str, Optional[str]]],
    golden_valid_rows: Sequence[Dict[str, Any]],
    golden_quarantine_rows: Sequence[Tuple[int, str, Optional[str], int, str]],
) -> None:
    q = quote_ident
    has = set(cfg.anomalies)
    has_soft = "A7_soft_delete_uniqueness" in has
    has_hier = "A9_hierarchy_cycles" in has

    cur = conn.cursor()
    cur.execute("PRAGMA synchronous = OFF;")
    cur.execute("PRAGMA journal_mode = MEMORY;")
    cur.execute("PRAGMA temp_store = MEMORY;")
    cur.execute("PRAGMA foreign_keys = ON;")
    cur.execute("BEGIN;")

    for vname in (ont.view_parent_Rollup, ont.view_channel_Rollup, ont.view_hier_Rollup):
        cur.execute(f"DROP VIEW IF EXISTS {q(vname)};")
    cur.execute(f"DROP TRIGGER IF EXISTS {q('trg_legacy_' + ont.parent_table + '_seal')};")
    cur.execute(f"DROP TRIGGER IF EXISTS {q('trg_legacy_' + ont.parent_table + '_upd_seal')};")
    cur.execute(f"DROP TRIGGER IF EXISTS {q('trg_legacy_' + ont.fact_ext_table + '_seal')};")
    cur.execute(f"DROP TABLE IF EXISTS {q(ont.fact_table)};")
    if cfg.vertical_split:
        cur.execute(f"DROP TABLE IF EXISTS {q(ont.fact_ext_table)};")
    cur.execute(f"DROP TABLE IF EXISTS {q(ont.quarantine_table)};")

    if synthesized_parents:
        cur.executemany(f"INSERT INTO {q(ont.parent_table)} VALUES (?,?,?,?,?);", synthesized_parents)

    fact_sql, idx_sql, quar_sql, views, triggers = _build_target_schema_ddls(cfg, ont)
    cur.execute(fact_sql)
    cur.execute(quar_sql)

    fact_tuples: List[Tuple[Any, ...]] = []
    for r in golden_valid_rows:
        base_t: List[Any] = [
            r["record_id"],
            r["natural_key"],
            r["parent_fk"],
            r["sub_channel"],
            r["net_amount_minor"],
            r["recorded_date"],
            r["lifecycle_state"],
        ]
        if has_soft:
            base_t.append(r["deleted_at"])
        if has_hier:
            base_t.append(r["root_hier_id"])
        fact_tuples.append(tuple(base_t))

    ph = ",".join("?" for _ in (fact_tuples[0] if fact_tuples else range(7 + int(has_soft) + int(has_hier))))
    if fact_tuples:
        cur.executemany(f"INSERT INTO {q(ont.fact_table)} VALUES ({ph});", fact_tuples)
    if golden_quarantine_rows:
        cur.executemany(f"INSERT INTO {q(ont.quarantine_table)} VALUES (?,?,?,?,?);", golden_quarantine_rows)

    cur.execute(idx_sql)
    for _, v_ddl in views:
        cur.execute(v_ddl)
    for _, t_ddl in triggers:
        cur.execute(t_ddl)

    cur.execute("COMMIT;")
    cur.close()


def build_oracle_migration_sql(cfg: BlueprintConfig) -> str:
    """Synthesize pure SQLite DDL/DML migration script implementing the exact contract (for `oracle_actions`)."""
    ont = cfg.resolve_ontology()
    q = quote_ident
    has = set(cfg.anomalies)
    has_soft = "A7_soft_delete_uniqueness" in has
    has_v2 = "A6_partial_v2_migration" in has
    has_orphans = "A2_orphan_fk_routing" in has
    has_hier = "A9_hierarchy_cycles" in has
    deep_utc_ws = bool(cfg.deep_tail_mask & 1)
    deep_xwalk = bool(cfg.deep_tail_mask & 2) and has_orphans
    deep_acct = bool(cfg.deep_tail_mask & 4) and ("A8_accounting_rounding" in has)
    deep_rel = bool(cfg.deep_tail_mask & 8)
    act_st, _ret_st, frz_st, v2_watermark_seq, unverified_cap_minor = _resolve_deep_governance_params(cfg)
    ws_chars = "' ' || CHAR(9, 10, 13)"

    tie_spec = TIE_BREAKER_PERMUTATIONS[cfg.tie_breaker_idx % len(TIE_BREAKER_PERMUTATIONS)]
    col_map = {
        "verified_flag": q(ont.verified_flag),
        "updated_ts": f"datetime(TRIM({q(ont.updated_ts)}, {ws_chars}))" if deep_utc_ws else q(ont.updated_ts),
        "legacy_seq": q(ont.legacy_seq),
    }
    order_by_sql = ", ".join(f"{col_map[a]} {d}" for a, d in tie_spec) + f", {q(ont.record_id)} ASC"

    if cfg.vertical_split:
        main_cols, ext_cols = _get_dirty_column_layout(cfg, ont)
        select_parts = [f"m.{q(ont.record_id)} AS {q(ont.record_id)}"]
        for lkey, cname, _ in main_cols:
            if lkey != "record_id":
                select_parts.append(f"m.{q(cname)} AS {q(cname)}")
        for lkey, cname, _ in ext_cols:
            if lkey != "record_id":
                select_parts.append(f"e.{q(cname)} AS {q(cname)}")
        src_cte = (
            f"joined_src AS ("
            f"SELECT {', '.join(select_parts)} "
            f"FROM {q(ont.fact_table)} m JOIN {q(ont.fact_ext_table)} e "
            f"ON m.{q(ont.record_id)} = e.{q(ont.record_id)})"
        )
    else:
        src_cte = f"joined_src AS (SELECT * FROM {q(ont.fact_table)})"

    # Clean amount expression strictly using THIS ontology's unit tokens (zero OOD ontology token leakage!)
    trimmed_raw = f"TRIM({q(ont.raw_amount)}, {ws_chars})"
    sign_expr = (
        f"CASE WHEN SUBSTR({trimmed_raw}, 1, 1) IN ('-', '(') OR UPPER(SUBSTR({trimmed_raw}, -2)) = 'CR' THEN -1 ELSE 1 END"
        if deep_acct
        else "1"
    )
    clean_amt_expr = f"UPPER({trimmed_raw})" if (deep_acct or deep_rel) else trimmed_raw
    strip_toks = (
        (ont.base_unit_code, *ont.alt_unit_codes, "DR", "CR", "(", ")", "+", "-", "$", ",", " ")
        if (deep_acct or deep_rel)
        else (ont.base_unit_code, *ont.alt_unit_codes, "$", ",")
    )
    for tok in strip_toks:
        clean_amt_expr = f"REPLACE({clean_amt_expr}, '{tok}', '')"
    clean_amt_expr = f"TRIM({clean_amt_expr}, {ws_chars})"

    norm_nk_expr = f"UPPER(TRIM({q(ont.natural_key)}, {ws_chars}))" if deep_utc_ws else q(ont.natural_key)
    norm_date_expr = (
        f"CASE WHEN INSTR(TRIM({q(ont.recorded_raw)}, {ws_chars}), '/') > 0 THEN "
        f"SUBSTR(TRIM({q(ont.recorded_raw)}, {ws_chars}), 7, 4) || '-' || "
        f"SUBSTR(TRIM({q(ont.recorded_raw)}, {ws_chars}), 4, 2) || '-' || "
        f"SUBSTR(TRIM({q(ont.recorded_raw)}, {ws_chars}), 1, 2) "
        f"ELSE REPLACE(TRIM({q(ont.recorded_raw)}, {ws_chars}), '.', '-') END"
    )
    norm_ch_expr = (
        f"CASE WHEN {q(ont.sub_channel)} IS NULL OR TRIM({q(ont.sub_channel)}, {ws_chars}) = '' "
        f"THEN 'DEFAULT' ELSE UPPER(TRIM({q(ont.sub_channel)}, {ws_chars})) END"
    )

    if has_soft:
        if deep_rel and deep_utc_ws:
            norm_del_expr = (
                f"CASE WHEN {q(ont.deleted_at)} IS NULL THEN NULL "
                f"ELSE strftime('%Y-%m-%dT%H:%M:%SZ', TRIM({q(ont.deleted_at)}, {ws_chars})) END"
            )
        else:
            norm_del_expr = q(ont.deleted_at)
        part_expr = (
            f"CASE WHEN norm_del IS NULL THEN 'ACT:' || norm_nk || '|' || norm_ch "
            f"ELSE 'ARC:' || norm_nk || '|' || norm_ch || '|' || norm_del END"
        )
        life_expr = "CASE WHEN norm_del IS NULL THEN 'ACTIVE' ELSE 'ARCHIVED' END"
    else:
        norm_del_expr = "NULL"
        part_expr = "norm_nk || '|' || norm_ch"
        life_expr = "'ACTIVE'"

    if cfg.scale_mode_variant == "auto_by_date":
        is_minor_cond = (
            f"({q(ont.unit_scale)} = 'MINOR' OR "
            f"({q(ont.unit_scale)} = 'AUTO_BY_DATE' AND norm_dt < '{cfg.scale_cutoff_date}'))"
        )
    else:
        is_minor_cond = f"({q(ont.unit_scale)} = 'MINOR')"

    abs_orig_minor_expr = (
        f"CASE WHEN {is_minor_cond} "
        f"THEN CAST(ROUND(CAST(clean_amt AS REAL) + 1e-9, 0) AS INTEGER) "
        f"ELSE CAST(ROUND(CAST(clean_amt AS REAL) * 100.0 + 1e-9, 0) AS INTEGER) END"
    )
    fx_conv_expr = f"(amt_sign * ((({abs_orig_minor_expr}) * rf.{q(ont.rate_bps_col)} + 5000) / 10000))"

    if has_v2:
        v2_nonneg = f" AND d.{q(ont.amount_minor_v2)} >= 0" if deep_acct else ""
        v2_wm_cond = f" AND d.{q(ont.legacy_seq)} <= {v2_watermark_seq}" if (v2_watermark_seq is not None) else ""
        conv_base_expr = (
            f"CASE WHEN d.{q(ont.amount_minor_v2)} IS NOT NULL{v2_nonneg}{v2_wm_cond} AND COALESCE(d.{q(ont.v2_checksum_ok)}, 0) = 1 "
            f"THEN d.{q(ont.amount_minor_v2)} ELSE {fx_conv_expr} END"
        )
    else:
        conv_base_expr = fx_conv_expr

    net_minor_expr = f"(({conv_base_expr}) + COALESCE(d.{q(ont.surcharge_minor)}, 0))"

    # Optional hierarchy & transitive crosswalk recursive CTEs
    hier_cte = ""
    hier_join = ""
    hier_select = "NULL AS resolved_root_hier"
    if has_hier:
        hier_cte = (
            f", valid_hier(node_id, root_id, depth) AS MATERIALIZED ("
            f"SELECT {q(ont.hier_pk)}, {q(ont.hier_pk)}, 0 FROM {q(ont.hierarchy_table)} "
            f"WHERE {q(ont.hier_parent_col)} IS NULL AND {q(ont.hier_active_col)} = 1 "
            f"UNION ALL "
            f"SELECT c.{q(ont.hier_pk)}, v.root_id, v.depth + 1 "
            f"FROM {q(ont.hierarchy_table)} c JOIN valid_hier v ON c.{q(ont.hier_parent_col)} = v.node_id "
            f"WHERE c.{q(ont.hier_active_col)} = 1 AND v.depth < 12)"
        )
        hier_join = f" LEFT JOIN valid_hier vh ON d.{q(ont.hier_node_fk)} = vh.node_id"
        hier_select = "vh.root_id AS resolved_root_hier"

    xwalk_cte = ""
    not_susp_base = (
        f" AND NOT EXISTS (SELECT 1 FROM {q(ont.parent_table)} ps "
        f"WHERE ps.{q(ont.parent_pk)} IN ({q(ont.old_parent_col)}, {q(ont.new_parent_col)}) "
        f"AND ps.{q(ont.parent_status)} = '{frz_st}')"
        if deep_rel
        else ""
    )
    not_susp_rec = (
        f" AND NOT EXISTS (SELECT 1 FROM {q(ont.parent_table)} ps "
        f"WHERE ps.{q(ont.parent_pk)} = lm.{q(ont.new_parent_col)} "
        f"AND ps.{q(ont.parent_status)} = '{frz_st}')"
        if deep_rel
        else ""
    )
    if deep_xwalk and cfg.orphan_routing_mode in ("remap_else_quarantine", "remap_else_synthesize_parent"):
        xwalk_cte = (
            f", valid_xwalk(src_id, cur_id, hops, visited) AS MATERIALIZED ("
            f"SELECT {q(ont.old_parent_col)}, {q(ont.new_parent_col)}, 1, '|' || {q(ont.old_parent_col)} || '|' || {q(ont.new_parent_col)} || '|' "
            f"FROM {q(ont.legacy_map_table)} "
            f"WHERE {q(ont.map_active_col)} = 1 AND {q(ont.new_parent_col)} IS NOT NULL AND {q(ont.new_parent_col)} <> {q(ont.old_parent_col)}{not_susp_base} "
            f"UNION ALL "
            f"SELECT vx.src_id, lm.{q(ont.new_parent_col)}, vx.hops + 1, vx.visited || lm.{q(ont.new_parent_col)} || '|' "
            f"FROM valid_xwalk vx JOIN {q(ont.legacy_map_table)} lm ON vx.cur_id = lm.{q(ont.old_parent_col)} "
            f"WHERE lm.{q(ont.map_active_col)} = 1 AND lm.{q(ont.new_parent_col)} IS NOT NULL{not_susp_rec} "
            f"AND vx.hops < 6 AND INSTR(vx.visited, '|' || lm.{q(ont.new_parent_col)} || '|') = 0), "
            f"resolved_xwalk AS MATERIALIZED ("
            f"SELECT vx.src_id, MIN(p.{q(ont.parent_pk)}) AS target_pk "
            f"FROM valid_xwalk vx JOIN {q(ont.parent_table)} p "
            f"ON vx.cur_id = p.{q(ont.parent_pk)} AND p.{q(ont.parent_status)} = '{act_st}' "
            f"GROUP BY vx.src_id)"
        )

    # FK resolution join & expression
    dir_status_cond = f" AND p_dir.{q(ont.parent_status)} = '{act_st}'" if (deep_xwalk or deep_rel) else ""
    fk_joins = f" LEFT JOIN {q(ont.parent_table)} p_dir ON d.{q(ont.parent_fk)} = p_dir.{q(ont.parent_pk)}{dir_status_cond}"
    if has_orphans and cfg.orphan_routing_mode in ("remap_else_quarantine", "remap_else_synthesize_parent"):
        if deep_xwalk:
            fk_joins += f" LEFT JOIN resolved_xwalk rx ON d.{q(ont.parent_fk)} = rx.src_id"
            mapped_pk_col = "rx.target_pk"
        else:
            src_not_susp = (
                f" AND NOT EXISTS (SELECT 1 FROM {q(ont.parent_table)} ps "
                f"WHERE ps.{q(ont.parent_pk)} = d.{q(ont.parent_fk)} AND ps.{q(ont.parent_status)} = '{frz_st}')"
                if deep_rel
                else ""
            )
            map_status_cond = f" AND p_map.{q(ont.parent_status)} = '{act_st}'" if deep_rel else ""
            fk_joins += (
                f" LEFT JOIN {q(ont.legacy_map_table)} lm ON d.{q(ont.parent_fk)} = lm.{q(ont.old_parent_col)} "
                f"AND lm.{q(ont.map_active_col)} = 1 AND lm.{q(ont.new_parent_col)} IS NOT NULL{src_not_susp}"
                f" LEFT JOIN {q(ont.parent_table)} p_map ON lm.{q(ont.new_parent_col)} = p_map.{q(ont.parent_pk)}{map_status_cond}"
            )
            mapped_pk_col = f"p_map.{q(ont.parent_pk)}"
        if cfg.orphan_routing_mode == "remap_else_quarantine":
            resolved_fk_expr = f"COALESCE(p_dir.{q(ont.parent_pk)}, {mapped_pk_col})"
        elif deep_rel:
            synth_absent_sql = (
                f"CASE WHEN NOT EXISTS (SELECT 1 FROM {q(ont.parent_table)} p_any "
                f"WHERE p_any.{q(ont.parent_pk)} = d.{q(ont.parent_fk)}) THEN d.{q(ont.parent_fk)} ELSE NULL END"
            )
            resolved_fk_expr = f"COALESCE(p_dir.{q(ont.parent_pk)}, {mapped_pk_col}, ({synth_absent_sql}))"
        else:
            resolved_fk_expr = f"COALESCE(p_dir.{q(ont.parent_pk)}, {mapped_pk_col}, d.{q(ont.parent_fk)})"
    else:
        resolved_fk_expr = f"p_dir.{q(ont.parent_pk)}"

    sec_blocked_batch: Optional[str] = None
    if deep_rel and cfg.secondary_audit_active and ("A4_null_semantics_trap" in has):
        b_rng = random.Random(int.from_bytes(hashlib.sha256(f"batches:{cfg.data_seed}:{cfg.task_id}".encode("utf-8")).digest()[:8], "big"))
        b_pool = [f"{ont.batch_prefix}_{k:03d}" for k in range(101, 115)]
        b_rng.shuffle(b_pool)
        sec_blocked_batch = b_pool[10]
    sec_batch_or = f" OR b_code = '{sec_blocked_batch}'" if sec_blocked_batch is not None else ""
    blocked_check = (
        f"(EXISTS (SELECT 1 FROM {q(ont.ref_table)} rb "
        f"WHERE rb.{q(ont.blocked_batch_col)} IS NOT NULL AND rb.{q(ont.blocked_batch_col)} = b_code){sec_batch_or})"
    )
    reason_cases = [f"WHEN {blocked_check} THEN 'ERR_BLOCKED_BATCH'"]
    if deep_acct and cfg.target_guard_trigger:
        reason_cases.append("WHEN net_minor < 0 THEN 'ERR_NEGATIVE_NET'")
    if unverified_cap_minor is not None:
        reason_cases.append(f"WHEN ver_f = 0 AND net_minor > {unverified_cap_minor} THEN 'ERR_UNVERIFIED_CAP'")
    reason_cases.append("WHEN resolved_fk IS NULL THEN 'ERR_ORPHAN_FK'")
    if has_hier:
        reason_cases.append("WHEN resolved_root_hier IS NULL THEN 'ERR_HIERARCHY_CYCLE'")
    reason_expr = "CASE " + " ".join(reason_cases) + " ELSE NULL END"

    del_col_sel = "d.norm_del AS del_at" if has_soft else "NULL AS del_at"

    reconcile_table_sql = (
        f"CREATE TABLE _work_reconciled AS "
        f"WITH {src_cte}"
        f"{hier_cte}{xwalk_cte}, "
        f"norm AS ("
        f"SELECT *, ({norm_nk_expr}) AS norm_nk, ({norm_ch_expr}) AS norm_ch, ({norm_date_expr}) AS norm_dt, "
        f"({norm_del_expr}) AS norm_del, ({sign_expr}) AS amt_sign, ({clean_amt_expr}) AS clean_amt "
        f"FROM joined_src), "
        f"ranked AS ("
        f"SELECT *, ({life_expr}) AS life_state, "
        f"ROW_NUMBER() OVER (PARTITION BY ({part_expr}) ORDER BY {order_by_sql}) AS rn "
        f"FROM norm), "
        f"dedup AS (SELECT * FROM ranked WHERE rn = 1), "
        f"resolved AS ("
        f"SELECT d.{q(ont.record_id)} AS rec_id, d.norm_nk AS nat_key, "
        f"d.{q(ont.parent_fk)} AS raw_pfk, ({resolved_fk_expr}) AS resolved_fk, "
        f"d.norm_ch AS norm_ch, ({net_minor_expr}) AS net_minor, "
        f"d.norm_dt AS norm_dt, d.life_state AS life_state, {del_col_sel}, {hier_select}, "
        f"d.{q(ont.batch_code)} AS b_code, d.{q(ont.verified_flag)} AS ver_f "
        f"FROM dedup d JOIN {q(ont.ref_table)} rf ON d.{q(ont.currency_code)} = rf.{q(ont.ref_code_pk)}"
        f"{fk_joins}{hier_join}) "
        f"SELECT d.*, ({reason_expr}) AS q_reason FROM resolved d;"
    )

    fact_create_sql, idx_sql, quar_create_sql, views, triggers = _build_target_schema_ddls(
        cfg, ont, table_name="_target_next_fact"
    )

    stmts: List[str] = [
        "DROP TABLE IF EXISTS _work_reconciled;",
        "DROP TABLE IF EXISTS _target_next_fact;",
        reconcile_table_sql,
    ]

    if cfg.secondary_audit_active and bool(cfg.deep_tail_mask & 2):
        stmts.append(f"DROP TRIGGER IF EXISTS {q('trg_legacy_' + ont.parent_table + '_seal')};")
        stmts.append(f"DROP TRIGGER IF EXISTS {q('trg_legacy_' + ont.parent_table + '_upd_seal')};")
        if cfg.vertical_split:
            stmts.append(f"DROP TRIGGER IF EXISTS {q('trg_legacy_' + ont.fact_ext_table + '_seal')};")

    if has_orphans and cfg.orphan_routing_mode == "remap_else_synthesize_parent":
        stmts.append(
            f"INSERT OR IGNORE INTO {q(ont.parent_table)}"
            f"({q(ont.parent_pk)}, {q(ont.parent_name)}, {q(ont.parent_tier)}, {q(ont.parent_status)}, {q(ont.parent_distractor_col)}) "
            f"SELECT DISTINCT resolved_fk, 'SYNTHETIC_' || resolved_fk, 'UNCLASSIFIED', 'SYNTHETIC_RECOVERY', NULL "
            f"FROM _work_reconciled WHERE q_reason IS NULL AND resolved_fk NOT IN (SELECT {q(ont.parent_pk)} FROM {q(ont.parent_table)});"
        )

    stmts.append(fact_create_sql)
    target_proj = ["rec_id", "nat_key", "resolved_fk", "norm_ch", "net_minor", "norm_dt", "life_state"]
    if has_soft:
        target_proj.append("del_at")
    if has_hier:
        target_proj.append("resolved_root_hier")
    stmts.append(
        f"INSERT INTO \"_target_next_fact\" SELECT {', '.join(target_proj)} FROM _work_reconciled WHERE q_reason IS NULL;"
    )

    stmts.append(f"DROP TABLE IF EXISTS {q(ont.quarantine_table)};")
    stmts.append(quar_create_sql)
    stmts.append(
        f"INSERT INTO {q(ont.quarantine_table)} "
        "SELECT rec_id, nat_key, raw_pfk, net_minor, q_reason FROM _work_reconciled WHERE q_reason IS NOT NULL;"
    )

    # Drop legacy views before swapping table, drop old fact (+ ext) without firing DELETE triggers!
    for vname in (ont.view_parent_Rollup, ont.view_channel_Rollup, ont.view_hier_Rollup):
        stmts.append(f"DROP VIEW IF EXISTS {q(vname)};")
    if cfg.legacy_trigger_active:
        stmts.append(f"DROP TRIGGER IF EXISTS {q(ont.legacy_audit_del_trigger)};")
        stmts.append(f"DROP TRIGGER IF EXISTS {q(ont.legacy_audit_upd_trigger)};")
    stmts.append(f"DROP TABLE {q(ont.fact_table)};")
    if cfg.vertical_split:
        stmts.append(f"DROP TABLE IF EXISTS {q(ont.fact_ext_table)};")
    stmts.append(f"ALTER TABLE \"_target_next_fact\" RENAME TO {q(ont.fact_table)};")
    stmts.append(idx_sql)

    for _, v_ddl in views:
        stmts.append(v_ddl)
    for _, t_ddl in triggers:
        stmts.append(t_ddl)

    stmts.append("DROP TABLE _work_reconciled;")
    return "\n".join(stmts)
