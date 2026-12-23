"""Il giro completo di chi scheda: conservatore, produttore, complesso, serie, unità, allegato, report, export, import."""
import re
import zipfile

from PIL import Image

from tests_e2e.test_form_helpers import _choose, _open


def _save(page, wanted):
    page.locator('form button[type="submit"]:not(.btn-outline-light)').last.click()
    page.wait_for_url(wanted)


def _download(page, action):
    with page.expect_download(timeout=20000) as download:
        action()
    return download.value


def test_walkthrough(logged_in_page, base_url, tmp_path):
    page = logged_in_page
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('response', lambda r: errors.append(f'{r.status} {r.url}') if r.status >= 400 else None)

    _open(page, f'{base_url}/custodians/new/')
    page.fill('[name="name"]', 'Archivio storico di Agliè')
    _save(page, re.compile(r'/custodians/\d+/$'))

    _open(page, f'{base_url}/creators/new/')
    assert page.is_visible('#preferred_name_hint')
    page.select_option('[name="creator_type"]', 'C')
    page.fill('[name="preferred_name-name"]:visible', 'Comunità di Agliè')
    _save(page, re.compile(r'/creators/\d+/$'))

    _open(page, f'{base_url}/fonds/new/')
    page.fill('[name="name"]', 'Giro completo')
    page.click('#relations-tab')
    _choose(page, 'rel_creator_fonds_fond-0-creator', 'Comunità di Agliè')
    _choose(page, 'rel_custodian_fonds_fond-0-custodian', 'Archivio storico di Agliè')
    _save(page, re.compile(r'/fonds/\d+/$'))
    fond_url = page.url

    page.click('text="Aggiungi serie"')
    page.wait_for_load_state('networkidle')
    page.fill('[name="name"]', 'Deliberazioni')
    _save(page, re.compile(r'/fonds/\d+/$'))
    assert page.url != fond_url

    page.click('text="+ Aggiungi Unità"')
    page.wait_for_load_state('networkidle')
    page.fill('[name="title"]', 'Registro del giro')
    page.fill('[name="folder_number"]', '1')
    page.fill('[name="file_number"]', '2')
    page.click('button:has-text("Calcola"):visible')
    assert page.input_value('[name="reference_number"]') == 'b. 1, fasc. 2'
    _save(page, re.compile(r'/fonds/\d+/$'))
    page.click('a:has-text("Registro del giro")')
    page.wait_for_url(re.compile(r'/units/\d+/$'))
    unit_url = page.url

    image = tmp_path / 'carta è.png'
    Image.new('RGB', (300, 300), '#334455').save(image)
    _open(page, f'{unit_url}digital-objects/new/')
    page.set_input_files('[name="asset_file"]', str(image))
    _save(page, '**/digital-objects/')
    page.wait_for_load_state('networkidle')  # la miniatura deve esserci: altrimenti 404 in errors

    fond_pk = fond_url.rstrip('/').split('/')[-1]
    for report, kind in (('', 'pdf'), ('', 'rtf'), ('summary/', 'pdf'), ('units/', 'xlsx'), ('labels/', 'pdf'), ('creators/', 'pdf')):
        _open(page, f'{base_url}/reports/fond/{fond_pk}/{report}')
        file = _download(page, lambda: page.evaluate(
            "kind => { const a = document.createElement('a'); a.href = '?format=' + kind; a.download = '';"
            " document.body.append(a); a.click(); }", kind))
        assert open(file.path(), 'rb').read(4) in (b'%PDF', b'{\\rt', b'PK\x03\x04'), (report, kind)

    _open(page, f'{base_url}/export/aef/')
    page.select_option('[name="fond_id"]', fond_pk)
    file = _download(page, lambda: page.click('button:has-text("Esporta")'))
    package = tmp_path / file.suggested_filename
    file.save_as(package)
    assert any(name.endswith('original.png') for name in zipfile.ZipFile(package).namelist())

    _open(page, f'{base_url}/import/aef/')
    page.set_input_files('input[type="file"]', str(package))
    page.click('button:has-text("Avvia")')
    page.wait_for_url(re.compile(r'/import/\d+/$'))
    text = page.inner_text('body')
    assert 'Complessi archivistici: 2' in text and 'Oggetti digitali: 1' in text and 'Possibili doppioni' in text
    page.click('a:has-text("Annulla import")')
    page.wait_for_load_state('networkidle')
    _save(page, '**/import/aef/')

    _open(page, f'{unit_url}digital-objects/')
    page.click('.card a:has-text("Elimina")')  # toglie anche il file: la prova non lascia niente in media/
    page.wait_for_load_state('networkidle')
    _save(page, '**/digital-objects/')
    assert not errors, errors


def test_reorder_units(logged_in_page, base_url):
    """La nuova prende il posto 121: si cambia la segnatura provvisoria e si riordina."""
    page = logged_in_page
    _open(page, f'{base_url}/fonds/new/')
    page.fill('[name="name"]', 'Fotografie')
    _save(page, re.compile(r'/fonds/\d+/$'))
    for title, number in (('Foto A', 120), ('Foto B', 122), ('Foto C', 121)):
        page.click('text="+ Aggiungi Unità"')
        page.wait_for_load_state('networkidle')
        page.fill('[name="title"]', title)
        page.fill('[name="tmp_reference_number"]', str(number))
        _save(page, re.compile(r'/fonds/\d+/$'))
    titles = page.locator('.list-group-item h6 a')
    assert titles.all_inner_texts() == ['Foto A', 'Foto B', 'Foto C']
    page.click('button:has-text("Riordina"):visible')
    page.wait_for_selector('#reorder-modal.show')
    page.click('#reorder-modal button[type="submit"]')
    page.wait_for_selector('text=Unità riordinate')
    assert titles.all_inner_texts() == ['Foto A', 'Foto C', 'Foto B']
