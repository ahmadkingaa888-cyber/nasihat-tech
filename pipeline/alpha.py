#!/usr/bin/env python3
"""Make the white studio background of the product renders transparent.

Only white connected to the edge of the picture is cleared, so a white phone
body keeps its white. Rewrites img/*.webp in place (longest side 900) and the
450 px copy beside it.

Run: python3 pipeline/alpha.py
"""
import glob, os
import numpy as np
from scipy import ndimage
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMGDIR = os.path.join(ROOT, "img")
TOL = 26  # how far from white still counts as background


def clear_white(im):
    a = np.array(im.convert("RGBA"))
    rgb, alpha = a[..., :3].astype(np.int16), a[..., 3]
    near_white = rgb.min(axis=2) >= 255 - TOL
    lab, n = ndimage.label(near_white)
    if n == 0:
        return im.convert("RGBA")
    edge = np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]])
    keep = set(int(v) for v in np.unique(edge) if v)
    bg = np.isin(lab, list(keep))
    alpha = np.where(bg, 0, alpha)
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha]), "RGBA")


def main():
    files = [f for f in sorted(glob.glob(os.path.join(IMGDIR, "*.webp")))
             if not f[:-5].endswith("-450")]
    for f in files:
        base = f[:-5]
        im = clear_white(Image.open(f))
        w, h = im.size
        s = min(1.0, 900 / max(w, h))
        big = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
        big.save(f, "WEBP", quality=86, method=6)
        small = big.resize((max(1, round(big.width * .5)), max(1, round(big.height * .5))), Image.LANCZOS)
        small.save(base + "-450.webp", "WEBP", quality=84, method=6)
    print("processed", len(files), "images")


if __name__ == "__main__":
    main()
