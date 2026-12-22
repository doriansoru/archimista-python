"""
Testi delle schede in formato Textile.

Riconosce lo stesso sottoinsieme dell'editor di Archimista 4 (textile_ead.rb): *grassetto*,
_corsivo_, "testo":http://collegamento, elenchi "* " e "# ". Il resto rimane testo.
"""

import re

LINK = re.compile(r'"([^"\n]+)":(https?://[^\s"<>]+?)(?=[.,;:!?)\]]*(?:\s|\Z))')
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
