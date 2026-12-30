"""Riordino delle unità di un complesso (Ruby: units_controller#reorder_rows)."""

import re

from django.db import transaction

from archimista_python.archive.models import Unit

CRITERIA = {
    'tmp_reference_number': 'Segnatura provvisoria - numero',
    'tmp_reference_string': 'Segnatura provvisoria - testo',
    'reference_number': 'Segnatura definitiva',
    'title': 'Titolo',
    'start_date_from': 'Data iniziale',
    'end_date_from': 'Data finale',
    'id': 'Ordine di inserimento',
}


def natural(text):
    """Chiave per ordinare le segnature: b. 2 prima di b. 10."""
    parts = re.split(r'([0-9]+)', text.strip().casefold())
    return [(1, int(p), '') if p.isdigit() else (0, 0, p) for p in parts if p]


def _value(unit, criterion):
    """Valore per il confronto; None se manca."""
    if criterion in ('start_date_from', 'end_date_from'):
        event = min((e for e in unit.events.all() if e.preferred), key=lambda e: e.pk, default=None)
        return getattr(event, criterion, None)
    value = getattr(unit, criterion)
    return (natural(value) or None) if isinstance(value, str) else value


def reorder_units(fond_ids, criteria):
    """Riordina le unità, ciascuna fra quelle dello stesso complesso e della stessa unità superiore.

    criteria: [(campo, decrescente)], dal più importante. Le unità senza valore vanno in fondo;
    a parità di valore resta l'ordine che c'era. Restituisce quante unità hanno cambiato posto.
    """
    with transaction.atomic():
        units = list(Unit.objects.filter(fond_id__in=fond_ids)
                     .only('fond_id', 'parent_id', 'position', *(c for c, _ in criteria if not c.endswith('_date_from')))
                     .order_by('position', 'sequence_number', 'pk'))
        if any(c.endswith('_date_from') for c, _ in criteria):
            from archimista_python.archive.report_lists import prefetch
            prefetch(units, 'events')
        before = _groups(units)
        for criterion, descending in reversed(criteria):  # sort è stabile: l'ultimo criterio applicato è il primo
            values = {u.pk: _value(u, criterion) for u in units}
            filled = [u for u in units if values[u.pk] is not None]
            filled.sort(key=lambda u: values[u.pk], reverse=descending)
            units = filled + [u for u in units if values[u.pk] is None]
        moved, changed = 0, []
        for key, group in _groups(units).items():
            for number, (unit, old) in enumerate(zip(group, before[key]), 1):
                moved += unit.pk != old.pk
                if unit.position != number:
                    unit.position = number
                    changed.append(unit)
        # senza save(): autore e data di modifica delle schede restano quelli
        Unit.objects.bulk_update(changed, ['position'], batch_size=300)
    return moved


def place_by_number(unit):
    """Mette un'unità appena creata prima della prima, fra le sue pari, con un numero provvisorio più alto."""
    if unit.tmp_reference_number is None:
        return
    with transaction.atomic():
        units = list(Unit.objects.filter(fond_id=unit.fond_id, parent_id=unit.parent_id).exclude(pk=unit.pk)
                     .order_by('position', 'sequence_number', 'pk'))
        index = next((i for i, u in enumerate(units) if u.tmp_reference_number is not None
                      and u.tmp_reference_number > unit.tmp_reference_number), len(units))
        units.insert(index, unit)
        for number, u in enumerate(units, 1):
            u.position = number
        Unit.objects.bulk_update(units, ['position'], batch_size=300)


def _groups(units):
    groups = {}
    for unit in units:
        groups.setdefault((unit.fond_id, unit.parent_id), []).append(unit)
    return groups
