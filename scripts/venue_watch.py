"""Venue Watch: gather what local venues have announced, for the Tonight box.

Many Nevada City venues post their shows only on Instagram. For each venue in
venues/venues.json this reads:
  * its own calendar feed (iCal), when it has one: dated events, the best source;
  * its recent Instagram posts, through Meta's Business Discovery lookup, which
    returns the public posts and captions of business and creator accounts.
    Nobody logs in and nothing is scraped. It needs its own secret,
    VENUE_IG_TOKEN (a Facebook-login key with instagram_basic), kept apart from
    IG_ACCESS_TOKEN so the daily posts can never be broken by it, and
    IG_USER_ID, the Nugget's own Instagram account id.
It writes venue-posts.json: per venue, upcoming calendar events and the last
posts with captions. It does not decide what prints. The Morning run reads the
file and checks every date and time before anything goes in the paper.

Commands:
  collect   write out/venue-posts.json and a readable summary
  publish   push out/venue-posts.json to the venue-posts branch (not main)
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
BRANCH = "venue-posts"
GRAPH_VERSION = "v23.0"
PT = ZoneInfo("America/Los_Angeles")
UA = {"User-Agent": "Mozilla/5.0 (compatible; nevadacitynugget-venue-watch)"}
DAYS_AHEAD = 21
POSTS = 12


def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


# ------------------------------------------------------------------ iCal

def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text)


def ical_time(value, params):
    """A DTSTART value as an aware datetime in Pacific time (or a date)."""
    value = value.strip()
    if "VALUE=DATE" in params and len(value) == 8:
        return datetime.strptime(value, "%Y%m%d").replace(tzinfo=PT), True
    tz = PT
    m = re.search(r"TZID=([^;:]+)", params)
    if m:
        try:
            tz = ZoneInfo(m.group(1))
        except Exception:
            tz = PT
    if value.endswith("Z"):
        dt = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    else:
        dt = datetime.strptime(value[:15], "%Y%m%dT%H%M%S").replace(tzinfo=tz)
    return dt.astimezone(PT), False


def ical_text(v):
    return v.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\").strip()


def read_ical(url, now):
    events = []
    for block in unfold(fetch(url)).split("BEGIN:VEVENT")[1:]:
        block = block.split("END:VEVENT")[0]
        fields = {}
        for line in block.splitlines():
            if ":" not in line:
                continue
            head, value = line.split(":", 1)
            name, _, params = head.partition(";")
            fields.setdefault(name.upper(), (params, value))
        if "DTSTART" not in fields:
            continue
        try:
            start, all_day = ical_time(fields["DTSTART"][1], fields["DTSTART"][0])
        except ValueError:
            continue
        if not (now - timedelta(hours=6) <= start <= now + timedelta(days=DAYS_AHEAD)):
            continue
        end = None
        if "DTEND" in fields:
            try:
                end = ical_time(fields["DTEND"][1], fields["DTEND"][0])[0].isoformat()
            except ValueError:
                pass
        events.append({
            "title": ical_text(fields.get("SUMMARY", ("", ""))[1]),
            "start": start.isoformat(),
            "end": end,
            "all_day": all_day,
            "url": ical_text(fields.get("URL", ("", ""))[1]) or None,
            "cost": ical_text(fields.get("X-COST", ("", ""))[1]) or None,
            "description": ical_text(fields.get("DESCRIPTION", ("", ""))[1])[:600] or None,
        })
    events.sort(key=lambda e: e["start"])
    return events


# ------------------------------------------------------------- Instagram

def graph(token, path, params):
    params = dict(params, access_token=token)
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{path}?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")
        try:
            e = json.loads(detail)["error"]
            detail = f"{e.get('message')} (code {e.get('code')}, subcode {e.get('error_subcode')})"
        except Exception:
            pass
        raise RuntimeError(f"Meta said {err.code}: {detail}") from None


def read_instagram(token, uid, handle):
    fields = (f"business_discovery.username({handle})"
              f"{{username,name,website,media_count,"
              f"media.limit({POSTS}){{caption,timestamp,permalink,media_type}}}}")
    bd = graph(token, uid, {"fields": fields})["business_discovery"]
    posts = []
    for m in bd.get("media", {}).get("data", []):
        posts.append({
            "posted": datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(PT).isoformat(),
            "caption": m.get("caption") or "",
            "permalink": m.get("permalink"),
            "type": m.get("media_type"),
        })
    return {"account": bd.get("username"), "name": bd.get("name"), "website": bd.get("website"),
            "posts": posts}


# --------------------------------------------------------------- commands

def collect():
    now = datetime.now(PT)
    venues = json.loads((ROOT / "venues" / "venues.json").read_text())["venues"]
    token = os.environ.get("VENUE_IG_TOKEN", "").strip()
    uid = os.environ.get("IG_USER_ID", "").strip()
    ig_note = None
    if not token or not uid:
        ig_note = "no VENUE_IG_TOKEN secret yet; Instagram skipped"
    elif token.startswith("IG"):
        ig_note = ("the Nugget's key is an Instagram-login key; Meta's Business Discovery "
                   "lookup needs a Facebook-login key, so Instagram was skipped")
    result = {"generated": now.isoformat(), "days_ahead": DAYS_AHEAD, "instagram_note": ig_note,
              "venues": []}
    lines = [f"# Venue Watch, {now:%a %b %-d %Y %-I:%M %p} Pacific", ""]
    if ig_note:
        lines += [f"Instagram: {ig_note}.", ""]
    for v in venues:
        row = {k: v.get(k) for k in ("name", "address", "instagram", "ical", "page")}
        lines.append(f"## {v['name']}")
        if v.get("ical"):
            try:
                row["events"] = read_ical(v["ical"], now)
                lines.append(f"Calendar: {len(row['events'])} events in the next {DAYS_AHEAD} days")
                for e in row["events"][:8]:
                    lines.append(f"- {e['start'][:16].replace('T', ' ')}  {e['title']}")
            except Exception as err:
                row["events_error"] = str(err)[:300]
                lines.append(f"Calendar: could not read ({str(err)[:120]})")
        if v.get("instagram") and not ig_note:
            try:
                row["instagram_posts"] = read_instagram(token, uid, v["instagram"])
                posts = row["instagram_posts"]["posts"]
                lines.append(f"Instagram @{v['instagram']}: {len(posts)} recent posts")
                for p in posts[:4]:
                    cap = " ".join(p["caption"].split())[:140]
                    lines.append(f"- {p['posted'][:10]}  {cap}")
            except Exception as err:
                row["instagram_error"] = str(err)[:300]
                lines.append(f"Instagram @{v['instagram']}: could not read ({str(err)[:160]})")
            time.sleep(1)
        result["venues"].append(row)
        lines.append("")
    OUT.mkdir(exist_ok=True)
    (OUT / "venue-posts.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    summary = "\n".join(lines) + "\n"
    (OUT / "summary.md").write_text(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(summary)
    print(summary)


def git(*args, cwd=ROOT, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True,
                          text=True).stdout.strip()


def publish():
    """Put out/venue-posts.json on the venue-posts branch (never main)."""
    work = ROOT / ".venue-posts"
    git("fetch", "--depth=1", "origin", f"{BRANCH}:refs/remotes/origin/{BRANCH}", check=False)
    if subprocess.run(["git", "rev-parse", "--verify", f"origin/{BRANCH}"], cwd=ROOT,
                      capture_output=True).returncode == 0:
        git("worktree", "add", str(work), f"origin/{BRANCH}")
        git("checkout", "-B", BRANCH, cwd=work)
    else:
        git("worktree", "add", "--detach", str(work))
        git("checkout", "--orphan", BRANCH, cwd=work)
        git("rm", "-rf", "--quiet", ".", cwd=work)
        (work / "README.md").write_text(
            "What local venues have announced, gathered by .github/workflows/venue-watch.yml.\n"
            "Read by the Morning run. Not part of the website.\n")
    (work / "venue-posts.json").write_bytes((OUT / "venue-posts.json").read_bytes())
    git("add", "-A", cwd=work)
    if not git("status", "--porcelain", cwd=work):
        return
    git("-c", "user.name=github-actions[bot]",
        "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-m", "Venue Watch update", cwd=work)
    for attempt in range(4):
        if subprocess.run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=work).returncode == 0:
            return
        time.sleep(3 * (attempt + 1))
    raise RuntimeError("could not push to the venue-posts branch")


if __name__ == "__main__":
    {"collect": collect, "publish": publish}[sys.argv[1] if len(sys.argv) > 1 else "collect"]()
