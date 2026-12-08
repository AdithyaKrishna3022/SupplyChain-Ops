# 06 · Logistics, 3PL and last mile

## Own DC or 3PL?
| Choose a 3PL when | Choose your own DC when |
|---|---|
| Volume is uncertain (launch, first 12–18 months) | Volume is stable and large enough to fill a site |
| You need multi-city presence fast | Handling is specialised (cool chain, heavy repack) and is a differentiator |
| Capital is scarce | You want control over people, process and data |

**3PL contract essentials:** a rate card (per pallet per month for storage, per case handled, per order, VAS such as
labelling and kitting), SLAs (dock-to-stock, dispatch on time, inventory accuracy, damage) with penalties, the
liability cap per case, insurance, a WMS data feed (stock by batch and expiry, every day), and exit clauses with
data and stock handover.

## Transport modes
| Mode | Use for | Notes |
|---|---|---|
| FTL (full truck load) | primary: plant/co-packer → DC, DC → MT DCs and super-stockists | cheapest per case; book by route |
| PTL (part truck load) | DC → distributors in smaller towns | consolidate by day of week per route |
| Courier / express | e-com, D2C, urgent top-ups | weight and volumetric pricing; packaging must survive it |
| Reefer / insulated | chocolate in summer (Apr–Jun), long lanes | or dispatch at night with insulated covers on shorter lanes |
| Ocean / air freight | imports | ocean for planned stock, air for urgent IT spares |

## Quick commerce (Blinkit, Zepto, Swiggy Instamart and similar)
- You deliver to the platform's **mother hub / warehouse**, not to dark stores, on appointment slots and to their purchase orders.
- They expect **high RSL** (often ≥ 60–70%), barcode-accurate cases, and an ASN in their format, and they will reject stock that doesn't meet any of these.
- Fill rate to their PO is your ranking signal, because poor fill means fewer listings and less visibility.
- Small, impulse-friendly packs work best: candy, chocolate bars and lip balm fit the 10-minute basket.
- Use the platform's sell-through data in your weekly forecast; it is the closest thing to real consumer demand you get.

## Distributor (GT) model
Super-stockist → distributor → retailer. Set **beat plans** (which retailers on which day), replenish distributors weekly
on a norm of days of cover, and watch secondary sales (distributor to retailer), not just primary sales.

## Freight cost control
- Measure **cost per case** by lane and by channel monthly.
- Lane rationalisation: fewer, fuller trucks; set minimum order quantities per drop.
- Benchmark rates every quarter; diesel-linked escalation clauses in carrier contracts.
- Network effect: the [network model](../notebooks/08_dc_network_design.ipynb) shows freight vs DC fixed cost for 2–5 DCs.

## Parcel network analytics ([notebook 11](../notebooks/11_parcel_network_otd_routing.ipynb))
- **OTD by lane, with confidence intervals.** Small lanes look extreme by chance, so use Wilson intervals, and rank causes by effect size, not by p-value.
- **Late-risk score at pickup.** Score the evening manifest and act on the riskiest 10–20%: priority sort, earlier linehaul, call the consignee.
- **Peak capacity.** Forecast peak volume from last year's same weekday × growth, plan firm shifts at the P50, and hold on-call labour up to the P90.
- **Last-mile routing.** A solver (OR-Tools) beats nearest-next-stop dispatching on km and vans, while meeting time windows. Re-plan daily from the manifest.
- **Linehaul right-sizing.** Choose the vehicle by whichever of weight or cube binds; consolidate thin lanes only for standard service.

## Track and trace
Every order gets an order → invoice → e-way bill → LR (lorry receipt) → vehicle → POD chain. Exceptions (delays, short
deliveries, refusals) appear on the daily control tower and are closed within 48 h.
