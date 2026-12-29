# Research depth protocol

The store owner wants **accuracy over speed**. A run that takes hours and hands over 22 products the owner can trust is worth far more than a fast run full of guesses. Follow this protocol on every run.

---

## 1. Time and effort

- **Take your time.** The owner's standard: for a batch of **at least 20 products, spend at least 1–2 hours of real analysis**. That is the minimum, not a target to beat: if the products need longer to verify properly, take longer. Rushing a 20-product run into a few minutes means the research wasn't done.
- Spread the time over the products, not over collecting links: every final product gets its own deep dive (Pass 3) and its own cross-check (Pass 4).
- **Never thin the research to finish faster.** If you are running short of time, tool calls or context, finish fewer products properly and say so, rather than finishing all of them shallowly. Deliver what is solid; list the rest as not yet researched.
- **Work category by category.** Fully finish one category (all its products researched, audited, priced and written into `products.json`) before you start the next. Save `products.json` after each category, so a long run never loses work.
- **Do not stop to ask the owner** during the run. Make the reasonable choice, record it, and carry on. Anything you can't settle becomes `pending` (see `references/data-verification.md`), not a question.

---

## 2. The research passes

Do these passes in order. Each pass narrows the list and adds evidence.

### Pass 1 — Wide sweep (per category)

- Use **at least 6 different sources** from `references/sourcing.md` per category: at least 3 demand sources (e.g. Amazon in the target country, Google Shopping in the target country, Google Trends, Meta Ad Library, TikTok, competitor Shopify stores, eBay sold) and at least 3 supply sources (e.g. AliExpress, CJdropshipping, Alibaba, Made-in-China, Zendrop, Spocket, BigBuy).
- Collect **15–20 candidates per category** (2–3× what you need).
- For each candidate note only: name, where you saw demand, one supply link. Don't deep-dive yet.

### Pass 2 — Quick filter

- Run the non-branded filter (SKILL.md Step 4) and the red flags (`references/sourcing.md` §D).
- Drop anything that fails. Keep 8–12 per category.

### Pass 3 — Deep dive (per product)

For **every** product still on the list, gather all of this before you decide:

| Area | Minimum evidence |
|---|---|
| Demand | **2+ independent demand signals**, at least one showing real purchases (orders, sold count, reviews with recent dates, bestseller rank). Note the numbers and the date you saw them. |
| Trend | Google Trends direction in the target country (12 months and 5 years), peak months. |
| Competition | **3+ retail competitors in the target country** (5+ for a hero), each with URL, price, rating/review count, positioning and weakness. Count sellers on Google Shopping for the main keyword. |
| Price floor | What Temu / AliExpress consumer side / Amazon charge shoppers in that country. |
| Reviews | Read **at least 10 low-star (1–3★) and 10 high-star reviews** across competing listings where that many exist. Top 3 praises and top 3 complaints, in your own words. |
| Supply | **Compare 2–3 suppliers** for the same item: price, shipping cost and days to the country, warehouse location, rating, orders, store age, spec detail, real customer photos. Pick the best; keep the others as `alternate_suppliers`. |
| Specs | Every field on the category's GMC checklist (SKILL.md Step 2), each with its source (see `references/data-verification.md`). Check specs against photos and against a second supplier where possible. |
| Compliance | Plug/voltage, certifications, safety marks, IP risk. |

Write every page you used into the product's `research_log` (see §4).

### Pass 4 — Verify and decide

- **Re-open the key pages** for the final product: the chosen supplier page and the competitor pages behind your price. Confirm price, stock and specs haven't changed and that the URLs work.
- Look for contradictions: spec table vs photos vs title vs second supplier vs customer reviews. Where sources disagree, don't pick one silently: record both, and mark the field `pending` unless one source is clearly more reliable (e.g. the supplier's own spec sheet over a marketplace title).
- Score the product (SKILL.md section 2). Keep the best 5–7 per category.

### Pass 5 — Sceptical review (whole run)

Read every final product as a sceptical store owner (playbook §15). For each one, ask: **"Which fact here would I be embarrassed by if the owner clicked the source?"** Fix it, downgrade its confidence, or mark it pending.

---

## 3. Depth targets per product

Before a product goes into the final list, you should be able to answer each of these with a source:

1. Who buys it in the target country, how many, and is that growing?
2. Who sells it there now, at what price, and what do their customers complain about?
3. Which supplier can deliver it, at what landed cost, in how many days, and how reliable are they?
4. Which GMC fields are filled with evidence, and which are pending?
5. Why would a shopper choose this store, and does the margin survive that price?

If an answer is missing, the product either gets more research or is marked `pending` on that point.

---

## 4. Research log

Every product carries a `research_log`: a short list of the pages you actually opened for it, so the owner can see the depth and re-check anything.

```json
"research_log": [
  {"step": "demand", "source": "Amazon UK", "url": "https://...", "found": "BSR #412 in Table Lamps, 1,840 reviews, 4.4★", "checked_on": "2026-12-29"},
  {"step": "supplier", "source": "CJdropshipping", "url": "https://...", "found": "$14.50, UK warehouse, 3–6 days, spec table lists E14, 25 W", "checked_on": "2026-12-29"},
  {"step": "supplier-2", "source": "AliExpress", "url": "https://...", "found": "$12.90, ships from CN, 10–15 days, no spec table", "checked_on": "2026-12-29"}
]
```

- Only list pages you really opened in this run. Never list a page you didn't read.
- Aim for **8+ entries per product** (more for heroes). Fewer than 5 means the product was not researched deeply enough.

---

## 5. What "done" looks like

- Every product has passed all five passes.
- Every filled value has a source and a confidence level; everything else is `pending` with a reason.
- The research report says how long the run took (roughly), how many candidates were looked at, and how many were dropped at each pass.
