# Data verification, self-resolution and publish-ready output

The pipeline runs **without the store owner**. This skill's output goes straight to the next agent (product-seo-optimise-), which uploads and **publishes** the products. Nothing is left in draft and nobody fills gaps by hand. So this skill has two jobs, and must do both:

1. **Never present a guess as a fact.** Every value you fill has evidence.
2. **Hand over products that can be published as they are.** Resolve missing data yourself. Where a single optional field truly can't be verified, leave just that field empty; don't block the product.

---

## 1. Every filled value needs evidence

For every field you fill (specs, GMC attributes, variant options and images, supplier price, shipping, delivery days, competitor prices), record in the product's `evidence` object:

| Key | What to write |
|---|---|
| `value` | The value as filled in the record |
| `source` | The URL of the page it came from (a page you opened in this run) |
| `source_type` | `supplier_page`, `supplier_spec_sheet`, `second_supplier`, `competitor_listing`, `marketplace`, `official_doc`, `customer_reviews`, `customer_photos`, `calculated` |
| `confidence` | `high` or `medium` (see §2) |
| `checked_on` | Date you saw it (YYYY-MM-DD) |
| `quote` | **Required** (except `calculated`): the exact words or number as the page shows them, e.g. `"Shade material: opal glass"`, `"US $14.50"`. Short is fine; it must be copied, not paraphrased. |
| `note` | Optional: conversion done, conflicts found and how settled. **Required for `calculated`**: the formula, e.g. `(14.50 + 3.20) × 0.79` |

The `source` must be a page you opened and read in this run, logged in the journal for this product. Never a URL you remember, guess or build; a made-up URL counts as invented data.

**Quotes are checked.** When the source page was saved as a snapshot (`worklog.py page --snapshot` / `--fetch`), `validate.py` looks for the quote on the saved page; a quote that isn't there fails gate G10. Supplier price and shipping cost must always be quoted from the saved chosen-supplier page, and at least 3 quotes per product must be verified this way. Spec values read from an image (spec table photo, size chart) can't be found in page text: save the page, quote what the image says, and add `"quote_from_image": true` with `"note": "spec image 3"`. Such quotes aren't counted as verified, so quote at least 3 other values that are in the page text. Never use `quote_from_image` for supplier price or shipping cost.

```json
"evidence": {
  "material": {"value": "Glass/Metal", "source": "https://...", "source_type": "supplier_spec_sheet", "confidence": "high", "checked_on": "2026-12-29", "quote": "Material: Glass + Metal", "note": "Also stated by second supplier; photos match"},
  "product_weight": {"value": "1.6 kg", "source": "https://...", "source_type": "supplier_page", "confidence": "medium", "checked_on": "2026-12-29", "quote": "Package weight: 1.6kg"},
  "landed_cost": {"value": "13.98 GBP", "source": "", "source_type": "calculated", "confidence": "high", "checked_on": "2026-12-29", "note": "(14.50 + 3.20) × 0.79"}
}
```

Fields that don't apply (e.g. `gender` for a lamp) need no evidence entry.

---

## 2. Confidence levels

| Level | When | May it fill the field? |
|---|---|---|
| `high` | Stated clearly on the supplier's own page or spec sheet **and** confirmed by a second independent source (a second supplier, photos, customer photos, an official document, consistent reviews). Unit conversions of a high value stay high. | Yes |
| `medium` | Stated clearly on **one** reliable source, nothing contradicts it. | Yes |
| `low` | Inferred, ambiguous, only in a marketplace title, only guessed from a photo, from an unreliable page, or sources disagree and nothing settles it. | **No.** The field stays empty. |

Never evidence: your general knowledge of what such products usually have, a different product's spec, an AI summary, a search snippet you didn't open, or a value you "would expect".

Calculated values (landed cost, margin, unit price per m²) are `calculated` and take the lowest confidence of their inputs.

---

## 3. Resolve missing data yourself first

When a value is missing, low confidence or contradictory, **work it out yourself before giving up on it.** In this order:

1. **Read the whole supplier page again**: spec table, description, text inside images (size charts and spec images often hold the data), variant selector, Q&A, packaging photos.
2. **Check 2–3 more suppliers of the same item** (same photos or same factory model number). Generic items are usually sold by many; one of them often lists the missing spec.
3. **Check the factory/wholesale listing** (Alibaba, Made-in-China, 1688): factories list materials, dimensions, weight and certifications in more detail than dropshippers.
4. **Read customer reviews and customer photos**: they confirm material, real size, colour accuracy and fit.
5. **Check competitor listings of the same item** in the target country: useful to **confirm** a value you already have from a supplier (raising it to `high`), not as the only source for a spec.
6. **Settle contradictions** by source quality: supplier spec sheet > supplier description > marketplace title. If two equally good sources still disagree, the field stays empty, or switch to another supplier whose data is consistent.

### Variants and variant images

- Every variant you offer needs its own option values, price, SKU and **its own image**. Find the image on the supplier page (variant selector images), on another supplier of the same item, or in the factory listing.
- **If a variant's image or option data can't be found anywhere, drop that variant.** Don't offer a variant you can't show or describe. Keep the variants that are fully backed.
- Never reuse one colour's photo for another colour.

### Images in general

- Record every usable supplier image URL (main, extra angles, details, variants). Supplier images are the starting point: the next agent cleans, converts and renames them before publishing. Note in `images_note` anything it should know (e.g. "image 3 has a supplier watermark").

---

## 4. When something still can't be verified

After §3, decide by what kind of data it is:

| What's missing | What you do |
|---|---|
| An **optional or recommended** field (e.g. weight, pattern, extra product_detail specs, lumens) | Leave **that field empty** and list it in `omitted_fields` with the reason. The product stays **publish-ready**. |
| A **GMC-required field for that category and country** (e.g. colour, size, gender, age group for apparel in GB/US; an energy label where the law needs one) | The product can't be published honestly without it. **Replace the product** with the next-best candidate from your shortlist whose data is complete. |
| **Supply** (no supplier page shows price, shipping to the country, delivery time and stock) | Replace the product. A product nobody can ship can't be published. |
| **Competitor pricing** | Need 3+ prices from the target country, each with URL (gate G2). With fewer, keep searching or replace the product. |
| A **compliance document** the law needs to sell it there (e.g. UKCA/CE for mains electrical goods, EN 71 for toys) that the supplier doesn't show | Replace the product. Don't publish something that may be illegal to sell. |
| A **Google product category ID** | Look it up in Google's taxonomy file; it is always findable. If the file can't be reached, give the path and leave the ID empty (GMC accepts the path). |

This is why Pass 1 gathers 2–3× more candidates than needed: the spares replace products that can't be completed. If the spares run out, research more candidates. Only if the niche truly has no more, deliver fewer products and say so in the report, rather than delivering products that can't be published.

---

## 5. How it's recorded

Every product carries:

```json
"publish_ready": true,
"omitted_fields": [
  {"field": "product_weight", "reason": "No supplier lists weight; 4 suppliers and factory listing checked", "unverified_lead": "", "lead_source": ""},
  {"field": "pattern", "reason": "Not stated; photos ambiguous (solid or slub texture)", "unverified_lead": "Solid", "lead_source": "https://..."}
],
"pricing_confidence": "high",
"single_source_fields": ["plug"]
```

- `publish_ready` is `true` only when every GMC-required field is filled with evidence, supply is confirmed (2+ supplier listings) and pricing has at least 3 competitor prices, and the product passes every gate in SKILL.md section 0. Every product you deliver must be `true`.
- `omitted_fields` lists optional fields left empty and why. The `unverified_lead` is a note only: it is **never** written into any field or CSV.
- `pricing_confidence`: `high` with 5+ competitor prices, `medium` with 3–4.
- `single_source_fields`: fields filled at `medium` confidence, for transparency.
- Store-level items (store brand if not given, product URL after upload) are filled by the next agent from the store. They are not gaps: list them in `gmc_audit.handled_downstream`.

---

## 6. How it shows in the outputs

| Output | What appears |
|---|---|
| `products.json` | `evidence`, `publish_ready`, `omitted_fields`, `pricing_confidence`, `research_log` on every product |
| `shopify-products.csv` / `woocommerce-products.csv` | Publish-ready products are set to **active / published**. Omitted fields are simply empty. (A product that isn't publish-ready is exported as a draft and the exporter warns; that should never happen in a finished run.) |
| `profit-margin.csv` | Columns `Publish ready`, `Pricing confidence`, `Omitted fields` |
| `omitted-fields.csv` | One row per omitted field: SKU, field, reason. A record for transparency, not a to-do list. |
| `research-report.md` | Products delivered, products replaced (and why), and the most common omitted fields |
