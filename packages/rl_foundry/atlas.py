"""Agent-first RL Knowledge & Research Atlas: parallel multilingual harvester, compiler, and FTS5/BM25 index.

Pure Python 3.12 stdlib implementation enforcing RL Foundry Disk-First Laws:
- Zero external dependencies on `C:\\` (`urllib`, `xml.etree`, `html.parser`, `sqlite3`, `json`).
- Raw harvest payloads route to Tier 1 (`G:\\My Drive\\rl-foundry-mirror\\atlas\\raw\\`) or `%TEMP%`.
- Atomic per-entry JSON source of truth under `docs/atlas/entries/<YYYY-MM>/<id>.json`.
- Deterministic compilation of `docs/atlas/ATLAS.md` + `docs/atlas/domains/*.md` with exact fixed-point
  line-range jump maps (`L<start>-L<end>`) and strict `< 1.4 MB` per-file size caps (`< 2.0 MB` studio limit).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import email.utils
import gzip
import hashlib
import html
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import ssl
import tempfile
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from .hygiene import EMOJI_PATTERN, load_private_blocklist, scan_text_for_leaks
from .registry import atomic_write_text
from .storage import StorageManager, resolve_github_token

USER_AGENT = "Lydius-RLFoundry-Atlas/1.0 (+https://github.com/LydiusAI; research-harvester)"
MAX_SHARD_BYTES = 1_400_000  # Safely under 2.0 MB local_repo_max_file_mb cap
MAX_MASTER_CARDS = 90

DOMAIN_SPECS: Tuple[Tuple[str, str, str], ...] = (
    ("01", "post-training-objectives", "Post-Training & RL Objectives (GRPO, DAPO, Dr.GRPO, GSPO, RLOO, PPO)"),
    ("02", "verifiers-and-reward-hacking", "Deterministic Verifiers, RLVR Rubrics & Anti-Reward-Hacking"),
    ("03", "multiturn-tool-and-budget-rl", "Multi-Turn Tool-Use, MCP & Compute/Budget-Aware RL"),
    ("04", "synthetic-tasks-and-curriculum", "Synthetic Task Generation, Curriculum, Self-Play & OOD Transfer"),
    ("05", "colab-gpu-recipes-and-frameworks", "1.5B-14B GPU Recipes & RL Stacks (TRL, Unsloth, VeRL, Prime-RL, Atropos)"),
    ("06", "evaluation-and-contamination", "Benchmark Hygiene, Anti-Contamination & Statistical Evaluation"),
    ("07", "internal-lab-lessons", "Lydius Empirical Lab Lessons, Failure Post-Mortems & CU Benchmarks"),
)
DOMAIN_TO_NUM: Dict[str, str] = {slug: num for num, slug, _ in DOMAIN_SPECS}
DOMAIN_TO_TITLE: Dict[str, str] = {slug: title for _, slug, title in DOMAIN_SPECS}
VALID_DOMAINS = tuple(slug for _, slug, _ in DOMAIN_SPECS)

VALID_STAGES: Tuple[str, ...] = (
    "env-design",
    "verifier",
    "generator",
    "sft-coldstart",
    "colab-rl",
    "eval",
    "audit",
)
VALID_KINDS: Tuple[str, ...] = (
    "paper",
    "lab_post",
    "framework_release",
    "community_recipe",
    "internal_lesson",
)
VALID_PRIORITIES: Tuple[str, ...] = ("canonical", "P0", "P1", "P2")
VALID_STATUSES: Tuple[str, ...] = ("canonical", "queued", "testing", "validated", "rejected", "reference")
VALID_LANGS: Tuple[str, ...] = ("en", "zh", "ja", "ko", "fr", "de", "multi")

REQUIRED_ENTRY_KEYS = {
    "id",
    "title",
    "kind",
    "domain",
    "applicable_stages",
    "priority",
    "experiment_status",
    "source_url",
    "source_name",
    "published_date",
    "agent_directive",
    "mechanism_and_math",
    "tags",
}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{4,96}$")
ARXIV_ID_RE = re.compile(r"(?:arxiv\.org/(?:abs|pdf|html)/|arXiv:)(\d{4}\.\d{4,5})(?:v\d+)?", re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_+.-]{1,40}")

# Multilingual relevance scoring taxonomy (English + Chinese + Japanese + Korean + French)
DEFAULT_HIGH_WEIGHT_TERMS: Tuple[Tuple[str, float], ...] = (
    ("rlvr", 5.0),
    ("verifiable reward", 5.0),
    ("verifiable rewards", 5.0),
    ("grpo", 4.8),
    ("dr.grpo", 5.2),
    ("drgrpo", 5.2),
    ("dapo", 5.0),
    ("gspo", 4.8),
    ("cispo", 4.8),
    ("rloo", 4.2),
    ("reinforce++", 4.5),
    ("reward hacking", 5.0),
    ("reward-hacking", 5.0),
    ("process reward", 4.0),
    ("prm", 3.2),
    ("multi-turn reinforcement", 4.8),
    ("multi-turn rl", 4.8),
    ("agentic rl", 4.8),
    ("agentic reinforcement", 4.8),
    ("tool-use rl", 4.8),
    ("tool-calling", 3.4),
    ("tool use", 2.8),
    ("model context protocol", 3.4),
    ("mcp", 2.6),
    ("post-training", 4.0),
    ("post training", 3.6),
    ("test-time compute", 3.8),
    ("compute-optimal", 3.6),
    ("budget-aware", 4.2),
    ("token budget", 3.8),
    ("verifier", 4.0),
    ("verifiers", 4.0),
    ("rubric", 3.5),
    ("curriculum learning", 3.4),
    ("self-play", 3.4),
    ("synthetic environment", 4.5),
    ("rl environment", 4.5),
    ("anti-contamination", 4.2),
    ("data contamination", 3.4),
    ("entropy collapse", 4.5),
    ("advantage normalization", 4.5),
    ("length bias", 4.5),
    ("unsloth", 4.0),
    ("trl", 3.4),
    ("verl", 4.2),
    ("prime-rl", 4.5),
    ("atropos", 4.2),
    ("skyrl", 4.2),
    ("openrlhf", 4.0),
    ("swe-bench", 3.0),
    ("terminal-bench", 3.5),
    ("tau-bench", 3.5),
    # Chinese (zh)
    ("强化学习", 4.2),
    ("可验证奖励", 5.2),
    ("后训练", 4.4),
    ("奖励模型", 3.8),
    ("奖励黑客", 5.0),
    ("多轮", 3.4),
    ("工具调用", 3.8),
    ("智能体", 3.0),
    ("思维链", 3.2),
    ("推理模型", 3.6),
    ("课程学习", 3.5),
    ("合成数据", 3.2),
    # Japanese (ja)
    ("強化学習", 4.2),
    ("事後学習", 4.4),
    ("検証可能な報酬", 5.2),
    ("報酬ハッキング", 5.0),
    ("エージェント", 2.8),
    ("ツール呼び出し", 3.8),
    ("マルチターン", 3.5),
    ("推論", 2.6),
    # Korean (ko)
    ("강화학습", 4.2),
    ("사후학습", 4.4),
    ("보상", 3.0),
    ("에이전트", 2.8),
    ("추론", 2.6),
    # French (fr)
    ("apprentissage par renforcement", 4.2),
    ("post-entraînement", 4.2),
    ("récompense vérifiable", 5.0),
)

DEFAULT_MEDIUM_WEIGHT_TERMS: Tuple[Tuple[str, float], ...] = (
    ("reinforcement learning", 2.8),
    ("policy gradient", 3.0),
    ("kl divergence", 2.6),
    ("rollout", 2.6),
    ("lora", 2.2),
    ("qlora", 2.2),
    ("vllm", 2.4),
    ("reasoning", 2.0),
    ("chain-of-thought", 2.2),
    ("pass@k", 2.8),
    ("benchmark", 1.8),
    ("evaluation", 1.5),
    ("agent", 1.6),
    ("fine-tuning", 1.8),
    ("sft", 2.0),
    ("dpo", 2.2),
    ("ppo", 2.6),
)

NEGATIVE_NOISE_TERMS: Tuple[Tuple[str, float], ...] = (
    ("cryptocurrency", -5.0),
    ("webinar registration", -4.0),
    ("hiring now", -3.5),
    ("career spotlight", -4.0),
    ("medical imaging segmentation", -3.0),
    ("protein folding crystal", -2.5),
    ("text-to-3d mesh", -3.0),
)


class _TextExtractor(HTMLParser):
    """Lightweight stdlib HTML-to-text & metadata parser."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: List[str] = []
        self.meta: Dict[str, str] = {}
        self.text_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg", "nav", "footer", "header"):
            self._skip_depth += 1
            return
        if t == "title":
            self._in_title = True
        elif t == "meta":
            ad = {k.lower(): (v or "") for k, v in attrs if k}
            key = ad.get("name") or ad.get("property") or ""
            content = ad.get("content", "").strip()
            if key and content and key.lower() not in self.meta:
                self.meta[key.lower()] = content
        elif t == "time":
            ad = {k.lower(): (v or "") for k, v in attrs if k}
            dt = ad.get("datetime", "").strip()
            if dt and "time_datetime" not in self.meta:
                self.meta["time_datetime"] = dt

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg", "nav", "footer", "header") and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
            return
        if self._skip_depth == 0:
            cleaned = data.strip()
            if cleaned:
                self.text_parts.append(cleaned)


def strip_html(raw: str, max_chars: int = 2000) -> str:
    """Strip HTML tags/entities into single-spaced clean text."""
    if not raw:
        return ""
    if "<" not in raw and "&" not in raw:
        text = WHITESPACE_RE.sub(" ", raw).strip()
        return text[:max_chars]
    parser = _TextExtractor()
    try:
        parser.feed(raw)
        parser.close()
        joined = " ".join(parser.text_parts)
    except Exception:
        joined = re.sub(r"<[^>]+>", " ", html.unescape(raw))
    clean = WHITESPACE_RE.sub(" ", joined).strip()
    return clean[:max_chars]


def sanitize_atlas_text(text: str) -> str:
    """Normalize punctuation and strip em-dashes/pictographic emojis for clean agent consumption."""
    if not text:
        return ""
    cleaned = text.replace("\u2014", " -- ").replace("\r\n", "\n").replace("\r", "\n")
    cleaned = EMOJI_PATTERN.sub("", cleaned)
    return cleaned.strip()


def _sanitize_value(val: Any) -> Any:
    if isinstance(val, str):
        return sanitize_atlas_text(val)
    if isinstance(val, list):
        return [_sanitize_value(v) for v in val]
    if isinstance(val, dict):
        return {str(k): _sanitize_value(v) for k, v in val.items()}
    return val


def canonicalize_url(url: str) -> str:
    """Normalize URLs and strip tracking query parameters for reliable deduplication."""
    raw = (url or "").strip()
    if not raw:
        return ""
    arxiv_m = ARXIV_ID_RE.search(raw)
    if arxiv_m:
        return f"https://arxiv.org/abs/{arxiv_m.group(1)}"
    try:
        parsed = urllib.parse.urlsplit(raw)
    except Exception:
        return raw
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = parsed.path.rstrip("/") or "/"
    kept_q: List[Tuple[str, str]] = []
    for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=False):
        kl = k.lower()
        if kl.startswith("utm_") or kl in ("ref", "source", "fbclid", "gclid", "s"):
            continue
        kept_q.append((k, v))
    query = urllib.parse.urlencode(sorted(kept_q))
    return urllib.parse.urlunsplit((scheme, netloc, path, query, ""))


def candidate_uid(url: str, title: str = "") -> str:
    """Compute a short deterministic deduplication ID (`arxiv:<id>` or `url:<sha1[:14]>`)."""
    arxiv_m = ARXIV_ID_RE.search(url or "") or ARXIV_ID_RE.search(title or "")
    if arxiv_m:
        return f"arxiv:{arxiv_m.group(1)}"
    canon = canonicalize_url(url) or (title or "").strip().lower()
    digest = hashlib.sha1(canon.encode("utf-8", errors="ignore")).hexdigest()[:14]
    return f"url:{digest}"


def parse_any_datetime(raw: str) -> Optional[datetime]:
    """Parse ISO-8601, RFC-2822, or YYYY-MM-DD timestamps into UTC-aware datetime."""
    val = (raw or "").strip()
    if not val:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}$", val):
        try:
            return datetime.strptime(val, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    iso_cand = val.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(iso_cand)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass
    try:
        dt2 = email.utils.parsedate_to_datetime(val)
        if dt2.tzinfo is None:
            dt2 = dt2.replace(tzinfo=timezone.utc)
        return dt2.astimezone(timezone.utc)
    except Exception:
        pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", val)
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def atlas_dir(repo_root: Path) -> Path:
    return repo_root / "docs" / "atlas"


def load_atlas_state(repo_root: Path) -> Dict[str, Any]:
    path = atlas_dir(repo_root) / "state.json"
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("schema_version", 1)
                data.setdefault("last_harvest_utc", None)
                data.setdefault("last_build_utc", None)
                data.setdefault("etags", {})
                data.setdefault("seen_ids", [])
                return data
        except Exception:
            pass
    return {
        "schema_version": 1,
        "last_harvest_utc": None,
        "last_build_utc": None,
        "etags": {},
        "seen_ids": [],
    }


def save_atlas_state(repo_root: Path, state: Dict[str, Any]) -> Path:
    # Keep seen_ids bounded to most recent 8,000 IDs (~180 KB) so state.json stays tiny forever
    seen = list(dict.fromkeys(str(x) for x in state.get("seen_ids", []) if x))
    if len(seen) > 8000:
        seen = seen[-8000:]
    payload = {
        "schema_version": 1,
        "last_harvest_utc": state.get("last_harvest_utc"),
        "last_build_utc": state.get("last_build_utc"),
        "etags": dict(sorted((str(k), str(v)) for k, v in (state.get("etags") or {}).items() if v)),
        "seen_ids": seen,
    }
    out = atlas_dir(repo_root) / "state.json"
    atomic_write_text(out, json.dumps(payload, indent=2) + "\n")
    return out


def load_sources_config(repo_root: Path) -> Dict[str, Any]:
    cfg_path = repo_root / "config" / "atlas_sources.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing atlas source configuration: {cfg_path}")
    return json.loads(cfg_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Entry Validation, Persistence & Discovery
# ---------------------------------------------------------------------------

def normalize_and_validate_entry(
    repo_root: Path,
    raw_entry: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[str]]:
    """Sanitize and validate an Atlas entry dict against schema and repo leak rules."""
    entry: Dict[str, Any] = _sanitize_value(dict(raw_entry))
    errors: List[str] = []

    missing = REQUIRED_ENTRY_KEYS - set(entry.keys())
    if missing:
        errors.append(f"Missing required keys: {sorted(missing)}")

    eid = str(entry.get("id", "")).strip().lower()
    entry["id"] = eid
    if not SLUG_ID_RE.match(eid):
        errors.append(f"Invalid entry id '{eid}' (use lowercase alphanumeric + hyphens, 5..97 chars)")

    entry["title"] = str(entry.get("title", "")).strip()
    if len(entry["title"]) < 5:
        errors.append("Entry 'title' must be at least 5 characters")

    entry["lang_origin"] = str(entry.get("lang_origin", "en")).strip().lower() or "en"
    if entry["lang_origin"] not in VALID_LANGS:
        errors.append(f"Invalid lang_origin '{entry['lang_origin']}' (allowed: {VALID_LANGS})")

    if entry.get("original_title"):
        entry["original_title"] = str(entry["original_title"]).strip()
    else:
        entry.pop("original_title", None)

    if entry.get("kind") not in VALID_KINDS:
        errors.append(f"Invalid kind '{entry.get('kind')}' (allowed: {VALID_KINDS})")

    if entry.get("domain") not in VALID_DOMAINS:
        errors.append(f"Invalid domain '{entry.get('domain')}' (allowed: {VALID_DOMAINS})")

    stages = entry.get("applicable_stages")
    if not isinstance(stages, list) or not stages:
        errors.append("applicable_stages must be a non-empty list")
    else:
        norm_stages = [str(s).strip() for s in stages if str(s).strip()]
        bad_stages = [s for s in norm_stages if s not in VALID_STAGES]
        if bad_stages:
            errors.append(f"Invalid applicable_stages {bad_stages} (allowed: {VALID_STAGES})")
        entry["applicable_stages"] = list(dict.fromkeys(norm_stages))

    if entry.get("priority") not in VALID_PRIORITIES:
        errors.append(f"Invalid priority '{entry.get('priority')}' (allowed: {VALID_PRIORITIES})")

    if entry.get("experiment_status") not in VALID_STATUSES:
        errors.append(f"Invalid experiment_status '{entry.get('experiment_status')}' (allowed: {VALID_STATUSES})")

    pub = str(entry.get("published_date", "")).strip()[:10]
    entry["published_date"] = pub
    if not DATE_RE.match(pub):
        errors.append(f"published_date must be YYYY-MM-DD (got '{pub}')")

    ing = str(entry.get("ingested_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()[:10]
    entry["ingested_date"] = ing
    if not DATE_RE.match(ing):
        errors.append(f"ingested_date must be YYYY-MM-DD (got '{ing}')")

    src_url = str(entry.get("source_url", "")).strip()
    entry["source_url"] = canonicalize_url(src_url) if src_url.startswith(("http://", "https://")) else src_url
    if not entry["source_url"]:
        errors.append("source_url must be non-empty (https://... or local://...)")

    entry["source_name"] = str(entry.get("source_name", "")).strip() or "Unknown"
    entry["agent_directive"] = str(entry.get("agent_directive", "")).strip()
    if len(entry["agent_directive"]) < 15:
        errors.append("agent_directive must be a concrete imperative rule (>= 15 chars)")

    entry["mechanism_and_math"] = str(entry.get("mechanism_and_math", "")).strip()
    if len(entry["mechanism_and_math"]) < 15:
        errors.append("mechanism_and_math must be non-empty (>= 15 chars)")

    # Optional structured agent fields
    entry["hyperparams_or_config"] = entry.get("hyperparams_or_config") or {}
    entry["empirical_evidence"] = str(entry.get("empirical_evidence", "")).strip()
    entry["failure_modes"] = str(entry.get("failure_modes", "")).strip()
    entry["experiment_spec"] = str(entry.get("experiment_spec", "")).strip()
    entry["est_cu"] = str(entry.get("est_cu", "")).strip()

    targets = entry.get("foundry_targets") or []
    if isinstance(targets, str):
        targets = [t.strip() for t in targets.split(",") if t.strip()]
    entry["foundry_targets"] = [str(t).strip() for t in targets if str(t).strip()]

    tags = entry.get("tags")
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    if not isinstance(tags, list) or not tags:
        errors.append("tags must be a non-empty list of lowercase technical keywords")
    else:
        entry["tags"] = list(
            dict.fromkeys(re.sub(r"[^a-z0-9_+.-]+", "-", str(t).strip().lower()).strip("-") for t in tags if str(t).strip())
        )

    entry["uid"] = entry.get("uid") or candidate_uid(entry["source_url"], entry["title"])

    serialized = json.dumps(entry, ensure_ascii=False, indent=2)
    leaks = scan_text_for_leaks(serialized, load_private_blocklist(repo_root))
    if leaks:
        errors.append(f"Hygiene/secret blocklist violation: {leaks}")

    return entry, errors


def save_atlas_entry(
    repo_root: Path,
    raw_entry: Dict[str, Any],
    overwrite: bool = True,
    record_seen: bool = True,
) -> Path:
    """Validate and atomically persist an entry under `docs/atlas/entries/<YYYY-MM>/<id>.json`."""
    entry, errors = normalize_and_validate_entry(repo_root, raw_entry)
    if errors:
        raise ValueError(f"Invalid Atlas entry '{raw_entry.get('id', '?')}': {'; '.join(errors)}")

    ym = entry["published_date"][:7]
    entries_root = atlas_dir(repo_root) / "entries"
    # Remove any prior copy in a different YYYY-MM folder if id moved date
    if entries_root.is_dir():
        for existing in entries_root.rglob(f"{entry['id']}.json"):
            if not overwrite:
                raise FileExistsError(f"Atlas entry '{entry['id']}' already exists at {existing}")
            if existing.parent.name != ym:
                existing.unlink()

    out_path = entries_root / ym / f"{entry['id']}.json"
    ordered_keys = [
        "id",
        "uid",
        "title",
        "original_title",
        "lang_origin",
        "kind",
        "domain",
        "applicable_stages",
        "priority",
        "experiment_status",
        "source_name",
        "source_url",
        "published_date",
        "ingested_date",
        "agent_directive",
        "mechanism_and_math",
        "hyperparams_or_config",
        "empirical_evidence",
        "failure_modes",
        "foundry_targets",
        "experiment_spec",
        "est_cu",
        "tags",
    ]
    ordered: Dict[str, Any] = {}
    for k in ordered_keys:
        if k in entry and entry[k] not in ("", [], {}, None):
            ordered[k] = entry[k]
        elif k in REQUIRED_ENTRY_KEYS:
            ordered[k] = entry.get(k)

    atomic_write_text(out_path, json.dumps(ordered, indent=2, ensure_ascii=False) + "\n")

    if record_seen:
        st = load_atlas_state(repo_root)
        seen_set = set(st.get("seen_ids", []))
        if ordered.get("uid") and ordered["uid"] not in seen_set:
            st.setdefault("seen_ids", []).append(ordered["uid"])
            save_atlas_state(repo_root, st)

    return out_path


def triage_atlas_entry(
    repo_root: Path,
    entry_id: str,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    notes: str = "",
) -> Path:
    """Update an existing Atlas entry's experiment_status/priority and append empirical triage notes."""
    clean_id = str(entry_id).strip().lower()
    entries_root = atlas_dir(repo_root) / "entries"
    matches = list(entries_root.rglob(f"{clean_id}.json")) if entries_root.is_dir() else []
    if not matches:
        raise FileNotFoundError(f"Atlas entry '{clean_id}' not found under docs/atlas/entries/")

    target_path = matches[0]
    raw = json.loads(target_path.read_text(encoding="utf-8"))
    if status is not None:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}' (allowed: {VALID_STATUSES})")
        raw["experiment_status"] = status
    if priority is not None:
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{priority}' (allowed: {VALID_PRIORITIES})")
        raw["priority"] = priority

    clean_notes = sanitize_atlas_text(notes)
    if clean_notes:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        eff_status = raw.get("experiment_status", "triaged")
        stamp = f"[Triage {day} ({eff_status})]: {clean_notes}"
        prev_ev = str(raw.get("empirical_evidence", "")).strip()
        raw["empirical_evidence"] = f"{prev_ev} | {stamp}" if prev_ev else stamp

    return save_atlas_entry(repo_root, raw, overwrite=True)


def load_all_entries(repo_root: Path) -> List[Dict[str, Any]]:
    """Load and deterministically sort all atomic Atlas entries."""
    entries_root = atlas_dir(repo_root) / "entries"
    items: List[Dict[str, Any]] = []
    if not entries_root.is_dir():
        return items
    prio_rank = {"canonical": 0, "P0": 1, "P1": 2, "P2": 3}
    for path in sorted(entries_root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        data["_entry_file"] = path.relative_to(repo_root).as_posix()
        items.append(data)
    items.sort(
        key=lambda e: (
            prio_rank.get(str(e.get("priority", "P2")), 9),
            -(int(str(e.get("published_date", "1970-01-01")).replace("-", "")[:8] or "0")),
            str(e.get("id", "")),
        )
    )
    return items


# ---------------------------------------------------------------------------
# Parallel Multi-Protocol Harvester
# ---------------------------------------------------------------------------

HttpFetcher = Callable[[str, Dict[str, str], int], Tuple[int, Dict[str, str], bytes]]


def _build_ssl_context() -> ssl.SSLContext:
    try:
        import certifi  # type: ignore[import-not-found]

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


_SSL_CTX = _build_ssl_context()


def default_http_fetcher(url: str, headers: Dict[str, str], timeout: int = 18) -> Tuple[int, Dict[str, str], bytes]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "*/*", "Accept-Encoding": "gzip"}
    req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
            status = int(getattr(resp, "status", 200))
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read(15_000_000)  # Full read up to 15 MB in RAM so large Substack/DeepMind RSS feeds never truncate XML
            if resp_headers.get("content-encoding", "").lower() == "gzip" or body[:2] == b"\x1f\x8b":
                try:
                    body = gzip.decompress(body)
                except Exception:
                    pass
            return status, resp_headers, body
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return 304, {}, b""
        raise


def _xml_local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else tag.lower()


def _child_text(elem: ET.Element, names: Sequence[str]) -> str:
    wanted = {n.lower() for n in names}
    for ch in elem:
        if _xml_local(ch.tag) in wanted:
            txt = "".join(ch.itertext()).strip()
            if txt:
                return txt
    return ""


def _extract_feed_link(elem: ET.Element) -> str:
    fallback = ""
    for ch in elem:
        if _xml_local(ch.tag) == "link":
            href = (ch.attrib.get("href") or "").strip()
            rel = (ch.attrib.get("rel") or "alternate").strip().lower()
            txt = (ch.text or "").strip()
            cand = href or txt
            if cand.startswith(("http://", "https://")):
                if rel in ("alternate", ""):
                    return cand
                if not fallback:
                    fallback = cand
    guid = _child_text(elem, ("id", "guid"))
    if guid.startswith(("http://", "https://")):
        return guid
    return fallback


def parse_rss_or_atom_xml(xml_bytes: bytes, source: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parse RSS 2.0, RDF, or Atom 1.0 XML bytes into normalized raw item dicts."""
    text = xml_bytes.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")
    root = ET.fromstring(text)
    items: List[Dict[str, Any]] = []
    root_name = _xml_local(root.tag)

    candidates: List[ET.Element] = []
    if root_name == "feed":
        candidates = [ch for ch in root if _xml_local(ch.tag) == "entry"]
    else:
        for elem in root.iter():
            if _xml_local(elem.tag) in ("item", "entry"):
                candidates.append(elem)

    for elem in candidates:
        title = strip_html(_child_text(elem, ("title",)), max_chars=320)
        link = _extract_feed_link(elem)
        raw_date = _child_text(elem, ("published", "pubdate", "updated", "date"))
        summary = strip_html(
            _child_text(elem, ("summary", "description", "content", "encoded")),
            max_chars=1800,
        )
        authors: List[str] = []
        for ch in elem:
            if _xml_local(ch.tag) in ("author", "creator"):
                name = _child_text(ch, ("name",)) or "".join(ch.itertext()).strip()
                if name:
                    authors.append(strip_html(name, 120))
        if not title or not link:
            continue
        dt = parse_any_datetime(raw_date)
        items.append(
            {
                "title": title,
                "url": canonicalize_url(link),
                "published_dt": dt,
                "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "summary": summary,
                "authors": authors[:6],
                "source_id": source["id"],
                "source_name": source["name"],
                "lang": source.get("lang", "en"),
                "tier": int(source.get("tier", 2)),
                "mandatory_lab": bool(source.get("mandatory_lab", False)),
                "extra_metrics": {},
            }
        )
    return items


def _fetch_arxiv_source(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    lookback_days: int,
) -> List[Dict[str, Any]]:
    query = source["query"]
    max_results = int(source.get("backfill_max_results", 80) if lookback_days > 7 else source.get("daily_max_results", 35))
    params = urllib.parse.urlencode(
        {
            "search_query": query,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "start": 0,
            "max_results": max_results,
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    status, _, body = fetcher(url, {}, 20)
    if status != 200 or not body:
        return []
    return parse_rss_or_atom_xml(body, source)


def _fetch_hf_daily_papers(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    lookback_days: int,
) -> List[Dict[str, Any]]:
    urls = ["https://huggingface.co/api/daily_papers?limit=100"]
    if lookback_days > 7:
        now = datetime.now(timezone.utc)
        step = max(3, lookback_days // 10)
        for offset in range(step, min(lookback_days, 65) + 1, step):
            d_str = (now - timedelta(days=offset)).strftime("%Y-%m-%d")
            urls.append(f"https://huggingface.co/api/daily_papers?date={d_str}")

    seen_pids: set[str] = set()
    results: List[Dict[str, Any]] = []
    for u in urls:
        try:
            status, _, body = fetcher(u, {"Accept": "application/json"}, 15)
            if status != 200 or not body:
                continue
            rows = json.loads(body.decode("utf-8", errors="replace"))
            if not isinstance(rows, list):
                continue
            for row in rows:
                paper = row.get("paper") if isinstance(row.get("paper"), dict) else row
                if not isinstance(paper, dict):
                    continue
                pid = str(paper.get("id") or "").strip()
                if not pid or pid in seen_pids:
                    continue
                seen_pids.add(pid)
                title = strip_html(str(paper.get("title") or row.get("title") or ""), 320)
                summary = strip_html(str(paper.get("summary") or row.get("summary") or ""), 1800)
                pub_raw = str(paper.get("publishedAt") or row.get("publishedAt") or "")
                dt = parse_any_datetime(pub_raw)
                upvotes = int(paper.get("upvotes") or row.get("numUpvotes") or 0)
                gh_repo = str(paper.get("githubRepo") or "")
                gh_stars = int(paper.get("githubStars") or 0)
                org = ""
                if isinstance(paper.get("organization"), dict):
                    org = str(paper["organization"].get("fullname") or paper["organization"].get("name") or "")
                results.append(
                    {
                        "title": title,
                        "url": f"https://arxiv.org/abs/{pid}",
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": summary,
                        "authors": [org] if org else [],
                        "source_id": source["id"],
                        "source_name": f"HF Daily Papers ({org})" if org else source["name"],
                        "lang": "en",
                        "tier": int(source.get("tier", 1)),
                        "mandatory_lab": False,
                        "extra_metrics": {
                            "upvotes": upvotes,
                            "github_repo": gh_repo,
                            "github_stars": gh_stars,
                        },
                    }
                )
        except Exception:
            continue
    return results


def _fetch_hf_org_models(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    lookback_days: int,
) -> List[Dict[str, Any]]:
    orgs: List[str] = list(source.get("orgs", []))
    per_org = 15 if lookback_days > 7 else 6
    out: List[Dict[str, Any]] = []
    for org in orgs:
        u = f"https://huggingface.co/api/models?author={urllib.parse.quote(org)}&sort=lastModified&direction=-1&limit={per_org}"
        try:
            status, _, body = fetcher(u, {"Accept": "application/json"}, 12)
            if status != 200 or not body:
                continue
            rows = json.loads(body.decode("utf-8", errors="replace"))
            if not isinstance(rows, list):
                continue
            for m in rows:
                if not isinstance(m, dict):
                    continue
                mid = str(m.get("id") or "")
                if not mid:
                    continue
                dt = parse_any_datetime(str(m.get("lastModified") or m.get("createdAt") or ""))
                tags = [str(t) for t in (m.get("tags") or []) if isinstance(t, str)]
                likes = int(m.get("likes") or 0)
                downloads = int(m.get("downloads") or 0)
                out.append(
                    {
                        "title": f"[HF Model Release] {mid}",
                        "url": f"https://huggingface.co/{mid}",
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": f"HuggingFace model/checkpoint update by {org}. Tags: {', '.join(tags[:18])}. Likes={likes}, Downloads={downloads}.",
                        "authors": [org],
                        "source_id": f"{source['id']}:{org}",
                        "source_name": f"{org} (HF Hub)",
                        "lang": source.get("lang", "multi"),
                        "tier": int(source.get("tier", 2)),
                        "mandatory_lab": org in {"deepseek-ai", "Qwen", "PrimeIntellect", "allenai", "ByteDance-Seed"},
                        "extra_metrics": {"upvotes": likes},
                    }
                )
        except Exception:
            continue
    return out


def _fetch_sitemap_source(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    lookback_days: int,
    seen_ids: set[str],
) -> List[Dict[str, Any]]:
    """Harvest recent lab blog/research articles from XML sitemaps + lightweight HTML meta extraction."""
    url = source["url"]
    status, _, body = fetcher(url, {}, 15)
    if status != 200 or not body:
        return []
    text = body.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")
    root = ET.fromstring(text)
    include_re = re.compile(source.get("url_include_regex", r"/(?:research|engineering|blog|news)/"), re.IGNORECASE)
    exclude_re = re.compile(source["url_exclude_regex"], re.IGNORECASE) if source.get("url_exclude_regex") else None
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(lookback_days, 2) + 1)

    url_entries: List[Tuple[str, Optional[datetime]]] = []
    if _xml_local(root.tag) == "sitemapindex":
        child_re = re.compile(source.get("child_sitemap_regex", r"(?:post|blog|research|news|page|sitemap)"), re.IGNORECASE)
        child_urls: List[str] = []
        for sm in root:
            if _xml_local(sm.tag) == "sitemap":
                loc = _child_text(sm, ("loc",))
                if loc and child_re.search(loc):
                    child_urls.append(loc)
        for cu in child_urls[:4]:
            try:
                cs, _, cb = fetcher(cu, {}, 14)
                if cs == 200 and cb:
                    croot = ET.fromstring(cb.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n"))
                    for u_el in croot:
                        if _xml_local(u_el.tag) == "url":
                            loc = _child_text(u_el, ("loc",))
                            lastmod = parse_any_datetime(_child_text(u_el, ("lastmod",)))
                            if loc:
                                url_entries.append((loc, lastmod))
            except Exception:
                continue
    else:
        for u_el in root:
            if _xml_local(u_el.tag) == "url":
                loc = _child_text(u_el, ("loc",))
                lastmod = parse_any_datetime(_child_text(u_el, ("lastmod",)))
                if loc:
                    url_entries.append((loc, lastmod))

    filtered: List[Tuple[str, Optional[datetime]]] = []
    for loc, lastmod in url_entries:
        if not include_re.search(loc):
            continue
        if exclude_re and exclude_re.search(loc):
            continue
        if lastmod is not None and lastmod < cutoff:
            continue
        uid = candidate_uid(loc)
        if uid in seen_ids:
            continue
        filtered.append((loc, lastmod))

    # Sort descending by lastmod when present; cap HTML meta probes per run for speed
    filtered.sort(key=lambda pair: pair[1].timestamp() if pair[1] else 0.0, reverse=True)
    max_probes = int(source.get("backfill_max_probes", 18) if lookback_days > 7 else source.get("daily_max_probes", 7))
    items: List[Dict[str, Any]] = []

    for loc, lastmod in filtered[:max_probes]:
        try:
            ps, _, pbody = fetcher(loc, {"Accept": "text/html,application/xhtml+xml"}, 12)
            if ps != 200 or not pbody:
                continue
            html_str = pbody.decode("utf-8", errors="replace")
            parser = _TextExtractor()
            parser.feed(html_str[:220_000])
            parser.close()
            title = (
                parser.meta.get("og:title")
                or parser.meta.get("twitter:title")
                or WHITESPACE_RE.sub(" ", "".join(parser.title_parts)).strip()
            )
            desc = (
                parser.meta.get("description")
                or parser.meta.get("og:description")
                or parser.meta.get("twitter:description")
                or ""
            )
            body_snippet = WHITESPACE_RE.sub(" ", " ".join(parser.text_parts)).strip()[:1400]
            summary = f"{desc} -- {body_snippet}".strip(" -")[:1800] if desc else body_snippet[:1800]
            dt = (
                parse_any_datetime(parser.meta.get("article:published_time", ""))
                or parse_any_datetime(parser.meta.get("date", ""))
                or parse_any_datetime(parser.meta.get("time_datetime", ""))
                or lastmod
            )
            if dt is not None and dt < cutoff:
                continue
            if not title:
                continue
            items.append(
                {
                    "title": strip_html(title, 320),
                    "url": canonicalize_url(loc),
                    "published_dt": dt,
                    "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    "summary": strip_html(summary, 1800),
                    "authors": [source["name"]],
                    "source_id": source["id"],
                    "source_name": source["name"],
                    "lang": source.get("lang", "en"),
                    "tier": int(source.get("tier", 1)),
                    "mandatory_lab": bool(source.get("mandatory_lab", False)),
                    "extra_metrics": {},
                }
            )
        except Exception:
            continue
    return items


def _fetch_hn_algolia(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    lookback_days: int,
) -> List[Dict[str, Any]]:
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=max(lookback_days, 2))).timestamp())
    min_pts = int(source.get("min_points", 30))
    queries: List[str] = list(source.get("queries", ["GRPO", "RLVR", "reinforcement learning LLM"]))
    seen_hn: set[str] = set()
    out: List[Dict[str, Any]] = []
    for q in queries:
        params = urllib.parse.urlencode(
            {
                "query": q,
                "tags": "story",
                "numericFilters": f"created_at_i>{cutoff_ts},points>={min_pts}",
                "hitsPerPage": 25,
            }
        )
        u = f"https://hn.algolia.com/api/v1/search_by_date?{params}"
        try:
            status, _, body = fetcher(u, {"Accept": "application/json"}, 12)
            if status != 200 or not body:
                continue
            payload = json.loads(body.decode("utf-8", errors="replace"))
            for hit in payload.get("hits", []):
                oid = str(hit.get("objectID") or "")
                if not oid or oid in seen_hn:
                    continue
                seen_hn.add(oid)
                target_url = str(hit.get("url") or f"https://news.ycombinator.com/item?id={oid}")
                title = strip_html(str(hit.get("title") or ""), 300)
                dt = parse_any_datetime(str(hit.get("created_at") or ""))
                pts = int(hit.get("points") or 0)
                comments = int(hit.get("num_comments") or 0)
                out.append(
                    {
                        "title": title,
                        "url": canonicalize_url(target_url),
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": f"Hacker News breakout technical discussion ({pts} points, {comments} comments; HN item {oid}). Query match: {q}.",
                        "authors": [str(hit.get("author") or "")],
                        "source_id": source["id"],
                        "source_name": "Hacker News (High-Signal)",
                        "lang": "en",
                        "tier": int(source.get("tier", 5)),
                        "mandatory_lab": False,
                        "extra_metrics": {"points": pts, "comments": comments},
                    }
                )
        except Exception:
            continue
    return out


def _fetch_reddit_json(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    lookback_days: int,
) -> List[Dict[str, Any]]:
    subreddit = source["subreddit"]
    min_score = int(source.get("min_score", 40))
    window = "month" if lookback_days > 7 else "week"
    u = f"https://www.reddit.com/r/{subreddit}/top.json?t={window}&limit=45"
    status, _, body = fetcher(u, {"Accept": "application/json"}, 12)
    if status != 200 or not body:
        return []
    payload = json.loads(body.decode("utf-8", errors="replace"))
    children = payload.get("data", {}).get("children", [])
    out: List[Dict[str, Any]] = []
    for ch in children:
        d = ch.get("data", {}) if isinstance(ch, dict) else {}
        score = int(d.get("score") or 0)
        if score < min_score:
            continue
        title = strip_html(str(d.get("title") or ""), 300)
        selftext = strip_html(str(d.get("selftext") or ""), 1500)
        permalink = str(d.get("permalink") or "")
        ext_url = str(d.get("url") or "")
        link = f"https://www.reddit.com{permalink}" if permalink else ext_url
        created_utc = d.get("created_utc")
        dt = datetime.fromtimestamp(float(created_utc), tz=timezone.utc) if created_utc else None
        out.append(
            {
                "title": title,
                "url": canonicalize_url(link),
                "published_dt": dt,
                "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "summary": f"{selftext} [External link: {ext_url}]".strip()[:1800],
                "authors": [str(d.get("author") or "")],
                "source_id": source["id"],
                "source_name": f"r/{subreddit}",
                "lang": "en",
                "tier": int(source.get("tier", 5)),
                "mandatory_lab": False,
                "extra_metrics": {"points": score},
            }
        )
    return out


def _fetch_hf_papers_search(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
) -> List[Dict[str, Any]]:
    queries: List[str] = list(source.get("queries", ["GRPO", "RLVR", "verifiable rewards", "reward hacking"]))
    seen_pids: set[str] = set()
    out: List[Dict[str, Any]] = []
    for q in queries:
        u = f"https://huggingface.co/api/papers/search?q={urllib.parse.quote(q)}"
        try:
            status, _, body = fetcher(u, {"Accept": "application/json"}, 15)
            if status != 200 or not body:
                continue
            rows = json.loads(body.decode("utf-8", errors="replace"))
            if not isinstance(rows, list):
                continue
            for row in rows[:25]:
                paper = row.get("paper") if isinstance(row.get("paper"), dict) else row
                if not isinstance(paper, dict):
                    continue
                pid = str(paper.get("id") or "").strip()
                if not pid or pid in seen_pids:
                    continue
                seen_pids.add(pid)
                title = strip_html(str(paper.get("title") or row.get("title") or ""), 320)
                summary = strip_html(str(paper.get("summary") or row.get("summary") or ""), 1800)
                dt = parse_any_datetime(str(paper.get("publishedAt") or row.get("publishedAt") or ""))
                upvotes = int(paper.get("upvotes") or row.get("numUpvotes") or 0)
                gh_repo = str(paper.get("githubRepo") or "")
                out.append(
                    {
                        "title": title,
                        "url": f"https://arxiv.org/abs/{pid}",
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": summary,
                        "authors": [],
                        "source_id": source["id"],
                        "source_name": f"HF Papers Search ({q})",
                        "lang": "en",
                        "tier": int(source.get("tier", 1)),
                        "mandatory_lab": False,
                        "extra_metrics": {"upvotes": upvotes, "github_repo": gh_repo},
                    }
                )
        except Exception:
            continue
    return out


def _fetch_hf_posts(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
) -> List[Dict[str, Any]]:
    authors: List[str] = list(source.get("authors", ["unsloth"]))
    out: List[Dict[str, Any]] = []
    for author in authors:
        u = f"https://huggingface.co/api/posts?author={urllib.parse.quote(author)}&limit=12"
        try:
            status, _, body = fetcher(u, {"Accept": "application/json"}, 14)
            if status != 200 or not body:
                continue
            payload = json.loads(body.decode("utf-8", errors="replace"))
            posts = payload.get("socialPosts", []) if isinstance(payload, dict) else []
            for p in posts:
                if not isinstance(p, dict):
                    continue
                slug = str(p.get("slug") or "")
                raw_content = strip_html(str(p.get("rawContent") or p.get("content") or ""), 1600)
                if not slug or not raw_content:
                    continue
                first_line = raw_content.split(". ")[0][:140]
                dt = parse_any_datetime(str(p.get("publishedAt") or p.get("updatedAt") or ""))
                link = f"https://huggingface.co/posts/{author}/{slug}"
                reactions = sum(int(r.get("count", 0)) for r in (p.get("reactions") or []) if isinstance(r, dict))
                out.append(
                    {
                        "title": f"[{author} Post] {first_line}",
                        "url": link,
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": raw_content,
                        "authors": [author],
                        "source_id": f"{source['id']}:{author}",
                        "source_name": f"{author} (HF Technical Posts)",
                        "lang": source.get("lang", "en"),
                        "tier": int(source.get("tier", 1)),
                        "mandatory_lab": True,
                        "extra_metrics": {"upvotes": reactions},
                    }
                )
        except Exception:
            continue
    return out


def _fetch_gh_org_repos(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
    repo_root: Path,
) -> List[Dict[str, Any]]:
    orgs: List[str] = list(source.get("orgs", []))
    gh_tok = resolve_github_token(repo_root, export_env=False)
    hdrs: Dict[str, str] = {"Accept": "application/vnd.github+json"}
    if gh_tok:
        hdrs["Authorization"] = f"Bearer {gh_tok}"
    out: List[Dict[str, Any]] = []
    for org in orgs:
        u = f"https://api.github.com/orgs/{urllib.parse.quote(org)}/repos?sort=pushed&per_page=8"
        try:
            status, _, body = fetcher(u, hdrs, 14)
            if status != 200 or not body:
                continue
            repos = json.loads(body.decode("utf-8", errors="replace"))
            if not isinstance(repos, list):
                continue
            for r in repos:
                if not isinstance(r, dict) or r.get("fork"):
                    continue
                full_name = str(r.get("full_name") or "")
                html_url = str(r.get("html_url") or "")
                desc = strip_html(str(r.get("description") or ""), 800)
                topics = [str(t) for t in (r.get("topics") or []) if isinstance(t, str)]
                stars = int(r.get("stargazers_count") or 0)
                dt = parse_any_datetime(str(r.get("pushed_at") or r.get("created_at") or ""))
                if not full_name or not html_url:
                    continue
                out.append(
                    {
                        "title": f"[GitHub Lab Repo] {full_name}: {desc[:140]}" if desc else f"[GitHub Lab Repo] {full_name}",
                        "url": html_url,
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": f"{desc} Topics: {', '.join(topics)}. Stars: {stars}. Repo: {html_url}".strip(),
                        "authors": [org],
                        "source_id": f"{source['id']}:{org}",
                        "source_name": f"{org} (GitHub Lab)",
                        "lang": source.get("lang", "multi"),
                        "tier": int(source.get("tier", 1)),
                        "mandatory_lab": org in {"deepseek-ai", "QwenLM", "ByteDance-Seed", "MoonshotAI", "PrimeIntellect-ai", "SakanaAI"},
                        "extra_metrics": {"upvotes": stars, "github_repo": html_url},
                    }
                )
        except Exception:
            continue
    return out


def _fetch_openreview_search(
    source: Dict[str, Any],
    fetcher: HttpFetcher,
) -> List[Dict[str, Any]]:
    terms: List[str] = list(source.get("queries", ["GRPO", "RLVR", "reward hacking"]))
    seen_ids: set[str] = set()
    out: List[Dict[str, Any]] = []
    for term in terms:
        u = f"https://api2.openreview.net/notes/search?term={urllib.parse.quote(term)}&limit=15"
        try:
            status, _, body = fetcher(u, {"Accept": "application/json"}, 15)
            if status != 200 or not body:
                continue
            payload = json.loads(body.decode("utf-8", errors="replace"))
            for note in payload.get("notes", []):
                if not isinstance(note, dict):
                    continue
                nid = str(note.get("forum") or note.get("id") or "")
                if not nid or nid in seen_ids:
                    continue
                seen_ids.add(nid)
                content = note.get("content") or {}
                if not isinstance(content, dict):
                    continue

                def _cval(k: str) -> str:
                    v = content.get(k)
                    if isinstance(v, dict):
                        v = v.get("value", "")
                    if isinstance(v, list):
                        return ", ".join(str(x) for x in v)
                    return str(v or "")

                title = strip_html(_cval("title"), 320)
                abstract = strip_html(_cval("abstract") or _cval("TLDR"), 1800)
                if not title or not abstract:
                    continue
                cdate_ms = note.get("cdate") or note.get("tcdate") or note.get("tmdate")
                dt = datetime.fromtimestamp(float(cdate_ms) / 1000.0, tz=timezone.utc) if cdate_ms else None
                out.append(
                    {
                        "title": title,
                        "url": f"https://openreview.net/forum?id={nid}",
                        "published_dt": dt,
                        "published_date": dt.strftime("%Y-%m-%d") if dt else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "summary": abstract,
                        "authors": [],
                        "source_id": source["id"],
                        "source_name": "OpenReview",
                        "lang": "en",
                        "tier": int(source.get("tier", 1)),
                        "mandatory_lab": False,
                        "extra_metrics": {},
                    }
                )
        except Exception:
            continue
    return out


def _term_in_text(term: str, text: str) -> bool:
    if len(term) <= 4 and term.isascii() and term.isalnum():
        return bool(re.search(rf"\b{re.escape(term)}\b", text))
    return term in text


def score_candidate(item: Dict[str, Any]) -> Tuple[float, List[str], str]:
    """Compute relevance score, matched taxonomy keywords, and inferred Atlas domain."""
    title = str(item.get("title", ""))
    summary = str(item.get("summary", ""))
    title_l = title.lower()
    haystack = f"{title_l} {summary.lower()}"

    score = 0.0
    matched: List[str] = []

    for term, weight in DEFAULT_HIGH_WEIGHT_TERMS:
        if _term_in_text(term, haystack):
            mult = 1.45 if _term_in_text(term, title_l) else 1.0
            score += weight * mult
            matched.append(term)

    for term, weight in DEFAULT_MEDIUM_WEIGHT_TERMS:
        if _term_in_text(term, haystack):
            mult = 1.25 if _term_in_text(term, title_l) else 1.0
            score += weight * mult
            matched.append(term)

    for neg, penalty in NEGATIVE_NOISE_TERMS:
        if neg in haystack:
            score += penalty

    if item.get("mandatory_lab"):
        score += 4.5

    tier = int(item.get("tier", 3))
    if tier == 1:
        score += 1.5
    elif tier == 3 and "release" in haystack:
        score += 3.0

    extra = item.get("extra_metrics") or {}
    if extra.get("github_repo") or "github.com/" in haystack:
        score += 2.2
    traction = int(extra.get("upvotes") or extra.get("points") or 0)
    if traction > 0:
        score += min(4.0, math.log1p(traction) * 0.75)

    # Infer primary domain (check specific RL/verifier/tool axes before generic framework acronyms)
    if any(_term_in_text(k, haystack) for k in ("reward hacking", "reward-hacking", "verifiable reward", "verifiable rewards", "rlvr", "verifier", "verifiers", "rubric", "process reward", "可验证奖励", "奖励黑客", "検証可能な報酬", "報酬ハッキング")):
        domain = "verifiers-and-reward-hacking"
    elif any(_term_in_text(k, haystack) for k in ("tool-use", "tool use", "tool-calling", "mcp", "multi-turn", "budget", "agentic", "多轮", "工具调用", "ツール呼び出し", "マルチターン")):
        domain = "multiturn-tool-and-budget-rl"
    elif any(_term_in_text(k, haystack) for k in ("unsloth", "trl", "verl", "openrlhf", "prime-rl", "atropos", "skyrl", "vram", "lora", "qlora", "vllm", "fp8", "colab")):
        domain = "colab-gpu-recipes-and-frameworks"
    elif any(_term_in_text(k, haystack) for k in ("curriculum", "self-play", "synthetic", "data generation", "课程学习", "合成数据")):
        domain = "synthetic-tasks-and-curriculum"
    elif any(_term_in_text(k, haystack) for k in ("contamination", "benchmark", "eval", "pass@k", "leaderboard")):
        domain = "evaluation-and-contamination"
    else:
        domain = "post-training-objectives"

    return round(score, 2), list(dict.fromkeys(matched))[:14], domain


def _raw_archive_dir(repo_root: Path) -> Path:
    sm = StorageManager(repo_root)
    mirror = sm.mirror_root()
    if mirror is not None:
        target = mirror / "atlas" / "raw"
    else:
        target = Path(tempfile.gettempdir()) / "rl-foundry-atlas" / "raw"
    target.mkdir(parents=True, exist_ok=True)
    return target


def harvest_sources(
    repo_root: Path,
    lookback_days: int = 3,
    top_k: int = 35,
    min_score: float = 4.5,
    force_refresh: bool = False,
    source_filter: Optional[Sequence[str]] = None,
    fetcher: HttpFetcher = default_http_fetcher,
    update_state: bool = True,
) -> Dict[str, Any]:
    """Run parallel multi-protocol harvest across configured global + multilingual RL sources."""
    cfg = load_sources_config(repo_root)
    state = load_atlas_state(repo_root)
    existing_entries = load_all_entries(repo_root)
    seen_ids: set[str] = set(state.get("seen_ids", []))
    for ent in existing_entries:
        if ent.get("uid"):
            seen_ids.add(str(ent["uid"]))
        if ent.get("source_url"):
            seen_ids.add(candidate_uid(str(ent["source_url"]), str(ent.get("title", ""))))

    # When performing a deep backfill (> 7 days) or force_refresh, only skip already-ingested entries
    active_skip_ids: set[str] = (
        {candidate_uid(str(e.get("source_url", "")), str(e.get("title", ""))) for e in existing_entries}
        if (force_refresh or lookback_days > 7)
        else seen_ids
    )

    sources: List[Dict[str, Any]] = [
        s for s in cfg.get("sources", []) if s.get("enabled", True)
    ]
    if source_filter:
        wanted = set(source_filter)
        sources = [s for s in sources if s.get("id") in wanted]

    cutoff_dt = datetime.now(timezone.utc) - timedelta(days=max(1, lookback_days) + 1)
    new_etags: Dict[str, str] = dict(state.get("etags", {}))
    use_etags = not force_refresh and lookback_days <= 7

    def _run_one(src: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]], Optional[str], Optional[str]]:
        sid = str(src["id"])
        driver = str(src.get("driver", "rss_or_atom"))
        try:
            if driver == "rss_or_atom":
                hdrs: Dict[str, str] = {}
                if use_etags and new_etags.get(sid):
                    hdrs["If-None-Match"] = new_etags[sid]
                status, resp_hdrs, body = fetcher(src["url"], hdrs, 14)
                if status == 304 or not body:
                    return sid, [], resp_hdrs.get("etag"), None
                return sid, parse_rss_or_atom_xml(body, src), resp_hdrs.get("etag"), None
            if driver == "arxiv_api":
                return sid, _fetch_arxiv_source(src, fetcher, lookback_days), None, None
            if driver == "hf_daily_papers":
                return sid, _fetch_hf_daily_papers(src, fetcher, lookback_days), None, None
            if driver == "hf_papers_search":
                return sid, _fetch_hf_papers_search(src, fetcher), None, None
            if driver == "hf_posts":
                return sid, _fetch_hf_posts(src, fetcher), None, None
            if driver == "hf_org_models":
                return sid, _fetch_hf_org_models(src, fetcher, lookback_days), None, None
            if driver == "gh_org_repos":
                return sid, _fetch_gh_org_repos(src, fetcher, repo_root), None, None
            if driver == "openreview_search":
                return sid, _fetch_openreview_search(src, fetcher), None, None
            if driver == "sitemap_xml":
                return sid, _fetch_sitemap_source(src, fetcher, lookback_days, active_skip_ids), None, None
            if driver == "hn_algolia":
                return sid, _fetch_hn_algolia(src, fetcher, lookback_days), None, None
            if driver == "reddit_json":
                return sid, _fetch_reddit_json(src, fetcher, lookback_days), None, None
            return sid, [], None, f"Unsupported driver '{driver}'"
        except Exception as exc:
            return sid, [], None, f"{type(exc).__name__}: {exc}"

    raw_items: List[Dict[str, Any]] = []
    source_diagnostics: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=min(12, max(1, len(sources)))) as pool:
        futs = {pool.submit(_run_one, s): s for s in sources}
        for fut in as_completed(futs):
            sid, items, etag, err = fut.result()
            if etag:
                new_etags[sid] = etag
            source_diagnostics.append(
                {
                    "source_id": sid,
                    "fetched_count": len(items),
                    "status": "error" if err else "ok",
                    "error": err,
                }
            )
            raw_items.extend(items)

    source_diagnostics.sort(key=lambda d: d["source_id"])

    # Deduplicate & score
    by_uid: Dict[str, Dict[str, Any]] = {}
    skipped_seen = 0
    skipped_old = 0

    for item in raw_items:
        dt: Optional[datetime] = item.get("published_dt")
        if dt is not None and dt < cutoff_dt:
            skipped_old += 1
            continue
        uid = candidate_uid(str(item.get("url", "")), str(item.get("title", "")))
        if uid in active_skip_ids:
            skipped_seen += 1
            continue

        sc, matched, inferred_domain = score_candidate(item)
        effective_min = min(min_score, 4.0) if item.get("mandatory_lab") else min_score
        if sc < effective_min:
            continue

        clean_cand = {
            "uid": uid,
            "score": sc,
            "inferred_domain": inferred_domain,
            "matched_terms": matched,
            "title": sanitize_atlas_text(str(item.get("title", ""))),
            "url": str(item.get("url", "")),
            "published_date": str(item.get("published_date", "")),
            "source_id": str(item.get("source_id", "")),
            "source_name": str(item.get("source_name", "")),
            "lang": str(item.get("lang", "en")),
            "tier": int(item.get("tier", 3)),
            "mandatory_lab": bool(item.get("mandatory_lab", False)),
            "authors": list(item.get("authors") or []),
            "extra_metrics": dict(item.get("extra_metrics") or {}),
            "summary": sanitize_atlas_text(str(item.get("summary", ""))),
        }

        prev = by_uid.get(uid)
        if prev is None or clean_cand["score"] > prev["score"]:
            by_uid[uid] = clean_cand

    ranked = sorted(
        by_uid.values(),
        key=lambda c: (-float(c["score"]), -int(c["published_date"].replace("-", "")[:8] or "0"), c["uid"]),
    )
    selected = ranked[:top_k]

    # Generate targeted search_web queries for JS-only / complementary multilingual frontier labs
    cutoff_ym = cutoff_dt.strftime("%Y-%m-%d")
    web_targets: List[Dict[str, str]] = []
    for wt in cfg.get("web_search_targets", []):
        q = str(wt.get("query", "")).replace("{AFTER_DATE}", cutoff_ym)
        web_targets.append(
            {
                "id": str(wt.get("id", "")),
                "name": str(wt.get("name", "")),
                "lang": str(wt.get("lang", "en")),
                "domain_hint": str(wt.get("domain", "")),
                "query": q,
            }
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    archive_payload = {
        "harvest_timestamp_utc": now_iso,
        "lookback_days": lookback_days,
        "raw_total_fetched": len(raw_items),
        "skipped_old": skipped_old,
        "skipped_already_seen": skipped_seen,
        "qualified_total": len(ranked),
        "returned_top_k": len(selected),
        "source_diagnostics": source_diagnostics,
        "candidates": ranked,
        "web_search_targets": web_targets,
    }
    ts_slug = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive_file = _raw_archive_dir(repo_root) / f"harvest_{ts_slug}.json"
    atomic_write_text(archive_file, json.dumps(archive_payload, indent=2, ensure_ascii=False) + "\n")

    if update_state:
        state["last_harvest_utc"] = now_iso
        state["etags"] = new_etags
        save_atlas_state(repo_root, state)

    return {
        "harvest_timestamp_utc": now_iso,
        "lookback_days": lookback_days,
        "raw_total_fetched": len(raw_items),
        "qualified_total": len(ranked),
        "returned_count": len(selected),
        "archive_path": str(archive_file),
        "sources_ok": sum(1 for d in source_diagnostics if d["status"] == "ok"),
        "sources_error": sum(1 for d in source_diagnostics if d["status"] == "error"),
        "source_errors": [d for d in source_diagnostics if d["status"] == "error"],
        "candidates": selected,
        "web_search_targets": web_targets,
    }


# ---------------------------------------------------------------------------
# Deterministic Agent-First Markdown Compiler (`ATLAS.md` + Domain Shards + Index)
# ---------------------------------------------------------------------------

def _render_entry_card_lines(entry: Dict[str, Any]) -> List[str]:
    """Render an ultra-dense, zero-fluff, grep-friendly Agent Entry Card."""
    eid = entry["id"]
    stages = ",".join(entry.get("applicable_stages", []))
    tags = ",".join(entry.get("tags", []))
    lang_badge = f" | LANG_ORIGIN={entry['lang_origin']}" if entry.get("lang_origin", "en") != "en" else ""
    lines = [
        f"### [ENTRY:{eid}] {entry['title']}",
        (
            f"- META: KIND={entry['kind']} | DOMAIN={entry['domain']} | "
            f"PRIORITY={entry['priority']} | STATUS={entry['experiment_status']} | "
            f"STAGES=[{stages}] | DATE={entry['published_date']}{lang_badge}"
        ),
        f"- SOURCE: {entry['source_name']} ({entry['source_url']})",
    ]
    if entry.get("original_title"):
        lines.append(f"- ORIGINAL_TITLE: {entry['original_title']}")
    lines.append(f"- DIRECTIVE: {entry['agent_directive']}")
    lines.append(f"- MECHANISM: {entry['mechanism_and_math']}")
    if entry.get("hyperparams_or_config"):
        cfg_str = (
            json.dumps(entry["hyperparams_or_config"], ensure_ascii=False, sort_keys=True)
            if isinstance(entry["hyperparams_or_config"], (dict, list))
            else str(entry["hyperparams_or_config"])
        )
        lines.append(f"- CONFIG: `{cfg_str}`")
    if entry.get("empirical_evidence"):
        lines.append(f"- EVIDENCE: {entry['empirical_evidence']}")
    if entry.get("failure_modes"):
        lines.append(f"- AVOID_FAILURE_MODE: {entry['failure_modes']}")
    if entry.get("foundry_targets"):
        lines.append(f"- FOUNDRY_TARGETS: `{', '.join(entry['foundry_targets'])}`")
    if entry.get("experiment_spec"):
        cu_note = f" [EST_CU: {entry['est_cu']}]" if entry.get("est_cu") else ""
        lines.append(f"- EXPERIMENT{cu_note}: {entry['experiment_spec']}")
    lines.append(f"- TAGS: `{tags}`")
    lines.append("")
    return lines


def _build_domain_shard(
    num: str,
    domain_slug: str,
    domain_title: str,
    entries: List[Dict[str, Any]],
    playbook_body: str,
) -> Tuple[str, Dict[str, Tuple[int, int]]]:
    """Compile a domain shard `.md` with an exact fixed-point entry line jump map."""

    def _assemble(jump_lines: List[str]) -> Tuple[List[str], Dict[str, Tuple[int, int]]]:
        out: List[str] = [
            f"# [ATLAS_DOMAIN:{num}:{domain_slug}] {domain_title}",
            "",
            f"ENTRIES_COUNT: {len(entries)} | FORMAT: AGENT_DENSE_V1",
            "",
            "## ENTRY_LINE_MAP",
            *jump_lines,
            "",
        ]
        if playbook_body.strip():
            out.extend(
                [
                    "## DOMAIN_PLAYBOOK",
                    *playbook_body.strip().splitlines(),
                    "",
                ]
            )
        out.append("## ENTRIES")
        out.append("")
        coords: Dict[str, Tuple[int, int]] = {}
        for ent in entries:
            start_ln = len(out) + 1
            card = _render_entry_card_lines(ent)
            out.extend(card)
            end_ln = len(out) - 1
            coords[ent["id"]] = (start_ln, end_ln)
        return out, coords

    placeholder_jumps = (
        [f"- `{e['id']}` -> L0000-L0000 | [{e['priority']}/{e['experiment_status']}] {e['title']}" for e in entries]
        if entries
        else ["- (no entries yet)"]
    )
    _, coords_pass1 = _assemble(placeholder_jumps)
    exact_jumps = (
        [
            f"- `{e['id']}` -> L{coords_pass1[e['id']][0]:04d}-L{coords_pass1[e['id']][1]:04d} | "
            f"[{e['priority']}/{e['experiment_status']}] {e['title']}"
            for e in entries
        ]
        if entries
        else ["- (no entries yet)"]
    )
    final_lines, final_coords = _assemble(exact_jumps)
    rendered = "\n".join(final_lines).rstrip() + "\n"
    if len(rendered.encode("utf-8")) > MAX_SHARD_BYTES:
        raise ValueError(f"Domain shard {domain_slug} exceeded {MAX_SHARD_BYTES} bytes safety cap; split domain.")
    return rendered, final_coords


def build_atlas(repo_root: Path, check_only: bool = False) -> Dict[str, Any]:
    """Deterministically compile `docs/atlas/ATLAS.md`, `domains/*.md`, and `index.json`."""
    root = atlas_dir(repo_root)
    playbooks_dir = root / "playbooks"
    domains_dir = root / "domains"
    entries = load_all_entries(repo_root)

    by_domain: Dict[str, List[Dict[str, Any]]] = {slug: [] for slug in VALID_DOMAINS}
    for ent in entries:
        dom = str(ent.get("domain", ""))
        if dom in by_domain:
            by_domain[dom].append(ent)

    shard_files: Dict[str, str] = {}
    shard_coords: Dict[str, Tuple[str, int, int]] = {}
    drifted_files: List[str] = []

    # 1. Compile domain shards
    for num, dom_slug, dom_title in DOMAIN_SPECS:
        pb_file = playbooks_dir / f"{dom_slug}.md"
        pb_text = pb_file.read_text(encoding="utf-8") if pb_file.is_file() else ""
        shard_rel = f"docs/atlas/domains/{num}-{dom_slug}.md"
        shard_abs = repo_root / shard_rel
        shard_md, coords = _build_domain_shard(num, dom_slug, dom_title, by_domain[dom_slug], pb_text)
        shard_files[dom_slug] = shard_rel
        for eid, (s_ln, e_ln) in coords.items():
            shard_coords[eid] = (shard_rel, s_ln, e_ln)

        prev = shard_abs.read_text(encoding="utf-8") if shard_abs.is_file() else ""
        if prev != shard_md:
            drifted_files.append(shard_rel)
            if not check_only:
                atomic_write_text(shard_abs, shard_md)

    # 2. Compile Master Agent Router & Reference (`docs/atlas/ATLAS.md`) with fixed-point SECTION_LINE_MAP
    queued_exps = [e for e in entries if e.get("experiment_status") in ("queued", "testing")]
    master_cards = entries[:MAX_MASTER_CARDS]
    overflow_cards = entries[MAX_MASTER_CARDS:]

    def _assemble_master(sec_map_lines: List[str]) -> Tuple[List[str], Dict[str, Tuple[int, int]], Dict[str, Tuple[int, int]]]:
        lines: List[str] = [
            "# RL FOUNDRY ATLAS -- AGENT KNOWLEDGE & EXPERIMENT ROUTER",
            "",
            (
                f"SCHEMA: AGENT_ATLAS_V1 | TOTAL_ENTRIES: {len(entries)} | "
                f"ACTIVE_EXPERIMENTS: {len(queued_exps)} | DOMAINS: {len(VALID_DOMAINS)}"
            ),
            "",
            "## SECTION_LINE_MAP",
            *sec_map_lines,
            "",
        ]
        sec_ranges: Dict[str, Tuple[int, int]] = {}
        master_entry_coords: Dict[str, Tuple[int, int]] = {}

        # Section A: Agent Retrieval Protocol
        s_a = len(lines) + 1
        lines.extend(
            [
                "## [SEC:PROTOCOL] AGENT_RETRIEVAL_AND_WRITEBACK_PROTOCOL",
                "- FAST_STAGE_CONTEXT: `python tools/foundry.py atlas context --stage <env-design|verifier|generator|sft-coldstart|colab-rl|eval|audit> [--product <slug>]`",
                "- HYBRID_BM25_SEARCH: `python tools/foundry.py atlas search \"<query>\" [--domain <slug>] [--stage <stage>] [--top 8]`",
                "- EXPERIMENT_BACKLOG: `python tools/foundry.py atlas experiments [--status queued]`",
                "- AUTONOMOUS_FRONTIER_TRIAGE: Review `<FRONTIER_RADAR>` candidates surfaced by `atlas context`; adopt or ablate ONLY techniques whose expected quality/metric gain justifies complexity & CU cost (never force-test). Record tested outcomes via `python tools/foundry.py atlas triage <id> --status <testing|validated|rejected> --notes \"...\"`",
                "- RECORD_EMPIRICAL_LESSON: `python tools/foundry.py atlas learn --id <YYYYMMDD-slug> --title \"...\" --domain internal-lab-lessons --stages colab-rl --directive \"DO ...\" --mechanism \"...\" --tags tag1,tag2`",
                "- SELECTIVE_READ_RULE: Read `SECTION_LINE_MAP` (lines 1-30) or run `foundry atlas context` instead of loading all domain shards into context.",
                "",
            ]
        )
        sec_ranges["PROTOCOL"] = (s_a, len(lines) - 1)

        # Section B: Domain Shards Directory
        s_b = len(lines) + 1
        lines.append("## [SEC:DOMAINS] DOMAIN_SHARDS_INDEX")
        for num, dom_slug, dom_title in DOMAIN_SPECS:
            cnt = len(by_domain[dom_slug])
            lines.append(f"- `{dom_slug}` ({cnt} entries) -> `docs/atlas/domains/{num}-{dom_slug}.md` | {dom_title}")
        lines.append("")
        sec_ranges["DOMAINS"] = (s_b, len(lines) - 1)

        # Section C: Canonical & Validated Directives by Workflow Stage
        s_c = len(lines) + 1
        lines.append("## [SEC:STAGE_DIRECTIVES] IMPERATIVE_DIRECTIVES_BY_STAGE")
        for stg in VALID_STAGES:
            lines.append(f"### [STAGE:{stg}]")
            matched_rules = [
                e
                for e in entries
                if stg in (e.get("applicable_stages") or [])
                and (e.get("priority") in ("canonical", "P0") or e.get("experiment_status") in ("canonical", "validated"))
            ]
            if not matched_rules:
                lines.append("- (no canonical/P0 directives registered for this stage yet)")
            else:
                for e in matched_rules[:18]:
                    lines.append(f"- `[{e['id']}]` ({e['priority']}/{e['experiment_status']}): {e['agent_directive']}")
            lines.append("")
        sec_ranges["STAGE_DIRECTIVES"] = (s_c, len(lines) - 1)

        # Section D: Active Experiment Queue (Queued / Testing)
        s_d = len(lines) + 1
        lines.append("## [SEC:EXPERIMENT_QUEUE] PRIORITIZED_EXPERIMENTS_TO_TRY")
        if not queued_exps:
            lines.append("- (no queued experiments)")
            lines.append("")
        else:
            for e in queued_exps:
                cu = f" | EST_CU={e['est_cu']}" if e.get("est_cu") else ""
                tgts = f" | TARGETS={','.join(e['foundry_targets'])}" if e.get("foundry_targets") else ""
                spec = e.get("experiment_spec") or e["agent_directive"]
                sh_rel, sh_s, sh_e = shard_coords[e["id"]]
                lines.append(
                    f"- `[{e['priority']}:{e['experiment_status']}]` `{e['id']}` ({e['domain']}{cu}{tgts}) "
                    f"-> `{sh_rel}#L{sh_s}-L{sh_e}` :: {spec}"
                )
            lines.append("")
        sec_ranges["EXPERIMENT_QUEUE"] = (s_d, len(lines) - 1)

        # Section E: Canonical Playbooks Synthesis
        s_e = len(lines) + 1
        lines.append("## [SEC:PLAYBOOKS] CANONICAL_DOMAIN_PLAYBOOKS")
        any_pb = False
        for _, dom_slug, dom_title in DOMAIN_SPECS:
            pb_file = playbooks_dir / f"{dom_slug}.md"
            if pb_file.is_file():
                pb_txt = sanitize_atlas_text(pb_file.read_text(encoding="utf-8"))
                if pb_txt:
                    any_pb = True
                    lines.append(f"### [PLAYBOOK:{dom_slug}] {dom_title}")
                    lines.extend(pb_txt.splitlines())
                    lines.append("")
        if not any_pb:
            lines.append("- (domain playbooks live inside `docs/atlas/playbooks/<domain>.md`)")
            lines.append("")
        sec_ranges["PLAYBOOKS"] = (s_e, len(lines) - 1)

        # Section F: Primary High-Priority & Recent Entry Cards
        s_f = len(lines) + 1
        lines.append("## [SEC:CARDS] PRIMARY_ENTRY_CARDS")
        lines.append("")
        if not master_cards:
            lines.append("- (no entries ingested yet)")
            lines.append("")
        else:
            for ent in master_cards:
                c_start = len(lines) + 1
                lines.extend(_render_entry_card_lines(ent))
                master_entry_coords[ent["id"]] = (c_start, len(lines) - 1)
        if overflow_cards:
            lines.append("### [OVERFLOW_SHARD_POINTERS]")
            for ent in overflow_cards:
                sh_rel, sh_s, sh_e = shard_coords[ent["id"]]
                lines.append(
                    f"- `{ent['id']}` [{ent['priority']}/{ent['domain']}] {ent['title']} -> `{sh_rel}#L{sh_s}-L{sh_e}`"
                )
            lines.append("")
        sec_ranges["CARDS"] = (s_f, len(lines) - 1)

        return lines, sec_ranges, master_entry_coords

    sec_keys = ("PROTOCOL", "DOMAINS", "STAGE_DIRECTIVES", "EXPERIMENT_QUEUE", "PLAYBOOKS", "CARDS")
    placeholder_sec = [f"- `{k}` -> L0000-L0000" for k in sec_keys]
    _, sec_pass1, _ = _assemble_master(placeholder_sec)
    exact_sec = [f"- `{k}` -> L{sec_pass1[k][0]:04d}-L{sec_pass1[k][1]:04d}" for k in sec_keys]
    master_lines, final_sec_ranges, master_coords = _assemble_master(exact_sec)
    master_md = "\n".join(master_lines).rstrip() + "\n"

    if len(master_md.encode("utf-8")) > MAX_SHARD_BYTES:
        raise ValueError(f"Master ATLAS.md exceeded {MAX_SHARD_BYTES} bytes safety cap.")

    master_rel = "docs/atlas/ATLAS.md"
    master_abs = repo_root / master_rel
    if (master_abs.read_text(encoding="utf-8") if master_abs.is_file() else "") != master_md:
        drifted_files.append(master_rel)
        if not check_only:
            atomic_write_text(master_abs, master_md)

    # 3. Build deterministic JSON Search & Coordinate Index (`docs/atlas/index.json`)
    index_entries: List[Dict[str, Any]] = []
    for ent in entries:
        eid = ent["id"]
        sh_rel, sh_s, sh_e = shard_coords[eid]
        m_coord = master_coords.get(eid)
        index_entries.append(
            {
                "id": eid,
                "uid": ent.get("uid", ""),
                "title": ent["title"],
                "original_title": ent.get("original_title", ""),
                "lang_origin": ent.get("lang_origin", "en"),
                "kind": ent["kind"],
                "domain": ent["domain"],
                "applicable_stages": ent.get("applicable_stages", []),
                "priority": ent["priority"],
                "experiment_status": ent["experiment_status"],
                "published_date": ent["published_date"],
                "ingested_date": ent.get("ingested_date", ent["published_date"]),
                "source_name": ent["source_name"],
                "source_url": ent["source_url"],
                "agent_directive": ent["agent_directive"],
                "mechanism_and_math": ent["mechanism_and_math"],
                "hyperparams_or_config": ent.get("hyperparams_or_config") or {},
                "failure_modes": ent.get("failure_modes", ""),
                "foundry_targets": ent.get("foundry_targets", []),
                "experiment_spec": ent.get("experiment_spec", ""),
                "est_cu": ent.get("est_cu", ""),
                "tags": ent.get("tags", []),
                "shard_ref": f"{sh_rel}#L{sh_s}-L{sh_e}",
                "master_ref": f"{master_rel}#L{m_coord[0]}-L{m_coord[1]}" if m_coord else None,
            }
        )

    index_payload = {
        "schema_version": 1,
        "entry_count": len(index_entries),
        "queued_experiment_count": len(queued_exps),
        "by_domain_counts": {slug: len(by_domain[slug]) for slug in VALID_DOMAINS},
        "section_line_map": {k: [v[0], v[1]] for k, v in final_sec_ranges.items()},
        "entries": index_entries,
    }
    index_rel = "docs/atlas/index.json"
    index_abs = repo_root / index_rel
    index_rendered = json.dumps(index_payload, indent=2, ensure_ascii=False) + "\n"
    if (index_abs.read_text(encoding="utf-8") if index_abs.is_file() else "") != index_rendered:
        drifted_files.append(index_rel)
        if not check_only:
            atomic_write_text(index_abs, index_rendered)

    if not check_only:
        st = load_atlas_state(repo_root)
        st["last_build_utc"] = datetime.now(timezone.utc).isoformat()
        save_atlas_state(repo_root, st)

    return {
        "entry_count": len(index_entries),
        "queued_experiment_count": len(queued_exps),
        "master_bytes": len(master_md.encode("utf-8")),
        "drifted_files": drifted_files,
    }


# ---------------------------------------------------------------------------
# Sub-10ms Hybrid SQLite FTS5 BM25 + Facet Boosting Search & Agent Context Engine
# ---------------------------------------------------------------------------

def _load_index_entries(repo_root: Path) -> List[Dict[str, Any]]:
    idx_path = atlas_dir(repo_root) / "index.json"
    if idx_path.is_file():
        data = json.loads(idx_path.read_text(encoding="utf-8"))
        return list(data.get("entries", []))
    return load_all_entries(repo_root)


def _fts5_bm25_scores(entries: List[Dict[str, Any]], query: str) -> Dict[str, float]:
    """Run in-memory SQLite FTS5 Porter-stemmed BM25 ranking with pure-Python fallback."""
    tokens = TOKEN_RE.findall(query.lower())
    if not tokens or not entries:
        return {}
    try:
        conn = sqlite3.connect(":memory:")
        conn.execute(
            "CREATE VIRTUAL TABLE atlas_fts USING fts5("
            "id UNINDEXED, title, tags, directive, mechanism, failures, targets, "
            "tokenize='porter unicode61'"
            ")"
        )
        rows = [
            (
                e["id"],
                f"{e.get('title', '')} {e.get('original_title', '')}",
                " ".join(e.get("tags", [])),
                e.get("agent_directive", ""),
                e.get("mechanism_and_math", ""),
                f"{e.get('failure_modes', '')} {e.get('experiment_spec', '')}",
                " ".join(e.get("foundry_targets", [])),
            )
            for e in entries
        ]
        conn.executemany("INSERT INTO atlas_fts VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        # OR-query across sanitized prefix tokens so multi-term natural queries recall partial high-BM25 hits
        safe_terms = [f'"{t.replace(chr(34), "")}"*' for t in tokens[:12]]
        fts_expr = " OR ".join(safe_terms)
        hits = conn.execute(
            "SELECT id, bm25(atlas_fts, 0.0, 4.0, 4.5, 3.5, 2.2, 1.5, 1.5) AS rank "
            "FROM atlas_fts WHERE atlas_fts MATCH ? ORDER BY rank ASC LIMIT 80",
            (fts_expr,),
        ).fetchall()
        conn.close()
        # SQLite FTS5 bm25() returns negative numbers (more negative = better match)
        return { str(eid): max(0.1, -float(rank)) for eid, rank in hits }
    except sqlite3.Error:
        # Pure-Python lexical fallback
        scores: Dict[str, float] = {}
        for e in entries:
            blob = json.dumps(e, ensure_ascii=False).lower()
            s = sum(2.5 if t in e.get("title", "").lower() else (1.2 if t in blob else 0.0) for t in tokens)
            if s > 0:
                scores[e["id"]] = s
        return scores


def search_atlas(
    repo_root: Path,
    query: str = "",
    domain: Optional[str] = None,
    stage: Optional[str] = None,
    status: Optional[str] = None,
    kind: Optional[str] = None,
    product_slug: Optional[str] = None,
    top_k: int = 8,
) -> List[Dict[str, Any]]:
    """Hybrid FTS5 BM25 + workflow-stage + priority + product-tag search for agents."""
    entries = _load_index_entries(repo_root)
    if not entries:
        return []

    bm25_map = _fts5_bm25_scores(entries, query) if query.strip() else {}
    product_tags: set[str] = set()
    if product_slug:
        manifest_path = repo_root / "products" / product_slug / "product.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for t in manifest.get("tags", []):
                product_tags.add(str(t).strip().lower())
            for tok in TOKEN_RE.findall(str(manifest.get("summary", "")).lower()):
                if len(tok) >= 4:
                    product_tags.add(tok)

    prio_boost = {"canonical": 3.2, "P0": 2.6, "P1": 1.4, "P2": 0.5}
    status_boost = {"canonical": 2.0, "validated": 2.2, "queued": 1.3, "testing": 1.5, "reference": 0.6, "rejected": -1.5}

    scored: List[Tuple[float, Dict[str, Any]]] = []
    for ent in entries:
        if domain and ent.get("domain") != domain:
            continue
        if stage and stage not in (ent.get("applicable_stages") or []):
            continue
        if status and ent.get("experiment_status") != status:
            continue
        if kind and ent.get("kind") != kind:
            continue

        eid = ent["id"]
        lex = bm25_map.get(eid, 0.0)
        if query.strip() and lex <= 0.0:
            continue

        total = lex * 2.5
        total += prio_boost.get(str(ent.get("priority", "P2")), 0.0)
        total += status_boost.get(str(ent.get("experiment_status", "reference")), 0.0)
        if ent.get("kind") == "internal_lesson":
            total += 1.5
        if stage and stage in (ent.get("applicable_stages") or []):
            total += 2.5
        if product_tags:
            etags = set(ent.get("tags") or [])
            overlap = len(product_tags & etags)
            total += min(3.5, overlap * 1.1)

        copy_ent = dict(ent)
        copy_ent["_score"] = round(total, 3)
        scored.append((total, copy_ent))

    scored.sort(
        key=lambda pair: (
            -pair[0],
            -(int(str(pair[1].get("published_date", "1970-01-01")).replace("-", "")[:8] or "0")),
            str(pair[1].get("id", "")),
        )
    )
    return [item for _, item in scored[: max(1, top_k)]]


def format_agent_directives_block(
    repo_root: Path,
    results: Sequence[Dict[str, Any]],
    header: str = "ATLAS_CONTEXT",
) -> str:
    """Format search/context hits as a token-dense, directly actionable block for coding agents."""
    root_posix = repo_root.resolve().as_posix()
    lines = [f"<{header} count=\"{len(results)}\">"]
    if not results:
        lines.append("NO_MATCHING_ATLAS_ENTRIES")
        lines.append(f"</{header}>")
        return "\n".join(lines)

    for idx, r in enumerate(results, start=1):
        ref_rel = r.get("master_ref") or r.get("shard_ref") or "docs/atlas/ATLAS.md"
        lines.append(
            f"[{idx}] {r['id']} ({r['priority']}/{r['experiment_status']} | domain={r['domain']} | score={r.get('_score', 0)})"
        )
        lines.append(f"  TITLE: {r['title']}")
        lines.append(f"  DIRECTIVE: {r['agent_directive']}")
        lines.append(f"  MECHANISM: {r['mechanism_and_math']}")
        if r.get("hyperparams_or_config"):
            cfg_s = (
                json.dumps(r["hyperparams_or_config"], ensure_ascii=False, sort_keys=True)
                if isinstance(r["hyperparams_or_config"], (dict, list))
                else str(r["hyperparams_or_config"])
            )
            lines.append(f"  CONFIG: {cfg_s}")
        if r.get("failure_modes"):
            lines.append(f"  AVOID: {r['failure_modes']}")
        if r.get("experiment_spec") and r.get("experiment_status") in ("queued", "testing"):
            cu_s = f" [{r['est_cu']}]" if r.get("est_cu") else ""
            lines.append(f"  EXPERIMENT{cu_s}: {r['experiment_spec']}")
        lines.append(f"  REF: file:///{root_posix}/{ref_rel} | SRC: {r['source_url']}")
    lines.append(f"</{header}>")
    return "\n".join(lines)


def _extract_product_tokens(repo_root: Path, product_slug: Optional[str]) -> set[str]:
    tokens: set[str] = set()
    if not product_slug:
        return tokens
    tokens.add(product_slug.lower())
    for tok in TOKEN_RE.findall(product_slug.lower().replace("-", " ")):
        if len(tok) >= 3 and tok not in {"env", "bench", "rl"}:
            tokens.add(tok)
    manifest_path = repo_root / "products" / product_slug / "product.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for t in manifest.get("tags", []):
            clean_t = str(t).strip().lower()
            if clean_t:
                tokens.add(clean_t)
    return tokens


def _parse_iso_ordinal(date_str: Any) -> int:
    s = str(date_str or "").strip()[:10]
    if DATE_RE.match(s):
        try:
            return datetime.strptime(s, "%Y-%m-%d").date().toordinal()
        except ValueError:
            return 0
    return 0


def build_stage_context(
    repo_root: Path,
    stage: str,
    product_slug: Optional[str] = None,
    query: str = "",
    domain: Optional[str] = None,
    validated_k: int = 6,
    frontier_k: int = 4,
) -> Dict[str, Any]:
    """Build two-tier stage context: validated guardrails + fresh frontier radar for autonomous evaluation."""
    entries = _load_index_entries(repo_root)
    if not entries:
        return {
            "stage": stage,
            "product": product_slug,
            "validated_directives": [],
            "frontier_radar": [],
        }

    bm25_map = _fts5_bm25_scores(entries, query) if query.strip() else {}
    product_tokens = _extract_product_tokens(repo_root, product_slug)

    latest_ord = max(
        (max(_parse_iso_ordinal(e.get("ingested_date")), _parse_iso_ordinal(e.get("published_date"))) for e in entries),
        default=0,
    )

    prio_boost = {"canonical": 3.2, "P0": 2.6, "P1": 1.5, "P2": 0.6}
    val_status_boost = {"canonical": 2.0, "validated": 2.2}
    front_status_boost = {"queued": 1.8, "testing": 1.5, "reference": 0.9}

    validated_pool: List[Tuple[float, Dict[str, Any]]] = []
    frontier_pool: List[Tuple[float, Dict[str, Any]]] = []

    for ent in entries:
        if domain and ent.get("domain") != domain:
            continue
        if stage and stage not in (ent.get("applicable_stages") or []):
            continue
        est = str(ent.get("experiment_status", "reference"))
        if est == "rejected":
            continue

        eid = ent["id"]
        lex = bm25_map.get(eid, 0.0)
        if query.strip() and lex <= 0.0:
            continue

        etags = {str(t).strip().lower() for t in (ent.get("tags") or [])}
        target_blob = " ".join(str(t).lower() for t in (ent.get("foundry_targets") or []))
        prod_overlap = len(product_tokens & etags) if product_tokens else 0
        explicit_target_hit = bool(product_slug and product_slug.lower() in target_blob)
        prod_bonus = min(2.4, prod_overlap * 0.85) + (1.2 if explicit_target_hit else 0.0)

        is_validated_tier = est in ("canonical", "validated")
        if is_validated_tier:
            sc = lex * 2.5
            sc += prio_boost.get(str(ent.get("priority", "P2")), 0.0)
            sc += val_status_boost.get(est, 0.0)
            if ent.get("kind") == "internal_lesson":
                sc += 1.5
            sc += 2.5 + prod_bonus
            c_ent = dict(ent)
            c_ent["_score"] = round(sc, 3)
            validated_pool.append((sc, c_ent))
        elif est in ("queued", "testing", "reference") and ent.get("kind") != "internal_lesson":
            sc = lex * 2.5
            sc += prio_boost.get(str(ent.get("priority", "P2")), 0.0)
            sc += front_status_boost.get(est, 0.5)
            ent_ord = max(
                _parse_iso_ordinal(ent.get("ingested_date")),
                _parse_iso_ordinal(ent.get("published_date")),
            )
            age_days = max(0, latest_ord - ent_ord) if (latest_ord and ent_ord) else 999
            if age_days <= 3:
                sc += 2.2
            elif age_days <= 7:
                sc += 1.5
            elif age_days <= 14:
                sc += 0.7
            sc += 2.0 + prod_bonus
            c_ent = dict(ent)
            c_ent["_score"] = round(sc, 3)
            frontier_pool.append((sc, c_ent))

    def _sort_key(pair: Tuple[float, Dict[str, Any]]) -> Tuple[float, int, str]:
        d_ord = max(
            _parse_iso_ordinal(pair[1].get("ingested_date")),
            _parse_iso_ordinal(pair[1].get("published_date")),
        )
        return (-pair[0], -d_ord, str(pair[1].get("id", "")))

    validated_pool.sort(key=_sort_key)
    selected_validated = [item for _, item in validated_pool[: max(0, validated_k)]]

    # Greedy domain-diversified selection for Frontier Radar so agents see orthogonal breakthroughs
    remaining = list(frontier_pool)
    selected_frontier: List[Dict[str, Any]] = []
    dom_counts: Dict[str, int] = {}
    target_fk = max(0, frontier_k)
    while remaining and len(selected_frontier) < target_fk:
        best_idx = 0
        best_key: Optional[Tuple[float, int, str]] = None
        for idx, (base_sc, cand) in enumerate(remaining):
            dom_pen = 0.0 if domain else (1.35 * dom_counts.get(str(cand.get("domain", "")), 0))
            eff_sc = base_sc - dom_pen
            d_ord = max(
                _parse_iso_ordinal(cand.get("ingested_date")),
                _parse_iso_ordinal(cand.get("published_date")),
            )
            k = (-eff_sc, -d_ord, str(cand.get("id", "")))
            if best_key is None or k < best_key:
                best_key = k
                best_idx = idx
        _, chosen = remaining.pop(best_idx)
        cdom = str(chosen.get("domain", ""))
        dom_counts[cdom] = dom_counts.get(cdom, 0) + 1
        selected_frontier.append(chosen)

    return {
        "stage": stage,
        "product": product_slug,
        "validated_directives": selected_validated,
        "frontier_radar": selected_frontier,
    }


def _render_compact_directive_items(repo_root: Path, results: Sequence[Dict[str, Any]]) -> List[str]:
    root_posix = repo_root.resolve().as_posix()
    lines: List[str] = []
    for idx, r in enumerate(results, start=1):
        ref_rel = r.get("master_ref") or r.get("shard_ref") or "docs/atlas/ATLAS.md"
        ing_s = f" | ingested={r['ingested_date']}" if r.get("ingested_date") else ""
        lines.append(
            f"[{idx}] {r['id']} ({r['priority']}/{r['experiment_status']} | domain={r['domain']}{ing_s} | score={r.get('_score', 0)})"
        )
        lines.append(f"  TITLE: {r['title']}")
        lines.append(f"  DIRECTIVE: {r['agent_directive']}")
        lines.append(f"  MECHANISM: {r['mechanism_and_math']}")
        if r.get("hyperparams_or_config"):
            cfg_s = (
                json.dumps(r["hyperparams_or_config"], ensure_ascii=False, sort_keys=True)
                if isinstance(r["hyperparams_or_config"], (dict, list))
                else str(r["hyperparams_or_config"])
            )
            lines.append(f"  CONFIG: {cfg_s}")
        if r.get("failure_modes"):
            lines.append(f"  AVOID: {r['failure_modes']}")
        if r.get("experiment_spec") and r.get("experiment_status") in ("queued", "testing"):
            cu_s = f" [{r['est_cu']}]" if r.get("est_cu") else ""
            lines.append(f"  EXPERIMENT{cu_s}: {r['experiment_spec']}")
        lines.append(f"  REF: file:///{root_posix}/{ref_rel} | SRC: {r['source_url']}")
    return lines


def format_stage_context_block(
    repo_root: Path,
    context_payload: Dict[str, Any],
) -> str:
    """Render two-tier stage context: mandatory studio guardrails + optional frontier radar."""
    val_items = context_payload.get("validated_directives") or []
    front_items = context_payload.get("frontier_radar") or []
    stage = context_payload.get("stage") or "unknown"
    prod = context_payload.get("product")
    prod_attr = f' product="{prod}"' if prod else ""

    lines = [
        f'<ATLAS_CONTEXT stage="{stage}"{prod_attr} validated_count="{len(val_items)}" frontier_count="{len(front_items)}">'
    ]
    lines.append(f'<VALIDATED_DIRECTIVES count="{len(val_items)}" policy="MANDATORY_GUARDRAILS_AND_PROVEN_LESSONS">')
    if not val_items:
        lines.append("NO_VALIDATED_DIRECTIVES_FOR_STAGE")
    else:
        lines.extend(_render_compact_directive_items(repo_root, val_items))
    lines.append("</VALIDATED_DIRECTIVES>")

    lines.append(f'<FRONTIER_RADAR count="{len(front_items)}" policy="AUTONOMOUS_TRIAGE_OPTIONAL">')
    lines.append(
        "# EVALUATION_PROTOCOL: Recent external frontier findings matching this stage. Do NOT force-apply or test all of them."
    )
    lines.append(
        "# Read candidates intersecting your active bottlenecks, weigh expected quality/metric gain against complexity & CU cost, and adopt or ablate ONLY what you judge will raise final quality or test a worthwhile hypothesis."
    )
    lines.append(
        "# Close the loop ONLY when you empirically test a candidate: python tools/foundry.py atlas triage <id> --status <testing|validated|rejected> --notes \"...\""
    )
    if not front_items:
        lines.append("NO_FRONTIER_CANDIDATES_FOR_STAGE")
    else:
        lines.extend(_render_compact_directive_items(repo_root, front_items))
    lines.append("</FRONTIER_RADAR>")
    lines.append("</ATLAS_CONTEXT>")
    return "\n".join(lines)


def atlas_status_summary(repo_root: Path) -> Dict[str, Any]:
    """Return fast summary metrics for CLI and SessionStart checks."""
    st = load_atlas_state(repo_root)
    idx_path = atlas_dir(repo_root) / "index.json"
    entry_count = 0
    queued_count = 0
    by_domain: Dict[str, int] = {}
    if idx_path.is_file():
        idx = json.loads(idx_path.read_text(encoding="utf-8"))
        entry_count = int(idx.get("entry_count", 0))
        queued_count = int(idx.get("queued_experiment_count", 0))
        by_domain = dict(idx.get("by_domain_counts", {}))
    else:
        ents = load_all_entries(repo_root)
        entry_count = len(ents)
        queued_count = sum(1 for e in ents if e.get("experiment_status") in ("queued", "testing"))

    master_path = atlas_dir(repo_root) / "ATLAS.md"
    master_kb = round(master_path.stat().st_size / 1024, 1) if master_path.is_file() else 0.0
    return {
        "entry_count": entry_count,
        "queued_experiment_count": queued_count,
        "master_atlas_kb": master_kb,
        "last_harvest_utc": st.get("last_harvest_utc"),
        "last_build_utc": st.get("last_build_utc"),
        "seen_ids_tracked": len(st.get("seen_ids", [])),
        "by_domain_counts": by_domain,
    }
