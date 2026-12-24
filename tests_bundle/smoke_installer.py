"""Prova l'installer Windows: installa, usa il programma, aggiorna, disinstalla.

Uso (Windows): python tests_bundle/smoke_installer.py output/Archimista-Setup-0.60.0.exe

Installa in una cartella temporanea, ma con lo stesso AppId dell'installazione vera:
non lanciarlo dove Archimista è già installato.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from smoke_bundle import NEW_PASSWORD, App, BASE, check, login

KEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{A3B7C9D1-4E5F-6A7B-8C9D-0E1F2A3B4C5D}_is1'


def installed():
    import winreg
    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY).Close()
        return True
    except FileNotFoundError:
        return False


def install(setup, folder, log):
    subprocess.run([str(setup), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/TASKS=', f'/DIR={folder}',
                    f'/LOG={log}'], check=True, timeout=600)


def main():
    setup = Path(sys.argv[1]).resolve()
    assert not installed(), 'Archimista è già installato su questo computer: prova non eseguita'
    menu = Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs/Archimista'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # spazi e accenti come in C:\Users\Nicolò
        folder, log, setup_log = Path(tmp) / 'Nicolò prova' / 'Archimista', Path(tmp) / 'output.log', Path(tmp) / 'setup.log'
        try:
            install(setup, folder, setup_log)
            assert installed()
            personal = [n for n in ('db.sqlite3', 'secret_key.txt', 'first_run.done') if (folder / n).exists()]
            assert not personal, f"File personali nell'installer: {personal}"
            links = sorted(p.stem for p in menu.glob('*.lnk'))
            assert 'Archimista' in links and 'Password dimenticata' in links, links
            print('OK installazione e menu Start')
            check(folder, log)

            data = (folder / 'db.sqlite3').read_bytes()
            stale = folder / '_internal' / 'libreria_vecchia.txt'
            stale.write_text('x')
            install(setup, folder, setup_log)
            assert not stale.exists(), 'Librerie della versione precedente ancora presenti'
            assert (folder / 'db.sqlite3').read_bytes() == data, "Database toccato dall'aggiornamento"
            with App(folder, log):
                session, url = login(NEW_PASSWORD)
                assert url == BASE + '/' and 'Fondo di prova' in session.get(BASE + '/', timeout=20).text, url
            print('OK aggiornamento: archivio intatto')

            data = (folder / 'db.sqlite3').read_bytes()
            subprocess.run([str(folder / 'unins000.exe'), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'],
                           check=True, timeout=300)
            # il disinstallatore continua in un altro processo
            deadline = time.time() + 60
            while (installed() or (folder / 'unins000.exe').exists()) and time.time() < deadline:
                time.sleep(0.5)
            assert not installed() and not (folder / 'Archimista.exe').exists(), 'Programma non rimosso'
            assert not list(menu.glob('*.lnk')), 'Voci rimaste nel menu Start'
            assert (folder / 'db.sqlite3').read_bytes() == data, 'La disinstallazione ha toccato il database'
            print('OK disinstallazione: archivio conservato')
        except Exception:
            for file in (log, setup_log):
                if file.exists():
                    print(f'--- {file.name} ---')
                    print(file.read_text(encoding='utf-8', errors='replace')[-6000:].encode('ascii', 'replace').decode())
            raise


if __name__ == '__main__':
    main()
