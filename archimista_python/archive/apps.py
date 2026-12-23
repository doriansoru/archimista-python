from django.apps import AppConfig


class ArchiveConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'archimista_python.archive'
    label = 'archive'

    def ready(self):
        from django.db.models import fields
        fields.BLANK_CHOICE_LABEL = '-- Seleziona --'  # quella di Django non è tradotta

        from archimista_python.archive import login_lock, record_search, signals  # noqa: F401
