# Confectionery (lead domain)

Candy, toffee, gummies, lollipops, chewing gum, chocolate bars, chocolate-coated cakes and festive gift boxes.

## What makes it different
| Factor | Implication |
|---|---|
| **Heat** | Chocolate and coated products bloom or melt above ~25–28 °C. Store at 18–22 °C; plan insulated or reefer moves Apr–Jun; night dispatch on hot lanes; don't stack chocolate cases near dock doors in summer |
| **Humidity** | Hard-boiled candy and gummies get sticky; keep packaging sealed, use desiccant for exports, store away from wet areas |
| **Low unit price, high volume** | ₹1–₹50 packs: logistics cost per unit matters enormously; full cases and full trucks; minimise touches |
| **Impulse purchase** | Availability at the counter *is* the sale; a stockout is lost demand, not deferred demand |
| **Festive and occasion peaks** | Diwali (gift boxes up to several times normal), Christmas/New Year, Valentine's week, Raksha Bandhan; summer dip for chocolate |
| **Shelf life 6–15 months** | FEFO, receipt RSL, and conservative last batches for gifting SKUs |
| **Kids & teens audience** | Strict labelling (sugar, colours, allergens) and responsible marketing; small packs for pocket money, bigger packs for sharing |

## Product and pack architecture
- **Price-point packs** (₹1, ₹2, ₹5, ₹10, ₹20) for GT; **share packs** and **multipacks** for MT and e-com; **single impulse packs** for quick commerce.
- **Case packs** sized for the channel: kirana retailers buy a jar or a box, not a 20 kg case.
- **Display-ready packaging** (counter boxes, jars, hangers) doubles as merchandising in GT.

## Planning specifics
- Forecast **at SKU × week**, seasonal method for most SKUs (Holt-Winters wins on most confectionery SKUs in [notebook 03](../../notebooks/03_classical_forecasting.ipynb)).
- **Gift boxes**: lumpy and short-lived. Plan from trade pre-orders and the previous season, build early, and keep the last batch small. Leftovers after Diwali carry the biggest expiry risk.
- **New launches**: no history. Use analogous SKUs (same pack and price point) scaled by distribution, and review weekly for the first 8 weeks.

## Sourcing
- Key inputs: sugar, glucose syrup, cocoa (powder, butter, mass), milk solids, flavours and colours, gelatin or pectin (veg vs non-veg labelling), packaging film and laminates.
- **Cocoa and sugar prices** move a lot, so index contract prices or hedge, and hold strategic raw-material stock ahead of peaks.
- **Co-packers** are common at launch: qualify them for food safety, capacity in Aug–Oct, and the ability to run your SKU mix.

## DC specifics
- A **cool room** for chocolate and gift boxes; ambient storage for sugar confectionery.
- **Forward pick** for the small, fast-moving packs (lollipop, gum and candy jars have the highest picks per litre in [notebook 02](../../notebooks/02_pareto_abc_xyz_slotting.ipynb)).
- **Kitting** area for festive gift packs and promo bundles.
