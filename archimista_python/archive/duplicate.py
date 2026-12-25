"""Duplicazione di unità e complessi: la scheda, le sue righe e i suoi collegamenti."""

from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from archimista_python.archive import models as m

# Che cosa non si copia. Tutto il resto sì, comprese le tabelle che si aggiungeranno in futuro.
SKIP = {
    m.Fond,  # i livelli inferiori si copiano solo se richiesto
    m.Unit,  # idem le sottounità; le unità di un complesso mai
    m.DigitalObject,  # ritraggono proprio quell'originale
    m.FondIdentifier, m.UnitIdentifier,  # codici che individuano una sola scheda
}
# Fra i campi legacy_*, quelli che contengono dati e non riferimenti all'importazione
LEGACY_DATA = {'legacy_display_date', 'legacy_authors', 'legacy_description'}


def _is_import_reference(name):
    return name == 'db_source' or name.startswith('legacy_') and name not in LEGACY_DATA


def _copy_row(old, **changes):
    values = {f.attname: getattr(old, f.attname) for f in old._meta.concrete_fields
              if not f.primary_key and not _is_import_reference(f.name)}
    new = type(old)(**{**values, **changes})
    new.save()
    return new


def _copy_related(old, new):
    """Righe che appartengono alla scheda, con le loro righe interne."""
    for rel in old._meta.related_objects:
        if rel.many_to_many or rel.related_model in SKIP:
            continue
        for row in rel.related_model._base_manager.filter(**{rel.field.name: old}).order_by('pk'):
            _copy_related(row, _copy_row(row, **{rel.field.attname: new.pk}))
    for field in old._meta.private_fields:
        if isinstance(field, GenericRelation) and field.related_model not in SKIP:
            rows = field.related_model._base_manager.filter(
                content_type=ContentType.objects.get_for_model(old), object_id=old.pk)
            for row in rows.order_by('pk'):
                _copy_row(row, object_id=new.pk)
    for field in old._meta.many_to_many:
        getattr(new, field.name).set(getattr(old, field.name).all())


@transaction.atomic
def duplicate_unit(unit, children=False, **changes):
    """Copia in fondo, sotto lo stesso padre. children: anche le sottounità."""
    new = _copy_row(unit, **{'position': 0, 'sequence_number': None, **changes})
    _copy_related(unit, new)
    if children:
        for child in unit.children.order_by('position', 'sequence_number', 'pk'):
            duplicate_unit(child, children=True, parent_id=new.pk)
    return new


@transaction.atomic
def duplicate_fond(fond, children=False, **changes):
    """Copia senza unità, subito dopo l'originale. children: anche serie e sottofondi non nel cestino."""
    from archimista_python.archive.views.tree import _place

    new = _copy_row(fond, **{'sequence_number': None, 'units_count': 0, **changes})
    _copy_related(fond, new)
    if children:
        for child in fond.children.filter(trashed=False).order_by('position', 'pk'):
            duplicate_fond(child, children=True, parent_id=new.pk)
    if new.parent_id == fond.parent_id:
        before = list(type(fond).objects.filter(parent_id=fond.parent_id, trashed=False).exclude(pk=new.pk)
                      .order_by('position', 'pk').values_list('pk', flat=True))
        _place(new, before.index(fond.pk) + 2 if fond.pk in before else len(before) + 1)
    return new
