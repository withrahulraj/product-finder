# Sourcing guide

Use several sources per niche: some to prove **demand** in the target country, some to find **supply** that can be sold unbranded. Read public pages only — never sign in, message sellers, start trials, or buy. If a tool needs an account, skip it unless the owner gave you access.

## A. Demand and validation sources

| Source | Use it for | What to record |
|---|---|---|
| **Amazon** (the target country's site: amazon.com, .co.uk, .de, .fr, .com.au, .ca …) | Best Sellers, Movers & Shakers, New Releases in the category; review counts; typical retail price; the questions shoppers ask | Best Sellers Rank, review count and rating, price range, common specs and complaints (1–3★ reviews tell you what to fix). Do **not** source branded Amazon items — use Amazon to validate generic items found elsewhere. |
| **Google Shopping** (in the target country) | What competitors charge; how many sellers list the same item | Price range, number of sellers, typical titles |
| **Google Trends** (set to the target country) | Rising, flat, or seasonal interest | 12-month and 5-year direction, peak months |
| **Competitor Shopify stores** | What sells in the niche; how stores name, bundle and price things | Store, product, price, bundles/upsells. Many stores expose `/products.json` publicly — read-only research is fine; never copy their text or photos. |
| **TikTok / TikTok Shop, Instagram, Pinterest, YouTube Shorts** | Products going viral; how they are demonstrated | Rough engagement, post dates, the "hook" that sells it |
| **eBay** (country site) | Sold listings show real sales volume | Sold count, price |
| **Etsy** | Trend and style signals | Trend only — Etsy items are often original designs; never copy them |
| **Temu / SHEIN** | What's being mass-marketed cheaply; price floor shoppers compare against | Price floor. Avoid products where Temu sells it for less than your landed cost. |
| **Meta Ad Library** (public) | Which products are being advertised now, and for how long | Ads running 30+ days usually mean the product is profitable |
| **Product-research tools** (Minea, Sell The Trend, PiPiADS, Kalodata, Jungle Scout, Helium 10, Exploding Topics) | Extra demand signals | Use only their public/free pages; they need accounts for most data |

## B. Supply sources

### Dropshipping (single units, no stock)

| Source | Best for | What to record |
|---|---|---|
| **AliExpress** | Huge generic range; spec tables | Item ID, seller, price, shipping cost/time to the country, orders, rating, options, local warehouse (US/UK/EU) availability |
| **CJdropshipping** | US/EU/UK warehouses; private-label packaging | Product SKU, cost, warehouse, shipping time, variants |
| **Zendrop** | Faster US/EU delivery, branding/packaging options | Product ID, cost, shipping time per region, branding options |
| **Spocket** | US/EU/UK/AU-based suppliers | Supplier location, cost, shipping time |
| **Syncee** | Global supplier marketplace incl. EU/AU suppliers | Supplier, location, cost |
| **DSers / AutoDS** | Finding the cheapest supplier for an item you already chose | Alternate supplier links and prices |
| **Banggood** | Gadgets, tools, outdoor | Item ID, price, warehouse |
| **BigBuy** (EU) | EU-stocked dropshipping, fast EU delivery | SKU, price, EU warehouse |
| **Doba / Wholesale2B** (US) | US-based dropshipping catalogue | SKU, price, location |

### Wholesale and private label (bulk, custom logo/packaging)

| Source | Best for | What to record |
|---|---|---|
| **Alibaba** | OEM/ODM private label | MOQ, price tiers, "customised logo/packaging", sample price, lead time, supplier years, Verified/Trade Assurance |
| **1688** | Lowest factory pricing (China domestic) | Price, MOQ — needs an agent to buy; use as a cost benchmark |
| **Made-in-China.com** | Factory-direct, strong in home, hardware, lighting, flooring | MOQ, price, certifications, audited supplier |
| **Global Sources** | Electronics, gifts, home; vetted suppliers | MOQ, price, certifications |
| **DHgate** | Small-batch wholesale (low MOQ) | Price, MOQ, rating — watch closely for counterfeits |
| **IndiaMART** | Textiles, home décor, handicrafts, leather from India | MOQ, price, location |
| **Faire** | Wholesale from independent makers (US/EU/UK/AU) | Wholesale price, MOQ — note these are often branded makers |
| **Ankorstore** | EU wholesale from European makers | Wholesale price, MOQ, country |
| **Tundra / local wholesalers / trade fairs** (Canton Fair online catalogue) | More options for bulk | Price, MOQ |

## C. How an expert searches

1. **Start from demand, not supply.** Find 15–30 items in the category that already sell in the target country (Amazon bestsellers, ads running 30+ days, competitor bestsellers).
2. **Translate to generic search terms.** "Rattan pendant light shade", not a brand name. Use the supplier's own wording too (e.g. "nordic pendant lamp").
3. **Check that it's generic.** An item listed by **several unrelated suppliers** is usually generic; a single source often means someone's design.
4. **Compare 2–3 suppliers per item.** Same photos ≠ same quality: compare ratings, orders, spec detail, real customer photos.
5. **Prefer local warehouses.** Delivery time drives conversion, returns and Merchant Center shipping accuracy.
6. **Check the price floor.** If Temu/AliExpress sells it to consumers in that country for less than your planned price minus margin, it won't sell on Google Shopping.
7. **Read bad reviews.** 1–3★ reviews on Amazon/AliExpress reveal quality problems — skip items with recurring defects, sizing problems or "not as pictured".

## D. Red flags — skip or mark borderline

- Supplier title mentions a brand, "for iPhone/Samsung/Dyson", "style", "inspired by", designer or celebrity names.
- Photo shows a logo, or the item is an exact copy of a well-known design.
- Very few orders and no reviews (no proof of demand or quality).
- Delivery to the target country over 15 days.
- Spec table empty or contradicting the photos.
- Health, medical or safety claims you would have to repeat.
- Electrical goods without the right plug, voltage or certification for the country.
- Fragile, oversized or very heavy items (breakage, shipping cost, returns) unless the niche demands them.

## E. Record for every product (in `sourcing`)

`source` (site), `url`, `supplier`, `supplier_sku`, `supplier_price` + `supplier_currency`, `shipping_cost`, `delivery_days_to_country`, `ships_from`, `moq`, `private_label` (yes / no / unknown), `alternate_suppliers` (URLs), `demand_signals` (short text, e.g. "2.3k orders, 4.7★; Amazon UK BSR #340 in Pendant Lights; ad running 45 days"), `checked_on` (date).
