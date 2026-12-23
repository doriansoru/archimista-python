"""Test: import AEF con pacchetti manipolati, troppo grandi o danneggiati."""
import html
import io
import json
import logging
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings
from django.urls import reverse

from tests import test, section, admin_user


def _aef(records, files=None, raw=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        if raw is not None:
            z.writestr('data.json', raw)
        elif records is not None:
            z.writestr('data.json', '\n'.join(json.dumps(r) for r in records))
        for name, content in (files or {}).items():
            z.writestr(name, content)
    return buf.getvalue()


def _png():
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (20, 20), 'red').save(buf, 'PNG')
    return buf.getvalue()


def run():
    from archimista_python.archive.models import DigitalObject, Fond, Sc2, Unit

    section("Import AEF: sicurezza")
    admin_user.refresh_from_db()
    client = Client()
    client.force_login(admin_user)

    def post(content):
        resp = client.post(reverse('archive:import_aef'),
                           {'aef_file': SimpleUploadedFile('t.aef', content)}, follow=True)
        assert resp.status_code == 200, resp.status_code
        page = html.unescape(resp.content.decode())
        success = re.search(r'(Importazione completata.+)', page)
        error = re.search(r'<strong>Errore:</strong>\s*(.+)', page)
        return success and success.group(1), error and error.group(1)

    def ok(content):
        success, error = post(content)
        assert success, error

    def fails(content, text):
        n = Fond.objects.count()
        success, error = post(content)
        assert not success and text in error, (success, error)
        assert Fond.objects.count() == n, 'Dati salvati nonostante l\'errore'

    fond = {"fond": {"legacy_id": 1, "name": "F"}}

    def _limits():
        big = _aef([fond], {'public/x': b'0' * 5000})
        for name, value, text in (
                ('AEF_MAX_UPLOAD_SIZE', 100, 'dimensione massima'),
                ('AEF_MAX_UNCOMPRESSED_SIZE', 1000, 'contenuto del pacchetto'),
                ('AEF_MAX_DATA_JSON_SIZE', 10, 'data.json supera'),
                ('AEF_MAX_ENTRIES', 1, 'troppi file')):
            with override_settings(**{name: value}):
                fails(big, text)
    test("Import: limiti di dimensione e numero di file", _limits)

    def _malformed():
        fails(b'non sono uno zip', 'non è un pacchetto AEF valido')
        fails(_aef(None, {'altro.txt': 'x'}), 'manca data.json')
        good = json.dumps(fond)
        for bad in ('{rotto', '[1]', '{}', '{"fond": 3}', '\xff'):
            fails(_aef(None, raw=(good + '\n' + bad).encode('latin-1')), 'riga 2')
    test("Import: file danneggiati, messaggio chiaro e nessun dato salvato", _malformed)

    def _no_leak():
        logging.disable(logging.CRITICAL)
        try:
            # published non valido: errore interno
            fails(_aef([fond, {"fond": {"legacy_id": 2, "name": "G", "published": "forse"}}]),
                  'nessun dato è stato salvato')
            _, error = post(_aef([{"fond": {"legacy_id": 2, "name": "G", "published": "forse"}}]))
            assert 'archive_' not in error and 'NOT NULL' not in error and 'constraint' not in error, error
            resp = client.get('/api/tree/pippo/')
            assert resp.status_code == 400 and 'unpack' not in resp.json()['message'], resp.content
        finally:
            logging.disable(logging.NOTSET)
    test("Errori interni non mostrati all'utente", _no_leak)

    def _forbidden_fields():
        victim_unit = Unit.objects.create(title='Vittima')
        victim = Sc2.objects.create(unit=victim_unit, card_type='SC2')
        victim_fond = Fond.objects.create(name='Fondo vittima')
        ok(_aef([
            {"fond": {"legacy_id": 1, "name": "ImpCampi", "id": 999001, "pk": 999001, "created_by": 777,
                      "updated_by": 777, "ancestry": "5/6", "ancestry_depth": 2, "save": "x", "objects": "x",
                      "parent_id": victim_fond.pk, "fond_type_term_id": 98765432}},
            {"unit": {"legacy_id": 2, "legacy_parent_fond_id": 1, "title": "ImpUnita", "fond_id": victim_fond.pk}},
            {"sc2": {"legacy_id": 2, "pk": victim.pk, "id": victim.pk, "save": "x"}},
        ]))
        new = Fond.objects.get(name='ImpCampi')
        assert new.pk != 999001
        assert (new.created_by, new.updated_by) == (admin_user.pk, admin_user.pk)
        assert new.ancestry is None and new.parent_id is None and new.fond_type_term_id is None
        unit = Unit.objects.get(title='ImpUnita')
        assert unit.fond_id == new.pk
        victim.refresh_from_db()
        assert victim.unit_id == victim_unit.pk, 'Scheda SC2 di un\'altra unità sovrascritta'
        assert Sc2.objects.filter(unit=unit).count() == 1
    test("Import: chiavi, autori e collegamenti dal file ignorati", _forbidden_fields)

    def _lookup_kept():
        from archimista_python.archive.models import CreatorCorporateType, Creator
        # fuori dall'elenco di Ruby: voce aggiunta dall'utente, vale l'id
        ct = CreatorCorporateType.objects.create(pk=900, corporate_type='voce aggiunta')
        ok(_aef([{"creator": {"legacy_id": 1, "legacy_marker": 1, "creator_type": "C",
                              "creator_corporate_type_id": ct.pk}}]))
        assert Creator.objects.latest('pk').creator_corporate_type_id == ct.pk
    test("Import: tabelle di riferimento conservate", _lookup_kept)

    def _lang_place():
        from archimista_python.archive.models import Lang, Place
        n = Lang.objects.count(), Place.objects.count()
        ok(_aef([{"lang": {"legacy_id": 1}}, {"place": {"legacy_id": 1}}]))
        assert (Lang.objects.count(), Place.objects.count()) == (n[0] + 1, n[1] + 1)
    test("Import: record lang e place", _lang_place)

    tmp = tempfile.mkdtemp()
    media = Path(tmp)
    try:
        with override_settings(MEDIA_ROOT=media):
            def dobj_aef(extra=None, last=None, content=None, **fields):
                rec = {"legacy_id": 2, "title": "Dig", "access_token": "tok1", "asset_file_name": "a.png",
                       "asset_content_type": "image/png", **fields}
                recs = [fond, {"unit": {"legacy_id": 2, "legacy_parent_fond_id": 1, "title": "U"}},
                        {"digital_object": rec}] + ([last] if last else [])
                return _aef(recs, {'public/digital_objects/tok1/a.png': content or _png(), **(extra or {})})

            def _asset():
                ok(dobj_aef(asset='../../secret_key.txt'))
                d = DigitalObject.objects.latest('pk')
                assert d.asset.name == 'digital_objects/tok1/a.png', d.asset.name
                assert client.get(d.asset.url).status_code == 200
                assert client.get(d.get_medium_url()).status_code == 200
                ok(_aef([fond, {"unit": {"legacy_id": 2, "title": "U"}},
                         {"digital_object": {"legacy_id": 2, "title": "Dig", "asset": "../../secret_key.txt"}}]))
                assert not DigitalObject.objects.latest('pk').asset
            test("Import: il file allegato è solo quello del pacchetto", _asset)

            def _no_overwrite():
                before = (media / 'digital_objects/tok1/a.png').read_bytes()
                ok(dobj_aef(content=b'altro contenuto'))
                assert (media / 'digital_objects/tok1/a.png').read_bytes() == before
                d = DigitalObject.objects.latest('pk')
                assert d.access_token != 'tok1' and d.asset.read() == b'altro contenuto'
                d.asset.close()
            test("Import: file esistenti mai sovrascritti", _no_overwrite)

            def _cleanup():
                before = sorted(media.rglob('*'))
                fails(dobj_aef(last=[1]), 'riga 4')
                assert sorted(media.rglob('*')) == before, 'File orfani dopo un import fallito'
            test("Import: nessun file orfano se fallisce", _cleanup)

            def _traversal():
                fails(dobj_aef(asset_file_name='../../x.py'), 'Nome file non valido')
            test("Import: percorsi con ../ rifiutati", _traversal)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
