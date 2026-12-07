#!/usr/bin/env python3
"""Fetch, trim and export phone product images.

Input: data/images.json
  { "<slug>": { "front": "<image url>", "back": "<image url>", "source": "<page it came from>" } }

Output: img/<slug>-front.webp and img/<slug>-back.webp
  - trimmed of the surrounding blank area (transparent or white)
  - longest side 900 px, plus a 450 px copy at img/<slug>-front-450.webp
  - never upscaled, never padded, no placeholder produced if the fetch fails

Run: python3 pipeline/images.py [slug ...]
"""
import json, os, sys, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMGDIR = os.path.join(ROOT, "img")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"


def fetch(url, dest):
    subprocess.run(["curl", "-sL", "-m", "30", "-A", UA, "-o", dest, url], check=False)
    return os.path.exists(dest) and os.path.getsize(dest) > 2000


def trim(im):
    """Crop the blank border, whether the padding is transparent or plain white."""
    from PIL import Image, ImageChops
    im = im.convert("RGBA")
    alpha = im.split()[3]
    bbox = alpha.getbbox() if alpha.getextrema()[0] < 250 else None
    if bbox is None:
        # no meaningful transparency: trim against white
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        diff = ImageChops.difference(im, bg).convert("L")
        bbox = diff.point(lambda v: 255 if v > 12 else 0).getbbox()
    return im.crop(bbox) if bbox else im


def export(im, base):
    from PIL import Image
    w, h = im.size
    scale = min(1.0, 900 / max(w, h))
    big = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    out = f"{base}.webp"
    big.save(out, "WEBP", quality=86, method=6)
    small = big.resize((max(1, round(big.width * 0.5)), max(1, round(big.height * 0.5))), Image.LANCZOS)
    small.save(f"{base}-450.webp", "WEBP", quality=84, method=6)
    return os.path.getsize(out) + os.path.getsize(f"{base}-450.webp"), big.size


def main():
    cfg_path = os.path.join(ROOT, "data", "images.json")
    if not os.path.exists(cfg_path):
        print("no data/images.json, nothing to do")
        return
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    only = set(sys.argv[1:])
    os.makedirs(IMGDIR, exist_ok=True)
    done = 0
    for slug, spec in cfg.items():
        if slug.startswith("_"):
            continue
        if only and slug not in only:
            continue
        for angle in ("front", "back"):
            url = spec.get(angle)
            if not url:
                continue
            tmp = f"/tmp/img-{slug}-{angle}"
            if not fetch(url, tmp):
                print(f"  {slug} {angle}: fetch failed, skipped")
                continue
            try:
                from PIL import Image
                im = trim(Image.open(tmp))
            except Exception as e:
                print(f"  {slug} {angle}: unreadable ({e})")
                continue
            total, size = export(im, os.path.join(IMGDIR, f"{slug}-{angle}"))
            print(f"  {slug} {angle}: {size[0]}x{size[1]} -> {total // 1024} KB")
            done += 1
    print(f"images written: {done}")


if __name__ == "__main__":
    main()
