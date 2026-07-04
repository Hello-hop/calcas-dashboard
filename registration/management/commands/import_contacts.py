import datetime
import json

from django.contrib.auth.models import User
from django.core.management import BaseCommand

from registration.models import (
    LegalRepresentative,
    Pupil,
    PupilLegalRepresentative,
    RegistrationCampaign,
    RegistrationFile,
)
from registration.registration_enums import Grade


class Command(BaseCommand):
    help = "Importe des contacts (familles, enfants) depuis un fichier JSON"

    def add_arguments(self, parser):
        parser.add_argument("json_file", type=str, help="Chemin du fichier JSON à importer")
        parser.add_argument(
            "--campaign-year",
            type=int,
            default=None,
            help="Année de la campagne scolaire (défaut : année en cours)",
        )

    def handle(self, *args, **options):
        json_path = options["json_file"]
        campaign_year = options["campaign_year"]

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        contacts = data.get("contacts", [])
        if not contacts:
            self.stderr.write("Aucun contact trouvé dans le fichier JSON.")
            return

        if campaign_year is None:
            from datetime import date
            campaign_year = date.today().year

        # Récupère ou crée la campagne
        campaign, created = RegistrationCampaign.objects.get_or_create(
            year=f"{campaign_year}-09-01"
        )
        action = "créée" if created else "existante"
        self.stdout.write(f"  Campagne {campaign_year} : {action}")

        stats = {"families": 0, "pupils": 0, "reps": 0, "skipped": {"email": 0, "pupil": 0}}

        for contact in contacts:
            # ── Parents ──────────────────────────────────────────────────────────
            reps = {}  # role → LegalRepresentative

            for role_key, rep_data in [
                ("mere", contact.get("mere")),
                ("pere", contact.get("pere")),
            ]:
                if not rep_data:
                    continue

                firstname = rep_data.get("prenom", "").strip()
                lastname = rep_data.get("nom", "").strip()
                email = rep_data.get("email", "").strip().lower()

                if not firstname or not lastname:
                    continue

                # Username = email ou prénom.nom
                if email:
                    username = email
                else:
                    username = f"{firstname.lower()}.{lastname.lower()}"

                # Idempotence : on cherche par email si dispo, sinon par nom
                if email and User.objects.filter(email=email).exists():
                    user = User.objects.get(email=email)
                    rep, rep_created = LegalRepresentative.objects.get_or_create(
                        user=user,
                        defaults={
                            "firstname": firstname,
                            "lastname": lastname,
                            "phone_mobile": rep_data.get("tel", "") or None,
                            "address": rep_data.get("adresse", "") or None,
                        },
                    )
                else:
                    # Pas d'email → on cherche par firstname+lastname sur un User sans rep
                    existing_user = None
                    for u in User.objects.filter(first_name=firstname, last_name=lastname):
                        if not hasattr(u, "legalrepresentative"):
                            existing_user = u
                            break

                    if existing_user:
                        user = existing_user
                    else:
                        # Création avec username unique
                        base_username = username
                        counter = 1
                        while User.objects.filter(username=username).exists():
                            username = f"{base_username}{counter}"
                            counter += 1
                        user = User.objects.create_user(
                            username=username,
                            email=email or "",
                            first_name=firstname,
                            last_name=lastname,
                        )

                    rep, rep_created = LegalRepresentative.objects.get_or_create(
                        user=user,
                        defaults={
                            "firstname": firstname,
                            "lastname": lastname,
                            "phone_mobile": rep_data.get("tel", "") or None,
                            "address": rep_data.get("adresse", "") or None,
                        },
                    )

                if rep_created:
                    stats["reps"] += 1

                reps[role_key] = rep

            if not reps:
                continue

            # ── Adresse père = mère si absente ───────────────────────────────────
            if "pere" in reps and "mere" in reps:
                pere = reps["pere"]
                mere = reps["mere"]
                if not pere.address and mere.address:
                    # Champs回头 update à la bulk
                    pass  # handle ci-dessous via update_fields dans get_or_create

            # ── Enfants ─────────────────────────────────────────────────────────
            enfants = contact.get("enfants", [])
            for child_data in enfants:
                firstname = child_data.get("prenom", "").strip()
                lastname = child_data.get("nom", "").strip()

                if not firstname or not lastname:
                    stats["skipped"]["pupil"] += 1
                    continue

                # Idempotence par nom complet
                pupil, pupil_created = Pupil.objects.get_or_create(
                    firstname=firstname,
                    lastname=lastname,
                    defaults={
                        "grade": Grade.GS,
                    },
                )

                if pupil_created:
                    stats["pupils"] += 1

                # Lien représentant(s) légal/légaux
                for rep in reps.values():
                    PupilLegalRepresentative.objects.get_or_create(
                        pupil=pupil,
                        legal_representative=rep,
                    )

                # Dossier d'inscription
                RegistrationFile.objects.get_or_create(
                    campaign=campaign,
                    pupil=pupil,
                )

            # Corrige l'adresse du père si manquante
            if "pere" in reps and "mere" in reps:
                pere = reps["pere"]
                mere = reps["mere"]
                if not pere.address and mere.address:
                    LegalRepresentative.objects.filter(pk=pere.pk).update(
                        address=mere.address
                    )

            stats["families"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Import terminé : {stats['families']} familles, "
                f"{stats['pupils']} élèves, {stats['reps']} représentants créés, "
                f"{stats['skipped']['email']} emails dupes, "
                f"{stats['skipped']['pupil']} enfants ignorés"
            )
        )
