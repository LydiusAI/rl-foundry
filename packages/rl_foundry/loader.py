"""Dynamic loader for product modules and `module:Class` entrypoints under `products/<slug>/`."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from typing import Any


def load_product_module(repo_root: Path, slug: str, module_name: str) -> Any:
    """Import `products/<slug>/<module_name>.py` under a valid Python package namespace."""
    prod_dir = (repo_root / "products" / slug).resolve()
    if not prod_dir.is_dir():
        raise FileNotFoundError(f"Product directory not found: {prod_dir}")

    pkg_name = f"rl_foundry_product_{slug.replace('-', '_')}"
    if pkg_name not in sys.modules:
        pkg_spec = importlib.util.spec_from_loader(pkg_name, loader=None)
        pkg_mod = importlib.util.module_from_spec(pkg_spec)
        pkg_mod.__path__ = [str(prod_dir)]
        sys.modules[pkg_name] = pkg_mod

    full_name = f"{pkg_name}.{module_name}"
    target_file = prod_dir / f"{module_name}.py"
    if not target_file.is_file():
        raise FileNotFoundError(f"Module file not found: {target_file}")

    spec = importlib.util.spec_from_file_location(full_name, target_file)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_entrypoint(repo_root: Path, slug: str, entrypoint: str) -> Any:
    """Resolve `module_file:SymbolName` or `products.<pkg>.<module_file>:SymbolName` cleanly."""
    if ":" not in entrypoint:
        raise ValueError(f"Invalid entrypoint '{entrypoint}'. Expected '<module>:<Symbol>'.")
    mod_path, attr_name = entrypoint.rsplit(":", 1)
    module_file = mod_path.split(".")[-1]
    mod = load_product_module(repo_root, slug, module_file)
    if not hasattr(mod, attr_name):
        raise AttributeError(f"Symbol '{attr_name}' not found in products/{slug}/{module_file}.py")
    return getattr(mod, attr_name)
