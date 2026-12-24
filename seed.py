"""Dati di esempio (archive/demo_data.py), solo in un archivio vuoto."""
import os

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'archimista_python.settings')
django.setup()

from archimista_python.archive import demo_data
from archimista_python.archive.demo_guard import ArchiveNotEmpty

try:
    demo_data.insert()
    print('Dati di esempio inseriti.')
except ArchiveNotEmpty as error:
    print(error)
