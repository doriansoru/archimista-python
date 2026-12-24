from django import forms
from django.forms import inlineformset_factory
from archimista_python.archive.models import (
    Project, ProjectUrl, ProjectManager, ProjectStakeholder, RelProjectFond,
    Term, Fond
)
from archimista_python.archive.forms.rows import KeepingForm, keep_value
from archimista_python.archive.widgets import TextileArea, FondSelect2Widget, auto_select_threshold
from datetime import datetime

class ProjectForm(KeepingForm):
    TERM_FIELDS = ('project_type_term',)

    # Campi a scelta con vocabolari controllati
    project_type_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Tipologia d'intervento",
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --"
    )
    status_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Status",
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --"
    )
    
    # Campi anno come select (come Ruby)
    start_year = forms.TypedChoiceField(
        required=False, coerce=int, empty_value=None,
        label="Anno d'inizio",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    end_year = forms.TypedChoiceField(
        required=False, coerce=int, empty_value=None,
        label="Anno di fine",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Project
        fields = [
            'name', 'project_type_term', 'project_type', 'published',
            'start_year', 'end_year', 'status_term', 'status',
            'description', 'note'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'project_type': forms.HiddenInput(),
            'status': forms.HiddenInput(),
            'description': TextileArea(5),
            'note': TextileArea(3),
            'published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'name': 'Denominazione',
            'published': 'Pubblicato',
            'description': 'Descrizione',
            'note': 'Annotazioni',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Imposta i queryset per i campi a scelta
        self.fields['project_type_term'].queryset = Term.objects.filter(
            vocabulary__name='projects.project_type'
        ).order_by('position')
        self.fields['status_term'].queryset = Term.objects.filter(
            vocabulary__name='projects.status'
        ).order_by('position')
        
        # Anni come in Ruby: inizio dal 1970 a oggi, fine fino a oggi+5. Un anno mancante o fuori
        # elenco (importato) resta com'è, invece di diventare il primo della lista
        current_year = datetime.now().year
        for name, last in (('start_year', current_year), ('end_year', current_year + 5)):
            field, year = self.fields[name], getattr(self.instance, name)
            field.choices = [('', '---'), *((str(y), str(y)) for y in range(1970, last + 1))]
            keep_value(field, str(year or ''))
        
        # Valori predefiniti se nuovi
        if not self.instance.pk:
            self.initial['start_year'] = str(current_year)
            self.initial['end_year'] = str(current_year)
            self.initial['published'] = True
        else:
            if self.instance.start_year:
                self.initial['start_year'] = str(self.instance.start_year)
            if self.instance.end_year:
                self.initial['end_year'] = str(self.instance.end_year)

        # Sincronizzazione campi term
        self.prepare_terms()
        if self.instance.pk:
            if not self.instance.status_term and self.instance.status:
                term = Term.objects.filter(vocabulary__name='projects.status', position=self.instance.status).first()
                if term:
                    self.initial['status_term'] = term

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.cleaned_data.get('status_term'):
            try:
                instance.status = int(self.cleaned_data['status_term'].position)
            except:
                instance.status = 0
        elif 'status_term' in self.cleaned_data and 'status_term' in self.changed_data:
            instance.status = None

        if commit:
            instance.save()
        return instance

class ProjectUrlForm(forms.ModelForm):
    class Meta:
        model = ProjectUrl
        fields = ['url', 'note', 'position']
        widgets = {
            'url': forms.TextInput(attrs={'class': 'form-control'}),
            'note': forms.TextInput(attrs={'class': 'form-control'}),
            'position': forms.HiddenInput(),
        }

class ProjectManagerForm(KeepingForm):
    TERM_FIELDS = ('qualifier_term',)

    qualifier_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Qualificatore",
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --"
    )
    
    class Meta:
        model = ProjectManager
        fields = ['name', 'qualifier_term', 'qualifier']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'qualifier': forms.HiddenInput(),
        }
        labels = {
            'name': 'Nome',
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['qualifier_term'].queryset = Term.objects.filter(
            vocabulary__name='project_managers.qualifier'
        ).order_by('position')
        self.prepare_terms()
        

class ProjectStakeholderForm(KeepingForm):
    TERM_FIELDS = ('qualifier_term',)

    qualifier_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Qualificatore",
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --"
    )
    
    class Meta:
        model = ProjectStakeholder
        fields = ['name', 'qualifier_term', 'qualifier']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'qualifier': forms.HiddenInput(),
        }
        labels = {
            'name': 'Nome',
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['qualifier_term'].queryset = Term.objects.filter(
            vocabulary__name='project_stakeholders.qualifier'
        ).order_by('position')
        self.prepare_terms()


class RelProjectFondForm(forms.ModelForm):
    fond = forms.ModelChoiceField(
        queryset=Fond.objects.filter(parent__isnull=True).order_by('name'),
        widget=FondSelect2Widget(),
        label="Fondo"
    )

    class Meta:
        model = RelProjectFond
        fields = ['fond']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        auto_select_threshold(self, 'fond', threshold=20)

# Formset
ProjectUrlFormSet = inlineformset_factory(Project, ProjectUrl, form=ProjectUrlForm, extra=1, can_delete=True)
ProjectManagerFormSet = inlineformset_factory(Project, ProjectManager, form=ProjectManagerForm, extra=1, can_delete=True)
ProjectStakeholderFormSet = inlineformset_factory(Project, ProjectStakeholder, form=ProjectStakeholderForm, extra=1, can_delete=True)
RelProjectFondFormSet = inlineformset_factory(Project, RelProjectFond, form=RelProjectFondForm, extra=1, can_delete=True)
