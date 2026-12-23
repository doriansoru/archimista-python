"""Test: registro degli import, possibili doppioni e annullamento."""
import os

from django.apps import apps
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from tests import test, section, client
from tests.test_aef_full import make_aef, picture

# Voci di riferimento che un import può aggiungere e che restano
KEPT = {'Group', 'Editor', 'Lang', 'Place', 'CreatorCorporateType', 'CustodianType', 'Import'}


def snapshot():
    rows = {m.__name__: set(m._base_manager.values_list('pk', flat=True))
            for m in apps.get_app_config('archive').get_models() if m.__name__ not in KEPT}
    files = {os.path.join(d, f) for d, _, names in os.walk(settings.MEDIA_ROOT) for f in names}
    return rows, files


def run():
    section("16f. Annullare un import")
    from archimista_python.archive import models as m
    from archimista_python.archive.aef_exporter import AEFExporter
    from tests.test_xml_export import Filler, full_archive

    def send(content, name='archivio.aef'):
        resp = client.post(reverse('archive:import_aef'), {'aef_file': SimpleUploadedFile(name, content)}, follow=True)
        assert 'Importazione completata' in resp.content.decode(), resp.content.decode()[:3000]
        return m.Import.objects.latest('pk'), resp.content.decode()

    def undo_page(log):
        return client.get(reverse('archive:import_undo', args=[log.pk])).content.decode()

    def undo(log):
        resp = client.post(reverse('archive:import_undo', args=[log.pk]), follow=True)
        assert 'annullato' in resp.content.decode()
        assert not m.Import.objects.filter(pk=log.pk).exists()

    def full():
        """Archivio completo esportato e reimportato."""
        top = full_archive(Filler())['top']
        resp = client.post(reverse('archive:export_aef'), {
            'export_type': 'fond', 'fond_id': top.pk, 'include_entities': 'on', 'include_digital_objects': 'on'})
        return b''.join(resp.streaming_content) if resp.streaming else resp.content

    def _full_undo():
        content = full()
        before = snapshot()
        log, page = send(content)
        assert log.records['fond'] and log.records['unit'] and log.records['creator']
        assert snapshot()[0] != before[0]
        assert 'Possibili doppioni' in page
        assert 'dopo l\'import hai lavorato' not in undo_page(log).replace('&#x27;', "'")
        undo(log)
        after = snapshot()
        wrong = {k: after[0][k] ^ v for k, v in before[0].items() if after[0][k] != v}
        assert not wrong, wrong
        assert after[1] == before[1], after[1] ^ before[1]
    test("Archivio completo: annullando tutto torna come prima", _full_undo)

    data = [{'fond': {'legacy_id': 1, 'name': 'Fondo annullo'}},
            {'unit': {'legacy_id': 2, 'title': 'Unità annullo', 'legacy_parent_fond_id': 1, 'legacy_root_fond_id': 1}},
            {'creator': {'legacy_id': 3, 'creator_type': 'P'}},
            {'creator_name': {'legacy_id': 3, 'creator_id': 3, 'name': 'Mario  ROSSI', 'preferred': True, 'qualifier': 'A'}},
            {'digital_object': {'legacy_id': 2, 'attachable_type': 'Unit', 'access_token': 'annullo1',
                                'asset_file_name': 'a.jpg', 'asset_content_type': 'image/jpeg', 'title': 'Foto'}}]

    def _files():
        content = make_aef(data, {'public/digital_objects/annullo1/original.jpg': picture()})
        before = snapshot()
        log, _ = send(content)
        assert snapshot()[1] - before[1], 'nessun file estratto'
        undo(log)
        assert snapshot() == before
    test("Oggetti digitali: file e miniature spariscono", _files)

    def _warnings():
        log, page = send(make_aef(data))
        fond, unit = m.Fond.objects.get(name='Fondo annullo'), m.Unit.objects.get(title='Unità annullo')
        assert 'Fondo annullo' in page and not log.importable != fond
        mine = m.Unit.objects.create(title='Unità mia', fond=fond, root_fond=fond)
        unit.title = 'Unità ritoccata'
        unit.save()
        m.UnitUrl.objects.create(unit=unit, url='https://example.org')
        page = undo_page(log)
        for text in ('Unità mia', 'Unità ritoccata', 'aggiunti o modificati: 1'):
            assert text in page, text
        assert m.Unit.objects.filter(pk=mine.pk).exists(), 'la pagina di conferma non cancella'
        undo(log)
        assert not m.Fond.objects.filter(pk=fond.pk).exists()
    test("Avviso con schede aggiunte e modificate dopo l'import", _warnings)

    def _duplicates():
        person = m.Creator.objects.create(creator_type='P')
        m.CreatorName.objects.create(creator=person, name='Mario Rossi', preferred=True, qualifier='A')
        m.Fond.objects.create(name='Fondo annullo', trashed=True)
        log, page = send(make_aef(data))
        part = page.split('Possibili doppioni (')[1]
        assert part.startswith('1)') and f'href="/creators/{person.pk}/"' in part
        undo(log)
        assert m.Creator.objects.filter(pk=person.pk).exists()
    test("Possibili doppioni: per nome, senza il cestino", _duplicates)

    def _failed():
        before, logs = snapshot(), m.Import.objects.count()
        client.post(reverse('archive:import_aef'), {
            'aef_file': SimpleUploadedFile('x.aef', make_aef(data) [:-30])})
        assert snapshot() == before and m.Import.objects.count() == logs
    test("Import non riuscito: niente nel registro", _failed)

    def _reader():
        from django.contrib.auth.models import User
        log, _ = send(make_aef(data))
        reader = Client()
        reader.force_login(User.objects.create_user('lettore_annullo', password='x'))
        for method in (reader.get, reader.post):
            assert method(reverse('archive:import_undo', args=[log.pk])).status_code in (302, 403)
        assert m.Import.objects.filter(pk=log.pk).exists()
        undo(log)
    test("Chi può solo leggere non annulla", _reader)
