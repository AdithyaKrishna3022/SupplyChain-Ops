"""Classical demand forecasting: classify each SKU's demand, pick the method that fits, back-test it.

Method by pattern (Syntetos-Boylan quadrants):
  smooth       -> simple exponential smoothing / Holt
  seasonal     -> Holt-Winters (additive trend, multiplicative season)
  intermittent -> Croston / SBA
  lumpy        -> SBA, or TSB when items can go obsolete
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing

ADI_CUT, CV2_CUT = 1.32, 0.49  # Syntetos, Boylan & Croston (2005)


def classify_demand(y: np.ndarray) -> dict:
    """ADI = average interval between non-zero demands; CV2 = squared CV of non-zero sizes."""
    y = np.asarray(y, float)
    nz = y[y > 0]
    if len(nz) < 2:
        return {"adi": np.inf, "cv2": np.nan, "pattern": "lumpy"}
    adi = len(y) / len(nz)
    cv2 = (nz.std(ddof=1) / nz.mean()) ** 2
    if adi < ADI_CUT:
        pattern = "smooth" if cv2 < CV2_CUT else "erratic"
    else:
        pattern = "intermittent" if cv2 < CV2_CUT else "lumpy"
    return {"adi": adi, "cv2": cv2, "pattern": pattern}


def croston(y: np.ndarray, h: int, alpha: float = 0.1, variant: str = "sba") -> np.ndarray:
    """Croston's method. variant='sba' applies the Syntetos-Boylan bias correction (1 - alpha/2)."""
    y = np.asarray(y, float)
    nz = np.flatnonzero(y)
    if len(nz) == 0:
        return np.zeros(h)
    z, p, q = y[nz[0]], float(np.diff(np.r_[-1, nz]).mean()), 1  # init interval at its in-sample mean
    for t in range(nz[0] + 1, len(y)):
        if y[t] > 0:
            z = alpha * y[t] + (1 - alpha) * z
            p = alpha * q + (1 - alpha) * p
            q = 1
        else:
            q += 1
    f = z / p
    if variant == "sba":
        f *= 1 - alpha / 2
    return np.full(h, f)


def tsb(y: np.ndarray, h: int, alpha: float = 0.1, beta: float = 0.05) -> np.ndarray:
    """Teunter-Syntetos-Babai: updates demand probability every period, so forecasts decay for dying items."""
    y = np.asarray(y, float)
    nz = np.flatnonzero(y)
    if len(nz) == 0:
        return np.zeros(h)
    z, prob = y[nz[0]], len(nz) / len(y)
    for t in range(len(y)):
        occ = float(y[t] > 0)
        prob = beta * occ + (1 - beta) * prob
        if occ:
            z = alpha * y[t] + (1 - alpha) * z
    return np.full(h, z * prob)


def ses(y: np.ndarray, h: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.asarray(SimpleExpSmoothing(np.asarray(y, float), initialization_method="estimated").fit().forecast(h))


def holt_winters(y: np.ndarray, h: int, season: int = 52) -> np.ndarray:
    y = np.asarray(y, float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if len(y) < 2 * season or (y <= 0).any():
            return np.asarray(ExponentialSmoothing(y, trend="add", damped_trend=True, initialization_method="estimated").fit().forecast(h))
        m = ExponentialSmoothing(y, trend="add", damped_trend=True, seasonal="mul", seasonal_periods=season,
                                 initialization_method="estimated").fit()
        return np.asarray(m.forecast(h))


def moving_average(y: np.ndarray, h: int, window: int = 4) -> np.ndarray:
    """The 4-period average many teams use as their baseline."""
    return np.full(h, np.asarray(y, float)[-window:].mean())


def seasonal_naive(y: np.ndarray, h: int, season: int = 52) -> np.ndarray:
    y = np.asarray(y, float)
    if len(y) < season:
        return moving_average(y, h)
    return np.array([y[len(y) - season + (i % season)] for i in range(h)])


METHODS = {"moving_avg_4": moving_average, "ses": ses, "holt_winters": holt_winters,
           "croston_sba": croston, "tsb": tsb, "seasonal_naive": seasonal_naive}
CANDIDATES = {"smooth": ["ses", "holt_winters"], "erratic": ["ses", "holt_winters"],
              "intermittent": ["croston_sba", "tsb"], "lumpy": ["croston_sba", "tsb"]}


# ---------- accuracy ----------
def wape(actual, fcst) -> float:
    actual, fcst = np.asarray(actual, float), np.asarray(fcst, float)
    return float(np.abs(actual - fcst).sum() / max(actual.sum(), 1e-9))


def accuracy(actual, fcst) -> float:
    """Forecast accuracy as used in most S&OP decks: 1 - WAPE, floored at 0."""
    return max(0.0, 1 - wape(actual, fcst))


def bias(actual, fcst) -> float:
    """Positive = over-forecasting."""
    actual, fcst = np.asarray(actual, float), np.asarray(fcst, float)
    return float((fcst - actual).sum() / max(actual.sum(), 1e-9))


def mase(actual, fcst, train, season: int = 1) -> float:
    train = np.asarray(train, float)
    scale = np.abs(train[season:] - train[:-season]).mean()
    return float(np.abs(np.asarray(actual) - np.asarray(fcst)).mean() / max(scale, 1e-9))


def tracking_signal(errors: np.ndarray) -> float:
    """Running sum of errors / MAD. Outside +-4 means the forecast is biased."""
    errors = np.asarray(errors, float)
    return float(errors.sum() / max(np.abs(errors).mean(), 1e-9))


# ---------- back-test ----------
def rolling_backtest(y: np.ndarray, method: str, h: int = 4, n_origins: int = 6, season: int = 52) -> pd.DataFrame:
    """Rolling-origin evaluation: refit at each origin, forecast h ahead, collect errors."""
    y = np.asarray(y, float)
    out = []
    for k in range(n_origins, 0, -1):
        cut = len(y) - k * h
        train, test = y[:cut], y[cut:cut + h]
        fn = METHODS[method]
        f = fn(train, h, season=season) if method in ("holt_winters", "seasonal_naive") else fn(train, h)
        out.append({"origin": cut, "actual": test.sum(), "forecast": float(np.maximum(f, 0).sum()),
                    "abs_err": float(np.abs(test - np.maximum(f, 0)).sum())})
    return pd.DataFrame(out)


def select_method(y: np.ndarray, h: int = 4, n_origins: int = 6) -> dict:
    """Pick the best candidate for this SKU's pattern by back-tested WAPE, and report the 4-week-average baseline."""
    cls = classify_demand(y)
    scores = {}
    for m in CANDIDATES[cls["pattern"]] + ["moving_avg_4"]:
        bt = rolling_backtest(y, m, h, n_origins)
        scores[m] = bt.abs_err.sum() / max(bt.actual.sum(), 1e-9)
    best = min(scores, key=scores.get)  # the baseline may win: then the model adds no value, keep it simple
    return {**cls, "best_method": best, "best_wape": scores[best], "baseline_wape": scores["moving_avg_4"], "scores": scores}


def to_weekly(daily: pd.DataFrame, value: str = "units_sold") -> pd.DataFrame:
    """SKU x week matrix (weeks starting Monday). Lost sales are added back so the target is demand, not sales."""
    d = daily.copy()
    if "lost_sales_units" in d and value == "demand":
        d["demand"] = d["units_sold"] + d["lost_sales_units"]
    return d.pivot_table(index=pd.Grouper(key="date", freq="W-MON", label="left", closed="left"),
                         columns="sku_id", values=value, aggfunc="sum").fillna(0)
