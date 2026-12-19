"""Who is actually being read on a store page.

A product page is a shelf, not a seller. noon lists every offer on one product
code and shows whichever offer is selected, and those offers can sit 30% apart:
on 19 December the Redmi 15 4G page (SKU N70243999V) carried four sellers
between 14,661 and 19,555. Two reads of the same URL an hour apart can therefore
be two different sellers, and the price difference between them is not a price
move. The product name does not distinguish them, so the name alone is not an
identity.

identity.py gives the two fields that do: the product code from the URL and the
seller the page names. A reading may only be accepted as a move when both match
the previous accepted reading.
"""

import re


def sku_from_url(url):
    """The store's product code from a product URL, or None.

    noon product URLs end in /<SKU>/p/ ; the SKU is the path segment before 'p'.
    """
    if not url:
        return None
    parts = [p for p in url.split("?")[0].split("/") if p]
    for i, part in enumerate(parts):
        if part == "p" and i:
            return parts[i - 1]
    return None


def normalize_seller(name):
    """Seller names come back with stray spacing and Arabic/Latin mixes."""
    if not name:
        return None
    return re.sub(r"\s+", " ", str(name)).strip().casefold() or None


def same_identity(prev, cur):
    """True only when code and seller both match.

    prev and cur are override entries (dicts with product_url and seller).
    A missing seller on either side is not a match: an identity that was never
    recorded cannot be confirmed later, and guessing it is how a shelf rotation
    gets published as a price move.
    """
    prev_sku, cur_sku = sku_from_url(prev.get("product_url")), sku_from_url(cur.get("product_url"))
    prev_seller = normalize_seller(prev.get("seller"))
    cur_seller = normalize_seller(cur.get("seller"))
    if not prev_sku or not cur_sku or prev_sku != cur_sku:
        return False
    if not prev_seller or not cur_seller or prev_seller != cur_seller:
        return False
    return True


def describe(entry):
    """Short identity string for reports and run logs."""
    return "%s | %s" % (sku_from_url(entry.get("product_url")) or "no-sku",
                        entry.get("seller") or "seller not recorded")
