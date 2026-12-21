# Songtexte mit Mp3tag und LRCLIB

[English version](README.md)

Das Skript `lyrics_lrclib.py` holt Songtexte von [lrclib.net](https://lrclib.net) und schreibt sie in die Felder `UNSYNCEDLYRICS` und `LYRICS`. Artist und Titel liest es aus den Tags der Datei. Unterstützt werden MP3, M4A, FLAC und Ogg.

## Was das Skript tut

Das Skript prüft pro Datei zuerst das Feld `UNSYNCEDLYRICS`:

| Zustand der Datei | Standardverhalten |
| --- | --- |
| `UNSYNCEDLYRICS` ist leer | Text von LRCLIB holen und in `UNSYNCEDLYRICS` **und** `LYRICS` schreiben. Ein vorhandenes `LYRICS` wird überschrieben. Findet LRCLIB nichts, bleibt alles, wie es ist. |
| `UNSYNCEDLYRICS` ist gefüllt | Nichts abfragen. Der Text aus `UNSYNCEDLYRICS` wird nach `LYRICS` kopiert, ein vorhandenes `LYRICS` wird dabei überschrieben. `UNSYNCEDLYRICS` bleibt unverändert. |

Ein Feld mit nur Leerzeichen oder Zeilenumbrüchen gilt als leer. Alles läuft ohne Rückfrage.

## Optionen im Aufruf

Das Verhalten bei **gefülltem** `UNSYNCEDLYRICS` lässt sich mit einem Schalter hinter dem Dateipfad ändern:

| Aufruf | Wirkung |
| --- | --- |
| ohne Schalter | Standard, wie in der Tabelle oben: `UNSYNCEDLYRICS` nach `LYRICS` kopieren. |
| `-o` oder `--overwrite` | Text neu von LRCLIB holen und beide Felder überschreiben, auch wenn schon ein Text drinsteht. |
| `-s` oder `--skip` | Dateien mit gefülltem `UNSYNCEDLYRICS` nicht anfassen. |
| `-c` oder `--clear-log` | Logdatei vor dem Lauf leeren. Ohne Dateipfad aufgerufen, leert es nur das Log und tut sonst nichts. |
| `-b` oder `--batch-start` | Nur für Batches: schreibt eine START-Zeile ins Log. Ohne Dateipfad aufrufen. |
| `-e` oder `--batch-end` | Nur für Batches: schreibt eine END-Zeile mit Dauer und Zählung ins Log. Ohne Dateipfad aufrufen. |

`-o` und `-s` ändern das Verhalten pro Datei, `-c`, `-b` und `-e` betreffen das Log (Abschnitt 4). `-c` lässt sich mit `-o` oder `-s` kombinieren, `-b` und `-e` stehen allein.

Der Schalter steht immer hinter dem Pfad der Musikdatei, in Mp3tag also im Feld "Parameter", in PowerShell hinter `$_.FullName` beziehungsweise dem Dateipfad (Beispiele in den Abschnitten 1 und 3). Ungültige Kombinationen (zum Beispiel `-o` mit `-s`, `-b` mit einem Dateipfad) und unbekannte Optionen brechen ab und zeigen die Hilfe an, geschrieben wird dann nichts.

Wer mehrere Varianten braucht, legt in Mp3tag einfach mehrere Tools an, zum Beispiel "Lyrics" und "Lyrics neu holen" mit `-o`.

---

## 1. Installation

### Python und mutagen

Python muss installiert sein, zum Beispiel hier (`<Benutzer>` durch den eigenen Windows-Benutzernamen ersetzen):

```text
C:\Users\<Benutzer>\AppData\Local\Python\pythoncore-3.15-64\python.exe
```

`mutagen` in genau dieses Python installieren (PowerShell):

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" -m pip install mutagen
```

`Requirement already satisfied` heisst, es ist schon da.

Nach einem Wechsel auf eine neue Python-Version ändert sich der Ordnername (`pythoncore-3.15-64`). Dann `mutagen` neu installieren und die Pfade in Mp3tag und in den Befehlen unten anpassen.

### Skript ablegen

Der Ordner ist frei wählbar. In dieser Anleitung steht als **Beispiel**:

```text
C:\Tools\lrclib\lyrics_lrclib.py
```

Legst du das Skript woanders ab, muss dein Pfad überall stehen, wo dieses Beispiel vorkommt:

- in Mp3tag im Feld "Parameter"
- in den PowerShell-Befehlen (Abschnitt 3)
- in den Befehlen zur Logdatei (Abschnitt 4), sie liegt immer neben dem Skript

Den Pfad in Anführungszeichen lassen, sonst geht er bei Leerzeichen im Ordnernamen schief.

### Mp3tag einrichten

"Extras" → "Optionen" → "Tools" → neues Tool anlegen:

| Feld | Inhalt |
| --- | --- |
| Name | `Lyrics` |
| Pfad | `C:\Users\<Benutzer>\AppData\Local\Python\pythoncore-3.15-64\python.exe` |
| Parameter | `"C:\Tools\lrclib\lyrics_lrclib.py" "%_path%"` |
| für alle ausgewählten Dateien | angehakt |

Mit Option zum Neuholen, ein zweites Tool nach demselben Muster, nur der Parameter ist anders:

```text
"C:\Tools\lrclib\lyrics_lrclib.py" "%_path%" -o
```

---

## 2. Benutzen in Mp3tag (einzelne Songs oder ein Album)

1. Songs markieren, Rechtsklick, "Lyrics" aufrufen.
2. Warten, bis alles durch ist.
3. **F5** drücken, sonst zeigt Mp3tag die neuen Texte nicht.

Pro Song startet ein eigenes Fenster, alle gleichzeitig. Darum nur kleine Mengen so verarbeiten, etwa ein Album. Für grosse Ordner PowerShell verwenden (Abschnitt 3).

Der Hinweis `[Verarbeitung des Prozesses mit Code 0 (0x00000000) beendet]` ist **kein Fehler**. Code 0 heisst, alles hat geklappt.

**Ohne Fenster:** im Feld "Pfad" `python.exe` durch `pythonw.exe` ersetzen (gleicher Ordner). Dann sieht man allerdings nicht, wann es fertig ist.

---

## 3. Benutzen in PowerShell (grosse Ordner)

Ein Fenster, ein Song nach dem anderen. Abbrechen mit **Strg+C**.

### Ganzer Ordner samt Unterordnern

In den ersten drei Zeilen den Ordner und gegebenenfalls die Pfade eintragen, dann alles zusammen einfügen:

```powershell
$ordner = "D:\Musik\Artist"
$py = "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe"
$skript = "C:\Tools\lrclib\lyrics_lrclib.py"
& $py $skript -c -b
Get-ChildItem -LiteralPath $ordner -Recurse -File | Where-Object Extension -in ".flac",".mp3",".m4a",".ogg" | ForEach-Object { & $py $skript $_.FullName }
& $py $skript -e
```

- `-Recurse` geht durch alle Unterordner, auch mehrfach verschachtelte.
- `-c -b` leert das Log und schreibt oben die START-Zeile, `-e` schreibt unten die END-Zeile mit Dauer und Zählung. Lässt du `-c` weg, bleibt das alte Log erhalten und der neue Lauf steht darunter.

Mit Option, hier alles neu von LRCLIB holen, auch bei gefülltem `UNSYNCEDLYRICS` (die Option steht hinter `$_.FullName`):

```powershell
& $py $skript -c -b
Get-ChildItem -LiteralPath $ordner -Recurse -File | Where-Object Extension -in ".flac",".mp3",".m4a",".ogg" | ForEach-Object { & $py $skript $_.FullName -o }
& $py $skript -e
```

### Ein einzelner Song

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" "D:\Musik\Song.flac"
```

Mit Option:

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" "D:\Musik\Song.flac" -s
```

---

## 4. Logdatei

Jeder Aufruf, auch aus Mp3tag, hängt eine Zeile an:

```text
C:\Tools\lrclib\lyrics_lrclib.log
```

Eine Zeile sieht so aus, ganz hinten steht der vollständige Pfad der Datei:

```text
2026-12-21 10:15:02  OK         Elvis Presley - Hound Dog  |  H:\Musik\Album\01 Hound Dog.flac
2026-12-21 10:15:03  NOT FOUND  Elvis Presley - Foo Bar  |  H:\Musik\Album\02 Foo Bar.flac
```

Bei einem Batch mit `-b` und `-e` (Abschnitt 3) steht oben und unten je ein Eintrag:

```text
2026-12-21 10:14:50  ==== START ====
...
2026-12-21 10:20:11  ==== END ====  duration 0:05:21  files 120  OK 90  COPIED 25  NOT FOUND 5
```

Bei Mp3tag gibt es keinen Batch-Eintrag, weil jede Datei einen eigenen Prozess hat. Die Zeilen stehen dort in der Reihenfolge, in der die Prozesse fertig wurden.

| Eintrag | Bedeutung |
| --- | --- |
| `OK` | Text von LRCLIB geholt und geschrieben |
| `COPIED` | `UNSYNCEDLYRICS` war gefüllt, sein Text wurde nach `LYRICS` kopiert |
| `SKIPPED` | `UNSYNCEDLYRICS` war gefüllt und `-s` gesetzt |
| `NOT FOUND` | LRCLIB hat keinen passenden Text |
| `MISSING` | Artist oder Titel ist in der Datei leer |
| `ERROR` | etwas ging schief, der Grund steht dahinter |

Alles anzeigen, was nicht geklappt hat:

```powershell
Get-Content "C:\Tools\lrclib\lyrics_lrclib.log" -Encoding UTF8 | Select-String -NotMatch " OK | COPIED | SKIPPED |===="
```

Die Logdatei wird immer länger. Leeren geht mit dem Skript selbst, ohne Dateipfad:

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" -c
```

In Mp3tag kann man dafür ein weiteres Tool mit dem Parameter `"C:\Tools\lrclib\lyrics_lrclib.py" -c` anlegen. Dort darf "für alle ausgewählten Dateien" **nicht** angehakt sein, sonst startet es pro Datei einmal. Oder die Datei einfach löschen:

```powershell
Remove-Item "C:\Tools\lrclib\lyrics_lrclib.log"
```

---

## 5. Wenn etwas nicht klappt

- **Song wird nicht gefunden:** Schreibweise von Artist und Titel prüfen. Zusätze im Titel können stören.
- **Es passiert gar nichts:** Den Befehl "Ein einzelner Song" in PowerShell ausführen, dort bleibt die Meldung stehen.
- **Text in Mp3tag nicht sichtbar:** F5 drücken, mit Alt+T alle Felder ansehen.
