"""Test E2E: "Modifica livello" mette un'unità sotto un'altra e la riporta su."""

import re


def _new_unit(page, base_url, fond_pk, title):
    page.goto(f'{base_url}/fonds/{fond_pk}/units/edit/')
    page.click('text=+ Aggiungi unità')
    page.fill('#add-unit-title', title)
    with page.expect_navigation():
        page.click('#add-modal button[type=submit]')
    href = page.locator('#units-table tr', has=page.locator('textarea', has_text=title)).locator('a').get_attribute('href')
    return re.search(r'/units/(\d+)/', href)[1]


def test_move_unit_down_and_up(logged_in_page, base_url, fond_pk):
    page = logged_in_page
    parent = _new_unit(page, base_url, fond_pk, 'Unità che contiene')
    child = _new_unit(page, base_url, fond_pk, 'Unità da spostare')
    breadcrumb = page.get_by_label('breadcrumb')

    page.goto(f'{base_url}/units/{child}/move/')
    page.check('#move_down')
    page.check(f'#sibling_{parent}')
    page.click('#confirm-move')
    page.wait_for_url(f'**/units/{child}/')
    assert 'Unità che contiene' in breadcrumb.inner_text()

    page.click('text=Modifica livello')
    page.check('#move_up')
    page.click('#confirm-move')
    page.wait_for_url(f'**/units/{child}/')
    assert 'Unità che contiene' not in breadcrumb.inner_text()
