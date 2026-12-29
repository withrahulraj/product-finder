# Export formats

`products.json` is the source of truth. The two CSVs are generated from it, either by `scripts/export.py` or by hand using the rules below. Save CSVs as **UTF-8, comma-separated, with a header row**; quote any cell that contains a comma, quote mark or line break.

---

## 1. Shopify product CSV

Column names follow Shopify's current product CSV (Shopify Help Center → "Using CSV files to import and export products", checked Dec 2026). Shopify still accepts older names such as `Handle` / `Body (HTML)` / `Variant Price`, but use the current ones.

### Columns used (in this order)

| Column | Fill with |
|---|---|
| `Title` | Product title (first row of the product only). |
| `URL handle` | Lower-case, letters/numbers/dashes, unique per product. Repeat on every row of the same product. |
| `Description` | Description (HTML allowed in Shopify; plain paragraphs wrapped in `<p>` are fine). |
| `Vendor` | Store brand (`brand`). |
| `Product category` | Shopify Standard Product Taxonomy breadcrumb or ID (e.g. `Home & Garden > Lighting > Lamps`). Leave blank if unsure. |
| `Type` | `product_type` last level (e.g. `Pendant Lights`). |
| `Tags` | Comma-separated: niche, category, key attributes. |
| `Published on online store` | `false` (owner reviews before publishing). |
| `Status` | `draft`. |
| `SKU` | Variant SKU (your own, e.g. `PF-LGT-001-BLK`). |
| `Barcodes` | GTIN if any, else blank. |
| `Option1 name` / `Option1 value` | First option (e.g. `Color` / `Black`). For a product with no options: `Title` / `Default Title`. |
| `Option2 name` / `Option2 value` | Second option (e.g. `Size`), if any. |
| `Option3 name` / `Option3 value` | Third option, if any. |
| `Price` | Suggested retail price, number only (no currency symbol). |
| `Compare-at price` | Only if justified; else blank. |
| `Cost per item` | Landed cost in store currency. |
| `Charge tax` | `true`. |
| `Inventory tracker` | Blank for dropshipping (no tracking) or `shopify` if stock is held. |
| `Inventory quantity` | Blank or a number. |
| `Continue selling when out of stock` | `deny` (or `continue` for dropshipping). |
| `Weight value (grams)` | Shipping weight in grams. |
| `Weight unit for display` | `kg`, `g`, `lb` or `oz` — match the country. |
| `Requires shipping` | `true`. |
| `Fulfillment service` | `manual`. |
| `Product image URL` | One image per row. First row = main image. |
| `Image position` | 1, 2, 3 … |
| `Image alt text` | Short description of the image. |
| `Variant image URL` | Image for that variant (should also appear as a product image). |
| `Gift card` | `false`. |
| `SEO title` | ≤70 characters. |
| `SEO description` | ≤320 characters. |
| `Google Shopping / Google Product Category` | Google category path or ID. |
| `Google Shopping / Gender` | `male` / `female` / `unisex` (apparel). |
| `Google Shopping / Age Group` | `adult`, `kids`, … (apparel). |
| `Google Shopping / MPN` | MPN if any. |
| `Google Shopping / Condition` | `new`. |
| `Google Shopping / Custom Product` | `TRUE` when there is no GTIN and no brand+MPN (= `identifier_exists: no`), else `FALSE`. |
| `Google Shopping / Custom Label 0` | Category name (useful for campaigns). |
| `Google Shopping / Custom Label 1` | Margin band: `margin-high` (≥55%), `margin-mid` (40–55%), `margin-low` (<40%). |
| `Google Shopping / Custom Label 2` | Price band, e.g. `25-50`. |
| `Google Shopping / Custom Label 3` | Season, e.g. `evergreen`, `summer`. |
| `Google Shopping / Custom Label 4` | Launch priority: `hero`, `test`, `filler`. |

### Row rules

- **Product with variants:** the first row carries all product-level fields plus the first variant. Each further variant gets its own row with `URL handle`, option values, `SKU`, `Price`, `Cost per item`, weight, `Variant image URL` — product-level cells left blank.
- **Extra images:** add rows with only `URL handle`, `Product image URL`, `Image position`, `Image alt text`.
- **Colour and size for Google:** Shopify's Google & YouTube channel reads colour/size from the variant options, so name the options exactly `Color` and `Size`.
- **Material, pattern, etc.:** put them in the description and in tags. If the store uses Shopify category metafields, the owner can link options with `Option1 LinkedTo` after import.
- **Markets:** if the store sells in several markets, Shopify adds `Included / [Market]` and `Price / [Market]` columns. Leave them out unless the owner asks.

See `templates/shopify-products.csv` for a filled example.

---

## 2. WooCommerce product CSV (WordPress)

Column names follow WooCommerce's built-in Product CSV Importer (WooCommerce docs, "Product CSV Importer and Exporter"). Unknown columns aren't imported unless they start with `meta:`.

### Columns used (in this order)

| Column | Fill with |
|---|---|
| `Type` | `variable` (parent), `variation` (child), or `simple`. |
| `SKU` | Unique per product and per variation. |
| `GTIN, UPC, EAN, or ISBN` | GTIN if any, else blank. |
| `Name` | Title. For variations: title + option (e.g. `… - Black`). |
| `Published` | `-1` (draft) so the owner reviews first. Use `1` to publish. |
| `Is featured?` | `0`. |
| `Visibility in catalog` | `visible`. |
| `Short description` | Product highlights as a short list. |
| `Description` | Full description. |
| `Tax status` | `taxable`. |
| `In stock?` | `1`. |
| `Stock` | Blank (no stock management) or a number. |
| `Backorders allowed?` | `0`. |
| `Weight (kg)` | Number. The unit in brackets must match the store's WooCommerce settings (`kg`, `g`, `lbs`, `oz`). |
| `Length (cm)` / `Width (cm)` / `Height (cm)` | Numbers. Unit must match the store setting (`cm`, `m`, `mm`, `in`, `yd`). |
| `Sale price` | Blank unless on sale. |
| `Regular price` | Suggested retail price, number only. Leave blank on a `variable` parent. |
| `Categories` | `Niche > Category` (use `>` for hierarchy). |
| `Tags` | Comma-separated. |
| `Images` | Comma-separated image URLs; first is the main image. |
| `Parent` | On `variation` rows: the parent's SKU. Blank otherwise. |
| `Attribute 1 name` | e.g. `Color`. |
| `Attribute 1 value(s)` | Parent: all values comma-separated (`Black, White`). Variation: its single value. |
| `Attribute 1 visible` | `1`. |
| `Attribute 1 global` | `1` (global attributes help filtering). |
| `Attribute 1 default` | Parent only: default value (optional). |
| `Attribute 2 …` | Same pattern for a second attribute (e.g. `Size`). Add `Attribute 3 …` for `Material` on simple products if useful. |
| `meta:_wc_gla_brand` | Store brand. |
| `meta:_wc_gla_mpn` | MPN if any. |
| `meta:_wc_gla_condition` | `new`. |
| `meta:_wc_gla_gender` | Apparel: `male` / `female` / `unisex`. |
| `meta:_wc_gla_ageGroup` | Apparel: `adult`, `kids`, … |
| `meta:_wc_gla_color` | Colour. |
| `meta:_wc_gla_size` | Size. |
| `meta:_wc_gla_sizeSystem` | e.g. `UK`. |
| `meta:_wc_gla_material` | Material. |
| `meta:_wc_gla_pattern` | Pattern. |
| `meta:_wc_gla_multipack` | Number, only for multipacks. |
| `meta:_wc_gla_isBundle` | `yes` only for bundles. |

### About the `meta:_wc_gla_*` columns

These map to the product fields of the **Google for WooCommerce** plugin (formerly Google Listings & Ads), which sends products to Merchant Center. If the store uses a different feed plugin (e.g. Product Feed PRO, CTX Feed, Rank Math), the meta keys differ: export one product that already has these fields filled, read the column names, and rename these columns to match. If no feed plugin is used, delete the `meta:` columns — the core columns still import.

### Row rules

- **Variable product:** one `variable` parent row (no price), then one `variation` row per variant with `Parent` = parent SKU, its own SKU, price, image and **one** value per attribute.
- **Simple product:** a single `simple` row with price.
- Parent rows must come before their variation rows.
- WooCommerce 11.4+ also accepts an `MPN` column; older versions ignore it, so this skill puts MPN in the plugin meta instead.

See `templates/woocommerce-products.csv` for a filled example.

---

## 3. Profit margin sheet (`profit-margin.csv`)

One row per product, so the owner sees every product's numbers at a glance. Amounts are in the store currency unless the column says otherwise.

| Column | Meaning |
|---|---|
| `SKU`, `Title`, `Category` | Product |
| `Supplier` | Supplier and source site |
| `Supplier price`, `Supplier currency` | Wholesale price as listed (supplier currency) |
| `Shipping cost` | Shipping to the target country (supplier currency) |
| `Landed cost` | Supplier price + shipping (+ import costs), converted to store currency |
| `Market low`, `Market median`, `Market high` | Competitor retail prices found in the target country |
| `Competitors checked` | How many competitor listings were compared |
| `Retail price` | Suggested retail price (as shown to shoppers) |
| `Price position` | `budget`, `mid-market` or `premium` versus competitors |
| `VAT rate %` | 0 for US/CA (tax added at checkout) |
| `Net price (ex VAT)` | Retail price ÷ (1 + VAT rate) |
| `Payment fee` | Retail price × payment fee % (default 3%) |
| `Profit per sale` | Net price − landed cost − payment fee |
| `Profit margin %` | Profit per sale ÷ net price × 100 |
| `Markup (x)` | Retail price ÷ landed cost |
| `Delivery days`, `GMC status`, `Score`, `Launch priority` | From the record |
| `Data status` | `verified` or `pending` (from `data_status.status`) |
| `Supply status`, `Pricing status` | `confirmed`/`pending` and `verified`/`pending` |
| `Pending fields` | The fields still to confirm, separated by `; ` |

Ad spend, returns and platform subscription fees are **not** included; say so in the report. If the supply or the cost is pending, the profit cells stay empty: the margin is never estimated.

---

## 4. Pending review sheet (`pending-review.csv`)

One row per pending item, so the owner has a single to-do list of everything that couldn't be verified. Rules for what counts as pending are in `references/data-verification.md`.

| Column | Meaning |
|---|---|
| `SKU`, `Title`, `Category` | Product |
| `Data status`, `Supply status`, `Pricing status` | Product-level status |
| `Field` | The field that is pending (e.g. `material`, `supplier_shipping_to_country`) |
| `Reason` | Why it's pending (not found, low confidence, sources disagree) |
| `What is needed` | What would settle it (supplier confirmation, sample, document, another source) |
| `Unverified lead (not used)` | A possible value seen on a page, shown as a hint only. It is never put in the product CSVs. |
| `Lead source` | Where that hint was seen |

### Pending in the product CSVs

- **Shopify:** pending products get the tags `data-pending` (and `supply-pending` / `price-pending` where they apply), so the owner can filter them in Products. They import as drafts like every product. Pending fields are left empty.
- **WooCommerce:** the same tags, plus the columns `meta:pf_data_status`, `meta:pf_supply_status`, `meta:pf_pricing_status` and `meta:pf_pending_fields`, which the WooCommerce importer stores as custom fields on the product.
