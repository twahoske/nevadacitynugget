#!/usr/bin/env python3
"""Read Aloud: turn the day's lead story into two short MP3s, one per house voice.

Run by .github/workflows/read-aloud.yml after each publish of index.html.

  python3 scripts/read_aloud.py --check    prints "build" or "skip" (no voice engine needed)
  python3 scripts/read_aloud.py            builds the clips if the lead story is new

What it writes (all under audio/, served by GitHub Pages):
  audio/YYYY-MM-DD/lead-<key>-clara.mp3   the lead story read by Clara
  audio/YYYY-MM-DD/lead-<key>-walt.mp3    the same story read by Walt
  audio/YYYY-MM-DD/lead.json              which headline each clip belongs to

The page script (end of the Wire script in index.html) reads lead.json for the date
in the folio and only offers the player when the headline on the page matches, so a
clip never plays under the wrong story. The key is a hash of the story's words: a
rewritten lead (say, in the Evening Edition) gets fresh clips, an unchanged one is skipped.

Voices: Kokoro-82M (Apache 2.0, open source, runs on the Action's own machine, no
account or fee). Clara = Kokoro voice af_heart, Walt = am_michael, both at 0.95 speed,
the same settings as the Dec. 8, 2026 audition the publisher picked from.
Clips older than KEEP_DAYS are pruned so the site stays small.
"""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "audio"
MODELS = Path.home() / ".cache" / "kokoro"
VOICES = {"clara": "af_heart", "walt": "am_michael"}
SPEED = 0.95
KEEP_DAYS = 30
RATE = 24000
KBPS = 40

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def text_of(fragment):
    t = re.sub(r"<[^>]+>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def lead_story(page):
    """Return (iso_date, date_words, section, headline, deck, paragraphs) or None."""
    folio = re.search(r'<[a-z]+ class="folio"[^>]*>(.*?)</(?:p|div)>', page, re.S)
    if not folio:
        return None
    bolds = re.findall(r"<b>(.*?)</b>", folio.group(1), re.S)
    if not bolds:
        return None
    date_words = text_of(bolds[-1])
    m = re.search(r"(" + "|".join(MONTHS) + r")\s+(\d{1,2}),\s*(\d{4})", date_words)
    if not m:
        return None
    iso = dt.date(int(m.group(3)), MONTHS.index(m.group(1)) + 1, int(m.group(2))).isoformat()

    sec = re.search(r'<section id="section-a">(.*?)</section>', page, re.S)
    if not sec:
        return None
    label = re.search(r'class="label">(.*?)</span>', sec.group(1), re.S)
    art = re.search(r"<article[^>]*>(.*?)</article>", sec.group(1), re.S)
    if not art:
        return None
    body = art.group(1)
    h3 = re.search(r"<h3[^>]*>(.*?)</h3>", body, re.S)
    if not h3:
        return None
    deck = re.search(r'<p class="subdeck"[^>]*>(.*?)</p>', body, re.S)
    paras = []
    for pm in re.finditer(r"<p( [^>]*)?>(.*?)</p>", body, re.S):
        attrs = pm.group(1) or ""
        if re.search(r'class="[^"]*\b(meta|subdeck|src|plink|topdesk)\b', attrs):
            continue
        t = text_of(pm.group(2))
        if not t or re.match(r"Sources?:", t):
            continue
        paras.append(t)
    if not paras:
        return None
    return (iso, date_words, text_of(label.group(1)) if label else "", text_of(h3.group(1)),
            text_of(deck.group(1)) if deck else "", paras)


# A street abbreviation that ends a sentence keeps its full stop: "325 Spring St. The agenda".
STREETS = {"St": "Street", "Ave": "Avenue", "Rd": "Road", "Blvd": "Boulevard", "Ln": "Lane", "Ct": "Court"}


def _street(m):
    word = STREETS[m.group(2)]
    if m.group(2) == "St" and not re.match(r"[A-Z0-9]", m.group(1)):
        word = "Saint"  # "on St. Patrick's Day"
    end = "." if re.match(r"\s+[A-Z\"“]", m.string[m.end():]) and word != "Saint" else ""
    return m.group(1) + " " + word + end


def _clock(m):
    """'10 a.m.', '6 PM', '8AM', '11:07 p.m.' -> words Kokoro reads smoothly.

    Kokoro reads 'p.m.' letter by letter with a gap ("p ... m"), so no time leaves
    here with a.m. or p.m. in it (Todd, Dec 20 2026).
    """
    h, mins, half = int(m.group(1)), m.group(2), m.group(3).lower()[0]
    mins = "" if mins in (None, "00") else ":" + mins
    if h == 12 and not mins:
        return "noon" if half == "p" else "midnight"
    if half == "a":
        when = "in the morning"
    elif h == 12 or h < 5:
        when = "in the afternoon"
    elif h < 9:
        when = "in the evening"
    else:
        when = "at night"
    # "at 9:30 a.m. Weather can..." keeps its full stop once the dots are gone.
    end = "." if m.group(0).endswith(".") and re.match(r"\s+[A-Z\"“]", m.string[m.end():]) else ""
    return "%d%s %s%s" % (h, mins, when, end)


CLOCK = re.compile(r"\b(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*([AaPp]\.?\s?[Mm]\b\.?)")


def _site(m):
    # "readynevadacounty.org/Sand" -> "readynevadacounty dot org"; the page has the full link.
    return m.group(1).replace(".", " dot ") + " dot " + m.group(2)


ABBR = [
    (r"https?://", ""), (r"\bwww\.", ""),
    (r"\b([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)\.(org|com|gov|net|us|edu|info)(?:/[^\s,;)]*[^\s,;).])?(?=[\s,;.)]|$)", _site),
    (r"(\S+) (St|Ave|Rd|Blvd|Ln|Ct)\.", _street), (r"\bHwy\.?(?=\s*\d)", "Highway"), (r"\bCalif\.", "California"),
    (r",\s*CA\b", ", California"), (r"\bU\.S\.", "U S"),
    (r"\bMt\.", "Mount"), (r"\bNo\.\s*(?=\d)", "Number "), (r"#\s*(?=\d)", "Number "),
    (r"\bDr\.(?=\s+[A-Z])", "Doctor"), (r"\bJr\.", "Junior"), (r"\bSr\.", "Senior"),
    (r",? Inc\.", ""), (r"\be\.g\.,?", "for example,"), (r"\bi\.e\.,?", "that is,"),
    (r"\bapprox\.", "about"), (r"\bft\.", "feet"),
    (r"\bJan\.", "January"),
    (r"\bFeb\.", "February"), (r"\bAug\.", "August"), (r"\bSept\.", "September"),
    (r"\bOct\.", "October"), (r"\bNov\.", "November"), (r"\bDec\.", "December"),
    (CLOCK, _clock), (r"(\d+:\d\d|\d+)\s*o'clock", r"\1"),
    (r"\bmph\b", "miles an hour"), (r"(\d)\s*%", r"\1 percent"), (r"(\d)\s*°\s*F?\b", r"\1 degrees"),
    (r",? LLC\b", ""),
    (r"\bvs\.", "versus"), (r"\s*&\s*", " and "), (r"[❖✱★☞▸◂›‹]", " "),
    # Asides read better as their own breath than as a bracketed mumble.
    (r"\s*\(([^()]{1,120})\)", r", \1,"), (r"\s*;\s+", ". "),
    (r"\s*·\s*", ". "), (r"\s*[—–]\s*", ", "), (r",\s*([.,!?])", r"\1"), (r"\.\.+", "."), (r"\.\s*\.", "."),
    (r"\s+", " "),
]


def for_the_ear(t):
    for pat, rep in ABBR:
        t = re.sub(pat, rep, t)
    t = t.strip()
    # A lower-case letter after a sentence break we made ("feet. covers") gets its capital back.
    return re.sub(r"([.!?] )([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)


def ear_version(page, headline):
    """The morning task may leave a rewrite of the lead written for the ear:

      <script type="text/plain" id="lead-ear" data-headline="(the exact headline)">
      paragraph one

      paragraph two
      </script>

    It is used only when its data-headline matches today's lead, so a stale one is ignored.
    The same cleanup still runs on it, so a stray "p.m." can't sneak through.
    """
    m = re.search(r'<script type="text/plain" id="lead-ear"([^>]*)>(.*?)</script>', page, re.S)
    if not m:
        return None
    h = re.search(r'data-headline="([^"]*)"', m.group(1))
    if not h or text_of(h.group(1)) != headline:
        return None
    paras = [re.sub(r"\s+", " ", html.unescape(p)).strip() for p in re.split(r"\n\s*\n", m.group(2))]
    return [p for p in paras if p] or None


def script_for(story, voice_name, ear=None):
    iso, date_words, section, headline, deck, paras = story
    if ear:
        paras, deck = ear, ""
    day = re.sub(r",?\s*\d{4}$", "", date_words)  # "Tuesday, December 8"
    parts = ["The Nevada City Nugget, for " + day + "." + (" " + section + "." if section else "")]
    parts.append(headline.rstrip(".") + ".")
    if deck:
        parts.append(deck.rstrip(".") + ".")
    parts += paras
    parts.append("Read for the Nugget by " + voice_name.title() + ". The sources for this story are printed with it in today's paper.")
    return [for_the_ear(p) for p in parts]


def story_key(story):
    _, _, _, headline, deck, paras = story
    return hashlib.sha1("\n".join([headline, deck] + paras).encode("utf-8")).hexdigest()[:10]


def load_index(day_dir):
    f = day_dir / "lead.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {"date": day_dir.name, "leads": []}


def chunks(text, limit=380):
    """Split long paragraphs at sentence ends so each piece stays well inside the model's window."""
    if len(text) <= limit:
        return [text]
    out, cur = [], ""
    for s in re.split(r"(?<=[.!?\"”])\s+", text):
        if cur and len(cur) + len(s) + 1 > limit:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur:
        out.append(cur)
    return out


def build(story, key, ear=None):
    import numpy as np
    import lameenc
    from kokoro_onnx import Kokoro

    k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    iso = story[0]
    day_dir = AUDIO / iso
    day_dir.mkdir(parents=True, exist_ok=True)
    entry = {"headline": story[3], "key": key, "made": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    for name, voice in VOICES.items():
        pieces = []
        script = script_for(story, name, ear)
        for i, para in enumerate(script):
            for c in chunks(para):
                a, sr = k.create(c, voice=voice, speed=SPEED, lang="en-us")
                pieces.append(a)
                pieces.append(np.zeros(int(sr * 0.25), dtype=np.float32))
            gap = 0.9 if i in (0, 1, 2, len(script) - 2) else 0.45
            pieces.append(np.zeros(int(RATE * gap), dtype=np.float32))
        wav = np.concatenate(pieces)
        pcm = (np.clip(wav, -1, 1) * 32767).astype("<i2").tobytes()
        enc = lameenc.Encoder()
        enc.set_bit_rate(KBPS)
        enc.set_in_sample_rate(RATE)
        enc.set_channels(1)
        enc.set_quality(2)
        mp3 = enc.encode(pcm) + enc.flush()
        fname = "lead-%s-%s.mp3" % (key, name)
        (day_dir / fname).write_bytes(mp3)
        entry[name] = {"file": fname, "seconds": round(len(wav) / RATE)}
        print("wrote", day_dir / fname, entry[name]["seconds"], "s", len(mp3) // 1024, "KB")
    idx = load_index(day_dir)
    idx["leads"] = [e for e in idx["leads"] if e.get("key") != key] + [entry]
    (day_dir / "lead.json").write_text(json.dumps(idx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def prune(today_iso):
    if not AUDIO.exists():
        return
    cutoff = dt.date.fromisoformat(today_iso) - dt.timedelta(days=KEEP_DAYS)
    for d in AUDIO.iterdir():
        if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name) and dt.date.fromisoformat(d.name) < cutoff:
            shutil.rmtree(d)
            print("pruned", d.name)


def main():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    story = lead_story(page)
    if not story:
        print("skip")
        print("no lead story found in index.html", file=sys.stderr)
        return
    ear = ear_version(page, story[3])
    key = story_key(story)
    if ear:  # a new ear rewrite of the same story gets fresh clips too
        key = hashlib.sha1((key + "\n".join(ear)).encode("utf-8")).hexdigest()[:10]
    done = any(e.get("key") == key for e in load_index(AUDIO / story[0])["leads"])
    if "--check" in sys.argv:
        print("skip" if done else "build")
        return
    if "--script" in sys.argv:
        for line in script_for(story, "clara", ear):
            print(line, end="\n\n")
        return
    if not done:
        build(story, key, ear)
    else:
        print("lead story unchanged; clips already made")
    prune(story[0])


if __name__ == "__main__":
    main()
