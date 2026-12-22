"""Autore e ultimo autore delle schede: li decide il server, mai il form."""

from django.db.models.signals import pre_save
from django.dispatch import receiver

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
