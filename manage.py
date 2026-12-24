#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'archimista_python.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    _backup_before_runserver()
    execute_from_command_line(sys.argv)


def _backup_before_runserver():
    """Backup di db.sqlite3 all'avvio del server, solo con le impostazioni normali.

    Saltato se si usa --settings (es. test E2E) e nel processo figlio
    dell'autoreloader (RUN_MAIN), così il backup avviene una volta per avvio.
    """
    if len(sys.argv) < 2 or sys.argv[1] != 'runserver':
        return
    if any(arg.startswith('--settings') for arg in sys.argv):
        return
    if os.environ.get('DJANGO_SETTINGS_MODULE') != 'archimista_python.settings':
        return
    if os.environ.get('RUN_MAIN') == 'true':
        return
    from archimista_python.db_backup import backup_database
    backup_database()
    from archimista_python.file_permissions import protect_data
    protect_data()


if __name__ == '__main__':
    main()
