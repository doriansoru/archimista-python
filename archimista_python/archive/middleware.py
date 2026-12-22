"""Middleware che richiede autenticazione per tutte le pagine tranne login/logout."""

from django.shortcuts import redirect


def _matches_prefix(path, prefixes):
    """True se path (senza '/' iniziale) è uno dei prefissi o sta sotto uno di essi."""
    for prefix in prefixes:
        if path == prefix or path == prefix + '/' or path.startswith(prefix + '/'):
            return True
    return False


class LoginRequiredMiddleware:
    """
    Richiede il login per tutte le URL tranne:
    - /login/
    - /logout/
    - /admin/
    - /static/
    - /media/

    Se l'utente autenticato deve cambiare la password (UserProfile.must_change_password),
    può accedere solo alla pagina di cambio password, al logout e ai file statici.
    """

    # Percorsi accessibili senza autenticazione
    PUBLIC_PREFIXES = ['login', 'logout', 'admin', 'static', 'media']
    # Percorsi accessibili quando il cambio password è obbligatorio
    PASSWORD_CHANGE_PREFIXES = ['password-change', 'logout', 'static']

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info.lstrip('/')

        if request.user.is_authenticated:
            profile = getattr(request.user, 'archive_profile', None)
            if (profile is not None and profile.must_change_password
                    and not _matches_prefix(path, self.PASSWORD_CHANGE_PREFIXES)):
                return redirect('archive:password_change')
            return self.get_response(request)

        if _matches_prefix(path, self.PUBLIC_PREFIXES):
            return self.get_response(request)

        return redirect('archive:login')
