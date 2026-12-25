"""Ricerca veloce e ricerca avanzata."""


def prepara(archivio):
    archivio.valdoro()


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 4', 'Cercare nell’archivio', 'La ricerca veloce e quella avanzata')
    await v.registra()
    await v.pausa(0.8)
    await v.di('Per ritrovare una scheda ci sono due modi: la ricerca veloce e quella avanzata.')

    await v.apri('/')
    casella = p.locator('nav [name=q]')
    fine = await v.di('La casella in alto cerca in tutto l’archivio.',
                      'Maiuscole e accenti non contano: scriviamo «societa», senza accento.', attendi=False)
    await v.evidenzia(casella, 2200)
    await v.pausa(2.6)
    await v.clicca(casella)
    await v.scrivi('societa', 110)
    await v.fino_a(fine)
    await v.clicca(p.locator('nav').get_by_role('button', name='Cerca'), naviga=True)
    trovata = p.locator('.list-group-item', has_text='Società operaia').first
    fine = await v.di('Trova la Società operaia. I risultati sono divisi per tipo di scheda, e un clic la apre.', attendi=False)
    await v.pausa(0.5)
    await v.evidenzia(trovata, 3000, 2)
    await v.fino_a(fine)

    fine = await v.di('Quando i risultati sono troppi, c’è la ricerca avanzata, nel menu Strumenti.', attendi=False)
    await v.pausa(1.6)
    await v.clicca(p.locator('#navbarDropdownStrumenti'))
    await v.pausa(0.6)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('link', name='Ricerca avanzata'), naviga=True)

    fine = await v.di('Cerchiamo «strada», in tutto l’archivio.', attendi=False)
    await v.clicca(p.locator('#q'))
    await v.scrivi('strad', 110)
    await v.fino_a(fine)
    fine = await v.di('Basta una parte della parola: con «strad» trova sia strada, sia strade.', attendi=False)
    await v.pausa(2.0)
    invia = p.locator('form.row').get_by_role('button', name='Cerca')
    await v.fino_a(fine)
    await v.clicca(invia, naviga=True)
    risultati = p.locator('#search-results')
    await v.scorri(risultati)
    fine = await v.di('Se la parola non è solo nel titolo, a destra si legge in quale campo si trova.', attendi=False)
    await v.evidenzia(risultati, 3000, 2)
    await v.fino_a(fine)
    assert await risultati.locator('tbody tr').count() == 2

    fondo = p.locator('#fond_id')
    await v.scorri(fondo)
    fine = await v.di('Adesso restringiamo a una serie sola: il Carteggio amministrativo.',
                      'Scegliendo un complesso si cerca anche in tutto quello che contiene.', attendi=False)
    valore = await fondo.locator('option', has_text='Carteggio').get_attribute('value')
    await v.muovi(fondo)
    await v.pausa(0.5)
    await fondo.select_option(value=valore)
    await v.fino_a(fine)
    await v.clicca(p.locator('form.row').get_by_role('button', name='Cerca'), naviga=True)
    await v.scorri(p.locator('#search-results'))
    assert await p.locator('#search-results tbody tr').count() == 1
    fine = await v.di('Resta una scheda. I numeri qui sopra dicono quante ce ne sono per ogni tipo.', attendi=False)
    await v.pausa(1.2)
    await v.evidenzia(p.locator('#search-counts'), 2600, 2)
    await v.fino_a(fine)

    await v.scheda('Ricorda', 'Ricerca avanzata',
                   'Si può cercare la frase esatta, o in un campo solo.<br>'
                   'Il testo può restare vuoto: con un filtro si ha l’elenco completo.')
    await v.di('Si può cercare anche la frase esatta, o in un campo solo.',
               'E il testo può restare vuoto: con un filtro si ottiene l’elenco completo. A presto!')
    await v.pausa(1.2)
