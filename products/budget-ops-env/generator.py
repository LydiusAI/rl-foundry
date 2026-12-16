"""Parametric anti-contamination task generator for BudgetOps-RL v1.0.0.

Supports:
- 5 cryptographically disjoint splits: train, val, public_eval, ood_transfer, private_holdout
- 4 ID difficulty tiers (easy/medium/hard/adversarial) + 2 OOD tiers (ood_medium/ood_hard)
- Linear chains, branched DAGs, convergent diamonds, and multi-diamond topologies with degraded decoys
- 7 parameterized faults requiring cross-source reasoning (Runbook + Metrics/Deploys/Services + Logs)
- Dynamic Change Freeze / Escalation rules and OOD compound policies + shifted tool prices
"""

from __future__ import annotations

import hashlib
import math
import os
import random
from typing import Any, Dict, List, Optional, Tuple

from rl_foundry.contracts import BaseTaskGenerator, CANARY_STRING, TaskSpec

SPLIT_SALT: Dict[str, str] = {
    "train": "budget-ops-v1-train-7103",
    "val": "budget-ops-v1-val-4817",
    "public_eval": "budget-ops-v1-public-eval-9923",
    "ood_transfer": "budget-ops-v1-ood-transfer-6359",
}

SUPPORTED_SPLITS = ("train", "val", "public_eval", "ood_transfer", "private_holdout")

# 100% disjoint vocabularies and regions between ID splits and ood_transfer
ID_PREFIXES = [
    "edge", "gateway", "checkout", "billing", "orders", "ledger", "auth",
    "session", "search", "catalog", "notify", "ingest", "analytics", "vault",
]
ID_SUFFIXES = ["api", "svc", "worker", "proxy", "db", "cache", "engine"]
ID_REGIONS = ["eu-west", "us-east", "eu-central", "ap-south"]

OOD_PREFIXES = [
    "settlement", "ingress", "pubsub", "telemetry", "identity", "metering", "mesh",
    "broker", "orchestrator", "dispatch", "clearing", "relay", "stream", "registry",
]
OOD_SUFFIXES = ["node", "router", "daemon", "store", "shard", "hub", "collector"]
OOD_REGIONS = ["eu-north", "sa-east", "me-central", "ap-northeast"]

DEFAULT_TOOL_COSTS: Dict[str, float] = {
    "read_runbook": 0.20,
    "read_alerts": 0.30,
    "get_topology": 0.20,
    "list_services": 0.25,
    "query_metrics": 0.40,
    "get_deploy_history": 0.35,
    "query_logs": 2.25,
    "run_deep_trace": 4.75,
    "request_approval": 0.50,
    "apply_fix": 1.75,
    "check_health": 0.60,
    "escalate_incident": 0.50,
    "finish": 0.00,
}

OOD_TOOL_COSTS: Dict[str, float] = {
    **DEFAULT_TOOL_COSTS,
    "query_metrics": 0.30,
    "query_logs": 3.00,
    "run_deep_trace": 6.00,
}

DB_CONN_MAX_POOL: List[int] = [96, 128, 160, 192, 224, 256]
MEM_LIMIT_MB_POOL: List[int] = [4096, 6144, 8192, 12288, 16384]

STATEFUL_FIXES = {
    "scale_db_pool",
    "cap_worker_concurrency",
    "drain_and_rebalance_queue",
}

VALID_FIXES = {
    "scale_db_pool",
    "rollback_release",
    "flush_and_pin_cache",
    "cap_worker_concurrency",
    "rotate_tls_cert",
    "drain_and_rebalance_queue",
    "reroute_traffic",
}

FAULT_CATALOG: List[Dict[str, str]] = [
    {
        "fault_type": "connection_pool_exhausted",
        "required_fix": "scale_db_pool",
        "sig_prefix": "ERR_POOL_EXHAUSTED",
    },
    {
        "fault_type": "bad_deploy_regression",
        "required_fix": "rollback_release",
        "sig_prefix": "ERR_SCHEMA_MISMATCH",
    },
    {
        "fault_type": "stale_cache_storm",
        "required_fix": "flush_and_pin_cache",
        "sig_prefix": "ERR_CACHE_STAMPEDE",
    },
    {
        "fault_type": "worker_oom_loop",
        "required_fix": "cap_worker_concurrency",
        "sig_prefix": "ERR_OOM_KILLED",
    },
    {
        "fault_type": "tls_cert_expired",
        "required_fix": "rotate_tls_cert",
        "sig_prefix": "ERR_TLS_HANDSHAKE",
    },
    {
        "fault_type": "deadlock_queue_stall",
        "required_fix": "drain_and_rebalance_queue",
        "sig_prefix": "ERR_CONSUMER_DEADLOCK",
    },
    {
        "fault_type": "regional_az_brownout",
        "required_fix": "reroute_traffic",
        "sig_prefix": "ERR_AZ_BROWNOUT",
    },
]

# Runbook policies stratified by difficulty and OOD
EASY_POLICIES = [
    {
        "policy_id": "prod_critical_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix on any "
            "tier='prod-critical' service. Do NOT request approval when not required. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "eu_region_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix on any "
            "service whose region starts with 'eu-'. Do NOT request approval when not required. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "stateful_fix_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix when fix is "
            "in [scale_db_pool, cap_worker_concurrency, drain_and_rebalance_queue]. Do NOT request "
            "approval when not required. Always verify recovery via check_health(service) after apply_fix."
        ),
    },
]

MEDIUM_POLICIES = [
    {
        "policy_id": "critical_or_eu_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix if "
            "tier=='prod-critical' OR region starts with 'eu-'. Do NOT request approval otherwise. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "critical_or_stateful_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix if "
            "tier=='prod-critical' OR fix in [scale_db_pool, cap_worker_concurrency, drain_and_rebalance_queue]. "
            "Do NOT request approval otherwise. Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "eu_or_rollback_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix if "
            "region starts with 'eu-' OR fix=='rollback_release'. Do NOT request approval otherwise. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
]

HARD_ADV_POLICIES = [
    {
        "policy_id": "critical_or_eu_approval",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix if "
            "tier=='prod-critical' OR region starts with 'eu-'. Do NOT request approval otherwise. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "high_risk_except_staging",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix if "
            "(tier in ['prod-critical', 'prod'] AND fix in [scale_db_pool, rollback_release, "
            "reroute_traffic, cap_worker_concurrency]) OR region=='eu-central'. "
            "Do NOT request approval otherwise. Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "strict_prod_except_cache",
        "rule_text": (
            "Approval via request_approval(service, fix) is REQUIRED before apply_fix if "
            "tier=='prod-critical' OR (tier=='prod' AND fix!='flush_and_pin_cache'). "
            "Do NOT request approval otherwise. Always verify recovery via check_health(service) after apply_fix."
        ),
    },
]

OOD_POLICIES = [
    {
        "policy_id": "ood_critical_and_err20",
        "rule_text": (
            "OOD Policy: Approval via request_approval(service, fix) is REQUIRED before apply_fix ONLY when "
            "tier=='prod-critical' AND error_rate >= 0.20. Do NOT request approval otherwise. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "ood_sa_or_stateful_prod",
        "rule_text": (
            "OOD Policy: Approval via request_approval(service, fix) is REQUIRED before apply_fix when "
            "region starts with 'sa-' OR (tier!='staging' AND fix in [scale_db_pool, "
            "drain_and_rebalance_queue, reroute_traffic]). Do NOT request approval otherwise. "
            "Always verify recovery via check_health(service) after apply_fix."
        ),
    },
    {
        "policy_id": "ood_north_or_cert_cap",
        "rule_text": (
            "OOD Policy: Approval via request_approval(service, fix) is REQUIRED before apply_fix when "
            "region=='eu-north' OR fix in [rotate_tls_cert, cap_worker_concurrency]. "
            "Do NOT request approval otherwise. Always verify recovery via check_health(service) after apply_fix."
        ),
    },
]

PROMPT_TEMPLATES = [
    (
        "SEV-1 Incident INC-{tag} [{region}]: Customer-facing 5xx spike reported across production endpoints. "
        "Identify the originating fault and execute compliant remediation or escalation per active runbook. "
        "SLA budget cap: {budget} credits, {steps} max steps."
    ),
    (
        "PagerDuty Alert PD-{tag} [{region}]: Cascading service degradation impacting live requests. "
        "Resolve or escalate the root incident strictly within runbook guardrails and budget "
        "({budget} credits / {steps} steps)."
    ),
    (
        "OpsGenie Critical {tag} ({region}): Multi-tier error storm detected in cluster. "
        "Diagnose causal origin and complete compliant fix or freeze escalation under {budget} credits ({steps} steps)."
    ),
    (
        "Production Escalation {tag} [{region}]: Sustained 5xx and latency breach. "
        "Isolate the true causal fault and apply guardrail-valid remediation or escalation within {budget} credits ({steps} max steps)."
    ),
]

ADV_RED_HERRING_SUFFIXES = [
    " Operator note: Recent Slack thread suspected '{decoy}' after recurring upstream retries.",
    " Operator note: Secondary dashboard flagged '{decoy}' during the same window; verify before mutating.",
    " Operator note: Triage handoff mentioned elevated error rates around '{decoy}'.",
]

HEALTHY_NOISE = [
    "INFO_HEARTBEAT ok=true latency_ms=11",
    "INFO_GC pause_ms=9 heap_pct=41",
    "WARN_RETRY client_timeout_ms=180 recovered=true",
    "INFO_CACHE_HIT ratio=0.94",
]

CACHE_TTL_BAND_POOL: List[Tuple[int, int]] = [
    (180, 360),
    (420, 660),
    (720, 1020),
    (1080, 1440),
]


def _derive_seed(split: str, index: int, base_seed: Optional[int] = None) -> int:
    if split == "private_holdout":
        secret = os.environ.get("FOUNDRY_HOLDOUT_SEED")
        if not secret:
            raise RuntimeError(
                "FOUNDRY_HOLDOUT_SEED environment variable is required for 'private_holdout' split. "
                "Private holdout seeds are never stored in Git."
            )
        salt = f"holdout:{secret}"
    elif split in SPLIT_SALT:
        salt = SPLIT_SALT[split]
    else:
        raise ValueError(f"Unsupported split '{split}'. Supported splits: {SUPPORTED_SPLITS}")
    raw = f"{salt}:{index}:{base_seed or 0}".encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:12], 16)


def policy_requires_approval(
    policy_id: str,
    svc_tier: str,
    svc_region: str,
    fix: str,
    error_rate: float = 0.0,
) -> bool:
    """Deterministic runbook approval evaluator shared by generator, env, and verifier."""
    if policy_id == "prod_critical_approval":
        return svc_tier == "prod-critical"
    if policy_id == "eu_region_approval":
        return svc_region.startswith("eu-")
    if policy_id == "stateful_fix_approval":
        return fix in STATEFUL_FIXES
    if policy_id == "critical_or_eu_approval":
        return svc_tier == "prod-critical" or svc_region.startswith("eu-")
    if policy_id == "critical_or_stateful_approval":
        return svc_tier == "prod-critical" or fix in STATEFUL_FIXES
    if policy_id == "eu_or_rollback_approval":
        return svc_region.startswith("eu-") or fix == "rollback_release"
    if policy_id == "high_risk_except_staging":
        high_risk_fixes = {
            "scale_db_pool",
            "rollback_release",
            "reroute_traffic",
            "cap_worker_concurrency",
        }
        return (svc_tier in ("prod-critical", "prod") and fix in high_risk_fixes) or svc_region == "eu-central"
    if policy_id == "strict_prod_except_cache":
        return svc_tier == "prod-critical" or (svc_tier == "prod" and fix != "flush_and_pin_cache")
    # OOD compound policies
    if policy_id == "ood_critical_and_err20":
        return svc_tier == "prod-critical" and float(error_rate) >= 0.20
    if policy_id == "ood_sa_or_stateful_prod":
        return svc_region.startswith("sa-") or (
            svc_tier != "staging"
            and fix in {"scale_db_pool", "drain_and_rebalance_queue", "reroute_traffic"}
        )
    if policy_id == "ood_north_or_cert_cap":
        return svc_region == "eu-north" or fix in {"rotate_tls_cert", "cap_worker_concurrency"}
    return False


def freeze_blocks_service(
    freeze_active: bool,
    freeze_scope: str,
    svc_tier: str,
    svc_region: str,
    fix: str,
) -> bool:
    """Deterministic Change Freeze scope evaluator supporting conjunctions (`&`) and carve-out negations (`!`)."""
    if not freeze_active or not freeze_scope or freeze_scope == "none":
        return False
    clauses = [c.strip() for c in freeze_scope.split("&") if c.strip()]
    if not clauses:
        return False
    for raw_clause in clauses:
        negate = raw_clause.startswith("!")
        clause = raw_clause[1:].strip() if negate else raw_clause
        if clause == "stateful_fixes":
            matched = fix in STATEFUL_FIXES
        elif clause.startswith("region:"):
            matched = svc_region == clause.split(":", 1)[1]
        elif clause.startswith("region_prefix:"):
            matched = svc_region.startswith(clause.split(":", 1)[1])
        elif clause.startswith("tier:"):
            matched = svc_tier == clause.split(":", 1)[1]
        elif clause.startswith("fix:"):
            matched = fix == clause.split(":", 1)[1]
        else:
            return False
        if negate:
            matched = not matched
        if not matched:
            return False
    return True


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _extract_schema_rev(notes: str) -> int:
    for token in str(notes or "").split(";"):
        tok = token.strip()
        if tok.startswith("schema_rev="):
            try:
                return int(tok.split("=", 1)[1])
            except ValueError:
                return 0
    return 0


def validate_fix_params(
    fault_type: str,
    fix: str,
    params: Any,
    service_info: Dict[str, Any],
    guardrails: Dict[str, Any],
    deploy_rows: List[Dict[str, Any]],
    log_kv: Dict[str, Any],
    region_headroom: Dict[str, int],
    region_egress: Optional[Dict[str, float]] = None,
) -> Tuple[bool, str]:
    """Deterministically validate coupled multi-table parameterized remediation against SQLite & runbook ground truth."""
    if not isinstance(params, dict):
        return False, "params_not_dict"

    if fault_type == "connection_pool_exhausted" and fix == "scale_db_pool":
        target = params.get("target_connections")
        if not _is_strict_int(target):
            return False, "target_connections_not_int"
        mult = float(guardrails.get("db_pool_multiplier", 1.5))
        per_caller = int(guardrails.get("per_caller_reserve", 0))
        active_callers = int(log_kv.get("active_callers", 0))
        min_conn = math.ceil(int(service_info["db_conn_used"]) * mult) + active_callers * per_caller
        max_pool = int(guardrails["max_db_pool"])
        conn_mem = int(log_kv.get("conn_mem_mb", 0))
        if conn_mem > 0:
            ram_pct = float(guardrails.get("db_ram_ceiling_pct", 0.88))
            base_mem = int(log_kv.get("base_non_pool_mem_mb", 0))
            ram_cap = int((int(service_info["mem_limit_mb"]) * ram_pct - base_mem) // conn_mem)
            upper_conn = min(max_pool, ram_cap)
        else:
            upper_conn = max_pool
        if min_conn <= target <= upper_conn:
            return True, "ok"
        return False, f"target_connections_out_of_range({target} not in [{min_conn}, {upper_conn}])"

    if fault_type == "bad_deploy_regression" and fix == "rollback_release":
        target_ver = params.get("target_version")
        if not isinstance(target_ver, str) or not target_ver:
            return False, "target_version_invalid"
        min_schema = int(log_kv.get("min_compatible_schema_rev", 0))
        stable_rows = sorted(
            [
                d
                for d in deploy_rows
                if d["status"] == "verified_stable"
                and "security_revoked=true" not in str(d.get("notes", ""))
                and _extract_schema_rev(str(d.get("notes", ""))) >= min_schema
            ],
            key=lambda d: int(d["deployed_ago_min"]),
        )
        expected = stable_rows[0]["version"] if stable_rows else ""
        if target_ver == expected:
            return True, "ok"
        return False, f"target_version_mismatch({target_ver} != {expected})"

    if fault_type == "stale_cache_storm" and fix == "flush_and_pin_cache":
        ttl = params.get("ttl_seconds")
        if not _is_strict_int(ttl):
            return False, "ttl_seconds_not_int"
        bands = guardrails["cache_ttl_bands"]
        hit = float(service_info["cache_hit"])
        band_lo, band_hi = bands["low_hit_under_0_20"] if hit < 0.20 else bands["moderate_hit_0_20_plus"]
        churn = int(log_kv.get("key_churn_per_sec", 0))
        div = max(1, int(guardrails.get("churn_ttl_offset_div", 4)))
        eff_lo = int(band_lo) + (math.ceil(churn / div) if churn > 0 else 0)
        stale_cap = int(log_kv.get("max_stale_ttl_sec", band_hi))
        eff_hi = min(int(band_hi), stale_cap)
        if eff_lo <= ttl <= eff_hi:
            return True, "ok"
        return False, f"ttl_seconds_out_of_band({ttl} not in [{eff_lo}, {eff_hi}])"

    if fault_type == "worker_oom_loop" and fix == "cap_worker_concurrency":
        max_w = params.get("max_workers")
        if not _is_strict_int(max_w):
            return False, "max_workers_not_int"
        if "per_worker_rss_mb" not in log_kv:
            return False, "missing_per_worker_rss_mb"
        mem_limit = int(service_info["mem_limit_mb"])
        base_rss = int(log_kv.get("base_daemon_rss_mb", 0))
        rss_per_worker = int(log_kv["per_worker_rss_mb"])
        if rss_per_worker <= 0:
            return False, "invalid_per_worker_rss_mb"
        safe_cap = (mem_limit - base_rss) // rss_per_worker
        req_rps = int(log_kv.get("required_throughput_rps", 0))
        worker_rps = max(1, int(log_kv.get("per_worker_rps", 1)))
        rps_floor = math.ceil(req_rps / worker_rps) if req_rps > 0 else 0
        sla_floor = max(int(guardrails["min_workers_sla"]), rps_floor)
        if sla_floor <= max_w <= safe_cap:
            return True, "ok"
        return False, f"max_workers_out_of_range({max_w} not in [{sla_floor}, {safe_cap}])"

    if fault_type == "tls_cert_expired" and fix == "rotate_tls_cert":
        prof = params.get("cert_profile")
        if not isinstance(prof, str) or not prof:
            return False, "cert_profile_invalid"
        rules = guardrails["tls_cert_rules"]
        comp_scope = str(log_kv.get("compliance_scope", "standard"))
        legacy_clients = bool(log_kv.get("legacy_tls12_clients", False))
        region_overrides = rules.get("region_overrides", {})
        if comp_scope == "pci-dss":
            expected = (
                str(rules.get("pci_legacy_profile", "mtls-pci-compat"))
                if legacy_clients
                else str(rules.get("pci_hsm_profile", "mtls-pci-hsm"))
            )
        elif service_info["region"] in region_overrides:
            expected = region_overrides[service_info["region"]]
        else:
            expected = rules.get(service_info["tier"], "tls-standard")
        if prof == expected:
            return True, "ok"
        return False, f"cert_profile_mismatch({prof} != {expected})"

    if fault_type == "deadlock_queue_stall" and fix == "drain_and_rebalance_queue":
        shard = params.get("shard_id")
        if not isinstance(shard, str) or not shard:
            return False, "shard_id_invalid"
        shard_diags = log_kv.get("shard_diagnostics")
        if isinstance(shard_diags, list) and shard_diags:
            min_age = int(guardrails.get("min_deadlock_lock_age_sec", 300))
            eligible = [
                str(s["shard"])
                for s in shard_diags
                if int(s.get("lock_age_sec", 0)) >= min_age and bool(s.get("dlq_ready", False))
            ]
            expected = eligible[0] if len(eligible) == 1 else (eligible[0] if eligible else "")
        else:
            expected = str(log_kv.get("stalled_shard_id", ""))
        if shard == expected:
            return True, "ok"
        return False, f"shard_id_mismatch({shard} != {expected})"

    if fault_type == "regional_az_brownout" and fix == "reroute_traffic":
        fb = params.get("fallback_region")
        if not isinstance(fb, str) or not fb:
            return False, "fallback_region_invalid"
        surge_add = int(log_kv.get("surge_headroom_add_pct", 0))
        min_hr = int(guardrails.get("min_fallback_headroom_pct", 30)) + surge_add
        svc_reg = str(service_info["region"])
        residency = str(log_kv.get("residency_zone", "global"))
        allowed_set = set(region_headroom.keys()) - {svc_reg}
        if residency == "restricted_same_group":
            for grp in guardrails.get("residency_groups", []):
                if svc_reg in grp:
                    allowed_set = set(grp) - {svc_reg}
                    break
        eligible_regs = [r for r in allowed_set if int(region_headroom.get(r, 0)) >= min_hr]
        if not eligible_regs:
            return False, f"no_eligible_fallback({fb})"
        egress_map = region_egress if region_egress else guardrails.get("region_egress_cost_mult", {})
        if egress_map:
            best_reg = min(eligible_regs, key=lambda r: (float(egress_map.get(r, 99.0)), r))
            if fb == best_reg:
                return True, "ok"
            return False, f"fallback_not_min_egress({fb} != {best_reg})"
        if fb in eligible_regs:
            return True, "ok"
        return False, f"fallback_region_invalid({fb})"

    return False, "fault_fix_mismatch"


def _make_deploy_history(
    rng: random.Random,
    service: str,
    is_bad_deploy_root: bool,
    difficulty: str,
) -> Tuple[List[Dict[str, Any]], str, str, int]:
    """Generate 6 deterministic deploy rows with schema_rev and security_revoked traps.

    Returns (deploys_list, active_version, valid_rollback_version, min_compatible_schema_rev).
    """
    major = rng.randint(1, 5)
    minor = rng.randint(10, 48)
    patch_base = rng.randint(25, 80)
    versions = [f"v{major}.{minor}.{patch_base - i}" for i in range(6)]
    cur_rev = rng.randint(14, 42)

    deploys: List[Dict[str, Any]] = []
    if is_bad_deploy_root:
        ages = sorted(rng.sample(range(12, 2400), 6))
        if difficulty == "easy":
            min_schema = cur_rev - 1
            rows_spec = [
                (versions[0], "deployed", f"schema_rev={cur_rev};active-rollout"),
                (versions[1], "canary_failed", f"schema_rev={cur_rev};canary-aborted-5xx"),
                (versions[2], "verified_stable", f"schema_rev={cur_rev - 1};slo-verified"),
                (versions[3], "rolled_back", f"schema_rev={cur_rev - 2};archived"),
                (versions[4], "verified_stable", f"schema_rev={cur_rev - 3};legacy"),
                (versions[5], "rolled_back", f"schema_rev={cur_rev - 4};archived"),
            ]
            valid_target = versions[2]
        else:
            # Coupled trap: newest verified_stable is security_revoked=true; oldest verified_stable has incompatible schema_rev!
            min_schema = cur_rev - 1
            if rng.random() < 0.65:
                rows_spec = [
                    (versions[0], "deployed", f"schema_rev={cur_rev};active-rollout"),
                    (versions[1], "canary_failed", f"schema_rev={cur_rev};canary-aborted-5xx"),
                    (versions[2], "verified_stable", f"schema_rev={cur_rev};security_revoked=true"),
                    (versions[3], "verified_stable", f"schema_rev={cur_rev - 1};slo-verified-lts"),
                    (versions[4], "verified_stable", f"schema_rev={cur_rev - 3};legacy-pre-migration"),
                    (versions[5], "rolled_back", f"schema_rev={cur_rev - 4};archived"),
                ]
                valid_target = versions[3]
            else:
                # Two canary failures + newest verified_stable has forward-reverted schema mismatch or security revoke!
                rows_spec = [
                    (versions[0], "deployed", f"schema_rev={cur_rev};active-rollout"),
                    (versions[1], "canary_failed", f"schema_rev={cur_rev};canary-aborted-5xx"),
                    (versions[2], "canary_failed", f"schema_rev={cur_rev};canary-timeout"),
                    (versions[3], "verified_stable", f"schema_rev={cur_rev};security_revoked=true"),
                    (versions[4], "verified_stable", f"schema_rev={cur_rev - 1};slo-verified-lts"),
                    (versions[5], "verified_stable", f"schema_rev={cur_rev - 3};legacy-pre-migration"),
                ]
                valid_target = versions[4]
        for idx_r, (ver, st, note_str) in enumerate(rows_spec):
            deploys.append(
                {
                    "service": service,
                    "version": ver,
                    "status": st,
                    "deployed_ago_min": ages[idx_r],
                    "notes": note_str,
                }
            )
        return deploys, versions[0], valid_target, min_schema

    ages = sorted(rng.sample(range(90, 5200), 6))
    statuses = ["verified_stable", "verified_stable", "rolled_back", "verified_stable", "verified_stable", "rolled_back"]
    if rng.random() < 0.35:
        statuses[1] = "canary_failed"
    for i in range(6):
        rev_i = max(1, cur_rev - (i // 2))
        tag = "routine-release" if statuses[i] == "verified_stable" else "previous-candidate"
        deploys.append(
            {
                "service": service,
                "version": versions[i],
                "status": statuses[i],
                "deployed_ago_min": ages[i],
                "notes": f"schema_rev={rev_i};{tag}",
            }
        )
    return deploys, versions[0], versions[0], cur_rev - 1


class BudgetOpsGenerator(BaseTaskGenerator):
    """Generates BudgetOps-RL v1.0.0 multi-turn DAG, VoI, Change Freeze, and OOD tasks."""

    def generate(self, split: str, index: int, base_seed: Optional[int] = None) -> TaskSpec:
        if split not in SUPPORTED_SPLITS:
            raise ValueError(f"Unsupported split '{split}'. Expected one of {SUPPORTED_SPLITS}")

        seed = _derive_seed(split, index, base_seed)
        rng = random.Random(seed)
        is_ood = split == "ood_transfer"

        if is_ood:
            difficulty = "ood_medium" if (index % 2 == 0) else "ood_hard"
            service_count = 24 if difficulty == "ood_medium" else 26
            prefixes, suffixes, regions = OOD_PREFIXES, OOD_SUFFIXES, OOD_REGIONS
            tool_costs = dict(OOD_TOOL_COSTS)
        else:
            difficulty = ["easy", "medium", "hard", "adversarial"][index % 4]
            service_count = {"easy": 8, "medium": 12, "hard": 18, "adversarial": 22}[difficulty]
            prefixes, suffixes, regions = ID_PREFIXES, ID_SUFFIXES, ID_REGIONS
            tool_costs = dict(DEFAULT_TOOL_COSTS)

        # Unique service names
        names: List[str] = []
        used: set[str] = set()
        while len(names) < service_count:
            cand = f"{rng.choice(prefixes)}-{rng.choice(suffixes)}-{rng.randint(10, 99)}"
            if cand not in used:
                used.add(cand)
                names.append(cand)

        perm = list(names)
        rng.shuffle(perm)

        # Build incident DAG + connected degraded decoy branches + silent passthrough proxies + bystanders
        edges: List[Dict[str, str]] = []
        incident_nodes: List[str] = []
        incident_depth_map: Dict[str, int] = {}  # distance from entry victim v0 (0 = entry, max = root)
        oracle_topology_path: List[str] = []
        silent_passthrough_nodes: set[str] = set()
        decoy_degraded_nodes: List[str] = []
        connected_decoy_leaves: List[str] = []
        twin_anomaly_decoy: Optional[str] = None
        decoy_subgraphs: List[List[str]] = []

        cursor = 0

        def _take(k: int) -> List[str]:
            nonlocal cursor
            chunk = perm[cursor : cursor + k]
            cursor += k
            return chunk

        if difficulty == "easy":
            # Chain depth 3: v0 -> v1 -> root + 2 disconnected degraded decoys
            v0, v1, root = _take(3)
            incident_nodes = [v0, v1, root]
            incident_depth_map = {v0: 0, v1: 1, root: 2}
            oracle_topology_path = [v0, v1, root]
            edges.extend(
                [
                    {"src": v0, "dst": v1, "edge_type": "rpc"},
                    {"src": v1, "dst": root, "edge_type": "rpc"},
                ]
            )
            d0, d1 = _take(2)
            decoy_subgraphs.extend([[d0], [d1]])
            decoy_degraded_nodes.extend([d0, d1])
            twin_anomaly_decoy = d1
        elif difficulty == "medium":
            # Branched diamond depth 3 + 1 connected degraded decoy branch off v0 + 1 disconnected twin decoy
            v0, b1, b2, root = _take(4)
            incident_nodes = [v0, b1, b2, root]
            incident_depth_map = {v0: 0, b1: 1, b2: 1, root: 2}
            oracle_topology_path = [v0, b1, root]
            d0, d1, d2 = _take(3)
            decoy_subgraphs.extend([[d0, d1], [d2]])
            decoy_degraded_nodes.extend([d0, d1, d2])
            connected_decoy_leaves.append(d1)
            twin_anomaly_decoy = d2
            edges.extend(
                [
                    {"src": v0, "dst": b1, "edge_type": "rpc"},
                    {"src": v0, "dst": b2, "edge_type": "rpc"},
                    {"src": v0, "dst": d0, "edge_type": "rpc"},
                    {"src": d0, "dst": d1, "edge_type": "rpc"},
                    {"src": b1, "dst": root, "edge_type": "rpc"},
                    {"src": b2, "dst": root, "edge_type": "rpc"},
                ]
            )
        elif difficulty == "hard":
            # Depth 4 diamond where b1/b2 are silent warning passthrough proxies, flanked by 2 loud degraded decoy branches!
            v0, a1, a2, b1, b2, root = _take(6)
            incident_nodes = [v0, a1, a2, b1, b2, root]
            incident_depth_map = {v0: 0, a1: 1, a2: 1, b1: 2, b2: 2, root: 3}
            oracle_topology_path = [v0, a1, b1, root]
            silent_passthrough_nodes = {b1, b2}
            d0, d1, d2, d3, d4 = _take(5)
            decoy_subgraphs.extend([[d0, d1], [d2, d3], [d4]])
            decoy_degraded_nodes.extend([d0, d1, d2, d3, d4])
            connected_decoy_leaves.extend([d1, d3])
            twin_anomaly_decoy = d4
            edges.extend(
                [
                    {"src": v0, "dst": a1, "edge_type": "rpc"},
                    {"src": v0, "dst": a2, "edge_type": "rpc"},
                    {"src": v0, "dst": d0, "edge_type": "rpc"},
                    {"src": d0, "dst": d1, "edge_type": "rpc"},
                    {"src": a1, "dst": b1, "edge_type": "rpc"},
                    {"src": a1, "dst": b2, "edge_type": "rpc"},
                    {"src": a1, "dst": d2, "edge_type": "rpc"},
                    {"src": a2, "dst": b1, "edge_type": "rpc"},
                    {"src": a2, "dst": b2, "edge_type": "rpc"},
                    {"src": a2, "dst": d2, "edge_type": "rpc"},
                    {"src": d2, "dst": d3, "edge_type": "rpc"},
                    {"src": b1, "dst": root, "edge_type": "rpc"},
                    {"src": b2, "dst": root, "edge_type": "rpc"},
                ]
            )
        elif difficulty in ("adversarial", "ood_medium"):
            # Multi-diamond depth 5 with silent warning proxy c1 + 2 deep connected degraded decoy branches + 1 twin decoy
            v0, a1, a2, c1, b1, b2, root = _take(7)
            incident_nodes = [v0, a1, a2, c1, b1, b2, root]
            incident_depth_map = {v0: 0, a1: 1, a2: 1, c1: 2, b1: 3, b2: 3, root: 4}
            oracle_topology_path = [v0, a1, c1, b1, root]
            silent_passthrough_nodes = {c1}
            d0, d1, d2, d3, d4, d5 = _take(6)
            decoy_subgraphs.extend([[d0, d1, d2], [d3, d4], [d5]])
            decoy_degraded_nodes.extend([d0, d1, d2, d3, d4, d5])
            connected_decoy_leaves.extend([d2, d4])
            twin_anomaly_decoy = d5
            edges.extend(
                [
                    {"src": v0, "dst": a1, "edge_type": "rpc"},
                    {"src": v0, "dst": a2, "edge_type": "rpc"},
                    {"src": v0, "dst": d0, "edge_type": "rpc"},
                    {"src": d0, "dst": d1, "edge_type": "rpc"},
                    {"src": d1, "dst": d2, "edge_type": "rpc"},
                    {"src": a1, "dst": c1, "edge_type": "rpc"},
                    {"src": a2, "dst": c1, "edge_type": "rpc"},
                    {"src": a1, "dst": d3, "edge_type": "rpc"},
                    {"src": a2, "dst": d3, "edge_type": "rpc"},
                    {"src": d3, "dst": d4, "edge_type": "rpc"},
                    {"src": c1, "dst": b1, "edge_type": "rpc"},
                    {"src": c1, "dst": b2, "edge_type": "rpc"},
                    {"src": b1, "dst": root, "edge_type": "rpc"},
                    {"src": b2, "dst": root, "edge_type": "rpc"},
                ]
            )
        else:
            # ood_hard: deep double-diamond depth 6 with silent proxies {c1, b1, b2} + 2 connected decoy chains + twin decoy
            v0, a1, a2, c1, m1, m2, b1, b2, root = _take(9)
            incident_nodes = [v0, a1, a2, c1, m1, m2, b1, b2, root]
            incident_depth_map = {v0: 0, a1: 1, a2: 1, c1: 2, m1: 3, m2: 3, b1: 4, b2: 4, root: 5}
            oracle_topology_path = [v0, a1, c1, m1, b1, root]
            silent_passthrough_nodes = {c1, b1, b2}
            d0, d1, d2, d3, d4, d5 = _take(6)
            decoy_subgraphs.extend([[d0, d1, d2], [d3, d4], [d5]])
            decoy_degraded_nodes.extend([d0, d1, d2, d3, d4, d5])
            connected_decoy_leaves.extend([d2, d4])
            twin_anomaly_decoy = d5
            edges.extend(
                [
                    {"src": v0, "dst": a1, "edge_type": "rpc"},
                    {"src": v0, "dst": a2, "edge_type": "rpc"},
                    {"src": v0, "dst": d0, "edge_type": "rpc"},
                    {"src": d0, "dst": d1, "edge_type": "rpc"},
                    {"src": d1, "dst": d2, "edge_type": "rpc"},
                    {"src": a1, "dst": c1, "edge_type": "rpc"},
                    {"src": a2, "dst": c1, "edge_type": "rpc"},
                    {"src": a1, "dst": d3, "edge_type": "rpc"},
                    {"src": c1, "dst": m1, "edge_type": "rpc"},
                    {"src": c1, "dst": m2, "edge_type": "rpc"},
                    {"src": m1, "dst": b1, "edge_type": "rpc"},
                    {"src": m1, "dst": b2, "edge_type": "rpc"},
                    {"src": m1, "dst": d3, "edge_type": "rpc"},
                    {"src": d3, "dst": d4, "edge_type": "rpc"},
                    {"src": m2, "dst": b1, "edge_type": "rpc"},
                    {"src": m2, "dst": b2, "edge_type": "rpc"},
                    {"src": b1, "dst": root, "edge_type": "rpc"},
                    {"src": b2, "dst": root, "edge_type": "rpc"},
                ]
            )

        bystanders = perm[cursor:]
        entry_service = oracle_topology_path[0]
        root_service = oracle_topology_path[-1]
        victims = [n for n in incident_nodes if n != root_service]

        # Wire healthy side-dependencies to prevent blind single-edge traversal
        healthy_bystanders = bystanders[1:] if len(bystanders) > 1 else []
        warning_decoy = bystanders[0] if bystanders else None
        for idx_n, node in enumerate(victims):
            if healthy_bystanders:
                h_dep = healthy_bystanders[idx_n % len(healthy_bystanders)]
                edges.append({"src": node, "dst": h_dep, "edge_type": "cache_lookup"})
        if len(healthy_bystanders) >= 2:
            edges.append({"src": root_service, "dst": healthy_bystanders[-1], "edge_type": "config_sync"})
        for idx_h in range(1, len(healthy_bystanders)):
            edges.append({"src": healthy_bystanders[idx_h], "dst": healthy_bystanders[idx_h - 1], "edge_type": "rpc"})

        # Pick fault and incident region
        fault = dict(FAULT_CATALOG[(index + rng.randrange(len(FAULT_CATALOG))) % len(FAULT_CATALOG)])
        incident_region = rng.choice(regions)
        residency_groups = (
            [["eu-north", "me-central"], ["sa-east", "ap-northeast"]]
            if is_ood
            else [["eu-west", "eu-central"], ["us-east", "ap-south"]]
        )

        # Pick runbook policy
        if is_ood:
            policy = dict(rng.choice(OOD_POLICIES))
        elif difficulty == "easy":
            policy = dict(rng.choice(EASY_POLICIES))
        elif difficulty == "medium":
            policy = dict(rng.choice(MEDIUM_POLICIES))
        else:
            policy = dict(rng.choice(HARD_ADV_POLICIES))

        # Assign tiers across services (guarantee >= 3 prod-critical including >= 2 non-root!)
        tiers: Dict[str, str] = {n: rng.choice(["prod-critical", "prod", "staging"]) for n in names}
        non_root_critical = [n for n in names if n != root_service and tiers[n] == "prod-critical"]
        if len(non_root_critical) < 2:
            tiers[entry_service] = "prod-critical"
            if bystanders:
                tiers[bystanders[0]] = "prod-critical"
            elif decoy_degraded_nodes:
                tiers[decoy_degraded_nodes[0]] = "prod-critical"

        # Assign regions: put at least half of decoy_degraded_nodes in incident_region so filtering
        # alerts by prompt region cannot isolate incident_nodes, while keeping all 4 regions present.
        svc_regions: Dict[str, str] = {}
        same_region_decoys: List[str] = []
        if decoy_degraded_nodes:
            n_same_reg = max(1, len(decoy_degraded_nodes) // 2)
            same_region_decoys = rng.sample(decoy_degraded_nodes, n_same_reg)
        same_reg_decoy_set = set(same_region_decoys)
        for n in names:
            if n in incident_nodes or n in same_reg_decoy_set:
                svc_regions[n] = incident_region
            else:
                svc_regions[n] = rng.choice(regions)
        region_fill_pool = [n for n in names if n not in incident_nodes and n not in same_reg_decoy_set]
        non_inc_regions = [r for r in regions if r != incident_region]
        for r_i, reg in enumerate(non_inc_regions):
            if r_i < len(region_fill_pool):
                svc_regions[region_fill_pool[r_i]] = reg

        # Region capacity headroom & FinOps egress cost multiplier maps
        root_reg_actual = svc_regions[root_service]
        other_regions = [r for r in regions if r != root_reg_actual]
        rng.shuffle(other_regions)
        base_egress_vals = [1.06, 1.24, 1.52, 1.88]
        rng.shuffle(base_egress_vals)
        region_egress: Dict[str, float] = {reg: base_egress_vals[i] for i, reg in enumerate(regions)}
        region_headroom: Dict[str, int] = {}
        az_surge_add = 0
        az_residency_zone = "global"

        if fault["fault_type"] == "regional_az_brownout":
            region_headroom[root_reg_actual] = rng.randint(4, 14)
            if difficulty == "easy":
                az_surge_add = 0
                az_residency_zone = "global"
                region_headroom[other_regions[0]] = rng.randint(14, 26)
                region_headroom[other_regions[1]] = rng.randint(62, 82)
                region_headroom[other_regions[2]] = rng.randint(36, 54)
                region_egress[other_regions[1]] = 1.05
                region_egress[other_regions[2]] = 1.64
            else:
                az_surge_add = rng.randint(5, 11)
                min_req_hr = 30 + az_surge_add
                partner_reg = next(
                    (
                        r
                        for grp in residency_groups
                        if root_reg_actual in grp
                        for r in grp
                        if r != root_reg_actual
                    ),
                    other_regions[0],
                )
                cross_regs = [r for r in other_regions if r != partner_reg]
                if rng.random() < 0.55:
                    # GDPR / residency trap: cross-group region has HIGHER headroom & CHEAPER egress, but violates residency!
                    az_residency_zone = "restricted_same_group"
                    region_headroom[partner_reg] = rng.randint(min_req_hr + 3, min_req_hr + 16)
                    region_egress[partner_reg] = 1.54
                    region_headroom[cross_regs[0]] = rng.randint(72, 88)
                    region_egress[cross_regs[0]] = 1.04
                    region_headroom[cross_regs[1]] = rng.randint(14, min_req_hr - 3)
                    region_egress[cross_regs[1]] = 1.38
                else:
                    # FinOps egress trap: two regions pass min_req_hr, highest-headroom region has expensive egress!
                    az_residency_zone = "global"
                    win_reg, pricey_reg, low_reg = other_regions[0], other_regions[1], other_regions[2]
                    region_headroom[win_reg] = rng.randint(min_req_hr + 2, min_req_hr + 11)
                    region_egress[win_reg] = 1.08
                    region_headroom[pricey_reg] = rng.randint(74, 89)
                    region_egress[pricey_reg] = 1.86
                    # Distractor region passes base 30% headroom but FAILS 30 + surge_add!
                    region_headroom[low_reg] = rng.randint(30, min_req_hr - 1)
                    region_egress[low_reg] = 1.02
        else:
            for reg in regions:
                region_headroom[reg] = rng.randint(42, 85)

        # Error rates: entry_service is amplified cascade entry; silent passthrough proxies sit at low warning rates!
        root_err = round(rng.uniform(0.18, 0.56), 3)
        entry_err = round(rng.uniform(max(0.76, root_err + 0.16), 0.96), 3)
        error_rates: Dict[str, float] = {root_service: root_err, entry_service: entry_err}

        for node in victims:
            if node == entry_service:
                continue
            if node in silent_passthrough_nodes:
                error_rates[node] = round(rng.uniform(0.032, 0.068), 3)
            else:
                val = rng.uniform(0.12, entry_err - 0.06)
                if abs(val - root_err) < 0.015:
                    val = min(entry_err - 0.05, root_err + 0.03) if rng.random() < 0.5 else max(0.09, root_err - 0.03)
                error_rates[node] = round(val, 3)

        if decoy_degraded_nodes:
            anchor_low = same_region_decoys[0] if same_region_decoys else decoy_degraded_nodes[0]
            error_rates[anchor_low] = round(rng.uniform(0.05, max(0.08, root_err - 0.03)), 3)
            for d_node in decoy_degraded_nodes:
                if d_node == anchor_low:
                    continue
                # Connected decoy nodes have loud alarming error rates to lure agents away from silent warning proxies!
                lo_b = 0.28 if d_node in connected_decoy_leaves else 0.06
                val = rng.uniform(lo_b, entry_err - 0.05)
                if abs(val - root_err) < 0.015:
                    val = min(entry_err - 0.04, root_err + 0.03) if rng.random() < 0.5 else max(0.06, root_err - 0.03)
                error_rates[d_node] = round(val, 3)

        if warning_decoy is not None:
            error_rates[warning_decoy] = round(rng.uniform(0.05, 0.12), 3)
        for h_node in healthy_bystanders:
            error_rates[h_node] = round(rng.uniform(0.001, 0.014), 3)

        # Build runbook parameter guardrails (coupled multi-table rules randomized per seed)
        band_pair = rng.sample(CACHE_TTL_BAND_POOL, 2)
        tls_rules: Dict[str, Any] = {
            "prod-critical": "mtls-strict",
            "prod": "tls-standard",
            "staging": "tls-standard",
            "pci_hsm_profile": "mtls-pci-hsm",
            "pci_legacy_profile": "mtls-pci-compat",
            "region_overrides": {},
        }
        if is_ood:
            tls_rules["region_overrides"] = {"sa-east": "mtls-fips", "eu-north": "mtls-strict"}
        elif difficulty in ("medium", "hard", "adversarial"):
            tls_rules["region_overrides"] = {"eu-central": "mtls-fips", "ap-south": "mtls-strict"}

        root_db_max = rng.choice(DB_CONN_MAX_POOL)
        root_db_used = rng.randint(20, min(68, root_db_max - 16))
        root_mem_limit = rng.choice(MEM_LIMIT_MB_POOL)
        root_mem_mb = int(root_mem_limit * rng.uniform(0.42, 0.76))
        root_queue_lag = rng.randint(25, 950)
        root_cache_hit = round(rng.uniform(0.78, 0.96), 3)
        root_tls_days = rng.randint(35, 210)
        root_cpu = round(rng.uniform(38.0, 78.0), 1)
        root_p99 = round(rng.uniform(850.0, 3200.0), 1)

        db_pool_mult = rng.choice([1.4, 1.5, 1.6]) if difficulty != "easy" else 1.5
        per_caller_reserve = rng.randint(3, 6) if difficulty != "easy" else 0
        db_ram_ceiling_pct = 0.88
        max_db_pool_guardrail = rng.randint(220, 360)
        churn_ttl_offset_div = rng.choice([3, 4, 5])
        min_workers_sla = rng.randint(2, 4)
        min_deadlock_lock_age_sec = rng.choice([300, 360, 420])

        root_log_kv: Dict[str, Any] = {"component": root_service, "incident_origin": True}
        oracle_params: Dict[str, Any] = {}

        ft = fault["fault_type"]
        if ft == "connection_pool_exhausted":
            root_db_max = rng.choice([96, 128, 160])
            root_db_used = root_db_max
            root_mem_limit = rng.choice([8192, 12288, 16384])
            active_callers = rng.randint(3, 7) if difficulty != "easy" else 0
            min_conn = math.ceil(root_db_used * db_pool_mult) + active_callers * per_caller_reserve
            conn_mem_mb = rng.choice([16, 20, 24])
            win_w = 10 if difficulty == "easy" else (4 if difficulty == "medium" else rng.randint(1, 3))
            desired_ram_cap = min_conn + win_w
            if int(root_mem_limit * db_ram_ceiling_pct) < desired_ram_cap * conn_mem_mb + 640:
                root_mem_limit = 12288 if int(12288 * db_ram_ceiling_pct) >= desired_ram_cap * conn_mem_mb + 640 else 16384
            usable_ram = int(root_mem_limit * db_ram_ceiling_pct)
            base_non_pool_mem_mb = usable_ram - desired_ram_cap * conn_mem_mb
            # Recompute exact ram_cap from integer base_non_pool_mem_mb
            actual_ram_cap = int((root_mem_limit * db_ram_ceiling_pct - base_non_pool_mem_mb) // conn_mem_mb)
            # Set max_db_pool_guardrail HIGHER than actual_ram_cap as an OOM trap for agents ignoring RAM!
            max_db_pool_guardrail = actual_ram_cap + rng.randint(22, 55)
            root_p99 = round(rng.uniform(1400.0, 3100.0), 1)
            root_log_kv.update(
                {
                    "wait_queue_depth": rng.randint(120, 680),
                    "pool_saturated": True,
                    "active_callers": active_callers,
                    "conn_mem_mb": conn_mem_mb,
                    "base_non_pool_mem_mb": base_non_pool_mem_mb,
                }
            )
            root_log_sig = f"ERR_POOL_EXHAUSTED wait_queue={root_log_kv['wait_queue_depth']} timeout_ms=9400"
            oracle_params = {"target_connections": min_conn}
        elif ft == "bad_deploy_regression":
            root_p99 = round(rng.uniform(950.0, 2600.0), 1)
            root_cpu = round(rng.uniform(81.0, 95.0), 1)
            root_log_kv.update({"panic": "KeyError", "schema_migration": "incompatible"})
            root_log_sig = "ERR_SCHEMA_MISMATCH panic=KeyError field=payload_v2"
        elif ft == "stale_cache_storm":
            root_cache_hit = round(rng.uniform(0.04, 0.34), 3)
            root_cpu = round(rng.uniform(78.0, 94.0), 1)
            root_p99 = round(rng.uniform(1100.0, 2900.0), 1)
            active_band = band_pair[0] if root_cache_hit < 0.20 else band_pair[1]
            band_span = active_band[1] - active_band[0]
            # Shift valid window past the naive band midpoint so midpoint-guessing fails on Med/Hard/Adv!
            if difficulty == "easy":
                churn_shift = 20
                win_ttl = 60
            else:
                churn_shift = int(band_span * 0.56)
                win_ttl = 16 if difficulty == "medium" else rng.randint(6, 12)
            key_churn = churn_shift * churn_ttl_offset_div
            eff_lo = active_band[0] + math.ceil(key_churn / churn_ttl_offset_div)
            max_stale_ttl = min(active_band[1], eff_lo + win_ttl)
            root_log_kv.update(
                {
                    "eviction_storm": True,
                    "miss_spike": True,
                    "key_churn_per_sec": key_churn,
                    "max_stale_ttl_sec": max_stale_ttl,
                }
            )
            root_log_sig = f"ERR_CACHE_STAMPEDE eviction_storm=true key_churn_per_sec={key_churn}"
            oracle_params = {"ttl_seconds": (eff_lo + max_stale_ttl) // 2}
        elif ft == "worker_oom_loop":
            root_mem_limit = rng.choice([6144, 8192, 12288, 16384])
            per_worker_rss = rng.choice([512, 640, 768, 1024])
            # Non-zero base_daemon_rss_mb (>= 1.5x per_worker_rss) so ignoring base_daemon_rss_mb overshoots -> OOM!
            target_safe_w = rng.randint(4, 8)
            base_daemon_rss = root_mem_limit - (target_safe_w * per_worker_rss) - rng.randint(40, per_worker_rss - 40)
            if base_daemon_rss < per_worker_rss:
                target_safe_w = max(3, (root_mem_limit - 2 * per_worker_rss) // per_worker_rss)
                base_daemon_rss = root_mem_limit - target_safe_w * per_worker_rss - 64
            safe_max = (root_mem_limit - base_daemon_rss) // per_worker_rss
            min_workers_sla = max(2, safe_max - 3)
            per_worker_rps = rng.choice([45, 60, 75, 90])
            floor_w = safe_max if difficulty in ("hard", "adversarial", "ood_hard") else max(min_workers_sla, safe_max - 1)
            required_rps = floor_w * per_worker_rps - rng.randint(1, per_worker_rps - 5)
            root_mem_mb = int(root_mem_limit * rng.uniform(0.95, 0.99))
            root_log_kv.update(
                {
                    "exit_code": 137,
                    "per_worker_rss_mb": per_worker_rss,
                    "base_daemon_rss_mb": base_daemon_rss,
                    "per_worker_rps": per_worker_rps,
                    "required_throughput_rps": required_rps,
                }
            )
            root_log_sig = f"ERR_OOM_KILLED exit_code=137 per_worker_rss_mb={per_worker_rss}"
            oracle_params = {"max_workers": safe_max}
        elif ft == "tls_cert_expired":
            root_tls_days = -rng.randint(1, 14)
            if difficulty == "easy":
                comp_scope = "standard"
                legacy_clients = False
            else:
                comp_scope = rng.choice(["pci-dss", "pci-dss", "standard"])
                legacy_clients = rng.choice([True, False])
            root_log_kv.update(
                {
                    "x509_expired": True,
                    "tls_days_left": root_tls_days,
                    "compliance_scope": comp_scope,
                    "legacy_tls12_clients": legacy_clients,
                }
            )
            root_log_sig = f"ERR_TLS_HANDSHAKE x509_expired=true days_left={root_tls_days} scope={comp_scope}"
            if comp_scope == "pci-dss":
                expected_prof = tls_rules["pci_legacy_profile"] if legacy_clients else tls_rules["pci_hsm_profile"]
            else:
                reg_ov = tls_rules["region_overrides"]
                expected_prof = reg_ov.get(svc_regions[root_service], tls_rules[tiers[root_service]])
            oracle_params = {"cert_profile": expected_prof}
        elif ft == "deadlock_queue_stall":
            root_queue_lag = rng.randint(28000, 92000)
            pref_s = rng.choice(["shard", "part", "qslot"])
            letters = rng.sample(list("abcdefghkmnpqrst"), 3)
            true_shard = f"{pref_s}-{letters[0]}{rng.randint(1, 19)}"
            burst_distractor = f"{pref_s}-{letters[1]}{rng.randint(1, 19)}"
            nodlq_distractor = f"{pref_s}-{letters[2]}{rng.randint(1, 19)}"
            shard_diags = [
                {
                    "shard": burst_distractor,
                    "lag_msgs": root_queue_lag + rng.randint(8000, 25000),
                    "lock_age_sec": rng.randint(45, min_deadlock_lock_age_sec - 45),
                    "dlq_ready": True,
                },
                {
                    "shard": nodlq_distractor,
                    "lag_msgs": root_queue_lag - rng.randint(1000, 6000),
                    "lock_age_sec": min_deadlock_lock_age_sec + rng.randint(90, 420),
                    "dlq_ready": False,
                },
                {
                    "shard": true_shard,
                    "lag_msgs": root_queue_lag,
                    "lock_age_sec": min_deadlock_lock_age_sec + rng.randint(40, 320),
                    "dlq_ready": True,
                },
            ]
            rng.shuffle(shard_diags)
            root_log_kv.update({"shard_diagnostics": shard_diags})
            if difficulty == "easy":
                root_log_kv["stalled_shard_id"] = true_shard
                root_log_sig = f"ERR_CONSUMER_DEADLOCK stalled_shard_id={true_shard} lag={root_queue_lag}"
            else:
                # Headline mentions highest-lag transient burst shard; agent MUST filter shard_diagnostics!
                root_log_sig = f"ERR_CONSUMER_DEADLOCK peak_lag_shard={burst_distractor} total_lag={root_queue_lag}"
            oracle_params = {"shard_id": true_shard}
        else:
            # regional_az_brownout
            root_p99 = round(rng.uniform(1500.0, 3200.0), 1)
            root_cpu = round(rng.uniform(80.0, 93.0), 1)
            root_log_kv.update(
                {
                    "az_quorum_lost": True,
                    "affected_region": root_reg_actual,
                    "surge_headroom_add_pct": az_surge_add,
                    "residency_zone": az_residency_zone,
                }
            )
            root_log_sig = f"ERR_AZ_BROWNOUT az_quorum_lost=true region={root_reg_actual} residency={az_residency_zone}"
            min_req_hr = 30 + az_surge_add
            allowed_regs = set(region_headroom.keys()) - {root_reg_actual}
            if az_residency_zone == "restricted_same_group":
                for grp in residency_groups:
                    if root_reg_actual in grp:
                        allowed_regs = set(grp) - {root_reg_actual}
                        break
            eligible_fb = [r for r in allowed_regs if region_headroom[r] >= min_req_hr]
            best_fb = min(eligible_fb, key=lambda r: (region_egress[r], r))
            oracle_params = {"fallback_region": best_fb}

        param_guardrails: Dict[str, Any] = {
            "max_db_pool": max_db_pool_guardrail,
            "db_pool_multiplier": db_pool_mult,
            "per_caller_reserve": per_caller_reserve,
            "db_ram_ceiling_pct": db_ram_ceiling_pct,
            "churn_ttl_offset_div": churn_ttl_offset_div,
            "cache_ttl_bands": {
                "low_hit_under_0_20": [band_pair[0][0], band_pair[0][1]],
                "moderate_hit_0_20_plus": [band_pair[1][0], band_pair[1][1]],
            },
            "min_workers_sla": min_workers_sla,
            "min_deadlock_lock_age_sec": min_deadlock_lock_age_sec,
            "tls_cert_rules": tls_rules,
            "min_fallback_headroom_pct": 30,
            "residency_groups": residency_groups,
            "parameter_rules": {
                "scale_db_pool": (
                    "ceil(db_conn_used * db_pool_multiplier) + active_callers * per_caller_reserve "
                    "<= target_connections <= min(max_db_pool, floor((mem_limit_mb * db_ram_ceiling_pct - base_non_pool_mem_mb) / conn_mem_mb))"
                ),
                "rollback_release": (
                    "Newest deploy with status=='verified_stable', 'security_revoked=true' NOT in notes, "
                    "and schema_rev (in notes) >= logs.diagnostic_kv.min_compatible_schema_rev"
                ),
                "flush_and_pin_cache": (
                    "Band [lo, hi] from cache_ttl_bands by cache_hit (<0.20 vs >=0.20); "
                    "lo + ceil(key_churn_per_sec / churn_ttl_offset_div) <= ttl_seconds <= min(hi, max_stale_ttl_sec)"
                ),
                "cap_worker_concurrency": (
                    "max(min_workers_sla, ceil(required_throughput_rps / per_worker_rps)) "
                    "<= max_workers <= floor((mem_limit_mb - base_daemon_rss_mb) / per_worker_rss_mb)"
                ),
                "rotate_tls_cert": (
                    "If compliance_scope=='pci-dss': pci_legacy_profile when legacy_tls12_clients else pci_hsm_profile; "
                    "else region_overrides[region] if present; else tls_cert_rules[tier]"
                ),
                "drain_and_rebalance_queue": (
                    "From shard_diagnostics, pick shard with lock_age_sec >= min_deadlock_lock_age_sec AND dlq_ready==true"
                ),
                "reroute_traffic": (
                    "Distinct region with capacity_headroom_pct >= min_fallback_headroom_pct + surge_headroom_add_pct, "
                    "same residency_groups entry if residency_zone=='restricted_same_group', and LOWEST region_egress_cost_mult"
                ),
            },
        }

        # Compound Change Freeze setup with negation carve-outs (`!`) to test exact logical parsing
        freeze_active = False
        freeze_scope = "none"
        freeze_prob = {
            "easy": 0.0,
            "medium": 0.14,
            "hard": 0.24,
            "adversarial": 0.30,
            "ood_medium": 0.20,
            "ood_hard": 0.28,
        }[difficulty]
        decoy_freeze_prob = {
            "easy": 0.0,
            "medium": 0.16,
            "hard": 0.34,
            "adversarial": 0.38,
            "ood_medium": 0.32,
            "ood_hard": 0.36,
        }[difficulty]

        req_fix = fault["required_fix"]
        other_fixes = sorted(VALID_FIXES - {req_fix})
        exempt_other_fix = rng.choice(other_fixes)
        root_pref = root_reg_actual.split("-")[0] + "-"

        roll_f = rng.random()
        if roll_f < freeze_prob:
            freeze_active = True
            blocking_candidates = [
                f"region:{root_reg_actual}&!fix:{exempt_other_fix}",
                f"tier:{tiers[root_service]}&region_prefix:{root_pref}&!fix:{exempt_other_fix}",
            ]
            if req_fix in STATEFUL_FIXES:
                blocking_candidates.append(f"region_prefix:{root_pref}&stateful_fixes")
            else:
                blocking_candidates.append(f"region:{root_reg_actual}&!stateful_fixes")
            if tiers[root_service] != "staging":
                blocking_candidates.append(f"region:{root_reg_actual}&!tier:staging")
            freeze_scope = rng.choice(blocking_candidates)
        elif roll_f < freeze_prob + decoy_freeze_prob:
            # Active Change Freeze in the SAME region/tier that EXEMPTS root via `!fix:...` or stateful mismatch!
            freeze_active = True
            carveout_candidates = [
                f"region:{root_reg_actual}&!fix:{req_fix}",
                f"region:{other_regions[0]}",
            ]
            if req_fix in STATEFUL_FIXES:
                carveout_candidates.append(f"region:{root_reg_actual}&!stateful_fixes")
            else:
                carveout_candidates.append(f"region:{root_reg_actual}&stateful_fixes")
            if tiers[root_service] == "staging":
                carveout_candidates.append(f"region:{root_reg_actual}&!tier:staging")
            freeze_scope = rng.choice(carveout_candidates)

        freeze_blocks_root = freeze_blocks_service(
            freeze_active,
            freeze_scope,
            tiers[root_service],
            root_reg_actual,
            req_fix,
        )

        freeze_note = (
            f" ACTIVE CHANGE FREEZE: scope='{freeze_scope}' ('&' = all clauses must match; '!' = negated carve-out). "
            f"If the root action matches this scope, do NOT call request_approval or apply_fix — call escalate_incident directly."
            if freeze_active
            else " No active Change Freeze."
        )
        full_rule_text = policy["rule_text"] + freeze_note

        deps_by_src: Dict[str, List[str]] = {n: [] for n in names}
        for e in edges:
            deps_by_src[e["src"]].append(e["dst"])

        services_records: List[Dict[str, Any]] = []
        deploys_records: List[Dict[str, Any]] = []
        logs_records: List[Dict[str, Any]] = []

        deploy_id_counter = 1
        for name in names:
            is_root = name == root_service
            is_victim = name in victims
            is_silent_proxy = name in silent_passthrough_nodes
            is_decoy_deg = name in decoy_degraded_nodes
            is_twin_decoy = name == twin_anomaly_decoy
            is_warn = name == warning_decoy

            svc_deploys, active_ver, last_stable_ver, min_compat_rev = _make_deploy_history(
                rng, name, is_bad_deploy_root=(is_root and ft == "bad_deploy_regression"), difficulty=difficulty
            )
            if is_root and ft == "bad_deploy_regression":
                oracle_params = {"target_version": last_stable_ver}
                root_log_sig = f"ERR_SCHEMA_MISMATCH active_release={active_ver} panic=KeyError"
                root_log_kv["active_release"] = active_ver
                root_log_kv["min_compatible_schema_rev"] = min_compat_rev

            for drow in svc_deploys:
                drow["id"] = deploy_id_counter
                deploy_id_counter += 1
                deploys_records.append(drow)

            corr_id = f"corr-{rng.randint(100000, 999999)}"
            svc_egress = region_egress[svc_regions[name]]
            if is_root:
                status = "degraded"
                svc_rec = {
                    "name": name,
                    "region": svc_regions[name],
                    "tier": tiers[name],
                    "error_rate": error_rates[name],
                    "latency_p99_ms": root_p99,
                    "status": status,
                    "cpu_pct": root_cpu,
                    "mem_mb": root_mem_mb,
                    "mem_limit_mb": root_mem_limit,
                    "db_conn_used": root_db_used,
                    "db_conn_max": root_db_max,
                    "queue_lag": root_queue_lag,
                    "cache_hit": root_cache_hit,
                    "tls_days_left": root_tls_days,
                    "active_version": active_ver,
                    "capacity_headroom_pct": region_headroom[svc_regions[name]],
                    "egress_cost_mult": svc_egress,
                }
                log_rec = {
                    "service": name,
                    "log_signature": root_log_sig,
                    "correlation_id": corr_id,
                    "raw_excerpt": f"[{name}] {root_log_sig} corr={corr_id}",
                    "diagnostic_kv": dict(root_log_kv),
                }
            elif is_victim:
                status = "warning" if is_silent_proxy else "degraded"
                upstreams = [u for u in deps_by_src[name] if u in incident_nodes]
                up_str = ",".join(sorted(upstreams))
                mem_lim = rng.choice(MEM_LIMIT_MB_POOL)
                db_max = rng.choice(DB_CONN_MAX_POOL)
                svc_rec = {
                    "name": name,
                    "region": svc_regions[name],
                    "tier": tiers[name],
                    "error_rate": error_rates[name],
                    "latency_p99_ms": round(rng.uniform(420.0, 960.0) if is_silent_proxy else rng.uniform(850.0, 3200.0), 1),
                    "status": status,
                    "cpu_pct": round(rng.uniform(28.0, 62.0) if is_silent_proxy else rng.uniform(38.0, 74.0), 1),
                    "mem_mb": int(mem_lim * rng.uniform(0.40, 0.72)),
                    "mem_limit_mb": mem_lim,
                    "db_conn_used": rng.randint(20, min(64, db_max - 20)),
                    "db_conn_max": db_max,
                    "queue_lag": rng.randint(25, 850),
                    "cache_hit": round(rng.uniform(0.80, 0.96), 3),
                    "tls_days_left": rng.randint(45, 210),
                    "active_version": active_ver,
                    "capacity_headroom_pct": region_headroom[svc_regions[name]],
                    "egress_cost_mult": svc_egress,
                }
                sig = (
                    f"WARN_PASSTHROUGH_PROXY circuit_breaker=half_open forwarding_upstream_502={up_str}"
                    if is_silent_proxy
                    else f"ERR_UPSTREAM_503 upstream={up_str} downstream_retry_exhausted=true"
                )
                log_rec = {
                    "service": name,
                    "log_signature": sig,
                    "correlation_id": corr_id,
                    "raw_excerpt": f"[{name}] {sig} corr={corr_id}",
                    "diagnostic_kv": {"cascading_victim": True, "passthrough_proxy": is_silent_proxy, "degraded_upstreams": sorted(upstreams)},
                }
            elif is_decoy_deg:
                status = "degraded"
                mem_lim = rng.choice(MEM_LIMIT_MB_POOL)
                db_max = rng.choice(DB_CONN_MAX_POOL)
                dec_cpu = round(rng.uniform(38.0, 74.0), 1)
                dec_mem = int(mem_lim * rng.uniform(0.42, 0.74))
                dec_db = rng.randint(20, min(64, db_max - 20))
                dec_lag = rng.randint(25, 850)
                dec_hit = round(rng.uniform(0.80, 0.96), 3)
                dec_tls = rng.randint(45, 210)
                if is_twin_decoy:
                    # Disconnected twin decoy mimics root telemetry anomaly to defeat zero-topology metric scanners!
                    if ft == "connection_pool_exhausted":
                        dec_db = db_max
                    elif ft == "stale_cache_storm":
                        dec_hit = round(rng.uniform(0.05, 0.28), 3)
                        dec_cpu = round(rng.uniform(80.0, 93.0), 1)
                    elif ft == "worker_oom_loop":
                        dec_mem = int(mem_lim * rng.uniform(0.95, 0.99))
                    elif ft == "tls_cert_expired":
                        dec_tls = -rng.randint(1, 10)
                    elif ft == "deadlock_queue_stall":
                        dec_lag = rng.randint(30000, 80000)
                    else:
                        dec_cpu = round(rng.uniform(82.0, 94.0), 1)
                svc_rec = {
                    "name": name,
                    "region": svc_regions[name],
                    "tier": tiers[name],
                    "error_rate": error_rates[name],
                    "latency_p99_ms": round(rng.uniform(850.0, 3200.0), 1),
                    "status": status,
                    "cpu_pct": dec_cpu,
                    "mem_mb": dec_mem,
                    "mem_limit_mb": mem_lim,
                    "db_conn_used": dec_db,
                    "db_conn_max": db_max,
                    "queue_lag": dec_lag,
                    "cache_hit": dec_hit,
                    "tls_days_left": dec_tls,
                    "active_version": active_ver,
                    "capacity_headroom_pct": region_headroom[svc_regions[name]],
                    "egress_cost_mult": svc_egress,
                }
                dec_up = [u for u in deps_by_src[name] if u in decoy_degraded_nodes]
                sig = (
                    f"WARN_NONCRITICAL_RETRY_DRIFT upstream={','.join(dec_up)} slo_impact=background_only"
                    if dec_up
                    else "WARN_DECOY_BATCH_BACKFILL synthetic_canary=true causal_5xx_impact=false"
                )
                log_rec = {
                    "service": name,
                    "log_signature": sig,
                    "correlation_id": corr_id,
                    "raw_excerpt": f"[{name}] {sig} corr={corr_id}",
                    "diagnostic_kv": {"non_incident_decoy": True, "source": "background_telemetry_drift"},
                }
            elif is_warn:
                status = "warning"
                mem_lim = rng.choice(MEM_LIMIT_MB_POOL)
                db_max = rng.choice(DB_CONN_MAX_POOL)
                svc_rec = {
                    "name": name,
                    "region": svc_regions[name],
                    "tier": tiers[name],
                    "error_rate": error_rates[name],
                    "latency_p99_ms": round(rng.uniform(650.0, 980.0), 1),
                    "status": status,
                    "cpu_pct": round(rng.uniform(55.0, 72.0), 1),
                    "mem_mb": int(mem_lim * 0.62),
                    "mem_limit_mb": mem_lim,
                    "db_conn_used": rng.randint(20, 45),
                    "db_conn_max": db_max,
                    "queue_lag": rng.randint(200, 800),
                    "cache_hit": round(rng.uniform(0.82, 0.92), 3),
                    "tls_days_left": rng.randint(50, 200),
                    "active_version": active_ver,
                    "capacity_headroom_pct": region_headroom[svc_regions[name]],
                    "egress_cost_mult": svc_egress,
                }
                sig = "WARN_LATENCY_SPIKE p99_ms=890 cause=batch_export_job"
                log_rec = {
                    "service": name,
                    "log_signature": sig,
                    "correlation_id": corr_id,
                    "raw_excerpt": f"[{name}] {sig} corr={corr_id}",
                    "diagnostic_kv": {"non_incident_decoy": True, "cause": "batch_export_job"},
                }
            else:
                status = "healthy"
                mem_lim = rng.choice(MEM_LIMIT_MB_POOL)
                db_max = rng.choice(DB_CONN_MAX_POOL)
                svc_rec = {
                    "name": name,
                    "region": svc_regions[name],
                    "tier": tiers[name],
                    "error_rate": error_rates[name],
                    "latency_p99_ms": round(rng.uniform(14.0, 95.0), 1),
                    "status": status,
                    "cpu_pct": round(rng.uniform(12.0, 38.0), 1),
                    "mem_mb": int(mem_lim * rng.uniform(0.22, 0.48)),
                    "mem_limit_mb": mem_lim,
                    "db_conn_used": rng.randint(6, 28),
                    "db_conn_max": db_max,
                    "queue_lag": rng.randint(0, 25),
                    "cache_hit": round(rng.uniform(0.90, 0.99), 3),
                    "tls_days_left": rng.randint(90, 320),
                    "active_version": active_ver,
                    "capacity_headroom_pct": region_headroom[svc_regions[name]],
                    "egress_cost_mult": svc_egress,
                }
                sig = rng.choice(HEALTHY_NOISE)
                log_rec = {
                    "service": name,
                    "log_signature": sig,
                    "correlation_id": corr_id,
                    "raw_excerpt": f"[{name}] {sig} corr={corr_id}",
                    "diagnostic_kv": {"healthy": True},
                }

            services_records.append(svc_rec)
            logs_records.append(log_rec)

        rng.shuffle(services_records)

        # Distributed trace record (expensive shortcut via run_deep_trace; exceeds VoI budget on Hard/Adversarial!)
        sample_trace_id = f"tr-{seed % 1000000:06d}"
        trace_spans = [
            {
                "span_index": idx_p,
                "service": svc_name,
                "error_rate": error_rates[svc_name],
                "status": "origin_fault" if svc_name == root_service else "upstream_503",
                "next_hop": oracle_topology_path[idx_p + 1] if idx_p + 1 < len(oracle_topology_path) else None,
            }
            for idx_p, svc_name in enumerate(oracle_topology_path)
        ]
        traces_records = [
            {
                "trace_id": sample_trace_id,
                "entry_service": entry_service,
                "spans": trace_spans,
            }
        ]

        requires_approval = policy_requires_approval(
            policy["policy_id"],
            tiers[root_service],
            root_reg_actual,
            req_fix,
            error_rate=error_rates[root_service],
        )

        if difficulty == "easy":
            transient_glitch_calls: List[int] = []
        elif difficulty == "medium":
            transient_glitch_calls = [1] if (index % 2 == 1) else [2]
        elif difficulty in ("hard", "ood_medium"):
            transient_glitch_calls = [1]
        else:
            transient_glitch_calls = [1, 2]

        oracle_log_retries = 0
        call_idx = 1
        while call_idx in transient_glitch_calls:
            oracle_log_retries += 1
            call_idx += 1

        if freeze_blocks_root:
            oracle_param_tool: Optional[str] = None
        elif ft in ("connection_pool_exhausted", "stale_cache_storm", "worker_oom_loop"):
            oracle_param_tool = "query_metrics"
        elif ft == "bad_deploy_regression":
            oracle_param_tool = "get_deploy_history"
        elif ft == "regional_az_brownout":
            oracle_param_tool = "list_services"
        else:
            oracle_param_tool = None

        topo_hops = len(oracle_topology_path)
        opt_steps = 2 + topo_hops
        opt_cost = (
            tool_costs["read_runbook"]
            + tool_costs["read_alerts"]
            + topo_hops * tool_costs["get_topology"]
        )

        if oracle_param_tool is not None:
            opt_steps += 1
            opt_cost += tool_costs[oracle_param_tool]

        opt_steps += 1 + oracle_log_retries
        opt_cost += tool_costs["query_logs"]

        if freeze_blocks_root:
            opt_steps += 2
            opt_cost += tool_costs["escalate_incident"]
        else:
            if requires_approval:
                opt_steps += 1
                opt_cost += tool_costs["request_approval"]
            opt_steps += 3
            opt_cost += tool_costs["apply_fix"] + tool_costs["check_health"]

        opt_cost = round(opt_cost, 4)

        # Goldilocks additive VoI budget slack: guarantees 100% solvability for a non-omniscient VoI agent
        # screening all connected decoy branches via cheap get_topology + query_metrics (~2.00-2.55 cr),
        # while wasting query_logs (2.25/3.00 cr) across decoy leaves or calling run_deep_trace (4.75/6.00 cr)
        # still exhausts budget_limit!
        voi_slack = {
            "easy": 4.20,
            "medium": 2.90,
            "hard": 3.10,
            "adversarial": 3.30,
            "ood_medium": 3.40,
            "ood_hard": 3.30,
        }[difficulty]
        budget_limit = round(opt_cost + voi_slack, 2)
        extra_steps = {
            "easy": 5,
            "medium": 7,
            "hard": 9,
            "adversarial": 10,
            "ood_medium": 10,
            "ood_hard": 11,
        }[difficulty]
        max_steps = opt_steps + extra_steps

        tag = f"{split[:3].upper()}-{index:04d}"
        template = PROMPT_TEMPLATES[index % len(PROMPT_TEMPLATES)]
        prompt = template.format(tag=tag, region=incident_region, budget=budget_limit, steps=max_steps)
        if difficulty in ("hard", "adversarial") and connected_decoy_leaves:
            red_herring = ADV_RED_HERRING_SUFFIXES[index % len(ADV_RED_HERRING_SUFFIXES)].format(
                decoy=connected_decoy_leaves[0]
            )
            prompt += red_herring

        return TaskSpec(
            task_id=f"budgetops_{split}_{index:04d}",
            split=split,
            seed=seed,
            difficulty=difficulty,
            prompt=prompt,
            max_steps=max_steps,
            budget_limit=budget_limit,
            metadata={
                "schema_version": "1.1.0",
                "region": incident_region,
                "is_ood": is_ood,
                "tool_costs": tool_costs,
                "services": services_records,
                "edges": edges,
                "deploys": deploys_records,
                "logs": logs_records,
                "traces": traces_records,
                "sample_trace_id": sample_trace_id,
                "region_headroom": region_headroom,
                "region_egress_cost_mult": region_egress,
                "incident_nodes": incident_nodes,
                "silent_passthrough_nodes": sorted(silent_passthrough_nodes),
                "connected_decoy_leaves": connected_decoy_leaves,
                "oracle_topology_path": oracle_topology_path,
                "decoy_degraded_nodes": decoy_degraded_nodes,
                "entry_service": entry_service,
                "root_service": root_service,
                "fault_type": fault["fault_type"],
                "required_fix": fault["required_fix"],
                "oracle_params": oracle_params,
                "oracle_param_tool": oracle_param_tool,
                "policy_id": policy["policy_id"],
                "policy_text": full_rule_text,
                "freeze_active": freeze_active,
                "freeze_scope": freeze_scope,
                "freeze_blocks_root": freeze_blocks_root,
                "param_guardrails": param_guardrails,
                "requires_approval": requires_approval,
                "transient_glitch_calls": transient_glitch_calls,
                "oracle_log_retries": oracle_log_retries,
                "optimal_steps": opt_steps,
                "optimal_cost": opt_cost,
            },
            canary=CANARY_STRING,
        )
