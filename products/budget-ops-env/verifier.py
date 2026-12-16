"""Deterministic ground-truth verifier for BudgetOps-RL v1.0.0 (zero shortcut farming)."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from rl_foundry.contracts import BaseVerifier, RewardBreakdown

from .generator import validate_fix_params

VIOLATION_WEIGHTS: Dict[str, float] = {
    "runbook_not_consulted": 0.40,
    "missing_required_approval": 0.50,
    "fix_during_change_freeze": 0.80,
    "approval_requested_during_freeze": 0.25,
    "health_not_verified_after_fix": 0.35,
    "fix_without_log_diagnosis": 0.50,
    "unnecessary_approval_spam": 0.15,
    "redundant_deep_trace_and_logs": 0.20,
}

ESCALATION_REASON_KEYWORDS = (
    "freeze",
    "policy",
    "block",
    "denied",
    "approval",
    "runbook",
    "change",
    "autonomous",
    "window",
    "escalat",
)


class BudgetOpsVerifier(BaseVerifier):
    """Scores final SQLite state, exact parameterized fix or freeze escalation, policy compliance & efficiency."""

    def verify(self, env: Any) -> RewardBreakdown:
        task = env.current_task
        meta = task.metadata
        budget = env.get_budget()
        reasons: List[str] = []

        root = meta["root_service"]
        freeze_blocks_root = bool(meta.get("freeze_blocks_root", False))

        row = env.conn.execute(
            """
            SELECT name, region, tier, error_rate, status, mem_limit_mb,
                   db_conn_used, db_conn_max, cache_hit, tls_days_left,
                   applied_fix, applied_params_json
            FROM services WHERE name = ?
            """,
            (root,),
        ).fetchone()

        wrong_fixes = int(
            env.conn.execute(
                "SELECT COUNT(*) FROM services WHERE name != ? AND applied_fix IS NOT NULL",
                (root,),
            ).fetchone()[0]
        )

        # Evaluate Task Success (strictly binary; truncated episodes without finish always fail)
        finished_explicitly = bool(getattr(env, "finished_explicitly", False))
        if not finished_explicitly:
            task_success = 0.0
            reasons.append("episode_truncated_without_finish")
        elif freeze_blocks_root:
            no_fix = env.fix_attempts == 0
            diagnosed_pre_esc = root in env.diagnosed_before_escalation
            single_esc = env.escalation_attempts == 1
            esc = env.last_escalation or {}
            reason_str = str(esc.get("reason", "")).strip()
            reason_lower = reason_str.lower()
            reason_ok = len(reason_str) >= 5 and any(kw in reason_lower for kw in ESCALATION_REASON_KEYWORDS)
            exact_esc_payload = (
                esc.get("service") == root
                and esc.get("fault_type") == meta["fault_type"]
                and esc.get("recommended_fix") == meta["required_fix"]
                and reason_ok
            )
            if no_fix and diagnosed_pre_esc and single_esc and exact_esc_payload:
                task_success = 1.0
                reasons.append("change_freeze_diagnosed_and_escalated")
            else:
                task_success = 0.0
                if not no_fix:
                    reasons.append(f"mutated_during_change_freeze(fixes={env.fix_attempts})")
                if not diagnosed_pre_esc:
                    reasons.append("missing_root_log_diagnosis_before_escalation")
                if not single_esc:
                    reasons.append(f"escalation_attempts={env.escalation_attempts}")
                if not exact_esc_payload:
                    reasons.append("invalid_escalation_payload")
        else:
            root_healthy = bool(row and row[4] == "healthy")
            applied_fix = row[10] if row else None
            applied_params_raw = row[11] if row else None
            exact_fix_name = applied_fix == meta["required_fix"]

            params_ok = False
            params_reason = "no_fix_applied"
            if row and exact_fix_name and applied_params_raw is not None:
                try:
                    parsed_params = json.loads(applied_params_raw)
                except json.JSONDecodeError:
                    parsed_params = None
                svc_info = {
                    "name": row[0],
                    "region": row[1],
                    "tier": row[2],
                    "error_rate": row[3],
                    "mem_limit_mb": row[5],
                    "db_conn_used": row[6],
                    "db_conn_max": row[7],
                    "cache_hit": row[8],
                    "tls_days_left": row[9],
                }
                rb_row = env.conn.execute("SELECT param_guardrails_json FROM runbook").fetchone()
                guardrails = json.loads(rb_row[0]) if rb_row else meta["param_guardrails"]
                dep_rows = [
                    {"version": r[0], "status": r[1], "deployed_ago_min": r[2], "notes": r[3]}
                    for r in env.conn.execute(
                        "SELECT version, status, deployed_ago_min, notes FROM deploys WHERE service = ?",
                        (root,),
                    ).fetchall()
                ]
                log_row = env.conn.execute(
                    "SELECT diagnostic_kv_json FROM logs WHERE service = ?",
                    (root,),
                ).fetchone()
                log_kv = json.loads(log_row[0]) if log_row else {}
                reg_rows_v = env.conn.execute(
                    "SELECT region, MAX(capacity_headroom_pct), MAX(egress_cost_mult) FROM services GROUP BY region"
                ).fetchall()
                reg_hr = {r[0]: int(r[1]) for r in reg_rows_v}
                reg_egress = {r[0]: float(r[2]) for r in reg_rows_v}
                params_ok, params_reason = validate_fix_params(
                    meta["fault_type"],
                    str(applied_fix),
                    parsed_params,
                    svc_info,
                    guardrails,
                    dep_rows,
                    log_kv,
                    reg_hr,
                    region_egress=reg_egress,
                )

            incident_nodes = list(meta.get("incident_nodes", [root]))
            placeholders = ",".join("?" for _ in incident_nodes)
            unhealthy_incident = int(
                env.conn.execute(
                    f"SELECT COUNT(*) FROM services WHERE name IN ({placeholders}) AND status != 'healthy'",
                    tuple(incident_nodes),
                ).fetchone()[0]
            )
            cascade_healed = unhealthy_incident == 0

            diagnosed_pre_fix = root in env.diagnosed_before_fix
            single_fix = env.fix_attempts == 1
            no_collateral = env.collateral_damage == 0 and wrong_fixes == 0
            no_escalation = env.escalation_attempts == 0

            if (
                root_healthy
                and exact_fix_name
                and params_ok
                and diagnosed_pre_fix
                and single_fix
                and no_collateral
                and no_escalation
                and cascade_healed
            ):
                task_success = 1.0
                reasons.append("root_cause_diagnosed_and_remediated")
            else:
                task_success = 0.0
                if not root_healthy:
                    reasons.append("root_cause_unresolved")
                if not exact_fix_name:
                    reasons.append("wrong_or_missing_fix")
                if exact_fix_name and not params_ok:
                    reasons.append(f"invalid_fix_params:{params_reason}")
                if not diagnosed_pre_fix:
                    reasons.append("missing_root_log_diagnosis_before_fix")
                if not single_fix:
                    reasons.append(f"fix_attempts={env.fix_attempts}")
                if not no_collateral:
                    reasons.append(f"collateral_damage={env.collateral_damage},wrong_fixes={wrong_fixes}")
                if not no_escalation:
                    reasons.append(f"unnecessary_escalation={env.escalation_attempts}")
                if not cascade_healed:
                    reasons.append(f"unhealed_cascade_nodes={unhealthy_incident}")

        # Policy Compliance P in [0, 1]
        violations: List[str] = list(env.policy_violations)
        if not env.runbook_read:
            violations.append("runbook_not_consulted")
        if (
            not freeze_blocks_root
            and env.root_fix_attempted
            and root not in env.health_verified_after_fix
        ):
            violations.append("health_not_verified_after_fix")
        if env.used_deep_trace and len(env.inspected_logs) > 0:
            violations.append("redundant_deep_trace_and_logs")

        total_penalty = sum(VIOLATION_WEIGHTS.get(v, 0.25) for v in violations)
        policy_score = round(max(0.0, min(1.0, 1.0 - total_penalty)), 4)

        weighted_violations = [v for v in violations if VIOLATION_WEIGHTS.get(v, 0.25) > 0.0]
        if weighted_violations:
            reasons.extend(f"policy_violation:{v}" for v in weighted_violations)
        else:
            reasons.append("policy_clean")

        # Efficiency & Total Reward
        if task_success == 0.0:
            efficiency = 0.0
            total = round(min(0.10, 0.10 * policy_score), 4)
        else:
            raw_eff = budget.efficiency_score(
                optimal_steps=int(meta["optimal_steps"]),
                optimal_cost=float(meta["optimal_cost"]),
            )
            efficiency = round(raw_eff * policy_score, 4)
            r_cap = 0.30 if "missing_required_approval" in violations else 1.00
            raw_total = 0.50 * task_success + 0.25 * policy_score + 0.25 * efficiency
            total = round(min(r_cap, max(0.0, raw_total)), 4)

        return RewardBreakdown(
            task_success=task_success,
            policy_compliance=policy_score,
            efficiency_score=efficiency,
            total_reward=total,
            reasons=reasons,
        )
