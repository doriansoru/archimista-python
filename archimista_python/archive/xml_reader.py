"""Lettura di un XML archivistico (EAD3, EAC-CPF, SCONS2): dati usati, testi in Textile, date.

Chi legge una scheda "consuma" gli elementi: alla fine quelli con un contenuto che nessuno
ha consumato sono i dati senza un campo corrispondente, e si elencano a chi importa.
"""

import calendar
import re
from datetime import date

from lxml import etree

from archimista_python.archive import archidate

XLINK_HREF = '{http://www.w3.org/1999/xlink}href'
RENDER = {'bold': '*', 'italic': '_'}
# elementi con testo e marcatura mescolati: si elencano interi
MIXED = {'p', 'item', 'part', 'unittitle', 'unitdate', 'abstract', 'physdesc', 'label', 'dao'}
DEFLIST = 'deflist'


class XMLImportError(Exception):
    """Problema del file: il messaggio è pensato per l'utente."""


def parse(content):
    """Albero senza namespace. Niente entità, DTD o rete: il file può venire da chiunque."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, remove_comments=True,
                             remove_pis=True)
    try:
        root = etree.fromstring(content, parser)
    except etree.XMLSyntaxError as error:
        raise XMLImportError(f'Il file XML non è leggibile: {error}') from error
    for element in root.iter():
        if not isinstance(element.tag, str):
            raise XMLImportError('Il file XML contiene entità, che non sono ammesse.')
        element.tag = etree.QName(element).localname
    return root


def _tidy_run(match):
    """Spazi consecutivi: fino all'ultimo rientro diventano uno solo."""
    run = match[0]
    indent = re.match(r'(?s:.*)\n[ \t]+', run)
    return ' ' + run[indent.end():] if indent else run


def tidy(text):
    """Toglie i rientri del file, non gli a capo voluti."""
    return re.sub(r'\s+', _tidy_run, text or '')


class Reader:
    def __init__(self, root):
        self.nodes = list(root.iter())  # tiene vivi gli elementi: servono come chiavi
        self.used = set()
        self.names = {}  # elemento di una scheda -> nome da mostrare
        self.extra = []  # (etichetta, elemento, valore) segnalati da chi legge

    # --- consumo -------------------------------------------------------------------------

    def use(self, *elements):
        for element in elements:
            if element is not None:
                self.used.update(element.iter())

    def raw(self, element):
        """Testo semplice."""
        if element is None:
            return None
        self.use(element)
        text = tidy(''.join(element.itertext())).strip()
        return text or None

    def text(self, element):
        """Paragrafi, elenchi e formattazione come Textile."""
        if element is None:
            return None
        self.use(element)
        blocks, loose = [], tidy(element.text)
        if not any(child.tag in ('p', 'list', 'head') for child in element):
            return self._inline(element).strip() or None
        for child in element:
            if child.tag == 'list':
                blocks.append(self._list(child))
            else:
                blocks.append(self._inline(child) if child.tag != 'note' else self.text(child) or '')
            loose += ' ' + tidy(child.tail)
        blocks.insert(0, loose)
        return '\n\n'.join(b.strip() for b in blocks if b.strip()) or None

    def texts(self, elements):
        return '\n\n'.join(filter(None, (self.text(e) for e in elements))) or None

    def _list(self, element):
        lines = []
        mark = '# ' if element.get('numeration') or element.get('listtype') == 'ordered' else '* '
        for row in element:
            if row.tag == 'defitem':
                parts = [self._inline(e).strip() for e in row]
                lines.append(': '.join(p for p in parts if p))
            else:
                lines.append(mark + ' '.join(self._inline(row).split('\n')).strip())
        return '\n'.join(lines)

    def _inline(self, element):
        out = [tidy(element.text)]
        for child in element:
            inner = self._list(child) if child.tag == 'list' else self._inline(child)
            sign = RENDER.get(child.get('render')) if child.tag == 'emph' else None
            href = child.get('href') or child.get(XLINK_HREF)
            if child.tag == 'lb':
                inner = '\n'
            elif sign and inner.strip():
                inner = f'{sign}{inner}{sign}'
            elif child.tag == 'ref' and href and inner.strip() and '"' not in inner:
                inner = f'"{inner}":{href}'
            out += [inner, tidy(child.tail)]
        return ''.join(out)

    def pairs(self, element):
        """Elenco di definizioni come [(etichetta, valore)]."""
        self.use(element)
        return [(self.raw(row.find('label')), self.raw(row.find('item'))) for row in element.iter('defitem')]

    # --- dati rimasti fuori --------------------------------------------------------------

    def report(self, label, element, value):
        self.extra.append((label, element, str(value)))

    def record_of(self, element):
        while element is not None and element not in self.names:
            element = element.getparent()
        return self.names.get(element, '')

    def unmapped(self):
        """[{'label': dove, 'rows': [[scheda, valore]]}] di tutto quello che non è stato usato."""
        found = {}
        for label, element, value in self.extra:
            found.setdefault(label, []).append([self.record_of(element), value])
        for element in self.nodes:
            if element in self.used:
                continue
            whole = element.tag in MIXED
            text = ' '.join((''.join(element.itertext()) if whole else ''.join(
                [element.text or ''] + [child.tail or '' for child in element])).split())
            link = element.get('href') or element.get(XLINK_HREF)
            if link and link != text:
                text = f'{text} ({link})' if text else link
            if whole:
                self.use(element)
            if text:
                found.setdefault(self.where(element), []).append([self.record_of(element), text])
        return [{'label': label, 'rows': rows} for label, rows in found.items()]

    @staticmethod
    def where(element):
        parts = [element]
        while len(parts) < 3 and parts[-1].getparent() is not None \
                and parts[-1].getparent().tag not in ('did', 'c', 'archdesc', 'recordBody', 'dsc'):
            parts.append(parts[-1].getparent())
        kind = next((v for e in parts for v in (e.get('localtype') or e.get('localType') or e.get('label'),) if v), '')
        path = '/'.join(e.tag for e in reversed(parts))
        return f'{path} ({kind})' if kind and len(kind) < 60 else path


# --- date ---------------------------------------------------------------------------------

ISO = re.compile(r'(\d{4})(?:-(\d\d))?(?:-(\d\d))?')


def bounds(value, last=None):
    """(primo giorno, ultimo giorno) di una data AAAA, AAAA-MM o AAAA-MM-GG; None se non lo è."""
    def edge(text, end):
        match = ISO.fullmatch((text or '').strip()[:10])
        if not match:
            return None
        year, month, day = (int(p) if p else None for p in match.groups())
        try:
            month = month or (12 if end else 1)
            return date(year, month, day or (calendar.monthrange(year, month)[1] if end else 1))
        except ValueError:
            return None
    first, last = edge(value, False), edge(last or value, True)
    return (first or last, last or first)


def side_values(side, first, last, text):
    """Campi di un estremo (senza "start_date_"): il testo resta quello del file, se dice qualcosa in più."""
    text = (text or '').strip()
    if first == archidate.OPEN_DATE:
        return archidate.compute(side, {'format': 'O', 'spec': '', 'valid': ''})
    if text == '?' and not first:
        return archidate.compute(side, {'format': 'U', 'spec': '', 'valid': ''})
    if not first and ISO.fullmatch(text):
        first, last = bounds(text)
    fmt = None
    if first:
        if first == last:
            fmt = 'YMD'
        elif (first.month, first.day, last.month, last.day) == (1, 1, 12, 31):
            fmt = 'Y' if first.year == last.year else 'C'
        elif (first.year, first.month) == (last.year, last.month):
            fmt = 'YM'
    if fmt in ('Y', 'YM', 'YMD') and (not text or ISO.fullmatch(text)):
        try:
            return archidate.compute(side, {
                'format': 'Y', 'spec': '', 'valid': '', 'year': first.year,
                'month': first.month if fmt != 'Y' else '', 'day': first.day if fmt == 'YMD' else ''})
        except archidate.DateError:
            pass  # data futura: si tiene com'è
    if first and not text:
        text = first.isoformat() if first == last else f'{first.isoformat()} - {last.isoformat()}'
    # incertezze e "ante/post/circa" come li scrive la maschera
    core, valid = text, 'C'
    for pattern, kind in ((r'\[(.*) \?\]', 'UQ'), (r'\[(.*)\]', 'Q'), (r'(.*) \?', 'U')):
        match = re.fullmatch(pattern, core)
        if match:
            core, valid = match[1], kind
            break
    spec = next((s for s in ('ante', 'post', 'circa') if core.startswith(s + ' ')), 'idem')
    if spec != 'idem':
        shape = len(core.split()) - 1
        fmt = {1: 'Y', 2: 'YM', 3: 'YMD'}.get(shape, fmt)
    return {'format': fmt, 'spec': spec, 'valid': valid, 'from': first, 'to': last, 'display': text}


def event_values(start, end=None, **others):
    """Campi di Event da (primo, ultimo, testo) dei due estremi; una data sola vale per entrambi."""
    values = dict(others)
    start_values = side_values('start', *start)
    end_values = side_values('end', *end) if end and any(end) else dict(start_values)
    for side, found in (('start', start_values), ('end', end_values)):
        values.update({f'{side}_date_{name}': value for name, value in found.items()})
    return values
