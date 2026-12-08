---
name: safety-stock-and-reorder
description: Use when the user asks how much safety stock to hold, when to reorder, for a Monte Carlo reorder point, how much to order, what service level to target, or why a SKU keeps stocking out or overstocking. Covers ABC-XYZ service targets, safety stock with demand and lead-time variability, reorder points, EOQ with case-pack, MOQ and shelf-life caps, and (s, Q) simulation.
---

# Safety stock and reorder policy

## Steps
1. **Segment** with `scops.inventory.abc_xyz` and set service targets with `service_level_for` (A 98%, B 95%, C 90%, −2 points for Z).
2. **Demand inputs per day**: mean demand, and the standard deviation of **forecast error** (not raw demand; seasonality is in the forecast already).
3. **Lead-time inputs** from received POs in the last 12 months: mean and standard deviation in days, per SKU and supplier.
4. `safety_stock(sl, d, σ_e, LT, σ_LT)` → `reorder_point(d, LT, SS)`.
5. `eoq(D, S, unit_cost, holding_rate)` → `round_to_case(q, case_pack, moq)`; cap perishables at about 1/3 of shelf life × daily demand.
6. **Monte Carlo check** with `mc_reorder_point(mean_daily, forecast_errors, observed_lead_times, service_level)`: it samples real lead times and forecast errors instead of assuming a bell curve. Use it for intermittent, lumpy or erratic SKUs and for import lead times; keep the formula for smooth SKUs if both meet the target.
7. **Simulate** the policy with `simulate_sq` on the last 6 months of actual demand and compare it with the current rule: fill rate *and* average stock.
8. Show the **service vs stock curve** for a few A SKUs so the business chooses the trade-off.

## Guardrails
- State the assumptions: order cost, holding rate, service target definition (cycle service level vs fill rate).
- A policy that hits 100% fill with 10× stock is a bad policy; report both sides.
- Flag SKUs where the shelf-life cap binds: the order quantity, not safety stock, is the problem there.

## Setup
The steps call the `scops` Python package. If `import scops` fails, **ask the user before installing**, then run
`pip install "scops @ git+https://github.com/AdithyaKrishna3022/SupplyChain-Ops"` (add `[transformer]` only for the Transformer forecaster).
If installing isn't possible, implement the same formulas inline: the docstrings in `src/scops/` give them.

## Data handling
- Work only on files the user points to, locally. Never upload their data or send it to a web service.
- Never read or print `.env` files, keys, tokens or credentials; the analysis never needs them.
- Don't copy customer names, phone numbers or emails into outputs; aggregate or use IDs.
