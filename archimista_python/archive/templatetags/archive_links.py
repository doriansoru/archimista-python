"""Collegamenti a siti esterni inseriti nelle schede."""

from urllib.parse import urlsplit

from django import template
from django.utils.html import format_html

register = template.Library()


@register.filter
def external_link(url):
    """Link cliccabile solo per http/https; ogni altro valore (es. 'javascript:') resta testo."""
    text = str(url or '').strip()
    try:
        parts = urlsplit(text)
        is_web = parts.scheme.lower() in ('http', 'https') and bool(parts.netloc)
    except ValueError:
        is_web = False
    if not is_web:
        return text  # senza mark_safe: il template ne fa l'escape
    return format_html('<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>', text, text)
