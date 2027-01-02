#!/bin/bash
# Pubblica i video tutorial su GitHub Pages (ramo gh-pages, che contiene solo quelli).
#
#   python tutorial/genera.py    prima si girano
#   ./pubblica_video.sh          poi si pubblicano; git chiede il token come al solito
#
# Il ramo viene sostituito per intero: sul sito e nel ramo resta solo l'ultima versione; main non si tocca.
# Le versioni sostituite restano però su GitHub, raggiungibili da chi ne conosce il codice del commit, finché
# GitHub non fa pulizia: se in un video si vedesse qualcosa di riservato, ripubblicare non basta (assistenza GitHub).
# La prima volta, dopo: su GitHub, Settings > Pages > Branch: gh-pages, cartella / (root), Save.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

errore() { echo "❌ $*" >&2; exit 1; }

origine=$(git remote get-url origin)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# I video elencati in manuale/video.json, e una pagina che li elenca
python3 - "$tmp" <<'PY' || errore "Niente è stato pubblicato."
import html, json, shutil, sys
from pathlib import Path
meta = Path(sys.argv[1])
righe = []
for nome, video in json.loads(Path('manuale/video.json').read_text(encoding='utf-8')).items():
    file = Path('tutorial/video') / f'{nome}.mp4'
    if not file.exists():
        sys.exit(f'Manca {file}: lancia python tutorial/genera.py {nome[:2]}')
    if not video['url'].endswith(f'/{file.name}'):
        sys.exit(f'In manuale/video.json l\'indirizzo di {nome} non finisce con /{file.name}')
    shutil.copy(file, meta)
    titolo = html.escape(video['titolo'])
    righe.append(f'<h2>{titolo}</h2>\n<video controls preload="metadata" src="{file.name}"></video>')
(meta / 'index.html').write_text('''<!doctype html>
<html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Archimista: video tutorial</title>
<style>body{font-family:system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}video{width:100%}</style>
<h1>Archimista: video tutorial</h1>
''' + '\n'.join(righe) + '\n</html>\n', encoding='utf-8')
(meta / '.nojekyll').touch()
PY

nome=$(git config user.name) email=$(git config user.email)
git -C "$tmp" init -q -b gh-pages
git -C "$tmp" add -A
git -C "$tmp" -c user.name="$nome" -c user.email="$email" commit -q -m "Video tutorial"
git -C "$tmp" ls-files | sed 's/^/  /'
git -C "$tmp" push --force "$origine" gh-pages || errore "Push non riuscito."
echo "✅ Pubblicati. Dopo un minuto o due sono in linea agli indirizzi di manuale/video.json."
