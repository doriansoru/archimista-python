"""
Form per Voci di Indice (Heading)
"""

from django import forms
from archimista_python.archive.models import Heading, Term


class HeadingForm(forms.ModelForm):
    """Form per Heading allineato a Ruby _form.html.erb"""

    heading_type_term = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Seleziona --",
        label="Tipologia"
    )

    class Meta:
        model = Heading
        fields = ['name', 'dates', 'qualifier']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'dates': forms.TextInput(attrs={'class': 'form-control'}),
            'qualifier': forms.TextInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'name': 'Lemma',
            'dates': 'Estremi cronologici',
            'qualifier': 'Qualifica',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Popola heading_type_term con i termini del vocabolario
        self.fields['heading_type_term'].queryset = Term.objects.filter(
            vocabulary__name='headings.heading_type'
        ).order_by('position')

        # Una tipologia fuori elenco (importata) si legge nella prima voce e resta finché non si sceglie altro
        self.off_list = False
        if self.instance.pk and self.instance.heading_type:
            field = self.fields['heading_type_term']
            term = field.queryset.filter(term_value=self.instance.heading_type).first()
            if term:
                field.initial = term.pk
            else:
                self.off_list = True
                field.empty_label = f'{self.instance.heading_type} (fuori elenco)'

    def save(self, commit=True):
        instance = super().save(commit=False)

        term = self.cleaned_data.get('heading_type_term')
        if term:
            instance.heading_type = term.term_value
        elif not self.off_list:
            instance.heading_type = None

        # Imposta group di default se non presente
        if not instance.group_id:
            from archimista_python.archive.models import Group
            group = Group.objects.first()
            if group:
                instance.group = group
            # Se non esiste Group, lascia None (il campo è nullable)

        if commit:
            instance.save()
        return instance
