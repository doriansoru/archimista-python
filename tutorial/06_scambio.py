"""Esportare un complesso, importarne uno ricevuto, annullare l'import."""

from pathlib import Path

FILE = 'congregazione-di-carita.aef'


def prepara(archivio):
    """L'archivio di Valdoro, e un file AEF che sembra arrivare da un altro Archimista."""
    from django.conf import settings
    from archimista_python.archive.aef_exporter import AEFExporter
    from archimista_python.archive.models import Custodian, CustodianName, RelCustodianFond

    def conservatore(fondo):
        nuovo = Custodian.objects.create(legal_status='PU')
        CustodianName.objects.create(custodian=nuovo, name='Archivio storico di Valdoro', preferred=True)
        RelCustodianFond.objects.create(custodian=nuovo, fond=fondo)
        return nuovo

    comune = archivio.valdoro()
    prepara.fondo = comune.pk
    altro = archivio.complesso('Congregazione di carità', 'fondo')
    archivio.data(altro, 1862, 1937)
    serie = archivio.complesso('Beneficenza', 'serie', altro)
    archivio.unita(serie, 'Elenco dei poveri', 1884, 'Famiglie assistite, per contrada.', 1)
    archivio.unita(serie, 'Lascito Bertini', 1891, 'Testamento e inventario dei beni.', 1)
    provvisorio = conservatore(altro)
    prepara.file = Path(settings.MEDIA_ROOT).parent / FILE
    prepara.file.write_bytes(AEFExporter(fond_id=altro.pk, mode='full', include_digital_objects=True).run())
    altro.delete()
    provvisorio.delete()
    conservatore(comune)


async def gira(v, archivio):
    p = v.page
    await v.accedi(archivio.UTENTE, archivio.PASSWORD)
    await v.scheda('Archimista · Tutorial 6', 'Esportare e importare', 'Passare un lavoro da un Archimista a un altro')
    await v.registra()
    await v.pausa(0.8)
    await v.di('In questo video passiamo un archivio da un Archimista a un altro.')

    await v.apri(f'/fonds/{prepara.fondo}/')
    esporta = p.get_by_role('link', name='Esporta AEF').last
    fine = await v.di('Per esportare un complesso si va in fondo alla sua scheda.',
                      ('Esporta AEF scarica un file solo, con serie, unità, schede collegate e allegati.',
                       'Esporta a e effe scarica un file solo, con serie, unità, schede collegate e allegati.'), attendi=False)
    await v.pausa(1.0)
    await v.scorri(esporta)
    await v.evidenzia(esporta, 2500)
    await v.pausa(2.0)
    nome = await v.scarica(esporta)
    assert nome.endswith('.aef'), nome
    await v.fino_a(fine)

    fine = await v.di('Ora il contrario: abbiamo ricevuto un file, e vogliamo importarlo.', 'Menu Strumenti, Importa.',
                      attendi=False)
    await v.pausa(3.4)
    await v.clicca(p.locator('#navbarDropdownStrumenti'))
    await v.pausa(0.6)
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('link', name='Importa', exact=True), naviga=True)
    fine = await v.di('Si sceglie il file: il formato si riconosce da solo.', attendi=False)
    await v.allega(p.locator('#aef_file'), str(prepara.file))
    await v.fino_a(fine)
    await v.clicca(p.get_by_role('button', name='Avvia Importazione'), naviga=True)

    await p.get_by_text('Possibili doppioni').wait_for()
    fine = await v.di('Fatto. Qui c’è il riassunto delle schede create.', attendi=False)
    await v.pausa(0.6)
    await v.evidenzia(p.locator('.card ul').first, 2200)
    await v.fino_a(fine)
    doppioni = p.locator('.card', has_text='Possibili doppioni')
    await v.scorri(doppioni)
    fine = await v.di('Le schede importate sono sempre nuove, anche se ce n’era già una uguale.',
                      'Per questo il programma segnala i possibili doppioni: qui il conservatore c’era già.', attendi=False)
    await v.pausa(3.0)
    await v.evidenzia(doppioni, 3500, 2)
    await v.fino_a(fine)

    fine = await v.di('Se il file era sbagliato, si torna indietro con Annulla import.', attendi=False)
    annulla = p.get_by_role('link', name='Annulla import')
    await v.scorri(annulla)
    await v.evidenzia(annulla, 1800)
    await v.fino_a(fine)
    await v.clicca(annulla, naviga=True)
    conferma = p.get_by_role('button', name='Annulla import e cancella le schede')
    fine = await v.di('Prima di cancellare, il programma mostra che cosa si perde. Poi si conferma.', attendi=False)
    await v.pausa(0.8)
    await v.evidenzia(p.locator('.card-body ul').first, 2500)
    await v.fino_a(fine)
    await v.clicca(conferma, naviga=True)
    await v.di('Le schede importate non ci sono più, e il resto dell’archivio è rimasto com’era.')

    await v.scheda('Ricorda', 'Import ed export',
                   'Un export contiene solo quello che hai esportato:<br>non sostituisce le copie di sicurezza.')
    await v.di('Ricorda: un export non sostituisce le copie di sicurezza. A presto!')
    await v.pausa(1.2)
