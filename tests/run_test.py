#!/usr/bin/env python3
"""Offline self-test for the research gates (validate.py + worklog.py).

Builds a small synthetic run in tests/out/ (2 products, a complete work journal
with page snapshots), checks that it passes, then breaks it in the ways a lazy
or dishonest run would and checks that each one is caught:

  - one character of the journal edited          -> hash chain broken
  - the whole run squeezed into 25 minutes       -> phase / item / run floors
  - a quote that is not on the saved page        -> G10
  - a research_log page never opened             -> G9
  - --example used on a real run                 -> refused
  - worklog.py phase-end before the floor        -> refused live

Run it after changing any script:  python3 tests/run_test.py
"""
import copy
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
OUT = os.path.join(HERE, "out")
sys.path.insert(0, SCRIPTS)
import worklog as wl  # noqa: E402

PROFILE = wl.load_profile()
T0 = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=4)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class Forge:
    """Writes a journal with chosen times (only the test may do this)."""

    def __init__(self, path):
        self.path, self.entries, self.t = path, [], T0

    def add(self, minutes, kind, **f):
        self.t += timedelta(minutes=minutes)
        prev = self.entries[-1]["hash"] if self.entries else wl.GENESIS
        e = {"seq": len(self.entries), "at": iso(self.t), "kind": kind}
        e.update({k: v for k, v in f.items() if v not in (None, "", [])})
        e["prev"] = prev
        e["hash"] = wl.entry_hash(prev, e)
        self.entries.append(e)
        return e

    def save(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            for e in self.entries:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")


def snapshot(text, name):
    src = os.path.join(OUT, "_" + name + ".html")
    with open(src, "w", encoding="utf-8") as fh:
        fh.write("<html><body><main>%s</main><p>%s</p></body></html>" % (text, "filler page text " * 40))
    snap = wl.store_snapshot(os.path.join(OUT, "worklog.jsonl"), src)
    os.remove(src)
    return snap


def product(sku, n, cat):
    sup = "https://www.aliexpress.com/item/100500%d.html" % n
    sup2 = "https://www.cjdropshipping.com/product/lamp-%d-p-1.html" % n
    comps = ["https://www.amazon.co.uk/dp/B0TEST%04d" % n, "https://www.wayfair.co.uk/lighting/pdp/lamp-%d.html" % n,
             "https://www.dunelm.com/product/lamp-%d" % n]
    google = "https://trends.google.com/trends/explore?geo=GB&q=lamp%d" % n
    return {
        "sku": sku, "category": cat, "title": "TestBrand Lamp %d Opal Glass" % n, "handle": "lamp-%d" % n,
        "gtin": "", "publish_ready": True, "gmc_risk": "low", "gmc_risk_reasons": ["plain category"],
        "rank_in_category": 1, "gmc_audit": {"status": "ready"}, "compliance": {"non_branded_check": "pass", "trademark_search": {
            "url": "https://www.tmdn.org/tmview/#/tmview/results?basicSearch=lamp%d" % n, "query": "lamp %d" % n,
            "result": "no live mark on the product name in GB or EU"}},
        "demand_evidence": [
            {"signal": "Amazon UK bestseller rank", "value": "BSR #400, 1,200 reviews", "url": comps[0]},
            {"signal": "Google Trends GB", "value": "evergreen, rising", "url": google},
            {"signal": "Supplier orders", "value": "3k orders", "url": sup}],
        "competitor_analysis": {
            "competitors": [{"name": "C%d" % i, "url": u, "price": 30 + i * 2, "positioning": "generic",
                             "weakness": "few colours"} for i, u in enumerate(comps)],
            "our_angle": "Opal glass shade in three colours with faster UK delivery, model %d" % n, "verdict": "validated"},
        "supplier_listings": [
            {"source": "AliExpress", "url": sup, "price": 8.2, "shipping_cost": 3.7, "delivery_days": "8-12", "chosen": True},
            {"source": "CJ", "url": sup2, "price": 9.1, "shipping_cost": 2.5, "delivery_days": "5-8", "chosen": False}],
        "sourcing": {"url": sup},
        "evidence": {
            "supplier_price": {"value": "8.20 USD", "source": sup, "source_type": "supplier_page", "confidence": "high", "quote": "US $8.20"},
            "shipping_cost": {"value": "3.70 USD", "source": sup, "source_type": "supplier_page", "confidence": "high", "quote": "Shipping: US $3.70"},
            "material": {"value": "Opal glass", "source": sup, "source_type": "supplier_spec_sheet", "confidence": "high", "quote": "Shade material: opal glass"},
            "landed_cost": {"value": "9.40 GBP", "source": "", "source_type": "calculated", "confidence": "high", "note": "(8.20+3.70)*0.79"}},
        "review_insights": {"praise": ["warm light %d" % n, "solid base", "easy setup"],
                            "complaints": ["short cable", "bulb not included", "slow delivery"],
                            "reviews_read": {"low_star": 11, "high_star": 14}},
        "scores": {"demand": 4, "trend": 4, "margin": 4, "competition": 3, "wow": 4, "perceived_value": 4, "shipping": 4,
                   "returns_risk": 3, "brandability": 4, "gmc_readiness": 4, "search_seo": 4, "total": 42},
        "pricing": {"landed_cost": 9.4, "market_prices": [{"source": "c", "url": u, "price": 30 + i * 2} for i, u in enumerate(comps)],
                    "market_low": 30, "market_median": 32, "market_high": 34, "suggested_price": 31.99,
                    "price_basis": "just below the median"},
        "_pages": {"sup": sup, "sup2": sup2, "comps": comps, "google": google},
    }


def build(squeeze=1.0):
    """Write a complete passing run; squeeze < 1 compresses every gap (a rushed run)."""
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    products = [product("PF-T-001", 1, "Table Lamps"), product("PF-T-002", 2, "Pendant Lights")]
    f = Forge(os.path.join(OUT, "worklog.jsonl"))
    g = lambda m: m * squeeze  # noqa: E731
    f.add(0, "start", skill=PROFILE["skill"], target="lighting / GB", items=2, profile_sha256=PROFILE["_sha256"])
    started = f.entries[-1]["at"]
    hosts = ["https://support.google.com/merchants/answer/7052112", "https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt",
             "https://www.xe.com/currencyconverter/convert/?From=USD&To=GBP", "https://www.gov.uk/guidance/vat-guide",
             "https://www.shopify.com/uk/blog/what-to-sell", "https://trends.google.com/trends/?geo=GB"]
    sweep = ["https://www.amazon.co.uk/gp/bestsellers/lighting", "https://www.google.co.uk/search?q=table+lamp&tbm=shop",
             "https://trends.google.com/trends/explore?geo=GB&q=table%20lamp", "https://www.ebay.co.uk/b/Lamps/112581",
             "https://www.facebook.com/ads/library/?q=table%20lamp", "https://www.aliexpress.com/category/lamps.html",
             "https://www.cjdropshipping.com/list/lighting", "https://www.alibaba.com/showroom/table-lamp.html",
             "https://www.made-in-china.com/products-search/table-lamp.html", "https://www.temu.com/uk/lamps.html",
             "https://www.etsy.com/uk/c/home-and-living/lighting", "https://www.zendrop.com/catalog/lighting"]
    plan = [("P0", 12, [(u, "rule or rate %d checked on this page" % i) for i, u in enumerate(hosts)]),
            ("P1", 32, [(sweep[i % len(sweep)] + ("&p=%d" % i if "?" in sweep[i % len(sweep)] else "?p=%d" % i),
                         "candidate list %d noted from this source" % i) for i in range(24)]),
            ("P2", 11, [(sweep[i] + "#f", "borderline candidate %d checked and filtered" % i) for i in range(8)])]
    for pid, mins, pages in plan:
        f.add(1, "phase-start", phase=pid)
        step = g(mins) / (len(pages) + 1)
        for u, found in pages:
            f.add(step, "page", phase=pid, url=u, found=found)
        f.add(step, "phase-end", phase=pid)
    f.add(1, "phase-start", phase="P3")
    for p in products:
        pg, sku = p["_pages"], p["sku"]
        f.add(0.2, "item-start", item=sku, phase="P3")
        sup_text = "Table lamp. US $8.20 Shipping: US $3.70 Shade material: opal glass. 3k orders"
        visits = [("demand", pg["comps"][0], "BSR #400 and 1,200 reviews", snapshot("lamp £30 reviews %s" % sku, sku + "c0")),
                  ("search", pg["google"], "evergreen trend line in GB", None),
                  ("supplier", pg["sup"], "price, shipping, specs, orders read", snapshot(sup_text + " " + sku, sku + "s")),
                  ("supplier-2", pg["sup2"], "second supplier price and days", None),
                  ("competitor", pg["comps"][1], "price 32, few colours", snapshot("lamp £32 " + sku, sku + "c1")),
                  ("competitor", pg["comps"][2], "price 34, slow delivery", None),
                  ("reviews", pg["comps"][0] + "#reviews", "read 11 low and 14 high star reviews", None),
                  ("price-floor", "https://www.temu.com/uk/lamp-%s.html" % sku, "cheapest consumer price seen", None),
                  ("compliance", "https://www.tmdn.org/tmview/#/tmview/results?basicSearch=lamp%s" % sku[-1], "no live trademark on the name", None),
                  ("re-check", pg["sup"], "price unchanged at second look", None)]
        log = []
        for step_name, u, found, snap in visits:
            e = f.add(g(0.3), "page", phase="P3", item=sku, url=u, found=found, tag=step_name, snapshot=snap)
            log.append({"step": step_name, "url": u, "found": found, "checked_at": e["at"]})
        f.add(g(0.3), "item-end", item=sku, phase="P3")
        p["research_log"] = log
    f.add(0.5, "phase-end", phase="P3")
    for pid, mins, n in (("P4", 16, 2), ("P5", 11, 3)):
        f.add(1, "phase-start", phase=pid)
        for i in range(n):
            u = products[i % 2]["_pages"]["sup"] if pid == "P4" else products[i % 2]["_pages"]["comps"][i % 3]
            f.add(g(mins) / (n + 1), "page", phase=pid, item=products[i % 2]["sku"] if pid == "P4" else None, url=u,
                  found="re-opened and confirmed price and stock (%s %d)" % (pid, i))
        f.add(g(mins) / (n + 1), "phase-end", phase=pid)
    end_gap = max(0, 125 - (f.t - T0).total_seconds() / 60) * squeeze + 1
    f.add(end_gap, "finish")
    f.save()
    for p in products:
        p.pop("_pages")
    data = {"run": {"started_at": started, "finished_at": f.entries[-1]["at"], "exchange_rate": "1 USD = 0.79 GBP",
                    "category_shortfall_reason": "test run with two products only, not a real catalogue"},
            "products": products}
    path = os.path.join(OUT, "products.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    return path, data


def validate(path, *extra):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "validate.py"), path] + list(extra),
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(cond, label, out=""):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        print(out[-3000:])
        sys.exit(1)


def main():
    path, data = build()
    code, out = validate(path)
    expect(code == 0 and "Result: PASS" in out, "complete honest run passes", out)

    # edited journal
    jp = os.path.join(OUT, "worklog.jsonl")
    lines = open(jp, encoding="utf-8").read().splitlines()
    lines[5] = lines[5].replace("checked", "Checked", 1)
    open(jp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    code, out = validate(path)
    expect(code == 1 and "hash chain broken" in out, "hand-edited journal is rejected", out)

    # rushed run
    path, data = build(squeeze=0.1)
    code, out = validate(path)
    expect(code == 1 and "floor" in out and "RUN:" in out, "a rushed run fails the floors", out)

    # quote not on the saved page
    path, data = build()
    d = copy.deepcopy(data)
    d["products"][0]["evidence"]["material"]["quote"] = "solid brass"
    json.dump(d, open(path, "w"))
    code, out = validate(path)
    expect(code == 1 and "G10" in out and "solid brass" in out, "invented quote is caught", out)

    # research_log page never opened
    d = copy.deepcopy(data)
    d["products"][1]["research_log"][3]["url"] = "https://www.ebay.co.uk/itm/999999999"
    json.dump(d, open(path, "w"))
    code, out = validate(path)
    expect(code == 1 and "G9" in out, "page that was never opened is caught", out)

    # --example on a real run
    json.dump(data, open(path, "w"))
    code, out = validate(path, "--example")
    expect(code == 1 and "only for the files in examples" in out, "--example is refused outside examples/", out)

    # shipped example still passes in example mode
    code, out = validate(os.path.join(ROOT, "examples", "products.example.json"), "--example")
    expect(code == 0, "examples/products.example.json passes in example mode", out)

    # live refusal of an early phase-end
    live = os.path.join(OUT, "live", "worklog.jsonl")
    run = lambda *a: subprocess.run([sys.executable, os.path.join(SCRIPTS, "worklog.py")] + list(a),  # noqa: E731
                                    capture_output=True, text=True)
    run("start", live, "--target", "test", "--items", "2")
    run("phase-start", live, "P0")
    r = run("phase-end", live, "P0")
    expect(r.returncode != 0 and "REFUSED" in (r.stdout + r.stderr), "worklog refuses to close a phase early", r.stderr)
    r = run("page", live, "--url", "https://support.google.com/merchants/answer/7052112", "--found", "x")
    expect(r.returncode != 0, "worklog refuses a page without a real finding", r.stderr)
    print("All tests passed.")


if __name__ == "__main__":
    main()
