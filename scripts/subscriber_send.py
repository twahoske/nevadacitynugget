#!/usr/bin/env python3
"""Send this morning's Nevada City Nugget to Buttondown subscribers.

The 6:25 AM Subscriber Send task mails the morning email to
drafts@mg.buttondown.email, which saves it as a Buttondown draft. This script
(run by .github/workflows/subscriber-send.yml) sends that draft to every
subscriber, once a day, only when all of these hold:

  1. it is between 5:45 and 9:00 AM Pacific (a manual run skips this check),
  2. no email with today's subject has been sent or queued yet,
  3. a draft whose subject is exactly "Nevada City Nugget · <Weekday, Month D, YYYY>" exists,
  4. the folio on https://nevadacitynugget.com/ shows today's date.

Before sending, it rewrites any https://www.google.com/url?q=... link in the
draft back to the real address. The Gmail connector hands the task its links
wrapped that way, and a newsletter whose every link points at a Google redirect
looks like phishing to spam filters (and readers get a "Redirect notice" page).
It also adds one line just above the sign-off asking readers to add news@ to
their contacts, which keeps later issues out of spam, and restyles the email
for easy reading (large dark type on white, a light button, underlined links).

Otherwise it changes nothing. Needs the repository secret BUTTONDOWN_API_KEY.
DRY_RUN=yes reports what it would do and sends nothing. WAIT=yes keeps checking
every 2 minutes until it sends, finds it already sent, or the window closes
(GitHub's own cron proved unreliable, so the morning edition's push starts a
waiting run). Standard library only.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

API = "https://api.buttondown.com/v1"
SITE = "https://nevadacitynugget.com/"
START, END = 5 * 60 + 45, 9 * 60  # Pacific minutes after midnight
LIVE = {"about_to_send", "scheduled", "in_flight", "sent", "partially_sent",
        "resending", "throttled", "paused"}
UA = {"User-Agent": "nevadacitynugget-subscriber-send"}


def today(now=None):
    now = now or datetime.now(ZoneInfo("America/Los_Angeles"))
    return now, f"{now:%A}, {now:%B} {now.day}, {now.year}"


def folio_date(html):
    m = re.search(r'class="folio"[^>]*>(.*?)</div>', html, re.S)
    if not m:
        return None
    bolds = re.findall(r"<b>(.*?)</b>", m.group(1), re.S)
    if not bolds:
        return None
    return " ".join(re.sub(r"<[^>]*>", "", bolds[-1]).split())


def bd(key, path, method="GET", body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Token " + key, "Content-Type": "application/json", **UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode()
    return json.loads(text) if text else {}


def describe(err):
    """Name an error, with Buttondown's own explanation when it gave one."""
    text = f"{type(err).__name__}: {err}"
    if isinstance(err, urllib.error.HTTPError):
        try:
            detail = err.read().decode("utf-8", "replace").strip()
        except Exception:
            detail = ""
        if detail:
            text += " | " + " ".join(detail.split())[:600]
    return text


GOOGLE_WRAP = re.compile(r"https?://(?:www\.)?google\.com/url\?[^\"'\s<>()]+")


def unwrap_links(body):
    """Replace Google redirect links with the address they point to."""
    def real(m):
        query = m.group(0).split("?", 1)[1].replace("&amp;", "&")
        target = (urllib.parse.parse_qs(query).get("q") or [""])[0]
        if not re.match(r"https?://", target):
            return m.group(0)
        return target.replace("&", "&amp;") if "&amp;" in m.group(0) else target
    return GOOGLE_WRAP.sub(real, body or "")


CONTACTS_KEY = "to your contacts"
CONTACTS_LINE = (
    '<p style="font-size:14px;text-align:center;margin:0 0 8px">'
    'Add <a href="mailto:news@nevadacitynugget.com">news@nevadacitynugget.com</a> '
    'to your contacts so the Nugget never lands in spam.</p>\n')


def add_contacts_line(body):
    """Put the add-us-to-your-contacts line just above the sign-off, once."""
    body = body or ""
    if CONTACTS_KEY in body:
        return body
    at = body.find("Automagically compiled each morning.")
    if at >= 0:
        start = body.rfind("<p", 0, at)
        if start >= 0:
            return body[:start] + CONTACTS_LINE + body[start:]
    return body + "\n" + CONTACTS_LINE


INK = "#201c13"
DRESSED_KEY = "border-top:5px solid " + INK


def dress(body):
    """Give the subscriber email the paper's bold look: thick rules, a bigger
    nameplate and stacked headlines (the button is drawn by legible()). Works on the inline
    styles the morning email is written with; anything it does not recognise
    is left exactly as it was."""
    body = body or ""
    if DRESSED_KEY in body:
        return body
    thick = f"border-top:5px solid {INK};border-bottom:5px solid {INK}"
    body = body.replace(
        f"border-top:3px double {INK};border-bottom:3px double {INK};text-align:center;padding:10px 0",
        thick + ";text-align:center;padding:12px 0 11px", 1)
    body = body.replace(
        "font-size:34px;font-weight:bold;margin:4px 0",
        "font-size:44px;font-weight:900;line-height:1;letter-spacing:-0.5px;margin:6px 0", 1)
    body = body.replace(
        "border-bottom:1px solid #9c927a;padding-bottom:4px",
        f"border-top:4px solid {INK};border-bottom:1px solid {INK};padding:7px 0 5px;text-align:center")
    start = body.find("</h2>")
    end = body.find("Also in today", start)
    if 0 <= start < end:
        first = [True]

        def head(m):
            size = "28px" if first[0] else "24px"
            first[0] = False
            title = m.group(1).rstrip()
            if title.endswith(".") and not title.endswith(".."):
                title = title[:-1]
            return (f'<p><b style="display:block;font-size:{size};line-height:1.25;'
                    f'margin:26px 0 6px">{title}</b>')

        stories = re.sub(r"<p><b>([^<]{8,160})</b>\s*", head, body[start:end])
        body = body[:start] + stories + body[end:]
    body = body.replace(
        f"border:1px solid {INK};padding:10px 12px;margin:18px 0",
        f"border:3px double {INK};padding:12px 12px;margin:22px 0", 1)
    return body


# --- Legibility (Todd, Dec 5 2026: "easily legible by anyone and especially
# older people"). Buttondown paints every link in the newsletter's tint
# (#7e2a18) over our inline colors, which turned the old black button's
# lettering into dark red on black (contrast 1.8:1). So: no dark panels behind
# links, link text wrapped in a span that carries its own color, big body
# type, generous leading, a light cream button with ink lettering (14:1), and
# everything underlined that is a link. All colors pass WCAG AAA (7:1+) on the
# white page; a light page with explicit colors is left alone by Apple Mail's
# dark mode, and survives Gmail's color inversion.
LEGIBLE_KEY = "<!-- nugget-legible -->"
TEXT, LINK, PAGE, PLATE = "#1a1712", "#7e2a18", "#ffffff", "#f6e9c3"
BODY_STYLE = (f"background:{PAGE};color:{TEXT};font-family:Georgia,'Times New Roman',serif;"
              "font-size:19px;line-height:1.65;-webkit-text-size-adjust:100%;text-align:left")


def _button(href):
    return (f'<a href="{href}" style="display:block;background:{PLATE};border:3px solid {INK};'
            f'border-radius:6px;padding:16px 14px;text-align:center;text-decoration:none;'
            f'color:{INK};font-size:22px;line-height:1.3;font-weight:bold">'
            f'<span style="color:{INK}">Read Today&#39;s Full Edition</span><br>'
            f'<span style="color:{INK};font-size:18px;font-weight:normal;text-decoration:underline">'
            f'nevadacitynugget.com</span></a>')


def _style_tag(tag, fix):
    m = re.search(r'style="([^"]*)"', tag)
    if not m:
        return tag
    return tag[:m.start(1)] + fix(m.group(1)) + tag[m.end(1):]


def _set(style, prop, value):
    """Set one CSS property in an inline style, replacing it if present."""
    if re.search(rf"(^|;)\s*{prop}\s*:", style):
        return re.sub(rf"((?:^|;)\s*{prop}\s*:)[^;]*", rf"\g<1>{value}", style, count=1)
    return (style.rstrip(";") + ";" if style.strip() else "") + f"{prop}:{value}"


def legible(body):
    """Make the subscriber email easy to read: large dark type on white,
    roomy lines, no tiny labels, underlined links and a light button."""
    body = body or ""
    if LEGIBLE_KEY in body:
        return body

    # The big button: whatever the morning email wrote, one light plate.
    body = re.sub(r'<a\b[^>]*?href="([^"]+)"[^>]*>\s*Read today[^<]*</a>',
                  lambda m: _button(m.group(1)), body, count=1, flags=re.I)

    # Paragraph and div styles: no tiny type, calmer letter-spacing, roomy
    # lines, bigger story headlines with space above them.
    def fix_block(style):
        style = re.sub(r"line-height:1\.(?:4|45|5)(?![0-9])", "line-height:1.65", style)
        style = style.replace("font-size:34px;font-weight:bold", "font-size:40px;font-weight:bold;line-height:1.1")
        if re.search(r"font-size:18px", style) and "font-weight:bold" in style \
                and "text-align:center" not in style:
            style = _set(style, "font-size", "24px")
            style = _set(style, "line-height", "1.25")
            style = _set(style, "margin", "28px 0 8px")
        style = re.sub(r"font-size:(?:[0-9]|1[0-5])px", "font-size:16px", style)
        style = re.sub(r"letter-spacing:[2-9]px", "letter-spacing:1px", style)
        style = style.replace("color:#9c927a", "color:" + TEXT)
        return style
    body = re.sub(r"<(?:p|div|b)\b[^>]*>", lambda m: _style_tag(m.group(0), fix_block), body)
    body = re.sub(r"border-bottom:1px solid #9c927a", "border-bottom:2px solid " + INK, body)

    # Links: keep their color by wrapping the words in a span that says it
    # (Buttondown's tint wins over the <a> itself), and underline them.
    def fix_link(m):
        tag, inner = m.group(1), m.group(2)
        if "display:block" in tag:  # the button, already done
            return m.group(0)
        cm = re.search(r"color:\s*(#[0-9a-fA-F]{3,6})", tag)
        color = cm.group(1) if cm else LINK
        if color.lower() in ("#9c927a", "#564e3b"):
            color = "#4a4232"  # 10:1 on white
        decor = "none" if "text-decoration:none" in tag else "underline"
        if 'style="' not in tag:
            tag = tag[:-1] + ' style="">'
        tag = _style_tag(tag, lambda s: _set(_set(s, "color", color), "text-decoration", decor))
        return f'{tag}<span style="color:{color};text-decoration:{decor}">{inner}</span></a>'
    body = re.sub(r"(<a\b[^>]*>)(.*?)</a>", fix_link, body, flags=re.S)

    return f'{LEGIBLE_KEY}\n<div style="{BODY_STYLE}">\n{body}\n</div>'


# --- Victorian Christmas (Todd, Dec 5 2026: "Let's make sure everyone sees
# it"). On each of the five Victorian Christmas days the subscriber email
# opens, right under the nameplate, with a framed banner: the guide's own
# share picture, today's hours and a big light button to the guide. Light
# panel, ink type, AAA colors, per the legibility rule above. Dates and hours
# are the Chamber's (nevadacitychamber.com, Victorian Christmas page, read
# Dec 1 and 4, 2026).
VC_KEY = "<!-- nugget-vc-day -->"
VC_GUIDE = "https://nevadacitynugget.com/victorian-christmas.html"
VC_DAYS = {  # date: (day number, weekday, hours, "Today"/"Tonight")
    "2026-12-06": (1, "Sunday, Dec. 6", "1:30 to 6 PM", "Today"),
    "2026-12-09": (2, "Wednesday, Dec. 9", "5 to 9 PM", "Tonight"),
    "2026-12-13": (3, "Sunday, Dec. 13", "1:30 to 6 PM", "Today"),
    "2026-12-16": (4, "Wednesday, Dec. 16", "5 to 9 PM", "Tonight"),
    "2026-12-20": (5, "Sunday, Dec. 20", "1:30 to 6 PM", "Today"),
}


def vc_banner(iso):
    n, day, hours, when = VC_DAYS[iso]
    last = " The last day this year." if n == 5 else ""
    stage = f"{VC_GUIDE}#stage-{iso[5:]}"
    return (
        f'{VC_KEY}\n<div style="border:3px double {INK};margin:22px 0 26px;padding:0 0 18px;'
        f'text-align:center;background:{PAGE}">'
        f'<a href="{VC_GUIDE}" style="display:block;text-decoration:none">'
        f'<img src="https://nevadacitynugget.com/victorian-christmas-og.png" width="600" '
        f'alt="Victorian Christmas 2026: the Nevada City Nugget&#39;s guide" '
        f'style="display:block;width:100%;max-width:600px;height:auto;border:0"></a>'
        f'<p style="margin:16px 12px 0;font-size:16px;letter-spacing:1px;text-transform:uppercase;'
        f'font-weight:bold;color:{LINK}">Victorian Christmas · Day {n} of 5</p>'
        f'<p style="margin:6px 12px 0;font-size:34px;line-height:1.1;font-weight:bold;color:{TEXT}">'
        f'{when} on Broad Street</p>'
        f'<p style="margin:8px 12px 0;font-size:21px;font-weight:bold;color:{TEXT}">{day} · {hours}</p>'
        f'<p style="margin:12px 16px 16px;font-size:19px;line-height:1.55;color:{TEXT};text-align:left">'
        f'Shuttles and fares, the $12 parking lots, restrooms, the map, and who is on '
        f'stage where, all in one place.{last} '
        f'<a href="{stage}" style="color:{LINK};text-decoration:underline">'
        f'<span style="color:{LINK};text-decoration:underline">Today&#39;s stage schedule</span></a></p>'
        f'<div style="margin:0 16px">'
        f'<a href="{VC_GUIDE}" style="display:block;background:{PLATE};border:3px solid {INK};'
        f'border-radius:6px;padding:16px 14px;text-align:center;text-decoration:none;'
        f'color:{INK};font-size:22px;line-height:1.3;font-weight:bold">'
        f'<span style="color:{INK}">Open the Victorian Christmas Guide</span><br>'
        f'<span style="color:{INK};font-size:17px;font-weight:normal;text-decoration:underline">'
        f'nevadacitynugget.com/victorian-christmas</span></a></div></div>\n')


def add_vc_banner(body, iso):
    """On a Victorian Christmas day, put the guide banner just under the
    nameplate (before the full-edition button). Other days: unchanged."""
    body = body or ""
    if iso not in VC_DAYS or VC_KEY in body:
        return body
    banner = vc_banner(iso)
    for mark in ("Read Today&#39;s Full Edition", "Read today", "Top Stories"):
        at = body.find(mark)
        if at >= 0:
            start = body.rfind("<p", 0, at)
            if start >= 0:
                return body[:start] + banner + body[start:]
    return banner + body


def site_folio():
    url = SITE + "?send-check=" + str(int(time.time()))
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", **UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return folio_date(r.read().decode("utf-8", "replace"))


def run(key, now=None, ignore_window=False, dry_run=False, api=bd, folio=site_folio):
    now, date = today(now)
    minutes = now.hour * 60 + now.minute
    if not ignore_window and not (START <= minutes <= END):
        return f"outside the 5:45-9:00 AM window ({now:%H:%M} Pacific); nothing to do"
    if not key:
        return "no BUTTONDOWN_API_KEY secret; nothing sent"
    subject = "Nevada City Nugget · " + date
    q = urllib.parse.urlencode({"ordering": "-creation_date", "excluded_fields": "body"})
    emails = api(key, "/emails?" + q).get("results", [])
    same = [e for e in emails if (e.get("subject") or "").strip() == subject]
    done = next((e for e in same if e.get("status") in LIVE), None)
    if done:
        return f'already {done["status"]}: "{subject}"; nothing sent'
    draft = next((e for e in same if e.get("status") == "draft"), None)
    if not draft:
        return f'no draft titled "{subject}" yet; will look again'
    shown = folio()
    if shown != date:
        return f'site folio shows "{shown}", not "{date}"; draft left alone, will look again'
    body = api(key, f'/emails/{draft["id"]}').get("body") or ""
    clean = add_vc_banner(legible(dress(add_contacts_line(unwrap_links(body)))), now.strftime("%Y-%m-%d"))
    fixed = len(GOOGLE_WRAP.findall(body))
    if dry_run:
        return f'DRY RUN: would unwrap {fixed} Google links and send draft {draft["id"]} "{subject}"'
    if clean != body:
        api(key, f'/emails/{draft["id"]}', "PATCH", {"body": clean})
    api(key, f'/emails/{draft["id"]}', "PATCH", {"status": "about_to_send"})
    return f'SENT: queued draft {draft["id"]} "{subject}" to subscribers ({fixed} Google links unwrapped)'


def run_waiting(key, dry_run=False, pause=120, **kw):
    while True:
        try:
            msg = run(key, dry_run=dry_run, **kw)
        except urllib.error.HTTPError as err:
            if 400 <= err.code < 500 and err.code != 429:
                # Buttondown refused the request itself; retrying the same
                # thing for hours will not help. Stop and fail the run so
                # GitHub flags it (and emails the repository owner).
                msg = f"FAILED: Buttondown said no: {describe(err)}"
            else:
                msg = f"error {describe(err)}; will look again"
        except Exception as err:  # a network blip should not end the wait
            msg = f"error {describe(err)}; will look again"
        print(msg, flush=True)
        if "will look again" not in msg:
            return msg
        now, _ = today()
        if now.hour * 60 + now.minute + pause / 60 > END:
            return msg + " (window closed)"
        time.sleep(pause)


if __name__ == "__main__":
    try:
        key = os.environ.get("BUTTONDOWN_API_KEY", "")
        dry = os.environ.get("DRY_RUN") == "yes"
        if os.environ.get("WAIT") == "yes":
            msg = run_waiting(key, dry_run=dry)
        else:
            msg = run(key, ignore_window=os.environ.get("IGNORE_WINDOW") == "yes", dry_run=dry)
    except Exception as err:  # report, never print the key
        print(f"ERROR: {describe(err)}")
        sys.exit(1)
    print(msg)
    failed = msg.startswith("FAILED") or msg.startswith("error ")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(msg + "\n")
    if failed:
        sys.exit(1)
