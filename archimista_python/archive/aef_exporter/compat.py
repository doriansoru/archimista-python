"""
Corrispondenze fra i campi di Archimista Python e quelli di Archimista Ruby (3.x e 4.0).

Ruby scarta le colonne che non conosce, quindi i record portano sia i nomi Python sia
quelli Ruby; rifiuta invece l'intero pacchetto se trova un tipo di record sconosciuto:
quelli che esistono solo in Python vanno in EXTRA_FILE, che Ruby ignora perché il
percorso contiene "public".
"""

from archimista_python.archive.vocabularies import CORPORATE_TYPES, CUSTODIAN_TYPES  # noqa: F401

EXTRA_FILE = 'public/archimista_python.json'

ASSOCIATION_TYPES = ['collegato a', 'succede a', 'precede', 'sovraordinato a', 'dipendente da']

# Ente titolare dei dati di esempio: fino alla 0.60 finiva negli AEF senza vedersi nella maschera
DEMO_OWNER = 'Ministero dei Beni Culturali'

# Condizione giuridica scritta per esteso dalle versioni Python fino alla 0.57
OLD_LEGAL = {'Pubblico': 'PU', 'Privato': 'PR'}

# campo Python -> colonna Ruby
FIELD_ALIASES = {
    'iccd_description': {'denomination': 'ogtd', 'object_type': 'ogts'},
    'iccd_subject': {'subject': 'sgti'},
    'iccd_damage': {'description': 'stcs'},
    'iccd_author': {'name': 'autn', 'role': 'autk'},
    'source': {'book_title': 'x_book_title', 'institution': 'x_institution',
               'volume': 'x_volume', 'pages': 'x_pages', 'periodical': 'x_periodical', 'issue': 'x_issue'},
}

# Tipi di fascicolo scritti dalle versioni Python fino alla 0.56
OLD_FILE_TYPES = {'personale': 'fascicolo personale', 'edilizia': 'fascicolo di edilizia'}

# Ruby riconosce la denominazione principale (e le altre dei complessi) solo con questa
# qualifica; quella scritta in Python resta in 'python_qualifier'.
NAME_QUALIFIERS = {'creator_name': 'A', 'custodian_name': 'OT', 'fond_name': 'O'}


def ruby_id(names, value):
    """Id Ruby di una voce di riferimento, None se Ruby non la prevede."""
    value = (value or '').strip().lower()
    return names.index(value) + 1 if value in names else None


def ruby_name(names, number):
    """Voce di riferimento Ruby con quell'id."""
    return names[number - 1] if isinstance(number, int) and 1 <= number <= len(names) else None


def add_ruby_fields(name, fields):
    """Aggiunge a un record in uscita le colonne Ruby equivalenti."""
    for python_name, ruby_column in FIELD_ALIASES.get(name, {}).items():
        if python_name in fields:
            fields.setdefault(ruby_column, fields[python_name])
    if name in NAME_QUALIFIERS and (fields.get('preferred') or name == 'fond_name'):
        fields['python_qualifier'] = fields.get('qualifier')
        fields['qualifier'] = NAME_QUALIFIERS[name]
    return fields


def add_python_fields(name, fields):
    """Completa un record in entrata scritto da Ruby con i nomi usati qui."""
    for python_name, ruby_column in FIELD_ALIASES.get(name, {}).items():
        if fields.get(python_name) is None and fields.get(ruby_column) is not None:
            fields[python_name] = fields[ruby_column]
    if 'python_qualifier' in fields:
        fields['qualifier'] = fields['python_qualifier']
    if name == 'unit' and fields.get('file_type') in OLD_FILE_TYPES:
        fields['file_type'] = OLD_FILE_TYPES[fields['file_type']]
    return fields
