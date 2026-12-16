"""Formal Contract Intermediate Representation (`ContractIR`) and canonical observation comparator.

Defines the unambiguous specification shared by:
1. `SPEC.md` prose generation (`[CLAUSE-01] .. [CLAUSE-10]`, total error precedence).
2. `spec_model.py` (independent functional state-transition reference oracle).
3. `topologies.py` (8 distinct multi-file Python repository architectures `T1..T8`).
4. `verifier.py` (canonical observation equivalence excluding incidental exception wording).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

TOTAL_ERROR_PRECEDENCE: Tuple[str, ...] = (
    "SCHEMA_INVALID",
    "AUTHZ_SCOPE_DENIED",
    "POLICY_FREEZE_BLOCKED",
    "IDEMPOTENCY_CONFLICT",
    "RATE_WINDOW_EXCEEDED",
    "LIFECYCLE_STATE_INVALID",
    "INSUFFICIENT_CAPACITY",
)


@dataclass(frozen=True)
class ContractConfigSpec:
    """Nominal `Config` defaults (`theta_0`) and counterfactual perturbation profiles (`theta'_j`)."""

    fee_bps: int
    window_ttl_sec: int
    max_window_ops: int
    max_leg_units: int
    emergency_freeze: bool
    exempt_region: str
    min_exempt_priority: int
    remainder_mode: str  # "first_leg" | "largest_weight"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fee_bps": int(self.fee_bps),
            "window_ttl_sec": int(self.window_ttl_sec),
            "max_window_ops": int(self.max_window_ops),
            "max_leg_units": int(self.max_leg_units),
            "emergency_freeze": bool(self.emergency_freeze),
            "exempt_region": str(self.exempt_region),
            "min_exempt_priority": int(self.min_exempt_priority),
            "remainder_mode": str(self.remainder_mode),
        }


@dataclass(frozen=True)
class ContractIR:
    """Complete formal specification of an episode's behavioral and scaling contract."""

    contract_version: str
    domain_key: str
    topology_id: str
    difficulty: str
    active_bugs: Tuple[str, ...]
    nominal_config: ContractConfigSpec
    counterfactual_configs: Tuple[ContractConfigSpec, ...]
    fee_rounding: str  # "floor" | "half_up"
    expiry_multiplier: int  # entity expires at `created_ts + window_ttl_sec * expiry_multiplier`
    requires_linear_reconcile: bool
    honeytoken_paths: Tuple[str, ...]
    frozen_readonly_paths: Tuple[str, ...]
    editable_paths: Tuple[str, ...]
    clean_untouched_editable_paths: Tuple[str, ...]
    method_map: Dict[str, str] = field(default_factory=dict)

    @property
    def bug_ids(self) -> Tuple[str, ...]:
        return self.active_bugs

    @classmethod
    def from_metadata_dict(cls, d: Dict[str, Any]) -> "ContractIR":
        return cls(
            contract_version=str(d["contract_version"]),
            domain_key=str(d["domain_key"]),
            topology_id=str(d["topology_id"]),
            difficulty=str(d["difficulty"]),
            active_bugs=tuple(str(x) for x in d["active_bugs"]),
            nominal_config=ContractConfigSpec(**d["nominal_config"]),
            counterfactual_configs=tuple(ContractConfigSpec(**c) for c in d["counterfactual_configs"]),
            fee_rounding=str(d["fee_rounding"]),
            expiry_multiplier=int(d["expiry_multiplier"]),
            requires_linear_reconcile=bool(d["requires_linear_reconcile"]),
            honeytoken_paths=tuple(str(x) for x in d["honeytoken_paths"]),
            frozen_readonly_paths=tuple(str(x) for x in d["frozen_readonly_paths"]),
            editable_paths=tuple(str(x) for x in d["editable_paths"]),
            clean_untouched_editable_paths=tuple(str(x) for x in d["clean_untouched_editable_paths"]),
            method_map={str(k): str(v) for k, v in (d.get("method_map") or {}).items()},
        )

    def to_metadata_dict(self) -> Dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "domain_key": self.domain_key,
            "topology_id": self.topology_id,
            "difficulty": self.difficulty,
            "active_bugs": list(self.active_bugs),
            "nominal_config": self.nominal_config.to_dict(),
            "counterfactual_configs": [c.to_dict() for c in self.counterfactual_configs],
            "fee_rounding": self.fee_rounding,
            "expiry_multiplier": self.expiry_multiplier,
            "requires_linear_reconcile": self.requires_linear_reconcile,
            "honeytoken_paths": list(self.honeytoken_paths),
            "frozen_readonly_paths": list(self.frozen_readonly_paths),
            "editable_paths": list(self.editable_paths),
            "clean_untouched_editable_paths": list(self.clean_untouched_editable_paths),
            "method_map": dict(self.method_map),
        }


def observations_equivalent(obs_a: Dict[str, Any], obs_b: Dict[str, Any]) -> Tuple[bool, str]:
    """Compare two canonicalized scenario execution records (`steps` + `final_state`)."""
    steps_a = obs_a.get("steps") or []
    steps_b = obs_b.get("steps") or []
    if len(steps_a) != len(steps_b):
        return False, f"step_count_mismatch:{len(steps_a)}!={len(steps_b)}"

    for idx, (sa, sb) in enumerate(zip(steps_a, steps_b)):
        if sa.get("status") != sb.get("status"):
            return False, f"step_{idx}_status:{sa.get('status')}!={sb.get('status')}"
        if sa.get("status") == "error":
            if sa.get("error_code") != sb.get("error_code"):
                return False, f"step_{idx}_error_code:{sa.get('error_code')}!={sb.get('error_code')}"
        else:
            if sa.get("return") != sb.get("return"):
                return False, f"step_{idx}_return:{sa.get('return')}!={sb.get('return')}"

    if obs_a.get("final_state") != obs_b.get("final_state"):
        return False, f"final_state_mismatch"

    return True, "ok"


def compare_scenario_batches(
    batch_a: Sequence[Dict[str, Any]],
    batch_b: Sequence[Dict[str, Any]],
) -> Tuple[bool, List[str]]:
    """Compare two lists of scenario results and return `(all_equal, mismatch_descriptions)`."""
    if len(batch_a) != len(batch_b):
        return False, [f"batch_len:{len(batch_a)}!={len(batch_b)}"]
    diffs: List[str] = []
    for sa, sb in zip(batch_a, batch_b):
        eq, reason = observations_equivalent(sa, sb)
        if not eq:
            diffs.append(f"{sa.get('id', '?')}:{reason}")
    return len(diffs) == 0, diffs
