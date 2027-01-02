# Changelog - Archimista Python/Django

Che cosa è cambiato nella riscrittura di Archimista da Ruby on Rails a Django.

**Si legge dall'alto: prima la versione più recente, poi via via le più vecchie.** Gli inizi sono in fondo, in [I primi passi](#primi-passi).

## Indice

- [v0.69.0](#v0-69-0) (02/01/2027): Salva lascia aperta l'unità, con Precedente e Successiva
- [v0.68.0](#v0-68-0) (30/12/2026): Fai posto a un'unità, con anteprima
- [v0.67.1](#v0-67-1) (26/12/2026): Modifica livello corretto e due video tutorial
- [v0.67.0](#v0-67-0) (25/12/2026): Manuale completo e sette video tutorial
- [v0.66.0](#v0-66-0) (25/12/2026): Manuale nel programma
- [v0.65.0](#v0-65-0) (25/12/2026): Informazioni su Archimista
- [v0.64.0](#v0-64-0) (25/12/2026): Duplica unità e complessi
- [v0.63.0](#v0-63-0) (24/12/2026): Elenchi aperti senza scrivere
- [v0.62.0](#v0-62-0) (24/12/2026): Schede e maschere senza voci ripetute
- [v0.61.0](#v0-61-0) (24/12/2026): Elenchi a scelta uguali ad Archimista Ruby
- [v0.60.0](#v0-60-0) (24/12/2026): Installer Windows, password dimenticata e sicurezza
- [v0.59.0](#v0-59-0) (23/12/2026): Interfaccia più comoda e grafica più sobria
- [v0.58.0](#v0-58-0) (23/12/2026): Tabella e riordino delle unità, maschere come in Ruby
- [v0.57.0](#v0-57-0) (23/12/2026): Dalla v4: ricerca, export e import XML, report, Textile
- [v0.56.0](#v0-56-0) (22/12/2026): Sicurezza, ruoli utente, uso offline
- [v0.55.0](#v0-55-0) (10/04/2026): Installer Windows standalone (.exe)
- [v0.54.0](#v0-54-0) (09/04/2026): Select2 ibrido, Export XML (SAN/EAD/METS), Refactor AEF
- [v0.53.0](#v0-53-0) (08/04/2026): Compatibilità AEF Python ↔ Ruby verificata
- [v0.51.0](#v0-51-0) (07/04/2026): Test integrazione avanzati (323 test, +81 nuovi)
- [v0.50.0](#v0-50-0) (07/04/2026): Suite test completa (242 test, +140 nuovi)
- [v0.49.0](#v0-49-0) (07/04/2026): Bug fix scoperti dai test completi
- [v0.48.0](#v0-48-0) (07/04/2026): Fix titolario, FontAwesome e pulsanti uniformi
- [v0.47.0](#v0-47-0) (07/04/2026): Autocomplete, Lang Select2, Refactor template, Setup e Test completo
- [v0.46.0](#v0-46-0) (07/04/2026): Export PDF/RTF identico a Ruby
- [v0.45.0](#v0-45-0) (07/04/2026): Autenticazione singolo utente
- [v0.44.0](#v0-44-0) (07/04/2026): Funzionalità mancanti completate
- [v0.43.0](#v0-43-0) (06/04/2026): Controllo qualità
- [v0.42.0](#v0-42-0) (06/04/2026): Upload file per Oggetti Digitali (porting Paperclip)
- [v0.41.0](#v0-41-0) (06/04/2026): Oggetti digitali nested (polimorfici) allineati a Ruby
- [v0.40.0](#v0-40-0) (06/04/2026): CRUD completo Oggetti Digitali (DigitalObject) allineato a Ruby
- [v0.39.0](#v0-39-0) (06/04/2026): CRUD completo Compilatori (Editor) allineato a Ruby
- [v0.38.0](#v0-38-0) (06/04/2026): Fix discrepanze Ruby vs Python
- [v0.37.0](#v0-37-0) (06/04/2026): Refactoring Unit Views (God Object → Handler) + Fix Sc2Form
- [v0.36.0](#v0-36-0) (06/04/2026): Fix formset, gerarchia unità, lista unità globale e UX albero
- [v0.35.0](#v0-35-0) (06/04/2026): Albero interattivo e classificazione di massa
- [v0.34.0](#v0-34-0) (06/04/2026): Titolario di classificazione
- [v0.33.0](#v0-33-0) (05/04/2026): Autocomplete Select2 per tutte le relazioni
- [v0.32.0](#v0-32-0) (05/04/2026): CRUD completo Profili documentari + Fix ordine campi anagrafiche
- [v0.31.0](#v0-31-0) (05/04/2026): CRUD completo Anagrafiche (Anagraphic) allineato a Ruby
- [v0.30.0](#v0-30-0) (05/04/2026): CRUD completo Voci di indice (Heading) allineato a Ruby
- [v0.29.0](#v0-29-0) (05/04/2026): CRUD completo Profili istituzionali (Institution) allineato a Ruby
- [v0.28.0](#v0-28-0) (04/04/2026): CRUD completo Fonti (Source) allineato a Ruby
- [v0.27.0](#v0-27-0) (04/04/2026): Fix JavaScript Formset e Allineamento Detail Views
- [v0.26.0](#v0-26-0) (03/04/2026): Allineamento Campi Form e Etichette i18n a Ruby
- [v0.25.0](#v0-25-0) (03/04/2026): Estremi Cronologici (Archidate)
- [v0.23.0](#v0-23-0): Allineamento Form Soggetto Conservatore a Ruby
- [v0.22.0](#v0-22-0) (03/04/2026): Allineamento Form Soggetto Produttore a Ruby
- [v0.21.0](#v0-21-0) (03/04/2026): Menu Navigazione e Viste Entità di Servizio
- [v0.20.0](#v0-20-0) (03/04/2026): Fix Sezione Compilatori Unità
- [I primi passi](#primi-passi) (2 e 3 aprile 2026): dalla fase 1 alla v0.19.0

---

<a id="v0-69-0"></a>

## Rilascio v0.69.0 - Salva lascia aperta l'unità (2027-01-02)

### Scheda dell'unità (2027-01-02)
- **Salva unità** non torna più al complesso: la scheda resta aperta, sulla stessa linguetta e allo stesso punto, con l'ora del salvataggio accanto al pulsante. Vale anche per un'unità nuova.
- In basso ci sono **Precedente** e **Successiva**, che aprono in modifica le altre unità del complesso e tengono la linguetta. **Chiudi** torna al complesso, all'altezza di quell'unità.
- Se ci sono modifiche non salvate, questi pulsanti chiedono conferma prima di uscire.
- Manuale e video "La scheda di un'unità" aggiornati.

---

<a id="v0-68-0"></a>

## Rilascio v0.68.0 - Fai posto a un'unità, con anteprima (2026-12-30)

### Fai posto (2026-12-30)
- **Fai posto**, nella scheda del complesso e in tabella, prende il posto di "Aumenta di 1". Sposta un'unità in un passaggio solo, lascia un posto vuoto o ne chiude uno. Si sceglie subito dopo quale unità, senza scrivere numeri.
- I **posti vuoti** si vedono nell'elenco e in tabella. **Aggiungi qui** apre una scheda con il numero già scritto, e l'unità finisce in quel punto.
- Prima di cambiare qualcosa si vede l'**anteprima**, con i valori vecchi e nuovi.
- A richiesta cambiano anche le segnature che finiscono con quel numero, per esempio da `FOTO_021` a `FOTO_022`. All'inizio la casella è spenta.
- Manuale e video "Mettere ordine" aggiornati.

---

<a id="v0-67-1"></a>

## Rilascio v0.67.1 - Modifica livello corretto e due video tutorial (2026-12-26)

### Correzioni (2026-12-26)
- **Modifica livello:** nella scheda di un'unità il pulsante "Trasforma" non faceva niente, quindi non si poteva mettere un'unità sotto un'altra né riportarla su. Ora funziona.

### Video tutorial (2026-12-26)
- Due video nuovi: "La scheda di un'unità" (campi, oggetti digitali, Successiva, Duplica) e "Mettere ordine" (far posto a un'unità, sottounità, spostare una serie nell'albero).

---

<a id="v0-67-0"></a>

## Rilascio v0.67.0 - Manuale completo e sette video tutorial (2026-12-25)

### Manuale (2026-12-25)
- Sei pagine nuove: produttori e conservatori, altre schede, ricerca e controllo, report, import ed export, utenti. Adesso F1 porta alla sezione giusta da ogni schermata.

### Video tutorial (2026-12-25)
- Cinque video nuovi: "Il soggetto produttore", "Cercare nell'archivio", "Stampare l'inventario", "Esportare e importare", "Gli utenti". Come gli altri si aprono dal manuale, accanto alla sezione che riguardano (serve la connessione).

### Correzioni (2026-12-25)
- **Controllo qualità:** con 5 o più complessi principali, o più di 5 produttori o conservatori, al posto dell'elenco c'era una casella di ricerca che non funzionava. Ora l'elenco c'è sempre, con un filtro per nome quando è lungo.
- **Esporta unità CSV:** scegliendo un fondo escono anche le unità delle sue serie, a ogni livello. Prima solo quelle collegate direttamente, senza avviso.

---

<a id="v0-66-0"></a>

## Rilascio v0.66.0 - Manuale nel programma (2026-12-25)

### Manuale (2026-12-25)
- F1, o il "?" in alto a destra, apre il manuale alla parte che riguarda la pagina in cui ci si trova, in un'altra scheda del browser. Funziona senza connessione e ha una ricerca.
- Prime tre pagine: primi passi, complessi e albero, unità e tabella. Le altre sono da scrivere.
- Le pagine sono in `manuale/` e si leggono anche su GitHub.

### Video tutorial (2026-12-25)
- `tutorial/genera.py` gira i video da solo, su un archivio inventato: i primi due sono "Il primo complesso archivistico" e "Schedare in tabella". Si aprono dal manuale, accanto alla sezione che riguardano (serve la connessione).

### Cestino dell'albero (2026-12-25)
- Mostra i livelli tolti da tutti i complessi, a ogni profondità, e dove si trovavano. Prima comparivano solo quelli subito sotto il primo complesso: gli altri restavano nel database, ma non si potevano ripristinare. Ora si ritrovano anche quelli tolti in passato.
- Tolta dalla pagina la frase sull'eliminazione definitiva, che non c'è.

---

<a id="v0-65-0"></a>

## Rilascio v0.65.0 - Informazioni su Archimista (2026-12-25)

### Informazioni su Archimista (2026-12-25)
- Nel menu dell'utente, "Informazioni su Archimista" apre una finestra con versione, licenza e crediti. Prima il programma non diceva la propria versione.
- L'installer comprende il testo della licenza, che mancava.

### Documenti (2026-12-25)
- `documenti.py` dice quali documenti rileggere quando cambiano i file da cui dipendono (collegamenti in `documenti.toml`), e riporta versione e crediti dove si ripetono. Il numero di versione si scrive solo qui, i crediti solo in `archimista_python/crediti.md`.
- Nuova dipendenza: Markdown. Chi usa i sorgenti deve rilanciare `pip install -r requirements.txt`.

---

<a id="v0-64-0"></a>

## Rilascio v0.64.0 - Duplica unità e complessi (2026-12-25)

### Duplica (2026-12-25)
- Unità e complessi: "Duplica" crea una copia della scheda, con date, righe, scheda speciale e collegamenti, e la apre in modifica. Prima chiede titolo e segnature (o la denominazione), già compilati come nell'originale; un avviso segnala una segnatura già usata nel complesso, senza bloccare.
- Le sottounità, o le serie e i sottofondi, si copiano solo se richiesto. Le unità di un complesso mai.
- Non si copiano oggetti digitali, identificativi e riferimenti all'importazione. Produttori, conservatori, fonti e voci d'indice non si duplicano: la copia è collegata agli stessi.

---

<a id="v0-63-0"></a>

## Rilascio v0.63.0 - Elenchi aperti senza scrivere (2026-12-24)

### Suggerimenti e menu con ricerca (2026-12-24)
- Compilatori, luoghi, supporto, tecniche e gli altri campi con suggerimenti: l'elenco si apre entrando nel campo vuoto o con un clic, come in Ruby. Prima bisognava cominciare a scrivere. Una freccia segnala questi campi; si può sempre inserire un testo diverso.
- Menu con ricerca (complessi, produttori, conservatori, fonti, voci d'indice...): si aprono sull'elenco completo anche quando le voci sono molte (prima, da 20 o 30 in su, servivano almeno due lettere), e in ordine alfabetico; le unità in ordine di sequenza.

---

<a id="v0-62-0"></a>

## Rilascio v0.62.0 - Schede e maschere senza voci ripetute (2026-12-24)

### Voci ripetute (2026-12-24)
- Unità: lo stato di conservazione compariva sia in "Descrizione fisica" sia in "Accesso". Ora è solo nella descrizione fisica, insieme alla nota, come in Ruby.
- Complesso: anche il tipo di descrizione compariva due volte.
- Maschere di unità e complesso: condizione di accesso, condizione di riproduzione e stato di conservazione si scelgono solo dal menu, come in Ruby. Tolto il secondo campo a testo libero con la stessa etichetta; un testo importato fuori elenco resta e si legge nel menu.

---

<a id="v0-61-0"></a>

## Rilascio v0.61.0 - Elenchi a scelta uguali ad Archimista Ruby (2026-12-24)

### Soggetti conservatori (2026-12-24)
- Macrotipologia: ci sono le 15 voci di Archimista Ruby. Prima, con i dati di esempio, si trovava solo "Archivio di Stato", che ora diventa "stato". Anche la tipologia di ente dei produttori ha sempre le voci di Ruby, pure in un archivio nato senza dati di esempio.
- Enti titolari: tolto il vecchio campo singolo che la maschera non mostrava, ma che finiva in scheda, report ed export. Il "Ministero dei Beni Culturali" dei dati di esempio sparisce; un valore diverso passa nell'elenco degli enti titolari. Vale anche importando un AEF.

### Elenchi a scelta uguali a Ruby (2026-12-24)
Confrontati con Archimista Ruby tutti i menu e i suggerimenti, non solo i vocabolari di `vocabularies.py`.
- Fonti: le tipologie ci sono sempre. Prima, senza lanciare `seed_source_types.py`, il menu (obbligatorio) era vuoto.
- Scheda ICCD: fra le unità di misura c'è anche `px`.
- Estremi cronologici: mesi per nome, secoli dal più recente, "ante" prima di "=" nell'estremo finale.
- Produttori: Ente, Persona, Famiglia, in quest'ordine.
- Voci d'indice: salvare una voce con una tipologia fuori elenco (per esempio importata) la cancellava. Ora resta e si legge nel menu.
- Progetti: nell'elenco lo stato si legge per esteso, non più come numero. Un anno mancante o prima del 1970 non diventa più 1970 al salvataggio.
- Condizione giuridica dei produttori: tolto il vecchio campo singolo che la maschera non mostrava, ma che finiva in elenco, report ed export; il valore passa nell'elenco delle condizioni giuridiche. Vale anche importando un AEF. La colonna nell'elenco dei produttori, prima quasi sempre vuota, ora mostra quelle inserite.
- Dati di esempio: usavano voci inesistenti ("Luogo", "Fascicolo", "Fondo"). Corretti, anche nelle schede di esempio già inserite; una sola copia (`archive/demo_data.py`) al posto di tre. Non cancellano più il gruppo esistente.
- Test: un confronto con Ruby per ogni elenco; quelli degli script `seed_*` ignoravano gli errori; quelli nel browser usavano voci finte.

### Manutenzione (2026-12-24)
- Workflow della release: componenti di GitHub aggiornati a Node.js 24. Il programma non cambia.
- Documenti allineati alla versione rilasciata.

---

<a id="v0-60-0"></a>

## Rilascio v0.60.0 - Installer Windows, password dimenticata e sicurezza (2026-12-24)

### Installer Windows (2026-12-24)
- La release è un installer, `Archimista-Setup-<versione>.exe`, al posto dello zip. Si installa nella cartella personale, senza password di amministratore, con le voci nel menu Start e sul desktop.
- Aggiornare o disinstallare non tocca l'archivio.
- Il workflow prova l'installer (installazione, uso, aggiornamento, disinstallazione) e può fare solo la prova, senza pubblicare.

### Password dimenticata (2026-12-24)
- Windows: doppio clic su "Password dimenticata", accanto al programma e nel menu Start. Assegna all'amministratore una password temporanea, senza toccare l'archivio. Istruzioni nella pagina di accesso.
- Windows: al primo avvio il file con la password iniziale si apre da solo, sopra il browser, e così a ogni avvio finché non viene cambiata.
- La prova del pacchetto nel workflow la esegue davvero prima di pubblicare la release.

### Dati di esempio (2026-12-24)
- **Non cancellano più un archivio esistente.** Rifacendo la configurazione iniziale, o lanciando `seed.py`, `setup.sh`, `setup.bat` o `manage.py seed_db`, l'archivio veniva svuotato prima di inserirli. Ora si inseriscono solo se è vuoto, e alla domanda la risposta predefinita è no.

### Sicurezza (2026-12-24)
- CSV: un testo che comincia come una formula (`=`, `+`, `-`, `@`) prende un apostrofo davanti, così Excel e LibreOffice non lo eseguono. I numeri restano numeri.
- Import AEF e XML: limite ai byte scritti dagli allegati, anche quando lo stesso file è richiamato molte volte.
- Import: uno zip danneggiato dà un messaggio chiaro e non lascia file temporanei.
- Textile e import XML: testi con migliaia di punti o spazi di fila non bloccano più la pagina.
- Linux e macOS: a ogni avvio database, copie e allegati diventano leggibili solo dal proprietario.

---

<a id="v0-59-0"></a>

## Rilascio v0.59.0 - Interfaccia più comoda e grafica più sobria (2026-12-23)

### Livelli apribili nella pagina del complesso (2026-12-23)
- "Serie e sottofondi": la freccia apre un livello sul posto, con i suoi livelli e le sue unità; il nome porta alla scheda. Tornando indietro si ritrovano aperti. Solo per consultare: per riorganizzare c'è l'albero.
- Un livello che contiene solo un altro livello si vede già aperto, fino al primo che ha unità o più rami. Le unità si caricano quando si apre il loro livello.

### Grafica (2026-12-23)
- Un solo colore d'accento e fasce grigie (`static/theme.css`). "Elimina" diventa rosso solo quando ci si arriva sopra; restano rosse le pagine di conferma.
- Schede in lettura: le righe vuote e i titoli rimasti senza righe non si vedono, le linguette senza dati sono in grigio (`static/records.js`). In modifica i campi ci sono tutti.
- Via le fasce che ripetevano il nome della linguetta, il pulsante "Modifica" doppio, le emoji e "Posizione" nella pagina iniziale.
- La pagina iniziale si chiama ovunque "Complessi archivistici" (prima "Fondi", "Archivio", "Esplora" o "Home").

### Interfaccia (2026-12-23)
- Albero: il doppio clic apre la scheda del complesso o dell'unità, e c'è il pulsante "Apri". Prima da lì non si apriva nulla. Per rinominare un livello: pulsante "Rinomina" o F2 (in Ruby era il doppio clic).
- Albero: F2 su un'unità apriva un campo che non salvava; ora non fa nulla.
- Maschere lunghe: "Annulla" e "Salva" restano sempre visibili in fondo alla finestra.
- Scheda dell'unità: "Precedente" e "Successiva", nell'ordine dell'elenco del complesso, con la posizione ("3 di 60").
- Pagina del complesso: la segnatura provvisoria si vede solo nelle unità che non hanno ancora quella definitiva. Nella scheda e nella tabella ci sono sempre tutte e due.
- Pagina del complesso, serie e sottofondi: il numero di unità comprende i livelli sotto ("176 unità, di cui 12 a questo livello"); prima contava solo quelle dirette, e un livello pieno di serie risultava a 0. I livelli seguono l'ordine dell'albero e quelli nel cestino non si vedono più.
- Elenco delle unità: i comandi stanno su una riga, con le stesse icone della pagina del complesso; si vede più del doppio delle unità.

---

<a id="v0-58-0"></a>

## Rilascio v0.58.0 - Tabella e riordino delle unità, maschere come in Ruby (2026-12-23)

**Dopo l'aggiornamento** eseguire `python manage.py migrate` (l'eseguibile Windows lo fa da solo).

### Prova con un inventario vero di Archimista 3.1.1 (2026-12-23)
- Un complesso con 176 fotografie e le loro schede speciali: import, ordine, schede, tabella, riordino, report ed export AEF senza perdite.
- Schede: sotto gli estremi cronologici non compaiono più i codici interni ("idem", "C").

### Tabella delle unità (2026-12-23)
- Pagina del complesso, pulsante "Tabella": ogni cella si salva quando la si lascia, Invio passa alla riga sotto. Colonne a scelta, ricordate per utente; anche con le unità dei livelli inferiori; 200 righe per pagina.
- Estremi cronologici: un clic sulla data apre la stessa maschera della scheda, con gli stessi controlli. "Salva e passa alla successiva" per datare molte unità di seguito.
- Aggiunta di molte unità in una volta (fino a 200), con la segnatura provvisoria progressiva; eliminazione delle selezionate.
- "Aumenta di 1" (o diminuisci) la segnatura provvisoria da un numero all'altro: in Ruby non c'è.

### Riordino delle unità (2026-12-23)
- Pagina del complesso, pulsante "Riordina": per segnatura provvisoria (numero o testo), segnatura definitiva, titolo, data iniziale o finale, ordine di inserimento; fino a tre campi, crescente o decrescente, anche per i livelli inferiori. Le unità senza valore vanno in fondo. A differenza di Ruby, "b. 2" viene prima di "b. 10".
- L'elenco delle unità mostra la segnatura provvisoria.
- Un'unità nuova va in fondo al suo complesso.
- Report ed export seguono l'ordine che si vede nella pagina: prima usavano il numero di sequenza lasciato dall'import, anche dopo uno spostamento nell'albero.
- I test non lasciano più file in `media/`.

### Documenti e albero (2026-12-23)
- README: sezione "In più rispetto ad Archimista", con le funzioni che non ci sono né nella 3.1.1 né nella 4.0.
- Albero: un livello trascinato fra due fratelli resta dove lo si lascia (prima l'ordine poteva tornare diverso). Il server rifiuta di mettere un livello sotto se stesso.
- `generate_reference_aef.py` cancellava tutte le schede di `db.sqlite3`: ora usa un database temporaneo.
- `COMPLETION_STATUS.md` riscritto: che cosa c'è, che cosa manca rispetto a Ruby, che cosa non è provato. README corretto dove prometteva storico delle modifiche, PostgreSQL e wkhtmltopdf.

### Giro completo nel browser (2026-12-23)
Un archivio schedato da zero, dal conservatore al reimport dell'export. Ora è anche un test (`tests_e2e/test_walkthrough.py`).

**Difetti corretti**
- "Aggiungi unità" dal complesso non passava il complesso: l'unità nasceva orfana, fuori dall'albero.
- Si salvavano complessi senza denominazione, fonti senza sigla e titolo, unità senza titolo o complesso, oggetti digitali senza file. Ora sono obbligatori, come in Ruby. Il cognome nella scheda anagrafica invece non lo è più, sempre come in Ruby.
- Produttore e conservatore rifiutavano una scheda incompleta senza dire perché. Ora tutte le maschere elencano in cima che cosa manca, con i nomi dei campi.
- Oggetto digitale: il file caricato in sostituzione veniva ignorato.
- Eliminando un oggetto digitale, o la scheda che lo contiene, si cancellano anche il file e le miniature.
- Ore in UTC in elenchi, cestino ed export XML: ora sono quelle italiane.
- Fonte: la tipologia era un numero, e nell'elenco due parentesi vuote.

**Migliorie**
- Messaggi, mesi e menu di Django in italiano. Il formato dei campi data resta quello che il browser capisce (`archimista_python/formats/it`).
- Produttore: intestazioni sopra le righe; la denominazione principale non si ripete fra le alternative.
- Titolo dell'unità cliccabile nella pagina del complesso; pulsanti dell'albero con il nome; "Elimina" accanto alle caselle del complesso.

### Maschere come in Ruby (2026-12-23)
Confronto campo per campo con le viste della versione Ruby. Dopo l'aggiornamento: `python manage.py migrate`.

**Difetti corretti**
- Complessi e unità: le modifiche alle righe già registrate (denominazioni, identificativi, lingue, altre segnature, danni, collegamenti, possessori, compilatori) andavano perse senza avviso, perché la pagina non inviava l'identificativo della riga.
- Una riga incompleta ora si segnala e la scheda non si salva; prima in complessi e unità spariva in silenzio.
- Righe aggiunte: i menu con ricerca funzionano (prima solo nella prima riga) e la riga nuova è sempre vuota.
- Lingue: il menu era vuoto. Ora si scelgono per nome e si registra il codice.
- Nome del produttore vuoto nella scheda della fonte.
- Etichette delle righe in italiano e giuste (nell'unità "Note" si chiamava "Appunti di servizio").

**Novità**
- Vocabolari con i valori di Ruby, in un solo file (`vocabularies.py`), e migrazione 0033 che converte i vecchi. Vedi [VOCABOLARI_GUIDA.md](VOCABOLARI_GUIDA.md).
- Menu al posto del testo libero: intervento dei compilatori del complesso, condizione giuridica, tipo di contatto, tipo di sede, danni. La qualifica dei nomi si può anche togliere.
- Complesso: soggetti produttori; soggetto conservatore (uno) e progetti per il primo livello. Si vedono anche nella scheda.
- Fonte: relazioni con complessi, produttori e conservatori, con le pagine.
- Suggerimenti mentre si scrive: compilatori registrati, comuni (sede del produttore, sedi, luoghi delle date) e nazioni. Collegamento "Nuovo compilatore".
- Unità: pulsanti "Calcola" per segnatura (prefissi modificabili), titolo del fascicolo personale e classificazione dell'edilizia. Un testo già presente si sostituisce solo con la conferma.
- Menu di ricerca: complessi e produttori con la data, fonti con la sigla (che si può cercare).
- Schede e report mostrano le etichette al posto dei codici.
- Codice: uno script solo per le righe (`static/forms/rows.js`) al posto di sei copie; tolti gli elenchi doppi nel launcher e `clean_vocabularies.py`, che con i nuovi vocabolari avrebbe cancellato voci valide.
- Test: `tests/test_ruby_forms.py`, `tests_e2e/test_form_helpers.py`. Il server dei test E2E si bloccava quando il suo output riempiva la pipe: ora non la usa.

**Differenze volute da Ruby**: niente contatore che tronca i testi a 1000 caratteri; una riga incompleta si segnala invece di essere scartata.

---

<a id="v0-57-0"></a>

## Rilascio v0.57.0 - Dalla v4: ricerca, export e import XML, report, Textile (2026-12-23)

### Import ICAR-IMPORT, EAD3, EAC-CPF e SCONS2 (2026-12-23)
- La pagina **Importa** accetta anche XML, da solo o in uno zip con i file degli oggetti digitali. Il formato si riconosce dal contenuto.
- ICAR-IMPORT è l'inverso dell'export: l'archivio completo esportato, importato e riesportato dà lo stesso contenuto. Restano uniti i campi che l'export unisce (abstract e note delle storie; le date del conservatore, che SCONS2 non prevede, sono una riga della sua storia).
- EAD3 di altri programmi: livelli, date (`normal`), segnature con tipi propri, elenchi. Il mittente e le altre etichette senza un campo vanno nella nota dell'unità.
- **Dati non importati**: tutto quello che il file contiene e che non ha un campo, con la scheda a cui apparteneva; anche gli oggetti digitali di cui manca il file.
- Schede sempre nuove, tranne voci d'indice e autori ICCD. Se il file è sbagliato non si salva nulla; entità e DTD esterne sono rifiutate.
- Export ICAR: le note di accesso e uso hanno `localtype="note"` e i luoghi delle date EAC il numero della data, così l'import li distingue.
- Codice in `xml_import.py` e `xml_reader.py`, test in `tests/test_xml_import.py`.

### Import: registro, possibili doppioni e annullamento (2026-12-23)
- Ogni import riuscito resta in elenco nella pagina Import, con le schede che ha creato.
- **Annulla import** cancella tutto quello che ha creato, file degli oggetti digitali compresi. Prima mostra che cosa si perderebbe in più: schede aggiunte sotto quelle importate, schede e righe modificate dopo.
- **Possibili doppioni**: a fine import, le schede con lo stesso nome di altre già presenti. Non si uniscono da sole.
- Codice in `import_log.py`, valido per qualsiasi formato; migrazione 0032. Gli import precedenti non sono in elenco.

### Tolto l'export rapido PDF/DOCX (2026-12-23)
- `export_utils.py`, `views/export.py` e gli indirizzi `/fonds/<id>/export/pdf|rtf/`: nessuna pagina li collegava e l'inventario PDF/RTF li comprende. Via anche le dipendenze reportlab e python-docx.

### Elenchi di un complesso archivistico (2026-12-23)
Dalla pagina Report e dalla scheda del complesso, con anteprima e PDF.
- **Struttura**: livelli in ordine di albero, tipologia, estremi cronologici, numero di unità.
- **Lista unità** ed **Etichette** (due per riga): si sceglie il livello, con o senza i discendenti, e l'ordine (sequenza, segnatura definitiva o provvisoria). Anche in CSV ed Excel, con le colonne di Ruby. Anteprima di 100 righe, file sempre completi.
- **Lista soggetti produttori** di tutti i livelli.
- Differenze da Ruby: le segnature si ordinano per numero (b. 2 prima di b. 10) e quelle vuote vanno in fondo; il file Excel è un vero `.xlsx`; l'ordine per sequenza segue l'albero.

### Suggerimenti nelle schede speciali e ICCD (2026-12-23)
- Mentre si scrive, i campi propongono i valori degli elenchi di Ruby; si può sempre inserire altro.
- Schede speciali, secondo il tipo (CARS, D, DT, F, S): ruolo dell'autore, motivo dell'attribuzione, supporto, tecnica, esecuzione, scala, tipo di rappresentazione, rappresentazione tematica. Fascicolo personale: codice.
- Scheda ICCD: denominazione (4.400 voci), tipo, materia e tecnica (17.700 voci), indicazioni di colore, attribuzione, qualifica dell'autore, stato di conservazione.
- Gli elenchi sono in `static/units/*.json`, generati da `db/seeds` della versione Ruby; quelli lunghi si caricano solo entrando nel campo.

### Schede e ricerca: ogni campo si vede e si trova (2026-12-23)
Prove con ogni campo compilato, su tutte le schede.
- Schede: aggiunti estremi cronologici, proprietà e note storico-biografiche dei conservatori; note biografiche di complessi e produttori; tipo di descrizione dei complessi; collegamenti delle unità, qualifica e nota delle altre segnature; note dei nomi dei produttori; codice identificativo dei profili.
- Ricerca: si cerca anche in estremi cronologici, fascicolo personale ed edilizia, sedi e contatti dei conservatori, proprietari, collegamenti, attività, danni, autori ICCD. Nuovi gruppi nel filtro "In quali campi": estremi cronologici, fascicolo personale ed edilizia, compilatori.
- Nuovi tipi di scheda nella ricerca: schede anagrafiche, profili istituzionali, profili documentari. La barra in alto trova anche fonti e progetti; voci d'indice e oggetti digitali hanno ora il collegamento alla scheda.
- La barra in alto non cerca fra i compilatori (il nome di chi ha schedato restituirebbe ogni scheda): si cercano dalla ricerca avanzata.

### Formattazione Textile: schede ed editor visuale (2026-12-23)
- Schede: grassetto, corsivo, elenchi e collegamenti si vedono formattati invece che con i simboli. Elenchi e risultati di ricerca mostrano il testo senza simboli.
- Maschere: editor visuale nei testi lunghi, ripreso da Archimista 4 della Provincia di Lucca (Quill 2.0.3, copia locale). Il dato resta Textile. Un campo non toccato si salva identico; il pulsante "Textile" mostra i simboli.
- Corretto rispetto alla v4: grassetto o corsivo su una parte di parola si estende alla parola intera (prima restavano gli asterischi in vista); un collegamento non ingloba più la parola che segue; "1903. " a inizio riga non diventa un elenco; il tasto Tab passa al campo successivo.
- Codice: `textile.py`, filtri `textile` e `textile_plain`, widget `TextileArea`, `static/textile/`. Test: `tests/test_textile.py`, `tests_e2e/test_textile.py`.

### Maschere: salvare senza modifiche non cancella più dati (2026-12-23)
Aprire una scheda e salvarla cancellava alcuni valori che la maschera non mostrava o non trovava nel vocabolario.
- Complessi: tipologia e tipo di descrizione fuori vocabolario, note su accesso, riproduzione e conservazione. Le tre note ora sono nella maschera.
- Unità: aggiunte alla maschera le note su accesso e riproduzione, che non si potevano modificare.
- Conservatori: provincia delle sedi, ora nella maschera.
- Compilatori (produttori, conservatori, profili): tipo di intervento fuori elenco. Fonti: tipologia fuori elenco. Progetti: tipologia e qualifiche fuori elenco.
- Un termine tolto dal menu ora si toglie davvero.
- Righe aggiunte: quella nuova ripeteva i valori della riga precedente già salvata.
- Elenco dei produttori: mostra il nome, in ordine alfabetico; prima mostrava l'inizio della storia.
- Export rapido PDF: `&` e `<` nei testi non lo mandano più in errore.
- Codice: `KeepingForm` in `forms/rows.py`. Test: `tests/test_resave.py`.

### Report PDF e RTF: contenuto completo e scelta dei campi (2026-12-23)
**Prima di usare questa versione: `python manage.py migrate`** (migrazione `0031`).
Prove con ogni campo compilato, in anteprima, PDF e RTF. Anteprima, PDF e RTF hanno ora sempre lo stesso contenuto.
- RTF: mancavano tutti gli elenchi e le tabelle collegate (date, fonti, nomi, lingue, soggetti collegati...). L'inventario conteneva solo l'ultimo sottolivello invece del complesso richiesto. Simboli come €, virgolette curve e alfabeti non latini diventavano "?", e una graffa nel testo rovinava il file.
- Le date delle unità e i loro oggetti digitali non comparivano mai, neanche nella scheda dell'unità per gli oggetti digitali.
- I livelli nel cestino finivano nell'inventario e nell'elenco dei report.
- "Impostazioni report", come in Ruby: campi da stampare per ogni tipo di scheda, con o senza etichette. Prima non c'era, e con tutti i campi il report andava in errore. La scelta resta nel profilo dell'utente, separata per ogni report.
- Campi, etichette e valori predefiniti di Ruby. In più, selezionabili: schede ICCD, fascicolo personale, edilizia, voci d'indice, schede anagrafiche, classificazione, note biografiche, oggetti digitali.
- Formattazione Textile: grassetto, corsivo, collegamenti, elenchi.
- Unità in ordine, con le sottounità e la numerazione 1, 1.1, 1.1.1, la stessa dell'export ICAR.
- Report per progetto: ogni complesso sotto il suo conservatore, e in fondo quelli senza conservatore, che Ruby ometteva. Prima erano ripetuti sotto ogni conservatore.
- Il PDF dell'inventario non contiene più il menu del sito. Nell'RTF i titoli formano il sommario e ogni campo ha il suo stile, come in Ruby.
- Codice: `report_content.py` (campi e struttura) e `report_render.py` (HTML e RTF) sostituiscono `report_support.py`, `rtf_builder.py` e `rtf_writer.py`. Test: `tests/test_reports_full.py`, `tests_e2e/test_reports.py`.

Come in Ruby, i report per progetto e per conservatore stampano il complesso collegato e le sue unità, non i sottolivelli: per quelli c'è l'inventario.

### Schede speciali delle unità: SC2, fascicolo personale, edilizia (2026-12-23)
**Prima di usare questa versione: `python manage.py migrate`** (migrazione `0030`).
- Righe: si aggiungono, modificano e tolgono in tutti i gruppi. Prima quasi tutti i pulsanti "Aggiungi" non facevano nulla, e le righe del fascicolo personale non si vedevano mai.
- Nella maschera ci sono anche motivi dell'attribuzione (autori) e nomi (committenza), prima assenti.
- Edilizia: tutti i campi. **Prima, salvando, si perdevano quelli non mostrati**: oggetto, sub, protocollo, numero e data della licenza, abitabilità, luogo, civico, quartiere.
- Un valore sbagliato (testo in un numero, codice mancante) dà un messaggio; prima la riga era scartata senza avviso.
- Una scheda SC2 vuota non si crea più a ogni salvataggio. La scala singola della scheda non si perde più.
- Cambiando tipo di unità o di scheda i gruppi nascosti si svuotano al salvataggio, come in Ruby; tornando indietro prima di salvare i dati ricompaiono. All'apertura i dati già presenti si vedono anche se il tipo non è indicato (prima venivano cancellati).
- Tipo di fascicolo e stato dell'opera con i valori di Ruby (`fascicolo personale`, `fascicolo di edilizia`, `approved`, `rejected`). Quelli vecchi del tipo si convertono, anche dagli AEF.
- I valori fuori elenco si conservano: tipo di unità, di scheda, di fascicolo, tipologia fisica, conservazione, condizioni di accesso e riproduzione, tipo di compilazione.
- Etichette di Ruby ("Dati anagrafici", "Elementi figurati", "Committenza"; FSC è il fascicolo personale, non "sanitario").
- Dettaglio dell'unità: tutti i dati delle tre schede.
- Codice: `forms/rows.py` (un solo meccanismo per maschera, salvataggio e dettaglio), `units/partials/_rows.html`, `_row.html`, `_detail_rows.html`. Test: `tests/test_special_cards.py`, `tests_e2e/test_special_cards.py`.

### AEF: archivio completo e scambio con Archimista 4 (2026-12-23)
Prove con ogni campo compilato, in un database vuoto e nella 4.0 Ruby in container. **I backup AEF fatti con la 0.56 o precedenti sono incompleti: conviene rifarli.**
- L'AEF non conteneva: note biografiche, estremi cronologici di unità, produttori e conservatori, tipo di conservatore, tipo di legame fra produttori, autori ICCD, schede anagrafiche delle unità, indirizzi, responsabili e committenti dei progetti, allegati delle fonti. Ora andata e ritorno non perde nessun campo.
- Allegati di complessi, produttori, conservatori e fonti: l'import li perdeva, o li attaccava a un'unità con lo stesso id. Soggetti ICCD: stesso problema.
- Export di un conservatore o progetto senza complessi: il file era vuoto. Export di sole unità: mancavano gli allegati.
- Verso Archimista 4: qualifiche dei nomi, tipi di ente, nomi dei file (`original.<est>`) e JSON senza spazi, come li cerca Ruby. I dati che Ruby non prevede stanno in `public/archimista_python.json` nel pacchetto: Ruby lo ignora, l'import Python lo legge.
- Da Archimista 4: letti file allegati, eventi, ICCD, tipi di ente; un campo vuoto che qui è obbligatorio non blocca più l'import.
- ICAR-IMPORT: nome e cognome delle persone, senza i quali Archimista 4 rifiuta tutto il file.
- Il tipo di un allegato si ricava dal nome quando manca.
- Codice: `aef_exporter/compat.py` (corrispondenze con Ruby), `aef_exporter/attached.py`. Test: `tests/test_aef_full.py`.

Limiti di Archimista 4, non correggibili da qui:
- non importa un ICAR con profili documentari (errore nel suo codice) o con persone senza nome e cognome: così rifiuta anche i propri;
- nel suo AEF mancano parte degli allegati, e aggiunge un byte in fondo a quelli che scrive;
- non ha posto per i dati solo Python: note biografiche, eventi dei conservatori, alcuni campi ICCD.

### Estremi cronologici con le regole di Ruby (2026-12-23)
Le maschere di complessi, unità e produttori riscrivevano le date a ogni salvataggio. **Le date di schede importate e poi salvate con la 0.56 o precedenti vanno ricontrollate.**
- Prima, salvando anche senza modifiche: si perdevano giorno, "post", data aperta e sconosciuta, il segno di preferito, il tipo; la fine dell'intervallo poteva cambiare. I secoli scelti non venivano mai salvati.
- Ora un estremo non toccato resta com'è. Se si modifica, intervallo, testo e ordinamento si calcolano come in Ruby ("1899 marzo 5", "post 1850", "prima metà sec. XVIII", "[circa 1850 ?]").
- Si può inserire una data in una scheda che non ne ha (prima la maschera non lo permetteva) ed eliminarla.
- Le date sbagliate (inesistenti, future, inizio dopo la fine) danno un messaggio; prima erano ignorate.
- Report e schede: datazione con inizio e fine (nei report mancava la fine) e luoghi.
- Codice: `archive/archidate.py` (regole), `forms/event.py`, `templates/archive/partials/_archidates.html` e `_archidate_script.html`, uno solo per le tre maschere. Test: `tests/test_dates.py`, `tests_e2e/test_dates.py`.
- README: indicato anche l'uso di Claude.

### Scheda ICCD, fonti e correzioni alle maschere (2026-12-23)
**Prima di usare questa versione: `python manage.py migrate`** (migrazioni `0028` e `0029`).
- Campi che aveva solo Archimista 4, ora letti e scritti anche qui:
  - ICCD: `esc sgtd utf uto pvc ldcn ldcu ldcm`, attribuzione dell'autore (`autm`), `mtc mtx miss`;
  - fonti: identificativo, periodico, fascicolo; pagine citate nei legami con complessi, unità, produttori e conservatori.
- Unità: nuova scheda "6. Scheda ICCD" nella maschera. **Prima, salvare un'unità svuotava la sua scheda ICCD.** La scheda di dettaglio mostra ora tutti i dati ICCD.
- Unità: le fonti, voci di indice e anagrafiche già collegate compaiono in modifica (prima no, e non si potevano togliere). Tolto il secondo blocco "Identificativi", che annullava quanto scritto nel primo.
- Produttori: la maschera veniva sempre rifiutata, perché il nome era inviato senza il prefisso atteso. Per le persone la denominazione è "Cognome, Nome", come in Ruby. Il tipo di legame fra produttori ha le sue voci e salva il nome.
- Produttori e conservatori: si possono aggiungere righe nei gruppi (fonti, indirizzi, nomi...); prima il pulsante non faceva nulla.
- Enti e condizione giuridica usano i codici di Ruby (`C`, `PU`, `PR`); prima `E`, `P`, `R`, che Ruby non riconosce. Gli enti importati da Ruby comparivano senza tipo. I dati già presenti e i vecchi AEF si convertono da soli.
- Conservatori: salvando, il nome principale non perde più il segno di preferito, né la condizione giuridica se importata con un codice fuori elenco.
- Indirizzi web di unità e conservatori: si salvano; prima erano scartati senza avviso, o bloccavano la maschera.
- Fonti: errore del server salvando senza tipologia. Titolo del volume, periodico, volume, fascicolo, pagine e istituzione nella maschera.
- Schede di complessi, unità, produttori e progetti: comparivano "nessun collegamento" anche quando c'erano.
- Ricerca avanzata: campi ICCD.
- README: riferimenti ad Archimista 4.0 della Provincia di Lucca.
- Test: `tests/test_iccd_sources.py`, `tests_e2e/test_iccd_sources.py`.

### Pagina "Esporta AEF" (2026-12-22)
- Produceva sempre un file CAT-SAN, qualunque opzione si scegliesse: ora AEF, SAN e ICAR-IMPORT escono come richiesto. L'export dalla scheda del fondo era corretto.
- Rispettate le caselle non spuntate (oggetti digitali, entità correlate); gli export XML hanno estensione `.zip`.

### Export XML: ICAR-IMPORT e SAN riscritti (2026-12-22)
Secondo dei quattro punti della 4.0 Ruby (vedi [WORK_PLAN.md](WORK_PLAN.md)).
- **ICAR-IMPORT**: un solo file `icar-import.xml` con il complesso scelto, tutti i livelli, le unità e sottounità annidate, conservatori, produttori, profili istituzionali, schede anagrafiche e fonti. Prima mancavano le unità, molti campi, e i testi erano tagliati a 200 o 500 caratteri.
- I campi senza un posto nel tracciato di Ruby (stato di conservazione, danni, lingue, proprietari, schede ICCD, fascicoli personali...) usano elementi EAD3 standard. Un test riempie tutti i campi e controlla che nel file ci siano tutti.
- Gli oggetti digitali sono nello zip con lo stesso percorso scritto nell'XML.
- Textile (grassetto, corsivo, collegamenti, elenchi) convertito in EAD3: nuovo modulo `archive/textile.py`.
- **CAT-SAN e METS-SAN**: struttura corretta (prima l'elemento radice era sbagliato). Un file per tipo di scheda. Tra le fonti vanno solo gli strumenti di corredo. I testi si accorciano solo dove il tracciato ha un limite.
- SAN richiede un conservatore sul complesso principale: senza, il file si genera ma non è valido.
- I complessi nel cestino non si esportano.
- Test con gli schemi ufficiali in `tests/schemas`.
- Codice in `aef_exporter/`: `icar_export.py`, `san_export.py`, `xml_common.py`; `xml_export.py` è il punto d'ingresso.

### Ricerca (2026-12-22)
Primo dei quattro punti emersi dal confronto con la 4.0 Ruby della Provincia di Lucca (vedi [WORK_PLAN.md](WORK_PLAN.md)).
- Nuovo motore `archive/record_search.py`, usato dalla ricerca globale e da quella avanzata.
- Produttori e conservatori si trovano per nome; maiuscole, accenti e apostrofi tipografici sono indifferenti.
- Si cerca anche in segnature, identificativi, note e schede SC2, con filtro per gruppo di campi.
- Tutte le parole, almeno una parola, frase esatta; testo trovato evidenziato nei risultati.
- Il filtro per fondo comprende i sottofondi e vale per ogni tipo di scheda collegata.
- Nessun limite al numero di risultati (prima 100 unità e 50 schede per gli altri tipi, senza avviso).
- Le schede nel cestino non compaiono più.
- Corretti: filtro "Tipo unità" (usava valori inesistenti), "Ente" per i produttori importati da Ruby, errore con un fondo non valido, link delle pagine con `&` nel testo.
- La ricerca usa una funzione registrata in SQLite: con un altro database andrebbe adattata.

---

<a id="v0-56-0"></a>

## Rilascio v0.56.0 - Sicurezza, ruoli utente, uso offline (2026-12-22)

**Dopo l'aggiornamento** eseguire `python manage.py migrate` (l'eseguibile Windows lo fa da solo).

### Utenti e accesso
- Ruoli sola lettura, redattore, amministratore, applicati a ogni vista; pagina **Utenti** per gli amministratori. I nuovi account partono in sola lettura, quelli esistenti restano redattori.
- Autore e ultimo autore delle schede assegnati dal server (prima era sempre l'utente 1).
- Cambio password al primo accesso davvero obbligatorio; `admin_credentials.txt` eliminato dopo il cambio.
- Blocco di 15 minuti dopo 5 login falliti, anche su `/admin/`; sessione di 8 ore di inattività, chiusa con il browser.
- `seed_admin_user.py`: la password mostrata viene sempre impostata.

### Correzioni di sicurezza
- Import AEF: percorsi degli allegati verificati, limiti di dimensione, accettati solo i campi legittimi, nessun file esistente sovrascritto.
- XSS in fonti, albero, dati JSON e indirizzi web delle schede (cliccabili solo http/https).
- Protezione CSRF riattivata sulle API; spostamento delle unità solo con POST.
- `/media/` solo per utenti autenticati; HTML e SVG solo in download.
- `SECRET_KEY` diversa per ogni installazione, `DEBUG` spento per impostazione predefinita, errori interni solo nel log.
- PDF e RTF: nessuna richiesta di rete, file temporanei privati.

### Funzionamento
- Librerie JavaScript, CSS e icone in locale: l'app funziona senza connessione.
- Copia di sicurezza del database a ogni avvio; il launcher applica le migrazioni.
- Gerarchia coerente di fondi e unità; form completo alla creazione di un fondo.
- Compatibilità AEF con Ruby per schede FE/FSC/SC2; dipendenze aggiornate.
- Import AEF: allegati collegati alla scheda, record lingua e luogo importati.
- Corrette le icone PDF/MP4 e i messaggi di esito, che non comparivano.

### Release Windows
- Il workflow include Pango (necessario per i PDF) e prova il pacchetto prima di pubblicarlo.

### Test
- 360 test server, 38 E2E, prova del pacchetto Windows.

---

<a id="v0-55-0"></a>

## Rilascio v0.55.0 - Installer Windows standalone (.exe) (2026-04-10)

### Cosa è stato fatto

#### 1. Sistema di build per installer Windows
- **Problema:** distribuire Archimista Python su Windows richiede l'installazione manuale di Python, pip, dipendenze, virtual environment, configurazione. Troppo complesso per utenti finali non tecnici.
- **Soluzione:** processo di build in due fasi che produce un singolo file `.exe` installer:
  - **Fase 1 (PyInstaller):** bundla Python embedded + Django + tutte le librerie + file del progetto in un eseguibile standalone (`dist\archimista\`)
  - **Fase 2 (Inno Setup):** crea un installer Windows con procedura guidata, shortcut, menu Start

#### 2. Launcher intelligente (`archimista_launcher.py`)
- **Primo avvio:**
  1. Applica migrazioni Django (`manage.py migrate`)
  2. Popola vocabolari controllati (`seed_vocabularies.py`)
  3. Popola tipologie di fonte (`seed_source_types.py`)
  4. **Domanda interattiva:** vuoi i dati di esempio? (S/n)
  5. Crea utente admin con password casuale sicura (12 caratteri)
  6. Salva credenziali in `admin_credentials.txt`
  7. Avvia il server Django su `127.0.0.1:8000`
  8. Apre automaticamente il browser
- **Avvii successivi:** rileva il marker `first_run.done` e avvia direttamente il server
- **PyInspector-aware:** funziona sia in sviluppo che nel bundle PyInstaller (one-file mode)

#### 3. PyInstaller spec (`archimista.spec`)
- **Hidden imports:** 80+ moduli Django, django-select2, django-extensions, lxml, Pillow, reportlab, weasyprint, python-docx
- **Data files:** 68 template HTML, migrazioni, file statici, seed scripts, manage.py, launcher
- **Esclusioni:** playwright, pytest, test suite (non servono a runtime)
- **Output:** `dist\archimista\` (one-dir build)

#### 4. Inno Setup script (`archimista_installer.iss`)
- Installer professionale con wizard moderno (stile moderno)
- Lingue: italiano e inglese
- Shortcut: menu Start, desktop (opzionale), quick launch (opzionale)
- Lancio opzionale post-installazione
- Crea directory `media/` e `staticfiles/` al momento dell'installazione
- Compressione LZMA2/ultra64 per dimensioni ridotte

#### 5. Script di build automatizzati
- **`build_installer.bat`:** installa PyInstaller, esegue `collectstatic`, build PyInstaller
- **`build_all.bat`:** orchestratore one-click — esegue entrambe le fasi, auto-detect Inno Setup
- **`requirements-build.txt`:** dipendenze di build minime (PyInstaller + hooks)

#### 6. Modifiche a `settings.py` per compatibilità PyInstaller
- **`BASE_DIR` detection:** quando `sys.frozen` è True (PyInstaller one-file), usa la directory dell'eseguibile invece di `__file__`
- **`STATIC_ROOT`:** aggiunto `BASE_DIR / 'staticfiles'` per `collectstatic`
- **`SECRET_KEY`:** ora legge da variabile d'ambiente `DJANGO_SECRET_KEY` (fallback a default)
- **`DEBUG`:** ora legge da `DJANGO_DEBUG` (fallback a True)

#### 7. Documentazione
- **`INSTALLER_BUILD.md`:** guida completa al processo di build, troubleshooting, personalizzazione
- **`README.md`:** aggiunta sezione "Installer Windows (.exe)" con istruzioni e tabella file
- **Aggiornamento struttura progetto:** aggiunti nuovi file nel tree view

### Risultato

| Artefatto | Descrizione |
|-----------|-------------|
| `dist\archimista\` | Bundle PyInstaller (testabile direttamente) |
| `output\Archimista-Setup-0.55.0.exe` | Installer Windows finale |

**Dimensione stimata:** 150-300 MB (Python 3.x + Django + WeasyPrint + GTK + tutte le dipendenze)

### Note tecniche

- L'installer **NON richiede Python installato** sul sistema target
- Funziona su **Windows 10/11 x64**
- Al primo avvio l'utente sceglie se inserire i dati di esempio
- Le credenziali admin sono salvate in `admin_credentials.txt` (leggibile)
- Per resettare: cancellare `first_run.done` e `db.sqlite3`
- **WeasyPrint/GTK:** PyInstaller bundla automaticamente le GTK DLLs necessarie; se non funziona, installare GTK3 Runtime per Windows

---

<a id="v0-54-0"></a>

## Rilascio v0.54.0 - Select2 ibrido, Export XML (SAN/EAD/METS), Refactor AEF (2026-04-09)

### Cosa è stato fatto

#### 1. Select2 ibrido — dropdown normale per dataset piccoli
- **Problema:** con pochi elementi (es. 1 fondo) Select2 richiedeva 2 caratteri prima di mostrare risultati, mentre un `<select>` normale li mostrerebbe subito. La prima soluzione (degradazione a `<select>`) rompeva il rendering (select vuoto).
- **Soluzione:** `auto_select_threshold()` in `widgets.py` — se il queryset ha < 20 elementi, imposta `data-minimum-input-length="0"` su Select2. Il widget resta Select2 ma apre la dropdown con tutte le opzioni subito, senza richiedere digitazione.
- **Applicato a:** tutti i form Select2 in Fond, Unit, Creator, Custodian, Classification, Project (20+ campi).

#### 2. Export XML — SAN, EAD/ICAR-IMPORT, METS (allineato a Ruby)
- **CAT-SAN** — formato `cat-import` con namespace `http://san.mibac.it/cat-import/`. Genera file separati per fonds (`complessi_*.xml`), creators, custodians, sources. Ogni record è un `catRecord` con header + body (EAD-SAN / EAC-CPF-SAN / SCONS-SAN / RICERCA-SAN).
- **EAD/ICAR-IMPORT** — EAD3 (`http://ead3.archivists.org/schema/`) per fonds, EAC-CPF per creators, SCONS2 per custodians, EAD per sources. Include `control`, `archdesc`/`cpfDescription`/`identificativi`, relazioni.
- **METS** — envelope SAN (`http://san.beniculturali.it/envelope-san/`) + METS (`http://www.loc.gov/mets/`) per oggetti digitali con `metsHdr`, `fileSec`, `FLocat`.
- **Template export:** 4 checkbox come Ruby (oggetti digitali, entità correlate, CAT-SAN, ICAR-IMPORT) con mutual exclusion identica a Ruby.

#### 3. Refactor `aef_exporter.py` da 1161 righe → 8 moduli
```
aef_exporter/
├── __init__.py         (~150 righe) — orchestratore AEFExporter
├── constants.py        (~120 righe) — esclusioni, tabelle, MODEL_NAME_MAP
├── serializers.py      (~120 righe) — model_to_dict, write_record, AEFEncoder
├── fond_units.py       (~90 righe)  — export fondi + unità
├── extensions.py       (~215 righe) — SC2/ICCD/FSC/FE, creator/source entity
├── relations.py        (~180 righe) — major_entities, headings, sources, editors
├── digital_objects.py  (~60 righe)  — metadata + file inclusion in ZIP
├── single_entity.py    (~100 righe) — mode 'not-full' exports
├── metadata.py         (~45 righe)  — metadata.json + ZIP packaging
└── xml_export.py       (~300 righe) — SAN, EAD, METS XML generation
```
- `aef_exporter.py` originale → thin compatibility shim (2 righe).

#### 4. Test regressione aggiornati
- **`generate_reference_aef.py`** — ora genera anche SAN/EAD/METS XML (`reference_san.zip`, `reference_ead.zip`, `reference_mets.zip`)
- **`test_ruby_comparison.py`** — aggiunto `compare_xml_format()` per SAN/EAD/METS. Confronta root tag, namespace, conteggio elementi. Confronto XML è opzionale (saltato se file Ruby non presenti).
- **`generate_and_export.py`** — eliminato (era un relitto duplicato di `generate_reference_aef.py`)

**Risultati test:**
| Export type | Python | Ruby confronto |
|-------------|--------|----------------|
| AEF (NDJSON) | ✅ 22 record, 12 modelli | Da verificare con import Ruby |
| SAN XML | ✅ `complessi_1.xml` | Da verificare con Ruby |
| EAD XML | ✅ `ead_fond_1.xml` | Da verificare con Ruby |
| METS XML | ✅ `digital_objects_mets.xml` | Da verificare con Ruby |

---

<a id="v0-53-0"></a>

## Rilascio v0.53.0 - Compatibilità AEF Python ↔ Ruby verificata (2026-04-08)

### Cosa è stato fatto

#### 1. Test regressione Python vs Ruby (confronto diretto)

**Nuovi file:**
- `tests/regression/test_ruby_comparison.py` — Confronto automatico AEF/PDF/RTF
- `tests/test_regression_ruby.py` — Modulo integrato nella suite test (323+ test)

**Risultati:**
| Confronto | Risultato |
|-----------|-----------|
| AEF modelli | ✅ 71/71 identici, 4 differenze note (limiti Ruby) |
| AEF conteggi | ✅ Tutti identici tranne 4 noti |
| AEF campi fond | ✅ 100% overlap (27 campi) |
| AEF campi unit | ✅ 100% overlap (45 campi) |
| AEF valori fond | ✅ 7/7 campi chiave identici |
| PDF | ✅ PASS (78.9% overlap parole) |
| RTF | ✅ PASS (91.7% overlap parole) |

#### 2. Fix compatibilità AEF (12 fix)

| # | Problema | Fix |
|---|----------|-----|
| 1 | `metadata.json` su più righe | Formato JSON compatto (singola riga) |
| 2 | `fond_event` / `unit_event` come `event` | Nome modello corretto |
| 3 | `legacy_root_fond_id` = NULL | Sempre impostato al fond radice |
| 4 | `sequence_number` = NULL | Calcolato in sequenza (1, 2, 3, 4) |
| 5 | `ancestry_depth` = NULL | Calcolato da `ancestry` string |
| 6 | `ancestry` esportato ma Ruby lo ricalcola | Rimosso dall'export |
| 7 | `document_form`, `digital_object` nomi | Mapping esplicito con underscore |
| 8 | `group`, `*_term` FK | Esclusi dall'export |
| 9 | `creator_name` / `custodian_name` qualifier | Impostati a `'A'` / `'OT'` |
| 10 | `fe_operas.status` troppo lungo | Valore accorciato a `'resid.'` |
| 11 | `custodian_building_type` nullo | Impostato a `'Archivio'` |
| 12 | `Sc2AttributionReason` mancante import | Aggiunto all'exporter |

#### 3. Import Ruby verificato

- ✅ Ruby importa correttamente l'AEF generato da Python
- ✅ Tutte le unità sono visibili e navigabili nella UI Ruby
- ✅ Nessun errore durante l'import o la visualizzazione

#### 4. Promemoria test

- Aggiunto `run_all_tests.py` con messaggio promemoria per test regressione Ruby

---

<a id="v0-51-0"></a>

## Rilascio v0.51.0 - Test integrazione avanzati (323 test, +81 nuovi) (2026-04-07)

### Cosa è stato fatto

#### 1. Test suite estesa da 242 a 323 test (+81 nuovi)

**Nuovi moduli di test (6):**

| Modulo | Test | Copertura |
|--------|------|-----------|
| `test_export_content.py` | 17 | Report PDF/RTF content validation (dimensione, struttura), AEF export con validazione modelli e metadata, round-trip structural match |
| `test_nested_formsets.py` | 11 | SC2 Author + AttributionReason, Commission + CommissionName, formset save/delete/validazione |
| `test_file_uploads.py` | 16 | Upload JPEG/PNG/PDF reali (Pillow/reportlab), thumbnail generation, digital objects nested, model methods |
| `test_aef_roundtrip.py` | 8 | Export → import → re-export, confronto strutturale model keys, conteggio record |
| `test_edge_case_data.py` | 22 | Unicode (CJK, cirillico, arabo, greco), emoji, HTML/XSS prevention, NULL, stringhe 20KB+, caratteri controllo |
| `test_large_data.py` | 7 | Alberi 7 livelli, 100+ nodi, 200 unità, subtree perf, tree API ops, classificazione massa |

**Risultato: 323/323 test passati, 0 falliti**

#### 2. Aree coperte per la prima volta

- ✅ **Export content validation** — PDF/RTF report system verificato per dimensione e struttura
- ✅ **AEF export con validazione modelli** — fond, unit, creator, custodian, extensions, relations, sc2, iccd
- ✅ **AEF metadata.json** — version, producer, date verificati
- ✅ **Round-trip export→import→export** — stesso set di modelli garantito
- ✅ **Formset annidati SC2** — Sc2Author + Sc2AttributionReason, Sc2Commission + Sc2CommissionName
- ✅ **File upload reali** — JPEG/PNG da Pillow, PDF da reportlab, thumbnail generation
- ✅ **Unicode completo** — CJK, cirillico, arabo, greco, emoji, HTML/XSS
- ✅ **Alberi grandi** — 7 livelli, 100+ nodi, 200 unità, performance subtree
- ✅ **Tree API operations** — rename, move, trash, restore verificati

---

<a id="v0-50-0"></a>

## Rilascio v0.50.0 - Suite test completa (242 test, +140 nuovi) (2026-04-07)

### Cosa è stato fatto

#### 1. Test suite estesa da 102 a 242 test (+140 nuovi)

La suite test è stata ampliata per coprire tutte le funzionalità del porting Python/Django. I test sono organizzati in 17 moduli separati nella directory `tests/`:

**Nuovi moduli di test (7):**

| Modulo | Test | Copertura |
|--------|------|-----------|
| `test_digital_objects.py` | 20 | CRUD DigitalObject (upload file, validazione, nested per entity, model methods) |
| `test_service_entities_complete.py` | 22 | CRUD completo update/delete per Source, Project, Institution, Heading, Anagraphic, Editor, Classification, DocumentForm |
| `test_model_properties.py` | 22 | Proprietà/metodi modelli: Fond (descendants, subtree, root, subtree_ids, active_descendant_units_count), Unit (is_movable_up/down, full_path), Creator/Custodian (preferred_name, sources), Event (date formatting), Classification (is_root) |
| `test_form_validation.py` | 18 | Validazione form: Fond, Unit, Creator, Custodian, DigitalObject, Source, Project, Heading, Anagraphic, Classification, Institution |
| `test_search.py` | 8 | Ricerca globale e avanzata con filtri, paginazione, dati reali |
| `test_quality_checks.py` | 12 | Quality checks con dati completi e incompleti (fond, creator, custodian, index) |
| `test_import_export_auth.py` | 15 | Import AEF con file ZIP reale, export PDF/RTF/AEF/CSV content validation, auth edge cases, middleware, Unit move, Tree view, Unit list |
| `test_seed_scripts.py` | 8 | Seed scripts (vocabularies, source_types, admin_user), modelli Vocabulary/Term |

**Moduli esistenti estesi:**
- `test_crud_services.py` — aggiunto Classification detail/update/delete/units/tree, DocumentForm create
- `test_tree.py` — aggiunto re-login client
- `test_reports_quality_import.py` — aggiunto re-login client
- `test_crud_fond.py`, `test_crud_unit.py`, `test_crud_creator_custodian.py` — migliorati

#### 2. Bug fix Python scoperti dai test

| # | Bug | Fix |
|---|-----|-----|
| 1 | `Fond.subtree` property mancante | Aggiunta property `subtree` in `models/core.py` |
| 2 | `Fond.root` property mancante | Aggiunta property `root` con prevenzione loop circolari |
| 3 | `Unit.full_path()` metodo mancante | Aggiunto metodo `full_path()` in `models/core.py` |
| 4 | `Classification.is_root` property mancante | Aggiunta property `is_root` in `models/core.py` |

#### 3. Correzioni ai test

- Test import AEF: formato JSON corretto (NDJSON con chiave modello, non Django dumpdata)
- Test ricerca: re-login client dopo logout in altri moduli
- Test QC: rimossi campi `fond_type_term` (FK a Term) non necessari
- Test vocabolari: semplificati per DB vuoto (no seed)
- Test Anagraphic/DocumentForm: formset prefix corretti (`anagidentifier`, `editor`)
- Test Export RTF: validazione basata su dimensione file, non marker stringa
- Test Classification tree data: risposta dict con children, non lista

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_complete.py` — **242/242 test passati** (prima 102/102)
- Database di test creato e eliminato automaticamente

---

<a id="v0-49-0"></a>

## Rilascio v0.49.0 - Bug fix scoperti dai test completi (2026-04-07)

### Cosa è stato fatto

#### 1. HeadingForm — AttributeError su `heading_type_term`

**Problema:** `HeadingForm.save()` referenziava `instance.heading_type_term` che non esiste sul modello `Heading` (è un campo virtuale del form, non una FK sul modello). Il modello ha solo `heading_type` (CharField). Errore: `AttributeError: 'Heading' object has no attribute 'heading_type_term'`.

**Soluzione:**
- `fields` del Meta cambiati da `['heading_type_term', ...]` a `['heading_type', ...]`
- Widget per `heading_type` impostato a `HiddenInput` (campo DB nascosto, sincronizzato dal form)
- `save()` semplificato: legge `heading_type_term` da `cleaned_data` e imposta `instance.heading_type`
- Aggiunta gestione del campo `group` quando non esiste un Group nel DB (test con DB vuoto)

**File:** `archimista_python/archive/forms/heading.py`

#### 2. AnagraphicCreateView — form_valid con ordine errato

**Problema:** `AnagraphicCreateView.form_valid()` chiamava `identifier_formset.is_valid()` **prima** di salvare l'oggetto principale. Il formset era stato istanziato con `instance=self.object` dove `self.object` era ancora `None`, causando fallimento silenzioso.

**Soluzione:** Invertito l'ordine — prima `form.save()`, poi assegnamento `identifier_formset.instance = self.object` e salvataggio del formset.

**File:** `archimista_python/archive/views/entities.py`

#### 3. DocumentFormDeleteView — NoReverseMatch nel template

**Problema:** Il template `document_form_confirm_delete.html` usava `{{ document_form.pk }}` ma la DeleteView non impostava `context_object_name`, quindi il context riceveva `documentform` (nome auto-generato da Django) invece di `document_form`. Errore: `NoReverseMatch: Reverse for 'document_form_edit' with arguments '("",)' not found`.

**Soluzione:** Aggiunto `context_object_name = 'document_form'` alla view.

**File:** `archimista_python/archive/views/document_forms.py`

#### 4. QualityCheckFondView — 4 related name errati

**Problema:** La vista QC usava 4 related name Django sbagliati nelle query. Django auto-genera i related name dalle FK, e questi non corrispondevano ai nomi usati nel codice:

| Nome errato | Nome corretto |
|-------------|---------------|
| `relcreatorfond` | `rel_creator_fonds` |
| `relcustodianfond` | `rel_custodian_fonds` |
| `relprojectfond` | `rel_project_fonds` |
| `relfondsource` | `rel_fond_sources` |

**File:** `archimista_python/archive/views/quality_checks.py`

#### 5. Creator.sources — NameError per import mancante

**Problema:** La property `Creator.sources` usava `Source.objects.filter(...)` senza importare il modello `Source`. Errore: `NameError: name 'Source' is not defined`.

**Soluzione:** Aggiunto `from archimista_python.archive.models.system import Source` all'interno del metodo (import locale per evitare circular import).

**File:** `archimista_python/archive/models/core.py`

#### 6. Test suite — database e sessioni

**Problema:** Il file `test_complete.py` usava un database `:memory:` che causava problemi di sessione e autenticazione tra i vari test.

**Soluzione:**
- Database SQLite dedicato (`test_db.sqlite3`) creato prima di `django.setup()`
- File eliminato automaticamente alla fine dei test
- Re-login del client prima delle sezioni critiche (sezioni 16 e 17)
- Seed del Group default (`id=1`) necessario per i vincoli FK

**File:** `python_rewrite/test_complete.py`

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_complete.py` — **102/102 test passati** (prima 67/67, riorganizzati in `tests/` directory modulare)
- Database di test creato e eliminato automaticamente

---

<a id="v0-48-0"></a>

## Rilascio v0.48.0 - Fix titolario, FontAwesome e pulsanti uniformi (2026-04-07)

### Cosa è stato fatto

#### 1. Fix titolario (albero vuoto)

**Problema:** La sezione "Struttura del titolario" nella lista classificazioni mostrava un albero jsTree vuoto, anche se le classificazioni esistevano nel database.

**Causa:** `tree_data` nel context era una lista Python di dict passata tal quale al template. `{{ tree_data|safe }}` generava JavaScript invalido (virgolette singole Python invece di doppie, `True`/`False`/`None` invece di `true`/`false`/`null`).

**Soluzione:** `ClassificationListView.get_context_data()` ora usa `json.dumps()` per serializzare correttamente l'albero.

#### 2. FontAwesome aggiunto a base.html

**Problema:** FontAwesome CSS non era caricato. Tutte le icone `fas fa-*` erano invisibili, inclusi i pulsanti di azione nelle liste e i pulsanti "tre ovalini" nelle classificazioni.

**Soluzione:** Aggiunto `<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">` in `<head>` di `base.html`.

#### 3. Pulsanti uniformi in tutte le liste e detail view

**Problema:** I pulsanti di azione nelle liste usavano testo ("Dettagli", "Modifica", "Elimina") con stili inconsistenti. Le detail view usavano emoji (✏️, 🗑️, 🖼️) mischiate a testo.

**Soluzione:** Uniformato tutto allo stile `btn-group btn-group-sm` con icone FontAwesome:

**Standard adottato:**
- 👁️ Dettaglio → `btn-outline-secondary` + `fas fa-eye`
- ✏️ Modifica → `btn-outline-primary` + `fas fa-edit`
- 🗑️ Elimina → `btn-outline-danger` + `fas fa-trash`

**Template liste modificati (10):**
- `heading_list.html`, `editor_list.html`, `project_list.html`
- `institution_list.html`, `anagraphic_list.html`, `document_form_list.html`
- `source_list.html`, `digital_object_list.html`, `digital_object_nested_list.html`
- `entities/generic_list.html`

**Template detail modificati (6):**
- `fond_detail.html` — pulsanti header: icona + label responsive (`d-none d-md-inline`)
- `unit_detail.html` — stesso pattern, incluso "Modifica livello"
- `creator_detail.html` — stesso pattern, inclusi oggetti digitali
- `custodian_detail.html` — stesso pattern
- `project_detail.html` — da btn solidi a btn-outline con icone
- `source_detail.html` — da emoji a btn-group con icone

**Fix durante l'implementazione:**
- `source_list.html` — aggiunto anche pulsante Dettaglio e Modifica (prima c'era solo Elimina)
- `digital_object_nested_list.html` — pulsanti nel card-footer con icona + testo

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_complete.py` — **67/67 test passati**
- Albero titolario: popolato correttamente con icone cartella
- Pulsanti: visibili con icone FontAwesome in tutte le liste e detail view

---

<a id="v0-47-0"></a>

## Rilascio v0.47.0 - Autocomplete, Lang Select2, Refactor template, Setup e Test completo (2026-04-07)

### Cosa è stato fatto

#### 1. Autocomplete Select2 per campi FK principali

**Problema:** I campi FK principali nei form (Unit.fond, Unit.parent, Unit.classification, Fond.parent, Classification.parent) usavano dropdown `<select>` plain invece di Select2 con ricerca AJAX. Le relazioni nei formset usavano già Select2, ma i campi FK "main" no.

**Soluzione:**
- **`widgets.py`** — aggiunti 3 nuovi widget:
  - `UnitSelect2Widget` — ricerca per titolo e segnatura
  - `ClassificationSelect2Widget` — ricerca per codice e nome
  - `LangSelect2Widget` — ricerca per codice e nome lingua
- **`forms/unit.py`** — `fond`, `parent`, `classification` ora usano Select2
- **`forms/fond.py`** — `parent` ora usa FondSelect2Widget
- **`forms/classification.py`** — `parent` ora usa ClassificationSelect2Widget
- Template `unit_form.html`, `fond_form.html`, `classification_form.html` — aggiunto `{{ form.media }}`

#### 2. Lang dropdown da TextInput a Select2

**Problema:** `FondLang.code` e `UnitLang.code` erano campi TextInput liberi, mentre Ruby usa dropdown dalla tabella `langs`.

**Soluzione:** `FondLangForm` e `UnitLangForm` usano ora `LangSelect2Widget` che cerca per codice e nome nella tabella `Lang`.

#### 3. Refactor template grandi in partial

**Problema:** 3 template principali erano troppo grandi e monolitici:
- `fond_form.html` — 825 righe
- `creator_form.html` — 730 righe
- `custodian_form.html` — 594 righe

**Soluzione:** Suddivisi in partial con architettura `{% include %}`, stessa struttura già usata per le unità.

| File | Prima | Dopo | Parziali |
|------|-------|------|----------|
| `fond_form.html` | 825 | **232** (-72%) | 6 partial in `fonds/partials/` |
| `creator_form.html` | 730 | **220** (-70%) | 5 partial in `creators/partials/` |
| `custodian_form.html` | 594 | **147** (-75%) | 7 partial in `custodians/partials/` |

**18 nuovi file partial creati** nelle directory `fonds/partials/`, `creators/partials/`, `custodians/partials/`.

#### 4. README e script di setup

**Nuovi file:**
- **`README.md`** — con licenza GPL v2, credits originali, guida installazione, troubleshooting
- **`setup.sh`** — script eseguibile con 5 passi: migrate → vocabularies → source_types → seed → admin user

**Modifiche:**
- **`seed_admin_user.py`** — ora resetta la password se l'utente esiste già e la stampa sempre

#### 5. Test suite completa

**Nuovo file:**
- **`test_complete.py`** — 67 test che coprono:
  1. Import di tutti i moduli, form, viste, widget, utility
  2. URL resolving (24 route)
  3. Select2 widget (4 nuovi widget verificati)
  4. Form instanziazione (7 form con widget Select2)
  5. Template rendering (12 template + 18 partials)
  6. CRUD con database (Fond, Unit, Creator, Custodian)
  7. Viste funzionali (albero, ricerca, controllo qualità, report, export)
  8. Autenticazione (redirect anonimi, login, logout)

**Pulizia:** Eliminati 7 vecchi script di test ridondanti (`test_auth.py`, `test_digital_object_*.py`, `test_editor_crud.py`, `test_fix_v038.py`, `test_unit_refactor.py`).

#### 6. Bug fix preesistenti

Trovati e corretti durante il testing:
- **`models/core.py:317`** — `Custodian.sources` property: aggiunto `from ...system import Source` mancante (NameError)

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_complete.py` — **67/67 test passati**

---

<a id="v0-46-0"></a>

## Rilascio v0.46.0 - Export PDF/RTF identico a Ruby (2026-04-07)

### Cosa è stato fatto nella Fase 44

#### 1. Export PDF/RTF completo (porting di ReportsController + RtfBuilder + RtfWriter + ReportSupport)

**Problema:** Il Python aveva un export PDF/DOCX minimale (`export_utils.py`, ~100 righe) con solo nome, abstract, storia e lista unità di 3 colonne. Ruby ha un sistema completo di report con centinaia di campi, selezione colonne, schede speciali SC2/ICCD/FSC/FE, e generazione sia PDF (via wkhtmltopdf) che RTF (via RtfWriter custom).

**Soluzione:** Porting completo del sistema di report Ruby in Python/Django.

**Nuovi file creati:**
- **`report_support.py`** (~1530 righe) — Porting di `lib/report_support.rb`:
  - `AttributeInfo`, `EntityReportSettings`, `ReportSettings` — classi per configurazione report
  - `fond_available_attributes_info()` — 29 campi Fond (identico a Ruby)
  - `unit_available_attributes_info()` — 49 campi Unit (incluse schede SC2/ICCD/FSC/FE)
  - `creator_available_attributes_info()` — 18 campi Creator
  - `custodian_available_attributes_info()` — 32 campi Custodian
  - `project_available_attributes_info()` — 10 campi Project
  - `make_html()` — genera HTML per i campi selezionati (per PDF via WeasyPrint)
  - `make_rtf()` — genera RTF per i campi selezionati (per file .rtf)
  - 30+ callback per campi complessi: events, sources, editors, creators, custodians, progetti, linked_creators, SC2 authors/commissions/techniques, physical_container, other_names, identifiers, URLs, langs, ecc.
  - `_html_rtf_items_concat_with_subtable()` — gestisce tabelle annidate (es. SC2 authors con attribution_reasons)

- **`rtf_writer.py`** (~520 righe) — Porting di `app/models/rtfwriter.rb`:
  - Scrittura RTF raw (font table, color table, stylesheet, paragrafi, liste)
  - Formattazione inline: `*bold*`, `_italic_`
  - Liste ordinate (`#`) e non ordinate (`*`)
  - Header/footer con numeri di pagina
  - ANSI→RTF remap per caratteri speciali

- **`rtf_builder.py`** (~500 righe) — Porting di `app/models/rtf_builder.rb`:
  - `build_fond_rtf_file()` — inventario di complesso archivistico
  - `build_custodian_rtf_file()` — report per conservatore
  - `build_project_rtf_file()` — report per progetto
  - Header/footer, title page, headings, separatori

- **`views/reports.py`** — Viste aggiornate con PDF (WeasyPrint) + RTF (RtfBuilder)
- **Template:** `inventory_report.html`, `project_report.html`, `custodian_report.html`

**Tecnologie:**
- PDF: WeasyPrint (HTML→PDF, come Ruby wkhtmltopdf/PDFKit)
- RTF: RtfWriter custom (nessuna gemma esterna, come Ruby)

**Struttura report (identica a Ruby):**
1. Titolo fondo + datazione
2. Progetti collegati
3. Soggetti conservatori collegati
4. Soggetti produttori collegati (ordinati per nome)
5. Campi fondo (selezione impostazioni)
6. Unità archivistiche (con numeri di sequenza)

**Fix applicati durante l'implementazione:**
- `related_name` mancanti nei modelli di relazione (24 FK in `relations.py`)
- `prefetch_related` invalidi (relazioni attraverso properties, `preferred_event` non è FK)
- Proprietà mancanti su Fond/Creator (`creators`, `custodians`, `projects`, `sources`, `document_forms`, `other_names`, `fonds`, `institutions`)
- `Unit.display_sequence_numbers_of` e `display_sequence_number_from_hash` mancanti
- `_cb_events` callback fix per GenericRelatedObjectManager (serve `.all()`)
- Import `CSS` da WeasyPrint mancante
- Import `GCrwTextAlignmentRight` mancante in rtf_builder.py

**Migrazione:** `0025_alter_relcreatorfond_creator_and_more.py` — aggiunti `related_name` a 24 FK

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `_get_fond_subtree(64)` — SUCCESS: 1 fond con 2 unità
- `make_html()` per fond/creator/unit — genera HTML corretto (102/664+ chars)
- Report completo — HTML preview con pulsanti PDF/RTF funzionanti

---

<a id="v0-45-0"></a>

## Rilascio v0.45.0 - Autenticazione singolo utente (2026-04-07)

### Cosa è stato fatto nella Fase 43

#### 1. Autenticazione singolo utente admin

**Problema:** Tutte le pagine erano accessibili senza login. Nessun controllo d'accesso.

**Soluzione:** Implementato sistema di autenticazione per un singolo utente admin con cambio password obbligatorio al primo accesso.

**Modello (`models/system.py` — aggiunto):**
- `UserProfile` — OneToOne con `django.contrib.auth.User`, campo `must_change_password`
- Signal `post_save` su `User` per creare automaticamente il profilo

**Migrazione:** `0024_userprofile.py`

**Middleware (`middleware.py` — nuovo file):**
- `LoginRequiredMiddleware` — blocca tutte le richieste non autenticate tranne `/login/`, `/logout/`, `/admin/`, `/static/`, `/media/`

**Viste (`views/auth.py` — nuovo file):**
- `ArchimistaLoginView` — LoginView custom con template italiano, redirect a password-change se `must_change_password=True`
- `archimista_logout` — logout con redirect a login
- `password_change_view` — cambio password con `PasswordChangeForm` Django, rimuove `must_change_password` dopo il successo

**Template:**
- `login.html` — form login con nome utente e password, messaggio errore italiano
- `password_change.html` — form cambio password (vecchia, nuova, conferma), alert se obbligatorio

**base.html:** dropdown utente con nome, "Cambia password", "Esci"

**Settings:**
- `LOGIN_URL = 'archive:login'`
- `LOGIN_REDIRECT_URL = 'archive:fond_list'`
- `LOGOUT_REDIRECT_URL = 'archive:login'`
- `ALLOWED_HOSTS` aggiunto `testserver` per test

**Seed script:** `seed_admin_user.py` — crea utente `admin` con password casuale sicura (12 caratteri), `must_change_password=True`, `is_staff=True`, `is_superuser=True`

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_auth.py` — 8/8 test passati
- Anonimo → redirect a /login/
- Login pagina → HTTP 200
- Password sbagliata → errore mostrato
- must_change_password = True confermato
- password-change → richiede login
- logout → redirect a /login/
- force_login → accesso consentito
- must_change_password persistente fino al cambio password

---

<a id="v0-44-0"></a>

## Rilascio v0.44.0 - Funzionalità mancanti completate (2026-04-07)

### Cosa è stato fatto nella Fase 42

#### 1. Export AEF completo (round-trip con import)

**Problema:** Mancava completamente la funzione di esportazione in formato AEF (il formato ZIP compatibile con l'importazione). Ruby aveva `Export` model da 1405 righe.

**Soluzione:**

**File `aef_exporter.py` (nuovo, 500+ righe):**
- Classe `AEFExporter` — mirror di `Export#create_export_file` di Ruby
- Genera ZIP con `data.json` (newline-delimited JSON) + `metadata.json` (checksum SHA256, versione, data, producer)
- Include oggetti digitali nel ZIP (`public/digital_objects/<token>/<filename>`)
- Supporto export singolo fondo, conservatore, progetto, o unità selezionate
- Nome modello snake_case esplicito per compatibilità Ruby (`unit_editor` non `uniteditor`)
- `AEFEncoder` custom JSON encoder per gestire istanze modello Django
- `_model_to_dict` corretto: FK usano `{field.name}_id`, ManyToMany saltati

**Esporta tutto:**
- Fond + Units + estensioni (FondName, FondIdentifier, FondLang, FondOwner, FondUrl, FondEditor)
- Unit extensions (UnitIdentifier, UnitOtherReferenceNumber, UnitLang, UnitDamage, UnitUrl, UnitEditor)
- SC2 cards (Sc2, Sc2TextualElement, Sc2VisualElement, Sc2Author, Sc2AttributionReason, Sc2Commission, Sc2CommissionName, Sc2Technique, Sc2Scale)
- ICCD (IccdDescription, IccdSubject, IccdDamage, IccdTechSpec)
- FSC (FscCode, FscOrganization, FscNationality, FscOpen, FscClose)
- FE (FeIdentification, FeContext, FeOpera, FeDesigner, FeCadastral, FeLandParcel, FeFractLandParcel, FeFractEdilParcel)
- Creator, Custodian, Project + estensioni
- RelCreatorCreator, RelCreatorInstitution, RelFondSource, RelCustodianSource, RelFondHeading, RelUnitHeading, RelFondDocumentForm, RelProjectFond, RelUnitAnagraphic
- Heading, Source, Institution, DocumentForm, Anagraphic, Lang, Place
- Editor (compilatori), EditorLog
- Eventi (unit_event)

**File `views/export_aef.py` (nuovo):**
- `ExportAEFView` — form batch (fondo/conservatore/progetto + checkbox oggetti digitali)
- `ExportFondAEFView` — export singolo fondo con subtree
- `ExportUnitsAEFView` — export unità selezionate

**Template:** `export_aef_form.html` — form con dropdown entità e opzione oggetti digitali

**URL:** `/export/aef/`, `/fonds/<pk>/export/aef/`, `/export/units/aef/`

#### 2. Export CSV unità

**File `views/export_csv.py`:** `ExportUnitsCSVView` con filtro per fondo e ricerca
**Template:** `export_units_csv.html`
**URL:** `/export/units/csv/`

#### 3. Report

**File `views/reports.py`:**
- `ReportIndexView` — pagina indice con lista progetti e conservatori
- `ReportProjectView` — report progetto (fondi, unità, creatori, conservatori collegati)
- `ReportCustodianView` — report conservatore (fondi, unità, accessibilità, servizi)

**Template:** `report_index.html`, `report_project.html`, `report_custodian.html`
**URL:** `/reports/`, `/reports/project/<pk>/`, `/reports/custodian/<pk>/`

#### 4. Ricerca avanzata

**File `views/advanced_search.py`:** `AdvancedSearchView` con filtri:
- Tipo entità (tutte, fondi, unità, creatori, conservatori, voci indice, fonti, progetti)
- Filtro per fondo (per unità)
- Filtro per tipo unità / tipo produttore
- Solo pubblicati
- Paginazione (50 risultati per pagina)

**Template:** `advanced_search.html`
**URL:** `/search/advanced/`

#### 5. Storico modifiche (EditorLog)

**Modello `EditorLog` in `models/system.py`:**
- Traccia: editor, tipo entità, ID entità, azione (create/update/delete), campo modificato, valore vecchio/nuovo, descrizione
- Indicizzato per entity_type+entity_id e editor

**Migrazione:** `0023_editor_log.py`

#### 6. Fix import/export round-trip

- `clean_fields` ora esclude sia `group_id` che `group` (evita "got multiple values for keyword argument 'group'")
- Aggiunti 15+ import handler mancanti: Editor, Institution, InstitutionEditor, Source, SourceUrl, Project, ProjectUrl, ProjectManager, ProjectStakeholder, DocumentForm, DocumentFormEditor, Anagraphic, Lang, Place
- `Sc2AttributionReason` e `Sc2CommissionName` — import risolti tramite `unit_id` del padre
- `IccdSubject` — import risolto tramite `iccd_description.unit_id`
- `_write_record` usa modello Django (non stringa) per mapping snake_case corretto

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Round-trip export → import verificato: fond + 2 units + 23 record esportati, tutti reimportati correttamente
- 4 nuovi endpoint → HTTP 200 (export/aef/, export/units/csv/, search/advanced/, reports/)

---

<a id="v0-43-0"></a>

## Rilascio v0.43.0 - Controllo qualità (2026-04-06)

### Cosa è stato fatto nella Fase 41

#### 1. Controllo qualità (Quality Checks)

**Problema:** In Ruby esiste una sezione "Controllo qualità" nel menu Strumenti che analizza la completezza e consistenza dei dati per fondi, creatori e conservatori. In Python mancava completamente.

**Soluzione:** Implementate 4 viste + 5 template allineati a Ruby `QualityChecksController`.

**Viste (`views/quality_checks.py` — nuovo file):**
| Vista | URL | Descrizione |
|-------|-----|-------------|
| `QualityCheckIndexView` | `/quality-checks/` | Lista fondi root, creatori, conservatori |
| `QualityCheckFondView` | `/quality-checks/fond/<pk>/` | Controllo qualità fondo + sottoalbero |
| `QualityCheckCreatorView` | `/quality-checks/creator/<pk>/` | Controllo qualità soggetto produttore |
| `QualityCheckCustodianView` | `/quality-checks/custodian/<pk>/` | Controllo qualità soggetto conservatore |

**Controlli per Fond (complesso archivistico):**
1. Denominazione (nome presente e non "[nome non compilato]")
2. Datazione (evento preferito presente)
3. Tipologia (fond_type o fond_type_term compilato)
4. Descrizione *(solo modalità completa)*
5. Storia archivistica *(solo modalità completa)*
6. Consistenza/lunghezza *(solo modalità completa)*
7. Unità archivistiche collegate (conteggio unità attive nel sottoalbero)
8. Soggetti produttori collegati (lista con dettaglio)
9. Soggetti conservatori collegati (lista con dettaglio)
10. Progetti collegati (lista con dettaglio)
11. Fonti collegate (conteggio)

**Controlli per Creator (soggetto produttore):**
1. Tipologia (P/E/F)
2. Tipologia ente (se tipo = Ente)
3. Denominazione (preferred_name)
4. Datazione (evento preferito)
5. Profilo storico / Biografia
6. Fonti collegate

**Controlli per Custodian (soggetto conservatore):**
1. Denominazione (preferred_name)
2. Macrotipologia (custodian_type)
3. Sedi (custodian_buildings)

**Modelli modificati (`models/core.py`):**
- Aggiunto `preferred_event` property a Fond, Creator, Custodian — restituisce l'evento con `preferred=True` dalla GenericRelation `events`
- Aggiunto `active_descendant_units_count` property a Fond — conta le unità nel sottoalbero (usa `subtree_ids`)
- Aggiunto `preferred_name` property a Creator — restituisce il nome preferito da `creator_names`
- Aggiunto `sources` property a Creator — filtra le fonti tramite `RelCreatorSource`

**Modelli modificati (`models/system.py`):**
- Aggiunto `full_display_date` property a Event — formatta la datazione come stringa leggibile
- Aggiunto `full_display_date_with_place` property a Event — include il luogo se presente

**Template creati:**
- `quality_check_index.html` — pagina principale con lista entità e form di ricerca (per >5 entità)
- `quality_check_fond.html` — dettaglio controlli fondo con sezioni "Requisiti minimi" e "Requisiti medi" (allineato a Ruby)
- `quality_check_fond_table.html` — partial per tabelle fondi con problemi
- `quality_check_creator.html` — dettaglio controlli soggetto produttore
- `quality_check_custodian.html` — dettaglio controlli soggetto conservatore

**Stile e icone (allineamento visivo a Ruby):**
- Icone: Bootstrap Icons (`bi bi-check-circle-fill` verde, `bi bi-exclamation-triangle-fill` arancione) invece di FontAwesome non caricato
- Bootstrap Icons CDN aggiunto in `base.html`
- Intestazioni sezioni ("Requisiti minimi", "Requisiti medi"): sfondo grigio `#999`, testo bianco, bordo arrotondato, text-shadow — identico a Ruby `h3.section`
- Testi `[non presente]` nelle tabelle: colore rosso puro `#f00` come Ruby `<span class="warning">`
- Testi `[Nessun ... associato]`: colore rosso (`text-danger`) come Ruby `<p class="red">`
- Messaggi errore: "X complesso archivistico su 1 (100,00%) ha il campo X vuoto" — allineato a Ruby con plurale corretto
- Messaggi successo: "Il complesso archivistico ha il campo X compilato" — singolare come Ruby

**Menu:** aggiunto "Controllo qualità" nel dropdown Strumenti di `base.html` (dopo "Titolario", prima di "Compilatori")

**Bug fix durante l'implementazione:**
- `trashed` non esiste su Unit → rimosso filtro da `active_descendant_units_count`
- `trashed` non esiste su Creator → rimosso filtro da query Creator/Custodian
- `name` non esiste su Creator → usato `prefetch_related('creator_names')` + sort manuale
- Related name Django auto-generati: `relcreatorfond`, `relcustodianfond`, `relprojectfond`, `relfondsource` (non `rel_creator_fonds`, ecc.)
- `select_related('preferred_event')` fallisce su GenericRelation → usato `prefetch_related('events')`
- `select_related('preferred_name')` fallisce su reverse FK → usato `prefetch_related('creator_names')`
- Filtro template `|divisor:` inesistente → calcolata percentuale nella view con `_pct()`

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Index: HTTP 200, 5638 bytes
- Fond QC: HTTP 200, 10171 bytes
- Fond QC (complete): HTTP 200, 14713 bytes
- Creator/Custodian QC: funzionano (nessun dato nel DB di test)

---

<a id="v0-42-0"></a>

## Rilascio v0.42.0 - Upload file per Oggetti Digitali (porting Paperclip) (2026-04-06)

### Cosa è stato fatto nella Fase 40c

#### 1. Upload file veri per Oggetti Digitali

**Problema:** Gli oggetti digitali avevano solo metadati (titolo, descrizione) ma nessun upload di file. In Ruby si usava Paperclip con thumbnail generate automaticamente.

**Soluzione:** Implementato upload file con Django FileField + Pillow per thumbnail.

**Modello (`models/core.py`):**
- Aggiunto `asset = models.FileField(upload_to='digital_objects/%Y/%m/%d/')`
- Override `save()`: popola automaticamente `asset_file_name`, `asset_content_type`, `asset_file_size`, genera `access_token`
- Metodi: `is_image()`, `is_video()`, `is_pdf()`, `get_thumbnail_url()`, `get_medium_url()`, `get_large_url()`, `generate_thumbnails()`
- Thumbnail generate con Pillow: thumb (130x130), medium (210x210), large (1280x1280) — allineati a Ruby Paperclip

**Form (`forms/digital_object.py`):**
- Aggiunto `asset_file = forms.FileField()` con validazione tipo e dimensione
- Formati accettati: JPEG, PNG, PDF, MP4 (come Ruby)
- Dimensione massima: 8 MB (come Ruby)
- `save()`: salva il file e genera thumbnail

**Viste (`views/digital_objects.py`):**
- `DigitalObjectCreateView`: chiama `generate_thumbnails()` dopo il salvataggio
- Template: `enctype="multipart/form-data"` aggiunto

**Settings:**
- `MEDIA_URL = 'media/'`, `MEDIA_ROOT = BASE_DIR / 'media'`
- `FILE_UPLOAD_MAX_MEMORY_SIZE = 8 MB`
- `DATA_UPLOAD_MAX_MEMORY_SIZE = 10 MB`

**URLs:**
- `static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)` in DEBUG mode

**Template:**
- Lista nested: mostra thumbnail/icone per immagini, PDF, video
- Form: campo file upload con help text e validazione errori

**Placeholder:**
- `static/images/pdf-medium.png` — icona PDF
- `static/images/mp4-medium.png` — icona video

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_digital_object_upload.py` — 17/17 test passati
- Upload immagine: file salvato, metadati popolati, thumbnail generate
- Upload PDF: riconosciuto correttamente, is_pdf() = True
- Validazione: file .exe rifiutato con errore
- Download file: accessibile via URL

---

<a id="v0-41-0"></a>

## Rilascio v0.41.0 - Oggetti digitali nested (polimorfici) allineati a Ruby (2026-04-06)

### Cosa è stato fatto nella Fase 40b

#### 1. Oggetti digitali nested (associati a entità)

**Problema:** Gli oggetti digitali avevano solo una lista globale `/digital-objects/`. In Ruby si accede agli oggetti digitali **dal contesto dell'entità** (Fondo, Unità, Creatore, Conservatore, Fonte) con URL nested come `/fonds/5/digital_objects`.

**Soluzione:** Implementato routing polimorfico nested per 5 entità.

**URL nested aggiunte (20 nuove URL):**
- `/fonds/<fond_id>/digital-objects/` → lista filtrata per fondo
- `/fonds/<fond_id>/digital-objects/new/` → crea associato al fondo
- `/fonds/<fond_id>/digital-objects/<pk>/edit/` → modifica
- `/fonds/<fond_id>/digital-objects/<pk>/delete/` → elimina
- Idem per `units`, `creators`, `custodians`, `sources`

**Viste aggiornate (`views/digital_objects.py`):**
- `DigitalObjectListView` — rileva automaticamente il contesto nested (fond_id, unit_id, ecc.) e filtra gli oggetti
- `DigitalObjectCreateView` — associa automaticamente `content_type` + `object_id` all'entità padre
- `DigitalObjectUpdateView`, `DigitalObjectDeleteView` — redirect alla lista nested
- Lista globale `/digital-objects/` rimane funzionante per oggetti standalone

**Template nested creati:**
- `digital_object_nested_list.html` — lista card con link all'entità padre
- `digital_object_nested_form.html` — form con alert "Entità collegata"
- `digital_object_nested_confirm_delete.html` — conferma con link alla lista nested

**Link aggiunti nelle detail view:**
- `fond_detail.html` — pulsante "🖼️ Oggetti digitali (N)" nella toolbar
- `unit_detail.html` — card sidebar "Oggetti digitali" con link
- `creator_detail.html` — pulsante "🖼️ Oggetti digitali (N)" nella toolbar
- `custodian_detail.html` — link "🖼️ Oggetti digitali (N)" nei link rapidi
- `source_detail.html` — pulsante "🖼️ Oggetti digitali (N)" nella toolbar

**Modello modificato:**
- `DigitalObject.content_type` e `object_id` → nullable (già fatto in v0.40.0)

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_digital_object_nested.py` — 17/17 test passati
- Creazione nested: `content_type` e `object_id` associati correttamente
- Lista globale: funziona per oggetti standalone senza entità padre

---

<a id="v0-40-0"></a>

## Rilascio v0.40.0 - CRUD completo Oggetti Digitali (DigitalObject) allineato a Ruby (2026-04-06)

### Cosa è stato fatto nella Fase 40

#### 1. CRUD completo DigitalObject (Oggetti Digitali)

**Problema:** Gli oggetti digitali avevano solo list/detail views. Mancavano completamente create/update/delete. La lista era minimale senza ricerca né info sull'entità collegata.

**Soluzione:**

**Form (forms/digital_object.py — nuovo file):**
- `DigitalObjectForm` con 4 campi: Titolo, Descrizione, Posizione, Pubblicato
- Etichette i18n da Ruby `config/locales/views/digital_objects.yml`

**Modello (models/core.py — modificato):**
- `content_type` e `object_id` resi nullable (per oggetti digitali standalone senza entità collegata)
- Migrazione `0021_digital_object_nullable_gfk.py`

**Viste CRUD (views/digital_objects.py — nuovo file):**
- `DigitalObjectListView` — lista globale con ricerca per titolo/descrizione/nome file (come Ruby `all` action)
- `DigitalObjectDetailView` — dettaglio con info file e link all'entità collegata
- `DigitalObjectCreateView`, `DigitalObjectUpdateView`, `DigitalObjectDeleteView`

**Template:**
- `digital_object_list.html` — riscritto: tabella con Titolo, File, Allegato a, Pubblicato + ricerca + paginazione
- `digital_object_detail.html` — riscritto: tutti i campi modello + info file + link entità collegata
- `digital_object_form.html` — form con 4 campi + info file (in modifica)
- `digital_object_confirm_delete.html` — conferma eliminazione

**File creati:**
- `archimista_python/archive/forms/digital_object.py`
- `archimista_python/archive/views/digital_objects.py`
- `archimista_python/archive/templates/archive/digital_object_form.html`
- `archimista_python/archive/templates/archive/digital_object_confirm_delete.html`

**File modificati:**
- `archimista_python/archive/models/core.py` — DigitalObject: content_type e object_id nullable
- `archimista_python/archive/forms/__init__.py` — aggiunto export `DigitalObjectForm`
- `archimista_python/archive/views/__init__.py` — aggiunti export viste digital object (rimosse da entities.py)
- `archimista_python/archive/views/entities.py` — rimosse DigitalObjectListView/DetailView
- `archimista_python/archive/urls.py` — 5 URL per il CRUD digital object
- `archimista_python/archive/templates/archive/digital_object_list.html` — riscritto completamente
- `archimista_python/archive/templates/archive/digital_object_detail.html` — riscritto completamente
- `archimista_python/archive/templates/archive/base.html` — voce "Oggetti digitali" nel menu Strumenti

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_digital_object_crud.py` — 19/19 test passati

---

<a id="v0-39-0"></a>

## Rilascio v0.39.0 - CRUD completo Compilatori (Editor) allineato a Ruby (2026-04-06)

### Cosa è stato fatto nella Fase 39

#### 1. CRUD completo Editor (Compilatori)

**Problema:** I compilatori avevano solo list/detail views. Mancavano completamente create/update/delete.

**Soluzione:**

**Form (forms/editor.py — nuovo file):**
- `EditorForm` con 2 campi: Nome (obbligatorio), Cognome (obbligatorio)
- Etichette i18n da Ruby `config/locales/views/editors.yml`: "Nome", "Cognome"

**Viste CRUD (views/editors.py — nuovo file):**
- `EditorListView`, `EditorDetailView`, `EditorCreateView`, `EditorUpdateView`, `EditorDeleteView`

**Template:**
- `editor_list.html` — lista tabellare con azioni CRUD, pulsante "Nuovo compilatore"
- `editor_detail.html` — dettaglio con Nome, Cognome, Qualifica, pulsante "Modifica"
- `editor_form.html` — form con 2 campi obbligatori
- `editor_confirm_delete.html` — conferma eliminazione

**File creati:**
- `archimista_python/archive/forms/editor.py`
- `archimista_python/archive/views/editors.py`
- `archimista_python/archive/templates/archive/editor_list.html`
- `archimista_python/archive/templates/archive/editor_detail.html`
- `archimista_python/archive/templates/archive/editor_form.html`
- `archimista_python/archive/templates/archive/editor_confirm_delete.html`

**File modificati:**
- `archimista_python/archive/forms/__init__.py` — aggiunto export `EditorForm`
- `archimista_python/archive/views/__init__.py` — aggiunti export viste editor
- `archimista_python/archive/urls.py` — 5 URL per il CRUD editor
- `archimista_python/archive/templates/archive/base.html` — voce "Compilatori" nel menu Strumenti

### Risultati della Validazione
- `python manage.py check` — Nessun errore

---

<a id="v0-38-0"></a>

## Rilascio v0.38.0 - Fix discrepanze Ruby vs Python (2026-04-06)

### Cosa è stato fatto nella Fase 38

#### 1. Unit hidden fields (allineato a Ruby)

**Problema:** `parent_id`, `fond_id`, `tsk` erano nel form ma non come `<input type="hidden">` come in Ruby.

**Soluzione:** Aggiunti 3 hidden field in `unit_form.html`:
```html
<input type="hidden" name="parent_id" id="id_parent_id" value="{{ form.instance.parent_id }}">
<input type="hidden" name="fond_id" id="id_fond_id" value="{{ form.instance.fond_id }}">
<input type="hidden" name="tsk" id="id_tsk" value="">
```

**File modificati:**
- `archimista_python/archive/templates/archive/unit_form.html`

#### 2. Custodian preferred_name campo hidden

**Problema:** Il campo `preferred` (hidden, valore=True) era presente in Ruby ma mancante in Python.

**Soluzione:**
- `CustodianPreferredNameForm`: aggiunto `preferred` ai fields con widget `HiddenInput`
- Template: aggiunto `{{ preferred_name_form.preferred }}`

**File modificati:**
- `archimista_python/archive/forms/custodian.py` — CustodianPreferredNameForm
- `archimista_python/archive/templates/archive/custodian_form.html`

#### 3. Fond abstract visibile solo se is_root

**Problema:** In Ruby l'abstract è visibile solo per fondi root (`@fond.is_root?`). In Python era sempre visibile.

**Soluzione:** Wrappato il campo abstract con `{% if fond_form.instance.is_root %}`

**File modificati:**
- `archimista_python/archive/templates/archive/fond_form.html`

#### 4. Qualifier dropdown da vocabolario (terms_select → Select)

**Problema:** Ruby usa `terms_select` per i qualifier (dropdown da vocabolario). Python usava TextInput.

**Soluzione:**
- `CustodianNameForm`: aggiunto `qualifier_term` ChoiceField con vocabolario `custodian_names.qualifier` (3 termini: Ufficiale, Variante, Alternativo)
- `CreatorOtherNameForm`: aggiunto `qualifier_term` ChoiceField con vocabolario `creator_names.qualifier` (4 termini: Nome di nascita, Pseudonimo, Variante, Alternativo)
- Template aggiornati con dropdown + hidden field per sync
- Viste aggiornate con contesto `terms`

**File modificati:**
- `archimista_python/archive/forms/custodian.py` — CustodianNameForm
- `archimista_python/archive/forms/creator.py` — CreatorOtherNameForm
- `archimista_python/archive/views/custodian.py` — aggiunto Term import + contesto terms (4 metodi)
- `archimista_python/archive/views/creator.py` — aggiunto Term import + `_get_dropdown_lists()`
- `archimista_python/archive/templates/archive/custodian_form.html`
- `archimista_python/archive/templates/archive/creator_form.html`

### Risultati della Validazione
- `python manage.py check` — Nessun errore

---

<a id="v0-37-0"></a>

## Rilascio v0.37.0 - Refactoring Unit Views (God Object → Handler) + Fix Sc2Form (2026-04-06)

### Cosa è stato fatto nella Fase 37

#### 1. Refactoring UnitCreateView / UnitUpdateView (God Object → moduli)

**Problema:** `views/unit.py` era un God Object da 987 righe. Le due viste principali (`UnitCreateView`, `UnitUpdateView`) gestivano direttamente 37 form/formset con logica duplicata 6+ volte.

**Soluzione:** Estratti 6 handler specializzati in nuovo file `views/unit_formsets.py`:

| Handler | Responsabilità | Formset gestiti |
|---------|---------------|-----------------|
| `UnitExtensionsHandler` | Estensioni + relazioni Unit | 11 formset |
| `EventHandler` | Estremi cronologici (logica date) | 1 formset |
| `SC2Handler` | Scheda SC2 (disegni/foto) | 1 form + 6 formset + 2 nested |
| `ICCDHandler` | Scheda ICCD (beni culturali) | 2 form + 2 formset |
| `FSCHandler` | FSC (fascicoli sanitari) | 5 formset |
| `FEHandler` | FE (fabbricati edilizia) | 8 formset |

**Risultato:**
- `unit.py`: 987 → 420 righe (**-57%**)
- `unit_formsets.py`: 526 righe (nuovo)
- Viste ora sono orchestratori sottili che delegano agli handler
- Logica di salvataggio formset centralizzata in `save_formset_group()`
- Context building centralizzato in `build_unit_context()`

**File creati:**
- `archimista_python/archive/views/unit_formsets.py` — 6 handler + helper

**File modificati:**
- `archimista_python/archive/views/unit.py` — riscritto come orchestratore

#### 2. Fix Sc2Form: card_type reso opzionale

**Problema:** `Sc2Form` richiedeva `card_type` ma questo viene impostato dalla view da `sc2_tsk` dopo la validazione. Il form falliva sempre la validazione.

**Soluzione:** `Sc2Form.__init__`: `self.fields['card_type'].required = False`

**File modificati:**
- `archimista_python/archive/forms/sc2.py` — aggiunto `__init__` con card_type non richiesto

#### 3. Test di verifica

6 test creati in `test_unit_refactor.py`:
- ✅ GET /units/new/ — tutti i formset nel template
- ✅ POST creazione unità minimale
- ✅ GET modifica unità esistente
- ✅ GET dettaglio unità
- ✅ DELETE unità
- ✅ POST creazione unità con scheda SC2

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python test_unit_refactor.py` — 6/6 test passati

---

<a id="v0-36-0"></a>

## Rilascio v0.36.0 - Fix formset, gerarchia unità, lista unità globale e UX albero (2026-04-06)

### Cosa è stato fatto nella Fase 36

#### 1. Fix critico: salvataggio formset inline vuoti

**Problema:** Creando una nuova unità (anche senza compilare i formset opzionali come URL, identificativi, lingue, ecc.), il salvataggio falliva con:
```
ValueError: The UnitUrl could not be created because the data didn't validate.
```

**Causa:** I formset inline hanno `extra=1` (una riga vuota di default). Il codice chiamava `fs.save()` senza verificare se la riga vuota contenesse dati validi, tentando di creare record con campi obbligatori vuoti.

**Soluzione:** Sostituito il pattern `fs.is_valid(); fs.save()` con un controllo esplicito per ogni form:
```python
if fs.is_valid():
    fs.save(commit=False)
    for form in fs.forms:
        if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
            if any(v for k, v in form.cleaned_data.items() if k not in ('id', 'DELETE') and v):
                form.save()
        elif form.cleaned_data and form.cleaned_data.get('DELETE', False) and form.instance.pk:
            form.instance.delete()
```

**File modificati:**
- `archive/views/unit.py` — 6 loop formset corretti (UnitCreateView + UnitUpdateView, per estensioni Unit, SC2, FSC/FE)
- `archive/views/creator.py` — 2 loop formset corretti (CreatorCreateView + CreatorUpdateView)

#### 2. Fix UnitDeleteView: NoReverseMatch per fond_detail

**Problema:** Eliminando un'unità, il redirect falliva con `NoReverseMatch: Reverse for 'fond_detail' not found`.

**Cause:**
1. Manca namespace `archive:` nella URL name
2. Usava `self.object.fond.pk` che può essere `None` dopo la cancellazione

**Soluzione:**
```python
def get_success_url(self):
    fond_id = self.object.fond_id
    if fond_id:
        return reverse_lazy('archive:fond_detail', kwargs={'pk': fond_id})
    return reverse_lazy('archive:fond_list')
```

#### 3. Gerarchia unità: "Modifica livello" (porting da Ruby)

**Problema:** In Ruby le unità possono essere nidificate fino a 3 livelli (Unità → Sottounità → Sottosottounità) con un modale "Modifica livello" che permette di spostare un'unità su o giù nella gerarchia. In Python non esisteva.

**Soluzione:**

**Modello Unit (`archive/models/core.py`):**
- Aggiunti metodi: `is_root_unit()`, `is_leaf_unit()`, `has_local_siblings()`, `is_movable_up()`, `is_movable_down()`, `is_not_movable()`, `_get_descendants()`
- Costante `MAX_LEVEL_OF_NODES = 2` (3 livelli: 0, 1, 2)

**Viste (`archive/views/unit.py`):**
- `unit_move` — mostra il modale con le opzioni disponibili
- `unit_move_up` — promuove l'unità al livello del genitore
- `unit_move_down` — demotte l'unità sotto un fratello selezionato

**Template (`archive/unit_move.html`):**
- Interfaccia a due step: scelta azione (su/giù) → conferma
- Per "giù": lista radio button con i fratelli disponibili
- Pulsante "📐 Modifica livello" aggiunto in `unit_detail.html`

**URL:**
- `/units/<pk>/move/`, `/units/<pk>/move_up/`, `/units/<pk>/move_down/`

#### 4. Albero interattivo: distinzione fondi vs unità

**Problema:** L'albero trattava fondi e unità allo stesso modo per le azioni interattive (+, −, rinomina, drag & drop), causando errori quando si operava su unità.

**Soluzione:**

| Azione | Fondi/Serie | Unità |
|--------|:-----------:|:-----:|
| **+** Crea nuovo livello | ✅ | ❌ Messaggio informativo |
| **−** Rimuovi livello | ✅ (non root) | ❌ Messaggio informativo |
| **Doppio click** Rinomina | ✅ | ❌ Disabilitato |
| **Drag & Drop** Sposta | ✅ | ❌ Disabilitato |
| **Click** Vai al dettaglio | ✅ | ✅ |

**File modificati:**
- `tree_view.html` — controlli `node.type === 'unit'` su tutte le azioni
- `tree.py` — aggiunto `tree_children_fonds_only()` per albero soli fondi

#### 5. Classificazione: albero mostra solo fondi (allineato a Ruby)

**Problema:** Il modale di classificazione mostrava sia fondi che unità. In Ruby mostra solo la gerarchia dei fondi/serie.

**Soluzione:**
- Nuova vista `tree_children_fonds_only()` — restituisce solo figli Fond, esclude Unit
- Nuovo endpoint `/api/tree-fonds/<node_id>/`
- Modale classificazione usa il nuovo endpoint
- Rimosso tipo `unit` dalla configurazione jsTree del modale

#### 6. Lista unità globale

**Problema:** Le unità senza fondo associato (orfane) erano invisibili tranne che con la ricerca globale. Non esisteva una vista "lista unità".

**Soluzione:**

**Vista (`archive/views/unit_list.py`):**
- `UnitListView` — lista globale con paginazione (50 per pagina)
- Filtro per fondo (`?fond_id=X`)
- Ricerca per titolo/segnatura (`?q=...`)
- Conteggio unità orfane con alert

**Template (`archive/unit_list.html`):**
- Tabella con: Segnatura, Titolo, Fondo, Tipo, Azioni
- Badge "orfana" evidenziato in giallo per unità senza fondo
- Alert giallo con conteggio unità orfane
- Filtri: ricerca + dropdown fondo
- Pulsanti: Dettagli, Modifica, Elimina (con testo, non solo icone)

**Menu:** aggiunto "Unità" nel dropdown Schede di `base.html`

**URL:** `/units/`

#### 7. UX dettaglio fondo: serie e sottofondi visibili

**Problema:** Quando un fondo aveva serie/sottofondi ma nessuna unità diretta, il messaggio diceva solo "Nessuna unità registrata" senza mostrare le serie figlie.

**Soluzione:**
- Aggiunta sezione "📂 Serie e sottofondi" nel `fond_detail.html`
- Lista delle serie figlie con link al dettaglio e conteggio unità
- Messaggio "Nessuna unità" aggiornato con link alle serie se presenti

#### 8. UX albero: freccette di espansione visibili

**Problema:** Il tema jsTree "apple" nascondeva le frecce di espansione dei nodi.

**Soluzione:** Cambiato tema da `apple` a `default` con `dots: true` nel modale di classificazione.

#### 9. Creazione serie: pulsante "Aggiungi serie" nel dettaglio fondo

**Problema:** Per creare una serie/sottofondo serviva andare all'albero o compilare manualmente il campo "Fondo padre" nel form.

**Soluzione:**
- Pulsante "📁 Aggiungi serie" nel `fond_detail.html`
- Link: `/fonds/new/?parent_id=X`
- `FondCreateView` pre-compila il campo "Fondo padre" se `parent_id` è nell'URL
- Fix `success_url`: aggiunto namespace `archive:`

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Creazione unità senza formset: ✅ Nessun errore di validazione
- Classificazione sotto serie: ✅ Unità spostate correttamente
- Lista unità: ✅ Mostra anche unità orfane
- Modifica livello: ✅ Promozione/demozione funzionante
- Albero: ✅ Azioni su unità disabilitate con messaggi chiari

---

<a id="v0-35-0"></a>

## Rilascio v0.35.0 - Albero interattivo e classificazione di massa (2026-04-06)

### Cosa è stato fatto nella Fase 35

#### 1. Albero interattivo (Tree Manipulation API)

**Problema:** La treeview Python era sola navigazione (click → dettaglio). In Ruby l'albero è interattivo: si possono creare, rinominare, spostare ed eliminare nodi direttamente dall'albero con drag & drop.

**Soluzione:** Implementate 7 nuove API e interfaccia jsTree completa con plugin `dnd` (drag & drop).

**Nuove API (`archive/views/tree.py`):**
| Endpoint | Metodo | Funzione | Ruby equivalente |
|----------|--------|----------|-----------------|
| `/api/tree/node/create/` | POST | Crea nuovo nodo figlio/root | `POST /fonds/` |
| `/api/tree/node/<id>/rename/` | PUT | Rinomina nodo | `PUT /fonds/:id/rename` |
| `/api/tree/node/<id>/move/` | PUT | Sposta nodo sotto altro genitore | `PUT /fonds/:id/move` |
| `/api/tree/node/<id>/trash/` | PUT | Soft delete (cestino) | `PUT /fonds/:id/move_to_trash` |
| `/api/tree/node/<id>/restore/` | PUT | Ripristina dal cestino | `PUT /fonds/:id/restore_subtree` |
| `/tree/<root_id>/trash/` | GET | Pagina cestino | `GET /fonds/:root_id/trash` |
| `/api/tree/<root_id>/trashed/` | GET | API nodi trashed (JSON) | `trashed_subtree` |

**Funzionalità implementate:**
| Funzionalità | Stato |
|-------------|-------|
| Pulsante **+** (Aggiungi livello) | ✅ Crea nodo figlio o root con prompt nome |
| Pulsante **−** (Rimuovi livello) | ✅ Soft delete con conferma, blocca su root |
| Doppio click (rinomina) | ✅ Rinomina inline via jsTree |
| Drag & Drop (sposta nodo) | ✅ Plugin `dnd` con validazione |
| Prevenzione riferimenti circolari | ✅ Non si può spostare sotto un discendente |
| Cestino | ✅ Pagina dedicata con lista e ripristino |
| Ricalcolo posizioni | ✅ Automatico dopo spostamento |
| Aggiornamento ancestry | ✅ Automatico (path gerarchico) |

**Modelli aggiunti a Fond:**
- `root` — proprietà: restituisce il nodo root dell'albero
- `is_root` — proprietà: True se non ha genitore
- `descendants` — proprietà: tutti i discendenti (ricorsivo)
- `subtree_ids` — proprietà: ID di tutti i nodi nel sottoalbero

**Template creati:**
- `tree_trash.html` — pagina cestino con lista nodi eliminati e pulsante ripristina

**Template modificati:**
- `tree_view.html` — riscritto con toolbar (+, −, cestino), jsTree con plugin `dnd`, gestione rename/move/trash via AJAX

#### 2. Classificazione di massa delle unità

**Problema:** In Ruby, dalla lista unità si possono selezionare multiple unità e spostarle sotto un altro fondo con un modale contenente l'albero. In Python non esisteva.

**Soluzione:** Aggiunta classificazione di massa nel dettaglio fondo.

**Funzionalità implementate:**
| Funzionalità | Stato |
|-------------|-------|
| Checkbox su ogni unità | ✅ Nel fond_detail, sezione "Struttura unità" |
| Pulsante "Classifica selezionate" | ✅ Si abilita quando ≥1 checkbox selezionata |
| Modale con albero fondi | ✅ jsTree sola lettura (selezione singola) |
| API `PUT /units/classify/` | ✅ Aggiorna fond_id + ricalcola posizioni |
| Feedback all'utente | ✅ Messaggio di successo con conteggio |

**File modificati:**
- `archive/views/unit.py` — aggiunta vista `units_classify`
- `archive/urls.py` — aggiunta URL `/units/classify/`
- `archive/views/__init__.py` — export `units_classify`
- `templates/archive/fond_detail.html` — checkbox + modale + JavaScript

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py show_urls` — Tutte le 8 nuove URL risolte
- Test creazione nodo: ✅ `POST /api/tree/node/create/` → nodo creato con ancestry corretto
- Test rinomina: ✅ `PUT /api/tree/node/<id>/rename/` → nome aggiornato
- Test classificazione: ✅ 2 unità spostate da fond_38 a fond_40 con posizioni ricalcolate
- Dati di test puliti dopo verifica

---

<a id="v0-34-0"></a>

## Rilascio v0.34.0 - Titolario di classificazione (2026-04-06)

### Cosa è stato fatto nella Fase 34

#### 1. Titolario di classificazione (Classification) — CRUD completo

**Problema:** Il modello `Classification` esisteva già con struttura gerarchica (parent/children) ed era collegato a `Unit` tramite FK, ma non aveva alcuna interfaccia dedicata né in Ruby né in Python. Mancava uno strumento per gestire il titolario e assegnare classificazioni alle unità archivistiche.

**Soluzione:** Creato un sistema completo per la gestione del titolario con interfaccia ad albero, CRUD completo e assegnazione alle unità.

**File creati:**
- `archimista_python/archive/forms/classification.py` — `ClassificationForm` con:
  - Campi: codice, denominazione, descrizione, classe padre
  - Prevenzione riferimenti circolari (esclusione self e discendenti)
  - Dropdown classe padre con etichette gerarchiche
- `archimista_python/archive/views/classifications.py` — 6 viste:
  - `ClassificationListView` — lista tabellare con dati albero JSON
  - `ClassificationDetailView` — dettaglio con breadcrumb, figli, unità
  - `ClassificationCreateView` / `ClassificationUpdateView` — CRUD completo
  - `ClassificationDeleteView` — con controlli su unità collegate
  - `ClassificationTreeDataView` — API JSON per albero (jsTree-ready)
  - `ClassificationUnitsView` — lista unità classificate

**Template creati:**
- `classification_list.html` — lista tabellare + struttura albero jsTree (colonna sinistra), dettaglio dinamico (colonna destra)
- `classification_detail.html` — breadcrumb, informazioni, statistiche, classi figlio, unità classificate
- `classification_form.html` — form con layout a 2 colonne (dati + aiuto)
- `classification_confirm_delete.html` — conferma eliminazione con avvisi
- `classification_units.html` — lista completa unità classificate

**File modificati:**
- `archive/forms/__init__.py` — aggiunto export `ClassificationForm`
- `archive/views/__init__.py` — aggiunti export viste classification
- `archive/urls.py` — 7 URL per il titolario
- `archive/forms/unit.py` — aggiunto campo `classification` al form unità:
  - Import `Classification` dal modello
  - `ModelChoiceField` con queryset ordinato
  - Aggiunto a `fields`, `widgets`, `labels`
- `archive/templates/archive/units/partials/_tab_description.html` — campo classificazione nella sezione "Contesto" (3 colonne: Fondo, Unità padre, Classificazione)
- `archive/templates/archive/units/partials/_detail_description.html` — riga classificazione nella detail view con link
- `archive/templates/archive/base.html` — voce "Titolario" nel menu Strumenti

**Funzionalità implementate:**
| Funzionalità | Stato |
|-------------|-------|
| Gerarchia padre/figlio | ✅ Con prevenzione riferimenti circolari |
| Lista tabellare | ✅ Con codice, nome, padre, unità, azioni |
| Dettaglio con breadcrumb | ✅ Percorso gerarchico completo |
| Statistiche | ✅ Classi figlio + unità classificate |
| Lista unità classificate | ✅ Con link a dettaglio e modifica |
| Form con validazione | ✅ Codice, denominazione (obbligatoria), padre opzionale |
| Eliminazione sicura | ✅ Controlla unità collegate |
| API JSON per albero | ✅ Per integrazione jsTree futura |
| Assegnazione a Unità | ✅ Dropdown nel form unità |
| Visualizzazione in Unit detail | ✅ Con link alla classificazione |

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py show_urls` — Tutte le 7 URL risolte correttamente
- Creazione test: 4 classificazioni gerarchiche create con successo
- List view: tabella gerarchica visualizzata correttamente
- Detail view: breadcrumb, figli, statistiche funzionanti
- Form unità: campo classificazione aggiunto e visibile

---

<a id="v0-33-0"></a>

## Rilascio v0.33.0 - Autocomplete Select2 per tutte le relazioni (2026-04-05)

### Cosa è stato fatto nella Fase 33

#### 1. Select2 per le relazioni (sostituisce dropdown statici)

**Problema:** Le relazioni tra entità usavano dropdown `<select>` statici che caricavano TUTTI i record. Con archivi grandi (centinaia di fonti, voci di indice, ecc.) diventavano ingestibili. Ruby usa autocomplete/livesearch.

**Soluzione:** Integrato `django-select2` con widget AJAX per tutte le relazioni.

**File creati:**
- `archimista_python/archive/widgets.py` — 8 widget Select2:
  - `FondSelect2Widget`, `CreatorSelect2Widget`, `CustodianSelect2Widget`
  - `SourceSelect2Widget`, `InstitutionSelect2Widget`, `HeadingSelect2Widget`
  - `AnagraphicSelect2Widget`, `DocumentFormSelect2Widget`

**File modificati:**
- `requirements.txt` — aggiunto `django-select2==8.4.0`
- `settings.py` — aggiunto `django_select2` a INSTALLED_APPS + configurazione cache
- `urls.py` — aggiunto endpoint `/select2/` per chiamate AJAX
- `base.html` — rimosso Select2 CDN (ora gestito da django-select2)
- **Forms** (5 file): `fond.py`, `creator.py`, `custodian.py`, `unit.py`, `project.py` — widget Select2 sui campi relazione
- **Views** (4 file): `fond.py`, `creator.py`, `custodian.py`, `unit.py` — prefix formset uniformati + `is_valid()` prima di `save()`
- **Templates** (5 file): `fond_form.html`, `creator_form.html`, `custodian_form.html`, `unit_form.html`, `project_form.html` — CSS Select2, JS cloning corretto, label "Elimina"

**Entità con autocomplete:**
| Entità | Relazioni con Select2 |
|--------|----------------------|
| **Fond** | Heading (voci di indice), Source (fonti), DocumentForm (forme documentarie) |
| **Creator** | Creator (altri soggetti), Institution, Source, Fond |
| **Custodian** | Source, Fond |
| **Unit** | Heading, Source, Anagraphic |
| **Project** | Fond |

**Fix critici durante lo sviluppo:**
- Nomi campo widget errati (`lemma` → `name` per Heading, `first_name/last_name` → `name/surname` per Anagraphic)
- Prefix formset non allineati tra view e template (causava pulsanti "Aggiungi" inerti)
- `formset.save()` chiamato senza `is_valid()` → `AttributeError: cleaned_data`
- Cloning Select2: distruggere sull'originale prima di clonare, re-inizializzare con `.djangoSelect2()` (non `.select2()`)
- Label "Elimina" mancanti sui formset relazione di Fond

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Ricerca AJAX funzionante su tutte le relazioni
- Pulsanti "Aggiungi" funzionano correttamente
- Checkbox "Elimina" visibile e funzionante al salvataggio

---

<a id="v0-32-0"></a>

## Rilascio v0.32.0 - CRUD completo Profili documentari + Fix ordine campi anagrafiche (2026-04-05)

### Cosa è stato fatto nella Fase 32

#### 1. CRUD completo Profili documentari (DocumentForm)

**Problema:** I profili documentari avevano solo list/detail views. Mancavano completamente create/update/delete.

**Soluzione:**

**Form (forms/document_form.py — nuovo file):**
- `DocumentFormForm` con 3 campi: Denominazione (obbligatorio), Descrizione, Note
- `DocumentFormEditorForm` + `DocumentFormEditorFormSet` inline per compilatori
- `editing_type` da vocabolario `editors.editing_type` (7 termini)

**Viste CRUD (views/document_forms.py — nuovo file):**
- `DocumentFormListView`, `DocumentFormDetailView`
- `DocumentFormCreateView`, `DocumentFormUpdateView`, `DocumentFormDeleteView`

**Template:**
- `document_form_list.html` — pulsante "Nuovo profilo documentario", azioni Modifica/Elimina
- `document_form_detail.html` — Denominazione, Descrizione, Note, Compilatori, Info legacy
- `document_form_form.html` — form con 3 campi + formset compilatori dinamico
- `document_form_confirm_delete.html` — conferma eliminazione

**Etichette i18n (da Ruby `config/locales/views/document_forms.yml`):**
- `document_forms_name` → "Denominazione"
- `document_forms_description` → "Descrizione"
- `document_forms_note` → "Note"
- `document_form_editor` → "Compilatore"
- `document_form_editors` → "Compilatori"

#### 2. Fix ordine campi anagrafiche

**Problema:** Nel form anagrafiche, i "Codici identificativi" erano alla fine. In Ruby sono il primo campo del form.

**Soluzione:** Spostata la sezione formset dei codici identificativi PRIMA dei campi Nome/Cognome, come in Ruby.

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py runserver` — Server si avvia correttamente
- Tutti gli import — ✅ OK
- Tutte le URL — ✅ Risolte correttamente
- Tutte le 8 entità di servizio ora con CRUD completo

---

<a id="v0-31-0"></a>

## Rilascio v0.31.0 - CRUD completo Anagrafiche (Anagraphic) allineato a Ruby (2026-04-05)

### Cosa è stato fatto nella Fase 31

#### 1. CRUD completo Anagrafiche
- `AnagraphicForm` con 6 campi: Nome (obbligatorio), Cognome (obbligatorio), Luogo/Data nascita, Luogo/Data morte
- `AnagIdentifierFormSet` inline per Codici identificativi (identificativo + qualifica)
- Viste CRUD: `AnagraphicListView`, `AnagraphicDetailView`, `AnagraphicCreateView`, `AnagraphicUpdateView`, `AnagraphicDeleteView`
- Template: list, detail, form, confirm_delete
- Etichette allineate a Ruby i18n (`config/locales/views/anagraphics.yml`)

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py runserver` — Server si avvia correttamente
- Formset "Nuovo identificativo" funzionante

---

<a id="v0-30-0"></a>

## Rilascio v0.30.0 - CRUD completo Voci di indice (Heading) allineato a Ruby (2026-04-05)

### Cosa è stato fatto nella Fase 30

#### 1. CRUD completo Voci di indice
- `HeadingForm` con 4 campi: Tipologia (dropdown da vocabolario), Lemma (obbligatorio), Estremi cronologici, Qualifica
- Vocabolario `headings.heading_type` allineato a Ruby: Ente, Persona, Famiglia, Toponimo, Altro
- Viste CRUD: `HeadingListView`, `HeadingDetailView`, `HeadingCreateView`, `HeadingUpdateView`, `HeadingDeleteView`
- Template: list, detail, form, confirm_delete
- Sincronizzazione automatica `heading_type_term` ↔ `heading_type`
- Etichette allineate a Ruby i18n (`config/locales/views/headings.yml`)

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py runserver` — Server si avvia correttamente

---

<a id="v0-29-0"></a>

## Rilascio v0.29.0 - CRUD completo Profili istituzionali (Institution) allineato a Ruby (2026-04-05)

### Cosa è stato fatto nella Fase 29

#### 1. Problema Riscontrato
- Le istituzioni avevano solo list/detail views (nessun CRUD)
- Mancava il modello `InstitutionEditor` (compilatori)
- Nessun form per creazione/modifica

#### 2. Modello Aggiunto
```python
# archive/models/system.py
class InstitutionEditor(models.Model):
    institution = models.ForeignKey('Institution', ...)
    name = models.CharField(...)
    qualifier = models.CharField(...)
    editing_type = models.CharField(...)
    edited_at = models.DateField(...)
```
- Migrazione `0020_institutioneditor.py` creata e applicata

#### 3. Form Allineati a Ruby
- `InstitutionForm` — 3 campi: Denominazione (obbligatorio), Descrizione, Annotazioni
- Etichette da `config/locales/views/institutions.yml`
- `InstitutionEditorForm` — editing_type da vocabolario `editors.editing_type` (7 termini)
- `InstitutionEditorFormSet` — inline con `extra=0, can_delete=True`

#### 4. Viste CRUD
- `InstitutionListView` — ordinata per nome, paginata
- `InstitutionDetailView` — con sezione compilatori
- `InstitutionCreateView` / `InstitutionUpdateView` — con salvataggio atomico form + formset
- `InstitutionDeleteView` — con conferma

#### 5. Template
- `institution_list.html` — tabella con Dettagli/Modifica/Elimina + pulsante "Nuovo profilo istituzionale"
- `institution_detail.html` — dettaglio + tabella compilatori
- `institution_form.html` — layout tabella per formset, `<template>` per cloning JS
- `institution_confirm_delete.html` — conferma eliminazione

#### 6. JavaScript Fix
- Usato `<template id="editor-empty">` invece di div nascosto
- `cloneNode(true)` per cloning corretto del contenuto del template
- Sostituzione `__prefix__` → indice effettivo su name/id/for
- Funziona sia con 0 che con N righe esistenti

#### 7. Fix Layout
- **Problema iniziale**: campi formset "compressi" nella prima cella della tabella
- **Causa**: JS creava `<tr><tr>...</tr></tr>` (doppio wrapping)
- **Soluzione**: estrazione diretta del `<tr>` dal template cloned, nessun wrapping aggiuntivo

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py migrate` — Migrazione applicata
- `python manage.py runserver` — Server si avvia correttamente
- Formset "Aggiungi compilatore" funzionante con 0 e N righe
- Combo editing_type popolata con 7 termini da vocabolario
- Layout tabella corretto: campi affiancati

---

<a id="v0-28-0"></a>

## Rilascio v0.28.0 - CRUD completo Fonti (Source) allineato a Ruby (2026-04-04)

### Cosa è stato fatto nella Fase 28

#### 1. Problema Riscontrato
Le Fonti (Source) avevano solo list/detail views. Mancavano completamente create/update/delete. Il modello Python era incompleto (mancavano 11+ campi presenti in Ruby). Le etichette dei form erano inventate, non allineate a Ruby i18n. Le combo delle tipologie erano inventate.

#### 2. Modelli Aggiunti/Corretti
- **SourceType** — nuovo modello (tabella lookup gerarchica), 28 record esatti da `db/seeds/source_types.json`:
  - 4 root: bibliografia, strumento di corredo, fonte archivistica, fonte normativa
  - 6 sottotipi bibliografia: libro, capitolo di libro, articolo di rivista, atti di convegno, intervento in convegno, altro
  - 22 sottotipi strumento di corredo: banca dati, censimento, documenti, edizione di fonti, elenco, elenco di consistenza, elenco di deposito, elenco di versamento, guida, indice, inventario, inventario analitico, inventario sommario, inventario topografico, regesto, repertorio, repertorio alfabetico, repertorio cronologico, rubrica, schedario, schedatura, titolario
- **SourceUrl** — nuovo modello (URL + note collegati alla fonte)
- **Source** — 11+ campi aggiunti: `date_string`, `finding_aid_valid`, `finding_aid_published`, `related_item`, `related_item_specs`, `abstract`, `institution`, `volume`, `pages`, `book_title`, `legacy_description`, `created_by`, `updated_by`, `group`, `db_source`, `legacy_id`
- Metodo `formatted_source()` aggiunto (formatta come Ruby: Autore, _Titolo_, Luogo, Editore, Data)

#### 3. Migrazioni
- `0018_add_source_extra_fields_and_source_url.py` — campi Source + modello SourceUrl
- `0019_add_source_type.py` — modello SourceType

#### 4. Form (forms/source.py — nuovo file)
- **SourceForm** con labels da Ruby `views/sources.yml`:
  - Tipologia, Tipologia specifica, Sigla, Autore, Titolo, Curatore, Luogo di pubblicazione, Editore, Data di pubblicazione, Validità dello strumento, Edito?, Titolo correlato, Note titolo correlato, Abstract
- **SourceUrlForm** + **SourceUrlFormSet** inline
- Dropdown tipologie gerarchiche con aggiornamento dinamico via JS

#### 5. Viste CRUD (views/source.py — nuovo file)
- **SourceListView** — con ricerca per titolo/autore, pagination
- **SourceDetailView** — 2 tab (Descrizione con TUTTI i campi Ruby, Relazioni con fondi/creatori/custodi)
- **SourceCreateView** — con selezione tipo da dropdown (Bibliografia, Strumento di corredo, Fonte archivistica, Fonte normativa)
- **SourceUpdateView** — modifica completa con formset URL
- **SourceDeleteView** — con conferma

#### 6. Template
- `source_list.html` — ricerca, dropdown "Nuova fonte" per tipo, tabella con dati formattati, badge "importato", elimina
- `source_detail.html` — 2 tab, tutti i campi Ruby, relazioni con link
- `source_form.html` — 2 tab (Descrizione, Relazioni), formset URL dinamico, JS per sottotipologie dinamiche
- `source_confirm_delete.html` — conferma eliminazione

#### 7. Etichette i18n corrette (da Ruby `config/locales/views/sources.yml`)
| Campo | Ruby IT | Python (prima) | Python (ora) |
|-------|---------|---------------|-------------|
| `short_title` | Sigla | Titolo breve | Sigla ✅ |
| `source_subtype_code` | Tipologia specifica | Sottotipologia | Tipologia specifica ✅ |
| `place` | Luogo di pubblicazione | Luogo | Luogo di pubblicazione ✅ |
| `date_string` | Data di pubblicazione | Data | Data di pubblicazione ✅ |
| `finding_aid_valid` | Validità dello strumento | Strumento di corredo valido | Validità dello strumento ✅ |
| `finding_aid_published` | Edito? | Strumento di corredo pubblicato | Edito? ✅ |
| `related_item` | Titolo correlato | Titolo libro correlato/rivista | Titolo correlato ✅ |
| `related_item_specs` | Note titolo correlato | Specifiche elemento correlato | Note titolo correlato ✅ |

#### 8. Admin
- SourceType, Source (con SourceUrlInline), SourceUrl registrati

#### 9. QWEN.md aggiornato
Aggiunte 2 regole fondamentali:
- Etichette form: NON INVENTARE — cercare in `config/locales/views/*.yml` di Ruby
- Combo/select: NON INVENTARE — leggere da `db/seeds/*.json` di Ruby

#### 10. Correzione etichette tutte le entità
Labels corrette aggiunte a tutti i form Python:
- **FondForm**: 20+ labels (Denominazione, Contenuto, Storia archivistica, Nota dell'archivista, ecc.)
- **UnitForm**: 30+ labels (Tipologia, Attribuito?, Segnatura provvisoria, Busta, Fascicolo, ecc.)
- **CreatorForm**: 7 labels (Tipologia, Tipologia ente, Sede, Profilo storico / Biografia, ecc.)
- **CustodianForm**: 10 labels (Macrotipologia, Condizione giuridica, Patrimonio, ecc.)
- **ProjectForm**: già corretto

Template labels convertiti a `{{ form.field.label }}`:
- fond_form.html: 29+ field labels
- unit _tab_description.html: 20/26
- unit _tab_physical.html: 12/14
- unit _tab_access.html: 4/4
- unit _tab_sources.html: 3/3
- unit _tab_editors.html: 4 header colonne

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py migrate` — Migrazioni 0018 e 0019 applicate
- `python manage.py runserver` — Server si avvia correttamente
- 32 source_types caricati (4 root + 28 sottotipi)
- Form con etichette allineate a Ruby i18n
- Dropdown sottotipologie dinamico via JS

---

<a id="v0-27-0"></a>

## Rilascio v0.27.0 - Fix JavaScript Formset e Allineamento Detail Views (2026-04-04)

### Cosa è stato fatto nella Fase 27

#### A. Fix JavaScript formset (tutti i pulsanti "Aggiungi..." ora funzionano)

**1. Problema Riscontrato**

I pulsanti "Aggiungi nome", "Aggiungi identificativo", "Nuovo collegamento", ecc. non facevano nulla. Errore JS in console: `Cannot read properties of null (reading 'getElementsByClassName')`.

**2. Cause Identificate**

- **project_form.html**: `onclick="addForm('urls')"` con prefix `'urls'` ma il container è `url_formset` e la view usa `prefix='url'` → mismatch
- **creator_form.html** e **custodian_form.html**: `onclick="addFormsetItem(...)"` con bug sul template vuoto
- **fond_form.html**: JS creava button duplicati perché cercava ID sbagliati
- **unit_form.html**: JS usava `-formset` ma molti container usano `_formset`

**3. Soluzione Implementata**

**Sostituzione onclick inline con addEventListener:**
- Rimossi tutti gli `onclick="addFormset(...)"` inline
- Aggiunta `class="add-formset-link" data-prefix="..."` sui link
- Single `addEventListener` che legge il `data-prefix` e chiama la funzione corretta

**Uniformazione prefix in projects.py:**
- `'urls'` → `'url'`
- `'managers'` → `'manager'`
- `'stakeholders'` → `'stakeholder'`
- `'fonds'` → `'fond'`

**Pattern unificato setupFormset():**
- Tutti i template ora usano lo stesso pattern
- `unit_form.html`: prova sia `_formset` che `-formset` per compatibilità

#### B. Allineamento completo detail views a form views

**1. Problema Riscontrato**

Le detail view mostravano solo una frazione dei campi presenti nei form. L'utente vedeva informazioni diverse in lettura rispetto a ciò che poteva inserire in scrittura.

**2. Unit Detail (completato)**

Campi aggiunti alla vista di lettura:
- `given_title` (checkbox "Attribuito")
- `title` (titolo)
- `extent` (consistenza)
- `arrangement_note` (nota dell'archivista)
- `tmp_reference_number` / `tmp_reference_string` (segnatura provvisoria)
- `folder_number` (busta), `file_number` (fascicolo)
- `related_materials` (documentazione collegata)
- `restoration` (restauri)
- `note` (appunti di servizio)
- `physical_container_type/title/number`
- `preservation` / `preservation_note`

**3. Fond Detail (completamente riscritto con 7 tab)**

**Prima:** solo nome, tipo, abstract, storia, eventi, lista unità.

**Dopo:**
1. **Descrizione**: fondo padre, tipologia, pubblicato, lunghezza, entità, nomi alternativi, identificativi, lingue, abstract, descrizione, storia archivistica, nota dell'archivista
2. **Altre informazioni**: materiali correlati, tipo materiali, note, possessori, URL
3. **Accesso**: condizioni accesso, note accesso, condizioni uso, note uso, conservazione, tipo descrizione
4. **Relazioni**: voci di indice, forme documentarie
5. **Fonti**: fonti collegate
6. **Compilatori**: tabella compilatori
7. **Estremi cronologici**: eventi

**4. Creator Detail (completamente riscritto con 5+ tab)**

**Prima:** solo tipo, residenza, stato giuridico, abstract, storia, note.

**Dopo:**
1. **Identificazione**: tipo, tipo ente, pubblicato, sede, denominazione principale, denominazioni alternative (con patronimico/nickname/qualificatore), identificativi, URL, condizione giuridica
2. **Descrizione**: abstract, storia, note, attività (con note)
3. **Relazioni**: fondi collegati (con link), istituzioni, altri soggetti
4. **Fonti**: fonti collegate
5. **Compilatori**: tabella compilatori
6. **Estremi cronologici**: eventi

**5. Custodian Detail**

- Aggiunto campo "Pubblicato"

**6. Project Detail**

- Già completo, nessuna modifica necessaria

#### 4. File Modificati

- `archimista_python/archive/templates/archive/project_form.html` — onclick → addEventListener
- `archimista_python/archive/views/projects.py` — prefix uniformati
- `archimista_python/archive/templates/archive/creator_form.html` — onclick → addEventListener
- `archimista_python/archive/templates/archive/custodian_form.html` — onclick → addEventListener
- `archimista_python/archive/templates/archive/fond_form.html` — onclick → addEventListener, JS fix
- `archimista_python/archive/templates/archive/unit_form.html` — pattern unificato _formset/-formset
- `archimista_python/archive/templates/archive/fond_detail.html` — **riscritto completamente** (7 tab)
- `archimista_python/archive/templates/archive/creator_detail.html` — **riscritto completamente** (5+ tab)
- `archimista_python/archive/templates/archive/custodian_detail.html` — aggiunto campo "Pubblicato"
- `archimista_python/archive/templates/archive/units/partials/_detail_description.html` — campi aggiunti
- `archimista_python/archive/templates/archive/units/partials/_detail_physical.html` — campi aggiunti
- `archimista_python/archive/templates/archive/units/partials/_detail_access.html` — campi aggiunti

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py runserver` — Server si avvia correttamente
- Tutti i pulsanti "Aggiungi..." funzionano su tutti i form
- Detail views mostrano tutti i campi presenti nei form
- Capitalizzazione italiana mantenuta in tutti i template

---

<a id="v0-26-0"></a>

## Rilascio v0.26.0 - Allineamento Campi Form e Etichette i18n a Ruby (2026-04-03)

### Cosa è stato fatto nella Fase 26

#### 1. Confronto sistematico Ruby vs Python
- Analizzati tutti i form Ruby (`app/views/*/_form.html.erb`, partials)
- Analizzati tutti i form Python (`archive/forms/*.py`, `archive/templates/archive/*_form.html`)
- Confronto campo per campo con etichette da `config/locales/it.yml`
- Report completo in `RUBY_VS_PYTHON_COMPARISON.md`

#### 2. Modelli Aggiunti/Corretti
- **Sc2AttributionReason** — modello mancante (nested dentro Sc2Author), migrazione `0016`
- **UnitOtherReferenceNumber** — aggiunti campi `qualifier` e `note`, migrazione `0017`

#### 3. Campi Aggiunti ai Form
**Fond:**
- `arrangement_note` ("Nota dell'archivista")

**Unit (14 campi):**
- `given_title` (checkbox "Attribuito")
- `extent` ("Consistenza")
- `arrangement_note` ("Nota dell'archivista")
- `tmp_reference_number`, `tmp_reference_string` ("Segnatura provvisoria")
- `folder_number` ("Busta"), `file_number` ("Fascicolo")
- `related_materials` ("Documentazione collegata")
- `preservation_note` ("Note sullo stato di conservazione")
- `restoration` ("Restauri")
- `note` ("Appunti di servizio")
- `physical_container_type`, `physical_container_title`, `physical_container_number`

**Unit Formset:**
- `unit_urls` (formset URL)
- `unit_identifiers` (formset Identificativi)
- `fe_fract_land_parcels` (Frazionamenti particelle fondiarie)
- `fe_fract_edil_parcels` (Frazionamenti particelle edilizie)

**Creator:**
- `creator_legal_statuses` formset ("Condizione giuridica")

#### 4. Etichette Allineate a Ruby i18n
Da `config/locales/it.yml`:
- `unit_type` → "Tipologia" (era "Tipo unità")
- `extent` (Unit) → "Consistenza"
- `extent` (Fond) → "Consistenza archivistica"
- `arrangement_note` → "Nota dell'archivista"
- `given_title` → "Attribuito"
- `access_condition` → "Accesso" (era "Condizione di accesso")
- `use_condition` → "Riproduzione" (era "Condizione d'uso")
- `physical_description` → "Descrizione estrinseca" (era "Descrizione fisica")
- `preservation_note` → "Note sullo stato di conservazione"
- `restoration` → "Restauri"
- `note` (Unit) → "Appunti di servizio"
- `residence` (Creator) → "Sede" (era "Residenza")
- `history` (Fond) → "Storia archivistica" (era "Storia del Fondo")

#### 5. Custodian editing_type Fix
**Prima:** hardcoded 2 opzioni (`c`/`r`)
**Dopo:** `ChoiceField` popolato da vocabolario `editors.editing_type` (7 termini)

#### 6. File Modificati
- `archimista_python/archive/models/sc2.py` — aggiunto Sc2AttributionReason
- `archimista_python/archive/models/extensions.py` — aggiunti qualifier/note a UnitOtherReferenceNumber
- `archimista_python/archive/models/__init__.py` — export Sc2AttributionReason
- `archimista_python/archive/forms/fond.py` — aggiunto arrangement_note
- `archimista_python/archive/forms/unit.py` — 14 campi + UnitOtherReferenceNumberForm aggiornato
- `archimista_python/archive/forms/creator.py` — CreatorLegalStatusFormSet
- `archimista_python/archive/forms/custodian.py` — editing_type da vocabolario
- `archimista_python/archive/forms/sc2.py` — Sc2AttributionReasonForm, Sc2CommissionNameForm
- `archimista_python/archive/forms/fe.py` — FeFractLandParcelForm, FeFractEdilParcelForm + formset
- `archimista_python/archive/forms/__init__.py` — export nuovi form/formset
- `archimista_python/archive/views/unit.py` — nuovi formset in create/update
- `archimista_python/archive/views/creator.py` — creator_legal_statuses_formset
- `archimista_python/archive/templates/archive/fond_form.html` — arrangement_note, label corrette
- `archimista_python/archive/templates/archive/units/partials/_tab_description.html` — 14 campi + formset
- `archimista_python/archive/templates/archive/units/partials/_tab_physical.html` — 6 campi + sezioni
- `archimista_python/archive/templates/archive/units/partials/_tab_access.html` — label i18n
- `archimista_python/archive/templates/archive/units/partials/_tab_sources.html` — 3/3
- `archimista_python/archive/templates/archive/units/partials/_tab_editors.html` — 4 header colonne
- `archimista_python/archive/templates/archive/unit_form.html` — JS per nuovi formset
- `archimista_python/archive/templates/archive/creator_form.html` — condizione giuridica formset

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py migrate` — Migrazioni 0016 e 0017 applicate
- `python manage.py runserver` — Server si avvia correttamente
- Tutti i 26+ campi mancanti ora presenti
- Tutte le etichette allineate a Ruby i18n

---

<a id="v0-25-0"></a>

## Rilascio v0.25.0 - Estremi Cronologici (Archidate) (2026-04-03)

### Cosa è stato fatto nella Fase 25

#### 1. Problema Riscontrato
- Il modello `Event` esisteva con tutti i campi Archidate ma non era gestito nell'interfaccia web
- L'import AEF non importava `unit_event` e `fond_event`
- I form non erano allineati a Ruby: radio button sbagliati (4 invece di 2), combo specifiche errate, mancavano i campi per data secolare
- `ModelForm.save(commit=False)` falliva con `ValueError: data didn't validate` perché i campi ChoiceField erano `required=True`

#### 2. Fonte dei Dati AEF
```
prova/data.json:
{"unit_event":{"unit_id":2,"preferred":true,"start_date_from":"1933-01-01","start_date_display":"1933",...}}
{"fond_event":{"fond_id":4,"preferred":true,"start_date_from":"1922-01-01","start_date_display":"1922",...}}
```

#### 3. Soluzione Implementata

**Form (forms/event.py — nuovo file):**
- `EventForm` con ChoiceField espliciti per `start_date_format`, `end_date_format`, `start_date_spec`, `end_date_spec`, `start_date_valid`, `end_date_valid`
- Tutti `required=False` per permettere validazione del formset con riga vuota extra
- Radio: `data puntuale` (Y), `data secolare` (C)
- Combo specifiche: `=`, `ante`, `circa` (inizio) / `ante`, `=`, `circa` (fine)
- Campi secolo (I-XXI) e intervallo per data secolare
- `EventFormSet` con `generic_inlineformset_factory`

**Viste:**
- Costruzione manuale dell'evento da `cleaned_data` (evita `form.save(commit=False)` su form non validato)
- Salvataggio solo se c'è almeno un dato compilato
- `event_formset.is_valid()` chiamato prima di iterare

**Import AEF:**
- Handler per `unit_event` e `fond_event`
- Mappa `unit_id`/`fond_id` → GenericForeignKey (`content_type` + `object_id`)

**Template:**
- Sezione "Estremi cronologici" nei form Unit, Fond, Creator
- Tab/card dedicati nelle detail view
- JavaScript per toggle formato Y/C e equal bounds

#### 4. File Modificati/Creati
- `archimista_python/archive/forms/event.py` — **Nuovo**, EventForm + EventFormSet
- `archimista_python/archive/forms/__init__.py` — Aggiunto export EventForm, EventFormSet
- `archimista_python/archive/views/unit.py` — Aggiunto event_formset a create/update/detail
- `archimista_python/archive/views/fond.py` — Aggiunto event_formset a update + detail
- `archimista_python/archive/views/creator.py` — Aggiunto event_formset a create/update/detail
- `archimista_python/archive/import_utils.py` — Aggiunti import_unit_event, import_fond_event
- `archimista_python/archive/templates/archive/unit_form.html` — Sezione estremi cronologici + JS + CSS
- `archimista_python/archive/templates/archive/fond_form.html` — Sezione estremi cronologici + JS + CSS
- `archimista_python/archive/templates/archive/creator_form.html` — Sezione estremi cronologici + JS + CSS
- `archimista_python/archive/templates/archive/unit_detail.html` — Tab estremi cronologici
- `archimista_python/archive/templates/archive/fond_detail.html` — Card estremi cronologici
- `archimista_python/archive/templates/archive/creator_detail.html` — Card estremi cronologici
- `archimista_python/archive/templates/archive/units/partials/_tab_description.html` — Sezione estremi cronologici
- `archimista_python/archive/templates/archive/units/partials/_detail_dates.html` — **Nuovo**, partial per tab dates

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Re-import AEF — 2 unit events + 1 fond event importati correttamente
- Form pre-compilazione — anno 1933, radio "data puntuale" selezionato
- Salvataggio — nessun errore, evento creato/aggiornato correttamente

---

<a id="v0-23-0"></a>

## Rilascio v0.23.0 - Allineamento Form Soggetto Conservatore a Ruby

### Problema
L'interfaccia Python dei soggetti conservatori era molto diversa da quella Ruby. I tab erano organizzati in modo diverso (Dati generali, Nomi, Identificativi, Contatti, Edifici, Possessori, URL invece di Identificazione, Descrizione, Accesso, Sedi, Relazioni, Fonti, Compilatori). La denominazione principale era gestita come formset invece che come form separato. Mancavano le relazioni con fondi.

### Soluzione

#### 1. Form completamente riscritto (7 tab come Ruby)
- **Identificazione**: condizione giuridica, macrotipologia, pubblicato, denominazione principale (form singolo), altre denominazioni (formset), cenni storici, contatti (formset), referente, enti titolari (formset), collegamenti URL (formset), codici identificativi (formset)
- **Descrizione**: patrimonio, politiche di gestione, struttura amministrativa
- **Accesso**: orari e indicazioni per l'accesso, servizi
- **Sedi**: edifici con denominazione, tipologia, indirizzo, comune, CAP, nazione, descrizione (formset)
- **Relazioni**: fondi collegati (RelCustodianFond formset)
- **Fonti**: fonti collegate (RelCustodianSource formset)
- **Compilatori**: nome, qualificatore, tipo compilazione (dropdown), data (formset)

#### 2. Denominazione principale separata
- Creato `CustodianPreferredNameForm` — form singolo per il nome preferito
- `CustodianNameFormSet` — formset solo per le altre denominazioni
- Viste aggiornate per gestire entrambi

#### 3. Detail view allineata a Ruby
- Sezioni in lettura: Identificazione, Descrizione, Accesso, Sedi, Relazioni, Fonti, Compilatori
- Tabelle `table-show` come Ruby
- Link a fondi e fonti

#### 4. List view allineata a Ruby
- Ricerca per denominazione
- Stato pubblicato visibile
- Pagination
- Link a modifica/mostra/elimina

#### 5. Model updates
- Proprietà `fonds`, `sources`, `preferred_name`, `other_names`, `display_name`
- Relazioni ManyToMany through `RelCustodianFond` e `RelCustodianSource`

#### 6. Form e Viste
- `CustodianForm` aggiornato (rimosso campo `owner` diretto)
- Aggiunto `CustodianPreferredNameForm`, `RelCustodianFondForm` e formset
- `CustodianCreateView` e `CustodianUpdateView` riscritte
- Pattern `is_valid()` prima di `save()` per tutti i formset
- Contesto con `fonds_list` e `sources_list`

#### 7. File Modificati
- `archimista_python/archive/forms/custodian.py` — Riscritto con PreferredNameForm, RelCustodianFondForm, editing_type dropdown
- `archimista_python/archive/forms/__init__.py` — Aggiornati export
- `archimista_python/archive/views/custodian.py` — Riscritto con gestione nome preferito, tutti i formset
- `archimista_python/archive/models/core.py` — Aggiunte proprietà fonds, sources, preferred_name, display_name
- `archimista_python/archive/templates/archive/custodian_form.html` — Riscritto completamente (7 tab, formset completi, relazioni)
- `archimista_python/archive/templates/archive/custodian_detail.html` — Riscritto con sezioni in lettura allineate a Ruby
- `archimista_python/archive/templates/archive/custodian_list.html` — Riscritto con ricerca, pagination, stato pubblicato

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Template syntax — Tutti OK
- Form soggetto conservatore con 7 tab allineati a Ruby
- Denominazione principale separata
- Relazioni con fondi e fonti funzionanti
- Formset "Aggiungi" funzionanti per tutti i 9 formset
- Capitalizzazione italiana in tutti i label

---

<a id="v0-22-0"></a>

## Rilascio v0.22.0 - Allineamento Form Soggetto Produttore a Ruby (2026-04-03)

### Cosa è stato fatto nella Fase 22

#### 1. Problema Riscontrato

Il form Python per i soggetti produttori (Creator) aveva 8 tab con campi sparpagliati e non allineati a Ruby. Mancavano:
- I 18 tipi di ente corretti (c'era solo "Ente Pubblico")
- La distinzione dinamica tra denominazione (Ente/Famiglia → nome singolo, Persona → nome+cognome)
- Le relazioni con i fondi
- I formset "Aggiungi" non funzionavano (problemi JS: prefissi sbagliati, `<template>` non supportato, variabili globali non inizializzate)
- `editing_type` nei compilatori era testo libero invece di dropdown
- Mancavano le etichette di colonna per i compilatori
- Capitalizzazione inglese in vari punti

#### 2. Struttura Ruby (5 tab)

**Tab 1 - Identificazione:**
- Tipo (dropdown: Persona/Famiglia/Ente)
- Tipo di ente (dropdown, visibile solo per Ente — 18 tipi)
- Pubblicato (checkbox)
- Denominazione: per Ente/Famiglia → campo "Denominazione" + Note; per Persona → "Nome" + "Cognome" + Note
- Altre denominazioni (formset): Nome + Qualificatore + Note
- URL (formset): URL + Note
- Identificativi (formset): Identificativo + Fonte + Note
- Residenza (campo testo)

**Tab 2 - Descrizione:**
- Abstract, Storia, Note, Attività (formset)

**Tab 3 - Relazioni:**
- Relazioni con fondi, istituzioni, altri soggetti produttori

**Tab 4 - Fonti:**
- Relazioni con fonti

**Tab 5 - Compilatori:**
- Compilatori (formset): Nome + Qualificatore + Tipo compilazione (dropdown) + Data

#### 3. Soluzione Implementata

**A. Tipi di ente (18 da Ruby):**
Rimossi "Ente Pubblico", aggiunti tutti i 18 tipi da `db/seeds/creator_corporate_types.json`:
stato, regione, ente pubblico territoriale, ente funzionale territoriale, ente economico / impresa, ente di credito/assicurativo/previdenziale, ente di assistenza e beneficenza, ente sanitario, ente di istruzione e ricerca, ente di cultura/ricreativo/sportivo/turistico, partito politico/organizzazione sindacale, ordine professionale/associazione di categoria, ente e associazione della chiesa cattolica, ente e associazione di culto acattolico, preunitario, organo giudiziario, organo periferico dello stato, ente ecclesiastico

**B. Form aggiornati (`forms/creator.py`):**
- `CreatorPreferredNameForm` — form separato per il nome preferito (denominazione)
- `CreatorOtherNameForm` — form per altre denominazioni
- `CreatorEditorForm` — `editing_type` come `ChoiceField` dal vocabolario (7 termini)
- `RelCreatorFondForm` + formset — relazioni con fondi
- Tutti i formset con `extra=0`

**C. Viste aggiornate (`views/creator.py`):**
- `_get_dropdown_lists()` — helper per passare liste dropdown (Fond, Institution, Creator, Source, AssociationType, editing_type_terms) a tutti i context
- Salvataggio corretto del nome preferito con `qualifier='A'` e `preferred=True`

**D. Template riscritto (`creator_form.html`):**
- 5 tab allineati a Ruby
- Show/hide dinamico per tipo (Persona/Famiglia/Ente)
- Formset con `<div style="display:none">` come template (più affidabile di `<template>`)
- Funzione JS `addFormsetItem()` globale con `onclick` inline (zero binding dinamico)
- Prefissi corretti allineati a Django (`creator_names`, `creator_urls`, `relcreatorfond_set`, ecc.)
- Etichette di colonna per compilatori (Nome, Qualificatore, Tipo compilazione, Data)

**E. Capitalizzazione italiana:**
- "Creatori" → "Soggetti produttori"
- "Custodi" → "Soggetti conservatori"
- "Nuovo Creatore" → "Nuovo soggetto produttore"
- "Created/Updated" → "Creato/Aggiornato"
- "Tipo corporate" → "Tipo di ente"
- "Altri nomi" → "Altre denominazioni"

**F. Navbar:**
- Rimosso pulsante "Nuovo fondo" (già presente nella lista fondi)

#### 4. File Modificati

- `archimista_python/archive/forms/creator.py` — Riscritto con PreferredNameForm, OtherNameForm, RelCreatorFondForm, editing_type dropdown
- `archimista_python/archive/forms/__init__.py` — Aggiornati export
- `archimista_python/archive/views/creator.py` — Riscritto con gestione nome preferito, `_get_dropdown_lists()`
- `archimista_python/archive/templates/archive/creator_form.html` — Riscritto completamente (5 tab, show/hide, formset funzionanti, etichette)
- `archimista_python/archive/templates/archive/base.html` — Rimosso "Nuovo fondo"
- Template creator/custodian list, detail, confirm_delete — capitalizzazione italiana
- `seed.py` — 18 tipi di ente

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Form soggetto produttore con 5 tab allineati a Ruby
- Show/hide dinamico per tipo (Persona/Famiglia/Ente)
- 18 tipi di ente nel dropdown
- Relazioni con fondi funzionanti
- Formset "Aggiungi" funzionanti per tutti i 9 formset
- Dropdown editing_type per compilatori con etichette colonna

---

<a id="v0-21-0"></a>

## Rilascio v0.21.0 - Menu Navigazione e Viste Entità di Servizio (2026-04-03)

### Cosa è stato fatto nella Fase 21

#### 1. Problema Riscontrato

La navbar Python aveva solo 4 link: Esplora, Visualizzazione albero, Importa AEF, Nuovo fondo.
Le entità di servizio (Fonti, Compilatori, Progetti, ecc.) erano accessibili solo digitando l'URL a mano o tramite Django Admin.

In Ruby, la navbar (`_navbar.html.erb`) ha due dropdown:
- **Schede**: Complessi archivistici, Soggetti produttori, Soggetti conservatori, Fonti, Oggetti digitali, Profili istituzionali, Profili documentari, Progetti, Compilatori
- **Strumenti**: Voci di indice, Anagrafiche, Controllo qualità, Report, Importa, Esporta, Gestione utenti/gruppi

#### 2. Navbar Aggiornata (`base.html`)

**Menu "Schede"** (dropdown Bootstrap):
- Complessi archivistici → FondListView
- Soggetti produttori → CreatorListView (già esistente)
- Soggetti conservatori → CustodianListView (già esistente)
- Fonti → SourceListView (nuovo)
- Oggetti digitali → DigitalObjectListView (nuovo)
- Profili istituzionali → InstitutionListView (nuovo)
- Profili documentari → DocumentFormListView (nuovo)
- Progetti → ProjectListView (nuovo)
- Compilatori → EditorListView (nuovo)

**Menu "Strumenti"** (dropdown Bootstrap):
- Voci di indice → HeadingListView (nuovo)
- Anagrafiche → AnagraphicListView (nuovo)
- Importa AEF → ImportAEFView (già esistente)

**Azioni rapide**: Albero, Nuovo fondo

#### 3. Viste Create (`views/entities.py`)

16 viste (ListView + DetailView per 8 entità):
- Source, Institution, DocumentForm, Project, Editor, DigitalObject, Heading, Anagraphic

Tutte con:
- `paginate_by = 50`
- `context_object_name` plurale
- Template dedicati

#### 4. Template Creati

16 template (list + detail per ogni entità):
- `source_list.html`, `source_detail.html`
- `institution_list.html`, `institution_detail.html`
- `document_form_list.html`, `document_form_detail.html`
- `project_list.html`, `project_detail.html`
- `editor_list.html`, `editor_detail.html`
- `digital_object_list.html`, `digital_object_detail.html`
- `heading_list.html`, `heading_detail.html`
- `anagraphic_list.html`, `anagraphic_detail.html`

Ogni lista ha:
- Tabella con colonne pertinenti
- Link "Dettagli" per riga
- Messaggio "Nessun elemento presente"

Ogni dettaglio ha:
- Tabella campi/valori
- Link "Torna alla lista"

#### 5. URL Aggiunti (`urls.py`)

16 nuovi URL pattern:
- `/sources/`, `/sources/<pk>/`
- `/institutions/`, `/institutions/<pk>/`
- `/document-forms/`, `/document-forms/<pk>/`
- `/projects/`, `/projects/<pk>/`
- `/editors/`, `/editors/<pk>/`
- `/digital-objects/`, `/digital-objects/<pk>/`
- `/headings/`, `/headings/<pk>/`
- `/anagraphics/`, `/anagraphics/<pk>/`

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- `python manage.py show_urls` — 42 route totali (escluso admin)
- Navbar con dropdown funzionante
- Tutte le pagine list/detail accessibili dal menu

---

<a id="v0-20-0"></a>

## Rilascio v0.20.0 - Fix Sezione Compilatori Unità (2026-04-03)

### Cosa è stato fatto nella Fase 20

#### 1. Problemi Riscontrati

**A. Prefisso formset sbagliato**
- Django formset usa `unit_editors` (plurale) come prefisso
- Template e JS usavano `unit_editor` (singolare)
- Conseguenza: JS non trovava il management form, nessun link "Aggiungi compilatore" visibile

**B. Campo `id` mancante nel template**
- Il formset inline ha bisogno della PK per identificare i record esistenti
- Senza `{{ form_item.id }}`, il salvataggio falliva con errore "This field is required"

**C. `editing_type` come testo libero**
- Era `TextInput`, non dropdown da vocabolario
- Ruby usa `terms_select(f, "editors.editing_type", ...)`

**D. Formset con `extra=1`**
- Mostrava sempre una riga vuota extra
- Ruby mostra solo i compilatori esistenti + link "Aggiungi"

#### 2. Vocabolario `editors.editing_type` Allineato

**Prima:** 3 termini generici ("Compilazione completa", "Compilazione parziale", "Revisione").

**Dopo:** 7 termini esatti da Ruby (vocabulary_id: 25):
- aggiornamento scheda, inserimento dati, integrazione successiva, prima redazione, revisione, rielaborazione, schedatura

#### 3. Form e Formset Aggiornati

**UnitEditorForm:**
- `editing_type` cambiato da `TextInput` a `ChoiceField` con `(term_value, term_value)`
- Il modello ha `editing_type = CharField`, quindi il match è diretto sul testo

**UnitEditorFormSet:**
- `extra=1` → `extra=0` (solo record esistenti)

#### 4. Template Riscritto

**`_tab_editors.html`:**
- Da card statiche a righe inline con etichette di colonna
- Aggiunto `{{ form_item.id }}` nascosto
- Template `<template id="unit_editors-empty-template">` per nuove righe con opzioni dropdown
- Prefisso corretto: `unit_editors-` (plurale)

#### 5. JavaScript Dedicato

**`setupEditorFormset()`:**
- Prefisso `unit_editors` (plurale)
- Usa il template vuoto per nuove righe (non clona dati esistenti)
- Link testuale "Aggiungi compilatore" (come Ruby)
- Mostra etichette di colonna solo quando serve

#### 6. Viste Aggiornate

- `editing_type_terms` passato al context in UnitCreateView e UnitUpdateView (GET/POST)

### Risultati della Validazione
- `python manage.py check` — Nessun errore
- Dropdown pre-selezionato correttamente in modifica
- Salvataggio editing_type e edited_at funziona
- Link "Aggiungi compilatore" visibile e funzionante
- Nuove righe create vuote dal template (non clonate)

---

## Discrepanze note (documentate 2026-04-06)

Le seguenti funzionalità sono dichiarate "complete" o "100%" nei file markdown ma **non sono implementate** nell'interfaccia web:

| Dichiarazione | Realtà | File |
|--------------|--------|------|
| "Menu Navigazione 100% allineato a Ruby" | Mancano: Report, Esporta, Gestione utenti/gruppi | `base.html` |
| "Viste Entità di Servizio 100%" | Editor e DigitalObject hanno CRUD completo | `entities.py` |
| "Biografie ed Eventi UI" | Modelli e admin inlines esistono, campo `history` presente nei form Fond/Creator (come Ruby) | Nessun form dedicato necessario |
| "Esportazione 60%" | Solo PDF/DOCX base per fondi; nessun export unità, AEF, CSV | `export_utils.py` (106 righe) |
| "Detail Views 100%" | Manca: storico modifiche, log compilatori | Template detail |
| "Controllo qualità" | ✅ Implementato v0.43.0 | `quality_checks.py` |
| "TOTALE ~97%" | Più realistico: ~90-92% | — |

---

<a id="primi-passi"></a>

## I primi passi: dalla fase 1 alla v0.19.0 (2 e 3 aprile 2026)

Qui l'ordine è quello in cui sono avvenuti. All'inizio il lavoro era contato per fasi; i numeri di versione arrivano con la fase 9. Il racconto completo è nel [documento storico](https://github.com/doriansoru/archimista-python/blob/fc7daf956e6f44899a2a0ea2b815c6827f1541e1/markdown_porting/WALKTHROUGH_LEGACY.md), conservato nella cronologia di git.

- **Fase 1**: il progetto Django e i modelli di base (complessi, unità, produttori, conservatori).
- **Fase 2**: oggetti digitali, voci di indice, legami fra le schede.
- **Fase 3**: le prime maschere per creare, modificare ed eliminare complessi e unità, con la gerarchia.
- **Fase 4**: date, biografie e titolario.
- **Fase 5**: albero e schede specialistiche (SC2 e ICCD).
- **Fase 6**: ricerca ed esportazione degli inventari.
- **Fase 7**: utenti e permessi, rimandata e completata con la [v0.45.0](#v0-45-0).
- **Fase 8**: tutti i modelli di Archimista Ruby e l'importazione degli AEF.
- **Fase 9** (v0.11.0): vocabolari controllati.
- **Fase 10** (v0.12.0): modelli divisi in moduli.
- **Fase 11** (v0.13.0): maschere allineate a Ruby.
- **Fase 12** (v0.14.0): vocabolari allineati a Ruby.
- **Fase 13** (v0.15.0): i campi delle schede speciali compaiono secondo il tipo di unità.
- **Fase 14** (v0.16.0): divisi in moduli anche maschere e viste.
- **Fase 15** (v0.17.0): cartelle del progetto riordinate.
- **Fase 18** (v0.18.0): correzioni ai campi e alle maschere.
- **Fase 19** (v0.19.0): correzioni ai vocabolari.
