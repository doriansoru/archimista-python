from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.decorators.http import require_http_methods, require_POST

from archimista_python.archive import unit_table
from archimista_python.archive.forms import event_formset, save_events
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
        return render(request, 'archive/fond_units_table.html', {
            'fond': fond, 'columns': columns, 'subtree': subtree, 'page': page,
            'has_children': fond.children.filter(trashed=False).exists(),
            'rows': [{'unit': u, 'number': units.numbers[u.pk], 'fond': units.names[u.fond_id],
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


class ShiftForm(forms.Form):
    first = forms.IntegerField(label='Da', min_value=0, max_value=MAX_NUMBER)
    last = forms.IntegerField(label='A', required=False, min_value=0, max_value=MAX_NUMBER)
    step = forms.TypedChoiceField(choices=[(1, ''), (-1, '')], coerce=int)

    def clean(self):
        data = super().clean()
        if data.get('last') is not None and data.get('first') is not None and data['last'] < data['first']:
            raise forms.ValidationError('Il numero finale è minore di quello iniziale.')
        if data.get('step') == -1 and data.get('first') == 0:
            raise forms.ValidationError('Lo zero non si può diminuire.')
        return data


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


@require_POST
def fond_units_update_numbers(request, pk):
    fond, form = get_object_or_404(Fond, pk=pk), ShiftForm(request.POST)
    if form.is_valid():
        changed = unit_table.shift_numbers(fond, **form.cleaned_data)
        verb = 'aumentate' if form.cleaned_data['step'] == 1 else 'diminuite'
        messages.success(request, f'Segnature provvisorie {verb} di 1: {changed}.')
    else:
        _refuse(request, form)
    return redirect(table_url(request, fond))


@require_POST
def fond_units_delete(request, pk):
    fond = get_object_or_404(Fond, pk=pk)
    ids = [i for i in request.POST.getlist('unit') if i.isdigit()]
    units = Unit.objects.filter(pk__in=ids, fond_id__in=fond.subtree_ids)
    before = Unit.objects.count()
    units.delete()
    messages.success(request, f'Unità eliminate, sottounità comprese: {before - Unit.objects.count()}.')
    return redirect(table_url(request, fond))
