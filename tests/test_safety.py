"""Test: password dimenticata, dati di esempio, permessi dei file, formule nei CSV, import anomali."""
import builtins
import csv
import html
import io
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.test import Client, override_settings
from django.urls import reverse

from tests import test, section, client

ROOT = Path(__file__).resolve().parent.parent


def run():
    from archimista_python import password_reset
    from archimista_python.archive import demo_guard, models as m
    from archimista_python.archive.report_lists import csv_text
    from archimista_python.archive.textile import blocks, blocks_html
    from archimista_python.archive.xml_reader import tidy
    from archimista_python.file_permissions import protect_data

    section("Sicurezza: controllo finale")

    def dialog(*answers):
        """Esegue la finestra con queste risposte; una domanda in più vale come finestra chiusa."""
        out = io.StringIO()
        with mock.patch.object(builtins, 'input', side_effect=[*answers, EOFError]), redirect_stdout(out):
            return password_reset.run(), out.getvalue()

    def _password():
        User.objects.exclude(username='testadmin').filter(is_superuser=True).delete()
        user = User.objects.get(username='testadmin')
        fonds, units = m.Fond.objects.count(), m.Unit.objects.count()
        for answers in (['n'], [''], []):
            changed, _ = dialog(*answers)
            assert not changed and authenticate(username='testadmin', password='testpass123')
        changed, text = dialog('s')
        password = text.split('Nuova password:')[1].split()[0]
        assert changed and authenticate(username='testadmin', password=password), text
        assert not authenticate(username='testadmin', password='testpass123')
        user.refresh_from_db()
        assert user.archive_profile.must_change_password and user.is_superuser
        assert (m.Fond.objects.count(), m.Unit.objects.count()) == (fonds, units)
        # più amministratori: si sceglie, e un numero sbagliato non cambia nulla
        User.objects.create_superuser('admin', password='altra-9471')
        assert [u.username for u in password_reset.administrators()] == ['admin', 'testadmin']
        for wrong in ('0', '3', 'x', ''):
            assert not dialog(wrong, 's')[0]
        assert dialog('1', 's')[0] and not authenticate(username='admin', password='altra-9471')
        assert authenticate(username='testadmin', password=password)
        # i test seguenti usano ancora questo utente
        user.set_password('testpass123')
        user.save()
        m.UserProfile.objects.filter(user=user).update(must_change_password=False)
        client.force_login(user)
        page = Client().get(reverse('archive:login')).content.decode()
        assert 'Password dimenticata?' in page and 'seed_admin_user.py' in page
    test("Password dimenticata: cambia solo quella, dopo conferma", _password)

    def _credentials():
        import archimista_launcher
        with tempfile.TemporaryDirectory() as tmp:
            file, opened = Path(tmp) / 'admin_credentials.txt', []
            with mock.patch.object(archimista_launcher, 'CREDENTIALS', file), redirect_stdout(io.StringIO()), \
                    mock.patch.object(os, 'startfile', opened.append, create=True), override_settings(BASE_DIR=Path(tmp)):
                assert not archimista_launcher._show_credentials() and not opened
                file.write_text('Username: testadmin\nPassword: vecchia\n')
                assert archimista_launcher._show_credentials() and opened == [str(file)]
                user = User.objects.get(username='testadmin')
                with mock.patch.object(password_reset, 'administrators', lambda: [user]):
                    assert dialog('s')[0]
                assert not file.exists(), 'Il file mostra ancora la password vecchia'
        user.set_password('testpass123')
        user.save()
        m.UserProfile.objects.filter(user=user).update(must_change_password=False)
        client.force_login(user)
    test("Password iniziale: file aperto da solo, tolto quando non vale più", _credentials)

    def _demo():
        import archimista_launcher
        before = m.Fond.objects.count(), m.Unit.objects.count(), m.Custodian.objects.count()
        assert demo_guard.has_records() and before[0]
        for insert in (archimista_launcher._run_seed_demo, lambda: call_command('seed_db')):
            try:
                insert()
            except (demo_guard.ArchiveNotEmpty, CommandError):
                pass
            else:
                raise AssertionError('Dati di esempio inseriti in un archivio non vuoto')
        # seed.py è uno script: in un altro processo, sullo stesso database di prova
        done = subprocess.run([sys.executable, 'seed.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                              env={**os.environ, 'DJANGO_SETTINGS_MODULE': 'archimista_python.test_settings',
                                   'PYTHONIOENCODING': 'utf-8'})
        assert done.returncode == 0 and demo_guard.MESSAGE in done.stdout, done.stdout + done.stderr
        assert (m.Fond.objects.count(), m.Unit.objects.count(), m.Custodian.objects.count()) == before
        for model in demo_guard.RECORDS:
            model._base_manager.all().delete()
        assert not demo_guard.has_records()
        archimista_launcher._run_seed_demo()
        assert m.Fond.objects.get().name == 'Fondo Deliberazioni Comunali'
        # ogni voce scelta esiste nei vocabolari: nessun menu la segna come fuori elenco
        for path, model in (('fonds', m.Fond), ('units', m.Unit), ('creators', m.Creator),
                            ('custodians', m.Custodian), ('headings', m.Heading)):
            for obj in model.objects.all():
                page = client.get(f'/{path}/{obj.pk}/edit/')
                assert page.status_code == 200 and 'fuori elenco' not in page.content.decode(), (path, obj.pk)
                assert client.get(f'/{path}/{obj.pk}/').status_code == 200, (path, obj.pk)
    test("Dati di esempio: solo in un archivio vuoto", _demo)

    def _permissions():
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / 'db.sqlite3').write_text('x')
            (base / 'media').mkdir()
            (base / 'README.md').write_text('x')
            (base / 'altrove').mkdir()
            (base / 'backup').symlink_to(base / 'altrove')
            for name, mode in (('db.sqlite3', 0o644), ('media', 0o755), ('README.md', 0o644), ('altrove', 0o755)):
                (base / name).chmod(mode)
            protect_data(base)
            modes = {n: stat.S_IMODE((base / n).stat().st_mode) for n in ('db.sqlite3', 'media', 'README.md', 'altrove')}
            assert modes == {'db.sqlite3': 0o600, 'media': 0o700, 'README.md': 0o644, 'altrove': 0o755}, modes
    if os.name == 'posix':
        test("Permessi: dati leggibili solo dal proprietario", _permissions)

    def _csv():
        for text in ('=1+1', '+A1', '-A1', '@SUM(A1)', '  =1+1', '\t=1', '\r=1'):
            assert csv_text(text) == "'" + text, text
        for value in ('Lettere', '1850-1860', '-5', '+3,5', '', 7, None, 'a=b', '— Allegato'):
            assert csv_text(value) == value, value
        fond = m.Fond.objects.create(name='@Fondo')
        m.Unit.objects.create(fond=fond, title='=HYPERLINK("http://e.it")', content='-A1')
        page = client.post(reverse('archive:export_units_csv'), {'fond_id': fond.pk}).content.decode()
        row = list(csv.reader(io.StringIO(page)))[1]
        assert row[2] == '\'=HYPERLINK("http://e.it")' and row[4] == "'-A1" and row[6] == "'@Fondo", row
    test("CSV: nessun testo diventa una formula", _csv)

    def package(files):
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():
                z.writestr(name, content)
        return out.getvalue()

    def refused(content, message):
        fonds, temporary = m.Fond.objects.count(), set(Path(tempfile.gettempdir()).glob('*.aef'))
        resp = client.post(reverse('archive:import_aef'), {'aef_file': SimpleUploadedFile('p.zip', content)})
        page = html.unescape(resp.content.decode())
        assert resp.status_code == 200 and message in page, (resp.status_code, re.findall(r'Errore:.*', page))
        assert m.Fond.objects.count() == fonds, 'Dati salvati nonostante l\'errore'
        return set(Path(tempfile.gettempdir()).glob('*.aef')) - temporary

    def _broken_zip():
        good = package({'a.xml': '<ead/>'})
        assert not refused(good.replace(b'PK\x01\x02', b'PK\x09\x09'), 'danneggiato'), 'File temporaneo rimasto'
        # indice buono, contenuto rovinato
        assert not refused(good.replace(b'PK\x03\x04', b'PK\x09\x09'), 'danneggiato')
    test("Import: zip danneggiato, messaggio chiaro e nessun file rimasto", _broken_zip)

    def _repeated():
        import json
        dao = ''.join(f'<dao href="f.bin" label="{i}"/>' for i in range(20))
        xml = ('<ead><control><recordid>x</recordid></control><archdesc level="fonds"><did>'
               f'<unittitle>Ripetuto</unittitle>{dao}</did></archdesc></ead>')
        records = [{'fond': {'legacy_id': 1, 'name': 'Ripetuto'}}] + [{'digital_object': {
            'legacy_id': 1, 'attachable_type': 'Fond', 'access_token': 't', 'asset_file_name': 'f.bin'}}] * 20
        with tempfile.TemporaryDirectory() as media:
            files = lambda: [p for p in Path(media).rglob('*') if p.is_file()]
            packages = (package({'e.xml': xml, 'f.bin': b'x' * 1000}),
                        package({'data.json': '\n'.join(map(json.dumps, records)),
                                 'public/digital_objects/t/f.bin': b'x' * 1000}))
            for number, content in enumerate(packages, 1):
                with override_settings(MEDIA_ROOT=media, AEF_MAX_UNCOMPRESSED_SIZE=15000):
                    refused(content, 'Gli allegati del pacchetto superano')
                    assert len(files()) == (number - 1) * 20, 'File rimasti dopo un import rifiutato'
                with override_settings(MEDIA_ROOT=media, AEF_MAX_UNCOMPRESSED_SIZE=30000):
                    resp = client.post(reverse('archive:import_aef'), {'aef_file': SimpleUploadedFile('p.zip', content)})
                    assert resp.status_code == 302 and len(files()) == number * 20, (resp.status_code, len(files()))
    test("Import: allegato richiamato molte volte, limite ai byte scritti", _repeated)

    def _long_texts():
        start = time.time()
        blocks_html(blocks('"a":http://x' + '.' * 200000 + 'x!<'))
        tidy('a' + ' ' * 200000 + 'b')
        assert time.time() - start < 5, f'{time.time() - start:.1f} secondi'
        assert blocks_html(blocks('"a":http://b.it/c.d). "e":https://f.')) == (
            '<p><a href="http://b.it/c.d">a</a>). <a href="https://f">e</a>.</p>')
        assert tidy('a \n\n  b\n\nc \n\td\n') == 'a b\n\nc d\n'
    test("Testi anomali: nessun blocco, stesso risultato", _long_texts)
