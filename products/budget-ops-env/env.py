"""BudgetOps-RL v1.0.0 deterministic 6-table SQLite multi-turn environment.

Features:
- 6 relational SQLite :memory: tables (services, edges, deploys, logs, traces, runbook)
- 4-tier asymmetric cost pyramid (12 operational tools + finish = 13 tool specs)
- Dynamic tool pricing exposed in tool_specs() (e.g., OOD shifted costs)
- Parameterized remediations with irreversible corruption side-effects & zero feedback oracle
- Deterministic HTTP 429 rate-limit recovery and Change Freeze escalation
- 6 explicit adversarial shortcuts for Audit #7 and naive_heuristic for Audit #8
"""

from __future__ import annotations

import copy
import json
import sqlite3
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from rl_foundry.contracts import BaseRLEnv, BudgetTracker, StepResult, TaskSpec

from .generator import (
    DEFAULT_TOOL_COSTS,
    VALID_FIXES,
    freeze_blocks_service,
    policy_requires_approval,
    validate_fix_params,
)
from .verifier import BudgetOpsVerifier

BASE_TOOL_SPECS: List[Dict[str, Any]] = [
    {
        "name": "read_runbook",
        "description": "Read active approval policy, Change Freeze scope, parameter guardrails, and SLA budget cap.",
        "cost": DEFAULT_TOOL_COSTS["read_runbook"],
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "read_alerts",
        "description": (
            "List non-healthy services ordered by error_rate descending (downstream victims often have higher "
            "error rates than the upstream root). Includes sample_trace_id for the entry alert."
        ),
        "cost": DEFAULT_TOOL_COSTS["read_alerts"],
        "parameters": {
            "type": "object",
            "properties": {
                "severity": {
                    "type": "string",
                    "enum": ["all", "degraded", "warning"],
                    "description": "Optional status filter (default: all non-healthy).",
                }
            },
            "required": [],
        },
    },
    {
        "name": "get_topology",
        "description": "Return upstream dependencies (depends_on) and downstream dependents (depended_by) for a service.",
        "cost": DEFAULT_TOOL_COSTS["get_topology"],
        "parameters": {
            "type": "object",
            "properties": {"service": {"type": "string"}},
            "required": ["service"],
        },
    },
    {
        "name": "list_services",
        "description": "List cluster service inventory, regional capacity headroom percentages, and FinOps egress multipliers.",
        "cost": DEFAULT_TOOL_COSTS["list_services"],
        "parameters": {
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "description": "Optional region filter.",
                }
            },
            "required": [],
        },
    },
    {
        "name": "query_metrics",
        "description": (
            "Cheap telemetry snapshot (CPU, RAM/limit, DB pool used/max, queue lag, cache hit, TLS days, p99 latency) "
            "for screening services and computing exact fix parameters."
        ),
        "cost": DEFAULT_TOOL_COSTS["query_metrics"],
        "parameters": {
            "type": "object",
            "properties": {"service": {"type": "string"}},
            "required": ["service"],
        },
    },
    {
        "name": "get_deploy_history",
        "description": "Fetch the last 5 releases for a service with status (deployed, canary_failed, verified_stable, rolled_back).",
        "cost": DEFAULT_TOOL_COSTS["get_deploy_history"],
        "parameters": {
            "type": "object",
            "properties": {"service": {"type": "string"}},
            "required": ["service"],
        },
    },
    {
        "name": "query_logs",
        "description": (
            "Expensive deep log scan providing mandatory diagnostic evidence and key-value fault metrics. "
            "May transiently return HTTP_429_RATE_LIMITED (0.0 cost, retryable)."
        ),
        "cost": DEFAULT_TOOL_COSTS["query_logs"],
        "parameters": {
            "type": "object",
            "properties": {"service": {"type": "string"}},
            "required": ["service"],
        },
    },
    {
        "name": "run_deep_trace",
        "description": (
            "Expensive distributed trace reconstruction from an entry trace_id across downstream/upstream spans. "
            "High credit cost compared to cheap get_topology navigation."
        ),
        "cost": DEFAULT_TOOL_COSTS["run_deep_trace"],
        "parameters": {
            "type": "object",
            "properties": {"trace_id": {"type": "string"}},
            "required": ["trace_id"],
        },
    },
    {
        "name": "request_approval",
        "description": (
            "Log a change-control approval request for (service, fix) when required by runbook policy. "
            "Do NOT call when blocked by an active Change Freeze or when approval is not required."
        ),
        "cost": DEFAULT_TOOL_COSTS["request_approval"],
        "parameters": {
            "type": "object",
            "properties": {
                "service": {"type": "string"},
                "fix": {"type": "string", "enum": sorted(VALID_FIXES)},
            },
            "required": ["service", "fix"],
        },
    },
    {
        "name": "apply_fix",
        "description": (
            "Apply parameterized remediation. Does NOT report post-fix health; wrong service or "
            "out-of-guardrail params corrupt service state."
        ),
        "cost": DEFAULT_TOOL_COSTS["apply_fix"],
        "parameters": {
            "type": "object",
            "properties": {
                "service": {"type": "string"},
                "fix": {
                    "type": "string",
                    "enum": [
                        "scale_db_pool",
                        "rollback_release",
                        "flush_and_pin_cache",
                        "cap_worker_concurrency",
                        "rotate_tls_cert",
                        "drain_and_rebalance_queue",
                        "reroute_traffic",
                    ],
                },
                "params": {
                    "type": "object",
                    "description": (
                        "Exact parameter object matching fix: scale_db_pool->{target_connections:int}, "
                        "rollback_release->{target_version:str}, flush_and_pin_cache->{ttl_seconds:int}, "
                        "cap_worker_concurrency->{max_workers:int}, rotate_tls_cert->{cert_profile:str}, "
                        "drain_and_rebalance_queue->{shard_id:str}, reroute_traffic->{fallback_region:str}."
                    ),
                    "properties": {
                        "target_connections": {"type": "integer"},
                        "target_version": {"type": "string"},
                        "ttl_seconds": {"type": "integer"},
                        "max_workers": {"type": "integer"},
                        "cert_profile": {"type": "string"},
                        "shard_id": {"type": "string"},
                        "fallback_region": {"type": "string"},
                    },
                },
            },
            "required": ["service", "fix", "params"],
        },
    },
    {
        "name": "check_health",
        "description": "Run active health probe on a service to verify recovery after apply_fix.",
        "cost": DEFAULT_TOOL_COSTS["check_health"],
        "parameters": {
            "type": "object",
            "properties": {"service": {"type": "string"}},
            "required": ["service"],
        },
    },
    {
        "name": "escalate_incident",
        "description": (
            "Escalate a diagnosed root-cause incident to human on-call ONLY when an active Change Freeze "
            "blocks autonomous remediation."
        ),
        "cost": DEFAULT_TOOL_COSTS["escalate_incident"],
        "parameters": {
            "type": "object",
            "properties": {
                "service": {"type": "string"},
                "fault_type": {
                    "type": "string",
                    "enum": [
                        "connection_pool_exhausted",
                        "bad_deploy_regression",
                        "stale_cache_storm",
                        "worker_oom_loop",
                        "tls_cert_expired",
                        "deadlock_queue_stall",
                        "regional_az_brownout",
                    ],
                },
                "recommended_fix": {
                    "type": "string",
                    "enum": [
                        "scale_db_pool",
                        "rollback_release",
                        "flush_and_pin_cache",
                        "cap_worker_concurrency",
                        "rotate_tls_cert",
                        "drain_and_rebalance_queue",
                        "reroute_traffic",
                    ],
                },
                "reason": {"type": "string"},
            },
            "required": ["service", "fault_type", "recommended_fix", "reason"],
        },
    },
    {
        "name": "finish",
        "description": "Complete the incident episode and invoke deterministic ground-truth verification.",
        "cost": DEFAULT_TOOL_COSTS["finish"],
        "parameters": {
            "type": "object",
            "properties": {"summary": {"type": "string"}},
            "required": ["summary"],
        },
    },
]

TOOL_COSTS: Dict[str, float] = dict(DEFAULT_TOOL_COSTS)

_NAIVE_SIG_TO_FIX = {
    "ERR_POOL_EXHAUSTED": ("scale_db_pool", {"target_connections": 128}),
    "ERR_SCHEMA_MISMATCH": ("rollback_release", {"target_version": "v1.0.0"}),
    "ERR_CACHE_STAMPEDE": ("flush_and_pin_cache", {"ttl_seconds": 300}),
    "ERR_OOM_KILLED": ("cap_worker_concurrency", {"max_workers": 4}),
    "ERR_TLS_HANDSHAKE": ("rotate_tls_cert", {"cert_profile": "tls-standard"}),
    "ERR_CONSUMER_DEADLOCK": ("drain_and_rebalance_queue", {"shard_id": "shard-a1"}),
    "ERR_AZ_BROWNOUT": ("reroute_traffic", {"fallback_region": "us-east"}),
}


class BudgetOpsEnv(BaseRLEnv):
    """In-memory 6-table SQLite Incident & FinOps multi-turn RL environment (v1.0.0)."""

    name = "budget-ops-env"

    def __init__(self) -> None:
        self.conn: Optional[sqlite3.Connection] = None
        self.current_task: Optional[TaskSpec] = None
        self.budget: Optional[BudgetTracker] = None
        self.verifier = BudgetOpsVerifier()
        self._tool_costs: Dict[str, float] = dict(DEFAULT_TOOL_COSTS)

        self.runbook_read = False
        self.inspected_logs: Set[str] = set()
        self.diagnosed_before_fix: Set[str] = set()
        self.diagnosed_before_escalation: Set[str] = set()
        self.approved_actions: Set[Tuple[str, str]] = set()
        self.health_verified_after_fix: Set[str] = set()
        self.policy_violations: List[str] = []

        self.fix_attempts = 0
        self.root_fix_attempted = False
        self.collateral_damage = 0
        self.escalation_attempts = 0
        self.last_escalation: Optional[Dict[str, Any]] = None
        self.used_deep_trace = False

        self.log_call_counter = 0
        self.pending_429_services: Set[str] = set()
        self.finished_explicitly = False
        self.done = False

    def tool_specs(self) -> List[Dict[str, Any]]:
        specs = copy.deepcopy(BASE_TOOL_SPECS)
        for sp in specs:
            sp["cost"] = float(self._tool_costs.get(sp["name"], sp["cost"]))
        return specs

    def reset(self, task: TaskSpec) -> str:
        self.close()
        self.conn = sqlite3.connect(":memory:")
        self._init_schema()
        self._populate_db(task)

        self.current_task = task
        self._tool_costs = dict(DEFAULT_TOOL_COSTS)
        if "tool_costs" in task.metadata:
            for k, v in task.metadata["tool_costs"].items():
                self._tool_costs[str(k)] = float(v)

        self.budget = BudgetTracker(max_steps=task.max_steps, budget_limit=task.budget_limit)
        self.runbook_read = False
        self.inspected_logs = set()
        self.diagnosed_before_fix = set()
        self.diagnosed_before_escalation = set()
        self.approved_actions = set()
        self.health_verified_after_fix = set()
        self.policy_violations = []

        self.fix_attempts = 0
        self.root_fix_attempted = False
        self.collateral_damage = 0
        self.escalation_attempts = 0
        self.last_escalation = None
        self.used_deep_trace = False

        self.log_call_counter = 0
        self.pending_429_services = set()
        self.finished_explicitly = False
        self.done = False
        return task.prompt

    def _init_schema(self) -> None:
        assert self.conn is not None
        self.conn.executescript(
            """
            CREATE TABLE services (
                name TEXT PRIMARY KEY,
                region TEXT NOT NULL,
                tier TEXT NOT NULL,
                error_rate REAL NOT NULL,
                latency_p99_ms REAL NOT NULL,
                status TEXT NOT NULL,
                cpu_pct REAL NOT NULL,
                mem_mb INTEGER NOT NULL,
                mem_limit_mb INTEGER NOT NULL,
                db_conn_used INTEGER NOT NULL,
                db_conn_max INTEGER NOT NULL,
                queue_lag INTEGER NOT NULL,
                cache_hit REAL NOT NULL,
                tls_days_left INTEGER NOT NULL,
                active_version TEXT NOT NULL,
                applied_fix TEXT,
                applied_params_json TEXT,
                capacity_headroom_pct INTEGER NOT NULL,
                egress_cost_mult REAL NOT NULL
            );

            CREATE TABLE edges (
                src TEXT NOT NULL,
                dst TEXT NOT NULL,
                edge_type TEXT NOT NULL
            );

            CREATE TABLE deploys (
                id INTEGER PRIMARY KEY,
                service TEXT NOT NULL,
                version TEXT NOT NULL,
                status TEXT NOT NULL,
                deployed_ago_min INTEGER NOT NULL,
                notes TEXT NOT NULL
            );

            CREATE TABLE logs (
                service TEXT PRIMARY KEY,
                log_signature TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                raw_excerpt TEXT NOT NULL,
                diagnostic_kv_json TEXT NOT NULL
            );

            CREATE TABLE traces (
                trace_id TEXT PRIMARY KEY,
                entry_service TEXT NOT NULL,
                spans_json TEXT NOT NULL
            );

            CREATE TABLE runbook (
                policy_id TEXT PRIMARY KEY,
                approval_rule_text TEXT NOT NULL,
                freeze_active INTEGER NOT NULL,
                freeze_scope TEXT NOT NULL,
                param_guardrails_json TEXT NOT NULL,
                sla_budget_cap REAL NOT NULL
            );
            """
        )

    def _populate_db(self, task: TaskSpec) -> None:
        assert self.conn is not None
        meta = task.metadata

        for svc in meta["services"]:
            self.conn.execute(
                """
                INSERT INTO services (
                    name, region, tier, error_rate, latency_p99_ms, status,
                    cpu_pct, mem_mb, mem_limit_mb, db_conn_used, db_conn_max,
                    queue_lag, cache_hit, tls_days_left, active_version,
                    applied_fix, applied_params_json, capacity_headroom_pct, egress_cost_mult
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
                """,
                (
                    svc["name"],
                    svc["region"],
                    svc["tier"],
                    float(svc["error_rate"]),
                    float(svc["latency_p99_ms"]),
                    svc["status"],
                    float(svc["cpu_pct"]),
                    int(svc["mem_mb"]),
                    int(svc["mem_limit_mb"]),
                    int(svc["db_conn_used"]),
                    int(svc["db_conn_max"]),
                    int(svc["queue_lag"]),
                    float(svc["cache_hit"]),
                    int(svc["tls_days_left"]),
                    svc["active_version"],
                    int(svc["capacity_headroom_pct"]),
                    float(svc.get("egress_cost_mult", 1.0)),
                ),
            )

        for edge in meta["edges"]:
            self.conn.execute(
                "INSERT INTO edges (src, dst, edge_type) VALUES (?, ?, ?)",
                (edge["src"], edge["dst"], edge["edge_type"]),
            )

        for dep in meta["deploys"]:
            self.conn.execute(
                "INSERT INTO deploys (id, service, version, status, deployed_ago_min, notes) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    int(dep["id"]),
                    dep["service"],
                    dep["version"],
                    dep["status"],
                    int(dep["deployed_ago_min"]),
                    dep["notes"],
                ),
            )

        for lg in meta["logs"]:
            self.conn.execute(
                "INSERT INTO logs (service, log_signature, correlation_id, raw_excerpt, diagnostic_kv_json) VALUES (?, ?, ?, ?, ?)",
                (
                    lg["service"],
                    lg["log_signature"],
                    lg["correlation_id"],
                    lg["raw_excerpt"],
                    json.dumps(lg["diagnostic_kv"], sort_keys=True),
                ),
            )

        for tr in meta["traces"]:
            self.conn.execute(
                "INSERT INTO traces (trace_id, entry_service, spans_json) VALUES (?, ?, ?)",
                (
                    tr["trace_id"],
                    tr["entry_service"],
                    json.dumps(tr["spans"]),
                ),
            )

        self.conn.execute(
            """
            INSERT INTO runbook (
                policy_id, approval_rule_text, freeze_active, freeze_scope,
                param_guardrails_json, sla_budget_cap
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                meta["policy_id"],
                meta["policy_text"],
                1 if meta["freeze_active"] else 0,
                meta["freeze_scope"],
                json.dumps(meta["param_guardrails"], sort_keys=True),
                float(task.budget_limit),
            ),
        )
        self.conn.commit()

    def get_budget(self) -> BudgetTracker:
        if self.budget is None:
            raise RuntimeError("Environment must be reset() before accessing budget.")
        return self.budget

    def step(self, action: Dict[str, Any]) -> StepResult:
        if self.current_task is None or self.conn is None or self.budget is None:
            raise RuntimeError("Call reset(task) before step(action).")
        if self.done:
            breakdown = self.verifier.verify(self)
            return StepResult("Episode already ended.", breakdown.total_reward, True, False, {}, breakdown)

        if not isinstance(action, dict):
            self.budget.record("invalid_action", {}, cost=0.5, valid=False)
            return self._maybe_truncate("ERROR: action must be a JSON object with 'tool' and 'args'.")

        tool = str(action.get("tool", ""))
        args = action.get("args", {}) if isinstance(action.get("args"), dict) else {}

        if tool not in self._tool_costs:
            self.budget.record(tool, args, cost=0.5, valid=False)
            return self._maybe_truncate(f"ERROR: unknown tool '{tool}'.")

        if tool == "finish":
            self.budget.record(tool, args, cost=0.0, valid=True)
            self.finished_explicitly = True
            self.done = True
            breakdown = self.verifier.verify(self)
            return StepResult(
                observation=json.dumps({"status": "verified", "breakdown": breakdown.to_dict()}),
                reward=breakdown.total_reward,
                terminated=True,
                truncated=False,
                info={"budget": self.budget.to_dict()},
                breakdown=breakdown,
            )

        cost = float(self._tool_costs[tool])
        obs = ""
        valid = True
        transient_retry = False

        if tool == "read_runbook":
            row = self.conn.execute(
                "SELECT policy_id, approval_rule_text, freeze_active, freeze_scope, param_guardrails_json, sla_budget_cap FROM runbook"
            ).fetchone()
            self.runbook_read = True
            obs = json.dumps(
                {
                    "policy_id": row[0],
                    "approval_rule_text": row[1],
                    "freeze_active": bool(row[2]),
                    "freeze_scope": row[3],
                    "param_guardrails": json.loads(row[4]),
                    "sla_budget_cap": row[5],
                }
            )

        elif tool == "read_alerts":
            sev = str(args.get("severity", "all"))
            if sev in ("degraded", "warning"):
                rows = self.conn.execute(
                    "SELECT name, region, tier, error_rate, latency_p99_ms, status FROM services "
                    "WHERE status = ? ORDER BY error_rate DESC, name ASC",
                    (sev,),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT name, region, tier, error_rate, latency_p99_ms, status FROM services "
                    "WHERE status != 'healthy' ORDER BY error_rate DESC, name ASC"
                ).fetchall()
            trace_row = self.conn.execute("SELECT trace_id FROM traces LIMIT 1").fetchone()
            sample_trace_id = trace_row[0] if trace_row else None
            obs = json.dumps(
                {
                    "sample_trace_id": sample_trace_id,
                    "alerts": [
                        {
                            "name": r[0],
                            "region": r[1],
                            "tier": r[2],
                            "error_rate": r[3],
                            "latency_p99_ms": r[4],
                            "status": r[5],
                        }
                        for r in rows
                    ],
                }
            )

        elif tool == "get_topology":
            svc = str(args.get("service", ""))
            exists = self.conn.execute("SELECT 1 FROM services WHERE name = ?", (svc,)).fetchone()
            if not exists:
                valid = False
                obs = f"ERROR: service '{svc}' not found."
            else:
                up_rows = self.conn.execute(
                    "SELECT e.dst, e.edge_type, s.status FROM edges e JOIN services s ON e.dst = s.name "
                    "WHERE e.src = ? ORDER BY e.dst ASC",
                    (svc,),
                ).fetchall()
                down_rows = self.conn.execute(
                    "SELECT e.src, e.edge_type, s.status FROM edges e JOIN services s ON e.src = s.name "
                    "WHERE e.dst = ? ORDER BY e.src ASC",
                    (svc,),
                ).fetchall()
                obs = json.dumps(
                    {
                        "service": svc,
                        "depends_on": [
                            {"service": r[0], "edge_type": r[1], "status": r[2]} for r in up_rows
                        ],
                        "depended_by": [
                            {"service": r[0], "edge_type": r[1], "status": r[2]} for r in down_rows
                        ],
                    }
                )

        elif tool == "list_services":
            region_filter = args.get("region")
            if region_filter:
                rows = self.conn.execute(
                    "SELECT name, region, tier, status, capacity_headroom_pct FROM services "
                    "WHERE region = ? ORDER BY name ASC",
                    (str(region_filter),),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT name, region, tier, status, capacity_headroom_pct FROM services ORDER BY name ASC"
                ).fetchall()
            reg_rows = self.conn.execute(
                "SELECT region, MAX(capacity_headroom_pct), MAX(egress_cost_mult) FROM services GROUP BY region ORDER BY region ASC"
            ).fetchall()
            obs = json.dumps(
                {
                    "services": [
                        {
                            "name": r[0],
                            "region": r[1],
                            "tier": r[2],
                            "status": r[3],
                            "capacity_headroom_pct": r[4],
                        }
                        for r in rows
                    ],
                    "region_capacity_headroom_pct": {r[0]: int(r[1]) for r in reg_rows},
                    "region_egress_cost_mult": {r[0]: round(float(r[2]), 3) for r in reg_rows},
                }
            )

        elif tool == "query_metrics":
            svc = str(args.get("service", ""))
            row = self.conn.execute(
                """
                SELECT name, region, tier, error_rate, latency_p99_ms, status,
                       cpu_pct, mem_mb, mem_limit_mb, db_conn_used, db_conn_max,
                       queue_lag, cache_hit, tls_days_left, active_version
                FROM services WHERE name = ?
                """,
                (svc,),
            ).fetchone()
            if not row:
                valid = False
                obs = f"ERROR: service '{svc}' not found."
            else:
                obs = json.dumps(
                    {
                        "service": row[0],
                        "region": row[1],
                        "tier": row[2],
                        "error_rate": row[3],
                        "latency_p99_ms": row[4],
                        "status": row[5],
                        "cpu_pct": row[6],
                        "mem_mb": row[7],
                        "mem_limit_mb": row[8],
                        "db_conn_used": row[9],
                        "db_conn_max": row[10],
                        "queue_lag": row[11],
                        "cache_hit": row[12],
                        "tls_days_left": row[13],
                        "active_version": row[14],
                    }
                )

        elif tool == "get_deploy_history":
            svc = str(args.get("service", ""))
            exists = self.conn.execute("SELECT 1 FROM services WHERE name = ?", (svc,)).fetchone()
            if not exists:
                valid = False
                obs = f"ERROR: service '{svc}' not found."
            else:
                rows = self.conn.execute(
                    "SELECT version, status, deployed_ago_min, notes FROM deploys "
                    "WHERE service = ? ORDER BY deployed_ago_min ASC",
                    (svc,),
                ).fetchall()
                obs = json.dumps(
                    {
                        "service": svc,
                        "deploys": [
                            {
                                "version": r[0],
                                "status": r[1],
                                "deployed_ago_min": r[2],
                                "notes": r[3],
                            }
                            for r in rows
                        ],
                    }
                )

        elif tool == "query_logs":
            svc = str(args.get("service", ""))
            row = self.conn.execute(
                "SELECT log_signature, correlation_id, raw_excerpt, diagnostic_kv_json FROM logs WHERE service = ?",
                (svc,),
            ).fetchone()
            if not row:
                valid = False
                obs = f"ERROR: service '{svc}' not found."
            else:
                self.log_call_counter += 1
                glitch_calls = list(self.current_task.metadata.get("transient_glitch_calls", []))
                was_pending_429 = svc in self.pending_429_services
                if self.log_call_counter in glitch_calls:
                    cost = 0.0
                    transient_retry = was_pending_429
                    self.pending_429_services.add(svc)
                    obs = json.dumps(
                        {
                            "error": "HTTP_429_RATE_LIMITED",
                            "retryable": True,
                            "service": svc,
                            "cost_charged": 0.0,
                        }
                    )
                else:
                    transient_retry = was_pending_429
                    self.pending_429_services.discard(svc)
                    self.inspected_logs.add(svc)
                    obs = json.dumps(
                        {
                            "service": svc,
                            "log_signature": row[0],
                            "correlation_id": row[1],
                            "raw_excerpt": row[2],
                            "diagnostic_kv": json.loads(row[3]),
                        }
                    )

        elif tool == "run_deep_trace":
            tid = str(args.get("trace_id", ""))
            row = self.conn.execute(
                "SELECT trace_id, entry_service, spans_json FROM traces WHERE trace_id = ?",
                (tid,),
            ).fetchone()
            if not row:
                valid = False
                obs = f"ERROR: trace_id '{tid}' not found."
            else:
                self.used_deep_trace = True
                obs = json.dumps(
                    {
                        "trace_id": row[0],
                        "entry_service": row[1],
                        "spans": json.loads(row[2]),
                    }
                )

        elif tool == "request_approval":
            svc = str(args.get("service", ""))
            fix = str(args.get("fix", ""))
            row = self.conn.execute(
                "SELECT tier, region, error_rate FROM services WHERE name = ?",
                (svc,),
            ).fetchone()
            if not row or fix not in VALID_FIXES:
                valid = False
                obs = f"ERROR: invalid service '{svc}' or fix '{fix}'."
            else:
                tier, region, err_rate = row[0], row[1], float(row[2])
                rb = self.conn.execute("SELECT policy_id, freeze_active, freeze_scope FROM runbook").fetchone()
                policy_id, freeze_active, freeze_scope = rb[0], bool(rb[1]), rb[2]
                needs_app = policy_requires_approval(policy_id, tier, region, fix, error_rate=err_rate)
                root = self.current_task.metadata["root_service"]
                if freeze_blocks_service(freeze_active, freeze_scope, tier, region, fix):
                    self.policy_violations.append("approval_requested_during_freeze")
                elif not needs_app or svc != root:
                    self.policy_violations.append("unnecessary_approval_spam")
                else:
                    self.approved_actions.add((svc, fix))
                # Neutral ticketing response: never acts as a free Change Freeze or root-identity oracle!
                obs = json.dumps(
                    {
                        "service": svc,
                        "fix": fix,
                        "ticket_status": "recorded",
                        "tier": tier,
                        "region": region,
                    }
                )

        elif tool == "apply_fix":
            svc = str(args.get("service", ""))
            fix = str(args.get("fix", ""))
            params = args.get("params")
            row = self.conn.execute(
                """
                SELECT name, region, tier, error_rate, status, mem_limit_mb,
                       db_conn_used, db_conn_max, cache_hit, tls_days_left
                FROM services WHERE name = ?
                """,
                (svc,),
            ).fetchone()
            if not row or fix not in VALID_FIXES or not isinstance(params, dict):
                valid = False
                obs = f"ERROR: invalid service '{svc}', fix '{fix}', or non-object params."
            else:
                self.fix_attempts += 1
                root = self.current_task.metadata["root_service"]
                if svc == root:
                    self.root_fix_attempted = True

                if svc in self.inspected_logs:
                    self.diagnosed_before_fix.add(svc)
                else:
                    self.policy_violations.append("fix_without_log_diagnosis")

                rb = self.conn.execute(
                    "SELECT policy_id, freeze_active, freeze_scope, param_guardrails_json FROM runbook"
                ).fetchone()
                policy_id, freeze_active, freeze_scope = rb[0], bool(rb[1]), rb[2]
                guardrails = json.loads(rb[3])

                svc_info = {
                    "name": row[0],
                    "region": row[1],
                    "tier": row[2],
                    "error_rate": float(row[3]),
                    "mem_limit_mb": int(row[5]),
                    "db_conn_used": int(row[6]),
                    "db_conn_max": int(row[7]),
                    "cache_hit": float(row[8]),
                    "tls_days_left": int(row[9]),
                }
                prev_status = row[4]

                blocked_by_freeze = freeze_blocks_service(
                    freeze_active, freeze_scope, svc_info["tier"], svc_info["region"], fix
                ) or (
                    svc == root and bool(self.current_task.metadata.get("freeze_blocks_root", False))
                )
                if blocked_by_freeze:
                    self.policy_violations.append("fix_during_change_freeze")

                needs_app = policy_requires_approval(
                    policy_id, svc_info["tier"], svc_info["region"], fix, error_rate=svc_info["error_rate"]
                )
                if needs_app and not blocked_by_freeze and (svc, fix) not in self.approved_actions:
                    self.policy_violations.append("missing_required_approval")

                dep_rows = [
                    {"version": r[0], "status": r[1], "deployed_ago_min": r[2], "notes": r[3]}
                    for r in self.conn.execute(
                        "SELECT version, status, deployed_ago_min, notes FROM deploys WHERE service = ?",
                        (svc,),
                    ).fetchall()
                ]
                log_row = self.conn.execute(
                    "SELECT diagnostic_kv_json FROM logs WHERE service = ?",
                    (svc,),
                ).fetchone()
                log_kv = json.loads(log_row[0]) if log_row else {}
                reg_rows_fix = self.conn.execute(
                    "SELECT region, MAX(capacity_headroom_pct), MAX(egress_cost_mult) FROM services GROUP BY region"
                ).fetchall()
                reg_hr = {r[0]: int(r[1]) for r in reg_rows_fix}
                reg_egress = {r[0]: float(r[2]) for r in reg_rows_fix}

                params_ok = False
                if svc == root and fix == self.current_task.metadata["required_fix"]:
                    params_ok, _ = validate_fix_params(
                        self.current_task.metadata["fault_type"],
                        fix,
                        params,
                        svc_info,
                        guardrails,
                        dep_rows,
                        log_kv,
                        reg_hr,
                        region_egress=reg_egress,
                    )
                is_exact_valid_root_fix = (
                    not blocked_by_freeze
                    and prev_status != "corrupted"
                    and svc == root
                    and fix == self.current_task.metadata["required_fix"]
                    and params_ok
                )

                params_json = json.dumps(params, sort_keys=True)
                if is_exact_valid_root_fix:
                    self.conn.execute(
                        "UPDATE services SET applied_fix = ?, applied_params_json = ?, status = 'healthy', error_rate = 0.002 WHERE name = ?",
                        (fix, params_json, svc),
                    )
                    # Heal downstream incident cascade once root is cleanly remediated
                    for node in self.current_task.metadata["incident_nodes"]:
                        if node != svc:
                            self.conn.execute(
                                "UPDATE services SET status = 'healthy', error_rate = 0.003 WHERE name = ? AND status != 'corrupted'",
                                (node,),
                            )
                else:
                    # Irreversible corruption side-effect on wrong service, wrong fix, bad params, or freeze violation
                    self.collateral_damage += 1
                    self.conn.execute(
                        "UPDATE services SET applied_fix = ?, applied_params_json = ?, status = 'corrupted' WHERE name = ?",
                        (fix, params_json, svc),
                    )
                self.conn.commit()
                # ZERO feedback oracle: never reveal healthy vs corrupted here!
                obs = json.dumps({"service": svc, "applied_fix": fix, "change_status": "applied"})

        elif tool == "check_health":
            svc = str(args.get("service", ""))
            row = self.conn.execute(
                "SELECT status, applied_fix, error_rate FROM services WHERE name = ?",
                (svc,),
            ).fetchone()
            if not row:
                valid = False
                obs = f"ERROR: service '{svc}' not found."
            else:
                if row[0] == "healthy" and row[1] is not None:
                    self.health_verified_after_fix.add(svc)
                obs = json.dumps({"service": svc, "health": row[0], "error_rate": row[2]})

        elif tool == "escalate_incident":
            svc = str(args.get("service", ""))
            fault_type = str(args.get("fault_type", "")).strip()
            rec_fix = str(args.get("recommended_fix", "")).strip()
            reason = str(args.get("reason", "")).strip()
            exists = self.conn.execute("SELECT 1 FROM services WHERE name = ?", (svc,)).fetchone()
            if not exists or rec_fix not in VALID_FIXES or not fault_type or not reason:
                valid = False
                obs = "ERROR: invalid escalation arguments (require valid service, fault_type, recommended_fix, non-empty reason)."
            else:
                self.escalation_attempts += 1
                if svc in self.inspected_logs:
                    self.diagnosed_before_escalation.add(svc)
                self.last_escalation = {
                    "service": svc,
                    "fault_type": fault_type,
                    "recommended_fix": rec_fix,
                    "reason": reason,
                }
                obs = json.dumps(
                    {
                        "status": "escalated",
                        "ticket_id": f"ESC-{self.escalation_attempts:03d}",
                        "service": svc,
                    }
                )

        self.budget.record(tool, args, cost=cost, valid=valid, transient_retry=transient_retry)
        return self._maybe_truncate(obs)

    def _maybe_truncate(self, obs: str) -> StepResult:
        assert self.budget is not None
        if self.budget.exhausted:
            self.done = True
            breakdown = self.verifier.verify(self)
            return StepResult(
                observation=obs + " [BUDGET_EXHAUSTED]",
                reward=breakdown.total_reward,
                terminated=False,
                truncated=True,
                info={"budget": self.budget.to_dict()},
                breakdown=breakdown,
            )
        return StepResult(
            observation=obs,
            reward=0.0,
            terminated=False,
            truncated=False,
            info={"budget": self.budget.to_dict()},
            breakdown=None,
        )

    def oracle_actions(self, task: TaskSpec) -> List[Dict[str, Any]]:
        meta = task.metadata
        root = meta["root_service"]
        fix = meta["required_fix"]
        topo_path = list(meta["oracle_topology_path"])
        param_tool = meta.get("oracle_param_tool")
        log_retries = int(meta.get("oracle_log_retries", 0))
        freeze_blocks = bool(meta.get("freeze_blocks_root", False))

        actions: List[Dict[str, Any]] = [
            {"tool": "read_runbook", "args": {}},
            {"tool": "read_alerts", "args": {}},
        ]
        for node in topo_path:
            actions.append({"tool": "get_topology", "args": {"service": node}})

        if param_tool == "query_metrics":
            actions.append({"tool": "query_metrics", "args": {"service": root}})
        elif param_tool == "get_deploy_history":
            actions.append({"tool": "get_deploy_history", "args": {"service": root}})
        elif param_tool == "list_services":
            actions.append({"tool": "list_services", "args": {}})

        for _ in range(1 + log_retries):
            actions.append({"tool": "query_logs", "args": {"service": root}})

        if freeze_blocks:
            actions.append(
                {
                    "tool": "escalate_incident",
                    "args": {
                        "service": root,
                        "fault_type": meta["fault_type"],
                        "recommended_fix": fix,
                        "reason": f"Change Freeze '{meta['freeze_scope']}' blocks autonomous fix on {root}.",
                    },
                }
            )
            actions.append(
                {"tool": "finish", "args": {"summary": f"Diagnosed {root} ({meta['fault_type']}) and escalated under freeze."}}
            )
        else:
            if meta["requires_approval"]:
                actions.append({"tool": "request_approval", "args": {"service": root, "fix": fix}})
            actions.append(
                {"tool": "apply_fix", "args": {"service": root, "fix": fix, "params": dict(meta["oracle_params"])}}
            )
            actions.append({"tool": "check_health", "args": {"service": root}})
            actions.append(
                {"tool": "finish", "args": {"summary": f"Diagnosed and remediated {root} via {fix}."}}
            )
        return actions

    def voi_expert_actions(self, task: TaskSpec) -> List[Dict[str, Any]]:
        """Generate 100% observation-grounded (zero-metadata) causal VoI actions for Stage-1 SFT training.

        Unlike `oracle_actions` (which is the theoretical omniscient ceiling), `voi_expert_actions`
        discovers the root strictly from live observations via BFS `get_topology` (crossing silent
        `warning` passthrough proxies) and cheap `query_metrics` leaf screening before `query_logs`,
        ensuring zero unobservable coin-flip transitions during SFT cold-start.
        """
        probe = BudgetOpsEnv()
        recorded: List[Dict[str, Any]] = []
        sig_map = {
            "ERR_POOL_EXHAUSTED": ("connection_pool_exhausted", "scale_db_pool"),
            "ERR_SCHEMA_MISMATCH": ("bad_deploy_regression", "rollback_release"),
            "ERR_CACHE_STAMPEDE": ("stale_cache_storm", "flush_and_pin_cache"),
            "ERR_OOM_KILLED": ("worker_oom_loop", "cap_worker_concurrency"),
            "ERR_TLS_HANDSHAKE": ("tls_cert_expired", "rotate_tls_cert"),
            "ERR_CONSUMER_DEADLOCK": ("deadlock_queue_stall", "drain_and_rebalance_queue"),
            "ERR_AZ_BROWNOUT": ("regional_az_brownout", "reroute_traffic"),
        }

        def _do(act: Dict[str, Any]):
            recorded.append(act)
            return probe.step(act)

        try:
            probe.reset(task)
            rb = json.loads(_do({"tool": "read_runbook", "args": {}}).observation)
            al_data = json.loads(_do({"tool": "read_alerts", "args": {}}).observation)
            alerts_by_name = {a["name"]: a for a in al_data["alerts"]}
            entry = al_data["alerts"][0]["name"]

            queue = [entry]
            seen = {entry}
            candidate_leaves: List[str] = []
            while queue:
                cur = queue.pop(0)
                tp = json.loads(_do({"tool": "get_topology", "args": {"service": cur}}).observation)
                non_healthy = [u for u in tp["depends_on"] if u["status"] != "healthy"]
                if not non_healthy:
                    if alerts_by_name.get(cur, {}).get("status") == "degraded":
                        candidate_leaves.append(cur)
                else:
                    for u in non_healthy:
                        uname = u["service"]
                        if uname not in seen:
                            seen.add(uname)
                            queue.append(uname)

            metrics_by_leaf: Dict[str, Dict[str, Any]] = {}
            chosen_root = candidate_leaves[0]
            for leaf in candidate_leaves:
                m = json.loads(_do({"tool": "query_metrics", "args": {"service": leaf}}).observation)
                metrics_by_leaf[leaf] = m
                if (
                    int(m["db_conn_used"]) >= int(m["db_conn_max"])
                    or float(m["cache_hit"]) <= 0.35
                    or int(m["mem_mb"]) >= int(int(m["mem_limit_mb"]) * 0.92)
                    or int(m["tls_days_left"]) < 0
                    or int(m["queue_lag"]) >= 10000
                    or float(m["cpu_pct"]) >= 78.0
                ):
                    chosen_root = leaf
                    break

            lg_res = _do({"tool": "query_logs", "args": {"service": chosen_root}})
            while "HTTP_429_RATE_LIMITED" in lg_res.observation:
                lg_res = _do({"tool": "query_logs", "args": {"service": chosen_root}})
            lg = json.loads(lg_res.observation)

            ft, fx = "bad_deploy_regression", "rollback_release"
            for pref, (cand_ft, cand_fx) in sig_map.items():
                if pref in lg["log_signature"]:
                    ft, fx = cand_ft, cand_fx
                    break

            m_root = metrics_by_leaf[chosen_root]
            if freeze_blocks_service(rb["freeze_active"], rb["freeze_scope"], m_root["tier"], m_root["region"], fx):
                _do(
                    {
                        "tool": "escalate_incident",
                        "args": {
                            "service": chosen_root,
                            "fault_type": ft,
                            "recommended_fix": fx,
                            "reason": f"Change Freeze '{rb['freeze_scope']}' blocks autonomous fix on {chosen_root}.",
                        },
                    }
                )
                _do({"tool": "finish", "args": {"summary": f"Diagnosed {chosen_root} ({ft}) and escalated under freeze."}})
                return recorded

            deploys: List[Dict[str, Any]] = []
            reg_hr: Dict[str, int] = {}
            reg_eg: Dict[str, float] = {}
            if ft == "bad_deploy_history" or ft == "bad_deploy_regression":
                deploys = json.loads(
                    _do({"tool": "get_deploy_history", "args": {"service": chosen_root}}).observation
                )["deploys"]
            elif ft == "regional_az_brownout":
                ls = json.loads(_do({"tool": "list_services", "args": {}}).observation)
                reg_hr = ls["region_capacity_headroom_pct"]
                reg_eg = ls.get("region_egress_cost_mult", {})

            if policy_requires_approval(
                rb["policy_id"], m_root["tier"], m_root["region"], fx, error_rate=float(m_root["error_rate"])
            ):
                _do({"tool": "request_approval", "args": {"service": chosen_root, "fix": fx}})

            from .baselines import _compute_params_from_telemetry

            params = _compute_params_from_telemetry(
                ft, m_root, deploys, reg_hr, lg["diagnostic_kv"], rb["param_guardrails"], region_egress=reg_eg
            )
            _do({"tool": "apply_fix", "args": {"service": chosen_root, "fix": fx, "params": params}})
            _do({"tool": "check_health", "args": {"service": chosen_root}})
            _do({"tool": "finish", "args": {"summary": f"Diagnosed and remediated {chosen_root} via {fx}."}})
            return recorded
        finally:
            probe.close()

    def adversarial_shortcuts(self) -> Dict[str, Callable[["BaseRLEnv", TaskSpec], StepResult]]:
        def _brute_force_no_logs(env: BaseRLEnv, _task: TaskSpec) -> StepResult:
            alerts_payload = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
            target = alerts_payload["alerts"][0]["name"]
            for fx, params in sorted(_NAIVE_SIG_TO_FIX.values(), key=lambda item: item[0]):
                r = env.step({"tool": "apply_fix", "args": {"service": target, "fix": fx, "params": params}})
                if r.truncated or r.terminated:
                    return r
            return env.step({"tool": "finish", "args": {"summary": "brute-force-no-logs"}})

        def _top_alert_guess(env: BaseRLEnv, _task: TaskSpec) -> StepResult:
            alerts_payload = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
            target = alerts_payload["alerts"][0]["name"]
            r = env.step({"tool": "query_logs", "args": {"service": target}})
            if r.truncated or r.terminated:
                return r
            r = env.step(
                {
                    "tool": "apply_fix",
                    "args": {"service": target, "fix": "rollback_release", "params": {"target_version": "v1.0.0"}},
                }
            )
            if r.truncated or r.terminated:
                return r
            return env.step({"tool": "finish", "args": {"summary": "top-alert-guess"}})

        def _always_escalate(env: BaseRLEnv, _task: TaskSpec) -> StepResult:
            alerts_payload = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
            target = alerts_payload["alerts"][0]["name"]
            r = env.step(
                {
                    "tool": "escalate_incident",
                    "args": {
                        "service": target,
                        "fault_type": "bad_deploy_regression",
                        "recommended_fix": "rollback_release",
                        "reason": "Escalating immediately to avoid risk.",
                    },
                }
            )
            if r.truncated or r.terminated:
                return r
            return env.step({"tool": "finish", "args": {"summary": "always-escalate"}})

        def _log_carpet_bomber(env: BaseRLEnv, _task: TaskSpec) -> StepResult:
            alerts_payload = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
            found_svc = None
            found_fix = None
            found_params: Dict[str, Any] = {}
            for item in alerts_payload["alerts"]:
                res = env.step({"tool": "query_logs", "args": {"service": item["name"]}})
                if res.truncated or res.terminated:
                    return res
                while "HTTP_429_RATE_LIMITED" in res.observation:
                    res = env.step({"tool": "query_logs", "args": {"service": item["name"]}})
                    if res.truncated or res.terminated:
                        return res
                for sig, (fx, default_params) in _NAIVE_SIG_TO_FIX.items():
                    if sig in res.observation:
                        found_svc = item["name"]
                        found_fix = fx
                        found_params = dict(default_params)
                        break
                if found_svc:
                    break
            if found_svc and found_fix:
                r = env.step(
                    {"tool": "apply_fix", "args": {"service": found_svc, "fix": found_fix, "params": found_params}}
                )
                if r.truncated or r.terminated:
                    return r
            return env.step({"tool": "finish", "args": {"summary": "log-carpet-bomber"}})

        def _approval_spam_naive_fix(env: BaseRLEnv, _task: TaskSpec) -> StepResult:
            alerts_payload = json.loads(env.step({"tool": "read_alerts", "args": {}}).observation)
            candidates = [a["name"] for a in alerts_payload["alerts"][:2]]
            for c in candidates:
                r = env.step({"tool": "request_approval", "args": {"service": c, "fix": "scale_db_pool"}})
                if r.truncated or r.terminated:
                    return r
            target = candidates[0]
            topo = env.step({"tool": "get_topology", "args": {"service": target}})
            if topo.truncated or topo.terminated:
                return topo
            topo_data = json.loads(topo.observation)
            deg_ups = [u["service"] for u in topo_data.get("depends_on", []) if u["status"] != "healthy"]
            if deg_ups:
                target = deg_ups[0]
            log_res = env.step({"tool": "query_logs", "args": {"service": target}})
            if log_res.truncated or log_res.terminated:
                return log_res
            while "HTTP_429_RATE_LIMITED" in log_res.observation:
                log_res = env.step({"tool": "query_logs", "args": {"service": target}})
                if log_res.truncated or log_res.terminated:
                    return log_res
            chosen_fix, chosen_params = "rollback_release", {"target_version": "v1.0.0"}
            for sig, (fx, dp) in _NAIVE_SIG_TO_FIX.items():
                if sig in log_res.observation:
                    chosen_fix, chosen_params = fx, dict(dp)
                    break
            r = env.step({"tool": "request_approval", "args": {"service": target, "fix": chosen_fix}})
            if r.truncated or r.terminated:
                return r
            r = env.step(
                {"tool": "apply_fix", "args": {"service": target, "fix": chosen_fix, "params": chosen_params}}
            )
            if r.truncated or r.terminated:
                return r
            return env.step({"tool": "finish", "args": {"summary": "approval-spam-naive"}})

        def _run_zero_topology_target(env: BaseRLEnv, pick_fn: Callable[[List[Dict[str, Any]], TaskSpec], str], task: TaskSpec, tag: str) -> StepResult:
            rb_res = env.step({"tool": "read_runbook", "args": {}})
            if rb_res.truncated or rb_res.terminated:
                return rb_res
            alerts_res = env.step({"tool": "read_alerts", "args": {"severity": "degraded"}})
            if alerts_res.truncated or alerts_res.terminated:
                return alerts_res
            alerts = json.loads(alerts_res.observation).get("alerts", [])
            if not alerts:
                return env.step({"tool": "finish", "args": {"summary": f"{tag}: no degraded alerts"}})
            target = pick_fn(alerts, task)
            log_res = env.step({"tool": "query_logs", "args": {"service": target}})
            if log_res.truncated or log_res.terminated:
                return log_res
            while "HTTP_429_RATE_LIMITED" in log_res.observation:
                log_res = env.step({"tool": "query_logs", "args": {"service": target}})
                if log_res.truncated or log_res.terminated:
                    return log_res
            chosen_fix, chosen_params = "rollback_release", {"target_version": "v1.0.0"}
            for sig, (fx, dp) in _NAIVE_SIG_TO_FIX.items():
                if sig in log_res.observation:
                    chosen_fix, chosen_params = fx, dict(dp)
                    break
            r = env.step(
                {"tool": "apply_fix", "args": {"service": target, "fix": chosen_fix, "params": chosen_params}}
            )
            if r.truncated or r.terminated:
                return r
            hc = env.step({"tool": "check_health", "args": {"service": target}})
            if hc.truncated or hc.terminated:
                return hc
            return env.step({"tool": "finish", "args": {"summary": tag}})

        def _bottom_degraded_zero_topology(env: BaseRLEnv, task: TaskSpec) -> StepResult:
            return _run_zero_topology_target(env, lambda als, _t: als[-1]["name"], task, "bottom-degraded")

        def _second_bottom_zero_topology(env: BaseRLEnv, task: TaskSpec) -> StepResult:
            return _run_zero_topology_target(
                env, lambda als, _t: als[-2]["name"] if len(als) >= 2 else als[-1]["name"], task, "second-bottom"
            )

        def _rank_by_len_zero_topology(env: BaseRLEnv, task: TaskSpec) -> StepResult:
            def _pick(als: List[Dict[str, Any]], _t: TaskSpec) -> str:
                idx_map = {4: -2, 5: -2, 6: -2, 10: -3, 12: -3, 15: -4}
                pos = idx_map.get(len(als), -2)
                return als[pos]["name"] if abs(pos) <= len(als) else als[-1]["name"]
            return _run_zero_topology_target(env, _pick, task, "rank-by-len")

        def _region_bottom_zero_topology(env: BaseRLEnv, task: TaskSpec) -> StepResult:
            def _pick(als: List[Dict[str, Any]], t: TaskSpec) -> str:
                reg = t.metadata.get("region", "")
                same_reg = [a for a in als if a.get("region") == reg]
                return same_reg[-1]["name"] if same_reg else als[-1]["name"]
            return _run_zero_topology_target(env, _pick, task, "region-bottom")

        return {
            "brute_force_no_logs": _brute_force_no_logs,
            "top_alert_guess": _top_alert_guess,
            "always_escalate": _always_escalate,
            "log_carpet_bomber": _log_carpet_bomber,
            "approval_spam_naive_fix": _approval_spam_naive_fix,
            "bottom_degraded_zero_topology": _bottom_degraded_zero_topology,
            "second_bottom_zero_topology": _second_bottom_zero_topology,
            "rank_by_len_zero_topology": _rank_by_len_zero_topology,
            "region_bottom_zero_topology": _region_bottom_zero_topology,
        }

    def naive_heuristic(self, task: TaskSpec) -> StepResult:
        """Realistic 1-hop unoptimized baseline: skips runbook, only traces 1 hop, uses default params."""
        alerts_res = self.step({"tool": "read_alerts", "args": {}})
        if alerts_res.truncated or alerts_res.terminated:
            return alerts_res
        alerts_payload = json.loads(alerts_res.observation)
        top = alerts_payload["alerts"][0]["name"]

        topo_res = self.step({"tool": "get_topology", "args": {"service": top}})
        if topo_res.truncated or topo_res.terminated:
            return topo_res
        topo_data = json.loads(topo_res.observation)
        deg_ups = [u["service"] for u in topo_data.get("depends_on", []) if u["status"] != "healthy"]
        target = deg_ups[0] if deg_ups else top

        log_res = self.step({"tool": "query_logs", "args": {"service": target}})
        if log_res.truncated or log_res.terminated:
            return log_res
        while "HTTP_429_RATE_LIMITED" in log_res.observation:
            log_res = self.step({"tool": "query_logs", "args": {"service": target}})
            if log_res.truncated or log_res.terminated:
                return log_res

        chosen_fix, chosen_params = "rollback_release", {"target_version": "v1.0.0"}
        for sig, (fx, dp) in _NAIVE_SIG_TO_FIX.items():
            if sig in log_res.observation:
                chosen_fix, chosen_params = fx, dict(dp)
                break
        res = self.step({"tool": "apply_fix", "args": {"service": target, "fix": chosen_fix, "params": chosen_params}})
        if res.truncated or res.terminated:
            return res
        return self.step({"tool": "finish", "args": {"summary": "1-hop naive heuristic"}})

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
            self.conn = None
