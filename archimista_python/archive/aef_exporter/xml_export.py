"""
Export XML: ICAR-IMPORT ('ead'), CAT-SAN con METS-SAN ('san') oppure solo METS-SAN ('mets').
Restituisce uno zip con i file XML e gli oggetti digitali.
"""

import os
import tempfile
import zipfile

from .icar_export import dao_path, write_icar
from .san_export import file_path, write_mets, write_san
from .xml_common import Selection, add_files


def generate_xml_export(exporter, format_type):
    if format_type not in ('san', 'ead', 'mets'):
        raise ValueError(f'Unknown XML format: {format_type}')

    selection = Selection(exporter)
    with tempfile.TemporaryDirectory(prefix='xml_export_') as folder:
        if format_type == 'ead':
            write_icar(selection, os.path.join(folder, 'icar-import.xml'))
        else:
            if format_type == 'san':
                write_san(selection, folder)
            if format_type == 'mets' or exporter.include_digital_objects:
                write_mets(selection, os.path.join(folder, 'oggetti_digitali_mets.xml'))

        zip_path = os.path.join(folder, 'export.zip')
        names = sorted(name for name in os.listdir(folder) if name.endswith('.xml'))
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for name in names:
                zf.write(os.path.join(folder, name), name)
            if exporter.include_digital_objects:
                add_files(zf, selection.digital_objects(),
                          dao_path if format_type == 'ead' else file_path)
        with open(zip_path, 'rb') as f:
            return f.read()
