"""L'app deve funzionare senza connessione: nessuna richiesta fuori dal server locale."""


def test_pages_work_offline(logged_in_page, base_url, fond_pk, unit_pk):
    page = logged_in_page
    external, failed, js_errors = [], [], []

    def route(r):
        if r.request.url.startswith((base_url, 'data:', 'blob:')):
            r.continue_()
        else:
            external.append(r.request.url)
            r.abort()

    page.route('**/*', route)
    page.on('response', lambda r: failed.append((r.status, r.url)) if r.status >= 400 else None)
    page.on('pageerror', lambda e: js_errors.append(str(e)))

    for path in ('/', '/tree/', f'/fonds/{fond_pk}/', f'/fonds/{fond_pk}/edit/',
                 f'/units/{unit_pk}/', f'/units/{unit_pk}/edit/'):
        resp = page.goto(f'{base_url}{path}', wait_until='networkidle')
        assert resp.status == 200, f'{path}: {resp.status}'
        assert page.evaluate(
            "() => !!(window.jQuery && jQuery.fn.jstree && window.bootstrap)"), path
        assert page.evaluate(
            "async () => (await document.fonts.load('16px bootstrap-icons')).length > 0"), path

    assert not external, external
    assert not js_errors, js_errors
    assert not [f for f in failed if 'favicon' not in f[1]], failed
