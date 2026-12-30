#!/usr/bin/env python3
"""Export product-finder records (products.json) to Shopify and WooCommerce product CSVs,
plus a separate profit-margin.csv (one row per product) and omitted-fields.csv
(one row per optional field left empty because it could not be verified).

Publish-ready products are exported as active/published, so the pipeline can publish
without a manual review step. A product with publish_ready false is exported as a
draft and reported as a warning; a finished run should have none.

Usage:
    python3 scripts/export.py products.json --out ./output --format both
    python3 scripts/export.py products.json --format woocommerce --weight-unit lbs --dim-unit in

Before anything is written, every product is checked against the hard research gates
(scripts/validate.py). Invalid products are left out of every CSV and listed in
rejected-products.csv. If the run as a whole fails (e.g. finished faster than the
research-time floor), nothing is exported.

Only the Python standard library is used. See references/export-formats.md for column rules.
"""
import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate import run_checks  # noqa: E402

SHOPIFY_COLUMNS = [
    "Title", "URL handle", "Description", "Vendor", "Product category", "Type", "Tags",
    "Published on online store", "Status", "SKU", "Barcodes",
    "Option1 name", "Option1 value", "Option2 name", "Option2 value", "Option3 name", "Option3 value",
    "Price", "Compare-at price", "Cost per item", "Charge tax",
    "Inventory tracker", "Inventory quantity", "Continue selling when out of stock",
    "Weight value (grams)", "Weight unit for display", "Requires shipping", "Fulfillment service",
    "Product image URL", "Image position", "Image alt text", "Variant image URL", "Gift card",
    "SEO title", "SEO description",
    "Google Shopping / Google Product Category", "Google Shopping / Gender", "Google Shopping / Age Group",
    "Google Shopping / MPN", "Google Shopping / Condition", "Google Shopping / Custom Product",
    "Google Shopping / Custom Label 0", "Google Shopping / Custom Label 1", "Google Shopping / Custom Label 2",
    "Google Shopping / Custom Label 3", "Google Shopping / Custom Label 4",
]

GLA_META = [
    ("meta:_wc_gla_brand", "brand"),
    ("meta:_wc_gla_mpn", "mpn"),
    ("meta:_wc_gla_condition", "condition"),
    ("meta:_wc_gla_gender", "gender"),
    ("meta:_wc_gla_ageGroup", "age_group"),
    ("meta:_wc_gla_color", "color"),
    ("meta:_wc_gla_size", "size"),
    ("meta:_wc_gla_sizeSystem", "size_system"),
    ("meta:_wc_gla_material", "material"),
    ("meta:_wc_gla_pattern", "pattern"),
    ("meta:_wc_gla_multipack", "multipack"),
    ("meta:_wc_gla_isBundle", "is_bundle"),
]

OMITTED_COLUMNS = ["SKU", "Title", "Category", "GMC risk", "Field", "Reason",
                   "Unverified lead (note only, not used)", "Lead source"]

WEIGHT_FROM_G = {"kg": 0.001, "g": 1.0, "lbs": 0.00220462, "oz": 0.035274}
LEN_TO_CM = {"cm": 1.0, "mm": 0.1, "m": 100.0, "in": 2.54, "yd": 91.44}


def slugify(text):
    text = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return text[:200] or "product"


def num(value):
    if value in (None, ""):
        return ""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return ""
    return ("%.2f" % f).rstrip("0").rstrip(".") if f != int(f) else str(int(f))


def money(value):
    if value in (None, ""):
        return ""
    try:
        return "%.2f" % float(value)
    except (TypeError, ValueError):
        return ""


def grams(product, variant):
    if variant.get("weight_grams") not in (None, ""):
        return variant["weight_grams"]
    w = product.get("weight") or {}
    if w.get("value") in (None, ""):
        return ""
    unit = (w.get("unit") or "g").lower()
    factor = {"g": 1, "kg": 1000, "lb": 453.592, "lbs": 453.592, "oz": 28.3495}.get(unit, 1)
    return round(float(w["value"]) * factor)


def convert_len(value, from_unit, to_unit):
    if value in (None, ""):
        return ""
    cm = float(value) * LEN_TO_CM.get((from_unit or "cm").lower(), 1.0)
    return num(cm / LEN_TO_CM[to_unit])


def html_description(p):
    paras = [x.strip() for x in str(p.get("description", "")).split("\n") if x.strip()]
    out = "".join("<p>%s</p>" % x for x in paras)
    if p.get("product_highlights"):
        out += "<ul>" + "".join("<li>%s</li>" % h for h in p["product_highlights"]) + "</ul>"
    return out


def is_ready(p):
    return p.get("publish_ready") is True


def omitted_names(p):
    return [str(f.get("field", "")) if isinstance(f, dict) else str(f) for f in (p.get("omitted_fields") or [])]


def omitted_rows(p):
    rows = []
    for f in p.get("omitted_fields") or []:
        f = f if isinstance(f, dict) else {"field": f}
        rows.append({"SKU": p.get("sku", ""), "Title": p.get("title", ""), "Category": p.get("category", ""),
                     "GMC risk": p.get("gmc_risk", ""), "Field": f.get("field", ""), "Reason": f.get("reason", ""),
                     "Unverified lead (note only, not used)": f.get("unverified_lead", ""),
                     "Lead source": f.get("lead_source", "")})
    return rows


def variants_of(p):
    vs = p.get("variants") or []
    if not vs:
        vs = [{"sku": p.get("sku", ""), "options": {}, "price": (p.get("pricing") or {}).get("suggested_price", ""),
               "cost": (p.get("pricing") or {}).get("landed_cost", ""), "gtin": p.get("gtin", ""),
               "image": (p.get("images") or [""])[0]}]
    return vs


MARGIN_COLUMNS = [
    "SKU", "Title", "Category", "Supplier", "Supplier price", "Supplier currency", "Shipping cost",
    "Landed cost", "Market low", "Market median", "Market high", "Competitors checked",
    "Retail price", "Price position", "VAT rate %", "Net price (ex VAT)", "Payment fee",
    "Profit per sale", "Profit margin %", "Markup (x)", "Delivery days", "GMC status", "Score",
    "Launch priority", "Rank in category", "GMC risk", "Publish ready", "Pricing confidence", "Omitted fields",
]

RUN = {}


def margin_data(p):
    """Profit per sale and margin, after VAT (where prices include it) and an estimated payment fee."""
    pr = p.get("pricing") or {}
    try:
        price = float(pr.get("suggested_price") or variants_of(p)[0].get("price"))
        landed = float(pr.get("landed_cost"))
    except (TypeError, ValueError):
        return None
    vat = float(RUN.get("vat_rate_pct") or 0)
    fee_pct = float(RUN.get("payment_fee_pct") or 0)
    net = price / (1 + vat / 100.0)
    fee = price * fee_pct / 100.0
    profit = net - landed - fee
    return {"price": price, "landed": landed, "vat": vat, "net": net, "fee": fee, "profit": profit,
            "margin": profit / net * 100.0 if net else 0.0, "markup": price / landed if landed else 0.0}


def margin_label(p):
    m = margin_data(p)
    if not m:
        return ""
    return "margin-high" if m["margin"] >= 55 else "margin-mid" if m["margin"] >= 40 else "margin-low"


def margin_row(p):
    pr = p.get("pricing") or {}
    src = p.get("sourcing") or {}
    ca = p.get("competitor_analysis") or {}
    m = margin_data(p) or {}
    r = lambda k: money(m.get(k)) if m else ""
    return {
        "SKU": p.get("sku", ""), "Title": p.get("title", ""), "Category": p.get("category", ""),
        "Supplier": "%s (%s)" % (src.get("supplier", ""), src.get("source", "")),
        "Supplier price": money(pr.get("supplier_price")), "Supplier currency": pr.get("supplier_currency", ""),
        "Shipping cost": money(pr.get("shipping_cost")), "Landed cost": money(pr.get("landed_cost")),
        "Market low": money(pr.get("market_low")), "Market median": money(pr.get("market_median")),
        "Market high": money(pr.get("market_high")),
        "Competitors checked": str(len(ca.get("competitors") or pr.get("market_prices") or [])),
        "Retail price": r("price"), "Price position": ca.get("price_position", ""),
        "VAT rate %": num(m.get("vat")) if m else "", "Net price (ex VAT)": r("net"), "Payment fee": r("fee"),
        "Profit per sale": r("profit"), "Profit margin %": ("%.1f" % m["margin"]) if m else "",
        "Markup (x)": ("%.2f" % m["markup"]) if m else "",
        "Delivery days": src.get("delivery_days_to_country", ""),
        "GMC status": (p.get("gmc_audit") or {}).get("status", ""),
        "Score": str((p.get("scores") or {}).get("total", "")),
        "Launch priority": p.get("launch_priority", ""),
        "Rank in category": str(p.get("rank_in_category", "")), "GMC risk": p.get("gmc_risk", ""),
        "Publish ready": "yes" if is_ready(p) else "no", "Pricing confidence": p.get("pricing_confidence", ""),
        "Omitted fields": "; ".join(omitted_names(p)),
    }


def shopify_rows(p, display_unit):
    handle = p.get("handle") or slugify(p.get("title", p.get("sku", "")))
    options = p.get("options") or []
    variants = variants_of(p)
    images = list(p.get("images") or [])
    gpc = p.get("google_product_category") or {}
    gpc_value = gpc.get("id") or gpc.get("path", "")
    custom = "TRUE" if str(p.get("identifier_exists", "")).lower() == "no" else "FALSE"
    rows = []
    for i, v in enumerate(variants):
        r = {c: "" for c in SHOPIFY_COLUMNS}
        r["URL handle"] = handle
        if options:
            for n, opt in enumerate(options[:3], start=1):
                r["Option%d name" % n] = opt["name"] if i == 0 else ""
                r["Option%d value" % n] = (v.get("options") or {}).get(opt["name"], "")
        else:
            r["Option1 name"] = "Title" if i == 0 else ""
            r["Option1 value"] = "Default Title"
        r.update({
            "SKU": v.get("sku", ""), "Barcodes": v.get("gtin", "") or "",
            "Price": money(v.get("price")), "Compare-at price": money(v.get("compare_at_price")),
            "Cost per item": money(v.get("cost")), "Charge tax": "true",
            "Continue selling when out of stock": "deny",
            "Weight value (grams)": num(grams(p, v)), "Weight unit for display": display_unit,
            "Requires shipping": "true", "Fulfillment service": "manual",
            "Variant image URL": v.get("image", "") if options else "",
        })
        if i == 0:
            r.update({
                "Title": p.get("title", ""), "Description": html_description(p), "Vendor": p.get("brand", ""),
                "Product category": p.get("shopify_category", ""),
                "Type": (p.get("product_type", "").split(">")[-1]).strip(),
                "Tags": ", ".join(p.get("tags") or []),
                "Published on online store": "true" if is_ready(p) else "false",
                "Status": "active" if is_ready(p) else "draft", "Gift card": "false",
                "SEO title": p.get("seo_title", ""), "SEO description": p.get("seo_description", ""),
                "Google Shopping / Google Product Category": gpc_value,
                "Google Shopping / Gender": p.get("gender", ""),
                "Google Shopping / Age Group": p.get("age_group", ""),
                "Google Shopping / MPN": p.get("mpn", ""),
                "Google Shopping / Condition": p.get("condition", "new"),
                "Google Shopping / Custom Product": custom,
                "Google Shopping / Custom Label 0": p.get("category", ""),
                "Google Shopping / Custom Label 1": margin_label(p),
                "Google Shopping / Custom Label 2": p.get("price_band", ""),
                "Google Shopping / Custom Label 3": p.get("season_label", ""),
                "Google Shopping / Custom Label 4": p.get("launch_priority", ""),
            })
        if i < len(images):
            r["Product image URL"] = images[i]
            r["Image position"] = str(i + 1)
            r["Image alt text"] = p.get("title", "")
        rows.append(r)
    for j in range(len(variants), len(images)):
        r = {c: "" for c in SHOPIFY_COLUMNS}
        r.update({"URL handle": handle, "Product image URL": images[j], "Image position": str(j + 1),
                  "Image alt text": p.get("title", "")})
        rows.append(r)
    return rows


def woo_columns(weight_unit, dim_unit, n_attrs):
    cols = ["Type", "SKU", "GTIN, UPC, EAN, or ISBN", "Name", "Published", "Is featured?",
            "Visibility in catalog", "Short description", "Description", "Tax status", "In stock?", "Stock",
            "Backorders allowed?", "Weight (%s)" % weight_unit, "Length (%s)" % dim_unit,
            "Width (%s)" % dim_unit, "Height (%s)" % dim_unit, "Sale price", "Regular price",
            "Categories", "Tags", "Images", "Parent"]
    for n in range(1, n_attrs + 1):
        cols += ["Attribute %d name" % n, "Attribute %d value(s)" % n, "Attribute %d visible" % n,
                 "Attribute %d global" % n, "Attribute %d default" % n]
    cols += [c for c, _ in GLA_META]
    return cols


def woo_rows(p, cols, weight_unit, dim_unit):
    options = p.get("options") or []
    variants = variants_of(p)
    dims = p.get("dimensions") or {}
    du = dims.get("unit", "cm")
    cat = p.get("product_type", "").replace(" > ", " > ")
    base = {c: "" for c in cols}
    base.update({
        "Published": "1" if is_ready(p) else "-1", "Is featured?": "0", "Visibility in catalog": "visible",
        "Short description": "\n".join("- %s" % h for h in (p.get("product_highlights") or [])),
        "Description": p.get("description", ""), "Tax status": "taxable", "In stock?": "1",
        "Backorders allowed?": "0",
        "Length (%s)" % dim_unit: convert_len(dims.get("length"), du, dim_unit),
        "Width (%s)" % dim_unit: convert_len(dims.get("width"), du, dim_unit),
        "Height (%s)" % dim_unit: convert_len(dims.get("height"), du, dim_unit),
        "Categories": cat, "Tags": ", ".join(p.get("tags") or []),
    })
    meta_src = dict(p)
    meta_src["is_bundle"] = "yes" if p.get("is_bundle") is True else ""
    for col, key in GLA_META:
        val = meta_src.get(key, "")
        base[col] = "" if val in (None, False) else str(val)

    def weight(v):
        g = grams(p, v)
        return num(float(g) * WEIGHT_FROM_G[weight_unit]) if g != "" else ""

    rows = []
    if not options:
        v = variants[0]
        r = dict(base)
        r.update({"Type": "simple", "SKU": v.get("sku") or p.get("sku", ""),
                  "GTIN, UPC, EAN, or ISBN": v.get("gtin", "") or p.get("gtin", ""),
                  "Name": p.get("title", ""), "Regular price": money(v.get("price")),
                  "Weight (%s)" % weight_unit: weight(v), "Images": ", ".join(p.get("images") or []),
                  "meta:_wc_gla_color": v.get("color") or p.get("color", "")})
        rows.append(r)
        return rows

    parent = dict(base)
    parent.update({"Type": "variable", "SKU": p.get("sku", ""), "Name": p.get("title", ""),
                   "Images": ", ".join(p.get("images") or []), "meta:_wc_gla_color": "", "meta:_wc_gla_size": ""})
    for n, opt in enumerate(options[:3], start=1):
        parent["Attribute %d name" % n] = opt["name"]
        parent["Attribute %d value(s)" % n] = ", ".join(opt.get("values") or [])
        parent["Attribute %d visible" % n] = "1"
        parent["Attribute %d global" % n] = "1"
        parent["Attribute %d default" % n] = (opt.get("values") or [""])[0]
    rows.append(parent)
    for v in variants:
        r = dict(base)
        vo = v.get("options") or {}
        r.update({"Type": "variation", "SKU": v.get("sku", ""), "GTIN, UPC, EAN, or ISBN": v.get("gtin", ""),
                  "Name": "%s - %s" % (p.get("title", ""), ", ".join(vo.values())),
                  "Short description": "", "Description": "", "Categories": "", "Tags": "",
                  "Regular price": money(v.get("price")), "Sale price": "",
                  "Weight (%s)" % weight_unit: weight(v), "Images": v.get("image", ""),
                  "Parent": p.get("sku", ""),
                  "meta:_wc_gla_color": v.get("color") or vo.get("Color", "") or p.get("color", ""),
                  "meta:_wc_gla_size": v.get("size") or vo.get("Size", "")})
        for n, opt in enumerate(options[:3], start=1):
            r["Attribute %d name" % n] = opt["name"]
            r["Attribute %d value(s)" % n] = vo.get(opt["name"], "")
            r["Attribute %d visible" % n] = "1"
            r["Attribute %d global" % n] = "1"
        rows.append(r)
    return rows


def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("products_json")
    ap.add_argument("--out", default="./output")
    ap.add_argument("--format", choices=["shopify", "woocommerce", "both"], default="both")
    ap.add_argument("--display-weight-unit", choices=["g", "kg", "lb", "oz"], default="kg",
                    help="Shopify 'Weight unit for display'")
    ap.add_argument("--weight-unit", choices=sorted(WEIGHT_FROM_G), default="kg",
                    help="WooCommerce store weight unit")
    ap.add_argument("--dim-unit", choices=sorted(LEN_TO_CM), default="cm",
                    help="WooCommerce store dimension unit")
    ap.add_argument("--journal", help="worklog.jsonl of the run (default: next to products.json)")
    ap.add_argument("--example", action="store_true",
                    help="only for the files in examples/: skips the journal gates; refused for any other file")
    args = ap.parse_args()

    with open(args.products_json, encoding="utf-8") as f:
        data = json.load(f)
    products = data.get("products", []) if isinstance(data, dict) else data
    if isinstance(data, dict):
        RUN.update(data.get("run") or {})
    if not products:
        sys.exit("No products found in %s" % args.products_json)

    results, run_fails = run_checks(data, allow_example=args.example, journal=args.journal,
                                    products_path=args.products_json)
    if run_fails:
        for x in run_fails:
            print("FAIL " + x)
        sys.exit("Export stopped: the run failed the research gates. Nothing was written.")
    rejected = [(p, f) for p, f in results if f]
    products = [p for p, f in results if not f]
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "rejected-products.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["SKU", "Title", "Category", "Failed gate"])
        for p, fails in rejected:
            for x in fails:
                w.writerow([p.get("sku", ""), p.get("title", ""), p.get("category", ""), x])
    if rejected:
        print("REJECTED %d products that failed the research gates (left out of every CSV, see %s): %s"
              % (len(rejected), path, ", ".join(p.get("sku", "?") for p, _ in rejected)))
    if not products:
        sys.exit("Export stopped: no product passed the research gates.")

    if args.format in ("shopify", "both"):
        rows = [r for p in products for r in shopify_rows(p, args.display_weight_unit)]
        path = os.path.join(args.out, "shopify-products.csv")
        write_csv(path, SHOPIFY_COLUMNS, rows)
        print("Wrote %s (%d products, %d rows)" % (path, len(products), len(rows)))

    if args.format in ("woocommerce", "both"):
        n_attrs = max([min(len(p.get("options") or []), 3) for p in products] + [1])
        cols = woo_columns(args.weight_unit, args.dim_unit, n_attrs)
        rows = [r for p in products for r in woo_rows(p, cols, args.weight_unit, args.dim_unit)]
        path = os.path.join(args.out, "woocommerce-products.csv")
        write_csv(path, cols, rows)
        print("Wrote %s (%d products, %d rows)" % (path, len(products), len(rows)))

    path = os.path.join(args.out, "profit-margin.csv")
    write_csv(path, MARGIN_COLUMNS, [margin_row(p) for p in products])
    print("Wrote %s" % path)

    orows = [r for p in products for r in omitted_rows(p)]
    path = os.path.join(args.out, "omitted-fields.csv")
    write_csv(path, OMITTED_COLUMNS, orows)
    print("Wrote %s (%d omitted optional fields)" % (path, len(orows)))
    risk = {}
    for p in products:
        risk[p.get("gmc_risk") or "unset"] = risk.get(p.get("gmc_risk") or "unset", 0) + 1
    print("GMC risk: " + ", ".join("%s %d" % kv for kv in sorted(risk.items())))
    not_ready = [p.get("sku", "?") for p in products if not is_ready(p)]
    if not_ready:
        print("WARNING: not publish-ready, exported as draft (replace these before handing over): %s"
              % ", ".join(not_ready))

    missing = [p.get("sku", "?") for p in products
               if (p.get("gmc_audit") or {}).get("missing_required")]
    if missing:
        print("Note: products with missing required GMC fields: %s" % ", ".join(missing))


if __name__ == "__main__":
    main()
