"""Test: Duplica, per unità e complessi."""
from django.contrib.contenttypes.fields import GenericRelation
from django.urls import reverse

from tests import test, section, client


def run():
    section("Duplica")
    from archimista_python.archive import models as m
    from archimista_python.archive.duplicate import SKIP, _is_import_reference
    from tests.test_xml_export import Filler, full_archive

    data = full_archive(Filler())
    top, unit = data['top'], data['unit']
    m.Unit.objects.filter(pk=unit.pk).update(legacy_id='77', db_source='vecchio', reference_number='b. 1, fasc. 2')
    unit.refresh_from_db()

    def content(obj, skip=SKIP, path=''):
        """Tutto ciò che appartiene alla scheda, senza id, date di sistema e riferimenti all'importazione."""
        out = []
        owner = {type(obj).__name__}
        for f in obj._meta.concrete_fields:
            if not (f.primary_key or _is_import_reference(f.name) or f.name in (
                    'created_at', 'updated_at', 'created_by', 'updated_by', 'position', 'sequence_number',
                    'object_id', 'units_count') or path and f.is_relation and f.name in (
                    'unit', 'fond', 'sc2_author', 'sc2_commission', 'iccd_description')):
                out.append((path + type(obj).__name__, f.name, str(getattr(obj, f.attname))))
        groups = [(r.related_model, {r.field.name: obj}) for r in obj._meta.related_objects if not r.many_to_many]
        for f in obj._meta.private_fields:
            if isinstance(f, GenericRelation):
                groups.append((f.related_model, {'pk__in': getattr(obj, f.name).values('pk')}))
        for model, where in groups:
            if model not in skip:
                for row in model._base_manager.filter(**where):
                    out += content(row, skip, path + '/'.join(owner) + '/')
        for f in obj._meta.many_to_many:
            out += [(f.name, str(o.pk)) for o in getattr(obj, f.name).all()]
        return sorted(out)

    def copy_unit(source, **changes):
        values = {'title': source.title, 'reference_number': source.reference_number or '',
                  'tmp_reference_number': source.tmp_reference_number or '',
                  'tmp_reference_string': source.tmp_reference_string or '', **changes}
        before = set(m.Unit.objects.values_list('pk', flat=True))
        resp = client.post(reverse('archive:unit_duplicate', args=[source.pk]), values)
        new = m.Unit.objects.exclude(pk__in=before)
        assert resp.status_code == 302, resp.content.decode()[:2000]
        root = new.get(parent_id=source.parent_id)
        assert resp.url == reverse('archive:unit_update', args=[root.pk])
        return root, new.count()

    def _page():
        page = client.get(reverse('archive:unit_duplicate', args=[unit.pk])).content.decode()
        assert 'value="b. 1, fasc. 2"' in page and '"b. 1, fasc. 2"' in page.split('used-numbers')[1]
        assert 'name="children"' in page
        assert reverse('archive:unit_duplicate', args=[unit.pk]) in client.get(
            reverse('archive:unit_detail', args=[unit.pk])).content.decode()
        assert reverse('archive:fond_duplicate', args=[top.pk]) in client.get(
            reverse('archive:fond_detail', args=[top.pk])).content.decode()
    test("Pagina: segnature proposte uguali, con quelle già usate", _page)

    def _same():
        original = content(unit)
        # le tabelle che appartengono all'unità sono tutte riempite, altrimenti il confronto non prova nulla
        for rel in m.Unit._meta.related_objects:
            if rel.related_model not in SKIP:
                assert rel.related_model.objects.filter(**{rel.field.name: unit}).exists(), rel.related_model
        new, count = copy_unit(unit)
        assert count == 1
        assert content(new) == original, set(content(new)) ^ set(original)
        assert content(m.Unit.objects.get(pk=unit.pk)) == original
        assert new.legacy_id is None and new.db_source is None
        assert new.fond_id == unit.fond_id and new.position > unit.position
        assert not new.digital_objects.exists() and not new.unit_identifiers.exists()
        assert unit.digital_objects.exists() and unit.unit_identifiers.exists()
        assert new.unit_other_reference_numbers.count() == 1
        assert client.get(reverse('archive:unit_update', args=[new.pk])).status_code == 200
    test("Unità: copiato tutto, tranne oggetti digitali e identificativi", _same)

    def _changed():
        old = m.Unit.objects.filter(pk=unit.pk).values().get()
        new, _ = copy_unit(unit, title='Altro', reference_number='b. 1, fasc. 3')
        assert (new.title, new.reference_number) == ('Altro', 'b. 1, fasc. 3')
        assert m.Unit.objects.filter(pk=unit.pk).values().get() == old
        before = m.Unit.objects.count()
        resp = client.post(reverse('archive:unit_duplicate', args=[unit.pk]), {'title': ' '})
        assert resp.status_code == 200 and m.Unit.objects.count() == before
    test("Unità: titolo e segnatura nuovi solo nella copia; titolo obbligatorio", _changed)

    def _subunits():
        new, count = copy_unit(unit, children='on')
        assert count == 3
        sub = new.children.get()
        leaf = sub.children.get()
        assert (sub.title, leaf.title) == ('Sottounità', 'Sotto-sottounità')
        assert leaf.ancestry == f'{new.pk}/{sub.pk}' and leaf.ancestry_depth == 2
        twin, count = copy_unit(data['sub'])
        assert count == 1 and twin.parent_id == unit.pk and twin.ancestry_depth == 1
    test("Unità: sottounità solo se richieste, con la gerarchia giusta", _subunits)

    def _fond():
        for rel in m.Fond._meta.related_objects:
            if rel.related_model not in SKIP:
                assert rel.related_model.objects.filter(**{rel.field.name: top}).exists(), rel.related_model
        units, creators = m.Unit.objects.count(), m.Creator.objects.count()
        original = content(top)
        last = m.Fond.objects.create(name='Dopo', position=top.position + 1)
        resp = client.post(reverse('archive:fond_duplicate', args=[top.pk]), {'name': top.name})
        new = m.Fond.objects.latest('pk')
        assert resp.url == reverse('archive:fond_update', args=[new.pk])
        assert content(new) == original, set(content(new)) ^ set(original)
        assert not new.children.exists() and not new.digital_objects.exists() and not new.fond_identifiers.exists()
        assert (units, creators) == (m.Unit.objects.count(), m.Creator.objects.count())
        order = list(m.Fond.objects.filter(parent=None, trashed=False).order_by('position').values_list('pk', flat=True))
        assert order.index(new.pk) == order.index(top.pk) + 1 and last.pk in order
        assert client.get(resp.url).status_code == 200
    test("Complesso: scheda e collegamenti, senza unità, accanto all'originale", _fond)

    def _levels():
        units = m.Unit.objects.count()
        client.post(reverse('archive:fond_duplicate', args=[top.pk]), {'name': 'Struttura', 'children': 'on'})
        new = m.Fond.objects.get(name='Struttura')
        child = new.children.get()  # il livello nel cestino no
        assert child.name == 'Serie A' and child.children.get().name == 'Titolo I'
        assert child.children.get().ancestry == f'{new.pk}/{child.pk}'
        assert m.Unit.objects.count() == units
    test("Complesso: livelli inferiori solo se richiesti, senza unità né cestino", _levels)
