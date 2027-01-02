# Primi passi

## Entrare

Avviando Archimista si apre il browser sulla pagina di accesso. Si apre anche una finestra nera con dei messaggi: è il programma, va lasciata aperta mentre lavori. Per uscire dal programma, chiudila.

Al primo avvio l'utente è `admin`, con una password temporanea che il programma mostra e poi fa cambiare subito.

Se hai dimenticato la password, l'archivio non è perduto: apri "Password dimenticata?" nella pagina di accesso e segui le istruzioni.

La sessione scade dopo 8 ore senza fare niente o chiudendo il browser. Dopo 5 tentativi sbagliati l'accesso si blocca per 15 minuti.

## Cambiare la password
<!-- schermate: password_change -->

Dal menu con il tuo nome, in alto, scegli **Cambia password**. Serve quella attuale.

## Orientarsi

| In alto | Che cosa trovi |
|---|---|
| **Archimista** | l'elenco dei complessi archivistici, la pagina da cui si parte |
| **Cerca** | la ricerca in tutto l'archivio |
| Il tuo nome | password, informazioni sul programma, utenti (per l'amministratore) |
| **Schede** | complessi, unità, produttori, conservatori, fonti e le altre schede |
| **Strumenti** | voci d'indice, titolario, controllo qualità, ricerca avanzata, report, import ed export |
| **Albero** | la struttura dei complessi, per spostare e rinominare i livelli |
| **?** | questo manuale, alla parte che riguarda la pagina aperta (anche con F1) |

Se non vedi i pulsanti per creare e modificare, il tuo utente è di **sola lettura**: chiedi all'amministratore.

## Da dove cominciare
<!-- video: 01-complessi -->

1. Crea il complesso archivistico: [Creare un complesso](complessi-e-albero.md#creare-un-complesso).
2. Aggiungi le serie e i sottofondi che servono.
3. Inserisci le unità, una alla volta o in tabella: [Schedare in tabella](unita-e-tabella.md#schedare-in-tabella).

Produttori, conservatori e fonti hanno schede proprie, che poi si collegano al complesso.

## Compilare una scheda

- Una scheda ha più linguette (Descrizione, Accesso, Fonti...). Il pulsante per salvare, sempre visibile in basso, le salva **tutte insieme**.
- I campi con l'asterisco rosso sono obbligatori. Se manca qualcosa la scheda non si salva e i campi da correggere sono evidenziati.
- I campi con una freccia propongono un elenco appena ci entri. In quelli di testo puoi anche scrivere una voce diversa.
- Dove i dati possono essere più di uno (nomi, lingue, compilatori...) c'è un pulsante **+ Aggiungi**. Per togliere una riga già salvata spunta **Elimina**, poi salva.
- **Annulla** esce senza salvare. Nella scheda di un'unità c'è **Chiudi**, che prima avvisa se ci sono modifiche non salvate.

## Copie di sicurezza

A ogni avvio il programma copia il database nella cartella `backup`, dentro quella del programma, e conserva le ultime 10 copie.

Queste copie stanno sullo stesso computer e **non comprendono gli allegati**. Ogni tanto, a programma chiuso, copia su un altro disco il file `db.sqlite3` e la cartella `media`.
