"""Accesso ai file caricati (/media/), riservato agli utenti autenticati."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.views.static import serve

# Tipi che il browser può aprire direttamente. Tutto il resto (HTML, SVG, XML...)
# viene scaricato: aperto dallo stesso dominio potrebbe eseguire script
# con la sessione dell'utente.
INLINE_CONTENT_TYPES = {
    'image/jpeg', 'image/png', 'image/webp', 'image/gif',
    'application/pdf', 'video/mp4', 'video/webm',
}


@login_required
def protected_media(request, path):
    """Serve un file da MEDIA_ROOT (serve() blocca i percorsi fuori dalla cartella)."""
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    content_type = response.get('Content-Type', '').split(';')[0].strip().lower()
    if response.status_code == 200 and content_type not in INLINE_CONTENT_TYPES:
        response['Content-Disposition'] = 'attachment'
    response['Cache-Control'] = 'private, no-cache'
    return response
