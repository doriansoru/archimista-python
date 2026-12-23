from datetime import date

from django import forms
from archimista_python.archive.forms.rows import RowForm, row_formset
from archimista_python.archive.models import (
    Unit, FscCode, FscOrganization, FscNationality, FscOpen, FscClose,
)

# =============================================================================
# FASCICOLO PERSONALE (FSC)
# =============================================================================

NOTE = forms.Textarea(attrs={'rows': 1})


class FscCodeForm(RowForm):
    class Meta:
        model = FscCode
        fields = ['code', 'note']
        labels = {'code': 'Codice', 'note': 'Note'}
        widgets = {'note': NOTE}


class FscOrganizationForm(RowForm):
    WIDTHS = {'organization': 10}

    class Meta:
        model = FscOrganization
        fields = ['organization']
        labels = {'organization': 'Organizzazione di appartenenza'}


class FscNationalityForm(RowForm):
    WIDTHS = {'nationality': 10}

    class Meta:
        model = FscNationality
        fields = ['nationality']
        labels = {'nationality': 'Nazionalità'}


class FscDateForm(RowForm):
    """Date come in Ruby; il testo libero già presente resta modificabile come testo."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        name = self._meta.fields[0]
        try:
            date.fromisoformat(getattr(self.instance, name) or '2000-01-01')
            self.fields[name].widget.input_type = 'date'
        except ValueError:
            pass


class FscOpenForm(FscDateForm):
    class Meta:
        model = FscOpen
        fields = ['open', 'note']
        labels = {'open': 'Data apertura fascicolo', 'note': 'Note'}
        widgets = {'note': NOTE}


class FscCloseForm(FscDateForm):
    class Meta:
        model = FscClose
        fields = ['close', 'note']
        labels = {'close': 'Data chiusura fascicolo', 'note': 'Note'}
        widgets = {'note': NOTE}


FscOrganizationFormSet = row_formset(
    Unit, FscOrganization, FscOrganizationForm, 'Organizzazione di appartenenza', 'Aggiungi organizzazione')
FscNationalityFormSet = row_formset(Unit, FscNationality, FscNationalityForm, 'Nazionalità', 'Aggiungi nazionalità')
FscCodeFormSet = row_formset(Unit, FscCode, FscCodeForm, 'Codice', 'Aggiungi codice')
FscOpenFormSet = row_formset(Unit, FscOpen, FscOpenForm, 'Apertura', 'Aggiungi data apertura')
FscCloseFormSet = row_formset(Unit, FscClose, FscCloseForm, 'Chiusura', 'Aggiungi data chiusura')
