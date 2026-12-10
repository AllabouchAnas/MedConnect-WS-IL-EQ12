import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from dossier_medical_api.models import Consultation
from ordonnances_api.models import LigneOrdonnance, Ordonnance
from patients_api.models import Patient

User = get_user_model()

# (cin, jours avant aujourd'hui, motif, tension, poids, température, pouls, diagnostic)
DEMO_CONSULTATIONS = [
    ("AB123", 120, "Contrôle annuel", "12/8", "61.5", "36.8", 72, "RAS. Bilan sanguin à refaire dans un an."),
    ("AB123", 14, "Toux persistante", "11/7", "61.0", "37.6", 84, "Bronchite virale, repos et hydratation."),
    ("AB123", 1, "Contrôle tension", "12/8", "61.0", "36.7", 70, "Tension normale, traitement inchangé."),
    ("CD456", 30, "Douleurs lombaires", "13/8", "82.0", "36.9", 76, "Lombalgie commune, antalgiques."),
    ("CD456", 3, "Suivi lombalgie", "13/8", "81.5", "36.8", 74, "Amélioration, poursuite de la kinésithérapie."),
    ("EF789", 45, "Fatigue chronique", "11/7", "58.0", "36.6", 68, "Carence légère en fer, supplémentation prescrite."),
    ("EF789", 5, "Bilan sanguin", "12/7", "58.4", "36.7", 70, "Taux de ferritine en nette hausse."),
    ("GH234", 2, "Bilan cardiologique", "12/8", "75.0", "36.7", 66, "Rythme sinusal régulier, bilan normal."),
    ("IJ567", 4, "Douleurs abdominales", "11/7", "54.0", "37.1", 78, "Gastrite légère, régime alimentaire et IPP."),
    ("KL890", 6, "Suivi diabète", "13/9", "86.0", "36.8", 75, "Glycémie à jeun stable sous metformine."),
    ("OP654", 0, "Contrôle tension artérielle", "14/9", "79.0", "36.8", 72, "Hypertension modérée bien contrôlée."),
    ("QR987", 2, "Migraine chronique", "12/8", "63.0", "36.6", 71, "Traitement de crise prescrit, suivi dans 1 mois."),
]

# (cin, jours_avant, est_validee, lignes: [(medicament, dosage, posologie, duree_jours)])
DEMO_ORDONNANCES = [
    (
        "AB123",
        14,
        True,
        [
            ("Paracétamol", "1000 mg", "1 comprimé matin et soir si fièvre", 5),
            ("Carbocistéine", "750 mg", "1 sachet 3 fois par jour", 7),
        ],
    ),
    (
        "CD456",
        3,
        True,
        [
            ("Ibuprofène", "400 mg", "1 comprimé après les repas", 5),
            ("Thiocolchicoside", "4 mg", "1 comprimé matin et soir", 5),
        ],
    ),
    (
        "EF789",
        5,
        True,
        [
            ("Tardyferon", "80 mg", "1 comprimé le matin à jeun", 30),
        ],
    ),
    (
        "IJ567",
        4,
        True,
        [
            ("Oméprazole", "20 mg", "1 gélule le matin avant le petit-déjeuner", 14),
        ],
    ),
    (
        "KL890",
        6,
        True,
        [
            ("Metformine", "850 mg", "1 comprimé matin et soir au cours des repas", 30),
        ],
    ),
    (
        "OP654",
        0,
        False,
        [
            ("Amlodipine", "5 mg", "1 comprimé le matin", 30),
        ],
    ),
]


class Command(BaseCommand):
    help = "Ajoute des consultations et ordonnances de démonstration (à lancer après seed_demo)."

    def handle(self, *args, **opts):
        dr = User.objects.filter(username="dr.demo").first()
        if dr is None:
            raise CommandError("Utilisateur dr.demo introuvable : lancez d'abord « python manage.py seed_demo ».")
        today = timezone.localdate()
        crees_c = 0
        deja_c = set(Consultation.objects.values_list("patient__cin", flat=True))
        for cin, jours, motif, ta, poids, temp, pouls, diag in DEMO_CONSULTATIONS:
            patient = Patient.objects.filter(cin=cin).first()
            if patient is None or cin in deja_c:
                continue
            Consultation.objects.create(
                patient=patient,
                medecin=dr,
                date=today - datetime.timedelta(days=jours),
                motif=motif,
                tension=ta,
                poids=Decimal(poids),
                temperature=Decimal(temp),
                pouls=pouls,
                diagnostic=diag,
            )
            crees_c += 1

        crees_o = 0
        deja_o = set(Ordonnance.objects.values_list("patient__cin", flat=True))
        for cin, jours, validee, lignes in DEMO_ORDONNANCES:
            patient = Patient.objects.filter(cin=cin).first()
            if patient is None or cin in deja_o:
                continue
            cons = Consultation.objects.filter(patient=patient).order_by("-date").first()
            ord_obj = Ordonnance.objects.create(
                patient=patient,
                medecin=dr,
                consultation=cons,
                date=today - datetime.timedelta(days=jours),
                est_validee=validee,
            )
            for med_name, dosage, posologie, duree in lignes:
                LigneOrdonnance.objects.create(
                    ordonnance=ord_obj,
                    medicament=med_name,
                    dosage=dosage,
                    posologie=posologie,
                    duree_jours=duree,
                )
            crees_o += 1

        self.stdout.write(
            self.style.SUCCESS(f"{crees_c} consultation(s) et {crees_o} ordonnance(s) de démonstration ajoutée(s).")
        )
