"""Vocabolari controllati e lingue: valori ed etichette di Archimista Ruby (db/seeds, config/locales).

Il valore è quello registrato nelle schede, quindi deve restare uguale a quello di Ruby perché
AEF e tracciati XML si capiscano; l'etichetta si vede nelle maschere e nelle schede.
Una voce è il solo valore (etichetta uguale, con la maiuscola) o la coppia (valore, etichetta).
"""

from archimista_python.archive.languages import LANGUAGES

_ACCESS = ['liberamente accessibile', 'accessibile previa autorizzazione', 'non consultabile',
           'parzialmente accessibile']
_USE = ['libera', 'consentita per uso studio', 'a pagamento', 'negata']
_PRESERVATION = ['ottimo', 'buono', 'discreto', 'mediocre', 'cattivo', 'pessimo']
_NAMES = [('PA', 'Denominazione parallela'), ('AC', 'Acronimo'), ('OT', 'Altra denominazione')]
_LEGAL = [('PU', 'Pubblico'), ('PR', 'Privato')]

VOCABULARIES = {
    'fonds.fond_type': ('Tipologia del complesso archivistico', [
        'archivio', 'complesso di fondi', 'iperfondo', 'fondo', 'subfondo', 'sezione', 'sottosezione',
        'partizione', 'sottopartizione', 'serie', 'sottoserie', 'sottosottoserie', 'parte', 'categoria',
        'classe', 'sottoclasse', 'rubrica', 'voce', 'sottovoce', 'titolo', 'sottotitolo', 'articolo']),
    'fonds.access_condition': ('Condizione di accesso al complesso', _ACCESS),
    'fonds.use_condition': ('Condizione di riproduzione del complesso', _USE),
    'fonds.preservation': ('Stato di conservazione del complesso', _PRESERVATION),
    # solo Python
    'fonds.description_type': ('Tipo di descrizione archivistica', [
        'Analitica', 'Sintetica', 'Intermedia', 'Dettagliata']),
    'units.unit_type': ("Tipologia dell'unità", [
        'registro o altra unità rilegata', 'fascicolo o altra unità complessa', 'unità documentaria']),
    # 'fascicolo di edilizia' solo Python
    'units.file_type': ('Tipo di fascicolo', ['fascicolo personale', 'fascicolo di edilizia']),
    'units.access_condition': ("Condizione di accesso all'unità", _ACCESS),
    'units.use_condition': ("Condizione di riproduzione dell'unità", _USE),
    'units.preservation': ("Stato di conservazione dell'unità", _PRESERVATION),
    'units.physical_type': ('Tipologia fisica', [
        'album', 'busta', 'cartella', 'faldone', 'fascicolo', 'filza', 'foglio', 'manifesto', 'mappa', 'mazzo',
        'opuscolo', 'pacco', 'plico', 'quaderno', 'registro', 'rivista', 'rotolo', 'scatola', 'scheda',
        'taccuino', 'volume']),
    'units.medium': ('Supporto', ['carta', 'pergamena', 'carta telata', 'cartoncino', 'pellicola', 'altro']),
    'units.level_type': ("Livello dell'unità", ['unità', 'sottounità', 'sottosottounità']),
    'unit_damages.code': ('Danni', [
        'danni da umidità', 'danni da alluvione', 'danni da roditori', 'danni da insetti', 'danni da incendio',
        'lacerazione', 'macchia', 'mutilazione', 'perforazione', 'piegature', 'scoloritura', 'sgualcitura',
        'fragilità del supporto', 'funghi e batteri', 'strappi', 'fogli staccati', 'ingiallimento della carta',
        'lacune', 'sbiadimento', 'dispersione', 'acidità', 'usura', 'rottura delle cuciture']),
    'fe_operas.status': ("Stato dell'opera edilizia", [('approved', 'Approvato'), ('rejected', 'Rifiutato')]),
    'creators.creator_type': ('Tipo di soggetto produttore', [('C', 'Ente'), ('P', 'Persona'), ('F', 'Famiglia')]),
    'creator_names.qualifier': ('Qualifica dei nomi del soggetto produttore', _NAMES + [
        ('IN', 'Intestazione'), ('PT', 'Patronimico'), ('AL', 'Pseudonimo/Alias'), ('SN', 'Soprannome')]),
    'creator_legal_statuses.legal_status': ('Condizione giuridica del soggetto produttore', _LEGAL + [
        ('EC', 'Ecclesiastico'), ('NA', 'Non definito')]),
    'custodians.legal_status': ('Condizione giuridica del soggetto conservatore', _LEGAL),
    'custodian_names.qualifier': ('Qualifica dei nomi del soggetto conservatore', _NAMES),
    'custodian_contacts.contact_type': ('Tipo di contatto', [
        ('tel', 'Telefono'), 'fax', 'email', 'pec', ('web', 'Sito web')]),
    'custodian_buildings.custodian_building_type': ('Tipologia della sede', [
        'sede legale', 'deposito', 'deposito alternativo', 'sede decentrata', 'sede di consultazione',
        'sede per la didattica']),
    'projects.project_type': ("Tipologia d'intervento", [
        ('censimento', 'Censimento/guida'), ('riordino', 'Riordino e inventariazione'),
        ('recupero', 'Recupero e rielaborazione di corredo pregresso'), 'elenchi']),
    # il progetto registra la posizione in questo elenco: non cambiare l'ordine
    'projects.status': ('Stato del progetto', [
        'in corso', ('concluso', 'Concluso/consegnato'), 'revisione', ('pubblicato', 'Pubblicato/da pubblicare')]),
    'project_managers.qualifier': ('Qualifica dei responsabili di progetto', [
        'responsabile scientifico', 'responsabile operativo', 'coordinatore', 'schedatore']),
    'project_stakeholders.qualifier': ('Qualifica dei soggetti coinvolti nel progetto', [
        'finanziamento', 'realizzazione', 'promozione', 'coordinamento operativo']),
    'headings.heading_type': ("Tipo di voce d'indice", ['Ente', 'Persona', 'Famiglia', 'Toponimo', 'Altro']),
    'anagraphics.anagraphic_type': ('Tipo di scheda anagrafica', ['Ente', 'Persona', 'Famiglia', 'Toponimo']),
    'editors.editing_type': ('Tipo di intervento del compilatore', [
        'aggiornamento scheda', 'inserimento dati', 'integrazione successiva', 'prima redazione', 'revisione',
        'rielaborazione', 'schedatura']),
    'digital_objects.digital_object_type': ('Tipo di oggetto digitale', ['immagine', 'testo', 'audio', 'video']),
}

# Tabelle di riferimento di Ruby (db/seeds), nell'ordine degli id
_COMMON_TYPES = [
    'stato', 'regione', 'ente pubblico territoriale', 'ente funzionale territoriale',
    'ente economico / impresa', 'ente di credito, assicurativo, previdenziale',
    'ente di assistenza e beneficenza', 'ente sanitario', 'ente di istruzione e ricerca',
    'ente di cultura, ricreativo, sportivo, turistico', 'partito politico, organizzazione sindacale',
    'ordine professionale, associazione di categoria', 'ente e associazione della chiesa cattolica',
    'ente e associazione di culto acattolico',
]
CUSTODIAN_TYPES = _COMMON_TYPES + ['persona o famiglia']
CORPORATE_TYPES = _COMMON_TYPES + [
    'preunitario', 'organo giudiziario', 'organo periferico dello stato', 'ente ecclesiastico']

# (codice, tipologia, codice della tipologia generale, posizione)
SOURCE_TYPES = [(code, name, None, code) for code, name in enumerate(
    ['bibliografia', 'strumento di corredo', 'fonte archivistica', 'fonte normativa'], 1)]
for _parent, _names in (
        (1, ['libro', 'capitolo di libro', 'articolo di rivista', 'atti di convegno', 'intervento in convegno',
             'altro']),
        (2, ['banca dati', 'censimento', 'documenti', 'edizione di fonti', 'elenco', 'elenco di consistenza',
             'elenco di deposito', 'elenco di versamento', 'guida', 'indice', 'inventario', 'inventario analitico',
             'inventario sommario', 'inventario topografico', 'regesto', 'repertorio', 'repertorio alfabetico',
             'repertorio cronologico', 'rubrica', 'schedario', 'schedatura', 'titolario'])):
    SOURCE_TYPES += [(_parent * 1000 + i, name, _parent, i) for i, name in enumerate(_names, 1)]

# iccd_tech_specs.misu
MEASURE_UNITS = ['mm', 'cm', 'm', 'px']


def entries(name):
    """Voci del vocabolario come coppie (valore, etichetta)."""
    return [entry if isinstance(entry, tuple) else (entry, entry[:1].upper() + entry[1:])
            for entry in VOCABULARIES[name][1]]


def label(name, value):
    """Etichetta di un valore; un valore fuori elenco resta com'è."""
    return dict(entries(name)).get(value, value)


def language_name(code):
    """Nome della lingua da un codice ISO 639-2 (anche nella variante terminologica: fra, deu)."""
    return LANGUAGES.get((code or '').strip().lower(), code)


def seed(Vocabulary, Term):
    """Crea le voci mancanti e aggiorna etichetta e ordine delle altre; non ne cancella."""
    for name, (description, _) in VOCABULARIES.items():
        vocabulary = Vocabulary.objects.filter(name=name).first() or Vocabulary(name=name)
        vocabulary.description = description
        vocabulary.save()
        for position, (value, text) in enumerate(entries(name), 1):
            term = (Term.objects.filter(vocabulary=vocabulary, term_value=value).first()
                    or Term(vocabulary=vocabulary, term_value=value, term_key=f'{name}.{value}'))
            term.term, term.position = text, position
            term.save()


def seed_types(CustodianType, CreatorCorporateType):
    """Crea le macrotipologie dei conservatori e le tipologie di ente mancanti; non ne cancella."""
    for model, column, names in ((CustodianType, 'custodian_type', CUSTODIAN_TYPES),
                                 (CreatorCorporateType, 'corporate_type', CORPORATE_TYPES)):
        for name in names:
            if not model.objects.filter(**{f'{column}__iexact': name}).exists():
                model.objects.create(**{column: name})


def seed_source_types(SourceType):
    """Crea o ripristina le tipologie delle fonti; non ne cancella."""
    for code, name, parent, position in SOURCE_TYPES:
        SourceType.objects.update_or_create(
            code=code, defaults={'source_type': name, 'parent_code': parent, 'position': position})
