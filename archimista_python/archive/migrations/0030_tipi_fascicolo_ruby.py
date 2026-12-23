from django.db import migrations

OLD_FILE_TYPES = {'personale': 'fascicolo personale', 'edilizia': 'fascicolo di edilizia'}


def to_ruby(apps, schema_editor):
    """Tipi di fascicolo con i valori di Archimista Ruby."""
    units = apps.get_model('archive', 'Unit').objects
    for old, new in OLD_FILE_TYPES.items():
        units.filter(file_type=old).update(file_type=new)


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0029_codici_ruby'),
    ]

    operations = [migrations.RunPython(to_ruby, migrations.RunPython.noop)]
