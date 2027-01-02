# Unità e tabella

Un'**unità** è quello che si descrive dentro un complesso: una busta, un registro, un fascicolo, un documento.

## L'elenco delle unità
<!-- schermate: unit_list -->

**Schede → Unità** elenca le unità di tutto l'archivio. Si può filtrare per titolo, segnatura e complesso. Per lavorare su una serie è più comodo partire dalla scheda della serie.

## Creare e modificare un'unità
<!-- schermate: unit_create unit_update -->

Nella scheda del complesso, **+ Aggiungi Unità**. Sono obbligatori il complesso, già compilato, e il titolo.

- **Attribuito** si spunta quando il titolo è tuo e non si legge sull'originale.
- **Tipologia** decide che cosa si vede. Con "fascicolo o altra unità complessa" compare la tipologia del fascicolo (personale o di edilizia), con "unità documentaria" la scheda speciale per fotografie, disegni e simili. Scegliendole si aprono i campi in più.
- **Appunti di servizio** è per le tue annotazioni di lavoro.

**Salva unità** lascia la scheda aperta dove sei, sulla stessa linguetta, e accanto al pulsante si legge l'ora del salvataggio. In basso, **Precedente** e **Successiva** aprono in modifica le altre unità del complesso, **Chiudi** torna al complesso. Non salvano: se ci sono modifiche non salvate, prima di uscire lo chiedono.

## Le segnature

| Campo | A che cosa serve |
|---|---|
| **Segnatura provvisoria** (numero e testo) | l'ordine di lavoro, mentre si scheda |
| **Busta** e **Fascicolo** | la collocazione, in numeri |
| **Segnatura definitiva** | quella che resta a lavoro finito |

**Calcola** compone la segnatura definitiva da busta e fascicolo, per esempio `b. 3, fasc. 12`. Con **Prefissi** si cambiano "b." e "fasc.".

## Le date

Ogni unità ha un estremo iniziale e uno finale. Per ognuno si sceglie prima il formato: "data puntuale" se conosci almeno l'anno, "data secolare" se conosci solo il secolo. Mese e giorno si possono lasciare vuoti.

- **Uguale all'estremo iniziale:** togli la spunta quando la data finale è diversa.
- **Validità** dice se la data è certa, incerta o attribuita.
- **Specifica** serve per "circa", "post" (solo nell'estremo iniziale) e "ante" (solo nel finale).

## La scheda di un'unità
<!-- schermate: unit_detail -->
<!-- video: 08-scheda-unita -->

**Precedente** e **Successiva** scorrono le unità del complesso senza tornare all'elenco. Da qui si arriva anche a **Duplica**, **Modifica livello** e **Oggetti digitali**, per allegare immagini e file.

## Schedare in tabella
<!-- schermate: fond_units_edit -->
<!-- video: 02-tabella -->

Per molte unità di seguito è il modo più veloce. Nella scheda del complesso, **Tabella**.

- Ogni cella **si salva da sola** quando la lasci. Se una non si salva diventa rossa e in alto si legge perché.
- **Invio** passa alla riga sotto, **Maiusc+Invio** va a capo, **Esc** rimette il testo com'era.
- **Colonne** sceglie quali campi vedere.
- La data si apre con un clic. **Salva e passa alla successiva** apre subito quella dell'unità dopo.
- Il numero a sinistra apre la scheda completa.
- **Anche i livelli inferiori** mostra insieme le unità delle serie contenute.
- **Elimina selezionate** cancella per sempre le unità spuntate, con sottounità e allegati.

### Aggiungere molte unità

**+ Aggiungi unità** ne crea fino a 200 per volta, con lo stesso titolo e, se vuoi, la segnatura provvisoria numerata da un numero in poi. Poi si correggono i titoli in tabella.

## Far posto a un'unità
<!-- schermate: fond_make_room -->
<!-- video: 09-ordine -->

**Fai posto**, nella scheda del complesso o in tabella, cambia il numero della segnatura provvisoria e fa scorrere le altre unità:

- **Sposta un'unità:** scegli quale, e subito dopo quale altra va. Per esempio la 84 dopo la 20: diventa la 21, quelle dalla 21 alla 83 avanzano di uno e l'elenco si riordina.
- **Lascia un posto vuoto:** scegli dopo quale unità, e quelle che seguono avanzano di uno. Per esempio dopo la 3 si libera il 4.
- **Chiudi un posto vuoto:** scegli quale fra quelli che ci sono, e le unità successive tornano indietro di uno, per esempio dopo un'eliminazione.

Il posto vuoto si vede nell'elenco, come una riga gialla fra le unità. **Aggiungi qui** apre una scheda nuova con il numero già scritto; quando la salvi, l'unità va in quel punto. **Chiudi il posto** lo toglie.

**Anteprima** mostra che cosa cambierebbe. Finché non premi **Applica** non cambia niente.

Se la segnatura contiene lo stesso numero, per esempio `FOTO_021`, di solito resta com'è. Per cambiarla insieme al numero spunta **Aggiorna anche le segnature che finiscono con quel numero**. Non farlo se le segnature sono già scritte sugli originali o nei nomi dei file, perché quelli non cambiano. Una segnatura definitiva non cambia mai se l'unità ha busta o fascicolo.

La scheda del complesso mostra la segnatura provvisoria solo se manca la definitiva: i numeri si vedono sempre in tabella.

## Riordinare

**Riordina**, nella scheda del complesso o in tabella, mette le unità in ordine di segnatura, titolo o data, con un secondo e un terzo criterio per i casi pari. Nelle segnature contano i numeri: "b. 2" viene prima di "b. 10". Le unità senza valore vanno in fondo.

Cambia solo l'ordine, non le schede.

## Duplicare un'unità
<!-- schermate: unit_duplicate -->
<!-- video: 08-scheda-unita -->

**Duplica** è comodo per schede quasi uguali. Chiede titolo e segnature della copia, poi la apre in modifica. Un avviso segnala una segnatura già usata nel complesso, ma non impedisce di salvare. Le sottounità si copiano solo se lo chiedi; oggetti digitali e identificativi mai.

## Sottounità
<!-- schermate: unit_move -->
<!-- video: 09-ordine -->

Un'unità può contenerne altre, fino a tre livelli: unità, sottounità, sottosottounità. Per crearne una, scegli l'**Unità padre** nella maschera.

Per cambiare livello a un'unità che c'è già usa **Modifica livello**, nella sua scheda:

- verso l'alto, va in fondo al livello superiore;
- verso il basso, scegli sotto quale unità metterla.

## Eliminare un'unità
<!-- schermate: unit_delete -->

**Elimina** cancella per sempre l'unità con le sue sottounità: per le unità non c'è il cestino.
