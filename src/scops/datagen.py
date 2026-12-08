"""Synthetic data generator for the SupplyChain-Ops playbook.

Every number here is generated. Pack sizes, shelf lives, HSN codes, tax rates and
price bands are set to realistic public ranges for India; nothing comes from any
real company's systems.

Run: python scripts/generate_data.py   (writes data/*.csv)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scops.network import haversine_km

START, END = "2023-01-01", "2025-12-31"

# category -> (domain, hsn, gst_rate, mrp_range_inr, case_pack_choices, shelf_life_days, unit_cube_cm3, demand_pattern)
# GST: rates after the 22-Sep-2025 rationalisation as reported publicly; verify against CBIC before filing.
CATALOG = {
    # confectionery (lead domain)
    "Chocolate-coated cake (pie)": ("confectionery", "1905", 0.05, (10, 60), (12, 24, 36), 270, 180, "smooth"),
    "Hard-boiled candy":           ("confectionery", "1704", 0.05, (1, 50), (50, 100, 150), 365, 90, "smooth"),
    "Chewy toffee":                ("confectionery", "1704", 0.05, (5, 40), (48, 96), 300, 110, "smooth"),
    "Gummies & jellies":           ("confectionery", "1704", 0.05, (10, 99), (24, 48), 365, 160, "erratic"),
    "Lollipop":                    ("confectionery", "1704", 0.05, (2, 25), (50, 100), 365, 70, "smooth"),
    "Milk chocolate bar":          ("confectionery", "1806", 0.05, (10, 200), (24, 48, 72), 300, 140, "erratic"),
    "Chewing gum":                 ("confectionery", "1704", 0.05, (2, 30), (60, 120), 450, 40, "smooth"),
    "Festive gift box":            ("confectionery", "1806", 0.05, (199, 799), (6, 12), 240, 2400, "lumpy"),
    # FMCG food & personal care
    "Cream biscuits":              ("fmcg", "1905", 0.05, (10, 40), (48, 96), 240, 260, "smooth"),
    "Namkeen snack":               ("fmcg", "2106", 0.05, (10, 99), (30, 60), 150, 900, "smooth"),
    "Instant noodles":             ("fmcg", "1902", 0.05, (14, 96), (48, 96), 270, 420, "smooth"),
    "Carbonated soft drink 250ml": ("fmcg", "2202", 0.40, (20, 45), (24, 30), 180, 260, "erratic"),
    "Toothpaste":                  ("fmcg", "3306", 0.05, (20, 150), (72, 144), 730, 210, "smooth"),
    # cosmetics & beauty
    "Lipstick":                    ("cosmetics", "3304", 0.18, (149, 899), (72, 144), 1095, 25, "erratic"),
    "Mascara":                     ("cosmetics", "3304", 0.18, (199, 749), (72, 144), 730, 30, "erratic"),
    "Nail polish":                 ("cosmetics", "3304", 0.18, (79, 399), (96, 144), 1095, 20, "erratic"),
    "Kajal / eyeliner":            ("cosmetics", "3304", 0.18, (99, 349), (96, 144), 1095, 15, "smooth"),
    "Compact powder":              ("cosmetics", "3304", 0.18, (149, 599), (48, 96), 1095, 90, "intermittent"),
    "Lip balm":                    ("cosmetics", "3304", 0.18, (79, 299), (96, 144), 730, 15, "smooth"),
    "Foundation":                  ("cosmetics", "3304", 0.18, (299, 999), (48, 72), 912, 60, "intermittent"),
    # IT / data-centre hardware & software
    "2U rack server":              ("it_hardware", "8471", 0.18, (450000, 1800000), (1,), 3650, 65000, "lumpy"),
    "1U rack server":              ("it_hardware", "8471", 0.18, (300000, 1100000), (1,), 3650, 36000, "lumpy"),
    "All-flash storage node":      ("it_hardware", "8471", 0.18, (1500000, 6000000), (1,), 3650, 90000, "lumpy"),
    "25GbE top-of-rack switch":    ("it_hardware", "8517", 0.18, (350000, 1400000), (1,), 3650, 30000, "lumpy"),
    "NVMe SSD 3.84TB":             ("it_hardware", "8523", 0.18, (45000, 120000), (5, 10), 3650, 500, "intermittent"),
    "DDR5 RDIMM 64GB":             ("it_hardware", "8473", 0.18, (18000, 45000), (10, 20), 3650, 150, "intermittent"),
    "Hypervisor licence (per CPU)":("it_software", "9973", 0.18, (60000, 250000), (1,), 365, 0, "lumpy"),
    "Backup software subscription":("it_software", "9973", 0.18, (40000, 300000), (1,), 365, 0, "lumpy"),
}
SKUS_PER_CATEGORY = {"confectionery": 8, "fmcg": 6, "cosmetics": 6, "it_hardware": 3, "it_software": 3}
# long-tail and gifting categories sell far less volume than everyday packs
VOLUME_MULT = {"Festive gift box": 0.06, "Compact powder": 0.25, "Foundation": 0.25, "Lipstick": 0.6, "Mascara": 0.6}
BASE_DAILY = {"confectionery": 900, "fmcg": 700, "cosmetics": 120, "it_hardware": 0.05, "it_software": 0.025}


def make_skus(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for cat, (domain, hsn, gst, (lo, hi), packs, shelf, cube, pattern) in CATALOG.items():
        prefix = {"confectionery": "CF", "fmcg": "FM", "cosmetics": "CS", "it_hardware": "HW", "it_software": "SW"}[domain]
        for i in range(SKUS_PER_CATEGORY[domain]):
            mrp = float(np.round(rng.uniform(lo, hi), -1 if hi > 1000 else 0))
            cost_ratio = rng.uniform(0.45, 0.62) if domain in ("confectionery", "fmcg", "cosmetics") else rng.uniform(0.70, 0.85)
            rows.append({
                "sku_id": f"{prefix}-{len([r for r in rows if r['domain'] == domain]) + 1:03d}",
                "sku_name": f"{cat} #{i + 1}",
                "domain": domain, "category": cat, "hsn_code": hsn, "gst_rate": gst,
                "mrp_inr": max(mrp, 1.0), "unit_cost_inr": round(max(mrp, 1.0) * cost_ratio, 2),
                "case_pack": int(rng.choice(packs)), "shelf_life_days": shelf,
                "unit_cube_cm3": cube, "demand_pattern": pattern,
                "temperature_zone": "cool_18_22C" if cat in ("Milk chocolate bar", "Festive gift box") else "ambient",
                "base_daily_units": BASE_DAILY[domain] * VOLUME_MULT.get(cat, 1.0) * rng.lognormal(0, 0.6),
            })
    return pd.DataFrame(rows)


def _festive_multiplier(dates: pd.DatetimeIndex, domain: str) -> np.ndarray:
    """Diwali/wedding season lift for consumer goods; fiscal year-end (March) budget flush for IT."""
    m = np.ones(len(dates))
    doy = dates.dayofyear.values
    if domain == "it_hardware" or domain == "it_software":
        m[dates.month == 3] *= 2.4      # FY-end spend
        m[dates.month == 9] *= 1.4      # H1 close
        return m
    # festive window: roughly early Oct to mid Nov (approximation, Diwali moves year to year)
    m *= 1 + 0.9 * np.exp(-0.5 * ((doy - 305) / 14) ** 2)
    m[(dates.month == 12) & (dates.day >= 20)] *= 1.35  # Christmas / New Year
    if domain == "confectionery":
        m[dates.month.isin([4, 5])] *= 0.85  # summer heat dip for chocolate
        m[(dates.month == 2) & (dates.day.isin(range(7, 15)))] *= 1.6  # Valentine's week
    if domain == "cosmetics":
        m[dates.month.isin([11, 12, 1, 2])] *= 1.15  # wedding season
    return m


def make_daily_sales(skus: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    dates = pd.date_range(START, END, freq="D")
    t = np.arange(len(dates))
    dow = np.array([1.0, 0.92, 0.95, 0.98, 1.05, 1.25, 1.15])[dates.dayofweek]
    frames = []
    for s in skus.itertuples():
        consumer = s.domain in ("confectionery", "fmcg", "cosmetics")
        trend = 1 + rng.normal(0.12, 0.15) * t / len(t)
        mean = s.base_daily_units * trend * _festive_multiplier(dates, s.domain) * (dow if consumer else 1)
        # promos are planned into peaks (festive, year end), which is why naive lift reads overstate them
        promo = (rng.random(len(dates)) < 0.035 * _festive_multiplier(dates, s.domain) ** 1.5) & consumer
        promo = np.convolve(promo, np.ones(5), "same") > 0  # promos run ~5 days
        mean = mean * np.where(promo, rng.uniform(1.3, 1.8), 1.0)
        if s.demand_pattern == "smooth":
            units = rng.poisson(np.maximum(mean * rng.gamma(40, 1 / 40, len(t)), 0))
        elif s.demand_pattern == "erratic":  # week-level shocks (trade loading, influencer spikes)
            shock = np.repeat(rng.gamma(2.5, 1 / 2.5, len(t) // 7 + 1), 7)[:len(t)]
            units = rng.poisson(np.maximum(mean * shock, 0))
        elif s.demand_pattern == "intermittent":  # occasional wholesale / B2B orders
            p_day = 0.07 if consumer else 0.05
            occurs = rng.random(len(t)) < p_day
            units = occurs * rng.poisson(np.maximum(mean / p_day, 0.5))
        else:  # lumpy: rare, big orders
            p = np.clip(mean, 0, 0.9) if not consumer else np.full(len(t), 0.03) * _festive_multiplier(dates, s.domain) ** 2
            occurs = rng.random(len(t)) < p
            size = rng.negative_binomial(2, 0.35, len(t)) + 1 if not consumer else rng.poisson(mean / 0.03)
            units = occurs * size
        stockout = rng.random(len(t)) < (0.015 if consumer else 0.0)
        lost = np.where(stockout, (units * rng.uniform(0.3, 0.9, len(t))).astype(int), 0)
        price = s.mrp_inr * np.where(promo, rng.uniform(0.8, 0.9), 1.0)
        frames.append(pd.DataFrame({
            "date": dates, "sku_id": s.sku_id, "units_sold": units - lost, "lost_sales_units": lost,
            "promo_flag": promo.astype(int), "selling_price_inr": np.round(price, 2), "stockout_flag": stockout.astype(int),
        }))
    df = pd.concat(frames, ignore_index=True)
    df["revenue_inr"] = (df["units_sold"] * df["selling_price_inr"]).round(2)
    return df


def make_suppliers(skus: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    rows, sid = [], 1
    for domain, n in {"confectionery": 9, "fmcg": 6, "cosmetics": 7, "it_hardware": 4, "it_software": 2}.items():
        for _ in range(n):
            imported = domain.startswith("it_") or rng.random() < 0.15
            rows.append({
                "supplier_id": f"SUP-{sid:03d}", "supplier_name": f"Supplier {sid:03d}", "domain": domain,
                "origin": "import" if imported else "domestic",
                "promised_lead_time_days": int(rng.integers(35, 75) if imported else rng.integers(3, 14)),
                "reliability": rng.beta(9, 2),  # hidden truth used only to simulate POs
                "min_order_value_inr": int(rng.choice([25000, 50000, 100000, 500000])),
            })
            sid += 1
    return pd.DataFrame(rows)


def make_purchase_orders(skus: pd.DataFrame, sup: pd.DataFrame, sales: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    weekly = sales.groupby(["sku_id", pd.Grouper(key="date", freq="W-MON")])["units_sold"].sum().reset_index()
    rows, po = [], 1
    sup_by_domain = {d: g for d, g in sup.groupby("domain")}
    for s in skus.itertuples():
        pool = sup_by_domain[s.domain]
        # one primary supplier (~80% of POs) and one backup of the same origin type
        primary = pool.iloc[rng.integers(len(pool))]
        same = pool[(pool.origin == primary.origin) & (pool.supplier_id != primary.supplier_id)]
        backup = (same if len(same) else pool).iloc[rng.integers(len(same) if len(same) else len(pool))]
        w = weekly[weekly.sku_id == s.sku_id]
        every = 1 if s.domain in ("confectionery", "fmcg") else 3
        for r in w.iloc[::every].itertuples():
            qty = r.units_sold * every
            if qty <= 0:
                continue
            sp = primary if rng.random() < 0.8 else backup
            delay = rng.normal(0, 1.5) + (0 if rng.random() < sp.reliability else rng.gamma(2, 3))
            actual = max(1, int(round(sp.promised_lead_time_days + delay)))
            qty = int(np.ceil(qty / s.case_pack) * s.case_pack)
            received = qty if rng.random() < 0.9 + 0.1 * sp.reliability else int(qty * rng.uniform(0.7, 0.98))
            rows.append({
                "po_id": f"PO-{po:06d}", "sku_id": s.sku_id, "supplier_id": sp.supplier_id,
                "po_date": r.date, "promised_date": r.date + pd.Timedelta(days=int(sp.promised_lead_time_days)),
                "received_date": r.date + pd.Timedelta(days=actual), "ordered_qty": qty, "received_qty": received,
                "quality_rejects": int(rng.binomial(received, (1 - sp.reliability) * 0.02)),
                "unit_cost_inr": round(s.unit_cost_inr * rng.uniform(0.97, 1.03), 2),
            })
            po += 1
    df = pd.DataFrame(rows)
    df["lead_time_days"] = (df.received_date - df.po_date).dt.days
    df["on_time"] = (df.received_date <= df.promised_date).astype(int)
    df["in_full"] = (df.received_qty >= df.ordered_qty).astype(int)
    return df


def make_inventory_batches(skus: pd.DataFrame, pos: pd.DataFrame, rng: np.random.Generator, asof="2025-12-31") -> pd.DataFrame:
    """Batches on hand at the snapshot date, with manufacture and expiry dates (FEFO input)."""
    asof = pd.Timestamp(asof)
    consumer = skus[skus.domain.isin(["confectionery", "fmcg", "cosmetics"])].set_index("sku_id")
    recent = pos[pos.sku_id.isin(consumer.index) & (pos.received_date <= asof)].sort_values("received_date").groupby("sku_id").tail(6)
    rows = []
    for r in recent.itertuples():
        shelf = consumer.loc[r.sku_id, "shelf_life_days"]
        mfg = r.received_date - pd.Timedelta(days=int(rng.integers(7, 60)))
        remaining = int(r.received_qty * rng.uniform(0.05, 0.8))
        if remaining:
            rows.append({"batch_id": f"B-{r.po_id[3:]}", "sku_id": r.sku_id, "mfg_date": mfg,
                         "expiry_date": mfg + pd.Timedelta(days=int(shelf)), "qty_on_hand": remaining,
                         "location_zone": rng.choice(["A-fast", "B-medium", "C-slow", "Cool-room"])})
    # the stock that actually goes to waste: post-festive leftovers and slow cosmetic shades bought in bulk
    for sku_id, m in consumer.iterrows():
        if m.category == "Festive gift box":
            mfg = pd.Timestamp("2025-09-01") + pd.Timedelta(days=int(rng.integers(0, 30)))
            qty = int(m.base_daily_units * rng.uniform(15, 40))
        elif m.demand_pattern == "intermittent" and m.domain == "cosmetics":
            mfg = asof - pd.Timedelta(days=int(m.shelf_life_days - rng.integers(40, 200)))
            qty = int(m.base_daily_units * rng.uniform(60, 150))
        else:
            continue
        rows.append({"batch_id": f"B-OLD-{sku_id}", "sku_id": sku_id, "mfg_date": mfg,
                     "expiry_date": mfg + pd.Timedelta(days=int(m.shelf_life_days)), "qty_on_hand": max(qty, 1),
                     "location_zone": "C-slow"})
    return pd.DataFrame(rows)


def make_order_lines(skus: pd.DataFrame, rng: np.random.Generator, n_orders=12000) -> pd.DataFrame:
    """Outbound customer orders for slotting, batching and Pareto work."""
    consumer = skus[skus.domain.isin(["confectionery", "fmcg", "cosmetics"])].reset_index(drop=True)
    pop = consumer.base_daily_units.values ** 1.4
    pop /= pop.sum()
    channels = ["general_trade", "modern_trade", "ecommerce", "quick_commerce", "wholesale"]
    ch_p = [0.38, 0.17, 0.15, 0.18, 0.12]
    dates = pd.date_range("2025-07-01", END, freq="D")
    rows = []
    for o in range(n_orders):
        ch = rng.choice(channels, p=ch_p)
        n_lines = int(rng.integers(1, 4) if ch == "quick_commerce" else rng.integers(3, 15))
        for idx in rng.choice(len(consumer), size=min(n_lines, len(consumer)), replace=False, p=pop):
            s = consumer.iloc[idx]
            cases = int(max(1, rng.poisson(1 if ch == "quick_commerce" else 4)))
            rows.append({"order_id": f"SO-{o + 1:06d}", "order_date": rng.choice(dates), "channel": ch,
                         "sku_id": s.sku_id, "cases": cases, "units": cases * int(s.case_pack),
                         "ship_to_pincode": int(rng.choice([520010, 520002, 521108, 530016, 500081, 560066, 600040]))})
    return pd.DataFrame(rows)


def make_it_asset_telemetry(rng: np.random.Generator, n_assets=140) -> pd.DataFrame:
    """Daily utilisation for lab / data-centre assets: input for right-sizing and rotation planning."""
    types = ["rack_server", "storage_node", "switch", "gpu_server"]
    dates = pd.date_range("2025-07-01", END, freq="D")
    rows = []
    for a in range(n_assets):
        typ = rng.choice(types, p=[0.55, 0.2, 0.15, 0.1])
        profile = rng.choice(["busy", "normal", "idle", "zombie"], p=[0.25, 0.45, 0.2, 0.1])
        cpu_mu = {"busy": 70, "normal": 40, "idle": 9, "zombie": 2}[profile]
        for d in dates:
            weekday = d.dayofweek < 5
            cpu = float(np.clip(rng.normal(cpu_mu * (1 if weekday else 0.6), 6), 0, 100))
            rows.append({"asset_id": f"AST-{a + 1:04d}", "asset_type": typ, "product_line": f"PL-{a % 5 + 1}",
                         "date": d, "cpu_util_pct": round(cpu, 1),
                         "mem_util_pct": round(float(np.clip(cpu * rng.uniform(0.8, 1.4) + 10, 0, 100)), 1),
                         "idle_hours": round(float(np.clip(24 - cpu / 100 * 24 * rng.uniform(1, 2.5), 0, 24)), 1),
                         "logins": int(rng.poisson({"busy": 20, "normal": 8, "idle": 1, "zombie": 0.05}[profile])),
                         "power_kw": round({"rack_server": 0.45, "storage_node": 0.8, "switch": 0.25, "gpu_server": 1.8}[typ] * (0.4 + cpu / 160), 3),
                         "annual_support_inr": {"rack_server": 90000, "storage_node": 240000, "switch": 60000, "gpu_server": 300000}[typ]})
    return pd.DataFrame(rows)


def make_ab_test(rng: np.random.Generator, n=40000) -> pd.DataFrame:
    """Catalogue-page experiment on a B2B / D2C storefront: control vs new listing layout."""
    variant = rng.choice(["control", "treatment"], size=n)
    seen = rng.random(n) < np.where(variant == "treatment", 0.62, 0.52)
    conv = seen & (rng.random(n) < np.where(variant == "treatment", 0.071, 0.066))
    aov = np.where(conv, rng.lognormal(6.2, 0.5, n), 0)
    return pd.DataFrame({"session_id": np.arange(1, n + 1), "variant": variant, "saw_catalogue": seen.astype(int),
                         "converted": conv.astype(int), "order_value_inr": aov.round(2),
                         "device": rng.choice(["mobile", "desktop"], size=n, p=[0.78, 0.22])})


def make_locations(rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Candidate DC sites and demand nodes (cities) for the network-design LP."""
    cities = {  # name: (lat, lon, relative demand weight)
        "Bengaluru": (12.97, 77.59, 1.0), "Chennai": (13.08, 80.27, 0.8), "Hyderabad": (17.39, 78.49, 0.85),
        "Vijayawada": (16.51, 80.65, 0.35), "Visakhapatnam": (17.69, 83.22, 0.3), "Mumbai": (19.08, 72.88, 1.2),
        "Pune": (18.52, 73.86, 0.6), "Delhi NCR": (28.61, 77.21, 1.3), "Jaipur": (26.91, 75.79, 0.35),
        "Lucknow": (26.85, 80.95, 0.4), "Kolkata": (22.57, 88.36, 0.75), "Bhubaneswar": (20.30, 85.82, 0.25),
        "Ahmedabad": (23.02, 72.57, 0.55), "Indore": (22.72, 75.86, 0.3), "Nagpur": (21.15, 79.09, 0.3),
        "Kochi": (9.93, 76.27, 0.35), "Coimbatore": (11.02, 76.96, 0.3), "Patna": (25.59, 85.14, 0.3),
        "Guwahati": (26.14, 91.74, 0.2), "Chandigarh": (30.73, 76.78, 0.25),
    }
    demand = pd.DataFrame([{"city": c, "lat": v[0], "lon": v[1], "annual_cases": int(v[2] * 120000 * rng.uniform(0.9, 1.1))} for c, v in cities.items()])
    sites = demand[demand.city.isin(["Bengaluru", "Hyderabad", "Mumbai", "Delhi NCR", "Kolkata", "Nagpur", "Vijayawada", "Ahmedabad"])][["city", "lat", "lon"]].copy()
    sites["fixed_cost_inr_yr"] = (rng.uniform(1.2e7, 2.4e7, len(sites))).round(-5)
    sites["capacity_cases_yr"] = rng.choice([600000, 900000, 1200000], len(sites))
    return sites.reset_index(drop=True), demand


# ------------------------------------------------------------------ parcel network (express logistics)
HUBS = {"Bengaluru": (12.97, 77.59, 1.0), "Hyderabad": (17.39, 78.49, 0.8), "Chennai": (13.08, 80.27, 0.75),
        "Mumbai": (19.08, 72.88, 1.25), "Delhi NCR": (28.61, 77.21, 1.35), "Kolkata": (22.57, 88.36, 0.7)}
REMOTE = {"Guwahati", "Patna", "Bhubaneswar"}           # thin lanes, weaker last-mile network
NE_MONSOON = {"Chennai", "Kolkata", "Bhubaneswar", "Visakhapatnam", "Vijayawada"}  # Oct-Dec rain disruption


def make_hub_daily_volume(rng: np.random.Generator) -> pd.DataFrame:
    """Shipments picked up per hub per day, 2023-2025, with an online-sale spike and the Diwali peak."""
    dates = pd.date_range(START, END, freq="D")
    t = np.arange(len(dates))
    dow = np.array([1.1, 1.05, 1.0, 1.0, 1.05, 0.9, 0.35])[dates.dayofweek]  # Sunday pickups are thin
    sale = 1 + 0.8 * np.exp(-0.5 * ((dates.dayofyear.values - 278) / 3.0) ** 2)  # early-October sale week
    rows = []
    for hub, (_, _, w) in HUBS.items():
        mean = 215 * w * (1 + 0.25 * t / len(t)) * dow * _festive_multiplier(dates, "fmcg") * sale
        vol = rng.poisson(mean * rng.gamma(60, 1 / 60, len(t)))
        q3_p95 = np.percentile(vol[(dates >= "2025-07-01") & (dates < "2025-10-01")], 95)
        rows.append(pd.DataFrame({"date": dates, "hub": hub, "shipments": vol,
                                  "sort_capacity": int(round(q3_p95 * 1.2, -1))}))  # sized for busy normal days, not the festive peak
    return pd.concat(rows, ignore_index=True)


def make_parcel_shipments(hub_vol: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Every shipment picked up in Q4 2025: lane, service, weight, promise, actual delivery, exceptions, freight."""
    cities = make_locations(np.random.default_rng(0))[1].set_index("city")  # same 20 destination cities as notebook 08
    q4 = hub_vol[hub_vol.date >= "2025-10-01"]
    rain = {d: rng.random() < 0.3 for d in q4.date.unique()}
    out = []
    for r in q4.itertuples():
        n = int(r.shipments)
        if n == 0:
            continue
        load = r.shipments / r.sort_capacity
        dest = rng.choice(cities.index, size=n, p=(cities.annual_cases / cities.annual_cases.sum()).values)
        hl = HUBS[r.hub]
        km = 1.3 * haversine_km(hl[0], hl[1], cities.lat[dest].values, cities.lon[dest].values) + 15
        express = rng.random(n) < 0.35
        b2b = rng.random(n) < 0.3
        pieces = np.where(b2b, rng.integers(2, 41, n), 1)
        kg_piece = np.where(b2b, rng.uniform(6, 25, n), rng.lognormal(0.3, 0.8, n).clip(0.1, 15))
        actual_kg = pieces * kg_piece
        cm3_piece = kg_piece * rng.uniform(3500, 9000, n)  # light, bulky e-com boxes push volumetric weight up
        volume_m3 = pieces * cm3_piece / 1e6
        chargeable = np.maximum(actual_kg, volume_m3 * 1e6 / 5000)
        hour = np.clip(rng.normal(15, 2.5, n), 9, 21).round(1)
        transit = np.where(express, 1 + (km > 1000), 2 + km // 700).astype(int)
        remote = np.isin(dest, list(REMOTE))
        wet = np.isin(dest, list(NE_MONSOON)) & rain[r.date]
        # what actually drives lateness (the risk model has to discover this)
        drivers = np.column_stack([
            2.4 * max(load - 0.95, 0) + 0 * km,             # hub over sort capacity -> missed linehaul
            0.9 * (hour >= 18),                              # picked up after linehaul cut-off
            0.35 * km / 1000 + 0.5 * express,                # long lanes, tight express promise
            0.8 * remote,                                    # weak last-mile network
            0.9 * wet,                                       # rain disruption
            1.0 * (~b2b) * rng.random(n) ** 3,               # consignee not available (mostly unpredictable)
            0.3 * (pieces > 20),                             # multi-piece shipments split in transit
        ])
        logit = -3.6 + drivers.sum(1) + 0.5 * (r.date.dayofweek == 5) + rng.normal(0, 0.3, n)
        late = rng.random(n) < 1 / (1 + np.exp(-logit))
        cause = np.array(["missed linehaul", "missed linehaul", "transit delay", "remote delivery area",
                          "weather", "consignee not available", "shipment split"])[drivers.argmax(1)]
        delay = np.where(late, rng.geometric(0.6, n), 0)
        early = np.where(~late & (transit > 1), -(rng.random(n) < 0.25).astype(int), 0)
        promised = r.date + pd.to_timedelta(transit, unit="D")
        delivered = promised + pd.to_timedelta(delay + early, unit="D") + pd.to_timedelta(rng.uniform(10, 19, n), unit="h")
        attempts = np.where(late & (cause == "consignee not available"), rng.integers(2, 4, n), 1)
        zone_rate = np.select([km < 300, km < 1000], [32.0, 46.0], 62.0) * np.where(express, 1.6, 1.0)
        out.append(pd.DataFrame({
            "pickup_ts": r.date + pd.to_timedelta(hour, unit="h"), "origin_hub": r.hub, "dest_city": dest,
            "service": np.where(express, "express", "standard"), "segment": np.where(b2b, "B2B", "B2C"),
            "pieces": pieces, "actual_kg": actual_kg.round(2), "volume_m3": volume_m3.round(4),
            "chargeable_kg": chargeable.round(2), "lane_km": km.round(0), "promised_date": promised,
            "delivered_ts": delivered.round("min"), "attempts": attempts,
            "exception": np.where(late, cause, "none"), "freight_inr": np.maximum(chargeable * zone_rate, 60).round(2)}))
    df = pd.concat(out, ignore_index=True).sort_values("pickup_ts").reset_index(drop=True)
    df.insert(0, "shipment_id", [f"SH-{i:07d}" for i in range(1, len(df) + 1)])
    df["on_time"] = (df.delivered_ts.dt.normalize() <= df.promised_date).astype(int)
    return df


def make_last_mile_day(rng: np.random.Generator, n_stops: int = 220) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One delivery day out of a Bengaluru station: stops with time windows, and the available vans.

    Times are minutes after 09:00; the shift ends at 19:00 (600 min)."""
    areas = [(12.935, 77.624), (12.912, 77.638), (12.971, 77.641), (12.957, 77.701), (12.926, 77.676), (12.898, 77.585)]
    k = rng.integers(len(areas), size=n_stops)
    lat = np.array([areas[i][0] for i in k]) + rng.normal(0, 0.012, n_stops)
    lon = np.array([areas[i][1] for i in k]) + rng.normal(0, 0.012, n_stops)
    kind = rng.choice(["anytime", "business_am", "business_pm"], size=n_stops, p=[0.6, 0.25, 0.15])
    tw_start = np.select([kind == "business_am", kind == "business_pm"], [0, 300], 0)
    tw_end = np.select([kind == "business_am", kind == "business_pm"], [240, 540], 570)
    parcels = rng.integers(1, 7, n_stops)
    stops = pd.DataFrame({"stop_id": [f"ST-{i:03d}" for i in range(1, n_stops + 1)], "lat": lat.round(5), "lon": lon.round(5),
                          "parcels": parcels, "window": kind, "tw_start": tw_start, "tw_end": tw_end,
                          "service_min": 3 + parcels})
    fleet = pd.DataFrame({"van_id": [f"VAN-{i:02d}" for i in range(1, 17)], "capacity_parcels": 80})
    return stops, fleet


def generate_all(seed: int = 42) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    skus = make_skus(rng)
    sales = make_daily_sales(skus, rng)
    sup = make_suppliers(skus, rng)
    pos = make_purchase_orders(skus, sup, sales, rng)
    sites, demand = make_locations(rng)
    return {
        "sku_master": skus.drop(columns=["base_daily_units"]).round(2),
        "daily_sales": sales,
        "suppliers": sup.drop(columns=["reliability"]),
        "purchase_orders": pos,
        "inventory_batches": make_inventory_batches(skus, pos, rng),
        "order_lines": make_order_lines(skus, rng),
        "it_asset_telemetry": make_it_asset_telemetry(rng),
        "ab_test_sessions": make_ab_test(rng),
        "dc_candidate_sites": sites,
        "demand_nodes": demand,
        **_parcel_network(rng),
    }


def _parcel_network(rng: np.random.Generator) -> dict[str, pd.DataFrame]:
    hub_vol = make_hub_daily_volume(rng)
    stops, fleet = make_last_mile_day(rng)
    return {"hub_daily_volume": hub_vol, "parcel_shipments": make_parcel_shipments(hub_vol, rng),
            "last_mile_stops": stops, "last_mile_fleet": fleet}
