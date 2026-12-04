# 05 · Warehouse operations: receiving to dispatch

## Daily rhythm
| Time | Activity |
|---|---|
| 08:00 | Stand-up: yesterday's shipped vs planned, today's orders, inbound appointments, exceptions |
| 08:30–12:00 | Inbound receiving (morning slots), putaway, replenishment of forward pick |
| 10:00 | Order cut-off for same-day GT dispatch; wave release |
| 12:00–17:00 | Picking, repack/kitting, packing, invoicing, e-way bills |
| 16:00–19:00 | Loading, POD collection from yesterday's deliveries, cycle counts |
| 19:00 | Daily MIS: orders, lines, cases, fill rate, dispatch on time, exceptions |

## Receiving (dock to stock ≤ 24 h)
1. Check the appointment and vehicle, and verify the seal against the ASN.
2. Count cases against the PO/ASN; record shortages and damage on the LR/POD before the truck leaves.
3. **QC**: sample per AQL, check the batch and expiry, temperature for chocolate (probe one case per lot), and labelling (MRP, net quantity, FSSAI number, batch).
4. Capture batch and expiry in the WMS. **Reject stock below the receipt RSL** (e.g. < 75% shelf life remaining).
5. Put away to the system-suggested location; QC-hold stock stays in quarantine until it is released.

## Picking
- **Wave planning** by route or channel cut-off; **batch picking** for many small orders (e-com, quick commerce), discrete picking for large GT orders.
- Pick the lowest expiry first: the WMS directs the batch, and the picker scans the batch to confirm it.
- **Pick accuracy** ≥ 99.5%, checked by scan at packing or a weight check on mixed cases.

## Repack and kitting (cosmetics, gift packs, promo bundles)
- A work order lists the input SKUs and batches and the output kit SKU. Inventory moves from component to kit in the system at the same moment it moves physically.
- Mixed-case label: kit SKU, every component SKU and batch, and the **earliest component expiry** as the kit expiry.
- High-value repack happens in a caged area under CCTV, with a count at start and end of every shift.

## Dispatch
- The tax invoice and **e-way bill** are generated before the vehicle leaves (e-way bill when consignment value > ₹50,000; see [07-compliance](07-compliance-india.md)).
- Load by drop sequence (last drop loaded first), photograph the load and seal.
- Collect the **POD** and reconcile within 48 h; unresolved short-delivery claims become credit notes.

## Inventory accuracy
- **Cycle count** A items monthly, B quarterly, C twice a year, plus a count triggered at any zero-pick or negative-stock event.
- Target ≥ 99% location accuracy; investigate root causes (wrong putaway, unrecorded damage, kit conversions) rather than just adjusting.
- A full wall-to-wall count once a year for audit.

## Safety and hygiene (food DC)
Pest control log, cleaning schedule, no glass, hairnets in open-product areas, separate storage for non-food, first aid
and fire drills, and forklift licences on file. These are the first things an FSSAI or customer audit checks.
