"""Duplica: chiede che cosa cambia, crea la copia e la apre in modifica."""

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import View

from archimista_python.archive.duplicate import duplicate_fond, duplicate_unit
from archimista_python.archive.models import Fond, Unit


class DuplicateForm(forms.ModelForm):
    children = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}))
    required_field = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.required_field].required = True

    def changes(self):
        return {name: self.cleaned_data[name] for name in self._meta.fields}


class UnitDuplicateForm(DuplicateForm):
    required_field = 'title'

    class Meta:
        model = Unit
        fields = ['title', 'reference_number', 'tmp_reference_number', 'tmp_reference_string']
        labels = {
            'title': 'Titolo', 'reference_number': 'Segnatura definitiva',
            'tmp_reference_number': 'Segnatura provvisoria - numero',
            'tmp_reference_string': 'Segnatura provvisoria - testo',
        }
        widgets = {
            'title': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'reference_number': forms.TextInput(attrs={'class': 'form-control'}),
            'tmp_reference_number': forms.NumberInput(attrs={'class': 'form-control'}),
            'tmp_reference_string': forms.TextInput(attrs={'class': 'form-control'}),
        }


class FondDuplicateForm(DuplicateForm):
    required_field = 'name'

    class Meta:
        model = Fond
        fields = ['name']
        labels = {'name': 'Denominazione'}
        widgets = {'name': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class DuplicateView(View):
    model = form_class = kind = None

    def show(self, request, record, form):
        return render(request, 'archive/duplicate.html', {
            'record': record, 'form': form, 'kind': self.kind, **self.extra(record)})

    def get(self, request, pk):
        record = get_object_or_404(self.model, pk=pk)
        return self.show(request, record, self.form_class(instance=record))

    def post(self, request, pk):
        # il form scrive i valori nuovi nella sua istanza: l'originale si rilegge
        form = self.form_class(request.POST, instance=get_object_or_404(self.model, pk=pk))
        record = self.model.objects.get(pk=pk)
        if not form.is_valid():
            return self.show(request, record, form)
        new = self.copy(record, children=form.cleaned_data['children'], **form.changes())
        messages.success(request, 'Copia creata: è questa. Modifica quello che cambia e salva.')
        return redirect(f'archive:{self.kind}_update', pk=new.pk)


class UnitDuplicateView(DuplicateView):
    model, form_class, kind = Unit, UnitDuplicateForm, 'unit'
    copy = staticmethod(duplicate_unit)

    def extra(self, unit):
        # segnature già usate in tutto il complesso, dalla radice in giù
        fonds = unit.fond.root.subtree_ids if unit.fond else []
        rows = Unit.objects.filter(fond_id__in=fonds).values_list(
            'reference_number', 'tmp_reference_number', 'tmp_reference_string')
        return {
            'has_children': unit.children.exists(),
            'used': {
                'final': sorted({r[0].strip() for r in rows if r[0] and r[0].strip()}),
                'temporary': sorted({f"{'' if n is None else n}|{(s or '').strip()}" for _, n, s in rows
                                     if n is not None or (s or '').strip()}),
            },
        }


class FondDuplicateView(DuplicateView):
    model, form_class, kind = Fond, FondDuplicateForm, 'fond'
    copy = staticmethod(duplicate_fond)

    def extra(self, fond):
        return {'has_children': fond.children.filter(trashed=False).exists()}
