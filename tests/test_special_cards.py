"""Test: schede speciali delle unità (SC2, fascicolo personale, edilizia) nella maschera e nel dettaglio."""
from datetime import date

from django.db import models as dj
from django.urls import reverse

from tests import test, section, client
from tests.test_iccd_sources import form_data, post, values


def run():
    section("Schede speciali: SC2, fascicolo personale, edilizia")
    from archimista_python.archive import models as m

    ROWS = [m.Sc2TextualElement, m.Sc2VisualElement, m.Sc2Author, m.Sc2Commission, m.Sc2Technique, m.Sc2Scale,
            m.FscCode, m.FscOrganization, m.FscNationality, m.FscOpen, m.FscClose,
            m.FeIdentification, m.FeContext, m.FeOpera, m.FeDesigner, m.FeCadastral, m.FeLandParcel,
            m.FeFractLandParcel, m.FeFractEdilParcel]
    NESTED = [(m.Sc2AttributionReason, 'sc2_author'), (m.Sc2CommissionName, 'sc2_commission')]
    SKIP = ('id', 'unit', 'sc2_author', 'sc2_commission', 'db_source', 'legacy_id', 'created_at', 'updated_at')

    def make_unit(title, **kwargs):
        fond = m.Fond.objects.create(name='Fondo schede speciali', created_by=1, updated_by=1)
        return m.Unit.objects.create(title=title, fond=fond, created_by=1, updated_by=1, **kwargs)

    def make(model, n, **parent):
        data = {}
        for i, f in enumerate(model._meta.concrete_fields):
            if f.name in SKIP:
                continue
            if isinstance(f, dj.IntegerField):
                data[f.name] = n * 1000 + i
            elif isinstance(f, dj.DateField):
                data[f.name] = date(1950 + n, 3, i + 1)
            elif isinstance(f, dj.BooleanField):
                data[f.name] = True
            else:
                data[f.name] = f'{f.name} {n}'
        return model.objects.create(**parent, **data)

    def full_unit(title, **kwargs):
        unit = make_unit(title, **kwargs)
        for model in ROWS:
            for n in (1, 2):
                row = make(model, n, unit=unit)
                for child, parent in NESTED:
                    if model is child._meta.get_field(parent).related_model:
                        make(child, n, **{parent: row})
                        make(child, n + 5, **{parent: row})
        m.FscOpen.objects.create(unit=unit, open='1950-04-03')
        return unit

    def rows(unit):
        found = {model.__name__: [values(r) for r in model.objects.filter(unit=unit).order_by('pk')] for model in ROWS}
        for child, parent in NESTED:
            found[child.__name__] = [values(r) for r in
                                     child.objects.filter(**{f'{parent}__unit': unit}).order_by('pk')]
        return found

    def _test_unchanged():
        unit = full_unit('Schede invariate', sc2_tsk='F', file_type='fascicolo personale')
        card = m.Sc2.objects.create(unit=unit, card_type='SC3', sca='1:100', sgti='riga uno\nriga due', lrc='a\nb')
        before, before_card = rows(unit), values(card)
        url = reverse('archive:unit_update', args=[unit.pk])
        data = form_data(url)
        post(url, data)
        assert rows(unit) == before, [k for k in before if before[k] != rows(unit)[k]]
        card.refresh_from_db()
        got = {k: v.replace('\r\n', '\n') if isinstance(v, str) else v for k, v in values(card).items()}
        assert got == before_card, (before_card, got)
        # una richiesta senza questi gruppi non li svuota
        post(url, {k: v for k, v in data.items() if not k.startswith(('sc2_', 'fsc_', 'fe_', 'sgti'))})
        assert rows(unit) == before
    test("Schede speciali: salvare senza modifiche conserva tutto", _test_unchanged)

    def _test_edit():
        unit = make_unit('Schede nuove')
        url = reverse('archive:unit_update', args=[unit.pk])
        empty = form_data(url)
        post(url, empty)
        assert not any(rows(unit).values()) and not m.Sc2.objects.filter(unit=unit).exists(), 'righe o scheda vuote'

        new = {'sc2_authors-TOTAL_FORMS': '2', 'sc2_authors-0-autn': 'Rossi',
               'sc2_authors-0-sc2_attribution_reasons-0-autm': 'firma',
               'sc2_authors-1-autn': 'Bianchi', 'sc2_authors-1-sc2_attribution_reasons-TOTAL_FORMS': '2',
               'sc2_authors-1-sc2_attribution_reasons-INITIAL_FORMS': '0',
               'sc2_authors-1-sc2_attribution_reasons-0-autm': 'stile',
               'sc2_authors-1-sc2_attribution_reasons-1-autm': 'documento',
               # committenza con il solo nome interno
               'sc2_commissions-0-sc2_commission_names-0-cmmn': 'Comune di Lucca',
               'fe_contexts-0-license_date': '1960-05-04', 'fe_contexts-0-protocol_number': '0',
               'fe_operas-0-is_present': 'on', 'fsc_opens-0-open': '1950-01-02',
               'sc2_tsk': 'DT', 'cmmr': 'C 7', 'file_type': 'fascicolo di edilizia'}
        post(url, {**empty, **new})
        reasons = {a.autn: [r.autm for r in a.sc2_attribution_reasons.order_by('pk')] for a in unit.sc2_authors.all()}
        assert reasons == {'Rossi': ['firma'], 'Bianchi': ['stile', 'documento']}, reasons
        assert unit.sc2_commissions.get().sc2_commission_names.get().cmmn == 'Comune di Lucca'
        context = unit.fe_contexts.get()
        assert (context.license_date, context.protocol_number) == (date(1960, 5, 4), 0)
        assert unit.fe_operas.get().is_present and unit.fsc_opens.get().open == '1950-01-02'
        card = m.Sc2.objects.get(unit=unit)
        assert (card.card_type, card.cmmr) == ('DT', 'C 7')

        # modificare una riga interna, svuotare una riga, togliere un autore con i suoi motivi
        data = form_data(url)
        assert data['fsc_opens-TOTAL_FORMS'] == ['1'], 'una riga vuota di troppo'
        post(url, {**data, 'sc2_authors-0-sc2_attribution_reasons-0-autm': 'timbro', 'sc2_authors-1-DELETE': 'on',
                   'fsc_opens-0-open': ''})
        assert m.Sc2AttributionReason.objects.get(sc2_author__unit=unit).autm == 'timbro'
        assert not unit.fsc_opens.exists()

        # tolto il tipo e svuotati i dati (come fa la maschera) la scheda sparisce
        post(url, {**form_data(url), 'sc2_tsk': '', 'cmmr': ''})
        assert not m.Sc2.objects.filter(unit=unit).exists()
    test("Schede speciali: aggiungere, modificare, togliere righe", _test_edit)

    def _test_clear():
        """Quello che invia la maschera quando si cambia tipo: tutte le righe segnate da eliminare."""
        unit = full_unit('Schede da svuotare', sc2_tsk='DT')
        m.Sc2.objects.create(unit=unit, card_type='DT', cmmr='C 7')
        unit.sc2_commissions.all().delete()  # resta la riga vuota della maschera
        url = reverse('archive:unit_update', args=[unit.pk])
        data = form_data(url)
        groups = [k.removesuffix('-TOTAL_FORMS') for k in data
                  if k.startswith(('sc2_', 'fsc_', 'fe_')) and k.endswith('-TOTAL_FORMS')]
        deleted = {f'{g}-{i}-DELETE': 'on' for g in groups for i in range(int(data[f'{g}-TOTAL_FORMS'][0]))}
        post(url, {**data, **deleted, 'sc2_tsk': '', 'cmmr': ''})
        assert not any(rows(unit).values()) and not m.Sc2.objects.filter(unit=unit).exists()
    test("Schede speciali: cambiando tipo le righe si eliminano", _test_clear)

    def _test_errors():
        unit = make_unit('Schede con errori')
        url = reverse('archive:unit_update', args=[unit.pk])
        data = form_data(url)
        for wrong in ({'fe_contexts-0-license_year': 'mille'}, {'fsc_codes-0-note': 'senza codice'},
                      {'sc2_authors-0-sc2_attribution_reasons-0-autm': 'x' * 300}, {'misa': '9' * 60}):
            response = client.post(url, {**data, **wrong, 'title': 'Titolo nuovo'})
            assert response.status_code == 200, wrong
            page = response.content.decode()
            assert next(iter(wrong.values())) in page and 'errorlist' in page, wrong
        assert not any(rows(unit).values())
        assert m.Unit.objects.get(pk=unit.pk).title == 'Schede con errori'
    test("Schede speciali: un errore si vede e non si perde nulla", _test_errors)

    def _test_detail():
        unit = full_unit('Schede in dettaglio')
        page = client.get(reverse('archive:unit_detail', args=[unit.pk])).content.decode()
        for name, found in rows(unit).items():
            for row in found:
                for key, value in row.items():
                    if key in SKIP or value is None or value is True:
                        continue
                    text = value.strftime('%d/%m/%Y') if isinstance(value, date) else str(value)
                    assert (text if text != '1950-04-03' else '03/04/1950') in page, (name, key, value)
    test("Schede speciali: il dettaglio mostra ogni dato", _test_detail)

    def _test_types():
        unit = make_unit('Valori fuori elenco', sc2_tsk='ALTRO', file_type='fascicolo raro',
                         physical_type='papiro', preservation='pessimo')
        editor = m.UnitEditor.objects.create(unit=unit, name='Ada', editing_type='tipo raro')
        opera = m.FeOpera.objects.create(unit=unit, building_name='Villa', status='demolito')
        photo = make_unit('Solo scheda')
        m.Sc2.objects.create(unit=photo, card_type='SC3')
        for obj in (unit, photo):
            url = reverse('archive:unit_update', args=[obj.pk])
            post(url, form_data(url))
            obj.refresh_from_db()
        assert (unit.sc2_tsk, unit.file_type, unit.physical_type, unit.preservation) == (
            'ALTRO', 'fascicolo raro', 'papiro', 'pessimo')
        editor.refresh_from_db()
        opera.refresh_from_db()
        assert (editor.editing_type, opera.status) == ('tipo raro', 'demolito')
        assert photo.sc2_tsk == 'F' and photo.sc2_card.card_type == 'SC3'
    test("Unità: i valori fuori elenco si conservano", _test_types)

    def _test_old_file_types():
        import importlib
        from django.apps import apps
        from archimista_python.archive.aef_exporter.compat import add_python_fields
        assert add_python_fields('unit', {'file_type': 'edilizia'})['file_type'] == 'fascicolo di edilizia'
        unit = make_unit('Tipo vecchio', file_type='personale')
        importlib.import_module('archimista_python.archive.migrations.0030_tipi_fascicolo_ruby').to_ruby(apps, None)
        unit.refresh_from_db()
        assert unit.file_type == 'fascicolo personale'
    test("Unità: tipi di fascicolo delle versioni precedenti", _test_old_file_types)
