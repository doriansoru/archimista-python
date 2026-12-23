"""
Handler per i formset delle viste Unit.

Questo modulo estrae la logica di gestione dei form e formset
dalle viste UnitCreateView/UnitUpdateView, riducendole a semplici orchestratori.
"""

from django.db import transaction
from django.db import models

from archimista_python.archive.models import Unit, IccdAuthor, IccdDescription, Term
from archimista_python.archive.forms import (
    UnitForm,
    UnitIdentifierFormSet, UnitOtherReferenceNumberFormSet, UnitLangFormSet,
    UnitDamageFormSet, UnitUrlFormSet, UnitEditorFormSet,
    RelUnitHeadingFormSet, RelUnitSourceFormSet, RelUnitAnagraphicFormSet,
    FeFractLandParcelFormSet, FeFractEdilParcelFormSet,
    SC2_TYPES, sc2_type, Sc2Form, Sc2AuthorFormSet, Sc2TextualElementFormSet,
    Sc2VisualElementFormSet, Sc2TechniqueFormSet, Sc2ScaleFormSet, Sc2CommissionFormSet,
    IccdDescriptionForm, IccdTechSpecForm, IccdSubjectFormSet, IccdDamageFormSet, IccdAuthorFormSet,
    FscCodeFormSet, FscOrganizationFormSet, FscNationalityFormSet, FscOpenFormSet, FscCloseFormSet,
    FeIdentificationFormSet, FeContextFormSet, FeOperaFormSet, FeDesignerFormSet,
    FeCadastralFormSet, FeLandParcelFormSet,
    describe, event_formset, save_events,
)


# =============================================================================
# Helper generico per salvataggio formset
# =============================================================================

def save_formset_group(formsets, instance=None, link_field='unit', request_post=None):
    """Salva un gruppo di formset inline con validazione e controllo dati vuoti.

    Pattern estratto da UnitCreateView/UnitUpdateView:
    - fs.instance = instance
    - fs.is_valid() → fs.save(commit=False)
    - Per ogni form: salva solo se c'è almeno un campo compilato
    - Se DELETE=True e ha pk, elimina

    Args:
        formsets: lista di formset da salvare
        instance: istanza del modello padre (Unit, IccdDescription, ecc.)
        link_field: nome del campo FK per collegare all'istanza ('unit', 'iccd', ecc.)
        request_post: se fornito, inizializza i formset con POST data
    """
    for fs in formsets:
        if instance is not None:
            fs.instance = instance
        if fs.is_valid():
            fs.save(commit=False)
            for form in fs.forms:
                if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                    # Salva solo se c'è almeno un campo compilato
                    if any(v for k, v in form.cleaned_data.items() if k not in ('id', 'DELETE') and v):
                        if instance is not None:
                            setattr(form.instance, link_field, instance)
                        form.save()
                elif form.cleaned_data and form.cleaned_data.get('DELETE', False) and form.instance.pk:
                    form.instance.delete()


# =============================================================================
# Handler: Estensioni Unit (6 formset + 3 relazioni)
# =============================================================================

class UnitExtensionsHandler:
    """Gestisce i formset delle estensioni e relazioni dell'unità.

    Formset gestiti (9):
    - UnitIdentifier, UnitOtherReferenceNumber, UnitLang
    - UnitDamage, UnitUrl, UnitEditor
    - RelUnitHeading, RelUnitSource, RelUnitAnagraphic
    """

    EXTENSION_FORMSETS = [
        'unit_identifier_formset',
        'unit_other_reference_number_formset',
        'unit_lang_formset',
        'unit_damage_formset',
        'unit_url_formset',
        'unit_editor_formset',
        'rel_unit_heading_formset',
        'rel_unit_source_formset',
        'rel_unit_anagraphic_formset',
    ]

    @staticmethod
    def build_formsets(post_data=None, instance=None):
        """Crea tutti i formset delle estensioni."""
        kwargs = {'instance': instance} if instance else {}
        if post_data:
            kwargs['data'] = post_data

        return {
            'unit_identifier_formset': UnitIdentifierFormSet(**kwargs),
            'unit_other_reference_number_formset': UnitOtherReferenceNumberFormSet(**kwargs),
            'unit_lang_formset': UnitLangFormSet(**kwargs),
            'unit_damage_formset': UnitDamageFormSet(**kwargs),
            'unit_url_formset': UnitUrlFormSet(**kwargs),
            'unit_editor_formset': UnitEditorFormSet(**kwargs),
            'rel_unit_heading_formset': RelUnitHeadingFormSet(
                prefix='rel_unit_heading', **kwargs
            ),
            'rel_unit_source_formset': RelUnitSourceFormSet(
                prefix='rel_unit_source', **kwargs
            ),
            'rel_unit_anagraphic_formset': RelUnitAnagraphicFormSet(
                prefix='rel_unit_anagraphic', **kwargs
            ),
        }

    @staticmethod
    def save_all(unit, formsets_dict):
        """Salva tutti i formset delle estensioni."""
        formsets = [formsets_dict[name] for name in UnitExtensionsHandler.EXTENSION_FORMSETS]
        save_formset_group(formsets, instance=unit, link_field='unit')


# =============================================================================
# Handler: Estremi Cronologici (Event)
# =============================================================================

class EventHandler:
    """Gestisce il formset degli eventi (estremi cronologici): vedi forms/event.py."""

    @staticmethod
    def build_formset(post_data=None, instance=None):
        return event_formset('unit', instance, post_data)

    @staticmethod
    def save_all(unit, formset):
        save_events(formset, unit)


# =============================================================================
# Handler: schede speciali (SC2, fascicolo personale, edilizia)
# =============================================================================

class SpecialCardsHandler:
    """Dati singoli della scheda SC2 e righe ripetibili (vedi forms/rows.py)."""

    SC2 = {
        'sc2_textual_formset': Sc2TextualElementFormSet, 'sc2_visual_formset': Sc2VisualElementFormSet,
        'sc2_author_formset': Sc2AuthorFormSet, 'sc2_commission_formset': Sc2CommissionFormSet,
        'sc2_technique_formset': Sc2TechniqueFormSet, 'sc2_scale_formset': Sc2ScaleFormSet,
    }
    FSC = {
        'fsc_org_formset': FscOrganizationFormSet, 'fsc_nationality_formset': FscNationalityFormSet,
        'fsc_code_formset': FscCodeFormSet, 'fsc_open_formset': FscOpenFormSet,
        'fsc_close_formset': FscCloseFormSet,
    }
    FE = {
        'fe_id_formset': FeIdentificationFormSet, 'fe_context_formset': FeContextFormSet,
        'fe_opera_formset': FeOperaFormSet, 'fe_designer_formset': FeDesignerFormSet,
        'fe_cadastral_formset': FeCadastralFormSet, 'fe_land_formset': FeLandParcelFormSet,
        'fe_fract_land_formset': FeFractLandParcelFormSet, 'fe_fract_edil_formset': FeFractEdilParcelFormSet,
    }

    @staticmethod
    def build(post_data=None, instance=None):
        """Il form SC2 e i gruppi di righe, con i nomi usati nel template."""
        cls = SpecialCardsHandler
        sent = post_data if post_data and 'sgti' in post_data else None
        return {
            'sc2_form': Sc2Form(sent, instance=getattr(instance, 'sc2_card', None)),
            **{name: formset(post_data, instance=instance)
               for name, formset in {**cls.SC2, **cls.FSC, **cls.FE}.items()},
        }

    @staticmethod
    def is_valid(cards):
        return all([part.is_valid() for part in cards.values() if part.is_bound])

    @staticmethod
    def save_all(unit, cards, type_changed):
        """type_changed: il tipo di scheda speciale è stato modificato nella maschera."""
        for name, part in cards.items():
            if name != 'sc2_form':
                part.save_rows(unit)
        form = cards['sc2_form']
        if not form.is_bound:
            return
        card, filled = form.instance, any(form.cleaned_data.values())
        if type_changed and not unit.sc2_tsk and not filled and card.pk:
            card.delete()
        elif card.pk or unit.sc2_tsk or filled:
            if unit.sc2_tsk and (type_changed or not card.pk):
                card.card_type = unit.sc2_tsk
            card.unit = unit
            card.save()

    @staticmethod
    def describe(unit):
        """I gruppi con almeno una riga, per la scheda di dettaglio."""
        cls, kind = SpecialCardsHandler, sc2_type(unit)
        groups = {f'{key}_groups': [group for group in (describe(f, unit) for f in formsets.values()) if group]
                for key, formsets in (('sc2', cls.SC2), ('fsc', cls.FSC), ('fe', cls.FE))}
        return {'sc2_type': dict(SC2_TYPES).get(kind, kind), **groups}


# =============================================================================
# Handler: Scheda ICCD (2 form + 3 formset)
# =============================================================================

class ICCDHandler:
    """Gestisce la scheda ICCD (beni culturali).

    Ogni parte ha un prefisso suo (misa, mtct... esistono anche nella scheda SC2) e si
    salva solo se è nella richiesta: una maschera senza la scheda ICCD non la svuota.
    """
    AUTHOR_FIELDS = ('name', 'autm', 'role', 'biography')

    @staticmethod
    def build_forms(post_data=None, iccd_instance=None, iccd_tech_instance=None):
        return (IccdDescriptionForm(ICCDHandler._sent(post_data, 'iccd-denomination'),
                                    instance=iccd_instance, prefix='iccd'),
                IccdTechSpecForm(ICCDHandler._sent(post_data, 'iccd_tech-mtcm'),
                                 instance=iccd_tech_instance, prefix='iccd_tech'))

    @staticmethod
    def build_formsets(post_data=None, iccd_instance=None, unit_instance=None):
        def data(prefix):
            return ICCDHandler._sent(post_data, f'{prefix}-TOTAL_FORMS')

        authors = iccd_instance.authors.all() if iccd_instance else []
        return {
            'iccd_subject_formset': IccdSubjectFormSet(
                data('iccd_subjects'), instance=iccd_instance, prefix='iccd_subjects'),
            'iccd_damage_formset': IccdDamageFormSet(
                data('iccd_damages'), instance=unit_instance, prefix='iccd_damages'),
            'iccd_author_formset': IccdAuthorFormSet(
                data('iccd_authors'), prefix='iccd_authors',
                initial=[{f: getattr(a, f) for f in ICCDHandler.AUTHOR_FIELDS} for a in authors]),
        }

    @staticmethod
    def _sent(post_data, key):
        return post_data if post_data and key in post_data else None

    @staticmethod
    def is_valid(iccd_form, iccd_tech_form, iccd_formsets):
        parts = [iccd_form, iccd_tech_form, *iccd_formsets.values()]
        return all([part.is_valid() for part in parts if part.is_bound])

    @staticmethod
    def save_all(unit, iccd_form, iccd_tech_form, iccd_formsets):
        """Salva le parti inviate; una scheda nuova nasce solo se c'è qualcosa di scritto."""
        subjects, authors = iccd_formsets['iccd_subject_formset'], iccd_formsets['iccd_author_formset']
        description = getattr(unit, 'iccd_card', None)
        if description or any(p.is_bound and p.has_changed() for p in (iccd_form, subjects, authors)):
            if iccd_form.is_bound:
                description = iccd_form.save(commit=False)
            elif description is None:
                description = IccdDescription()
            description.unit = unit
            description.save()
            if subjects.is_bound:
                subjects.instance = description
                subjects.save()
            if authors.is_bound and authors.has_changed():
                ICCDHandler._save_authors(description, authors)

        if iccd_tech_form.is_bound and (iccd_tech_form.instance.pk or iccd_tech_form.has_changed()):
            tech = iccd_tech_form.save(commit=False)
            tech.unit = unit
            tech.save()

        damages = iccd_formsets['iccd_damage_formset']
        if damages.is_bound:
            damages.instance = unit
            damages.save()

    @staticmethod
    def _save_authors(description, formset):
        chosen = []
        for row in formset.cleaned_data:
            values = {f: row.get(f) or None for f in ICCDHandler.AUTHOR_FIELDS}
            if row.get('DELETE') or not any(values.values()):
                continue
            values['name'] = values['name'] or ''
            # non si modifica l'autore esistente: potrebbe essere di altre schede
            chosen.append(IccdAuthor.objects.filter(**values).first() or IccdAuthor.objects.create(**values))
        description.authors.set(chosen)


# =============================================================================
# Builder del context per il template
# =============================================================================

def get_vocabulary_terms():
    """Recupera i termini dai vocabolari usati nel form unità."""
    return {
        'unit_damages_code': Term.objects.filter(vocabulary__name='unit_damages.code').order_by('position'),
        'units_medium': Term.objects.filter(vocabulary__name='units.medium').order_by('position'),
    }


def get_editing_type_terms():
    """Recupera i termini per il tipo di compilazione."""
    return Term.objects.filter(vocabulary__name='editors.editing_type').order_by('position')


def build_unit_context(unit, unit_form, extensions, event_formset, cards,
                       iccd_form, iccd_tech_form, iccd_formsets):
    """Costruisce il context di unit_form.html; i dizionari sono quelli degli handler."""
    return {
        'unit_form': unit_form,
        'form': unit_form,
        'terms': get_vocabulary_terms(),
        'editing_type_terms': get_editing_type_terms(),
        'unit': unit,
        'event_formset': event_formset,
        'iccd_form': iccd_form,
        'iccd_tech_form': iccd_tech_form,
        **extensions, **cards, **iccd_formsets,
    }
