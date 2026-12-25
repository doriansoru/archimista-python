"""Test: manuale, collegamenti fra le pagine e F1 da ogni schermata."""
import json
import re
import shutil
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from archimista_python.archive import manual
from archimista_python.archive.models import Fond, Unit
from archimista_python.archive.urls import urlpatterns
from tests import client, section, test

# Viste senza una pagina propria da spiegare: azioni, dati, file, il manuale stesso
NOT_SCREENS = {
    'login', 'logout', 'about', 'manual_index', 'manual_page',
    'fond_reorder_units', 'fond_units_create', 'fond_units_update_numbers', 'fond_units_delete',
    'unit_cell_update', 'unit_dates_update', 'unit_move_up', 'unit_move_down', 'units_classify',
    'tree_data_root', 'tree_data_children', 'tree_data_children_fonds_only', 'tree_create_node',
    'tree_rename_node', 'tree_move_node', 'tree_move_to_trash', 'tree_restore_subtree', 'tree_trashed_children',
    'editor_names', 'classification_tree_data', 'fond_export_aef',
}
# Pagine del manuale ancora da scrivere: F1 apre l'indice. Scritta la pagina, si toglie da qui.
TO_WRITE = re.compile(
    r'(creator|custodian|source|institution|document_form|project|editor|heading|anagraphic|classification'
    r'|user|import|export|report|quality_check|search|advanced_search)(_|$)|(\w+_)?digital_object_')


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids, self.links = set(), []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            self.ids.add(attrs['id'])
        if tag == 'a':
            self.links.append(attrs['href'])


def run():
    section("Manuale")

    def _():
        names = {p.name for p in urlpatterns}
        written = set(manual.screens())
        assert written <= names, f'Schermate inesistenti: {written - names}'
        missing = {n for n in names - written - NOT_SCREENS if not TO_WRITE.match(n)}
        assert not missing, f'Senza una sezione nel manuale: {missing}'
        double = {n for n in written if TO_WRITE.match(n)}
        assert not double, f'Già scritte, da togliere da TO_WRITE: {double}'
    test("Ogni schermata ha la sua sezione, o è fra quelle da scrivere", _)

    def _():
        files = {p.stem for p in manual.FOLDER.glob('*.md')} - {'README'}
        assert files == set(manual.pages()), 'Le pagine e l\'indice in manuale/README.md non corrispondono'
        videos = {v['url'] for v in json.loads((manual.FOLDER / 'video.json').read_text(encoding='utf-8')).values()}
        parsed = {'/help/': Page(manual.render('README'))}
        parsed.update({f'/help/{n}/': Page(manual.render(n)) for n in files})
        for url, page in parsed.items():
            for link in page.links:
                if link in videos:
                    continue
                target, _, anchor = link.partition('#')
                target = target or url
                assert target in parsed, f'{url}: {link}'
                assert not anchor or anchor in parsed[target].ids, f'{url}: {link}'
            assert client.get(url).status_code == 200, url
        assert client.get('/help/inesistente/').status_code == 404
    test("Pagine e collegamenti interni", _)

    def _():
        def f1(url):
            return re.search(r'id="help-link" href="([^"]+)"', client.get(url).content.decode()).group(1)
        fond, unit = Fond.objects.first(), Unit.objects.first()
        assert f1('/') == '/help/complessi-e-albero/#lelenco-dei-complessi', f1('/')
        assert f1(f'/fonds/{fond.pk}/units/edit/') == '/help/unita-e-tabella/#schedare-in-tabella'
        assert f1(f'/units/{unit.pk}/edit/') == '/help/unita-e-tabella/#creare-e-modificare-ununità'
        assert f1('/creators/') == '/help/'
    test("F1 porta alla sezione giusta", _)

    def _():
        titles = [r['title'] for r in manual.search('UNITA riordinare')]
        assert titles[0] == 'Riordinare' or 'Riordinare' in titles, titles
        assert not manual.search('xyzzy') and not manual.search('  ')
        assert 'Nessuna sezione' in client.get('/help/?q=<b>xyzzy').content.decode()
        assert '&lt;b&gt;xyzzy' in client.get('/help/?q=<b>xyzzy').content.decode()
    test("Ricerca nel manuale", _)

    def _():
        videos = json.loads((manual.FOLDER / 'video.json').read_text(encoding='utf-8'))
        scripts = {p.stem.replace('_', '-') for p in (manual.FOLDER.parent / 'tutorial').glob('[0-9][0-9]_*.py')}
        assert set(videos) == scripts, f'video.json e tutorial/ non corrispondono: {set(videos) ^ scripts}'
        used = {v for p in manual.FOLDER.glob('*.md') for v in manual.VIDEO.findall(p.read_text(encoding='utf-8'))}
        assert used - {'tutti'} == scripts, f'Video non collegati a una sezione: {used ^ scripts}'
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(shutil.copytree(manual.FOLDER, Path(tmp) / 'manuale'))
            videos['02-tabella']['url'] = 'https://example.org/v?a=1&b=2'
            videos['01-complessi']['url'] = ''
            (folder / 'video.json').write_text(json.dumps(videos), encoding='utf-8')
            with patch.object(manual, 'FOLDER', folder):
                page, other = manual.render.__wrapped__('unita-e-tabella'), manual.render.__wrapped__('primi-passi')
                index = manual.render.__wrapped__('README')
        assert 'https://example.org/v?a=1&amp;b=2' in page and 'Video: Schedare in tabella' in page
        assert page.index('id="schedare-in-tabella"') < page.index('Video:') < page.index('si salva da sola')
        assert 'Video:' not in other and index.count('Video:') == 1
    test("Tutorial video: collegati solo se pubblicati", _)
