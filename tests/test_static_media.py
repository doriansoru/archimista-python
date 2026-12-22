"""Test: file statici locali e /media/ protetto, con DEBUG=False."""
import re
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import Client, override_settings

from tests import test, section, admin_user

TEMPLATES = Path(settings.BASE_DIR) / 'archimista_python' / 'archive' / 'templates'


def _body(resp):
    return b''.join(resp.streaming_content) if resp.streaming else resp.content


def run():
    section("Statici e media con DEBUG=False")

    # Client proprio: quello condiviso può essere stato disconnesso da altri moduli
    admin_user.refresh_from_db()
    client = Client()
    client.force_login(admin_user)

    def _test_debug_off():
        assert settings.DEBUG is False
    test("DEBUG spento per impostazione predefinita", _test_debug_off)

    def _test_no_cdn():
        pattern = re.compile(r'<(?:script|link|img)[^>]+(?:src|href)="(?:https?:)?//', re.I)
        found = [str(p) for p in TEMPLATES.rglob('*.html')
                 if pattern.search(p.read_text(encoding='utf-8'))]
        assert not found, f'Risorse esterne in: {found}'
    test("Nessuna risorsa esterna nei template", _test_no_cdn)

    def _test_static_served():
        html = Client().get('/login/').content.decode()
        urls = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
        assert len(urls) >= 7, urls
        urls += ['/static/images/pdf-medium.png', '/static/admin/css/base.css',
                 '/static/django_select2/django_select2.js']
        for url in urls:
            resp = Client().get(url)
            assert resp.status_code == 200, f'{url}: {resp.status_code}'
            assert _body(resp), url
            if url.endswith('.js'):
                assert 'javascript' in resp['Content-Type'], (url, resp['Content-Type'])
    test("Statici serviti anche senza login", _test_static_served)

    def _test_css_references():
        vendor = Path(finders.find('vendor'))
        for css in vendor.rglob('*.css'):
            for ref in re.findall(r'url\(["\']?([^"\')]+)', css.read_text(encoding='utf-8')):
                if ref.startswith(('data:', '#')):
                    continue
                target = css.parent / re.split(r'[?#]', ref)[0]
                assert target.exists(), f'{css.name}: manca {ref}'
    test("Font e immagini dei CSS presenti in locale", _test_css_references)

    def _test_pdf_fetcher():
        from archimista_python.archive.views.reports import _pdf_url_fetcher
        base = 'http://127.0.0.1:8000/'
        fetch = _pdf_url_fetcher(base)
        resp = fetch(base + 'static/vendor/bootstrap/bootstrap.min.css')
        assert resp.content_type == 'text/css' and resp.read(20)
        resp.close()
        assert fetch('data:text/plain,ciao').read() == b'ciao'
        for url in ('http://example.com/x.css', 'file:///etc/passwd', base + 'login/',
                    base + 'static/../settings.py', base + 'static/%2e%2e/settings.py'):
            try:
                fetch(url)
            except Exception:
                continue
            raise AssertionError(f'Risorsa accettata: {url}')
    test("PDF: solo risorse statiche locali", _test_pdf_fetcher)

    tmp = tempfile.mkdtemp()
    root = Path(tmp) / 'media'
    root.mkdir()
    (root / 'a.jpg').write_bytes(b'jpegdata')
    (root / 'a.html').write_text('<script>alert(1)</script>')
    (root / 'a.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    (Path(tmp) / 'segreto.txt').write_text('segreto')
    try:
        with override_settings(MEDIA_ROOT=root):
            def _test_media_anonymous():
                resp = Client().get('/media/a.jpg')
                assert resp.status_code == 302 and '/login/' in resp.url, resp.status_code
            test("Media: anonimo rimandato al login", _test_media_anonymous)

            def _test_media_logged_in():
                resp = client.get('/media/a.jpg')
                assert resp.status_code == 200 and _body(resp) == b'jpegdata'
                assert not resp.get('Content-Disposition', '').startswith('attachment')
                assert 'private' in resp['Cache-Control']
            test("Media: utente autenticato vede il file", _test_media_logged_in)

            def _test_media_active_content():
                for name in ('a.html', 'a.svg'):
                    resp = client.get(f'/media/{name}')
                    assert resp.status_code == 200
                    assert resp['Content-Disposition'] == 'attachment', name
                    assert resp['X-Content-Type-Options'] == 'nosniff'
                    resp.close()
            test("Media: HTML e SVG solo in download", _test_media_active_content)

            def _test_media_traversal():
                for url in ('/media/../segreto.txt', '/media/%2e%2e/segreto.txt',
                            '/media/x/..%2f..%2fsegreto.txt', '/media/manca.jpg', '/media/'):
                    resp = client.get(url)
                    # 400 = percorso fuori da MEDIA_ROOT (SuspiciousFileOperation)
                    assert resp.status_code in (400, 404), f'{url}: {resp.status_code}'
            test("Media: percorsi non validi rifiutati", _test_media_traversal)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
