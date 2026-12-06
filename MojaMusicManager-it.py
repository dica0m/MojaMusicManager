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
# MOJA MUSIC DOWNLOADER - LISTA DOWNLOAD
# ==================================================

# FORMATO:
# sreach = ricerca da effettuare su YouTube
# file   = nome del file MP3 (senza .mp3)
# title  = titolo del brano nei tag ID3
# author = artista/i nei tag ID3
#
# Per più artisti usare \ oppure \\

# ==================================================
# BRANI DA SCARICARE
# ==================================================

# Esempio: sostituisci i campi vuoti con i tuoi dati
sreach=""; file=""; title=""; author=""
"""


session = requests.Session()
session.headers.update({
    "User-Agent": "MojaMusicManager/1.0"
})


# --------------------------------------------------
# RICERCA COPERTINE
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
        print(f"Errore ricerca: {e}")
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
# GESTIONE TAG ID3
# --------------------------------------------------

def leggi_tag(file):

    try:
        return ID3(file)

    except ID3NoHeaderError:
        return ID3()


def seleziona_copertina(risultati):

    if not risultati:
        print("Nessun risultato trovato.")
        return None

    print("\nRisultati disponibili:")

    for i, risultato in enumerate(risultati, 1):

        print(
            f"{i}. {risultato.get('trackName', '?')} "
            f"- {risultato.get('artistName', '?')} "
            f"({risultato.get('collectionName', '?')})"
        )

    print("0. Annulla")

    while True:

        risposta = input("\nScegli la copertina: ").strip()

        if risposta == "0":
            return None

        try:
            scelta = int(risposta)

            if 1 <= scelta <= len(risultati):
                return risultati[scelta - 1]

        except ValueError:
            pass

        print("Scelta non valida.")


def inserisci_copertina(file, risultato):

    immagine = scarica_immagine(
        risultato.get("artworkUrl100", "")
    )

    if not immagine:
        print("Download della copertina fallito.")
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

    print("Copertina incorporata correttamente!")

    scrivi_log(
        f"OK | {file} | {risultato.get('trackName')}"
    )

    return True


def cerca_e_inserisci(file, titolo, artista, automatica=False):

    print(f"\nTitolo: {titolo}")
    print(f"Artista: {artista}")
    print("Ricerca online...")

    risultati = cerca_copertine(titolo, artista)

    if automatica:

        if not risultati:
            print("Nessun risultato trovato.")
            return False

        risultato = risultati[0]

        print("\nSelezione automatica del primo risultato:")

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
# RICERCA FILE MP3
# --------------------------------------------------

def trova_file(cartella):

    file_mp3 = list(cartella.rglob("*.mp3"))
    file_mp3 += list(cartella.rglob("*.MP3"))

    return sorted(set(file_mp3))


# --------------------------------------------------
# COPERTINA PREDEFINITA
# --------------------------------------------------

def applica_default(file, sostituisci=False):

    if not DEFAULT_COVER.is_file():
        print(f"File default.png non trovato:\n{DEFAULT_COVER}")
        return False

    try:
        immagine = DEFAULT_COVER.read_bytes()

        if not immagine.startswith(b"\x89PNG\r\n\x1a\n"):
            print("default.png non è un PNG valido.")
            return False

        audio = leggi_tag(file)
        copertine = audio.getall("APIC")

        if copertine and not sostituisci:
            print("Copertina già presente: salto.")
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

        print("Copertina predefinita applicata!")

        scrivi_log(f"DEFAULT | {file}")

        return True

    except Exception as e:

        print(f"Errore durante l'applicazione della copertina: {e}")
        scrivi_log(f"ERRORE DEFAULT | {file} | {e}")

        return False


# --------------------------------------------------
# MODALITÀ CARTELLA
# --------------------------------------------------

def modalita_cartella(cartella, sostituisci, automatica=False):

    file_mp3 = trova_file(cartella)

    print(f"\nTrovati {len(file_mp3)} file MP3.")

    if not file_mp3:
        return

    input("\nPremi INVIO per iniziare...")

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

                print("Copertina già presente: salto.")
                saltati += 1
                continue

            titolo = str(audio.get("TIT2", ""))
            artista = str(audio.get("TPE1", ""))

            if not titolo or not artista:

                print("Titolo o artista mancanti: salto.")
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

            print("\nInterruzione richiesta.")
            print("I file già elaborati sono salvati.")
            break

        except Exception as e:

            print(f"Errore: {e}")
            scrivi_log(f"ERRORE | {file} | {e}")
            errori += 1

    print("\n" + "=" * 55)
    print("OPERAZIONE TERMINATA")
    print(f"Copertine inserite: {elaborati}")
    print(f"Brani saltati: {saltati}")
    print(f"Errori: {errori}")
    print(f"Log: {LOG}")
    print("=" * 55)


# --------------------------------------------------
# MODALITÀ COPERTINA DEFAULT
# --------------------------------------------------

def modalita_default(cartella):

    if not DEFAULT_COVER.is_file():

        print("\nERRORE: default.png non trovato.")
        print(f"Deve essere posizionato qui:\n{DEFAULT_COVER}")
        return

    try:
        immagine = DEFAULT_COVER.read_bytes()

        if not immagine.startswith(b"\x89PNG\r\n\x1a\n"):

            print("\nERRORE: default.png non è un PNG valido.")
            return

    except OSError as e:

        print(f"\nErrore nella lettura di default.png: {e}")
        return

    file_mp3 = trova_file(cartella)

    print(f"\nTrovati {len(file_mp3)} file MP3.")
    print("Verrà aggiunta la copertina predefinita")
    print("SOLO ai brani che ne sono privi.")
    print(f"\nCopertina: {DEFAULT_COVER}")

    if not file_mp3:
        return

    conferma = input(
        "\nPremi INVIO per iniziare (0 per annullare): "
    ).strip()

    if conferma == "0":

        print("Operazione annullata.")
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

                print("Copertina già presente: salto.")
                saltati += 1
                continue

            if applica_default(file, sostituisci=False):
                elaborati += 1

            else:
                errori += 1

        except KeyboardInterrupt:

            print("\nInterruzione richiesta.")
            print("I file già elaborati sono salvati.")
            break

        except Exception as e:

            print(f"Errore: {e}")
            scrivi_log(f"ERRORE | {file} | {e}")
            errori += 1

    print("\n" + "=" * 55)
    print("OPERAZIONE TERMINATA")
    print(f"Copertine predefinite inserite: {elaborati}")
    print(f"Brani saltati: {saltati}")
    print(f"Errori: {errori}")
    print(f"Log: {LOG}")
    print("=" * 55)


# --------------------------------------------------
# GESTIONE SINGOLO FILE
# --------------------------------------------------

def cerca_file_singolo(cartella):

    file_mp3 = trova_file(cartella)

    if not file_mp3:
        print("Nessun file MP3 trovato.")
        return None

    ricerca = input(
        "\nNome (o parte del nome) del file MP3: "
    ).strip()

    if not ricerca:
        return None

    corrispondenze = [
        f for f in file_mp3
        if ricerca.casefold() in f.name.casefold()
    ]

    if not corrispondenze:

        print("Nessun file corrispondente trovato.")
        return None

    if len(corrispondenze) == 1:
        return corrispondenze[0]

    print("\nFile trovati:")

    for i, file in enumerate(corrispondenze, 1):
        print(f"{i}. {file.relative_to(cartella)}")

    print("0. Annulla")

    while True:

        risposta = input("\nSeleziona il file: ").strip()

        if risposta == "0":
            return None

        if risposta.isdigit():

            scelta = int(risposta)

            if 1 <= scelta <= len(corrispondenze):
                return corrispondenze[scelta - 1]

        for file in corrispondenze:

            if risposta.casefold() == file.name.casefold():
                return file

        print("Scelta non valida.")


def modalita_singolo(cartella):

    while True:

        file = cerca_file_singolo(cartella)

        if file is None:

            print("\n1 - Cerca un file")
            print("0 - Esci")

            scelta = input("\nScelta: ").strip()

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
                print(f"Copertina attuale: PRESENTE ({len(copertine)})")

            else:
                print("Copertina attuale: ASSENTE")

            print("\n1 - Elimina la copertina")
            print("2 - Cerca copertina usando titolo e artista del file")
            print("3 - Cerca copertina con titolo e artista personalizzati")
            print("4 - Applica copertina predefinita (default.png)")
            print("5 - Scegli un altro file")
            print("0 - Esci dalla modalità gestione singolo brano")

            scelta = input("\nScelta: ").strip()

            if scelta == "1":

                if not copertine:

                    print("Il file non ha copertine da eliminare.")

                else:

                    audio.delall("APIC")
                    audio.save(file, v2_version=4)

                    print("Copertina eliminata correttamente!")
                    scrivi_log(f"RIMOSSA COPERTINA | {file}")

            elif scelta == "2":

                titolo = str(audio.get("TIT2", ""))
                artista = str(audio.get("TPE1", ""))

                if not titolo or not artista:

                    print("Titolo o artista mancanti nei tag.")

                else:

                    cerca_e_inserisci(file, titolo, artista)

            elif scelta == "3":

                titolo = input("Titolo del brano: ").strip()
                artista = input("Nome dell'artista: ").strip()

                if not titolo or not artista:

                    print("Titolo e artista sono obbligatori.")

                else:

                    cerca_e_inserisci(file, titolo, artista)

            elif scelta == "4":

                applica_default(file, sostituisci=True)

            elif scelta == "5":
                break

            elif scelta == "0":
                return

            else:
                print("Scelta non valida.")



# --------------------------------------------------
# MODIFICA TAG E NOME FILE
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

    print("\nMODIFICA TAG")
    print("Puoi modificare titolo, artista e nome del file.")
    print(r"Per più artisti usa \\ come separatore (es. Belle \\ Sebastian).")
    print("Lascia un campo vuoto per mantenere il valore attuale.")

    while True:

        file = cerca_file_singolo(cartella)

        if file is None:
            print("\nNessun file selezionato.")
            scelta = input("Premi INVIO per riprovare oppure 0 per tornare: ").strip()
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
            print(f"FILE SELEZIONATO: {file.name}")
            print("=" * 55)
            print(f"Titolo attuale:   {titolo_attuale or '(non impostato)'}")
            print(f"Artista attuale:  {artista_attuale or '(non impostato)'}")
            print(f"Nome file attuale: {nome_attuale}")

            nuovo_titolo = input("\nNuovo titolo: ").strip()
            nuovo_artista = input("Nuovo artista: ").strip()
            nuovo_nome = input("Nuovo nome file (senza estensione): ").strip()

            if not nuovo_titolo:
                nuovo_titolo = titolo_attuale
            if not nuovo_artista:
                nuovo_artista = artista_attuale
            if not nuovo_nome:
                nuovo_nome = nome_attuale

            if not nuovo_nome or nuovo_nome in (".", "..") or Path(nuovo_nome).name != nuovo_nome:
                print("\nNome file non valido. Non sono ammesse directory o percorsi.")
                continue

            destinazione = file.with_name(nuovo_nome + file.suffix)

            if destinazione != file and destinazione.exists():
                print(f"\nImpossibile rinominare: il file esiste già:\n{destinazione}")
                continue

            print("\nRIEPILOGO MODIFICHE")
            print("-" * 55)
            print(f"Titolo:    {titolo_attuale or '(vuoto)'}  ->  {nuovo_titolo or '(vuoto)'}")
            print(f"Artista:   {artista_attuale or '(vuoto)'}  ->  {nuovo_artista or '(vuoto)'}")
            print(f"Nome file: {file.name}  ->  {destinazione.name}")
            print("-" * 55)

            conferma = input("Confermi le modifiche? (s/N): ").strip().casefold()

            if conferma not in ("s", "si", "sì", "y", "yes"):
                print("Modifiche annullate.")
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

                print("\nModifiche applicate correttamente!")
                scrivi_log(
                    f"MODIFICA TAG | {file} | "
                    f"Titolo: {nuovo_titolo} | Artista: {nuovo_artista}"
                )

        except Exception as e:
            print(f"\nErrore durante la modifica: {e}")
            scrivi_log(f"ERRORE MODIFICA TAG | {file} | {e}")

        print("\n1 - Modifica un altro brano")
        print("0 - Torna al menu principale")
        if input("\nScelta: ").strip() == "0":
            return


# --------------------------------------------------
# CARTELLA DI DESTINAZIONE
# --------------------------------------------------

def chiedi_cartella_destinazione():

    percorso = input("\nPercorso della cartella: ").strip()

    if not percorso:

        print("Percorso non inserito.")
        return None

    cartella = Path(percorso).expanduser()

    try:
        cartella.mkdir(parents=True, exist_ok=True)

    except OSError as e:

        print(f"Impossibile creare/accedere alla cartella: {e}")
        return None

    if not cartella.is_dir():

        print("Il percorso indicato non è una cartella.")
        return None

    return cartella


# --------------------------------------------------
# DOWNLOAD YOUTUBE
# --------------------------------------------------

def esegui_download_script(cartella, singolo=False):

    script = BASE_DIR / "download.py"

    if not script.is_file():

        print(f"ERRORE: download.py non trovato:\n{script}")
        return

    comando = [sys.executable, str(script), str(cartella)]

    if singolo:
        comando.append("--single")

    print("\nAvvio del downloader YouTube...")
    print(f"Destinazione: {cartella}")
    print("=" * 55)

    try:

        # stdout e stderr vengono ereditati:
        # yt-dlp mostra i log direttamente nella stessa shell.
        risultato = subprocess.run(comando, cwd=BASE_DIR)

        if risultato.returncode == 0:

            print("\nDownloader terminato.")

        else:

            print(
                f"\nDownloader terminato con codice "
                f"{risultato.returncode}."
            )

    except KeyboardInterrupt:

        print("\nInterruzione richiesta.")

    except OSError as e:

        print(f"\nImpossibile avviare download.py: {e}")


# --------------------------------------------------
# RIPRISTINO LIST.TXT
# --------------------------------------------------

def ripristina_list():

    print("\nRipristino di list.txt...")

    try:

        LIST_FILE.write_text(
            LIST_TEMPLATE,
            encoding="utf-8"
        )

        print("\nlist.txt ripristinato correttamente!")
        print(f"Percorso: {LIST_FILE}")

    except OSError as e:

        print(f"\nErrore durante il ripristino di list.txt: {e}")


# --------------------------------------------------
# SCELTA SELEZIONE AUTOMATICA
# --------------------------------------------------

def chiedi_selezione_automatica():

    print("\nCome vuoi scegliere le copertine?")
    print("1 - Automaticamente (seleziona sempre il primo risultato)")
    print("2 - Chiedere ogni volta")

    while True:

        scelta = input("\nScelta (1/2): ").strip()

        if scelta == "1":
            return True

        elif scelta == "2":
            return False

        print("Scelta non valida.")


# --------------------------------------------------
# CONVERSIONE TAG ID3v2.4 UTF-8
# --------------------------------------------------

def converti_tag_id3v24(cartella):

    file_mp3 = trova_file(cartella)

    print(f"\nTrovati {len(file_mp3)} file MP3.")
    print("I tag verranno convertiti in ID3v2.4 UTF-8.")
    print("L'audio non verrà ricodificato.")
    print("Gli artisti uniti da / verranno separati in valori ARTIST distinti.")
    print("I tag ID3v2.4 useranno separatori NULL compatibili con Mp3tag.")
    print("Consigliato: effettuare prima un backup della cartella.")

    if not file_mp3:
        return

    conferma = input(
        "\nPremi INVIO per iniziare (0 per annullare): "
    ).strip()

    if conferma == "0":
        print("Operazione annullata.")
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
                print("Nessun tag ID3 presente: salto.")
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
                print("Già ID3v2.4 UTF-8: nessuna modifica.")
                gia_aggiornati += 1
                continue

            audio.save(file, v2_version=4)

            print("Convertito in ID3v2.4 UTF-8.")
            convertiti += 1
            scrivi_log(f"CONVERSIONE ID3v2.4 | {file}")

        except KeyboardInterrupt:
            print("\nInterruzione richiesta.")
            print("I file già elaborati sono stati salvati.")
            break

        except Exception as e:
            print(f"Errore: {e}")
            scrivi_log(f"ERRORE CONVERSIONE ID3v2.4 | {file} | {e}")
            errori += 1

    print("\n" + "=" * 55)
    print("CONVERSIONE TERMINATA")
    print(f"File convertiti: {convertiti}")
    print(f"Già aggiornati: {gia_aggiornati}")
    print(f"File saltati: {saltati}")
    print(f"Errori: {errori}")
    print(f"Log: {LOG}")
    print("=" * 55)


# --------------------------------------------------
# MENU PRINCIPALE
# --------------------------------------------------

def main():

    print("=" * 55)
    print("             MOJA MUSIC MANAGER")
    print("=" * 55)

    print("\nDOWNLOAD")
    print("  1 - Download da lista (YouTube)")
    print("  2 - Download manuale di un brano (YouTube)")

    print("\nCOPERTINE")
    print("  3 - Ricerca e sostituzione delle copertine")
    print("  4 - Ricerca delle copertine mancanti")
    print("  5 - Applicazione della copertina predefinita")
    print("  6 - Gestione della copertina di un singolo brano")

    print("\nTAG")
    print("  7 - Modifica titolo, artista e nome file")

    print("\nCONVERSIONE TAG")
    print("  8 - Conversione tag MP3 in ID3v2.4 UTF-8")

    print("\nSTRUMENTI")
    print("  9 - Ripristino del modello list.txt")

    print("\n  0 - Esci")

    while True:

        scelta = input("\nSeleziona un'operazione: ").strip()

        if scelta in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9"):
            break

        print("Scelta non valida.")

    if scelta == "0":
        print("Chiusura di Moja Music Manager.")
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
        print("\n\nOperazione interrotta dall'utente.")

