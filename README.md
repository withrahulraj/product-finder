# Product Finder

An agent skill that turns any AI agent into a **master e-commerce product researcher**.

Give it a **niche** and a **target country**. It takes its time (at least 1–2 hours of real analysis for 20+ products) and finds **20–25 strictly non-branded, rebrandable products across 4 categories**, cross-checks each one against competitors in that country, audits every product against **Google Merchant Center** requirements for its category, prices it from the real market, and hands back **ready-to-import Shopify and WooCommerce CSVs** plus a separate **profit-margin sheet**.

It never guesses: every value it fills has a source and a confidence level, and anything it can't find or confirm (a spec, supplier stock or shipping, competitor prices) is left empty and marked **`pending`**, so you can filter those products and finish them later.

---

## How to use it

Point your agent at this repository and say:

> Read the skill in this repo (start with `SKILL.md`).
> My niche: **minimalist home lighting**
> My target country: **United Kingdom**

Optional extras you can add: `store brand: YourBrand`, `output: shopify` (or `woocommerce`, default both), `price band: £20–£80`, `business model: private_label`, `product count: 25`.

Every run starts fresh: the agent ignores earlier runs and applies the rules again to the new niche and country.

## What you get back

| File | What it is |
|---|---|
| `products.json` | Full research record for every product (source of truth) |
| `shopify-products.csv` | Ready to import in Shopify → Products → Import (imports as drafts) |
| `woocommerce-products.csv` | Ready to import in WooCommerce → Products → Import (imports as drafts) |
| `profit-margin.csv` | One row per product: landed cost, competitor prices, retail price, profit per sale, margin %, markup |
| `pending-review.csv` | One row per unverified item: product, field, why it's pending, what's needed to confirm it |
| `research-report.md` | The 4 categories, product table, competitor notes, launch plan, and what to fix before publishing |

## What the agent does

1. Sets the country context (currency, VAT, language, units, size system, GMC rules).
2. Picks 4 categories with proven demand and maps each to a Google product category.
3. Builds each category's Merchant Center field checklist **before** searching.
4. Sources candidates from 30+ demand and supply sites — Amazon, Google Shopping, Google Trends, Meta Ad Library, TikTok, competitor Shopify stores, AliExpress, CJdropshipping, Zendrop, Spocket, Alibaba, 1688, Made-in-China, DHgate, Global Sources, IndiaMART, BigBuy, Faire, Ankorstore and more.
5. Rejects anything branded, licensed, copied, prohibited or restricted (checked twice, no exceptions).
6. Deep-analyses each product, one at a time, in five research passes (wide sweep, filter, deep dive, verify, sceptical review), logging every page it opened: demand signals, saturation, review mining, supplier reliability, shipping, seasonality, and a 10-point winning-product score.
7. Audits every product field-by-field against Merchant Center, recording a source and confidence for each value and marking anything unverified as `pending` (never inventing data or GTINs).
8. Cross-checks every product against at least 3 competitors (5+ for hero products) in the target country and prices from the market, not from the supplier.
9. Calculates profit per sale and margin after VAT and payment fees.
10. Writes SEO-ready titles and descriptions, bundle ideas, ad angles and launch priority.
11. Exports the files and runs a final self-review.

## Repository layout

```
product-finder/
├── SKILL.md                       # The instructions the agent follows (start here)
├── references/
│   ├── research-depth.md          # How long to spend and the five research passes
│   ├── data-verification.md       # Evidence, confidence levels and pending rules
│   ├── expert-playbook.md         # How an expert judges products
│   ├── gmc-attributes.md          # Google Merchant Center spec, category matrix, country table
│   ├── sourcing.md                # 30+ sources and what to record from each
│   └── export-formats.md          # Shopify, WooCommerce, margin and pending sheet columns
├── examples/
│   └── products.example.json      # Record format (example data)
├── templates/
│   ├── shopify-products.csv       # Example Shopify import file
│   ├── woocommerce-products.csv   # Example WooCommerce import file
│   ├── profit-margin.csv          # Example margin sheet
│   └── pending-review.csv         # Example pending to-do list
└── scripts/
    └── export.py                  # products.json → all four CSVs (Python 3, no dependencies)
```

## Running the exporter yourself

```bash
python3 scripts/export.py products.json --out ./output --format both
```

Options: `--format shopify|woocommerce|both`, `--display-weight-unit kg` (Shopify), `--weight-unit kg|g|lbs|oz` and `--dim-unit cm|mm|m|in|yd` (must match your WooCommerce settings). VAT and payment-fee rates for the margin sheet come from `run.vat_rate_pct` and `run.payment_fee_pct` in `products.json`.

## Before you publish

- Finish the items in `pending-review.csv` (filter `data-pending` in your store). Only publish products whose data status is `verified`.
- Fill in your brand and any GS1 barcodes you own.
- Replace supplier photos with your own (Merchant Center rejects watermarked or promotional images).
- Order samples of your hero products.
- If you use a WooCommerce Google feed plugin other than *Google for WooCommerce*, rename the `meta:_wc_gla_*` columns to that plugin's fields (see `references/export-formats.md`).
- Make sure your store meets Merchant Center's store-level rules (contact info, returns, shipping policy, price match) — see `references/gmc-attributes.md` §10.

## Notes

- The agent reads public pages only. It never signs in, contacts suppliers, or buys anything.
- Google, Shopify and WooCommerce change their rules and formats from time to time; the reference files say where each rule comes from so it can be re-checked.

---

### বাংলায় সংক্ষেপে

এজেন্টকে বলুন: "এই রিপোর `SKILL.md` পড়ো। আমার নিশ: ___, টার্গেট কান্ট্রি: ___"। এজেন্ট ৪টা ক্যাটাগরিতে ২০–২৫টা নন-ব্র্যান্ডেড প্রোডাক্ট খুঁজবে, প্রতিটা প্রোডাক্ট কম্পিটিটরদের সাথে মিলিয়ে দেখবে, Google Merchant Center-এর দরকারি সব ফিল্ড চেক করবে, বাজার দেখে রিটেল প্রাইস ঠিক করবে, আর Shopify ও WooCommerce-এ সরাসরি ইমপোর্ট করার মতো CSV ফাইল আর আলাদা প্রফিট মার্জিন শিট দেবে। ২০টা বা বেশি প্রোডাক্টের জন্য অন্তত ১–২ ঘণ্টা সময় নিয়ে প্রতিটা প্রোডাক্ট আলাদা করে ডিপ অ্যানালাইসিস আর ক্রস-চেক করবে। সব প্রোডাক্ট অবশ্যই নন-ব্র্যান্ডেড হবে। কোনো তথ্য (স্পেক, সাপ্লায়ার স্টক/শিপিং, দাম) খুঁজে না পেলে বা নিশ্চিত না হলে বানিয়ে বসাবে না: ঘরটা খালি রেখে `pending` মার্ক করবে, আর `pending-review.csv`-তে কী বাকি আছে তার তালিকা দেবে। প্রতিবার নতুন করে কাজ শুরু করবে, আগের রানের কিছু মনে রাখবে না।
