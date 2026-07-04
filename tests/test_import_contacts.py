import json
import os
import tempfile

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.core.management import call_command

from registration.models import (
    LegalRepresentative,
    Pupil,
    PupilLegalRepresentative,
    RegistrationCampaign,
    RegistrationFile,
)


FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "tests", "fixtures", "import_parents_sample.json"
)

DEMO_JSON = {
    "contacts": [
        {
            "enfants": [{"prenom": "Jean", "nom": "DUPONT"}],
            "mere": {
                "prenom": "Marie",
                "nom": "DUPONT",
                "tel": "06.01.02.03.04",
                "email": "marie.dupont@example.com",
                "adresse": "1 rue des Lilas, 75001 Paris",
            },
            "pere": {
                "prenom": "Paul",
                "nom": "DUPONT",
                "tel": "06.05.06.07.08",
                "email": "paul.dupont@example.com",
            },
        },
        {
            "enfants": [
                {"prenom": "Lucas", "nom": "MARTIN"},
                {"prenom": "Léa", "nom": "MARTIN"},
            ],
            "mere": {
                "prenom": "Sophie",
                "nom": "MARTIN",
                "tel": "07.12.34.56.78",
                "email": "sophie.martin@test.fr",
                "adresse": "12 avenue de la République, 69002 Lyon",
            },
            "pere": {
                "prenom": "Marc",
                "nom": "MARTIN",
                "tel": "07.87.65.43.21",
                "email": "marc.martin@test.fr",
            },
        },
    ]
}


def make_temp_json(data: dict) -> str:
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(data, f)
    f.flush()
    return f.name


def run_command(json_path: str, campaign_year: int = None, **kwargs) -> list[str]:
    out = []
    opts = {"stdout": OutWriter(out)}
    if campaign_year is not None:
        opts["campaign_year"] = campaign_year
    call_command("import_contacts", json_path, **opts)
    return out


class OutWriter:
    def __init__(self, out_list):
        self._out = out_list

    def write(self, s):
        self._out.append(s)


def out_writer(out_list):
    return OutWriter(out_list)


class ImportContactsTestCase(TestCase):
    """Tests pour la commande import_contacts."""

    def setUp(self):
        self.max_examples = 2

    def test_import_creates_users(self):
        """Des User sont créés pour chaque parent du JSON."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            self.assertEqual(User.objects.count(), 4)
        finally:
            os.unlink(json_path)

    def test_import_creates_legal_representatives(self):
        """Des LegalRepresentative sont créés pour mere et pere."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            self.assertEqual(LegalRepresentative.objects.count(), 4)
        finally:
            os.unlink(json_path)

    def test_import_creates_pupils(self):
        """Des Pupil sont créés pour chaque enfant."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            self.assertEqual(Pupil.objects.count(), 3)
        finally:
            os.unlink(json_path)

    def test_import_creates_campaign(self):
        """Une RegistrationCampaign est créée (ou réutilisée)."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            self.assertEqual(RegistrationCampaign.objects.count(), 1)
        finally:
            os.unlink(json_path)

    def test_import_creates_registration_files(self):
        """Un RegistrationFile est créé par élève."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            self.assertEqual(RegistrationFile.objects.count(), 3)
        finally:
            os.unlink(json_path)

    def test_import_creates_pupil_legal_representative_links(self):
        """Chaque enfant est lié à ses représentants via PupilLegalRepresentative."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            # Famille DUPONT : Jean a mere + pere
            dupont_pere = LegalRepresentative.objects.get(user__email="paul.dupont@example.com")
            dupont_mere = LegalRepresentative.objects.get(user__email="marie.dupont@example.com")
            jean = Pupil.objects.get(firstname="Jean", lastname="DUPONT")
            self.assertTrue(
                PupilLegalRepresentative.objects.filter(pupil=jean, legal_representative=dupont_mere).exists()
            )
            self.assertTrue(
                PupilLegalRepresentative.objects.filter(pupil=jean, legal_representative=dupont_pere).exists()
            )
            # Famille MARTIN : Lucas + Léa ont mere + pere
            martin_mere = LegalRepresentative.objects.get(user__email="sophie.martin@test.fr")
            martin_pere = LegalRepresentative.objects.get(user__email="marc.martin@test.fr")
            lucas = Pupil.objects.get(firstname="Lucas", lastname="MARTIN")
            lea = Pupil.objects.get(firstname="Léa", lastname="MARTIN")
            self.assertTrue(
                PupilLegalRepresentative.objects.filter(pupil=lucas, legal_representative=martin_mere).exists()
            )
            self.assertTrue(
                PupilLegalRepresentative.objects.filter(pupil=lucas, legal_representative=martin_pere).exists()
            )
            self.assertTrue(
                PupilLegalRepresentative.objects.filter(pupil=lea, legal_representative=martin_mere).exists()
            )
        finally:
            os.unlink(json_path)

    def test_father_address_copied_from_mother(self):
        """L'adresse du père est recopieée depuis la mère si elle est absente."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            pere = LegalRepresentative.objects.get(user__email="paul.dupont@example.com")
            mere = LegalRepresentative.objects.get(user__email="marie.dupont@example.com")
            self.assertEqual(pere.address, "1 rue des Lilas, 75001 Paris")
            self.assertEqual(mere.address, "1 rue des Lilas, 75001 Paris")
        finally:
            os.unlink(json_path)

    def test_idempotent_rerun_creates_no_duplicates(self):
        """Lancer deux fois la commande ne crée pas de doublons."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            self.assertEqual(User.objects.count(), 4)
            self.assertEqual(Pupil.objects.count(), 3)
            self.assertEqual(LegalRepresentative.objects.count(), 4)
            run_command(json_path)
            self.assertEqual(User.objects.count(), 4)
            self.assertEqual(Pupil.objects.count(), 3)
            self.assertEqual(LegalRepresentative.objects.count(), 4)
        finally:
            os.unlink(json_path)

    def test_idempotent_skips_existing_email(self):
        """Un parent déjà présent par email n'est pas recréé."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)
            # Le 2e run ne crée pas de nouvel utilisateur
            count_before = User.objects.count()
            run_command(json_path)
            self.assertEqual(User.objects.count(), count_before)
        finally:
            os.unlink(json_path)

    def test_existing_address_not_overwritten(self):
        """L'adresse existante en base n'est pas écrasée par l'import."""
        # 1. Créer la mère DUPONT manuellement avec une adresse différente du JSON
        dupont_user = User.objects.create_user(
            username="marie.dupont@example.com",
            email="marie.dupont@example.com",
            password="test",
        )
        existing_address = "99 avenue des Châtaigniers, 31000 Toulouse"
        LegalRepresentative.objects.create(
            user=dupont_user,
            firstname="Marie",
            lastname="DUPONT",
            address=existing_address,
            phone_mobile="06 00 00 00 00",
        )

        # 2. Lancer l'import (le JSON a une adresse différente)
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path)

            # 3. Vérifier que l'adresse en base n'a PAS été écrasée
            dupont = LegalRepresentative.objects.get(user__email="marie.dupont@example.com")
            self.assertEqual(dupont.address, existing_address)
        finally:
            os.unlink(json_path)

    def test_missing_fields_left_blank(self):
        """Les champs absents du JSON restent à None/blank."""
        data = {
            "contacts": [
                {
                    "enfants": [{"prenom": "Sans", "nom": "PARENT"}],
                    "mere": {
                        "prenom": "Seule",
                        "nom": "PARENT",
                        # email, tel, adresse manquants
                    },
                    # pere absent
                }
            ]
        }
        json_path = make_temp_json(data)
        try:
            run_command(json_path)
            rep = LegalRepresentative.objects.get(user__first_name="Seule")
            self.assertEqual(rep.phone_mobile, None)
            self.assertEqual(rep.address, None)
        finally:
            os.unlink(json_path)

    def test_uses_sample_fixture(self):
        """Le fichier fixture livrée avec le projet est importable."""
        if not os.path.exists(FIXTURE_PATH):
            self.skipTest(f"Fixture non trouvée : {FIXTURE_PATH}")
        out = []
        call_command("import_contacts", FIXTURE_PATH, stdout=OutWriter(out))
        self.assertEqual(Pupil.objects.count(), 3)
        self.assertEqual(LegalRepresentative.objects.count(), 4)

    def test_custom_campaign_year(self):
        """--campaign-year crée une campagne sur l'année spécifiée."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            run_command(json_path, campaign_year=2024)
            campaign = RegistrationCampaign.objects.get()
            self.assertEqual(str(campaign.year), "2024-09-01")
        finally:
            os.unlink(json_path)

    def test_command_output_contains_stats(self):
        """La commande affiche un résumé avec les stats."""
        json_path = make_temp_json(DEMO_JSON)
        try:
            out = []
            call_command("import_contacts", json_path, stdout=OutWriter(out))
            output = "".join(out)
            self.assertIn("familles", output)
            self.assertIn("élèves", output)
            self.assertIn("représentants", output)
        finally:
            os.unlink(json_path)
