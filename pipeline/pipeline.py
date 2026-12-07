#!/usr/bin/env python3
"""Nasiha Tech ingestion pipeline.

Steps
  catalog : pull mobilemasr ar-EG sitemap -> data/catalog.json (all guide slugs)
  specs   : fetch guide pages for a model list -> data/raw/<slug>.html
  parse   : parse raw pages -> data/specs.json
  prices  : B.TECH search + product page -> data/prices.json (retailer price, real fetch)
  build   : merge -> data/phones.json + generated index.html / phone.html

Rules baked in: a price is only written when a retailer page was actually fetched.
Otherwise the record carries price: null and the page says the price is unconfirmed.
"""
import json, os, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TODAY = "2026-12-06"

def get(url, timeout=30):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "ar,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")

def catalog():
    os.makedirs(DATA, exist_ok=True)
    xml = get("https://mobilemasr.com/__sitemap__/ar-EG.xml", timeout=60)
    slugs = re.findall(r"<loc>https://mobilemasr\.com/guide/([^<]+)</loc>", xml)
    out = sorted(set(slugs))
    with open(os.path.join(DATA, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump({"fetched": TODAY, "source": "https://mobilemasr.com/__sitemap__/ar-EG.xml",
                   "count": len(out), "slugs": out}, f, ensure_ascii=False, indent=1)
    print("catalog:", len(out), "guide pages")

def specs(slugs, workers=6):
    os.makedirs(RAW, exist_ok=True)
    def one(slug):
        path = os.path.join(RAW, slug + ".html")
        if os.path.exists(path) and os.path.getsize(path) > 20000:
            return slug, "cached"
        try:
            html = get("https://mobilemasr.com/guide/" + slug)
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
            return slug, "ok"
        except Exception as e:
            return slug, "fail:" + str(e)[:60]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for slug, st in ex.map(one, slugs):
            if st != "ok" and st != "cached":
                print("  ", slug, st)
    print("specs fetched:", len(os.listdir(RAW)))

SPEC_LABELS = ["الشاشة", "حجم الشاشة", "تقنية الشاشة", "دقة الشاشة", "المعالج", "عدد أنوية المعالج",
    "معالج الرسوميات", "مساحة الذاكرة الداخلية + مساحة الرام", "نظام التشغيل", "الكاميرا الأولى + فتحة العدسة",
    "قدرة البطارية", "الشحن السريع", "وزن الموبايل", "تاريخ الإصدار", "الألوان المتاحة في مصر",
    "شبكات الموبايل", "نوع البطارية", "البلوتوث", "مقاومة الماء والغبار"]

def parse_slug(slug):
    path = os.path.join(RAW, slug + ".html")
    if not os.path.exists(path):
        return None
    h = open(path, encoding="utf-8", errors="ignore").read()
    rec = {"slug": slug, "source": "https://mobilemasr.com/guide/" + slug, "fetched": TODAY}
    m = re.search(r"<h1[^>]*>([^<]{3,140})</h1>", h)
    rec["name"] = re.sub(r"\\s+", " ", m.group(1)).strip() if m else slug
    d = re.search(r"تاريخ الإصدار:\\s*([0-9]{4}-[0-9]{2}-[0-9]{2})", h)
    rec["release"] = d.group(1) if d else None
    p = re.search(r"جديد يبدأ من</span><span[^>]*>([0-9,]+)", h)
    rec["source_price"] = int(p.group(1).replace(",", "")) if p else None
    specs = {}
    for label, val in re.findall(r">\\s*([^<>:]{2,50}):\\s*</span>\\s*<span[^>]*>([^<]{1,200})</span>", h):
        label, val = label.strip(), re.sub(r"\\s+", " ", val).strip()
        if label in SPEC_LABELS and label not in specs and val:
            specs[label] = val
    rec["specs"] = specs
    return rec

def parse(slugs):
    out = {}
    for s in slugs:
        r = parse_slug(s)
        if r and r["specs"]:
            out[s] = r
    with open(os.path.join(DATA, "specs.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("parsed:", len(out), "with specs")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "catalog":
        catalog()
    elif cmd == "specs":
        catalog_data = json.load(open(os.path.join(DATA, "catalog.json"), encoding="utf-8"))
        want = sys.argv[2:] or catalog_data["slugs"][:20]
        specs(want)
        parse(want)
    elif cmd == "parse":
        catalog_data = json.load(open(os.path.join(DATA, "catalog.json"), encoding="utf-8"))
        parse(catalog_data["slugs"])
