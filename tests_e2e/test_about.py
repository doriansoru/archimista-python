"""Test E2E: "Informazioni su Archimista" si apre in una finestra, senza lasciare la maschera."""


def test_about_window(logged_in_page, base_url, unit_pk):
    page = logged_in_page
    page.goto(f'{base_url}/units/{unit_pk}/edit/')
    page.fill('[name=title]', 'Titolo a metà')
    page.click('#navbarDropdownUtente')
    page.click('#about-link')
    page.wait_for_selector('#about-window.show')
    assert 'Provincia di Lucca' in page.inner_text('#about-window')
    page.click('#about-window .btn-close')
    page.wait_for_selector('#about-window', state='hidden')
    assert page.input_value('[name=title]') == 'Titolo a metà'
