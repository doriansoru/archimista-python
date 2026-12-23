"""Test: import di ICAR-IMPORT, EAD3, EAC-CPF e SCONS2."""
import collections
import io
import os
import re
import zipfile

from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from lxml import etree

from tests import test, section, client
from tests.test_aef_full import picture
from tests.test_import_undo import snapshot
from tests.test_xml_export import Filler, full_archive

# Campi che l'export unisce ad altri: tornano, ma nel campo in cui l'export li ha scritti.
# Le date del conservatore, che SCONS2 non prevede, sono righe della sua storia.
MERGED = {
    'Custodian.owner': 'CustodianOwner.owner', 'Sc2.sca': 'Sc2Scale.sca',
    'CustodianBuilding.state': 'CustodianBuilding.description',
    **{f'BiogHist.{f}': 'BiogHist.body' for f in ('abstract', 'note')}}
# Schede già presenti che si riusano invece di duplicarle
REUSED = ('Heading.', 'IccdAuthor.')

# Come lo scrive un programma che segue lo standard e non conosce Archimista (dati inventati)
FOREIGN = '''<?xml version="1.0" encoding="UTF-8"?>
<ead xmlns="http://ead3.archivists.org/schema/"><control><recordid>X1</recordid>
<filedesc><titlestmt><titleproper>Posta di prova</titleproper></titlestmt></filedesc>
<maintenancestatus value="new"/><maintenanceagency><agencyname>Ente inventato</agencyname></maintenanceagency>
<maintenancehistory><maintenanceevent><eventtype value="created"/><eventdatetime>2025-01-01</eventdatetime>
<agenttype value="machine"/><agent>programma</agent></maintenanceevent></maintenancehistory></control>
<archdesc level="collection"><did><unittitle>Posta di prova</unittitle>
<unitdate unitdatetype="inclusive" normal="2019-02-03/2020-12-31">2019-02-03/2020-12-31</unitdate>
<physdescstructured coverage="whole" physdescstructuredtype="materialtype"><quantity>2</quantity><unittype>documenti digitali</unittype></physdescstructured></did>
<dsc><c level="fonds" id="a"><did><unitid>FD1</unitid><unittitle>Comune di Prova</unittitle></did>
<scopecontent><p>Primo &amp; <emph render="bold">secondo</emph>.</p><p>Altro.</p></scopecontent>
<c level="series"><did><unitid>S1</unitid><unittitle>Serie prova</unittitle></did>
<c level="subseries"><did><unitid>SS1</unitid><unittitle>Sottoserie prova</unittitle></did>
<c level="file"><did><unitid>F1</unitid><unittitle>Fascicolo prova</unittitle></did>
<c level="item"><did><unitid localtype="uuid">0-1-2</unitid><unitid localtype="protocollo">0007/2020</unitid>
<unittitle>Messaggio prova</unittitle><unitdate normal="2020-05-06">2020-05-06</unitdate>
<origination label="Mittente"><name><part>Tizio Inventato</part></name></origination>
<dao daotype="borndigital" href="posta/uno.eml" linktitle="uno.eml" identifier="i1"><descriptivenote><p>SHA-256: abc</p></descriptivenote></dao></did>
<odd><list listtype="deflist"><defitem><label>Destinatario</label><item>Caia Inventata</item></defitem>
<defitem><label>Tag</label><item>prova</item></defitem></list></odd>
<c level="item"><did><unittitle>Allegato prova</unittitle></did></c></c></c></c></c></c></dsc></archdesc></ead>'''


def run():
    section("16g. Import XML (ICAR-IMPORT, EAD3, EAC-CPF, SCONS2)")
    from archimista_python.archive import models as m
    from archimista_python.archive.aef_exporter import AEFExporter
    from archimista_python.archive.xml_reader import bounds, event_values

    def post(content, name='archivio.xml'):
        if isinstance(content, str):
            content = content.encode()
        return client.post(reverse('archive:import_aef'), {
            'aef_file': SimpleUploadedFile(name, content)}, follow=True).content.decode().replace('&#x27;', "'")

    def send(content, name='archivio.xml'):
        page = post(content, name)
        assert 'Importazione completata' in page, page[page.find('Errore'):][:300]
        return m.Import.objects.latest('pk'), page

    def refused(content, *texts, name='archivio.xml'):
        before = snapshot()
        page = post(content, name)
        assert 'Importazione completata' not in page
        for text in texts:
            assert text in page, (text, page[page.find('Errore'):][:300])
        assert snapshot() == before, 'un import rifiutato ha lasciato dati'

    def icar(top):
        return AEFExporter(fond_id=top.pk, include_digital_objects=True).run_xml_export('ead')

    def zipped(files):
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as package:
            for name, content in files.items():
                package.writestr(name, content)
        return out.getvalue()

    def xml_of(content):
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            return package.read('icar-import.xml')

    def _full():
        for code, name, parent in ((1, 'bibliografia', None), (2, 'strumento di corredo', None),
                                   (3, 'fonte archivistica', None), (1001, 'libro', 1)):
            m.SourceType.objects.get_or_create(code=code, defaults={'source_type': name, 'parent_code': parent})
        filler = Filler()
        content = icar(full_archive(filler)['top'])
        models = [x for x in apps.get_app_config('archive').get_models() if x.__name__ not in ('Import', 'Term')]
        old = {x: set(x._base_manager.values_list('pk', flat=True)) for x in models}
        before = snapshot()
        log, _ = send(content, 'archivio.zip')
        assert log.kind == 'ICAR-IMPORT' and not log.unmapped, log.unmapped
        found = collections.defaultdict(set)
        for model in models:
            for row in model._base_manager.exclude(pk__in=old[model]):
                for field in model._meta.concrete_fields:
                    for mark in re.findall(r'zq\d+x|\b\d{6}\b', str(getattr(row, field.attname))):
                        found[mark].add(f'{model.__name__}.{field.name}')
        wrong = {name: found[mark] for mark, name in filler.expected.items()
                 if not name.startswith(REUSED) and MERGED.get(name, name) not in found[mark]
                 and not (name.startswith(('BiogHist.', 'Event.')) and found[mark] & {'Creator.history', 'Custodian.history'})}
        assert not wrong, wrong
        new = {x.__name__: x._base_manager.exclude(pk__in=old[x]) for x in models}
        assert not new['Heading'].exists() and not new['IccdAuthor'].exists()
        for name in ('RelUnitHeading', 'RelFondHeading', 'RelUnitAnagraphic', 'RelUnitSource', 'RelFondSource'):
            assert new[name].count() == len(old[getattr(m, name)]), name
        kinds = [set(rows.values_list('title', 'source_type_code')) for rows in (
            m.Source.objects.filter(pk__in=old[m.Source]), new['Source'])]
        assert kinds[0] == kinds[1], kinds
        for pk in old[m.DigitalObject]:
            row = m.DigitalObject.objects.get(pk=pk)
            assert new['DigitalObject'].filter(title=row.title).exists()
        assert all(os.path.isfile(o.asset.path) and o.asset_file_size for o in new['DigitalObject'])
        assert new['Fond'].filter(created_by=None).count() == 0

        # riesportato, dice le stesse cose (a parte i codici e l'ora dell'export)
        def texts(data):
            root = etree.fromstring(data)
            for box in root.iter('{*}maintenanceevent', '{*}maintenanceEvent', 'evento'):
                box.clear()
            return collections.Counter(
                re.sub(r'\b(CA|UA|SP|SC|SR|PI|SA)-\d+|\b20\d\d-\d\d-\d\dT[\d:]+', r'\1', ' '.join(root.itertext())).split())
        again = icar(m.Fond.objects.get(pk=log.object_id))
        first, second = texts(xml_of(content)), texts(xml_of(again))
        assert first == second, (first - second, second - first)

        page = client.post(reverse('archive:import_undo', args=[log.pk]), follow=True).content.decode()
        assert 'annullato' in page
        after = snapshot()
        assert after == before, {k: after[0][k] ^ v for k, v in before[0].items() if after[0][k] != v}
    test("ICAR: esportato, importato e riesportato, ogni campo al suo posto; annullamento", _full)

    def _foreign():
        log, page = send(FOREIGN)
        assert log.kind == 'EAD'
        top = m.Fond.objects.get(name='Posta di prova')
        assert log.importable == top and top.fond_type == 'collezione' and top.extent == '2 documenti digitali'
        event = m.Event.objects.get(object_id=top.pk, content_type__model='fond')
        assert (str(event.start_date_from), str(event.end_date_to), event.start_date_display) \
            == ('2019-02-03', '2020-12-31', '2019 febbraio 3'), event.start_date_display
        fond = m.Fond.objects.get(name='Comune di Prova')
        assert fond.description == 'Primo & *secondo*.\n\nAltro.' and fond.parent == top
        assert m.FondIdentifier.objects.get(fond=fond).identifier == 'FD1'
        file, item, part = (m.Unit.objects.get(title=t) for t in (
            'Fascicolo prova', 'Messaggio prova', 'Allegato prova'))
        assert file.fond.name == 'Sottoserie prova' and file.fond.parent.name == 'Serie prova'
        assert file.root_fond == item.root_fond == top and file.reference_number == 'F1'
        assert item.parent == file and part.parent == item and item.unit_type == 'unità documentaria'
        assert item.note == 'Mittente: Tizio Inventato\nDestinatario: Caia Inventata\nTag: prova', item.note
        assert m.UnitIdentifier.objects.get(unit=item).identifier_source == 'uuid'
        number = m.UnitOtherReferenceNumber.objects.get(unit=item)
        assert (number.other_reference_number, number.qualifier) == ('0007/2020', 'protocollo')
        assert not m.DigitalObject.objects.filter(object_id=item.pk, content_type__model='unit').exists()
        # il file che manca è nell'elenco, con la sua scheda
        rows = [row for group in log.unmapped for row in group['rows']]
        assert any(r[0] == 'Messaggio prova' and 'posta/uno.eml' in r[1] and 'abc' in r[1] for r in rows), rows
        assert 'Dati non importati' in page and 'posta/uno.eml' in page
        assert not any('Tizio' in r[1] or 'Ente inventato' in r[1] for r in rows), rows
    test("EAD3 di un altro programma: livelli, date, note, dati rimasti fuori", _foreign)

    def _attachment():
        log, _ = send(zipped({'ead.xml': FOREIGN, 'posta/uno.eml': b'ciao'}), 'posta.zip')
        obj = m.DigitalObject.objects.latest('pk')
        assert obj.title == 'uno.eml' and obj.asset_file_size == 4 and open(obj.asset.path, 'rb').read() == b'ciao'
        assert not any('uno.eml' in r[1] for g in log.unmapped for r in g['rows'])
        client.post(reverse('archive:import_undo', args=[log.pk]))
        assert not os.path.exists(obj.asset.path)
    test("EAD3 con gli allegati nello zip", _attachment)

    def _single():
        filler = Filler()
        root = etree.fromstring(xml_of(icar(full_archive(filler)['top'])))
        kinds = collections.Counter()
        for body in root.iter('{*}recordBody'):
            record = etree.tostring(body[0])
            log, _ = send(record)
            kinds[log.kind] += 1
        assert set(kinds) == {'EAD', 'EAC-CPF', 'SCONS2'}, kinds
    test("Schede singole prese da un ICAR-IMPORT", _single)

    def _lost():
        extra = FOREIGN.replace('</scopecontent>', '</scopecontent><appraisal><p>Scarto del 1990</p></appraisal>')
        log, _ = send(extra.replace('Comune di Prova', 'L' * 3000))
        rows = {g['label']: g['rows'] for g in log.unmapped}
        assert any('Scarto del 1990' in r[1] for v in rows.values() for r in v), rows
    test("Un elemento non previsto finisce fra i dati non importati", _lost)

    def _custodian():
        custodian = m.Custodian.objects.create(
            history='Storia uno\n\nStoria due', holdings='Fondi uno\n\nFondi due', contact_person='Persona inventata')
        m.CustodianName.objects.create(custodian=custodian, name='Istituto a paragrafi', preferred=True, qualifier='AU')
        fond = m.Fond.objects.create(name='Fondo con conservatore')
        m.RelCustodianFond.objects.create(custodian=custodian, fond=fond)
        log, _ = send(icar(fond), 'c.zip')
        new = m.Custodian.objects.get(pk=log.records['custodian'][0])
        for field in ('history', 'holdings', 'contact_person'):
            assert getattr(new, field) == getattr(custodian, field), (field, getattr(new, field))
        assert m.RelCustodianFond.objects.filter(custodian=new, fond_id=log.object_id).count() == 1
    test("SCONS2: campi di più paragrafi", _custodian)

    def _dates():
        for text, expected in (('1850', ('Y', '1850-01-01', '1850-12-31', '1850')),
                               ('1850-03', ('YM', '1850-03-01', '1850-03-31', '1850 marzo')),
                               ('1850-03-09', ('YMD', '1850-03-09', '1850-03-09', '1850 marzo 9'))):
            row = event_values((*bounds(text), text))
            assert tuple(str(row[f'start_date_{k}']) for k in ('format', 'from', 'to', 'display')) == expected, row
        row = event_values((*bounds('1801', '1900'), 'sec. XIX'), (*bounds('1880'), 'post 1880'))
        assert row['start_date_format'] == 'C' and row['end_date_spec'] == 'post', row
        assert bounds('1850-02-31') == (None, None) and bounds('boh') == (None, None)
        row = event_values((*bounds('2999'), '2999'))
        assert row['start_date_display'] == '2999'
    test("Date: anno, mese, giorno, secolo, incerte e sbagliate", _dates)

    def _bad():
        refused('<ead><control>', 'non è leggibile')
        refused('<html><body/></html>', 'Tracciato non riconosciuto')
        refused('<ead><control/></ead>', 'non contiene una descrizione')
        refused(zipped({'a.xml': FOREIGN, 'b.xml': FOREIGN}), 'un solo file XML', name='a.zip')
        refused('non sono un archivio', name='a.xml')
        secret = '<!DOCTYPE ead [<!ENTITY x SYSTEM "file:///etc/hostname">]>'
        refused(FOREIGN.replace('<ead ', secret + '<ead ').replace('Altro.', '&x;'), 'entità')
        bomb = '<!DOCTYPE ead [<!ENTITY a "' + 'x' * 1000 + '"><!ENTITY b "' + '&a;' * 1000 + '">]>'
        refused(FOREIGN.replace('<ead ', bomb + '<ead ').replace('Altro.', '&b;' * 100))
        # un nome di file che esce dalla cartella: il file resta comunque in media/digital_objects
        before = snapshot()[1]
        send(zipped({'e.xml': FOREIGN.replace('posta/uno.eml', '../../../fuori.jpg'),
                     '../../../fuori.jpg': picture()}), 'e.zip')
        new = snapshot()[1] - before
        assert new and all(re.search(r'/digital_objects/[0-9a-f]{16}/fuori\.jpg$|/thumbnails/', p) for p in new), new
    test("File sbagliati o pericolosi: messaggio chiaro e nessun dato salvato", _bad)

    def _many():
        import time
        units = ''.join(f'<c level="file"><did><unittitle>U{i}</unittitle><unitdate normal="19{i % 90 + 10}"/>'
                        '</did></c>' for i in range(3000))
        start = time.time()
        log, _ = send(f'<ead><archdesc level="fonds"><did><unittitle>Tante</unittitle></did><dsc>{units}</dsc>'
                      '</archdesc></ead>')
        assert len(log.records['unit']) == 3000 and time.time() - start < 30, time.time() - start
        assert m.Unit.objects.get(title='U2999').sequence_number == 3000
    test("Tremila unità", _many)
