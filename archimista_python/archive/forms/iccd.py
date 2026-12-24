from django import forms
from django.forms import formset_factory, inlineformset_factory
from archimista_python.archive.models import (
    Unit, IccdAuthor, IccdDescription, IccdTechSpec, IccdSubject, IccdDamage,
)
from archimista_python.archive.vocabularies import MEASURE_UNITS
from archimista_python.archive.widgets import TextileArea

# =============================================================================
# SCHEDE ICCD (Beni Culturali)
# =============================================================================

class IccdDescriptionForm(forms.ModelForm):
    class Meta:
        model = IccdDescription
        fields = ['denomination', 'object_type', 'category', 'age_century',
                  'esc', 'sgtd', 'utf', 'uto', 'pvc', 'ldcn', 'ldcu', 'ldcm']
        labels = {'denomination': 'Denominazione (OGTD)', 'object_type': 'Tipo o forma (OGTS)',
                  'category': 'Categoria', 'age_century': 'Secolo'}
        widgets = {
            'denomination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Denominazione'}),
            'object_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tipo oggetto'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Categoria'}),
            'age_century': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Secolo'}),
            'sgtd': TextileArea(3),
            **{name: forms.TextInput(attrs={'class': 'form-control'})
               for name in ('esc', 'utf', 'uto', 'pvc', 'ldcn', 'ldcu', 'ldcm')},
        }


class IccdTechSpecForm(forms.ModelForm):
    class Meta:
        model = IccdTechSpec
        fields = ['mtcm', 'mtct', 'mtc', 'mtx', 'misa', 'misl', 'misp', 'miss', 'misu']
        labels = {'mtcm': 'Materiale (MTCM)', 'mtct': 'Tecnica (MTCT)', 'misa': 'Altezza (MISA)',
                  'misl': 'Larghezza (MISL)', 'misp': 'Profondità (MISP)', 'misu': 'Unità di misura (MISU)'}
        widgets = {
            'mtcm': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Materiale'}),
            'mtct': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tecnica'}),
            'misa': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Altezza'}),
            'misl': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Larghezza'}),
            'misp': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Profondità'}),
            'misu': forms.Select(attrs={'class': 'form-select'}),
            **{name: forms.TextInput(attrs={'class': 'form-control'}) for name in ('mtc', 'mtx', 'miss')},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # anche il valore già presente (es. importato), altrimenti salvando si perderebbe
        units = dict.fromkeys(['', *MEASURE_UNITS, self.instance.misu or ''])
        self.fields['misu'].widget.choices = [(u, u or '---') for u in units]


class IccdSubjectForm(forms.ModelForm):
    class Meta:
        model = IccdSubject
        fields = ['subject', 'subject_type']
        widgets = {
            'subject': forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Soggetto'}),
            'subject_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tipo soggetto'}),
        }


class IccdDamageForm(forms.ModelForm):
    class Meta:
        model = IccdDamage
        fields = ['code', 'description']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Codice danno'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Descrizione'}),
        }


class IccdAuthorForm(forms.ModelForm):
    """Autore della scheda: una riga di IccdAuthor può servire a più schede."""
    class Meta:
        model = IccdAuthor
        fields = ['name', 'autm', 'role', 'biography']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Autore'}),
            'autm': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Attribuzione'}),
            'role': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Qualifica'}),
            'biography': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dati anagrafici'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].required = False


IccdAuthorFormSet = formset_factory(IccdAuthorForm, extra=1, can_delete=True)
IccdSubjectFormSet = inlineformset_factory(IccdDescription, IccdSubject, form=IccdSubjectForm, extra=1, can_delete=True)
IccdDamageFormSet = inlineformset_factory(Unit, IccdDamage, form=IccdDamageForm, extra=1, can_delete=True)

