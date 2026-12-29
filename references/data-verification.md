# Data verification, confidence and `pending`

The rule behind this file: **never present a guess as a fact.** When something can't be found or confirmed, keep the product, leave the value empty, and mark it `pending` so the owner (or a later run) can finish it. Do not drop a good product just because one detail is missing, and never fill the gap with a made-up value.

---

## 1. Every filled value needs evidence

For every field you fill (specs, GMC attributes, supplier price, shipping, delivery days, competitor prices), record in the product's `evidence` object:

| Key | What to write |
|---|---|
| `value` | The value as filled in the record |
| `source` | The URL of the page it came from (a page you opened in this run) |
| `source_type` | `supplier_page`, `supplier_spec_sheet`, `second_supplier`, `competitor_listing`, `marketplace`, `official_doc`, `customer_reviews`, `calculated` |
| `confidence` | `high`, `medium` or `low` (see §2) |
| `checked_on` | Date you saw it (YYYY-MM-DD) |
| `note` | Optional: conversion done, conflicts found |

Example:

```json
"evidence": {
  "material": {"value": "Glass/Metal", "source": "https://...", "source_type": "supplier_spec_sheet", "confidence": "high", "checked_on": "2026-12-29", "note": "Also stated by second supplier; photos match"},
  "product_weight": {"value": "1.6 kg", "source": "https://...", "source_type": "supplier_page", "confidence": "medium", "checked_on": "2026-12-29"}
}
```

Fields you leave empty because they don't apply (e.g. `gender` for a lamp) need no evidence entry.

---

## 2. Confidence levels

| Level | When | May it fill the field? |
|---|---|---|
| `high` | Stated clearly on the supplier's own page or spec sheet **and** confirmed by a second independent source (a second supplier, photos, an official document, or consistent customer reviews). Unit conversions of a high value stay high. | Yes |
| `medium` | Stated clearly on **one** reliable source, nothing contradicts it. | Yes, but it shows in the report as "single source" |
| `low` | Inferred, ambiguous, only in a marketplace title, only from a photo, from an unreliable page, or sources disagree. | **No.** Leave the field empty and mark it `pending`. Put the candidate value in the pending entry as an unverified lead. |

Things that are **never** evidence: your own general knowledge of what such products usually have, a different product's spec, an AI summary, a search snippet you didn't open, or a value you "would expect".

**Calculated values** (landed cost, margin, unit price per m²) are `calculated` and take the lowest confidence of their inputs. If any input is pending, the calculated value is pending too and left empty.

---

## 3. When to mark something `pending`

Mark a field pending (don't drop the product, don't invent) when:

- a **required or strongly recommended GMC field** for that category can't be found on any source page after checking at least 2 suppliers;
- the only value you have is `low` confidence, or sources **contradict** each other and none is clearly more reliable;
- **supply is uncertain**: no supplier page shows a price, shipping cost/time to the target country, or stock; the item looks out of stock; only one questionable supplier exists; or the supplier page failed to load on re-check;
- **pricing is thin**: fewer than 3 competitor prices from the target country could be found;
- a **compliance document** is needed but not shown (e.g. UKCA/CE, EN 71, food-contact);
- a **category ID** (Google product category) couldn't be looked up.

Still **drop** a product (pending does not rescue it) when it fails the non-branded filter, is prohibited or restricted, shows recurring defects or safety issues in reviews, or clearly can't make a profit. Pending is for missing data, not for bad products.

---

## 4. How to record `pending`

Every product carries a `data_status` object:

```json
"data_status": {
  "status": "pending",
  "supply_status": "pending",
  "pricing_status": "verified",
  "pending_fields": [
    {
      "field": "material",
      "reason": "Supplier lists 'PU', second supplier lists 'genuine leather'; photos don't settle it",
      "needed": "Supplier confirmation or sample",
      "unverified_lead": "PU leather",
      "lead_source": "https://..."
    },
    {
      "field": "supplier_shipping_to_country",
      "reason": "No shipping cost shown for GB on any supplier page checked (3 checked)",
      "needed": "Shipping quote to GB",
      "unverified_lead": "",
      "lead_source": ""
    }
  ],
  "single_source_fields": ["product_weight"],
  "notes": ""
}
```

Rules:

- `status` is `verified` only when **no** field is pending. Otherwise `pending`.
- `supply_status`: `confirmed` when a supplier page you opened in this run shows price, shipping to the country, delivery time and stock; otherwise `pending`.
- `pricing_status`: `verified` when 3+ competitor prices from the target country are recorded; otherwise `pending`.
- Owner-only items (store brand, GTINs they own, own photos, product URL after import) are **not** pending; they stay in `gmc_audit.owner_to_supply`.
- The `unverified_lead` is shown to the owner as a hint only. It never goes into a CSV field.
- The field itself stays **empty** in the record and in the CSVs.

---

## 5. How pending shows in the outputs

So the owner can filter and finish pending products quickly:

| Output | What appears |
|---|---|
| `products.json` | `data_status` and `evidence` on every product |
| `shopify-products.csv` | Tags `data-pending` and, where it applies, `supply-pending` / `price-pending`. Products always import as drafts. |
| `woocommerce-products.csv` | Same tags, plus columns `meta:pf_data_status`, `meta:pf_supply_status`, `meta:pf_pending_fields` (stored as custom fields). |
| `profit-margin.csv` | Columns `Data status`, `Supply status`, `Pricing status`, `Pending fields`. Margin cells stay empty if cost or price is pending. |
| `pending-review.csv` | **One row per pending item**: SKU, title, field, reason, what's needed, unverified lead, lead source. This is the owner's to-do list. |
| `research-report.md` | A "Pending" section: how many products are verified vs pending, and the most important items to confirm first. |

---

## 6. Finishing pending items later

When the owner (or a later agent) confirms a value:

1. Fill the field and add its `evidence` entry with the new source and confidence.
2. Remove it from `pending_fields`.
3. If no pending fields remain, set `status` to `verified` (and `supply_status` / `pricing_status` as they now stand).
4. Re-run `scripts/export.py` so the CSVs and margin sheet update.

Only products with `data_status.status` = `verified` should be treated as ready to publish. Pending products can be imported as drafts for review but should not go live until finished.
