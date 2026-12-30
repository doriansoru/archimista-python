from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.db import transaction
from django.contrib.contenttypes.models import ContentType
from archimista_python.archive.models import Fond, Event
from archimista_python.archive.forms import (
    FondForm,
    FondNameFormSet, FondIdentifierFormSet, FondLangFormSet, FondOwnerFormSet,
    FondUrlFormSet, FondEditorFormSet,
    RelFondHeadingFormSet, RelFondSourceFormSet, RelFondDocumentFormFormSet,
    event_formset, events_valid, save_events,
)
from archimista_python.archive.forms.relations import FondCreatorFormSet, FondCustodianFormSet, FondProjectFormSet
from archimista_python.archive.forms.rows import rows_valid
from archimista_python.archive.make_room import mark_empty_places
from archimista_python.archive.unit_order import CRITERIA, reorder_units

class FondListView(ListView):
    model = Fond
    template_name = 'archive/fond_list.html'
    context_object_name = 'fonds'
    
    def get_queryset(self):
        # Mostra solo i fondi radice (senza parent/ancestry)
        return Fond.objects.filter(ancestry__isnull=True).order_by('position')

def unit_rows(fond):
    """Unità del fondo in ordine gerarchico (visita in profondità) con il livello di rientro."""
    units = list(fond.units.all().order_by('position', 'sequence_number', 'pk'))
    ids = {u.pk for u in units}
    children = {}
    for u in units:
        # Le unità con padre in un altro fondo vengono trattate come radici
        key = u.parent_id if u.parent_id in ids else None
        children.setdefault(key, []).append(u)

    rows, seen = [], set()

    def visit(parent_key, depth):
        for u in children.get(parent_key, []):
            if u.pk in seen:
                continue
            seen.add(u.pk)
            rows.append({'unit': u, 'depth': depth, 'indent': depth * 2})
            visit(u.pk, depth + 1)

    visit(None, 0)
    # Eventuali unità rimaste fuori (riferimenti circolari) in coda, senza rientro
    rows.extend({'unit': u, 'depth': 0, 'indent': 0} for u in units if u.pk not in seen)
    return rows


def level_rows(fond):
    """Livelli subito sotto, col numero di unità. Se ce n'è uno solo che fa da passaggio
    (altri livelli dentro, nessuna unità sua) porta con sé anche i suoi, e si vede già aperto."""
    rows = [
        {'fond': f, 'total': f.active_descendant_units_count, 'direct': f.units.count(),
         'has_levels': f.children.filter(trashed=False).exists()}
        for f in fond.children.filter(trashed=False).order_by('position', 'pk')
    ]
    if len(rows) == 1 and rows[0]['has_levels'] and not rows[0]['direct']:
        rows[0]['levels'] = level_rows(rows[0]['fond'])
    return rows


def fond_levels(request, pk):
    """Contenuto di un livello, caricato quando lo si apre dalla pagina di un complesso sopra."""
    fond = get_object_or_404(Fond, pk=pk)
    return render(request, 'archive/partials/_levels.html',
                  {'levels': level_rows(fond), 'nested_units': unit_rows(fond)})


class FondDetailView(DetailView):
    model = Fond
    template_name = 'archive/fond_detail.html'
    context_object_name = 'fond'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['events'] = Event.objects.filter(
            content_type=ContentType.objects.get_for_model(self.object),
            object_id=self.object.pk
        ).order_by('order_date')
        context['unit_rows'] = mark_empty_places(unit_rows(self.object))
        context['levels'] = level_rows(self.object)
        context['order_criteria'] = CRITERIA.items()
        return context


@require_POST
def fond_reorder_units(request, pk):
    """Riordina le unità del complesso secondo uno o più campi. Ruby: PUT /units/reorder_rows"""
    fond = get_object_or_404(Fond, pk=pk)
    chosen = dict.fromkeys(zip(request.POST.getlist('criterion'), request.POST.getlist('direction')))
    criteria = [(name, direction == 'desc') for name, direction in chosen if name in CRITERIA]
    if criteria:
        moved = reorder_units(fond.subtree_ids if request.POST.get('include_subtree') else [fond.pk], criteria)
        messages.success(request, 'Unità riordinate.' if moved else "Le unità erano già in quest'ordine.")
    else:
        messages.error(request, 'Scegliere almeno un campo per il riordino.')
    if request.POST.get('table'):
        from archimista_python.archive.views.unit_table import table_url
        return redirect(table_url(request, fond))
    return redirect('archive:fond_detail', pk=pk)


class FondFormView(View):
    """Vista comune per creare/modificare fondi con tutte le estensioni.

    Se pk è None si crea un nuovo fondo (eventualmente con ?parent_id=X).
    """
    template_name = 'archive/fond_form.html'

    # nome nella pagina -> (formset, prefisso dei campi)
    FORMSETS = {
        'fond_name_formset': (FondNameFormSet, None),
        'fond_identifier_formset': (FondIdentifierFormSet, None),
        'fond_lang_formset': (FondLangFormSet, None),
        'fond_owner_formset': (FondOwnerFormSet, None),
        'fond_url_formset': (FondUrlFormSet, None),
        'fond_editor_formset': (FondEditorFormSet, None),
        'rel_fond_heading_formset': (RelFondHeadingFormSet, 'rel_fond_heading'),
        'rel_fond_source_formset': (RelFondSourceFormSet, 'rel_fond_source'),
        'rel_fond_document_formset': (RelFondDocumentFormFormSet, 'rel_fond_document'),
    }

    def get_fond(self, pk):
        return get_object_or_404(Fond, pk=pk) if pk is not None else Fond()

    def formsets(self, fond, data=None):
        return {name: formset(data, instance=fond, prefix=prefix)
                for name, (formset, prefix) in self.FORMSETS.items()}

    @staticmethod
    def relations(fond, data=None):
        return [formset(data, instance=fond)
                for formset in (FondCreatorFormSet, FondCustodianFormSet, FondProjectFormSet)]

    def show(self, request, fond, form, events, formsets, relations):
        is_root = not form['parent'].value()
        return render(request, self.template_name, {
            'fond_form': form,
            **formsets,
            # conservatore e progetti riguardano il primo livello; altrove si vedono solo se ci sono già
            'relation_formsets': [rows for rows in relations
                                  if is_root or isinstance(rows, FondCreatorFormSet) or rows.initial_form_count()],
            'event_formset': events,
            'is_root': is_root,
            'fond': fond if fond.pk else None,
        })

    def get(self, request, pk=None, *args, **kwargs):
        fond = self.get_fond(pk)
        initial = {}
        if fond.pk is None and request.GET.get('parent_id'):
            initial['parent'] = request.GET.get('parent_id')
        return self.show(request, fond, FondForm(instance=fond, initial=initial), event_formset('fond', fond),
                         self.formsets(fond), self.relations(fond))

    @transaction.atomic
    def post(self, request, pk=None, *args, **kwargs):
        fond = self.get_fond(pk)
        form = FondForm(request.POST, instance=fond)
        events = event_formset('fond', fond, request.POST)
        formsets, relations = self.formsets(fond, request.POST), self.relations(fond, request.POST)
        if not all([form.is_valid(), events_valid(request, events),
                    rows_valid(request, [*formsets.values(), *relations])]):
            return self.show(request, fond, form, events, formsets, relations)

        fond = form.save()
        for rows in formsets.values():
            if rows.is_valid():  # non lo è se manca dalla richiesta: non si tocca
                rows.save()
        for rows in relations:
            rows.save_rows(fond)
        save_events(events, fond)
        return redirect('archive:fond_detail', pk=fond.pk)


class FondCreateView(FondFormView):
    """Creazione di un nuovo fondo con tutte le estensioni."""

    def get(self, request, *args, **kwargs):
        return super().get(request, None)

    def post(self, request, *args, **kwargs):
        return super().post(request, None)


class FondUpdateView(FondFormView):
    """Modifica di un fondo esistente con tutte le estensioni."""


class FondDeleteView(DeleteView):
    model = Fond
    template_name = 'archive/fond_confirm_delete.html'
    success_url = reverse_lazy('archive:fond_list')

