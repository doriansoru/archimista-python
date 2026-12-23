"""Test: report PDF, RTF e anteprima con un archivio in cui ogni campo è compilato."""
import re
import subprocess
import shutil

from django.http import QueryDict
from django.test import Client
from django.urls import reverse

from tests import test, section, client, admin_user
from tests.test_xml_export import Filler, full_archive

# Campi che un report non mostra, con il motivo; ogni altro campo compilato deve esserci
NOT_IN_REPORTS = {
    # dati interni o di ordinamento
    'Unit.sort_letter', 'Unit.sort_number',
    # delle schede collegate si stampa la citazione o il nome, come in Ruby
    'Source.editor', 'Source.related_item', 'Source.related_item_specs', 'Source.abstract',
    'Source.institution', 'Source.volume', 'Source.pages', 'Source.book_title', 'Source.identifier',
    'Source.periodical', 'Source.issue',
    'SourceUrl.url', 'SourceUrl.note',
    'Institution.identifier', 'Institution.identifier_source', 'Institution.description', 'Institution.note',
    'InstitutionEditor.name', 'InstitutionEditor.qualifier', 'InstitutionEditor.editing_type',
    'DocumentForm.description', 'DocumentForm.note',
    'DocumentFormEditor.name', 'DocumentFormEditor.qualifier', 'DocumentFormEditor.editing_type',
}


def rtf_text(content):
    """Testo di un RTF, e controllo che i gruppi siano bilanciati."""
    raw, depth, out = content.decode('ascii'), 0, []
    token = re.compile(r"\\u(-?\d+)\?|\\([\\{}])|\\([a-z*]+)(-?\d*) ?|([{}])|(\n)|([^\\{}\n]+)")
    for match in token.finditer(raw):
        code, escaped, word, _, brace, _, plain = match.groups()
        if brace:
            depth += 1 if brace == '{' else -1
            assert depth >= 0, 'RTF: gruppo chiuso due volte'
        elif word in ('par', 'line', 'tab'):
            out.append(' ')
        elif word == 'paperw':
            out.clear()  # fin qui solo tabelle di caratteri e stili
        else:
            out.append(chr(int(code) % 65536) if code else escaped or plain or '')
    assert depth == 0, 'RTF: gruppi non chiusi'
    return ''.join(out).encode('utf-16', 'surrogatepass').decode('utf-16')


def pdf_text(content):
    assert content.startswith(b'%PDF')
    out = subprocess.run(['pdftotext', '-raw', '-', '-'], input=content, capture_output=True, check=True)
    return out.stdout.decode()


def run():
    section("17h. Report con l'archivio completo")
    from archimista_python.archive import models as m, report_content
    from archimista_python.archive.models import UserProfile
    from archimista_python.archive.report_content import FIELDS

    filler = Filler()
    data = full_archive(filler)
    project = m.Project.objects.get(name='Riordino')
    project_marks = Filler()
    values = {f: f'zp{f}x' for f in ('description', 'note', 'project_type')}
    m.Project.objects.filter(pk=project.pk).update(start_year=1990, end_year=1995, status=2, **values)
    project_marks.make(m.ProjectUrl, project=project)
    project_marks.make(m.ProjectManager, project=project)
    project_marks.make(m.ProjectStakeholder, project=project)
    # la numerazione dei due riempitivi è la stessa: i valori di progetto si distinguono dal prefisso
    for model in (m.ProjectUrl, m.ProjectManager, m.ProjectStakeholder):
        for row in model.objects.filter(project=project):
            for field in ('url', 'note', 'name', 'qualifier'):
                if hasattr(row, field):
                    setattr(row, field, f'zp{model.__name__}{field}x')
                    values[f'{model.__name__}{field}'] = getattr(row, field)
            row.save()
    m.CustodianBuilding.objects.create(custodian=data['custodian'], custodian_building_type='sede legale',
                                       name='Palazzo legale', city='Pisa')
    targets = {'inventory': data['top'].pk, 'project': project.pk, 'custodian': data['custodian'].pk}

    def choose(every=True):
        fields = {e: {'fields': [f.name for f in rows], 'captions': True} for e, rows in FIELDS.items()}
        UserProfile.objects.filter(user=admin_user).update(
            report_settings={name: fields for name in targets} if every else {})

    def report(name, kind='html', pk=None):
        resp = client.get(reverse(f'archive:report_{name}', args=[pk or targets[name]]), {'format': kind})
        assert resp.status_code == 200, resp.status_code
        if kind == 'html':
            return re.sub(r'<div class="modal fade".*', '', resp.content.decode(), flags=re.S)
        assert f'filename="{name}-' in resp['Content-Disposition']
        return rtf_text(resp.content) if kind == 'rtf' else pdf_text(resp.content)

    def _test_every_field():
        choose()
        wrong = NOT_IN_REPORTS - set(filler.expected.values())
        assert not wrong, f'eccezioni inutili: {wrong}'
        kinds = ['html', 'rtf'] + (['pdf'] if shutil.which('pdftotext') else [])
        for name in targets:
            for kind in kinds:
                found = re.sub(r'\s+', '', report(name, kind))
                shown = {field for mark, field in filler.expected.items() if mark in found}
                lost = set(filler.expected.values()) - shown - NOT_IN_REPORTS
                assert not lost, f'{name} {kind}, campi persi: {sorted(lost)}'
                assert not shown & NOT_IN_REPORTS, f'{name} {kind}: {shown & NOT_IN_REPORTS}'
                missing = [key for key, mark in values.items() if mark not in found]
                assert not missing, f'{name} {kind}, progetto: {missing}'
    test("Report: nessun campo compilato va perso in HTML, PDF e RTF", _test_every_field)

    def _test_same_content():
        choose()
        for name in targets:
            html = re.sub(r'<style>.*?</style>', '', report(name), flags=re.S)
            html = html[html.index('<div class="report'):]
            rtf = re.sub(r'\W+', '', report(name, 'rtf'))
            from html import unescape
            for text in re.findall(r'>([^<>]+)<', html):
                text = re.sub(r'\W+', '', unescape(text))
                assert text in rtf, f'{name}: "{text}" manca nel RTF'
    test("Report: anteprima e RTF hanno lo stesso contenuto", _test_same_content)

    def _test_defaults():
        choose(False)
        text = report('inventory')
        found = {field for mark, field in filler.expected.items() if mark in text}
        assert {'Fond.history', 'Fond.note', 'Creator.history', 'Custodian.holdings', 'Unit.content',
                'Unit.reference_number', 'Source.author', 'RelUnitSource.pages'} <= found
        assert not {'Unit.restoration', 'FondUrl.url', 'Sc2Author.autn', 'FeOpera.place_name'} & found
    test("Report: campi predefiniti come in Ruby", _test_defaults)

    def _test_structure():
        choose(False)
        for kind in ('html', 'rtf'):
            text = report('inventory', kind)
            assert 'Nel cestino' not in text
            places = [text.index(t) for t in ('Serie A', 'Titolo I', 'Unità della serie')]
            assert places == sorted(places), places
            for title in ('Sottounità', 'Sotto-sottounità'):
                assert title in text
        numbers = re.findall(r'<p class="unit-number">([^<]*)</p>', report('inventory'))
        assert numbers == ['1', '1.1', '1.1.1', '2'], numbers
        # l'inventario di una parte ha solo quella parte, con la numerazione del fondo intero
        for kind in ('html', 'rtf'):
            part = report('inventory', kind, data['title'].pk)
            assert 'Titolo I' in part and 'Fondo completo' not in part, kind
        assert re.findall(r'unit-number">([^<]*)<', report('inventory', 'html', data['title'].pk)) == ['2']
    test("Report: livelli in ordine, unità annidate, numerazione, cestino escluso", _test_structure)

    def _test_project_fonds():
        choose(False)
        alone = m.Fond.objects.create(name='Senza conservatore', description='solo qui')
        gone = m.Fond.objects.create(name='Buttato', trashed=True)
        other = m.Fond.objects.create(name='Di un altro progetto')
        for fond in (alone, gone):
            m.RelProjectFond.objects.create(project=project, fond=fond)
        m.RelCustodianFond.objects.create(custodian=data['custodian'], fond=other)
        text = report('project')
        assert text.count('<h4>Senza conservatore</h4>') == 1 and text.count('<h4>Fondo completo</h4>') == 1
        assert 'Buttato' not in text and 'Di un altro progetto' not in text
        assert '1990-1995' in text
        assert 'Di un altro progetto' in report('custodian')
        for rows in (m.RelProjectFond.objects.filter(fond__in=(alone, gone)),
                     m.RelCustodianFond.objects.filter(fond=other)):
            rows.delete()
    test("Report progetto: ogni complesso una volta, anche senza conservatore", _test_project_fonds)

    def _test_text():
        choose(False)
        text = ('Prima *grassa* e _corsiva_ {graffe} \\barra\\ <b>no</b>\r\nseconda "sito":https://a.it/?x=1&y=2\n\n'
                '* uno\n* due\n\n# primo\n# secondo\n\n«€ – ’» ελληνικά 😀 nome_del_file 3*4*5')
        fond = m.Fond.objects.create(name='Testi {1} è', history=text)
        html = report('inventory', 'html', fond.pk)
        assert '<strong>grassa</strong> e <em>corsiva</em> {graffe}' in html
        assert '&lt;b&gt;no&lt;/b&gt;<br>seconda <a href="https://a.it/?x=1&amp;y=2">sito</a>' in html
        assert '<ul><li>uno</li><li>due</li></ul>' in html and '<ol><li>primo</li>' in html
        rtf = report('inventory', 'rtf', fond.pk)
        for piece in ('Testi {1} è', 'Prima grassa e corsiva {graffe} \\barra\\ <b>no</b>', '«€ – ’» ελληνικά 😀',
                      'nome_del_file 3*4*5'):
            assert piece in rtf, f'{piece!r} non in {rtf}'
        raw = client.get(reverse('archive:report_inventory', args=[fond.pk]), {'format': 'rtf'}).content
        assert b'{\\b grassa}' in raw and b'HYPERLINK "https://a.it/?x=1&y=2"' in raw
        assert b'1.\\tab primo' in raw and b'2.\\tab secondo' in raw
    test("Report: Textile, simboli e caratteri di ogni lingua", _test_text)

    def _test_captions_and_buildings():
        fields = {e: {'fields': [], 'captions': True} for e in FIELDS}
        fields['custodian'] = {'captions': True, 'fields': [
            'custodian_headquarter.name', 'custodian_headquarter.city', 'custodian_other_buildings.city']}
        UserProfile.objects.filter(user=admin_user).update(report_settings={'custodian': fields})
        text = report('custodian')
        assert text.count('Sede legale') == 1 and 'Denominazione sede: Palazzo legale; Comune: Pisa' in text
        assert '<li>Comune: Lucca (LU)</li>' in text
        fields['custodian']['captions'] = False
        UserProfile.objects.filter(user=admin_user).update(report_settings={'custodian': fields})
        text = report('custodian')
        assert 'Sede legale' not in text and '<li>Palazzo legale; Pisa</li>' in text
    test("Report: sedi riunite, report senza etichette", _test_captions_and_buildings)

    def _test_settings():
        choose(False)
        url = reverse('archive:report_inventory', args=[targets['inventory']])
        page = client.get(url).content.decode()
        assert 'value="restoration"' in page and page.count('data-default=') == sum(map(len, FIELDS.values()))
        resp = client.post(url, {'unit': ['restoration', 'inesistente'], 'fond_no_captions': 'on'})
        assert resp.status_code == 302 and resp.url == url
        saved = UserProfile.objects.get(user=admin_user).report_settings
        assert set(saved) == {'inventory'}
        assert saved['inventory']['unit'] == {'fields': ['restoration'], 'captions': True}
        assert saved['inventory']['fond'] == {'fields': [], 'captions': False}
        text = report('inventory')
        found = {field for mark, field in filler.expected.items() if mark in text}
        # oltre al campo scelto, solo i titoli delle schede e la data accanto al nome del fondo
        assert found == {'Unit.restoration', 'CreatorName.name', 'CustodianName.name',
                         'Event.start_date_display', 'Event.end_date_display'}, found
        assert 'Contenuto' not in text
        # le altre scelte restano quelle predefinite
        assert filler.expected and 'Cenni storico istituzionali' in report('custodian')
        chosen = report_content.Settings(report_content.Settings.from_post(QueryDict('unit=content&unit=unit_type')))
        assert [f.name for f in chosen.selected['unit']] == ['unit_type', 'content']
    test("Report: scelta dei campi conservata nel profilo", _test_settings)

    def _test_reader():
        user = type(admin_user).objects.create_user('lettore-report', password='x-Prova-123')
        user.archive_profile.must_change_password = False
        user.archive_profile.save()
        reader = Client()
        reader.force_login(user)
        url = reverse('archive:report_inventory', args=[targets['inventory']])
        assert reader.get(url).status_code == 200
        assert reader.post(url, {'unit': 'content'}).status_code == 302
        user.archive_profile.refresh_from_db()
        assert user.archive_profile.report_settings['inventory']['unit']['fields'] == ['content']
        choose(False)
    test("Report: la sola lettura può scegliere i campi", _test_reader)

    def _test_index():
        text = client.get(reverse('archive:report_index')).content.decode()
        assert 'Buttato' not in text and 'Fondo completo' in text and 'Riordino' in text
    test("Report: l'indice non elenca i complessi nel cestino", _test_index)

    def _test_queries():
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        choose()
        fond = m.Fond.objects.create(name='Tante unità')

        def count(total):
            m.Unit.objects.bulk_create(m.Unit(fond=fond, root_fond=fond, title=f'U{i}', sequence_number=i)
                                       for i in range(total))
            chosen = report_content.Settings(UserProfile.objects.get(user=admin_user).report_settings['inventory'])
            with CaptureQueriesContext(connection, ) as queries:
                report_content.inventory(fond, chosen)
            return len(queries)
        first, second = count(5), count(40)
        assert second <= first + 2, f'{first} query con 5 unità, {second} con 45'
        choose(False)
    test("Report: il numero di query non cresce con le unità", _test_queries)
