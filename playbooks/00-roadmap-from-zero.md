# 00 · Supply chain & ops from zero: the first 365 days

A sequence for a new consumer brand (or a new business line) that has a product and a launch date but no supply chain yet.
Each phase ends with a gate: don't start the next phase until the gate is met.

## Phase 0 (weeks 0–4): decide what the supply chain must be good at
| Question | Why it matters | Output |
|---|---|---|
| Who is the customer and where do they buy? GT kirana, modern trade, e-com, quick commerce, D2C | Channel decides case configuration, order size, delivery frequency and payment terms | channel mix target for year 1 |
| What does the product need? Temperature, shelf life, fragility, value density | Chocolate above ~28 °C blooms; a lipstick is worth more per litre than anything else in the DC | product handling matrix |
| Make or buy? Own plant, contract manufacturer (co-packer), import | Sets lead time, MOQ and how much control you have over quality | sourcing model per SKU family |
| What is the year-1 volume range? | Sizes everything: DC, 3PL contract, working capital | low / base / high volume scenarios |
| What is the competitive priority? Cost, availability, speed to shelf, freshness | You can't be best at all of them: pick the order winner and protect it | 1-page ops strategy |

**Gate:** a one-page operations strategy agreed with the founders: channel mix, sourcing model, service target and cost-to-serve target.

## Phase 1 (weeks 4–12): suppliers, compliance, master data
1. **Supplier shortlist and qualification** ([02-procurement](02-procurement-and-vendor-management.md)): 2 or more sources for every critical input, an audit, trial batches, and quality specs agreed.
2. **Licences and registrations** ([07-compliance](07-compliance-india.md)): GSTIN in every state you hold stock, FSSAI licence of the right tier, Legal Metrology packaging registration for importers and packers, IEC if importing, and plastic EPR registration as a brand owner.
3. **Item master**: SKU code, EAN/GTIN, HSN, GST rate, MRP, case pack, case dimensions and weight, Ti×Hi (cases per layer × layers per pallet), shelf life, storage condition. Bad master data is the root cause of most early DC problems.
4. **Packaging and label artwork** checked against FSSAI labelling, Legal Metrology declarations and allergen rules *before* the first print run.

**Gate:** first production batch released by QA, with a complete item master and every licence in hand.

## Phase 2 (weeks 8–16): network, DC and partners
1. **Network**: start with 1–2 DCs and add more when freight savings justify it. Model it with [notebook 08](../notebooks/08_dc_network_design.ipynb).
2. **3PL or own DC** ([06-logistics](06-logistics-3pl-and-last-mile.md)): most launches start with a shared-user 3PL and move to a dedicated DC once volume is stable.
3. **DC layout** ([01-network-and-dc](01-network-and-dc-design.md)): inbound → QC hold → reserve racking → forward pick → repack/kitting → staging → outbound docks, plus a cool room for chocolate.
4. **Transport**: FTL primary to distributors and MT DCs, PTL or courier for the long tail, and quick-commerce dark-store replenishment on their schedule.
5. **Systems** ([09-tech-stack](09-tech-stack.md)): an ERP for orders, stock and invoicing (with e-invoice and e-way bill integration), and a WMS or 3PL portal with batch and expiry tracking from day one.

**Gate:** a dry run, receiving and shipping 100 test orders end to end with invoices, e-way bills and POD.

## Phase 3 (weeks 12–26): launch and stabilise
- **Initial stock** = launch forecast × cover target, capped by shelf life. Hold extra stock on the hero SKUs, not across the whole range.
- **Daily control tower**: orders in, orders shipped, fill rate, stockouts, aged stock, open POs, and inbound ETAs.
- **Weekly demand review**: forecast vs actual by SKU, bias, promo reads. Begin with the simple forecasting methods ([notebook 03](../notebooks/03_classical_forecasting.ipynb)).
- **Fix master data and process gaps** as they show up in exceptions; don't build a workaround around them.

**Gate:** 4 consecutive weeks at the target fill rate, with no unresolved compliance issues.

## Phase 4 (months 6–12): optimise
- Monthly **S&OP** ([03-demand-planning](03-demand-planning-and-sop.md)) with sales, marketing and finance, using one agreed number.
- **Inventory policy** per segment ([04-inventory](04-inventory-and-shelf-life.md), [notebook 06](../notebooks/06_inventory_policy_expiry.ipynb)).
- **Supplier scorecards** feed quarterly business reviews ([notebook 07](../notebooks/07_supplier_scorecard.ipynb)).
- **Re-slot the DC** once real pick data exists ([notebook 02](../notebooks/02_pareto_abc_xyz_slotting.ipynb)).
- **Festive readiness** (Diwali is the year's biggest test): plan it from July, with pre-builds, extra labour and temporary space.
- Try ML forecasting ([notebooks 04–05](../notebooks/)) once you have 18 months or more of clean history.

## Year-1 KPI targets (starting points, tune to the business)
| KPI | Target |
|---|---|
| Order fill rate (case) | ≥ 95% |
| OTIF to MT / e-com | ≥ 92% |
| Forecast accuracy, 4-week, SKU level | ≥ 70% |
| Days of inventory | 30–45 (confectionery), 60–90 (cosmetics) |
| Expiry / damage write-off | ≤ 0.5% of COGS |
| Logistics cost | ≤ 6–8% of net revenue (consumer goods) |
| Dock-to-stock time | ≤ 24 h |
| Order cycle time (GT) | ≤ 48 h |
