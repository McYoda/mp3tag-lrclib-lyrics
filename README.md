# Song lyrics with Mp3tag and LRCLIB

[Deutsche Version](README.de.md)

The script `lyrics_lrclib.py` fetches song lyrics from [lrclib.net](https://lrclib.net) and writes them to the fields `UNSYNCEDLYRICS` and `LYRICS`. It reads artist and title from the tags of the file. Supported formats: MP3, M4A, FLAC and Ogg.

## What the script does

For every file the script looks at the field `UNSYNCEDLYRICS` first:

| State of the file | Default behaviour |
| --- | --- |
| `UNSYNCEDLYRICS` is empty | Fetch the lyrics from LRCLIB and write them to `UNSYNCEDLYRICS` **and** `LYRICS`. An existing `LYRICS` is overwritten. If LRCLIB finds nothing, the file stays as it is. |
| `UNSYNCEDLYRICS` is filled | Nothing is fetched. The text of `UNSYNCEDLYRICS` is copied to `LYRICS`, overwriting an existing `LYRICS`. `UNSYNCEDLYRICS` stays unchanged. |

A field that contains only spaces or line breaks counts as empty. Nothing is asked first, everything is written straight away.

## Options

What happens when `UNSYNCEDLYRICS` is **filled** can be changed with one switch after the file path:

| Call | Effect |
| --- | --- |
| no switch | Default, as in the table above: copy `UNSYNCEDLYRICS` to `LYRICS`. |
| `-o` or `--overwrite` | Fetch from LRCLIB again and overwrite both fields, even if a text is already there. |
| `-s` or `--skip` | Leave files alone whose `UNSYNCEDLYRICS` is filled. |

The switch always comes after the path of the music file: in Mp3tag in the field "Parameters", in PowerShell after `$_.FullName` or the file path (examples in sections 1 and 3). `-o` and `-s` together, or an unknown option, make the script stop and show its help. Nothing is written then.

If you want several variants, simply add several tools in Mp3tag, for example "Lyrics" and "Lyrics refetch" with `-o`.

---

## 1. Installation

### Python and mutagen

Python must be installed, for example here (replace `<user>` with your own Windows user name):

```text
C:\Users\<user>\AppData\Local\Python\pythoncore-3.15-64\python.exe
```

Install `mutagen` into exactly that Python (PowerShell):

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" -m pip install mutagen
```

`Requirement already satisfied` means it is already there.

After switching to a new Python version the folder name (`pythoncore-3.15-64`) changes. Then install `mutagen` again and adjust the paths in Mp3tag and in the commands below.

### Where to put the script

The folder is up to you. This guide uses the **example**:

```text
C:\Tools\lrclib\lyrics_lrclib.py
```

If you put the script somewhere else, your path has to appear everywhere this example does:

- in Mp3tag, in the field "Parameters"
- in the PowerShell commands (section 3)
- in the commands for the log file (section 4), the log always lies next to the script

Keep the path in quotation marks, otherwise spaces in a folder name break it.

### Setting up Mp3tag

"Extras" → "Options" → "Tools" → add a new tool:

| Field | Content |
| --- | --- |
| Name | `Lyrics` |
| Path | `C:\Users\<user>\AppData\Local\Python\pythoncore-3.15-64\python.exe` |
| Parameters | `"C:\Tools\lrclib\lyrics_lrclib.py" "%_path%"` |
| for all selected files | ticked |

With an option, add a second tool built the same way, only the parameters differ. This one refetches everything:

```text
"C:\Tools\lrclib\lyrics_lrclib.py" "%_path%" -o
```

---

## 2. Using it in Mp3tag (single songs or an album)

1. Select the songs, right-click, call "Lyrics".
2. Wait until everything is done.
3. Press **F5**, otherwise Mp3tag does not show the new lyrics.

Every song starts its own window, all at the same time. So process only small amounts this way, such as one album. For large folders use PowerShell (section 3).

The note `[Process finished with code 0 (0x00000000)]` is **not an error**. Code 0 means everything worked.

**Without a window:** replace `python.exe` with `pythonw.exe` in the field "Path" (same folder). You then cannot see when it is finished.

---

## 3. Using it in PowerShell (large folders)

One window, one song after the other. Stop with **Ctrl+C**.

### A whole folder including subfolders

Enter the folder in the first line, then paste both lines together:

```powershell
$folder = "D:\Music\Artist"
Get-ChildItem -LiteralPath $folder -Recurse -File | Where-Object Extension -in ".flac",".mp3",".m4a",".ogg" | ForEach-Object { & "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" $_.FullName }
```

`-Recurse` goes through all subfolders, however deeply nested.

With an option, here refetch everything, even if `UNSYNCEDLYRICS` is filled (the switch comes after `$_.FullName`):

```powershell
$folder = "D:\Music\Artist"
Get-ChildItem -LiteralPath $folder -Recurse -File | Where-Object Extension -in ".flac",".mp3",".m4a",".ogg" | ForEach-Object { & "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" $_.FullName -o }
```

### A single song

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" "D:\Music\Song.flac"
```

With an option:

```powershell
& "$env:LOCALAPPDATA\Python\pythoncore-3.15-64\python.exe" "C:\Tools\lrclib\lyrics_lrclib.py" "D:\Music\Song.flac" -s
```

---

## 4. Log file

Every run is recorded here:

```text
C:\Tools\lrclib\lyrics_lrclib.log
```

| Entry | Meaning |
| --- | --- |
| `OK` | Lyrics fetched from LRCLIB and written |
| `COPIED` | `UNSYNCEDLYRICS` was filled, its text was copied to `LYRICS` |
| `SKIPPED` | `UNSYNCEDLYRICS` was filled and `-s` was set |
| `NOT FOUND` | LRCLIB has no matching lyrics |
| `MISSING` | Artist or title is empty in the file |
| `ERROR` | something went wrong, the reason follows |

Show everything that did not work:

```powershell
Get-Content "C:\Tools\lrclib\lyrics_lrclib.log" -Encoding UTF8 | Select-String -NotMatch " OK | COPIED | SKIPPED "
```

The log file keeps growing. You can delete it at any time:

```powershell
Remove-Item "C:\Tools\lrclib\lyrics_lrclib.log"
```

---

## 5. If something does not work

- **A song is not found:** check the spelling of artist and title. Extras in the title can get in the way.
- **Nothing happens at all:** run the "A single song" command in PowerShell, the message stays visible there.
- **Lyrics not visible in Mp3tag:** press F5, and look at all fields with Alt+T.
