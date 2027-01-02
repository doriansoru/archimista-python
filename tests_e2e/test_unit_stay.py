"""Test E2E: dopo Salva la maschera dell'unità resta aperta; Precedente e Successiva."""
import re

from tests_e2e.test_form_helpers import _open


def test_save_and_move_on(logged_in_page, base_url, fond_pk):
    page = logged_in_page
    page.goto(f'{base_url}/fonds/{fond_pk}/units/edit/')
    page.evaluate('''url => $.post(url, {count: 2, title: 'Di seguito'})''', f'/fonds/{fond_pk}/units/create/')
    page.goto(f'{base_url}/fonds/{fond_pk}/', wait_until='networkidle')
    links = page.locator('a[href$="/edit/"][title="Modifica"]')
    urls = links.evaluate_all('found => found.map(a => a.href)')
    first, second = urls[-2:]

    _open(page, first, '#physical-tab')
    page.fill('#id_unit_medium', 'carta')
    page.evaluate("window.scrollTo({top: 150, behavior: 'instant'})")
    scrolled = page.evaluate('window.scrollY')
    place = page.locator('#next-unit').bounding_box()
    page.evaluate("document.getElementById('unit-form').requestSubmit()")  # click() può scorrere la pagina
    page.wait_for_selector('#saved-at')
    page.wait_for_load_state('networkidle')
    # stessa unità, stessa linguetta, stesso punto
    assert page.url == first and page.input_value('#id_unit_medium') == 'carta'
    assert page.is_visible('#physical') and not page.is_visible('#description')
    assert scrolled == 150 and abs(page.evaluate('window.scrollY') - scrolled) < 5

    assert page.locator('#next-unit').bounding_box() == place  # l'ora non sposta i pulsanti

    # niente da salvare: nessuna domanda, e resta la linguetta
    questions = []
    page.once('dialog', lambda d: (questions.append(d.message), d.dismiss()))
    page.click('#next-unit')
    page.wait_for_url(second)
    page.wait_for_load_state('networkidle')
    assert not questions and page.is_visible('#physical') and page.locator('#next-unit.disabled').count() == 1

    # modifiche non salvate: si chiede, e si può restare
    page.fill('#id_unit_medium', 'pergamena')
    page.click('#previous-unit')
    page.wait_for_timeout(300)
    assert 'non salvate' in questions[0] and page.url == second and page.input_value('#id_unit_medium') == 'pergamena'
    page.once('dialog', lambda d: d.accept())
    page.click('text="Chiudi"')
    page.wait_for_url(re.compile(r'/fonds/\d+/#unita-\d+$'))

    # rifiutata dal server: errori in vista, non è salvata
    _open(page, second)
    page.fill('[name="title"]', '')
    page.click('text="Salva unità"')
    page.wait_for_selector('.alert-danger')
    page.wait_for_load_state('networkidle')
    assert page.evaluate('window.scrollY') == 0
    asked = []
    page.once('dialog', lambda d: (asked.append(d.message), d.dismiss()))
    page.click('#previous-unit')
    page.wait_for_timeout(300)
    assert asked
