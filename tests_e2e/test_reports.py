"""Test E2E — report: scelta dei campi, anteprima e file generati."""


def _settings(page):
    page.click('text="Impostazioni report"')
    page.wait_for_selector('#report-settings.show')
    page.click('#report-settings button:text-is("Unità archivistica")')
    page.wait_for_selector('#settings-unit.show')


def _save(page):
    page.click('text="Salva e aggiorna"')
    page.wait_for_load_state('networkidle')


class TestReports:
    def test_choose_fields(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        page.goto(f'{base_url}/units/{unit_pk}/', wait_until='networkidle')
        fond = page.locator('a[href*="/fonds/"]').evaluate_all(
            r'''links => links.map(a => a.getAttribute('href')).find(h => /^\/fonds\/\d+\/$/.test(h))''')
        page.goto(f'{base_url}{fond.replace("/fonds/", "/reports/fond/")}', wait_until='networkidle')
        captions = page.locator('.report .unit .fldcaption')
        assert 'Titolo' not in captions.all_text_contents()

        _settings(page)
        boxes = page.locator('#settings-unit .report-field')
        page.click('#settings-unit [data-select="all"]')
        assert page.locator('#settings-unit .report-field:checked').count() == boxes.count()
        page.click('#settings-unit [data-select="none"]')
        assert page.locator('#settings-unit .report-field:checked').count() == 0
        page.check('#settings-unit [value="title.group"]')
        _save(page)
        assert set(captions.all_text_contents()) == {'Titolo'}

        # la scelta resta, vale per i file e si annulla con i valori predefiniti
        page.reload(wait_until='networkidle')
        assert set(captions.all_text_contents()) == {'Titolo'}
        for kind in ('pdf', 'rtf'):
            with page.expect_download() as download:
                page.click(f'text="Genera {kind.upper()}"')
            assert download.value.suggested_filename.endswith(f'.{kind}')
        _settings(page)
        page.click('#settings-unit [data-select="default"]')
        _save(page)
        assert 'Titolo' not in captions.all_text_contents()
