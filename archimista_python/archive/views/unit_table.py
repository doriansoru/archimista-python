from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.decorators.http import require_http_methods, require_POST

from archimista_python.archive import unit_table
from archimista_python.archive.forms import event_formset, save_events
from archimista_python.archive.make_room import CLOSE, MOVE, OPEN, Plan, empty_places, mark_empty_places
from archimista_python.archive.models import Fond, Unit, UserProfile
from archimista_python.archive.report_lists import UnitList, date, prefetch
from archimista_python.archive.unit_order import CRITERIA

PER_PAGE = 200
MAX_NUMBER = 2_000_000_000


def table_url(request, fond):
    return reverse('archive:fond_units_edit', args=[fond.pk]) + ('?subtree=1' if request.POST.get('subtree') else '')


class FondUnitsTableView(View):
    """Unità del complesso in tabella, con le celle modificabili. POST: scelta delle colonne."""

    def get(self, request, pk):
        fond = get_object_or_404(Fond, pk=pk)
        profile = UserProfile.objects.filter(user=request.user).first()
        names = (profile.report_settings.get('unit_table') if profile else None) or unit_table.DEFAULT
        columns = unit_table.columns(names)
        subtree = bool(request.GET.get('subtree'))
        units = UnitList(fond, subtree)
        page = Paginator(units.units, PER_PAGE).get_page(request.GET.get('page'))
        prefetch(page.object_list, 'events', 'sc2_card')
        # con i livelli inferiori ogni complesso ha i suoi numeri: i posti vuoti si vedono livello per livello
        places = {} if subtree else {r['unit'].pk: r['empty'] for r in mark_empty_places([{'unit': u} for u in units.units])}
        return render(request, 'archive/fond_units_table.html', {
            'fond': fond, 'columns': columns, 'subtree': subtree, 'page': page,
            'has_children': fond.children.filter(trashed=False).exists(),
            'rows': [{'unit': u, 'number': units.numbers[u.pk], 'empty': places.get(u.pk), 'fond': units.names[u.fond_id],
                      'cells': unit_table.cells(u, columns)} for u in page.object_list],
            'all_columns': [(name, column[0], name in names) for name, column in unit_table.COLUMNS.items()],
            'unit_types': unit_table.choices('unit_type'), 'order_criteria': CRITERIA.items(),
        })

    def post(self, request, pk):
        fond = get_object_or_404(Fond, pk=pk)
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.report_settings['unit_table'] = [n for n in request.POST.getlist('column') if n in unit_table.COLUMNS]
        profile.save(update_fields=['report_settings'])
        return redirect(table_url(request, fond))


@require_POST
def unit_cell_update(request, pk):
    unit = Unit.objects.filter(pk=pk).first()
    if unit is None:
        return JsonResponse({'error': "L'unità non esiste più."}, status=404)
    name = request.POST.get('field', '')
    error = unit_table.write(unit, name, request.POST.get('value', ''))
    if error:
        return JsonResponse({'error': error}, status=400)
    return JsonResponse({'value': unit_table.value_of(unit, name)})


@require_http_methods(['GET', 'POST'])
@transaction.atomic
def unit_dates_update(request, pk):
    """Estremi cronologici di un'unità, nella finestra della tabella. GET: la maschera; POST: salva."""
    unit = Unit.objects.filter(pk=pk).first()
    if unit is None:
        return JsonResponse({'error': "L'unità non esiste più."}, status=404)
    if request.method == 'GET':
        return render(request, 'archive/partials/_unit_dates.html', {'unit': unit, 'event_formset': event_formset('unit', unit)})
    formset = event_formset('unit', unit, request.POST)
    if not formset.is_bound:
        return JsonResponse({'error': 'Dati mancanti.'}, status=400)
    if not formset.is_valid():
        errors = [e for form in formset.forms for group in form.errors.values() for e in group]
        return JsonResponse({'error': ' '.join([*errors, *formset.non_form_errors()])}, status=400)
    save_events(formset, unit)
    unit.save(update_fields=['updated_by', 'updated_at'])
    return JsonResponse({'value': date(Unit.objects.get(pk=pk))})


class AddForm(forms.Form):
    count = forms.IntegerField(label='Quante unità', min_value=1, max_value=200)
    title = forms.CharField(label='Titolo')
    unit_type = forms.CharField(required=False)
    number = forms.IntegerField(label='Segnatura provvisoria', required=False, min_value=0, max_value=MAX_NUMBER)


class RoomForm(forms.Form):
    """Le scelte di "Fai posto"; da `after` (l'unità che precede, o START) ricava il numero."""
    START = 'start'

    action = forms.ChoiceField(label='Che cosa fare', choices=[(MOVE, ''), (OPEN, ''), (CLOSE, '')])
    unit = forms.ModelChoiceField(label='Quale unità', queryset=Unit.objects.none(), required=False)
    after = forms.CharField(label='Subito dopo', required=False)
    number = forms.IntegerField(label='Posto vuoto', required=False, min_value=0, max_value=MAX_NUMBER)
    codes = forms.BooleanField(required=False)

    def __init__(self, fond, data):
        super().__init__(data)
        self.fields['unit'].queryset = self.units = Unit.objects.filter(fond=fond)

    def clean(self):
        data = super().clean()
        action, unit = data.get('action'), data.get('unit')
        if action == CLOSE:
            if data.get('number') is None and 'number' not in self.errors:
                self.add_error('number', 'scegli quale.')
        elif action:
            if action == MOVE and not unit and 'unit' not in self.errors:
                self.add_error('unit', 'scegli quella da spostare.')
            data['number'] = self._number(data.get('after', ''), unit if action == MOVE else None)
        if action != MOVE:
            data['unit'] = None
        data.pop('after', None)
        return data

    def _number(self, after, unit):
        numbered = self.units.filter(tmp_reference_number__isnull=False)
        if after == self.START:
            first = numbered.order_by('tmp_reference_number').first()
            return first.tmp_reference_number if first else 1
        previous = numbered.filter(pk=after).first() if after.isdecimal() else None
        if previous is None:
            self.add_error('after', "scegli l'unità che viene prima.")
        elif previous == unit:
            self.add_error('after', "è la stessa unità da spostare.")
        else:
            number, old = previous.tmp_reference_number, unit.tmp_reference_number if unit else None
            # andando avanti, l'unità prende il posto di quella scelta, che torna indietro di uno
            return number if old is not None and old < number else number + 1


def _refuse(request, form):
    for name, errors in form.errors.items():
        label = f'{form.fields[name].label}: ' if name in form.fields else ''
        messages.error(request, label + ' '.join(errors))


@require_POST
def fond_units_create(request, pk):
    fond, form = get_object_or_404(Fond, pk=pk), AddForm(request.POST)
    if form.is_valid():
        unit_table.add_units(fond, **form.cleaned_data)
        messages.success(request, f"Unità aggiunte in fondo: {form.cleaned_data['count']}.")
    else:
        _refuse(request, form)
    return redirect(table_url(request, fond))


class FondMakeRoomView(View):
    """Fai posto. GET: le scelte e, se sono complete, l'anteprima; POST: applica quello che si è visto."""

    def get(self, request, pk):
        return self._page(request, get_object_or_404(Fond, pk=pk), request.GET)

    @transaction.atomic
    def post(self, request, pk):
        fond, data = get_object_or_404(Fond, pk=pk), request.POST
        form = RoomForm(fond, data)
        if not form.is_valid():
            return self._page(request, fond, data)
        plan = Plan(fond, **form.cleaned_data)
        if plan.error:
            return self._page(request, fond, data)
        if plan.token != data.get('token'):
            return self._page(request, fond, data, ["Intanto le unità sono cambiate: ricontrolla l'anteprima."])
        plan.apply()
        others, number = len(plan.changes) - (plan.action == MOVE), plan.number
        done = {MOVE: f'Unità spostata al numero {number}. Altre unità che hanno cambiato numero: {others}.',
                OPEN: f'Il numero {number} è libero. Unità avanzate di uno: {others}.',
                CLOSE: f'Il posto vuoto {number} è chiuso. Unità tornate indietro di uno: {others}.'}
        messages.success(request, done[plan.action])
        return redirect(self._result(fond, data, plan))

    def _result(self, fond, data, plan):
        """L'elenco, sulla riga dell'unità spostata o del posto vuoto."""
        url = self._back(fond, data)
        if plan.action == CLOSE:
            return url
        shown = plan.moved or min((u for u, _ in plan.changes), key=lambda u: u.tmp_reference_number)
        if data.get('table'):
            ids = [u.pk for u in UnitList(fond, bool(data.get('subtree'))).units]
            url += f"{'&' if '?' in url else '?'}page={ids.index(shown.pk) // PER_PAGE + 1}"
        return url + (f'#unita-{shown.pk}' if plan.moved else f'#posto-{plan.number}')

    @staticmethod
    def _back(fond, data):
        if not data.get('table'):
            return reverse('archive:fond_detail', args=[fond.pk])
        return reverse('archive:fond_units_edit', args=[fond.pk]) + ('?subtree=1' if data.get('subtree') else '')

    def _page(self, request, fond, data, errors=()):
        errors, plan, form = list(errors), None, RoomForm(fond, data)
        if 'after' in data or 'number' in data:  # altrimenti la pagina è appena stata aperta
            if form.is_valid():
                plan = Plan(fond, **form.cleaned_data)
                if plan.error:
                    errors, plan = [plan.error], None
            else:
                errors += [f'{form.fields[name].label}: {" ".join(texts)}' for name, texts in form.errors.items()]
        action, unit = data.get('action'), data.get('unit', '')
        units = list(Unit.objects.filter(fond=fond).order_by(F('tmp_reference_number').asc(nulls_last=True), 'position', 'pk'))
        return render(request, 'archive/fond_make_room.html', {
            'fond': fond, 'errors': errors, 'plan': plan, 'rows': plan.rows() if plan else [],
            'units': units, 'empty': empty_places(units), 'after': data.get('after', ''),
            'action': action if action in (MOVE, OPEN, CLOSE) else MOVE,
            'chosen': int(unit) if unit.isdecimal() else None, 'number': data.get('number', ''),
            'codes': bool(data.get('codes')), 'table': bool(data.get('table')), 'subtree': bool(data.get('subtree')),
            'back': self._back(fond, data),
        })


@require_POST
def fond_units_delete(request, pk):
    fond = get_object_or_404(Fond, pk=pk)
    ids = [i for i in request.POST.getlist('unit') if i.isdigit()]
    units = Unit.objects.filter(pk__in=ids, fond_id__in=fond.subtree_ids)
    before = Unit.objects.count()
    units.delete()
    messages.success(request, f'Unità eliminate, sottounità comprese: {before - Unit.objects.count()}.')
    return redirect(table_url(request, fond))
