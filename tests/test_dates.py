"""Test: estremi cronologici — regole di Ruby, e salvare senza modifiche non cambia nulla."""
from datetime import date

from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from lxml import html

from tests import test, section, client
from tests.test_iccd_sources import form_data, post

BASE = {'format': 'Y', 'spec': 'idem', 'valid': 'C', 'year': '', 'month': '', 'day': '', 'century': '', 'interval': ''}


def browser_data(url, prefix):
    """Come form_data, ma senza i campi che la pagina disattiva (formato non scelto, estremi uguali)."""
    data = form_data(url)
    page = html.fromstring(client.get(url).content.decode())
    checked = {i.get('name'): i.get('value') or 'on' for i in page.xpath('//input[@type="radio" or @type="checkbox"][@checked]')
               if prefix in i.get('name', '')}
    data.update(checked)
    for side in ('start', 'end'):
        fmt = checked.get(f'{prefix}-0-{side}_date_format')
        off = side == 'end' and f'{prefix}-0-equal_bounds' in checked
        for key in [k for k in data if k.startswith(f'{prefix}-0-{side}_')]:
            name = key.split(f'-{side}_')[1]
            dates, century = name in ('date_from_year', 'date_from_month', 'date_from_day', 'date_spec'), name.startswith('century')
            if off or dates and fmt != 'Y' or century and fmt != 'C' or name == 'date_valid' and fmt not in ('Y', 'C'):
                del data[key]
            elif isinstance(data[key], list):
                data[key] = data[key][-1]
    return data


def run():
    section("Estremi cronologici")
    from archimista_python.archive import archidate, models as m

    def _test_compute():
        d = date
        for side, values, expected in (
            ('start', {'year': '1850'}, ('Y', d(1850, 1, 1), d(1850, 12, 31), '1850')),
            ('start', {'year': '1848', 'month': '2'}, ('YM', d(1848, 2, 1), d(1848, 2, 29), '1848 febbraio')),
            ('end', {'year': '1899', 'month': '3', 'day': '5'}, ('YMD', d(1899, 3, 5), d(1899, 3, 5), '1899 marzo 5')),
            ('start', {'year': '1850', 'spec': 'post'}, ('Y', d(1850, 12, 31), d(1850, 12, 31), 'post 1850')),
            ('end', {'year': '1850', 'spec': 'ante'}, ('Y', d(1850, 1, 1), d(1850, 1, 1), 'ante 1850')),
            ('end', {'year': '1850', 'spec': 'circa', 'valid': 'UQ'}, ('Y', d(1850, 1, 1), d(1850, 12, 31), '[circa 1850 ?]')),
            ('start', {'format': 'C', 'century': '19'}, ('C', d(1801, 1, 1), d(1900, 12, 31), 'sec. XIX')),
            ('end', {'format': 'C', 'century': '16', 'interval': 'second_half', 'valid': 'Q'},
             ('C', d(1551, 1, 1), d(1600, 12, 31), '[seconda metà sec. XVI]')),
            ('end', {'format': 'O'}, ('O', d(9999, 12, 31), d(9999, 12, 31), '')),
            ('end', {'format': 'U'}, ('U', None, None, '?')),
        ):
            got = archidate.compute(side, {**BASE, **values})
            assert tuple(got[k] for k in ('format', 'from', 'to', 'display')) == expected, (values, got)
        for values in ({'year': ''}, {'year': 'abc'}, {'year': '0'}, {'year': '1850', 'day': '3'}, {'year': '9000'},
                       {'year': '1850', 'month': '2', 'day': '30'}, {'format': 'C'}):
            try:
                archidate.compute('start', {**BASE, **values})
            except archidate.DateError:
                continue
            raise AssertionError(f'accettata: {values}')
    test("Calcolo: anno, mese, giorno, secoli, ante, post, aperta, sconosciuta", _test_compute)

    def owner(kind):
        if kind == 'creator':
            obj = m.Creator.objects.create(creator_type='P', created_by=1, updated_by=1)
            m.CreatorName.objects.create(creator=obj, name='Neri, Ada', first_name='Ada', last_name='Neri',
                                         qualifier='A', preferred=True)
            return obj
        fond = m.Fond.objects.create(name='Fondo date', created_by=1, updated_by=1)
        return fond if kind == 'fond' else m.Unit.objects.create(title='Unità date', fond=fond, created_by=1, updated_by=1)

    def make(kind, start=None, end=None, **extra):
        obj = owner(kind)
        values = {}
        for side, bound in (('start', start), ('end', end)):
            if bound:
                values.update({f'{side}_date_{k}': v for k, v in archidate.compute(side, {**BASE, **bound}).items()})
        event = m.Event(content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk, preferred=True,
                        event_type='Creazione', **{**values, **extra})
        event.order_date = extra.get('order_date') or archidate.order_date(event)
        event.save()
        return obj, event, reverse(f'archive:{kind}_update', args=[obj.pk])

    def events(obj):
        return m.Event.objects.filter(content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk)

    def row(event):
        event = m.Event.objects.get(pk=event.pk)
        return {f.name: getattr(event, f.attname) for f in event._meta.concrete_fields if f.name != 'updated_at'}

    day, year, century = {'year': '1899', 'month': '3', 'day': '5'}, {'year': '1850'}, {'format': 'C', 'century': '15'}
    CASES = {
        'anno-giorno': ({'start': year, 'end': day}, {}),
        'uguali': ({'start': year, 'end': year}, {'start_date_place': 'Pisa', 'end_date_place': 'Pisa'}),
        'post-ante': ({'start': {**year, 'spec': 'post'}, 'end': {**day, 'spec': 'ante', 'valid': 'Q'}}, {'note': 'nota'}),
        'secoli': ({'start': {**century, 'interval': 'end'}, 'end': {'format': 'C', 'century': '17'}}, {}),
        'aperta': ({'start': year, 'end': {'format': 'O'}}, {'start_date_place': 'Pisa', 'end_date_place': 'Lucca'}),
        'sconosciuta': ({'start': year, 'end': {'format': 'U'}}, {}),
        'solo testo': ({}, {'start_date_display': '1800', 'end_date_display': '1950', 'order_date': 'x'}),
        'vecchia maschera': ({}, {'start_date_format': 'Y', 'start_date_from': date(1850, 3, 5), 'start_date_to': date(1850, 3, 5),
                                  'start_date_display': '1850-03-05', 'end_date_from': date(1851, 4, 1),
                                  'end_date_to': date(1851, 4, 30), 'end_date_display': '1851-04-01', 'order_date': '1850-03-05'}),
        'fuori elenco': ({'start': year, 'end': day}, {'start_date_spec': 'ante', 'end_date_valid': 'zz', 'is_valid': False}),
        'senza fine': ({'start': year}, {}),
    }

    def _test_unchanged():
        for kind in ('fond', 'unit', 'creator'):
            for name, (bounds, extra) in CASES.items():
                obj, event, url = make(kind, **bounds, **extra)
                before = row(event)
                post(url, browser_data(url, f'{kind}_events'))
                assert row(event) == before, (kind, name, {k: (v, row(event)[k]) for k, v in before.items() if row(event)[k] != v})
                assert events(obj).count() == 1, (kind, name)
    test("Salvare senza modifiche non cambia le date (30 casi)", _test_unchanged)

    def _test_edit():
        for kind in ('fond', 'unit', 'creator'):
            obj, event, url = make(kind, start=year, end=day)
            before, key = row(event), f'{kind}_events-0-'
            post(url, {**browser_data(url, f'{kind}_events'), key + 'end_date_from_day': '7'})
            after = row(event)
            assert after['end_date_from'] == after['end_date_to'] == date(1899, 3, 7), after
            assert after['end_date_display'] == '1899 marzo 7' and after['end_date_format'] == 'YMD'
            assert all(after[k] == v for k, v in before.items() if not k.startswith('end_') and k != 'order_date')
            data = browser_data(url, f'{kind}_events')
            post(url, {**data, key + 'start_date_format': 'C', key + 'start_century': '18',
                       key + 'start_century_interval': 'first_half'})
            after = row(event)
            assert (after['start_date_from'], after['start_date_to']) == (date(1701, 1, 1), date(1750, 12, 31))
            assert after['start_date_display'] == 'prima metà sec. XVIII' and after['preferred']
            post(url, {**browser_data(url, f'{kind}_events'), key + 'equal_bounds': 'on'})
            after = row(event)
            assert after['end_date_display'] == after['start_date_display'] and after['end_date_format'] == 'C'
            post(url, {**browser_data(url, f'{kind}_events'), key + 'DELETE': 'on'})
            assert not events(obj).exists()
    test("Modificare un estremo lascia intatto l'altro; secoli, uguali, elimina", _test_edit)

    def _test_new():
        for kind in ('fond', 'unit', 'creator'):
            obj = owner(kind)
            url, key = reverse(f'archive:{kind}_update', args=[obj.pk]), f'{kind}_events-0-'
            post(url, browser_data(url, f'{kind}_events'))
            assert not events(obj).exists(), f'{kind}: creata una data vuota'
            data = browser_data(url, f'{kind}_events')
            data.pop(key + 'equal_bounds', None)
            post(url, {**data, key + 'start_date_from_year': '1700', key + 'end_date_format': 'O'})
            event = events(obj).get()
            assert event.preferred and event.is_valid and event.start_date_display == '1700'
            assert event.end_date_from == date(9999, 12, 31) and event.full_display_date == '1700 -', event.full_display_date
    test("Si può inserire una data in una scheda che non ne ha", _test_new)

    def _test_errors():
        obj, event, url = make('fond', start=year, end=day)
        before = row(event)
        data = browser_data(url, 'fond_events')
        for change, message in (({'start_date_from_year': '1900'}, 'deve precedere'),
                                ({'end_date_from_month': '2', 'end_date_from_day': '30'}, 'inesistente'),
                                ({'start_date_from_year': ''}, 'numero intero')):
            response = client.post(url, {**data, **{f'fond_events-0-{k}': v for k, v in change.items()}})
            assert response.status_code == 200 and message in html.fromstring(response.content.decode()).text_content(), change
            assert row(event) == before
    test("Date sbagliate: messaggio, e niente viene salvato", _test_errors)

    def _test_display():
        _, event, _ = make('unit', start=year, end=day, start_date_place='Pisa', end_date_place='Lucca')
        assert event.full_display_date == '1850 - 1899 marzo 5'
        assert event.full_display_date_with_place == 'Pisa, 1850 - Lucca, 1899 marzo 5'
        _, event, _ = make('unit', start=year, end=year)
        assert event.full_display_date == '1850'
        assert archidate.order_date(event) == '1850-01-01|1|1850-12-31|0|1850-12-31|1|0'
    test("Datazione completa con inizio e fine", _test_display)
