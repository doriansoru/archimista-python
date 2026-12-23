"""Test E2E — suggerimenti nei campi delle schede speciali e ICCD."""


def _options(page, name, text=None):
    field = page.locator(f'[name="{name}"]')
    field.evaluate('f => { f.blur(); f.removeAttribute("list"); }')
    field.focus()
    if text is not None:
        field.fill(text)
    page.wait_for_function('n => document.querySelector(`[name="${n}"]`).list', arg=name)
    page.wait_for_timeout(300)
    return field.evaluate('f => [...f.list.options].map(o => o.value)')


def _show(page, tab):
    page.click(f'[data-bs-target="{tab}"]')
    page.wait_for_selector(f'{tab}.show')


def test_suggestions(logged_in_page, base_url, unit_pk):
    page = logged_in_page
    page.set_default_timeout(5000)
    page.goto(f'{base_url}/units/{unit_pk}/edit/', wait_until='networkidle')
    _show(page, '#physical')
    assert 'pergamena' in _options(page, 'medium', '')
    # gli elenchi dipendono dal tipo di scheda speciale
    page.evaluate('''() => { const s = document.getElementById('id_unit_sc2_tsk'); s.value = 'S';
                             s.dispatchEvent(new Event('change', {bubbles: true})); }''')
    prints = _options(page, 'medium', '')
    assert 'ialografia' in prints and 'pellicola' not in prints
    techniques = page.locator('[data-prefix="sc2_techniques"]')
    techniques.locator('.row-add').last.click()
    name = techniques.locator('input[name$="-mtct"]').last.get_attribute('name')
    assert len(_options(page, name, '')) == 170
    found = _options(page, name, 'ACQUAF')
    assert found and all('acquaf' in t for t in found)
    # testo libero: nessun suggerimento, il valore resta
    assert _options(page, name, 'tecnica mai vista') == []
    assert page.input_value(f'[name="{name}"]') == 'tecnica mai vista'

    _show(page, '#iccd')
    options = _options(page, 'iccd_tech-mtx', '')
    assert 'BN' in options and page.evaluate(
        "() => [...document.querySelector('#unit-suggestions').options].some(o => o.label.includes('bianco'))")
    assert _options(page, 'iccd-denomination', 'zuppi') == ['zuppiera', 'coperchio di zuppiera']  # prima chi comincia così
    wood = _options(page, 'iccd_tech-mtc', 'legno')
    assert len(wood) == 200 and wood[0].startswith('legno')
    assert 'architetto' in _options(page, 'iccd_authors-0-role', '')
    assert 'alterazioni chimiche' in _options(page, 'iccd_damages-0-code', '')
