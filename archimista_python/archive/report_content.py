"""
Contenuto dei report (inventario, progetto, conservatore), indipendente dal formato.

Campi, ordine, etichette e valori predefiniti vengono da lib/report_support.rb; quelli che Ruby
non ha (schede ICCD, fascicolo personale, edilizia, voci d'indice...) sono in fondo a ogni elenco.
Ogni campo restituisce blocchi come archive/textile.py: ('p', righe) o ('unordered', voci).
report_render.py scrive lo stesso contenuto in HTML, per anteprima e PDF, e in RTF.
"""

import re

from django.db.models import prefetch_related_objects

from archimista_python.archive.aef_exporter.xml_common import (
    FondTree, blank, coded, person_or_name, split_names,
)
from archimista_python.archive.forms.fe import (
    FeCadastralFormSet, FeContextFormSet, FeDesignerFormSet, FeFractEdilParcelFormSet, FeFractLandParcelFormSet,
    FeIdentificationFormSet, FeLandParcelFormSet, FeOperaFormSet,
)
from archimista_python.archive.forms.fsc import (
    FscCloseFormSet, FscCodeFormSet, FscNationalityFormSet, FscOpenFormSet, FscOrganizationFormSet,
)
from archimista_python.archive.forms.rows import describe
from archimista_python.archive.forms.sc2 import SC2_TYPES, sc2_type
from archimista_python.archive.models import Fond, Term
from archimista_python.archive.textile import blocks

ENTITIES = {
    'project': ('Progetto', 'Progetti'),
    'custodian': ('Soggetto conservatore', 'Soggetti conservatori'),
    'creator': ('Soggetto produttore', 'Soggetti produttori'),
    'fond': ('Complesso archivistico', 'Complessi archivistici'),
    'unit': ('Unità archivistica', 'Unità archivistiche'),
}
CREATOR_TYPES = {'C': 'Ente', 'P': 'Persona', 'F': 'Famiglia'}
LEGAL_STATUSES = {'PU': 'pubblico', 'PR': 'privato', 'EC': 'ecclesiastico', 'NA': 'non definito'}
NAME_QUALIFIERS = {'AU': '', 'PA': 'denominazione parallela', 'AC': 'acronimo', 'OT': 'altra denominazione'}
CONTACT_TYPES = {'tel': 'Telefono', 'fax': 'Fax', 'email': 'Email', 'web': 'Sito web'}
LANGUAGES = {
    'ita': 'Italiano', 'lat': 'Latino', 'fra': 'Francese', 'fre': 'Francese', 'deu': 'Tedesco',
    'ger': 'Tedesco', 'eng': 'Inglese', 'spa': 'Spagnolo', 'por': 'Portoghese', 'grc': 'Greco antico',
    'ell': 'Greco', 'gre': 'Greco', 'heb': 'Ebraico', 'ara': 'Arabo', 'slv': 'Sloveno', 'hrv': 'Croato',
    'srp': 'Serbo', 'rus': 'Russo', 'pol': 'Polacco', 'nld': 'Olandese', 'dut': 'Olandese',
    'cat': 'Catalano', 'fur': 'Friulano', 'srd': 'Sardo', 'lld': 'Ladino', 'oci': 'Occitano',
    'sqi': 'Albanese', 'alb': 'Albanese', 'hun': 'Ungherese', 'ces': 'Ceco', 'cze': 'Ceco',
    'ron': 'Romeno', 'rum': 'Romeno', 'tur': 'Turco', 'zho': 'Cinese', 'chi': 'Cinese', 'jpn': 'Giapponese',
}


def plural(entity, rows):
    return ENTITIES[entity][len(rows) != 1]


class Field:
    """Un campo selezionabile. read(scheda) restituisce blocchi; un elenco vuoto non si stampa."""

    def __init__(self, name, caption, read, default=False, prefetch=(), group=None, note=''):
        self.name, self.caption, self.read, self.default = name, caption, read, default
        self.prefetch, self.group, self.note = prefetch, group, note

    @property
    def label(self):
        """Etichetta nella finestra delle impostazioni."""
        return f'{self.group}/{self.caption}{self.note}' if self.group else self.caption + self.note


# --- lettura dei valori -------------------------------------------------------------------

def show(value):
    if blank(value) or value == 0 or value is False:
        return ''
    if isinstance(value, float):
        return f'{value:g}'.replace('.', ',')
    if hasattr(value, 'strftime'):
        return value.strftime('%d/%m/%Y')
    return str(value).strip()


def join(*parts, sep=' '):
    return sep.join(part for part in parts if part)


def around(text, template):
    """around('nota', '[{}]') -> '[nota]'; niente se il testo è vuoto."""
    text = show(text)
    return template.format(text) if text else ''


def items(entries):
    """Elenco puntato; le voci sono testo semplice o segmenti come in textile.py."""
    rows = [[entry] if isinstance(entry, str) else entry for entry in entries if entry]
    return [('unordered', rows)] if rows else []


def text(name):
    """Campo di testo della scheda, con la formattazione Textile."""
    return lambda obj: blocks(show(getattr(obj, name)))


def term(name, labels=None):
    """Campo a vocabolario: il testo oppure il termine collegato."""
    def read(obj):
        value = coded(obj, name) or ''
        return blocks((labels or {}).get(value, value))
    return read


def rows(relation, write):
    return lambda obj: items(write(row) for row in getattr(obj, relation).all())


def url(row):
    return join(show(row.url), around(row.note, '[{}]'))


def identifier(row):
    return join(show(row.identifier), around(row.identifier_source, '({})'), around(row.note, '[{}]'))


def editor(row):
    return join(join(show(row.name), around(row.qualifier, '({})')), show(row.editing_type),
                show(row.edited_at), sep=', ')


def language(row):
    code = show(row.code)
    return LANGUAGES.get(code.lower(), code)


def name(row):
    qualifier = coded(row, 'qualifier') or ''
    notes = [getattr(row, field, None) for field in ('note', 'note_p', 'note_cf')]
    return join(person_or_name(row), around(NAME_QUALIFIERS.get(qualifier, qualifier), '({})'),
                around(getattr(row, 'patronymic', None), '(patronimico: {})'),
                around(getattr(row, 'nickname', None), '(soprannome: {})'),
                *(around(note, '[{}]') for note in notes))


def preferred_name(relation):
    def read(obj):
        names = sorted((n for n in getattr(obj, relation).all() if person_or_name(n)),
                       key=lambda n: (not n.preferred, n.pk))
        return [('p', [[name(names[0])]])] if names else []
    return read


def other_names(relation):
    def read(obj):
        return items(name(row) for row in split_names(getattr(obj, relation).all())[1])
    return read


def events(obj):
    dates = sorted(obj.events.all(), key=lambda e: (not e.preferred, e.pk))
    texts = [join(e.full_display_date_with_place, around(e.note, '[{}]')) for e in dates]
    return [('p', [[t] for t in texts if t])] if any(texts) else []


def biographies(obj):
    return [block for row in obj.biog_hists.all() for value in (row.abstract, row.body, row.note)
            for block in blocks(value)]


def digital_objects(obj):
    return items(join(show(d.title) or show(d.asset_file_name), around(d.description, '[{}]'))
                 for d in obj.digital_objects.all())


def source_segments(source, pages=None):
    """Citazione come formatted_source di Ruby: [Sigla] Autore, _Titolo_, Luogo, Editore, Data."""
    segments = ['[', ('italic', [show(source.short_title)]), '] '] if show(source.short_title) else []
    if source.use_legacy and show(source.legacy_description):
        parts = [re.sub(r'<(?:C|N|T|CR)>', '', show(source.legacy_description), flags=re.I)]
    else:
        title = show(source.title)
        parts = [show(source.author), ('italic', [title]) if title else '', show(source.place),
                 show(source.publisher), show(source.date_string) or show(source.year)]
    parts.append(around(pages, 'pp. {}'))
    for index, part in enumerate([p for p in parts if p]):
        segments += [', ', part] if index else [part]
    return segments


def sources(relation):
    return lambda obj: items(source_segments(rel.source, rel.pages) for rel in getattr(obj, relation).all())


def with_date(obj, label):
    dates = sorted((e for e in obj.events.all() if e.preferred), key=lambda e: e.pk)
    return join(label, dates[0].full_display_date if dates else '')


def fond_label(fond):
    return with_date(fond, show(fond.name))


def creator_label(creator):
    return with_date(creator, display_name(creator))


def display_name(obj):
    """Denominazione principale di un produttore o conservatore."""
    names = obj.creator_names if hasattr(obj, 'creator_names') else obj.custodian_names
    return split_names(names.all())[0]


def project_dates(project):
    years = [show(project.start_year), show(project.end_year)]
    return years[0] if years[0] == years[1] else '-'.join(years)


def project_status(project):
    if project.status_term:
        return show(project.status_term.term_value)
    found = project.status and Term.objects.filter(
        vocabulary__name='projects.status', position=project.status).first()
    return show(found.term_value if found else project.status)


def people(relation):
    return rows(relation, lambda row: join(show(row.name), around(coded(row, 'qualifier'), '[{}]')))


def linked(relation, target, write):
    """Schede collegate da una tabella di relazione, senza quelle nel cestino."""
    return lambda obj: items(write(rel) for rel in getattr(obj, relation).select_related(target)
                             if not getattr(getattr(rel, target), 'trashed', False))


def heading(row):
    return join(join(show(row.heading.name), show(row.heading.dates), show(row.heading.qualifier), sep=', '),
                around(row.heading.heading_type, '({})'))


def anagraphic(rel):
    person = rel.anagraphic
    dates = [join(show(getattr(person, f'{side}_date_place')), show(getattr(person, f'{side}_date')), sep=', ')
             for side in ('start', 'end')]
    codes = [join(show(i.identifier), around(i.qualifier, '({})')) for i in person.anag_identifiers.all()]
    return join(join(show(person.surname), show(person.name)), around(person.anagraphic_type, '({})'),
                around(' - '.join(d for d in dates if d), '({})'), around(', '.join(codes), '[{}]'))


def pairs(obj, labels):
    """Voci "Etichetta: valore" dei campi compilati."""
    return [f'{label}: {show(getattr(obj, field))}' for field, label in labels.items()
            if show(getattr(obj, field))]


# --- sedi dei conservatori ----------------------------------------------------------------

BUILDING = {'name': 'Denominazione sede', 'custodian_building_type': 'Tipologia', 'address': 'Indirizzo',
            'city': 'Comune', 'postcode': 'CAP', 'state': 'Provincia', 'country': 'Nazione',
            'description': 'Descrizione'}


def building_fields(prefix, group, main):
    def reader(field):
        def read(custodian):
            """[(sede, valore)]: chi scrive il report riunisce i campi di ogni sede."""
            return [(b.pk, show(getattr(b, field))) for b in custodian.custodian_buildings.all()
                    if main == ((b.custodian_building_type or '').strip().lower() == 'sede legale')]
        return read
    return [Field(f'{prefix}.{field}', label, reader(field), prefetch=['custodian_buildings'], group=group)
            for field, label in BUILDING.items()]


# --- schede speciali delle unità ----------------------------------------------------------

def sc2_field(name_, caption):
    def read(unit):
        card = getattr(unit, 'sc2_card', None)
        return blocks(show(getattr(card, name_))) if card else []
    return Field(f'sc2.{name_}', caption, read, prefetch=['sc2_card'])


def sc2_authors(unit):
    return items(join(
        join(show(a.autn), show(a.auta), around(a.autr, '({})')),
        around(', '.join(filter(None, (show(r.autm) for r in a.sc2_attribution_reasons.all()))),
               "Motivo dell'attribuzione: {}"), sep=' - ') for a in unit.sc2_authors.all())


def sc2_commissions(unit):
    return items(join(
        around(', '.join(filter(None, (show(n.cmmn) for n in c.sc2_commission_names.all()))), 'Nome: {}'),
        show(c.cmmc), sep=' - ') for c in unit.sc2_commissions.all())


def sc2_scales(unit):
    card = getattr(unit, 'sc2_card', None)
    found = [show(row.sca) for row in unit.sc2_scales.all()] + [show(card.sca) if card else '']
    return items(dict.fromkeys(found))


def row_fields(*formsets):
    """Un campo per ogni gruppo di righe del fascicolo personale o di edilizia (vedi forms/rows.py)."""
    fields = []
    for formset in formsets:
        relation = formset.fk.remote_field.related_name

        def read(unit, formset=formset, relation=relation):
            if not getattr(unit, relation).all():
                return []
            return items(', '.join(f'{label}: {show(value)}' for label, value in row['fields'])
                         for row in describe(formset, unit)['rows'])
        fields.append(Field(f'{relation}.group', formset.title, read, prefetch=[relation]))
    return fields


ICCD = {'denomination': 'Denominazione', 'object_type': 'Tipo o forma', 'category': 'Categoria',
        'age_century': 'Secolo', 'esc': 'Ente schedatore', 'sgtd': 'Indicazioni sul soggetto',
        'utf': 'Funzione', 'uto': 'Occasione', 'pvc': 'Comune e provincia', 'ldcn': 'Collocazione',
        'ldcu': 'Spazio viabilistico', 'ldcm': 'Raccolta'}
ICCD_TECH = {'mtcm': 'Materiale', 'mtct': 'Tecnica', 'mtc': 'Materia e tecnica', 'mtx': 'Indicazione colore',
             'misa': 'Altezza', 'misl': 'Larghezza', 'misp': 'Profondità', 'miss': 'Spessore',
             'misu': 'Unità di misura'}


def iccd_authors(unit):
    card = getattr(unit, 'iccd_card', None)
    return items(join(join(show(a.name), around(a.autm, '({})')), show(a.role), show(a.biography), sep=', ')
                 for a in card.authors.all()) if card else []


def iccd_subjects(unit):
    card = getattr(unit, 'iccd_card', None)
    return items(join(show(s.subject), around(s.subject_type, '({})'))
                 for s in card.iccd_subjects.all()) if card else []


def card_pairs(relation, labels):
    def read(unit):
        card = getattr(unit, relation, None)
        return items(pairs(card, labels)) if card else []
    return read


def unit_title(unit):
    return [('p', [[join(show(unit.title), '[attribuito]' if unit.given_title else '')]])] if unit.title else []


def classification(unit):
    found = unit.classification
    return [('p', [[join(show(found.code), show(found.name), sep=' - ')]])] if found else []


CONTAINER = {'physical_container_type': 'Tipologia', 'physical_container_title': 'Titolo',
             'physical_container_number': 'Numero'}


# --- elenchi dei campi --------------------------------------------------------------------

F = Field
CONDITIONS = [
    ('access_condition', 'Condizione di accesso', term),
    ('access_condition_note', 'Note alla condizione di accesso', text),
    ('use_condition', 'Condizione di riproduzione', term),
    ('use_condition_note', 'Note alla condizione di riproduzione', text),
]
PRESERVATION = [
    ('preservation', 'Stato di conservazione', term),
    ('preservation_note', 'Note sullo stato di conservazione', text),
]


def common(entries, default):
    return [F(field, caption, kind(field), default=default) for field, caption, kind in entries]


def relation(name_, caption, read, *prefetch, default=False):
    """Campo letto da una tabella collegata; "nome.group" come in Ruby."""
    return F(f'{name_}.group', caption, read, default=default, prefetch=prefetch or [name_])


def extras():
    return [relation('biog_hists', 'Nota storico-biografica', biographies),
            relation('digital_objects', 'Oggetti digitali', digital_objects)]


PROJECT = [
    F('name', 'Denominazione', text('name')),
    F('project_type', "Tipologia d'intervento", term('project_type'), default=True),
    F('display_date', 'Estremi cronologici', lambda p: blocks(project_dates(p)), default=True),
    F('status', 'Status', lambda p: blocks(project_status(p))),
    F('description', 'Descrizione', text('description'), default=True),
    F('note', 'Annotazioni', text('note')),
    relation('project_urls', 'Collegamenti', rows('project_urls', url)),
    relation('project_managers', 'Responsabili', people('project_managers')),
    relation('project_stakeholders', 'Soggetti coinvolti', people('project_stakeholders')),
    F('fonds.group', 'Complessi archivistici',
      linked('rel_project_fonds', 'fond', lambda r: fond_label(r.fond))),
]

FOND = [
    F('fond_type', 'Tipologia del livello di descrizione', term('fond_type'), default=True),
    F('name', 'Denominazione', text('name')),
    relation('other_names', 'Altre denominazioni', rows('fond_names', name), 'fond_names'),
    relation('events', 'Estremi cronologici', events, default=True),
    F('length', 'Metri lineari', text('length'), default=True),
    F('extent', 'Consistenza archivistica', text('extent'), default=True),
    F('abstract', 'Abstract', text('abstract'), default=True),
    F('description', 'Contenuto', text('description'), default=True),
    F('history', 'Storia archivistica', text('history'), default=True),
    F('arrangement_note', "Nota dell'archivista", text('arrangement_note'), default=True),
    F('fond_langs.code', 'Lingua della documentazione', rows('fond_langs', language), prefetch=['fond_langs']),
    F('fond_owners.owner', 'Soggetti titolari', rows('fond_owners', lambda r: show(r.owner)),
      prefetch=['fond_owners']),
    F('related_materials', 'Documentazione collegata', text('related_materials'), default=True),
    F('note', 'Appunti di servizio', text('note'), default=True),
    relation('fond_urls', 'Collegamenti', rows('fond_urls', url)),
    relation('fond_identifiers', 'Codici identificativi', rows('fond_identifiers', identifier)),
    *common(CONDITIONS + PRESERVATION, True),
    F('creators.group', 'Soggetti produttori',
      linked('rel_creator_fonds_fond', 'creator', lambda r: creator_label(r.creator))),
    F('custodians.group', 'Soggetti conservatori',
      linked('rel_custodian_fonds_fond', 'custodian', lambda r: display_name(r.custodian))),
    F('projects.group', 'Progetti',
      linked('rel_project_fonds', 'project', lambda r: join(show(r.project.name), project_dates(r.project)))),
    F('document_forms.group', 'Profili documentari',
      linked('rel_fond_document_forms', 'document_form', lambda r: show(r.document_form.name))),
    relation('sources', 'Fonti', sources('rel_fond_sources'), 'rel_fond_sources__source', default=True),
    relation('fond_editors', 'Compilatori', rows('fond_editors', editor)),
    F('units_count', 'Numero unità archivistiche', lambda f: blocks(show(f.units.count())), default=True),
    # assenti in Ruby
    F('type_materials', 'Tipologia dei materiali', text('type_materials')),
    F('description_type', 'Tipo di descrizione', term('description_type')),
    F('headings.group', "Voci d'indice", linked('rel_fond_headings', 'heading', heading)),
    *extras(),
]

CUSTODIAN = [
    F('legal_status', 'Condizione giuridica', term('legal_status', LEGAL_STATUSES), default=True),
    F('custodian_type.custodian_type', 'Macrotipologia', text('custodian_type'), default=True),
    relation('preferred_name', 'Denominazione principale', preferred_name('custodian_names'), 'custodian_names'),
    relation('other_names', 'Altre denominazioni', other_names('custodian_names'), 'custodian_names'),
    F('history', 'Cenni storico istituzionali', text('history'), default=True),
    relation('custodian_contacts', 'Contatti', rows('custodian_contacts', lambda c: join(
        join(CONTACT_TYPES.get(show(c.contact_type), show(c.contact_type)), show(c.contact), sep=': '),
        around(c.contact_note, '[{}]')))),
    F('contact_person', 'Referente', text('contact_person'), default=True),
    F('owner', 'Enti titolari', lambda c: items(dict.fromkeys(
        [show(c.owner)] + [show(row.owner) for row in c.custodian_owners.all()])), default=True,
      prefetch=['custodian_owners']),
    relation('custodian_urls', 'Collegamenti', rows('custodian_urls', url)),
    relation('custodian_identifiers', 'Codici identificativi', rows('custodian_identifiers', identifier)),
    F('holdings', 'Patrimonio', text('holdings'), default=True),
    F('collecting_policies', 'Politiche di gestione e di acquisizione', text('collecting_policies'), default=True),
    F('administrative_structure', 'Struttura amministrativa', text('administrative_structure'), default=True),
    F('accessibility', "Orari e indicazioni per l'accesso ai fondi", text('accessibility'), default=True),
    F('services', 'Servizi', text('services'), default=True),
    *building_fields('custodian_headquarter', 'Sede legale', True),
    *building_fields('custodian_other_buildings', 'Altre sedi', False),
    F('fonds.group', 'Complessi archivistici',
      linked('rel_custodian_fonds', 'fond', lambda r: fond_label(r.fond))),
    relation('sources', 'Fonti', sources('rel_custodian_sources'), 'rel_custodian_sources__source', default=True),
    relation('custodian_editors', 'Compilatori', rows('custodian_editors', editor)),
    # assenti in Ruby
    relation('events', 'Estremi cronologici', events),
    *extras(),
]

CREATOR = [
    F('creator_type', 'Tipologia', term('creator_type', CREATOR_TYPES), default=True),
    F('creator_corporate_type.corporate_type', 'Tipologia ente', text('creator_corporate_type'), default=True),
    relation('preferred_name', 'Denominazione principale', preferred_name('creator_names'), 'creator_names'),
    relation('other_names', 'Altre denominazioni', other_names('creator_names'), 'creator_names'),
    relation('events', 'Estremi cronologici', events, default=True),
    relation('creator_legal_statuses', 'Condizioni giuridiche', lambda c: items(
        [LEGAL_STATUSES.get(show(c.legal_status), show(c.legal_status))]
        + [join(LEGAL_STATUSES.get(show(r.legal_status), show(r.legal_status)), around(r.note, '[{}]'))
           for r in c.creator_legal_statuses.all()])),
    F('residence', 'Sede', text('residence'), default=True),
    relation('creator_urls', 'Collegamenti', rows('creator_urls', url)),
    relation('creator_identifiers', 'Codici identificativi', rows('creator_identifiers', identifier)),
    F('abstract', 'Abstract', text('abstract'), default=True),
    F('history', 'Profilo storico / Biografia', text('history'), default=True),
    F('note', 'Appunti di servizio', text('note'), default=True),
    relation('creator_activities', 'Funzioni e occupazioni', rows(
        'creator_activities', lambda r: join(show(r.activity), around(r.note, '[{}]')))),
    F('fonds.group', 'Complessi archivistici',
      linked('rel_creator_fonds', 'fond', lambda r: fond_label(r.fond))),
    F('institutions.group', 'Profili istituzionali',
      linked('rel_creator_institutions', 'institution', lambda r: show(r.institution.name))),
    F('linked_creators.group', 'Soggetti produttori collegati', linked(
        'rel_creator_creators', 'related_creator',
        lambda r: join(around(r.association_type, '({})'), creator_label(r.related_creator)))),
    relation('sources', 'Fonti', sources('rel_creator_sources'), 'rel_creator_sources__source', default=True),
    relation('creator_editors', 'Compilatori', rows('creator_editors', editor)),
    # assenti in Ruby
    *extras(),
]

UNIT = [
    F('unit_type', 'Tipologia', term('unit_type')),
    F('title.group', 'Titolo', unit_title,
      note=" (N.B.: viene inserito sempre come identificativo dell'unità)"),
    relation('events', 'Estremi cronologici', events, default=True),
    F('content', 'Contenuto', text('content'), default=True),
    F('extent', 'Consistenza', text('extent')),
    F('tmp_reference_number', 'Segnatura provvisoria - numero', text('tmp_reference_number'), default=True),
    F('tmp_reference_string', 'Segnatura provvisoria - testo', text('tmp_reference_string'), default=True),
    F('folder_number', 'Busta', text('folder_number')),
    F('file_number', 'Fascicolo', text('file_number')),
    F('reference_number', 'Segnatura definitiva', text('reference_number'), default=True),
    F('arrangement_note', "Nota dell'archivista", text('arrangement_note')),
    F('physical_type', 'Tipologia fisica', term('physical_type')),
    F('medium', 'Supporto', term('medium')),
    F('related_materials', 'Documentazione collegata', text('related_materials')),
    F('physical_description', 'Descrizione estrinseca', text('physical_description')),
    *common(PRESERVATION, True),
    relation('unit_damages', 'Danni', rows(
        'unit_damages', lambda r: join(show(r.code), around(r.note, '[{}]')))),
    F('restoration', 'Restauri', text('restoration')),
    F('note', 'Appunti di servizio', text('note')),
    F('physical_container.group', 'Unità di condizionamento', lambda u: items(pairs(u, CONTAINER))),
    relation('unit_other_reference_numbers', 'Altre segnature', rows(
        'unit_other_reference_numbers', lambda r: join(
            show(r.other_reference_number), around(r.qualifier, '({})'), around(r.note, '| Note: {}')))),
    F('unit_langs.code', 'Lingua della documentazione', rows('unit_langs', language), prefetch=['unit_langs']),
    *common(CONDITIONS, False),
    relation('unit_urls', 'Collegamenti', rows('unit_urls', url)),
    relation('unit_identifiers', 'Codici identificativi', rows('unit_identifiers', identifier)),
    relation('sources', 'Fonti', sources('rel_unit_sources'), 'rel_unit_sources__source', default=True),
    relation('unit_editors', 'Compilatori', rows('unit_editors', editor)),
    F('sc2_tsk', 'Scheda speciale', lambda u: blocks(dict(SC2_TYPES).get(sc2_type(u), sc2_type(u))),
      prefetch=['sc2_card']),
    relation('sc2_textual_elements', 'Elementi testuali', rows('sc2_textual_elements', lambda r: show(r.isri))),
    relation('sc2_visual_elements', 'Elementi figurati', rows('sc2_visual_elements', lambda r: show(r.stmd))),
    sc2_field('sgti', 'Soggetto'),
    relation('sc2_authors', 'Autori', sc2_authors, 'sc2_authors__sc2_attribution_reasons'),
    relation('sc2_commissions', 'Committenza', sc2_commissions, 'sc2_commissions__sc2_commission_names'),
    sc2_field('cmmr', 'Numero di commessa'),
    sc2_field('lrc', 'Luogo della ripresa'),
    sc2_field('lrd', 'Data della ripresa'),
    relation('sc2_techniques', 'Tecniche', rows('sc2_techniques', lambda r: show(r.mtct))),
    sc2_field('mtce', 'Esecuzione'),
    relation('sc2_scales', 'Scala', sc2_scales, 'sc2_scales', 'sc2_card'),
    sc2_field('sdtt', 'Tipo di rappresentazione'),
    sc2_field('sdts', 'Rappresentazione tematica'),
    sc2_field('dpgf', 'Numero tavola'),
    sc2_field('misa', 'Altezza'),
    sc2_field('misl', 'Larghezza'),
    sc2_field('ort', 'Orientamento'),
    # assenti in Ruby
    F('classification', 'Classificazione', classification, prefetch=['classification']),
    F('file_type', 'Tipo di fascicolo', text('file_type')),
    F('fsc_name', 'Intestatario del fascicolo personale',
      lambda u: blocks(join(show(u.fsc_surname), show(u.fsc_name)))),
    *row_fields(FscOrganizationFormSet, FscNationalityFormSet, FscCodeFormSet, FscOpenFormSet, FscCloseFormSet),
    *row_fields(FeIdentificationFormSet, FeContextFormSet, FeOperaFormSet, FeDesignerFormSet, FeCadastralFormSet,
                FeLandParcelFormSet, FeFractLandParcelFormSet, FeFractEdilParcelFormSet),
    F('iccd_card.group', 'Scheda ICCD', card_pairs('iccd_card', ICCD), prefetch=['iccd_card']),
    F('iccd_authors.group', 'ICCD: autori', iccd_authors, prefetch=['iccd_card__authors']),
    F('iccd_subjects.group', 'ICCD: soggetti', iccd_subjects, prefetch=['iccd_card__iccd_subjects']),
    F('iccd_tech_spec.group', 'ICCD: dati tecnici', card_pairs('iccd_tech_spec', ICCD_TECH),
      prefetch=['iccd_tech_spec']),
    relation('iccd_damages', 'ICCD: stato di conservazione', rows(
        'iccd_damages', lambda r: join(show(r.code), show(r.description), sep=' - '))),
    relation('anagraphics', 'Schede anagrafiche', rows('rel_unit_anagraphics', anagraphic),
             'rel_unit_anagraphics__anagraphic__anag_identifiers'),
    relation('headings', "Voci d'indice", rows('rel_unit_headings', heading), 'rel_unit_headings__heading'),
    relation('digital_objects', 'Oggetti digitali', digital_objects),
]

FIELDS = {'project': PROJECT, 'custodian': CUSTODIAN, 'creator': CREATOR, 'fond': FOND, 'unit': UNIT}


# --- impostazioni -------------------------------------------------------------------------

class Settings:
    """Campi scelti per ogni tipo di scheda; saved è quanto conservato nel profilo dell'utente."""

    def __init__(self, saved=None):
        self.selected, self.captions = {}, {}
        for entity, fields in FIELDS.items():
            chosen = (saved or {}).get(entity)
            self.selected[entity] = [f for f in fields if (f.name in chosen['fields'] if chosen else f.default)]
            self.captions[entity] = chosen['captions'] if chosen else True

    @staticmethod
    def from_post(data):
        """Valori della finestra delle impostazioni, da conservare nel profilo."""
        saved = {}
        for entity, fields in FIELDS.items():
            sent = set(data.getlist(entity))
            saved[entity] = {'fields': [f.name for f in fields if f.name in sent],
                             'captions': f'{entity}_no_captions' not in data}
        return saved

    def tabs(self):
        """Dati per la finestra delle impostazioni."""
        return [{'entity': entity, 'title': ENTITIES[entity][0], 'captions': self.captions[entity],
                 'fields': [(f, f in self.selected[entity]) for f in fields]}
                for entity, fields in FIELDS.items()]


# --- documento ----------------------------------------------------------------------------

class Document:
    """Elementi del report, nell'ordine:

    ('heading', livello, testo, data)   ('field', chiave, etichetta o None, blocchi)
    ('number', testo)                   ('rule',)
    ('unit',) e ('end_unit',)           inizio e fine di un'unità
    """

    def __init__(self, settings, title, date=''):
        self.settings, self.title, self.date = settings, title, date
        self.nodes = []
        self.numbers = {}
        self.numbered = set()

    def heading(self, level, label, date=''):
        self.nodes.append(('heading', level, label, date))

    def rule(self):
        # niente filetti doppi o in testa
        if self.nodes and self.nodes[-1][0] != 'rule':
            self.nodes.append(('rule',))

    def prefetch(self, entity, objects):
        paths = dict.fromkeys(path for f in self.settings.selected[entity] for path in f.prefetch)
        # a blocchi: SQLite limita il numero di valori in una query
        for start in range(0, len(objects) if paths else 0, 1000):
            prefetch_related_objects(objects[start:start + 1000], *paths)

    def fields(self, entity, obj):
        captions, grouped = self.settings.captions[entity], {}
        chosen = self.settings.selected[entity]
        for index, field in enumerate(chosen):
            found = field.read(obj)
            if field.group:
                for key, value in found:
                    if value:
                        grouped.setdefault(key, []).append(f'{field.caption}: {value}' if captions else value)
                if index + 1 < len(chosen) and chosen[index + 1].group == field.group:
                    continue
                found, grouped = items('; '.join(values) for values in grouped.values()), {}
            if found:
                self.nodes.append(('field', f'{entity}_{field.name.split(".")[0]}',
                                   (field.group or field.caption) if captions else None, found))

    def cards(self, entity, objects, label):
        """Titolo di gruppo e schede; restituisce True se ce ne sono."""
        if objects:
            self.prefetch(entity, objects)
            self.heading(2, plural(entity, objects))
            for obj in objects:
                self.heading(3, label(obj))
                self.fields(entity, obj)
        return bool(objects)

    def units(self, fond, tree):
        stack, units = list(reversed(tree.roots[fond.pk])), []
        while stack:
            unit = stack.pop()
            units.append(unit)
            stack.extend(reversed(tree.sub_units[unit.pk]))
        if not units:
            return
        root = fond.root
        if root.pk not in self.numbered:
            self.numbered.add(root.pk)
            self.numbers.update((tree if root.pk in tree.fonds else FondTree([root.pk])).unit_numbers(root))
        self.prefetch('unit', units)
        self.rule()
        self.heading(2, plural('unit', units))
        for unit in units:
            self.nodes.append(('unit',))
            self.nodes.append(('number', self.numbers.get(unit.pk, '')))
            self.heading(3, show(unit.title) or 'Senza titolo')
            self.fields('unit', unit)
            self.nodes.append(('end_unit',))

    def fond_and_units(self, fond):
        """Un complesso nei report per progetto e per conservatore."""
        self.rule()
        self.cards('creator', creators_of(fond), display_name)
        self.rule()
        self.heading(3, show(fond.name) or 'Senza nome')
        self.fields('fond', fond)
        self.units(fond, FondTree([fond.pk]))


def related(manager, target):
    found = (getattr(rel, target) for rel in manager.select_related(target).order_by('pk'))
    return list(dict.fromkeys(obj for obj in found if not getattr(obj, 'trashed', False)))


def creators_of(fond):
    return sorted(related(fond.rel_creator_fonds_fond, 'creator'), key=lambda c: display_name(c).lower())


def custodians_of(fond):
    return sorted(related(fond.rel_custodian_fonds_fond, 'custodian'), key=lambda c: display_name(c).lower())


def inventory(fond, settings):
    """Inventario: il complesso con tutti i suoi livelli e unità, senza il cestino."""
    tree = FondTree([fond.pk])
    doc = Document(settings, show(fond.name) or 'Senza nome', with_date(fond, ''))
    for level in tree.walk():
        doc.rule()
        doc.heading(1, show(level.name) or 'Senza nome', with_date(level, ''))
        for entity, objects, label in (
                ('project', related(level.rel_project_fonds, 'project'), lambda p: show(p.name)),
                ('custodian', custodians_of(level), display_name),
                ('creator', creators_of(level), display_name)):
            if doc.cards(entity, objects, label):
                doc.rule()
        doc.fields('fond', level)
        doc.units(level, tree)
    return doc


def project_report(project, settings):
    doc = Document(settings, show(project.name), project_dates(project))
    doc.heading(1, doc.title, doc.date)
    doc.fields('project', project)
    fonds = related(project.rel_project_fonds, 'fond')
    keepers = {fond.pk: custodians_of(fond) for fond in fonds}
    custodians = dict.fromkeys(c for fond in fonds for c in keepers[fond.pk])
    for custodian in sorted(custodians, key=lambda c: display_name(c).lower()):
        doc.rule()
        doc.cards('custodian', [custodian], display_name)
        held = [fond for fond in fonds if custodian in keepers[fond.pk]]
        doc.heading(2, plural('fond', held))
        for fond in held:
            doc.fond_and_units(fond)
    # Ruby stampava solo i complessi con un conservatore
    alone = [fond for fond in fonds if not keepers[fond.pk]]
    if alone:
        doc.rule()
        doc.heading(2, plural('fond', alone))
        for fond in alone:
            doc.fond_and_units(fond)
    return doc


def custodian_report(custodian, settings):
    doc = Document(settings, display_name(custodian))
    doc.heading(1, doc.title)
    doc.fields('custodian', custodian)
    fonds = related(custodian.rel_custodian_fonds, 'fond')
    projects = list(dict.fromkeys(p for fond in fonds for p in related(fond.rel_project_fonds, 'project')))
    if projects:
        doc.rule()
        doc.cards('project', projects, lambda p: show(p.name))
    if fonds:
        doc.rule()
        doc.heading(2, plural('fond', fonds))
        for fond in fonds:
            doc.fond_and_units(fond)
    return doc


def index_lists():
    """Elenchi della pagina iniziale dei report."""
    from archimista_python.archive.models import Custodian, Project
    custodians = [(c.pk, display_name(c)) for c in Custodian.objects.prefetch_related('custodian_names')]
    return {
        'projects': Project.objects.order_by('name'),
        'custodians': sorted(custodians, key=lambda row: row[1].lower()),
        'fonds': Fond.objects.filter(parent__isnull=True, trashed=False).order_by('sequence_number', 'name'),
    }
