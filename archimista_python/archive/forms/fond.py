from django import forms
from django.forms import inlineformset_factory
from archimista_python.archive.models import (
    Fond,
    FondName, FondIdentifier, FondLang, FondOwner, FondUrl, FondEditor,
    RelFondHeading, RelFondSource, RelFondDocumentForm,
    Heading, Source, DocumentForm, Term,
)
from archimista_python.archive.forms.rows import KeepingForm, LanguageForm
from archimista_python.archive.widgets import (
    TextileArea,
    HeadingSelect2Widget, SourceSelect2Widget, DocumentFormSelect2Widget,
    FondSelect2Widget, auto_select_threshold,
)

class FondForm(KeepingForm):
    TERM_FIELDS = ('fond_type_term', 'access_condition_term', 'use_condition_term', 'preservation_term',
                   'description_type_term')

    # Campi a scelta con vocabolari controllati
    fond_type_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --",
        label="Tipologia del livello di descrizione",
    )
    access_condition_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --",
        label="Condizione di accesso",
    )
    use_condition_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --",
        label="Condizione di riproduzione",
    )
    preservation_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --",
        label="Stato di conservazione",
    )
    description_type_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --",
        label="Tipo descrizione",
    )

    class Meta:
        model = Fond
        fields = [
            'parent', 'name', 'fond_type_term', 'fond_type', 'length', 'extent',
            'abstract', 'description', 'history', 'arrangement_note', 'related_materials',
            'access_condition_term', 'access_condition', 'access_condition_note',
            'use_condition_term', 'use_condition', 'use_condition_note',
            'type_materials', 'preservation_term', 'preservation', 'preservation_note',
            'description_type_term', 'description_type', 'note', 'published'
        ]
        widgets = {
            'name': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'abstract': TextileArea(3),
            'description': TextileArea(4),
            'history': TextileArea(4),
            'arrangement_note': TextileArea(3),
            'extent': TextileArea(2),
            'related_materials': TextileArea(3),
            'access_condition': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'access_condition_note': TextileArea(2),
            'use_condition': forms.TextInput(attrs={'class': 'form-control'}),
            'use_condition_note': TextileArea(2),
            'type_materials': forms.TextInput(attrs={'class': 'form-control'}),
            'preservation': forms.TextInput(attrs={'class': 'form-control'}),
            'preservation_note': TextileArea(2),
            'note': TextileArea(3),
            'parent': FondSelect2Widget(),
            'fond_type': forms.TextInput(attrs={'class': 'form-control'}),
            'length': forms.NumberInput(attrs={'class': 'form-control'}),
            'published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'parent': 'Fondo padre',
            'name': 'Denominazione',
            'fond_type': 'Tipologia del livello di descrizione',
            'length': 'Metri lineari',
            'extent': 'Consistenza archivistica',
            'abstract': 'Abstract',
            'description': 'Contenuto',
            'history': 'Storia archivistica',
            'arrangement_note': "Nota dell'archivista",
            'related_materials': 'Documentazione collegata',
            'access_condition': 'Condizione di accesso',
            'access_condition_note': 'Note alla condizione di accesso',
            'use_condition': 'Condizione di riproduzione',
            'use_condition_note': 'Note alla condizione di riproduzione',
            'type_materials': 'Tipo materiali',
            'preservation': 'Stato di conservazione',
            'preservation_note': 'Note sullo stato di conservazione',
            'description_type': 'Tipo descrizione',
            'note': 'Appunti di servizio',
            'published': 'Pubblicato',
        }
    
    def clean_parent(self):
        """Il fondo padre non può essere il fondo stesso o un suo discendente."""
        parent = self.cleaned_data.get('parent')
        if parent is not None and self.instance.pk:
            node, seen = parent, set()
            while node is not None and node.pk not in seen:
                if node.pk == self.instance.pk:
                    raise forms.ValidationError(
                        "Il fondo padre non può essere il fondo stesso o uno dei suoi sottofondi."
                    )
                seen.add(node.pk)
                node = node.parent
        return parent

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].required = True
        # Set Select2 minimum-input-length=0 if few items (shows all options immediately)
        auto_select_threshold(self, 'parent', threshold=20)

        # Imposta i queryset per i campi a scelta
        self.fields['fond_type_term'].queryset = Term.objects.filter(
            vocabulary__name='fonds.fond_type'
        ).order_by('position')
        self.fields['access_condition_term'].queryset = Term.objects.filter(
            vocabulary__name='fonds.access_condition'
        ).order_by('position')
        self.fields['use_condition_term'].queryset = Term.objects.filter(
            vocabulary__name='fonds.use_condition'
        ).order_by('position')
        self.fields['preservation_term'].queryset = Term.objects.filter(
            vocabulary__name='fonds.preservation'
        ).order_by('position')
        self.fields['description_type_term'].queryset = Term.objects.filter(
            vocabulary__name='fonds.description_type'
        ).order_by('position')

        self.prepare_terms()


# =============================================================================
# FORM PER FOND (COMPLETI CON ESTENSIONI)
# =============================================================================

class FondNameForm(forms.ModelForm):
    class Meta:
        model = FondName
        fields = ['preferred', 'name', 'qualifier', 'note', 'patronymic', 'nickname']
        widgets = {
            'preferred': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'name': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'qualifier': forms.TextInput(attrs={'class': 'form-control'}),
            'note': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'patronymic': forms.TextInput(attrs={'class': 'form-control'}),
            'nickname': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['qualifier'].required = False

    def clean_qualifier(self):
        return self.cleaned_data.get('qualifier') or 'O'  # come Ruby: altra denominazione

class FondIdentifierForm(forms.ModelForm):
    class Meta:
        model = FondIdentifier
        fields = ['identifier', 'identifier_source', 'note']
        widgets = {
            'identifier': forms.TextInput(attrs={'class': 'form-control'}),
            'identifier_source': forms.TextInput(attrs={'class': 'form-control'}),
            'note': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

class FondLangForm(LanguageForm):
    class Meta:
        model = FondLang
        fields = ['code']

class FondOwnerForm(forms.ModelForm):
    class Meta:
        model = FondOwner
        fields = ['owner']
        widgets = {
            'owner': forms.TextInput(attrs={'class': 'form-control'}),
        }

class FondUrlForm(forms.ModelForm):
    class Meta:
        model = FondUrl
        fields = ['url', 'note', 'position']
        widgets = {
            'url': forms.URLInput(attrs={'class': 'form-control'}),
            'note': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'position': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['position'].required = False

    def clean_position(self):
        return self.cleaned_data.get('position') or 0

class FondEditorForm(KeepingForm):
    VOCABULARIES = {'editing_type': 'editors.editing_type'}

    class Meta:
        model = FondEditor
        fields = ['name', 'qualifier', 'editing_type', 'edited_at']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'qualifier': forms.TextInput(attrs={'class': 'form-control'}),
            'edited_at': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

class RelFondHeadingForm(forms.ModelForm):
    class Meta:
        model = RelFondHeading
        fields = ['heading']
        widgets = {
            'heading': HeadingSelect2Widget(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        auto_select_threshold(self, 'heading', threshold=30)

class RelFondSourceForm(forms.ModelForm):
    class Meta:
        model = RelFondSource
        fields = ['source', 'pages']
        widgets = {
            'source': SourceSelect2Widget(),
            'pages': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Pagine'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        auto_select_threshold(self, 'source', threshold=30)

class RelFondDocumentFormForm(forms.ModelForm):
    class Meta:
        model = RelFondDocumentForm
        fields = ['document_form']
        widgets = {
            'document_form': DocumentFormSelect2Widget(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        auto_select_threshold(self, 'document_form', threshold=30)

# Formset per Fond
FondNameFormSet = inlineformset_factory(Fond, FondName, form=FondNameForm, extra=1, can_delete=True)
FondIdentifierFormSet = inlineformset_factory(Fond, FondIdentifier, form=FondIdentifierForm, extra=1, can_delete=True)
FondLangFormSet = inlineformset_factory(Fond, FondLang, form=FondLangForm, extra=1, can_delete=True)
FondOwnerFormSet = inlineformset_factory(Fond, FondOwner, form=FondOwnerForm, extra=1, can_delete=True)
FondUrlFormSet = inlineformset_factory(Fond, FondUrl, form=FondUrlForm, extra=1, can_delete=True)
FondEditorFormSet = inlineformset_factory(Fond, FondEditor, form=FondEditorForm, extra=1, can_delete=True)
RelFondHeadingFormSet = inlineformset_factory(Fond, RelFondHeading, form=RelFondHeadingForm, extra=1, can_delete=True)
RelFondSourceFormSet = inlineformset_factory(Fond, RelFondSource, form=RelFondSourceForm, extra=1, can_delete=True)
RelFondDocumentFormFormSet = inlineformset_factory(Fond, RelFondDocumentForm, form=RelFondDocumentFormForm, extra=1, can_delete=True)

