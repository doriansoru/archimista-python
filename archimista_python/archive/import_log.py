"""Registro degli import: schede create, possibili doppioni, annullamento."""

import os
import shutil
from contextlib import contextmanager

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models.deletion import Collector
from django.db.models.signals import post_save
from django.utils import timezone

from archimista_python.archive import models as m
from archimista_python.archive.record_search import display_name

# Schede che un import può creare; righe e collegamenti si cancellano con loro
KINDS = {
    'fond': (m.Fond, 'Complessi archivistici'),
    'unit': (m.Unit, 'Unità'),
    'creator': (m.Creator, 'Soggetti produttori'),
    'custodian': (m.Custodian, 'Soggetti conservatori'),
    'source': (m.Source, 'Fonti'),
    'heading': (m.Heading, "Voci d'indice"),
    'anagraphic': (m.Anagraphic, 'Schede anagrafiche'),
    'institution': (m.Institution, 'Profili istituzionali'),
    'document_form': (m.DocumentForm, 'Profili documentari'),
    'project': (m.Project, 'Progetti'),
    'digital_object': (m.DigitalObject, 'Oggetti digitali'),
}
NAMES = {model: kind for kind, (model, _) in KINDS.items()}
BLOCK = 500


@contextmanager
def recording(file_name, kind, user_id=None):
    """Registra le schede create nel blocco; se qualcosa fallisce non resta nulla nel database."""
    records = {}

    def note(sender, instance, created=False, **kwargs):
        if created and sender in NAMES:
            records.setdefault(NAMES[sender], []).append(instance.pk)

    log = m.Import(file_name=file_name[:255], kind=kind, status='done')
    with transaction.atomic():
        post_save.connect(note, weak=False)
        try:
            yield log
        finally:
            post_save.disconnect(note)
        log.records = records
        root = m.Fond.objects.filter(pk__in=records.get('fond', [])[:BLOCK], parent=None).order_by('pk').first()
        if root:
            log.content_type, log.object_id = ContentType.objects.get_for_model(m.Fond), root.pk
        if user_id:
            log.created_by = user_id
        log.finished_at = timezone.now()
        log.save()


def in_blocks(model, ids):
    """Schede ancora presenti, a blocchi (SQLite limita il numero di valori in una query)."""
    for start in range(0, len(ids), BLOCK):
        yield model._base_manager.filter(pk__in=ids[start:start + BLOCK])


def name_of(kind, obj):
    if kind == 'unit':
        return obj.title or 'Senza titolo'
    if kind == 'digital_object':
        return obj.title or obj.asset_file_name or 'Senza titolo'
    return display_name(kind, obj)


def counts(log):
    """[(etichetta, numero)] delle schede create."""
    return [(label, len(log.records[kind])) for kind, (_, label) in KINDS.items() if log.records.get(kind)]


def duplicates(log):
    """[(etichetta, scheda importata, scheda che c'era già)] con lo stesso nome."""
    out = []
    for kind, (model, label) in KINDS.items():
        if kind in ('unit', 'digital_object') or not log.records.get(kind):
            continue
        created, known, mine = set(log.records[kind]), {}, []
        rows = model.objects.filter(parent=None, trashed=False) if kind == 'fond' else model.objects.all()
        if kind in ('creator', 'custodian'):
            rows = rows.prefetch_related(f'{kind}_names')
        for obj in rows.order_by('pk'):
            key = ' '.join(name_of(kind, obj).casefold().split())
            if obj.pk in created:
                mine.append((key, obj))
            elif not key.startswith('senza '):
                known.setdefault(key, obj)
        out += [(label, kind, name_of(kind, obj), obj.pk, known[key].pk) for key, obj in mine if key in known]
    return out


def collect(log):
    collector = Collector(using='default')
    for kind, (model, _) in KINDS.items():
        for rows in in_blocks(model, log.records.get(kind, [])):
            collector.collect(rows)
    return collector


def changes(log, collector):
    """Che cosa si perderebbe annullando, oltre a quanto importato.

    foreign: schede non create da questo import, finite sotto un complesso importato
    edited:  schede importate e poi modificate
    rows:    righe e collegamenti aggiunti o modificati dopo
    """
    foreign, edited, rows = [], [], 0
    since = log.finished_at or log.created_at
    found = [(model, objects) for model, objects in collector.data.items()]
    found += [(rows_.model, rows_) for rows_ in collector.fast_deletes]
    for model, objects in found:
        kind = NAMES.get(model)
        if kind:
            created = set(log.records.get(kind, []))
            for obj in objects:
                row = (KINDS[kind][1], name_of(kind, obj), kind, obj.pk)
                if obj.pk not in created:
                    foreign.append(row)
                elif obj.updated_at > since:
                    edited.append(row)
        elif 'updated_at' in {f.name for f in model._meta.fields}:
            rows += (sum(o.updated_at > since for o in objects) if isinstance(objects, set)
                     else objects.filter(updated_at__gt=since).count())
    return {'foreign': sorted(set(foreign)), 'edited': sorted(set(edited)), 'rows': rows}


def undo(log):
    """Cancella tutto quello che l'import ha creato, file degli oggetti digitali compresi."""
    paths = []
    for rows in in_blocks(m.DigitalObject, log.records.get('digital_object', [])):
        for token, asset in rows.values_list('access_token', 'asset'):
            # solo la cartella creata dall'import; un file sostituito dopo è altrove
            if token and '/' not in token and (asset or '').startswith(f'digital_objects/{token}/'):
                paths.append(os.path.join(settings.MEDIA_ROOT, 'digital_objects', token))
                paths += [os.path.join(settings.MEDIA_ROOT, 'thumbnails', f'{token}_{style}.jpg')
                          for style in ('thumb', 'medium', 'large')]
    with transaction.atomic():
        units = log.records.get('unit', [])
        authors = [pk for start in range(0, len(units), BLOCK) for pk in m.IccdAuthor.objects.filter(
            iccddescription__unit__in=units[start:start + BLOCK]).values_list('pk', flat=True)]
        collect(log).delete()
        for rows in in_blocks(m.IccdAuthor, authors):  # autori ICCD rimasti senza schede
            rows.filter(iccddescription=None).delete()
        log.delete()
    for path in paths:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.exists(path):
            os.remove(path)
