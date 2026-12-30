# Product Finder

An agent skill that turns any AI agent into a **master e-commerce product researcher**.

Give it a **niche** and a **target country**. It takes its time (at least 1–2 hours of real analysis per 20 products) and builds a **candidate pool of about 50 strictly non-branded, rebrandable products across 4 categories**, keeping only the best: strongest Google search demand and SEO potential, complete verifiable data. It cross-checks each one against competitors in that country, audits every product against **Google Merchant Center** requirements for its category, prices it from the real market, proves every product with the URLs it actually read (products without proof are rejected by a built-in validator), and hands back **publish-ready Shopify and WooCommerce CSVs** plus a separate **profit-margin sheet**. The next agent in the pipeline ([Product-seo-optimise-](https://github.com/withrahulraj/Product-seo-optimise-)) picks the 20–25 lowest-risk products for Google Merchant Center, optimises them and publishes them.

It runs on its own and never guesses: every value it fills has a source and a confidence level. Missing data it resolves itself (more suppliers, factory listings, spec images, reviews). An optional field it still can't verify is left empty without blocking the product; a product missing required data, supply or pricing is replaced by a better candidate. Every product gets a GMC risk level and a rank.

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
| `shopify-products.csv` | Shopify import file; publish-ready products import as active |
| `woocommerce-products.csv` | WooCommerce import file; publish-ready products import as published |
| `profit-margin.csv` | One row per product: landed cost, competitor prices, retail price, profit per sale, margin %, markup |
| `omitted-fields.csv` | One row per optional field left empty because it couldn't be verified (a record, not a to-do list) |
| `research-report.md` | The 4 categories, product table, competitor notes, launch plan, and what to fix before publishing |

## What the agent does

1. Sets the country context (currency, VAT, language, units, size system, GMC rules).
2. Picks 4 categories with proven demand and maps each to a Google product category.
3. Builds each category's Merchant Center field checklist **before** searching.
4. Sources candidates from 30+ demand and supply sites — Amazon, Google Shopping, Google Trends, Meta Ad Library, TikTok, competitor Shopify stores, AliExpress, CJdropshipping, Zendrop, Spocket, Alibaba, 1688, Made-in-China, DHgate, Global Sources, IndiaMART, BigBuy, Faire, Ankorstore and more.
5. Rejects anything branded, licensed, copied, prohibited or restricted (checked twice, no exceptions).
6. Deep-analyses each product, one at a time, in five research passes (wide sweep, filter, deep dive, verify, sceptical review), logging every page it opened: demand signals, saturation, review mining, supplier reliability, shipping, seasonality, and a 10-point winning-product score.
7. Audits every product field-by-field against Merchant Center, recording a source and confidence for each value, resolving gaps itself, and setting a GMC risk level (never inventing data or GTINs).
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
│   ├── data-verification.md       # Evidence, confidence, resolving gaps, publish-ready rules
│   ├── expert-playbook.md         # How an expert judges products
│   ├── gmc-attributes.md          # Google Merchant Center spec, category matrix, country table
│   ├── sourcing.md                # 30+ sources and what to record from each
│   ├── export-formats.md          # Shopify, WooCommerce, margin and omitted-fields columns
│   └── free-resources.md          # Free expert sources and methods (search demand, ads, reviews, trademarks, recalls)
├── examples/
│   └── products.example.json      # Record format (example data)
├── templates/
│   ├── shopify-products.csv       # Example Shopify import file
│   ├── woocommerce-products.csv   # Example WooCommerce import file
│   ├── profit-margin.csv          # Example margin sheet
│   └── omitted-fields.csv         # Example omitted-fields record
├── scripts/
│   ├── worklog.py                 # Tamper-evident work journal: real timestamps, phase and product time floors, page snapshots
│   ├── worklog_profile.json       # This skill's phases and floors
│   ├── validate.py                # Hard research gates: checks products.json against the journal and the saved pages
│   └── export.py                  # products.json → CSVs, after the same gate checks (Python 3, no dependencies)
└── tests/
    └── run_test.py                # Offline self-test: an honest run passes, edited / rushed / invented runs fail
```

## Running the exporter yourself

```bash
python3 scripts/export.py products.json --out ./output --format both
```

The exporter first checks every product against the hard research gates (SKILL.md section 0): 3+ demand signals including Google search, 3+ competitor product pages on 3 websites, 2+ suppliers, 10+ pages read, an exact quote for every value, a trademark search, and every page matched to the run's work journal (`worklog.jsonl`, written by `scripts/worklog.py` while the agent works, with real timestamps chained by SHA-256 so it can't be typed afterwards or edited). The run must also meet its time floors: about 3 hours for a pool of 50. Products without proof are rejected and listed in `rejected-products.csv`; a run that fails a run-level gate exports nothing. Run the same check on its own with `python3 scripts/validate.py run/products.json`, and the self-test with `python3 tests/run_test.py`.

What the gates can and can't do: they make a rushed or invented run fail loudly and make faking slow and deliberate. They can't prove a page said what the agent wrote unless the page was saved as a snapshot, which is why the key pages must be saved.

Options: `--format shopify|woocommerce|both`, `--display-weight-unit kg` (Shopify), `--weight-unit kg|g|lbs|oz` and `--dim-unit cm|mm|m|in|yd` (must match your WooCommerce settings). VAT and payment-fee rates for the margin sheet come from `run.vat_rate_pct` and `run.payment_fee_pct` in `products.json`.

## One-time store setup (not per run)

The pipeline publishes on its own, so these are store settings to get right once:

- Give the agent your store brand (`store brand: YourBrand`) so `brand` is filled; add any GS1 barcodes you own.
- Images: the next agent (Product-seo-optimise-) cleans, converts and renames supplier images before publishing.
- If you use a WooCommerce Google feed plugin other than *Google for WooCommerce*, rename the `meta:_wc_gla_*` columns to that plugin's fields (see `references/export-formats.md`).
- Make sure your store meets Merchant Center's store-level rules (contact info, returns, shipping policy, price match) — see `references/gmc-attributes.md` §10.

## Notes

- The agent reads public pages only. It never signs in, contacts suppliers, or buys anything.
- Google, Shopify and WooCommerce change their rules and formats from time to time; the reference files say where each rule comes from so it can be re-checked.

---

### বাংলায় সংক্ষেপে

এজেন্টকে বলুন: "এই রিপোর `SKILL.md` পড়ো। আমার নিশ: ___, টার্গেট কান্ট্রি: ___"। এজেন্ট নিজে নিজে পুরো কাজ করবে, মাঝে কিছু জিজ্ঞেস করবে না। ৪টা ক্যাটাগরিতে প্রায় ৫০টা নন-ব্র্যান্ডেড প্রোডাক্টের একটা পুল বানাবে, শুধু সেরাগুলো নিয়ে: গুগলে সার্চ ডিমান্ড আর SEO সম্ভাবনা সবচেয়ে ভালো, আর সব তথ্য যাচাই করে পাওয়া যায় এমন প্রোডাক্ট। প্রতি ২০টা প্রোডাক্টের জন্য অন্তত ১–২ ঘণ্টা সময় নিয়ে (কয়েক মিনিটে শেষ হলে ভ্যালিডেটর পুরো রান বাতিল করে দেয়), মনগড়া নয়, আসলে পেজ খুলে পড়ে, প্রতিটা আলাদা করে ডিপ অ্যানালাইসিস আর কম্পিটিটরের দামের সাথে ক্রস-চেক করবে। প্রতিটা প্রোডাক্টে লিংকসহ প্রমাণ লাগবে: অন্তত ২টা ডিমান্ড সিগন্যাল, ৩টা কম্পিটিটর, ২টা সাপ্লায়ার আর ৮টা পড়া পেজ; না থাকলে প্রোডাক্ট বাতিল। সব প্রোডাক্ট অবশ্যই নন-ব্র্যান্ডেড হবে। কোনো তথ্য বানিয়ে বসাবে না: মিসিং তথ্য নিজে খুঁজে বের করবে, তারপরও কোনো অপশনাল ঘর নিশ্চিত না হলে শুধু সেই ঘরটা খালি রাখবে, প্রোডাক্ট আটকাবে না। দরকারি তথ্য, সাপ্লাই বা দাম নিশ্চিত না হলে প্রোডাক্টটা বাদ দিয়ে ভালো আরেকটা নেবে। প্রতিটা প্রোডাক্টে GMC ঝুঁকি (low/medium/high) আর র‍্যাঙ্ক থাকবে, যাতে পরের এজেন্ট (Product-seo-optimise-) সবচেয়ে কম ঝুঁকির ২০–২৫টা বেছে পাবলিশ করতে পারে। প্রতিবার নতুন করে কাজ শুরু করবে, আগের রানের কিছু মনে রাখবে না।
