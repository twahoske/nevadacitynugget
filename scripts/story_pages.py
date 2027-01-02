#!/usr/bin/env python3
"""stories/YYYY-MM-DD-<headline>.html: a page of its own for each full story, drawn as a newspaper clipping.

site_upkeep.py runs this after every publish. It reads today's paper and every archived edition, so a
story fixed in the archive is fixed on its page too, and a story pulled from the paper loses its page.

What gets a page: news stories of MIN_WORDS or more, one page per story, dated the day it first ran.
What does not: weather, merchant and nonprofit profiles, event notices, letters, humor, the "nothing new
on the record" roundups, and anything that touches on an arrest, a crash or a family's hard luck, because
those can name private people and a page of their own would follow them around.

stories/desk.json holds the editor's say-so:
  "allow"        pages to make even though the arrest-and-accident check held them back
  "skip"         pages never to make
  "corrections"  {page: [edition date a correction ran, ...]} for corrections the matcher misses
                 (an empty list means no printed correction belongs on that page; words after the date
                 pick one correction when several ran that day)
stories/ledger.json is written by this script: it remembers each page's address, so a story whose
headline is reworded later the same day keeps the address it started with.

By hand: `python3 scripts/story_pages.py` from the repo root; `--why` also lists what was held back.
"""
import datetime
import difflib
import html as htmllib
import json
import pathlib
import re
import sys

import news_feed
from news_feed import text

SITE = "https://nevadacitynugget.com/"
MIN_WORDS = 120
KEEP_WORDS = 60         # a story that already has a page keeps it if trimmed, down to this length
SKIP_SECTIONS = {"Weather", "Merchant of the Day", "Nonprofit of the Day", "The Daily Restorative",
                 "Letters to the Editor", "Stop the Presses", "Tonight", "This Saturday", "Grand Opening",
                 "Now Open", "Hometown Christmas"}
SKIP_META = re.compile(r"^(?:Conditions|Fire & Weather|Weather|Storm)\b|^Agendas\b|Evening Update · The Storm|Promotional|"
                       r"Courtesy|Outside Press|Awaiting The Record|Activism · Statements|Statements · Activism|"
                       r"Statements · Notices|Notices · Statements", re.I)
PRIVATE = re.compile(r"\b(?:arrest\w*|booked|charged with|suspects?|crash\w*|collision|stabb\w*|killed|fatal\w*|overdos\w*|"
                     r"sentenced|convicted|assault\w*|burglar\w*|homicide|murder\w*|injur\w*|hospitalized|in custody|"
                     r"hits bicyclist|hit-and-run|burned out|gofundme|missing (?:man|woman|person|teen|child))\b", re.I)
HISTORY = {"Local History Unearthed"}
FILE_RE = news_feed.FILE_RE
SMALL = news_feed.STOP | {"this", "that", "was", "were", "said", "edition", "has", "had", "not", "are", "new", "nevada",
                          "city", "county", "after", "before", "one", "two", "three", "over", "into", "their"}

SCISSORS = '''<svg class="snip" viewBox="0 0 640 46" aria-hidden="true" preserveAspectRatio="xMinYMid meet"><path d="M74 23 H640" stroke="var(--rule)" stroke-width="2.4" stroke-dasharray="11 8" fill="none"/>
<g stroke="var(--ink)" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"><path d="M34 27 L88 7 Q94 6 90 12 L42 33 Z" fill="var(--panel)"/><path d="M34 19 L88 39 Q94 40 90 34 L42 13 Z" fill="var(--sheet)"/>
<ellipse cx="20" cy="10.5" rx="14" ry="8" transform="rotate(14 20 10.5)" fill="none" stroke="var(--red)" stroke-width="5"/><ellipse cx="20" cy="35.5" rx="14" ry="8" transform="rotate(-14 20 35.5)" fill="none" stroke="var(--red)" stroke-width="5"/><circle cx="49" cy="23" r="2.6" fill="var(--ink)"/></g></svg>'''
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Besley:ital,wght@0,400;0,600;0,800;0,900;1,400;1,600'
         '&amp;family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&amp;family=Grenze:wght@800'
         '&amp;family=Grenze+Gotisch:wght@800;900&amp;display=swap">')

# Changing this script means a new hash in index.html's Content-Security-Policy; content_guard.py prints it.
TALLY = r'''<script>
/* STORY READERS: adds one to the day's story count, once per device per Pacific day. The date note stays in this browser and is never sent; robots are skipped. */
(function(){
  if (!/^(www\.)?nevadacitynugget\.com$/.test(location.hostname) || !window.fetch) return;
  if (navigator.webdriver || /bot|crawl|spider|slurp|preview|headless|lighthouse/i.test(navigator.userAgent)) return;
  var day = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Los_Angeles" }).format(new Date());
  try { if (localStorage.getItem("nugget-story") === day) return; } catch(e){ return; }
  fetch("https://nugget-tally.todd-c0b.workers.dev/story", { method: "POST", mode: "cors", credentials: "omit" })
    .then(function(r){ if (r.ok) localStorage.setItem("nugget-story", day); }).catch(function(){});
})();
</script>'''


def esc(s):
    return htmllib.escape(s, quote=True)


def long_date(day):
    return datetime.date.fromisoformat(day).strftime("%A, %B %-d, %Y")


def first(pattern, s):
    m = re.search(pattern, s, re.S)
    return m.group(1) if m else ""


def words(s):
    """Content words, lightly stemmed, for comparing a correction with a headline."""
    return {re.sub(r"(?:ies|es|s)$", "", w) for w in re.findall(r"[a-z0-9]+", s.lower().replace("'", ""))
            if w not in SMALL and len(w) > 2}


def read_paper(html, day):
    """Every story in one edition, in page order, whether or not it earns a page."""
    known = {(s[0], s[1]): s for s in news_feed.stories(html)}
    number = first(r"Vol\. 1, No\. (\d+)", html)
    out = []
    for sec in re.findall(r"<section\b[^>]*>.*?</section>", html, re.S):
        label = text(first(r'<h2 class="kicker"[^>]*>.*?<span class="label">(.*?)</span>', sec))
        arts = re.findall(r"<article\b[^>]*>.*?</article>", sec, re.S)
        for art in arts:
            head = text(first(r"<h3[^>]*>(.*?)</h3>", art))
            hit = known.get((label, head))
            if not hit:
                continue
            out.append({"day": day, "no": number, "section": label, "head": head, "sid": hit[2], "desc": hit[3],
                        "meta": text(first(r'<p class="meta"[^>]*>(.*?)</p>', art)),
                        "text": text(re.sub(r"<(style|svg)\b.*?</\1>", "", art, flags=re.S)),
                        "sec": sec, "art": art, "alone": len(arts) == 1})
    return out


def why_not(st, slug, desk, has_page):
    """The reason a story gets no page, or None if it earns one."""
    if slug in desk["skip"]:
        return "skip list"
    if st["section"] in SKIP_SECTIONS or SKIP_META.search(st["meta"]):
        return "not a news story"
    if len(st["text"].split()) < (KEEP_WORDS if has_page else MIN_WORDS):
        return "brief"
    if st["section"] not in HISTORY and slug not in desk["allow"]:
        m = PRIVATE.search(st["text"])
        if m:
            return f"HELD, may name private people ({m.group(0).lower()})"
    return None


def same_story(a, b):
    """True for a rerun, however lightly updated; False for fresh news under an old headline."""
    return a == b or difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).ratio() >= 0.5


def read_corrections(html, day):
    """[(date it ran, paragraph html, paragraph text)] from one edition's Corrections box."""
    for sec in re.findall(r"<section\b[^>]*>.*?</section>", html, re.S):
        if text(first(r'<span class="label">(.*?)</span>', sec)) == "Corrections":
            return [(day, p, text(p)) for p in re.findall(r"<p(?![^>]*class=\"src\")[^>]*>(.*?)</p>", sec, re.S)
                    if "<b>" in p]
    return []


def dates_named(ran, t, numbers):
    """The edition dates a correction says it is correcting."""
    day = datetime.date.fromisoformat(ran)
    found = set()
    if re.search(r"\bthis (?:morning|edition|web)", t, re.I):
        found.add(ran)
    for n in re.findall(r"\bNos?\. (\d+)", t):
        found.add(numbers.get(n))
    lead = re.split(r"(?<=edition)s?[.,)]|(?<=editions)[.,)]", t, maxsplit=1)[0]
    month = None
    for mon, num in re.findall(r"(?:\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? )?\b(\d{1,2})\b(?=[^:%$\d]|$)",
                               lead if "edition" in t else ""):
        month = mon or month
        if not month:
            continue
        m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"].index(month) + 1
        try:
            d = datetime.date(day.year - (m > day.month), m, int(num))
        except ValueError:
            continue
        if 0 <= (day - d).days <= 30:
            found.add(d.isoformat())
    return found - {None}


def match_corrections(pages, corrections, numbers, desk):
    """Put each printed correction on the pages it is about.

    A page qualifies when the correction names its edition and most of the headline's own words."""
    by_slug = {p["slug"]: p for p in pages}
    for ran, para, t in corrections:
        for p in pages:
            if p["slug"] in desk["corrections"]:
                continue
            if not dates_named(ran, t, numbers) & set(p["days"]):
                continue
            head, body = words(p["head"]), words(t)
            if len(head & body) >= 3 and len(head & body) / len(head) >= 0.5:
                p["corrections"].append((ran, para))
    for slug, days in desk["corrections"].items():
        for want in days:
            ran, _, key = want.partition(" ")
            for c_ran, para, t in corrections:
                if slug in by_slug and c_ran == ran and key.lower() in t.lower():
                    by_slug[slug]["corrections"].append((ran, para))


def own_links(html, edition, ids):
    """Links and pictures that worked inside the paper have to work from /stories/ as well."""
    html = re.sub(r'\b(href|src)="(?!https?:|/|#|mailto:|tel:|sms:|data:)(?:\./)?([^"]*)"', r'\1="/\2"', html)
    return re.sub(r'\bhref="#([^"]*)"', lambda m: m.group(0) if m.group(1) in ids else f'href="{edition}#{m.group(1)}"', html)


def clip(st, edition):
    """The story's own markup, lifted out of the edition and tidied for a page by itself."""
    sec, art = st["sec"], st["art"]
    styles = "".join(re.findall(r"<style[^>]*>.*?</style>", sec, re.S))
    lead = tail = ""
    if st["alone"]:     # a feature with a section to itself keeps its art and its closing notes
        at = sec.index(art)
        lead = re.sub(r'<style[^>]*>.*?</style>|<section\b[^>]*>|<h2 class="kicker".*?</h2>', "", sec[:at], flags=re.S)
        tail = re.sub(r'</section>|<p class="stars".*?</p>', "", sec[at + len(art):], flags=re.S)
    body = re.sub(r"^<article\b[^>]*>|</article>$", "", art)
    body = re.sub(r"<style[^>]*>.*?</style>", "", body, flags=re.S)
    sub = first(r'<p class="subdeck"[^>]*>(.*?)</p>', body)
    body = re.sub(r'<p class="(?:meta|subdeck)"[^>]*>.*?</p>|<h3[^>]*>.*?</h3>', "", body, count=3 if sub else 2, flags=re.S)
    # "Read the whole story" folds open up: here the reader has already asked for the whole story.
    body = re.sub(r'<details class="fold"[^>]*>\s*<summary>(?:Read|The rest)[^<]*</summary>(.*?)</details>', r"\1", body, flags=re.S)
    if '-drop"' not in body:
        body = body.replace("<p>", '<p class="first">', 1)
    for n in (4, 5):
        body = re.sub(rf"<(/?)h{n}\b", rf"<\g<1>h{n - 2}", body)
    out = []
    for part in (lead, sub, body, tail):
        part = re.sub(r"<script\b.*?</script>|<!--.*?-->", "", part, flags=re.S)
        part = re.sub(r"❖\s*", "", part)       # the downtown mark is explained only in the daily paper
        part = re.sub(r"\bin The Docket below\b", "in The Docket, in that day's paper", part)
        part = part.replace(" is just below", " ran in that day's paper")
        part = part.replace("Following the Story below", "Following the Story, in that day's paper")
        part = part.replace("elsewhere in today's paper", "elsewhere in that day's paper")
        out.append(part.strip())
    ids = set(re.findall(r'\sid="([^"]+)"', "".join(out) + styles))
    return [styles] + [own_links(p, edition, ids) for p in out]


def short(desc, n=230):
    return desc if len(desc) <= n else desc[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def page_html(p, others, edition, security, outside):
    url, full = f"{SITE}stories/{p['slug']}.html", f"{SITE.rstrip('/')}{edition}"
    styles, lead, sub, body, tail = clip(p, edition)
    meta = re.sub(r"\s*·?\s*❖[^·(]*|\s*\(updated [^)]*\)", "", p["meta"]).strip(" ·")
    desc = short(re.sub(r"❖\s*", "", p["desc"]) or p["head"])
    fixed = max((ran for ran, _ in p["corrections"]), default=None)
    image = first(r'<img\b[^>]*\bsrc="(/[^"]+\.(?:jpe?g|png|webp))"', lead + body)
    image = SITE.rstrip("/") + image if image else f"{SITE}og-image.png"
    article = {"@type": "NewsArticle", "@id": f"{url}#story", "headline": p["head"][:110], "description": desc,
               "url": url, "mainEntityOfPage": url, "datePublished": p["day"], "dateModified": max(p["day"], fixed or ""),
               "articleSection": p["section"], "inLanguage": "en-US", "isAccessibleForFree": True, "image": [image],
               "author": {"@id": f"{SITE}#organization"}, "publisher": {"@id": f"{SITE}#organization"},
               "isPartOf": {"@type": "PublicationIssue", "issueNumber": p["no"], "datePublished": p["day"], "url": full},
               "contentLocation": {"@type": "City", "name": "Nevada City, California"}}
    if p["corrections"]:
        article["correction"] = [text(c) for _, c in p["corrections"]]
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(
            (("Nevada City Nugget", SITE), ("The Archive", f"{SITE}editions/"), (p["head"], url)))]}
    org = {"@type": "NewsMediaOrganization", "@id": f"{SITE}#organization", "name": "Nevada City Nugget", "url": SITE}
    ld = json.dumps({"@context": "https://schema.org", "@graph": [org, article, crumbs]}, ensure_ascii=False).replace("</", "<\\/")
    corr = ""
    if p["corrections"]:
        rows = "\n".join(f"<p>{own_links(para, edition, set())} <i>(Printed {long_date(ran).split(', ', 1)[1]}.)</i></p>"
                         for ran, para in p["corrections"])
        corr = f'<section class="corr"><h2>Correction{"s" if len(p["corrections"]) > 1 else ""}</h2>\n{rows}\n</section>\n'
    more = "\n".join(f'<li><a href="{esc(href)}">{esc(head)}</a><span>{esc(sec)}</span></li>' for sec, head, href in others)
    more = f'<section class="more"><h2>Also in that day\'s paper</h2><ul>\n{more}\n</ul></section>\n' if others else ""
    title = f"{p['head']} · Nevada City Nugget"
    d = datetime.date.fromisoformat(p["day"])
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{security}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Nevada City Nugget">
<meta property="og:title" content="{esc(p['head'])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="article:published_time" content="{p['day']}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="Nevada City Nugget" href="/feed.xml">
<script type="application/ld+json">{ld}</script>
{FONTS}
<link rel="stylesheet" href="/stories/clipping.css">
{styles}
</head>
<body>
<main class="wrap">
<a class="np" href="/">Nevada City Nugget</a>
<p class="npl">The daily paper of Nevada City, California</p>
{SCISSORS}
<div class="cut"><article class="clip">
<p class="sec">{esc(p['section'])}</p>
{lead}
{f'<p class="meta">{esc(meta)}</p>' if meta else ''}
<h1>{esc(p['head'])}</h1>
{f'<p class="subdeck">{sub}</p>' if sub else ''}
<div class="when"><span><time datetime="{p['day']}">{long_date(p['day'])}</time><br>Nevada City, California</span><span class="stamp">Clipped from No. {p['no']}</span></div>
<div class="story">
{body}
{tail}
</div>
{corr}</article></div>
{more}<a class="back" href="{edition}">Read the whole paper of {d.strftime('%b')}{'' if d.month == 5 else '.'} {d.day}, {d.year} ▸</a>
<footer><a href="/">Today's Paper</a><a href="/editions/">The Archive</a><a href="/about.html">About</a><a href="/standards.html">Standards &amp; Corrections</a></footer>
</main>
{outside}
{TALLY}
</body>
</html>
'''


def addresses(pages):
    """{(edition date, headline in lower case): address}, reruns included."""
    return {(day, p["head"].lower()): f"/stories/{p['slug']}.html" for p in pages for day in p["days"]}


def build(root, why=False):
    """Write every story page. Returns the pages, newest first: dicts with slug, day, days, head, section."""
    root = pathlib.Path(root)
    folder = root / "stories"
    desk = {"allow": [], "skip": [], "corrections": {}}
    desk.update(json.loads((folder / "desk.json").read_text(encoding="utf-8")))
    ledger_path = folder / "ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {}

    home = (root / "index.html").read_text(encoding="utf-8")
    today = news_feed.folio_day(home)
    papers = {FILE_RE.match(p.name).group(1): p.read_text(encoding="utf-8")
              for p in (root / "editions").glob("*.html") if FILE_RE.match(p.name)}
    if today and today not in papers:
        papers[today] = home

    pages, by_head, held, corrections, numbers, where = [], {}, set(), [], {}, {}
    for day in sorted(papers):
        found = read_paper(papers[day], day)
        if not found:       # a paper this script cannot read must never wipe out pages already made
            print(f"::warning::story_pages: no stories found in the {day} paper; its pages were left alone")
            continue
        corrections += read_corrections(papers[day], day)
        numbers[found[0]["no"]] = day
        where[day] = found
        heads = {s["head"] for s in found}
        for st in found:
            again = by_head.get(st["head"].lower())
            if again and same_story(again["text"], st["text"]):
                again["days"].append(day)
                continue
            if st["head"].lower() in held:      # held once, held in every rerun
                continue
            slug = f"{day}-{news_feed.slug(st['head'])}"
            # Same day, same story, new headline: keep the first address, and go on keeping it.
            slug = next((old for old, was in ledger.items() if was["day"] == day and was["head"] == st["head"]), slug)
            for old, was in ledger.items():
                if slug in ledger:
                    break
                if was["day"] == day and old != slug and was["head"] not in heads and was["head"] != st["head"] \
                        and difflib.SequenceMatcher(None, was["opening"], st["text"][:400]).ratio() > 0.6:
                    slug = old
            reason = why_not(st, slug, desk, slug in ledger)
            if reason:
                if reason.startswith("HELD"):
                    held.add(st["head"].lower())
                if why and reason != "brief":
                    print(f"  {reason}: {slug}")
                continue
            if any(p["slug"] == slug for p in pages):
                slug += "-2"
            st.update(slug=slug, days=[day], corrections=[])
            by_head[st["head"].lower()] = st
            pages.append(st)
    match_corrections(pages, corrections, numbers, desk)

    head = home[:home.find("</head>")]
    security = "\n".join(m.group(0) for m in (re.search(p, head) for p in
                         (r'<meta name="referrer"[^>]*>', r'<meta http-equiv="Content-Security-Policy"[^>]*>')) if m)
    template = (root / "standards.html").read_text(encoding="utf-8")
    outside = first(r'(<script>\(function\(\)\{var H=/\(\^\|\\\.\)nevadacitynugget.*?</script>)', template)
    linked = addresses(pages)
    changed = 0
    for p in pages:
        # Today's story points at today's paper, which forwards to the archive once the day has passed.
        edition = f"/editions/{p['day']}.html" if (root / "editions" / f"{p['day']}.html").exists() else f"/?d={p['day']}"
        own = [s for s in where[p["day"]] if s["head"] != p["head"] and ((s["day"], s["head"].lower()) in linked or not (
            s["section"] in SKIP_SECTIONS or SKIP_META.search(s["meta"]) or PRIVATE.search(s["text"])))]
        own.sort(key=lambda s: (s["day"], s["head"].lower()) not in linked)
        others = [(s["section"], s["head"], linked.get((s["day"], s["head"].lower()), f"{edition}#{s['sid']}")) for s in own[:4]]
        body = re.sub(r"\n{2,}", "\n", page_html(p, others, edition, security, outside))
        path = folder / f"{p['slug']}.html"
        if not path.exists() or path.read_text(encoding="utf-8") != body:
            path.write_text(body, encoding="utf-8")
            changed += 1
    left = {slug: was for slug, was in ledger.items() if was["day"] not in where}   # that paper is missing or unreadable
    keep = {f"{p['slug']}.html" for p in pages} | {f"{slug}.html" for slug in left}
    gone = [f for f in folder.glob("*.html") if f.name not in keep]
    for f in gone:
        f.unlink()
        print(f"removed stories/{f.name}")
    book = {p["slug"]: {"day": p["day"], "head": p["head"], "opening": p["text"][:400]} for p in pages} | left
    new = json.dumps(book, ensure_ascii=False, indent=1) + "\n"
    if not ledger_path.exists() or ledger_path.read_text(encoding="utf-8") != new:
        ledger_path.write_text(new, encoding="utf-8")
    print(f"story pages: {len(pages)} in all, {changed} written, {len(gone)} removed")
    return pages[::-1]


if __name__ == "__main__":
    made = build(pathlib.Path(__file__).resolve().parent.parent, why="--why" in sys.argv)
    if "--why" in sys.argv:
        for page in made:
            for ran, para in page["corrections"]:
                print(f"  correction of {ran} on {page['slug']}: {text(para)[:90]}")
