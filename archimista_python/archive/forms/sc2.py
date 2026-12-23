from django import forms
from archimista_python.archive.forms.rows import RowForm, row_formset
from archimista_python.archive.models import (
    Unit, Sc2, Sc2TextualElement, Sc2VisualElement, Sc2Author,
    Sc2AttributionReason,
    Sc2Commission, Sc2CommissionName, Sc2Technique, Sc2Scale,
)

# =============================================================================
# SCHEDE SPECIALI SC2 (cartografia, disegni, fotografie, stampe)
# =============================================================================


SC2_TYPES = [
    ('CARS', 'CARS - Cartografia storica'), ('D', 'D - Disegno artistico'), ('DT', 'DT - Disegno Tecnico'),
    ('F', 'F - Fotografia'), ('S', 'S - Stampa'),
]


def sc2_type(unit):
    """Tipo di scheda speciale; può essere solo nella scheda (SC3 = fotografia, "SC2" non dice quale)."""
    card = getattr(unit, 'sc2_card', None)
    if unit.sc2_tsk or not card:
        return unit.sc2_tsk or ''
    return {'SC3': 'F', 'SC2': ''}.get(card.card_type, card.card_type)


class Sc2Form(forms.ModelForm):
    """Dati singoli. Tipo di scheda e scala non sono qui: vengono da sc2_tsk e dalle righe "Scala"."""
    class Meta:
        model = Sc2
        fields = ['mtce', 'sdtt', 'sdts', 'misa', 'misl', 'lrc', 'lrd', 'dpgf', 'sgti', 'cmmr', 'ort']
        labels = {'sgti': 'Soggetto', 'lrc': 'Luogo della ripresa'}
        widgets = {'lrc': forms.Textarea(attrs={'rows': 1}), 'sgti': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control sc2_field'


class Sc2TextualElementForm(RowForm):
    WIDTHS = {'isri': 10}

    class Meta:
        model = Sc2TextualElement
        fields = ['isri']
        labels = {'isri': 'Iscrizione'}
        widgets = {'isri': forms.Textarea(attrs={'rows': 1})}


class Sc2VisualElementForm(RowForm):
    WIDTHS = {'stmd': 10}

    class Meta:
        model = Sc2VisualElement
        fields = ['stmd']
        labels = {'stmd': 'Descrizione'}
        widgets = {'stmd': forms.Textarea(attrs={'rows': 1})}


class Sc2AttributionReasonForm(RowForm):
    WIDTHS = {'autm': 10}

    class Meta:
        model = Sc2AttributionReason
        fields = ['autm']
        labels = {'autm': 'Motivo'}


class Sc2AuthorForm(RowForm):
    WIDTHS = {'autr': 3, 'auta': 3}

    class Meta:
        model = Sc2Author
        fields = ['autr', 'autn', 'auta']
        labels = {'autr': 'Ruolo', 'autn': 'Nome', 'auta': 'Dati anagrafici'}
        widgets = {'auta': forms.Textarea(attrs={'rows': 1})}


class Sc2CommissionNameForm(RowForm):
    WIDTHS = {'cmmn': 10}

    class Meta:
        model = Sc2CommissionName
        fields = ['cmmn']
        labels = {'cmmn': 'Nome'}


class Sc2CommissionForm(RowForm):
    WIDTHS = {'cmmc': 10}

    class Meta:
        model = Sc2Commission
        fields = ['cmmc']
        labels = {'cmmc': 'Note'}


class Sc2TechniqueForm(RowForm):
    WIDTHS = {'mtct': 10}

    class Meta:
        model = Sc2Technique
        fields = ['mtct']
        labels = {'mtct': 'Tecnica'}


class Sc2ScaleForm(RowForm):
    WIDTHS = {'sca': 10}

    class Meta:
        model = Sc2Scale
        fields = ['sca']
        labels = {'sca': 'Scala'}


Sc2AttributionReasonFormSet = row_formset(
    Sc2Author, Sc2AttributionReason, Sc2AttributionReasonForm, "Motivo dell'attribuzione",
    "Aggiungi motivo dell'attribuzione")
Sc2CommissionNameFormSet = row_formset(
    Sc2Commission, Sc2CommissionName, Sc2CommissionNameForm, 'Nome', 'Aggiungi nome')

Sc2TextualElementFormSet = row_formset(
    Unit, Sc2TextualElement, Sc2TextualElementForm, 'Elementi testuali', 'Aggiungi elemento testuale')
Sc2VisualElementFormSet = row_formset(
    Unit, Sc2VisualElement, Sc2VisualElementForm, 'Elementi figurati', 'Aggiungi elemento figurato')
Sc2AuthorFormSet = row_formset(
    Unit, Sc2Author, Sc2AuthorForm, 'Autori', 'Aggiungi autore', Sc2AttributionReasonFormSet)
Sc2CommissionFormSet = row_formset(
    Unit, Sc2Commission, Sc2CommissionForm, 'Committenza', 'Aggiungi committenza', Sc2CommissionNameFormSet)
Sc2TechniqueFormSet = row_formset(Unit, Sc2Technique, Sc2TechniqueForm, 'Tecniche', 'Aggiungi tecnica')
Sc2ScaleFormSet = row_formset(Unit, Sc2Scale, Sc2ScaleForm, 'Scala', 'Aggiungi scala')
