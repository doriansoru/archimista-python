"""Test E2E: F1 apre il manuale in un'altra scheda, senza toccare la maschera."""


def test_f1(logged_in_page, base_url, unit_pk):
    page = logged_in_page
    page.goto(f'{base_url}/units/{unit_pk}/edit/')
    page.fill('[name=title]', 'Titolo a metà')
    with page.expect_popup() as popup:
        page.keyboard.press('F1')
    manual = popup.value
    manual.wait_for_load_state()
    assert manual.url.startswith(f'{base_url}/help/unita-e-tabella/#creare')
    assert manual.locator(':target').inner_text() == "Creare e modificare un'unità"
    assert page.input_value('[name=title]') == 'Titolo a metà'

    manual.fill('[name=q] >> nth=1', 'cestino')
    manual.keyboard.press('Enter')
    manual.click('article a >> text=Eliminare')
    manual.wait_for_url('**/help/complessi-e-albero/#eliminare')
