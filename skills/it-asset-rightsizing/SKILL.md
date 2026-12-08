---
name: it-asset-rightsizing
description: Use when the user wants to find idle or under-used servers, storage or network gear, reduce data-centre or lab running costs, reclaim assets, or compare buying new hardware against rotating existing kit for new projects.
---

# IT asset right-sizing and rotation

## Steps
1. Daily telemetry per asset: CPU %, memory %, idle hours, logins, power, annual support cost (`it_asset_telemetry.csv` shows the shape).
2. `scops.scoring.asset_rightsizing` flags assets as **zombie_reclaim** (mean CPU < 5% and almost no logins) or **underused_rotate** (p95 CPU < 25%, or long idle with few logins). Use p95, not the mean, so weekly batch jobs aren't missed.
3. Estimate avoidable running cost: power (kW × 24 × 365 × tariff) + annual support.
4. **Send the list to asset owners for confirmation** and record their answer. Plan with only the assets they release (assume ~70% until confirmed).
5. Match next period's project requests to released assets of the same type; buy only the shortfall, and report CapEx under full purchase vs the rotation plan.

## Guardrails
- Never power down or wipe anything on the basis of the flag alone.
- Check contractual constraints (leases, support terms, data-retention holds) before reassigning.
- Dispose of end-of-life kit through an authorised e-waste recycler, with data destruction certificates.

## Setup
The steps call the `scops` Python package. If `import scops` fails, **ask the user before installing**, then run
`pip install "scops @ git+https://github.com/AdithyaKrishna3022/SupplyChain-Ops"` (add `[transformer]` only for the Transformer forecaster).
If installing isn't possible, implement the same formulas inline: the docstrings in `src/scops/` give them.

## Data handling
- Work only on files the user points to, locally. Never upload their data or send it to a web service.
- Never read or print `.env` files, keys, tokens or credentials; the analysis never needs them.
- Don't copy customer names, phone numbers or emails into outputs; aggregate or use IDs.
