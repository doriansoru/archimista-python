"""
Export per il Sistema Archivistico Nazionale: CAT-SAN (complessi, produttori, conservatori,
strumenti di ricerca) e METS-SAN (oggetti digitali delle unità).

I testi si accorciano solo dove il tracciato impone un limite (1500 caratteri per gli abstract
ricavati dalla descrizione, 1024 per orari e accesso).
"""

import os
import re

from django.utils import timezone
from lxml import etree

from archimista_python.archive.textile import plain

from .icar_export import CREATOR_TYPES
from .xml_common import (
    NMTOKEN, PROVIDER, XLINK, XSI, blank, coded, file_name, full_date, opt, person_or_name,
    san_range, split_names, sub, timestamp, token, truncate, uri, write_xml,
)

CAT = 'http://san.mibac.it/cat-import'
EAD = 'http://san.mibac.it/ead-san/'
EAC = 'http://san.mibac.it/eac-san/'
SCONS = 'http://san.mibac.it/scons-san/'
RICERCA = 'http://san.mibac.it/ricerca-san/'

ENVELOPE = 'http://san.beniculturali.it/envelope-san/'
METS = 'http://san.mibac.it/mets-san/'
DESC = 'http://san.mibac.it/ead-san-objdig/'
CONTEXT = 'http://san.mibac.it/ead-san-objdig/context'
RIGHTS = 'http://san.mibac.it/metsrights-lite/'
RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
SAN_DL = 'http://mibac.it/san/dl#'

ABSTRACT_LIMIT, ACCESS_LIMIT = 1500, 1024
NO_DATE = 'non indicata'


def file_path(dobj):
    return f'public/digital_objects/{token(dobj)}/{file_name(dobj)}'


def abstract_of(obj, long_field):
    if not blank(obj.abstract):
        return plain(obj.abstract)
    return truncate(plain(getattr(obj, long_field)).strip(), ABSTRACT_LIMIT)


class CatSan:
    def __init__(self, selection):
        self.data = selection
        self.now = timestamp(timezone.localtime())
        self.records = None

    def documents(self):
        """(nome del file, radice XML) per ogni tipo di scheda presente."""
        for name, rows, write in (
            ('complessi.xml', list(self.data.tree.walk()), self.fond),
            ('soggetti_produttori.xml', self.data.creators, self.creator),
            ('soggetti_conservatori.xml', self.data.custodians, self.custodian),
            ('strumenti_di_ricerca.xml', self.finding_aids(), self.source),
        ):
            if rows:
                root = self.envelope()
                for row in rows:
                    write(row)
                yield name, root

    def finding_aids(self):
        """SAN accoglie solo gli strumenti di ricerca, non bibliografia e altre fonti."""
        return [s for s in self.data.sources if s.source_type_code == 2]

    def envelope(self):
        root = etree.Element(f'{{{CAT}}}cat-import', nsmap={
            None: CAT, 'eac-cpf': EAC, 'ead-complarc': EAD, 'ead-str': RICERCA, 'scons': SCONS,
            'xsi': XSI, 'xlink': XLINK})
        root.set(f'{{{XSI}}}schemaLocation',
                 f'{CAT} http://www.san.beniculturali.it/tracciato/cat-import.xsd')
        header = sub(root, 'catheader')
        sub(header, 'systemId', PROVIDER)
        contact = sub(header, 'contact')
        name, mail = PROVIDER, ''
        for custodian in self.data.custodians:
            rows = self.data.custodian_rows.rows('custodian_contacts', custodian.pk)
            mails = [r.contact.strip() for r in rows if '@' in (r.contact or '')]
            if mails:
                name, mail = self.data.name_of(custodian), mails[0]
                break
        sub(contact, 'name', name)
        sub(contact, 'mail', mail)
        description = sub(header, 'filedesc')
        sub(description, 'title', 'Export da Archimista a SAN')
        sub(description, 'date', self.now)
        self.records = sub(root, 'catListRecords')
        return root

    def record(self, kind, code, obj, namespace, tag):
        record = sub(self.records, 'catRecord')
        header = sub(record, 'catRecordHeader', type=kind)
        sub(header, 'id', code)
        sub(header, 'lastUpdate', timestamp(obj.updated_at))
        body = sub(record, 'catRecordBody')
        return etree.SubElement(body, f'{{{namespace}}}{tag}', nsmap={None: namespace})

    # --- complessi -----------------------------------------------------------------------

    def fond(self, fond):
        rows = self.data.fond_rows
        code = f'CA-{fond.pk}'
        ead = self.record('complesso archivistico', code, fond, EAD, 'ead')
        archdesc = sub(ead, 'archdesc', level='otherlevel',
                       otherlevel=coded(fond, 'fond_type') or 'non indicato')
        did = sub(archdesc, 'did')
        sub(did, 'unitid', code, type=PROVIDER, identifier=f'fonds/{fond.pk}')
        sub(did, 'unittitle', fond.name or 'Senza nome', type='principale')
        for row in rows.rows('fond_names', fond.pk):
            opt(did, 'unittitle', row.name)
        event = next((e for e in rows.events(fond.pk) if full_date(e)), None)
        if event:
            sub(did, 'unitdate', full_date(event), normal=san_range(event), datechar='principale')
        else:
            sub(did, 'unitdate', NO_DATE, normal='00000101', datechar=NO_DATE)
        extent = [f'Metri lineari: {fond.length:g}.'] if fond.length else []
        if not blank(fond.extent):
            extent.append(' '.join(plain(fond.extent).split()))
        sub(sub(did, 'physdesc'), 'extent', ' '.join(extent) or NO_DATE)
        opt(did, 'abstract', abstract_of(fond, 'description'), langcode='it_IT')
        for creator in rows.linked('rel_creator_fonds_fond', 'creator', fond.pk):
            sub(did, 'origination', f'SP-{creator.pk}')
        root = self.data.root_of(fond)
        custodians = (rows.linked('rel_custodian_fonds_fond', 'custodian', fond.pk)
                      or rows.linked('rel_custodian_fonds_fond', 'custodian', root.pk))
        for custodian in custodians:
            sub(did, 'repository', self.data.name_of(custodian), label=PROVIDER,
                id=f'SC-{custodian.pk}')
        sub(archdesc, 'processinfo', 'scheda pubblicata' if fond.published else 'non indicato')
        sub(sub(archdesc, 'relatedmaterial'), 'archref', f'CA-{root.pk}')
        for source in rows.linked('rel_fond_sources', 'source', fond.pk):
            if source.source_type_code == 2:
                sub(sub(archdesc, 'otherfindaid'), 'extref', f'SR-{source.pk}')

    # --- produttori ----------------------------------------------------------------------

    def creator(self, creator):
        rows = self.data.creator_rows
        code = f'SP-{creator.pk}'
        eac = self.record('soggetto produttore', code, creator, EAC, 'eac-cpf')
        control = sub(eac, 'control')
        sub(control, 'otherRecordId', code, localType=PROVIDER)
        sub(control, 'maintenanceStatus',
            'scheda pubblicata' if creator.published else 'non indicato')
        sub(sub(control, 'sources'), 'source', xlink_href=f'creators/{creator.pk}')
        body = sub(eac, 'cpfDescription')
        identity = sub(body, 'identity')
        entity = CREATOR_TYPES.get(creator.creator_type, 'corporateBody')
        sub(identity, 'entityType', entity)
        name, others = split_names(rows.rows('creator_names', creator.pk))
        sub(sub(identity, 'nameEntry'), 'part', name)
        for other in others:
            sub(sub(identity, 'nameEntry', localType='altradenominazione'), 'part',
                person_or_name(other))

        description = sub(body, 'description')
        dates = sub(sub(description, 'existDates'), 'dateSet')
        event = next((e for e in rows.events(creator.pk) if full_date(e)), None)
        sub(dates, 'date', full_date(event) if event else NO_DATE, localType='date di esistenza',
            standardDate=san_range(event) if event else '00000101/99991231')
        places = [('sede' if entity == 'corporateBody' else 'residenza', creator.residence)]
        if event and entity == 'person':
            places += [('luogo di nascita', event.start_date_place),
                       ('luogo di morte', event.end_date_place)]
        places = [(kind, place) for kind, place in places if not blank(place)]
        if not places and entity == 'corporateBody':
            places = [('sede', NO_DATE)]
        if places:
            box = sub(description, 'placeDates')
            for kind, place in places:
                entry = sub(box, 'placeDate')
                sub(entry, 'place', place)
                sub(entry, 'descriptiveNote', kind)
        corporate = creator.creator_corporate_type
        if corporate and not blank(corporate.corporate_type):
            entry = sub(sub(description, 'descriptiveEntries'), 'descriptiveEntry')
            sub(entry, 'term', corporate.corporate_type)
            sub(entry, 'descriptiveNote', 'tipologia ente')
        abstract = abstract_of(creator, 'history')
        if abstract:
            sub(sub(description, 'biogHist'), 'abstract', abstract)

        relations = sub(body, 'relations')
        for fond in rows.linked('rel_creator_fonds', 'fond', creator.pk):
            if fond.pk in self.data.tree.fonds:
                box = sub(relations, 'resourceRelation', resourceRelationType='creatorOf')
                sub(box, 'relationEntry', f'CA-{fond.pk}')
        for rel in rows.rows('rel_creator_creators', creator.pk):
            if rel.related_creator_id:
                box = sub(relations, 'cpfRelation', localType=rel.association_type)
                sub(box, 'relationEntry', f'SP-{rel.related_creator_id}')

    # --- conservatori --------------------------------------------------------------------

    def custodian(self, custodian):
        rows = lambda name: self.data.custodian_rows.rows(name, custodian.pk)
        code = f'SC-{custodian.pk}'
        scons = self.record('soggetto conservatore', code, custodian, SCONS, 'scons')
        name, others = split_names(rows('custodian_names'))
        sub(scons, 'formaautorizzata', name)
        acronym = next((person_or_name(o) for o in others
                        if (o.qualifier or '').strip().upper() == 'AC'), '')
        if NMTOKEN.match(acronym):
            sub(scons, 'acronimo', acronym)
        identifier = sub(scons, 'identifier', href=f'custodians/{custodian.pk}')
        sub(identifier, 'recordId', code)
        sub(identifier, 'sistemaId', PROVIDER)
        kind = custodian.custodian_type
        sub(scons, 'tipologia', (kind and kind.custodian_type) or NO_DATE)
        open_to_public = False
        for building in rows('custodian_buildings'):
            open_to_public |= 'consultazione' in (building.custodian_building_type or '').lower()
            if blank(building.city):
                continue
            city = re.match(r'\s*(.*?)\s*(?:\((.*)\))?\s*\Z', building.city, re.S)
            place = sub(scons, 'localizzazione', building.address or '')
            place.set('comune', city[1])
            place.set('provincia', (building.state or city[2] or '').strip())
            postcode = (building.postcode or '').strip()
            place.set('cap', postcode if postcode.isdigit() else '0')
            country = (building.country or '').strip().replace(' ', '_')
            place.set('paese', country if NMTOKEN.match(country) else 'Italia')
        for row in rows('custodian_urls'):
            if not blank(row.url):
                sub(scons, 'sitoweb', row.note or row.url, href=uri(row.url))
        opt(scons, 'servizi', plain(custodian.services))
        opt(scons, 'descrizione', plain(custodian.history))
        access = truncate(plain(custodian.accessibility).strip(), ACCESS_LIMIT)
        if open_to_public and access:
            sub(scons, 'orario', access)
            sub(scons, 'consultazione', 'true')
        else:
            sub(scons, 'altroaccesso', access)
            sub(scons, 'consultazione', 'false')

    # --- strumenti di ricerca ------------------------------------------------------------

    def source(self, source):
        code = f'SR-{source.pk}'
        links = [uri(r.url) for r in self.data.source_rows.rows('source_urls', source.pk)
                 if not blank(r.url)]
        ead = self.record('strumento di ricerca', code, source, RICERCA, 'ead')
        header = sub(ead, 'eadheader')
        sub(header, 'eadid', code, identifier=PROVIDER,
            URL=links[0] if links else f'sources/{source.pk}')
        filedesc = sub(header, 'filedesc')
        titles = sub(filedesc, 'titlestmt')
        opt(titles, 'author', source.author)
        sub(titles, 'titleproper', source.title or source.short_title or 'Senza titolo')
        publication = sub(filedesc, 'publicationstmt')
        year = str(source.year) if source.year else None
        sub(publication, 'date', next(v for v in (source.date_string, year, NO_DATE) if not blank(v)))
        opt(publication, 'address', source.place)
        opt(publication, 'publisher', source.publisher)
        if not blank(source.abstract):
            sub(sub(filedesc, 'notestmt'), 'note', truncate(plain(source.abstract), ABSTRACT_LIMIT),
                type='edito' if source.finding_aid_published else None)
        if links:
            editions = sub(filedesc, 'editionstmt')
            for link in links:
                sub(sub(editions, 'edition'), 'extptr', href=link, title='link')
        did = sub(sub(ead, 'archdesc'), 'did')
        for fond in self.data.source_rows.linked('rel_fond_sources', 'fond', source.pk):
            sub(did, 'unitid', f'CA-{fond.pk}')


class MetsSan:
    """Un record METS per ogni unità con oggetti digitali."""

    def __init__(self, selection):
        self.data = selection
        self.now = timestamp(timezone.localtime())

    def build(self):
        rows = self.data.unit_rows
        units = [u for u in self.data.tree.units.values() if rows.digital_objects(u.pk)]
        if not units:
            return None
        root = etree.Element(f'{{{ENVELOPE}}}envelope', nsmap={
            'envelope': ENVELOPE, 'mets': METS, 'ead': DESC, 'ead-context': CONTEXT,
            'metsrights': RIGHTS, 'rdf': RDF, 'san-dl': SAN_DL, 'xlink': XLINK, 'xsi': XSI})
        root.set(f'{{{XSI}}}schemaLocation',
                 f'{ENVELOPE} http://san.beniculturali.it/tracciato/envelope-san.xsd')
        sub(sub(root, 'header', CREATED=self.now), 'source', PROVIDER)
        records = sub(root, 'recordList')
        for unit in units:
            self.unit(records, unit)
        return root

    @staticmethod
    def wrap(section, label, kind, namespace, tag, **attrs):
        box = sub(section, 'mdWrap', MIMETYPE='text/xml', LABEL=label, MDTYPE=kind, **attrs)
        return etree.SubElement(sub(box, 'xmlData'), f'{{{namespace}}}{tag}')

    def unit(self, records, unit):
        data = self.data
        root = data.root_of(data.tree.fonds[unit.fond_id])
        custodians = data.fond_rows.linked('rel_custodian_fonds_fond', 'custodian', root.pk)
        custodian = custodians[0] if custodians else None
        owner = data.name_of(custodian) if custodian else PROVIDER
        code = f'{PROVIDER}:UA-{unit.pk}'

        record = sub(records, 'record')
        header = sub(record, 'recordHeader', DIRECTIVE='UPSERT')
        sub(header, 'recordIdentifier', f'{PROVIDER}-UA-{unit.pk}')
        sub(header, 'recordDatestamp', self.now)
        mets = etree.SubElement(sub(record, 'recordBody'), f'{{{METS}}}mets')
        header = sub(mets, 'metsHdr', CREATEDATE=self.now, LASTMODDATE=self.now,
                     RECORDSTATUS='Complete')
        for role, name in (('CREATOR', PROVIDER), ('IPOWNER', owner)):
            sub(sub(header, 'agent', TYPE='ORGANIZATION', ROLE=role), 'name', name)
        sub(header, 'altRecordID', code, TYPE=PROVIDER)

        section = sub(mets, 'dmdSec', GROUPID='desc', ID='ead-context-001')
        ead = self.wrap(section, 'Contesto', 'EAD', CONTEXT, 'ead', MDTYPEVERSION='Arch')
        did = sub(sub(ead, 'archdesc'), 'did')
        sub(did, 'unitid', f'CA-{root.pk}')
        sub(did, 'unittitle', root.name or 'Senza nome')
        if custodian:
            _, others = split_names(custodian.custodian_names.all())
            acronym = next((person_or_name(o) for o in others
                            if (o.qualifier or '').strip().upper() == 'AC'), '')
            box = sub(did, 'repository', id=f'SC-{custodian.pk}')
            sub(box, 'corpname', owner)
            sub(box, 'abbr', acronym if NMTOKEN.match(acronym) else f'SC-{custodian.pk}')

        section = sub(mets, 'dmdSec', GROUPID='desc', ID='ead-desc-001')
        c = self.wrap(section, 'Descrizione oggetto', 'EAD', DESC, 'c', MDTYPEVERSION='Arch')
        did = sub(c, 'did')
        sub(did, 'unitid', code)
        sub(did, 'unittitle', unit.title or 'Senza titolo')
        opt(did, 'abstract', plain(unit.content))
        event = next((e for e in data.unit_rows.events(unit.pk) if full_date(e)), None)
        if event:
            sub(did, 'unitdate', full_date(event), normal=san_range(event), datechar='principale')
        else:
            sub(did, 'unitdate', NO_DATE, normal='00000101', datechar=NO_DATE)
        sub(sub(did, 'physdesc'), 'genreform', coded(unit, 'unit_type') or NO_DATE,
            type='tipologie documentarie')
        langs = [r.code.strip() for r in data.unit_rows.rows('unit_langs', unit.pk)
                 if re.fullmatch('[a-z]{3}', (r.code or '').strip())]
        if langs:
            box = sub(did, 'langmaterial')
            for lang in langs:
                sub(box, 'language', langcode=lang)
        sub(c, 'dao', xlink_href=f'units/{unit.pk}')

        section = sub(mets, 'dmdSec', ID='rel')
        rdf = self.wrap(section, 'Relazioni SAN', 'OTHER', RDF, 'RDF', OTHERMDTYPE='RDF')
        description = sub(rdf, 'Description')
        description.set(f'{{{RDF}}}about', code)
        projects = data.fond_rows.linked('rel_project_fonds', 'project', root.pk)
        relations = [('haSistemaAderente', PROVIDER),
                     ('haProgettoDigitalizzazione', (projects and projects[0].name) or 'non indicato')]
        if custodian:
            relations.append(('haConservatore', f'SC-{custodian.pk}'))
        relations.append(('haComplesso', f'CA-{unit.fond_id}'))
        for name, value in relations:
            etree.SubElement(description, f'{{{SAN_DL}}}{name}').set(f'{{{RDF}}}resource', value)

        section = sub(mets, 'amdSec')
        for key, label in (('amdRD001', 'Diritti oggetto digitale'),
                           ('amdRA001', 'Diritti oggetto analogico')):
            rights = self.wrap(sub(section, 'rightsMD', ID=key), label, 'METSRIGHTS', RIGHTS,
                               'RightsDeclarationMD')
            rights.set('RIGHTSCATEGORY', 'COPYRIGHTED')
            sub(sub(rights, 'RightsHolder'), 'RightsHolderName', owner)

        group = sub(sub(mets, 'fileSec'), 'fileGrp', USE='reference image')
        for dobj in data.unit_rows.digital_objects(unit.pk):
            box = sub(group, 'file', ID=f'OD-{dobj.pk:08d}',
                      MIMETYPE=dobj.asset_content_type or 'application/octet-stream')
            sub(box, 'FLocat', LOCTYPE='URL', xlink_href=uri(file_path(dobj)))


def write_san(selection, folder):
    """Scrive nella cartella i file CAT-SAN, uno per tipo di scheda."""
    for name, root in CatSan(selection).documents():
        write_xml(root, os.path.join(folder, name))


def write_mets(selection, path):
    """Scrive il METS-SAN; False se nessuna unità ha oggetti digitali."""
    root = MetsSan(selection).build()
    if root is None:
        return False
    write_xml(root, path)
    return True
