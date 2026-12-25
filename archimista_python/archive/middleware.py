"""Middleware che richiede autenticazione per tutte le pagine tranne login/logout."""

import time

from django.http import JsonResponse
from django.shortcuts import redirect, render

from archimista_python.archive.permissions import current_user_id, is_allowed


def _matches_prefix(path, prefixes):
    """True se path (senza '/' iniziale) è uno dei prefissi o sta sotto uno di essi."""
    for prefix in prefixes:
        if path == prefix or path == prefix + '/' or path.startswith(prefix + '/'):
            return True
    return False

# Ogni quanto rinnovare la scadenza della sessione di chi sta lavorando. Non a ogni
# richiesta: ogni rinnovo è una scrittura nel database.
SESSION_REFRESH_SECONDS = 300


def _keep_session_alive(request):
    now = int(time.time())
    if now - request.session.get('last_activity', 0) >= SESSION_REFRESH_SECONDS:
        request.session['last_activity'] = now


class LoginRequiredMiddleware:
    """
    Richiede il login per tutte le URL tranne:
    - /login/
    - /logout/
    - /admin/
    - /static/

    Se l'utente autenticato deve cambiare la password (UserProfile.must_change_password),
    può accedere solo alla pagina di cambio password, al logout, al manuale e ai file statici.
    """

    # Percorsi accessibili senza autenticazione
    PUBLIC_PREFIXES = ['login', 'logout', 'admin', 'static']
    # Percorsi accessibili quando il cambio password è obbligatorio
    PASSWORD_CHANGE_PREFIXES = ['password-change', 'logout', 'static', 'help']

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info.lstrip('/')

        if request.user.is_authenticated:
            if not _matches_prefix(path, ['static']):
                _keep_session_alive(request)
            profile = getattr(request.user, 'archive_profile', None)
            if (profile is not None and profile.must_change_password
                    and not _matches_prefix(path, self.PASSWORD_CHANGE_PREFIXES)):
                return redirect('archive:password_change')
            return self.get_response(request)

        if _matches_prefix(path, self.PUBLIC_PREFIXES):
            return self.get_response(request)

        return redirect('archive:login')


class RolePermissionMiddleware:
    """Applica i ruoli (vedi permissions.py) a ogni vista, prima che venga eseguita."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        token = current_user_id.set(request.user.pk if request.user.is_authenticated else None)
        try:
            return self.get_response(request)
        finally:
            current_user_id.reset(token)

    def process_view(self, request, view_func, view_args, view_kwargs):
        # Gli anonimi sono già gestiti da LoginRequiredMiddleware
        if not request.user.is_authenticated:
            return None
        if is_allowed(request.user, request.resolver_match.view_name or '', request.method):
            return None
        message = 'Non hai i permessi per questa operazione.'
        if (request.path_info.startswith('/api/') or request.content_type == 'application/json'
                or request.headers.get('X-Requested-With') == 'XMLHttpRequest'):
            return JsonResponse({'status': 'error', 'message': message}, status=403)
        return render(request, 'archive/403.html', {'message': message}, status=403)
