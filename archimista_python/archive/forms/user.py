"""Form per la gestione utenti (solo amministratori)."""

from django import forms
from django.contrib.auth.models import User

from archimista_python.archive.permissions import READER, ROLE_CHOICES, get_role


class UserForm(forms.ModelForm):
    """Campi elencati uno a uno: is_superuser, is_staff e password non passano mai dal form."""

    role = forms.ChoiceField(label='Ruolo', choices=ROLE_CHOICES, initial=READER,
                             widget=forms.Select(attrs={'class': 'form-select'}))

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active']
        labels = {
            'username': 'Nome utente', 'first_name': 'Nome', 'last_name': 'Cognome',
            'email': 'Email', 'is_active': 'Attivo',
        }
        help_texts = {
            'username': 'Lettere, numeri e i simboli @ . + - _',
            'is_active': 'Un utente non attivo non può accedere; le sue schede restano.',
        }

    def __init__(self, *args, acting_user, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('username', 'first_name', 'last_name', 'email'):
            self.fields[name].widget.attrs['class'] = 'form-control'
        self.fields['is_active'].widget.attrs['class'] = 'form-check-input'
        if self.instance.pk is None:
            del self.fields['is_active']
        elif self.instance.pk == acting_user.pk:
            # Nessuno cambia il proprio ruolo o si disattiva: resta sempre almeno un amministratore
            del self.fields['role']
            del self.fields['is_active']
        else:
            self.fields['role'].initial = get_role(self.instance)
