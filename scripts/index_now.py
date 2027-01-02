#!/usr/bin/env python3
"""Tell search engines which pages just changed (IndexNow: Bing, and the others that share the list).

The Site upkeep Action runs this after each publish. It sends the public addresses of the pages that
changed and nothing else. IndexNow wants a key file at the site root to prove the site is ours; the key
is public by design. It never fails the Action: a missed ping only means a slower visit.

    python3 scripts/index_now.py OLD_COMMIT [--dry-run]
"""
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOST = "nevadacitynugget.com"
KEY = "506c9bab50a952ec1a2496306d4b5a99"
ENDPOINT = "https://api.indexnow.org/indexnow"


def changed_pages(old):
    """Pages in the sitemap whose files differ between the old commit and now."""
    if not re.fullmatch(r"[0-9a-f]{40}", old) or set(old) == {"0"}:
        return []
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", old, "HEAD", "--", "*.html"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    listed = set(re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8")))
    urls = [f"https://{HOST}/" + re.sub(r"(^|/)index\.html$", r"\1", f) for f in out if f]
    return [u for u in urls if u in listed]


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    try:
        urls = changed_pages(args[0] if args else "")
        print(f"{len(urls)} changed page(s)", *urls, sep="\n  ")
        if not urls or "--dry-run" in sys.argv:
            return
        data = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls})
        req = urllib.request.Request(ENDPOINT, data=data.encode("utf-8"),
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        with urllib.request.urlopen(req, timeout=20) as r:
            print("IndexNow answered", r.status)
    except Exception as e:  # never let a ping fail a publish
        print("IndexNow skipped:", e)


if __name__ == "__main__":
    main()
