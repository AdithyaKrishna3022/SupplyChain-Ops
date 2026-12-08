"""Parcel network analytics: on-time delivery KPIs, late-delivery risk, last-mile routing, linehaul fleet sizing.

Routing uses Google OR-Tools (vehicle routing with capacity and time windows). Everything else is pandas / numpy /
scipy / scikit-learn.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

from scops.network import haversine_km

# ---------------------------------------------------------------- on-time delivery


def otd_table(df: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    """On-time delivery % with a Wilson 95% interval, so small lanes don't look better or worse than they are."""
    g = df.groupby(by).on_time.agg(["sum", "count"])
    lo, hi = proportion_confint(g["sum"], g["count"], method="wilson")
    return g.assign(otd=g["sum"] / g["count"], ci_low=lo, ci_high=hi).rename(columns={"count": "shipments"}).drop(columns="sum")


def late_rate_differs(df: pd.DataFrame, by: str) -> dict:
    """Chi-square test of independence: is the late rate really different across groups (e.g. hubs)?"""
    table = pd.crosstab(df[by], df.on_time)
    chi2, p, dof, _ = stats.chi2_contingency(table)
    n = table.values.sum()
    cramers_v = np.sqrt(chi2 / (n * (min(table.shape) - 1)))
    return {"chi2": chi2, "dof": dof, "p_value": p, "cramers_v": cramers_v}


def capture_at_top(y_true, score, share: float = 0.1) -> float:
    """Share of all late shipments found by working only the top `share` riskiest shipments."""
    y_true, score = np.asarray(y_true), np.asarray(score)
    k = max(1, int(len(score) * share))
    top = np.argsort(-score)[:k]
    return float(y_true[top].sum() / max(y_true.sum(), 1))


# ---------------------------------------------------------------- last-mile routing


def build_matrices(stops: pd.DataFrame, depot: tuple[float, float], speed_kmh: float = 20.0, road_factor: float = 1.35,
                   service_min: pd.Series | None = None):
    """Distance (metres) and travel-time (minutes) matrices, node 0 = depot."""
    lat = np.r_[depot[0], stops.lat.values]
    lon = np.r_[depot[1], stops.lon.values]
    km = road_factor * haversine_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
    minutes = km / speed_kmh * 60
    return np.rint(km * 1000).astype(int), np.rint(minutes).astype(int)


def solve_vrptw(stops: pd.DataFrame, fleet: pd.DataFrame, depot: tuple[float, float], shift_min: int = 600,
                speed_kmh: float = 20.0, time_limit_s: int = 20, van_fixed_cost_m: int = 50_000) -> dict:
    """Capacitated vehicle routing with time windows (OR-Tools). Minimises km plus a fixed cost per van used.

    stops: lat, lon, parcels, tw_start, tw_end (minutes from shift start), service_min.
    fleet: capacity_parcels (one row per van).
    van_fixed_cost_m is expressed in metres: using one more van must save at least that much driving.
    """
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    dist, travel = build_matrices(stops, depot, speed_kmh)
    service = np.r_[0, stops.service_min.values].astype(int)
    demand = np.r_[0, stops.parcels.values].astype(int)
    tw = [(0, shift_min)] + list(zip(stops.tw_start.astype(int), stops.tw_end.astype(int)))
    n, v = len(dist), len(fleet)

    manager = pywrapcp.RoutingIndexManager(n, v, 0)
    routing = pywrapcp.RoutingModel(manager)

    dist_cb = routing.RegisterTransitCallback(lambda i, j: int(dist[manager.IndexToNode(i), manager.IndexToNode(j)]))
    routing.SetArcCostEvaluatorOfAllVehicles(dist_cb)
    routing.SetFixedCostOfAllVehicles(van_fixed_cost_m)

    dem_cb = routing.RegisterUnaryTransitCallback(lambda i: int(demand[manager.IndexToNode(i)]))
    routing.AddDimensionWithVehicleCapacity(dem_cb, 0, fleet.capacity_parcels.astype(int).tolist(), True, "Load")

    def time_cb(i, j):
        a, b = manager.IndexToNode(i), manager.IndexToNode(j)
        return int(service[a] + travel[a, b])

    t_cb = routing.RegisterTransitCallback(time_cb)
    routing.AddDimension(t_cb, 120, shift_min, False, "Time")  # up to 2 h waiting allowed
    time_dim = routing.GetDimensionOrDie("Time")
    for node in range(1, n):
        time_dim.CumulVar(manager.NodeToIndex(node)).SetRange(*tw[node])
    for k in range(v):
        time_dim.CumulVar(routing.Start(k)).SetRange(0, shift_min)
        time_dim.CumulVar(routing.End(k)).SetRange(0, shift_min)

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.seconds = time_limit_s
    sol = routing.SolveWithParameters(params)
    if sol is None:
        raise RuntimeError("no feasible routing found: add vans, widen windows or lengthen the shift")

    routes = []
    for k in range(v):
        idx, seq = routing.Start(k), []
        while not routing.IsEnd(idx):
            node = manager.IndexToNode(idx)
            if node:
                seq.append(node)
            idx = sol.Value(routing.NextVar(idx))
        if seq:
            routes.append({"van": k, "stops": seq})
    return {"routes": routes, **route_metrics(routes, stops, fleet, dist, travel, service, shift_min)}


def nearest_neighbour_routes(stops: pd.DataFrame, fleet: pd.DataFrame, depot: tuple[float, float], shift_min: int = 600,
                             speed_kmh: float = 20.0) -> dict:
    """Baseline a dispatcher might use: each van keeps driving to the nearest stop it can still serve on time."""
    dist, travel = build_matrices(stops, depot, speed_kmh)
    service = np.r_[0, stops.service_min.values].astype(int)
    demand = np.r_[0, stops.parcels.values].astype(int)
    tws, twe = np.r_[0, stops.tw_start.values], np.r_[shift_min, stops.tw_end.values]
    left = set(range(1, len(dist)))
    routes = []
    for k, cap in enumerate(fleet.capacity_parcels.astype(int)):
        if not left:
            break
        pos, t, load, seq = 0, 0, 0, []
        while True:
            cands = [j for j in left if load + demand[j] <= cap and t + service[pos] + travel[pos, j] <= twe[j]
                     and max(t + service[pos] + travel[pos, j], tws[j]) + service[j] + travel[j, 0] <= shift_min]
            if not cands:
                break
            j = min(cands, key=lambda c: dist[pos, c])
            t = max(t + service[pos] + travel[pos, j], tws[j])
            load += demand[j]
            seq.append(j)
            left.discard(j)
            pos = j
        if seq:
            routes.append({"van": k, "stops": seq})
    out = route_metrics(routes, stops, fleet, dist, travel, service, shift_min)
    out["unserved"] = len(left)
    return {"routes": routes, **out}


def route_metrics(routes, stops, fleet, dist, travel, service, shift_min) -> dict:
    """Simulate every route and report km, vans, utilisation, and any rule broken (should be zero)."""
    tws, twe = np.r_[0, stops.tw_start.values], np.r_[shift_min, stops.tw_end.values]
    demand = np.r_[0, stops.parcels.values]
    km = late = over_cap = over_shift = 0
    rows = []
    for r in routes:
        path = [0] + r["stops"] + [0]
        t, legs_km = 0, 0.0
        for a, b in zip(path[:-1], path[1:]):
            t = t + service[a] + travel[a, b]
            if b:
                if t > twe[b]:
                    late += 1
                t = max(t, tws[b])
            legs_km += dist[a, b] / 1000
        load = demand[r["stops"]].sum()
        cap = fleet.capacity_parcels.iloc[r["van"]]
        over_cap += load > cap
        over_shift += t > shift_min
        km += legs_km
        rows.append({"van": r["van"], "stops": len(r["stops"]), "parcels": int(load), "km": legs_km,
                     "hours": t / 60, "load_factor": load / cap})
    visited = [s for r in routes for s in r["stops"]]
    per_route = pd.DataFrame(rows)
    return {"km": km, "vans": len(routes), "stops_served": len(set(visited)), "duplicate_visits": len(visited) - len(set(visited)),
            "late_arrivals": late, "over_capacity": int(over_cap), "over_shift": int(over_shift), "per_route": per_route}


# ---------------------------------------------------------------- linehaul fleet sizing

VEHICLES = pd.DataFrame({  # illustrative Indian linehaul options; replace with your contracted rates
    "vehicle": ["LCV 1.5t", "14ft 4t", "19ft 7t", "32ft MXL 15t"],
    "cap_kg": [1500, 4000, 7000, 15000],
    "cap_m3": [9, 20, 34, 60],
    "inr_per_km": [22, 32, 42, 60],
})


def cheapest_fleet(weight_kg: float, volume_m3: float, vehicles: pd.DataFrame = VEHICLES, max_each: int = 6) -> dict:
    """Cheapest mix of vehicle types that carries the load (weight AND volume), by exhaustive search over small counts."""
    counts = np.array(list(itertools.product(range(max_each + 1), repeat=len(vehicles))))
    ok = (counts @ vehicles.cap_kg.values >= weight_kg) & (counts @ vehicles.cap_m3.values >= volume_m3)
    if not ok.any():
        raise ValueError("load exceeds the largest fleet mix considered; raise max_each")
    cost = counts @ vehicles.inr_per_km.values
    best = counts[ok][np.argmin(cost[ok])]
    return {"mix": dict(zip(vehicles.vehicle, best.tolist())), "inr_per_km": float(cost[ok].min()),
            "cap_kg": float(best @ vehicles.cap_kg.values), "cap_m3": float(best @ vehicles.cap_m3.values)}


def load_factor(weight_kg, volume_m3, cap_kg, cap_m3) -> float:
    """Binding utilisation: whichever of weight or cube fills the vehicle first."""
    return float(max(weight_kg / cap_kg, volume_m3 / cap_m3))
