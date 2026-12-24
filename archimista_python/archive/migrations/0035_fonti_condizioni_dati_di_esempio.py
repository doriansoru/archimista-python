from django.db import migrations

from archimista_python.archive.aef_exporter.compat import OLD_LEGAL
from archimista_python.archive.vocabularies import seed_source_types

FILE = 'fascicolo o altra unità complessa'


def source_types(apps, schema_editor):
    """Le tipologie delle fonti c'erano solo dopo seed_source_types.py; quelle già presenti non cambiano."""
    SourceType = apps.get_model('archive', 'SourceType')
    if not SourceType.objects.exists():
        seed_source_types(SourceType)


def legal_statuses(apps, schema_editor):
    """La condizione giuridica che la maschera non mostrava passa nell'elenco, dove si può correggere."""
    CreatorLegalStatus = apps.get_model('archive', 'CreatorLegalStatus')
    for creator in apps.get_model('archive', 'Creator').objects.exclude(legal_status=None):
        status = creator.legal_status.strip()
        status = OLD_LEGAL.get(status, status)
        if status and not CreatorLegalStatus.objects.filter(creator=creator, legal_status=status).exists():
            CreatorLegalStatus.objects.create(creator=creator, legal_status=status)


def demo_values(apps, schema_editor):
    """I dati di esempio usavano voci che non esistono nei vocabolari. Solo quelle schede, riconosciute dal nome."""
    Term = apps.get_model('archive', 'Term')

    def term(vocabulary, value):
        return Term.objects.filter(vocabulary__name=vocabulary, term_value=value).first()
    apps.get_model('archive', 'Fond').objects.filter(
        name='Fondo Deliberazioni Comunali', fond_type='Fondo', fond_type_term=None,
    ).update(fond_type='fondo', fond_type_term=term('fonds.fond_type', 'fondo'))
    apps.get_model('archive', 'Unit').objects.filter(
        title__startswith='Delibere della Giunta 185', unit_type='Fascicolo', unit_type_term=None,
    ).update(unit_type=FILE, unit_type_term=term('units.unit_type', FILE))
    apps.get_model('archive', 'Heading').objects.filter(
        name='Torino', heading_type='Luogo').update(heading_type='Toponimo')


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0034_macrotipologie_enti_titolari'),
    ]

    operations = [
        migrations.RunPython(source_types, migrations.RunPython.noop),
        migrations.RunPython(legal_statuses, migrations.RunPython.noop),
        migrations.RunPython(demo_values, migrations.RunPython.noop),
        migrations.RemoveField(model_name='creator', name='legal_status'),
    ]
