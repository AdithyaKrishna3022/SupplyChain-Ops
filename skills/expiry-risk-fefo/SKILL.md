---
name: expiry-risk-fefo
description: Use when the user asks which stock will expire, how much write-off to expect, how to handle near-expiry or aged stock, FEFO rules, minimum remaining shelf life for modern trade or quick commerce, or what to do with leftover festive stock.
---

# Expiry risk with FEFO projection

## Steps
1. Batches on hand with expiry dates, plus a current daily sales rate per SKU (recent 8–12 weeks, demand-based).
2. `scops.inventory.expiry_risk(batches, rate, asof, min_rsl_days)`: consumes batches earliest-expiry-first and returns at-risk units per batch. Set `min_rsl_days` to the strictest customer's minimum remaining shelf life.
3. Value at cost, then rank.
4. Action by days to expiry: < 0 quarantine and write off; < 45 liquidate (staff sale, donation, clearance); 45–120 promo or push to GT/quick commerce; > 120 transfer to a faster DC or channel.
5. Report the total at-risk value and its trend week on week, along with the top 10 batches and their owners.

## Guardrails
- Expired food must be physically segregated and destroyed with records; it never goes back into saleable stock.
- Fix the cause, not just the batch: over-buying (order quantities above the shelf-life cap) and late festive production cause most write-offs.

## Setup
The steps call the `scops` Python package. If `import scops` fails, **ask the user before installing**, then run
`pip install "scops @ git+https://github.com/AdithyaKrishna3022/SupplyChain-Ops"` (add `[transformer]` only for the Transformer forecaster).
If installing isn't possible, implement the same formulas inline: the docstrings in `src/scops/` give them.

## Data handling
- Work only on files the user points to, locally. Never upload their data or send it to a web service.
- Never read or print `.env` files, keys, tokens or credentials; the analysis never needs them.
- Don't copy customer names, phone numbers or emails into outputs; aggregate or use IDs.
