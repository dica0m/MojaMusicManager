# Moja Music Manager

**Moja Music Manager** is a Python command-line program for managing MP3 music collections. It brings together track downloading, cover-art search and management, and editing of selected ID3 metadata in a single menu.

The project is intended for anyone who wants to organize their music library without having to edit every file manually with a tag editor.

> **Project status:** personal project under development. Always test changes on a copy of your library before processing a large number of files.

---

## Table of contents

- [Features](#features)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the program](#running-the-program)
- [Feature guide](#feature-guide)
  - [Downloads](#downloads)
  - [Cover art](#cover-art)
  - [Tags](#tags)
  - [Tag conversion](#tag-conversion)
  - [Tools](#tools)
- [The `list.txt` format](#the-listtxt-format)
- [Support files and logs](#support-files-and-logs)
- [Notes and precautions](#notes-and-precautions)
- [Troubleshooting](#troubleshooting)
- [Bug reports and contributions](#bug-reports-and-contributions)

---

## Features

| Group | Feature | Description |
|---|---|---|
| Downloads | Download from list | Starts downloading the tracks defined in `list.txt`. |
| Downloads | Manual download | Downloads a single track using the `download.py` script. |
| Cover art | Search and replace | Searches online for cover art and replaces the image already embedded in the file. |
| Cover art | Find missing covers | Searches for and adds cover art only to tracks that do not have one. |
| Cover art | Default cover | Applies `default.png` exclusively to tracks without embedded cover art. |
| Cover art | Single-track management | Allows you to delete, search for, or replace the cover art of a selected MP3. |
| Tags | Edit metadata | Edits the title, artists, and MP3 filename. Supports multiple ARTIST values. |
| Tags | ID3v2.4 UTF-8 conversion | Converts MP3 tags to ID3v2.4 with UTF-8 encoding and handles multiple ARTIST values. |
| Tools | Restore list | Recreates `list.txt` using the initial template. |

## Project structure

To use all features, keep the main files in the same directory:

```text
Moja-Music-Manager/
├── MojaMusicManager.py
├── download.py
├── list.txt
├── default.png          # Optional: required for the default-cover feature
└── README.md
```

- `MojaMusicManager.py`: main program and menu.
- `download.py`: separate component that handles downloads from YouTube.
- `list.txt`: list of tracks to download in batch mode.
- `default.png`: PNG image used by the Default cover feature.
- `README.md`: this documentation.

**Important:** `MojaMusicManager.py` calls `download.py` from the same directory. Cover-art and tag-management features can also be used without starting a download, but both options in the Downloads group require `download.py`.

## Requirements

- Python 3.10 or later recommended.
- Internet connection for cover-art searches and downloads.
- `requests` and `mutagen` for the main program.
- For download features: dependencies required by `download.py`, including `yt-dlp` and FFmpeg.

### Installing dependencies on Ubuntu / Debian

Using a Python virtual environment is recommended to avoid installing packages globally on the system.

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip ffmpeg
```

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install requests mutagen yt-dlp
```

If `download.py` requires additional Python packages, install those listed in its code or documentation as well.

> FFmpeg is a system program: installing it with your distribution's package manager is generally the simplest solution.

## Running the program

Enter the project directory and run:

```bash
python MojaMusicManager.py
```

Alternatively, you can make it executable:

```bash
chmod +x MojaMusicManager.py
./MojaMusicManager.py
```

The program displays a menu organized into five groups: **DOWNLOADS**, **COVER ART**, **TAGS**, **TAG CONVERSION**, and **TOOLS**.

When asked for a directory, enter the path to the folder containing the MP3 files you want to manage. File searches are recursive: MP3 files in subdirectories are included as well.

---

## Feature guide

### Downloads

#### 1. Download from list

Starts `download.py` in batch mode. The tracks to download are read from the `list.txt` file located in the program directory.

The file syntax and fields are described in [The `list.txt` format](#the-listtxt-format).

#### 2. Manually download a track

Starts `download.py` in single-track mode. The selected destination is passed to the download script.

Both modes require `download.py` and its dependencies.

### Cover art

Search features use the iTunes Search API to find tracks and retrieve their associated artwork. When manual selection is available, the program displays the search results.

#### 3. Search for and replace cover art

Scans the MP3 files in the selected folder and searches for cover art using the file's **Title** and **Artist** tags.

This mode replaces any cover art already present. Before proceeding, you can choose:

- **Automatic selection:** uses the first result returned by the search.
- **Manual selection:** displays the results and lets you choose the correct one for each track.

If the title or artist is unavailable, the track is skipped.

#### 4. Find missing cover art

Works like Search and replace, but does not modify files that already contain cover art.

Here too, you can choose automatic selection of the first result or manual selection.

#### 5. Apply the default cover

Applies `default.png` to all and only those MP3 tracks that do not already have embedded cover art.

The file must:

- be named exactly `default.png`;
- be located in the same directory as `MojaMusicManager.py`;
- be a valid PNG image.

Tracks that already have cover art are skipped. This feature does not replace existing covers.

#### 6. Manage the cover art of a single track

Lets you search for an MP3 by its full name or part of its name and manage its cover art individually.

Available operations:

1. delete the cover art;
2. search for cover art using the title and artist already stored in the tags;
3. search for cover art using a title and artist entered manually;
4. apply `default.png`, replacing any existing cover art;
5. select another file.

### Tags

#### 7. Edit title, artist, and filename

Lets you select an MP3 and edit three elements:

| Field | Element being edited | ID3 tag |
|---|---|---|
| Title | Track title in the metadata | `TIT2` |
| Artist | Artist/performer in the metadata | `TPE1` |
| Filename | Actual filename on disk | Not an ID3 tag |

The program displays the current values and asks for the new ones. Leaving a field empty keeps its existing value. To enter multiple artists, use `\\` as the separator: for example, `Belle \\ Sebastian`. The program saves the names as distinct ARTIST values in ID3v2.4 UTF-8 tags.

Before applying changes, the program displays a summary and asks for confirmation. Renaming preserves the file's original extension and is refused if a file with the destination name already exists in the same directory.

This feature is not a complete editor for all ID3 fields: it only handles the title, artist, and filename. It does not intentionally modify the cover art or other metadata.

### Tag conversion

#### 8. Convert MP3 tags to ID3v2.4 UTF-8

Converts the ID3 tags of MP3 files in the selected directory and its subdirectories to **ID3v2.4 with UTF-8 encoding**.

The conversion:

- sets UTF-8 on ID3 frames that support an encoding field;
- saves the tags in ID3v2.4 format;
- does not re-encode or modify the audio stream;
- skips files without ID3 tags;
- recognizes files that have already been updated and leaves them unchanged when no intervention is needed;
- displays a summary of converted, already-updated, skipped, and failed files at the end.

##### Handling multiple artists

If an ARTIST value contains multiple names separated by `/` or by the `\\` separator used by the program, the function attempts to reconstruct the individual artists and saves them as distinct ARTIST values in ID3v2.4. The explicit exception is `AC/DC`, which is kept as a single name.

**Note:** a slash (`/`) may also be part of an artist or music project's name. In that case, automatic splitting may be unsuitable: check the tags after conversion and always keep a backup before processing an entire library.

The function does not download or modify audio files: it only changes ID3 metadata. Creating a backup before running it is still recommended.

### Tools

#### 9. Restore the `list.txt` template

Recreates `list.txt` in the program directory, overwriting any existing contents with the initial template.

**Warning:** any custom entries already in `list.txt` will be lost. If you want to keep them, make a copy of the file first.

---

## The `list.txt` format

Each download entry uses four fields:

```text
sreach="YouTube search"; file="filename"; title="Track title"; author="Artist"
```

| Field | Meaning |
|---|---|
| `sreach` | Text to search for on YouTube. The field name is intentionally spelled `sreach` to match the script's parser. |
| `file` | Name of the MP3 file to create, without the extension. |
| `title` | Title to write to the track metadata. |
| `author` | Artist or list of artists to write to the metadata. |

Example:

```text
sreach="Daft Punk Get Lucky"; file="Get Lucky"; title="Get Lucky"; author="Daft Punk"
sreach="Coldplay Viva La Vida"; file="Viva La Vida"; title="Viva La Vida"; author="Coldplay"
```

### Multiple artists

To separate multiple artists in the `author` field, you can use one or more backslashes:

```text
author="Artist One\Artist Two"
```

The form with two backslashes is also supported:

```text
author="Artist One\\Artist Two"
```

### Comments and blank lines

Blank lines are ignored. Lines beginning with `#` are comments and are not interpreted as tracks.

Example:

```text
# Example track
sreach="Track name"; file="Track name"; title="Track name"; author="Artist name"
```

---

## Support files and logs

### `default.png`

Optional PNG image, required only for features that apply the default cover.

### `list.txt`

Configuration file for batch downloads. It can be edited with any standard text editor. The **Restore the `list.txt` template** option overwrites its contents.

### Logs

Cover-art and tag operations write information to:

```text
~/scarica_copertine.log
```

On Linux, `~` refers to the home directory of the user running the program.

---

## Notes and precautions

- **Backups:** before running operations on entire libraries, make a copy of your MP3 files.
- **Cover replacement:** the replacement mode removes the embedded cover art and inserts a new image.
- **Default cover:** the dedicated mode does not replace existing covers; single-track management, on the other hand, can apply it as a replacement.
- **Automatic selection:** the first search result may not be the correct one. For libraries with similar titles, manual selection is safer.
- **Tags:** editing affects the title and artists in the ID3 tags and the physical filename. This is not a universal metadata editor.
- **ID3v2.4 conversion:** this modifies metadata, not audio. Still make a backup: conversion can rewrite ID3 frames and interpret `/` as a separator between artists (except for the explicit `AC/DC` case).
- **External services:** cover-art searches depend on the availability of the iTunes API and an Internet connection.
- **Content rights:** the technical availability of cover art through an online service does not mean that the image is free of copyright. Check the service terms and applicable rights before redistributing images or modified files.

## Troubleshooting

### `download.py` not found

Make sure `download.py` is in the same directory as `MojaMusicManager.py`.

### `ModuleNotFoundError: No module named 'requests'`

Activate the virtual environment and install the dependencies:

```bash
source .venv/bin/activate
python -m pip install requests mutagen
```

### The default cover cannot be found

Check that `default.png` is in the same directory as `MojaMusicManager.py` and that its name is spelled exactly like that.

### No cover art found

Check that the MP3 file has its Title (`TIT2`) and Artist (`TPE1`) tags filled in correctly and that the Internet connection is working.

---

## Bug reports and contributions

Found a bug or have an idea for improving Moja Music Manager?

Bug reports and suggestions for new features are welcome!

You can use the repository's **[Issues](../../issues)** section:

- **Bug report:** to report malfunctions or unexpected behavior.
- **Feature request:** to suggest new features or improvements.

When reporting a bug, try to include:

- A description of the problem.
- The steps needed to reproduce it.
- The behavior you expected.
- Any error messages.
- The operating system and Python version you are using.

Every contribution is appreciated!
