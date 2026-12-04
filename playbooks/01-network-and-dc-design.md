# 01 · Network and distribution centre design

## Network: how many DCs, and where
1. **Map demand** by city or pincode cluster in cases a year, and split it by channel.
2. **Centre of gravity** gives a first guess. It ignores roads, rents and labour, so treat it only as a starting point.
3. **Candidate sites**: logistics parks near the demand centroid with highway access, warehouse availability and labour.
4. **Optimise**: a capacitated facility location model (`scops.network.facility_location`) chooses the sites that minimise fixed cost + outbound freight while every city is served. Run it for 1…n DCs and plot total cost ([notebook 08](../notebooks/08_dc_network_design.ipynb)).
5. **Stress test**: +40% freight, +30% demand, the loss of one site. Pick the design that is good in every scenario, not just the cheapest in the base case.

**Rules of thumb**
- One DC per state-cluster becomes worthwhile when outbound PTL lanes run over ~800–1,000 km.
- Holding stock in a state needs a GST registration (an additional place of business) there, so each new DC also adds compliance work.
- Quick-commerce partners replenish dark stores from their own mother hubs, so you deliver to the hub on their appointment slots.

## Sizing a DC
```
pallet positions = peak weekly cases / 7 × days of cover / cases per pallet / storage utilisation (0.85)
floor area       ≈ rack footprint + aisles + 30–40% for receiving, QC hold, repack, staging, office
dock doors       ≈ peak trucks per hour (inbound + outbound) × average dock time (h), + 1 spare
```
The `notebook 08` sizing cell does this for the busiest site.

## Layout (flow-through, one direction)
```
 INBOUND DOCKS → Receiving & count → QC hold / quarantine → Putaway
                                                     │
              ┌──── Reserve racking (selective, 4-high) ───┐
              │     Cool room 18–22 °C (chocolate, gifting)│
              └────────────┬───────────────────────────────┘
                     Replenishment
                           ▼
       Forward pick: A-fast (near dispatch) | B-medium | C-slow
                           ▼
       Repack & kitting (mixed cases, gift packs, promo bundles)
                           ▼
       Staging lanes by route / channel  →  OUTBOUND DOCKS
                  Returns & expiry cage (segregated, locked)
```
- Keep **inbound and outbound separate** where you can (I or U flow) so receiving doesn't block dispatch during peaks.
- **High-value cage** for cosmetics and small electronics; CCTV on repack tables.
- Put a **returns and expiry cage** away from saleable stock so expired batches can't be picked by mistake.
- **Fire, pest and hygiene zoning** for food: no chemicals near food, pest-control logs, and FIFO/FEFO signage.

## Slotting
- Rank SKUs by **picks per cubic litre** (order-line hits ÷ case cube) and put the top ~20% in the forward zone next to dispatch (`scops.network.velocity_slotting`).
- Heavy cases go at waist height and lower levels; small high-value items in shelving or flow racks.
- Re-slot quarterly and before festive season, because a festive SKU can be C-class in June and A-class in October.
- Measure travel before and after; [notebook 02](../notebooks/02_pareto_abc_xyz_slotting.ipynb) shows a −35% travel proxy.

## Pallets and cases
- Specify the **Ti×Hi** for every SKU in the item master, and check it against the rack beam height and the pallet load limit.
- Standard Indian pallets are 1200×1000 mm. Mixed-SKU pallets for MT need a pallet label listing every SKU, batch and quantity.
- Cases for e-com and quick commerce should survive courier handling, so test them with a drop test before launch.
