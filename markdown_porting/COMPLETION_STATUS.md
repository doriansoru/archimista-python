# Stato del porting

**Aggiornato:** 2026-12-30, per la v0.68.0. Che cosa è cambiato e quando: [CHANGELOG.md](CHANGELOG.md).

## Che cosa c'è

| Area | Contenuto |
|------|-----------|
| Schede | complessi, unità (con SC2, ICCD, fascicolo personale, edilizia), produttori, conservatori, fonti, progetti, profili istituzionali e documentari, voci d'indice, anagrafiche, compilatori, titolario, oggetti digitali |
| Maschere | campi, menu, relazioni e obblighi di Ruby: [RUBY_VS_PYTHON_COMPARISON.md](RUBY_VS_PYTHON_COMPARISON.md) |
| Vocabolari | gli stessi valori di Ruby: [VOCABOLARI_GUIDA.md](VOCABOLARI_GUIDA.md) |
| Albero | creare, rinominare, trascinare, cestino e ripristino; unità spostabili di livello e in blocco sotto un altro complesso; riordino delle unità per segnatura, titolo o data |
| Tabella delle unità | celle e date modificabili, colonne a scelta, aggiunta ed eliminazione di più unità |
| Fai posto | un'unità a un altro numero, posto vuoto aperto o chiuso; segnature aggiornate a richiesta; anteprima |
| Duplica | unità e complessi, a ogni livello; sottounità e livelli inferiori a richiesta |
| Ricerca | in tutti i campi, con filtri |
| Import | AEF; ICAR-IMPORT, EAD3, EAC-CPF e SCONS2; registro con annullamento |
| Export | AEF, ICAR-IMPORT, CAT-SAN e METS-SAN; CSV delle unità |
| Report | inventario, progetto, conservatore (PDF, RTF); struttura, unità, etichette, produttori (PDF, alcuni anche CSV ed Excel) |
| Altro | manuale con F1 e video tutorial, informazioni su Archimista (versione, licenza, crediti), controllo qualità, utenti con tre ruoli, password dimenticata, copia del database a ogni avvio, installer Windows |

Scambio con Archimista 4 (Lucca) provato: AEF nei due sensi e ICAR-IMPORT da Python alla 4.

## Che cosa manca rispetto a Ruby

| Funzione di Ruby | In Python |
|------------------|-----------|
| Tabella delle unità: filtrare le righe | no |
| Unire e dividere complessi | si fa trascinandoli nell'albero, senza una procedura apposita |
| Unire le fonti doppie (stessa sigla) | no |
| Export in blocco (tutti i complessi, progetti o conservatori) | no, uno alla volta |
| Gruppi di utenti con archivi separati | no, i ruoli valgono per tutto l'archivio |
| Logo, immagini e testi della pagina iniziale | no |

Che cosa c'è in più: [README](../README.md#in-più-rispetto-ad-archimista).

Differenze volute: nessun limite di 1000 caratteri nei testi; una riga incompleta si segnala invece di essere scartata.

Lo storico delle modifiche non c'è: di ogni scheda si registrano solo autore e ultimo autore. Il modello `EditorLog` esiste ma non lo usa nessuna pagina.

## Non provato

- Su Windows, a occhio: le finestre dell'installer e della password (il workflow prova tutto il resto su Windows; le finestre sono state viste con wine, tranne quella della password iniziale).
- Portare in una nuova installazione l'archivio di chi usava lo zip.
- Archivi molto grandi nell'uso quotidiano; più utenti insieme.
- Le pagine di `/admin/`.

## Test

| Comando | Contenuto |
|---------|-----------|
| `python test_server.py` | 525 test: schede, import ed export, permessi, report |
| `python -m pytest tests_e2e` | 67 test nel browser, compreso il giro completo di chi scheda |
| `python tests/regression/test_ruby_comparison.py` | confronto con i file esportati da Ruby |
| `python tests_bundle/smoke_bundle.py dist/archimista` | prova del pacchetto |
| `python tests_bundle/smoke_installer.py <installer>` | installazione, uso, aggiornamento, disinstallazione (solo Windows) |
