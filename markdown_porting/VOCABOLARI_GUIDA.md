# Vocabolari controllati

Fonte unica: `archimista_python/archive/vocabularies.py`. Ogni voce è un **valore**, registrato nelle schede e uguale a quello di Archimista Ruby (altrimenti AEF e tracciati XML non si capirebbero), con l'**etichetta** italiana che si vede nelle maschere e nelle schede. Esempio: `('tel', 'Telefono')`.

- Li crea la migrazione 0033, che ha anche convertito i valori delle versioni precedenti ("Pseudonimo" → `AL`, "Pubblico" → `PU`, "Fondo" → `fondo`...). `python seed_vocabularies.py` li ripristina se qualcuno li cambia; non cancella voci aggiunte a mano.
- `tests/test_ruby_forms.py` li confronta con `../db/seeds/terms.json`.
- Solo Python: `fonds.description_type` e la voce "fascicolo di edilizia" di `units.file_type`.
- `projects.status`: il progetto registra la posizione nell'elenco, quindi l'ordine non si cambia.

## Nelle maschere

- Campo di testo scelto da un elenco: in un `KeepingForm` (`forms/rows.py`), `VOCABULARIES = {'contact_type': 'custodian_contacts.contact_type'}`.
- Campo con il collegamento alla voce (`fond_type_term` e simili): `TERM_FIELDS`, il testo segue la voce scelta.
- Un valore fuori elenco (importato) resta scelto e selezionabile.
- Etichetta in una pagina: `{% load archive_labels %}` e `{{ valore|vocab:"nome.del_vocabolario" }}`; per le lingue `{{ codice|language }}`.

## Lingue

`archimista_python/archive/languages.py`: i 486 codici ISO 639-2 di Ruby con i nomi in italiano (in Ruby quasi tutti in inglese). Si registra il codice (`ita`); le varianti `fra`, `deu` ecc. dei file importati restano e hanno lo stesso nome.

## Luoghi

`static/units/places.json`: 8.100 comuni ("Agliè (TO)") e 235 nazioni di `db/seeds/places.json`, solo come suggerimenti.
