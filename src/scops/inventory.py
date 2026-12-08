"""Inventory policy: ABC-XYZ segmentation, EOQ, safety stock, reorder points, expiry (FEFO) risk."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm


def abc_xyz(value: pd.Series, weekly: pd.DataFrame, a: float = 0.8, b: float = 0.95) -> pd.DataFrame:
    """ABC on cumulative value share (Pareto); XYZ on weekly coefficient of variation."""
    df = value.sort_values(ascending=False).to_frame("value")
    df["cum_share"] = df["value"].cumsum() / df["value"].sum()
    df["abc"] = np.where(df.cum_share <= a, "A", np.where(df.cum_share <= b, "B", "C"))
    df.loc[df.index[0], "abc"] = "A"  # the top item is always A even if it alone exceeds the cut
    cv = (weekly.std() / weekly.mean().replace(0, np.nan)).reindex(df.index)
    df["cv"] = cv
    df["xyz"] = np.where(cv <= 0.5, "X", np.where(cv <= 1.0, "Y", "Z"))
    df["segment"] = df.abc + df.xyz
    return df


def eoq(annual_demand: float, order_cost: float, unit_cost: float, holding_rate: float = 0.24) -> float:
    """Economic order quantity sqrt(2DS/H). holding_rate is the annual carrying % of unit cost."""
    h = unit_cost * holding_rate
    return float(np.sqrt(2 * annual_demand * order_cost / h)) if h > 0 and annual_demand > 0 else 0.0


def round_to_case(q: float, case_pack: int, moq_cases: int = 1) -> int:
    return int(max(np.ceil(q / case_pack), moq_cases) * case_pack)


def safety_stock(service_level: float, mean_d: float, sd_d: float, mean_lt: float, sd_lt: float) -> float:
    """Safety stock with both demand and lead-time variability (per-period units, LT in the same periods).

    SS = z * sqrt(LT * sd_d^2 + d^2 * sd_LT^2)
    """
    z = norm.ppf(service_level)
    return float(z * np.sqrt(mean_lt * sd_d ** 2 + mean_d ** 2 * sd_lt ** 2))


def reorder_point(mean_d: float, mean_lt: float, ss: float) -> float:
    return float(mean_d * mean_lt + ss)


def service_level_for(segment: str) -> float:
    """Higher cycle-service targets on high-value, predictable items; lower on C/Z tail."""
    return {"A": 0.98, "B": 0.95, "C": 0.90}[segment[0]] - (0.02 if segment.endswith("Z") else 0)


def mc_reorder_point(mean_daily: float, errors, lead_times, service_level: float, n_sims: int = 10_000,
                     seed: int = 0) -> dict:
    """Monte Carlo reorder point: no normality assumption on demand or lead time.

    Each run draws a lead time from the SKU's actual PO history, then adds that many forecast errors
    resampled from history to the expected demand over the lead time. The ROP is the service-level
    quantile of the simulated lead-time demand.
    shortcut: errors are resampled independently day by day; if errors run in streaks, switch to a block bootstrap.
    """
    rng = np.random.default_rng(seed)
    errors = np.asarray(errors, float)
    errors = errors[np.isfinite(errors)]
    lead_times = np.asarray(lead_times, int)
    if len(errors) == 0 or len(lead_times) == 0:
        raise ValueError("need at least one forecast error and one observed lead time")
    L = rng.choice(lead_times, n_sims)
    draws = rng.choice(errors, (n_sims, int(L.max())))
    noise = np.where(np.arange(L.max()) < L[:, None], draws, 0.0).sum(axis=1)
    ltd = np.maximum(mean_daily * L + noise, 0)
    rop = float(np.quantile(ltd, service_level))
    return {"rop": rop, "safety_stock": rop - mean_daily * lead_times.mean(), "mean_ltd": float(ltd.mean()),
            "p50_ltd": float(np.median(ltd))}


def simulate_sq(demand: np.ndarray, s: float, q: float, lead_time: int, start_inv: float | None = None) -> dict:
    """Simulate a continuous-review (s, Q) policy over a daily demand path. Returns fill rate and avg inventory."""
    inv = float(start_inv if start_inv is not None else s + q)
    pipeline: list[tuple[int, float]] = []
    served = short = 0.0
    on_hand_hist = []
    for t, d in enumerate(demand):
        inv += sum(qty for (arr, qty) in pipeline if arr == t)
        pipeline = [(arr, qty) for (arr, qty) in pipeline if arr > t]
        sell = min(inv, d)
        served += sell
        short += d - sell
        inv -= sell
        position = inv + sum(qty for _, qty in pipeline)
        if position <= s:
            pipeline.append((t + lead_time, q))
        on_hand_hist.append(inv)
    total = served + short
    return {"fill_rate": served / total if total else 1.0, "avg_on_hand": float(np.mean(on_hand_hist))}


def expiry_risk(batches: pd.DataFrame, daily_rate: pd.Series, asof: str, min_rsl_days: int = 0) -> pd.DataFrame:
    """FEFO projection: consume batches in expiry order at the SKU's daily rate; flag units that will expire.

    min_rsl_days: minimum remaining shelf life a customer accepts (e.g. modern trade often wants >60%).
    """
    asof = pd.Timestamp(asof)
    out = []
    for sku, g in batches.sort_values("expiry_date").groupby("sku_id"):
        rate = max(float(daily_rate.get(sku, 0)), 1e-9)
        t_free = 0.0  # days until earlier batches are used up
        for b in g.itertuples():
            sell_window = (b.expiry_date - asof).days - min_rsl_days
            days_needed = b.qty_on_hand / rate
            sellable = int(np.clip((sell_window - t_free) * rate, 0, b.qty_on_hand))
            out.append({"batch_id": b.batch_id, "sku_id": sku, "expiry_date": b.expiry_date, "qty_on_hand": b.qty_on_hand,
                        "days_to_expiry": (b.expiry_date - asof).days, "projected_sellable": sellable,
                        "at_risk_units": b.qty_on_hand - sellable})
            t_free += days_needed
    return pd.DataFrame(out)


def inventory_kpis(cogs_annual: float, avg_inventory_value: float) -> dict:
    turns = cogs_annual / avg_inventory_value if avg_inventory_value else np.nan
    return {"inventory_turns": turns, "days_of_supply": 365 / turns if turns else np.nan}
