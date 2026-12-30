#!/usr/bin/env python3
"""Validate a product-finder run (products.json + worklog.jsonl) against the hard research gates.

A product that fails any gate is INVALID: it must not be handed over.
The run as a whole fails when the work journal is missing, edited, incomplete
or too fast (phase floors, 2 minutes of deep dive per product, run floor of
max(2 hours, 3 minutes per product, sum of the phase floors)).

Usage:
    python3 scripts/validate.py products.json                       # journal = worklog.jsonl next to products.json
    python3 scripts/validate.py products.json --journal run/worklog.jsonl
    python3 scripts/validate.py products.json --check-urls           # also open every URL once
    python3 scripts/validate.py products.json --report gates.csv

Exit code 0 = every product valid and the run passes; 1 = something failed.
export.py runs the same checks and leaves invalid products out of the CSVs.

Gates (SKILL.md section 0):
  G1  3+ demand signals with URL: 1+ real purchases, 1+ Google search signal
  G2  3+ competitor listings in the target country, 3+ different websites, real product pages, prices
  G3  2+ supplier listings with URL and price, exactly one chosen with shipping cost and delivery days
  G4  research_log: 10+ pages read (7+ different URLs) over at least 2 minutes
  G5  evidence: every filled value has a URL source, high/medium confidence and the exact quote from the page
  G6  reviews: 3+ praises, 3+ complaints, 10+ low-star and 10+ high-star reviews read (or why fewer exist)
  G7  non-branded check passed, with a trademark database search logged for the product
  G8  publish_ready, gmc_risk with reasons, rank_in_category
  G9  every research_log page, demand, competitor and supplier URL was recorded in the journal for this
      product, at the time stated (+/- 3 min)
  G10 page snapshots: chosen supplier page + 2 competitor pages saved; every quote taken from a saved page
      is found in it; supplier price and shipping are quoted from the saved supplier page
  G11 scores: all 11 criteria 1-5, total = sum, total >= 38, demand/margin/GMC >= 2, search & SEO >= 3
  G12 pricing: market low/median/high match market_prices, suggested price inside the range or explained
  RUN journal sound and complete, run times match the journal, no copy-paste across products,
      4 categories of 10-15 products (or the shortfall explained)

Only the Python standard library is used.
"""
import argparse
import csv
import json
import os
import re
import statistics
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worklog as wl  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES_DIR = os.path.realpath(os.path.join(HERE, "..", "examples"))

MIN_DEMAND = 3
MIN_COMPETITORS = 3
MIN_COMPETITOR_SITES = 3
MIN_SUPPLIERS = 2
MIN_LOG = 10
MIN_LOG_DISTINCT_URLS = 7
MIN_REVIEW_POINTS = 3
MIN_REVIEWS_READ_EACH = 10
MIN_PRODUCT_SPAN_MIN = 2.0
MIN_COMPETITOR_SNAPSHOTS = 2
MIN_QUOTED_EVIDENCE = 3
JOURNAL_TOLERANCE_MIN = 3.0
SCORE_KEYS = ("demand", "trend", "margin", "competition", "wow", "perceived_value", "shipping",
              "returns_risk", "brandability", "gmc_readiness", "search_seo")

PURCHASE_SIGNALS = ("orders", "sold", "reviews", "bestseller", "best sellers", "bsr", "sales", "rank", "bought")
GOOGLE_HOSTS = ("google.", "trends.google")
PLACEHOLDER_HOSTS = ("example.com", "example.org", "example.net", "localhost", "127.0.0.1", "test", "invalid")
SEARCH_PATH = re.compile(r"(^/s$|/search|/s\?|[?&](q|k|query|search|keyword)=)", re.I)


def is_example_file(path):
    return bool(path) and os.path.realpath(path).startswith(EXAMPLES_DIR + os.sep)


class Checker:
    def __init__(self, allow_example=False, jstate=None, snaps=None):
        self.allow_example = allow_example
        self.js = jstate            # worklog state, or None in example mode
        self.snaps = snaps or {}    # {norm url: [snapshot text]}

    def url_problem(self, url):
        if not url or not str(url).strip():
            return "empty URL"
        u = urlparse(str(url).strip())
        if u.scheme not in ("http", "https") or not u.netloc:
            return "not a full http(s) URL: %s" % url
        host = u.netloc.lower().split(":")[0]
        if "..." in str(url) or "<" in str(url):
            return "placeholder URL: %s" % url
        if not self.allow_example and any(host == h or host.endswith("." + h) for h in PLACEHOLDER_HOSTS):
            return "placeholder URL: %s" % url
        return None

    @staticmethod
    def is_listing_page(url):
        """A competitor or supplier URL must be a product page, not a home page or a search result."""
        u = urlparse(str(url))
        if (u.path or "/") in ("", "/"):
            return False
        return not SEARCH_PATH.search(u.path + ("?" + u.query if u.query else ""))

    @staticmethod
    def num(value):
        try:
            return float(str(value).replace(",", "").strip())
        except (TypeError, ValueError):
            return None

    def price_ok(self, value):
        v = self.num(value)
        return v is not None and v > 0

    def product(self, p):
        """Return a list of failure messages (empty = valid)."""
        fails = []
        sku = p.get("sku") or "?"

        # G1 demand evidence
        demand = p.get("demand_evidence") or []
        good = [d for d in demand if isinstance(d, dict) and not self.url_problem(d.get("url"))
                and str(d.get("value", "")).strip()]
        if len(good) < MIN_DEMAND:
            fails.append("G1 demand: %d demand signals with URL and value (need %d)" % (len(good), MIN_DEMAND))
        else:
            if not any(any(k in (str(d.get("signal", "")) + " " + str(d.get("value", ""))).lower()
                           for k in PURCHASE_SIGNALS) for d in good):
                fails.append("G1 demand: no signal shows real purchases (orders, sold, reviews, bestseller rank)")
            if not any(any(h in urlparse(d["url"]).netloc.lower() for h in GOOGLE_HOSTS) for d in good) \
                    and not self.allow_example:
                fails.append("G1 demand: no Google search signal (autocomplete, Trends or Shopping page in the "
                             "target country)")

        # G2 competitors
        comps = (p.get("competitor_analysis") or {}).get("competitors") or []
        good_c = [c for c in comps if isinstance(c, dict) and not self.url_problem(c.get("url"))
                  and self.price_ok(c.get("price"))]
        urls = {wl.norm_url(c.get("url")) for c in good_c}
        sites = {wl.domain_of(c.get("url")) for c in good_c}
        if len(urls) < MIN_COMPETITORS:
            fails.append("G2 competitors: %d distinct competitor listings with URL and price (need %d)"
                         % (len(urls), MIN_COMPETITORS))
        if len(sites) < MIN_COMPETITOR_SITES and not self.allow_example:
            fails.append("G2 competitors: competitors come from %d website(s); need %d different websites"
                         % (len(sites), MIN_COMPETITOR_SITES))
        not_listing = [c.get("url") for c in good_c if not self.is_listing_page(c.get("url"))]
        if not_listing:
            fails.append("G2 competitors: not a product page (home page or search results): %s" % not_listing[0])
        for c in good_c:
            if not str(c.get("weakness", "")).strip() or not str(c.get("positioning", "")).strip():
                fails.append("G2 competitors: %s has no positioning or weakness" % c.get("url"))
                break
        mp = (p.get("pricing") or {}).get("market_prices") or []
        if len([m for m in mp if not self.url_problem(m.get("url")) and self.price_ok(m.get("price"))]) < MIN_COMPETITORS:
            fails.append("G2 competitors: pricing.market_prices has fewer than %d prices with URL" % MIN_COMPETITORS)
        ca = p.get("competitor_analysis") or {}
        if len(str(ca.get("our_angle", "")).strip()) < 30 or not str(ca.get("verdict", "")).strip():
            fails.append("G2 competitors: our_angle (30+ characters) and verdict are required")

        # G3 suppliers
        sups = p.get("supplier_listings") or []
        good_s = [s for s in sups if isinstance(s, dict) and not self.url_problem(s.get("url"))
                  and self.price_ok(s.get("price"))]
        if len({wl.norm_url(s.get("url")) for s in good_s}) < MIN_SUPPLIERS:
            fails.append("G3 suppliers: %d supplier listings with URL and price (need %d)" % (len(good_s), MIN_SUPPLIERS))
        chosen = [s for s in good_s if s.get("chosen")]
        if len(chosen) != 1:
            fails.append("G3 suppliers: exactly one supplier listing must be marked chosen")
        elif not str(chosen[0].get("shipping_cost", "")).strip() or not str(chosen[0].get("delivery_days", "")).strip():
            fails.append("G3 suppliers: chosen supplier has no shipping cost or delivery days")
        for s in good_s:
            if not self.is_listing_page(s.get("url")):
                fails.append("G3 suppliers: not a product page: %s" % s.get("url"))
                break
        src = p.get("sourcing") or {}
        if self.url_problem(src.get("url")):
            fails.append("G3 suppliers: sourcing.url: %s" % self.url_problem(src.get("url")))
        elif chosen and wl.norm_url(src.get("url")) != wl.norm_url(chosen[0].get("url")):
            fails.append("G3 suppliers: sourcing.url is not the chosen supplier listing")

        # G4 research log
        log = p.get("research_log") or []
        good_l = [e for e in log if isinstance(e, dict) and not self.url_problem(e.get("url"))
                  and len(str(e.get("found", "")).strip()) >= 15]
        distinct = {wl.norm_url(e.get("url")) for e in good_l}
        if len(good_l) < MIN_LOG:
            fails.append("G4 research log: %d entries with URL and a real finding (need %d)" % (len(good_l), MIN_LOG))
        if len(distinct) < MIN_LOG_DISTINCT_URLS:
            fails.append("G4 research log: %d distinct pages (need %d)" % (len(distinct), MIN_LOG_DISTINCT_URLS))
        times = [wl.parse_time(e.get("checked_at")) for e in good_l]
        if not times or any(t is None for t in times):
            fails.append("G4 research log: every entry needs checked_at (date and time the page was read)")
        else:
            span = wl.minutes_between(min(times), max(times))
            if span is not None and span < MIN_PRODUCT_SPAN_MIN:
                fails.append("G4 research log: all pages read within %.1f minutes; not a real deep dive" % span)
        steps = {str(e.get("step", "")).lower() for e in good_l}
        for need in ("demand", "competitor", "supplier", "review"):
            if not any(s.startswith(need) for s in steps):
                fails.append("G4 research log: no '%s' step logged" % need)

        # G5 evidence for filled values
        ev = p.get("evidence") or {}
        if not ev:
            fails.append("G5 evidence: no evidence entries")
        for field, e in ev.items():
            if not isinstance(e, dict):
                fails.append("G5 evidence: %s is not a record" % field)
                continue
            if e.get("confidence") not in ("high", "medium"):
                fails.append("G5 evidence: %s confidence is '%s' (only high/medium may fill a field)"
                             % (field, e.get("confidence")))
            if e.get("source_type") != "calculated":
                if self.url_problem(e.get("source")):
                    fails.append("G5 evidence: %s: %s" % (field, self.url_problem(e.get("source"))))
                if not self.allow_example and len(str(e.get("quote", "")).strip()) < 2:
                    fails.append("G5 evidence: %s has no quote (copy the exact words or number from the page)" % field)
            elif not str(e.get("note", e.get("formula", ""))).strip() and not self.allow_example:
                fails.append("G5 evidence: calculated value %s needs the formula in note" % field)
        if p.get("gtin") and not (ev.get("gtin") or {}).get("quote") and not self.allow_example:
            fails.append("G5 evidence: GTIN filled without a quoted source (never invent a GTIN)")

        # G6 review mining
        ri = p.get("review_insights") or {}
        if len(ri.get("praise") or []) < MIN_REVIEW_POINTS or len(ri.get("complaints") or []) < MIN_REVIEW_POINTS:
            fails.append("G6 reviews: need %d praises and %d complaints" % (MIN_REVIEW_POINTS, MIN_REVIEW_POINTS))
        rr = ri.get("reviews_read") or {}
        lo_r, hi_r = self.num(rr.get("low_star")) or 0, self.num(rr.get("high_star")) or 0
        if (lo_r < MIN_REVIEWS_READ_EACH or hi_r < MIN_REVIEWS_READ_EACH) and \
                len(str(ri.get("fewer_reviews_reason", "")).strip()) < 20:
            fails.append("G6 reviews: reviews_read low_star %d / high_star %d (need %d each, or "
                         "fewer_reviews_reason saying how many exist)" % (lo_r, hi_r, MIN_REVIEWS_READ_EACH))

        # G7 non-branded
        comp = p.get("compliance") or {}
        if comp.get("non_branded_check") != "pass":
            fails.append("G7 non-branded: compliance.non_branded_check is not 'pass'")
        tm = comp.get("trademark_search") or {}
        if not self.allow_example:
            if self.url_problem(tm.get("url")) or len(str(tm.get("result", "")).strip()) < 10:
                fails.append("G7 non-branded: compliance.trademark_search needs the URL of the trademark database "
                             "search you ran and its result (references/free-resources.md §6)")
            elif self.js is not None and wl.norm_url(tm["url"]) not in \
                    {wl.norm_url(x.get("url")) for x in self.js["pages"] if x.get("item") == sku}:
                fails.append("G7 non-branded: the trademark search page was never opened for %s in the journal" % sku)

        # G8 publish readiness, risk, rank
        if p.get("publish_ready") is not True:
            fails.append("G8 readiness: publish_ready is not true")
        if p.get("gmc_risk") not in ("low", "medium", "high"):
            fails.append("G8 readiness: gmc_risk missing")
        elif not p.get("gmc_risk_reasons"):
            fails.append("G8 readiness: gmc_risk_reasons missing")
        if not str(p.get("rank_in_category", "")).strip():
            fails.append("G8 readiness: rank_in_category missing")
        status = (p.get("gmc_audit") or {}).get("status")
        if status not in ("ready", "ready_after_upload"):
            fails.append("G8 readiness: gmc_audit.status is '%s' (only ready / ready_after_upload are delivered)" % status)

        # G9 journal cross-check
        if self.js is not None:
            for e in good_l:
                if not wl.match_page(self.js, e.get("url"), e.get("checked_at"), item=sku,
                                     tolerance_min=JOURNAL_TOLERANCE_MIN):
                    fails.append("G9 journal: research_log page %s at %s was not recorded in the journal for %s "
                                 "(log every page with worklog.py page when you read it)"
                                 % (e.get("url"), e.get("checked_at"), sku))
                    break
            own = {wl.norm_url(x.get("url")) for x in self.js["pages"] if x.get("item") == sku}
            for label, lst in (("demand", good), ("competitor", comps), ("supplier", sups)):
                for x in lst:
                    if isinstance(x, dict) and x.get("url") and wl.norm_url(x["url"]) not in own:
                        fails.append("G9 journal: %s URL %s was never opened for %s in the journal"
                                     % (label, x["url"], sku))
                        break
            if sku not in self.js["items"]:
                fails.append("G9 journal: no deep-dive work window (item-start/item-end) for %s" % sku)

        # G10 snapshots and quotes
        if self.js is not None:
            if chosen and wl.norm_url(chosen[0]["url"]) not in self.snaps:
                fails.append("G10 snapshots: the chosen supplier page was not saved (worklog.py page --snapshot)")
            n_comp = sum(1 for c in good_c if wl.norm_url(c.get("url")) in self.snaps)
            if n_comp < MIN_COMPETITOR_SNAPSHOTS:
                fails.append("G10 snapshots: %d competitor pages saved (need %d)" % (n_comp, MIN_COMPETITOR_SNAPSHOTS))
            verified = 0
            for field, e in ev.items():
                if not isinstance(e, dict) or e.get("source_type") == "calculated":
                    continue
                texts = self.snaps.get(wl.norm_url(e.get("source")))
                if texts and e.get("quote_from_image") and field not in ("supplier_price", "shipping_cost"):
                    continue    # read from a spec image: can't be matched in page text, doesn't count as verified
                if texts:
                    if wl.quote_found(e.get("quote"), texts):
                        verified += 1
                    else:
                        fails.append("G10 snapshots: quote for %s ('%s') is not on the saved page %s"
                                     % (field, str(e.get("quote"))[:60], e.get("source")))
                elif field in ("supplier_price", "shipping_cost"):
                    fails.append("G10 snapshots: %s must be quoted from a saved supplier page" % field)
            if verified < MIN_QUOTED_EVIDENCE:
                fails.append("G10 snapshots: only %d evidence quotes verified against saved pages (need %d)"
                             % (verified, MIN_QUOTED_EVIDENCE))

        # G11 scores
        sc = p.get("scores") or {}
        vals = {k: self.num(sc.get(k)) for k in SCORE_KEYS}
        bad = [k for k, v in vals.items() if v is None or not 1 <= v <= 5]
        if bad:
            fails.append("G11 scores: missing or outside 1-5: %s" % ", ".join(bad))
        else:
            total = sum(vals.values())
            if self.num(sc.get("total")) is not None and abs(self.num(sc.get("total")) - total) > 0.01:
                fails.append("G11 scores: total %s is not the sum of the 11 scores (%g)" % (sc.get("total"), total))
            if total < 38:
                fails.append("G11 scores: total %g of 55 (need 38+)" % total)
            if min(vals["demand"], vals["margin"], vals["gmc_readiness"]) < 2:
                fails.append("G11 scores: demand, margin or GMC readiness scored 1")
            if vals["search_seo"] < 3:
                fails.append("G11 scores: Google search & SEO opportunity below 3")

        # G12 pricing
        pr = p.get("pricing") or {}
        prices = sorted(self.num(m.get("price")) for m in mp if self.price_ok(m.get("price")))
        if len(prices) >= MIN_COMPETITORS:
            lo, med, hi = prices[0], statistics.median(prices), prices[-1]
            for key, val in (("market_low", lo), ("market_median", med), ("market_high", hi)):
                got = self.num(pr.get(key))
                if got is None or abs(got - val) > 0.011:
                    fails.append("G12 pricing: %s is %s; market_prices give %.2f" % (key, pr.get(key), val))
            sp = self.num(pr.get("suggested_price"))
            if sp is None:
                fails.append("G12 pricing: suggested_price missing")
            elif not lo <= sp <= hi and len(str(pr.get("price_basis", ""))) < 40:
                fails.append("G12 pricing: suggested price %.2f is outside the market range %.2f-%.2f without a "
                             "written reason in price_basis" % (sp, lo, hi))
            lc = self.num(pr.get("landed_cost"))
            if lc is None or lc <= 0:
                fails.append("G12 pricing: landed_cost missing")
            elif sp and sp <= lc:
                fails.append("G12 pricing: suggested price is not above the landed cost")
        return fails


def load_journal(journal_path, n_products):
    errs, _ = wl.verify(journal_path, wl.load_profile(), items=n_products)
    entries = wl.read_journal(journal_path)
    st = wl.state(entries) if entries and "_bad_line" not in entries[-1] else None
    snaps = wl.snapshot_texts(journal_path, entries) if st else {}
    return errs, st, snaps


def run_checks(data, allow_example=False, journal=None, products_path=None):
    """Return (results, run_fails). results: list of (product, [fails])."""
    products = data.get("products", []) if isinstance(data, dict) else data
    run = data.get("run", {}) if isinstance(data, dict) else {}
    run_fails = []
    if allow_example and not is_example_file(products_path):
        run_fails.append("RUN: --example is only for the files in examples/; a real run is always fully checked")
        allow_example = False

    jstate, snaps = None, {}
    if not allow_example:
        jpath = journal or os.path.join(os.path.dirname(os.path.abspath(products_path or "products.json")), "worklog.jsonl")
        jerrs, jstate, snaps = load_journal(jpath, len(products))
        run_fails += jerrs
        if jstate and jstate.get("started"):
            for key, ent in (("started_at", jstate["started"]), ("finished_at", jstate.get("finished"))):
                t = wl.parse_time(run.get(key))
                if ent is None or t is None or abs(wl.minutes_between(wl.parse_time(ent["at"]), t)) > 2:
                    run_fails.append("RUN: run.%s (%s) does not match the journal (%s)"
                                     % (key, run.get(key), ent["at"] if ent else "not finished"))
            declared = jstate.get("items_declared")
            if declared and declared != len(products):
                run_fails.append("RUN: the journal declared %d products, products.json has %d" % (declared, len(products)))
        if jstate is None:
            jstate = {"pages": [], "items": {}}

    ck = Checker(allow_example=allow_example, jstate=None if allow_example else jstate, snaps=snaps)
    results = [(p, ck.product(p)) for p in products]

    start, end = wl.parse_time(run.get("started_at")), wl.parse_time(run.get("finished_at"))
    if start is None or end is None:
        run_fails.append("RUN: run.started_at and run.finished_at (date and time) are required")
    elif not allow_example:
        mins = wl.minutes_between(start, end)
        need = wl.run_floor(wl.load_profile(), len(products))
        if mins is not None and mins < need:
            run_fails.append("RUN: finished in %.0f minutes for %d products; the floor is %.0f minutes. "
                             "The research was not done." % (mins, len(products), need))
        for p in products:
            for e in p.get("research_log") or []:
                t = wl.parse_time(e.get("checked_at"))
                if t and (t < start or t > end):
                    run_fails.append("RUN: %s research_log time %s is outside the run" % (p.get("sku"), e.get("checked_at")))
                    break

    # Copy-paste and duplicate detection across products.
    if not allow_example:
        seen = {}
        for p, _ in results:
            for c in (p.get("competitor_analysis") or {}).get("competitors") or []:
                u = wl.norm_url(c.get("url", ""))
                if u:
                    seen.setdefault(u, set()).add(p.get("sku"))
        for u, skus in seen.items():
            if len(skus) > 3:
                run_fails.append("RUN: competitor URL used for %d products (%s); cross-check each product on its "
                                 "own listing" % (len(skus), u))
        dup_checks = (
            ("chosen supplier URL", lambda p: wl.norm_url(next((s.get("url") for s in p.get("supplier_listings") or []
                                                                if s.get("chosen")), "") or "")),
            ("review praise list", lambda p: "|".join(wl.norm_text(x) for x in (p.get("review_insights") or {}).get("praise") or [])),
            ("our_angle text", lambda p: wl.norm_text((p.get("competitor_analysis") or {}).get("our_angle", ""))),
            ("title", lambda p: wl.norm_text(p.get("title", ""))),
            ("handle", lambda p: wl.norm_text(p.get("handle", ""))),
        )
        for label, fn in dup_checks:
            idx = {}
            for p in products:
                k = fn(p)
                if k:
                    idx.setdefault(k, []).append(p.get("sku"))
            for k, skus in idx.items():
                if len(skus) > 1:
                    run_fails.append("RUN: the same %s appears on %s; every product needs its own research"
                                     % (label, ", ".join(skus)))
        cats = {}
        for p in products:
            cats[p.get("category") or "?"] = cats.get(p.get("category") or "?", 0) + 1
        short = len(str(run.get("category_shortfall_reason", "")).strip()) >= 30
        if len(cats) != 4 and not short:
            run_fails.append("RUN: %d categories (need 4, or run.category_shortfall_reason)" % len(cats))
        for c, n in cats.items():
            if not 10 <= n <= 15 and not short:
                run_fails.append("RUN: category '%s' has %d products (need 10-15, or run.category_shortfall_reason)" % (c, n))
        if not str(run.get("exchange_rate", "")).strip():
            run_fails.append("RUN: run.exchange_rate (rate and date checked) is required")
    return results, run_fails


def check_urls(results):
    """Open each URL once. 403/429 count as reachable (sites often block bots); 404/410 and DNS errors fail."""
    import urllib.request
    import urllib.error
    import socket
    bad, cache, warned = [], {}, set()
    for p, fails in results:
        urls = set()
        for e in p.get("research_log") or []:
            urls.add(e.get("url"))
        for c in (p.get("competitor_analysis") or {}).get("competitors") or []:
            urls.add(c.get("url"))
        for s in p.get("supplier_listings") or []:
            urls.add(s.get("url"))
        for u in filter(None, urls):
            if u not in cache:
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (product-finder validator)"})
                    with urllib.request.urlopen(req, timeout=15) as r:
                        cache[u] = r.status
                except urllib.error.HTTPError as e:
                    cache[u] = e.code
                except urllib.error.URLError as e:
                    cache[u] = "dns" if isinstance(e.reason, socket.gaierror) else "unreachable"
                except Exception:
                    cache[u] = "unreachable"
            st = cache[u]
            if st in (404, 410) or st == "dns":
                fails.append("URL: %s -> %s (page does not exist)" % (u, st))
                bad.append(u)
            elif st == "unreachable" and u not in warned:
                warned.add(u)
                print("note: could not open %s from here (network or proxy); not counted as a failure" % u)
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("products_json")
    ap.add_argument("--journal", help="worklog.jsonl of the run (default: next to products.json)")
    ap.add_argument("--check-urls", action="store_true", help="open every URL once and fail dead links")
    ap.add_argument("--report", help="write a CSV with one row per failed gate")
    ap.add_argument("--example", action="store_true",
                    help="only for the files in examples/: skips the journal gates; refused for any other file")
    args = ap.parse_args()

    with open(args.products_json, encoding="utf-8") as f:
        data = json.load(f)
    results, run_fails = run_checks(data, allow_example=args.example, journal=args.journal,
                                    products_path=args.products_json)
    if args.check_urls:
        check_urls(results)

    invalid = [(p, f) for p, f in results if f]
    for p, fails in invalid:
        print("INVALID %s (%s)" % (p.get("sku", "?"), p.get("title", "")[:60]))
        for x in fails:
            print("   - " + x)
    for x in run_fails:
        print("FAIL " + x)
    print("%d products checked: %d valid, %d invalid" % (len(results), len(results) - len(invalid), len(invalid)))

    if args.report:
        with open(args.report, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["SKU", "Title", "Failed gate"])
            for p, fails in invalid:
                for x in fails:
                    w.writerow([p.get("sku", ""), p.get("title", ""), x])
            for x in run_fails:
                w.writerow(["(run)", "", x])

    if invalid or run_fails:
        print("Result: FAIL. Do the missing research (or replace the invalid products) and validate again. "
              "Never edit the journal or invent entries to make it pass.")
        sys.exit(1)
    if args.example:
        print("Result: PASS (example mode: journal gates skipped; never valid for a real run)")
        return
    print("Result: PASS")


if __name__ == "__main__":
    main()
