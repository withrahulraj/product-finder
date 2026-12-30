# Free expert resources and how to use them

Everything here is free and public. Use only what opens **without signing in** (the skill never signs in, creates accounts or starts trials). If a tool now asks for a login, skip it and use the next one; never guess what it would have shown.

Log every page you open with `scripts/worklog.py page` (the validator checks that the sources you cite were really opened). Prefer saving the key pages with `--snapshot`.

---

## 1. Live rules to refresh in phase P0 (every run)

| Source | What to check | Why |
|---|---|---|
| Google Merchant Center product data specification — `https://support.google.com/merchants/answer/7052112` | Required and recommended attributes, length limits, apparel and variant rules | Rules change; the live page beats this skill |
| Google product taxonomy — `https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt` | The exact category path and numeric ID for each of your 4 categories | Never guess a category ID |
| Merchant Center image requirements — `https://support.google.com/merchants/answer/6324350` | Minimum size, banned overlays and watermarks | Decides whether supplier images are usable |
| The Merchant Center help pages on prohibited and restricted content (Shopping ads policies) | Which categories need certification or are off-limits in the target country | Avoids sourcing products that can't be listed |
| An exchange-rate reference (the central bank's published reference rate, or a public converter) | Today's rate for the supplier currency | Goes in `run.exchange_rate` with the date |
| The tax authority's VAT/GST rate page for the target country | Standard rate | Goes in `run.vat_rate_pct` |

## 2. Search demand (Google first)

| Method | How | What it proves |
|---|---|---|
| **Google autocomplete** | Type the generic product name into Google for the target country (google.co.uk, google.de …) and note the suggestions | Real phrasing shoppers use; long-tail keywords for the title |
| **Google Trends** — `https://trends.google.com` | Set the country; check 12 months and 5 years; compare 2–3 phrasings | Rising, flat, falling or seasonal; peak months for `season_label` |
| **Google Shopping tab** | Search the main keyword in the target country | Number of sellers, price range, how competitors title the item |
| **"People also ask" and related searches** | At the bottom and middle of the results page | Buyer questions (feed the description and FAQ) |
| **Amazon search box and Best Sellers / Movers & Shakers / New Releases** on the country's Amazon | Category pages and autocomplete | Sales rank, review counts, what is moving now |
| **eBay sold listings** (filter: sold items) on the country's eBay | Search the generic name | Real recent sales and prices |

Record at least one Google signal per product (gate G1): the Trends page, the Shopping results page or the autocomplete search URL.

## 3. Ads and social proof

| Source | How | What it proves |
|---|---|---|
| **Meta Ad Library** — `https://www.facebook.com/ads/library/` | Search the product name, country = target country, active ads | Ads running 30+ days usually mean a profitable product |
| **Google Ads Transparency Center** — `https://adstransparency.google.com` | Search a competitor store's domain | Whether competitors pay to advertise this item |
| **TikTok Creative Center** (public pages only) | Top products and trending hashtags | Social buzz (the weakest signal alone) |

## 4. Review mining (the most underused free source)

1. Open 2–3 competing listings with the most reviews (Amazon, the supplier, a competitor store).
2. Filter to 1–3★ and read at least 10; then 4–5★ and read at least 10. Record the counts in `review_insights.reviews_read`.
3. Write the top 3 complaints and top 3 praises in your own words; a complaint seen in 3+ reviews is a real defect (returns risk) or a selling point for your angle ("unlike cheaper versions, ours has a 2 m cable").
4. Look at customer photos: they show real colour and size, and catch "not as pictured".

## 5. Supplier vetting

| Check | Where | Red flag |
|---|---|---|
| Store age, positive feedback %, followers | The supplier's store page on AliExpress / CJ / Alibaba | Under 1 year, under 95% positive |
| Orders and recent reviews on the exact listing | Listing page | Many orders but no recent reviews |
| Same item from other suppliers | Search the supplier's own title; reverse image search (Google Lens) | Only one seller worldwide → maybe someone's protected design |
| Factory cost benchmark | 1688 or Made-in-China for the same item | Supplier price far above factory cost with no service reason |
| Verified supplier / Trade Assurance | Alibaba listing | Missing for private-label bulk orders |
| Spec consistency | Spec table vs photos vs second supplier vs reviews | Contradictions you can't settle |

## 6. Brand, design and safety checks (gate G7)

| Check | Free source | Record |
|---|---|---|
| **Trademark search** on the product name, the supplier title's words and any logo text | WIPO Global Brand Database `https://branddb.wipo.int`, EUIPO TMview `https://www.tmdn.org/tmview/`, the UK IPO trade mark search on gov.uk, the USPTO trademark search | `compliance.trademark_search`: URL, query, result |
| Design copies | Google Patents `https://patents.google.com` (design patents), Google Lens on the main photo | Note in `compliance.notes` |
| Product recalls | EU Safety Gate, the UK product safety alerts and recalls page on gov.uk, US CPSC recalls `https://www.cpsc.gov/Recalls` | Drop recalled product types |
| Safety marks | The country's product-safety guidance (UKCA/CE, EN 71 for toys, LVD for electrical, GPSR in the EU) | `certification`, `compliance.notes` |

## 7. How an expert reads a product in 10 minutes

1. Google search demand (autocomplete + Trends + Shopping) → is anyone looking?
2. Amazon / eBay / Shopping sellers → is anyone buying, at what price?
3. Reviews → what do buyers hate about the current offers?
4. 2–3 suppliers → who can deliver it well, how fast, at what landed cost?
5. Trademark and safety search → can we sell it unbranded and legally?
6. Margin after VAT and fees → is it worth it?

If any answer is missing, the product isn't ready: research more or replace it.
