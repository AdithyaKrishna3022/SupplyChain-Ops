"""Network and warehouse design: capacitated facility location (MILP), centre of gravity, velocity slotting."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pulp


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def centre_of_gravity(demand: pd.DataFrame) -> tuple[float, float]:
    """Demand-weighted centroid: a first guess, not a site (it ignores roads and rents)."""
    w = demand.annual_cases
    return float((demand.lat * w).sum() / w.sum()), float((demand.lon * w).sum() / w.sum())


def facility_location(sites: pd.DataFrame, demand: pd.DataFrame, cost_per_case_km: float = 0.03,
                      road_factor: float = 1.3, max_sites: int | None = None, n_sites: int | None = None) -> dict:
    """Capacitated facility location: min fixed DC cost + outbound freight, every city served fully.

    Freight is approximated as cases x road-km x rate. The default 0.03 INR per case-km is roughly a 10 kg case
    at ~3 INR per tonne-km full-truck-load; replace it with your own lane rates. n_sites forces exactly n DCs. Returns open sites, assignments and cost split.
    """
    I, J = list(sites.index), list(demand.index)
    dist = {(i, j): road_factor * haversine_km(sites.lat[i], sites.lon[i], demand.lat[j], demand.lon[j]) for i in I for j in J}
    m = pulp.LpProblem("dc_network", pulp.LpMinimize)
    y = m.add_variable_dicts("open", I, cat="Binary")
    x = m.add_variable_dicts("share", (I, J), lowBound=0, upBound=1)
    m += (pulp.lpSum(sites.fixed_cost_inr_yr[i] * y[i] for i in I)
          + pulp.lpSum(cost_per_case_km * dist[i, j] * demand.annual_cases[j] * x[i][j] for i in I for j in J))
    for j in J:
        m += pulp.lpSum(x[i][j] for i in I) == 1
    for i in I:
        m += pulp.lpSum(demand.annual_cases[j] * x[i][j] for j in J) <= sites.capacity_cases_yr[i] * y[i]
        for j in J:
            m += x[i][j] <= y[i]  # tightens the LP relaxation
    if max_sites:
        m += pulp.lpSum(y.values()) <= max_sites
    if n_sites:
        m += pulp.lpSum(y.values()) == n_sites
    res = m.solve(pulp.HiGHS(msg=False))  # PuLP 4 no longer bundles CBC; HiGHS ships via pip
    if res.status != pulp.LpSolveStatus.Optimal:
        raise RuntimeError(f"solver status {res.status}")
    open_sites = [i for i in I if y[i].value() > 0.5]
    assign = pd.DataFrame([{"city": demand.city[j], "dc": sites.city[i], "share": x[i][j].value(),
                            "km": dist[i, j], "cases": demand.annual_cases[j] * x[i][j].value()}
                           for i in I for j in J if x[i][j].value() > 1e-6])
    fixed = float(sum(sites.fixed_cost_inr_yr[i] for i in open_sites))
    return {"open": sites.loc[open_sites, "city"].tolist(), "assignments": assign, "fixed_cost": fixed,
            "freight_cost": float(pulp.value(m.objective)) - fixed, "total_cost": float(pulp.value(m.objective)),
            "avg_km_per_case": float((assign.km * assign.cases).sum() / assign.cases.sum())}


def velocity_slotting(order_lines: pd.DataFrame, sku_master: pd.DataFrame, zones=("A-fast", "B-medium", "C-slow"),
                      shares=(0.2, 0.3, 0.5)) -> pd.DataFrame:
    """Rank SKUs by picks (order-line hits) per cube: the cube-per-order index logic, inverted.

    Fast movers with small cube go nearest the dispatch dock; a high pick count matters more than units.
    """
    picks = order_lines.groupby("sku_id").agg(picks=("order_id", "nunique"), cases=("cases", "sum"))
    df = picks.join(sku_master.set_index("sku_id")[["category", "case_pack", "unit_cube_cm3"]])
    df["case_cube_l"] = df.case_pack * df.unit_cube_cm3 / 1000
    df["picks_per_litre"] = df.picks / df.case_cube_l.clip(lower=0.1)
    df = df.sort_values("picks_per_litre", ascending=False)
    cuts = np.cumsum(shares) * len(df)
    rank = np.arange(len(df))
    df["zone"] = np.select([rank < cuts[0], rank < cuts[1]], zones[:2], zones[2])
    df["pick_share_cum"] = df.picks.cumsum() / df.picks.sum()
    return df


def pallet_count(cases: float, cases_per_layer: int, layers: int) -> int:
    """Pallets needed for a single-SKU load at a given Ti x Hi."""
    return int(np.ceil(cases / (cases_per_layer * layers)))
