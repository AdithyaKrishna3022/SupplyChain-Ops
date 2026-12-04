# IT / data-centre hardware and software

Rack servers, all-flash storage nodes, top-of-rack and SAN switches, components (NVMe SSDs, memory), and software
(hypervisor licences, backup and monitoring subscriptions) for labs and data centres. The same operating
model applies whether you are an infra-ops team buying for engineering labs or a reseller fulfilling customer orders.

## What makes it different
| Factor | Implication |
|---|---|
| **Very high unit value** (₹3 lakh – ₹60 lakh per unit) | Every unit is an asset with a tag, an owner and a lifecycle; approvals before every PO |
| **Configure-to-order** | A "server" is a configuration (CPU, memory, drives, NICs, support term), so the quote and the PO must match the config exactly |
| **Imports, 5–10 week lead times** | Plan from the project pipeline; customs paperwork is on the critical path |
| **Lumpy demand** | Project-driven; statistical forecasts only work at component level (drives, memory) as a sanity check |
| **Fiscal-year budget cycles** | Spend clusters at year end (March in India); plan approvals and lead times backwards from it |
| **Utilisation risk** | Assets get bought and then sit idle, so reclaim and rotation beat new purchases |

## Order lifecycle (quote → handover)
```
Project request (use case, config, date) → quote from OEM / partner → technical review → budget approval (CapEx / OpEx)
 → PO → order acknowledgement & ETA → export from origin hub → import clearance (invoice check, Bill of Entry, duty)
 → e-way bill for the domestic leg → receipt & asset tagging → rack, cable, configure (lab / DevOps) → burn-in
 → handover with Product Owner sign-off → asset register updated (owner, location, warranty, support end date)
```
- **Track and trace** every order: PO status, ship date, customs status, delivery and handover. Late handovers delay engineering, which costs far more than freight.
- **Invoice checks before clearance**: model numbers, serials, quantities and unit prices against the PO. Mismatches at customs cause delays and penalties.

## Software
- Track **entitlements** (licences purchased) against **deployments** (licences in use); a true-up audit with a gap is expensive.
- Renewals calendar 90 days ahead; consolidate co-terminating subscriptions.
- Unused licences are the software version of idle servers: reclaim and reassign them.

## Right-sizing and rotation ([notebook 09](../../notebooks/09_it_asset_rightsizing.ipynb))
1. ETL daily telemetry: CPU, memory, idle hours, logins, power.
2. Flag **zombie** assets (powered and supported, nobody uses them: mean CPU < 5%, almost no logins) and **under-used** ones (p95 CPU < 25%, or long idle hours with few logins).
3. **Confirm with the asset owner** before anything happens. Flags are candidates, not decisions.
4. Match new project requests to reclaimed kit of the same type first and buy only the shortfall. In the synthetic case this cuts next-year CapEx by 23%.
5. Reclaimed assets that nobody needs: return off-lease kit, resell, or recycle through an authorised e-waste recycler and keep the certificate.

## Budget vs spend
Monthly by product line: budget, committed (open POs), actual (invoiced), forecast to year end. Run it in the planning
tool (e.g. Anaplan) and reconcile it with the ERP. Variances over 10% need an owner and an explanation.
