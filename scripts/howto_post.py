#!/usr/bin/env python3
"""How to Use The Nugget videos on Instagram (Reels) and the Facebook Page.

One video each Monday and Thursday at 12:30 PM Pacific, in the order of
social/howto/queue.json (Todd OK'd the plan Dec 23 2026). The videos are the ones on
howto.html (/howto/no-N.mp4), which Meta fetches from the live site. A missed day does
not double up: the next video simply waits for the next posting day.

Records live on the social-cards branch: posted/howto-N.json holds the finished post
ids, posted/howto-day-YYYY-MM-DD.json the video that took the day. A part is marked
"trying" before it is sent, so a run that dies half way never posts it twice; clear
that mark by hand if a check of the page shows it did not go out.

usage: howto_post.py gate|publish|list      DRY_RUN=yes posts nothing
"""
import json
import os
import sys
import time
import urllib.request

import social_post as sp

QUEUE = sp.ROOT / "social" / "howto" / "queue.json"
SITE = "https://nevadacitynugget.com/howto/"
WINDOW = (12 * 60 + 30, 14 * 60 + 45)  # Pacific; the 3 PM posts come after


def wanted():
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    return ["reel"] + ([] if token.startswith("IG") or not token else ["facebook"])


def save(name, rec, message):
    sp.push_files({f"posted/{name}.json": (json.dumps(rec, indent=1) + "\n").encode()}, message)


def choose(now, q, record=sp.record):
    """(video or None, message) for this moment."""
    day, mins = now.strftime("%Y-%m-%d"), now.hour * 60 + now.minute
    if not q["start"] <= day <= q["end"] or now.weekday() not in q["weekdays"]:
        return None, f"{day} is not a How-To day"
    if not WINDOW[0] <= mins <= WINDOW[1]:
        return None, f"outside the How-To window ({now:%H:%M} Pacific)"
    took = record(f"howto-day-{day}").get("n")
    for v in q["videos"]:
        if took and v["n"] != took:
            continue
        rec = record(f"howto-{v['n']}")
        # A new day takes only a video nothing has gone out for, so a part Meta keeps
        # refusing (say, video on the Facebook Page) can't hold the series on one video.
        started = any(rec.get(k) or rec.get(k + "_trying") for k in wanted())
        if (took or not started) and any(not rec.get(k) and not rec.get(k + "_trying") for k in wanted()):
            return v, f"No. {v['n']}, {v['title']}"
    return None, "today's video is done" if took else "every How-To video has been posted"


def wait_ready(token, cid):
    for _ in range(60):  # Instagram fetches and converts the video
        got = sp.graph(token, cid, {"fields": "status_code,status"})
        if got.get("status_code") == "FINISHED":
            return
        if got.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not prepare the video ({got.get('status')})")
        time.sleep(10)
    raise RuntimeError("Instagram was still preparing the video after 10 minutes")


def post(v, now):
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    uid = os.environ.get("IG_USER_ID", "") or ("me" if token.startswith("IG") else "")
    if not token or not uid:
        return "no IG_ACCESS_TOKEN / IG_USER_ID secrets; nothing posted"
    n, name = v["n"], f"howto-{v['n']}"
    url, cap = f"{SITE}no-{n}.mp4", f"How to Use The Nugget, No. {n}: {v['title']}\n\n{v['caption']}"
    req = urllib.request.Request(url, method="HEAD", headers=sp.UA)
    with urllib.request.urlopen(req, timeout=60) as r:  # raises if the page is not up yet
        if "video" not in r.headers.get("Content-Type", ""):
            raise RuntimeError(f"{url} is not a video")
    save(f"howto-day-{now:%Y-%m-%d}", {"n": n}, f"How-To day: No. {n}")
    rec, errors = dict(sp.record(name)), []

    def reel():
        cid = sp.graph(token, f"{uid}/media", {"media_type": "REELS", "video_url": url, "caption": cap,
                                               "share_to_feed": "true", "thumb_offset": "1500"}, "POST")["id"]
        wait_ready(token, cid)
        mark("reel")
        for attempt in range(6):
            try:
                return sp.graph(token, f"{uid}/media_publish", {"creation_id": cid}, "POST")["id"]
            except RuntimeError as err:  # 2207027: ready, but not quite available yet
                if "2207027" not in str(err) or attempt == 5:
                    raise
                time.sleep(10)

    def facebook():
        page = sp.graph(token, "me", {"fields": "id"})["id"]
        text = cap.replace("nevadacitynugget.com", "https://nevadacitynugget.com")
        mark("facebook")
        return sp.graph(token, f"{page}/videos", {"file_url": url, "title": f"How to Use The Nugget: {v['title']}",
                                                  "description": text}, "POST")["id"]

    def mark(k):
        rec[k + "_trying"] = now.isoformat(timespec="minutes")
        save(name, rec, f"How-To No. {n}: sending {k}")

    for k, send in (("reel", reel), ("facebook", facebook)):
        if k not in wanted() or rec.get(k) or rec.get(k + "_trying"):
            continue
        try:
            rec[k] = send()
        except RuntimeError as err:
            errors.append(f"{k}: {err}")
            if not str(err).startswith("Meta said 4"):
                continue  # unclear whether it went out: keep the mark
        rec.pop(k + "_trying", None)
        save(name, rec, f"How-To No. {n}: {k} {'posted' if rec.get(k) else 'refused'}")
    if errors:
        raise RuntimeError("; ".join(errors))
    return f"POSTED How-To No. {n}: " + ", ".join(f"{k} {rec.get(k)}" for k in wanted())


def main():
    step, q, now = (sys.argv[1:] or [""])[0], json.loads(QUEUE.read_text(encoding="utf-8")), sp.now_pacific()
    if step == "list":
        for v in q["videos"]:
            print(v["n"], "|", v["title"], "|", json.dumps(sp.record(f"howto-{v['n']}")))
    elif step in ("gate", "publish"):
        v, msg = choose(now, q)
        if step == "publish" and v:
            msg = f"DRY RUN: would post {msg}" if os.environ.get("DRY_RUN") == "yes" else post(v, now)
        sp.report(msg)
        if step == "gate" and os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"go={'yes' if v else 'no'}\n")
    else:
        raise SystemExit("usage: howto_post.py gate|publish|list")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:  # report, never print the token
        sp.report(f"ERROR: {type(err).__name__}: {err}")
        sys.exit(1)
