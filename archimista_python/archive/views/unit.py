from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import DetailView, DeleteView, View
from django.urls import reverse_lazy
from django.db import transaction
from django.utils import timezone
from django.db import models
from django.contrib.contenttypes.models import ContentType
from archimista_python.archive.views.errors import json_error
from archimista_python.archive.forms import events_valid
from archimista_python.archive.forms.rows import rows_valid
from archimista_python.archive.models import Unit, Event
from archimista_python.archive.forms import UnitForm
from archimista_python.archive.unit_order import place_by_number
from archimista_python.archive.views.fond import unit_rows
from archimista_python.archive.views.unit_formsets import (
    UnitExtensionsHandler,
    EventHandler,
    SpecialCardsHandler,
    ICCDHandler,
    build_unit_context,
)


def neighbours(unit):
    """Unità precedente e successiva, nello stesso ordine dell'elenco nella pagina del complesso."""
    units = [row['unit'] for row in unit_rows(unit.fond)] if unit.fond_id else []
    if unit not in units:  # maschera con errori: il complesso scelto può non essere quello salvato
        return {}
    i = units.index(unit)
    return {
        'previous_unit': units[i - 1] if i else None,
        'next_unit': units[i + 1] if i + 1 < len(units) else None,
        'unit_number': i + 1, 'unit_total': len(units),
    }


def saved(request, unit):
    """Dopo il salvataggio la maschera resta aperta sulla stessa unità, con l'ora accanto a Salva."""
    request.session['unit_saved'] = [unit.pk, timezone.localtime().strftime('%H:%M')]
    return redirect('archive:unit_update', pk=unit.pk)


class UnitCreateView(View):
    """Vista per creare nuova unità con tutte le schede specialistiche.

    Orchestratore: delega la gestione dei form e formset agli handler.
    """
    template_name = 'archive/unit_form.html'

    def get(self, request, *args, **kwargs):
        fond_id = request.GET.get('fond_id') or request.GET.get('fond')
        parent_id = request.GET.get('parent_id')

        initial = {}
        if fond_id:
            initial['fond'] = fond_id
        if parent_id:
            initial['parent'] = parent_id
        if request.GET.get('place', '').isdecimal():  # "Aggiungi qui", da un posto vuoto
            initial['tmp_reference_number'] = request.GET['place']
        unit_form = UnitForm(initial=initial)

        # Build all formsets via handlers
        extensions = UnitExtensionsHandler.build_formsets()
        event_formset = EventHandler.build_formset()
        cards = SpecialCardsHandler.build()
        iccd_form, iccd_tech_form = ICCDHandler.build_forms()
        iccd_formsets = ICCDHandler.build_formsets()

        context = build_unit_context(
            unit=None,
            unit_form=unit_form,
            extensions=extensions,
            event_formset=event_formset,
            cards=cards,
            iccd_form=iccd_form,
            iccd_tech_form=iccd_tech_form,
            iccd_formsets=iccd_formsets,
        )

        return render(request, self.template_name, context)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        unit_form = UnitForm(request.POST)

        # Build all formsets from POST data
        extensions = UnitExtensionsHandler.build_formsets(post_data=request.POST)
        event_formset = EventHandler.build_formset(post_data=request.POST)
        cards = SpecialCardsHandler.build(post_data=request.POST)
        iccd_form, iccd_tech_form = ICCDHandler.build_forms(post_data=request.POST)
        iccd_formsets = ICCDHandler.build_formsets(post_data=request.POST)

        iccd_valid = ICCDHandler.is_valid(iccd_form, iccd_tech_form, iccd_formsets)
        dates_valid = events_valid(request, event_formset)
        cards_valid = SpecialCardsHandler.is_valid(cards)
        rows_ok = rows_valid(request, extensions.values())
        if unit_form.is_valid() and iccd_valid and dates_valid and cards_valid and rows_ok:
            unit = unit_form.save()

            # Delegate saving to handlers
            UnitExtensionsHandler.save_all(unit, extensions)
            EventHandler.save_all(unit, event_formset)
            SpecialCardsHandler.save_all(unit, cards, 'sc2_tsk' in unit_form.changed_data)
            ICCDHandler.save_all(unit, iccd_form, iccd_tech_form, iccd_formsets)

            if unit.fond and request.GET.get('place'):
                place_by_number(unit)
            return saved(request, unit)

        # Errors: re-present form with all formsets
        context = build_unit_context(
            unit=None,
            unit_form=unit_form,
            extensions=extensions,
            event_formset=event_formset,
            cards=cards,
            iccd_form=iccd_form,
            iccd_tech_form=iccd_tech_form,
            iccd_formsets=iccd_formsets,
        )
        return render(request, self.template_name, context)


class UnitUpdateView(View):
    """Vista per modificare unità con tutte le schede specialistiche.

    Orchestratore: delega la gestione dei form e formset agli handler.
    """
    template_name = 'archive/unit_form.html'

    def get(self, request, pk, *args, **kwargs):
        unit = get_object_or_404(Unit, pk=pk)
        unit_form = UnitForm(instance=unit)

        # Build all formsets with existing instance
        extensions = UnitExtensionsHandler.build_formsets(instance=unit)
        event_formset = EventHandler.build_formset(instance=unit)
        cards = SpecialCardsHandler.build(instance=unit)
        iccd_form, iccd_tech_form = ICCDHandler.build_forms(
            iccd_instance=getattr(unit, 'iccd_card', None),
            iccd_tech_instance=getattr(unit, 'iccd_tech_spec', None),
        )
        iccd_formsets = ICCDHandler.build_formsets(
            iccd_instance=getattr(unit, 'iccd_card', None),
            unit_instance=unit,
        )

        context = build_unit_context(
            unit=unit,
            unit_form=unit_form,
            extensions=extensions,
            event_formset=event_formset,
            cards=cards,
            iccd_form=iccd_form,
            iccd_tech_form=iccd_tech_form,
            iccd_formsets=iccd_formsets,
        )

        context.update(neighbours(unit))
        if request.session.get('unit_saved', [None])[0] == unit.pk:
            context['saved_at'] = request.session.pop('unit_saved')[1]

        return render(request, self.template_name, context)

    @transaction.atomic
    def post(self, request, pk, *args, **kwargs):
        unit = get_object_or_404(Unit, pk=pk)
        unit_form = UnitForm(request.POST, instance=unit)

        # Build all formsets from POST data with instance
        iccd = getattr(unit, 'iccd_card', None)

        extensions = UnitExtensionsHandler.build_formsets(post_data=request.POST, instance=unit)
        event_formset = EventHandler.build_formset(post_data=request.POST, instance=unit)
        cards = SpecialCardsHandler.build(post_data=request.POST, instance=unit)
        iccd_form, iccd_tech_form = ICCDHandler.build_forms(
            post_data=request.POST,
            iccd_instance=iccd,
            iccd_tech_instance=getattr(unit, 'iccd_tech_spec', None),
        )
        iccd_formsets = ICCDHandler.build_formsets(
            post_data=request.POST,
            iccd_instance=iccd,
            unit_instance=unit,
        )

        iccd_valid = ICCDHandler.is_valid(iccd_form, iccd_tech_form, iccd_formsets)
        dates_valid = events_valid(request, event_formset)
        cards_valid = SpecialCardsHandler.is_valid(cards)
        rows_ok = rows_valid(request, extensions.values())
        if unit_form.is_valid() and iccd_valid and dates_valid and cards_valid and rows_ok:
            unit = unit_form.save()

            # Delegate saving to handlers
            UnitExtensionsHandler.save_all(unit, extensions)
            EventHandler.save_all(unit, event_formset)
            SpecialCardsHandler.save_all(unit, cards, 'sc2_tsk' in unit_form.changed_data)
            ICCDHandler.save_all(unit, iccd_form, iccd_tech_form, iccd_formsets)

            return saved(request, unit)

        # Errors: re-present form with all formsets
        context = build_unit_context(
            unit=unit,
            unit_form=unit_form,
            extensions=extensions,
            event_formset=event_formset,
            cards=cards,
            iccd_form=iccd_form,
            iccd_tech_form=iccd_tech_form,
            iccd_formsets=iccd_formsets,
        )
        context.update(neighbours(unit))
        return render(request, self.template_name, context)


class UnitDetailView(DetailView):
    model = Unit
    template_name = 'archive/unit_detail.html'
    context_object_name = 'unit'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['events'] = Event.objects.filter(
            content_type=ContentType.objects.get_for_model(self.object),
            object_id=self.object.pk
        ).order_by('order_date')
        context.update(SpecialCardsHandler.describe(self.object))
        context.update(neighbours(self.object))
        return context

class UnitDeleteView(DeleteView):
    model = Unit
    template_name = 'archive/unit_confirm_delete.html'

    def get_success_url(self):
        fond_id = self.object.fond_id
        if fond_id:
            return reverse_lazy('archive:fond_detail', kwargs={'pk': fond_id})
        return reverse_lazy('archive:fond_list')


# =============================================================================
# Classificazione di massa (porting da Ruby units_controller.rb classify)
# =============================================================================

from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
import json


@require_http_methods(["PUT", "POST"])
def units_classify(request):
    """Sposta le unità selezionate sotto un nuovo fondo.
    Ruby: PUT /units/classify con record_ids[] e new_fond_id
    """
    try:
        data = json.loads(request.body) if request.body else request.POST
        record_ids = data.get('record_ids', [])
        new_fond_id = data.get('new_fond_id')

        if not record_ids:
            return JsonResponse({'status': 'error', 'message': 'Nessuna unità selezionata'}, status=400)

        if not new_fond_id:
            return JsonResponse({'status': 'error', 'message': 'Nessun fondo di destinazione'}, status=400)

        # Verifica che il fondo di destinazione esista
        from archimista_python.archive.models import Fond
        new_fond = get_object_or_404(Fond, pk=new_fond_id)

        with transaction.atomic():
            # Sposta le unità
            units = Unit.objects.filter(pk__in=record_ids)
            count = units.count()

            if count == 0:
                return JsonResponse({'status': 'error', 'message': 'Nessuna unità trovata'}, status=404)

            # Aggiorna il fond_id e ricalcola le posizioni
            max_pos = Unit.objects.filter(fond_id=new_fond_id).aggregate(
                models.Max('position')
            )['position__max'] or 0

            for i, unit in enumerate(units):
                unit.fond_id = new_fond_id
                unit.position = max_pos + i + 1
                unit.save(update_fields=['fond_id', 'position'])

        return JsonResponse({
            'status': 'success',
            'message': f'{count} unità classificate sotto "{new_fond.name}"'
        })

    except Exception as e:
        return json_error(e)


# =============================================================================
# Modifica livello unità (porting da Ruby units_controller.rb: move, move_up, move_down)
# =============================================================================

def unit_move(request, pk):
    """Mostra il modale 'Modifica livello' per spostare un'unità su/giù nella gerarchia.
    Ruby: GET /units/:id/move
    """
    unit = get_object_or_404(Unit, pk=pk)

    # Fratelli stessi livello (stesso genitore, stesso fondo, escluso self)
    siblings = Unit.objects.filter(
        parent_id=unit.parent_id,
        fond_id=unit.fond_id
    ).exclude(pk=unit.pk).order_by('position')

    # Calcola numero di visualizzazione (semplificato: uso reference_number o posizione)
    display_seq = unit.reference_number or f"#{unit.position}"

    # Determina i livelli
    level_names = {0: 'Unità', 1: 'Sottounità', 2: 'Sottosottounità'}
    current_level = level_names.get(unit.ancestry_depth or 0, 'Unità')
    up_level = level_names.get((unit.ancestry_depth or 1) - 1, 'Unità')
    down_level = level_names.get((unit.ancestry_depth or 0) + 1, 'Sottosottounità')

    return render(request, 'archive/unit_move.html', {
        'unit': unit,
        'siblings': siblings,
        'display_seq': display_seq,
        'current_level': current_level,
        'up_level': up_level,
        'down_level': down_level,
    })


@require_http_methods(["POST"])
def unit_move_up(request, pk):
    """Sposta l'unità al livello del genitore (promozione).
    Ruby: POST /units/:id/move_up
    """
    unit = get_object_or_404(Unit, pk=pk)

    if unit.is_root_unit():
        return redirect('archive:unit_detail', pk=pk)

    old_parent = unit.parent

    # Ancestry del genitore del genitore (nonno)
    if old_parent:
        unit.ancestry = old_parent.ancestry or ''
        unit.ancestry_depth = (old_parent.ancestry_depth or 0) - 1 if old_parent.ancestry_depth else 0
        unit.parent = old_parent.parent
    else:
        unit.ancestry = None
        unit.ancestry_depth = 0
        unit.parent = None

    # Posizione: ultima tra i nuovi fratelli
    if unit.ancestry:
        max_pos = Unit.objects.filter(
            ancestry=unit.ancestry,
            fond_id=unit.fond_id
        ).aggregate(models.Max('position'))['position__max'] or 0
    else:
        max_pos = Unit.objects.filter(
            parent__isnull=True,
            fond_id=unit.fond_id
        ).aggregate(models.Max('position'))['position__max'] or 0

    unit.position = max_pos + 1
    unit.save()

    return redirect('archive:unit_detail', pk=pk)


@require_http_methods(["POST"])
def unit_move_down(request, pk):
    """Sposta l'unità sotto un fratello (demozione).
    Ruby: POST /units/:id/move_down con new_parent_id
    """
    unit = get_object_or_404(Unit, pk=pk)
    new_parent_id = request.POST.get('new_parent_id')

    if not new_parent_id:
        return redirect('archive:unit_detail', pk=pk)

    new_parent = get_object_or_404(Unit, pk=new_parent_id)

    # Nuova ancestry
    if new_parent.ancestry:
        unit.ancestry = f"{new_parent.ancestry}/{new_parent.id}"
    else:
        unit.ancestry = str(new_parent.id)

    unit.ancestry_depth = (new_parent.ancestry_depth or 0) + 1
    unit.parent = new_parent

    # Posizione: ultimo figlio del nuovo genitore
    max_pos = Unit.objects.filter(
        parent=new_parent
    ).aggregate(models.Max('position'))['position__max'] or 0
    unit.position = max_pos + 1
    unit.save()

    return redirect('archive:unit_detail', pk=pk)

# API per l'Albero Archivistico
