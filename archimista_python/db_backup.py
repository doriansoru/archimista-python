"""
Backup automatico del database SQLite all'avvio dell'applicazione.

Usato da manage.py (solo per `runserver`) e da archimista_launcher.py.
Crea una copia consistente di db.sqlite3 nella cartella `backup/` accanto
al database e conserva solo le ultime KEEP copie.

Un errore nel backup non deve mai impedire l'avvio: viene solo segnalato.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

KEEP = 10
PREFIX = 'db-'
SUFFIX = '.sqlite3'


def backup_database(keep=KEEP):
    """Copia il database in backup/db-AAAAMMGG-HHMMSS.sqlite3.

    Restituisce il percorso del backup creato, oppure None se non c'era
    niente da copiare o se la copia non è riuscita.
    """
    # Ora locale letta prima di caricare le impostazioni Django: su Linux
    # Django imposta TZ=TIME_ZONE ('UTC') e il nome del file sarebbe in UTC.
    stamp = datetime.now()
    try:
        from django.conf import settings
        db = settings.DATABASES['default']
        if 'sqlite3' not in db.get('ENGINE', ''):
            return None
        db_path = Path(db['NAME'])
        if not db_path.is_file() or db_path.stat().st_size == 0:
            return None

        backup_dir = db_path.parent / 'backup'
        backup_dir.mkdir(exist_ok=True)
        dest = backup_dir / f"{PREFIX}{stamp:%Y%m%d-%H%M%S}{SUFFIX}"

        # API di backup di SQLite: copia consistente anche se il DB è aperto
        src = sqlite3.connect(str(db_path))
        try:
            dst = sqlite3.connect(str(dest))
            try:
                src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()

        backups = sorted(backup_dir.glob(f'{PREFIX}*{SUFFIX}'))
        for old in backups[:-keep]:
            old.unlink()

        print(f'  [BACKUP] Database copiato in {dest}')
        return dest
    except Exception as e:  # il backup non deve mai bloccare l'avvio
        print(f'  [ATTENZIONE] Backup del database non riuscito: {e}')
        return None
