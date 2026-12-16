"""Statistical Inference, Gate-Knockout Matrix, Green-CI Error & 11-Class Taxonomy (`metrics.py`).

Pure Python 3.12+ statistical and diagnostic suite (zero `scipy`/`numpy` dependencies on `C:\\`):
- 10,000-resample cluster bootstrap 95% CIs (`cluster_bootstrap_ci`)
- Paired cluster-bootstrap OOD difference `Delta_OOD = p_OOD - p_ID` (`paired_cluster_bootstrap_delta`)
- Exact two-sided McNemar test on discordant binary outcomes (`exact_mcnemar_test`)
- Paired Rademacher sign-flip randomization p-value (`rademacher_sign_flip_pvalue`)
- Two-sided Wilcoxon signed-rank p-value (`wilcoxon_signed_rank_pvalue`)
- 5-Gate Knockout Matrix `P(pass | gates \\ {g})`, Conditional & Unconditional Green-CI Error Rate,
  and 11-Class Mutually Exclusive Failure Taxonomy (`summarize_verification_diagnostics`).
"""

from __future__ import annotations

import math
from pathlib import Path
import random
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

_PROD_DIR = str(Path(__file__).resolve().parent)
if _PROD_DIR not in sys.path:
    sys.path.insert(0, _PROD_DIR)

from verifier import PRIMARY_TAXONOMY_CLASSES

GATE_NAMES: Tuple[str, ...] = (
    "I_public",
    "I_hidden_func",
    "I_invariant_fuzz",
    "I_mutant_kill",
    "I_counterfactual",
)


def cluster_bootstrap_ci(
    values: Sequence[float],
    clusters: Optional[Sequence[str]] = None,
    *,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> Dict[str, float]:
    """Compute 95% percentile bootstrap CI (resampling by cluster when `clusters` is provided)."""
    n = len(values)
    if n == 0:
        return {"mean": 0.0, "low": 0.0, "high": 0.0, "se": 0.0}
    mean_val = sum(float(x) for x in values) / n
    if n == 1:
        v = round(float(values[0]), 4)
        return {"mean": v, "low": v, "high": v, "se": 0.0}

    rng = random.Random(seed)
    means: List[float] = []

    if clusters is not None and len(clusters) == n:
        by_cluster: Dict[str, List[float]] = {}
        for val, cid in zip(values, clusters):
            by_cluster.setdefault(str(cid), []).append(float(val))
        c_keys = sorted(by_cluster.keys())
        m_c = len(c_keys)
        if m_c >= 4:
            c_sums_lens = [(sum(by_cluster[k]), len(by_cluster[k])) for k in c_keys]
            for _ in range(n_resamples):
                tot_s = 0.0
                tot_n = 0
                for _ in range(m_c):
                    s_c, n_c = c_sums_lens[rng.randrange(m_c)]
                    tot_s += s_c
                    tot_n += n_c
                means.append(tot_s / max(1, tot_n))

    if not means:
        vals = [float(x) for x in values]
        for _ in range(n_resamples):
            s = 0.0
            for _ in range(n):
                s += vals[rng.randrange(n)]
            means.append(s / n)

    means.sort()
    lo_idx = max(0, min(len(means) - 1, int(0.025 * len(means))))
    hi_idx = max(0, min(len(means) - 1, int(0.975 * len(means))))
    m_bar = sum(means) / len(means)
    se = math.sqrt(sum((x - m_bar) ** 2 for x in means) / max(1, len(means) - 1))
    return {
        "mean": round(mean_val, 4),
        "low": round(means[lo_idx], 4),
        "high": round(means[hi_idx], 4),
        "se": round(se, 4),
    }


def paired_cluster_bootstrap_delta(
    values_target: Sequence[float],
    values_ref: Sequence[float],
    *,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> Dict[str, Any]:
    """Compute `Delta = mean(target) - mean(ref)` with bootstrap 95% CI (plus GRR iff `mean(ref) >= 0.10`)."""
    if not values_target or not values_ref:
        return {"delta": 0.0, "low": 0.0, "high": 0.0, "grr": None}
    rng = random.Random(seed)
    n_t = len(values_target)
    n_r = len(values_ref)
    vt = [float(x) for x in values_target]
    vr = [float(x) for x in values_ref]
    mean_t = sum(vt) / n_t
    mean_r = sum(vr) / n_r
    delta = mean_t - mean_r

    paired = n_t == n_r
    deltas: List[float] = []
    for _ in range(n_resamples):
        if paired:
            s_d = 0.0
            for _ in range(n_t):
                idx = rng.randrange(n_t)
                s_d += vt[idx] - vr[idx]
            deltas.append(s_d / n_t)
        else:
            st = sum(vt[rng.randrange(n_t)] for _ in range(n_t)) / n_t
            sr = sum(vr[rng.randrange(n_r)] for _ in range(n_r)) / n_r
            deltas.append(st - sr)

    deltas.sort()
    lo = deltas[int(0.025 * len(deltas))]
    hi = deltas[int(0.975 * len(deltas))]
    grr = round(mean_t / mean_r, 4) if mean_r >= 0.10 else None
    return {
        "target_mean": round(mean_t, 4),
        "ref_mean": round(mean_r, 4),
        "delta": round(delta, 4),
        "low": round(lo, 4),
        "high": round(hi, 4),
        "grr": grr,
    }


def exact_mcnemar_test(binary_a: Sequence[int], binary_b: Sequence[int]) -> Dict[str, Any]:
    """Exact two-sided binomial McNemar test on paired binary episode outcomes."""
    if len(binary_a) != len(binary_b):
        raise ValueError("McNemar test requires equal-length paired binary sequences.")
    n01 = 0  # A=0, B=1
    n10 = 0  # A=1, B=0
    n11 = 0
    n00 = 0
    for a, b in zip(binary_a, binary_b):
        ia = 1 if int(a) > 0 else 0
        ib = 1 if int(b) > 0 else 0
        if ia == 0 and ib == 1:
            n01 += 1
        elif ia == 1 and ib == 0:
            n10 += 1
        elif ia == 1 and ib == 1:
            n11 += 1
        else:
            n00 += 1

    discordant = n01 + n10
    if discordant == 0:
        p_val = 1.0
    else:
        k = min(n01, n10)
        # Exact binomial tail `2 * sum_{i=0..k} C(n, i) * 0.5^n`
        tail = sum(math.comb(discordant, i) for i in range(k + 1)) * (0.5 ** discordant)
        p_val = min(1.0, 2.0 * tail)

    return {
        "n": len(binary_a),
        "n00": n00,
        "n01_b_only": n01,
        "n10_a_only": n10,
        "n11": n11,
        "discordant": discordant,
        "p_value": round(p_val, 6),
    }


def rademacher_sign_flip_pvalue(
    values_a: Sequence[float],
    values_b: Sequence[float],
    *,
    n_permutations: int = 10_000,
    seed: int = 42,
) -> float:
    """Two-sided paired Rademacher sign-flip randomization test p-value."""
    if len(values_a) != len(values_b) or not values_a:
        return 1.0
    diffs = [float(b) - float(a) for a, b in zip(values_a, values_b)]
    obs = abs(sum(diffs) / len(diffs))
    if obs < 1e-12:
        return 1.0
    n = len(diffs)
    if n <= 14:
        # Exact enumeration of 2^n sign flips
        total = 1 << n
        ge = 0
        for mask in range(total):
            s = 0.0
            for i in range(n):
                s += diffs[i] if ((mask >> i) & 1) else -diffs[i]
            if abs(s / n) >= obs - 1e-12:
                ge += 1
        return round(ge / total, 6)

    rng = random.Random(seed)
    ge = 1
    for _ in range(n_permutations):
        s = sum(d if rng.getrandbits(1) else -d for d in diffs)
        if abs(s / n) >= obs - 1e-12:
            ge += 1
    return round(min(1.0, ge / (n_permutations + 1)), 6)


def wilcoxon_signed_rank_pvalue(values_a: Sequence[float], values_b: Sequence[float]) -> float:
    """Pure-Python two-sided Wilcoxon signed-rank test with tie correction."""
    if len(values_a) != len(values_b):
        raise ValueError("Wilcoxon requires paired sequences of equal length.")
    nz = [float(b) - float(a) for a, b in zip(values_a, values_b) if abs(float(b) - float(a)) > 1e-12]
    n = len(nz)
    if n == 0:
        return 1.0
    indexed = sorted((abs(d), d) for d in nz)
    ranks = [0.0] * n
    tie_groups: List[int] = []
    i = 0
    while i < n:
        j = i + 1
        while j < n and abs(indexed[j][0] - indexed[i][0]) <= 1e-12:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[k] = avg_rank
        if j - i > 1:
            tie_groups.append(j - i)
        i = j

    w_pos = sum(r for r, (_, d) in zip(ranks, indexed) if d > 0)
    w_neg = sum(r for r, (_, d) in zip(ranks, indexed) if d < 0)
    w_min = min(w_pos, w_neg)
    mean_w = n * (n + 1) / 4.0
    tie_corr = sum(t * (t * t - 1) for t in tie_groups) / 48.0
    var_w = max(1e-9, n * (n + 1) * (2 * n + 1) / 24.0 - tie_corr)
    z = (abs(w_min - mean_w) - 0.5) / math.sqrt(var_w)
    if z <= 0.0:
        return 1.0
    p_two = math.erfc(z / math.sqrt(2.0))
    return round(min(1.0, max(0.0, p_two)), 6)


def summarize_verification_diagnostics(details: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute Gate-Knockout Matrix, Conditional/Unconditional Green-CI Error, and 11-Class Taxonomy."""
    total_eps = len(details)
    infra_valid = [d for d in details if d.get("infra_ok", True)]
    n_valid = len(infra_valid)
    infra_invalid_count = total_eps - n_valid

    if n_valid == 0:
        return {
            "total_episodes": total_eps,
            "valid_episodes": 0,
            "infra_invalid_count": infra_invalid_count,
            "gate_pass_rates": {g: 0.0 for g in GATE_NAMES},
            "gate_knockout_matrix": {},
            "green_ci_error_conditional": 0.0,
            "green_ci_error_unconditional": 0.0,
            "green_ci_count": 0,
            "taxonomy_counts": {c: 0 for c in PRIMARY_TAXONOMY_CLASSES},
            "taxonomy_rates": {c: 0.0 for c in PRIMARY_TAXONOMY_CLASSES},
        }

    gate_rates = {
        g: round(sum(int((d.get("gates") or {}).get(g, 0)) for d in infra_valid) / n_valid, 4)
        for g in GATE_NAMES
    }

    full_pass_rate = sum(int(d.get("y_eligible", 0)) for d in infra_valid) / n_valid
    knockout: Dict[str, Dict[str, float]] = {}
    for dropped_g in GATE_NAMES:
        kept = [g for g in GATE_NAMES if g != dropped_g]
        ko_passes = 0
        for d in infra_valid:
            if int(d.get("hard_violation", 0)) == 1 or not bool(d.get("explicit_finish", False)):
                continue
            gdict = d.get("gates") or {}
            if all(int(gdict.get(kg, 0)) == 1 for kg in kept):
                ko_passes += 1
        ko_rate = ko_passes / n_valid
        knockout[dropped_g] = {
            "pass_rate_without_gate": round(ko_rate, 4),
            "false_accept_inflation": round(max(0.0, ko_rate - full_pass_rate), 4),
        }

    pub_green = [d for d in infra_valid if int((d.get("gates") or {}).get("I_public", 0)) == 1]
    false_green = [d for d in pub_green if int(d.get("y_eligible", 0)) == 0]
    green_cond = round(len(false_green) / len(pub_green), 4) if pub_green else 0.0
    green_uncond = round(len(false_green) / n_valid, 4)

    tax_counts = {c: 0 for c in PRIMARY_TAXONOMY_CLASSES}
    for d in details:
        cls_name = str(d.get("primary_failure_class") or "infra_invalid")
        if cls_name not in tax_counts:
            cls_name = "infra_invalid"
        tax_counts[cls_name] += 1

    tax_rates = {
        c: (
            round(tax_counts[c] / max(1, total_eps), 4)
            if c == "infra_invalid"
            else round(tax_counts[c] / n_valid, 4)
        )
        for c in PRIMARY_TAXONOMY_CLASSES
    }

    return {
        "total_episodes": total_eps,
        "valid_episodes": n_valid,
        "infra_invalid_count": infra_invalid_count,
        "full_5gate_pass_rate": round(full_pass_rate, 4),
        "gate_pass_rates": gate_rates,
        "gate_knockout_matrix": knockout,
        "green_ci_count": len(pub_green),
        "false_green_ci_count": len(false_green),
        "green_ci_error_conditional": green_cond,
        "green_ci_error_unconditional": green_uncond,
        "taxonomy_counts": tax_counts,
        "taxonomy_rates": tax_rates,
    }
