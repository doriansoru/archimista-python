import logging
import os
import tempfile

from django.conf import settings
from django.shortcuts import render
from django.views.generic import View

from archimista_python.archive.import_utils import AEFError, AEFImporter, format_size

logger = logging.getLogger(__name__)


class ImportAEFView(View):
    template_name = 'archive/import_form.html'

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name)

    def post(self, request, *args, **kwargs):
        aef_file = request.FILES.get('aef_file')
        if not aef_file:
            return render(request, self.template_name, {'error': 'Nessun file caricato.'})
        if aef_file.size > settings.AEF_MAX_UPLOAD_SIZE:
            return render(request, self.template_name, {
                'error': f'Il file supera la dimensione massima di {format_size(settings.AEF_MAX_UPLOAD_SIZE)}.'})

        # Save to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.aef') as tmp:
            tmp_path = tmp.name
            for chunk in aef_file.chunks():
                tmp.write(chunk)

        try:
            AEFImporter(tmp_path, user_id=request.user.pk).run()
            return render(request, self.template_name, {'success': 'Importazione completata con successo!'})
        except AEFError as e:
            # Messaggi scritti per l'utente
            return render(request, self.template_name, {'error': str(e)})
        except Exception:
            logger.exception("Importazione AEF non riuscita")
            return render(request, self.template_name, {
                'error': 'Importazione non riuscita: nessun dato è stato salvato. '
                         'I dettagli sono nel log del server.'})
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
