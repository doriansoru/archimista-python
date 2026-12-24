import json
import zipfile
import os
import re
import shutil
import uuid
from django.conf import settings
from django.core.files.base import ContentFile
from django.db import models, transaction
from django.contrib.contenttypes.models import ContentType
from .aef_exporter.compat import (
    ASSOCIATION_TYPES, CORPORATE_TYPES, CUSTODIAN_TYPES, DEMO_OWNER, EXTRA_FILE, OLD_LEGAL, add_python_fields, ruby_name,
)
from .models import (
    Group, Fond, Unit, Creator, Custodian, Heading, DigitalObject,
    Classification, BiogHist, Event, Sc2, IccdAuthor, IccdDescription,
    RelCreatorFond, RelCustodianFond, RelFondHeading, RelUnitHeading,
    # Nuovi modelli per importazione completa
    FondName, FondIdentifier, FondLang, FondOwner, FondUrl, FondEditor,
    UnitIdentifier, UnitOtherReferenceNumber, UnitLang, UnitDamage, UnitUrl, UnitEditor,
    CreatorName, CreatorLegalStatus, CreatorUrl, CreatorIdentifier, CreatorActivity, CreatorEditor,
    CustodianName, CustodianIdentifier, CustodianContact, CustodianBuilding, CustodianOwner, CustodianUrl, CustodianEditor,
    Sc2TextualElement, Sc2VisualElement, Sc2Author, Sc2AttributionReason, Sc2Commission, Sc2CommissionName, Sc2Technique, Sc2Scale,
    IccdSubject, IccdDamage, IccdTechSpec,
    FscCode, FscOrganization, FscNationality, FscOpen, FscClose,
    FeIdentification, FeContext, FeOpera, FeDesigner, FeCadastral, FeLandParcel, FeFractLandParcel, FeFractEdilParcel,
    RelCreatorCreator, RelCreatorInstitution, RelCreatorSource, RelCustodianSource, RelFondSource, RelUnitSource, RelFondDocumentForm, RelProjectFond, RelUnitAnagraphic,
    Project, ProjectUrl, ProjectManager, ProjectStakeholder,
    DocumentForm, DocumentFormEditor, Anagraphic, AnagIdentifier, Place, Lang,
    Term, Vocabulary, Export, Import, Editor, Activity, CreatorAssociationType,
    Institution, InstitutionEditor,
    Source, SourceUrl,
    CreatorCorporateType, CustodianType,
)

_SAFE_TOKEN_RE = re.compile(r'^[A-Za-z0-9_-]+$')


# Una riga di data.json contiene un solo record
_MAX_RECORD_SIZE = 20 * 1024 * 1024

# Tabelle di riferimento: le sole a cui un AEF può puntare direttamente per id.
# Tutti gli altri collegamenti passano da id_map (id del file -> id appena creati).
_LOOKUP_MODELS = (Term, CustodianType, CreatorCorporateType)

# Campi gestiti dall'applicazione, mai presi dal file
_MANAGED_FIELDS = {'created_by', 'updated_by', 'ancestry', 'ancestry_depth', 'object_id'}


def format_size(size):
    """Dimensione leggibile (es. '200 MB')."""
    for unit, factor in (('GB', 1024 ** 3), ('MB', 1024 ** 2), ('KB', 1024)):
        if size >= factor:
            return f'{size / factor:.0f} {unit}'
    return f'{size} byte'


class AEFError(Exception):
    """Problema del pacchetto AEF: il messaggio è pensato per l'utente."""


class UnsafeAEFError(AEFError):
    """Il pacchetto AEF contiene percorsi non sicuri (es. '../')."""


def check_extracted(size):
    """Limite ai byte scritti: lo stesso allegato può essere richiamato (e copiato) moltissime volte."""
    if size > settings.AEF_MAX_UNCOMPRESSED_SIZE:
        raise AEFError('Gli allegati del pacchetto superano la dimensione massima di '
                       f'{format_size(settings.AEF_MAX_UNCOMPRESSED_SIZE)}.')


def _check_safe_digital_object_path(access_token, file_name):
    """Verifica che token e nome file non possano uscire da media/digital_objects.

    Senza questo controllo un AEF manipolato potrebbe scrivere file ovunque
    sul disco (es. asset_file_name = '../../archimista_python/settings.py').
    """
    # Record senza token/file (nessun allegato) sono legittimi: niente da controllare.
    if access_token not in (None, ''):
        token = str(access_token)
        if not _SAFE_TOKEN_RE.match(token):
            raise UnsafeAEFError(f"access_token non valido nel pacchetto AEF: {token!r}")
    if file_name in (None, ''):
        return
    name = str(file_name)
    if (name in ('.', '..') or '/' in name or '\\' in name
            or '\x00' in name or os.path.isabs(name) or ':' in name):
        raise UnsafeAEFError(f"Nome file non valido nel pacchetto AEF: {name!r}")


class AEFImporter:
    def __init__(self, zip_path, group_id=1, user_id=None):
        self.zip_path = zip_path
        self.user_id = user_id  # chi importa: diventa created_by/updated_by
        self.zip_names = set()
        self.extracted = 0  # byte degli allegati scritti finora
        self.created_paths = []  # file e cartelle da rimuovere se l'import fallisce
        self.group_id = Group.objects.get_or_create(id=group_id, defaults={'name': 'Imported Group'})[0]
        self.id_map = {} # Maps (model_class, legacy_id) -> new_object_id
        self.pending_rels = [] # List of relations to process in second pass
        self.pending_hierarchy = [] # (model_class, new_obj_id, legacy_parent_id)
        self.pending_iccd_authors = []
        self.pending_unit_fond_links = [] # (unit_id, legacy_fond_id, legacy_root_fond_id)

    def run(self):
        try:
            with zipfile.ZipFile(self.zip_path, 'r') as z:
                self.check_archive(z)
                with transaction.atomic():
                    # 1. First pass: create the records (data.json, then the Python-only ones)
                    for name in ('data.json', EXTRA_FILE):
                        if name in self.zip_names:
                            with z.open(name) as f:
                                for data in self.read_records(f, name):
                                    self.process_record(data, z)
                    self.process_pending_iccd_authors()

                    # 2. Second pass: Restore hierarchy first
                    self.process_pending_hierarchy()

                    # 3. Third pass: Link Units to Fond/RootFond
                    self.process_pending_unit_fond_links()

                    # 4. Final pass: Restore M2M relations
                    self.process_pending_relations()
        except zipfile.BadZipFile as exc:
            self.remove_created_files()
            raise AEFError('Il file non è un pacchetto AEF valido o è danneggiato.') from exc
        except BaseException:
            # Il database torna indietro da solo, i file già estratti no
            self.remove_created_files()
            raise

    def check_archive(self, z):
        """Controlla contenuto e dimensioni prima di estrarre qualsiasi cosa.

        zipfile non legge mai più byte di quelli dichiarati, quindi
        i valori dell'indice sono un limite affidabile.
        """
        entries = z.infolist()
        self.zip_names = {i.filename for i in entries}
        if 'data.json' not in self.zip_names:
            raise AEFError('Il file non è un pacchetto AEF valido: manca data.json.')
        if len(entries) > settings.AEF_MAX_ENTRIES:
            raise AEFError(f'Il pacchetto AEF contiene troppi file (massimo {settings.AEF_MAX_ENTRIES}).')
        for name in ('data.json', EXTRA_FILE):
            if name in self.zip_names and z.getinfo(name).file_size > settings.AEF_MAX_DATA_JSON_SIZE:
                raise AEFError(f'{name} supera la dimensione massima di '
                               f'{format_size(settings.AEF_MAX_DATA_JSON_SIZE)}.')
        if sum(i.file_size for i in entries) > settings.AEF_MAX_UNCOMPRESSED_SIZE:
            raise AEFError('Il contenuto del pacchetto AEF supera la dimensione massima di '
                           f'{format_size(settings.AEF_MAX_UNCOMPRESSED_SIZE)}.')

    def read_records(self, f, name='data.json'):
        """Legge data.json (o EXTRA_FILE) un record per riga, verificandone la struttura."""
        number = 0
        while line := f.readline(_MAX_RECORD_SIZE + 1):
            number += 1
            if len(line) > _MAX_RECORD_SIZE:
                raise AEFError(f'{name}: la riga {number} è troppo lunga.')
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except (ValueError, RecursionError) as exc:
                raise AEFError(f'{name}: la riga {number} non è leggibile.') from exc
            if not isinstance(data, dict) or not data or not isinstance(next(iter(data.values())), dict):
                raise AEFError(f'{name}: la riga {number} non contiene un record valido.')
            yield data

    def remove_created_files(self):
        for path in reversed(self.created_paths):
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            elif os.path.exists(path):
                os.remove(path)
        self.created_paths = []

    def process_record(self, data, z):
        # Data is usually like {"fond": {...}} or {"unit": {...}}
        model_name = list(data.keys())[0]
        fields = add_python_fields(model_name, data[model_name])
        legacy_id = fields.get('legacy_id')

        if model_name == 'fond':
            obj = self.import_fond(fields)
            self.id_map[(Fond, str(legacy_id))] = obj.id
            if fields.get('legacy_parent_id'):
                self.pending_hierarchy.append((Fond, obj.id, str(fields.get('legacy_parent_id'))))
        elif model_name == 'unit':
            obj = self.import_unit(fields)
            self.id_map[(Unit, str(legacy_id))] = obj.id
            if fields.get('legacy_parent_unit_id'):
                self.pending_hierarchy.append((Unit, obj.id, str(fields.get('legacy_parent_unit_id'))))
            # Capture links to Fond/RootFond
            self.pending_unit_fond_links.append((obj.id, str(fields.get('legacy_parent_fond_id')), str(fields.get('legacy_root_fond_id'))))
        elif model_name == 'creator':
            obj = self.import_creator(fields)
            self.id_map[(Creator, str(legacy_id))] = obj.id
        elif model_name == 'custodian':
            obj = self.import_custodian(fields)
            self.id_map[(Custodian, str(legacy_id))] = obj.id
        elif model_name == 'heading':
            obj = self.import_heading(fields)
            self.id_map[(Heading, str(legacy_id))] = obj.id
        elif model_name == 'digital_object':
            self.import_digital_object(fields, z)
        elif model_name == 'editor':
            self.import_editor(fields)
        elif model_name == 'institution':
            self.import_institution(fields)
        elif model_name == 'institution_editor':
            self.import_institution_editor(fields)
        elif model_name == 'source':
            self.import_source(fields)
        elif model_name == 'source_url':
            self.import_source_url(fields)
        elif model_name == 'project':
            self.import_project(fields)
        elif model_name == 'project_url':
            self.import_project_url(fields)
        elif model_name == 'project_manager':
            self.import_project_manager(fields)
        elif model_name == 'project_stakeholder':
            self.import_project_stakeholder(fields)
        elif model_name == 'document_form':
            self.import_document_form(fields)
        elif model_name == 'document_form_editor':
            self.import_document_form_editor(fields)
        elif model_name == 'anagraphic':
            self.import_anagraphic(fields)
        elif model_name == 'lang':
            self.import_lang(fields)
        elif model_name == 'place':
            self.import_place(fields)
        elif model_name.startswith('rel_'):
            self.pending_rels.append((model_name, fields))
        # Handle specialized cards
        elif model_name == 'sc2':
            self.import_sc2(fields)
        elif model_name == 'iccd_description':
            self.import_iccd(fields)
        # Handle extension models
        elif model_name == 'fond_name':
            self.import_fond_name(fields)
        elif model_name == 'fond_identifier':
            self.import_fond_identifier(fields)
        elif model_name == 'fond_lang':
            self.import_fond_lang(fields)
        elif model_name == 'fond_owner':
            self.import_fond_owner(fields)
        elif model_name == 'fond_url':
            self.import_fond_url(fields)
        elif model_name == 'fond_editor':
            self.import_fond_editor(fields)
        elif model_name == 'unit_identifier':
            self.import_unit_identifier(fields)
        elif model_name == 'unit_other_reference_number':
            self.import_unit_other_reference_number(fields)
        elif model_name == 'unit_lang':
            self.import_unit_lang(fields)
        elif model_name == 'unit_damage':
            self.import_unit_damage(fields)
        elif model_name == 'unit_url':
            self.import_unit_url(fields)
        elif model_name == 'unit_editor':
            self.import_unit_editor(fields)
        elif model_name == 'creator_name':
            self.import_creator_name(fields)
        elif model_name == 'creator_legal_status':
            self.import_creator_legal_status(fields)
        elif model_name == 'creator_url':
            self.import_creator_url(fields)
        elif model_name == 'creator_identifier':
            self.import_creator_identifier(fields)
        elif model_name == 'creator_activity':
            self.import_creator_activity(fields)
        elif model_name == 'creator_editor':
            self.import_creator_editor(fields)
        elif model_name == 'custodian_name':
            self.import_custodian_name(fields)
        elif model_name == 'custodian_identifier':
            self.import_custodian_identifier(fields)
        elif model_name == 'custodian_contact':
            self.import_custodian_contact(fields)
        elif model_name == 'custodian_building':
            self.import_custodian_building(fields)
        elif model_name == 'custodian_owner':
            self.import_custodian_owner(fields)
        elif model_name == 'custodian_url':
            self.import_custodian_url(fields)
        elif model_name == 'custodian_editor':
            self.import_custodian_editor(fields)
        elif model_name == 'sc2_textual_element':
            self.import_sc2_textual_element(fields)
        elif model_name == 'sc2_visual_element':
            self.import_sc2_visual_element(fields)
        elif model_name == 'sc2_author':
            self.import_sc2_author(fields)
        elif model_name == 'sc2_attribution_reason':
            self.import_sc2_attribution_reason(fields)
        elif model_name == 'sc2_commission':
            self.import_sc2_commission(fields)
        elif model_name == 'sc2_commission_name':
            self.import_sc2_commission_name(fields)
        elif model_name == 'sc2_technique':
            self.import_sc2_technique(fields)
        elif model_name == 'sc2_scale':
            self.import_sc2_scale(fields)
        elif model_name == 'iccd_subject':
            self.import_iccd_subject(fields)
        elif model_name == 'iccd_damage':
            self.import_iccd_damage(fields)
        elif model_name == 'iccd_tech_spec':
            self.import_iccd_tech_spec(fields)
        elif model_name == 'fsc_code':
            self.import_fsc_code(fields)
        elif model_name == 'fsc_organization':
            self.import_fsc_organization(fields)
        elif model_name == 'fsc_nationality':
            self.import_fsc_nationality(fields)
        elif model_name == 'fsc_open':
            self.import_fsc_open(fields)
        elif model_name == 'fsc_close':
            self.import_fsc_close(fields)
        elif model_name == 'fe_identification':
            self.import_fe_identification(fields)
        elif model_name == 'fe_context':
            self.import_fe_context(fields)
        elif model_name == 'fe_opera':
            self.import_fe_opera(fields)
        elif model_name == 'fe_designer':
            self.import_fe_designer(fields)
        elif model_name == 'fe_cadastral':
            self.import_fe_cadastral(fields)
        elif model_name == 'fe_land_parcel':
            self.import_fe_land_parcel(fields)
        elif model_name == 'fe_fract_land_parcel':
            self.import_fe_fract_land_parcel(fields)
        elif model_name == 'fe_fract_edil_parcel':
            self.import_fe_fract_edil_parcel(fields)
        elif model_name == 'unit_event':
            self.import_event(model_name, fields)
        elif model_name in ('fond_event', 'creator_event', 'custodian_event'):
            self.import_event(model_name, fields)
        elif model_name == 'biog_hist':
            self.import_biog_hist(fields)
        elif model_name == 'iccd_author':
            self.pending_iccd_authors.append(fields)
        elif model_name == 'anag_identifier':
            self.import_anag_identifier(fields)
        elif model_name == 'rel_creator_creator':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_creator_institution':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_creator_source':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_custodian_source':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_fond_source':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_unit_source':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_fond_document_form':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_project_fond':
            self.pending_rels.append((model_name, fields))
        elif model_name == 'rel_unit_anagraphic':
            self.pending_rels.append((model_name, fields))
        # Altri modelli (project, document_form, etc.) possono essere aggiunti se necessario

    def import_fond(self, fields):
        clean_fields = self.clean_fields(Fond, fields, ['parent_id', 'group_id', 'db_source'])
        fond = Fond.objects.create(group=self.group_id, **clean_fields)
        return fond

    def import_unit(self, fields):
        clean_fields = self.clean_fields(Unit, fields, ['parent_id', 'fond_id', 'root_fond_id', 'classification_id'])
        unit = Unit.objects.create(**clean_fields)
        return unit

    def import_creator(self, fields):
        clean_fields = self.clean_fields(Creator, fields, ['group_id'])
        name = fields.get('creator_corporate_type') or ruby_name(
            CORPORATE_TYPES, fields.get('creator_corporate_type_id'))
        self.set_lookup(clean_fields, 'creator_corporate_type_id', name, CreatorCorporateType, 'corporate_type')
        creator = Creator.objects.create(group=self.group_id, **clean_fields)
        # colonna di Ruby e degli AEF fino alla 0.60: qui le condizioni giuridiche sono solo righe
        status = str(fields.get('legal_status') or '').strip()
        if status:
            CreatorLegalStatus.objects.create(creator=creator, legal_status=OLD_LEGAL.get(status, status))
        return creator

    def import_custodian(self, fields):
        clean_fields = self.clean_fields(Custodian, fields, ['group_id', 'custodian_type_id'])
        name = fields.get('custodian_type') or ruby_name(CUSTODIAN_TYPES, fields.get('custodian_type_id'))
        self.set_lookup(clean_fields, 'custodian_type_id', name, CustodianType, 'custodian_type')
        custodian = Custodian.objects.create(group=self.group_id, **clean_fields)
        # colonna di Ruby e degli AEF fino alla 0.60: qui gli enti titolari sono solo righe
        owner = str(fields.get('owner') or '').strip()[:255]
        if owner and owner != DEMO_OWNER:
            CustodianOwner.objects.create(custodian=custodian, owner=owner)
        return custodian

    def import_heading(self, fields):
        clean_fields = self.clean_fields(Heading, fields, ['group_id'])
        return Heading.objects.create(group=self.group_id, **clean_fields)

    def import_digital_object(self, fields, z):
        clean_fields = self.clean_fields(DigitalObject, fields, ['access_token', 'attachable_id', 'attachable_type'])
        access_token = fields.get('access_token')
        file_name = fields.get('asset_file_name')

        owner_class = self.digital_object_owner(fields)
        owner_id = self.id_map.get((owner_class, str(fields.get('legacy_id'))))

        if owner_id:
            _check_safe_digital_object_path(access_token, file_name)
            # Se il token è già usato (stesso AEF importato due volte) ne serve uno
            # nuovo, altrimenti verrebbero sovrascritti i file dell'oggetto esistente.
            token = str(access_token) if access_token else ''
            base_dir = os.path.join(settings.MEDIA_ROOT, 'digital_objects')
            if (not token or os.path.exists(os.path.join(base_dir, token))
                    or DigitalObject.objects.filter(access_token=token).exists()):
                token = uuid.uuid4().hex[:16]

            # Archimista AEF stores them in public/digital_objects/<token>/<filename>
            # (gli AEF Python fino alla 0.56), Ruby come original.<est>
            folder = f"public/digital_objects/{access_token}"
            zip_internal_path = f"{folder}/{file_name}"
            if zip_internal_path not in self.zip_names and file_name:
                zip_internal_path = f"{folder}/original{os.path.splitext(str(file_name))[1]}"
            asset = ''
            if zip_internal_path in self.zip_names:
                target_dir = os.path.join(base_dir, token)
                full_path = os.path.join(target_dir, file_name)
                # Doppio controllo: il percorso finale deve restare dentro media/digital_objects
                real_base = os.path.realpath(base_dir)
                if os.path.commonpath([real_base, os.path.realpath(full_path)]) != real_base:
                    raise UnsafeAEFError(f"Percorso non valido nel pacchetto AEF: {zip_internal_path!r}")
                self.extracted += z.getinfo(zip_internal_path).file_size
                check_extracted(self.extracted)
                os.makedirs(target_dir)
                self.created_paths.append(target_dir)
                with z.open(zip_internal_path) as source, open(full_path, 'wb') as target:
                    shutil.copyfileobj(source, target)
                asset = f'digital_objects/{token}/{file_name}'

            # 'asset' viene solo dal file appena estratto, mai dal pacchetto: un percorso
            # scelto da altri farebbe leggere (ed esportare) file qualsiasi del server.
            dobj = DigitalObject.objects.create(
                group=self.group_id,
                content_type=ContentType.objects.get_for_model(owner_class),
                object_id=owner_id,
                attachable_type=owner_class.__name__,
                attachable_id=owner_id,
                access_token=token,
                asset=asset,
                **clean_fields
            )
            if asset and dobj.is_image():
                self.created_paths += [
                    os.path.join(settings.MEDIA_ROOT, 'thumbnails', f'{token}_{style}.jpg')
                    for style in ('thumb', 'medium', 'large')
                ]
                dobj.generate_thumbnails()

    @staticmethod
    def digital_object_owner(fields):
        """Tipo di scheda a cui è allegato l'oggetto digitale."""
        owners = {c.__name__: c for c in (Fond, Unit, Creator, Custodian, Source)}
        if fields.get('attachable_type') in owners:
            return owners[fields['attachable_type']]
        # AEF Python fino alla 0.56: solo l'id interno del tipo
        content_type = ContentType.objects.filter(pk=fields.get('content_type_id')).first()
        return owners.get(content_type.model_class().__name__ if content_type else None, Unit)

    def import_sc2(self, fields):
        legacy_unit_id = fields.get('legacy_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2, fields, ['unit_id', 'id'])
            # Mappiamo obj_type (SC2/SC3) su card_type nel nostro modello
            if 'obj_type' in fields:
                clean_fields['card_type'] = fields['obj_type']
            else:
                # Se obj_type non è presente, controlliamo sc2_tsk dall'unità
                # sc2_tsk='F' indica Fotografia (SC3), altri valori sono disegni (SC2)
                unit = Unit.objects.get(id=new_unit_id)
                if unit.sc2_tsk == 'F':
                    clean_fields['card_type'] = 'SC3'
                else:
                    clean_fields['card_type'] = 'SC2'
            Sc2.objects.update_or_create(unit_id=new_unit_id, defaults=clean_fields)

    def import_iccd(self, fields):
        legacy_unit_id = fields.get('legacy_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(IccdDescription, fields, ['unit_id', 'id'])
            IccdDescription.objects.update_or_create(unit_id=new_unit_id, defaults=clean_fields)

    # Metodi di importazione per modelli estesi
    def import_fond_name(self, fields):
        legacy_fond_id = fields.get('fond_id')
        new_fond_id = self.id_map.get((Fond, str(legacy_fond_id)))
        if new_fond_id:
            clean_fields = self.clean_fields(FondName, fields, ['fond_id', 'id'])
            FondName.objects.create(fond_id=new_fond_id, **clean_fields)

    def import_fond_identifier(self, fields):
        legacy_fond_id = fields.get('fond_id')
        new_fond_id = self.id_map.get((Fond, str(legacy_fond_id)))
        if new_fond_id:
            clean_fields = self.clean_fields(FondIdentifier, fields, ['fond_id', 'id'])
            FondIdentifier.objects.create(fond_id=new_fond_id, **clean_fields)

    def import_fond_lang(self, fields):
        legacy_fond_id = fields.get('fond_id')
        new_fond_id = self.id_map.get((Fond, str(legacy_fond_id)))
        if new_fond_id:
            clean_fields = self.clean_fields(FondLang, fields, ['fond_id', 'id'])
            FondLang.objects.create(fond_id=new_fond_id, **clean_fields)

    def import_fond_owner(self, fields):
        legacy_fond_id = fields.get('fond_id')
        new_fond_id = self.id_map.get((Fond, str(legacy_fond_id)))
        if new_fond_id:
            clean_fields = self.clean_fields(FondOwner, fields, ['fond_id', 'id'])
            FondOwner.objects.create(fond_id=new_fond_id, **clean_fields)

    def import_fond_url(self, fields):
        legacy_fond_id = fields.get('fond_id')
        new_fond_id = self.id_map.get((Fond, str(legacy_fond_id)))
        if new_fond_id:
            clean_fields = self.clean_fields(FondUrl, fields, ['fond_id', 'id'])
            FondUrl.objects.create(fond_id=new_fond_id, **clean_fields)

    def import_fond_editor(self, fields):
        legacy_fond_id = fields.get('fond_id')
        new_fond_id = self.id_map.get((Fond, str(legacy_fond_id)))
        if new_fond_id:
            clean_fields = self.clean_fields(FondEditor, fields, ['fond_id', 'id'])
            FondEditor.objects.create(fond_id=new_fond_id, **clean_fields)

    def import_unit_identifier(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(UnitIdentifier, fields, ['unit_id', 'id'])
            UnitIdentifier.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_unit_other_reference_number(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(UnitOtherReferenceNumber, fields, ['unit_id', 'id'])
            UnitOtherReferenceNumber.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_unit_lang(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(UnitLang, fields, ['unit_id', 'id'])
            UnitLang.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_unit_damage(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(UnitDamage, fields, ['unit_id', 'id'])
            UnitDamage.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_unit_url(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(UnitUrl, fields, ['unit_id', 'id'])
            UnitUrl.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_unit_editor(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(UnitEditor, fields, ['unit_id', 'id'])
            UnitEditor.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_creator_name(self, fields):
        legacy_creator_id = fields.get('creator_id')
        new_creator_id = self.id_map.get((Creator, str(legacy_creator_id)))
        if new_creator_id:
            clean_fields = self.clean_fields(CreatorName, fields, ['creator_id', 'id'])
            CreatorName.objects.create(creator_id=new_creator_id, **clean_fields)

    def import_creator_legal_status(self, fields):
        legacy_creator_id = fields.get('creator_id')
        new_creator_id = self.id_map.get((Creator, str(legacy_creator_id)))
        if new_creator_id:
            clean_fields = self.clean_fields(CreatorLegalStatus, fields, ['creator_id', 'id'])
            # può essere già arrivata dalla vecchia colonna del produttore: vale la riga, che ha anche le note
            CreatorLegalStatus.objects.filter(creator_id=new_creator_id, legal_status=clean_fields.get('legal_status'),
                                              note=None).delete()
            CreatorLegalStatus.objects.create(creator_id=new_creator_id, **clean_fields)

    def import_creator_url(self, fields):
        legacy_creator_id = fields.get('creator_id')
        new_creator_id = self.id_map.get((Creator, str(legacy_creator_id)))
        if new_creator_id:
            clean_fields = self.clean_fields(CreatorUrl, fields, ['creator_id', 'id'])
            CreatorUrl.objects.create(creator_id=new_creator_id, **clean_fields)

    def import_creator_identifier(self, fields):
        legacy_creator_id = fields.get('creator_id')
        new_creator_id = self.id_map.get((Creator, str(legacy_creator_id)))
        if new_creator_id:
            clean_fields = self.clean_fields(CreatorIdentifier, fields, ['creator_id', 'id'])
            CreatorIdentifier.objects.create(creator_id=new_creator_id, **clean_fields)

    def import_creator_activity(self, fields):
        legacy_creator_id = fields.get('creator_id')
        new_creator_id = self.id_map.get((Creator, str(legacy_creator_id)))
        if new_creator_id:
            clean_fields = self.clean_fields(CreatorActivity, fields, ['creator_id', 'id'])
            CreatorActivity.objects.create(creator_id=new_creator_id, **clean_fields)

    def import_creator_editor(self, fields):
        legacy_creator_id = fields.get('creator_id')
        new_creator_id = self.id_map.get((Creator, str(legacy_creator_id)))
        if new_creator_id:
            clean_fields = self.clean_fields(CreatorEditor, fields, ['creator_id', 'id'])
            CreatorEditor.objects.create(creator_id=new_creator_id, **clean_fields)

    def import_custodian_name(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianName, fields, ['custodian_id', 'id'])
            CustodianName.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_custodian_identifier(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianIdentifier, fields, ['custodian_id', 'id'])
            CustodianIdentifier.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_custodian_contact(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianContact, fields, ['custodian_id', 'id'])
            CustodianContact.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_custodian_building(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianBuilding, fields, ['custodian_id', 'id'])
            CustodianBuilding.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_custodian_owner(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianOwner, fields, ['custodian_id', 'id'])
            # può essere già arrivato dalla vecchia colonna del conservatore
            if not CustodianOwner.objects.filter(custodian_id=new_custodian_id, owner=clean_fields.get('owner')).exists():
                CustodianOwner.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_custodian_url(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianUrl, fields, ['custodian_id', 'id'])
            CustodianUrl.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_custodian_editor(self, fields):
        legacy_custodian_id = fields.get('custodian_id')
        new_custodian_id = self.id_map.get((Custodian, str(legacy_custodian_id)))
        if new_custodian_id:
            clean_fields = self.clean_fields(CustodianEditor, fields, ['custodian_id', 'id'])
            CustodianEditor.objects.create(custodian_id=new_custodian_id, **clean_fields)

    def import_sc2_textual_element(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2TextualElement, fields, ['unit_id', 'id'])
            Sc2TextualElement.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_sc2_visual_element(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2VisualElement, fields, ['unit_id', 'id'])
            Sc2VisualElement.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_sc2_author(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2Author, fields, ['unit_id', 'id'])
            author = Sc2Author.objects.create(unit_id=new_unit_id, **clean_fields)
            # AEF Ruby: i figli (sc2_attribution_reason) hanno legacy_id = legacy_current_id del padre
            if fields.get('legacy_current_id') is not None:
                self.id_map[('sc2_author_current', str(fields['legacy_current_id']))] = author.id
            # Store mapping for nested Sc2AttributionReason
            self.id_map[(Sc2Author, str(fields.get('legacy_id')))] = Sc2Author.objects.filter(
                unit_id=new_unit_id, autr=clean_fields.get('autr')
            ).first().id if 'autr' in clean_fields else None

    def import_sc2_attribution_reason(self, fields):
        # AEF Ruby: niente unit_id, legacy_id = legacy_current_id dell'autore
        # (vedi update_sc2_second_level_relations in import.rb)
        if not fields.get('unit_id'):
            author_id = self.id_map.get(('sc2_author_current', str(fields.get('legacy_id'))))
            if author_id:
                clean_fields = self.clean_fields(Sc2AttributionReason, fields, ['sc2_author_id', 'id', 'unit_id'])
                Sc2AttributionReason.objects.create(sc2_author_id=author_id, **clean_fields)
                return
        # Export stores unit_id; resolve to the most recent Sc2Author for that unit
        legacy_unit_id = fields.get('unit_id') or fields.get('sc2_author_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            # Find the most recently created Sc2Author for this unit
            last_author = Sc2Author.objects.filter(unit_id=new_unit_id).last()
            if last_author:
                clean_fields = self.clean_fields(Sc2AttributionReason, fields, ['sc2_author_id', 'id', 'unit_id'])
                Sc2AttributionReason.objects.create(sc2_author_id=last_author.id, **clean_fields)

    def import_sc2_commission(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2Commission, fields, ['unit_id', 'id'])
            commission = Sc2Commission.objects.create(unit_id=new_unit_id, **clean_fields)
            # AEF Ruby: i figli (sc2_commission_name) hanno legacy_id = legacy_current_id del padre
            if fields.get('legacy_current_id') is not None:
                self.id_map[('sc2_commission_current', str(fields['legacy_current_id']))] = commission.id

    def import_sc2_commission_name(self, fields):
        # AEF Ruby: niente unit_id, legacy_id = legacy_current_id della committenza
        if not fields.get('unit_id'):
            commission_id = self.id_map.get(('sc2_commission_current', str(fields.get('legacy_id'))))
            if commission_id:
                clean_fields = self.clean_fields(Sc2CommissionName, fields, ['sc2_commission_id', 'id', 'unit_id'])
                Sc2CommissionName.objects.create(sc2_commission_id=commission_id, **clean_fields)
                return
        # Export stores unit_id; resolve to the most recent Sc2Commission for that unit
        legacy_unit_id = fields.get('unit_id') or fields.get('sc2_commission_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            last_commission = Sc2Commission.objects.filter(unit_id=new_unit_id).last()
            if last_commission:
                clean_fields = self.clean_fields(Sc2CommissionName, fields, ['sc2_commission_id', 'id', 'unit_id'])
                Sc2CommissionName.objects.create(sc2_commission_id=last_commission.id, **clean_fields)

    def import_sc2_technique(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2Technique, fields, ['unit_id', 'id'])
            Sc2Technique.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_sc2_scale(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(Sc2Scale, fields, ['unit_id', 'id'])
            Sc2Scale.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_iccd_subject(self, fields):
        legacy_unit_id = fields.get('unit_id') or fields.get('legacy_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            description, _ = IccdDescription.objects.get_or_create(unit_id=new_unit_id)
            clean_fields = self.clean_fields(IccdSubject, fields, ['iccd_description_id', 'id', 'unit_id'])
            IccdSubject.objects.create(iccd_description=description, **clean_fields)

    def import_iccd_damage(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(IccdDamage, fields, ['unit_id', 'id'])
            IccdDamage.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_iccd_tech_spec(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(IccdTechSpec, fields, ['unit_id', 'id'])
            IccdTechSpec.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fsc_code(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FscCode, fields, ['unit_id', 'id'])
            FscCode.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fsc_organization(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FscOrganization, fields, ['unit_id', 'id'])
            FscOrganization.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fsc_nationality(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FscNationality, fields, ['unit_id', 'id'])
            FscNationality.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fsc_open(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FscOpen, fields, ['unit_id', 'id'])
            FscOpen.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fsc_close(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FscClose, fields, ['unit_id', 'id'])
            FscClose.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_identification(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeIdentification, fields, ['unit_id', 'id'])
            FeIdentification.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_context(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeContext, fields, ['unit_id', 'id'])
            FeContext.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_opera(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeOpera, fields, ['unit_id', 'id'])
            FeOpera.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_designer(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeDesigner, fields, ['unit_id', 'id'])
            FeDesigner.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_cadastral(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeCadastral, fields, ['unit_id', 'id'])
            FeCadastral.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_land_parcel(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeLandParcel, fields, ['unit_id', 'id'])
            FeLandParcel.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_fract_land_parcel(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeFractLandParcel, fields, ['unit_id', 'id'])
            FeFractLandParcel.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_fe_fract_edil_parcel(self, fields):
        legacy_unit_id = fields.get('unit_id')
        new_unit_id = self.id_map.get((Unit, str(legacy_unit_id)))
        if new_unit_id:
            clean_fields = self.clean_fields(FeFractEdilParcel, fields, ['unit_id', 'id'])
            FeFractEdilParcel.objects.create(unit_id=new_unit_id, **clean_fields)

    def import_event(self, model_name, fields):
        """Estremi cronologici di complessi, unità, produttori e conservatori."""
        owner_class = {'fond_event': Fond, 'unit_event': Unit,
                       'creator_event': Creator, 'custodian_event': Custodian}[model_name]
        key = f'{owner_class._meta.model_name}_id'
        owner_id = self.id_map.get((owner_class, str(fields.get('legacy_id') or fields.get(key))))
        if owner_id:
            Event.objects.create(
                content_type=ContentType.objects.get_for_model(owner_class), object_id=owner_id,
                **self.clean_fields(Event, fields, ['legacy_id']))

    def import_biog_hist(self, fields):
        owner_class = {c.__name__: c for c in (Fond, Unit, Creator, Custodian)}.get(fields.get('attachable_type'))
        owner_id = self.id_map.get((owner_class, str(fields.get('legacy_id'))))
        if owner_id:
            BiogHist.objects.create(
                content_type=ContentType.objects.get_for_model(owner_class), object_id=owner_id,
                **self.clean_fields(BiogHist, fields, ['legacy_id']))

    def import_anag_identifier(self, fields):
        person_id = self.id_map.get((Anagraphic, str(fields.get('legacy_id'))))
        if person_id:
            AnagIdentifier.objects.create(
                anagraphic_id=person_id, **self.clean_fields(AnagIdentifier, fields, ['anagraphic_id']))

    def process_pending_iccd_authors(self):
        """Dopo le schede ICCD: nei file Ruby gli autori vengono prima."""
        for fields in self.pending_iccd_authors:
            unit_id = self.id_map.get((Unit, str(fields.get('legacy_id') or fields.get('unit_id'))))
            values = {k: fields.get(k) for k in ('name', 'role', 'biography', 'autm')}
            if unit_id and any(values.values()):
                values['name'] = values['name'] or ''
                author = IccdAuthor.objects.filter(**values).first() or IccdAuthor.objects.create(**values)
                description, _ = IccdDescription.objects.get_or_create(unit_id=unit_id)
                description.authors.add(author)

    @staticmethod
    def set_lookup(clean_fields, key, name, model, column):
        """Collega una voce di riferimento per nome, creandola se manca."""
        if name:
            found = model.objects.filter(**{f'{column}__iexact': name}).first()
            clean_fields[key] = (found or model.objects.create(**{column: name})).pk

    # =========================================================================
    # Additional entity import handlers (for round-trip compatibility)
    # =========================================================================

    def import_editor(self, fields):
        clean_fields = self.clean_fields(Editor, fields, ['id', 'group_id', 'db_source'])
        # Editor uses first_name/last_name, not name/surname
        obj, _ = Editor.objects.get_or_create(
            first_name=fields.get('first_name', ''),
            last_name=fields.get('last_name', ''),
            defaults=clean_fields
        )
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Editor, str(legacy_id))] = obj.id

    def import_institution(self, fields):
        clean_fields = self.clean_fields(Institution, fields, ['group_id', 'db_source'])
        obj = Institution.objects.create(group=self.group_id, **clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Institution, str(legacy_id))] = obj.id

    def import_institution_editor(self, fields):
        legacy_institution_id = fields.get('institution_id')
        new_institution_id = self.id_map.get((Institution, str(legacy_institution_id)))
        if new_institution_id:
            clean_fields = self.clean_fields(InstitutionEditor, fields, ['institution_id', 'id'])
            InstitutionEditor.objects.create(institution_id=new_institution_id, **clean_fields)

    def import_source(self, fields):
        clean_fields = self.clean_fields(Source, fields, ['group_id', 'db_source'])
        obj = Source.objects.create(group=self.group_id, **clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Source, str(legacy_id))] = obj.id

    def import_source_url(self, fields):
        legacy_source_id = fields.get('source_id')
        new_source_id = self.id_map.get((Source, str(legacy_source_id)))
        if new_source_id:
            clean_fields = self.clean_fields(SourceUrl, fields, ['source_id', 'id'])
            SourceUrl.objects.create(source_id=new_source_id, **clean_fields)

    def import_project(self, fields):
        clean_fields = self.clean_fields(Project, fields, ['group_id', 'db_source'])
        obj = Project.objects.create(group=self.group_id, **clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Project, str(legacy_id))] = obj.id

    def import_project_url(self, fields):
        legacy_project_id = fields.get('project_id')
        new_project_id = self.id_map.get((Project, str(legacy_project_id)))
        if new_project_id:
            clean_fields = self.clean_fields(ProjectUrl, fields, ['project_id', 'id'])
            ProjectUrl.objects.create(project_id=new_project_id, **clean_fields)

    def import_project_manager(self, fields):
        legacy_project_id = fields.get('project_id')
        new_project_id = self.id_map.get((Project, str(legacy_project_id)))
        if new_project_id:
            clean_fields = self.clean_fields(ProjectManager, fields, ['project_id', 'id'])
            ProjectManager.objects.create(project_id=new_project_id, **clean_fields)

    def import_project_stakeholder(self, fields):
        legacy_project_id = fields.get('project_id')
        new_project_id = self.id_map.get((Project, str(legacy_project_id)))
        if new_project_id:
            clean_fields = self.clean_fields(ProjectStakeholder, fields, ['project_id', 'id'])
            ProjectStakeholder.objects.create(project_id=new_project_id, **clean_fields)

    def import_document_form(self, fields):
        clean_fields = self.clean_fields(DocumentForm, fields, ['group_id', 'db_source'])
        obj = DocumentForm.objects.create(group=self.group_id, **clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(DocumentForm, str(legacy_id))] = obj.id

    def import_document_form_editor(self, fields):
        legacy_document_form_id = fields.get('document_form_id')
        new_document_form_id = self.id_map.get((DocumentForm, str(legacy_document_form_id)))
        if new_document_form_id:
            clean_fields = self.clean_fields(DocumentFormEditor, fields, ['document_form_id', 'id'])
            DocumentFormEditor.objects.create(document_form_id=new_document_form_id, **clean_fields)

    def import_anagraphic(self, fields):
        clean_fields = self.clean_fields(Anagraphic, fields, ['group_id', 'db_source'])
        obj = Anagraphic.objects.create(group=self.group_id, **clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Anagraphic, str(legacy_id))] = obj.id

    def import_lang(self, fields):
        clean_fields = self.clean_fields(Lang, fields, ['group_id', 'db_source'])
        obj = Lang.objects.create(**clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Lang, str(legacy_id))] = obj.id

    def import_place(self, fields):
        clean_fields = self.clean_fields(Place, fields, ['group_id', 'db_source'])
        obj = Place.objects.create(**clean_fields)
        legacy_id = fields.get('legacy_id')
        if legacy_id:
            self.id_map[(Place, str(legacy_id))] = obj.id

    def clean_fields(self, model_class, fields, exclude_list):
        """Tiene solo i campi del modello che un AEF può legittimamente impostare.

        Restano fuori chiave primaria, file, campi gestiti dall'applicazione e
        collegamenti ad altri record (tranne le tabelle di riferimento).
        """
        excluded = set(exclude_list) | _MANAGED_FIELDS
        cleaned = {}
        for field in model_class._meta.concrete_fields:
            key = field.attname
            if key not in fields or key in excluded or field.name in excluded:
                continue
            if field.primary_key or isinstance(field, models.FileField):
                continue
            value = fields[key]
            if field.is_relation and not self.is_valid_lookup(field, value):
                continue
            # Ruby lascia vuoti campi che qui sono obbligatori: vale il valore predefinito
            if value is None and not field.null:
                continue
            cleaned[key] = value

        if self.user_id is not None:
            names = {f.name for f in model_class._meta.concrete_fields}
            cleaned.update({k: self.user_id for k in ('created_by', 'updated_by') if k in names})
        return cleaned

    @staticmethod
    def is_valid_lookup(field, value):
        if field.related_model not in _LOOKUP_MODELS:
            return False
        return isinstance(value, int) and field.related_model.objects.filter(pk=value).exists()

    def process_pending_hierarchy(self):
        for model_class, obj_id, legacy_parent_id in self.pending_hierarchy:
            parent_id = self.id_map.get((model_class, str(legacy_parent_id)))
            if parent_id:
                model_class.objects.filter(id=obj_id).update(parent_id=parent_id)
        # update() salta save(): ricalcola ancestry/ancestry_depth dai parent appena collegati
        for model_class in {mc for mc, _, _ in self.pending_hierarchy}:
            model_class.rebuild_ancestry()

    def process_pending_unit_fond_links(self):
        for unit_id, legacy_fond_id, legacy_root_fond_id in self.pending_unit_fond_links:
            fond_id = self.id_map.get((Fond, legacy_fond_id))
            root_fond_id = self.id_map.get((Fond, legacy_root_fond_id))
            updates = {}
            if fond_id: updates['fond_id'] = fond_id
            if root_fond_id: updates['root_fond_id'] = root_fond_id
            if updates:
                Unit.objects.filter(id=unit_id).update(**updates)

    def process_pending_relations(self):
        # Iterate through pending_rels to restore hierarchy and M2M
        for model_name, fields in self.pending_rels:
            if model_name == 'rel_creator_fond':
                self.restore_rel(RelCreatorFond, fields, (Creator, 'legacy_creator_id', 'creator'), (Fond, 'legacy_fond_id', 'fond'))
            elif model_name == 'rel_custodian_fond':
                self.restore_rel(RelCustodianFond, fields, (Custodian, 'legacy_custodian_id', 'custodian'), (Fond, 'legacy_fond_id', 'fond'))
            elif model_name == 'rel_unit_heading':
                self.restore_rel(RelUnitHeading, fields, (Unit, 'legacy_unit_id', 'unit'), (Heading, 'legacy_heading_id', 'heading'))
            elif model_name == 'rel_fond_heading':
                self.restore_rel(RelFondHeading, fields, (Fond, 'legacy_fond_id', 'fond'), (Heading, 'legacy_heading_id', 'heading'))
            elif model_name == 'rel_creator_creator':
                self.restore_rel(RelCreatorCreator, fields, (Creator, 'legacy_creator_id', 'creator'), (Creator, 'legacy_related_creator_id', 'related_creator'),
                                 association_type=fields.get('association_type')
                                 or ruby_name(ASSOCIATION_TYPES, fields.get('creator_association_type_id')))
            elif model_name == 'rel_creator_institution':
                self.restore_rel(RelCreatorInstitution, fields, (Creator, 'legacy_creator_id', 'creator'), (Institution, 'legacy_institution_id', 'institution'))
            elif model_name == 'rel_creator_source':
                self.restore_rel(RelCreatorSource, fields, (Creator, 'legacy_creator_id', 'creator'), (Source, 'legacy_source_id', 'source'))
            elif model_name == 'rel_custodian_source':
                self.restore_rel(RelCustodianSource, fields, (Custodian, 'legacy_custodian_id', 'custodian'), (Source, 'legacy_source_id', 'source'))
            elif model_name == 'rel_fond_source':
                self.restore_rel(RelFondSource, fields, (Fond, 'legacy_fond_id', 'fond'), (Source, 'legacy_source_id', 'source'))
            elif model_name == 'rel_unit_source':
                self.restore_rel(RelUnitSource, fields, (Unit, 'legacy_unit_id', 'unit'), (Source, 'legacy_source_id', 'source'))
            elif model_name == 'rel_fond_document_form':
                self.restore_rel(RelFondDocumentForm, fields, (Fond, 'legacy_fond_id', 'fond'), (DocumentForm, 'legacy_document_form_id', 'document_form'))
            elif model_name == 'rel_project_fond':
                self.restore_rel(RelProjectFond, fields, (Project, 'legacy_project_id', 'project'), (Fond, 'legacy_fond_id', 'fond'))
            elif model_name == 'rel_unit_anagraphic':
                self.restore_rel(RelUnitAnagraphic, fields, (Unit, 'legacy_unit_id', 'unit'), (Anagraphic, 'legacy_anagraphic_id', 'anagraphic'))

    def restore_rel(self, rel_model, fields, left_spec, right_spec, **values):
        left_class, left_legacy_key, left_attr = left_spec
        right_class, right_legacy_key, right_attr = right_spec
        
        left_id = self.id_map.get((left_class, str(fields.get(left_legacy_key))))
        right_id = self.id_map.get((right_class, str(fields.get(right_legacy_key))))
        
        if hasattr(rel_model, 'pages'):
            values['pages'] = fields.get('pages')
        if left_id and right_id:
            rel_model.objects.get_or_create(**{
                f"{left_attr}_id": left_id,
                f"{right_attr}_id": right_id,
                **values,
            })
