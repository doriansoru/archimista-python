"""Elenchi di un complesso archivistico: struttura, unità, etichette, produttori.

Ogni elenco è un dizionario per il modello report_list.html, con la larghezza delle colonne
in percentuale (fissa: il PDF di un elenco lungo si impagina molto più in fretta). Le unità si scaricano
anche in CSV e XLSX, con le colonne di Archimista Ruby.
"""

import csv
import io
import re
import zipfile
from xml.sax.saxutils import escape

from django.db.models import prefetch_related_objects

from archimista_python.archive.aef_exporter.xml_common import FondTree, ancestors, coded
from archimista_python.archive.report_content import CREATOR_TYPES, creators_of, display_name, show
from archimista_python.archive.unit_order import natural

PREVIEW = 100  # righe nell'anteprima; i file sono sempre completi
ORDERS = {
    'sequence_number': 'Sequenza',
    'reference_number': 'Segnatura definitiva',
    'tmp_reference_string': 'Segnatura provvisoria - testo',
}
UNIT_COLUMNS = ['#', 'Sequenza', 'Complesso', 'Classificazione', 'Titolo', 'Estremi cronologici',
                'Segnatura provvisoria - numero', 'Segnatura provvisoria - testo', 'Busta', 'Fascicolo',
                'Segnatura definitiva']


def prefetch(objects, *paths):
    for start in range(0, len(objects), 1000):  # SQLite limita il numero di valori in una query
        prefetch_related_objects(objects[start:start + 1000], *paths)


def date(obj, places=True):
    """Data preferita."""
    dates = sorted((e for e in obj.events.all() if e.preferred), key=lambda e: e.pk)
    if not dates:
        return ''
    return dates[0].full_display_date_with_place if places else dates[0].full_display_date


def branch(tree, fond):
    """[(complesso, profondità)] da un livello in giù, in ordine di albero."""
    stack, out = [(fond, 0)], []
    while stack:
        level, depth = stack.pop()
        out.append((level, depth))
        stack.extend((child, depth + 1) for child in reversed(tree.children[level.pk]))
    return out


def summary(fond):
    """Struttura: tutti i livelli con data e numero di unità."""
    tree = FondTree([fond.pk])
    levels = branch(tree, tree.fonds[fond.pk])
    prefetch([level for level, _ in levels], 'events')
    counts = {}
    for unit in tree.units.values():
        counts[unit.fond_id] = counts.get(unit.fond_id, 0) + 1
    return {
        'columns': [('Tipologia', 18), ('Denominazione', 47), ('Estremi cronologici', 25), ('Unità', 10)],
        'rows': [(show(coded(level, 'fond_type')), '— ' * depth + (show(level.name) or 'Senza nome'), date(level),
                  counts.get(level.pk, 0)) for level, depth in levels],
    }


def creators(fond):
    """Soggetti produttori del complesso e di tutti i suoi livelli, una volta sola."""
    found = dict.fromkeys(c for level in FondTree([fond.pk]).walk() for c in creators_of(level))
    rows = sorted(found, key=lambda c: display_name(c).lower())
    prefetch(rows, 'events')
    return {
        'columns': [('Tipologia', 15), ('Denominazione', 55), ('Estremi cronologici', 30)],
        'rows': [(CREATOR_TYPES.get(c.creator_type, ''), display_name(c), date(c, places=False)) for c in rows],
        'empty': 'Non sono presenti soggetti produttori.',
    }


class UnitList:
    """Unità di un livello, da sole o con quelle dei livelli discendenti."""

    def __init__(self, fond, subtree=True, order='sequence_number'):
        self.order = order if order in ORDERS else 'sequence_number'
        self.subtree = subtree
        root = (ancestors(fond) or [fond])[0]
        tree = FondTree([root.pk])
        if fond.pk not in tree.fonds:  # livello nel cestino
            root, tree = fond, FondTree([fond.pk])
        self.fond, self.root = tree.fonds[fond.pk], tree.fonds[root.pk]
        self.levels = [(level, '— ' * depth + (show(level.name) or 'Senza nome'))
                       for level, depth in branch(tree, self.root)]
        self.numbers = tree.unit_numbers(self.root)
        self.names = {pk: show(level.name) for pk, level in tree.fonds.items()}
        self.units, self.depth = [], {}
        for level, _ in branch(tree, self.fond) if subtree else [(self.fond, 0)]:
            stack = [(unit, 0) for unit in reversed(tree.roots[level.pk])]
            while stack:
                unit, depth = stack.pop()
                self.units.append(unit)
                self.depth[unit.pk] = depth
                stack.extend((child, depth + 1) for child in reversed(tree.sub_units[unit.pk]))
        if self.order != 'sequence_number':
            texts = {u.pk: show(getattr(u, self.order)) for u in self.units}
            self.units.sort(key=lambda u: (not texts[u.pk], natural(texts[u.pk])))  # senza segnatura in fondo

    def shown(self, preview):
        units = self.units[:PREVIEW] if preview else self.units
        prefetch(units, 'events')
        return units

    def table(self, preview=False):
        def first(unit):
            return self.numbers[unit.pk] if self.order == 'sequence_number' else show(getattr(unit, self.order))
        return {
            'columns': [(ORDERS[self.order], 18), ('Titolo', 54), ('Estremi cronologici', 28)],
            'rows': [(first(u), '— ' * self.depth[u.pk] + show(u.title), date(u)) for u in self.shown(preview)],
        }

    def labels(self, preview=False):
        cells = [{'root': show(self.root.name), 'fond': self.names[u.fond_id], 'title': show(u.title),
                  'date': date(u) or '[s.d.]', 'reference': show(u.reference_number)} for u in self.shown(preview)]
        return {'labels': [cells[i:i + 2] for i in range(0, len(cells), 2)]}

    def records(self):
        """Righe dei file CSV e XLSX."""
        yield UNIT_COLUMNS
        for index, unit in enumerate(self.shown(False), 1):
            yield [index, self.numbers[unit.pk], show(self.root.name), self.names[unit.fond_id], show(unit.title),
                   date(unit), show(unit.tmp_reference_number), show(unit.tmp_reference_string),
                   show(unit.folder_number), show(unit.file_number), show(unit.reference_number)]


def csv_text(value):
    """Un testo che comincia come una formula prende un apostrofo davanti: Excel e LibreOffice
    lo eseguirebbero aprendo il file, e una scheda importata può venire da chiunque."""
    if isinstance(value, str) and re.match(r'\s*[=+\-@]|[\t\r]', value) \
            and not re.fullmatch(r'[+-]?\d+([.,]\d+)?', value):
        return "'" + value
    return value


def to_csv(records):
    out = io.StringIO(newline='')
    csv.writer(out).writerows([csv_text(value) for value in record] for record in records)
    return out.getvalue().encode('utf-8-sig')  # con il BOM Excel riconosce gli accenti


def to_xlsx(records):
    """Un foglio di soli testi (il primo campo è il numero di riga): basta la libreria standard."""
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    ns = 'http://schemas.openxmlformats.org/'
    office = ns + 'officeDocument/2006/relationships'
    sheet_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml'

    def cell(value):
        if isinstance(value, int):
            return f'<c><v>{value}</v></c>'
        text = re.sub(r'[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]', '', value)[:32767]
        return f'<c t="inlineStr"><is><t xml:space="preserve">{escape(text)}</t></is></c>'

    rows = ''.join(f'<row>{"".join(map(cell, record))}</row>' for record in records)
    files = {
        '[Content_Types].xml':
            f'<Types xmlns="{ns}package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            f'<Override PartName="/xl/workbook.xml" ContentType="{sheet_type}.sheet.main+xml"/>'
            f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{sheet_type}.worksheet+xml"/></Types>',
        '_rels/.rels':
            f'<Relationships xmlns="{ns}package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{office}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml':
            f'<workbook xmlns="{ns}spreadsheetml/2006/main" xmlns:r="{office}">'
            '<sheets><sheet name="Unità" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels':
            f'<Relationships xmlns="{ns}package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{office}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml':
            f'<worksheet xmlns="{ns}spreadsheetml/2006/main"><sheetData>{rows}</sheetData></worksheet>',
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, head + content)
    return out.getvalue()
