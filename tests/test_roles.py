"""Test: ruoli, gestione utenti e tentativi di ottenere più privilegi."""
import importlib
import json
import re

from django.contrib.auth.models import User
from django.test import Client
from django.urls import get_resolver, reverse

from tests import test, section, admin_user
from archimista_python.archive import permissions as P

# Nomi che indicano una modifica: nessuno deve finire tra le viste in sola lettura
MUTATING = re.compile(r'create|update|edit$|delete|move|rename|restore|reorder|classify|import|new|user_|reset|duplicate|make_room')


def _archive_urls():
    """(nome, url) di ogni rotta dell'app, con argomenti fittizi."""
    ns = get_resolver().namespace_dict['archive'][1]
    for name in sorted(k for k in ns.reverse_dict if isinstance(k, str)):
        params = ns.reverse_dict.getlist(name)[0][0][0][1]
        yield name, reverse(f'archive:{name}', kwargs={p: ('fond_1' if p == 'node_id' else 1) for p in params})


def run():
    from archimista_python.archive.models import Fond, Unit, UserProfile

    section("Ruoli e permessi")
    admin_user.refresh_from_db()

    def make(username, role):
        user = User.objects.create_user(username, password='Prova-9471-x')
        P.set_role(user, role)
        c = Client()
        c.force_login(user)
        return User.objects.get(pk=user.pk), c

    reader, rc = make('r_reader', P.READER)
    editor, ec = make('r_editor', P.EDITOR)
    admin, ac = make('r_admin', P.ADMIN)

    def role(user):
        return P.get_role(User.objects.get(pk=user.pk))

    def _default():
        assert P.get_role(User.objects.create_user('r_nuovo')) == P.READER
        u = User.objects.create_user('r_senza_profilo')
        UserProfile.objects.filter(user=u).delete()
        assert role(u) == P.READER
    test("Ruolo predefinito: sola lettura", _default)

    def _lists():
        names = {n for n, _ in _archive_urls()}
        assert len(names) > 100, len(names)
        read = {v.split(':')[1] for v in P.READ_VIEWS if v.startswith('archive:')}
        assert not read - names, read - names
        assert not {v.split(':')[1] for v in P.ADMIN_VIEWS} - names
        assert P.READ_POST_VIEWS <= P.READ_VIEWS and not P.ADMIN_VIEWS & P.READ_VIEWS
        assert not [n for n in read if MUTATING.search(n)], [n for n in read if MUTATING.search(n)]
        # viceversa: tutto ciò che è chiuso alla sola lettura è davvero una modifica
        assert not [n for n in names - read if not (MUTATING.search(n) or n == 'tree_move_to_trash')]
    test("Elenchi dei permessi coerenti con le URL", _lists)

    def _reader_matrix():
        before = Fond.objects.count(), Unit.objects.count(), User.objects.count()
        for name, url in _archive_urls():
            full = f'archive:{name}'
            if name in ('login', 'logout'):
                continue
            if full not in P.READ_VIEWS:
                assert rc.get(url).status_code == 403, f'GET {name}'
            if full not in P.READ_POST_VIEWS:
                for call in (rc.post, rc.put, rc.patch, rc.delete):
                    assert call(url).status_code == 403, f'{call.__name__} {name}'
        assert before == (Fond.objects.count(), Unit.objects.count(), User.objects.count())
    test("Sola lettura: ogni modifica rifiutata su tutte le URL", _reader_matrix)

    def _reader_reads():
        fond = Fond.objects.create(name='Fondo ruoli')
        for url in ('/', f'/fonds/{fond.pk}/', '/tree/', '/api/tree/', '/units/', '/search/?q=a', '/reports/',
                    '/export/aef/', '/password-change/'):
            assert rc.get(url).status_code == 200, url
        assert rc.get('/static/images/pdf-medium.png').status_code == 200
        page = rc.get('/').content.decode()
        assert 'class="read-only"' in page and '/import/aef/' not in page and 'href="/users/"' not in page
        assert 'class="read-only"' not in ec.get('/').content.decode()
        resp = rc.post('/api/tree/node/create/', json.dumps({'name': 'X'}), content_type='application/json')
        assert resp.status_code == 403 and resp.json()['status'] == 'error'
    test("Sola lettura: consulta ed esporta", _reader_reads)

    def _editor():
        assert ec.get('/fonds/new/').status_code == 200
        resp = ec.post('/api/tree/node/create/', json.dumps({'name': 'Da redattore'}),
                       content_type='application/json')
        assert resp.status_code == 200, resp.content
        fond = Fond.objects.get(name='Da redattore')
        assert (fond.created_by, fond.updated_by) == (editor.pk, editor.pk)
        resp = ac.put(f'/api/tree/node/{fond.pk}/rename/',
                      json.dumps({'name': 'Rinominato', 'created_by': 999, 'updated_by': 999}),
                      content_type='application/json')
        assert resp.status_code == 200, resp.content
        fond.refresh_from_db()
        assert (fond.created_by, fond.updated_by) == (editor.pk, admin.pk)
        for name, url in _archive_urls():
            if f'archive:{name}' in P.ADMIN_VIEWS:
                assert ec.get(url).status_code == 403 and ec.post(url).status_code == 403, name
    test("Redattore: modifica le schede ma non gli utenti; autore corretto", _editor)

    def _escalation():
        extra = {'role': 'admin', 'is_superuser': 'on', 'is_staff': 'on', 'user_permissions': '1', 'groups': '1'}
        for user, c in ((reader, rc), (editor, ec)):
            was = role(user)
            c.post(f'/users/{user.pk}/edit/', {'username': user.username, **extra})
            c.post('/users/new/', {'username': f'complice_{user.pk}', **extra})
            c.post(f'/users/{admin.pk}/reset-password/')
            c.post(f'/users/{admin.pk}/edit/', {'username': admin.username, 'role': 'reader'})
            c.post('/password-change/', {'old_password': 'sbagliata', 'new_password1': 'Aa-12345-zz',
                                         'new_password2': 'Aa-12345-zz', **extra})
            assert c.get('/admin/auth/user/').status_code == 302
            assert c.post(f'/admin/auth/user/{user.pk}/change/', extra).status_code == 302
            assert role(user) == was and not User.objects.filter(username=f'complice_{user.pk}').exists()
        assert role(admin) == P.ADMIN
        assert User.objects.get(pk=admin.pk).check_password('Prova-9471-x')
        # Il cambio della propria password, anche riuscito, non tocca il ruolo
        u, c = make('r_pwd', P.READER)
        c.post('/password-change/', {'old_password': 'Prova-9471-x', 'new_password1': 'Altra-8264-y',
                                     'new_password2': 'Altra-8264-y', **extra})
        u = User.objects.get(pk=u.pk)
        assert u.check_password('Altra-8264-y') and P.get_role(u) == P.READER and not u.is_staff
    test("Nessuno può aumentare i propri privilegi", _escalation)

    def _admin_manages():
        resp = ac.post('/users/new/', {'username': 'r_creato', 'role': 'editor', 'is_superuser': 'on'})
        password = re.search(r'id="temporary-password">([^<]+)<', resp.content.decode()).group(1)
        assert 'no-store' in resp['Cache-Control']
        user = User.objects.get(username='r_creato')
        assert P.get_role(user) == P.EDITOR and not user.is_superuser and not user.is_staff
        c = Client()
        assert c.login(username='r_creato', password=password)
        assert c.get('/').url == '/password-change/'
        # retrocesso: l'effetto è immediato, anche sulla sessione aperta
        UserProfile.objects.filter(user=user).update(must_change_password=False)
        assert c.get('/fonds/new/').status_code == 200
        data = {'username': 'r_creato', 'is_active': 'on'}
        ac.post(f'/users/{user.pk}/edit/', {**data, 'role': 'reader'})
        assert c.get('/fonds/new/').status_code == 403
        ac.post(f'/users/{user.pk}/edit/', {**data, 'role': 'admin'})
        assert c.get('/users/').status_code == 200
        ac.post(f'/users/{user.pk}/edit/', {**data, 'role': 'editor'})
        assert c.get('/users/').status_code == 403 and not User.objects.get(pk=user.pk).is_staff
        # nuova password e disattivazione chiudono la sessione
        ac.post(f'/users/{user.pk}/reset-password/')
        assert '/login/' in c.get('/').url
        c.force_login(User.objects.get(pk=user.pk))
        ac.post(f'/users/{user.pk}/edit/', {'username': 'r_creato', 'role': 'editor'})
        assert '/login/' in c.get('/').url
        assert ac.post(f'/users/{user.pk}/edit/', {**data, 'role': 'dio'}).status_code == 200
        assert role(user) == P.EDITOR
    test("Amministratore: crea, retrocede, disattiva, rigenera password", _admin_manages)

    def _admin_self():
        resp = ac.post(f'/users/{admin.pk}/edit/', {'username': 'r_admin', 'first_name': 'Ada', 'role': 'reader'})
        assert resp.status_code == 302
        me = User.objects.get(pk=admin.pk)
        assert me.first_name == 'Ada' and me.is_active and P.get_role(me) == P.ADMIN
        assert ac.post(f'/users/{admin.pk}/reset-password/').url == '/password-change/'
    test("Amministratore: non può togliersi il ruolo", _admin_self)

    def _initial_credentials():
        import tempfile
        from pathlib import Path
        from django.test import override_settings
        with tempfile.TemporaryDirectory() as tmp, override_settings(BASE_DIR=Path(tmp)):
            path = Path(tmp) / 'admin_credentials.txt'
            path.write_text('Username: r_cred\nPassword: x\n', encoding='utf-8')

            def change(username, old='Prova-9471-x'):
                _, c = make(username, P.READER)
                return c.post('/password-change/', {'old_password': old, 'new_password1': 'Altra-8264-y',
                                                    'new_password2': 'Altra-8264-y'}).status_code
            assert change('r_cre') == 302 and path.exists(), 'eliminato da un altro utente'
            assert change('r_cred', old='sbagliata') == 200 and path.exists()
            User.objects.get(username='r_cred').delete()
            assert change('r_cred') == 302 and not path.exists()
    test("Credenziali iniziali eliminate al cambio password", _initial_credentials)

    def _seed_admin_twice():
        import contextlib
        import io
        import seed_admin_user as seed
        for flag in (True, False):  # primo cambio non ancora fatto / già fatto
            user, _ = User.objects.get_or_create(username='admin')
            user.set_password('vecchia')
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={'must_change_password': flag})
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                seed.seed_admin_user()
            user = User.objects.get(username='admin')
            shown = re.search(r'password temporanea: (\S+)', out.getvalue()).group(1)
            assert user.check_password(shown) and user.archive_profile.must_change_password
    test("seed_admin_user: la password mostrata funziona sempre", _seed_admin_twice)

    def _get_no_side_effects():
        unit = Unit.objects.create(title='Unità GET')
        for action in ('move_up', 'move_down'):
            assert ec.get(f'/units/{unit.pk}/{action}/').status_code == 405
    test("Spostamento unità solo con POST", _get_no_side_effects)

    def _migration():
        from django.apps import apps
        old = User.objects.create_user('r_vecchio')
        UserProfile.objects.filter(user=old).delete()
        roles = {p.pk: p.role for p in UserProfile.objects.all()}
        importlib.import_module(
            'archimista_python.archive.migrations.0027_userprofile_role').keep_existing_access(apps, None)
        assert role(old) == P.EDITOR and role(admin) == P.ADMIN
        for pk, value in roles.items():
            UserProfile.objects.filter(pk=pk).update(role=value)
    test("Migrazione: gli account esistenti restano redattori", _migration)
