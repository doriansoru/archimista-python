"""Testi Textile nelle pagine."""

from django import template
from django.utils.safestring import mark_safe

from archimista_python.archive.textile import blocks, blocks_html, plain

register = template.Library()


@register.filter
def textile(text):
    """Testo formattato; stringa vuota se non c'è niente, così si può usare |default."""
    html = blocks_html(blocks(text), ' target="_blank" rel="noopener noreferrer"')
    return mark_safe(f'<div class="textile">{html}</div>') if html else ''


@register.filter
def textile_plain(text):
    """Solo il testo, senza simboli, per elenchi ed estratti."""
    return plain(text)
