### Progetto originale Archimista (Ruby on Rails)

**Promozione e finanziamento** (2018–in corso)

- [Direzione Generale per gli Archivi](http://www.archivi.beniculturali.it/)
- [ICAR – Istituto Centrale per gli Archivi](http://www.icar.beniculturali.it/)
- [Regione Lombardia, Direzione Generale Istruzione, Formazione e Cultura](http://www.regione.lombardia.it/wps/portal/istituzionale/HP/istituzione/direzioni-generali/direzione-generale-autonomia-e-cultura)
- [Università degli Studi di Pavia](http://www.unipv.eu/site/home.html)
- [Politecnico di Milano](https://www.polimi.it/)
- [Regione Piemonte](https://www.regione.piemonte.it/)

**Sviluppo versioni 2.0.0 e 2.1.0**

- Sviluppo: [TAI S.a.s.](http://www.taisas.com/), Milano

**Comitato di pilotaggio**

- Politecnico di Milano
- Regione Lombardia, Direzione Generale Culture, Identità e Autonomie
- Soprintendenza archivistica della Lombardia

Per la cronologia completa dei contributi (2010–2018), vedere il file
[CREDITS.md](https://github.com/ProgettoArchimista/archimista/blob/master/CREDITS.md) nella repository originale.

### Archimista 4.0 (Provincia di Lucca)

[github.com/francesco74/archimista](https://github.com/francesco74/archimista) è la versione adottata
dalla Rete Documentaria Lucchese, derivata da Archimista 3.1.1 di ICAR e mantenuta dalla
**Provincia di Lucca, Rete Documentaria Lucchese – sezione Archivi**
([sito](http://bibliolucca.it/SebinaOpacLUA/article/rete-archivistica-lucchese-sezione-archivi/archivi)).
Licenza: GNU GPL v2 o successive.

Da lì questo porting ha preso spunto per:

- la ricerca nelle schede, per campo e con filtri;
- gli export ICAR-IMPORT e SAN;
- i campi aggiuntivi delle schede ICCD e delle fonti;
- lo scambio di file AEF, provato nei due sensi con la 4.0.

Il codice è riscritto in Python. Questo progetto non è collegato alla Provincia di Lucca.

### Porting Python/Django

**Sviluppo**: [Dorian Soru / &#x64;&#x6f;&#x72;&#x69;&#x61;&#x6e;&#x73;&#x6f;&#x72;&#x75;&#x40;&#x67;&#x6d;&#x61;&#x69;&#x6c;&#x2e;&#x63;&#x6f;&#x6d;]

**Strumenti utilizzati**: Il porting è stato sviluppato con l'assistenza di
**Qwen** (modello di intelligenza artificiale di Alibaba Cloud), che ha
supportato la riscrittura del codice, il refactoring, la scrittura dei test,
la risoluzione di bug e la documentazione. **Claude** (modello di intelligenza
artificiale di Anthropic, tramite Claude Code) è stato usato per il controllo del
codice (sicurezza, confronto con Archimista Ruby, prove di scambio con la 4.0) e per
le parti riprese da Archimista 4.0, le correzioni alle maschere e gli estremi
cronologici, con i relativi test. Il codice prodotto è di esclusiva
titolarità dello sviluppatore umano che ne ha guidato, verificato e validato
ogni modifica.

### Librerie

Django, django-select2, WeasyPrint, lxml, Pillow e Markdown per Python; jQuery, Bootstrap, Bootstrap Icons,
jsTree, Font Awesome e Quill nelle pagine. Ognuna ha la propria licenza libera.
