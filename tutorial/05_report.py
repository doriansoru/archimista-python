"""Inventario in PDF, scelta dei campi, etichette."""


def prepara(archivio):
    prepara.fondo = archivio.valdoro().pk


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 5', 'Stampare l’inventario',
                   'L’anteprima, la scelta dei campi, il PDF e le etichette')
    await v.registra()
    await v.pausa(0.8)
    await v.di('Quando le schede sono pronte, l’inventario si compone da solo.')

    await v.apri(f'/fonds/{prepara.fondo}/')
    inventario = p.get_by_role('link', name='Inventario completo')
    fine = await v.di('Siamo nella scheda del complesso. In fondo ci sono le Azioni: scegliamo l’inventario.', attendi=False)
    await v.pausa(1.2)
    await v.scorri(inventario)
    await v.evidenzia(inventario, 2500)
    await v.fino_a(fine)
    await v.clicca(inventario, naviga=True)

    fine = await v.di('Questa è l’anteprima: il fondo, le serie, e tutte le unità con date e contenuto.', attendi=False)
    await v.pausa(1.5)
    await v.scorri(p.locator('.report').get_by_text('Fiere e mercati').first)
    await v.fino_a(fine)

    impostazioni = p.get_by_role('button', name='Impostazioni report')
    fine = await v.di('Con Impostazioni report si decide che cosa stampare.', attendi=False)
    await v.scorri(impostazioni)
    await v.clicca(impostazioni)
    finestra = p.locator('#report-settings.show')
    await finestra.wait_for()
    await v.fino_a(fine)
    fine = await v.di('C’è una linguetta per ogni tipo di scheda. Apriamo quella delle unità.', attendi=False)
    await v.pausa(1.8)
    await v.clicca(finestra.locator('[data-bs-target="#settings-unit"], [href="#settings-unit"]').first)
    await v.fino_a(fine)
    fine = await v.di('Togliamo la segnatura provvisoria, che serviva solo durante il lavoro.', attendi=False)
    casella = finestra.locator('#settings-unit').get_by_label('Segnatura provvisoria - numero')
    await v.clicca(casella)
    assert not await casella.is_checked()
    await v.fino_a(fine)
    fine = await v.di('Salva e aggiorna rifà l’anteprima, e la scelta resta anche per le prossime volte.', attendi=False)
    salva = finestra.get_by_role('button', name='Salva e aggiorna')
    await v.evidenzia(salva, 2200)
    await v.fino_a(fine)
    await v.clicca(salva, naviga=True)
    assert await p.locator('.report').get_by_text('Segnatura provvisoria').count() == 0

    pdf = p.get_by_role('link', name='Genera PDF')
    fine = await v.di(('Genera PDF scarica il file pronto da stampare.', 'Genera pi di effe scarica il file pronto da stampare.'),
                      ('Genera RTF, invece, dà un documento da ritoccare in Word o LibreOffice.',
                       'Genera erre ti effe, invece, dà un documento da ritoccare in Word o Libre Office.'), attendi=False)
    nome = await v.scarica(pdf)
    assert nome.endswith('.pdf'), nome
    await v.pausa(2.0)
    await v.evidenzia(p.get_by_role('link', name='Genera RTF'), 2500)
    await v.fino_a(fine)

    fine = await v.di('Gli altri elenchi sono nel menu Strumenti, alla voce Report.', attendi=False)
    await v.clicca(p.locator('#navbarDropdownStrumenti'))
    await v.pausa(0.6)
    await v.fino_a(fine)
    await v.clicca(p.locator('.dropdown-menu.show').get_by_role('link', name='Report', exact=True), naviga=True)
    etichette = p.get_by_role('link', name='Etichette unità')
    fine = await v.di('Per ogni complesso ci sono la struttura, la lista delle unità e le etichette.', attendi=False)
    await v.pausa(1.0)
    await v.evidenzia(etichette, 2800)
    await v.fino_a(fine)
    await v.clicca(etichette, naviga=True)
    fine = await v.di('Le etichette si stampano, si ritagliano, e si incollano su buste e fascicoli.', attendi=False)
    await v.pausa(0.8)
    await v.scorri(p.locator('.report'))
    await v.fino_a(fine)

    await v.scheda('Ricorda', 'I report', 'L’anteprima mostra solo le prime 100 unità negli elenchi:<br>i file le contengono sempre tutte.')
    await v.di('Negli elenchi lunghi l’anteprima mostra solo le prime cento unità: i file le contengono sempre tutte.',
               'A presto!')
    await v.pausa(1.2)
