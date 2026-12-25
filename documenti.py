#!/usr/bin/env python
"""Tiene insieme i documenti: dice quali rivedere e aggiorna le parti che si ripetono.

    python documenti.py                       che cosa c'è da rivedere, e perché
    python documenti.py --aggiorna            riporta versione e crediti dove si ripetono
    python documenti.py --differenze README.md   che cosa è cambiato nei file da cui dipende
    python documenti.py --visto README.md     riletto (e corretto, se serviva): fino alla prossima modifica tace

Fonti uniche: la versione è la prima "## Rilascio vX.Y.Z" del CHANGELOG, i crediti sono in
archimista_python/crediti.md. I collegamenti fra documenti e file sono in documenti.toml;
documenti.lock.json registra com'erano i file all'ultima rilettura e non si modifica a mano.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LINKS = 'documenti.toml'
LOCK = 'documenti.lock.json'
CHANGELOG = 'markdown_porting/CHANGELOG.md'
CREDITS = 'archimista_python/crediti.md'
CREDITS_BLOCK = re.compile(r'(<!-- crediti:inizio[^\n]*-->\n).*?(<!-- crediti:fine -->)', re.S)
PRESENT = 'presente'  # per gli "elenco": conta che il file ci sia, non che cosa contiene


class DocumentError(Exception):
    pass


def read(root, name):
    return (root / name).read_text(encoding='utf-8')


# --- Parti che si ripetono ---------------------------------------------------

def latest_release(root=ROOT):
    """(versione, data) dalla prima release del CHANGELOG."""
    found = re.search(r'^## Rilascio v(\d+\.\d+\.\d+) .*\((\d{4}-\d{2}-\d{2})\)$', read(root, CHANGELOG), re.M)
    if not found:
        raise DocumentError(f'Nessuna "## Rilascio vX.Y.Z - titolo (AAAA-MM-GG)" in {CHANGELOG}')
    return found.groups()


def _replace(text, pattern, value, name):
    text, count = re.subn(pattern, lambda m: m.group(1) + value, text)
    if not count:
        raise DocumentError(f'{name}: non trovo dove scrivere {value!r}')
    return text


def aligned(root=ROOT):
    """{file: testo che dovrebbe avere} per i file con parti ripetute."""
    version, date = latest_release(root)
    number = r'\d+\.\d+\.\d+'
    commands = rf'((?:Archimista-Setup-|build_all\.bat |/DMyAppVersion=)){number}'

    readme = _replace(read(root, 'README.md'), rf'(\*\*Versione corrente\*\*: v){number}', version, 'README.md')
    readme = _replace(readme, commands, version, 'README.md')
    block = read(root, CREDITS).strip()
    readme, count = CREDITS_BLOCK.subn(lambda m: f'{m.group(1)}\n{block}\n\n{m.group(2)}', readme)
    if count != 1:
        raise DocumentError('README.md: mancano i segni crediti:inizio e crediti:fine')

    status = 'markdown_porting/COMPLETION_STATUS.md'
    return {
        'archimista_python/version.py':
            f'# Scritto da documenti.py: la versione si cambia nel CHANGELOG\nVERSION = {version!r}\n',
        'README.md': readme,
        'INSTALLER_BUILD.md': _replace(read(root, 'INSTALLER_BUILD.md'), commands, version, 'INSTALLER_BUILD.md'),
        status: _replace(read(root, status), r'(\*\*Aggiornato:\*\* )\d{4}-\d{2}-\d{2}, per la v' + number,
                         f'{date}, per la v{version}', status),
    }


def misaligned(root=ROOT):
    return [name for name, text in aligned(root).items()
            if not (root / name).exists() or read(root, name) != text]


# --- Collegamenti ------------------------------------------------------------

def _section(text, title, name):
    """Una sezione di un md, dal suo titolo al successivo di pari livello o superiore."""
    lines, level, fenced = [], 0, False
    for line in text.splitlines():
        if line.startswith('```'):
            fenced = not fenced
        heading = None if fenced else re.match(r'(#+) (.+)', line)
        if level and heading and len(heading.group(1)) <= level:
            break
        if not level and heading and heading.group(2).strip() == title:
            level = len(heading.group(1))
        if level:
            lines.append(line)
    if not level:
        raise DocumentError(f'{name}: non c\'è la sezione "{title}"')
    return '\n'.join(lines)


def _blob(data):
    """L'impronta che usa git: così --differenze può ritrovare la versione vista."""
    data = data.replace(b'\r\n', b'\n')
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def load_links(root=ROOT):
    return tomllib.loads(read(root, LINKS))


def current(document, root=ROOT):
    """{file da cui il documento dipende: impronta attuale}."""
    if not (root / document).is_file():
        raise DocumentError(f'{LINKS}: {document} non esiste')
    link, found = load_links(root)[document], {}
    unknown = set(link) - {'contenuto', 'elenco'}
    if unknown:
        raise DocumentError(f'{LINKS}: {document}: chiave sconosciuta {", ".join(unknown)}')
    for kind in ('elenco', 'contenuto'):  # il contenuto prevale, se un file è in entrambi
        for ref in link.get(kind, []):
            pattern, _, title = ref.partition('#')
            files = sorted(p for p in root.glob(pattern) if p.is_file())
            if not files:
                raise DocumentError(f'{LINKS}: {document}: nessun file per "{ref}"')
            for path in files:
                name = path.relative_to(root).as_posix()
                if title:
                    found[ref] = _blob(_section(read(root, name), title, name).encode())
                else:
                    found[name] = PRESENT if kind == 'elenco' else _blob(path.read_bytes())
    return found


def load_lock(root=ROOT):
    return json.loads(read(root, LOCK)) if (root / LOCK).exists() else {}


def to_review(root=ROOT):
    """{documento: [(che cosa, file)]} per i documenti rimasti indietro."""
    lock, result = load_lock(root), {}
    for document in load_links(root):
        now, seen = current(document, root), lock.get(document)
        if seen is None:
            result[document] = [('mai riletto', document)]
            continue
        changes = [('nuovo', f) for f in now if f not in seen]
        changes += [('tolto', f) for f in seen if f not in now]
        changes += [('cambiato', f) for f in now if f in seen and now[f] != seen[f]]
        if changes:
            result[document] = sorted(changes, key=lambda c: c[1])
    return result


def mark_seen(documents, root=ROOT):
    links, lock = load_links(root), load_lock(root)
    lock = {name: seen for name, seen in lock.items() if name in links}
    for document in documents:
        lock[document] = current(document, root)
    text = json.dumps(lock, indent=1, ensure_ascii=False, sort_keys=True) + '\n'
    (root / LOCK).write_text(text, encoding='utf-8', newline='\n')


def show_differences(document):
    seen = load_lock().get(document, {})
    for what, name in to_review().get(document, []):
        print(f'\n=== {what}: {name}', flush=True)
        if what != 'cambiato':
            continue
        if '#' in name or seen[name] == PRESENT:
            print(f'Per vedere le modifiche: git log -p -- "{name.partition("#")[0]}"')
        elif subprocess.run(['git', 'cat-file', '-e', seen[name]], cwd=ROOT, stderr=subprocess.DEVNULL).returncode:
            print('La versione riletta non era in un commit: non posso confrontare.')
        else:
            subprocess.run(['git', '--no-pager', 'diff', seen[name], '--', name], cwd=ROOT)


# --- Comandi -----------------------------------------------------------------

def report():
    late, review = misaligned(), to_review()
    if late:
        print('Versione o crediti da riportare (python documenti.py --aggiorna):')
        print(''.join(f'  {name}\n' for name in late))
    for document, changes in review.items():
        print(f'Da rileggere: {document}')
        for what, name in changes:
            print(f'  {what}: {name}')
        print()
    if late or review:
        return 1
    print('✅ Documenti allineati, niente da rileggere.')
    return 0


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--aggiorna', action='store_true')
    group.add_argument('--differenze', metavar='DOCUMENTO')
    group.add_argument('--visto', metavar='DOCUMENTO', nargs='+')
    args = parser.parse_args()
    try:
        for document in [args.differenze] if args.differenze else args.visto or []:
            if document not in load_links():
                raise DocumentError(f'{document} non è in {LINKS}. Ci sono: {", ".join(load_links())}')
        if args.aggiorna:
            texts = aligned()
            for name in misaligned():
                (ROOT / name).write_text(texts[name], encoding='utf-8', newline='\n')
                print(f'Aggiornato {name}')
        elif args.differenze:
            show_differences(args.differenze)
            return 0
        elif args.visto:
            mark_seen(args.visto)
        return report()
    except DocumentError as error:
        print(f'❌ {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
