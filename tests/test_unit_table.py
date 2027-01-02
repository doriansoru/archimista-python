"""Test: tabella delle unità — celle, colonne, aggiunta in blocco, numeri provvisori, eliminazione."""
import re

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

    def _room():
        room = reverse('archive:fond_make_room', args=[fond.pk])

        def preview(**data):
            return client.get(room, data).content.decode()

        def at(number):
            return Unit.objects.get(fond=fond, tmp_reference_number=number).pk

        def apply(**data):
            token = re.search(r'name="token" value="(\w+)"', preview(**data))
            assert token, data
            return post('fond_make_room', token=token[1], **data)
        assert numbers() == [119, 120, 121, 122, 123, None]
        elsewhere = Unit.objects.create(title='Altrove', fond=serie, tmp_reference_number=121)
        for u in Unit.objects.filter(fond=fond, tmp_reference_number__isnull=False):
            Unit.objects.filter(pk=u.pk).update(tmp_reference_string=f'F_0{u.tmp_reference_number}', reference_number='fuori serie')
        last = Unit.objects.get(fond=fond, tmp_reference_number=123)
        texts = lambda: list(Unit.objects.filter(fond=fond, tmp_reference_number__isnull=False).order_by('position').values_list('tmp_reference_string', flat=True))

        assert 'id="room-preview"' not in client.get(room).content.decode()
        page = preview(action='move', unit=last.pk, after=at(120))
        assert '3 unità cambiano numero' in page and 'in 3 unità finiscono' in page and 'F_0122</strong>' not in page
        assert numbers() == [119, 120, 121, 122, 123, None], "l'anteprima non cambia niente"
        # la 123 va al posto 121, le segnature restano
        assert 'spostata al numero 121' in apply(action='move', unit=last.pk, after=at(120))
        assert numbers() == [119, 120, 121, 122, 123, None] and Unit.objects.filter(fond=fond).order_by('position')[2].pk == last.pk
        assert texts() == ['F_0119', 'F_0120', 'F_0123', 'F_0121', 'F_0122']
        # e ritorno, in avanti
        apply(action='move', unit=last.pk, after=at(123))
        assert texts() == ['F_0119', 'F_0120', 'F_0121', 'F_0122', 'F_0123']
        # con le segnature: seguono il posto; quelle che non finiscono col numero restano
        assert 'F_0122</strong>' in preview(action='move', unit=last.pk, after=at(120), codes='1')
        apply(action='move', unit=last.pk, after=at(120), codes='1')
        last.refresh_from_db()
        assert texts() == ['F_0119', 'F_0120', 'F_0121', 'F_0122', 'F_0123']
        assert (last.tmp_reference_string, last.reference_number, last.updated_by) == ('F_0121', 'fuori serie', admin_user.pk)
        # posto vuoto: si apre e si chiude; in tabella si torna alla tabella
        page = apply(action='open', after=at(120), table='1')
        assert 'id="units-table"' in page and 'id="posto-121"' in page
        assert 'id="posto-' not in client.get(url + '?subtree=1').content.decode()
        assert numbers() == [119, 120, 122, 123, 124, None]
        assert 'già libero' in preview(action='open', after=at(120))
        apply(action='close', number=121)
        assert numbers() == [119, 120, 121, 122, 123, None]
        assert '1 – prima di 119' in client.get(room).content.decode()
        # nel posto lasciato vuoto si sposta solo quella; senza numero, all'inizio: le altre avanzano
        apply(action='open', after=at(120))
        assert '<option value="121">121 – dopo 120' in client.get(room).content.decode()
        assert '1 unità cambia numero' in preview(action='move', unit=at(124), after=at(120))
        apply(action='move', unit=at(124), after=at(120))
        assert numbers() == [119, 120, 121, 122, 123, None]
        apply(action='move', unit=last.pk, after=at(120))
        blank = Unit.objects.get(fond=fond, tmp_reference_number=None)
        apply(action='move', unit=blank.pk, after='start')
        assert numbers() == [119, 120, 121, 122, 123, 124]
        Unit.objects.filter(pk=blank.pk).update(tmp_reference_number=None)
        apply(action='close', number=119)
        post('fond_reorder_units', criterion='tmp_reference_number', direction='asc')
        assert numbers() == [119, 120, 121, 122, 123, None]
        for wrong in ({'action': 'move', 'after': at(119)}, {'action': 'move', 'unit': elsewhere.pk, 'after': at(119)}, {'action': 'x', 'number': 1},
                      {'action': 'move', 'unit': last.pk, 'after': at(120)}, {'action': 'move', 'unit': last.pk, 'after': last.pk},
                      {'action': 'open', 'after': ''}, {'action': 'open', 'after': elsewhere.pk}, {'action': 'open', 'after': blank.pk},
                      {'action': 'open', 'after': at(123)}, {'action': 'close', 'number': ''}, {'action': 'close', 'number': -1},
                      {'action': 'close', 'number': 120}, {'action': 'close', 'number': 500}):
            page = preview(**wrong)
            assert 'alert-danger' in page and 'id="room-preview"' not in page, wrong
            assert 'alert-danger' in post('fond_make_room', **wrong), wrong
        assert 'ricontrolla' in post('fond_make_room', action='open', after=at(119), token='vecchia')
        elsewhere.refresh_from_db()
        assert numbers() == [119, 120, 121, 122, 123, None] and elsewhere.tmp_reference_number == 121
    test("Fai posto: sposta, apre e chiude un posto, con anteprima", _room)

    def _codes():
        from archimista_python.archive.make_room import Plan
        other = Fond.objects.create(name='Zeri')
        for n in (98, 99, 100):
            Unit.objects.create(title=str(n), fond=other, tmp_reference_number=n, tmp_reference_string=f'A_{n:03}',
                                reference_number=f'b. {n}', folder_number=5 if n == 98 else None)

        def new(**kwargs):
            return [tuple(v.values()) for _, v in Plan(other, codes=True, **kwargs).changes]
        assert new(action='open', number=98) == [(99, 'A_099'), (100, 'A_100', 'b. 100'), (101, 'A_101', 'b. 101')]
        assert new(action='close', number=97) == [(97, 'A_097'), (98, 'A_098', 'b. 98'), (99, 'A_099', 'b. 99')]
        single = Fond.objects.create(name='In fila')
        Unit.objects.create(title='Unica', fond=single, tmp_reference_number=1)
        assert 'Non ci sono posti vuoti' in client.get(reverse('archive:fond_make_room', args=[single.pk])).content.decode()
        # dal posto vuoto: numero già scritto, e l'unità finisce lì
        Unit.objects.create(title='Terza', fond=single, tmp_reference_number=3)
        page = client.get(reverse('archive:fond_detail', args=[single.pk])).content.decode()
        create = f"{reverse('archive:unit_create')}?fond={single.pk}&amp;place=2"
        assert page.count('id="posto-') == 1 and page.index('Unica') < page.index('id="posto-2"') < page.index('Terza') and create in page
        create = create.replace('&amp;', '&')
        page = client.get(create).content.decode()
        assert re.search(r'name="tmp_reference_number"[^>]*value="2"|value="2"[^>]*name="tmp_reference_number"', page)
        resp = client.post(create, {'fond': single.pk, 'title': 'Seconda', 'tmp_reference_number': 2})
        new_unit = Unit.objects.get(fond=single, title='Seconda')
        assert resp.status_code == 302 and resp.url == reverse('archive:unit_update', args=[new_unit.pk])
        assert list(Unit.objects.filter(fond=single).order_by('position').values_list('title', flat=True)) == ['Unica', 'Seconda', 'Terza']
        assert 'id="posto-' not in client.get(reverse('archive:fond_detail', args=[single.pk])).content.decode()
    test("Fai posto: zeri davanti e segnature da busta e fascicolo", _codes)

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
