"""
Export digital objects for AEF.

Handles digital object metadata export and file inclusion in ZIP.
"""

import os
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from .constants import ENTITY_EXCLUDE
from .serializers import model_to_dict, write_record
from archimista_python.archive.models import (
    DigitalObject, Fond, Unit, Creator, Custodian, Source,
)


def export_digital_objects(data_file, fond_ids, unit_ids, creator_ids, custodian_ids, source_ids):
    """Export digital object metadata for all exported entities."""
    entity_map = [
        (Fond, fond_ids),
        (Unit, unit_ids),
        (Creator, creator_ids),
        (Custodian, custodian_ids),
        (Source, source_ids),
    ]

    for model_class, ids in entity_map:
        if not ids:
            continue
        ct = ContentType.objects.get_for_model(model_class)
        for dobj in DigitalObject.objects.filter(content_type_id=ct.id, object_id__in=ids):
            fields = model_to_dict(dobj, ENTITY_EXCLUDE + ['content_type', 'object_id', 'attachable', 'asset'])
            fields['attachable_type'] = model_class.__name__
            fields['attachable_id'] = fields['legacy_id'] = dobj.object_id
            write_record(data_file, DigitalObject, fields)


def add_digital_objects_to_zip(zf, fond_ids, unit_ids, creator_ids, custodian_ids, source_ids):
    """Add digital object files to the ZIP package."""
    media_root = getattr(settings, 'MEDIA_ROOT', '')
    if not media_root:
        return

    dobjects = []
    entity_map = [
        (Fond, fond_ids), (Unit, unit_ids), (Creator, creator_ids),
        (Custodian, custodian_ids), (Source, source_ids),
    ]

    for model_class, ids in entity_map:
        if not ids:
            continue
        ct = ContentType.objects.get_for_model(model_class)
        dobjects.extend(DigitalObject.objects.filter(content_type_id=ct.id, object_id__in=ids))

    for dobj in dobjects:
        if dobj.asset and dobj.asset.name:
            asset_path = os.path.join(media_root, dobj.asset.name)
            if not os.path.exists(asset_path):
                continue
            # nomi usati da Ruby: <token>/original.<est> e miniature <token>/<formato>.<est>
            extension = os.path.splitext(dobj.asset_file_name or dobj.asset.name)[1]
            folder = f'public/digital_objects/{dobj.access_token}'
            zf.write(asset_path, f'{folder}/original{extension}')
            for style in ('large', 'medium', 'thumb'):
                thumbnail = os.path.join(media_root, 'thumbnails', f'{dobj.access_token}_{style}.jpg')
                if dobj.is_image() and os.path.exists(thumbnail):
                    zf.write(thumbnail, f'{folder}/{style}{extension}')
