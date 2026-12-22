"""Ricerca globale dalla barra in alto (vedi archive/record_search.py)."""

from django.db.models import Q
from django.shortcuts import render
from django.views.generic import View

from archimista_python.archive.models import DigitalObject
from archimista_python.archive.record_search import RecordSearch, contains, display_name


class GlobalSearchView(View):
    template_name = 'archive/search_results.html'

    def get(self, request, *args, **kwargs):
        search = RecordSearch(text=request.GET.get('q', ''),
                              types=['fond', 'unit', 'creator', 'custodian', 'heading'])
        results = {'fonds': [], 'units': [], 'creators': [], 'custodians': [], 'headings': [],
                   'digital_objects': []}
        if search.words:
            for kind in search.types:
                results[f'{kind}s'] = search.queryset(kind)
            results['units'] = results['units'].select_related('fond')
            for kind in ('creator', 'custodian'):
                results[f'{kind}s'] = [(c.pk, display_name(kind, c))
                                       for c in results[f'{kind}s'].prefetch_related(f'{kind}_names')]
            found = Q()
            for word in search.words:
                found &= Q(contains(word, ['title', 'description', 'asset_file_name']))
            results['digital_objects'] = DigitalObject.objects.filter(found)

        return render(request, self.template_name, {
            'query': search.text,
            'results': results,
            'total_count': sum(len(r) for r in results.values()),
        })
