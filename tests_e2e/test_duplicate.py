"""Test E2E: Duplica un'unità; l'avviso sulla segnatura segue quello che si scrive."""


def test_duplicate_unit(logged_in_page, base_url, unit_pk):
    page = logged_in_page
    page.goto(f'{base_url}/units/{unit_pk}/duplicate/')
    page.fill('[name=reference_number]', 'b. 9, fasc. 1')
    assert not page.is_visible('#final-used')
    page.click('text=Crea la copia')
    page.wait_for_url('**/edit/')
    assert page.is_visible('text=Copia creata')
    copy = page.url.split('/')[-3]
    assert copy != str(unit_pk)

    page.goto(f'{base_url}/units/{copy}/')
    page.click('a[href$="/duplicate/"]')
    assert page.input_value('[name=reference_number]') == 'b. 9, fasc. 1'
    assert page.is_visible('#final-used')
    page.fill('[name=reference_number]', 'b. 9, fasc. 2')
    assert not page.is_visible('#final-used')
    page.click('text=Annulla')
    page.wait_for_url(f'**/units/{copy}/')
