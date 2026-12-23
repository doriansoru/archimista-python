"""
Parti comuni agli export XML (ICAR-IMPORT, CAT-SAN, METS-SAN): scrittura degli elementi,
date, nomi, lettura a blocchi delle tabelle collegate e file degli oggetti digitali.
"""

import logging
import os
import re
from django.utils import timezone
from collections import defaultdict
from urllib.parse import quote

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from lxml import etree

from archimista_python.archive.models import (
    Creator, Custodian, DigitalObject, Event, Fond, RelCreatorFond, RelCreatorSource,
    RelCustodianFond, RelCustodianSource, RelFondSource, RelUnitSource, Source, Unit,
)

logger = logging.getLogger(__name__)

# Nome del sistema di provenienza nei tracciati ICAR e SAN
PROVIDER = getattr(settings, 'ARCHIMISTA_PROVIDER', 'Archimista')

XSI = 'http://www.w3.org/2001/XMLSchema-instance'
XLINK = 'http://www.w3.org/1999/xlink'

_INVALID = re.compile('[^\t\n\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]')
NMTOKEN = re.compile(r'[\w.:\-]+\Z')
_CHUNK = 5000


# --- elementi -----------------------------------------------------------------------------

def clean(value):
    """Testo ammesso in XML 1.0 (niente caratteri di controllo)."""
    return _INVALID.sub('', re.sub(r'\r\n?', '\n', str(value)))


def blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def sub(parent, tag, text=None, **attrs):
    """Aggiunge un elemento nello stesso namespace del padre. Gli attributi vuoti si omettono;
    "xlink_href" diventa xlink:href, un "_" finale serve per le parole riservate."""
    element = etree.SubElement(parent, f'{{{etree.QName(parent).namespace}}}{tag}')
    set_attrs(element, **attrs)
    if text is not None:
        element.text = clean(text)
    return element


def set_attrs(element, **attrs):
    for key, value in attrs.items():
        if blank(value):
            continue
        name = f'{{{XLINK}}}{key[6:]}' if key.startswith('xlink_') else key.rstrip('_')
        element.set(name, clean(value))


def opt(parent, tag, text, **attrs):
    """Come sub(), ma solo se c'è un testo."""
    return None if blank(text) else sub(parent, tag, text, **attrs)


def uri(value):
    """Indirizzo valido come xs:anyURI."""
    value = re.sub(r'%(?![0-9A-Fa-f]{2})', '%25', clean(value).strip())
    return quote(value, safe="%/:=&?~#+!$,;'@()*")


def indent(element, stop, level=0):
    """Indenta senza entrare negli elementi a contenuto misto (`stop`), dove spazi e a capo
    in più cambierebbero il testo."""
    children = list(element)
    if not children or etree.QName(element).localname in stop:
        return
    pad = '\n' + '  ' * (level + 1)
    element.text = pad
    for child in children:
        indent(child, stop, level + 1)
        child.tail = pad
    children[-1].tail = '\n' + '  ' * level


def write_xml(root, path, stop=()):
    indent(root, stop)
    etree.ElementTree(root).write(path, encoding='UTF-8', xml_declaration=True)


def timestamp(value):
    """Senza fuso orario, come vogliono i tracciati: quindi nell'ora locale."""
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    return value.strftime('%Y-%m-%dT%H:%M:%S')


def truncate(text, length):
    """Accorcia a una parola intera: solo dove il tracciato impone un limite."""
    if len(text) <= length:
        return text
    return text[:length - 1].rsplit(None, 1)[0] + '…'


# --- valori delle schede ------------------------------------------------------------------

def coded(obj, field):
    """Valore di un campo a vocabolario: il testo oppure il termine collegato."""
    value = getattr(obj, field, None)
    if blank(value):
        term = getattr(obj, f'{field}_term', None)
        value = (term.term_value or term.term) if term else None
    return None if blank(value) else str(value).strip()


def date_text(event, side):
    """Data iniziale o finale come la mostra la scheda."""
    display = (getattr(event, f'{side}_date_display') or '').strip()
    first, last = getattr(event, f'{side}_date_from'), getattr(event, f'{side}_date_to')
    first, last = first or last, last or first
    # la scheda registra "1850-01-01" anche quando si è indicato solo l'anno (o il mese)
    if first and first != last and display in ('', first.isoformat()):
        if (first.month, first.day, last.month, last.day) == (1, 1, 12, 31):
            years = [f'{first.year:04}', f'{last.year:04}']
            return years[0] if years[0] == years[1] else ' - '.join(years)
        if (first.year, first.month) == (last.year, last.month):
            return first.isoformat()[:7]
        return f'{first.isoformat()} - {last.isoformat()}'
    return display or (first.isoformat() if first else '')


def full_date(event):
    """Datazione completa: "inizio - fine"."""
    parts = [text for text in (date_text(event, 'start'), date_text(event, 'end')) if text]
    if len(parts) == 2 and parts[0] == parts[1]:
        parts.pop()
    return ' - '.join(parts) or (event.legacy_display_date or '').strip()


def san_range(event):
    """Datazione normalizzata SAN: AAAAMMGG oppure AAAAMMGG/AAAAMMGG."""
    start = event.start_date_from or event.start_date_to
    end = event.end_date_to or event.end_date_from
    start = start.isoformat().replace('-', '') if start else '00000101'
    end = end.isoformat().replace('-', '') if end else '99991231'
    return start if start == end else f'{start}/{end}'


def person_or_name(name):
    if not blank(name.name):
        return name.name.strip()
    return ' '.join(p.strip() for p in (getattr(name, 'last_name', None),
                                        getattr(name, 'first_name', None)) if not blank(p))


def split_names(names):
    """(denominazione principale, altri nomi) tra quelli compilati."""
    names = sorted((n for n in names if person_or_name(n)), key=lambda n: (not n.preferred, n.pk))
    return (person_or_name(names[0]) if names else 'Senza nome'), names[1:]


# --- lettura dei dati ---------------------------------------------------------------------

def chunks(ids):
    ids = list(ids)
    for start in range(0, len(ids), _CHUNK):
        yield ids[start:start + _CHUNK]


def fetch(model, ids, field='pk', **filters):
    """Oggetti con `field` tra gli ids, a blocchi (SQLite limita i parametri per query)."""
    # i termini di vocabolario si leggono insieme alla scheda, non uno per volta
    joined = [f.name for f in model._meta.fields
              if f.name.endswith('_term') or f.name in ('classification', 'custodian_type',
                                                        'creator_corporate_type')]
    joined = [name for name in joined if model._meta.get_field(name).is_relation]
    out = []
    for block in chunks(ids):
        query = model.objects.filter(**{f'{field}__in': block}, **filters)
        out.extend(query.select_related(*joined) if joined else query)
    return out


class Related:
    """Righe collegate a un insieme di schede, lette una tabella alla volta e solo se servono."""

    def __init__(self, model, ids):
        self.model, self.ids, self.cache = model, list(ids), {}

    def rows(self, name, pk):
        """Righe della relazione inversa `name` (es. 'unit_editors') per la scheda pk."""
        if name not in self.cache:
            relation = self.model._meta.get_field(name)
            fk = relation.field.name
            order = [f.name for f in relation.related_model._meta.fields if f.name == 'position']
            table = defaultdict(list)
            for row in fetch(relation.related_model, self.ids, f'{fk}_id'):
                table[getattr(row, f'{fk}_id')].append(row)
            for rows in table.values():
                rows.sort(key=lambda r: ([getattr(r, f) or 0 for f in order], r.pk))
            self.cache[name] = table
        return self.cache[name].get(pk, [])

    def linked(self, through, target, pk):
        """Schede `target` (es. 'source') collegate con la tabella `through`."""
        key = (through, target)
        if key not in self.cache:
            relation = self.model._meta.get_field(through)
            fk = relation.field.name
            target_model = relation.related_model._meta.get_field(target).related_model
            rels = fetch(relation.related_model, self.ids, f'{fk}_id')
            objects = {o.pk: o for o in fetch(target_model, {getattr(r, f'{target}_id') for r in rels})}
            table = defaultdict(dict)
            for rel in sorted(rels, key=lambda r: r.pk):
                obj = objects.get(getattr(rel, f'{target}_id'))
                if obj:
                    table[getattr(rel, f'{fk}_id')][obj.pk] = obj
            self.cache[key] = table
        return list(self.cache[key].get(pk, {}).values())

    def generic(self, model, pk):
        """Date (Event) od oggetti digitali della scheda."""
        if model not in self.cache:
            table = defaultdict(list)
            content_type = ContentType.objects.get_for_model(self.model)
            for row in fetch(model, self.ids, 'object_id', content_type=content_type):
                table[row.object_id].append(row)
            self.cache[model] = table
        return self.cache[model].get(pk, [])

    def events(self, pk):
        """Date della scheda, la principale per prima."""
        return sorted(self.generic(Event, pk), key=lambda e: (not e.preferred, e.pk))

    def digital_objects(self, pk):
        return sorted(self.generic(DigitalObject, pk), key=lambda d: (d.position or 0, d.pk))


class FondTree:
    """Complessi da esportare (senza il cestino) con le loro unità, nell'ordine dell'albero."""

    def __init__(self, fond_ids):
        self.fonds = {}
        self.children = defaultdict(list)
        self.tops = []
        for pk in dict.fromkeys(fond_ids):
            self._add_top(pk)
        # un complesso già compreso nel sottoalbero di un altro non si ripete
        self.tops = [f for f in self.tops if not (f.parent_id in self.fonds)]

        self.units = {}
        self.roots = defaultdict(list)
        self.sub_units = defaultdict(list)
        self._load_units()

    def _add_top(self, pk):
        if pk in self.fonds:
            return
        top = Fond.objects.filter(pk=pk).first()
        if top is None:
            return
        self.tops.append(top)
        self.fonds[pk] = top
        level = [pk]
        while level:
            found = [f for f in fetch(Fond, level, 'parent_id', trashed=False)]
            level = []
            for fond in sorted(found, key=lambda f: (f.position or 0, f.sequence_number or 0, f.pk)):
                self.children[fond.parent_id].append(fond)
                if fond.pk not in self.fonds:
                    self.fonds[fond.pk] = fond
                    level.append(fond.pk)
        for parent, rows in self.children.items():
            self.children[parent] = list({f.pk: f for f in rows}.values())

    def _load_units(self):
        units = fetch(Unit, self.fonds, 'fond_id')
        units.sort(key=lambda u: (u.position or 0, u.sequence_number or 0, u.pk))
        self.units = {u.pk: u for u in units}
        for unit in units:
            parent = self.units.get(unit.parent_id)
            if parent and parent.fond_id == unit.fond_id and not self._in_loop(unit):
                self.sub_units[parent.pk].append(unit)
            else:
                self.roots[unit.fond_id].append(unit)

    def _in_loop(self, unit):
        seen = set()
        while unit and unit.pk not in seen:
            seen.add(unit.pk)
            unit = self.units.get(unit.parent_id)
        return unit is not None

    def walk(self):
        """Complessi in ordine di albero."""
        stack = list(reversed(self.tops))
        while stack:
            fond = stack.pop()
            yield fond
            stack.extend(reversed(self.children[fond.pk]))

    def flat_units(self, fond):
        """Unità di un livello, ciascuna seguita dalle sue sottounità."""
        stack, out = list(reversed(self.roots[fond.pk])), []
        while stack:
            unit = stack.pop()
            out.append(unit)
            stack.extend(reversed(self.sub_units[unit.pk]))
        return out

    def unit_numbers(self, root):
        """{id unità: numero di ordinamento gerarchico (3, 3.1, 3.1.2)}, continuo su tutto il fondo."""
        numbers, stack, order = {}, [root], []
        while stack:
            fond = stack.pop()
            order.append(fond)
            stack.extend(reversed(self.children[fond.pk]))
        units = [unit for fond in order for unit in self.roots[fond.pk]]
        pending = [(unit, str(index)) for index, unit in enumerate(units, 1)]
        while pending:
            unit, number = pending.pop()
            numbers[unit.pk] = number
            pending.extend((child, f'{number}.{index}')
                           for index, child in enumerate(self.sub_units[unit.pk], 1))
        return numbers


def ancestors(fond):
    """Complessi superiori, dal più alto."""
    out, seen = [], {fond.pk}
    while fond.parent_id and fond.parent_id not in seen:
        fond = fond.parent
        seen.add(fond.pk)
        out.insert(0, fond)
    return out


class Selection:
    """Schede da esportare, a partire da quella scelta nella pagina di esportazione."""

    def __init__(self, exporter):
        full = exporter.mode == 'full'
        targets = {'creator': exporter.creator_id, 'custodian': exporter.custodian_id,
                   'source': exporter.source_id}
        # con "solo la scheda" i complessi collegati a produttori, conservatori e fonti restano fuori
        fond_ids = [] if not full and any(targets.values()) else exporter.fond_ids
        self.tree = FondTree(fond_ids)
        self.fond_ids = list(self.tree.fonds)
        self.unit_ids = list(self.tree.units)

        # i conservatori si indicano sul complesso radice: servono anche esportando una sua parte
        self.upper = {f.pk: f for top in self.tree.tops for f in ancestors(top)}
        fonds = self.fond_ids + list(self.upper)

        creators, custodians, sources = set(), set(), set()
        if full:
            creators |= self._ids(RelCreatorFond, 'fond_id', self.fond_ids, 'creator_id')
            custodians |= self._ids(RelCustodianFond, 'fond_id', fonds, 'custodian_id')
        creators |= {targets['creator']} | set(exporter.creator_ids if full else ())
        custodians |= {targets['custodian']} | set(exporter.custodian_ids if full else ())
        creators.discard(None)
        custodians.discard(None)
        if full:
            sources |= self._ids(RelFondSource, 'fond_id', self.fond_ids, 'source_id')
            sources |= self._ids(RelUnitSource, 'unit_id', self.unit_ids, 'source_id')
            sources |= self._ids(RelCreatorSource, 'creator_id', creators, 'source_id')
            sources |= self._ids(RelCustodianSource, 'custodian_id', custodians, 'source_id')
        sources |= {targets['source']}
        sources.discard(None)

        self.creators = sorted(fetch(Creator, creators), key=lambda o: o.pk)
        self.custodians = sorted(fetch(Custodian, custodians), key=lambda o: o.pk)
        self.sources = sorted(fetch(Source, sources), key=lambda o: o.pk)

        self.fond_rows = Related(Fond, fonds)
        self.unit_rows = Related(Unit, self.unit_ids)
        self.creator_rows = Related(Creator, [o.pk for o in self.creators])
        self.custodian_rows = Related(Custodian, [o.pk for o in self.custodians])
        self.source_rows = Related(Source, [o.pk for o in self.sources])
        self._names = {}

    @staticmethod
    def _ids(model, field, ids, wanted):
        return {getattr(row, wanted) for row in fetch(model, ids, field)}

    def name_of(self, obj):
        """Denominazione principale di un produttore o conservatore."""
        key = (type(obj), obj.pk)
        if key not in self._names:
            names = obj.creator_names if isinstance(obj, Creator) else obj.custodian_names
            self._names[key] = split_names(names.all())[0]
        return self._names[key]

    def root_of(self, fond):
        while fond.parent_id in self.tree.fonds or fond.parent_id in self.upper:
            fond = self.tree.fonds.get(fond.parent_id) or self.upper[fond.parent_id]
        return fond

    def digital_objects(self):
        for rows, ids in ((self.fond_rows, self.fond_ids), (self.unit_rows, self.unit_ids),
                          (self.creator_rows, self.creator_rows.ids),
                          (self.custodian_rows, self.custodian_rows.ids),
                          (self.source_rows, self.source_rows.ids)):
            for pk in ids:
                yield from rows.digital_objects(pk)


# --- file degli oggetti digitali ----------------------------------------------------------

def token(dobj):
    return re.sub(r'[^\w\-]', '_', dobj.access_token or f'OD-{dobj.pk}')


def file_name(dobj):
    return os.path.basename((dobj.asset_file_name or (dobj.asset.name if dobj.asset else '') or '')
                            .replace('\\', '/'))


def add_files(zf, digital_objects, path_of):
    """Copia nello zip i file degli oggetti digitali; quelli mancanti finiscono nel log."""
    for dobj in digital_objects:
        if dobj.asset and dobj.asset.name and os.path.isfile(dobj.asset.path):
            zf.write(dobj.asset.path, path_of(dobj))
        else:
            logger.warning('Export XML: manca il file dell\'oggetto digitale %s', dobj.pk)
