"""Test: elenchi di un complesso (struttura, unità, etichette, produttori) in HTML, PDF, CSV e Excel."""
import csv
import io
import re
import shutil
import zipfile
from xml.etree import ElementTree

from django.urls import reverse

from tests import test, section, client
from tests.test_reports_full import pdf_text


def run():
    section("17l. Elenchi di complessi e unità")
    from archimista_python.archive import models as m
    top = m.Fond.objects.create(name='Archivio & Elenchi', fond_type='fondo')
    serie = m.Fond.objects.create(name='Serie <uno>', parent=top, fond_type='serie', sequence_number=1)
    m.Fond.objects.create(name='Serie nel cestino', parent=top, trashed=True)
    m.Event.objects.create(content_object=serie, start_date_display='1801', start_date_place='Lucca', preferred=True)

    def unit(title, fond, ref, n, parent=None, **values):
        return m.Unit.objects.create(title=title, fond=fond, root_fond=top, reference_number=ref, sequence_number=n,
                                     parent=parent, **values)
    ten = unit('Lettere', top, 'b. 10', 1, tmp_reference_string='zeta', folder_number='7', file_number='3')
    unit('Allegato', top, 'b. 2', 2, ten)
    unit('=1+1 "è" <b>', serie, None, 3)
    m.Event.objects.create(content_object=ten, start_date_display='1850', preferred=True)
    for name in ('Zeno', 'Anna'):
        person = m.Creator.objects.create(creator_type='P')
        m.CreatorName.objects.create(creator=person, name=name, preferred=True, qualifier='A')
        for fond in (top, serie):
            m.RelCreatorFond.objects.create(creator=person, fond=fond)

    def get(name, fond=top, **params):
        resp = client.get(reverse(f'archive:report_{name}', args=[fond.pk]), params)
        assert resp.status_code == 200, resp.status_code
        return resp

    def rows(resp):
        body = resp.content.decode().split('<tbody>')[1].split('</tbody>')[0]
        return [re.findall(r'<td>(.*?)</td>', row, re.S) for row in body.split('</tr>')[:-1]]

    def _summary():
        resp = get('summary')
        assert rows(resp) == [['fondo', 'Archivio &amp; Elenchi', '', '2'],
                              ['serie', '— Serie &lt;uno&gt;', 'Lucca, 1801', '1']], rows(resp)
        assert rows(get('summary', serie))[0][1] == 'Serie &lt;uno&gt;'
    test("Struttura: livelli in ordine, date, unità, senza cestino", _summary)

    def _creators():
        assert [r[1] for r in rows(get('creators'))] == ['Anna', 'Zeno']
        empty = m.Fond.objects.create(name='Vuoto')
        assert 'Non sono presenti soggetti produttori' in get('creators', empty).content.decode()
    test("Lista produttori: di tutti i livelli, una volta sola", _creators)

    def _units():
        assert [r[:2] for r in rows(get('units'))] == [
            ['1', 'Lettere'], ['1.1', '— Allegato'], ['2', '=1+1 &quot;è&quot; &lt;b&gt;']], rows(get('units'))
        assert [r[0] for r in rows(get('units', order='reference_number'))] == ['b. 2', 'b. 10', '']
        assert len(rows(get('units', subtree='0'))) == 2
        # il numero resta quello di tutto il fondo anche scegliendo un livello
        for resp in (get('units', serie), get('units', level=serie.pk)):
            assert [r[0] for r in rows(resp)] == ['2']
        assert len(rows(get('units', order='pk; drop', level='x'))) == 3
        assert client.get(reverse('archive:report_units', args=[top.pk]), {'level': 99999999}).status_code == 404
    test("Lista unità: ordine, livello, numerazione", _units)

    def _files():
        expected = ['1', '1', 'Archivio & Elenchi', 'Archivio & Elenchi', 'Lettere', '1850', '', 'zeta', '7', '3', 'b. 10']
        for name in ('units', 'labels'):
            resp = get(name, format='csv')
            assert f'filename="{name}-' in resp['Content-Disposition']
            table = list(csv.reader(io.StringIO(resp.content.decode('utf-8-sig'))))
            assert len(table) == 4 and table[1] == expected and table[3][4] == '\'=1+1 "è" <b>', table
            book = zipfile.ZipFile(io.BytesIO(get(name, format='xlsx').content))
            for part in book.namelist():
                ElementTree.fromstring(book.read(part))
            sheet = ElementTree.fromstring(book.read('xl/worksheets/sheet1.xml'))
            found = [[''.join(cell.itertext()) for cell in row] for row in sheet[0]]
            table[3][4] = '=1+1 "è" <b>'  # l'apostrofo serve solo al CSV: in Excel le celle sono testi
            assert found == table, found
    test("Unità in CSV ed Excel: stesse righe, testi intatti", _files)

    def _labels():
        page = get('labels').content.decode()
        assert '<em>Lettere</em>' in page and '[s.d.]' in page and 'b. 10' in page
        assert page.split('class="labels"')[1].count('<tr>') == 2
    test("Etichette: due per riga", _labels)

    def _preview():
        many = m.Fond.objects.create(name='Tante')
        m.Unit.objects.bulk_create([m.Unit(title=f'Unità {i}', fond=many, root_fond=many, sequence_number=i)
                                    for i in range(1, 251)])
        page = get('units', many)
        assert len(rows(page)) == 100 and 'Anteprima di 100' in page.content.decode()
        assert len(get('units', many, format='csv').content.decode().splitlines()) == 251
        if shutil.which('pdftotext'):
            assert 'Unità 250' in pdf_text(get('units', many, format='pdf').content)
    test("Anteprima di 100 righe, file completi", _preview)

    def _pdf():
        if shutil.which('pdftotext'):
            for name, text in (('summary', 'Serie <uno>'), ('labels', '[s.d.]'), ('creators', 'Anna'), ('units', '1.1')):
                assert text in pdf_text(get(name, format='pdf').content), name
        index = client.get(reverse('archive:report_index')).content.decode()
        for name in ('summary', 'units', 'labels', 'creators'):
            assert reverse(f'archive:report_{name}', args=[top.pk]) in index
    test("Elenchi in PDF e collegamenti dalla pagina dei report", _pdf)
