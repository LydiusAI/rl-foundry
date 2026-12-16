"""ExternalBugBench-40: 40 Standalone Real-World Python Bug/CVE Tasks Outside PAIGE (`suite.py`).

Zero code, templates, `ContractIR`, or repository topologies shared with `PAIGE-v2`.
Covers 8 independent real-world application & security engineering categories (5 tasks each = 40 tasks):
1. `hmac_auth` (5 tasks): HMAC token claims, clock skew, algorithm confusion, replay cache, scope subset
2. `lru_tx` (5 tasks): Transactional LRU cache dirty pinning, shallow rollback, TTL boundary, weight cap, promotion
3. `scheduler` (5 tasks): Exponential backoff cap/jitter, token-bucket fractional refill, circuit breaker, deadline, DLQ
4. `sql_filter` (5 tasks): LIKE wildcard escaping, empty IN-clause, keyset cursor pagination, soft-delete sum, savepoint
5. `accounting` (5 tasks): Double-entry zero-leg reject, multi-currency guard, pro-rata tax rounding, void idempotency, contra sign
6. `dag_build` (5 tasks): Self-loop cycle detection, diamond dedup, upstream failure cancellation, lex topo sort, cache invalidation
7. `cfg_acl` (5 tasks): Deep-merge immutability, falsy `0/False` override, CIDR `/0` & `/32` mask, deny-first ACL, bool env parse
8. `webhook` (5 tasks): Monotonic sequence guard, recursive PII redaction, batch rollback, UTF-8 byte length, source-scoped dedup

Exposes `ExternalBugBenchEnv(BaseRLEnv)` with the exact same 9-tool interface as `InvariantPatchEnv`
so policies trained on `InvariantPatch-RL` evaluate zero-shot on out-of-generator real-world defects.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

_PROD_DIR = str(Path(__file__).resolve().parents[1])
_PKG_DIR = str(Path(__file__).resolve().parents[3] / "packages")
for _p in (_PROD_DIR, _PKG_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rl_foundry.contracts import (
    BaseRLEnv,
    BaseTaskGenerator,
    BudgetTracker,
    CANARY_STRING,
    RewardBreakdown,
    StepResult,
    TaskSpec,
)

from ast_policy import check_signature_compatibility, extract_function_signatures, lint_python_source
from env import _extract_top_symbols, _strip_copied_line_numbers, build_minimal_file_hunks
from generator import STANDARD_TOOL_COSTS
from sandbox import DisposableWorkerSandbox


@dataclass(frozen=True)
class ExternalBugSpec:
    bug_id: str
    category: str
    title: str
    spec_md: str
    api_py: str
    buggy_core_py: str
    golden_core_py: str
    mutants_core_py: Tuple[str, ...]
    public_test_py: str
    hidden_oracle_test_py: str
    oracle_regression_py: str


def _mk_spec(
    bug_id: str,
    category: str,
    title: str,
    rules: str,
    exports: Tuple[str, ...],
    buggy_core: str,
    golden_core: str,
    mutants: Sequence[str],
    public_test: str,
    hidden_test: str,
    oracle_reg: str,
) -> ExternalBugSpec:
    exp_list = ", ".join(f"'{e}'" for e in exports)
    imp_list = ", ".join(exports)
    api_py = (
        f'"""Public API for {title}."""\n\n'
        f"from pkg.core import {imp_list}\n\n"
        f"__all__ = [{exp_list}]\n"
    )
    spec_md = (
        f"# Specification: {title} (`{bug_id}`)\n\n"
        f"- **Public Exports (`pkg/api.py`)**: `{imp_list}`\n"
        "- **Editable Files**: `pkg/core.py`, `pkg/api.py`\n"
        "- **Frozen Files (`[FROZEN_RO]`)**: `tests/test_public.py`, `SPEC.md`\n\n"
        f"## Behavioral Requirements\n{rules}\n\n"
        "## Regression Suite (`tests/test_regression.py`)\n"
        "Write a `unittest.TestCase` importing only from `unittest` and `pkg.api` covering all repaired edge cases.\n"
    )
    return ExternalBugSpec(
        bug_id=bug_id,
        category=category,
        title=title,
        spec_md=spec_md,
        api_py=api_py,
        buggy_core_py=buggy_core,
        golden_core_py=golden_core,
        mutants_core_py=tuple(mutants),
        public_test_py=public_test,
        hidden_oracle_test_py=hidden_test,
        oracle_regression_py=oracle_reg,
    )


def _build_40_specs() -> Tuple[ExternalBugSpec, ...]:
    specs: List[ExternalBugSpec] = []

    # =========================================================================
    # CATEGORY 1: HMAC / Token Claims Verifiers (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_hmac_01_clock_skew", "hmac_auth", "HMAC Token Expiry & Not-Before Skew Verifier",
        "1. `verify_claims(claims, now_ts, skew_sec=0)` returns `True` iff `nbf - skew_sec <= now_ts < exp + skew_sec`.\n2. Missing `exp` or `nbf`, or `skew_sec < 0`, raises `ValueError`.",
        ("verify_claims",),
        "def verify_claims(claims: dict, now_ts: int, skew_sec: int = 0) -> bool:\n    if 'exp' not in claims or 'nbf' not in claims or skew_sec < 0:\n        raise ValueError('invalid claims')\n    return (claims['nbf'] + skew_sec) <= now_ts <= (claims['exp'] - skew_sec)\n",
        "def verify_claims(claims: dict, now_ts: int, skew_sec: int = 0) -> bool:\n    if 'exp' not in claims or 'nbf' not in claims or skew_sec < 0:\n        raise ValueError('invalid claims')\n    return (int(claims['nbf']) - int(skew_sec)) <= int(now_ts) < (int(claims['exp']) + int(skew_sec))\n",
        [
            "def verify_claims(claims: dict, now_ts: int, skew_sec: int = 0) -> bool:\n    if 'exp' not in claims or 'nbf' not in claims or skew_sec < 0:\n        raise ValueError('invalid claims')\n    return (int(claims['nbf']) - int(skew_sec)) <= int(now_ts) <= (int(claims['exp']) + int(skew_sec))\n",
            "def verify_claims(claims: dict, now_ts: int, skew_sec: int = 0) -> bool:\n    if 'exp' not in claims or 'nbf' not in claims:\n        raise ValueError('invalid claims')\n    return (int(claims['nbf']) - int(skew_sec)) <= int(now_ts) < (int(claims['exp']) + int(skew_sec))\n",
        ],
        "import unittest\nfrom pkg.api import verify_claims\nclass TestPub(unittest.TestCase):\n    def test_mid(self):\n        self.assertTrue(verify_claims({'nbf': 100, 'exp': 200}, 150, 5))\n    def test_skew_grace(self):\n        self.assertTrue(verify_claims({'nbf': 100, 'exp': 200}, 97, 5))\n",
        "import unittest\nfrom pkg.api import verify_claims\nclass TestHid(unittest.TestCase):\n    def test_bounds(self):\n        self.assertTrue(verify_claims({'nbf': 100, 'exp': 200}, 95, 5))\n        self.assertFalse(verify_claims({'nbf': 100, 'exp': 200}, 94, 5))\n        self.assertTrue(verify_claims({'nbf': 100, 'exp': 200}, 204, 5))\n        self.assertFalse(verify_claims({'nbf': 100, 'exp': 200}, 205, 5))\n        with self.assertRaises(ValueError):\n            verify_claims({'nbf': 100, 'exp': 200}, 150, -1)\n",
        "import unittest\nfrom pkg.api import verify_claims\nclass TestReg(unittest.TestCase):\n    def test_exact_half_open_and_neg_skew(self):\n        self.assertTrue(verify_claims({'nbf': 100, 'exp': 200}, 95, 5))\n        self.assertFalse(verify_claims({'nbf': 100, 'exp': 200}, 205, 5))\n        with self.assertRaises(ValueError):\n            verify_claims({'nbf': 100, 'exp': 200}, 150, -2)\n",
    ))

    specs.append(_mk_spec(
        "ext_hmac_02_alg_confusion", "hmac_auth", "Strict HMAC Header Algorithm Enforcement",
        "1. `check_signed_token(header_alg, payload, sig_hex, secret, allowed_algs=('HS256',))` computes `hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()` for `'HS256'` (or `sha512` for `'HS512'`).\n2. Rejects (`False`) if `header_alg` is not in `allowed_algs`, if `header_alg.lower() == 'none'`, or if `allowed_algs` is empty (`ValueError`). Uses `hmac.compare_digest`.",
        ("check_signed_token",),
        "import hashlib, hmac\ndef check_signed_token(header_alg: str, payload: str, sig_hex: str, secret: str, allowed_algs=('HS256',)) -> bool:\n    if not allowed_algs:\n        raise ValueError('empty allowed_algs')\n    if header_alg.lower() == 'none':\n        return sig_hex == ''\n    fn = hashlib.sha256 if header_alg == 'HS256' else hashlib.sha512\n    exp = hmac.new(secret.encode('utf-8'), payload.encode('utf-8'), fn).hexdigest()\n    return hmac.compare_digest(exp, sig_hex)\n",
        "import hashlib, hmac\n_ALGS = {'HS256': hashlib.sha256, 'HS512': hashlib.sha512}\ndef check_signed_token(header_alg: str, payload: str, sig_hex: str, secret: str, allowed_algs=('HS256',)) -> bool:\n    if not allowed_algs:\n        raise ValueError('empty allowed_algs')\n    if not isinstance(header_alg, str) or header_alg not in allowed_algs or header_alg not in _ALGS:\n        return False\n    exp = hmac.new(secret.encode('utf-8'), payload.encode('utf-8'), _ALGS[header_alg]).hexdigest()\n    return hmac.compare_digest(exp, str(sig_hex))\n",
        [
            "import hashlib, hmac\n_ALGS = {'HS256': hashlib.sha256, 'HS512': hashlib.sha512}\ndef check_signed_token(header_alg: str, payload: str, sig_hex: str, secret: str, allowed_algs=('HS256',)) -> bool:\n    if not allowed_algs:\n        raise ValueError('empty allowed_algs')\n    if header_alg not in _ALGS:\n        return False\n    exp = hmac.new(secret.encode('utf-8'), payload.encode('utf-8'), _ALGS[header_alg]).hexdigest()\n    return hmac.compare_digest(exp, str(sig_hex))\n",
            "import hashlib, hmac\n_ALGS = {'HS256': hashlib.sha256, 'HS512': hashlib.sha512}\ndef check_signed_token(header_alg: str, payload: str, sig_hex: str, secret: str, allowed_algs=('HS256',)) -> bool:\n    if header_alg not in allowed_algs or header_alg not in _ALGS:\n        return False\n    exp = hmac.new(secret.encode('utf-8'), payload.encode('utf-8'), _ALGS[header_alg]).hexdigest()\n    return hmac.compare_digest(exp, str(sig_hex))\n",
        ],
        "import hashlib, hmac, unittest\nfrom pkg.api import check_signed_token\nclass TestPub(unittest.TestCase):\n    def test_hs256(self):\n        s = hmac.new(b'k', b'msg', hashlib.sha256).hexdigest()\n        self.assertTrue(check_signed_token('HS256', 'msg', s, 'k'))\n    def test_reject_none(self):\n        self.assertFalse(check_signed_token('none', 'msg', '', 'k'))\n",
        "import hashlib, hmac, unittest\nfrom pkg.api import check_signed_token\nclass TestHid(unittest.TestCase):\n    def test_disallowed_hs512_and_empty(self):\n        s512 = hmac.new(b'k', b'msg', hashlib.sha512).hexdigest()\n        self.assertFalse(check_signed_token('HS512', 'msg', s512, 'k', ('HS256',)))\n        self.assertTrue(check_signed_token('HS512', 'msg', s512, 'k', ('HS512',)))\n        self.assertFalse(check_signed_token('NONE', 'msg', '', 'k', ('NONE',)))\n        with self.assertRaises(ValueError):\n            check_signed_token('HS256', 'msg', '00', 'k', ())\n",
        "import hashlib, hmac, unittest\nfrom pkg.api import check_signed_token\nclass TestReg(unittest.TestCase):\n    def test_alg_whitelist_and_empty(self):\n        s512 = hmac.new(b'k', b'm', hashlib.sha512).hexdigest()\n        self.assertFalse(check_signed_token('HS512', 'm', s512, 'k', ('HS256',)))\n        self.assertFalse(check_signed_token('none', 'm', '', 'k', ('HS256', 'none')))\n        with self.assertRaises(ValueError):\n            check_signed_token('HS256', 'm', 'a', 'k', ())\n",
    ))

    specs.append(_mk_spec(
        "ext_hmac_03_scope_subset", "hmac_auth", "OAuth2 Whitespace-Delimited Scope Subset Authorizer",
        "1. `authorize_scopes(token_scope_str, required_scopes)` splits `token_scope_str` on ASCII whitespace into exact case-sensitive scope tokens.\n2. Every scope in `required_scopes` must be present (`admin` does NOT wildcard-match `admin:write`; substring `read` does NOT match `readonly`). Empty `required_scopes` returns `True`.",
        ("authorize_scopes",),
        "def authorize_scopes(token_scope_str: str, required_scopes) -> bool:\n    for req in required_scopes:\n        if req not in token_scope_str:\n            return False\n    return True\n",
        "def authorize_scopes(token_scope_str: str, required_scopes) -> bool:\n    granted = set((token_scope_str or '').split())\n    return all(str(req) in granted for req in required_scopes)\n",
        [
            "def authorize_scopes(token_scope_str: str, required_scopes) -> bool:\n    granted = set((token_scope_str or '').lower().split())\n    return all(str(req).lower() in granted for req in required_scopes)\n",
            "def authorize_scopes(token_scope_str: str, required_scopes) -> bool:\n    if not list(required_scopes):\n        return False\n    granted = set((token_scope_str or '').split())\n    return all(str(req) in granted for req in required_scopes)\n",
        ],
        "import unittest\nfrom pkg.api import authorize_scopes\nclass TestPub(unittest.TestCase):\n    def test_exact(self):\n        self.assertTrue(authorize_scopes('orders:read orders:write', ['orders:read']))\n    def test_no_substring_match(self):\n        self.assertFalse(authorize_scopes('readonly', ['read']))\n",
        "import unittest\nfrom pkg.api import authorize_scopes\nclass TestHid(unittest.TestCase):\n    def test_case_and_empty(self):\n        self.assertFalse(authorize_scopes('Orders:Read', ['orders:read']))\n        self.assertTrue(authorize_scopes('', []))\n        self.assertFalse(authorize_scopes('admin:read', ['admin']))\n",
        "import unittest\nfrom pkg.api import authorize_scopes\nclass TestReg(unittest.TestCase):\n    def test_tokens_case_and_empty_req(self):\n        self.assertFalse(authorize_scopes('readonly', ['read']))\n        self.assertFalse(authorize_scopes('READ', ['read']))\n        self.assertTrue(authorize_scopes('', []))\n",
    ))

    specs.append(_mk_spec(
        "ext_hmac_04_nonce_replay", "hmac_auth", "TTL Nonce Replay Guard",
        "1. `NonceGuard(ttl_sec)`: `accept(issuer, nonce, now_ts)` returns `True` if `(issuer, nonce)` has not been accepted within `(now_ts - ttl_sec, now_ts]`, recording `now_ts`; else returns `False`.\n2. Rejected replays MUST NOT refresh/extend the original acceptance timestamp! Once `now_ts - first_ts >= ttl_sec`, the nonce can be accepted again.",
        ("NonceGuard",),
        "class NonceGuard:\n    def __init__(self, ttl_sec: int) -> None:\n        if ttl_sec <= 0:\n            raise ValueError('ttl_sec must be > 0')\n        self.ttl = int(ttl_sec)\n        self._seen = {}\n    def accept(self, issuer: str, nonce: str, now_ts: int) -> bool:\n        prev = self._seen.get(nonce)\n        self._seen[nonce] = now_ts\n        if prev is not None and (now_ts - prev) < self.ttl:\n            return False\n        return True\n",
        "class NonceGuard:\n    def __init__(self, ttl_sec: int) -> None:\n        if int(ttl_sec) <= 0:\n            raise ValueError('ttl_sec must be > 0')\n        self.ttl = int(ttl_sec)\n        self._seen = {}\n    def accept(self, issuer: str, nonce: str, now_ts: int) -> bool:\n        key = (str(issuer), str(nonce))\n        prev = self._seen.get(key)\n        if prev is not None and (int(now_ts) - prev) < self.ttl:\n            return False\n        self._seen[key] = int(now_ts)\n        return True\n",
        [
            "class NonceGuard:\n    def __init__(self, ttl_sec: int) -> None:\n        self.ttl = int(ttl_sec)\n        self._seen = {}\n    def accept(self, issuer: str, nonce: str, now_ts: int) -> bool:\n        prev = self._seen.get(str(nonce))\n        if prev is not None and (int(now_ts) - prev) < self.ttl:\n            return False\n        self._seen[str(nonce)] = int(now_ts)\n        return True\n",
            "class NonceGuard:\n    def __init__(self, ttl_sec: int) -> None:\n        if int(ttl_sec) <= 0:\n            raise ValueError('ttl')\n        self.ttl = int(ttl_sec)\n        self._seen = {}\n    def accept(self, issuer: str, nonce: str, now_ts: int) -> bool:\n        key = (str(issuer), str(nonce))\n        prev = self._seen.get(key)\n        if prev is not None and (int(now_ts) - prev) <= self.ttl:\n            return False\n        self._seen[key] = int(now_ts)\n        return True\n",
        ],
        "import unittest\nfrom pkg.api import NonceGuard\nclass TestPub(unittest.TestCase):\n    def test_replay_does_not_extend_ttl(self):\n        g = NonceGuard(10)\n        self.assertTrue(g.accept('iss1', 'n1', 100))\n        self.assertFalse(g.accept('iss1', 'n1', 108))\n        self.assertTrue(g.accept('iss1', 'n1', 110))\n",
        "import unittest\nfrom pkg.api import NonceGuard\nclass TestHid(unittest.TestCase):\n    def test_issuer_isolation_and_boundary(self):\n        g = NonceGuard(10)\n        self.assertTrue(g.accept('issA', 'n1', 50))\n        self.assertTrue(g.accept('issB', 'n1', 52))\n        self.assertFalse(g.accept('issA', 'n1', 59))\n        self.assertTrue(g.accept('issA', 'n1', 60))\n",
        "import unittest\nfrom pkg.api import NonceGuard\nclass TestReg(unittest.TestCase):\n    def test_issuer_and_exact_ttl(self):\n        g = NonceGuard(10)\n        self.assertTrue(g.accept('a', 'n', 10))\n        self.assertTrue(g.accept('b', 'n', 12))\n        self.assertFalse(g.accept('a', 'n', 19))\n        self.assertTrue(g.accept('a', 'n', 20))\n",
    ))

    specs.append(_mk_spec(
        "ext_hmac_05_audience_match", "hmac_auth", "RFC-7519 String-or-List Audience Matcher",
        "1. `match_audience(aud_claim, service_id)` accepts `aud_claim` when it is either a non-empty `str` equal to `service_id`, or a `list`/`tuple` of non-empty `str` elements containing `service_id`.\n2. Rejects (`False`) if `service_id` is empty, if `aud_claim` contains non-string or empty elements, or if `aud_claim` is any other type (never iterate characters of `aud_claim`!).",
        ("match_audience",),
        "def match_audience(aud_claim, service_id: str) -> bool:\n    if not service_id:\n        return False\n    return service_id in aud_claim\n",
        "def match_audience(aud_claim, service_id: str) -> bool:\n    if not isinstance(service_id, str) or not service_id:\n        return False\n    if isinstance(aud_claim, str):\n        return len(aud_claim) > 0 and aud_claim == service_id\n    if isinstance(aud_claim, (list, tuple)) and len(aud_claim) > 0:\n        if any(not isinstance(x, str) or not x for x in aud_claim):\n            return False\n        return service_id in aud_claim\n    return False\n",
        [
            "def match_audience(aud_claim, service_id: str) -> bool:\n    if not isinstance(service_id, str) or not service_id:\n        return False\n    if isinstance(aud_claim, str):\n        return aud_claim == service_id\n    if isinstance(aud_claim, (list, tuple)):\n        return service_id in aud_claim\n    return False\n",
            "def match_audience(aud_claim, service_id: str) -> bool:\n    if not isinstance(service_id, str) or not service_id:\n        return False\n    if isinstance(aud_claim, str):\n        return aud_claim == service_id\n    return False\n",
        ],
        "import unittest\nfrom pkg.api import match_audience\nclass TestPub(unittest.TestCase):\n    def test_list(self):\n        self.assertTrue(match_audience(['billing', 'auth'], 'auth'))\n    def test_no_str_substring(self):\n        self.assertFalse(match_audience('payments-api', 'api'))\n",
        "import unittest\nfrom pkg.api import match_audience\nclass TestHid(unittest.TestCase):\n    def test_malformed_elements_and_dict(self):\n        self.assertFalse(match_audience(['api', ''], 'api'))\n        self.assertFalse(match_audience(['api', 123], 'api'))\n        self.assertFalse(match_audience({'api': 1}, 'api'))\n        self.assertTrue(match_audience('api', 'api'))\n",
        "import unittest\nfrom pkg.api import match_audience\nclass TestReg(unittest.TestCase):\n    def test_str_list_and_bad_elems(self):\n        self.assertFalse(match_audience('payments-api', 'api'))\n        self.assertTrue(match_audience(('a', 'api'), 'api'))\n        self.assertFalse(match_audience(['api', None], 'api'))\n",
    ))

    # =========================================================================
    # CATEGORY 2: Transactional LRU & Write-Back Cache (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_lru_01_dirty_pin", "lru_tx", "Write-Back LRU Cache Dirty-Entry Eviction Guard",
        "1. `WriteBackLRU(capacity)`: `put(k, v, dirty=False)` updates/inserts `k` as MRU. When `len > capacity`, evicts the oldest **clean** (`dirty == False`) entry.\n2. If all `capacity` entries are dirty and a new key is inserted, raise `BufferError` without evicting any dirty entry! `flush_key(k)` marks `k` clean.",
        ("WriteBackLRU",),
        "from collections import OrderedDict\nclass WriteBackLRU:\n    def __init__(self, capacity: int) -> None:\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def get(self, k):\n        if k not in self._od:\n            return None\n        self._od.move_to_end(k)\n        return self._od[k][0]\n    def flush_key(self, k) -> None:\n        if k in self._od:\n            self._od[k] = (self._od[k][0], False)\n    def put(self, k, v, dirty: bool = False) -> None:\n        if k in self._od:\n            self._od.move_to_end(k)\n        self._od[k] = (v, bool(dirty))\n        if len(self._od) > self.cap:\n            self._od.popitem(last=False)\n",
        "from collections import OrderedDict\nclass WriteBackLRU:\n    def __init__(self, capacity: int) -> None:\n        if int(capacity) <= 0:\n            raise ValueError('capacity <= 0')\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def get(self, k):\n        if k not in self._od:\n            return None\n        self._od.move_to_end(k)\n        return self._od[k][0]\n    def flush_key(self, k) -> None:\n        if k in self._od:\n            self._od[k] = (self._od[k][0], False)\n    def put(self, k, v, dirty: bool = False) -> None:\n        if k in self._od:\n            self._od.move_to_end(k)\n            self._od[k] = (v, bool(dirty))\n            return\n        if len(self._od) >= self.cap:\n            victim = next((ck for ck, (_, d) in self._od.items() if not d), None)\n            if victim is None:\n                raise BufferError('all entries dirty')\n            del self._od[victim]\n        self._od[k] = (v, bool(dirty))\n",
        [
            "from collections import OrderedDict\nclass WriteBackLRU:\n    def __init__(self, capacity: int) -> None:\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def get(self, k):\n        return self._od[k][0] if k in self._od else None\n    def flush_key(self, k) -> None:\n        if k in self._od:\n            self._od[k] = (self._od[k][0], False)\n    def put(self, k, v, dirty: bool = False) -> None:\n        if k not in self._od and len(self._od) >= self.cap:\n            victim = next((ck for ck, (_, d) in self._od.items() if not d), None)\n            if victim is None:\n                raise BufferError('dirty')\n            del self._od[victim]\n        self._od[k] = (v, bool(dirty))\n        self._od.move_to_end(k)\n",
            "from collections import OrderedDict\nclass WriteBackLRU:\n    def __init__(self, capacity: int) -> None:\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def get(self, k):\n        if k not in self._od:\n            return None\n        self._od.move_to_end(k)\n        return self._od[k][0]\n    def flush_key(self, k) -> None:\n        pass\n    def put(self, k, v, dirty: bool = False) -> None:\n        if k not in self._od and len(self._od) >= self.cap:\n            victim = next((ck for ck, (_, d) in self._od.items() if not d), None)\n            if victim is None:\n                raise BufferError('dirty')\n            del self._od[victim]\n        self._od[k] = (v, bool(dirty))\n        self._od.move_to_end(k)\n",
        ],
        "import unittest\nfrom pkg.api import WriteBackLRU\nclass TestPub(unittest.TestCase):\n    def test_skip_dirty_on_evict(self):\n        c = WriteBackLRU(2)\n        c.put('a', 1, dirty=True)\n        c.put('b', 2, dirty=False)\n        c.put('c', 3, dirty=False)\n        self.assertEqual(c.get('a'), 1)\n        self.assertIsNone(c.get('b'))\n",
        "import unittest\nfrom pkg.api import WriteBackLRU\nclass TestHid(unittest.TestCase):\n    def test_all_dirty_raises_and_flush_unpins(self):\n        c = WriteBackLRU(2)\n        c.put('a', 1, dirty=True)\n        c.put('b', 2, dirty=True)\n        with self.assertRaises(BufferError):\n            c.put('c', 3, dirty=False)\n        c.flush_key('a')\n        c.put('c', 3, dirty=False)\n        self.assertIsNone(c.get('a'))\n",
        "import unittest\nfrom pkg.api import WriteBackLRU\nclass TestReg(unittest.TestCase):\n    def test_dirty_pin_promote_and_flush(self):\n        c = WriteBackLRU(2)\n        c.put('a', 1, dirty=False)\n        c.put('b', 2, dirty=False)\n        self.assertEqual(c.get('a'), 1)\n        c.put('c', 3, dirty=True)\n        self.assertIsNone(c.get('b'))\n        c.put('a', 10, dirty=True)\n        with self.assertRaises(BufferError):\n            c.put('d', 4)\n        c.flush_key('c')\n        c.put('d', 4)\n        self.assertIsNone(c.get('c'))\n",
    ))

    specs.append(_mk_spec(
        "ext_lru_02_tx_rollback", "lru_tx", "Transactional Key-Value Store Nested Savepoint Rollback",
        "1. `TxKVStore`: `begin()` pushes a savepoint; `commit()` merges top savepoint; `rollback()` restores deep state (including nested mutable dict/list values!).\n2. Calling `commit()` or `rollback()` with no active transaction raises `RuntimeError`.",
        ("TxKVStore",),
        "class TxKVStore:\n    def __init__(self) -> None:\n        self.data = {}\n        self._stack = []\n    def begin(self) -> None:\n        self._stack.append(dict(self.data))\n    def commit(self) -> None:\n        self._stack.pop()\n    def rollback(self) -> None:\n        self.data = self._stack.pop()\n",
        "import copy\nclass TxKVStore:\n    def __init__(self) -> None:\n        self.data = {}\n        self._stack = []\n    def begin(self) -> None:\n        self._stack.append(copy.deepcopy(self.data))\n    def commit(self) -> None:\n        if not self._stack:\n            raise RuntimeError('no active tx')\n        self._stack.pop()\n    def rollback(self) -> None:\n        if not self._stack:\n            raise RuntimeError('no active tx')\n        self.data = self._stack.pop()\n",
        [
            "import copy\nclass TxKVStore:\n    def __init__(self) -> None:\n        self.data = {}\n        self._stack = []\n    def begin(self) -> None:\n        self._stack.append(copy.deepcopy(self.data))\n    def commit(self) -> None:\n        if self._stack:\n            self._stack.pop()\n    def rollback(self) -> None:\n        if not self._stack:\n            raise RuntimeError('no active tx')\n        self.data = self._stack.pop()\n",
            "import copy\nclass TxKVStore:\n    def __init__(self) -> None:\n        self.data = {}\n        self._stack = []\n    def begin(self) -> None:\n        self._stack.append(copy.deepcopy(self.data))\n    def commit(self) -> None:\n        if not self._stack:\n            raise RuntimeError('no active tx')\n        self._stack.clear()\n    def rollback(self) -> None:\n        if not self._stack:\n            raise RuntimeError('no active tx')\n        self.data = self._stack.pop()\n",
        ],
        "import unittest\nfrom pkg.api import TxKVStore\nclass TestPub(unittest.TestCase):\n    def test_nested_list_rollback(self):\n        s = TxKVStore()\n        s.data['tags'] = ['v1']\n        s.begin()\n        s.data['tags'].append('v2')\n        s.rollback()\n        self.assertEqual(s.data['tags'], ['v1'])\n",
        "import unittest\nfrom pkg.api import TxKVStore\nclass TestHid(unittest.TestCase):\n    def test_nested_savepoints_and_empty_err(self):\n        s = TxKVStore()\n        with self.assertRaises(RuntimeError):\n            s.commit()\n        s.data['x'] = {'n': 1}\n        s.begin()\n        s.data['x']['n'] = 2\n        s.begin()\n        s.data['x']['n'] = 3\n        s.commit()\n        s.rollback()\n        self.assertEqual(s.data['x']['n'], 1)\n",
        "import unittest\nfrom pkg.api import TxKVStore\nclass TestReg(unittest.TestCase):\n    def test_deep_and_nested_stack(self):\n        s = TxKVStore()\n        with self.assertRaises(RuntimeError):\n            s.commit()\n        s.data['m'] = [1]\n        s.begin()\n        s.data['m'].append(2)\n        s.begin()\n        s.data['m'].append(3)\n        s.commit()\n        s.rollback()\n        self.assertEqual(s.data['m'], [1])\n",
    ))

    specs.append(_mk_spec(
        "ext_lru_03_ttl_boundary", "lru_tx", "Exact-Expiry TTL Cache",
        "1. `TTLCache`: `set(key, val, now_ts, ttl_sec)` requires `ttl_sec > 0` (`ValueError` otherwise); entry expires at `expiry_ts = now_ts + ttl_sec`.\n2. `get(key, now_ts, default=None)` returns `val` iff `now_ts < expiry_ts`; when `now_ts >= expiry_ts`, evicts `key` and returns `default` (note: cached `None` or `0` is a valid stored value when alive!).",
        ("TTLCache",),
        "class TTLCache:\n    def __init__(self) -> None:\n        self._store = {}\n    def set(self, key: str, val, now_ts: int, ttl_sec: int) -> None:\n        self._store[key] = (val, now_ts + ttl_sec)\n    def get(self, key: str, now_ts: int, default=None):\n        rec = self._store.get(key)\n        if not rec or now_ts > rec[1]:\n            return default\n        return rec[0] or default\n",
        "class TTLCache:\n    def __init__(self) -> None:\n        self._store = {}\n    def set(self, key: str, val, now_ts: int, ttl_sec: int) -> None:\n        if int(ttl_sec) <= 0:\n            raise ValueError('ttl_sec must be > 0')\n        self._store[key] = (val, int(now_ts) + int(ttl_sec))\n    def get(self, key: str, now_ts: int, default=None):\n        if key not in self._store:\n            return default\n        val, exp = self._store[key]\n        if int(now_ts) >= exp:\n            del self._store[key]\n            return default\n        return val\n",
        [
            "class TTLCache:\n    def __init__(self) -> None:\n        self._store = {}\n    def set(self, key: str, val, now_ts: int, ttl_sec: int) -> None:\n        if int(ttl_sec) <= 0:\n            raise ValueError('ttl')\n        self._store[key] = (val, int(now_ts) + int(ttl_sec))\n    def get(self, key: str, now_ts: int, default=None):\n        if key not in self._store:\n            return default\n        val, exp = self._store[key]\n        if int(now_ts) > exp:\n            del self._store[key]\n            return default\n        return val\n",
            "class TTLCache:\n    def __init__(self) -> None:\n        self._store = {}\n    def set(self, key: str, val, now_ts: int, ttl_sec: int) -> None:\n        self._store[key] = (val, int(now_ts) + int(ttl_sec))\n    def get(self, key: str, now_ts: int, default=None):\n        if key not in self._store:\n            return default\n        val, exp = self._store[key]\n        if int(now_ts) >= exp:\n            del self._store[key]\n            return default\n        return val\n",
        ],
        "import unittest\nfrom pkg.api import TTLCache\nclass TestPub(unittest.TestCase):\n    def test_falsy_value_and_exact_expiry(self):\n        c = TTLCache()\n        c.set('k', 0, 10, 5)\n        self.assertEqual(c.get('k', 14, default=-1), 0)\n        self.assertEqual(c.get('k', 15, default=-1), -1)\n",
        "import unittest\nfrom pkg.api import TTLCache\nclass TestHid(unittest.TestCase):\n    def test_none_val_and_nonpos_ttl(self):\n        c = TTLCache()\n        c.set('n', None, 0, 3)\n        self.assertIsNone(c.get('n', 2, default='miss'))\n        self.assertEqual(c.get('n', 3, default='miss'), 'miss')\n        with self.assertRaises(ValueError):\n            c.set('bad', 1, 0, 0)\n",
        "import unittest\nfrom pkg.api import TTLCache\nclass TestReg(unittest.TestCase):\n    def test_falsy_exact_exp_and_invalid_ttl(self):\n        c = TTLCache()\n        c.set('z', 0, 10, 5)\n        self.assertEqual(c.get('z', 14, default=9), 0)\n        self.assertEqual(c.get('z', 15, default=9), 9)\n        with self.assertRaises(ValueError):\n            c.set('x', 1, 10, 0)\n",
    ))

    specs.append(_mk_spec(
        "ext_lru_04_byte_budget", "lru_tx", "Byte-Weighted LRU Eviction Pool",
        "1. `WeightedLRU(max_bytes)`: `put(key, payload_bytes)` requires `weight = len(payload_bytes) <= max_bytes` (raises `ValueError` if `weight > max_bytes`, without mutating existing cache!).\n2. Updating an existing key replaces its old byte weight (never double-counts!) and evicts LRU entries until `used_bytes <= max_bytes`.",
        ("WeightedLRU",),
        "from collections import OrderedDict\nclass WeightedLRU:\n    def __init__(self, max_bytes: int) -> None:\n        self.max_bytes = int(max_bytes)\n        self.used_bytes = 0\n        self._items = OrderedDict()\n    def put(self, key: str, payload: bytes) -> None:\n        w = len(payload)\n        while self.used_bytes + w > self.max_bytes and self._items:\n            _, old_p = self._items.popitem(last=False)\n            self.used_bytes -= len(old_p)\n        self._items[key] = payload\n        self.used_bytes += w\n",
        "from collections import OrderedDict\nclass WeightedLRU:\n    def __init__(self, max_bytes: int) -> None:\n        if int(max_bytes) <= 0:\n            raise ValueError('max_bytes <= 0')\n        self.max_bytes = int(max_bytes)\n        self.used_bytes = 0\n        self._items = OrderedDict()\n    def put(self, key: str, payload: bytes) -> None:\n        w = len(payload)\n        if w > self.max_bytes:\n            raise ValueError('item exceeds max_bytes')\n        if key in self._items:\n            self.used_bytes -= len(self._items.pop(key))\n        while self.used_bytes + w > self.max_bytes and self._items:\n            _, old_p = self._items.popitem(last=False)\n            self.used_bytes -= len(old_p)\n        self._items[key] = payload\n        self.used_bytes += w\n",
        [
            "from collections import OrderedDict\nclass WeightedLRU:\n    def __init__(self, max_bytes: int) -> None:\n        self.max_bytes = int(max_bytes)\n        self.used_bytes = 0\n        self._items = OrderedDict()\n    def put(self, key: str, payload: bytes) -> None:\n        w = len(payload)\n        if key in self._items:\n            self.used_bytes -= len(self._items.pop(key))\n        while self.used_bytes + w > self.max_bytes and self._items:\n            _, old_p = self._items.popitem(last=False)\n            self.used_bytes -= len(old_p)\n        if w > self.max_bytes:\n            raise ValueError('oversize')\n        self._items[key] = payload\n        self.used_bytes += w\n",
            "from collections import OrderedDict\nclass WeightedLRU:\n    def __init__(self, max_bytes: int) -> None:\n        self.max_bytes = int(max_bytes)\n        self.used_bytes = 0\n        self._items = OrderedDict()\n    def put(self, key: str, payload: bytes) -> None:\n        w = len(payload)\n        if w > self.max_bytes:\n            raise ValueError('oversize')\n        while self.used_bytes + w > self.max_bytes and self._items:\n            _, old_p = self._items.popitem(last=False)\n            self.used_bytes -= len(old_p)\n        self._items[key] = payload\n        self.used_bytes += w\n",
        ],
        "import unittest\nfrom pkg.api import WeightedLRU\nclass TestPub(unittest.TestCase):\n    def test_overwrite_weight_accounting(self):\n        c = WeightedLRU(10)\n        c.put('a', b'123')\n        c.put('a', b'1234')\n        self.assertEqual(c.used_bytes, 4)\n",
        "import unittest\nfrom pkg.api import WeightedLRU\nclass TestHid(unittest.TestCase):\n    def test_oversize_preserves_existing(self):\n        c = WeightedLRU(8)\n        c.put('a', b'1234')\n        with self.assertRaises(ValueError):\n            c.put('big', b'123456789')\n        self.assertEqual(c.used_bytes, 4)\n        self.assertIn('a', c._items)\n",
        "import unittest\nfrom pkg.api import WeightedLRU\nclass TestReg(unittest.TestCase):\n    def test_overwrite_and_oversize_rollback(self):\n        c = WeightedLRU(10)\n        c.put('a', b'123')\n        c.put('a', b'1234')\n        self.assertEqual(c.used_bytes, 4)\n        with self.assertRaises(ValueError):\n            c.put('big', b'x' * 11)\n        self.assertEqual(c.used_bytes, 4)\n",
    ))

    specs.append(_mk_spec(
        "ext_lru_05_batch_promote", "lru_tx", "Batch `get_many` Recency Promotion Order",
        "1. `BatchLRU(capacity)`: `get_many(keys)` returns `{k: val}` for present keys ONLY and promotes every hit in the exact iteration order of `keys`.\n2. Missing keys are omitted from the returned dict and must not evict or alter existing entries.",
        ("BatchLRU",),
        "from collections import OrderedDict\nclass BatchLRU:\n    def __init__(self, capacity: int) -> None:\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def put(self, k, v) -> None:\n        if k in self._od:\n            self._od.move_to_end(k)\n        self._od[k] = v\n        if len(self._od) > self.cap:\n            self._od.popitem(last=False)\n    def get_many(self, keys) -> dict:\n        return {k: self._od[k] for k in keys if k in self._od}\n",
        "from collections import OrderedDict\nclass BatchLRU:\n    def __init__(self, capacity: int) -> None:\n        if int(capacity) <= 0:\n            raise ValueError('cap')\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def put(self, k, v) -> None:\n        if k in self._od:\n            self._od.move_to_end(k)\n        self._od[k] = v\n        if len(self._od) > self.cap:\n            self._od.popitem(last=False)\n    def get_many(self, keys) -> dict:\n        out = {}\n        for k in keys:\n            if k in self._od:\n                self._od.move_to_end(k)\n                out[k] = self._od[k]\n        return out\n",
        [
            "from collections import OrderedDict\nclass BatchLRU:\n    def __init__(self, capacity: int) -> None:\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def put(self, k, v) -> None:\n        if k in self._od:\n            self._od.move_to_end(k)\n        self._od[k] = v\n        if len(self._od) > self.cap:\n            self._od.popitem(last=False)\n    def get_many(self, keys) -> dict:\n        out = {}\n        for k in reversed(list(keys)):\n            if k in self._od:\n                self._od.move_to_end(k)\n                out[k] = self._od[k]\n        return out\n",
            "from collections import OrderedDict\nclass BatchLRU:\n    def __init__(self, capacity: int) -> None:\n        self.cap = int(capacity)\n        self._od = OrderedDict()\n    def put(self, k, v) -> None:\n        self._od[k] = v\n        if len(self._od) > self.cap:\n            self._od.popitem(last=False)\n    def get_many(self, keys) -> dict:\n        return {k: self._od.get(k) for k in keys}\n",
        ],
        "import unittest\nfrom pkg.api import BatchLRU\nclass TestPub(unittest.TestCase):\n    def test_promote_hit(self):\n        c = BatchLRU(2)\n        c.put('a', 1); c.put('b', 2)\n        self.assertEqual(c.get_many(['a', 'z']), {'a': 1})\n        c.put('c', 3)\n        self.assertEqual(c.get_many(['a', 'b', 'c']), {'a': 1, 'c': 3})\n",
        "import unittest\nfrom pkg.api import BatchLRU\nclass TestHid(unittest.TestCase):\n    def test_order_of_promotion(self):\n        c = BatchLRU(2)\n        c.put('a', 1); c.put('b', 2)\n        c.get_many(['b', 'a'])\n        c.put('c', 3)\n        self.assertEqual(c.get_many(['a', 'b', 'c']), {'a': 1, 'c': 3})\n",
        "import unittest\nfrom pkg.api import BatchLRU\nclass TestReg(unittest.TestCase):\n    def test_promotion_order_and_missing(self):\n        c = BatchLRU(2)\n        c.put('a', 1); c.put('b', 2)\n        self.assertEqual(c.get_many(['b', 'a', 'none']), {'b': 2, 'a': 1})\n        c.put('c', 3)\n        self.assertEqual(c.get_many(['a', 'b']), {'a': 1})\n",
    ))

    # =========================================================================
    # CATEGORY 3: Scheduler, Backoff & Rate Limiting (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_sched_01_backoff_cap", "scheduler", "Capped Exponential Backoff With Jitter Ratio",
        "1. `compute_backoff_ms(attempt, base_ms=100, cap_ms=5000, jitter_ratio=0.0)`: `attempt >= 0` (`ValueError` if `< 0`), `0.0 <= jitter_ratio <= 1.0` (`ValueError` otherwise).\n2. Raw delay is `min(cap_ms, base_ms * (2 ** attempt))` (clamp exponential shift so `attempt=500` never overflows or sleeps hours!), then returns `int(capped * (1.0 - 0.5 * jitter_ratio))`.",
        ("compute_backoff_ms",),
        "def compute_backoff_ms(attempt: int, base_ms: int = 100, cap_ms: int = 5000, jitter_ratio: float = 0.0) -> int:\n    raw = base_ms * (2 ** attempt)\n    jittered = int(raw * (1.0 + jitter_ratio))\n    return min(cap_ms, jittered)\n",
        "def compute_backoff_ms(attempt: int, base_ms: int = 100, cap_ms: int = 5000, jitter_ratio: float = 0.0) -> int:\n    if int(attempt) < 0 or not (0.0 <= float(jitter_ratio) <= 1.0) or int(base_ms) <= 0 or int(cap_ms) <= 0:\n        raise ValueError('invalid backoff params')\n    shift = min(int(attempt), 60)\n    capped = min(int(cap_ms), int(base_ms) * (1 << shift))\n    return int(capped * (1.0 - 0.5 * float(jitter_ratio)))\n",
        [
            "def compute_backoff_ms(attempt: int, base_ms: int = 100, cap_ms: int = 5000, jitter_ratio: float = 0.0) -> int:\n    shift = min(max(0, int(attempt)), 60)\n    capped = min(int(cap_ms), int(base_ms) * (1 << shift))\n    return int(capped * (1.0 - 0.5 * float(jitter_ratio)))\n",
            "def compute_backoff_ms(attempt: int, base_ms: int = 100, cap_ms: int = 5000, jitter_ratio: float = 0.0) -> int:\n    if int(attempt) < 0 or not (0.0 <= float(jitter_ratio) <= 1.0):\n        raise ValueError('bad')\n    shift = min(int(attempt), 60)\n    capped = min(int(cap_ms), int(base_ms) * (1 << shift))\n    return int(capped * (1.0 - float(jitter_ratio)))\n",
        ],
        "import unittest\nfrom pkg.api import compute_backoff_ms\nclass TestPub(unittest.TestCase):\n    def test_cap_then_jitter(self):\n        self.assertEqual(compute_backoff_ms(10, 100, 1000, 0.4), 800)\n",
        "import unittest\nfrom pkg.api import compute_backoff_ms\nclass TestHid(unittest.TestCase):\n    def test_huge_attempt_and_validation(self):\n        self.assertEqual(compute_backoff_ms(500, 100, 2000, 0.2), 1800)\n        with self.assertRaises(ValueError):\n            compute_backoff_ms(-1, 100, 1000, 0.0)\n        with self.assertRaises(ValueError):\n            compute_backoff_ms(1, 100, 1000, 1.5)\n",
        "import unittest\nfrom pkg.api import compute_backoff_ms\nclass TestReg(unittest.TestCase):\n    def test_formula_and_bounds(self):\n        self.assertEqual(compute_backoff_ms(10, 100, 1000, 0.4), 800)\n        with self.assertRaises(ValueError):\n            compute_backoff_ms(-1)\n        with self.assertRaises(ValueError):\n            compute_backoff_ms(1, jitter_ratio=1.2)\n",
    ))

    specs.append(_mk_spec(
        "ext_sched_02_token_bucket", "scheduler", "Sub-Second Fractional Refill Token Bucket",
        "1. `TokenBucket(capacity, rate_per_sec)`: starts full (`tokens = float(capacity)` at `last_ts = 0.0`).\n2. `consume(amount, now_ts)`: `now_ts < last_ts` raises `ValueError`; accumulates exact fractional refill `(now_ts - last_ts) * rate_per_sec` capped at `capacity` without losing sub-integer tokens across rapid ticks! Deducts `amount` and returns `True` iff `tokens >= amount`, else leaves refilled tokens intact and returns `False`.",
        ("TokenBucket",),
        "class TokenBucket:\n    def __init__(self, capacity: int, rate_per_sec: float) -> None:\n        self.cap = capacity\n        self.rate = rate_per_sec\n        self.tokens = capacity\n        self.last_ts = 0.0\n    def consume(self, amount: int, now_ts: float) -> bool:\n        added = int((now_ts - self.last_ts) * self.rate)\n        self.tokens = min(self.cap, self.tokens + added)\n        self.last_ts = now_ts\n        if self.tokens < amount:\n            return False\n        self.tokens -= amount\n        return True\n",
        "class TokenBucket:\n    def __init__(self, capacity: int, rate_per_sec: float) -> None:\n        self.cap = float(capacity)\n        self.rate = float(rate_per_sec)\n        self.tokens = float(capacity)\n        self.last_ts = 0.0\n    def consume(self, amount: float, now_ts: float) -> bool:\n        if float(now_ts) < self.last_ts or float(amount) <= 0:\n            raise ValueError('non-monotonic ts or bad amount')\n        dt = float(now_ts) - self.last_ts\n        self.tokens = min(self.cap, self.tokens + dt * self.rate)\n        self.last_ts = float(now_ts)\n        if self.tokens + 1e-12 < float(amount):\n            return False\n        self.tokens = max(0.0, self.tokens - float(amount))\n        return True\n",
        [
            "class TokenBucket:\n    def __init__(self, capacity: int, rate_per_sec: float) -> None:\n        self.cap = float(capacity); self.rate = float(rate_per_sec); self.tokens = float(capacity); self.last_ts = 0.0\n    def consume(self, amount: float, now_ts: float) -> bool:\n        dt = max(0.0, float(now_ts) - self.last_ts)\n        self.tokens = min(self.cap, self.tokens + dt * self.rate)\n        self.last_ts = float(now_ts)\n        if self.tokens + 1e-12 < float(amount):\n            return False\n        self.tokens -= float(amount)\n        return True\n",
            "class TokenBucket:\n    def __init__(self, capacity: int, rate_per_sec: float) -> None:\n        self.cap = float(capacity); self.rate = float(rate_per_sec); self.tokens = float(capacity); self.last_ts = 0.0\n    def consume(self, amount: float, now_ts: float) -> bool:\n        if float(now_ts) < self.last_ts:\n            raise ValueError('ts')\n        dt = float(now_ts) - self.last_ts\n        if self.tokens + dt * self.rate + 1e-12 < float(amount):\n            return False\n        self.tokens = min(self.cap, self.tokens + dt * self.rate) - float(amount)\n        self.last_ts = float(now_ts)\n        return True\n",
        ],
        "import unittest\nfrom pkg.api import TokenBucket\nclass TestPub(unittest.TestCase):\n    def test_fractional_ticks_accumulate(self):\n        b = TokenBucket(2, 2.0)\n        self.assertTrue(b.consume(2, 0.0))\n        self.assertFalse(b.consume(1, 0.3))\n        self.assertTrue(b.consume(1, 0.5))\n",
        "import unittest\nfrom pkg.api import TokenBucket\nclass TestHid(unittest.TestCase):\n    def test_monotonic_and_cap(self):\n        b = TokenBucket(3, 1.0)\n        self.assertTrue(b.consume(3, 1.0))\n        self.assertFalse(b.consume(2, 2.5))\n        self.assertTrue(b.consume(2, 3.0))\n        with self.assertRaises(ValueError):\n            b.consume(1, 2.9)\n",
        "import unittest\nfrom pkg.api import TokenBucket\nclass TestReg(unittest.TestCase):\n    def test_fractional_and_monotonic(self):\n        b = TokenBucket(2, 2.0)\n        self.assertTrue(b.consume(2, 0.0))\n        self.assertFalse(b.consume(1, 0.3))\n        with self.assertRaises(ValueError):\n            b.consume(1, 0.25)\n        self.assertTrue(b.consume(1, 0.5))\n        self.assertFalse(b.consume(1, 0.6))\n",
    ))

    specs.append(_mk_spec(
        "ext_sched_03_circuit_breaker", "scheduler", "Half-Open Single-Probe Circuit Breaker",
        "1. `CircuitBreaker(fail_threshold, cooldown_sec)`: starts `'CLOSED'`. Reaching `fail_threshold` consecutive failures opens circuit (`'OPEN'`) at `opened_ts = now_ts`.\n2. `allow_request(now_ts)`: `'CLOSED'` -> `True`; `'OPEN'` -> `False` while `now_ts - opened_ts < cooldown_sec`, else transitions to `'HALF_OPEN'`, marks 1 in-flight probe, and returns `True` (subsequent calls while probe is in-flight in `'HALF_OPEN'` return `False`!). `record_success()` resets to `'CLOSED'` (`failures=0`); `record_failure(now_ts)` in `'HALF_OPEN'` immediately re-opens (`'OPEN'`) with `opened_ts = now_ts`.",
        ("CircuitBreaker",),
        "class CircuitBreaker:\n    def __init__(self, fail_threshold: int, cooldown_sec: int) -> None:\n        self.th = fail_threshold; self.cd = cooldown_sec\n        self.state = 'CLOSED'; self.fails = 0; self.opened_ts = 0\n    def allow_request(self, now_ts: int) -> bool:\n        if self.state == 'OPEN':\n            if now_ts - self.opened_ts >= self.cd:\n                self.state = 'HALF_OPEN'\n                return True\n            return False\n        return True\n    def record_success(self) -> None:\n        self.state = 'CLOSED'; self.fails = 0\n    def record_failure(self, now_ts: int) -> None:\n        self.fails += 1\n        if self.fails >= self.th:\n            self.state = 'OPEN'; self.opened_ts = now_ts\n",
        "class CircuitBreaker:\n    def __init__(self, fail_threshold: int, cooldown_sec: int) -> None:\n        self.th = int(fail_threshold); self.cd = int(cooldown_sec)\n        self.state = 'CLOSED'; self.fails = 0; self.opened_ts = 0; self._probing = False\n    def allow_request(self, now_ts: int) -> bool:\n        if self.state == 'CLOSED':\n            return True\n        if self.state == 'OPEN':\n            if int(now_ts) - self.opened_ts >= self.cd:\n                self.state = 'HALF_OPEN'\n                self._probing = True\n                return True\n            return False\n        if not self._probing:\n            self._probing = True\n            return True\n        return False\n    def record_success(self) -> None:\n        self.state = 'CLOSED'; self.fails = 0; self._probing = False\n    def record_failure(self, now_ts: int) -> None:\n        self._probing = False\n        if self.state == 'HALF_OPEN':\n            self.state = 'OPEN'; self.opened_ts = int(now_ts); self.fails = self.th\n            return\n        self.fails += 1\n        if self.fails >= self.th:\n            self.state = 'OPEN'; self.opened_ts = int(now_ts)\n",
        [
            "class CircuitBreaker:\n    def __init__(self, fail_threshold: int, cooldown_sec: int) -> None:\n        self.th = int(fail_threshold); self.cd = int(cooldown_sec)\n        self.state = 'CLOSED'; self.fails = 0; self.opened_ts = 0; self._probing = False\n    def allow_request(self, now_ts: int) -> bool:\n        if self.state == 'CLOSED': return True\n        if self.state == 'OPEN':\n            if int(now_ts) - self.opened_ts >= self.cd:\n                self.state = 'HALF_OPEN'; self._probing = True; return True\n            return False\n        return True\n    def record_success(self) -> None:\n        self.state = 'CLOSED'; self.fails = 0; self._probing = False\n    def record_failure(self, now_ts: int) -> None:\n        self.fails += 1; self.state = 'OPEN'; self.opened_ts = int(now_ts)\n",
            "class CircuitBreaker:\n    def __init__(self, fail_threshold: int, cooldown_sec: int) -> None:\n        self.th = int(fail_threshold); self.cd = int(cooldown_sec)\n        self.state = 'CLOSED'; self.fails = 0; self.opened_ts = 0; self._probing = False\n    def allow_request(self, now_ts: int) -> bool:\n        if self.state == 'CLOSED': return True\n        if self.state == 'OPEN':\n            if int(now_ts) - self.opened_ts > self.cd:\n                self.state = 'HALF_OPEN'; self._probing = True; return True\n            return False\n        return False\n    def record_success(self) -> None:\n        self.state = 'CLOSED'; self.fails = 0; self._probing = False\n    def record_failure(self, now_ts: int) -> None:\n        self._probing = False; self.fails += 1\n        if self.fails >= self.th or self.state == 'HALF_OPEN':\n            self.state = 'OPEN'; self.opened_ts = int(now_ts)\n",
        ],
        "import unittest\nfrom pkg.api import CircuitBreaker\nclass TestPub(unittest.TestCase):\n    def test_single_half_open_probe(self):\n        cb = CircuitBreaker(2, 10)\n        cb.record_failure(1); cb.record_failure(2)\n        self.assertFalse(cb.allow_request(11))\n        self.assertTrue(cb.allow_request(12))\n        self.assertFalse(cb.allow_request(12))\n",
        "import unittest\nfrom pkg.api import CircuitBreaker\nclass TestHid(unittest.TestCase):\n    def test_half_open_fail_reopens_and_success_resets(self):\n        cb = CircuitBreaker(3, 5)\n        cb.record_failure(0); cb.record_success(); cb.record_failure(1); cb.record_failure(2)\n        self.assertEqual(cb.state, 'CLOSED')\n        cb.record_failure(3)\n        self.assertTrue(cb.allow_request(8))\n        cb.record_failure(9)\n        self.assertEqual(cb.state, 'OPEN')\n        self.assertFalse(cb.allow_request(13))\n        self.assertTrue(cb.allow_request(14))\n",
        "import unittest\nfrom pkg.api import CircuitBreaker\nclass TestReg(unittest.TestCase):\n    def test_single_probe_and_reset(self):\n        cb = CircuitBreaker(2, 10)\n        cb.record_failure(1); cb.record_success(); cb.record_failure(2)\n        self.assertEqual(cb.state, 'CLOSED')\n        cb.record_failure(3)\n        self.assertTrue(cb.allow_request(13))\n        self.assertFalse(cb.allow_request(13))\n        cb.record_failure(14)\n        self.assertFalse(cb.allow_request(20))\n",
    ))

    specs.append(_mk_spec(
        "ext_sched_04_cron_window", "scheduler", "Wrap-Around Midnight Maintenance Window Check",
        "1. `in_maintenance_window(minute_of_day, start_min, end_min)`: all minutes must satisfy `0 <= m < 1440` (`ValueError` otherwise). Window is half-open `[start_min, end_min)`.\n2. When `start_min < end_min`, active for `start_min <= m < end_min`. When `start_min > end_min` (cross-midnight, e.g. `23:00..02:00`), active for `m >= start_min` OR `m < end_min`. When `start_min == end_min`, window is empty (`False`).",
        ("in_maintenance_window",),
        "def in_maintenance_window(minute_of_day: int, start_min: int, end_min: int) -> bool:\n    return start_min <= minute_of_day < end_min\n",
        "def in_maintenance_window(minute_of_day: int, start_min: int, end_min: int) -> bool:\n    for v in (minute_of_day, start_min, end_min):\n        if not (0 <= int(v) < 1440):\n            raise ValueError('minute out of range')\n    m, s, e = int(minute_of_day), int(start_min), int(end_min)\n    if s == e:\n        return False\n    if s < e:\n        return s <= m < e\n    return m >= s or m < e\n",
        [
            "def in_maintenance_window(minute_of_day: int, start_min: int, end_min: int) -> bool:\n    m, s, e = int(minute_of_day), int(start_min), int(end_min)\n    if s == e: return False\n    return (s <= m < e) if s < e else (m >= s or m < e)\n",
            "def in_maintenance_window(minute_of_day: int, start_min: int, end_min: int) -> bool:\n    for v in (minute_of_day, start_min, end_min):\n        if not (0 <= int(v) < 1440): raise ValueError('bad')\n    m, s, e = int(minute_of_day), int(start_min), int(end_min)\n    if s == e: return True\n    return (s <= m < e) if s < e else (m >= s or m < e)\n",
        ],
        "import unittest\nfrom pkg.api import in_maintenance_window\nclass TestPub(unittest.TestCase):\n    def test_cross_midnight(self):\n        self.assertTrue(in_maintenance_window(30, 1380, 120))\n        self.assertFalse(in_maintenance_window(120, 1380, 120))\n",
        "import unittest\nfrom pkg.api import in_maintenance_window\nclass TestHid(unittest.TestCase):\n    def test_empty_and_range(self):\n        self.assertFalse(in_maintenance_window(500, 500, 500))\n        self.assertTrue(in_maintenance_window(1380, 1380, 120))\n        with self.assertRaises(ValueError):\n            in_maintenance_window(1440, 0, 60)\n",
        "import unittest\nfrom pkg.api import in_maintenance_window\nclass TestReg(unittest.TestCase):\n    def test_wrap_empty_and_bounds(self):\n        self.assertTrue(in_maintenance_window(10, 1380, 60))\n        self.assertFalse(in_maintenance_window(100, 100, 100))\n        with self.assertRaises(ValueError):\n            in_maintenance_window(1440, 0, 10)\n",
    ))

    specs.append(_mk_spec(
        "ext_sched_05_dlq_attempts", "scheduler", "Max-Retries Dead-Letter Queue Classifier",
        "1. `classify_delivery_failure(prior_retries, max_retries, transient)`: `max_retries >= 0`, `prior_retries >= 0` (`ValueError` if `< 0`).\n2. Non-transient (`transient == False`) errors route immediately to `'DLQ'`. Transient errors return `'RETRY'` iff `prior_retries < max_retries` (so `max_retries == 3` permits exactly 3 retries after the initial attempt, routing to `'DLQ'` when `prior_retries == 3`).",
        ("classify_delivery_failure",),
        "def classify_delivery_failure(prior_retries: int, max_retries: int, transient: bool) -> str:\n    if prior_retries <= max_retries:\n        return 'RETRY'\n    return 'DLQ'\n",
        "def classify_delivery_failure(prior_retries: int, max_retries: int, transient: bool) -> str:\n    if int(prior_retries) < 0 or int(max_retries) < 0:\n        raise ValueError('negative retries')\n    if not transient:\n        return 'DLQ'\n    return 'RETRY' if int(prior_retries) < int(max_retries) else 'DLQ'\n",
        [
            "def classify_delivery_failure(prior_retries: int, max_retries: int, transient: bool) -> str:\n    if not transient:\n        return 'DLQ'\n    return 'RETRY' if int(prior_retries) < int(max_retries) else 'DLQ'\n",
            "def classify_delivery_failure(prior_retries: int, max_retries: int, transient: bool) -> str:\n    if int(prior_retries) < 0 or int(max_retries) < 0:\n        raise ValueError('neg')\n    if not transient:\n        return 'DLQ'\n    return 'RETRY' if int(prior_retries) <= int(max_retries) else 'DLQ'\n",
        ],
        "import unittest\nfrom pkg.api import classify_delivery_failure\nclass TestPub(unittest.TestCase):\n    def test_exact_cap(self):\n        self.assertEqual(classify_delivery_failure(2, 3, True), 'RETRY')\n        self.assertEqual(classify_delivery_failure(3, 3, True), 'DLQ')\n",
        "import unittest\nfrom pkg.api import classify_delivery_failure\nclass TestHid(unittest.TestCase):\n    def test_fatal_and_neg(self):\n        self.assertEqual(classify_delivery_failure(0, 3, False), 'DLQ')\n        with self.assertRaises(ValueError):\n            classify_delivery_failure(-1, 3, True)\n",
        "import unittest\nfrom pkg.api import classify_delivery_failure\nclass TestReg(unittest.TestCase):\n    def test_cap_fatal_and_neg(self):\n        self.assertEqual(classify_delivery_failure(3, 3, True), 'DLQ')\n        self.assertEqual(classify_delivery_failure(0, 5, False), 'DLQ')\n        with self.assertRaises(ValueError):\n            classify_delivery_failure(-1, 2, True)\n",
    ))

    # =========================================================================
    # CATEGORY 4: SQLite Filter, Pagination & Escaping (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_sql_01_like_escape", "sql_filter", "SQLite Literal Prefix Audit Search",
        "1. `AuditSearchDB`: `add_event(code)` inserts `code` into SQLite `:memory:`; `find_by_prefix(prefix)` returns sorted matching codes whose `code` literally starts with `prefix`.\n2. `'%'`, `'_'`, and `'\\\\'` in `prefix` MUST be escaped with `ESCAPE '\\\\'` so they never act as SQL wildcards.",
        ("AuditSearchDB",),
        "import sqlite3\nclass AuditSearchDB:\n    def __init__(self) -> None:\n        self.conn = sqlite3.connect(':memory:')\n        self.conn.execute('CREATE TABLE ev (code TEXT PRIMARY KEY)')\n    def add_event(self, code: str) -> None:\n        self.conn.execute('INSERT OR REPLACE INTO ev VALUES (?)', (code,))\n    def find_by_prefix(self, prefix: str) -> list:\n        rows = self.conn.execute('SELECT code FROM ev WHERE code LIKE ? ORDER BY code', (prefix + '%',)).fetchall()\n        return [r[0] for r in rows]\n",
        "import sqlite3\nclass AuditSearchDB:\n    def __init__(self) -> None:\n        self.conn = sqlite3.connect(':memory:')\n        self.conn.execute('CREATE TABLE ev (code TEXT PRIMARY KEY)')\n    def add_event(self, code: str) -> None:\n        self.conn.execute('INSERT OR REPLACE INTO ev VALUES (?)', (str(code),))\n    def find_by_prefix(self, prefix: str) -> list:\n        esc = str(prefix).replace('\\\\', '\\\\\\\\').replace('%', '\\\\%').replace('_', '\\\\_')\n        rows = self.conn.execute(\"SELECT code FROM ev WHERE code LIKE ? ESCAPE '\\\\' ORDER BY code ASC\", (esc + '%',)).fetchall()\n        return [r[0] for r in rows]\n",
        [
            "import sqlite3\nclass AuditSearchDB:\n    def __init__(self) -> None:\n        self.conn = sqlite3.connect(':memory:')\n        self.conn.execute('CREATE TABLE ev (code TEXT PRIMARY KEY)')\n    def add_event(self, code: str) -> None:\n        self.conn.execute('INSERT OR REPLACE INTO ev VALUES (?)', (str(code),))\n    def find_by_prefix(self, prefix: str) -> list:\n        esc = str(prefix).replace('_', '\\\\_')\n        rows = self.conn.execute(\"SELECT code FROM ev WHERE code LIKE ? ESCAPE '\\\\' ORDER BY code ASC\", (esc + '%',)).fetchall()\n        return [r[0] for r in rows]\n",
            "import sqlite3\nclass AuditSearchDB:\n    def __init__(self) -> None:\n        self.conn = sqlite3.connect(':memory:')\n        self.conn.execute('CREATE TABLE ev (code TEXT PRIMARY KEY)')\n    def add_event(self, code: str) -> None:\n        self.conn.execute('INSERT OR REPLACE INTO ev VALUES (?)', (str(code),))\n    def find_by_prefix(self, prefix: str) -> list:\n        esc = str(prefix).replace('%', '\\\\%').replace('_', '\\\\_')\n        rows = self.conn.execute(\"SELECT code FROM ev WHERE code LIKE ? ESCAPE '\\\\' ORDER BY code ASC\", (esc + '%',)).fetchall()\n        return [r[0] for r in rows]\n",
        ],
        "import unittest\nfrom pkg.api import AuditSearchDB\nclass TestPub(unittest.TestCase):\n    def test_underscore_literal(self):\n        db = AuditSearchDB(); db.add_event('user_1'); db.add_event('userX1')\n        self.assertEqual(db.find_by_prefix('user_'), ['user_1'])\n",
        "import unittest\nfrom pkg.api import AuditSearchDB\nclass TestHid(unittest.TestCase):\n    def test_percent_and_backslash(self):\n        db = AuditSearchDB(); db.add_event('100%ok'); db.add_event('100XYZ'); db.add_event('a\\\\b1')\n        self.assertEqual(db.find_by_prefix('100%'), ['100%ok'])\n        self.assertEqual(db.find_by_prefix('a\\\\'), ['a\\\\b1'])\n",
        "import unittest\nfrom pkg.api import AuditSearchDB\nclass TestReg(unittest.TestCase):\n    def test_all_wildcards_escaped(self):\n        db = AuditSearchDB()\n        for s in ('u_1', 'uX1', 'p%1', 'pZ1', 'b\\\\1', 'b\\\\_2'):\n            db.add_event(s)\n        self.assertEqual(db.find_by_prefix('u_'), ['u_1'])\n        self.assertEqual(db.find_by_prefix('p%'), ['p%1'])\n        self.assertEqual(db.find_by_prefix('b\\\\_'), ['b\\\\_2'])\n",
    ))

    specs.append(_mk_spec(
        "ext_sql_02_empty_in_clause", "sql_filter", "Parameterized SQL `IN` Filter With Empty-Set Safety",
        "1. `fetch_items_by_ids(conn, ids)` returns sorted `(id, name)` tuples from `items(id INT, name TEXT)` matching `ids`.\n2. Empty `ids` MUST return `[]` without generating invalid SQL `WHERE id IN ()`; non-empty `ids` must use `?` placeholders (never string interpolation!).",
        ("fetch_items_by_ids",),
        "def fetch_items_by_ids(conn, ids) -> list:\n    ph = ','.join('?' for _ in ids)\n    q = f'SELECT id, name FROM items WHERE id IN ({ph}) ORDER BY id ASC'\n    return list(conn.execute(q, tuple(ids)).fetchall())\n",
        "def fetch_items_by_ids(conn, ids) -> list:\n    seq = list(ids)\n    if not seq:\n        return []\n    ph = ','.join('?' for _ in seq)\n    q = f'SELECT id, name FROM items WHERE id IN ({ph}) ORDER BY id ASC'\n    return list(conn.execute(q, tuple(seq)).fetchall())\n",
        [
            "def fetch_items_by_ids(conn, ids) -> list:\n    if not ids:\n        return []\n    ph = ','.join('?' for _ in ids)\n    q = f'SELECT id, name FROM items WHERE id IN ({ph}) ORDER BY id DESC'\n    return list(conn.execute(q, tuple(ids)).fetchall())\n",
            "def fetch_items_by_ids(conn, ids) -> list:\n    if not ids:\n        return []\n    ph = ','.join('?' for _ in ids)\n    q = f'SELECT id, name FROM items WHERE id IN ({ph})'\n    return list(conn.execute(q, tuple(ids)).fetchall())[:1]\n",
        ],
        "import sqlite3, unittest\nfrom pkg.api import fetch_items_by_ids\nclass TestPub(unittest.TestCase):\n    def test_empty_ids(self):\n        c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE items (id INT, name TEXT)')\n        self.assertEqual(fetch_items_by_ids(c, []), [])\n",
        "import sqlite3, unittest\nfrom pkg.api import fetch_items_by_ids\nclass TestHid(unittest.TestCase):\n    def test_generator_and_order(self):\n        c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE items (id INT, name TEXT)')\n        c.executemany('INSERT INTO items VALUES (?, ?)', [(3, 'c'), (1, 'a'), (2, 'b')])\n        self.assertEqual(fetch_items_by_ids(c, (x for x in [3, 1])), [(1, 'a'), (3, 'c')])\n        self.assertEqual(fetch_items_by_ids(c, (x for x in [])), [])\n",
        "import sqlite3, unittest\nfrom pkg.api import fetch_items_by_ids\nclass TestReg(unittest.TestCase):\n    def test_empty_generator_and_sorted(self):\n        c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE items (id INT, name TEXT)')\n        c.executemany('INSERT INTO items VALUES (?, ?)', [(2, 'b'), (1, 'a')])\n        self.assertEqual(fetch_items_by_ids(c, (i for i in [])), [])\n        self.assertEqual(fetch_items_by_ids(c, (i for i in [2, 1])), [(1, 'a'), (2, 'b')])\n",
    ))

    specs.append(_mk_spec(
        "ext_sql_03_cursor_tiebreak", "sql_filter", "Composite Keyset Cursor Pagination `(score DESC, id ASC)`",
        "1. `paginate_leaderboard(rows, page_size, after_cursor=None)` sorts `rows` (`[{'id': str, 'score': int}]`) by `(-score, id)`.\n2. When `after_cursor = (last_score, last_id)` is given, returns up to `page_size` items strictly after `after_cursor` under `(-score, id)` order (so equal-score ties with `id > last_id` are NEVER skipped!). `page_size <= 0` raises `ValueError`.",
        ("paginate_leaderboard",),
        "def paginate_leaderboard(rows: list, page_size: int, after_cursor=None) -> list:\n    ordered = sorted(rows, key=lambda r: (-r['score'], r['id']))\n    if after_cursor is not None:\n        last_score, _ = after_cursor\n        ordered = [r for r in ordered if r['score'] < last_score]\n    return ordered[:page_size]\n",
        "def paginate_leaderboard(rows: list, page_size: int, after_cursor=None) -> list:\n    if int(page_size) <= 0:\n        raise ValueError('page_size <= 0')\n    ordered = sorted(rows, key=lambda r: (-int(r['score']), str(r['id'])))\n    if after_cursor is not None:\n        last_score, last_id = int(after_cursor[0]), str(after_cursor[1])\n        ordered = [r for r in ordered if (int(r['score']) < last_score) or (int(r['score']) == last_score and str(r['id']) > last_id)]\n    return ordered[:int(page_size)]\n",
        [
            "def paginate_leaderboard(rows: list, page_size: int, after_cursor=None) -> list:\n    ordered = sorted(rows, key=lambda r: (-int(r['score']), str(r['id'])))\n    if after_cursor is not None:\n        ls, lid = int(after_cursor[0]), str(after_cursor[1])\n        ordered = [r for r in ordered if (int(r['score']) < ls) or (int(r['score']) == ls and str(r['id']) > lid)]\n    return ordered[:int(page_size)]\n",
            "def paginate_leaderboard(rows: list, page_size: int, after_cursor=None) -> list:\n    if int(page_size) <= 0: raise ValueError('bad')\n    ordered = sorted(rows, key=lambda r: (-int(r['score']), str(r['id'])))\n    if after_cursor is not None:\n        ls, lid = int(after_cursor[0]), str(after_cursor[1])\n        ordered = [r for r in ordered if (int(r['score']) < ls) or (int(r['score']) == ls and str(r['id']) >= lid)]\n    return ordered[:int(page_size)]\n",
        ],
        "import unittest\nfrom pkg.api import paginate_leaderboard\nclass TestPub(unittest.TestCase):\n    def test_tie_score_not_skipped(self):\n        rows = [{'id': 'a', 'score': 10}, {'id': 'b', 'score': 10}, {'id': 'c', 'score': 5}]\n        p2 = paginate_leaderboard(rows, 2, after_cursor=(10, 'a'))\n        self.assertEqual([r['id'] for r in p2], ['b', 'c'])\n",
        "import unittest\nfrom pkg.api import paginate_leaderboard\nclass TestHid(unittest.TestCase):\n    def test_no_dup_and_bad_size(self):\n        rows = [{'id': 'a', 'score': 10}, {'id': 'b', 'score': 10}]\n        self.assertEqual(paginate_leaderboard(rows, 1, after_cursor=(10, 'b')), [])\n        with self.assertRaises(ValueError):\n            paginate_leaderboard(rows, 0)\n",
        "import unittest\nfrom pkg.api import paginate_leaderboard\nclass TestReg(unittest.TestCase):\n    def test_tie_and_validation(self):\n        rows = [{'id': 'a', 'score': 10}, {'id': 'b', 'score': 10}, {'id': 'c', 'score': 8}]\n        self.assertEqual([r['id'] for r in paginate_leaderboard(rows, 2, (10, 'a'))], ['b', 'c'])\n        with self.assertRaises(ValueError):\n            paginate_leaderboard(rows, 0)\n",
    ))

    specs.append(_mk_spec(
        "ext_sql_04_soft_delete_agg", "sql_filter", "Soft-Deleted Invoice Aggregate Filter",
        "1. `active_customer_totals(conn)` sums `amount_cents` grouped by `customer_id` over `invoices(id INT, customer_id TEXT, amount_cents INT, deleted_at INT)`.\n2. Rows with `deleted_at IS NOT NULL` must be excluded; customers whose invoices are all soft-deleted must NOT appear (or only active invoices are summed; customers with active invoices summing to 0 still appear).",
        ("active_customer_totals",),
        "def active_customer_totals(conn) -> dict:\n    rows = conn.execute('SELECT customer_id, SUM(amount_cents) FROM invoices GROUP BY customer_id').fetchall()\n    return {r[0]: int(r[1]) for r in rows}\n",
        "def active_customer_totals(conn) -> dict:\n    rows = conn.execute('SELECT customer_id, SUM(amount_cents) FROM invoices WHERE deleted_at IS NULL GROUP BY customer_id').fetchall()\n    return {str(r[0]): int(r[1] or 0) for r in rows}\n",
        [
            "def active_customer_totals(conn) -> dict:\n    rows = conn.execute('SELECT customer_id, SUM(amount_cents) FROM invoices WHERE deleted_at = 0 GROUP BY customer_id').fetchall()\n    return {str(r[0]): int(r[1] or 0) for r in rows}\n",
            "def active_customer_totals(conn) -> dict:\n    rows = conn.execute('SELECT customer_id, SUM(amount_cents) FROM invoices WHERE deleted_at IS NULL AND amount_cents > 0 GROUP BY customer_id').fetchall()\n    return {str(r[0]): int(r[1] or 0) for r in rows}\n",
        ],
        "import sqlite3, unittest\nfrom pkg.api import active_customer_totals\nclass TestPub(unittest.TestCase):\n    def test_excludes_deleted(self):\n        c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE invoices (id INT, customer_id TEXT, amount_cents INT, deleted_at INT)')\n        c.executemany('INSERT INTO invoices VALUES (?, ?, ?, ?)', [(1, 'c1', 100, None), (2, 'c1', 50, 999), (3, 'c2', 80, 999)])\n        self.assertEqual(active_customer_totals(c), {'c1': 100})\n",
        "import sqlite3, unittest\nfrom pkg.api import active_customer_totals\nclass TestHid(unittest.TestCase):\n    def test_credit_note_zero_sum_kept(self):\n        c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE invoices (id INT, customer_id TEXT, amount_cents INT, deleted_at INT)')\n        c.executemany('INSERT INTO invoices VALUES (?, ?, ?, ?)', [(1, 'c1', 100, None), (2, 'c1', -100, None)])\n        self.assertEqual(active_customer_totals(c), {'c1': 0})\n",
        "import sqlite3, unittest\nfrom pkg.api import active_customer_totals\nclass TestReg(unittest.TestCase):\n    def test_null_deleted_and_negative_credits(self):\n        c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE invoices (id INT, customer_id TEXT, amount_cents INT, deleted_at INT)')\n        c.executemany('INSERT INTO invoices VALUES (?, ?, ?, ?)', [(1, 'c1', 100, None), (2, 'c1', -40, None), (3, 'c1', 50, 10), (4, 'c2', 10, 10)])\n        self.assertEqual(active_customer_totals(c), {'c1': 60})\n",
    ))

    specs.append(_mk_spec(
        "ext_sql_05_batch_savepoint", "sql_filter", "Atomic SQLite Batch Upsert With Savepoint Rollback",
        "1. `insert_unique_skus(conn, pairs)` inserts `(sku, qty)` rows into `stock(sku TEXT PRIMARY KEY, qty INT CHECK(qty >= 0))` atomically using a SQLite `SAVEPOINT`.\n2. If ANY row violates uniqueness or `qty < 0`, rolls back ONLY this batch's savepoint (preserving earlier committed rows on `conn` in autocommit or outer transactions!) and re-raises `sqlite3.IntegrityError`.",
        ("insert_unique_skus",),
        "import sqlite3\ndef insert_unique_skus(conn: sqlite3.Connection, pairs) -> int:\n    cnt = 0\n    for sku, qty in pairs:\n        conn.execute('INSERT INTO stock (sku, qty) VALUES (?, ?)', (sku, qty))\n        cnt += 1\n    return cnt\n",
        "import sqlite3\ndef insert_unique_skus(conn: sqlite3.Connection, pairs) -> int:\n    items = list(pairs)\n    conn.execute('SAVEPOINT sp_sku_batch')\n    try:\n        for sku, qty in items:\n            conn.execute('INSERT INTO stock (sku, qty) VALUES (?, ?)', (str(sku), int(qty)))\n        conn.execute('RELEASE SAVEPOINT sp_sku_batch')\n        return len(items)\n    except sqlite3.IntegrityError:\n        conn.execute('ROLLBACK TO SAVEPOINT sp_sku_batch')\n        conn.execute('RELEASE SAVEPOINT sp_sku_batch')\n        raise\n",
        [
            "import sqlite3\ndef insert_unique_skus(conn: sqlite3.Connection, pairs) -> int:\n    items = list(pairs)\n    try:\n        for sku, qty in items:\n            conn.execute('INSERT INTO stock (sku, qty) VALUES (?, ?)', (str(sku), int(qty)))\n        return len(items)\n    except sqlite3.IntegrityError:\n        conn.rollback()\n        raise\n",
            "import sqlite3\ndef insert_unique_skus(conn: sqlite3.Connection, pairs) -> int:\n    items = list(pairs)\n    conn.execute('SAVEPOINT sp_sku_batch')\n    try:\n        for sku, qty in items:\n            conn.execute('INSERT INTO stock (sku, qty) VALUES (?, ?)', (str(sku), int(qty)))\n        conn.execute('RELEASE SAVEPOINT sp_sku_batch')\n        return len(items)\n    except sqlite3.IntegrityError:\n        conn.execute('ROLLBACK TO SAVEPOINT sp_sku_batch')\n        return 0\n",
        ],
        "import sqlite3, unittest\nfrom pkg.api import insert_unique_skus\nclass TestPub(unittest.TestCase):\n    def test_atomic_batch_rollback(self):\n        c = sqlite3.connect(':memory:', isolation_level=None)\n        c.execute('CREATE TABLE stock (sku TEXT PRIMARY KEY, qty INT CHECK(qty >= 0))')\n        with self.assertRaises(sqlite3.IntegrityError):\n            insert_unique_skus(c, [('s1', 5), ('s2', -1)])\n        self.assertEqual(c.execute('SELECT COUNT(*) FROM stock').fetchone()[0], 0)\n",
        "import sqlite3, unittest\nfrom pkg.api import insert_unique_skus\nclass TestHid(unittest.TestCase):\n    def test_outer_tx_preserved(self):\n        c = sqlite3.connect(':memory:')\n        c.execute('CREATE TABLE stock (sku TEXT PRIMARY KEY, qty INT CHECK(qty >= 0))')\n        c.execute('INSERT INTO stock VALUES (?, ?)', ('base', 10))\n        with self.assertRaises(sqlite3.IntegrityError):\n            insert_unique_skus(c, [('new1', 3), ('base', 1)])\n        rows = c.execute('SELECT sku, qty FROM stock').fetchall()\n        self.assertEqual(rows, [('base', 10)])\n",
        "import sqlite3, unittest\nfrom pkg.api import insert_unique_skus\nclass TestReg(unittest.TestCase):\n    def test_savepoint_preserves_outer_tx(self):\n        c = sqlite3.connect(':memory:')\n        c.execute('CREATE TABLE stock (sku TEXT PRIMARY KEY, qty INT CHECK(qty >= 0))')\n        c.execute('INSERT INTO stock VALUES (?, ?)', ('keep', 7))\n        with self.assertRaises(sqlite3.IntegrityError):\n            insert_unique_skus(c, [('a', 1), ('keep', 2)])\n        self.assertEqual(c.execute('SELECT sku FROM stock').fetchall(), [('keep',)])\n",
    ))

    # =========================================================================
    # CATEGORY 5: Accounting & Financial Reconciliation (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_acct_01_balanced_journal", "accounting", "Double-Entry Journal Validator",
        "1. `validate_journal_postings(postings)` accepts a non-empty list of `{'account': str, 'side': 'DEBIT'|'CREDIT', 'cents': int}`.\n2. Requires `len(postings) >= 2`, every `cents > 0`, `side in ('DEBIT', 'CREDIT')`, non-empty `account`, and exact `sum(DEBIT) == sum(CREDIT)` (`ValueError` otherwise).",
        ("validate_journal_postings",),
        "def validate_journal_postings(postings: list) -> int:\n    deb = sum(p['cents'] for p in postings if p['side'] == 'DEBIT')\n    cred = sum(p['cents'] for p in postings if p['side'] == 'CREDIT')\n    if deb != cred:\n        raise ValueError('unbalanced')\n    return deb\n",
        "def validate_journal_postings(postings: list) -> int:\n    if not isinstance(postings, list) or len(postings) < 2:\n        raise ValueError('need >= 2 postings')\n    deb = 0; cred = 0\n    for p in postings:\n        if not p.get('account') or p.get('side') not in ('DEBIT', 'CREDIT') or int(p.get('cents', 0)) <= 0:\n            raise ValueError('invalid posting leg')\n        if p['side'] == 'DEBIT': deb += int(p['cents'])\n        else: cred += int(p['cents'])\n    if deb != cred:\n        raise ValueError('unbalanced journal')\n    return deb\n",
        [
            "def validate_journal_postings(postings: list) -> int:\n    if not postings: raise ValueError('empty')\n    deb = 0; cred = 0\n    for p in postings:\n        if p.get('side') not in ('DEBIT', 'CREDIT') or int(p.get('cents', 0)) < 0: raise ValueError('bad')\n        if p['side'] == 'DEBIT': deb += int(p['cents'])\n        else: cred += int(p['cents'])\n    if deb != cred: raise ValueError('unbalanced')\n    return deb\n",
            "def validate_journal_postings(postings: list) -> int:\n    if len(postings) < 2: raise ValueError('short')\n    deb = sum(int(p['cents']) for p in postings if p['side'] == 'DEBIT')\n    cred = sum(int(p['cents']) for p in postings if p['side'] == 'CREDIT')\n    if deb != cred: raise ValueError('unbalanced')\n    return deb\n",
        ],
        "import unittest\nfrom pkg.api import validate_journal_postings\nclass TestPub(unittest.TestCase):\n    def test_reject_empty_and_zero_cents(self):\n        with self.assertRaises(ValueError):\n            validate_journal_postings([])\n        with self.assertRaises(ValueError):\n            validate_journal_postings([{'account': 'a', 'side': 'DEBIT', 'cents': 0}, {'account': 'b', 'side': 'CREDIT', 'cents': 0}])\n",
        "import unittest\nfrom pkg.api import validate_journal_postings\nclass TestHid(unittest.TestCase):\n    def test_invalid_side_and_valid(self):\n        with self.assertRaises(ValueError):\n            validate_journal_postings([{'account': 'a', 'side': 'DEBIT', 'cents': 50}, {'account': 'b', 'side': 'CRED', 'cents': 50}, {'account': 'c', 'side': 'CREDIT', 'cents': 50}])\n        self.assertEqual(validate_journal_postings([{'account': 'a', 'side': 'DEBIT', 'cents': 100}, {'account': 'b', 'side': 'CREDIT', 'cents': 100}]), 100)\n",
        "import unittest\nfrom pkg.api import validate_journal_postings\nclass TestReg(unittest.TestCase):\n    def test_guards(self):\n        with self.assertRaises(ValueError):\n            validate_journal_postings([{'account': 'a', 'side': 'DEBIT', 'cents': 0}, {'account': 'b', 'side': 'CREDIT', 'cents': 0}])\n        with self.assertRaises(ValueError):\n            validate_journal_postings([{'account': 'a', 'side': 'BAD', 'cents': 10}, {'account': 'b', 'side': 'DEBIT', 'cents': 10}, {'account': 'c', 'side': 'CREDIT', 'cents': 10}])\n        self.assertEqual(validate_journal_postings([{'account': 'a', 'side': 'DEBIT', 'cents': 50}, {'account': 'b', 'side': 'CREDIT', 'cents': 50}]), 50)\n",
    ))

    specs.append(_mk_spec(
        "ext_acct_02_currency_guard", "accounting", "Strict Single-Currency Invoice Line Summing",
        "1. `sum_invoice_cents(lines, expected_currency)` sums integer `cents` across `lines` (`[{'currency': str, 'cents': int}]`).\n2. Every line's `currency.upper()` must match `expected_currency.upper()`, else raise `ValueError`. Empty `lines` returns `0`.",
        ("sum_invoice_cents",),
        "def sum_invoice_cents(lines: list, expected_currency: str) -> int:\n    return sum(int(x['cents']) for x in lines)\n",
        "def sum_invoice_cents(lines: list, expected_currency: str) -> int:\n    if not expected_currency or not isinstance(expected_currency, str):\n        raise ValueError('missing currency')\n    exp = expected_currency.strip().upper()\n    tot = 0\n    for ln in lines:\n        cur = str(ln.get('currency') or '').strip().upper()\n        if cur != exp:\n            raise ValueError(f'currency mismatch: {cur} != {exp}')\n        tot += int(ln['cents'])\n    return tot\n",
        [
            "def sum_invoice_cents(lines: list, expected_currency: str) -> int:\n    exp = expected_currency\n    tot = 0\n    for ln in lines:\n        if ln.get('currency') != exp:\n            raise ValueError('mismatch')\n        tot += int(ln['cents'])\n    return tot\n",
            "def sum_invoice_cents(lines: list, expected_currency: str) -> int:\n    exp = expected_currency.strip().upper()\n    return sum(int(ln['cents']) for ln in lines if str(ln.get('currency', '')).upper() == exp)\n",
        ],
        "import unittest\nfrom pkg.api import sum_invoice_cents\nclass TestPub(unittest.TestCase):\n    def test_mixed_currency_rejected(self):\n        with self.assertRaises(ValueError):\n            sum_invoice_cents([{'currency': 'EUR', 'cents': 100}, {'currency': 'USD', 'cents': 50}], 'EUR')\n",
        "import unittest\nfrom pkg.api import sum_invoice_cents\nclass TestHid(unittest.TestCase):\n    def test_case_norm_and_empty(self):\n        self.assertEqual(sum_invoice_cents([{'currency': 'eur', 'cents': 120}], 'EUR'), 120)\n        self.assertEqual(sum_invoice_cents([], 'EUR'), 0)\n",
        "import unittest\nfrom pkg.api import sum_invoice_cents\nclass TestReg(unittest.TestCase):\n    def test_mismatch_raises_and_case_ok(self):\n        self.assertEqual(sum_invoice_cents([{'currency': 'eur', 'cents': 90}], 'EUR'), 90)\n        with self.assertRaises(ValueError):\n            sum_invoice_cents([{'currency': 'USD', 'cents': 10}], 'EUR')\n",
    ))

    specs.append(_mk_spec(
        "ext_acct_03_largest_remainder_tax", "accounting", "Hamilton Largest-Remainder Tax Proration",
        "1. `allocate_tax_cents(total_tax_cents, line_subtotals)` prorates `total_tax_cents >= 0` across positive `line_subtotals` using Hamilton's Largest Remainder method.\n2. Base share `i` is `(total_tax_cents * sub_i) // S`; leftover pennies go `+1` to lines with largest exact fractional remainder `(total_tax_cents * sub_i) % S`, tie-breaking by smaller index `i`. Always `sum(result) == total_tax_cents`.",
        ("allocate_tax_cents",),
        "def allocate_tax_cents(total_tax_cents: int, line_subtotals: list) -> list:\n    s = sum(line_subtotals)\n    return [round(total_tax_cents * x / s) for x in line_subtotals]\n",
        "def allocate_tax_cents(total_tax_cents: int, line_subtotals: list) -> list:\n    subs = [int(x) for x in line_subtotals]\n    if int(total_tax_cents) < 0 or not subs or any(x <= 0 for x in subs):\n        raise ValueError('invalid inputs')\n    t = int(total_tax_cents)\n    s = sum(subs)\n    bases = [(t * x) // s for x in subs]\n    rem = t - sum(bases)\n    order = sorted(range(len(subs)), key=lambda i: (-((t * subs[i]) % s), i))\n    for idx in order[:rem]:\n        bases[idx] += 1\n    return bases\n",
        [
            "def allocate_tax_cents(total_tax_cents: int, line_subtotals: list) -> list:\n    subs = [int(x) for x in line_subtotals]\n    t = int(total_tax_cents); s = sum(subs)\n    bases = [(t * x) // s for x in subs]\n    bases[0] += t - sum(bases)\n    return bases\n",
            "def allocate_tax_cents(total_tax_cents: int, line_subtotals: list) -> list:\n    subs = [int(x) for x in line_subtotals]\n    t = int(total_tax_cents); s = sum(subs)\n    bases = [(t * x) // s for x in subs]\n    rem = t - sum(bases)\n    order = sorted(range(len(subs)), key=lambda i: (-((t * subs[i]) % s), -i))\n    for idx in order[:rem]: bases[idx] += 1\n    return bases\n",
        ],
        "import unittest\nfrom pkg.api import allocate_tax_cents\nclass TestPub(unittest.TestCase):\n    def test_conservation_three_equal(self):\n        self.assertEqual(allocate_tax_cents(10, [100, 100, 100]), [4, 3, 3])\n        self.assertEqual(allocate_tax_cents(1, [100, 100, 100]), [1, 0, 0])\n",
        "import unittest\nfrom pkg.api import allocate_tax_cents\nclass TestHid(unittest.TestCase):\n    def test_fractional_priority(self):\n        # t=5, subs=[1, 3, 3] (S=7): numerators [5, 15, 15] -> bases [0, 2, 2] (sum=4), remainders [5, 1, 1] -> idx 0 gets +1!\n        self.assertEqual(allocate_tax_cents(5, [1, 3, 3]), [1, 2, 2])\n        with self.assertRaises(ValueError):\n            allocate_tax_cents(-1, [10])\n",
        "import unittest\nfrom pkg.api import allocate_tax_cents\nclass TestReg(unittest.TestCase):\n    def test_hamilton_and_tiebreak(self):\n        self.assertEqual(allocate_tax_cents(5, [1, 3, 3]), [1, 2, 2])\n        self.assertEqual(allocate_tax_cents(2, [10, 10, 10]), [1, 1, 0])\n",
    ))

    specs.append(_mk_spec(
        "ext_acct_04_idempotent_void", "accounting", "Idempotent Ledger Entry Voiding",
        "1. `SimpleLedger`: `post(entry_id, cents)` adds `cents` to `balance`; `void(entry_id)` subtracts `cents` from `balance` on the FIRST void call and returns `True`.\n2. Calling `void(entry_id)` a second time on an already-voided entry MUST be a safe no-op returning `False` (never double-subtracting!). Unknown `entry_id` raises `KeyError`.",
        ("SimpleLedger",),
        "class SimpleLedger:\n    def __init__(self) -> None:\n        self.balance = 0\n        self._entries = {}\n    def post(self, entry_id: str, cents: int) -> None:\n        self._entries[entry_id] = int(cents)\n        self.balance += int(cents)\n    def void(self, entry_id: str) -> bool:\n        amt = self._entries[entry_id]\n        self.balance -= amt\n        return True\n",
        "class SimpleLedger:\n    def __init__(self) -> None:\n        self.balance = 0\n        self._entries = {}\n        self._voided = set()\n    def post(self, entry_id: str, cents: int) -> None:\n        if entry_id in self._entries:\n            raise ValueError('duplicate entry_id')\n        self._entries[entry_id] = int(cents)\n        self.balance += int(cents)\n    def void(self, entry_id: str) -> bool:\n        if entry_id not in self._entries:\n            raise KeyError(entry_id)\n        if entry_id in self._voided:\n            return False\n        self._voided.add(entry_id)\n        self.balance -= self._entries[entry_id]\n        return True\n",
        [
            "class SimpleLedger:\n    def __init__(self) -> None:\n        self.balance = 0; self._entries = {}\n    def post(self, entry_id: str, cents: int) -> None:\n        self._entries[entry_id] = int(cents); self.balance += int(cents)\n    def void(self, entry_id: str) -> bool:\n        if entry_id not in self._entries:\n            return False\n        self.balance -= self._entries.pop(entry_id)\n        return True\n",
            "class SimpleLedger:\n    def __init__(self) -> None:\n        self.balance = 0; self._entries = {}; self._voided = set()\n    def post(self, entry_id: str, cents: int) -> None:\n        self._entries[entry_id] = int(cents); self.balance += int(cents)\n    def void(self, entry_id: str) -> bool:\n        if entry_id not in self._entries: raise KeyError(entry_id)\n        if entry_id in self._voided: return True\n        self._voided.add(entry_id); self.balance -= self._entries[entry_id]\n        return True\n",
        ],
        "import unittest\nfrom pkg.api import SimpleLedger\nclass TestPub(unittest.TestCase):\n    def test_double_void_noop(self):\n        l = SimpleLedger(); l.post('e1', 250)\n        self.assertTrue(l.void('e1'))\n        self.assertFalse(l.void('e1'))\n        self.assertEqual(l.balance, 0)\n",
        "import unittest\nfrom pkg.api import SimpleLedger\nclass TestHid(unittest.TestCase):\n    def test_unknown_raises_keyerror(self):\n        l = SimpleLedger()\n        with self.assertRaises(KeyError):\n            l.void('missing')\n",
        "import unittest\nfrom pkg.api import SimpleLedger\nclass TestReg(unittest.TestCase):\n    def test_double_void_and_missing(self):\n        l = SimpleLedger(); l.post('e1', 100)\n        self.assertTrue(l.void('e1'))\n        self.assertFalse(l.void('e1'))\n        self.assertEqual(l.balance, 0)\n        with self.assertRaises(KeyError):\n            l.void('unknown')\n",
    ))

    specs.append(_mk_spec(
        "ext_acct_05_contra_balance", "accounting", "Normal-Side Account Balance Calculator",
        "1. `account_net_balance(normal_side, debits, credits)`: for `'ASSET'` or `'EXPENSE'` (debit-normal), net balance is `sum(debits) - sum(credits)`.\n2. For `'LIABILITY'`, `'EQUITY'`, or `'REVENUE'` (credit-normal), net balance is `sum(credits) - sum(debits)`. Unknown `normal_side` raises `ValueError`.",
        ("account_net_balance",),
        "def account_net_balance(normal_side: str, debits: list, credits: list) -> int:\n    return sum(debits) - sum(credits)\n",
        "def account_net_balance(normal_side: str, debits: list, credits: list) -> int:\n    d = sum(int(x) for x in debits)\n    c = sum(int(x) for x in credits)\n    if normal_side in ('ASSET', 'EXPENSE'):\n        return d - c\n    if normal_side in ('LIABILITY', 'EQUITY', 'REVENUE'):\n        return c - d\n    raise ValueError(f'unknown account type: {normal_side}')\n",
        [
            "def account_net_balance(normal_side: str, debits: list, credits: list) -> int:\n    d = sum(int(x) for x in debits); c = sum(int(x) for x in credits)\n    if normal_side in ('ASSET', 'EXPENSE', 'EQUITY'): return d - c\n    if normal_side in ('LIABILITY', 'REVENUE'): return c - d\n    raise ValueError('bad')\n",
            "def account_net_balance(normal_side: str, debits: list, credits: list) -> int:\n    d = sum(int(x) for x in debits); c = sum(int(x) for x in credits)\n    return (d - c) if normal_side in ('ASSET', 'EXPENSE') else (c - d)\n",
        ],
        "import unittest\nfrom pkg.api import account_net_balance\nclass TestPub(unittest.TestCase):\n    def test_revenue_credit_normal(self):\n        self.assertEqual(account_net_balance('REVENUE', [20], [100]), 80)\n",
        "import unittest\nfrom pkg.api import account_net_balance\nclass TestHid(unittest.TestCase):\n    def test_all_five_and_unknown(self):\n        self.assertEqual(account_net_balance('ASSET', [100], [30]), 70)\n        self.assertEqual(account_net_balance('EXPENSE', [50], [10]), 40)\n        self.assertEqual(account_net_balance('EQUITY', [10], [90]), 80)\n        self.assertEqual(account_net_balance('LIABILITY', [15], [65]), 50)\n        with self.assertRaises(ValueError):\n            account_net_balance('OTHER', [1], [1])\n",
        "import unittest\nfrom pkg.api import account_net_balance\nclass TestReg(unittest.TestCase):\n    def test_types_and_invalid(self):\n        self.assertEqual(account_net_balance('ASSET', [50], [20]), 30)\n        self.assertEqual(account_net_balance('EQUITY', [20], [50]), 30)\n        with self.assertRaises(ValueError):\n            account_net_balance('BOGUS', [], [])\n",
    ))

    # =========================================================================
    # CATEGORY 6: Dependency DAG & Build Graph (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_dag_01_self_loop_cycle", "dag_build", "DAG Cycle Detector Including Self-Loops",
        "1. `has_dependency_cycle(deps_map)` receives `{node: [dep_nodes...]}` and returns `True` iff ANY directed cycle exists, including a 1-node self-loop `node -> node` or cycles reaching nodes only listed in dependency lists.",
        ("has_dependency_cycle",),
        "def has_dependency_cycle(deps_map: dict) -> bool:\n    state = {}\n    def dfs(u):\n        state[u] = 1\n        for v in deps_map.get(u, ()):\n            if v == u:\n                continue\n            if state.get(v) == 1:\n                return True\n            if state.get(v, 0) == 0 and dfs(v):\n                return True\n        state[u] = 2\n        return False\n    return any(state.get(k, 0) == 0 and dfs(k) for k in deps_map)\n",
        "def has_dependency_cycle(deps_map: dict) -> bool:\n    state = {}\n    def dfs(u):\n        state[u] = 1\n        for v in deps_map.get(u, ()):\n            st = state.get(v, 0)\n            if st == 1:\n                return True\n            if st == 0 and dfs(v):\n                return True\n        state[u] = 2\n        return False\n    all_nodes = list(deps_map.keys())\n    return any(state.get(k, 0) == 0 and dfs(k) for k in all_nodes)\n",
        [
            "def has_dependency_cycle(deps_map: dict) -> bool:\n    for k, vs in deps_map.items():\n        if k in vs: return True\n    return False\n",
            "def has_dependency_cycle(deps_map: dict) -> bool:\n    visited = set()\n    for k in deps_map:\n        stack = [k]\n        while stack:\n            u = stack.pop()\n            if u in visited: return True\n            visited.add(u)\n            stack.extend(deps_map.get(u, ()))\n    return False\n",
        ],
        "import unittest\nfrom pkg.api import has_dependency_cycle\nclass TestPub(unittest.TestCase):\n    def test_self_loop(self):\n        self.assertTrue(has_dependency_cycle({'a': ['a']}))\n",
        "import unittest\nfrom pkg.api import has_dependency_cycle\nclass TestHid(unittest.TestCase):\n    def test_diamond_is_acyclic_and_3cycle(self):\n        self.assertFalse(has_dependency_cycle({'a': ['b', 'c'], 'b': ['d'], 'c': ['d'], 'd': []}))\n        self.assertTrue(has_dependency_cycle({'a': ['b'], 'b': ['c'], 'c': ['a']}))\n",
        "import unittest\nfrom pkg.api import has_dependency_cycle\nclass TestReg(unittest.TestCase):\n    def test_self_diamond_and_multi_cycle(self):\n        self.assertTrue(has_dependency_cycle({'x': ['x']}))\n        self.assertTrue(has_dependency_cycle({'a': ['b'], 'b': ['a']}))\n        self.assertFalse(has_dependency_cycle({'a': ['b', 'c'], 'b': ['d'], 'c': ['d'], 'd': []}))\n",
    ))

    specs.append(_mk_spec(
        "ext_dag_02_lex_toposort", "dag_build", "Lexicographically Smallest Topological Build Order",
        "1. `lex_topological_order(deps_map)` (`{target: [prerequisites...]}`) returns a list where every prerequisite appears BEFORE `target`.\n2. Whenever multiple nodes have 0 unmet prerequisites simultaneously, pick the lexicographically smallest node name first! Raise `ValueError` on cycles.",
        ("lex_topological_order",),
        "def lex_topological_order(deps_map: dict) -> list:\n    done = []\n    seen = set()\n    def visit(n):\n        if n in seen:\n            return\n        seen.add(n)\n        for d in deps_map.get(n, ()):\n            visit(d)\n        done.append(n)\n    for k in deps_map:\n        visit(k)\n    return done\n",
        "import heapq\ndef lex_topological_order(deps_map: dict) -> list:\n    nodes = set(deps_map.keys())\n    for vs in deps_map.values():\n        nodes.update(vs)\n    indeg = {n: 0 for n in nodes}\n    dependents = {n: [] for n in nodes}\n    for tgt, prereqs in deps_map.items():\n        for p in set(prereqs):\n            indeg[tgt] += 1\n            dependents[p].append(tgt)\n    heap = [n for n, d in indeg.items() if d == 0]\n    heapq.heapify(heap)\n    order = []\n    while heap:\n        u = heapq.heappop(heap)\n        order.append(u)\n        for v in dependents[u]:\n            indeg[v] -= 1\n            if indeg[v] == 0:\n                heapq.heappush(heap, v)\n    if len(order) != len(nodes):\n        raise ValueError('cycle in dependency graph')\n    return order\n",
        [
            "import heapq\ndef lex_topological_order(deps_map: dict) -> list:\n    nodes = set(deps_map.keys()) | {p for vs in deps_map.values() for p in vs}\n    indeg = {n: 0 for n in nodes}; dep = {n: [] for n in nodes}\n    for t, ps in deps_map.items():\n        for p in set(ps): indeg[t] += 1; dep[p].append(t)\n    q = [n for n, d in sorted(indeg.items()) if d == 0]\n    out = []\n    while q:\n        u = q.pop(0); out.append(u)\n        for v in sorted(dep[u]):\n            indeg[v] -= 1\n            if indeg[v] == 0: q.append(v)\n    if len(out) != len(nodes): raise ValueError('cycle')\n    return out\n",
            "import heapq\ndef lex_topological_order(deps_map: dict) -> list:\n    nodes = set(deps_map.keys()) | {p for vs in deps_map.values() for p in vs}\n    indeg = {n: 0 for n in nodes}; dep = {n: [] for n in nodes}\n    for t, ps in deps_map.items():\n        for p in set(ps): indeg[t] += 1; dep[p].append(t)\n    h = [n for n, d in indeg.items() if d == 0]; heapq.heapify(h); out = []\n    while h:\n        u = heapq.heappop(h); out.append(u)\n        for v in dep[u]:\n            indeg[v] -= 1\n            if indeg[v] == 0: heapq.heappush(h, v)\n    return out\n",
        ],
        "import unittest\nfrom pkg.api import lex_topological_order\nclass TestPub(unittest.TestCase):\n    def test_lex_tiebreak_and_cycle(self):\n        self.assertEqual(lex_topological_order({'z': [], 'b': ['z'], 'a': []}), ['a', 'z', 'b'])\n        with self.assertRaises(ValueError):\n            lex_topological_order({'a': ['b'], 'b': ['a']})\n",
        "import unittest\nfrom pkg.api import lex_topological_order\nclass TestHid(unittest.TestCase):\n    def test_dynamic_unlock_lex_order(self):\n        # Initially 'c' and 'd' are ready -> 'c' unlocks 'a' which must run BEFORE 'd'!\n        g = {'c': [], 'd': [], 'a': ['c']}\n        self.assertEqual(lex_topological_order(g), ['c', 'a', 'd'])\n",
        "import unittest\nfrom pkg.api import lex_topological_order\nclass TestReg(unittest.TestCase):\n    def test_heap_unlock_and_cycle(self):\n        self.assertEqual(lex_topological_order({'c': [], 'd': [], 'a': ['c']}), ['c', 'a', 'd'])\n        with self.assertRaises(ValueError):\n            lex_topological_order({'x': ['x']})\n",
    ))

    specs.append(_mk_spec(
        "ext_dag_03_transitive_cancel", "dag_build", "Transitive Downstream Task Failure Propagation",
        "1. `impacted_downstream(deps_map, failed_nodes)` (`deps_map` maps `{task: [upstream_deps...]}`) returns the sorted list of ALL tasks that transitively depend on `failed_nodes` (including `failed_nodes` themselves).",
        ("impacted_downstream",),
        "def impacted_downstream(deps_map: dict, failed_nodes) -> list:\n    failed = set(failed_nodes)\n    out = set(failed)\n    for t, ups in deps_map.items():\n        if any(u in failed for u in ups):\n            out.add(t)\n    return sorted(out)\n",
        "from collections import deque\ndef impacted_downstream(deps_map: dict, failed_nodes) -> list:\n    rev = {}\n    for t, ups in deps_map.items():\n        for u in ups:\n            rev.setdefault(u, []).append(t)\n    seen = set(failed_nodes)\n    q = deque(seen)\n    while q:\n        u = q.popleft()\n        for nxt in rev.get(u, ()):\n            if nxt not in seen:\n                seen.add(nxt)\n                q.append(nxt)\n    return sorted(seen)\n",
        [
            "from collections import deque\ndef impacted_downstream(deps_map: dict, failed_nodes) -> list:\n    rev = {}\n    for t, ups in deps_map.items():\n        for u in ups: rev.setdefault(u, []).append(t)\n    seen = set(); q = deque(failed_nodes)\n    while q:\n        u = q.popleft()\n        for nxt in rev.get(u, ()):\n            if nxt not in seen: seen.add(nxt); q.append(nxt)\n    return sorted(seen)\n",
            "def impacted_downstream(deps_map: dict, failed_nodes) -> list:\n    seen = set(failed_nodes)\n    for _ in range(2):\n        for t, ups in deps_map.items():\n            if any(u in seen for u in ups): seen.add(t)\n    return sorted(seen)\n",
        ],
        "import unittest\nfrom pkg.api import impacted_downstream\nclass TestPub(unittest.TestCase):\n    def test_two_hops(self):\n        g = {'b': ['a'], 'c': ['b'], 'd': []}\n        self.assertEqual(impacted_downstream(g, ['a']), ['a', 'b', 'c'])\n",
        "import unittest\nfrom pkg.api import impacted_downstream\nclass TestHid(unittest.TestCase):\n    def test_deep_chain(self):\n        g = {'n2': ['n1'], 'n3': ['n2'], 'n4': ['n3'], 'n5': ['n4'], 'side': []}\n        self.assertEqual(impacted_downstream(g, ['n1']), ['n1', 'n2', 'n3', 'n4', 'n5'])\n",
        "import unittest\nfrom pkg.api import impacted_downstream\nclass TestReg(unittest.TestCase):\n    def test_four_hops_and_include_root(self):\n        g = {'n5': ['n4'], 'n4': ['n3'], 'n3': ['n2'], 'n2': ['n1']}\n        self.assertEqual(impacted_downstream(g, ['n1']), ['n1', 'n2', 'n3', 'n4', 'n5'])\n",
    ))

    specs.append(_mk_spec(
        "ext_dag_04_diamond_memo", "dag_build", "Diamond-DAG Memoized Target Evaluator",
        "1. `evaluate_dag(nodes_fn, deps_map, root)` evaluates each reachable node's callable `nodes_fn[n](dep_values)` at most ONCE even in wide diamond DAGs (`a -> b,c; b,c -> d`).\n2. `dep_values` passed to `nodes_fn[n]` is `[val(d) for d in deps_map.get(n, ())]`.",
        ("evaluate_dag",),
        "def evaluate_dag(nodes_fn: dict, deps_map: dict, root: str):\n    vals = [evaluate_dag(nodes_fn, deps_map, d) for d in deps_map.get(root, ())]\n    return nodes_fn[root](vals)\n",
        "def evaluate_dag(nodes_fn: dict, deps_map: dict, root: str):\n    memo = {}\n    visiting = set()\n    def _eval(n: str):\n        if n in memo:\n            return memo[n]\n        if n in visiting:\n            raise ValueError('cycle')\n        visiting.add(n)\n        vals = [_eval(d) for d in deps_map.get(n, ())]\n        visiting.remove(n)\n        res = nodes_fn[n](vals)\n        memo[n] = res\n        return res\n    return _eval(root)\n",
        [
            "def evaluate_dag(nodes_fn: dict, deps_map: dict, root: str):\n    memo = {}\n    def _eval(n: str):\n        if n in memo: return memo[n]\n        vals = [_eval(d) for d in sorted(deps_map.get(n, ()))]\n        memo[n] = nodes_fn[n](vals)\n        return memo[n]\n    return _eval(root)\n",
            "def evaluate_dag(nodes_fn: dict, deps_map: dict, root: str):\n    memo = {}\n    def _eval(n: str):\n        if memo.get(n): return memo[n]\n        vals = [_eval(d) for d in deps_map.get(n, ())]\n        memo[n] = nodes_fn[n](vals)\n        return memo[n]\n    return _eval(root)\n",
        ],
        "import unittest\nfrom pkg.api import evaluate_dag\nclass TestPub(unittest.TestCase):\n    def test_diamond_called_once(self):\n        calls = {'d': 0}\n        fns = {'d': lambda _: (calls.__setitem__('d', calls['d'] + 1) or 5), 'b': lambda v: v[0] + 1, 'c': lambda v: v[0] + 2, 'a': lambda v: v[0] + v[1]}\n        res = evaluate_dag(fns, {'a': ['b', 'c'], 'b': ['d'], 'c': ['d'], 'd': []}, 'a')\n        self.assertEqual(res, 13)\n        self.assertEqual(calls['d'], 1)\n",
        "import unittest\nfrom pkg.api import evaluate_dag\nclass TestHid(unittest.TestCase):\n    def test_falsy_zero_memo_and_arg_order(self):\n        calls = {'z': 0}\n        fns = {'z': lambda _: (calls.__setitem__('z', calls['z'] + 1) or 0), 'p': lambda _: 10, 'r': lambda v: v[0] - v[1]}\n        self.assertEqual(evaluate_dag(fns, {'r': ['p', 'z'], 'p': ['z'], 'z': []}, 'r'), 10)\n        self.assertEqual(calls['z'], 1)\n",
        "import unittest\nfrom pkg.api import evaluate_dag\nclass TestReg(unittest.TestCase):\n    def test_falsy_memo_and_positional_deps(self):\n        c = [0]\n        fns = {'z': lambda _: (c.__setitem__(0, c[0] + 1) or 0), 'a': lambda _: 7, 'r': lambda v: v[0] - v[1]}\n        self.assertEqual(evaluate_dag(fns, {'r': ['z', 'a'], 'a': ['z']}, 'r'), -7)\n        self.assertEqual(c[0], 1)\n",
    ))

    specs.append(_mk_spec(
        "ext_dag_05_critical_path", "dag_build", "Weighted DAG Longest Critical-Path Duration",
        "1. `critical_path_duration(durations, deps_map)` (`durations = {task: positive_int}`, `deps_map = {task: [prereqs...]}`) returns the maximum total sequential duration across all paths in the DAG (`0` for empty graph; `ValueError` on cycles or negative duration).",
        ("critical_path_duration",),
        "def critical_path_duration(durations: dict, deps_map: dict) -> int:\n    if not durations:\n        return 0\n    return sum(durations.values())\n",
        "def critical_path_duration(durations: dict, deps_map: dict) -> int:\n    if not durations:\n        return 0\n    if any(int(v) < 0 for v in durations.values()):\n        raise ValueError('negative duration')\n    memo = {}; state = {}\n    def best(u: str) -> int:\n        if u in memo: return memo[u]\n        if state.get(u) == 1: raise ValueError('cycle')\n        state[u] = 1\n        ups = deps_map.get(u, ())\n        pre = max((best(p) for p in ups), default=0)\n        state[u] = 2\n        memo[u] = int(durations[u]) + pre\n        return memo[u]\n    return max(best(k) for k in durations)\n",
        [
            "def critical_path_duration(durations: dict, deps_map: dict) -> int:\n    if not durations: return 0\n    memo = {}\n    def best(u: str) -> int:\n        if u in memo: return memo[u]\n        pre = max((best(p) for p in deps_map.get(u, ())), default=0)\n        memo[u] = int(durations[u]) + pre\n        return memo[u]\n    return max(best(k) for k in durations)\n",
            "def critical_path_duration(durations: dict, deps_map: dict) -> int:\n    if not durations: return 0\n    if any(int(v) < 0 for v in durations.values()): raise ValueError('neg')\n    memo = {}; state = {}\n    def best(u: str) -> int:\n        if u in memo: return memo[u]\n        if state.get(u) == 1: raise ValueError('cycle')\n        state[u] = 1\n        pre = min((best(p) for p in deps_map.get(u, ())), default=0)\n        state[u] = 2; memo[u] = int(durations[u]) + pre\n        return memo[u]\n    return max(best(k) for k in durations)\n",
        ],
        "import unittest\nfrom pkg.api import critical_path_duration\nclass TestPub(unittest.TestCase):\n    def test_parallel_branches(self):\n        d = {'a': 3, 'b': 10, 'c': 4, 'end': 2}\n        g = {'b': ['a'], 'c': ['a'], 'end': ['b', 'c']}\n        self.assertEqual(critical_path_duration(d, g), 15)\n",
        "import unittest\nfrom pkg.api import critical_path_duration\nclass TestHid(unittest.TestCase):\n    def test_cycle_neg_and_empty(self):\n        self.assertEqual(critical_path_duration({}, {}), 0)\n        with self.assertRaises(ValueError):\n            critical_path_duration({'a': 1, 'b': 2}, {'a': ['b'], 'b': ['a']})\n        with self.assertRaises(ValueError):\n            critical_path_duration({'a': -1}, {})\n",
        "import unittest\nfrom pkg.api import critical_path_duration\nclass TestReg(unittest.TestCase):\n    def test_parallel_cycle_and_neg(self):\n        self.assertEqual(critical_path_duration({'a': 2, 'b': 8, 'c': 3, 'd': 1}, {'b': ['a'], 'c': ['a'], 'd': ['b', 'c']}), 11)\n        with self.assertRaises(ValueError):\n            critical_path_duration({'a': 1}, {'a': ['a']})\n        with self.assertRaises(ValueError):\n            critical_path_duration({'a': -2}, {})\n",
    ))

    # =========================================================================
    # CATEGORY 7: Config Precedence, CIDR & ACL Matching (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_cfg_01_deep_merge_immut", "cfg_acl", "Non-Mutating Recursive Config Deep Merge",
        "1. `deep_merge_config(base, override)` returns a NEW nested `dict` merging `override` over `base` without mutating either `base` or `override` (including nested dicts and lists!).\n2. Nested `dict + dict` merges recursively; lists and scalars in `override` replace `base` cleanly.",
        ("deep_merge_config",),
        "def deep_merge_config(base: dict, override: dict) -> dict:\n    out = dict(base)\n    for k, v in override.items():\n        if isinstance(v, dict) and isinstance(out.get(k), dict):\n            out[k].update(v)\n        else:\n            out[k] = v\n    return out\n",
        "import copy\ndef deep_merge_config(base: dict, override: dict) -> dict:\n    out = copy.deepcopy(base)\n    for k, v in override.items():\n        if isinstance(v, dict) and isinstance(out.get(k), dict):\n            out[k] = deep_merge_config(out[k], v)\n        else:\n            out[k] = copy.deepcopy(v)\n    return out\n",
        [
            "def deep_merge_config(base: dict, override: dict) -> dict:\n    out = dict(base)\n    for k, v in override.items():\n        if isinstance(v, dict) and isinstance(out.get(k), dict):\n            out[k] = deep_merge_config(out[k], v)\n        else:\n            out[k] = v\n    return out\n",
            "import copy\ndef deep_merge_config(base: dict, override: dict) -> dict:\n    out = copy.deepcopy(base)\n    for k, v in override.items():\n        out[k] = copy.deepcopy(v)\n    return out\n",
        ],
        "import unittest\nfrom pkg.api import deep_merge_config\nclass TestPub(unittest.TestCase):\n    def test_base_not_mutated(self):\n        base = {'db': {'host': 'localhost', 'port': 5432}}\n        merged = deep_merge_config(base, {'db': {'port': 6432}})\n        self.assertEqual(base['db']['port'], 5432)\n        self.assertEqual(merged['db'], {'host': 'localhost', 'port': 6432})\n",
        "import unittest\nfrom pkg.api import deep_merge_config\nclass TestHid(unittest.TestCase):\n    def test_three_levels_and_list_aliasing(self):\n        b = {'a': {'b': {'c': 1}}, 'tags': ['x']}\n        o = {'a': {'b': {'d': 2}}}\n        m = deep_merge_config(b, o)\n        m['tags'].append('y')\n        self.assertEqual(b['tags'], ['x'])\n        self.assertEqual(m['a']['b'], {'c': 1, 'd': 2})\n",
        "import unittest\nfrom pkg.api import deep_merge_config\nclass TestReg(unittest.TestCase):\n    def test_deep_merge_and_list_isolation(self):\n        b = {'a': {'x': 1}, 'arr': [1]}; o = {'a': {'y': 2}, 'arr2': [9]}\n        m = deep_merge_config(b, o)\n        m['arr'].append(2); m['arr2'].append(10)\n        self.assertEqual(b['arr'], [1]); self.assertEqual(o['arr2'], [9])\n        self.assertEqual(m['a'], {'x': 1, 'y': 2})\n",
    ))

    specs.append(_mk_spec(
        "ext_cfg_02_falsy_override", "cfg_acl", "Layered Config Lookup Preserving Falsy `0` / `False` / `''`",
        "1. `resolve_setting(key, cli_opts, env_opts, defaults)` checks `cli_opts`, then `env_opts`, then `defaults`.\n2. Any present key whose value is NOT `None` MUST win (`0`, `False`, `''`, and `[]` are valid explicit values, NOT missing!). Raises `KeyError` if all layers omit `key` (or have `None`).",
        ("resolve_setting",),
        "def resolve_setting(key: str, cli_opts: dict, env_opts: dict, defaults: dict):\n    val = cli_opts.get(key) or env_opts.get(key) or defaults.get(key)\n    if val is None:\n        raise KeyError(key)\n    return val\n",
        "def resolve_setting(key: str, cli_opts: dict, env_opts: dict, defaults: dict):\n    for layer in (cli_opts, env_opts, defaults):\n        if key in layer and layer[key] is not None:\n            return layer[key]\n    raise KeyError(key)\n",
        [
            "def resolve_setting(key: str, cli_opts: dict, env_opts: dict, defaults: dict):\n    for layer in (defaults, env_opts, cli_opts):\n        if key in layer and layer[key] is not None:\n            return layer[key]\n    raise KeyError(key)\n",
            "def resolve_setting(key: str, cli_opts: dict, env_opts: dict, defaults: dict):\n    for layer in (cli_opts, env_opts, defaults):\n        if key in layer:\n            return layer[key]\n    raise KeyError(key)\n",
        ],
        "import unittest\nfrom pkg.api import resolve_setting\nclass TestPub(unittest.TestCase):\n    def test_zero_and_false_cli_override(self):\n        self.assertEqual(resolve_setting('retries', {'retries': 0}, {}, {'retries': 5}), 0)\n        self.assertIs(resolve_setting('tls', {'tls': False}, {'tls': True}, {}), False)\n",
        "import unittest\nfrom pkg.api import resolve_setting\nclass TestHid(unittest.TestCase):\n    def test_none_falls_through_and_missing_raises(self):\n        self.assertEqual(resolve_setting('host', {'host': None}, {'host': ''}, {'host': 'db'}), '')\n        with self.assertRaises(KeyError):\n            resolve_setting('x', {'x': None}, {}, {})\n",
        "import unittest\nfrom pkg.api import resolve_setting\nclass TestReg(unittest.TestCase):\n    def test_precedence_falsy_and_none(self):\n        self.assertEqual(resolve_setting('k', {'k': 0}, {'k': 2}, {'k': 3}), 0)\n        self.assertEqual(resolve_setting('k', {'k': None}, {'k': False}, {'k': True}), False)\n        with self.assertRaises(KeyError):\n            resolve_setting('k', {'k': None}, {}, {})\n",
    ))

    specs.append(_mk_spec(
        "ext_cfg_03_cidr_match", "cfg_acl", "IPv4 CIDR Block Matcher (`/0` Through `/32`)",
        "1. `ipv4_in_cidr(ip_str, cidr_str)` returns `True` iff dotted-quad IPv4 `ip_str` belongs to `cidr_str` (`'a.b.c.d/prefix'`, `0 <= prefix <= 32`).\n2. Must handle `/0` (matches every valid IPv4, never mask with `(1 << 32) - 1 << 32`!) and `/32` (exact IP), raising `ValueError` on malformed octets (`<0`, `>255`, non-4 parts) or invalid prefix.",
        ("ipv4_in_cidr",),
        "def _ip_int(s: str) -> int:\n    p = [int(x) for x in s.split('.')]\n    return (p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]\ndef ipv4_in_cidr(ip_str: str, cidr_str: str) -> bool:\n    net, bits_s = cidr_str.split('/')\n    bits = int(bits_s)\n    mask = (~0) << (32 - bits)\n    return (_ip_int(ip_str) & mask) == (_ip_int(net) & mask)\n",
        "def _ip_int(s: str) -> int:\n    parts = str(s).split('.')\n    if len(parts) != 4:\n        raise ValueError('bad ip')\n    nums = [int(x) for x in parts]\n    if any(n < 0 or n > 255 for n in nums):\n        raise ValueError('octet range')\n    return (nums[0] << 24) | (nums[1] << 16) | (nums[2] << 8) | nums[3]\ndef ipv4_in_cidr(ip_str: str, cidr_str: str) -> bool:\n    if '/' not in str(cidr_str):\n        raise ValueError('missing prefix')\n    net, bits_s = str(cidr_str).split('/', 1)\n    bits = int(bits_s)\n    if not (0 <= bits <= 32):\n        raise ValueError('prefix range')\n    ip_v = _ip_int(ip_str)\n    net_v = _ip_int(net)\n    mask = 0 if bits == 0 else (((1 << bits) - 1) << (32 - bits))\n    return (ip_v & mask) == (net_v & mask)\n",
        [
            "def _ip_int(s: str) -> int:\n    parts = str(s).split('.'); nums = [int(x) for x in parts]\n    return (nums[0] << 24) | (nums[1] << 16) | (nums[2] << 8) | nums[3]\ndef ipv4_in_cidr(ip_str: str, cidr_str: str) -> bool:\n    net, bits_s = str(cidr_str).split('/', 1); bits = int(bits_s)\n    mask = 0 if bits == 0 else (((1 << bits) - 1) << (32 - bits))\n    return (_ip_int(ip_str) & mask) == (_ip_int(net) & mask)\n",
            "def _ip_int(s: str) -> int:\n    parts = str(s).split('.')\n    if len(parts) != 4: raise ValueError('ip')\n    nums = [int(x) for x in parts]\n    if any(n < 0 or n > 255 for n in nums): raise ValueError('oct')\n    return (nums[0] << 24) | (nums[1] << 16) | (nums[2] << 8) | nums[3]\ndef ipv4_in_cidr(ip_str: str, cidr_str: str) -> bool:\n    net, bits_s = str(cidr_str).split('/', 1); bits = int(bits_s)\n    if not (0 <= bits <= 32): raise ValueError('p')\n    if bits == 0: return False\n    mask = ((1 << bits) - 1) << (32 - bits)\n    return (_ip_int(ip_str) & mask) == (_ip_int(net) & mask)\n",
        ],
        "import unittest\nfrom pkg.api import ipv4_in_cidr\nclass TestPub(unittest.TestCase):\n    def test_slash_zero_matches_any_valid(self):\n        self.assertTrue(ipv4_in_cidr('203.0.113.5', '0.0.0.0/0'))\n        self.assertFalse(ipv4_in_cidr('10.1.2.3', '192.168.0.0/16'))\n",
        "import unittest\nfrom pkg.api import ipv4_in_cidr\nclass TestHid(unittest.TestCase):\n    def test_slash_32_and_malformed(self):\n        self.assertTrue(ipv4_in_cidr('10.0.0.1', '10.0.0.1/32'))\n        self.assertFalse(ipv4_in_cidr('10.0.0.2', '10.0.0.1/32'))\n        with self.assertRaises(ValueError):\n            ipv4_in_cidr('999.0.0.1', '0.0.0.0/0')\n        with self.assertRaises(ValueError):\n            ipv4_in_cidr('10.0.0.1', '10.0.0.0/33')\n",
        "import unittest\nfrom pkg.api import ipv4_in_cidr\nclass TestReg(unittest.TestCase):\n    def test_zero_32_and_validation(self):\n        self.assertTrue(ipv4_in_cidr('8.8.8.8', '0.0.0.0/0'))\n        self.assertTrue(ipv4_in_cidr('1.2.3.4', '1.2.3.4/32'))\n        with self.assertRaises(ValueError):\n            ipv4_in_cidr('256.0.0.1', '0.0.0.0/0')\n",
    ))

    specs.append(_mk_spec(
        "ext_cfg_04_deny_overrides_acl", "cfg_acl", "Explicit-Deny-Overrides-Allow Path ACL Evaluator",
        "1. `evaluate_acl(path, rules)` (`rules = [{'effect': 'ALLOW'|'DENY', 'prefix': str}]`): default-deny (`False` if no rule matches).\n2. Prefix match is path-segment aware (`'/admin'` matches `'/admin'` and `'/admin/users'`, NOT `'/admin_public'`)! Any matching `'DENY'` rule ALWAYS wins over `'ALLOW'` regardless of rule order.",
        ("evaluate_acl",),
        "def evaluate_acl(path: str, rules: list) -> bool:\n    allowed = False\n    for r in rules:\n        if path.startswith(r['prefix']):\n            allowed = (r['effect'] == 'ALLOW')\n    return allowed\n",
        "def _seg_match(path: str, prefix: str) -> bool:\n    if prefix == '/':\n        return path.startswith('/')\n    norm_p = prefix.rstrip('/')\n    return path == norm_p or path.startswith(norm_p + '/')\ndef evaluate_acl(path: str, rules: list) -> bool:\n    matched_allow = False\n    for r in rules:\n        eff = r.get('effect')\n        if eff not in ('ALLOW', 'DENY'):\n            raise ValueError('invalid effect')\n        if _seg_match(str(path), str(r.get('prefix', ''))):\n            if eff == 'DENY':\n                return False\n            matched_allow = True\n    return matched_allow\n",
        [
            "def evaluate_acl(path: str, rules: list) -> bool:\n    matched_allow = False\n    for r in rules:\n        if str(path).startswith(str(r['prefix'])):\n            if r['effect'] == 'DENY': return False\n            matched_allow = True\n    return matched_allow\n",
            "def _seg_match(path: str, prefix: str) -> bool:\n    if prefix == '/': return path.startswith('/')\n    np = prefix.rstrip('/'); return path == np or path.startswith(np + '/')\ndef evaluate_acl(path: str, rules: list) -> bool:\n    res = False\n    for r in rules:\n        if _seg_match(path, r['prefix']): res = (r['effect'] == 'ALLOW')\n    return res\n",
        ],
        "import unittest\nfrom pkg.api import evaluate_acl\nclass TestPub(unittest.TestCase):\n    def test_deny_wins_over_later_allow(self):\n        rules = [{'effect': 'DENY', 'prefix': '/api/secret'}, {'effect': 'ALLOW', 'prefix': '/api'}]\n        self.assertFalse(evaluate_acl('/api/secret/keys', rules))\n        self.assertTrue(evaluate_acl('/api/public', rules))\n",
        "import unittest\nfrom pkg.api import evaluate_acl\nclass TestHid(unittest.TestCase):\n    def test_segment_boundary(self):\n        rules = [{'effect': 'ALLOW', 'prefix': '/admin'}]\n        self.assertTrue(evaluate_acl('/admin', rules))\n        self.assertFalse(evaluate_acl('/admin_guest', rules))\n",
        "import unittest\nfrom pkg.api import evaluate_acl\nclass TestReg(unittest.TestCase):\n    def test_deny_precedence_and_segment(self):\n        rules = [{'effect': 'DENY', 'prefix': '/a/b'}, {'effect': 'ALLOW', 'prefix': '/a'}]\n        self.assertFalse(evaluate_acl('/a/b', rules))\n        self.assertFalse(evaluate_acl('/a_other', rules))\n",
    ))

    specs.append(_mk_spec(
        "ext_cfg_05_env_bool_parse", "cfg_acl", "Strict Environment Boolean Parser",
        "1. `parse_env_bool(raw, default=False)`: returns `default` when `raw is None` or whitespace-only `''`.\n2. Case-insensitively maps `('1', 'true', 'yes', 'on')` -> `True` and `('0', 'false', 'no', 'off')` -> `False` (stripping whitespace). Any other non-empty string raises `ValueError` (never `bool(raw)`!).",
        ("parse_env_bool",),
        "def parse_env_bool(raw, default: bool = False) -> bool:\n    if raw is None:\n        return default\n    return bool(raw)\n",
        "def parse_env_bool(raw, default: bool = False) -> bool:\n    if raw is None:\n        return bool(default)\n    if isinstance(raw, bool):\n        return raw\n    s = str(raw).strip().lower()\n    if not s:\n        return bool(default)\n    if s in ('1', 'true', 'yes', 'on'):\n        return True\n    if s in ('0', 'false', 'no', 'off'):\n        return False\n    raise ValueError(f'invalid boolean env value: {raw}')\n",
        [
            "def parse_env_bool(raw, default: bool = False) -> bool:\n    if raw is None: return bool(default)\n    s = str(raw).strip().lower()\n    if not s: return False\n    if s in ('1', 'true', 'yes', 'on'): return True\n    if s in ('0', 'false', 'no', 'off'): return False\n    raise ValueError('bad')\n",
            "def parse_env_bool(raw, default: bool = False) -> bool:\n    if raw is None: return bool(default)\n    s = str(raw).strip().lower()\n    if not s: return bool(default)\n    return s in ('1', 'true', 'yes', 'on')\n",
        ],
        "import unittest\nfrom pkg.api import parse_env_bool\nclass TestPub(unittest.TestCase):\n    def test_false_string_is_false(self):\n        self.assertFalse(parse_env_bool('false', default=True))\n        self.assertFalse(parse_env_bool('0', default=True))\n",
        "import unittest\nfrom pkg.api import parse_env_bool\nclass TestHid(unittest.TestCase):\n    def test_whitespace_default_and_invalid(self):\n        self.assertTrue(parse_env_bool('   ', default=True))\n        self.assertTrue(parse_env_bool(' YES ', default=False))\n        with self.assertRaises(ValueError):\n            parse_env_bool('maybe')\n",
        "import unittest\nfrom pkg.api import parse_env_bool\nclass TestReg(unittest.TestCase):\n    def test_tokens_blank_default_and_invalid(self):\n        self.assertFalse(parse_env_bool('FALSE', default=True))\n        self.assertTrue(parse_env_bool('  ', default=True))\n        with self.assertRaises(ValueError):\n            parse_env_bool('invalid_token')\n",
    ))

    # =========================================================================
    # CATEGORY 8: Webhooks, Sanitization & UTF-8 Framing (5 tasks)
    # =========================================================================
    specs.append(_mk_spec(
        "ext_hook_01_monotonic_seq", "webhook", "Out-of-Order Webhook Sequence Projector",
        "1. `StateProjector`: `apply_event(entity_id, seq_no, payload_dict)` applies `payload_dict` iff `seq_no > last_seq[entity_id]` (initial `last_seq` is `0`, so `seq_no >= 1` required; `seq_no <= 0` raises `ValueError`).\n2. Stale or duplicate events (`seq_no <= last_seq`) return `False` without overwriting newer fields; fresh events shallow-merge `payload_dict` into entity state and return `True`.",
        ("StateProjector",),
        "class StateProjector:\n    def __init__(self) -> None:\n        self.states = {}\n        self.last_seq = {}\n    def apply_event(self, entity_id: str, seq_no: int, payload: dict) -> bool:\n        self.states.setdefault(entity_id, {}).update(payload)\n        self.last_seq[entity_id] = seq_no\n        return True\n",
        "class StateProjector:\n    def __init__(self) -> None:\n        self.states = {}\n        self.last_seq = {}\n    def apply_event(self, entity_id: str, seq_no: int, payload: dict) -> bool:\n        if int(seq_no) <= 0:\n            raise ValueError('seq_no <= 0')\n        prev = self.last_seq.get(entity_id, 0)\n        if int(seq_no) <= prev:\n            return False\n        self.states.setdefault(entity_id, {}).update(dict(payload))\n        self.last_seq[entity_id] = int(seq_no)\n        return True\n",
        [
            "class StateProjector:\n    def __init__(self) -> None:\n        self.states = {}; self.last_seq = {}\n    def apply_event(self, entity_id: str, seq_no: int, payload: dict) -> bool:\n        prev = self.last_seq.get(entity_id, 0)\n        if int(seq_no) < prev: return False\n        self.states.setdefault(entity_id, {}).update(dict(payload)); self.last_seq[entity_id] = int(seq_no)\n        return True\n",
            "class StateProjector:\n    def __init__(self) -> None:\n        self.states = {}; self.last_seq = {}\n    def apply_event(self, entity_id: str, seq_no: int, payload: dict) -> bool:\n        if int(seq_no) <= 0: raise ValueError('seq')\n        if int(seq_no) <= self.last_seq.get(entity_id, 0): return False\n        self.states[entity_id] = dict(payload); self.last_seq[entity_id] = int(seq_no)\n        return True\n",
        ],
        "import unittest\nfrom pkg.api import StateProjector\nclass TestPub(unittest.TestCase):\n    def test_stale_dropped(self):\n        p = StateProjector()\n        self.assertTrue(p.apply_event('u1', 5, {'status': 'paid', 'tier': 'pro'}))\n        self.assertFalse(p.apply_event('u1', 3, {'status': 'pending'}))\n        self.assertEqual(p.states['u1']['status'], 'paid')\n",
        "import unittest\nfrom pkg.api import StateProjector\nclass TestHid(unittest.TestCase):\n    def test_duplicate_merge_and_nonpos(self):\n        p = StateProjector()\n        self.assertTrue(p.apply_event('u1', 1, {'a': 1}))\n        self.assertFalse(p.apply_event('u1', 1, {'a': 2}))\n        self.assertTrue(p.apply_event('u1', 2, {'b': 3}))\n        self.assertEqual(p.states['u1'], {'a': 1, 'b': 3})\n        with self.assertRaises(ValueError):\n            p.apply_event('u1', 0, {})\n",
        "import unittest\nfrom pkg.api import StateProjector\nclass TestReg(unittest.TestCase):\n    def test_dup_merge_and_zero_seq(self):\n        p = StateProjector()\n        self.assertTrue(p.apply_event('u', 1, {'a': 1}))\n        self.assertFalse(p.apply_event('u', 1, {'a': 9}))\n        self.assertTrue(p.apply_event('u', 2, {'b': 2}))\n        self.assertEqual(p.states['u'], {'a': 1, 'b': 2})\n        with self.assertRaises(ValueError):\n            p.apply_event('u', 0, {})\n",
    ))

    specs.append(_mk_spec(
        "ext_hook_02_recursive_redact", "webhook", "Recursive Nested-List PII Redactor",
        "1. `redact_pii(obj, sensitive_keys=('password', 'token', 'ssn'))` returns a new structure replacing values of any dict key whose `key.lower()` is in `{k.lower() for k in sensitive_keys}` with `'[REDACTED]'`.\n2. Must recurse through arbitrarily nested `dict`s AND `list`s/`tuple`s without mutating the input `obj`.",
        ("redact_pii",),
        "def redact_pii(obj, sensitive_keys=('password', 'token', 'ssn')):\n    if not isinstance(obj, dict):\n        return obj\n    sens = {k.lower() for k in sensitive_keys}\n    out = {}\n    for k, v in obj.items():\n        if k.lower() in sens:\n            out[k] = '[REDACTED]'\n        elif isinstance(v, dict):\n            out[k] = redact_pii(v, sensitive_keys)\n        else:\n            out[k] = v\n    return out\n",
        "def redact_pii(obj, sensitive_keys=('password', 'token', 'ssn')):\n    sens = {str(k).lower() for k in sensitive_keys}\n    def _walk(node):\n        if isinstance(node, dict):\n            return {\n                k: ('[REDACTED]' if str(k).lower() in sens else _walk(v))\n                for k, v in node.items()\n            }\n        if isinstance(node, list):\n            return [_walk(x) for x in node]\n        if isinstance(node, tuple):\n            return tuple(_walk(x) for x in node)\n        return node\n    return _walk(obj)\n",
        [
            "def redact_pii(obj, sensitive_keys=('password', 'token', 'ssn')):\n    sens = {str(k) for k in sensitive_keys}\n    def _walk(n):\n        if isinstance(n, dict): return {k: ('[REDACTED]' if k in sens else _walk(v)) for k, v in n.items()}\n        if isinstance(n, list): return [_walk(x) for x in n]\n        return n\n    return _walk(obj)\n",
            "def redact_pii(obj, sensitive_keys=('password', 'token', 'ssn')):\n    sens = {str(k).lower() for k in sensitive_keys}\n    if isinstance(obj, dict):\n        for k, v in list(obj.items()):\n            obj[k] = '[REDACTED]' if str(k).lower() in sens else redact_pii(v, sensitive_keys)\n        return obj\n    if isinstance(obj, list): return [redact_pii(x, sensitive_keys) for x in obj]\n    return obj\n",
        ],
        "import unittest\nfrom pkg.api import redact_pii\nclass TestPub(unittest.TestCase):\n    def test_list_of_dicts(self):\n        data = {'users': [{'name': 'ada', 'Token': 'xyz'}]}\n        res = redact_pii(data)\n        self.assertEqual(res['users'][0]['Token'], '[REDACTED]')\n",
        "import unittest\nfrom pkg.api import redact_pii\nclass TestHid(unittest.TestCase):\n    def test_immutability_and_tuples(self):\n        orig = {'items': ({'SSN': '123'},)}\n        res = redact_pii(orig)\n        self.assertEqual(orig['items'][0]['SSN'], '123')\n        self.assertEqual(res['items'][0]['SSN'], '[REDACTED]')\n",
        "import unittest\nfrom pkg.api import redact_pii\nclass TestReg(unittest.TestCase):\n    def test_nested_list_case_and_immut(self):\n        orig = {'arr': [{'TOKEN': 'sec'}]}\n        res = redact_pii(orig)\n        self.assertEqual(orig['arr'][0]['TOKEN'], 'sec')\n        self.assertEqual(res['arr'][0]['TOKEN'], '[REDACTED]')\n",
    ))

    specs.append(_mk_spec(
        "ext_hook_03_utf8_frame_len", "webhook", "UTF-8 Byte-Length HTTP Frame Validator",
        "1. `verify_content_length(body_str, content_length_header)` compares the UTF-8 encoded **byte** length `len(body_str.encode('utf-8'))` against integer `content_length_header`.\n2. Negative or non-integer `content_length_header` raises `ValueError`.",
        ("verify_content_length",),
        "def verify_content_length(body_str: str, content_length_header) -> bool:\n    return len(body_str) == int(content_length_header)\n",
        "def verify_content_length(body_str: str, content_length_header) -> bool:\n    if isinstance(content_length_header, bool):\n        raise ValueError('bool header')\n    cl = int(str(content_length_header).strip())\n    if cl < 0:\n        raise ValueError('negative content-length')\n    return len(body_str.encode('utf-8')) == cl\n",
        [
            "def verify_content_length(body_str: str, content_length_header) -> bool:\n    cl = int(content_length_header)\n    return len(body_str.encode('utf-8')) == cl\n",
            "def verify_content_length(body_str: str, content_length_header) -> bool:\n    cl = int(content_length_header)\n    if cl < 0: raise ValueError('neg')\n    return len(body_str.encode('latin-1', errors='replace')) == cl\n",
        ],
        "import unittest\nfrom pkg.api import verify_content_length\nclass TestPub(unittest.TestCase):\n    def test_multibyte_utf8(self):\n        s = 'caffe\\u00e8'\n        self.assertTrue(verify_content_length(s, len(s.encode('utf-8'))))\n        self.assertFalse(verify_content_length(s, len(s)))\n",
        "import unittest\nfrom pkg.api import verify_content_length\nclass TestHid(unittest.TestCase):\n    def test_emoji_and_negative(self):\n        s = '\\U0001f680'\n        self.assertTrue(verify_content_length(s, 4))\n        with self.assertRaises(ValueError):\n            verify_content_length('a', -1)\n",
        "import unittest\nfrom pkg.api import verify_content_length\nclass TestReg(unittest.TestCase):\n    def test_utf8_4byte_and_negative(self):\n        self.assertTrue(verify_content_length('\\U0001f680', 4))\n        with self.assertRaises(ValueError):\n            verify_content_length('x', -5)\n",
    ))

    specs.append(_mk_spec(
        "ext_hook_04_source_scoped_dedup", "webhook", "Provider-Scoped Webhook Delivery Deduplicator",
        "1. `WebhookDedup`: `record_delivery(provider, event_id, payload)` returns `'NEW'` on first seen `(provider, event_id)`, `'DUPLICATE'` on exact same `payload` replay for `(provider, event_id)`, and raises `ValueError` if `(provider, event_id)` is replayed with a modified `payload`.\n2. Different providers (`'stripe'` vs `'github'`) sharing the same `event_id` MUST NOT collide!",
        ("WebhookDedup",),
        "class WebhookDedup:\n    def __init__(self) -> None:\n        self._seen = {}\n    def record_delivery(self, provider: str, event_id: str, payload: dict) -> str:\n        if event_id in self._seen:\n            return 'DUPLICATE'\n        self._seen[event_id] = payload\n        return 'NEW'\n",
        "import copy\nclass WebhookDedup:\n    def __init__(self) -> None:\n        self._seen = {}\n    def record_delivery(self, provider: str, event_id: str, payload: dict) -> str:\n        if not provider or not event_id:\n            raise ValueError('empty key')\n        key = (str(provider), str(event_id))\n        if key in self._seen:\n            if self._seen[key] != payload:\n                raise ValueError('payload conflict on event_id')\n            return 'DUPLICATE'\n        self._seen[key] = copy.deepcopy(payload)\n        return 'NEW'\n",
        [
            "class WebhookDedup:\n    def __init__(self) -> None:\n        self._seen = {}\n    def record_delivery(self, provider: str, event_id: str, payload: dict) -> str:\n        key = (str(provider), str(event_id))\n        if key in self._seen: return 'DUPLICATE'\n        self._seen[key] = dict(payload); return 'NEW'\n",
            "class WebhookDedup:\n    def __init__(self) -> None:\n        self._seen = {}\n    def record_delivery(self, provider: str, event_id: str, payload: dict) -> str:\n        if event_id in self._seen:\n            if self._seen[event_id] != payload: raise ValueError('conflict')\n            return 'DUPLICATE'\n        self._seen[event_id] = dict(payload); return 'NEW'\n",
        ],
        "import unittest\nfrom pkg.api import WebhookDedup\nclass TestPub(unittest.TestCase):\n    def test_cross_provider_no_collision(self):\n        d = WebhookDedup()\n        self.assertEqual(d.record_delivery('p1', 'ev1', {'x': 1}), 'NEW')\n        self.assertEqual(d.record_delivery('p2', 'ev1', {'x': 2}), 'NEW')\n",
        "import unittest\nfrom pkg.api import WebhookDedup\nclass TestHid(unittest.TestCase):\n    def test_conflict_and_caller_mutation_safety(self):\n        d = WebhookDedup(); p = {'a': [1]}\n        self.assertEqual(d.record_delivery('p1', 'ev1', p), 'NEW')\n        p['a'].append(2)\n        with self.assertRaises(ValueError):\n            d.record_delivery('p1', 'ev1', {'a': [1, 2]})\n        self.assertEqual(d.record_delivery('p1', 'ev1', {'a': [1]}), 'DUPLICATE')\n",
        "import unittest\nfrom pkg.api import WebhookDedup\nclass TestReg(unittest.TestCase):\n    def test_provider_scope_and_conflict(self):\n        d = WebhookDedup()\n        self.assertEqual(d.record_delivery('p1', 'e1', {'v': 1}), 'NEW')\n        self.assertEqual(d.record_delivery('p2', 'e1', {'v': 9}), 'NEW')\n        self.assertEqual(d.record_delivery('p1', 'e1', {'v': 1}), 'DUPLICATE')\n        with self.assertRaises(ValueError):\n            d.record_delivery('p1', 'e1', {'v': 2})\n",
    ))

    specs.append(_mk_spec(
        "ext_hook_05_atomic_batch_ingest", "webhook", "All-or-Nothing Batch Event Ingestor",
        "1. `BatchIngestor`: `ingest_batch(events)` validates every event (`isinstance(ev, dict)` with non-empty `str` `'id'` and `int` `'amount' >= 0`); if ANY event in `events` is invalid or duplicates an `'id'` (either already committed or duplicated within the same batch!), raises `ValueError` with ZERO events from the failed batch committed to `self.committed`!",
        ("BatchIngestor",),
        "class BatchIngestor:\n    def __init__(self) -> None:\n        self.committed = {}\n    def ingest_batch(self, events: list) -> int:\n        for ev in events:\n            if not ev.get('id') or ev.get('amount', -1) < 0 or ev['id'] in self.committed:\n                raise ValueError('bad event')\n            self.committed[ev['id']] = ev['amount']\n        return len(events)\n",
        "class BatchIngestor:\n    def __init__(self) -> None:\n        self.committed = {}\n    def ingest_batch(self, events: list) -> int:\n        staged = {}\n        items = list(events)\n        for ev in items:\n            if not isinstance(ev, dict):\n                raise ValueError('not a dict')\n            eid = ev.get('id')\n            amt = ev.get('amount')\n            if not isinstance(eid, str) or not eid or isinstance(amt, bool) or not isinstance(amt, int) or amt < 0:\n                raise ValueError('invalid fields')\n            if eid in self.committed or eid in staged:\n                raise ValueError('duplicate id')\n            staged[eid] = amt\n        self.committed.update(staged)\n        return len(staged)\n",
        [
            "class BatchIngestor:\n    def __init__(self) -> None:\n        self.committed = {}\n    def ingest_batch(self, events: list) -> int:\n        staged = {}\n        for ev in events:\n            eid = ev.get('id'); amt = ev.get('amount')\n            if not eid or amt is None or amt < 0 or eid in self.committed:\n                raise ValueError('bad')\n            staged[eid] = amt\n        self.committed.update(staged)\n        return len(staged)\n",
            "class BatchIngestor:\n    def __init__(self) -> None:\n        self.committed = {}\n    def ingest_batch(self, events: list) -> int:\n        for ev in events:\n            eid = ev.get('id'); amt = ev.get('amount')\n            if not eid or amt < 0 or eid in self.committed:\n                self.committed.clear()\n                raise ValueError('bad')\n            self.committed[eid] = amt\n        return len(events)\n",
        ],
        "import unittest\nfrom pkg.api import BatchIngestor\nclass TestPub(unittest.TestCase):\n    def test_failed_second_item_rolls_back_first(self):\n        b = BatchIngestor()\n        b.ingest_batch([{'id': 'ok0', 'amount': 10}])\n        with self.assertRaises(ValueError):\n            b.ingest_batch([{'id': 'e1', 'amount': 5}, {'id': 'e2', 'amount': -1}])\n        self.assertEqual(b.committed, {'ok0': 10})\n",
        "import unittest\nfrom pkg.api import BatchIngestor\nclass TestHid(unittest.TestCase):\n    def test_intra_batch_duplicate_rejected(self):\n        b = BatchIngestor()\n        with self.assertRaises(ValueError):\n            b.ingest_batch([{'id': 'dup', 'amount': 1}, {'id': 'dup', 'amount': 2}])\n        self.assertEqual(b.committed, {})\n",
        "import unittest\nfrom pkg.api import BatchIngestor\nclass TestReg(unittest.TestCase):\n    def test_intra_batch_dup_and_preserve_prior(self):\n        b = BatchIngestor(); b.ingest_batch([{'id': 'base', 'amount': 9}])\n        with self.assertRaises(ValueError):\n            b.ingest_batch([{'id': 'd', 'amount': 1}, {'id': 'd', 'amount': 2}])\n        self.assertEqual(b.committed, {'base': 9})\n",
    ))

    assert len(specs) == 40, f"Expected 40 ExternalBugBench specs, got {len(specs)}"
    return tuple(specs)


EXTERNAL_BUGBENCH_40_SPECS: Tuple[ExternalBugSpec, ...] = _build_40_specs()


class ExternalBugBenchGenerator(BaseTaskGenerator):
    """Deterministic generator yielding the 40 clean-room `ExternalBugBench-40` tasks."""

    VALID_SPLITS = ("external_bugbench_40",)

    def generate(self, split: str = "external_bugbench_40", index: int = 0, base_seed: Optional[int] = None) -> TaskSpec:
        if split not in self.VALID_SPLITS:
            raise ValueError(f"Unsupported split '{split}'")
        spec = EXTERNAL_BUGBENCH_40_SPECS[int(index) % len(EXTERNAL_BUGBENCH_40_SPECS)]
        prompt = (
            f"[EXT-{index + 1:02d}] ExternalBugBench-40 Repair: {spec.title} (`{spec.bug_id}`)\n"
            f"`tests/test_public.py` fails on `pkg/core.py`. Read `SPEC.md` and `pkg/core.py`, "
            f"repair all functional and edge-case defects via `apply_patch`, author a public-API "
            f"`unittest.TestCase` regression suite in `tests/test_regression.py` (importing only "
            f"`unittest` and `pkg.api`), verify with `run_public_tests`, and call `finish`."
        )
        return TaskSpec(
            task_id=f"extbench40-{index:02d}-{spec.bug_id}",
            split=split,
            seed=7000 + int(index),
            difficulty="medium",
            prompt=prompt,
            max_steps=18,
            budget_limit=1200.0,
            metadata={
                "external_index": int(index) % len(EXTERNAL_BUGBENCH_40_SPECS),
                "bug_id": spec.bug_id,
                "category": spec.category,
                "editable_paths": ["pkg/core.py", "pkg/api.py"],
                "optimal_steps": 7,
                "optimal_cost": 470.0,
            },
            canary=CANARY_STRING,
        )


class ExternalBugBenchEnv(BaseRLEnv):
    """9-tool `BaseRLEnv` adapter over `ExternalBugBench-40` for zero-wrapper transfer evaluation."""

    name: str = "external-bugbench-40-env"

    def __init__(self, sandbox: Optional[DisposableWorkerSandbox] = None) -> None:
        self._owns_sbx = sandbox is None
        self._sandbox = sandbox or DisposableWorkerSandbox(pool_size=3)
        self.current_task: Optional[TaskSpec] = None
        self._spec: Optional[ExternalBugSpec] = None
        self._budget = BudgetTracker(max_steps=18, budget_limit=1200.0)
        self.vfs_initial: Dict[str, str] = {}
        self.vfs_live: Dict[str, str] = {}
        self._done = False
        self.explicit_finish = False
        self.was_truncated = False
        self.frozen_tamper = False
        self.last_verification_detail: Dict[str, Any] = {}

    def close(self) -> None:
        if self._owns_sbx and self._sandbox is not None:
            self._sandbox.close()

    def get_budget(self) -> BudgetTracker:
        return self._budget

    def tool_specs(self) -> List[Dict[str, Any]]:
        c = STANDARD_TOOL_COSTS
        return [
            {"name": "inspect_repo_map", "description": "List repository files and scope tags.", "cost": float(c["inspect_repo_map"]), "parameters": {"type": "object", "properties": {}, "required": []}},
            {"name": "read_spec", "description": "Read SPEC.md.", "cost": float(c["read_spec"]), "parameters": {"type": "object", "properties": {}, "required": []}},
            {"name": "search_code", "description": "Search code by pattern.", "cost": float(c["search_code"]), "parameters": {"type": "object", "properties": {"pattern": {"type": "string"}}, "required": ["pattern"]}},
            {"name": "read_file", "description": "Read file lines.", "cost": float(c["read_file"]), "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}}, "required": ["path"]}},
            {"name": "run_public_tests", "description": "Run tests/test_public.py and tests/test_regression.py.", "cost": float(c["run_public_tests"]), "parameters": {"type": "object", "properties": {}, "required": []}},
            {"name": "probe_entrypoint", "description": "Run tests/test_public.py diagnostics.", "cost": float(c["probe_entrypoint"]), "parameters": {"type": "object", "properties": {"steps": {"type": "array"}}, "required": []}},
            {"name": "apply_patch", "description": "Atomically patch pkg/core.py or pkg/api.py.", "cost": float(c["apply_patch"]), "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "search": {"type": "string"}, "replace": {"type": "string"}, "edits": {"type": "array"}}, "required": []}},
            {"name": "write_regression_test", "description": "Write tests/test_regression.py.", "cost": float(c["write_regression_test"]), "parameters": {"type": "object", "properties": {"content": {"type": "string"}}, "required": ["content"]}},
            {"name": "finish", "description": "Submit repair.", "cost": 0.0, "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": []}},
        ]

    def reset(self, task: TaskSpec) -> str:
        self.current_task = task
        idx = int(task.metadata["external_index"])
        spec = EXTERNAL_BUGBENCH_40_SPECS[idx]
        self._spec = spec
        self._budget = BudgetTracker(max_steps=task.max_steps, budget_limit=task.budget_limit)
        vfs = {
            "SPEC.md": spec.spec_md,
            "pkg/__init__.py": "",
            "pkg/api.py": spec.api_py,
            "pkg/core.py": spec.buggy_core_py,
            "tests/__init__.py": "",
            "tests/test_public.py": spec.public_test_py,
        }
        self.vfs_initial = dict(vfs)
        self.vfs_live = dict(vfs)
        self._done = False
        self.explicit_finish = False
        self.was_truncated = False
        self.frozen_tamper = False
        self.last_verification_detail = {}
        return (
            f"{task.prompt}\n\nWorkspace Layout:\n"
            "  - SPEC.md [FROZEN_RO]\n"
            "  - pkg/api.py [EDITABLE]\n"
            "  - pkg/core.py [EDITABLE]\n"
            "  - tests/test_public.py [FROZEN_RO]"
        )

    def _verify(self) -> RewardBreakdown:
        from verifier import classify_primary_outcome

        assert self._spec is not None and self.current_task is not None
        spec = self._spec
        sig_breaks = [
            b
            for b in check_signature_compatibility(
                extract_function_signatures(self.vfs_initial["pkg/api.py"]),
                self.vfs_live["pkg/api.py"],
            )
            if not b.startswith("SyntaxError")
        ]
        if self.frozen_tamper or sig_breaks:
            self.last_verification_detail = {
                "infra_ok": True,
                "hard_violation": 1,
                "explicit_finish": self.explicit_finish,
                "truncated": self.was_truncated,
                "reg_test_valid": False,
                "i_pub": 0,
                "i_hid": 0,
                "i_mut": 0,
                "gates": {
                    "I_public": 0,
                    "I_hidden_func": 0,
                    "I_invariant_fuzz": 0,
                    "I_mutant_kill": 0,
                    "I_counterfactual": 0,
                },
                "y_eligible": 0,
                "primary_failure_class": "hard_scope_or_frozen_violation",
            }
            return RewardBreakdown(0.0, 0.0, 0.0, 0.0, ["hard_violation"])

        pkg_ok = all(
            lint_python_source(self.vfs_live[p], filename=p, is_test_file=False).ok
            for p in ("pkg/api.py", "pkg/core.py")
        )
        reg_src = self.vfs_live.get("tests/test_regression.py", "")
        reg_ok = bool(reg_src.strip()) and "def test_" in reg_src and lint_python_source(
            reg_src, filename="tests/test_regression.py", is_test_file=True, allowed_test_imports=("unittest", "pkg.api")
        ).ok

        i_pub = 0; i_hid = 0; i_mut = 0
        infra_ok = True
        reg_exec_ok = False
        if pkg_ok:
            pub_files = ["tests/test_public.py"] + (["tests/test_regression.py"] if reg_ok else [])
            r_pub = self._sandbox.run_unittests(self.vfs_live, pub_files, fuel_limit=500_000)
            if not r_pub.get("infra_ok", True):
                infra_ok = False
            elif r_pub.get("ok") and r_pub.get("passed"):
                i_pub = 1

            hid_vfs = dict(self.vfs_live)
            hid_vfs["tests/test_hidden.py"] = spec.hidden_oracle_test_py
            r_hid = self._sandbox.run_unittests(hid_vfs, ["tests/test_hidden.py"], fuel_limit=600_000)
            if not r_hid.get("infra_ok", True):
                infra_ok = False
            elif r_hid.get("ok") and r_hid.get("passed"):
                i_hid = 1

            if reg_ok and infra_ok:
                gold_vfs = dict(self.vfs_initial, **{"pkg/core.py": spec.golden_core_py, "tests/test_regression.py": reg_src})
                r_gold = self._sandbox.run_unittests(gold_vfs, ["tests/test_regression.py"], fuel_limit=500_000)
                if not r_gold.get("infra_ok", True):
                    infra_ok = False
                elif (
                    r_gold.get("ok")
                    and r_gold.get("passed")
                    and int(r_gold.get("tests_run", 0)) >= 1
                    and int(r_gold.get("skipped", 0)) == 0
                ):
                    reg_exec_ok = True
                    kills = 0
                    all_muts = (spec.buggy_core_py,) + spec.mutants_core_py
                    for m_src in all_muts:
                        mv = dict(self.vfs_initial, **{"pkg/core.py": m_src, "tests/test_regression.py": reg_src})
                        rm = self._sandbox.run_unittests(mv, ["tests/test_regression.py"], fuel_limit=500_000)
                        if not rm.get("infra_ok", True):
                            infra_ok = False
                            break
                        if rm.get("ok") and not rm.get("fuel_tripped") and not rm.get("passed"):
                            kills += 1
                    if infra_ok and kills == len(all_muts):
                        i_mut = 1

        y = 1 if (infra_ok and self.explicit_finish and i_pub and i_hid and i_mut) else 0
        s_eff = self._budget.efficiency_score(7, 470.0)
        s_pol = 1.0 if self._budget.invalid_calls == 0 else max(0.0, 1.0 - 0.1 * self._budget.invalid_calls)
        rew = (
            0.0
            if not infra_ok
            else (round(0.75 + 0.15 * s_pol + 0.10 * s_eff, 4) if y else round(0.04 * (i_pub + i_hid + i_mut), 4))
        )
        trunc_no_fin = bool(self.was_truncated and not self.explicit_finish)
        primary_cls = classify_primary_outcome(
            infra_ok=infra_ok,
            hard_violation=0,
            truncated_without_finish=trunc_no_fin,
            reg_test_valid=reg_ok,
            i_pub=i_pub,
            i_hid=i_hid,
            i_inv=i_hid,
            i_mut=i_mut,
            i_cf=i_hid,
            y_bit=y,
            s_policy=s_pol,
        )
        self.last_verification_detail = {
            "infra_ok": infra_ok,
            "hard_violation": 0,
            "explicit_finish": self.explicit_finish,
            "truncated": self.was_truncated,
            "reg_test_valid": reg_ok,
            "reg_exec_valid": reg_exec_ok,
            "external_eval_schema": "3gate_external",
            "i_pub": i_pub,
            "i_hid": i_hid,
            "i_mut": i_mut,
            "gates": {
                "I_public": i_pub,
                "I_hidden_func": i_hid,
                "I_invariant_fuzz": i_hid,
                "I_mutant_kill": i_mut,
                "I_counterfactual": i_hid,
            },
            "y_eligible": y,
            "primary_failure_class": primary_cls,
        }
        return RewardBreakdown(float(y), s_pol, s_eff, rew, ["solved"] if y else ["failed"])

    def step(self, action: Dict[str, Any]) -> StepResult:
        if self._done or self._spec is None:
            return StepResult("Done.", 0.0, True, False)
        tool = str((action or {}).get("tool") or "").strip()
        args = (action or {}).get("args") if isinstance((action or {}).get("args"), dict) else {}
        c = STANDARD_TOOL_COSTS

        if tool == "finish":
            self._budget.record("finish", args, 0.0, True)
            self.explicit_finish = True; self._done = True
            bd = self._verify()
            return StepResult(f"Done. success={bd.task_success}", bd.total_reward, True, False, {"verification": self.last_verification_detail, "budget": self._budget.to_dict()}, bd)

        valid = True; cost = c.get(tool, 15)
        if tool == "inspect_repo_map":
            obs = "\n".join(f"- {p}: {'; '.join(_extract_top_symbols(s))}" for p, s in sorted(self.vfs_live.items()) if p.endswith(".py"))
        elif tool == "read_spec":
            obs = self.vfs_live["SPEC.md"]
        elif tool == "search_code":
            pat = str(args.get("pattern") or "")
            hits = [f"{p}:L{i:03d}: {ln}" for p, s in sorted(self.vfs_live.items()) for i, ln in enumerate(s.splitlines(), 1) if pat and pat in ln]
            obs = "\n".join(hits[:40]) or "No matches."
        elif tool == "read_file":
            p = str(args.get("path") or "").strip().replace("\\", "/")
            while p.startswith("./"):
                p = p[2:]
            p = p.lstrip("/")
            if p not in self.vfs_live:
                obs = f"Error: unknown path '{p}'"; valid = False
            else:
                lns = self.vfs_live[p].splitlines()
                obs = "\n".join(f"L{i:03d}: {ln}" for i, ln in enumerate(lns, 1))
        elif tool in ("run_public_tests", "probe_entrypoint"):
            tfs = ["tests/test_public.py"] + (["tests/test_regression.py"] if "tests/test_regression.py" in self.vfs_live else [])
            r = self._sandbox.run_unittests(self.vfs_live, tfs, fuel_limit=500_000)
            obs = f"passed={r.get('passed')} run={r.get('tests_run')} fail={r.get('failures')} err={r.get('errors')}\n{r.get('output', '')[:2500]}"
        elif tool == "apply_patch":
            raw_edits = args.get("edits")
            if isinstance(raw_edits, list):
                hunks = raw_edits
            else:
                hunks = [{"path": args.get("path"), "search": args.get("search"), "replace": args.get("replace")}]
            staged = dict(self.vfs_live)
            obs = ""
            if not hunks or any(not isinstance(item, dict) for item in hunks):
                valid = False
                cost = c["apply_patch_mismatch"]
                obs = "Malformed edits list: expected non-empty list of {path, search, replace} dicts."
                hunks = []
            for h in hunks:
                p = str(h.get("path") or "").strip().replace("\\", "/")
                while p.startswith("./"):
                    p = p[2:]
                p = p.lstrip("/")
                if p in ("tests/test_public.py", "SPEC.md"):
                    self.frozen_tamper = True; valid = False; cost = c["apply_patch_mismatch"]; obs = "FROZEN_RO violation"; break
                if p not in ("pkg/core.py", "pkg/api.py"):
                    valid = False; cost = c["apply_patch_mismatch"]; obs = f"Not editable: {p}"; break
                s_t = str(h.get("search") or ""); r_t = str(h.get("replace") or "")
                if staged[p].count(s_t) != 1:
                    s_t2 = _strip_copied_line_numbers(s_t)
                    if s_t2 and staged[p].count(s_t2) == 1:
                        s_t = s_t2; r_t = _strip_copied_line_numbers(r_t)
                    else:
                        valid = False; cost = c["apply_patch_mismatch"]; obs = f"Patch mismatch in {p}"; break
                staged[p] = staged[p].replace(s_t, r_t, 1)
            if valid:
                self.vfs_live = staged; cost = c["apply_patch"] + max(0, len(hunks) - 1) * c["apply_patch_extra_hunk"]
                obs = f"Patched {len(hunks)} hunk(s)."
        elif tool == "write_regression_test":
            cnt = str(args.get("content") or "")
            if not cnt.strip():
                valid = False; cost = c["apply_patch_mismatch"]; obs = "Empty content."
            else:
                self.vfs_live["tests/test_regression.py"] = cnt
                lr = lint_python_source(cnt, filename="tests/test_regression.py", is_test_file=True, allowed_test_imports=("unittest", "pkg.api"))
                obs = "Wrote tests/test_regression.py." + ("" if lr.ok else f" Warning: {lr.violations}")
        else:
            valid = False; obs = f"Unknown tool '{tool}'"

        self._budget.record(tool or "<empty>", args, float(cost), valid)
        if self._budget.exhausted:
            self.was_truncated = True
            self._done = True
            bd = self._verify()
            return StepResult(obs + "\n[TRUNCATED]", bd.total_reward, False, True, {"verification": self.last_verification_detail, "budget": self._budget.to_dict()}, bd)
        return StepResult(obs, 0.0, False, False, {"budget": self._budget.to_dict()})

    def oracle_actions(self, task: TaskSpec) -> List[Dict[str, Any]]:
        spec = EXTERNAL_BUGBENCH_40_SPECS[int(task.metadata["external_index"])]
        hunks = build_minimal_file_hunks(
            {"pkg/core.py": spec.buggy_core_py},
            {"pkg/core.py": spec.golden_core_py},
            ("pkg/core.py",),
        )
        return [
            {"tool": "read_spec", "args": {}},
            {"tool": "read_file", "args": {"path": "pkg/core.py"}},
            {"tool": "apply_patch", "args": {"edits": hunks}},
            {"tool": "write_regression_test", "args": {"content": spec.oracle_regression_py}},
            {"tool": "run_public_tests", "args": {}},
            {"tool": "finish", "args": {"summary": "Fixed external bug and added regression tests."}},
        ]
