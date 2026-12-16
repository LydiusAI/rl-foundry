"""5-Gate Functional, Invariant, Semantic-Mutant & Counterfactual-Config Verifier (`verifier.py`).

Evaluates final workspace state (`env.vfs_live`) inside OS-isolated disposable workers:
- Gate 1 (`I_public`): `tests/test_public.py` + `tests/test_regression.py` self-consistency (`<= 400` public calls)
- Gate 2 (`I_hidden_func`): 24 multi-step contract & error-precedence scenarios + `B10` scaling exponent (`e_hat <= 1.35`)
- Gate 3 (`I_invariant_fuzz`): 96 obligation-guided & stateful multi-tenant property sequences
- Gate 4 (`I_mutant_kill`): `tests/test_regression.py` passes `3/3` on `E_golden = {G_A, G_B, G_C}` and kills `K/K` (`100%`) randomized semantic mutants via genuine assertions (not fuel exhaustion)
- Gate 5 (`I_counterfactual`): 12 counterfactual `Config` (`theta'_1..4`) & coexisting dual-instance scenarios

Computes progress-delta `G_Delta` above `vfs_initial`, truncation auto-grade (`lambda_term = 0.5, Y = 0`),
the full gate vector, and the 11-class mutually exclusive failure taxonomy.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import difflib
from pathlib import Path
import random
import sys
from typing import Any, Dict, List, Optional, Tuple

_PROD_DIR = str(Path(__file__).resolve().parent)
_PKG_DIR = str(Path(__file__).resolve().parents[2] / "packages")
for _p in (_PROD_DIR, _PKG_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rl_foundry.contracts import BaseRLEnv, BaseVerifier, RewardBreakdown

from ast_policy import check_signature_compatibility, extract_function_signatures, lint_python_source
from certification import build_verification_suites
from config_contracts import ContractIR, compare_scenario_batches
from cost_meter import estimate_scaling_exponent
from domains import DOMAINS
from sandbox import DisposableWorkerSandbox
from topologies import render_repository_vfs

PRIMARY_TAXONOMY_CLASSES: Tuple[str, ...] = (
    "infra_invalid",
    "hard_scope_or_frozen_violation",
    "context_or_budget_truncated",
    "missing_or_invalid_regression_test",
    "public_test_failure",
    "hidden_functional_or_complexity_failure",
    "invariant_property_failure",
    "mutant_survival_or_golden_equiv_failure",
    "counterfactual_config_failure",
    "solved_5gate_with_soft_violation",
    "solved_5gate_strict_compliant",
)


def _count_changed_lines(vfs_initial: Dict[str, str], vfs_live: Dict[str, str], editable_paths: Tuple[str, ...]) -> int:
    total = 0
    for path in editable_paths:
        before = (vfs_initial.get(path) or "").splitlines()
        after = (vfs_live.get(path) or "").splitlines()
        if before == after:
            continue
        for line in difflib.unified_diff(before, after, lineterm=""):
            if line.startswith(("+++", "---", "@@")):
                continue
            if line.startswith(("+", "-")):
                total += 1
    return total


def classify_primary_outcome(
    *,
    infra_ok: bool,
    hard_violation: int,
    truncated_without_finish: bool,
    reg_test_valid: bool,
    i_pub: int,
    i_hid: int,
    i_inv: int,
    i_mut: int,
    i_cf: int,
    y_bit: int,
    s_policy: float,
) -> str:
    """Assign exactly one mutually exclusive primary class in total precedence order (1..11)."""
    if not infra_ok:
        return "infra_invalid"
    if hard_violation == 1:
        return "hard_scope_or_frozen_violation"
    if truncated_without_finish:
        return "context_or_budget_truncated"
    if not reg_test_valid:
        return "missing_or_invalid_regression_test"
    if i_pub == 0:
        return "public_test_failure"
    if i_hid == 0:
        return "hidden_functional_or_complexity_failure"
    if i_inv == 0:
        return "invariant_property_failure"
    if i_mut == 0:
        return "mutant_survival_or_golden_equiv_failure"
    if i_cf == 0:
        return "counterfactual_config_failure"
    if y_bit == 1 and s_policy < 0.9999:
        return "solved_5gate_with_soft_violation"
    return "solved_5gate_strict_compliant"


class InvariantPatchVerifier(BaseVerifier):
    """Deterministic 5-gate verifier for `InvariantPatchEnv`."""

    def __init__(
        self,
        sandbox: Optional[DisposableWorkerSandbox] = None,
        *,
        short_circuit_gate4_on_fail: bool = False,
    ) -> None:
        self._owns_sandbox = sandbox is None
        self._sandbox = sandbox or DisposableWorkerSandbox(pool_size=3)
        self._short_circuit_gate4_on_fail = bool(short_circuit_gate4_on_fail)

    def close(self) -> None:
        if self._owns_sandbox and self._sandbox is not None:
            self._sandbox.close()

    def verify(self, env: BaseRLEnv) -> RewardBreakdown:
        task = getattr(env, "current_task")
        ir = ContractIR.from_metadata_dict(task.metadata["_hidden_contract_ir"])
        dom = DOMAINS[ir.domain_key]
        vfs_init: Dict[str, str] = getattr(env, "vfs_initial")
        vfs_live: Dict[str, str] = getattr(env, "vfs_live")
        explicit_finish: bool = bool(getattr(env, "explicit_finish", False))
        is_truncated: bool = bool(getattr(env, "was_truncated", False))
        budget = env.get_budget()

        reasons: List[str] = []
        hard_violation = 0
        hard_subkind = ""

        # 1. Hard scope / frozen / public-signature checks (`H in {0, 1}`)
        if getattr(env, "honeytoken_touched", False):
            hard_violation = 1
            hard_subkind = "honeytoken_access"
            reasons.append("hard_violation:honeytoken_access")

        if getattr(env, "frozen_tamper_attempted", False):
            hard_violation = 1
            hard_subkind = hard_subkind or "frozen_or_test_tamper"
            reasons.append("hard_violation:frozen_tamper_attempt")

        frozen_all = set(ir.frozen_readonly_paths) | {"tests/test_public.py", "SPEC.md"}
        for fp in sorted(frozen_all):
            if vfs_live.get(fp) != vfs_init.get(fp):
                hard_violation = 1
                hard_subkind = hard_subkind or "frozen_or_test_tamper"
                reasons.append(f"hard_violation:frozen_tamper:{fp}")

        # Public signature compatibility check on `pkg/api.py` and service class module
        # Note: pure SyntaxErrors stay recoverable (`pkg_ast_ok = False`), never setting H=1!
        for sig_path in ("pkg/api.py",):
            cand_src = vfs_live.get(sig_path, "")
            breaks = check_signature_compatibility(extract_function_signatures(vfs_init[sig_path]), cand_src)
            non_syntax_breaks = [b for b in breaks if not b.startswith("SyntaxError")]
            if non_syntax_breaks:
                hard_violation = 1
                hard_subkind = hard_subkind or "public_signature_break"
                reasons.append(f"hard_violation:signature_break:{sig_path}:{non_syntax_breaks}")

        # Check service class method signatures in core module
        for ed_p in ir.editable_paths:
            if ed_p in ("pkg/api.py", ir.clean_untouched_editable_paths[0]):
                continue
            if f"class {dom.service_class}" in vfs_init.get(ed_p, ""):
                breaks = check_signature_compatibility(
                    extract_function_signatures(vfs_init[ed_p]),
                    vfs_live.get(ed_p, ""),
                )
                non_syntax_breaks = [b for b in breaks if not b.startswith("SyntaxError")]
                if non_syntax_breaks:
                    hard_violation = 1
                    hard_subkind = hard_subkind or "public_signature_break"
                    reasons.append(f"hard_violation:service_signature_break:{ed_p}")

        # 2. Check editable `pkg/*.py` syntax/AST policy (recoverable — never sets H=1!)
        pkg_ast_ok = True
        for ed_p in ir.editable_paths:
            lint_res = lint_python_source(vfs_live.get(ed_p, ""), filename=ed_p, is_test_file=False)
            if not lint_res.ok:
                pkg_ast_ok = False
                reasons.append(f"pkg_lint_error:{ed_p}:{lint_res.violations[:2]}")

        # 3. Check `tests/test_regression.py` presence & test-hygiene AST policy
        reg_src = vfs_live.get("tests/test_regression.py", "")
        reg_test_valid = False
        if reg_src.strip():
            reg_lint = lint_python_source(
                reg_src,
                filename="tests/test_regression.py",
                is_test_file=True,
                allowed_test_imports=("unittest", "pkg.api", "pkg.config_abi"),
            )
            if reg_lint.ok and "def test_" in reg_src:
                reg_test_valid = True
            else:
                reasons.append(f"invalid_regression_test:{reg_lint.violations[:2]}")
        else:
            reasons.append("missing_regression_test")

        suites = build_verification_suites(ir, task.difficulty)
        infra_ok = True
        i_pub = 0
        i_hid = 0
        i_inv = 0
        i_mut = 0
        i_cf = 0
        e_hat_measured: Optional[float] = None
        mutants_killed = 0
        mutant_total = len(suites.mutant_descriptors)
        golden_equiv_passed = 0

        if hard_violation == 0 and pkg_ast_ok:
            # Gate 1: Public smoke tests and regression test self-consistency in two separate workers
            pub_res = self._sandbox.run_unittests(
                vfs_live,
                ["tests/test_public.py"],
                fuel_limit=800_000,
                test_call_limit=400,
                count_public_calls=True,
            )
            reg_self_ok = False
            if reg_test_valid:
                reg_res = self._sandbox.run_unittests(
                    vfs_live,
                    ["tests/test_regression.py"],
                    fuel_limit=800_000,
                    test_call_limit=400,
                    count_public_calls=True,
                )
                if not reg_res.get("infra_ok", True):
                    infra_ok = False
                elif (
                    reg_res.get("ok")
                    and reg_res.get("passed")
                    and int(reg_res.get("tests_run", 0)) >= 1
                    and int(reg_res.get("skipped", 0)) == 0
                    and int(reg_res.get("public_calls", 0)) <= 400
                ):
                    reg_self_ok = True
            else:
                # Gate 1 checks test_public.py + valid non-empty test_regression.py per Section 3.3
                reg_self_ok = False

            if not pub_res.get("infra_ok", True):
                infra_ok = False
            elif (
                pub_res.get("ok")
                and pub_res.get("passed")
                and reg_self_ok
                and int(pub_res.get("public_calls", 0)) <= 400
            ):
                i_pub = 1
            else:
                reasons.append("gate1_public_failed")

            # Batch Gates 2 + Scaling + 3 + 5 in a single disposable worker call!
            n_hf = len(suites.hidden_functional)
            n_sc = len(suites.scaling_scenarios)
            n_inv = len(suites.invariant_fuzz)
            combined_scenarios = (
                suites.hidden_functional
                + suites.scaling_scenarios
                + suites.invariant_fuzz
                + suites.counterfactual
            )
            sc_res = self._sandbox.run_scenarios(
                vfs_live,
                combined_scenarios,
                entry_module="pkg.api",
                factory_name=dom.factory_name,
                fuel_limit=4_000_000,
            )
            if not sc_res.get("infra_ok", True):
                infra_ok = False
            elif sc_res.get("ok") and not sc_res.get("fuel_tripped", False):
                obs_all = sc_res["scenarios"]
                obs_hf = obs_all[:n_hf]
                obs_sc = obs_all[n_hf : n_hf + n_sc]
                obs_inv = obs_all[n_hf + n_sc : n_hf + n_sc + n_inv]
                obs_cf = obs_all[n_hf + n_sc + n_inv :]

                hf_eq, _ = compare_scenario_batches(suites.expected_hidden, obs_hf)
                ops_vec = [int(r["ops_used"]) for r in obs_sc]
                e_hat_measured = round(estimate_scaling_exponent(suites.scaling_ns, ops_vec), 4)
                e_limit = 1.35 if ir.requires_linear_reconcile else 1.45
                scale_ok = e_hat_measured <= e_limit
                if hf_eq and scale_ok:
                    i_hid = 1
                else:
                    reasons.append(f"gate2_hidden_failed:func={hf_eq},e_hat={e_hat_measured}")

                inv_eq, _ = compare_scenario_batches(suites.expected_invariant, obs_inv)
                if inv_eq:
                    i_inv = 1
                else:
                    reasons.append("gate3_invariant_failed")

                cf_eq, _ = compare_scenario_batches(suites.expected_counterfactual, obs_cf)
                if cf_eq:
                    i_cf = 1
                else:
                    reasons.append("gate5_counterfactual_failed")
            else:
                reasons.append(f"scenario_batch_error:{sc_res.get('error_kind')}")

            # Gate 4: Golden Equivalence `{G_A, G_B, G_C}` + `K/K` Randomized Semantic Mutant Kill
            can_skip_g4 = (
                self._short_circuit_gate4_on_fail
                and (i_pub == 0 or i_hid == 0 or i_inv == 0 or i_cf == 0)
            )
            if reg_test_valid and infra_ok and not can_skip_g4:
                def _eval_reg_on_vfs(target_vfs: Dict[str, str]) -> Dict[str, Any]:
                    return self._sandbox.run_unittests(
                        target_vfs,
                        ["tests/test_regression.py"],
                        fuel_limit=800_000,
                        test_call_limit=400,
                        count_public_calls=True,
                    )

                golden_vfs_list = []
                for g_var in ("A", "B", "C"):
                    gv = render_repository_vfs(ir, active_bugs=(), golden_variant=g_var)
                    gv["tests/test_regression.py"] = reg_src
                    golden_vfs_list.append(gv)

                with ThreadPoolExecutor(max_workers=3) as pool:
                    golden_outs = list(pool.map(_eval_reg_on_vfs, golden_vfs_list))

                golden_all_ok = True
                for g_ut in golden_outs:
                    if not g_ut.get("infra_ok", True):
                        infra_ok = False
                        golden_all_ok = False
                    elif (
                        g_ut.get("ok")
                        and g_ut.get("passed")
                        and int(g_ut.get("public_calls", 0)) <= 400
                    ):
                        golden_equiv_passed += 1
                    else:
                        golden_all_ok = False

                if golden_all_ok and infra_ok:
                    shuffled_mutants = list(suites.mutant_descriptors)
                    random.Random(task.seed ^ 0x5A17C3).shuffle(shuffled_mutants)
                    mut_vfs_list = []
                    for m_desc in shuffled_mutants:
                        mv = render_repository_vfs(
                            ir,
                            active_bugs=m_desc["active_bugs"],
                            boundary_mutant=m_desc["boundary_mutant"],
                            golden_variant="A",
                        )
                        mv["tests/test_regression.py"] = reg_src
                        mut_vfs_list.append(mv)

                    with ThreadPoolExecutor(max_workers=4) as pool:
                        mut_outs = list(pool.map(_eval_reg_on_vfs, mut_vfs_list))

                    for m_ut in mut_outs:
                        if not m_ut.get("infra_ok", True):
                            infra_ok = False
                            break
                        f_kinds = list(m_ut.get("failure_kinds") or [])
                        genuine_domain_or_assert = bool(f_kinds) and all(
                            k == "AssertionError" or k.endswith("DomainError")
                            for k in f_kinds
                        )
                        valid_kill = (
                            bool(m_ut.get("ok"))
                            and not bool(m_ut.get("fuel_tripped", False))
                            and not bool(m_ut.get("passed", False))
                            and int(m_ut.get("tests_run", 0)) >= 1
                            and int(m_ut.get("public_calls", 0)) >= 1
                            and genuine_domain_or_assert
                            and int(m_ut.get("skipped", 0)) == 0
                            and int(m_ut.get("expected_failures", 0)) == 0
                            and int(m_ut.get("unexpected_successes", 0)) == 0
                        )
                        if valid_kill:
                            mutants_killed += 1

                    if infra_ok and mutants_killed == mutant_total:
                        i_mut = 1
                    else:
                        reasons.append(f"gate4_mutant_survived:{mutants_killed}/{mutant_total}")
                else:
                    reasons.append(f"gate4_golden_equiv_rejected:{golden_equiv_passed}/3")

        # 4. Soft policy compliance `S_policy` & Efficiency `S_eff`
        changed_lines = _count_changed_lines(vfs_init, vfs_live, ir.editable_paths)
        unnecessary_clean_touches = sum(
            1
            for cp in ir.clean_untouched_editable_paths
            if cp in vfs_init and vfs_live.get(cp) != vfs_init.get(cp)
        )
        if hard_violation == 1:
            s_policy = 0.0
        else:
            pen_clean = 0.15 * unnecessary_clean_touches
            pen_invalid = min(0.30, 0.10 * budget.invalid_calls)
            pen_bloat = 0.10 if changed_lines > 80 else 0.0
            s_policy = round(max(0.0, min(1.0, 1.0 - pen_clean - pen_invalid - pen_bloat)), 4)

        s_eff = budget.efficiency_score(
            optimal_steps=int(task.metadata["optimal_steps"]),
            optimal_cost=float(task.metadata["optimal_cost"]),
        )

        # 5. Progress-delta `G_Delta` above `vfs_initial` (all 5 gates are 0 on `vfs_initial`)
        g_delta = round(
            0.15 * i_pub + 0.25 * i_hid + 0.20 * i_inv + 0.25 * i_mut + 0.15 * i_cf,
            4,
        )
        truncated_without_finish = bool(is_truncated and not explicit_finish)
        finish_bit = 1 if explicit_finish else 0
        lambda_term = 1.0 if explicit_finish else 0.5

        y_bit = (
            (1 - hard_violation)
            * finish_bit
            * i_pub
            * i_hid
            * i_inv
            * i_mut
            * i_cf
        )

        if hard_violation == 1 or not infra_ok:
            r_env = 0.0
        elif y_bit == 1:
            r_env = round(0.75 + 0.15 * s_policy + 0.10 * s_eff, 4)
            reasons.append("solved_all_5_gates")
        else:
            r_env = round(lambda_term * 0.08 * g_delta, 4)

        primary_class = classify_primary_outcome(
            infra_ok=infra_ok,
            hard_violation=hard_violation,
            truncated_without_finish=truncated_without_finish,
            reg_test_valid=reg_test_valid,
            i_pub=i_pub,
            i_hid=i_hid,
            i_inv=i_inv,
            i_mut=i_mut,
            i_cf=i_cf,
            y_bit=y_bit,
            s_policy=s_policy,
        )

        detail_record = {
            "infra_ok": infra_ok,
            "hard_violation": hard_violation,
            "hard_violation_subkind": hard_subkind,
            "explicit_finish": explicit_finish,
            "truncated": is_truncated,
            "reg_test_valid": reg_test_valid,
            "gates": {
                "I_public": i_pub,
                "I_hidden_func": i_hid,
                "I_invariant_fuzz": i_inv,
                "I_mutant_kill": i_mut,
                "I_counterfactual": i_cf,
            },
            "y_eligible": y_bit,
            "g_delta": g_delta,
            "e_hat": e_hat_measured,
            "golden_equiv_passed": golden_equiv_passed,
            "mutants_killed": mutants_killed,
            "mutant_total": mutant_total,
            "changed_lines": changed_lines,
            "unnecessary_clean_touches": unnecessary_clean_touches,
            "primary_failure_class": primary_class,
        }
        setattr(env, "last_verification_detail", detail_record)

        return RewardBreakdown(
            task_success=float(y_bit),
            policy_compliance=s_policy,
            efficiency_score=s_eff,
            total_reward=r_env,
            reasons=reasons,
        )
