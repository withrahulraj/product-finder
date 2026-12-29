#!/usr/bin/env python3
"""Validate a product-finder run (products.json) against the hard research gates.

A product that fails any gate is INVALID: it must not be handed over.
The run as a whole fails if it was finished faster than the research-time floor
(1 hour per 20 products, i.e. 3 minutes per product).

Usage:
    python3 scripts/validate.py products.json
    python3 scripts/validate.py products.json --check-urls     # also open every URL once
    python3 scripts/validate.py products.json --report gates.csv

Exit code 0 = every product valid and the run passes; 1 = something failed.
export.py runs the same checks and leaves invalid products out of the CSVs.

Only the Python standard library is used.
"""
import argparse
import csv
import json
import re
import sys
from datetime import datetime
from urllib.parse import urlparse

MIN_DEMAND = 2
MIN_COMPETITORS = 3
MIN_SUPPLIERS = 2
MIN_LOG = 8
MIN_LOG_DISTINCT_URLS = 6
MIN_REVIEW_POINTS = 3
MIN_PRODUCT_SPAN_MIN = 2.0      # first to last research_log timestamp, per product
MIN_RUN_MIN_PER_PRODUCT = 3.0   # 1-2 hours per 20 products -> at least 3 minutes each

PURCHASE_SIGNALS = ("orders", "sold", "reviews", "bestseller", "best sellers", "bsr", "sales", "rank")
PLACEHOLDER_HOSTS = ("example.com", "example.org", "example.net", "localhost", "127.0.0.1", "test", "invalid")


def parse_time(value):
    if not value:
        return None
    v = str(value).strip().replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.fromisoformat(v) if fmt is None else datetime.strptime(v, fmt)
        except ValueError:
            continue
    return None


def minutes_between(a, b):
    if a is None or b is None:
        return None
    if (a.tzinfo is None) != (b.tzinfo is None):
        a, b = a.replace(tzinfo=None), b.replace(tzinfo=None)
    return (b - a).total_seconds() / 60.0


class Checker:
    def __init__(self, allow_example=False):
        self.allow_example = allow_example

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

    def price_ok(self, value):
        try:
            return float(value) > 0
        except (TypeError, ValueError):
            return False

    def product(self, p):
        """Return a list of failure messages (empty = valid)."""
        fails = []
        sku = p.get("sku") or "?"

        # Gate 1: demand evidence
        demand = p.get("demand_evidence") or []
        good = [d for d in demand if isinstance(d, dict) and not self.url_problem(d.get("url"))
                and str(d.get("value", "")).strip()]
        if len(good) < MIN_DEMAND:
            fails.append("G1 demand: %d demand signals with URL and value (need %d)" % (len(good), MIN_DEMAND))
        elif not any(any(k in (str(d.get("signal", "")) + " " + str(d.get("value", ""))).lower()
                         for k in PURCHASE_SIGNALS) for d in good):
            fails.append("G1 demand: no signal shows real purchases (orders, sold, reviews, bestseller rank)")

        # Gate 2: competitors
        comps = (p.get("competitor_analysis") or {}).get("competitors") or []
        good = [c for c in comps if isinstance(c, dict) and not self.url_problem(c.get("url"))
                and self.price_ok(c.get("price"))]
        urls = {str(c.get("url")).strip().rstrip("/") for c in good}
        if len(good) < MIN_COMPETITORS or len(urls) < MIN_COMPETITORS:
            fails.append("G2 competitors: %d distinct competitor listings with URL and price (need %d)"
                         % (len(urls), MIN_COMPETITORS))
        mp = (p.get("pricing") or {}).get("market_prices") or []
        if len([m for m in mp if not self.url_problem(m.get("url")) and self.price_ok(m.get("price"))]) < MIN_COMPETITORS:
            fails.append("G2 competitors: pricing.market_prices has fewer than %d prices with URL" % MIN_COMPETITORS)

        # Gate 3: suppliers
        sups = p.get("supplier_listings") or []
        good = [s for s in sups if isinstance(s, dict) and not self.url_problem(s.get("url"))
                and self.price_ok(s.get("price"))]
        if len({str(s.get("url")).strip().rstrip("/") for s in good}) < MIN_SUPPLIERS:
            fails.append("G3 suppliers: %d supplier listings with URL and price (need %d)" % (len(good), MIN_SUPPLIERS))
        chosen = [s for s in good if s.get("chosen")]
        if len(chosen) != 1:
            fails.append("G3 suppliers: exactly one supplier listing must be marked chosen")
        elif not str(chosen[0].get("shipping_cost", "")).strip() or not str(chosen[0].get("delivery_days", "")).strip():
            fails.append("G3 suppliers: chosen supplier has no shipping cost or delivery days")
        src = p.get("sourcing") or {}
        if self.url_problem(src.get("url")):
            fails.append("G3 suppliers: sourcing.url: %s" % self.url_problem(src.get("url")))

        # Gate 4: research log (proof that pages were opened)
        log = p.get("research_log") or []
        good = [e for e in log if isinstance(e, dict) and not self.url_problem(e.get("url"))
                and str(e.get("found", "")).strip()]
        distinct = {str(e.get("url")).strip().rstrip("/") for e in good}
        if len(good) < MIN_LOG:
            fails.append("G4 research log: %d entries with URL and finding (need %d)" % (len(good), MIN_LOG))
        if len(distinct) < MIN_LOG_DISTINCT_URLS:
            fails.append("G4 research log: %d distinct pages (need %d)" % (len(distinct), MIN_LOG_DISTINCT_URLS))
        times = [parse_time(e.get("checked_at")) for e in good]
        if any(t is None for t in times) or not times:
            fails.append("G4 research log: every entry needs checked_at (date and time the page was read)")
        else:
            span = minutes_between(min(times), max(times))
            if span is not None and span < MIN_PRODUCT_SPAN_MIN:
                fails.append("G4 research log: all pages read within %.1f minutes; not a real deep dive" % span)

        # Gate 5: evidence for filled values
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
            if e.get("source_type") != "calculated" and self.url_problem(e.get("source")):
                fails.append("G5 evidence: %s: %s" % (field, self.url_problem(e.get("source"))))

        # Gate 6: review mining
        ri = p.get("review_insights") or {}
        if len(ri.get("praise") or []) < MIN_REVIEW_POINTS or len(ri.get("complaints") or []) < MIN_REVIEW_POINTS:
            fails.append("G6 reviews: need %d praises and %d complaints" % (MIN_REVIEW_POINTS, MIN_REVIEW_POINTS))

        # Gate 7: non-branded
        if (p.get("compliance") or {}).get("non_branded_check") != "pass":
            fails.append("G7 non-branded: compliance.non_branded_check is not 'pass'")

        # Gate 8: publish readiness, risk, rank
        if p.get("publish_ready") is not True:
            fails.append("G8 readiness: publish_ready is not true")
        if p.get("gmc_risk") not in ("low", "medium", "high"):
            fails.append("G8 readiness: gmc_risk missing")
        if not str(p.get("rank_in_category", "")).strip():
            fails.append("G8 readiness: rank_in_category missing")
        return fails


def run_checks(data, allow_example=False):
    """Return (results, run_fails). results: list of (product, [fails])."""
    products = data.get("products", []) if isinstance(data, dict) else data
    run = data.get("run", {}) if isinstance(data, dict) else {}
    ck = Checker(allow_example=allow_example)
    results = [(p, ck.product(p)) for p in products]

    run_fails = []
    start, end = parse_time(run.get("started_at")), parse_time(run.get("finished_at"))
    if start is None or end is None:
        run_fails.append("RUN: run.started_at and run.finished_at (date and time) are required")
    else:
        mins = minutes_between(start, end)
        need = MIN_RUN_MIN_PER_PRODUCT * max(len(products), 1)
        if mins is not None and mins < need:
            run_fails.append("RUN: finished in %.0f minutes for %d products; the floor is %.0f minutes "
                             "(1 hour per 20 products). The research was not done." % (mins, len(products), need))

    # The same competitor URL reused across many products suggests copy-paste.
    seen = {}
    for p, _ in results:
        for c in (p.get("competitor_analysis") or {}).get("competitors") or []:
            u = str(c.get("url", "")).strip().rstrip("/")
            if u:
                seen.setdefault(u, set()).add(p.get("sku"))
    for u, skus in seen.items():
        if len(skus) > 3 and not allow_example:
            run_fails.append("RUN: competitor URL used for %d products (%s); check each product was cross-checked "
                             "on its own listing" % (len(skus), u))
    return results, run_fails


def check_urls(results):
    """Open each URL once. 403/429 count as reachable (sites often block bots); 404/410 and DNS errors fail."""
    import urllib.request
    import urllib.error
    import socket
    bad = []
    cache = {}
    warned = set()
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
    ap.add_argument("--check-urls", action="store_true", help="open every URL once and fail dead links")
    ap.add_argument("--report", help="write a CSV with one row per failed gate")
    ap.add_argument("--example", action="store_true",
                    help="allow example.com URLs (only for the files in examples/ and templates/)")
    args = ap.parse_args()

    with open(args.products_json, encoding="utf-8") as f:
        data = json.load(f)
    results, run_fails = run_checks(data, allow_example=args.example)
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
        print("Result: FAIL. Do the missing research (or replace the invalid products) and validate again.")
        sys.exit(1)
    print("Result: PASS")


if __name__ == "__main__":
    main()
