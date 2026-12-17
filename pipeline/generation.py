#!/usr/bin/env python3
"""Which generation a page and a variant belong to.

A phone page is about one handset: the 4G model or the 5G one. A variant row
that names the other generation is a different product, so it must never be
listed as one of this page's versions, whatever its storage and RAM say. This
module is the single place that decides that, so the price table, the history
block and the nightly merge all apply the same rule.
"""
import re

_G5 = re.compile(r"(?<![0-9A-Za-z])5G(?![0-9A-Za-z])", re.I)
_G4 = re.compile(r"(?<![0-9A-Za-z])4G(?![0-9A-Za-z])", re.I)


def generation(text):
    """'5g', '4g', 'both' or None when the label says nothing about generation."""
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
    """The page's own generation: the slug first, then the model name."""
    g = generation((slug or "").replace("-", " "))
    return g or generation(name)


def same_generation(variant, page_gen):
    """Keep neutral labels and the page's own generation; drop the other one."""
    g = generation(variant)
    if not page_gen or not g or g == "both":
        return True
    return g == page_gen
