import datetime
import re

from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, viewsets

from config.permissions import HasCabinetRole
from .models import Patient

CIN_RE = re.compile(r"^[A-Z]{1,2}\d{3,8}$")
NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ '\-]{1,99}$")
PHONE_RE = re.compile(r"^(?:0[5-7]\d{8}|\+212[5-7]\d{8})$")
BLOOD_GROUPS = {"", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = [
            "id", "cin", "nom", "prenom", "sexe", "date_naissance", "telephone",
            "groupe_sanguin", "allergies", "contact_urgence"
        ]

    def validate_cin(self, value):
        val = value.strip().upper()
        if not CIN_RE.match(val):
            raise serializers.ValidationError("CIN invalide (ex : AB123 ou AB123456, 1-2 lettres suivies de 3-8 chiffres).")
        qs = Patient.objects.filter(cin__iexact=val)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Un patient avec ce CIN existe déjà.")
        return val

    def validate_nom(self, value):
        val = value.strip()
        if not NAME_RE.match(val):
            raise serializers.ValidationError("Nom invalide (2 à 100 lettres, espaces ou tirets uniquement).")
        return val

    def validate_prenom(self, value):
        val = value.strip()
        if not NAME_RE.match(val):
            raise serializers.ValidationError("Prénom invalide (2 à 100 lettres, espaces ou tirets uniquement).")
        return val

    def validate_date_naissance(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("La date de naissance ne peut pas être dans le futur.")
        if value < datetime.date(1900, 1, 1):
            raise serializers.ValidationError("La date de naissance doit être postérieure à 1900.")
        return value

    def validate_telephone(self, value):
        val = re.sub(r"[\s\-]", "", value.strip())
        if not PHONE_RE.match(val):
            raise serializers.ValidationError("Téléphone invalide (ex : 0601234567 ou +212601234567).")
        qs = Patient.objects.filter(telephone=val)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Un patient avec ce numéro de téléphone existe déjà.")
        return val

    def validate_groupe_sanguin(self, value):
        val = (value or "").strip().upper()
        if val not in BLOOD_GROUPS:
            raise serializers.ValidationError("Groupe sanguin invalide (A+, A-, B+, B-, AB+, AB-, O+, O-).")
        return val

    def validate_contact_urgence(self, value):
        val = re.sub(r"[\s\-]", "", (value or "").strip())
        if val and not PHONE_RE.match(val):
            raise serializers.ValidationError("Contact d'urgence invalide (ex : 0601234567 ou +212601234567).")
        return val


class PatientViewSet(viewsets.ModelViewSet):
    """CRUD complet pour les patients : accessible Médecin et Secrétaire."""
    queryset = Patient.objects.all().order_by("nom", "prenom")
    serializer_class = PatientSerializer
    permission_classes = [HasCabinetRole]
    lookup_field = "cin"

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("search") or self.request.query_params.get("q")
        if q:
            qs = qs.filter(Q(cin__icontains=q) | Q(nom__icontains=q) | Q(prenom__icontains=q))
        return qs
