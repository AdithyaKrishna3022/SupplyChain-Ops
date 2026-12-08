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


def test_mc_reorder_point_matches_formula_when_normal():
    rng = np.random.default_rng(1)
    errs = rng.normal(0, 20, 5000)
    mc = I.mc_reorder_point(100, errs, [4], 0.95, n_sims=40_000)
    formula = I.reorder_point(100, 4, I.safety_stock(0.95, 100, 20, 4, 0))
    assert abs(mc["rop"] - formula) / formula < 0.01  # normal errors, fixed lead time -> same answer


def test_mc_reorder_point_captures_late_deliveries():
    # mostly 5-day lead times with occasional 15-day delays: the formula's normal approximation undershoots
    lts = [5] * 90 + [15] * 10
    mc = I.mc_reorder_point(100, np.zeros(10), lts, 0.95)
    formula = I.reorder_point(100, np.mean(lts), I.safety_stock(0.95, 100, 0, np.mean(lts), np.std(lts)))
    assert mc["rop"] > formula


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


def test_vrptw_routes_are_feasible_and_beat_baseline():
    from scops import logistics as L
    rng = np.random.default_rng(3)
    n = 40
    stops = pd.DataFrame({"lat": 12.93 + rng.normal(0, .02, n), "lon": 77.63 + rng.normal(0, .02, n),
                          "parcels": rng.integers(1, 6, n), "service_min": 5,
                          "tw_start": np.where(np.arange(n) < 10, 0, 0), "tw_end": np.where(np.arange(n) < 10, 240, 570)})
    fleet = pd.DataFrame({"capacity_parcels": [40] * 6})
    opt = L.solve_vrptw(stops, fleet, (12.93, 77.63), time_limit_s=3)
    nn = L.nearest_neighbour_routes(stops, fleet, (12.93, 77.63))
    for sol in (opt, nn):
        assert sol["stops_served"] == n and sol["duplicate_visits"] == 0
        assert sol["late_arrivals"] == sol["over_capacity"] == sol["over_shift"] == 0
    assert opt["km"] <= nn["km"] * 1.001


def test_cheapest_fleet_and_load_factor():
    from scops import logistics as L
    f = L.cheapest_fleet(2600, 18)          # fits one 14-ft truck (4 t, 20 m3) at 32 INR/km
    assert f["inr_per_km"] == 32 and f["cap_kg"] >= 2600 and f["cap_m3"] >= 18
    assert L.cheapest_fleet(100, 40)["cap_m3"] >= 40   # cube-bound load
    assert L.load_factor(3500, 10, 7000, 34) == 0.5


def test_capture_at_top_and_otd_interval():
    from scops import logistics as L
    y = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    assert L.capture_at_top(y, np.arange(10)[::-1], 0.2) == 1.0
    t = L.otd_table(pd.DataFrame({"g": ["a"] * 100, "on_time": [1] * 90 + [0] * 10}), "g")
    assert t.ci_low.iloc[0] < 0.9 < t.ci_high.iloc[0]


def test_secret_scanner_catches_and_allows():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import check_secrets as C
    # samples are split so this file itself never matches the scanner
    planted = {"AWS access key id": "AKIA" + "ABCDEFGHIJKLMNOP", "GitHub token": "ghp_" + "a" * 36,
               "email address": "someone@" + "gmail.com", "Indian mobile number": "+91 98" + "76543210",
               "home directory path": "C:/Us" + "ers/bob/x", "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
               "credential assignment": "password = " + "'hunter22x'"}
    for name, sample in planted.items():
        assert name in [n for n, _ in C.scan_text(sample)], name
    assert C.scan_text("Co-Authored-By: Claude <noreply@anthropic.com>; pincode 520010; 1234567890.5") == []


def test_repo_has_no_secrets():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import check_secrets as C
    assert C.main([]) == 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
