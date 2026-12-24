"""
Select2 widgets per l'autocomplete delle relazioni.

Ogni widget estende ModelSelect2Widget di django-select2,
che gestisce automaticamente le chiamate AJAX per la ricerca.
"""

from django import forms
from django.db.models import F, OuterRef, Q, Subquery
from django.db.models.functions import Lower
from django_select2.forms import ModelSelect2Widget

from archimista_python.archive.models import (
    Fond, Creator, Custodian, Project, Source, Institution,
    Heading, Anagraphic, DocumentForm, Unit, Classification,
    CreatorName, CustodianName,
)


class SearchSelect(ModelSelect2Widget):
    """
    Menu con ricerca che si apre sull'elenco completo, come in Archimista Ruby: chi non ricorda
    un nome lo trova scorrendo. Le voci arrivano a gruppi di 25, quindi vale anche per elenchi lunghi.
    """
    ordering = ['name']

    def build_attrs(self, base_attrs, extra_attrs=None):
        return super().build_attrs({'data-minimum-input-length': 0, **base_attrs}, extra_attrs)

    def search(self, queryset, term):
        """Voci che contengono il testo scritto."""
        return super().filter_queryset(None, term, queryset)

    def filter_queryset(self, request, term, queryset=None, **dependent_fields):
        if queryset is None:
            queryset = self.get_queryset()
        if term:
            queryset = self.search(queryset, term)
        order = [Lower(o) if isinstance(o, str) else o for o in self.ordering]
        return queryset.order_by(*order, 'pk')


def preferred_name(model, owner):
    """Denominazione principale, per ordinare produttori e conservatori."""
    return Lower(Subquery(model.objects.filter(**{owner: OuterRef('pk'), 'preferred': True}).values('name')[:1]))


class TextileArea(forms.Textarea):
    """Testo in formato Textile, con l'editor visuale (partials/_textile_editor.html nella pagina)."""
    def __init__(self, rows=3):
        super().__init__(attrs={'rows': rows, 'class': 'form-control textile'})


def dated(name, obj):
    """Nome seguito dalla datazione principale, per distinguere gli omonimi."""
    event = obj.preferred_event or obj.events.order_by('order_date').first()
    date = event.full_display_date if event else ''
    return f'{name} ({date})' if date else name


class FondSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Fondi."""
    model = Fond
    search_fields = ['name__icontains']

    def label_from_instance(self, obj):
        return dated(obj.name or f'Fondo #{obj.pk}', obj)


class ProjectSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Progetti."""
    model = Project
    search_fields = ['name__icontains']

    def label_from_instance(self, obj):
        return obj.name or f'Progetto #{obj.pk}'


class CreatorSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Soggetti produttori."""
    model = Creator
    # Search fields on the Creator model itself
    search_fields = ['residence__icontains']

    def get_queryset(self):
        qs = super().get_queryset()
        # Prefetch preferred name for display
        return qs.prefetch_related('creator_names')

    def label_from_instance(self, obj):
        return dated(obj.display_name or f'Soggetto #{obj.pk}', obj)

    @property
    def ordering(self):
        return [preferred_name(CreatorName, 'creator')]

    def search(self, queryset, term):
        names = CreatorName.objects.filter(preferred=True).filter(
            Q(name__icontains=term) | Q(first_name__icontains=term) | Q(last_name__icontains=term))
        return queryset.filter(pk__in=names.values('creator_id'))


class CustodianSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Soggetti conservatori."""
    model = Custodian
    search_fields = ['contact_person__icontains']

    def get_queryset(self):
        return super().get_queryset().prefetch_related('custodian_names')

    def label_from_instance(self, obj):
        pn = obj.custodian_names.filter(preferred=True).first()
        return pn.name if pn else f'Conservatore #{obj.pk}'

    @property
    def ordering(self):
        return [preferred_name(CustodianName, 'custodian')]

    def search(self, queryset, term):
        names = CustodianName.objects.filter(preferred=True, name__icontains=term)
        return queryset.filter(pk__in=names.values('custodian_id'))


class SourceSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Fonti."""
    model = Source
    ordering = ['short_title', 'title']
    search_fields = ['short_title__icontains', 'title__icontains', 'author__icontains']

    def label_from_instance(self, obj):
        text = ', '.join(part for part in (obj.author, obj.title) if part)
        # la sigla identifica la fonte, come in Ruby
        return ' - '.join(part for part in (obj.short_title, text) if part) or f'Fonte #{obj.pk}'


class InstitutionSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Istituzioni."""
    model = Institution
    search_fields = ['name__icontains']

    def label_from_instance(self, obj):
        return obj.name or f'Istituzione #{obj.pk}'


class HeadingSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Voci di indice."""
    model = Heading
    search_fields = ['name__icontains']

    def label_from_instance(self, obj):
        return obj.name or f'Voce #{obj.pk}'


class AnagraphicSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Anagrafiche."""
    model = Anagraphic
    ordering = ['surname', 'name']
    search_fields = ['name__icontains', 'surname__icontains']

    def label_from_instance(self, obj):
        parts = []
        if obj.surname:
            parts.append(obj.surname)
        if obj.name:
            parts.append(obj.name)
        return ', '.join(parts) if parts else f'Anagrafica #{obj.pk}'


class DocumentFormSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Forme documentarie."""
    model = DocumentForm
    search_fields = ['name__icontains']

    def label_from_instance(self, obj):
        return obj.name or f'Forma documentaria #{obj.pk}'


class UnitSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Unità archivistiche."""
    model = Unit
    ordering = [F('sequence_number'), 'title']
    search_fields = ['title__icontains', 'reference_number__icontains']

    def label_from_instance(self, obj):
        parts = []
        if obj.reference_number:
            parts.append(obj.reference_number)
        if obj.title:
            parts.append(obj.title)
        return ' — '.join(parts) if parts else f'Unità #{obj.pk}'


class ClassificationSelect2Widget(SearchSelect):
    """Widget Select2 per la selezione di Classificazioni (Titolario)."""
    model = Classification
    ordering = ['code', 'name']
    search_fields = ['code__icontains', 'name__icontains']

    def label_from_instance(self, obj):
        return f'{obj.code} — {obj.name}' if obj.code else (obj.name or f'Classificazione #{obj.pk}')
