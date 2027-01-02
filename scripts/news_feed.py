#!/usr/bin/env python3
"""feed.xml: an RSS 2.0 feed of the Nugget's stories, rebuilt by site_upkeep.py after every publish.

Stories with a page of their own (scripts/story_pages.py) link to it; the rest link into the paper.
One item per news story, from today's paper (index.html) and the last few archived editions,
newest edition first and each edition's lead story first. Each item links to the story's own
anchor, the same #id the paper's permalink script gives it in the browser (first six words of
the headline that are not small words), so a feed reader lands on the story itself.
Today's stories link to /?d=YYYY-MM-DD#id, which the paper forwards to the archived edition once
the day has passed, so links in old feed items keep working.

Also usable by hand: `python3 scripts/news_feed.py` writes feed.xml in the repo root.
"""
import datetime
import email.utils
import html as htmllib
import pathlib
import re
import unicodedata
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

SITE = "https://nevadacitynugget.com/"
PACIFIC = ZoneInfo("America/Los_Angeles")
EDITIONS = 5            # today plus the four most recent archived editions
MAX_ITEMS = 100
DESC_CHARS = 600
FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.html$")
# Standing sections that are listings, games or boxes, not stories.
NOT_STORIES = {"The Docket", "Elected Officials", "The Back Page", "Amusements", "Civic Calendar",
               "Coming Attractions", "Meeting Watch", "Corrections", "Previously", "The Subscriber Rolls",
               "The Nugget's Guides", "Legal Notices & Permits", "City Hall on the Record", "Visiting?",
               "The Menagerie"}
STOP = {"a", "an", "the", "and", "of", "to", "at", "in", "on", "for", "its", "it", "is", "with", "by", "from", "as"}
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"]


def text(fragment):
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment)).split()).replace(" ,", ",").replace(" .", ".")


def slug(t, cap=6, every=False):
    """Python twin of slug() in the paper's PERMALINKS script; keep the two in step."""
    t = re.sub(r"&amp;|&", " and ", (t or "").lower())
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    t = re.sub(r"['’‘]", "", t)
    words = re.sub(r"[^a-z0-9]+", " ", t).strip().split(" ")
    words = [w for w in words if w]
    if every:
        if words and words[0] == "the" and len(words) > 1:
            words = words[1:]
        return "-".join(words[:cap])
    keep = [w for w in words if w not in STOP] or words
    return "-".join(keep[:cap])


def folio_day(html):
    """YYYY-MM-DD from the last bold date in the folio line, as the paper's own scripts read it."""
    m = re.search(r'<div class="folio">(.*?)</div>', html, re.S)
    if not m:
        return None
    dates = re.findall(r"<b>([^<]*)</b>", m.group(1))
    for d in reversed(dates):
        mm = re.search(r"([a-z]+)\s+(\d{1,2}),\s*(\d{4})", d.lower())
        if mm and mm.group(1) in MONTHS:
            return f"{mm.group(3)}-{MONTHS.index(mm.group(1)) + 1:02d}-{int(mm.group(2)):02d}"
    return None


def summary(article):
    """The story's opening: its subdeck if any, then its first paragraphs, cut at a sentence."""
    body = re.sub(r"<details.*?</details>", "", article, flags=re.S)
    parts = []
    sub = re.search(r'<p class="subdeck"[^>]*>(.*?)</p>', body, re.S)
    for p in re.findall(r"<p(?![^>]*class=\"(?:meta|subdeck|src)\")[^>]*>(.*?)</p>", body, re.S):
        t = text(p)
        if t and not t.lower().startswith(("sources:", "source:")):
            parts.append(t)
        if sum(len(x) for x in parts) > DESC_CHARS:
            break
    out = " ".join(parts)
    if len(out) > DESC_CHARS:
        cut = out[:DESC_CHARS]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        out = cut[: end + 1] if end > 200 else cut.rsplit(" ", 1)[0] + "…"
    if sub:
        out = text(sub.group(1)) + ". " + out if out else text(sub.group(1))
    return out


def stories(html):
    """[(section, headline, anchor id, summary)] in page order, ids claimed as the browser would."""
    body = html[html.find("<body"):]
    used = set(re.findall(r'\sid="([^"]+)"', body))

    def claim(s):
        if not s:
            return None
        i, sid = 2, s
        while sid in used:
            sid, i = f"{s}-{i}", i + 1
        used.add(sid)
        return sid

    out = []
    for sec in re.findall(r"<section\b([^>]*)>(.*?)</section>", body, re.S):
        attrs, inner = sec
        label = re.search(r'<h2 class="kicker"[^>]*>.*?<span class="label">(.*?)</span>', inner, re.S)
        if not label:
            continue
        name = text(label.group(1))
        if 'id="' not in attrs:
            claim(slug(name, 5, every=True))
        for art_attrs, art in re.findall(r"<article\b([^>]*)>(.*?)</article>", inner, re.S):
            h = re.search(r"<h3[^>]*>(.*?)</h3>", art, re.S)
            head = text(h.group(1)) if h else ""
            if not head:
                continue
            own = re.search(r'\sid="([^"]+)"', art_attrs)
            sid = own.group(1) if own else claim(slug(head))
            if name in NOT_STORIES or not sid:
                continue
            out.append((name, head, sid, summary(art)))
    return out


def rfc822(day):
    """Each edition counts as published at 6:30 AM Pacific on its date."""
    d = datetime.datetime.strptime(day, "%Y-%m-%d").replace(hour=6, minute=30, tzinfo=PACIFIC)
    return email.utils.format_datetime(d)


def build(root, story_pages=None):
    """story_pages: {(edition date, headline in lower case): address} for stories with a page of their own."""
    root = pathlib.Path(root)
    story_pages = story_pages or {}
    pages = []
    home = (root / "index.html").read_text(encoding="utf-8")
    today = folio_day(home)
    if today:
        pages.append((today, f"{SITE}?d={today}", home))
    archived = sorted((p for p in (root / "editions").glob("*.html") if FILE_RE.match(p.name)), reverse=True)
    for p in archived:
        day = FILE_RE.match(p.name).group(1)
        if day == today:
            continue
        pages.append((day, f"{SITE}editions/{p.name}", p.read_text(encoding="utf-8")))
        if len(pages) >= EDITIONS:
            break

    items = []
    for day, base, html in pages:
        for section, head, sid, desc in stories(html):
            own = story_pages.get((day, head.lower()))
            link = SITE.rstrip("/") + own if own else f"{base}#{sid}"
            items.append(
                "    <item>\n"
                f"      <title>{escape(head)}</title>\n"
                f"      <link>{escape(link)}</link>\n"
                f"      <guid isPermaLink=\"false\">nevadacitynugget-{day}-{escape(sid)}</guid>\n"
                f"      <pubDate>{rfc822(day)}</pubDate>\n"
                f"      <category>{escape(section)}</category>\n"
                f"      <description>{escape(desc)}</description>\n"
                "    </item>")
    items = items[:MAX_ITEMS]
    built = rfc822(pages[0][0]) if pages else email.utils.format_datetime(datetime.datetime.now(PACIFIC))
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Nevada City Nugget</title>
    <link>{SITE}</link>
    <atom:link href="{SITE}feed.xml" rel="self" type="application/rss+xml"/>
    <description>The Modern-Vintage daily paper for Nevada City, California: city hall, public meetings, the police blotter, local merchants, arts and amusements, new every morning by 6:30.</description>
    <language>en-us</language>
    <lastBuildDate>{built}</lastBuildDate>
    <ttl>60</ttl>
    <image>
      <url>{SITE}icon-512.png</url>
      <title>Nevada City Nugget</title>
      <link>{SITE}</link>
    </image>
{chr(10).join(items)}
  </channel>
</rss>
"""
    path = root / "feed.xml"
    if not path.exists() or path.read_text(encoding="utf-8") != feed:
        path.write_text(feed, encoding="utf-8")
        print("updated feed.xml")


if __name__ == "__main__":
    build(pathlib.Path(__file__).resolve().parent.parent)
