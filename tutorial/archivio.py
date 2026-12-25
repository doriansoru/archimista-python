"""L'archivio inventato delle riprese: un database nuovo in una cartella temporanea, con il suo server.

L'archivio vero non viene mai aperto. Il Comune di Valdoro non esiste.
"""

import os
import socket
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
UTENTE, PASSWORD = 'maria', 'Valdoro-1898'


def crea(cartella):
    """Prepara database e utente; da qui in poi si possono usare i modelli."""
    impostazioni = 'impostazioni_tutorial'
    (cartella / f'{impostazioni}.py').write_text(
        'from pathlib import Path\n'
        'from archimista_python.settings import *\n'
        f"DATABASES['default']['NAME'] = Path({str(cartella / 'tutorial.sqlite3')!r})\n"
        f"MEDIA_ROOT = Path({str(cartella / 'media')!r})\n", encoding='utf-8')
    sys.path[:0] = [str(cartella), str(RADICE)]
    os.environ['DJANGO_SETTINGS_MODULE'] = impostazioni
    os.environ['PYTHONPATH'] = os.pathsep.join([str(cartella), str(RADICE)])

    import django
    django.setup()
    from django.conf import settings
    assert Path(settings.DATABASES['default']['NAME']).parent == cartella, 'Non è l\'archivio delle riprese'
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from archimista_python.archive.models import UserProfile
    call_command('migrate', verbosity=0)
    utente = get_user_model().objects.create_superuser(UTENTE, password=PASSWORD)
    UserProfile.objects.update_or_create(user=utente, defaults={'must_change_password': False})


def complesso(nome, tipo, padre=None):
    from archimista_python.archive.models import Fond, Term
    voce = Term.objects.get(vocabulary__name='fonds.fond_type', term_value=tipo)
    return Fond.objects.create(name=nome, fond_type=tipo, fond_type_term=voce, parent=padre)


@contextmanager
def server():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        porta = s.getsockname()[1]
    indirizzo = f'http://127.0.0.1:{porta}'
    processo = subprocess.Popen([sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{porta}', '--noreload'],
                                cwd=RADICE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(indirizzo + '/login/', timeout=1)
                break
            except OSError:
                if processo.poll() is not None:
                    raise RuntimeError('Il programma non è partito')
                time.sleep(0.2)
        else:
            raise RuntimeError('Il programma non risponde')
        yield indirizzo
    finally:
        processo.terminate()
        processo.wait(timeout=10)
