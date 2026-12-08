---
name: supplier-scorecard
description: Use when the user wants to rate suppliers, vendors, co-packers or delivery partners, decide who gets urgent orders, prepare a supplier QBR, or understand lead-time reliability. Covers OTIF, lead-time level and variability, quality reject rate, weighted scoring, tiers and out-of-sample validation.
---

# Supplier scorecard

## Steps
1. From PO lines compute per supplier: on-time rate, in-full rate, OTIF, mean lead time, lead-time CV and reject rate (`scops.scoring.supplier_scorecard`).
2. **Normalise lead time within origin** (domestic vs import) by passing the suppliers table, so ocean transit isn't counted as poor performance.
3. Weighted score 0–100 (default: on-time 35, in-full 20, lead-time level 15, lead-time stability 20, quality 10) → tiers A-preferred ≥ 75, B-regular, C-watch < 50.
4. **Validate out of sample**: score on an earlier period and check the rank correlation with on-time performance in the next one. If it is under ~0.3, revisit the weights.
5. **Routing rule** (`route_order`): urgent orders of ≤ 50 cases go to the most reliable supplier in the domain; bulk orders stay with the regular supplier.

## Guardrails
- Exclude suppliers with too few POs (`min_pos`) from tiering, and list them separately.
- Show the components, not just the score; suppliers need to know what to fix.
- Agree a dispute process for late deliveries the buyer caused (late PO, changed date) before you use scores commercially.

## Setup
The steps call the `scops` Python package. If `import scops` fails, **ask the user before installing**, then run
`pip install "scops @ git+https://github.com/AdithyaKrishna3022/SupplyChain-Ops"` (add `[transformer]` only for the Transformer forecaster).
If installing isn't possible, implement the same formulas inline: the docstrings in `src/scops/` give them.

## Data handling
- Work only on files the user points to, locally. Never upload their data or send it to a web service.
- Never read or print `.env` files, keys, tokens or credentials; the analysis never needs them.
- Don't copy customer names, phone numbers or emails into outputs; aggregate or use IDs.
