"""Ricerca nelle schede: usata dalla ricerca globale e da quella avanzata.

Si cerca direttamente nel database, quindi si trovano subito anche le modifiche appena salvate.
Il confronto non distingue maiuscole, accenti e apostrofi tipografici ("citta" trova "Città"):
lo fa la funzione SQL `archimista_contains`, registrata a ogni connessione SQLite.
"""

import re
import unicodedata

from django.db.backends.signals import connection_created
from django.db.models import BooleanField, F, Func, OuterRef, Q, Subquery, Value
from django.dispatch import receiver

from archimista_python.archive import models as m
from archimista_python.archive.models import (
    Creator, CreatorName, Custodian, CustodianName, Fond, Heading, Project, Source, Unit,
)

MAX_WORDS = 10
MAX_TEXT = 500
SNIPPET_BEFORE, SNIPPET_AFTER = 80, 200

MODES = {'all': 'Tutte le parole', 'any': 'Almeno una parola', 'phrase': 'Frase esatta'}
FIELD_LABELS = {
    'name': 'Titolo / denominazione',
    'content': 'Contenuto / descrizione / storia',
    'reference': 'Segnature e identificativi',
    'notes': 'Altri campi e note',
    'sc2': 'Schede speciali SC2',
    'iccd': 'Scheda ICCD',
    'special': 'Fascicolo personale ed edilizia',
    'dates': 'Estremi cronologici',
    'editors': 'Compilatori',
}

EDITOR = ['name', 'qualifier', 'editing_type']
URL = ['url', 'note']
EVENT = ['start_date_display', 'end_date_display', 'legacy_display_date', 'start_date_place', 'end_date_place', 'note']
BIOGRAPHY = ['abstract', 'body', 'note']
IDENTIFIER = ['identifier', 'identifier_source', 'note']

# Per ogni tipo e gruppo di campi: (modello, percorso verso la scheda, colonne).
# Percorso 'pk' = colonne della scheda stessa.
FIELDS = {
    'fond': {
        'name': [(Fond, 'pk', ['name']), (m.FondName, 'fond', ['name', 'patronymic', 'nickname'])],
        'content': [(Fond, 'pk', ['description', 'abstract', 'history']), (m.BiogHist, 'fond', BIOGRAPHY)],
        'reference': [(m.FondIdentifier, 'fond', IDENTIFIER)],
        'dates': [(m.Event, 'fond', EVENT)],
        'notes': [
            (Fond, 'pk', ['fond_type', 'extent', 'arrangement_note', 'related_materials',
                          'access_condition', 'access_condition_note', 'use_condition',
                          'use_condition_note', 'type_materials', 'preservation',
                          'preservation_note', 'description_type', 'note']),
            (m.FondName, 'fond', ['note']),
            (m.FondOwner, 'fond', ['owner']),
            (m.FondUrl, 'fond', URL),
        ],
        'editors': [(m.FondEditor, 'fond', EDITOR)],
    },
    'unit': {
        'name': [(Unit, 'pk', ['title'])],
        'content': [(Unit, 'pk', ['content'])],
        'reference': [
            (Unit, 'pk', ['reference_number', 'tmp_reference_string', 'tmp_reference_number',
                          'folder_number', 'file_number']),
            (m.UnitIdentifier, 'unit', IDENTIFIER),
            (m.UnitOtherReferenceNumber, 'unit', ['other_reference_number', 'qualifier', 'note']),
        ],
        'dates': [(m.Event, 'unit', EVENT)],
        'notes': [
            (Unit, 'pk', [
                'unit_type', 'extent', 'medium', 'physical_type', 'physical_description',
                'physical_container_type', 'physical_container_title', 'physical_container_number',
                'arrangement_note', 'related_materials', 'preservation', 'preservation_note',
                'restoration', 'access_condition', 'access_condition_note', 'use_condition',
                'use_condition_note', 'note']),
            (m.UnitDamage, 'unit', ['code', 'note']),
            (m.UnitUrl, 'unit', URL),
        ],
        'sc2': [
            (m.Sc2, 'unit', ['sgti', 'cmmr', 'lrc', 'lrd', 'mtce', 'sdtt', 'sdts', 'dpgf', 'ort', 'sca']),
            (m.Sc2TextualElement, 'unit', ['isri']),
            (m.Sc2VisualElement, 'unit', ['stmd']),
            (m.Sc2Author, 'unit', ['autn', 'autr', 'auta']),
            (m.Sc2AttributionReason, 'sc2_author__unit', ['autm']),
            (m.Sc2Technique, 'unit', ['mtct']),
            (m.Sc2Scale, 'unit', ['sca']),
            (m.Sc2Commission, 'unit', ['cmmc']),
            (m.Sc2CommissionName, 'sc2_commission__unit', ['cmmn']),
        ],
        'iccd': [
            (m.IccdDescription, 'unit', ['denomination', 'object_type', 'category', 'age_century', 'esc', 'sgtd',
                                         'utf', 'uto', 'pvc', 'ldcn', 'ldcu', 'ldcm']),
            (m.IccdTechSpec, 'unit', ['mtcm', 'mtct', 'mtc', 'mtx']),
            (m.IccdSubject, 'iccd_description__unit', ['subject', 'subject_type']),
            (m.IccdAuthor, 'iccddescription__unit', ['name', 'role', 'autm', 'biography']),
            (m.IccdDamage, 'unit', ['code', 'description']),
        ],
        'special': [
            (Unit, 'pk', ['fsc_name', 'fsc_surname']),
            (m.FscOrganization, 'unit', ['organization']),
            (m.FscNationality, 'unit', ['nationality']),
            (m.FscCode, 'unit', ['code', 'note']),
            (m.FscOpen, 'unit', ['open', 'note']),
            (m.FscClose, 'unit', ['close', 'note']),
            (m.FeIdentification, 'unit', ['code', 'file_year', 'category', 'identification_class']),
            (m.FeContext, 'unit', ['number', 'sub_number', 'classification', 'applicant', 'request',
                                   'license_number', 'license_year', 'protocol_number',
                                   'habitability_number', 'habitability_year']),
            (m.FeOpera, 'unit', ['status', 'building_name', 'building_type', 'place_name', 'place_type',
                                 'house_number', 'district']),
            (m.FeDesigner, 'unit', ['designer_name', 'designer_role']),
            (m.FeCadastral, 'unit', ['way_code', 'cadastral_municipality', 'municipality_code', 'paper_code']),
            (m.FeLandParcel, 'unit', ['land_parcel_number']),
            (m.FeFractLandParcel, 'unit', ['fract_land_parcel_number', 'edil_parcel_number']),
            (m.FeFractEdilParcel, 'unit', ['fract_edil_parcel_number', 'material_portion']),
        ],
        'editors': [(m.UnitEditor, 'unit', EDITOR)],
    },
    'creator': {
        'name': [(CreatorName, 'creator', ['name', 'first_name', 'last_name', 'patronymic', 'nickname'])],
        'content': [(Creator, 'pk', ['abstract', 'history']), (m.BiogHist, 'creator', BIOGRAPHY)],
        'reference': [(m.CreatorIdentifier, 'creator', IDENTIFIER)],
        'dates': [(m.Event, 'creator', EVENT)],
        'notes': [
            (Creator, 'pk', ['residence', 'legal_status', 'note']),
            (CreatorName, 'creator', ['note', 'note_p', 'note_cf']),
            (m.CreatorLegalStatus, 'creator', ['legal_status', 'note']),
            (m.CreatorActivity, 'creator', ['activity', 'note']),
            (m.CreatorUrl, 'creator', URL),
        ],
        'editors': [(m.CreatorEditor, 'creator', EDITOR)],
    },
    'custodian': {
        'name': [(CustodianName, 'custodian', ['name'])],
        'content': [(Custodian, 'pk', ['history', 'holdings']), (m.BiogHist, 'custodian', BIOGRAPHY)],
        'reference': [(m.CustodianIdentifier, 'custodian', IDENTIFIER)],
        'dates': [(m.Event, 'custodian', EVENT)],
        'notes': [
            (Custodian, 'pk', ['legal_status', 'owner', 'contact_person', 'administrative_structure',
                               'collecting_policies', 'accessibility', 'services']),
            (CustodianName, 'custodian', ['note']),
            (m.CustodianOwner, 'custodian', ['owner']),
            (m.CustodianBuilding, 'custodian', ['name', 'custodian_building_type', 'description', 'address',
                                                'postcode', 'city', 'state', 'country']),
            (m.CustodianContact, 'custodian', ['contact', 'contact_note']),
            (m.CustodianUrl, 'custodian', URL),
        ],
        'editors': [(m.CustodianEditor, 'custodian', EDITOR)],
    },
    'heading': {
        'name': [(Heading, 'pk', ['name'])],
        'notes': [(Heading, 'pk', ['dates', 'qualifier', 'heading_type'])],
    },
    'anagraphic': {
        'name': [(m.Anagraphic, 'pk', ['surname', 'name'])],
        'reference': [(m.AnagIdentifier, 'anagraphic', ['identifier', 'qualifier'])],
        'notes': [(m.Anagraphic, 'pk', ['anagraphic_type', 'start_date_place', 'end_date_place'])],
    },
    'source': {
        'name': [(Source, 'pk', ['title', 'short_title', 'author'])],
        'content': [(Source, 'pk', ['abstract'])],
        'notes': [(Source, 'pk', ['editor', 'publisher', 'place', 'date_string', 'related_item',
                                  'related_item_specs', 'institution', 'volume', 'book_title', 'issue',
                                  'pages', 'legacy_description', 'legacy_authors', 'periodical']),
                  (m.SourceUrl, 'source', URL)],
        'reference': [(Source, 'pk', ['identifier'])],
    },
    'institution': {
        'name': [(m.Institution, 'pk', ['name'])],
        'content': [(m.Institution, 'pk', ['description'])],
        'reference': [(m.Institution, 'pk', ['identifier', 'identifier_source'])],
        'notes': [(m.Institution, 'pk', ['note'])],
        'editors': [(m.InstitutionEditor, 'institution', EDITOR)],
    },
    'document_form': {
        'name': [(m.DocumentForm, 'pk', ['name'])],
        'content': [(m.DocumentForm, 'pk', ['description'])],
        'reference': [(m.DocumentForm, 'pk', ['identifier', 'identifier_source'])],
        'notes': [(m.DocumentForm, 'pk', ['note'])],
        'editors': [(m.DocumentFormEditor, 'document_form', EDITOR)],
    },
    'project': {
        'name': [(Project, 'pk', ['name'])],
        'content': [(Project, 'pk', ['description'])],
        'notes': [(Project, 'pk', ['project_type', 'note']),
                  (m.ProjectManager, 'project', ['name', 'qualifier']),
                  (m.ProjectStakeholder, 'project', ['name', 'qualifier']),
                  (m.ProjectUrl, 'project', URL)],
    },
}
TYPES = list(FIELDS)
MODELS = {'fond': Fond, 'unit': Unit, 'creator': Creator, 'custodian': Custodian,
          'heading': Heading, 'anagraphic': m.Anagraphic, 'source': Source, 'institution': m.Institution,
          'document_form': m.DocumentForm, 'project': Project}

# Come ogni tipo di scheda si collega ai complessi, per il filtro per complesso
FOND_PATHS = {
    'fond': ['pk'],
    'unit': ['fond_id'],
    'creator': ['rel_creator_fonds__fond_id'],
    'custodian': ['rel_custodian_fonds__fond_id'],
    'heading': ['rel_fond_headings__fond_id', 'rel_unit_headings__unit__fond_id'],
    'source': ['rel_fond_sources__fond_id', 'rel_unit_sources__unit__fond_id'],
    'project': ['rel_project_fonds__fond_id'],
    'anagraphic': ['rel_unit_anagraphics__unit__fond_id'],
    'institution': ['rel_creator_institutions__creator__rel_creator_fonds__fond_id'],
    'document_form': ['rel_fond_document_forms__fond_id'],
}
CREATOR_TYPES = ('P', 'F', 'C')


# ─── Confronto dei testi ────────────────────────────────────────────────

_MARKS = re.compile('[\u0300-\u036f]+')
_APOSTROPHES = str.maketrans('’‘ʼ', "'''")


def _simplify(text):
    """Senza accenti né maiuscole; gli spazi restano come sono."""
    if not text.isascii():
        text = _MARKS.sub('', unicodedata.normalize('NFKD', text)).translate(_APOSTROPHES)
    return text.casefold()


def fold(text):
    """Come _simplify, con gli spazi ripetuti e gli a capo ridotti a uno spazio."""
    return ' '.join(_simplify(str(text)).split())


def _fold_with_positions(text):
    """Come fold(), con la posizione nel testo originale di ogni carattere prodotto."""
    chars, positions = [], []
    for i, char in enumerate(text):
        for c in _simplify(char):
            if c.isspace():
                c = ' '
            if c == ' ' and (not chars or chars[-1] == ' '):
                continue
            chars.append(c)
            positions.append(i)
    return ''.join(chars), positions


def _sql_contains(needle, *values):
    # il testo intero si normalizza solo se serve: su decine di migliaia di schede conta
    simplify = fold if ' ' in needle else _simplify
    return any(needle in simplify(str(v)) for v in values if v not in (None, ''))


@receiver(connection_created, dispatch_uid='archive_search_function')
def register_sql_function(sender, connection, **kwargs):
    if connection.vendor == 'sqlite':
        connection.connection.create_function('archimista_contains', -1, _sql_contains, deterministic=True)


def contains(word, columns):
    return Func(Value(word), *[F(c) for c in columns],
                function='archimista_contains', output_field=BooleanField())


def highlight(text, words, snippet=False):
    """Divide il testo in pezzi (testo, trovato). Con snippet=True solo i dintorni del primo."""
    text = str(text or '')
    folded, positions = _fold_with_positions(text)
    spans = []
    for word in words:
        start = folded.find(word)
        while start >= 0:
            spans.append((positions[start], positions[start + len(word) - 1] + 1))
            start = folded.find(word, start + len(word))
    spans.sort()
    begin, end = 0, len(text)
    if snippet:
        first = spans[0][0] if spans else 0
        begin = max(0, first - SNIPPET_BEFORE)
        end = min(len(text), first + SNIPPET_AFTER)
    parts, pos = [], begin
    if begin > 0:
        parts.append(('…', False))
    for a, b in spans:
        a, b = max(a, pos), min(b, end)
        if a >= b:
            continue
        if a > pos:
            parts.append((text[pos:a], False))
        parts.append((text[a:b], True))
        pos = b
    if pos < end:
        parts.append((text[pos:end], False))
    if end < len(text):
        parts.append(('…', False))
    return parts


# ─── Complessi ──────────────────────────────────────────────────────────

def fond_tree():
    """Complessi non nel cestino in ordine d'albero: [(id, nome, profondità)].

    Un complesso sotto un altro cestinato non compare.
    """
    children = {}
    rows = Fond.objects.filter(trashed=False).order_by('position', 'name', 'pk')
    for pk, parent_id, name in rows.values_list('pk', 'parent_id', 'name'):
        children.setdefault(parent_id, []).append((pk, name))
    result = []
    stack = [(pk, name, 0) for pk, name in reversed(children.get(None, []))]
    while stack:
        pk, name, depth = stack.pop()
        result.append((pk, name, depth))
        stack.extend((c, n, depth + 1) for c, n in reversed(children.get(pk, [])))
    return result


def _subtree(tree, fond_id):
    ids, base = [], None
    for pk, _name, depth in tree:
        if base is None:
            if pk == fond_id:
                base = depth
                ids.append(pk)
        elif depth > base:
            ids.append(pk)
        else:
            break
    return ids


# ─── Ricerca ────────────────────────────────────────────────────────────

class RecordSearch:
    def __init__(self, text='', mode='all', field='', types=None, fond_id=None,
                 unit_type='', creator_type='', published_only=False, skip=()):
        """skip: gruppi di campi da non cercare, se non richiesti con field."""
        self.text = ' '.join(str(text or '').split())[:MAX_TEXT]
        self.mode = mode if mode in MODES else 'all'
        self.field = field if field in FIELD_LABELS else ''
        self.skip = skip
        self.types = [t for t in TYPES if types is None or t in types]
        self.fond_id = fond_id
        self.unit_type = unit_type
        self.creator_type = creator_type if creator_type in CREATOR_TYPES else ''
        self.published_only = published_only
        folded = fold(self.text)
        if self.mode == 'phrase':
            self.words = [folded] if folded else []
        else:
            self.words = list(dict.fromkeys(folded.split()))[:MAX_WORDS]
        self.fonds = fond_tree()
        self._ids = {}

    def _groups(self, kind):
        return {k: v for k, v in FIELDS[kind].items() if k == self.field or not self.field and k not in self.skip}

    def _text_condition(self, kind):
        """'all': ogni parola in almeno un campo; 'any': almeno una; 'phrase': una sola, intera."""
        condition = None
        for word in self.words:
            found = Q(pk__in=[])
            for specs in self._groups(kind).values():
                for model, path, columns in specs:
                    match = Q(contains(word, columns))
                    if path != 'pk':
                        match = Q(pk__in=model.objects.filter(match).values(path))
                    found |= match
            if condition is None:
                condition = found
            else:
                condition = condition | found if self.mode == 'any' else condition & found
        return condition

    def queryset(self, kind):
        qs = MODELS[kind].objects.all()
        if self.field and self.field not in FIELDS[kind]:
            return qs.none()
        visible = [pk for pk, _name, _depth in self.fonds]
        if kind == 'fond':
            qs = qs.filter(pk__in=visible)
        elif kind == 'unit':
            # le unità senza complesso restano visibili, quelle di complessi cestinati no
            qs = qs.filter(Q(fond_id__isnull=True) | Q(fond_id__in=visible))
        if self.fond_id is not None:
            ids = _subtree(self.fonds, self.fond_id)
            linked = Q()
            for path in FOND_PATHS[kind]:
                linked |= Q(pk__in=MODELS[kind].objects.filter(**{f'{path}__in': ids}).values('pk'))
            qs = qs.filter(linked)
        if kind == 'unit' and self.unit_type:
            qs = qs.filter(Q(unit_type=self.unit_type) | Q(unit_type_term__term_value=self.unit_type))
        if kind == 'creator' and self.creator_type:
            qs = qs.filter(creator_type=self.creator_type)
        if self.published_only and any(f.name == 'published' for f in MODELS[kind]._meta.fields):
            qs = qs.filter(published=True)
        condition = self._text_condition(kind)
        return self._ordered(kind, qs if condition is None else qs.filter(condition))

    @staticmethod
    def _ordered(kind, qs):
        if kind == 'unit':
            return qs.order_by('fond__name', 'sequence_number', 'pk')
        if kind in ('creator', 'custodian'):
            model = CreatorName if kind == 'creator' else CustodianName
            columns = ['name', 'last_name'] if kind == 'creator' else ['name']
            names = model.objects.filter(**{kind: OuterRef('pk')}).order_by('-preferred', 'pk')
            qs = qs.annotate(**{f'_sort_{c}': Subquery(names.values(c)[:1]) for c in columns})
            return qs.order_by(*[f'_sort_{c}' for c in columns], 'pk')
        if kind == 'anagraphic':
            return qs.order_by('surname', 'name', 'pk')
        return qs.order_by('title' if kind == 'source' else 'name', 'pk')

    def ids(self, kind):
        if kind not in self._ids:
            self._ids[kind] = list(self.queryset(kind).values_list('pk', flat=True))
        return self._ids[kind]

    def counts(self):
        return {kind: len(self.ids(kind)) for kind in self.types}

    def keys(self):
        """Tutti i risultati come [(tipo, id)], senza limiti di numero."""
        return [(kind, pk) for kind in self.types for pk in self.ids(kind)]

    def rows(self, keys):
        """Dati da mostrare per i risultati di una pagina, nello stesso ordine di `keys`."""
        rows = {}
        for kind in self.types:
            pks = [pk for k, pk in keys if k == kind]
            if not pks:
                continue
            snippets = self._snippets(kind, pks)
            qs = MODELS[kind].objects.filter(pk__in=pks)
            if kind == 'unit':
                qs = qs.select_related('fond')
            elif kind in ('creator', 'custodian'):
                qs = qs.prefetch_related(f'{kind}_names')
            for obj in qs:
                label, text = snippets.get(obj.pk, ('', ''))
                rows[(kind, obj.pk)] = {
                    'type': kind,
                    'obj': obj,
                    'url_name': f'archive:{kind}_detail',
                    'title': highlight(display_name(kind, obj), self.words),
                    'field': label,
                    'snippet': highlight(text, self.words, snippet=True),
                }
        return [rows[key] for key in keys if key in rows]

    def _snippets(self, kind, pks):
        """Primo campo, titolo escluso, che contiene una delle parole: {id: (etichetta, testo)}."""
        found = {}
        for group, specs in self._groups(kind).items():
            for model, path, columns in specs:
                # il titolo è già evidenziato nel risultato; gli altri nomi no
                if not self.words or (group == 'name' and path == 'pk'):
                    continue
                rows = model.objects.filter(**{f'{path}__in': pks}).order_by('pk')
                for owner, *values in rows.values_list(path, *columns):
                    if owner in found:
                        continue
                    for value in values:
                        if value and any(w in fold(value) for w in self.words):
                            found[owner] = (FIELD_LABELS[group], value)
                            break
        return found


def display_name(kind, obj):
    if kind in ('creator', 'custodian'):
        names = sorted(getattr(obj, f'{kind}_names').all(), key=lambda n: (not n.preferred, n.pk))
        for n in names:
            text = n.name or ' '.join(filter(None, [getattr(n, 'last_name', ''), getattr(n, 'first_name', '')]))
            if text:
                return text
        return 'Senza nome'
    if kind == 'unit':
        return obj.title or 'Senza titolo'
    if kind == 'source':
        return obj.title or obj.short_title or obj.author or 'Senza titolo'
    if kind == 'anagraphic':
        return ' '.join(filter(None, [obj.surname, obj.name])) or 'Senza nome'
    return obj.name or 'Senza nome'
