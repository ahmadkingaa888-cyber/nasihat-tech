#!/usr/bin/env python3
"""Build the brand hub pages and the price-band pages.

The homepage is the only place these models are listed today, so a search for
«اسعار موبايلات سامسونج» or «موبايل تحت 10000» has no page of ours to land on.
Each hub is a real page: a hand-written intro and description (not a template
sentence with the brand swapped in), the models we can actually price, and a
link to every one of their pages. The model pages link back, so the hub is not
a dead end either way.

A brand with no priced model is skipped: an empty page is worse than no page.
That is why OPPO appears only once its models are priced in the nightly run.
"""
import json, os, html, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import clean, money, HEAD, FOOT, TODAY_AR, public_url, fix_links

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTH = TODAY_AR.split()[1] + " " + TODAY_AR.split()[2]

# slug: (arabic name, brands in data, intro, meta description)
BRANDS = {
    "samsung": ("سامسونج", ["samsung"],
        "سامسونج أكتر ماركة ليها صفحات عندنا، من أرخص جهاز في السوق المصري لحد الـ S Ultra. "
        "الأسعار هنا أقل سعر لقيناه على متجر مصري لكل موديل، ومكتوب جنب كل واحد المتجر وتاريخ آخر قراءة.",
        "أسعار موبايلات سامسونج في مصر، من A07 لحد S26 Ultra، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
    "xiaomi": ("شاومي وريدمي", ["xiaomi", "redmi"],
        "شاومي وريدمي بيتحسبوا ماركة واحدة عند الناس، فجمعناهم في صفحة واحدة. "
        "الريدمي عادة أرخص بنفس المواصفات، والشاومي بتبدأ من الفئة المتوسطة وانت طالع.",
        "أسعار موبايلات شاومي وريدمي في مصر، كل موديل بأقل سعر على متجر مصري وتاريخ آخر قراءة."),
    "infinix": ("إنفينكس", ["infinix"],
        "إنفينكس هي الماركة اللي بتحط أكبر بطارية بأقل سعر، وده اللي بيخليها مطلوبة في مصر. "
        "كل سعر هنا من صفحة منتج على متجر مصري، مش من كارت بحث.",
        "أسعار موبايلات إنفينكس في مصر، هوت ونوت، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
    "realme": ("ريلمي", ["realme"],
        "ريلمي بتغطي الفئة اللي تحت 15 ألف بأجهزة C و Note، وبتنافس إنفينكس على نفس المشترين. "
        "الأرقام دي أقل سعر لكل موديل على متجر مصري، بتاريخ القراءة.",
        "أسعار موبايلات ريلمي في مصر، C و Note، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
    "tecno": ("تكنو", ["tecno"],
        "تكنو بتبيع أكتر في سبارك وكامون، وأسعارها بتتحرك أقل من الماركات الكبيرة. "
        "كل موديل هنا له صفحة فيها المواصفات كاملة والنسخة اللي السعر عليها.",
        "أسعار موبايلات تكنو في مصر، سبارك وكامون، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
    "honor": ("هونر", ["honor"],
        "هونر رجعت للسوق المصري، واللي عندنا بسعر متأكد دلوقتي هو اللي في الجدول تحت. "
        "بنضيف أي موديل أول ما يظهر على متجر بسعر نقدر نقراه.",
        "أسعار موبايلات هونر في مصر، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
    "oppo": ("أوبو", ["oppo"],
        "أوبو من أكتر الماركات اللي بتتدور في مصر، وبنغطيها هنا بنفس الطريقة: سعر من صفحة منتج على متجر مصري، "
        "والمتجر والتاريخ جنب كل رقم.",
        "أسعار موبايلات أوبو في مصر، A ورينو، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
}

# (limit, slug, intro, description)
BANDS = [
    (10000, "mobiles-under-10000",
     "أرخص فئة في السوق المصري. عدد الأجهزة اللي بنقدر نأكد سعرها تحت 10 آلاف قليل، "
     "وعشان كده الصفحة قصيرة: كل جهاز هنا سعره متأكد من صفحة متجر، ومفيش جهاز بينحط بالتخمين.",
     "أرخص موبايلات مصر تحت 10,000 جنيه، كل جهاز بسعر متأكد من صفحة متجر وتاريخ قراءة."),
    (20000, "mobiles-under-20000",
     "الفئة اللي فيها أغلب المشترين: من 10 لـ20 ألف جنيه. هنا هتلاقي أجهزة 5G وبطاريات كبيرة "
     "وكاميرات أحسن، وكل سعر من صفحة منتج على متجر مصري.",
     "موبايلات مصر تحت 20,000 جنيه، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
    (30000, "mobiles-under-30000",
     "من 20 لـ30 ألف بيبدأ الفلاجشيب الرخيص: معالجات أقوى وشاشات AMOLED أحسن. "
     "الأسعار هنا أقل سعر لكل جهاز على متجر مصري، مش متوسط ولا تقدير.",
     "موبايلات مصر تحت 30,000 جنيه، بأقل سعر على متجر مصري وتاريخ كل قراءة."),
]

CSS = """<style>
.hub-tbl{width:100%;border-collapse:collapse}
.hub-tbl th,.hub-tbl td{padding:9px 10px;text-align:right;border-bottom:1px solid rgba(255,255,255,.07);font-size:14px}
.hub-tbl th{font-size:12.5px;color:var(--muted);font-weight:600;background:rgba(255,255,255,.03)}
.hub-tbl .amt{font-weight:700;color:#7fd6a4;white-space:nowrap}
.hub-tbl .m{font-weight:600}
.hub-tbl .dt{white-space:nowrap;color:var(--muted)}
@media (max-width:640px){
 .hub-tbl,.hub-tbl tbody,.hub-tbl tr,.hub-tbl td{display:block;width:auto}
 .hub-tbl thead{display:none}
 .hub-tbl tr{display:flex;flex-wrap:wrap;align-items:baseline;border:1px solid var(--line);border-radius:12px;padding:11px 13px;margin:0 0 9px;background:rgba(255,255,255,.025)}
 .hub-tbl td{border:none;padding:0;text-align:right}
 .hub-tbl td.m{flex:0 0 100%;font-size:15.5px;line-height:1.45;white-space:normal;overflow:visible;word-break:break-word}
 .hub-tbl td.amt{flex:0 0 100%;font-size:19px;margin-top:4px}
 .hub-tbl td.st{flex:0 0 auto;font-size:11.5px;font-weight:400;color:var(--muted);margin-top:6px}
 .hub-tbl .sel{display:none}
 .hub-tbl td.dt{flex:0 0 auto;font-size:11.5px;font-weight:400;color:var(--muted);margin-top:6px;margin-inline-start:5px}
 .hub-tbl td.dt::before{content:"· آخر قراءة "}
}
.hub-links{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0;padding:0;list-style:none}
.hub-links a{display:inline-block;padding:7px 11px;border:1px solid var(--line);border-radius:9px;font-size:13px;color:var(--text)}
</style>"""


def dated(r):
    ds = [o.get("date") for o in (r.get("offers") or []) if o.get("date")]
    return max(ds) if ds else ""


def dated_short(r):
    """Same date without the year when it is the current year: the column is narrow."""
    d = dated(r)
    parts = d.split()
    if len(parts) == 3 and parts[2] == TODAY_AR.split()[2]:
        return " ".join(parts[:2])
    return d


_AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
         "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def _dkey(d):
    p = (d or "").split()
    if len(p) == 3 and p[1] in _AR_M:
        return (int(p[2]), _AR_M.index(p[1]), int(p[0]))
    return (0, 0, 0)


def page(slug, title, desc, h1, intro, rows, cross_title, cross):
    tr = []
    for price, s, r in rows:
        bo = r.get("best_offer") or {}
        store = bo.get("retailer") or ""
        seller = bo.get("seller") or ""
        who = store + (f" · {seller}" if seller and seller not in store else "")
        tail = f" · {seller}" if seller and seller not in store else ""
        tr.append(f'<tr><td class="m"><a href="phone-{s}.html">{html.escape(clean(r["name"]))}</a></td>'
                  f'<td class="amt">{money(price)} ج.م</td>'
                  f'<td class="st">{html.escape(store)}<span class="sel">{html.escape(tail)}</span></td>'
                  f'<td class="dt">{html.escape(dated_short(r))}</td></tr>')
    # The header states the date most rows in the table were read on (ties go to
    # the older day). One stuck row must not make a fresh table look months old;
    # that row still shows its own date in its own column.
    _ds = [dated(r) for _p, _s, r in rows if dated(r)]
    if _ds:
        from collections import Counter as _C
        _cnt = _C(_ds)
        _top = max(_cnt.values())
        newest = min([d for d, c in _cnt.items() if c == _top], key=_dkey)
    else:
        newest = ""
    body = (f'<section class="hero"><h1>{html.escape(h1)}</h1><p>{html.escape(intro)}</p></section>'
            f'<section class="page"><h2>الأجهزة والأسعار</h2>'
            f'<p style="font-size:13.5px;color:var(--muted)">مرتب من الأرخص للأغلى. السعر أقل سعر لقيناه على متجر مصري يوم {html.escape(newest or TODAY_AR)}.</p>'
            f'<table class="hub-tbl"><thead><tr><th>الموبايل</th><th>أقل سعر</th>'
            f'<th class="st">المتجر</th><th class="dt">آخر قراءة</th></tr></thead>'
            f'<tbody>{"".join(tr)}</tbody></table>'
            f'<p style="font-size:13px;color:var(--muted);margin-top:10px">السعر المعتمد هو اللي على صفحة المتجر وقت الشراء. '
            f'كل جهاز في الجدول له صفحة فيها النسخة والتاريخ والمواصفات كاملة.</p></section>'
            f'<section class="page"><h2>{html.escape(cross_title)}</h2>'
            f'<ul class="hub-links">{"".join(cross)}</ul></section>')
    head = HEAD.format(title=title, desc=desc, canon=public_url(slug + ".html"))
    head = head.replace("</head>", CSS + "\n</head>", 1)
    open(os.path.join(ROOT, slug + ".html"), "w", encoding="utf-8").write(fix_links(head + body + FOOT))


def build():
    d = json.load(open(os.path.join(ROOT, "data", "phones.json"), encoding="utf-8"))
    priced = [(r["retailer_price"], s, r) for s, r in d.items() if r.get("retailer_price")]
    made = []

    band_links = "".join(
        f'<li><a href="/{slug}">تحت {money(lim)} جنيه</a></li>' for lim, slug, _i, _d in BANDS
    ) + '<li><a href="/compare-best-under-15000">تحت 15,000 جنيه (مقارنة كاملة)</a></li>'

    for slug, (ar, brands, intro, desc) in BRANDS.items():
        rows = sorted([x for x in priced if (x[2].get("brand") or "").lower() in brands])
        if not rows:
            print(f"skip {slug}: no priced model")
            continue
        intro_use = intro
        if slug == "honor":
            # one sentence per series, and only while it is true: the 400 line is
            # out of stock at Jumia, so it has no price here yet; the 600 line now
            # has models in the table, so nothing is said about it.
            has400 = any("400" in (x[2].get("name") or "") for x in rows)
            has600 = any("600" in (x[2].get("name") or "") for x in rows)
            extra = []
            if not has400:
                extra.append("سلسلة 400 مش متوفرة على جوميا دلوقتي، فمفيش عليها سعر عندنا.")
            if not has600:
                extra.append("سلسلة 600 لسه مفيش عليها سعر عندنا.")
            if extra:
                intro_use = intro + " " + " ".join(extra)
        page(f"brand-{slug}",
             f"أسعار موبايلات {ar} في مصر ({MONTH}) | نصيحة تك",
             desc,
             f"أسعار موبايلات {ar} في مصر",
             intro_use, rows,
             "فئات سعرية",
             [band_links] and [f'<li><a href="/{s}">تحت {money(l)} جنيه</a></li>' for l, s, _i, _dd in BANDS]
             + ['<li><a href="/compare-best-under-15000">تحت 15,000 جنيه (مقارنة كاملة)</a></li>',
                '<li><a href="/#phones">كل الموبايلات بأسعارها</a></li>'])
        made.append(f"brand-{slug}")

    brand_links = "".join(f'<li><a href="/brand-{b}">{BRANDS[b][0]}</a></li>' for b in BRANDS
                          if any((x[2].get("brand") or "").lower() in BRANDS[b][1] for x in priced))
    for lim, slug, intro, desc in BANDS:
        rows = sorted([x for x in priced if x[0] < lim])
        if not rows:
            print(f"skip {slug}: nothing under {lim}")
            continue
        page(slug,
             f"موبايلات تحت {money(lim)} جنيه في مصر ({MONTH}) | نصيحة تك",
             desc,
             f"موبايلات تحت {money(lim)} جنيه في مصر",
             intro, rows,
             "شوف كمان",
             [brand_links, '<li><a href="/compare-best-under-15000">مقارنة تحت 15,000 جنيه</a></li>',
              '<li><a href="/offers">عروض المتاجر</a></li>'])
        made.append(slug)
    print("hubs built:", len(made), made)


if __name__ == "__main__":
    build()
