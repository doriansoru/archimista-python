"""Maschere: suggerimenti, righe aggiunte con menu di ricerca, pulsanti "Calcola"."""


def _open(page, url, tab=None):
    page.goto(url, wait_until='networkidle')
    if tab:
        page.click(tab)
        page.wait_for_timeout(200)


def _suggested(page, field, text, wanted):
    """Aspetta che fra i suggerimenti del campo ci sia la voce."""
    page.fill(f'[name="{field}"]', text)
    page.wait_for_function(
        'wanted => [...document.querySelectorAll("#suggestions:not([hidden]) [role=option]")]'
        '.some(o => o.dataset.value === wanted)', arg=wanted)


def _choose(page, select_name, text):
    """Sceglie da un menu con ricerca, come farebbe una persona."""
    page.locator(f'[name="{select_name}"] + .select2-container').click()
    page.keyboard.type(text)
    page.locator('.select2-results__option', has_text=text).first.click()


def test_added_rows_have_search(logged_in_page, base_url, fond_pk):
    """La seconda riga ha un menu che cerca, vuoto anche se la prima è piena."""
    page = logged_in_page
    _open(page, f'{base_url}/fonds/{fond_pk}/edit/')
    _choose(page, 'fond_langs-0-code', 'Latino')
    page.click('.add-formset-btn[data-prefix="fond_langs"]')
    assert page.input_value('[name="fond_langs-1-code"]') == ''
    _choose(page, 'fond_langs-1-code', 'Greco antico (')
    assert page.input_value('[name="fond_langs-0-code"]') == 'lat'
    assert page.input_value('[name="fond_langs-1-code"]') == 'grc'


def test_fond_creator_relation(logged_in_page, base_url, fond_pk):
    """Produttore nuovo con sede suggerita, poi collegato al complesso in una riga aggiunta."""
    page = logged_in_page
    _open(page, f'{base_url}/creators/new/')
    page.select_option('[name="creator_type"]', 'C')
    page.fill('[name="preferred_name-name"]:visible', 'Comune di Prova')
    _suggested(page, 'residence', 'agli', 'Agliè (TO)')
    page.fill('[name="residence"]', 'Agliè (TO)')
    page.locator('form button[type="submit"]:visible').last.click()
    page.wait_for_url('**/creators/*/')
    _open(page, f'{base_url}/fonds/{fond_pk}/edit/', '#relations-tab')
    page.click('text="+ Aggiungi soggetto produttore"')
    _choose(page, 'rel_creator_fonds_fond-1-creator', 'Comune di Prova')
    page.click('text="Salva fondo"')
    page.wait_for_url(f'**/fonds/{fond_pk}/')
    assert 'Comune di Prova' in page.content()


def test_editor_suggestions(logged_in_page, base_url, fond_pk):
    page = logged_in_page
    _open(page, f'{base_url}/editors/new/')
    page.fill('[name="first_name"]', 'Ada')
    page.fill('[name="last_name"]', 'Bianchi')
    page.locator('form button[type="submit"]:visible').last.click()
    page.wait_for_load_state('networkidle')
    _open(page, f'{base_url}/fonds/{fond_pk}/edit/', '#editors-tab')
    _suggested(page, 'fond_editors-0-name', 'bian', 'Ada Bianchi')
    # chi non ricorda il nome: basta un clic, senza scrivere
    page.fill('[name="fond_editors-0-name"]', '')
    page.keyboard.press('Escape')
    page.click('[name="fond_editors-0-qualifier"]')
    page.click('[name="fond_editors-0-name"]')
    page.click('#suggestions [role="option"]:has-text("Ada Bianchi")')
    assert page.input_value('[name="fond_editors-0-name"]') == 'Ada Bianchi'
    assert page.locator('#suggestions').is_hidden()
    # anche nelle righe aggiunte, e dalla tastiera
    page.click('.add-formset-btn[data-prefix="fond_editors"], .add-formset-link[data-prefix="fond_editors"]')
    page.focus('[name="fond_editors-1-name"]')
    page.wait_for_selector('#suggestions [role="option"]')
    page.keyboard.press('ArrowDown')
    page.keyboard.press('Enter')
    assert page.input_value('[name="fond_editors-1-name"]') == 'Ada Bianchi'


def test_calculate_buttons(logged_in_page, base_url, unit_pk):
    page = logged_in_page
    messages = []
    page.on('dialog', lambda d: (messages.append(d.message), d.accept()))
    _open(page, f'{base_url}/units/{unit_pk}/edit/')
    page.fill('[name="reference_number"]', '')
    page.fill('[name="folder_number"]', '')
    page.click('[data-calculate="reference"]')
    assert 'non devono essere vuoti' in messages[-1]
    page.fill('[name="folder_number"]', '3')
    page.fill('[name="file_number"]', '12')
    page.click('[data-calculate="reference"]')
    assert page.input_value('[name="reference_number"]') == 'b. 3, fasc. 12'
    # fascicolo personale: il titolo già scritto si sostituisce solo con la conferma
    unit_type = page.locator('[name="unit_type_term"] option', has_text='ascicolo').first.get_attribute('value')
    page.select_option('[name="unit_type_term"]', unit_type)
    page.select_option('[name="file_type"]', 'fascicolo personale')
    page.fill('[name="fsc_surname"]', 'Rossi')
    page.fill('[name="fsc_name"]', 'Mario')
    page.check('[name="unit_events-0-start_date_format"][value="Y"]')
    page.check('[name="unit_events-0-equal_bounds"]')
    page.fill('[name="unit_events-0-start_date_from_year"]', '1901')
    page.click('[data-calculate="personal"]')
    assert 'Sostituire' in messages[-1]
    assert page.input_value('[name="title"]') == 'Rossi, Mario [ ?-?-1901 / ?-?-1901 ]'
    page.select_option('[name="file_type"]', 'fascicolo di edilizia')
    page.fill('[name="fe_identifications-0-code"]', 'X')
    page.fill('[name="fe_identifications-0-category"]', '10')
    page.fill('[name="fe_identifications-0-file_year"]', '1950')
    page.click('[data-calculate="building"]')
    assert page.input_value('[name="fe_contexts-0-classification"]') == 'X-10.1950'


def test_save_always_visible(logged_in_page, base_url, fond_pk, unit_pk):
    """Nelle maschere lunghe "Salva" si vede senza scorrere."""
    page = logged_in_page
    for url in (f'/units/{unit_pk}/edit/', f'/fonds/{fond_pk}/edit/', '/creators/new/', '/custodians/new/',
                '/projects/new/', '/sources/new/', '/anagraphics/new/', '/document-forms/new/', '/institutions/new/'):
        _open(page, base_url + url)
        box = page.locator('.form-actions button[type="submit"]').bounding_box()
        assert box['y'] + box['height'] <= page.viewport_size['height'], (url, box)
