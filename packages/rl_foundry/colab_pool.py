"""Multi-account Google Colab CLI pool discovery, live slot/CU probing, and automatic failover."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Dict, List, Optional

from .storage import StorageManager

MAX_GPU_SLOTS_PER_ACCOUNT = 3

_BALANCE_RE = re.compile(r"Current balance:\s*([0-9]+(?:\.[0-9]+)?)\s*compute units", re.IGNORECASE)
_RATE_RE = re.compile(r"Usage rate:\s*([0-9]+(?:\.[0-9]+)?)/hr", re.IGNORECASE)
_ACTIVE_RE = re.compile(r"Active assignments:\s*([0-9]+)", re.IGNORECASE)


def _check_primary_oauth_keyring() -> bool:
    try:
        import keyring  # type: ignore[import-not-found]

        return bool(keyring.get_password("google-colab-cli", "oauth_token"))
    except Exception:
        return False


def discover_colab_accounts(repo_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Discover configured Google Colab CLI accounts without exposing tokens or personal emails."""
    sm = StorageManager(repo_root)
    mirror = sm.mirror_root()
    colab_cfg_dir = Path.home() / ".config" / "colab-cli"

    accounts: List[Dict[str, Any]] = [
        {
            "id": "acct1",
            "role": "primary",
            "auth": "oauth2",
            "configured": _check_primary_oauth_keyring(),
            "config_path": str(colab_cfg_dir / "sessions.json"),
            "adc_credentials_path": None,
            "cli_args": [],
            "powershell_prefix": "colab",
        }
    ]

    # Secondary isolated ADC account(s) stored in off-repo Drive vault (`secrets/colab_acct2_adc.json`, etc.)
    explicit_acct2 = os.environ.get("COLAB_ACCT2_ADC_JSON", "").strip()
    acct2_adc = Path(explicit_acct2) if explicit_acct2 else (
        (mirror / "secrets" / "colab_acct2_adc.json") if mirror is not None else None
    )
    acct2_sessions = colab_cfg_dir / "sessions-acct2.json"
    acct2_adc_str = str(acct2_adc) if acct2_adc is not None else r"colab_acct2_adc.json"
    accounts.append(
        {
            "id": "acct2",
            "role": "failover",
            "auth": "adc",
            "configured": bool(acct2_adc is not None and acct2_adc.is_file()),
            "config_path": str(acct2_sessions),
            "adc_credentials_path": acct2_adc_str,
            "cli_args": ["--auth", "adc", "--config", str(acct2_sessions)],
            "powershell_prefix": (
                f'$env:GOOGLE_APPLICATION_CREDENTIALS="{acct2_adc_str}"; '
                r'colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\sessions-acct2.json"'
            ),
        }
    )

    if mirror is not None and (mirror / "secrets").is_dir():
        for extra_idx in range(3, 6):
            extra_adc = mirror / "secrets" / f"colab_acct{extra_idx}_adc.json"
            if extra_adc.is_file():
                extra_sessions = colab_cfg_dir / f"sessions-acct{extra_idx}.json"
                accounts.append(
                    {
                        "id": f"acct{extra_idx}",
                        "role": "failover",
                        "auth": "adc",
                        "configured": True,
                        "config_path": str(extra_sessions),
                        "adc_credentials_path": str(extra_adc),
                        "cli_args": ["--auth", "adc", "--config", str(extra_sessions)],
                        "powershell_prefix": (
                            f'$env:GOOGLE_APPLICATION_CREDENTIALS="{extra_adc}"; '
                            rf'colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\sessions-acct{extra_idx}.json"'
                        ),
                    }
                )

    return accounts


def _probe_single_account(acct: Dict[str, Any], timeout_s: int = 30) -> Dict[str, Any]:
    out = dict(acct)
    # Remove concrete local home path from serialized output so output is machine-agnostic
    out.pop("config_path", None)
    out.pop("cli_args", None)
    if not acct.get("configured"):
        out["online_ok"] = False
        out["reason"] = "not_configured"
        return out

    colab_bin = shutil.which("colab")
    if not colab_bin:
        out["online_ok"] = False
        out["reason"] = "colab_cli_not_in_path"
        return out

    env = dict(os.environ)
    if acct["auth"] == "adc" and acct.get("adc_credentials_path"):
        env["GOOGLE_APPLICATION_CREDENTIALS"] = str(acct["adc_credentials_path"])
    else:
        env.pop("GOOGLE_APPLICATION_CREDENTIALS", None)

    cmd = [colab_bin, *acct.get("cli_args", []), "usage"]
    try:
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
    except Exception as exc:
        out["online_ok"] = False
        out["reason"] = f"probe_error: {exc}"
        return out

    combined = f"{proc.stdout or ''}\n{proc.stderr or ''}"
    m_bal = _BALANCE_RE.search(combined)
    m_rate = _RATE_RE.search(combined)
    m_act = _ACTIVE_RE.search(combined)
    if proc.returncode != 0 or not m_bal or not m_act:
        out["online_ok"] = False
        out["reason"] = f"exit_{proc.returncode}"
        return out

    balance_cu = float(m_bal.group(1))
    usage_rate = float(m_rate.group(1)) if m_rate else 0.0
    active = int(m_act.group(1))
    free_slots = max(0, MAX_GPU_SLOTS_PER_ACCOUNT - active)

    out["online_ok"] = True
    out["balance_cu"] = round(balance_cu, 2)
    out["usage_rate_per_hr"] = round(usage_rate, 2)
    out["active_assignments"] = active
    out["max_gpu_slots"] = MAX_GPU_SLOTS_PER_ACCOUNT
    out["free_gpu_slots"] = free_slots
    out["at_capacity"] = active >= MAX_GPU_SLOTS_PER_ACCOUNT
    return out


def probe_colab_pool(
    repo_root: Optional[Path] = None,
    *,
    online: bool = False,
    min_slots: int = 1,
    min_cu: float = 25.0,
) -> Dict[str, Any]:
    """Inspect all configured Colab accounts and select the best account with automatic failover."""
    discovered = discover_colab_accounts(repo_root)
    configured_n = sum(1 for a in discovered if a.get("configured"))

    if not online:
        sanitized = []
        for a in discovered:
            item = {k: v for k, v in a.items() if k not in ("config_path", "cli_args")}
            sanitized.append(item)
        return {
            "configured_accounts": configured_n,
            "max_gpu_slots_per_account": MAX_GPU_SLOTS_PER_ACCOUNT,
            "total_pool_gpu_capacity": configured_n * MAX_GPU_SLOTS_PER_ACCOUNT,
            "online_probed": False,
            "accounts": sanitized,
        }

    probed = [_probe_single_account(a, timeout_s=45) for a in discovered]

    total_free = sum(int(a.get("free_gpu_slots", 0)) for a in probed if a.get("online_ok"))
    total_cu = round(sum(float(a.get("balance_cu", 0.0)) for a in probed if a.get("online_ok")), 2)

    recommended: Optional[Dict[str, Any]] = None
    # 1. Prefer primary order among accounts meeting both min_slots and min_cu
    for a in probed:
        if (
            a.get("online_ok")
            and int(a.get("free_gpu_slots", 0)) >= max(1, int(min_slots))
            and float(a.get("balance_cu", 0.0)) >= float(min_cu)
        ):
            recommended = a
            break

    # 2. Fallback: any healthy account with at least 1 free slot and highest (free_slots, balance_cu)
    if recommended is None:
        candidates = [
            a for a in probed
            if a.get("online_ok") and int(a.get("free_gpu_slots", 0)) > 0 and float(a.get("balance_cu", 0.0)) >= float(min_cu)
        ]
        if candidates:
            recommended = max(candidates, key=lambda x: (int(x["free_gpu_slots"]), float(x["balance_cu"])))

    return {
        "configured_accounts": configured_n,
        "online_probed": True,
        "total_free_gpu_slots": total_free,
        "total_balance_cu": total_cu,
        "recommended_account": recommended["id"] if recommended else None,
        "failover_active": bool(recommended and recommended["id"] != "acct1"),
        "recommended_powershell_prefix": recommended["powershell_prefix"] if recommended else None,
        "accounts": probed,
    }
