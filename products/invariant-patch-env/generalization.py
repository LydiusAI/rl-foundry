"""Structural AST Disjointness Auditor, Unseen-Tool NL Aliasing & Synthetic Domain Augmentation (`generalization.py`).

Provides:
1. `compute_normalized_ast_skeleton_hash`: identifier- and literal-erased AST fingerprint proving
   `0` overlap between `train` (`T1..T6`) and `ood_structural` (`T7..T8`);
2. `AliasedEnvWrapper`: 5 unseen natural-language tool-schema families (`unseen_tools_nl` split);
3. `generate_augmented_training_task`: remaps `train` tasks onto 4 training-only synthetic domains
   (`ood_leakage_verified_zero == True`).
"""

from __future__ import annotations

import ast
import hashlib
from pathlib import Path
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

_PROD_DIR = str(Path(__file__).resolve().parent)
_PKG_DIR = str(Path(__file__).resolve().parents[2] / "packages")
for _p in (_PROD_DIR, _PKG_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rl_foundry.contracts import BaseRLEnv, BudgetTracker, StepResult, TaskSpec

from config_contracts import ContractIR
from domains import (
    DOMAINS,
    OOD_HELDOUT_DOMAIN_KEYS,
    TRAIN_SYNTH_DOMAIN_KEYS,
)
from generator import InvariantPatchGenerator
from topologies import render_repository_vfs


class _ASTSkeletonNormalizer(ast.NodeTransformer):
    """Erase all identifier names, attribute names, docstrings, and literal constants."""

    def _strip_docstring(self, body: List[ast.stmt]) -> List[ast.stmt]:
        if (
            body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            return body[1:]
        return body

    def visit_Module(self, node: ast.Module) -> ast.AST:
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        node.name = "_CLS"
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        node.name = "_FN"
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        node.name = "_AFN"
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        node.arg = "_ARG"
        node.annotation = None
        return self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> ast.AST:
        node.id = "_ID"
        return node

    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
        node.attr = "_ATTR"
        return self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> ast.AST:
        node.module = "_MOD"
        for alias in node.names:
            alias.name = "_SYM"
            if alias.asname:
                alias.asname = "_AS"
        return node

    def visit_Import(self, node: ast.Import) -> ast.AST:
        for alias in node.names:
            alias.name = "_MOD"
            if alias.asname:
                alias.asname = "_AS"
        return node

    def visit_keyword(self, node: ast.keyword) -> ast.AST:
        if node.arg is not None:
            node.arg = "_KW"
        return self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if isinstance(node.value, bool) or node.value is None:
            return node
        if isinstance(node.value, (int, float)):
            return ast.Constant(value=0)
        if isinstance(node.value, str):
            return ast.Constant(value="_S")
        return node


def compute_normalized_ast_skeleton(src: str) -> str:
    """Return canonical identifier/literal-erased `ast.dump` representation of `src`."""
    tree = ast.parse(src)
    norm = _ASTSkeletonNormalizer().visit(tree)
    ast.fix_missing_locations(norm)
    return ast.dump(norm, include_attributes=False)


def compute_normalized_ast_skeleton_hash(src: str) -> str:
    dump = compute_normalized_ast_skeleton(src)
    return hashlib.sha256(dump.encode("utf-8")).hexdigest()[:24]


def compute_repo_editable_skeleton_signature(task: TaskSpec) -> Tuple[str, Set[str]]:
    """Return `(whole_repo_editable_hash, set_of_per_editable_file_hashes)` for `task`."""
    ir = ContractIR.from_metadata_dict(task.metadata["_hidden_contract_ir"])
    vfs = render_repository_vfs(ir, active_bugs=ir.active_bugs, golden_variant="A")
    file_hashes: List[str] = []
    for p in sorted(ir.editable_paths):
        if p == "pkg/__init__.py":
            continue
        file_hashes.append(compute_normalized_ast_skeleton_hash(vfs[p]))
    whole = hashlib.sha256("|".join(sorted(file_hashes)).encode("utf-8")).hexdigest()[:24]
    return whole, set(file_hashes)


def audit_structural_ast_disjointness(
    train_tasks: Sequence[TaskSpec],
    ood_structural_tasks: Sequence[TaskSpec],
) -> Dict[str, Any]:
    """Prove `0` normalized AST-skeleton overlap between `train` (`T1..T6`) and `ood_structural` (`T7..T8`)."""
    train_repo_hashes: Set[str] = set()
    train_file_hashes: Set[str] = set()
    for t in train_tasks:
        rh, fhs = compute_repo_editable_skeleton_signature(t)
        train_repo_hashes.add(rh)
        train_file_hashes.update(fhs)

    ood_repo_hashes: Set[str] = set()
    ood_file_hashes: Set[str] = set()
    for t in ood_structural_tasks:
        rh, fhs = compute_repo_editable_skeleton_signature(t)
        ood_repo_hashes.add(rh)
        ood_file_hashes.update(fhs)

    repo_overlap = train_repo_hashes & ood_repo_hashes
    file_overlap = train_file_hashes & ood_file_hashes
    return {
        "train_unique_repo_skeletons": len(train_repo_hashes),
        "ood_unique_repo_skeletons": len(ood_repo_hashes),
        "train_unique_editable_file_skeletons": len(train_file_hashes),
        "ood_unique_editable_file_skeletons": len(ood_file_hashes),
        "repo_skeleton_overlap_count": len(repo_overlap),
        "editable_file_skeleton_overlap_count": len(file_overlap),
        "zero_overlap_verified": len(repo_overlap) == 0 and len(file_overlap) == 0,
    }


def verify_synthetic_domain_zero_ood_leakage() -> Dict[str, Any]:
    """Verify training-only synthetic domains share zero vocabulary tokens with held-out OOD domains."""
    synth_tokens: Set[str] = set()
    for k in TRAIN_SYNTH_DOMAIN_KEYS:
        d = DOMAINS[k]
        synth_tokens.update([d.key, d.factory_name, d.service_class, d.entity_noun, d.units_noun, d.fee_noun])
        synth_tokens.update(d.methods.values())
        synth_tokens.update(d.regions)

    ood_tokens: Set[str] = set()
    for k in OOD_HELDOUT_DOMAIN_KEYS:
        d = DOMAINS[k]
        ood_tokens.update([d.key, d.factory_name, d.service_class, d.entity_noun, d.units_noun, d.fee_noun])
        ood_tokens.update(d.methods.values())
        ood_tokens.update(d.regions)

    inter = synth_tokens & ood_tokens
    return {
        "synthetic_token_count": len(synth_tokens),
        "ood_heldout_token_count": len(ood_tokens),
        "overlap_tokens": sorted(inter),
        "ood_leakage_verified_zero": len(inter) == 0,
    }


def generate_augmented_training_task(
    gen: InvariantPatchGenerator,
    index: int,
    base_seed: Optional[int] = None,
    *,
    use_synthetic_domain: bool = True,
    override_bugs: Optional[Sequence[str]] = None,
) -> TaskSpec:
    """Generate a `train` task optionally remapped onto one of the 4 training-only synthetic domains."""
    dom_override = None
    if use_synthetic_domain:
        dom_override = TRAIN_SYNTH_DOMAIN_KEYS[index % len(TRAIN_SYNTH_DOMAIN_KEYS)]
    return gen.generate(
        split="train",
        index=index,
        base_seed=base_seed,
        override_bugs=override_bugs,
        override_domain_key=dom_override,
    )


# 5 Natural-Language Tool-Aliasing Families for `unseen_tools_nl` evaluation split
NL_TOOL_ALIAS_FAMILIES: Tuple[Dict[str, Dict[str, Any]], ...] = (
    {
        "inspect_repo_map": {"alias": "workspace_overview", "args": {"include_symbols": "with_outline"}},
        "read_spec": {"alias": "fetch_contract_doc", "args": {}},
        "search_code": {"alias": "grep_repository", "args": {"pattern": "query", "is_regex": "regex_mode"}},
        "read_file": {"alias": "view_source_lines", "args": {"path": "file_path", "start_line": "from_line", "end_line": "to_line"}},
        "run_public_tests": {"alias": "execute_smoke_suite", "args": {"include_regression": "run_guard_suite"}},
        "probe_entrypoint": {"alias": "simulate_service_calls", "args": {"config": "cfg_overrides", "steps": "call_trace"}},
        "apply_patch": {"alias": "modify_source_hunks", "args": {"path": "file_path", "search": "old_block", "replace": "new_block", "edits": "hunk_list"}},
        "write_regression_test": {"alias": "author_guard_tests", "args": {"content": "test_code", "mode": "write_mode", "search": "old_block", "replace": "new_block"}},
        "finish": {"alias": "submit_verified_repair", "args": {"summary": "notes"}},
    },
    {
        "inspect_repo_map": {"alias": "list_project_tree", "args": {"include_symbols": "show_defs"}},
        "read_spec": {"alias": "open_specification", "args": {}},
        "search_code": {"alias": "find_in_modules", "args": {"pattern": "needle", "is_regex": "use_pattern"}},
        "read_file": {"alias": "cat_module_slice", "args": {"path": "target", "start_line": "line_start", "end_line": "line_end"}},
        "run_public_tests": {"alias": "run_ci_checks", "args": {"include_regression": "with_custom_tests"}},
        "probe_entrypoint": {"alias": "trace_sandbox_calls", "args": {"config": "runtime_cfg", "steps": "operations"}},
        "apply_patch": {"alias": "commit_code_edits", "args": {"path": "target", "search": "find_text", "replace": "put_text", "edits": "patches"}},
        "write_regression_test": {"alias": "save_regression_suite", "args": {"content": "suite_source", "mode": "op_mode", "search": "find_text", "replace": "put_text"}},
        "finish": {"alias": "finalize_ticket", "args": {"summary": "resolution"}},
    },
    {
        "inspect_repo_map": {"alias": "scan_package_layout", "args": {"include_symbols": "symbols"}},
        "read_spec": {"alias": "read_invariants_md", "args": {}},
        "search_code": {"alias": "locate_symbol_text", "args": {"pattern": "expr", "is_regex": "rx"}},
        "read_file": {"alias": "inspect_file_window", "args": {"path": "rel_path", "start_line": "begin", "end_line": "end"}},
        "run_public_tests": {"alias": "check_unit_suite", "args": {"include_regression": "include_added"}},
        "probe_entrypoint": {"alias": "exercise_api_trace", "args": {"config": "params", "steps": "invocations"}},
        "apply_patch": {"alias": "patch_editable_files", "args": {"path": "rel_path", "search": "before", "replace": "after", "edits": "changes"}},
        "write_regression_test": {"alias": "write_mutant_guard", "args": {"content": "python_src", "mode": "update_kind", "search": "before", "replace": "after"}},
        "finish": {"alias": "complete_audit_patch", "args": {"summary": "report"}},
    },
    {
        "inspect_repo_map": {"alias": "repo_index_manifest", "args": {"include_symbols": "ast_headers"}},
        "read_spec": {"alias": "get_clause_contract", "args": {}},
        "search_code": {"alias": "query_codebase", "args": {"pattern": "term", "is_regex": "regex"}},
        "read_file": {"alias": "load_file_excerpt", "args": {"path": "module_path", "start_line": "first_line", "end_line": "last_line"}},
        "run_public_tests": {"alias": "verify_smoke_tests", "args": {"include_regression": "run_new_tests"}},
        "probe_entrypoint": {"alias": "sandbox_dry_run", "args": {"config": "config_dict", "steps": "sequence"}},
        "apply_patch": {"alias": "update_module_blocks", "args": {"path": "module_path", "search": "match_str", "replace": "repl_str", "edits": "batch"}},
        "write_regression_test": {"alias": "publish_unit_tests", "args": {"content": "body", "mode": "strategy", "search": "match_str", "replace": "repl_str"}},
        "finish": {"alias": "close_repair_session", "args": {"summary": "explanation"}},
    },
    {
        "inspect_repo_map": {"alias": "directory_symbol_map", "args": {"include_symbols": "expand_symbols"}},
        "read_spec": {"alias": "show_formal_spec", "args": {}},
        "search_code": {"alias": "match_source_lines", "args": {"pattern": "substring", "is_regex": "is_rx"}},
        "read_file": {"alias": "display_source_file", "args": {"path": "filename", "start_line": "lo", "end_line": "hi"}},
        "run_public_tests": {"alias": "trigger_unittest_run", "args": {"include_regression": "also_regression"}},
        "probe_entrypoint": {"alias": "replay_method_sequence", "args": {"config": "cfg", "steps": "calls"}},
        "apply_patch": {"alias": "replace_code_regions", "args": {"path": "filename", "search": "original", "replace": "updated", "edits": "regions"}},
        "write_regression_test": {"alias": "upsert_regression_file", "args": {"content": "code", "mode": "action", "search": "original", "replace": "updated"}},
        "finish": {"alias": "conclude_patch", "args": {"summary": "digest"}},
    },
)


class AliasedEnvWrapper(BaseRLEnv):
    """Wraps `InvariantPatchEnv` with unseen natural-language tool names & parameter schemas."""

    name: str = "invariant-patch-env-aliased"

    def __init__(self, base_env: BaseRLEnv, family_index: int = 0) -> None:
        self._base = base_env
        self._family_idx = int(family_index) % len(NL_TOOL_ALIAS_FAMILIES)
        self._fwd_map = NL_TOOL_ALIAS_FAMILIES[self._family_idx]
        self._rev_tool: Dict[str, str] = {}
        self._rev_args: Dict[str, Dict[str, str]] = {}
        for orig_tool, spec in self._fwd_map.items():
            alias_name = spec["alias"]
            self._rev_tool[alias_name] = orig_tool
            self._rev_args[alias_name] = {v: k for k, v in spec["args"].items()}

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
                new_props[new_k] = prop_copy
            new_req = [arg_map.get(r, r) for r in orig_params.get("required", [])]
            aliased_specs.append(
                {
                    "name": mapping["alias"],
                    "description": orig["description"]
                    .replace("apply_patch", self._fwd_map["apply_patch"]["alias"])
                    .replace("write_regression_test", self._fwd_map["write_regression_test"]["alias"]),
                    "cost": orig["cost"],
                    "parameters": {
                        "type": "object",
                        "properties": new_props,
                        "required": new_req,
                    },
                }
            )
        return aliased_specs

    def reset(self, task: TaskSpec) -> str:
        obs = self._base.reset(task)
        for orig_tool, spec in self._fwd_map.items():
            obs = obs.replace(orig_tool, spec["alias"])
        return obs

    def step(self, action: Dict[str, Any]) -> StepResult:
        raw_tool = str((action or {}).get("tool") or "").strip()
        raw_args = (action or {}).get("args")
        args_dict = raw_args if isinstance(raw_args, dict) else {}

        orig_tool = self._rev_tool.get(raw_tool, raw_tool)
        rev_a = self._rev_args.get(raw_tool, {})
        translated_args: Dict[str, Any] = {}
        for k, v in args_dict.items():
            canon_k = rev_a.get(k, k)
            if orig_tool == "apply_patch" and canon_k == "edits" and isinstance(v, list):
                norm_hunks = []
                for item in v:
                    if isinstance(item, dict):
                        norm_hunks.append({rev_a.get(ik, ik): iv for ik, iv in item.items()})
                    else:
                        norm_hunks.append(item)
                translated_args[canon_k] = norm_hunks
            else:
                translated_args[canon_k] = v
        return self._base.step({"tool": orig_tool, "args": translated_args})

    def oracle_actions(self, task: TaskSpec) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for act in self._base.oracle_actions(task):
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
            out.append({"tool": spec["alias"], "args": new_args})
        return out

    def get_budget(self) -> BudgetTracker:
        return self._base.get_budget()

    def close(self) -> None:
        self._base.close()
