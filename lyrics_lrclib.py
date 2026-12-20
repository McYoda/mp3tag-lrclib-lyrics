#!/usr/bin/env python3
"""Song lyrics from lrclib.net into UNSYNCEDLYRICS and LYRICS.

If UNSYNCEDLYRICS is empty, the lyrics are fetched from lrclib.net and written to
UNSYNCEDLYRICS and LYRICS (an existing LYRICS is overwritten). If UNSYNCEDLYRICS is
already filled, nothing is fetched; its text is copied to LYRICS instead (an existing
LYRICS is overwritten, UNSYNCEDLYRICS stays as it is).

Usage:   python lyrics_lrclib.py "C:\\Music\\song.mp3" [-o | -s]

  (no option)      copy UNSYNCEDLYRICS to LYRICS when UNSYNCEDLYRICS is filled
  -o, --overwrite  fetch from lrclib.net again and overwrite both fields,
                   even when UNSYNCEDLYRICS is filled
  -s, --skip       leave files alone whose UNSYNCEDLYRICS is filled

Artist and title are read from the tags of the file.
Needs only mutagen. Supports MP3, M4A, FLAC and Ogg.
"""
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

import mutagen
from mutagen.id3 import ID3, TXXX, USLT
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4, MP4FreeForm

API = "https://lrclib.net/api/search"
LOG = Path(__file__).with_suffix(".log")


def first(values):
    return str(values[0]).strip() if values else ""


def read_tags(path):
    easy = mutagen.File(path, easy=True)
    if easy is None:
        raise ValueError("file format not supported")
    tags = easy.tags or {}
    return first(tags.get("artist")), first(tags.get("title")), easy.info.length


def read_unsynced(path):
    """Return the content of UNSYNCEDLYRICS, empty if there is none."""
    audio = mutagen.File(path)
    if audio is None:
        raise ValueError("file format not supported")
    if isinstance(audio, MP3):
        try:
            tags = ID3(path, translate=False)
        except mutagen.id3.ID3NoHeaderError:
            return ""
        values = [str(f.text) for f in tags.getall("USLT")]
    elif audio.tags is None:
        return ""
    elif isinstance(audio, MP4):
        values = [str(v) for v in audio.tags.get("\xa9lyr", [])]
    else:
        values = [str(v) for v in audio.tags.get("unsyncedlyrics", [])]
    return next((v for v in values if v.strip()), "")


def write_text(path, text, only_lyrics=False):
    audio = mutagen.File(path)
    if isinstance(audio, MP3):
        # translate=False leaves existing frames and the ID3 version alone
        try:
            tags = ID3(path, translate=False)
            version = 4 if tags.version[1] == 4 else 3
        except mutagen.id3.ID3NoHeaderError:
            tags, version = ID3(), 3
        encoding = 1 if version == 3 else 3
        if not only_lyrics:
            tags.delall("USLT")
            tags.add(USLT(encoding=encoding, lang="eng", desc="", text=text))
        for frame in tags.getall("TXXX"):
            if frame.desc.lower() == "lyrics":
                del tags[frame.HashKey]
        tags.add(TXXX(encoding=encoding, desc="LYRICS", text=[text]))
        tags.save(path, v2_version=version, v23_sep=None)
        return
    if audio.tags is None:
        audio.add_tags()
    if isinstance(audio, MP4):
        if not only_lyrics:
            audio.tags["\xa9lyr"] = [text]
        for key in list(audio.tags):
            if key.startswith("----:") and key.lower().endswith(":lyrics"):
                del audio.tags[key]
        audio.tags["----:com.apple.iTunes:LYRICS"] = [MP4FreeForm(text.encode("utf-8"))]
    else:
        if not only_lyrics:
            audio.tags["unsyncedlyrics"] = [text]
        audio.tags["lyrics"] = [text]
    audio.save()


def normal(s):
    s = unicodedata.normalize("NFKD", s.casefold().replace("&", " and "))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("'", "").replace("’", "")
    return " ".join(re.findall(r"\w+", s))


def strip_extras(title):
    t = re.sub(r"\s*[\(\[].*?[\)\]]", "", title)
    t = re.sub(r"\s+(feat\.?|ft\.|featuring)\s.*$", "", t, flags=re.I)
    t = re.sub(r"\s+-\s+[^-]*(remaster|version|edit|mix|live|acoustic|mono|stereo)[^-]*$",
               "", t, flags=re.I)
    return t.strip() or title


def main_artist(artist):
    parts = re.split(r"\s*(?:;|/|\\\\|,|&|\bfeat\b\.?|\bft\b\.|\bfeaturing\b)\s*",
                     artist, flags=re.I)
    return parts[0].strip() or artist


def query(artist, title):
    url = API + "?" + urllib.parse.urlencode({"artist_name": artist, "track_name": title})
    request = urllib.request.Request(url, headers={"User-Agent": "mp3tag-lrclib-lyrics/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def matches(hit, artist, title):
    """Only accept hits with the same title and artist, so nothing wrong gets written."""
    if normal(strip_extras(hit.get("trackName") or "")) != normal(strip_extras(title)):
        return False
    a = set(normal(artist).split())
    b = set(normal(hit.get("artistName") or "").split())
    return bool(a and b) and (a <= b or b <= a)


def search(artist, title, duration):
    variants = [(artist, title), (artist, strip_extras(title)),
                (main_artist(artist), strip_extras(title))]
    for a, t in dict.fromkeys(variants):
        hits = [x for x in query(a, t)
                if (x.get("plainLyrics") or "").strip() and matches(x, a, t)]
        if hits:
            # same title including extras first, then the closest duration
            best = min(hits, key=lambda x: (
                normal(x.get("trackName") or "") != normal(title),
                abs((x.get("duration") or 0) - duration)))
            return best["plainLyrics"].strip()
    return None


def process(path, mode="copy"):
    existing = read_unsynced(path)
    if existing.strip() and mode == "skip":
        return "SKIPPED", Path(path).name
    if existing.strip() and mode == "copy":
        write_text(path, existing, only_lyrics=True)
        return "COPIED", Path(path).name
    artist, title, duration = read_tags(path)
    if not artist or not title:
        return "MISSING", "artist or title is empty"
    text = search(artist, title, duration)
    if text is None:
        return "NOT FOUND", f"{artist} - {title}"
    write_text(path, "\r\n".join(text.splitlines()))
    return "OK", f"{artist} - {title}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    options = [a for a in sys.argv[1:] if a.startswith("-") and len(a) > 1]
    paths = [a for a in sys.argv[1:] if a not in options]
    modes = {"-o": "overwrite", "--overwrite": "overwrite", "-s": "skip", "--skip": "skip"}
    unknown = [o for o in options if o not in modes]
    chosen = {modes[o] for o in options if o in modes}
    if unknown or len(chosen) > 1 or len(paths) != 1:
        if unknown:
            print(f"Unknown option: {' '.join(unknown)}\n")
        elif len(chosen) > 1:
            print("Use either -o or -s, not both.\n")
        print(__doc__)
        time.sleep(10)
        return 64
    mode = chosen.pop() if chosen else "copy"
    path = paths[0]
    try:
        status, info = process(path, mode)
    except Exception as error:
        status, info = "ERROR", f"{Path(path).name}: {error}"
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {status:<10} {info}"
    print(line)
    try:
        with LOG.open("a", encoding="utf-8") as log:
            log.write(line + "\n")
    except OSError:
        pass
    time.sleep({"OK": 1, "COPIED": 0, "SKIPPED": 0}.get(status, 4))
    return 0 if status in ("OK", "COPIED", "SKIPPED") else 1


if __name__ == "__main__":
    sys.exit(main())
