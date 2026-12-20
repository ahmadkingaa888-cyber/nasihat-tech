#!/usr/bin/env python3
"""Render our own price-history readings on a phone page.

Everything here comes from data/price_history.json, which only holds prices we
read off a retailer's own page. No estimate, no interpolation, no "average
market price": if the file has one reading for a variant, that variant is not
shown, and a variant with no movement is described as flat instead of being
given a made-up trend.
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "data", "price_history.json")
GATE = os.path.join(ROOT, "data", "price_history_pages.json")

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
MIN_READINGS = 2      # one reading is not a history
SHOWN_OPEN = 3        # on a phone, a 4th variant opens on tap; nothing is dropped


def _load():
    hist = {}
    if os.path.exists(HIST):
        hist = json.load(open(HIST, encoding="utf-8"))
    excluded = set()
    if os.path.exists(GATE):
        excluded = set(json.load(open(GATE, encoding="utf-8")).get("exclude", []))
    return hist, excluded


HIST, EXCLUDED = _load()


def fmt(v):
    """Exact figure, thousand-separated, no invented rounding."""
    if isinstance(v, float) and v != int(v):
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    return f"{int(round(v)):,}"


def ar_day(iso):
    """'2026-12-13' -> '13 ديسمبر'."""
    try:
        y, m, d = iso.split("-")
        return f"{int(d)} {AR_MONTHS[int(m) - 1]}"
    except Exception:
        return iso


def span_days(rows):
    try:
        import datetime as dt
        a = dt.date.fromisoformat(rows[0]["date"])
        b = dt.date.fromisoformat(rows[-1]["date"])
        return (b - a).days + 1
    except Exception:
        return None


def variants(slug):
    """Per-variant series, oldest first, variants with real history only."""
    rows = HIST.get(slug) or []
    # Sellers were only recorded from 20 Dec 2026. An older reading carries no
    # seller, so it inherits the one seller we know for that row when there is
    # exactly one: that keeps one continuous line. Where two sellers are known
    # for the same row the sellerless past stays its own series, because a line
    # between two sellers' prices is exactly what we must not draw.
    known = {}
    for r in rows:
        if r.get("seller"):
            known.setdefault((r["retailer"], r["variant"]), set()).add(r["seller"])
    by = {}
    for r in rows:
        seller = r.get("seller")
        if not seller:
            ks = known.get((r["retailer"], r["variant"])) or set()
            if len(ks) == 1:
                seller = next(iter(ks))
        by.setdefault((r["retailer"], r["variant"], seller), []).append(r)
    out = []
    for (retailer, variant, seller), rs in by.items():
        rs.sort(key=lambda x: x["date"])
        if len(rs) < MIN_READINGS:
            continue
        out.append({"retailer": retailer, "variant": variant, "seller": seller, "rows": rs})
    out.sort(key=lambda v: (-len(v["rows"]), v["rows"][-1]["price"]))
    return out


NB = "\u00a0"

import generation as _gen


def generation(text):
    return _gen.generation(text)


def page_generation(slug, name=None):
    return _gen.page_generation(slug, name)


def same_generation(variant, page_gen):
    return _gen.same_generation(variant, page_gen)


def variants(slug):
    """Per-variant series, oldest first, variants with real history only."""
    rows = HIST.get(slug) or []
    # Sellers were only recorded from 20 Dec 2026. An older reading carries no
    # seller, so it inherits the one seller we know for that row when there is
    # exactly one: that keeps one continuous line. Where two sellers are known
    # for the same row the sellerless past stays its own series, because a line
    # between two sellers' prices is exactly what we must not draw.
    known = {}
    for r in rows:
        if r.get("seller"):
            known.setdefault((r["retailer"], r["variant"]), set()).add(r["seller"])
    by = {}
    for r in rows:
        seller = r.get("seller")
        if not seller:
            ks = known.get((r["retailer"], r["variant"])) or set()
            if len(ks) == 1:
                seller = next(iter(ks))
        by.setdefault((r["retailer"], r["variant"], seller), []).append(r)
    out = []
    for (retailer, variant, seller), rs in by.items():
        rs.sort(key=lambda x: x["date"])
        if len(rs) < MIN_READINGS:
            continue
        out.append({"retailer": retailer, "variant": variant, "seller": seller, "rows": rs})
    out.sort(key=lambda v: (-len(v["rows"]), v["rows"][-1]["price"]))
    return out


NB = "\u00a0"

# A page is about one generation of a handset, so a row from the other
# generation is not one of its versions. The test runs on the variant label
# itself, before anything is grouped by storage and RAM: a 4G page never lists
# a 5G row, whatever the storage figure says.
_G5 = re.compile(r"(?<![0-9A-Za-z])5G(?![0-9A-Za-z])", re.I)
_G4 = re.compile(r"(?<![0-9A-Za-z])4G(?![0-9A-Za-z])", re.I)


def generation(text):
    """'5g', '4g', 'both' or None (the label says nothing about generation)."""
    t = text or ""
    five, four = bool(_G5.search(t)), bool(_G4.search(t))
    if five and four:
        return "both"
    if five:
        return "5g"
    if four:
        return "4g"
    return None


def page_generation(slug, name=None):
    """The page's own generation, from the slug first, then the model name."""
    g = generation((slug or "").replace("-", " "))
    return g or generation(name)


def same_generation(variant, page_gen):
    """Keep neutral labels and the page's own generation; drop the other one."""
    g = generation(variant)
    if not page_gen or not g or g == "both":
        return True
    return g == page_gen

# Styles are inline on purpose: style.css is linked with a fixed ?v=, so editing
# it would not reach cached browsers. Nothing here is a design token we own.
LI = ('style="background:var(--bg2);border:1px solid var(--line);border-radius:9px;'
      'padding:10px 12px;margin:0 0 8px;font-size:14px;line-height:1.85"')
VB = 'style="display:block;font-weight:700;color:var(--accent);font-size:13px;margin-bottom:3px"'
BW = 'style="color:var(--price);font-weight:800"'
LW = 'style="color:var(--warn);font-weight:700"'
UL = 'style="list-style:none;padding:0;margin:0 0 12px"' 


def _sentence(v):
    """Two short lines: what moved, and the lowest price we actually saw."""
    rs = v["rows"]
    # name the seller, not the marketplace, so the sentence matches its heading
    who = v.get("seller") or v["retailer"]
    first, last = rs[0], rs[-1]
    low = min(rs, key=lambda x: (x["price"], x["date"]))
    if len({r["price"] for r in rs}) == 1:
        return (f"ثابت عند <b {BW}>{fmt(last['price'])}</b>{NB}جنيه من{NB}{ar_day(first['date'])} "
                f"لحد{NB}{ar_day(last['date'])} عند {who}، وهو أقل سعر شوفناه.")
    diff = last["price"] - first["price"]
    word = "زيادة" if diff > 0 else "نزول"
    return (f"من <b {BW}>{fmt(first['price'])}</b>{NB}جنيه يوم{NB}{ar_day(first['date'])} "
            f"لـ{NB}<b {BW}>{fmt(last['price'])}</b>{NB}جنيه يوم{NB}{ar_day(last['date'])}، "
            f"{word} {fmt(abs(diff))}{NB}جنيه. أقل سعر شوفناه "
            f"<span {LW}>{fmt(low['price'])}</span>{NB}جنيه عند {who} "
            f"يوم{NB}{ar_day(low['date'])}.")


def pair_line(slug, offers):
    """Gap between two variants a store lists now, same model line only.

    Only offers carrying the page's newest date count: an older reading is not
    today's price, and pairing it would compare a stale figure with a fresh one.
    Offers are also kept within the same 5G/4G line, so a 4G price is never put
    next to a 5G one.
    """
    if not offers:
        return ""
    import datetime as _dt
    AR = {m: i + 1 for i, m in enumerate(AR_MONTHS)}

    def _key(o):
        try:
            d, m, y = str(o.get("date", "")).replace("،", " ").split()
            return _dt.date(int(y), AR[m], int(d))
        except Exception:
            return _dt.date(1970, 1, 1)

    newest = max(_key(o) for o in offers)
    fresh = [o for o in offers if _key(o) == newest]
    by = {}
    for o in fresh:
        is5g = "5G" in (o.get("variant") or "")
        by.setdefault((o["retailer"], is5g), []).append(o)
    best = None
    for (retailer, is5g), os_ in by.items():
        if len(os_) < 2:
            continue
        os_.sort(key=lambda o: o["price"])
        gap = os_[1]["price"] - os_[0]["price"]
        if gap <= 0:
            continue
        if best is None or gap > best[0]:
            best = (gap, retailer, os_[0], os_[1])
    if not best:
        return ""
    gap, retailer, a, b = best
    return (f'<p style="font-size:13.5px;color:var(--muted);margin:0">فرق النسختين عند {retailer} دلوقتي: '
            f'{a["variant"]} بـ{NB}{fmt(a["price"])}{NB}جنيه، و{b["variant"]} بـ{NB}{fmt(b["price"])}{NB}جنيه، '
            f'يعني {fmt(gap)}{NB}جنيه زيادة.</p>')


CUR = ('style="font-size:11px;border:1px solid var(--accent);color:var(--accent);'
       'border-radius:4px;padding:0 5px;margin-inline-start:6px;font-weight:700"')
SUB = 'style="display:block;font-size:12.5px;color:var(--muted);margin:1px 0 3px"'


def _item(v, current=False):
    """One seller's series as its own block: who sold it, and over which days.

    A row can carry more than one seller's line (the shelf changed hands), and
    two names strung together read like one odd shop. So the seller gets its own
    small heading, its own date range, and a «الحالية» tag when it is the seller
    the page shows today.
    """
    rs = v["rows"]
    rng = f'من {ar_day(rs[0]["date"])} لـ{ar_day(rs[-1]["date"])}'
    head = f'{html.escape(v["variant"])} — {html.escape(v["retailer"])}'
    tag = f'<span {CUR}>الحالية</span>' if current else ''
    if v.get("seller"):
        sub = f'<span {SUB}>من {html.escape(v["seller"])} · {rng}</span>'
    else:
        sub = f'<span {SUB}>{rng}</span>'
    return f'<li {LI}><span {VB}>{head}{tag}</span>{sub}{_sentence(v)}</li>'


def _groups(vs, offers):
    """(retailer, variant) -> its series, current seller first."""
    cur = {}
    for o in (offers or []):
        if o.get("seller"):
            cur[(o["retailer"], o["variant"])] = o["seller"]
    groups = {}
    for v in vs:
        groups.setdefault((v["retailer"], v["variant"]), []).append(v)
    out = []
    for key, series in groups.items():
        series.sort(key=lambda x: x["rows"][-1]["date"], reverse=True)
        now = cur.get(key)
        primary = next((s for s in series if now and s.get("seller") == now), series[0])
        rest = [s for s in series if s is not primary]
        out.append((primary, rest, bool(now and primary.get("seller") == now)))
    out.sort(key=lambda t: t[0]["rows"][-1]["date"], reverse=True)
    return out


def dropped(slug, name=None):
    """Variants left out because they belong to the other generation."""
    pg = page_generation(slug, name)
    return [v for v in variants(slug) if not same_generation(v["variant"], pg)]


def block(slug, offers=None, name=None):
    """The HTML section, or '' when this page is excluded or has no real history."""
    if slug in EXCLUDED:
        return ""
    pg = page_generation(slug, name)
    vs = [v for v in variants(slug) if same_generation(v["variant"], pg)]
    if offers and pg:
        offers = [o for o in offers if same_generation(o.get("variant"), pg)]
    if not vs:
        return ""
    allrows = [r for v in vs for r in v["rows"]]
    allrows.sort(key=lambda x: x["date"])
    days = span_days(allrows)
    head = "تاريخ السعر" + (f" في آخر {days} يوم" if days else "")
    o = [f'<section class="page"><h2>{head}</h2>']
    o.append('<p>بنقرا سعر الجهاز من صفحة المتجر نفسه كل يوم. دي الأرقام اللي شفناها:</p>')
    groups = _groups(vs, offers)
    o.append(f'<ul {UL}>')
    for primary, rest, is_now in groups[:SHOWN_OPEN]:
        o.append(_item(primary, current=is_now))
        for prev in rest:
            who = prev.get("seller") or prev["retailer"]
            o.append('<details style="margin:-6px 0 10px"><summary style="cursor:pointer;font-size:12.5px;'
                     f'color:var(--accent)">السلسلة السابقة من {html.escape(who)}</summary><ul {UL}>'
                     + _item(prev) + '</ul></details>')
    o.append('</ul>')
    if len(groups) > SHOWN_OPEN:
        rest_n = len(groups) - SHOWN_OPEN
        o.append('<details style="margin:0 0 12px"><summary style="cursor:pointer;font-size:13.5px;'
                 'color:var(--accent);margin:0 0 8px">باقي النسخ (' + str(rest_n) + ')</summary>'
                 f'<ul {UL}>')
        for primary, rest, is_now in groups[SHOWN_OPEN:]:
            o.append(_item(primary, current=is_now))
            for prev in rest:
                who = prev.get("seller") or prev["retailer"]
                o.append('<details style="margin:-6px 0 10px"><summary style="cursor:pointer;font-size:12.5px;'
                         f'color:var(--accent)">السلسلة السابقة من {html.escape(who)}</summary><ul {UL}>'
                         + _item(prev) + '</ul></details>')
        o.append('</ul></details>')
    pl = pair_line(slug, offers)
    if pl:
        o.append(pl)
    o.append('<p class="note" style="margin-top:12px">الأرقام دي من صفحات المتاجر بنفسها، '
             'مفيش فيها تقدير ولا متوسط. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء.</p></section>')
    return "\n".join(o)
