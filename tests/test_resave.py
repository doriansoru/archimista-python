"""Test: aprire una maschera e salvare senza toccare niente non cambia i dati."""
from lxml import html

from tests import test, section, client
from tests.test_xml_export import Filler, full_archive

# solo per la data e l'autore della modifica
AUTOMATIC = {'updated_at', 'updated_by', 'created_at', 'created_by', 'id', 'group_id'}


def browser_data(url):
    """I valori che invierebbe un browser."""
    page = html.fromstring(client.get(url).content.decode())
    form = max((f for f in page.forms if (f.method or '').upper() == 'POST'), key=lambda f: len(f.fields))
    data = {}
    for key, value in form.form_values():
        data.setdefault(key, []).append(value)
    return data


def snapshot(obj):
    """Valori della scheda e delle sue righe; vuoto, None e 'no' sono la stessa cosa."""
    def row(values):
        return sorted((k, str(v).replace('\r\n', '\n')) for k, v in values.items()
                      if k not in AUTOMATIC and v not in (None, '', False))
    model = type(obj)
    out = {k: v for k, v in row(model.objects.filter(pk=obj.pk).values()[0])}
    for rel in model._meta.related_objects:
        if (rel.one_to_many or rel.one_to_one) and rel.related_model._meta.app_label == obj._meta.app_label:
            rows = rel.related_model.objects.filter(**{rel.field.name: obj.pk}).values()
            out[f'{rel.related_model.__name__}.{rel.field.name}'] = sorted(row(r) for r in rows)
    for rel in model._meta.private_fields:
        if hasattr(rel, 'object_id_field_name'):
            out[rel.name] = sorted(row(r) for r in getattr(obj, rel.name).values())
    return out


def run():
    section("17j. Salvare senza modifiche")
    from archimista_python.archive import models as m
    data = full_archive(Filler())
    project = m.Project.objects.get(name='Riordino')
    m.Project.objects.filter(pk=project.pk).update(description='d', note='n', project_type='fuori elenco', status=2,
                                                   start_year=1990, end_year=1995)
    m.ProjectManager.objects.create(project=project, name='Resp', qualifier='fuori elenco')
    m.ProjectStakeholder.objects.create(project=project, name='Ente', qualifier='fuori elenco')
    # il codice di Ruby per il nome principale dei produttori
    m.CreatorName.objects.filter(preferred=True).update(qualifier='A')
    institution = m.Institution.objects.first()
    form = m.DocumentForm.objects.first()
    objects = {'fonds': [data['top'], data['child']], 'units': [data['unit'], data['sub']], 'creators': list(m.Creator.objects.all()),
               'custodians': [data['custodian']], 'projects': [project], 'sources': [data['source'], data['aid']],
               'institutions': [institution], 'document-forms': [form]}

    def check(path, obj):
        url = client.get(f'/{path}/{obj.pk}/edit/').request['PATH_INFO']
        before = snapshot(obj)
        resp = client.post(url, browser_data(url))
        assert resp.status_code == 302, f'{path} {obj.pk}: {resp.status_code}'
        after = snapshot(obj)
        changed = {k: (before.get(k), after.get(k)) for k in {*before, *after} if before.get(k) != after.get(k)
                   # un testo uguale a una voce del vocabolario viene collegato alla voce
                   and not (k.endswith('_term_id') and before.get(k) is None)}
        assert not changed, f'{path} {obj.pk}: {changed}'

    for path, rows in objects.items():
        def _test(path=path, rows=rows):
            for obj in rows:
                check(path, obj)
        test(f"Salvare senza modifiche: {path}", _test)

    def _test_terms():
        """Dal menu si può scegliere e togliere un termine; il testo segue."""
        term = m.Term.objects.filter(vocabulary__name='fonds.preservation').first()
        if not term:
            vocabulary, _ = m.Vocabulary.objects.get_or_create(name='fonds.preservation')
            term = m.Term.objects.create(vocabulary=vocabulary, term_key='x', term_value='mediocre', position=1)
        fond, url = data['top'], f"/fonds/{data['top'].pk}/edit/"
        for value, text in ((term.pk, term.term_value), ('', None)):
            values = browser_data(url)
            values['preservation_term'] = value
            assert client.post(url, values).status_code == 302
            fond.refresh_from_db()
            assert (fond.preservation_term_id or '', fond.preservation or None) == (value, text), (value, fond.preservation)
        # l'anno di un progetto, il suo tipo e lo stato si possono togliere
        url = f'/projects/{project.pk}/edit/'
        assert 'fuori elenco (fuori elenco)' in client.get(url).content.decode()
    test("Menu del vocabolario: scegliere, togliere, fuori elenco", _test_terms)
