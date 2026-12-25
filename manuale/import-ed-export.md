# Import ed export

## Esportare
<!-- schermate: export_aef -->
<!-- video: 06-scambio -->

Il formato di Archimista è l'**AEF**: serve per passare un lavoro a un altro Archimista o per conservarne una copia.

- **Un complesso intero:** nella sua scheda, in fondo, **Esporta AEF**. Contiene serie, unità, schede collegate e allegati.
- **Con più scelta:** **Strumenti → Esporta AEF**. Si può esportare anche un produttore, un conservatore, una fonte o un progetto, con o senza oggetti digitali ed entità correlate.

Nella stessa pagina ci sono i formati per altri sistemi:

- **ICAR-IMPORT**, solo per i complessi;
- **CAT-SAN e METS-SAN**, per il Sistema Archivistico Nazionale: accetta solo i complessi con un conservatore indicato sul complesso principale.

Un AEF non sostituisce le [copie di sicurezza](primi-passi.md#copie-di-sicurezza): contiene solo quello che hai esportato, non gli utenti né il resto dell'archivio.

## Un elenco per il foglio di calcolo
<!-- schermate: export_units_csv -->

**Strumenti → Esporta unità CSV** scarica le unità con molti campi, da aprire in Excel o LibreOffice. Scegliendo un fondo si hanno anche le unità di tutte le sue serie.

Per partire da una serie sola, o avere un vero file Excel con le date, usa la [Lista unità](report.md#elenchi-ed-etichette).

## Importare
<!-- schermate: import_aef import_detail -->
<!-- video: 06-scambio -->

**Strumenti → Importa**, scegli il file e **Avvia Importazione**. Il formato si riconosce da solo:

- **AEF** di Archimista;
- XML **ICAR-IMPORT**, **EAD3**, **EAC-CPF** e **SCONS2**, anche di altri programmi. Per avere gli allegati serve il pacchetto zip.

Il file può arrivare a 1 GB. Se qualcosa va storto non viene salvato niente.

Alla fine una pagina riassume che cosa è entrato:

- **Possibili doppioni:** un import crea sempre schede nuove, anche se ce n'era già una con lo stesso nome. Qui trovi le due schede da confrontare.
- **Dati non importati**, solo per gli XML: quello che in Archimista non ha un campo.

La pagina resta raggiungibile da **Importa**, sotto "Import eseguiti".

## Annullare un import
<!-- schermate: import_undo -->
<!-- video: 06-scambio -->

**Annulla import** cancella per sempre tutte le schede create da quell'import, senza passare dal cestino. Prima di farlo mostra che cosa perderesti in più, se nel frattempo ci hai lavorato.
