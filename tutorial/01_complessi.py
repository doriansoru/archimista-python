"""Entrare, creare un complesso archivistico e una serie, vederli nell'albero."""


def prepara(archivio):
    """Si parte da un archivio vuoto."""


async def gira(v, archivio):
    p = v.page
    await v.scheda('Archimista · Tutorial 1', 'Il primo complesso archivistico',
                   'Entrare, creare un fondo e una serie, vedere la struttura')
    await v.registra()
    await v.pausa(0.8)
    await v.di('In questo video creiamo il primo complesso archivistico, con una serie al suo interno.')

    await v.apri('/login/')
    fine = await v.di('Si entra con nome utente e password.', attendi=False)
    await v.clicca(p.locator('[name=username]'))
    await v.scrivi(archivio.UTENTE)
    await v.clicca(p.locator('[name=password]'), 0.5)
    await v.scrivi(archivio.PASSWORD)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('button', name='Accedi'), naviga=True)

    fine = await v.di('La prima pagina è l’elenco dei complessi archivistici. Per ora è vuoto.',
                      'Clicca su Nuovo complesso.', attendi=False)
    nuovo = p.get_by_role('link', name='Nuovo complesso')
    await v.pausa(4.5)
    await v.evidenzia(nuovo, 1800)
    await v.fino_a(fine)
    await v.clicca(nuovo, naviga=True)

    fine = await v.di('La scheda ha più linguette. All’inizio basta la prima: Descrizione.', attendi=False)
    await v.pausa(0.8)
    await v.evidenzia(p.locator('.nav-tabs').first, 2500, 2)
    await v.fino_a(fine)
    fine = await v.di('L’unico campo obbligatorio è la denominazione, segnata con l’asterisco.', attendi=False)
    await v.clicca(p.locator('[name=name]'))
    await v.scrivi('Comune di Valdoro')
    await v.fino_a(fine)
    fine = await v.di('Poi scegliamo la tipologia: è un fondo.', attendi=False)
    await v.scegli(p.locator('[name=fond_type_term]'), 'Fondo')
    await v.fino_a(fine)

    inizio = p.locator('[name$="-0-start_date_from_year"]')
    await v.scorri(inizio)
    fine = await v.di('Più in basso ci sono gli estremi cronologici.',
                      'Basta l’anno: mese e giorno si possono lasciare vuoti.', attendi=False)
    await v.clicca(inizio)
    await v.scrivi('1861', 150)
    ultimo = p.locator('[name$="-0-end_date_from_year"]')
    await v.scorri(ultimo)
    await v.clicca(ultimo)
    await v.scrivi('1950', 150)
    await v.fino_a(fine)

    salva = p.get_by_role('button', name='Salva fondo')
    fine = await v.di('Il pulsante per salvare è sempre visibile in basso, e salva tutte le linguette insieme.',
                      attendi=False)
    await v.pausa(0.6)
    await v.evidenzia(salva, 3000)
    await v.fino_a(fine)
    await v.clicca(salva, naviga=True)

    serie = p.get_by_role('link', name='Aggiungi serie')
    fine = await v.di('Ecco la scheda del fondo. Ora aggiungiamo una serie, con questo pulsante.', attendi=False)
    await v.pausa(2.6)
    await v.evidenzia(serie, 2200)
    await v.fino_a(fine)
    await v.clicca(serie, naviga=True)

    fine = await v.di('Il fondo padre è già compilato: la serie starà dentro il Comune di Valdoro.', attendi=False)
    await v.pausa(0.5)
    await v.evidenzia(p.locator('.select2-container').first, 3000, 4)
    await v.fino_a(fine)
    fine = await v.di('Scriviamo la denominazione, scegliamo la tipologia, e salviamo.', attendi=False)
    await v.clicca(p.locator('[name=name]'))
    await v.scrivi('Carteggio amministrativo')
    await v.scegli(p.locator('[name=fond_type_term]'), 'Serie')
    await v.fino_a(fine)
    await v.clicca(salva, naviga=True)

    fine = await v.di('Il percorso in alto dice sempre dove ti trovi, e serve per tornare indietro.', attendi=False)
    percorso = p.get_by_label('breadcrumb')
    await v.evidenzia(percorso, 2800, 2)
    await v.fino_a(fine)
    await v.clicca(percorso.get_by_role('link', name='Comune di Valdoro'), naviga=True)
    livelli = p.locator('#serie-sottofondi')
    await v.scorri(livelli)
    fine = await v.di('Nella scheda del fondo, sotto i dati, adesso c’è la serie.', attendi=False)
    await v.evidenzia(p.get_by_role('link', name='Carteggio amministrativo'), 2500)
    await v.fino_a(fine)

    fine = await v.di('Per vedere tutta la struttura c’è la pagina Albero.', attendi=False)
    await v.clicca(p.get_by_role('link', name='Albero', exact=True), naviga=True)
    fondo = p.locator('.jstree-node', has_text='Comune di Valdoro').first
    await fondo.wait_for()
    await v.clicca(fondo.locator('.jstree-ocl').first)
    await p.locator('.jstree-anchor', has_text='Carteggio').wait_for()
    await v.fino_a(fine)
    await v.di('Da qui i livelli si possono anche rinominare, e spostare trascinandoli.')

    await v.scheda('Ricorda', 'In ogni pagina c’è un aiuto',
                   'Premi F1, oppure il punto interrogativo in alto a destra.<br><br>Nel prossimo video: schedare in tabella.')
    await v.di(('Se hai un dubbio, premi F1: il manuale si apre alla parte che riguarda la pagina in cui sei.',
                'Se hai un dubbio, premi effe uno: il manuale si apre alla parte che riguarda la pagina in cui sei.'),
               'Nel prossimo video schediamo le unità, in tabella. A presto!')
    await v.pausa(1.2)
