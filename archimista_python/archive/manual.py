"""Il manuale (cartella manuale/): pagine md mostrate dal programma, anche per argomento con F1.

- L'elenco e l'ordine delle pagine sono quelli dei collegamenti in manuale/README.md.
- Una riga <!-- schermate: fond_list fond_create --> sotto un titolo dice per quali viste
  (nomi in urls.py) F1 apre quella sezione. Una vista senza sezione apre l'indice.
- <!-- video: 01-complessi --> mette il collegamento a un tutorial di manuale/video.json, se ha un indirizzo.
"""

import json
import re
from functools import cache
from pathlib import Path

import markdown
from django.urls import reverse
from django.utils.html import format_html, strip_tags
from django.utils.safestring import mark_safe
from markdown.extensions.tables import TableExtension
from markdown.extensions.toc import TocExtension, slugify_unicode

import archimista_python
from archimista_python.archive.record_search import fold

FOLDER = Path(archimista_python.__file__).resolve().parent.parent / 'manuale'
SCREENS = re.compile(r'^(#+ .+)\n<!-- schermate: ([^>]*?) -->$', re.M)
VIDEO = re.compile(r'<!-- video: ([\w-]+) -->')
PAGE_LINK = re.compile(r'href="([\w-]+)\.md(#[^"]*)?"')
HEADING = re.compile(r'<h[1-3] id="([^"]*)">(.*?)</h[1-3]>', re.S)


def _url(name, anchor=''):
    page = reverse('archive:manual_index') if name == 'README' else reverse('archive:manual_page', args=[name])
    return page + anchor


def _source(name):
    return (FOLDER / f'{name}.md').read_text(encoding='utf-8')


@cache
def pages():
    """{nome: titolo}, nell'ordine dell'indice."""
    return {name: title for title, name in re.findall(r'\[([^\]]+)\]\(([\w-]+)\.md\)', _source('README'))}


def _video_links(match):
    """Collegamenti ai tutorial già pubblicati; finché manca l'indirizzo non si vede niente."""
    videos = json.loads((FOLDER / 'video.json').read_text(encoding='utf-8'))
    chosen = videos.values() if match[1] == 'tutti' else [videos[match[1]]]
    return ''.join(format_html(
        '<p class="video"><a href="{}" target="_blank" rel="noopener"><i class="bi bi-play-circle"></i> Video: {}</a></p>',
        v['url'], v['titolo']) for v in chosen if v['url'])


@cache
def render(name):
    """HTML della pagina. Gli estratti dei titoli (id) sono quelli di GitHub, così i collegamenti valgono in entrambi."""
    html = markdown.markdown(_source(name), extensions=[
        TableExtension(), TocExtension(slugify=slugify_unicode)])
    html = VIDEO.sub(_video_links, html)
    html = re.sub(r'<!--.*?-->\n?', '', html).replace('<table>', '<table class="table table-sm">')
    # testo del programma, non degli utenti
    return mark_safe(PAGE_LINK.sub(lambda m: f'href="{_url(m[1], m[2] or "")}"', html))


@cache
def sections():
    """[(pagina, ancora, titolo, testo)] di tutto il manuale, nell'ordine di lettura."""
    result = []
    for name in pages():
        parts = HEADING.split(render(name))
        for anchor, title, body in zip(parts[1::3], parts[2::3], parts[3::3]):
            result.append((name, anchor, mark_safe(strip_tags(title)), ' '.join(strip_tags(body).split())))
    return result


@cache
def screens():
    """{vista: (pagina, ancora)}"""
    result = {}
    for name in pages():
        anchors = {strip_tags(title).strip(): anchor for anchor, title in HEADING.findall(render(name))}
        for heading, views in SCREENS.findall(_source(name)):
            for view in views.split():
                if view in result:
                    raise ValueError(f'{name}.md: la schermata {view} è già in {result[view][0]}.md')
                result[view] = (name, anchors[markdown.markdown(heading.lstrip('# ')).removeprefix('<p>').removesuffix('</p>')])
    return result


def search(query):
    """Sezioni che contengono tutte le parole, senza badare a maiuscole e accenti; prima quelle col titolo giusto."""
    words = fold(query).split()
    if not words:
        return []
    found = []
    for name, anchor, title, text in sections():
        in_title, in_all = fold(title), fold(f'{title} {text}')
        if all(w in in_all for w in words):
            found.append((not all(w in in_title for w in words), {
                'url': _url(name, f'#{anchor}'), 'title': title, 'page': pages()[name], 'text': mark_safe(text)}))
    return [section for _, section in sorted(found, key=lambda f: f[0])]


def help_context(request):
    """Context processor: dove porta F1 da questa pagina."""
    match = getattr(request, 'resolver_match', None)
    name, anchor = screens().get(match.url_name if match else '', ('README', ''))
    return {'help_url': _url(name, f'#{anchor}' if anchor else '')}
