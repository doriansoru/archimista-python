from django.shortcuts import get_object_or_404, render, redirect
from django.views import View
from django.views.generic import ListView, DeleteView
from django.urls import reverse_lazy
from django.db import transaction, models
from django.contrib import messages

from archimista_python.archive.models import Source, SourceType, SourceUrl
from archimista_python.archive.forms.source import (
    SourceForm, SourceUrlFormSet,
)
from archimista_python.archive.forms.relations import SOURCE_RELATIONS
from archimista_python.archive.forms.rows import rows_valid


class SourceListView(ListView):
    model = Source
    template_name = 'archive/source_list.html'
    context_object_name = 'sources'
    paginate_by = 50
    ordering = ['short_title']

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                models.Q(short_title__icontains=q) |
                models.Q(title__icontains=q) |
                models.Q(author__icontains=q)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        return context


class SourceDetailView(View):
    """Detail view per Source — mostra TUTTI i campi del form Ruby."""

    def get(self, request, pk):
        source = Source.objects.get(pk=pk)
        source_urls = source.source_urls.all()
        rel_fonds = source.rel_fond_sources.select_related('fond').all()
        rel_creators = source.rel_creator_sources.select_related('creator').all()
        rel_custodians = source.rel_custodian_sources.select_related('custodian').all()

        return render(request, 'archive/source_detail.html', {
            'source': source,
            'source_urls': source_urls,
            'rel_fonds': rel_fonds,
            'rel_creators': rel_creators,
            'rel_custodians': rel_custodians,
        })


class SourceFormView(View):
    """Creazione e modifica di una fonte, con le relazioni verso le altre schede."""
    template_name = 'archive/source_form.html'

    def show(self, request, form, url_formset, relations, type_code):
        source = form.instance
        return render(request, self.template_name, {
            'form': form,
            'url_formset': url_formset,
            'relation_formsets': relations,
            'action': 'Modifica fonte' if source.pk else 'Nuova fonte',
            'source': source if source.pk else None,
            'source_type_code': type_code,
            'source_subtypes': _get_all_subtypes(),
        })

    @staticmethod
    def form(source, type_code, data=None, **kwargs):
        return SourceForm(data, instance=source, source_types=_get_source_types(),
                          source_subtypes=_get_source_subtypes(type_code), **kwargs)

    def get(self, request, pk=None):
        source = get_object_or_404(Source, pk=pk) if pk else Source()
        type_code = int(source.source_type_code or request.GET.get('type') or 1)
        return self.show(request, self.form(source, type_code, initial={} if pk else {'source_type_code': type_code}),
                         SourceUrlFormSet(instance=source, prefix='url'),
                         [rows(instance=source) for rows in SOURCE_RELATIONS], type_code)

    def post(self, request, pk=None):
        source = get_object_or_404(Source, pk=pk) if pk else Source()
        type_code = int(request.POST.get('source_type_code') or 1)
        form = self.form(source, type_code, request.POST)
        url_formset = SourceUrlFormSet(request.POST, instance=source, prefix='url')
        relations = [rows(request.POST, instance=source) for rows in SOURCE_RELATIONS]
        if not all([form.is_valid(), url_formset.is_valid(), rows_valid(request, relations)]):
            return self.show(request, form, url_formset, relations, type_code)
        with transaction.atomic():
            source = form.save()
            url_formset.save()
            for rows in relations:
                rows.save_rows(source)
        messages.success(request, 'Scheda aggiornata' if pk else 'Scheda creata')
        return redirect('archive:source_edit', pk=source.pk)


class SourceCreateView(SourceFormView):
    pass


class SourceUpdateView(SourceFormView):
    pass


class SourceDeleteView(DeleteView):
    model = Source
    template_name = 'archive/source_confirm_delete.html'
    success_url = reverse_lazy('archive:source_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Scheda eliminata')
        return super().delete(request, *args, **kwargs)


# --- Helper ---

def _get_source_types():
    """Restituisce le tipologie root (come SourceType.roots in Ruby)."""
    return list(SourceType.objects.filter(parent_code__isnull=True).order_by('position'))


def _get_source_subtypes(parent_code):
    """Restituisce le sottotipologie per un tipo (come SourceType.subtypes_of in Ruby)."""
    return list(SourceType.objects.filter(parent_code=parent_code).order_by('position'))


def _get_all_subtypes():
    """Restituisce TUTTE le sottotipologie come dict {parent_code: [(code, name), ...]}."""
    all_subtypes = SourceType.objects.filter(parent_code__isnull=False).order_by('position')
    result = {}
    for st in all_subtypes:
        result.setdefault(st.parent_code, []).append((st.code, st.source_type))
    return result
