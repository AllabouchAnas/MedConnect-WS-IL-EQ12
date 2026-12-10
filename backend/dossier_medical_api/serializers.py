import datetime
import re

from django.utils import timezone
from rest_framework import serializers

from patients_api.models import Patient
from .models import Consultation

TENSION_RE = re.compile(r"^\d{1,3}/\d{1,3}$")


class ConsultationSerializer(serializers.ModelSerializer):
    # Le client désigne le patient par son CIN ; le médecin est toujours l'utilisateur connecté.
    patient_cin = serializers.SlugRelatedField(
        source="patient", slug_field="cin", queryset=Patient.objects.all(),
        error_messages={"does_not_exist": "Patient introuvable.", "required": "Le patient est obligatoire."})
    patient_nom = serializers.CharField(source="patient.nom_complet", read_only=True)
    medecin_nom = serializers.SerializerMethodField()

    class Meta:
        model = Consultation
        fields = ["id", "patient_cin", "patient_nom", "medecin", "medecin_nom", "date", "motif",
                  "tension", "poids", "temperature", "pouls", "diagnostic", "cree_a", "modifie_a"]
        read_only_fields = ["medecin", "cree_a", "modifie_a"]
        extra_kwargs = {
            "date": {"error_messages": {"required": "La date est obligatoire.", "invalid": "Date invalide (AAAA-MM-JJ)."}},
            "motif": {"error_messages": {"required": "Le motif est obligatoire.",
                                         "blank": "Le motif est obligatoire.",
                                         "null": "Le motif est obligatoire."}},
            # Constantes renvoyées comme nombres JSON (72.5) et non comme chaînes ("72.50").
            "poids": {"coerce_to_string": False},
            "temperature": {"coerce_to_string": False},
        }

    def get_medecin_nom(self, o):
        return o.medecin.get_full_name() or o.medecin.username

    def validate_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("La date de la consultation ne peut pas être dans le futur.")
        if value < datetime.date(1900, 1, 1):
            raise serializers.ValidationError("Date invalide (postérieure à 1900 requise).")
        return value

    def validate_motif(self, value):
        val = value.strip()
        if len(val) < 2:
            raise serializers.ValidationError("Le motif doit contenir au moins 2 caractères.")
        return val

    def validate_tension(self, value):
        val = (value or "").strip()
        if val and not TENSION_RE.match(val):
            raise serializers.ValidationError("Format de tension invalide (ex : 12/8 ou 120/80).")
        return val

    def validate_poids(self, value):
        if value is not None and (value < 0.5 or value > 350):
            raise serializers.ValidationError("Le poids doit être compris entre 0.5 et 350 kg.")
        return value

    def validate_temperature(self, value):
        if value is not None and (value < 30 or value > 45):
            raise serializers.ValidationError("La température doit être comprise entre 30.0 et 45.0 °C.")
        return value

    def validate_pouls(self, value):
        if value is not None and (value < 20 or value > 250):
            raise serializers.ValidationError("Le pouls doit être compris entre 20 et 250 bpm.")
        return value

    def validate(self, attrs):
        # Une consultation reste attachée au dossier du patient pour lequel elle a été créée.
        if self.instance and "patient" in attrs and attrs["patient"] != self.instance.patient:
            raise serializers.ValidationError(
                {"patient_cin": "Le patient d'une consultation ne peut pas être modifié."})
        return attrs
