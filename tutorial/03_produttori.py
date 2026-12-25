"""Creare un soggetto produttore e collegarlo al complesso."""


def prepara(archivio):
    prepara.fondo = archivio.valdoro().pk


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 3', 'Il soggetto produttore',
                   'Descrivere chi ha formato l’archivio, e collegarlo al complesso')
    await v.registra()
    await v.pausa(0.8)
    await v.di('Il soggetto produttore è chi ha formato l’archivio: un ente, una persona o una famiglia.')

    await v.apri('/')
    fine = await v.di('Si trova nel menu Schede.', attendi=False)
    await v.clicca(p.locator('#navbarDropdownSchede'))
    await v.pausa(0.6)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('link', name='Soggetti produttori'), naviga=True)
    fine = await v.di('L’elenco è ancora vuoto. Creiamo il primo.', attendi=False)
    nuovo = p.get_by_role('link', name='Nuovo soggetto produttore')
    await v.pausa(1.2)
    await v.evidenzia(nuovo, 1500)
    await v.fino_a(fine)
    await v.clicca(nuovo, naviga=True)

    fine = await v.di('Per prima cosa si sceglie il tipo, perché i campi cambiano.',
                      'Il nostro è un ente: compare la denominazione.', attendi=False)
    await v.scegli(p.locator('[name=creator_type]'), 'Ente')
    nome = p.locator('#preferred_name_cf input[name$="name"]').first
    await nome.wait_for()
    await v.fino_a(fine)
    await v.clicca(nome)
    await v.scrivi('Comune di Valdoro')

    fine = await v.di('Nella linguetta Descrizione scriviamo la storia.', attendi=False)
    await v.clicca(p.locator('#description-tab'))
    storia = p.locator('#description .ql-editor').nth(1)
    await storia.wait_for()
    await v.clicca(storia)
    await v.scrivi('Il Comune nasce nel 1861, dall’unione di due borghi vicini.', 40)
    await v.fino_a(fine)
    await v.pausa(0.5)

    fine = await v.di('Nella linguetta Relazioni lo colleghiamo al suo archivio.', attendi=False)
    await v.scorri(p.locator('#relations-tab'))
    await v.clicca(p.locator('#relations-tab'))
    await v.pausa(0.6)
    if not await p.locator('#relations [name="relcreatorfond_set-0-fond"]').count():
        await v.clicca(p.get_by_role('link', name='Aggiungi fondo'))
    await v.fino_a(fine)
    fine = await v.di('Il menu mostra tutti i complessi. Con molti complessi, basta scrivere una parte del nome.',
                      attendi=False)
    await v.cerca_e_scegli(p.locator('[name="relcreatorfond_set-0-fond"] + .select2-container'), 'Comune di Valdoro')
    await v.fino_a(fine)
    fine = await v.di('E salviamo: una volta sola, per tutte le linguette.', attendi=False)
    await v.pausa(0.8)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('button', name='Salva', exact=True), naviga=True)
    if '/creators/' in p.url and p.url.rstrip('/').endswith('creators'):
        await v.clicca(p.locator('table').get_by_role('link', name='Comune di Valdoro'), naviga=True)

    fine = await v.di('Ecco la scheda del produttore. Nelle relazioni c’è il complesso collegato.', attendi=False)
    await v.pausa(1.5)
    await v.clicca(p.locator('#detail-relations-tab'))
    fondo = p.locator('#detail-relations').get_by_role('link', name='Comune di Valdoro')
    await fondo.wait_for()
    await v.pausa(0.4)
    await v.evidenzia(fondo, 2200)
    await v.fino_a(fine)
    await v.clicca(fondo, naviga=True)
    assert p.url.endswith(f'/fonds/{prepara.fondo}/'), p.url

    fine = await v.di('Il collegamento vale nei due sensi: anche il complesso, adesso, ha il suo produttore.', attendi=False)
    linguetta = p.locator('.nav-tabs [data-bs-toggle=tab]', has_text='Relazioni')
    if await linguetta.count():
        await v.clicca(linguetta.first)
        await v.pausa(0.5)
    await v.evidenzia(p.locator('a[href^="/creators/"]', has_text='Comune di Valdoro').first, 2800)
    await v.fino_a(fine)

    await v.scheda('Ricorda', 'Il soggetto conservatore',
                   'È chi conserva l’archivio oggi. Funziona allo stesso modo:<br>Schede, Soggetti conservatori.')
    await v.di('Il soggetto conservatore, cioè chi conserva l’archivio oggi, funziona allo stesso modo.',
               'Nel prossimo video cerchiamo nell’archivio. A presto!')
    await v.pausa(1.2)
