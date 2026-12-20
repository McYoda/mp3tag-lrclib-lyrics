# Songtexte mit Mp3tag und LRCLIB

Das Skript `lyrics_lrclib.py` holt Songtexte von [lrclib.net](https://lrclib.net) und schreibt sie in die Felder `UNSYNCEDLYRICS` und `LYRICS`. Artist und Titel liest es aus den Tags der Datei. Unterstützt werden MP3, M4A, FLAC und Ogg.

**Achtung:** Findet LRCLIB einen Text, werden beide Felder ohne Rückfrage überschrieben. Findet es nichts, bleibt alles, wie es ist.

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

In der ersten Zeile den Ordner eintragen, dann beide Zeilen zusammen einfügen:

```powershell
$ordner = "D:\Musik\Artist"
Get-ChildItem -LiteralPath $ordner -Recurse -File | Where-Object Extension -in ".flac",".mp3",".m4a",".ogg" | ForEach-Object { & "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" $_.FullName }
```

### Ein einzelner Song

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" "D:\Musik\Song.flac"
```

---

## 4. Logdatei

Jeder Lauf wird hier festgehalten:

```text
C:\Tools\lrclib\lyrics_lrclib.log
```

| Eintrag | Bedeutung |
| --- | --- |
| `OK` | Text geschrieben |
| `NICHT GEFUNDEN` | LRCLIB hat keinen passenden Text |
| `FEHLT` | Artist oder Titel ist in der Datei leer |
| `FEHLER` | etwas ging schief, der Grund steht dahinter |

Alles anzeigen, was nicht geklappt hat:

```powershell
Get-Content "C:\Tools\lrclib\lyrics_lrclib.log" -Encoding UTF8 | Select-String -NotMatch " OK "
```

Die Logdatei wird immer länger. Man kann sie jederzeit löschen:

```powershell
Remove-Item "C:\Tools\lrclib\lyrics_lrclib.log"
```

---

## 5. Wenn etwas nicht klappt

- **Song wird nicht gefunden:** Schreibweise von Artist und Titel prüfen. Zusätze im Titel können stören.
- **Es passiert gar nichts:** Den Befehl "Ein einzelner Song" in PowerShell ausführen, dort bleibt die Meldung stehen.
- **Text in Mp3tag nicht sichtbar:** F5 drücken, mit Alt+T alle Felder ansehen.
