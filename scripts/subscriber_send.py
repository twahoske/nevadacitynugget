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
their contacts, which keeps later issues out of spam.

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


INK, GOLD = "#201c13", "#c99a34"
DRESSED_KEY = "border-top:5px solid " + INK


def dress(body):
    """Give the subscriber email the paper's bold look: thick rules, a bigger
    nameplate, a black plate button and stacked headlines. Works on the inline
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
    body = re.sub(
        r'(<a\b[^>]*?)style="color:#7e2a18;font-weight:bold"(>Read today)',
        r'\1style="display:inline-block;background:' + INK + ';color:#f0ead9;font-weight:bold;'
        'font-size:14px;letter-spacing:2px;text-transform:uppercase;text-decoration:none;'
        'padding:13px 22px;border:1px solid ' + GOLD + r'"\2', body, count=1)
    body = body.replace(
        "border-bottom:1px solid #9c927a;padding-bottom:4px",
        f"border-top:4px solid {INK};border-bottom:1px solid {INK};padding:7px 0 5px;text-align:center")
    start = body.find("</h2>")
    end = body.find("Also in today", start)
    if 0 <= start < end:
        first = [True]

        def head(m):
            size = "26px" if first[0] else "20px"
            first[0] = False
            title = m.group(1).rstrip()
            if title.endswith(".") and not title.endswith(".."):
                title = title[:-1]
            return (f'<p><b style="display:block;font-size:{size};line-height:1.12;'
                    f'margin:0 0 5px">{title}</b>')

        stories = re.sub(r"<p><b>([^<]{8,160})</b>\s*", head, body[start:end])
        body = body[:start] + stories + body[end:]
    body = body.replace(
        f"border:1px solid {INK};padding:10px 12px;margin:18px 0",
        f"border:3px double {INK};padding:12px 12px;margin:22px 0", 1)
    return body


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
    clean = dress(add_contacts_line(unwrap_links(body)))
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
