#!/usr/bin/env python3
"""Keeping Score: the Weather Service's forecast for Nevada City against what fell.

Todd, Dec 23 2026: "yes" to printing what was forecast next to what actually fell.

Every run (hourly from the workflow, plus every push to main):
  1. FORECAST. The first run on a Pacific day between 4 AM and noon records that day's
     National Weather Service forecast for Nevada City (api.weather.gov point forecast:
     high, low, chance of rain, sky, plus the gridded rain and snow totals for the next
     seven days). If api.weather.gov is down, it falls back to the NWS Sacramento zone
     forecast (CAZ131) through Iowa State's mirror. A day is recorded once and never
     rewritten, so nobody can move the goalposts after the fact.
  2. WHAT FELL. Daily readings from the NWS cooperative weather observer in Nevada City
     (station NVDC1, via the Iowa Environmental Mesonet). The observer reads the gauge
     once a day around midday, so the reading dated the next day holds a day's afternoon
     high, that night's low and its rain. Backup: the Nevada County Air Park ASOS (KGOO).
  3. SCORE + DRAW. Writes weather/scorecard.json (the ledger), weather/scorecard.html (the
     full page) and weather/scorecard-card.svg (the card the Hour by Hour page shows).

Standard library only. Run with --render-only to redraw from the saved ledger without
touching the network (used for previews and tests).
"""
import base64
import datetime as dt
import html
import json
import math
import pathlib
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "weather"
OUT_FONTS = OUT / "fonts"             # open-license subsets, drawn into the card
LEDGER = OUT / "scorecard.json"
PT = ZoneInfo("America/Los_Angeles")
LAT, LON = 39.2616, -121.0161          # Broad Street, Nevada City
UA = "NevadaCityNugget/1.0 (nevadacitynugget.com, news@nevadacitynugget.com)"
COOP = ("NVDC1", "CA_COOP", "the Weather Service's cooperative observer in Nevada City")
ASOS = ("GOO", "CA_ASOS", "the Nevada County Air Park weather station")
TEMP_OK = 3            # degrees either way still counts as on the mark
WET = 0.01             # inches; a trace is not rain
RAIN_CALL, DRY_CALL = 50, 20   # percent chance: at or above = rain called, at or below = dry called


# ───────────────────────────── fetching ─────────────────────────────
def get(url, accept="application/geo+json", tries=3):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001 - network hiccups are retried, then reported
            last = e
    raise RuntimeError(f"{url}: {last}")


def now_pt():
    return dt.datetime.now(PT)


def parse_iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def spread_by_day(series, mm_to_in=True):
    """Gridpoint values ('2026-12-24T12:00:00+00:00/PT6H') to inches per forecast day.
    A forecast day runs 6 AM to 6 AM Pacific (the Weather Service's day + night periods)."""
    days = {}
    for v in series or []:
        if v.get("value") is None:
            continue
        start, dur = v["validTime"].split("/")
        start = parse_iso(start)
        m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?", dur)
        hours = int(m.group(1) or 0) * 24 + int(m.group(2) or 0) or 1
        per = v["value"] / hours
        for h in range(hours):
            t = (start + dt.timedelta(hours=h)).astimezone(PT) - dt.timedelta(hours=6)
            days[t.date().isoformat()] = days.get(t.date().isoformat(), 0) + per
    k = 1 / 25.4 if mm_to_in else 1
    return {d: round(x * k, 2) for d, x in days.items()}


def forecast_point(today):
    pts = json.loads(get(f"https://api.weather.gov/points/{LAT},{LON}"))["properties"]
    fc = json.loads(get(pts["forecast"] + "?units=us"))["properties"]
    periods = fc["periods"]
    day = next((p for p in periods if p["isDaytime"] and p["startTime"][:10] == today), None)
    # before 6 AM the list opens with "Overnight", which is last night, not tonight
    night = next((p for p in periods if day and not p["isDaytime"] and p["number"] > day["number"]), None)
    if not day or not night:
        return None
    grid = json.loads(get(pts["forecastGridData"]))["properties"]
    qpf = spread_by_day(grid.get("quantitativePrecipitation", {}).get("values"))
    snow = spread_by_day(grid.get("snowfallAmount", {}).get("values"))
    pop = lambda p: (p.get("probabilityOfPrecipitation") or {}).get("value") or 0  # noqa: E731
    return {
        "src": "point",
        "issued": fc.get("updateTime") or fc.get("generatedAt"),
        "hi": day["temperature"], "lo": night["temperature"],
        "pop": max(pop(day), pop(night)),
        "sky": day["shortForecast"], "sky_night": night["shortForecast"],
        "text": day["detailedForecast"] + " Tonight: " + night["detailedForecast"],
        "qpf": qpf.get(today, 0.0), "snow": snow.get(today, 0.0),
        "qpf_next": {d: v for d, v in sorted(qpf.items()) if d >= today},
        "snow_next": {d: v for d, v in sorted(snow.items()) if d >= today and v},
    }


def forecast_zone(today):
    """Fallback: NWS Sacramento zone forecast for CAZ131 (N. Motherlode 1000-3000 ft)."""
    txt = get("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=ZFPSTO&limit=1&fmt=text",
              accept="text/plain")
    m = re.search(r"CAZ131.*?(?=\$\$)", txt, re.S)
    if not m:
        return None
    block = m.group(0)
    issued = re.search(r"^\d{3,4} [AP]M P[SD]T .*$", block, re.M)
    paras = re.findall(r"^\.([A-Z ]+?)\.\.\.(.*?)(?=^\.|\Z)", block, re.S | re.M)
    paras = [(n.strip(), " ".join(t.split())) for n, t in paras]
    if not paras:
        return None
    day = next(((n, t) for n, t in paras if n in ("TODAY", "THIS AFTERNOON", "REST OF TODAY")), None)
    night = next(((n, t) for n, t in paras if n in ("TONIGHT", "REST OF TONIGHT")), None)
    if not day or not night:
        return None

    def temp(t, word):
        """'Highs 46 to 52', 'Lows in the mid 30s', 'Highs in the upper 40s to mid 50s', 'Lows around 36'."""
        m = re.search(word + r"s?\b([^.]*)", t, re.I)
        found = re.findall(r"(?:(lower|mid|upper) )?(\d{2,3})(s?)", m.group(1), re.I) if m else []
        vals = []
        for part, n, decade in found[:2]:
            n = int(n)
            vals.append(n + {"lower": 2, "mid": 5, "upper": 8}.get(part.lower(), 5) if decade else n)
        if not vals:
            return None, None
        return round(sum(vals) / len(vals)), [min(vals), max(vals)]

    def chance(t):
        """The stated percent; without one, the Weather Service's own scale for the wording."""
        r = re.findall(r"(\d+) percent", t)
        if r:
            return max(map(int, r))
        t = t.lower()
        if not re.search(r"\b(rain|showers|snow|drizzle)\b", t):
            return 0
        return 20 if "slight chance" in t else 40 if "chance" in t else 60 if "likely" in t else 80

    hi, hr = temp(day[1], "High")
    lo, lr = temp(night[1], "Low")
    if hi is None or lo is None:
        return None
    return {
        "src": "zone", "issued": issued.group(0) if issued else None,
        "hi": hi, "lo": lo, "hi_range": hr, "lo_range": lr,
        "pop": max(chance(day[1]), chance(night[1])),
        "sky": day[1].split(".")[0], "sky_night": night[1].split(".")[0],
        "text": f"{day[1]} Tonight: {night[1]}", "qpf": None, "snow": None,
    }


def observations(station, network, months):
    rows = {}
    for y, m in months:
        url = (f"https://mesonet.agron.iastate.edu/api/1/daily.json?station={station}"
               f"&network={network}&year={y}&month={m}")
        try:
            data = json.loads(get(url, accept="application/json")).get("data", [])
        except RuntimeError as e:
            print("observations:", e)
            continue
        for r in data:
            rows[r["date"]] = r
    return rows


def num(x):
    if x is None or x == "M":
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ───────────────────────────── scoring ─────────────────────────────
def score_day(fc, obs):
    out = {}
    if obs.get("hi") is not None:
        out["hi_off"] = round(obs["hi"] - fc["hi"])
        out["hi_ok"] = abs(out["hi_off"]) <= TEMP_OK
    if obs.get("lo") is not None:
        out["lo_off"] = round(obs["lo"] - fc["lo"])
        out["lo_ok"] = abs(out["lo_off"]) <= TEMP_OK
    if obs.get("precip") is not None:
        wet = obs["precip"] >= WET
        if fc["pop"] >= RAIN_CALL:
            out["rain"] = "called" if wet else "false alarm"
        elif fc["pop"] <= DRY_CALL:
            out["rain"] = "called" if not wet else "surprise"
        else:
            out["rain"] = "toss-up"
    return out


def tally(days):
    t = {"hi": [0, 0], "lo": [0, 0], "rain": [0, 0], "hi_bias": [], "days": 0}
    for d in days.values():
        s = d.get("score")
        if not s:
            continue
        t["days"] += 1
        for k in ("hi", "lo"):
            if f"{k}_ok" in s:
                t[k][1] += 1
                t[k][0] += s[f"{k}_ok"]
        if "hi_off" in s:
            t["hi_bias"].append(s["hi_off"])
        if s.get("rain") in ("called", "false alarm", "surprise"):
            t["rain"][1] += 1
            t["rain"][0] += s["rain"] == "called"
    hits = t["hi"][0] + t["lo"][0] + t["rain"][0]
    calls = t["hi"][1] + t["lo"][1] + t["rain"][1]
    t["avg"] = hits / calls if calls else None
    t["calls"], t["hits"] = calls, hits
    b = t.pop("hi_bias")
    t["hi_bias"] = sum(b) / len(b) if b else None
    return t


def find_storms(ledger):
    """A storm is a run of days with measured rain (at least 0.10 in each), at least 0.50 in all.
    Named storms in ledger['storms'] keep their names and their recorded forecast."""
    days = ledger["days"]
    wet = sorted(d for d, v in days.items() if (v.get("obs") or {}).get("precip", 0) and v["obs"]["precip"] >= 0.10)
    runs, cur = [], []
    for d in wet:
        if cur and dt.date.fromisoformat(d) - dt.date.fromisoformat(cur[-1]) > dt.timedelta(days=1):
            runs.append(cur); cur = []
        cur.append(d)
    if cur:
        runs.append(cur)
    named = {s["id"]: s for s in ledger.get("storms", [])}
    storms = []
    for s in named.values():
        storms.append(dict(s))
    for r in runs:
        if any(s["start"] <= r[0] <= s["end"] or s["start"] <= r[-1] <= s["end"] for s in storms):
            continue
        storms.append({"id": f"storm-{r[0]}", "name": None, "start": r[0], "end": r[-1]})
    for s in storms:
        span = [d for d in days if s["start"] <= d <= s["end"]]
        got = [days[d]["obs"]["precip"] for d in span if (days[d].get("obs") or {}).get("precip") is not None]
        s["fell"] = round(sum(got), 2) if got else None
        s["complete"] = len(got) == (dt.date.fromisoformat(s["end"]) - dt.date.fromisoformat(s["start"])).days + 1
        if s.get("fc_lo") is None:
            # the forecast from the morning before the first wet day, else that morning's
            before = (dt.date.fromisoformat(s["start"]) - dt.timedelta(days=1)).isoformat()
            for d in (before, s["start"]):
                nxt = (days.get(d, {}).get("fc") or {}).get("qpf_next")
                if nxt:
                    tot = sum(v for k, v in nxt.items() if s["start"] <= k <= s["end"])
                    s["fc_lo"] = s["fc_hi"] = round(tot, 2)
                    s["fc_src"] = f"Weather Service gridded rain total, recorded the morning of {pretty(d, short=True)}"
                    break
        lo, hi = s.get("fc_lo"), s.get("fc_hi")
        if s["fell"] is not None and lo is not None and s["complete"]:
            slack = max(0.25, 0.25 * (hi or lo))
            s["verdict"] = ("on the mark" if lo - slack <= s["fell"] <= hi + slack
                            else "wetter than forecast" if s["fell"] > hi else "drier than forecast")
    return sorted(storms, key=lambda s: s["start"], reverse=True)


# ───────────────────────────── words ─────────────────────────────
def pretty(d, short=False):
    d = dt.date.fromisoformat(d) if isinstance(d, str) else d
    if short:
        return d.strftime("%a., %b. ") + str(d.day)
    return d.strftime("%A, %B ") + str(d.day)


def avg_str(a):
    return "n/a" if a is None else (f"{a:.3f}"[1:] if a < 1 else "1.000")


def inches(x):
    if x is None:
        return "n/a"
    if 0 < x < WET:
        return "trace"
    return f"{x:.2f}\u2033"


def esc(s):
    return html.escape(str(s), quote=True)


# ───────────────────────────── drawing ─────────────────────────────
INK, PAPER, PANEL, RED, GOLD, RAIN, RULE = "#201c13", "#f0ead9", "#e7e0cb", "#7e2a18", "#c8962e", "#3f6079", "#9c927a"
DARK = {"ink": "#e6dfcc", "paper": "#17150f", "panel": "#201d14", "red": "#d08a6a", "rain": "#8fb0c8", "rule": "#5d5440", "gold": "#d9a640"}


def svg_style(standalone):
    """Colors as classes so the card follows the reader's light or dark setting even as an <img>."""
    light = f".ink{{fill:{INK}}}.paper{{fill:{PAPER}}}.panel{{fill:{PANEL}}}.red{{fill:{RED}}}.gold{{fill:{GOLD}}}.rain{{fill:{RAIN}}}.rule{{fill:{RULE}}}" \
            f".sk{{stroke:{INK}}}.sr{{stroke:{RULE}}}.srain{{stroke:{RAIN}}}.sred{{stroke:{RED}}}.spaper{{stroke:{PAPER}}}"
    dark = (f".ink{{fill:{DARK['ink']}}}.paper{{fill:{DARK['paper']}}}.panel{{fill:{DARK['panel']}}}.red{{fill:{DARK['red']}}}"
            f".gold{{fill:{DARK['gold']}}}.rain{{fill:{DARK['rain']}}}.rule{{fill:{DARK['rule']}}}"
            f".sk{{stroke:{DARK['ink']}}}.sr{{stroke:{DARK['rule']}}}.srain{{stroke:{DARK['rain']}}}.sred{{stroke:{DARK['red']}}}.spaper{{stroke:{DARK['paper']}}}")
    fonts = "text{font-family:NB,Besley,Georgia,serif;font-weight:800}.disp{font-family:NG,Georgia,serif;font-weight:900}"
    if standalone:
        return f"<style>{light}{fonts}@media (prefers-color-scheme:dark){{{dark}}}</style>"
    return f"<style>{fonts}</style>"


def ledger_chart(ledger, n=14, w=640, h=210, x0=0, y0=0, standalone=True):
    """Forecast vs. fact, day by day: a hollow bar from the forecast low to high,
    a solid bar for what the thermometer did, a drop for measured rain."""
    days = ledger["days"]
    keys = sorted(days)[-n:]
    if not keys:
        return ""
    vals = []
    for k in keys:
        f, o = days[k].get("fc") or {}, days[k].get("obs") or {}
        vals += [v for v in (f.get("hi"), f.get("lo"), o.get("hi"), o.get("lo")) if v is not None]
    lo_t = math.floor((min(vals) - 4) / 10) * 10
    hi_t = math.ceil((max(vals) + 4) / 10) * 10
    top, bot = y0 + 18, y0 + h - 46
    y = lambda t: bot - (t - lo_t) / (hi_t - lo_t) * (bot - top)  # noqa: E731
    left, right = x0 + 34, x0 + w - 8
    step = (right - left) / n
    out = []
    for t in range(lo_t, hi_t + 1, 10):
        out.append(f'<line x1="{left}" x2="{right}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="sr" stroke-width="0.8" stroke-dasharray="2 3"/>')
        out.append(f'<text x="{left - 6}" y="{y(t) + 4:.1f}" text-anchor="end" font-size="11" class="ink" opacity=".75">{t}°</text>')
    for i, k in enumerate(keys):
        cx = left + step * (n - len(keys) + i) + step / 2
        f, o, s = days[k].get("fc") or {}, days[k].get("obs") or {}, days[k].get("score") or {}
        bw = min(16, step * 0.42)
        if f:
            out.append(f'<rect x="{cx - bw / 2 - 3:.1f}" y="{y(f["hi"]):.1f}" width="{bw + 6:.1f}" height="{max(2, y(f["lo"]) - y(f["hi"])):.1f}" rx="3" fill="none" class="sk" stroke-width="1.6" stroke-dasharray="3 2"/>')
        if o.get("hi") is not None and o.get("lo") is not None:
            cls = "ink" if (s.get("hi_ok", True) and s.get("lo_ok", True)) else "red"
            out.append(f'<rect x="{cx - bw / 2 + 1:.1f}" y="{y(o["hi"]):.1f}" width="{bw - 2:.1f}" height="{max(2, y(o["lo"]) - y(o["hi"])):.1f}" rx="2" class="{cls}"/>')
        pr = o.get("precip")
        if pr is not None and pr >= WET:
            r = 3 + min(6, pr * 4)
            dy = bot + 20
            out.append(f'<path d="M{cx:.1f},{dy - r * 1.9:.1f} C{cx + r * .2:.1f},{dy - r:.1f} {cx + r:.1f},{dy - r * .4:.1f} {cx + r:.1f},{dy:.1f} A{r:.1f},{r:.1f} 0 0 1 {cx - r:.1f},{dy:.1f} C{cx - r:.1f},{dy - r * .4:.1f} {cx - r * .2:.1f},{dy - r:.1f} {cx:.1f},{dy - r * 1.9:.1f}Z" class="rain"/>')
        elif f and f.get("pop", 0) >= RAIN_CALL and not o:
            out.append(f'<text x="{cx:.1f}" y="{bot + 24}" text-anchor="middle" font-size="13" class="rain">?</text>')
        d = dt.date.fromisoformat(k)
        out.append(f'<text x="{cx:.1f}" y="{y0 + h - 6}" text-anchor="middle" font-size="10.5" class="ink" opacity=".8">{d.strftime("%a")[0]}{d.day}</text>')
    return "\n".join(out)


def umpire(x, y, k=1.0):
    """The Nugget's own rain gauge, sworn in as umpire. Drawn in a 200 x 200 box, in fixed
    daylight colors on his own gold medallion so he reads the same in dark mode."""
    rays = "".join(
        f'<path d="M100 100 L{100 + 97 * math.cos(math.radians(a - 5)):.1f} {100 + 97 * math.sin(math.radians(a - 5)):.1f} '
        f'L{100 + 97 * math.cos(math.radians(a + 5)):.1f} {100 + 97 * math.sin(math.radians(a + 5)):.1f} Z" fill="#dcb869" stroke="none"/>'
        for a in range(0, 360, 20))
    return f"""<g transform="translate({x} {y}) scale({k})"><g fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">
<circle cx="100" cy="100" r="97" fill="{PAPER}"/>{rays}<circle cx="100" cy="100" r="97"/>
<path d="M26 163 H174" stroke-width="2.5"/>
<path d="M90 140 L82 158 M112 140 L120 158" stroke-width="6"/>
<ellipse cx="73" cy="160" rx="14" ry="7" fill="{INK}"/><ellipse cx="129" cy="160" rx="14" ry="7" fill="{INK}"/>
<ellipse cx="69" cy="157" rx="3" ry="1.5" fill="{PAPER}" stroke="none"/><ellipse cx="133" cy="157" rx="3" ry="1.5" fill="{PAPER}" stroke="none"/>
<path d="M80 50 V136 Q80 144 88 144 H114 Q122 144 122 136 V50 Z" fill="#fbf8ee"/>
<path d="M82 110 Q91 104 101 110 T120 110 V135 Q120 142 113 142 H89 Q82 142 82 135 Z" fill="{RAIN}" stroke="none"/>
<path d="M82 110 Q91 104 101 110 T120 110" stroke-width="2.5"/>
<path d="M122 96 h-9 M122 106 h-6 M122 116 h-9 M122 126 h-6 M122 136 h-9" stroke-width="2"/>
<ellipse cx="94" cy="69" rx="5" ry="9" fill="{INK}" stroke="none"/><ellipse cx="109" cy="69" rx="5" ry="9" fill="{INK}" stroke="none"/>
<path d="M94 69 L99 63 L99.5 70 Z M109 69 L114 63 L114.5 70 Z" fill="#fbf8ee" stroke="none"/>
<path d="M88 57 L97 56 M106 55 L115 57" stroke-width="2.5"/>
<path d="M90 84 Q102 97 114 83 Q102 88 90 84 Z" fill="{RED}" stroke-width="2.5"/>
<path d="M74 50 Q74 26 101 26 Q128 26 128 50 Z" fill="{INK}"/><path d="M72 50 Q101 42 130 50 Q146 53 144 58 Q110 50 72 55 Z" fill="{INK}"/>
<text x="101" y="44" text-anchor="middle" font-size="16" font-weight="800" fill="{PAPER}" stroke="none">N</text>
<path d="M80 92 Q58 98 56 116" stroke-width="5"/>
<g transform="rotate(-12 50 124)"><rect x="30" y="106" width="36" height="44" rx="2" fill="#fbf8ee"/><rect x="40" y="101" width="16" height="8" rx="2" fill="{GOLD}" stroke-width="2.5"/>
<path d="M36 119 l3 3 l5 -7 M36 131 l3 3 l5 -7 M37 139 l6 6 M43 139 l-6 6" stroke-width="2"/><path d="M49 119 h11 M49 131 h11 M49 142 h11" stroke-width="2"/></g>
<circle cx="61" cy="121" r="7.5" fill="#fbf8ee" stroke-width="3"/><path d="M57 119 h6 M57 123 h6" stroke-width="1.6"/>
<path d="M122 90 Q150 94 152 68" stroke-width="5"/><circle cx="153" cy="62" r="9.5" fill="#fbf8ee" stroke-width="3"/>
<path d="M149 55 V38 Q153 33 157 38 V55" fill="#fbf8ee" stroke-width="3"/><path d="M149 63 h6 M149 67 h5" stroke-width="1.6"/>
<path d="M30 62 q-7 10 0 13 q7 -3 0 -13 Z M46 40 q-6 9 0 11.5 q6 -2.500 0 -11.5 Z M172 92 q-6 9 0 11.5 q6 -2.500 0 -11.5 Z" fill="{RAIN}" stroke-width="2.2"/>
</g></g>"""


def font_face():
    def data(name):
        return base64.b64encode((OUT_FONTS / name).read_bytes()).decode()
    return ("@font-face{font-family:NB;src:url(data:font/woff2;base64," + data("besley-800.woff2") + ")}"
            "@font-face{font-family:NG;src:url(data:font/woff2;base64," + data("grenze-title.woff2") + ")}")


def storm_words(st):
    if st.get("fc_lo") is None:
        said = "not recorded"
    elif st["fc_lo"] == st["fc_hi"]:
        said = inches(st["fc_lo"])
    else:
        said = f"{st['fc_lo']:g} to {st['fc_hi']:g}\u2033"
    fell = "on the way" if st.get("fell") is None else inches(st["fell"]) + ("" if st.get("complete") else " so far")
    return st.get("name") or f"Storm of {pretty(st['start'], short=True)}", said, fell


def card_svg(ledger, t, storms):
    """The paper's card. Type is large because a phone shows this at a little over half size."""
    days = ledger["days"]
    scored = [k for k in sorted(days) if days[k].get("score")]
    st = next((s for s in storms if s.get("fc_lo") is not None), None)
    W, H = 640, 566 if st else 446
    k = scored[-1] if scored else None
    if k:
        f, o, s = days[k]["fc"], days[k]["obs"], days[k]["score"]
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">',
         '<title id="t">Keeping Score: the forecast against what happened in Nevada City</title>']
    deg = lambda v: "not read" if v is None else f"{v:.0f}"  # noqa: E731
    desc = (f"{pretty(k)}: forecast high {f['hi']}, got {deg(o.get('hi'))}; low {f['lo']}, got {deg(o.get('lo'))}; "
            f"rain chance {f['pop']} percent, {inches(o.get('precip'))} fell. Season: {t['hits']} of {t['calls']} calls right."
            if k else "The ledger is open. Scores start with the first reading from the town's gauge.")
    p.append(f'<desc id="d">{esc(desc)}</desc>')
    p.append(svg_style(True).replace("<style>", "<style>" + font_face()))
    p.append(f'<rect width="{W}" height="{H}" class="paper"/>')
    p.append(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" fill="none" class="sk" stroke-width="3"/>'
             f'<rect x="9" y="9" width="{W - 18}" height="{H - 18}" fill="none" class="sk" stroke-width="1.5"/>')
    p.append(f'<rect x="9" y="9" width="{W - 18}" height="100" class="ink"/>')
    p.append(f'<text x="{W / 2}" y="66" text-anchor="middle" font-size="62" class="paper disp">Keeping Score</text>')
    p.append(f'<text x="{W / 2}" y="95" text-anchor="middle" font-size="18" letter-spacing="4" class="paper">FORECAST VS. FACT</text>')
    if k:
        p.append(f'<text x="30" y="148" font-size="21" class="red">{esc(pretty(k))}</text>')
        p.append('<text x="190" y="184" text-anchor="middle" font-size="18" letter-spacing="2" class="ink">SAID</text>'
                 '<text x="316" y="184" text-anchor="middle" font-size="18" letter-spacing="2" class="ink">GOT</text>')
        p.append('<line x1="30" x2="378" y1="194" y2="194" class="sk" stroke-width="2"/>')
        rain = s.get("rain")
        got_rain = inches(o.get("precip"))
        rows = [("High", f"{f['hi']}°", "n/a" if o.get("hi") is None else f"{o['hi']:.0f}°", s.get("hi_ok"), 50),
                ("Low", f"{f['lo']}°", "n/a" if o.get("lo") is None else f"{o['lo']:.0f}°", s.get("lo_ok"), 50),
                ("Rain", f"{f['pop']}%", got_rain, None if rain in (None, "toss-up") else rain == "called", 36)]
        for i, (lab, said, got, ok, size) in enumerate(rows):
            yy = 246 + i * 66
            miss = ok is False
            p.append(f'<text x="30" y="{yy - 6}" font-size="22" class="ink">{lab}</text>')
            p.append(f'<text x="190" y="{yy}" text-anchor="middle" font-size="{size}" class="ink">{said}</text>')
            p.append(f'<text x="316" y="{yy}" text-anchor="middle" font-size="{size}" class="{"red" if miss else "ink"}">{got}</text>')
            if ok is not None:   # a check or a cross, so a miss never rests on color alone
                mark = "M386,{0} l7,8 l13,-19" if ok else "M388,{0} l15,-15 M388,{1} l15,15"
                p.append(f'<path d="{mark.format(yy - 12 if ok else yy - 5, yy - 20)}" fill="none" class="{"sk" if ok else "sred"}" stroke-width="4.5" stroke-linecap="round"/>')
            if i < 2:
                p.append(f'<line x1="30" x2="410" y1="{yy + 13}" y2="{yy + 13}" class="sr" stroke-width="1"/>')
        p.append(umpire(430, 120, 0.9))
        p.append(f'<text x="520" y="352" text-anchor="middle" font-size="52" class="red">{avg_str(t["avg"])}</text>')
        p.append(f'<text x="520" y="378" text-anchor="middle" font-size="19" class="ink">batting average</text>')
        p.append(f'<text x="520" y="402" text-anchor="middle" font-size="18" class="ink">{t["hits"]} of {t["calls"]} right</text>')
    else:
        p.append(umpire(28, 142, 1.25))
        for i, (line, cls, size) in enumerate([("The ledger is open", "red", 29), ("We wrote down the", "ink", 23), ("official forecast.", "ink", 23),
                                               ("The town\u2019s rain gauge", "ink", 23), ("gets the last word.", "ink", 23)]):
            p.append(f'<text x="302" y="{208 + i * 34 + (12 if i else 0) + (12 if i > 2 else 0)}" font-size="{size}" class="{cls}">{line}</text>')
    if st:
        name, said, fell = storm_words(st)
        yb = 430
        p.append(f'<rect x="9" y="{yb}" width="{W - 18}" height="{H - yb - 9}" class="panel"/><line x1="9" x2="{W - 9}" y1="{yb}" y2="{yb}" class="sk" stroke-width="3"/>')
        p.append(f'<text x="30" y="{yb + 38}" font-size="26" class="ink">{esc(name)}</text>')
        p.append(f'<text x="30" y="{yb + 70}" font-size="18" letter-spacing="1.5" class="ink">FORECAST</text><text x="{W / 2}" y="{yb + 70}" font-size="18" letter-spacing="1.5" class="ink">FELL</text>')
        p.append(f'<text x="30" y="{yb + 108}" font-size="34" class="ink">{esc(said)}</text><text x="{W / 2}" y="{yb + 108}" font-size="34" class="rain">{esc(fell)}</text>')
    p.append("</svg>")
    return "\n".join(p)


# ───────────────────────────── the page ─────────────────────────────
PAGE_CSS = """
:root{--paper:#f0ead9;--ink:#201c13;--ink-mid:#564e3b;--rule:#9c927a;--rule-soft:#c9c0a8;--panel:#e7e0cb;--red:#7e2a18;--gold:#c8962e;--rain:#3f6079;--display:"Besley","Georgia",serif;--body:"Source Serif 4","Georgia",serif}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--paper:#17150f;--ink:#e6dfcc;--ink-mid:#bdb299;--rule:#5d5440;--rule-soft:#3a362a;--panel:#201d14;--red:#d08a6a;--gold:#d9a640;--rain:#8fb0c8;color-scheme:dark}}
body{background:var(--paper);color:var(--ink);font-family:var(--body);font-size:16.5px;line-height:1.55;margin:0;padding:0 max(16px,env(safe-area-inset-left,0px)) 56px}
.wrap{max-width:720px;margin:0 auto;display:flex;flex-direction:column;gap:26px}
a{color:var(--ink);text-decoration-color:var(--rule);text-underline-offset:3px}a:hover{color:var(--red)}
a:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.skip{position:absolute;left:-9999px}.skip:focus{left:12px;top:12px;background:var(--paper);padding:6px 10px;border:2px solid var(--ink);z-index:9}
.banner{margin-top:26px;text-align:center;font-family:var(--display);font-weight:900;font-size:clamp(12px,3vw,15px);letter-spacing:.3em;text-transform:uppercase;border-top:2px solid var(--ink);border-bottom:2px solid var(--ink);padding:5px 0}
.slab{background:var(--ink);color:var(--paper);text-align:center;padding:18px 14px 16px;border:3px double var(--paper);outline:3px solid var(--ink)}
.slab h1{font-family:"Grenze Gotisch",var(--display);font-weight:900;font-size:clamp(44px,12vw,84px);line-height:.9;margin:0;letter-spacing:.01em}
.slab p{margin:8px 0 0;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.26em;text-transform:uppercase}
.lede{font-size:18px;text-align:center;text-wrap:balance;margin:0}
.kicker{display:flex;align-items:center;gap:14px;margin:0}
.kicker::before,.kicker::after{content:"";height:3px;border-block:1px solid var(--ink);flex:1}
.kicker .label{font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.3em;text-transform:uppercase;white-space:nowrap}
section{display:flex;flex-direction:column;gap:14px}
p{margin:0}
.box{display:grid;grid-template-columns:repeat(4,1fr);border:3px double var(--ink);background:var(--panel)}
.box div{padding:12px 8px 10px;text-align:center;border-left:1px solid var(--rule)}.box div:first-child{border-left:0}
.box b{display:block;font-family:var(--display);font-weight:900;font-size:clamp(28px,7vw,46px);line-height:1}
.box span{display:block;font-family:var(--display);font-size:10.5px;letter-spacing:.18em;text-transform:uppercase;margin-top:6px}
.box small{display:block;font-size:12.5px;color:var(--ink-mid);margin-top:2px}
.box .avg b{color:var(--red)}
@media (max-width:560px){.box{grid-template-columns:1fr 1fr}.box div:nth-child(3){border-left:0}.box div:nth-child(n+3){border-top:1px solid var(--rule)}}
figure{margin:0;border:1px solid var(--rule);padding:10px 8px 6px;background:var(--paper)}
figure svg{display:block;width:100%;height:auto}figure svg text{font-family:var(--display)}.slim{display:none!important}@media (max-width:560px){.wide{display:none!important}.slim{display:block!important}}
figcaption{font-size:13px;color:var(--ink-mid);text-align:center;margin-top:4px}
.key{display:inline-block;width:14px;height:10px;vertical-align:-1px;margin:0 4px 0 10px}
.key.f{border:1.6px dashed var(--ink)}.key.o{background:var(--ink)}.key.m{background:var(--red)}
.ink{fill:var(--ink)}.paper{fill:var(--paper)}.panel{fill:var(--panel)}.red{fill:var(--red)}.rain{fill:var(--rain)}.gold{fill:var(--gold)}.rule{fill:var(--rule)}
.sk{stroke:var(--ink)}.sr{stroke:var(--rule)}.srain{stroke:var(--rain)}.sred{stroke:var(--red)}
.tbl{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14.5px}
caption{text-align:left;font-family:var(--display);font-weight:800;font-size:15px;padding-bottom:6px}
th,td{padding:7px 6px;border-bottom:1px solid var(--rule-soft);text-align:center;white-space:nowrap}
th{font-family:var(--display);font-size:11px;letter-spacing:.12em;text-transform:uppercase;border-bottom:2px solid var(--ink);font-weight:800}
td:first-child,th:first-child{text-align:left}tbody th{font-family:var(--body);font-size:14.5px;letter-spacing:0;text-transform:none;font-weight:400;border-bottom:1px solid var(--rule-soft)}
td.miss{color:var(--red);font-weight:700}td.hit{font-weight:700}
.storm{border:3px double var(--ink);padding:14px 16px;background:var(--panel);display:grid;grid-template-columns:1fr 1fr;gap:8px 18px}
.storm h3{font-family:var(--display);font-weight:900;font-size:22px;line-height:1.15;margin:0;grid-column:1/-1}
.storm .w,.storm .v{grid-column:1/-1;color:var(--ink-mid);font-size:14.5px}.storm .w{margin-top:-6px}.storm .v{font-style:italic}
.storm .n{display:block;font-family:var(--display);font-weight:900;font-size:clamp(23px,6.4vw,36px);line-height:1.1}
.storm .n.r{color:var(--rain)}
.storm .l{font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-family:var(--display)}
.open{display:grid;grid-template-columns:auto 1fr;gap:18px;align-items:center}.open svg{width:clamp(110px,30vw,170px);height:auto;display:block}
.open p{font-size:18px}.open b{display:block;font-family:var(--display);font-weight:900;font-size:clamp(22px,6vw,32px);line-height:1.1;color:var(--red);margin-bottom:6px}
.notebox{border:1px solid var(--rule);background:var(--panel);padding:12px 14px;font-size:14.5px}
.notebox p+p{margin-top:8px}
.src{font-size:13px;color:var(--ink-mid);font-style:italic}
.back{display:block;text-align:center;font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.14em;text-transform:uppercase;border:2px solid var(--ink);padding:8px 10px;text-decoration:none}
.back:hover{background:var(--panel);color:var(--red)}
footer{border-top:3px double var(--ink);padding-top:14px;font-size:13px;color:var(--ink-mid);text-align:center;font-family:var(--display)}
.stars{text-align:center;letter-spacing:1.2em;color:var(--ink-mid);font-size:13px;margin:0;padding-left:1.2em}
@media (prefers-reduced-motion:no-preference){.box b{animation:ink .9s ease-out both}@keyframes ink{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}}
"""

CSP = ("default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; frame-src 'none'; "
       "object-src 'none'; base-uri 'self'; form-action 'none'")


def rain_cell(fc, obs, s):
    said = f"{fc['pop']}%"
    got = inches(obs.get("precip")) if obs else "…"
    verdict = s.get("rain")
    cls = "miss" if verdict in ("false alarm", "surprise") else ("hit" if verdict == "called" else "")
    return said, got, cls, verdict or ""


def page_html(ledger, t, storms, updated):
    days = ledger["days"]
    keys = sorted(days, reverse=True)
    bias = t["hi_bias"]
    bias_txt = ("" if bias is None or abs(bias) < 1 else
                f" Highs have run {abs(bias):.0f}° {'warmer' if bias > 0 else 'cooler'} than forecast, on average.")
    rows = []
    for k in keys:
        f, o, s = days[k].get("fc"), days[k].get("obs") or {}, days[k].get("score") or {}
        if not f:
            continue
        rs, rg, rcls, rv = rain_cell(f, o, s)
        def cell(key, said):  # noqa: E306
            got = o.get(key)
            if got is None:
                return f"<td>{said}°</td><td>…</td>"
            ok = s.get(f"{key}_ok")
            return f'<td>{said}°</td><td class="{"hit" if ok else "miss"}">{got:.0f}°{"" if ok else f" ({s[key + "_off"]:+d})"}</td>'
        star = "*" if o.get("src") == "KGOO" else ""
        rows.append(f"<tr><th scope=\"row\">{esc(pretty(k, short=True))}{star}</th>{cell('hi', f['hi'])}{cell('lo', f['lo'])}"
                    f"<td>{rs}</td><td class=\"{rcls}\">{rg}</td><td>{esc(f.get('sky', ''))}</td></tr>")
    storm_html = []
    for st in storms:
        name, said, fell = storm_words(st)
        when = pretty(st["start"], short=True) + ("" if st["start"] == st["end"] else " to " + pretty(st["end"], short=True))
        note = " ".join(x for x in (st.get("fc_src") and st["fc_src"].rstrip(".") + ".",
                                    st.get("verdict") and f"Verdict: {st['verdict']}.") if x)
        storm_html.append(
            f'<div class="storm"><h3>{esc(name)}</h3><p class="w">{esc(when)}</p>'
            f'<p><span class="l">Forecast</span><span class="n">{esc(said)}</span></p>'
            f'<p><span class="l">Fell</span><span class="n r">{esc(fell)}</span></p>'
            + (f'<p class="v">{esc(note)}</p>' if note else "") + "</div>")
    upd = updated.strftime("%-I:%M %p, %A, %B %-d")
    lede = ("Every morning the Nugget writes down the National Weather Service forecast for Nevada City. "
            "Then the town's own rain gauge and thermometer report what really happened. "
            "Right or wrong, we print both.")
    if t["calls"]:
        days_txt = f"{t['days']} day{'s' if t['days'] != 1 else ''} scored since {pretty(min(days))}."
        box = (f'<div class="box" role="group" aria-label="Season box score">'
               f'<div class="avg"><b>{avg_str(t["avg"])}</b><span>Batting</span><small>{t["hits"]} of {t["calls"]} calls</small></div>'
               f'<div><b>{t["hi"][0]}/{t["hi"][1]}</b><span>Highs</span><small>within {TEMP_OK}°</small></div>'
               f'<div><b>{t["lo"][0]}/{t["lo"][1]}</b><span>Lows</span><small>within {TEMP_OK}°</small></div>'
               f'<div><b>{t["rain"][0]}/{t["rain"][1]}</b><span>Rain calls</span><small>toss-ups not counted</small></div></div>'
               f'<p class="src">{days_txt}{esc(bias_txt)} Updated {esc(upd)}.</p>')
    else:
        box = (f'<div class="open"><svg viewBox="0 0 200 200" role="img" aria-label="A cartoon rain gauge in an umpire cap, holding a scorecard and raising one finger">{umpire(0, 0)}</svg>'
               f'<p><b>The ledger is open.</b>The forecast is written down below. The first score goes up when the town\'s gauge has been read.</p></div>')
    # fourteen days across a phone is too fine to read, so phones get the last seven
    chart = "" if not t["days"] else "".join(
        f'<svg class="{c}" viewBox="0 0 {w} 230" role="img" aria-label="{n} day chart of forecast and measured temperatures and rain. Every number is in the table below.">'
        f'{ledger_chart(ledger, n=n, w=w, h=230)}</svg>' for c, n, w in (("wide", 14, 680), ("slim", 7, 350)))
    chart_section = "" if not chart else f"""<section aria-labelledby="k2">
<h2 class="kicker" id="k2"><span class="label">Lately</span></h2>
<figure>{chart}
<figcaption><span class="key f"></span>Forecast, low to high <span class="key o"></span>What happened <span class="key m"></span>Off by more than {TEMP_OK}°. Bigger drops, more rain.</figcaption>
</figure>
</section>
"""
    airport = "*" in "".join(rows)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="description" content="Keeping Score: the National Weather Service forecast for Nevada City, printed next to what the town's rain gauge and thermometer measured. Day by day, storm by storm.">
<meta property="og:title" content="Keeping Score: Forecast vs. Fact">
<meta property="og:description" content="What the forecast said for Nevada City, next to what really happened.">
<meta property="og:image" content="https://nevadacitynugget.com/og-image.png">
<meta property="og:url" content="https://nevadacitynugget.com/weather/scorecard.html">
<link rel="canonical" href="https://nevadacitynugget.com/weather/scorecard.html">
<link rel="icon" href="/favicon.ico?v=2" sizes="32x32">
<link rel="icon" href="/favicon.svg?v=2" type="image/svg+xml">
<title>Keeping Score: Forecast vs. Fact · Nevada City Nugget</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Besley:ital,wght@0,400;0,600;0,800;0,900;1,400;1,600&amp;family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&amp;family=Grenze+Gotisch:wght@800;900&amp;display=swap">
<style>{PAGE_CSS}</style>
</head>
<body>
<a class="skip" href="#score">Skip to the box score</a>
<main class="wrap">
<p class="banner"><a href="/" style="text-decoration:none">Nevada City Nugget</a> · The Weather Desk</p>
<div class="slab"><h1>Keeping Score</h1><p>Forecast vs. Fact · Nevada City, Cal.</p></div>
<p class="lede">{lede}</p>

<section id="score" aria-labelledby="k1">
<h2 class="kicker" id="k1"><span class="label">The Box Score</span></h2>
{box}
</section>

{chart_section}
<section aria-labelledby="k3">
<h2 class="kicker" id="k3"><span class="label">The Storm Ledger</span></h2>
{''.join(storm_html) or '<p>No storms on the books yet.</p>'}
</section>

<section aria-labelledby="k4">
<h2 class="kicker" id="k4"><span class="label">Day by Day</span></h2>
<div class="tbl" role="region" aria-label="Day by day table" tabindex="0"><table>
<caption>What the forecast said, and what happened</caption>
<thead><tr><th scope="col">Day</th><th scope="col">High said</th><th scope="col">Got</th><th scope="col">Low said</th><th scope="col">Got</th><th scope="col">Rain chance</th><th scope="col">Fell</th><th scope="col">Sky said</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table></div>
<p class="src">… means the gauge reading is not in yet. A day fills in after the next day's reading. Red with a plus or minus is a miss, and by how many degrees.{" * Read at the Nevada County Air Park, because the observer's report was missing." if airport else ""}</p>
</section>

<section aria-labelledby="k5">
<h2 class="kicker" id="k5"><span class="label">How We Keep Score</span></h2>
<div class="notebox">
<p><b>The forecast.</b> Each morning we record the National Weather Service forecast for downtown Nevada City: the day's high, the night's low, the chance of rain, and the Weather Service's own rain and snow totals for the week ahead. Once a day is written down it is never changed.</p>
<p><b>What happened.</b> The Weather Service's cooperative weather observer in Nevada City reads a thermometer and rain gauge once a day, late morning or early afternoon, and the reading goes into the national record. A reading covers the 24 hours before it, so we match each day's forecast with the next day's reading, which holds the afternoon high, the night's low and the rain in between. When the observer's reading is missing, we use the Nevada County Air Park weather station and mark the day with a star.</p>
<p><b>The rules.</b> A high or low is on the mark within {TEMP_OK} degrees. A chance of rain of {RAIN_CALL} percent or more is a call for rain, and it is right if at least a hundredth of an inch falls. {DRY_CALL} percent or less is a call for a dry day. Anything in between is a toss-up and not scored. The batting average is every right call divided by every call. A storm's forecast is the Weather Service's rain total for it, as written down no later than the morning it began, and it is on the mark if the gauge lands within a quarter of it, or a quarter inch, whichever is more.</p>
<p><b>Why.</b> The Nugget prints the Weather Service's forecast, never one of its own. Keeping score is how readers can see for themselves how far to trust it, especially in a big storm.</p>
</div>
<p class="src">Sources: National Weather Service forecast for Nevada City (<a href="https://forecast.weather.gov/MapClick.php?lat={LAT}&amp;lon={LON}" target="_blank" rel="noopener">forecast.weather.gov</a>); NWS cooperative observer, Nevada City, and Nevada County Air Park station, through the <a href="https://mesonet.agron.iastate.edu/sites/site.php?station=NVDC1&amp;network=CA_COOP" target="_blank" rel="noopener">Iowa Environmental Mesonet</a>.</p>
</section>

<a class="back" href="/weather/">Back to the Hour by Hour weather</a>
<a class="back" href="/">Back to today's paper</a>
<p class="stars" aria-hidden="true">★ ★ ★</p>
<footer>Nevada City Nugget · Write the Nugget: <a href="mailto:news@nevadacitynugget.com">news@nevadacitynugget.com</a></footer>
</main>
</body>
</html>
"""


# ───────────────────────────── main ─────────────────────────────
def load():
    if LEDGER.exists():
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    return {"_about": "Keeping Score ledger. Forecasts are recorded once and never rewritten.", "days": {}, "storms": []}


def update(ledger, now):
    today = now.date().isoformat()
    days = ledger["days"]
    if 4 <= now.hour < 12 and not (days.get(today) or {}).get("fc"):
        fc = None
        try:
            fc = forecast_point(today)
        except RuntimeError as e:
            print("point forecast:", e)
        if not fc:
            try:
                fc = forecast_zone(today)
            except RuntimeError as e:
                print("zone forecast:", e)
        if fc:
            fc["captured"] = now.isoformat(timespec="minutes")
            days.setdefault(today, {})["fc"] = fc
            print(f"recorded forecast for {today}: hi {fc['hi']} lo {fc['lo']} pop {fc['pop']} ({fc['src']})")
    # observations for every forecast day not yet complete (last 40 days)
    need = [d for d, v in days.items() if v.get("fc") and not (v.get("obs") or {}).get("final")
            and d >= (now.date() - dt.timedelta(days=40)).isoformat() and d < today]
    if need:
        months = sorted({(dt.date.fromisoformat(d).year, dt.date.fromisoformat(d).month) for d in need}
                        | {(now.year, now.month)})
        coop = observations(COOP[0], COOP[1], months)
        asos = None
        for d in need:
            nxt = (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
            r = coop.get(nxt)
            obs = None
            if r and num(r.get("max_tmpf")) is not None and num(r.get("min_tmpf")) is not None:
                obs = {"src": COOP[0], "report": nxt, "hi": num(r["max_tmpf"]), "lo": num(r["min_tmpf"]),
                       "precip": num(r.get("precip")), "snow": num(r.get("snow")), "final": num(r.get("precip")) is not None}
            elif dt.date.fromisoformat(d) <= now.date() - dt.timedelta(days=3):
                # observer silent for two days: use the airport's calendar-day record
                if asos is None:
                    asos = observations(ASOS[0], ASOS[1], months)
                a = asos.get(d)
                if a and num(a.get("max_tmpf")) is not None:
                    obs = {"src": "KGOO", "report": d, "hi": num(a["max_tmpf"]), "lo": num(a.get("min_tmpf")),
                           "precip": num(a.get("precip")), "snow": None, "final": True}
            if obs:
                days[d]["obs"] = obs
                days[d]["score"] = score_day(days[d]["fc"], obs)


def render(ledger, now, before=None):
    """Redraw everything, unless nothing on the ledger changed since the last run."""
    OUT.mkdir(exist_ok=True)
    if not ledger["days"]:
        print("no forecast on the ledger yet, nothing to draw")
        return
    if before is not None and (OUT / "scorecard.html").exists() and before == data_key(ledger):
        print("nothing new on the ledger")
        return
    t = tally(ledger["days"])
    storms = find_storms(ledger)
    ledger["tally"] = t
    ledger["updated"] = now.isoformat(timespec="minutes")
    keep = {k: v for k, v in ledger.items() if k != "storms_view"}
    keep["storms_view"] = storms
    LEDGER.write_text(json.dumps(keep, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    (OUT / "scorecard-card.svg").write_text(card_svg(ledger, t, storms) + "\n", encoding="utf-8")
    (OUT / "scorecard.html").write_text(page_html(ledger, t, storms, now), encoding="utf-8")


def data_key(ledger):
    return json.dumps({"days": ledger["days"], "storms": ledger.get("storms", [])}, sort_keys=True)


def main(argv):
    ledger = load()
    now = now_pt()
    if "--render-only" in argv:
        render(ledger, now)
        return 0
    before = data_key(ledger)
    update(ledger, now)
    render(ledger, now, before)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
