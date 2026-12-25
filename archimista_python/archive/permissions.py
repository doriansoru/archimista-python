"""Ruoli: amministratore, redattore, sola lettura.

- L'amministratore è chi ha is_superuser: è l'unica fonte, quindi il ruolo mostrato
  e quello applicato non possono divergere. Gli altri ruoli stanno in UserProfile.role.
- I permessi si applicano in RolePermissionMiddleware, prima di ogni vista.
- Per la sola lettura vale un elenco di viste consentite: una vista nuova non elencata
  resta chiusa finché qualcuno non decide di aprirla.
"""

from contextvars import ContextVar

ADMIN = 'admin'
EDITOR = 'editor'
READER = 'reader'

ROLE_CHOICES = [
    (READER, 'Sola lettura'),
    (EDITOR, 'Redattore'),
    (ADMIN, 'Amministratore'),
]

# Viste riservate agli amministratori
ADMIN_VIEWS = {
    'archive:user_list', 'archive:user_create', 'archive:user_update', 'archive:user_reset_password',
}

# Viste consultabili in sola lettura (GET)
READ_VIEWS = {
    'static', 'media', 'django_select2:auto-json',
    'archive:login', 'archive:logout', 'archive:password_change', 'archive:about', 'archive:manual_index', 'archive:manual_page',
    'archive:fond_list', 'archive:fond_detail', 'archive:fond_levels', 'archive:unit_list', 'archive:unit_detail',
    'archive:creator_list', 'archive:creator_detail', 'archive:custodian_list', 'archive:custodian_detail',
    'archive:source_list', 'archive:source_detail', 'archive:institution_list', 'archive:institution_detail',
    'archive:document_form_list', 'archive:document_form_detail', 'archive:project_list', 'archive:project_detail',
    'archive:editor_list', 'archive:editor_names', 'archive:editor_detail', 'archive:heading_list', 'archive:heading_detail',
    'archive:anagraphic_list', 'archive:anagraphic_detail',
    'archive:classification_list', 'archive:classification_detail', 'archive:classification_units',
    'archive:classification_tree_data',
    'archive:digital_object_list', 'archive:digital_object_detail', 'archive:fond_digital_object_list',
    'archive:unit_digital_object_list', 'archive:creator_digital_object_list',
    'archive:custodian_digital_object_list', 'archive:source_digital_object_list',
    'archive:archive_tree', 'archive:tree_data_root', 'archive:tree_data_children',
    'archive:tree_data_children_fonds_only', 'archive:tree_trash', 'archive:tree_trashed_children',
    'archive:search', 'archive:advanced_search',
    'archive:fond_export_aef',
    'archive:export_aef', 'archive:export_units_aef', 'archive:export_units_csv',
    'archive:report_index', 'archive:report_inventory', 'archive:report_project', 'archive:report_custodian',
    'archive:report_summary', 'archive:report_units', 'archive:report_labels', 'archive:report_creators',
    'archive:quality_check_index', 'archive:quality_check_fond', 'archive:quality_check_creator',
    'archive:quality_check_custodian',
}

# Fra queste, le sole che accettano POST: non modificano l'archivio
READ_POST_VIEWS = {
    'archive:login', 'archive:logout', 'archive:password_change',
    'archive:export_aef', 'archive:export_units_aef', 'archive:export_units_csv',
    # solo la scelta dei campi, nel profilo di chi la fa
    'archive:report_inventory', 'archive:report_project', 'archive:report_custodian',
}


def get_role(user):
    """Ruolo effettivo; None se non autenticato. Nel dubbio, il meno privilegiato."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return ADMIN
    profile = getattr(user, 'archive_profile', None)
    return EDITOR if profile is not None and profile.role == EDITOR else READER


def set_role(user, role):
    """Assegna il ruolo e salva. Chi chiama deve aver verificato che l'autore sia amministratore."""
    from archimista_python.archive.models import UserProfile

    if role not in dict(ROLE_CHOICES):
        raise ValueError(f'Ruolo sconosciuto: {role!r}')
    user.is_superuser = user.is_staff = role == ADMIN
    user.save()
    # Per un amministratore il profilo resta al minimo: se perde il flag, perde tutto
    UserProfile.objects.update_or_create(
        user=user, defaults={'role': EDITOR if role == EDITOR else READER})
    user.refresh_from_db()


def is_allowed(user, view_name, method):
    """True se l'utente autenticato può chiamare la vista con questo metodo HTTP."""
    role = get_role(user)
    if role == ADMIN:
        return True
    # Il sito /admin/ di Django applica già i propri controlli (is_staff + permessi)
    if view_name.startswith('admin:'):
        return True
    if view_name in ADMIN_VIEWS:
        return False
    if role == EDITOR:
        return True
    if role == READER and view_name in READ_VIEWS:
        return method in ('GET', 'HEAD', 'OPTIONS') or view_name in READ_POST_VIEWS
    return False


# Utente della richiesta in corso, per created_by/updated_by (vedi signals.py)
current_user_id = ContextVar('archimista_current_user_id', default=None)


def role_context(request):
    """Context processor: solo per mostrare/nascondere i comandi, non è un controllo."""
    user = getattr(request, 'user', None)
    role = get_role(user) if user is not None else None
    return {
        'user_role': role,
        'user_role_label': dict(ROLE_CHOICES).get(role, ''),
        'can_edit': role in (ADMIN, EDITOR),
        'is_archive_admin': role == ADMIN,
    }
