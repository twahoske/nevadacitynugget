"""Weather drawings for the Hour by Hour page and the front-page card (Dec 24, 2026).

Original engraved-style suns, moons, clouds, drops and flakes in the Nugget's 1941 house manner.
With face=True a drawing gets a rubber-hose cartoon face (the big Right Now drawing); without,
it is a plain symbol for the hourly strip. Everything draws in a 100x100 box and is coloured by
class names, so the page can theme it for light and dark and the card can colour it for its ink panel:
  wi-ink (strokes and faces), wi-sun, wi-moon, wi-cloud, wi-dark (storm cloud), wi-rain, wi-snow,
  wi-bolt, wi-cheek. CSS for each place lives beside the place (hourly_weather.py).
"""
import math

KINDS = ("clear", "partly", "mostly", "cloudy", "rain", "showers", "snow", "mix",
         "thunder", "fog", "wind", "haze")


def kind_from_icon(url, short=""):
    """Pick a drawing from an api.weather.gov icon URL such as
    https://api.weather.gov/icons/land/night/rain,40?size=small (first condition wins)."""
    code = ""
    if url:
        tail = url.split("?")[0].rstrip("/").split("/")
        # .../land/day/bkn/rain,30 -> the first condition after day|night
        for i, part in enumerate(tail):
            if part in ("day", "night") and i + 1 < len(tail):
                code = tail[i + 1].split(",")[0]
                break
    s = (short or "").lower()
    table = {
        "skc": "clear", "few": "clear", "hot": "clear", "cold": "clear",
        "sct": "partly", "bkn": "mostly", "ovc": "cloudy",
        "rain": "rain", "rain_showers": "showers", "rain_showers_hi": "showers",
        "snow": "snow", "blizzard": "snow",
        "rain_snow": "mix", "rain_sleet": "mix", "snow_sleet": "mix", "sleet": "mix",
        "fzra": "mix", "rain_fzra": "mix", "snow_fzra": "mix",
        "tsra": "thunder", "tsra_sct": "thunder", "tsra_hi": "thunder",
        "tornado": "thunder", "hurricane": "thunder", "tropical_storm": "thunder",
        "fog": "fog", "smoke": "haze", "haze": "haze", "dust": "haze",
    }
    if code.startswith("wind_"):
        return "wind"
    k = table.get(code)
    if k:
        return k
    # Fall back on the words when the icon is missing or new.
    for word, k in (("thunder", "thunder"), ("snow", "snow"), ("sleet", "mix"), ("freezing", "mix"),
                    ("shower", "showers"), ("rain", "rain"), ("drizzle", "rain"), ("fog", "fog"),
                    ("smoke", "haze"), ("haze", "haze"), ("wind", "wind"), ("overcast", "cloudy"),
                    ("mostly cloudy", "mostly"), ("partly", "partly"), ("cloudy", "cloudy"), ("mist", "fog"), ("fair", "clear"),
                    ("clear", "clear"), ("sunny", "clear")):
        if word in s:
            return k
    return "cloudy"


def _f(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def _cloud(cx, cy, s, fill="wi-cloud", shade=True):
    """A puffy cloud centred near (cx, cy), scale s (1 = 64 wide). Outline of the union drawn
    by stroking every lobe thick in ink, then filling them all on top."""
    lobes = [(-16, 2, 13), (0, -8, 18), (16, 2, 12), (-6, 4, 14)]
    base = (-29, 2, 58, 14, 7)  # x, y, w, h, r
    def shapes(cls, extra=""):
        out = [f'<circle class="{cls}" cx="{_f(cx + dx * s)}" cy="{_f(cy + dy * s)}" r="{_f(r * s)}"{extra}/>'
               for dx, dy, r in lobes]
        x, y, w, h, r = base
        out.append(f'<rect class="{cls}" x="{_f(cx + x * s)}" y="{_f(cy + y * s)}" width="{_f(w * s)}" '
                   f'height="{_f(h * s)}" rx="{_f(r * s)}"{extra}/>')
        return "".join(out)
    sw = _f(6 * s)
    hatch = (f'<path class="wi-hatch" d="M{_f(cx + 6 * s)} {_f(cy + 12 * s)}h{_f(16 * s)}'
             f'M{_f(cx + 14 * s)} {_f(cy + 7.5 * s)}h{_f(10 * s)}"/>')
    if not shade:
        hatch = ""
    return (f'<g>{shapes("wi-ink", f" stroke-width=\"{sw}\"")}'.replace('class="wi-ink"', 'class="wi-ol"')
            + shapes(fill) + hatch + "</g>")


def _sun(cx, cy, r, rays=True):
    out = []
    if rays:
        for i in range(12):
            a = i * math.pi / 6
            long_ = 1.75 if i % 2 == 0 else 1.5
            x1, y1 = cx + math.cos(a) * r * 1.22, cy + math.sin(a) * r * 1.22
            x2, y2 = cx + math.cos(a) * r * long_, cy + math.sin(a) * r * long_
            out.append(f'<path class="wi-ray" d="M{_f(x1)} {_f(y1)}L{_f(x2)} {_f(y2)}"/>')
    out.append(f'<circle class="wi-sun" cx="{_f(cx)}" cy="{_f(cy)}" r="{_f(r)}"/>')
    # engraved hatching on the lower right, the woodcut touch
    out.append(f'<path class="wi-hatch" d="M{_f(cx + r * .2)} {_f(cy + r * .78)}A{_f(r * .82)} {_f(r * .82)} 0 0 0 '
               f'{_f(cx + r * .78)} {_f(cy + r * .2)}"/>')
    return "".join(out)


def _moon(cx, cy, r):
    # A crescent opening to the right: outer arc, inner arc.
    top = (cx + r * .35, cy - r * .94)
    bot = (cx + r * .35, cy + r * .94)
    return (f'<path class="wi-moon" d="M{_f(top[0])} {_f(top[1])}A{_f(r)} {_f(r)} 0 1 0 {_f(bot[0])} {_f(bot[1])}'
            f'A{_f(r * .78)} {_f(r * .78)} 0 0 1 {_f(top[0])} {_f(top[1])}Z"/>')


def _star(x, y, s):
    return (f'<path class="wi-star" d="M{_f(x)} {_f(y - s)}L{_f(x + s * .28)} {_f(y - s * .28)}L{_f(x + s)} {_f(y)}'
            f'L{_f(x + s * .28)} {_f(y + s * .28)}L{_f(x)} {_f(y + s)}L{_f(x - s * .28)} {_f(y + s * .28)}'
            f'L{_f(x - s)} {_f(y)}L{_f(x - s * .28)} {_f(y - s * .28)}Z"/>')


def _drops(xs, y, n_len=12, heavy=False):
    out = []
    for i, x in enumerate(xs):
        yy = y + (i % 2) * 7
        out.append(f'<path class="wi-rain" d="M{_f(x)} {_f(yy)}l-4 {_f(n_len)}"/>')
        if heavy:
            out.append(f'<path class="wi-rain" d="M{_f(x - 6)} {_f(yy + n_len + 5)}l-2.5 7"/>')
    return "".join(out)


def _flake(x, y, s):
    arms = []
    for i in range(3):
        a = i * math.pi / 3 + math.pi / 2
        dx, dy = math.cos(a) * s, math.sin(a) * s
        arms.append(f"M{_f(x - dx)} {_f(y - dy)}L{_f(x + dx)} {_f(y + dy)}")
    d = "".join(arms)
    return (f'<path class="wi-ol" stroke-width="{_f(s * .75)}" d="{d}"/>'
            f'<path class="wi-snow" stroke-width="{_f(s * .32)}" d="{d}"/>')


def _bolt(x, y, s):
    pts = [(0, 0), (12, 0), (5, 13), (13, 13), (-4, 36), (1, 19), (-7, 19)]
    d = "M" + "L".join(f"{_f(x + px * s)} {_f(y + py * s)}" for px, py in pts) + "Z"
    return f'<path class="wi-bolt" d="{d}"/>'


def _face(cx, cy, s, mood):
    """Rubber-hose face: pie-cut eyes, a mouth for the mood, rosy cheeks."""
    ex = 7 * s
    out = []
    if mood in ("sleepy", "content"):
        for sx in (-1, 1):
            out.append(f'<path class="wi-face" d="M{_f(cx + sx * ex - 3.6 * s)} {_f(cy)}q{_f(3.6 * s)} {_f(3.4 * s)} '
                       f'{_f(7.2 * s)} 0"/>')
    else:
        for sx in (-1, 1):
            x = cx + sx * ex
            out.append(f'<ellipse class="wi-eye" cx="{_f(x)}" cy="{_f(cy)}" rx="{_f(2.6 * s)}" ry="{_f(3.6 * s)}"/>')
            out.append(f'<path class="wi-glint" d="M{_f(x + .9 * s)} {_f(cy - 2.6 * s)}l{_f(1.2 * s)} {_f(1.6 * s)}"/>')
        if mood == "grump":
            for sx in (-1, 1):
                x = cx + sx * ex
                out.append(f'<path class="wi-face" d="M{_f(x - sx * 4 * s)} {_f(cy - 7.5 * s)}L{_f(x + sx * 3.4 * s)} {_f(cy - 4.6 * s)}"/>')
    my = cy + 8 * s
    mouths = {
        "smile": f"M{_f(cx - 6 * s)} {_f(my - 1.5 * s)}q{_f(6 * s)} {_f(7 * s)} {_f(12 * s)} 0",
        "content": f"M{_f(cx - 4.5 * s)} {_f(my - 1 * s)}q{_f(4.5 * s)} {_f(4.5 * s)} {_f(9 * s)} 0",
        "sleepy": f"M{_f(cx - 3 * s)} {_f(my)}q{_f(3 * s)} {_f(2.5 * s)} {_f(6 * s)} 0",
        "flat": f"M{_f(cx - 4.5 * s)} {_f(my)}h{_f(9 * s)}",
        "frown": f"M{_f(cx - 5 * s)} {_f(my + 2 * s)}q{_f(5 * s)} {_f(-5 * s)} {_f(10 * s)} 0",
        "grump": f"M{_f(cx - 5.5 * s)} {_f(my + 2 * s)}q{_f(5.5 * s)} {_f(-4.5 * s)} {_f(11 * s)} 0",
    }
    if mood == "blow":
        out.append(f'<circle class="wi-mouth" cx="{_f(cx + 1 * s)}" cy="{_f(my)}" r="{_f(2.6 * s)}"/>')
    else:
        out.append(f'<path class="wi-face" d="{mouths.get(mood, mouths["flat"])}"/>')
    for sx in (-1, 1):
        out.append(f'<circle class="wi-cheek" cx="{_f(cx + sx * 12 * s)}" cy="{_f(cy + 5 * s)}" r="{_f(3.2 * s)}"/>')
    return "".join(out)


def glyph(kind, night=False, face=False):
    """SVG inner markup (no <svg> wrapper) for one weather drawing in a 100x100 box."""
    p = []
    if kind == "clear":
        if night:
            if face:   # a round moon, so the whole face has somewhere to sit
                p.append('<circle class="wi-moon" cx="48" cy="50" r="28"/>'
                         '<path class="wi-hatch" d="M54 72A23 23 0 0 0 70 56M31 33a6 6 0 0 1 9 -4M60 31a4 4 0 1 0 5 5"/>')
            else:
                p.append(_moon(48, 50, 27))
            p.append(_star(80, 26, 6) + _star(84, 62, 4) + _star(20, 22, 3.5))
            if face:
                p.append(_face(48, 49, 1.25, "sleepy"))
        else:
            p.append(_sun(50, 50, 22))
            if face:
                p.append(_face(50, 47, 1.05, "smile"))
    elif kind in ("partly", "mostly"):
        if night:
            p.append(_moon(36, 34, 19) + _star(78, 18, 4.5))
        else:
            p.append(_sun(36, 34, 16))
        p.append(_cloud(58 if kind == "partly" else 54, 62, .9 if kind == "partly" else 1.08, shade=not face))
        if face:
            p.append(_face(56 if kind == "partly" else 52, 61, 1.0, "content"))
    elif kind == "cloudy":
        p.append(_cloud(38, 36, .62, "wi-cloud2", shade=not face))
        p.append(_cloud(54, 58, 1.1, shade=not face))
        if face:
            p.append(_face(50, 56, 1.15, "flat"))
    elif kind in ("rain", "showers"):
        if kind == "showers" and not night:
            p.append(_sun(30, 26, 12))
        p.append(_cloud(52, 40, 1.05, shade=not face))
        p.append(_drops([34, 46, 58, 70], 64, 13, heavy=(kind == "rain")))
        if face:
            p.append(_face(48, 38, 1.1, "frown"))
    elif kind == "snow":
        p.append(_cloud(52, 38, 1.05, shade=not face))
        for x, y, s in ((30, 72, 6.5), (52, 80, 7.5), (74, 70, 6), (41, 92, 4.5), (64, 93, 4.5)):
            p.append(_flake(x, y, s))
        if face:
            p.append(_face(48, 37, 1.1, "content"))
    elif kind == "mix":
        p.append(_cloud(52, 38, 1.05, shade=not face))
        p.append(_drops([34, 62], 64, 13))
        p.append(_flake(48, 78, 6.5) + _flake(74, 86, 5))
        if face:
            p.append(_face(48, 37, 1.1, "flat"))
    elif kind == "thunder":
        p.append(_cloud(52, 38, 1.08, "wi-dark", shade=not face))
        p.append(_bolt(48, 54, 1.05))
        p.append(_drops([28, 74], 62, 12))
        if face:
            p.append(_face(48, 36, 1.1, "grump"))
    elif kind == "fog":
        p.append(_cloud(50, 36, .9, shade=not face))
        for i, y in enumerate((62, 74, 86)):
            x0 = 14 + (i % 2) * 8
            p.append(f'<path class="wi-fog" d="M{x0} {y}q9 -6 18 0t18 0t18 0t18 0"/>')
        if face:
            p.append(_face(48, 35, 1.0, "sleepy"))
    elif kind == "wind":
        if face:
            p.append(_cloud(34, 46, .78, shade=not face))
            p.append(_face(32, 46, .68, "blow"))
            for y, l in ((38, 40), (50, 48), (62, 34)):
                p.append(f'<path class="wi-gust" d="M60 {y}h{l - 12}a6 6 0 1 0 -6 -6"/>')
        else:
            for y, l in ((30, 62), (50, 74), (70, 52)):
                p.append(f'<path class="wi-gust" d="M12 {y}h{l}a8 8 0 1 0 -8 -8"/>')
    elif kind == "haze":
        p.append(_sun(50, 40, 18, rays=not night) if not night else _moon(50, 40, 20))
        for y in (66, 78, 90):
            p.append(f'<path class="wi-fog" d="M14 {y}h72"/>')
    else:
        return glyph("cloudy", night, face)
    return "".join(p)


# Colours for each place. The page passes its CSS variables; the card uses fixed inks.
def street():
    """Broad Street by lamplight: rooftops, the firehouse bell tower and pines, 360x150, ground at the bottom.
    Uses st-far (hills), st-roof (buildings), st-lit (windows)."""
    pine = lambda x, h: (f'<path class="st-roof" d="M{x} {150 - h}l{h * .2:.0f} {h * .36:.0f}h-{h * .1:.0f}l{h * .16:.0f} {h * .3:.0f}'
                         f'h-{h * .1:.0f}l{h * .14:.0f} {h * .34:.0f}H{x - h * .3:.0f}l{h * .14:.0f} -{h * .34:.0f}h-{h * .1:.0f}'
                         f'l{h * .16:.0f} -{h * .3:.0f}h-{h * .1:.0f}Z"/>')
    win = lambda x, y, w=7, h=11: f'<path class="st-lit" d="M{x} {y + h}v-{h - 3}q{w / 2} -5 {w} 0v{h - 3}Z"/>'
    out = ['<path class="st-far" d="M0 104Q50 62 104 84T206 66T300 78T360 58V150H0Z"/>',
           pine(18, 96), pine(44, 70), pine(334, 104), pine(310, 74),
           '<path class="st-roof" d="M58 150V92h3v-5h54v5h3v58Z"/>',
           '<path class="st-roof" d="M118 150V104l27-20 27 20v46Z"/>',
           '<path class="st-roof" d="M172 150V80h5V54h-3l14-22 14 22h-3v26h5v70Z"/><path class="st-roof" d="M187 34V20h2v14Z"/>',
           '<path class="st-lit" d="M182 72V62q6-7 12 0v10Z"/>',
           '<path class="st-roof" d="M204 150V84h-3v-6h72v6h-3v66Z"/>',
           '<path class="st-roof" d="M270 150v-42h40v42Z"/>']
    out += [win(x, 98) for x in (66, 81, 96)] + [win(x, 124, 9, 14) for x in (65, 96)]
    out += [win(141, 104), win(126, 126), win(154, 126), win(184, 94), win(184, 126, 9, 18)]
    out += [win(x, 92) for x in (212, 227, 242, 257)] + [win(x, 120, 10, 15) for x in (211, 254)]
    out += [win(280, 120), win(294, 120)]
    return "".join(out)


def css(scope, ink, paper, cloud, cloud2, dark, sun, moon, rain, snow, cheek):
    s = scope
    return (
        f"{s} .wi-ol{{fill:{ink};stroke:{ink};stroke-linejoin:round}}"
        f"{s} .wi-cloud{{fill:{cloud}}}{s} .wi-cloud2{{fill:{cloud2}}}{s} .wi-dark{{fill:{dark}}}"
        f"{s} .wi-sun{{fill:{sun};stroke:{ink};stroke-width:2.6}}"
        f"{s} .wi-moon{{fill:{moon};stroke:{ink};stroke-width:2.6;stroke-linejoin:round}}"
        f"{s} .wi-star{{fill:{sun};stroke:{ink};stroke-width:1.2;stroke-linejoin:round}}"
        f"{s} .wi-ray{{stroke:{ink};stroke-width:3.2;stroke-linecap:round}}"
        f"{s} .wi-hatch{{fill:none;stroke:{ink};stroke-width:1.6;stroke-linecap:round;opacity:.55}}"
        f"{s} .wi-rain{{stroke:{rain};stroke-width:4;stroke-linecap:round;fill:none}}"
        f"{s} .wi-snow{{stroke:{snow};stroke-linecap:round;fill:none}}"
        f"{s} .wi-ol[stroke-width]{{fill:none;stroke-linecap:round}}"
        f"{s} .wi-bolt{{fill:{sun};stroke:{ink};stroke-width:2.4;stroke-linejoin:round}}"
        f"{s} .wi-fog,{s} .wi-gust{{fill:none;stroke:{ink};stroke-width:3.6;stroke-linecap:round}}"
        f"{s} .wi-face{{fill:none;stroke:{ink};stroke-width:2.4;stroke-linecap:round}}"
        f"{s} .wi-eye,{s} .wi-mouth{{fill:{ink}}}"
        f"{s} .wi-glint{{stroke:{paper};stroke-width:1.2;stroke-linecap:round}}"
        f"{s} .wi-cheek{{fill:{cheek};opacity:.55}}"
    )
