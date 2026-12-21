#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex, Seznam, Naver) that the site changed.

Google ignores IndexNow; this is the fast lane for the engines that accept it.
The key is a 32-character hex string kept in a file at the site root named
<key>.txt that contains the key itself, so any engine can verify we own the host.
That file is committed (f6a1d1dba776d2e90bc046cbc09c3236.txt) and served at
https://nasihat-tech.pages.dev/<key>.txt.

Usage:
  python3 pipeline/indexnow.py              # submit every URL in sitemap.xml
  python3 pipeline/indexnow.py <url> [...]  # submit just these URLs

Exit code is 0 when the endpoint answers 200 or 202, 1 otherwise. A failure here
never invalidates a publish: the pages are already live, this only asks for a
re-crawl.
"""
import glob
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "nasihat-tech.pages.dev"
ENDPOINT = "https://api.indexnow.org/indexnow"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def key():
    for path in glob.glob(os.path.join(ROOT, "*.txt")):
        name = os.path.basename(path)[:-4]
        if re.fullmatch(r"[0-9a-f]{32}", name):
            return name
    raise SystemExit("no 32-hex key file at the site root")


def sitemap_urls():
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as fh:
        return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", fh.read())


def submit(urls, k=None):
    k = k or key()
    body = json.dumps({
        "host": HOST,
        "key": k,
        "keyLocation": f"https://{HOST}/{k}.txt",
        "urlList": list(urls),
    }).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": UA,
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]
    except Exception as e:  # network down: not a publish failure
        return 0, str(e)[:300]


if __name__ == "__main__":
    urls = sys.argv[1:] or sitemap_urls()
    if not urls:
        sys.exit("no URLs to submit")
    status, detail = submit(urls)
    ok = status in (200, 202)
    print(f"indexnow: {len(urls)} url(s) -> HTTP {status}"
          + ("" if ok else f" {detail}"), flush=True)
    sys.exit(0 if ok else 1)
