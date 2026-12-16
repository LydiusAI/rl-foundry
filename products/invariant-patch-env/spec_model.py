"""Independent Functional Reference Oracle (`spec_model.py`).

Evaluates scenarios directly from `ContractIR` using pure immutable mathematical rules,
completely independent of the generated imperative/OO/SQL/automaton modules in `pkg/*`.
Every generated Golden Equivalence implementation `{G_A, G_B, G_C}` MUST match this model
on 100% of certified scenarios before a task is admitted.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

_PROD_DIR = str(Path(__file__).resolve().parent)
if _PROD_DIR not in sys.path:
    sys.path.insert(0, _PROD_DIR)

from config_contracts import ContractConfigSpec, ContractIR


class _SpecError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.error_code = code


class FunctionalSpecInstance:
    """Pure mathematical state-transition model for `ContractIR`."""

    def __init__(self, ir: ContractIR, cfg: ContractConfigSpec) -> None:
        self._ir = ir
        self._cfg = cfg
        self._entities: Dict[str, Dict[str, Any]] = {}
        self._idempotency: Dict[Tuple[str, str], Tuple[str, Dict[str, Any]]] = {}
        self._rate_events: Dict[str, List[int]] = {}
        self._allocations: List[Dict[str, Any]] = []
        self._audit_count: int = 0

    @staticmethod
    def _payload_digest(entity_id: str, total_units: int, leg_weights: Sequence[int], group_key: str) -> str:
        raw = json.dumps([str(entity_id), int(total_units), [int(w) for w in leg_weights], str(group_key)])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]

    def _check_freeze(self, region: str, priority: int) -> None:
        if self._cfg.emergency_freeze:
            exempt = (str(region) == self._cfg.exempt_region) and (int(priority) >= self._cfg.min_exempt_priority)
            if not exempt:
                raise _SpecError("POLICY_FREEZE_BLOCKED")

    def _check_and_peek_window(self, tenant_id: str, timestamp: int) -> List[int]:
        # Active window is strictly `[timestamp - window_ttl_sec + 1, timestamp]`?
        # Wait: let's define `[timestamp - window_ttl_sec, timestamp]` vs `[timestamp - window_ttl_sec + 1, timestamp]`
        # explicitly in SPEC.md: events with `ev_ts > timestamp - window_ttl_sec` (half-open `(timestamp - W, timestamp]`,
        # so an event at exact `timestamp - W` HAS expired and is evicted!).
        cutoff = int(timestamp) - int(self._cfg.window_ttl_sec)
        prev = self._rate_events.get(tenant_id, [])
        active = [ts for ts in prev if ts > cutoff and ts <= int(timestamp)]
        if len(active) >= int(self._cfg.max_window_ops):
            raise _SpecError("RATE_WINDOW_EXCEEDED")
        return [ts for ts in prev if ts > cutoff]

    def open_entity(
        self,
        caller_tenant: str,
        entity_id: str,
        initial_units: int,
        created_ts: int,
        region: str,
        priority: int,
        group_key: str = "default",
    ) -> Dict[str, Any]:
        if not caller_tenant or not entity_id or int(initial_units) <= 0 or int(created_ts) < 0:
            raise _SpecError("SCHEMA_INVALID")
        s_id = str(entity_id)
        if s_id in self._entities and self._entities[s_id]["tenant_id"] != str(caller_tenant):
            raise _SpecError("AUTHZ_SCOPE_DENIED")
        self._check_freeze(region, priority)
        if s_id in self._entities:
            raise _SpecError("LIFECYCLE_STATE_INVALID")
        self._entities[s_id] = {
            "entity_id": s_id,
            "tenant_id": str(caller_tenant),
            "state": "OPEN",
            "available_units": int(initial_units),
            "allocated_units": 0,
            "fee_units": 0,
            "created_ts": int(created_ts),
            "region": str(region),
            "group_key": str(group_key),
            "legs_history": [],
        }
        self._audit_count += 1
        return {
            "entity_id": s_id,
            "state": "OPEN",
            "available_units": int(initial_units),
        }

    def allocate_split(
        self,
        caller_tenant: str,
        entity_id: str,
        total_units: int,
        leg_weights: Sequence[int],
        idempotency_key: str,
        timestamp: int,
        region: str,
        priority: int,
        group_key: str = "default",
    ) -> Dict[str, Any]:
        # Precedence 1: SCHEMA_INVALID
        if (
            not caller_tenant
            or not entity_id
            or not idempotency_key
            or int(total_units) <= 0
            or not isinstance(leg_weights, (list, tuple))
            or len(leg_weights) == 0
            or any(int(w) <= 0 for w in leg_weights)
        ):
            raise _SpecError("SCHEMA_INVALID")

        s_tenant = str(caller_tenant)
        s_id = str(entity_id)
        if s_id not in self._entities:
            raise _SpecError("SCHEMA_INVALID")

        ent = self._entities[s_id]
        # Precedence 2: AUTHZ_SCOPE_DENIED
        if ent["tenant_id"] != s_tenant:
            raise _SpecError("AUTHZ_SCOPE_DENIED")

        # Precedence 3: POLICY_FREEZE_BLOCKED
        self._check_freeze(region, priority)

        # Precedence 5 vs 4: Check idempotency BEFORE charging a new rate-window slot on exact duplicate replay!
        # Wait: make total precedence explicit in SPEC.md:
        # 1. SCHEMA_INVALID -> 2. AUTHZ_SCOPE_DENIED -> 3. POLICY_FREEZE_BLOCKED ->
        # 4. IDEMPOTENCY (exact replay returns cached response; mismatched payload raises IDEMPOTENCY_CONFLICT) ->
        # 5. RATE_WINDOW_EXCEEDED -> 6. LIFECYCLE_STATE_INVALID -> 7. INSUFFICIENT_CAPACITY
        idem_slot = (s_tenant, str(idempotency_key))
        p_hash = self._payload_digest(s_id, int(total_units), leg_weights, str(group_key))
        if idem_slot in self._idempotency:
            prev_hash, cached_resp = self._idempotency[idem_slot]
            if prev_hash != p_hash:
                raise _SpecError("IDEMPOTENCY_CONFLICT")
            return copy.deepcopy(cached_resp)

        # Rate window check
        surviving_window = self._check_and_peek_window(s_tenant, int(timestamp))

        # Lifecycle & expiry check
        expiry_ts = ent["created_ts"] + int(self._cfg.window_ttl_sec) * int(self._ir.expiry_multiplier)
        if ent["state"] not in ("OPEN", "RESERVED") or int(timestamp) >= expiry_ts:
            raise _SpecError("LIFECYCLE_STATE_INVALID")

        tot = int(total_units)
        if ent["available_units"] < tot:
            raise _SpecError("INSUFFICIENT_CAPACITY")

        # Exact integer fee calculation
        if self._ir.fee_rounding == "half_up":
            fee = (tot * int(self._cfg.fee_bps) + 5000) // 10000
        else:
            fee = (tot * int(self._cfg.fee_bps)) // 10000
        net = tot - fee

        weights = [int(w) for w in leg_weights]
        w_sum = sum(weights)
        base_legs = [(net * w) // w_sum for w in weights]
        rem = net - sum(base_legs)

        if rem > 0:
            if self._cfg.remainder_mode == "largest_weight":
                # Sort indices by `(-weight, index)` deterministically and distribute +1 to top `rem` legs
                order = sorted(range(len(weights)), key=lambda idx: (-weights[idx], idx))
                for idx in order[:rem]:
                    base_legs[idx] += 1
            else:
                base_legs[0] += rem

        # Per-leg cap check (must abort atomically with zero state mutation if any leg > max_leg_units)
        if any(leg > int(self._cfg.max_leg_units) for leg in base_legs):
            raise _SpecError("INSUFFICIENT_CAPACITY")

        # Commit all mutations atomically
        ent["available_units"] -= tot
        ent["allocated_units"] += net
        ent["fee_units"] += fee
        ent["legs_history"].append(list(base_legs))
        self._allocations.append(
            {
                "alloc_idx": len(self._allocations),
                "tenant_id": s_tenant,
                "entity_id": s_id,
                "group_key": str(group_key),
                "net_units": net,
                "fee_units": fee,
                "legs": list(base_legs),
            }
        )
        surviving_window.append(int(timestamp))
        self._rate_events[s_tenant] = surviving_window
        self._audit_count += 1

        resp = {
            "entity_id": s_id,
            "net_units": net,
            "fee_units": fee,
            "legs": list(base_legs),
            "remaining_units": ent["available_units"],
        }
        self._idempotency[idem_slot] = (p_hash, copy.deepcopy(resp))
        return resp

    def transition_state(
        self,
        caller_tenant: str,
        entity_id: str,
        target_state: str,
        timestamp: int,
        region: str,
        priority: int,
    ) -> Dict[str, Any]:
        valid_targets = ("OPEN", "RESERVED", "COMMITTED", "CANCELLED")
        if not caller_tenant or not entity_id or str(target_state) not in valid_targets:
            raise _SpecError("SCHEMA_INVALID")
        s_id = str(entity_id)
        if s_id not in self._entities:
            raise _SpecError("SCHEMA_INVALID")
        ent = self._entities[s_id]
        if ent["tenant_id"] != str(caller_tenant):
            raise _SpecError("AUTHZ_SCOPE_DENIED")
        self._check_freeze(region, priority)

        cur = ent["state"]
        tgt = str(target_state)
        expiry_ts = ent["created_ts"] + int(self._cfg.window_ttl_sec) * int(self._ir.expiry_multiplier)

        allowed = {
            "OPEN": {"RESERVED", "COMMITTED", "CANCELLED"},
            "RESERVED": {"COMMITTED", "CANCELLED"},
            "COMMITTED": set(),
            "CANCELLED": set(),
        }
        if tgt not in allowed.get(cur, set()):
            raise _SpecError("LIFECYCLE_STATE_INVALID")
        if tgt in ("RESERVED", "COMMITTED") and int(timestamp) >= expiry_ts:
            raise _SpecError("LIFECYCLE_STATE_INVALID")

        ent["state"] = tgt
        self._audit_count += 1
        return {"entity_id": s_id, "state": tgt}

    def search_entities(
        self,
        caller_tenant: str,
        id_prefix: str = "",
        min_available: int = 0,
        sort_by: str = "entity_id",
    ) -> List[Dict[str, Any]]:
        if not caller_tenant or str(sort_by) not in ("entity_id", "available_units"):
            raise _SpecError("SCHEMA_INVALID")
        s_tenant = str(caller_tenant)
        lit_prefix = str(id_prefix)
        floor_u = int(min_available)

        matched = [
            {
                "entity_id": e["entity_id"],
                "state": e["state"],
                "available_units": e["available_units"],
                "allocated_units": e["allocated_units"],
            }
            for e in self._entities.values()
            if e["tenant_id"] == s_tenant and e["entity_id"].startswith(lit_prefix) and e["available_units"] >= floor_u
        ]
        if sort_by == "available_units":
            matched.sort(key=lambda r: (r["available_units"], r["entity_id"]))
        else:
            matched.sort(key=lambda r: r["entity_id"])
        return matched

    def reconcile_groups(
        self,
        caller_tenant: str,
        group_keys: Sequence[str],
    ) -> Dict[str, int]:
        if not caller_tenant or not isinstance(group_keys, (list, tuple)):
            raise _SpecError("SCHEMA_INVALID")
        s_tenant = str(caller_tenant)
        totals: Dict[str, int] = {}
        for a in self._allocations:
            if a["tenant_id"] == s_tenant:
                gk = a["group_key"]
                totals[gk] = totals.get(gk, 0) + int(a["net_units"])
        return {str(gk): totals.get(str(gk), 0) for gk in sorted({str(x) for x in group_keys})}

    def export_public_state(self) -> Dict[str, Any]:
        entities_out = {}
        for k in sorted(self._entities.keys()):
            e = self._entities[k]
            entities_out[k] = {
                "tenant_id": e["tenant_id"],
                "state": e["state"],
                "available_units": e["available_units"],
                "allocated_units": e["allocated_units"],
                "fee_units": e["fee_units"],
                "legs_count": len(e["legs_history"]),
                "legs_total": sum(sum(l) for l in e["legs_history"]),
            }
        return {
            "entities": entities_out,
            "total_allocations": len(self._allocations),
            "audit_count": self._audit_count,
        }


def evaluate_scenarios_on_spec(ir: ContractIR, scenarios: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Evaluate scenarios directly on `FunctionalSpecInstance` (handling domain-mapped method names)."""
    rev_method_map = {v: k for k, v in ir.method_map.items()}
    results: List[Dict[str, Any]] = []

    for sc in scenarios:
        inst_cfgs = sc.get("instance_configs")
        instances: Dict[str, FunctionalSpecInstance] = {}
        if inst_cfgs:
            for inst_id, cdict in sorted(inst_cfgs.items()):
                merged = dict(ir.nominal_config.to_dict())
                merged.update(cdict)
                instances[inst_id] = FunctionalSpecInstance(ir, ContractConfigSpec(**merged))
        else:
            merged = dict(ir.nominal_config.to_dict())
            merged.update(sc.get("config") or {})
            instances["default"] = FunctionalSpecInstance(ir, ContractConfigSpec(**merged))

        step_obs: List[Dict[str, Any]] = []
        for step in sc["steps"]:
            inst = instances[step.get("instance", "default")]
            raw_m = step["method"]
            canon_m = rev_method_map.get(raw_m, raw_m)
            fn = getattr(inst, canon_m)
            args = step.get("args") or []
            kwargs = step.get("kwargs") or {}
            try:
                ret = fn(*args, **kwargs)
                step_obs.append({"status": "ok", "return": ret, "error_code": None})
            except _SpecError as exc:
                step_obs.append({"status": "error", "return": None, "error_code": exc.error_code})

        final_states = {iid: inst.export_public_state() for iid, inst in sorted(instances.items())}
        results.append({"id": sc.get("id", ""), "steps": step_obs, "final_state": final_states})
    return results
