"""Test: "Informazioni su Archimista" e documenti.py (versione, crediti, documenti da rileggere)."""
import tempfile
from pathlib import Path

import documenti
from archimista_python.version import VERSION
from tests import client, section, test


def run():
    section("Documenti e informazioni su Archimista")

    def _():
        page = client.get('/about/').content.decode()
        window = client.get('/about/', headers={'X-Requested-With': 'XMLHttpRequest'}).content.decode()
        assert '<html' in page and '<html' not in window
        for text in (page, window):
            assert f'v{VERSION}' in text and 'Provincia di Lucca' in text
            assert 'GNU GENERAL PUBLIC LICENSE' in text and '<h3>Porting Python/Django</h3>' in text
        assert 'id="about-link"' in client.get('/').content.decode()
    test("Informazioni: versione, licenza e crediti", _)

    def _():
        late = documenti.misaligned()
        assert not late, f'{late}: lancia python documenti.py --aggiorna'
        assert VERSION == documenti.latest_release()[0]
    test("Versione e crediti uguali dappertutto", _)

    def _():
        for document in documenti.load_links():
            documenti.current(document)
        linked = set(documenti.load_links())
        # storia e piani: non descrivono il programma com'è
        excluded = {'markdown_porting/CHANGELOG.md', 'markdown_porting/WORK_PLAN.md',
                    'markdown_porting/MIGRATION_WALKTHROUGH.md'}
        found = {p.relative_to(documenti.ROOT).as_posix() for pattern in ('*.md', 'markdown_porting/*.md', 'manuale/*.md')
                 for p in documenti.ROOT.glob(pattern)}
        assert found <= linked | excluded, f'Non sono in documenti.toml: {found - linked - excluded}'
    test("documenti.toml: collegamenti validi, nessun documento dimenticato", _)

    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.md').write_text('# A\n')
            (root / 'b.md').write_text('# B\n## Uno\nx\n## Due\ny\n')
            (root / 'c1.py').write_text('1')
            (root / 'd1.txt').write_text('1')
            (root / 'documenti.toml').write_text(
                '["a.md"]\ncontenuto = ["c*.py", "b.md#Uno"]\nelenco = ["d*.txt"]\n')
            review = lambda: documenti.to_review(root).get('a.md')
            assert review() == [('mai riletto', 'a.md')]
            documenti.mark_seen(['a.md'], root)
            (root / 'd1.txt').write_text('2')
            (root / 'b.md').write_text('# B\n## Uno\nx\n## Due\nz\n')
            assert review() is None, review()
            (root / 'b.md').write_text('# B\n## Uno\nX\n## Due\nz\n')
            (root / 'c1.py').unlink()
            (root / 'c2.py').write_text('1')
            (root / 'd2.txt').write_text('1')
            assert review() == [('cambiato', 'b.md#Uno'), ('tolto', 'c1.py'), ('nuovo', 'c2.py'), ('nuovo', 'd2.txt')]
            documenti.mark_seen(['a.md'], root)
            assert review() is None
    test("Da rileggere: solo ciò che è collegato", _)
