# Archimista — Porting Python/Django

Riscrittura in Python/Django di [Archimista](https://github.com/ProgettoArchimista/archimista/), software per la descrizione di archivi storici, originariamente sviluppato in Ruby on Rails. Riprende anche alcune novità di [Archimista 4.0](https://github.com/francesco74/archimista), la versione mantenuta dalla Provincia di Lucca (vedi [Crediti](#crediti)).

![Schermata della versione Python di Archimista](snapshot.webp)

---

## Licenza

Questo programma è **software libero**, distribuito sotto i termini della **GNU General Public License versione 2** (o successiva).

```
Archimista Python/Django — Porting del software Archimista
Copyright (C) 2026 [Dorian Soru / doriansoru (chiocciola) gmail (punto) com]

Questo programma è software libero; è lecito redistribuirlo e/o modificarlo
secondo i termini della GNU General Public License come pubblicata dalla
Free Software Foundation; versione 2 della Licenza, o (a tua scelta) qualsiasi
versione successiva.

Questo programma è distribuito nella speranza che risulti utile, ma
SENZA ALCUNA GARANZIA; senza neppure la garanzia implicita di
COMMERCIABILITÀ o IDONEITÀ PER UNO SCOPO PARTICOLARE. Vedi la GNU
General Public License per ulteriori dettagli.

Una copia della GNU General Public License è inclusa con questo software
(file LICENSE). In alternativa, visita:
https://www.gnu.org/licenses/old-licenses/gpl-2.0.html
```

Il progetto originale Archimista è Copyright © 2011–2019:

- Direzione Generale per gli Archivi
- ICAR – Istituto Centrale per gli Archivi
- Regione Lombardia, Direzione Generale Autonomia e Cultura
- Università degli Studi di Pavia
- Politecnico di Milano
- Regione Piemonte

Questo porting è un'**opera derivata** del progetto originale e, per le parti
indicate nei [Crediti](#crediti), di Archimista 4.0 della Provincia di Lucca,
anch'esso sotto GNU GPL v2 o successive. Deve pertanto
essere distribuito sotto la medesima licenza GPL, ai sensi dell'articolo 2
della GNU GPL v2.

---

## Crediti

<!-- crediti:inizio (si modificano in archimista_python/crediti.md, poi: python documenti.py --aggiorna) -->

### Progetto originale Archimista (Ruby on Rails)

**Promozione e finanziamento** (2018–in corso)

- [Direzione Generale per gli Archivi](http://www.archivi.beniculturali.it/)
- [ICAR – Istituto Centrale per gli Archivi](http://www.icar.beniculturali.it/)
- [Regione Lombardia, Direzione Generale Istruzione, Formazione e Cultura](http://www.regione.lombardia.it/wps/portal/istituzionale/HP/istituzione/direzioni-generali/direzione-generale-autonomia-e-cultura)
- [Università degli Studi di Pavia](http://www.unipv.eu/site/home.html)
- [Politecnico di Milano](https://www.polimi.it/)
- [Regione Piemonte](https://www.regione.piemonte.it/)

**Sviluppo versioni 2.0.0 e 2.1.0**

- Sviluppo: [TAI S.a.s.](http://www.taisas.com/), Milano

**Comitato di pilotaggio**

- Politecnico di Milano
- Regione Lombardia, Direzione Generale Culture, Identità e Autonomie
- Soprintendenza archivistica della Lombardia

Per la cronologia completa dei contributi (2010–2018), vedere il file
[CREDITS.md](https://github.com/ProgettoArchimista/archimista/blob/master/CREDITS.md) nella repository originale.

### Archimista 4.0 (Provincia di Lucca)

[github.com/francesco74/archimista](https://github.com/francesco74/archimista) è la versione adottata
dalla Rete Documentaria Lucchese, derivata da Archimista 3.1.1 di ICAR e mantenuta dalla
**Provincia di Lucca, Rete Documentaria Lucchese – sezione Archivi**
([sito](http://bibliolucca.it/SebinaOpacLUA/article/rete-archivistica-lucchese-sezione-archivi/archivi)).
Licenza: GNU GPL v2 o successive.

Da lì questo porting ha preso spunto per:

- la ricerca nelle schede, per campo e con filtri;
- gli export ICAR-IMPORT e SAN;
- i campi aggiuntivi delle schede ICCD e delle fonti;
- lo scambio di file AEF, provato nei due sensi con la 4.0.

Il codice è riscritto in Python. Questo progetto non è collegato alla Provincia di Lucca.

### Porting Python/Django

**Sviluppo**: [Dorian Soru / &#x64;&#x6f;&#x72;&#x69;&#x61;&#x6e;&#x73;&#x6f;&#x72;&#x75;&#x40;&#x67;&#x6d;&#x61;&#x69;&#x6c;&#x2e;&#x63;&#x6f;&#x6d;]

**Strumenti utilizzati**: Il porting è stato sviluppato con l'assistenza di
**Qwen** (modello di intelligenza artificiale di Alibaba Cloud), che ha
supportato la riscrittura del codice, il refactoring, la scrittura dei test,
la risoluzione di bug e la documentazione. **Claude** (modello di intelligenza
artificiale di Anthropic, tramite Claude Code) è stato usato per il controllo del
codice (sicurezza, confronto con Archimista Ruby, prove di scambio con la 4.0) e per
le parti riprese da Archimista 4.0, le correzioni alle maschere e gli estremi
cronologici, con i relativi test. Il codice prodotto è di esclusiva
titolarità dello sviluppatore umano che ne ha guidato, verificato e validato
ogni modifica.

### Librerie

Django, django-select2, WeasyPrint, lxml, Pillow e Markdown per Python; jQuery, Bootstrap, Bootstrap Icons,
jsTree, Font Awesome e Quill nelle pagine. Ognuna ha la propria licenza libera.

<!-- crediti:fine -->

**Versione corrente**: v0.69.0

**Stato del porting**: le funzionalità principali di Archimista Ruby sono state
replicate in Python/Django, con l'aggiunta di export XML (SAN, EAD/ICAR-IMPORT,
METS; per i backup usare l'AEF), refactoring modulare dell'AEF exporter e **installer Windows standalone**
(.exe) che include Python embedded e configurazione guidata. Per che cosa c'è e che cosa manca, vedere
[COMPLETION_STATUS.md](markdown_porting/COMPLETION_STATUS.md) e
[CHANGELOG.md](markdown_porting/CHANGELOG.md) nella directory
`markdown_porting/`.

---

## Funzionalità

### Core archivistico

- **Complessi archivistici (Fond)**: CRUD completo con 7 tab (Descrizione, Altre informazioni, Accesso, Relazioni, Fonti, Compilatori, Estremi cronologici)
- **Unità archivistiche (Unit)**: CRUD completo con classificazione, schede speciali SC2/ICCD/FSC/FE
- **Soggetti produttori (Creator)**: CRUD completo con 5+ tab
- **Soggetti conservatori (Custodian)**: CRUD completo con 7 tab
- **Progetti**: CRUD completo con responsabilità e stakeholder
- **Fonti (Source)**, **Voci di indice (Heading)**, **Anagrafiche (Anagraphic)**, **Forme documentarie (DocumentForm)**, **Profili istituzionali (Institution)**, **Compilatori (Editor)**, **Titolario (Classification)**
- **Oggetti digitali**: upload file con generazione automatica thumbnail (Pillow)

### Navigazione

- **Livelli apribili nella pagina del complesso**: si arriva alle unità senza passare per le schede intermedie
- **Albero archivistico interattivo** (jsTree): espandi/collassa, apri la scheda (doppio clic), rinomina (pulsante o F2), drag & drop, cestino, ripristino
- **Classificazione di massa**: seleziona più unità e spostale sotto un fondo o una classificazione

### Import/Export

- **Import AEF**: compatibilità totale con il formato di esportazione di Archimista Ruby
- **Import XML**: ICAR-IMPORT e singoli EAD3, EAC-CPF, SCONS2, con l'elenco dei dati non importati
- **Export AEF**: round-trip completo (esporta → reimporta senza perdita di dati)
- **Export CSV**: esportazione unità con filtri
- **Testo formattato**: grassetto, corsivo, elenchi e collegamenti nei testi lunghi, con un editor visuale che salva in Textile, come Archimista Ruby
- **Elenchi di un complesso**: struttura, lista ed etichette delle unità (anche CSV ed Excel), lista dei soggetti produttori
- **Report PDF/RTF**: inventario, progetto e conservatore, con i campi di Ruby più le schede ICCD, fascicolo personale ed edilizia; i campi da stampare si scelgono in "Impostazioni report"

### Strumenti

- **Controllo qualità**: analisi completezza e consistenza dati per fondi, creatori e conservatori
- **Ricerca avanzata**: in tutti i campi, senza distinguere maiuscole e accenti; tutte le parole, almeno una o frase esatta; filtri per tipo di scheda, fondo (sottofondi compresi), tipo, pubblicati
- **Autori**: di ogni scheda si registrano autore e ultimo autore
- **Compilatori**: gestione dei curatori delle schede
- **[Manuale](manuale/README.md)**: con F1 o il "?" si apre alla parte che riguarda la pagina in cui ci si trova; anche offline, con ricerca e video tutorial
- **Informazioni su Archimista**, nel menu dell'utente: versione, licenza e crediti

### In più rispetto ad Archimista

Funzioni che non ci sono né in Archimista 3.1.1 né nella 4.0 di Lucca. Quelle riprese dalla 4.0 sono nei [Crediti](#archimista-40-provincia-di-lucca).

- **Fai posto**: sposta un'unità a un altro numero, o apre e chiude un posto vuoto, facendo scorrere le altre; a richiesta aggiorna anche le segnature; con anteprima
- **Tabella delle unità**: "Salva e passa alla successiva" per datare molte unità di seguito
- **Duplica** un'unità o un complesso: la copia si apre in modifica, per cambiare solo quello che è diverso
- **Precedente e successiva** nella scheda dell'unità, nell'ordine del complesso
- **Riordino ed elenchi**: le segnature seguono i numeri ("b. 2" prima di "b. 10") e quelle vuote vanno in fondo
- **Titolario di classificazione**, con le unità assegnate a ogni voce
- **Import**: elenco dei dati del file XML che non hanno un campo; avviso sui possibili doppioni; prima di annullare un import si vede che cosa si perderebbe in più
- **Report**: si possono stampare anche schede ICCD, fascicolo personale, edilizia e oggetti digitali; il report di progetto comprende i complessi senza conservatore; elenchi delle unità in un vero file Excel (`.xlsx`)
- **Estremi cronologici dei conservatori** e **note biografiche** di complessi e produttori
- **Copia del database** a ogni avvio
- **Password dimenticata**: l'amministratore ne riceve una nuova con un doppio clic (Windows), senza toccare l'archivio

Che cosa invece manca: [COMPLETION_STATUS.md](markdown_porting/COMPLETION_STATUS.md).

### Autenticazione

- Login obbligatorio per tutte le pagine
- Cambio password obbligatorio al primo accesso
- Più utenti con tre ruoli: sola lettura, redattore, amministratore (vedi [Utenti e ruoli](#utenti-e-ruoli))
- Blocco temporaneo dopo troppi tentativi falliti, scadenza della sessione

---

## Requisiti

- **Python** 3.11 o superiore
- **pip** (_pip installs packages_, il gestore di pacchetti per Python)
- **SQLite**, già compreso in Python

---

## Installazione rapida (Linux / macOS)

### 1. Clona la repository

```bash
git clone https://github.com/doriansoru/archimista-python.git
cd archimista-python
```

### 2. Crea l'ambiente virtuale

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Installa le dipendenze

```bash
pip install -r requirements.txt
```

### 4. Inizializza il database

Esegui lo script di setup completo:

```bash
bash setup.sh
```

Oppure, passo per passo:

```bash
python manage.py migrate
python seed.py              # opzionale: dati di esempio (solo in un archivio vuoto)
python seed_admin_user.py   # crea l'utente admin
```

### 5. Avvia il server di sviluppo

```bash
python manage.py runserver
```

Gli errori dettagliati nel browser sono disattivati; per attivarli durante lo
sviluppo: `DJANGO_DEBUG=1 python manage.py runserver`.

---

## Installazione rapida (Windows)

### 1. Clona la repository

Apri PowerShell:

```powershell
git clone https://github.com/doriansoru/archimista-python.git
cd archimista-python
```

### 2. Crea l'ambiente virtuale

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> **Nota:** se PowerShell blocca l'attivazione, esegui prima:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 3. Installa le dipendenze

```powershell
pip install -r requirements.txt
```

### 4. Inizializza il database

Esegui lo script di setup:

```powershell
.\setup.bat
```

Oppure, con dati minimi (senza dati di esempio):

```powershell
.\setup.bat --no-seed
```

Oppure, passo per passo:

```powershell
python manage.py migrate
python seed.py              # opzionale: dati di esempio
python seed_admin_user.py   # crea l'utente admin
```

### 5. Avvia il server di sviluppo

```powershell
python manage.py runserver
```

Apri il browser su **http://127.0.0.1:8000/** ed effettua il login con le
credenziali stampate dallo script di setup.

---

## Installer Windows (.exe)

A partire dalla versione **v0.55.0**, è disponibile un sistema di build che
consente di generare un **installer Windows autonomo** (.exe) che non richiede
l'installazione preventiva di Python, pip o dipendenze. L'installer include
tutto il necessario: Python embedded, Django, tutte le librerie, file del
progetto e una procedura guidata di configurazione al primo avvio.

### Come funziona

Il processo di build ha due fasi:

1. **PyInstaller** — Bundla Python + tutte le dipendenze in un eseguibile standalone
2. **Inno Setup** — Crea un installer Windows con procedura guidata

### Release su GitHub

Il workflow **Build Windows Release** (scheda Actions, avvio manuale con il numero di versione)
costruisce il programma e l'installer, li prova (primo avvio, login, PDF, password dimenticata, installazione,
aggiornamento, disinstallazione) e, se tutto funziona, pubblica `Archimista-Setup-<versione>.exe`.
Togliendo la spunta a "Pubblica la release" fa solo la prova.

### Installare Archimista

1. Scarica `Archimista-Setup-<versione>.exe` dalle [release](https://github.com/doriansoru/archimista-python/releases) e aprilo.
   Non serve la password di amministratore: si installa nella cartella personale.
2. Windows può avvisare che l'autore è sconosciuto, perché l'installer non ha una firma digitale a pagamento:
   **Ulteriori informazioni** → **Esegui comunque**.
3. Al primo avvio si apre da solo un file con la password temporanea di `admin`: il programma chiede subito di cambiarla.

**Aggiornare:** chiudi Archimista e apri il nuovo installer: schede e allegati restano. **Disinstallare** toglie il
programma ma non l'archivio, che resta nella sua cartella.

**Se usavi lo zip** (fino alla v0.59.0): installa senza avviare, poi copia dalla vecchia cartella in quella nuova
(`%LOCALAPPDATA%\Programs\Archimista`) `db.sqlite3`, `secret_key.txt`, `first_run.done`, `media` e `backup`.

### Come costruire l'installer (su Windows)

```cmd
REM Dalla directory python_rewrite\
build_all.bat
```

Lo script:
1. Esegue `build_installer.bat` (PyInstaller)
2. Compila `archimista_installer.iss` con Inno Setup
3. Produce `output\Archimista-Setup-<versione>.exe`

### Cosa include l'installer

- **Python 3.x embedded** (nessuna installazione Python richiesta)
- **Django + tutte le dipendenze** (WeasyPrint, Pillow, lxml, ecc.)
- **Tutti i file del progetto** (template, migrazioni, seed script)
- **Configurazione guidata al primo avvio**:
  - Applicazione migrazioni database
  - Popolamento vocabolari controllati
  - Popolamento tipologie di fonte
  - **Domanda interattiva**: vuoi i dati di esempio? (s/N), solo se l'archivio è vuoto
  - Creazione utente admin con password temporanea
  - Avvio automatico del server, apertura del browser e del file con la password iniziale

### Per i manutentori

| File | Scopo |
|------|-------|
| `archimista_launcher.py` | Launcher intelligente (gestisce first-run setup) |
| `archimista.spec` | Specifica PyInstaller (import, data files, esclusioni) |
| `build_installer.bat` | Script build PyInstaller (Fase 1) |
| `archimista_installer.iss` | Script Inno Setup (Fase 2) |
| `build_all.bat` | Orchestratore one-click (entrambe le fasi); la versione come argomento: `build_all.bat 0.69.0` |
| `Password dimenticata.bat` | Il doppio clic per l'amministratore: lancia `Archimista.exe --password-dimenticata` |
| `requirements-build.txt` | Dipendenze di build (PyInstaller) |
| `INSTALLER_BUILD.md` | Documentazione completa del processo di build |

Per istruzioni dettagliate, vedere [INSTALLER_BUILD.md](INSTALLER_BUILD.md).

### Requisiti di build

- **Python 3.10+** (64-bit) + virtual environment con dipendenze
- **PyInstaller**: `pip install -r requirements-build.txt`
- **Inno Setup 6.x** (gratuito): https://jrsoftware.org/isdl.php

### Note

- L'installer pesa circa **42 MB** (include Python e tutte le librerie)
- L'installer funziona anche senza Python installato sul sistema target
- Per testare il bundle PyInstaller senza creare l'installer: `build_installer.bat`
- Per ricominciare da un archivio vuoto: cancellare `first_run.done` e `db.sqlite3` (**si perdono tutte le schede**).
  Per una password dimenticata non serve: vedi [Password dimenticata](#password-dimenticata)

---

## Installazione manuale (passo per passo)

Se preferisci controllare ogni passaggio:

```bash
# Attiva il virtual environment
source venv/bin/activate

# Crea il database
python manage.py migrate

# Vocabolari controllati (li crea già migrate: serve solo a ripristinarli)
python seed_vocabularies.py

# Tipologie di fonte (come sopra: serve solo a ripristinarle)
python seed_source_types.py

# (Opzionale) Inserisci dati di esempio, solo in un archivio vuoto
python seed.py

# Crea l'utente admin
python seed_admin_user.py

# Avvia il server
python manage.py runserver
```

### Aggiornamento

Dopo aver scaricato una nuova versione applica le migrazioni:
`python manage.py migrate` (l'eseguibile Windows lo fa da solo all'avvio).

---

## Utenti e ruoli

Gli utenti si gestiscono dal menu con il proprio nome → **Utenti** (solo amministratori).

| Ruolo | Può |
|---|---|
| Sola lettura | consultare, cercare, esportare, stampare i report |
| Redattore | anche creare, modificare, eliminare e importare schede |
| Amministratore | anche gestire gli utenti e accedere a `/admin/` |

Dopo 5 tentativi di accesso falliti il nome utente resta bloccato per 15 minuti da quel
computer (riavviare il programma toglie il blocco). La sessione scade dopo 8 ore di
inattività o alla chiusura del browser.

### Password dimenticata

Dimenticare la password non fa perdere niente: l'archivio non è cifrato con la password.

- **Un utente:** un amministratore gliene assegna una nuova dalla pagina **Utenti**.
- **L'amministratore, su Windows:** doppio clic su **Password dimenticata** nella cartella del programma
  (con l'installer è anche nel menu Start). Mostra una password temporanea; l'archivio non viene toccato.
- **L'amministratore, da sorgente:** `python seed_admin_user.py`.

### Protezione dei dati

Il programma risponde solo sul computer in cui gira, ma il database (`db.sqlite3`), le copie (`backup/`) e gli
allegati (`media/`) **non sono cifrati**: chi può aprire la cartella può leggerli senza password.

- Su Linux e macOS il programma li rende leggibili solo dal proprietario, a ogni avvio.
- Su Windows l'installer usa la cartella personale: non spostare il programma in una condivisa o comune a più utenti.
- Se ci sono dati riservati, cifra il disco (BitLocker, FileVault, LUKS) e conserva la chiave di recupero.

---

## Struttura del progetto

```
archimista-python/
├── manage.py                          # Django management script
├── requirements.txt                   # Dipendenze Python
├── requirements-build.txt             # Dipendenze di build (PyInstaller)
├── setup.sh                           # Script di inizializzazione rapida
├── db.sqlite3                         # Database SQLite (generato)
│
├── seed.py                            # Dati di esempio
├── seed_admin_user.py                 # Crea utente admin
├── seed_vocabularies.py               # Ripristina i vocabolari controllati
├── seed_source_types.py               # Ripristina le tipologie di fonte
├── fix_sc2_card_types.py              # Fix retrocompatibilità SC2/SC3
│
├── archimista_launcher.py             # Launcher per installer Windows (v0.55.0)
├── archimista.spec                    # Specifica PyInstaller
├── archimista_installer.iss           # Script Inno Setup
├── build_installer.bat                # Build PyInstaller (Windows)
├── build_all.bat                      # Build completo one-click (Windows)
├── Password dimenticata.bat           # Nuova password per l'amministratore (Windows)
├── INSTALLER_BUILD.md                 # Documentazione installer
│
├── manuale/                           # Il manuale: lo mostra il programma, si legge anche su GitHub
├── tutorial/                          # Video tutorial, girati da soli su un archivio inventato
├── documenti.py, documenti.toml       # Documenti da rileggere, versione e crediti (vedi Sviluppo)
├── test_server.py, tests/             # Test server
├── tests_e2e/                         # Test nel browser (Playwright)
├── tests_bundle/                      # Prova del pacchetto PyInstaller e dell'installer
│
└── archimista_python/                 # Progetto Django
    ├── settings.py                    # Configurazione Django
    ├── urls.py                        # Routing URL
    ├── formats/it/formats.py          # Formati delle date nei campi
    ├── db_backup.py                   # Copia del database a ogni avvio
    ├── file_permissions.py            # Dati leggibili solo dal proprietario (Linux, macOS)
    ├── crediti.md, version.py         # Per "Informazioni su Archimista" e per il README
    ├── password_reset.py              # Password dimenticata dall'amministratore
    ├── static/vendor/                 # jQuery, Bootstrap, jsTree, icone (copie locali)
    │
    └── archive/                       # App principale
        ├── models/                    # Modelli database (130+)
        │   ├── core.py                # Group, Fond, Unit, Creator, Custodian...
        │   ├── extensions.py          # Estensioni per Fond, Unit, Creator, Custodian
        │   ├── relations.py           # Modelli relazionali (Rel*)
        │   ├── rows.py               # Righe ripetibili (SC2/FSC/FE)
        │   ├── sc2.py                 # Schede SC2 (disegni/foto)
        │   ├── iccd.py                # Schede ICCD (beni culturali)
        │   ├── fsc.py                 # FSC (fascicolo personale)
        │   ├── fe.py                  # FE (fascicolo di edilizia)
        │   ├── vocabulary.py          # Term, Vocabulary
        │   └── system.py             # Institution, Source, Project, Event...
        │
        ├── forms/                     # Form Django
        │   ├── fond.py                # FondForm + formset
        │   ├── unit.py                # UnitForm + formset
        │   ├── creator.py             # CreatorForm + formset
        │   ├── custodian.py           # CustodianForm + formset
        │   ├── project.py             # ProjectForm + formset
        │   ├── source.py              # SourceForm + formset
        │   ├── institution.py         # InstitutionForm + formset
        │   ├── sc2.py, iccd.py, fsc.py, fe.py
        │   └── ...
        │
        ├── views/                     # Viste
        │   ├── fond.py                # CRUD Fondi
        │   ├── unit.py                # CRUD Unità
        │   ├── creator.py             # CRUD Creator
        │   ├── custodian.py           # CRUD Custodian
        │   ├── reports.py             # Report PDF/RTF
        │   ├── export_aef.py          # Export AEF
        │   ├── export_csv.py          # Export CSV
        │   ├── advanced_search.py     # Ricerca avanzata
        │   ├── quality_checks.py      # Controllo qualità
        │   ├── digital_objects.py     # Oggetti digitali
        │   ├── editors.py             # Compilatori
        │   ├── users.py               # Gestione utenti
        │   ├── media.py               # Accesso protetto agli allegati
        │   ├── tree.py                # API albero
        │   └── ...
        │
        ├── templates/archive/         # Template HTML
        │   ├── base.html              # Layout base
        │   ├── fond_list.html, fond_detail.html, fond_form.html
        │   ├── unit_form.html, unit_detail.html
        │   ├── creator_*.html, custodian_*.html, project_*.html
        │   ├── units/partials/        # Partial per unità
        │   └── ...
        │
        ├── manual.py                  # Pagine del manuale, F1, ricerca nel manuale
        ├── permissions.py             # Ruoli e viste consentite
        ├── middleware.py              # Login obbligatorio, ruoli, durata sessione
        ├── login_lock.py              # Blocco dopo troppi login falliti
        ├── demo_data.py               # Dati di esempio
        ├── demo_guard.py              # Dati di esempio solo in un archivio vuoto
        ├── signals.py                 # Autori delle schede, file degli allegati eliminati
        ├── vocabularies.py            # Vocabolari controllati
        ├── languages.py               # Lingue ISO 639-2
        ├── admin.py                   # Registrazione Django Admin
        ├── import_utils.py            # Import AEF
        ├── xml_import.py              # Import ICAR-IMPORT, EAD3, EAC-CPF, SCONS2
        ├── xml_reader.py              # Lettura XML: testi, date, dati non usati
        ├── import_log.py              # Registro e annullamento degli import
        ├── aef_exporter/              # Export AEF modulare (v0.54.0)
        │   ├── __init__.py            # Orchestratore AEFExporter
        │   ├── constants.py           # Esclusioni, tabelle, MODEL_NAME_MAP
        │   ├── serializers.py         # model_to_dict, write_record, AEFEncoder
        │   ├── fond_units.py          # Export fondi + unità
        │   ├── extensions.py          # SC2/ICCD/FSC/FE, creator/source
        │   ├── relations.py           # major_entities, headings, sources
        │   ├── digital_objects.py     # Metadata + file inclusion
        │   ├── single_entity.py       # Mode 'not-full'
        │   ├── metadata.py            # metadata.json + ZIP packaging
        │   ├── xml_export.py          # Export XML: punto d'ingresso
        │   ├── icar_export.py         # ICAR-IMPORT (EAD3, EAC-CPF, SCONS2)
        │   ├── san_export.py          # CAT-SAN e METS-SAN
        │   └── xml_common.py          # Parti comuni agli export XML
        ├── aef_exporter.py            # Compatibilità legacy (thin shim)
        ├── report_content.py          # Campi e struttura dei report
        ├── report_lists.py            # Struttura, lista ed etichette unità, produttori
        ├── report_render.py           # Report in HTML (anteprima, PDF) e RTF
        └── textile.py                 # Formattazione Textile (editor in static/textile/)
```

---

## Compatibilità con Archimista Ruby

| Funzionalità | Ruby originale | Python/Django |
|---|---|---|
| Modelli database | ~129 | 130+ ✅ |
| Import AEF | ✅ | ✅ Completo |
| Import XML (ICAR-IMPORT, EAD3, EAC-CPF, SCONS2) | ✅ | ✅ |
| Export AEF | ✅ | ✅ Round-trip + modulare |
| Export XML (ICAR-IMPORT, SAN, METS) | ✅ | ✅ |
| Export PDF inventario | ✅ (wkhtmltopdf) | ✅ (WeasyPrint) |
| Export RTF | ✅ (RtfWriter) | ✅ (report_render.py) |
| Export CSV | ✅ | ✅ |
| Form unità | 6 tab | 6 tab ✅ |
| Form fondo | 6 tab | 6 tab ✅ |
| Form soggetto produttore | 5 tab | 5 tab ✅ |
| Form soggetto conservatore | 7 tab | 7 tab ✅ |
| Schede SC2/ICCD/FSC/FE | ✅ | ✅ |
| Albero interattivo | ✅ | ✅ (jsTree) |
| Vocabolari controllati | 30 | 30 ✅ |
| Controllo qualità | ✅ | ✅ |
| Autenticazione | Utenti e gruppi | Utenti con tre ruoli, senza gruppi |
| Installer Windows (.exe) | ❌ | ✅ (v0.55.0) |

Che cosa manca: vedi [COMPLETION_STATUS.md](markdown_porting/COMPLETION_STATUS.md#che-cosa-manca-rispetto-a-ruby).

### Differenze note

- **Autocomplete relazioni**: Ruby usa ricerca AJAX (livesearch/autocomplete),
  Python usa Select2 con ricerca. L'elenco completo si apre senza scrivere e
  si carica a gruppi di 25 voci scorrendo.
- **Export EAD da Ruby**: il template EAD di Ruby ha bug di nil-handling su
  dati importati da AEF Python (es. `fond_type` nil, `source_type` nil).
  Workaround: assegnare valori non-nil dalla console Ruby prima dell'export EAD.
- **Lingua**: le etichette dei form sono tradotte in italiano allineandosi a
  i18n Ruby. Non è ancora implementato il supporto multi-lingua.
- **Permessi**: i ruoli valgono per tutto l'archivio. Non ci sono i gruppi di Archimista
  Ruby, cioè schede visibili solo a una parte degli utenti.
- **Uso in rete**: l'app è pensata per girare sul proprio computer. Per esporla in rete
  servono HTTPS e un server web al posto di `runserver`.

---

## Troubleshooting

### Errore `no such table: archive_fond`

Il database non è stato inizializzato. Esegui:

```bash
python manage.py migrate
```

### Errore `Matching query does not exist` all'avvio

Mancano i vocabolari o i source_types. Esegui:

```bash
python seed_vocabularies.py
python seed_source_types.py
```

### Non riesco a fare il login

Con la versione Windows vedi [Password dimenticata](#password-dimenticata). Da sorgente, se l'utente
admin non esiste o hai perso la password, questo script lo crea o gli assegna una nuova password temporanea:

```bash
python seed_admin_user.py
```

Dopo 5 tentativi sbagliati l'accesso resta bloccato per 15 minuti: riavviando il programma
il blocco si toglie.

### Errore `no such column` dopo un aggiornamento

Mancano le migrazioni della nuova versione. Fai una copia di `db.sqlite3`, poi:

```bash
python manage.py migrate
```

### Il server non si avvia

Verifica che il virtual environment sia attivo:

```bash
source venv/bin/activate
python manage.py check
```

### WeasyPrint non si installa

WeasyPrint richiede dipendenze di sistema (Pango, GDK-Pixbuf). Su Ubuntu/Debian:

```bash
sudo apt install libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf2.0-0 libffi-dev
pip install weasyprint
```

Su macOS:

```bash
brew install pango gdk-pixbuf libffi
pip install weasyprint
```

---

## Sviluppo

### Eseguire i test

```bash
# Verifica integrità progetto
python manage.py check

# Test server
python test_server.py

# Test E2E nel browser (Playwright)
python -m pytest tests_e2e

# Prova di un pacchetto PyInstaller già costruito
python tests_bundle/smoke_bundle.py dist/archimista

# Prova dell'installer: solo su Windows, dove Archimista non è già installato
python tests_bundle/smoke_installer.py output/Archimista-Setup-0.69.0.exe

# Test regressione Python vs Ruby (richiede file Ruby in tests/regression/ruby_output/)
python tests/regression/test_ruby_comparison.py

# Rigenera i file di riferimento per il confronto con Ruby, in un database temporaneo
# (vanno poi rifatti anche i file esportati da Ruby)
python generate_reference_aef.py
```

### Documenti

`documenti.toml` dice da quali file dipende ogni documento. Dopo una modifica:

```bash
python documenti.py                        # quali documenti rileggere, e per quali file
python documenti.py --differenze README.md # che cosa è cambiato in quei file
python documenti.py --visto README.md      # riletto: tace fino alla prossima modifica
python documenti.py --aggiorna             # riporta versione e crediti dove si ripetono
```

Il numero di versione si scrive solo nel CHANGELOG, i crediti solo in `archimista_python/crediti.md`.

### Manuale

Una pagina per argomento in `manuale/`; l'ordine è quello di `manuale/README.md`. Sotto un titolo,
`<!-- schermate: fond_list fond_create -->` dice per quali viste (nomi in `archive/urls.py`) F1 apre quella sezione.
Un test fallisce se una vista nuova non è nel manuale (le eccezioni sono in `tests/test_manual.py`).

### Video tutorial

`tutorial/genera.py` apre il programma su un archivio inventato e temporaneo, compie le azioni, legge il testo e monta
il video con i sottotitoli. Servono `ffmpeg`, Playwright con Chromium e `piper` con la voce `it_IT-paola-medium` (percorso in `tutorial/motore.py`).

```bash
python tutorial/genera.py          # tutti; con 02 solo il secondo
python tutorial/genera.py --prova  # solo i passi, in fretta: dice se una modifica ha rotto un tutorial
```

Un tutorial è un file `tutorial/NN_nome.py`, con una voce in `manuale/video.json`. I video restano fuori da `main`:
`./pubblica_video.sh` li mette su GitHub Pages (ramo `gh-pages`, sostituito ogni volta). Con l'indirizzo in `video.json`
compaiono nel manuale, accanto alla sezione che riguardano.

### Vocabolari controllati

Valori ed etichette sono in `archimista_python/archive/vocabularies.py`, le lingue in `languages.py`.
Dopo una modifica all'elenco (le voci aggiunte nel database a mano restano):

```bash
python seed_vocabularies.py
```

---

## Riferimenti

- [Sito ufficiale Archimista](https://github.com/ProgettoArchimista/archimista/)
- [Archimista 4.0, Provincia di Lucca](https://github.com/francesco74/archimista)
- [Documentazione Django](https://docs.djangoproject.com/)
- [GNU GPL v2](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html)
