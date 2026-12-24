"""Test: le maschere offrono le stesse scelte e le stesse relazioni di Archimista Ruby."""
import json
from pathlib import Path

from tests import test, section, client
from tests.test_resave import browser_data
from tests.test_xml_export import Filler, full_archive

SEEDS = Path(__file__).resolve().parents[2] / 'db' / 'seeds'


def seeds(name):
    return [json.loads(line) for line in (SEEDS / f'{name}.json').read_text().splitlines() if line.strip()]


def run():
    section("17k. Maschere come in Ruby")
    from archimista_python.archive import models as m, vocabularies as v
    from archimista_python.archive.languages import CHOICES
    data = full_archive(Filler())
    fond, child, unit, source = data['top'], data['child'], data['unit'], data['source']

    def save(path, obj, **changes):
        url = f'/{path}/{obj.pk}/edit/'
        values = {**browser_data(url), **changes}
        resp = client.post(url, values)
        assert resp.status_code == 302, [str(x) for x in resp.wsgi_request._messages]

    def _vocabularies():
        """Ogni valore di Ruby c'è, nello stesso ordine; in più solo quelli dichiarati."""
        extra = {'units.file_type': ['fascicolo di edilizia']}
        ruby = {i: x['name'] for i, x in enumerate(seeds('vocabularies'), 1)}
        terms = seeds('terms')
        for number, name in ruby.items():
            if name == 'project_credits.credit_type':  # non usato nelle maschere
                continue
            wanted = [t['term_value'] for t in sorted(
                (t for t in terms if t['vocabulary_id'] == number), key=lambda t: t['position'] or 0)]
            wanted += extra.get(name, [])
            assert sorted(value for value, _ in v.entries(name)) == sorted(wanted), name
            stored = list(m.Term.objects.filter(vocabulary__name=name).order_by('position').values_list('term_value', flat=True))
            assert stored == [value for value, _ in v.entries(name)], (name, stored)
        assert {code for code, _ in CHOICES} == {x['code'] for x in seeds('langs')}  # i nomi in Ruby sono in inglese
    if SEEDS.is_dir():
        test("Vocabolari e lingue uguali a quelli di Ruby", _vocabularies)

    def _migration():
        """I valori scritti dalle versioni precedenti diventano quelli di Ruby, senza staccare le schede."""
        from importlib import import_module
        from django.apps import apps
        vocabulary = m.Vocabulary.objects.get(name='fonds.fond_type')
        m.Term.objects.filter(vocabulary=vocabulary).delete()
        old, gone = (m.Term.objects.create(vocabulary=vocabulary, term_value=x, position=1) for x in ('Fondo', 'Collezione'))
        one = m.Fond.objects.create(name='a', fond_type='Fondo', fond_type_term=old)
        two = m.Fond.objects.create(name='b', fond_type_term=gone)
        name = m.CreatorName.objects.create(creator=m.Creator.objects.first(), name='x', qualifier='Pseudonimo')
        import_module('archimista_python.archive.migrations.0033_vocabolari_ruby').to_ruby(apps, None)
        for obj in (one, two, name):
            obj.refresh_from_db()
        assert (one.fond_type, one.fond_type_term.term_value, str(one.fond_type_term)) == ('fondo', 'fondo', 'Fondo')
        assert (two.fond_type, two.fond_type_term) == ('Collezione', None)
        assert name.qualifier == 'AL'
        name.delete()
    test("Migrazione dei vocabolari: valori convertiti, schede collegate", _migration)

    def _types():
        """Macrotipologie e tipologie di ente si scelgono già in un archivio nuovo; quella di esempio diventa 'stato'."""
        from importlib import import_module
        from django.apps import apps
        from archimista_python.archive.forms import CustodianForm
        demo = m.CustodianType.objects.create(custodian_type='Archivio di Stato')
        custodian = m.Custodian.objects.create(custodian_type=demo)
        migration = import_module('archimista_python.archive.migrations.0034_macrotipologie_enti_titolari')
        for _ in range(2):
            migration.types(apps, None)
        custodian.refresh_from_db()
        assert custodian.custodian_type.custodian_type == 'stato'
        for model, column, names in ((m.CustodianType, 'custodian_type', v.CUSTODIAN_TYPES),
                                     (m.CreatorCorporateType, 'corporate_type', v.CORPORATE_TYPES)):
            stored = [x.lower() for x in model.objects.values_list(column, flat=True)]
            assert all(stored.count(name) == 1 for name in names), stored
            if SEEDS.is_dir():
                assert names == [x[column] for x in seeds({'custodian_type': 'custodian_types',
                                                           'corporate_type': 'creator_corporate_types'}[column])]
        assert 'ente e associazione della chiesa cattolica' in str(CustodianForm()['custodian_type'])
        custodian.delete()
    test("Macrotipologie e tipologie di ente di Ruby", _types)

    def _other_lists():
        """Gli elenchi che non stanno in VOCABULARIES: fonti, legami, misure, suggerimenti SC2, ICCD e luoghi."""
        from archimista_python.archive.aef_exporter.compat import ASSOCIATION_TYPES
        from archimista_python.archive.forms.sc2 import SC2_TYPES
        assert v.SOURCE_TYPES == [(x['code'], x['source_type'], x['parent_code'], x['position']) for x in seeds('source_types')]
        assert ASSOCIATION_TYPES == [x['association_type'] for x in seeds('creator_association_types')]
        units = Path(__file__).resolve().parents[1] / 'archimista_python/static/units'
        lists = json.loads((units / 'terms.json').read_text())

        def grouped(kind):
            names = {i: x['name'] for i, x in enumerate(seeds(f'{kind}_vocabularies'), 1)}
            out = {}
            for term in sorted(seeds(f'{kind}_terms'), key=lambda t: t['position'] or 0):
                key = names[term[f'{kind}_vocabulary_id']], term.get('term_scope') or ''
                out.setdefault(key, []).append(term['term_value'].strip())
            return out
        sc2 = grouped('sc2')
        assert [code for code, _ in SC2_TYPES] == sc2.pop(('units.sc2_tsk', ''))
        sc2.pop(('fsc.field_type', ''))  # i gruppi di righe del fascicolo personale
        for (name, scope), values in sc2.items():
            found = lists['fsc_code' if name == 'fsc.code' else name.split('.')[1]][scope]
            assert found == values, (name, scope)
        iccd = {'iccd_descriptions.ogtd': 'denomination', 'iccd_descriptions.ogts': 'object_type',
                'iccd_tech_specs.mtx': 'mtx', 'iccd_tech_specs.mtc': 'mtc', 'iccd_authors.autm': 'autm',
                'iccd_authors.autk': 'role', 'iccd_damages.stcs': 'damage'}
        for (name, scope), values in grouped('iccd').items():
            if name == 'iccd_tech_specs.misu':
                assert values == v.MEASURE_UNITS, scope
            elif name != 'units.tsk':  # la maschera ICCD è una sola per tutti i tipi
                found = {x[0] if isinstance(x, list) else x for x in lists[f'iccd_{iccd[name]}']['']}
                assert set(values) <= found, (name, scope, set(values) - found)
        for file, column, stored in (
                ('iccd_terms_bdm_ogtds', 'ogtd', lists['iccd_denomination']['']),
                ('iccd_terms_bdm_mtcms', 'mtcm', lists['iccd_mtcm']['']),
                ('iccd_terms_bdm_mtcts', 'mtct', lists['iccd_mtct']['']),
                ('iccd_terms_oa_ogtds', 'ogtd', json.loads((units / 'oa_iccd_denomination.json').read_text())),
                ('iccd_terms_oa_mtcs', 'mtc', json.loads((units / 'oa_iccd_mtc.json').read_text()))):
            missing = {x[column].strip() for x in seeds(file)} - {x.strip() for x in stored}
            assert not missing, (file, list(missing)[:5])
    if SEEDS.is_dir():
        test("Fonti, legami, misure e suggerimenti uguali a Ruby", _other_lists)

    def _menus():
        """Archivio appena creato, senza script: i menu ci sono, nell'ordine e con i nomi di Ruby."""
        from lxml import html

        def options(url, name):
            page = html.fromstring(client.get(url).content.decode())
            return [(o.get('value'), o.text_content().strip()) for o in page.xpath(f'//select[@name="{name}"]/option')]
        assert [text for _, text in options('/sources/new/', 'source_type_code')] == [
            '---', 'Bibliografia', 'Strumento di corredo', 'Fonte archivistica', 'Fonte normativa']
        event = 'fond_events-0-'
        assert options('/fonds/new/', f'{event}start_century')[1] == ('21', 'sec. XXI')
        assert options('/fonds/new/', f'{event}start_date_from_month')[3] == ('3', 'marzo')
        assert [value for value, _ in options('/fonds/new/', f'{event}end_date_spec')] == ['ante', 'idem', 'circa']
        assert [value for value, _ in options('/creators/new/', 'creator_type')] == ['', 'C', 'P', 'F']
        assert [value for value, _ in options('/units/new/', 'iccd_tech-misu')] == ['', 'mm', 'cm', 'm', 'px']
    test("Menu di un archivio nuovo: fonti, date, produttori, misure", _menus)

    def _pages():
        """Elenchi: lo stato del progetto e la condizione giuridica si leggono per esteso."""
        project = m.Project.objects.create(name='Progetto con stato', status=2, start_year=1950)
        page = client.get('/projects/').content.decode()
        assert 'Concluso/consegnato' in page
        # un anno fuori elenco o mancante non diventa il primo della lista
        save('projects', project)
        project.refresh_from_db()
        assert (project.start_year, project.end_year, project.status) == (1950, None, 2)
        save('projects', project, start_year='1999', end_year='2001')
        project.refresh_from_db()
        assert (project.start_year, project.end_year) == (1999, 2001)
        project.delete()
        creator = m.Creator.objects.create(creator_type='C')
        m.CreatorLegalStatus.objects.create(creator=creator, legal_status='EC')
        assert 'Ecclesiastico' in client.get('/creators/').content.decode()
        creator.delete()
        heading = m.Heading.objects.create(name='Fiume', heading_type='Idronimo')
        assert 'Idronimo (fuori elenco)' in client.get(f'/headings/{heading.pk}/edit/').content.decode()
        save('headings', heading)
        heading.refresh_from_db()
        assert heading.heading_type == 'Idronimo'
        heading.delete()
    test("Stato dei progetti, condizione giuridica, voci fuori elenco", _pages)

    def _demo_migration():
        """0035: solo le schede di esempio cambiano voce; le tipologie di fonte già presenti restano."""
        from importlib import import_module
        from django.apps import apps
        migration = import_module('archimista_python.archive.migrations.0035_fonti_condizioni_dati_di_esempio')
        demo = m.Fond.objects.create(name='Fondo Deliberazioni Comunali', fond_type='Fondo')
        other = m.Fond.objects.create(name='Mio', fond_type='Fondo')
        minutes = m.Unit.objects.create(fond=demo, title='Delibere della Giunta 1850', unit_type='Fascicolo')
        place, mine = (m.Heading.objects.create(name=n, heading_type='Luogo') for n in ('Torino', 'Pisa'))
        kind = m.SourceType.objects.get(code=1)
        m.SourceType.objects.filter(pk=kind.pk).update(source_type='libri miei')
        for _ in range(2):
            migration.demo_values(apps, None)
            migration.source_types(apps, None)
        for obj in (demo, other, minutes, place, mine, kind):
            obj.refresh_from_db()
        assert (demo.fond_type, demo.fond_type_term.term_value) == ('fondo', 'fondo')
        assert minutes.unit_type == minutes.unit_type_term.term_value == 'fascicolo o altra unità complessa'
        assert (other.fond_type, place.heading_type, mine.heading_type) == ('Fondo', 'Toponimo', 'Luogo')
        assert kind.source_type == 'libri miei'
        m.SourceType.objects.filter(pk=kind.pk).update(source_type='bibliografia')
        for obj in (minutes, demo, other, place, mine):
            obj.delete()
    test("Migrazione dei dati di esempio e delle fonti", _demo_migration)

    def _language():
        save('fonds', fond, **{'fond_langs-0-code': 'lat'})
        assert fond.fond_langs.get().code == 'lat'
        assert 'Latino' in client.get(f'/fonds/{fond.pk}/').content.decode()
        # la variante terminologica di un file importato resta com'è, con il suo nome
        fond.fond_langs.update(code='deu')
        assert 'Tedesco (deu)' in client.get(f'/fonds/{fond.pk}/edit/').content.decode()
        save('fonds', fond)
        assert fond.fond_langs.get().code == 'deu'
    test("Lingua: scelta per nome, registrata come codice", _language)

    def _edit_rows():
        """Le righe già registrate si possono modificare e togliere."""
        for path, obj, rows in (
                ('fonds', fond, {'fond_names': 'name', 'fond_identifiers': 'identifier', 'fond_owners': 'owner',
                                 'fond_urls': 'url', 'fond_editors': 'name'}),
                ('units', unit, {'unit_identifiers': 'identifier', 'unit_urls': 'url', 'unit_damages': 'note',
                                 'unit_other_reference_numbers': 'other_reference_number', 'unit_editors': 'name'})):
            before = {group: getattr(obj, group).count() for group in rows}
            assert all(before.values()), before
            save(path, obj, **{f'{group}-0-{field}': 'https://nuovo.it' for group, field in rows.items()})
            for group, field in rows.items():
                values = list(getattr(obj, group).values_list(field, flat=True))
                assert 'https://nuovo.it' in values and len(values) == before[group], (group, values)
            save(path, obj, **{f'{group}-0-DELETE': 'on' for group in rows})
            for group in rows:
                assert getattr(obj, group).count() == before[group] - 1, group
    test("Righe registrate: modifica ed eliminazione", _edit_rows)

    def _errors():
        """Una riga incompleta si segnala: prima si perdeva senza avviso."""
        for path, obj, field, label in (('fonds', fond, 'fond_identifiers', 'Fonte dell&#x27;identificativo'),
                                        ('units', unit, 'unit_identifiers', 'Fonte dell&#x27;identificativo')):
            url = f'/{path}/{obj.pk}/edit/'
            values = browser_data(url)
            values[f'{field}-0-identifier'], values[f'{field}-0-identifier_source'] = 'solo il codice', ''
            page = client.post(url, values)
            text = page.content.decode()
            assert page.status_code == 200 and 'campo obbligatorio' in text and label in text, path
            assert 'solo il codice' in text
        assert not m.FondIdentifier.objects.filter(identifier='solo il codice').exists()
    test("Riga incompleta: avviso e niente di perso", _errors)

    def _fond_relations():
        creators = list(m.Creator.objects.all()[:2])
        project, custodian = m.Project.objects.first(), data['custodian']
        m.RelCreatorFond.objects.filter(fond=fond).delete()
        m.RelCustodianFond.objects.filter(fond=fond).delete()
        m.RelProjectFond.objects.filter(fond=fond).delete()
        save('fonds', fond, **{
            'rel_creator_fonds_fond-TOTAL_FORMS': '2',
            'rel_creator_fonds_fond-0-creator': creators[0].pk, 'rel_creator_fonds_fond-1-creator': creators[-1].pk,
            'rel_custodian_fonds_fond-0-custodian': custodian.pk, 'rel_project_fonds-0-project': project.pk})
        assert set(m.RelCreatorFond.objects.filter(fond=fond).values_list('creator', flat=True)) == {c.pk for c in creators}
        assert m.RelCustodianFond.objects.get(fond=fond).custodian == custodian
        assert m.RelProjectFond.objects.get(fond=fond).project == project
        page = client.get(f'/fonds/{fond.pk}/').content.decode()
        assert all(f'/{path}/{obj.pk}/"' in page for path, obj in (
            ('creators', creators[0]), ('custodians', custodian), ('projects', project)))
        page = client.get(f'/fonds/{fond.pk}/edit/').content.decode()
        assert 'Aggiungi soggetto conservatore' not in page  # uno solo, come in Ruby
        save('fonds', fond, **{'rel_custodian_fonds_fond-0-DELETE': 'on'})
        assert not m.RelCustodianFond.objects.filter(fond=fond).exists()
        # sotto il primo livello conservatore e progetti non si scelgono
        m.RelCustodianFond.objects.filter(fond=child).delete()
        m.RelProjectFond.objects.filter(fond=child).delete()
        page = client.get(f'/fonds/{child.pk}/edit/').content.decode()
        assert 'rel_creator_fonds_fond-0' in page
        assert 'rel_custodian_fonds_fond' not in page and 'rel_project_fonds' not in page
        # un complesso nuovo li ha, un sottolivello nuovo no
        assert 'rel_project_fonds-0' in client.get('/fonds/new/').content.decode()
        assert 'rel_project_fonds-0' not in client.get(f'/fonds/new/?parent_id={fond.pk}').content.decode()
    test("Complesso: produttori, conservatore e progetti", _fond_relations)

    def _source_relations():
        rows = m.RelFondSource.objects.filter(source=source)
        rows.delete()
        url = f'/sources/{source.pk}/edit/'
        page = client.post(url, {**browser_data(url), 'rel_fond_sources-0-pages': 'p. 1'})
        assert page.status_code == 200 and 'Complessi archivistici (riga 1)' in page.content.decode()
        assert not rows.exists()
        save('sources', source, **{'rel_fond_sources-0-fond': fond.pk, 'rel_fond_sources-0-pages': 'pp. 3-4'})
        assert (rows.get().fond, rows.get().pages) == (fond, 'pp. 3-4')
        save('sources', source, **{'rel_fond_sources-0-DELETE': 'on'})
        assert not rows.exists()
        url = '/sources/new/'
        created = client.post(url, {**browser_data(url), 'short_title': 'S1', 'title': 'Nuova', 'source_type_code': '1',
                                    'rel_creator_sources-0-creator': m.Creator.objects.first().pk})
        assert created.status_code == 302
        assert m.Source.objects.get(short_title='S1').rel_creator_sources.count() == 1
    test("Fonte: relazioni con le pagine", _source_relations)

    def _editor_names():
        m.Editor.objects.create(first_name='Ada', last_name='Bianchi')
        assert 'Ada Bianchi' in client.get('/editors/names/').json()
    test("Compilatori per i suggerimenti", _editor_names)

    def _labels():
        """Le schede mostrano le etichette, non i codici."""
        creator = m.Creator.objects.first()
        m.CreatorLegalStatus.objects.create(creator=creator, legal_status='EC')
        m.CreatorName.objects.create(creator=creator, name='Altro', qualifier='SN')
        page = client.get(f'/creators/{creator.pk}/').content.decode()
        assert 'Ecclesiastico' in page and '(Soprannome)' in page
        project = m.Project.objects.create(name='P', project_type='riordino', status=2)
        page = client.get(f'/projects/{project.pk}/').content.decode()
        assert 'Riordino e inventariazione' in page and 'Concluso/consegnato' in page
    test("Etichette nelle schede", _labels)

    def _no_repeats():
        """Stato di conservazione e tipo di descrizione compaiono una volta sola nelle schede."""
        fond = m.Fond.objects.create(name='F', preservation='buono', description_type='inventario sommario')
        unit = m.Unit.objects.create(fond=fond, title='U', preservation='buono', preservation_note='Nota di prova')
        page = client.get(f'/units/{unit.pk}/').content.decode()
        physical = page[page.index('id="detail-physical"'):page.index('id="detail-access"')]
        for text in ('Stato di conservazione:', 'Nota di prova'):
            assert page.count(text) == 1 and text in physical, text
        page = client.get(f'/fonds/{fond.pk}/').content.decode()
        assert page.count('Stato di conservazione:') == page.count('Tipo descrizione:') == 1
    test("Schede: nessuna voce ripetuta", _no_repeats)

    def _one_field():
        """Accesso, riproduzione e conservazione si scelgono solo dal menu; un testo importato resta."""
        fond = m.Fond.objects.create(name='F2', access_condition='su richiesta', preservation='buono')
        unit = m.Unit.objects.create(fond=fond, title='U2', access_condition='su richiesta', preservation='buono')
        for kind, record in (('fonds', fond), ('units', unit)):
            page = client.get(f'/{kind}/{record.pk}/edit/').content.decode()
            for name in ('access_condition', 'use_condition', 'preservation'):
                assert f'name="{name}_term"' in page and f'name="{name}"' not in page, (kind, name)
            assert 'su richiesta (fuori elenco)' in page
            save(kind, record)
            record.refresh_from_db()
            assert (record.access_condition, record.preservation) == ('su richiesta', 'buono')
            term = m.Term.objects.get(vocabulary__name=f'{kind}.access_condition', term_value='non consultabile')
            save(kind, record, access_condition_term=term.pk, preservation_term='')
            record.refresh_from_db()
            assert record.access_condition == 'non consultabile' and not record.preservation
    test("Condizioni e conservazione: solo il menu, come in Ruby", _one_field)
