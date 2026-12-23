"""Ricerca globale dalla barra in alto (vedi archive/record_search.py)."""

from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse
from django.views.generic import View

from archimista_python.archive.models import DigitalObject
from archimista_python.archive.record_search import TYPES, RecordSearch, contains, display_name
from archimista_python.archive.views.advanced_search import TYPE_LABELS


class GlobalSearchView(View):
    template_name = 'archive/search_results.html'

    def get(self, request, *args, **kwargs):
        # i compilatori si cercano dalla ricerca avanzata: qui il nome di chi ha schedato
        # tutto l'archivio restituirebbe ogni scheda
        search = RecordSearch(text=request.GET.get('q', ''), skip=('editors',))
        results = {'fonds': [], 'units': []}
        others, total = [], 0
        if search.words:
            results['fonds'] = search.queryset('fond')
            results['units'] = search.queryset('unit').select_related('fond')
            for kind in TYPES[2:]:
                rows = search.queryset(kind)
                if kind in ('creator', 'custodian'):
                    rows = rows.prefetch_related(f'{kind}_names')
                others.append((TYPE_LABELS[kind], [
                    (reverse(f'archive:{kind}_detail', args=[obj.pk]), display_name(kind, obj), self._details(kind, obj))
                    for obj in rows]))
            found = Q()
            for word in search.words:
                found &= Q(contains(word, ['title', 'description', 'asset_file_name']))
            others.append(('Oggetti digitali', [
                (reverse('archive:digital_object_detail', args=[obj.pk]), obj.title or 'Senza titolo',
                 f'File: {obj.asset_file_name} ({obj.asset_content_type})')
                for obj in DigitalObject.objects.filter(found)]))
            total = sum(len(rows) for rows in (*results.values(), *(rows for _, rows in others)))

        return render(request, self.template_name, {
            'query': search.text,
            'results': results,
            'others': others,
            'total_count': total,
        })

    @staticmethod
    def _details(kind, obj):
        if kind == 'heading':
            return ' - '.join(filter(None, [obj.heading_type, obj.dates]))
        if kind == 'source':
            return ', '.join(filter(None, [obj.author, obj.date_string]))
        return ''
