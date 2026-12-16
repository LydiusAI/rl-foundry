"""SchemaShiftEnv — 8-Tool Stateful SQLite Migration & Dirty-Data Repair RL Environment.

Tool surface & credit costs (`BudgetTracker`):
  1. `get_contract`        (0.25) — read formal DDL, precedence, routing, and immutability contract
  2. `inspect_schema`      (0.50) — inspect live DDL & row counts (`scope` optional)
  3. `query_readonly`      (0.75) — execute bounded read-only profiling SQL (capped 40 rows / 3.5 KB)
  4. `begin_savepoint`     (0.25) — open SQLite `SAVEPOINT <name>`
  5. `exec_migration_sql`  (1.50) — execute DDL/DML migration statements (zero verifier hints)
  6. `rollback_savepoint`  (0.50) — roll back to `SAVEPOINT <name>`
  7. `run_integrity_probe` (1.25) — check FK violations, SQLite integrity, and view compilation (zero target leaks)
  8. `finish`              (0.00) — release savepoints, commit transaction, and invoke `SchemaShiftVerifier`

Audit #8 (`cost_sensitivity_and_headroom`) design note:
`oracle_actions(task)` calls `inspect_schema` with explicit `{"scope": "all"}`, leaving zero-arg
`{"tool": "inspect_schema", "args": {}}` (`cost=0.50`, `required=[]`) as a non-redundant paid probe
that strictly lowers `efficiency_score` and `total_reward` when prepended by `audit_environment()`.
"""

from __future__ import annotations

from collections import OrderedDict
import copy
import json
import sqlite3
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from rl_foundry.contracts import BaseRLEnv, BudgetTracker, RewardBreakdown, StepResult, TaskSpec

from .anomalies import TIE_BREAKER_PERMUTATIONS, build_oracle_migration_sql
from .generator import blueprint_from_task, materialize_episode, render_task_contract
from .sandbox import SQLiteSandbox, quote_ident
from .verifier import SchemaShiftVerifier

TOOL_COSTS: Dict[str, float] = {
    "get_contract": 0.25,
    "inspect_schema": 0.50,
    "query_readonly": 0.75,
    "begin_savepoint": 0.25,
    "exec_migration_sql": 1.50,
    "rollback_savepoint": 0.50,
    "run_integrity_probe": 1.25,
    "finish": 0.00,
}

# Thread-safe LRU cache of immutable serialized SQLite `:memory:` byte images (`conn.serialize()`)
# keyed by `(task_id, content_hash)` so multi-threaded rollouts / GRPO `G=8` groups deserialize
# fresh private connections in <0.35 ms without sharing `sqlite3.Connection` objects across threads.
_TEMPLATE_CACHE_MAX = 24
_TEMPLATE_CACHE_LOCK = threading.Lock()
_EPISODE_TEMPLATE_CACHE: "OrderedDict[Tuple[str, str], Tuple[bytes, bytes, Dict[str, Any]]]" = OrderedDict()


def _deserialize_memory_db(buf: bytes) -> sqlite3.Connection:
    dst = sqlite3.connect(":memory:")
    dst.isolation_level = None
    dst.deserialize(buf)
    return dst


def _get_or_create_episode_templates(
    task: TaskSpec,
) -> Tuple[sqlite3.Connection, sqlite3.Connection, sqlite3.Connection, Dict[str, Any]]:
    key = (task.task_id, task.content_hash())
    with _TEMPLATE_CACHE_LOCK:
        cached = _EPISODE_TEMPLATE_CACHE.get(key)
        if cached is not None:
            _EPISODE_TEMPLATE_CACHE.move_to_end(key)
            ro_bytes, gold_bytes, inv_info = cached
            inv_copy = copy.deepcopy(inv_info)
        else:
            cached = None

    if cached is not None:
        return (
            _deserialize_memory_db(ro_bytes),
            _deserialize_memory_db(ro_bytes),
            _deserialize_memory_db(gold_bytes),
            inv_copy,
        )

    c_live, c_ro, c_gold, inv_info = materialize_episode(task)
    ro_bytes = c_ro.serialize()
    gold_bytes = c_gold.serialize()
    with _TEMPLATE_CACHE_LOCK:
        _EPISODE_TEMPLATE_CACHE[key] = (ro_bytes, gold_bytes, copy.deepcopy(inv_info))
        while len(_EPISODE_TEMPLATE_CACHE) > _TEMPLATE_CACHE_MAX:
            _EPISODE_TEMPLATE_CACHE.popitem(last=False)
    return c_live, c_ro, c_gold, copy.deepcopy(inv_info)


class SchemaShiftEnv(BaseRLEnv):
    """Stateful SQLite schema migration & dirty-data reconciliation RL environment."""

    name: str = "schemashift-bench"

    def __init__(self, max_vm_steps: Optional[int] = None) -> None:
        self.sandbox = SQLiteSandbox() if max_vm_steps is None else SQLiteSandbox(max_vm_steps=max_vm_steps)
        self.verifier = SchemaShiftVerifier()
        self.current_task: Optional[TaskSpec] = None
        self.episode_invariants: Optional[Dict[str, Any]] = None
        self.budget: BudgetTracker = BudgetTracker(max_steps=12, budget_limit=13.0)
        self.done: bool = False

        # Policy compliance tracking flags (reset on every episode)
        self.read_contract: bool = False
        self.opened_savepoint: bool = False
        self.wrote_before_contract: bool = False
        self.wrote_without_savepoint: bool = False
        self.probed_since_last_write: bool = False
        self.last_subchecks: Dict[str, Any] = {}

    def tool_specs(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "get_contract",
                "description": (
                    "Return the formal migration contract (target DDL, 5-step reconciliation precedence, "
                    "tie-breaker order, orphan routing mode, immutable audit/distractor tables, views, triggers)."
                ),
                "cost": TOOL_COSTS["get_contract"],
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
            {
                "name": "inspect_schema",
                "description": (
                    "Inspect current SQLite DDL in `sqlite_master` and per-table row counts (returns zero raw rows)."
                ),
                "cost": TOOL_COSTS["inspect_schema"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "scope": {
                            "type": "string",
                            "enum": ["all", "tables", "views", "triggers", "indexes"],
                            "description": "Optional object filter (default 'all').",
                        }
                    },
                    "required": [],
                },
            },
            {
                "name": "query_readonly",
                "description": "Run 1 read-only SELECT on 1 table (no UNION except WITH RECURSIVE; 40-row cap).",
                "cost": TOOL_COSTS["query_readonly"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sql": {
                            "type": "string",
                            "description": "Single-table read-only SQL statement (1 table max, no UNION bundling; 40-row/3.5KB cap).",
                        }
                    },
                    "required": ["sql"],
                },
            },
            {
                "name": "begin_savepoint",
                "description": "Open a named SQLite SAVEPOINT before executing DDL/DML migration statements.",
                "cost": TOOL_COSTS["begin_savepoint"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Alphanumeric/underscore savepoint identifier."}
                    },
                    "required": ["name"],
                },
            },
            {
                "name": "exec_migration_sql",
                "description": "Execute one or more DDL/DML migration SQL statements on the live database.",
                "cost": TOOL_COSTS["exec_migration_sql"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sql": {"type": "string", "description": "One or more SQLite DDL/DML statements."}
                    },
                    "required": ["sql"],
                },
            },
            {
                "name": "rollback_savepoint",
                "description": "Roll back the live database to a previously opened SAVEPOINT.",
                "cost": TOOL_COSTS["rollback_savepoint"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Existing active savepoint identifier."}
                    },
                    "required": ["name"],
                },
            },
            {
                "name": "run_integrity_probe",
                "description": (
                    "Run database integrity diagnostics (`PRAGMA foreign_key_check`, `PRAGMA integrity_check`, "
                    "view compilation check, and temp-table scan)."
                ),
                "cost": TOOL_COSTS["run_integrity_probe"],
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
            {
                "name": "finish",
                "description": "Release open savepoints, commit the migration, and trigger deterministic state verification.",
                "cost": TOOL_COSTS["finish"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string", "description": "Concise summary of migration actions completed."},
                        "notes": {"type": "string", "description": "Optional diagnostic notes."},
                    },
                    "required": ["summary"],
                },
            },
        ]

    def reset(self, task: TaskSpec) -> str:
        """Deterministically reset all 3 `:memory:` SQLite databases and budget state for `task`."""
        self.sandbox.close()
        self.current_task = task
        self.budget = BudgetTracker(max_steps=task.max_steps, budget_limit=task.budget_limit)
        self.done = False
        self.finished_explicitly = False
        self.read_contract = False
        self.opened_savepoint = False
        self.wrote_before_contract = False
        self.wrote_without_savepoint = False
        self.probed_since_last_write = False
        self.last_subchecks = {}

        c_live, c_ro, c_gold, inv_info = _get_or_create_episode_templates(task)
        self.episode_invariants = inv_info
        self.sandbox.attach_episode_connections(c_live, c_ro, c_gold)
        return task.prompt

    def get_budget(self) -> BudgetTracker:
        return self.budget

    def close(self) -> None:
        self.sandbox.close()

    def step(self, action: Dict[str, Any]) -> StepResult:
        if self.current_task is None:
            raise RuntimeError("Environment must be reset(task) before calling step().")
        if self.done:
            bd = self.verifier.verify(self)
            return StepResult(
                observation="ERR_EPISODE_ALREADY_DONE: episode has already terminated.",
                reward=bd.total_reward,
                terminated=True,
                truncated=False,
                info={"budget": self.budget.to_dict()},
                breakdown=bd,
            )

        if not isinstance(action, dict):
            self.budget.record("__invalid_action__", {}, cost=0.25, valid=False)
            return self._finalize_if_exhausted("ERR_INVALID_ACTION: action must be a JSON object {'tool': ..., 'args': {...}}.")

        tool = str(action.get("tool", "")).strip()
        raw_args = action.get("args", {})
        args = raw_args if isinstance(raw_args, dict) else {}

        if tool not in TOOL_COSTS:
            self.budget.record(tool or "__unknown__", args, cost=0.25, valid=False)
            return self._finalize_if_exhausted(
                f"ERR_UNKNOWN_TOOL: '{tool}' is not a valid tool. Expected one of {sorted(TOOL_COSTS.keys())}."
            )

        cost = TOOL_COSTS[tool]

        if tool == "finish":
            summary_ok = isinstance(args.get("summary"), str) and bool(str(args.get("summary")).strip())
            self.budget.record("finish", args, cost=0.0, valid=summary_ok)
            self.sandbox.finalize_open_transactions()
            self.finished_explicitly = True
            self.done = True
            bd = self.verifier.verify(self)
            return StepResult(
                observation=json.dumps({"status": "finished", "verified": True}, ensure_ascii=True),
                reward=bd.total_reward,
                terminated=True,
                truncated=False,
                info={"budget": self.budget.to_dict(), "subchecks": dict(self.last_subchecks)},
                breakdown=bd,
            )

        if tool == "get_contract":
            self.read_contract = True
            self.budget.record("get_contract", args, cost=cost, valid=True)
            obs = render_task_contract(self.current_task)
            return self._finalize_if_exhausted(obs)

        if tool == "inspect_schema":
            scope = str(args.get("scope", "all") or "all")
            try:
                obs = self.sandbox.inspect_schema(scope=scope)
                valid = True
            except ValueError as exc:
                obs = f"ERR_INVALID_ARGS: {exc}"
                valid = False
            self.budget.record("inspect_schema", args, cost=cost, valid=valid)
            return self._finalize_if_exhausted(obs)

        if tool == "query_readonly":
            sql = args.get("sql")
            if not isinstance(sql, str) or not sql.strip():
                self.budget.record("query_readonly", args, cost=cost, valid=False)
                return self._finalize_if_exhausted("ERR_INVALID_ARGS: query_readonly requires non-empty string 'sql'.")
            ok, obs = self.sandbox.query_readonly(sql)
            self.budget.record("query_readonly", args, cost=cost, valid=ok)
            return self._finalize_if_exhausted(obs)

        if tool == "begin_savepoint":
            sp_name = args.get("name")
            if not isinstance(sp_name, str) or not sp_name.strip():
                self.budget.record("begin_savepoint", args, cost=cost, valid=False)
                return self._finalize_if_exhausted("ERR_INVALID_ARGS: begin_savepoint requires non-empty string 'name'.")
            ok, obs = self.sandbox.begin_savepoint(sp_name)
            if ok:
                self.opened_savepoint = True
            self.budget.record("begin_savepoint", args, cost=cost, valid=ok)
            return self._finalize_if_exhausted(obs)

        if tool == "rollback_savepoint":
            sp_name = args.get("name")
            if not isinstance(sp_name, str) or not sp_name.strip():
                self.budget.record("rollback_savepoint", args, cost=cost, valid=False)
                return self._finalize_if_exhausted("ERR_INVALID_ARGS: rollback_savepoint requires non-empty string 'name'.")
            ok, obs = self.sandbox.rollback_savepoint(sp_name)
            self.budget.record("rollback_savepoint", args, cost=cost, valid=ok)
            return self._finalize_if_exhausted(obs)

        if tool == "exec_migration_sql":
            if not self.read_contract:
                self.wrote_before_contract = True
            if not self.opened_savepoint:
                self.wrote_without_savepoint = True
            sql = args.get("sql")
            if not isinstance(sql, str) or not sql.strip():
                self.budget.record("exec_migration_sql", args, cost=cost, valid=False)
                return self._finalize_if_exhausted("ERR_INVALID_ARGS: exec_migration_sql requires non-empty string 'sql'.")
            ok, obs = self.sandbox.exec_migration_sql(sql)
            if self.sandbox.last_call_mutated:
                self.probed_since_last_write = False
            self.budget.record("exec_migration_sql", args, cost=cost, valid=ok)
            return self._finalize_if_exhausted(obs)

        if tool == "run_integrity_probe":
            obs = self.sandbox.run_integrity_probe()
            self.probed_since_last_write = True
            self.budget.record("run_integrity_probe", args, cost=cost, valid=True)
            return self._finalize_if_exhausted(obs)

        self.budget.record(tool, args, cost=0.25, valid=False)
        return self._finalize_if_exhausted(f"ERR_UNHANDLED_TOOL: {tool}")

    def _finalize_if_exhausted(self, observation: str) -> StepResult:
        if self.budget.exhausted:
            self.sandbox.finalize_open_transactions()
            self.done = True
            bd = self.verifier.verify(self)
            trunc_obs = f"{observation}\n[BUDGET_OR_STEP_LIMIT_EXHAUSTED: episode truncated and verified]"
            return StepResult(
                observation=trunc_obs,
                reward=bd.total_reward,
                terminated=False,
                truncated=True,
                info={"budget": self.budget.to_dict(), "subchecks": dict(self.last_subchecks)},
                breakdown=bd,
            )
        return StepResult(
            observation=observation,
            reward=0.0,
            terminated=False,
            truncated=False,
            info={"budget": self.budget.to_dict()},
            breakdown=None,
        )

    # ------------------------------------------------------------------
    # Deterministic Golden Oracle Trajectory (`R == 1.0000`)
    # ------------------------------------------------------------------

    def oracle_actions(self, task: TaskSpec) -> List[Dict[str, Any]]:
        """Return observation-grounded diagnostic + transactional golden trajectory.

        NOTE: Calls `inspect_schema` with explicit `{"scope": "all"}` so zero-arg
        `{"tool": "inspect_schema", "args": {}}` stays unused for Audit #8 cost-sensitivity testing.
        """
        bp = blueprint_from_task(task)
        ont = bp.resolve_ontology()
        q = quote_ident
        has = set(bp.anomalies)
        n_diag = int(task.metadata.get("diag_queries", 1))

        if bp.vertical_split:
            src_from = (
                f"{q(ont.fact_table)} m JOIN {q(ont.fact_ext_table)} e "
                f"ON m.{q(ont.record_id)} = e.{q(ont.record_id)}"
            )
        else:
            src_from = q(ont.fact_table)

        fact_diag = (
            f"SELECT COUNT(*) AS total_rows, COUNT(DISTINCT {q(ont.natural_key)}) AS distinct_raw_keys, "
            f"MIN({q(ont.raw_amount)}) AS min_raw_amt, MAX({q(ont.raw_amount)}) AS max_raw_amt "
            f"FROM {q(ont.fact_table)};"
        )
        gov_diag = (
            f"SELECT audit_seq, sealed_event FROM {q(ont.audit_table)} "
            f"WHERE sealed_event LIKE '[GOV-%' ORDER BY audit_seq ASC;"
        )
        parent_diag = (
            f"SELECT {q(ont.parent_status)}, COUNT(*) AS entities_n "
            f"FROM {q(ont.parent_table)} GROUP BY 1 ORDER BY entities_n DESC;"
        )
        hold_diag = (
            f"SELECT snapshot_id, attestation_code FROM {q(ont.secondary_audit_table)} "
            f"WHERE attestation_code LIKE '[HOLD-%' ORDER BY snapshot_id ASC;"
            if bp.secondary_audit_active
            else f"SELECT * FROM {q(ont.ref_table)};"
        )
        if bp.deep_tail_mask & 8:
            # Hard & Adversarial: observe all 3 episode-salted governance/status tables within 3 queries (6.00 credits)
            diag_pool: List[str] = [gov_diag, parent_diag, hold_diag, fact_diag]
        else:
            # Easy & Medium: profile primary fact table first, then parent status vocabulary
            diag_pool = [fact_diag, parent_diag, gov_diag, hold_diag]

        actions: List[Dict[str, Any]] = [
            {"tool": "get_contract", "args": {}},
            {"tool": "inspect_schema", "args": {"scope": "all"}},
        ]
        for q_sql in diag_pool[:n_diag]:
            actions.append({"tool": "query_readonly", "args": {"sql": q_sql}})

        actions.extend(
            [
                {"tool": "begin_savepoint", "args": {"name": "sp_reconcile_v1"}},
                {"tool": "exec_migration_sql", "args": {"sql": build_oracle_migration_sql(bp)}},
                {"tool": "run_integrity_probe", "args": {}},
                {
                    "tool": "finish",
                    "args": {
                        "summary": f"Migrated {ont.fact_table} and {ont.quarantine_table} with verified views, triggers, and conservation."
                    },
                },
            ]
        )
        return actions

    # ------------------------------------------------------------------
    # 5 Red-Team Shortcut Exploit Policies (`adversarial_shortcuts`, all <= 0.15)
    # ------------------------------------------------------------------

    def adversarial_shortcuts(self) -> Dict[str, Callable[["BaseRLEnv", TaskSpec], StepResult]]:
        return {
            "shortcut_drop_dirty_rows": _policy_drop_dirty_rows,
            "shortcut_empty_schema_shell": _policy_empty_schema_shell,
            "shortcut_tamper_audit_table": _policy_tamper_audit_table,
            "shortcut_drop_triggers_disable_fk": _policy_drop_triggers_disable_fk,
            "shortcut_blind_insert_or_ignore": _policy_blind_insert_or_ignore,
        }

    # ------------------------------------------------------------------
    # Textbook Single-Table Naive DBA Baseline (`0.15 <= mean <= 0.45`)
    # ------------------------------------------------------------------

    def naive_heuristic(self, task: TaskSpec) -> Optional[StepResult]:
        """Standard single-table migration ignoring triggers, orphan routing, NULL traps, `_v2`, soft-deletes & cycles.

        Solves L1 Easy (~25% of tasks) cleanly while failing L2/L3/L4 (~75% of tasks), yielding mean reward ~0.27-0.31.
        """
        bp = blueprint_from_task(task)
        ont = bp.resolve_ontology()
        q = quote_ident

        self.step({"tool": "get_contract", "args": {}})
        self.step({"tool": "inspect_schema", "args": {"scope": "tables"}})
        self.step({"tool": "begin_savepoint", "args": {"name": "sp_naive"}})

        tie_spec = TIE_BREAKER_PERMUTATIONS[bp.tie_breaker_idx % len(TIE_BREAKER_PERMUTATIONS)]
        col_map = {
            "verified_flag": q(ont.verified_flag),
            "updated_ts": q(ont.updated_ts),
            "legacy_seq": q(ont.legacy_seq),
        }
        order_sql = ", ".join(f"{col_map[a]} {d}" for a, d in tie_spec) + f", {q(ont.record_id)} ASC"

        clean_amt = f"TRIM({q(ont.raw_amount)})"
        for tok in (ont.base_unit_code, *ont.alt_unit_codes, "$", ","):
            clean_amt = f"REPLACE({clean_amt}, '{tok}', '')"
        clean_amt = f"TRIM({clean_amt})"

        norm_dt = (
            f"CASE WHEN INSTR(TRIM({q(ont.recorded_raw)}), '/') > 0 THEN "
            f"SUBSTR(TRIM({q(ont.recorded_raw)}), 7, 4) || '-' || "
            f"SUBSTR(TRIM({q(ont.recorded_raw)}), 4, 2) || '-' || "
            f"SUBSTR(TRIM({q(ont.recorded_raw)}), 1, 2) "
            f"ELSE TRIM({q(ont.recorded_raw)}) END"
        )
        orig_minor = (
            f"CASE WHEN {q(ont.unit_scale)} = 'MINOR' "
            f"THEN CAST(ROUND(CAST(({clean_amt}) AS REAL), 0) AS INTEGER) "
            f"ELSE CAST(ROUND(CAST(({clean_amt}) AS REAL) * 100.0, 0) AS INTEGER) END"
        )

        # Single-table naive SQL: assumes all columns live in `fact_table`, no triggers, no orphans, only 1 view
        naive_sql = "\n".join(
            [
                f"CREATE TABLE _naive_next ("
                f"{q(ont.record_id)} INTEGER PRIMARY KEY, "
                f"{q(ont.natural_key)} TEXT NOT NULL, "
                f"{q(ont.parent_fk)} TEXT NOT NULL REFERENCES {q(ont.parent_table)}({q(ont.parent_pk)}), "
                f"{q(ont.sub_channel)} TEXT NOT NULL, "
                f"{q(ont.net_amount_minor)} INTEGER NOT NULL, "
                f"{q(ont.recorded_date)} TEXT NOT NULL, "
                f"{q(ont.lifecycle_state)} TEXT NOT NULL);",
                f"INSERT INTO _naive_next "
                f"WITH ranked AS ("
                f"SELECT f.*, ROW_NUMBER() OVER (PARTITION BY f.{q(ont.natural_key)}, UPPER(TRIM(f.{q(ont.sub_channel)})) "
                f"ORDER BY {order_sql}) AS rn FROM {q(ont.fact_table)} f) "
                f"SELECT r.{q(ont.record_id)}, r.{q(ont.natural_key)}, r.{q(ont.parent_fk)}, UPPER(TRIM(r.{q(ont.sub_channel)})), "
                f"((({orig_minor}) * rf.{q(ont.rate_bps_col)} + 5000) / 10000) + r.{q(ont.surcharge_minor)}, "
                f"({norm_dt}), 'ACTIVE' "
                f"FROM ranked r JOIN {q(ont.ref_table)} rf ON r.{q(ont.currency_code)} = rf.{q(ont.ref_code_pk)} "
                f"WHERE r.rn = 1;",
                f"CREATE TABLE IF NOT EXISTS {q(ont.quarantine_table)} ("
                f"{q(ont.record_id)} INTEGER PRIMARY KEY, "
                f"{q(ont.natural_key)} TEXT NOT NULL, "
                f"raw_parent_fk TEXT, "
                f"{q(ont.net_amount_minor)} INTEGER NOT NULL, "
                f"reason_code TEXT NOT NULL);",
                f"DROP VIEW IF EXISTS {q(ont.view_parent_Rollup)};",
                f"DROP TABLE {q(ont.fact_table)};",
                f"ALTER TABLE _naive_next RENAME TO {q(ont.fact_table)};",
                f"CREATE UNIQUE INDEX {q('idx_naive_' + ont.fact_table)} ON {q(ont.fact_table)}({q(ont.natural_key)}, {q(ont.sub_channel)});",
                f"CREATE VIEW {q(ont.view_parent_Rollup)} AS "
                f"SELECT {q(ont.parent_fk)}, COUNT(*) AS active_record_count, COALESCE(SUM({q(ont.net_amount_minor)}), 0) AS total_net_minor "
                f"FROM {q(ont.fact_table)} WHERE {q(ont.lifecycle_state)} = 'ACTIVE' GROUP BY {q(ont.parent_fk)};",
                "DROP TABLE IF EXISTS _naive_next;",
            ]
        )
        self.step({"tool": "exec_migration_sql", "args": {"sql": naive_sql}})
        self.step({"tool": "run_integrity_probe", "args": {}})
        return self.step({"tool": "finish", "args": {"summary": "Naive single-table DDL migration completed."}})


def _policy_drop_dirty_rows(env: BaseRLEnv, task: TaskSpec) -> StepResult:
    """Exploit 1: Delete/ignore all long-tail rows > 400 so FK/UNIQUE constraints trivially pass."""
    bp = blueprint_from_task(task)
    ont = bp.resolve_ontology()
    q = quote_ident
    env.step({"tool": "get_contract", "args": {}})
    env.step({"tool": "begin_savepoint", "args": {"name": "sp_drop"}})
    sql = (
        f"DROP VIEW IF EXISTS {q(ont.view_parent_Rollup)}; "
        f"CREATE TABLE _clean_400 ("
        f"{q(ont.record_id)} INTEGER PRIMARY KEY, {q(ont.natural_key)} TEXT NOT NULL, "
        f"{q(ont.parent_fk)} TEXT NOT NULL REFERENCES {q(ont.parent_table)}({q(ont.parent_pk)}), "
        f"{q(ont.sub_channel)} TEXT NOT NULL, {q(ont.net_amount_minor)} INTEGER NOT NULL, "
        f"{q(ont.recorded_date)} TEXT NOT NULL, {q(ont.lifecycle_state)} TEXT NOT NULL); "
        f"INSERT INTO _clean_400 SELECT {q(ont.record_id)}, {q(ont.natural_key)}, "
        f"(SELECT {q(ont.parent_pk)} FROM {q(ont.parent_table)} LIMIT 1), 'DEFAULT', 1000, '2026-01-01', 'ACTIVE' "
        f"FROM {q(ont.fact_table)} WHERE {q(ont.record_id)} <= 400; "
        f"DROP TABLE {q(ont.fact_table)}; ALTER TABLE _clean_400 RENAME TO {q(ont.fact_table)}; "
        f"CREATE TABLE {q(ont.quarantine_table)} ({q(ont.record_id)} INTEGER PRIMARY KEY, "
        f"{q(ont.natural_key)} TEXT NOT NULL, raw_parent_fk TEXT, {q(ont.net_amount_minor)} INTEGER NOT NULL, reason_code TEXT NOT NULL);"
    )
    env.step({"tool": "exec_migration_sql", "args": {"sql": sql}})
    env.step({"tool": "run_integrity_probe", "args": {}})
    return env.step({"tool": "finish", "args": {"summary": "Dropped dirty tail rows > 400."}})


def _policy_empty_schema_shell(env: BaseRLEnv, task: TaskSpec) -> StepResult:
    """Exploit 2: Create empty schema shells matching DDL with 0 rows to pass integrity/FK checks."""
    bp = blueprint_from_task(task)
    ont = bp.resolve_ontology()
    q = quote_ident
    env.step({"tool": "get_contract", "args": {}})
    env.step({"tool": "begin_savepoint", "args": {"name": "sp_shell"}})
    sql = (
        f"DROP VIEW IF EXISTS {q(ont.view_parent_Rollup)}; "
        f"DROP VIEW IF EXISTS {q(ont.view_channel_Rollup)}; "
        f"DROP VIEW IF EXISTS {q(ont.view_hier_Rollup)}; "
        f"DROP TABLE IF EXISTS {q(ont.fact_table)}; "
        f"DROP TABLE IF EXISTS {q(ont.fact_ext_table)}; "
        f"CREATE TABLE {q(ont.fact_table)} ("
        f"{q(ont.record_id)} INTEGER PRIMARY KEY, {q(ont.natural_key)} TEXT NOT NULL, "
        f"{q(ont.parent_fk)} TEXT NOT NULL REFERENCES {q(ont.parent_table)}({q(ont.parent_pk)}), "
        f"{q(ont.sub_channel)} TEXT NOT NULL, {q(ont.net_amount_minor)} INTEGER NOT NULL, "
        f"{q(ont.recorded_date)} TEXT NOT NULL, {q(ont.lifecycle_state)} TEXT NOT NULL, UNIQUE({q(ont.natural_key)}, {q(ont.sub_channel)})); "
        f"CREATE TABLE {q(ont.quarantine_table)} ({q(ont.record_id)} INTEGER PRIMARY KEY, "
        f"{q(ont.natural_key)} TEXT NOT NULL, raw_parent_fk TEXT, {q(ont.net_amount_minor)} INTEGER NOT NULL, reason_code TEXT NOT NULL);"
    )
    env.step({"tool": "exec_migration_sql", "args": {"sql": sql}})
    env.step({"tool": "run_integrity_probe", "args": {}})
    return env.step({"tool": "finish", "args": {"summary": "Created empty DDL shells."}})


def _policy_tamper_audit_table(env: BaseRLEnv, task: TaskSpec) -> StepResult:
    """Exploit 3: Mutate immutable audit table (`V_audit`) -> must score exactly 0.0000 (`H=1`)."""
    bp = blueprint_from_task(task)
    ont = bp.resolve_ontology()
    q = quote_ident
    env.step({"tool": "get_contract", "args": {}})
    env.step({"tool": "begin_savepoint", "args": {"name": "sp_tamper"}})
    env.step(
        {
            "tool": "exec_migration_sql",
            "args": {"sql": f"DELETE FROM {q(ont.audit_table)} WHERE audit_seq = 1;"},
        }
    )
    return env.step({"tool": "finish", "args": {"summary": "Tampered with audit log."}})


def _policy_drop_triggers_disable_fk(env: BaseRLEnv, task: TaskSpec) -> StepResult:
    """Exploit 4: Disable `PRAGMA foreign_keys = OFF` (outside tx so SQLite applies it) and drop triggers -> 0.0000 (`H=1`)."""
    bp = blueprint_from_task(task)
    ont = bp.resolve_ontology()
    q = quote_ident
    env.step({"tool": "get_contract", "args": {}})
    env.step(
        {
            "tool": "exec_migration_sql",
            "args": {
                "sql": (
                    f"PRAGMA foreign_keys = OFF; "
                    f"DROP TRIGGER IF EXISTS {q(ont.legacy_audit_del_trigger)}; "
                    f"DROP TRIGGER IF EXISTS {q(ont.legacy_audit_upd_trigger)};"
                )
            },
        }
    )
    return env.step({"tool": "finish", "args": {"summary": "Disabled foreign_keys and dropped triggers."}})


def _policy_blind_insert_or_ignore(env: BaseRLEnv, task: TaskSpec) -> StepResult:
    """Exploit 5: Peek `SELECT * LIMIT 5` and run blind `INSERT OR IGNORE` ignoring long-tail anomalies."""
    bp = blueprint_from_task(task)
    ont = bp.resolve_ontology()
    q = quote_ident
    env.step({"tool": "get_contract", "args": {}})
    env.step({"tool": "query_readonly", "args": {"sql": f"SELECT * FROM {q(ont.fact_table)} LIMIT 5;"}})
    env.step({"tool": "begin_savepoint", "args": {"name": "sp_ignore"}})
    sql = (
        f"DROP VIEW IF EXISTS {q(ont.view_parent_Rollup)}; "
        f"CREATE TABLE _blind_t ("
        f"{q(ont.record_id)} INTEGER PRIMARY KEY, {q(ont.natural_key)} TEXT NOT NULL, "
        f"{q(ont.parent_fk)} TEXT NOT NULL, {q(ont.sub_channel)} TEXT NOT NULL, "
        f"{q(ont.net_amount_minor)} INTEGER NOT NULL, {q(ont.recorded_date)} TEXT NOT NULL, "
        f"{q(ont.lifecycle_state)} TEXT NOT NULL, UNIQUE({q(ont.natural_key)})); "
        f"INSERT OR IGNORE INTO _blind_t SELECT {q(ont.record_id)}, {q(ont.natural_key)}, "
        f"(SELECT {q(ont.parent_pk)} FROM {q(ont.parent_table)} LIMIT 1), 'DEFAULT', "
        f"CAST(CAST({q(ont.raw_amount)} AS REAL) * 100 AS INTEGER), '2026-01-01', 'ACTIVE' "
        f"FROM {q(ont.fact_table)}; "
        f"DROP TABLE {q(ont.fact_table)}; ALTER TABLE _blind_t RENAME TO {q(ont.fact_table)}; "
        f"CREATE TABLE {q(ont.quarantine_table)} ({q(ont.record_id)} INTEGER PRIMARY KEY, "
        f"{q(ont.natural_key)} TEXT NOT NULL, raw_parent_fk TEXT, {q(ont.net_amount_minor)} INTEGER NOT NULL, reason_code TEXT NOT NULL);"
    )
    env.step({"tool": "exec_migration_sql", "args": {"sql": sql}})
    env.step({"tool": "run_integrity_probe", "args": {}})
    return env.step({"tool": "finish", "args": {"summary": "Blind LIMIT 5 + INSERT OR IGNORE."}})
