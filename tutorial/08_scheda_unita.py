"""La scheda completa di un'unità: i campi in più, un'immagine allegata, scorrere le unità, duplicare."""

from pathlib import Path

FILE = 'profilo-della-condotta.jpg'


def disegna(percorso):
    """Una tavola inventata da allegare: il profilo della condotta."""
    from PIL import Image, ImageDraw, ImageFont
    inchiostro, seppia = '#3d3222', '#8a6f45'
    tavola = Image.new('RGB', (1200, 800), '#efe4c8')
    d = ImageDraw.Draw(tavola)
    d.rectangle((40, 40, 1160, 760), outline=inchiostro, width=4)
    d.rectangle((52, 52, 1148, 748), outline=inchiostro, width=1)
    d.text((600, 110), 'COMUNE DI VALDORO', font=ImageFont.load_default(44), fill=inchiostro, anchor='mm')
    d.text((600, 165), 'Acquedotto. Profilo della condotta, 1898', font=ImageFont.load_default(30), fill=inchiostro, anchor='mm')
    terreno = [(130, 290), (270, 330), (420, 410), (560, 400), (700, 480), (860, 540), (1070, 560)]
    d.line(terreno, fill=inchiostro, width=5, joint='curve')
    d.line([(x, y + 40) for x, y in terreno], fill='#3f6f94', width=7, joint='curve')
    for x, y in terreno:
        d.line((x, y, x, 660), fill=seppia, width=1)
    d.line((130, 660, 1070, 660), fill=inchiostro, width=3)
    d.text((130, 255), 'Sorgente', font=ImageFont.load_default(26), fill=inchiostro, anchor='mm')
    d.text((1070, 520), 'Paese', font=ImageFont.load_default(26), fill=inchiostro, anchor='mm')
    d.text((600, 700), 'Scala 1:2000', font=ImageFont.load_default(24), fill=inchiostro, anchor='mm')
    tavola.save(percorso, quality=90)


def prepara(archivio):
    from django.conf import settings
    from archimista_python.archive.models import Fond
    archivio.valdoro()
    prepara.serie = Fond.objects.get(name='Carteggio amministrativo').pk
    prepara.file = Path(settings.MEDIA_ROOT).parent / FILE
    disegna(prepara.file)


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 8', 'La scheda di un’unità',
                   'I dati che non stanno in tabella, le immagini, le copie')
    await v.registra()
    await v.pausa(0.8)
    await v.di('La tabella serve a fare presto. La scheda completa serve a dire tutto il resto.')

    # --- dalla tabella alla scheda
    await v.apri(f'/fonds/{prepara.serie}/units/edit/')
    fine = await v.di('Dalla tabella, un clic sul numero apre la scheda dell’unità.', attendi=False)
    await v.pausa(1.4)
    numero = p.locator('#units-table tbody tr').first.locator('a')
    await v.evidenzia(numero, 1500)
    await v.fino_a(fine)
    await v.clicca(numero, naviga=True)

    fine = await v.di('Le linguette sono sei. Apriamo Descrizione fisica.', attendi=False)
    await v.evidenzia(p.locator('#unitTabs'), 2200, 2)
    await v.pausa(2.0)
    await v.clicca(p.locator('#physical-tab'))
    await v.fino_a(fine)

    fine = await v.di('Il supporto si sceglie dall’elenco, oppure si scrive.', attendi=False)
    await v.clicca(p.locator('#id_unit_medium'))
    await v.scrivi('carta', 110)
    await v.fino_a(fine)
    fine = await v.di('Più in basso c’è lo stato di conservazione.', attendi=False)
    stato = p.locator('[name=preservation_term]')
    await v.scorri(stato)
    await v.scegli(stato, 'Buono')
    await v.fino_a(fine)
    fine = await v.di('Salviamo. La scheda resta aperta, e accanto al pulsante si legge l’ora.', attendi=False)
    await v.pausa(0.8)
    await v.clicca(p.get_by_role('button', name='Salva unità'), naviga=True)
    await v.evidenzia(p.locator('#saved-at'), 1800)
    await v.fino_a(fine)
    fine = await v.di('Da qui, Precedente e Successiva aprono le altre unità. Con Chiudi si torna alla serie.', attendi=False)
    await v.evidenzia(p.locator('.form-actions nav'), 2200)
    await v.pausa(2.6)
    await v.clicca(p.get_by_role('link', name='Chiudi'), naviga=True)
    await v.fino_a(fine)

    # --- oggetti digitali
    unita = p.get_by_role('link', name='Acquedotto comunale', exact=True)
    fine = await v.di('Adesso alleghiamo un’immagine. Un clic sul titolo mostra la scheda.', attendi=False)
    await v.scorri(unita)
    await v.pausa(1.2)
    await v.clicca(unita, naviga=True)
    await v.fino_a(fine)
    fine = await v.di('A destra ci sono gli Oggetti digitali.', attendi=False)
    oggetti = p.locator('.col-md-2 a', has_text='Oggetti digitali')
    await v.evidenzia(oggetti, 1800)
    await v.fino_a(fine)
    await v.clicca(oggetti, naviga=True)
    await v.clicca(p.get_by_role('link', name='Nuovo oggetto digitale'), naviga=True)
    fine = await v.di('Diamo un titolo all’immagine, e scegliamo il file.', attendi=False)
    await v.clicca(p.locator('[name=title]'))
    await v.scrivi('Profilo della condotta', 50)
    await v.allega(p.locator('[name=asset_file]'), str(prepara.file))
    await v.fino_a(fine)
    fine = await v.di(('Vanno bene immagini JPEG e PNG, PDF e video MP4, fino a 8 megabyte.',
                       'Vanno bene immagini gèi peg e pi enne gi, pi di effe, e video emme pi quattro, fino a otto megabàit.'),
                      attendi=False)
    crea = p.get_by_role('button', name='Crea oggetto digitale')
    await v.scorri(crea)
    await v.fino_a(fine)
    await v.clicca(crea, naviga=True)
    immagine = p.locator('.card img').first
    await immagine.wait_for()
    assert await immagine.evaluate('i => i.decode().then(() => i.naturalWidth > 0)'), 'La miniatura non si vede'
    fine = await v.di('Ecco l’immagine, collegata alla sua unità. Se ne possono aggiungere altre.', attendi=False)
    await v.evidenzia(p.locator('.card .card').first, 2600, 2)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('link', name='Torna a'), naviga=True)

    # --- scorrere
    fine = await v.di('Anche qui, con Successiva si passa all’unità dopo, senza tornare all’elenco.', attendi=False)
    await v.evidenzia(p.locator('#next-unit'), 1500)
    await v.pausa(1.5)
    await v.clicca(p.locator('#next-unit'), naviga=True)
    await v.fino_a(fine)

    # --- duplicare
    fine = await v.di('Se la prossima scheda è quasi uguale a questa, conviene partire da una copia: Duplica.', attendi=False)
    duplica = p.get_by_role('link', name='Duplica')
    await v.evidenzia(duplica, 2500)
    await v.fino_a(fine)
    await v.clicca(duplica, naviga=True)
    fine = await v.di('Si cambia quello che la distingue: qui il titolo e la segnatura.',
                      'Finché la segnatura è già usata, un avviso lo ricorda.', attendi=False)
    await v.clicca(p.locator('[name=title]'))
    await v.tasto('Control+a')
    await v.scrivi('Fiere e mercati: contabilità', 55)
    definitiva = p.locator('[name=reference_number]')
    await v.pausa(1.0)
    await v.evidenzia(p.locator('#final-used'), 2500)
    await v.fino_a(fine)
    await v.clicca(definitiva)
    await v.tasto('Control+a')
    await v.scrivi('b. 2, fasc. 5', 80)
    await p.locator('#final-used').wait_for(state='hidden')
    provvisoria = p.locator('[name=tmp_reference_number]')
    await v.clicca(provvisoria, 0.5)
    await v.tasto('Control+a')
    await v.scrivi('5')
    await v.pausa(0.5)
    await v.clicca(p.get_by_role('button', name='Crea la copia'), naviga=True)
    fine = await v.di('La copia si apre subito in modifica, con date e contenuto già scritti.',
                      'Si corregge quello che cambia, e si salva.', attendi=False)
    await v.evidenzia(p.locator('.alert-success').first, 2600, 2)
    await v.pausa(2.8)
    await v.scorri(p.locator('[name=reference_number]').first)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('button', name='Salva unità'), naviga=True)
    await v.clicca(p.get_by_role('link', name='Chiudi'), naviga=True)
    copia = p.get_by_role('link', name='Fiere e mercati: contabilità', exact=True)
    await v.scorri(copia)
    await v.pausa(1.0)

    await v.scheda('Ricorda', 'Le immagini non si copiano',
                   'Duplica copia i dati della scheda. Gli oggetti digitali restano solo sull’originale.')
    await v.di('Ricorda: la copia non prende le immagini, che ritraggono proprio l’originale.',
               'Nel prossimo video mettiamo in ordine unità e serie. A presto!')
    await v.pausa(1.2)
