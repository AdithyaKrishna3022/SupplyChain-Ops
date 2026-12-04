# 02 · Procurement and vendor management

## Quote to PO to delivery (the standard flow)
```
Need / PR → RFQ to ≥3 qualified vendors → technical + commercial comparison → approval (per delegation-of-authority matrix)
 → PO (item, qty, price, Incoterm, delivery date, payment terms) → vendor acknowledgement → ASN / dispatch details
 → GRN at DC (count, QC, batch & expiry capture) → 3-way match (PO × GRN × invoice) → payment
```
- **3-way match** before payment, always. Quantity or price mismatches go back to the vendor with a debit note, not a manual adjustment.
- **Delegation of authority**: write down approval limits by value before the first PO, not after the first dispute.

## Vendor onboarding checklist
| Area | Evidence |
|---|---|
| Legal & tax | GSTIN (verify on the GST portal), PAN, MSME (Udyam) status (it affects payment-term law), cancelled cheque |
| Food / cosmetics | FSSAI licence (category and validity) or cosmetics manufacturing licence; latest audit report; CoA template |
| Quality | Specs signed off: dimensions, weight, ingredients, microbiology limits, packaging; sample approval; shelf-life study |
| Capacity | Monthly capacity, MOQ, lead time, peak-season commitment in writing |
| Risk | Single-site? Key raw-material dependency? Financial health; a backup source identified |

## Selecting suppliers
Weighted scoring across cost (landed, not ex-works), quality, capacity, lead time, flexibility and risk. For critical
inputs, **dual-source** at roughly 70/30 so the backup supplier stays warm and ready to scale.

## Running them: the scorecard
`scops.scoring.supplier_scorecard` scores every supplier 0–100 on:

| Metric | Weight | Why |
|---|---|---|
| On-time rate | 35% | late inbound = stockout or premium freight |
| In-full rate | 20% | short shipments break production and promos |
| Lead-time level | 15% | normalised within domestic or import, so ocean transit isn't penalised |
| Lead-time variability (CV) | 20% | variability, not average, is what drives safety stock |
| Quality reject rate | 10% | rework, write-offs, food-safety risk |

Tiers: **A-preferred** (≥ 75), **B-regular**, **C-watch** (< 50: improvement plan or exit). Validate the score: in
[notebook 07](../notebooks/07_supplier_scorecard.ipynb) scores built on 2023-24 data rank 2025 on-time performance with Spearman 0.49.

**Routing rule:** small urgent orders (top-ups, promo spikes) go to the most reliable supplier; bulk replenishment stays
with the regular, cheaper supplier. This puts reliability where it matters without paying for it on every order.

## Contracts
- Price validity and the raw-material indexation formula (sugar, cocoa, milk solids, packaging film).
- Service levels (OTIF %, lead time) with credits for breaches.
- Quality: AQL sampling plan, rejection handling, recall cooperation, and right to audit.
- Peak-season capacity reservation.
- IP and artwork ownership, and exclusivity on formulations you paid to develop.

## IT hardware and software procurement
See [domains/it-hardware-and-software.md](domains/it-hardware-and-software.md): quotes against a configuration, OEM
or partner pricing approvals, import of servers, storage and switches, asset tagging, and licence entitlement tracking.
