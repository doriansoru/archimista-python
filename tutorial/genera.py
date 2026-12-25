#!/usr/bin/env python
"""Gira i video tutorial, su un archivio inventato che poi sparisce.

    python tutorial/genera.py                 tutti
    python tutorial/genera.py 02              solo quelli che iniziano così
    python tutorial/genera.py --prova         percorre i passi in fretta, senza video né voce

I video vanno in tutorial/video/, i sottotitoli per YouTube in tutorial/video/sottotitoli/.
La prova dice se una modifica al programma ha rotto un tutorial; lascia un'immagine per ogni frase
in tutorial/video/prova/.
"""

import argparse
import asyncio
import importlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))


def gira(nome, prova):
    import archivio
    from motore import Video
    copione = importlib.import_module(nome)
    uscita = QUI / 'video' / 'prova' if prova else QUI / 'video'
    uscita.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='archimista-tutorial-') as tmp:
        cartella = Path(tmp)
        archivio.crea(cartella)
        copione.prepara(archivio)

        async def riprese(indirizzo):
            v = Video(nome.replace('_', '-'), indirizzo, uscita, cartella / 'lavoro', prova)
            await v.avvia()
            try:
                await copione.gira(v, archivio)
                await v.ferma()
                if v.errori:
                    raise RuntimeError(f'Errori nella pagina: {v.errori}')
            except Exception:
                await v.page.screenshot(path=uscita / f'{v.nome}-errore.png')
                raise
            finally:
                await v.chiudi()
            return v

        with archivio.server() as indirizzo:
            v = asyncio.run(riprese(indirizzo))
        if not prova:
            mp4, durata = v.monta()
            print(f'  {mp4.relative_to(QUI.parent)} ({durata // 60:.0f}:{durata % 60:02.0f})')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('quali', nargs='*', help='inizio del nome, per esempio 02')
    parser.add_argument('--prova', action='store_true')
    parser.add_argument('--uno', help=argparse.SUPPRESS)  # un copione, in un processo suo
    args = parser.parse_args()
    if args.uno:
        return gira(args.uno, args.prova)

    copioni = sorted(p.stem for p in QUI.glob('[0-9][0-9]_*.py'))
    scelti = [c for c in copioni if not args.quali or any(c.startswith(q) for q in args.quali)]
    if not scelti:
        sys.exit(f'Nessun tutorial corrisponde. Ci sono: {", ".join(copioni)}')
    if not args.prova:
        from motore import VOCE
        mancano = [p for p in ('piper', 'ffmpeg') if not shutil.which(p)] + ([] if VOCE.exists() else [str(VOCE)])
        if mancano:
            sys.exit(f'Mancano: {", ".join(mancano)}')
    falliti = []
    for copione in scelti:
        print(f'{copione}...', flush=True)
        inizio = time.time()
        comando = [sys.executable, str(QUI / 'genera.py'), '--uno', copione] + (['--prova'] if args.prova else [])
        ok = subprocess.run(comando).returncode == 0
        print(f'  {"fatto" if ok else "ERRORE"} in {time.time() - inizio:.0f} secondi', flush=True)
        if not ok:
            falliti.append(copione)
    if falliti:
        sys.exit(f'Non riusciti: {", ".join(falliti)}')


if __name__ == '__main__':
    main()
