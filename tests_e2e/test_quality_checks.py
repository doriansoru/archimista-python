"""Test E2E: filtro per nome nell'elenco del controllo qualità."""
from concurrent.futures import ThreadPoolExecutor


def _in_thread(function):
    """Playwright tiene aperto un ciclo asincrono, in cui Django non lascia usare il database."""
    def run():
        from django.db import connection
        assert 'test_e2e' in str(connection.settings_dict['NAME'])
        try:
            return function()
        finally:
            connection.close()
    with ThreadPoolExecutor(1) as pool:
        return pool.submit(run).result()


def test_filter(logged_in_page, base_url):
    from archimista_python.archive.models import Fond
    names = ['Società operaia'] + [f'Filtro {i}' for i in range(11)]
    pks = _in_thread(lambda: [Fond.objects.create(name=n).pk for n in names])
    try:
        page = logged_in_page
        page.goto(f'{base_url}/quality-checks/')
        page.fill('.filter-list >> nth=0', 'societa')
        section = page.locator('section').first
        assert section.locator('p:visible').all_inner_texts() == ['Società operaia']
        section.get_by_role('link', name='Società operaia').click()
        page.wait_for_url(f'**/quality-checks/fond/{pks[0]}/')
    finally:
        _in_thread(lambda: Fond.objects.filter(pk__in=pks).delete())
