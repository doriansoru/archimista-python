"""Un amministratore crea un utente in sola lettura, che accede e consulta."""


def test_reader_account_flow(logged_in_page, browser, base_url, fond_pk):
    page = logged_in_page
    page.goto(f'{base_url}/users/new/')
    page.fill('#id_username', 'e2ereader')
    page.select_option('#id_role', 'reader')
    page.click('#user-form button[type=submit]')
    password = page.inner_text('#temporary-password')

    context = browser.new_context()
    try:
        p = context.new_page()
        p.goto(f'{base_url}/login/')
        p.fill('input[name=username]', 'e2ereader')
        p.fill('input[name=password]', password)
        p.press('input[name=password]', 'Enter')
        p.wait_for_url('**/password-change/')
        p.fill('#id_old_password', password)
        p.fill('#id_new_password1', 'Lettura-5823-q')
        p.fill('#id_new_password2', 'Lettura-5823-q')
        p.click('button:has-text("Cambia password")')
        p.wait_for_url(f'{base_url}/')

        p.goto(f'{base_url}/fonds/{fond_pk}/')
        assert p.locator(f'a[href="/fonds/{fond_pk}/edit/"]').count() > 0
        for link in p.locator('a[href$="/edit/"], a[href$="/delete/"], #btn-mass-classify').all():
            assert not link.is_visible()
        assert p.locator('a[href*="/reports/fond/"]').first.is_visible()

        p.goto(f'{base_url}/tree/')
        p.wait_for_selector('#archive-tree .jstree-anchor')
        assert not p.locator('#tree-create-node').is_visible()
        assert p.evaluate("""() => {
            const t = $('#archive-tree').jstree(true);
            return t.rename_node(t.get_node('#').children[0], 'X');
        }""") is False
        assert p.goto(f'{base_url}/fonds/{fond_pk}/edit/').status == 403
    finally:
        context.close()

    page.goto(f'{base_url}/fonds/{fond_pk}/')
    assert page.locator(f'a[href="/fonds/{fond_pk}/edit/"]').first.is_visible()
