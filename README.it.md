dicam@sbcpi5:/Storage/dicam/NAS/Downloader/Moja Music Manager $ cat README.md 
# Moja Music Manager

**Moja Music Manager** è un programma da terminale scritto in Python per gestire raccolte musicali in formato MP3. Riunisce in un unico menu le funzioni di download dei brani, ricerca e gestione delle copertine e modifica di alcuni metadati ID3.

Il progetto è pensato per chi desidera organizzare la propria libreria musicale senza dover modificare manualmente ogni file con un editor di tag.

> **Stato del progetto:** progetto personale in evoluzione. Verifica sempre le modifiche su una copia della tua libreria prima di elaborare molti file.

---

## Indice

- [Funzionalità](#funzionalità)
- [Struttura del progetto](#struttura-del-progetto)
- [Requisiti](#requisiti)
- [Installazione](#installazione)
- [Avvio](#avvio)
- [Guida alle funzioni](#guida-alle-funzioni)
  - [Download](#download)
  - [Copertine](#copertine)
  - [Tag](#tag)
  - [Conversione dei tag](#conversione-dei-tag)
  - [Strumenti](#strumenti)
- [Formato di `list.txt`](#formato-di-listtxt)
- [File di supporto e log](#file-di-supporto-e-log)
- [Note e precauzioni](#note-e-precauzioni)
- [Risoluzione dei problemi](#risoluzione-dei-problemi)

---

## Funzionalità

| Gruppo | Funzione | Descrizione |
|---|---|---|
| Download | Download da lista | Avvia il download dei brani definiti in `list.txt`. |
| Download | Download manuale | Avvia il download di un singolo brano tramite lo script `download.py`. |
| Copertine | Ricerca e sostituzione | Cerca una copertina online e sostituisce quella già incorporata nel file. |
| Copertine | Ricerca delle copertine mancanti | Cerca e aggiunge copertine solo ai brani che ne sono privi. |
| Copertine | Copertina predefinita | Applica `default.png` esclusivamente ai brani senza copertina. |
| Copertine | Gestione singolo brano | Consente di eliminare, cercare o sostituire la copertina di un MP3 selezionato. |
| Tag | Modifica metadati | Modifica titolo, artisti e nome del file MP3. Supporta più valori ARTIST separati. |
| Tag | Conversione ID3v2.4 UTF-8 | Converte i tag MP3 in ID3v2.4 con codifica UTF-8 e gestisce i valori ARTIST multipli. |
| Strumenti | Ripristino lista | Ricrea `list.txt` con il modello iniziale. |

## Struttura del progetto

Per utilizzare tutte le funzioni, mantieni i file principali nella stessa cartella:

```text
Moja-Music-Manager/
├── MojaMusicManager.py
├── download.py
├── list.txt
├── default.png          # Facoltativo: necessario per la copertina predefinita
└── README.md
```

- `MojaMusicManager.py`: programma principale e menu.
- `download.py`: componente separato che gestisce i download da YouTube.
- `list.txt`: elenco dei brani da scaricare in modalità multipla.
- `default.png`: immagine PNG usata dalla funzione Copertina predefinita.
- `README.md`: questa documentazione.

**Importante:** `MojaMusicManager.py` richiama `download.py` dalla stessa directory. Le funzioni di gestione delle copertine e dei tag possono essere utilizzate anche senza avviare un download, ma le due modalità del gruppo Download richiedono il file `download.py`.

## Requisiti

- Python 3.10 o successivo consigliato.
- Connessione Internet per la ricerca delle copertine e per i download.
- `requests` e `mutagen` per il programma principale.
- Per le funzioni di download: dipendenze richieste da `download.py`, tra cui `yt-dlp` e FFmpeg.

### Installazione delle dipendenze su Ubuntu / Debian

È consigliato utilizzare un ambiente virtuale Python, evitando di installare pacchetti globalmente nel sistema.

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip ffmpeg
```

Dalla cartella del progetto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install requests mutagen yt-dlp
```

Se `download.py` richiede ulteriori pacchetti Python, installa anche quelli indicati nel suo codice o nella sua documentazione.

> FFmpeg è un programma di sistema: installarlo con il gestore pacchetti della distribuzione è generalmente la soluzione più semplice.

## Avvio

Entra nella cartella del progetto e avvia:

```bash
python MojaMusicManager.py
```

In alternativa, puoi renderlo eseguibile:

```bash
chmod +x MojaMusicManager.py
./MojaMusicManager.py
```

Il programma mostra un menu organizzato in cinque gruppi: **DOWNLOAD**, **COPERTINE**, **TAG**, **CONVERSIONE TAG** e **STRUMENTI**.

Quando viene richiesta una cartella, inserisci il percorso della directory che contiene i file MP3 da gestire. La ricerca dei file è ricorsiva: vengono considerati anche gli MP3 presenti nelle sottocartelle.

---

## Guida alle funzioni

### Download

#### 1. Download da lista

Avvia `download.py` in modalità multipla. I brani da scaricare vengono letti dal file `list.txt` presente nella cartella del programma.

La sintassi e i campi del file sono descritti nella sezione [Formato di `list.txt`](#formato-di-listtxt).

#### 2. Download manuale di un brano

Avvia `download.py` in modalità singolo brano. La destinazione scelta viene passata allo script di download.

Entrambe le modalità richiedono `download.py` e le sue dipendenze.

### Copertine

Le funzioni di ricerca utilizzano l'API di ricerca di iTunes per individuare i brani e recuperare l'immagine associata. Il programma mostra i risultati disponibili quando è prevista la selezione manuale.

#### 3. Ricerca e sostituzione delle copertine

Esamina gli MP3 nella cartella selezionata e cerca una copertina usando i tag **Titolo** e **Artista** del file.

Questa modalità sostituisce la copertina già presente. Prima di procedere, è possibile scegliere:

- **Selezione automatica:** utilizza il primo risultato restituito dalla ricerca.
- **Selezione manuale:** mostra i risultati e permette di scegliere quello corretto per ogni brano.

Se titolo o artista non sono disponibili, il brano viene saltato.

#### 4. Ricerca delle copertine mancanti

Funziona come la ricerca e sostituzione, ma non modifica i file che contengono già una copertina.

Anche qui è possibile scegliere la selezione automatica del primo risultato oppure quella manuale.

#### 5. Applicazione della copertina predefinita

Applica il file `default.png` a tutti e soli i brani MP3 che non hanno già una copertina incorporata.

Il file deve:

- chiamarsi esattamente `default.png`;
- trovarsi nella stessa directory di `MojaMusicManager.py`;
- essere un'immagine PNG valida.

I brani che possiedono già una copertina vengono saltati. Questa funzione non sostituisce le copertine esistenti.

#### 6. Gestione della copertina di un singolo brano

Permette di cercare un MP3 per nome o parte del nome e gestire individualmente la sua copertina.

Le operazioni disponibili sono:

1. eliminare la copertina;
2. cercare una copertina usando titolo e artista già presenti nei tag;
3. cercare una copertina usando titolo e artista inseriti manualmente;
4. applicare `default.png`, sostituendo l'eventuale copertina esistente;
5. selezionare un altro file.

### Tag

#### 7. Modifica titolo, artista e nome file

Permette di selezionare un MP3 e modificare tre elementi:

| Campo | Elemento modificato | Tag ID3 |
|---|---|---|
| Titolo | Titolo del brano nei metadati | `TIT2` |
| Artista | Artista/interprete nei metadati | `TPE1` |
| Nome file | Nome fisico del file sul disco | Non è un tag ID3 |

Il programma mostra i valori attuali e chiede i nuovi valori. Lasciare un campo vuoto mantiene il valore esistente. Per inserire più artisti, usa `\\` come separatore: per esempio `Belle \\ Sebastian`. Il programma salva i nomi come valori ARTIST distinti nei tag ID3v2.4 UTF-8.

Prima di applicare le modifiche viene mostrato un riepilogo e viene richiesta conferma. La rinomina mantiene l'estensione originale del file e viene rifiutata se nella stessa cartella esiste già un file con il nome di destinazione.

Questa funzione non è un editor completo di tutti i campi ID3: interviene solamente su titolo, artista e nome del file. Non modifica intenzionalmente la copertina o gli altri metadati.

### Conversione dei tag

#### 8. Conversione tag MP3 in ID3v2.4 UTF-8

Converte i tag ID3 dei file MP3 presenti nella cartella selezionata e nelle sue sottocartelle, portandoli al formato **ID3v2.4 con codifica UTF-8**.

La conversione:

- imposta UTF-8 sui frame ID3 che supportano un campo di codifica;
- salva i tag nel formato ID3v2.4;
- non ricodifica né modifica il flusso audio;
- salta i file senza tag ID3;
- riconosce i file già aggiornati e li lascia invariati quando non serve intervenire;
- mostra al termine il riepilogo dei file convertiti, già aggiornati, saltati e degli eventuali errori.

##### Gestione degli artisti multipli

Se un valore ARTIST contiene più nomi separati da `/` oppure dal separatore `\\` usato dal programma, la funzione prova a ricostruire i singoli artisti e li salva come valori ARTIST distinti in ID3v2.4. L'eccezione esplicita è `AC/DC`, che viene mantenuto come nome unico.

**Nota:** la barra `/` può anche far parte del nome di un artista o di un progetto musicale. In quel caso la separazione automatica potrebbe non essere adatta: controlla i tag dopo la conversione e conserva sempre un backup prima di elaborare una libreria intera.

La funzione non scarica né modifica i file audio: interviene sui metadati ID3. È comunque consigliato effettuare un backup prima dell'operazione.

### Strumenti

#### 9. Ripristino del modello `list.txt`

Ricrea `list.txt` nella directory del programma, sovrascrivendo il contenuto eventualmente presente con il modello iniziale.

**Attenzione:** eventuali voci personalizzate già presenti in `list.txt` vengono perse. Se vuoi conservarle, crea prima una copia del file.

---

## Formato di `list.txt`

Ogni voce di download utilizza quattro campi:

```text
sreach="ricerca YouTube"; file="nome_file"; title="Titolo brano"; author="Artista"
```

| Campo | Significato |
|---|---|
| `sreach` | Testo da cercare su YouTube. Il nome del campo è scritto intenzionalmente `sreach` per rispettare il parser dello script. |
| `file` | Nome del file MP3 da creare, senza estensione. |
| `title` | Titolo da inserire nei metadati del brano. |
| `author` | Artista o elenco di artisti da inserire nei metadati. |

Esempio:

```text
sreach="Daft Punk Get Lucky"; file="Get Lucky"; title="Get Lucky"; author="Daft Punk"
sreach="Coldplay Viva La Vida"; file="Viva La Vida"; title="Viva La Vida"; author="Coldplay"
```

### Più artisti

Per separare più artisti nel campo `author` è possibile usare una o più barre inverse:

```text
author="Artista Uno\Artista Due"
```

Anche la forma con due barre inverse è supportata:

```text
author="Artista Uno\\Artista Due"
```

### Commenti e righe vuote

Le righe vuote vengono ignorate. Le righe che iniziano con `#` sono commenti e non vengono interpretate come brani.

Esempio:

```text
# Brano di esempio
sreach="Nome brano"; file="Nome brano"; title="Nome brano"; author="Nome artista"
```

---

## File di supporto e log

### `default.png`

Immagine PNG facoltativa, necessaria esclusivamente per le funzioni che applicano la copertina predefinita.

### `list.txt`

File di configurazione del download multiplo. Può essere modificato con un normale editor di testo. La voce **Ripristino del modello `list.txt`** ne sovrascrive il contenuto.

### Log

Le operazioni sulle copertine e sui tag scrivono informazioni nel file:

```text
~/scarica_copertine.log
```

Su Linux, `~` indica la directory home dell'utente che esegue il programma.

---

## Note e precauzioni

- **Backup:** prima di eseguire operazioni su intere librerie, crea una copia dei file MP3.
- **Sostituzione copertine:** la modalità di sostituzione rimuove la copertina incorporata e ne inserisce una nuova.
- **Copertina predefinita:** la modalità dedicata non sostituisce le copertine già presenti; la gestione del singolo brano, invece, può applicarla in sostituzione.
- **Selezione automatica:** il primo risultato di ricerca potrebbe non essere quello corretto. Per librerie con titoli simili, la selezione manuale è più prudente.
- **Tag:** la modifica riguarda titolo e artisti nei tag ID3 e il nome fisico del file. Non è un editor universale di metadati.
- **Conversione ID3v2.4:** modifica i metadati, non l'audio. Effettua comunque un backup: la conversione può riscrivere i frame ID3 e interpretare `/` come separatore tra artisti (tranne il caso esplicito `AC/DC`).
- **Servizi esterni:** la ricerca delle copertine dipende dalla disponibilità dell'API iTunes e dalla connessione Internet.
- **Diritti sui contenuti:** la disponibilità tecnica di una copertina tramite un servizio online non implica che l'immagine sia priva di copyright. Verifica i termini del servizio e i diritti applicabili prima di redistribuire immagini o file modificati.

## Risoluzione dei problemi

### `download.py` non trovato

Verifica che `download.py` si trovi nella stessa directory di `MojaMusicManager.py`.

### `ModuleNotFoundError: No module named 'requests'`

Attiva l'ambiente virtuale e installa le dipendenze:

```bash
source .venv/bin/activate
python -m pip install requests mutagen
```

### La copertina predefinita non viene trovata

Controlla che `default.png` sia nella stessa directory di `MojaMusicManager.py` e che il nome sia scritto esattamente così.

### Nessuna copertina trovata

Controlla che il file MP3 abbia i tag Titolo (`TIT2`) e Artista (`TPE1`) compilati correttamente e che la connessione Internet funzioni.

---

## Contributi

Segnalazioni, correzioni e proposte di miglioramento sono benvenute. Prima di inviare modifiche, verifica il comportamento delle funzioni su file MP3 di prova e descrivi chiaramente le modifiche apportate.

dicam@sbcpi5:/Storage/dicam/NAS/Downloader/Moja Music Manager $ 
