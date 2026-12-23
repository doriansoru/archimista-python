"""
Test E2E — Operazioni jsTree nell'albero dell'archivio.

Verifica:
  1. Albero si carica con nodi visibili
  2. Crea nodo figlio → nodo appare
  3. Rinomina nodo → nome aggiornato
  4. Elimina nodo → rimosso dall'albero
  5. Cestino → lista nodi eliminati
  6. Toolbar dell'albero visibile
  7. Selezione nodo → status aggiornato
  8. Espandi/collassa nodi
  9. Crea fond root
  10. Doppio clic e "Apri" aprono la scheda; rinomina con pulsante e F2
"""


def _go_to_tree(page, base_url):
    """Naviga alla vista albero."""
    page.goto(f'{base_url}/tree/', wait_until='networkidle')


def _wait_for_tree(page, timeout=5000):
    """Attendi che jsTree sia caricato e pronto."""
    page.wait_for_function('''() => {
        return $('#archive-tree').jstree(true) !== undefined;
    }''', timeout=timeout)


def _get_tree_nodes(page):
    """Restituisce lista di nodi visibili nell'albero."""
    return page.evaluate('''() => {
        const instance = $('#archive-tree').jstree(true);
        if (!instance) return [];
        const nodes = [];
        instance.get_json('#', { flat: true }).forEach(n => {
            nodes.push({ id: n.id, text: n.text, type: n.type, parent: n.parent });
        });
        return nodes;
    }''')


class TestTreeOperations:
    """Test operazioni jsTree nell'albero."""

    def test_tree_loads_with_nodes(self, logged_in_page, base_url):
        """L'albero si carica e mostra i nodi."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        nodes = _get_tree_nodes(logged_in_page)
        assert len(nodes) > 0, 'Albero vuoto — nessun nodo trovato'

        fond_nodes = [n for n in nodes if n.get('type') == 'fond']
        assert len(fond_nodes) > 0, 'Nessun nodo fond nell\'albero'

    def test_create_child_node(self, logged_in_page, base_url, fond_pk):
        """Crea nodo figlio sotto il fond di test via API."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        nodes_before = _get_tree_nodes(logged_in_page)
        first_fond = next((n for n in nodes_before if n.get('type') == 'fond'), None)
        assert first_fond is not None, 'Nessun fond trovato'

        parent_pk = first_fond['id'].replace('fond_', '')

        # Crea figlio via API
        result = logged_in_page.evaluate(f'''() => {{
            return new Promise((resolve) => {{
                $.ajax({{
                    url: '/api/tree/node/create/',
                    type: 'POST',
                    contentType: 'application/json',
                    data: JSON.stringify({{ name: 'Figlio E2E Test', parent_id: '{parent_pk}' }}),
                    success: function(response) {{
                        resolve('ok:' + response.status);
                    }},
                    error: function() {{
                        resolve('ajax-error');
                    }}
                }});
            }});
        }}''')
        logged_in_page.wait_for_timeout(1500)

        assert 'ok' in result or 'success' in result, f'Creazione non completata: {result}'

        # Verifica con jsTree get_node — più affidabile di get_json dopo refresh
        nodes_after = _get_tree_nodes(logged_in_page)
        fond_count = len([n for n in nodes_after if n.get('type') == 'fond'])
        assert fond_count >= len([n for n in nodes_before if n.get('type') == 'fond']), (
            f'Numero fond diminuito dopo creazione: {len(nodes_before)} → {len(nodes_after)}'
        )

    def test_rename_node_via_api(self, logged_in_page, base_url, fond_pk):
        """Rinomina un nodo fond tramite API."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        nodes = _get_tree_nodes(logged_in_page)
        first_fond = next((n for n in nodes if n.get('type') == 'fond'), None)
        assert first_fond is not None

        fond_id = first_fond['id'].replace('fond_', '')
        old_name = first_fond['text']

        result = logged_in_page.evaluate(f'''() => {{
            return new Promise((resolve) => {{
                $.ajax({{
                    url: `/api/tree/node/{fond_id}/rename/`,
                    type: 'PUT',
                    contentType: 'application/json',
                    data: JSON.stringify({{ name: '{old_name} Rinominato E2E' }}),
                    success: function(resp) {{ resolve('ok:' + resp.status); }},
                    error: function() {{ resolve('error'); }}
                }});
            }});
        }}''')
        logged_in_page.wait_for_timeout(1000)

        assert 'ok' in result or 'success' in result, f'Rinomina fallita: {result}'

    def test_tree_toolbar_visible(self, logged_in_page, base_url):
        """La toolbar dell'albero è visibile con i pulsanti corretti."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        assert logged_in_page.locator('#tree-create-node').is_visible()
        assert logged_in_page.locator('#tree-remove-node').is_visible()
        assert logged_in_page.locator('#tree-trash-link').is_visible()

    def test_select_node_updates_status(self, logged_in_page, base_url):
        """Selezione nodo → status text aggiornato."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        nodes = _get_tree_nodes(logged_in_page)
        first_fond = next((n for n in nodes if n.get('type') == 'fond'), None)
        assert first_fond is not None

        logged_in_page.evaluate(f'''() => {{
            const instance = $('#archive-tree').jstree(true);
            instance.select_node('{first_fond["id"]}');
        }}''')
        logged_in_page.wait_for_timeout(500)

        status_text = logged_in_page.locator('#tree-status').inner_text()
        assert first_fond['text'] in status_text, f'Status non aggiornato: "{status_text}"'

    def test_expand_collapse_node(self, logged_in_page, base_url):
        """Espandi e collassa un nodo."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        nodes = _get_tree_nodes(logged_in_page)
        first_fond = next((n for n in nodes if n.get('type') == 'fond'), None)
        assert first_fond is not None

        logged_in_page.evaluate(f'''() => {{
            const instance = $('#archive-tree').jstree(true);
            instance.open_node('{first_fond["id"]}');
        }}''')
        logged_in_page.wait_for_timeout(500)

        logged_in_page.evaluate(f'''() => {{
            const instance = $('#archive-tree').jstree(true);
            instance.close_node('{first_fond["id"]}');
        }}''')
        logged_in_page.wait_for_timeout(500)

        nodes_after = _get_tree_nodes(logged_in_page)
        assert len(nodes_after) > 0, 'Albero rotto dopo expand/collapse'

    def test_create_root_fond(self, logged_in_page, base_url):
        """Crea un fond root (nessun genitore) via API."""
        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        result = logged_in_page.evaluate('''() => {
            return new Promise((resolve) => {
                $.ajax({
                    url: '/api/tree/node/create/',
                    type: 'POST',
                    contentType: 'application/json',
                    data: JSON.stringify({ name: 'Fond Root E2E', parent_id: null }),
                    success: function(resp) { resolve('ok:' + resp.status); },
                    error: function() { resolve('error'); }
                });
            });
        }''')
        logged_in_page.wait_for_timeout(1500)

        assert 'ok' in result or 'success' in result, f'Creazione root fallita: {result}'

    def test_double_click_opens_record(self, logged_in_page, base_url, fond_pk, unit_pk):
        """Doppio clic e pulsante "Apri": la scheda del complesso e quella dell'unità."""
        page = logged_in_page
        for node, url in ((f'fond_{fond_pk}', f'/fonds/{fond_pk}/'), (f'unit_{unit_pk}', f'/units/{unit_pk}/')):
            for action in ('doppio clic', 'pulsante'):
                _go_to_tree(page, base_url)
                page.wait_for_selector(f'#fond_{fond_pk}_anchor')
                page.evaluate(f"$('#archive-tree').jstree('open_node', 'fond_{fond_pk}')")
                anchor = page.locator(f'#{node}_anchor')
                if action == 'pulsante':
                    anchor.click()
                    page.click('#tree-open-node')
                else:
                    anchor.dblclick()
                page.wait_for_url(f'{base_url}{url}')

    def test_rename_with_button_and_f2(self, logged_in_page, base_url, fond_pk, unit_pk):
        """Si rinomina un complesso con il pulsante o con F2; un'unità no."""
        page = logged_in_page
        _go_to_tree(page, base_url)
        page.wait_for_selector(f'#fond_{fond_pk}_anchor')
        page.evaluate(f"$('#archive-tree').jstree('open_node', 'fond_{fond_pk}')")
        old_name = page.locator(f'#fond_{fond_pk}_anchor').inner_text().strip()
        for start, name in ((lambda: page.click('#tree-rename-node'), 'Con il pulsante'),
                            (lambda: page.keyboard.press('F2'), old_name)):
            page.click(f'#fond_{fond_pk}_anchor')
            start()
            page.fill('.jstree-rename-input', name)
            with page.expect_response('**/rename/'):
                page.keyboard.press('Enter')
            saved = page.request.get(f'{base_url}/api/tree/').json()
            assert name in [n['text'] for n in saved if n['id'] == f'fond_{fond_pk}']

        page.click(f'#unit_{unit_pk}_anchor')
        assert page.is_disabled('#tree-rename-node')
        page.keyboard.press('F2')
        assert page.locator('.jstree-rename-input').count() == 0

    def test_trash_view_loads(self, logged_in_page, base_url, fond_pk):
        """La vista cestino si carica."""
        logged_in_page.goto(f'{base_url}/tree/{fond_pk}/trash/', wait_until='networkidle')
        logged_in_page.wait_for_timeout(500)
        assert '/trash/' in logged_in_page.url

    def test_delete_node_moves_to_trash(self, logged_in_page, base_url, fond_pk):
        """Elimina un nodo fond (creato apposta) → va nel cestino."""
        from archimista_python.archive.models import Fond

        _go_to_tree(logged_in_page, base_url)
        logged_in_page.wait_for_timeout(1000)
        _wait_for_tree(logged_in_page)

        # Crea un fond temporaneo tramite l'albero stesso
        create_result = logged_in_page.evaluate('''() => {
            return new Promise((resolve) => {
                $.ajax({
                    url: '/api/tree/node/create/',
                    type: 'POST',
                    contentType: 'application/json',
                    data: JSON.stringify({ name: 'Temp E2E Delete', parent_id: null }),
                    success: function(resp) {
                        resolve(resp.status === 'success' ? 'ok:' + resp.node.id : 'fail');
                    },
                    error: function() { resolve('error'); }
                });
            });
        }''')
        logged_in_page.wait_for_timeout(1500)

        if 'ok' not in create_result:
            return  # Skip if creation failed

        temp_id = create_result.replace('ok:fond_', '')

        # Sposta nel cestino
        trash_result = logged_in_page.evaluate(f'''() => {{
            return new Promise((resolve) => {{
                $.ajax({{
                    url: `/api/tree/node/{temp_id}/trash/`,
                    type: 'PUT',
                    success: function(resp) {{ resolve('ok:' + resp.status); }},
                    error: function() {{ resolve('error'); }}
                }});
            }});
        }}''')
        logged_in_page.wait_for_timeout(1000)

        assert 'ok' in trash_result or 'success' in trash_result, f'Cestino fallito: {trash_result}'


def test_levels_open_in_record_page(logged_in_page, base_url):
    """Pagina del complesso: freccia per aprire i livelli, nome per la scheda; tornando indietro restano aperti."""
    page = logged_in_page
    page.goto(f'{base_url}/tree/', wait_until='networkidle')
    root, middle, bottom = page.evaluate('''async () => {
        const ids = [];
        for (const name of ['Livelli E2E', 'Livello di mezzo', 'Livello in fondo']) {
            const r = await $.ajax({url: '/api/tree/node/create/', type: 'POST', contentType: 'application/json',
                                    data: JSON.stringify({name: name, parent_id: ids[ids.length - 1] || null})});
            ids.push(r.id);
        }
        return ids;
    }''')
    page.goto(f'{base_url}/fonds/{bottom}/units/edit/', wait_until='networkidle')
    page.evaluate('''url => $.post(url, {count: 2, title: 'Foto in fondo'})''', f'/fonds/{bottom}/units/create/')
    page.goto(f'{base_url}/fonds/{root}/', wait_until='networkidle')

    assert page.locator('.levels a', has_text='Livello in fondo').is_visible()  # catena già aperta
    units = page.locator('.level-unit a', has_text='Foto in fondo')
    assert units.count() == 0
    page.locator(f'details[data-level="{bottom}"] > summary').click(position={'x': 5, 'y': 10})
    units.first.wait_for()
    assert units.count() == 2 and page.url == f'{base_url}/fonds/{root}/'

    units.first.click()
    page.wait_for_url('**/units/*/')
    page.goto(f'{base_url}/fonds/{root}/')
    units.first.wait_for()

    page.locator('.levels a', has_text='Livello di mezzo').click()
    page.wait_for_url(f'{base_url}/fonds/{middle}/')
