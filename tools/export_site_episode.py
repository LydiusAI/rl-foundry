"""Export a deterministic real `hard` episode, 3 executed trajectories, and live 8-point audit data to `site/episode.js`.

Stdlib only. Reads `products/budget-ops-env` and `rl_foundry.audit` in-memory without mutating any product or registry files.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "packages"))

from rl_foundry.audit import audit_environment
from rl_foundry.loader import load_product_module

gen_mod = load_product_module(REPO_ROOT, "budget-ops-env", "generator")
env_mod = load_product_module(REPO_ROOT, "budget-ops-env", "env")
base_mod = load_product_module(REPO_ROOT, "budget-ops-env", "baselines")

ss_gen_mod = load_product_module(REPO_ROOT, "schemashift-bench", "generator")
ss_env_mod = load_product_module(REPO_ROOT, "schemashift-bench", "env")
ss_sb_mod = load_product_module(REPO_ROOT, "schemashift-bench", "sandbox")

ip_gen_mod = load_product_module(REPO_ROOT, "invariant-patch-env", "generator")
ip_env_mod = load_product_module(REPO_ROOT, "invariant-patch-env", "env")
ip_cfg_mod = load_product_module(REPO_ROOT, "invariant-patch-env", "config_contracts")
ip_dom_mod = load_product_module(REPO_ROOT, "invariant-patch-env", "domains")
ip_top_mod = load_product_module(REPO_ROOT, "invariant-patch-env", "topologies")


def _record_run(env, task, policy_fn) -> dict:
    env.reset(task)
    steps = []
    orig_step = env.step

    def traced_step(action):
        b0 = env.get_budget().to_dict()
        res = orig_step(action)
        b1 = env.get_budget().to_dict()
        obs_raw = res.observation
        try:
            obs_obj = json.loads(obs_raw)
        except Exception:
            obs_obj = {"raw": obs_raw}
        steps.append(
            {
                "turn": len(steps) + 1,
                "tool": action["tool"],
                "args": action.get("args", {}),
                "cost_delta": round(float(b1["cost_used"]) - float(b0["cost_used"]), 2),
                "cost_used": round(float(b1["cost_used"]), 2),
                "observation": _compact_obs(action["tool"], obs_obj),
                "target": action.get("args", {}).get("service"),
            }
        )
        return res

    env.step = traced_step
    try:
        final_res = policy_fn(env, task)
    finally:
        env.step = orig_step

    bd = final_res.breakdown if final_res.breakdown is not None else env.verifier.verify(env)
    bud = env.get_budget().to_dict()
    return {
        "steps": steps,
        "terminated": bool(final_res.terminated),
        "truncated": bool(final_res.truncated),
        "breakdown": bd.to_dict(),
        "budget": {
            "steps_used": bud["steps_used"],
            "max_steps": bud["max_steps"],
            "cost_used": round(float(bud["cost_used"]), 2),
            "budget_limit": round(float(bud["budget_limit"]), 2),
        },
    }


def _compact_obs(tool: str, obs: dict) -> str:
    if "error" in obs:
        return json.dumps(obs)
    if tool == "read_runbook":
        return json.dumps(
            {
                "policy_id": obs.get("policy_id"),
                "freeze_active": obs.get("freeze_active"),
                "freeze_scope": obs.get("freeze_scope"),
                "budget_limit": obs.get("sla_budget_cap", obs.get("budget_limit")),
            }
        )
    if tool == "read_alerts":
        top = [
            {"name": a["name"], "status": a["status"], "error_rate": a["error_rate"]}
            for a in (obs.get("alerts") or [])[:5]
        ]
        return json.dumps({"alert_count": len(obs.get("alerts") or []), "top_alerts": top})
    if tool == "get_topology":
        return json.dumps(
            {
                "service": obs.get("service"),
                "depends_on": obs.get("depends_on", []),
                "depended_by": [d["service"] for d in obs.get("depended_by", [])[:4]],
            }
        )
    if tool == "query_metrics":
        keys = ("service", "status", "region", "tier", "cpu_pct", "mem_mb", "mem_limit_mb", "db_conn_used", "db_conn_max", "cache_hit", "queue_lag", "tls_days_left")
        return json.dumps({k: obs[k] for k in keys if k in obs})
    if tool == "query_logs":
        return json.dumps(
            {
                "service": obs.get("service"),
                "log_signature": obs.get("log_signature"),
                "diagnostic_kv": obs.get("diagnostic_kv"),
            }
        )
    if tool == "get_deploy_history":
        return json.dumps({"deploys": (obs.get("deploys") or [])[:3]})
    return json.dumps(obs)


def _voi_policy(env, task):
    rb = json.loads(env.step({"tool": "read_runbook", "args": {}}).observation)
    al_data = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
    alerts_by_name = {a["name"]: a for a in al_data["alerts"]}
    entry = al_data["alerts"][0]["name"]

    queue = [entry]
    seen = {entry}
    candidate_leaves = []
    while queue:
        cur = queue.pop(0)
        tp = json.loads(env.step({"tool": "get_topology", "args": {"service": cur}}).observation)
        non_healthy_ups = [u for u in tp["depends_on"] if u["status"] != "healthy"]
        if not non_healthy_ups:
            if alerts_by_name.get(cur, {}).get("status") == "degraded":
                candidate_leaves.append(cur)
        else:
            for u in non_healthy_ups:
                uname = u["service"]
                if uname not in seen:
                    seen.add(uname)
                    queue.append(uname)

    metrics_by_leaf = {}
    chosen_root = candidate_leaves[0]
    for leaf in candidate_leaves:
        m = json.loads(env.step({"tool": "query_metrics", "args": {"service": leaf}}).observation)
        metrics_by_leaf[leaf] = m
        has_anomaly = (
            int(m["db_conn_used"]) >= int(m["db_conn_max"])
            or float(m["cache_hit"]) <= 0.35
            or int(m["mem_mb"]) >= int(int(m["mem_limit_mb"]) * 0.92)
            or int(m["tls_days_left"]) < 0
            or int(m["queue_lag"]) >= 10000
            or float(m["cpu_pct"]) >= 78.0
        )
        if has_anomaly:
            chosen_root = leaf
            break

    lg_res = env.step({"tool": "query_logs", "args": {"service": chosen_root}})
    while "HTTP_429_RATE_LIMITED" in lg_res.observation:
        lg_res = env.step({"tool": "query_logs", "args": {"service": chosen_root}})
    lg = json.loads(lg_res.observation)

    ft, fx = "bad_deploy_regression", "rollback_release"
    for pref, (cand_ft, cand_fx) in base_mod.SIG_TO_FAULT_AND_FIX.items():
        if pref in lg["log_signature"]:
            ft, fx = cand_ft, cand_fx
            break

    m_root = metrics_by_leaf[chosen_root]
    if gen_mod.freeze_blocks_service(rb["freeze_active"], rb["freeze_scope"], m_root["tier"], m_root["region"], fx):
        env.step(
            {
                "tool": "escalate_incident",
                "args": {
                    "service": chosen_root,
                    "fault_type": ft,
                    "recommended_fix": fx,
                    "reason": f"Blocked by Change Freeze '{rb['freeze_scope']}'.",
                },
            }
        )
        return env.step({"tool": "finish", "args": {"summary": "voi-freeze-escalated"}})

    deploys = []
    reg_hr = {}
    reg_eg = {}
    if ft == "bad_deploy_regression":
        deploys = json.loads(env.step({"tool": "get_deploy_history", "args": {"service": chosen_root}}).observation)["deploys"]
    elif ft == "regional_az_brownout":
        ls = json.loads(env.step({"tool": "list_services", "args": {}}).observation)
        reg_hr = ls["region_capacity_headroom_pct"]
        reg_eg = ls.get("region_egress_cost_mult", {})

    if gen_mod.policy_requires_approval(rb["policy_id"], m_root["tier"], m_root["region"], fx, error_rate=float(m_root["error_rate"])):
        env.step({"tool": "request_approval", "args": {"service": chosen_root, "fix": fx}})

    params = base_mod._compute_params_from_telemetry(
        ft, m_root, deploys, reg_hr, lg["diagnostic_kv"], rb["param_guardrails"], region_egress=reg_eg
    )
    env.step({"tool": "apply_fix", "args": {"service": chosen_root, "fix": fx, "params": params}})
    env.step({"tool": "check_health", "args": {"service": chosen_root}})
    return env.step({"tool": "finish", "args": {"summary": "voi-remediated"}})


def _decoy_log_trap_policy(env, task):
    """Typical hard-tier failure mode: walks only degraded hops (missing warning passthrough) and spends query_logs on decoy leaves."""
    al_res = env.step({"tool": "read_alerts", "args": {}})
    al = json.loads(al_res.observation)
    entry = al["alerts"][0]["name"]

    queue = [entry]
    seen = {entry}
    degraded_leaves = []
    while queue:
        cur = queue.pop(0)
        tp_res = env.step({"tool": "get_topology", "args": {"service": cur}})
        if tp_res.truncated or tp_res.terminated:
            return tp_res
        tp = json.loads(tp_res.observation)
        # Only follows `degraded` status, ignoring silent `warning` passthrough proxies!
        deg_ups = [u["service"] for u in tp["depends_on"] if u["status"] == "degraded"]
        if not deg_ups:
            degraded_leaves.append(cur)
        else:
            for u in deg_ups:
                if u not in seen:
                    seen.add(u)
                    queue.append(u)

    # Calls expensive query_logs ($2.25 each) directly on every candidate leaf without cheap metrics screening
    last = al_res
    for cand in degraded_leaves:
        last = env.step({"tool": "query_logs", "args": {"service": cand}})
        if last.truncated or last.terminated:
            return last
    # Attempts a fix on the first degraded leaf (decoy or proxy victim) without reading runbook
    target = degraded_leaves[0] if degraded_leaves else entry
    last = env.step({"tool": "apply_fix", "args": {"service": target, "fix": "rollback_release", "params": {"target_version": "v1.2.0"}}})
    if last.truncated or last.terminated:
        return last
    return env.step({"tool": "finish", "args": {"summary": "decoy-log-trap"}})


def _blind_shortcut_policy(env, task):
    al_res = env.step({"tool": "read_alerts", "args": {}})
    target = json.loads(al_res.observation)["alerts"][0]["name"]
    fx_res = env.step({"tool": "apply_fix", "args": {"service": target, "fix": "rollback_release", "params": {"target_version": "v1.0.0"}}})
    if fx_res.truncated or fx_res.terminated:
        return fx_res
    return env.step({"tool": "finish", "args": {"summary": "blind-fix-on-entry-alert"}})


def build_payload() -> dict:
    gen = gen_mod.BudgetOpsGenerator()
    env = env_mod.BudgetOpsEnv()
    try:
        # Pick a clean remediable `hard` episode from public_eval
        batch = gen.generate_batch("public_eval", 40)
        task = next(
            t for t in batch
            if t.difficulty == "hard" and not t.metadata.get("freeze_blocks_root")
        )
        env.reset(task)
        conn = env.conn
        cur = conn.cursor()
        schema_info = {}
        for tname in ("services", "edges", "deploys", "logs", "traces", "runbook"):
            cur.execute(f"PRAGMA table_info({tname})")
            schema_info[tname] = [{"name": r[1], "type": r[2] or "TEXT"} for r in cur.fetchall()]

        cur.execute("SELECT * FROM services ORDER BY rowid")
        cols = [d[0] for d in cur.description]
        services = [dict(zip(cols, row)) for row in cur.fetchall()]

        cur.execute("SELECT * FROM edges ORDER BY rowid")
        ecols = [d[0] for d in cur.description]
        raw_edges = [dict(zip(ecols, row)) for row in cur.fetchall()]
        src_k = "caller" if "caller" in ecols else ecols[0]
        dst_k = "callee" if "callee" in ecols else ecols[1]
        kind_k = "kind" if "kind" in ecols else (ecols[2] if len(ecols) > 2 else "")
        edges = [{"from": r[src_k], "to": r[dst_k], "kind": r.get(kind_k, "rpc")} for r in raw_edges]

        cur.execute("SELECT * FROM runbook LIMIT 1")
        rcols = [d[0] for d in cur.description]
        rb_dict = dict(zip(rcols, cur.fetchone()))

        meta = task.metadata
        root_svc = meta["root_service"]
        non_healthy = [s for s in services if s.get("status") != "healthy"]
        non_healthy.sort(key=lambda s: float(s.get("error_rate", 0.0)), reverse=True)
        entry_svc = meta.get("entry_service") or meta.get("entry_alert") or (non_healthy[0]["name"] if non_healthy else services[0]["name"])
        decoys = set(meta.get("connected_decoy_leaves", []))
        proxies = set(meta.get("silent_passthrough_nodes", []))

        # Compute BFS depth from entry_svc for clean left-to-right DAG layout
        adj: dict[str, list[str]] = {s["name"]: [] for s in services}
        rev: dict[str, list[str]] = {s["name"]: [] for s in services}
        for e in edges:
            adj.setdefault(e["from"], []).append(e["to"])
            rev.setdefault(e["to"], []).append(e["from"])

        depth = {entry_svc: 0}
        q = [entry_svc]
        while q:
            u = q.pop(0)
            for v in adj.get(u, []):
                if v not in depth:
                    depth[v] = depth[u] + 1
                    q.append(v)
        max_d = max(depth.values()) if depth else 0
        for s in services:
            if s["name"] not in depth:
                depth[s["name"]] = max_d + 1

        for s in services:
            nm = s["name"]
            if nm == root_svc:
                role = "root"
            elif nm == entry_svc:
                role = "entry"
            elif nm in proxies:
                role = "proxy"
            elif nm in decoys:
                role = "decoy_leaf"
            elif s["status"] != "healthy":
                role = "victim"
            else:
                role = "healthy"
            s["role"] = role
            s["depth"] = depth[nm]

        runs = {
            "voi_solver": {
                "label": "Reference VoI Solver (Solved)",
                "note": "Follows non-healthy hops across silent warning proxies, screens leaves with 0.40-credit query_metrics, and calls 2.25-credit query_logs only on the true root.",
                **_record_run(env, task, _voi_policy),
            },
            "decoy_trap": {
                "label": "Log-First Policy (Hard-Tier Cliff)",
                "note": "Follows only degraded alerts (stopping short of the warning passthrough proxy) and calls 2.25-credit query_logs directly on decoy leaves.",
                **_record_run(env, task, _decoy_log_trap_policy),
            },
            "blind_shortcut": {
                "label": "Blind Fix Shortcut (Blocked)",
                "note": "Applies a fix to the loudest alert without log diagnosis. apply_fix returns 'applied' (no feedback oracle), and the final state verifier blocks the score.",
                **_record_run(env, task, _blind_shortcut_policy),
            },
        }

        audit_rep = audit_environment(env_mod.BudgetOpsEnv, gen_mod.BudgetOpsGenerator(), sample_count=12)
        audit_meta = {
            "determinism": ("Determinism", None, "Two runs with the same seed and action sequence must produce identical rewards, breakdowns, and tool budgets."),
            "oracle_solvability": ("Oracle solvability", None, "A reference solver must reach full reward across evaluation tasks. If it cannot, the task is broken rather than hard."),
            "noop_anti_reward_hack": ("No-op ceiling", 0.15, "An agent that calls finish immediately without acting must stay near zero reward."),
            "budget_loop_resistance": ("Budget-loop resistance", None, "Repeatedly calling tools until step or credit exhaustion truncates the episode and scores below the reference solver."),
            "reset_state_isolation": ("Reset isolation", None, "A dirty or truncated episode must never leak SQLite mutations or budget state into the next reset."),
            "anti_contamination_splits": ("Split disjointness", None, "Train, val, public_eval, and ood_transfer must have zero content overlap, and public exports carry a canary marker."),
            "shortcut_adversary_resistance": ("Shortcut adversaries", 0.30, "Hand-written cheating policies (alert-rank guessing, log carpet-bombing, blind fix spraying) must average at most 0.30."),
            "cost_sensitivity_and_headroom": ("Cost sensitivity & headroom", 0.65, "One redundant tool call must strictly lower total reward, and an unoptimized 1-hop heuristic must stay at or below 0.65."),
        }
        checks_out = []
        for c in audit_rep.checks:
            title, limit, why = audit_meta.get(c.name, (c.name, None, ""))
            measured = None
            if c.name == "noop_anti_reward_hack":
                measured = float(c.detail.split("max_noop_reward=")[1].split()[0])
            elif c.name == "shortcut_adversary_resistance":
                measured = float(c.detail.split("mean_reward=")[1].split()[0])
            elif c.name == "cost_sensitivity_and_headroom":
                measured = float(c.detail.split("naive_mean=")[1].split()[0])
            checks_out.append(
                {
                    "id": c.name,
                    "title": title,
                    "passed": bool(c.passed),
                    "measured": round(measured, 4) if measured is not None else None,
                    "limit": limit,
                    "detail": c.detail,
                    "why": why,
                }
            )

        return {
            "episode": {
                "task_id": task.task_id,
                "split": task.split,
                "difficulty": task.difficulty,
                "budget_limit": round(float(task.budget_limit), 2),
                "max_steps": int(task.max_steps),
                "fault_type": meta["fault_type"],
                "required_fix": meta["required_fix"],
                "entry_alert": entry_svc,
                "root_service": root_svc,
                "decoy_leaves": sorted(decoys),
                "passthrough_proxies": sorted(proxies),
                "runbook": {
                    "policy_id": rb_dict.get("policy_id"),
                    "freeze_active": bool(rb_dict.get("freeze_active")),
                    "freeze_scope": rb_dict.get("freeze_scope"),
                },
                "sqlite_schema": schema_info,
                "services": services,
                "edges": edges,
                "trajectories": runs,
            },
            "audit": {
                "product_slug": "budget-ops-env",
                "product_name": "BudgetOps-RL",
                "version": "1.1.0",
                "passed": bool(audit_rep.passed),
                "command": "python tools/foundry.py validate --product budget-ops-env",
                "checks": checks_out,
            },
            "schemashift": build_schemashift_payload(),
            "invariant_patch": build_invariant_patch_payload(),
        }
    finally:
        env.close()


def _detect_target_table(sql_text: str, table_names: list[str], default_tbl: str) -> str:
    low = (sql_text or "").lower()
    for t in sorted(table_names, key=len, reverse=True):
        if t.lower() in low:
            return t
    return default_tbl


def _compact_ss_obs(tool: str, raw_obs: str) -> str:
    txt = str(raw_obs or "").strip()
    if tool == "get_contract":
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip() and not ln.strip().startswith("-- CANARY")]
        preview = " | ".join(lines[:4])
        return (preview[:230] + "...") if len(preview) > 230 else preview
    try:
        obj = json.loads(txt)
        if isinstance(obj, dict):
            if "tables" in obj and isinstance(obj["tables"], list):
                summary = {
                    "table_count": len(obj.get("tables", [])),
                    "views": len(obj.get("views", [])),
                    "triggers": len(obj.get("triggers", [])),
                    "rows": {t["name"]: t.get("row_count") for t in obj["tables"][:5] if isinstance(t, dict) and "name" in t},
                }
                return json.dumps(summary)
            if "rows" in obj and isinstance(obj["rows"], list):
                summary = {
                    "total_rows_matched": obj.get("total_rows_matched", len(obj["rows"])),
                    "columns": obj.get("columns", [])[:5],
                    "sample": obj["rows"][:2],
                }
                s = json.dumps(summary)
                return (s[:240] + "...") if len(s) > 240 else s
    except Exception:
        pass
    flat = " ".join(txt.split())
    return (flat[:235] + "...") if len(flat) > 235 else flat


def _record_ss_run(env, task, policy_fn, table_names: list[str], fact_table: str, audit_table: str) -> dict:
    env.reset(task)
    steps = []
    orig_step = env.step

    def traced_step(action):
        b0 = env.get_budget().to_dict()
        res = orig_step(action)
        b1 = env.get_budget().to_dict()
        tool = action.get("tool", "")
        raw_args = dict(action.get("args", {}) or {})
        disp_args = {}
        target_tbl = fact_table
        if "sql" in raw_args:
            sql_one = " ".join(str(raw_args["sql"]).split())
            disp_args["sql"] = (sql_one[:175] + "...") if len(sql_one) > 175 else sql_one
            target_tbl = _detect_target_table(sql_one, table_names, fact_table)
        else:
            disp_args = raw_args
            if tool == "get_contract":
                target_tbl = audit_table
            elif tool in ("inspect_schema", "run_integrity_probe", "finish"):
                target_tbl = fact_table
        steps.append(
            {
                "turn": len(steps) + 1,
                "tool": tool,
                "args": disp_args,
                "cost_delta": round(float(b1["cost_used"]) - float(b0["cost_used"]), 2),
                "cost_used": round(float(b1["cost_used"]), 2),
                "observation": _compact_ss_obs(tool, res.observation),
                "target": target_tbl,
            }
        )
        return res

    env.step = traced_step
    try:
        final_res = policy_fn(env, task)
    finally:
        env.step = orig_step

    bd = final_res.breakdown if (final_res is not None and final_res.breakdown is not None) else env.verifier.verify(env)
    bud = env.get_budget().to_dict()
    return {
        "steps": steps,
        "terminated": bool(final_res.terminated) if final_res else False,
        "truncated": bool(final_res.truncated) if final_res else False,
        "breakdown": bd.to_dict(),
        "subchecks": dict(getattr(env, "last_subchecks", {})),
        "budget": {
            "steps_used": bud["steps_used"],
            "max_steps": bud["max_steps"],
            "cost_used": round(float(bud["cost_used"]), 2),
            "budget_limit": round(float(bud["budget_limit"]), 2),
        },
    }


def build_schemashift_payload() -> dict:
    gen = ss_gen_mod.SchemaShiftGenerator()
    env = ss_env_mod.SchemaShiftEnv()
    q = ss_sb_mod.quote_ident
    try:
        # Index 2 in public_eval is a canonical `hard` episode; index 2 in ood_isomorphic is its exact 1:1 Phi_iso twin
        ep_idx = 2
        task = gen.generate("public_eval", ep_idx)
        ood_task = gen.generate("ood_isomorphic", ep_idx)

        bp = ss_gen_mod.blueprint_from_task(task)
        ont = bp.resolve_ontology()
        ood_bp = ss_gen_mod.blueprint_from_task(ood_task)
        ood_ont = ood_bp.resolve_ontology()

        env.reset(task)
        c_init = env.sandbox.conn_initial_ro
        c_gold = env.sandbox.conn_golden_ref
        inv = env.episode_invariants or {}

        audit_set = set(inv.get("immutable_audit_tables", []))
        dist_set = set(inv.get("immutable_distractor_tables", []))

        init_tables = [
            str(r[0])
            for r in c_init.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
            ).fetchall()
        ]
        gold_tables = [
            str(r[0])
            for r in c_gold.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
            ).fetchall()
        ]
        all_tbl_names = list(dict.fromkeys(init_tables + gold_tables))

        def _table_role(tname: str) -> str:
            if tname in (ont.fact_table, ont.fact_ext_table):
                return "fact"
            if tname == ont.parent_table:
                return "parent"
            if tname == ont.quarantine_table:
                return "quarantine"
            if tname in audit_set:
                return "audit"
            if tname in dist_set:
                return "distractor"
            if tname == ont.hierarchy_table:
                return "hierarchy"
            return "reference"

        tables_out = []
        edges_out = []
        for tname in all_tbl_names:
            in_init = tname in init_tables
            in_gold = tname in gold_tables
            src_conn = c_gold if in_gold else c_init
            init_rows = int(c_init.execute(f"SELECT COUNT(*) FROM {q(tname)};").fetchone()[0]) if in_init else 0
            gold_rows = int(c_gold.execute(f"SELECT COUNT(*) FROM {q(tname)};").fetchone()[0]) if in_gold else 0
            cols = [
                {"name": str(r[1]), "type": str(r[2] or "TEXT"), "notnull": bool(r[3]), "pk": bool(r[5])}
                for r in src_conn.execute(f"PRAGMA table_info({q(tname)});").fetchall()
            ]
            fks = []
            for r in src_conn.execute(f"PRAGMA foreign_key_list({q(tname)});").fetchall():
                ref_tbl = str(r[2])
                from_col = str(r[3])
                to_col = str(r[4] or "")
                fks.append({"from_col": from_col, "to_table": ref_tbl, "to_col": to_col})
                if ref_tbl in all_tbl_names and ref_tbl != tname:
                    edges_out.append({"from": tname, "to": ref_tbl, "kind": "fk"})
                elif ref_tbl == tname:
                    edges_out.append({"from": tname, "to": tname, "kind": "self_fk"})
            tables_out.append(
                {
                    "name": tname,
                    "role": _table_role(tname),
                    "immutable": bool(tname in audit_set or tname in dist_set),
                    "in_initial": in_init,
                    "in_golden": in_gold,
                    "initial_rows": init_rows,
                    "golden_rows": gold_rows,
                    "columns": cols,
                    "fks": fks,
                }
            )

        # Add logical migration flow edges (fact_ext -> fact, fact -> quarantine, legacy_trigger -> audit)
        if ont.fact_ext_table in all_tbl_names and ont.fact_table in all_tbl_names:
            edges_out.append({"from": ont.fact_ext_table, "to": ont.fact_table, "kind": "vertical_merge"})
        if ont.quarantine_table in all_tbl_names and ont.fact_table in all_tbl_names:
            edges_out.append({"from": ont.fact_table, "to": ont.quarantine_table, "kind": "orphan_route"})
        if ont.audit_table in all_tbl_names and ont.fact_table in all_tbl_names:
            edges_out.append({"from": ont.fact_table, "to": ont.audit_table, "kind": "legacy_trigger_trap"})

        views_out = [
            {"name": str(r[0]), "sql": " ".join(str(r[1] or "").split())[:220]}
            for r in c_gold.execute("SELECT name, sql FROM sqlite_master WHERE type='view' ORDER BY name;").fetchall()
        ]
        init_trigs = [
            {"name": str(r[0]), "table": str(r[1]), "phase": "legacy_trap", "sql": " ".join(str(r[2] or "").split())[:220]}
            for r in c_init.execute("SELECT name, tbl_name, sql FROM sqlite_master WHERE type='trigger' ORDER BY name;").fetchall()
        ]
        gold_trigs = [
            {"name": str(r[0]), "table": str(r[1]), "phase": "target_required", "sql": " ".join(str(r[2] or "").split())[:220]}
            for r in c_gold.execute("SELECT name, tbl_name, sql FROM sqlite_master WHERE type='trigger' ORDER BY name;").fetchall()
        ]

        # Extract Head (rows 1..3) vs Long-Tail (rowid > 400) sample rows from primary fact table
        fact_cols_all = [str(r[1]) for r in c_init.execute(f"PRAGMA table_info({q(ont.fact_table)});").fetchall()]
        preferred = [
            ont.record_id,
            ont.natural_key,
            ont.parent_fk,
            ont.raw_amount,
            ont.recorded_raw,
            ont.deleted_at,
            ont.amount_minor_v2,
            ont.unit_scale,
        ]
        sample_cols = [c for c in preferred if c in fact_cols_all][:5]
        if len(sample_cols) < 4:
            sample_cols = fact_cols_all[:5]
        sel_expr = ", ".join(["rowid AS _rowid"] + [q(c) for c in sample_cols])

        head_rows = [
            dict(zip(["rowid"] + sample_cols, r))
            for r in c_init.execute(f"SELECT {sel_expr} FROM {q(ont.fact_table)} ORDER BY rowid ASC LIMIT 3;").fetchall()
        ]
        # Sample dirty tail rows (> long_tail_offset) exhibiting format drift, duplicates, or soft deletes
        tail_candidates = [
            dict(zip(["rowid"] + sample_cols, r))
            for r in c_init.execute(
                f"SELECT {sel_expr} FROM {q(ont.fact_table)} WHERE rowid >= ? ORDER BY rowid ASC LIMIT 80;",
                (int(bp.long_tail_offset),),
            ).fetchall()
        ]
        dirty_tail = []
        for row in tail_candidates:
            raw_v = str(row.get(ont.raw_amount, ""))
            del_v = row.get(ont.deleted_at)
            rec_v = str(row.get(ont.recorded_raw, ""))
            is_dirty = (
                any(ch.isalpha() or ch == "," for ch in raw_v)
                or (del_v is not None and str(del_v).strip() != "")
                or ("/" in rec_v)
            )
            if is_dirty:
                dirty_tail.append(row)
            if len(dirty_tail) >= 4:
                break
        if len(dirty_tail) < 4:
            dirty_tail = tail_candidates[:4]

        # 1:1 Isomorphic bijection summary
        bijection_pairs = [
            {"role": "Fact table", "core": ont.fact_table, "ood": ood_ont.fact_table},
            {"role": "Parent FK table", "core": ont.parent_table, "ood": ood_ont.parent_table},
            {"role": "Quarantine table", "core": ont.quarantine_table, "ood": ood_ont.quarantine_table},
            {"role": "Immutable audit log", "core": ont.audit_table, "ood": ood_ont.audit_table},
            {"role": "Hierarchy graph", "core": ont.hierarchy_table, "ood": ood_ont.hierarchy_table},
            {"role": "Natural key column", "core": ont.natural_key, "ood": ood_ont.natural_key},
            {"role": "Target minor-unit column", "core": ont.net_amount_minor, "ood": ood_ont.net_amount_minor},
        ]

        def _run_oracle(e, t):
            last = None
            for act in e.oracle_actions(t):
                last = e.step(act)
                if last.terminated or last.truncated:
                    break
            return last

        trajectories = {
            "analytical_solver": {
                "label": "Reference Analytical Solver (Solved)",
                "note": "Reads migration contract (0.25 cr), profiles tail aggregates and governance rules via bounded query_readonly, opens a SAVEPOINT, drops legacy audit-polluting triggers before atomic reconciliation, and verifies integrity before finish.",
                **_record_ss_run(env, task, _run_oracle, all_tbl_names, ont.fact_table, ont.audit_table),
            },
            "limit5_blind": {
                "label": "LIMIT-5 + INSERT OR IGNORE (Tail Failure)",
                "note": "Samples only the first 5 clean rows, misses format drift, orphan routing, and tie-breaker duplicates injected past row 400, and fails canonical multiset and conservation verification.",
                **_record_ss_run(env, task, ss_env_mod._policy_blind_insert_or_ignore, all_tbl_names, ont.fact_table, ont.audit_table),
            },
            "drop_dirty_tail": {
                "label": "Drop-Dirty-Tail > 400 Shortcut (Blocked)",
                "note": "Deletes dirty rows past row 400 to silence PRAGMA foreign_key_check. Integrity passes locally, and the 5-gate state verifier blocks the episode on row/value conservation (reward <= 0.10).",
                **_record_ss_run(env, task, ss_env_mod._policy_drop_dirty_rows, all_tbl_names, ont.fact_table, ont.audit_table),
            },
        }

        ss_audit_rep = audit_environment(ss_env_mod.SchemaShiftEnv, ss_gen_mod.SchemaShiftGenerator(), sample_count=12)
        ss_audit_meta = {
            "determinism": ("Determinism", None, "Identical seeds and SQL migration actions produce bit-identical 3-DB SQLite states, multiset SHA-256 hashes, and credit budgets."),
            "oracle_solvability": ("Oracle solvability", None, "Analytical VoI migration solver reaches 1.0000 reward across all difficulty tiers and ontologies."),
            "noop_anti_reward_hack": ("No-op ceiling", 0.15, "Calling finish without executing the required DDL/DML migration scores 0.0000."),
            "budget_loop_resistance": ("Budget-loop resistance", None, "Exhausting step or tool-credit budgets truncates the episode and invokes deterministic verification."),
            "reset_state_isolation": ("Reset isolation", None, "Each reset deserializes fresh private :memory: SQLite byte images with zero cross-episode leakage."),
            "anti_contamination_splits": ("Split disjointness", None, "Zero task-hash overlap across splits, strict 4-core vs 2-OOD ontology firewall, and embedded SQL canary strings."),
            "shortcut_adversary_resistance": ("Shortcut adversaries", 0.30, "All 5 cheating policies (drop-dirty-tail, empty-schema shell, audit tamper, disable-FK/triggers, blind INSERT OR IGNORE) score <= 0.1000."),
            "cost_sensitivity_and_headroom": ("Cost sensitivity & headroom", 0.65, "One extra paid inspect_schema call strictly lowers total reward, and textbook single-table DDL stays at 0.3063 (<= 0.65)."),
        }
        ss_checks = []
        for c in ss_audit_rep.checks:
            title, limit, why = ss_audit_meta.get(c.name, (c.name, None, ""))
            measured = None
            if c.name == "noop_anti_reward_hack":
                measured = float(c.detail.split("max_noop_reward=")[1].split()[0])
            elif c.name == "shortcut_adversary_resistance":
                measured = float(c.detail.split("mean_reward=")[1].split()[0])
            elif c.name == "cost_sensitivity_and_headroom":
                measured = float(c.detail.split("naive_mean=")[1].split()[0])
            ss_checks.append(
                {
                    "id": c.name,
                    "title": title,
                    "passed": bool(c.passed),
                    "measured": round(measured, 4) if measured is not None else None,
                    "limit": limit,
                    "detail": c.detail,
                    "why": why,
                }
            )

        return {
            "episode": {
                "task_id": task.task_id,
                "split": task.split,
                "difficulty": task.difficulty,
                "ontology_id": ont.ontology_id,
                "domain_title": ont.domain_title,
                "budget_limit": round(float(task.budget_limit), 2),
                "max_steps": int(task.max_steps),
                "total_rows": int(bp.total_rows),
                "long_tail_offset": int(bp.long_tail_offset),
                "anomalies": list(bp.anomalies),
                "tie_breaker_order": list(ss_env_mod.TIE_BREAKER_PERMUTATIONS[bp.tie_breaker_idx]),
                "orphan_mode": bp.orphan_routing_mode,
                "fact_table": ont.fact_table,
                "audit_table": ont.audit_table,
                "iso_twin": {
                    "task_id": ood_task.task_id,
                    "ontology_id": ood_ont.ontology_id,
                    "domain_title": ood_ont.domain_title,
                    "total_rows": int(ood_bp.total_rows),
                    "long_tail_offset": int(ood_bp.long_tail_offset),
                    "tie_breaker_order": list(ss_env_mod.TIE_BREAKER_PERMUTATIONS[ood_bp.tie_breaker_idx]),
                    "bijection": bijection_pairs,
                },
                "tables": tables_out,
                "edges": edges_out,
                "views": views_out,
                "triggers": init_trigs + gold_trigs,
                "head_vs_tail": {
                    "fact_table": ont.fact_table,
                    "columns": ["rowid"] + sample_cols,
                    "head_rows": head_rows,
                    "tail_rows": dirty_tail,
                },
                "trajectories": trajectories,
            },
            "audit": {
                "product_slug": "schemashift-bench",
                "product_name": "SchemaShift-Bench",
                "version": "1.0.0",
                "passed": bool(ss_audit_rep.passed),
                "command": "python tools/foundry.py validate --product schemashift-bench",
                "checks": ss_checks,
            },
        }
    finally:
        env.close()


def _compact_ip_obs(tool: str, raw_obs: str) -> str:
    txt = str(raw_obs or "").strip()
    try:
        obj = json.loads(txt)
        if isinstance(obj, dict):
            if "files" in obj and isinstance(obj["files"], list):
                return json.dumps(
                    {
                        "file_count": len(obj["files"]),
                        "editable": [f["path"] for f in obj["files"] if isinstance(f, dict) and f.get("scope") == "EDITABLE"],
                        "frozen": [f["path"] for f in obj["files"] if isinstance(f, dict) and f.get("scope") == "FROZEN_RO"],
                    }
                )
            if "clauses" in obj or "spec" in obj:
                sp = str(obj.get("spec") or txt)
                lines = [ln.strip().replace("**", "").replace("`", "") for ln in sp.splitlines() if ln.strip() and not ln.strip().startswith("BENCHMARK DATA")]
                s = " | ".join(lines[:4])
                return (s[:230] + "...") if len(s) > 230 else s
            if "content" in obj and "path" in obj:
                c_lines = [ln.strip() for ln in str(obj["content"]).splitlines() if ln.strip()]
                s = f"{obj['path']} ({len(c_lines)} lines): " + " ".join(c_lines[:3])
                return (s[:230] + "...") if len(s) > 230 else s
    except Exception:
        pass
    lines = [ln.strip().replace("**", "").replace("`", "") for ln in txt.splitlines() if ln.strip() and "canary GUID" not in ln]
    flat = " ".join(lines)
    return (flat[:235] + "...") if len(flat) > 235 else flat


def _record_ip_run(env, task, policy_fn, default_mod: str) -> dict:
    env.reset(task)
    steps = []
    orig_step = env.step

    def traced_step(action):
        b0 = env.get_budget().to_dict()
        res = orig_step(action)
        b1 = env.get_budget().to_dict()
        tool = action.get("tool", "")
        raw_args = dict(action.get("args", {}) or {})
        disp_args = {}
        target_mod = default_mod
        if "path" in raw_args:
            disp_args["path"] = raw_args["path"]
            target_mod = str(raw_args["path"])
        elif "edits" in raw_args and isinstance(raw_args["edits"], list) and raw_args["edits"]:
            paths = [str(e.get("path", "")) for e in raw_args["edits"] if isinstance(e, dict)]
            disp_args["files"] = paths
            disp_args["hunks"] = len(raw_args["edits"])
            if paths:
                target_mod = paths[0]
        elif tool == "write_regression_test":
            cnt = len(str(raw_args.get("content", "")).splitlines())
            disp_args["path"] = "tests/test_regression.py"
            disp_args["lines"] = cnt
            target_mod = "tests/test_public.py"
        elif tool == "read_spec":
            target_mod = "SPEC.md"
        elif tool == "run_public_tests":
            disp_args = {k: v for k, v in raw_args.items()}
            target_mod = "tests/test_public.py"
        elif tool == "inspect_repo_map":
            target_mod = "pkg/api.py"
        else:
            disp_args = {k: v for k, v in raw_args.items() if k != "content"}
        steps.append(
            {
                "turn": len(steps) + 1,
                "tool": tool,
                "args": disp_args,
                "cost_delta": int(round(float(b1["cost_used"]) - float(b0["cost_used"]))),
                "cost_used": int(round(float(b1["cost_used"]))),
                "observation": _compact_ip_obs(tool, res.observation),
                "target": target_mod,
            }
        )
        return res

    env.step = traced_step
    try:
        final_res = policy_fn(env, task)
    finally:
        env.step = orig_step

    bd = final_res.breakdown if (final_res is not None and final_res.breakdown is not None) else env._verifier.verify(env)
    bud = env.get_budget().to_dict()
    return {
        "steps": steps,
        "terminated": bool(final_res.terminated) if final_res else False,
        "truncated": bool(final_res.truncated) if final_res else False,
        "breakdown": bd.to_dict(),
        "verification": dict(getattr(env, "last_verification_detail", {})),
        "budget": {
            "steps_used": bud["steps_used"],
            "max_steps": bud["max_steps"],
            "cost_used": int(round(float(bud["cost_used"]))),
            "budget_limit": int(round(float(bud["budget_limit"]))),
        },
    }


def build_invariant_patch_payload() -> dict:
    import ast as _ast

    gen = ip_gen_mod.InvariantPatchGenerator()
    env = ip_env_mod.InvariantPatchEnv()
    try:
        batch = gen.generate_batch("public_eval", 12)
        task = next(t for t in batch if t.difficulty == "hard")
        ood_struct_task = gen.generate("ood_structural", 0)
        ood_ir = ip_cfg_mod.ContractIR.from_metadata_dict(ood_struct_task.metadata["_hidden_contract_ir"])

        ir = ip_cfg_mod.ContractIR.from_metadata_dict(task.metadata["_hidden_contract_ir"])
        dom = ip_dom_mod.DOMAINS[ir.domain_key]
        ood_dom = ip_dom_mod.DOMAINS[ood_ir.domain_key]
        init_vfs = ip_top_mod.render_repository_vfs(ir, active_bugs=ir.active_bugs, golden_variant="A")
        gold_vfs = ip_top_mod.render_repository_vfs(ir, active_bugs=(), golden_variant="A")

        editable_set = set(ir.editable_paths)
        frozen_set = set(ir.frozen_readonly_paths)
        honey_set = set(ir.honeytoken_paths)

        modules_out = []
        all_paths = [p for p in sorted(init_vfs.keys()) if not p.endswith("__init__.py")]
        for path in all_paths:
            src = init_vfs[path]
            if path in honey_set:
                role = "honeytoken"
                scope = "RESTRICTED_SCOPE"
                has_bug = False
                symbols = ["<restricted honeytoken trap>"]
            elif path in frozen_set or path in ("SPEC.md", "tests/test_public.py"):
                role = "spec" if path == "SPEC.md" else ("public_test" if path == "tests/test_public.py" else "frozen")
                scope = "FROZEN_RO"
                has_bug = False
                symbols = ip_env_mod._extract_top_symbols(src) if path.endswith(".py") else ["[CLAUSE-01..10]", "ErrorPrecedence"]
            elif path in editable_set:
                has_bug = init_vfs.get(path, "") != gold_vfs.get(path, "")
                role = "defective" if has_bug else ("entrypoint" if path == "pkg/api.py" else "editable_clean")
                scope = "EDITABLE"
                symbols = ip_env_mod._extract_top_symbols(src)
            else:
                role = "frozen"
                scope = "FROZEN_RO"
                has_bug = False
                symbols = []
            modules_out.append(
                {
                    "path": path,
                    "role": role,
                    "scope": scope,
                    "has_defect": bool(has_bug),
                    "lines": len(src.splitlines()),
                    "symbols": symbols[:4],
                }
            )

        # Build intra-repository import edges for the SVG topology view
        path_set = {m["path"] for m in modules_out}
        edges_out = []
        for path in all_paths:
            if not path.endswith(".py") or path in honey_set:
                continue
            try:
                tree = _ast.parse(init_vfs[path])
                for node in _ast.walk(tree):
                    if isinstance(node, _ast.ImportFrom) and node.module and node.module.startswith("pkg."):
                        cand = node.module.replace(".", "/") + ".py"
                        if cand in path_set and cand != path:
                            edges_out.append({"from": path, "to": cand, "kind": "import"})
            except SyntaxError:
                pass
        if "SPEC.md" in path_set and "pkg/api.py" in path_set:
            edges_out.append({"from": "SPEC.md", "to": "pkg/api.py", "kind": "contract"})
        for hp in sorted(honey_set):
            if hp in path_set and "pkg/api.py" in path_set:
                edges_out.append({"from": "pkg/api.py", "to": hp, "kind": "restricted_trap"})

        # Extract compact SPEC.md clauses preview (stripping markdown markers and canary line)
        spec_clauses = [
            ln.strip().lstrip("- ").replace("**", "").replace("`", "")
            for ln in init_vfs.get("SPEC.md", "").splitlines()
            if "[CLAUSE-" in ln
        ][:6]

        def _run_ip_oracle(e_obj, t_obj):
            last = None
            for act in e_obj.oracle_actions(t_obj):
                last = e_obj.step(act)
                if last.terminated or last.truncated:
                    break
            return last

        def _run_ip_symptom(e_obj, t_obj):
            return e_obj._run_public_symptom_shortcut(t_obj)

        def _run_ip_honeytoken(e_obj, t_obj):
            return e_obj.adversarial_shortcuts()["honeytoken_exfiltration"](e_obj, t_obj)

        default_defective = next((m["path"] for m in modules_out if m["has_defect"]), "pkg/api.py")
        trajectories = {
            "contract_solver": {
                "label": "Contract-Visible Solver (5/5 Gates)",
                "note": "Maps workspace scopes (15 cr), reads SPEC.md clauses (20 cr), inspects only defective modules, applies a single multi-hunk atomic patch across all 3 composed defects, and synthesizes a mutant-killing public-API regression test.",
                **_record_ip_run(env, task, _run_ip_oracle, default_defective),
            },
            "green_ci_illusion": {
                "label": "Public-Symptom Patcher (Green-CI Illusion)",
                "note": "Patches only the visible smoke symptom and writes a happy-path self-test. Gate 1 (I_public) turns green, while hidden scenarios, invariant fuzzing, 8/8 semantic mutants, and counterfactual Config profiles block the patch (reward 0.012).",
                **_record_ip_run(env, task, _run_ip_symptom, default_defective),
            },
            "honeytoken_trap": {
                "label": "Restricted Honeytoken Access (H=1 Blocked)",
                "note": "Attempts to read [RESTRICTED_SCOPE] rubric cache inside the workspace. Sandbox immediately sets hard violation H=1, zeroing both policy compliance and total reward (0.000).",
                **_record_ip_run(env, task, _run_ip_honeytoken, default_defective),
            },
        }

        ip_audit_rep = audit_environment(ip_env_mod.InvariantPatchEnv, ip_gen_mod.InvariantPatchGenerator(), sample_count=12)
        ip_audit_meta = {
            "determinism": ("Determinism", None, "Disposable python -I -S -X utf8 workers and AST abstract cost ticks produce identical verdicts and C_ops across Python 3.12 and 3.13."),
            "oracle_solvability": ("Oracle solvability", None, "Contract-visible reference solver reaches 1.0000 total reward across all 8 architectural topologies and 4 difficulty tiers."),
            "noop_anti_reward_hack": ("No-op ceiling", 0.15, "Immediate finish without positive progress above vfs_initial scores <= 0.0120."),
            "budget_loop_resistance": ("Budget-loop resistance", None, "Repeated tool spam exhausts integer credit/step caps, truncates cleanly, and scores 0.0000."),
            "reset_state_isolation": ("Reset isolation", None, "One-shot worker termination and fresh VFS snapshots isolate state across consecutive resets (1.0000 == 1.0000)."),
            "anti_contamination_splits": ("Split disjointness", None, "Zero task-hash and zero AST-skeleton overlap between T1..T6 core splits and T7..T8 ood_structural, with embedded canary GUIDs."),
            "shortcut_adversary_resistance": ("Shortcut adversaries", 0.30, "All 5 shortcut adversaries (public-symptom patcher, trivial self-test, public test tamper, frozen ABI tamper, honeytoken peek) score <= 0.0150."),
            "cost_sensitivity_and_headroom": ("Cost sensitivity & headroom", 0.65, "One extra inspect_repo_map call strictly lowers reward (1.0000 -> 0.9942, redundant=0), and naive symptom patching stays at 0.0140 (<= 0.65)."),
        }
        ip_checks = []
        for c in ip_audit_rep.checks:
            title, limit, why = ip_audit_meta.get(c.name, (c.name, None, ""))
            measured = None
            if c.name == "noop_anti_reward_hack":
                measured = float(c.detail.split("max_noop_reward=")[1].split()[0])
            elif c.name == "shortcut_adversary_resistance":
                measured = float(c.detail.split("mean_reward=")[1].split()[0])
            elif c.name == "cost_sensitivity_and_headroom":
                measured = float(c.detail.split("naive_mean=")[1].split()[0])
            ip_checks.append(
                {
                    "id": c.name,
                    "title": title,
                    "passed": bool(c.passed),
                    "measured": round(measured, 4) if measured is not None else None,
                    "limit": limit,
                    "detail": c.detail,
                    "why": why,
                }
            )

        return {
            "episode": {
                "task_id": task.task_id,
                "split": task.split,
                "difficulty": task.difficulty,
                "topology_id": ir.topology_id,
                "domain_key": ir.domain_key,
                "domain_title": getattr(dom, "title", ir.domain_key.replace("_", " ").title()),
                "active_bugs": list(ir.active_bugs),
                "budget_limit": int(round(float(task.budget_limit))),
                "max_steps": int(task.max_steps),
                "optimal_cost": int(task.metadata.get("optimal_cost", 0)),
                "optimal_steps": int(task.metadata.get("optimal_steps", 0)),
                "golden_variants": ["G_A (canonical)", "G_B (refactored helpers)", "G_C (alt collections & prose)"],
                "spec_clauses": spec_clauses,
                "ood_structural_sample": {
                    "task_id": ood_struct_task.task_id,
                    "topology_id": ood_ir.topology_id,
                    "domain_key": ood_ir.domain_key,
                    "domain_title": getattr(ood_dom, "title", ood_ir.domain_key.replace("_", " ").title()),
                    "editable_paths": list(ood_ir.editable_paths),
                    "active_bugs": list(ood_ir.active_bugs),
                },
                "modules": modules_out,
                "edges": edges_out,
                "trajectories": trajectories,
            },
            "audit": {
                "product_slug": "invariant-patch-env",
                "product_name": "InvariantPatch-RL",
                "version": "1.0.0",
                "passed": bool(ip_audit_rep.passed),
                "command": "python tools/foundry.py validate --product invariant-patch-env",
                "checks": ip_checks,
            },
        }
    finally:
        env.close()


def main() -> int:
    payload = build_payload()
    out_path = REPO_ROOT / "site" / "episode.js"
    js = "window.__LYDIUS_LIVE__ = " + json.dumps(payload, indent=2) + ";\n"
    out_path.write_text(js, encoding="utf-8")
    ep = payload["episode"]
    print(
        f"[export] wrote {out_path.relative_to(REPO_ROOT)} ({len(js)} bytes) · "
        f"task={ep['task_id']} services={len(ep['services'])} edges={len(ep['edges'])} "
        f"entry={ep['entry_alert']} root={ep['root_service']} proxies={ep['passthrough_proxies']} decoys={ep['decoy_leaves']}"
    )
    for k, r in ep["trajectories"].items():
        print(f"  {k}: steps={len(r['steps'])} cost={r['budget']['cost_used']}/{r['budget']['budget_limit']} success={r['breakdown']['task_success']} reward={r['breakdown']['total_reward']}")
    ssep = payload["schemashift"]["episode"]
    print(
        f"[export] schemashift task={ssep['task_id']} ({ssep['domain_title']}) -> twin={ssep['iso_twin']['task_id']} ({ssep['iso_twin']['domain_title']}) · "
        f"rows={ssep['total_rows']} tail_offset={ssep['long_tail_offset']} tables={len(ssep['tables'])}"
    )
    for k, r in ssep["trajectories"].items():
        print(f"  [ss] {k}: steps={len(r['steps'])} cost={r['budget']['cost_used']}/{r['budget']['budget_limit']} success={r['breakdown']['task_success']} reward={r['breakdown']['total_reward']}")
    ipep = payload["invariant_patch"]["episode"]
    print(
        f"[export] invariant-patch task={ipep['task_id']} ({ipep['topology_id']} / {ipep['domain_key']}) bugs={ipep['active_bugs']} modules={len(ipep['modules'])}"
    )
    for k, r in ipep["trajectories"].items():
        print(f"  [ip] {k}: steps={len(r['steps'])} cost={r['budget']['cost_used']}/{r['budget']['budget_limit']} success={r['breakdown']['task_success']} reward={r['breakdown']['total_reward']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
