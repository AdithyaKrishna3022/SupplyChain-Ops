---
name: parcel-otd-and-routing
description: Use when the user asks about on-time delivery (OTD) for parcels or freight, why shipments are late, predicting late deliveries, hub or sort-centre peak capacity, last-mile route planning with time windows, van counts, or linehaul truck load factor and lane consolidation.
---

# Parcel OTD, late-risk and routing

## Steps
1. **OTD table** by lane, hub and service with `scops.logistics.otd_table` (Wilson 95% interval). Rank causes with `late_rate_differs` (chi-square) and use Cramér's V for effect size; at parcel volumes everything is significant.
2. **Exception Pareto** of late shipments by reason code, and the average days late.
3. **Late-risk model** from features known at pickup only (lane, service, weight, pieces, pickup hour, weekday, hub load that day). Split by time, never randomly. Compare logistic regression with gradient boosting on ROC-AUC, PR-AUC, Brier and the share of late shipments caught in the top 10/20% (`capture_at_top`). Check calibration.
4. **Peak capacity**: forecast hub volume from last year's same weekday × recent growth; compare P50 and P90 plans against sort capacity in shift-days, and report shortfall days against unused shifts.
5. **Last-mile routing**: `solve_vrptw(stops, fleet, depot)` (OR-Tools, capacity + time windows) against `nearest_neighbour_routes`. Report km, vans, load factor, and confirm zero late arrivals, over-capacity routes and duplicate visits.
6. **Linehaul**: per lane-day, `cheapest_fleet(kg, m3)` vs a fixed truck type; `load_factor` uses whichever of weight or cube binds. Consolidate thin lanes only where a one-day delay is acceptable (standard service).

## Guardrails
- Say plainly when a model is only moderately predictive; a 2x lift at the top of the list can still be worth acting on.
- Vehicle rates and capacities in `VEHICLES` are illustrative: ask for contracted rates before quoting savings.
- Routing solutions depend on the solver time limit; re-run with a longer limit before committing to a fleet size.

## Setup
The steps call the `scops` Python package. If `import scops` fails, **ask the user before installing**, then run
`pip install "scops @ git+https://github.com/AdithyaKrishna3022/SupplyChain-Ops"` (add `[routing]` for the OR-Tools route solver).
If installing isn't possible, implement the same formulas inline: the docstrings in `src/scops/` give them.

## Data handling
- Work only on files the user points to, locally. Never upload their data or send it to a web service.
- Never read or print `.env` files, keys, tokens or credentials; the analysis never needs them.
- Don't copy customer names, phone numbers or emails into outputs; aggregate or use IDs.
