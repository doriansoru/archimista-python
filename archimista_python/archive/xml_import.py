"""Import di ICAR-IMPORT e dei singoli EAD3, EAC-CPF e SCONS2, da un XML o da uno zip con gli allegati.

È l'inverso di aef_exporter/icar_export.py, ma legge anche file di altri programmi, che usano
solo gli elementi dello standard. Le schede sono sempre nuove, tranne le voci d'indice.
"""

import mimetypes
import os
import re
import shutil
import uuid
import zipfile
from urllib.parse import unquote, unquote_plus

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db import models as dj

from archimista_python.archive import archidate
from archimista_python.archive import models as m
from archimista_python.archive.aef_exporter import icar_export as out
from archimista_python.archive.import_utils import check_extracted, format_size
from archimista_python.archive.xml_reader import (
    XLINK_HREF, Reader, XMLImportError, bounds, event_values, parse,
)

KINDS = {'icar-import': 'ICAR-IMPORT', 'ead': 'EAD', 'eac-cpf': 'EAC-CPF', 'scons': 'SCONS2'}
FOND_TYPES = {
    'fonds': 'fondo', 'recordgrp': 'complesso di fondi', 'subgrp': 'subfondo', 'subfonds': 'subfondo',
    'series': 'serie', 'subseries': 'sottoserie', 'subsubseries': 'sottosottoserie',
    'collection': 'collezione', 'class': 'classe',
}
UNIT_TYPES = {'registro': 'registro o altra unità rilegata', None: 'fascicolo o altra unità complessa',
              'nonindicata': None}
FILE_TYPES = {v: k for k, v in out.FILE_TYPES.items()}
SC2_TYPES = {v: k for k, v in out.SC2_TYPES.items()}
HEADING_TYPES = {'persname': 'Persona', 'famname': 'Famiglia', 'corpname': 'Ente', 'geogname': 'Toponimo'}
CREATOR_KINDS = {'persname': 'P', 'famname': 'F', 'person': 'P', 'family': 'F'}
LEGAL_STATUSES = {v.lower(): k for k, v in out.LEGAL_STATUSES.items()}
EDITING_TYPES = {'created': 'inserimento dati', 'derived': 'inserimento dati', 'updated': 'aggiornamento scheda',
                 'revised': 'revisione', 'inserimento': 'inserimento dati', 'modifica': 'aggiornamento scheda',
                 'creazione': 'inserimento dati'}
CONTACT_TYPES = {'telefono': 'tel', 'mail': 'email', 'pec': 'email', 'sitoweb': 'web'}
IDENTIFIER_KINDS = {'uuid', 'guid', 'uri', 'url', 'urn', 'ark', 'doi', 'handle', 'hdl'}
CODE = re.compile(r'(CA|UA|SP|SC|SR|PI|SA)-\d+')
# parti di servizio del file, che non descrivono niente
SERVICE = ('recordid', 'maintenancestatus', 'publicationstatus', 'maintenanceagency', 'languagedeclaration',
           'conventiondeclaration', 'recordId', 'maintenanceStatus', 'publicationStatus', 'maintenanceAgency',
           'languageDeclaration', 'conventionDeclaration', 'localcontrol')
CUSTODIAN_LABELS = {
    'Struttura amministrativa': 'administrative_structure', 'Politiche di acquisizione': 'collecting_policies',
    'Patrimonio': 'holdings', 'Referente': 'contact_person'}


def reverse(names, value):
    """Voce di Archimista per un termine del Tesauro SAN; None se più voci usano lo stesso termine."""
    value = (value or '').removeprefix('TesauroSAN/')
    found = [name for name, term in names.items() if term == value]
    return found[0] if len(found) == 1 else None


def href(element):
    return element.get('href') or element.get(XLINK_HREF)


def joined(*values):
    return '\n\n'.join(v for v in values if v) or None


class XMLImporter:
    def __init__(self, path):
        self.path = path
        self.zip = None
        self.files = set()
        self.extracted = 0  # byte degli allegati scritti finora
        self.created_paths = []
        self.kind = None
        self.codes = {}    # codice nel file -> scheda creata
        self.pages = {}    # (codice fonte, codice scheda) -> pagine citate
        self.made = {}     # schede create per nome, per non ripeterle nello stesso file
        self.later = []    # collegamenti da fare quando ci sono tutte le schede
        self.sequence = 0
        self.unmapped = []

    # --- file ------------------------------------------------------------------------------

    def run(self):
        try:
            if zipfile.is_zipfile(self.path):
                with zipfile.ZipFile(self.path) as self.zip:
                    self.read(self.from_zip())
            else:
                self.check_size(os.path.getsize(self.path))
                with open(self.path, 'rb') as source:
                    self.read(source.read())
        except BaseException:
            self.remove_created_files()
            raise

    @staticmethod
    def check_size(size):
        if size > settings.AEF_MAX_DATA_JSON_SIZE:
            raise XMLImportError(f'Il file XML supera la dimensione massima di '
                                 f'{format_size(settings.AEF_MAX_DATA_JSON_SIZE)}.')

    def from_zip(self):
        entries = self.zip.infolist()
        if len(entries) > settings.AEF_MAX_ENTRIES:
            raise XMLImportError(f'Il pacchetto contiene troppi file (massimo {settings.AEF_MAX_ENTRIES}).')
        if sum(e.file_size for e in entries) > settings.AEF_MAX_UNCOMPRESSED_SIZE:
            raise XMLImportError(f'Il contenuto del pacchetto supera la dimensione massima di '
                                 f'{format_size(settings.AEF_MAX_UNCOMPRESSED_SIZE)}.')
        self.files = {e.filename for e in entries if not e.is_dir()}
        found = [n for n in self.files if n.lower().endswith('.xml') and '/' not in n]
        if len(found) != 1:
            raise XMLImportError('Il pacchetto deve contenere un solo file XML, fuori dalle cartelle.')
        self.check_size(self.zip.getinfo(found[0]).file_size)
        return self.zip.read(found[0])

    def remove_created_files(self):
        for path in self.created_paths:
            shutil.rmtree(path, ignore_errors=True)
            token = os.path.basename(path)
            for style in ('thumb', 'medium', 'large'):
                thumb = os.path.join(settings.MEDIA_ROOT, 'thumbnails', f'{token}_{style}.jpg')
                if os.path.exists(thumb):
                    os.remove(thumb)
        self.created_paths = []

    def read(self, content):
        root = parse(content)
        if root.tag not in KINDS:
            raise XMLImportError(f'Tracciato non riconosciuto: l\'elemento principale è "{root.tag}". '
                                 'Si possono importare ICAR-IMPORT, EAD3, EAC-CPF e SCONS2.')
        self.kind = KINDS[root.tag]
        self.icar = root.tag == 'icar-import'
        self.r = Reader(root)
        records = [root]
        if self.icar:
            self.r.use(root.find('header'), *root.iter('recordHeader'))
            records = [e for body in root.iter('recordBody') for e in body]
        with transaction.atomic():
            self.group = m.Group.objects.get_or_create(id=1, defaults={'name': 'Imported Group'})[0]
            fonds = []
            # le schede collegate prima dei complessi, che le citano
            for record in records:
                if record.tag == 'ead' and self.is_source(record):
                    self.source(record)
                elif record.tag == 'ead':
                    fonds.append(record)
                elif record.tag == 'scons':
                    self.custodian(record)
                elif record.tag == 'eac-cpf':
                    self.cpf(record)
            for record in fonds:
                self.ead(record)
            for link in self.later:
                link()
        self.unmapped = self.r.unmapped()

    # --- scrittura -------------------------------------------------------------------------

    def make(self, model, element, **values):
        """Crea una riga; i valori troppo lunghi o non numerici si segnalano invece di perdersi."""
        fields = {f.name: f for f in model._meta.concrete_fields}
        clean = {}
        for name, value in values.items():
            field = fields.get(name.removesuffix('_id'))
            if value is None or value == '':
                continue
            if isinstance(value, str) and field is not None:
                if isinstance(field, (dj.IntegerField, dj.FloatField)):
                    if len(value) > 15:
                        self.r.report(f'{field.verbose_name}: non è un numero', element, value)
                        continue
                    try:
                        value = float(value.replace(',', '.')) if isinstance(field, dj.FloatField) else int(value)
                    except ValueError:
                        self.r.report(f'{field.verbose_name}: non è un numero', element, value)
                        continue
                elif isinstance(field, dj.DateField):
                    value = bounds(value)[0]
                    if value is None:
                        continue
                elif isinstance(field, dj.CharField) and field.max_length and len(value) > field.max_length:
                    self.r.report(f'{field.verbose_name}: testo troppo lungo, accorciato', element, value)
                    value = value[:field.max_length - 1] + '…'
            clean[name] = value
        if 'group' in fields:
            clean['group'] = self.group
        return model.objects.create(**clean)

    def rows(self, model, element, owner, name, rows):
        """Righe collegate a una scheda, saltando quelle vuote."""
        for values in rows:
            if any(v not in (None, '') for v in values.values()):
                self.make(model, element, **{name: owner}, **{
                    k: v if v is not None or model._meta.get_field(k).null else '' for k, v in values.items()})

    def register(self, code, element, obj, name):
        if code:
            self.codes[code.strip()] = obj
        self.r.names[element] = name or 'Senza nome'

    def linked(self, code, model):
        obj = self.codes.get((code or '').strip())
        return obj if isinstance(obj, model) else None

    def events(self, element, owner, rows):
        for index, values in enumerate(rows):
            event = m.Event(content_type=ContentType.objects.get_for_model(type(owner)), object_id=owner.pk,
                            preferred=index == 0, is_valid=True, **values)
            event.order_date = archidate.order_date(event)
            for field in ('start_date_display', 'end_date_display'):
                value = getattr(event, field)
                if value and len(value) > 255:
                    self.r.report('Data: testo troppo lungo, accorciato', element, value)
                    setattr(event, field, value[:254] + '…')
            event.save()

    def biography(self, element, owner, text):
        if text:
            self.make(m.BiogHist, element, content_type=ContentType.objects.get_for_model(type(owner)),
                      object_id=owner.pk, body=text)

    def link(self, model, **values):
        model.objects.get_or_create(**values)

    def link_source(self, model, name, owner, code, source_code, element):
        source = self.linked(source_code, m.Source)
        if source:
            self.r.use(element)
            model.objects.get_or_create(**{name: owner, 'source': source}, defaults={
                'pages': self.pages.get((source_code, code))})
        return source

    def digital(self, element, owner, path, title, mime=None, description=None):
        """Oggetto digitale, se il suo file è nel pacchetto; altrimenti resta fra i dati non importati."""
        path = path if path in self.files else unquote(path or '')
        if path not in self.files:
            return
        self.extracted += self.zip.getinfo(path).file_size
        check_extracted(self.extracted)
        self.r.use(element)
        name = re.sub(r'[^\w.\- ]', '_', os.path.basename(path)).lstrip('.') or 'file'
        token = uuid.uuid4().hex[:16]
        folder = os.path.join(settings.MEDIA_ROOT, 'digital_objects', token)
        os.makedirs(folder)
        self.created_paths.append(folder)
        with self.zip.open(path) as source, open(os.path.join(folder, name), 'wb') as target:
            shutil.copyfileobj(source, target)
        dobj = self.make(
            m.DigitalObject, element, content_type=ContentType.objects.get_for_model(type(owner)),
            object_id=owner.pk, attachable_type=type(owner).__name__, attachable_id=owner.pk, access_token=token,
            asset=f'digital_objects/{token}/{name}', asset_file_name=name, title=title,
            asset_content_type=mime or mimetypes.guess_type(name)[0], asset_file_size=self.zip.getinfo(path).file_size,
            description=description)
        if dobj.is_image():
            dobj.generate_thumbnails()

    # --- EAD3: parti comuni ------------------------------------------------------------------

    @staticmethod
    def is_source(ead):
        """Una fonte ha una descrizione vuota: così la scrivono Archimista 4 e questo programma."""
        did = ead.find('archdesc/did')
        return did is not None and ead.find('archdesc/dsc') is None and len(did) == 1 \
            and did[0].tag == 'unittitle' and not ''.join(did[0].itertext()).strip() \
            and ead.find('control/filedesc') is not None

    def part(self, element, *kinds):
        """Testo delle <part> con uno dei tipi indicati (None: senza tipo)."""
        found = [self.r.raw(p) for p in element.findall('part')
                 if (p.get('localtype') or p.get('localType')) in (kinds or (None,))]
        return ' '.join(filter(None, found)) or None

    def dates(self, did):
        rows = []
        for box in did.findall('unitdatestructured'):
            self.r.use(box)
            rows += [self.structured(part) for part in (box.findall('dateset') or [box])]
        for element in did.findall('unitdate'):
            text, normal = self.r.raw(element), (element.get('normal') or '').split('/')
            first, last = bounds(normal[0]), bounds(normal[-1])
            if first[0] is None:
                found = re.fullmatch(r'(\d{4}(?:-\d\d){0,2})\s*[-–/]\s*(\d{4}(?:-\d\d){0,2})', text or '')
                if found:
                    first, last = bounds(found[1]), bounds(found[2])
                    rows.append(event_values((*first, found[1]), (*last, found[2])))
                elif text:
                    rows.append(event_values((*bounds(text), text)))
                continue
            pieces = re.split(r'\s+[-–]\s+', text or '')
            if len(normal) == 1:
                rows.append(event_values((*first, text)))
            elif len(pieces) == 2:
                rows.append(event_values((*first, pieces[0]), (*last, pieces[1])))
            else:  # il testo dice altro: si conserva nella nota
                rows.append(event_values((*first, None), (*last, None), note=text or None))
        return rows

    def structured(self, box):
        def side(element):
            if element is None:
                return None
            exact = element.get('standarddate') or element.get('standardDate')
            first = exact or element.get('notbefore') or element.get('notBefore')
            last = exact or element.get('notafter') or element.get('notAfter')
            return (*bounds(first or last, last), self.r.raw(element))
        extra = {e.get('localtype'): self.r.raw(e) for e in box.findall('datesingle') if e.get('localtype')}
        singles = [e for e in box.findall('datesingle') if not e.get('localtype')]
        span = box.find('daterange')
        if span is not None:
            start, end = side(span.find('fromdate')) or (None, None, ''), side(span.find('todate'))
        else:
            start, end = side(singles[0]) if singles else (None, None, ''), None
        return event_values(start, end, note=extra.get('noteAllaData'), start_date_place=extra.get('luogoIniziale'),
                            end_date_place=extra.get('luogoFinale'))

    def languages(self, did):
        rows = []
        for element in did.iterfind('langmaterial//language'):
            text = self.r.raw(element)
            rows.append({'code': element.get('langcode') or element.get('label') or text})
        return rows

    def daos(self, element, owner):
        for dao in element.iterfind('did//dao'):
            mime = unquote(dao.get('linkrole') or '')
            self.digital(dao, owner, dao.get('href'), dao.get('label') or dao.get('linktitle'),
                         mime if '/' in mime and ':' not in mime else None,
                         self.r.text(dao.find('descriptivenote')) if dao.get('href') in self.files else None)

    def editors(self, element):
        rows = []
        for box in element.iterfind("processinfo[@localtype='compilatori']/processinfo"):
            self.r.use(box)
            person = box.find('.//persname')
            if person is not None:
                kind = self.part(person, 'tipoIntervento')
                rows.append({
                    'name': self.part(person, 'compilatore', None) or '', 'qualifier': self.part(person, 'qualifica'),
                    'editing_type': self.part(person, 'descrizioneIntervento') or EDITING_TYPES.get(kind),
                    'edited_at': self.r.raw(box.find('.//date'))})
        return rows

    def conditions(self, element, model):
        """Accesso, uso e conservazione: valore e nota."""
        values = {}
        vocabulary = 'fonds' if model is m.Fond else 'units'
        for tag, field in (('accessrestrict', 'access_condition'), ('userestrict', 'use_condition')):
            found = element.findall(tag)
            plain = [e for e in found if e.get('localtype') != 'note']
            if plain:
                text = self.r.raw(plain[0])
                self.r.used.difference_update(plain[0].iter())
                known = m.Term.objects.filter(vocabulary__name=f'{vocabulary}.{field}',
                                              term_value__iexact=text or '').exists()
                if known or self.icar or len(found) > 1 and len(text or '') < 100:
                    values[field] = self.r.raw(plain[0])
                    found.remove(plain[0])
            values[f'{field}_note'] = self.r.texts(found)
        notes = []
        for box in element.findall('phystech'):
            kind = box.get('localtype')
            if kind == 'statoConservazione':
                values['preservation'] = self.r.raw(box)
            elif kind == 'restauro' and model is m.Unit:
                values['restoration'] = self.r.text(box)
            elif kind != 'danni':
                notes.append(self.r.text(box))
        values['preservation_note'] = joined(*notes)
        return values

    def headings(self, element, model, name, owner):
        for box in element.findall('controlaccess'):
            for entry in box:
                if entry.tag not in ('persname', 'famname', 'corpname', 'geogname', 'subject', 'genreform',
                                     'function', 'occupation', 'title', 'name') or entry in self.r.used:
                    continue
                parts = [self.r.raw(p) for p in entry.findall('part')
                         if p.get('localtype') not in ('estremiCronologici', 'qualifica')]
                title = ' '.join(filter(None, parts)) or self.r.raw(entry)
                if not title:
                    continue
                kind = HEADING_TYPES.get(entry.tag, 'Altro')
                found = m.Heading.objects.filter(name__iexact=title[:255], heading_type__iexact=kind).first()
                if not found:
                    found = self.make(m.Heading, entry, name=title, heading_type=kind,
                                      dates=self.part(entry, 'estremiCronologici'),
                                      qualifier=self.part(entry, 'qualifica'))
                self.r.use(entry)
                self.link(model, heading=found, **{name: owner})

    def relations(self, element, owner, code):
        """Collegamenti di un complesso o di un'unità; restituisce gli indirizzi web."""
        is_fond, urls = isinstance(owner, m.Fond), []
        for box in element.findall('relations/relation'):
            kind, entry = box.get('otherrelationtype'), box.find('relationentry')
            target = href(box)
            place = entry.get('localtype') if entry is not None else None
            if place in ('ComplArchSup', 'ComplArchPrec'):
                self.r.use(box)
            elif kind == 'PROGETTO' and is_fond:
                name = self.r.raw(box)
                if name:
                    project = self.made.get(('project', name)) or self.make(m.Project, box, name=name)
                    self.made['project', name] = project
                    self.link(m.RelProjectFond, project=project, fond=owner)
            elif kind == 'INDICE' and not is_fond:
                ids = [e for e in box.findall('relationentry') if e.get('localtype') == 'identificativo']
                person = self.linked(ids[0].text if ids else None, m.Anagraphic)
                if person:
                    self.r.use(box)
                    self.link(m.RelUnitAnagraphic, unit=owner, anagraphic=person)
            elif self.link_source(m.RelFondSource if is_fond else m.RelUnitSource, 'fond' if is_fond else 'unit',
                                  owner, code, target, box):
                pass
            elif target and re.match(r'https?://|ftp://|mailto:', target) or kind == 'URL' and target:
                text = self.r.raw(box)
                urls.append({'url': target, 'note': None if text == target else text, 'position': len(urls) + 1})
        return urls

    # --- complessi ---------------------------------------------------------------------------

    def ead(self, ead):
        control, archdesc = ead.find('control'), ead.find('archdesc')
        if archdesc is None:
            raise XMLImportError('Il file EAD non contiene una descrizione (archdesc).')
        self.sequence = 0
        top = self.fond(archdesc, None, 1)
        if control is not None:
            self.service(control)
            for title in control.findall('filedesc/titlestmt/titleproper'):
                if ' '.join(''.join(title.itertext()).split()) == ' '.join((top.name or '').split()):
                    self.r.use(title)
            self.rows(m.FondEditor, control, top, 'fond', self.maintenance(control))

    def service(self, control):
        for tag in SERVICE:
            self.r.use(*control.findall(tag))

    def maintenance(self, control):
        """Compilatori dalla storia della scheda; gli eventi senza una persona non contano."""
        rows = []
        for event in control.iter('maintenanceevent', 'maintenanceEvent'):
            get = {child.tag.lower(): child for child in reversed(event)}
            agent = get.get('agent')
            kind = get.get('agenttype')
            name = ''.join(agent.itertext()).strip() if agent is not None else ''
            machine = kind is not None and (kind.get('value') or kind.text or '').strip() == 'machine'
            if not name:
                self.r.use(event)
            elif not machine:
                notes = [self.r.raw(e) for e in event if e.tag.lower() == 'eventdescription']
                kind = get.get('eventtype')
                kind = (kind.get('value') or kind.text or '').strip() if kind is not None else ''
                when = get.get('eventdatetime')
                if when is not None:
                    when = when.get('standarddatetime') or when.get('standardDateTime') or when.text
                self.r.use(event)
                rows.append({'name': name, 'qualifier': notes[0] if notes else None,
                             'editing_type': notes[1] if len(notes) > 1 else EDITING_TYPES.get(kind),
                             'edited_at': when})
            else:
                self.r.use(*(e for e in event if e is not agent))
        return rows

    @staticmethod
    def components(element):
        box = element.find('dsc')
        return [e for e in (element if box is None else box) if re.fullmatch(r'c(\d\d)?', e.tag)]

    @staticmethod
    def is_unit(element):
        level = (element.get('level') or '').lower()
        if level in ('file', 'item'):
            return True
        # senza livello: è un complesso se contiene altri livelli
        return not level and not any(re.fullmatch(r'c(\d\d)?', e.tag) for e in element)

    def title(self, did):
        """(titolo, [(altro titolo, nota)], attribuito)"""
        titles = did.findall('unittitle')
        main = next((t for t in titles if (t.get('localtype') or '').lower() == 'denominazione'),
                    next((t for t in titles if not t.get('localtype')), titles[0] if titles else None))
        given, others = False, []
        for title in titles:
            if title is not main:
                if title.get('localtype') == 'titoloAttribuito':
                    given = True
                    self.r.use(title)
                else:
                    others.append((self.r.raw(title), title.get('label')))
        return self.r.raw(main), others, given

    def fond(self, element, parent, number):
        r, did = self.r, element.find('did')
        if did is None:
            did = element.makeelement('did')
        name, others, _ = self.title(did)
        code, identifiers = None, []
        for box in did.findall('unitid'):
            text, kind = r.raw(box), box.get('localtype')
            if not kind and not code and CODE.fullmatch(text or ''):
                code = text
            elif text:
                identifiers.append({'identifier': text, 'identifier_source': kind or 'EAD', 'note': box.get('label')})
        level = (element.get('level') or '').lower()
        kind = element.get('otherlevel') if level == 'otherlevel' else FOND_TYPES.get(level, level)
        values = {'length': None, 'extent': []}
        for box in did.findall('physdescstructured'):
            quantity, unit = r.raw(box.find('quantity')), r.raw(box.find('unittype'))
            r.use(box)
            if unit == 'ml' and re.fullmatch(r'[\d.,]+', quantity or ''):
                values['length'] = quantity
            else:
                values['extent'].append(' '.join(filter(None, (quantity, unit))))
            values['extent'].append(r.text(box.find('descriptivenote')))
        values['extent'] = joined(*values['extent'], *(r.text(e) for e in did.findall('physdesc')))
        odd = {'tipologieMateriali': [], 'tipoDescrizione': [], 'proprietario': []}
        notes = []
        for box in element.findall('odd'):
            odd.get(box.get('localtype'), notes).append(r.text(box))
        published = False
        for box in element.findall('processinfo'):
            text = ' '.join(''.join(box.itertext()).split()).lower()
            if not box.get('localtype') and text in ('pubblicata', 'non pubblicata'):
                published = text == 'pubblicata'
                r.use(box)
        fond = self.make(
            m.Fond, element, name=name or 'Senza nome', parent=parent, fond_type=kind, sequence_number=number,
            position=number, abstract=r.texts(did.findall('abstract')), history=r.texts(element.findall('custodhist')),
            description=r.texts(element.findall('scopecontent')),
            arrangement_note=r.texts(element.findall('arrangement')),
            related_materials=r.texts(element.findall('relatedmaterial')), published=published,
            type_materials=joined(*odd['tipologieMateriali']), description_type=joined(*odd['tipoDescrizione']),
            note=joined(*notes), **values, **self.conditions(element, m.Fond))
        self.register(code, element, fond, name)
        self.rows(m.FondIdentifier, did, fond, 'fond', identifiers)
        self.rows(m.FondName, did, fond, 'fond', (
            {'name': other, 'note': note, 'qualifier': 'OT'} for other, note in others if other))
        self.rows(m.FondOwner, element, fond, 'fond', ({'owner': owner} for owner in odd['proprietario']))
        self.rows(m.FondLang, did, fond, 'fond', self.languages(did))
        self.rows(m.FondEditor, element, fond, 'fond', self.editors(element))
        self.events(did, fond, self.dates(did))
        self.daos(element, fond)
        self.biography(element, fond, r.texts(element.findall('bioghist')))
        self.origins(did, fond)
        for entry in element.iterfind('controlaccess/genreform'):
            self.document_form(entry, fond)
        self.headings(element, m.RelFondHeading, 'fond', fond)
        self.rows(m.FondUrl, element, fond, 'fond', self.relations(element, fond, code))
        children = 0
        for child in self.components(element):
            if self.is_unit(child):
                self.unit(child, fond, parent and self.root_of(fond) or fond, None)
            else:
                children += 1
                self.fond(child, fond, children)
        return fond

    @staticmethod
    def root_of(fond):
        while fond.parent:
            fond = fond.parent
        return fond

    def origins(self, did, fond):
        """Produttori e conservatori: quelli descritti nel file, altrimenti nuove schede con il nome."""
        for box, model, rel, name in (('origination', m.Creator, m.RelCreatorFond, 'creator'),
                                      ('repository', m.Custodian, m.RelCustodianFond, 'custodian')):
            for entry in did.iterfind(f'{box}/*'):
                if entry.tag not in ('persname', 'famname', 'corpname', 'name'):
                    continue
                found = self.linked(entry.get('identifier'), model)
                if found and name == 'custodian':
                    self.r.use(entry.getparent())  # l'indirizzo è già nella sua scheda
                title = self.r.raw(entry)
                if not found and title:
                    kind = CREATOR_KINDS.get(entry.tag, 'C') if name == 'creator' else ''
                    found = self.made.get((name, kind, title))
                    if not found:
                        found = self.make(model, entry, **({'creator_type': kind} if kind else {}))
                        self.make(m.CreatorName if kind else m.CustodianName, entry, name=title, preferred=True,
                                  qualifier='AU', **{name: found})
                        self.made[name, kind, title] = found
                if found:
                    self.link(rel, fond=fond, **{name: found})

    def document_form(self, entry, fond):
        name, description, note = (self.part(entry, *k) for k in (('denominazione', None), ('descrizione',), ('note',)))
        name = name or self.r.raw(entry)
        if not name:
            return
        key = ('form', name, description, note)
        form = self.made.get(key)
        if not form:
            form = self.made[key] = self.make(m.DocumentForm, entry, name=name, description=description, note=note)
            for part in entry.findall("part[@localtype='compilatore']"):
                # nome, qualifica, tipo e data: chi scrive salta quelli vuoti
                pieces = (self.r.raw(part) or '').split(', ')
                values = {'edited_at': pieces.pop()} if len(pieces) > 1 and bounds(pieces[-1])[0] else {}
                if len(pieces) > 1 and pieces[-1] in EDITING_TYPES.values() or len(pieces) == 3:
                    values['editing_type'] = pieces.pop()
                if len(pieces) == 2:
                    values['qualifier'] = pieces.pop()
                self.make(m.DocumentFormEditor, part, document_form=form, name=', '.join(pieces), **values)
        self.r.use(entry)
        self.link(m.RelFondDocumentForm, fond=fond, document_form=form)

    # --- unità -------------------------------------------------------------------------------

    def unit(self, element, fond, root, parent):
        r, did = self.r, element.find('did')
        if did is None:
            did = element.makeelement('did')
        self.sequence += 1
        title, others, given = self.title(did)
        for other, label in others:
            r.report('unittitle', element, other)
        other = (element.get('otherlevel') or '').strip().lower() or None
        values = {'unit_type': UNIT_TYPES.get(other, other)}
        if (element.get('level') or '').lower() == 'item' or other in SC2_TYPES:
            values['unit_type'] = 'unità documentaria'
        if other in SC2_TYPES:
            values['sc2_tsk'] = SC2_TYPES[other]
        if other in FILE_TYPES:
            values.update(unit_type=UNIT_TYPES[None], file_type=FILE_TYPES[other])

        code, references, identifiers, context, identification = self.unit_ids(did, values)
        card, techniques, scales = self.unit_physical(did, values)
        box = did.find('container')
        if box is not None:
            values.update(physical_container_title=r.raw(box), physical_container_type=box.get('localtype'),
                          physical_container_number=box.get('containerid'))

        notes, odd = [], {}
        for box in did.findall('origination'):
            names = [r.raw(e) for e in box if e.tag in ('name', 'persname', 'corpname', 'famname')]
            if any(names):
                notes.append(f"{box.get('label') or 'Produttore'}: {'; '.join(filter(None, names))}")
        lines = '\n'.join(notes)
        notes = []
        for box in element.findall('odd'):
            kind = box.get('localtype')
            if kind in (None, 'note') or not re.match('fsc_|iccd_|intestatario|Elementi|NumeroTav|DataRapp', kind):
                notes.append(r.text(box))
            else:
                odd.setdefault(kind, []).append(box)
        first_is_list = notes and element.find('odd') is not None and element.find('odd/p') is None
        note = joined(*notes)
        note = '\n'.join(filter(None, (lines, note))) if first_is_list else joined(lines, note)
        holder = [r.pairs(b) for b in odd.get('intestatario', [])]
        if holder and holder[0]:
            values['fsc_surname'], values['fsc_name'] = holder[0][0]
        arrangement = [b for b in element.findall('processinfo') if b.get('localtype') != 'compilatori']
        abstracts = [r.text(e) for e in did.findall('abstract')]
        related = [b for b in element.findall('relatedmaterial') if b.get('localtype') != 'fascicoloEdilizia']
        unit = self.make(
            m.Unit, element, title=title or 'Senza titolo', given_title=given, fond=fond, root_fond=root,
            parent=parent, sequence_number=self.sequence, position=self.sequence,
            content=joined(*abstracts, r.texts(element.findall('scopecontent'))), note=note,
            arrangement_note=r.texts(arrangement + element.findall('arrangement')),
            related_materials=r.texts(related), physical_description=joined(*(r.text(e) for e in did.findall('physdesc'))),
            **values, **self.conditions(element, m.Unit))
        self.register(code, element, unit, title)

        def rows(model, found, box=element):
            self.rows(model, box, unit, 'unit', found)

        rows(m.UnitIdentifier, identifiers, did)
        rows(m.UnitOtherReferenceNumber, references, did)
        rows(m.UnitLang, self.languages(did), did)
        rows(m.UnitEditor, self.editors(element))
        rows(m.UnitDamage, ({'code': c, 'note': n} for b in element.findall("phystech[@localtype='danni']")
                            for c, n in r.pairs(b)))
        self.events(did, unit, self.dates(did))
        self.daos(element, unit)
        for name, model, field in (('codes', m.FscCode, 'code'), ('opens', m.FscOpen, 'open'),
                                   ('closes', m.FscClose, 'close')):
            rows(model, ({field: v, 'note': n} for b in odd.get(f'fsc_{name}', []) for v, n in r.pairs(b)))
        rows(m.FscOrganization, ({'organization': r.raw(b)} for b in odd.get('fsc_organizations', [])))
        rows(m.FscNationality, ({'nationality': r.raw(b)} for b in odd.get('fsc_nationalities', [])))
        rows(m.Sc2TextualElement, ({'isri': r.raw(b)} for b in odd.get('ElementiTestuali', [])))
        rows(m.Sc2VisualElement, ({'stmd': r.raw(b)} for b in odd.get('ElementiFigurati', [])))
        rows(m.Sc2Technique, ({'mtct': v} for v in techniques))
        rows(m.Sc2Scale, ({'sca': v} for v in scales))
        for field, kind in (('dpgf', 'NumeroTavola'), ('lrd', 'DataRappresentazione')):
            card[field] = joined(*(r.raw(b) for b in odd.get(kind, [])))
        self.sc2(element, unit, card)
        self.iccd(element, unit, odd)
        self.building(element, unit, context, identification)
        self.headings(element, m.RelUnitHeading, 'unit', unit)
        rows(m.UnitUrl, self.relations(element, unit, code))
        for child in self.components(element):
            # dentro un'unità stanno solo sottounità, qualunque livello dica il file
            self.unit(child, fond, root, unit)

    def unit_ids(self, did, values):
        r, code, references, identifiers, contexts, identification = self.r, None, [], [], [], {}
        fields = {'segnaturaProvvisoriaNumero': 'tmp_reference_number', 'segnaturaProvvisoriaTesto': 'tmp_reference_string',
                  'busta': 'folder_number', 'numFascicolo': 'file_number', 'segnaturaAttuale': 'reference_number',
                  'ordinamentoLettera': 'sort_letter', 'ordinamentoNumero': 'sort_number'}
        building = {'classificazione': 'classification', 'fascicolo': 'number', 'subfascicolo': 'sub_number'}
        person = {'codice': 'code', 'categoria': 'category', 'classe': 'identification_class', 'anno': 'file_year'}
        for box in did.findall('unitid'):
            kind, text = box.get('localtype'), ''.join(box.itertext()).strip()
            if kind == 'titolario':
                found = m.Classification.objects.filter(code=text).first() \
                    or m.Classification.objects.filter(name=box.get('label') or text).first()
                if found:
                    values['classification'] = found
                    r.use(box)
                continue
            r.use(box)
            if not text or kind == 'numeroOrdinamento':
                continue
            if not kind and not code and CODE.fullmatch(text):
                code = text
            elif kind in fields:
                values[fields[kind]] = text
            elif kind == 'altraSegnatura':
                references.append({'other_reference_number': text, 'qualifier': box.get('label'),
                                   'note': box.get('altrender')})
            elif kind in building:
                if not contexts or building[kind] in contexts[-1]:
                    contexts.append({})
                contexts[-1][building[kind]] = text
            elif kind in person:
                identification[person[kind]] = text
            elif kind and (box.get('identifier') or kind.lower() in IDENTIFIER_KINDS):
                identifiers.append({'identifier': text, 'identifier_source': kind, 'note': box.get('label')})
            elif not kind and not values.get('reference_number'):
                values['reference_number'] = text
            else:
                references.append({'other_reference_number': text, 'qualifier': kind, 'note': box.get('label')})
        return code, references, identifiers, contexts, identification

    def unit_physical(self, did, values):
        r, card, techniques, scales, extents = self.r, {}, [], [], []
        facets = {'Esecuzione': 'mtce', 'Tiporappresentazione': 'sdtt', 'Sottotiporappresentazione': 'sdts',
                  'altezza': 'misa', 'larghezza': 'misl', 'Orientamento': 'ort'}
        for box in did.findall('physdescstructured'):
            quantity, kind = r.raw(box.find('quantity')), r.raw(box.find('unittype'))
            r.use(box)
            known = kind and (self.icar or m.Term.objects.filter(
                vocabulary__name='units.physical_type', term_value__iexact=kind).exists())
            if known and 'physical_type' not in values:
                values['physical_type'] = kind
                kind = None
            extents.append(' '.join(filter(None, (quantity, kind))))
            for facet in box.findall('physfacet'):
                text, name = r.raw(facet), facet.get('localtype')
                if name == 'Tecnica':
                    techniques.append(text)
                elif name == 'Scala':
                    scales.append(text)
                elif name in facets:
                    card[facets[name]] = text
                elif name in (None, 'Supporto') and 'medium' not in values:
                    values['medium'] = text
                elif text:
                    r.report('physfacet', facet, text)
            place = box.find("descriptivenote//geogname[@localtype='Luogorappresentato']")
            if place is not None:
                card['lrc'] = r.raw(place)
            else:
                extents.append(r.text(box.find('descriptivenote')))
        values['extent'] = joined(*extents)
        return card, techniques, scales

    def sc2(self, element, unit, card):
        for box in element.findall('controlaccess'):
            for entry in box.findall("subject[@localtype='Soggetto']"):
                card['sgti'] = joined(card.get('sgti'), self.r.raw(entry))
            for entry in box.findall('name'):
                if entry.get('localtype') == 'Autore':
                    author = self.make(m.Sc2Author, entry, unit=unit, autr=self.part(entry, 'Ruolo'),
                                       autn=self.part(entry, 'Autore'), auta=self.part(entry, 'DatiAnagrafici'))
                    for part in entry.findall("part[@localtype='Attribuzione']"):
                        self.make(m.Sc2AttributionReason, part, sc2_author=author, autm=self.r.raw(part))
                    self.r.use(entry)
                elif entry.get('localtype') == 'Committente':
                    card['cmmr'] = self.part(entry, 'numerocommessa') or card.get('cmmr')
                    names = [self.r.raw(p) for p in entry.findall("part[@localtype='Committente']")]
                    note = self.part(entry, 'notecommittenza')
                    if names or note:
                        commission = self.make(m.Sc2Commission, entry, unit=unit, cmmc=note)
                        for name in names:
                            self.make(m.Sc2CommissionName, entry, sc2_commission=commission, cmmn=name)
                    self.r.use(entry)
        if any(card.values()):
            self.make(m.Sc2, element, unit=unit, card_type=unit.sc2_tsk or 'SC2', **card)

    def iccd(self, element, unit, odd):
        def fields(box):
            return {k: v for k, v in self.r.pairs(box) if k}
        cards = [fields(b) for b in odd.get('iccd_scheda', [])]
        subjects = [p for b in odd.get('iccd_soggetti', []) for p in self.r.pairs(b)]
        authors = [fields(b) for b in odd.get('iccd_autore', [])]
        allowed = {f.name for model in (m.IccdDescription, m.IccdAuthor, m.IccdTechSpec)
                   for f in model._meta.concrete_fields if not f.is_relation}
        clean = lambda row: {k: v for k, v in row.items() if k in allowed}
        if cards or subjects or authors:
            card = self.make(m.IccdDescription, element, unit=unit, **clean(cards[0] if cards else {}))
            for kind, subject in subjects:
                self.make(m.IccdSubject, element, iccd_description=card, subject=subject or '', subject_type=kind)
            for author in authors:
                values = {'name': '', **clean(author)}
                card.authors.add(m.IccdAuthor.objects.filter(**values).first() or self.make(
                    m.IccdAuthor, element, **values))
        for box in odd.get('iccd_dati_tecnici', [])[:1]:
            self.make(m.IccdTechSpec, box, unit=unit, **clean(fields(box)))
        for box in odd.get('iccd_danni', []):
            self.rows(m.IccdDamage, box, unit, 'unit',
                      ({'code': c, 'description': d} for c, d in self.r.pairs(box)))

    def building(self, element, unit, contexts, identification):
        """Fascicolo di edilizia: righe ricomposte nell'ordine in cui le scrive l'export."""
        r = self.r
        context, opera, cadastral, land, edil = (contexts or [{}])[0], {}, [], [], []
        lands, designers = [], []
        for ref in element.iterfind("relatedmaterial[@localtype='fascicoloEdilizia']/archref"):
            for entry in ref:
                text, kind = r.raw(entry), entry.get('localtype')
                parts = {p.get('localtype'): r.raw(p) for p in entry.findall('part')}
                if entry.tag == 'title':
                    if 'oggettoLicenza' in parts:
                        context['request'] = text
                elif entry.tag == 'persname' and entry.get('relator') == 'richiedente':
                    context['applicant'] = text
                elif entry.tag == 'persname':
                    designers.append({'designer_name': parts.get(None), 'designer_role': parts.get('ruoloProgettista')})
                elif entry.tag == 'date':
                    name = {'annoLicenza': 'license_year', 'dataLicenza': 'license_date',
                            'annoAbitabilita': 'habitability_year', 'dataAbitabilita': 'habitability_date'}.get(kind)
                    if name:
                        context[name] = text
                elif entry.tag == 'abbr':
                    expan = entry.get('expan')
                    if expan in ('approvato', 'respinto'):
                        opera['status'] = 'approved' if expan == 'approvato' else 'rejected'
                    else:
                        opera['is_present'] = expan == 'fascicoloPresente'
                elif entry.tag == 'subject':
                    opera.update(building_name=parts.get('denominazioneEdificio'), building_type=parts.get('tipoEdificio'))
                elif entry.tag == 'geogname' and kind == 'datiCatastali':
                    cadastral.append({'way_code': parts.get('codiceVia'), 'municipality_code': parts.get('numero'),
                                      'cadastral_municipality': parts.get('comuneCatastale')})
                elif entry.tag == 'geogname':
                    opera.update(place_name=parts.get('nomeLuogo'), house_number=parts.get('numeroCivico'),
                                 district=parts.get('quartiere'), place_type=entry.get('relator'))
                elif entry.tag == 'num':
                    names = {'numeroLicenza': 'license_number', 'numeroProtocolloSezionale': 'protocol_number',
                             'numeroAbitabilita': 'habitability_number'}
                    if kind in names:
                        context[names[kind]] = text
                    elif kind == 'foglio':
                        if not cadastral or 'paper_code' in cadastral[-1]:
                            cadastral.append({})
                        cadastral[-1]['paper_code'] = text
                    elif kind == 'numeroParticellaFondiaria':
                        lands.append({'land_parcel_number': text})
                    else:
                        field = {'numeroFrazionamentoParticellaFondiaria': (land, 'fract_land_parcel_number'),
                                 'numeroParticellaEdilizia': (land, 'edil_parcel_number'),
                                 'numeroFrazionamentoParticellaEdilizia': (edil, 'fract_edil_parcel_number'),
                                 'porzioneMateriale': (edil, 'material_portion')}.get(kind)
                        if field:
                            if not field[0] or field[1] in field[0][-1]:
                                field[0].append({})
                            field[0][-1][field[1]] = text
            r.use(ref.getparent())
        for model, found in ((m.FeContext, ([context] if context else []) + contexts[1:]),
                             (m.FeIdentification, [identification]),
                             (m.FeOpera, [opera]), (m.FeDesigner, designers), (m.FeCadastral, cadastral),
                             (m.FeLandParcel, lands), (m.FeFractLandParcel, land), (m.FeFractEdilParcel, edil)):
            self.rows(model, element, unit, 'unit', found)

    # --- fonti -------------------------------------------------------------------------------

    def source(self, ead):
        r, control = self.r, ead.find('control')
        code = (control.findtext('recordid') or '').strip()
        self.service(control)
        r.use(*control.iter('maintenancehistory'), ead.find('archdesc'))
        stated = {b.get('localtype'): r.raw(b) for b in control.findall('filedesc/editionstmt/edition')}
        kind = m.SourceType.objects.filter(source_type__iexact=stated.get('typology') or '').order_by('code').first()
        if not kind and (stated.get('typology') or 'fonte archivistica').lower() != 'fonte archivistica':
            r.report('Tipologia della fonte sconosciuta', ead, stated['typology'])
        date = control.find('filedesc/publicationstmt/date')
        values = {}
        for box in control.findall('filedesc/notestmt/controlnote'):
            name = box.get('localtype')
            if name == 'pagineCitate':
                target, _, pages = (r.raw(box) or '').partition(': ')
                self.pages[code, target] = pages
            elif name in ('identifier', 'book_title', 'periodical', 'volume', 'issue', 'pages', 'related_item',
                          'related_item_specs', 'institution', 'legacy_authors', 'legacy_description'):
                values[name] = r.raw(box)
            else:
                values['abstract'] = joined(values.get('abstract'), r.text(box))
        titles = control.find('filedesc/titlestmt')
        authors = {'curator': [], 'curatore': []}
        other = []
        for author in titles.findall('author'):
            authors.get((author.get('localtype') or '').lower(), other).append(r.raw(author))
        text = r.raw(date)
        year = (date.get('normal') or '') if date is not None else ''
        title = r.raw(titles.find('titleproper'))
        source = self.make(
            m.Source, ead, title=title, short_title=r.raw(titles.find('subtitle')),
            author='; '.join(filter(None, other)), editor='; '.join(filter(None, authors['curator'] + authors['curatore'])),
            publisher=r.raw(control.find('filedesc/publicationstmt/publisher')),
            place=r.raw(control.find('filedesc/publicationstmt/address/addressline')),
            date_string=None if text == year else text, year=year[:4] if re.match(r'\d{4}', year) else None,
            source_type_code=(kind.parent_code or kind.code) if kind else 3,
            source_subtype_code=kind.code if kind and kind.parent_code else None,
            finding_aid_published=stated.get('published') == 'si', **values)
        self.register(code, ead, source, title)
        urls = []
        for box in control.findall('representation'):
            if box.get('localtype') == 'oggettoDigitale':
                self.digital(box, source, box.get('href'), ''.join(box.itertext()).strip())
            else:
                note = r.raw(box)
                urls.append({'url': box.get('href') or note, 'note': None if note == box.get('href') else note})
        self.rows(m.SourceUrl, control, source, 'source', urls)

    # --- EAC-CPF -------------------------------------------------------------------------------

    def cpf(self, eac):
        body = eac.find('cpfDescription')
        identity = body.find('identity') if body is not None else None
        if identity is None:
            raise XMLImportError('Una scheda EAC-CPF non contiene l\'identità (cpfDescription/identity).')
        control = eac.find('control')
        code, others, editors = '', [], []
        if control is not None:
            code = (control.findtext('recordId') or '').strip()
            others = [(self.r.raw(e), unquote_plus(e.get('localType') or 'altro'))
                      for e in control.findall('otherRecordId')]
            self.service(control)
            editors = self.maintenance(control)
        kind = self.r.raw(identity.find('entityType'))
        if identity.find("entityId[@localType='schedaAnagrafica']") is not None:
            self.anagraphic(eac, body, identity, code, others)
        elif identity.get('localType') == 'profiloIstituzionale':
            self.institution(eac, body, identity, code, others, editors)
        else:
            self.creator(eac, body, identity, kind, code, others, editors)

    def exist_dates(self, body):
        rows, box = [], body.find('description/existDates')
        if box is None:
            return rows
        for element in box.iter('dateRange', 'date'):
            self.r.use(element)
            span = [element.find('fromDate'), element.find('toDate')] if element.tag == 'dateRange' else [element]
            sides = []
            for side in span:
                if side is None:
                    sides.append(None)
                    continue
                exact = side.get('standardDate')
                first, last = exact or side.get('notBefore'), exact or side.get('notAfter')
                sides.append((*bounds(first or last, last), self.r.raw(side)))
            rows.append(event_values(sides[0] or (None, None, ''), sides[1] if len(sides) > 1 else None))
        notes = [self.r.text(p) for p in box.findall('descriptiveNote/p')]
        for row, note in zip(rows, notes):
            row['note'] = note
        for note in notes[len(rows):]:
            self.r.report('existDates', box, note)
        return rows

    def places(self, body, events):
        """Luoghi delle date (localType "inizio"/"fine" e numero) e sede."""
        residence = None
        for place in body.iterfind('description/place') if body is not None else ():
            entry, role = place.find('placeEntry'), (self.r.raw(place.find('placeRole')) or '').lower()
            match = re.fullmatch(r'(inizio|fine)(\d+)', place.get('localType') or '')
            side = {'inizio': 'start', 'fine': 'end'}[match[1]] if match else \
                'start' if 'nascita' in role else 'end' if 'morte' in role else None
            index = int(match[2]) - 1 if match else 0
            if side and index < len(events) and not events[index].get(f'{side}_date_place'):
                events[index][f'{side}_date_place'] = self.r.raw(entry)
            elif not side and residence is None:
                residence = self.r.raw(entry)
        return residence

    def creator(self, eac, body, identity, kind, code, others, editors):
        r = self.r
        kind = CREATOR_KINDS.get(kind, 'C')
        parallel = identity.findall('nameEntryParallel/nameEntry')
        entries = parallel + identity.findall('nameEntry')
        names = []
        for entry in entries:
            types = {p.get('localType') for p in entry.findall('part')}
            last, first = self.part(entry, 'cognome'), self.part(entry, 'nome')
            name = self.part(entry, 'denominazione', None)
            other = not name and not (last or first)
            name = name or (' '.join(filter(None, (last, first))) if not other else self.part(entry, *types))
            qualifier = 'AU' if not names else 'PA' if entry in parallel else 'AC' if 'acronimo' in types else 'OT'
            if name:
                names.append({'name': name, 'last_name': last, 'first_name': first, 'preferred': not names,
                              'qualifier': qualifier})
        events = self.exist_dates(body)
        residence = self.places(body, events)
        statuses = [{'legal_status': LEGAL_STATUSES.get((t or '').lower(), t), 'note': r.text(b.find('descriptiveNote'))}
                    for b in body.iterfind('description//legalStatus') for t in [r.raw(b.find('term'))]]
        activities, id_notes, name_notes, note, corporate = [], {}, [], None, None
        for box in body.findall('description/localDescription'):
            local = box.get('localType') or ''
            if local not in ('residenza', 'tipologiaEnte', 'attivita', 'identificativo', 'note') \
                    and not local.startswith('denominazione_'):
                continue
            term, text = r.raw(box.find('term')), r.text(box.find('descriptiveNote'))
            if local == 'residenza':
                residence = term
            elif local == 'tipologiaEnte':
                corporate = text or reverse(out.CORPORATE_TYPES, term) or term
            elif local == 'attivita':
                activities.append({'activity': term, 'note': text})
            elif local == 'identificativo':
                id_notes[term] = text
            elif local == 'note':
                note = joined(note, text)
            else:
                name_notes.append((local.removeprefix('denominazione_'), term, text))
        for field, value, name in name_notes:
            row = next((n for n in names if n['name'] == name), names[0] if names else None)
            if row is not None and field in ('note', 'note_p', 'note_cf', 'patronymic', 'nickname'):
                row[field] = value
        for box in body.findall('description/functions/function') + body.findall('description/function'):
            activities.append({'activity': r.raw(box.find('term')), 'note': r.text(box.find('descriptiveNote'))})
        abstract = joined(*(r.raw(e) for e in body.findall('description/biogHist/abstract')))
        histories = []
        for box in body.findall('description/biogHist'):
            for child in box.findall('abstract'):  # già letto
                box.remove(child)
            histories.append(r.text(box))
        corporate_type = None
        if corporate:
            corporate_type = m.CreatorCorporateType.objects.filter(corporate_type__iexact=corporate).first() \
                or m.CreatorCorporateType.objects.create(corporate_type=corporate[:255])
        creator = self.make(
            m.Creator, eac, creator_type=kind, creator_corporate_type=corporate_type, residence=residence,
            abstract=abstract, history=joined(*histories), note=note)
        self.register(code, eac, creator, names[0]['name'] if names else None)
        for model, found in (
                (m.CreatorName, names), (m.CreatorLegalStatus, statuses), (m.CreatorActivity, activities),
                (m.CreatorEditor, editors),
                (m.CreatorIdentifier, ({'identifier': i, 'identifier_source': s, 'note': id_notes.pop(i, None)}
                                       for i, s in others))):
            self.rows(model, eac, creator, 'creator', found)
        self.events(eac, creator, events)
        self.later.append(lambda: self.creator_relations(eac, body, creator, code))

    def creator_relations(self, eac, body, creator, code):
        urls = []
        for box in body.findall('relations/cpfRelation'):
            target = href(box) or box.findtext('relationEntry')
            institution, other = self.linked(target, m.Institution), self.linked(target, m.Creator)
            if institution:
                self.link(m.RelCreatorInstitution, creator=creator, institution=institution)
                self.r.use(box)
            elif other:
                note = self.r.raw(box.find('descriptiveNote')) or ''
                kind = note.rsplit(': ', 1)[0] if ': ' in note else None
                m.RelCreatorCreator.objects.create(creator=creator, related_creator=other, association_type=kind)
                self.r.use(box)
        for box in body.findall('relations/resourceRelation'):
            target, entry = href(box) or '', box.find('relationEntry')
            kind = entry.get('localType') if entry is not None else None
            fond = self.linked(target, m.Fond)
            if fond:
                self.link(m.RelCreatorFond, creator=creator, fond=fond)
                self.r.use(box)
            elif self.link_source(m.RelCreatorSource, 'creator', creator, code, target, box):
                pass
            elif kind == 'oggettoDigitale':
                self.digital(box, creator, target, ''.join(entry.itertext()).strip())
            elif kind == 'URI' or re.match('https?://', target):
                note = self.r.raw(entry)
                self.r.use(box)
                urls.append({'url': target, 'note': None if note == target else note, 'position': len(urls) + 1})
        self.rows(m.CreatorUrl, eac, creator, 'creator', urls)

    def institution(self, eac, body, identity, code, others, editors):
        r = self.r
        name = ' '.join(filter(None, (r.raw(e) for e in identity.findall('nameEntry')[:1])))
        note = [r.text(b.find('descriptiveNote')) for b in body.findall("description/localDescription[@localType='note']")]
        r.use(*body.findall("description/localDescription[@localType='note']"))
        institution = self.make(
            m.Institution, eac, name=name or 'Senza nome', description=r.texts(body.findall('description/biogHist')),
            note=joined(*note), **(dict(zip(('identifier', 'identifier_source'), others[0])) if others else {}))
        for value, kind in others[1:]:
            r.report('otherRecordId', eac, f'{value} ({kind})')
        self.register(code, eac, institution, name)
        self.rows(m.InstitutionEditor, eac, institution, 'institution', editors)

        def relate():
            for box in body.findall('relations/cpfRelation'):
                creator = self.linked(href(box) or box.findtext('relationEntry'), m.Creator)
                if creator:
                    self.r.use(box)
                    self.link(m.RelCreatorInstitution, creator=creator, institution=institution)
        self.later.append(relate)

    def anagraphic(self, eac, body, identity, code, others):
        r = self.r
        r.use(*identity.findall('entityId'))
        entry = identity.find('nameEntry')
        name, surname = (self.part(entry, k) for k in ('nome', 'cognome')) if entry is not None else (None, None)
        if entry is not None and not (name or surname):
            surname = r.raw(entry)
        values = {}
        span = body.find('description/existDates/dateRange')
        if span is not None:
            for field, tag in (('start_date', 'fromDate'), ('end_date', 'toDate')):
                side = span.find(tag)
                if side is not None:
                    text = r.raw(side)
                    values[field] = side.get('standardDate') or text
        rows = [{}]
        self.places(body, rows)
        kind = body.find("description/localDescription[@localType='tipologia']")
        person = self.make(
            m.Anagraphic, eac, name=name, surname=surname, start_date_place=rows[0].get('start_date_place'),
            end_date_place=rows[0].get('end_date_place'), anagraphic_type=r.raw(kind), **values)
        self.register(code, eac, person, ' '.join(filter(None, (name, surname))))
        self.rows(m.AnagIdentifier, eac, person, 'anagraphic', (
            {'identifier': i, 'qualifier': q} for i, q in others))

    # --- SCONS2 --------------------------------------------------------------------------------

    def custodian(self, scons):
        r = self.r
        names = []
        for box in scons.findall('denominazione'):
            kind = box.get('qualifica')
            language = box.get('lingua')
            names.append({
                'name': r.raw(box) or '', 'preferred': kind == 'principale' and not any(n['preferred'] for n in names),
                'qualifier': {'principale': 'AU', 'parallela': 'PA', 'acronimo': 'AC'}.get(kind, 'OT'),
                'note': f'codice lingua: {language}' if language and language != 'nnn' else None})
        if names and not any(n['preferred'] for n in names):
            names[0].update(preferred=True, qualifier='AU')
        name = next((n['name'] for n in names if n['preferred']), None)
        ids = scons.find('identificativi')
        code, identifiers = '', []
        if ids is not None:
            code = (ids.findtext('identificativo') or '').strip()
            r.use(ids)
            identifiers = [{'identifier': r.raw(e), 'identifier_source': e.get('tipo') or 'altro'}
                           for e in ids.findall('altroidentificativo')]
        kind = r.raw(scons.find('tipologia'))
        kind = reverse(out.CUSTODIAN_TYPES, kind) or (kind or '').removeprefix('TesauroSAN/').replace('_', ' ')
        kind = None if kind in ('', 'altro') else kind
        values, owners, history, notes, last = {}, [], [], {}, None
        for block in re.split(r'\n\n(?=\S)', self.description(scons)):
            label, _, text = block.partition(': ')
            if label in CUSTODIAN_LABELS and text:
                last = CUSTODIAN_LABELS[label]
                values[last] = text
            elif label == 'Proprietà' and text:
                owners += [{'owner': line} for line in text.split('\n') if line.strip()]
            elif label == 'Note agli identificativi' and text:
                notes = dict(line.split(': ', 1) for line in text.split('\n') if ': ' in line)
            elif last and label != 'Date':  # altro paragrafo dello stesso campo
                values[last] += f'\n\n{block}'
            elif block.strip():
                history.append(block)
        for row in identifiers:
            row['note'] = notes.get(row['identifier'])
        places = scons.findall('localizzazioni/localizzazione')
        private = {p.get('privato') for p in places}
        kinds = None
        if kind:
            kinds = m.CustodianType.objects.filter(custodian_type__iexact=kind).first() \
                or m.CustodianType.objects.create(custodian_type=kind[:255])
        custodian = self.make(
            m.Custodian, scons, custodian_type=kinds, history='\n\n'.join(history), services=r.text(scons.find('servizi')),
            legal_status='PU' if private == {'N'} else None,
            accessibility=joined(*(r.text(e) for e in scons.iterfind('localizzazioni/localizzazione/orario'))), **values)
        self.register(code, scons, custodian, name)
        rows = lambda model, found: self.rows(model, scons, custodian, 'custodian', found)
        rows(m.CustodianName, names)
        rows(m.CustodianIdentifier, identifiers)
        rows(m.CustodianOwner, owners)
        for place in places:
            self.building_of(place, custodian, name)
        editors = []
        for event in scons.findall('info/evento'):
            agent = r.raw(event.find('agente/denominazione')) or r.raw(event.find('agente'))
            r.use(event)
            if agent:
                who, _, role = agent.partition(', ')
                editors.append({'name': who, 'qualifier': role or None, 'edited_at': event.get('dataEvento'),
                                'editing_type': event.get('tipologia') or EDITING_TYPES.get(event.get('tipoEvento'))})
        rows(m.CustodianEditor, editors)

        def relate():
            urls = []
            for box in scons.findall('relazioni/relazione'):
                target = box.get('href')
                fond = self.linked(target or box.text, m.Fond)
                if fond:
                    r.use(box)
                    self.link(m.RelCustodianFond, custodian=custodian, fond=fond)
                elif self.link_source(m.RelCustodianSource, 'custodian', custodian, code, target, box):
                    pass
                elif box.get('label') == 'oggettoDigitale':
                    self.digital(box, custodian, target, (box.text or '').strip())
                elif box.get('tipo') == 'URL' and target:
                    note = r.raw(box)
                    urls.append({'url': target, 'note': None if note == target else note, 'position': len(urls) + 1})
            rows(m.CustodianUrl, urls)
        self.later.append(relate)

    def description(self, scons):
        box = scons.find('descrizione')
        self.r.use(box)
        return (''.join(box.itertext()).strip() if box is not None else '')

    def building_of(self, place, custodian, name):
        r, address = self.r, place.find('indirizzo')
        title = r.raw(place.find('denominazione'))
        values = {}
        if address is not None:
            values = {'address': address.get('denominazioneStradale'), 'postcode': address.get('cap'),
                      'state': address.get('provincia'), 'city': address.get('comune'),
                      'country': 'Italia' if address.get('paese') == 'ITA' else address.get('paese'),
                      'description': r.raw(address)}
        if title != name or any(v for k, v in values.items() if k != 'country'):
            if place.get('consultazione') == 'S':
                values['custodian_building_type'] = 'sede di consultazione'
            self.make(m.CustodianBuilding, place, custodian=custodian, name=title, **values)
        self.rows(m.CustodianContact, place, custodian, 'custodian', (
            {'contact': r.raw(c), 'contact_type': CONTACT_TYPES.get(c.get('tipo'), c.get('tipo') or ''),
             'contact_note': c.get('label')} for c in place.findall('contatto')))
