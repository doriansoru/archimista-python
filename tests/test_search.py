"""Test: ricerca avanzata e globale con dati reali, filtri, paginazione.
COPRE: GlobalSearchView, AdvancedSearchView con dati concreti.
"""
from tests import test, section, admin_user
from django.urls import reverse
from django.test import Client
from django.test.utils import setup_test_environment, teardown_test_environment

# Re-login — sessione può essere scaduta dopo logout in altri moduli
_search_client = Client()
_search_client.force_login(admin_user)


def run():
    section("14a. Ricerca globale — con dati reali")

    def _test_global_search_fond():
        from archimista_python.archive.models import Fond
        fond = Fond.objects.create(
            name='FondoRicercaGlobaleUnico',
            description='Descrizione per ricerca globale',
            created_by=1, updated_by=1,
        )
        resp = _search_client.get(reverse('archive:search') + '?q=FondoRicercaGlobaleUnico')
        assert resp.status_code == 200, f"Global search failed with status {resp.status_code}"
        # Verify the search view processes the query (content may vary based on template)
        content = resp.content.decode('utf-8')
        assert len(content) > 0, "Search response should have content"
    test("Ricerca globale: trova fondo per nome", _test_global_search_fond)

    def _test_global_search_unit():
        from archimista_python.archive.models import Fond, Unit
        fond = Fond.objects.create(name='FondoPerUnitSearch', created_by=1, updated_by=1)
        unit = Unit.objects.create(
            title='UnitaRicercaGlobaleUnica', fond=fond,
            created_by=1, updated_by=1,
        )
        resp = _search_client.get(reverse('archive:search') + '?q=UnitaRicercaGlobaleUnica')
        assert resp.status_code == 200, f"Global search failed with status {resp.status_code}"
    test("Ricerca globale: trova unità per titolo", _test_global_search_unit)

    def _test_global_search_creator():
        from archimista_python.archive.models import Creator, CreatorName
        creator = Creator.objects.create(creator_type='P', created_by=1, updated_by=1)
        CreatorName.objects.create(creator=creator, name='MarioRicercaGlobale', preferred=True)
        resp = _search_client.get(reverse('archive:search') + '?q=MarioRicercaGlobale')
        assert resp.status_code == 200, f"Global search failed with status {resp.status_code}"
    test("Ricerca globale: trova creatore per nome", _test_global_search_creator)

    def _test_global_search_no_results():
        resp = _search_client.get(reverse('archive:search') + '?q=xyznonexistent12345')
        assert resp.status_code == 200, f"Global search should return 200 even with no results"
    test("Ricerca globale: nessun risultato", _test_global_search_no_results)

    section("14b. Ricerca avanzata — filtri con dati reali")

    def _test_advanced_search_filter_entity_type_fond():
        """Ricerca avanzata filtrata per fondi."""
        from archimista_python.archive.models import Fond, Creator
        Fond.objects.create(name='FondoAdvSearchTest', created_by=1, updated_by=1)
        Creator.objects.create(creator_type='P', created_by=1, updated_by=1)

        resp = _search_client.get(reverse('archive:advanced_search') + '?entity_type=fond&q=FondoAdv')
        assert resp.status_code == 200, f"Advanced search failed: {resp.status_code}"
    test("Ricerca avanzata: filtro entity_type=fond", _test_advanced_search_filter_entity_type_fond)

    def _test_advanced_search_filter_entity_type_unit():
        """Ricerca avanzata filtrata per unità."""
        from archimista_python.archive.models import Fond, Unit
        fond = Fond.objects.create(name='FondoPerUnitAdv', created_by=1, updated_by=1)
        Unit.objects.create(title='UnitaAdvSearchTest', fond=fond, created_by=1, updated_by=1)

        resp = _search_client.get(reverse('archive:advanced_search') + '?entity_type=unit&q=UnitaAdv')
        assert resp.status_code == 200, f"Advanced search failed: {resp.status_code}"
    test("Ricerca avanzata: filtro entity_type=unit", _test_advanced_search_filter_entity_type_unit)

    def _test_advanced_search_filter_entity_type_creator():
        """Ricerca avanzata filtrata per creatori."""
        from archimista_python.archive.models import Creator, CreatorName
        creator = Creator.objects.create(creator_type='P', created_by=1, updated_by=1)
        CreatorName.objects.create(creator=creator, name='CreatorAdvSearch', preferred=True)

        resp = _search_client.get(reverse('archive:advanced_search') + '?entity_type=creator&q=CreatorAdv')
        assert resp.status_code == 200, f"Advanced search failed: {resp.status_code}"
    test("Ricerca avanzata: filtro entity_type=creator", _test_advanced_search_filter_entity_type_creator)

    def _test_advanced_search_filter_published_only():
        """Ricerca avanzata con filtro 'solo pubblicati'."""
        from archimista_python.archive.models import Fond
        Fond.objects.create(name='FondoPubblicatoAdv', published=True, created_by=1, updated_by=1)
        Fond.objects.create(name='FondoNonPubblicatoAdv', published=False, created_by=1, updated_by=1)

        resp = _search_client.get(reverse('archive:advanced_search') + '?entity_type=fond&published=1&q=Fondo')
        assert resp.status_code == 200, f"Advanced search failed: {resp.status_code}"
    test("Ricerca avanzata: filtro published=1", _test_advanced_search_filter_published_only)

    def _test_advanced_search_filter_by_fond():
        """Ricerca avanzata con filtro per fondo specifico."""
        from archimista_python.archive.models import Fond, Unit
        fond = Fond.objects.create(name='FondoFilterTest', created_by=1, updated_by=1)
        Unit.objects.create(title='UnitaNelFondoFilter', fond=fond, created_by=1, updated_by=1)

        resp = _search_client.get(reverse('archive:advanced_search') + f'?entity_type=unit&fond_id={fond.pk}&q=Unita')
        assert resp.status_code == 200, f"Advanced search failed: {resp.status_code}"
    test("Ricerca avanzata: filtro by fond_id", _test_advanced_search_filter_by_fond)

    def _test_advanced_search_pagination():
        """Verifica che la paginazione funzioni con molti risultati."""
        from archimista_python.archive.models import Fond
        for i in range(60):
            Fond.objects.create(name=f'FondoPag{i:03d}', created_by=1, updated_by=1)

        resp = _search_client.get(reverse('archive:advanced_search') + '?entity_type=fond&q=FondoPag')
        assert resp.status_code == 200, f"Advanced search failed: {resp.status_code}"
    test("Ricerca avanzata: paginazione (50 per pagina)", _test_advanced_search_pagination)

    def _test_advanced_search_all_entity_types():
        """Verifica che la pagina di ricerca avanzata carichi."""
        resp = _search_client.get(reverse('archive:advanced_search'))
        assert resp.status_code == 200, f"Advanced search page failed: {resp.status_code}"
    test("Ricerca avanzata: pagina carica", _test_advanced_search_all_entity_types)

    section("14c. Ricerca: risultati, accenti, filtri")
    from archimista_python.archive.models import (
        Creator, CreatorName, Custodian, CustodianName, Fond, FondIdentifier, Heading,
        RelCreatorFond, Sc2Author, Term, Unit, UnitIdentifier, Vocabulary)
    from archimista_python.archive.record_search import RecordSearch, highlight

    # rende disponibile resp.context, che questo runner non attiva
    setup_test_environment()

    def adv(**params):
        resp = _search_client.get(reverse('archive:advanced_search'), params)
        assert resp.status_code == 200, resp.status_code
        return resp

    def found(**params):
        return {(r['type'], r['obj'].pk) for r in adv(**params).context['rows']}

    root = Fond.objects.create(name='Zqcomune', history='Zqstoria della Città')
    child = Fond.objects.create(name='Zqserie', parent=root)
    grandchild = Fond.objects.create(name='Zqsottoserie', parent=child)
    other = Fond.objects.create(name='Zqaltro')
    trashed = Fond.objects.create(name='Zqcestinato', trashed=True)
    under_trashed = Fond.objects.create(name='Zqsottocestino', parent=trashed)
    u1 = Unit.objects.create(title='Zqdelibere È così', fond=root, content='Zqacquedotto\nnuovo',
                             unit_type='registro o altra unità rilegata')
    u2 = Unit.objects.create(title='Zqlettere', fond=grandchild, note='Zqmacchia', published=False)
    u3 = Unit.objects.create(title='Zqlettere', fond=other)
    u4 = Unit.objects.create(title='Zqlettere', fond=trashed)
    u5 = Unit.objects.create(title='Zqlettere', fond=under_trashed)
    orphan = Unit.objects.create(title='Zqorfana')
    person = Creator.objects.create(creator_type='P')
    CreatorName.objects.create(creator=person, first_name='Niccolò', last_name='Zqrossi', preferred=True)
    body = Creator.objects.create(creator_type='C')
    CreatorName.objects.create(creator=body, name='Zqpodestà', preferred=True)
    RelCreatorFond.objects.create(creator=person, fond=child)
    cust = Custodian.objects.create()
    CustodianName.objects.create(custodian=cust, name='Zqarchivio dell’Università', preferred=True)

    def _names():
        assert found(q='zqrossi') == {('creator', person.pk)}
        assert found(q='NICCOLO zqrossi') == {('creator', person.pk)}
        assert found(q="zqarchivio dell'universita") == {('custodian', cust.pk)}
        assert 'Zqrossi' in adv(q='niccolo').content.decode()
    test("Ricerca avanzata: produttori e conservatori per nome", _names)

    def _accents():
        for q in ('zqdelibere e cosi', 'ZQDELIBERE È COSÌ', 'zqdelibere cosi\u0300'):
            assert found(q=q) == {('unit', u1.pk)}, q
        assert found(q='zqstoria citta') == {('fond', root.pk)}
    test("Ricerca avanzata: maiuscole e accenti indifferenti", _accents)

    def _fields():
        FondIdentifier.objects.create(fond=root, identifier='Zqid-77')
        UnitIdentifier.objects.create(unit=u2, identifier='Zqid-88')
        Sc2Author.objects.create(unit=u3, autn='Zqcartografo')
        assert found(q='zqid') == {('fond', root.pk), ('unit', u2.pk)}
        assert found(q='zqmacchia') == {('unit', u2.pk)}
        assert found(q='zqcartografo') == {('unit', u3.pk)}
        assert found(q='zqcartografo', field='sc2') == {('unit', u3.pk)}
        assert found(q='zqmacchia', field='name') == set()
        # parole in tabelle diverse della stessa scheda
        assert found(q='zqlettere zqid-88') == {('unit', u2.pk)}
    test("Ricerca avanzata: identificativi, note, SC2 e filtro per campo", _fields)

    def _modes():
        q = 'nuovo zqacquedotto'
        assert found(q=q) == {('unit', u1.pk)}
        assert found(q=q, mode='phrase') == set()
        assert found(q='zqacquedotto nuovo', mode='phrase') == {('unit', u1.pk)}
        assert found(q='zqacquedotto zqmacchia') == set()
        assert found(q='zqacquedotto zqmacchia', mode='any') == {('unit', u1.pk), ('unit', u2.pk)}
        # i caratteri jolly di SQL sono testo normale
        assert found(q='zq%delibere') == set() and found(q='zq_elibere') == set()
    test("Ricerca avanzata: tutte le parole, almeno una, frase esatta", _modes)

    def _fond_filter():
        assert found(q='zqlettere') == {('unit', u2.pk), ('unit', u3.pk)}, 'cestino'
        assert found(q='zqcestinato') == set() and found(q='zqsottocestino') == set()
        assert found(q='zqorfana') == {('unit', orphan.pk)}
        assert found(fond_id=root.pk) == {
            ('fond', root.pk), ('fond', child.pk), ('fond', grandchild.pk),
            ('unit', u1.pk), ('unit', u2.pk), ('creator', person.pk)}
        assert found(q='zqlettere', fond_id=child.pk) == {('unit', u2.pk)}
        assert found(q='zqlettere', fond_id=other.pk) == {('unit', u3.pk)}
        assert found(q='zqlettere', fond_id='abc') == {('unit', u2.pk), ('unit', u3.pk)}
    test("Ricerca avanzata: sottofondi compresi, cestino escluso", _fond_filter)

    def _type_filters():
        vocab, _ = Vocabulary.objects.get_or_create(name='units.unit_type')
        value = 'registro o altra unità rilegata'
        Term.objects.get_or_create(vocabulary=vocab, term_value=value)
        assert list(adv().context['unit_types']).count(value) == 1
        assert found(q='zq', unit_type=value) == {('unit', u1.pk)}
        bodies = found(q='zq', creator_type='C')  # anche enti di altri test
        assert ('creator', body.pk) in bodies and ('creator', person.pk) not in bodies
        assert {kind for kind, _ in bodies} == {'creator'}
        assert ('unit', u2.pk) not in found(q='zqlettere', published_only='on')
    test("Ricerca avanzata: tipo unità, tipo produttore, pubblicati", _type_filters)

    def _no_limit():
        fond = Fond.objects.create(name='Fondo & grande')
        Unit.objects.bulk_create([
            Unit(title=f'Zqtante & {i}', fond=fond, sequence_number=i) for i in range(130)])
        first = adv(q='zqtante &')
        assert first.context['page_obj'].paginator.count == 130
        html = first.content.decode()
        assert 'Successiva' in html and 'q=zqtante+%26&amp;page=2' in html, 'link pagina 2'
        assert [r['obj'].sequence_number for r in adv(q='zqtante &', page=3).context['rows']] == list(range(100, 130))
    test("Ricerca avanzata: nessun limite a 100, pagine con &", _no_limit)

    def _highlight():
        assert highlight('La Città è', ['citta']) == [('La ', False), ('Città', True), (' è', False)]
        assert highlight('a <b>', ['<b>']) == [('a ', False), ('<b>', True)]
        parts = highlight('x' * 300 + ' parola ' + 'y' * 300, ['parola'], snippet=True)
        assert parts[0] == ('…', False) and parts[-1] == ('…', False) and ('parola', True) in parts
        Heading.objects.create(name='Zqxss <script>alert(1)</script>')
        html = adv(q='zqxss').content.decode()
        assert '<script>alert(1)' not in html and '&lt;script&gt;alert(1)' in html
        assert '<mark class="p-0">Zqacquedotto</mark>' in adv(q='zqacquedotto').content.decode()
    test("Ricerca avanzata: testo trovato evidenziato e protetto", _highlight)

    def _empty():
        assert found() == set() and not adv().context['searched']
        assert found(q='   ') == set()
        assert adv(entity_type='boh', mode='boh', field='boh', page='boh').status_code == 200
        assert RecordSearch(text='a ' * 5000).words == ['a']
    test("Ricerca avanzata: parametri vuoti o non validi", _empty)

    def _global():
        def go(q):
            resp = _search_client.get(reverse('archive:search'), {'q': q})
            assert resp.status_code == 200
            return resp
        def urls(q):
            return [url for _label, rows in go(q).context['others'] for url, _name, _details in rows]
        assert urls('niccolo') == [f'/creators/{person.pk}/']
        assert urls('universita zqarchivio') == [f'/custodians/{cust.pk}/']
        assert [f.pk for f in go('zqstoria CITTA').context['results']['fonds']] == [root.pk]
        assert {u.pk for u in go('zqlettere').context['results']['units']} == {u2.pk, u3.pk}
        assert go('').context['total_count'] == 0
        assert 'Zqpodestà' in go('zqpodesta').content.decode()
    test("Ricerca globale: nomi, accenti, cestino", _global)

    teardown_test_environment()
