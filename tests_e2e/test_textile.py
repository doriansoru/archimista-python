"""Test E2E — editor visuale dei campi Textile."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = [
    'Testo semplice, 3*4*5 e nome_del_file', 'a *grassa* e _corsiva_. Fine', '*tutta grassa*', '_x_', '*a _b_ c*',
    'vedi "sito":https://a.it/x_y?z=1, e altro', '*"t":https://a.it*', '* uno\n* due\n\n# primo\n# *secondo*',
    '  spazi  doppi  \n\n\nrighe ', '1903. Lettera', '«€ – ’» ελληνικά 😀', '(*a*) [_b_] "*c*"', '*non chiuso', '',
    'a\n', '* ', '#hashtag', '"a":http://b.it."c":http://d.it',
]


def _parse(page, text):
    return page.evaluate('''t => ArchimistaTextile.toDelta(t).ops.filter(o => o.insert !== "\\n")
        .map(o => [o.insert, !!o.attributes.bold, !!o.attributes.italic, o.attributes.link || ""])''', text)


def _python_parse(texts):
    code = '''
import json, sys
from archimista_python.archive.textile import LIST_LINE, _lines, inline
def flat(segs, b=False, i=False):
    for s in segs:
        if isinstance(s, str): yield [s, b, i, '']
        elif s[0] == 'link': yield [s[2], b, i, s[1]]
        else: yield from flat(s[1], b or s[0] == 'bold', i or s[0] == 'italic')
out = []
for text in json.load(sys.stdin):
    row = []
    for line in _lines(text):
        item = LIST_LINE.match(line)
        row += flat(inline(item[2] if item else line))
    out.append(row)
print(json.dumps(out))
'''
    done = subprocess.run([sys.executable, '-c', code], input=json.dumps(texts), capture_output=True, text=True,
                          cwd=ROOT, check=True)
    return json.loads(done.stdout)


def _open(page, base_url, unit_pk, tab='#description'):
    page.set_default_timeout(5000)
    page.goto(f'{base_url}/units/{unit_pk}/edit/', wait_until='networkidle')
    page.click(f'[data-bs-target="{tab}"], a[href="{tab}"]')
    page.wait_for_selector(f'{tab}.show')


class TestTextile:
    def test_same_rules_as_server(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        _open(page, base_url, unit_pk)
        for text, expected in zip(SAMPLES, _python_parse(SAMPLES)):
            assert _parse(page, text) == expected, text

    def test_round_trip(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        _open(page, base_url, unit_pk)
        result = page.evaluate('''texts => {
            const holder = document.createElement('div');
            document.body.append(holder);
            const quill = new Quill(holder, {formats: ['bold', 'italic', 'link', 'list']});
            return texts.map(t => { quill.setContents(ArchimistaTextile.toDelta(t));
                                    return ArchimistaTextile.fromDelta(quill.getContents()); });
        }''', SAMPLES)
        assert result == SAMPLES

        # formattazioni che Textile non sa scrivere: nessun simbolo resta mai in vista
        b, i, both = {'bold': True}, {'italic': True}, {'bold': True, 'italic': True}
        link = {'link': 'https://a.it'}
        cases = [
            ([['ar'], ['chi', b], ['vio']], '*archivio*'),
            ([['a'], [' b ', b], ['c']], 'a *b* c'),
            ([['uno ', b], ['due', both], [' tre', i]], '*uno _due_* _tre_'),
            ([['3*4', b]], '3*4'),
            ([['vedi '], ['sito', link], ['oggi']], 'vedi "sito":https://a.it oggi'),
            ([['il "Caffè"', link]], '"il “Caffè”":https://a.it'),
            ([['x', {'link': 'www.a.it'}]], '"x":https://www.a.it'),
            ([['Roma', {'link': 'https://a.it/Roma_(x)'}]], '"Roma":https://a.it/Roma_(x%29'),
            ([['x', {'link': 'javascript:alert(1)'}]], 'x'),
            ([['si', {**b, **link}], ['to', link]], '*"sito":https://a.it*'),
        ]
        for parts, expected in cases:
            ops = [{'insert': p[0], 'attributes': p[1] if len(p) > 1 else {}} for p in parts] + [{'insert': '\n'}]
            assert page.evaluate('ops => ArchimistaTextile.fromDelta({ops})', ops) == expected
        # e il risultato casuale, riletto, dà lo stesso testo
        bad = page.evaluate('''() => {
            const words = ['a', 'b c', ' ', '. ', '(x)', '"', 'è, ', '*', '_'], bad = [];
            const pick = list => list[Math.floor(Math.random() * list.length)];
            for (let n = 0; n < 5000; n++) {
                const ops = [];
                for (let k = 0; k < 6; k++) {
                    const attributes = {};
                    if (Math.random() < .4) attributes.bold = true;
                    if (Math.random() < .4) attributes.italic = true;
                    if (Math.random() < .2) attributes.link = pick(['https://a.it/b_c', 'https://d.it/']);
                    ops.push({insert: pick(words.slice(0, 7)), attributes});
                }
                const clean = s => s.replace(/[\\s"“”]/g, '');
                const text = ArchimistaTextile.fromDelta({ops: [...ops, {insert: '\\n'}]});
                const back = ArchimistaTextile.toDelta(text).ops.map(o => o.insert).join('');
                if (clean(back) !== clean(ops.map(o => o.insert).join(''))) bad.push([ops, text]);
            }
            return bad.slice(0, 3);
        }''')
        assert not bad, json.dumps(bad, ensure_ascii=False)

    def test_write_and_save(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        _open(page, base_url, unit_pk)
        field = page.locator('.textile-field:has(> #id_content)')
        editor = field.locator('.ql-editor')
        editor.click()
        page.keyboard.press('Control+A')
        page.keyboard.press('Delete')
        page.keyboard.type('1903. Lettera ')
        field.locator('.ql-bold').click()
        page.keyboard.type('importante')
        page.keyboard.press('Enter')
        if field.locator('.ql-bold.ql-active').count():
            field.locator('.ql-bold').click()
        field.locator('.ql-list[value=bullet]').click()
        page.keyboard.type('voce')
        assert page.input_value('#id_content') == '1903. Lettera *importante*\n* voce'
        # il pulsante mostra i simboli e le modifiche fatte a mano tornano nell'editor
        field.locator('.textile-toggle').click()
        page.fill('#id_content', '1903. Lettera _importante_\n* voce')
        field.locator('.textile-toggle').click()
        assert editor.locator('em').inner_text() == 'importante'
        # Tab passa al campo successivo senza scrivere
        page.keyboard.press('Tab')
        assert not editor.evaluate('e => e.contains(document.activeElement)')
        page.click('form.needs-validation button[type=submit]')
        page.wait_for_load_state('networkidle')
        page.goto(f'{base_url}/units/{unit_pk}/', wait_until='networkidle')
        html = page.content()
        assert '<p>1903. Lettera <em>importante</em></p><ul><li>voce</li></ul>' in html
        # riaprire e salvare senza toccare niente non cambia il testo
        _open(page, base_url, unit_pk)
        assert page.input_value('#id_content') == '1903. Lettera _importante_\r\n* voce'.replace('\r', '')
        assert not errors, errors

    def test_unsupported_text_stays_text(self, logged_in_page, base_url, unit_pk):
        page = logged_in_page
        _open(page, base_url, unit_pk)
        page.evaluate('''() => { const t = document.createElement('textarea'); t.className = 'textile'; t.name = 'prova';
            t.value = '_*x*_ y'; const d = document.createElement('div'); d.id = 'prova'; d.append(t);
            document.querySelector('#description').prepend(d); ArchimistaTextile.init(d); }''')
        assert page.is_visible('#prova textarea') and page.is_visible('#prova .textile-notice')
        assert not page.is_visible('#prova .ql-editor')
        assert page.input_value('#prova textarea') == '_*x*_ y'

    def test_added_building(self, logged_in_page, base_url):
        """Una sede aggiunta ha il suo editor ed è vuota, anche dopo una sede già salvata."""
        page = logged_in_page
        page.goto(f'{base_url}/custodians/new/', wait_until='networkidle')
        page.fill('[name$="name"]:visible >> nth=0', 'Conservatore E2E')
        page.click('[data-bs-target="#tab-buildings"]')
        page.wait_for_selector('#tab-buildings.show')
        rows = page.locator('#custodian_building_formset .formset-item')
        # la riga da clonare diventa come una già salvata
        page.evaluate('''() => { const all = document.querySelectorAll('#custodian_building_formset .formset-item');
            const row = all[all.length - 1]; ArchimistaTextile.strip(row);
            row.querySelector('textarea').defaultValue = 'vecchia'; row.querySelector('input[type=text]').defaultValue = 'vecchia';
            ArchimistaTextile.init(row); }''')
        before = rows.count()
        page.click('.add-formset-link[data-prefix=custodian_buildings]')
        assert rows.count() == before + 1
        new = rows.nth(before)
        assert new.locator('.ql-editor').count() == 1 and new.locator('.ql-toolbar').count() == 1
        assert new.locator('textarea').input_value() == '' and new.locator('input[type=text]').first.input_value() == ''
        new.locator('.ql-editor').click()
        page.keyboard.type('nuova')
        assert new.locator('textarea').input_value() == 'nuova'
        assert rows.nth(before - 1).locator('textarea').input_value() == 'vecchia'
