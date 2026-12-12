#!/usr/bin/env python3
"""lite/index.html: the Lite Edition, a tiny text-only Nugget for storms, outages and one bar of signal.

Built from today's paper (index.html) by site_upkeep.py after every publish, so it refreshes with
each morning edition, evening edition and Nugget EXTRA, and needs no upkeep of its own.
It carries any EXTRA box, the alerts and weather lines, the evening update line, the Weather
story, today's headlines, and a standing list of emergency numbers and official links.

No pictures, web fonts or outside requests; one tiny inline script registers lite/sw.js, which
keeps the last copy on the reader's phone for when the signal drops. Its hash must be in both
this page's CSP and index.html's CSP (content_guard.py checks every page against index.html).

Also usable by hand: `python3 scripts/lite_edition.py` writes lite/index.html in the repo root.
"""
import base64
import datetime
import hashlib
import html as htmllib
import pathlib
import re
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

import news_feed

PACIFIC = ZoneInfo("America/Los_Angeles")
MAX_STORIES = 30
SUMMARY_CHARS = 170
# Sections left out of the headline list: shown elsewhere on this page, or not news.
SKIP_SECTIONS = {"Weather", "Merchant of the Day", "Nonprofit of the Day", "The Menagerie", "Visiting?"}
STAMP_RE = re.compile(r'<span class="stamp">.*?</span>', re.S)

REGISTER = ("if('serviceWorker'in navigator)"
            "navigator.serviceWorker.register('/lite/sw.js',{scope:'/lite/'}).catch(function(){});")


def sha(text):
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode()


SCRIPT_HASH = sha(REGISTER)

# Standing emergency list. Every link and number was read on its official page (Dec 12, 2026).
RADIO = """<section class="radio" aria-labelledby="radio">
<h2 id="radio">Turn On Your Radio</h2>
<p class="dial">KVMR <b>89.5 FM</b></p>
<p>When the power or the phone signal is out, a battery or car radio still works. Tune to KVMR 89.5 FM for local news and updates.</p>
<p>Still have some signal? <a href="https://www.radiorethink.com/tuner/index.cfm?stationCode=KVMR&amp;stream=hi&amp;launchedFrom=secureStreamRedirect">Listen to KVMR live online</a> (streaming uses far more data than this page).</p>
</section>"""

HELP = """<ul class="help">
<li><b>Emergency:</b> call <a href="tel:911">911</a></li>
<li><b>Nevada County Alerts</b> (evacuation and emergency texts): sign up by calling <a href="tel:211">2-1-1</a> or <a href="tel:+18333425211">1-833-DIAL211</a>, or <a href="https://www.nevadacountyca.gov/3780/Emergency-Alerts">online</a></li>
<li><b>County Office of Emergency Services:</b> <a href="tel:+15302651515">530-265-1515</a> · <a href="https://www.nevadacountyca.gov/3431">Current incidents</a> · <a href="https://www.nevadacountyca.gov/3223">Evacuation zones</a></li>
<li><b>CAL FIRE:</b> <a href="https://www.fire.ca.gov/incidents">Current incidents</a></li>
<li><b>PG&amp;E outages:</b> <a href="tel:+18007435002">1-800-743-5002</a> · <a href="https://www.pge.com/outages">Outage map</a> · Downed line: call 911, then PG&amp;E at <a href="tel:+18007435000">1-800-743-5000</a></li>
<li><b>Highways 20, 49 and 80:</b> <a href="tel:+18004277623">1-800-427-7623</a> · <a href="https://roads.dot.ca.gov/roadscell.php?roadnumber=20+49+80">Caltrans road report</a> (text only)</li>
<li><b>Weather:</b> <a href="https://forecast.weather.gov/MapClick.php?lat=39.25&amp;lon=-121">National Weather Service forecast</a></li>
<li><b>Local updates:</b> <a href="https://yubanet.com/featured/now/">YubaNet Happening Now</a></li>
</ul>"""

CSS = """
:root{color-scheme:light dark;--bg:#f0ead9;--ink:#201c13;--mid:#4a4232;--red:#7e2a18;--rule:#201c13}
@media (prefers-color-scheme:dark){:root{--bg:#16130d;--ink:#e9e2cf;--mid:#c9bfa6;--red:#f0a184;--rule:#c9bfa6}}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 Georgia,"Times New Roman",serif}
main{max-width:40em;margin:0 auto;padding:12px 14px 28px}
a{color:var(--red)}a:focus-visible{outline:3px solid var(--red);outline-offset:2px}
h1{font-size:2em;line-height:1.05;margin:4px 0 2px;text-align:center;letter-spacing:.01em}
h2{font-size:.82em;letter-spacing:.16em;text-transform:uppercase;border-top:3px double var(--rule);border-bottom:1px solid var(--rule);padding:4px 0 3px;margin:22px 0 8px}
h3{font-size:1.15em;line-height:1.25;margin:6px 0}
.mast{border-bottom:3px double var(--rule);padding-bottom:6px;text-align:center}
.kick,.fo{font-size:.8em;letter-spacing:.12em;text-transform:uppercase;margin:0;color:var(--mid)}
.kick b{color:var(--red)}
.why,.src,.sum,.foot{font-size:.88em;color:var(--mid)}
.why{text-align:center;font-style:italic;margin-bottom:4px}
.fresh{text-align:center;font-size:.85em;font-weight:bold;margin:0}
a[href^="tel:"]{white-space:nowrap}
.extra{border:4px solid var(--red);padding:2px 12px 8px;margin:16px 0}
.extra h2{color:var(--red);border:0;margin:8px 0 4px;font-size:1em}
ul,ol{padding-left:1.2em}li{margin:0 0 7px}
.help{list-style:none;padding:0}
.radio{border:3px double var(--rule);padding:0 14px 6px;margin:20px 0;text-align:center}
.radio h2{border:0;margin:10px 0 0;padding:0}
.radio .dial{font-size:1.9em;line-height:1.1;margin:4px 0 6px;letter-spacing:.02em}
.radio .dial b{color:var(--red)}
.sec{font-size:.75em;letter-spacing:.1em;text-transform:uppercase;color:var(--mid)}
.sum{display:block}
.foot{border-top:3px double var(--rule);margin-top:26px;padding-top:8px}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
""".strip()


class Lite(HTMLParser):
    """Keeps only plain text, paragraphs, lists, bold/italic and real links."""
    KEEP = {"p", "b", "strong", "i", "em", "ul", "ol", "li", "br"}
    HEADS = {"h1", "h2", "h3", "h4", "h5", "h6"}
    DROP = {"script", "style", "svg", "noscript", "template", "button", "form", "figure", "img", "audio", "video"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.drop, self.links = [], 0, []

    def handle_starttag(self, tag, attrs):
        if self.drop or tag in self.DROP:
            if tag in self.DROP and tag not in ("img", "br"):
                self.drop += 1
            return
        if tag in self.KEEP:
            self.out.append("<br>" if tag == "br" else f"<{tag}>")
        elif tag in self.HEADS:
            self.out.append("<h3>")
        elif tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith(("https://", "http://", "tel:", "mailto:")):
                ext = ' target="_blank" rel="noopener"' if href.startswith("http") and "nevadacitynugget.com" not in href else ""
                self.out.append(f'<a href="{htmllib.escape(href)}"{ext}>')
                self.links.append(True)
            elif href.startswith("#") or (href and not re.match(r"^[a-z]+:", href)):
                self.out.append(f'<a href="/{htmllib.escape(href.lstrip("/"))}">')
                self.links.append(True)
            else:
                self.links.append(False)

    def handle_endtag(self, tag):
        if tag in self.DROP and tag not in ("img", "br"):
            self.drop = max(0, self.drop - 1)
            return
        if self.drop:
            return
        if tag in self.KEEP and tag != "br":
            self.out.append(f"</{tag}>")
        elif tag in self.HEADS:
            self.out.append("</h3>")
        elif tag == "a" and self.links:
            if self.links.pop():
                self.out.append("</a>")

    def handle_data(self, data):
        if not self.drop:
            self.out.append(htmllib.escape(data, quote=False))


def lite(fragment):
    p = Lite()
    p.feed(fragment)
    p.close()
    out = "".join(p.out)
    out = re.sub(r"[ \t\r\f\v]*\n\s*", "\n", out)
    out = re.sub(r"<(p|li|b|i|em|strong|h3)>\s*</\1>", "", out)
    return out.strip()


def element_at(html, start):
    """The whole element whose opening tag begins at start, matched by depth of the same tag name."""
    tag = re.match(r"<([a-z0-9]+)", html[start:]).group(1)
    depth, pos = 0, start
    pat = re.compile(rf"<(/?){tag}\b[^>]*>", re.I)
    for m in pat.finditer(html, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return html[start:m.end()]
    return html[start:]


def top_region(html):
    body = html.find("<body")
    banner = html.find('class="banner"', body)
    first = html.find("<section", banner if banner > 0 else body)
    return html[banner if banner > 0 else body:first if first > 0 else len(html)]


def extra_box(top):
    """The EXTRA box the Nugget Extra task puts under the banner line, if the page carries one."""
    for m in re.finditer(r"<(div|aside|section|article)\b[^>]*>", top):
        el = element_at(top, m.start())
        t = news_feed.text(el)
        if t.startswith("EXTRA") or re.search(r'class="[^"]*\bextra\b', m.group(0), re.I):
            return el
    return None


def weatherline(top):
    m = re.search(r'<div class="weatherline">(.*?)</div>', top, re.S)
    if not m:
        return []
    rows = []
    for k, v in re.findall(r'<span class="wl-k">(.*?)</span>(.*?)</span>', m.group(1), re.S):
        rows.append((news_feed.text(k), lite(v)))
    return rows


def evening_line(top):
    for p in re.findall(r"<p\b[^>]*>.*?</p>", top, re.S):
        if news_feed.text(p).lower().startswith("evening update"):
            return lite(p)
    return None


def weather_story(html):
    i = html.find('id="weather"')
    if i < 0:
        return None
    sec = html[i:html.find("</section>", i)]
    m = re.search(r"<article\b[^>]*>(.*?)</article>", sec, re.S)
    if not m:
        return None
    art = re.sub(r'<p class="meta"[^>]*>.*?</p>', "", m.group(1), flags=re.S)
    art = re.sub(r'<p class="subdeck"[^>]*>(.*?)</p>', r'<p class="sum">\1</p>', art, flags=re.S)
    keep = re.findall(r'<h3[^>]*>.*?</h3>|<p class="sum">.*?</p>|<p\b[^>]*>.*?</p>', art, re.S)
    out = []
    for piece in keep:
        cls = ' class="src"' if 'class="src"' in piece else ' class="sum"' if 'class="sum"' in piece else ""
        body = lite(piece)
        if cls and body.startswith("<p>"):
            body = f"<p{cls}>" + body[3:]
        out.append(body)
    return "\n".join(x for x in out if x)


ABBREV = re.compile(r"(?:\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec|St|Ave|Blvd|Rd|Mr|Mrs|Ms|Dr|No|U\.S|vs|Inc|Co|Jr|Sr)|\b[A-Z])\.$")


def first_sentence(s):
    s = s.strip()
    for m in re.finditer(r"[.?!](?=\s|$)", s):
        if m.end() >= 40 and not ABBREV.search(s[:m.end()]):
            s = s[:m.end()]
            break
    if len(s) > SUMMARY_CHARS:
        s = s[:SUMMARY_CHARS].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return s


def headlines(html):
    items = []
    for section, head, sid, desc in news_feed.stories(html):
        if section in SKIP_SECTIONS:
            continue
        summ = first_sentence(desc) if desc else ""
        items.append(
            f'<li><span class="sec">{htmllib.escape(section, quote=False)}</span><br>'
            f'<a href="/#{htmllib.escape(sid)}">{htmllib.escape(head, quote=False)}</a>'
            + (f'<span class="sum">{htmllib.escape(summ, quote=False)}</span>' if summ else "") + "</li>")
        if len(items) >= MAX_STORIES:
            break
    return items


def render(html, stamp):
    top = top_region(html)
    folio = re.search(r'<div class="folio">(.*?)</div>', html, re.S)
    bolds = [news_feed.text(b) for b in re.findall(r"<b>(.*?)</b>", folio.group(1))] if folio else []
    vol = next((b for b in bolds if b.lower().startswith("vol")), "")
    day = bolds[-1] if bolds else ""
    banner = re.search(r'<p class="banner"[^>]*>(.*?)</p>', html, re.S)
    banner = news_feed.text(banner.group(1)) if banner else "Today's Edition"

    parts = []
    box = extra_box(top)
    if box:
        inner = lite(box)
        parts.append('<section class="extra" aria-labelledby="extra">\n<h2 id="extra">Nugget Extra · Emergency</h2>\n' + inner + "\n</section>")

    rows = weatherline(top)
    eve = evening_line(top)
    if rows or eve:
        lines = "".join(f"<li><b>{htmllib.escape(k)}:</b> {v}</li>\n" for k, v in rows)
        parts.append('<h2 id="now">Conditions</h2>\n<ul>\n' + lines + "</ul>" + (f"\n{eve}" if eve else ""))

    parts.append(RADIO)
    parts.append('<h2 id="help">Emergency Numbers &amp; Links</h2>\n' + HELP)

    wx = weather_story(html)
    if wx:
        parts.append('<h2 id="weather">Weather</h2>\n' + wx)

    heads = headlines(html)
    if heads:
        parts.append('<h2 id="news">Today\'s Headlines</h2>\n<ol>\n' + "\n".join(heads) + "\n</ol>\n"
                     '<p class="sum">Headlines open the full paper, which is much larger, with pictures.</p>')

    title = "Lite Edition · Nevada City Nugget"
    desc = ("The Nevada City Nugget's Lite Edition: alerts, weather, emergency numbers and today's headlines "
            "in a tiny text page for storms, power outages and weak signal.")
    csp = (f"default-src 'none'; script-src '{SCRIPT_HASH}'; style-src 'unsafe-inline'; img-src data:; "
           "worker-src 'self'; base-uri 'none'; form-action 'none'")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="description" content="{desc}">
<link rel="canonical" href="https://nevadacitynugget.com/lite/">
<link rel="icon" href="data:,">
<title>{title}</title>
<style>
{CSS}
</style>
</head>
<body>
<main>
<header class="mast">
<p class="kick"><b>Lite Edition</b> · {htmllib.escape(banner)}</p>
<h1>Nevada City Nugget</h1>
<p class="fo">{htmllib.escape(vol)} · {htmllib.escape(day)}</p>
</header>
<p class="why">Small enough for one bar of signal: no pictures, no fonts, no trackers. Open it once while you have signal and your phone keeps the last copy for when the signal drops.</p>
<p class="fresh"><span class="stamp">This copy was refreshed {stamp}.</span></p>
{chr(10).join(parts)}
<footer class="foot">
<p><b>Write the Nugget:</b> <a href="mailto:news@nevadacitynugget.com">news@nevadacitynugget.com</a></p>
<p><a href="/">Full paper</a> · <a href="/visitor.html">Visitor Guide</a> · <a href="/standards.html">Standards</a> · Bookmark this page: nevadacitynugget.com/lite/</p>
</footer>
</main>
<script>{REGISTER}</script>
</body>
</html>
"""


def build(root):
    root = pathlib.Path(root)
    html = (root / "index.html").read_text(encoding="utf-8")
    now = datetime.datetime.now(PACIFIC)
    stamp = now.strftime("%-I:%M %p Pacific, %A, %B %-d")
    page = render(html, stamp)
    path = root / "lite" / "index.html"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    # Only the refresh time changed: leave the file alone, so upkeep makes no empty commits.
    if STAMP_RE.sub("", old) == STAMP_RE.sub("", page):
        return
    path.parent.mkdir(exist_ok=True)
    path.write_text(page, encoding="utf-8")
    print(f"updated lite/index.html ({len(page.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    build(pathlib.Path(__file__).resolve().parent.parent)
