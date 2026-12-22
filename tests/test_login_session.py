"""Test: blocco dei login falliti, scadenza della sessione, link esterni."""
import time
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.cache import caches
from django.test import Client, override_settings
from django.utils import timezone

from tests import test, section, admin_user

PWD = 'Prova-9471-x'


def run():
    section("Login, sessione e link esterni")
    admin_user.refresh_from_db()
    cache = caches['login']

    def login(c, username, password, path='/login/', ip='10.0.0.1'):
        return c.post(path, {'username': username, 'password': password}, REMOTE_ADDR=ip)

    def fail(username, times, **kw):
        for _ in range(times):
            resp = login(Client(), username, 'sbagliata', **kw)
            assert resp.status_code == 200
        return resp.content.decode()

    User.objects.create_user('l_utente', password=PWD)
    User.objects.create_superuser('l_admin', password=PWD)

    def _lock():
        cache.clear()
        assert 'non corretti' in fail('l_utente', 4)
        assert 'accesso bloccato per 15 minuti' in fail('l_utente', 1)
        c = Client()
        assert login(c, 'l_utente', PWD).status_code == 200 and '_auth_user_id' not in c.session
        assert login(Client(), 'L_UTENTE', PWD).status_code == 200
        # altro computer e altro utente non sono bloccati
        assert login(Client(), 'l_utente', PWD, ip='10.0.0.2').status_code == 302
        assert login(Client(), 'l_admin', PWD).status_code == 302
    test("Blocco dopo 5 tentativi, solo per quell'utente e computer", _lock)

    def _lock_expires():
        cache.clear()
        with override_settings(LOGIN_LOCK_SECONDS=1):
            fail('l_utente', 7)
            assert login(Client(), 'l_utente', PWD).status_code == 200
            time.sleep(1.1)
            assert login(Client(), 'l_utente', PWD).status_code == 302
    test("Il blocco scade e non si prolunga", _lock_expires)

    def _reset():
        cache.clear()
        for _ in range(3):
            fail('l_utente', 4)
            assert login(Client(), 'l_utente', PWD).status_code == 302
    test("Un login riuscito azzera il conteggio", _reset)

    def _admin_site():
        cache.clear()
        fail('l_admin', 5, path='/admin/login/')
        for path in ('/admin/login/', '/login/'):
            assert login(Client(), 'l_admin', PWD, path=path).status_code == 200, path
        cache.clear()
        # nomi inesistenti: stesso comportamento, non si scopre chi ha un account
        assert 'accesso bloccato' in fail('l_inesistente', 5)
        cache.clear()
    test("Blocco valido anche su /admin/ e per nomi inesistenti", _admin_site)

    def _session():
        c = Client()
        resp = login(c, 'l_utente', PWD, ip='10.0.0.3')
        cookie = resp.cookies['sessionid']
        assert cookie['max-age'] == '' and cookie['expires'] == '', 'cookie persistente'
        key = c.session.session_key
        left = Session.objects.get(pk=key).expire_date - timezone.now()
        assert timedelta(hours=7, minutes=59) < left <= timedelta(hours=8), left

        # attività: rinnovata, ma non a ogni richiesta
        c.get('/')
        first = Session.objects.get(pk=key).expire_date
        c.get('/')
        assert Session.objects.get(pk=key).expire_date == first
        with mock.patch('archimista_python.archive.middleware.time.time', return_value=time.time() + 400):
            c.get('/')
        assert Session.objects.get(pk=key).expire_date > first
        # inattività oltre il limite
        Session.objects.filter(pk=key).update(expire_date=timezone.now() - timedelta(seconds=1))
        assert '/login/' in c.get('/').url
    test("Sessione: 8 ore di inattività e chiusura del browser", _session)

    def _links():
        from archimista_python.archive import models as M
        from archimista_python.archive.templatetags.archive_links import external_link
        for bad in ('javascript:alert(1)', ' JaVaScRiPt:alert(1)', 'java\tscript:alert(1)', 'data:text/html,x',
                    'vbscript:x', '//evil.example', 'http:javascript', 'http://[rotto', '', None):
            assert '<a' not in str(external_link(bad)), bad
        assert 'href="https://example.org/?a=1&amp;b=2"' in external_link(' https://example.org/?a=1&b=2 ')
        quoted = external_link('http://x.it/"onclick="alert(1)')
        assert '"onclick' not in quoted, quoted

        c = Client()
        c.force_login(admin_user)
        for cls, field, owner, path in (
                (M.FondUrl, 'fond', M.Fond.objects.create(name='L'), 'fonds'),
                (M.CreatorUrl, 'creator', M.Creator.objects.create(creator_type='C'), 'creators'),
                (M.CustodianUrl, 'custodian', M.Custodian.objects.create(), 'custodians'),
                (M.ProjectUrl, 'project', M.Project.objects.create(name='L'), 'projects'),
                (M.SourceUrl, 'source', M.Source.objects.create(title='L'), 'sources')):
            cls.objects.create(**{field: owner}, url='javascript:alert(1)<b>')
            cls.objects.create(**{field: owner}, url='https://example.org/ok')
            page = c.get(f'/{path}/{owner.pk}/').content.decode()
            assert 'href="javascript' not in page, path
            assert 'javascript:alert(1)&lt;b&gt;' in page, path
            assert 'href="https://example.org/ok"' in page, path
    test("Link esterni: solo http e https", _links)
