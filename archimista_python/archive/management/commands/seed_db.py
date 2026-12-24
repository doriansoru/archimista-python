from django.core.management.base import BaseCommand, CommandError

from archimista_python.archive import demo_data
from archimista_python.archive.demo_guard import ArchiveNotEmpty


class Command(BaseCommand):
    help = 'Inserisce i dati di esempio, solo in un archivio vuoto'

    def handle(self, *args, **options):
        try:
            demo_data.insert()
        except ArchiveNotEmpty as error:
            raise CommandError(error)
        self.stdout.write(self.style.SUCCESS('Dati di esempio inseriti.'))
