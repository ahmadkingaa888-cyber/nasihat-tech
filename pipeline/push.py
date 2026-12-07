#!/usr/bin/env python3
"""Push files to the GitHub repo through the contents API, using a token file.

The token is read from the file named by $GH_TOKEN_FILE, used in memory for the
request, and never printed. One PUT per file; existing files are looked up first
for the blob sha the API requires to replace them.

Usage: GH_TOKEN_FILE=<path> python3 pipeline/push.py <path> [<path> ...]
"""
import base64, json, os, sys, urllib.parse, urllib.request

REPO = "ahmadkingaa888-cyber/nasihat-tech"
BRANCH = "main"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = f"https://api.github.com/repos/{REPO}/contents/"


def token():
    path = os.environ.get("GH_TOKEN_FILE")
    if not path or not os.path.exists(path):
        sys.exit("GH_TOKEN_FILE is not set or does not exist")
    with open(path, "rb") as fh:
        return fh.read().strip().decode()


def call(method, url, tok, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {tok}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return {"_status": e.code, "message": e.read().decode()[:200]}
    except Exception as e:
        return {"_status": 0, "message": str(e)[:200]}


def push(tok, path):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return f"{path}: missing locally"
    content = base64.b64encode(open(full, "rb").read()).decode()
    url = API + urllib.parse.quote(path)
    body = {"message": f"Update {path}", "content": content, "branch": BRANCH}
    existing = call("GET", f"{url}?ref={BRANCH}", tok)
    if isinstance(existing, dict) and existing.get("sha"):
        body["sha"] = existing["sha"]
    res = call("PUT", url, tok, body)
    if isinstance(res, dict) and (res.get("content") or {}).get("sha"):
        return f"{path}: ok"
    return f"{path}: FAILED {res.get('_status', '')} {res.get('message', '')}".strip()


if __name__ == "__main__":
    tok = token()
    for p in sys.argv[1:]:
        print(push(tok, p), flush=True)
