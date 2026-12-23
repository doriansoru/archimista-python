from django import forms
from archimista_python.archive.forms.rows import RowForm, keep_value, row_formset
from archimista_python.archive.models import (
    Unit, FeIdentification, FeContext, FeOpera, FeDesigner, FeCadastral, FeLandParcel,
    FeFractLandParcel, FeFractEdilParcel,
)

# =============================================================================
# FASCICOLO DI EDILIZIA (FE)
# =============================================================================


def text(*names):
    """Campi di testo su una riga; textarea, perché un input toglierebbe gli a capo già presenti."""
    return {name: forms.Textarea(attrs={'rows': 1}) for name in names}


def day(*names):
    # senza il formato ISO il browser non mostra la data già presente
    return {name: forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d') for name in names}


class FeIdentificationForm(RowForm):
    WIDTHS = {'code': 3, 'file_year': 2, 'category': 3, 'identification_class': 3}

    class Meta:
        model = FeIdentification
        fields = ['code', 'file_year', 'category', 'identification_class']
        labels = {'code': 'Codice', 'file_year': 'Anno fascicolo', 'category': 'Categoria',
                  'identification_class': 'Classe'}
        widgets = text('code', 'category', 'identification_class')


class FeContextForm(RowForm):
    WIDTHS = {'number': 3, 'sub_number': 3, 'classification': 6, 'request': 8}

    class Meta:
        model = FeContext
        fields = ['number', 'sub_number', 'classification', 'applicant', 'request',
                  'license_number', 'license_year', 'license_date', 'protocol_number',
                  'habitability_number', 'habitability_year', 'habitability_date']
        labels = {
            'number': 'Numero (pratica/fascicolo)', 'sub_number': 'Numero fascicolo sub',
            'classification': 'Classificazione', 'applicant': 'Richiedente', 'request': 'Oggetto',
            'license_number': 'Numero licenza', 'license_year': 'Anno licenza', 'license_date': 'Data licenza',
            'protocol_number': 'Numero protocollo sezionale', 'habitability_number': 'Numero abitabilità',
            'habitability_year': 'Anno abitabilità', 'habitability_date': 'Data abitabilità',
        }
        widgets = {**text('classification', 'applicant', 'request'), **day('license_date', 'habitability_date')}


class FeOperaForm(RowForm):
    WIDTHS = {'house_number': 2}
    STATUSES = [('', '---'), ('approved', 'Approvato'), ('rejected', 'Rifiutato')]

    class Meta:
        model = FeOpera
        fields = ['is_present', 'status', 'building_name', 'building_type', 'place_name', 'place_type',
                  'house_number', 'district']
        labels = {
            'is_present': 'Fascicolo presente', 'status': 'Status', 'building_name': 'Denominazione edificio',
            'building_type': 'Tipo edificio', 'place_name': 'Nome luogo', 'place_type': 'Tipo luogo',
            'house_number': 'Civico', 'district': 'Quartiere',
        }
        widgets = {'status': forms.Select(),
                   **text('building_name', 'building_type', 'place_name', 'place_type', 'district')}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].widget.choices = self.STATUSES
        keep_value(self.fields['status'].widget, self.instance.status)
        self.fields['status'].choices = self.fields['status'].widget.choices


class FeDesignerForm(RowForm):
    WIDTHS = {'designer_name': 6}

    class Meta:
        model = FeDesigner
        fields = ['designer_name', 'designer_role']
        labels = {'designer_name': 'Nome progettista', 'designer_role': 'Ruolo progettista'}
        widgets = text('designer_name', 'designer_role')


class FeCadastralForm(RowForm):
    WIDTHS = {'way_code': 2, 'municipality_code': 3, 'paper_code': 2}

    class Meta:
        model = FeCadastral
        fields = ['way_code', 'cadastral_municipality', 'municipality_code', 'paper_code']
        labels = {'way_code': 'Codice via', 'cadastral_municipality': 'Comune catastale',
                  'municipality_code': 'N.ro comune catastale', 'paper_code': 'Foglio'}
        widgets = text('cadastral_municipality')


class FeLandParcelForm(RowForm):
    class Meta:
        model = FeLandParcel
        fields = ['land_parcel_number']
        labels = {'land_parcel_number': 'Numero particella fondiaria'}
        widgets = text('land_parcel_number')


class FeFractLandParcelForm(RowForm):
    class Meta:
        model = FeFractLandParcel
        fields = ['fract_land_parcel_number', 'edil_parcel_number']
        labels = {'fract_land_parcel_number': 'N.ro frazionamento particella fondiaria',
                  'edil_parcel_number': 'Numero particella edilizia'}


class FeFractEdilParcelForm(RowForm):
    class Meta:
        model = FeFractEdilParcel
        fields = ['fract_edil_parcel_number', 'material_portion']
        labels = {'fract_edil_parcel_number': 'Numero frazionamento particella edilizia',
                  'material_portion': 'Porzione materiale'}


FeIdentificationFormSet = row_formset(
    Unit, FeIdentification, FeIdentificationForm, 'Area identificazione', 'Aggiungi identificazione')
FeContextFormSet = row_formset(Unit, FeContext, FeContextForm, 'Area dati di contesto', 'Aggiungi contesto')
FeOperaFormSet = row_formset(
    Unit, FeOpera, FeOperaForm, "Area dati relativi all'opera e alla localizzazione", 'Aggiungi opera')
FeDesignerFormSet = row_formset(Unit, FeDesigner, FeDesignerForm, 'Progettista', 'Aggiungi progettista')
FeCadastralFormSet = row_formset(
    Unit, FeCadastral, FeCadastralForm, 'Area dati catastali', 'Aggiungi dati catastali')
FeLandParcelFormSet = row_formset(
    Unit, FeLandParcel, FeLandParcelForm, 'Particella', 'Aggiungi particella fondiaria')
FeFractLandParcelFormSet = row_formset(
    Unit, FeFractLandParcel, FeFractLandParcelForm, 'Frazionamento particella fondiaria',
    'Aggiungi frazionamento particella fondiaria')
FeFractEdilParcelFormSet = row_formset(
    Unit, FeFractEdilParcel, FeFractEdilParcelForm, 'Frazionamento particella edilizia',
    'Aggiungi frazionamento particella edilizia')
