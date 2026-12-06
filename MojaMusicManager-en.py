#!/usr/bin/env python3

import requests
import subprocess
import sys
import re
from pathlib import Path
from mutagen.id3 import ID3, APIC, ID3NoHeaderError, TIT2, TPE1


API = "https://itunes.apple.com/search"
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_COVER = BASE_DIR / "default.png"
LIST_FILE = BASE_DIR / "list.txt"
LOG = Path.home() / "scarica_copertine.log"


LIST_TEMPLATE = r"""# ==================================================
# MOJA MUSIC DOWNLOADER - DOWNLOAD LIST
# ==================================================

# FORMAT:
# sreach = YouTube search query
# file   = MP3 file name (without .mp3)
# title  = track title in ID3 tags
# author = artist(s) in ID3 tags
#
# To specify multiple artists, use \ or \\

# ==================================================
# TRACKS TO DOWNLOAD
# ==================================================

# Example: replace the empty fields with your data
sreach=""; file=""; title=""; author=""
"""


session = requests.Session()
session.headers.update({
    "User-Agent": "MojaMusicManager/1.0"
})


# --------------------------------------------------
# COVER ART SEARCH
# --------------------------------------------------

def cerca_copertine(titolo, artista):

    params = {
        "term": f"{artista} {titolo}",
        "entity": "song",
        "limit": 8,
        "country": "IT"
    }

    try:
        response = session.get(API, params=params, timeout=20)
        response.raise_for_status()
        return response.json().get("results", [])

    except requests.RequestException as e:
        print(f"Search error: {e}")
        return []


def scarica_immagine(url):

    try:
        url = url.replace("100x100bb", "600x600bb")

        response = session.get(url, timeout=30)
        response.raise_for_status()

        if not response.headers.get("Content-Type", "").startswith("image/"):
            return None

        if len(response.content) > 15 * 1024 * 1024:
            return None

        if not response.content.startswith(b"\xff\xd8") and \
           not response.content.startswith(b"\x89PNG"):
            return None

        return response.content

    except requests.RequestException:
        return None


def scrivi_log(messaggio):

    with LOG.open("a", encoding="utf-8") as f:
        f.write(messaggio + "\n")


# --------------------------------------------------
# ID3 TAG MANAGEMENT
# --------------------------------------------------

def leggi_tag(file):

    try:
        return ID3(file)

    except ID3NoHeaderError:
        return ID3()


def seleziona_copertina(risultati):

    if not risultati:
        print("No results found.")
        return None

    print("\nAvailable results:")

    for i, risultato in enumerate(risultati, 1):

        print(
            f"{i}. {risultato.get('trackName', '?')} "
            f"- {risultato.get('artistName', '?')} "
            f"({risultato.get('collectionName', '?')})"
        )

    print("0. Cancel")

    while True:

        risposta = input("\nSelect a cover: ").strip()

        if risposta == "0":
            return None

        try:
            scelta = int(risposta)

            if 1 <= scelta <= len(risultati):
                return risultati[scelta - 1]

        except ValueError:
            pass

        print("Invalid selection.")


def inserisci_copertina(file, risultato):

    immagine = scarica_immagine(
        risultato.get("artworkUrl100", "")
    )

    if not immagine:
        print("Cover download failed.")
        return False

    audio = leggi_tag(file)
    audio.delall("APIC")

    mime = "image/png" if immagine.startswith(b"\x89PNG") else "image/jpeg"

    audio.add(APIC(
        encoding=3,
        mime=mime,
        type=3,
        desc="Cover",
        data=immagine
    ))

    audio.save(file, v2_version=4)

    print("Cover successfully embedded!")

    scrivi_log(
        f"OK | {file} | {risultato.get('trackName')}"
    )

    return True


def cerca_e_inserisci(file, titolo, artista, automatica=False):

    print(f"\nTitle: {titolo}")
    print(f"Artist: {artista}")
    print("Searching online...")

    risultati = cerca_copertine(titolo, artista)

    if automatica:

        if not risultati:
            print("No results found.")
            return False

        risultato = risultati[0]

        print("\nAutomatically selected first result:")

        print(
            f"{risultato.get('trackName', '?')} "
            f"- {risultato.get('artistName', '?')} "
            f"({risultato.get('collectionName', '?')})"
        )

    else:
        risultato = seleziona_copertina(risultati)

    if risultato is None:
        return False

    return inserisci_copertina(file, risultato)


# --------------------------------------------------
# MP3 FILE SEARCH
# --------------------------------------------------

def trova_file(cartella):

    file_mp3 = list(cartella.rglob("*.mp3"))
    file_mp3 += list(cartella.rglob("*.MP3"))

    return sorted(set(file_mp3))


# --------------------------------------------------
# DEFAULT COVER
# --------------------------------------------------

def applica_default(file, sostituisci=False):

    if not DEFAULT_COVER.is_file():
        print(f"default.png not found:\n{DEFAULT_COVER}")
        return False

    try:
        immagine = DEFAULT_COVER.read_bytes()

        if not immagine.startswith(b"\x89PNG\r\n\x1a\n"):
            print("default.png is not a valid PNG file.")
            return False

        audio = leggi_tag(file)
        copertine = audio.getall("APIC")

        if copertine and not sostituisci:
            print("Cover already exists: skipping.")
            return False

        if sostituisci:
            audio.delall("APIC")

        audio.add(APIC(
            encoding=3,
            mime="image/png",
            type=3,
            desc="Cover",
            data=immagine
        ))

        audio.save(file, v2_version=4)

        print("Default cover successfully applied!")

        scrivi_log(f"DEFAULT | {file}")

        return True

    except Exception as e:

        print(f"Error while applying the cover: {e}")
        scrivi_log(f"ERRORE DEFAULT | {file} | {e}")

        return False


# --------------------------------------------------
# FOLDER MODE
# --------------------------------------------------

def modalita_cartella(cartella, sostituisci, automatica=False):

    file_mp3 = trova_file(cartella)

    print(f"\nFound {len(file_mp3)} MP3 files.")

    if not file_mp3:
        return

    input("\nPress ENTER to start...")

    elaborati = 0
    saltati = 0
    errori = 0

    for numero, file in enumerate(file_mp3, 1):

        print("\n" + "=" * 55)
        print(f"[{numero}/{len(file_mp3)}] {file.name}")

        try:

            audio = leggi_tag(file)
            copertine = audio.getall("APIC")

            if copertine and not sostituisci:

                print("Cover already exists: skipping.")
                saltati += 1
                continue

            titolo = str(audio.get("TIT2", ""))
            artista = str(audio.get("TPE1", ""))

            if not titolo or not artista:

                print("Missing title or artist: skipping.")
                saltati += 1
                continue

            if cerca_e_inserisci(
                file,
                titolo,
                artista,
                automatica
            ):
                elaborati += 1

            else:
                saltati += 1

        except KeyboardInterrupt:

            print("\nOperation interrupted.")
            print("Previously processed files have been saved.")
            break

        except Exception as e:

            print(f"Error: {e}")
            scrivi_log(f"ERRORE | {file} | {e}")
            errori += 1

    print("\n" + "=" * 55)
    print("OPERATION COMPLETED")
    print(f"Covers added: {elaborati}")
    print(f"Tracks skipped: {saltati}")
    print(f"Errors: {errori}")
    print(f"Log: {LOG}")
    print("=" * 55)


# --------------------------------------------------
# DEFAULT COVER MODE
# --------------------------------------------------

def modalita_default(cartella):

    if not DEFAULT_COVER.is_file():

        print("\nERROR: default.png not found.")
        print(f"It must be located here:\n{DEFAULT_COVER}")
        return

    try:
        immagine = DEFAULT_COVER.read_bytes()

        if not immagine.startswith(b"\x89PNG\r\n\x1a\n"):

            print("\nERROR: default.png is not a valid PNG file.")
            return

    except OSError as e:

        print(f"\nError reading default.png: {e}")
        return

    file_mp3 = trova_file(cartella)

    print(f"\nFound {len(file_mp3)} MP3 files.")
    print("The default cover will be added")
    print("ONLY to tracks that do not already have one.")
    print(f"\nCover: {DEFAULT_COVER}")

    if not file_mp3:
        return

    conferma = input(
        "\nPress ENTER to start (0 to cancel): "
    ).strip()

    if conferma == "0":

        print("Operation cancelled.")
        return

    elaborati = 0
    saltati = 0
    errori = 0

    for numero, file in enumerate(file_mp3, 1):

        print("\n" + "=" * 55)
        print(f"[{numero}/{len(file_mp3)}] {file.name}")

        try:

            audio = leggi_tag(file)

            if audio.getall("APIC"):

                print("Cover already exists: skipping.")
                saltati += 1
                continue

            if applica_default(file, sostituisci=False):
                elaborati += 1

            else:
                errori += 1

        except KeyboardInterrupt:

            print("\nOperation interrupted.")
            print("Previously processed files have been saved.")
            break

        except Exception as e:

            print(f"Error: {e}")
            scrivi_log(f"ERRORE | {file} | {e}")
            errori += 1

    print("\n" + "=" * 55)
    print("OPERATION COMPLETED")
    print(f"Default covers added: {elaborati}")
    print(f"Tracks skipped: {saltati}")
    print(f"Errors: {errori}")
    print(f"Log: {LOG}")
    print("=" * 55)


# --------------------------------------------------
# SINGLE FILE MANAGEMENT
# --------------------------------------------------

def cerca_file_singolo(cartella):

    file_mp3 = trova_file(cartella)

    if not file_mp3:
        print("No MP3 files found.")
        return None

    ricerca = input(
        "\nFile name (or part of the name): "
    ).strip()

    if not ricerca:
        return None

    corrispondenze = [
        f for f in file_mp3
        if ricerca.casefold() in f.name.casefold()
    ]

    if not corrispondenze:

        print("No matching files found.")
        return None

    if len(corrispondenze) == 1:
        return corrispondenze[0]

    print("\nMatching files:")

    for i, file in enumerate(corrispondenze, 1):
        print(f"{i}. {file.relative_to(cartella)}")

    print("0. Cancel")

    while True:

        risposta = input("\nSelect a file: ").strip()

        if risposta == "0":
            return None

        if risposta.isdigit():

            scelta = int(risposta)

            if 1 <= scelta <= len(corrispondenze):
                return corrispondenze[scelta - 1]

        for file in corrispondenze:

            if risposta.casefold() == file.name.casefold():
                return file

        print("Invalid selection.")


def modalita_singolo(cartella):

    while True:

        file = cerca_file_singolo(cartella)

        if file is None:

            print("\n1 - Search for a file")
            print("0 - Exit")

            scelta = input("\nSelection: ").strip()

            if scelta == "0":
                return

            continue

        while True:

            print("\n" + "=" * 55)
            print(f"FILE: {file.name}")
            print("=" * 55)

            audio = leggi_tag(file)
            copertine = audio.getall("APIC")

            if copertine:
                print(f"Current cover: PRESENT ({len(copertine)})")

            else:
                print("Current cover: MISSING")

            print("\n1 - Remove cover")
            print("2 - Search for a cover using the file's title and artist")
            print("3 - Search for a cover using a custom title and artist")
            print("4 - Apply default cover (default.png)")
            print("5 - Select another file")
            print("0 - Exit single track management mode")

            scelta = input("\nSelection: ").strip()

            if scelta == "1":

                if not copertine:

                    print("This file has no covers to remove.")

                else:

                    audio.delall("APIC")
                    audio.save(file, v2_version=4)

                    print("Cover successfully removed!")
                    scrivi_log(f"RIMOSSA COPERTINA | {file}")

            elif scelta == "2":

                titolo = str(audio.get("TIT2", ""))
                artista = str(audio.get("TPE1", ""))

                if not titolo or not artista:

                    print("Missing title or artist in ID3 tags.")

                else:

                    cerca_e_inserisci(file, titolo, artista)

            elif scelta == "3":

                titolo = input("Track title: ").strip()
                artista = input("Artist name: ").strip()

                if not titolo or not artista:

                    print("Title and artist are required.")

                else:

                    cerca_e_inserisci(file, titolo, artista)

            elif scelta == "4":

                applica_default(file, sostituisci=True)

            elif scelta == "5":
                break

            elif scelta == "0":
                return

            else:
                print("Invalid selection.")



# --------------------------------------------------
# TAG AND FILE NAME EDITING
# --------------------------------------------------

def separa_valore_artista(valore):
    """Recupera valori ARTIST precedentemente appiattiti con separatore /."""
    valore = str(valore).strip()
    if not valore:
        return []

    # AC/DC è un nome proprio: non va interpretato come due artisti.
    if valore.casefold() == "ac/dc":
        return [valore]

    # Le vecchie scritture ID3v2.3 di Mutagen univano i valori multipli
    # con '/', perdendo l'informazione che fossero artisti distinti.
    # Qui recuperiamo quel separatore e anche il delimitatore \\
    # usato dal programma per l'input.
    parti = re.split(r"\\\\|\s*/\s*", valore)
    return [parte.strip() for parte in parti if parte.strip()]


def leggi_artisti(frame):
    """Restituisce i valori ARTIST separati, recuperando anche i vecchi tag appiattiti."""
    if frame is None:
        return []

    artisti = []
    for valore in frame.text:
        artisti.extend(separa_valore_artista(valore))
    return artisti


def formatta_artisti(artisti):
    """Mostra gli artisti separati dal delimitatore \\ usato dal programma."""
    return r"\\".join(artisti)


def separa_artisti(valore):
    """Converte il testo inserito dall'utente in valori ARTIST distinti."""
    return [artista.strip() for artista in valore.split(r"\\") if artista.strip()]


def modalita_tag(cartella):

    print("\nTAG EDITOR")
    print("You can edit the title, artist and file name.")
    print(r"To specify multiple artists, use \\ as a separator (e.g. Belle \\ Sebastian).")
    print("Leave a field empty to keep its current value.")

    while True:

        file = cerca_file_singolo(cartella)

        if file is None:
            print("\nNo file selected.")
            scelta = input("Press ENTER to try again or 0 to go back: ").strip()
            if scelta == "0":
                return
            continue

        try:
            audio = leggi_tag(file)

            titolo_attuale = str(audio.get("TIT2", ""))
            artisti_attuali = leggi_artisti(audio.get("TPE1"))
            artista_attuale = formatta_artisti(artisti_attuali)
            nome_attuale = file.stem

            print("\n" + "=" * 55)
            print(f"SELECTED FILE: {file.name}")
            print("=" * 55)
            print(f"Current title:    {titolo_attuale or '(not set)'}")
            print(f"Current artist:   {artista_attuale or '(not set)'}")
            print(f"Current file name: {nome_attuale}")

            nuovo_titolo = input("\nNew title: ").strip()
            nuovo_artista = input("New artist: ").strip()
            nuovo_nome = input("New file name (without extension): ").strip()

            if not nuovo_titolo:
                nuovo_titolo = titolo_attuale
            if not nuovo_artista:
                nuovo_artista = artista_attuale
            if not nuovo_nome:
                nuovo_nome = nome_attuale

            if not nuovo_nome or nuovo_nome in (".", "..") or Path(nuovo_nome).name != nuovo_nome:
                print("\nInvalid file name. Directories and paths are not allowed.")
                continue

            destinazione = file.with_name(nuovo_nome + file.suffix)

            if destinazione != file and destinazione.exists():
                print(f"\nCannot rename: file already exists:\n{destinazione}")
                continue

            print("\nCHANGE SUMMARY")
            print("-" * 55)
            print(f"Title:    {titolo_attuale or '(empty)'}  ->  {nuovo_titolo or '(empty)'}")
            print(f"Artist:   {artista_attuale or '(empty)'}  ->  {nuovo_artista or '(empty)'}")
            print(f"File name: {file.name}  ->  {destinazione.name}")
            print("-" * 55)

            conferma = input("Apply changes? (y/N): ").strip().casefold()

            if conferma not in ("s", "si", "sì", "y", "yes"):
                print("Changes cancelled.")
            else:
                modifiche_tag = (
                    nuovo_titolo != titolo_attuale
                    or nuovo_artista != artista_attuale
                )

                if modifiche_tag:
                    if nuovo_titolo:
                        audio["TIT2"] = TIT2(encoding=3, text=[nuovo_titolo])
                    else:
                        audio.delall("TIT2")

                    if nuovo_artista:
                        artisti_nuovi = separa_artisti(nuovo_artista)
                        if artisti_nuovi:
                            audio["TPE1"] = TPE1(encoding=3, text=artisti_nuovi)
                        else:
                            audio.delall("TPE1")
                    else:
                        audio.delall("TPE1")

                    # Mantiene i tag in ID3v2.4 anche dopo le modifiche.
                    audio.save(file, v2_version=4)

                if destinazione != file:
                    file.rename(destinazione)
                    file = destinazione

                print("\nChanges successfully applied!")
                scrivi_log(
                    f"MODIFICA TAG | {file} | "
                    f"Titolo: {nuovo_titolo} | Artista: {nuovo_artista}"
                )

        except Exception as e:
            print(f"\nError while editing: {e}")
            scrivi_log(f"ERRORE MODIFICA TAG | {file} | {e}")

        print("\n1 - Edit another track")
        print("0 - Return to main menu")
        if input("\nSelection: ").strip() == "0":
            return


# --------------------------------------------------
# DESTINATION FOLDER
# --------------------------------------------------

def chiedi_cartella_destinazione():

    percorso = input("\nFolder path: ").strip()

    if not percorso:

        print("No path entered.")
        return None

    cartella = Path(percorso).expanduser()

    try:
        cartella.mkdir(parents=True, exist_ok=True)

    except OSError as e:

        print(f"Cannot create/access folder: {e}")
        return None

    if not cartella.is_dir():

        print("The specified path is not a folder.")
        return None

    return cartella


# --------------------------------------------------
# YOUTUBE DOWNLOAD
# --------------------------------------------------

def esegui_download_script(cartella, singolo=False):

    script = BASE_DIR / "download.py"

    if not script.is_file():

        print(f"ERROR: download.py not found:\n{script}")
        return

    comando = [sys.executable, str(script), str(cartella)]

    if singolo:
        comando.append("--single")

    print("\nStarting YouTube downloader...")
    print(f"Destination: {cartella}")
    print("=" * 55)

    try:

        # stdout e stderr vengono ereditati:
        # yt-dlp mostra i log direttamente nella stessa shell.
        risultato = subprocess.run(comando, cwd=BASE_DIR)

        if risultato.returncode == 0:

            print("\nDownloader finished.")

        else:

            print(
                f"\nDownloader exited with code "
                f"{risultato.returncode}."
            )

    except KeyboardInterrupt:

        print("\nOperation interrupted.")

    except OSError as e:

        print(f"\nUnable to start download.py: {e}")


# --------------------------------------------------
# RESTORE LIST.TXT
# --------------------------------------------------

def ripristina_list():

    print("\nRestoring list.txt...")

    try:

        LIST_FILE.write_text(
            LIST_TEMPLATE,
            encoding="utf-8"
        )

        print("\nlist.txt successfully restored!")
        print(f"Path: {LIST_FILE}")

    except OSError as e:

        print(f"\nError while restoring list.txt: {e}")


# --------------------------------------------------
# AUTOMATIC SELECTION
# --------------------------------------------------

def chiedi_selezione_automatica():

    print("\nHow would you like to select covers?")
    print("1 - Automatically (always select the first result)")
    print("2 - Ask me every time")

    while True:

        scelta = input("\nSelection (1/2): ").strip()

        if scelta == "1":
            return True

        elif scelta == "2":
            return False

        print("Invalid selection.")


# --------------------------------------------------
# ID3v2.4 UTF-8 TAG CONVERSION
# --------------------------------------------------

def converti_tag_id3v24(cartella):

    file_mp3 = trova_file(cartella)

    print(f"\nFound {len(file_mp3)} MP3 files.")
    print("Tags will be converted to ID3v2.4 UTF-8.")
    print("Audio will not be re-encoded.")
    print("Artists separated by / will be split into separate ARTIST values.")
    print("ID3v2.4 tags will use NULL separators compatible with Mp3tag.")
    print("Recommended: back up the folder before proceeding.")

    if not file_mp3:
        return

    conferma = input(
        "\nPress ENTER to start (0 to cancel): "
    ).strip()

    if conferma == "0":
        print("Operation cancelled.")
        return

    convertiti = 0
    gia_aggiornati = 0
    saltati = 0
    errori = 0

    for numero, file in enumerate(file_mp3, 1):

        print("\n" + "=" * 55)
        print(f"[{numero}/{len(file_mp3)}] {file.name}")

        try:
            try:
                audio = ID3(file)
            except ID3NoHeaderError:
                print("No ID3 tags found: skipping.")
                saltati += 1
                continue

            # Imposta UTF-8 su tutti i frame che prevedono un campo
            # encoding (testi, commenti, descrizioni delle copertine, ecc.).
            # Non modifica i valori dei frame né il flusso audio.
            modificato = False

            for frame in audio.values():
                if hasattr(frame, "encoding") and int(frame.encoding) != 3:
                    frame.encoding = 3
                    modificato = True

            # Recupera gli artisti che una precedente scrittura ID3v2.3
            # potrebbe aver appiattito in un unico testo separato da '/'.
            # Mutagen, salvando in ID3v2.4, scrive i valori multipli con
            # separatori NULL: Mp3tag li mostrerà come valori ARTIST distinti.
            frame_artista = audio.get("TPE1")
            if frame_artista is not None:
                artisti = leggi_artisti(frame_artista)
                valori_originali = [str(v).strip() for v in frame_artista.text]
                if artisti != valori_originali:
                    frame_artista.text = artisti
                    modificato = True

            # La scrittura v2.4 converte anche la struttura dei frame
            # secondo lo standard ID3v2.4.
            if audio.version[:2] == (2, 4) and not modificato:
                print("Already ID3v2.4 UTF-8: no changes needed.")
                gia_aggiornati += 1
                continue

            audio.save(file, v2_version=4)

            print("Successfully converted to ID3v2.4 UTF-8.")
            convertiti += 1
            scrivi_log(f"CONVERSIONE ID3v2.4 | {file}")

        except KeyboardInterrupt:
            print("\nOperation interrupted.")
            print("Previously processed files have been saved.")
            break

        except Exception as e:
            print(f"Error: {e}")
            scrivi_log(f"ERRORE CONVERSIONE ID3v2.4 | {file} | {e}")
            errori += 1

    print("\n" + "=" * 55)
    print("CONVERSION COMPLETED")
    print(f"Files converted: {convertiti}")
    print(f"Already up to date: {gia_aggiornati}")
    print(f"Files skipped: {saltati}")
    print(f"Errors: {errori}")
    print(f"Log: {LOG}")
    print("=" * 55)


# --------------------------------------------------
# MAIN MENU
# --------------------------------------------------

def main():

    print("=" * 55)
    print("             MOJA MUSIC MANAGER")
    print("=" * 55)

    print("\nDOWNLOAD")
    print("  1 - Download from list (YouTube)")
    print("  2 - Download a single track manually (YouTube)")

    print("\nCOVER ART")
    print("  3 - Search and replace covers")
    print("  4 - Search for missing covers")
    print("  5 - Apply default cover")
    print("  6 - Manage a single track's cover")

    print("\nTAGS")
    print("  7 - Edit title, artist and file name")

    print("\nTAG CONVERSION")
    print("  8 - Convert MP3 tags to ID3v2.4 UTF-8")

    print("\nTOOLS")
    print("  9 - Restore list.txt template")

    print("\n  0 - Exit")

    while True:

        scelta = input("\nSelect an operation: ").strip()

        if scelta in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9"):
            break

        print("Invalid selection.")

    if scelta == "0":
        print("Closing Moja Music Manager.")
        return

    if scelta == "9":
        ripristina_list()
        return

    if scelta in ("3", "4"):
        automatica = chiedi_selezione_automatica()
    else:
        automatica = False

    cartella = chiedi_cartella_destinazione()

    if cartella is None:
        return

    if scelta == "1":
        esegui_download_script(cartella)

    elif scelta == "2":
        esegui_download_script(cartella, singolo=True)

    elif scelta == "3":
        modalita_cartella(
            cartella,
            sostituisci=True,
            automatica=automatica
        )

    elif scelta == "4":
        modalita_cartella(
            cartella,
            sostituisci=False,
            automatica=automatica
        )

    elif scelta == "5":
        modalita_default(cartella)

    elif scelta == "6":
        modalita_singolo(cartella)

    elif scelta == "7":
        modalita_tag(cartella)

    elif scelta == "8":
        converti_tag_id3v24(cartella)


# --------------------------------------------------
# AVVIO
# --------------------------------------------------

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\n\nOperation interrupted by user.")
