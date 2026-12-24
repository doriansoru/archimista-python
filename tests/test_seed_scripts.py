"""Test: seed scripts e vocabolari.
COPRE: seed.py, seed_vocabularies.py, seed_admin_user.py, seed_source_types.py.
"""
import os
from tests import test, section


def run():
    section("17a. Seed vocabularies")
    from archimista_python.archive.models import SourceType, Term, Vocabulary
    from archimista_python.archive.vocabularies import SOURCE_TYPES, VOCABULARIES

    def _test_seed_vocabularies():
        """Ripristina le voci cancellate o cambiate e lascia quelle aggiunte a mano."""
        from seed_vocabularies import seed_vocabularies
        vocabulary = Vocabulary.objects.get(name='fonds.fond_type')
        Term.objects.filter(vocabulary=vocabulary, term_value='fondo').delete()
        added = Term.objects.create(vocabulary=vocabulary, term_value='aggiunta', position=99)
        seed_vocabularies()
        for name, (_, values) in VOCABULARIES.items():
            assert Term.objects.filter(vocabulary__name=name).count() == len(values) + (name == 'fonds.fond_type'), name
        added.delete()
    test("seed_vocabularies: ripristina le voci", _test_seed_vocabularies)

    def _test_vocabulary_model_fields():
        """Verifica che Vocabulary abbia i campi attesi."""
        from archimista_python.archive.models import Vocabulary
        vocab = Vocabulary(name='test.vocab', description='Test')
        assert vocab.name == 'test.vocab'
        assert vocab.description == 'Test'
    test("Vocabulary: campi del modello", _test_vocabulary_model_fields)

    def _test_term_model_fields():
        """Verifica che Term abbia i campi attesi."""
        from archimista_python.archive.models import Vocabulary, Term
        vocab = Vocabulary.objects.create(name='test_vocab')
        term = Term.objects.create(vocabulary=vocab, term_value='test term', position=1)
        assert term.term_value == 'test term'
        assert term.position == 1
    test("Term: campi del modello", _test_term_model_fields)

    section("17b. Seed source types")

    def _test_seed_source_types():
        from seed_source_types import seed_source_types
        SourceType.objects.filter(code=1001).delete()
        SourceType.objects.filter(code=2).update(source_type='altro nome')
        seed_source_types()
        assert sorted(SourceType.objects.values_list('code', 'source_type')) == sorted(x[:2] for x in SOURCE_TYPES)
    test("seed_source_types: ripristina le voci", _test_seed_source_types)

    section("17c. Seed admin user")

    def _test_seed_admin_user_runs():
        """Crea l'utente admin; se c'è già, reimposta la password. In entrambi i casi va cambiata al primo accesso."""
        from django.contrib.auth.models import User
        from archimista_python.archive.models import UserProfile
        import seed_admin_user as script
        User.objects.filter(username='admin').delete()
        for _ in ('creazione', 'reimpostazione'):
            script.seed_admin_user()
            admin = User.objects.get(username='admin')
            assert admin.is_superuser and admin.check_password(script.temp_password)
            assert UserProfile.objects.get(user=admin).must_change_password
            admin.set_password('altra')
            admin.save()
            UserProfile.objects.filter(user=admin).update(must_change_password=False)
    test("seed_admin_user: crea l'utente e reimposta la password", _test_seed_admin_user_runs)

    def _test_admin_user_exists():
        """Verifica che l'utente admin esista."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        admin = User.objects.filter(is_superuser=True).first()
        assert admin is not None, "Admin user should exist"
        assert admin.is_staff is True
        assert admin.is_superuser is True
    test("Admin user: esiste con permessi corretti", _test_admin_user_exists)

    section("17d. Seed.py (generale)")

    def _test_seed_script_exists():
        """Verifica che seed.py esista."""
        seed_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'seed.py')
        assert os.path.exists(seed_path), f"seed.py should exist at {seed_path}"
    test("seed.py: file esiste", _test_seed_script_exists)

    def _test_group_default_exists():
        """Verifica che il Group default esista."""
        from archimista_python.archive.models import Group
        group = Group.objects.filter(id=1).first()
        assert group is not None, "Group(id=1) should exist"
        assert group.name == 'Default'
    test("Group default: esiste", _test_group_default_exists)
