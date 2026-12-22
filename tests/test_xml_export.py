"""Test: export ICAR-IMPORT, CAT-SAN e METS-SAN (convalida con gli schemi ufficiali e contenuto)."""
import datetime
import functools
import io
import os
import re
import zipfile

from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.db import models as dj
from django.urls import reverse
from lxml import etree

from tests import test, section, client

SCHEMAS = os.path.join(os.path.dirname(__file__), 'schemas')
FILES = {'cpf.xsd': 'eac.xsd', 'icar-import.xsd': 'icar.xsd', 'cat-import.xsd': 'catimport.xsd'}
XS = '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="%s">%s</xs:schema>'
# schemi citati da ICAR-IMPORT per parti che l'export non usa
STUBS = {
    'mets.xsd': XS % ('http://www.loc.gov/METS/', '<xs:element name="mets"/>'),
    'METSRights.xsd': XS % ('http://cosimo.stanford.edu/sdr/metsrights/', ''),
    'mix20.xsd': XS % ('http://www.loc.gov/mix/v20', ''),
    'simpledc20021212.xsd': XS % ('http://purl.org/dc/elements/1.1/', ''),
}
E3 = '{http://ead3.archivists.org/schema/}'
EAC = '{urn:isbn:1-931666-33-4}'
SC = '{http://www.san.beniculturali.it/scons2}'
IC = '{http://www.san.beniculturali.it/icar-import}'
MARK = 'zq{:05d}x'


class LocalSchemas(etree.Resolver):
    def resolve(self, url, public_id, context):
        name = url.rsplit('/', 1)[-1]
        if 'loc.gov' in url and name == 'xlink.xsd':
            name = 'xlink-loc.xsd'  # EAC-CPF usa la versione della Library of Congress
        if name in STUBS:
            return self.resolve_string(STUBS[name], context)
        path = os.path.join(SCHEMAS, FILES.get(name, name))
        assert os.path.exists(path), f'schema mancante: {url}'
        return self.resolve_filename(path, context)


@functools.lru_cache(None)
def load_schema(name):
    parser = etree.XMLParser(no_network=True)
    parser.resolvers.add(LocalSchemas())
    return etree.XMLSchema(etree.parse(os.path.join(SCHEMAS, name), parser))


def validate(name, root):
    schema = load_schema(name)
    # si convalida il file com'è stato scritto, non l'albero in memoria
    if not schema.validate(etree.fromstring(etree.tostring(root))):
        errors = list(dict.fromkeys(f'{e.line}: {e.message}' for e in schema.error_log))
        raise AssertionError(f'{name}: {len(errors)} errori\n' + '\n'.join(errors[:12]))


def export(fmt, **kwargs):
    from archimista_python.archive.aef_exporter import AEFExporter
    z = zipfile.ZipFile(io.BytesIO(AEFExporter(**kwargs).run_xml_export(fmt)))
    assert z.testzip() is None
    return z, {n: etree.fromstring(z.read(n)) for n in z.namelist() if n.endswith('.xml')}


class Filler:
    """Riempie ogni campo di testo o numero di una scheda con un valore riconoscibile."""
    SKIP = {'id', 'db_source', 'ancestry', 'ancestry_depth', 'position', 'sequence_number',
            'units_count', 'trashed_ancestor_id', 'created_by', 'updated_by', 'access_token', 'order_date', 'object_id'}

    def __init__(self):
        self.count, self.expected = 0, {}

    def make(self, model, ignore=(), **given):
        values = dict(given)
        for field in model._meta.concrete_fields:
            if field.name in values or field.name in self.SKIP or field.is_relation \
                    or field.name.startswith('legacy_'):
                continue
            self.count += 1
            if isinstance(field, dj.IntegerField):
                value = 700000 + self.count
                shown = str(value)
            elif isinstance(field, (dj.CharField, dj.TextField)) and not isinstance(field, dj.FileField):
                value = shown = MARK.format(self.count)
            else:
                continue
            values[field.name] = value
            if field.name not in ignore:
                self.expected[shown] = f'{model.__name__}.{field.name}'
        return model.objects.create(**values)


def full_archive(f):
    from archimista_python.archive import models as m
    dates = dict(start_date_from=datetime.date(1850, 1, 1), start_date_to=datetime.date(1850, 12, 31),
                 end_date_from=datetime.date(1899, 3, 5), end_date_to=datetime.date(1899, 3, 5))
    # validità e formato sono codici interni della maschera, già espressi dalla data mostrata
    codes = ('event_type', 'start_date_spec', 'end_date_spec', 'start_date_valid', 'end_date_valid',
             'start_date_format', 'end_date_format')

    def event(obj, preferred=True):
        f.make(m.Event, ignore=codes, preferred=preferred, object_id=obj.pk,
               content_type=ContentType.objects.get_for_model(type(obj)), legacy_display_date=None,
               **dates)

    def digital(obj):
        dobj = m.DigitalObject(title='Scansione & co', description='riproduzione', position=1,
                               asset_content_type='image/jpeg', object_id=obj.pk,
                               content_type=ContentType.objects.get_for_model(type(obj)))
        dobj.asset.save('foto prova.JPG', ContentFile(b'contenuto-' + str(obj.pk).encode()))
        return dobj

    top = f.make(m.Fond, name='Fondo completo', fond_type='fondo', length=12.5, published=True)
    child = m.Fond.objects.create(name='Serie A', fond_type='serie', parent=top, sequence_number=1)
    title = m.Fond.objects.create(name='Titolo I', fond_type='titolo', parent=child, sequence_number=1)
    m.Fond.objects.create(name='Nel cestino', parent=top, trashed=True)

    custodian = f.make(m.Custodian, legal_status='PU',
                       custodian_type=m.CustodianType.objects.create(custodian_type='Stato'))
    creators = {kind: f.make(m.Creator, creator_type=kind, legal_status='PU') for kind in 'CPF'}
    corporate = creators['C']
    corporate.creator_corporate_type = m.CreatorCorporateType.objects.create(corporate_type='Ente sanitario')
    corporate.save()
    source = f.make(m.Source, source_type_code=1, source_subtype_code=None, year=1987)
    aid = m.Source.objects.create(title='Inventario', short_title='Inv.', source_type_code=2,
                                  finding_aid_published=True, year=1990)
    heading = f.make(m.Heading, heading_type='Persona')
    form = f.make(m.DocumentForm, ignore=('identifier', 'identifier_source', 'status'))
    institution = f.make(m.Institution, ignore=('status',))
    person = f.make(m.Anagraphic, start_date=datetime.date(1801, 2, 3))

    f.make(m.DocumentFormEditor, document_form=form)
    m.RelProjectFond.objects.create(fond=top, project=m.Project.objects.create(name='Riordino'))
    for obj in (top, corporate, custodian):
        f.make(m.BiogHist, object_id=obj.pk, content_type=ContentType.objects.get_for_model(type(obj)))
    m.RelCustodianFond.objects.create(custodian=custodian, fond=top)
    for creator in creators.values():
        m.RelCreatorFond.objects.create(creator=creator, fond=top)
        event(creator)
        f.make(m.CreatorName, creator=creator, preferred=True, first_name=None, last_name=None,
               creator_type=None, qualifier='AU')
        f.make(m.CreatorName, creator=creator, preferred=False, first_name=None, last_name=None,
               creator_type=None, qualifier='PA' if creator is corporate else 'OT')
    f.make(m.RelCreatorCreator, creator=corporate, related_creator=creators['P'])
    m.RelCreatorInstitution.objects.create(creator=corporate, institution=institution)
    for rel, obj in ((m.RelCreatorSource, {'creator': corporate}), (m.RelFondSource, {'fond': top}),
                     (m.RelCustodianSource, {'custodian': custodian})):
        rel.objects.create(source=source, **obj)
    m.RelFondSource.objects.create(fond=child, source=aid)
    m.RelFondHeading.objects.create(fond=top, heading=heading)
    m.RelFondDocumentForm.objects.create(fond=top, document_form=form)
    f.make(m.CustodianName, custodian=custodian, preferred=True, qualifier='AU', note=None)
    f.make(m.CustodianName, custodian=custodian, preferred=False, qualifier='PA', note='codice lingua: fra')
    f.make(m.CustodianBuilding, custodian=custodian, city='Lucca (LU)', postcode='55100', country='Italia',
           custodian_building_type='sede di consultazione')
    f.make(m.CustodianContact, custodian=custodian, contact='archivio@example.org', contact_type='email')
    for obj in (top, custodian):
        event(obj)
    event(top, preferred=False)

    unit = f.make(m.Unit, title='Unità <1> & "prova"', fond=top, root_fond=top, sequence_number=1, given_title=True,
                  unit_type='unità documentaria', sc2_tsk='F', file_type=None, tsk=None,
                  medium='carta', published=True)
    event(unit)
    m.RelUnitHeading.objects.create(unit=unit, heading=heading)
    m.RelUnitSource.objects.create(unit=unit, source=source)
    m.RelUnitAnagraphic.objects.create(unit=unit, anagraphic=person)
    f.make(m.Sc2, unit=unit, ignore=('card_type',))

    card = f.make(m.IccdDescription, unit=unit)
    card.authors.add(f.make(m.IccdAuthor))
    f.make(m.IccdSubject, iccd_description=card)
    author = f.make(m.Sc2Author, unit=unit)
    f.make(m.Sc2AttributionReason, sc2_author=author)
    f.make(m.Sc2CommissionName, sc2_commission=f.make(m.Sc2Commission, unit=unit))
    f.make(m.FeOpera, unit=unit, status='approved', is_present=True)
    f.make(m.FeContext, unit=unit, license_date=datetime.date(1951, 4, 6))
    for name in ('FondName FondIdentifier FondLang FondOwner FondUrl FondEditor '
                 'UnitIdentifier UnitOtherReferenceNumber UnitLang UnitDamage UnitUrl UnitEditor '
                 'CreatorLegalStatus CreatorUrl CreatorIdentifier CreatorActivity CreatorEditor '
                 'CustodianIdentifier CustodianOwner CustodianUrl CustodianEditor SourceUrl '
                 'Sc2TextualElement Sc2VisualElement Sc2Technique Sc2Scale FeIdentification '
                 'FeDesigner FeCadastral FeLandParcel FeFractLandParcel FeFractEdilParcel '
                 'IccdDamage IccdTechSpec FscCode FscOrganization FscNationality FscOpen FscClose '
                 'InstitutionEditor AnagIdentifier').split():
        model = getattr(m, name)
        owner = next(k for k in model._meta.concrete_fields if k.is_relation)
        ignore = ('preferred', 'qualifier', 'patronymic', 'nickname') if name == 'FondName' else ()
        f.make(model, ignore=ignore, **{owner.name: {
            'fond': top, 'unit': unit, 'creator': corporate, 'custodian': custodian, 'source': source,
            'institution': institution, 'anagraphic': person}[owner.name]})

    sub_unit = m.Unit.objects.create(fond=top, root_fond=top, parent=unit, title='Sottounità',
                                     sequence_number=2, unit_type='fascicolo o altra unità complessa')
    leaf = m.Unit.objects.create(fond=top, root_fond=top, parent=sub_unit, title='Sotto-sottounità',
                                 sequence_number=3)
    second = m.Unit.objects.create(fond=title, root_fond=top, title='Unità della serie', sequence_number=1,
                                   unit_type='registro o altra unità rilegata')
    objects = [digital(o) for o in (top, unit, corporate, custodian, source)]
    return dict(top=top, child=child, title=title, unit=unit, sub=sub_unit, leaf=leaf, second=second,
                custodian=custodian, creator=corporate, source=source, aid=aid, objects=objects)


def run():
    section("16c. Export XML (ICAR-IMPORT, CAT-SAN, METS-SAN)")
    from archimista_python.archive import models as m
    from archimista_python.archive.textile import blocks, plain

    filler = Filler()
    data = full_archive(filler)
    top, unit = data['top'], data['unit']
    state = {}

    def icar(fond=None):
        key = (fond or top).pk
        if key not in state:
            state[key] = export('ead', fond_id=key)
        return state[key][0], state[key][1]['icar-import.xml']

    def _test_textile():
        assert plain('*a* e _b_, "sito":http://x.it.\n* voce') == 'a e b, sito (http://x.it).\nvoce'
        assert plain('3*4*5 nome_del_file') == '3*4*5 nome_del_file'
        kinds = [b[0] for b in blocks('uno\ndue\n\ntre\n* a\n* b\n# c')]
        assert kinds == ['p', 'p', 'unordered', 'ordered'], kinds
        assert plain(None) == '' and blocks('') == []
    test("Textile: paragrafi, elenchi, grassetto, corsivo, collegamenti", _test_textile)

    def _test_icar_valid():
        _, root = icar()
        validate('icar.xsd', root)
    test("ICAR: file valido per lo schema ufficiale", _test_icar_valid)

    def _test_icar_all_fields():
        z, root = icar()
        text = ' '.join(root.itertext()) + ' ' + ' '.join(v for e in root.iter() for v in e.attrib.values())
        lost = [name for mark, name in filler.expected.items() if mark not in text]
        assert not lost, f'campi persi: {lost}'
    test("ICAR: nessun campo compilato va perso", _test_icar_all_fields)

    def _test_all_tables():
        # una nuova tabella collegata alle schede deve comparire qui sopra, quindi nell'export
        used = {name.split('.')[0] for name in filler.expected.values()}
        for model in (m.Fond, m.Unit, m.Creator, m.Custodian, m.Source, m.Institution, m.Anagraphic,
                      m.DocumentForm, m.IccdDescription, m.Sc2Author, m.Sc2Commission):
            for field in model._meta.get_fields():
                name = field.related_model.__name__ if field.auto_created and not field.concrete else ''
                assert not name or name.startswith('Rel') or name in used | {'Fond', 'Unit'}, \
                    f'{model.__name__}: {name} non esportata'
    test("ICAR: tutte le tabelle collegate sono esportate", _test_all_tables)

    def _test_icar_tree():
        _, root = icar()
        archdesc = root.find(f'.//{E3}archdesc')
        assert archdesc.get('level') == 'fonds'
        found = [(e.get('level'), e.get('otherlevel'),
                  e.findtext(f'{E3}did/{E3}unittitle')) for e in archdesc.iter(f'{E3}c')]
        assert found == [
            ('file', 'fotografia', 'Unità <1> & "prova"'),
            ('file', None, 'Sottounità'),
            ('file', 'nonIndicata', 'Sotto-sottounità'),
            ('series', None, 'Serie A'),
            ('otherlevel', 'titolo', 'Titolo I'),
            ('file', 'registro', 'Unità della serie'),
        ], found
        numbers = [e.text for e in archdesc.iter(f'{E3}unitid') if e.get('localtype') == 'numeroOrdinamento']
        assert numbers == ['1', '1.1', '1.1.1', '2'], numbers
        ids = [e.text for e in root.iter(f'{IC}id')]
        assert ids[0] == f'CA-{top.pk:08d}' and len(ids) == len(set(ids))
        assert [i[:2] for i in ids] == ['CA', 'SC', 'SP', 'SP', 'SP', 'PI', 'SA', 'SR', 'SR'], ids
    test("ICAR: sottoalbero, unità annidate, numerazione, cestino escluso", _test_icar_tree)

    def _test_icar_part():
        _, root = icar(data['title'])
        validate('icar.xsd', root)
        names = [e.text for e in root.iter(f'{E3}unittitle') if e.get('localtype') == 'denominazione']
        assert names == ['Fondo completo', 'Serie A', 'Titolo I', 'Unità della serie'], names
        assert root.find(f'.//{SC}scons') is not None, 'manca il conservatore del complesso radice'
        number = [e.text for e in root.iter(f'{E3}unitid') if e.get('localtype') == 'numeroOrdinamento']
        assert number == ['2'], number
    test("ICAR: parte di un fondo con i livelli superiori e il conservatore", _test_icar_part)

    def _test_icar_text():
        long_text = 'parola ' * 3000 + 'FINE'
        fond = m.Fond.objects.create(name='Testi', fond_type='fondo', history=long_text)
        m.Unit.objects.create(
            fond=fond, title='T\x0bitolo', sequence_number=1, content=
            'Prima *grassa* e _corsiva_ riga\r\nseconda "sito":https://a.it/?x=1&y=2\n\n* uno\n* due\x00')
        _, files = export('ead', fond_id=fond.pk)
        root = files['icar-import.xml']
        validate('icar.xsd', root)
        assert root.findtext(f'.//{E3}custodhist/{E3}p') == long_text
        content = root.find(f'.//{E3}scopecontent')
        shown = re.sub(r'>\s+<', '><', etree.tostring(content, encoding='unicode').strip())
        shown = shown.replace(' xmlns="http://ead3.archivists.org/schema/"', '')
        shown = re.sub(r' xmlns:[\w-]+="[^"]*"', '', shown)
        assert shown == (
            '<scopecontent><p>Prima <emph render="bold">grassa</emph> e <emph render="italic">corsiva</emph>'
            ' riga<lb/>seconda <ref href="https://a.it/?x=1&amp;y=2">sito</ref></p>'
            '<list listtype="unordered"><item>uno</item><item>due</item></list></scopecontent>'), shown
        assert 'Titolo' in [e.text for e in root.iter(f'{E3}unittitle')]
    test("ICAR: testi lunghi interi, Textile, caratteri non ammessi", _test_icar_text)

    def _test_icar_dates():
        _, root = icar()
        span = root.find(f'.//{E3}archdesc/{E3}did//{E3}daterange')
        first, last = span
        assert dict(first.attrib) == {'notbefore': '1850-01-01', 'notafter': '1850-12-31'}
        assert dict(last.attrib) == {'standarddate': '1899-03-05'}
        from archimista_python.archive.aef_exporter.xml_common import full_date, san_range
        year = m.Event(start_date_from=datetime.date(1850, 1, 1), start_date_to=datetime.date(1850, 12, 31),
                       start_date_display='1850-01-01', end_date_from=datetime.date(1851, 2, 1),
                       end_date_to=datetime.date(1851, 2, 28), end_date_display='1851-02-01')
        assert full_date(year) == '1850 - 1851-02', full_date(year)
        assert san_range(year) == '18500101/18510228'
    test("ICAR: date certe e periodi", _test_icar_dates)

    def _test_icar_files():
        z, root = icar()
        paths = [d.get('href') for d in root.iter(f'{E3}dao')]
        assert len(paths) == 2 and all(p.endswith('/original.jpg') for p in paths), paths
        names = [n for n in z.namelist() if not n.endswith('.xml')]
        assert len(names) == len(data['objects']) and set(paths) <= set(names), names
        assert z.read(paths[1]) == f'contenuto-{unit.pk}'.encode()
    test("ICAR: oggetti digitali nello zip, con lo stesso percorso del file XML", _test_icar_files)

    def _test_empty():
        fond = m.Fond.objects.create(name='Vuoto')
        creator = m.Creator.objects.create(creator_type='P')
        custodian = m.Custodian.objects.create()
        m.CustodianBuilding.objects.create(custodian=custodian)
        m.Event.objects.create(content_object=fond, preferred=True)
        m.RelCreatorFond.objects.create(creator=creator, fond=fond)
        m.RelCustodianFond.objects.create(custodian=custodian, fond=fond)
        source = m.Source.objects.create()
        m.RelFondSource.objects.create(fond=fond, source=source)
        m.FeOpera.objects.create(unit=m.Unit.objects.create(fond=fond))
        validate('icar.xsd', export('ead', fond_id=fond.pk)[1]['icar-import.xml'])
        assert export('san', fond_id=fond.pk)[1]
    test("ICAR e SAN: schede vuote", _test_empty)

    def _test_san():
        z, files = export('san', fond_id=top.pk)
        assert sorted(files) == ['complessi.xml', 'oggetti_digitali_mets.xml', 'soggetti_conservatori.xml',
                                 'soggetti_produttori.xml', 'strumenti_di_ricerca.xml'], sorted(files)
        for name, root in files.items():
            validate('envelope-san.xsd' if 'mets' in name else 'catimport.xsd', root)
        ids = lambda name: [e.text for e in files[name].iter('{http://san.mibac.it/cat-import}id')]
        assert ids('complessi.xml') == [f'CA-{data[k].pk}' for k in ('top', 'child', 'title')]
        assert ids('strumenti_di_ricerca.xml') == [f"SR-{data['aid'].pk}"]
        assert len(ids('soggetti_produttori.xml')) == 3
        href = files['oggetti_digitali_mets.xml'].find('.//{http://san.mibac.it/mets-san/}FLocat').get(
            '{http://www.w3.org/1999/xlink}href').replace('%20', ' ')
        assert href in z.namelist(), (href, z.namelist())
    test("SAN: CAT-SAN e METS-SAN validi per gli schemi ufficiali", _test_san)

    def _test_single():
        for kind, name, obj in (('creator', 'soggetti_produttori.xml', data['creator']),
                                ('custodian', 'soggetti_conservatori.xml', data['custodian']),
                                ('source', 'strumenti_di_ricerca.xml', data['aid'])):
            args = {f'{kind}_id': obj.pk}
            _, files = export('san', mode='not-full', include_digital_objects=False, **args)
            assert list(files) == [name], (kind, list(files))
            _, files = export('san', **args)
            assert 'complessi.xml' in files, (kind, list(files))
    test("SAN: solo la scheda, oppure con le entità collegate", _test_single)

    def _test_page():
        resp = client.post(reverse('archive:export_aef'), {
            'export_type': 'fond', 'fond_id': top.pk, 'inc_ead': 'on'})
        assert resp['Content-Type'] == 'application/zip'
        names = zipfile.ZipFile(io.BytesIO(resp.content)).namelist()
        assert 'icar-import.xml' in names, names
    test("Pagina di esportazione: ICAR-IMPORT", _test_page)

    def _test_many_units():
        import time
        fond = m.Fond.objects.create(name='Grande', fond_type='fondo')
        m.Unit.objects.bulk_create([m.Unit(fond=fond, title=f'Unità {i}', sequence_number=i,
                                           content='testo') for i in range(1, 6001)])
        start = time.time()
        _, files = export('ead', fond_id=fond.pk)
        assert sum(1 for _ in files['icar-import.xml'].iter(f'{E3}c')) == 6000
        assert time.time() - start < 60
    test("ICAR: seimila unità", _test_many_units)
