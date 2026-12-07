#!/usr/bin/env python3
"""Parse cached mobilemasr guide pages into data/specs.json (specs only, no prices)."""
import json, os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
LABELS = ["الشاشة","حجم الشاشة","تقنية الشاشة","دقة الشاشة","المعالج","عدد أنوية المعالج","معالج الرسوميات",
"مساحة الذاكرة الداخلية + مساحة الرام","نظام التشغيل","الكاميرا الأولى + فتحة العدسة","قدرة البطارية","الشحن السريع",
"وزن الموبايل","تاريخ الإصدار","الألوان المتاحة في مصر","شبكات الموبايل","نوع البطارية","البلوتوث",
"مقاومة الماء والغبار","الكاميرا الثانية + فتحة العدسة","الشحن اللاسلكي","نسبة استحواذ الشاشة بالنسبة للموبايل",
"كثافة البيكسل في الشاشة","سنة إصدار الموبايل","عدد الكاميرات الخلفية","الكاميرا الأمامية"]

SPAN = re.compile(r'>\s*([^<>:]{2,50}):\s*</span>\s*<span[^>]*>([^<]{1,200})</span>')
H1 = re.compile(r'<h1[^>]*>([^<]{3,140})</h1>')
REL = re.compile(r'تاريخ الإصدار:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})')
REF = re.compile(r'جديد يبدأ من</span><span[^>]*>([0-9,]+)')

def one(path):
    slug = os.path.basename(path)[:-5]
    h = open(path, encoding="utf-8", errors="ignore").read()
    specs = {}
    for lab, val in SPAN.findall(h):
        lab = lab.strip(); val = re.sub(r'\s+', ' ', val).strip()
        if lab in LABELS and lab not in specs and val:
            specs[lab] = val
    m = H1.search(h)
    name = re.sub(r'\s+', ' ', m.group(1)).strip() if m else slug
    rel = REL.search(h); ref = REF.search(h)
    return slug, {"slug": slug, "name": name, "brand": slug.split('-')[0], "specs": specs,
                  "release": rel.group(1) if rel else None,
                  "source_price": int(ref.group(1).replace(',', '')) if ref else None,
                  "spec_source": "https://mobilemasr.com/guide/" + slug,
                  "fetched": "2026-12-06"}

if __name__ == "__main__":
    out = {}
    for p in glob.glob(os.path.join(RAW, "*.html")):
        slug, rec = one(p)
        if len(rec["specs"]) >= 5:
            out[slug] = rec
    extra_path = os.path.join(ROOT, "data", "specs_extra.json")
    if os.path.exists(extra_path):
        out.update(json.load(open(extra_path, encoding="utf-8")))
    json.dump(out, open(os.path.join(ROOT, "data", "specs.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("parsed with specs:", len(out), "of", len(glob.glob(os.path.join(RAW, '*.html'))))
    for k in sorted(out)[:6]:
        print("  ", k, len(out[k]["specs"]), out[k]["name"][:40])
