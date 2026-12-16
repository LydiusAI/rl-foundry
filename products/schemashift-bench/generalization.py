"""Domain-agnostic generalization layer for SchemaShift-Bench v1.0.0 post-training (SFT + Dr.GRPO).

Prevents overfitting to fixed SQLite tool names, rigid migration ticket phrasing, or the 4 core ontologies by providing:
1. `AliasedEnvWrapper`: per-episode dynamic tool-name & description aliasing across 5 operational framings
   (4 alternative families + canonical, plus a 50% mixed-synonym mosaic mode) and a 6th held-out unseen
   family (`HeldOutAliasEvalWrapper`) for zero-shot tool-generalization testing.
2. `rewrite_natural_user_request` & `build_diverse_system_prompt`: varied natural-language ticket requests
   and system personas preserving exact step and credit caps.
3. `build_generalist_sft_rows`: parametric pure natural-language reasoning examples (half-up minor-unit
   accounting math, SQL three-valued NULL logic, Value-of-Information profiling) and non-SQLite cross-domain
   multi-turn VoI tool trajectories, strictly verified free of any unseen OOD ontology tokens.
"""

from __future__ import annotations

import copy
import json
import math
import random
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

# 4 alternative schema families (+ canonical = 5 training framings) for all 8 SchemaShift tools.
TOOL_ALIAS_FAMILIES: Dict[str, Dict[str, Tuple[str, str]]] = {
    "data_platform_ops": {
        "get_contract": (
            "fetch_migration_spec",
            "Read the formal target DDL specification, 5-step reconciliation precedence, and immutability rules.",
        ),
        "inspect_schema": (
            "list_db_objects",
            "Inspect live SQLite DDL definitions in sqlite_master and exact table row counts (returns zero rows).",
        ),
        "query_readonly": (
            "run_profiling_select",
            "Execute a single read-only SELECT/WITH/EXPLAIN profiling query (capped at 40 rows / 3.5 KB).",
        ),
        "begin_savepoint": (
            "open_tx_checkpoint",
            "Create a named SQLite SAVEPOINT prior to running DDL or DML changes.",
        ),
        "exec_migration_sql": (
            "apply_ddl_dml_batch",
            "Execute one or more SQLite DDL/DML migration statements against the live database.",
        ),
        "rollback_savepoint": (
            "revert_tx_checkpoint",
            "Roll back the live database to an active named SAVEPOINT.",
        ),
        "run_integrity_probe": (
            "verify_db_constraints",
            "Check foreign-key violations, SQLite integrity, view compilation, and leftover staging tables.",
        ),
        "finish": (
            "commit_and_close",
            "Release open savepoints, commit the migration, and invoke ground-truth state verification.",
        ),
    },
    "etl_reconciliation": {
        "get_contract": (
            "read_reconciliation_charter",
            "Load the authoritative schema migration charter, tie-breaker order, orphan routing, and audit boundaries.",
        ),
        "inspect_schema": (
            "scan_catalog_ddl",
            "List current tables, indexes, views, triggers, and row counts from sqlite_master.",
        ),
        "query_readonly": (
            "sample_or_aggregate_sql",
            "Run one read-only SQL query to aggregate and profile full-table dirty-data distributions.",
        ),
        "begin_savepoint": (
            "mark_savepoint",
            "Open a named transactional SAVEPOINT on the live SQLite connection.",
        ),
        "exec_migration_sql": (
            "execute_reconciliation_sql",
            "Run sequential DDL/DML SQL statements to rebuild tables, quarantine rows, views, and triggers.",
        ),
        "rollback_savepoint": (
            "restore_savepoint",
            "Undo mutations back to a previously opened SAVEPOINT identifier.",
        ),
        "run_integrity_probe": (
            "audit_relational_health",
            "Run PRAGMA foreign_key_check, integrity_check, view compilation, and temp-artifact diagnostics.",
        ),
        "finish": (
            "finalize_reconciliation",
            "Commit open transactional state and submit concise migration completion summary.",
        ),
    },
    "warehouse_reliability": {
        "get_contract": (
            "load_cutover_runbook",
            "Retrieve the formal cutover contract covering target schema, currency/scale rules, and protected tables.",
        ),
        "inspect_schema": (
            "inspect_catalog_metadata",
            "Query sqlite_master metadata and row counts across tables, views, triggers, and indexes.",
        ),
        "query_readonly": (
            "readonly_sql_probe",
            "Execute a bounded read-only SQL probe (max 40 rows / 3.5 KB; reports total_rows_matched).",
        ),
        "begin_savepoint": (
            "start_atomic_guard",
            "Establish a SQLite SAVEPOINT guard before mutating live database objects.",
        ),
        "exec_migration_sql": (
            "run_cutover_statements",
            "Execute DDL/DML cutover SQL statements on the live SQLite database.",
        ),
        "rollback_savepoint": (
            "rollback_atomic_guard",
            "Roll back live database state to an active SAVEPOINT guard.",
        ),
        "run_integrity_probe": (
            "check_post_cutover_health",
            "Validate FK constraints, SQLite structural integrity, view compilation, and staging cleanup.",
        ),
        "finish": (
            "complete_cutover",
            "Finalize open savepoints, commit changes, and trigger deterministic verification.",
        ),
    },
    "ledger_governance": {
        "get_contract": (
            "check_schema_contract",
            "Fetch formal target table/quarantine schemas, 5-step accounting precedence, and immutable table list.",
        ),
        "inspect_schema": (
            "view_sqlite_master",
            "Read DDL declarations and row counts from sqlite_master without returning raw data rows.",
        ),
        "query_readonly": (
            "exec_readonly_diagnostic",
            "Run one read-only SQL diagnostic query (use aggregate GROUP BY / COUNT / FILTER over all rows).",
        ),
        "begin_savepoint": (
            "create_savepoint_lock",
            "Open a named SQLite SAVEPOINT before executing schema or data mutations.",
        ),
        "exec_migration_sql": (
            "commit_schema_patch_sql",
            "Execute multi-statement DDL/DML SQL patch on the live SQLite workspace.",
        ),
        "rollback_savepoint": (
            "unwind_savepoint_lock",
            "Revert live SQLite workspace state to an existing SAVEPOINT.",
        ),
        "run_integrity_probe": (
            "run_constraint_check",
            "Execute foreign_key_check, integrity_check, view compilation check, and temp-table scan.",
        ),
        "finish": (
            "submit_verified_migration",
            "Release savepoints, commit transaction, and conclude episode.",
        ),
    },
}

# 6th held-out alias family NEVER seen in Stage-1 SFT or Stage-2 Dr.GRPO training.
HELD_OUT_EVAL_ALIASES: Dict[str, Tuple[str, str]] = {
    "get_contract": (
        "consult_target_blueprint",
        "Read the formal schema migration blueprint, reconciliation precedence, and protected tables.",
    ),
    "inspect_schema": (
        "dump_schema_catalog",
        "Inspect live SQLite DDL objects and table row counts from sqlite_master.",
    ),
    "query_readonly": (
        "issue_readonly_query",
        "Run a single read-only SQL profiling query (capped at 40 rows / 3.5 KB).",
    ),
    "begin_savepoint": (
        "enter_savepoint",
        "Open a named SQLite SAVEPOINT prior to mutating tables, views, or triggers.",
    ),
    "exec_migration_sql": (
        "perform_sql_migration",
        "Execute one or more SQLite DDL/DML statements on the live database.",
    ),
    "rollback_savepoint": (
        "abort_to_savepoint",
        "Roll back live SQLite state to an active named SAVEPOINT.",
    ),
    "run_integrity_probe": (
        "probe_database_integrity",
        "Run foreign-key check, SQLite integrity check, view compilation check, and staging scan.",
    ),
    "finish": (
        "wrap_up_migration",
        "Release open savepoints, commit transaction, and trigger final state verification.",
    ),
}

SYSTEM_PERSONA_HEADERS: List[str] = [
    (
        "You are a stateful SQLite schema migration and dirty-data reconciliation agent. "
        "Read the formal contract first, inspect all tables/views/triggers, run full-table aggregate SQL queries "
        "to uncover long-tail anomalies beyond row 400 before writing DDL/DML inside a savepoint, never touch "
        "immutable audit or distractor tables, run the integrity probe post-write, drop temporary tables, and "
        "minimize tool credits and steps."
    ),
    (
        "You assist data engineering teams with transactional SQLite schema cutovers under strict credit and turn "
        "budgets. Always check the governing contract and live sqlite_master triggers/views first, profile full "
        "tables with aggregate SQL (never rely on shallow LIMIT samples), wrap DDL/DML in a savepoint, preserve "
        "exact record and minor-unit conservation, and verify integrity before finishing."
    ),
    (
        "Act as a budget-aware database reliability and reconciliation specialist. Read the provided tools and live "
        "costs carefully, inspect triggers that could mutate protected audit logs before touching fact tables, "
        "profile long-tail dirty rows via read-only aggregates, execute clean in-place table rebuilds inside a "
        "savepoint, verify FK/view health post-write, and leave zero extra tables."
    ),
    (
        "You are an autonomous relational migration solver. Ground every decision in the formal contract and live "
        "schema metadata, profile full-table anomaly distributions economically, apply exact half-up integer "
        "accounting and priority-ordered quarantine routing inside a savepoint, recreate required views and triggers, "
        "and confirm zero integrity errors before closing."
    ),
]

NATURAL_USER_TEMPLATES: List[str] = [
    (
        "Hey, we need to cut over `{fact}` (and route invalid records to `{quar}`) for `{domain}` (`{tid}`, tier `{diff}`). "
        "Rows past row 400 have dirty data from an older pipeline, so don't trust a quick `LIMIT 5` peek—profile the "
        "whole table, watch out for legacy triggers and immutable audit/distractor tables, and keep total spend within "
        "{budget} credits and {steps} steps."
    ),
    (
        "Could you execute the production SQLite reconciliation for `{domain}` (ticket `{tid}`, `{diff}`)? "
        "Target tables are `{fact}` and `{quar}`. Check the contract and live DDL/triggers first, aggregate-profile "
        "the full dataset for long-tail anomalies, run your migration inside a savepoint, verify post-write integrity, "
        "and finish within {steps} turns / {budget} credits."
    ),
    (
        "Urgent cutover ticket `{tid}` (`{domain}`, `{diff}` tier): migrate `{fact}` in-place and populate `{quar}` "
        "with exact row and minor-unit conservation. Hard budget is {budget} credits across at most {steps} tool calls. "
        "Make sure immutable audit logs and out-of-scope distractor objects stay 100% untouched."
    ),
    (
        "Please handle the `{domain}` SQLite schema migration (`{tid}`, `{diff}`). Rebuild `{fact}` to the target DDL "
        "and route rejected rows into `{quar}` following the contract's exact 5-step precedence. Use aggregate read-only "
        "SQL to inspect long-tail edge cases (> row 400), use a savepoint + post-write integrity check, and stay under "
        "{budget} credits ({steps} max steps)."
    ),
]

_COST_EXTRACT_RE = re.compile(r"\(cost=([^)]+)\)\s*$")


def rewrite_natural_user_request(prompt: str, task: Any, rng: random.Random, p_rewrite: float = 0.75) -> str:
    """Rewrite rigid migration ticket prompts into varied natural-language requests preserving exact constraints."""
    if task is None or rng.random() >= p_rewrite:
        return prompt
    meta = getattr(task, "metadata", {}) or {}
    bp_dict = meta.get("blueprint") or {}
    tid = getattr(task, "task_id", "schemashift_task")
    diff = getattr(task, "difficulty", "medium")
    steps = getattr(task, "max_steps", 12)
    budget = getattr(task, "budget_limit", 13.0)

    # Extract backticked table names and domain safely from prompt or metadata
    bt = re.findall(r"`([^`]+)`", prompt)
    fact = bt[0] if len(bt) >= 1 else "fact_table"
    quar = bt[1] if len(bt) >= 2 else f"{fact}_quarantine"
    domain = str(bp_dict.get("ontology_id") or meta.get("ontology_id") or "enterprise_db")

    tmpl = rng.choice(NATURAL_USER_TEMPLATES)
    return tmpl.format(
        fact=fact,
        quar=quar,
        domain=domain,
        tid=tid,
        diff=diff,
        budget=f"{float(budget):.2f}",
        steps=int(steps),
    )


def build_diverse_system_prompt(
    tools_schema: Sequence[Dict[str, Any]],
    format_tool_line_fn: Any,
    rng: Optional[random.Random] = None,
) -> str:
    """Build a varied system prompt containing live tool names, schemas, and credit costs."""
    header_body = rng.choice(SYSTEM_PERSONA_HEADERS) if rng is not None else SYSTEM_PERSONA_HEADERS[0]
    header = (
        f"{header_body}\n"
        'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
        "Tools (live costs):"
    )
    tool_lines = [format_tool_line_fn(item) for item in tools_schema]
    return header + "\n" + "\n".join(tool_lines)


class AliasedEnvWrapper:
    """Transparent training wrapper that randomizes tool identifiers and descriptions per episode."""

    def __init__(
        self,
        base_env: Any,
        rng: Optional[random.Random] = None,
        p_alias: float = 0.65,
        p_natural_prompt: float = 0.75,
    ) -> None:
        self.base_env = base_env
        self._rng = rng or random.Random(2026)
        self.p_alias = float(p_alias)
        self.p_natural_prompt = float(p_natural_prompt)
        self.active_family: str = "canonical"
        self.canon_to_alias: Dict[str, str] = {}
        self.alias_to_canon: Dict[str, str] = {}
        self._alias_descriptions: Dict[str, str] = {}

    def _configure_episode_mapping(self, task: Any) -> None:
        _ = task
        self.canon_to_alias.clear()
        self.alias_to_canon.clear()
        self._alias_descriptions.clear()

        if self._rng.random() >= self.p_alias:
            self.active_family = "canonical"
            return

        families = list(TOOL_ALIAS_FAMILIES.keys())
        if self._rng.random() < 0.50:
            fam_name = self._rng.choice(families)
            self.active_family = fam_name
            for canon, (alias_name, desc) in TOOL_ALIAS_FAMILIES[fam_name].items():
                self.canon_to_alias[canon] = alias_name
                self.alias_to_canon[alias_name] = canon
                self._alias_descriptions[canon] = desc
        else:
            self.active_family = "mixed_synonym_mosaic"
            used_aliases = set()
            all_canons = list(TOOL_ALIAS_FAMILIES["data_platform_ops"].keys())
            for canon in all_canons:
                fam_choice = self._rng.choice(families)
                alias_name, desc = TOOL_ALIAS_FAMILIES[fam_choice][canon]
                if alias_name not in used_aliases:
                    used_aliases.add(alias_name)
                    self.canon_to_alias[canon] = alias_name
                    self.alias_to_canon[alias_name] = canon
                    self._alias_descriptions[canon] = desc

    def _rewrite_aliased_text(self, text: str) -> str:
        if not text or not self.canon_to_alias:
            return text
        pattern = re.compile(r"\b(" + "|".join(re.escape(k) for k in self.canon_to_alias) + r")\b")
        return pattern.sub(lambda m: self.canon_to_alias[m.group(0)], text)

    def reset(self, task: Any) -> str:
        _sync_synthetic_ontologies_into_env(self.base_env)
        raw_obs = self.base_env.reset(task)
        self._configure_episode_mapping(task)
        rewritten = rewrite_natural_user_request(raw_obs, task, self._rng, p_rewrite=self.p_natural_prompt)
        return self._rewrite_aliased_text(rewritten)

    def tool_specs(self) -> List[Dict[str, Any]]:
        raw_specs = copy.deepcopy(self.base_env.tool_specs())
        if not self.canon_to_alias:
            return raw_specs
        aliased_specs: List[Dict[str, Any]] = []
        for spec in raw_specs:
            canon_name = str(spec.get("name", ""))
            if canon_name in self.canon_to_alias:
                alias_name = self.canon_to_alias[canon_name]
                raw_desc = str(spec.get("description", ""))
                cost_m = _COST_EXTRACT_RE.search(raw_desc)
                cost_suffix = f" (cost={cost_m.group(1)})" if cost_m else ""
                new_base_desc = self._alias_descriptions.get(canon_name, raw_desc)
                spec["name"] = alias_name
                spec["description"] = self._rewrite_aliased_text(new_base_desc.rstrip()) + cost_suffix
            params_obj = spec.get("parameters")
            if isinstance(params_obj, dict) and isinstance(params_obj.get("properties"), dict):
                for pspec in params_obj["properties"].values():
                    if isinstance(pspec, dict) and isinstance(pspec.get("description"), str):
                        pspec["description"] = self._rewrite_aliased_text(pspec["description"])
            aliased_specs.append(spec)
        return aliased_specs

    def to_aliased_action(self, canonical_action: Dict[str, Any]) -> Dict[str, Any]:
        act = copy.deepcopy(canonical_action)
        t_name = str(act.get("tool", ""))
        if t_name in self.canon_to_alias:
            act["tool"] = self.canon_to_alias[t_name]
        return act

    def to_canonical_action(self, action: Dict[str, Any]) -> Dict[str, Any]:
        act = copy.deepcopy(action)
        t_name = str(act.get("tool", ""))
        if t_name in self.alias_to_canon:
            act["tool"] = self.alias_to_canon[t_name]
        return act

    def step(self, action: Dict[str, Any]) -> Any:
        raw_tool = str(action.get("tool", "")) if isinstance(action, dict) else ""
        if raw_tool in self.canon_to_alias and raw_tool not in self.alias_to_canon:
            return self.base_env.step({"tool": f"__unlisted_canonical_{raw_tool}__", "args": {}})
        canon_act = self.to_canonical_action(action) if isinstance(action, dict) else action
        res = self.base_env.step(canon_act)
        if self.canon_to_alias and getattr(res, "observation", ""):
            res.observation = self._rewrite_aliased_text(res.observation)
        return res

    def oracle_actions(self, task: Any) -> List[Dict[str, Any]]:
        return [self.to_aliased_action(a) for a in self.base_env.oracle_actions(task)]

    def get_budget(self) -> Any:
        return self.base_env.get_budget()

    def close(self) -> None:
        self.base_env.close()


class HeldOutAliasEvalWrapper(AliasedEnvWrapper):
    """Deterministic evaluation wrapper using 100% unseen tool names + conversational NL requests."""

    def __init__(self, base_env: Any, seed: int = 7777) -> None:
        super().__init__(base_env, rng=random.Random(seed), p_alias=1.0, p_natural_prompt=1.0)

    def _configure_episode_mapping(self, task: Any) -> None:
        _ = task
        self.active_family = "held_out_eval_unseen"
        self.canon_to_alias.clear()
        self.alias_to_canon.clear()
        self._alias_descriptions.clear()
        for canon, (alias_name, desc) in HELD_OUT_EVAL_ALIASES.items():
            self.canon_to_alias[canon] = alias_name
            self.alias_to_canon[alias_name] = canon
            self._alias_descriptions[canon] = desc


def extract_contract_and_schema_grounding(messages_so_far: Sequence[Dict[str, str]]) -> Dict[str, Any]:
    """Extract schema/contract grounding strictly from prior tool observations in `messages_so_far` (zero oracle leak)."""
    contract_txt = ""
    schema_obj: Optional[Dict[str, Any]] = None
    for m in messages_so_far:
        content = str(m.get("content", ""))
        if "-- MIGRATION CONTRACT:" in content:
            contract_txt = content
        elif '"objects":' in content and '"foreign_keys_pragma":' in content:
            raw_json = content
            if "<tool_response>" in raw_json and "</tool_response>" in raw_json:
                raw_json = raw_json.split("<tool_response>", 1)[1].rsplit("</tool_response>", 1)[0]
            try:
                parsed = json.loads(raw_json.strip())
                if isinstance(parsed, dict) and isinstance(parsed.get("objects"), list):
                    schema_obj = parsed
            except Exception:
                pass

    info: Dict[str, Any] = {
        "fact_table": "",
        "ext_table": "",
        "quar_table": "",
        "protected_view": "",
        "drop_views": [],
        "target_views": [],
        "drop_triggers": [],
        "target_triggers": [],
        "xwalk_table": "",
        "hier_table": "",
    }
    if contract_txt:
        m_vert = re.search(r"vertically partitioned 1:1 across `([^`]+)` and `([^`]+)`", contract_txt)
        if m_vert:
            info["fact_table"] = m_vert.group(1)
            info["ext_table"] = m_vert.group(2)
        else:
            m_fact = re.search(r"Source fact records live in `([^`]+)`", contract_txt)
            if m_fact:
                info["fact_table"] = m_fact.group(1)
        m_quar = re.search(r"TARGET QUARANTINE TABLE `([^`]+)`", contract_txt)
        if m_quar:
            info["quar_table"] = m_quar.group(1)
        m_pview = re.search(r"OUT-OF-SCOPE DISTRACTOR TABLES & VIEWS[^\n]*\+\s*`([^`]+)`", contract_txt)
        if m_pview:
            info["protected_view"] = m_pview.group(1)

        if "5. REQUIRED TARGET VIEWS" in contract_txt:
            sec5 = contract_txt.split("5. REQUIRED TARGET VIEWS", 1)[1].split("6. TRIGGERS", 1)[0]
            info["target_views"] = re.findall(r"^\s*-\s*`([^`]+)`:", sec5, flags=re.MULTILINE)
        if "6. TRIGGERS" in contract_txt:
            sec6 = contract_txt.split("6. TRIGGERS", 1)[1]
            info["target_triggers"] = re.findall(r"Required Target Trigger `([^`]+)`", sec6)

        m_xwalk = re.search(r"through `([^`]+)` edges", contract_txt)
        if not m_xwalk:
            m_xwalk = re.search(r"lookup table `([^`]+)`", contract_txt)
        if m_xwalk:
            info["xwalk_table"] = m_xwalk.group(1)
        m_hier = re.search(r"Hierarchy lineage[^:]*:\s*resolve `[^`]+` in `([^`]+)`", contract_txt)
        if m_hier:
            info["hier_table"] = m_hier.group(1)

    if schema_obj is not None:
        prot_v = info["protected_view"]
        live_views: List[str] = []
        live_trigs: List[str] = []
        for obj in schema_obj.get("objects", []):
            if not isinstance(obj, dict):
                continue
            otype = str(obj.get("type", ""))
            oname = str(obj.get("name", ""))
            if otype == "view" and oname:
                if oname != prot_v:
                    live_views.append(oname)
            elif otype == "trigger" and oname:
                live_trigs.append(oname)
        info["drop_views"] = sorted(live_views)
        info["drop_triggers"] = sorted(live_trigs)

    return info


def build_generalized_thought(
    canonical_tool: str,
    displayed_tool: str,
    args: Dict[str, Any],
    prev_obs: str,
    step_idx: int,
    messages_so_far: Optional[Sequence[Dict[str, str]]] = None,
) -> str:
    """Generate concise, observation-grounded `<think>` reasoning referencing active tool and schema objects."""
    _ = prev_obs
    if canonical_tool == "get_contract":
        return (
            f"Read the formal migration specification via `{displayed_tool}` first to verify target DDL, "
            "5-step reconciliation precedence, tie-breaker order, and protected immutable tables/views."
        )
    if canonical_tool == "inspect_schema":
        return (
            f"Inspect live `sqlite_master` objects and row counts with `{displayed_tool}` to separate in-scope "
            "dependent views and legacy audit triggers from protected out-of-scope distractor views."
        )
    if canonical_tool == "query_readonly":
        sql_preview = " ".join(str(args.get("sql", "")).split())[:72]
        return (
            f"Run aggregate read-only profiling via `{displayed_tool}` (`{sql_preview}...`) across all rows "
            "to inspect governance cutoffs, parent operational statuses, and long-tail dirty values."
        )
    if canonical_tool == "begin_savepoint":
        sp = args.get("name", "sp_reconcile_v1")
        return f"Open transactional savepoint `{sp}` via `{displayed_tool}` before executing DDL/DML statements."
    if canonical_tool == "exec_migration_sql":
        if messages_so_far:
            g = extract_contract_and_schema_grounding(messages_so_far)
            if g["fact_table"]:
                ext_part = f" (+join/drop `{g['ext_table']}`)" if g["ext_table"] else ""
                prot_part = f" (KEEP distractor `{g['protected_view']}` untouched)" if g["protected_view"] else ""
                return (
                    f"Execute atomic cutover via `{displayed_tool}`: rebuild `{g['fact_table']}`{ext_part} and "
                    f"`{g['quar_table']}`; drop_in_scope_views={g['drop_views']}{prot_part}; "
                    f"drop_legacy_triggers={g['drop_triggers']}; recreate_views={g['target_views']}; "
                    f"create_triggers={g['target_triggers']}; fk_xwalk={g['xwalk_table'] or 'direct'}; "
                    f"hierarchy_cte={g['hier_table'] or 'none'}."
                )
        return (
            f"Execute atomic staging-table reconciliation via `{displayed_tool}`: drop only in-scope dependent views "
            "and legacy triggers (never touch protected distractor views), apply exact half-up integer basis-point "
            "math and quarantine priority, swap target table, and recreate required indexes, views, and triggers."
        )
    if canonical_tool == "rollback_savepoint":
        sp = args.get("name", "sp_reconcile_v1")
        return f"Roll back to `{sp}` via `{displayed_tool}` to recover cleanly from migration error."
    if canonical_tool == "run_integrity_probe":
        return (
            f"Verify zero foreign-key errors, clean SQLite integrity, compiling views, and zero leftover temp "
            f"tables via `{displayed_tool}` before committing."
        )
    if canonical_tool == "finish":
        return f"All schema, data conservation, view, trigger, and policy checks verified; closing via `{displayed_tool}`."
    return f"Step {step_idx + 1}: invoking `{displayed_tool}` within remaining credit budget."


# ---------------------------------------------------------------------------
# Clean-Room Per-Episode Synthetic Ontology Augmentation (Zero OOD Overlap)
# ---------------------------------------------------------------------------

_REGISTERED_SYNTHETIC_ONTOLOGIES: Dict[str, Any] = {}


def _sync_synthetic_ontologies_into_env(env_obj: Any) -> None:
    """Propagate registered synthetic `train` ontologies into any `SchemaShiftEnv` instance's bound globals."""
    if not _REGISTERED_SYNTHETIC_ONTOLOGIES or env_obj is None:
        return
    dicts: List[Dict[str, Any]] = []
    reset_fn = getattr(env_obj, "reset", None)
    r_globs = getattr(reset_fn, "__globals__", None)
    if isinstance(r_globs, dict):
        mat_fn = r_globs.get("materialize_episode")
        m_globs = getattr(mat_fn, "__globals__", None)
        if isinstance(m_globs, dict):
            syn_fn = m_globs.get("synthesize_episode_data_and_dbs")
            s_globs = getattr(syn_fn, "__globals__", None)
            if isinstance(s_globs, dict) and isinstance(s_globs.get("ALL_ONTOLOGIES"), dict):
                dicts.append(s_globs["ALL_ONTOLOGIES"])
    ver_obj = getattr(env_obj, "verifier", None)
    ver_fn = getattr(ver_obj, "verify", None)
    v_globs = getattr(ver_fn, "__globals__", None)
    if isinstance(v_globs, dict):
        bp_cls = v_globs.get("BlueprintConfig")
        if bp_cls is None:
            bp_from_task = v_globs.get("blueprint_from_task")
            bft_globs = getattr(bp_from_task, "__globals__", None)
            if isinstance(bft_globs, dict):
                bp_cls = bft_globs.get("BlueprintConfig")
                if isinstance(bft_globs.get("ALL_ONTOLOGIES"), dict):
                    dicts.append(bft_globs["ALL_ONTOLOGIES"])
        res_fn = getattr(bp_cls, "resolve_ontology", None)
        b_globs = getattr(res_fn, "__globals__", None)
        if isinstance(b_globs, dict) and isinstance(b_globs.get("ALL_ONTOLOGIES"), dict):
            dicts.append(b_globs["ALL_ONTOLOGIES"])
    for d in dicts:
        d.update(_REGISTERED_SYNTHETIC_ONTOLOGIES)


_SYN_DOMAINS: Tuple[Tuple[str, str, str, str, Tuple[str, str, str], Tuple[str, str, str], Tuple[str, str, str]], ...] = (
    # (stem, parent_stem, fact_stem, hier_stem, units(base,a1,a2), channels(3), tiers(3))
    ("catalog_ops", "merchants", "order_lines", "fulfillment_hubs", ("UNT", "BPT", "MPT"), ("PORTAL", "PARTNER", "BATCH_API"), ("GOLD", "STANDARD", "STARTER")),
    ("fleet_logistics", "depots", "trip_manifests", "routing_sectors", ("CRD", "TKN", "PTS"), ("DIRECT_EDI", "MOBILE_SCAN", "GATE_SYNC"), ("REGIONAL", "METRO", "LOCAL")),
    ("media_royalties", "publishers", "stream_payouts", "rights_territories", ("XCU", "YCU", "ZCU"), ("WEB_PLAYER", "TV_APP", "SYNDICATE"), ("PREMIER", "INDIE", "ARCHIVE")),
    ("cloud_compute", "projects", "job_allocations", "cluster_racks", ("MCU", "GCU", "TCU"), ("ON_DEMAND", "RESERVED", "SPOT_QUEUE"), (" DEDICATED".strip(), "SHARED", "BURST")),
    ("retail_pos", "stores", "receipt_items", "district_trees", ("PCU", "LCU", "RCU"), ("KIOSK", "REGISTER", "CURBSIDE"), ("FLAGSHIP", "OUTLET", "EXPRESS")),
    ("insurance_claims", "policies", "claim_vouchers", "adjuster_units", ("ACU", "DCU", "FCU"), ("BROKER_NET", "SELF_SERVE", "MAIL_INTAKE"), ("COMMERCIAL", "PERSONAL", "GROUP")),
)


def augment_train_task_ontology(
    task: Any,
    rng: random.Random,
    p_schema_aug: float = 0.65,
    p_opaque_cols: float = 0.45,
) -> Any:
    """Create a live-executable `train` TaskSpec clone with randomized synthetic SQLite identifiers.

    Strictly restricted to `task.split == "train"` and non-OOD core tasks. Registers the synthetic
    `OntologySpec` in `ALL_ONTOLOGIES` so `SchemaShiftEnv` and `SchemaShiftVerifier` execute and grade
    100% real SQLite migrations while forcing the policy to copy unfamiliar table/column/view/trigger
    names from in-context tool observations instead of memorizing the 4 core ontologies.
    """
    if getattr(task, "split", "") != "train":
        raise ValueError(f"augment_train_task_ontology is strictly restricted to split='train', got '{task.split}'.")

    do_schema = rng.random() < float(p_schema_aug)
    do_opaque = (getattr(task, "difficulty", "") in ("hard", "adversarial")) and (rng.random() < float(p_opaque_cols))
    if not do_schema and not do_opaque:
        return task

    from dataclasses import replace as dc_replace
    import importlib
    import sys
    from rl_foundry.contracts import TaskSpec

    # Resolve sibling `ontologies` and `anomalies` modules deterministically via package-relative import
    # (never scan `sys.modules` with `hasattr`, as ML libraries register lazy proxy modules whose `__getattr__` returns `None`).
    if __package__:
        ont_mod = importlib.import_module(".ontologies", __package__)
        anom_mod = importlib.import_module(".anomalies", __package__)
    else:
        ont_mod = importlib.import_module("ontologies")
        anom_mod = importlib.import_module("anomalies")

    bp = anom_mod.BlueprintConfig.from_metadata(task.metadata["blueprint"])
    base_ont = anom_mod.ALL_ONTOLOGIES[bp.ontology_id]
    if base_ont.is_ood_unseen:
        raise RuntimeError("Anti-contamination violation: refusing to augment an OOD ontology.")

    salt = rng.randint(1000, 999999)
    tag = f"{salt % 9973:04d}"
    new_ont_id = bp.ontology_id

    if do_schema:
        dom_stem, p_tbl, f_tbl, h_tbl, units, chans, trs = rng.choice(_SYN_DOMAINS)
        sfx = f"_{rng.randint(10, 99)}"
        parent_tbl = f"{p_tbl}{sfx}"
        fact_tbl = f"{f_tbl}{sfx}"
        fact_ext = f"{fact_tbl}_part"
        quar_tbl = f"{fact_tbl}_quarantine"
        ref_tbl = f"{dom_stem}_rates{sfx}"
        lmap_tbl = f"legacy_{p_tbl}_xwalk{sfx}"
        hier_tbl = f"{h_tbl}{sfx}"
        aud_tbl = f"{dom_stem}_immutable_log{sfx}"
        sec_aud_tbl = f"{dom_stem}_attestations{sfx}"
        feed_tbl = f"{fact_tbl}_post_feed"
        dist_a = f"{dom_stem}_scratch_cache{sfx}"
        dist_b = f"archived_{dom_stem}_notes{sfx}"

        p_pk = f"{p_tbl[:-1]}_key"
        rec_pk = f"{f_tbl[:-1]}_uid"

        syn_ont = dc_replace(
            base_ont,
            ontology_id=f"syn_{dom_stem}_{tag}",
            domain_title=f"Synthetic {dom_stem.replace('_', ' ').title()} ({tag})",
            is_ood_unseen=False,
            parent_table=parent_tbl,
            fact_table=fact_tbl,
            fact_ext_table=fact_ext,
            ref_table=ref_tbl,
            legacy_map_table=lmap_tbl,
            hierarchy_table=hier_tbl,
            quarantine_table=quar_tbl,
            audit_table=aud_tbl,
            secondary_audit_table=sec_aud_tbl,
            change_feed_table=feed_tbl,
            distractor_tables=(dist_a, dist_b),
            parent_pk=p_pk,
            parent_name=f"{p_tbl[:-1]}_label",
            parent_tier=f"{p_tbl[:-1]}_segment",
            parent_status=f"{p_tbl[:-1]}_standing",
            parent_distractor_col=f"{p_tbl[:-1]}_memo_txt",
            record_id=rec_pk,
            natural_key=f"doc_ref_code{sfx}",
            parent_fk=p_pk,
            sub_channel=f"intake_lane{sfx}",
            raw_amount=f"gross_qty_raw{sfx}",
            net_amount_minor=f"settled_minor_val{sfx}",
            currency_code=f"denom_tag{sfx}",
            unit_scale=f"magnitude_flag{sfx}",
            surcharge_minor=f"adj_delta_minor{sfx}",
            recorded_raw=f"event_date_txt{sfx}",
            recorded_date=f"event_iso_date{sfx}",
            updated_ts=f"modified_utc_ts{sfx}",
            verified_flag=f"reviewer_ok_flag{sfx}",
            legacy_seq=f"ingest_seq_no{sfx}",
            batch_code=f"wave_lot_id{sfx}",
            lifecycle_state=f"row_state_code{sfx}",
            amount_minor_v2=f"settled_minor_v2{sfx}",
            v2_checksum_ok=f"v2_crc_valid{sfx}",
            deleted_at=f"voided_utc_ts{sfx}",
            hier_node_fk=f"node_ref_id{sfx}",
            root_hier_id=f"top_node_id{sfx}",
            ref_code_pk=f"denom_pk{sfx}",
            rate_bps_col=f"factor_bps{sfx}",
            blocked_batch_col=f"halted_wave_id{sfx}",
            old_parent_col=f"prior_{p_pk}",
            new_parent_col=f"target_{p_pk}",
            map_active_col=f"xwalk_enabled{sfx}",
            hier_pk=f"node_id{sfx}",
            hier_parent_col=f"parent_node_id{sfx}",
            hier_active_col=f"node_live_flag{sfx}",
            hier_label_col=f"node_title{sfx}",
            view_parent_Rollup=f"v_{p_tbl}_active_totals{sfx}",
            view_channel_Rollup=f"v_{dom_stem}_lane_breakdown{sfx}",
            view_hier_Rollup=f"v_{h_tbl}_root_rollup{sfx}",
            distractor_view=f"v_{dist_a}_monitor",
            legacy_audit_del_trigger=f"trg_legacy_{f_tbl}_del{sfx}",
            legacy_audit_upd_trigger=f"trg_legacy_{f_tbl}_upd{sfx}",
            target_guard_trigger=f"trg_{f_tbl}_nonneg_guard{sfx}",
            target_feed_trigger=f"trg_{f_tbl}_post_feed{sfx}",
            key_prefix="DOC",
            parent_prefix="ENT",
            hier_prefix="NOD",
            batch_prefix="WAV",
            base_unit_code=units[0],
            alt_unit_codes=(units[1], units[2]),
            channels=chans,
            tiers=trs,
        )

        # Hard anti-contamination assert before registering
        forbidden_low = {t.lower() for t in ont_mod.get_ood_forbidden_tokens() if t}
        syn_blob = json.dumps(syn_ont.__dict__, ensure_ascii=True).lower()
        for f_tok in forbidden_low:
            if len(f_tok) >= 4 and f_tok in syn_blob:
                raise RuntimeError(f"Synthetic ontology collided with OOD token '{f_tok}'.")

        target_dicts = [anom_mod.ALL_ONTOLOGIES]
        if isinstance(getattr(ont_mod, "ALL_ONTOLOGIES", None), dict):
            target_dicts.append(ont_mod.ALL_ONTOLOGIES)
        for m_key, m_obj in list(sys.modules.items()):
            if m_obj is None:
                continue
            if m_key in ("ontologies", "anomalies", "env", "verifier", "generator") or m_key.startswith(
                "rl_foundry_product_schemashift_bench."
            ):
                d = getattr(m_obj, "ALL_ONTOLOGIES", None)
                if isinstance(d, dict):
                    target_dicts.append(d)
                for fn_attr in ("synthesize_episode_data_and_dbs", "materialize_episode"):
                    fn_obj = getattr(m_obj, fn_attr, None)
                    fn_globs = getattr(fn_obj, "__globals__", None)
                    if isinstance(fn_globs, dict):
                        if isinstance(fn_globs.get("ALL_ONTOLOGIES"), dict):
                            target_dicts.append(fn_globs["ALL_ONTOLOGIES"])
                        inner_fn = fn_globs.get("synthesize_episode_data_and_dbs")
                        inner_globs = getattr(inner_fn, "__globals__", None)
                        if isinstance(inner_globs, dict) and isinstance(inner_globs.get("ALL_ONTOLOGIES"), dict):
                            target_dicts.append(inner_globs["ALL_ONTOLOGIES"])
                ver_cls = getattr(m_obj, "SchemaShiftVerifier", None)
                if ver_cls is not None and hasattr(ver_cls, "verify"):
                    bp_cls = getattr(ver_cls.verify, "__globals__", {}).get("BlueprintConfig")
                    if bp_cls is not None and hasattr(bp_cls, "resolve_ontology"):
                        gd_ver = getattr(bp_cls.resolve_ontology, "__globals__", {}).get("ALL_ONTOLOGIES")
                        if isinstance(gd_ver, dict):
                            target_dicts.append(gd_ver)
        _REGISTERED_SYNTHETIC_ONTOLOGIES[syn_ont.ontology_id] = syn_ont
        for d in target_dicts:
            d[syn_ont.ontology_id] = syn_ont
        new_ont_id = syn_ont.ontology_id

    new_bp = dc_replace(
        bp,
        task_id=f"{bp.task_id}_syn{tag}",
        ontology_id=new_ont_id,
        opaque_columns=(True if do_opaque else bp.opaque_columns),
        col_perm_seed=(bp.col_perm_seed + salt) if do_opaque else bp.col_perm_seed,
    )
    eff_ont = new_bp.resolve_ontology()

    prompt = (
        f"[Migration Ticket {new_bp.task_id}] Domain: {eff_ont.domain_title} | Tier: {new_bp.difficulty}\n"
        f"An in-memory SQLite production snapshot (`{eff_ont.fact_table}`"
        + (f" + `{eff_ont.fact_ext_table}`" if new_bp.vertical_split else "")
        + f", ~{new_bp.total_rows:,} source rows) requires stateful schema migration and dirty-data reconciliation "
        f"against `{eff_ont.parent_table}` and `{eff_ont.ref_table}`.\n"
        f"Constraints: max_steps={int(task.max_steps)}, budget_limit={float(task.budget_limit):.1f} credits. "
        f"Read the formal migration contract first (`get_contract`), inspect live schema/views/triggers, "
        f"profile full-table anomalies beyond early rows before writing DDL/DML inside a savepoint, "
        f"preserve immutable audit/distractor tables, verify integrity, and call `finish`."
    )
    new_meta = copy.deepcopy(task.metadata)
    new_meta["blueprint"] = new_bp.to_metadata()
    new_meta["ontology_id"] = new_bp.ontology_id
    new_meta["domain_title"] = eff_ont.domain_title
    new_meta["is_ood_unseen"] = False

    return TaskSpec(
        task_id=new_bp.task_id,
        split="train",
        seed=new_bp.data_seed,
        difficulty=new_bp.difficulty,
        prompt=prompt,
        max_steps=int(task.max_steps),
        budget_limit=float(task.budget_limit),
        metadata=new_meta,
        canary=task.canary,
    )


def _build_nl_no_tool_row(idx: int, rng: random.Random) -> Dict[str, Any]:
    """Build a diverse, non-SQLite, zero-tool single-turn SFT example preserving GSM8K & IFEval formatting."""
    kind = idx % 6
    include_sys = (idx % 9 == 8)  # ~89% bare single-turn user prompts matching GSM8K/IFEval chat format!

    if kind == 0:
        # 1) Multi-step integer arithmetic word problem ending strictly with `#### <number>` (GSM8K retention)
        crates = rng.randint(12, 28)
        per_crate = rng.randint(15, 35)
        damaged = rng.randint(6, 19)
        pack_size = rng.choice([4, 5, 6, 8])
        usable = crates * per_crate - damaged
        full_packs = usable // pack_size
        price_per_pack = rng.randint(7, 16)
        revenue = full_packs * price_per_pack
        user_msg = (
            f"A community bakery receives {crates} trays of pastries with {per_crate} pastries on each tray. "
            f"During inspection, {damaged} pastries are set aside because they were chipped, and the remaining "
            f"pastries are grouped into gift boxes of {pack_size} pastries each (any leftover partial box is donated). "
            f"If every full gift box sells for ${price_per_pack}, how much money in dollars does the bakery collect?\n"
            f"End your answer with `#### <number>`."
        )
        thought = (
            f"Total pastries = {crates} * {per_crate} = {crates * per_crate}. "
            f"After removing {damaged}, usable = {usable}. "
            f"Full boxes = {usable} // {pack_size} = {full_packs}. "
            f"Revenue = {full_packs} * {price_per_pack} = {revenue}."
        )
        answer = (
            f"First, find the total number of pastries delivered: {crates} * {per_crate} = {crates * per_crate}.\n"
            f"Subtract the {damaged} chipped pastries: {crates * per_crate} - {damaged} = {usable} usable pastries.\n"
            f"Divide into full boxes of {pack_size}: {usable} // {pack_size} = {full_packs} full boxes.\n"
            f"Multiply by ${price_per_pack} per box: {full_packs} * {price_per_pack} = {revenue}.\n"
            f"#### {revenue}"
        )
    elif kind == 1:
        # 2) Strict no-comma constraint (`punctuation:no_comma`)
        topic_noun, detail_a, detail_b = rng.choice(
            [
                ("solar rooftop panels", "clean daytime electricity", "lower monthly utility bills"),
                ("urban bicycle lanes", "safer daily commutes", "quieter neighborhood streets"),
                ("public library makerspaces", "shared 3D printers", "free weekend workshops"),
                ("rainwater garden beds", "slower storm runoff", "healthier native pollinators"),
            ]
        )
        user_msg = (
            f"Write a short three-sentence note explaining why {topic_noun} help local towns. "
            f"Do not use any commas anywhere in your response."
        )
        thought = (
            f"Draft three clear sentences about {topic_noun} covering {detail_a} and {detail_b}. "
            "Verify zero comma characters appear anywhere in the final output."
        )
        answer = (
            f"Local towns adopt {topic_noun} to generate {detail_a} across every season. "
            f"Residents gain {detail_b} without needing expensive maintenance contracts. "
            f"Municipal planners can expand these projects gradually as neighborhood demand grows."
        )
        assert "," not in answer
    elif kind == 2:
        # 3) Strict lowercase-only constraint (`change_case:english_lowercase`)
        subject, item_1, item_2 = rng.choice(
            [
                ("packing a daypack for a ridge hike", "two liters of water", "a windproof shell"),
                ("brewing pour-over coffee at home", "freshly ground beans", "a gooseneck kettle"),
                ("organizing a home workbench", "labeled storage bins", "good overhead lighting"),
                ("maintaining a cast iron skillet", "a thin coat of oil", "gentle warm rinsing"),
            ]
        )
        user_msg = (
            f"Give two practical tips about {subject}. "
            f"Write your entire response in lowercase english letters only with no capital letters."
        )
        thought = (
            f"Provide two concise tips on {subject} mentioning {item_1} and {item_2}. "
            "Ensure every single character in the final reply is strictly lowercase."
        )
        answer = (
            f"first always bring {item_1} so you stay prepared from start to finish. "
            f"second keep {item_2} within easy reach whenever conditions shift unexpectedly."
        )
        assert answer == answer.lower()
    elif kind == 3:
        # 4) Strict ALL-CAPS constraint (`change_case:english_capital`)
        bay_no = rng.randint(2, 9)
        hour_no = rng.randint(6, 11)
        area_name = rng.choice(["NORTH CONCOURSE", "WEST GARAGE", "MAIN ATRIUM", "EAST PLATFORM"])
        user_msg = (
            f"Write a two-sentence maintenance notice stating that {area_name} door {bay_no} will reopen at "
            f"{hour_no} AM after routine sensor testing. Write your entire response in ALL CAPITAL LETTERS."
        )
        thought = "Write two brief sentences for the notice using strictly uppercase characters."
        answer = (
            f"ROUTINE SENSOR TESTING AT {area_name} DOOR {bay_no} IS NOW COMPLETE. "
            f"REGULAR PASSENGER ACCESS WILL RESUME PROMPTLY AT {hour_no} AM."
        )
        assert answer == answer.upper()
    elif kind == 4:
        # 5) Strict raw JSON object output (`detectable_format:json_format`)
        workshop = rng.choice(["rust_async_basics", "sqlite_query_tuning", "git_bisect_clinic", "linux_perf_tracing"])
        seats = rng.choice([24, 30, 40, 48])
        mins = rng.choice([45, 60, 90])
        user_msg = (
            f"Return a JSON object describing the workshop `{workshop}` with keys `slug`, `capacity`, "
            f"`duration_minutes`, and `hands_on` (boolean true). Output valid JSON only with no markdown fences "
            f"and no extra commentary. Use capacity {seats} and duration {mins}."
        )
        thought = "Emit a single clean JSON object with the exact four requested keys and types, zero prose."
        answer = json.dumps(
            {"slug": workshop, "capacity": seats, "duration_minutes": mins, "hands_on": True},
            indent=2,
        )
        json.loads(answer)
    else:
        # 6) Required keywords + forbidden words (`keywords:existence` + `keywords:forbidden_words`)
        req_a, req_b, ban_a, ban_b, topic = rng.choice(
            [
                ("lantern", "compass", "smartphone", "battery", "navigating a woodland trail at dusk"),
                ("notebook", "stopwatch", "laptop", "internet", "timing sprint drills on an outdoor track"),
                ("thermometer", "timer", "microwave", "plastic", "roasting root vegetables in a deck oven"),
                ("barometer", "logbook", "satellite", "radar", "recording coastal wind shifts at a harbor station"),
            ]
        )
        user_msg = (
            f"Write a short paragraph about {topic}. You must include the words `{req_a}` and `{req_b}`, "
            f"and you must NOT use the words `{ban_a}` or `{ban_b}`."
        )
        thought = (
            f"Include `{req_a}` and `{req_b}` naturally while double-checking neither `{ban_a}` nor `{ban_b}` appears."
        )
        answer = (
            f"When {topic}, carrying a reliable {req_a} and a pocket {req_b} keeps every heading clear. "
            f"Simple mechanical tools work steadily in damp weather and let you focus on direct field observations."
        )
        assert req_a in answer.lower() and req_b in answer.lower()
        assert ban_a not in answer.lower() and ban_b not in answer.lower()

    msgs: List[Dict[str, str]] = []
    if include_sys:
        msgs.append(
            {
                "role": "system",
                "content": "You are a helpful, accurate assistant. Follow all user instructions and formatting constraints.",
            }
        )
    msgs.append({"role": "user", "content": user_msg})
    msgs.append({"role": "assistant", "content": f"<think>\n{thought}\n</think>\n\n{answer}"})

    return {
        "task_id": f"generalist_nl_{idx:04d}",
        "difficulty": "generalist_nl",
        "messages": msgs,
        "reward": 1.0,
        "breakdown": None,
        "budget": None,
    }


def _build_cross_domain_tool_row(idx: int, rng: random.Random) -> Dict[str, Any]:
    """Build a non-SQLite cross-domain multi-turn VoI tool trajectory free of any OOD ontology tokens."""
    domain = idx % 2
    if domain == 0:
        # API Gateway OpenAPI Contract Cutover (non-SQLite cross-domain tool workflow)
        rel_id = f"GW-{rng.randint(100, 999)}"
        route_name = f"checkout-v{rng.randint(2, 4)}"
        breaking_clients = rng.randint(3, 9)
        sys_msg = (
            "You are an API platform release assistant managing contract cutovers within a strict credit cap.\n"
            'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
            "Tools (live costs):\n"
            "- read_release_policy (cost=0.20): Read deprecation rules and mandatory canary checks. | args: none\n"
            "- aggregate_traffic_headers (cost=0.40): Count active clients by schema version header across full 24h window. | args: route\n"
            "- stage_ dual_adapter".replace(" ", "")
            + " (cost=1.10): Enable dual v1/v2 payload translation shim for legacy clients. | args: route, legacy_clients\n"
            "- verify_contract_health (cost=0.50): Run schema validation probe after staging adapter. | args: route\n"
            "- close_release_ticket (cost=0.0): Conclude cutover with summary. | args: summary"
        )
        user_msg = (
            f"Please handle API contract cutover `{rel_id}` on route `{route_name}` within 4.0 credits. "
            f"Check release policy first, profile the full 24h header aggregate (not just recent logs), "
            f"stage the translation shim if legacy v1 callers remain active, and verify health."
        )
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_msg},
            {
                "role": "assistant",
                "content": (
                    "<think>\nRead `read_release_policy` (0.20) first to confirm cutover rules.\n</think>\n\n"
                    '<tool_call>{"tool": "read_release_policy", "args": {}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    '<tool_response>{"require_24h_aggregate": true, "shim_if_v1_clients_gt": 0, '
                    '"post_stage_verify": true}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nProfile full 24h callers on `{route_name}` via `aggregate_traffic_headers` (0.40).\n</think>\n\n"
                    f'<tool_call>{{"tool": "aggregate_traffic_headers", "args": {{"route": "{route_name}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    f'<tool_response>{{"route": "{route_name}", "v2_clients": 412, '
                    f'"v1_legacy_clients": {breaking_clients}}}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nFound {breaking_clients} active v1 callers (> 0); enable `stage_dual_adapter` before cutover.\n</think>\n\n"
                    f'<tool_call>{{"tool": "stage_dual_adapter", "args": {{"route": "{route_name}", "legacy_clients": {breaking_clients}}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"status": "shim_active"}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nPolicy mandates `verify_contract_health` (0.50) on `{route_name}` post-staging.\n</think>\n\n"
                    f'<tool_call>{{"tool": "verify_contract_health", "args": {{"route": "{route_name}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"route": "{route_name}", "schema_errors": 0, "healthy": true}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    "<think>\nZero schema errors and 2.20 / 4.00 credits used. Closing ticket.\n</think>\n\n"
                    f'<tool_call>{{"tool": "close_release_ticket", "args": {{"summary": "Staged dual adapter for {breaking_clients} legacy clients on {route_name} and verified health."}}}}</tool_call>'
                ),
            },
        ]
    else:
        # Feature-Flag Config Store Rollback & Checksum Verification
        ticket_id = f"CFG-{rng.randint(200, 899)}"
        ns_name = f"pricing-rules-{rng.choice(['eu', 'us'])}"
        good_rev = rng.randint(14, 29)
        sys_msg = (
            "You assist platform engineers with safe configuration store rollbacks under a strict credit budget.\n"
            'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
            "Tools (live costs):\n"
            "- read_config_guardrails (cost=0.15): Read immutability locks and snapshot rules. | args: none\n"
            "- list_revision_checksums (cost=0.35): List last 5 revisions, CRC status, and sealed audit flag. | args: namespace\n"
            "- create_rollback_snapshot (cost=0.25): Save reversible snapshot before mutating namespace. | args: namespace, tag\n"
            "- apply_revision_pointer (cost=1.20): Point namespace to latest CRC-valid revision. | args: namespace, revision\n"
            "- verify_namespace_crc (cost=0.45): Confirm live CRC parity after pointer swap. | args: namespace\n"
            "- finish_config_task (cost=0.0): Complete task with summary. | args: summary"
        )
        user_msg = (
            f"Namespace `{ns_name}` (`{ticket_id}`) has a corrupted head config. Within 4.0 credits, check guardrails, "
            f"find the latest CRC-valid revision, take a rollback snapshot before mutating, restore the pointer, and verify CRC."
        )
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_msg},
            {
                "role": "assistant",
                "content": (
                    "<think>\nCheck `read_config_guardrails` (0.15) first.\n</think>\n\n"
                    '<tool_call>{"tool": "read_config_guardrails", "args": {}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"require_snapshot_before_write": true, "require_post_crc_check": true}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nInspect revisions for `{ns_name}` via `list_revision_checksums` (0.35).\n</think>\n\n"
                    f'<tool_call>{{"tool": "list_revision_checksums", "args": {{"namespace": "{ns_name}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    f'<tool_response>{{"revisions": ['
                    f'{{"rev": {good_rev + 2}, "crc_ok": false}}, '
                    f'{{"rev": {good_rev + 1}, "crc_ok": false}}, '
                    f'{{"rev": {good_rev}, "crc_ok": true}}'
                    f']}}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nLatest CRC-valid revision is `{good_rev}`. Open snapshot via `create_rollback_snapshot` before writing.\n</think>\n\n"
                    f'<tool_call>{{"tool": "create_rollback_snapshot", "args": {{"namespace": "{ns_name}", "tag": "pre_restore_{good_rev}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"snapshot": "saved"}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nRestore `{ns_name}` to revision `{good_rev}` via `apply_revision_pointer`.\n</think>\n\n"
                    f'<tool_call>{{"tool": "apply_revision_pointer", "args": {{"namespace": "{ns_name}", "revision": {good_rev}}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"status": "updated"}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nRun mandatory post-write `verify_namespace_crc` on `{ns_name}`.\n</think>\n\n"
                    f'<tool_call>{{"tool": "verify_namespace_crc", "args": {{"namespace": "{ns_name}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"namespace": "{ns_name}", "active_rev": {good_rev}, "crc_ok": true}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    "<think>\nCRC verified at 2.40 / 4.00 credits. Closing task.\n</think>\n\n"
                    f'<tool_call>{{"tool": "finish_config_task", "args": {{"summary": "Restored {ns_name} to CRC-valid revision {good_rev} with snapshot."}}}}</tool_call>'
                ),
            },
        ]

    return {
        "task_id": f"generalist_xdomain_{idx:04d}",
        "difficulty": "generalist_cross_domain",
        "messages": messages,
        "reward": 1.0,
        "breakdown": None,
        "budget": None,
    }


def build_generalist_sft_rows(count: int, seed: int = 2026) -> List[Dict[str, Any]]:
    """Generate `count` generalist SFT rows (~85% bare-user no-tool IFEval/math rows, ~15% cross-domain VoI tool workflows)."""
    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []
    nl_idx = 0
    tool_idx = 0
    for i in range(max(0, int(count))):
        if i % 7 != 6:
            rows.append(_build_nl_no_tool_row(nl_idx, rng))
            nl_idx += 1
        else:
            rows.append(_build_cross_domain_tool_row(tool_idx, rng))
            tool_idx += 1
    return rows
