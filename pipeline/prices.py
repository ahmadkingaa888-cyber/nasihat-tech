#!/usr/bin/env python3
"""Retailer prices, merged onto specs. Each row is dated the day the build runs.

Every entry names the retailer, the variant, the price and the exact page the
price was read from. Anything not listed here stays unpriced and is NOT published.
"""
import datetime, json, os
import generation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = "https://www.noon.com/egypt-ar/search/?q="

# The date shown on every row is the day this script runs, in Cairo time, so a
# nightly run never has to be hand-dated. Rows that carry their own date in the
# overrides still win over this one.
_AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
              "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
try:
    from zoneinfo import ZoneInfo
    _NOW = datetime.datetime.now(ZoneInfo("Africa/Cairo"))
except Exception:
    _NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
D = "%d %s %d" % (_NOW.day, _AR_MONTHS[_NOW.month - 1], _NOW.year)

# The OFFERS table below was read on this day. A row keeps this date until a
# refresh re-reads its store page and writes an override, which carries the run
# date (D) automatically. That way a row we did not verify tonight is never
# shown as fresh.
BASE_DATE = "6 ديسمبر 2026"

OVERRIDES = {}

UNLISTED = {
 # مفيش سعر حالي متأكد: الصفحة بتفضل، والصف مش في أي جدول
 "xiaomi-redmi-note-15-pro-plus": 29402,
 "honor-x6c": 15759,
 # store no longer lists the model; page stays up, no price shown
 "samsung-galaxy-s25-fe-5g": 39122,
 "xiaomi-redmi-15-5g": 12454,
 "xiaomi-redmi-17-5g": 13299,
}

OFFERS = {
 "samsung-galaxy-a17-4g": [
   ("نون مصر", "128 جيجا / 4 جيجا رام", 13499, N+"samsung%20galaxy%20a17%204g"),
   ("جوميا مصر", "128 جيجا / 6 جيجا رام", 14299, "https://www.jumia.com.eg/mlp-samsung-a17/"),
   ("نون مصر", "128 جيجا / 6 جيجا رام", 14420, N+"samsung%20galaxy%20a17%204g"),
   ("نون مصر", "256 جيجا / 8 جيجا رام", 16815, N+"samsung%20galaxy%20a17%204g"),
 ],
 "samsung-galaxy-a56-5g": [("نون مصر", "128 جيجا / 8 جيجا رام", 26400, N+"samsung%20galaxy%20a56")],
 "samsung-galaxy-s25-ultra": [("نون مصر", "12 جيجا رام", 66736, N+"samsung%20galaxy%20s25%20ultra")],
 "samsung-galaxy-a27-5g": [("نون مصر", "128 جيجا / 8 جيجا رام", 18100, N+"samsung%20galaxy%20a27")],
 "infinix-hot-60": [("نون مصر", "128 جيجا / 6+6 جيجا رام، 5G", 10999, N+"infinix%20hot%2060")],
 "infinix-hot-60-pro-plus": [("نون مصر", "256 جيجا / 8+8 جيجا رام", 14799, N+"infinix%20hot%2060%20pro%20plus")],
 "infinix-note-50s": [("نون مصر", "256 جيجا / 8 جيجا رام", 18999, N+"infinix%20note%2050s")],
 "realme-c75x-4g": [("نون مصر", "128 جيجا / 6 جيجا رام", 12500, N+"realme%20c75x")],
 "honor-x7e-4g": [("نون مصر", "128 جيجا / 6 جيجا رام، أزرق فاتح", 12348, N+"honor%20x7e")],
 "xiaomi-redmi-note-15-4g": [("نون مصر", "256 جيجا / 8 جيجا رام", 17826, N+"redmi%20note%2015%204g")],
 "samsung-galaxy-a17-5g": [
   ("جوميا مصر", "256 جيجا / 8 جيجا رام", 18999, "https://www.jumia.com.eg/mlp-samsung-a17/"),
   ("B.TECH", "256 جيجا / 8 جيجا رام", 21599, "https://btech.com/ar/p/samsung-galaxy-a17-256-gb-8-gb-5g-dual-sim-gray-42?offering_id=f6a0d915-703b-4e24-9704-399718924665"),
   ("نون مصر", "128 جيجا / 6 جيجا رام، 5G", 15777, N+"samsung%20galaxy%20a17%205g"),
 ],
 "redmi-note-15-pro-5g": [("نون مصر", "12 جيجا رام / 256 جيجا، 5G", 23688, N+"redmi%20note%2015%20pro")],
 "realme-c85-pro": [("نون مصر", "256 جيجا / 8 جيجا رام", 16650, N+"realme%20c85%20pro")],
 "xiaomi-redmi-15-5g": [("نون مصر", "128 جيجا / 6 جيجا رام، 5G", 12454, N+"redmi%2015%205g")],
 "infinix-hot-60-pro-4g": [("نون مصر", "256 جيجا / 8+8 جيجا رام", 14299, N+"infinix%20hot%2060%20pro")],
 "vivo-y31d": [("نون مصر", "128 جيجا / 6 جيجا رام", 12280, N+"vivo%20y31d")],
 "realme-c85": [("نون مصر", "256 جيجا / 8 جيجا رام", 15194, N+"realme%20c85")],
 "realme-c100": [("نون مصر", "128 جيجا / 6 جيجا رام", 14999, N+"realme%20c100")],
 "honor-x7d-4g": [("نون مصر", "256 جيجا / 8 جيجا رام", 15438, N+"honor%20x7d")],
 "xiaomi-redmi-15c-4g": [("نون مصر", "256 جيجا / 8 جيجا رام", 12309, N+"redmi%2015c")],
 # نسخة 4G اتشالت: صفحة المنتج اللي كانت مربوطة بيها بتاعة جهاز 5G، فالصف مكانش بيتقرا.
 "infinix-note-60": [
   ("نون مصر", "256 جيجا / 8+8 جيجا رام، 5G", 18999, N+"infinix%20hot%2060%20pro"),
 ],
 "samsung-galaxy-a07": [("نون مصر", "64 جيجا / 4 جيجا رام", 9888, N+"samsung%20galaxy%20a07")],
 "samsung-galaxy-a08-4g": [("نون مصر", "64 جيجا / 4 جيجا رام", 9320, N+"samsung%20galaxy%20a08")],
 "realme-note-70": [("نون مصر", "128 جيجا / 4 جيجا رام", 9999, N+"realme%20note%2070")],
 "tecno-spark-40-pro": [
   ("نون مصر", "128 جيجا / 8 جيجا رام", 12299, N+"tecno%20spark%2040%20pro"),
   ("نون مصر", "256 جيجا / 8 جيجا رام", 13912, N+"tecno%20spark%2040%20pro"),
 ],
 "xiaomi-redmi-17-4g": [("نون مصر", "256 جيجا / 4 جيجا رام", 11675, N+"redmi%2017%204g")],
 "xiaomi-redmi-note-17-4g": [
   ("نون مصر", "256 جيجا / 6 جيجا رام", 15150, N+"redmi%20note%2017"),
   ("نون مصر", "256 جيجا / 8 جيجا رام", 16190, N+"redmi%20note%2017"),
 ],
 "samsung-galaxy-a37": [
   ("نون مصر", "128 جيجا / 8 جيجا رام، 5G", 21127, N+"samsung%20galaxy%20a37"),
   ("نون مصر", "256 جيجا / 8 جيجا رام، 5G", 24225, N+"samsung%20galaxy%20a37"),
 ],
 "samsung-galaxy-a26-5g": [
   ("نون مصر", "256 جيجا / 8 جيجا رام، 5G", 19954, N+"samsung%20galaxy%20a26"),
 ],
 "xiaomi-redmi-17-5g": [
   ("نون مصر", "256 جيجا / 4 جيجا رام، 5G", 13299, N+"redmi%2017%205g"),
   ("نون مصر", "256 جيجا / 6 جيجا رام، 5G", 14758, N+"redmi%2017%205g"),
 ],
 "honor-x7d-5g": [
   ("نون مصر", "128 جيجا / 6 جيجا رام، 5G", 14202, N+"honor%20x7d%205g"),
   ("نون مصر", "256 جيجا / 8 جيجا رام، 5G", 20899, N+"honor%20x7d%205g"),
 ],
 "realme-c100i": [
   ("نون مصر", "128 جيجا / 4 جيجا رام", 9999, N+"realme%20c100i"),
   ("نون مصر", "64 جيجا / 4 جيجا رام", 9324, N+"realme%20c100i"),
 ],
 "tecno-camon-40": [("نون مصر", "256 جيجا / 8 جيجا رام", 14684, N+"tecno%20camon%2040")],
 "tecno-spark-slim": [("نون مصر", "256 جيجا / 8 جيجا رام", 14424, N+"tecno%20spark%20slim")],
 "infinix-hot-70": [
   ("نون مصر", "128 جيجا / 4+4 جيجا رام", 9799, N+"infinix%20hot%2070"),
   ("نون مصر", "128 جيجا / 6+6 جيجا رام", 11499, N+"infinix%20hot%2070"),
   ("نون مصر", "256 جيجا / 8 جيجا رام", 13999, N+"infinix%20hot%2070"),
 ],
 "vivo-y11d": [
   ("نون مصر", "128 جيجا / 4 جيجا رام", 10430, N+"vivo%20y11d"),
   ("نون مصر", "128 جيجا / 6 جيجا رام", 11775, N+"vivo%20y11d"),
 ],
 "tecno-spark-50": [("نون مصر", "128 جيجا / 6 جيجا رام", 9990, N+"tecno%20spark%2050")],
 "samsung-galaxy-a18": [
   ("نون مصر", "128 جيجا / 4 جيجا رام", 12999, N+"samsung%20galaxy%20a18"),
   ("نون مصر", "128 جيجا / 6 جيجا رام", 13999, N+"samsung%20galaxy%20a18"),
 ],
 # صف واحد بس: التاني كان نفس النسخة بس بيع مختلف، وكان بيفضل بتاريخ قديم.
 "xiaomi-redmi-note-17-5g": [
   ("نون مصر", "256 جيجا / 8 جيجا رام، 5G — أسود", 18113, N+"redmi%20note%2017%205g"),
 ],
 "xiaomi-poco-x8-pro": [("نون مصر", "512 جيجا / 12 جيجا رام، 5G", 41053, N+"poco%20x8%20pro")],
 "realme-15-pro": [("نون مصر", "256 جيجا / 12 جيجا رام، 5G", 28999, N+"realme%2015%20pro")],
 "samsung-galaxy-a36-5g": [("نون مصر", "256 جيجا / 8 جيجا رام", 23850, N+"galaxy%20a36")],
 "infinix-note-60-pro": [("نون مصر", "256 جيجا / 12 جيجا رام، 5G", 24999, N+"infinix%20note%2060%20pro")],
 # لينك المنتج المحفوظ مقطوع وصفحته مش بترجع بيانات منتج: الصف اتشال بدل ما يفضل بتاريخ قديم.
 "honor-x6c": [],
 "xiaomi-redmi-15-4g": [("نون مصر", "256 جيجا / 8 جيجا رام", 14440, N+"xiaomi%20redmi%2015")],
 "xiaomi-poco-x7-pro": [("نون مصر", "512 جيجا / 12 جيجا رام، 5G", 29285, N+"poco%20x7%20pro")],
 "infinix-hot-60i": [("نون مصر", "128 جيجا / 6+6 جيجا رام، 4G", 10199, N+"infinix%20hot%2060i")],
 "samsung-galaxy-a16-4g": [
   ("نون مصر", "128 جيجا / 4 جيجا رام، أسود", 11000, N+"galaxy%20a16", 13199, "16%",
    "https://www.noon.com/egypt-ar/galaxy-a16-dual-sim-4g-black-4gb-ram-128gb-middle-east-version/N70126887V/p/"),
   ("جوميا مصر", "128 جيجا / 4 جيجا رام، أسود", 10899,
    "https://www.jumia.com.eg/galaxy-a16-6.7-128gb4gb-dual-sim-4g-mobile-phone-black-samsung-mpg3850499.html", 13200, "17%",
    "https://www.jumia.com.eg/galaxy-a16-6.7-128gb4gb-dual-sim-4g-mobile-phone-black-samsung-mpg3850499.html"),
 ],
 "samsung-galaxy-s26-plus": [("نون مصر", "256 جيجا / 12 جيجا رام", 65699, N+"samsung%20galaxy%20s26%20plus")],
 "samsung-galaxy-s26-fe": [("نون مصر", "256 جيجا / 8 جيجا رام", 40374, N+"samsung%20galaxy%20s26%20fe")],
 "samsung-galaxy-s25-fe-5g": [("نون مصر", "256 جيجا / 8 جيجا رام", 39122, N+"samsung%20galaxy%20s25%20fe")],
 "samsung-galaxy-z-fold-8-ultra": [("نون مصر", "256 جيجا / 12 جيجا رام", 144444, N+"galaxy%20z%20fold%208%20ultra")],
 "apple-iphone-18-pro": [("نون مصر", "256 جيجا", 109999, N+"iphone%2018%20pro")],
 "apple-iphone-17": [("نون مصر", "256 جيجا، نانو + eSIM", 71999, N+"iphone%2017")],
 "apple-iphone-17-pro": [("نون مصر", "256 جيجا، نانو + eSIM", 85768, N+"iphone%2017%20pro")],
 "apple-iphone-17-pro-max": [("نون مصر", "256 جيجا، نانو + eSIM", 89500, N+"iphone%2017%20pro")],
 "samsung-galaxy-s26": [("نون مصر", "256 جيجا / 12 جيجا رام", 53500, N+"samsung%20galaxy%20s26%20ultra")],
 "samsung-galaxy-s26-ultra": [("نون مصر", "256 جيجا / 12 جيجا رام", 70499, N+"samsung%20galaxy%20s26%20ultra")],
 # مفيش لينك منتج على نون (بحث بس)، فالصف اتشال من الجداول: الصفحة بتفضل على مسار
 # «مش متاح دلوقتي» بالسعر اللي شفناه آخر مرة وتاريخه، ومش بتظهر في أي جدول.
 "xiaomi-redmi-note-15-pro-plus": [],
 "iphone-15": [("نون مصر", "128 جيجا", 50555, N+"iphone%2015")],
 # أوبو وهونر: قراءة جوميا في المتصفح 30 ديسمبر 2026 (صفحات المنتج، ld+json)
 "oppo-a6x-4g": [
   ("جوميا مصر", "64 جيجا / 4 جيجا رام", 9999, "https://www.jumia.com.eg/catalog/?q=oppo+a6x",
    None, None, "https://www.jumia.com.eg/oppo-a6x-dual-sim-4g-4gb-64gb-plum-purple-135405905.html"),
 ],
 "oppo-a6-4g": [
   ("جوميا مصر", "128 جيجا / 4 جيجا رام", 15999, "https://www.jumia.com.eg/catalog/?q=oppo+a6",
    None, None, "https://www.jumia.com.eg/oppo-a6-dual-sim-4g-4gb-128gb-sapphire-blue-135405923.html"),
   ("جوميا مصر", "256 جيجا / 8 جيجا رام", 17499, "https://www.jumia.com.eg/catalog/?q=oppo+a6",
    None, None, "https://www.jumia.com.eg/oppo-a6-dual-sim-4g-8gb-256gb-aurora-gold-135270327.html"),
 ],
 "oppo-a6-pro-5g": [
   ("جوميا مصر", "256 جيجا / 8 جيجا رام", 23940, "https://www.jumia.com.eg/catalog/?q=oppo+a6+pro",
    None, None, "https://www.jumia.com.eg/oppo-oppoa6-pro-8256-5g-134385525.html"),
 ],
 "honor-600": [
   ("جوميا مصر", "256 جيجا / 8 جيجا رام", 29390, "https://www.jumia.com.eg/catalog/?q=honor+600",
    None, None, "https://www.jumia.com.eg/honor-600-5g-dual-sim-8gb-ram-256gb-golden-white-middle-east-version-134845915.html"),
   ("جوميا مصر", "256 جيجا / 12 جيجا رام", 34999, "https://www.jumia.com.eg/catalog/?q=honor+600",
    None, None, "https://www.jumia.com.eg/honor-mobile-600-dual-sim-256gb-12gb-ram-5g-golden-white-134533628.html"),
 ],
 "honor-600-lite": [
   ("جوميا مصر", "128 جيجا / 8 جيجا رام", 19888, "https://www.jumia.com.eg/catalog/?q=honor+600+lite",
    None, None, "https://www.jumia.com.eg/honor-600-lite-8gb-ram-128gb-velvet-black-135280412.html"),
 ],
 "honor-600-pro": [
   ("جوميا مصر", "512 جيجا / 12 جيجا رام", 52222, "https://www.jumia.com.eg/catalog/?q=honor+600+pro",
    None, None, "https://www.jumia.com.eg/honor-600-pro-dual-sim-5g-512gb12gb-black-fit-active-free-135009289.html"),
 ],
}

if __name__ == "__main__":
    specs = json.load(open(os.path.join(ROOT, "data", "specs.json"), encoding="utf-8"))
    ovp = os.path.join(ROOT, "data", "price_overrides.json")
    OVERRIDES = json.load(open(ovp, encoding="utf-8")) if os.path.exists(ovp) else {}
    OVERRIDES = {k: v for k, v in OVERRIDES.items() if not k.startswith("_")}
    out = {}
    for slug, offers in OFFERS.items():
        rec = specs.get(slug)
        if not rec:
            print("  no specs for", slug, "- skipped")
            continue
        rec["offers"] = []
        # A page is about one generation: a row naming the other one is another
        # product and is dropped here, before it can reach any table or the
        # price history. The nightly merge prints what it dropped.
        pg = generation.page_generation(slug, rec.get("name"))
        for t in offers:
            r, v, p, u = t[0], t[1], t[2], t[3]
            if not generation.same_generation(v, pg):
                print("  dropped other-generation row:", slug, r, v)
                continue
            o = {"retailer": r, "variant": v, "price": p, "url": u, "date": BASE_DATE}
            if len(t) > 4 and t[4]:
                o["old_price"] = t[4]
            if len(t) > 5 and t[5]:
                o["discount"] = t[5]
            if len(t) > 6 and t[6]:
                o["product_url"] = t[6]
            rec["offers"].append(o)
        for spec in OVERRIDES.get(slug, []):
            spec = dict(spec)
            if not generation.same_generation(spec.get("variant", ""), pg):
                print("  skipped other-generation override:", slug, spec.get("variant"))
                continue
            spec.setdefault("date", D)
            for o in rec["offers"]:
                if o["retailer"] == spec["retailer"] and o["variant"] == spec["variant"]:
                    for k in ("price", "old_price", "discount", "product_url", "date", "unavailable",
                              "seller", "offers_shelf", "seller_history", "volatile", "volatile_date",
                              "volatile_price", "volatile_window"):
                        if k in spec:
                            # an explicit null clears the field: a discount that no
                            # longer agrees with the price must not stay on the page
                            if spec[k] is None:
                                o.pop(k, None)
                            else:
                                o[k] = spec[k]
                    break
            else:
                print("  override not matched:", slug, spec["variant"])
        # the offer we show for a row must be the cheapest one a buyer can take
        # from that page: when another seller on the same product code is cheaper
        # than the offer the page selects, the row follows the cheaper one, and
        # the link carries that offer's own code.
        for o in rec["offers"]:
            # an offer read on an earlier run is a reference, not a price: it
            # never replaces the figure we read today, it only stays on the page
            # with the date it was read (REFRESH.md, the shelf fallback)
            shelf = [m for m in (o.get("offers_shelf") or [])
                     if m.get("price") and m.get("available", True)
                     and ((not m.get("read")) or m.get("read") == o.get("date"))]
            if not shelf:
                continue
            best = min(shelf, key=lambda x: x["price"])
            if best.get("price") and best["price"] < o["price"] - 0.005:
                o["price"] = best["price"]
                if best.get("seller"):
                    o["seller"] = best["seller"]
                if best.get("returnable") is not None:
                    o["returnable"] = best["returnable"]
                if best.get("code"):
                    o["offer_code"] = best["code"]
            elif not o.get("offer_code"):
                # our own offer is the cheapest on the shelf: the button still has
                # to open THAT offer, not whatever the page picks for the next
                # visitor, so carry the code of the entry we publish
                for m in shelf:
                    if abs(float(m["price"]) - float(o["price"])) < 0.005 and (not o.get("seller") or m.get("seller") == o.get("seller")):
                        if m.get("code"):
                            o["offer_code"] = m["code"]
                        break
        # the headline figure never comes from a row the store stopped listing
        live = [o for o in rec["offers"] if not o.get("unavailable")]
        # A store page can be a shelf: one product code with several sellers on
        # it, each with its own price. The headline is the cheapest offer anyone
        # can actually buy, and it says who that offer belongs to, because on
        # noon the cheapest offer is often not the one the page selects.
        cands = []
        for o in live:
            cands.append((o["price"], o.get("retailer"), o.get("seller"), o.get("product_url"), o.get("returnable"), None))
            for m in (o.get("offers_shelf") or []):
                if m.get("price") and m.get("available", True) and ((not m.get("read")) or m.get("read") == o.get("date")):
                    cands.append((m["price"], o.get("retailer"), m.get("seller"), o.get("product_url"), m.get("returnable"), m.get("code")))
        rec["best_offer"] = None
        if cands:
            price, retailer, seller, url, ret, code = min(cands, key=lambda c: c[0])
            rec["retailer_price"] = price
            rec["best_offer"] = {"price": price, "retailer": retailer, "seller": seller,
                                 "returnable": ret, "code": code, "url": url}
        else:
            rec["retailer_price"] = None
        if slug in UNLISTED:
            rec["unlisted"] = {"last_price": UNLISTED[slug], "date": BASE_DATE}
            rec["offers"] = []
            rec["retailer_price"] = None
        out[slug] = rec
    json.dump(out, open(os.path.join(ROOT, "data", "phones.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("priced models:", len(out), "of", len(OFFERS), "offered")
