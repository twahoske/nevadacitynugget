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


ABBR = [
    (r"(\S+) (St|Ave|Rd|Blvd|Ln|Ct)\.", _street), (r"\bHwy\.?(?=\s*\d)", "Highway"), (r"\bCalif\.", "California"),
    (r"\bMt\.", "Mount"), (r"\bNo\.\s*(?=\d)", "Number "), (r"\bJan\.", "January"),
    (r"\bFeb\.", "February"), (r"\bAug\.", "August"), (r"\bSept\.", "September"),
    (r"\bOct\.", "October"), (r"\bNov\.", "November"), (r"\bDec\.", "December"),
    (r"(\d)\s*AM\b", r"\1 a.m."), (r"(\d)\s*PM\b", r"\1 p.m."), (r",? LLC\b", ""),
    (r"\bvs\.", "versus"), (r"\s*&\s*", " and "), (r"[❖✱★☞▸◂›‹]", " "),
    (r"\s*·\s*", ". "), (r"\s*[—–]\s*", ", "), (r"\.\.+", "."), (r"\.\s*\.", "."), (r"\s+", " "),
]


def for_the_ear(t):
    for pat, rep in ABBR:
        t = re.sub(pat, rep, t)
    return t.strip()


def script_for(story, voice_name):
    iso, date_words, section, headline, deck, paras = story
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


def build(story, key):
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
        script = script_for(story, name)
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
    key = story_key(story)
    done = any(e.get("key") == key for e in load_index(AUDIO / story[0])["leads"])
    if "--check" in sys.argv:
        print("skip" if done else "build")
        return
    if "--script" in sys.argv:
        for line in script_for(story, "clara"):
            print(line, end="\n\n")
        return
    if not done:
        build(story, key)
    else:
        print("lead story unchanged; clips already made")
    prune(story[0])


if __name__ == "__main__":
    main()
