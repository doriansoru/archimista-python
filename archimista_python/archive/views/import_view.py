import logging
import os
import tempfile

from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import View

from archimista_python.archive import import_log
from archimista_python.archive.models import Import
from archimista_python.archive.import_utils import AEFError, AEFImporter, format_size

logger = logging.getLogger(__name__)


class ImportAEFView(View):
    template_name = 'archive/import_form.html'

    def get(self, request, *args, **kwargs):
        return self.page(request)

    def page(self, request, **context):
        imports = [(log, import_log.counts(log)) for log in Import.objects.filter(status='done').order_by('-pk')]
        return render(request, self.template_name, {'imports': imports, **context})

    def post(self, request, *args, **kwargs):
        aef_file = request.FILES.get('aef_file')
        if not aef_file:
            return self.page(request, error='Nessun file caricato.')
        if aef_file.size > settings.AEF_MAX_UPLOAD_SIZE:
            return self.page(
                request, error=f'Il file supera la dimensione massima di {format_size(settings.AEF_MAX_UPLOAD_SIZE)}.')

        # Save to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.aef') as tmp:
            tmp_path = tmp.name
            for chunk in aef_file.chunks():
                tmp.write(chunk)

        importer = AEFImporter(tmp_path, user_id=request.user.pk)
        try:
            with import_log.recording(aef_file.name, 'AEF', request.user.pk) as log:
                importer.run()
            messages.success(request, 'Importazione completata con successo!')
            return redirect('archive:import_detail', pk=log.pk)
        except AEFError as e:
            # Messaggi scritti per l'utente
            return self.page(request, error=str(e))
        except Exception:
            logger.exception("Importazione AEF non riuscita")
            importer.remove_created_files()
            return self.page(request, error='Importazione non riuscita: nessun dato è stato salvato. '
                                            'I dettagli sono nel log del server.')
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


class ImportDetailView(View):
    """Esito di un import: schede create, possibili doppioni, dati del file rimasti fuori."""

    def get(self, request, pk):
        log = get_object_or_404(Import, pk=pk, status='done')
        return render(request, 'archive/import_detail.html', {
            'log': log, 'counts': import_log.counts(log), 'root': log.importable,
            'duplicates': [(label, name, f'archive:{kind}_detail', new, old)
                           for label, kind, name, new, old in import_log.duplicates(log)]})


class ImportUndoView(View):
    """Annulla un import; prima mostra che cosa si perderebbe in più."""

    def get(self, request, pk):
        log = get_object_or_404(Import, pk=pk, status='done')
        changes = import_log.changes(log, import_log.collect(log))
        return render(request, 'archive/import_undo.html', {
            'log': log, 'counts': import_log.counts(log), **changes, 'changed': any(changes.values())})

    def post(self, request, pk):
        log = get_object_or_404(Import, pk=pk, status='done')
        name = log.file_name
        import_log.undo(log)
        messages.success(request, f'Import di "{name}" annullato.')
        return redirect('archive:import_aef')
