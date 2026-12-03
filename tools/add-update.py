#!/usr/bin/env python3
"""Add a dated entry to the Updates section of the PDF dark mode pages.

Usage:
    python3 tools/add-update.py update.json
    python3 tools/add-update.py update.json --dry-run

update.json (see tools/update-example.json):
{
  "date": "2026-12-20",
  "version": "3.22.85",
  "title": {"en": "Short headline", "he": "כותרת קצרה"},
  "items": {"en": ["What changed, in plain words."], "he": ["מה השתנה, במילים פשוטות."]}
}

The script:
  * puts the new entry at the top of the list in both pages
    (pdf-dark-mode/index.html and he/pdf-dark-mode/index.html),
  * updates the "Updated ..." date near the top of both pages,
  * updates dateModified in the pages' structured data,
  * updates <lastmod> for both pages in sitemap.xml.
Running it twice with the same date and version does nothing the second time.
"""
import datetime, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = {"en": ROOT / "pdf-dark-mode/index.html", "he": ROOT / "he/pdf-dark-mode/index.html"}
SITEMAP = ROOT / "sitemap.xml"
MARK = "<!-- UPDATES:START (new entries go right below this line) -->"
EN_MONTHS = "January February March April May June July August September October November December".split()
HE_MONTHS = "ינואר פברואר מרץ אפריל מאי יוני יולי אוגוסט ספטמבר אוקטובר נובמבר דצמבר".split()


def label(d, lang):
    if lang == "en":
        return f"{d.day} {EN_MONTHS[d.month - 1]} {d.year}"
    return f"{d.day} ב{HE_MONTHS[d.month - 1]} {d.year}"


def entry(u, d, lang):
    vword = {"en": ("version", "versions"), "he": ("גרסה", "גרסאות")}[lang]
    v = u.get("version", "")
    vtxt = f' <span class="v">{vword[1] if "–" in v or "-" in v else vword[0]} <bdi dir="ltr">{html.escape(v)}</bdi></span>' if v else ""
    items = "\n".join(f"<li>{html.escape(t)}</li>" for t in u["items"][lang])
    uid = f"u-{d.isoformat()}" + (f"-{re.sub(r'[^0-9a-z]+', '-', v.lower())}" if v else "")
    return uid, (f'<li id="{uid}"><time datetime="{d.isoformat()}">{label(d, lang)}</time>{vtxt}\n'
                 f'<h3>{html.escape(u["title"][lang])}</h3>\n<ul>\n{items}\n</ul></li>\n')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if not args:
        sys.exit(__doc__)
    u = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    d = datetime.date.fromisoformat(u["date"])
    for lang in ("en", "he"):
        if not u["title"].get(lang) or not u["items"].get(lang):
            sys.exit(f"Missing the {lang} title or items. Both English and Hebrew are required.")

    for lang, path in PAGES.items():
        s = path.read_text(encoding="utf-8")
        uid, block = entry(u, d, lang)
        if f'id="{uid}"' in s:
            print(f"{path.relative_to(ROOT)}: already has {uid}, skipped")
            continue
        if MARK not in s:
            sys.exit(f"{path}: the UPDATES:START marker is missing")
        s = s.replace(MARK, MARK + "\n" + block, 1)
        # "Updated <time>" near the top
        s = re.sub(r'(<p class="meta">.*?<time datetime=")[^"]*(">)[^<]*(</time>)',
                   lambda m: f"{m.group(1)}{d.isoformat()}{m.group(2)}{label(d, lang)}{m.group(3)}", s, count=1, flags=re.S)
        s = re.sub(r'"dateModified":"[^"]*"', f'"dateModified":"{d.isoformat()}"', s, count=1)
        if not dry:
            path.write_text(s, encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: added {uid}")

    sm = SITEMAP.read_text(encoding="utf-8")
    for loc in ("https://mrsshh.github.io/candlepage/pdf-dark-mode/", "https://mrsshh.github.io/candlepage/he/pdf-dark-mode/"):
        sm = re.sub(rf"(<loc>{re.escape(loc)}</loc><lastmod>)[^<]*", rf"\g<1>{d.isoformat()}", sm)
    if not dry:
        SITEMAP.write_text(sm, encoding="utf-8")
    print("sitemap.xml: lastmod set to", d.isoformat(), "(dry run, nothing written)" if dry else "")


if __name__ == "__main__":
    main()
