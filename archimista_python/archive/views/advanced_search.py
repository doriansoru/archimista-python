"""Ricerca avanzata: filtri multipli su tutte le schede (vedi archive/record_search.py)."""

from django.core.paginator import Paginator
from django.shortcuts import render
from django.views import View

from archimista_python.archive.models import Term, Unit
from archimista_python.archive.record_search import FIELD_LABELS, MODES, TYPES, RecordSearch

TYPE_LABELS = {
    'fond': 'Fondi', 'unit': 'Unità archivistiche', 'creator': 'Soggetti produttori',
    'custodian': 'Soggetti conservatori', 'heading': 'Voci di indice', 'source': 'Fonti',
    'project': 'Progetti', 'anagraphic': 'Schede anagrafiche', 'institution': 'Profili istituzionali',
    'document_form': 'Profili documentari',
}


def _unit_types():
    """Tipologie del vocabolario più quelle presenti nelle schede."""
    values = list(Term.objects.filter(vocabulary__name='units.unit_type')
                  .order_by('position').values_list('term_value', flat=True))
    used = Unit.objects.exclude(unit_type='').values_list('unit_type', flat=True).order_by('unit_type')
    return [v for v in dict.fromkeys([*values, *used.distinct()]) if v]


class AdvancedSearchView(View):
    template_name = 'archive/advanced_search.html'

    def get(self, request):
        get = request.GET.get
        entity_type = get('entity_type') if get('entity_type') in TYPES else 'all'
        fond_id = int(get('fond_id')) if get('fond_id', '').isdecimal() else None
        unit_type, creator_type = get('unit_type', ''), get('creator_type', '')
        published_only = get('published_only') == 'on'

        types = [entity_type]
        if entity_type == 'all':
            # un filtro che riguarda un solo tipo di scheda limita la ricerca a quel tipo
            types = [t for t, value in (('unit', unit_type), ('creator', creator_type)) if value] or TYPES

        search = RecordSearch(
            text=get('q', ''), mode=get('mode'), field=get('field'), types=types, fond_id=fond_id,
            unit_type=unit_type, creator_type=creator_type, published_only=published_only)
        searched = bool(search.words or entity_type != 'all' or fond_id is not None
                        or unit_type or creator_type or published_only)

        page_obj = Paginator(search.keys() if searched else [], 50).get_page(get('page'))
        return render(request, self.template_name, {
            # non 'query': la casella della barra in alto è un'altra ricerca
            'text': search.text,
            'mode': search.mode,
            'field': search.field,
            'entity_type': entity_type,
            'fond_id': fond_id,
            'unit_type': unit_type,
            'creator_type': creator_type,
            'published_only': published_only,
            'searched': searched,
            'page_obj': page_obj,
            'rows': search.rows(list(page_obj)),
            'counts': [(TYPE_LABELS[t], n) for t, n in search.counts().items() if n] if searched else [],
            'modes': MODES.items(),
            'field_labels': FIELD_LABELS.items(),
            'type_labels': TYPE_LABELS.items(),
            'unit_types': _unit_types(),
            'fonds': [(pk, '\u00a0' * 4 * depth + (name or 'Senza nome')) for pk, name, depth in search.fonds],
        })
