"""Test: quello che è venuto fuori schedando un archivio da zero nel browser."""
import os
from datetime import datetime, timezone as tz

from django.core.files.uploadedfile import SimpleUploadedFile

from tests import test, section, client
from tests.test_resave import browser_data

GIF = b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'


def run():
    section("17l. Giro completo di chi scheda")
    from archimista_python.archive import models as m
    fond = m.Fond.objects.create(name='Comune di Agliè')

    def _required():
        """Una scheda senza i dati obbligatori non si salva, e la pagina dice che cosa manca."""
        for url, model, labels in (
                ('/fonds/new/', m.Fond, ['Denominazione']), ('/units/new/', m.Unit, ['Complesso', 'Titolo']),
                ('/creators/new/', m.Creator, ['Tipologia', 'Denominazione']), ('/custodians/new/', m.Custodian, ['Denominazione']),
                ('/sources/new/', m.Source, ['Sigla', 'Titolo']), ('/projects/new/', m.Project, ['Denominazione']),
                ('/editors/new/', m.Editor, ['Nome', 'Cognome']), ('/anagraphics/new/', m.Anagraphic, ['Nome']),
                (f'/fonds/{fond.pk}/digital-objects/new/', m.DigitalObject, ['File'])):
            before = model.objects.count()
            resp = client.post(url, browser_data(url))
            page = resp.content.decode()
            assert resp.status_code == 200 and model.objects.count() == before, url
            assert 'La scheda non è stata salvata' in page, url
            for label in labels:
                assert f'<li>{label}: ' in page, (url, label)
    test("Campi obbligatori come in Ruby, con il motivo", _required)

    def _unit_from_fond():
        page = client.get(f'/fonds/{fond.pk}/').content.decode()
        url = f'/units/new/?fond={fond.pk}'
        assert url in page
        data = {**browser_data(url), 'title': 'Registro'}
        assert data['fond'] in (str(fond.pk), [str(fond.pk)]), data['fond']
        assert client.post('/units/new/', data).status_code == 302
        assert m.Unit.objects.get(title='Registro').fond_id == fond.pk
    test("'Aggiungi unità' tiene il complesso", _unit_from_fond)

    def _files():
        """Il file nuovo sostituisce il vecchio, e con l'oggetto digitale si cancella tutto."""
        url = f'/fonds/{fond.pk}/digital-objects/new/'
        client.post(url, {'title': 'Carta', 'published': 'on', 'asset_file': SimpleUploadedFile('prima.gif', GIF, 'image/gif')})
        obj = m.DigitalObject.objects.get(title='Carta')
        first = obj.asset.path
        edit = f'/fonds/{fond.pk}/digital-objects/{obj.pk}/edit/'
        client.post(edit, {'title': 'Carta', 'published': 'on'})
        obj.refresh_from_db()
        assert obj.asset.path == first and os.path.exists(first)
        client.post(edit, {'title': 'Carta', 'asset_file': SimpleUploadedFile('dopo.gif', GIF + b' ', 'image/gif')})
        obj.refresh_from_db()
        second = obj.asset.path
        assert obj.asset_file_name.startswith('dopo') and obj.asset_file_size == len(GIF) + 1
        assert os.path.exists(second) and not os.path.exists(first)
        thumb = os.path.join(os.path.dirname(first).split('digital_objects')[0], 'thumbnails', f'{obj.access_token}_thumb.jpg')
        assert os.path.exists(thumb)
        client.post(f'/fonds/{fond.pk}/digital-objects/{obj.pk}/delete/')
        assert not m.DigitalObject.objects.filter(pk=obj.pk).exists()
        assert not os.path.exists(second) and not os.path.exists(thumb)
    test("File degli allegati: sostituzione ed eliminazione", _files)

    def _italian():
        """Messaggi in italiano, ma le date nei campi restano nel formato che il browser capisce."""
        from archimista_python.archive.forms import AnagraphicForm
        person = m.Anagraphic.objects.create(name='Anna', start_date='1861-03-17')
        form = AnagraphicForm(instance=person)
        assert 'value="1861-03-17"' in str(form['start_date']), str(form['start_date'])
        assert str(person) == 'Anna'
        page = client.get(f'/fonds/{fond.pk}/edit/').content.decode()
        assert 'Select an option' not in page and 'Select an option' not in client.get('/custodians/new/').content.decode()
    test("Italiano senza perdere le date", _italian)

    def _local_time():
        from archimista_python.archive.aef_exporter.xml_common import timestamp
        assert timestamp(datetime(2026, 7, 1, 10, 0, tzinfo=tz.utc)) == '2026-07-01T12:00:00'
        assert timestamp(datetime(2026, 7, 1, 10, 0)) == '2026-07-01T10:00:00'
    test("Ore italiane", _local_time)

    def _details():
        kind, _ = m.SourceType.objects.get_or_create(code=1, defaults={'source_type': 'bibliografia'})
        source = m.Source.objects.create(title='Storia', short_title='S', source_type_code=kind.code)
        name = kind.source_type[0].upper() + kind.source_type[1:]
        assert name in client.get(f'/sources/{source.pk}/').content.decode()
        assert f'[{name}]' in client.get('/sources/').content.decode()
        creator = m.Creator.objects.create(creator_type='C')
        m.CreatorName.objects.create(creator=creator, name='Nome autorizzato', preferred=True, qualifier='A')
        m.CreatorName.objects.create(creator=creator, name='Altro nome', qualifier='O')
        page = client.get(f'/creators/{creator.pk}/').content.decode().split('>Denominazioni alternative<')[1].split('</ul>')[0]
        assert 'Altro nome' in page and 'Nome autorizzato' not in page, page
    test("Tipologia della fonte e altri nomi del produttore", _details)
