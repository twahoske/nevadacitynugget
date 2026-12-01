#!/usr/bin/env python3
"""Post this morning's Nugget to Instagram (one feed post and one Story) and to
the Nugget's Facebook Page (the feed card, with clickable links).

Run by .github/workflows/social-post.yml. Once a day, after the website shows
today's date in its folio, it:

  1. reads the lead story and three more headlines from https://nevadacitynugget.com/
     (it skips anything marked Promotional, Courtesy, Sponsored or Paid),
  2. draws a 1080x1350 feed card and a 1080x1920 Story card in the paper's
     1941 style (Playwright + Chromium),
  3. pushes both JPEGs to the social-cards branch, which Instagram fetches
     from raw.githubusercontent.com (main and the website are never touched),
  4. publishes them with Meta's official Instagram content-publishing API, and
     posts the feed card to the Facebook Page (Page tokens only; needs the
     pages_manage_posts permission),
  5. records what it posted in social-cards:posted/YYYY-MM-DD.json, so a day is
     never posted twice, and a half-finished day (feed done, Story failed) only
     retries the missing part.

Steps (each is a subcommand, so the workflow can skip the browser install on
the many hourly runs that have nothing to do):

  gate     decide whether today still needs posting; with WAIT=yes keep looking
           every 2 minutes until the site shows today's paper or the window closes
  render   draw out/feed.jpg, out/story.jpg and write out/caption.txt
  publish  push the cards, post them, record the result

Three slots a day (Todd, Nov 14 2026), each with its own Pacific window and keys
in the day's record: "front" (the front page, 5:45-10:00 AM), "merchant" (Merchant
of the Day, 11:00 AM-2:30 PM), "restorative" (The Daily Restorative, Wednesdays and
Saturdays only, 2:45-3:45 PM; from Dec 2026 it runs on the Visitor Guide, visitor.html,
not in the paper, so this slot reads that page) and "spotlight" (the day's first Tonight / Grand
Opening / Now Open item, 4:00-7:30 PM; skipped on days without one). SLOT picks
one; otherwise the clock does. A manual run skips the window check.
Secrets: IG_ACCESS_TOKEN and IG_USER_ID. A token that starts with "IG" (Instagram
Login) goes to graph.instagram.com; any other (a Facebook Page token) goes to
graph.facebook.com. DRY_RUN=yes renders and reports, and pushes or posts nothing.
"""
import html as htmlmod
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

SITE = "https://nevadacitynugget.com/"
REPO = "twahoske/nevadacitynugget"
BRANCH = "social-cards"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"
GRAPH_VERSION = "v23.0"
UA = {"User-Agent": "nevadacitynugget-social-post"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
SKIP_META = re.compile(r"promotional|courtesy|sponsored|paid", re.I)
SKIP_HEAD = re.compile(r"^(otherwise|quiet\b)|\bquiet record\b", re.I)
HASHTAGS = "#NevadaCity #NevadaCityCA #NevadaCounty #GoldCountry #LocalNews"
SHOP_TAGS = "#NevadaCity #ShopLocal #NevadaCityCA #GoldCountry #SmallBusiness"
SPOT_TAGS = "#NevadaCity #NevadaCityCA #NevadaCounty #GoldCountry #ThingsToDo"
WELL_TAGS = "#NevadaCity #NevadaCityCA #Wellness #GoldCountry #ShopLocal"
RESTORATIVE_DAYS = {2, 5}  # Wednesday, Saturday (Python weekday)
# Three posts a day (Todd, Nov 14 2026). Each slot has its own Pacific window and
# its own keys in posted/YYYY-MM-DD.json (front page keys have no prefix).
SLOTS = {
    "front": (5 * 60 + 45, 10 * 60, ""),
    # Merchant of the Day (Todd, Nov 17 2026: out by 10 AM so readers can go that
    # day). The morning push run holds until 8:30 and posts it; the window stays
    # open until 7:30 PM so any later run catches a missed one.
    "merchant": (8 * 60 + 30, 19 * 60 + 30, "merchant_"),
    "spotlight": (16 * 60, 19 * 60 + 30, "spotlight_"),
    # Under the Influence (Todd, Nov 18 2026): the publisher's KVMR show, 8-10 PM on
    # the third Wednesday of each month. Posted about 7:30 PM from the paper's
    # third-Wednesday "Tonight" box (see RADIO_* below); never by the spotlight slot.
    "radio": (19 * 60 + 25, 20 * 60 + 30, "radio_"),
    # The Daily Restorative (Todd, Nov 16 2026): Wednesdays and Saturdays only,
    # about 3 PM, from that morning's paper (see RESTORATIVE_DAYS).
    "restorative": (14 * 60 + 45, 15 * 60 + 45, "restorative_"),
    # Weekly posts (Todd, Nov 14 2026); always started with SLOT=weekly:
    # Thursday ~3 PM Thirsty Thursday, Friday ~1 PM the Geezer Gig, Saturday ~9 AM
    # live music this weekend (from social/weekly/YYYY-MM-DD.json, written ahead).
    "weekly": (8 * 60 + 30, 17 * 60 + 30, "weekly_"),
}
# When a push may post the weekly card by the clock (Python weekday: Thu 3, Fri 4,
# Sat 5): Thursday 3-5:30 PM, Friday 1-4:30 PM, Saturday 9 AM-noon.
WEEKLY_AUTO = {3: (15 * 60, 17 * 60 + 30), 4: (13 * 60, 16 * 60 + 30), 5: (9 * 60, 12 * 60)}
DRINKS = "https://nevadacitynugget.com/drinks.html"
# Thirsty Thursday works down this list one bar a week (by ISO week number),
# skipping any no longer in the Bar Guide. Bars closed Thursdays or members-only
# are left off.
THIRSTY = ["Golden Era", "Mine Shaft Saloon", "The Fern", "The National Bar",
           "Trailhead Tavern", "Good Bones Biergarten", "Friar Tuck's", "The River Downtown",
           "Three Forks", "Deer Creek Bar & Grill", "Crazy Horse Saloon", "Nevada City Winery",
           "Jernigan's", "Northridge", "The Willo"]
RADIO_HEAD = "under the influence"
RADIO_START = "2026-12-01"  # Nov 18 2026 went out by hand as a spotlight
RADIO_CAPTION = """Tonight on KVMR

Under the Influence, live 8 to 10 PM on 89.5 KVMR FM, Nevada City.

Jerianne Van Dijk and Todd Wahoske take you on a musical journey through time, space and cultures: folk songs to old-school hip-hop, the influences behind the music, and new artists pushing their genres somewhere new. Every third Wednesday of the month.

Listen live: radiorethink.com/listen/kvmr
Playlists: spinitron.com/KVMR
Missed it? kvmr.org/archives

Disclosure: the Nugget's publisher, Todd Wahoske, co-hosts the show.

#NevadaCity #KVMR #CommunityRadio #NevadaCounty #GoldCountry"""


def radio_night(now):
    """The third Wednesday of the month (days 15-21), from RADIO_START on."""
    return now.weekday() == 2 and 15 <= now.day <= 21 and now.strftime("%Y-%m-%d") >= RADIO_START


SPOT_LABELS = {"tonight", "grand opening", "now open", "this weekend", "special spotlight", "weekend spotlight"}
SPOT_PREFIX = re.compile(r"^(special|weekend) spotlight\s*·\s*", re.I)


# ---------------------------------------------------------------- reading the paper

def now_pacific():
    return datetime.now(ZoneInfo("America/Los_Angeles"))


def long_date(now):
    return f"{now:%A}, {now:%B} {now.day}, {now.year}"


def text(fragment):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]*>", " ", fragment)).split())


def fetch_site():
    url = SITE + "?social-check=" + str(int(time.time()))
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", **UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def folio(page):
    """(volume line, date) from the folio; the date is the last <b> (house rule)."""
    m = re.search(r'class="folio"[^>]*>(.*?)</div>', page, re.S)
    if not m:
        return None, None
    bolds = [text(b) for b in re.findall(r"<b>(.*?)</b>", m.group(1), re.S)]
    if not bolds:
        return None, None
    return (bolds[0] if len(bolds) > 1 else ""), bolds[-1]


def stories(page):
    """Headlines in paper order: dicts with meta, head, deck."""
    found, seen = [], set()
    for body in re.findall(r"<article\b[^>]*>(.*?)</article>", page, re.S):
        h = re.search(r"<h3[^>]*>(.*?)</h3>", body, re.S)
        if not h:
            continue
        head = text(h.group(1))
        meta_m = re.search(r'<p class="meta">(.*?)</p>', body, re.S)
        meta = text(meta_m.group(1)) if meta_m else ""
        deck_m = re.search(r'<p class="subdeck">(.*?)</p>', body, re.S)
        deck = text(deck_m.group(1)) if deck_m else ""
        if (len(head) < 12 or head in seen or SKIP_META.search(meta) or SKIP_HEAD.search(head)
                or re.match(r"^(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,", head)):
            continue
        seen.add(head)
        found.append({"meta": meta, "head": head, "deck": deck})
    return found


def sections(page):
    """Each section's kicker label and its first story, in paper order."""
    out = []
    for part in re.split(r'<h2 class="kicker">', page)[1:]:
        label = text(part[: part.find("</h2>")])
        body = part[part.find("</h2>"):]
        h = re.search(r"<h3[^>]*>(.*?)</h3>", body, re.S)
        if not h:
            continue
        meta_m = re.search(r'<p class="meta">(.*?)</p>', body, re.S)
        deck_m = re.search(r'<p class="subdeck">(.*?)</p>', body, re.S)
        out.append({"label": label, "head": text(h.group(1)),
                    "meta": text(meta_m.group(1)) if meta_m else "",
                    "deck": text(deck_m.group(1)) if deck_m else ""})
    return out


def pick(slot, page):
    """What a slot posts: a dict for the card and caption, or None if nothing today."""
    vol, date = folio(page)
    base = {"vol": vol, "date": date, "slot": slot}
    if slot == "front":
        found = stories(page)
        if not found:
            return None
        lead = found[0]
        return {**base, "lead": lead, "more": found[1:4], "detail": "",
                "kick": clip(lead["meta"].split("·")[0].strip(), 40) or "Today's Lead",
                "foot": "Read Today's Paper Free",
                "small": "nevadacitynugget.com · link in bio · new every morning by 6"}
    if slot == "merchant":
        sec = next((x for x in sections(page) if x["label"].lower() == "merchant of the day"), None)
        if not sec or SKIP_META.search(sec["meta"]):
            return None
        bits = [b.strip() for b in sec["meta"].split("·") if b.strip()]
        num = bits[0] if bits and bits[0].lower().startswith("no.") else ""
        return {**base, "lead": sec, "more": [], "detail": " · ".join(bits[1:] if num else bits),
                "kick": "Merchant of the Day" + (f" · {num}" if num else ""),
                "foot": "Read the Full Profile",
                "small": "nevadacitynugget.com · link in bio · chosen by the Nugget, no one pays to appear"}
    if slot == "restorative":
        # The Daily Restorative moved off the paper onto the Visitor Guide (Todd,
        # Nov 30 2026), so look there when today's paper has no such section.
        sec = next((x for x in sections(page) if x["label"].lower() == "the daily restorative"), None)
        if not sec:
            try:
                sec = next((x for x in sections(fetch(SITE + "visitor.html"))
                            if x["label"].lower() == "the daily restorative"), None)
            except Exception:
                sec = None
        if not sec or SKIP_META.search(sec["meta"]):
            return None
        bits = [b.strip() for b in sec["meta"].split("·") if b.strip()]
        num = bits[0] if bits and bits[0].lower().startswith("no.") else ""
        return {**base, "lead": sec, "more": [], "detail": " · ".join(bits[1:] if num else bits),
                "kick": "The Daily Restorative" + (f" · {num}" if num else ""),
                "foot": "Step Right Up: Read the Spotlight",
                "small": "nevadacitynugget.com/wellness.html · link in bio · no one pays to appear"}
    if slot == "spotlight":
        want = spot_match()
        sec = next((x for x in sections(page) if x["label"].lower() in SPOT_LABELS
                    and not SKIP_META.search(x["meta"])
                    and RADIO_HEAD not in x["head"].lower()
                    and (not want or want in " ".join((x["label"], x["head"], x["meta"])).lower())), None)
        if not sec:
            return None
        return {**base, "lead": sec, "more": [], "detail": SPOT_PREFIX.sub("", sec["meta"]),
                "kick": sec["label"], "foot": "Details in Today's Paper",
                "small": "nevadacitynugget.com · link in bio"}
    if slot == "radio":
        sec = next((x for x in sections(page) if RADIO_HEAD in x["head"].lower()), None)
        if not sec:
            return None
        return {**base, "lead": sec, "more": [], "detail": SPOT_PREFIX.sub("", sec["meta"]),
                "kick": "Tonight on KVMR", "foot": "Tune In: 89.5 FM or Listen Live",
                "small": "radiorethink.com/listen/kvmr · the Nugget's publisher co-hosts",
                "caption": RADIO_CAPTION}
    if slot == "weekly":
        return weekly(base, now_pacific(), page)
    raise SystemExit(f"unknown slot {slot}")


def fetch(url):
    req = urllib.request.Request(url + "?social=" + str(int(time.time())),
                                 headers={"Cache-Control": "no-cache", **UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def bars(page):
    """The Bar Guide's entries: name, address, hours, note (source line dropped)."""
    out = []
    for block in re.split(r'class="d-name"', page)[1:]:
        def field(cls):
            m = re.search(r'class="' + cls + r'"[^>]*>(.*?)</(?:span|p|div)>', block, re.S)
            return text(m.group(1)) if m else ""
        name = text(re.match(r"[^>]*>(.*?)</", block, re.S).group(1))
        note = re.sub(r"\s*Source:.*$", "", field("d-note")).strip()
        out.append({"name": name, "addr": field("d-addr"), "hours": field("d-hours"), "note": note})
    return out


def weekly(base, now, page=""):
    day = now.weekday()  # Mon 0 ... Thu 3, Fri 4, Sat 5
    if day == 3:
        guide = bars(fetch(DRINKS))
        listed = [b for want in THIRSTY for b in guide if b["name"].lower().startswith(want.lower())]
        if not listed:
            return None
        bar = listed[now.isocalendar()[1] % len(listed)]
        return {**base, "slot": "weekly", "lead": {"head": bar["name"], "deck": bar["note"], "meta": ""},
                "more": [], "detail": bar["addr"],
                "kick": "Thirsty Thursday", "foot": "Where Can I Get a Damn Drink?",
                "small": "the Nugget's bar guide · nevadacitynugget.com/drinks.html · link in bio",
                "tags": "#ThirstyThursday #NevadaCity #NevadaCityCA #GoldCountry #CheersToTheWeekend",
                "more_text": ("Hours: " + bar["hours"] + "\n\n" if bar["hours"] else "") + "Hours change; check before you go. Every bar in town, in the Nugget's guide: nevadacitynugget.com/drinks.html (link in bio). Please drink responsibly."}
    if day == 4:
        # Facts: crazyhorsenc.com event listing (Nov 13, 2026: 5:00-8:00 pm, FREE) and Todd.
        return {**base, "slot": "weekly",
                "lead": {"head": "The Geezer Gig at the Crazy Horse", "meta": "",
                         "deck": "Live music to start the weekend early, every Friday from 5 to 8 PM. Free."},
                "more": [], "detail": "Crazy Horse Saloon · 230 Commercial St.",
                "kick": "Friday Early Show", "foot": "Tonight, 5 to 8 PM",
                "small": "this week's lineup at crazyhorsenc.com · more in the Nugget, link in bio",
                "tags": "#NevadaCity #LiveMusic #FridayNight #NevadaCityCA #GoldCountry",
                "more_text": "This week's lineup is on the Crazy Horse's calendar at crazyhorsenc.com. More to do this weekend in the Nugget, free at nevadacitynugget.com (link in bio)."}
    if day == 5:
        path = ROOT / "social" / "weekly" / f"{now:%Y-%m-%d}.json"
        if not path.exists():
            return saturday_from_paper(base, now, page)
        d = json.loads(path.read_text(encoding="utf-8"))
        return {**base, "slot": "weekly",
                "lead": {"head": d["head"], "deck": d.get("deck", ""), "meta": ""},
                "more": [{"head": x} for x in d.get("items", [])][:4], "also_label": d.get("items_label", "On the Bill"),
                "detail": d.get("detail", ""), "kick": d.get("kick", "This Weekend"),
                "foot": d.get("foot", "More in Today's Nugget"),
                "small": "nevadacitynugget.com · link in bio",
                "tags": "#NevadaCity #LiveMusic #ThingsToDo #NevadaCityCA #GoldCountry",
                "caption": d.get("caption", "")}
    return None


VENUE = re.compile(r"<b>([^<]{3,60})</b>\s*\(([^)]{3,60})\)\.(.*?)(?=<b>|</p>|</div>)", re.S)
DAYMARK = re.compile(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} \d{1,2}:")


def saturday_shows(page, now):
    """Saturday's dated listings from the paper's venue calendars (Amusements):
    "<b>Venue</b> (address). Sat Nov 21: <a>Show</a>, 9:00 PM, $20; <a>...</a>..."
    Returns [(show, venue, address, rest)] exactly as the paper prints them."""
    mark = now.strftime("Sat %b ") + str(now.day) + ":"
    out = []
    for m in VENUE.finditer(page):
        venue, addr, body = (htmlmod.unescape(x).strip() for x in m.groups())
        body_text = htmlmod.unescape(re.sub(r"<[^>]+>", "", m.group(3)))
        i = body_text.find(mark)
        if i < 0:
            continue
        seg = body_text[i + len(mark):]
        nxt = DAYMARK.search(seg)
        seg = seg[:nxt.start()] if nxt else seg
        seg = seg.split(" Listings via")[0].strip().rstrip(".")
        for entry in seg.split(";"):
            parts = [x.strip() for x in entry.split(",")]
            show = parts[0]
            rest = ", ".join(x for x in parts[1:] if x)
            if show and not SKIP_META.search(entry):
                out.append((show, venue.split(" (")[0], addr, rest))
    return out


def saturday_from_paper(base, now, page):
    """No hand-written file for this Saturday: build the roundup from that
    morning's venue listings in the paper (Todd, Nov 19 2026: live music venues
    and bars). Nothing listed means no post."""
    shows = saturday_shows(page, now)
    if not shows:
        return None
    short = lambda v: re.sub(r"\s+(Saloon & Grill|Saloon|& Grill)$", "", v)
    items = [" · ".join(x for x in (show, short(venue), rest.replace(":00 ", " ").replace(", ", " · ")) if x)
             for show, venue, addr, rest in shows]
    lines = [f"{show}, {venue}, {addr}" + (f", {rest}" if rest else "") for show, venue, addr, rest in shows]
    when = now.strftime("%A, %b. ") + str(now.day)
    cap = ("This Weekend\n\nTonight in Nevada City, " + when + "\n\n" + "\n".join("❦ " + x for x in lines)
           + "\n\nPer the venues' own calendars, as listed in this morning's Nugget; check before you go. "
           "More listings every morning, free at nevadacitynugget.com (link in bio).\n\n"
           "#NevadaCity #NevadaCityCA #LiveMusic #GoldCountry #ThingsToDo")
    return {**base, "slot": "weekly",
            "lead": {"head": "Saturday Night Out", "meta": "",
                     "deck": f"{len(shows)} on the bill tonight, from the venues' own calendars" if len(shows) > 1 else "On the bill tonight, from the venue's own calendar"},
            "more": [{"head": x} for x in items][:4], "also_label": "On the Bill",
            "detail": when, "kick": "This Weekend", "foot": "More in Today's Nugget",
            "small": "nevadacitynugget.com · link in bio",
            "tags": "#NevadaCity #LiveMusic #ThingsToDo #NevadaCityCA #GoldCountry",
            "caption": cap}


def clip(s, n):
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0].rstrip(" ,;:·")
    return cut + "…"


def caption(item):
    lead, slot = item["lead"], item["slot"]
    if slot == "front":
        return front_caption(item["vol"], item["date"], lead, item["more"])
    lines = [item["kick"], "", lead["head"]]
    if lead["deck"]:
        lines.append(lead["deck"])
    if item.get("caption"):
        return item["caption"].replace("\u2014", ",")[:2100]
    if item["detail"]:
        lines += ["", item["detail"]]
    if slot == "weekly":
        lines += ["", item["more_text"], "", item["tags"]]
        return "\n".join(lines).replace("\u2014", ",")[:2100]
    if slot == "merchant":
        lines += ["", "Read the full profile in today's Nugget, free at nevadacitynugget.com (link in bio).",
                  "", "Chosen by the Nugget; no one pays to appear. The Nugget's publisher owns The Hat Store on Broad Street.",
                  "", SHOP_TAGS]
    elif slot == "restorative":
        lines += ["", "Today's spotlight is in the Nevada City Visitor Guide, free at nevadacitynugget.com/visitor.html, and the whole cabinet is in Tonics & Tinctures, our Nevada City wellness guide: nevadacitynugget.com/wellness.html (link in bio).",
                  "", "Chosen by the Nugget; no one pays to appear. The Nugget cures nothing and offers no medical advice. The Nugget's publisher owns The Hat Store on Broad Street.",
                  "", WELL_TAGS]
    else:
        lines += ["", "More in today's Nugget, free at nevadacitynugget.com (link in bio).", "", SPOT_TAGS]
    return "\n".join(lines).replace("\u2014", ",")[:2100]


def front_caption(vol, date, lead, more):
    lines = [f"{date}" + (f" · {vol}" if vol else ""), "", lead["head"]]
    if lead["deck"]:
        lines.append(lead["deck"])
    if more:
        lines += ["", "Also in today's paper:"] + [f"❦ {s['head']}" for s in more]
    lines += ["", "Read the whole paper free at nevadacitynugget.com (link in bio). New every morning by 6.",
              "", HASHTAGS]
    return "\n".join(lines).replace("—", ",")[:2100]


# ---------------------------------------------------------------- the cards

CARD = """<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Besley:ital,wght@0,400;0,600;0,700;0,800;0,900;1,400;1,600&family=Grenze+Gotisch:wght@900&display=swap">
<style>
:root{--paper:#f0ead9;--ink:#201c13;--soft:#5f5743;--mid:#564e3b;--rule:#9c927a;--red:#7e2a18;--d:"Besley",Georgia,serif}
html,body{margin:0}
.pg{width:1080px;height:__H__px;box-sizing:border-box;background:var(--paper);background-image:radial-gradient(ellipse at 50% 0%,rgba(0,0,0,.05),transparent 65%);color:var(--ink);padding:__PAD__;display:flex;flex-direction:column;position:relative;font-family:var(--d)}
.pg::before{content:"";position:absolute;inset:22px;border:3px solid var(--ink);outline:1.5px solid var(--ink);outline-offset:-10px}
.banner{text-align:center;font-weight:900;font-size:22px;letter-spacing:.34em;text-transform:uppercase;border-top:3px solid var(--ink);border-bottom:3px solid var(--ink);padding:8px 0}
h1{font-family:"Grenze Gotisch",var(--d);font-weight:900;font-size:118px;line-height:.95;margin:22px 0 0;text-align:center;white-space:nowrap}
.folio{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;column-gap:18px;border-top:3px solid var(--ink);border-bottom:1.5px solid var(--ink);padding:9px 4px;margin-top:16px;font-size:17px;letter-spacing:.08em;text-transform:uppercase}
.folio b{font-weight:800}.f-r{text-align:right}.f-c{text-align:center;padding:0 22px;border-inline:1.5px solid var(--rule)}
.body{flex:1;display:flex;flex-direction:column;justify-content:safe center;min-height:0;box-sizing:border-box;padding:26px 0}
.kick{text-align:center;color:var(--red);font-weight:800;font-size:24px;letter-spacing:.16em;text-transform:uppercase}
.head{text-align:center;font-weight:900;font-size:__HS__px;line-height:1.02;letter-spacing:-.01em;margin:16px 0 0}
.x .kick{align-self:center;background:var(--red);color:var(--paper);font-weight:900;font-size:26px;letter-spacing:.24em;padding:10px 18px 10px 24px}
.x .detail{font-size:26px}
.detail{text-align:center;font-weight:700;font-size:24px;letter-spacing:.1em;text-transform:uppercase;margin:22px 10px 0;padding:10px 0;border-top:1.5px solid var(--rule);border-bottom:1.5px solid var(--rule)}
.deck{text-align:center;font-style:italic;font-weight:600;font-size:32px;line-height:1.25;color:var(--mid);margin:20px 20px 0}
.also{margin-top:34px;border-top:1.5px solid var(--ink);padding-top:16px}
.also p.k{margin:0 0 10px;text-align:center;font-weight:800;font-size:20px;letter-spacing:.24em;text-transform:uppercase}
.also ul{list-style:none;margin:0;padding:0}
.also li{font-size:28px;line-height:1.25;font-weight:600;padding:9px 0 9px 42px;position:relative;border-bottom:1px solid var(--rule)}
.also li::before{content:"❦";position:absolute;left:4px;top:8px;color:var(--red)}
.foot{border-top:3px solid var(--ink);padding-top:14px;margin-top:22px;text-align:center;font-weight:800;font-size:30px;letter-spacing:.12em;text-transform:uppercase}
.foot small{display:block;font-weight:400;font-style:italic;font-size:22px;letter-spacing:.03em;text-transform:none;color:var(--mid);margin-top:4px}
</style></head><body><div class="pg __X__" id="pg">
<div class="banner">A Modern-Vintage Daily Paper</div>
<h1>Nevada City Nugget</h1>
<div class="folio"><span><b>__VOL__</b></span><span class="f-c"><b>__DATE__</b></span><span class="f-r"><b>Nevada City</b></span></div>
<div class="body" id="body">
<div class="kick">__KICK__</div>
<div class="head" id="head">__HEAD__</div>
__DECK__
__DETAIL__
__ALSO__
</div>
<div class="foot">__FOOT__<small>__SMALL__</small></div>
</div></body></html>"""

FIT = """() => {
  const body = document.getElementById('body'), head = document.getElementById('head');
  let size = parseFloat(getComputedStyle(head).fontSize);
  const start = size;
  const items = [...document.querySelectorAll('.also li')];
  let guard = 0;
  while (body.scrollHeight > body.clientHeight + 1 && guard++ < 200) {
    const d = document.querySelector('.deck');  // the detail line always stays
    if (size > 64) { size -= 4; head.style.fontSize = size + 'px'; }
    else if (d) { d.remove(); }
    else if (items.length > 1) { items.pop().remove(); }
    else break;
  }
  while (size < start) {  // after a cut, grow the headline back into the room
    head.style.fontSize = (size + 2) + 'px';
    if (body.scrollHeight > body.clientHeight + 1) { head.style.fontSize = size + 'px'; break; }
    size += 2;
  }
  return {size, left: document.querySelectorAll('.also li').length};
}"""


def card_html(kind, item):
    e = htmlmod.escape
    vol, date, lead, more = item["vol"], item["date"], item["lead"], item["more"]
    story = kind == "story"
    deck = f'<div class="deck">{e(clip(lead["deck"], 120 if kind == "feed" else 170))}</div>' if lead["deck"] else ""
    also = ""
    if more:
        label = item.get("also_label") or "Also in Today's Paper"
        also = ('<div class="also"><p class="k">' + e(label) + '</p><ul>'
                + "".join(f"<li>{e(clip(s['head'], 90))}</li>" for s in more) + "</ul></div>")
    kick = item["kick"]
    detail = f'<div class="detail">{e(clip(item["detail"], 90))}</div>' if item["detail"] else ""
    return (CARD.replace("__H__", "1920" if story else "1350")
            .replace("__PAD__", "250px 74px 250px" if story else "56px 74px 58px")
            .replace("__X__", "" if item["slot"] == "front" else "x")
            .replace("__HS__", ("96" if story else "80") if item["slot"] == "front" else (("170" if story else "150") if len(lead["head"]) <= 16 else ("124" if story else "108")))
            .replace("__VOL__", e(vol or "Daily"))
            .replace("__DATE__", e(date))
            .replace("__KICK__", e(kick))
            .replace("__HEAD__", e(lead["head"]))
            .replace("__DECK__", deck)
            .replace("__DETAIL__", detail)
            .replace("__FOOT__", e(item["foot"]))
            .replace("__SMALL__", e(item["small"]))
            .replace("__ALSO__", also))


def render(page=None, slot=None):
    page = page or fetch_site()
    item = pick(slot or current_slot(), page)
    if not item:
        raise SystemExit("nothing for this slot on the site; nothing rendered")
    OUT.mkdir(exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        for kind, h in (("feed", 1350), ("story", 1920)):
            pg = b.new_page(viewport={"width": 1080, "height": h}, device_scale_factor=1)
            pg.set_content(card_html(kind, item), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(500)
            fit = pg.evaluate(FIT)
            pg.screenshot(path=str(OUT / f"{kind}.jpg"), type="jpeg", quality=92)
            print(f"{kind}: headline {fit['size']}px, {fit['left']} more headlines")
        b.close()
    (OUT / "caption.txt").write_text(caption(item), encoding="utf-8")
    (OUT / "date.txt").write_text(item["date"] or "", encoding="utf-8")
    print(caption(item))


# ---------------------------------------------------------------- the record branch

def git(*args, check=True, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd or ROOT, check=check,
                          capture_output=True, text=True).stdout.strip()


def record(day):
    """Today's record from the social-cards branch, or {} if none."""
    git("fetch", "--depth=1", "origin", f"{BRANCH}:refs/remotes/origin/{BRANCH}", check=False)
    out = subprocess.run(["git", "show", f"origin/{BRANCH}:posted/{day}.json"], cwd=ROOT,
                         capture_output=True, text=True)
    return json.loads(out.stdout) if out.returncode == 0 else {}


def push_files(files, message):
    """Commit files ({path: bytes}) to the social-cards branch and push."""
    work = ROOT / ".social-cards"
    if not work.exists():
        exists = subprocess.run(["git", "rev-parse", "--verify", f"origin/{BRANCH}"], cwd=ROOT,
                                capture_output=True).returncode == 0
        if exists:
            git("worktree", "add", str(work), f"origin/{BRANCH}")
            git("checkout", "-B", BRANCH, cwd=work)
        else:
            git("worktree", "add", "--detach", str(work))
            git("checkout", "--orphan", BRANCH, cwd=work)
            git("rm", "-rf", "--quiet", ".", cwd=work)
            (work / "README.md").write_text(
                "Daily Instagram cards and post records for nevadacitynugget.com.\n"
                "Written by .github/workflows/social-post.yml on main. Not part of the website.\n")
    for rel, data in files.items():
        path = work / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    git("add", "-A", cwd=work)
    if not git("status", "--porcelain", cwd=work):
        return
    git("-c", "user.name=github-actions[bot]",
        "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-m", message, cwd=work)
    for attempt in range(5):
        if subprocess.run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=work).returncode == 0:
            return
        subprocess.run(["git", "pull", "--rebase", "origin", BRANCH], cwd=work)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError("could not push to the social-cards branch")


# ---------------------------------------------------------------- Instagram

def graph(token, path, params=None, method="GET"):
    base = "https://graph.instagram.com" if token.startswith("IG") else "https://graph.facebook.com"
    params = dict(params or {}, access_token=token)
    url = f"{base}/{GRAPH_VERSION}/{path}"
    data = None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")
        try:
            e = json.loads(detail)["error"]
            # Meta's codes say why (190 = key expired, 10/200 = permission,
            # 368 = blocked); they never contain the key itself.
            detail = (f"{e.get('message')} (code {e.get('code')}, subcode "
                      f"{e.get('error_subcode')}, type {e.get('type')}, "
                      f"trace {e.get('fbtrace_id')})")
        except Exception:
            pass
        raise RuntimeError(f"Instagram said {err.code}: {detail}") from None


def post(token, uid, image_url, caption_text=None, story=False):
    params = {"image_url": image_url}
    if story:
        params["media_type"] = "STORIES"
    else:
        params["caption"] = caption_text
    cid = graph(token, f"{uid}/media", params, "POST")["id"]
    for _ in range(30):  # Instagram fetches the image; wait until it is ready
        status = graph(token, cid, {"fields": "status_code"}).get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not prepare the {'Story' if story else 'post'} ({status})")
        time.sleep(4)
    # Instagram sometimes reports FINISHED a little before the media can be
    # published and answers "Media ID is not available" (subcode 2207027).
    # Wait and try again rather than failing the whole run.
    for attempt in range(6):
        try:
            return graph(token, f"{uid}/media_publish", {"creation_id": cid}, "POST")["id"]
        except RuntimeError as err:
            if "2207027" not in str(err) or attempt == 5:
                raise
            time.sleep(10)


# ---------------------------------------------------------------- steps

def spot_match():
    """SPOT_MATCH (a manual run's "pick" box) chooses a spotlight other than the first."""
    return " ".join(os.environ.get("SPOT_MATCH", "").lower().split())


def slot_prefix(slot):
    """Record-key prefix; a picked spotlight gets its own keys, so it can post
    on a day the regular spotlight already did."""
    pre = SLOTS[slot][2]
    if slot == "spotlight" and spot_match():
        pre += re.sub(r"[^a-z0-9]+", "-", spot_match()).strip("-")[:24] + "_"
    return pre


def open_slots(now=None):
    """SLOT from the environment, else every slot whose window holds the time,
    in posting order (an earlier missed slot goes before a later one)."""
    slot = os.environ.get("SLOT", "").strip()
    if slot and slot != "auto":
        return [slot]
    now = now or now_pacific()
    m = now.hour * 60 + now.minute
    # Weekly posts only run when asked for by name, never by the clock,
    # except on their own day (see WEEKLY_AUTO below).
    slots = [k for k in ("front", "merchant", "restorative", "spotlight", "radio")
             if (k != "restorative" or now.weekday() in RESTORATIVE_DAYS)
             and (k != "radio" or radio_night(now))
             and SLOTS[k][0] <= m <= SLOTS[k][1]]
    # Weekly posts also get a clock window on their own day, so a push can post
    # one when GitHub's weekly timer runs late (see WEEKLY_AUTO).
    w = WEEKLY_AUTO.get(now.weekday())
    if w and w[0] <= m <= w[1]:
        slots.append("weekly")
    return slots


def current_slot(now=None):
    """SLOT from the environment (the gate passes on the one it chose), else the
    first slot whose window holds the time."""
    return (open_slots(now) or ["front"])[0]


def wanted(slot=None):
    """Record keys a finished slot holds: Instagram feed + Story, plus the Facebook
    Page when the token is a Facebook Page token (Instagram Login tokens start "IG")."""
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    keys = ["feed", "story"] + ([] if token.startswith("IG") or not token else ["facebook"])
    prefix = slot_prefix(slot or current_slot())
    return [prefix + k for k in keys]


def facebook_caption(cap):
    """Facebook makes links clickable, so point straight at the paper."""
    return cap.replace("nevadacitynugget.com (link in bio)", "https://nevadacitynugget.com")


def post_facebook(token, image_url, message):
    page = graph(token, "me", {"fields": "id"})["id"]
    res = graph(token, f"{page}/photos", {"url": image_url, "message": message}, "POST")
    return res.get("post_id") or res["id"]


def in_window(now, slot=None):
    a, b, _ = SLOTS[slot or current_slot(now)]
    m = now.hour * 60 + now.minute
    return a <= m <= b


def gate(wait=False, ignore_window=False, pause=120, until=None):
    """Returns (go, slot, message). Picks the first open slot not yet posted today
    that has something in today's paper."""
    m = now_pacific().hour * 60 + now_pacific().minute
    if until and until - 300 <= m:  # hold: the morning run waits for the window
        while now_pacific().hour * 60 + now_pacific().minute < until:
            time.sleep(60)
    while True:
        now = now_pacific()
        day = now.strftime("%Y-%m-%d")
        cands = [s for s in open_slots(now) if ignore_window or in_window(now, s)]
        if ignore_window and not cands:
            cands = [current_slot(now)]
        if not cands:
            return False, "", f"outside every window ({now:%H:%M} Pacific); nothing to do"
        done = record(day)
        todo = [s for s in cands if not all(done.get(k) for k in wanted(s))]
        if not todo:
            return False, "", f"{'/'.join(cands)}: already posted for {day}; nothing to do"
        try:
            page = fetch_site()
            _, shown = folio(page)
        except Exception as err:
            page, shown = "", f"error {type(err).__name__}"
        if shown == long_date(now):
            for slot in todo:
                if pick(slot, page):
                    return True, slot, f"{slot}: site shows {shown}; posting"
            return False, "", f"{'/'.join(todo)}: nothing for this slot in today's paper; nothing posted"
        msg = f'{todo[0]}: site folio shows "{shown}", not "{long_date(now)}"'
        if not wait or now.hour * 60 + now.minute + pause / 60 > SLOTS[todo[0]][1]:
            return False, "", msg + "; nothing posted"
        print(msg + "; will look again", flush=True)
        time.sleep(pause)


def publish(dry_run=False):
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    uid = os.environ.get("IG_USER_ID", "") or ("me" if token.startswith("IG") else "")
    now = now_pacific()
    day, slot = now.strftime("%Y-%m-%d"), current_slot(now)
    pre = slot_prefix(slot)
    cap = (OUT / "caption.txt").read_text(encoding="utf-8")
    if dry_run:
        return f"DRY RUN ({slot}): cards rendered (see the run's artifacts); nothing pushed or posted"
    if not token or not uid:
        return "no IG_ACCESS_TOKEN / IG_USER_ID secrets yet; cards rendered, nothing posted"
    done = record(day)
    stamp = str(int(time.time()))
    name = f"{day}-{pre}" if pre else f"{day}-"
    feed_rel, story_rel = f"cards/{name}feed-{stamp}.jpg", f"cards/{name}story-{stamp}.jpg"
    push_files({feed_rel: (OUT / "feed.jpg").read_bytes(), story_rel: (OUT / "story.jpg").read_bytes(),
                f"cards/{name}caption.txt": cap.encode()}, f"Cards for {day} ({slot})")
    time.sleep(20)  # let raw.githubusercontent.com see the new files
    results, errors = dict(done), []
    if not done.get(pre + "feed"):
        try:
            results[pre + "feed"] = post(token, uid, RAW + feed_rel, cap)
        except Exception as err:
            errors.append(f"feed: {err}")
    if not done.get(pre + "story"):
        try:
            results[pre + "story"] = post(token, uid, RAW + story_rel, story=True)
        except Exception as err:
            errors.append(f"story: {err}")
    if pre + "facebook" in wanted(slot) and not done.get(pre + "facebook"):
        try:
            results[pre + "facebook"] = post_facebook(token, RAW + feed_rel, facebook_caption(cap))
        except Exception as err:
            errors.append(f"facebook: {err}")
    if results != done:
        results[pre + "at"] = now_pacific().isoformat(timespec="minutes")
        push_files({f"posted/{day}.json": (json.dumps(results, indent=1) + "\n").encode()},
                   f"Posted {day} ({slot})")
    if errors:
        raise RuntimeError(f"{slot}: " + "; ".join(errors))
    return (f"POSTED {day} {slot}: feed {results.get(pre + 'feed')}, Story {results.get(pre + 'story')}"
            + (f", Facebook {results.get(pre + 'facebook')}" if pre + "facebook" in wanted(slot) else ""))


def report(msg):
    print(msg)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(msg + "\n")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    dry = os.environ.get("DRY_RUN") == "yes"
    try:
        if step == "gate":
            hold = os.environ.get("HOLD_UNTIL", "")  # "8:30" Pacific
            until = None
            if hold:
                h, m = (int(x) for x in hold.split(":"))
                until = h * 60 + m
            go, slot, msg = gate(wait=os.environ.get("WAIT") == "yes",
                                 ignore_window=os.environ.get("IGNORE_WINDOW") == "yes",
                                 until=until)
            out = os.environ.get("GITHUB_OUTPUT")
            if out:
                with open(out, "a") as f:
                    f.write(f"go={'yes' if go or dry else 'no'}\n")
                    f.write(f"slot={slot or current_slot()}\n")
            report(msg)
        elif step == "render":
            render()
        elif step == "publish":
            report(publish(dry_run=dry))
        else:
            raise SystemExit("usage: social_post.py gate|render|publish")
    except Exception as err:  # report, never print the token
        report(f"ERROR: {type(err).__name__}: {err}")
        sys.exit(1)
