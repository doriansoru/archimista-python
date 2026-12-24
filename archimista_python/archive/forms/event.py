from django import forms
from django.contrib import messages
from django.contrib.contenttypes.forms import generic_inlineformset_factory
from django.contrib.contenttypes.models import ContentType

from archimista_python.archive import archidate
from archimista_python.archive.models import Event

# =============================================================================
# FORM PER ESTREMI CRONOLOGICI (EVENT / ARCHIDATE)
# Le regole di calcolo sono in archive/archidate.py
# =============================================================================

# valore della maschera -> nome del campo, dopo "start_" o "end_"
FIELDS = {'format': 'date_format', 'spec': 'date_spec', 'valid': 'date_valid', 'year': 'date_from_year',
          'month': 'date_from_month', 'day': 'date_from_day', 'century': 'century', 'interval': 'century_interval'}
FORMATS = {'Y': 'data puntuale', 'C': 'data secolare', 'O': 'data aperta', 'U': 'data sconosciuta'}
SPECS = {'start': ('idem', 'circa', 'post'), 'end': ('ante', 'idem', 'circa')}
VALID = [('C', 'certa'), ('U', 'incerta'), ('Q', 'attribuita'), ('UQ', 'incerta e attribuita')]
SIDE_LABELS = {'start': 'Estremo iniziale', 'end': 'Estremo finale'}


def _select(choices, css='form-select'):
    return forms.ChoiceField(required=False, choices=choices, widget=forms.Select(attrs={'class': css}))


class EventForm(forms.ModelForm):
    """Estremi cronologici. Un estremo che non è stato toccato resta com'è registrato."""

    class Meta:
        model = Event
        fields = ['start_date_place', 'end_date_place', 'note']
        widgets = {name: forms.TextInput(attrs={'class': 'form-control'}) for name in fields}

    def __init__(self, *args, kind='', **kwargs):
        super().__init__(*args, **kwargs)
        for name in self.Meta.fields:
            self.fields[name].empty_value = None
        self.initial_values = {}
        for side in archidate.SIDES:
            values = archidate.stored_values(self.instance, side)
            self.initial_values[side] = values
            formats = ['Y', 'C'] if side == 'start' else ['Y', 'C', 'O', 'U'] if kind == 'unit' else ['Y', 'C', 'O']
            choices = {
                'format': [(f, FORMATS[f]) for f in formats],
                'spec': [(s, '=' if s == 'idem' else s) for s in SPECS[side]],
                'valid': VALID,
                'month': [('', '---')] + [(str(i), name) for i, name in enumerate(archidate.MONTHS, 1)],
                'day': [('', '---')] + [(str(i), str(i)) for i in range(1, 32)],
                'century': [('', '---')] + [
                    (str(i), f'sec. {r}') for i, r in reversed([*enumerate(archidate.ROMAN, 1)])],  # dal più recente
                'interval': [('', 'parte...')] + [(k, v[2]) for k, v in archidate.INTERVALS.items()],
            }
            for name, suffix in FIELDS.items():
                if name == 'year':
                    field = forms.CharField(required=False, widget=forms.TextInput(
                        attrs={'class': 'form-control', 'size': '7', 'placeholder': 'Anno'}))
                else:
                    options = choices[name]
                    if values[name] and values[name] not in dict(options):
                        # valore importato fuori elenco: resta selezionabile
                        options = [*options, (values[name], FORMATS.get(values[name], values[name]))]
                    field = _select(options)
                    if name == 'format':
                        field.widget = forms.RadioSelect(attrs={'class': f'format-toggler {side}'}, choices=options)
                field.initial = values[name]
                self.fields[f'{side}_{suffix}'] = field
        self.was_equal = archidate.equal_bounds(self.instance) if self.instance.pk else False
        self.fields['equal_bounds'] = forms.BooleanField(
            required=False, label="Uguale all'estremo iniziale",
            initial=self.was_equal if self.instance.pk else kind == 'unit',
            widget=forms.CheckboxInput(attrs={'class': 'form-check-input equal-bounds-command'}))
        if self.is_bound:
            # i luoghi e la nota che la pagina non mostra (o disattiva) non si toccano
            for name in self.Meta.fields:
                if self.add_prefix(name) not in self.data:
                    del self.fields[name]

    def _posted(self, side):
        """I valori inviati; quelli che il browser non invia (campi disattivati) restano gli iniziali."""
        initial = self.initial_values[side]
        return {name: self.cleaned_data.get(f'{side}_{suffix}') or ''
                if self.add_prefix(f'{side}_{suffix}') in self.data else initial[name]
                for name, suffix in FIELDS.items()}

    @property
    def is_blank(self):
        """Riga nuova lasciata vuota: come in Ruby conta solo se c'è una data."""
        return not self.instance.pk and not any(
            str(self.data.get(self.add_prefix(name)) or '').strip()
            for name in ('start_date_from_year', 'start_century', 'end_date_from_year', 'end_century',
                         'start_date_place', 'end_date_place', 'note'))

    def clean(self):
        data = super().clean()
        self.computed = {}
        if self.errors or self.is_blank or data.get('DELETE'):
            return data
        new, posted = not self.instance.pk, {side: self._posted(side) for side in archidate.SIDES}
        changed = {side: new or archidate.significant(posted[side]) != archidate.significant(self.initial_values[side])
                   for side in archidate.SIDES}
        self.equal = bool(data.get('equal_bounds'))
        if self.equal:
            changed['end'] = changed['start'] or not self.was_equal
        for side in archidate.SIDES:
            if changed[side] and not (side == 'end' and self.equal):
                try:
                    self.computed[side] = archidate.compute(side, posted[side])
                except archidate.DateError as error:
                    self.add_error(None, f'{SIDE_LABELS[side]}: {error}.')
        if self.errors:
            return data
        if self.equal and changed['end']:
            self.computed['end'] = self.computed.get('start') or {
                name: getattr(self.instance, f'start_date_{name}')
                for name in ('format', 'spec', 'valid', 'from', 'to', 'display')}
        if self.equal and changed['end'] and self.computed['end']['spec'] == 'post':
            self.add_error(None, 'Con "post" l\'estremo finale non può essere uguale a quello iniziale.')
        if self.computed:
            first = self.computed.get('start', {}).get('from') or self.instance.start_date_from
            last = self.computed['end']['to'] if 'end' in self.computed else self.instance.end_date_to
            if first and last and first > last:
                self.add_error(None, "L'estremo iniziale deve precedere l'estremo finale.")
        return data

    def save(self, commit=True):
        event = super().save(commit=False)
        for side, values in self.computed.items():
            for name, value in values.items():
                setattr(event, f'{side}_date_{name}', value)
        if self.equal and 'end' in self.computed:
            event.end_date_place = event.start_date_place
        if self.computed:
            event.order_date = archidate.order_date(event)
        if commit:
            event.save()
        return event


# extra: una riga vuota solo se non c'è ancora una data (vedi event_formset)
_FORMSETS = {extra: generic_inlineformset_factory(
    Event, form=EventForm, extra=extra, can_delete=True, ct_field='content_type', fk_field='object_id',
) for extra in (0, 1)}
EventFormSet = _FORMSETS[0]


def _events(obj):
    return Event.objects.filter(content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk)


def event_formset(kind, instance=None, data=None):
    """Formset degli estremi cronologici di una scheda (kind: 'fond', 'unit', 'creator')."""
    prefix = f'{kind}_events'
    if data is not None and f'{prefix}-TOTAL_FORMS' not in data:
        data = None  # maschera senza estremi cronologici: non si toccano
    has_events = bool(instance and instance.pk and _events(instance).exists())
    return _FORMSETS[0 if has_events else 1](data, instance=instance, prefix=prefix, form_kwargs={'kind': kind})


def events_valid(request, formset):
    """Controlla gli estremi cronologici e mostra gli errori in cima alla pagina."""
    if not formset.is_bound or formset.is_valid():
        return True
    for form in formset.forms:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, f'Estremi cronologici: {error}')
    return False


def save_events(formset, obj):
    if not formset.is_bound:
        return
    for form in formset.forms:
        if form.is_blank or not form.cleaned_data:
            continue
        if form.cleaned_data.get('DELETE'):
            if form.instance.pk:
                form.instance.delete()
            continue
        event = form.save(commit=False)
        if not event.pk:
            event.content_type = ContentType.objects.get_for_model(obj)
            event.object_id = obj.pk
            event.preferred = not _events(obj).filter(preferred=True).exists()
        event.save()
