#!/usr/bin/env python3
"""Push files to the GitHub repo in a single commit, using a token file.

The token is read from the file named by $GH_TOKEN_FILE, used in memory for the
request, and never printed.

Why one commit: Cloudflare Pages builds the site once per push to main, and the
free plan allows 500 builds a month. Pushing file by file made a nightly run of
60 files 60 builds, which runs the quota out in about a week. So every file in
a run becomes a blob, all the blobs go into one tree on top of the branch tip,
one commit is created, and the branch ref is moved once.

Usage: GH_TOKEN_FILE=<path> python3 pipeline/push.py <path> [<path> ...]

A path written as !<path> deletes that file in the same commit.
"""
import base64, json, os, sys, urllib.request

REPO = "ahmadkingaa888-cyber/nasihat-tech"
BRANCH = "main"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = f"https://api.github.com/repos/{REPO}/git/"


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


def err(res):
    return f"{res.get('_status', '')} {res.get('message', '')}".strip()


def push(tok, paths):
    """One commit for the whole batch. Returns one line per file plus a summary."""
    ref = call("GET", f"{API}ref/heads/{BRANCH}", tok)
    tip = (ref.get("object") or {}).get("sha")
    if not tip:
        return f"FAILED to read the {BRANCH} tip: {err(ref)}"
    commit = call("GET", f"{API}commits/{tip}", tok)
    base_tree = (commit.get("tree") or {}).get("sha")
    if not base_tree:
        return f"FAILED to read the tree of {tip[:7]}: {err(commit)}"

    entries, lines = [], []
    for p in paths:
        rel = p.replace(os.sep, "/")
        while rel.startswith("./"):
            rel = rel[2:]
        if rel.startswith("!"):
            # "!path" removes that file in the same commit (GitHub deletes a
            # tree entry whose sha is null).
            rel = rel[1:]
            entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": None})
            lines.append(f"{rel}: removed")
            continue
        full = os.path.join(ROOT, rel)
        if not os.path.exists(full):
            lines.append(f"{p}: missing locally")
            continue
        content = base64.b64encode(open(full, "rb").read()).decode()
        blob = call("POST", f"{API}blobs", tok, {"content": content, "encoding": "base64"})
        sha = blob.get("sha")
        if not sha:
            lines.append(f"{p}: FAILED blob {err(blob)}")
            continue
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": sha})
        lines.append(f"{p}: staged")

    if not entries:
        return "\n".join(lines) or "nothing to push"

    tree = call("POST", f"{API}trees", tok, {"base_tree": base_tree, "tree": entries})
    tree_sha = tree.get("sha")
    if not tree_sha:
        return "\n".join(lines + [f"FAILED tree: {err(tree)}"])

    msg = f"Update {len(entries)} file(s)" if len(entries) > 1 else f"Update {entries[0]['path']}"
    new = call("POST", f"{API}commits", tok,
               {"message": msg, "tree": tree_sha, "parents": [tip]})
    sha = new.get("sha")
    if not sha:
        return "\n".join(lines + [f"FAILED commit: {err(new)}"])

    upd = call("PATCH", f"{API}refs/heads/{BRANCH}", tok, {"sha": sha, "force": False})
    moved = (upd.get("object") or {}).get("sha") == sha
    lines = [l.replace(": staged", ": ok") for l in lines]
    lines.append(f"commit {sha[:7]} on {BRANCH}: "
                 + ("pushed" if moved else f"FAILED ref {err(upd)}"))
    if moved:
        # A publish is also a request to re-crawl: ping IndexNow (Bing, Yandex).
        # Never fatal: the pages are live whether or not the ping lands.
        try:
            import indexnow
            st, detail = indexnow.submit(indexnow.sitemap_urls())
            lines.append(f"indexnow: {len(indexnow.sitemap_urls())} url(s) -> HTTP {st}"
                         + ("" if st in (200, 202) else f" {detail}"))
        except Exception as e:
            lines.append(f"indexnow: skipped ({str(e)[:80]})")
    return "\n".join(lines)


def refuse_foreign_paths(paths):
    """This repo also carries other work (the /games/ pages among it). A push from
    this pipeline must never touch a path outside the phones site: refuse loudly
    before the token is even read, instead of relying on the caller's list."""
    bad = []
    for p in paths:
        rel = p.replace(os.sep, "/").lstrip("!")
        while rel.startswith("./"):
            rel = rel[2:]
        if rel == "games" or rel.startswith("games/"):
            bad.append(p)
    if bad:
        sys.exit("REFUSED: this pipeline does not push under games/ — "
                 + ", ".join(bad) + "\nNothing was uploaded. Remove those paths and run again.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: GH_TOKEN_FILE=<path> python3 pipeline/push.py <path> [<path> ...]")
    refuse_foreign_paths(sys.argv[1:])
    print(push(token(), sys.argv[1:]), flush=True)
