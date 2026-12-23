"""Test: scheda ICCD nella maschera delle unità, pagine e dati bibliografici delle fonti."""
from django.urls import reverse
from lxml import html

from tests import test, section, client


def form_data(url):
    """I dati che il browser invierebbe salvando la maschera senza toccare nulla."""
    response = client.get(url)
    assert response.status_code == 200, (url, response.status_code)
    form = max(html.fromstring(response.content.decode()).xpath('//form'), key=lambda f: len(f.xpath('.//input')))
    data = {}
    for field in form.xpath('.//input[@name]|.//select[@name]|.//textarea[@name]'):
        if '__prefix__' in field.name or field.get('type') in ('checkbox', 'radio') and not field.checked:
            continue
        value = field.value
        if field.tag == 'select' and field.multiple:
            data.setdefault(field.name, []).extend(value)
        else:
            data.setdefault(field.name, []).append((value or '').removeprefix('\n'))
    return data


def post(url, data):
    response = client.post(url, data)
    assert response.status_code == 302, (url, response.status_code)


def values(obj, *skip):
    return {f.name: getattr(obj, f.attname) for f in obj._meta.concrete_fields
            if f.name not in ('created_at', 'updated_at', *skip)}


def run():
    section("Scheda ICCD e fonti")
    from archimista_python.archive import models as m

    CARD = ('denomination', 'object_type', 'category', 'age_century', 'esc', 'sgtd', 'utf', 'uto',
            'pvc', 'ldcn', 'ldcu', 'ldcm')
    TECH = ('mtcm', 'mtct', 'mtc', 'mtx', 'misa', 'misl', 'misp', 'miss')

    def make_unit(title):
        fond = m.Fond.objects.create(name='Fondo ICCD', created_by=1, updated_by=1)
        return m.Unit.objects.create(title=title, fond=fond, created_by=1, updated_by=1)

    def full_unit(title):
        unit = make_unit(title)
        card = m.IccdDescription.objects.create(unit=unit, **{f: f'{f} v' for f in CARD})
        card.authors.add(m.IccdAuthor.objects.create(name='Rossi', role='pittore', autm='firma', biography='1800'))
        m.IccdSubject.objects.create(iccd_description=card, subject='paesaggio', subject_type='t')
        m.IccdTechSpec.objects.create(unit=unit, misu='pollici', **{f: f'{f} v' for f in TECH})
        m.IccdDamage.objects.create(unit=unit, code='', description='lacune')
        return unit

    def snapshot(unit):
        unit = m.Unit.objects.get(pk=unit.pk)
        return (values(unit.iccd_card), values(unit.iccd_tech_spec), [values(a) for a in unit.iccd_card.authors.all()],
                [values(s) for s in unit.iccd_card.iccd_subjects.all()], [values(d) for d in unit.iccd_damages.all()])

    def _test_unchanged():
        unit = full_unit('ICCD invariata')
        before, url = snapshot(unit), reverse('archive:unit_update', args=[unit.pk])
        data = form_data(url)
        post(url, data)
        assert snapshot(unit) == before, (before, snapshot(unit))
        # una richiesta senza la scheda ICCD non la svuota
        post(url, {k: v for k, v in data.items() if not k.startswith('iccd')})
        assert snapshot(unit) == before
    test("ICCD: salvare l'unità senza modifiche conserva la scheda", _test_unchanged)

    def _test_edit():
        unit = make_unit('ICCD nuova')
        url = reverse('archive:unit_update', args=[unit.pk])
        data = form_data(url)
        post(url, data)
        unit = m.Unit.objects.get(pk=unit.pk)
        assert not hasattr(unit, 'iccd_card') and not hasattr(unit, 'iccd_tech_spec'), 'scheda vuota creata'
        post(url, {**data, 'iccd-ldcm': 'Raccolta X', 'iccd_tech-misa': '12', 'iccd_authors-0-name': 'Bianchi',
                   'iccd_authors-0-autm': 'bibliografia', 'iccd_subjects-0-subject': 'ritratto',
                   'iccd_damages-0-description': 'macchie'})
        unit = m.Unit.objects.get(pk=unit.pk)
        assert unit.iccd_card.ldcm == 'Raccolta X' and unit.iccd_tech_spec.misa == '12'
        assert [(a.name, a.autm) for a in unit.iccd_card.authors.all()] == [('Bianchi', 'bibliografia')]
        assert [s.subject for s in unit.iccd_card.iccd_subjects.all()] == ['ritratto']
        page = client.get(reverse('archive:unit_detail', args=[unit.pk])).content.decode()
        for text in ('Raccolta X', 'Bianchi', 'bibliografia', 'ritratto', 'macchie'):
            assert text in page, text
        post(url, {**form_data(url), 'iccd_authors-0-DELETE': 'on', 'iccd_subjects-0-DELETE': 'on'})
        assert not unit.iccd_card.authors.exists() and not unit.iccd_card.iccd_subjects.exists()
        assert m.IccdAuthor.objects.filter(name='Bianchi').exists(), "l'autore può servire ad altre schede"
    test("ICCD: creare, vedere, togliere dalla maschera", _test_edit)

    def _test_shared_author():
        first, second = full_unit('ICCD uno'), full_unit('ICCD due')
        second.iccd_card.authors.set(first.iccd_card.authors.all())
        url = reverse('archive:unit_update', args=[first.pk])
        post(url, {**form_data(url), 'iccd_authors-0-name': 'Verdi'})
        assert [a.name for a in first.iccd_card.authors.all()] == ['Verdi']
        assert [a.name for a in second.iccd_card.authors.all()] == ['Rossi']
    test("ICCD: modificare un autore non tocca le altre schede", _test_shared_author)

    def _test_pages():
        source = m.Source.objects.create(title='Fonte pagine')
        fond = m.Fond.objects.create(name='Fondo pagine', created_by=1, updated_by=1)
        unit = m.Unit.objects.create(title='Unità pagine', fond=fond, created_by=1, updated_by=1)
        creator = m.Creator.objects.create(creator_type='C', created_by=1, updated_by=1)
        m.CreatorName.objects.create(creator=creator, name='Comune pagine', qualifier='A', preferred=True)
        custodian = m.Custodian.objects.create(created_by=1, updated_by=1)
        m.CustodianName.objects.create(custodian=custodian, name='Archivio pagine', qualifier='AU', preferred=True)
        for kind, obj, prefix in (('fond', fond, 'rel_fond_source'), ('unit', unit, 'rel_unit_source'),
                                  ('creator', creator, 'relcreatorsource_set'),
                                  ('custodian', custodian, 'rel_custodian_sources')):
            rel = getattr(obj, f'rel_{kind}_sources').create(source=source, pages='10-12')
            url = reverse(f'archive:{kind}_update', args=[obj.pk])
            data = form_data(url)
            key = f'{prefix}-0-pages'
            assert data.get(key) == ['10-12'], (kind, [k for k in data if 'source' in k])
            post(url, {**data, key: '33-34'})
            rel.refresh_from_db()
            assert rel.pages == '33-34' and getattr(obj, f'rel_{kind}_sources').count() == 1, kind
            page = client.get(reverse(f'archive:{kind}_detail', args=[obj.pk])).content.decode()
            assert 'Fonte pagine' in page and '33-34' in page, kind
    test("Fonti: pagine nei legami con complessi, unità, produttori, conservatori", _test_pages)

    def _test_source():
        source = m.Source.objects.create(title='Articolo', short_title='A', source_type_code=1)
        url = reverse('archive:source_edit', args=[source.pk])
        extra = {'identifier': 'ID-7', 'book_title': 'Miscellanea', 'periodical': 'Rassegna', 'volume': 'XII',
                 'issue': 'n. 3', 'pages': '5-9', 'institution': 'Istituto'}
        post(url, {**form_data(url), **extra})
        source.refresh_from_db()
        assert {k: getattr(source, k) for k in extra} == extra
        page = client.get(reverse('archive:source_detail', args=[source.pk])).content.decode()
        for text in extra.values():
            assert text in page, text
    test("Fonti: identificativo, periodico, fascicolo e altri dati", _test_source)

    def _test_relation_type():
        def creator(name):
            obj = m.Creator.objects.create(creator_type='C', created_by=1, updated_by=1)
            m.CreatorName.objects.create(creator=obj, name=name, qualifier='A', preferred=True)
            return obj
        first, second = creator('Ente uno'), creator('Ente due')
        rel = m.RelCreatorCreator.objects.create(creator=first, related_creator=second, association_type='tipo mio')
        url = reverse('archive:creator_update', args=[first.pk])
        post(url, form_data(url))
        rel.refresh_from_db()
        assert rel.association_type == 'tipo mio' and rel.related_creator_id == second.pk
    test("Produttori: il tipo di legame si conserva", _test_relation_type)

    def _test_creator_name():
        url = reverse('archive:creator_create')
        post(url, {**form_data(url), 'creator_type': 'P', 'preferred_name-first_name': 'Ada',
                   'preferred_name-last_name': 'Neri', 'preferred_name-name': ''})
        creator = m.CreatorName.objects.get(last_name='Neri').creator
        assert creator.preferred_name.name == 'Neri, Ada'
        m.CreatorName.objects.create(creator=creator, name='Altro nome', qualifier='P', preferred=False)
        url = reverse('archive:creator_update', args=[creator.pk])
        post(url, {**form_data(url), 'preferred_name-name': 'Neri Ada'})
        names = list(creator.creator_names.order_by('pk').values_list('name', 'preferred'))
        assert names == [('Neri Ada', True), ('Altro nome', False)], names
    test("Produttori: creare e rinominare dalla maschera", _test_creator_name)

    def _test_urls():
        fond = m.Fond.objects.create(name='Fondo indirizzi', created_by=1, updated_by=1)
        unit = m.Unit.objects.create(title='Unità indirizzi', fond=fond, created_by=1, updated_by=1)
        custodian = m.Custodian.objects.create(created_by=1, updated_by=1)
        m.CustodianName.objects.create(custodian=custodian, name='Archivio indirizzi', qualifier='AU', preferred=True)
        for kind, obj, key in (('unit', unit, 'unit_urls'), ('fond', fond, 'fond_urls'),
                               ('custodian', custodian, 'custodian_urls')):
            url = reverse(f'archive:{kind}_update', args=[obj.pk])
            data = {**form_data(url), f'{key}-0-url': 'https://esempio.it/x'}
            data.pop(f'{key}-0-position', None)
            post(url, data)
            related = 'custodian_urls' if kind == 'custodian' else f'{kind}_urls'
            assert getattr(obj, related).count() == 1, (kind, [k for k in data if 'url' in k])
    test("Indirizzi: si salvano da complessi, unità, conservatori", _test_urls)

    def _test_search():
        from archimista_python.archive.record_search import FIELD_LABELS
        assert 'iccd' in FIELD_LABELS
        unit = full_unit('Unità cercata')
        unit.iccd_card.sgtd = 'zibaldonequattro'
        unit.iccd_card.save()
        page = client.get(reverse('archive:advanced_search'), {'q': 'zibaldonequattro'}).content.decode()
        assert 'Unità cercata' in page
    test("Ricerca: trova i campi ICCD", _test_search)

    def _test_custodian_unchanged():
        custodian = m.Custodian.objects.create(legal_status='PU', created_by=1, updated_by=1)
        m.CustodianName.objects.create(custodian=custodian, name='Nome vero', qualifier='AU', preferred=True)
        m.CustodianName.objects.create(custodian=custodian, name='Altro', qualifier='AC', preferred=False)
        url = reverse('archive:custodian_update', args=[custodian.pk])
        post(url, form_data(url))
        custodian.refresh_from_db()
        names = list(custodian.custodian_names.order_by('pk').values_list('name', 'qualifier', 'preferred'))
        assert names == [('Nome vero', 'AU', True), ('Altro', 'AC', False)], names
        assert custodian.legal_status == 'PU', custodian.legal_status

    def _test_codes():
        old = m.Creator.objects.create(creator_type='E', created_by=1, updated_by=1)
        assert old.creator_type == 'C'
        m.CreatorName.objects.create(creator=old, name='Ente codici', qualifier='A', preferred=True)
        url = reverse('archive:creator_update', args=[old.pk])
        post(url, form_data(url))
        old.refresh_from_db()
        assert old.creator_type == 'C'
        assert 'Ente' in client.get(reverse('archive:creator_detail', args=[old.pk])).content.decode()
        assert m.Custodian.objects.create(legal_status='R', created_by=1, updated_by=1).legal_status == 'PR'
    test("Codici di Ruby per enti e condizione giuridica", _test_codes)
    test("Conservatori: salvare senza modifiche conserva nomi e condizione giuridica", _test_custodian_unchanged)
