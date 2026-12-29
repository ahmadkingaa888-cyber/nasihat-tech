# Refreshing the prices (the nightly run)

Everything the site shows comes from a store page that was actually loaded. Nothing is computed,
guessed or carried forward from a search card. This file is the procedure, so a later run does not
have to rediscover it.

## Read noon in the cloud browser, never through the fetch tool

The plain fetch tool serves cached copies of noon pages. Two fetches of the same product page come back
with identical numbers even when the page has moved, and the numbers are old. On 7 December the Galaxy
A36 product page fetched that way showed 21,499 with 2,149 ratings while the real page in a browser
showed 20,999 with 2,217 ratings. A refresh built on the fetch tool reported "no changes" and would have
left 17 stale prices live, which is worse than no refresh at all, because the site would keep claiming a
fresh date.

So: open each noon product page in the cloud browser and read the price, the old price, the store's own
discount and the rating count off the rendered page. A rating or review count that does not move between
two runs is a warning that the copy is cached, not proof that nothing changed.

Take the browser in short windows and hand it back when the slice is done.

## What can be fetched from where

| Source | How to read it | Notes |
| --- | --- | --- |
| noon product page (`noon.com/egypt-ar/.../N.../p/`) | cloud browser only | the only reliable price source. Read the price, the old price and the store's own discount from the rendered page. |
| noon search page | do not use for prices | cards lag the product page (proved on the Galaxy A16: card 10,899/17%, page 11,000/16%). |
| Jumia | product pages readable in the cloud browser | 403 on a plain fetch, but a real product page loads in the browser and carries its price and stock state in `application/ld+json`. A category page like `/mlp-samsung-a17/` is a listing, not a product page, so it cannot verify a variant. An `OutOfStock` page keeps the last verified figure rather than a new one. |
| B.TECH | product pages readable in the cloud browser | its own search returns "Page Not Found", but a product URL loads and carries the price and stock state in `application/ld+json`. Its offers are inline in `pipeline/prices.py` with their product URLs. |
| Amazon.eg | not readable | renders nothing readable. |

A plain fetch of a noon page from a local script also times out, so the refresh has to run where the
cloud browser is available.

## Steps

1. Pick the models to refresh. All of them is fine, but a rolling slice keeps a run short.
2. For each model, read `product_url` from its offer in `data/phones.json`. Only models that have one
   can be refreshed.
3. Open each product page in the cloud browser and read, in this order: the current price, the store's
   own old price, its own discount percentage, and the rating count.
4. Accept the reading only when all of these hold:
   - the page title carries our variant's storage **and** RAM tokens (128 جيجا and 4 جيجا رام, and so on);
   - exactly one offer matches the model, so no two pages can disagree about it;
   - the page price is within 25% of the figure we already show;
   - the page's old price is not below our current figure.
   A mismatch means the page is a different variant, not that the price moved. Leave it alone and note it.
   - a move larger than 25% is accepted only when the page name carries our exact storage and RAM, the
     product code (the SKU in the product URL) and the seller both match the last accepted read, the row is
     in stock, and two consecutive reads return the same figure from the same seller. Two reads that
     disagree, a name that does not match, or a previous row with no recorded seller (so there is nothing
     to compare against) mean the row is left alone and reported. A big number is not evidence by itself.

   The seller is part of the identity, not a detail. A noon product page is a shelf, not a seller: it lists
   every offer on that product code and shows whichever one is selected. On 19 December the Redmi 15 4G page
   (SKU N70243999V) carried four sellers between 14,661 and 19,555, a 33% spread on one phone, and the
   selected offer can be a different seller on a later read. So a price that moves when the seller changed is
   not a price move: leave the row alone, record both sellers, and report it. Read the seller from the page's
   own line ("يتم البيع عبر …") and the product code from the URL, never from the product name.

   The date on a row means the last time it was READ, not the last time it changed: every row read in a run
   carries that run's date even when the price did not move. A store page that answers out-of-stock, or
   returns no price on two reads, gets `unavailable` with the check date: the page then says the device is
   not available now, the row keeps its last figure with that date, and it never sets "يبدأ من".
5. Apply the sweep with `python3 pipeline/accept.py <sweep.json> --write`: it enforces the
   variant-name, product-code and 25% checks, writes the row, keeps the shelf, and records a
   seller change on the row (`seller_history`: date, from, to) so the history can keep one
   series per seller. Then write accepted readings to `data/price_overrides.json` in the same shape as the existing entries
   (retailer, variant, price, old_price, discount, product_url, seller, read_in, rating). `seller` is the
   name the page prints for who is selling the offer, or null when the page names none; `pipeline/identity.py`
   compares it with the previous row. Update the `_note` with the time and
   say it was read in a browser. Never compute a percentage by comparing two stores; a discount is only
   ever the store's own.
6. Rebuild in this order:
   `prices.py` then `build.py` then `offers.py` then `compare.py`, then `history.py` to append today's row.
7. Publish the built files, then check one page by a content marker (a price string), not by file length.
   Push `data/lastmod.json` with `sitemap.xml` and `robots.txt` every run: it is the per-page lastmod
   state, and an unchanged page keeps its old date only because that file remembers it. There is one
   sitemap now (`sitemap.xml`). `sitemap-2.xml`, `sitemap.txt` and `sitemap_index.xml` were four
   addresses for the same list, Google read none of them, and they are gone: build.py deletes them if
   they reappear.
   `push.py` pings IndexNow on its own after a successful push (Bing, Yandex, Seznam, Naver),
   so every publish is also a re-crawl request; the line `indexnow: N url(s) -> HTTP 200`
   confirms it. To submit by hand: `python3 pipeline/indexnow.py` (all sitemap URLs) or
   `python3 pipeline/indexnow.py <url> ...` (just the pages that moved). The key file
   `f6a1d1dba776d2e90bc046cbc09c3236.txt` must stay at the site root: it is how the engines
   verify we own the host. Google does not accept IndexNow; its lane stays Search Console.

## The shelf: every offer on the page, refreshed with the price

A noon product page lists every seller's offer on that product code, and the page
shows one of them as its price. The headline «يبدأ من» on the site is the cheapest
offer anyone can buy, so the shelf is part of the data, not a detail:

- Read it in the same browser pass, from the product page's own embedded offers
  (fetch the page with the browser session and parse each `offer_code` block:
  `store_name`, `price`, `sale_price` (the number the drawer shows, so the sale
  price when it is not null), `stock`, `is_returnable`).
- Write it to the row as `offers_shelf`: seller, price, available, returnable and
  the offer code, cheapest first. A row read without its shelf keeps the last one.
- The offer code is what makes the headline button honest: the link is the product
  page plus `?o=<code>`, which opens that seller's offer at that price. If a code
  is missing, the button falls back to the plain product page, never to a link
  that opens a different price.
- The badge «غير قابل للإرجاع» comes only from the store's own `is_returnable`
  being false; «بايع جملة» only when the seller's own name says so. Nothing here is
  our judgement of a seller.
- After publishing, open two or three of the generated `?o=` links in the browser
  and check the page opens on the seller and the price the site states.

## Hours

The nightly run is scheduled for 04:00 local time, and that schedule is the authorization to publish.
Publish the verified readings in the same run that read them: a run that reads prices and then discards
them is worse than useless, because the site keeps a fresh date on an old figure. Nothing else restricts
the hour, and a page-only or image-only publish is fine at any time.

## A price that jumps is not a price (the volatility hold)

One page and one seller can start swinging: on 22-23 December the Infinix Note 60 5G
256/8+8 went 18,599 → 22,499 → 18,799 in three days, same product code, same seller.
A visitor who sees the headline number change every day stops trusting the whole page,
which costs more than a figure that is a day old.

The rule, enforced in `pipeline/accept.py`:

- Track every move bigger than 10% on the same product page and the same seller. A
  seller change is not a move and is excluded (`seller_history` already records those).
- Two such moves inside five days mark the row `volatile`: it keeps
  `volatile_price` (the last stable figure) and `volatile_window` (the dates that figure
  held, e.g. «20-21 ديسمبر»).
- **The published price stays the latest real reading.** The stable figure is only a
  labelled reference under it: «سعر متقلب — آخر قراءة … / آخر سعر مستقر: 18,599 (20-21 ديسمبر)».
  The «يبدأ من» headline and the buy copy also use the latest real reading, with the
  same warning line under them. Never write the stable figure into the history or
  publish it as today's price.
- The mark lifts by itself only after five quiet days with the price within 10% of the
  stable figure.
- Every run prints the volatile rows; report them in the morning.

`data/price_history.json` holds observed readings only. A reference figure that was not
observed on that date never goes in there.

## A shelf read on an earlier run is a reference, not a price (standing rule)

The shelf is what makes the site a comparison, so it never disappears. Every shelf entry carries
`read`, the date it was actually read (`accept.py` stamps it with the run date).

- The headline («يبدأ من»), the row price and the buy link come only from today's reading and from
  shelf entries whose `read` equals the row's own date. A stale entry never lowers the published
  number (`prices.py` filters them out of both the row override and the headline candidates).
- A stale entry stays on the page next to the others, labelled «آخر قراءة: <date>», so the visitor
  still compares stores and sees the figure may have moved. Deleting it is the one thing not allowed:
  a page with a single store is not a comparison, and a comparison with an honest date is worth more
  than an empty list.
- A seller change is not a price move. When the row's `seller_history` shows a switch on the row's
  own date, the page says so under the price («العرض ده من متجر مختلف عن آخر قراءة…»). A visitor who
  sees +19% with no reason concludes the site is broken.

## Run order when a previous run skipped the shelves

1. Read the shelves for every row that lost one, and restore the comparison.
2. Then chase anything the parse missed (the store's printed struck price for the discount badge).
3. Name the rows whose shelf cannot be read at all, by model, in the morning report.

## What must never happen

- A page going live without at least one retailer price fetched and parsed in that run.
- A store shown with a price that is not the one being displayed, or linked with a page that was not
  loaded and confirmed to carry that model at that price.
- A discount taken from a search card.
- A percentage calculated by us from two stores' prices.
- A refresh that reports "no changes" without a second, independent read to back it up.
- An offer link whose page has become a different product. If the page title no longer carries the
  same model, the offer is removed from the row in the same run, not noted and left for later. A row
  with one correct offer is worth more than a row with two offers where one of them buys a different
  device. On 29 December the A17 4G Jumia link (133913323) began serving «Android Mobile» at 8,850
  instead of the A17 at 14,026; it was replaced with the same variant's own page, and the old link
  would have been removed if no correct page existed.
- A row left open every run because it has no product link. If no page carries the variant, write the
  decision into the row («مفيش لينك منتج») and stop chasing it nightly; revisit only when the store
  changes its listing.
- A row whose variant names the other generation than the page it sits on. A 5G row belongs on the 5G
  model's page, never on the 4G page, whatever its storage and RAM say: `pipeline/generation.py` holds
  the rule, `prices.py` drops such a row and prints "dropped other-generation row", and the price
  history applies the same test. On 17 December the A17 4G page carried the A17 5G's B.TECH row
  (22,480) and Jumia's 18,999 row; both were removed, and the two pages now link to each other under
  "النسخة التانية". Read B.TECH A17 5G only under `samsung-galaxy-a17-5g`.

<!-- 2026-12-10 05:11 EET: retrigger a deployment after the previous upload hung at the deploy step. No content change. -->
