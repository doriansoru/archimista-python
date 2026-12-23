#!/usr/bin/env python
"""
Riporta i vocabolari controllati alle voci di Archimista (archive/vocabularies.py).

La migrazione 0033 li crea già: serve solo se qualcuno li ha modificati o cancellati.
Le voci aggiunte a mano restano.

Utilizzo:
    python seed_vocabularies.py
"""

import os

import django


def seed_vocabularies():
    from archimista_python.archive.models import Term, Vocabulary
    from archimista_python.archive.vocabularies import seed

    seed(Vocabulary, Term)
    print(f'Vocabolari: {Vocabulary.objects.count()}, voci: {Term.objects.count()}')


if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'archimista_python.settings')
    django.setup()
    seed_vocabularies()
