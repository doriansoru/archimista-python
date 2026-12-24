"""Dati di esempio, solo in un archivio vuoto. Usano le voci dei vocabolari, come farebbe la maschera."""

from datetime import date

from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from archimista_python.archive import models as m
from archimista_python.archive.demo_guard import require_empty
from archimista_python.archive.vocabularies import seed_source_types, seed_types


def _term(vocabulary, value):
    return m.Term.objects.get(vocabulary__name=vocabulary, term_value=value)


@transaction.atomic
def insert():
    require_empty()
    seed_types(m.CustodianType, m.CreatorCorporateType)
    seed_source_types(m.SourceType)
    group, _ = m.Group.objects.get_or_create(name='Archivio Storico Comunale', defaults={'short_name': 'ASC'})

    creator = m.Creator.objects.create(
        creator_type='C', group=group,
        creator_corporate_type=m.CreatorCorporateType.objects.get(corporate_type__iexact='ente pubblico territoriale'),
        abstract='Comune storico fondato nel XII secolo.',
        history='Il Comune è un ente territoriale con autonomia statutaria.')
    m.CreatorName.objects.create(creator=creator, name='Comune di esempio', qualifier='A', preferred=True)
    m.CreatorLegalStatus.objects.create(creator=creator, legal_status='PU')

    custodian = m.Custodian.objects.create(
        custodian_type=m.CustodianType.objects.get(custodian_type__iexact='ente pubblico territoriale'),
        legal_status='PU', group=group)
    m.CustodianName.objects.create(custodian=custodian, name='Archivio storico comunale', qualifier='AU', preferred=True)

    fond = m.Fond.objects.create(
        name='Fondo Deliberazioni Comunali', fond_type='fondo', fond_type_term=_term('fonds.fond_type', 'fondo'),
        abstract='Raccolta delle deliberazioni storiche dal 1800 al 1950.',
        history='Versato nel 1960 dal Comune.', group=group, position=1)
    m.RelCreatorFond.objects.create(creator=creator, fond=fond)
    m.RelCustodianFond.objects.create(custodian=custodian, fond=fond)
    m.Event.objects.create(
        content_object=fond, preferred=True,
        start_date_format='Y', start_date_spec='idem', start_date_valid='C', start_date_display='1800',
        start_date_from=date(1800, 1, 1), start_date_to=date(1800, 12, 31),
        end_date_format='Y', end_date_spec='idem', end_date_valid='C', end_date_display='1950',
        end_date_from=date(1950, 1, 1), end_date_to=date(1950, 12, 31))

    m.Heading.objects.create(name='Giuseppe Garibaldi', heading_type='Persona', dates='1807-1882', group=group)
    place = m.Heading.objects.create(name='Torino', heading_type='Toponimo', group=group)
    m.RelFondHeading.objects.create(fond=fond, heading=place)

    general = m.Classification.objects.create(name='Affari Generali', code='1', group=group)
    register = m.Classification.objects.create(name='Protocollo', code='1.1', parent=general, group=group)

    kind = 'fascicolo o altra unità complessa'
    minutes = m.Unit.objects.create(
        fond=fond, title='Delibere della Giunta 1850', unit_type=kind, unit_type_term=_term('units.unit_type', kind),
        reference_number='Busta 1, Fasc. 1', position=1, classification=register,
        content="Verbali delle sedute della giunta comunale dell'anno 1850.")
    m.DigitalObject.objects.create(
        content_type=ContentType.objects.get_for_model(minutes), object_id=minutes.pk,
        title='Scansione verbale 12 Marzo 1850', asset_file_name='verbale_1850_03_12.pdf',
        asset_content_type='application/pdf', asset_file_size=1024500, group=group)

    # le schede speciali sono per le unità documentarie
    kind = 'unità documentaria'
    plan = m.Unit.objects.create(
        fond=fond, title='Pianta del piano terra del municipio', unit_type=kind,
        unit_type_term=_term('units.unit_type', kind), sc2_tsk='DT', medium='carta',
        reference_number='Busta 1, Fasc. 2', position=2)
    m.Sc2.objects.create(unit=plan, card_type='DT', sgti='Pianta del piano terra', mtce='mano libera', sdtt='pianta')
    m.Sc2Technique.objects.create(unit=plan, mtct='inchiostro di china')
    m.Sc2Scale.objects.create(unit=plan, sca='1:100')
