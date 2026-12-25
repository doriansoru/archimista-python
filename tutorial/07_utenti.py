"""Aggiungere un utente, il primo accesso, disattivarlo."""


def prepara(archivio):
    archivio.valdoro()


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 7', 'Gli utenti', 'Dare l’accesso a un’altra persona, con il ruolo giusto')
    await v.registra()
    await v.pausa(0.8)
    await v.di('Se all’archivio lavorano più persone, ognuna deve avere il suo utente.')

    await v.apri('/')
    fine = await v.di('Gli utenti li gestisce l’amministratore, dal menu con il suo nome.', attendi=False)
    await v.pausa(1.4)
    await v.clicca(p.locator('#navbarDropdownUtente'))
    await v.pausa(0.6)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('link', name='Utenti', exact=True), naviga=True)
    fine = await v.di('I ruoli sono tre. Chi è in sola lettura consulta, esporta e stampa.',
                      'Il redattore può anche schedare. L’amministratore gestisce pure gli utenti.', attendi=False)
    await v.pausa(0.6)
    await v.evidenzia(p.locator('.small.text-muted', has_text='Sola lettura').last, 6500, 4)
    await v.fino_a(fine)

    nuovo = p.get_by_role('link', name='Nuovo utente')
    fine = await v.di('Aggiungiamo un redattore.', attendi=False)
    await v.fino_a(fine)
    await v.clicca(nuovo, naviga=True)
    fine = await v.di('Bastano il nome utente e il ruolo.', attendi=False)
    await v.clicca(p.locator('[name=username]'))
    await v.scrivi('luca')
    await v.scegli(p.locator('[name=role]'), 'Redattore')
    await v.fino_a(fine)
    await v.clicca(p.locator('#user-form').get_by_role('button', name='Salva'), naviga=True)

    password = p.locator('#temporary-password')
    await password.wait_for()
    fine = await v.di('Il programma crea una password temporanea. Annotala subito: non si vedrà più.',
                      'Al primo accesso, chi la riceve dovrà cambiarla.', attendi=False)
    await v.pausa(0.8)
    await v.evidenzia(password, 4500)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('link', name='Torna agli utenti'), naviga=True)

    modifica = p.locator('tr', has_text='luca').get_by_role('link', name='Modifica')
    fine = await v.di('Con Modifica si cambia il ruolo, o si genera una password nuova se è stata dimenticata.', attendi=False)
    await v.pausa(1.0)
    await v.clicca(modifica, naviga=True)
    rigenera = p.get_by_role('button', name='Genera nuova password')
    await v.scorri(rigenera)
    await v.evidenzia(rigenera, 2200)
    await v.fino_a(fine)
    attivo = p.locator('[name=is_active]')
    fine = await v.di('Quando qualcuno non lavora più all’archivio, si toglie la spunta Attivo.',
                      'Non potrà più entrare, ma le sue schede restano.', attendi=False)
    await v.scorri(attivo)
    await v.clicca(attivo)
    await v.fino_a(fine)
    await v.clicca(p.locator('#user-form').get_by_role('button', name='Salva'), naviga=True)
    riga = p.locator('tr', has_text='luca')
    assert 'Non attivo' in await riga.inner_text()
    fine = await v.di('Nell’elenco, adesso, risulta non attivo.', attendi=False)
    await v.evidenzia(riga, 2200, 2)
    await v.fino_a(fine)

    await v.scheda('Ricorda', 'Un utente per persona',
                   'Così ogni scheda registra chi l’ha creata e chi l’ha modificata.')
    await v.di('Con un utente per persona, ogni scheda registra chi l’ha creata e chi l’ha modificata. A presto!')
    await v.pausa(1.2)
