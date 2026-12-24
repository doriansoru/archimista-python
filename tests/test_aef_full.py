"""Test: AEF con un archivio completo — andata e ritorno campo per campo, scambio con Archimista Ruby."""
import io
import json
import os
import tempfile
import zipfile

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.db import models as dj
from PIL import Image

from tests import test, section

# campi assegnati dall'applicazione o validi solo nell'archivio di partenza
IGNORED = {'sequence_number', 'id', 'group', 'db_source', 'created_at', 'updated_at', 'created_by', 'updated_by', 'access_token',
           'asset', 'object_id', 'ancestry', 'trashed_ancestor_id', 'attachable_id', 'attachable_type'}
# tabelle di riferimento o condivise: l'import riusa le righe che trova
SHARED = {'Group', 'UserProfile', 'Import', 'Export', 'Editor', 'IccdAuthor', 'CustodianType', 'CreatorCorporateType'}
# tipi di record di Archimista Ruby (Export#tables e relazioni): con altri rifiuta tutto il file
RUBY_ONLY_KNOWS = set('''
fond fond_event fond_identifier fond_lang fond_name fond_owner fond_url fond_editor
unit unit_event unit_identifier unit_damage unit_lang unit_other_reference_number unit_url unit_editor
iccd_author iccd_description iccd_tech_spec iccd_damage iccd_subject
sc2 sc2_textual_element sc2_visual_element sc2_author sc2_attribution_reason sc2_commission
sc2_commission_name sc2_technique sc2_scale
fsc_organization fsc_nationality fsc_code fsc_open fsc_close
fe_identification fe_context fe_opera fe_designer fe_cadastral fe_land_parcel fe_fract_land_parcel fe_fract_edil_parcel
creator creator_event creator_identifier creator_legal_status creator_name creator_url creator_activity creator_editor
custodian custodian_building custodian_contact custodian_identifier custodian_name custodian_owner custodian_url
custodian_editor project project_manager project_stakeholder project_url source source_url
institution institution_editor heading editor document_form document_form_editor digital_object
rel_creator_creator rel_creator_fond rel_creator_institution rel_creator_source rel_custodian_fond
rel_custodian_source rel_fond_document_form rel_fond_heading rel_fond_source rel_project_fond
rel_unit_heading rel_unit_source'''.split())


def models():
    return [m for m in apps.get_app_config('archive').get_models() if m.__name__ not in SHARED]


def label(obj):
    if obj is None:
        return None
    for field in obj._meta.concrete_fields:
        if isinstance(field, (dj.CharField, dj.TextField)) and not isinstance(field, dj.FileField) \
                and field.name not in IGNORED and getattr(obj, field.name):
            return f'{type(obj).__name__}:{getattr(obj, field.name)}'
    return type(obj).__name__


def last_ids():
    return {m: m.objects.aggregate(x=dj.Max('pk'))['x'] or 0 for m in models()}


def rows_after(start):
    found = {}
    for model in models():
        rows = []
        for obj in model.objects.filter(pk__gt=start[model]):
            row = {}
            for field in model._meta.concrete_fields:
                if field.name not in IGNORED and not field.name.startswith('legacy_'):
                    value = getattr(obj, field.name)
                    row[field.name] = label(value) if field.is_relation else None if value is None else str(value)
            for name in ('content_object', 'attachable'):
                if hasattr(obj, name):
                    row[name] = label(getattr(obj, name))
            for field in model._meta.many_to_many:
                row[field.name] = str(sorted(label(x) for x in getattr(obj, field.name).all()))
            if getattr(obj, 'asset', None):
                row['file'] = str(obj.asset.read())
            rows.append(json.dumps(row, sort_keys=True))
        found[model.__name__] = sorted(rows)
    return found


def spread_ids():
    """Id diversi per ogni tabella: un legame ricostruito con l'id sbagliato non può riuscire per caso."""
    with connection.cursor() as cursor:
        for number, model in enumerate(models(), 1):
            table = model._meta.db_table
            cursor.execute('UPDATE sqlite_sequence SET seq = seq + %s WHERE name = %s', [1000 * number, table])
            if not cursor.rowcount:
                cursor.execute('INSERT INTO sqlite_sequence (name, seq) VALUES (%s, %s)', [table, 1000 * number])


def import_bytes(content):
    from archimista_python.archive.import_utils import AEFImporter
    with tempfile.NamedTemporaryFile(suffix='.aef') as tmp:
        tmp.write(content)
        tmp.flush()
        AEFImporter(tmp.name).run()


def make_aef(records, files=None):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr('data.json', '\r\n'.join(json.dumps(r) for r in records))
        for name, content in (files or {}).items():
            z.writestr(name, content)
    return out.getvalue()


def picture():
    out = io.BytesIO()
    Image.new('RGB', (300, 200), (90, 30, 10)).save(out, 'JPEG')
    return out.getvalue()


def run():
    section("20b. AEF: archivio completo e scambio con Archimista Ruby")
    from archimista_python.archive import models as m
    from archimista_python.archive.aef_exporter import AEFExporter
    from archimista_python.archive.aef_exporter.compat import EXTRA_FILE
    from archimista_python.archive.models import Custodian

    def _old_owner():
        """Il vecchio campo 'owner' del conservatore diventa un ente titolare visibile; quello di esempio sparisce."""
        for owner, expected in (('Ministero dei Beni Culturali', ['Provincia']), ('Comune', ['Comune', 'Provincia']),
                                ('Provincia', ['Provincia']), (None, ['Provincia'])):
            import_bytes(make_aef([
                {'fond': {'name': 'Fondo', 'legacy_id': 1}},
                {'custodian': {'owner': owner, 'legacy_id': 1}},
                {'custodian_owner': {'custodian_id': 1, 'owner': 'Provincia', 'legacy_id': 1}}]))
            found = Custodian.objects.latest('pk')
            assert sorted(found.custodian_owners.values_list('owner', flat=True)) == expected, owner
            found.delete()
    test("AEF: ente titolare del vecchio campo nascosto", _old_owner)

    def _old_status():
        """La condizione giuridica nella colonna del produttore diventa una riga, senza doppioni."""
        from archimista_python.archive.models import Creator
        for status, rows, expected in (
                ('Pubblico', [], [('PU', None)]), ('EC', [('EC', 'nota')], [('EC', 'nota')]),
                (None, [('PR', None)], [('PR', None)]), ('PU', [('PR', None)], [('PR', None), ('PU', None)])):
            import_bytes(make_aef([
                {'creator': {'creator_type': 'C', 'legal_status': status, 'legacy_id': 1}},
                *({'creator_legal_status': {'creator_id': 1, 'legal_status': s, 'note': n, 'legacy_id': i}}
                  for i, (s, n) in enumerate(rows, 1))]))
            found = Creator.objects.latest('pk')
            assert sorted(found.creator_legal_statuses.values_list('legal_status', 'note')) == expected, status
            found.delete()
    test("AEF: condizione giuridica del vecchio campo nascosto", _old_status)
    from tests.test_xml_export import Filler, full_archive, export

    spread_ids()
    start = last_ids()
    filler = Filler()
    data = full_archive(filler)
    project = m.Project.objects.get(rel_project_fonds__fond=data['top'])
    for model in (m.ProjectUrl, m.ProjectManager, m.ProjectStakeholder):
        filler.make(model, project=project)
    m.CreatorName.objects.filter(creator__rel_creator_fonds__fond=data['top'], creator__creator_type='P',
                                 preferred=True).update(first_name='Mario', last_name='Rossi')
    original = rows_after(start)
    aef = AEFExporter(fond_id=data['top'].pk).run()
    package = zipfile.ZipFile(io.BytesIO(aef))
    lines = package.read('data.json').decode().splitlines()
    records = [json.loads(line) for line in lines]

    def _test_round_trip():
        before = last_ids()
        import_bytes(aef)
        copy = rows_after(before)
        lost = [f'{name}: {len(rows)} righe, {len(copy[name])} dopo; es. {set(rows) ^ set(copy[name])}'[:600]
                for name, rows in original.items() if rows != copy[name]]
        assert not lost, '\n'.join(lost)
    test("AEF: andata e ritorno senza perdere un campo", _test_round_trip)

    def _test_ruby_types():
        unknown = {next(iter(r)) for r in records} - RUBY_ONLY_KNOWS
        assert not unknown, f'Ruby rifiuterebbe il file per: {unknown}'
        assert 'public' in EXTRA_FILE and 'digital_objects' not in EXTRA_FILE
        extra = {next(iter(json.loads(line))) for line in package.read(EXTRA_FILE).decode().splitlines()}
        assert extra == {'biog_hist', 'custodian_event', 'anagraphic', 'anag_identifier',
                         'rel_unit_anagraphic'}, extra
    test("AEF: solo tipi noti a Ruby in data.json, gli altri a parte", _test_ruby_types)

    def _test_ruby_conventions():
        def rows(kind):
            return [r[kind] for r in records if kind in r]
        assert {r['qualifier'] for r in rows('creator_name') if r['preferred']} == {'A'}
        assert {r['qualifier'] for r in rows('custodian_name') if r['preferred']} == {'OT'}
        assert not any('": ' in line.split('"zq')[0] for line in lines), 'Ruby cerca "chiave":"valore" senza spazi'
        assert rows('creator')[0]['creator_corporate_type_id'] == 8  # ente sanitario
        assert rows('custodian')[0]['custodian_type_id'] == 1  # stato
        assert rows('iccd_author')[0]['autn'] == rows('iccd_author')[0]['name']
        assert {r['attachable_type'] for r in rows('digital_object')} == \
            {'Fond', 'Unit', 'Creator', 'Custodian', 'Source'}
        files = [n for n in package.namelist() if 'digital_objects' in n]
        assert len(files) == 5 and all(n.endswith('/original.JPG') for n in files), files
    test("AEF: qualifiche, tipi di ente e file come li cerca Ruby", _test_ruby_conventions)

    def _test_from_ruby():
        image = picture()
        import_bytes(make_aef([
            {'fond': {'name': 'Da Ruby', 'legacy_id': '5', 'legacy_parent_id': None}},
            {'unit': {'title': 'Unità Ruby', 'legacy_id': '5', 'legacy_parent_fond_id': '5',
                      'legacy_root_fond_id': '5', 'legacy_parent_unit_id': None}},
            {'iccd_author': {'unit_id': 5, 'autn': 'Autore Ruby', 'autk': 'pittore', 'autm': 'firma', 'legacy_id': '5'}},
            {'iccd_description': {'unit_id': 5, 'ogtd': 'dipinto', 'ldcm': 'Raccolta', 'legacy_id': '5'}},
            {'iccd_subject': {'unit_id': 5, 'sgti': 'paesaggio', 'legacy_id': '5'}},
            {'fsc_open': {'unit_id': 5, 'open': None, 'legacy_id': '5'}},
            {'custodian': {'custodian_type_id': 8, 'legacy_id': '5'}},
            {'creator': {'creator_type': 'C', 'creator_corporate_type_id': 9, 'legacy_id': '5'}},
            {'creator_event': {'creator_id': 5, 'preferred': True, 'start_date_display': '1901', 'legacy_id': '5'}},
            {'digital_object': {'attachable_type': 'Creator', 'attachable_id': 5, 'access_token': 'tokenruby1',
                                'asset_file_name': 'ritratto.jpg', 'asset_content_type': 'image/jpeg',
                                'legacy_id': '5'}},
        ], {'public/digital_objects/tokenruby1/original.jpg': image}))
        unit = m.Unit.objects.get(title='Unità Ruby')
        assert unit.iccd_card.denomination == 'dipinto'
        assert unit.iccd_card.ldcm == 'Raccolta'
        assert [(a.name, a.role, a.autm) for a in unit.iccd_card.authors.all()] == [('Autore Ruby', 'pittore', 'firma')]
        assert [s.subject for s in unit.iccd_card.iccd_subjects.all()] == ['paesaggio']
        assert unit.fsc_opens.count() == 1
        assert m.Custodian.objects.last().custodian_type.custodian_type.lower() == 'ente sanitario'
        creator = m.Creator.objects.last()
        assert creator.creator_corporate_type.corporate_type == 'ente di istruzione e ricerca'
        assert m.Event.objects.last().content_object == creator
        attached = m.DigitalObject.objects.last()
        assert attached.attachable == creator and attached.asset.read() == image
    test("AEF di Ruby: ICCD, eventi, tipi di ente, allegati, campi vuoti", _test_from_ruby)

    def _test_old_python():
        source_type = ContentType.objects.get_for_model(m.Source).pk
        import_bytes(make_aef([
            {'source': {'title': 'Fonte 0.56', 'legacy_id': 3}},
            {'digital_object': {'content_type_id': source_type, 'object_id': 3, 'access_token': 'tokenvecchio1',
                                'asset_file_name': 'nota.jpg', 'legacy_id': 3}},
        ], {'public/digital_objects/tokenvecchio1/nota.jpg': picture()}))
        attached = m.DigitalObject.objects.last()
        assert attached.attachable == m.Source.objects.get(title='Fonte 0.56')
        assert os.path.basename(attached.asset.name) == 'nota.jpg'
    test("AEF della 0.56: allegati alla scheda giusta", _test_old_python)

    def _test_single_entities():
        custodian = m.Custodian.objects.create(history='Senza complessi')
        out = zipfile.ZipFile(io.BytesIO(AEFExporter(custodian_id=custodian.pk).run()))
        assert 'Senza complessi' in out.read('data.json').decode()
        out = zipfile.ZipFile(io.BytesIO(AEFExporter(source_id=data['source'].pk).run()))
        kinds = [next(iter(json.loads(line))) for line in out.read('data.json').decode().splitlines()]
        titles = [json.loads(line)['source']['title'] for line in out.read('data.json').decode().splitlines()
                  if line.startswith('{"source":')]
        assert len(titles) == len(set(titles)) and 'digital_object' in kinds, (titles, kinds)
        out = zipfile.ZipFile(io.BytesIO(AEFExporter(unit_ids=[data['unit'].pk], mode='single').run()))
        text = out.read('data.json').decode()
        assert '{"digital_object":' in text and '{"unit_event":' in text
    test("AEF di schede singole: nessuna mancante o doppia, con allegati ed eventi", _test_single_entities)

    def _test_icar_person():
        _, files = export('ead', fond_id=data['top'].pk)
        parts = {(e.get('localType'), e.text) for e in files['icar-import.xml'].iter() if str(e.tag).endswith('}part')}
        assert {('cognome', 'Rossi'), ('nome', 'Mario')} <= parts
    test("ICAR: nome e cognome delle persone (obbligatori per Archimista 4)", _test_icar_person)
