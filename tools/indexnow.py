#!/usr/bin/env python3
"""Tell Bing and the other IndexNow search engines that pages changed. Run it after a push.

    python3 tools/indexnow.py            every page in sitemap.xml
    python3 tools/indexnow.py --dry-run  only show what would be sent

Sends only the public page addresses and the public key file in this folder.
Google does not use IndexNow.
"""
import json, re, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BASE = "https://mrsshh.github.io/candlepage/"
KEY = "8bba45731550199da94ce71f85bae4f1"
urls = re.findall(r"<loc>(.*?)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))
data = {"host": "mrsshh.github.io", "key": KEY, "keyLocation": f"{BASE}{KEY}.txt", "urlList": urls}
if "--dry-run" in sys.argv:
    print(json.dumps(data, indent=1)); sys.exit()
req = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(data).encode(), {"Content-Type": "application/json; charset=utf-8"})
with urllib.request.urlopen(req, timeout=30) as r:
    print(r.status, "for", len(urls), "pages (200 or 202 means accepted)")
