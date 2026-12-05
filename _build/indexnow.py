#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex, Seznam, Naver…) which gredami.com pages changed.

Run by .github/workflows/indexnow.yml after a push to main:

    python3 _build/indexnow.py BEFORE AFTER      pages changed between two commits
    python3 _build/indexnow.py --all             every indexed page (first run)
    add --dry-run to print the addresses without sending them

The site is deployed by Cloudflare Workers Builds from the same push, so the
script first waits until gredami.com serves the new version of each changed
page, byte for byte: a search engine fetching an address the moment it is
announced must find the new page, not the old one.

The key is public by design: IndexNow checks it at https://gredami.com/<key>.txt.
Pages carrying noindex (legal notice, 404) are never sent.
"""
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOST = "gredami.com"
KEY = "dba82ef4ae5a4c0d2a20f5a1c64487f8"
ENDPOINT = "https://api.indexnow.org/indexnow"
WAIT_SECONDS = 15 * 60


def url_for(path):
    """about.html → /about, fr/index.html → /fr/, as the pages link themselves."""
    p = path[: -len(".html")]
    if p == "index":
        return f"https://{HOST}/"
    if p.endswith("/index"):
        return f"https://{HOST}/{p[: -len('index')]}"
    return f"https://{HOST}/{p}"


def indexed(path):
    f = ROOT / path
    return (f.is_file() and path.endswith(".html") and not path.startswith(("_", "."))
            and 'name="robots" content="noindex' not in f.read_text(encoding="utf-8"))


def changed_pages(before, after):
    if not before or set(before) == {"0"}:          # first push of a branch
        return all_pages()
    out = subprocess.run(["git", "diff", "--name-only", before, after],
                         cwd=ROOT, check=True, capture_output=True, text=True).stdout
    return sorted(p for p in out.split() if indexed(p))


def all_pages():
    out = subprocess.run(["git", "ls-files", "*.html"],
                         cwd=ROOT, check=True, capture_output=True, text=True).stdout
    return sorted(p for p in out.split() if indexed(p))


def live(url, stamp):
    req = urllib.request.Request(f"{url}?indexnow={stamp}",
                                 headers={"User-Agent": "gredami-indexnow"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read()
    except (urllib.error.URLError, TimeoutError):
        return None


def wait_until_live(pages):
    """Until every page is served as committed, or WAIT_SECONDS pass."""
    waiting = {p: (ROOT / p).read_bytes() for p in pages}
    deadline = time.time() + WAIT_SECONDS
    while waiting and time.time() < deadline:
        stamp = int(time.time())
        waiting = {p: b for p, b in waiting.items() if live(url_for(p), stamp) != b}
        if waiting:
            time.sleep(20)
    return sorted(waiting)


def main(argv):
    dry = "--dry-run" in argv
    args = [a for a in argv if a != "--dry-run"]
    pages = all_pages() if args[:1] == ["--all"] else changed_pages(*args[:2])
    if not pages:
        print("no indexed page changed: nothing to send")
        return 0
    urls = [url_for(p) for p in pages]
    print("\n".join(urls))
    if dry:
        return 0

    late = wait_until_live(pages)
    if late:
        # Sent anyway: the engines come back later, and a missed announcement
        # is worse than an early one.
        print("not live after the wait, sent anyway:", ", ".join(late))

    body = json.dumps({"host": HOST, "key": KEY,
                       "keyLocation": f"https://{HOST}/{KEY}.txt",
                       "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow {r.status}: {len(urls)} address(es) sent")
            return 0
    except urllib.error.HTTPError as e:
        print(f"IndexNow refused ({e.code}): {e.read().decode(errors='replace')}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
