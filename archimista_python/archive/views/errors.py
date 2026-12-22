"""Messaggi di errore per l'utente: il dettaglio tecnico va solo nel log."""

import logging

from django.http import Http404, JsonResponse

logger = logging.getLogger(__name__)


def json_error(exc):
    """Risposta JSON 400 generica; l'eccezione completa finisce nel log."""
    if isinstance(exc, Http404):
        message = 'Elemento non trovato.'
    else:
        logger.error('Operazione non riuscita', exc_info=exc)
        message = 'Operazione non riuscita. I dettagli sono nel log del server.'
    return JsonResponse({'status': 'error', 'message': message}, status=400)
