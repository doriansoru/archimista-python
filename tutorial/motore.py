"""Motore dei video tutorial (adattato da quello del sito della parrocchia).

1. piper sintetizza ogni frase della voce narrante;
2. Playwright compie le azioni nel programma, e Chromium manda i fotogrammi con l'ora di arrivo;
3. ffmpeg monta fotogrammi e voce, con i sottotitoli in una fascia sotto la pagina.

Con prova=True non registra: percorre gli stessi passi in fretta e salva un'immagine per ogni frase.
"""

import asyncio
import base64
import hashlib
import math
import os
import shutil
import subprocess
import time
import wave
from pathlib import Path

from playwright.async_api import async_playwright

VOCE = Path('/opt/piper/piper-voices/it_IT-paola-medium.onnx')
VELOCITA = 1.05                 # più di 1 = più lenta
PAUSA_FRASI = 0.45              # secondi fra una frase e l'altra
VW, VH, DPR = 1280, 620, 1.5    # la pagina: 1920x930 nel video
W, H = 1920, 1080               # il video: sotto restano 150 px per i sottotitoli
SFONDO = '1b2833'

CURSORE_JS = r"""
(() => {
  if (window.top !== window) return;
  let [x, y] = JSON.parse(sessionStorage.__cur || '[-60,-60]');
  const put = () => {
    if (!document.documentElement) return;
    let c = document.getElementById('__cur');
    if (!c) {
      c = document.createElement('div'); c.id = '__cur';
      c.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M3 2 L3 19.5 L7.6 15.2 L10.6 22 L13.6 20.7 L10.6 14 L17 13.8 Z" fill="#111" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
      c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;filter:drop-shadow(0 1px 2px rgba(0,0,0,.5))';
      document.documentElement.appendChild(c);
    }
    c.style.transform = `translate(${x-3}px,${y-2}px)`;
  };
  document.addEventListener('mousemove', e => {
    x = e.clientX; y = e.clientY; sessionStorage.__cur = JSON.stringify([x, y]); put();
  }, true);
  document.addEventListener('mousedown', e => {
    const r = document.createElement('div');
    r.style.cssText = `position:fixed;left:${e.clientX-22}px;top:${e.clientY-22}px;width:44px;height:44px;border-radius:50%;border:3px solid #f2a93b;z-index:2147483646;pointer-events:none;transition:transform .45s ease-out,opacity .45s ease-out;transform:scale(.3)`;
    document.documentElement.appendChild(r);
    requestAnimationFrame(() => { r.style.transform = 'scale(1.4)'; r.style.opacity = '0'; });
    setTimeout(() => r.remove(), 600);
  }, true);
  document.addEventListener('DOMContentLoaded', put);
  // niente righe rosse del correttore ortografico
  document.addEventListener('DOMContentLoaded', () => { document.documentElement.spellcheck = false; });
})();
"""

EVIDENZIA_JS = r"""
([b, ms, pad]) => {
  const r = document.createElement('div');
  r.style.cssText = `position:fixed;left:${b.x-pad}px;top:${b.y-pad}px;width:${b.width+2*pad}px;height:${b.height+2*pad}px;border:3px solid #f2a93b;border-radius:8px;box-shadow:0 0 0 4px rgba(242,169,59,.25),0 0 18px rgba(242,169,59,.55);z-index:2147483645;pointer-events:none;opacity:0;transition:opacity .3s`;
  document.documentElement.appendChild(r);
  requestAnimationFrame(() => r.style.opacity = '1');
  setTimeout(() => { r.style.opacity = '0'; setTimeout(() => r.remove(), 400); }, ms);
}
"""


def scheda_html(sopra, titolo, sotto=''):
    """Cartello a tutto schermo, all'inizio e alla fine."""
    return f"""<!doctype html><html lang="it"><meta charset="utf-8">
<link rel="stylesheet" href="/static/vendor/bootstrap-icons/bootstrap-icons.css"><style>
html,body{{margin:0;height:100%;background:#{SFONDO};color:#f3f5f7;overflow:hidden;font-family:Roboto,system-ui,sans-serif}}
#__cur{{display:none!important}}
.w{{height:100%;display:flex;align-items:center;justify-content:center;gap:64px;padding:0 90px;box-sizing:border-box;animation:f .8s ease-out both}}
i{{font-size:150px;color:#7fb0d8;flex:none}}
div div{{max-width:820px}}
.s{{font-size:15px;letter-spacing:.2em;text-transform:uppercase;color:#9fb3c4;margin:0 0 18px}}
h1{{font-weight:500;font-size:50px;line-height:1.15;margin:0 0 20px}}
p{{font-size:24px;line-height:1.5;color:#d5dee6;margin:0}}
@keyframes f{{from{{opacity:0;transform:translateY(8px)}}}}
</style><div class="w"><i class="bi bi-archive"></i><div><p class="s">{sopra}</p><h1>{titolo}</h1><p>{sotto}</p></div></div></html>"""


def durata_wav(percorso):
    with wave.open(str(percorso)) as w:
        return w.getnframes() / w.getframerate()


class Video:
    def __init__(self, nome, sito, uscita, lavoro, prova=False):
        self.nome, self.sito, self.prova = nome, sito, prova
        self.uscita, self.lavoro = Path(uscita), Path(lavoro)
        self.fotogrammi = self.lavoro / 'fotogrammi'
        self.fotogrammi.mkdir(parents=True)
        self.voce = Path.home() / '.cache' / 'archimista-tutorial' / 'voce'  # frasi già sintetizzate
        self.voce.mkdir(parents=True, exist_ok=True)
        self.frames, self.voci, self.cartelli = [], [], {}
        self.numero = 0
        self.mx = self.my = -60

    # --- avvio e chiusura
    async def avvia(self):
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(channel='chromium', args=['--lang=it'], env={**os.environ, 'LANGUAGE': 'it'})
        self.ctx = await self.browser.new_context(
            viewport={'width': VW, 'height': VH}, device_scale_factor=DPR, locale='it-IT')
        self.ctx.set_default_timeout(10000)
        await self.ctx.add_init_script(CURSORE_JS)
        self.page = await self.ctx.new_page()
        self.errori = []
        self.page.on('pageerror', lambda e: self.errori.append(str(e)))

        async def cartello(route):
            await route.fulfill(status=200, content_type='text/html; charset=utf-8',
                                body=self.cartelli[route.request.url.split('__scheda=')[1]])
        await self.page.route('**/*__scheda=*', cartello)
        self.cdp = await self.ctx.new_cdp_session(self.page)

        def arrivato(p):
            f = self.fotogrammi / f'{len(self.frames):06d}.jpg'
            f.write_bytes(base64.b64decode(p['data']))
            self.frames.append((time.time(), f))
            asyncio.ensure_future(self.cdp.send('Page.screencastFrameAck', {'sessionId': p['sessionId']}))
        self.cdp.on('Page.screencastFrame', arrivato)

    async def registra(self):
        if not self.prova:
            await self.cdp.send('Page.startScreencast', {
                'format': 'jpeg', 'quality': 92, 'maxWidth': round(VW * DPR), 'maxHeight': round(VH * DPR)})
            await asyncio.sleep(0.3)
        self.t0 = time.time()

    async def ferma(self):
        await self.pausa(0.3)
        self.fine = time.time()

    async def chiudi(self):
        await self.browser.close()
        await self.pw.stop()

    # --- voce
    async def di(self, *frasi, attendi=True):
        """Pronuncia le frasi da adesso. Una frase è un testo o una coppia (sottotitolo, testo per la voce).
        Con attendi=False torna subito: le azioni che seguono avvengono mentre parla.
        Restituisce l'istante in cui finirà, da passare a fino_a()."""
        t = time.time()
        for frase in frasi:
            sottotitolo, voce = (frase, frase) if isinstance(frase, str) else frase
            if self.prova:
                self.numero += 1
                await self.page.screenshot(path=self.uscita / f'{self.nome}-{self.numero:02d}.png')
                continue
            chiave = hashlib.sha1(f'{VOCE.name}|{VELOCITA}|{voce}'.encode()).hexdigest()[:20]
            wav = self.voce / f'{chiave}.wav'
            if not wav.exists():
                parziale = self.lavoro / wav.name
                processo = await asyncio.create_subprocess_exec(
                    'piper', '-m', str(VOCE), '-f', str(parziale), '--length-scale', str(VELOCITA),
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                await processo.communicate(voce.encode())
                if processo.returncode:
                    raise RuntimeError(f'piper non ha letto: {voce}')
                shutil.move(parziale, wav)
            durata = durata_wav(wav)
            self.voci.append((t, wav, sottotitolo, durata))
            t += durata + PAUSA_FRASI
        if attendi:
            await self.fino_a(t)
        return t

    async def fino_a(self, t):
        if not self.prova:
            await asyncio.sleep(max(0, t - time.time()))

    async def pausa(self, secondi):
        await asyncio.sleep(0.02 if self.prova else secondi)

    # --- pagine
    async def apri(self, percorso):
        await self.page.goto(self.sito + percorso, wait_until='load')

    async def scheda(self, *testi):
        chiave = str(len(self.cartelli))
        self.cartelli[chiave] = scheda_html(*testi)
        await self.apri(f'/?__scheda={chiave}')

    async def accedi(self, utente, password):
        """Accesso prima delle riprese."""
        await self.apri('/login/')
        await self.page.fill('[name=username]', utente)
        await self.page.fill('[name=password]', password)
        await self.page.press('[name=password]', 'Enter')
        await self.page.wait_for_url(lambda url: '/login/' not in url)

    # --- mouse e tastiera
    async def muovi(self, loc, durata=0.8):
        await loc.scroll_into_view_if_needed()
        b = await loc.bounding_box()
        x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
        if self.mx < 0:
            self.mx, self.my = VW * 0.55, VH * 0.6
        x0, y0, passi = self.mx, self.my, 1 if self.prova else max(10, int(durata * 50))
        for i in range(1, passi + 1):
            e = 0.5 - math.cos(math.pi * i / passi) / 2     # partenza e arrivo dolci
            await self.page.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e)
            await self.pausa(durata / passi)
        self.mx, self.my = x, y

    async def clicca(self, loc, durata=0.8, naviga=False):
        """Porta il cursore su loc e clicca; con naviga=True aspetta la pagina nuova."""
        await self.muovi(loc, durata)
        await self.pausa(0.35)
        await self.page.mouse.down()
        await self.pausa(0.08)
        if naviga:
            async with self.page.expect_navigation(wait_until='load'):
                await self.page.mouse.up()
            await self.pausa(0.3)
        else:
            await self.page.mouse.up()

    async def scrivi(self, testo, ritardo=65):
        await self.page.keyboard.type(testo, delay=0 if self.prova else ritardo)

    async def tasto(self, *tasti):
        for tasto in tasti:
            await self.page.keyboard.press(tasto)
            await self.pausa(0.12)

    async def scegli(self, menu, voce):
        """Menu a tendina: il cursore ci va sopra, poi compare la voce scelta (aperto, qui, non si vedrebbe)."""
        await self.muovi(menu)
        await self.pausa(0.5)
        await menu.select_option(label=voce)
        await self.pausa(0.4)

    async def cerca_e_scegli(self, menu, voce):
        """Menu con ricerca (Select2): lo apre e clicca la voce."""
        await self.clicca(menu)
        scelta = self.page.locator('.select2-results__option', has_text=voce).first
        await scelta.wait_for()
        await self.pausa(0.8)
        await self.clicca(scelta, 0.5)

    async def scarica(self, loc):
        """Clicca un pulsante che scarica un file; restituisce il nome del file."""
        async with self.page.expect_download() as scaricato:
            await self.clicca(loc)
        return (await scaricato.value).suggested_filename

    async def allega(self, loc, percorso):
        """Clicca un campo per i file e sceglie percorso (la finestra del sistema, qui, non si vedrebbe)."""
        async with self.page.expect_file_chooser() as finestra:
            await self.clicca(loc)
        await (await finestra.value).set_files(percorso)

    async def scorri(self, loc):
        """Porta loc a metà pagina, con dolcezza."""
        await loc.evaluate("(e, b) => e.scrollIntoView({block: 'center', behavior: b})",
                           'instant' if self.prova else 'smooth')
        await self.pausa(0.9)

    async def evidenzia(self, loc, ms=2500, pad=6):
        await loc.scroll_into_view_if_needed()
        await self.page.evaluate(EVIDENZIA_JS, [await loc.bounding_box(), 10 if self.prova else ms, pad])

    # --- montaggio
    def monta(self):
        prima = max((i for i, (t, _) in enumerate(self.frames) if t <= self.t0), default=0)
        frames = self.frames[prima:]
        righe = []
        for i, (t, f) in enumerate(frames):
            dopo = frames[i + 1][0] if i + 1 < len(frames) else self.fine
            righe.append(f"file '{f}'\nduration {max(dopo - max(t, self.t0), 0.001):.4f}\n")
        righe.append(f"file '{frames[-1][1]}'\n")
        lista = self.lavoro / 'fotogrammi.txt'
        lista.write_text(''.join(righe))
        durata = self.fine - self.t0

        # le frasi, ognuna al suo momento, su una traccia sola
        with wave.open(str(self.voci[0][1])) as w:
            campioni = w.getframerate()
        traccia = bytearray(2 * int((durata + 1) * campioni))
        for t, wav, _, _ in self.voci:
            with wave.open(str(wav)) as w:
                suono = w.readframes(w.getnframes())
            i = 2 * int((t - self.t0) * campioni)
            traccia[i:i + len(suono)] = suono[:max(0, len(traccia) - i)]
        audio = self.lavoro / 'voce.wav'
        with wave.open(str(audio), 'w') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(campioni)
            w.writeframes(bytes(traccia))

        def ora(s, srt=False):
            ms = int(round(max(s, 0) * 1000))
            h, m, s, ms = ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000
            return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}' if srt else f'{h}:{m:02d}:{s:02d}.{ms // 10:02d}'

        ass = [
            '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 0', '',
            '[V4+ Styles]',
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
            'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, '
            'MarginL, MarginR, MarginV, Encoding',
            'Style: S,Roboto,42,&H00F7F5F3,&H00F7F5F3,&H0033281B,&H0033281B,0,0,0,0,100,100,0,0,1,0,0,5,120,120,0,1',
            '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
        srt, alto = [], VH * DPR
        for k, (t, _, testo, lunga) in enumerate(self.voci):
            a = t - self.t0
            b = a + lunga + PAUSA_FRASI * 0.8
            if k + 1 < len(self.voci):
                b = min(b, self.voci[k + 1][0] - self.t0)
            ass.append(f'Dialogue: 0,{ora(a)},{ora(b)},S,,0,0,0,,{{\\pos({W // 2},{alto + (H - alto) / 2:.0f})}}{testo}')
            srt += [str(k + 1), f'{ora(a, True)} --> {ora(b, True)}', testo, '']
        f_ass = self.lavoro / 'sottotitoli.ass'
        f_ass.write_text('\n'.join(ass) + '\n', encoding='utf-8')
        # in una cartella a parte: i lettori caricano da soli un .srt accanto al video, e lo sovrapporrebbero
        (self.uscita / 'sottotitoli').mkdir(exist_ok=True)
        (self.uscita / 'sottotitoli' / f'{self.nome}.srt').write_text('\n'.join(srt), encoding='utf-8-sig')

        mp4 = self.uscita / f'{self.nome}.mp4'
        filtro = (f"[0:v]fps=30,scale={W}:{round(alto)}:flags=lanczos,pad={W}:{H}:0:0:color=0x{SFONDO},"
                  f"subtitles=filename='{f_ass}'[v]")
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                        '-f', 'concat', '-safe', '0', '-i', str(lista), '-i', str(audio),
                        '-filter_complex', filtro, '-map', '[v]', '-map', '1:a',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '1',
                        '-t', f'{durata:.2f}', '-movflags', '+faststart', str(mp4)], check=True)
        return mp4, durata
