"""Fai posto: sposta un'unità a un altro numero, o apre e chiude un posto vuoto nella segnatura provvisoria."""

import hashlib
import re

from django.db import transaction
from django.utils import timezone

from archimista_python.archive.models import Unit
from archimista_python.archive.permissions import current_user_id
from archimista_python.archive.unit_order import reorder_units

MOVE, OPEN, CLOSE = 'move', 'open', 'close'
CODES = ('tmp_reference_string', 'reference_number')
FINAL_NUMBER = re.compile(r'(.*?)([0-9]+)(\s*)', re.S)


class Plan:
    """Che cosa cambierebbe: lo usano sia l'anteprima sia l'applicazione, così non possono dire cose diverse."""

    def __init__(self, fond, action, number, unit=None, codes=False):
        self.fond, self.action, self.number = fond, action, number
        self.units = list(Unit.objects.filter(fond=fond).order_by('position', 'sequence_number', 'pk'))
        self.moved = next((u for u in self.units if unit is not None and u.pk == unit.pk), None)
        self.error = ''
        numbers = self._numbers()
        self._padded = {(name, match[1], len(match[2])) for u in self.units for name in CODES
                        if (match := _split(getattr(u, name))) and match[2].startswith('0')}
        with_codes = {u.pk: self._new_codes(u, new) for u, new in numbers}
        self.stale_codes = 0 if codes else sum(bool(c) for c in with_codes.values())
        # [(unità, {campo: valore nuovo})], nell'ordine dei numeri nuovi
        self.changes = [(u, {'tmp_reference_number': new, **(with_codes[u.pk] if codes else {})})
                        for u, new in sorted(numbers, key=lambda n: n[1])]
        self.duplicates = self._duplicates() if codes else []
        self.unsorted = action == MOVE and self._unsorted()

    def _numbers(self):
        """[(unità, numero nuovo)], solo quelle che cambiano."""
        n, taken = self.number, any(u.tmp_reference_number == self.number for u in self.units)
        if self.action == CLOSE:
            if taken:
                self.error = f'Il numero {n} non è vuoto: per chiudere il posto non deve averlo nessuna unità.'
                return []
            result = self._shift(n + 1, None, -1)
            if not result:
                self.error = f'Dopo il {n} non ci sono unità da far tornare indietro.'
            return result
        if self.action == OPEN:
            if not taken:
                self.error = f'Il numero {n} è già libero.'
                return []
            return self._shift(n, None, 1)
        old = self.moved.tmp_reference_number
        if old == n:
            self.error = f"L'unità ha già il numero {n}."
            return []
        if not taken:
            others = []
        elif old is None:
            others = self._shift(n, None, 1)
        elif old > n:
            others = self._shift(n, old - 1, 1)
        else:
            others = self._shift(old + 1, n, -1)
        return [*others, (self.moved, n)]

    def _shift(self, first, last, step):
        return [(u, u.tmp_reference_number + step) for u in self.units
                if u is not self.moved and u.tmp_reference_number is not None
                and first <= u.tmp_reference_number and (last is None or u.tmp_reference_number <= last)]

    def _new_codes(self, unit, new):
        """Le segnature che finiscono con il numero vecchio, con quello nuovo e gli stessi zeri davanti."""
        result = {}
        for name in CODES:
            match = _split(getattr(unit, name))
            if not match or unit.tmp_reference_number is None or int(match[2]) != unit.tmp_reference_number:
                continue
            if name == 'reference_number' and (unit.folder_number is not None or unit.file_number is not None):
                continue  # viene da busta e fascicolo, non dal numero provvisorio
            width = len(match[2])
            padded = (name, match[1], width) in self._padded
            result[name] = match[1] + (str(new).zfill(width) if padded else str(new)) + match[3]
        return result

    def _duplicates(self):
        """Segnature nuove che ha già un'unità che non cambia."""
        found = set()
        for name in CODES:
            new = {u.pk: values[name] for u, values in self.changes if name in values}
            found |= set(new.values()) & {getattr(u, name) for u in self.units if u.pk not in new}
        return sorted(found)

    def _unsorted(self):
        """True se oggi le unità non sono in ordine di numero: spostarne una le riordina tutte."""
        last = {}
        for u in self.units:
            value = float('inf') if u.tmp_reference_number is None else u.tmp_reference_number
            if value < last.get(u.parent_id, 0):
                return True
            last[u.parent_id] = value
        return False

    @property
    def token(self):
        """Impronta dell'anteprima: se intanto i dati sono cambiati, si rivede prima di applicare."""
        seen = [(u.pk, u.tmp_reference_number, u.tmp_reference_string, u.reference_number, sorted(values.items()))
                for u, values in self.changes]
        return hashlib.sha256(repr((self.action, self.number, seen)).encode()).hexdigest()

    def rows(self):
        return [{'unit': u, 'moved': u is self.moved,
                 'cells': [{'old': getattr(u, name), 'new': values.get(name), 'changed': name in values}
                           for name in ('tmp_reference_number', *CODES)]} for u, values in self.changes]

    def apply(self):
        with transaction.atomic():
            now, author = timezone.now(), current_user_id.get()
            for unit, values in self.changes:
                for name, value in values.items():
                    setattr(unit, name, value)
                unit.updated_at = now
                if author:
                    unit.updated_by = author
            Unit.objects.bulk_update([u for u, _ in self.changes],
                                     ['tmp_reference_number', *CODES, 'updated_at', 'updated_by'], batch_size=100)
            if self.action == MOVE:
                reorder_units([self.fond.pk], [('tmp_reference_number', False)])


def empty_places(units):
    """[(numero vuoto, unità precedente o None, unità seguente)]; di più numeri vuoti di seguito, il primo."""
    result, previous = [], None
    for unit in units:  # in ordine di numero
        if unit.tmp_reference_number is None:
            break
        first = 1 if previous is None else previous.tmp_reference_number + 1
        if unit.tmp_reference_number > first:
            result.append((first, previous, unit))
        previous = unit
    return result


def mark_empty_places(rows):
    """Mette in ogni riga ({'unit': …}) il posto vuoto che la precede: {'first', 'last'}, o None."""
    units = sorted((r['unit'] for r in rows if r['unit'].tmp_reference_number is not None), key=lambda u: u.tmp_reference_number)
    # un elenco può cominciare da qualsiasi numero: prima della prima unità è un vuoto solo se manca l'1
    found = {after.pk: {'first': first, 'last': after.tmp_reference_number - 1}
             for first, before, after in empty_places(units) if before or after.tmp_reference_number == 2}
    for row in rows:
        row['empty'] = found.get(row['unit'].pk)
    return rows


def _split(code):
    """(prefisso, cifre finali, spazi) di una segnatura; None se non finisce con un numero."""
    match = FINAL_NUMBER.fullmatch(code or '')
    return match and ('', *match.groups())
