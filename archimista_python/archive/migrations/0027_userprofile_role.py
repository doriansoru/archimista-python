"""Ruolo utente. Chi ha già un account conserva la possibilità di modificare."""
from django.db import migrations, models


def keep_existing_access(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    UserProfile = apps.get_model('archive', 'UserProfile')
    for user in User.objects.filter(is_superuser=False):
        UserProfile.objects.update_or_create(user=user, defaults={'role': 'editor'})


class Migration(migrations.Migration):

    dependencies = [
        ('archive', '0026_rebuild_ancestry'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='role',
            field=models.CharField(
                choices=[('reader', 'Sola lettura'), ('editor', 'Redattore')], default='reader',
                help_text='Gli amministratori si riconoscono da is_superuser', max_length=10),
        ),
        migrations.RunPython(keep_existing_access, migrations.RunPython.noop),
    ]
