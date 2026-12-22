"""Blocco temporaneo dopo troppi login falliti.

Sta tra i backend di autenticazione, quindi vale per ogni pagina di accesso, /admin/ compresa.
Si conta per nome utente e indirizzo: chi sbaglia da un computer non blocca gli altri.
I conteggi sono in memoria: riavviare il programma li azzera.
"""

import hashlib

from django.conf import settings
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import caches
from django.core.exceptions import PermissionDenied
from django.dispatch import receiver


def _keys(request, username):
    address = request.META.get('REMOTE_ADDR', '') if request is not None else ''
    digest = hashlib.sha256(f'{str(username).casefold()}\n{address}'.encode()).hexdigest()
    return f'fail:{digest}', f'lock:{digest}'


def is_locked(request, username):
    return caches['login'].get(_keys(request, username)[1]) is not None


class LoginLockBackend:
    """Primo della lista: se il nome utente è bloccato ferma l'autenticazione,
    anche con la password giusta. Altrimenti lascia decidere al backend successivo."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username and is_locked(request, username):
            raise PermissionDenied('Accesso temporaneamente bloccato')
        return None


@receiver(user_login_failed, dispatch_uid='archive_login_failed')
def count_failure(sender, credentials, request=None, **kwargs):
    username = credentials.get('username')
    # I tentativi durante il blocco non lo prolungano
    if not username or is_locked(request, username):
        return
    cache = caches['login']
    fail_key, lock_key = _keys(request, username)
    cache.add(fail_key, 0, settings.LOGIN_LOCK_SECONDS)
    try:
        failures = cache.incr(fail_key)
    except ValueError:  # scaduto proprio adesso
        cache.set(fail_key, 1, settings.LOGIN_LOCK_SECONDS)
        failures = 1
    if failures >= settings.LOGIN_MAX_FAILURES:
        cache.set(lock_key, True, settings.LOGIN_LOCK_SECONDS)
        cache.delete(fail_key)


@receiver(user_logged_in, dispatch_uid='archive_login_ok')
def reset_failures(sender, request, user, **kwargs):
    caches['login'].delete(_keys(request, user.get_username())[0])
