"""Test: testi Textile nelle schede, negli elenchi e nelle maschere."""
import re

from django.urls import reverse

from tests import test, section, client

TEXT = 'Prima *grassa* e _corsiva_\nseconda "sito":https://a.it/?x=1&y=2 <b>no</b>\n\n* uno\n* due\n\n# primo'
HTML = ('<div class="textile"><p>Prima <strong>grassa</strong> e <em>corsiva</em><br>seconda '
        '<a href="https://a.it/?x=1&amp;y=2" target="_blank" rel="noopener noreferrer">sito</a> &lt;b&gt;no&lt;/b&gt;</p>'
        '<ul><li>uno</li><li>due</li></ul><ol><li>primo</li></ol></div>')


def run():
    section("17i. Formattazione Textile")
    from archimista_python.archive import forms as f, models as m
    from archimista_python.archive.forms.custodian import CustodianBuildingForm
    from archimista_python.archive.forms.document_form import DocumentFormForm
    from archimista_python.archive.forms.iccd import IccdDescriptionForm
    from archimista_python.archive.forms.institution import InstitutionForm
    from archimista_python.archive.forms.project import ProjectForm
    from archimista_python.archive.templatetags.archive_textile import textile
    from archimista_python.archive.widgets import TextileArea

    def fields(form):
        return [name for name, field in form.base_fields.items() if isinstance(field.widget, TextileArea)]

    def _test_filter():
        assert textile(TEXT) == HTML
        assert textile(None) == textile('') == textile(' \n') == ''
        for text in ('"x":javascript:alert(1)', '"x":https://a.it/"onclick="alert(1)', '*<script>*', '"<i>":http://a.it'):
            html = textile(text)
            assert '<script' not in html and '<i>' not in html and 'href="javascript' not in html, html
            assert 'onclick="' not in html, html
        assert textile('nome_del_file 3*4*5 * x') == '<div class="textile"><p>nome_del_file 3*4*5 * x</p></div>'
    test("Textile: HTML corretto e sicuro", _test_filter)

    def _test_pages():
        """Ogni campo con l'editor si vede formattato nella sua scheda."""
        fond = m.Fond.objects.create(name='F', **{n: TEXT for n in fields(f.FondForm)})
        unit = m.Unit.objects.create(fond=fond, title='U', sc2_tsk='', **{n: TEXT for n in fields(f.UnitForm)})
        m.IccdDescription.objects.create(unit=unit, sgtd=TEXT)
        creator = m.Creator.objects.create(creator_type='C', **{n: TEXT for n in fields(f.CreatorForm)})
        custodian = m.Custodian.objects.create(**{n: TEXT for n in fields(f.CustodianForm)})
        m.CustodianBuilding.objects.create(custodian=custodian, name='S', custodian_building_type='x', description=TEXT)
        assert fields(CustodianBuildingForm) == ['description'] and fields(IccdDescriptionForm) == ['sgtd']
        pages = [('fond', fond, f.FondForm, 0), ('unit', unit, f.UnitForm, 1), ('creator', creator, f.CreatorForm, 0),
                 ('custodian', custodian, f.CustodianForm, 1),
                 ('project', m.Project.objects.create(name='P', description=TEXT, note=TEXT), ProjectForm, 0),
                 ('institution', m.Institution.objects.create(name='I', description=TEXT), InstitutionForm, 0),
                 ('document_form', m.DocumentForm.objects.create(name='D', description=TEXT), DocumentFormForm, 0)]
        for name, obj, form, more in pages:
            page = client.get(reverse(f'archive:{name}_detail', args=[obj.pk])).content.decode()
            count = len(fields(form)) + more
            assert len(fields(form)) and page.count(HTML) >= count, f'{name}: {page.count(HTML)} su {count}'
            assert '*grassa*' not in page, name
            page = client.get(reverse(f'archive:{name}_detail', args=[obj.pk]) + 'edit/').content.decode()
            assert 'textile/editor.js' in page, name
            shown = re.findall(r'<textarea name="([^"]+)"[^>]*class="[^"]*\btextile\b', page)
            missing = set(fields(form)) - set(shown) - {s.split('-')[-1] for s in shown}
            assert not missing, f'{name}: mancano nella maschera {missing}'
    test("Textile: schede formattate, maschere con editor", _test_pages)

    def _test_lists():
        m.Fond.objects.create(name='Elencato', abstract='Un *abstract* con "sito":https://a.it')
        page = client.get(reverse('archive:fond_list')).content.decode()
        assert 'Un abstract con sito (https://a.it)' in page
        page = client.get(reverse('archive:search'), {'q': 'Elencato'}).content.decode()
        assert '*abstract*' not in page
    test("Textile: elenchi senza simboli", _test_lists)

    def _test_creator_list():
        for name in ('zeta Textile', 'Alfa Textile'):
            creator = m.Creator.objects.create(creator_type='C', history='Storia che non è un nome')
            m.CreatorName.objects.create(creator=creator, name=name, preferred=True)
        text = ''.join(client.get(reverse('archive:creator_list'), {'page': p}).content.decode() for p in (1,))
        assert 'Storia che non' not in text and text.index('Alfa Textile') < text.index('zeta Textile')
    test("Produttori: elenco con il nome, in ordine alfabetico", _test_creator_list)

    def _test_unit_notes():
        form = f.UnitForm()
        assert {'access_condition_note', 'use_condition_note'} <= set(form.fields)
    test("Unità: note su accesso e riproduzione nella maschera", _test_unit_notes)

    def _test_quick_export():
        from archimista_python.archive.export_utils import generate_fond_pdf
        fond = m.Fond.objects.create(name='A & <B>', abstract='x < y & *z*', history='<b>aperto')
        assert generate_fond_pdf(fond)
    test("Export rapido: simboli speciali nel testo", _test_quick_export)
