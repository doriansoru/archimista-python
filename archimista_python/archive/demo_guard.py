"""I dati di esempio svuotano l'archivio prima di riempirlo: si possono inserire solo se è vuoto."""

from archimista_python.archive import models as m

RECORDS = (m.Fond, m.Unit, m.Creator, m.Custodian, m.Source, m.Heading, m.Anagraphic, m.Institution,
           m.DocumentForm, m.Project, m.Editor, m.Classification, m.DigitalObject)
MESSAGE = "L'archivio contiene già delle schede: dati di esempio non inseriti, nulla è stato cancellato."


class ArchiveNotEmpty(Exception):
    def __init__(self):
        super().__init__(MESSAGE)


def has_records():
    return any(model._base_manager.exists() for model in RECORDS)


def require_empty():
    if has_records():
        raise ArchiveNotEmpty
