#!/usr/bin/env python3
"""Render offers.html — every store discount we actually saw on a store page.

Only offers whose listing carried the store's own crossed-out price and its own
advertised percentage appear here. Nothing is computed by comparing one store
with another.
"""
import json, os, re, html
import build

ROOT = build.ROOT


def disc_num(s):
    m = re.search(r"(\d+)", str(s or ""))
    return int(m.group(1)) if m else 0


def main():
    data = json.load(open(os.path.join(ROOT, "data", "phones.json"), encoding="utf-8"))
    rows = []
    for slug, r in data.items():
        name = build.clean(r["name"])
        for of in r.get("offers") or []:
            if not of.get("old_price") or not of.get("discount"):
                continue
            rows.append({
                "slug": slug, "name": name, "retailer": of["retailer"],
                "variant": of["variant"], "price": of["price"],
                "old": of["old_price"], "disc": str(of["discount"]),
                "dn": disc_num(of["discount"]), "date": of["date"],
                "link": of.get("product_url") or of["url"],
                "product": bool(of.get("product_url")),
            })
    rows.sort(key=lambda x: (-x["dn"], x["price"]))
    saved = sum(x["old"] - x["price"] for x in rows)

    o = [build.HEAD.format(
        title="عروض الموبايلات في مصر | نصيحة تك",
        desc="خصومات المتاجر المصرية على الموبايلات، بنسبة كل متجر كما هي على صفحته، مع السعر قبل الخصم وبعده.",
        canon=build.public_url("offers.html"))]
    o.append('<div class="crumbs"><a href="index.html">الرئيسية</a><span>›</span>عروض</div>')
    o.append('<section class="hero"><h1>عروض الموبايلات في مصر</h1>'
             f'<p>كل خصم هنا مأخوذ من صفحة المتجر نفسه: السعر القديم مشطوب، والنسبة اللي المتجر كاتبها. '
             f'عدد العروض المتأكد منها: {len(rows)} عرض على {len({r["slug"] for r in rows})} موبايل.</p></section>')
    o.append(build.AD.format(slot="offers-top"))

    if not rows:
        o.append('<section class="page"><p class="note">مفيش عروض متأكد منها دلوقتي.</p></section>')
    else:
        o.append('<section class="page"><h2>أقوى العروض</h2><div class="offers-list">')
        for x in rows:
            label = "شوف العرض عند المتجر" if x["product"] else "صفحة المتجر"
            o.append('<div class="store-card offer-card">'
                     f'<div class="sc-name">{html.escape(x["name"])}</div>'
                     f'<div class="sc-var">{html.escape(x["retailer"])} — {html.escape(x["variant"])}</div>'
                     f'<div class="sc-price"><span class="amt">{build.money(x["price"])} ج.م</span> '
                     f'<s>{build.money(x["old"])}</s> <span class="pc">{html.escape(x["disc"])}</span></div>'
                     f'<div class="sc-date" style="font-size:12.5px;color:var(--muted)">السعر من {html.escape(x["date"])}</div>'
                     f'<a class="btn sc-btn" href="{html.escape(x["link"])}" rel="nofollow noopener" target="_blank">{label}</a>'
                     f'<a class="offer-page" href="phone-{x["slug"]}.html">كل أسعار ومواصفات {html.escape(x["name"])} ←</a>'
                     '</div>')
        o.append('</div></section>')
        o.append('<section class="page"><h2>إزاي بنحسب الخصم</h2>'
                 '<p>إحنا مش بنحسب نسبة الخصم بنفسنا. النسبة اللي بتشوفها هي اللي المتجر كاتبها على صفحته '
                 'جنب السعر المشطوب، ومش بنقارن سعر متجر بسعر متجر تاني عشان نطلع نسبة. '
                 'ولو المتجر مش كاتب نسبة، بنعرض السعر القديم من غير نسبة.</p></section>')
        o.append('<section class="page"><h2>قبل ما تشتري</h2>'
                 f'<p>مجموع الفرق بين السعر القديم والحالي في الصفحة دي {build.money(saved)} جنيه، '
                 'بس ده مش معناه إن كل العروض دي هتوفرلك المبلغ ده. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء، '
                 'والعروض بتخلص أو تتغير من غير إشعار.</p></section>')

    o.append(build.AD.format(slot="offers-mid"))
    o.append('<section class="page"><h2>شوف كمان</h2><ul>'
             '<li><a href="index.html#phones">كل الموبايلات بأسعارها</a></li>'
             '<li><a href="compare-best-under-15000.html">أفضل موبايل تحت 15 ألف جنيه في مصر</a></li></ul></section>')
    o.append('<section class="page" id="comments"><h2>التعليقات</h2>'
             '<div class="comments-section" dir="rtl"><div id="hakanai-connect"></div></div></section>')
    o.append('<script async src="https://connect.hakanai.io/embed.js" '
             'data-key="cdad63ce-0a7d-4ebc-b60d-4b6b93ad2c00" data-page-id="offers" data-theme="dark"></script>')
    o.append('<script src="ar-comments.js" defer></script>')
    o.append(build.FOOT)
    open(os.path.join(ROOT, "offers.html"), "w", encoding="utf-8").write(build.fix_links("\n".join(o)))
    print(f"offers.html: {len(rows)} offers")


if __name__ == "__main__":
    main()
