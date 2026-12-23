"""Relazioni fra schede modificabili anche dall'altro capo, come in Archimista Ruby."""

from django import forms

from archimista_python.archive.forms.rows import RowForm, row_formset
from archimista_python.archive.models import (
    Fond, RelCreatorFond, RelCreatorSource, RelCustodianFond, RelCustodianSource, RelFondSource, RelProjectFond,
    Source,
)
from archimista_python.archive.widgets import (
    CreatorSelect2Widget, CustodianSelect2Widget, FondSelect2Widget, ProjectSelect2Widget, auto_select_threshold,
)


def _rows(parent, rel, field, select, title, add_label, single=False):
    """Righe della relazione rel fra la scheda parent e quella indicata dal campo field."""
    pages = any(f.name == 'pages' for f in rel._meta.fields)

    class RelationForm(RowForm):
        WIDTHS = {field: 7 if pages else 9, 'pages': 3}

        class Meta:
            model = rel
            fields = [field, 'pages'] if pages else [field]
            widgets = {field: select, 'pages': forms.TextInput()}
            labels = {field: title, 'pages': 'Pagine'}

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            auto_select_threshold(self, field)

    return row_formset(parent, rel, RelationForm, title, add_label, single=single)


FondCreatorFormSet = _rows(Fond, RelCreatorFond, 'creator', CreatorSelect2Widget,
                           'Soggetti produttori', 'Aggiungi soggetto produttore')
# solo per i complessi di primo livello
FondCustodianFormSet = _rows(Fond, RelCustodianFond, 'custodian', CustodianSelect2Widget,
                             'Soggetto conservatore', 'Aggiungi soggetto conservatore', single=True)
FondProjectFormSet = _rows(Fond, RelProjectFond, 'project', ProjectSelect2Widget, 'Progetti', 'Aggiungi progetto')

SOURCE_RELATIONS = (
    _rows(Source, RelFondSource, 'fond', FondSelect2Widget, 'Complessi archivistici', 'Aggiungi complesso'),
    _rows(Source, RelCreatorSource, 'creator', CreatorSelect2Widget,
          'Soggetti produttori', 'Aggiungi soggetto produttore'),
    _rows(Source, RelCustodianSource, 'custodian', CustodianSelect2Widget,
          'Soggetti conservatori', 'Aggiungi soggetto conservatore'),
)
