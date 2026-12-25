"""Informazioni su Archimista: versione, licenza e crediti (gli stessi del README, vedi documenti.py)."""

from functools import cache
from pathlib import Path

import markdown
from django.shortcuts import render
from django.utils.safestring import mark_safe

import archimista_python
from archimista_python.version import VERSION

PACKAGE = Path(archimista_python.__file__).resolve().parent


@cache
def _texts():
    credits = (PACKAGE / 'crediti.md').read_text(encoding='utf-8')
    return {
        'version': VERSION,
        'credits': mark_safe(markdown.markdown(credits)),  # testo del programma, non degli utenti
        'license': (PACKAGE.parent / 'LICENSE').read_text(encoding='utf-8'),
    }


def about(request):
    """Finestra se chiamata dal menu, altrimenti pagina intera."""
    in_window = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    return render(request, 'archive/about_text.html' if in_window else 'archive/about.html', _texts())
