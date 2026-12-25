"""Test: API albero archivistico (tree data, manipulation, trash)."""
import json
from django.test import Client
from tests import test, section, client as global_client, admin_user
from django.urls import reverse

# Re-login — sessione può essere scaduta dopo i test precedenti
client = Client()
client.force_login(admin_user)


def run():
    section("7a. Albero: tree data API")

    def _test_tree_data():
        resp = client.get(reverse('archive:tree_data_root'))
        assert resp.status_code == 200, f"Tree data failed: {resp.status_code}"
        data = resp.json()
        assert isinstance(data, list)
    test("Albero: tree data API", _test_tree_data)

    def _test_tree_children_with_arg():
        from archimista_python.archive.models import Fond
        fond = Fond.objects.first()
        if fond:
            resp = client.get(reverse('archive:tree_data_children', args=[f'fond_{fond.pk}']))
            assert resp.status_code == 200
        else:
            from tests import skip
            skip("Tree children (no fond)", "Nessun fondo")
    test("Albero: tree children (con argomento)", _test_tree_children_with_arg)

    def _test_tree_fonds_only_with_arg():
        from archimista_python.archive.models import Fond
        fond = Fond.objects.first()
        if fond:
            resp = client.get(reverse('archive:tree_data_children_fonds_only', args=[f'fond_{fond.pk}']))
            assert resp.status_code == 200
    test("Albero: tree children fonds-only (con argomento)", _test_tree_fonds_only_with_arg)

    section("7b. Albero: tree manipulation API")

    def _run_tree_manipulation():
        # Create
        resp = client.post(reverse('archive:tree_create_node'),
            data=json.dumps({'name': 'Serie Test Tree', 'parent_id': None}),
            content_type='application/json')
        assert resp.status_code == 200
        data = resp.json()
        assert data['status'] == 'success'
        fond_id = data['id']

        # Rename
        resp = client.put(reverse('archive:tree_rename_node', args=[fond_id]),
            data=json.dumps({'name': 'Serie Test Rinominata'}), content_type='application/json')
        assert resp.status_code == 200
        data = resp.json()
        assert data['status'] == 'success'

        # Move
        from archimista_python.archive.models import Fond
        target = Fond.objects.create(name='Fondo Destinazione', created_by=1, updated_by=1)
        resp = client.put(reverse('archive:tree_move_node', args=[fond_id]),
            data=json.dumps({'new_parent_id': target.pk, 'new_position': 1}),
            content_type='application/json')
        assert resp.status_code == 200

        # Trash
        resp = client.put(reverse('archive:tree_move_to_trash', args=[fond_id]))
        assert resp.status_code == 200
        data = resp.json()
        assert data['status'] == 'success'

        # Restore
        resp = client.put(reverse('archive:tree_restore_subtree', args=[fond_id]),
            data=json.dumps({}), content_type='application/json')
        assert resp.status_code == 200
        data = resp.json()
        assert data['status'] == 'success'

        # Trash view
        root = Fond.objects.filter(parent__isnull=True, trashed=False).first()
        if root:
            resp = client.get(reverse('archive:tree_trash'))
            assert resp.status_code == 200
            # Trash children API
            resp = client.get(reverse('archive:tree_trashed_children', args=[root.pk]))
            assert resp.status_code == 200

    test("Albero: create, rename, move, trash, restore, trash view, trashed children", _run_tree_manipulation)

    def _run_trash():
        from archimista_python.archive.models import Fond, Unit

        def make(name, parent=None):
            return Fond.objects.create(name=name, parent=parent, created_by=admin_user.pk, updated_by=admin_user.pk)

        def trash(fond):
            assert client.put(reverse('archive:tree_move_to_trash', args=[fond.pk])).status_code == 200

        def listed(fond):
            page = client.get(reverse('archive:tree_trash')).content.decode()
            return reverse('archive:tree_restore_subtree', args=[fond.pk]) in page

        def restore(fond):
            url = reverse('archive:tree_restore_subtree', args=[fond.pk])
            assert client.post(url).url == reverse('archive:archive_tree')
        # un complesso che non è il primo, e un livello che non è subito sotto la radice
        root = make('Cestino radice')
        series = make('Cestino serie', root)
        sub = make('Cestino sottoserie', series)
        unit = Unit.objects.create(title='Resta', fond=sub, created_by=admin_user.pk, updated_by=admin_user.pk)
        assert Fond.objects.filter(parent=None, trashed=False).first().pk != root.pk
        assert not listed(sub)
        trash(sub)
        assert listed(sub) and not listed(series)
        assert 'Cestino radice › Cestino serie' in client.get(reverse('archive:tree_trash')).content.decode()
        restore(sub)
        assert not listed(sub) and not Fond.objects.get(pk=sub.pk).trashed
        assert Unit.objects.get(pk=unit.pk).fond_id == sub.pk
        assert Fond.objects.get(pk=sub.pk).units_count == 1
        # uno dentro l'altro: si elenca solo quello che li contiene, e tornano insieme
        trash(sub)
        trash(series)
        assert listed(series) and not listed(sub)
        restore(series)
        assert not Fond.objects.filter(pk__in=[series.pk, sub.pk], trashed=True).exists()

    test("Albero: cestino di ogni complesso e a ogni livello", _run_trash)

    def _run_tree_positions():
        """Il livello resta dove lo si lascia; gli id arrivano come testo, come dal browser."""
        from archimista_python.archive.models import Fond
        root = Fond.objects.create(name='R')
        nodes = {name: Fond.objects.create(name=name, parent=root, position=i) for i, name in enumerate('ABCD', 1)}

        def move(name, position, parent=root):
            return client.put(reverse('archive:tree_move_node', args=[nodes[name].pk]),
                              data=json.dumps({'new_parent_id': str(parent.pk) if parent else None, 'new_position': position}),
                              content_type='application/json').status_code

        def order(parent=root):
            return ''.join(Fond.objects.filter(parent=parent).order_by('position').values_list('name', flat=True))
        for name, position, wanted in (('D', 2, 'ADBC'), ('A', 3, 'DBAC'), ('C', 1, 'CDBA'), ('C', 9, 'DBAC')):
            assert move(name, position) == 200 and order() == wanted, (name, position, order())
        assert move('A', 1, nodes['B']) == 200 and order() == 'DBC' and order(nodes['B']) == 'A'
        assert move('B', 1, nodes['B']) == 400 and move('B', 1, nodes['A']) == 400
        # fino al primo livello e ritorno (dividere e unire complessi): i discendenti seguono
        assert move('B', 1, None) == 200
        first = Fond.objects.filter(parent=None, trashed=False).order_by('position').first()
        assert first.pk == nodes['B'].pk and Fond.objects.get(pk=nodes['A'].pk).ancestry == str(first.pk)
        assert move('B', 2) == 200 and order() == 'DBC'
        assert Fond.objects.get(pk=nodes['A'].pk).ancestry == f"{root.pk}/{nodes['B'].pk}"

    test("Albero: un livello spostato resta al suo posto", _run_tree_positions)
