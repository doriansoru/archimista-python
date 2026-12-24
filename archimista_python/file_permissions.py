"""Database, copie e allegati leggibili solo dal proprietario (Linux e macOS).

Il database non è cifrato: altri account dello stesso computer non devono poterlo leggere.
Su Windows non si fa nulla: valgono i permessi della cartella in cui sta il programma.
"""

import os
from pathlib import Path

NAMES = ('db.sqlite3', 'backup', 'media', 'secret_key.txt', 'admin_credentials.txt')


def protect_data(base=None):
    """Toglie i permessi a gruppo e altri. Un errore non deve impedire l'avvio."""
    if os.name != 'posix':
        return
    if base is None:
        from django.conf import settings
        base = settings.BASE_DIR
    for name in NAMES:
        path = Path(base) / name
        try:
            # un collegamento porta a una cartella scelta da chi l'ha creato: resta com'è
            if path.is_symlink() or not path.exists():
                continue
            mode = path.stat().st_mode & 0o777
            if mode & 0o077:
                path.chmod(mode & 0o700)
        except OSError as error:
            print(f'  [ATTENZIONE] Permessi di {path} non modificati: {error}')
