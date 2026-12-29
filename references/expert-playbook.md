# Expert playbook

The habits that separate a master product researcher from someone copying bestseller lists. Apply all of them on every run.

---

## 1. Depth over breadth

Spend your effort on the shortlist, not on collecting hundreds of links. For each final product you should be able to answer, with evidence:

1. Who buys it in the target country, and why now?
2. Who already sells it there, at what price, and how well?
3. Why would a shopper buy it from *this* store instead?
4. Can a supplier deliver it reliably, at a cost that leaves ≥50% margin?
5. Will Google Merchant Center approve it, with every required field filled honestly?

If any answer is "not sure", dig further. If it is still not sure after real effort, resolve it as `references/data-verification.md` §3–4 says when it is missing data, or drop the product when it is a real weakness (no demand, no margin, defects, a brand). Never paper over it with a guess.

---

## 2. Demand: read several signals, trust real money most

| Signal | Strong | Weak |
|---|---|---|
| Orders / sold count (AliExpress, eBay sold, CJ "listed" counts) | Thousands, recent | Few, old |
| Reviews (Amazon in the target country) | Hundreds, recent dates, steady flow | Few or all from one burst |
| Best Sellers Rank on that country's Amazon | Top 1,000 in the sub-category | Not ranked |
| Ads (Meta Ad Library, TikTok) | Same product advertised 30+ days by several stores | One ad, a few days old |
| Google Trends (target country) | Rising or stable evergreen | Falling, or a one-off spike |
| Search suggestions (Google, Amazon autocomplete) | The product type autocompletes with modifiers | No suggestions |

A product needs at least **two strong signals**, one of which shows real purchases.

---

## 3. Saturation and competition check

Before you commit to a product:

- **Count sellers** on Google Shopping in the target country for the main keyword. Many sellers at a similar price is fine (proven demand) if you have an angle; many sellers far below your price is not.
- **Check the price floor** on Temu, SHEIN, AliExpress (consumer side) and Amazon. If shoppers can get it delivered cheaply in days, your price must be justified by a clear angle.
- **Check brand dominance**: if the top results are all brands (e.g. Philips for bulbs), generic sellers rarely win — skip.
- **Look for gaps** in competitor listings: missing colours/sizes, poor photos, slow delivery, weak descriptions, no size guide, bad reviews. Gaps are your angle.

---

## 4. Review mining (do this for every product)

Read the 1–3★ and 5★ reviews of competing listings (Amazon in the target country first, then AliExpress).

- Record the **top 3 complaints** and **top 3 praises** in `review_insights`.
- Drop the product if complaints show recurring defects, safety issues, "not as pictured" or sizing chaos.
- Use the complaints to choose a better supplier or variant (e.g. "glass shade, not plastic").
- Use the praises in titles, highlights and descriptions (in your own words).

---

## 5. Supplier reliability

Score the chosen supplier in `supplier_reliability` (1–5) using what the page shows:

| Check | Good sign |
|---|---|
| Store age / years on platform | 3+ years |
| Store rating and feedback % | ≥ 4.6★ / ≥ 95% positive |
| Orders on this item | Hundreds+ with recent reviews |
| Real customer photos | Match the listing photos |
| Spec detail | Full spec table, consistent with photos |
| Warehouse | In or near the target country |
| Private label / packaging options | Offered |
| Verification (Alibaba/Made-in-China) | Verified / audited / Trade Assurance |

Always list at least one `alternate_suppliers` link so the store isn't stuck if the first one runs out.

---

## 6. Shipping, delivery and returns

- Delivery speed is a conversion and GMC issue: Merchant Center shows delivery time, and late deliveries hurt seller ratings.
- Prefer ≤ 7 days to the target country; accept up to 10–12 for strong products; flag anything slower.
- Weigh shipping cost: heavy/bulky items (furniture, flooring, large lamps) need higher prices or local stock.
- Note fragile items and plan for packaging.
- Remember consumer rights: UK and EU shoppers have a 14-day right to cancel distance purchases — high-return categories (fitted clothing, shoes) need clear size guides.

---

## 7. Seasonality and timing

- Record peak months in `seasonality` (from Google Trends in the target country).
- Mix **evergreen** products (the core) with **seasonal** ones (for spikes). For a new store, aim for at least 70% evergreen.
- Seasonal products should launch 6–8 weeks before the peak.

---

## 8. Average order value and bundles

- For each category, note **bundle or upsell ideas** in `bundle_ideas` (e.g. lamp + smart bulb, shirt in two colours, rug + rug pad).
- An accessory category with small, cheap-to-ship items raises order value and margin.
- Mark real bundles with `is_bundle` (and multipacks with `multipack`) when exporting.

---

## 9. SEO-ready listings

- Find the **primary keyword** shoppers in the target country use (Google and Amazon autocomplete, competitor titles) and record it in `seo.primary_keyword`, plus 3–5 `seo.secondary_keywords`.
- Put the primary keyword near the start of the title (after brand), in the URL handle, the SEO title and the first sentence of the description.
- Use the country's spelling (colour/color, jumper/sweater, trousers/pants).
- SEO title ≤ 70 characters; SEO description ≤ 160 characters for search snippets (Shopify allows 320).
- No keyword stuffing — titles must read naturally (GMC disapproves spammy titles).

---

## 10. Images and variants

- Main image: plain/white background, product fills 75–90% of the frame, ≥ 800×800 px (1500×1500+ preferred), no text, watermark, border or logo.
- Extra images: lifestyle shot, scale/in-use, detail/close-up, dimensions diagram, packaging.
- Every colour variant needs its own photo.
- Keep variant options clean: `Color` and `Size` named exactly so; consistent value names; no more than ~20 variants per product.
- Record every usable supplier image, with a separate image for each variant; drop a variant that has no image anywhere. The next agent cleans, converts and renames images before publishing. Sample orders and own photography for hero products are a later upgrade, not a step before publishing.

---

## 11. Compliance and risk flags

Record anything relevant in `compliance.notes`:

- **EU General Product Safety Regulation (GPSR)**: products sold to EU shoppers need an EU-based responsible person and safety information (manufacturer details, warnings). Flag for any EU target country.
- **UK**: UKCA or CE marking for electrical goods, toys and similar; UK 3-pin plug for mains items.
- **US**: FCC for electronics, CPSIA/CPC for children's products, Prop 65 warnings for California.
- **Electrical items**: correct plug and voltage, certification documents from the supplier.
- **Children's products, cosmetics, food-contact items**: strict rules — include only if the supplier provides the certificates.
- **Intellectual property**: no copies of protected designs, even unbranded.

---

## 12. Google Shopping readiness beyond the product

The product data can be perfect and the account still gets suspended if the store fails Google's policies. In `research-report.md`, remind the owner to check (see `references/gmc-attributes.md` §10):

- price and availability on the product page match the feed exactly;
- clear contact details, returns/refund policy, shipping policy, terms, and privacy policy on the store;
- secure checkout; no misleading claims or fake countdown timers.

---

## 13. Campaign-ready data

Fill Google custom labels so campaigns can be split later:

| Label | Use for |
|---|---|
| Custom label 0 | Category |
| Custom label 1 | Margin band (`margin-high` ≥55%, `margin-mid` 40–55%, `margin-low` <40%) |
| Custom label 2 | Price band (e.g. `under-25`, `25-50`, `50-plus`) |
| Custom label 3 | Season (`evergreen`, `summer`, `christmas` …) |
| Custom label 4 | Launch priority (`hero`, `test`, `filler`) |

Write one `ad_angle` per product: the single benefit a shopper sees in the ad (e.g. "Real glass shade, UK delivery in 3 days").

---

## 14. Launch priority

Set `launch_priority` for every product:

- `hero` — top score, best margin, strongest angle: launch first.
- `test` — good score, some uncertainty: launch with a small ad budget.
- `filler` — completes the range or category: list, don't advertise heavily yet.

Pick 2–4 heroes per category.

---

## 15. Final self-review

Before handing over, read your own output as a sceptical store owner would:

- Would I put my own money on each hero product? Why?
- Is any price, spec or claim not backed by a source I can show?
- Did any product sneak through the non-branded filter on a technicality?
- Is anything missing that Merchant Center will reject the product for?
- Is the report short enough to read in 5 minutes?

Fix what you find, then deliver.
