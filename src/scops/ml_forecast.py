"""Global ML forecaster: one gradient-boosted model across all SKUs, with lag and calendar features.

Includes time-series-safe hyper-parameter search and quantile models (P10/P50/P90) whose spread
feeds safety stock instead of a normal-distribution assumption.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit

LAGS = (1, 2, 3, 4, 8, 13, 26, 52)


def build_features(weekly_long: pd.DataFrame, sku_master: pd.DataFrame, horizon: int = 1) -> pd.DataFrame:
    """weekly_long: columns week, sku_id, units, promo_days. Features use only data known `horizon` weeks before."""
    df = weekly_long.sort_values(["sku_id", "week"]).copy()
    g = df.groupby("sku_id")["units"]
    for lag in LAGS:
        df[f"lag_{lag}"] = g.shift(lag + horizon - 1)
    shifted = g.shift(horizon)
    df["roll_mean_4"] = shifted.groupby(df.sku_id).transform(lambda s: s.rolling(4).mean())
    df["roll_mean_13"] = shifted.groupby(df.sku_id).transform(lambda s: s.rolling(13).mean())
    df["roll_std_13"] = shifted.groupby(df.sku_id).transform(lambda s: s.rolling(13).std())
    df["nonzero_share_13"] = (shifted > 0).groupby(df.sku_id).transform(lambda s: s.rolling(13).mean())
    df["weekofyear"] = df.week.dt.isocalendar().week.astype(int)
    df["month"] = df.week.dt.month
    meta = sku_master.set_index("sku_id")
    df["domain_code"] = df.sku_id.map(meta.domain).astype("category").cat.codes
    df["log_mrp"] = np.log1p(df.sku_id.map(meta.mrp_inr))
    df["shelf_life_days"] = df.sku_id.map(meta.shelf_life_days)
    # scale-free target: units relative to the SKU's trailing level, so one model fits candy and servers
    df["level"] = df.roll_mean_13.clip(lower=1.0)  # floor stops near-zero tails blowing up the ratio
    for c in [c for c in df if c.startswith(("lag_", "roll_mean"))]:
        df[c] = df[c] / df.level
    df["roll_std_13"] = df.roll_std_13 / df.level
    df["target"] = df.units / df.level
    return df.dropna(subset=[f"lag_{LAGS[-1]}", "roll_std_13"])


FEATURES = [f"lag_{l}" for l in LAGS] + ["roll_mean_4", "roll_mean_13", "roll_std_13", "nonzero_share_13",
                                         "weekofyear", "month", "domain_code", "log_mrp", "shelf_life_days", "promo_days"]


def tune_gbm(train: pd.DataFrame, n_iter: int = 20, seed: int = 0) -> RandomizedSearchCV:
    """Random search with expanding-window CV. Rows must be sorted by time so folds never peek ahead."""
    train = train.sort_values("week")
    space = {"learning_rate": [0.02, 0.05, 0.1], "max_iter": [200, 400, 700], "max_leaf_nodes": [15, 31, 63],
             "min_samples_leaf": [20, 50, 100], "l2_regularization": [0.0, 0.1, 1.0]}
    search = RandomizedSearchCV(HistGradientBoostingRegressor(loss="absolute_error", random_state=seed), space,
                                n_iter=n_iter, cv=TimeSeriesSplit(4), scoring="neg_mean_absolute_error",
                                random_state=seed, n_jobs=-1)
    search.fit(train[FEATURES], train.target)
    return search


def fit_quantiles(train: pd.DataFrame, params: dict, quantiles=(0.1, 0.5, 0.9)) -> dict:
    params = {k: v for k, v in params.items() if k != "loss"}
    return {q: HistGradientBoostingRegressor(loss="quantile", quantile=q, random_state=0, **params).fit(train[FEATURES], train.target)
            for q in quantiles}


def predict_units(model, frame: pd.DataFrame) -> np.ndarray:
    return np.maximum(model.predict(frame[FEATURES]) * frame.level.values, 0)


def interval_coverage(actual, lo, hi) -> float:
    actual = np.asarray(actual)
    return float(((actual >= lo) & (actual <= hi)).mean())
