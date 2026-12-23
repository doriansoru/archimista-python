"""Test E2E — scheda ICCD e aggiunta di righe nelle maschere."""


class TestIccdTab:
    def test_iccd_saved_and_kept(self, logged_in_page, base_url, unit_pk):
        """Si compila la scheda, si aggiunge un autore, si risalva: resta tutto."""
        page, url = logged_in_page, f'{base_url}/units/{unit_pk}/edit/'
        page.goto(url, wait_until='networkidle')
        page.click('#iccd-tab')
        page.fill('#id_iccd-denomination', 'dipinto')
        page.fill('#id_iccd_authors-0-name', 'Rossi')
        page.click('#iccd_authors_formset + button')
        page.fill('#id_iccd_authors-1-name', 'Bianchi')
        for _ in range(2):
            page.evaluate("document.getElementById('id_iccd-denomination').form.requestSubmit()")
            page.wait_for_url(lambda u: '/edit/' not in u, timeout=10000)
            page.goto(url, wait_until='networkidle')
            page.click('#iccd-tab')
            assert page.input_value('#id_iccd-denomination') == 'dipinto'
            assert page.input_value('#id_iccd_authors-0-name') == 'Rossi'
            assert page.input_value('#id_iccd_authors-1-name') == 'Bianchi'


class TestAddRows:
    def test_unit_rows(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        page.goto(f'{base_url}/units/{unit_pk}/edit/', wait_until='networkidle')
        page.evaluate("document.querySelector('#unit_url_formset + button').click()")
        assert page.locator('#id_unit_urls-1-url').count() == 1
        assert page.input_value('#id_unit_urls-TOTAL_FORMS') == '2'

    def test_creator_and_custodian_rows(self, logged_in_page, base_url):
        page = logged_in_page
        for path, prefix in (('creators', 'relcreatorsource_set'), ('custodians', 'rel_custodian_sources')):
            page.goto(f'{base_url}/{path}/new/', wait_until='networkidle')
            before = int(page.input_value(f'#id_{prefix}-TOTAL_FORMS'))
            page.evaluate(f"document.querySelector('.add-formset-link[data-prefix=\"{prefix}\"]').click()")
            assert page.locator(f'#id_{prefix}-{before}-pages').count() == 1, path
            assert page.input_value(f'#id_{prefix}-TOTAL_FORMS') == str(before + 1)
