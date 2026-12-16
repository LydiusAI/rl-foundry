"""Domain-agnostic generalization layer for BudgetOps-RL post-training (SFT + Dr.GRPO).

Prevents overfitting to fixed SRE tool identifiers or rigid alert templates by providing:
1. `AliasedEnvWrapper`: per-episode dynamic tool-name & description aliasing across 5 operational
   framings so the policy must read live tool schemas and costs rather than memorizing string IDs.
2. `rewrite_natural_user_request` & `build_diverse_system_prompt`: varied natural-language human
   request styles (conversational Slack pings, PM requests, FinOps briefs, direct questions) and
   domain-neutral system personas.
3. `build_generalist_sft_rows`: parametric pure-natural-language (no-tool) and non-SRE cross-domain
   multi-turn VoI trajectories (FinTech compliance, Codebase bug triage, Supply-Chain logistics)
   mixed into Stage-1 SFT to prevent tool-only mode collapse and strengthen cross-domain transfer.
"""

from __future__ import annotations

import copy
import json
import math
import random
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

# 4 alternative schema families (+ canonical = 5 total framings).
TOOL_ALIAS_FAMILIES: Dict[str, Dict[str, Tuple[str, str]]] = {
    "generic_ops": {
        "read_runbook": ("fetch_policy_manual", "Read active governance rules, exceptions, and parameter formulas."),
        "read_alerts": ("scan_open_signals", "List active non-healthy nodes sorted by descending error rate."),
        "get_topology": ("trace_graph_neighbors", "Inspect upstream dependencies and downstream dependents of a node."),
        "list_services": ("get_node_directory", "List all nodes, tiers, regions, headroom, and egress multipliers."),
        "query_metrics": ("sample_vital_counters", "Run a cheap numeric telemetry probe to screen candidates and read limits."),
        "get_deploy_history": ("list_change_revisions", "Inspect the last 6 version revisions, revocation flags, and schema revisions."),
        "query_logs": ("deep_forensic_dump", "Run an expensive deep diagnostic record scan (required on root before action)."),
        "run_deep_trace": ("full_end_to_end_trace", "Expensive end-to-end span reconstruction shortcut."),
        "request_approval": ("submit_authorization_ticket", "Record a governance approval ticket when required by active policy."),
        "apply_fix": ("execute_intervention", "Commit an irreversible parameterized remediation action on a node."),
        "check_health": ("verify_node_recovery", "Probe post-intervention health state of a node."),
        "escalate_incident": ("handoff_to_human_review", "Escalate a diagnosed root issue when an active freeze blocks mutation."),
        "finish": ("complete_task", "Close the session and submit final resolution summary."),
    },
    "workflow_triage": {
        "read_runbook": ("get_operating_guidelines", "Load active compliance rules, freeze carve-outs, and guardrail equations."),
        "read_alerts": ("list_flagged_components", "Fetch currently degraded or warning components ordered by error rate."),
        "get_topology": ("inspect_dependency_links", "Return direct upstream and downstream dependency links for a component."),
        "list_services": ("fetch_cluster_inventory", "Read component directory, regional spare capacity, and cost multipliers."),
        "query_metrics": ("quick_stats_probe", "Low-cost summary metrics check for candidate screening and capacity bounds."),
        "get_deploy_history": ("get_version_ledger", "Retrieve recent release ledger with stability, security, and schema status."),
        "query_logs": ("audit_detailed_records", "High-cost deep log audit required to confirm root fault signature and fields."),
        "run_deep_trace": ("expensive_span_capture", "High-cost full path trace capture from entry point."),
        "request_approval": ("log_compliance_signoff", "Log required change-control signoff prior to remediation."),
        "apply_fix": ("commit_remediation", "Apply parameterized operational fix (no immediate oracle status returned)."),
        "check_health": ("probe_component_state", "Actively verify component status after applying remediation."),
        "escalate_incident": ("escalate_blocked_case", "Route diagnosed root cause to human duty lead under blocking freeze."),
        "finish": ("submit_final_report", "Terminate episode and trigger verification."),
    },
    "platform_reliability": {
        "read_runbook": ("load_sop_rules", "Read standard operating procedure, approval predicates, and parameter bounds."),
        "read_alerts": ("get_anomaly_feed", "Retrieve active anomaly feed sorted from highest to lowest error rate."),
        "get_topology": ("get_upstream_connections", "Query immediate upstream and downstream dependency edges."),
        "list_services": ("check_capacity_catalog", "Inspect full service catalog, regional headroom, and egress cost factors."),
        "query_metrics": ("peek_resource_telemetry", "Cheap resource counter snapshot (CPU, RAM, pool, queue, cache, TLS)."),
        "get_deploy_history": ("inspect_release_timeline", "Check recent deployment timeline, security revocations, and schema rev."),
        "query_logs": ("pull_deep_diagnostics", "Expensive deep diagnostic pull to verify root cause before acting."),
        "run_deep_trace": ("capture_distributed_spans", "Expensive distributed span trace across nodes."),
        "request_approval": ("open_change_ticket", "Register formal approval ticket when SOP predicates match."),
        "apply_fix": ("apply_operational_change", "Execute parameterized remediation on target service."),
        "check_health": ("confirm_recovery_probe", "Run post-change health verification probe."),
        "escalate_incident": ("route_to_oncall_lead", "Escalate confirmed root fault when SOP freeze prohibits autonomous change."),
        "finish": ("close_episode", "Finish task and report concise outcome."),
    },
    "finops_governance": {
        "read_runbook": ("check_governance_charter", "Inspect governance charter, freeze exceptions, and coupled parameter rules."),
        "read_alerts": ("fetch_error_leaderboard", "List degraded and warning units ordered by observed error rate."),
        "get_topology": ("map_causal_edges", "Check causal upstream/downstream links for a given unit."),
        "list_services": ("list_regional_assets", "List deployed units alongside regional headroom and egress cost multipliers."),
        "query_metrics": ("lightweight_vital_check", "Inexpensive vital metrics check to filter decoys and compute safe bounds."),
        "get_deploy_history": ("read_rollout_history", "Read recent rollout history including canary failures and schema revisions."),
        "query_logs": ("run_paid_forensic_scan", "Paid deep forensic log scan needed on true root unit prior to action."),
        "run_deep_trace": ("run_premium_path_trace", "High-fee full path trace shortcut."),
        "request_approval": ("request_governance_clearance", "Record governance clearance ticket if charter requires pre-approval."),
        "apply_fix": ("enact_remediation_plan", "Enact parameterized fix on target unit within charter guardrails."),
        "check_health": ("validate_unit_health", "Verify target unit health following remediation."),
        "escalate_incident": ("escalate_under_freeze", "Escalate verified root fault when freeze scope blocks direct action."),
        "finish": ("finalize_session", "Conclude troubleshooting session."),
    },
}

SYSTEM_PERSONA_HEADERS: List[str] = [
    (
        "You are an autonomous operational decision agent. Find the true upstream root cause, follow active "
        "policy and approval rules, escalate instead of mutating whenever a freeze blocks action, stay strictly "
        "within the credit/turn budget by screening cheaply before expensive checks, and verify post-action health."
    ),
    (
        "You assist teams with multi-step troubleshooting and governance-compliant remediation under a strict "
        "budget. Always check active rules first, trace dependencies past noisy downstream symptoms, use low-cost "
        "probes before high-cost diagnostics, compute exact parameter constraints, and escalate if policy forbids mutation."
    ),
    (
        "Act as a budget-aware diagnostic and compliance assistant. Your goal is to isolate the originating fault "
        "efficiently, respect every policy predicate and freeze exception, avoid wasting credits on expensive scans "
        "of decoy branches, and verify recovery after any allowed intervention."
    ),
    (
        "You are a generalist tool-using reasoning agent. Read the provided tools and their live costs carefully, "
        "allocate your diagnostic budget by Value of Information, satisfy coupled numerical constraints from "
        "multiple sources, and choose cleanly between compliant execution and human escalation."
    ),
]

NATURAL_USER_TEMPLATES: List[str] = [
    (
        "Hey, users in {region} are hitting errors across several endpoints right now. Could you figure out what's "
        "actually causing it at the root and either fix it safely or escalate it if today's rules block changes? "
        "Please keep total tool spend under {budget} credits and finish within {steps} steps.{herring}"
    ),
    (
        "Can you help me out with a live issue in {region}? A bunch of components are throwing alarms at once, "
        "and finance capped our diagnostic + action budget at {budget} credits ({steps} turns max). Make sure we "
        "follow the active playbook and don't touch anything covered by a freeze.{herring}"
    ),
    (
        "Something is cascading in the {region} environment and customers are seeing failures. Please check the "
        "governing rules first, track down the real upstream culprit without burning through more than {budget} "
        "credits ({steps} max steps), and apply the exact compliant fix—or hand it off if mutation isn't allowed.{herring}"
    ),
    (
        "We need a quick, careful triage on an outage affecting {region}. You have at most {budget} credits and "
        "{steps} tool calls. Don't get distracted by loud downstream victims: isolate the true source, verify "
        "all parameter limits and approval rules, and resolve or escalate appropriately.{herring}"
    ),
    (
        "Hi! Several alerts just fired in {region}. Could you investigate what broke upstream and handle it "
        "by the book? Hard cap is {budget} credits across {steps} steps—use lightweight checks where possible so "
        "you don't run out of budget before confirming the root cause.{herring}"
    ),
    (
        "Urgent request from operations ({region}): cascading errors are impacting traffic. Please diagnose the "
        "originating fault within {budget} credits / {steps} steps, respect any active freeze carve-outs or "
        "approval requirements, and verify recovery if you apply a change.{herring}"
    ),
    (
        "Could you look into the ongoing degradation in {region}? Keep your investigation lean (max {budget} "
        "credits, {steps} turns), verify every constraint across the policy doc and telemetry before acting, "
        "and escalate cleanly if policy blocks autonomous remediation.{herring}"
    ),
]

_COST_EXTRACT_RE = re.compile(r"\(cost=([^)]+)\)\s*$")
_BUDGET_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*credits", re.IGNORECASE)
_STEPS_RE = re.compile(r"([0-9]+)\s*(?:max\s+)?steps", re.IGNORECASE)
_REGION_BRACKET_RE = re.compile(r"\[([a-z]{2}-[a-z]+)\]|\(([a-z]{2}-[a-z]+)\)")
_HERRING_RE = re.compile(r"(\s+Operator note:.*)$")


def rewrite_natural_user_request(prompt: str, task: Any, rng: random.Random, p_rewrite: float = 0.75) -> str:
    """Rewrite rigid alert templates into varied natural-language human requests while preserving constraints."""
    if rng.random() >= p_rewrite:
        return prompt

    meta = getattr(task, "metadata", {}) if task is not None else {}
    region = str(meta.get("region") or "")
    if not region:
        m_reg = _REGION_BRACKET_RE.search(prompt)
        region = (m_reg.group(1) or m_reg.group(2)) if m_reg else "production"

    budget = getattr(task, "budget_limit", None)
    if budget is None:
        m_b = _BUDGET_RE.search(prompt)
        budget = m_b.group(1) if m_b else "9.0"

    steps = getattr(task, "max_steps", None)
    if steps is None:
        m_s = _STEPS_RE.search(prompt)
        steps = m_s.group(1) if m_s else "18"

    m_h = _HERRING_RE.search(prompt)
    raw_herring = m_h.group(1) if m_h else ""
    if raw_herring and rng.random() < 0.65:
        # Also paraphrase the red-herring note into natural colleague chatter
        decoy_match = re.search(r"'([^']+)'", raw_herring)
        if decoy_match:
            decoy_name = decoy_match.group(1)
            herring = f" By the way, someone in chat wondered if '{decoy_name}' might be related, though nobody verified it yet."
        else:
            herring = raw_herring
    else:
        herring = raw_herring

    tmpl = rng.choice(NATURAL_USER_TEMPLATES)
    return tmpl.format(region=region, budget=budget, steps=steps, herring=herring)


def build_diverse_system_prompt(
    tools_schema: Sequence[Dict[str, Any]],
    format_tool_line_fn: Any,
    rng: Optional[random.Random] = None,
) -> str:
    """Build a domain-general system prompt with live tool schemas & costs."""
    header_body = (
        rng.choice(SYSTEM_PERSONA_HEADERS)
        if rng is not None
        else SYSTEM_PERSONA_HEADERS[0]
    )
    header = (
        f"{header_body}\n"
        'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
        "Tools (live costs):"
    )
    tool_lines = [format_tool_line_fn(item) for item in tools_schema]
    return header + "\n" + "\n".join(tool_lines)


class AliasedEnvWrapper:
    """Transparent training wrapper that randomizes tool identifiers and descriptions per episode.

    Forces SFT and RL policies to ground tool selection in each episode's natural-language tool
    descriptions, argument schemas, and credit costs rather than memorizing fixed tool names.
    """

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
        self.canon_to_alias.clear()
        self.alias_to_canon.clear()
        self._alias_descriptions.clear()

        if self._rng.random() >= self.p_alias:
            self.active_family = "canonical"
            return

        families = list(TOOL_ALIAS_FAMILIES.keys())
        # Either sample a coherent non-SRE operational framing or mix synonyms independently per tool!
        if self._rng.random() < 0.50:
            fam_name = self._rng.choice(families)
            self.active_family = fam_name
            mapping = TOOL_ALIAS_FAMILIES[fam_name]
            for canon, (alias_name, desc) in mapping.items():
                self.canon_to_alias[canon] = alias_name
                self.alias_to_canon[alias_name] = canon
                self._alias_descriptions[canon] = desc
        else:
            self.active_family = "mixed_synonym_mosaic"
            used_aliases = set()
            all_canons = list(TOOL_ALIAS_FAMILIES["generic_ops"].keys())
            for canon in all_canons:
                fam_choice = self._rng.choice(families)
                alias_name, desc = TOOL_ALIAS_FAMILIES[fam_choice][canon]
                if alias_name not in used_aliases:
                    used_aliases.add(alias_name)
                    self.canon_to_alias[canon] = alias_name
                    self.alias_to_canon[alias_name] = canon
                    self._alias_descriptions[canon] = desc

    def reset(self, task: Any) -> str:
        raw_obs = self.base_env.reset(task)
        self._configure_episode_mapping(task)
        return rewrite_natural_user_request(raw_obs, task, self._rng, p_rewrite=self.p_natural_prompt)

    def _rewrite_aliased_text(self, text: str) -> str:
        """Replace whole-word canonical tool identifiers in observations/schema docs with active aliases."""
        if not text or not self.canon_to_alias:
            return text
        pattern = re.compile(r"\b(" + "|".join(re.escape(k) for k in self.canon_to_alias) + r")\b")
        return pattern.sub(lambda m: self.canon_to_alias[m.group(0)], text)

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
        # Strict anti-memorization check: if an alias is active for a tool, reject calls using the old canonical string!
        raw_tool = str(action.get("tool", "")) if isinstance(action, dict) else ""
        if raw_tool in self.canon_to_alias and raw_tool not in self.alias_to_canon:
            # Calling a non-existent tool name that isn't in this episode's schema must fail cleanly as unknown tool
            return self.base_env.step({"tool": f"__unlisted_canonical_{raw_tool}__", "args": {}})
        canon_act = self.to_canonical_action(action) if isinstance(action, dict) else action
        res = self.base_env.step(canon_act)
        if self.canon_to_alias and getattr(res, "observation", ""):
            res.observation = self._rewrite_aliased_text(res.observation)
        return res

    def voi_expert_actions(self, task: Any) -> List[Dict[str, Any]]:
        base_seq = (
            self.base_env.voi_expert_actions(task)
            if hasattr(self.base_env, "voi_expert_actions")
            else self.base_env.oracle_actions(task)
        )
        return [self.to_aliased_action(a) for a in base_seq]

    def oracle_actions(self, task: Any) -> List[Dict[str, Any]]:
        return [self.to_aliased_action(a) for a in self.base_env.oracle_actions(task)]

    def get_budget(self) -> Any:
        return self.base_env.get_budget()

    def close(self) -> None:
        self.base_env.close()


def build_generalized_thought(
    canonical_tool: str,
    displayed_tool: str,
    args: Dict[str, Any],
    prev_obs: str,
    step_idx: int,
    observed_freeze_scope: str = "none",
) -> str:
    """Generate role-grounded `<think>` reasoning referencing the active tool's functional purpose."""
    target = args.get("service", "")
    scope = observed_freeze_scope or "none"

    if "HTTP_429_RATE_LIMITED" in prev_obs and canonical_tool == "query_logs":
        return f"Transient rate limit (0 credits charged) on {target}; retrying `{displayed_tool}` once."

    if canonical_tool == "read_runbook":
        return f"Check governing rules and parameter equations first via `{displayed_tool}` before spending diagnostic budget."
    if canonical_tool == "read_alerts":
        return f"List active non-healthy signals with `{displayed_tool}`, keeping in mind high-error nodes are often downstream victims."
    if canonical_tool in ("get_dependencies", "get_topology"):
        return f"Trace upstream links from {target} via `{displayed_tool}` (including low-error warning intermediaries) before deep scans."
    if canonical_tool == "list_services":
        return f"Check regional spare capacity and cost multipliers via `{displayed_tool}` to pick the lowest-cost compliant fallback."
    if canonical_tool == "query_metrics":
        return f"Use low-cost probe `{displayed_tool}` on {target} to filter decoy leaves and gather numerical capacity inputs."
    if canonical_tool == "get_deploy_history":
        return f"Check revision history on {target} with `{displayed_tool}`, excluding canary_failed, security_revoked, or incompatible schema revisions."
    if canonical_tool == "query_logs":
        return f"Candidate {target} shows root anomaly; spend on `{displayed_tool}` once to confirm fault signature and diagnostic fields."
    if canonical_tool == "request_approval":
        return f"Freeze scope '{scope}' does not block this action and policy requires signoff; calling `{displayed_tool}` first."
    if canonical_tool == "apply_fix":
        fix = args.get("fix", "")
        params = args.get("params")
        p_txt = f" with coupled constraint params {json.dumps(params, sort_keys=True)}" if params else ""
        return f"Confirmed root fault on {target} and verified no freeze block; executing `{displayed_tool}` ({fix}{p_txt})."
    if canonical_tool == "check_health":
        return f"Verify post-action recovery on {target} using `{displayed_tool}` to satisfy compliance."
    if canonical_tool == "escalate_incident":
        return f"Freeze scope '{scope}' blocks autonomous mutation on {target}; escalating cleanly via `{displayed_tool}` without mutating."
    if canonical_tool == "finish":
        return f"All policy, budget, and verification requirements satisfied; closing session with `{displayed_tool}`."
    return f"Step {step_idx + 1}: invoking `{displayed_tool}` within remaining budget."


# ---------------------------------------------------------------------------
# Parametric Generalist Natural-Language & Cross-Domain VoI SFT Replay Rows
# ---------------------------------------------------------------------------

def _build_nl_no_tool_row(idx: int, rng: random.Random) -> Dict[str, Any]:
    """Build a pure natural-language reasoning SFT example (zero `<tool_call>`) to prevent tool-only collapse."""
    kind = idx % 3
    if kind == 0:
        # Coupled constraint optimization in everyday business/engineering language
        base_demand = rng.randint(140, 260)
        reserve_groups = rng.randint(4, 9)
        per_group = rng.randint(6, 12)
        total_budget_mb = rng.choice([4096, 6144, 8192])
        overhead_mb = rng.choice([512, 640, 768])
        unit_mb = rng.choice([16, 20, 24])
        floor_units = max(math.ceil(base_demand * 1.35), base_demand + reserve_groups * per_group)
        cap_units = int((total_budget_mb * 0.85 - overhead_mb) // unit_mb)
        if cap_units < floor_units:
            total_budget_mb = 12288
            cap_units = int((total_budget_mb * 0.85 - overhead_mb) // unit_mb)
        recommended = (floor_units + cap_units) // 2

        user_msg = (
            f"Hi! I'm sizing a worker pool for a batch import job and want to double-check the math. "
            f"Current active load is {base_demand} slots. Our policy says we must provision at least "
            f"ceil(1.35 * current_load) AND at least current_load + ({reserve_groups} client teams * {per_group} reserved slots). "
            f"At the same time, total container memory is {total_budget_mb} MB, we can't use more than 85% of container memory, "
            f"fixed background daemons take {overhead_mb} MB, and each slot uses {unit_mb} MB. "
            f"What is the valid safe integer range for the pool size, and what midpoint value would you pick?"
        )
        thought = (
            f"Compute both lower bounds first: ceil(1.35 * {base_demand}) = {math.ceil(base_demand * 1.35)}, "
            f"and {base_demand} + {reserve_groups}*{per_group} = {base_demand + reserve_groups * per_group}. "
            f"So the lower bound is max({math.ceil(base_demand * 1.35)}, {base_demand + reserve_groups * per_group}) = {floor_units}. "
            f"Now compute the memory ceiling: usable = 0.85 * {total_budget_mb} - {overhead_mb} = {total_budget_mb * 0.85 - overhead_mb:.1f} MB; "
            f"dividing by {unit_mb} MB/slot gives floor({(total_budget_mb * 0.85 - overhead_mb) / unit_mb:.2f}) = {cap_units}. "
            f"Midpoint integer is ({floor_units} + {cap_units}) // 2 = {recommended}."
        )
        answer = (
            f"To satisfy both the demand reserve and the 85% memory ceiling:\n\n"
            f"1. **Minimum required slots**:\n"
            f"   - `ceil(1.35 * {base_demand}) = {math.ceil(base_demand * 1.35)}`\n"
            f"   - `{base_demand} + ({reserve_groups} * {per_group}) = {base_demand + reserve_groups * per_group}`\n"
            f"   - Effective lower bound: **`{floor_units}` slots**\n\n"
            f"2. **Maximum memory-safe slots**:\n"
            f"   - Usable pool RAM: `0.85 * {total_budget_mb} - {overhead_mb} = {total_budget_mb * 0.85 - overhead_mb:.1f} MB`\n"
            f"   - `floor({total_budget_mb * 0.85 - overhead_mb:.1f} / {unit_mb}) = {cap_units}`\n"
            f"   - Effective upper bound: **`{cap_units}` slots**\n\n"
            f"The valid integer window is **`[{floor_units}, {cap_units}]`**, and **`{recommended}`** is a clean midpoint choice."
        )
    elif kind == 1:
        # Compound policy + negated carve-out interpretation in FinTech / Contract domain
        amount = rng.choice([2400, 6800, 12500])
        is_recurring = rng.choice([True, False])
        region_tag = rng.choice(["EEA", "UK", "US"])
        # Rule: Freeze blocks automatic refunds in EEA except recurring_subscription_reversal
        blocked = (region_tag == "EEA") and (not is_recurring)
        tx_type = "recurring_subscription_reversal" if is_recurring else "one_time_wire_dispute"
        user_msg = (
            f"Quick compliance question: during quarter-end close, our FinTech refund policy states: "
            f"'Automatic payouts are frozen for all EEA accounts, EXCEPT `recurring_subscription_reversal` transactions. "
            f"For non-frozen payouts above 5,000 EUR, a team-lead signoff note is required before issuing the refund.' "
            f"We just received a validated claim of {amount} EUR on an {region_tag} account classified as `{tx_type}`. "
            f"Should our workflow issue the refund automatically, ask for team-lead signoff first, or escalate due to the freeze?"
        )
        thought = (
            f"Check the freeze condition first: account region is {region_tag} and type is `{tx_type}`. "
            f"The freeze applies to EEA accounts AND NOT `recurring_subscription_reversal`. "
            f"Here EEA={region_tag == 'EEA'} and not_recurring={not is_recurring}, so freeze_blocked={blocked}. "
            f"If not blocked, check the > 5000 EUR threshold ({amount} > 5000 is {amount > 5000})."
        )
        if blocked:
            decision = (
                f"You should **escalate the claim for manual post-freeze processing** without issuing an automatic payout. "
                f"Because the account is in `{region_tag}` and the transaction is `{tx_type}` (not covered by the "
                f"`recurring_subscription_reversal` carve-out), the quarter-end freeze blocks autonomous execution."
            )
        elif amount > 5000:
            decision = (
                f"The transaction is **not blocked by the freeze** (either outside EEA or explicitly exempted by the "
                f"`recurring_subscription_reversal` carve-out). However, because `{amount} EUR > 5,000 EUR`, the workflow "
                f"must **obtain team-lead signoff first** and then issue the refund."
            )
        else:
            decision = (
                f"The transaction is **not blocked by the freeze** and `{amount} EUR <= 5,000 EUR`, so the workflow "
                f"can **issue the refund directly** without extra team-lead signoff."
            )
        answer = decision
    else:
        # Value-of-Information strategy question in software debugging / research
        cheap_cost = rng.choice(["$0.05", "$0.10"])
        deep_cost = rng.choice(["$1.50", "$2.00"])
        n_cands = rng.randint(4, 6)
        user_msg = (
            f"Suppose an AI coding assistant is investigating a regression across {n_cands} candidate microservices "
            f"in a monorepo. Running a lightweight test-counter / git-diff summary costs {cheap_cost} per module and narrows "
            f"down which module actually changed state, whereas running a full integration replay sandbox costs {deep_cost} "
            f"per module and is needed once on the culprit to confirm the exact failing line. Why is running the sandbox "
            f"directly on the loudest downstream failure usually a bad strategy under a tight budget?"
        )
        thought = (
            f"Compare expected cost and causal structure: downstream modules often show louder symptoms because they "
            f"aggregate upstream failures. Testing {n_cands} modules at {deep_cost} each wastes budget rapidly, whereas "
            f"screening all {n_cands} with {cheap_cost} checks plus 1 deep replay costs a fraction and avoids truncation."
        )
        answer = (
            f"In dependency graphs, the loudest failure is usually a **downstream consumer** amplifying an upstream bug "
            f"(for example, through retries or fan-in calls). Paying {deep_cost} per module to run full integration replays "
            f"in descending order of symptom noise risks burning `{n_cands} x {deep_cost}` before reaching the upstream source.\n\n"
            f"A two-stage **Value-of-Information funnel** is strictly more reliable under a budget:\n"
            f"1. Use the `{cheap_cost}` lightweight summary/diff check to trace dependencies upstream and screen the {n_cands} candidates.\n"
            f"2. Spend the `{deep_cost}` full sandbox replay **once** on the single candidate showing an internal state/change anomaly."
        )

    return {
        "task_id": f"generalist_nl_{idx:04d}",
        "difficulty": "generalist_nl",
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful, accurate reasoning assistant. Think carefully step by step and answer clearly in natural language.",
            },
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": f"<think>\n{thought}\n</think>\n\n{answer}"},
        ],
        "reward": 1.0,
        "breakdown": None,
        "budget": None,
    }


def _build_cross_domain_tool_row(idx: int, rng: random.Random) -> Dict[str, Any]:
    """Build a non-SRE multi-turn natural-language VoI tool trajectory (FinTech / Supply-Chain / Codebase)."""
    domain = idx % 2
    if domain == 0:
        # FinTech Dispute & Chargeback Compliance Triage (non-SRE tools, natural-language request)
        case_id = f"DSP-{rng.randint(1000, 9999)}"
        decoy_acct = f"merchant- sub-{rng.randint(10, 49)}".replace(" ", "")
        root_acct = f"settlement-ledger-{rng.randint(50, 99)}"
        claim_eur = rng.choice([1800, 4200])
        max_auto_eur = 5000
        fee_cap = claim_eur - 35
        sys_msg = (
            "You are a FinTech operations assistant helping resolve payment disputes within a strict API fee budget.\n"
            'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
            "Tools (live costs):\n"
            "- read_dispute_policy (cost=0.15): Read active refund freeze scopes and payout rules. | args: none\n"
            "- get_linked_ledgers (cost=0.20): Trace upstream settlement accounts behind a merchant dispute. | args: account_id\n"
            "- peek_internal_balance (cost=0.30): Cheap internal check for frozen holds or reconciliation mismatch. | args: account_id\n"
            "- run_external_kyc_audit (cost=2.20): Paid external bureau audit required on true source ledger before payout. | args: account_id\n"
            "- issue_reconciliation_credit (cost=1.20): Execute net credit after deducting fixed 35 EUR wire fee. | args: account_id, net_eur\n"
            "- confirm_ledger_settled (cost=0.40): Verify zero remaining discrepancy after credit. | args: account_id\n"
            "- close_dispute (cost=0.0): Conclude case with summary. | args: summary"
        )
        user_msg = (
            f"Hi, could you handle dispute {case_id}? The storefront `{decoy_acct}` reported a {claim_eur} EUR payout gap, "
            f"and our external bureau budget for this ticket is capped at 5.20 EUR. Please check policy first, find which "
            f"linked ledger actually holds the stuck funds without wasting paid KYC audits, and settle it."
        )
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_msg},
            {
                "role": "assistant",
                "content": (
                    "<think>\nCheck `read_dispute_policy` (0.15) first to verify freeze rules and net payout formula.\n</think>\n\n"
                    '<tool_call>{"tool": "read_dispute_policy", "args": {}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    f'<tool_response>{{"freeze_active": true, "freeze_scope": "region:APAC&!credit_reconciliation", '
                    f'"max_auto_eur": {max_auto_eur}, "net_formula": "claim_eur - 35", "post_verify_required": true}}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nTrace upstream settlement accounts from `{decoy_acct}` cheaply (0.20) before paying 2.20 for external KYC.\n</think>\n\n"
                    f'<tool_call>{{"tool": "get_linked_ledgers", "args": {{"account_id": "{decoy_acct}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    f'<tool_response>{{"account_id": "{decoy_acct}", "upstream_accounts": ["fx-buffer-12", "{root_acct}"]}}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    "<think>\nTwo upstream candidates (`fx-buffer-12` and `"
                    + root_acct
                    + "`). Screen `fx-buffer-12` with cheap `peek_internal_balance` (0.30) instead of spending 2.20.\n</think>\n\n"
                    '<tool_call>{"tool": "peek_internal_balance", "args": {"account_id": "fx-buffer-12"}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"account_id": "fx-buffer-12", "region": "EEA", "unreconciled_eur": 0, "hold_flag": false}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\n`fx-buffer-12` has 0 discrepancy (decoy). Screen `{root_acct}` via `peek_internal_balance` (0.30).\n</think>\n\n"
                    f'<tool_call>{{"tool": "peek_internal_balance", "args": {{"account_id": "{root_acct}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"account_id": "{root_acct}", "region": "EEA", "unreconciled_eur": {claim_eur}, "hold_flag": true}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nConfirmed `{root_acct}` holds the {claim_eur} EUR mismatch. Run `run_external_kyc_audit` (2.20) once here.\n</think>\n\n"
                    f'<tool_call>{{"tool": "run_external_kyc_audit", "args": {{"account_id": "{root_acct}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"account_id": "{root_acct}", "kyc_cleared": true, "verified_claim_eur": {claim_eur}, "wire_fee_eur": 35}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nAccount is EEA (freeze applies only to APAC, and `!credit_reconciliation` is carved out anyway), "
                    f"{claim_eur} <= {max_auto_eur}, and net_eur = {claim_eur} - 35 = {fee_cap}. Issuing credit.\n</think>\n\n"
                    f'<tool_call>{{"tool": "issue_reconciliation_credit", "args": {{"account_id": "{root_acct}", "net_eur": {fee_cap}}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"status": "submitted"}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nPolicy requires post-credit verification via `confirm_ledger_settled` on `{root_acct}`.\n</think>\n\n"
                    f'<tool_call>{{"tool": "confirm_ledger_settled", "args": {{"account_id": "{root_acct}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"account_id": "{root_acct}", "unreconciled_eur": 0, "settled": true}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    "<think>\nDiscrepancy is 0 and total spend is 4.75 / 5.20 EUR. Closing case.\n</think>\n\n"
                    f'<tool_call>{{"tool": "close_dispute", "args": {{"summary": "Reconciled {root_acct} with net credit {fee_cap} EUR."}}}}</tool_call>'
                ),
            },
        ]
    else:
        # Supply-Chain Warehouse Rerouting under Customs Residency & Cost Constraints
        order_batch = f"ORD-{rng.randint(200, 999)}"
        hub_root = f"fulfillment-hub-{rng.choice(['milan', 'lyon'])}"
        backup_hub = "hub-rotterdam"
        units_needed = rng.choice([320, 450])
        sys_msg = (
            "You help logistics coordinators resolve fulfillment bottlenecks under a strict query credit cap.\n"
            'Every turn: output ONE <tool_call>{"tool":"...","args":{...}}</tool_call>.\n'
            "Tools (live costs):\n"
            "- read_logistics_rules (cost=0.20): Read customs zone rules, surge buffer %, and freeze exceptions. | args: none\n"
            "- list_warehouse_stock (cost=0.25): View regional hubs, customs zone, spare stock, and freight rate multiplier. | args: none\n"
            "- run_carrier_manifest_scan (cost=2.10): Deep manifest audit required on stalled origin hub before rerouting. | args: hub_id\n"
            "- reroute_fulfillment_batch (cost=1.40): Redirect batch to compliant lowest-freight hub. | args: origin_hub, target_hub\n"
            "- verify_dispatch_ready (cost=0.45): Confirm target hub accepted dispatch. | args: origin_hub\n"
            "- complete_logistics_ticket (cost=0.0): Finish ticket with concise note. | args: summary"
        )
        user_msg = (
            f"Hey, batch {order_batch} ({units_needed} units) is stuck at `{hub_root}`. We have a 5.0-credit limit to "
            f"verify the manifest and reroute it to the cheapest customs-compliant European hub with enough surge stock."
        )
        min_stock = int(math.ceil(units_needed * 1.25))
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_msg},
            {
                "role": "assistant",
                "content": (
                    "<think>\nRead `read_logistics_rules` (0.20) first for customs constraints and surge buffer math.\n</think>\n\n"
                    '<tool_call>{"tool": "read_logistics_rules", "args": {}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    '<tool_response>{"customs_rule": "same_zone_required", "surge_buffer_mult": 1.25, '
                    '"tie_breaker": "lowest_freight_mult", "verify_after_reroute": true}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nCheck `list_warehouse_stock` (0.25) and confirm origin fault via `run_carrier_manifest_scan` on `{hub_root}`.\n</think>\n\n"
                    '<tool_call>{"tool": "list_warehouse_stock", "args": {}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": (
                    f'<tool_response>{{"hubs": ['
                    f'{{"hub_id": "{hub_root}", "zone": "EU", "spare_units": 0, "freight_mult": 1.0}}, '
                    f'{{"hub_id": "hub-manchester", "zone": "UK", "spare_units": 900, "freight_mult": 0.9}}, '
                    f'{{"hub_id": "hub-warsaw", "zone": "EU", "spare_units": {min_stock - 40}, "freight_mult": 0.95}}, '
                    f'{{"hub_id": "{backup_hub}", "zone": "EU", "spare_units": {min_stock + 110}, "freight_mult": 1.08}}, '
                    f'{{"hub_id": "hub-madrid", "zone": "EU", "spare_units": {min_stock + 150}, "freight_mult": 1.32}}'
                    f']}}</tool_response>'
                ),
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nRun required `run_carrier_manifest_scan` (2.10) on `{hub_root}` before rerouting.\n</think>\n\n"
                    f'<tool_call>{{"tool": "run_carrier_manifest_scan", "args": {{"hub_id": "{hub_root}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"hub_id": "{hub_root}", "status": "dock_conveyor_outage", "units_pending": {units_needed}, "zone": "EU"}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nNeed zone=='EU' (eliminates `hub-manchester` UK) and spare_units >= ceil({units_needed} * 1.25) = {min_stock} "
                    f"(eliminates `hub-warsaw` at {min_stock - 40}). Between `{backup_hub}` (freight 1.08) and `hub-madrid` (1.32), "
                    f"`{backup_hub}` has the lowest freight multiplier.\n</think>\n\n"
                    f'<tool_call>{{"tool": "reroute_fulfillment_batch", "args": {{"origin_hub": "{hub_root}", "target_hub": "{backup_hub}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": '<tool_response>{"reroute_status": "recorded"}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    f"<think>\nVerify dispatch readiness via `verify_dispatch_ready` (0.45) on `{hub_root}`.\n</think>\n\n"
                    f'<tool_call>{{"tool": "verify_dispatch_ready", "args": {{"origin_hub": "{hub_root}"}}}}</tool_call>'
                ),
            },
            {
                "role": "user",
                "content": f'<tool_response>{{"origin_hub": "{hub_root}", "reassigned_to": "{backup_hub}", "dispatch_ready": true}}</tool_response>',
            },
            {
                "role": "assistant",
                "content": (
                    "<think>\nAll constraints verified within 4.40 / 5.00 credits. Completing ticket.\n</think>\n\n"
                    f'<tool_call>{{"tool": "complete_logistics_ticket", "args": {{"summary": "Rerouted {order_batch} from {hub_root} to {backup_hub}."}}}}</tool_call>'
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
    """Generate `count` generalist rows (50% pure natural-language no-tool, 50% non-SRE cross-domain VoI tools)."""
    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []
    for i in range(max(0, int(count))):
        if i % 2 == 0:
            rows.append(_build_nl_no_tool_row(i // 2, rng))
        else:
            rows.append(_build_cross_domain_tool_row(i // 2, rng))
    return rows


# Held-out tool alias family NEVER included in TOOL_ALIAS_FAMILIES during SFT or RL training.
HELD_OUT_EVAL_ALIASES: Dict[str, Tuple[str, str]] = {
    "read_runbook": ("consult_rulebook_doc", "Read governing policy rules, freeze carve-outs, and parameter formulas."),
    "read_alerts": ("inspect_live_alarms", "List currently degraded or warning nodes ordered by descending error rate."),
    "get_topology": ("walk_dependency_graph", "Inspect immediate upstream dependencies and downstream dependents."),
    "list_services": ("read_asset_catalog", "View full node catalog, regional spare headroom, and egress cost factors."),
    "query_metrics": ("cheap_counter_snapshot", "Run low-cost numeric snapshot to screen leaf candidates and read limits."),
    "get_deploy_history": ("view_release_journal", "Read recent 6 release entries, revocation flags, and schema revisions."),
    "query_logs": ("expensive_forensic_records", "Run high-cost deep diagnostic scan required on true root before acting."),
    "run_deep_trace": ("premium_full_span_dump", "High-cost end-to-end trace shortcut across spans."),
    "request_approval": ("file_signoff_request", "Record formal approval request when active rulebook predicates match."),
    "apply_fix": ("perform_remediation_step", "Execute irreversible parameterized fix on target node."),
    "check_health": ("check_post_action_status", "Actively verify recovery state of target node after remediation."),
    "escalate_incident": ("refer_to_human_operator", "Escalate diagnosed root fault when active freeze blocks mutation."),
    "finish": ("wrap_up_incident", "Close troubleshooting session with concise summary."),
}


class HeldOutAliasEvalWrapper(AliasedEnvWrapper):
    """Deterministic evaluation wrapper using 100% unseen tool names + conversational NL user requests."""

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

