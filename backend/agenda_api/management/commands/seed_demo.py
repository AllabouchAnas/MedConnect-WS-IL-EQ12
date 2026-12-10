import datetime

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from agenda_api.models import RendezVous, Statut
from patients_api.models import Patient

User = get_user_model()
MDP = "Demo@1234"


class Command(BaseCommand):
    help = "Crée les rôles, utilisateurs, patients et rendez-vous de démonstration."

    def handle(self, *args, **opts):
        med, _ = Group.objects.get_or_create(name="Medecin")
        sec, _ = Group.objects.get_or_create(name="Secretaire")
        for username, first, last, group in [
            ("dr.demo", "Dr.", "Demo", med),
            ("dr.alami", "Dr.", "Alami", med),
            ("sec.demo", "Secrétaire", "Demo", sec),
        ]:
            u, created = User.objects.get_or_create(
                username=username, defaults={"first_name": first, "last_name": last}
            )
            if created:
                u.set_password(MDP)
                u.save()
            u.groups.add(group)

        patients_data = [
            ("AB123", "Benali", "Sara", "F", "1990-05-01", "0600000001", "O+", "Pénicilline", "0600000009"),
            ("CD456", "Alaoui", "Omar", "M", "1985-01-02", "0600000002", "A+", "", "0600000008"),
            ("EF789", "Tazi", "Leila", "F", "1978-11-23", "0600000003", "B+", "Aspirine", "0600000007"),
            ("GH234", "Idrissi", "Youssef", "M", "1993-03-14", "0600000004", "O-", "", "0600000014"),
            ("IJ567", "Berrada", "Kenza", "F", "1998-07-19", "0600000005", "AB+", "Arachides", "0600000015"),
            ("KL890", "Chraibi", "Mehdi", "M", "1972-09-08", "0600000006", "A-", "Ibuprofène", "0600000016"),
            ("MN321", "Fassi", "Salma", "F", "2001-12-03", "0600000011", "O+", "", "0600000017"),
            ("OP654", "El Amrani", "Karim", "M", "1965-04-27", "0600000012", "B-", "Sulfamides", "0600000018"),
            ("QR987", "Ziani", "Nadia", "F", "1988-08-15", "0600000013", "A+", "", "0600000019"),
            ("ST147", "Bennani", "Amine", "M", "1995-06-30", "0600000020", "AB-", "Pollen", "0600000021"),
        ]
        for cin, nom, prenom, sexe, nais, tel, gs, all_, urg in patients_data:
            patient, created = Patient.objects.get_or_create(
                cin=cin,
                defaults=dict(
                    nom=nom,
                    prenom=prenom,
                    sexe=sexe,
                    date_naissance=nais,
                    telephone=tel,
                    groupe_sanguin=gs,
                    allergies=all_,
                    contact_urgence=urg,
                ),
            )
            if not created and not patient.sexe:
                patient.sexe = sexe
                patient.save(update_fields=["sexe"])

        today = timezone.localdate()
        dr_demo = User.objects.get(username="dr.demo")
        dr_alami = User.objects.get(username="dr.alami")
        sec_user = User.objects.get(username="sec.demo")
        tz = timezone.get_current_timezone()

        # (day_offset, cin, medecin, hour, minute, motif, statut, cancel_reason)
        schedule = [
            # Hier (-1) : journée clôturée + 1 annulation
            (-1, "GH234", dr_demo, 9, 0, "Bilan cardiologique", Statut.TERMINE, ""),
            (-1, "IJ567", dr_demo, 10, 0, "Douleurs abdominales", Statut.TERMINE, ""),
            (-1, "KL890", dr_alami, 11, 30, "Suivi diabète", Statut.TERMINE, ""),
            (-1, "MN321", dr_demo, 15, 0, "Certificat médical", Statut.ANNULE, "Reporté par le patient"),
            # Aujourd'hui (0) : tous les statuts pour la démo en direct
            (0, "OP654", dr_demo, 8, 30, "Contrôle tension artérielle", Statut.TERMINE, ""),
            (0, "AB123", dr_demo, 9, 0, "Contrôle annuel", Statut.SALLE_ATTENTE, ""),
            (0, "CD456", dr_demo, 9, 30, "Toux persistante", Statut.CONSULTATION, ""),
            (0, "EF789", dr_demo, 10, 0, "Renouvellement ordonnance", Statut.PLANIFIE, ""),
            (0, "QR987", dr_demo, 10, 30, "Migraine chronique", Statut.SALLE_ATTENTE, ""),
            (0, "ST147", dr_alami, 11, 0, "Allergie saisonnière", Statut.PLANIFIE, ""),
            (0, "GH234", dr_alami, 14, 30, "Résultats prise de sang", Statut.PLANIFIE, ""),
            (0, "AB123", dr_demo, 16, 0, "Suivi post-traitement", Statut.ANNULE, "Patient indisponible"),
            # Demain (+1)
            (1, "IJ567", dr_demo, 9, 30, "Suivi allergie alimentaire", Statut.PLANIFIE, ""),
            (1, "KL890", dr_alami, 10, 30, "Contrôle glycémie", Statut.PLANIFIE, ""),
            (1, "MN321", dr_demo, 11, 0, "Consultation générale", Statut.PLANIFIE, ""),
            # Après-demain (+2)
            (2, "OP654", dr_demo, 9, 0, "Électrocardiogramme", Statut.PLANIFIE, ""),
            (2, "QR987", dr_alami, 15, 0, "Bilan annuel", Statut.PLANIFIE, ""),
        ]

        for offset, cin, med_user, h, m, motif, statut, cancel_reason in schedule:
            target_date = today + datetime.timedelta(days=offset)
            dt = datetime.datetime.combine(target_date, datetime.time(h, m), tzinfo=tz)
            if RendezVous.objects.filter(medecin=med_user, date_heure=dt).exists():
                continue
            r = RendezVous(
                patient=Patient.objects.get(cin=cin),
                medecin=med_user,
                date_heure=dt,
                motif=motif,
                statut=statut,
            )
            if statut in (Statut.SALLE_ATTENTE, Statut.CONSULTATION, Statut.TERMINE):
                r.arrivee_a = dt - datetime.timedelta(minutes=8)
                r.arrivee_par = sec_user
            if statut == Statut.ANNULE:
                r.motif_annulation = cancel_reason
            r.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Données de démo prêtes (10 patients, agenda multi-jours). Comptes : dr.demo / dr.alami / sec.demo (mot de passe {MDP})"
            )
        )
