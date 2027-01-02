"""Test E2E — righe delle schede speciali: aggiungere, nidificare, nascondere, salvare."""

TEXTS = '''() => [...document.querySelectorAll('.row-group input, .row-group textarea, .row-group select')]
    .filter(f => !['hidden', 'checkbox'].includes(f.type)).map(f => [f.name, f.value])'''


def _open(page, base_url, unit_pk, tab='description'):
    page.goto(f'{base_url}/units/{unit_pk}/edit/', wait_until='networkidle')
    page.click(f'#{tab}-tab')
    page.wait_for_selector(f'#{tab}.show')


def _save(page):
    page.click('button[type="submit"].btn-lg')
    page.wait_for_load_state('networkidle')
    errors = page.locator('.errorlist, .alert-danger').all_text_contents()
    assert page.locator('#saved-at').count(), (errors, page.title(), page.locator('body').inner_text()[:300])


class TestSpecialCards:
    def test_sc2_rows(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        _open(page, base_url, unit_pk)
        page.select_option('#id_unit_type_term', label='Unità documentaria')
        page.select_option('#id_unit_sc2_tsk', 'DT')
        page.fill('[name="sc2_authors-0-autn"]', 'Rossi')
        page.fill('[name="sc2_authors-0-sc2_attribution_reasons-0-autm"]', 'firma')
        page.click('text="+ Aggiungi autore"')
        page.fill('[name="sc2_authors-1-autn"]', 'Bianchi')
        page.fill('[name="sc2_authors-1-sc2_attribution_reasons-0-autm"]', 'stile')
        page.locator('text="+ Aggiungi motivo dell\'attribuzione"').nth(1).click()
        page.fill('[name="sc2_authors-1-sc2_attribution_reasons-1-autm"]', 'documento')
        page.fill('[name="cmmr"]', 'C 7')
        # nascondere e mostrare di nuovo non perde quanto scritto
        page.select_option('#id_unit_sc2_tsk', 'F')
        assert not page.is_visible('[name="cmmr"]') and page.is_visible('[name="lrc"]')
        page.select_option('#id_unit_type_term', label='Fascicolo o altra unità complessa')
        assert not page.is_visible('#unit_sc2_authors')
        page.select_option('#id_unit_type_term', label='Unità documentaria')
        page.select_option('#id_unit_sc2_tsk', 'DT')
        assert page.input_value('[name="cmmr"]') == 'C 7'
        assert not page.is_checked('[name="sc2_authors-0-DELETE"]')
        page.click('#physical-tab')
        page.click('text="+ Aggiungi scala"')
        page.fill('[name="sc2_scales-1-sca"]', '1:50')
        _save(page)

        _open(page, base_url, unit_pk)
        found = dict(page.evaluate(TEXTS))
        assert found['sc2_authors-0-sc2_attribution_reasons-0-autm'] == 'firma'
        assert found['sc2_authors-1-autn'] == 'Bianchi'
        assert found['sc2_authors-1-sc2_attribution_reasons-1-autm'] == 'documento'
        assert found['sc2_scales-0-sca'] == '1:50' and 'sc2_scales-1-sca' not in found
        assert page.is_visible('[name="sc2_authors-1-autn"]')
        _save(page)
        _open(page, base_url, unit_pk)
        assert dict(page.evaluate(TEXTS)) == found
        page.check('[name="sc2_authors-0-DELETE"]')
        _save(page)
        _open(page, base_url, unit_pk)
        found = dict(page.evaluate(TEXTS))
        assert found['sc2_authors-0-autn'] == 'Bianchi' and 'sc2_authors-1-autn' not in found

    def test_file_rows(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        _open(page, base_url, unit_pk)
        page.select_option('#id_unit_type_term', label='Fascicolo o altra unità complessa')
        page.select_option('#id_unit_file_type', 'fascicolo personale')
        page.fill('[name="fsc_organizations-0-organization"]', 'Ferrovie')
        page.click('text="+ Aggiungi organizzazione"')
        page.fill('[name="fsc_organizations-1-organization"]', 'Poste')
        page.fill('[name="fsc_opens-0-open"]', '1950-04-03')
        _save(page)
        page.goto(f'{base_url}/units/{unit_pk}/', wait_until='networkidle')
        page.click('#detail-fsc-tab')
        text = page.locator('#detail-fsc').inner_text()
        assert 'Ferrovie' in text and 'Poste' in text and '03/04/1950' in text

        # da personale a edilizia: i dati del fascicolo personale si eliminano, come in Ruby
        _open(page, base_url, unit_pk)
        assert page.input_value('[name="fsc_opens-0-open"]') == '1950-04-03'
        page.select_option('#id_unit_file_type', 'fascicolo di edilizia')
        assert not page.is_visible('#unit_fsc_organizations')
        page.fill('[name="fe_contexts-0-license_date"]', '1960-05-04')
        page.fill('[name="fe_contexts-0-request"]', 'Sopraelevazione')
        page.click('#physical-tab')
        page.click('text="+ Aggiungi progettista"')
        page.fill('[name="fe_designers-0-designer_name"]', 'Verdi')
        page.fill('[name="fe_designers-1-designer_name"]', 'Neri')
        _save(page)
        _open(page, base_url, unit_pk, 'physical')
        found = dict(page.evaluate(TEXTS))
        assert found['fe_contexts-0-license_date'] == '1960-05-04'
        assert found['fe_designers-1-designer_name'] == 'Neri'
        assert found['fsc_organizations-0-organization'] == ''
        assert not page.is_visible('#unit_fsc_organizations') and page.is_visible('#unit_fe_designers')
