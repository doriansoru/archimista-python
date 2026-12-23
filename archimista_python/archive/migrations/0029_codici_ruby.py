from django.db import migrations


def to_ruby(apps, schema_editor):
    """Enti e condizione giuridica con i codici di Archimista Ruby."""
    apps.get_model('archive', 'Creator').objects.filter(creator_type='E').update(creator_type='C')
    custodians = apps.get_model('archive', 'Custodian').objects
    custodians.filter(legal_status='P').update(legal_status='PU')
    custodians.filter(legal_status='R').update(legal_status='PR')


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0028_campi_iccd_e_fonti_v4'),
    ]

    operations = [migrations.RunPython(to_ruby, migrations.RunPython.noop)]
