#!/usr/bin/env python3
"""Append today's verified prices to data/price_history.json.

One row per (slug, retailer, variant) per day. Only prices that came from a
store page are in phones.json, so nothing guessed enters the history.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "data", "price_history.json")
MONTHS = {"يناير":1,"فبراير":2,"مارس":3,"أبريل":4,"مايو":5,"يونيو":6,"يوليو":7,
          "أغسطس":8,"سبتمبر":9,"أكتوبر":10,"نوفمبر":11,"ديسمبر":12}


def iso(ar):
    """'7 ديسمبر 2026' -> '2026-12-07'; falls back to the offer's own string."""
    try:
        d, m, y = ar.split()
        return f"{int(y):04d}-{MONTHS[m]:02d}-{int(d):02d}"
    except Exception:
        return ar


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
            day = iso(of.get("date", ""))
            already = any((x["date"] == day and x["retailer"] == of["retailer"]
                           and x["variant"] == of["variant"]) for x in rows)
            if already:
                continue
            rows.append({"date": day, "retailer": of["retailer"],
                         "variant": of["variant"], "price": of["price"]})
            added += 1
        rows.sort(key=lambda x: (x["date"], x["retailer"]))
    json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"history: {added} new price rows, {len(hist)} models tracked")


if __name__ == "__main__":
    main()
