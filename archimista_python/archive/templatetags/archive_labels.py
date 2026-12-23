"""Etichette dei valori registrati come codici."""

from django import template

from archimista_python.archive import vocabularies

register = template.Library()


@register.filter
def vocab(value, name):
    """{{ row.contact_type|vocab:"custodian_contacts.contact_type" }}; un valore fuori elenco resta com'è."""
    return vocabularies.label(name, value) if value else ''


@register.filter
def language(code):
    return vocabularies.language_name(code) or ''
