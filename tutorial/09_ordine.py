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
    await v.apri(f'/fonds/{prepara.serie}/units/edit/')
    titoli, numeri = p.locator('[data-field=title]'), p.locator('[data-field=tmp_reference_number]')
    fine = await v.di('Il collaudo della condotta è saltato fuori per ultimo, e ha il numero cinque.',
                      'Ma va al numero due, subito dopo l’acquedotto.', attendi=False)
    await v.pausa(0.8)
    await v.evidenzia(p.locator('#units-table tbody tr').nth(4), 3000, 2)
    await v.pausa(3.6)
    await v.evidenzia(p.locator('#units-table tbody tr').nth(1), 2500, 2)
    await v.fino_a(fine)

    fine = await v.di('Prima gli facciamo posto, con Aumenta di 1: le unità da due a quattro avanzano di un numero.',
                      attendi=False)
    await v.pausa(1.0)
    await v.clicca(p.get_by_role('button', name='Aumenta di 1', exact=True))
    finestra = p.locator('#shift-modal.show')
    await finestra.wait_for()
    await v.clicca(finestra.locator('[name=first]'))
    await v.scrivi('2')
    await v.clicca(finestra.locator('[name=last]'), 0.5)
    await v.scrivi('4')
    await v.fino_a(fine)
    await v.clicca(finestra.get_by_role('button', name='Applica'), naviga=True)

    fine = await v.di('Il due adesso è libero: lo scriviamo al posto del cinque.', attendi=False)
    await v.pausa(0.8)
    await v.clicca(numeri.nth(4))
    await v.tasto('Control+a')
    await v.scrivi('2')
    await v.tasto('Tab')
    await p.locator('td.saved [data-field=tmp_reference_number]').wait_for()
    await v.fino_a(fine)

    fine = await v.di('Infine Riordina, per segnatura provvisoria.', attendi=False)
    await v.clicca(p.get_by_role('button', name='Riordina', exact=True).first)
    finestra = p.locator('#reorder-modal.show')
    await finestra.wait_for()
    await v.scegli(finestra.locator('[name=criterion]').first, 'Segnatura provvisoria - numero')
    await v.fino_a(fine)
    await v.clicca(finestra.get_by_role('button', name='Riordina', exact=True), naviga=True)
    fine = await v.di('Il collaudo è al suo posto, e i numeri sono in fila.', attendi=False)
    await v.evidenzia(p.locator('#units-table tbody tr').nth(1), 2600, 2)
    await v.fino_a(fine)
    assert (await titoli.nth(1).input_value()).strip() == 'Collaudo della condotta'
    assert [await n.input_value() for n in await numeri.all()] == ['1', '2', '3', '4', '5']

    # --- sottounità
    await v.clicca(p.get_by_label('breadcrumb').get_by_role('link', name='Carteggio amministrativo'), naviga=True)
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
                   'Le unità: Riordina e Modifica livello. Le serie: l’Albero.')
    await v.di('Ricorda: per le unità ci sono Riordina e Modifica livello, per le serie c’è l’Albero.', 'A presto!')
    await v.pausa(1.2)
