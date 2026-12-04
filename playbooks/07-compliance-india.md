# 07 · Compliance for a consumer and IT supply chain in India

> A working checklist, not legal advice. Rules and rates change: confirm each item with the current notification,
> your CA or customs broker (CHA), and the regulator's portal before you rely on it. Last reviewed December 2026.

## Tax: GST
- **Registration** in every state where you have a place of business, *including a 3PL warehouse holding your stock*.
- **Rates** (after the 22-Sep-2025 rationalisation, as publicly reported): most sugar confectionery, chocolate,
  biscuits and namkeen at **5%**; make-up (HSN 3304) at **18%**; carbonated and sugar-sweetened beverages at **40%**;
  servers, storage, networking and software services at **18%**. Map every SKU's HSN in the item master, because a wrong HSN means a wrong rate on every invoice.
- **e-Invoicing** (IRN from the IRP) applies above the turnover threshold, and the threshold has been lowered several times. Build it into the ERP from day one.
- **Returns**: GSTR-1 (outward supplies), GSTR-3B (summary and payment) each month; reconcile input tax credit against GSTR-2B before claiming it.

## Movement: e-way bills
- Required when the **consignment value exceeds ₹50,000** (inter-state; states may set their own intra-state limits).
- Validity is about **1 day per 200 km** for normal cargo, and much shorter per day for over-dimensional cargo.
- Generate it before the vehicle moves; Part B (vehicle number) must be updated when goods are trans-shipped.
- From 2025: e-way bills can only be generated for documents up to 180 days old, and extensions are capped.
- Stock transfers between your own DCs in different states need an invoice or delivery challan *and* an e-way bill.

## Food: FSSAI (confectionery and FMCG food)
- **Licence tier** by turnover and activity: basic registration (small), state licence, central licence (large
  turnover, importers, multi-state operations). Each premises, including a 3PL site where you store food, must be covered.
- **Labelling** (Food Safety and Standards (Labelling and Display) Regulations, 2020): product name, ingredients in
  descending order, nutrition information, veg/non-veg symbol, allergens, net quantity, FSSAI logo and licence number,
  batch, date of manufacture / best before / use by, name and address of manufacturer and marketer, and storage instructions.
- **Food safety management**: hygiene schedule, pest control, water testing, traceability (one step forward and one step back), and a recall plan.
- **Imports** of food: FSSAI import clearance at the port; the label must meet Indian rules at import (a stickering facility is allowed only where permitted).

## Packaging: Legal Metrology (Packaged Commodities) Rules
- Every retail pack declares: manufacturer/packer/importer name and address, the **common or generic name**,
  **net quantity** in standard units, month and year of manufacture/import, **MRP inclusive of all taxes**, the unit sale
  price where required, and consumer-care contact details.
- **Registration** for manufacturers, packers and importers of pre-packaged commodities.
- E-commerce listings must show the same declarations on the product page.

## Cosmetics: CDSCO
- **Manufacturing**: licence from the State Licensing Authority under the Cosmetics Rules, 2020.
- **Import**: registration certificate (application on Form COS-1 through CDSCO's SUGAM portal; certificate issued as
  COS-2) before any import. Port officers check registration at clearance.
- **Labelling**: batch number, manufacturing licence number, "use before" or expiry date, ingredients, net content,
  manufacturer and importer details. Missing batch, licence number or expiry date are among the most common
  deficiencies CDSCO lists.

## Imports (IT hardware, cosmetics, ingredients)
- **IEC** (Importer-Exporter Code) from DGFT.
- **Bill of Entry** on ICEGATE through your CHA. Duty = Basic Customs Duty + Social Welfare Surcharge + IGST (IGST is creditable).
- **Pre-shipment checks**: invoice vs PO (model, quantity, unit price), packing list, airway bill or bill of lading, certificate of origin (for FTA rates), and any product-specific approvals.
- **BIS**: check whether each electronics model falls under the Compulsory Registration Scheme before you ship.
- **Domestic onward movement** after clearance needs an e-way bill (e.g. port or airport → Bangalore lab).

## Environment: EPR
- **Plastic packaging**: brand owners register on the CPCB EPR portal and meet annual collection and recycling targets, which covers candy wrappers and laminates.
- **E-waste**: producers of IT equipment have EPR obligations under the E-Waste (Management) Rules, 2022. For end-of-life lab assets, use authorised recyclers and keep the certificates.

## Compliance calendar (monthly)
| When | What |
|---|---|
| 11th | GSTR-1 |
| 20th | GSTR-3B and payment |
| Weekly | e-way bill reconciliation vs invoices; expired-stock destruction records |
| Quarterly | FSSAI / customer audit readiness check; EPR data upload |
| Annual | FSSAI licence renewals (per validity), Legal Metrology registration review, insurance renewal |
