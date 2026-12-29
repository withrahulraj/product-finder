# Google Merchant Center attribute guide

Based on Google's Product data specification (https://support.google.com/merchants/answer/7052112). Google changes rules from time to time: when a rule here matters for a decision, re-check that page.

Legend: **R** = required by GMC · **R\*** = required when the condition applies · **SR** = strongly recommended (affects approval or ad performance) · **Legal** = required by local law, not by Google as such.

---

## 1. Universal fields (every product)

| Attribute | Status | Notes |
|---|---|---|
| `id` | R | Unique, stable. Use your SKU (one per variant). |
| `title` | R | ≤150 characters. See title patterns in SKILL.md. |
| `description` | R | Plain text, ≤5,000 characters. |
| `link` | R | Product page URL on the store (filled after import). |
| `image_link` | R | Main image. No watermarks, text overlays, or placeholders. |
| `additional_image_link` | SR | Up to 10 more images. |
| `availability` | R | `in_stock`, `out_of_stock`, `preorder`, `backorder`. |
| `availability_date` | R\* | When `availability` is `preorder`. |
| `price` | R | With currency. Includes VAT/GST everywhere except US and Canada. |
| `sale_price` | optional | |
| `condition` | R\* | Required for used/refurbished. Always send `new` for these products anyway. |
| `google_product_category` | SR | One category, preferably the numeric ID. |
| `product_type` | SR | Your own category path, ≤750 chars. Used for bidding and reporting. |
| `shipping` / shipping settings | R | Usually set at account level in Merchant Center; make sure delivery times you record are realistic. |

## 2. Product identifiers — the private-label case

| Attribute | Status | Rule for non-branded / private-label products |
|---|---|---|
| `brand` | R (new products, except books, films, music) | Use the **store's own brand**. Never "Generic", "N/A", or the supplier's name. If a product truly has no brand, leave empty. |
| `gtin` | R\* when the product has one | Only real, valid GTINs (UPC/EAN/ISBN). Never guess. If the store buys GS1 barcodes, they go here. |
| `mpn` | R\* if no GTIN | Must be a real manufacturer part number. For your own private label, your own SKU can serve as MPN together with your brand. |
| `identifier_exists` | R\* | Set `no` when the product has no GTIN and no brand + MPN pair. Do **not** set `no` if it does have identifiers. |

Default for generic dropship items: `brand` = store brand, `gtin` = empty, `mpn` = empty, `identifier_exists` = `no`.

## 3. Conditionally required (any category)

| Attribute | When |
|---|---|
| `multipack` | Product is several identical items sold together that you assembled (e.g. "set of 6 glasses" you bundled). Required in AU, BR, CZ, FR, DE, IT, JP, NL, ES, CH, UK, US. |
| `is_bundle` | Main product + different accessories sold together (e.g. lamp + bulb). Same countries as above. |
| `adult` | Product contains sexually suggestive content. |
| `certification` | Product needs an official certification shown, e.g. **EU energy label** (lamps, light sources, appliances). EU, EFTA and UK. |
| `energy_efficiency_class` (+ min/max) | Where local law requires it — UK, Switzerland, Norway. (EU uses `certification` instead.) |
| `unit_pricing_measure` / `unit_pricing_base_measure` | Where local law requires a unit price, typically in the EU and Switzerland for goods sold by weight, volume, length or area (e.g. flooring per m², paint per litre). |
| `warranty` | Where a warranty must be shown (e.g. Quebec, Canada). |

## 4. Apparel & Accessories (Google category 166 and below)

| Attribute | Status |
|---|---|
| `color` | R for apparel targeting **BR, FR, DE, JP, UK, US** (and for free listings everywhere). |
| `gender` | R same countries. `male`, `female`, `unisex`. |
| `age_group` | R same countries. `newborn`, `infant`, `toddler`, `kids`, `adult`. |
| `size` | R for Clothing (1604) and Shoes (187) in those countries, and for anything sold in several sizes. |
| `size_system` | SR. `UK`, `US`, `EU`, `AU`, `JP`, … — match the target country. |
| `size_type` | SR. `regular`, `petite`, `plus`, `tall`, `big`, `maternity`. |
| `material` | R\* when it distinguishes variants; otherwise SR. ≤200 chars, separate multiple with `/` (e.g. `Cotton/Linen`). |
| `pattern` | R\* when it distinguishes variants; otherwise SR. |

Outside those countries, still fill them — they improve matching and are needed for free listings.

## 5. Variants

| Attribute | Rule |
|---|---|
| `item_group_id` | R for variants in BR, FR, DE, JP, UK, US and for free listings. One value per product group (use the parent SKU), stable over time. |
| `item_group_title` | Same title for all variants in a group. |
| `variant_option` | Lists the properties that make the variants different. |
| Variant attributes | `color`, `size`, `material`, `pattern`, `age_group`, `gender` — vary across variants, consistent within each variant. Each variant has its own `id`, `price`, `image_link`, and `gtin` (if any). |

## 6. Recommended for most physical products

| Attribute | Notes |
|---|---|
| `product_length`, `product_width`, `product_height` | cm or in, one unit consistently. Assembled size. |
| `product_weight` | lb, oz, g or kg. Assembled weight. |
| `shipping_weight` / `shipping_length/width/height` | If carrier-calculated shipping is used. |
| `product_detail` | Up to 100 `section:name:value` specs. No prices, shipping, or company names. |
| `product_highlight` | 2–100 bullets, ≤150 chars each. |
| `material`, `color`, `pattern` | For any category where shoppers filter by them. |

---

## 7. Category matrix

What to collect per common category. GMC-required items from sections 1–5 always apply; this table adds what that category needs on top. "Legal" items depend on the target country's law.

| Category (Google top level) | Must collect | Strongly recommended specs | Legal / compliance flags |
|---|---|---|---|
| **Clothing** (Apparel > Clothing 1604) | color, size, gender, age_group, item_group_id | material (fabric composition), pattern, size_system, size_type, fit, care instructions | Textile fibre labelling (EU/UK): fibre composition % |
| **Shoes** (187) | color, size, gender, age_group, item_group_id | material (upper/sole), size_system, width | EU footwear labelling (upper/lining/sole materials) |
| **Jewellery & watches** | color, gender, age_group | material (metal/stone, plating), dimensions, chain length | Nickel-free claims only if proven; hallmarking for precious metals (UK) |
| **Bags & accessories** | color, gender, age_group | material, dimensions, capacity, closure type | — |
| **Lighting** (Home & Garden > Lighting) | dimensions, color | product_weight, wattage, bulb/socket type, bulb included?, colour temperature (K), lumens, voltage/plug type for the country, IP rating (outdoor/bathroom), cable length, dimmable | EU/UK energy label for light sources (`certification` / `energy_efficiency_class`); CE/UKCA marking; correct plug for country |
| **Furniture** | dimensions, color, material | product_weight, max load, assembly required, seat height | Fire safety (UK furniture regulations for upholstered items) |
| **Home décor / textiles** | color, material, dimensions | pattern, care instructions, set size (multipack?) | Textile labelling (EU/UK) |
| **Flooring & building materials** | dimensions (per piece), material, color | thickness, coverage per box (m²/sq ft), pieces per box, finish, installation type (click/glue), suitable rooms, wear layer, AC rating | `unit_pricing_measure` per m² where law requires (EU/CH); sell by box with coverage stated |
| **Kitchen & dining** | material, dimensions, color | capacity, dishwasher safe, oven/microwave safe, set size | Food-contact material compliance (EU/UK) |
| **Electronics & gadgets** | gtin if one exists, color | dimensions, weight, battery type/capacity, compatibility, plug/voltage, connectivity | CE/UKCA/FCC; battery shipping rules; never "compatible with [brand]" in the brand field |
| **Toys & games** | age_group | dimensions, material, number of pieces, battery needs | Toy safety (EN 71 / CE / UKCA; CPC in US); small-parts warnings |
| **Baby & toddler** | age_group, color | material, dimensions, size | Strict safety rules — avoid sleep products, car seats, and anything regulated unless certified |
| **Pet supplies** | color, size (if sized) | material, dimensions, pet size/weight range | — |
| **Sports & outdoors** | color, size (if sized), gender, age_group (if worn) | material, dimensions, weight capacity | — |
| **Beauty & personal care** | — | size/volume, ingredients | Cosmetics regulation; avoid health claims; many are restricted — usually skip for dropshipping |

If a category isn't listed, open the Google product category and fill: universal fields, identifiers, `color`, `material`, dimensions/weight, and 5–10 `product_detail` specs a shopper would compare.

---

## 8. Country table

| Country | Code | Currency | Price incl. tax? | Units | Size system | Apparel attrs required | Notes |
|---|---|---|---|---|---|---|---|
| United States | US | USD | No (tax excluded) | Imperial (in, lb) | US | Yes | Tax set in Merchant Center account. |
| Canada | CA | CAD | No | Metric (show imperial too) | US/CA | No (still fill) | Bilingual (EN/FR) needed for Quebec. |
| United Kingdom | GB | GBP | Yes (VAT) | Metric (imperial common for some goods) | UK | Yes | Energy label via `energy_efficiency_class`; UKCA/CE. |
| Ireland | IE | EUR | Yes | Metric | UK/EU | No (still fill) | EU rules (energy label, unit pricing where required). |
| Germany | DE | EUR | Yes | Metric | EU/DE | Yes | Strict on unit pricing (Grundpreis) and energy labels. German-language copy. |
| France | FR | EUR | Yes | Metric | EU/FR | Yes | French-language copy. |
| Netherlands | NL | EUR | Yes | Metric | EU | No (still fill) | Dutch copy; EU rules. |
| Spain / Italy | ES / IT | EUR | Yes | Metric | EU/IT | No (still fill) | Local-language copy; EU rules. |
| Australia | AU | AUD | Yes (GST) | Metric | AU | No (still fill) | Multipack/bundle required. |
| Japan | JP | JPY | Yes | Metric | JP | Yes | Japanese copy. |
| Brazil | BR | BRL | Yes | Metric | BR | Yes | Portuguese copy. |
| Other | — | Local | Usually yes | Usually metric | Local | Check | Re-check the GMC spec for that country. |

Copy language must match the country's main language (Merchant Center checks it).

---

## 9. Restricted and prohibited — skip these when sourcing

**Prohibited on Google Shopping:** counterfeit goods; weapons, weapon parts and ammunition; explosives and fireworks; recreational drugs and drug paraphernalia; products that enable dishonest behaviour (fake IDs, hacking tools); endangered-animal products.

**Restricted (needs approval or isn't allowed in many countries):** alcohol; tobacco and vapes; healthcare and medicines, supplements with claims; adult products; gambling; financial products; anything with health or medical claims (e.g. "posture corrector cures back pain").

For a new store, stay out of restricted categories entirely.

---

## 10. Store-level requirements (account suspension risks)

Merchant Center reviews the whole store, not only the feed. Remind the owner to check these before submitting products:

| Area | What Google expects |
|---|---|
| Price & availability match | The price, sale price, currency and stock status on the product page must match the feed exactly (including VAT where it applies). Mismatches cause disapprovals and account warnings. |
| Landing page | Product page loads, shows the same product, a buy button, and works on mobile. No pop-ups blocking the product. |
| Contact information | Real business contact details (email and/or phone, address where possible). |
| Return and refund policy | Clear policy page; also set return policy in Merchant Center. UK/EU distance selling: 14-day right to cancel. |
| Shipping policy | Delivery times and costs that match Merchant Center shipping settings. |
| Terms, privacy policy | Present and linked in the footer. |
| Secure checkout | HTTPS everywhere; recognised payment methods. |
| Honest claims | No fake reviews, fake countdown timers, misleading discounts or invented "was" prices. |
| Misrepresentation | Don't hide who you are, what you sell, or material costs. Copying another store's content wholesale is a common suspension cause. |

These are outside this skill's product research, so the agent only flags them in the report's "Before publishing" list.
