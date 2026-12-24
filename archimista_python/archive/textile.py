"""
Testi delle schede in formato Textile.

Riconosce lo stesso sottoinsieme dell'editor di Archimista 4 (textile_ead.rb): *grassetto*,
_corsivo_, "testo":http://collegamento, elenchi "* " e "# ". Il resto rimane testo.
"""

import re

from django.utils.html import escape

# l'indirizzo prende tutto e poi lascia la punteggiatura finale: cercarla da sinistra, un carattere
# alla volta, bloccava la pagina sui testi con migliaia di punti di fila
LINK = re.compile(r'"([^"\n]+)":(https?://[^\s"<>](?:[^\s"<>]*[^\s"<>.,;:!?)\]])?)(?=[.,;:!?)\]]*(?:\s|\Z))')
BOLD = re.compile(r'(\A|[\s(\["\'])\*(?=\S)([^*\n]*?\S)\*(?=\Z|[\s.,;:!?)\]"\'])')
ITALIC = re.compile(r'(\A|[\s(\["\'])_(?=\S)([^_\n]*?\S)_(?=\Z|[\s.,;:!?)\]"\'])')
PATTERNS = ((LINK, 'link'), (BOLD, 'bold'), (ITALIC, 'italic'))
LIST_LINE = re.compile(r'([*#]) (.*)\Z')


def _lines(text):
    return re.sub(r'\r\n?', '\n', str(text or '')).split('\n')


def inline(text, active=()):
    """Segmenti di una riga: stringhe, ('bold'|'italic', segmenti) o ('link', url, testo)."""
    segments = []
    while text:
        best = None
        for regex, kind in PATTERNS:
            if kind in active:
                continue
            match = regex.search(text)
            if match:
                start = match.start() if kind == 'link' else match.end(1)
                if best is None or start < best[2]:
                    best = (match, kind, start)
        if best is None:
            segments.append(text)
            break
        match, kind, start = best
        if start:
            segments.append(text[:start])
        if kind == 'link':
            segments.append(('link', match[2], match[1]))
        else:
            segments.append((kind, inline(match[2], active + (kind,))))
        text = text[match.end():]
    return segments


def blocks(text):
    """Blocchi: ('p', [righe]) e ('ordered'|'unordered', [voci]); righe e voci sono segmenti."""
    result = []
    for line in _lines(text):
        item = LIST_LINE.match(line)
        if item:
            kind, content = ('ordered' if item[1] == '#' else 'unordered'), item[2]
        elif line.strip():
            kind, content = 'p', line
        else:
            result.append((None, []))
            continue
        if not result or result[-1][0] != kind:
            result.append((kind, []))
        result[-1][1].append(inline(content))
    return [block for block in result if block[0]]


def plain_segments(segments):
    out = []
    for segment in segments:
        if isinstance(segment, str):
            out.append(segment)
        elif segment[0] == 'link':
            out.append(f'{segment[2]} ({segment[1]})')
        else:
            out.append(plain_segments(segment[1]))
    return ''.join(out)


def plain(text):
    """Testo senza simboli Textile, per i formati che ammettono solo testo."""
    out = []
    for line in _lines(text):
        item = LIST_LINE.match(line)
        out.append(plain_segments(inline(item[2] if item else line)))
    return '\n'.join(out)


def segments_html(segments, link_attrs=''):
    out = []
    for segment in segments:
        if isinstance(segment, str):
            out.append(escape(segment).replace('\n', '<br>'))
        elif segment[0] == 'link':
            out.append(f'<a href="{escape(segment[1])}"{link_attrs}>{escape(segment[2])}</a>')
        else:
            tag = 'strong' if segment[0] == 'bold' else 'em'
            out.append(f'<{tag}>{segments_html(segment[1], link_attrs)}</{tag}>')
    return ''.join(out)


def blocks_html(rows, link_attrs=''):
    """HTML dei blocchi; il testo è sempre passato da escape()."""
    out = []
    for kind, lines in rows:
        lines = [segments_html(line, link_attrs) for line in lines]
        if kind == 'p':
            out.append(f'<p>{"<br>".join(lines)}</p>')
        else:
            tag = 'ol' if kind == 'ordered' else 'ul'
            out.append(f'<{tag}>{"".join(f"<li>{line}</li>" for line in lines)}</{tag}>')
    return ''.join(out)
