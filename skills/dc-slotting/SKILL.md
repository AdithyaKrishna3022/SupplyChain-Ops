---
name: dc-slotting
description: Use when the user asks where to place SKUs in a warehouse, how to cut picker walking, how to re-slot before festive season, which SKUs to cross-dock, or wants a Pareto/ABC analysis of a DC. Covers picks-per-cube ranking, zone assignment, travel estimates and festive cross-dock candidates.
---

# DC slotting

## Steps
1. From order lines, count **picks** (distinct orders per SKU), not units, over a representative period (exclude one-off bulk orders).
2. Join the case pack and unit cube from the item master; compute case cube and **picks per litre** (`scops.network.velocity_slotting`).
3. Assign zones by rank: top ~20% to A-fast (nearest dispatch), next 30% to B, rest to C. Respect physical rules: heavy cases low, the cool room for chocolate, the cage for high-value cosmetics.
4. Estimate travel before and after with zone distances from the dock, and report the % change.
5. **Festive cross-dock**: A-class SKUs whose Oct–Nov picks rank in the top 20% go to inbound → staging lanes without putaway during the peak.

## Guardrails
- Re-slotting moves cost labour, so only move SKUs whose zone changes and whose pick count justifies it.
- Re-run quarterly and 6–8 weeks before festive season.
