"""Fast checks on the maths. Run: python -m pytest -q   (or python tests/test_core.py)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from scops import experiments as E  # noqa: E402
from scops import forecasting as F  # noqa: E402
from scops import inventory as I  # noqa: E402
from scops import network as N  # noqa: E402


def test_classify_quadrants():
    assert F.classify_demand(np.full(52, 10.0) + np.tile([0, 1], 26))["pattern"] == "smooth"
    sparse = np.zeros(52)
    sparse[::4] = 10
    assert F.classify_demand(sparse)["pattern"] == "intermittent"


def test_croston_matches_rate():
    y = np.zeros(100)
    y[::5] = 10  # 10 units every 5 periods -> 2 per period
    assert abs(F.croston(y, 1, variant="classic")[0] - 2) < 0.05
    assert F.croston(y, 1)[0] < F.croston(y, 1, variant="classic")[0]  # SBA deflates


def test_accuracy_metrics():
    assert F.wape([10, 10], [10, 10]) == 0
    assert F.bias([10, 10], [12, 12]) == 0.2
    assert F.accuracy([10], [30]) == 0


def test_eoq_and_safety_stock():
    assert round(I.eoq(1000, 50, 10, 0.25)) == 200  # sqrt(2*1000*50/2.5)
    ss = I.safety_stock(0.95, mean_d=100, sd_d=20, mean_lt=4, sd_lt=0)
    assert abs(ss - 1.6449 * 20 * 2) < 0.1  # no lead-time variance -> z * sd * sqrt(LT)
    assert I.round_to_case(101, 24) == 120


def test_sq_simulation_fill_rate_rises_with_s():
    d = np.random.default_rng(0).poisson(20, 365)
    lo = I.simulate_sq(d, s=40, q=200, lead_time=5)["fill_rate"]
    hi = I.simulate_sq(d, s=160, q=200, lead_time=5)["fill_rate"]
    assert hi > lo and hi > 0.97


def test_expiry_risk_fefo():
    b = pd.DataFrame({"batch_id": ["b1", "b2"], "sku_id": ["s", "s"], "qty_on_hand": [100, 100],
                      "expiry_date": pd.to_datetime(["2026-01-11", "2026-03-01"])})
    r = I.expiry_risk(b, pd.Series({"s": 5.0}), "2026-01-01")
    assert r.at_risk_units.tolist() == [50, 0]  # 10 days x 5/day sold before b1 expires


def test_facility_location_small():
    sites = pd.DataFrame({"city": ["A", "B"], "lat": [0, 0], "lon": [0, 10], "fixed_cost_inr_yr": [1e6, 1e6],
                          "capacity_cases_yr": [1e6, 1e6]})
    dem = pd.DataFrame({"city": ["x", "y"], "lat": [0, 0], "lon": [0.1, 0.2], "annual_cases": [1000, 1000]})
    r = N.facility_location(sites, dem)
    assert r["open"] == ["A"]


def test_ab_test_detects_known_lift():
    r = E.two_proportion_ztest(500, 10000, 600, 10000)
    assert r["p_value"] < 0.01 and abs(r["abs_lift"] - 0.01) < 1e-9
    assert 3000 < E.sample_size_proportions(0.05, 0.2) < 9000


def test_transformer_shapes():
    import torch

    from scops import transformer as T
    units = np.abs(np.random.default_rng(0).normal(50, 10, (3, 60)))
    X, Y, C, S = T.make_windows(units, np.zeros_like(units), np.arange(60) % 52, np.array([0, 1, 2]), context=26, horizon=8)
    m = T.DemandTransformer(n_cats=3, context=26, horizon=8)
    out = m(X[:4], C[:4])
    assert out.shape == (4, 8, 3) and torch.isfinite(out).all()
    assert T.predict(T.dynamic_quantize(m), X, C, S).shape == (len(X), 8, 3)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
