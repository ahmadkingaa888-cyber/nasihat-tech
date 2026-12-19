#!/usr/bin/env python3
"""Merge the noon shelf sweep into data/price_overrides.json.

The sweep read every noon product page and collected all offers on that product
code: seller, list price, sale price (the number the drawer shows) and stock.
This script writes, per row, the seller of the selected offer and the full shelf
so prices.py can take the cheapest available offer for «يبدأ من».

Usage: shelf.py sweep.json [--write]

The sweep is pipeline/shelf_sweep.js run with `tools cloud_browser execute-js
--background`; its result is the JSON this script reads.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OV = os.path.join(ROOT, "data", "price_overrides.json")


def main():
    path = sys.argv[1]
    write = "--write" in sys.argv
    sweep = json.load(open(path, encoding="utf-8"))
    ov = json.load(open(OV, encoding="utf-8"))

    by_url = {}
    for slug, entries in ov.items():
        if slug.startswith("_"):
            continue
        for e in entries:
            u = e.get("product_url")
            if u:
                by_url[u.rstrip("/")] = (slug, e)

    report = {"rows": 0, "multi": 0, "unmatched": [], "sel_mismatch": [], "cheaper": []}
    for item in sweep:
        if item.get("err"):
            report.setdefault("errors", []).append(item["slug"])
            continue
        key = item["url"].rstrip("/")
        hit = by_url.get(key)
        if not hit:
            report["unmatched"].append((item["slug"], item["url"]))
            continue
        slug, e = hit
        report["rows"] += 1
        sel = item.get("sel") or {}
        if sel.get("seller"):
            e["seller"] = sel["seller"]
        offers = [o for o in (item.get("offers") or []) if o.get("eff")]
        if len(offers) > 1:
            e["offers_shelf"] = [
                {"seller": o["seller"], "price": o["eff"], "available": bool(o.get("stock")),
                 "returnable": o.get("ret"), "code": o.get("code")}
                for o in sorted(offers, key=lambda x: x["eff"])
            ]
            report["multi"] += 1
        else:
            e.pop("offers_shelf", None)
        # what the page selected vs what we publish: a gap means the selected
        # offer moved between the 04:00 read and this one
        if sel.get("price") and e.get("price"):
            try:
                gap = abs(float(sel["price"]) - float(e["price"])) / float(e["price"])
            except ZeroDivisionError:
                gap = 0
            if gap > 0.005:
                report["sel_mismatch"].append((slug, e.get("variant"), e.get("price"), sel.get("price"), sel.get("seller")))
        avail = [o for o in offers if o.get("stock")]
        if avail:
            cheapest = min(avail, key=lambda o: o["eff"])
            if e.get("price") and cheapest["eff"] < float(e["price"]):
                report["cheaper"].append((slug, e.get("variant"), e.get("price"), cheapest["eff"], cheapest["seller"]))

    if write:
        json.dump(ov, open(OV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items()}, ensure_ascii=False))
    for k in ("sel_mismatch", "cheaper", "unmatched"):
        for row in (report.get(k) or [])[:15]:
            print(k, row)


if __name__ == "__main__":
    main()
