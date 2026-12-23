"""Tabella delle unità di un complesso: colonne, scrittura di una cella, numeri provvisori (Ruby: units/gridview)."""

from django.db import transaction
from django.db.models import F
from django.forms import modelform_factory
from django.utils import timezone

from archimista_python.archive.forms.rows import term_choices
from archimista_python.archive.forms.sc2 import SC2_TYPES, sc2_type
from archimista_python.archive.models import Term, Unit
from archimista_python.archive.permissions import current_user_id

# campo -> (etichetta, tipo di cella, larghezza in rem); 'term' = menu del vocabolario units.<campo>
COLUMNS = {
    'tmp_reference_number': ('Segnatura provvisoria - numero', 'number', 7),
    'tmp_reference_string': ('Segnatura provvisoria - testo', 'text', 10),
    'title': ('Titolo', 'text', 24),
    'folder_number': ('Busta', 'number', 6),
    'file_number': ('Fascicolo', 'number', 6),
    'reference_number': ('Segnatura definitiva', 'text', 12),
    'preferred_event': ('Estremi cronologici', 'date', 12),
    'unit_type': ('Tipologia', 'term', 12),
    'given_title': ('Titolo attribuito', 'check', 5),
    'content': ('Contenuto', 'text', 24),
    'extent': ('Consistenza', 'text', 14),
    'sc2_tsk': ('Scheda speciale', 'sc2', 12),
    'medium': ('Supporto', 'term', 10),
    'physical_type': ('Tipologia fisica', 'term', 12),
    'physical_description': ('Descrizione estrinseca', 'text', 20),
    'physical_container_type': ('Contenitore - tipologia', 'text', 12),
    'physical_container_title': ('Contenitore - titolo', 'text', 14),
    'physical_container_number': ('Contenitore - numero', 'text', 9),
    'preservation': ('Stato di conservazione', 'term', 12),
    'preservation_note': ('Note sullo stato di conservazione', 'text', 20),
    'access_condition': ('Condizione di accesso', 'term', 14),
    'access_condition_note': ('Note alla condizione di accesso', 'text', 20),
    'use_condition': ('Condizione di riproduzione', 'term', 14),
    'use_condition_note': ('Note alla condizione di riproduzione', 'text', 20),
    'related_materials': ('Documentazione collegata', 'text', 20),
    'arrangement_note': ("Nota dell'archivista", 'text', 20),
    'restoration': ('Restauri', 'text', 20),
    'note': ('Appunti di servizio', 'text', 20),
}
DEFAULT = ['tmp_reference_number', 'title', 'folder_number', 'file_number', 'reference_number', 'preferred_event', 'unit_type']


def choices(name):
    kind = COLUMNS[name][1]
    if kind == 'term':
        return [('', ''), *term_choices(f'units.{name}')[1:]]
    return [('', ''), *SC2_TYPES] if kind == 'sc2' else None


def columns(names):
    return [{'name': name, 'label': label, 'kind': kind, 'width': width, 'choices': choices(name)}
            for name, (label, kind, width) in COLUMNS.items() if name in names]


def value_of(unit, name):
    value = sc2_type(unit) if name == 'sc2_tsk' else getattr(unit, name)
    return '' if value is None else value


def cells(unit, chosen):
    """Valori di una riga; un valore fuori vocabolario (per esempio importato) resta fra le scelte."""
    out = []
    for column in chosen:
        if column['kind'] == 'date':
            from archimista_python.archive.report_lists import date
            out.append({'column': column, 'value': date(unit)})
            continue
        value = value_of(unit, column['name'])
        off_list = column['choices'] is not None and value not in [key for key, _ in column['choices']]
        out.append({'column': column, 'value': value, 'off_list': off_list})
    return out


def write(unit, name, value):
    """Scrive una cella. Restituisce il messaggio d'errore, o None se è andata bene."""
    kind = COLUMNS[name][1] if name in COLUMNS else 'date'
    if kind == 'date':
        return 'Questa colonna non si modifica qui.'
    changed = [name]
    if kind in ('term', 'sc2'):
        value = value.strip()
        if value != value_of(unit, name) and value not in [key for key, _ in choices(name)]:
            return 'Voce non presente nel menu.'
        if kind == 'term' and hasattr(Unit, f'{name}_term_id'):
            term = Term.objects.filter(vocabulary__name=f'units.{name}', term_value=value).first() if value else None
            setattr(unit, f'{name}_term', term)
            changed.append(f'{name}_term')
        if kind == 'sc2':
            card = getattr(unit, 'sc2_card', None)
            if card and not value:
                return 'La scheda speciale è compilata: si toglie dalla scheda dell\'unità.'
            if card and value != sc2_type(unit):
                card.card_type = value
                card.save(update_fields=['card_type'])
        setattr(unit, name, value or None)
    elif kind == 'check':
        setattr(unit, name, bool(value))
    else:
        form = modelform_factory(Unit, fields=[name])({name: value}, instance=unit)
        if name == 'title':
            form.fields[name].required = True
        if not form.is_valid():
            return ' '.join(form.errors[name])
    # solo questo campo: un'altra finestra può aver cambiato il resto della scheda
    unit.save(update_fields=[*changed, 'updated_by', 'updated_at'])


def shift_numbers(fond, first, last, step):
    """Aumenta o diminuisce la segnatura provvisoria (numero) da `first` a `last` compresi; last None = tutte le successive."""
    units = Unit.objects.filter(fond=fond, tmp_reference_number__gte=first)
    if last is not None:
        units = units.filter(tmp_reference_number__lte=last)
    author = {'updated_by': current_user_id.get()} if current_user_id.get() else {}
    return units.update(tmp_reference_number=F('tmp_reference_number') + step, updated_at=timezone.now(), **author)


def add_units(fond, count, title, unit_type='', number=None):
    """Aggiunge in fondo `count` unità uguali, con la segnatura provvisoria progressiva da `number`."""
    term = Term.objects.filter(vocabulary__name='units.unit_type', term_value=unit_type).first() if unit_type else None
    with transaction.atomic():
        for index in range(count):
            Unit.objects.create(fond=fond, title=title, unit_type=term.term_value if term else None, unit_type_term=term,
                                tmp_reference_number=None if number is None else number + index)
