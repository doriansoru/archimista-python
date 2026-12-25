"""Schedare in tabella: aggiungere più unità, i titoli, le date, il riordino."""

UNITA = [
    ('Manutenzione delle strade', '1912'),
    ('Acquedotto comunale', '1898'),
    ('Scuole elementari', '1905'),
    ('Fiere e mercati', '1901'),
]


def prepara(archivio):
    fondo = archivio.complesso('Comune di Valdoro', 'fondo')
    prepara.serie = archivio.complesso('Carteggio amministrativo', 'serie', fondo).pk


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 2', 'Schedare in tabella',
                   'Il modo più veloce per inserire molte unità di seguito')
    await v.registra()
    await v.pausa(0.8)
    await v.di('Quando le unità da schedare sono molte, la tabella è il modo più veloce.')

    await v.apri(f'/fonds/{prepara.serie}/')
    tabella = p.locator('a[href$="/units/edit/"]')
    await v.scorri(tabella)
    fine = await v.di('Siamo nella scheda di una serie. Sotto i dati c’è il pulsante Tabella.', attendi=False)
    await v.pausa(2.2)
    await v.evidenzia(tabella, 2000)
    await v.fino_a(fine)
    await v.clicca(tabella, naviga=True)

    # --- aggiungere
    fine = await v.di('La serie è ancora vuota. Clicca su Aggiungi unità.', attendi=False)
    await v.pausa(1.8)
    await v.clicca(p.get_by_role('button', name='+ Aggiungi unità'))
    finestra = p.locator('#add-modal.show')
    await finestra.wait_for()
    await v.fino_a(fine)
    fine = await v.di('Ne creiamo quattro in una volta, con lo stesso titolo: lo cambieremo subito dopo.', attendi=False)
    await v.clicca(finestra.locator('[name=count]'))
    await v.tasto('Control+a')
    await v.scrivi('4')
    await v.clicca(finestra.locator('[name=title]'), 0.5)
    await v.scrivi('Fascicolo')
    await v.fino_a(fine)
    fine = await v.di('La segnatura provvisoria parte da uno, e prosegue da sola.', attendi=False)
    await v.clicca(finestra.locator('[name=number]'))
    await v.scrivi('1')
    await v.fino_a(fine)
    await v.clicca(finestra.get_by_role('button', name='Aggiungi', exact=True), naviga=True)

    # --- titoli
    titoli = p.locator('[data-field=title]')
    fine = await v.di('Ora i titoli. Clicca nella prima cella e scrivi.',
                      'Con Invio si passa alla riga sotto, e la cella appena lasciata si salva da sola.', attendi=False)
    await v.clicca(titoli.first)
    await v.tasto('Control+a')
    for titolo, _ in UNITA:
        await v.scrivi(titolo, 55)
        await v.tasto('Enter')
        await v.pausa(0.3)
    await p.locator('td.saved [data-field=title]').nth(len(UNITA) - 1).wait_for()
    await v.fino_a(fine)
    await v.di('Il colore verde dice che la cella è salvata.')

    # --- date
    fine = await v.di('Per le date, clicca sulla cella degli estremi cronologici.', attendi=False)
    await v.pausa(1.5)
    await v.clicca(p.locator('.date-cell').first)
    anno = p.locator('#dates-modal.show [name$="-0-start_date_from_year"]')
    await anno.wait_for()
    await v.fino_a(fine)
    fine = await v.di('Scrivi l’anno, poi Salva e passa alla successiva: si apre subito la data dell’unità dopo.',
                      attendi=False)
    for n, (titolo, data) in enumerate(UNITA):
        await p.locator('#dates-body', has_text=titolo).wait_for()
        await v.pausa(0.5)
        await v.clicca(anno, 0.5)
        await v.scrivi(data, 120)
        if n == 0:
            await v.fino_a(fine)
            await v.evidenzia(p.locator('#dates-next'), 1500)
            await v.pausa(1.0)
        if n == 1:
            fine = await v.di('L’estremo finale è uguale a quello iniziale, finché non togli la spunta.', attendi=False)
        await v.clicca(p.locator('#dates-next'), 0.5)
    await p.locator('#dates-modal').wait_for(state='hidden')
    await v.fino_a(fine)

    # --- riordino
    fine = await v.di('Le date non sono in ordine. Con Riordina si sistemano in un momento.', attendi=False)
    await v.pausa(2.4)
    await v.clicca(p.get_by_role('button', name='Riordina', exact=True).first)
    finestra = p.locator('#reorder-modal.show')
    await finestra.wait_for()
    await v.fino_a(fine)
    fine = await v.di('Scegliamo la data iniziale, in ordine crescente.', attendi=False)
    await v.scegli(finestra.locator('[name=criterion]').first, 'Data iniziale')
    await v.fino_a(fine)
    await v.clicca(finestra.get_by_role('button', name='Riordina', exact=True), naviga=True)
    fine = await v.di('Ecco fatto: dalla più antica alla più recente. È cambiato solo l’ordine, non le schede.',
                      attendi=False)
    await v.evidenzia(p.locator('#units-table'), 3500, 2)
    await v.fino_a(fine)
    ordine = [await t.input_value() for t in await p.locator('[data-field=title]').all()]
    attesi = [t.strip() for t, _ in sorted(UNITA, key=lambda u: u[1])]
    assert [t.strip() for t in ordine] == attesi, ordine

    fine = await v.di('Il numero a sinistra apre la scheda completa, per i dati che non stanno in tabella.', attendi=False)
    await v.pausa(0.6)
    await v.evidenzia(p.locator('#units-table tbody tr').first.locator('td').nth(1), 2800, 2)
    await v.fino_a(fine)

    await v.scheda('Ricorda', 'In tabella',
                   'Invio: riga sotto. Maiusc+Invio: a capo. Esc: rimette il testo com’era.<br>'
                   'Il pulsante Colonne sceglie quali campi vedere.')
    await v.di('Ricorda: Invio passa alla riga sotto, ed Esc rimette il testo com’era.',
               'Con il pulsante Colonne scegli quali campi vedere. A presto!')
    await v.pausa(1.2)
