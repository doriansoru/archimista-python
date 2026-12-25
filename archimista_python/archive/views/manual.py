"""Pagine del manuale."""

from django.http import Http404
from django.shortcuts import render

from archimista_python.archive import manual


def manual_index(request):
    query = request.GET.get('q', '').strip()
    return render(request, 'archive/manual.html', {
        'pages': manual.pages(), 'manual_query': query,
        'results': manual.search(query) if query else None,
        'text': '' if query else manual.render('README'),
    })


def manual_page(request, name):
    if name not in manual.pages():
        raise Http404
    return render(request, 'archive/manual.html', {
        'pages': manual.pages(), 'current': name, 'title': manual.pages()[name], 'text': manual.render(name),
        'headings': [(a, t) for page, a, t, _ in manual.sections() if page == name][1:],
    })
