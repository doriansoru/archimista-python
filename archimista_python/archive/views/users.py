"""Gestione utenti, riservata agli amministratori."""

import secrets

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from archimista_python.archive.forms.user import UserForm
from archimista_python.archive.models import UserProfile
from archimista_python.archive.permissions import ADMIN, ROLE_CHOICES, get_role, set_role


class AdminRequiredMixin:
    """Secondo controllo oltre al middleware: qui un errore darebbe accesso a tutto."""

    def dispatch(self, request, *args, **kwargs):
        if get_role(request.user) != ADMIN:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


def _assign_temporary_password(user):
    """Password casuale da cambiare al primo accesso; chiude le sessioni aperte dell'utente."""
    password = secrets.token_urlsafe(12)
    user.set_password(password)
    user.save()
    UserProfile.objects.update_or_create(user=user, defaults={'must_change_password': True})
    return password


def _show_password(request, user, password):
    # Mostrata una volta sola nella risposta, mai salvata in sessione o nei messaggi
    response = render(request, 'archive/user_password.html', {'account': user, 'password': password})
    response['Cache-Control'] = 'no-store'
    return response


class UserListView(AdminRequiredMixin, View):
    def get(self, request):
        labels = dict(ROLE_CHOICES)
        users = User.objects.select_related('archive_profile').order_by('-is_active', 'username')
        return render(request, 'archive/user_list.html', {
            'accounts': [(u, labels[get_role(u)]) for u in users]})


class UserCreateView(AdminRequiredMixin, View):
    def get(self, request):
        return self.show(request, UserForm(acting_user=request.user))

    def post(self, request):
        form = UserForm(request.POST, acting_user=request.user)
        if not form.is_valid():
            return self.show(request, form)
        with transaction.atomic():
            user = form.save(commit=False)
            password = _assign_temporary_password(user)
            set_role(user, form.cleaned_data['role'])
        return _show_password(request, user, password)

    def show(self, request, form):
        return render(request, 'archive/user_form.html', {'form': form})


class UserUpdateView(AdminRequiredMixin, View):
    def get(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        return self.show(request, UserForm(instance=account, acting_user=request.user))

    def post(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        form = UserForm(request.POST, instance=account, acting_user=request.user)
        if not form.is_valid():
            return self.show(request, form)
        with transaction.atomic():
            user = form.save()
            if 'role' in form.cleaned_data:
                set_role(user, form.cleaned_data['role'])
        messages.success(request, f'Utente {user.username} aggiornato.')
        return redirect('archive:user_list')

    def show(self, request, form):
        return render(request, 'archive/user_form.html', {'form': form, 'account_pk': form.instance.pk})


class UserResetPasswordView(AdminRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.pk == request.user.pk:
            return redirect('archive:password_change')
        with transaction.atomic():
            password = _assign_temporary_password(user)
        return _show_password(request, user, password)
