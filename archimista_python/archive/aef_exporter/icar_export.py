"""
Export ICAR-IMPORT: un solo file XML con il complesso scelto (EAD3, con tutti i livelli e le
unità), i conservatori (SCONS2), i produttori, i profili istituzionali e le schede anagrafiche
(EAC-CPF) e le fonti (EAD3). Segue icar-import.xml.builder di Archimista 4, così che anche
quello possa rileggere il file; i campi che lì si perdono usano elementi EAD3 previsti.
"""

import os
import re
from urllib.parse import quote_plus

from django.utils import timezone
from lxml import etree

from archimista_python.archive.models import Anagraphic, BiogHist, Institution, SourceType
from archimista_python.archive.textile import blocks, plain, plain_segments

from .xml_common import (
    PROVIDER, XLINK, XSI, FondTree, Related, blank, clean, coded, date_text, fetch, file_name, full_date, opt,
    person_or_name, split_names, sub, timestamp, token, uri, write_xml,
)

ICAR = 'http://www.san.beniculturali.it/icar-import'
EAD = 'http://ead3.archivists.org/schema/'
SCONS = 'http://www.san.beniculturali.it/scons2'
EAC = 'urn:isbn:1-931666-33-4'
TESAURO = 'http://dati.san.beniculturali.it/SAN/TesauroSAN/'

# elementi con testo e marcatura mescolati: non si indentano all'interno
MIXED = {'p', 'item', 'part', 'physdesc', 'abstract', 'label'}

FOND_LEVELS = {
    'archivio': 'fonds', 'fondo': 'fonds', 'complesso di fondi': 'recordgrp',
    'iperfondo': 'recordgrp', 'subfondo': 'subfonds', 'sezione': 'subfonds',
    'partizione': 'subfonds', 'sottopartizione': 'subfonds', 'parte': 'subfonds',
    'serie': 'series', 'sottoserie': 'subseries', 'sottosottoserie': 'subseries',
}
UNIT_LEVELS = {'registro o altra unità rilegata': 'registro'}
FILE_TYPES = {'fascicolo di edilizia': 'fascicolodiedilizia',
              'fascicolo personale': 'fascicolopersonale'}
SC2_TYPES = {'CARS': 'cartografiastorica', 'D': 'disegnoartistico', 'DT': 'disegnotecnico',
             'F': 'fotografia', 'S': 'stampa'}
EVENT_TYPES = {
    'aggiornamento scheda': 'updated', 'inserimento dati': 'created',
    'integrazione successiva': 'updated', 'prima redazione': 'created',
    'revisione': 'revised', 'rielaborazione': 'revised', 'schedatura': 'created',
}
UNIT_EVENT_TYPES = {'created': 'inserimento', 'updated': 'modifica', 'revised': 'modifica'}
SCONS_EVENT_TYPES = {'created': 'creazione', 'updated': 'modifica', 'revised': 'modifica'}
HEADING_TAGS = {'persona': 'persname', 'famiglia': 'famname', 'ente': 'corpname',
                'toponimo': 'geogname', 'luogo': 'geogname'}
CREATOR_TAGS = {'P': 'persname', 'F': 'famname'}
CREATOR_TYPES = {'P': 'person', 'F': 'family'}
LEGAL_STATUSES = {'PU': 'Pubblico', 'PR': 'Privato', 'EC': 'Ecclesiastico', 'NA': 'Non definito'}
NAME_QUALIFIERS = {'PA': 'parallela', 'AC': 'acronimo'}
CORPORATE_TYPES = {
    'stato': 'statali',
    'regione': 'regione-regione_a_statuto_speciale_sp',
    'ente pubblico territoriale': 'ente_territoriale_minore',
    'ente funzionale territoriale': 'ente_territoriale_minore',
    'ente economico / impresa': 'ente_economico-impresa-studio_professionale_sp',
    'ente di credito, assicurativo, previdenziale':
        'banca-istituto_di_credito-ente_assicurativo-ente_previdenziale',
    'ente di assistenza e beneficenza':
        'opera_pia-istituzione_ed_ente_assistenza_e_beneficenza_ospedale',
    'ente sanitario': 'ente_sanitario-ente_servizi_alla_persona',
    'ente di istruzione e ricerca': 'scuola-ente_di_istruzione',
    'ente di cultura, ricreativo, sportivo, turistico': 'accademia_ente_di_cultura',
    'partito politico, organizzazione sindacale':
        'partito_e_movimento_politico-associazione_politica',
    'ordine professionale, associazione di categoria':
        'arte_ordine_collegio_associazione_di_categoria',
    'ente e associazione della chiesa cattolica': 'ente_culto_cattolico-associazione_cattolica',
    'ente e associazione di culto acattolico':
        'ente_di_culto_acattolico-associazione_acattolica',
    'preunitario': 'organo_e_ufficio_statale_centrale_del_periodo_preunitario',
    'organo giudiziario': 'statali',
    'organo periferico dello stato':
        'organo_e_ufficio_statale_periferico_di_periodo_postunitario',
    'ente ecclesiastico': 'corporazione_religiosa',
}
CUSTODIAN_TYPES = {
    'stato': 'archivio_di_Stato',
    'regione': 'regione-regione_a_statuto_speciale_conservatore',
    'ente pubblico territoriale': 'ente_territoriale',
    'ente funzionale territoriale': 'ente_diverso',
    'ente economico / impresa': 'ente_economico-impresa-studio_professionale_conservatore',
    'ente di credito, assicurativo, previdenziale': 'istituto_di_credito',
    'ente di assistenza e beneficenza':
        'ente_di_assistenza-beneficenza-previdenza-servizi_alla_persona',
    'ente sanitario': 'ente_sanitario',
    'ente di istruzione e ricerca': 'ente_di_cultura-ente_di_ricerca',
    'ente di cultura, ricreativo, sportivo, turistico':
        'ente_ricreativo-sportivo-turistico_conservatore',
    'partito politico, organizzazione sindacale':
        'sindacato-organizzazione_sindacale_conservatore',
    'ordine professionale, associazione di categoria':
        'arte-ordine-collegio-associazione_di_categoria',
    'ente e associazione della chiesa cattolica': 'ente_e_associazione_di_culto_cattolico',
    'ente e associazione di culto acattolico': 'ente_e_associazione_di_culti_acattolici',
    'persona o famiglia': 'persona-famiglia',
}


def ident(prefix, pk):
    return f'{prefix}-{pk:08d}'


def dao_path(dobj):
    """Percorso del file nello zip, come lo cerca l'import di Archimista 4."""
    return f'{token(dobj)}/original{os.path.splitext(file_name(dobj))[1].lower()}'


def event_type(editor):
    return EVENT_TYPES.get((editor.editing_type or '').strip().lower())


# --- testi Textile ------------------------------------------------------------------------

def _append_text(parent, text):
    children = list(parent)
    if children:
        children[-1].tail = (children[-1].tail or '') + text
    else:
        parent.text = (parent.text or '') + text


def _write_segments(parent, segments):
    for segment in segments:
        if isinstance(segment, str):
            _append_text(parent, clean(segment))
        elif segment[0] == 'link':
            sub(parent, 'ref', segment[2], href=uri(segment[1]))
        else:
            _write_segments(sub(parent, 'emph', render=segment[0]), segment[1])


def ead_blocks(parent, text):
    """Testo di una scheda come paragrafi ed elenchi EAD3."""
    for kind, lines in blocks(text):
        if kind == 'p':
            p = sub(parent, 'p')
            for index, segments in enumerate(lines):
                if index:
                    sub(p, 'lb')
                _write_segments(p, segments)
        else:
            attrs = {'numeration': 'decimal'} if kind == 'ordered' else {}
            items = sub(parent, 'list', listtype=kind, **attrs)
            for segments in lines:
                _write_segments(sub(items, 'item'), segments)


def ead_text(parent, tag, text, **attrs):
    if not blank(text):
        ead_blocks(sub(parent, tag, **attrs), text)


def eac_blocks(parent, text):
    """Testo di una scheda in EAC-CPF, che non ha i collegamenti: diventano "testo (url)"."""
    for kind, lines in blocks(text):
        if kind == 'p':
            sub(parent, 'p', '\n'.join(plain_segments(line) for line in lines))
        else:
            items = sub(parent, 'list')
            for line in lines:
                sub(items, 'item', plain_segments(line))


def simple(parent, tag, text, **attrs):
    """Elemento con un solo paragrafo."""
    if not blank(text):
        sub(sub(parent, tag, **attrs), 'p', text)


def table(parent, tag, localtype, pairs):
    """Coppie valore/nota come elenco di definizioni."""
    pairs = [(a, b) for a, b in pairs if not (blank(a) and blank(b))]
    if pairs:
        rows = sub(sub(parent, tag, localtype=localtype), 'list', listtype='deflist')
        for label, item in pairs:
            row = sub(rows, 'defitem')
            sub(row, 'label', '' if blank(label) else label)
            sub(row, 'item', '' if blank(item) else item)


# --- EAD3: complessi e unità --------------------------------------------------------------

def dates(did, events):
    for event in events:
        if not (full_date(event) or event.note):
            continue
        dateset = sub(sub(did, 'unitdatestructured'), 'dateset')
        start = (event.start_date_from, event.start_date_to)
        end = (event.end_date_from, event.end_date_to)
        if start == end or not (any(end) or date_text(event, 'end')):
            _date(dateset, 'datesingle', event, 'start')
        else:
            span = sub(dateset, 'daterange')
            _date(span, 'fromdate', event, 'start')
            _date(span, 'todate', event, 'end')
        # dateset vuole almeno due date: la nota c'è sempre, come in Archimista 4
        sub(dateset, 'datesingle', event.note or '', localtype='noteAllaData')
        opt(dateset, 'datesingle', event.start_date_place, localtype='luogoIniziale')
        opt(dateset, 'datesingle', event.end_date_place, localtype='luogoFinale')


def _date(parent, tag, event, side):
    first, last = getattr(event, f'{side}_date_from'), getattr(event, f'{side}_date_to')
    first, last = first or last, last or first
    if first == last:
        attrs = {'standarddate': first}
    else:
        attrs = {'notbefore': first, 'notafter': last}
    sub(parent, tag, date_text(event, side) or (event.legacy_display_date or ''), **attrs)


def editors(parent, rows, types):
    if not rows:
        return
    box = sub(parent, 'processinfo', localtype='compilatori')
    for editor in rows:
        p = sub(sub(box, 'processinfo', localtype='compilatore'), 'p')
        person = sub(p, 'persname')
        sub(person, 'part', editor.name or '', localtype='compilatore')
        opt(person, 'part', editor.qualifier, localtype='qualifica')
        kind = event_type(editor)
        sub(person, 'part', types.get(kind, kind) or 'unknown', localtype='tipoIntervento')
        opt(person, 'part', editor.editing_type, localtype='descrizioneIntervento')
        if editor.edited_at:
            sub(p, 'date', editor.edited_at.isoformat(), localtype='dataIntervento')


def headings(parent, rows):
    rows = [h for h in rows if not blank(h.name)]
    if rows:
        box = sub(parent, 'controlaccess')
        for heading in rows:
            kind = (heading.heading_type or '').strip().lower()
            entry = sub(box, HEADING_TAGS.get(kind, 'subject'))
            sub(entry, 'part', heading.name)
            opt(entry, 'part', heading.dates, localtype='estremiCronologici')
            opt(entry, 'part', heading.qualifier, localtype='qualifica')


def daos(did, rows):
    for dobj in rows:
        mime = dobj.asset_content_type
        dao = sub(did, 'dao', daotype='derived', id=ident('OD', dobj.pk), href=dao_path(dobj),
                  linkrole=uri(mime) if mime else None, label=dobj.title)
        simple(dao, 'descriptivenote', plain(dobj.description))


def languages(did, rows):
    codes = [row.code.strip() for row in rows if not blank(row.code)]
    if codes:
        box = sub(did, 'langmaterial')
        for code in codes:
            sub(box, 'language', langcode=code if re.fullmatch(r'[\w\-]+', code) else None, label=code)


def conditions(parent, obj):
    for tag, field in (('accessrestrict', 'access_condition'), ('userestrict', 'use_condition')):
        simple(parent, tag, coded(obj, field))
        ead_text(parent, tag, getattr(obj, f'{field}_note'))
    simple(parent, 'phystech', coded(obj, 'preservation'), localtype='statoConservazione')
    ead_text(parent, 'phystech', obj.preservation_note, localtype='noteConservazione')


def source_relation(source):
    return 'BIBTEXT' if source.source_type_code == 1 else 'FONTETEXT'


def source_title(source):
    return source.title or source.short_title or source.author or 'Senza titolo'


def relation(parent, kind, entry, localtype=None, **attrs):
    box = sub(parent, 'relation', relationtype=kind, **attrs)
    sub(box, 'relationentry', entry, localtype=localtype)
    return box


def urls(parent, rows):
    for row in rows:
        if not blank(row.url):
            relation(parent, 'otherrelationtype', row.note or row.url, otherrelationtype='URL',
                     href=uri(row.url))


class Exporter:
    def __init__(self, selection):
        self.data = selection
        self.tree = selection.tree
        self.now = timezone.localtime()
        self.numbers = {}

    # --- involucro -----------------------------------------------------------------------

    def build(self):
        root = etree.Element(f'{{{ICAR}}}icar-import', nsmap={
            'icar-import': ICAR, 'xlink': XLINK, 'xsi': XSI})
        root.set(f'{{{XSI}}}schemaLocation',
                 f'{ICAR} http://www.san.beniculturali.it/tracciato/icar-import.xsd')
        header = sub(root, 'header')
        sub(header, 'systemId', PROVIDER)
        sub(header, 'systemTitle', PROVIDER)
        event = sub(header, 'event', eventType='creation', eventDate=timestamp(self.now))
        sub(event, 'agent', 'Archimista', agentType='software')
        description = sub(header, 'fileDesc')
        sub(description, 'title', 'Export da Archimista a ICAR-IMPORT')
        sub(description, 'date', timestamp(self.now))

        self.records = sub(root, 'listRecords')
        for top in self.tree.tops:
            self.fond_record(top)
        for custodian in self.data.custodians:
            self.custodian(custodian)
        for creator in self.data.creators:
            self.creator(creator)
        self.institutions()
        self.anagraphics()
        for source in self.data.sources:
            self.source(source)
        return root

    def record(self, kind, prefix, obj, namespace, tag):
        record = sub(self.records, 'record')
        header = sub(record, 'recordHeader', action='insert', groupEad='single', type=kind)
        sub(header, 'id', ident(prefix, obj.pk))
        sub(header, 'lastUpdate', timestamp(obj.updated_at))
        body = sub(record, 'recordBody')
        return etree.SubElement(body, f'{{{namespace}}}{tag}', nsmap={None: namespace})

    # --- complessi -----------------------------------------------------------------------

    @staticmethod
    def level(fond):
        kind = coded(fond, 'fond_type')
        if not kind:
            return {'level': 'fonds' if fond.parent_id is None else 'subfonds'}
        level = FOND_LEVELS.get(kind.lower())
        return {'level': level} if level else {'level': 'otherlevel', 'otherlevel': kind}

    def ead_control(self, ead, prefix, obj, title):
        control = sub(ead, 'control', repositoryencoding='iso15511', countryencoding='iso3166-1',
                      dateencoding='iso8601', scriptencoding='iso15924', langencoding='iso639-2b',
                      relatedencoding='ISAD(G)')
        sub(control, 'recordid', ident(prefix, obj.pk))
        filedesc = sub(control, 'filedesc')
        sub(sub(filedesc, 'titlestmt'), 'titleproper', title)
        sub(control, 'maintenancestatus', value='new')
        sub(control, 'publicationstatus', value='published')
        sub(sub(control, 'maintenanceagency'), 'agencyname', PROVIDER)
        language = sub(control, 'languagedeclaration')
        sub(language, 'language', langcode='ita')
        sub(language, 'script', scriptcode='Latn')
        sub(sub(control, 'conventiondeclaration'), 'citation', 'SAN')
        # l'evento con l'agente vuoto è quello che Archimista 4 riconosce e salta
        event = sub(sub(control, 'maintenancehistory'), 'maintenanceevent')
        sub(event, 'eventtype', value='created')
        sub(event, 'eventdatetime', '')
        sub(event, 'agenttype', value='human')
        sub(event, 'agent', '')
        return control, filedesc

    def fond_record(self, top):
        self.number_units(self.data.root_of(top))
        ead = self.record('ead3', 'CA', top, EAD, 'ead')
        parents = []
        fond = top
        while fond.parent_id in self.data.upper:
            fond = self.data.upper[fond.parent_id]
            parents.insert(0, fond)
        self.ead_control(ead, 'CA', top, top.name or 'Senza nome')
        # esportando una parte, i complessi superiori compaiono solo con codice e nome
        element = None
        for fond in parents:
            element = self.component(element, ead, fond)
            did = sub(element, 'did')
            sub(did, 'unitid', ident('CA', fond.pk), identifier=ident('CA', fond.pk))
            sub(did, 'unittitle', fond.name or 'Senza nome', localtype='denominazione')
        stack = [(top, self.component(element, ead, top))]
        while stack:
            fond, element = stack.pop()
            self.fond(element, fond)
            units, children = self.tree.roots[fond.pk], self.tree.children[fond.pk]
            if not (units or children):
                continue
            target = element
            if etree.QName(element).localname == 'archdesc':
                target = sub(element, 'dsc')
            for previous, unit in zip([None] + units, units):
                self.unit(target, unit, previous)
            pending = [(child, sub(target, 'c', **self.level(child))) for child in children]
            stack.extend(reversed(pending))

    def component(self, parent, ead, fond):
        if parent is None:
            return sub(ead, 'archdesc', **self.level(fond))
        if etree.QName(parent).localname == 'archdesc':
            parent = sub(parent, 'dsc')
        return sub(parent, 'c', **self.level(fond))

    def fond(self, element, fond):
        rows = lambda name: self.data.fond_rows.rows(name, fond.pk)
        linked = lambda through, target: self.data.fond_rows.linked(through, target, fond.pk)
        did = sub(element, 'did')
        code = ident('CA', fond.pk)
        sub(did, 'unitid', code, identifier=code)
        for row in rows('fond_identifiers'):
            opt(did, 'unitid', row.identifier, localtype=row.identifier_source or 'altro',
                identifier=row.identifier, label=row.note)
        sub(did, 'unittitle', fond.name or 'Senza nome', localtype='denominazione')
        for row in rows('fond_names'):
            opt(did, 'unittitle', row.name, localtype='altreDenominazioni', label=row.note)
        opt(did, 'abstract', plain(fond.abstract))
        if fond.length is not None or not blank(fond.extent):
            box = sub(did, 'physdescstructured', physdescstructuredtype='spaceoccupied',
                      coverage='whole')
            sub(box, 'quantity', '' if fond.length is None else f'{fond.length:g}')
            sub(box, 'unittype', '' if fond.length is None else 'ml')
            simple(box, 'descriptivenote', plain(fond.extent))
        for custodian in linked('rel_custodian_fonds_fond', 'custodian'):
            box = sub(did, 'repository')
            sub(sub(box, 'corpname', identifier=ident('SC', custodian.pk)), 'part',
                self.data.name_of(custodian))
            buildings = self.data.custodian_rows.rows('custodian_buildings', custodian.pk)
            address = ', '.join(p.strip() for b in buildings[:1]
                                for p in (b.address, b.postcode, b.city) if not blank(p))
            if address:
                sub(sub(box, 'address'), 'addressline', address)
        creators = linked('rel_creator_fonds_fond', 'creator')
        if creators:
            box = sub(did, 'origination')
            for creator in creators:
                tag = CREATOR_TAGS.get(creator.creator_type, 'corpname')
                sub(sub(box, tag, identifier=ident('SP', creator.pk)), 'part',
                    self.data.name_of(creator))
        dates(did, self.data.fond_rows.events(fond.pk))
        languages(did, rows('fond_langs'))
        daos(did, self.data.fond_rows.digital_objects(fond.pk))

        for row in self.data.fond_rows.generic(BiogHist, fond.pk):
            for text in (row.abstract, row.body, row.note):
                ead_text(element, 'bioghist', text)
        ead_text(element, 'custodhist', fond.history)
        ead_text(element, 'scopecontent', fond.description)
        ead_text(element, 'arrangement', fond.arrangement_note)
        conditions(element, fond)
        ead_text(element, 'relatedmaterial', fond.related_materials)
        simple(element, 'odd', fond.type_materials, localtype='tipologieMateriali')
        simple(element, 'odd', coded(fond, 'description_type'), localtype='tipoDescrizione')
        ead_text(element, 'odd', fond.note, localtype='note')
        for row in rows('fond_owners'):
            simple(element, 'odd', row.owner, localtype='proprietario')
        simple(element, 'processinfo', 'Pubblicata' if fond.published else 'Non pubblicata')
        editors(element, rows('fond_editors'), {})
        forms = linked('rel_fond_document_forms', 'document_form')
        if forms:
            box = sub(element, 'controlaccess')
            for form in forms:
                entry = sub(box, 'genreform')
                sub(entry, 'part', form.name or '', localtype='denominazione')
                opt(entry, 'part', plain(form.description), localtype='descrizione')
                opt(entry, 'part', form.note, localtype='note')
                for editor in form.document_form_editors.all():
                    opt(entry, 'part', ', '.join(
                        str(v).strip() for v in (editor.name, editor.qualifier, editor.editing_type,
                                                 editor.edited_at) if not blank(v)),
                        localtype='compilatore')
        headings(element, linked('rel_fond_headings', 'heading'))

        relations = sub(element, 'relations')
        for source in linked('rel_fond_sources', 'source'):
            relation(relations, 'resourcerelation', source_title(source),
                     href=ident('SR', source.pk))
        for project in linked('rel_project_fonds', 'project'):
            relation(relations, 'otherrelationtype', project.name or '',
                     otherrelationtype='PROGETTO')
        urls(relations, rows('fond_urls'))
        if not len(relations):
            element.remove(relations)

    # --- unità ---------------------------------------------------------------------------

    def number_units(self, root):
        """Numero di ordinamento gerarchico (3, 3.1, 3.1.2), continuo su tutto il fondo."""
        if root.pk in self.tree.fonds:
            tree = self.tree
        else:
            tree = FondTree([root.pk])
        start = [t for t in tree.tops if t.pk == root.pk] or [root]
        stack, order = list(start), []
        while stack:
            fond = stack.pop()
            order.append(fond)
            stack.extend(reversed(tree.children[fond.pk]))
        units = [unit for fond in order for unit in tree.roots[fond.pk]]
        pending = [(unit, str(index)) for index, unit in enumerate(units, 1)]
        while pending:
            unit, number = pending.pop()
            self.numbers[unit.pk] = number
            pending.extend((child, f'{number}.{index}')
                           for index, child in enumerate(tree.sub_units[unit.pk], 1))

    @staticmethod
    def unit_level(unit):
        kind = (coded(unit, 'unit_type') or '').lower()
        file_type = FILE_TYPES.get((unit.file_type or '').strip().lower())
        other = (UNIT_LEVELS.get(kind) or file_type
                 or SC2_TYPES.get((unit.sc2_tsk or '').strip().upper()))
        if other:
            return {'level': 'file', 'otherlevel': other}
        if kind == 'unità documentaria':
            return {'level': 'item'}
        # "otherlevel" da solo indicherebbe un complesso: un'unità resta "file"
        return {'level': 'file', 'otherlevel': None if kind.startswith('fascicolo')
                else kind or 'nonIndicata'}

    def unit(self, parent, unit, previous=None):
        rows = lambda name: self.data.unit_rows.rows(name, unit.pk)
        linked = lambda through, target: self.data.unit_rows.linked(through, target, unit.pk)
        element = sub(parent, 'c', **self.unit_level(unit))
        did = sub(element, 'did')
        code = ident('UA', unit.pk)
        sub(did, 'unitid', code, identifier=code)

        def unitid(value, localtype, **attrs):
            opt(did, 'unitid', value if value is None else str(value), localtype=localtype, **attrs)

        unitid(self.numbers.get(unit.pk), 'numeroOrdinamento')
        unitid(unit.tmp_reference_number, 'segnaturaProvvisoriaNumero')
        unitid(unit.tmp_reference_string, 'segnaturaProvvisoriaTesto')
        unitid(unit.folder_number, 'busta')
        unitid(unit.file_number, 'numFascicolo')
        unitid(unit.reference_number, 'segnaturaAttuale')
        unitid(unit.sort_letter, 'ordinamentoLettera')
        unitid(unit.sort_number, 'ordinamentoNumero')
        if unit.classification_id:
            unitid(unit.classification.code or unit.classification.name, 'titolario',
                   label=unit.classification.name)
        for row in rows('unit_other_reference_numbers'):
            unitid(row.other_reference_number, 'altraSegnatura', label=row.qualifier,
                   altrender=row.note)
        for row in rows('unit_identifiers'):
            unitid(row.identifier, row.identifier_source or 'altro', identifier=row.identifier,
                   label=row.note)
        for context in rows('fe_contexts'):
            unitid(context.classification, 'classificazione')
            unitid(context.number, 'fascicolo')
            unitid(context.sub_number, 'subfascicolo')
        for row in rows('fe_identifications'):
            unitid(row.code, 'codice')
            unitid(row.category, 'categoria')
            unitid(row.identification_class, 'classe')
            unitid(row.file_year, 'anno')

        sub(did, 'unittitle', unit.title or 'Senza titolo', localtype='denominazione')
        if unit.given_title:
            sub(did, 'unittitle', unit.title or 'Senza titolo', localtype='titoloAttribuito')
        dates(did, self.data.unit_rows.events(unit.pk))

        physical_type, medium = coded(unit, 'physical_type'), coded(unit, 'medium')
        if physical_type or medium or not blank(unit.extent):
            box = sub(did, 'physdescstructured', physdescstructuredtype='materialtype',
                      coverage='whole')
            sub(box, 'quantity', unit.extent or '')
            sub(box, 'unittype', physical_type or '')
            opt(box, 'physfacet', medium, localtype='Supporto')
        opt(did, 'physdesc', plain(unit.physical_description))
        card = next(iter(rows('sc2_card')), None)
        self.sc2_physical(did, card, rows)
        if not (blank(unit.physical_container_title) and blank(unit.physical_container_type)
                and blank(unit.physical_container_number)):
            sub(did, 'container', unit.physical_container_title or '',
                localtype=unit.physical_container_type, containerid=unit.physical_container_number)
        languages(did, rows('unit_langs'))
        daos(did, self.data.unit_rows.digital_objects(unit.pk))

        ead_text(element, 'scopecontent', unit.content)
        conditions(element, unit)
        ead_text(element, 'phystech', unit.restoration, localtype='restauro')
        table(element, 'phystech', 'danni', ((r.code, r.note) for r in rows('unit_damages')))
        ead_text(element, 'processinfo', unit.arrangement_note, localtype='notaDellArchivista')
        editors(element, rows('unit_editors'), UNIT_EVENT_TYPES)
        ead_text(element, 'odd', unit.note, localtype='note')
        self.personal_file(element, unit, rows)
        self.sc2(element, card, rows)
        self.iccd(element, rows)
        headings(element, linked('rel_unit_headings', 'heading'))
        self.building_file(element, unit, rows)
        ead_text(element, 'relatedmaterial', unit.related_materials,
                 localtype='documentazioneCollegata')

        relations = sub(element, 'relations')
        for source in linked('rel_unit_sources', 'source'):
            relation(relations, 'otherrelationtype', source_title(source),
                     otherrelationtype=source_relation(source), href=ident('SR', source.pk))
        urls(relations, rows('unit_urls'))
        for person in linked('rel_unit_anagraphics', 'anagraphic'):
            box = relation(relations, 'otherrelationtype', self.full_name(person),
                           localtype='denominazione', otherrelationtype='INDICE')
            sub(box, 'relationentry', ident('SA', person.pk), localtype='identificativo')
        children = self.tree.sub_units[unit.pk]
        is_child = '.' in self.numbers.get(unit.pk, '')
        relation(relations, 'resourcerelation',
                 ident('UA', unit.parent_id) if is_child else ident('CA', unit.fond_id),
                 localtype='ComplArchSup')
        if previous:
            relation(relations, 'resourcerelation', ident('UA', previous.pk),
                     localtype='ComplArchPrec')
        before = None
        for child in children:
            self.unit(element, child, before)
            before = child

    @staticmethod
    def full_name(person):
        return ' '.join(p.strip() for p in (person.name, person.surname) if not blank(p))

    @staticmethod
    def sc2_physical(did, card, rows):
        facets = [('Tecnica', r.mtct) for r in rows('sc2_techniques')]
        scales = [r.sca for r in rows('sc2_scales')]
        place = None
        if card:
            place = card.lrc
            facets.append(('Esecuzione', card.mtce))
            if not blank(card.sca) and card.sca not in scales:
                scales.append(card.sca)
        facets += [('Scala', scale) for scale in scales]
        if card:
            facets += [('Tiporappresentazione', card.sdtt), ('Sottotiporappresentazione', card.sdts),
                       ('altezza', card.misa), ('larghezza', card.misl), ('Orientamento', card.ort)]
        facets = [(kind, value) for kind, value in facets if not blank(value)]
        if not facets and blank(place):
            return
        box = sub(did, 'physdescstructured', physdescstructuredtype='materialtype', coverage='whole')
        sub(box, 'quantity', '')
        sub(box, 'unittype', '')
        for kind, value in facets:
            sub(box, 'physfacet', value, localtype=kind)
        if not blank(place):
            p = sub(sub(box, 'descriptivenote'), 'p')
            sub(sub(p, 'geogname', localtype='Luogorappresentato'), 'part', place)

    @staticmethod
    def sc2(element, card, rows):
        for row in rows('sc2_textual_elements'):
            simple(element, 'odd', row.isri, localtype='ElementiTestuali')
        for row in rows('sc2_visual_elements'):
            simple(element, 'odd', row.stmd, localtype='ElementiFigurati')
        if card:
            simple(element, 'odd', card.dpgf, localtype='NumeroTavola')
            simple(element, 'odd', card.lrd, localtype='DataRappresentazione')
        box = sub(element, 'controlaccess')
        if card and not blank(card.sgti):
            sub(sub(box, 'subject', localtype='Soggetto'), 'part', card.sgti)

        def name(kind, parts):
            parts = [(localtype, value) for localtype, value in parts if not blank(value)]
            if parts:
                entry = sub(box, 'name', relator=kind, localtype=kind)
                for localtype, value in parts:
                    sub(entry, 'part', value, localtype=localtype)

        for author in rows('sc2_authors'):
            name('Autore', [('Ruolo', author.autr), ('Autore', author.autn),
                            ('DatiAnagrafici', author.auta)]
                 + [('Attribuzione', r.autm) for r in author.sc2_attribution_reasons.all()])
        commissions = rows('sc2_commissions')
        for commission in commissions:
            name('Committente', [('Committente', n.cmmn)
                                 for n in commission.sc2_commission_names.all()]
                 + [('notecommittenza', commission.cmmc),
                    ('numerocommessa', card.cmmr if card else None)])
        if card and not commissions:
            name('Committente', [('numerocommessa', card.cmmr)])
        if not len(box):
            element.remove(box)

    @staticmethod
    def iccd(element, rows):
        """Scheda ICCD: elenchi campo/valore, perché EAD3 non ha elementi corrispondenti."""
        def fields(obj, names):
            return [(name, getattr(obj, name)) for name in names if not blank(getattr(obj, name))]

        for card in rows('iccd_card'):
            table(element, 'odd', 'iccd_scheda',
                  fields(card, ('denomination', 'object_type', 'category', 'age_century', 'esc', 'sgtd',
                                'utf', 'uto', 'pvc', 'ldcn', 'ldcu', 'ldcm')))
            table(element, 'odd', 'iccd_soggetti',
                  ((r.subject_type, r.subject) for r in card.iccd_subjects.all()))
            for author in card.authors.all():
                table(element, 'odd', 'iccd_autore', fields(author, ('name', 'role', 'autm', 'biography')))
        for spec in rows('iccd_tech_spec'):
            table(element, 'odd', 'iccd_dati_tecnici',
                  fields(spec, ('mtcm', 'mtct', 'mtc', 'mtx', 'misa', 'misl', 'misp', 'miss', 'misu')))
        table(element, 'odd', 'iccd_danni', ((r.code, r.description) for r in rows('iccd_damages')))

    @staticmethod
    def personal_file(element, unit, rows):
        """Fascicolo personale."""
        table(element, 'odd', 'intestatario', [(unit.fsc_surname, unit.fsc_name)])
        for name, field in (('codes', 'code'), ('opens', 'open'), ('closes', 'close')):
            table(element, 'odd', f'fsc_{name}',
                  ((getattr(r, field), r.note) for r in rows(f'fsc_{name}')))
        for row in rows('fsc_organizations'):
            simple(element, 'odd', row.organization, localtype='fsc_organizations')
        for row in rows('fsc_nationalities'):
            simple(element, 'odd', row.nationality, localtype='fsc_nationalities')

    @staticmethod
    def building_file(element, unit, rows):
        """Fascicolo di edilizia."""
        ref = etree.Element(f'{{{EAD}}}archref')

        def part(tag, value, localtype=None, **attrs):
            if not blank(value):
                sub(sub(ref, tag, **attrs), 'part', value, localtype=localtype)

        def number(value, localtype):
            if not blank(value):
                sub(ref, 'num', value, localtype=localtype)

        def date(value, localtype):
            if value:
                text = value.isoformat() if hasattr(value, 'isoformat') else str(value)
                sub(ref, 'date', text, localtype=localtype, normal=text)

        contexts = rows('fe_contexts')
        if contexts:
            part('title', plain(unit.content), 'contenuto')
        for row in contexts:
            part('persname', row.applicant, relator='richiedente')
            part('title', row.request, 'oggettoLicenza')
            number(row.license_number, 'numeroLicenza')
            date(row.license_year, 'annoLicenza')
            date(row.license_date, 'dataLicenza')
            number(row.protocol_number, 'numeroProtocolloSezionale')
            number(row.habitability_number, 'numeroAbitabilita')
            date(row.habitability_year, 'annoAbitabilita')
            date(row.habitability_date, 'dataAbitabilita')
        for row in rows('fe_operas'):
            sub(ref, 'abbr', 'S' if row.is_present else 'N',
                expan='fascicoloPresente' if row.is_present else 'fascicoloMancante')
            if not blank(row.status):
                approved = row.status.strip().lower() in ('approved', 'approvato')
                sub(ref, 'abbr', 'SI' if approved else 'NO',
                    expan='approvato' if approved else 'respinto')
            if not (blank(row.building_name) and blank(row.building_type)):
                entry = sub(ref, 'subject')
                opt(entry, 'part', row.building_name, localtype='denominazioneEdificio')
                opt(entry, 'part', row.building_type, localtype='tipoEdificio')
            place = [('nomeLuogo', row.place_name), ('numeroCivico', row.house_number),
                     ('quartiere', row.district)]
            place = [(kind, value) for kind, value in place if not blank(value)]
            if place:
                entry = sub(ref, 'geogname', relator=row.place_type)
                for kind, value in place:
                    sub(entry, 'part', value, localtype=kind)
        for row in rows('fe_designers'):
            if not (blank(row.designer_name) and blank(row.designer_role)):
                entry = sub(ref, 'persname', relator='progettista')
                sub(entry, 'part', row.designer_name or '')
                opt(entry, 'part', row.designer_role, localtype='ruoloProgettista')
        for row in rows('fe_cadastrals'):
            place = [('codiceVia', row.way_code), ('comuneCatastale', row.cadastral_municipality),
                     ('numero', row.municipality_code)]
            place = [(kind, value) for kind, value in place if not blank(value)]
            if place:
                entry = sub(ref, 'geogname', localtype='datiCatastali')
                for kind, value in place:
                    sub(entry, 'part', value, localtype=kind)
            number(row.paper_code, 'foglio')
        for row in rows('fe_land_parcels'):
            number(row.land_parcel_number, 'numeroParticellaFondiaria')
        for row in rows('fe_fract_land_parcels'):
            number(row.fract_land_parcel_number, 'numeroFrazionamentoParticellaFondiaria')
            number(row.edil_parcel_number, 'numeroParticellaEdilizia')
        for row in rows('fe_fract_edil_parcels'):
            number(row.fract_edil_parcel_number, 'numeroFrazionamentoParticellaEdilizia')
            number(row.material_portion, 'porzioneMateriale')
        if len(ref):
            sub(element, 'relatedmaterial', localtype='fascicoloEdilizia').append(ref)

    # --- conservatori (SCONS2) -----------------------------------------------------------

    def custodian(self, custodian):
        rows = lambda name: self.data.custodian_rows.rows(name, custodian.pk)
        code = ident('SC', custodian.pk)
        root = self.record('scons', 'SC', custodian, SCONS, 'scons')
        info = sub(root, 'info')
        for editor in rows('custodian_editors'):
            when = editor.edited_at or editor.created_at
            event = sub(info, 'evento', tipoEvento=SCONS_EVENT_TYPES.get(event_type(editor), 'altro'),
                        dataEvento=when.strftime('%Y-%m-%dT%H:%M:%S'), tipologia=editor.editing_type)
            agent = sub(event, 'agente', tipo='persona')
            sub(agent, 'denominazione', ', '.join(
                p.strip() for p in (editor.name, editor.qualifier) if not blank(p)))
        if not len(info):
            root.remove(info)

        ids = sub(root, 'identificativi')
        sub(ids, 'identificativosistema', PROVIDER)
        sub(ids, 'identificativo', code, tipo=PROVIDER)
        for row in rows('custodian_identifiers'):
            opt(ids, 'altroidentificativo', row.identifier, tipo=row.identifier_source or 'altro')
        name, others = split_names(rows('custodian_names'))
        sub(root, 'denominazione', name, qualifica='principale')
        for other in others:
            kind = NAME_QUALIFIERS.get((other.qualifier or '').strip().upper(), 'altraDenominazione')
            note = (other.note or '').strip().lower()
            language = re.search(r'(?:codice lingua: )?\b([a-z]{3})\Z', note)
            sub(root, 'denominazione', person_or_name(other), qualifica=kind,
                lingua=(language[1] if language else 'nnn') if kind == 'parallela' else None)
        kind = custodian.custodian_type.custodian_type if custodian.custodian_type else None
        mapped = CUSTODIAN_TYPES.get((kind or '').strip().lower())
        sub(root, 'tipologia', f'TesauroSAN/{mapped}' if mapped else kind or 'altro')
        self.locations(root, custodian, name, rows)

        labelled = [
            ('Struttura amministrativa', custodian.administrative_structure),
            ('Politiche di acquisizione', custodian.collecting_policies),
            ('Patrimonio', custodian.holdings),
            ('Proprietà', '\n'.join(filter(None, [custodian.owner]
                                           + [r.owner for r in rows('custodian_owners')]))),
            ('Referente', custodian.contact_person),
            ('Date', '\n'.join(filter(None, (
                ', '.join(p.strip() for p in (full_date(e), e.start_date_place, e.end_date_place, e.note)
                          if not blank(p))
                for e in self.data.custodian_rows.events(custodian.pk))))),
            ('Note agli identificativi', '\n'.join(
                f'{r.identifier or ""}: {r.note}' for r in rows('custodian_identifiers')
                if not blank(r.note))),
        ]
        text = [plain(custodian.history)] if not blank(custodian.history) else []
        for row in self.data.custodian_rows.generic(BiogHist, custodian.pk):
            text += [plain(v) for v in (row.abstract, row.body, row.note) if not blank(v)]
        text += [f'{label}: {plain(value)}' for label, value in labelled if not blank(value)]
        opt(root, 'descrizione', '\n\n'.join(text))
        opt(root, 'servizi', plain(custodian.services))

        relations = sub(root, 'relazioni')
        for row in rows('custodian_urls'):
            if not blank(row.url):
                sub(relations, 'relazione', row.note or row.url, tipo='URL', href=uri(row.url))
        for source in self.data.custodian_rows.linked('rel_custodian_sources', 'source', custodian.pk):
            sub(relations, 'relazione', source_title(source), tipo=source_relation(source),
                href=ident('SR', source.pk))
        for fond in self.data.custodian_rows.linked('rel_custodian_fonds', 'fond', custodian.pk):
            if fond.pk in self.tree.fonds or fond.pk in self.data.upper:
                sub(relations, 'relazione', ident('CA', fond.pk), tipo='COMPL')
        for dobj in self.data.custodian_rows.digital_objects(custodian.pk):
            sub(relations, 'relazione', dobj.title or file_name(dobj), tipo='URL',
                href=dao_path(dobj), label='oggettoDigitale')

    @staticmethod
    def locations(root, custodian, name, rows):
        buildings, contacts = rows('custodian_buildings'), rows('custodian_contacts')
        contacts = [c for c in contacts if not blank(c.contact)]
        if not (buildings or contacts or not blank(custodian.accessibility)):
            return
        box = sub(root, 'localizzazioni')
        private = 'N' if custodian.legal_status == 'PU' else 'S'
        for index, building in enumerate(buildings or [None]):
            kind = (building.custodian_building_type or '').lower() if building else ''
            place = sub(box, 'localizzazione',
                        identificativo=str(building.pk) if building else ident('SC', custodian.pk),
                        principale='N' if index else 'S',
                        consultazione='S' if 'consultazione' in kind else 'N', privato=private)
            sub(place, 'denominazione', (building and building.name) or name)
            address = sub(place, 'indirizzo')
            if building:
                rest = [building.description]
                attrs = {'denominazioneStradale': building.address}
                country = (building.country or '').strip()
                if country.lower() in ('', 'italia', 'it', 'italy', 'ita'):
                    attrs['paese'] = 'ITA'
                elif re.fullmatch('[A-Za-z]{3}', country):
                    attrs['paese'] = country.upper()
                else:
                    rest.append(country)
                for key, value, pattern in (('cap', building.postcode, r'\d{5}'),
                                            ('provincia', building.state, '[A-Za-z]{2}')):
                    if re.fullmatch(pattern, (value or '').strip()):
                        attrs[key] = value.strip()
                    else:
                        rest.append(value)
                address.text = clean(', '.join(p.strip() for p in rest if not blank(p))) or None
                for key, value in attrs.items():
                    if not blank(value):
                        address.set(key, clean(value))
            address.set('comune', clean((building and building.city) or ''))
            if index:
                continue
            for contact in contacts:
                sub(place, 'contatto', contact.contact, tipo=contact_type(contact.contact_type),
                    label=contact.contact_note)
            opt(place, 'orario', plain(custodian.accessibility))

    # --- EAC-CPF: produttori, profili istituzionali, schede anagrafiche --------------------

    def eac_control(self, eac, code, others=(), rows=()):
        control = sub(eac, 'control')
        sub(control, 'recordId', code)
        for value, kind in others:
            opt(control, 'otherRecordId', value, localType=quote_plus(kind or 'altro'))
        sub(control, 'maintenanceStatus', 'new')
        sub(control, 'publicationStatus', 'approved')
        sub(sub(control, 'maintenanceAgency'), 'agencyName', PROVIDER)
        language = sub(control, 'languageDeclaration')
        sub(language, 'language', 'Italian', languageCode='ita')
        sub(language, 'script', 'Latin', scriptCode='Latn')
        for citation in (f'{TESAURO}Tipo_luogo_CPF', f'{TESAURO}natura_giuridica_ente',
                         f'{TESAURO}sottotipologia_ente', 'ISO 639-2', 'ISO 8601', 'ISO 15924',
                         'NIERA', 'ISAAR(CPF)'):
            sub(sub(control, 'conventionDeclaration'), 'citation', citation)
        history = sub(control, 'maintenanceHistory')
        event = sub(history, 'maintenanceEvent')
        for tag, value in (('eventType', 'created'), ('eventDateTime', ''),
                           ('agentType', 'human'), ('agent', '')):
            sub(event, tag, value)
        for editor in rows:
            event = sub(history, 'maintenanceEvent')
            sub(event, 'eventType', event_type(editor) or 'updated')
            when = f'{editor.edited_at.isoformat()}T00:00:00' if editor.edited_at else ''
            sub(event, 'eventDateTime', when, standardDateTime=when)
            sub(event, 'agentType', 'human')
            sub(event, 'agent', editor.name or '')
            # Archimista 4 legge la prima descrizione come qualifica
            if not (blank(editor.qualifier) and blank(editor.editing_type)):
                sub(event, 'eventDescription', editor.qualifier or '')
                opt(event, 'eventDescription', editor.editing_type)

    @staticmethod
    def eac_place(description, role, place):
        if not blank(place):
            box = sub(description, 'place')
            sub(box, 'placeRole', f'TesauroSAN/{role}',
                vocabularySource=f'{TESAURO}Tipo_luogo_CPF')
            sub(box, 'placeEntry', place)

    @staticmethod
    def local(description, kind, term, note=None):
        """Notizia senza un elemento EAC-CPF proprio."""
        if not (blank(term) and blank(note)):
            box = sub(description, 'localDescription', localType=kind)
            sub(box, 'term', term or '')
            if not blank(note):
                eac_blocks(sub(box, 'descriptiveNote'), note)

    def creator(self, creator):
        rows = lambda name: self.data.creator_rows.rows(name, creator.pk)
        linked = lambda through, target: self.data.creator_rows.linked(through, target, creator.pk)
        eac = self.record('eac-cpf', 'SP', creator, EAC, 'eac-cpf')
        self.eac_control(eac, ident('SP', creator.pk),
                         [(r.identifier, r.identifier_source) for r in rows('creator_identifiers')],
                         rows('creator_editors'))
        body = sub(eac, 'cpfDescription')
        identity = sub(body, 'identity', localType='soggettoProduttore')
        entity = CREATOR_TYPES.get(creator.creator_type, 'corporateBody')
        sub(identity, 'entityType', entity)
        name, others = split_names(rows('creator_names'))
        parallel = [o for o in others if (o.qualifier or '').strip().upper() == 'PA']
        holder = sub(identity, 'nameEntryParallel') if parallel else identity
        entry = sub(holder, 'nameEntry')
        sub(entry, 'part', name, localType='denominazione' if entity == 'person' else None)
        if entity == 'person':
            # Archimista 4 rifiuta tutto il file se non trova nome e cognome di una persona
            main = next((r for r in rows('creator_names') if person_or_name(r) == name), None)
            for kind, value in (('cognome', main and main.last_name), ('nome', main and main.first_name)):
                if not blank(value):
                    sub(entry, 'part', value.strip(), localType=kind)
        for other in parallel:
            sub(sub(holder, 'nameEntry'), 'part', person_or_name(other))
        for other in others:
            if other not in parallel:
                kind = (other.qualifier or '').strip().upper()
                sub(sub(identity, 'nameEntry'), 'part', person_or_name(other),
                    localType='acronimo' if kind == 'AC' else 'altraDenominazione')

        description = sub(body, 'description')
        events = [e for e in self.data.creator_rows.events(creator.pk) if full_date(e)]
        if events:
            box = sub(description, 'existDates')
            self.exist_dates(box, events)
        if entity == 'corporateBody':
            self.eac_place(description, 'sede', creator.residence)
        else:
            self.local(description, 'residenza', creator.residence)
        for event in events:
            first, last = ('luogo di nascita', 'luogo di morte') if entity == 'person' \
                else ('sede', 'sede')
            self.eac_place(description, first, event.start_date_place)
            self.eac_place(description, last, event.end_date_place)
        corporate = creator.creator_corporate_type
        if corporate and not blank(corporate.corporate_type):
            mapped = CORPORATE_TYPES.get(corporate.corporate_type.strip().lower())
            box = sub(description, 'localDescription', localType='tipologiaEnte')
            sub(box, 'term', f'TesauroSAN/{mapped}' if mapped else corporate.corporate_type,
                vocabularySource=f'{TESAURO}sottotipologia_ente')
            if not mapped or list(CORPORATE_TYPES.values()).count(mapped) > 1:
                simple(box, 'descriptiveNote', corporate.corporate_type)
        statuses = [(r.legal_status, r.note) for r in rows('creator_legal_statuses')]
        if not blank(creator.legal_status) and creator.legal_status not in [s for s, _ in statuses]:
            statuses.insert(0, (creator.legal_status, None))
        statuses = [(status, note) for status, note in statuses if not blank(status)]
        if statuses:
            group = sub(description, 'legalStatuses')
            for status, note in statuses:
                box = sub(group, 'legalStatus')
                sub(box, 'term', LEGAL_STATUSES.get(status.strip().upper(), status))
                simple(box, 'descriptiveNote', note)
        for row in rows('creator_identifiers'):
            if not blank(row.note):
                self.local(description, 'identificativo', row.identifier, row.note)
        for row in rows('creator_activities'):
            self.local(description, 'attivita', row.activity, row.note)
        for row in rows('creator_names'):
            for field in ('note', 'note_p', 'note_cf', 'patronymic', 'nickname'):
                self.local(description, f'denominazione_{field}', getattr(row, field),
                           person_or_name(row))
        self.local(description, 'note', 'note' if not blank(creator.note) else None, creator.note)
        more = [v for row in self.data.creator_rows.generic(BiogHist, creator.pk)
                for v in (row.abstract, row.body, row.note)]
        if any(not blank(v) for v in [creator.abstract, creator.history] + more):
            box = sub(description, 'biogHist')
            opt(box, 'abstract', plain(creator.abstract))
            for text in [creator.history] + more:
                eac_blocks(box, text)
        if not len(description):
            body.remove(description)

        relations = sub(body, 'relations')
        for institution in linked('rel_creator_institutions', 'institution'):
            box = sub(relations, 'cpfRelation', cpfRelationType='hierarchical',
                      xlink_type='simple', xlink_href=ident('PI', institution.pk))
            sub(box, 'relationEntry', ident('PI', institution.pk), localType='profiloIstituzionale')
        for rel in rows('rel_creator_creators'):
            if rel.related_creator_id:
                code = ident('SP', rel.related_creator_id)
                box = sub(relations, 'cpfRelation', cpfRelationType='associative',
                          xlink_type='simple', xlink_href=code)
                sub(box, 'relationEntry', code, localType='soggettoProduttore')
                simple(box, 'descriptiveNote', ': '.join(filter(None, (
                    rel.association_type, self.data.name_of(rel.related_creator)))))
        for fond in linked('rel_creator_fonds', 'fond'):
            if fond.pk in self.tree.fonds:
                self.resource(relations, ident('CA', fond.pk), 'complesso', ident('CA', fond.pk),
                              kind='creatorOf')
        for source in linked('rel_creator_sources', 'source'):
            self.resource(relations, source_title(source), source_relation(source),
                          ident('SR', source.pk))
        for row in rows('creator_urls'):
            if not blank(row.url):
                self.resource(relations, row.note or row.url, 'URI', uri(row.url))
        for dobj in self.data.creator_rows.digital_objects(creator.pk):
            self.resource(relations, dobj.title or file_name(dobj), 'oggettoDigitale', dao_path(dobj))
        if not len(relations):
            body.remove(relations)

    @staticmethod
    def resource(relations, entry, localtype, href, kind='other'):
        box = sub(relations, 'resourceRelation', resourceRelationType=kind, xlink_type='simple',
                  xlink_href=href)
        sub(box, 'relationEntry', entry, localType=localtype)

    @staticmethod
    def exist_dates(box, events):
        target = sub(box, 'dateSet') if len(events) > 1 else box
        for event in events:
            span = sub(target, 'dateRange', localType='dataDiEsistenza')
            for tag, side in (('fromDate', 'start'), ('toDate', 'end')):
                first = getattr(event, f'{side}_date_from') or getattr(event, f'{side}_date_to')
                last = getattr(event, f'{side}_date_to') or first
                text = date_text(event, side)
                if first == last:
                    attrs = {'standardDate': first}
                else:
                    attrs = {'notBefore': first, 'notAfter': last}
                sub(span, tag, text, **attrs)
        notes = [e.note for e in events if not blank(e.note)]
        if notes:
            note = sub(box, 'descriptiveNote')
            for text in notes:
                sub(note, 'p', text)

    def institutions(self):
        found = {}
        for creator in self.data.creators:
            for obj in self.data.creator_rows.linked('rel_creator_institutions', 'institution',
                                                     creator.pk):
                found.setdefault(obj.pk, (obj, []))[1].append(creator)
        related = Related(Institution, found)
        for pk, (institution, creators) in sorted(found.items()):
            eac = self.record('eac-cpf', 'PI', institution, EAC, 'eac-cpf')
            self.eac_control(eac, ident('PI', pk),
                             [(institution.identifier, institution.identifier_source)],
                             related.rows('institution_editors', pk))
            body = sub(eac, 'cpfDescription')
            identity = sub(body, 'identity', localType='profiloIstituzionale')
            sub(identity, 'entityType', 'corporateBody')
            sub(sub(identity, 'nameEntry'), 'part', institution.name or 'Senza nome')
            if not (blank(institution.description) and blank(institution.note)):
                description = sub(body, 'description')
                self.local(description, 'note', None if blank(institution.note) else 'note',
                           institution.note)
                if not blank(institution.description):
                    eac_blocks(sub(description, 'biogHist'), institution.description)
            relations = sub(body, 'relations')
            for creator in creators:
                code = ident('SP', creator.pk)
                box = sub(relations, 'cpfRelation', cpfRelationType='hierarchical',
                          xlink_type='simple', xlink_href=code)
                sub(box, 'relationEntry', code, localType='soggettoProduttore')

    def anagraphics(self):
        found = {}
        for pk in self.data.unit_ids:
            for person in self.data.unit_rows.linked('rel_unit_anagraphics', 'anagraphic', pk):
                found[person.pk] = person
        related = Related(Anagraphic, found)
        for pk, person in sorted(found.items()):
            code = ident('SA', pk)
            eac = self.record('eac-cpf', 'SA', person, EAC, 'eac-cpf')
            self.eac_control(eac, code, [(r.identifier, r.qualifier)
                                         for r in related.rows('anag_identifiers', pk)])
            body = sub(eac, 'cpfDescription')
            identity = sub(body, 'identity')
            sub(identity, 'entityId', code, localType='schedaAnagrafica')
            sub(identity, 'entityType', 'person')
            entry = sub(identity, 'nameEntry')
            sub(entry, 'part', person.name or '', localType='nome')
            sub(entry, 'part', person.surname or '', localType='cognome')
            description = sub(body, 'description')
            if person.start_date or person.end_date:
                span = sub(sub(description, 'existDates'), 'dateRange', localType='dataDiEsistenza')
                for tag, value in (('fromDate', person.start_date), ('toDate', person.end_date)):
                    if value:
                        sub(span, tag, value.isoformat(), standardDate=value)
            self.eac_place(description, 'luogo di nascita', person.start_date_place)
            self.eac_place(description, 'luogo di morte', person.end_date_place)
            self.local(description, 'tipologia', person.anagraphic_type)
            if not len(description):
                body.remove(description)

    # --- fonti ---------------------------------------------------------------------------

    def source(self, source):
        rows = lambda name: self.data.source_rows.rows(name, source.pk)
        ead = self.record('ead3', 'SR', source, EAD, 'ead')
        control, filedesc = self.ead_control(ead, 'SR', source, source_title(source))
        position = 1
        links = [(uri(r.url), r.note or r.url, None) for r in rows('source_urls') if not blank(r.url)]
        links += [(dao_path(d), d.title or file_name(d), 'oggettoDigitale')
                  for d in self.data.source_rows.digital_objects(source.pk)]
        for href, text, kind in links:
            control.insert(position, sub(control, 'representation', text, href=href, localtype=kind))
            position += 1
        titles = filedesc[0]
        opt(titles, 'subtitle', source.short_title)
        opt(titles, 'author', source.author, localtype='Author')
        opt(titles, 'author', source.editor, localtype='Curator')
        edition = sub(filedesc, 'editionstmt')
        kinds = self.source_types()
        sub(edition, 'edition', kinds.get(source.source_subtype_code)
            or kinds.get(source.source_type_code) or 'fonte archivistica', localtype='typology')
        sub(edition, 'edition', 'si' if source.finding_aid_published else 'no', localtype='published')
        publication = sub(filedesc, 'publicationstmt')
        year = str(source.year) if source.year else None
        opt(publication, 'date', source.date_string or year, normal=year)
        opt(publication, 'publisher', source.publisher)
        if not blank(source.place):
            sub(sub(publication, 'address'), 'addressline', source.place)
        if not len(publication):
            filedesc.remove(publication)
        notes = sub(filedesc, 'notestmt')
        ead_text(notes, 'controlnote', source.abstract, localtype='Notestoriche')
        for field in ('identifier', 'book_title', 'periodical', 'volume', 'issue', 'pages', 'related_item',
                      'related_item_specs', 'institution', 'legacy_authors', 'legacy_description'):
            simple(notes, 'controlnote', getattr(source, field), localtype=field)
        for kind, code in (('fond', 'CA'), ('unit', 'UA'), ('creator', 'SP'), ('custodian', 'SC')):
            for rel in self.data.source_rows.rows(f'rel_{kind}_sources', source.pk):
                if not blank(rel.pages):
                    simple(notes, 'controlnote', f"{ident(code, getattr(rel, f'{kind}_id'))}: {rel.pages}",
                           localtype='pagineCitate')
        if not len(notes):
            filedesc.remove(notes)

        history = control.find(f'{{{EAD}}}maintenancehistory')
        fonds = [f for f in self.data.source_rows.linked('rel_fond_sources', 'fond', source.pk)
                 if f.pk in self.tree.fonds]
        for fond in fonds:
            box = sub(control, 'localcontrol', localtype='complArchCollegato')
            sub(box, 'term', fond.name or 'Senza nome', identifier=ident('CA', fond.pk))
            history.addprevious(box)
        # descrizione vuota: è così che si riconosce una fonte da un complesso
        level = self.level(fonds[0]) if fonds else {'level': 'fonds'}
        sub(sub(sub(ead, 'archdesc', **level), 'did'), 'unittitle')

    def source_types(self):
        if not hasattr(self, '_source_types'):
            self._source_types = {t.code: t.source_type for t in SourceType.objects.all()}
        return self._source_types


def contact_type(value):
    value = (value or '').lower()
    for kind, words in (('pec', ('pec',)), ('telefono', ('tel', 'phone', 'cell')), ('fax', ('fax',)),
                        ('mail', ('mail',)), ('sitoweb', ('web', 'sito'))):
        if any(word in value for word in words):
            return kind
    return 'altro'


def write_icar(selection, path):
    write_xml(Exporter(selection).build(), path, MIXED)
