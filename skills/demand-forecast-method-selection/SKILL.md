---
name: demand-forecast-method-selection
description: Use when the user wants to forecast SKU demand, pick a forecasting method, compare forecast accuracy, or asks why one method is used for every SKU. Covers demand classification (ADI/CV², smooth/erratic/intermittent/lumpy), exponential smoothing, Holt-Winters, Croston/SBA, TSB, rolling-origin back-tests, WAPE, bias and tracking signal.
---

# Demand forecast method selection

## Steps
1. **Build the target from demand, not shipments.** Add recorded lost sales back to units sold. If stockouts aren't recorded, flag the zero-stock days and exclude them from fitting.
2. **Aggregate to the planning bucket** (usually SKU × week). Daily data looks intermittent even when weekly demand is smooth.
3. **Classify** each SKU with `scops.forecasting.classify_demand`: ADI < 1.32 and CV² < 0.49 is smooth; otherwise erratic, intermittent or lumpy.
4. **Candidates by pattern**: smooth/erratic → SES, Holt-Winters (multiplicative season, damped trend) when there are 2 or more full seasons; intermittent/lumpy → Croston-SBA, TSB.
5. **Back-test** with `select_method` (rolling origin, horizon = replenishment lead time, ≥ 6 origins). Always include the 4-week average as a baseline, and let it win if it does.
6. **Report** volume-weighted accuracy (1 − WAPE) and bias by domain, against the baseline. Show the per-SKU winner table.

## Guardrails
- Never judge a method on in-sample fit.
- Do not report accuracy only at aggregate level; SKU-level WAPE is what drives inventory.
- Persistent bias above ±5%, or a tracking signal outside ±4, needs a root cause (promo not flagged, distribution change), not just a re-fit.
- For lumpy B2B or project demand (IT hardware), say plainly that statistical forecasts are a sanity check and the pipeline is the plan.

## Output
A table per SKU: pattern, chosen method, back-test WAPE, baseline WAPE, value add. Then a short summary of where the method adds value and where it doesn't.

## Setup
The steps call the `scops` Python package. If `import scops` fails, **ask the user before installing**, then run
`pip install "scops @ git+https://github.com/AdithyaKrishna3022/SupplyChain-Ops"` (add `[transformer]` only for the Transformer forecaster).
If installing isn't possible, implement the same formulas inline: the docstrings in `src/scops/` give them.

## Data handling
- Work only on files the user points to, locally. Never upload their data or send it to a web service.
- Never read or print `.env` files, keys, tokens or credentials; the analysis never needs them.
- Don't copy customer names, phone numbers or emails into outputs; aggregate or use IDs.
