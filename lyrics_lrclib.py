#!/usr/bin/env python3
"""Songtexte von lrclib.net nach UNSYNCEDLYRICS und LYRICS.

Ist UNSYNCEDLYRICS leer, wird der Text bei lrclib.net geholt und in UNSYNCEDLYRICS
und LYRICS geschrieben. Was bei gefülltem UNSYNCEDLYRICS passiert, bestimmt die Option
--vorhandene (Standard: kopieren):

  kopieren       UNSYNCEDLYRICS bleibt, sein Text wird nach LYRICS kopiert (kein Abruf)
  ueberschreiben Text neu von lrclib.net holen, UNSYNCEDLYRICS und LYRICS überschreiben
  ueberspringen  nichts tun

Aufruf:  python lyrics_lrclib.py "C:\\Musik\\song.mp3"
         python lyrics_lrclib.py "C:\\Musik\\song.mp3" --vorhandene=ueberschreiben
Artist und Titel werden aus den Tags der Datei gelesen.
Benötigt nur mutagen. Unterstützt MP3, M4A, FLAC und Ogg.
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


def erstes(werte):
    return str(werte[0]).strip() if werte else ""


def lies_tags(pfad):
    easy = mutagen.File(pfad, easy=True)
    if easy is None:
        raise ValueError("Dateiformat wird nicht unterstützt")
    tags = easy.tags or {}
    return erstes(tags.get("artist")), erstes(tags.get("title")), easy.info.length


def lies_unsynced(pfad):
    """Gibt den Inhalt von UNSYNCEDLYRICS zurück, leer wenn keiner vorhanden ist."""
    audio = mutagen.File(pfad)
    if audio is None:
        raise ValueError("Dateiformat wird nicht unterstützt")
    if isinstance(audio, MP3):
        try:
            tags = ID3(pfad, translate=False)
        except mutagen.id3.ID3NoHeaderError:
            return ""
        werte = [str(f.text) for f in tags.getall("USLT")]
    elif audio.tags is None:
        return ""
    elif isinstance(audio, MP4):
        werte = [str(w) for w in audio.tags.get("\xa9lyr", [])]
    else:
        werte = [str(w) for w in audio.tags.get("unsyncedlyrics", [])]
    return next((w for w in werte if w.strip()), "")


def schreibe_text(pfad, text, nur_lyrics=False):
    audio = mutagen.File(pfad)
    if isinstance(audio, MP3):
        # translate=False lässt die vorhandenen Frames und die ID3-Version in Ruhe
        try:
            tags = ID3(pfad, translate=False)
            version = 4 if tags.version[1] == 4 else 3
        except mutagen.id3.ID3NoHeaderError:
            tags, version = ID3(), 3
        kodierung = 1 if version == 3 else 3
        if not nur_lyrics:
            tags.delall("USLT")
            tags.add(USLT(encoding=kodierung, lang="eng", desc="", text=text))
        for frame in tags.getall("TXXX"):
            if frame.desc.lower() == "lyrics":
                del tags[frame.HashKey]
        tags.add(TXXX(encoding=kodierung, desc="LYRICS", text=[text]))
        tags.save(pfad, v2_version=version, v23_sep=None)
        return
    if audio.tags is None:
        audio.add_tags()
    if isinstance(audio, MP4):
        if not nur_lyrics:
            audio.tags["\xa9lyr"] = [text]
        for key in list(audio.tags):
            if key.startswith("----:") and key.lower().endswith(":lyrics"):
                del audio.tags[key]
        audio.tags["----:com.apple.iTunes:LYRICS"] = [MP4FreeForm(text.encode("utf-8"))]
    else:
        if not nur_lyrics:
            audio.tags["unsyncedlyrics"] = [text]
        audio.tags["lyrics"] = [text]
    audio.save()


def normal(s):
    s = unicodedata.normalize("NFKD", s.casefold().replace("&", " and "))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("'", "").replace("’", "")
    return " ".join(re.findall(r"\w+", s))


def ohne_zusatz(titel):
    t = re.sub(r"\s*[\(\[].*?[\)\]]", "", titel)
    t = re.sub(r"\s+(feat\.?|ft\.|featuring)\s.*$", "", t, flags=re.I)
    t = re.sub(r"\s+-\s+[^-]*(remaster|version|edit|mix|live|acoustic|mono|stereo)[^-]*$",
               "", t, flags=re.I)
    return t.strip() or titel


def hauptartist(artist):
    teile = re.split(r"\s*(?:;|/|\\\\|,|&|\bfeat\b\.?|\bft\b\.|\bfeaturing\b)\s*",
                     artist, flags=re.I)
    return teile[0].strip() or artist


def abfrage(artist, titel):
    url = API + "?" + urllib.parse.urlencode({"artist_name": artist, "track_name": titel})
    anfrage = urllib.request.Request(url, headers={"User-Agent": "mp3tag-lrclib-lyrics/1.0"})
    for versuch in range(3):
        try:
            with urllib.request.urlopen(anfrage, timeout=30) as antwort:
                return json.load(antwort)
        except OSError:
            if versuch == 2:
                raise
            time.sleep(2 * (versuch + 1))


def passt(treffer, artist, titel):
    """Nur Treffer mit gleichem Titel und Artist, damit nichts Falsches landet."""
    if normal(ohne_zusatz(treffer.get("trackName") or "")) != normal(ohne_zusatz(titel)):
        return False
    a = set(normal(artist).split())
    b = set(normal(treffer.get("artistName") or "").split())
    return bool(a and b) and (a <= b or b <= a)


def suche(artist, titel, dauer):
    varianten = [(artist, titel), (artist, ohne_zusatz(titel)),
                 (hauptartist(artist), ohne_zusatz(titel))]
    for a, t in dict.fromkeys(varianten):
        treffer = [x for x in abfrage(a, t)
                   if (x.get("plainLyrics") or "").strip() and passt(x, a, t)]
        if treffer:
            # zuerst gleicher Titel samt Zusatz, dann die ähnlichste Länge
            bester = min(treffer, key=lambda x: (
                normal(x.get("trackName") or "") != normal(titel),
                abs((x.get("duration") or 0) - dauer)))
            return bester["plainLyrics"].strip()
    return None


def verarbeite(pfad, vorhandene="kopieren"):
    vorhanden = lies_unsynced(pfad)
    if vorhanden.strip() and vorhandene == "ueberspringen":
        return "UEBERSPRUNGEN", Path(pfad).name
    if vorhanden.strip() and vorhandene == "kopieren":
        schreibe_text(pfad, vorhanden, nur_lyrics=True)
        return "KOPIERT", Path(pfad).name
    artist, titel, dauer = lies_tags(pfad)
    if not artist or not titel:
        return "FEHLT", "Artist oder Titel ist leer"
    text = suche(artist, titel, dauer)
    if text is None:
        return "NICHT GEFUNDEN", f"{artist} - {titel}"
    schreibe_text(pfad, "\r\n".join(text.splitlines()))
    return "OK", f"{artist} - {titel}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    optionen = [a for a in sys.argv[1:] if a.startswith("--")]
    pfade = [a for a in sys.argv[1:] if not a.startswith("--")]
    vorhandene = "kopieren"
    for o in optionen:
        name, _, wert = o.partition("=")
        if name == "--vorhandene" and wert in ("kopieren", "ueberschreiben", "ueberspringen"):
            vorhandene = wert
        else:
            print(f"Unbekannte Option: {o}\n")
            print(__doc__)
            time.sleep(10)
            return 64
    if len(pfade) != 1:
        print(__doc__)
        time.sleep(10)
        return 64
    pfad = pfade[0]
    try:
        status, info = verarbeite(pfad, vorhandene)
    except Exception as fehler:
        status, info = "FEHLER", f"{Path(pfad).name}: {fehler}"
    zeile = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {status:<15} {info}"
    print(zeile)
    try:
        with LOG.open("a", encoding="utf-8") as log:
            log.write(zeile + "\n")
    except OSError:
        pass
    time.sleep({"OK": 1, "KOPIERT": 0, "UEBERSPRUNGEN": 0}.get(status, 4))
    return 0 if status in ("OK", "KOPIERT", "UEBERSPRUNGEN") else 1


if __name__ == "__main__":
    sys.exit(main())
