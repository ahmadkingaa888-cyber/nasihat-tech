#!/usr/bin/env python3
"""Render the site from data/phones.json.

Only models with at least one retailer offer are published; anything else is
skipped entirely, so no page ever shows a guessed or missing price.
"""
import hashlib, json, os, re, html, subprocess
from datetime import date
import history_block

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Single place the public base URL lives. The site is published on Cloudflare
# Pages; the old GitHub Pages address is only a mirror now. Set SITE_BASE to
# override (e.g. SITE_BASE=https://<project>.pages.dev/ for a preview host).
SITE = os.environ.get("SITE_BASE", "https://nasihat-tech.pages.dev/")
import datetime as _dt
AR_MONTHS = {"يناير":1,"فبراير":2,"مارس":3,"أبريل":4,"مايو":5,"يونيو":6,"يوليو":7,
             "أغسطس":8,"سبتمبر":9,"أكتوبر":10,"نوفمبر":11,"ديسمبر":12}
_AR_NAMES = {v: k for k, v in AR_MONTHS.items()}
try:
    from zoneinfo import ZoneInfo as _ZoneInfo
    _TODAY_D = _dt.datetime.now(_ZoneInfo("Africa/Cairo")).date()
except Exception:
    _TODAY_D = _dt.date.today()
TODAY_AR = f"{_TODAY_D.day} {_AR_NAMES[_TODAY_D.month]} {_TODAY_D.year}"

def ar_date(s):
    try:
        parts = s.replace("،", " ").split()
        return _dt.date(int(parts[2]), AR_MONTHS[parts[1]], int(parts[0]))
    except Exception:
        return None

def age_days(s):
    d = ar_date(s)
    return None if d is None else (_dt.date.today() - d).days

# Jumia affiliate links: one jmia.io link per page, only where the JForce export
# matched that exact model. No link, no button, no placeholder.
JUMIA = {}
_jp = os.path.join(ROOT, "data", "jumia_affiliate.json")
if os.path.exists(_jp):
    JUMIA = json.load(open(_jp, encoding="utf-8")).get("links", {})

# Jumia's own pay-later promotion, only on the offer pages where the store
# printed it. The wording is the store's; nothing is computed and no amount,
# term or eligibility is added here.
INSTALLMENTS = {}
# The store's promotion is only claimed while the reading is recent. After
# FRESH_DAYS the line disappears until the offer page is read again; a stale
# promotion is worse than none.
FRESH_DAYS = 7
_ip = os.path.join(ROOT, "data", "jumia_installments.json")
if os.path.exists(_ip):
    _raw = json.load(open(_ip, encoding="utf-8")).get("pages", {})
    _today = _dt.date.today()
    for _k, _v in _raw.items():
        try:
            _d = _dt.date.fromisoformat(str(_v.get("read_at", "")))
        except ValueError:
            continue
        if (_today - _d).days <= FRESH_DAYS:
            INSTALLMENTS[_k] = _v

def jumia_variant(text):
    """Storage and RAM as the store prints them in its own product name.
    Returns None when the name does not carry both, so nothing is guessed."""
    t = (text or "").replace("\u200f", "").replace("\u200e", "")
    m = re.search(r"(\d+)\s*GB\s*/\s*(\d+)\s*GB", t, re.I) or \
        re.search(r"(\d+)\s*GB[^\d]{0,8}(\d+)\s*GB", t, re.I) or \
        re.search(r"(\d+)\s*/\s*(\d+)\s*GB", t, re.I)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None

INSTALLMENT_NOTE = ('<p style="margin:6px 0 16px;font-size:12.5px;color:var(--muted)">'
                    'جوميا بتعلن على صفحة العرض عرض تقسيط: «فايدة 0%، ومقدم 0%، ومصاريف إدارة 0%، '
                    'لحد 24 شهر». ده إعلان المتجر، والموافقة والشروط وطرق الدفع المتاحة بتتحدد من '
                    'جوميا، ومش شرط إن كل حد مؤهل.</p>')

def store_short(retailer):
    r = (retailer or "").strip()
    if r.startswith("نون"):
        return "نون"
    if r.startswith("جوميا"):
        return "جوميا"
    return r


def store_btn(retailer, link, primary=False):
    """A button that names the store it opens. No button on this site is
    allowed to be store-agnostic: a price and the button under it must belong
    to the same store, or the visitor clicks one number and lands on another."""
    short = store_short(retailer)
    label = f"اشتريه من {short}" if short == "جوميا" else f"شوف على {short}"
    if primary:
        style = ("display:inline-block;padding:11px 16px;border-radius:11px;background:#f68b1e;"
                 "color:#1a1005;font-weight:800;font-size:14.5px;text-decoration:none;white-space:nowrap")
    else:
        style = ("display:inline-block;padding:7px 12px;border-radius:9px;border:1px solid var(--line);"
                 "font-weight:700;font-size:13px;text-decoration:none;white-space:nowrap")
    rel = "nofollow sponsored noopener" if short == "جوميا" else "nofollow noopener"
    return (f'<a href="{html.escape(link, quote=True)}" rel="{rel}" target="_blank" style="{style}">'
            f'{html.escape(label)}</a>')


def jumia_cta(page_file, site_price):
    rec = JUMIA.get(page_file)
    if not rec or not rec.get("affiliate_link"):
        return ""
    href = html.escape(rec["affiliate_link"], quote=True)
    jp = rec.get("jumia_price_egp")
    var = jumia_variant(rec.get("jumia_product_name"))
    note = ""
    if var:
        # The linked offer names its own storage and RAM, so its price can be
        # shown without being read as the price of another version.
        label = f'{var[0]} جيجا / {var[1]} جيجا رام'
        note = f'جوميا: {label}' + (f' — {money(int(jp))} جنيه' if jp else '')
    # No storage and RAM in the store's own product name: no price and no
    # promotion, because neither can be tied to a version we can name.
    out = ('<div style="margin:0 0 8px;display:flex;align-items:center;gap:10px;flex-wrap:wrap">'
           f'<a href="{href}" rel="nofollow sponsored noopener" target="_blank" '
           'style="display:inline-block;padding:11px 16px;border-radius:11px;background:#f68b1e;'
           'color:#1a1005;font-weight:800;font-size:14.5px;text-decoration:none;white-space:nowrap">'
           'اشتريه من جوميا</a>'
           f'<span style="font-size:13px;color:var(--muted)">{note}</span></div>')
    if var and INSTALLMENTS.get(page_file, {}).get("shown"):
        out += INSTALLMENT_NOTE
    return out

def verified(offers):
    """Rows whose link is the store's own product page.

    A search or category link can show a different variant, so its price is not
    allowed to drive "يبدأ من" or to appear without its date in front of the
    reader. Rows keep their place in the table either way.
    """
    return [o for o in offers if o.get("product_url") and not o.get("unavailable")]


def asof_badge(offer, newest=None):
    """A visible line under a row's price whenever the reader must know more.

    Shown when the store no longer lists the model, when the row came from a
    search page rather than a product page, and when this row was read earlier
    than the freshest row on the same page.
    """
    date = html.escape(str(offer.get("date", "")))
    if offer.get("unavailable"):
        return (f'<div class="asof" style="font-size:12.5px;color:var(--warn);font-weight:700;'
                f'margin-top:3px">مش متاح دلوقتي — آخر قراءة {date}</div>')
    if offer.get("volatile"):
        stable = offer.get("volatile_price")
        win = html.escape(str(offer.get("volatile_window") or ""))
        ref = (f'آخر سعر مستقر: {money(stable)}' + (f' ({win})' if win else "")) if stable else ""
        return (f'<div class="asof" style="font-size:12.5px;color:var(--warn);font-weight:700;'
                f'margin-top:3px">سعر متقلب — آخر قراءة {date}'
                + (f'<br><span style="font-weight:600">{ref}</span>' if ref else '')
                + '</div>')
    if not offer.get("product_url"):
        return (f'<div class="asof" style="font-size:12.5px;color:var(--warn);font-weight:700;'
                f'margin-top:3px">السعر بتاريخ {date}</div>')
    if newest and offer.get("date") and offer.get("date") != newest:
        return (f'<div class="asof" style="font-size:12.5px;color:var(--muted);'
                f'margin-top:3px">اتقرأ {date}</div>')
    return ""


MONTH_NAMES = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
               "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def ar_str(d):
    """date -> '18 ديسمبر 2026'."""
    return f'{d.day} {MONTH_NAMES[d.month - 1]} {d.year}'


def date_span(offers):
    """(oldest, newest) reading dates on a page, as real dates."""
    ds = [ar_date(o["date"]) for o in offers if o.get("date")]
    ds = [d for d in ds if d]
    return (min(ds), max(ds)) if ds else (None, None)


def fresh_line(offers):
    """The page states the oldest reading it carries, not the newest.

    A reader has to know when the number in front of them was read, so the line
    leads with the oldest row and says outright when some rows are newer.
    """
    if not offers:
        return ""
    oldest, newest = date_span(offers)
    if not oldest:
        return ""
    age = (_dt.date.today() - oldest).days
    if oldest == newest:
        if age > 7:
            return (f'الأسعار آخر مرة اتأكدنا منها: {ar_str(oldest)} '
                    f'(أقدم من أسبوع، وممكن تكون اتغيرت)')
        return f'آخر تحديث للأسعار: {ar_str(oldest)}'
    tail = f' وفيه صفوف اتقرأت لحد {ar_str(newest)}' if age > 7 else ''
    return f'أقدم سعر على الصفحة اتقرأ {ar_str(oldest)}{tail}'

def seen_line(offers):
    """When we last saw the handset actually listed for sale."""
    if not offers:
        return ""
    newest = max(offers, key=lambda o: ar_date(o["date"]) or _dt.date(1970,1,1))
    return f'آخر مرة شوفنا الموبايل ده معروض للبيع على {newest["retailer"]}: {newest["date"]}'
LEGACY = ["compare-best-under-15000.html", "offers.html"]

BRANDS = {"samsung": "سامسونج", "xiaomi": "شاومي", "infinix": "إنفينكس", "tecno": "تكنو",
          "realme": "ريلمي", "oppo": "أوبو", "vivo": "فيفو", "honor": "هونر",
          "nokia": "نوكيا", "iphone": "آيفون", "apple": "آيفون", "redmi": "شاومي"}
BANDS = [("0-9999", "أقل من 10,000"), ("10000-12999", "10,000 – 12,999"),
         ("13000-14999", "13,000 – 14,999"), ("15000-24999", "15,000 – 24,999"),
         ("25000-39999", "25,000 – 39,999"), ("40000+", "40,000 وأكثر")]

HEAD = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#0e1318">
<link rel="canonical" href="{canon}">
<link rel="stylesheet" href="style.css?v=20261229a">
</head>
<body>
<header class="site-head"><div class="wrap">
  <a class="logo" href="index.html"><span class="mark">ن</span> نصيحة تك</a>
  <nav class="nav"><a href="index.html">الرئيسية</a><a href="index.html#phones">الموبايلات</a>
  <a href="offers.html">عروض</a><a href="compare-best-under-15000.html">مقارنات</a>
  <a href="components/index.html">القطع</a><a href="/warsha/">الورشة</a></nav>
</div></header>
<main class="wrap">
"""
FOOT = """</main>
<footer class="site-foot"><div class="wrap">
<p><strong style="color:var(--text)">نصيحة تك</strong> — أسعار ومواصفات الموبايلات في مصر.</p>
<p>كل سعر مذكور جنبه المتجر وتاريخ آخر تحديث. الأسعار بتتغير، والسعر المعتمد هو اللي على صفحة المتجر وقت الشراء.</p>
<p><a href="/#all-phones">كل الموبايلات</a> · <a href="/offers">عروض المتاجر</a> · <a href="/compare-best-under-15000">أفضل موبايل تحت 15 ألف</a> · <a href="/privacy-guide/">دليل خصوصية تليفونك</a></p>
<p><a href="/design/">موقع لورشتك أو محلك؟ بنصمم وننفّذ موقع من 1,000 جنيه</a></p>
<p>الموقع لسه جديد ومش فيه إعلانات.</p>
</div></footer>
</body></html>
"""
AD = '<div class="ad-slot" data-ad-slot="{slot}" aria-hidden="true"></div>'

def money(v):
    """Thousands-separated, with no trailing .0 on whole numbers."""
    if isinstance(v, float):
        v = int(round(v)) if abs(v - round(v)) < 0.005 else v
        if isinstance(v, int):
            return f"{v:,}"
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    return f"{v:,}"
def clean(n):
    n = n or ""
    for _ in range(4):
        n = re.sub(r"^(سعر ومواصفات|وعيوب ومميزات|وعيوب|مميزات)\s*", "", n).strip()
    n = re.sub(r"\s*في مصر.*$", "", n).strip()
    # one spelling of the Samsung brand across the site
    n = n.replace("جلاكسي", "جالاكسي").replace("جالكسي", "جالاكسي")
    return n


def webp_size(path):
    """Width and height of a .webp file, read from its own header.

    Pillow is not installed in the Cloudflare build image, and when the import
    failed the image dimensions and the responsive srcset were silently dropped
    from every phone page. This reads the same numbers without any dependency.
    """
    try:
        with open(path, "rb") as fh:
            head = fh.read(32)
    except Exception:
        return None
    if len(head) < 30 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        return None
    fmt = head[12:16]
    if fmt == b"VP8X":                      # extended: 24-bit canvas size
        return (int.from_bytes(head[24:27], "little") + 1,
                int.from_bytes(head[27:30], "little") + 1)
    if fmt == b"VP8 ":                      # lossy: 14-bit dimensions
        if head[23:26] != b"\x9d\x01\x2a":
            return None
        return (int.from_bytes(head[26:28], "little") & 0x3FFF,
                int.from_bytes(head[28:30], "little") & 0x3FFF)
    if fmt == b"VP8L":                      # lossless: 14-bit minus one
        if head[20] != 0x2F:
            return None
        bits = int.from_bytes(head[21:25], "little")
        return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    return None


def img_size(path):
    """Pillow when it is there, the WebP header when it is not."""
    try:
        from PIL import Image
        return Image.open(path).size
    except Exception:
        return webp_size(path)


def phone_img(slug, name):
    """Hero product photo, only when the file exists. Never a placeholder.

    With a real back render the photo is a two-sided CSS 3D card: hover on a
    desktop, a tap on a phone (a label toggling a hidden checkbox, so no script).
    Reduced motion gets the plain still image.
    """
    big = os.path.join(ROOT, "img", f"{slug}-front.webp")
    if not os.path.exists(big):
        return ""
    w, h = img_size(big)
    alt = html.escape(name) + " — صورة المنتج من الأمام"
    dims = f' width="{w}" height="{h}"' if w else ""
    srcset = f'img/{slug}-front-450.webp 450w, img/{slug}-front.webp {w}w' if w else ""
    front = ('<img class="face front" src="img/%s-front.webp"' % slug
             + (f' srcset="{srcset}" sizes="(max-width:640px) 62vw, 300px"' if srcset else "")
             + dims + f' loading="eager" decoding="async" alt="{alt}">')
    credit = '<p class="phone-credit">صورة المنتج من نون مصر</p>'
    back_file = os.path.join(ROOT, "img", f"{slug}-back.webp")
    if not os.path.exists(back_file):
        return f'<div class="phone3d-wrap">{front}</div>{credit}'
    back = '<img class="face back" src="img/%s-back.webp"' % slug
    if w:
        back += f' srcset="img/{slug}-back-450.webp 450w, img/{slug}-back.webp {w}w" sizes="(max-width:640px) 62vw, 300px"'
    back += f' loading="lazy" decoding="async" alt="{html.escape(name)} — صورة المنتج من الخلف">'
    return (f'<input type="checkbox" class="flipbox" id="flip-{slug}" hidden>'
            f'<label class="phone3d" for="flip-{slug}" title="اعرض الصورة من الخلف">'
            f'<span class="phone3d-inner">{front}{back}</span></label>{credit}')


# A model whose sibling version has its own page: link the two so neither page is
# an orphan. The line names the other version; it never carries a price.
SIBLINGS = {
    "xiaomi-redmi-15-4g": ("xiaomi-redmi-15-5g", "شاومي ريدمي 15 5G"),
    "xiaomi-redmi-15-5g": ("xiaomi-redmi-15-4g", "شاومي ريدمي 15 4G"),
    "xiaomi-redmi-17-4g": ("xiaomi-redmi-17-5g", "شاومي ريدمي 17 5G"),
    "xiaomi-redmi-17-5g": ("xiaomi-redmi-17-4g", "شاومي ريدمي 17 4G"),
    "samsung-galaxy-a17-4g": ("samsung-galaxy-a17-5g", "سامسونج جلاكسي A17 5G"),
    "samsung-galaxy-a17-5g": ("samsung-galaxy-a17-4g", "سامسونج جلاكسي A17 4G"),
    "honor-x7d-4g": ("honor-x7d-5g", "هونر X7d 5G"),
    "honor-x7d-5g": ("honor-x7d-4g", "هونر X7d 4G"),
    "samsung-galaxy-s26-fe": ("samsung-galaxy-s25-fe-5g", "سامسونج جلاكسي S25 FE 5G"),
    "samsung-galaxy-s25-fe-5g": ("samsung-galaxy-s26-fe", "سامسونج جلاكسي S26 FE"),
}

def sibling_line(slug):
    sib = SIBLINGS.get(slug)
    if not sib:
        return ""
    other, _hardcoded = sib
    label = model_label(other)
    return f'<li><a href="/phone-{other}">{html.escape(label)}</a> — النسخة التانية</li>'

NAMES = {}     # slug -> the model's own page title, cleaned: one name per model site-wide
CATALOG = {}   # slug -> (display name, current lowest verified price)
BRANDS = {}    # slug -> brand key, for pages that have no price yet


def offer_link(of):
    """The link that opens this exact offer, never a page that shows another price."""
    link = of.get("product_url") or of.get("url")
    code = of.get("offer_code")
    if link and code and "noon.com" in link:
        link = link.rstrip("/") + f"/?o={code}"
    return link


def display_name(name):
    n = (name or "").strip()
    prefixes = r"^(سعر ومواصفات|وعيوب ومميزات|عيوب ومميزات|وعيوب|عيوب|مميزات)\s+"
    while re.match(prefixes, n):          # a title can stack two of them
        n = re.sub(prefixes, "", n)
    n = re.sub(r"\s+في مصر$", "", n)
    return n.strip() or (name or "")


def r_low(offers):
    """The lowest figure we still show, even unverified, for the fallback case."""
    vals = [o["price"] for o in (offers or []) if o.get("price")]
    return min(vals) if vals else None


BRAND_AR = {"xiaomi": "شاومي", "redmi": "شاومي", "samsung": "سامسونج", "infinix": "إنفينكس",
            "honor": "هونر", "realme": "ريلمي", "tecno": "تكنو", "vivo": "فيفو",
            "oppo": "أوبو", "apple": "أبل", "iphone": "أبل"}


def model_label(slug, brand=None):
    """Arabic brand + Latin model, the same shape the page title uses.

    One model, one spelling: the alternatives list, the sibling line and the
    page title all read «شاومي Redmi 15 4G», never three versions of the name.
    """
    brand = brand or BRANDS.get(slug)
    ar = BRAND_AR.get(brand)
    if not ar:
        return NAMES.get(slug) or latin_name(slug)
    parts = [p for p in (slug or "").split("-") if p]
    if parts and parts[0] == brand and brand != "redmi":
        parts = parts[1:]
    if parts and parts[0].lower() in ("iphone", "galaxy", "redmi", brand):
        latin = " ".join([parts[0]] + parts[1:])
    else:
        latin = " ".join(parts)
    latin = latin_name(latin.replace(" ", "-")) if latin else ""
    latin = latin.replace("Iphone", "iPhone")
    return (ar + " " + latin).strip()


AR_TOKENS = {"redmi": "ريدمي", "note": "نوت", "pro": "برو", "plus": "بلس", "max": "ماكس",
             "ultra": "ألترا", "galaxy": "جالاكسي", "poco": "بوكو", "spark": "سبارك",
             "camon": "كامون", "slim": "سليم", "hot": "هوت", "iphone": "أيفون",
             "pova": "بوفا", "prime": "برايم", "neo": "نيو"}


def _cap(t):
    if t.isdigit():
        return t
    m = re.fullmatch(r"(\d+)([a-z]+)", t)
    if m:
        return m.group(1) + m.group(2).upper()
    if len(t) == 2 and t.isalpha():
        return t.upper()
    return t[0].upper() + t[1:]


def model_label_ar(slug, brand=None):
    """The Arabic spelling of the same model, for the description and the lead.

    The title keeps the Latin model; this form catches the Arabic search
    («ريديمي 15»), and both spellings live on the same page.
    """
    brand = brand or BRANDS.get(slug)
    ar = BRAND_AR.get(brand)
    if not ar:
        return NAMES.get(slug) or latin_name(slug)
    parts = [p for p in (slug or "").split("-") if p]
    if parts and parts[0] == brand and brand != "redmi":
        parts = parts[1:]
    words = [AR_TOKENS.get(p.lower()) or _cap(p) for p in parts]
    return (ar + " " + " ".join(words)).strip()


def latin_name(slug):
    """"xiaomi-redmi-note-15-4g" -> "Xiaomi Redmi Note 15 4G", for LTR-safe labels."""
    parts = [p for p in (slug or "").split("-") if p]
    out = []
    for p in parts:
        if re.fullmatch(r"\d{1,2}[a-z]", p) or p.isdigit():
            out.append(p.upper())
        else:
            out.append(p.capitalize())
    return " ".join(out)


def nearby(slug, low, limit=2, band=0.20):
    """The closest models by current price, for internal links that mean something."""
    if not low:
        return []
    out = []
    for other, (nm, pr) in CATALOG.items():
        if other == slug or not pr:
            continue
        gap = abs(pr - low) / low
        if gap <= band:
            out.append((gap, other, nm, pr))
    out.sort()
    return out[:limit]


def quick_read(slug, offers, ver, low, name, unlisted=None):
    """A paragraph that exists only on this page: this model's own numbers.

    Built from our own verified readings only. No computed discount, no estimate:
    the cheapest and dearest store we have a figure for, the gap between them,
    and the nearest models by price as links.
    """
    rows = [o for o in ver if o.get("price") and not o.get("unavailable")]
    if not rows:
        # no verified figure: still give the reader something only this page has
        head = ""
        if unlisted and unlisted.get("last_price"):
            head = ("آخر رقم شوفناه للجهاز ده كان %s جنيه بتاريخ %s، وده مش سعر حالي "
                    "لحد ما نلاقيه على صفحة منتج. "
                    % (money(unlisted["last_price"]), html.escape(str(unlisted.get("date", "")))))
        near = nearby(slug, low or r_low(offers))
        if near:
            items = "".join(
                '<li><a href="phone-%s.html"><span dir="ltr">%s</span></a> — يبدأ من %s جنيه</li>'
                % (html.escape(o), html.escape(model_label(o)), money(pr)) for _, o, nm, pr in near)
            return ('<section class="page"><h2>قراءة سريعة في سعر %s</h2>'
                    '<p>%sولو بتقارن، أقرب جهازين في نفس الفئة السعرية عندنا:</p>'
                    '<ul>%s</ul></section>' % (html.escape(display_name(name)), head, items))
        # nothing to price it against: point at the same brand instead of nothing
        brand = BRANDS.get(slug)
        sibs = sorted(((pr, o, nm) for o, (nm, pr) in CATALOG.items()
                       if o != slug and pr and BRANDS.get(o) == brand))[:3]
        if not sibs:
            return ""
        items = "".join('<li><a href="phone-%s.html"><span dir="ltr">%s</span></a> — يبدأ من %s جنيه</li>'
                        % (html.escape(o), html.escape(model_label(o)), money(pr)) for pr, o, nm in sibs)
        return ('<section class="page"><h2>قراءة سريعة في سعر %s</h2>'
                '<p>%sأجهزة تانية من نفس الماركة عندنا بأسعار مقروءة:</p>'
                '<ul>%s</ul></section>' % (html.escape(display_name(name)), head, items))
    rows.sort(key=lambda o: o["price"])
    cheap, dear = rows[0], rows[-1]
    date = html.escape(str(cheap.get("date", "")))
    parts = []
    if len(rows) > 1 and dear["price"] > cheap["price"]:
        who = (" عند «%s»" % html.escape(str(cheap["seller"]))) if cheap.get("seller") else ""
        who2 = (" عند «%s»" % html.escape(str(dear["seller"]))) if dear.get("seller") else ""
        stores = len({str(o.get("retailer")) for o in rows})
        parts.append(
            "عندنا %d %s من %d %s: أرخصهم %s جنيه%s على %s، "
            "وأغلىهم %s جنيه%s على %s، والفرق بينهم %s جنيه."
            % (len(rows), "عرض" if len(rows) == 1 else "عروض",
               stores, "متجر" if stores == 1 else "متاجر",
               money(cheap["price"]), who, html.escape(str(cheap["retailer"])),
               money(dear["price"]), who2, html.escape(str(dear["retailer"])),
               money(dear["price"] - cheap["price"])))
    else:
        parts.append(
            "عندنا سعر واحد موثّق للجهاز ده: %s جنيه عند %s%s، اتقرأ من صفحة المنتج يوم %s."
            % (money(cheap["price"]), html.escape(str(cheap["retailer"])),
               (" (البائع: «%s»)" % html.escape(str(cheap["seller"]))) if cheap.get("seller") else "",
               date))
    near = nearby(slug, low)
    links = ""
    if near:
        items = "".join(
            '<li><a href="phone-%s.html"><span dir="ltr">%s</span></a> — يبدأ من %s جنيه</li>'
            % (html.escape(o), html.escape(model_label(o)), money(pr)) for _, o, nm, pr in near)
        links = ("<p>ولو بتقارن، أقرب جهازين للسعر ده عندنا:</p><ul>%s</ul>" % items)
    return ('<section class="page"><h2>قراءة سريعة في سعر %s</h2><p>%s</p>%s'
            '<p style="font-size:13px;color:var(--muted)">الأرقام دي قراءاتنا من صفحات المتاجر، '
            'والسعر النهائي هو اللي على صفحة المتجر وقت الشراء.</p></section>'
            % (html.escape(display_name(name)), " ".join(parts), links))


def page(slug, r):
    name = clean(r["name"]); name_ar = r.get("name_ar") or name
    brand = BRAND_AR.get((r.get("brand") or "").lower(), r.get("brand") or "")
    s = r.get("specs") or {}; offers = r.get("offers") or []
    unlisted = r.get("unlisted")
    sib = sibling_line(slug)
    ver = verified(offers)
    _od, _nd = date_span(offers)
    newest_str = ar_str(_nd) if _nd else None
    # the headline is the cheapest offer on the store page, which on a
    # marketplace is not always the offer the page selects (prices.py sets it)
    low = r.get("retailer_price") if ver else None
    if low is None and ver:
        low = min(o["price"] for o in ver)
    oldest = None
    if offers and not ver:
        oldest = min(offers, key=lambda o: o["price"])
    title = f"سعر ومواصفات {name} في مصر | نصيحة تك"
    if low:
        desc = f"سعر {name_ar} في مصر يبدأ من {money(low)} جنيه حسب {ver[0]['retailer']}، مع المتجر وتاريخ السعر والمواصفات الكاملة."
    elif oldest:
        desc = f"آخر سعر شوفناه لـ{name_ar} في مصر {money(oldest['price'])} جنيه بتاريخ {oldest['date']}، ومحتاج تأكيد من صفحة المتجر."
    else:
        desc = f"مواصفات {name_ar} في مصر، ومفيش سعر متأكد على الصفحة دلوقتي لأن مفيش صفحة منتج على المتجر نشوف منها السعر."
    o = [HEAD.format(title=html.escape(title), desc=html.escape(desc[:160]),
                      canon=public_url(f"phone-{slug}.html"))]
    o.append(f'<div class="crumbs"><a href="index.html">الرئيسية</a><span>›</span>{html.escape(brand)}<span>›</span>{html.escape(name)}</div>')
    o.append(f'<section class="hero"><h1>سعر ومواصفات {html.escape(name)} في مصر</h1>{phone_img(slug, name)}<p>'
             f'<strong>{html.escape(name_ar)}</strong>، '
             f'{html.escape(s.get("حجم الشاشة",""))}{"، " if s.get("حجم الشاشة") else ""}'
             f'{html.escape(s.get("المعالج",""))}{"، بطارية " if s.get("قدرة البطارية") else ""}'
             f'{html.escape(s.get("قدرة البطارية",""))}.</p></section>')
    if not offers:
        o.append('<section class="page"><h2>السعر في مصر</h2>')
        lp = unlisted.get("last_price") if unlisted else None
        msg = "مفيش صفحة منتج على المتجر نشوف منها السعر دلوقتي، فمفيش سعر متأكد على الصفحة."
        if lp:
            msg += f" آخر سعر شوفناه كان {money(lp)} جنيه بتاريخ {unlisted['date']}، وده مش سعر حالي."
        o.append(f'<p class="note">{html.escape(msg)}</p>')
        o.append('<p style="font-size:13px;color:var(--muted)">مش بنكتب رقم من غير ما نشوفه على صفحة المتجر، '
                 'وأول ما يرجع يتعرض تاني السعر هيرجع على الصفحة.</p></section>')
        o.append(AD.format(slot="phone-top"))
        if s:
            o.append('<section class="page"><h2>المواصفات الكاملة</h2><table>')
            for k, v in s.items():
                o.append(f'<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>')
            o.append('</table></section>')
        _qr = quick_read(slug, offers, ver, low, name, r.get("unlisted"))
        if _qr:
            o.append(_qr)
        o.append('<section class="page"><h2>شوف كمان</h2><ul><li><a href="compare-best-under-15000.html">أفضل موبايل تحت 15 ألف جنيه في مصر</a></li>'
                 f'<li><a href="index.html#phones">كل الموبايلات بأسعارها</a></li>{brand_link(r)}{sib}</ul></section>')
        o.append('<section class="page" id="comments"><h2>التعليقات</h2>'
                 '<div class="comments-section" dir="rtl"><div id="hakanai-connect"></div></div></section>')
        o.append('<script async src="https://connect.hakanai.io/embed.js" '
                 f'data-key="cdad63ce-0a7d-4ebc-b60d-4b6b93ad2c00" data-page-id="{slug}" data-theme="dark"></script>')
        o.append('<script src="ar-comments.js" defer></script>')
        o.append(FOOT)
        open(os.path.join(ROOT, f"phone-{slug}.html"), "w", encoding="utf-8").write(fix_links("\n".join(o)))
        return f"phone-{slug}.html"
    o.append('<section class="page"><h2>السعر في مصر</h2>')
    if low:
        o.append(f'<div class="price" style="font-size:23px;margin-bottom:4px">يبدأ من {money(low)} <small>جنيه</small></div>')
        cheapest = min(ver, key=lambda o: o["price"])
        bo = r.get("best_offer") or {}
        # who the cheapest offer belongs to: on a marketplace page that is often
        # a seller other than the one the page selects, so name it.
        who = bo.get("seller") or cheapest["retailer"]
        on = bo.get("retailer") or cheapest["retailer"]
        if bo.get("seller") and bo.get("seller") != on:
            o.append(f'<p style="font-size:13.5px;color:var(--muted);margin-bottom:6px">أرخص عرض من «{html.escape(who)}» على {html.escape(on)}{offer_flags(who, bo.get("returnable"))}</p>')
        else:
            o.append(f'<p style="font-size:13.5px;color:var(--muted);margin-bottom:6px">أرخص سعر من {html.escape(who)}</p>')
        o.append(f'<p class="price-date">{html.escape(fresh_line(ver))}</p>')
        for _o in ver:
            _h = (_o.get("seller_history") or [])
            if _h and _h[-1].get("date") == _o.get("date") and _h[-1].get("from") != _h[-1].get("to"):
                if abs(float(_o.get("price") or 0) - float(_o.get("last_price_same") or 0)) > 0.005:
                    o.append('<p class="price-note">العرض ده من متجر مختلف عن آخر قراءة: '
                             f'كان «{html.escape(str(_h[-1].get("from")))}» و بقى «{html.escape(str(_h[-1].get("to")))}». '
                             'الفرق في السعر هنا سببه المتجر، مش غلا في الموبايل.</p>')
                else:
                    o.append('<p class="price-note">العرض ده من متجر مختلف عن آخر قراءة: '
                             f'كان «{html.escape(str(_h[-1].get("from")))}» و بقى «{html.escape(str(_h[-1].get("to")))}»، '
                             'والسعر زي ما هو.</p>')
                break
        vol_offer = next((x for x in ver if x.get("volatile") and abs(float(x["price"]) - float(low)) < 0.01), None)
        if vol_offer:
            win = html.escape(str(vol_offer.get("volatile_window") or ""))
            o.append('<p style="font-size:13px;color:var(--warn);font-weight:700;margin:-6px 0 14px">'
                     f'سعر متقلب: الرقم اللي فوق هو آخر قراءة ({html.escape(str(vol_offer.get("date","")))})، '
                     f'وآخر سعر مستقر كان {money(vol_offer.get("volatile_price"))}' + (f' ({win})' if win else '') +
                     '. بنعرض آخر قراءة لحد ما السعر يستقر.</p>')
    else:
        o.append(f'<div class="price" style="font-size:21px;margin-bottom:4px">آخر سعر شوفناه {money(oldest["price"])} <small>جنيه</small></div>')
        if all(x.get("unavailable") for x in offers):
            o.append(f'<p style="font-size:13.5px;color:var(--warn);font-weight:700;margin-bottom:14px">'
                     f'الجهاز مش متاح دلوقتي على المتاجر اللي بنتابعها — آخر قراءة {html.escape(oldest["date"])}. '
                     f'الرقم اللي تحت هو آخر سعر شوفناه، ومش سعر تقدر تشتري بيه دلوقتي.</p>')
        else:
            o.append(f'<p style="font-size:13.5px;color:var(--warn);font-weight:700;margin-bottom:14px">'
                     f'السعر ده اتقرأ يوم {html.escape(oldest["date"])} من صفحة بحث في المتجر، مش من صفحة المنتج، '
                     f'فمش بنعتبره سعر حالي لحد ما نتأكد منه.</p>')
    if low:
        _bo = r.get("best_offer") or {}
        _head = None
        for _of in ver:
            if _bo.get("retailer") and _of.get("retailer") == _bo.get("retailer"):
                _head = _of
                break
        if _head is None and ver:
            _head = min(ver, key=lambda x: x["price"])
        if _head:
            # a per-offer link lands on the exact offer the headline names; when
            # the code is missing or the store ignores it, the plain product page
            # is the safe fallback, never a link that opens another price.
            _link = _head.get("product_url") or _head["url"]
            _code = _bo.get("code")
            if _code and "noon.com" in (_link or ""):
                _link = _link.rstrip("/") + f"/?o={_code}"
            o.append('<div style="margin:0 0 14px">'
                     + store_btn(_head["retailer"], _link, primary=True)
                     + f'<span style="font-size:12.5px;color:var(--muted);margin-inline-start:8px">يفتح صفحة {html.escape(store_short(_head["retailer"]))}</span></div>')
    _jumia_rows = [o for o in offers if o["retailer"] == "جوميا مصر"]
    _jumia_dead = bool(_jumia_rows) and all(o.get("unavailable") for o in _jumia_rows)
    cta = jumia_cta(f"phone-{slug}.html", low) if (low and not _jumia_dead) else ""
    o.append('<table class="stores"><thead><tr><th>المتجر</th><th>النسخة</th><th>السعر</th><th>الخصم</th><th></th></tr></thead><tbody>')
    for of in sorted(offers, key=lambda o: o["price"]):
        if of.get("old_price"):
            disc = f'<s>{money(of["old_price"])}</s> {html.escape(str(of.get("discount","")))}'
        else:
            disc = '<span class="muted">—</span>'
        link = offer_link(of)
        label = ("شوف على " + store_short(of["retailer"])) if of.get("product_url") else ("صفحة " + store_short(of["retailer"]))
        # The row is the offer the store's page shows by default. When another
        # seller on the same page is cheaper, that offer gets its own line with
        # its own link, so no figure is left without the offer it belongs to.
        _who = of.get("seller")
        _sub = ('<div style="font-size:11.5px;color:var(--muted);margin-top:2px">'
                + ('البائع: %s — العرض المختار على الصفحة' % html.escape(_who) if _who else 'العرض المختار على الصفحة')
                + '</div>')
        o.append(f'<tr><td>{html.escape(of["retailer"])}{_sub}</td><td>{html.escape(of["variant"])}</td>'
                 f'<td class="amt">{money(of["price"])} ج.م{asof_badge(of, newest_str)}</td><td class="disc">{disc}</td>'
                 f'<td><a class="btn" href="{html.escape(link)}" rel="nofollow noopener" target="_blank">{label}</a></td></tr>')
        _shelf = [m for m in (of.get("offers_shelf") or []) if m.get("price") and m.get("available", True)]
        if _shelf:
            _best = min(_shelf, key=lambda x: x["price"])
            if _best.get("seller") != _who and _best["price"] < of["price"]:
                _l2 = of.get("product_url") or of["url"]
                if _best.get("code") and "noon.com" in (_l2 or ""):
                    _l2 = _l2.rstrip("/") + "/?o=" + _best["code"]
                o.append('<tr><td>' + html.escape(of["retailer"])
                         + '<div style="font-size:11.5px;color:var(--muted);margin-top:2px">البائع: '
                         + html.escape(_best["seller"]) + ' — أرخص عرض على نفس الصفحة</div></td>'
                         + '<td>' + html.escape(of["variant"]) + '</td>'
                         + '<td class="amt">' + money(_best["price"]) + ' ج.م</td>'
                         + '<td class="disc"><span class="muted">—</span></td>'
                         + '<td><a class="btn" href="' + html.escape(_l2) + '" rel="nofollow noopener" target="_blank">'
                         + label + '</a></td></tr>')
    o.append('</tbody></table>')
    # One comparison per storage/RAM variant. A page can carry several variants of
    # the same phone, each with its own shelf, and merging them would show one
    # seller at two prices with nothing to explain it. The offer the row publishes
    # is part of its own list, marked, so «يبدأ من» always has a visible source.
    _groups = []
    for _of in offers:
        _ents, _seen = [], set()
        for _m in (_of.get("offers_shelf") or []):
            if not _m.get("price") or not _m.get("available", True):
                continue
            _stale = bool(_m.get("read")) and _m.get("read") != _of.get("date")
            _key = (_m.get("seller"), round(float(_m["price"]), 2))
            if _key in _seen:
                continue
            _seen.add(_key)
            _ents.append((_m["price"], _m.get("seller"), _m.get("returnable"),
                          _m.get("read") if _stale else None, False))
        if not _ents:
            continue
        _own = (_of["price"], _of.get("seller"), _of.get("returnable"), None, True)
        if (_of.get("seller"), round(float(_of["price"]), 2)) not in _seen:
            _ents.append(_own)
        else:
            _ents = [(_p, _s, _r, _rd, (_s == _of.get("seller") and abs(float(_p) - float(_of["price"])) < 0.01))
                     for _p, _s, _r, _rd, _x in _ents]
        _ents.sort()
        _groups.append((_of.get("variant"), _of.get("retailer"), _ents))
    if _groups:
        _multi = len(_groups) > 1
        _html = []
        for _variant, _ret, _ents in _groups:
            _head = (f'{html.escape(str(_variant))} — ' if _multi else '') + html.escape(str(_ret))
            _rows = "".join(
                f'<div class="shelf-offer{" chosen" if ch else ""}"><span class="so-seller">«{html.escape(str(sl))}»</span>'
                f'<span class="so-price">{money(pr)} ج.م</span>{offer_flags(sl, rt)}'
                + ('<span class="so-pick">العرض المختار</span>' if ch else '')
                + (f'<span class="so-read">آخر قراءة: {html.escape(str(rd))}</span>' if rd else '')
                + '</div>'
                for pr, sl, rt, rd, ch in _ents[:8])
            _html.append(f'<div class="shelf-head">عروض على {_head}</div>{_rows}')
        o.append('<p style="font-size:13px;color:var(--muted);margin-top:8px">العروض اللي فوق من بايعين مختلفين على نفس صفحة المتجر، والسعر بيفرق من بايع لبايع. '
                 '«يبدأ من» هو أرخص عرض متاح وقت التحديث، والعرض اللي عليه الرقم معلَّم تحت.</p>'
                 + '<div class="shelf-list">' + "".join(_html) + '</div>')
    _cards = []          # (price, html) so the shelf cards sort with the rest
    for of in sorted(offers, key=lambda o: o["price"]):
        if of.get("old_price"):
            disc = f'<s>{money(of["old_price"])}</s> <span class="pc">{html.escape(str(of.get("discount","")))}</span>'
        else:
            disc = ''
        link = offer_link(of)
        label = ("شوف على " + store_short(of["retailer"])) if of.get("product_url") else ("صفحة " + store_short(of["retailer"]))
        _cwho = of.get("seller")
        _ctag = ('البائع: %s — العرض المختار على الصفحة' % html.escape(_cwho)) if _cwho else 'العرض المختار على الصفحة'
        _cards.append((of["price"], '<div class="store-card">'
                 f'<div class="sc-name">{html.escape(of["retailer"])}</div>'
                 f'<div class="sc-var">{html.escape(of["variant"])}</div>'
                 f'<div class="sc-seller" style="font-size:11.5px;color:var(--muted);margin:2px 0 4px">{_ctag}</div>'
                 f'<div class="sc-price"><span class="amt">{money(of["price"])} ج.م</span>{disc}</div>'
                 f'{asof_badge(of, newest_str)}'
                 f'<a class="btn sc-btn" href="{html.escape(link)}" rel="nofollow noopener" target="_blank">{label}</a>'
                 '</div>'))
        # same rule as the table: a cheaper seller on the same page gets its own
        # card with its own link, so the figure a visitor taps matches the price
        _cshelf = [m for m in (of.get("offers_shelf") or []) if m.get("price") and m.get("available", True)]
        if _cshelf:
            _cbest = min(_cshelf, key=lambda x: x["price"])
            if _cbest.get("seller") != _cwho and _cbest["price"] < of["price"]:
                _cl = of.get("product_url") or of["url"]
                if _cbest.get("code") and "noon.com" in (_cl or ""):
                    _cl = _cl.rstrip("/") + "/?o=" + _cbest["code"]
                _cards.append((_cbest["price"], '<div class="store-card">'
                         f'<div class="sc-name">{html.escape(of["retailer"])}</div>'
                         f'<div class="sc-var">{html.escape(of["variant"])}</div>'
                         '<div class="sc-seller" style="font-size:11.5px;color:var(--muted);margin:2px 0 4px">البائع: '
                         + html.escape(_cbest["seller"]) + ' — أرخص عرض على نفس الصفحة</div>'
                         f'<div class="sc-price"><span class="amt">{money(_cbest["price"])} ج.م</span></div>'
                         f'<a class="btn sc-btn" href="{html.escape(_cl)}" rel="nofollow noopener" target="_blank">{label}</a>'
                         '</div>'))
    _cards.sort(key=lambda c: c[0])
    o.append('<div class="store-cards">' + "".join(c[1] for c in _cards) + '</div>')
    if cta:
        o.append(cta)
    o.append(f'<p style="font-size:13px;color:var(--muted);margin-top:6px">{html.escape(seen_line(offers))}</p>')
    o.append('<p class="note" style="margin-top:14px"><b>عن الأسعار:</b> الأرقام دي من صفحات المتاجر وقت التحديث، '
             'وبتتغير باستمرار. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء.</p></section>')

    _hb = history_block.block(slug, offers, name)
    if _hb:
        o.append(_hb)
    _qr = quick_read(slug, offers, ver, low, name)
    if _qr:
        o.append(_qr)
    o.append(AD.format(slot="phone-top"))
    if s:
        o.append('<section class="page"><h2>المواصفات الكاملة</h2><table>')
        for k, v in s.items():
            o.append(f'<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>')
        o.append('</table><p style="font-size:13px;color:var(--muted);margin-top:10px">المواصفات من '
                 f'<a href="{html.escape(r.get("spec_source",""))}" rel="nofollow noopener" target="_blank">المصدر</a> بتاريخ {TODAY_AR}.</p></section>')
    o.append('<section class="page"><h2>عن التقييم</h2><p>المواصفات مكتوبة من المصدر المنشور، وإحنا لسه مجربناش الجهاز بنفسنا، '
             'فأي حكم على الأداء أو الكاميرا يبقى «على الورق».</p></section>')
    o.append(AD.format(slot="phone-mid"))
    o.append('<section class="page"><h2>شوف كمان</h2><ul><li><a href="compare-best-under-15000.html">أفضل موبايل تحت 15 ألف جنيه في مصر</a></li>'
             f'<li><a href="index.html#phones">كل الموبايلات بأسعارها</a></li>{brand_link(r)}{sib}</ul></section>')
    o.append('<section class="page" id="comments"><h2>التعليقات</h2>'
             '<div class="comments-section" dir="rtl"><div id="hakanai-connect"></div></div></section>')
    o.append('<script async src="https://connect.hakanai.io/embed.js" '
             f'data-key="cdad63ce-0a7d-4ebc-b60d-4b6b93ad2c00" data-page-id="{slug}" data-theme="dark"></script>')
    o.append('<script src="ar-comments.js" defer></script>')
    o.append(FOOT)
    open(os.path.join(ROOT, f"phone-{slug}.html"), "w", encoding="utf-8").write(fix_links("\n".join(o)))
    return f"phone-{slug}.html"

def offer_flags(seller, returnable):
    """What the store itself says about an offer, as small badges.

    Only facts the page states: a non-returnable offer, and a seller whose own
    name says it is a wholesaler. Nothing here is our judgement of the seller.
    """
    flags = []
    if returnable is False:
        flags.append("غير قابل للإرجاع")
    if seller and "جملة" in seller:
        flags.append("بايع جملة")
    return "".join(f'<span class="flag">{html.escape(f)}</span>' for f in flags)

def index(recs, extra=None):
    cards = []
    all_rows = list(recs) + list(extra or [])
    recs = [(sl, r) for sl, r in recs
            if r.get("retailer_price") or any(o.get("unavailable") for o in (r.get("offers") or []))]
    for slug, r in recs:
        name = clean(r["name"]); s = r.get("specs") or {}
        ver_rows = verified(r.get("offers") or [])
        if r.get("retailer_price"):
            low = r["retailer_price"]
            price_label = "يبدأ من" if ver_rows else "آخر سعر شوفناه"
            price_html = f'{price_label} {money(low)} <small>جنيه</small>'
            _bo = r.get("best_offer") or {}
            if _bo.get("seller") and _bo.get("seller") != (_bo.get("retailer") or ""):
                price_html += f' <small class="from-seller">من «{html.escape(_bo["seller"])}»</small>'
        else:
            # every row on this page is a store that stopped listing the model
            low = max((o["price"] for o in r["offers"]), default=0)
            price_html = 'مش متاح دلوقتي' 
        brand = BRANDS.get(r["brand"], r["brand"])
        cards.append(f"""<article class="card" data-price="{low}" data-brand="{html.escape(brand)}" data-name="{html.escape(name + ' ' + slug)}">
<div class="brand">{html.escape(brand)}</div>
<h3><a href="phone-{slug}.html">{html.escape(name)}</a></h3>
<div class="price">{price_html}</div>
<ul class="mini"><li>{html.escape(s.get('حجم الشاشة',''))}</li><li>{html.escape(s.get('المعالج',''))}</li><li>{html.escape(s.get('قدرة البطارية',''))}</li></ul>
<div class="stamp">{html.escape(fresh_line(r["offers"]))}</div></article>""")
    chips = "".join(f'<button class="chip" type="button" data-brand="{b}">{b}</button>'
                    for b in sorted({BRANDS.get(r["brand"], r["brand"]) for _, r in recs}))
    bands = "".join(f'<option value="{k}">{v} جنيه</option>' for k, v in BANDS)
    o = [HEAD.format(title="نصيحة تك | أسعار ومواصفات الموبايلات في مصر",
        desc="أسعار الموبايلات في مصر من متاجر مصرية، مع مصدر السعر وتاريخه ومواصفات كاملة لكل موبايل.",
        canon=public_url("index.html"))]
    o.append('<section class="hero"><h1>أسعار الموبايلات في مصر، ومعاها مصدر السعر</h1>'
             '<p>كل سعر على الموقع مأخوذ من متجر مصري، ومكتوب جنبه المتجر والنسخة وتاريخ آخر تحديث. '
             'الموبايلات اللي مفيش لها سعر متأكد مش بننشرها.</p></section>')
    # The workshop packs (repair cases with measurements, as PDFs) had no route
    # from the site at all: not one link on the home page reached /warsha/.
    o.append('<section class="page" id="warsha-teaser">'
             '<h2 style="font-size:19px;margin-bottom:6px">باكات أعطال الموبايل</h2>'
             '<p style="margin:0 0 6px;font-size:14px;color:var(--muted)">ملفات PDF فيها الحالات والقياسات</p>'
             '<p style="margin:0"><a href="/warsha/">شوف باكات الورشة ←</a></p></section>')
    o.append(AD.format(slot="home-top"))
    o.append(f'''<section id="phones"><div class="filters">
<div class="row2"><input type="search" id="q" placeholder="ابحث باسم الموبايل، مثال: A17" aria-label="بحث">
<select id="band" aria-label="الفئة السعرية"><option value="">كل الأسعار</option>{bands}</select></div>
<div class="chips">{chips}</div>
<div style="font-size:13px;color:var(--muted)">ظاهر دلوقتي: <span id="count">{len(recs)}</span> موبايل</div>
</div><div class="grid">{''.join(cards)}</div>
<p id="empty" hidden class="note">مفيش موبايل مطابق للفلتر ده.</p></section>''')
    # Every phone page gets a plain link here, including the models a store
    # stopped listing: a page nothing links to is a page a crawler has to guess.
    by_brand = {}
    for sl, r in all_rows:
        by_brand.setdefault(BRANDS.get(r.get("brand"), r.get("brand") or ""), []).append((sl, r))
    hub_brands = "".join(
        f'<li><a href="/brand-{b}">{ar}</a></li>'
        for b, (ar, brands, _i, _d) in {"samsung": ("سامسونج", ["samsung"], 0, 0),
                                        "xiaomi": ("شاومي وريدمي", ["xiaomi", "redmi"], 0, 0),
                                        "infinix": ("إنفينكس", ["infinix"], 0, 0),
                                        "realme": ("ريلمي", ["realme"], 0, 0),
                                        "tecno": ("تكنو", ["tecno"], 0, 0),
                                        "honor": ("هونر", ["honor"], 0, 0),
                                        "oppo": ("أوبو", ["oppo"], 0, 0)}.items()
        if any((r.get("brand") or "").lower() in brands for _s, r in all_rows))
    o.append('<section class="page" id="brands"><h2>أسعار الموبايلات حسب الماركة</h2>'
             '<p style="font-size:13.5px;color:var(--muted)">صفحة لكل ماركة، فيها كل موديل بنقدر نأكد سعره.</p>'
             f'<ul class="hub-links">{hub_brands}'
             '<li><a href="/mobiles-under-10000">تحت 10,000 جنيه</a></li>'
             '<li><a href="compare-best-under-15000.html">تحت 15,000 جنيه</a></li>'
             '<li><a href="/mobiles-under-20000">تحت 20,000 جنيه</a></li>'
             '<li><a href="/mobiles-under-30000">تحت 30,000 جنيه</a></li></ul></section>')
    o.append('<section class="page" id="all-phones"><h2>كل الموبايلات</h2>'
             '<p style="font-size:13.5px;color:var(--muted)">كل صفحة موبايل على الموقع، بالاسم والمتجر. '
             'الموبايلات اللي المتاجر شالتها من عندها لسه موجودة هنا بآخر سعر شوفناه.</p>')
    for brand in sorted(by_brand):
        rows = sorted(by_brand[brand], key=lambda x: clean(x[1].get("name")))
        o.append(f'<p style="margin:10px 0 4px"><strong>{html.escape(brand)}</strong></p><ul style="columns:2;column-gap:22px;margin:0 0 8px;padding-inline-start:18px;font-size:14px">')
        for sl, r in rows:
            o.append(f'<li style="margin:3px 0"><a href="phone-{sl}.html">{html.escape(clean(r.get("name")))}</a></li>')
        o.append('</ul>')
    o.append('</section>')
    o.append(AD.format(slot="home-bottom"))
    o.append('<section class="page"><h2>مقارنة الفئة السعرية</h2>'
             '<p><a href="compare-best-under-15000.html">أفضل موبايل تحت 15 ألف جنيه في مصر ←</a></p>'
             '<p><a href="offers.html">عروض المتاجر على الموبايلات ←</a></p></section>')
    # the search, the price band and the brand chips only work if app.js is on the page
    o.append('<script src="app.js" defer></script>')
    o.append('<section class="page" id="comments"><h2>التعليقات</h2>'
             '<div class="comments-section" dir="rtl"><div id="hakanai-connect"></div></div></section>')
    o.append('<script async src="https://connect.hakanai.io/embed.js" '
             'data-key="cdad63ce-0a7d-4ebc-b60d-4b6b93ad2c00" data-page-id="index" data-theme="dark"></script>')
    o.append('<script src="ar-comments.js" defer></script>')
    o.append(FOOT)
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(fix_links("\n".join(o)))

def fix_links(s):
    """Rewrite internal .html links to the address the host actually serves.
    Cloudflare Pages 308-redirects /page.html to /page, so a link written as
    page.html costs a redirect hop and points at a URL that is not canonical."""
    s = s.replace('href="index.html#phones"', 'href="/#phones"')
    s = s.replace('href="index.html"', 'href="/"')
    s = s.replace('href="offers.html"', 'href="/offers"')
    s = s.replace('href="compare-best-under-15000.html"', 'href="/compare-best-under-15000"')
    s = s.replace('href="components/index.html"', 'href="/components/"')
    s = re.sub(r'href="phone-([A-Za-z0-9\-]+)\.html"', r'href="/phone-\1"', s)
    return s

BRAND_HUB = {"samsung": "brand-samsung", "xiaomi": "brand-xiaomi", "redmi": "brand-xiaomi",
             "infinix": "brand-infinix", "realme": "brand-realme", "tecno": "brand-tecno",
             "honor": "brand-honor", "oppo": "brand-oppo"}

def brand_link(r):
    """The hub page for this phone's brand, when one exists."""
    hub = BRAND_HUB.get((r.get("brand") or "").lower())
    if not hub:
        return ""
    import os as _os
    if not _os.path.exists(_os.path.join(ROOT, hub + ".html")):
        return ""
    ar = {"samsung": "سامسونج", "xiaomi": "شاومي", "redmi": "ريدمي", "infinix": "إنفينكس",
          "realme": "ريلمي", "tecno": "تكنو", "honor": "هونر", "oppo": "أوبو"}.get((r.get("brand") or "").lower(), "")
    label = f"كل موبايلات {ar} بأسعارها" if ar else "كل موبايلات الماركة دي"
    return f'<li><a href="/{hub}">{html.escape(label)}</a></li>'

def public_url(p):
    """The address the host actually serves. Cloudflare Pages redirects
    /page.html to /page, so the sitemap lists the extensionless form, and the
    home page as the bare root."""
    if p.endswith(".html"):
        p = p[:-5]
    return SITE + ("" if p == "index" else p)

# Section directories and the priority their index / child pages get. Anything
# not listed falls back to DEFAULT_PRI.
SECTION_PRI = {"components": ("0.7", "0.6"), "warsha": ("0.8", "0.6"),
               "design": ("0.6", "0.6"), "privacy-guide": ("0.4", "0.6")}
DEFAULT_PRI = ("0.5", "0.5")

def is_indexable(path):
    """A page belongs in the sitemap when it names itself as canonical on this
    host and does not ask robots to stay out. Nothing here changes a page: the
    sitemap follows whatever the page already says."""
    try:
        s = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return False
    if re.search(r'<meta[^>]+name=["\']robots["\'][^>]*noindex', s, re.I):
        return False
    m = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', s, re.I)
    return bool(m) and m.group(1).startswith(SITE)

def discover_pages():
    """Every page the host serves that asks to be indexed, found on disk, so a
    new phone, component or section lands in the sitemap without a list edit."""
    pages = [("index.html", "1.0")]
    for name in sorted(os.listdir(ROOT)):
        f = os.path.join(ROOT, name)
        if not name.endswith(".html") or name == "index.html" or not os.path.isfile(f):
            continue
        if name.startswith("google"):      # search-console verification file, not a page
            continue
        if not is_indexable(f):
            continue
        pri = "0.8" if name.startswith("phone-") else ("0.7" if name in LEGACY else "0.6")
        pages.append((name, pri))
    for sub in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, sub)
        if sub.startswith(".") or not os.path.isdir(d):
            continue
        pri_index, pri_child = SECTION_PRI.get(sub, DEFAULT_PRI)
        f = os.path.join(d, "index.html")
        if os.path.isfile(f) and is_indexable(f):
            pages.append((sub + "/", pri_index))
        for name in sorted(os.listdir(d)):
            cf = os.path.join(d, name)
            if name.endswith(".html") and name != "index.html" and os.path.isfile(cf) and is_indexable(cf):
                pages.append((sub + "/" + name, pri_child))
    return pages

LASTMOD_FILE = os.path.join(ROOT, "data", "lastmod.json")

_ISO_DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
_AR_DATE = re.compile(r"\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|ابريل|مايو|يونيو|يوليو|أغسطس|اغسطس|سبتمبر|أكتوبر|اكتوبر|نوفمبر|ديسمبر)(?:\s+\d{4})?")
_READ_STAMP = re.compile(r"آخر قراءة[^<]{0,40}")


def page_stamp(path):
    """Hash of a page with its daily read stamps stripped out.

    Every page carries the date it was read, so a plain hash would say the page
    changed every night. Google learns to ignore a lastmod that is always
    today, which is exactly what the site was telling it. What is left after
    the stamps is the part a reader came for: the price, the shelf, the specs.
    """
    try:
        s = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""
    return hashlib.sha1(_norm(s).encode("utf-8")).hexdigest()


_WINDOW = re.compile(r"آخر\s+\d+\s+يوم")
_NEIGHBOUR = re.compile(r'<li><a href="/phone-[^"]*">.*?</li>')


def _norm(s):
    """A page with everything that moves on its own stripped out, ready to hash.

    That is: the read dates, the rolling "last N days" count, and the two
    neighbouring phones the page recommends, whose prices move for reasons that
    have nothing to do with this phone.
    """
    s = _READ_STAMP.sub("", s)
    s = _ISO_DATE.sub("", s)
    s = _AR_DATE.sub("", s)
    s = _WINDOW.sub("آخر N يوم", s)
    return _NEIGHBOUR.sub("", s)


def _head_stamp(rel):
    """The same hash for the version in the last commit, so a page that really
    changed since then is told apart from one that only got a new stamp."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + rel],
                             capture_output=True, text=True, timeout=20)
        if out.returncode != 0 or not out.stdout:
            return ""
        return hashlib.sha1(_norm(out.stdout).encode("utf-8")).hexdigest()
    except Exception:
        return ""


def _git_date(rel):
    """The commit date of the last change to a file, used once to seed lastmod."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%ad",
                              "--date=short", "--", rel],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out if re.fullmatch(r"20\d\d-\d\d-\d\d", out) else ""
    except Exception:
        return ""


def _price_change_date(slug, hist):
    """The last day this phone's own price actually moved, per retailer and
    variant, so a page that only got a fresh read stamp keeps its old date."""
    rows = hist.get(slug) or []
    last, changed, first = {}, "", ""
    for r in sorted(rows, key=lambda x: x.get("date") or ""):
        d = r.get("date") or ""
        if not d:
            continue
        first = first or d
        key = (r.get("retailer"), r.get("variant"))
        price = r.get("price")
        if key in last and price != last[key] and d > changed:
            changed = d
        last[key] = price
    return changed or first


def sitemap(pages=None):
    pages = discover_pages() if pages is None else pages
    today = date.today().isoformat()
    state = {}
    if os.path.exists(LASTMOD_FILE):
        try:
            state = json.load(open(LASTMOD_FILE, encoding="utf-8"))
        except Exception:
            state = {}
    hist = {}
    try:
        hist = json.load(open(os.path.join(ROOT, "data", "price_history.json"), encoding="utf-8"))
    except Exception:
        pass
    o = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    seen, fresh = set(), {}
    for p, _pri in pages:
        u = public_url(p)
        if u in seen:
            continue
        seen.add(u)
        f = os.path.join(ROOT, p, "index.html") if p.endswith("/") else os.path.join(ROOT, p)
        h = page_stamp(f)
        prev = state.get(u)
        if prev and h and prev.get("h") == h:
            d = prev.get("d") or today          # nothing changed: keep the old date
        elif prev:
            d = today                           # the page itself changed
        elif _head_stamp(p) and _head_stamp(p) != h:
            d = today                           # first run: it did change since HEAD
        elif p.startswith("phone-"):
            d = _price_change_date(p[6:-5], hist) or _git_date(p) or today
        else:
            d = _git_date(p) or today           # first run: the real commit date
        fresh[u] = {"d": d, "h": h}
        o.append(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>")
    o.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(o) + "\n")
    json.dump(fresh, open(LASTMOD_FILE, "w", encoding="utf-8"),
              ensure_ascii=False, indent=0, sort_keys=True)
    # One sitemap only. Four addresses for the same list gave Google four
    # chances to fail and it read none of them, so the extras are gone.
    for gone in ("sitemap-2.xml", "sitemap.txt", "sitemap_index.xml"):
        try:
            os.remove(os.path.join(ROOT, gone))
        except OSError:
            pass
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(
        "User-agent: *\nAllow: /\nSitemap: " + SITE + "sitemap.xml\n")
    return len(seen)

def write_sitemap():
    """Refresh sitemap.xml + robots.txt without rebuilding any page."""
    return sitemap()

if __name__ == "__main__":
    data = json.load(open(os.path.join(ROOT, "data", "phones.json"), encoding="utf-8"))
    for _s, _r in data.items():
        _r["name"] = model_label(_s, _r.get("brand"))
        _r["name_ar"] = model_label_ar(_s, _r.get("brand"))
    priced = [(s, r) for s, r in data.items() if r.get("offers")]
    priced.sort(key=lambda x: (x[1]["retailer_price"] is None, x[1]["retailer_price"] or 0))
    for _s, _r in data.items():
        NAMES[_s] = clean(_r.get("name"))
    for _s, _r in priced:
        CATALOG[_s] = (display_name(_r.get("name")), _r.get("retailer_price"))
        BRANDS[_s] = _r.get("brand")
    unlisted = [(s, r) for s, r in data.items() if not r.get("offers") and r.get("unlisted")]
    for _s, _r in unlisted:
        BRANDS[_s] = _r.get("brand")
    made = [page(s, r) for s, r in priced] + [page(s, r) for s, r in unlisted]
    index(priced, unlisted)
    n = sitemap()
    print("published", len(made), "phone pages,", n, "sitemap urls")
