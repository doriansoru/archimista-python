"""Test: i menu con ricerca mostrano l'elenco completo senza scrivere, anche quando è lungo."""
import re

from tests import test, section, client


def run():
    section("3b. Menu con ricerca")
    from archimista_python.archive.forms.fond import RelFondHeadingForm
    from archimista_python.archive.forms.relations import FondCreatorFormSet
    from archimista_python.archive.models import Creator, CreatorName, Fond, Heading

    def results(html, **params):
        field_id = re.search(r'data-field_id="([^"]+)"', html).group(1)
        response = client.get('/select2/fields/auto.json', {'field_id': field_id, **params})
        assert response.status_code == 200, response.status_code
        return response.json()

    def _long_list():
        Heading.objects.all().delete()
        for n in range(40, 0, -1):
            Heading.objects.create(name=f'{"voce" if n % 2 else "Voce"} {n:02}')
        html = str(RelFondHeadingForm()['heading'])
        assert 'data-minimum-input-length="0"' in html
        first, second = results(html), results(html, page=2)
        assert first['more'] and not second['more']
        names = [r['text'].lower() for r in first['results'] + second['results']]
        assert names == [f'voce {n:02}' for n in range(1, 41)], names
        assert len(results(html, term='voce 1')['results']) == 13  # 01, 10-19, 21, 31
    test("Elenco lungo: tutte le voci senza scrivere, in ordine alfabetico", _long_list)

    def _creators():
        Creator.objects.all().delete()
        for name in ('Zecca', 'archivio', 'Comune'):
            CreatorName.objects.create(creator=Creator.objects.create(creator_type='C'), name=name, preferred=True)
        html = str(FondCreatorFormSet(instance=Fond.objects.create(name='F')).empty_form['creator'])
        assert [r['text'] for r in results(html)['results']] == ['archivio', 'Comune', 'Zecca']
        assert [r['text'] for r in results(html, term='com')['results']] == ['Comune']
    test("Produttori: in ordine di nome, ricerca sul nome principale", _creators)
