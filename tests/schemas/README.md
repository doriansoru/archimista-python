# Schemi per i test degli export XML

Schemi XSD ufficiali, usati da `tests/test_xml_export.py` per convalidare i file prodotti
(ICAR-IMPORT, CAT-SAN, METS-SAN) senza bisogno della rete. Sono copie non modificate.

- `ead3.xsd`, `eac.xsd`: Society of American Archivists (EAD3 1.1.1, EAC-CPF).
- `xlink.xsd`, `xml.xsd`: W3C; `xlink-loc.xsd`: Library of Congress.
- gli altri: Sistema Archivistico Nazionale, `san.beniculturali.it/tracciato/` (dalle copie di
  web.archive.org). `icar.xsd` è `icar-import.xsd`, `catimport.xsd` è `cat-import.xsd`.
