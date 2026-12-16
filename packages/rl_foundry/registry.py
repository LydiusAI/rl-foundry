"""Race-free product catalog synthesis, atomic writes, and non-double-counting CU ledger."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Optional, Tuple
import uuid

REQUIRED_PRODUCT_KEYS = {
    "slug",
    "name",
    "kind",
    "version",
    "status",
    "summary",
    "license_code",
    "license_data",
    "provenance",
    "links",
}
VALID_KINDS = {"environment", "benchmark", "dataset", "model"}
VALID_STATUSES = {"idea", "design", "alpha", "audited", "trained", "released", "archived"}
AUDIT_REQUIRED_STATUSES = {"audited", "trained", "released"}


def atomic_write_text(path: Path, content: str, encoding: str = "utf-8") -> None:
    """Write text atomically via same-directory temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def discover_products(repo_root: Path) -> List[Dict[str, Any]]:
    products_dir = repo_root / "products"
    items: List[Dict[str, Any]] = []
    if not products_dir.is_dir():
        return items
    for child in sorted(products_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("_"):
            continue
        manifest = child / "product.json"
        if manifest.is_file():
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data["_path"] = str(child.relative_to(repo_root)).replace("\\", "/")
            items.append(data)
    return items


def validate_product_manifest(manifest: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    missing = REQUIRED_PRODUCT_KEYS - set(manifest.keys())
    if missing:
        errors.append(f"Missing required keys: {sorted(missing)}")
    kind = manifest.get("kind")
    status = manifest.get("status")
    if kind not in VALID_KINDS:
        errors.append(f"Invalid kind '{kind}' (allowed: {sorted(VALID_KINDS)})")
    if status not in VALID_STATUSES:
        errors.append(f"Invalid status '{status}' (allowed: {sorted(VALID_STATUSES)})")
    prov = manifest.get("provenance", {})
    if not isinstance(prov, dict) or prov.get("clean_room_attested") is not True:
        errors.append("provenance.clean_room_attested must be true")
    # Strict status gate: audited/trained/released environments MUST expose valid entrypoints
    if kind in ("environment", "benchmark") and status in AUDIT_REQUIRED_STATUSES:
        eps = manifest.get("entrypoints", {})
        if not isinstance(eps, dict) or not eps.get("env_module") or not eps.get("generator_module"):
            errors.append(
                f"Status '{status}' for {kind} requires entrypoints.env_module and entrypoints.generator_module"
            )
    return errors


def build_catalog_payload(repo_root: Path) -> Dict[str, Any]:
    products = discover_products(repo_root)
    clean_products = []
    for item in products:
        copy = {k: v for k, v in item.items() if not k.startswith("_")}
        copy["path"] = item["_path"]
        clean_products.append(copy)
    return {
        "schema_version": 1,
        "product_count": len(clean_products),
        "products": clean_products,
    }


def sync_catalog(repo_root: Path, check_only: bool = False) -> Tuple[Dict[str, Any], bool]:
    """Synthesize `registry/catalog.json` atomically; returns `(catalog, changed_or_drifted)`."""
    catalog = build_catalog_payload(repo_root)
    rendered = json.dumps(catalog, indent=2) + "\n"
    out = repo_root / "registry" / "catalog.json"
    existing = out.read_text(encoding="utf-8") if out.is_file() else ""
    drifted = existing != rendered
    if not check_only and drifted:
        atomic_write_text(out, rendered)
    return catalog, drifted


def record_cu_run(
    repo_root: Path,
    product_slug: str,
    gpu: str,
    cu_estimated: float,
    cu_actual: Optional[float] = None,
    notes: str = "",
    run_id: Optional[str] = None,
    max_cu: Optional[float] = None,
) -> Path:
    """Create or update an atomic per-run CU record (updates via `run_id` prevent double counting)."""
    if max_cu is not None and float(cu_estimated) > float(max_cu):
        raise ValueError(
            f"Pre-flight CU gate blocked run: estimated {cu_estimated} CU exceeds --max-cu {max_cu}."
        )
    runs_dir = repo_root / "registry" / "cu_runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    if run_id:
        path = runs_dir / f"{run_id}.json"
        if path.is_file():
            payload = json.loads(path.read_text(encoding="utf-8"))
            if cu_actual is not None:
                payload["cu_actual"] = round(float(cu_actual), 2)
            if notes:
                payload["notes"] = notes
            payload["updated_utc"] = datetime.now(timezone.utc).isoformat()
            atomic_write_text(path, json.dumps(payload, indent=2) + "\n")
            return path
    else:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        run_id = f"{ts}_{product_slug}_{uuid.uuid4().hex[:6]}"
        path = runs_dir / f"{run_id}.json"

    payload = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "product_slug": product_slug,
        "gpu": gpu,
        "cu_estimated": round(float(cu_estimated), 2),
        "cu_actual": round(float(cu_actual), 2) if cu_actual is not None else None,
        "notes": notes,
    }
    atomic_write_text(path, json.dumps(payload, indent=2) + "\n")
    return path


def summarize_cu_spend(repo_root: Path) -> Dict[str, Any]:
    runs_dir = repo_root / "registry" / "cu_runs"
    total_actual = 0.0
    total_estimated = 0.0
    by_product: Dict[str, float] = {}
    run_count = 0
    if runs_dir.is_dir():
        for f in sorted(runs_dir.glob("*.json")):
            data = json.loads(f.read_text(encoding="utf-8"))
            run_count += 1
            est = float(data.get("cu_estimated", 0.0))
            act = float(data["cu_actual"]) if data.get("cu_actual") is not None else est
            total_estimated += est
            total_actual += act
            slug = data.get("product_slug", "unknown")
            by_product[slug] = round(by_product.get(slug, 0.0) + act, 2)
    return {
        "run_count": run_count,
        "total_cu_estimated": round(total_estimated, 2),
        "total_cu_accounted": round(total_actual, 2),
        "by_product": by_product,
    }
