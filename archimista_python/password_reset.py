"""Password dimenticata dall'amministratore: ne assegna una temporanea, senza toccare l'archivio.

Lo usa archimista_launcher.py --password-dimenticata, che su Windows si apre con un doppio clic
su "Password dimenticata.bat". Chi può aprire la cartella del programma può già leggere il
database: la protezione dei dati è l'account del computer, non questa finestra.
"""

import secrets
from pathlib import Path

# senza caratteri che si confondono (0 O, 1 l I): la password si ricopia a mano
ALPHABET = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def administrators():
    """Amministratori attivi, "admin" per primo."""
    from django.contrib.auth.models import User
    users = User.objects.filter(is_superuser=True, is_active=True).order_by('pk')
    return sorted(users, key=lambda user: user.username != 'admin')


def assign_temporary_password(user):
    """Password casuale da cambiare al primo accesso; chiude le sessioni aperte dell'utente."""
    from archimista_python.archive.models import UserProfile
    password = ''.join(secrets.choice(ALPHABET) for _ in range(12))
    user.set_password(password)
    user.save(update_fields=['password'])
    UserProfile.objects.update_or_create(user=user, defaults={'must_change_password': True})
    return password


def _choose(users):
    if len(users) == 1:
        return users[0]
    print('  Amministratori:')
    for number, user in enumerate(users, 1):
        print(f'    {number}. {user.username}')
    answer = input('  Di chi vuoi cambiare la password? Scrivi il numero: ').strip()
    return users[int(answer) - 1] if answer.isdecimal() and 1 <= int(answer) <= len(users) else None


def run():
    """Dialogo nella finestra. Restituisce True se la password è stata cambiata."""
    from django.conf import settings
    from django.db import DatabaseError
    if not Path(settings.DATABASES['default']['NAME']).exists():
        print('  Archimista non è ancora stato configurato: avvialo normalmente.')
        return False
    try:
        users = administrators()
        if not users:
            print('  Non ci sono amministratori attivi.')
            return False
        print("  Questa finestra assegna una nuova password all'amministratore.")
        print("  L'archivio non viene toccato: schede e allegati restano come sono.")
        print()
        user = _choose(users)
        if user is None:
            print('  Numero non valido: nessuna password è stata cambiata.')
            return False
        answer = input(f'  Assegnare una nuova password a "{user.username}"? (s/N): ').strip().lower()
        if answer not in ('s', 'si', 'sì'):
            print('  Nessuna password è stata cambiata.')
            return False
        password = assign_temporary_password(user)
        # il file con la password iniziale ora ne mostrerebbe una sbagliata
        from archimista_python.archive.views.auth import _remove_initial_credentials
        _remove_initial_credentials(user.username)
    except EOFError:
        print('  Nessuna password è stata cambiata.')
        return False
    except DatabaseError as error:
        print(f'  Non riesco a usare il database: {error}')
        print('  Avvia Archimista una volta, chiudilo e riprova.')
        return False
    print()
    print(f'  Nome utente:    {user.username}')
    print(f'  Nuova password: {password}')
    print()
    print('  Scrivila adesso: non si potrà rivedere.')
    print('  Se Archimista è aperto, chiudilo e riavvialo; poi accedi con questa password.')
    print('  Ti verrà chiesto di sceglierne una tua.')
    return True
