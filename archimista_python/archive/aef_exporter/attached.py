"""
Export dei record collegati con chiave generica (eventi, note biografiche) e di quelli
che Archimista Ruby non prevede (vedi compat.EXTRA_FILE).
"""

from django.contrib.contenttypes.models import ContentType

from .constants import ENTITY_EXCLUDE, EXTENSION_EXCLUDE, RELATION_EXCLUDE
from .serializers import model_to_dict, write_record
from archimista_python.archive.models import (
    AnagIdentifier, Anagraphic, BiogHist, Creator, Custodian, Event, Fond, RelUnitAnagraphic, Unit,
)

GENERIC_EXCLUDE = EXTENSION_EXCLUDE + ['content_type', 'object_id', 'content_object']


def _attached(model, owner_class, owner_ids):
    content_type = ContentType.objects.get_for_model(owner_class)
    return model.objects.filter(content_type=content_type, object_id__in=owner_ids).order_by('pk')


def export_events(data_file, owner_class, owner_ids):
    """Estremi cronologici: fond_event, unit_event, creator_event, custodian_event."""
    owner = owner_class._meta.model_name
    for event in _attached(Event, owner_class, owner_ids):
        fields = model_to_dict(event, GENERIC_EXCLUDE)
        fields[f'{owner}_id'] = fields['legacy_id'] = event.object_id
        write_record(data_file, Event, fields, override_name=f'{owner}_event')


def export_extra(extra_file, exporter):
    """Record che Ruby non conosce: letti solo dall'import Python."""
    owners = [(Fond, exporter.fond_ids), (Unit, exporter.unit_ids_collected),
              (Creator, exporter.creator_ids), (Custodian, exporter.custodian_ids)]
    for owner_class, ids in owners:
        for note in _attached(BiogHist, owner_class, ids):
            fields = model_to_dict(note, GENERIC_EXCLUDE)
            fields['attachable_type'] = owner_class.__name__
            fields['legacy_id'] = note.object_id
            write_record(extra_file, BiogHist, fields, override_name='biog_hist')
    export_events(extra_file, Custodian, exporter.custodian_ids)

    relations = RelUnitAnagraphic.objects.filter(unit_id__in=exporter.unit_ids_collected)
    people = Anagraphic.objects.filter(pk__in=relations.values('anagraphic_id'))
    for person in people:
        fields = model_to_dict(person, ENTITY_EXCLUDE)
        fields['legacy_id'] = person.pk
        write_record(extra_file, Anagraphic, fields)
    for identifier in AnagIdentifier.objects.filter(anagraphic__in=people):
        fields = model_to_dict(identifier, EXTENSION_EXCLUDE)
        fields['legacy_id'] = identifier.anagraphic_id
        write_record(extra_file, AnagIdentifier, fields, override_name='anag_identifier')
    for rel in relations:
        fields = model_to_dict(rel, RELATION_EXCLUDE)
        fields['legacy_unit_id'] = rel.unit_id
        fields['legacy_anagraphic_id'] = rel.anagraphic_id
        write_record(extra_file, RelUnitAnagraphic, fields)
