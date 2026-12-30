"""Mettere ordine: far posto a un'unità, le sottounità, spostare una serie nell'albero."""


def prepara(archivio):
    from archimista_python.archive.models import Fond, Unit
    comune = archivio.valdoro()
    carteggio = Fond.objects.get(name='Carteggio amministrativo')
    prepara.serie = carteggio.pk
    # arrivata per ultima, ma va subito dopo l'Acquedotto
    archivio.unita(carteggio, 'Collaudo della condotta', 1899, 'Verbale di collaudo, con le misure di portata.', 1)
    # segnature definitive ancora da dare: qui si lavora con le provvisorie
    Unit.objects.filter(fond=carteggio).update(reference_number=None, folder_number=None, file_number=None)
    mandati = archivio.complesso('Mandati di pagamento', 'serie', comune)
    archivio.unita(mandati, 'Mandati del 1899', 1899, 'Mandati numerati, con le ricevute.', 4)


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 9', 'Mettere ordine',
                   'Far posto a un’unità, le sottounità, spostare una serie')
    await v.registra()
    await v.pausa(0.8)
    await v.di('Mentre si scheda, l’ordine cambia. Vediamo come sistemarlo senza riscrivere niente.')

    # --- far posto
    await v.apri(f'/fonds/{prepara.serie}/')
    righe = p.locator('.list-group-item', has=p.locator('.unit-checkbox'))
    fine = await v.di('Il collaudo della condotta è saltato fuori per ultimo, e ha il numero cinque.',
                      'Ma va al numero due, subito dopo l’acquedotto.', attendi=False)
    await v.scorri(righe.nth(4))
    await v.pausa(0.8)
    await v.evidenzia(righe.nth(4), 3000, 2)
    await v.pausa(3.6)
    await v.evidenzia(righe.nth(1), 2500, 2)
    await v.fino_a(fine)

    fine = await v.di('Il pulsante giusto è Fai posto.', attendi=False)
    await v.clicca(p.get_by_role('link', name='Fai posto'), naviga=True)
    await v.fino_a(fine)
    fine = await v.di('Scegliamo l’unità da spostare, e subito dopo quale deve andare: l’acquedotto.', attendi=False)
    await v.pausa(0.8)
    await v.scegli(p.locator('#room-unit'), '5 – Collaudo della condotta')
    await v.scegli(p.locator('#room-after'), '1 – Acquedotto comunale')
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('button', name='Anteprima'), naviga=True)

    anteprima = p.locator('#room-preview')
    fine = await v.di('L’anteprima mostra che cosa cambierebbe: il cinque diventa due, e le altre avanzano di un numero.',
                      'Per ora non è cambiato niente.', attendi=False)
    await v.scorri(anteprima)
    await v.evidenzia(anteprima.locator('tbody'), 3500, 2)
    await v.fino_a(fine)
    fine = await v.di('Va bene così: Applica.', attendi=False)
    await v.clicca(anteprima.get_by_role('button', name='Applica'), naviga=True)
    await v.fino_a(fine)
    fine = await v.di('Il collaudo è al suo posto, e i numeri sono in fila.', attendi=False)
    await v.scorri(righe.nth(1))
    await v.evidenzia(righe.nth(1), 2600, 2)
    await v.fino_a(fine)
    assert 'Collaudo della condotta' in await righe.nth(1).inner_text()
    assert [t.split('provv.')[1].split()[0] for t in await righe.all_inner_texts()] == ['1', '2', '3', '4', '5']

    # --- sottounità
    collaudo = p.get_by_role('link', name='Collaudo della condotta', exact=True)
    fine = await v.di('Il collaudo, però, sta proprio dentro il fascicolo dell’acquedotto. Facciamone una sottounità.',
                      attendi=False)
    await v.scorri(collaudo)
    await v.pausa(2.0)
    await v.clicca(collaudo, naviga=True)
    await v.fino_a(fine)
    livello = p.get_by_role('link', name='Modifica livello')
    fine = await v.di('Nella sua scheda c’è Modifica livello.', attendi=False)
    await v.evidenzia(livello, 1600)
    await v.fino_a(fine)
    await v.clicca(livello, naviga=True)
    fine = await v.di('Scegliamo Sottounità, e poi l’unità che la conterrà.', attendi=False)
    await v.clicca(p.locator('#move_down'))
    await v.pausa(0.8)
    await v.clicca(p.get_by_label('Acquedotto comunale'))
    await v.fino_a(fine)
    await v.clicca(p.locator('#confirm-move'), naviga=True)
    percorso = p.get_by_label('breadcrumb')
    assert 'Acquedotto comunale' in await percorso.inner_text()
    fine = await v.di('Il percorso in alto lo conferma: adesso sta dentro l’Acquedotto comunale.', attendi=False)
    await v.evidenzia(percorso, 2800, 2)
    await v.fino_a(fine)

    # --- albero
    fine = await v.di('Restano le serie: quelle si spostano nell’Albero.', attendi=False)
    await v.pausa(0.8)
    await v.clicca(p.locator('nav').get_by_role('link', name='Albero', exact=True).first, naviga=True)

    def nodo(nome):
        return p.locator('.jstree-anchor', has_text=nome).first
    await nodo('Comune di Valdoro').wait_for()
    if not await nodo('Mandati di pagamento').is_visible():
        await v.clicca(p.locator('.jstree-ocl').first)
    await nodo('Mandati di pagamento').wait_for()
    await v.fino_a(fine)
    fine = await v.di('I mandati di pagamento fanno parte della contabilità.',
                      'Si trascina la serie sopra quella che la conterrà, e si lascia.', attendi=False)
    await v.pausa(2.4)
    await v.muovi(nodo('Mandati di pagamento'))
    await v.pausa(0.5)
    await p.mouse.down()
    await v.muovi(nodo('Contabilità'), 1.8)
    await v.pausa(0.8)
    await p.mouse.up()
    await p.locator('#tree-status', has_text='spostato con successo').wait_for()
    await v.fino_a(fine)

    contabilita = p.locator('.jstree-node', has=p.locator('> .jstree-anchor', has_text='Contabilità')).last
    if not await contabilita.locator('.jstree-anchor', has_text='Mandati di pagamento').is_visible():
        await v.clicca(contabilita.locator('> .jstree-ocl'))
    dentro = contabilita.locator('.jstree-anchor', has_text='Mandati di pagamento')
    await dentro.wait_for()
    fine = await v.di('Ecco i mandati dentro la contabilità, con tutte le loro unità.', attendi=False)
    await v.evidenzia(dentro, 2600)
    await v.fino_a(fine)

    await v.scheda('Ricorda', 'Ognuno ha il suo strumento',
                   'Le unità: Fai posto e Modifica livello. Le serie: l’Albero.')
    await v.di('Ricorda: per le unità ci sono Fai posto e Modifica livello, per le serie c’è l’Albero.', 'A presto!')
    await v.pausa(1.2)
