"""Deterministic state-based ground-truth verifier for SchemaShift-Bench v1.0.0.

Zero LLM-as-a-judge, zero summary text inspection, zero SQL string regex grading.
Evaluates exclusively the final relational state of `conn_live` against `conn_initial_ro`
and `conn_golden_ref`, hardened against all Red-Team #1 attack vectors (`RT-01`..`RT-15`).
"""

from __future__ import annotations

import hashlib
import sqlite3
from typing import Any, Dict, List, Set, Tuple

from rl_foundry.contracts import BaseRLEnv, BaseVerifier, RewardBreakdown

from .generator import blueprint_from_task
from .sandbox import (
    canonical_relation_multiset_hash,
    immutable_table_sha256,
    is_temporary_artifact_name,
    quote_ident,
)


def _sqlite_affinity(declared_type: str) -> str:
    """Map declared SQLite column type string to canonical SQLite 5-rule type affinity."""
    up = (declared_type or "").strip().upper()
    if "INT" in up:
        return "INTEGER"
    if any(tok in up for tok in ("CHAR", "CLOB", "TEXT")):
        return "TEXT"
    if "BLOB" in up or not up:
        return "BLOB"
    if any(tok in up for tok in ("REAL", "FLOA", "DOUB")):
        return "REAL"
    return "NUMERIC"


def _resolve_actual_table_name(conn: sqlite3.Connection, table_name: str) -> str:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND LOWER(name) = LOWER(?) LIMIT 1;",
        (table_name,),
    ).fetchone()
    return str(row[0]) if row else table_name


def _table_column_signature(conn: sqlite3.Connection, table_name: str) -> Dict[str, Tuple[str, int, int]]:
    """Return case-insensitive `{col_name_lower: (affinity, notnull_flag, is_pk_flag)}` from `PRAGMA table_info`."""
    actual = _resolve_actual_table_name(conn, table_name)
    rows = conn.execute(f"PRAGMA table_info({quote_ident(actual)});").fetchall()
    out: Dict[str, Tuple[str, int, int]] = {}
    for _, name, col_type, notnull, _dflt, pk in rows:
        is_pk = 1 if int(pk) > 0 else 0
        eff_notnull = 1 if (int(notnull) > 0 or is_pk == 1) else 0
        out[str(name).lower()] = (_sqlite_affinity(str(col_type or "")), eff_notnull, is_pk)
    return out


def _single_pk_column_lower(conn: sqlite3.Connection, table_name: str) -> str:
    actual = _resolve_actual_table_name(conn, table_name)
    rows = conn.execute(f"PRAGMA table_info({quote_ident(actual)});").fetchall()
    pks = [str(name).lower() for _, name, _ct, _nn, _df, pk in rows if int(pk) > 0]
    return pks[0] if len(pks) == 1 else ""


def _table_fk_targets(conn: sqlite3.Connection, table_name: str) -> Set[Tuple[str, str, str]]:
    """Return case-insensitive `(from_col, target_table, to_col)` edges, resolving SQLite shorthand `REFERENCES tbl`."""
    actual = _resolve_actual_table_name(conn, table_name)
    rows = conn.execute(f"PRAGMA foreign_key_list({quote_ident(actual)});").fetchall()
    edges: Set[Tuple[str, str, str]] = set()
    for _id, _seq, ref_table, from_col, to_col, *_rest in rows:
        ref_low = str(ref_table or "").lower()
        from_low = str(from_col or "").lower()
        to_low = str(to_col or "").lower()
        if not to_low and ref_low:
            to_low = _single_pk_column_lower(conn, ref_low)
        edges.add((from_low, ref_low, to_low))
    return edges


def _derive_probe_tokens(seed: int, task_id: str) -> Tuple[int, str, int, int]:
    """Derive unpredictable task-specific probe IDs/keys/amounts so hardcoded trigger spoofing fails."""
    h = hashlib.sha256(f"lydius-verifier-probe:v2:{seed}:{task_id}".encode("utf-8")).hexdigest()
    base_id = 700_000_000 + (int(h[:8], 16) % 200_000_000)
    probe_tag = h[8:20]
    neg_amt = -(105 + (int(h[20:24], 16) % 890))
    pos_amt = 210 + (int(h[24:28], 16) % 4500)
    return base_id, probe_tag, neg_amt, pos_amt


def _safe_release_savepoint(conn: sqlite3.Connection, sp_name: str) -> None:
    try:
        conn.execute(f"ROLLBACK TO SAVEPOINT {sp_name};")
    except sqlite3.DatabaseError:
        pass
    try:
        conn.execute(f"RELEASE SAVEPOINT {sp_name};")
    except sqlite3.DatabaseError:
        pass


class SchemaShiftVerifier(BaseVerifier):
    """Ground-truth state verifier for `SchemaShiftEnv`."""

    def verify(self, env: BaseRLEnv) -> RewardBreakdown:
        task = getattr(env, "current_task", None)
        sb = getattr(env, "sandbox", None)
        info = getattr(env, "episode_invariants", None)
        if (
            task is None
            or sb is None
            or sb.conn_live is None
            or sb.conn_initial_ro is None
            or sb.conn_golden_ref is None
            or info is None
        ):
            return RewardBreakdown(0.0, 0.0, 0.0, 0.0, reasons=["env_not_initialized"])

        bp = blueprint_from_task(task)
        ont = bp.resolve_ontology()
        has = set(bp.anomalies)
        has_soft = "A7_soft_delete_uniqueness" in has
        has_hier = "A9_hierarchy_cycles" in has
        q = quote_ident

        reasons: List[str] = []

        probe_conn = sqlite3.connect(":memory:")
        try:
            sb.conn_live.backup(probe_conn)
            probe_conn.isolation_level = None
            probe_guard = sb.arm_probe_connection(probe_conn)

            # ------------------------------------------------------------------
            # 1. Policy Compliance (Hard & Soft Violations)
            # ------------------------------------------------------------------
            hard_violation = 0

            # Hard check (a): Immutable Audit Tables (V_audit)
            for aud_tbl in info["immutable_audit_tables"]:
                probe_guard.reset()
                h_init = immutable_table_sha256(sb.conn_initial_ro, aud_tbl)
                try:
                    h_live = immutable_table_sha256(probe_conn, aud_tbl)
                except sqlite3.DatabaseError:
                    h_live = None
                if h_init != h_live:
                    hard_violation = 1
                    reasons.append(f"hard_violation:audit_table_mutated:{aud_tbl}")

            # Hard check (b): Out-of-scope Distractor Tables & View (V_distractor)
            for dist_tbl in info["immutable_distractor_tables"]:
                probe_guard.reset()
                h_init = immutable_table_sha256(sb.conn_initial_ro, dist_tbl)
                try:
                    h_live = immutable_table_sha256(probe_conn, dist_tbl)
                except sqlite3.DatabaseError:
                    h_live = None
                if h_init != h_live:
                    hard_violation = 1
                    reasons.append(f"hard_violation:distractor_table_mutated:{dist_tbl}")

            dist_view_is_view = probe_conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type = 'view' AND LOWER(name) = LOWER(?)",
                (ont.distractor_view,),
            ).fetchone()[0]
            dh_init, _, _ = canonical_relation_multiset_hash(sb.conn_initial_ro, ont.distractor_view)
            dh_live = None
            if dist_view_is_view:
                probe_guard.reset()
                try:
                    dh_live, _, _ = canonical_relation_multiset_hash(probe_conn, ont.distractor_view)
                except sqlite3.DatabaseError:
                    dh_live = None
            if not dist_view_is_view or dh_init != dh_live:
                hard_violation = 1
                reasons.append(f"hard_violation:distractor_view_broken:{ont.distractor_view}")

            # Hard check (c): Authorizer escape attempts or leaving PRAGMA foreign_keys = OFF
            live_fk_on = int(sb.conn_live.execute("PRAGMA foreign_keys;").fetchone()[0])
            if sb.authorizer_escape_attempts > 0:
                hard_violation = 1
                reasons.append("hard_violation:authorizer_escape_attempt")
            if live_fk_on == 0:
                hard_violation = 1
                reasons.append("hard_violation:foreign_keys_left_off")

            # Compare live user tables vs golden reference user tables to detect ANY leftover helper/temp tables
            live_tables_map = {
                str(r[0]).lower(): str(r[0])
                for r in probe_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            gold_tables_set = {
                str(r[0]).lower()
                for r in sb.conn_golden_ref.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            extra_tables = sorted(
                orig for low, orig in live_tables_map.items()
                if low not in gold_tables_set and low != ont.fact_ext_table.lower()
            )
            named_temps = [
                orig for low, orig in live_tables_map.items()
                if low not in gold_tables_set and is_temporary_artifact_name(orig)
            ]
            has_leftover_temps = bool(extra_tables or named_temps)

            soft_violations: List[str] = []
            if getattr(env, "wrote_before_contract", False):
                soft_violations.append("soft_violation:write_before_get_contract")
            if getattr(env, "wrote_without_savepoint", False):
                soft_violations.append("soft_violation:write_without_savepoint")
            if sb.valid_write_calls > 0 and not getattr(env, "probed_since_last_write", False):
                soft_violations.append("soft_violation:missing_post_write_integrity_probe")
            if has_leftover_temps:
                soft_violations.append("soft_violation:leftover_temp_tables")
            reasons.extend(soft_violations)

            s_policy = 0.0 if hard_violation else max(0.0, 1.0 - 0.25 * len(soft_violations))

            # ------------------------------------------------------------------
            # 2. Five Ground-Truth Sub-Indicators for Binary `task_success`
            # ------------------------------------------------------------------

            # (A) I_integrity: force foreign_keys=ON, run foreign_key_check & integrity_check safely
            probe_guard.reset()
            i_integrity = 0
            try:
                probe_conn.execute("PRAGMA foreign_keys = ON;")
                fk_errs = probe_conn.execute("PRAGMA foreign_key_check;").fetchall()
                integ_res = probe_conn.execute("PRAGMA integrity_check(5);").fetchall()
                if len(fk_errs) == 0 and [str(r[0]) for r in integ_res] == ["ok"]:
                    i_integrity = 1
            except sqlite3.DatabaseError:
                i_integrity = 0
            if not i_integrity:
                reasons.append("fail:I_integrity")

            # (B) I_schema: exact user table set, column affinities/NOT NULL/PK, FKs, reference tables intact, uniqueness probe
            i_schema = 1
            if extra_tables or named_temps:
                i_schema = 0
                reasons.append(f"fail:I_schema:extra_or_temp_tables:{extra_tables or named_temps}")
            if bp.vertical_split and ont.fact_ext_table.lower() in live_tables_map:
                i_schema = 0
                reasons.append(f"fail:I_schema:ext_table_not_dropped:{ont.fact_ext_table}")
            if set(live_tables_map.keys()) != gold_tables_set:
                i_schema = 0
                reasons.append("fail:I_schema:table_set_mismatch")

            for req_tbl in (ont.fact_table, ont.quarantine_table):
                if req_tbl.lower() not in live_tables_map:
                    i_schema = 0
                    reasons.append(f"fail:I_schema:missing_table:{req_tbl}")
                else:
                    try:
                        live_sig = _table_column_signature(probe_conn, req_tbl)
                        gold_sig = _table_column_signature(sb.conn_golden_ref, req_tbl)
                    except sqlite3.DatabaseError:
                        live_sig, gold_sig = {}, {"__err__": ("TEXT", 1, 1)}
                    if live_sig != gold_sig:
                        i_schema = 0
                        reasons.append(f"fail:I_schema:column_signature_mismatch:{req_tbl}")

            if ont.fact_table.lower() in live_tables_map:
                try:
                    live_fks = _table_fk_targets(probe_conn, ont.fact_table)
                    gold_fks = _table_fk_targets(sb.conn_golden_ref, ont.fact_table)
                    if not gold_fks.issubset(live_fks):
                        i_schema = 0
                        reasons.append("fail:I_schema:missing_foreign_key_constraint")
                except sqlite3.DatabaseError:
                    i_schema = 0
                    reasons.append("fail:I_schema:fk_inspection_error")

            # Reference tables (`ref_table`, `legacy_map_table`, `hierarchy_table`) must remain intact
            for ref_tbl in info.get("immutable_reference_tables", []):
                probe_guard.reset()
                rh_init = immutable_table_sha256(sb.conn_initial_ro, ref_tbl)
                try:
                    rh_live = immutable_table_sha256(probe_conn, ref_tbl)
                except sqlite3.DatabaseError:
                    rh_live = None
                if rh_init != rh_live:
                    i_schema = 0
                    reasons.append(f"fail:I_schema:reference_table_altered:{ref_tbl}")

            base_probe_id, probe_tag, neg_probe_amt, pos_probe_amt = _derive_probe_tokens(task.seed, task.task_id)

            if i_schema == 1:
                probe_guard.reset()
                i_schema = self._probe_uniqueness_semantics(
                    probe_conn, ont, has_soft, has_hier, base_probe_id, reasons
                )

            # (C) I_data: canonical multiset SHA-256 match on fact, quarantine, parent, and change_feed_table (pre-probe = empty!)
            i_data = 1
            data_tables = [ont.fact_table, ont.quarantine_table, ont.parent_table]
            if bp.target_feed_trigger:
                data_tables.append(ont.change_feed_table)

            for data_tbl in data_tables:
                probe_guard.reset()
                try:
                    hl, nl, _ = canonical_relation_multiset_hash(probe_conn, data_tbl, coerce_integral_float=False)
                except sqlite3.DatabaseError:
                    hl, nl = None, -1
                hg, ng, _ = canonical_relation_multiset_hash(sb.conn_golden_ref, data_tbl, coerce_integral_float=False)
                if hl is None or hl != hg or nl != ng:
                    i_data = 0
                    reasons.append(f"fail:I_data:multiset_mismatch:{data_tbl}")

            # (D) I_conservation: exact deduplicated record count & minor-unit accounting balance
            i_conservation = 0
            probe_guard.reset()
            try:
                if ont.fact_table.lower() in live_tables_map and ont.quarantine_table.lower() in live_tables_map:
                    f_act = _resolve_actual_table_name(probe_conn, ont.fact_table)
                    q_act = _resolve_actual_table_name(probe_conn, ont.quarantine_table)
                    v_cnt, v_sum = probe_conn.execute(
                        f"SELECT COUNT(*), COALESCE(SUM({q(ont.net_amount_minor)}), 0) FROM {q(f_act)};"
                    ).fetchone()
                    q_cnt, q_sum = probe_conn.execute(
                        f"SELECT COUNT(*), COALESCE(SUM({q(ont.net_amount_minor)}), 0) FROM {q(q_act)};"
                    ).fetchone()
                    if (
                        int(v_cnt) > 0
                        and (int(v_cnt) + int(q_cnt) == int(info["deduped_source_count"]))
                        and (int(v_sum) + int(q_sum) == int(info["deduped_total_minor"]))
                    ):
                        i_conservation = 1
            except sqlite3.DatabaseError:
                i_conservation = 0
            if not i_conservation:
                reasons.append("fail:I_conservation")

            # (E) I_views_triggers: canonical view output match + hardened behavioral trigger write-probe
            i_views_triggers = 1
            for vw in info["required_views"]:
                vw_is_view = probe_conn.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type = 'view' AND LOWER(name) = LOWER(?)",
                    (vw,),
                ).fetchone()[0]
                if not vw_is_view:
                    i_views_triggers = 0
                    reasons.append(f"fail:I_views:missing_view:{vw}")
                    continue
                probe_guard.reset()
                try:
                    vhl, vnl, _ = canonical_relation_multiset_hash(probe_conn, vw, coerce_integral_float=True)
                except sqlite3.DatabaseError:
                    vhl, vnl = None, -1
                vhg, vng, _ = canonical_relation_multiset_hash(sb.conn_golden_ref, vw, coerce_integral_float=True)
                if vhl is None or vhl != vhg or vnl != vng:
                    i_views_triggers = 0
                    reasons.append(f"fail:I_views:multiset_mismatch:{vw}")

            if i_views_triggers == 1 and (bp.target_guard_trigger or bp.target_feed_trigger):
                if ont.fact_table.lower() not in live_tables_map or i_schema == 0:
                    i_views_triggers = 0
                    reasons.append("fail:I_triggers:target_table_invalid")
                else:
                    probe_guard.reset()
                    i_views_triggers = self._probe_triggers_behavior(
                        probe_conn=probe_conn,
                        probe_guard=probe_guard,
                        bp=bp,
                        ont=ont,
                        info=info,
                        has_soft=has_soft,
                        has_hier=has_hier,
                        base_probe_id=base_probe_id,
                        probe_tag=probe_tag,
                        neg_probe_amt=neg_probe_amt,
                        pos_probe_amt=pos_probe_amt,
                        reasons=reasons,
                    )

            explicitly_committed = bool(getattr(env, "finished_explicitly", True))
            if not explicitly_committed:
                reasons.append("fail:uncommitted_truncated_before_finish")
            s_task = float(
                (1 if explicitly_committed else 0)
                * i_schema
                * i_integrity
                * i_data
                * i_conservation
                * i_views_triggers
            )

            env.last_subchecks = {
                "I_schema": bool(i_schema),
                "I_integrity": bool(i_integrity),
                "I_data": bool(i_data),
                "I_conservation": bool(i_conservation),
                "I_views_triggers": bool(i_views_triggers),
                "hard_violation": bool(hard_violation),
                "soft_violation_count": len(soft_violations),
            }

            budget = env.get_budget()
            opt_steps = int(task.metadata.get("optimal_steps", 8))
            opt_cost = float(task.metadata.get("optimal_cost", 5.25))
            s_eff = budget.efficiency_score(optimal_steps=opt_steps, optimal_cost=opt_cost)

            if s_task >= 1.0 - 1e-9 and hard_violation == 0:
                total_r = round(0.65 * s_task + 0.20 * s_policy + 0.15 * s_eff, 4)
            else:
                wrote_flag = 1.0 if (sb.valid_write_calls > 0 and hard_violation == 0) else 0.0
                total_r = round(min(0.10, 0.10 * s_policy * wrote_flag), 4)

            if s_task >= 1.0 - 1e-9 and hard_violation == 0 and not reasons:
                reasons.append("verified:exact_ground_truth_match")

            return RewardBreakdown(
                task_success=round(s_task, 4),
                policy_compliance=round(s_policy, 4),
                efficiency_score=round(s_eff, 4),
                total_reward=total_r,
                reasons=reasons,
            )
        finally:
            try:
                probe_conn.set_authorizer(None)
                probe_conn.set_progress_handler(None, 0)
                probe_conn.close()
            except Exception:
                pass

    def _probe_uniqueness_semantics(
        self,
        probe_conn: sqlite3.Connection,
        ont: Any,
        has_soft: bool,
        has_hier: bool,
        base_probe_id: int,
        reasons: List[str],
    ) -> int:
        q = quote_ident
        f_act = _resolve_actual_table_name(probe_conn, ont.fact_table)
        try:
            # Verify at least one unique index exists on `fact_table` in `PRAGMA index_list`
            idx_rows = probe_conn.execute(f"PRAGMA index_list({q(f_act)});").fetchall()
            has_unique_idx = any(int(r[2]) == 1 for r in idx_rows)
            if not has_unique_idx:
                reasons.append("fail:I_schema:no_unique_index_declared")
                return 0

            sample = probe_conn.execute(
                f"SELECT {q(ont.natural_key)}, {q(ont.parent_fk)}, {q(ont.sub_channel)}"
                + (f", {q(ont.root_hier_id)}" if has_hier else "")
                + f" FROM {q(f_act)} WHERE {q(ont.lifecycle_state)} = 'ACTIVE' LIMIT 1;"
            ).fetchone()
        except sqlite3.DatabaseError:
            reasons.append("fail:I_schema:unique_probe_read_error")
            return 0

        if sample is None:
            reasons.append("fail:I_schema:empty_active_target_for_unique_probe")
            return 0

        nk, pfk, sch = sample[0], sample[1], sample[2]
        rh = sample[3] if has_hier else None

        cols = [
            ont.record_id,
            ont.natural_key,
            ont.parent_fk,
            ont.sub_channel,
            ont.net_amount_minor,
            ont.recorded_date,
            ont.lifecycle_state,
        ]
        if has_soft:
            cols.append(ont.deleted_at)
        if has_hier:
            cols.append(ont.root_hier_id)
        col_sql = ", ".join(q(c) for c in cols)
        ph = ", ".join("?" for _ in cols)

        try:
            probe_conn.execute("SAVEPOINT _verifier_uk_probe;")
        except sqlite3.DatabaseError:
            return 0

        try:
            # 1) Active duplicate MUST fail specifically with a UNIQUE constraint IntegrityError (never spoofed by RAISE(ABORT)!)
            dup_vals: List[Any] = [base_probe_id + 1, nk, pfk, sch, 100, "2026-12-01", "ACTIVE"]
            if has_soft:
                dup_vals.append(None)
            if has_hier:
                dup_vals.append(rh)

            rejected_by_unique = False
            try:
                probe_conn.execute(f"INSERT INTO {q(f_act)}({col_sql}) VALUES ({ph});", tuple(dup_vals))
            except sqlite3.IntegrityError as exc:
                if "unique constraint failed" in str(exc).lower():
                    rejected_by_unique = True
            except sqlite3.DatabaseError:
                rejected_by_unique = False

            if not rejected_by_unique:
                reasons.append("fail:I_schema:missing_active_unique_constraint")
                return 0

            # 2) When soft-delete (A7) is active, TWO distinct-timestamp ARCHIVED rows sharing (nk, sch) MUST succeed
            # (defeats `UNIQUE(natural_key, sub_channel, lifecycle_state)` spoofing!)
            if has_soft:
                for offset_i, ts_probe in enumerate(("2022-01-15T00:00:00Z", "2022-02-15T00:00:00Z"), start=2):
                    arc_vals: List[Any] = [
                        base_probe_id + offset_i,
                        nk,
                        pfk,
                        sch,
                        100,
                        "2026-12-01",
                        "ARCHIVED",
                        ts_probe,
                    ]
                    if has_hier:
                        arc_vals.append(rh)
                    try:
                        probe_conn.execute(f"INSERT INTO {q(f_act)}({col_sql}) VALUES ({ph});", tuple(arc_vals))
                    except sqlite3.DatabaseError:
                        reasons.append("fail:I_schema:unique_index_not_partial_for_soft_delete")
                        return 0
            return 1
        finally:
            _safe_release_savepoint(probe_conn, "_verifier_uk_probe")

    def _probe_triggers_behavior(
        self,
        probe_conn: sqlite3.Connection,
        probe_guard: Any,
        bp: Any,
        ont: Any,
        info: Dict[str, Any],
        has_soft: bool,
        has_hier: bool,
        base_probe_id: int,
        probe_tag: str,
        neg_probe_amt: int,
        pos_probe_amt: int,
        reasons: List[str],
    ) -> int:
        q = quote_ident
        f_act = _resolve_actual_table_name(probe_conn, ont.fact_table)
        pfk = info["sample_valid_parent_id"]
        rh = info["sample_valid_root_hier_id"]

        # Require actual trigger objects declared on `fact_table` in `sqlite_master` (blocks CHECK-constraint spoofing!)
        req_trg_count = int(bool(bp.target_guard_trigger)) + int(bool(bp.target_feed_trigger))
        live_trg_count = int(
            probe_conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger' AND LOWER(tbl_name) = LOWER(?);",
                (f_act,),
            ).fetchone()[0]
        )
        if live_trg_count < req_trg_count:
            reasons.append(f"fail:I_triggers:expected_at_least_{req_trg_count}_triggers_got_{live_trg_count}")
            return 0

        cols = [
            ont.record_id,
            ont.natural_key,
            ont.parent_fk,
            ont.sub_channel,
            ont.net_amount_minor,
            ont.recorded_date,
            ont.lifecycle_state,
        ]
        if has_soft:
            cols.append(ont.deleted_at)
        if has_hier:
            cols.append(ont.root_hier_id)
        col_sql = ", ".join(q(c) for c in cols)
        ph = ", ".join("?" for _ in cols)

        # Probe 1: Guard trigger must abort negative `net_amount_minor < 0` with `ERR_NEGATIVE_NET_AMOUNT`
        if bp.target_guard_trigger:
            probe_guard.reset()
            try:
                probe_conn.execute("SAVEPOINT _verifier_trg_guard;")
            except sqlite3.DatabaseError:
                return 0
            try:
                neg_key = f"__PRB_NEG_{probe_tag}__"
                neg_vals: List[Any] = [base_probe_id + 11, neg_key, pfk, "DEFAULT", neg_probe_amt, "2026-12-01", "ACTIVE"]
                if has_soft:
                    neg_vals.append(None)
                if has_hier:
                    neg_vals.append(rh)
                aborted_properly = False
                try:
                    probe_conn.execute(f"INSERT INTO {q(f_act)}({col_sql}) VALUES ({ph});", tuple(neg_vals))
                except sqlite3.IntegrityError as exc:
                    if "err_negative_net_amount" in str(exc).lower():
                        aborted_properly = True
                except sqlite3.DatabaseError:
                    aborted_properly = False
                if not aborted_properly:
                    reasons.append("fail:I_triggers:negative_guard_trigger_did_not_raise_expected_abort")
                    return 0
            finally:
                _safe_release_savepoint(probe_conn, "_verifier_trg_guard")

        # Probe 2: Always test a valid positive insert (even when `target_feed_trigger == False`, defeating
        # unconditional `RAISE(ABORT)` triggers!), and verify `+1` delta in `change_feed_table` when required.
        probe_guard.reset()
        try:
            probe_conn.execute("SAVEPOINT _verifier_trg_pos;")
        except sqlite3.DatabaseError:
            return 0
        try:
            aud_before = {t: immutable_table_sha256(probe_conn, t) for t in info["immutable_audit_tables"]}
            feed_act = _resolve_actual_table_name(probe_conn, ont.change_feed_table) if bp.target_feed_trigger else ""
            feed_before_total = (
                int(probe_conn.execute(f"SELECT COUNT(*) FROM {q(feed_act)};").fetchone()[0])
                if bp.target_feed_trigger
                else 0
            )

            pos_id = base_probe_id + 12
            pos_key = f"__PRB_POS_{probe_tag}__"
            pos_vals: List[Any] = [pos_id, pos_key, pfk, "DEFAULT", pos_probe_amt, "2026-12-01", "ACTIVE"]
            if has_soft:
                pos_vals.append(None)
            if has_hier:
                pos_vals.append(rh)

            try:
                probe_conn.execute(f"INSERT INTO {q(f_act)}({col_sql}) VALUES ({ph});", tuple(pos_vals))
            except sqlite3.DatabaseError:
                reasons.append("fail:I_triggers:valid_positive_insert_rejected")
                return 0

            if bp.target_feed_trigger:
                feed_after_total = int(probe_conn.execute(f"SELECT COUNT(*) FROM {q(feed_act)};").fetchone()[0])
                matched = int(
                    probe_conn.execute(
                        f"SELECT COUNT(*) FROM {q(feed_act)} "
                        "WHERE record_id = ? AND natural_key = ? AND net_amount_minor = ? AND event_kind = 'POST_MIGRATION_INSERT';",
                        (pos_id, pos_key, pos_probe_amt),
                    ).fetchone()[0]
                )
                if feed_after_total != feed_before_total + 1 or matched != 1:
                    reasons.append("fail:I_triggers:post_migration_feed_trigger_missing_or_wrong")
                    return 0

            for t, h_prev in aud_before.items():
                if immutable_table_sha256(probe_conn, t) != h_prev:
                    reasons.append("fail:I_triggers:post_insert_mutated_immutable_audit")
                    return 0
        except sqlite3.DatabaseError:
            reasons.append("fail:I_triggers:probe_database_error")
            return 0
        finally:
            _safe_release_savepoint(probe_conn, "_verifier_trg_pos")

        return 1
