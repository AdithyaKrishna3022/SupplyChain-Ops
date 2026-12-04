# 03 · Demand planning and S&OP

## The forecasting process
1. **Clean history**: add back lost sales (stockout days), flag promo periods, remove one-offs (a single bulk institutional order), and map discontinued SKUs to their successors.
2. **Classify each SKU** by ADI (how often it sells) and CV² (how variable order sizes are), the Syntetos–Boylan quadrants:

| Pattern | ADI | CV² | Methods to try |
|---|---|---|---|
| Smooth | < 1.32 | < 0.49 | SES, Holt, Holt-Winters if seasonal |
| Erratic | < 1.32 | ≥ 0.49 | Holt-Winters, ML with promo/price features |
| Intermittent | ≥ 1.32 | < 0.49 | Croston (SBA), TSB |
| Lumpy | ≥ 1.32 | ≥ 0.49 | SBA / TSB, plus pipeline / customer input |

3. **Back-test, don't argue.** Rolling-origin evaluation at the planning horizon; the simple baseline (4-week average) is allowed to win (`scops.forecasting.select_method`).
4. **Track accuracy and bias every week**: accuracy = 1 − WAPE; bias = Σ(forecast − actual)/Σactual; tracking signal outside ±4 triggers a review.
5. **Add judgement deliberately**: sales and marketing overrides are recorded and measured (forecast value add). An override that doesn't improve accuracy is dropped.

Results on the synthetic data: method-matching lifts consumer accuracy from 62% to 73%, and a global gradient-boosting
model reaches 80% at 4 weeks ahead ([notebooks 03–05](../notebooks/)).

## When to use ML (and when not)
| Use classical | Use ML (GBM / Transformer) |
|---|---|
| < 18 months of history | ≥ 2 years, many SKUs sharing patterns |
| Few drivers beyond seasonality | Promotions, price, distribution, weather and marketing all matter |
| Team needs to explain every number | Team can monitor drift and retrain |

In practice: an ensemble of a good classical model and an ML model is usually the most robust choice ([notebook 05](../notebooks/05_transformer_forecasting.ipynb)).

## Monthly S&OP cycle
| Week | Meeting | Output |
|---|---|---|
| 1 | Data refresh & statistical forecast | baseline forecast, accuracy report |
| 2 | Demand review (sales, marketing, planning) | consensus demand incl. promos, launches, delistings |
| 3 | Supply review (procurement, production / co-packer, DC) | constrained supply plan, capacity gaps, inventory projection |
| 3 | Pre-S&OP (finance joins) | scenarios, revenue/margin impact, decisions needed |
| 4 | Executive S&OP | one agreed plan; decisions on trade-offs (service vs cost vs cash) |

Rules: one number for the whole business, a 12–18 month horizon, and a frozen zone (typically 2–4 weeks) inside which
the plan only changes by exception.

## Festive and promo planning (confectionery and gifting)
- Pre-build gift packs from August. Gifting demand collapses the day after Diwali, so be conservative on the last production batch; leftover gift boxes are the biggest expiry risk ([notebook 06](../notebooks/06_inventory_policy_expiry.ipynb)).
- Read promo lift against a **matched baseline** (same SKU, same week of year, same weekday), not against "all other days". In [notebook 10](../notebooks/10_experiments_and_stats.ipynb) the naive read is +73% and the matched read +53%.
- Load distributors in stages so the trade doesn't stock up on promo and then destock afterwards.
