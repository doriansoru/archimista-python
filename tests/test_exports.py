"""Test: export (PDF, RTF, AEF, CSV) e ricerca."""
from tests import test, section, client
from django.urls import reverse


def run():
    section("14. Export fond (PDF, RTF, AEF)")

    def _test_fond_export_pdf():
        from archimista_python.archive.models import Fond
        fond = Fond.objects.filter(name='Fondo Test Modificato').first()
        if fond:
            resp = client.get(reverse('archive:fond_export_pdf', args=[fond.pk]))
            assert resp.status_code == 200
            assert resp['Content-Type'] == 'application/pdf'
    test("Fond: export PDF", _test_fond_export_pdf)

    def _test_fond_export_rtf():
        from archimista_python.archive.models import Fond
        fond = Fond.objects.filter(name='Fondo Test Modificato').first()
        if fond:
            resp = client.get(reverse('archive:fond_export_rtf', args=[fond.pk]))
            assert resp.status_code == 200
    test("Fond: export RTF", _test_fond_export_rtf)

    def _test_fond_export_aef():
        from archimista_python.archive.models import Fond
        fond = Fond.objects.filter(name='Fondo Test Modificato').first()
        if fond:
            resp = client.get(reverse('archive:fond_export_aef', args=[fond.pk]))
            assert resp.status_code == 200
    test("Fond: export AEF", _test_fond_export_aef)

    section("15. Export AEF batch")

    def _test_export_aef_form():
        resp = client.get(reverse('archive:export_aef'))
        assert resp.status_code == 200
    test("Export AEF: form", _test_export_aef_form)

    def _test_export_units_aef():
        resp = client.post(reverse('archive:export_units_aef'), {}, follow=True)
        assert resp.status_code == 200
    test("Export: batch units AEF (POST)", _test_export_units_aef)

    def _test_export_csv():
        resp = client.get(reverse('archive:export_units_csv'))
        assert resp.status_code == 200
    test("Export CSV: form", _test_export_csv)

    section("16. Ricerca")

    def _test_advanced_search():
        resp = client.get(reverse('archive:advanced_search'))
        assert resp.status_code == 200
    test("Ricerca avanzata", _test_advanced_search)

    def _test_global_search():
        resp = client.get(reverse('archive:search') + '?q=Test')
        assert resp.status_code == 200
    test("Ricerca globale", _test_global_search)

    section("16b. Pagina di export: il formato richiesto è quello prodotto")

    def _test_export_formats():
        import io
        import json
        import zipfile
        from django.core.files.base import ContentFile
        from archimista_python.archive.models import (
            Creator, CreatorName, Custodian, CustodianName, DigitalObject, Fond, Project,
            RelCreatorFond, RelCustodianFond, RelProjectFond, Source, Unit)
        fond = Fond.objects.create(name='Fondo formati')
        unit = Unit.objects.create(title='Unità formati', fond=fond)
        dobj = DigitalObject(attachable=unit)
        dobj.asset.save('formati.jpg', ContentFile(b'jpg'))
        creator = Creator.objects.create(creator_type='P')
        CreatorName.objects.create(creator=creator, first_name='Ada', last_name='Neri', preferred=True)
        RelCreatorFond.objects.create(creator=creator, fond=fond)
        custodian = Custodian.objects.create()
        CustodianName.objects.create(custodian=custodian, name='Archivio formati', preferred=True)
        RelCustodianFond.objects.create(custodian=custodian, fond=fond)
        project = Project.objects.create(name='Progetto formati')
        RelProjectFond.objects.create(project=project, fond=fond)
        source = Source.objects.create(title='Fonte formati', source_type_code=1)
        targets = {'fond': fond, 'creator': creator, 'custodian': custodian,
                   'project': project, 'source': source}

        def export(kind, *options):
            data = {'export_type': kind, f'{kind}_id': targets[kind].pk, **{o: 'on' for o in options}}
            resp = client.post(reverse('archive:export_aef'), data)
            assert 'attachment' in resp.headers.get('Content-Disposition', ''), (kind, options)
            z = zipfile.ZipFile(io.BytesIO(resp.content))
            return resp['Content-Disposition'], z.namelist(), z

        def models(z):
            return {k for line in z.read('data.json').decode().splitlines() if line.strip()
                    for k in json.loads(line)}

        for kind in targets:
            name, files, z = export(kind)
            assert name.endswith('.aef"') and {'data.json', 'metadata.json'} <= set(files), (kind, name, files)
            assert not any('digital_objects/' in f for f in files), files
        assert 'creator' not in models(export('fond')[2])
        name, files, z = export('fond', 'include_entities', 'include_digital_objects')
        assert name.endswith('.aef"') and {'fond', 'unit', 'creator', 'custodian'} <= models(z)
        assert any(f.endswith(f'{dobj.access_token}/original.jpg') for f in files), files
        for option in ('inc_san', 'inc_ead'):
            name, files, z = export('fond', option)
            assert name.endswith('.zip"') and 'data.json' not in files, (option, name, files)
        assert export('fond', 'inc_san')[1] != export('fond', 'inc_ead')[1]
        dobj.asset.delete()
    test("Export: AEF, SAN e ICAR-IMPORT secondo le opzioni scelte", _test_export_formats)
