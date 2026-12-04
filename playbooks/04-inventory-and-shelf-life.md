# 04 · Inventory policy and shelf-life control

## Segment first (ABC-XYZ)
ABC on revenue (A = top 80%), XYZ on weekly coefficient of variation (X ≤ 0.5, Y ≤ 1.0, Z above). Each segment gets a
different service target and review rhythm ([notebook 02](../notebooks/02_pareto_abc_xyz_slotting.ipynb)).

| Segment | Cycle service target | Review | Notes |
|---|---|---|---|
| A | 98% | weekly | hero SKUs, forward slots, never out |
| B | 95% | fortnightly | standard min/max |
| C | 90% | monthly | make-to-order, bundle, or delist candidates |
| *Z suffix* | −2 points | | volatile: buffer at a component or bulk level where possible |

## The numbers (per SKU)
```
Safety stock  SS  = z · √( LT · σ_e² + d² · σ_LT² )     σ_e = forecast error, not raw demand
Reorder point ROP = d · LT + SS
Order qty     Q   = EOQ = √(2·D·S / H), rounded up to case pack, ≥ MOQ,
                    and ≤ ~1/3 of shelf life × daily demand (perishables)
```
- Use the **forecast error** for σ, not the standard deviation of demand. Seasonality is already in the forecast, so using raw demand variance double-counts it and overstocks.
- Include **lead-time variability**. For imports it often dominates, which is why the supplier scorecard weights lead-time CV.
- Quantile forecasts (P90 − P50) can replace z·σ once they are calibrated ([notebook 04](../notebooks/04_ml_forecasting_tuning_quantiles.ipynb)).
- **Simulate before you commit.** On the synthetic data the computed (s, Q) policy lifts fill rate from 74% to 95% against a "reorder at 2 weeks of cover" rule ([notebook 06](../notebooks/06_inventory_policy_expiry.ipynb)), and the service-vs-stock curve shows what each extra point of service costs.

## Shelf life: FEFO, minimum remaining shelf life, and the expiry cage
- **FEFO** (first expired, first out) for all dated stock, not FIFO. The WMS must capture batch and expiry at GRN.
- **Minimum remaining shelf life (RSL)** at receipt from suppliers (e.g. ≥ 75%) and at dispatch to customers. Modern trade and quick commerce commonly reject below ~60–70% RSL, while general trade accepts less.
- **Weekly expiry-risk report** (`scops.inventory.expiry_risk`): project how each batch will be consumed at the current sales rate, flag the units that won't sell before expiry minus customer RSL, and assign an action:

| Days to expiry | Action |
|---|---|
| < 0 | quarantine in the expiry cage, write off, destroy with a certificate (food) |
| < 45 | liquidate: staff sale, NGO donation (food still within date), clearance channel |
| 45–120 | promo, push to GT and quick commerce, bundle with a hero SKU |
| > 120 | transfer to the DC or channel where it sells faster |

- **Re-packaging** small high-value items (lipstick, mascara, nail polish) into mixed cases: each repacked case carries a label with every SKU and batch, and the lowest expiry date in the case is the case's expiry.

## Healthy inventory KPIs
| KPI | Formula |
|---|---|
| Inventory turns | COGS / average inventory value |
| Days of supply | 365 / turns (or on-hand / average daily demand per SKU) |
| Aged stock | % of value with < 50% shelf life remaining |
| Write-off | expired + damaged value / COGS |
| Cash-to-cash | DSO + DIO − DPO |
