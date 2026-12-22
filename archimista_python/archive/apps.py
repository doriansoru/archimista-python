from django.apps import AppConfig


class ArchiveConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'archimista_python.archive'
    label = 'archive'

    def ready(self):
        from archimista_python.archive import login_lock, record_search, signals  # noqa: F401
