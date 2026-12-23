"""Scrive il contenuto di un report (report_content.py) in HTML e in RTF."""

from django.utils.html import escape
from django.utils.safestring import mark_safe

# --- HTML: anteprima nel browser e PDF ----------------------------------------------------


def _html_segments(segments):
    out = []
    for segment in segments:
        if isinstance(segment, str):
            out.append(escape(segment).replace('\n', '<br>'))
        elif segment[0] == 'link':
            out.append(f'<a href="{escape(segment[1])}">{escape(segment[2])}</a>')
        else:
            tag = 'strong' if segment[0] == 'bold' else 'em'
            out.append(f'<{tag}>{_html_segments(segment[1])}</{tag}>')
    return ''.join(out)


def _html_blocks(blocks):
    out = []
    for kind, lines in blocks:
        rows = [_html_segments(line) for line in lines]
        if kind == 'p':
            out.append(f'<p>{"<br>".join(rows)}</p>')
        else:
            tag = 'ol' if kind == 'ordered' else 'ul'
            out.append(f'<{tag}>{"".join(f"<li>{row}</li>" for row in rows)}</{tag}>')
    return ''.join(out)


def to_html(doc):
    out = []
    for kind, *data in doc.nodes:
        if kind == 'heading':
            level, label, date = data
            date = f' <span class="date">{escape(date)}</span>' if date else ''
            out.append(f'<h{level + 1}>{escape(label)}{date}</h{level + 1}>')
        elif kind == 'field':
            _key, caption, blocks = data
            title = f'<p class="fldcaption">{escape(caption)}</p>' if caption else ''
            out.append(f'<div class="field">{title}{_html_blocks(blocks)}</div>')
        elif kind == 'number':
            out.append(f'<p class="unit-number">{escape(data[0])}</p>')
        else:
            out.append({'rule': '<hr>', 'unit': '<div class="unit">', 'end_unit': '</div>'}[kind])
    return mark_safe('\n'.join(out))


# --- RTF ----------------------------------------------------------------------------------

def rtf_escape(text):
    """Testo in RTF: solo ASCII, così ogni carattere (€, trattini, greco...) arriva intero."""
    out = []
    for char in str(text):
        code = ord(char)
        if char in '\\{}':
            out.append('\\' + char)
        elif char == '\n':
            out.append('\\line ')
        elif char == '\t':
            out.append('\\tab ')
        elif code < 32:
            continue
        elif code < 127:
            out.append(char)
        else:
            units = char.encode('utf-16-le', 'replace')
            for i in range(0, len(units), 2):
                out.append(f'\\u{int.from_bytes(units[i:i + 2], "little", signed=True)}?')
    return ''.join(out)


def _rtf_segments(segments):
    out = []
    for segment in segments:
        if isinstance(segment, str):
            out.append(rtf_escape(segment))
        elif segment[0] == 'link':
            target = rtf_escape(segment[1].replace('"', '%22'))
            out.append(f'{{\\field{{\\*\\fldinst HYPERLINK "{target}"}}'
                       f'{{\\fldrslt \\ul\\cf1 {rtf_escape(segment[2])}}}}}')
        else:
            out.append(f'{{\\{"b" if segment[0] == "bold" else "i"} {_rtf_segments(segment[1])}}}')
    return ''.join(out)


class _Rtf:
    # nome, aspetto e livello di struttura: in Word e LibreOffice i titoli formano il sommario
    BASE = [
        ('Titolo', '\\qc\\sb2400\\b\\f1\\fs36'),
        ('heading 1', '\\outlinelevel0\\keepn\\sb240\\sa120\\b\\f1\\fs32'),
        ('heading 2', '\\outlinelevel1\\keepn\\sb200\\sa100\\b\\f1\\fs28'),
        ('heading 3', '\\outlinelevel2\\keepn\\sb160\\sa80\\b\\f1\\fs24'),
        ('archimista_label', '\\keepn\\sb100\\sa20\\b\\f1\\fs20'),
        ('unit_sequence_number', '\\keepn\\sb200\\b\\f1\\fs20'),
        ('separator', '\\brdrb\\brdrs\\brdrw10\\sa120\\fs4'),
        ('header', '\\f1\\fs20'),
    ]
    VALUE = '\\sa60\\qj\\f0\\fs20'

    def __init__(self, doc):
        self.styles = dict(self.BASE)
        # uno stile per campo, come Ruby: nel file si può cambiare l'aspetto di tutti insieme
        for kind, *data in doc.nodes:
            if kind == 'field':
                self.styles.setdefault(data[0], self.VALUE)
        self.codes = {name: index for index, name in enumerate(self.styles, 1)}
        self.out = []

    def style(self, name):
        return f'\\s{self.codes[name]}{self.styles[name]}'

    def paragraph(self, style, body, extra=''):
        self.out.append(f'{{\\pard\\plain{self.style(style)}{extra} {body}\\par}}')

    def value(self, style, blocks):
        for kind, lines in blocks:
            if kind == 'p':
                # un paragrafo per riga: un a capo semplice stirerebbe la riga nel testo giustificato
                for index, line in enumerate(lines, 1):
                    self.paragraph(style, _rtf_segments(line), '' if index == len(lines) else '\\sa0')
                continue
            for index, line in enumerate(lines, 1):
                mark = f'{index}.' if kind == 'ordered' else '\\bullet'
                self.paragraph(style, f'{mark}\\tab {_rtf_segments(line)}', '\\fi-284\\li284\\tx284')

    def build(self, doc):
        self.out.append('{\\rtf1\\ansi\\ansicpg1252\\uc1\\deff0\\deflang1040')
        self.out.append('{\\fonttbl{\\f0\\froman Times New Roman;}{\\f1\\fswiss Arial;}}')
        self.out.append('{\\colortbl;\\red0\\green0\\blue255;}')
        self.out.append('{\\stylesheet{\\s0\\f0\\fs20 Normal;}')
        self.out += [f'{{{self.style(name)}\\sbasedon0\\snext{code} {name};}}' for name, code in self.codes.items()]
        self.out.append('}\\paperw11906\\paperh16838\\margl1134\\margr1134\\margt1417\\margb1417'
                        '\\facingp\\titlepg\\lang1040')
        for side, align in (('l', '\\ql'), ('r', '\\qr')):
            self.out.append(f'{{\\header{side}\\pard\\plain{self.style("header")}{align} '
                            f'{rtf_escape(doc.title)}\\par}}')
            self.out.append(f'{{\\footer{side}\\pard\\plain{self.style("header")}{align} pag. '
                            '{\\field{\\*\\fldinst PAGE}{\\fldrslt 1}} di '
                            '{\\field{\\*\\fldinst NUMPAGES}{\\fldrslt 1}}\\par}')
        title = rtf_escape(doc.title) + (f'\\line {rtf_escape(doc.date)}' if doc.date else '')
        self.paragraph('Titolo', title)
        self.out.append('\\page')
        for kind, *data in doc.nodes:
            if kind == 'heading':
                level, label, date = data
                date = f' {{\\b0\\fs20 {rtf_escape(date)}}}' if date else ''
                self.paragraph(f'heading {level}', rtf_escape(label) + date)
            elif kind == 'field':
                key, caption, blocks = data
                if caption:
                    self.paragraph('archimista_label', rtf_escape(caption))
                self.value(key, blocks)
            elif kind == 'number':
                self.paragraph('unit_sequence_number', rtf_escape(data[0]))
            elif kind == 'rule':
                self.paragraph('separator', '')
        self.out.append('}')
        return '\n'.join(self.out).encode('ascii')


def to_rtf(doc):
    return _Rtf(doc).build(doc)
