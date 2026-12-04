"""Statistics for ops decisions: A/B tests, bootstrap intervals, sample size, simple uplift reads."""
from __future__ import annotations

import numpy as np
from scipy import stats


def two_proportion_ztest(x1: int, n1: int, x2: int, n2: int) -> dict:
    """Pooled z-test for p2 - p1 with a 95% Wald interval on the difference."""
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se_pooled = np.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se_pooled
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return {"p_control": p1, "p_treatment": p2, "abs_lift": p2 - p1, "rel_lift": (p2 - p1) / p1,
            "z": z, "p_value": 2 * stats.norm.sf(abs(z)), "ci95": (p2 - p1 - 1.96 * se, p2 - p1 + 1.96 * se)}


def bootstrap_ci(a: np.ndarray, b: np.ndarray, stat=np.mean, n_boot: int = 5000, seed: int = 0) -> dict:
    """Percentile bootstrap for stat(b) - stat(a). Good for skewed metrics like order value."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    diffs = np.array([stat(rng.choice(b, len(b))) - stat(rng.choice(a, len(a))) for _ in range(n_boot)])
    return {"diff": stat(b) - stat(a), "ci95": tuple(np.percentile(diffs, [2.5, 97.5]))}


def sample_size_proportions(p_base: float, mde_rel: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Sessions per arm to detect a relative lift of mde_rel on base rate p_base (two-sided)."""
    p2 = p_base * (1 + mde_rel)
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    pbar = (p_base + p2) / 2
    n = (za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p_base * (1 - p_base) + p2 * (1 - p2))) ** 2 / (p2 - p_base) ** 2
    return int(np.ceil(n))


def promo_uplift(units: np.ndarray, promo: np.ndarray) -> dict:
    """Naive promo lift with a Welch t-test. Real reads need a baseline model (see notebook 04)."""
    units, promo = np.asarray(units, float), np.asarray(promo).astype(bool)
    t = stats.ttest_ind(units[promo], units[~promo], equal_var=False)
    return {"lift": units[promo].mean() / units[~promo].mean() - 1, "t": t.statistic, "p_value": t.pvalue}
