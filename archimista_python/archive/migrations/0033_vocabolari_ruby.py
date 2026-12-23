from django.db import migrations

from archimista_python.archive.vocabularies import entries, seed

FOND_TYPES = {name: name.lower() for name in ('Fondo', 'Subfondo', 'Serie', 'Sottoserie', 'Sezione')}
FOND_TYPES['Gruppo di fondi'] = 'complesso di fondi'
MANAGERS = {v.capitalize(): v for v, _ in entries('project_managers.qualifier')}
STAKEHOLDERS = {v.capitalize(): v for v, _ in entries('project_stakeholders.qualifier')}
LEGAL = {'Pubblico': 'PU', 'Privato': 'PR'}

# vocabolario -> (modello, campo, valori scritti dalle versioni Python fino alla 0.57 -> valori di Ruby)
OLD_VALUES = {
    'fonds.fond_type': ('Fond', 'fond_type', FOND_TYPES),
    'creator_names.qualifier': ('CreatorName', 'qualifier', {
        'Pseudonimo': 'AL', 'Nome di nascita': 'OT', 'Variante': 'OT', 'Alternativo': 'OT'}),
    'creator_legal_statuses.legal_status': ('CreatorLegalStatus', 'legal_status', LEGAL),
    'custodians.legal_status': ('Custodian', 'legal_status', LEGAL),
    'custodian_names.qualifier': ('CustodianName', 'qualifier', {
        'Ufficiale': 'OT', 'Variante': 'OT', 'Alternativo': 'OT'}),
    'custodian_buildings.custodian_building_type': ('CustodianBuilding', 'custodian_building_type', {
        'Edificio principale': 'sede legale', 'Deposito': 'deposito'}),
    'custodian_contacts.contact_type': ('CustodianContact', 'contact_type', {
        'Telefono': 'tel', 'Fax': 'fax', 'Email': 'email', 'Sito web': 'web'}),
    'projects.project_type': ('Project', 'project_type', {
        text: value for value, text in entries('projects.project_type')}),
    'projects.status': (None, None, {text: value for value, text in entries('projects.status')}),
    'project_managers.qualifier': ('ProjectManager', 'qualifier', MANAGERS),
    'project_stakeholders.qualifier': ('ProjectStakeholder', 'qualifier', STAKEHOLDERS),
    'fe_operas.status': (None, None, {}),
    'units.file_type': (None, None, {}),
    'units.level_type': (None, None, {}),
    'creators.creator_type': (None, None, {}),
    'digital_objects.digital_object_type': (None, None, {
        'Immagine': 'immagine', 'Testo': 'testo', 'Audio': 'audio', 'Video': 'video'}),
}


def to_ruby(apps, schema_editor):
    """Vocabolari con i valori di Archimista Ruby, e le schede che usavano quelli vecchi."""
    Vocabulary, Term = apps.get_model('archive', 'Vocabulary'), apps.get_model('archive', 'Term')
    for name, (model, field, values) in OLD_VALUES.items():
        terms = Term.objects.filter(vocabulary__name=name)
        for old, new in values.items():
            if model:
                apps.get_model('archive', model).objects.filter(**{field: old}).update(**{field: new})
            # la voce cambia valore ma resta la stessa: le schede collegate non si staccano
            if not terms.filter(term_value=new).exists():
                for term in terms.filter(term_value=old)[:1]:
                    term.term_value = new
                    term.save()
        extra = terms.exclude(term_value__in=[value for value, _ in entries(name)])
        if name == 'fonds.fond_type':
            # una tipologia tolta dall'elenco resta scritta nella scheda
            for fond in apps.get_model('archive', 'Fond').objects.filter(fond_type_term__in=extra):
                if not fond.fond_type:
                    fond.fond_type = fond.fond_type_term.term_value
                    fond.save()
        extra.delete()
    seed(Vocabulary, Term)


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0032_registro_import'),
    ]

    operations = [migrations.RunPython(to_ruby, migrations.RunPython.noop)]
