#!/usr/bin/env python
"""
Riporta le tipologie delle fonti alle voci di Archimista (archive/vocabularies.py).

La migrazione 0035 le crea già: serve solo se qualcuno le ha modificate o cancellate.
"""
import os

import django


def seed_source_types():
    from archimista_python.archive.models import SourceType
    from archimista_python.archive.vocabularies import seed_source_types as seed

    seed(SourceType)
    print(f'Tipologie di fonte: {SourceType.objects.count()}')


if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'archimista_python.settings')
    django.setup()
    seed_source_types()
