"""Autore e ultimo autore delle schede (li decide il server, mai il form) e file degli allegati eliminati."""

from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from archimista_python.archive.models import DigitalObject
from archimista_python.archive.permissions import current_user_id


@receiver(pre_save, dispatch_uid='archive_set_authors')
def set_authors(sender, instance, raw=False, **kwargs):
    user_id = current_user_id.get()
    if raw or user_id is None or sender._meta.app_label != 'archive':
        return
    if instance._state.adding and hasattr(instance, 'created_by'):
        instance.created_by = user_id
    if hasattr(instance, 'updated_by'):
        instance.updated_by = user_id


@receiver(post_delete, sender=DigitalObject, dispatch_uid='archive_delete_files')
def delete_files(sender, instance, **kwargs):
    """Come in Ruby, con l'oggetto digitale se ne vanno il file e le miniature; anche se si elimina la scheda che lo contiene."""
    name, storage, token = instance.asset.name, instance.asset.storage, instance.access_token

    def remove():
        if name and not DigitalObject.objects.filter(asset=name).exists():
            storage.delete(name)
        if token and '/' not in token and not DigitalObject.objects.filter(access_token=token).exists():
            for style in ('thumb', 'medium', 'large'):
                (Path(settings.MEDIA_ROOT) / 'thumbnails' / f'{token}_{style}.jpg').unlink(missing_ok=True)
    transaction.on_commit(remove, robust=True)
