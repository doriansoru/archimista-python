"""Prova il pacchetto PyInstaller come lo userebbe chi lo scarica.

Uso: python tests_bundle/smoke_bundle.py dist/archimista

Lavora su una copia: il pacchetto da distribuire non deve contenere database,
credenziali o secret_key.txt creati dalla prova.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

BASE = 'http://127.0.0.1:8000'
NEW_PASSWORD = 'Prova-Bundle-9471'
RUNTIME_FILES = ('db.sqlite3', 'secret_key.txt', 'admin_credentials.txt', 'first_run.done')


class App:
    """Il programma avviato, con l'output in un file."""

    def __init__(self, folder, log, answer=b'n\n'):
        exe = folder / ('Archimista.exe' if os.name == 'nt' else 'Archimista')
        self.log = open(log, 'ab')
        self.proc = subprocess.Popen([str(exe)], cwd=folder, stdin=subprocess.PIPE,
                                     stdout=self.log, stderr=subprocess.STDOUT)
        self.proc.stdin.write(answer)  # alla domanda sui dati di esempio
        self.proc.stdin.flush()

    def __enter__(self):
        deadline = time.time() + 120
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise AssertionError(f'Il programma si è chiuso (codice {self.proc.returncode})')
            try:
                if requests.get(BASE + '/login/', timeout=2).status_code == 200:
                    return self
            except requests.RequestException:
                time.sleep(0.5)
        self.__exit__()
        raise AssertionError('Il server non risponde')

    def __exit__(self, *exc):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.log.close()


def post(session, path, **data):
    page = session.get(BASE + path, timeout=20).text
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page).group(1)
    return session.post(BASE + path, data={'csrfmiddlewaretoken': token, **data},
                        headers={'Referer': BASE + path}, timeout=20)


def login(password):
    session = requests.Session()
    return session, post(session, '/login/', username='admin', password=password).url


def forgotten_password(folder, answers):
    """La finestra "Password dimenticata": su Windows il file del doppio clic. Restituisce (codice, testo)."""
    script = folder / 'Password dimenticata.bat'
    assert script.exists(), 'Manca "Password dimenticata.bat" accanto al programma'
    command = ['cmd', '/c', str(script)] if os.name == 'nt' else [str(folder / 'Archimista'), '--password-dimenticata']
    # da un'altra cartella: il file deve trovare il programma da solo
    done = subprocess.run(command, cwd=folder.parent, input=answers, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=120)
    return done.returncode, done.stdout.decode('utf-8', 'replace')


def check_forgotten_password(folder, log, fond_id):
    code, text = forgotten_password(folder, b'n\n\n')
    assert code == 1 and 'Nuova password:' not in text, text
    code, text = forgotten_password(folder, b's\n\n')
    found = re.search(r'Nuova password: (\S+)', text)
    assert code == 0 and found, text
    with App(folder, log):
        assert login(NEW_PASSWORD)[1].endswith('/login/'), 'La vecchia password vale ancora'
        session, url = login(found.group(1))
        assert url.endswith('/password-change/'), url
        resp = post(session, '/password-change/', old_password=found.group(1),
                    new_password1=NEW_PASSWORD, new_password2=NEW_PASSWORD)
        assert resp.url == BASE + '/', resp.url
        assert session.get(f'{BASE}/fonds/{fond_id}/', timeout=20).status_code == 200, 'Archivio toccato'
        print('OK password dimenticata')

    # configurazione iniziale rifatta su un archivio con dati, rispondendo sì ai dati di esempio
    (folder / 'first_run.done').unlink()
    with App(folder, log, answer=b's\n'):
        password = re.search(r'Password: (.+)', (folder / 'admin_credentials.txt').read_text(encoding='utf-8'))
        session, _ = login(password.group(1).strip())
        post(session, '/password-change/', old_password=password.group(1).strip(),
             new_password1=NEW_PASSWORD, new_password2=NEW_PASSWORD)
        page = session.get(f'{BASE}/fonds/{fond_id}/', timeout=20)
        assert page.status_code == 200 and 'Fondo di prova' in page.text, 'Archivio cancellato dai dati di esempio'
        print('OK configurazione iniziale rifatta: archivio intatto')


def check(folder, log):
    credentials = folder / 'admin_credentials.txt'
    with App(folder, log):
        s = requests.Session()
        page = s.get(BASE + '/login/', timeout=20).text
        urls = re.findall(r'(?:src|href)="(/static/[^"]+)"', page)
        assert len(urls) >= 7, urls
        for url in urls + ['/static/admin/css/base.css']:
            assert s.get(BASE + url, timeout=20).status_code == 200, url

        if os.name == 'nt':
            deadline = time.time() + 30
            while b'Aperto il file con la password iniziale' not in Path(log).read_bytes():
                assert time.time() < deadline, 'Il file con la password iniziale non si apre da solo'
                time.sleep(0.5)
            print('OK password iniziale mostrata')

        password = re.search(r'Password: (.+)', credentials.read_text(encoding='utf-8')).group(1).strip()
        assert post(s, '/login/', username='admin', password=password).url.endswith('/password-change/')
        resp = post(s, '/password-change/', old_password=password,
                    new_password1=NEW_PASSWORD, new_password2=NEW_PASSWORD)
        assert resp.url == BASE + '/', resp.url
        assert not credentials.exists(), 'admin_credentials.txt non eliminato'
        print('OK primo avvio, statici, login, cambio password')

        page = s.get(BASE + '/tree/', timeout=20).text
        token = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)
        resp = s.post(BASE + '/api/tree/node/create/', json={'name': 'Fondo di prova èàù'},
                      headers={'X-CSRFToken': token, 'Referer': BASE}, timeout=20)
        assert resp.status_code == 200, resp.text[:300]
        fond_id = resp.json()['id']

        for path in (f'/fonds/{fond_id}/', f'/fonds/{fond_id}/edit/', '/users/', '/admin/', '/about/', '/help/',
                     '/help/primi-passi/'):
            assert s.get(BASE + path, timeout=20).status_code == 200, path
        print('OK pagine principali')

        for fmt, magic in (('pdf', b'%PDF'), ('rtf', b'{\\rtf')):
            resp = s.get(f'{BASE}/reports/fond/{fond_id}/?format={fmt}', timeout=90)
            assert resp.status_code == 200 and resp.content.startswith(magic), (
                f'Report {fmt}: stato {resp.status_code}, inizio {resp.content[:60]!r}')
            print(f'OK report {fmt} ({len(resp.content)} byte)')

    with App(folder, log):
        assert post(requests.Session(), '/login/', username='admin', password=NEW_PASSWORD).url == BASE + '/'
        print('OK secondo avvio')

    check_forgotten_password(folder, log, fond_id)


def main():
    bundle = Path(sys.argv[1]).resolve()
    leftovers = [n for n in RUNTIME_FILES if (bundle / n).exists()]
    assert not leftovers, f'File personali nel pacchetto: {leftovers}'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp) / 'archimista'
        shutil.copytree(bundle, folder, symlinks=True)
        log = Path(tmp) / 'output.log'
        try:
            check(folder, log)
        except Exception:
            print('--- output del programma ---')
            print(log.read_text(encoding='utf-8', errors='replace')[-6000:].encode('ascii', 'replace').decode())
            raise


if __name__ == '__main__':
    main()
