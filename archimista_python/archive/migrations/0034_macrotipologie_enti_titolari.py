from django.db import migrations

from archimista_python.archive.vocabularies import seed_types

# Il conservatore dei dati di esempio, scritto in un campo che la maschera non mostrava
DEMO_OWNER = 'Ministero dei Beni Culturali'


def types(apps, schema_editor):
    """Macrotipologie e tipologie di ente di Archimista Ruby; 'Archivio di Stato' era solo dei dati di esempio."""
    CustodianType = apps.get_model('archive', 'CustodianType')
    seed_types(CustodianType, apps.get_model('archive', 'CreatorCorporateType'))
    demo = CustodianType.objects.filter(custodian_type__iexact='Archivio di Stato')
    state = CustodianType.objects.filter(custodian_type__iexact='stato').first()
    apps.get_model('archive', 'Custodian').objects.filter(custodian_type__in=demo).update(custodian_type=state)
    demo.delete()


def owners(apps, schema_editor):
    """Il vecchio campo singolo passa nell'elenco degli enti titolari, dove si può correggere."""
    CustodianOwner = apps.get_model('archive', 'CustodianOwner')
    for custodian in apps.get_model('archive', 'Custodian').objects.exclude(owner=None):
        owner = custodian.owner.strip()
        rows = CustodianOwner.objects.filter(custodian=custodian, owner=owner)
        if owner and owner != DEMO_OWNER and not rows.exists():
            CustodianOwner.objects.create(custodian=custodian, owner=owner)


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0033_vocabolari_ruby'),
    ]

    operations = [
        migrations.RunPython(types, migrations.RunPython.noop),
        migrations.RunPython(owners, migrations.RunPython.noop),
        migrations.RemoveField(model_name='custodian', name='owner'),
    ]
