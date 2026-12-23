"""
Export unit extensions for AEF: events, identifiers, SC2/ICCD/FSC/FE cards.
"""

from .attached import export_events
from .constants import EXTENSION_EXCLUDE
from .serializers import model_to_dict, write_record
from archimista_python.archive.models import (
    Sc2, Sc2TextualElement, Sc2VisualElement, Sc2Author, Sc2AttributionReason,
    Sc2Commission, Sc2CommissionName, Sc2Technique, Sc2Scale,
    IccdDescription, IccdSubject, IccdDamage, IccdTechSpec,
    FscCode, FscOrganization, FscNationality, FscOpen, FscClose,
    FeIdentification, FeContext, FeOpera, FeDesigner, FeCadastral,
    FeLandParcel, FeFractLandParcel, FeFractEdilParcel,
    UnitIdentifier, UnitOtherReferenceNumber, UnitLang, UnitDamage,
    UnitUrl, UnitEditor,
    IccdAuthor, Unit,
)


def export_unit_extensions(data_file, unit_ids):
    """Export all unit-related extension tables."""
    export_events(data_file, Unit, unit_ids)

    # Standard unit extensions
    for model_class, fk_field in [
        (UnitIdentifier, 'unit_id'), (UnitOtherReferenceNumber, 'unit_id'),
        (UnitLang, 'unit_id'), (UnitDamage, 'unit_id'),
        (UnitUrl, 'unit_id'), (UnitEditor, 'unit_id'),
    ]:
        for obj in model_class.objects.filter(unit_id__in=unit_ids):
            fields = model_to_dict(obj, EXTENSION_EXCLUDE)
            fields['legacy_id'] = obj.unit_id
            write_record(data_file, model_class, fields)

    # SC2 cards
    for sc2 in Sc2.objects.filter(unit_id__in=unit_ids):
        fields = model_to_dict(sc2, EXTENSION_EXCLUDE)
        fields['legacy_id'] = sc2.unit_id
        fields['obj_type'] = fields.get('card_type', 'SC2')
        write_record(data_file, Sc2, fields)

    for obj in Sc2TextualElement.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in Sc2VisualElement.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)

    # Come Ruby (export.rb, export_units_related_entities): sc2_authors e
    # sc2_commissions portano legacy_current_id = proprio id, e i figli di
    # secondo livello hanno legacy_id = id del padre. L'import Ruby
    # (update_sc2_second_level_relations) li ricollega con questa coppia.
    # 'unit_id' resta nei figli: l'import Python lo usa per ricollegarli.
    for obj in Sc2Author.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj, legacy_current_id=obj.id)
        for reason in obj.sc2_attribution_reasons.all():
            rfields = model_to_dict(reason, EXTENSION_EXCLUDE)
            rfields['unit_id'] = obj.unit_id
            rfields['legacy_id'] = obj.id
            write_record(data_file, Sc2AttributionReason, rfields)

    for obj in Sc2Commission.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj, legacy_current_id=obj.id)
        for cname in obj.sc2_commission_names.all():
            cfields = model_to_dict(cname, EXTENSION_EXCLUDE)
            cfields['unit_id'] = obj.unit_id
            cfields['legacy_id'] = obj.id
            write_record(data_file, Sc2CommissionName, cfields)

    for obj in Sc2Technique.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in Sc2Scale.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)

    # ICCD — IccdSubject/IccdDamage/IccdTechSpec link via IccdDescription (OneToOne to Unit)
    # IccdDescription has unit_id, so we filter through it
    iccd_descs = IccdDescription.objects.filter(unit_id__in=unit_ids)
    iccd_desc_ids = list(iccd_descs.values_list('id', flat=True))

    for desc in iccd_descs:
        fields = model_to_dict(desc, EXTENSION_EXCLUDE)
        fields['legacy_id'] = desc.unit_id
        # Map unit OneToOne → unit_id for import compatibility
        if 'unit_id' not in fields and hasattr(desc, 'unit_id'):
            fields['unit_id'] = desc.unit_id
        write_record(data_file, IccdDescription, fields)
        # in Ruby l'autore è un record dell'unità, qui è condiviso fra le schede
        for author in desc.authors.all():
            fields = model_to_dict(author, EXTENSION_EXCLUDE)
            fields['unit_id'] = fields['legacy_id'] = desc.unit_id
            write_record(data_file, IccdAuthor, fields, override_name='iccd_author')

    for obj in IccdSubject.objects.filter(iccd_description_id__in=iccd_desc_ids):
        fields = model_to_dict(obj, EXTENSION_EXCLUDE)
        fields['unit_id'] = fields['legacy_id'] = obj.iccd_description.unit_id
        del fields['iccd_description_id']
        write_record(data_file, IccdSubject, fields)

    # IccdDamage links to Unit directly
    for obj in IccdDamage.objects.filter(unit_id__in=unit_ids):
        fields = model_to_dict(obj, EXTENSION_EXCLUDE)
        fields['legacy_id'] = obj.unit_id
        write_record(data_file, IccdDamage, fields)

    # IccdTechSpec links via OneToOne to Unit
    for obj in IccdTechSpec.objects.filter(unit_id__in=unit_ids):
        fields = model_to_dict(obj, EXTENSION_EXCLUDE)
        fields['legacy_id'] = obj.unit_id
        if 'unit_id' not in fields and hasattr(obj, 'unit_id'):
            fields['unit_id'] = obj.unit_id
        write_record(data_file, IccdTechSpec, fields)

    # FSC
    for obj in FscCode.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FscOrganization.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FscNationality.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FscOpen.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FscClose.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)

    # FE
    for obj in FeIdentification.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeContext.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeOpera.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeDesigner.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeCadastral.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeLandParcel.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeFractLandParcel.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)
    for obj in FeFractEdilParcel.objects.filter(unit_id__in=unit_ids):
        _ext_record(data_file, obj)


def _ext_record(data_file, obj, legacy_current_id=None):
    """Write a unit extension record (sc2_*, fsc_*, fe_*).

    Come Ruby, legacy_id = id dell'unita' madre: l'import Ruby ricollega il
    record all'unita' importata confrontando legacy_id con units.legacy_id.
    """
    fields = model_to_dict(obj, EXTENSION_EXCLUDE)
    fields['legacy_id'] = obj.unit_id
    if legacy_current_id is not None:
        fields['legacy_current_id'] = legacy_current_id
    write_record(data_file, type(obj), fields)
