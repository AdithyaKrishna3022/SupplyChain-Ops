# 09 · Tech stack by stage

| Need | Launch (year 0–1) | Scale (year 2+) |
|---|---|---|
| ERP: orders, stock, invoicing, GST | a cloud ERP with e-invoice and e-way bill integration | SAP S/4HANA, Oracle ERP |
| WMS | the 3PL's WMS, with a daily batch and expiry feed to you | SAP EWM/WM, or a dedicated WMS for owned DCs |
| Demand & supply planning | Python notebooks (this repo) + spreadsheets | o9, Anaplan, Kinaxis, SAP IBP |
| Data platform | a warehouse/lakehouse fed daily from the ERP | Databricks / cloud data warehouse on AWS / Azure / GCP |
| BI & MIS | Power BI / Looker / Tableau on the data platform | same, plus governed semantic layer |
| Transport | carrier portals, e-way bill API | TMS with rate management and control tower |
| Distributor management | spreadsheets / DMS from a vendor | DMS with secondary-sales visibility |
| Work management | Jira / Notion boards for ops backlogs | same |
| Assistants | AI agents with the skills in [`skills/`](../skills/) for repeatable analyses | same, with access to governed data |

## Data that must be right from day one
1. **Item master**: GTIN, HSN, GST rate, case pack, dimensions, weight, Ti×Hi, shelf life, storage condition.
2. **Batch and expiry** captured at GRN and carried through to dispatch (otherwise FEFO is impossible).
3. **Customer and ship-to master** with GSTIN and pincode.
4. **Lost sales**: record unfulfilled order quantities, not just shipments, or forecasts learn from stockouts.

## Planning-platform hygiene (o9 / Anaplan / IBP)
- Clean and validate the history before loading: lost sales added back, outliers flagged, SKU successions mapped.
- Re-check the platform's output against an independent calculation (for example a Databricks notebook running the methods in `src/scops/forecasting.py`). Disagreements usually point to bad inputs, not the model.
- Test the plan against physical constraints: inbound and outbound flow vs DC zone capacity, dock slots, labour.
