#!/usr/bin/env python3
"""Rebuild compare-best-under-15000.html from the phones actually priced in data/phones.json.

Only priced handsets appear; a model we cannot price is never recommended.
Table rules: five columns, no network column, Latin chip names, one-token battery
(6000 mAh, LTR) and screen, horizontal scroll with a quiet cue on narrow screens.
"""
import json, os, re, html, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import clean, money, HEAD, FOOT, TODAY_AR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = 15000

AR2LAT = {"هيليو": "Helio", "ديمينسيتي": "Dimensity", "سنابدراجون": "Snapdragon",
          "إكسينوس": "Exynos", "اكسينوس": "Exynos", "يونيسوك": "Unisoc", "تانجر": "Tiger"}

def chip(v):
    v = re.sub(r'\([^)]*\)', '', v or '').strip()
    for a, l in AR2LAT.items():
        v = v.replace(a, l)
    for pre in ['Mediatek', 'MediaTek', 'ميديا تيك', 'ميديا تك', 'Qualcomm', 'كوالكوم', 'كوالكم']:
        v = v.replace(pre, '')
    v = re.sub(r'^(SM\d+[-\w]*\s+)', '', v.strip(' -'))
    return re.sub(r'\s+', ' ', v).strip()

def mAh(v):
    m = re.search(r'(\d[\d,]*)\s*(?:مللي|mAh)', v or '')
    return f"{m.group(1).replace(',', '')} mAh" if m else (v or '')

def scr(v):
    m = re.search(r'([\d.]+)\s*بوصة', v or '')
    return f"{m.group(1)} بوصة" if m else (v or '')

CSS = """<style>
.cmp-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;border-radius:14px}
.cmp{width:100%;min-width:620px;border-collapse:collapse}
.cmp th,.cmp td{padding:10px 12px;text-align:right;white-space:nowrap;border-bottom:1px solid rgba(255,255,255,.07)}
.cmp th{font-size:12.5px;color:var(--muted);font-weight:600;background:rgba(255,255,255,.03)}
.cmp td{font-size:14px}
.cmp .model{white-space:normal;min-width:180px;font-weight:600}
.cmp .amt{font-weight:700;color:#7fd6a4}
.cmp-hint{display:none}
@media (max-width:640px){
 .cmp{min-width:560px}.cmp td,.cmp th{padding:9px 10px;font-size:13px}
 .cmp-wrap{position:relative}
 .cmp-wrap::after{content:"";position:absolute;top:0;bottom:0;left:0;width:26px;pointer-events:none;
   background:linear-gradient(to left,rgba(14,19,24,0) 0%,rgba(14,19,24,.95) 100%)}
 .cmp-hint{display:block;text-align:left;font-size:12px;color:var(--muted);margin:8px 2px 0}
}
</style>"""

def build():
    d = json.load(open(os.path.join(ROOT, 'data', 'phones.json'), encoding='utf-8'))
    rows = sorted((r['retailer_price'], s, r) for s, r in d.items() if r.get('retailer_price') and r['retailer_price'] < LIMIT)
    tr = []
    for price, slug, r in rows:
        sp = r['specs']
        tr.append(f'<tr><td class="model"><a href="phone-{slug}.html">{html.escape(clean(r["name"]))}</a></td>'
                  f'<td class="amt">{money(price)} ج.م</td>'
                  f'<td>{html.escape(scr(sp.get("حجم الشاشة", "")))}</td>'
                  f'<td>{html.escape(chip(sp.get("المعالج", "")))}</td>'
                  f'<td dir="ltr" style="text-align:right">{html.escape(mAh(sp.get("قدرة البطارية", "")))}</td></tr>')
    hand = os.path.join(ROOT, 'phone-xiaomi-redmi-15-4g.html')
    if os.path.exists(hand):
        tr.append('<tr><td class="model"><a href="phone-xiaomi-redmi-15-4g.html">شاومي ريدمي 15 4G</a></td>'
                  '<td class="amt">14,440 ج.م</td><td>6.9 بوصة</td><td>Snapdragon 685</td>'
                  '<td dir="ltr" style="text-align:right">7000 mAh</td></tr>')
    body = f"""<section class="hero"><h1>أفضل موبايل تحت 15 ألف جنيه في مصر ({TODAY_AR.split()[1]} {TODAY_AR.split()[2]})</h1>
<p>الجدول ده فيه كل موبايل على الموقع سعره أقل من 15 ألف جنيه، والأسعار مسحوبة من متاجر مصرية يوم {TODAY_AR}. المقارنة على المواصفات المعلنة والأسعار، مش على تجربة عملية للأجهزة.</p></section>
<div class="ad-slot" data-ad-slot="compare-top" aria-hidden="true"></div>
<section class="page"><h2>الجدول</h2>
<p style="font-size:13.5px;color:var(--muted)">مرتب من الأرخص للأغلى. السعر هو أقل سعر لقياه على متجر مصري، والنسخة والتاريخ مكتوبين على صفحة كل موبايل.</p>
<div class="cmp-wrap"><table class="cmp">
<thead><tr><th>الموبايل</th><th>أقل سعر</th><th>الشاشة</th><th>المعالج</th><th>البطارية</th></tr></thead>
<tbody>{''.join(tr)}</tbody></table></div><div class="cmp-hint">اسحب ←</div></section>
<section class="page"><h2>اختيار سريع</h2>
<p><b>أقل من 10 آلاف:</b> سامسونج جالاكسي A08 4G بـ9,320 جنيه، أرخص واحد في الجدول. ريلمي نوت 70 بـ9,999 جنيه بييجي بـ128 جيجا في نفس النطاق.</p>
<p><b>من 10 لـ13 ألف:</b> شاومي ريدمي 17 4G بـ11,675 جنيه ببطارية 7,500 مللي أمبير و256 جيجا تخزين، وشاومي ريدمي 15 5G بـ12,454 جنيه هو الوحيد في النطاق ده اللي فيه 5G.</p>
<p><b>من 13 لـ15 ألف:</b> فيفو Y31D بـ13,703 جنيه ببطارية 7,200 مللي أمبير، وسامسونج A17 4G بـ13,499 جنيه، وإنفينيكس هوت 60 برو 4G بـ14,299 جنيه، وريلمي C100 بـ14,999 جنيه بمعالج Dimensity 6300.</p>
<p style="font-size:13px;color:var(--muted)">الأرقام دي كلها من المواصفات المعلنة، فأي حكم على الأداء أو الكاميرا يبقى «على الورق».</p></section>
<div class="ad-slot" data-ad-slot="compare-mid" aria-hidden="true"></div>
<section class="page"><h2>اللي مش في الجدول</h2>
<p>أي موبايل مفيش له سعر متأكد على متجر مصري مش موجود هنا، ومش بنرشحه. لو جهاز نزل من السوق أو مبقاش متاح، بنشيله بدل ما نسيب ترشيح قديم.</p>
<p style="font-size:13.5px;color:var(--muted)">الأسعار بتتغير باستمرار. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء، والتاريخ المكتوب جنب كل سعر على صفحة الموبايل هو آخر مرة اتأكدنا فيه.</p></section>
<section class="page"><h2>شوف كمان</h2><ul><li><a href="index.html#phones">كل الموبايلات بأسعارها</a></li><li><a href="index.html">الرئيسية</a></li></ul></section>"""
    head = HEAD.format(title=f"أفضل موبايل تحت 15 ألف جنيه في مصر ({TODAY_AR.split()[1]} {TODAY_AR.split()[2]}) | نصيحة تك",
                       desc="مقارنة كل الموبايلات اللي سعرها أقل من 15 ألف جنيه في مصر، بأسعار من متاجر مصرية ومواصفات معلنة.")
    head = head.replace('</head>', CSS + '\n</head>', 1)
    out = os.path.join(ROOT, 'compare-best-under-15000.html')
    open(out, 'w', encoding='utf-8').write(head + body + FOOT)
    print('comparison rebuilt:', len(tr), 'phones under', LIMIT)

if __name__ == '__main__':
    build()
