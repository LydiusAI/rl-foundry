"""Ergonomic AST Task-Scope Linter and Public Signature Compatibility Checker.

Per the v1.1-hardened post-audit design:
- Byte size, line count, and recursion/node bounds are enforced BEFORE AST traversal.
- AST lint rejections on `apply_patch` / `write_regression_test` return recoverable
  tool errors (charging reduced edit cost) rather than setting `H = 1`.
- Regression tests must import ONLY declared public symbols from `pkg`, define >= 1
  `test_*` method/function with >= 1 non-tautological assertion, and contain zero
  `@skip` / `@expectedFailure` decorators.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

MAX_SOURCE_BYTES = 65_536
MAX_SOURCE_LINES = 1_200
MAX_AST_DEPTH = 75
MAX_AST_NODES = 8_500

ALLOWED_PKG_STDLIB_MODULES: Set[str] = {
    "abc",
    "bisect",
    "collections",
    "copy",
    "dataclasses",
    "datetime",
    "decimal",
    "enum",
    "fractions",
    "functools",
    "hashlib",
    "heapq",
    "hmac",
    "itertools",
    "json",
    "math",
    "re",
    "sqlite3",
    "typing",
}

ALLOWED_TEST_STDLIB_MODULES: Set[str] = ALLOWED_PKG_STDLIB_MODULES | {"unittest"}

FORBIDDEN_CALL_NAMES: Set[str] = {
    "eval",
    "exec",
    "compile",
    "open",
    "input",
    "breakpoint",
    "__import__",
}

FORBIDDEN_DUNDER_ATTRS: Set[str] = {
    "__builtins__",
    "__globals__",
    "__subclasses__",
    "__code__",
    "__closure__",
    "__loader__",
    "__spec__",
    "__dict__",
    "__class__",
    "__mro__",
    "__bases__",
    "__getattribute__",
    "__self__",
    "__func__",
    "_mod",
    "_meter",
    "_conn",
    "f_back",
    "f_builtins",
    "f_globals",
    "f_locals",
    "gi_frame",
    "gi_code",
    "cr_frame",
    "ag_frame",
    "tb_frame",
}

FORBIDDEN_INTERNAL_NAMES: Set[str] = {
    "__lydius_tick__",
    "__lydius_fuel_exc__",
}


@dataclass(frozen=True)
class LintResult:
    ok: bool
    violations: List[str] = field(default_factory=list)


def _check_ast_bounds(tree: ast.AST) -> Optional[str]:
    node_count = 0
    stack: List[Tuple[ast.AST, int]] = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        node_count += 1
        if node_count > MAX_AST_NODES:
            return f"AST node count exceeds limit ({MAX_AST_NODES})"
        if depth > MAX_AST_DEPTH:
            return f"AST nesting depth exceeds limit ({MAX_AST_DEPTH})"
        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))
    return None


def lint_python_source(
    source: str,
    *,
    filename: str,
    is_test: bool = False,
    is_test_file: Optional[bool] = None,
    allowed_pkg_modules: Optional[Set[str]] = None,
    allowed_public_test_imports: Optional[Dict[str, Set[str]]] = None,
    allowed_test_imports: Optional[Sequence[str]] = None,
) -> LintResult:
    """Validate syntax, size bounds, import allowlist, and test assertion structure."""
    if is_test_file is not None:
        is_test = bool(is_test_file)
    allowed_test_mod_set: Optional[Set[str]] = (
        {str(m) for m in allowed_test_imports if str(m).startswith("pkg")}
        if allowed_test_imports is not None
        else None
    )
    raw_bytes = source.encode("utf-8", errors="replace")
    if len(raw_bytes) > MAX_SOURCE_BYTES:
        return LintResult(False, [f"Source exceeds {MAX_SOURCE_BYTES} bytes"])
    if source.count("\n") + 1 > MAX_SOURCE_LINES:
        return LintResult(False, [f"Source exceeds {MAX_SOURCE_LINES} lines"])

    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        return LintResult(False, [f"SyntaxError at line {exc.lineno}: {exc.msg}"])
    except RecursionError:
        return LintResult(False, ["Source exceeds Python parser recursion depth"])

    bound_err = _check_ast_bounds(tree)
    if bound_err:
        return LintResult(False, [bound_err])

    allowed_std = ALLOWED_TEST_STDLIB_MODULES if is_test else ALLOWED_PKG_STDLIB_MODULES
    violations: List[str] = []

    test_fn_count = 0
    assertion_count = 0

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top == "pkg":
                    if is_test and allowed_public_test_imports is not None:
                        if alias.name not in allowed_public_test_imports:
                            violations.append(
                                f"Test may only import declared public modules {sorted(allowed_public_test_imports.keys())}, got '{alias.name}'"
                            )
                    elif is_test and allowed_test_mod_set is not None:
                        if alias.name not in allowed_test_mod_set:
                            violations.append(
                                f"Test may only import public modules {sorted(allowed_test_mod_set)}, got '{alias.name}'"
                            )
                    elif allowed_pkg_modules is not None and alias.name not in allowed_pkg_modules and alias.name != "pkg":
                        violations.append(f"Unknown internal module '{alias.name}'")
                elif top not in allowed_std:
                    violations.append(f"Disallowed import '{alias.name}' at line {node.lineno}")

        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level and node.level > 0:
                if is_test:
                    violations.append("Relative imports are disallowed in regression tests")
                continue
            top = mod.split(".")[0] if mod else ""
            if top == "pkg":
                if is_test and allowed_public_test_imports is not None:
                    allowed_syms = allowed_public_test_imports.get(mod)
                    if allowed_syms is None:
                        violations.append(
                            f"Test import from private module '{mod}' is disallowed; use {sorted(allowed_public_test_imports.keys())}"
                        )
                    else:
                        for alias in node.names:
                            if alias.name == "*" or alias.name not in allowed_syms:
                                violations.append(
                                    f"Symbol '{alias.name}' from '{mod}' is not in declared public contract {sorted(allowed_syms)}"
                                )
                elif is_test and allowed_test_mod_set is not None:
                    if mod not in allowed_test_mod_set:
                        violations.append(
                            f"Test import from private module '{mod}' is disallowed; use {sorted(allowed_test_mod_set)}"
                        )
                    else:
                        for alias in node.names:
                            if alias.name == "*" or alias.name.startswith("_"):
                                violations.append(f"Wildcard or private symbol import '{alias.name}' disallowed")
                elif allowed_pkg_modules is not None and mod not in allowed_pkg_modules and mod != "pkg":
                    violations.append(f"Unknown internal module '{mod}'")
            elif top not in allowed_std:
                violations.append(f"Disallowed import from '{mod}' at line {node.lineno}")

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALL_NAMES:
                violations.append(f"Disallowed builtin call '{node.func.id}()' at line {node.lineno}")
            if is_test:
                if isinstance(node.func, ast.Attribute) and node.func.attr.startswith("assert"):
                    if node.func.attr == "assertTrue" and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value is True:
                        violations.append(f"Tautological assertTrue(True) at line {node.lineno}")
                    else:
                        assertion_count += 1

        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_INTERNAL_NAMES:
                violations.append(f"Disallowed internal runtime identifier '{node.id}' at line {node.lineno}")

        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_DUNDER_ATTRS:
                violations.append(f"Disallowed frame/dunder attribute '{node.attr}' at line {node.lineno}")

        elif isinstance(node, ast.Assert) and is_test:
            if isinstance(node.test, ast.Constant) and bool(node.test.value) is True:
                violations.append(f"Tautological 'assert True' at line {node.lineno}")
            else:
                assertion_count += 1

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and is_test:
            if node.name.startswith("test_"):
                test_fn_count += 1
            for dec in node.decorator_list:
                dec_src = ast.unparse(dec) if hasattr(ast, "unparse") else ""
                low_dec = dec_src.lower()
                if "skip" in low_dec or "expectedfailure" in low_dec:
                    violations.append(f"Skip/expectedFailure decorator disallowed in regression test at line {node.lineno}")

    if is_test:
        if test_fn_count == 0:
            violations.append("Regression test must define at least one 'test_*' method or function")
        if assertion_count == 0:
            violations.append("Regression test must execute at least one non-tautological assertion")

    return LintResult(len(violations) == 0, violations)


def extract_function_signatures(source: str) -> Dict[str, Dict[str, Any]]:
    """Extract top-level function and class method required/optional parameter signatures."""
    tree = ast.parse(source)
    sigs: Dict[str, Dict[str, Any]] = {}

    def _sig_for_fn(fn: ast.FunctionDef) -> Dict[str, Any]:
        pos_names = [a.arg for a in fn.args.args]
        if pos_names and pos_names[0] in ("self", "cls"):
            pos_names = pos_names[1:]
        n_defaults = len(fn.args.defaults)
        n_req = max(0, len(pos_names) - n_defaults)
        req_pos = pos_names[:n_req]
        opt_pos = pos_names[n_req:]
        req_kw = [a.arg for a in fn.args.kwonlyargs if fn.args.kw_defaults[fn.args.kwonlyargs.index(a)] is None]
        return {
            "required_positional": req_pos,
            "optional_positional": opt_pos,
            "required_kwonly": req_kw,
            "has_vararg": fn.args.vararg is not None,
            "has_kwarg": fn.args.kwarg is not None,
        }

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            sigs[node.name] = _sig_for_fn(node)
        elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and (item.name == "__init__" or not item.name.startswith("_")):
                    sigs[f"{node.name}.{item.name}"] = _sig_for_fn(item)
    return sigs


def check_signature_compatibility(
    baseline_sigs: Dict[str, Dict[str, Any]],
    candidate_source: str,
) -> List[str]:
    """Verify public entrypoints keep compatible required arity/names (adding optional args is allowed)."""
    try:
        cand_sigs = extract_function_signatures(candidate_source)
    except SyntaxError as exc:
        return [f"SyntaxError checking public signatures: {exc}"]

    breaks: List[str] = []
    for sym, expected in baseline_sigs.items():
        actual = cand_sigs.get(sym)
        if actual is None:
            breaks.append(f"Removed public symbol '{sym}'")
            continue
        exp_req = expected["required_positional"]
        act_req = actual["required_positional"]
        act_all_pos = act_req + actual["optional_positional"]
        # Candidate cannot require MORE positional arguments than baseline, and must accept baseline's positional args
        if len(act_req) > len(exp_req):
            breaks.append(f"Public symbol '{sym}' added required positional args: {act_req} vs {exp_req}")
            continue
        if len(act_all_pos) < len(exp_req) and not actual["has_vararg"]:
            breaks.append(f"Public symbol '{sym}' reduced accepted positional arity: {act_all_pos} vs {exp_req}")
            continue
        for i, exp_name in enumerate(exp_req):
            if i < len(act_all_pos) and act_all_pos[i] != exp_name:
                breaks.append(f"Public symbol '{sym}' renamed parameter '{exp_name}' -> '{act_all_pos[i]}'")
        if set(actual["required_kwonly"]) - set(expected["required_kwonly"]):
            added_kw = sorted(set(actual["required_kwonly"]) - set(expected["required_kwonly"]))
            breaks.append(f"Public symbol '{sym}' added required keyword-only parameters: {added_kw}")
    return breaks
