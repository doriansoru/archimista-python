"""Estremi cronologici con le regole di Archimista Ruby (lib/archidate).

Formati: YMD, YM, Y (data puntuale), C (secolo), O (data aperta), U (data sconosciuta).
Ogni estremo è un intervallo da-a: l'anno 1850 va dal 1850-01-01 al 1850-12-31.
"""
from calendar import monthrange
from datetime import date

OPEN_DATE = date(9999, 12, 31)
MONTHS = ('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre '
          'novembre dicembre').split()
ROMAN = 'I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI'.split()
INTERVALS = {
    'beginning': (1, 10, 'inizio'), 'end': (91, 100, 'fine'), 'middle': (46, 55, 'metà'),
    'first_half': (1, 50, 'prima metà'), 'second_half': (51, 100, 'seconda metà'),
    'first_quarter': (1, 25, 'primo quarto'), 'second_quarter': (26, 50, 'secondo quarto'),
    'third_quarter': (51, 75, 'terzo quarto'), 'last_quarter': (76, 100, 'ultimo quarto'),
}
SPECS = {'ante': 0, 'idem': 1, 'circa': 2, 'post': 3}
VALIDITIES = {'C': 0, 'U': 1, 'Q': 2, 'UQ': 3}
SIDES = ('start', 'end')


class DateError(ValueError):
    pass


def month_end(year, month):
    return date(year, month, monthrange(year, month)[1])


def _number(text, message, low, high):
    text = str(text or '').strip()
    if not (text.isascii() and text.isdigit() and low <= int(text) <= high):
        raise DateError(message)
    return int(text)


def century_interval(first, last):
    """L'intervallo del secolo che va da first a last; '' è il secolo intero, None nessuno."""
    if not first or not last or (first.month, first.day, last.month, last.day) != (1, 1, 12, 31):
        return None
    if (first.year - 1) // 100 != (last.year - 1) // 100:
        return None
    limits = ((first.year - 1) % 100 + 1, (last.year - 1) % 100 + 1)
    if limits == (1, 100):
        return ''
    return next((key for key, (a, b, _) in INTERVALS.items() if (a, b) == limits), None)


def stored_format(event, side):
    """Formato di un estremo registrato. Fino alla 0.56 la maschera scriveva sempre Y (o niente):
    in quel caso si ricava dall'intervallo."""
    fmt = getattr(event, f'{side}_date_format') or ''
    if fmt not in ('', 'Y'):
        return fmt
    first, last = getattr(event, f'{side}_date_from'), getattr(event, f'{side}_date_to')
    if not first or fmt == 'Y' and getattr(event, f'{side}_date_spec') in ('ante', 'post'):
        return 'Y'
    if first == OPEN_DATE:
        return 'O'
    if first == last:
        return 'YMD'
    if last is None:
        display = getattr(event, f'{side}_date_display') or ''
        return 'Y' if fmt or display.strip() == str(first.year) else 'YMD'
    if first.year == last.year and first.month == last.month and last == month_end(last.year, last.month):
        return 'YM'
    if not fmt and century_interval(first, last) is not None:
        return 'C'
    return 'Y'


def stored_values(event, side):
    """I valori della maschera per un estremo registrato."""
    fmt = stored_format(event, side)
    first, last = getattr(event, f'{side}_date_from'), getattr(event, f'{side}_date_to')
    values = {'format': 'Y' if fmt in ('YMD', 'YM', 'Y') else fmt,
              'spec': getattr(event, f'{side}_date_spec') or 'idem',
              'valid': getattr(event, f'{side}_date_valid') or 'C',
              'year': '', 'month': '', 'day': '', 'century': '', 'interval': ''}
    if values['format'] == 'Y':
        if first:
            values['year'] = str(first.year)
            if fmt in ('YMD', 'YM'):
                values['month'] = str(first.month)
            if fmt == 'YMD':
                values['day'] = str(first.day)
        else:  # schede con il solo testo, per esempio "1800"
            display = (getattr(event, f'{side}_date_display') or '').strip()
            if display.isascii() and display.isdigit() and len(display) <= 4:
                values['year'] = display
    elif fmt == 'C' and first:
        values['century'] = str((first.year - 1) // 100 + 1)
        values['interval'] = century_interval(first, last) or ''
    return values


def significant(values):
    """I soli valori che contano per il formato scelto: servono a capire se l'estremo è cambiato."""
    names = {'Y': ('spec', 'year', 'month', 'day', 'valid'),
             'C': ('century', 'interval', 'valid')}.get(values['format'], ())
    return (values['format'], *(str(values[name] or '').strip() for name in names))


def compute(side, values):
    """Dai valori della maschera ai campi dell'evento (senza il prefisso start_/end_)."""
    fmt, spec, valid = values['format'], values['spec'] or 'idem', values['valid'] or 'C'
    if fmt == 'O':
        return {'format': 'O', 'spec': 'idem', 'valid': 'C', 'from': OPEN_DATE, 'to': OPEN_DATE, 'display': ''}
    if fmt == 'U':
        return {'format': 'U', 'spec': 'idem', 'valid': 'U', 'from': None, 'to': None, 'display': '?'}
    if fmt == 'C':
        century = _number(values['century'], 'scegliere il secolo', 1, len(ROMAN))
        low, high, label = INTERVALS.get(values['interval'], (1, 100, ''))
        base, spec = (century - 1) * 100, 'idem'
        first, last = date(base + low, 1, 1), date(base + high, 12, 31)
        text = f'{label} sec. {ROMAN[century - 1]}'.strip()
    else:
        year = _number(values['year'], "l'anno deve essere un numero intero maggiore di zero", 1, 9999)
        month = _number(values['month'], 'mese non valido', 1, 12) if values['month'] else None
        day = _number(values['day'], 'giorno non valido', 1, 31) if values['day'] else None
        if day and not month:
            raise DateError('manca il mese')
        try:
            first = date(year, month or 1, day or 1)
        except ValueError:
            raise DateError('data inesistente') from None
        text = ' '.join(str(part) for part in (year, month and MONTHS[month - 1], day) if part)
        fmt = 'YMD' if day else 'YM' if month else 'Y'
        last = first if day else month_end(year, month or 12)
        if side == 'start' and spec == 'post':
            first = last
        if side == 'end' and spec == 'ante':
            last = first
        if spec != 'idem':
            text = f'{spec} {text}'
    if first > date.today():
        raise DateError('non può essere posteriore al giorno odierno')
    text = {'U': f'{text} ?', 'Q': f'[{text}]', 'UQ': f'[{text} ?]'}.get(valid, text)
    return {'format': fmt, 'spec': spec, 'valid': valid, 'from': first, 'to': last, 'display': text}


def order_date(event):
    """Chiave di ordinamento di Ruby: 2000-12-31|3|2000-12-31|0|2004-01-01|0|0"""
    parts = [event.start_date_from, SPECS.get(event.start_date_spec), event.start_date_to,
             VALIDITIES.get(event.start_date_valid), event.end_date_to, SPECS.get(event.end_date_spec),
             VALIDITIES.get(event.end_date_valid)]
    return '|'.join(f'{p.year:04}-{p.month:02}-{p.day:02}' if isinstance(p, date) else str(p)
                    for p in parts if p is not None)


def equal_bounds(event):
    """Vero se l'estremo finale è uguale a quello iniziale (in tutto, come in Ruby)."""
    return bool(event.start_date_from and event.end_date_from) and all(
        getattr(event, f'start_date_{n}') == getattr(event, f'end_date_{n}') for n in ('from', 'to')) and all(
        stored_values(event, 'start')[n] == stored_values(event, 'end')[n] for n in ('format', 'spec', 'valid'))
