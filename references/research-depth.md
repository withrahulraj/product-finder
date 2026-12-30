# Research depth protocol

The store owner wants **accuracy over speed**, and the run is fully automatic: your products go straight to the next agent, which publishes them. A run that takes hours and hands over a pool of about 50 products that can be published with confidence is worth far more than a fast run full of guesses. Follow this protocol on every run.

---

## 1. Time and effort

- **Take your time.** The owner's standard: spend **at least 1–2 hours of real analysis for every 20 products**, so roughly 2.5–5 hours or more for a pool of about 50 products across 4 categories. That is the minimum, not a target to beat: if the products need longer to verify properly, take longer. Rushing a run into a few minutes means the research wasn't done.
- Spread the time over the products, not over collecting links: every final product gets its own deep dive (Pass 3) and its own cross-check (Pass 4).
- **Never thin the research to finish faster.** If you are running short of time, tool calls or context, finish fewer products properly and say so, rather than finishing all of them shallowly. Deliver what is solid; list the rest as not yet researched.
- **Work category by category inside the deep dive.** The journal phases run once for the whole run (P1 sweep for all 4 categories, then P2, then P3 …). Inside P3, finish one category (all its products researched, audited, priced and written into `products.json`) before you start the next. Save `products.json` after each category, so a long run never loses work.
- **The journal records the time; you can't skip it.** `scripts/worklog.py` stamps every page with the real time and refuses to close a phase or a product before its floor (SKILL.md section 0). The floors are minimums: a phase that is going well still uses its time to open one more source.
- **Do not stop to ask the owner** during the run. Make the reasonable choice, record it, and carry on. Missing data is resolved by you (see `references/data-verification.md` §3), not handed back as a question.

---

## 2. The research passes

Do these passes in order. Each pass narrows the list and adds evidence.

### Pass 1 — Wide sweep (per category)

- Use **at least 6 different sources** from `references/sourcing.md` per category: at least 3 demand sources (e.g. Amazon in the target country, Google Shopping in the target country, Google Trends, Meta Ad Library, TikTok, competitor Shopify stores, eBay sold) and at least 3 supply sources (e.g. AliExpress, CJdropshipping, Alibaba, Made-in-China, Zendrop, Spocket, BigBuy).
- Collect **30–40 candidates per category** (2–3× what you need). The spares replace products whose data turns out incomplete.
- Start from **Google search demand** in the target country: Google autocomplete, Google Trends, Google Shopping results and "people also search for" for the category's keywords, then Amazon bestsellers and ads. Note the keyword each candidate answers.
- For each candidate note only: name, where you saw demand, one supply link. Don't deep-dive yet.

### Pass 2 — Quick filter

- Run the non-branded filter (SKILL.md Step 4) and the red flags (`references/sourcing.md` §D).
- Drop anything that fails, and anything whose supplier page is clearly thin on data (no spec table, one blurry photo, no variant images). Keep 20–25 per category.

### Pass 3 — Deep dive (per product)

For **every** product still on the list, gather all of this before you decide:

| Area | Minimum evidence |
|---|---|
| Demand | **3+ independent demand signals**, at least one showing real purchases and one from Google search (autocomplete, Trends or Shopping in the target country) (orders, sold count, reviews with recent dates, bestseller rank). Note the numbers and the date you saw them. |
| Trend | Google Trends direction in the target country (12 months and 5 years), peak months. |
| Competition | **3+ retail competitors in the target country on 3 different websites** (5+ for a hero), each a product page (never a home page or search results), each with URL, price, rating/review count, positioning and weakness. Count sellers on Google Shopping for the main keyword. |
| Price floor | What Temu / AliExpress consumer side / Amazon charge shoppers in that country. |
| Reviews | Read **at least 10 low-star (1–3★) and 10 high-star reviews** across competing listings where that many exist, and record the counts in `review_insights.reviews_read` (`fewer_reviews_reason` when fewer exist). Top 3 praises and top 3 complaints, in your own words. |
| Supply | **Compare 2–3 suppliers** for the same item: price, shipping cost and days to the country, warehouse location, rating, orders, store age, spec detail, real customer photos. Pick the best; keep the others as `alternate_suppliers`. |
| Specs | Every field on the category's GMC checklist (SKILL.md Step 2), each with its source (see `references/data-verification.md`). Check specs against photos and against a second supplier where possible. |
| Compliance | Plug/voltage, certifications, safety marks, IP risk. |

Write every page you used into the product's `research_log` (see §4).

### Pass 4 — Verify and decide

- **Re-open the key pages** for the final product: the chosen supplier page and the competitor pages behind your price. Confirm price, stock and specs haven't changed and that the URLs work.
- Look for contradictions: spec table vs photos vs title vs second supplier vs customer reviews. Where sources disagree, don't pick one silently: settle it by source quality (the supplier's own spec sheet over a marketplace title) or with a third source. If it can't be settled, the field stays empty, or switch to a supplier with consistent data.
- Score the product (SKILL.md section 2), including Google search & SEO opportunity. Keep the best 10–15 per category (about 50 in total) **whose data is complete**; a candidate with gaps loses to one without.

### Pass 5 — Sceptical review (whole run)

Read every final product as a sceptical store owner (playbook §15). For each one, ask: **"Which fact here would I be embarrassed by if the owner clicked the source?"** Fix it, find better evidence, empty the field, or replace the product.

---

## 3. Depth targets per product

Before a product goes into the final list, you should be able to answer each of these with a source:

1. Who buys it in the target country, how many, and is that growing?
2. Who sells it there now, at what price, and what do their customers complain about?
3. Which supplier can deliver it, at what landed cost, in how many days, and how reliable are they?
4. Are all GMC-required fields, variant options and variant images filled with evidence? Which optional fields were left empty, and why?
6. Which Google searches will bring shoppers to it, and can the store compete for them?
5. Why would a shopper choose this store, and does the margin survive that price?

If an answer is missing, the product gets more research or is replaced by a better candidate.

---

## 4. Research log

Every product carries a `research_log`: a short list of the pages you actually opened for it, so anyone can see the depth and re-check anything.

```json
"research_log": [
  {"step": "demand", "source": "Amazon UK", "url": "https://...", "found": "BSR #412 in Table Lamps, 1,840 reviews, 4.4★", "checked_at": "2026-12-29T10:05:00+00:00"},
  {"step": "supplier", "source": "CJdropshipping", "url": "https://...", "found": "$14.50, UK warehouse, 3–6 days, spec table lists E14, 25 W", "checked_at": "2026-12-29T10:11:00+00:00"},
  {"step": "supplier-2", "source": "AliExpress", "url": "https://...", "found": "$12.90, ships from CN, 10–15 days, no spec table", "checked_at": "2026-12-29T10:16:00+00:00"}
]
```

- Only list pages you really opened in this run. Never list a page you didn't read.
- **Log the page in the journal at the moment you read it** (`worklog.py page … --item SKU --tag competitor`), and copy the time it prints into `checked_at`. The validator matches every `research_log` entry to a journal entry for the same product, URL and time (within 3 minutes): an entry the journal doesn't have fails gate G9.
- **At least 10 entries per product with 7+ different URLs** (more for heroes), covering the demand, competitor, supplier and review steps. Fewer fails gate G4 in `scripts/validate.py`, and so do entries all read within 2 minutes.
- **Save the key pages** with `--snapshot` (or `--fetch`): the chosen supplier page and at least 2 competitor pages per product. Every `evidence` quote taken from a saved page must be found on it (gate G10).
- Also fill `demand_evidence` (3+ signals) and `supplier_listings` (2+ listings, one `chosen`) with the URLs behind them: gates G1 and G3.

---

## 5. What "done" looks like

- Every product has passed all five passes.
- Every filled value has a source and a confidence level; every empty optional field is in `omitted_fields` with a reason; every product is publish-ready.
- The pool has about 50 of the best products the niche can offer (10–15 per category), not padding, each with its GMC risk level and rank so the next agent can pick the 20–25 lowest-risk ones.
- The research report says how long the run took (roughly), how many candidates were looked at, and how many were dropped at each pass.
