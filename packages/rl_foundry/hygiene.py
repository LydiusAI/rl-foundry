"""Fast repository hygiene scanner: disk/secrets/NDA blocklist, brand checks, and editorial voice lint."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .storage import StorageManager

SECRET_PATTERNS = [
    ("openai_or_stripe_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("holdout_seed_assignment", re.compile(r"\bFOUNDRY_HOLDOUT_SEED\s*=\s*['\"]?(?!your[-_]|example|placeholder|<)[A-Za-z0-9_\-]{8,}")),
]

BANNED_AI_TELL_PATTERNS = [
    ("hype_opener", re.compile(r"\b(?:we are|we're)\s+(?:thrilled|excited|proud)\s+to\s+announce\b", re.IGNORECASE)),
    ("milestone_cliche", re.compile(r"\btoday\s+marks\s+a\s+major\s+milestone\b", re.IGNORECASE)),
    ("landscape_cliche", re.compile(r"\brapidly\s+evolving\s+landscape\b", re.IGNORECASE)),
    ("fast_paced_cliche", re.compile(r"\bfast-paced\s+world\b", re.IGNORECASE)),
    ("buzzword_delve", re.compile(r"\bdelve(?:s|d|ing)?\b", re.IGNORECASE)),
    ("buzzword_tapestry", re.compile(r"\btapestry\b", re.IGNORECASE)),
    ("buzzword_beacon", re.compile(r"\bbeacon\b", re.IGNORECASE)),
    ("buzzword_game_changer", re.compile(r"\bgame[- ]changer\b", re.IGNORECASE)),
    ("buzzword_revolutionary", re.compile(r"\brevolutionary\b", re.IGNORECASE)),
    ("buzzword_groundbreaking", re.compile(r"\bgroundbreaking\b", re.IGNORECASE)),
    ("buzzword_cutting_edge", re.compile(r"\bcutting[- ]edge\b", re.IGNORECASE)),
    ("buzzword_paradigm_shift", re.compile(r"\bparadigm\s+shift\b", re.IGNORECASE)),
    ("buzzword_unlock_power", re.compile(r"\bunlock\s+the\s+power\s+of\b", re.IGNORECASE)),
    ("buzzword_supercharge", re.compile(r"\bsupercharge(?:s|d|ing)?\b", re.IGNORECASE)),
    ("buzzword_unleash", re.compile(r"\bunleash(?:es|ed|ing)?\b", re.IGNORECASE)),
    ("buzzword_seamless", re.compile(r"\bseamless(?:ly)?\b", re.IGNORECASE)),
    ("buzzword_holistic", re.compile(r"\bholistic(?:ally)?\b", re.IGNORECASE)),
    ("buzzword_synergy", re.compile(r"\bsynerg(?:y|ies|istic)\b", re.IGNORECASE)),
    # Match promotional verb forms ('elevate', 'elevates', 'elevating') without flagging SRE terms like 'elevated error rate'.
    ("buzzword_elevate", re.compile(r"\belevat(?:e|es|ing)\b", re.IGNORECASE)),
    ("buzzword_democratize", re.compile(r"\bdemocratiz(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("buzzword_leverage", re.compile(r"\bleverag(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("contrast_not_just", re.compile(r"\b(?:it'?s|this\s+is|that'?s)\s+not\s+just\b", re.IGNORECASE)),
    # Em dash (U+2014) is the most recognizable LLM punctuation tell. Use a comma, colon, period, or parentheses.
    # En dash (U+2013) stays allowed for numeric ranges such as 4B\u20139B.
    ("em_dash", re.compile("\u2014")),
]

# Pictographic emojis + common AI-tell dingbat emojis (✅✨❌❎❓❗➡⭐⚠⚡), while keeping plain ✓ (U+2713) and ✗ (U+2717).
EMOJI_PATTERN = re.compile(
    "[\U0001F300-\U0001F6FF\U0001F900-\U0001FAFF\u2600-\u26FF"
    "\u2705\u2728\u274C\u274E\u2753-\u2755\u2757\u27A1\u2B50]"
)

EDITORIAL_LINT_EXEMPT_FILES = {
    ".agents/rules/editorial-voice.md",
    "docs/plans/brand-and-growth-playbook.md",
}

TEXT_EXTENSIONS = {
    ".py", ".md", ".json", ".yml", ".yaml", ".toml", ".txt", ".ps1", ".sh", ".html", ".css", ".js", ".vbs", ".svg",
}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}

REQUIRED_BRAND_KEYS = {
    "studio_name",
    "legal_entity",
    "location",
    "tagline",
    "description",
    "website_url",
    "github_org",
    "huggingface_org",
    "contact_email",
    "accent_color",
    "accent_secondary",
    "channels",
    "visual_signature",
    "origin",
    "request_templates",
}

REQUIRED_TEMPLATE_KEYS = {
    "id",
    "title",
    "audience",
    "summary",
    "deliverables",
    "subject",
    "body_template",
}

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{3}(?:[0-9A-Fa-f]{3})?(?:[0-9A-Fa-f]{2})?$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class HygieneReport:
    total_size_mb: float
    file_count: int
    violations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return len(self.violations) == 0

    def to_dict(self) -> Dict[str, object]:
        return {
            "passed": self.passed,
            "total_size_mb": round(self.total_size_mb, 3),
            "file_count": self.file_count,
            "violations": list(self.violations),
            "warnings": list(self.warnings),
        }


def load_private_blocklist(repo_root: Path) -> List[str]:
    path = repo_root / "config" / "private_blocklist.local.txt"
    if not path.is_file():
        return []
    terms: List[str] = []
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            terms.append(line.lower())
    return terms


def scan_text_for_leaks(text: str, blocklist_terms: List[str]) -> List[str]:
    hits: List[str] = []
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            hits.append(f"secret_pattern:{label}")
    lowered = text.lower()
    for term in blocklist_terms:
        if term in lowered:
            hits.append(f"private_blocklist_term:{term}")
    return hits


def lint_editorial_voice(text: str, rel_posix: str = "") -> List[str]:
    """Check public-facing text for banned AI-tell phrases or pictographic emoji clutter."""
    if rel_posix in EDITORIAL_LINT_EXEMPT_FILES:
        return []
    hits: List[str] = []
    for label, pattern in BANNED_AI_TELL_PATTERNS:
        match = pattern.search(text)
        if match:
            line_no = text.count("\n", 0, match.start()) + 1
            hits.append(f"ai_tell:{label}('{match.group(0)}' at L{line_no})")
    emoji_match = EMOJI_PATTERN.search(text)
    if emoji_match:
        line_no = text.count("\n", 0, emoji_match.start()) + 1
        hits.append(f"ai_tell:emoji_in_technical_copy(U+{ord(emoji_match.group(0)):04X} at L{line_no})")
    return hits


def is_editorial_lint_target(rel_posix: str) -> bool:
    """Return True for curated public-facing files governed by editorial-voice.md."""
    if rel_posix in EDITORIAL_LINT_EXEMPT_FILES:
        return False
    if rel_posix in {"README.md", "site/app.js"}:
        return True
    if rel_posix.startswith("site/") and not rel_posix.startswith("site/data/") and rel_posix.endswith(".html"):
        return True
    if rel_posix.startswith("docs/brand/") and rel_posix.endswith(".md"):
        return True
    if rel_posix.startswith("docs/templates/") and rel_posix.endswith(".md"):
        return True
    if rel_posix.startswith("comms/queue/") and rel_posix.endswith(".md"):
        return True
    parts = rel_posix.split("/")
    if len(parts) == 3 and parts[0] == "products" and not parts[1].startswith("_") and parts[2] == "README.md":
        return True
    return False


def scan_editorial_voice(repo_root: Path, paths: Optional[Iterable[Path]] = None) -> List[str]:
    """Scan curated public-facing files (or a targeted subset) for banned AI tells."""
    root = repo_root.resolve()
    candidates: List[Path] = []
    if paths is not None:
        for p in paths:
            if p.is_file():
                try:
                    rel_posix = p.resolve().relative_to(root).as_posix()
                except ValueError:
                    continue
                if is_editorial_lint_target(rel_posix):
                    candidates.append(p.resolve())
    else:
        direct_files = [root / "README.md", root / "site" / "app.js"]
        for df in direct_files:
            if df.is_file():
                candidates.append(df)
        site_dir = root / "site"
        if site_dir.is_dir():
            candidates.extend(sorted(p for p in site_dir.rglob("*.html") if p.is_file() and "data" not in p.relative_to(site_dir).parts))
        for sub in (root / "docs" / "brand", root / "docs" / "templates", root / "comms" / "queue"):
            if sub.is_dir():
                candidates.extend(sorted(p for p in sub.rglob("*.md") if p.is_file()))
        products_dir = root / "products"
        if products_dir.is_dir():
            for child in sorted(products_dir.iterdir()):
                if child.is_dir() and not child.name.startswith("_"):
                    readme = child / "README.md"
                    if readme.is_file():
                        candidates.append(readme)

    violations: List[str] = []
    for path in candidates:
        rel_posix = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        for hit in lint_editorial_voice(text, rel_posix):
            violations.append(f"{rel_posix}: {hit}")
    return violations


def validate_brand_config(
    repo_root: Path,
    strict_placeholders: bool = False,
) -> Tuple[List[str], List[str]]:
    """Validate `config/brand.json` schema, internal consistency, editorial voice, and placeholders."""
    errors: List[str] = []
    warnings: List[str] = []
    brand_path = repo_root / "config" / "brand.json"
    if not brand_path.is_file():
        return ["config/brand.json is missing"], warnings

    try:
        brand = json.loads(brand_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"config/brand.json invalid JSON: {exc}"], warnings

    if not isinstance(brand, dict):
        return ["config/brand.json root must be a JSON object"], warnings

    missing = REQUIRED_BRAND_KEYS - set(brand.keys())
    if missing:
        errors.append(f"config/brand.json missing required keys: {sorted(missing)}")

    # Validate nested dict sections
    for section in ("origin", "channels", "visual_signature"):
        if section in brand and not isinstance(brand[section], dict):
            errors.append(f"config/brand.json '{section}' must be a JSON object")

    vs = brand.get("visual_signature") if isinstance(brand.get("visual_signature"), dict) else {}
    channels = brand.get("channels") if isinstance(brand.get("channels"), dict) else {}
    origin = brand.get("origin") if isinstance(brand.get("origin"), dict) else {}

    # Validate hex color tokens in visual_signature
    color_keys = ("bg", "panel", "panel_alt", "border", "grid", "text", "muted", "gold", "gold_dim", "steel", "success", "danger")
    for ck in color_keys:
        val = vs.get(ck)
        if val is not None and (not isinstance(val, str) or not HEX_COLOR_RE.match(val.strip())):
            errors.append(f"config/brand.json visual_signature.{ck} must be a valid hex color (got {val!r})")

    # Enforce Single-Source-of-Truth equality between legacy top-level keys and structured sections
    if vs.get("gold") and brand.get("accent_color") and str(brand["accent_color"]).lower() != str(vs["gold"]).lower():
        errors.append("config/brand.json drift: accent_color must match visual_signature.gold")
    if vs.get("steel") and brand.get("accent_secondary") and str(brand["accent_secondary"]).lower() != str(vs["steel"]).lower():
        errors.append("config/brand.json drift: accent_secondary must match visual_signature.steel")
    if channels.get("github") and brand.get("github_org") and str(brand["github_org"]) != str(channels["github"]):
        errors.append("config/brand.json drift: github_org must match channels.github")
    if channels.get("huggingface") and brand.get("huggingface_org") and str(brand["huggingface_org"]) != str(channels["huggingface"]):
        errors.append("config/brand.json drift: huggingface_org must match channels.huggingface")

    # Check copy fields inside brand.json against editorial voice rules
    for field_name in ("tagline", "description"):
        val = str(brand.get(field_name, ""))
        for hit in lint_editorial_voice(val, f"config/brand.json#{field_name}"):
            errors.append(f"config/brand.json ({field_name}): {hit}")

    for k in ("headline", "summary", "connection"):
        for hit in lint_editorial_voice(str(origin.get(k, "")), f"config/brand.json#origin.{k}"):
            errors.append(f"config/brand.json (origin.{k}): {hit}")

    templates = brand.get("request_templates")
    if not isinstance(templates, list) or len(templates) == 0:
        errors.append("config/brand.json request_templates must be a non-empty list")
    else:
        seen_ids: set[str] = set()
        for idx, tmpl in enumerate(templates):
            if not isinstance(tmpl, dict):
                errors.append(f"config/brand.json request_templates[{idx}] must be an object")
                continue
            t_missing = REQUIRED_TEMPLATE_KEYS - set(tmpl.keys())
            if t_missing:
                errors.append(f"config/brand.json request_templates[{idx}] missing keys: {sorted(t_missing)}")
            tid = str(tmpl.get("id", ""))
            if not tid:
                errors.append(f"config/brand.json request_templates[{idx}] id must be non-empty")
            elif tid in seen_ids:
                errors.append(f"config/brand.json duplicate request_template id '{tid}'")
            seen_ids.add(tid)

            # Editorial voice lint across all human-visible template fields
            for tf in ("title", "summary", "subject", "body_template"):
                for hit in lint_editorial_voice(str(tmpl.get(tf, "")), f"brand.json#template.{tid}.{tf}"):
                    errors.append(f"config/brand.json (request_template '{tid}'.{tf}): {hit}")
            if isinstance(tmpl.get("deliverables"), list):
                for d_idx, item in enumerate(tmpl["deliverables"]):
                    for hit in lint_editorial_voice(str(item), f"brand.json#template.{tid}.deliverables[{d_idx}]"):
                        errors.append(f"config/brand.json (request_template '{tid}'.deliverables[{d_idx}]): {hit}")

    # Detect placeholder or empty URLs/emails (warnings during dev, hard errors in strict release mode)
    placeholder_fields: List[Tuple[str, Any, bool]] = [
        ("website_url", brand.get("website_url", ""), False),
        ("github_org", brand.get("github_org", ""), False),
        ("huggingface_org", brand.get("huggingface_org", ""), False),
        ("contact_email", brand.get("contact_email", ""), True),
    ]
    for cname, curl in channels.items():
        placeholder_fields.append((f"channels.{cname}", curl, False))

    placeholder_hits: List[Tuple[str, str]] = []
    for fname, raw_val, is_email in placeholder_fields:
        sval = str(raw_val or "").strip()
        is_placeholder = (not sval) or ("example.org" in sval) or ("your-org" in sval)
        invalid_email = is_email and bool(sval) and not EMAIL_RE.match(sval)
        if invalid_email:
            errors.append(f"config/brand.json '{fname}' is not a valid email address: '{sval}'")
        elif is_placeholder:
            placeholder_hits.append((fname, sval))

    if placeholder_hits:
        if strict_placeholders:
            for fname, sval in placeholder_hits:
                errors.append(f"config/brand.json '{fname}' still uses placeholder or empty value '{sval}'")
        else:
            sample = ", ".join(fname for fname, _ in placeholder_hits[:4])
            more = f" (+{len(placeholder_hits) - 4} more)" if len(placeholder_hits) > 4 else ""
            warnings.append(
                f"config/brand.json still has {len(placeholder_hits)} placeholder field(s): "
                f"{sample}{more} — replace before public launch (`release-check --strict-brand`)"
            )

    return errors, warnings


def _scan_single_file(
    path: Path,
    repo_root: Path,
    storage: StorageManager,
    max_file_bytes: int,
    blocklist: List[str],
) -> tuple[int, List[str]]:
    try:
        rel = path.relative_to(repo_root)
    except ValueError:
        return 0, [f"{path}: path resolves outside repository root"]
    rel_posix = rel.as_posix()
    size = path.stat().st_size
    if rel_posix == "config/private_blocklist.local.txt":
        return size, []

    violations: List[str] = []
    forbidden_reason = storage.is_forbidden_local_path(path)
    if forbidden_reason:
        violations.append(f"{rel}: {forbidden_reason}")
    if size > max_file_bytes:
        violations.append(
            f"{rel}: {size / (1024 * 1024):.2f} MB exceeds local limit ({storage.config['local_repo_max_file_mb']} MB)"
        )
    if path.suffix.lower() in TEXT_EXTENSIONS and size <= 512 * 1024:
        content = path.read_text(encoding="utf-8", errors="ignore")
        for hit in scan_text_for_leaks(content, blocklist):
            violations.append(f"{rel}: leak detected ({hit})")
    return size, violations


def scan_paths(repo_root: Path, paths: Iterable[Path]) -> HygieneReport:
    """Fast targeted hygiene scan for `foundry check --changed` / pre-commit."""
    root_resolved = repo_root.resolve()
    storage = StorageManager(root_resolved)
    max_file_bytes = int(float(storage.config["local_repo_max_file_mb"]) * 1024 * 1024)
    blocklist = load_private_blocklist(root_resolved)

    path_list = [p for p in paths if p.is_file()]
    total_bytes = 0
    file_count = 0
    violations: List[str] = []
    for p in path_list:
        file_count += 1
        sz, errs = _scan_single_file(p.resolve(), root_resolved, storage, max_file_bytes, blocklist)
        total_bytes += sz
        violations.extend(errs)

    violations.extend(scan_editorial_voice(root_resolved, paths=path_list))
    return HygieneReport(total_size_mb=total_bytes / (1024 * 1024), file_count=file_count, violations=violations)


def scan_repository(repo_root: Path) -> HygieneReport:
    """Scan local C:\\ repo via pruned os.walk (never descends into .git or touches G:\\)."""
    repo_root = repo_root.resolve()
    storage = StorageManager(repo_root)
    max_file_bytes = int(float(storage.config["local_repo_max_file_mb"]) * 1024 * 1024)
    max_total_mb = float(storage.config["local_repo_max_total_mb"])
    forbidden_dirs = {d.lower() for d in storage.config.get("forbidden_local_dirs", [])}
    blocklist = load_private_blocklist(repo_root)

    violations: List[str] = []
    warnings: List[str] = []
    total_bytes = 0
    file_count = 0

    for dirpath, dirnames, filenames in os.walk(repo_root):
        cur = Path(dirpath)
        kept_dirs: List[str] = []
        for d in dirnames:
            if d in SKIP_DIRS:
                continue
            if d.lower() in forbidden_dirs:
                violations.append(f"Forbidden directory in local repo: {(cur / d).relative_to(repo_root)}")
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in filenames:
            path = cur / fname
            file_count += 1
            sz, errs = _scan_single_file(path, repo_root, storage, max_file_bytes, blocklist)
            total_bytes += sz
            violations.extend(errs)

    total_mb = total_bytes / (1024 * 1024)
    if total_mb > max_total_mb:
        violations.append(f"Total repo size {total_mb:.2f} MB exceeds cap ({max_total_mb} MB)")

    violations.extend(scan_editorial_voice(repo_root))

    brand_errs, brand_warns = validate_brand_config(repo_root, strict_placeholders=False)
    violations.extend(brand_errs)
    warnings.extend(brand_warns)

    disk = storage.local_disk_status()
    if not disk["disk_healthy"]:
        warnings.append(f"Low local free disk space: {disk['free_gb']} GB (< {disk['min_free_gb']} GB)")

    return HygieneReport(
        total_size_mb=total_mb,
        file_count=file_count,
        violations=violations,
        warnings=warnings,
    )
