"""Scorecards: suppliers / delivery partners, and IT asset right-sizing.

Scores are transparent weighted sums of 0-1 normalised metrics so an ops team can audit them,
rather than black-box models.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SUPPLIER_WEIGHTS = {"on_time_rate": 0.35, "in_full_rate": 0.20, "lt_mean_score": 0.15,
                    "lt_stability_score": 0.20, "quality_score": 0.10}


def _minmax(s: pd.Series, higher_is_better: bool = True) -> pd.Series:
    rng = s.max() - s.min()
    x = (s - s.min()) / rng if rng else pd.Series(1.0, index=s.index)
    return x if higher_is_better else 1 - x


def supplier_scorecard(pos: pd.DataFrame, suppliers: pd.DataFrame | None = None, weights: dict = SUPPLIER_WEIGHTS,
                       min_pos: int = 10) -> pd.DataFrame:
    """OTIF, lead-time level and variability, and quality rolled into a 0-100 score and a tier."""
    g = pos.groupby("supplier_id")
    df = pd.DataFrame({
        "pos": g.size(),
        "on_time_rate": g.on_time.mean(),
        "in_full_rate": g.in_full.mean(),
        "lt_mean": g.lead_time_days.mean(),
        "lt_cv": g.lead_time_days.std() / g.lead_time_days.mean(),
        "reject_rate": g.quality_rejects.sum() / g.received_qty.sum(),
    })
    df = df[df.pos >= min_pos].copy()
    df["otif_rate"] = g.apply(lambda x: (x.on_time & x.in_full).mean(), include_groups=False).reindex(df.index)
    # Normalise lead time within origin (domestic vs import) so imports aren't penalised for the ocean.
    if suppliers is not None:
        df = df.join(suppliers.set_index("supplier_id")[["origin", "domain"]])
        grp = df.groupby("origin")
        df["lt_mean_score"] = grp.lt_mean.transform(lambda s: _minmax(s, False))
        df["lt_stability_score"] = grp.lt_cv.transform(lambda s: _minmax(s, False))
    else:
        df["lt_mean_score"] = _minmax(df.lt_mean, False)
        df["lt_stability_score"] = _minmax(df.lt_cv, False)
    df["quality_score"] = _minmax(df.reject_rate, False)
    df["score"] = 100 * sum(df[k] * w for k, w in weights.items())
    df["tier"] = pd.cut(df.score, [-1, 50, 75, 101], labels=["C-watch", "B-regular", "A-preferred"])
    return df.sort_values("score", ascending=False)


def route_order(order_qty_cases: int, urgent: bool, scorecard: pd.DataFrame, regular_supplier: str,
                urgent_max_cases: int = 50) -> str:
    """Small urgent orders go to the most reliable supplier; bulk stays with the regular (cheaper) one."""
    if urgent and order_qty_cases <= urgent_max_cases:
        return scorecard.sort_values(["on_time_rate", "lt_stability_score"], ascending=False).index[0]
    return regular_supplier


def asset_rightsizing(tel: pd.DataFrame, zombie_cpu: float = 5.0, underused_p95: float = 25.0, idle_hours: float = 18.0,
                      max_logins: float = 1.0) -> pd.DataFrame:
    """Flag low-utilisation assets for reclaim / rotation. Flags are candidates: confirm with the owner first."""
    g = tel.groupby(["asset_id", "asset_type", "product_line"])
    df = g.agg(cpu_p95=("cpu_util_pct", lambda x: np.percentile(x, 95)), cpu_mean=("cpu_util_pct", "mean"),
               idle_hours=("idle_hours", "mean"), logins_per_day=("logins", "mean"),
               power_kw=("power_kw", "mean"), annual_support_inr=("annual_support_inr", "first")).reset_index()
    # p95 not mean: a box that peaks weekly is in use even if its average is low
    df["flag"] = np.select(
        [(df.cpu_mean < zombie_cpu) & (df.logins_per_day < 0.2),
         (df.cpu_p95 < underused_p95) | ((df.idle_hours > idle_hours) & (df.logins_per_day < max_logins))],
        ["zombie_reclaim", "underused_rotate"], "keep")
    tariff_inr_kwh = 8.0
    df["annual_power_inr"] = df.power_kw * 24 * 365 * tariff_inr_kwh
    df["avoidable_run_cost_inr"] = np.where(df.flag != "keep", df.annual_power_inr + df.annual_support_inr, 0)
    return df.sort_values(["flag", "cpu_p95"])
