"""Righe ripetibili delle schede speciali delle unità (SC2, fascicolo personale, edilizia).

Un solo meccanismo per maschera, salvataggio e scheda di dettaglio: ogni gruppo dichiara
titolo, etichette e larghezze; i template sono units/partials/_rows.html e _detail_rows.html.
"""
from datetime import date

from django import forms
from django.contrib import messages
from django.forms import BaseInlineFormSet, inlineformset_factory
from django_select2.forms import Select2Widget

from archimista_python.archive.languages import CHOICES as LANGUAGE_CHOICES
from archimista_python.archive.models import Term
from archimista_python.archive.vocabularies import language_name


def keep_value(field, value, label=None):
    """Aggiunge alle scelte un valore fuori elenco (per esempio importato), per non perderlo."""
    if value and value not in [key for key, _ in field.choices]:
        field.choices = [*field.choices, (value, label or value)]


def term_choices(vocabulary):
    """Voci di un vocabolario per un menu: si registra il valore, si legge l'etichetta."""
    terms = Term.objects.filter(vocabulary__name=vocabulary).order_by('position')
    return [('', '-- Seleziona --'), *((term.term_value, str(term)) for term in terms)]


class KeepingForm(forms.ModelForm):
    """Salvare senza modifiche non cambia i dati.

    - Un campo che la maschera non invia conserva il suo valore, invece di svuotarsi.
    - TERM_FIELDS: campi 'x_term' (menu del vocabolario) accoppiati al testo 'x'. Il menu parte dal
      termine uguale al testo; un testo fuori vocabolario (per esempio importato) si legge nella
      prima voce e resta finché non si sceglie altro.
    - VOCABULARIES: campi di testo scelti da un vocabolario, senza collegamento al termine.
    """
    TERM_FIELDS = ()
    VOCABULARIES = {}  # campo -> vocabolario

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, vocabulary in self.VOCABULARIES.items():
            old = self.fields[name]
            self.fields[name] = forms.ChoiceField(
                required=old.required, label=old.label, choices=term_choices(vocabulary),
                widget=forms.Select(attrs={'class': 'form-select'}))
            keep_value(self.fields[name], getattr(self.instance, name))

    def prepare_terms(self):
        """Da chiamare in __init__ dopo aver impostato i queryset dei menu."""
        self.off_list = {}
        for name in self.TERM_FIELDS if self.instance.pk else []:
            text = getattr(self.instance, name.removesuffix('_term'))
            if text and not getattr(self.instance, f'{name}_id'):
                term = self.fields[name].queryset.filter(term_value=text).first()
                if term:
                    setattr(self.instance, f'{name}_id', term.pk)
                    self.initial[name] = term.pk
                else:
                    self.fields[name].empty_label = f'{text} (fuori elenco)'
                    self.off_list[name] = text

    def _post_clean(self):
        for name, field in self.fields.items():
            if field.widget.value_omitted_from_data(self.data, self.files, self.add_prefix(name)):
                self.cleaned_data.pop(name, None)
        super()._post_clean()

    def save(self, commit=True):
        """Allinea il testo al termine scelto nel menu."""
        instance = super().save(commit=False)
        for name in self.TERM_FIELDS:
            text = name.removesuffix('_term')
            if self.cleaned_data.get(name):
                setattr(instance, text, self.cleaned_data[name].term_value)
            elif name in self.cleaned_data and name in self.changed_data and text not in self.changed_data:
                setattr(instance, text, None)  # voce tolta dal menu
            elif text in self.changed_data and self.cleaned_data.get(text):
                setattr(instance, name, None)
            elif name in self.off_list:
                setattr(instance, text, self.off_list[name])
        if commit:
            instance.save()
            self._save_m2m()
        return instance


class LanguageForm(KeepingForm):
    """Riga con il codice di una lingua, scelta per nome."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['code'] = forms.ChoiceField(
            label='Lingua', widget=Select2Widget(),
            choices=[('', ''), *((code, f'{name} ({code})') for code, name in LANGUAGE_CHOICES)])
        code = self.instance.code
        keep_value(self.fields['code'], code, f'{language_name(code)} ({code})')


class RowForm(forms.ModelForm):
    WIDTHS = {}  # colonne Bootstrap occupate da ogni campo; 4 se non indicato

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # non _meta.fields: Django ci aggiunge la chiave della scheda che contiene la riga
        self.row_names = list(self.fields)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                css = 'form-check-input'
            else:
                css = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            field.widget.attrs.setdefault('class', css)
            field.width = self.WIDTHS.get(name, 4)
        # una riga svuotata si elimina: gli obbligatori contano solo se c'è altro
        self.needed = [name for name in self.row_names if self.fields[name].required]
        for name in self.needed:
            self.fields[name].required = False

    @property
    def row_fields(self):
        return [self[name] for name in self.row_names]

    def is_filled(self):
        values = [self.cleaned_data.get(name) for name in self.row_names]
        return any(v is not None and v is not False and v != '' for v in values)

    def clean(self):
        super().clean()
        for name in self.needed if self.is_filled() else []:
            if not self.cleaned_data.get(name) and name not in self.errors:
                self.add_error(name, 'Campo obbligatorio.')


class RowFormSet(BaseInlineFormSet):
    title = add_label = ''
    children = None  # formset delle righe interne (motivi dell'attribuzione, nomi)

    def __init__(self, data=None, *args, prefix=None, **kwargs):
        prefix = prefix or self.get_default_prefix()
        # un gruppo assente dalla richiesta non viene letto, e quindi neppure svuotato
        if data is not None and f'{prefix}-TOTAL_FORMS' not in data:
            data = None
        super().__init__(data, *args, prefix=prefix, **kwargs)
        # come Ruby: una riga vuota solo se non ce ne sono altre
        self.extra = 0 if self.initial_form_count() else 1

    def get_queryset(self):
        if not hasattr(self, '_queryset'):
            self._queryset = super().get_queryset().order_by('pk')
        return self._queryset

    def add_fields(self, form, index):
        super().add_fields(form, index)
        form.children = self.children and self.children(
            self.data if self.is_bound else None, instance=form.instance,
            prefix=f'{form.prefix}-{self.children.get_default_prefix()}')

    def live_forms(self):
        return [form for form in self.forms if not self._should_delete_form(form)]

    def is_valid(self):
        return super().is_valid() and all(
            form.children.is_valid() for form in self.live_forms() if form.children and form.children.is_bound)

    def is_filled(self):
        return any(form.is_filled() or (form.children and form.children.is_bound and form.children.is_filled())
                   for form in self.live_forms())

    def save_rows(self, parent):
        """Salva le righe scritte ed elimina quelle tolte o svuotate; le altre non si toccano."""
        for form in self.forms if self.is_bound else []:
            if self._should_delete_form(form):
                if form.instance.pk:
                    form.instance.delete()
                continue
            children = form.children if form.children and form.children.is_bound else None
            changed = form.has_changed() or bool(children and children.has_changed())
            filled = form.is_filled() or bool(children and children.is_filled())
            if changed and not filled:
                if form.instance.pk:
                    form.instance.delete()
                continue
            if not changed:
                continue
            if form.has_changed() or not form.instance.pk:
                setattr(form.instance, self.fk.name, parent)
                form.instance.save()
            if children:
                children.save_rows(form.instance)


def row_formset(parent, model, form, title, add_label, children=None, single=False):
    """single: una riga sola, senza il pulsante per aggiungerne (se ce ne sono di più restano)."""
    formset = inlineformset_factory(parent, model, form=form, formset=RowFormSet, extra=1, can_delete=True)
    formset.title, formset.add_label, formset.children, formset.single = title, add_label, children, single
    return formset


LABELS = {
    'name': 'Nome', 'qualifier': 'Qualifica', 'note': 'Note', 'preferred': 'Principale', 'patronymic': 'Patronimico',
    'nickname': 'Soprannome', 'identifier': 'Identificativo', 'identifier_source': 'Fonte dell\'identificativo',
    'other_reference_number': 'Altra segnatura', 'code': 'Tipo', 'url': 'URL', 'owner': 'Possessore',
    'editing_type': 'Tipo di intervento', 'edited_at': 'Data', 'activity': 'Attività',
    'legal_status': 'Condizione giuridica', 'contact': 'Contatto', 'contact_type': 'Tipo di contatto',
    'contact_note': 'Note', 'custodian_building_type': 'Tipologia', 'description': 'Descrizione',
    'address': 'Indirizzo', 'postcode': 'CAP', 'city': 'Comune', 'state': 'Provincia', 'country': 'Nazione',
    'heading': "Voce d'indice", 'source': 'Fonte', 'pages': 'Pagine', 'document_form': 'Forma documentaria',
    'anagraphic': 'Scheda anagrafica', 'fond': 'Complesso archivistico', 'institution': 'Istituzione',
    'related_creator': 'Soggetto produttore', 'association_type': 'Tipo di legame',
}


def label_rows(*formsets):
    """Etichette italiane per i campi delle righe che non ne dichiarano una."""
    for formset in formsets:
        declared = formset.form._meta.labels or {}
        for name, field in formset.form.base_fields.items():
            if name in LABELS and name not in declared:
                field.label = LABELS[name]


ERRORS = {'required': 'campo obbligatorio', 'invalid_choice': 'valore fuori elenco', 'max_length': 'testo troppo lungo'}


def rows_valid(request, formsets):
    """Controlla i gruppi di righe e mostra gli errori in cima alla pagina.

    Un gruppo assente dalla richiesta non si legge e non si salva, quindi non conta come errore.
    """
    valid = True
    for formset in formsets:
        if not formset.is_bound or not formset.management_form.is_valid() or formset.is_valid():
            continue
        valid = False
        for number, form in enumerate(formset.forms, 1):
            for name, errors in form.errors.as_data().items():
                label = form.fields[name].label or form[name].label if name in form.fields else ''
                for error in errors:
                    text = ERRORS.get(error.code) or ' '.join(error.messages)
                    messages.error(request, f'{label or "Riga"} (riga {number}): {text}')
        for error in formset.non_form_errors():
            messages.error(request, error)
    return valid


def _display(field, value):
    if isinstance(field, forms.BooleanField):
        return 'Sì' if value else 'No'
    if isinstance(field.widget, forms.Select):
        return dict(field.choices).get(value, value)
    if isinstance(value, str) and getattr(field.widget, 'input_type', '') == 'date':
        try:
            value = date.fromisoformat(value)
        except ValueError:
            return value
    return value.strftime('%d/%m/%Y') if isinstance(value, date) else value


def describe(formset_class, parent):
    """Titolo e righe di un gruppo, con le etichette della maschera, per la scheda di dettaglio."""
    rows = []
    for form in formset_class(instance=parent).forms:
        if not form.instance.pk:
            continue
        values = [(form.fields[name].label, _display(form.fields[name], getattr(form.instance, name)))
                  for name in form.row_names if getattr(form.instance, name) not in (None, '')]
        children = describe(formset_class.children, form.instance) if formset_class.children else None
        rows.append({'fields': values, 'children': children})
    return {'title': formset_class.title, 'rows': rows} if rows else None
