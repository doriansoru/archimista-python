"""Test: ogni campo compilato si vede nella sua scheda e si trova con la ricerca."""
import re

from django.urls import reverse

from tests import test, section, client
from tests.test_xml_export import Filler, full_archive

INTERNAL = {'Unit.sort_letter', 'Unit.sort_number'}  # servono solo all'ordinamento
NOT_SEARCHED = INTERNAL | {
    # misure e codici: come testo libero darebbero solo risultati casuali
    'Sc2.misa', 'Sc2.misl', 'IccdTechSpec.misa', 'IccdTechSpec.misl', 'IccdTechSpec.misp', 'IccdTechSpec.miss',
    'IccdTechSpec.misu', 'FondLang.code', 'UnitLang.code',
    # pagine e tipo di legame appartengono al collegamento, non alla scheda
    'RelFondSource.pages', 'RelUnitSource.pages', 'RelCreatorSource.pages', 'RelCustodianSource.pages',
    'RelCreatorCreator.association_type',
}
KINDS = ['fond', 'unit', 'creator', 'custodian', 'project', 'source', 'institution', 'document_form', 'heading',
         'anagraphic']


def run():
    section("17k. Ogni campo si vede e si trova")
    from archimista_python.archive import models as m
    from archimista_python.archive.record_search import MODELS, RecordSearch
    filler = Filler()
    data = full_archive(filler)

    def _test_pages():
        pages = []
        for kind in KINDS:
            objects = MODELS[kind].objects.exclude(trashed=True) if kind == 'fond' else MODELS[kind].objects.all()
            for obj in objects:
                resp = client.get(reverse(f'archive:{kind}_detail', args=[obj.pk]))
                assert resp.status_code == 200, (kind, obj.pk, resp.status_code)
                pages.append(re.sub(r'<(script|style).*?</\1>', '', resp.content.decode(), flags=re.S))
        text = ' '.join(pages)
        lost = {field for mark, field in filler.expected.items() if mark not in text}
        assert lost == INTERNAL, f'non visibili: {sorted(lost - INTERNAL)}; eccezioni inutili: {sorted(INTERNAL - lost)}'
    test("Schede: ogni campo compilato si vede", _test_pages)

    def _test_search():
        lost = {field for mark, field in filler.expected.items() if not RecordSearch(text=mark).keys()}
        assert lost == NOT_SEARCHED, (f'non trovati: {sorted(lost - NOT_SEARCHED)}; '
                                      f'eccezioni inutili: {sorted(NOT_SEARCHED - lost)}')
    test("Ricerca: ogni campo compilato si trova", _test_search)

    def _test_right_record():
        """Il risultato è la scheda giusta, e non quelle vicine."""
        m.Event.objects.create(content_object=data['leaf'], start_date_display='datazione-unica-foglia', preferred=False)
        m.Event.objects.create(content_object=data['custodian'], note='datazione-unica-conservatore')
        assert RecordSearch(text='datazione-unica-foglia').keys() == [('unit', data['leaf'].pk)]
        assert RecordSearch(text='datazione-unica-conservatore').keys() == [('custodian', data['custodian'].pk)]
        assert RecordSearch(text='datazione-unica-foglia', field='dates').keys() and \
            not RecordSearch(text='datazione-unica-foglia', field='notes').keys()
    test("Ricerca: estremi cronologici della scheda giusta", _test_right_record)

    def _test_global():
        def go(q):
            return client.get(reverse('archive:search'), {'q': q}).content.decode()
        for kind, field in (('source', 'Source.author'), ('institution', 'Institution.name'),
                            ('document_form', 'DocumentForm.name'), ('anagraphic', 'Anagraphic.surname'),
                            ('heading', 'Heading.name'), ('custodian', 'CustodianBuilding.address')):
            mark = next(k for k, v in filler.expected.items() if v == field)
            assert re.search(rf'href="{reverse(f"archive:{kind}_list")}\d+/"', go(mark)), field
        dobj = data['objects'][0] if data['objects'] else m.DigitalObject.objects.first()
        assert f'href="/digital-objects/{dobj.pk}/"' in go(dobj.title)
        editor = next(k for k, v in filler.expected.items() if v == 'UnitEditor.name')
        assert 'Nessun risultato' in go(editor) and RecordSearch(text=editor, field='editors').keys()
    test("Ricerca dalla barra: fonti, profili, anagrafiche con collegamento", _test_global)

    def _test_filter_by_fond():
        for kind in KINDS:
            assert RecordSearch(types=[kind], fond_id=data['top'].pk).ids(kind), kind
    test("Ricerca: filtro per complesso su ogni tipo di scheda", _test_filter_by_fond)

    def _test_advanced_page():
        page = client.get(reverse('archive:advanced_search'), {'entity_type': 'all', 'q': 'zq'}).content.decode()
        for kind in ('Anagrafica', 'Profilo istituzionale', 'Profilo documentario'):
            assert f'>{kind}</span>' in page or 'Successiva' in page, kind
    test("Ricerca avanzata: nuovi tipi di scheda", _test_advanced_page)
