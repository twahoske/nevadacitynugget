#!/usr/bin/env python3
"""Write figures/subscribers.json: how many readers are On the Rolls (email subscribers).

Run once a day by .github/workflows/subscriber-figures.yml. Reads the subscriber list
from Buttondown (repository secret BUTTONDOWN_API_KEY) and keeps ONLY counts:
how many are subscribed now, how many joined and left each month, and a daily
snapshot of the totals. No address, name or ID ever leaves this script.

"Joined" comes from each subscriber's sign-up date. "Left" comes from the
unsubscribe date Buttondown keeps, when it gives one; otherwise from the drop in
the daily snapshots. The stats page (stats.html) reads the file. Standard library only.
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

API = "https://api.buttondown.com/v1"
OUT = os.path.join(os.path.dirname(__file__), "..", "figures", "subscribers.json")
UA = {"User-Agent": "nevadacitynugget-subscriber-figures"}
ACTIVE = {"regular", "premium", "gifted", "churning", "past_due", "paused", "trialed"}
GONE = {"unsubscribed", "removed"}


def fetch_all(key, query):
    url = API + "/subscribers?" + urllib.parse.urlencode(query)
    rows = []
    while url:
        req = urllib.request.Request(url, headers={"Authorization": "Token " + key, **UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = json.load(r)
        rows += page.get("results", [])
        url = page.get("next")
    return rows


def kind(row):
    return row.get("type") or row.get("subscriber_type") or ""


def month(stamp, tz):
    if not stamp:
        return None
    d = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return d.astimezone(tz).strftime("%Y-%m")


def main():
    key = os.environ.get("BUTTONDOWN_API_KEY", "")
    if not key:
        print("no BUTTONDOWN_API_KEY secret; nothing written")
        return 0
    tz = ZoneInfo("America/Los_Angeles")
    now = datetime.now(tz)
    seen = {}
    for query in ({}, {"type": "unsubscribed"}):
        try:
            for row in fetch_all(key, query):
                seen[row.get("id")] = (kind(row), row.get("creation_date"),
                                       row.get("unsubscription_date"))
        except urllib.error.HTTPError as err:
            if query:  # the extra filter is a nice-to-have; the plain list is not
                print(f"note: {query} gave HTTP {err.code}; going on without it")
            else:
                raise
    rows = list(seen.values())
    del seen

    active = sum(1 for k, _, _ in rows if k in ACTIVE)
    gone = sum(1 for k, _, _ in rows if k in GONE)
    joined = Counter(month(c, tz) for k, c, _ in rows if k in ACTIVE | GONE)
    left_dated = Counter(month(u, tz) for k, _, u in rows if k in GONE and u)
    dated = gone > 0 and sum(left_dated.values()) == gone

    try:
        with open(OUT) as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    day = now.strftime("%Y-%m-%d")
    snaps = [s for s in old.get("days", []) if s.get("day") != day]
    snaps.append({"day": day, "active": active, "left": gone})
    snaps = sorted(snaps, key=lambda s: s["day"])[-800:]

    # Left per month from snapshots when Buttondown gives no unsubscribe dates.
    left_snap = Counter()
    for a, b in zip(snaps, snaps[1:]):
        left_snap[b["day"][:7]] += max(0, b["left"] - a["left"])

    months = sorted(m for m in joined if m) or [day[:7]]
    first = months[0]
    allm, y, mo = [], int(first[:4]), int(first[5:])
    while f"{y:04d}-{mo:02d}" <= day[:7]:
        allm.append(f"{y:04d}-{mo:02d}")
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)

    def snap_start(m):  # last snapshot before the month began, if the snapshots reach back that far
        before = [x for x in snaps if x["day"] < m + "-01"]
        return before[-1]["active"] if before else None

    out_months, running = [], 0
    for m in allm:
        lft = left_dated[m] if dated else (left_snap[m] if snaps[0]["day"][:7] < m else None)
        start = running if dated else snap_start(m)
        running += joined[m] - left_dated[m]
        out_months.append({"month": m, "joined": joined[m], "left": lft, "start": start})

    data = {
        "updated": now.isoformat(timespec="minutes"),
        "active": active,
        "leftDates": "buttondown" if dated else "snapshots since " + snaps[0]["day"],
        "months": list(reversed(out_months)),
        "days": snaps,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    print(f"{active} on the rolls; {gone} unsubscribed; months {allm[0]}..{allm[-1]}; left dates: {data['leftDates']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
