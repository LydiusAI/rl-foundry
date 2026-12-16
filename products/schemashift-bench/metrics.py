"""Pure Python 3.12 stdlib statistical & anti-contamination metrics for SchemaShift-Bench v1.0.0.

Implements:
- `bootstrap_ci`: deterministic 10,000-resample percentile 95% confidence interval.
- `paired_contamination_gap`: paired 1:1 `public_eval` vs `ood_isomorphic` Static-vs-Fresh Gap
  (`Delta_contam`), two-sided paired bootstrap p-value, Generalization Retention Ratio (`GRR`),
  and contamination status badge (`clean` | `mild` | `alert`).
- `mcnemar_test`: exact binomial (k <= 50) / continuity-corrected chi2 paired binary test.
- `wilcoxon_signed_rank`: exact DP (m <= 15) / tie-corrected normal approximation paired test.
- `extract_pareto_frontier`: non-dominated Accuracy-vs-Efficiency / Cost frontier points.
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Sequence

DEFAULT_BOOTSTRAP_RESAMPLES = 10_000


def _percentile_sorted(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return float(sorted_vals[0])
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


def bootstrap_ci(
    values: Sequence[float],
    n_resamples: int = DEFAULT_BOOTSTRAP_RESAMPLES,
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
    randrange = rng.randrange
    boot_means: List[float] = []
    inv_n = 1.0 / n
    for _ in range(n_resamples):
        s = 0.0
        for _ in range(n):
            s += data[randrange(n)]
        boot_means.append(s * inv_n)
    boot_means.sort()

    low = _percentile_sorted(boot_means, alpha / 2.0)
    high = _percentile_sorted(boot_means, 1.0 - alpha / 2.0)
    return {
        "mean": round(point_mean, 4),
        "low": round(low, 4),
        "high": round(high, 4),
        "n": n,
        "alpha": alpha,
    }


def classify_contamination_badge(delta_pp: float, p_value: float, alpha: float = 0.05) -> str:
    """Classify paired Static-vs-Fresh gap (`Delta_contam` in percentage points) per protocol 3.2.

    - `|Delta_contam| <= 3.0 pp` OR `p_value >= alpha` -> `"clean"` (Clean Generalization)
    - `Delta_contam in (3.0, 8.0] pp` AND `p_value < alpha` -> `"mild"` (Mild Lexical Overfitting / Drift)
    - `Delta_contam > 8.0 pp` AND `p_value < alpha` -> `"alert"` (Contamination / Memorization Alert)
    - `Delta_contam < -3.0 pp` -> `"clean"` (OOD transfer >= public_eval, zero memorization)
    """
    if abs(delta_pp) <= 3.0 + 1e-9 or p_value >= alpha:
        return "clean"
    if delta_pp <= 0.0:
        return "clean"
    if delta_pp <= 8.0 + 1e-9:
        return "mild"
    return "alert"


def paired_contamination_gap(
    public_outcomes: Sequence[float],
    ood_iso_outcomes: Sequence[float],
    n_resamples: int = DEFAULT_BOOTSTRAP_RESAMPLES,
    seed: int = 2026,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Compute paired Static-vs-Fresh Gap (`Delta_contam`), 95% bootstrap CI, p-value, and `GRR`.

    `Delta_contam = (1/N) * sum_{i=1..N} (S(public_i) - S(ood_iso_i))`.
    """
    if len(public_outcomes) != len(ood_iso_outcomes):
        raise ValueError(
            f"Paired outcomes must have equal length: got {len(public_outcomes)} vs {len(ood_iso_outcomes)}."
        )
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    if n_resamples < 1:
        raise ValueError(f"n_resamples must be >= 1, got {n_resamples}")

    n = len(public_outcomes)
    if n == 0:
        return {
            "n": 0,
            "public_mean": 0.0,
            "ood_mean": 0.0,
            "delta_mean": 0.0,
            "contam_gap_pp": 0.0,
            "ci95_low": 0.0,
            "ci95_high": 0.0,
            "ci95_pp": [0.0, 0.0],
            "p_value": 1.0,
            "grr": None,
            "contam_status": "clean",
        }

    pub_vals = [float(x) for x in public_outcomes]
    ood_vals = [float(y) for y in ood_iso_outcomes]
    for pv, ov in zip(pub_vals, ood_vals):
        if not (math.isfinite(pv) and math.isfinite(ov)):
            raise ValueError("paired_contamination_gap requires finite numeric values.")

    diffs = [p - o for p, o in zip(pub_vals, ood_vals)]
    pub_mean = sum(pub_vals) / n
    ood_mean = sum(ood_vals) / n
    delta_mean = sum(diffs) / n
    grr = round(ood_mean / pub_mean, 4) if pub_mean > 1e-9 else None

    # 1. Two-sided paired Rademacher sign-flip permutation p-value under H0: d_i ~ -d_i.
    # Exact enumeration over 2^m sign assignments when m <= 18 (matches exact McNemar on binary vectors!),
    # Monte Carlo Rademacher flips when m > 18.
    nonzero_diffs = [d for d in diffs if abs(d) > 1e-12]
    m_nz = len(nonzero_diffs)
    rng = random.Random(seed)
    if m_nz == 0:
        p_val = 1.0
    elif m_nz <= 18:
        obs_abs_sum = abs(sum(nonzero_diffs))
        total_assign = 1 << m_nz
        extreme_exact = 0
        # Gray-code / bitmask exact enumeration (< 2 ms for m <= 18)
        partial_sums = [0.0]
        for d_val in nonzero_diffs:
            partial_sums = [s + d_val for s in partial_sums] + [s - d_val for s in partial_sums]
        for s_val in partial_sums:
            if abs(s_val) >= obs_abs_sum - 1e-12:
                extreme_exact += 1
        p_val = round(min(1.0, extreme_exact / float(total_assign)), 6)
    else:
        obs_abs_sum = abs(sum(nonzero_diffs))
        getbits = rng.getrandbits
        extreme_mc = 0
        for _ in range(n_resamples):
            bits = getbits(m_nz)
            s_null = 0.0
            for d_val in nonzero_diffs:
                s_null += d_val if (bits & 1) else -d_val
                bits >>= 1
            if abs(s_null) >= obs_abs_sum - 1e-12:
                extreme_mc += 1
        p_val = round(min(1.0, (extreme_mc + 1) / float(n_resamples + 1)), 6)

    # 2. Paired empirical bootstrap 95% confidence interval for E[public - ood]
    if all(abs(d - diffs[0]) <= 1e-12 for d in diffs):
        ci_low = delta_mean
        ci_high = delta_mean
    else:
        randrange = rng.randrange
        inv_n = 1.0 / n
        boot_deltas: List[float] = []
        for _ in range(n_resamples):
            s_raw = 0.0
            for _ in range(n):
                s_raw += diffs[randrange(n)]
            boot_deltas.append(s_raw * inv_n)
        boot_deltas.sort()
        ci_low = _percentile_sorted(boot_deltas, alpha / 2.0)
        ci_high = _percentile_sorted(boot_deltas, 1.0 - alpha / 2.0)

    raw_delta_pp = delta_mean * 100.0
    delta_pp = round(raw_delta_pp, 2)
    status = classify_contamination_badge(raw_delta_pp, p_val, alpha=alpha)

    return {
        "n": n,
        "public_mean": round(pub_mean, 4),
        "ood_mean": round(ood_mean, 4),
        "delta_mean": round(delta_mean, 4),
        "contam_gap_pp": delta_pp,
        "ci95_low": round(ci_low, 4),
        "ci95_high": round(ci_high, 4),
        "ci95_pp": [round(ci_low * 100.0, 2), round(ci_high * 100.0, 2)],
        "p_value": p_val,
        "grr": grr,
        "contam_status": status,
    }


def _coerce_strict_binary(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        fval = float(val)
        if math.isfinite(fval) and fval == 0.0:
            return False
        if math.isfinite(fval) and fval == 1.0:
            return True
    raise ValueError(f"mcnemar_test requires exact binary values (bool, 0, 1), got {val!r}")


def mcnemar_test(a_successes: Sequence[Any], b_successes: Sequence[Any]) -> Dict[str, Any]:
    """Paired two-sided McNemar test on strict binary outcomes (exact binomial for k <= 50, chi2 otherwise)."""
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
        diff = abs(b_only_a - c_only_b)
        stat = ((max(0.0, diff - 1.0)) ** 2) / k
        p_val = math.erfc(math.sqrt(stat / 2.0))
        method = "chi2_continuity_corrected"

    p_rounded = round(min(1.0, max(0.0, p_val)), 6)
    return {
        "n": n,
        "b_only_a": b_only_a,
        "c_only_b": c_only_b,
        "discordant": k,
        "statistic": round(stat, 6),
        "p_value": p_rounded,
        "method": method,
        "significant_05": p_rounded < 0.05,
    }


def wilcoxon_signed_rank(x: Sequence[float], y: Sequence[float]) -> Dict[str, Any]:
    """Paired two-sided Wilcoxon signed-rank test (exact DP for m <= 15, tie-corrected normal for m > 15)."""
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

    indexed = sorted(((abs(d), d) for d in nonzero), key=lambda item: item[0])
    ranks: List[tuple[float, float]] = []
    tie_sizes: List[int] = []
    i = 0
    while i < m:
        j = i + 1
        while j < m and abs(indexed[j][0] - indexed[i][0]) <= 1e-12:
            j += 1
        cnt = j - i
        if cnt > 1:
            tie_sizes.append(cnt)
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
        z_signed = math.copysign(adj / sd, delta) if delta != 0.0 else 0.0

    if m <= 15:
        doubled_ranks = [int(round(2.0 * r)) for r, _ in ranks]
        total_2r = sum(doubled_ranks)
        w_plus_2 = int(round(2.0 * w_plus))
        obs_dev = abs(2 * w_plus_2 - total_2r)
        dp: Dict[int, int] = {0: 1}
        for r2 in doubled_ranks:
            next_dp: Dict[int, int] = {}
            for s, c_cnt in dp.items():
                next_dp[s] = next_dp.get(s, 0) + c_cnt
                next_dp[s + r2] = next_dp.get(s + r2, 0) + c_cnt
            dp = next_dp
        extreme = sum(c_cnt for s, c_cnt in dp.items() if abs(2 * s - total_2r) >= obs_dev)
        p_val = min(1.0, extreme / float(1 << m))
        method = "exact"
    else:
        p_val = 1.0 if variance <= 1e-12 else math.erfc(abs(z_signed) / math.sqrt(2.0))
        method = "normal_approx"

    p_rounded = round(min(1.0, max(0.0, p_val)), 6)
    return {
        "n": n,
        "n_nonzero": m,
        "w_plus": round(w_plus, 4),
        "w_minus": round(w_minus, 4),
        "statistic": round(w_stat, 4),
        "z_score": round(z_signed, 6),
        "p_value": p_rounded,
        "method": method,
        "significant_05": p_rounded < 0.05,
    }


def extract_pareto_frontier(
    points: Sequence[Dict[str, Any]],
    x_key: str = "efficiency_score",
    y_key: str = "task_success_rate",
    minimize_x: bool = False,
) -> List[Dict[str, Any]]:
    """Return strictly non-dominated Pareto frontier points."""
    if not points:
        return []
    for idx, pt in enumerate(points):
        xv = float(pt[x_key])
        yv = float(pt[y_key])
        if not (math.isfinite(xv) and math.isfinite(yv)):
            raise ValueError(f"Non-finite value at index {idx}: {x_key}={xv}, {y_key}={yv}")

    def _dominates(q: Dict[str, Any], p: Dict[str, Any]) -> bool:
        qx, qy = float(q[x_key]), float(q[y_key])
        px, py = float(p[x_key]), float(p[y_key])
        x_ok = (qx <= px) if minimize_x else (qx >= px)
        x_strict = (qx < px) if minimize_x else (qx > px)
        return x_ok and (qy >= py) and (x_strict or (qy > py))

    frontier: List[Dict[str, Any]] = []
    for i, pt in enumerate(points):
        if not any(i != j and _dominates(other, pt) for j, other in enumerate(points)):
            frontier.append(dict(pt))

    frontier.sort(
        key=lambda pt: (
            float(pt[x_key]) if minimize_x else -float(pt[x_key]),
            -float(pt[y_key]),
        )
    )
    return frontier
