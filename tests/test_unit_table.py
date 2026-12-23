"""Test: tabella delle unità — celle, colonne, aggiunta in blocco, numeri provvisori, eliminazione."""
from django.urls import reverse

from tests import admin_user, client, section, test


def run():
    section("6c. Tabella delle unità")
    from archimista_python.archive.models import Fond, Sc2, Term, Unit, UserProfile, Vocabulary

    fond = Fond.objects.create(name='Tabella')
    serie = Fond.objects.create(name='Sotto la tabella', parent=fond)
    url = reverse('archive:fond_units_edit', args=[fond.pk])

    def post(name, **data):
        resp = client.post(reverse(f'archive:{name}', args=[fond.pk]), data, follow=True)
        assert resp.status_code == 200, resp.status_code
        return resp.content.decode()

    def cell(unit, field, value):
        return client.post(reverse('archive:unit_cell_update', args=[unit.pk]), {'field': field, 'value': value})

    def numbers():
        return list(Unit.objects.filter(fond=fond, parent=None).order_by('position').values_list('tmp_reference_number', flat=True))

    def _add():
        vocabulary, _ = Vocabulary.objects.get_or_create(name='units.unit_type')
        Term.objects.get_or_create(vocabulary=vocabulary, term_value='tipo di prova', defaults={'term_key': 'prova'})
        page = post('fond_units_create', count=5, title='Foto', unit_type='tipo di prova', number=119)
        assert 'Unità aggiunte in fondo: 5' in page and numbers() == [119, 120, 121, 122, 123]
        unit = Unit.objects.filter(fond=fond).first()
        assert unit.unit_type == 'tipo di prova' and unit.unit_type_term and unit.created_by == admin_user.pk
        post('fond_units_create', count=1, title='Senza numero')
        assert numbers()[-1] is None
        for wrong in ({'count': 201, 'title': 'x'}, {'count': 0, 'title': 'x'}, {'count': 1, 'title': ' '}, {'count': 1, 'title': 'x', 'number': -1}):
            assert 'alert-danger' in post('fond_units_create', **wrong) and len(numbers()) == 6, wrong
    test("Tabella: aggiunta di più unità con numero progressivo", _add)

    def _cells():
        unit = Unit.objects.filter(fond=fond).order_by('position').first()
        other = Unit.objects.get(pk=unit.pk)
        for field, value, wanted in (('title', '  Veduta di <Agliè>\nretro ', 'Veduta di <Agliè>\nretro'), ('folder_number', '12', 12),
                                     ('folder_number', '', None), ('tmp_reference_number', '0', 0), ('given_title', 'on', True),
                                     ('given_title', '', False), ('note', 'appunto', 'appunto')):
            resp = cell(unit, field, value)
            assert resp.status_code == 200, (field, resp.content)
            unit.refresh_from_db()
            assert str(getattr(unit, field)).replace('\r', '') == str(wanted), (field, getattr(unit, field))
        assert unit.updated_by == admin_user.pk and unit.updated_at > other.updated_at
        for field, value in (('title', ' '), ('folder_number', 'dodici'), ('folder_number', '9' * 30), ('unit_type', 'inventata'),
                             ('fond', str(serie.pk)), ('preferred_event', '1900'), ('created_by', '1'), ('', '')):
            resp = cell(unit, field, value)
            assert resp.status_code == 400 and resp.json()['error'], (field, value)
        assert client.post(reverse('archive:unit_cell_update', args=[999999]), {'field': 'title', 'value': 'x'}).status_code == 404
        # menu: testo e voce del vocabolario insieme; una voce importata fuori elenco si può lasciare
        assert cell(unit, 'unit_type', '').status_code == 200
        unit.refresh_from_db()
        assert unit.unit_type is None and unit.unit_type_term is None
        assert cell(unit, 'unit_type', 'tipo di prova').status_code == 200
        unit.refresh_from_db()
        assert unit.unit_type_term.term_value == unit.unit_type == 'tipo di prova'
        Unit.objects.filter(pk=unit.pk).update(unit_type='importata', unit_type_term=None)
        assert '<option value="importata" selected>' in client.get(url).content.decode()
        assert cell(unit, 'unit_type', 'importata').status_code == 200
        # scheda speciale
        assert cell(unit, 'sc2_tsk', 'F').status_code == 200
        Sc2.objects.create(unit=unit, card_type='F')
        assert cell(unit, 'sc2_tsk', 'S').status_code == 200 and Sc2.objects.get(unit=unit).card_type == 'S'
        assert cell(unit, 'sc2_tsk', '').status_code == 400
        page = client.get(url).content.decode()
        assert 'Veduta di &lt;Agliè&gt;' in page and '<Agliè>' not in page
        assert 'value="0"' in page, 'lo zero si vede'
        cell(unit, 'tmp_reference_number', '119')
    test("Tabella: ogni cella si controlla e si salva da sola", _cells)

    def _dates():
        from archimista_python.archive.models import Event
        unit = Unit.objects.filter(fond=fond).order_by('position').first()
        where, key = reverse('archive:unit_dates_update', args=[unit.pk]), 'unit_events-0-'

        def send(existing=False, **values):
            data = {'unit_events-TOTAL_FORMS': 1, 'unit_events-INITIAL_FORMS': int(existing)}
            if existing:
                data[key + 'id'] = event().pk
            return client.post(where, {**data, **{key + name: value for name, value in values.items()}})

        def event():
            return Event.objects.get(object_id=unit.pk, content_type__model='unit')
        page = client.get(where).content.decode()
        assert key + 'start_date_from_year' in page and '<html' not in page
        year = {'start_date_format': 'Y', 'start_date_spec': 'idem', 'start_date_valid': 'C'}
        resp = send(**year, start_date_from_year='1912', start_date_from_month='5', equal_bounds='on', start_date_place='Ivrea')
        assert resp.status_code == 200 and '1912 maggio' in resp.json()['value'] and 'Ivrea' in resp.json()['value'], resp.content
        assert event().preferred and resp.json()['value'] in client.get(url).content.decode()
        detail = client.get(reverse('archive:unit_detail', args=[unit.pk])).content.decode()
        assert '1912 maggio' in detail and '>idem<' not in detail and '>C<' not in detail, 'codici interni nella scheda'
        for wrong in ({'start_date_from_year': 'mille'}, {'start_date_from_year': '9999'},
                      {'start_date_from_year': '1912', 'start_date_from_month': '2', 'start_date_from_day': '31'}):
            resp = send(True, **{**year, 'equal_bounds': 'on', **wrong})
            assert resp.status_code == 400 and 'Estremo iniziale' in resp.json()['error'], (wrong, resp.content)
        assert event().start_date_from.year == 1912
        resp = send(True, **year, start_date_from_year='1920', equal_bounds='on')
        assert resp.status_code == 200 and '1920' in resp.json()['value'] and event().start_date_from.year == 1920
        assert send(True, DELETE='on').json()['value'] == '' and not Event.objects.filter(object_id=unit.pk, content_type__model='unit').exists()
        assert client.post(where, {}).status_code == 400
        assert client.get(reverse('archive:unit_dates_update', args=[999999])).status_code == 404
    test("Tabella: la data si scrive dalla finestra, con le regole della scheda", _dates)

    def _shift():
        assert numbers() == [119, 120, 121, 122, 123, None]
        elsewhere = Unit.objects.create(title='Altrove', fond=serie, tmp_reference_number=121)
        # la 123 va al posto 121
        last = Unit.objects.get(fond=fond, tmp_reference_number=123)
        assert 'aumentate di 1: 2' in post('fond_units_update_numbers', first=121, last=122, step=1)
        assert numbers() == [119, 120, 122, 123, 123, None]
        cell(last, 'tmp_reference_number', '121')
        page = post('fond_reorder_units', criterion='tmp_reference_number', direction='asc', table='1')
        assert 'id="units-table"' in page and numbers() == [119, 120, 121, 122, 123, None]
        assert Unit.objects.filter(fond=fond).order_by('position')[2].pk == last.pk
        post('fond_units_update_numbers', first=121, last='', step=1)
        assert numbers() == [119, 120, 122, 123, 124, None]
        post('fond_units_update_numbers', first=122, step=-1)
        assert numbers() == [119, 120, 121, 122, 123, None]
        for wrong in ({'first': '', 'step': 1}, {'first': 5, 'last': 4, 'step': 1}, {'first': 1, 'step': 7}, {'first': 0, 'step': -1}):
            assert 'alert-danger' in post('fond_units_update_numbers', **wrong), wrong
        elsewhere.refresh_from_db()
        assert numbers() == [119, 120, 121, 122, 123, None] and elsewhere.tmp_reference_number == 121
    test("Tabella: aumenta di 1, da un numero all'altro", _shift)

    def _view():
        page = client.get(url).content.decode()
        assert 'Altrove' not in page and 'Appunti di servizio</th>' not in page
        assert 'Altrove' in client.get(url + '?subtree=1').content.decode()
        page = client.post(url, {'column': ['note', 'title', 'inventata'], 'subtree': '1'}, follow=True).content.decode()
        assert 'Appunti di servizio</th>' in page and 'Busta</th>' not in page and 'Altrove' in page
        assert UserProfile.objects.get(user=admin_user).report_settings['unit_table'] == ['note', 'title']
        from archimista_python.archive.unit_table import COLUMNS
        assert client.post(url, {'column': list(COLUMNS)}, follow=True).status_code == 200
        client.post(url, {})  # nessuna colonna: tornano quelle iniziali
        assert 'Busta</th>' in client.get(url).content.decode()
        Unit.objects.bulk_create([Unit(title=f'n{i}', fond=serie, position=i) for i in range(2, 230)])
        table = reverse('archive:fond_units_edit', args=[serie.pk])
        first, second = (client.get(f'{table}?page={n}').content.decode() for n in (1, 2))
        assert first.count('<tr data-url') == 200 and second.count('<tr data-url') == 29
    test("Tabella: colonne a scelta, livelli inferiori, pagine", _view)

    def _delete():
        parent, keep = Unit.objects.filter(fond=fond).order_by('position')[:2]
        child = Unit.objects.create(title='Figlia', fond=fond, parent=parent)
        outside = Unit.objects.create(title='Fuori', fond=Fond.objects.create(name='Altro complesso'))
        assert 'comprese: 2' in post('fond_units_delete', unit=[parent.pk, outside.pk, 'x'])
        assert not Unit.objects.filter(pk__in=[parent.pk, child.pk]).exists()
        assert Unit.objects.filter(pk__in=[keep.pk, outside.pk]).count() == 2
    test("Tabella: elimina le selezionate, solo di questo complesso", _delete)
