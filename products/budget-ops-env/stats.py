"""Pure-stdlib statistical utilities for BudgetOps-RL v1.0.0 evaluation & Pareto analysis.

Zero external dependencies (Python 3.12 standard library only). All functions are
100% deterministic given identical inputs and seeds.
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Sequence


def bootstrap_ci(
    values: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 42,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Compute a deterministic percentile bootstrap confidence interval for the mean."""
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    if n_resamples < 1:
        raise ValueError(f"n_resamples must be >= 1, got {n_resamples}")

    data: List[float] = []
    for v in values:
        fv = float(v)
        if not math.isfinite(fv):
            raise ValueError(f"bootstrap_ci requires finite numeric values, got {v!r}")
        data.append(fv)
    n = len(data)
    if n == 0:
        return {"mean": 0.0, "low": 0.0, "high": 0.0, "n": 0, "alpha": alpha}

    point_mean = sum(data) / n
    if n == 1 or all(v == data[0] for v in data):
        val = round(point_mean, 4)
        return {"mean": val, "low": val, "high": val, "n": n, "alpha": alpha}

    rng = random.Random(seed)
    boot_means: List[float] = []
    for _ in range(n_resamples):
        total = 0.0
        for _ in range(n):
            total += data[rng.randrange(n)]
        boot_means.append(total / n)
    boot_means.sort()

    def _percentile(sorted_vals: List[float], q: float) -> float:
        pos = q * (len(sorted_vals) - 1)
        lo = int(math.floor(pos))
        hi = int(math.ceil(pos))
        if lo == hi:
            return sorted_vals[lo]
        frac = pos - lo
        return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac

    low = _percentile(boot_means, alpha / 2.0)
    high = _percentile(boot_means, 1.0 - alpha / 2.0)
    return {
        "mean": round(point_mean, 4),
        "low": round(low, 4),
        "high": round(high, 4),
        "n": n,
        "alpha": alpha,
    }


def _coerce_strict_binary(val: Any) -> bool:
    """Validate that val is an exact binary outcome (bool, 0, 1, 0.0, or 1.0)."""
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"mcnemar_test requires finite binary values, got {val!r}")
        if fval == 0.0:
            return False
        if fval == 1.0:
            return True
    raise ValueError(f"mcnemar_test requires exact binary values (bool, 0, 1), got {val!r}")


def mcnemar_test(
    a_successes: Sequence[Any],
    b_successes: Sequence[Any],
) -> Dict[str, Any]:
    """Paired two-sided McNemar test on strict binary outcomes (exact binomial for small k, chi2 otherwise)."""
    if len(a_successes) != len(b_successes):
        raise ValueError("a_successes and b_successes must have the same length")

    n = len(a_successes)
    b_only_a = 0
    c_only_b = 0
    for a_val, b_val in zip(a_successes, b_successes):
        a_ok = _coerce_strict_binary(a_val)
        b_ok = _coerce_strict_binary(b_val)
        if a_ok and not b_ok:
            b_only_a += 1
        elif b_ok and not a_ok:
            c_only_b += 1

    k = b_only_a + c_only_b
    if k == 0:
        return {
            "n": n,
            "b_only_a": 0,
            "c_only_b": 0,
            "discordant": 0,
            "statistic": 0.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": False,
        }

    if k <= 50:
        m = min(b_only_a, c_only_b)
        tail = sum(math.comb(k, i) for i in range(0, m + 1)) * (0.5**k)
        p_val = min(1.0, 2.0 * tail)
        stat = float(m)
        method = "exact_binomial"
    else:
        # Edwards continuity-corrected chi-squared statistic with 1 df
        diff = abs(b_only_a - c_only_b)
        stat = ((max(0.0, diff - 1.0)) ** 2) / k
        p_val = math.erfc(math.sqrt(stat / 2.0))
        method = "chi2_continuity_corrected"

    return {
        "n": n,
        "b_only_a": b_only_a,
        "c_only_b": c_only_b,
        "discordant": k,
        "statistic": round(stat, 6),
        "p_value": round(min(1.0, max(0.0, p_val)), 6),
        "method": method,
        "significant_05": p_val < 0.05,
    }


def wilcoxon_signed_rank(
    x: Sequence[float],
    y: Sequence[float],
) -> Dict[str, Any]:
    """Paired two-sided Wilcoxon signed-rank test (exact for m <= 15, normal approx with tie-correction for m > 15)."""
    if len(x) != len(y):
        raise ValueError("x and y must have the same length")

    n = len(x)
    diffs: List[float] = []
    for a, b in zip(x, y):
        fa, fb = float(a), float(b)
        if not (math.isfinite(fa) and math.isfinite(fb)):
            raise ValueError(f"wilcoxon_signed_rank requires finite numeric values, got ({a!r}, {b!r})")
        diffs.append(fa - fb)
    nonzero = [d for d in diffs if abs(d) > 1e-12]
    m = len(nonzero)

    if m == 0:
        return {
            "n": n,
            "n_nonzero": 0,
            "w_plus": 0.0,
            "w_minus": 0.0,
            "statistic": 0.0,
            "z_score": 0.0,
            "p_value": 1.0,
            "method": "exact",
            "significant_05": False,
        }

    # Sort by absolute difference and assign mid-ranks for ties
    indexed = sorted(((abs(d), d) for d in nonzero), key=lambda item: item[0])
    ranks: List[tuple[float, float]] = []
    tie_sizes: List[int] = []
    i = 0
    while i < m:
        j = i + 1
        while j < m and abs(indexed[j][0] - indexed[i][0]) <= 1e-12:
            j += 1
        count = j - i
        if count > 1:
            tie_sizes.append(count)
        avg_rank = 0.5 * ((i + 1) + j)
        for k_idx in range(i, j):
            ranks.append((avg_rank, indexed[k_idx][1]))
        i = j

    w_plus = sum(r for r, d in ranks if d > 0.0)
    w_minus = sum(r for r, d in ranks if d < 0.0)
    w_stat = min(w_plus, w_minus)

    mu = m * (m + 1) / 4.0
    tie_corr = sum(t**3 - t for t in tie_sizes) / 48.0
    variance = (m * (m + 1) * (2 * m + 1) / 24.0) - tie_corr

    if variance <= 1e-12:
        z_signed = 0.0
    else:
        sd = math.sqrt(variance)
        delta = w_plus - mu
        adj = max(0.0, abs(delta) - 0.5)
        z_abs = adj / sd
        z_signed = math.copysign(z_abs, delta) if delta != 0.0 else 0.0

    if m <= 15:
        # Exact two-sided p-value over all 2^m equiprobable sign assignments via integer DP on 2*rank
        doubled_ranks = [int(round(2.0 * r)) for r, _ in ranks]
        total_2r = sum(doubled_ranks)
        w_plus_2 = int(round(2.0 * w_plus))
        obs_dev = abs(2 * w_plus_2 - total_2r)
        dp: Dict[int, int] = {0: 1}
        for r2 in doubled_ranks:
            next_dp: Dict[int, int] = {}
            for s, cnt in dp.items():
                next_dp[s] = next_dp.get(s, 0) + cnt
                next_dp[s + r2] = next_dp.get(s + r2, 0) + cnt
            dp = next_dp
        extreme = sum(cnt for s, cnt in dp.items() if abs(2 * s - total_2r) >= obs_dev)
        p_val = min(1.0, extreme / float(1 << m))
        method = "exact"
    else:
        if variance <= 1e-12:
            p_val = 1.0
        else:
            p_val = math.erfc(abs(z_signed) / math.sqrt(2.0))
        method = "normal_approx"

    return {
        "n": n,
        "n_nonzero": m,
        "w_plus": round(w_plus, 4),
        "w_minus": round(w_minus, 4),
        "statistic": round(w_stat, 4),
        "z_score": round(z_signed, 6),
        "p_value": round(min(1.0, max(0.0, p_val)), 6),
        "method": method,
        "significant_05": p_val < 0.05,
    }


def extract_pareto_frontier(
    points: Sequence[Dict[str, Any]],
    x_key: str = "avg_cost",
    y_key: str = "task_success_rate",
    minimize_x: bool = True,
) -> List[Dict[str, Any]]:
    """Return non-dominated points optimizing (x_key [min/max], y_key [max])."""
    if not points:
        return []
    for idx, pt in enumerate(points):
        xv = float(pt[x_key])
        yv = float(pt[y_key])
        if not (math.isfinite(xv) and math.isfinite(yv)):
            raise ValueError(f"extract_pareto_frontier: non-finite value at index {idx} ({x_key}={xv}, {y_key}={yv})")

    def _dominates(q: Dict[str, Any], p: Dict[str, Any]) -> bool:
        qx, qy = float(q[x_key]), float(q[y_key])
        px, py = float(p[x_key]), float(p[y_key])
        x_better_or_eq = (qx <= px) if minimize_x else (qx >= px)
        x_strict = (qx < px) if minimize_x else (qx > px)
        y_better_or_eq = qy >= py
        y_strict = qy > py
        return x_better_or_eq and y_better_or_eq and (x_strict or y_strict)

    frontier: List[Dict[str, Any]] = []
    for i, pt in enumerate(points):
        dominated = False
        for j, other in enumerate(points):
            if i == j:
                continue
            if _dominates(other, pt):
                dominated = True
                break
        if not dominated:
            frontier.append(dict(pt))

    frontier.sort(
        key=lambda pt: (
            float(pt[x_key]) if minimize_x else -float(pt[x_key]),
            -float(pt[y_key]),
        )
    )
    return frontier
