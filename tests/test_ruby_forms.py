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
