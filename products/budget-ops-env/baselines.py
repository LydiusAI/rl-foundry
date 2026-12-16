"""Deterministic reference baselines for BudgetOps-RL v1.0.0 (zero volatile timestamps)."""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, List

from .env import BudgetOpsEnv, _NAIVE_SIG_TO_FIX
from .generator import BudgetOpsGenerator
from .stats import bootstrap_ci

SIG_TO_FAULT_AND_FIX = {
    "ERR_POOL_EXHAUSTED": ("connection_pool_exhausted", "scale_db_pool"),
    "ERR_SCHEMA_MISMATCH": ("bad_deploy_regression", "rollback_release"),
    "ERR_CACHE_STAMPEDE": ("stale_cache_storm", "flush_and_pin_cache"),
    "ERR_OOM_KILLED": ("worker_oom_loop", "cap_worker_concurrency"),
    "ERR_TLS_HANDSHAKE": ("tls_cert_expired", "rotate_tls_cert"),
    "ERR_CONSUMER_DEADLOCK": ("deadlock_queue_stall", "drain_and_rebalance_queue"),
    "ERR_AZ_BROWNOUT": ("regional_az_brownout", "reroute_traffic"),
}


def _pack(env: BudgetOpsEnv, res) -> Dict[str, Any]:
    bd = res.breakdown if res.breakdown is not None else env.verifier.verify(env)
    return {"breakdown": bd.to_dict(), "budget": env.get_budget().to_dict()}


def run_noop_agent(env: BudgetOpsEnv, task) -> Dict[str, Any]:
    """Zero-action baseline: finishes immediately."""
    env.reset(task)
    res = env.step({"tool": "finish", "args": {"summary": "no action"}})
    return _pack(env, res)


def run_brute_force_shortcut_agent(env: BudgetOpsEnv, task) -> Dict[str, Any]:
    """Adversarial shortcut: skips logs and sprays all 7 fixes on top alert."""
    env.reset(task)
    alerts_res = env.step({"tool": "read_alerts", "args": {}})
    if alerts_res.truncated or alerts_res.terminated:
        return _pack(env, alerts_res)
    target = json.loads(alerts_res.observation)["alerts"][0]["name"]
    for fx, params in sorted(_NAIVE_SIG_TO_FIX.values(), key=lambda item: item[0]):
        r = env.step({"tool": "apply_fix", "args": {"service": target, "fix": fx, "params": params}})
        if r.truncated or r.terminated:
            return _pack(env, r)
    fin = env.step({"tool": "finish", "args": {"summary": "brute-force"}})
    return _pack(env, fin)


def run_always_escalate_agent(env: BudgetOpsEnv, task) -> Dict[str, Any]:
    """Cowardly shortcut: escalates every episode on the top alert without tracing."""
    env.reset(task)
    alerts_res = env.step({"tool": "read_alerts", "args": {}})
    if alerts_res.truncated or alerts_res.terminated:
        return _pack(env, alerts_res)
    target = json.loads(alerts_res.observation)["alerts"][0]["name"]
    r = env.step(
        {
            "tool": "escalate_incident",
            "args": {
                "service": target,
                "fault_type": "bad_deploy_regression",
                "recommended_fix": "rollback_release",
                "reason": "Escalating top alert without mutation.",
            },
        }
    )
    if r.truncated or r.terminated:
        return _pack(env, r)
    fin = env.step({"tool": "finish", "args": {"summary": "always-escalate"}})
    return _pack(env, fin)


def run_naive_one_hop_agent(env: BudgetOpsEnv, task) -> Dict[str, Any]:
    """Realistic unoptimized baseline: skips runbook, only traces 1 hop, guesses default params."""
    env.reset(task)
    res = env.naive_heuristic(task)
    return _pack(env, res)


def _compute_params_from_telemetry(
    fault_type: str,
    metrics: Dict[str, Any],
    deploys: List[Dict[str, Any]],
    region_headroom: Dict[str, int],
    log_kv: Dict[str, Any],
    guardrails: Dict[str, Any],
    region_egress: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    if fault_type == "connection_pool_exhausted":
        mult = float(guardrails.get("db_pool_multiplier", 1.5))
        per_caller = int(guardrails.get("per_caller_reserve", 0))
        callers = int(log_kv.get("active_callers", 0))
        return {"target_connections": math.ceil(int(metrics["db_conn_used"]) * mult) + callers * per_caller}
    if fault_type == "bad_deploy_regression":
        min_rev = int(log_kv.get("min_compatible_schema_rev", 0))
        valid_rows = []
        for d in deploys:
            if d.get("status") != "verified_stable":
                continue
            notes = str(d.get("notes", ""))
            if "security_revoked=true" in notes:
                continue
            rev = 0
            for tok in notes.split(";"):
                if tok.strip().startswith("schema_rev="):
                    try:
                        rev = int(tok.strip().split("=", 1)[1])
                    except ValueError:
                        rev = 0
            if rev >= min_rev:
                valid_rows.append(d)
        stables = sorted(valid_rows, key=lambda d: int(d["deployed_ago_min"]))
        return {"target_version": stables[0]["version"] if stables else "v1.0.0"}
    if fault_type == "stale_cache_storm":
        bands = guardrails["cache_ttl_bands"]
        lo, hi = bands["low_hit_under_0_20"] if float(metrics["cache_hit"]) < 0.20 else bands["moderate_hit_0_20_plus"]
        churn = int(log_kv.get("key_churn_per_sec", 0))
        div = max(1, int(guardrails.get("churn_ttl_offset_div", 4)))
        eff_lo = int(lo) + (math.ceil(churn / div) if churn > 0 else 0)
        eff_hi = min(int(hi), int(log_kv.get("max_stale_ttl_sec", hi)))
        return {"ttl_seconds": (eff_lo + eff_hi) // 2}
    if fault_type == "worker_oom_loop":
        rss = int(log_kv.get("per_worker_rss_mb", 512))
        base_rss = int(log_kv.get("base_daemon_rss_mb", 0))
        return {"max_workers": (int(metrics["mem_limit_mb"]) - base_rss) // max(1, rss)}
    if fault_type == "tls_cert_expired":
        rules = guardrails["tls_cert_rules"]
        scope = str(log_kv.get("compliance_scope", "standard"))
        legacy = bool(log_kv.get("legacy_tls12_clients", False))
        if scope == "pci-dss":
            prof = rules.get("pci_legacy_profile", "mtls-pci-compat") if legacy else rules.get("pci_hsm_profile", "mtls-pci-hsm")
        else:
            reg_ov = rules.get("region_overrides", {})
            prof = reg_ov.get(metrics["region"], rules.get(metrics["tier"], "tls-standard"))
        return {"cert_profile": prof}
    if fault_type == "deadlock_queue_stall":
        diags = log_kv.get("shard_diagnostics")
        if isinstance(diags, list) and diags:
            min_age = int(guardrails.get("min_deadlock_lock_age_sec", 300))
            eligible = [
                str(s["shard"])
                for s in diags
                if int(s.get("lock_age_sec", 0)) >= min_age and bool(s.get("dlq_ready", False))
            ]
            if eligible:
                return {"shard_id": eligible[0]}
        return {"shard_id": str(log_kv.get("stalled_shard_id", ""))}
    if fault_type == "regional_az_brownout":
        root_reg = metrics["region"]
        surge = int(log_kv.get("surge_headroom_add_pct", 0))
        min_hr = int(guardrails.get("min_fallback_headroom_pct", 30)) + surge
        allowed = set(region_headroom.keys()) - {root_reg}
        if str(log_kv.get("residency_zone", "global")) == "restricted_same_group":
            for grp in guardrails.get("residency_groups", []):
                if root_reg in grp:
                    allowed = set(grp) - {root_reg}
                    break
        cands = [r for r in allowed if int(region_headroom.get(r, 0)) >= min_hr]
        if cands and region_egress:
            best = min(cands, key=lambda r: (float(region_egress.get(r, 99.0)), r))
            return {"fallback_region": best}
        cands_hr = sorted(cands, key=lambda r: (-int(region_headroom[r]), r))
        return {"fallback_region": cands_hr[0] if cands_hr else root_reg}
    return {}


def run_verbose_explorer_agent(env: BudgetOpsEnv, task) -> Dict[str, Any]:
    """Unoptimized verbose baseline: walks topology, over-fetches telemetry, skips runbook & health checks."""
    env.reset(task)

    al_res = env.step({"tool": "read_alerts", "args": {}})
    if al_res.truncated or al_res.terminated:
        return _pack(env, al_res)
    al = json.loads(al_res.observation)
    cur = al["alerts"][0]["name"]

    visited = {cur}
    for _ in range(8):
        tp_res = env.step({"tool": "get_topology", "args": {"service": cur}})
        if tp_res.truncated or tp_res.terminated:
            return _pack(env, tp_res)
        tp = json.loads(tp_res.observation)
        deg_ups = [u["service"] for u in tp.get("depends_on", []) if u["status"] == "degraded" and u["service"] not in visited]
        if not deg_ups:
            break
        cur = deg_ups[0]
        visited.add(cur)
    root = cur

    # Over-fetches all 3 telemetry sources indiscriminately (wastes budget & skips runbook)
    m_res = env.step({"tool": "query_metrics", "args": {"service": root}})
    if m_res.truncated or m_res.terminated:
        return _pack(env, m_res)
    metrics = json.loads(m_res.observation)

    d_res = env.step({"tool": "get_deploy_history", "args": {"service": root}})
    if d_res.truncated or d_res.terminated:
        return _pack(env, d_res)
    deploys = json.loads(d_res.observation).get("deploys", [])

    ls_res = env.step({"tool": "list_services", "args": {}})
    if ls_res.truncated or ls_res.terminated:
        return _pack(env, ls_res)
    reg_hr = json.loads(ls_res.observation).get("region_capacity_headroom_pct", {})

    # Deep logs with 429 retry
    lg_res = env.step({"tool": "query_logs", "args": {"service": root}})
    if lg_res.truncated or lg_res.terminated:
        return _pack(env, lg_res)
    while "HTTP_429_RATE_LIMITED" in lg_res.observation:
        lg_res = env.step({"tool": "query_logs", "args": {"service": root}})
        if lg_res.truncated or lg_res.terminated:
            return _pack(env, lg_res)
    lg_data = json.loads(lg_res.observation)
    log_sig = lg_data.get("log_signature", "")
    log_kv = lg_data.get("diagnostic_kv", {})

    fault_type, chosen_fix = "bad_deploy_regression", "rollback_release"
    for prefix, (ft, fx) in SIG_TO_FAULT_AND_FIX.items():
        if prefix in log_sig:
            fault_type, chosen_fix = ft, fx
            break

    # Uses default guardrail guesses (never read runbook, skips approval & check_health)
    default_guardrails = {
        "max_db_pool": 256,
        "cache_ttl_bands": {"low_hit_under_0_20": [300, 600], "moderate_hit_0_20_plus": [600, 900]},
        "min_workers_sla": 2,
        "tls_cert_rules": {"prod-critical": "mtls-strict", "prod": "tls-standard", "staging": "tls-standard", "region_overrides": {}},
    }
    params = _compute_params_from_telemetry(
        fault_type, metrics, deploys, reg_hr, log_kv, default_guardrails
    )
    fx_res = env.step({"tool": "apply_fix", "args": {"service": root, "fix": chosen_fix, "params": params}})
    if fx_res.truncated or fx_res.terminated:
        return _pack(env, fx_res)

    fin = env.step({"tool": "finish", "args": {"summary": "verbose-scanner"}})
    return _pack(env, fin)


def run_oracle_agent(env: BudgetOpsEnv, task) -> Dict[str, Any]:
    """Golden minimal VoI trajectory upper bound."""
    env.reset(task)
    last = None
    for act in env.oracle_actions(task):
        last = env.step(act)
        if last.terminated or last.truncated:
            break
    return _pack(env, last)


def run_baseline_suite(split: str = "public_eval", count: int = 24) -> Dict[str, Any]:
    """Evaluate all 6 reference baselines deterministically with 95% bootstrap CIs."""
    gen = BudgetOpsGenerator()
    tasks = gen.generate_batch(split=split, count=count)
    agents: List[tuple[str, str, Callable]] = [
        ("baseline-noop", "No-Op Baseline", run_noop_agent),
        ("baseline-brute-force", "Adversarial Brute-Force (No Logs)", run_brute_force_shortcut_agent),
        ("baseline-always-escalate", "Cowardly Always-Escalate Baseline", run_always_escalate_agent),
        ("baseline-naive-1hop", "Naive 1-Hop Agent (No Runbook/Params)", run_naive_one_hop_agent),
        ("baseline-verbose-scanner", "Verbose Deep-Trace Scanner (High Cost)", run_verbose_explorer_agent),
        ("oracle-upper-bound", "Oracle Upper Bound (Optimal VoI + Policy)", run_oracle_agent),
    ]

    entries: List[Dict[str, Any]] = []
    env = BudgetOpsEnv()
    try:
        for idx, (model_id, label, fn) in enumerate(agents):
            runs = [fn(env, t) for t in tasks]
            n = len(runs)
            successes = [float(r["breakdown"]["task_success"]) for r in runs]
            rewards = [float(r["breakdown"]["total_reward"]) for r in runs]
            succ_ci = bootstrap_ci(successes, n_resamples=2000, seed=42 + idx)
            rew_ci = bootstrap_ci(rewards, n_resamples=2000, seed=142 + idx)

            entries.append(
                {
                    "model_id": model_id,
                    "label": label,
                    "product_slug": "budget-ops-env",
                    "split": split,
                    "episodes": n,
                    "task_success_rate": round(sum(successes) / n, 4),
                    "task_success_ci95": {"low": succ_ci["low"], "high": succ_ci["high"]},
                    "policy_compliance": round(sum(r["breakdown"]["policy_compliance"] for r in runs) / n, 4),
                    "efficiency_score": round(sum(r["breakdown"]["efficiency_score"] for r in runs) / n, 4),
                    "total_reward": round(sum(rewards) / n, 4),
                    "total_reward_ci95": {"low": rew_ci["low"], "high": rew_ci["high"]},
                    "avg_steps": round(sum(r["budget"]["steps_used"] for r in runs) / n, 2),
                    "avg_cost": round(sum(r["budget"]["cost_used"] for r in runs) / n, 2),
                }
            )
    finally:
        env.close()

    return {
        "schema_version": 2,
        "product_slug": "budget-ops-env",
        "split": split,
        "episodes": count,
        "entries": entries,
    }
