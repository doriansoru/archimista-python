"""Ricalcola ancestry/ancestry_depth di fondi e unità a partire da `parent`.

Fondi e unità creati o modificati dai form salvavano solo `parent`, lasciando
`ancestry`/`ancestry_depth` vuoti o non aggiornati.
"""
from django.db import migrations


def _rebuild(model):
    rows = list(model.objects.values_list('pk', 'parent_id', 'ancestry', 'ancestry_depth'))
    parents = {pk: parent_id for pk, parent_id, _, _ in rows}
    for pk, _parent_id, ancestry, depth in rows:
        chain, seen, node = [], {pk}, parents.get(pk)
        while node is not None and node not in seen:
            seen.add(node)
            chain.append(node)
            node = parents.get(node)
        chain.reverse()
        new = ('/'.join(str(i) for i in chain) or None, len(chain))
        if new != (ancestry, depth):
            model.objects.filter(pk=pk).update(ancestry=new[0], ancestry_depth=new[1])


def rebuild_ancestry(apps, schema_editor):
    _rebuild(apps.get_model('archive', 'Fond'))
    _rebuild(apps.get_model('archive', 'Unit'))


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0025_alter_relcreatorfond_creator_and_more'),
    ]

    operations = [
        migrations.RunPython(rebuild_ancestry, migrations.RunPython.noop),
    ]
