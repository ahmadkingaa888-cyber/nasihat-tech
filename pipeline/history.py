#!/usr/bin/env python3
"""Append today's verified prices to data/price_history.json.

One row per (slug, retailer, variant) per day. Only prices that came from a
store page are in phones.json, so nothing guessed enters the history.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "data", "price_history.json")
TODAY = "2026-12-06"   # the date the current offers were read from the stores


def main():
    phones = json.load(open(os.path.join(ROOT, "data", "phones.json"), encoding="utf-8"))
    hist = {}
    if os.path.exists(HIST):
        hist = json.load(open(HIST, encoding="utf-8"))
    added = 0
    for slug, r in phones.items():
        offers = r.get("offers") or []
        if not offers:
            continue
        rows = hist.setdefault(slug, [])
        for of in offers:
            already = any((x["date"] == TODAY and x["retailer"] == of["retailer"]
                           and x["variant"] == of["variant"]) for x in rows)
            if already:
                continue
            rows.append({"date": TODAY, "retailer": of["retailer"],
                         "variant": of["variant"], "price": of["price"]})
            added += 1
        rows.sort(key=lambda x: (x["date"], x["retailer"]))
    json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"history: {added} new price rows, {len(hist)} models tracked")


if __name__ == "__main__":
    main()
