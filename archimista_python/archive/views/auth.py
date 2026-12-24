"""Authentication views: login, logout, forced password change."""

import logging
import sys

from django.conf import settings
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic import FormView
from django.contrib import messages
from django.utils.translation import gettext_lazy as _

from archimista_python.archive.login_lock import is_locked
from archimista_python.archive.models import UserProfile

logger = logging.getLogger(__name__)


def _remove_initial_credentials(username):
    """Elimina il file con la password iniziale scritto dal launcher, se è di questo utente.

    Restituisce False solo se il file c'è ma non si riesce a eliminarlo.
    """
    path = settings.BASE_DIR / 'admin_credentials.txt'
    try:
        if f'Username: {username}' in path.read_text(encoding='utf-8').splitlines():
            path.unlink()
    except FileNotFoundError:
        pass
    except (OSError, UnicodeDecodeError):
        logger.exception('Impossibile eliminare %s', path)
        return False
    return True


class ArchimistaLoginView(LoginView):
    """Custom login view with Italian labels."""
    template_name = 'archive/login.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        username = self.request.POST.get('username', '')
        context['login_locked'] = bool(username) and is_locked(self.request, username)
        context['is_bundle'] = getattr(sys, 'frozen', False)
        context['lock_minutes'] = settings.LOGIN_LOCK_SECONDS // 60
        return context

    def get_success_url(self):
        """Redirect to password change if must_change_password is True."""
        user = self.request.user
        if hasattr(user, 'archive_profile') and user.archive_profile.must_change_password:
            return reverse_lazy('archive:password_change')
        return reverse_lazy('archive:fond_list')


def archimista_logout(request):
    """Logout view."""
    logout(request)
    messages.success(request, 'Disconnesso con successo.')
    return redirect('archive:login')


@login_required
def password_change_view(request):
    """Password change view — forces change if must_change_password is True."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    must_change = profile.must_change_password

    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            # Update session hash so user stays logged in after password change
            update_session_auth_hash(request, user)
            # Remove forced password flag
            profile.must_change_password = False
            profile.save()
            if not _remove_initial_credentials(user.username):
                messages.warning(request, 'Elimina a mano il file admin_credentials.txt nella cartella '
                                          'del programma: contiene la password iniziale.')
            if must_change:
                messages.success(request, 'Password cambiata con successo. Ora puoi utilizzare il sistema.')
            else:
                messages.success(request, 'Password cambiata con successo.')
            return redirect('archive:fond_list')
    else:
        form = PasswordChangeForm(user=request.user)

    return render(request, 'archive/password_change.html', {
        'form': form,
        'must_change': must_change,
    })
