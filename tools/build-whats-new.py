#!/usr/bin/env python3
"""Build the What's new pages (English and Hebrew) from the extension's changelog.js.

Usage:
    python3 tools/build-whats-new.py path/to/changelog.js [--date 2026-12-18]

changelog.js is the extension's own file: self.PM_CHANGELOG = [{"v": "3.22.91", "en": [...], "he": [...]}, ...],
newest first. The same lines the extension shows in its What's new window are shown here, so the site and the
extension always say the same thing.

Writes whats-new/index.html and he/whats-new/index.html, and sets <lastmod> for both in sitemap.xml
(adding them if they are missing). Run it again after each release.
"""
import datetime, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://mrsshh.github.io/candlepage/"
CHROME = "https://chromewebstore.google.com/detail/candlepage-pdf-dark-mode/dppgdlndkhpjjljmjlllmpefibbihilb"
EDGE = "https://microsoftedge.microsoft.com/addons/detail/candlepage-pdf-dark-mode/gilnpopkghilmgpjdibdibhfooeoakip"
OPEN = 10  # how many versions are shown open; the rest are under "Earlier versions"
EN_MONTHS = "January February March April May June July August September October November December".split()
HE_MONTHS = "ינואר פברואר מרץ אפריל מאי יוני יולי אוגוסט ספטמבר אוקטובר נובמבר דצמבר".split()

T = {
    "en": dict(
        dir="ltr", title="What's new in Candlepage: PDF Dark Mode", h1="What's new in Candlepage",
        desc="Every change in Candlepage, the PDF dark mode extension for Chrome and Edge, newest first: fixes, new tools and better colours.",
        lead="Every change to the extension, newest first, in the same words you see in Candlepage's own What's new window.",
        latest="Latest", version="Version", updated="Updated", versions="versions", changes="changes",
        search="Search the changes", searchph="For example: scanned, Hebrew, links", none="No change matches that search.",
        earlier="Earlier versions", chrome="Add to Chrome", edge="Add to Edge", home="Candlepage",
        other_lang="עברית", other_href="../he/whats-new/", other_hreflang="he", home_href="../",
        foot=[("../", "Candlepage home"), ("../pdf-dark-mode/", "PDF dark mode: every option compared"),
              ("https://mrsshh.github.io/pdf-dark-mode-privacy/privacy-policy.html", "Privacy policy")],
        url=SITE + "whats-new/", lang_name="English"),
    "he": dict(
        dir="rtl", title="מה חדש ב-Candlepage: מצב כהה ל-PDF", h1="מה חדש ב-Candlepage",
        desc="כל השינויים ב-Candlepage, התוסף למצב כהה ל-PDF ב-Chrome וב-Edge, מהחדש לישן: תיקונים, כלים חדשים וצבעים טובים יותר.",
        lead="כל שינוי בתוסף, מהחדש לישן, באותן מילים שמופיעות בחלון „מה חדש” של Candlepage עצמו.",
        latest="הכי חדשה", version="גרסה", updated="עודכן", versions="גרסאות", changes="שינויים",
        search="חיפוש בשינויים", searchph="למשל: סרוק, עברית, קישורים", none="אין שינוי שמתאים לחיפוש הזה.",
        earlier="גרסאות קודמות", chrome="הוספה ל-Chrome", edge="הוספה ל-Edge", home="Candlepage",
        other_lang="English", other_href="../../whats-new/", other_hreflang="en", home_href="../",
        foot=[("../", "דף הבית של Candlepage"), ("../pdf-dark-mode/", "מצב כהה ל-PDF: כל האפשרויות"),
              ("https://mrsshh.github.io/pdf-dark-mode-privacy/privacy-policy.html", "מדיניות פרטיות")],
        url=SITE + "he/whats-new/", lang_name="עברית"),
}

CSS = """
:root{--bg:#f4f3f0;--fg:#1d1a16;--muted:#625b52;--line:#dcd8d0;--card:#fbfaf7;--amber:#9c5c00;--ink:#fff;--soft:rgba(184,111,6,.1)}
@media (prefers-color-scheme:dark){:root{--bg:#15120f;--fg:#f1ece3;--muted:#a79e90;--line:#352f27;--card:#1c1814;--amber:#f2a73b;--ink:#1a1206;--soft:rgba(242,167,59,.12)}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.68 system-ui,"Segoe UI",Heebo,sans-serif;padding:0 16px}
main{max-width:760px;margin:0 auto;padding:28px 0 64px}
nav{display:flex;justify-content:space-between;align-items:center;font-size:15px;gap:12px}
nav a{color:var(--fg);text-decoration:none;font-weight:600}nav .lang{color:var(--amber);font-weight:500}
.crumb{font-size:14px;color:var(--muted);margin:22px 0 0}.crumb a{color:var(--muted)}
h1{font-size:clamp(30px,6vw,46px);line-height:1.12;margin:10px 0 14px;letter-spacing:-.02em}
a{color:var(--amber)}
.lead{font-size:19px;color:var(--fg);opacity:.85;margin:0 0 8px}
.meta{font-size:14px;color:var(--muted);margin:0 0 20px}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 26px}
.cta a{display:inline-block;padding:9px 16px;border-radius:10px;font-weight:600;font-size:15px;text-decoration:none;border:1px solid var(--line);color:var(--fg);background:var(--card)}
.cta a.main{background:var(--amber);border-color:var(--amber);color:var(--ink)}
.find{display:block;margin:0 0 8px;font-size:14px;color:var(--muted)}
.find input{display:block;width:100%;margin-top:6px;padding:10px 14px;font:inherit;font-size:16px;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:10px}
.find input:focus{outline:2px solid var(--amber);outline-offset:1px}
.rel{border-top:1px solid var(--line);padding:18px 0 6px}
.rel h2{display:flex;align-items:center;gap:10px;font-size:20px;line-height:1.3;margin:0 0 6px;scroll-margin-top:12px}
.rel h2 a{color:var(--fg);text-decoration:none}.rel h2 a:hover{text-decoration:underline}
.badge{font-size:12px;font-weight:650;padding:2px 9px;border-radius:999px;background:var(--soft);color:var(--amber)}
.rel ul{margin:0 0 10px;padding-inline-start:22px}
.rel li{color:var(--muted);margin:6px 0}
details.older{margin-top:10px;border-top:1px solid var(--line)}
details.older>summary{cursor:pointer;padding:16px 0;font-weight:650;color:var(--fg)}
.empty{display:none;color:var(--muted);padding:18px 0}
mark{background:var(--soft);color:var(--fg);border-radius:3px;padding:0 1px}
footer{margin-top:40px;padding-top:20px;border-top:1px solid var(--line);font-size:14px;color:var(--muted)}
footer a{color:var(--muted)}
"""

JS = """
(function(){var q=document.getElementById('q'),rels=[].slice.call(document.querySelectorAll('.rel')),older=document.querySelector('details.older'),empty=document.querySelector('.empty');
var items=rels.map(function(r){return [].slice.call(r.querySelectorAll('li')).map(function(li){return {li:li,t:li.textContent}})});
function esc(s){return s.replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c]})}
function run(){var v=q.value.trim().toLowerCase(),any=false;
rels.forEach(function(r,i){var n=0;items[i].forEach(function(it){var k=!v||it.t.toLowerCase().indexOf(v)>=0;it.li.hidden=!k;
if(k&&v){var t=it.t,j=t.toLowerCase().indexOf(v);it.li.innerHTML=esc(t.slice(0,j))+'<mark>'+esc(t.slice(j,j+v.length))+'</mark>'+esc(t.slice(j+v.length))}else it.li.textContent=it.t;if(k)n++});r.hidden=!n;if(n)any=true});
if(older){if(v)older.open=true;older.hidden=v&&!older.querySelector('.rel:not([hidden])')}
empty.style.display=any?'none':'block'}
q.addEventListener('input',run);if(location.hash&&older&&older.querySelector(location.hash))older.open=true})();
"""


def label(d, lang):
    return f"{d.day} {EN_MONTHS[d.month - 1]} {d.year}" if lang == "en" else f"{d.day} ב{HE_MONTHS[d.month - 1]} {d.year}"


def page(log, lang, d):
    t = T[lang]
    e = html.escape
    total = sum(len(r[lang]) for r in log)
    rels = []
    for i, r in enumerate(log):
        vid = "v" + re.sub(r"[^0-9]+", "-", r["v"]).strip("-")
        badge = f' <span class="badge">{e(t["latest"])}</span>' if i == 0 else ""
        lis = "\n".join(f"<li>{e(x)}</li>" for x in r[lang])
        rels.append(f'<section class="rel"><h2 id="{vid}"><a href="#{vid}">{e(t["version"])} <bdi dir="ltr">{e(r["v"])}</bdi></a>{badge}</h2>\n<ul>\n{lis}\n</ul></section>')
    body = "\n".join(rels[:OPEN])
    if len(rels) > OPEN:
        body += f'\n<details class="older"><summary>{e(t["earlier"])} (<bdi dir="ltr">{e(log[OPEN]["v"])}</bdi> – <bdi dir="ltr">{e(log[-1]["v"])}</bdi>)</summary>\n' + "\n".join(rels[OPEN:]) + "\n</details>"
    other = T["he" if lang == "en" else "en"]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": t["url"] + "#page", "url": t["url"], "name": t["h1"], "description": t["desc"],
         "inLanguage": lang, "dateModified": d.isoformat(),
         "about": {"@type": "SoftwareApplication", "name": "Candlepage: PDF Dark Mode", "applicationCategory": "BrowserApplication",
                   "operatingSystem": "Chrome, Edge", "softwareVersion": log[0]["v"], "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Candlepage", "item": SITE + ("he/" if lang == "he" else "")},
            {"@type": "ListItem", "position": 2, "name": t["h1"], "item": t["url"]}]}]}
    foot = " · ".join(f'<a href="{e(h)}">{e(x)}</a>' for h, x in t["foot"])
    foot += f' · <a href="{t["other_href"]}" hreflang="{t["other_hreflang"]}" lang="{t["other_hreflang"]}">{e(t["other_lang"])}</a>'
    return f"""<!doctype html>
<html lang="{lang}" dir="{t['dir']}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['title'])}</title>
<meta name="description" content="{e(t['desc'])}">
<link rel="canonical" href="{t['url']}">
<link rel="alternate" hreflang="en" href="{T['en']['url']}">
<link rel="alternate" hreflang="he" href="{T['he']['url']}">
<link rel="alternate" hreflang="x-default" href="{T['en']['url']}">
<link rel="icon" href="{'../../' if lang == 'he' else '../'}favicon.ico" sizes="any"><link rel="apple-touch-icon" href="{'../../' if lang == 'he' else '../'}img/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(t['h1'])}">
<meta property="og:description" content="{e(t['desc'])}">
<meta property="og:url" content="{t['url']}">
<meta property="og:image" content="{SITE}img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="color-scheme" content="light dark">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body><main>
<nav><a href="{t['home_href']}">{e(t['home'])}</a><a class="lang" href="{t['other_href']}" hreflang="{t['other_hreflang']}" lang="{t['other_hreflang']}">{e(t['other_lang'])}</a></nav>
<div class="crumb"><a href="{t['home_href']}">Candlepage</a> › {e(t['h1'])}</div>
<h1>{e(t['h1'])}</h1>
<p class="lead">{e(t['lead'])}</p>
<p class="meta">{e(t['updated'])} <time datetime="{d.isoformat()}">{label(d, lang)}</time> · {e(t['latest'])}: <bdi dir="ltr">{e(log[0]['v'])}</bdi> · {len(log)} {e(t['versions'])}, {total} {e(t['changes'])}</p>
<div class="cta"><a class="main" href="{CHROME}">{e(t['chrome'])}</a><a href="{EDGE}">{e(t['edge'])}</a></div>
<label class="find">{e(t['search'])}<input id="q" type="search" placeholder="{e(t['searchph'])}" autocomplete="off"></label>
<p class="empty" role="status">{e(t['none'])}</p>
{body}
<footer>{foot}</footer>
</main>
<script>{JS}</script>
</body></html>
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    d = datetime.date.today()
    if "--date" in sys.argv:
        d = datetime.date.fromisoformat(sys.argv[sys.argv.index("--date") + 1])
        args = [a for a in args if a != d.isoformat()]
    src = Path(args[0]).read_text(encoding="utf-8")
    m = re.search(r"PM_CHANGELOG\s*=\s*(\[.*\])\s*;?\s*$", src, re.S)
    if not m:
        sys.exit("Could not find self.PM_CHANGELOG = [...] in " + args[0])
    log = json.loads(m.group(1))
    for r in log:
        if len(r.get("en", [])) != len(r.get("he", [])) or not r.get("en"):
            sys.exit(f"Version {r.get('v')}: the English and Hebrew lists must both be there and be the same length.")
    for lang, out in (("en", ROOT / "whats-new/index.html"), ("he", ROOT / "he/whats-new/index.html")):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(log, lang, d), encoding="utf-8")
        print("wrote", out.relative_to(ROOT))
    sm = ROOT / "sitemap.xml"
    if sm.exists():
        s = sm.read_text(encoding="utf-8")
        for url in (T["en"]["url"], T["he"]["url"]):
            if f"<loc>{url}</loc>" in s:
                s = re.sub(rf"(<loc>{re.escape(url)}</loc>\s*<lastmod>)[^<]*(</lastmod>)", rf"\g<1>{d.isoformat()}\g<2>", s)
            else:
                alt = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{k}" href="{T[k]["url"]}"/>' for k in ("en", "he"))
                s = s.replace("</urlset>", f"  <url><loc>{url}</loc><lastmod>{d.isoformat()}</lastmod>{alt}\n  </url>\n</urlset>")
        sm.write_text(s, encoding="utf-8")
        print("updated sitemap.xml")


if __name__ == "__main__":
    main()
