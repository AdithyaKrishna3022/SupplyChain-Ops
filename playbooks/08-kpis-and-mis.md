# 08 · KPIs, MIS and the operating cadence

## The KPI tree
```
                        Cost-to-serve per case            Working capital
                     ┌──────────┴──────────┐            ┌───────┴────────┐
Service              Logistics   Warehouse    Procurement   Inventory     Payables
OTIF, fill rate      cost/case   cost/case    PPV, OTIF     DIO, aged     DPO
order cycle time     freight %   cases/MH     lead time     write-off %
```

## Definitions (write them down once, use them everywhere)
| KPI | Definition | Watch-out |
|---|---|---|
| Fill rate (case) | cases shipped / cases ordered | measure against the *original* order, not the amended one |
| OTIF | orders delivered complete and on the promised date / all orders | "in full" at line level is stricter, so say which one you use |
| Forecast accuracy | 1 − Σ\|A−F\| / ΣA at SKU × week, 4-week lag | aggregate accuracy flatters; report at SKU level |
| Forecast bias | Σ(F−A) / ΣA | ±5% is acceptable, persistent bias isn't |
| Dock-to-stock | GRN posted − truck arrival | |
| Pick accuracy | correct lines / lines picked | from scan checks or customer claims |
| Cases per man-hour | cases dispatched / labour hours | split by direct and indirect labour |
| Inventory accuracy | locations with system = physical / locations counted | |
| DIO | average inventory value / COGS × 365 | |
| Write-off | (expired + damaged) value / COGS | |
| Freight % | outbound freight / net revenue | |
| Supplier OTIF | POs received on time and in full / POs due | feeds the supplier scorecard |

## Cadence
| Rhythm | Forum | Content |
|---|---|---|
| Daily | DC stand-up (15 min) | yesterday vs plan, today's load, exceptions, safety |
| Weekly | Ops review | fill rate, OTIF, forecast accuracy and bias, stockouts, aged stock, supplier exceptions, open actions |
| Monthly | MIS pack + S&OP | full KPI tree, cost-to-serve by channel, inventory health, budget vs actual spend |
| Quarterly | Business reviews | supplier QBRs, 3PL SLA review, network and capacity check |

## Weekly MIS pack (one page each)
1. **Service**: fill rate and OTIF by channel, the top 10 stockout SKUs with root cause.
2. **Demand**: accuracy and bias by domain, the worst 10 SKUs, upcoming promos and launches.
3. **Inventory**: days of cover by segment, expiry-risk value with actions ([notebook 06](../notebooks/06_inventory_policy_expiry.ipynb)).
4. **Supply**: open POs, late inbound, supplier scorecard movers ([notebook 07](../notebooks/07_supplier_scorecard.ipynb)).
5. **Cost**: freight per case, warehouse cost per case, and budget vs spend.
6. **Actions**: owner, due date, status. Actions that slip twice are escalated.

## Running reviews in Scrum style
For demand, supply and FinOps reviews: a backlog of issues, a 2-week sprint of fixes, a demo of what changed, and a
retrospective. It stops the weekly review from re-discussing the same problems every week.
