#!/usr/bin/env python3
"""The Weather Desk: Nevada City weather set fresh every hour (Todd, Dec 24 2026).

Run by .github/workflows/hourly-weather.yml once an hour, day and night.
Reads the National Weather Service's own forecast for Nevada City (api.weather.gov, public domain)
and writes, under weather/:
  index.html    the Hour by Hour page: right now, the next 24 hours, the week ahead, any warnings
  card.svg, card-phone.svg   the front-page card, wide and stacked for phones
  hourly.json   the same numbers as data
  history.json  a rolling 60-day log: each day's observed high, low and measured precipitation at the
                nearest reporting station, and the Weather Service's forecast for that day as it
                stood at 5 AM (for the forecast scorecard)
No scripts on the page, nothing invented: every number is the Weather Service's. If the Weather Service
does not answer, the page is redrawn from the last good data with a plain note saying how old it is.
"""
import datetime as dt
import html
import json
import math
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

import wx_art

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "weather"
PT = ZoneInfo("America/Los_Angeles")
LAT, LON = 39.2616, -121.0161          # Broad Street, Nevada City
API = "https://api.weather.gov"
UA = "hourly-weather-page/1.0"
HOME_ELEV_M = 760                      # Broad Street, about 2,500 feet
POINT_PAGE = f"https://forecast.weather.gov/MapClick.php?lat={LAT}&lon={LON}"
OFFICE_PAGE = "https://www.weather.gov/sto/"
HOURS = 24
KEEP_DAYS = 60


# ——— fetching ———

def get(path, tries=3):
    url = path if path.startswith("http") else API + path
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/geo+json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url}: {last}")


def iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def c_to_f(c):
    return None if c is None else c * 9 / 5 + 32


def mm_to_in(mm):
    return None if mm is None else mm / 25.4


def kmh_to_mph(k):
    return None if k is None else k / 1.609344


def duration_hours(d):
    """ISO 8601 duration like PT6H or P1DT3H -> hours."""
    d = d.upper()
    days = hours = 0
    if d.startswith("P"):
        d = d[1:]
    if "T" in d:
        dpart, tpart = d.split("T", 1)
    else:
        dpart, tpart = d, ""
    if dpart.endswith("D"):
        days = int(dpart[:-1] or 0)
    num = ""
    for ch in tpart:
        if ch.isdigit():
            num += ch
        elif ch == "H":
            hours += int(num or 0)
            num = ""
        else:
            num = ""
    return days * 24 + hours


def per_hour(layer, factor=1.0):
    """Spread a gridpoint layer's values (each over a span of hours) evenly into {utc hour: amount}."""
    out = {}
    for v in (layer or {}).get("values", []):
        if v.get("value") is None:
            continue
        start, dur = v["validTime"].split("/")
        n = max(1, duration_hours(dur))
        t0 = iso(start)
        for h in range(n):
            out[t0 + dt.timedelta(hours=h)] = out.get(t0 + dt.timedelta(hours=h), 0) + v["value"] * factor / n
    return out


def blocks(layer, now, factor=1 / 25.4):
    """The Weather Service gives amounts for spans of hours (often six), not for single hours.
    Keep its spans, so no single hour is shown an amount it was never given."""
    out = []
    for v in (layer or {}).get("values", []):
        if v.get("value") is None:
            continue
        start, dur = v["validTime"].split("/")
        t0 = iso(start)
        t1 = t0 + dt.timedelta(hours=max(1, duration_hours(dur)))
        if t1 > now:
            out.append({"t": t0.isoformat(), "end": t1.isoformat(), "in": round(v["value"] * factor, 3)})
    return out


def num(x):
    if isinstance(x, dict):
        return x.get("value")
    return x


def collect(now):
    pt = get(f"/points/{LAT},{LON}")["properties"]
    hourly = get(pt["forecastHourly"])["properties"]
    daily = get(pt["forecast"])["properties"]
    grid = {}
    try:
        grid = get(pt["forecastGridData"])["properties"]
    except RuntimeError as e:
        print("grid data unavailable:", e)
    alerts, alerts_ok = [], True
    try:
        alerts = get(f"/alerts/active?point={LAT},{LON}").get("features", [])
    except RuntimeError as e:
        alerts_ok = False
        print("alerts unavailable:", e)

    rain = per_hour(grid.get("quantitativePrecipitation"), 1 / 25.4)   # mm -> in
    snow = per_hour(grid.get("snowfallAmount"), 1 / 25.4)

    hours = []
    for p in hourly.get("periods", []):
        t = iso(p["startTime"])
        if t + dt.timedelta(hours=1) <= now:
            continue
        tu = t.astimezone(dt.timezone.utc)
        wind = (p.get("windSpeed") or "").replace(" mph", "")
        hours.append({
            "t": t.isoformat(),
            "temp": p.get("temperature"),
            "pop": num(p.get("probabilityOfPrecipitation")) or 0,
            "rh": num(p.get("relativeHumidity")),
            "wind": wind, "dir": p.get("windDirection") or "",
            "short": p.get("shortForecast") or "",
            "kind": wx_art.kind_from_icon(p.get("icon"), p.get("shortForecast")),
            "night": not p.get("isDaytime", True),
            "rain_in": round(rain.get(tu, 0), 3),
            "snow_in": round(snow.get(tu, 0), 2),
        })
    if not hours:
        raise RuntimeError("hourly forecast came back empty")

    days = []
    for p in daily.get("periods", [])[:14]:
        days.append({
            "name": p.get("name"), "t": p.get("startTime"), "day": p.get("isDaytime", True),
            "temp": p.get("temperature"), "pop": num(p.get("probabilityOfPrecipitation")) or 0,
            "short": p.get("shortForecast") or "", "detail": p.get("detailedForecast") or "",
            "kind": wx_art.kind_from_icon(p.get("icon"), p.get("shortForecast")),
        })

    obs, obs_list = None, []
    try:
        stations = get(pt["observationStations"]).get("features", [])[:8]
        start = (now.astimezone(PT).replace(hour=0, minute=0, second=0, microsecond=0)
                 - dt.timedelta(days=1)).astimezone(dt.timezone.utc)
        for st in stations:
            sid = st["properties"]["stationIdentifier"]
            if not nearby(st):
                continue
            feats = get(f"/stations/{sid}/observations?start={start.strftime('%Y-%m-%dT%H:%M:%SZ')}&limit=500").get("features", [])
            rows = [f["properties"] for f in feats]
            fresh = [r for r in rows if r.get("timestamp") and now - iso(r["timestamp"]) < dt.timedelta(hours=2)
                     and num(r.get("temperature")) is not None]
            if fresh:
                sky, from_forecast = sky_words(max(fresh, key=lambda r: r["timestamp"]).get("textDescription"),
                                               grid.get("skyCover"), now)
                obs_list = rows
                r = max(fresh, key=lambda r: r["timestamp"])
                obs = {
                    "station": sid, "where": st["properties"].get("name") or sid,
                    "t": iso(r["timestamp"]).isoformat(),
                    "temp": round(c_to_f(num(r["temperature"]))),
                    "text": sky, "sky_from_forecast": from_forecast, "sensor": r.get("textDescription") or "",
                    "wind": None if kmh_to_mph(num(r.get("windSpeed"))) is None else round(kmh_to_mph(num(r.get("windSpeed")))),
                    "gust": None if kmh_to_mph(num(r.get("windGust"))) is None else round(kmh_to_mph(num(r.get("windGust")))),
                    "dir": compass(num(r.get("windDirection"))),
                    "rh": None if num(r.get("relativeHumidity")) is None else round(num(r.get("relativeHumidity"))),
                }
                break
    except RuntimeError as e:
        print("observations unavailable:", e)

    warn = []
    for f in alerts:
        a = f.get("properties", {})
        if a.get("status") != "Actual" or a.get("messageType") == "Cancel":
            continue
        what = ""
        desc = a.get("description") or ""
        for para in desc.split("\n\n"):
            para = " ".join(para.split())
            if para.startswith("* WHAT..."):
                what = para[len("* WHAT..."):].strip()
                break
        if not what:
            what = " ".join(desc.split())[:300]
        warn.append({"event": a.get("event") or "Weather alert", "severity": a.get("severity") or "",
                     "ends": a.get("ends") or a.get("expires"), "onset": a.get("onset") or a.get("effective"),
                     "what": what, "sender": a.get("senderName") or "National Weather Service"})
    order = {"Extreme": 0, "Severe": 1, "Moderate": 2, "Minor": 3}
    warn.sort(key=lambda w: (order.get(w["severity"], 4), w["event"]))

    return {
        "generated": now.isoformat(), "ok": now.isoformat(),
        "office": pt.get("gridId"), "grid": f'{pt.get("gridId")} {pt.get("gridX")},{pt.get("gridY")}',
        "updated": hourly.get("updateTime") or hourly.get("updated"),
        "now": obs, "hours": hours, "days": days, "alerts": warn, "alerts_ok": alerts_ok, "amounts_ok": bool(rain),
        "rain_spans": blocks(grid.get("quantitativePrecipitation"), now), "snow_spans": blocks(grid.get("snowfallAmount"), now),
    }, obs_list, rain, snow


def nearby(st):
    """Only a station close to town and near its elevation can speak for Nevada City."""
    lon, lat = (st.get("geometry") or {}).get("coordinates", (0, 0))[:2]
    km = math.hypot((lat - LAT) * 111.2, (lon - LON) * 111.2 * math.cos(math.radians(LAT)))
    elev = num(st["properties"].get("elevation"))
    return km <= 15 and (elev is None or abs(elev - HOME_ELEV_M) <= 300)


# Sky words by share of sky covered, the Weather Service's own eighths.
SKY = [(12.5, "Clear"), (37.5, "Mostly Clear"), (62.5, "Partly Cloudy"), (87.5, "Mostly Cloudy"), (101, "Cloudy")]
SKY_RANK = {"clear": 0, "fair": 0, "sunny": 0, "mostly clear": 1, "mostly sunny": 1, "a few clouds": 1,
            "partly cloudy": 2, "partly sunny": 2, "mostly cloudy": 3, "cloudy": 4, "overcast": 4}


def sky_words(station_text, layer, now):
    """What to call the sky. The airport's sensor looks straight up and misses high cloud, so its "Clear"
    can be wrong; take whichever is cloudier, the sensor or the Weather Service's cloud cover for this
    hour. Rain, snow, fog and the like, which the sensor does see, stand as reported.
    Returns (words, True when the forecast supplied them)."""
    said = (station_text or "").strip()
    rank = SKY_RANK.get(said.lower())
    if said and rank is None:
        return said, False
    for v in (layer or {}).get("values", []):
        start, dur = v["validTime"].split("/")
        t0 = iso(start)
        if v.get("value") is not None and t0 <= now < t0 + dt.timedelta(hours=max(1, duration_hours(dur))):
            words = next(w for top, w in SKY if v["value"] <= top)
            if rank is None or SKY_RANK[words.lower()] > rank:
                return words, True
            break
    return said, False


def compass(deg):
    if deg is None:
        return ""
    names = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return names[int((deg % 360) / 22.5 + .5) % 16]


# ——— the forecast log (for the scorecard) ———

def update_history(data, obs_list, rain, snow, now):
    path = OUT / "history.json"
    try:
        hist = json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        hist = {}
    hist.setdefault("_about", "Rolling log kept by scripts/hourly_weather.py. obs_*: observed at the station "
                    "named, from midnight to midnight Pacific (obs_n readings). fc_*: the National Weather "
                    "Service forecast for that day as it stood at fc_set (first hourly run after 5 AM Pacific). "
                    "Temperatures in F, precipitation in inches. Precipitation is null when the station did not report it.")
    days = hist.setdefault("days", {})
    local = now.astimezone(PT)
    today = local.date()
    # observed: today so far and yesterday in full
    by_day = {}
    for r in obs_list:
        if not r.get("timestamp"):
            continue
        d = iso(r["timestamp"]).astimezone(PT).date()
        by_day.setdefault(d, []).append(r)
    for d, rows in by_day.items():
        if d not in (today, today - dt.timedelta(days=1)):
            continue
        temps = [c_to_f(num(r.get("temperature"))) for r in rows if num(r.get("temperature")) is not None]
        pcp = [num(r.get("precipitationLastHour")) for r in rows]
        # one reading per hour carries the hourly total (the routine report near :53)
        hourly_pcp = {}
        for r, p in zip(rows, pcp):
            if p is None:
                continue
            t = iso(r["timestamp"]).astimezone(PT)
            key = (t + dt.timedelta(minutes=10)).replace(minute=0, second=0, microsecond=0)
            hourly_pcp[key] = max(hourly_pcp.get(key, 0), p)
        e = days.setdefault(d.isoformat(), {})
        if temps:
            e["obs_hi"], e["obs_lo"] = round(max(temps)), round(min(temps))
        e["obs_precip_in"] = round(sum(hourly_pcp.values()) / 25.4, 2) if hourly_pcp else None
        e["obs_n"] = len(rows)
        e["obs_station"] = data["now"]["station"] if data.get("now") else None
        e["obs_final"] = d < today
    # forecast as it stood at 5 AM
    e = days.setdefault(today.isoformat(), {})
    if 5 <= local.hour < 9 and "fc_set" not in e:
        hi = lo = None
        for p in data["days"]:
            pd = iso(p["t"]).astimezone(PT).date()
            if pd == today and p["day"] and hi is None:
                hi = p["temp"]
            if pd == today and not p["day"] and lo is None:
                lo = p["temp"]
        tom = [h for h in data["hours"] if iso(h["t"]).astimezone(PT).date() == today]
        e["fc_set"] = local.strftime("%Y-%m-%dT%H:%M")
        e["fc_hi"], e["fc_lo_tonight"] = hi, lo
        e["fc_pop_max"] = max((h["pop"] for h in tom), default=None)
        day_hours = [k for k in rain if k.astimezone(PT).date() == today]
        e["fc_rain_in"] = round(sum(rain[k] for k in day_hours), 2) if day_hours else None
        snow_hours = [k for k in snow if k.astimezone(PT).date() == today]
        e["fc_snow_in"] = round(sum(snow[k] for k in snow_hours), 1) if snow_hours else None
    keep = sorted(days)[-KEEP_DAYS:]
    hist["days"] = {k: days[k] for k in keep}
    return hist


# ——— formatting ———

def esc(s):
    return html.escape(str(s), quote=True)


def hlabel(t):
    h = t.hour
    if h == 0:
        return "Midnight"
    if h == 12:
        return "Noon"
    return f"{h % 12} {'AM' if h < 12 else 'PM'}"


def clock(t):
    s = t.strftime("%I:%M %p").lstrip("0")
    return s.replace(":00 ", " ")


def when(t, now):
    """'10 AM Sunday', or '4 PM today' / 'tomorrow'."""
    lt, ln = t.astimezone(PT), now.astimezone(PT)
    if lt.date() == ln.date():
        day = "tonight" if lt.hour >= 18 else "today"
    elif lt.date() == ln.date() + dt.timedelta(days=1):
        day = "tomorrow"
    else:
        day = lt.strftime("%A")
    return f"{clock(lt)} {day}"


def inches(x, unit="in"):
    if x is None:
        return "?"
    if x == 0:
        return f"0 {unit}"
    if x < .01:
        return f"a trace"
    return f"{x:.2f} {unit}" if x < 1 else f"{x:.1f} {unit}"


def snow_inches(x):
    if not x or x < .1:
        return "none"
    if x < .5:
        return "under half an inch"
    return f"{round(x)} in" if x >= 1.5 else "about an inch"


def svg_glyph(kind, night, face, cls="", size=None, label=None):
    attrs = f' width="{size}" height="{size}"' if size else ""
    a11y = f' role="img" aria-label="{esc(label)}"' if label else ' aria-hidden="true"'
    return (f'<svg class="wi {cls}" viewBox="0 0 100 100"{attrs}{a11y} focusable="false">'
            f'{wx_art.glyph(kind, night, face)}</svg>')


# ——— the page ———

PAGE_CSS = """
:root{--paper:#f0ead9;--ink:#201c13;--ink-soft:#5f5743;--ink-mid:#564e3b;--rule:#9c927a;--rule-soft:#c9c0a8;--panel:#e7e0cb;--red:#7e2a18;
--gold:#c8962e;--moon:#e3cf8f;--rain:#3f6079;--cloud:#faf6ea;--cloud2:#e2dac4;--storm:#8a8270;--slab:#201c13;--slab-ink:#f3ecd9;
--display:"Besley","Georgia",serif;--body:"Source Serif 4","Georgia",serif}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--paper:#17150f;--ink:#e6dfcc;--ink-soft:#a79d85;--ink-mid:#bdb299;--rule:#5d5440;--rule-soft:#3a362a;--panel:#201d14;--red:#d08a6a;
--gold:#d9ab4a;--moon:#e6d49b;--rain:#8fb0c8;--cloud:#2c281d;--cloud2:#3a3426;--storm:#5c5545;--slab:#0b0a07;--slab-ink:#efe7d2;color-scheme:dark}}
:root[data-theme="dark"]{--paper:#17150f;--ink:#e6dfcc;--ink-soft:#a79d85;--ink-mid:#bdb299;--rule:#5d5440;--rule-soft:#3a362a;--panel:#201d14;--red:#d08a6a;
--gold:#d9ab4a;--moon:#e6d49b;--rain:#8fb0c8;--cloud:#2c281d;--cloud2:#3a3426;--storm:#5c5545;--slab:#0b0a07;--slab-ink:#efe7d2;color-scheme:dark}
body{background:var(--paper);color:var(--ink);font-family:var(--body);font-size:16.5px;line-height:1.55;margin:0;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:0 56px}
.wrap{max-width:760px;margin:0 auto;display:flex;flex-direction:column;gap:26px}
a{color:var(--ink);text-decoration-color:var(--rule);text-underline-offset:3px}
a:hover{color:var(--red)}
a:focus-visible,.wx-scroll:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.banner{margin-top:26px;text-align:center;font-family:var(--display);font-weight:900;font-size:clamp(13px,3vw,17px);letter-spacing:.3em;text-transform:uppercase;border-top:2px solid var(--ink);border-bottom:2px solid var(--ink);padding:5px 0}
h1{font-family:var(--display);font-weight:900;font-size:clamp(34px,9vw,60px);line-height:1;margin:0;text-align:center;letter-spacing:-.01em}
.motto{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.24em;text-transform:uppercase;margin:8px 0 0;text-align:center}
.kicker{display:flex;align-items:center;gap:14px;margin:0}
.kicker::before,.kicker::after{content:"";height:3px;border-block:1px solid var(--ink);flex:1}
.kicker .label{font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.3em;text-transform:uppercase;white-space:nowrap}
@media (max-width:400px){.kicker{gap:8px}.kicker .label{letter-spacing:.16em}}
section{display:flex;flex-direction:column;gap:12px}
p{margin:0}
.back{display:block;text-align:center;font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.14em;text-transform:uppercase;border:2px solid var(--ink);padding:7px 10px;text-decoration:none}
.back:hover{background:var(--panel);color:var(--red)}
.stamp{text-align:center;font-style:italic;font-size:14px;color:var(--ink-mid);margin-top:-12px}
.stamp b{font-style:normal;font-family:var(--display);letter-spacing:.06em}
.stale{border:2px solid var(--red);color:var(--red);padding:8px 12px;font-size:14.5px;text-align:center}
footer{border-top:3px double var(--ink);padding-top:14px;font-size:13px;color:var(--ink-mid);text-align:center;font-family:var(--display)}
.policynav{display:flex;flex-wrap:wrap;gap:4px 16px;justify-content:center;margin:8px 0 0}
.stars{text-align:center;letter-spacing:1.2em;color:var(--ink-mid);font-size:13px;margin:0;padding-left:1.2em}
.src{font-size:13.5px;color:var(--ink-mid);font-style:italic}
/* drawings */
WI_CSS
/* warnings */
.wx-alert{border:3px solid var(--red);padding:0;gap:0}
.wx-alert .al-band{background:var(--red);color:var(--paper);font-family:var(--display);font-weight:900;letter-spacing:.22em;text-transform:uppercase;font-size:12px;padding:5px 12px;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.wx-alert article{padding:12px 14px}
.wx-alert article + article{border-top:1px solid var(--rule)}
.wx-alert h2{font-family:var(--display);font-weight:900;font-size:clamp(22px,5.4vw,32px);line-height:1.05;margin:0 0 4px;color:var(--red);text-transform:uppercase;letter-spacing:.01em}
.wx-alert .al-when{font-family:var(--display);font-weight:700;font-size:14px;margin:0 0 6px}
.wx-alert .al-what{font-size:15px}
/* right now, the ink slab */
.wx-now{background:var(--slab);color:var(--slab-ink);padding:18px 18px 16px;display:grid;grid-template-columns:auto 1fr;gap:4px 18px;align-items:center;position:relative;border:1px solid var(--slab);box-shadow:0 0 0 4px var(--paper),0 0 0 5px var(--ink)}
.wx-now .lbl{grid-column:1/-1;font-family:var(--display);font-weight:800;font-size:11.5px;letter-spacing:.3em;text-transform:uppercase;color:var(--gold);display:flex;align-items:center;gap:10px}
.wx-now .lbl::after{content:"";flex:1;height:1px;background:currentColor;opacity:.5}
.wx-now .big{width:clamp(108px,30vw,170px);height:auto}
.wx-now .deg{font-family:var(--display);font-weight:900;font-size:clamp(82px,24vw,150px);line-height:.85;letter-spacing:-.04em;margin:0}
.wx-now .deg sup{font-size:.42em;vertical-align:top;position:relative;top:.12em;margin-left:.02em;color:var(--gold)}
.wx-now .street{display:none}
.wx-now .st-far{fill:#3a3322}.wx-now .st-roof{fill:#574c33}.wx-now .st-lit{fill:#e2b04e}
@media (min-width:640px){.wx-now{grid-template-columns:auto auto 1fr}.wx-now .street{display:block;width:100%;max-width:330px;align-self:end;justify-self:end;margin-bottom:-8px}}
.wx-now .cond{font-family:var(--display);font-weight:800;font-size:clamp(18px,4.6vw,26px);line-height:1.1;margin:6px 0 0}
.wx-now .facts{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;border-top:1px solid rgba(243,236,217,.28);padding-top:9px;margin-top:8px}
.wx-now .facts b{font-family:var(--display);color:var(--gold);font-weight:800;letter-spacing:.05em}
.wx-now .wi-cloud{fill:#faf6ea}.wx-now .wi-cloud2{fill:#d9d0b8}.wx-now .wi-ol{fill:#0b0a07;stroke:#0b0a07}
.wx-now .wi-face,.wx-now .wi-fog,.wx-now .wi-gust,.wx-now .wi-ray,.wx-now .wi-hatch{stroke:#0b0a07}
.wx-now .wi-eye,.wx-now .wi-mouth{fill:#0b0a07}
.wx-now .wi-fog,.wx-now .wi-gust,.wx-now .wi-ray{stroke:var(--slab-ink)}
.wx-now .wi-sun,.wx-now .wi-moon,.wx-now .wi-star,.wx-now .wi-bolt{stroke:#0b0a07}
.wx-now .wi-rain{stroke:#9cc0da}.wx-now .wi-snow{stroke:#ffffff}
@media (prefers-reduced-motion: no-preference){.wx-now .big{animation:bob 5s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0) rotate(0)}50%{transform:translateY(-4px) rotate(-1.5deg)}}}
/* totals */
.wx-totals{display:grid;grid-template-columns:repeat(3,1fr);border:3px double var(--ink)}
.wx-totals div{padding:10px 8px;text-align:center}
.wx-totals div + div{border-left:1px solid var(--rule)}
.wx-totals .n{font-family:var(--display);font-weight:900;font-size:clamp(22px,6vw,34px);line-height:1;display:block}
.wx-totals .k{display:block;margin-top:5px;line-height:1.4;font-family:var(--display);font-weight:800;font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-mid)}
.wx-totals .rain .n{color:var(--rain)}
/* hour by hour */
.wx-scroll{overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x proximity;border-top:2px solid var(--ink);border-bottom:2px solid var(--ink);-webkit-overflow-scrolling:touch}
.wx-strip{position:relative;width:calc(var(--n) * 58px)}
.wx-chart{display:block}
.wx-chart .night{fill:var(--panel)}
.wx-chart .tline{fill:none;stroke:var(--ink);stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}
.wx-chart .tdot{fill:var(--paper);stroke:var(--ink);stroke-width:2}
.wx-chart .tlab{font:800 14px var(--display);fill:var(--ink);text-anchor:middle}
.wx-chart .pbar{fill:var(--rain);opacity:.85}
.wx-chart .pbase{stroke:var(--rule);stroke-width:1}
.wx-chart .dayline{stroke:var(--ink);stroke-width:1.5;stroke-dasharray:2 3}
.wx-chart .daylab{font:800 10px var(--display);letter-spacing:.18em;fill:var(--ink-mid);text-transform:uppercase}
ol.wx-hours{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(var(--n),58px)}
ol.wx-hours li{scroll-snap-align:start;text-align:center;padding:4px 2px 8px;display:flex;flex-direction:column;align-items:center;gap:1px;font-size:12.5px;line-height:1.2}
ol.wx-hours li.nt{background:var(--panel)}
ol.wx-hours .h{font-family:var(--display);font-weight:800;font-size:11.5px;letter-spacing:.04em;white-space:nowrap}
ol.wx-hours .wi{width:36px;height:36px}
ol.wx-hours .p{color:var(--rain);font-weight:600}
ol.wx-hours .w{color:var(--ink-mid);font-size:11.5px;white-space:nowrap}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.swipe{font-size:12.5px;font-style:italic;color:var(--ink-mid);text-align:right;margin-top:-6px}
.key{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12.5px;color:var(--ink-mid);justify-content:center}
.key i{display:inline-block;width:14px;height:10px;vertical-align:middle;margin-right:5px}
.key .k1{background:var(--rain)}.key .k2{border-top:3px solid var(--ink);height:0;width:16px}.key .k3{background:var(--panel);border:1px solid var(--rule)}
/* when it falls */
.wx-when{font-family:var(--display);font-weight:900;font-size:clamp(21px,5.2vw,31px);line-height:1.12;text-align:center;text-wrap:balance;margin:2px 0 0}
.wx-wet{display:block;width:100%;height:auto;border-top:2px solid var(--ink);border-bottom:2px solid var(--ink)}
.wx-wet.ph{display:none}
@media (max-width:600px){.wx-wet{display:none}.wx-wet.ph{display:block}}
.wx-wet text{font-family:var(--display);font-weight:800;fill:var(--ink)}
.wx-wet .ax,.wx-wet .hr{fill:var(--ink-mid);font-weight:600}
.wx-wet .night{fill:var(--panel)}
.wx-wet .grid{stroke:var(--rule-soft);stroke-width:1}.wx-wet .base{stroke:var(--ink);stroke-width:1.5}
.wx-wet .day{stroke:var(--ink);stroke-width:1.5;stroke-dasharray:2 3}
.wx-wet .rn{fill:var(--rain);fill-opacity:.42}.wx-wet .sn{fill:var(--cloud);stroke:none}
.wx-wet .edge{fill:none;stroke:var(--rain);stroke-width:3.5;stroke-linejoin:round;stroke-linecap:round}
.wx-wet .fl{stroke:var(--rain);stroke-width:1.6;stroke-linecap:round;fill:none}
.wx-wet .box{fill:var(--rain)}.wx-wet .boxs{fill:var(--cloud);stroke:var(--rain);stroke-width:2}
.wx-wet .bt{fill:var(--paper)}
/* the week */
ol.wx-days{list-style:none;margin:0;padding:0;border-top:2px solid var(--ink)}
ol.wx-days li{display:grid;grid-template-columns:5.6em 40px 1fr auto;gap:4px 12px;align-items:center;padding:8px 2px;border-bottom:1px solid var(--rule-soft)}
ol.wx-days .dn{font-family:var(--display);font-weight:800;font-size:15px;line-height:1.2}
ol.wx-days .dn small{display:block;margin-top:3px;font-weight:600;font-size:11.5px;color:var(--ink-mid);letter-spacing:.04em}
ol.wx-days .wi{width:40px;height:40px}
ol.wx-days .ds{font-size:14.5px;line-height:1.3}
ol.wx-days .ds small{display:block;font-size:13px;color:var(--rain)}
ol.wx-days .ds .p{color:var(--rain);font-weight:600;white-space:nowrap}
ol.wx-days .rng{display:flex;align-items:center;gap:7px;font-family:var(--display);font-weight:800;font-size:15px;white-space:nowrap}
ol.wx-days .rng .lo{color:var(--ink-mid);min-width:2em;text-align:right}
ol.wx-days .bar{width:clamp(54px,16vw,120px);height:8px;background:var(--rule-soft);border-radius:4px;position:relative}
ol.wx-days .bar span{position:absolute;top:0;bottom:0;border-radius:4px;background:linear-gradient(90deg,var(--rain),var(--gold))}
@media (max-width:520px){ol.wx-days li{grid-template-columns:4.6em 34px 1fr}ol.wx-days .wi{width:34px;height:34px}ol.wx-days .rng{grid-column:2/-1;justify-content:flex-start}}
blockquote.nws{margin:0;border-left:4px solid var(--ink);padding:4px 0 4px 14px;font-size:15.5px}
blockquote.nws p + p{margin-top:8px}
blockquote.nws b{font-family:var(--display)}
.notebox{border:1px solid var(--rule);background:var(--panel);padding:12px 14px;font-size:14.5px}
.notebox p + p{margin-top:8px}
"""

OUTSIDE_LINKS = ('<!-- OUTSIDE LINKS (Dec 3, 2026): links to other sites open in a new tab. Carry unchanged. -->\n'
                 '<script>(function(){var H=/(^|\\.)nevadacitynugget\\.com$/i;function f(a){if(!a||!a.href)return;var p=a.protocol;if((p==="http:"||p==="https:")&&!H.test(a.hostname)&&a.hostname!==location.hostname){a.target="_blank";if(!/noopener/.test(a.rel))a.rel=(a.rel?a.rel+" ":"")+"noopener"}}document.addEventListener("click",function(e){var t=e.target;f(t&&t.closest&&t.closest("a[href]"))},true);document.addEventListener("DOMContentLoaded",function(){var l=document.querySelectorAll("a[href]"),i;for(i=0;i<l.length;i++)f(l[i])})})();</script>')
OUTSIDE_LINKS_HASH = "sha256-qVgLWf8uvmPcx7xJnxp2fPGzJexcABJEJq7ql4Bty5A="


def wind_text(w, d):
    if not w:
        return ""
    w = w.replace(" to ", "-")
    if w in ("0", "0-0"):
        return "Calm"
    return f"{d} {w}".strip()


def chart(hours):
    n = len(hours)
    col, H = 58, 118
    temps = [h["temp"] for h in hours if h["temp"] is not None]
    lo, hi = min(temps), max(temps)
    span = max(hi - lo, 8)
    top, bot = 26, 74
    def y(t):
        return bot - (t - lo) / span * (bot - top) - (8 - min(span, 8)) / 2 * 0
    out = [f'<svg class="wx-chart" width="{n * col}" height="{H}" viewBox="0 0 {n * col} {H}" aria-hidden="true" focusable="false">']
    for i, h in enumerate(hours):
        if h["night"]:
            out.append(f'<rect class="night" x="{i * col}" y="0" width="{col}" height="{H}"/>')
    # day change lines
    for i, h in enumerate(hours):
        t = iso(h["t"]).astimezone(PT)
        if t.hour == 0 and i:
            out.append(f'<path class="dayline" d="M{i * col} 0V{H}"/>')
            out.append(f'<text class="daylab" x="{i * col + 5}" y="11">{esc(t.strftime("%A"))}</text>')
    # chance-of-rain bars
    base = H - 4
    out.append(f'<path class="pbase" d="M0 {base}H{n * col}"/>')
    for i, h in enumerate(hours):
        if h["pop"]:
            bh = h["pop"] / 100 * 30
            out.append(f'<rect class="pbar" x="{i * col + 12}" y="{base - bh:.1f}" width="{col - 24}" height="{bh:.1f}" rx="2"/>')
    pts = [(i * col + col / 2, y(h["temp"])) for i, h in enumerate(hours) if h["temp"] is not None]
    d = "M" + " ".join(f"{x:.1f} {yy:.1f}" for x, yy in pts)
    out.append(f'<path class="tline" d="{d}"/>')
    for i, (x, yy) in enumerate(pts):
        out.append(f'<circle class="tdot" cx="{x:.1f}" cy="{yy:.1f}" r="3.6"/>')
        out.append(f'<text class="tlab" x="{x:.1f}" y="{yy - 9:.1f}">{hours[i]["temp"]}°</text>')
    out.append("</svg>")
    return "".join(out)


def fraction(span, a, b):
    """Share of a span that falls between a and b."""
    s, e = iso(span["t"]), iso(span["end"])
    both = (min(e, b) - max(s, a)).total_seconds()
    return max(both, 0) / (e - s).total_seconds()


def wet_kind(hours):
    kinds = {h["kind"] for h in hours}
    snow = bool(kinds & {"snow", "mix"})
    rain = bool(kinds & {"rain", "showers", "thunder", "mix"})
    return "Rain and snow" if snow and rain else "Snow" if snow else "Rain" if rain else "Rain or snow"


def wet_spell(hours):
    """The first stretch when rain or snow is likely (55%+), else a chance (20%+): (words, first, end) or None."""
    for floor, word in ((55, "likely"), (20, "possible")):
        i = next((i for i, h in enumerate(hours) if h["pop"] >= floor), None)
        if i is None:
            continue
        j = i
        while j < len(hours) and hours[j]["pop"] >= floor:
            j += 1
        return f"{wet_kind(hours[i:j])} {word}", hours[i], hours[j] if j < len(hours) else None
    return None


def spell_words(spell, hours, now, short=False):
    words, first, end = spell
    t0 = iso(first["t"])
    running = first is hours[0]
    a = "" if running else f" from {hlabel(t0.astimezone(PT)) if short else when(t0, now)}"
    if not end:
        return f"{words}{a or ' now'}{'' if short else ', and on past this chart'}"
    t1 = iso(end["t"])
    same = t0.astimezone(PT).date() == t1.astimezone(PT).date()
    b = hlabel(t1.astimezone(PT)) if short or (same and not running) else when(t1, now)
    b = b.replace("Midnight", "midnight").replace("Noon", "noon")
    a = a.replace("Midnight", "midnight").replace("Noon", "noon")
    return f"{words}{a} until {b}" if running else f"{words}{a} to {b}"


def area(points, base):
    return (f"M{points[0][0]:.1f} {base}L" + " ".join(f"{x:.1f} {y:.1f}" for x, y in points)
            + f"L{points[-1][0]:.1f} {base}Z")


def wet_graph(data, hours, phone=False):
    """Chance of rain or snow as a filled curve over the hours, with the amounts expected beneath
    it in the Weather Service's own spans of time."""
    W = 360 if phone else 760
    x0, x1, top, base = 8, W - (42 if phone else 52), 26, 150
    n = len(hours)
    t0 = iso(hours[0]["t"])
    X = lambda t: x0 + (x1 - x0) * min(max((t - t0).total_seconds() / 3600 / (n - 1), 0), 1)
    Y = lambda pop: base - (base - top) * pop / 100
    fs = 12 if phone else 13
    rows = [(k, sp) for k, sp in (("rain", data.get("rain_spans")), ("snow", data.get("snow_spans")))
            if sp and sum(s["in"] * fraction(s, t0, t0 + dt.timedelta(hours=n - 1)) for s in sp) >= (.01 if k == "rain" else .1)]
    H = base + 28 + 48 * len(rows) + (6 if rows else 0)
    out = [f'<svg class="wx-wet{" ph" if phone else ""}" viewBox="0 0 {W} {H}" aria-hidden="true" focusable="false">']
    for h in hours[:-1]:
        t = iso(h["t"])
        if h["night"]:
            out.append(f'<rect class="night" x="{X(t):.1f}" y="0" width="{X(t + dt.timedelta(hours=1)) - X(t) + .4:.1f}" height="{base}"/>')
    for pct in (50, 100):
        out.append(f'<path class="grid" d="M{x0} {Y(pct):.1f}H{x1}"/><text class="ax" font-size="{fs}" x="{x1 + 6}" y="{Y(pct) + 4:.1f}">{pct}%</text>')
    pts = [(X(iso(h["t"])), Y(h["pop"])) for h in hours]
    # fill hour by hour, snow hours in white with flakes, the rest in rain blue
    i = 0
    snowy = lambda h: h["kind"] == "snow"
    while i < n - 1:
        j = i
        while j < n - 1 and snowy(hours[j]) == snowy(hours[i]):
            j += 1
        out.append(f'<path class="{"sn" if snowy(hours[i]) else "rn"}" d="{area(pts[i:j + 1], base)}"/>')
        if snowy(hours[i]):
            for k in range(i, j):
                x, y = (pts[k][0] + pts[k + 1][0]) / 2, max(pts[k][1], pts[k + 1][1])
                yy = y + 14 + (k % 2) * 10
                while yy < base - 6 and (k % 2 == 0 or not phone):
                    out.append(f'<path class="fl" d="M{x:.1f} {yy - 4:.1f}v8M{x - 3.5:.1f} {yy - 2:.1f}l7 4M{x + 3.5:.1f} {yy - 2:.1f}l-7 4"/>')
                    yy += 22
        i = j
    out.append('<path class="edge" d="M' + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts) + '"/>')
    out.append(f'<path class="base" d="M{x0} {base}H{x1}"/>')
    peak = max(range(n), key=lambda k: hours[k]["pop"])
    px = min(max(pts[peak][0], x0 + 22), x1 - 22)
    out.append(f'<text font-size="{fs + 5}" x="{px:.1f}" y="{pts[peak][1] - 8:.1f}" text-anchor="middle">{hours[peak]["pop"]}%</text>')
    out.append(f'<text class="hr" font-size="{fs}" x="{x0}" y="{base + 17}">Now</text>')
    for h in hours[1:]:
        t = iso(h["t"]).astimezone(PT)
        if t.hour == 0:
            out.append(f'<path class="day" d="M{X(t):.1f} 0V{base}"/>')
        if t.hour % (12 if phone else 6) == 0 and x0 + 44 < X(t) < x1 - 10:
            label = t.strftime("%a") if t.hour == 0 else hlabel(t)
            out.append(f'<text class="{"" if t.hour == 0 else "hr"}" font-size="{fs}" x="{X(t):.1f}" y="{base + 17}" text-anchor="middle">{label}</text>')
    y = base + 30
    for kind, spans in rows:
        name = "Snow, inches" if kind == "snow" else ("Rain and melted snow, inches" if len(rows) > 1 else "Rain, inches")
        out.append(f'<text class="ax" font-size="{fs}" x="{x0}" y="{y + 13}">{name}</text>')
        for s in spans:
            a, b = X(iso(s["t"])), X(iso(s["end"]))
            if s["in"] < (.01 if kind == "rain" else .1) or b - a < 3 or iso(s["t"]) >= t0 + dt.timedelta(hours=n - 1):
                continue
            words = f'{s["in"]:.1f}' if kind == "snow" else f'{s["in"]:.2f}'.removeprefix("0")
            out.append(f'<rect class="{"box" if kind == "rain" else "boxs"}" x="{a + 1:.1f}" y="{y + 19}" width="{b - a - 2:.1f}" height="21"/>')
            if b - a >= len(words) * fs * .62 + 3:
                out.append(f'<text class="{"bt" if kind == "rain" else ""}" font-size="{fs + 1}" x="{(a + b) / 2:.1f}" y="{y + 34}" text-anchor="middle">{words}</text>')
        y += 48
    out.append("</svg>")
    return "".join(out)


def wet_section(data, now):
    """When the rain or snow comes. Nothing at all in a dry spell."""
    hours = data["hours"][:49]
    spell = wet_spell(hours)
    if not spell:
        return ""
    title = {"Rain": "When the Rain Comes", "Snow": "When the Snow Comes"}.get(spell[0].rsplit(" ", 1)[0], "When It Comes")
    if spell[1] is hours[0]:
        title = title.replace("Comes", "Falls")
    head = spell_words(spell, hours, now) + "."
    a11y = "; ".join(f'{when(iso(h["t"]), now)} {h["pop"]}%' for h in hours[::3])
    parts = [f'<p class="wx-when">{esc(head)}</p>{wet_graph(data, hours)}{wet_graph(data, hours, True)}'
             f'<p class="vh">Chance of rain or snow every three hours: {esc(a11y)}.</p>']
    amounts = []
    for kind, spans, least in (("rain", data.get("rain_spans") or [], .01), ("snow", data.get("snow_spans") or [], .1)):
        for s in spans:
            if s["in"] >= least and iso(s["t"]) < iso(hours[-1]["t"]):
                amounts.append(f'{s["in"]:.2f} inches of {kind if kind == "snow" else "water"} by {when(iso(s["end"]), now)}')
    if amounts:
        parts.append(f'<p class="vh">Amounts by period: {esc("; ".join(amounts))}.</p>')
    parts.append('<p class="src" style="text-align:center">The curve is the chance in each hour, for the next two days. '
                 'The blocks show how much the Weather Service expects over each stretch of hours.</p>')
    return f'<section id="when"><h2 class="kicker"><span class="label">{title}</span></h2>{"".join(parts)}</section>'


def keeping_score():
    """The forecast scorecard, drawn by scripts/forecast_scorecard.py (moved here from the front page, Dec 26, 2026).
    The picture's own description becomes its alt text, so the numbers are there for every reader."""
    try:
        card = (OUT / "scorecard-card.svg").read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    m = re.search(r'<desc id="d">(.*?)</desc>', card, re.S)
    w, h = re.search(r'viewBox="0 0 (\d+) (\d+)"', card).groups()
    return ('<section id="score"><h2 class="kicker"><span class="label">Was the Forecast Right?</span></h2>'
            '<a href="/weather/scorecard.html" style="display:block;width:100%;max-width:480px;margin:0 auto">'
            f'<img src="/weather/scorecard-card.svg" width="{w}" height="{h}" loading="lazy" '
            f'alt="Keeping Score. {m.group(1) if m else ""}" style="display:block;width:100%;height:auto"></a>'
            '<p class="src" style="text-align:center"><a href="/weather/scorecard.html">See every day and every storm on the full scorecard ▸</a></p></section>')


def render_page(data, now, stale_since=None):
    hours = data["hours"][:HOURS]
    n = len(hours)
    obs = data.get("now")
    first = hours[0]
    gen = iso(data["generated"]).astimezone(PT)
    parts = []

    # warnings
    if data["alerts"]:
        arts = []
        for a in data["alerts"]:
            ends = f'In effect until {esc(when(iso(a["ends"]), now))}' if a.get("ends") else "In effect now"
            starts = ""
            if a.get("onset") and iso(a["onset"]) > now:
                starts = f'From {esc(when(iso(a["onset"]), now))} '
                ends = ends.replace("In effect until", "until")
            arts.append(f'<article><h2>{esc(a["event"])}</h2><p class="al-when">{starts}{ends}</p>'
                        f'<p class="al-what">{esc(a["what"])}</p></article>')
        parts.append(f'<section class="wx-alert" aria-label="Weather Service alerts for Nevada City">'
                     f'<div class="al-band"><span>From the Weather Service</span><span>Issued for Nevada City</span></div>'
                     f'{"".join(arts)}<p class="src" style="padding:0 14px 10px">Full text: <a href="{POINT_PAGE}">the Weather Service forecast for Nevada City</a>.</p></section>')

    elif not data.get("alerts_ok", True):
        parts.append(f'<p class="stale">The Weather Service alert feed did not answer this hour, so this page cannot say whether '
                     f'a warning is in force. Check <a href="{POINT_PAGE}">the Weather Service directly</a>.</p>')

    # right now
    if obs:
        temp, cond = obs["temp"], obs["text"] or first["short"]
        kind = wx_art.kind_from_icon("", cond) if obs["text"] else first["kind"]
        night = first["night"]
        ot = iso(obs["t"]).astimezone(PT)
        facts = []
        if obs["wind"] is not None:
            w = "Calm" if obs["wind"] == 0 else f'{obs["dir"]} {obs["wind"]} mph'.strip()
            if obs.get("gust"):
                w += f', gusts {obs["gust"]}'
            facts.append(f"<span><b>Wind</b> {esc(w)}</span>")
        if obs.get("rh") is not None:
            facts.append(f'<span><b>Humidity</b> {obs["rh"]}%</span>')
        facts.append(f'<span><b>Read</b> {esc(clock(ot))} at {esc(obs["where"])}</span>')
        label = "Right Now"
    else:
        temp, cond, kind, night = first["temp"], first["short"], first["kind"], first["night"]
        facts = [f'<span><b>Wind</b> {esc(wind_text(first["wind"], first["dir"]) or "?")} mph</span>',
                 f'<span><b>Chance of rain or snow</b> {first["pop"]}%</span>',
                 "<span>The nearest weather station has not reported, so this is the forecast for this hour.</span>"]
        label = "This Hour"
    parts.append(
        f'<section class="wx-now" aria-label="{label}">'
        f'<p class="lbl">{label} in Nevada City</p>'
        f'{svg_glyph(kind, night, True, "big")}'
        f'<div><p class="deg">{temp}<sup>°</sup></p><p class="cond">{esc(cond)}</p></div>'
        f'<svg class="street" viewBox="0 0 360 150" aria-hidden="true" focusable="false">{wx_art.street()}</svg>'
        f'<p class="facts">{"".join(facts)}</p></section>')

    # totals for the next 24 hours
    rain24 = sum(h["rain_in"] for h in hours)
    snow24 = sum(h["snow_in"] for h in hours)
    ok = data.get("amounts_ok", True)
    water = "Rain" if snow24 < .1 else "Rain and melted snow"   # the Weather Service counts both as water
    peak = max(hours, key=lambda h: h["pop"])
    peak_txt = (f'{peak["pop"]}%<small style="font-size:.45em;letter-spacing:.04em"> at {esc(hlabel(iso(peak["t"]).astimezone(PT)))}</small>'
                if peak["pop"] else "None")
    parts.append(
        '<section aria-label="The next 24 hours in three numbers"><div class="wx-totals">'
        f'<div class="rain"><span class="n">{esc(inches(round(rain24, 2))) if ok else "n/a"}</span><span class="k">{water}, next 24 hrs</span></div>'
        f'<div><span class="n">{esc(snow_inches(snow24)) if ok else "n/a"}</span><span class="k">Snow, next 24 hrs</span></div>'
        f'<div><span class="n">{peak_txt}</span><span class="k">Highest chance of either</span></div>'
        '</div></section>')

    wet = wet_section(data, now)
    if wet:
        parts.append(wet)

    # hour by hour
    lis = []
    for h in hours:
        t = iso(h["t"]).astimezone(PT)
        w = wind_text(h["wind"], h["dir"])
        said = (f'{hlabel(t)}: {h["short"]}, {h["temp"]} degrees, {h["pop"]} percent chance of rain or snow'
                f'{", wind " + w + " miles an hour" if w and w != "Calm" else ""}.')
        lis.append(
            f'<li class="{"nt" if h["night"] else ""}"><span class="vh">{esc(said)}</span>'
            f'<span class="h" aria-hidden="true">{esc(hlabel(t).replace("Midnight", "12 AM"))}</span>'
            f'{svg_glyph(h["kind"], h["night"], False)}'
            f'<span class="p" aria-hidden="true">{h["pop"]}%</span>'
            f'<span class="w" aria-hidden="true">{esc(w)}</span></li>')
    parts.append(
        '<section><h2 class="kicker"><span class="label">The Next 24 Hours</span></h2>'
        '<p class="swipe" aria-hidden="true">Swipe along for later hours ▸</p>'
        f'<div class="wx-scroll" tabindex="0" role="region" aria-label="Hour by hour forecast, next {n} hours">'
        f'<div class="wx-strip" style="--n:{n}">{chart(hours)}<ol class="wx-hours" style="--n:{n}">{"".join(lis)}</ol></div></div>'
        '<p class="key" aria-hidden="true"><span><i class="k2"></i>Temperature</span><span><i class="k1"></i>Chance of rain or snow</span>'
        '<span><i class="k3"></i>Night hours</span></p></section>')

    # the week
    days = data["days"]
    pairs, i = [], 0
    while i < len(days):
        d = days[i]
        if d["day"]:
            nt = days[i + 1] if i + 1 < len(days) and not days[i + 1]["day"] else None
            pairs.append((d, nt))
            i += 2 if nt else 1
        else:
            pairs.append((None, d))
            i += 1
    pairs = pairs[:7]
    temps = [p["temp"] for pr in pairs for p in pr if p and p["temp"] is not None]
    tlo, thi = (min(temps), max(temps)) if temps else (0, 1)
    tspan = max(thi - tlo, 1)
    rows = []
    for dd, nn in pairs:
        main = dd or nn
        t = iso(main["t"]).astimezone(PT)
        name = main["name"] if main["name"] in ("Today", "Tonight", "This Afternoon", "Overnight") else t.strftime("%A")
        hi = dd["temp"] if dd else None
        lo = nn["temp"] if nn else None
        pop = main["pop"]
        # A dry day with a wet night says so, instead of pinning the night's chance on the day.
        after = f'Night: {nn["short"]}, {nn["pop"]}%' if dd and nn and nn["pop"] >= max(pop + 20, 30) else ""
        if hi is not None and lo is not None:
            l, r = (lo - tlo) / tspan * 100, (hi - tlo) / tspan * 100
            bar = f'<span class="bar" aria-hidden="true"><span style="left:{l:.0f}%;right:{100 - r:.0f}%"></span></span>'
            rng = f'<span class="lo">{lo}°</span>{bar}<span>{hi}°</span>'
            said = f"high {hi}, low {lo}"
        else:
            v = hi if hi is not None else lo
            rng = f'<span class="lo">{"low" if hi is None else "high"}</span><span>{v}°</span>'
            said = f'{"low" if hi is None else "high"} {v}'
        rows.append(
            f'<li><span class="dn">{esc(name)}<small>{esc(t.strftime("%b %-d"))}</small></span>'
            f'{svg_glyph(main["kind"], dd is None, False)}'
            f'<span class="ds">{esc(main["short"])}{f" <span class=p>{pop}%</span>" if pop else ""}'
            f'{f"<small>{esc(after)}</small>" if after else ""}'
            f'<span class="vh">, {said}{f", {pop} percent chance of rain or snow" if pop else ""}.</span></span>'
            f'<span class="rng" aria-hidden="true">{rng}</span></li>')
    parts.append('<section><h2 class="kicker"><span class="label">The Week Ahead</span></h2>'
                 f'<ol class="wx-days">{"".join(rows)}</ol></section>')

    parts.append(keeping_score())

    # in their words
    words = "".join(f'<p><b>{esc(p["name"])}.</b> {esc(p["detail"])}</p>' for p in days[:3] if p["detail"])
    if words:
        parts.append('<section><h2 class="kicker"><span class="label">In the Forecasters\u2019 Words</span></h2>'
                     f'<blockquote class="nws">{words}</blockquote>'
                     f'<p class="src">The National Weather Service in Sacramento, word for word, for the Nevada City grid square.</p></section>')

    stale = ""
    if stale_since:
        stale = (f'<p class="stale" role="status">The Weather Service has not answered since {esc(clock(stale_since.astimezone(PT)))}, '
                 f'{esc(stale_since.astimezone(PT).strftime("%A"))}. These are its last numbers; they will refresh when it does.</p>')

    upd = ""
    if data.get("updated"):
        upd = f' The Weather Service last revised this forecast at {esc(clock(iso(data["updated"]).astimezone(PT)))}.'

    title = "Nevada City, California Weather, Hour by Hour · Nevada City Nugget"
    desc = "Nevada City weather set fresh every hour from the National Weather Service: right now, the next 24 hours, the week ahead and any warnings."
    wi_css = wx_art.css(".wi", "var(--ink)", "var(--paper)", "var(--cloud)", "var(--cloud2)", "var(--storm)",
                        "var(--gold)", "var(--moon)", "var(--rain)", "var(--cloud)", "#c0533a")
    csp = ("default-src 'self'; script-src '" + OUTSIDE_LINKS_HASH + "'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
           "font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; frame-src 'none'; object-src 'none'; "
           "base-uri 'self'; form-action 'none'")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://nevadacitynugget.com/weather/">
<link rel="icon" href="/favicon.ico?v=2" sizes="32x32">
<link rel="icon" href="/favicon.svg?v=2" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2">
<link rel="manifest" href="/manifest.webmanifest">
<title>{esc(title)}</title>
<meta property="og:type" content="website">
<meta property="og:site_name" content="Nevada City Nugget">
<meta property="og:title" content="Hour by Hour Weather">
<meta property="og:url" content="https://nevadacitynugget.com/weather/">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="https://nevadacitynugget.com/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Besley:ital,wght@0,400;0,600;0,800;0,900;1,400;1,600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap">
<style>{PAGE_CSS.replace("WI_CSS", wi_css)}</style>
{OUTSIDE_LINKS}
</head>
<body>
<main class="wrap">

<div class="banner">The Weather Desk</div>
<div>
  <h1>Hour by Hour</h1>
  <p class="motto">Nevada City Weather, Set Fresh Every Hour</p>
</div>
<p class="stamp">Set at <b>{esc(clock(gen))}</b>, {esc(gen.strftime("%A, %B %-d"))}</p>
{stale}
<a class="back" href="/">◂ Back to Today's Paper</a>

{chr(10).join(parts)}

<p class="stars" aria-hidden="true">✱ ✱ ✱ ✱ ✱</p>

<div class="notebox">
  <p><b>How this page works.</b> About once an hour, day and night, the Nugget asks the National Weather Service for its latest forecast for the Nevada City grid square, and for the most recent reading at the nearest weather station, and sets this page fresh. Every number here is the Weather Service's; the Nugget only draws them. In a fast-moving storm, the Weather Service itself is the first word.{upd}</p>
  <p class="src">Sources: National Weather Service Sacramento, <a href="{POINT_PAGE}">forecast for Nevada City</a> (grid {esc(data.get("grid", ""))}) and <a href="{OFFICE_PAGE}">Sacramento forecast office</a>; temperature, wind and humidity from the station named above. Its sensor looks straight up and misses high cloud, so cloud cover is taken from the Weather Service\u2019s figure for this hour when that is cloudier.</p>
</div>

<a class="back" href="/">◂ Back to Today's Paper</a>

<footer>
  <p>Write the Nugget: <a href="mailto:news@nevadacitynugget.com">news@nevadacitynugget.com</a></p>
  <p class="policynav">
    <a href="/about.html">About</a>
    <a href="/standards.html">Standards &amp; Disclosures</a>
    <a href="/subscribe.html">Subscribe</a>
    <a href="/lite/">Lite Edition</a>
    <a href="/privacy.html">Privacy</a>
    <a href="/sources.html">Sources &amp; Methods</a>
  </p>
</footer>

</main>
</body>
</html>
"""


# ——— the front-page card ———

INK, CREAM, GOLD, RAIN, RED = "#16130c", "#f3ecd9", "#d9ab4a", "#9cc0da", "#a5341b"


def render_card(data, now, stale_since=None, phone=False):
    """The ink-slab poster for the front page, legible on light and dark pages alike.
    Wide is 720x300; phone is 400 wide and stacks, so its type stays readable at arm's length."""
    obs, first, sub = data.get("now"), data["hours"][0], data["hours"][:25]
    if obs:
        temp, cond = obs["temp"], obs["text"] or first["short"]
        kind = wx_art.kind_from_icon("", cond) if obs["text"] else first["kind"]
        lbl = "RIGHT NOW"
    else:
        temp, cond, kind, lbl = first["temp"], first["short"], first["kind"], "THIS HOUR"
    gen = iso(data["generated"]).astimezone(PT)
    alert = data["alerts"][0] if data["alerts"] else None
    band = (54 if phone else 34) if alert else 0
    W, H = (400, 480 + band) if phone else (720, 300 + band)
    style = (wx_art.css(".c", "#0b0a07", CREAM, "#faf6ea", "#d9d0b8", "#8a8270", GOLD, "#e6d49b", RAIN, "#ffffff", "#c0533a")
             + f".c .wi-fog,.c .wi-gust,.c .wi-ray{{stroke:{CREAM}}}.st-far{{fill:#2b2618}}.st-roof{{fill:#453c28}}.st-lit{{fill:#e2b04e}}"
             + f"text{{font-family:Georgia,'Times New Roman',serif;fill:{CREAM};font-weight:700}}.g{{fill:{GOLD}}}.r{{fill:{RAIN}}}"
             + ".m{text-anchor:middle}.e{text-anchor:end}"
             + "@media (prefers-reduced-motion:no-preference){.bob{animation:b 5s ease-in-out infinite}@keyframes b{50%{transform:translateY(-4px)}}}")

    def t(x, y, size, words, cls="", more=""):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" class="{cls}"{more}>{esc(words)}</text>'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" class="c" role="img" '
           f'aria-label="{esc(f"Nevada City weather: {temp} degrees, {cond}. Set at {clock(gen)}.")}">',
           f'<style>{style}</style><rect width="{W}" height="{H}" fill="{INK}"/>',
           f'<rect x="7" y="7" width="{W - 14}" height="{H - 14}" fill="none" stroke="{CREAM}" stroke-opacity=".35"/>']
    if alert:
        span = ""
        if alert.get("onset") and iso(alert["onset"]) > now:
            span = f'From {when(iso(alert["onset"]), now)}'
        elif alert.get("ends"):
            span = f'Until {when(iso(alert["ends"]), now)}'
        if len(data["alerts"]) > 1:
            span += f' · {len(data["alerts"]) - 1} more inside'
        out.append(f'<rect width="{W}" height="{band}" fill="{RED}"/>')
        if phone:
            out += [t(W / 2, 24, 18, alert["event"].upper(), "m", ' letter-spacing="1"'), t(W / 2, 44, 15, span, "m")]
        else:
            out.append(t(W / 2, 22, 15, f'{alert["event"].upper()}  ·  {span}' if span else alert["event"].upper(), "m", ' letter-spacing="1"'))
    y0, spacing = band, ' letter-spacing="3"'
    left = 24 if phone else 28
    room = 20 if phone else 22
    c = cond if len(cond) <= room else cond[:room].rsplit(" ", 1)[0] + "…"
    big = 140 if phone else 150
    if not phone:
        out.append(f'<svg x="150" y="{y0 + 179}" width="180" height="75" viewBox="0 0 360 150" opacity=".75">{wx_art.street()}</svg>')
    out.append(t(left, y0 + 38, 14, f"{lbl} IN NEVADA CITY", "g", spacing))
    out.append(f'<g class="bob"><svg x="{left - 6}" y="{y0 + 50}" width="{big}" height="{big}" viewBox="0 0 100 100">'
               f'{wx_art.glyph(kind, first["night"], True)}</svg></g>')
    tx = 172 if phone else 182
    out.append(f'<text x="{tx}" y="{y0 + 142}" font-size="104" letter-spacing="-4" style="font-weight:900">{temp}'
               f'<tspan font-size="48" dy="-44" class="g">°</tspan></text>')
    out.append(t(tx + 2, y0 + 172, 21, c))

    # the next day, hour by hour
    x0, x1 = (36, W - 36) if phone else (420, W - 40)
    ty = y0 + (232 if phone else 38)
    out.append(t(left if phone else x0 - 10, ty, 14, "THE NEXT 24 HOURS", "g", spacing))
    spell = wet_spell(sub)
    line = spell_words(spell, sub, now, short=True) if spell else "No rain or snow likely"
    out.append(t(left if phone else x0 - 10, ty + 22, 14.5, line, "r"))
    temps = [h["temp"] for h in sub]
    lo, spread = min(temps), max(max(temps) - min(temps), 6)
    step = (x1 - x0) / max(len(sub) - 1, 1)
    y_low, base = ty + 94, ty + 172
    pts = [(x0 + i * step, y_low - (h["temp"] - lo) / spread * 34) for i, h in enumerate(sub)]
    out.append(f'<path d="M{x0 - 10} {base}H{x1 + 10}" stroke="{CREAM}" stroke-opacity=".4"/>')
    if spell:
        chance = [(x, base - h["pop"] / 100 * 44) for (x, _), h in zip(pts, sub)]
        out.append(f'<path d="{area(chance, base)}" fill="{RAIN}" fill-opacity=".45"/>')
        out.append('<path d="M' + " ".join(f"{x:.1f} {y:.1f}" for x, y in chance)
                   + f'" fill="none" stroke="{RAIN}" stroke-width="3" stroke-linejoin="round"/>')
        top_i = max(range(len(sub)), key=lambda k: sub[k]["pop"])
        out.append(t(min(max(chance[top_i][0], x0 + 8), x1 - 12), chance[top_i][1] - 6, 13, f'{sub[top_i]["pop"]}%', "m r"))
    out.append('<path d="M' + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
               + f'" fill="none" stroke="{CREAM}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    for i, ((x, y), h) in enumerate(zip(pts, sub)):
        if i % 6 == 0:
            hour = "Now" if i == 0 else hlabel(iso(h["t"]).astimezone(PT)).replace("Midnight", "12 AM").replace("Noon", "12 PM")
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{INK}" stroke="{CREAM}" stroke-width="2"/>')
            out += [t(x, y - 10, 15, f'{h["temp"]}°', "m"), t(x, base + 18, 13, hour, "m")]
    if stale_since:
        foot = f"Last word from the Weather Service, {clock(gen)}"
    else:
        foot = f"Set at {clock(gen)} · National Weather Service"
    fy = H - 18
    if not phone:
        out.append(f'<path d="M28 {H - 46}H{W - 28}" stroke="{CREAM}" stroke-opacity=".3"/>')
    out.append(t(left, fy, 13, foot))
    if not phone:
        out.append(t(W - 28, fy, 14, "HOUR BY HOUR ▸", "e g", ' letter-spacing="2"'))
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ——— main ———

def write(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != body:
        path.write_text(body, encoding="utf-8")


def main():
    now = dt.datetime.now(dt.timezone.utc)
    stale_since = None
    try:
        data, obs_list, rain, snow = collect(now)
        hist = update_history(data, obs_list, rain, snow, now)
        write(OUT / "history.json", json.dumps(hist, indent=1, sort_keys=True) + "\n")
    except RuntimeError as e:
        print("Weather Service did not answer:", e)
        try:
            data = json.loads((OUT / "hourly.json").read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            print("no earlier data to fall back on; leaving the page alone")
            return 0
        stale_since = iso(data["ok"])
        data["hours"] = [h for h in data["hours"] if iso(h["t"]) + dt.timedelta(hours=1) > now]
        data["now"] = None
        data["alerts"] = [a for a in data["alerts"] if not a.get("ends") or iso(a["ends"]) > now]
        if len(data["hours"]) < 6:
            print("earlier data has run out; leaving the page alone")
            return 0
    write(OUT / "hourly.json", json.dumps(data, indent=1) + "\n")
    write(OUT / "index.html", render_page(data, now, stale_since))
    write(OUT / "card.svg", render_card(data, now, stale_since))
    write(OUT / "card-phone.svg", render_card(data, now, stale_since, phone=True))
    print(f"weather set: {len(data['hours'])} hours, {len(data['alerts'])} alert(s), "
          f"now={'%s at %s' % (data['now']['temp'], data['now']['station']) if data.get('now') else 'forecast'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
