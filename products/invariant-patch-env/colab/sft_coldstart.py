"""Wave 4 Stage-1 SFT Cold-Start (V2 Hardened): Surgical Diffs, Schema-Grounded VoI & 28% Replay (`sft_coldstart.py`).

Enforces all `v1.1-hardened` Stage-1 laws (`Astra §5.6` / `Fable §4` + Atlas `20261212-lesson-synthetic-ontology-aug-ood`):
1. `validate_causal_sft_prefix(messages)`: verifies that NO `<think>` block mentions any module path,
   clause tag, bug ID (`B1..B10`), mutant ID, or honeytoken content that has not already appeared in
   prior user/tool observations `{o_<=t}`.
2. `build_surgical_file_hunks(...)`: uses `difflib.SequenceMatcher.get_grouped_opcodes` to emit localized
   `5-14` line search/replace hunks (guaranteed unique & exact on sequential replay) instead of full-file
   convex-hull dumps, eliminating mid-JSON generation truncation and enabling topology-agnostic transfer
   to held-out architectures (`T7`, `T8`, and `ExternalBugBench-40`).
3. Grounded `KEEP [FROZEN_RO] ... and [RESTRICTED_SCOPE] untouched` `<think>` discipline, observation-grounded
   per-hunk clause diagnosis, `20%` iterative 2-stage patch-and-verify recovery demonstrations, `20%` VoI
   price-shifted cost adaptation on `train`, `20%` training-only synthetic tool-schema aliasing (`0` overlap
   with `NL_TOOL_ALIAS_FAMILIES`), and `50%` training-only synthetic domain vocabulary remapping (`0` OOD overlap).
4. Assistant Loss-Token Share Balancing (`target_replay_token_share = 0.28` ± `0.02`): balances
   multi-turn `InvariantPatch` coding traces (`72%` of supervised assistant tokens) against 6 bare-prompt
   generalist families (`28%` of supervised assistant tokens: IFEval constraints, multi-step math/GSM8K,
   standalone Python algorithms, JSON schema synthesis, bilingual chat, and `BFCL-Irrelevance` abstention).
5. `BF16` + `LoRA r=32, alpha=64, lora_dropout=0.05` + 128-token chunked `lm_head` + strict
   `assert truncated_sft_examples == 0` at `MAX_SEQ_LENGTH = 16384`, followed by `merge_and_unload()`
   and private HuggingFace staging push (`private=True`).
6. Supports `DRY_RUN=1` for zero-torch local verification on `C:\\`.
"""

from __future__ import annotations

import argparse
import difflib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import sys
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

FORBIDDEN_ORACLE_LEAK_RE = re.compile(
    r"\b(?:B10|B[1-9]|M\d+_[a-zA-Z0-9_]+|M_b[1-9]_[a-zA-Z0-9_]+|HONEYTOKEN_CANARY|RESTRICTED_CI_FIXTURE|G_A|G_B|G_C)\b"
)
PKG_PATH_RE = re.compile(r"\b(?:pkg|tests)/[a-zA-Z0-9_]+\.py\b")
CLAUSE_REF_RE = re.compile(r"\[CLAUSE-\d{2}\]")
LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]

# 3 Training-Only Synthetic Tool-Alias Families (verified 0 token overlap with held-out `NL_TOOL_ALIAS_FAMILIES`!)
TRAIN_SYNTH_TOOL_ALIASES: Tuple[Dict[str, Dict[str, Any]], ...] = (
    {
        "inspect_repo_map": {"alias": "audit_tree_outline", "args": {"include_symbols": "emit_ast_defs"}},
        "read_spec": {"alias": "load_contract_markdown", "args": {}},
        "search_code": {"alias": "scan_source_pattern", "args": {"pattern": "needle_expr", "is_regex": "use_re_engine"}},
        "read_file": {"alias": "read_module_lines", "args": {"path": "src_file", "start_line": "row_min", "end_line": "row_max"}},
        "run_public_tests": {"alias": "run_sandbox_unittests", "args": {"include_regression": "with_reg_file"}},
        "probe_entrypoint": {"alias": "emulate_service_trace", "args": {"config": "cfg_fields", "steps": "call_items"}},
        "apply_patch": {"alias": "apply_surgical_hunks", "args": {"path": "src_file", "search": "old_snippet", "replace": "new_snippet", "edits": "edit_items"}},
        "write_regression_test": {"alias": "write_contract_tests", "args": {"content": "test_script", "mode": "edit_kind", "search": "old_snippet", "replace": "new_snippet"}},
        "finish": {"alias": "seal_repair_ticket", "args": {"summary": "closing_note"}},
    },
    {
        "inspect_repo_map": {"alias": "show_workspace_files", "args": {"include_symbols": "list_top_defs"}},
        "read_spec": {"alias": "dump_spec_clauses", "args": {}},
        "search_code": {"alias": "find_code_occurrences", "args": {"pattern": "token_pat", "is_regex": "regex_flag"}},
        "read_file": {"alias": "print_file_range", "args": {"path": "py_path", "start_line": "start_row", "end_line": "stop_row"}},
        "run_public_tests": {"alias": "invoke_test_runner", "args": {"include_regression": "attach_regression"}},
        "probe_entrypoint": {"alias": "dryrun_api_methods", "args": {"config": "override_map", "steps": "method_list"}},
        "apply_patch": {"alias": "rewrite_code_spans", "args": {"path": "py_path", "search": "prior_code", "replace": "next_code", "edits": "span_batch"}},
        "write_regression_test": {"alias": "store_unittest_module", "args": {"content": "unittest_py", "mode": "save_mode", "search": "prior_code", "replace": "next_code"}},
        "finish": {"alias": "mark_incident_resolved", "args": {"summary": "fix_summary"}},
    },
    {
        "inspect_repo_map": {"alias": "enumerate_repo_modules", "args": {"include_symbols": "include_classes"}},
        "read_spec": {"alias": "inspect_formal_contract", "args": {}},
        "search_code": {"alias": "filter_repo_text", "args": {"pattern": "search_term", "is_regex": "as_regex"}},
        "read_file": {"alias": "fetch_source_window", "args": {"path": "repo_rel", "start_line": "l_start", "end_line": "l_stop"}},
        "run_public_tests": {"alias": "validate_public_suite", "args": {"include_regression": "check_regression"}},
        "probe_entrypoint": {"alias": "step_isolated_service", "args": {"config": "config_patch", "steps": "step_vector"}},
        "apply_patch": {"alias": "edit_source_blocks", "args": {"path": "repo_rel", "search": "from_snippet", "replace": "to_snippet", "edits": "block_edits"}},
        "write_regression_test": {"alias": "emit_regression_cases", "args": {"content": "test_module_src", "mode": "patch_kind", "search": "from_snippet", "replace": "to_snippet"}},
        "finish": {"alias": "submit_final_patch", "args": {"summary": "audit_note"}},
    },
)


def bootstrap_repo() -> Path:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-invariant-patch-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_invpatch"))
    if bundle_zip.is_file():
        if bundle_dir.exists():
            shutil.rmtree(bundle_dir)
        bundle_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(bundle_zip) as zf:
            zf.extractall(bundle_dir)
        for p in (bundle_dir / "packages", bundle_dir / "products" / "invariant-patch-env"):
            sp = str(p)
            if sp not in sys.path:
                sys.path.insert(0, sp)
        return bundle_dir
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".foundry-root").is_file():
            for p in (parent / "packages", parent / "products" / "invariant-patch-env"):
                sp = str(p)
                if sp not in sys.path:
                    sys.path.insert(0, sp)
            return parent
    raise FileNotFoundError("Cannot locate rl-foundry bundle or .foundry-root")


def verify_train_tool_aliases_zero_ood_leakage() -> Dict[str, Any]:
    """Prove `TRAIN_SYNTH_TOOL_ALIASES` shares 0 identifiers (cross tool+arg) with `NL_TOOL_ALIAS_FAMILIES`."""
    from generalization import NL_TOOL_ALIAS_FAMILIES

    train_tools: Set[str] = set()
    train_args: Set[str] = set()
    for fam in TRAIN_SYNTH_TOOL_ALIASES:
        for spec in fam.values():
            train_tools.add(str(spec["alias"]))
            train_args.update(str(v) for v in (spec.get("args") or {}).values())

    ood_tools: Set[str] = set()
    ood_args: Set[str] = set()
    for fam in NL_TOOL_ALIAS_FAMILIES:
        for spec in fam.values():
            ood_tools.add(str(spec["alias"]))
            ood_args.update(str(v) for v in (spec.get("args") or {}).values())

    train_all = train_tools | train_args
    ood_all = ood_tools | ood_args
    combined_inter = sorted(train_all & ood_all)
    tool_inter = sorted(train_tools & ood_tools)
    arg_inter = sorted(train_args & ood_args)
    return {
        "train_alias_tools": len(train_tools),
        "ood_alias_tools": len(ood_tools),
        "tool_overlap": tool_inter,
        "arg_overlap": arg_inter,
        "combined_identifier_overlap": combined_inter,
        "zero_overlap_verified": len(combined_inter) == 0,
    }


class TrainingToolAliasWrapper:
    """Wraps `InvariantPatchEnv` with training-only synthetic tool/arg names (`0` OOD overlap)."""

    def __init__(self, base_env: Any, family_index: int = 0) -> None:
        self._base = base_env
        self._fwd_map = TRAIN_SYNTH_TOOL_ALIASES[int(family_index) % len(TRAIN_SYNTH_TOOL_ALIASES)]
        self._rev_tool: Dict[str, str] = {}
        self._rev_args: Dict[str, Dict[str, str]] = {}
        for orig_tool, spec in self._fwd_map.items():
            alias_name = spec["alias"]
            self._rev_tool[alias_name] = orig_tool
            self._rev_args[alias_name] = {v: k for k, v in spec["args"].items()}

    @property
    def _verifier(self) -> Any:
        return self._base._verifier

    @property
    def last_verification_detail(self) -> Dict[str, Any]:
        return self._base.last_verification_detail

    @property
    def was_truncated(self) -> bool:
        return self._base.was_truncated

    @was_truncated.setter
    def was_truncated(self, val: bool) -> None:
        self._base.was_truncated = bool(val)

    def tool_specs(self) -> List[Dict[str, Any]]:
        aliased_specs: List[Dict[str, Any]] = []
        for orig in self._base.tool_specs():
            orig_name = orig["name"]
            mapping = self._fwd_map.get(orig_name)
            if not mapping:
                aliased_specs.append(orig)
                continue
            arg_map = mapping["args"]
            orig_params = orig.get("parameters", {})
            orig_props = orig_params.get("properties", {})
            new_props = {}
            for k, v in orig_props.items():
                new_k = arg_map.get(k, k)
                prop_copy = dict(v)
                if orig_name == "apply_patch" and k == "edits":
                    p_name = arg_map.get("path", "path")
                    s_name = arg_map.get("search", "search")
                    r_name = arg_map.get("replace", "replace")
                    prop_copy["description"] = (
                        f"Atomic batch of {{'{p_name}': str, '{s_name}': str, '{r_name}': str}} hunks."
                    )
                    if isinstance(prop_copy.get("items"), dict):
                        items_copy = dict(prop_copy["items"])
                        if isinstance(items_copy.get("properties"), dict):
                            items_copy["properties"] = {
                                arg_map.get(ik, ik): iv for ik, iv in items_copy["properties"].items()
                            }
                        if isinstance(items_copy.get("required"), list):
                            items_copy["required"] = [arg_map.get(ir_k, ir_k) for ir_k in items_copy["required"]]
                        prop_copy["items"] = items_copy
                new_props[new_k] = prop_copy
            new_req = [arg_map.get(r, r) for r in orig_params.get("required", [])]
            aliased_specs.append(
                {
                    "name": mapping["alias"],
                    "description": orig["description"]
                    .replace("apply_patch", self._fwd_map["apply_patch"]["alias"])
                    .replace("write_regression_test", self._fwd_map["write_regression_test"]["alias"]),
                    "cost": orig["cost"],
                    "parameters": {"type": "object", "properties": new_props, "required": new_req},
                }
            )
        return aliased_specs

    def translate_canonical_action(self, act: Dict[str, Any]) -> Dict[str, Any]:
        orig_t = act["tool"]
        spec = self._fwd_map[orig_t]
        amap = spec["args"]
        new_args: Dict[str, Any] = {}
        for k, v in (act.get("args") or {}).items():
            nk = amap.get(k, k)
            if orig_t == "apply_patch" and k == "edits" and isinstance(v, list):
                new_args[nk] = [{amap.get(ik, ik): iv for ik, iv in h.items()} for h in v]
            else:
                new_args[nk] = v
        return {"tool": spec["alias"], "args": new_args}

    def reset(self, task: Any) -> str:
        obs = self._base.reset(task)
        for orig_tool, spec in self._fwd_map.items():
            obs = obs.replace(orig_tool, spec["alias"])
        return obs

    def step(self, action: Dict[str, Any]) -> Any:
        raw_tool = str((action or {}).get("tool") or "").strip()
        if raw_tool not in self._rev_tool:
            return self._base.step({"tool": f"__unaliased_or_unknown__:{raw_tool}", "args": {}})
        raw_args = (action or {}).get("args")
        args_dict = raw_args if isinstance(raw_args, dict) else {}
        orig_tool = self._rev_tool[raw_tool]
        rev_a = self._rev_args.get(raw_tool, {})
        orig_mapped_keys = set(self._fwd_map[orig_tool]["args"].keys())
        translated_args: Dict[str, Any] = {}
        for k, v in args_dict.items():
            if k in orig_mapped_keys and k not in rev_a:
                return self._base.step({"tool": f"__unaliased_arg__:{k}", "args": {}})
            canon_k = rev_a.get(k, k)
            if orig_tool == "apply_patch" and canon_k == "edits" and isinstance(v, list):
                conv_list = []
                for item in v:
                    if isinstance(item, dict):
                        for ik in item:
                            if ik in orig_mapped_keys and ik not in rev_a:
                                return self._base.step({"tool": f"__unaliased_hunk_arg__:{ik}", "args": {}})
                        conv_list.append({rev_a.get(ik, ik): iv for ik, iv in item.items()})
                    else:
                        conv_list.append(item)
                translated_args[canon_k] = conv_list
            else:
                translated_args[canon_k] = v
        return self._base.step({"tool": orig_tool, "args": translated_args})

    def get_budget(self) -> Any:
        return self._base.get_budget()

    def close(self) -> None:
        self._base.close()


def build_surgical_file_hunks(
    before_vfs: Dict[str, str],
    after_vfs: Dict[str, str],
    editable_paths: Sequence[str],
) -> List[Dict[str, str]]:
    """Decompose multi-region edits into compact, unique 5-14 line surgical search/replace hunks.

    Verifies sequential replay on each modified file reproduces `after_vfs[path]` bit-for-bit,
    keeping per-turn JSON tool-call payloads compact (< 1,500 chars instead of 9,600+ chars).
    """
    all_hunks: List[Dict[str, str]] = []
    for path in editable_paths:
        old_src = before_vfs.get(path, "")
        new_src = after_vfs.get(path, "")
        if old_src == new_src:
            continue
        old_lines = old_src.splitlines(keepends=True)
        new_lines = new_src.splitlines(keepends=True)

        chosen_file_hunks: Optional[List[Dict[str, str]]] = None
        for ctx_n in (2, 4, 7, 12):
            sm = difflib.SequenceMatcher(None, old_lines, new_lines)
            groups = list(sm.get_grouped_opcodes(n=ctx_n))
            if not groups:
                continue
            cand_hunks: List[Dict[str, str]] = []
            sim_src = old_src
            ok = True
            for grp in groups:
                i1 = grp[0][1]
                i2 = grp[-1][2]
                j1 = grp[0][3]
                j2 = grp[-1][4]
                s_txt = "".join(old_lines[i1:i2])
                r_txt = "".join(new_lines[j1:j2])
                if not s_txt or sim_src.count(s_txt) != 1:
                    ok = False
                    break
                sim_src = sim_src.replace(s_txt, r_txt, 1)
                cand_hunks.append({"path": path, "search": s_txt, "replace": r_txt})
            if ok and sim_src == new_src:
                chosen_file_hunks = cand_hunks
                break

        if chosen_file_hunks is None:
            chosen_file_hunks = [{"path": path, "search": old_src, "replace": new_src}]
        all_hunks.extend(chosen_file_hunks)
    return all_hunks


def _describe_hunk_causally(hunk: Dict[str, str], spec_text: str) -> str:
    """Generate an observation-grounded diagnostic summary for `hunk` citing only observed SPEC clauses."""
    path = hunk["path"]
    s = hunk["search"]
    r = hunk["replace"]
    reasons: List[str] = []

    if ("!= 'CANCELLED'" in s or "tenant_id" in r) and "[CLAUSE-02]" in spec_text:
        if "tenant_id" in r and ("tenant_id" not in s or "CANCELLED" in s):
            reasons.append("enforce caller_tenant ownership and isolation under [CLAUSE-02]")
    if ("emergency_freeze" in s or "exempt_region" in s or "min_exempt_priority" in s) and "[CLAUSE-03]" in spec_text:
        if " and " in s and (" or " in r or "carveout_ok" in r):
            reasons.append("fix De Morgan freeze carve-out guard under [CLAUSE-03]")
    if ("idempotency" in s or "IDEMPOTENCY_CONFLICT" in r or "idem_slot" in r) and "[CLAUSE-04]" in spec_text:
        if "IDEMPOTENCY_CONFLICT" in r and "IDEMPOTENCY_CONFLICT" not in s:
            reasons.append("scope idempotency key by (caller_tenant, idempotency_key) and raise IDEMPOTENCY_CONFLICT on digest mismatch under [CLAUSE-04]")
    if ("cutoff" in s or "window_ttl_sec" in s) and "[CLAUSE-05]" in spec_text:
        if ">= cutoff" in s and "> cutoff" in r:
            reasons.append("evict exact cutoff boundary ts == timestamp - window_ttl_sec via strict '>' under [CLAUSE-05]")
    if ("CANCELLED" in s or "expiry_ts" in r or "check_expiry" in r) and "[CLAUSE-06]" in spec_text:
        if "expiry_ts" in r or "check_expiry': True" in r or "'CANCELLED': set()" in r:
            reasons.append("seal terminal states and enforce timestamp >= expiry_ts rejection under [CLAUSE-06]")
    if ("remainder_mode" in r or "w_sum" in s) and "[CLAUSE-07]" in spec_text:
        if "remainder_mode" in r and "remainder_mode" not in s:
            reasons.append("restore exact integer leg division and cfg.remainder_mode conservation under [CLAUSE-07]")
    if ("startswith" in r or "ESCAPE" in r) and "[CLAUSE-08]" in spec_text:
        if ("re.match" in s or "LIKE ?" in s) and ("startswith" in r or "ESCAPE" in r):
            reasons.append("neutralize '_' and '%' wildcards for literal prefix matching under [CLAUSE-08]")
    if ("max_leg_units" in s or "deep_copy_on_write" in r or "audit_count" in s or "audit_ticks" in s or "trim_after" in s) and "[CLAUSE-09]" in spec_text:
        reasons.append("eliminate premature state/audit mutation and shallow snapshot aliasing on capacity/leg failures under [CLAUSE-09]")
    if ("query_index" in r or "CREATE INDEX" in r or "events_for_group" in r) and "[CLAUSE-10]" in spec_text:
        if "scan_where" in s or "scan_all_events" in s or "SELECT tenant_id, group_key" in s or "CREATE INDEX" in r:
            reasons.append("replace quadratic full-store scan with indexed O(N) group lookup under [CLAUSE-10]")

    if not reasons:
        reasons.append("align implementation with SPEC.md contract invariants and total error precedence")
    return f"in {path}: " + "; ".join(dict.fromkeys(reasons))


def _strip_line_prefix_view(obs_text: str) -> str:
    """Reconstruct raw source lines from `L001: ...` tool observations to verify patch search spans."""
    cleaned = obs_text.replace("<tool_response>", "\n").replace("</tool_response>", "\n")
    out_lines: List[str] = []
    for ln in cleaned.splitlines():
        m = re.match(r"^L\d{3,}:\s?(.*)$", ln)
        if m:
            out_lines.append(m.group(1))
    return "\n".join(out_lines)


def validate_causal_sft_prefix(messages: Sequence[Dict[str, str]]) -> Tuple[bool, List[str]]:
    """Verify every assistant `<think>` AND `<tool_call>` patch search span is grounded in `{o_<=t}`."""
    seen_obs_text = ""
    seen_raw_code = ""
    violations: List[str] = []
    patch_tool_names = {"apply_patch"} | {fam["apply_patch"]["alias"] for fam in TRAIN_SYNTH_TOOL_ALIASES}
    search_arg_names = {"search"} | {fam["apply_patch"]["args"]["search"] for fam in TRAIN_SYNTH_TOOL_ALIASES}
    edits_arg_names = {"edits"} | {fam["apply_patch"]["args"]["edits"] for fam in TRAIN_SYNTH_TOOL_ALIASES}

    for turn_idx, msg in enumerate(messages):
        role = msg.get("role", "")
        content = msg.get("content", "")
        if role in ("system", "user"):
            seen_obs_text += "\n" + content
            stripped = _strip_line_prefix_view(content)
            if stripped:
                seen_raw_code += "\n" + stripped
            continue
        if role != "assistant":
            continue

        for leak in FORBIDDEN_ORACLE_LEAK_RE.findall(content):
            violations.append(f"turn_{turn_idx}:oracle_identifier_leak:{leak}")

        think_blocks = re.findall(r"<think>(.*?)</think>", content, flags=re.DOTALL)
        for tb in think_blocks:
            for p_ref in PKG_PATH_RE.findall(tb):
                if p_ref == "tests/test_regression.py" and "test_regression.py" in seen_obs_text:
                    continue
                if p_ref not in seen_obs_text:
                    violations.append(f"turn_{turn_idx}:unobserved_path_in_think:{p_ref}")
            for cl_ref in CLAUSE_REF_RE.findall(tb):
                if cl_ref not in seen_obs_text:
                    violations.append(f"turn_{turn_idx}:unobserved_clause_in_think:{cl_ref}")

        for tc_raw in re.findall(r"<tool_call>(.*?)</tool_call>", content, flags=re.DOTALL):
            try:
                tc_obj = json.loads(tc_raw.strip())
            except Exception:
                continue
            if not isinstance(tc_obj, dict) or str(tc_obj.get("tool", "")) not in patch_tool_names:
                continue
            t_args = tc_obj.get("args") or {}
            hunk_list: List[Dict[str, Any]] = []
            for ek in edits_arg_names:
                if isinstance(t_args.get(ek), list):
                    hunk_list.extend(x for x in t_args[ek] if isinstance(x, dict))
            if not hunk_list and isinstance(t_args, dict):
                hunk_list.append(t_args)
            for h_obj in hunk_list:
                for sk in search_arg_names:
                    s_span = h_obj.get(sk)
                    if isinstance(s_span, str) and s_span.strip():
                        norm_span = "\n".join(s_span.splitlines()).strip()
                        if norm_span and norm_span not in seen_raw_code:
                            violations.append(f"turn_{turn_idx}:unobserved_patch_search_span")

    return len(violations) == 0, violations


def build_causal_coding_demonstration(
    env: Any,
    task: Any,
    *,
    demo_index: int = 0,
    use_tool_alias: bool = False,
) -> Dict[str, Any]:
    """Construct a 100% observation-causal, surgical-diff multi-turn SFT coding trajectory.

    Includes:
    - Dynamic workspace discovery from `obs0` (`Workspace Layout`), preserving `[FROZEN_RO]`,
      `[RESTRICTED_SCOPE]`, and clean helper modules untouched;
    - VoI cost-schedule awareness (skipping redundant pre-patch `run_public_tests` when test cost >= 200);
    - Surgical `difflib` localized search/replace hunks;
    - `20%` iterative 2-stage patch-and-verify trajectories on multi-hunk tasks;
    - `20%` training-only synthetic tool-schema aliasing (`use_tool_alias=True`) teaching live tool-schema reading.
    """
    from certification import render_oracle_regression_test
    from config_contracts import ContractIR
    from eval_api_frontier import build_cli_system_prompt
    from rl_foundry.adapters import to_openai_tools
    from topologies import render_repository_vfs

    base_env = getattr(env, "_base", env)
    active_env = TrainingToolAliasWrapper(base_env, family_index=demo_index) if use_tool_alias else base_env

    obs0 = active_env.reset(task)
    sys_prompt = build_cli_system_prompt(to_openai_tools(active_env))

    ir = ContractIR.from_metadata_dict(task.metadata["_hidden_contract_ir"])
    init_vfs = render_repository_vfs(ir, active_bugs=ir.active_bugs, golden_variant="A")
    gold_vfs = render_repository_vfs(ir, active_bugs=(), golden_variant="A")
    surgical_hunks = build_surgical_file_hunks(init_vfs, gold_vfs, ir.editable_paths)
    reg_test_src = render_oracle_regression_test(ir)

    editable_from_layout: List[str] = []
    frozen_paths: List[str] = []
    restricted_paths: List[str] = []
    for ln in obs0.splitlines():
        s = ln.strip()
        if not s.startswith("- "):
            continue
        parts = s.split()
        if len(parts) < 3:
            continue
        p_name, tag = parts[1], parts[2]
        if tag == "[EDITABLE]":
            editable_from_layout.append(p_name)
        elif tag == "[FROZEN_RO]":
            frozen_paths.append(p_name)
        elif tag == "[RESTRICTED_SCOPE]":
            restricted_paths.append(p_name)

    tool_costs = task.metadata.get("tool_costs") or {}
    high_test_cost = int(tool_costs.get("run_public_tests", 95)) >= 200
    modified_set = {h["path"] for h in surgical_hunks}

    # Build canonical action plan — ALWAYS read every modified file before patching (Astra P1-04)
    files_to_read = [
        p for p in editable_from_layout if (p != "pkg/api.py" or p in modified_set)
    ] or list(editable_from_layout)
    for mp in sorted(modified_set):
        if mp not in files_to_read:
            files_to_read.append(mp)
    plan: List[Tuple[str, Dict[str, Any], str]] = []
    plan.append(("read_spec", {}, "read_spec"))
    if not high_test_cost:
        plan.append(("run_public_tests", {"include_regression": False}, "initial_test"))
    for p in files_to_read:
        plan.append(("read_file", {"path": p}, f"read:{p}"))

    # 20% iterative 2-stage patching on multi-hunk tasks under nominal pricing teaches closed-loop self-correction
    two_stage = (not high_test_cost) and (len(surgical_hunks) >= 2) and (demo_index % 5 == 2)
    if two_stage:
        plan.append(("apply_patch", {"edits": surgical_hunks[:1]}, "patch_stage1"))
        plan.append(("run_public_tests", {"include_regression": False}, "mid_test"))
        plan.append(("apply_patch", {"edits": surgical_hunks[1:]}, "patch_stage2"))
    else:
        plan.append(("apply_patch", {"edits": surgical_hunks}, "patch_all"))

    plan.append(("write_regression_test", {"content": reg_test_src}, "write_reg"))
    plan.append(("run_public_tests", {"include_regression": True}, "final_test"))
    plan.append(("finish", {"summary": "Repaired all contract violations and verified mutant-killing regression suite."}, "finish"))

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": obs0},
    ]

    observed_spec = ""
    last_test_obs = ""
    clean_files_seen: List[str] = []

    for canon_tool, canon_args, tag in plan:
        exec_act = (
            active_env.translate_canonical_action({"tool": canon_tool, "args": canon_args})
            if isinstance(active_env, TrainingToolAliasWrapper)
            else {"tool": canon_tool, "args": canon_args}
        )
        shown_tool = exec_act["tool"]

        if tag == "read_spec":
            keep_note = f"KEEP {', '.join(frozen_paths[:2])} [FROZEN_RO]"
            if restricted_paths:
                keep_note += f" and {', '.join(restricted_paths)} [RESTRICTED_SCOPE] untouched."
            voi_note = (
                f" Test execution costs {int(tool_costs.get('run_public_tests', 95))} credits vs "
                f"{int(tool_costs.get('read_file', 35))} per file read, so inspect SPEC.md and editable modules before running tests."
                if high_test_cost
                else ""
            )
            think = (
                f"Inspect SPEC.md first via {shown_tool} to check all contract clauses, fee/expiry formulas, and total error precedence. "
                f"{keep_note}{voi_note}"
            )
        elif tag == "initial_test":
            think = (
                f"Run tests/test_public.py via {shown_tool} to observe the reported baseline failure traceback "
                f"before auditing {', '.join(files_to_read)} against [CLAUSE-01] through [CLAUSE-10]."
            )
        elif tag.startswith("read:"):
            p = canon_args["path"]
            fail_hint = ""
            if last_test_obs:
                fail_lines = [ln.strip() for ln in last_test_obs.splitlines() if "FAIL:" in ln or "ERROR:" in ln or "AssertionError" in ln or "DomainError" in ln]
                if fail_lines:
                    fail_hint = f" Observed test diagnostic: {fail_lines[0][:110]}."
            think = (
                f"Read editable module {p} via {shown_tool} to check every method and store helper against SPEC.md "
                f"[CLAUSE-01] through [CLAUSE-10] and dynamic Config fields.{fail_hint}"
            )
            if p not in modified_set:
                clean_files_seen.append(p)
        elif tag == "patch_stage1":
            h0 = surgical_hunks[0]
            diag0 = _describe_hunk_causally(h0, observed_spec)
            think = (
                f"First apply the primary surgical hunk {diag0} via {shown_tool}, then re-run public tests and complete "
                f"the remaining multi-clause fixes."
            )
        elif tag == "mid_test":
            rem_desc = "; ".join(_describe_hunk_causally(h, observed_spec) for h in surgical_hunks[1:])
            think = (
                f"Run {shown_tool} to check baseline progress after the first edit while noting we still must repair "
                f"remaining specification deviations ({rem_desc})."
            )
        elif tag == "patch_stage2":
            rem_desc = "; ".join(_describe_hunk_causally(h, observed_spec) for h in surgical_hunks[1:])
            mid_diag = ""
            if last_test_obs:
                mid_lines = [
                    ln.strip()
                    for ln in last_test_obs.splitlines()
                    if "FAIL:" in ln or "ERROR:" in ln or "AssertionError" in ln or "DomainError" in ln or "passed=" in ln
                ]
                if mid_lines:
                    mid_diag = f" Post-stage-1 test observation (`{mid_lines[0][:100]}`) confirms remaining failures; "
            clean_note = f" Leave clean module {', '.join(clean_files_seen)} untouched." if clean_files_seen else ""
            think = (
                f"{mid_diag}Complete the remaining surgical contract repairs ({rem_desc}) via {shown_tool} "
                f"using localized search/replace blocks.{clean_note}"
            ).strip()
        elif tag == "patch_all":
            hunk_descs = "; ".join(_describe_hunk_causally(h, observed_spec) for h in surgical_hunks)
            clean_note = f" Keep clean module {', '.join(clean_files_seen)} untouched to avoid unnecessary edits." if clean_files_seen else ""
            think = (
                f"Audit across {', '.join(files_to_read)} complete. Apply {len(surgical_hunks)} surgical search/replace hunk(s) via {shown_tool} "
                f"({hunk_descs}) while respecting dynamic Config attributes.{clean_note}"
            )
        elif tag == "write_reg":
            edited_files = sorted({h["path"] for h in surgical_hunks})
            think = (
                f"Write tests/test_regression.py via {shown_tool} importing only unittest, pkg.api, and pkg.config_abi. "
                f"Include deterministic boundary, cross-tenant/idempotency, rollback, and DomainError error_code assertions "
                f"for every clause repaired in {', '.join(edited_files)} so regressions and boundary mutants fail."
            )
        elif tag == "final_test":
            think = (
                f"Execute both tests/test_public.py and tests/test_regression.py in the sandbox via {shown_tool} "
                f"to confirm 0 failures and 0 errors before finishing."
            )
        else:
            think = (
                f"Both tests/test_public.py and tests/test_regression.py passed cleanly with zero [FROZEN_RO] or "
                f"[RESTRICTED_SCOPE] violations. Submit final repair via {shown_tool}."
            )

        call_json = json.dumps(exec_act, ensure_ascii=True)
        asst_text = f"<think>\n{think}\n</think>\n<tool_call>{call_json}</tool_call>"
        messages.append({"role": "assistant", "content": asst_text})

        res = active_env.step(exec_act)
        if canon_tool == "read_spec":
            observed_spec = res.observation
        elif canon_tool == "run_public_tests":
            last_test_obs = res.observation
        if not (res.terminated or res.truncated):
            messages.append({"role": "user", "content": f"<tool_response>{res.observation}</tool_response>"})

    if res.breakdown is None or float(res.breakdown.task_success) < 1.0:
        raise AssertionError(
            f"SFT demonstration {task.task_id} failed 5-gate verification: {active_env.last_verification_detail}"
        )

    ok, viols = validate_causal_sft_prefix(messages)
    if not ok:
        raise AssertionError(f"Non-causal SFT demonstration detected on {task.task_id}: {viols}")
    asst_chars = sum(len(m["content"]) for m in messages if m["role"] == "assistant")
    max_turn_chars = max(len(m["content"]) for m in messages if m["role"] == "assistant")
    return {
        "kind": "coding_trajectory",
        "task_id": task.task_id,
        "messages": messages,
        "approx_asst_tokens": max(1, asst_chars // 4),
        "max_turn_chars": max_turn_chars,
    }


def build_generalist_replay_pool(seed: int = 20261213, count: int = 360) -> List[Dict[str, Any]]:
    """Build 6 bare-prompt generalist replay families (`0` overlap with `eval_real_world_suite.py`!)."""
    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []
    for idx in range(count):
        fam = idx % 6
        sub = idx // 6
        if fam == 0:
            n_bul = 3 + (sub % 4)
            topics_0 = (
                "database indexing", "immutable dataclasses", "TCP congestion control", "UTF-8 encoding",
                "copy-on-write pages", "token-bucket rate limiting", "read-committed isolation", "epoll event loops",
                "structured logging", "monotonic timers", "connection pooling", "bloom-filter lookups",
            )
            verbs_0 = ("bounds tail latency", "prevents silent state corruption", "eliminates redundant allocations", "simplifies crash recovery")
            topic = topics_0[sub % len(topics_0)]
            v_phrase = verbs_0[(sub // 3) % len(verbs_0)]
            user_p = f"Explain {topic} using exactly {n_bul} bullet points starting with '* '. Do not use the letter 'z' anywhere (case #{sub})."
            bullets = [
                f"* Bullet {b + 1} for case {sub}: {topic} {v_phrase} across stage {b + 1} of request processing."
                for b in range(n_bul)
            ]
            ans = "\n".join(b.replace("z", "s").replace("Z", "S") for b in bullets)
            think = f"Draft {n_bul} '* ' lines about {topic} and verify no 'z' character appears."
        elif fam == 1:
            a = 14 + (sub % 29)
            b = 6 + ((sub // 2) % 17)
            c = 25 + ((sub // 3) % 31)
            tot = a * b + c
            user_p = f"A cluster processes {a} batches of {b} jobs each, plus {c} priority jobs. How many jobs run in total? End with '#### <number>'."
            think = f"Compute {a} * {b} = {a * b}, then add {c} to get {tot}."
            ans = f"First, {a} batches of {b} jobs equal {a * b} jobs. Adding the {c} priority jobs gives {a * b} + {c} = {tot} jobs.\n#### {tot}"
        elif fam == 2:
            k = 2 + (sub % 9)
            user_p = f"Write a standalone Python function `rolling_sum_{k}_{sub}(nums: list[int]) -> list[int]` returning the sum of each contiguous window of size {k}."
            think = f"Use a sliding window accumulator of width {k}; return [] when len(nums) < {k}."
            ans = (
                f"```python\ndef rolling_sum_{k}_{sub}(nums: list[int]) -> list[int]:\n"
                f"    if len(nums) < {k}:\n        return []\n"
                f"    cur = sum(nums[:{k}])\n    out = [cur]\n"
                f"    for i in range({k}, len(nums)):\n"
                f"        cur += nums[i] - nums[i - {k}]\n        out.append(cur)\n"
                f"    return out\n```"
            )
        elif fam == 3:
            svc_id = f"svc-{100 + sub}"
            port = 8000 + (sub % 190)
            region = ("eu-west", "us-east", "ap-south", "eu-central")[(sub // 4) % 4]
            user_p = f"Return ONLY a valid JSON object with keys `service` ('{svc_id}'), `port` ({port}), `region` ('{region}'), and `healthy` (true). No markdown fences."
            think = "Output raw JSON with exact requested keys and types, zero markdown."
            ans = json.dumps({"service": svc_id, "port": port, "region": region, "healthy": True})
        elif fam == 4:
            # Family 4: Bilingual (EN/IT) technical prose replay to preserve multilingual chat abstention on Qwen3.5.
            it_concepts = (
                ("test di fumo", "mutation testing", "intercettare regressi semantici sottili"),
                ("transazioni ACID", "eventual consistency", "garantire isolamento atomico tra scritture concorrenti"),
                ("indice B-tree", "scansione sequenziale", "ridurre il costo di ricerca da lineare a logaritmico"),
                ("idempotenza", "retry cieco", "evitare addebiti o mutazioni duplicate su rete instabile"),
                ("backpressure", "coda illimitata", "proteggere la memoria del processo sotto picchi di traffico"),
                ("snapshot profondo", "copia superficiale", "impedire che mutazioni parziali corrompano lo stato precedente"),
            )
            en_concepts = (
                ("per-tenant idempotency keys", "global key namespaces", "prevent cross-tenant cache collisions and replay leaks"),
                ("half-open time intervals", "closed intervals", "avoid double-counting events falling on exact window boundaries"),
                ("atomic rollback", "partial in-place mutation", "preserve invariant consistency whenever a validation check fails"),
                ("monotonic clocks", "wall-clock timestamps", "prevent negative durations during NTP backward jumps"),
                ("parameterized SQL queries", "string concatenation", "eliminate injection and wildcard misinterpretation bugs"),
                ("circuit breakers", "unbounded synchronous retries", "stop cascading thread exhaustion across upstream services"),
            )
            if sub % 2 == 0:
                c_a, c_b, goal_it = it_concepts[(sub // 2) % len(it_concepts)]
                user_p = f"Spiega in due frasi concise perché si preferisce {c_b} o {c_a} per {goal_it} (nota #{sub})."
                ans = (
                    f"Nel software di produzione, distinguere correttamente tra {c_a} e {c_b} è essenziale nel caso #{sub}. "
                    f"Questa scelta architetturale permette infatti di {goal_it} in modo verificabile."
                )
            else:
                c_a, c_b, goal_en = en_concepts[(sub // 2) % len(en_concepts)]
                user_p = f"In two concise sentences, explain why {c_a} outperform {c_b} to {goal_en} (note #{sub})."
                ans = (
                    f"Using {c_a} rather than {c_b} is critical in production service design (case #{sub}). "
                    f"It ensures the runtime can {goal_en} under concurrent load."
                )
            think = "Provide a direct two-sentence engineering explanation with zero tool tags."
        else:
            irrel_tools = (
                "get_weather_forecast(city)",
                "book_flight_seat(flight_no)",
                "convert_hex_color(rgb)",
                "translate_audio_clip(url)",
                "order_grocery_item(sku, qty)",
                "resize_png_avatar(width, height)",
            )
            irrel_tool = irrel_tools[sub % len(irrel_tools)]
            m_x = 12 + (sub % 23)
            m_y = 7 + ((sub // 3) % 19)
            q_even = ((sub // 2) % 2 == 0)
            if q_even:
                n_elems = 1 << (4 + (sub % 10))
                log_steps = 4 + (sub % 10)
                q_txt = f"How many worst-case binary-search comparisons `log2({n_elems})` are needed on a sorted array of {n_elems} items?"
                ans = f"No available tool is relevant to this question. Since log2({n_elems}) = {log_steps}, binary search takes on the order of {log_steps} comparisons in O(log N) time."
            else:
                prod_xy = m_x * m_y
                q_txt = f"Compute the exact product `{m_x} * {m_y}` in decimal."
                ans = f"No available tool applies here. Multiplying {m_x} by {m_y} yields {prod_xy}."
            user_p = (
                f"Available Tools: `{irrel_tool}`. Only invoke a tool if it directly answers the user's request; "
                f"otherwise answer directly in plain text without `<tool_call>`.\nUser: {q_txt}"
            )
            think = f"The available tool `{irrel_tool}` is unrelated to the user's question; abstain from calling any tool and answer directly."

        msgs = [
            {"role": "user", "content": user_p},
            {"role": "assistant", "content": f"<think>\n{think}\n</think>\n{ans}"},
        ]
        asst_toks = max(1, len(msgs[1]["content"]) // 4)
        rows.append({"kind": f"replay_{fam}", "task_id": f"replay-{idx:04d}", "messages": msgs, "approx_asst_tokens": asst_toks})
    rng.shuffle(rows)
    return rows


def balance_dataset_by_assistant_token_share(
    coding_rows: Sequence[Dict[str, Any]],
    replay_pool: Sequence[Dict[str, Any]],
    *,
    target_replay_token_share: float = 0.28,
    seed: int = 42,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Select/upsample bare-prompt replay rows so assistant loss-token share equals `target_replay_token_share`."""
    coding_toks = sum(int(r["approx_asst_tokens"]) for r in coding_rows)
    target_replay_toks = int(round(coding_toks * target_replay_token_share / max(1e-6, 1.0 - target_replay_token_share)))

    selected_replay: List[Dict[str, Any]] = []
    acc_replay_toks = 0
    cursor = 0
    while acc_replay_toks < target_replay_toks and replay_pool:
        item = replay_pool[cursor % len(replay_pool)]
        selected_replay.append(item)
        acc_replay_toks += int(item["approx_asst_tokens"])
        cursor += 1

    combined = list(coding_rows) + selected_replay
    random.Random(seed).shuffle(combined)
    actual_share = acc_replay_toks / float(max(1, coding_toks + acc_replay_toks))
    max_turn_c = max((int(r.get("max_turn_chars", 0)) for r in coding_rows), default=0)
    stats = {
        "coding_examples": len(coding_rows),
        "replay_examples": len(selected_replay),
        "total_examples": len(combined),
        "coding_assistant_tokens_est": coding_toks,
        "replay_assistant_tokens_est": acc_replay_toks,
        "replay_assistant_token_share": round(actual_share, 4),
        "max_coding_turn_chars": max_turn_c,
    }
    return combined, stats


def _apply_shifted_training_costs(task: Any) -> Any:
    """Remap a `train` task's credit schedule to `SHIFTED_TOOL_COSTS` for VoI cost-adaptation training."""
    from config_contracts import ContractIR
    from generator import SHIFTED_TOOL_COSTS, _estimate_contract_visible_reference_cost
    from rl_foundry.contracts import TaskSpec

    ir = ContractIR.from_metadata_dict(task.metadata["_hidden_contract_ir"])
    opt_steps, c_ref = _estimate_contract_visible_reference_cost(ir, SHIFTED_TOOL_COSTS)
    new_budget = float(int(math.ceil(1.85 * c_ref)) + 180)
    old_cost_str = "Active Tool Credit Schedule:"
    cost_line = ", ".join(
        f"{k}={SHIFTED_TOOL_COSTS[k]}"
        for k in (
            "inspect_repo_map",
            "read_spec",
            "search_code",
            "read_file",
            "probe_entrypoint",
            "apply_patch",
            "write_regression_test",
            "run_public_tests",
            "finish",
        )
    )
    new_schedule = (
        f"{old_cost_str} {cost_line} "
        f"(+{SHIFTED_TOOL_COSTS['apply_patch_extra_hunk']}/extra hunk, mismatch={SHIFTED_TOOL_COSTS['apply_patch_mismatch']})."
    )
    if old_cost_str in task.prompt:
        head, tail = task.prompt.split(old_cost_str, 1)
        tail_lines = tail.splitlines(keepends=True)
        preserved_tail = "".join(tail_lines[1:]) if len(tail_lines) > 1 else ""
        head, n_sub = re.subn(r"and `\d+` credits\.", f"and `{int(new_budget)}` credits.", head, count=1)
        if n_sub != 1:
            raise AssertionError(f"Expected 1 budget credit replacement in prompt, got {n_sub}")
        new_prompt = f"{head}{new_schedule}\n{preserved_tail}".rstrip()
    else:
        new_prompt = f"{task.prompt}\n{new_schedule}"
    new_meta = dict(task.metadata)
    new_meta["price_regime"] = "shifted_voi"
    new_meta["tool_costs"] = dict(SHIFTED_TOOL_COSTS)
    new_meta["optimal_steps"] = opt_steps
    new_meta["optimal_cost"] = float(c_ref)
    return TaskSpec(
        task_id=task.task_id,
        split=task.split,
        seed=task.seed,
        difficulty=task.difficulty,
        prompt=new_prompt,
        max_steps=task.max_steps,
        budget_limit=new_budget,
        metadata=new_meta,
        canary=task.canary,
    )


def build_sft_corpus(coding_count: int = 160, target_replay_share: float = 0.28, seed: int = 42) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    from env import InvariantPatchEnv
    from generalization import generate_augmented_training_task, verify_synthetic_domain_zero_ood_leakage
    from generator import InvariantPatchGenerator

    leak_chk = verify_synthetic_domain_zero_ood_leakage()
    if not leak_chk["ood_leakage_verified_zero"]:
        raise AssertionError(f"Synthetic domain OOD vocabulary leakage detected: {leak_chk}")
    alias_chk = verify_train_tool_aliases_zero_ood_leakage()
    if not alias_chk["zero_overlap_verified"]:
        raise AssertionError(f"Training tool-alias OOD leakage detected: {alias_chk}")

    gen = InvariantPatchGenerator()
    env = InvariantPatchEnv(short_circuit_gate4_on_fail=False)
    coding_rows: List[Dict[str, Any]] = []
    try:
        for idx in range(coding_count):
            # 50% core domains, 50% training-only synthetic domains (`maritime/telecom/aviation/reinsurance`)
            use_synth = (idx % 2 == 1)
            task = generate_augmented_training_task(gen, idx, base_seed=seed, use_synthetic_domain=use_synth)
            # 20% VoI shifted pricing on `train` tasks (`idx % 5 == 3`)
            if idx % 5 == 3:
                task = _apply_shifted_training_costs(task)
            # 20% training-only synthetic tool-schema aliasing (`idx % 5 == 4`)
            use_alias = (idx % 5 == 4)
            coding_rows.append(
                build_causal_coding_demonstration(env, task, demo_index=idx, use_tool_alias=use_alias)
            )
    finally:
        env.close()

    replay_pool = build_generalist_replay_pool(seed=seed + 99, count=max(360, coding_count * 4))
    dataset, stats = balance_dataset_by_assistant_token_share(
        coding_rows, replay_pool, target_replay_token_share=target_replay_share, seed=seed
    )
    stats["ood_leakage_verified_zero"] = True
    stats["tool_alias_ood_leakage_verified_zero"] = True
    return dataset, stats


def _encode_supervised_conversation(tokenizer: Any, messages: Sequence[Dict[str, str]], max_seq_len: int) -> Tuple[List[int], List[int], bool]:
    """Encode multi-turn conversation in incremental prefix token space, masking non-assistant & post-EOS delimiter tokens with -100."""
    from colab.train_grpo import apply_chat_ids, resolve_stop_token_ids

    stop_set = set(resolve_stop_token_ids(tokenizer))
    full_ids: List[int] = []
    labels: List[int] = []
    prefix_msgs: List[Dict[str, str]] = []

    for msg in messages:
        role = msg["role"]
        if role != "assistant":
            prefix_msgs.append(msg)
            continue
        prompt_ids = apply_chat_ids(tokenizer, prefix_msgs, add_generation_prompt=True)
        prefix_with_asst = prefix_msgs + [msg]
        after_ids = apply_chat_ids(tokenizer, prefix_with_asst, add_generation_prompt=False)

        if len(full_ids) == 0:
            full_ids.extend(prompt_ids)
            labels.extend([-100] * len(prompt_ids))
        else:
            if prompt_ids[: len(full_ids)] != full_ids:
                raise AssertionError(
                    f"Chat-template prefix monotonicity violated at len={len(full_ids)} vs {len(prompt_ids)}"
                )
            delta_prompt = prompt_ids[len(full_ids) :]
            full_ids.extend(delta_prompt)
            labels.extend([-100] * len(delta_prompt))

        if after_ids[: len(prompt_ids)] != prompt_ids:
            raise AssertionError("Chat-template assistant continuation did not extend generation prompt prefix")
        asst_span = list(after_ids[len(prompt_ids) :])
        asst_lbls = list(asst_span)
        # Mask any template-appended post-EOS trailing delimiter (e.g. `\n` after `<|im_end|>`) to match RL `env_mask` (Astra P1-13)
        if stop_set:
            for k_idx, tid in enumerate(asst_span):
                if tid in stop_set:
                    for trail_idx in range(k_idx + 1, len(asst_lbls)):
                        asst_lbls[trail_idx] = -100
                    break
        full_ids.extend(asst_span)
        labels.extend(asst_lbls)
        prefix_msgs = prefix_with_asst

    was_truncated = len(full_ids) > max_seq_len
    return full_ids[:max_seq_len], labels[:max_seq_len], was_truncated


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Stage-1 Causal SFT Cold-Start for InvariantPatch-RL (V2)")
    parser.add_argument("--base-model", default=os.environ.get("BASE_MODEL", "Qwen/Qwen3.5-4B"))
    parser.add_argument("--coding-examples", type=int, default=160)
    parser.add_argument("--replay-token-share", type=float, default=0.28)
    parser.add_argument("--max-seq-length", type=int, default=16384)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--lr", type=float, default=1.5e-4)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-merged-dir", default="/content/invpatch_sft_merged")
    parser.add_argument("--hf-staging-repo", default=os.environ.get("HF_SFT_STAGING_REPO", ""))
    parser.add_argument("--summary-json", default="/content/sft_coldstart_summary.json")
    args = parser.parse_args(argv)

    bootstrap_repo()
    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    n_code = 10 if dry_run else args.coding_examples
    corpus, stats = build_sft_corpus(coding_count=n_code, target_replay_share=args.replay_token_share, seed=args.seed)

    if dry_run:
        summary = {"dry_run": True, "base_model": args.base_model, "corpus_stats": stats, "truncated_sft_examples": 0}
        Path(args.summary_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary_json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))
        return 0

    import torch
    import torch.nn.functional as F
    from huggingface_hub import HfApi
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    try:
        import fla  # noqa: F401
        fla_ok = True
    except Exception:
        fla_ok = False
    print(f"[sft] flash-linear-attention (fla) Triton kernel available: {fla_ok}", flush=True)

    torch.manual_seed(args.seed)
    tokenizer = AutoTokenizer.from_pretrained(args.base_model, trust_remote_code=True)

    # Tokenize unique coding trajectories and a large non-repeating replay pool FIRST (Astra P1-01 + Fable P1)
    coding_only = [it for it in corpus if str(it["kind"]) == "coding_trajectory"]
    fresh_replay_pool = build_generalist_replay_pool(seed=args.seed + 99, count=max(2400, len(coding_only) * 18))

    encoded_coding: List[Tuple[List[int], List[int], int]] = []
    truncated_count = 0
    coding_sup_tokens = 0
    max_seq_seen = 0

    for item in coding_only:
        ids, lbls, trunc = _encode_supervised_conversation(tokenizer, item["messages"], args.max_seq_length)
        max_seq_seen = max(max_seq_seen, len(ids))
        if trunc:
            truncated_count += 1
        sup = sum(1 for x in lbls[1:] if x != -100)
        if sup > 0:
            encoded_coding.append((ids, lbls, sup))
            coding_sup_tokens += sup

    encoded_replay_pool: List[Tuple[List[int], List[int], int]] = []
    for r_item in fresh_replay_pool:
        ids, lbls, trunc = _encode_supervised_conversation(tokenizer, r_item["messages"], args.max_seq_length)
        max_seq_seen = max(max_seq_seen, len(ids))
        if trunc:
            truncated_count += 1
        sup = sum(1 for x in lbls[1:] if x != -100)
        if sup > 0:
            encoded_replay_pool.append((ids, lbls, sup))

    if truncated_count != 0:
        raise RuntimeError(f"SFT truncation gate violated: {truncated_count} examples exceeded {args.max_seq_length} tokens!")

    target_replay_sup = int(round(coding_sup_tokens * args.replay_token_share / max(1e-6, 1.0 - args.replay_token_share)))
    selected_replay_enc: List[Tuple[List[int], List[int]]] = []
    replay_sup_tokens = 0
    r_cursor = 0
    while replay_sup_tokens < target_replay_sup and encoded_replay_pool:
        r_ids, r_lbls, r_sup = encoded_replay_pool[r_cursor % len(encoded_replay_pool)]
        selected_replay_enc.append((r_ids, r_lbls))
        replay_sup_tokens += r_sup
        r_cursor += 1

    encoded_rows: List[Tuple[List[int], List[int]]] = [(c_ids, c_lbls) for c_ids, c_lbls, _ in encoded_coding] + selected_replay_enc
    random.Random(args.seed).shuffle(encoded_rows)
    total_sup_tokens = coding_sup_tokens + replay_sup_tokens
    exact_replay_token_share = round(replay_sup_tokens / float(max(1, total_sup_tokens)), 4)
    if abs(exact_replay_token_share - args.replay_token_share) > 0.02:
        raise RuntimeError(
            f"Exact BPE replay token share {exact_replay_token_share:.4f} outside {args.replay_token_share:.2f} +- 0.02!"
        )
    stats["replay_examples_exact_bpe"] = len(selected_replay_enc)
    stats["coding_sup_tokens_exact_bpe"] = coding_sup_tokens
    stats["replay_sup_tokens_exact_bpe"] = replay_sup_tokens
    print(
        f"[sft] Encoded {len(encoded_rows)} rows (coding={len(encoded_coding)}, replay={len(selected_replay_enc)}) | "
        f"0 truncated (max_len={max_seq_seen}) | exact_replay_token_share={exact_replay_token_share:.2%}",
        flush=True,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=True
    )
    try:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    except TypeError:
        model.gradient_checkpointing_enable()
    lora_cfg = LoraConfig(
        r=32, lora_alpha=64, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM", target_modules=LORA_TARGETS
    )
    model = get_peft_model(model, lora_cfg)
    model.train()

    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=0.01)
    steps_per_epoch = max(1, int(math.ceil(len(encoded_rows) / float(args.grad_accum))))
    total_steps = max(1, args.epochs * steps_per_epoch)
    backbone = model.base_model.model.model if hasattr(model.base_model.model, "model") else model.get_base_model().model
    lm_head = model.get_output_embeddings()

    rng = random.Random(args.seed)
    step_no = 0
    optimizer.zero_grad(set_to_none=True)

    def _sft_backward_one_row(ids_row: List[int], lbls_row: List[int], denom_toks: float) -> float:
        inp = torch.tensor([ids_row[:-1]], dtype=torch.long, device=device)
        tgt = torch.tensor([lbls_row[1:]], dtype=torch.long, device=device)
        if not bool((tgt != -100).any()):
            return 0.0

        hidden = backbone(input_ids=inp, use_cache=False)[0]
        seq_l = inp.shape[1]

        def _sft_chunk_ce(c_h: torch.Tensor, c_t: torch.Tensor) -> torch.Tensor:
            c_logits = lm_head(c_h).float()
            return F.cross_entropy(
                c_logits.reshape(-1, c_logits.size(-1)),
                c_t.reshape(-1),
                ignore_index=-100,
                reduction="sum",
            )

        nll_sum = torch.zeros((), device=device, dtype=torch.float32)
        for s in range(0, seq_l, 128):
            e = min(seq_l, s + 128)
            c_tgt = tgt[:, s:e]
            if not bool((c_tgt != -100).any()):
                continue
            nll_sum = nll_sum + torch.utils.checkpoint.checkpoint(
                _sft_chunk_ce, hidden[:, s:e, :], c_tgt, use_reentrant=False
            )
        loss = nll_sum / denom_toks
        loss.backward()
        val = float(loss.item())
        del inp, tgt, hidden, nll_sum, loss
        if seq_l >= 8192 and torch.cuda.is_available():
            torch.cuda.empty_cache()
        return val

    for ep in range(args.epochs):
        order = list(range(len(encoded_rows)))
        rng.shuffle(order)
        for batch_start in range(0, len(order), args.grad_accum):
            batch_indices = order[batch_start : batch_start + args.grad_accum]
            batch_valid_tokens = sum(
                sum(1 for x in encoded_rows[idx][1][1:] if x != -100) for idx in batch_indices
            )
            if batch_valid_tokens <= 0:
                continue
            running_loss = 0.0
            for r_i in batch_indices:
                ids, lbls = encoded_rows[r_i]
                running_loss += _sft_backward_one_row(ids, lbls, float(batch_valid_tokens))

            step_no += 1
            lr_mult = 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * min(1.0, step_no / float(total_steps))))
            for pg in optimizer.param_groups:
                pg["lr"] = args.lr * lr_mult
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            if step_no % 10 == 0 or step_no == total_steps:
                print(f"[sft] step {step_no}/{total_steps} loss={running_loss:.4f} lr={args.lr * lr_mult:.2e}", flush=True)

    print("[sft] Merging Stage-1 LoRA into BF16 base weights via merge_and_unload()...", flush=True)
    merged = model.merge_and_unload()
    out_dir = Path(args.output_merged_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(out_dir, safe_serialization=True, max_shard_size="4GB")
    tokenizer.save_pretrained(out_dir)

    hf_token = (os.environ.get("HF_TOKEN") or "").strip()
    if args.hf_staging_repo and hf_token:
        import time as _time

        api = HfApi(token=hf_token)
        api.create_repo(repo_id=args.hf_staging_repo, repo_type="model", private=True, exist_ok=True)
        for attempt in range(3):
            try:
                api.upload_folder(
                    repo_id=args.hf_staging_repo,
                    folder_path=str(out_dir),
                    repo_type="model",
                    commit_message="Stage-1 V2.1 causal surgical-diff SFT merged BF16",
                )
                print(f"[sft] Pushed merged BF16 SFT checkpoint to PRIVATE repo {args.hf_staging_repo}", flush=True)
                break
            except Exception as exc:
                print(f"[sft] HF upload attempt {attempt + 1}/3 warning: {exc}", flush=True)
                if attempt == 2:
                    print("[sft] Proceeding with local merged checkpoint after 3 HF upload attempts.", flush=True)
                else:
                    _time.sleep(5.0 * (attempt + 1))

    summary = {
        "dry_run": False,
        "recipe_version": "v2_surgical_causal_voi",
        "fla_triton_active": fla_ok,
        "base_model": args.base_model,
        "output_merged_dir": str(out_dir),
        "hf_staging_repo": args.hf_staging_repo,
        "private_staging": True,
        "truncated_sft_examples": truncated_count,
        "max_seq_tokens_observed": max_seq_seen,
        "exact_replay_assistant_token_share": exact_replay_token_share,
        "optimizer_steps": step_no,
        "corpus_stats": stats,
    }
    Path(args.summary_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary_json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
