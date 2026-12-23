"""Test E2E — estremi cronologici: quello che il browser invia davvero."""


def _save(page):
    page.evaluate("document.querySelector('.archidate-wrapper').closest('form').requestSubmit()")
    page.wait_for_url(lambda u: '/edit/' not in u, timeout=10000)


def _values(page):
    return page.evaluate('''() => [...document.querySelectorAll('.archidate-wrapper input, .archidate-wrapper select')]
        .filter(f => f.type !== 'hidden').map(f => [f.name, f.type === 'radio' || f.type === 'checkbox' ? f.checked : f.value])''')


class TestDates:
    def test_new_edit_and_resave(self, logged_in_page, base_url, unit_pk):
        page, url, key = logged_in_page, f'{base_url}/units/{unit_pk}/edit/', '#id_unit_events-0-'
        page.goto(url, wait_until='networkidle')
        page.uncheck(key + 'equal_bounds')
        page.fill(key + 'start_date_from_year', '1850')
        page.check(key + 'end_date_format_1')
        page.select_option(key + 'end_century', '20')
        page.select_option(key + 'end_century_interval', 'beginning')
        _save(page)
        page.goto(f'{base_url}/units/{unit_pk}/', wait_until='networkidle')
        assert '1850 - inizio sec. XX' in page.content()
        page.goto(url, wait_until='networkidle')
        before = _values(page)
        assert page.is_checked(key + 'end_date_format_1')
        _save(page)
        page.goto(url, wait_until='networkidle')
        assert _values(page) == before
        page.check(key + 'end_date_format_0')
        page.fill(key + 'end_date_from_year', '1901')
        page.locator('.end .archidate-format-wrapper.Y select[name$="date_valid"]').select_option('U')
        _save(page)
        page.goto(f'{base_url}/units/{unit_pk}/', wait_until='networkidle')
        assert '1850 - 1901 ?' in page.content()
