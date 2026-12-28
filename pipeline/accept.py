#!/usr/bin/env python3
"""Apply the nightly noon sweep to data/price_overrides.json.

The sweep (pipeline/shelf_sweep.js run in the cloud browser) gives, per product
page: the product name and selected offer from the page's ld+json, and every
offer on that product code with list price, sale price, stock, returnable and
offer code.

Acceptance, per REFRESH.md:
  - the page name carries our exact storage and RAM numbers;
  - the product code in the URL matches the page's own SKU;
  - the price is within 25% of the figure we already publish; a bigger move is
    rejected unless the seller also matches the last accepted read (a seller
    switch is not a price move);
  - a discount is written only when the store prints one that agrees with its
    own list price within 1.2 points.

Usage: pipeline/accept.py sweep.json [--write]

A seller change is recorded on the row (seller_history: date, from, to) so the
history can keep one series per seller instead of joining two offers.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OV = os.path.join(ROOT, "data", "price_overrides.json")
D = sys.argv[-1] if False else None
_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
       "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def run_date():
    import datetime
    try:
        from zoneinfo import ZoneInfo
        now = datetime.datetime.now(ZoneInfo("Africa/Cairo"))
    except Exception:
        now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
    return "%d %s %d" % (now.day, _AR[now.month - 1], now.year)


VOL_PCT = 0.10        # a move bigger than this is a jump, not a drift
VOL_WINDOW_DAYS = 5   # two jumps on one page and seller inside this window = volatile
VOL_LOG_DAYS = 30


def iso_today():
    import datetime
    try:
        from zoneinfo import ZoneInfo
        now = datetime.datetime.now(ZoneInfo("Africa/Cairo"))
    except Exception:
        now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
    return now.date().isoformat()


def recent_moves(log, today_iso, days):
    """Moves recorded inside the last `days` days, newest last."""
    import datetime
    cut = (datetime.date.fromisoformat(today_iso) - datetime.timedelta(days=days)).isoformat()
    return [m for m in (log or []) if m.get("d", "") >= cut]


def stable_window(slug, row, stable, first_jump_iso):
    """The dates the price sat at `stable` before it started jumping, as '20-21 ديسمبر'."""
    import datetime
    try:
        hist = json.load(open(os.path.join(ROOT, "data", "price_history.json"), encoding="utf-8"))
    except Exception:
        return ""
    dates = sorted(r["date"] for r in hist.get(slug, [])
                   if r.get("retailer") == row.get("retailer")
                   and r.get("variant") == row.get("variant")
                   and abs(float(r.get("price") or 0) - stable) < 0.01
                   and r.get("date", "") < first_jump_iso)
    if not dates:
        return ""
    def ar(iso):
        d = datetime.date.fromisoformat(iso)
        return "%d %s" % (d.day, _AR[d.month - 1])
    if dates[0] == dates[-1]:
        return ar(dates[0])
    d0, d1 = datetime.date.fromisoformat(dates[0]), datetime.date.fromisoformat(dates[-1])
    if d0.month == d1.month:
        return "من %d إلى %d %s" % (d0.day, d1.day, _AR[d1.month - 1])
    return "%s-%s" % (ar(dates[0]), ar(dates[-1]))


def numbers(text):
    """The distinct numbers in a variant string, in order: 256, 8."""
    return re.findall(r"\d+", text or "")


def name_has_variant(name, variant):
    """The page heading must carry our storage and RAM numbers, not just one."""
    want = numbers(variant)
    if not want:
        return False
    have = re.findall(r"\d+", name or "")
    # every number of the variant has to appear in the heading
    return all(w in have for w in want)


def sku_of(url):
    parts = [p for p in (url or "").split("?")[0].split("/") if p]
    for i, p in enumerate(parts):
        if p == "p" and i:
            return parts[i - 1]
    return None


def main():
    sweep_path = sys.argv[1]
    write = "--write" in sys.argv
    sweep = json.load(open(sweep_path, encoding="utf-8"))
    ov = json.load(open(OV, encoding="utf-8"))
    today = run_date()
    import datetime as _dt
    recent_cut = (_dt.date.fromisoformat(iso_today())
                  - _dt.timedelta(days=VOL_LOG_DAYS)).isoformat()

    by_url = {}
    for slug, entries in ov.items():
        if slug.startswith("_"):
            continue
        for e in entries:
            if e.get("product_url"):
                by_url[e["product_url"].rstrip("/")] = (slug, e)

    rep = {"matched": 0, "changed": 0, "same": 0, "rejected_name": [], "rejected_sku": [],
           "rejected_band": [], "rejected_seller": [], "unavailable": [], "no_offer": [],
           "no_sel": [], "moves": [], "disc_cleared": 0}
    for item in sweep:
        key = (item.get("url") or "").rstrip("/")
        hit = by_url.get(key)
        if item.get("err") or not hit:
            rep["no_sel"].append(item.get("slug"))
            continue
        slug, e = hit
        rep["matched"] += 1
        sel = item.get("sel") or {}
        name = sel.get("name") or ""
        variant = e.get("variant") or ""
        page_sku = item.get("pageSku") or sel.get("sku")
        url_sku = sku_of(item.get("url"))
        if not name_has_variant(name, variant):
            rep["rejected_name"].append((slug, variant, name[:60]))
            continue
        if page_sku and url_sku and page_sku != url_sku:
            rep["rejected_sku"].append((slug, url_sku, page_sku))
            continue
        offers = [o for o in (item.get("offers") or []) if o.get("eff")]
        if not offers:
            rep["no_offer"].append((slug, variant))
            continue
        if not sel.get("price"):
            rep["no_sel"].append((slug, variant))
            continue
        price = float(sel["price"])
        old = float(e["price"]) if e.get("price") else None
        seller = sel.get("seller")
        prev_seller = e.get("seller")
        if old:
            gap = abs(price - old) / old
            if gap > 0.25:
                # a big move needs the same seller as the last accepted read;
                # without a recorded seller there is nothing to compare
                if not (seller and prev_seller and seller.strip() == prev_seller.strip()):
                    rep["rejected_band"].append((slug, variant, old, price, prev_seller, seller))
                    continue
                rep["moves"].append((slug, variant, old, price, seller))
        # A page that jumps twice by more than 10% inside five days is not
        # quoting a price, it is flickering. Publish the last stable figure and
        # say so on the row instead of chasing every swing.
        today_iso = iso_today()
        log = e.get("move_log") or []
        if old and seller and prev_seller and seller.strip() == prev_seller.strip():
            if abs(price - old) / old > VOL_PCT:
                log.append({"d": today_iso, "from": old, "to": price})
        e["move_log"] = [m for m in log if m.get("d", "") >= recent_cut]
        jumps = recent_moves(e["move_log"], today_iso, VOL_WINDOW_DAYS)
        if len(jumps) >= 2:
            # the published figure stays the real reading; the last stable price
            # is a labelled reference, never written into the history
            # the reference is the figure that held quietly until today, not the
            # origin of an older jump that was itself a spike
            stable = old if old else jumps[0]["from"]
            e["volatile"] = True
            e["volatile_date"] = today
            e["volatile_price"] = stable
            e["volatile_window"] = stable_window(slug, e, stable, today_iso)
            rep.setdefault("volatile", []).append((slug, variant, price, stable, seller))
        elif e.get("volatile") and not jumps:
            # the mark lifts only after five quiet days near the stable figure
            stable = e.get("volatile_price") or price
            if stable and abs(price - stable) / stable <= VOL_PCT:
                for k in ("volatile", "volatile_date", "volatile_price", "volatile_window"):
                    e.pop(k, None)
                rep.setdefault("volatile_cleared", []).append((slug, variant, price))

        # the selected offer's own list price is the store's struck figure
        sel_offer = None
        for o in offers:
            if o.get("seller") == seller and abs(o["eff"] - price) < 0.01:
                sel_offer = o
                break
        e["price"] = price
        e["date"] = today
        e["read_in"] = "browser"
        if seller:
            if prev_seller and seller.strip() != prev_seller.strip():
                # the shelf picked another seller: keep the fact, with both names
                hist = e.get("seller_history") or []
                hist.append({"date": today, "from": prev_seller, "to": seller})
                e["seller_history"] = hist
                rep.setdefault("seller_switches", []).append((slug, variant, prev_seller, seller, old, price))
            e["seller"] = seller
        rating = (sel.get("rating") or {})
        if rating.get("v"):
            e["rating"] = "%s (%s)" % (rating["v"], rating.get("c"))
        e.pop("unavailable", None)
        old_price = None
        discount = None
        if sel_offer and sel_offer.get("list") and sel_offer["list"] > price + 0.01:
            old_price = sel_offer["list"]
            pct = (1 - price / old_price) * 100
            printed = item.get("disc")
            if printed is not None and abs(printed - pct) <= 1.2:
                discount = "%g%%" % round(pct)
        if old_price:
            e["old_price"] = old_price
        else:
            e.pop("old_price", None)
            if e.get("discount"):
                rep["disc_cleared"] += 1
        if discount:
            e["discount"] = discount
        else:
            e.pop("discount", None)
        shelf = sorted(
            [{"seller": o["seller"], "price": o["eff"], "available": bool(o.get("stock")),
              "returnable": o.get("ret"), "code": o.get("code"), "read": today} for o in offers],
            key=lambda x: x["price"])
        if len(shelf) > 1:
            e["offers_shelf"] = shelf
        else:
            e.pop("offers_shelf", None)
        if old is not None and abs(price - old) > 0.005:
            rep["changed"] += 1
        else:
            rep["same"] += 1

    if write:
        json.dump(ov, open(OV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in ("rejected_name", "rejected_sku", "rejected_band", "no_offer", "no_sel"):
        v = rep.get(k)
        print(k, len(v) if isinstance(v, list) else v, (v[:6] if isinstance(v, list) else ""))
    print({k: rep[k] for k in ("matched", "changed", "same", "disc_cleared")})
    print("moves>25% accepted:", len(rep["moves"]), rep["moves"][:6])
    vol = rep.get("volatile") or []
    print("volatile (held at last stable):", len(vol))
    for x in vol:
        print("  ", x)
    for x in (rep.get("volatile_cleared") or []):
        print("  cleared:", x)
    sw = rep.get("seller_switches") or []
    print("seller switches:", len(sw))
    for x in sw[:12]:
        print("  ", x)


if __name__ == "__main__":
    main()
