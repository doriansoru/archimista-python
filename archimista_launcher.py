"""
Archimista Launcher — Smart startup script for the bundled application.

All Django imports are at module level so PyInstaller can detect them.
"""

import os
import sys
import webbrowser
import threading
import time
import secrets
import string
import pathlib

# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------
def _is_frozen():
    return getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')


def _app_dir():
    if _is_frozen():
        return pathlib.Path(sys.executable).parent
    return pathlib.Path(__file__).resolve().parent


APP_DIR = _app_dir()
os.chdir(str(APP_DIR))

# Ensure current directory is on sys.path
app_dir_str = str(APP_DIR)
if app_dir_str not in sys.path:
    sys.path.insert(0, app_dir_str)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'archimista_python.settings')

# ---------------------------------------------------------------------------
# Django setup — MUST happen before any other Django import
# ---------------------------------------------------------------------------
import django
django.setup()

from django.core.management import call_command
from archimista_python.db_backup import backup_database
from archimista_python.file_permissions import protect_data

DB_PATH = APP_DIR / 'db.sqlite3'
CREDENTIALS = APP_DIR / 'admin_credentials.txt'  # c'è finché la password iniziale non viene cambiata


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------
def _banner(title):
    w = 60
    print()
    print('=' * w)
    print('  ' + title)
    print('=' * w)


def _ok(msg):
    print('  [OK] ' + msg)


def _err(msg):
    print('  [ERRORE] ' + msg)


def _info(msg):
    print('  ' + msg)


# ---------------------------------------------------------------------------
# Seed script runners (import dynamically to avoid issues at bundle time)
# ---------------------------------------------------------------------------
def _run_seed_vocabularies():
    """Vocabolari controllati (archive/vocabularies.py)."""
    from archimista_python.archive.models import Term, Vocabulary
    from archimista_python.archive.vocabularies import seed
    seed(Vocabulary, Term)


def _run_seed_source_types():
    """Tipologie delle fonti (archive/vocabularies.py)."""
    from archimista_python.archive.models import SourceType
    from archimista_python.archive.vocabularies import seed_source_types
    seed_source_types(SourceType)


def _run_seed_demo():
    """Dati di esempio (archive/demo_data.py), solo in un archivio vuoto."""
    from archimista_python.archive import demo_data
    demo_data.insert()


def _run_seed_admin_user(username='admin', password=None):
    """Create admin user."""
    from django.contrib.auth.models import User
    from archimista_python.archive.models import UserProfile

    if password is None:
        password = ''.join(
            secrets.choice(string.ascii_letters + string.digits + '!@#$%')
            for _ in range(12)
        )

    if User.objects.filter(username=username).exists():
        user = User.objects.get(username=username)
        user.set_password(password)
        user.save()
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.must_change_password = True
        profile.save()
        return password, False

    user = User.objects.create_user(
        username=username,
        email='admin@archimista.local',
        password=password,
        is_staff=True,
        is_superuser=True,
    )
    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.must_change_password = True
    profile.save()
    return password, True


# ---------------------------------------------------------------------------
# First-run setup
# ---------------------------------------------------------------------------
def _first_run_setup():
    """Run the complete first-run initialization."""
    _banner('Prima esecuzione — Configurazione iniziale')

    # --- Passo 1/5: Migrazioni ---
    _info('Passo 1/5: Applicazione migrazioni database...')
    try:
        call_command('migrate', '--no-input')
        _ok('Migrazioni applicate.')
    except Exception as e:
        _err('Migrazioni fallite: ' + str(e))
        sys.exit(1)

    # --- Passo 2/5: Vocabolari ---
    _info('Passo 2/5: Popolamento vocabolari controllati...')
    try:
        _run_seed_vocabularies()
        _ok('Vocabolari popolati.')
    except Exception as e:
        _err('Seed vocabolari fallito: ' + str(e))
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # --- Passo 3/5: Source types ---
    _info('Passo 3/5: Popolamento tipologie di fonte...')
    try:
        _run_seed_source_types()
        _ok('Tipologie di fonte popolate.')
    except Exception as e:
        _err('Seed source_types fallito: ' + str(e))
        sys.exit(1)

    # --- Passo 4/5: Demo data (optional) ---
    print()
    _info('Passo 4/5: Dati di esempio')
    from archimista_python.archive.demo_guard import has_records
    has_data = has_records()
    if has_data:
        _info("L'archivio contiene già delle schede: restano come sono.")
    while not has_data:
        try:
            answer = input('  Vuoi inserire i dati di esempio? (s/N): ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = 'n'
            print()
        if answer in ('s', 'si', 'sì', 'y', 'yes'):
            _info('Inserimento dati di esempio in corso...')
            try:
                _run_seed_demo()
                _ok('Dati di esempio inseriti.')
            except Exception as e:
                _err('Seed dati fallito: ' + str(e))
                import traceback
                traceback.print_exc()
                sys.exit(1)
            break
        elif answer in ('', 'n', 'no'):
            _info('Dati di esempio saltati.')
            break
        else:
            _info('Rispondi S oppure N.')

    # --- Passo 5/5: Admin user ---
    _info('Passo 5/5: Creazione utente admin...')

    temp_password, is_new = _run_seed_admin_user()

    print()
    print('=' * 60)
    print('  UTENTE ADMIN CREATO — SALVA QUESTE CREDENZIALI!')
    print('=' * 60)
    print('  Username: admin')
    print('  Password: ' + temp_password)
    print('=' * 60)
    print('  Al primo accesso ti sara chiesto di cambiare la password.')
    print('=' * 60)
    print()

    creds_file = CREDENTIALS
    try:
        with open(creds_file, 'w', encoding='utf-8') as f:
            f.write('Archimista — Credenziali admin\n')
            f.write('=' * 40 + '\n')
            f.write('Username: admin\n')
            f.write('Password: ' + temp_password + '\n')
            f.write('=' * 40 + '\n')
            f.write('Al primo accesso il sistema chiedera di cambiare la password.\n')
            f.write('Dopo il cambio questo file viene eliminato automaticamente.\n')
            f.write('Generato il: ' + time.strftime('%Y-%m-%d %H:%M:%S') + '\n')
        _ok('Credenziali salvate in: ' + str(creds_file))
    except Exception:
        _err('Impossibile salvare le credenziali su file. Annotale manualmente!')


# ---------------------------------------------------------------------------
# Server startup
# ---------------------------------------------------------------------------
def _show_credentials():
    """Windows: apre nel Blocco note la password iniziale, che altrimenti andrebbe cercata."""
    if not hasattr(os, 'startfile') or not CREDENTIALS.exists():
        return False
    try:
        os.startfile(str(CREDENTIALS))
    except OSError:
        return False
    print('  [OK] Aperto il file con la password iniziale.', flush=True)
    return True


def _start_server():
    """Start the Django dev server and open the browser."""
    _banner('Avvio di Archimista')

    if not DB_PATH.exists():
        _err('Database non trovato. Esegui prima la configurazione iniziale.')
        _info('Elimina il file "first_run.done" se presente e riprova.')
        input('\nPremi Invio per uscire...')
        sys.exit(1)

    protect_data()

    port = 8000
    url = 'http://127.0.0.1:' + str(port)

    _info('Server avviato su ' + url)
    _info('Premi Ctrl+C per fermare il server.')
    print()

    def _open_browser():
        time.sleep(2)
        webbrowser.open(url)
        time.sleep(2)  # dopo il browser, che altrimenti coprirebbe la finestra
        _show_credentials()

    t = threading.Thread(target=_open_browser, daemon=True)
    t.start()

    # Disable autoreloader — breaks in PyInstaller (sys.argv is empty)
    call_command('runserver', '127.0.0.1:' + str(port), '--noreload')


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def _forgotten_password():
    """Finestra di "Password dimenticata.bat": resta aperta finché non si preme Invio."""
    from archimista_python.password_reset import run
    _banner('Archimista — Password dimenticata')
    changed = run()
    try:
        input('\nPremi Invio per chiudere questa finestra...')
    except EOFError:
        pass
    sys.exit(0 if changed else 1)


def main():
    if '--password-dimenticata' in sys.argv[1:]:
        _forgotten_password()

    _banner('Archimista — Archivistico digitale')

    first_run_marker = APP_DIR / 'first_run.done'

    # Copia di sicurezza del database a ogni avvio (ultime 10 in backup/)
    backup_database()

    if not first_run_marker.exists():
        _first_run_setup()
        try:
            first_run_marker.touch()
        except Exception:
            pass
    else:
        # Dopo un aggiornamento del programma il database può avere migrazioni da applicare
        # (la copia di sicurezza è appena stata fatta)
        try:
            call_command('migrate', '--no-input', verbosity=0)
        except Exception as e:
            _err('Aggiornamento del database non riuscito: ' + str(e))
            sys.exit(1)

    _start_server()


if __name__ == '__main__':
    main()
