#!/usr/bin/env python3

import argparse
import re
from pathlib import Path

import yt_dlp
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TPE1, ID3NoHeaderError


BASE_DIR = Path(__file__).resolve().parent
LIST_FILE = BASE_DIR / "list.txt"


# --------------------------------------------------
# UTILITÀ
# --------------------------------------------------

def artist_list(author):
    """Divide gli artisti usando una o più backslash."""
    return [
        artist.strip()
        for artist in re.split(r"\\+", author)
        if artist.strip()
    ]


def safe_filename(name):
    """Rimuove i caratteri non validi dai nomi dei file."""
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    name = name.strip().rstrip(".")
    name = re.sub(r"\.mp3$", "", name, flags=re.IGNORECASE)
    return name or "audio"


def clean_and_tag_mp3(file_path, title, author):
    """Rimuove i tag precedenti e conserva solo titolo e artista."""

    try:
        audio = ID3(file_path)
    except ID3NoHeaderError:
        audio = ID3()

    audio.clear()

    artists = artist_list(author)

    audio.add(
        TIT2(encoding=3, text=title)
    )

    audio.add(
        TPE1(encoding=3, text=artists)
    )

    audio.save(file_path, v2_version=3)

    print("Tag MP3 aggiornati.")
    print("Conservati: titolo e artista.")


# --------------------------------------------------
# DOWNLOAD
# --------------------------------------------------

def download_track(search, file_name, title, author, output_dir):

    file_name = safe_filename(file_name)
    output_file = output_dir / f"{file_name}.mp3"
    archive_file = output_dir / "archive.txt"

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(output_dir / f"{file_name}.%(ext)s"),
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,

        "download_archive": str(archive_file),

        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    print(f"\nRicerca: {search}")
    print(f"File: {file_name}.mp3")

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([f"ytsearch1:{search}"])

        if not output_file.exists():
            print("Download non completato oppure video già presente nell'archivio.")
            return False

        clean_and_tag_mp3(
            output_file,
            title,
            author
        )

        print(f"Download completato: {output_file}")
        return True

    except Exception as error:
        print(f"Errore durante il download: {error}")
        return False


# --------------------------------------------------
# DOWNLOAD MULTIPLO
# --------------------------------------------------

def parse_line(line):

    pattern = (
        r'sreach\s*=\s*"([^"]*)"\s*;\s*'
        r'file\s*=\s*"([^"]*)"\s*;\s*'
        r'title\s*=\s*"([^"]*)"\s*;\s*'
        r'author\s*=\s*"([^"]*)"'
    )

    match = re.search(pattern, line)

    if not match:
        return None

    return match.groups()


def run_list(output_dir):

    if not LIST_FILE.exists():
        print(f"File list.txt non trovato: {LIST_FILE}")
        return

    with open(LIST_FILE, "r", encoding="utf-8") as file:
        lines = file.readlines()

    tracks = []

    for line in lines:
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        track = parse_line(line)

        if track:
            tracks.append(track)
        else:
            print(f"Riga non valida ignorata: {line}")

    if not tracks:
        print("Nessun brano valido trovato in list.txt.")
        return

    print(f"\nBrani trovati: {len(tracks)}")

    completed = 0

    for index, track in enumerate(tracks, start=1):

        search, file_name, title, author = track

        print("\n" + "=" * 50)
        print(f"BRANO {index}/{len(tracks)}")
        print("=" * 50)

        if download_track(
            search,
            file_name,
            title,
            author,
            output_dir
        ):
            completed += 1

    print("\n" + "=" * 50)
    print("DOWNLOAD MULTIPLO TERMINATO")
    print(f"Completati: {completed}/{len(tracks)}")
    print("=" * 50)


# --------------------------------------------------
# DOWNLOAD SINGOLO
# --------------------------------------------------

def run_single(output_dir):

    print("\n=== DOWNLOAD SINGOLO ===\n")

    search = input("Cosa vuoi cercare su YouTube? ").strip()

    if not search:
        print("Ricerca vuota.")
        return

    file_name = input("Nome del file MP3: ").strip()

    if not file_name:
        print("Nome file non valido.")
        return

    title = input("Titolo del brano: ").strip()

    if not title:
        print("Titolo non valido.")
        return

    author = input("Artista/i (separati da \\): ").strip()

    if not author:
        print("Artista non valido.")
        return

    download_track(
        search,
        file_name,
        title,
        author,
        output_dir
    )


# --------------------------------------------------
# GESTIONE ARCHIVE.TXT
# --------------------------------------------------

def manage_archive(output_dir, original_archive):

    archive_file = output_dir / "archive.txt"

    print("\n" + "=" * 45)
    print("GESTIONE ARCHIVE.TXT")
    print("=" * 45)

    print("1) Salvare le modifiche di questa sessione")
    print("2) Mantenere l'archivio originale")
    print("3) Eliminare archive.txt")

    while True:

        choice = input("\nScelta [1/2/3]: ").strip()

        if choice == "1":

            print("Archivio aggiornato conservato.")
            break

        elif choice == "2":

            if original_archive is None:

                if archive_file.exists():
                    archive_file.unlink()

                print("Archivio riportato allo stato originale: assente.")

            else:

                archive_file.write_bytes(original_archive)

                print("Archivio originale ripristinato.")

            break

        elif choice == "3":

            if archive_file.exists():
                archive_file.unlink()
                print("archive.txt eliminato.")
            else:
                print("archive.txt non esiste.")

            break

        else:
            print("Scelta non valida. Inserisci 1, 2 oppure 3.")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Moja Music Downloader"
    )

    parser.add_argument(
        "destination",
        help="Cartella in cui salvare i file MP3"
    )

    parser.add_argument(
        "--single",
        action="store_true",
        help="Avvia il download di un singolo brano"
    )

    args = parser.parse_args()

    output_dir = Path(args.destination).expanduser().resolve()

    output_dir.mkdir(parents=True, exist_ok=True)

    archive_file = output_dir / "archive.txt"

    # Salva una copia dell'archivio prima del download.
    original_archive = (
        archive_file.read_bytes()
        if archive_file.exists()
        else None
    )

    print("\n===================================")
    print("       MOJA MUSIC DOWNLOADER")
    print("===================================")

    print(f"Destinazione: {output_dir}")

    if args.single:
        run_single(output_dir)
    else:
        run_list(output_dir)

    manage_archive(output_dir, original_archive)


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\n\nOperazione interrotta dall'utente.")

