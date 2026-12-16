"""Cross-platform Tier 0 / Tier 1 / Tier 2 storage path resolver and disk guard."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any, Dict, Optional


class StorageManager:
    """Resolves artifact paths across Windows Drive mirror, Colab, and Linux CI."""

    def __init__(self, repo_root: Optional[Path] = None):
        self.repo_root = (repo_root or Path(__file__).resolve().parents[2]).resolve()
        cfg_path = self.repo_root / "config" / "storage.json"
        self.config: Dict[str, Any] = json.loads(cfg_path.read_text(encoding="utf-8"))

    def is_colab(self) -> bool:
        return "COLAB_RELEASE_TAG" in os.environ or Path("/content").is_dir()

    def mirror_root(self) -> Optional[Path]:
        env_override = os.environ.get("RL_FOUNDRY_MIRROR_ROOT")
        if env_override:
            return Path(env_override)
        if self.is_colab():
            p = Path(self.config["colab_drive_mirror_root"])
            return p if p.parent.exists() else None
        if sys.platform == "win32":
            p = Path(self.config["windows_drive_mirror_root"])
            return p if p.parent.exists() else None
        return None

    def artifacts_dir(self, product_slug: str, create: bool = False) -> Path:
        """Resolve heavy-artifact directory without storing heavy data inside the local repo."""
        mirror = self.mirror_root()
        if mirror is not None:
            target = mirror / "artifacts" / product_slug
        else:
            # CI / headless Linux fallback outside repo tree
            target = Path(tempfile.gettempdir()) / "rl-foundry-artifacts" / product_slug
        if create:
            for sub in ("datasets", "checkpoints", "eval_traces", "exports"):
                (target / sub).mkdir(parents=True, exist_ok=True)
        return target

    def local_disk_status(self) -> Dict[str, Any]:
        usage = shutil.disk_usage(self.repo_root)
        free_gb = round(usage.free / (1024 ** 3), 2)
        min_free = float(self.config.get("min_local_free_gb", 15.0))
        mirror = self.mirror_root()
        return {
            "repo_root": str(self.repo_root),
            "free_gb": free_gb,
            "min_free_gb": min_free,
            "disk_healthy": free_gb >= min_free,
            "mirror_available": mirror is not None and mirror.parent.exists(),
            "mirror_root": str(mirror) if mirror is not None else None,
        }

    def is_forbidden_local_path(self, target_path: Path) -> Optional[str]:
        """Return reason string if `target_path` violates Tier 0 local-repo disk policy."""
        try:
            resolved = target_path.resolve()
            rel = resolved.relative_to(self.repo_root)
        except ValueError:
            return None  # Outside local repo

        parts_lower = {p.lower() for p in rel.parts}
        for forbidden_dir in self.config.get("forbidden_local_dirs", []):
            if forbidden_dir.lower() in parts_lower:
                return f"Forbidden local directory '{forbidden_dir}' inside C:\\ repo; use Google Drive mirror or Colab."

        name_lower = rel.name.lower()
        for ext in self.config.get("forbidden_local_extensions", []):
            if name_lower.endswith(ext.lower()):
                return f"Forbidden heavy/binary extension '{ext}' inside local repo; store in Google Drive mirror or HuggingFace Hub."

        return None


def resolve_hf_token(repo_root: Optional[Path] = None, export_env: bool = True) -> str:
    """Resolve Hugging Face token from env, ~/.cache/huggingface/token, Windows User Registry, or Drive vault.

    Never logs or prints the token value. Optionally exports `HF_TOKEN` and `HUGGING_FACE_HUB_TOKEN`
    into `os.environ` for child subprocesses (such as `colab exec` or `huggingface_hub`).
    """
    tok = (os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN") or "").strip()

    if not tok:
        cache_file = Path.home() / ".cache" / "huggingface" / "token"
        if cache_file.is_file():
            tok = cache_file.read_text(encoding="utf-8", errors="ignore").strip()

    if not tok and sys.platform == "win32":
        try:
            import winreg  # type: ignore[import-not-found]

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                val, _ = winreg.QueryValueEx(key, "HF_TOKEN")
                if isinstance(val, str):
                    tok = val.strip()
        except OSError:
            pass

    if not tok:
        try:
            sm = StorageManager(repo_root)
            mirror = sm.mirror_root()
            if mirror is not None:
                vault_tok = mirror / "secrets" / "hf_token.txt"
                if vault_tok.is_file():
                    tok = vault_tok.read_text(encoding="utf-8", errors="ignore").strip()
        except Exception:
            pass

    if tok and export_env:
        os.environ["HF_TOKEN"] = tok
        os.environ["HUGGING_FACE_HUB_TOKEN"] = tok
    return tok


def resolve_github_token(repo_root: Optional[Path] = None, export_env: bool = True) -> str:
    """Resolve GitHub token from env, Windows User Registry, or off-repo Drive vault.

    Never logs or prints the token value. Optionally exports `GH_TOKEN` and `GITHUB_TOKEN`
    into `os.environ` for child subprocesses and GitHub API calls.
    """
    tok = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()

    if not tok and sys.platform == "win32":
        try:
            import winreg  # type: ignore[import-not-found]

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                for name in ("GH_TOKEN", "GITHUB_TOKEN"):
                    try:
                        val, _ = winreg.QueryValueEx(key, name)
                        if isinstance(val, str) and val.strip():
                            tok = val.strip()
                            break
                    except OSError:
                        continue
        except OSError:
            pass

    if not tok:
        try:
            sm = StorageManager(repo_root)
            mirror = sm.mirror_root()
            if mirror is not None:
                vault_tok = mirror / "secrets" / "gh_token.txt"
                if vault_tok.is_file():
                    tok = vault_tok.read_text(encoding="utf-8", errors="ignore").strip()
        except Exception:
            pass

    if tok and export_env:
        os.environ["GH_TOKEN"] = tok
        os.environ["GITHUB_TOKEN"] = tok
    return tok
