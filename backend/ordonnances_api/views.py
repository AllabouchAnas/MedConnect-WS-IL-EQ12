from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from config.permissions import IsMedecin, HasCabinetRole
from .models import Ordonnance, LigneOrdonnance
from .pdf import build_ordonnance_pdf
from .serializers import OrdonnanceSerializer, LigneOrdonnanceSerializer


class OrdonnanceViewSet(viewsets.ModelViewSet):
    """
    Gestion des ordonnances :
    Création, ajout de lignes avec contrôle d'allergie, validation et export.
    """
    queryset = Ordonnance.objects.all().prefetch_related("lignes", "patient", "medecin")
    serializer_class = OrdonnanceSerializer

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy", "ajouter_ligne", "valider"]:
            return [IsMedecin()]
        return [HasCabinetRole()]

    def get_queryset(self):
        qs = super().get_queryset()
        cin = self.request.query_params.get("patient") or self.request.query_params.get("cin")
        if cin:
            qs = qs.filter(patient__cin__iexact=cin.strip())
        return qs

    @action(detail=True, methods=["post"], url_path="ajouter-ligne")
    def ajouter_ligne(self, request, pk=None):
        ordonnance = self.get_object()

        # Règle d'immutabilité : refus si validée
        if ordonnance.est_validee:
            return Response(
                {"detail": "Modification refusée : l'ordonnance est validée."},
                status=status.HTTP_400_BAD_REQUEST
            )

        medicament = (request.data.get("medicament") or "").strip()
        dosage = (request.data.get("dosage") or "").strip()
        posologie = (request.data.get("posologie") or "").strip()
        raw_duree = request.data.get("duree_jours") if request.data.get("duree_jours") is not None else request.data.get("duree", 1)

        if len(medicament) < 2:
            return Response({"medicament": "Le nom du médicament est obligatoire (min. 2 caractères)."}, status=status.HTTP_400_BAD_REQUEST)
        if not dosage:
            return Response({"dosage": "Le dosage est obligatoire (ex : 500 mg)."}, status=status.HTTP_400_BAD_REQUEST)
        if len(posologie) < 2:
            return Response({"posologie": "La posologie est obligatoire (min. 2 caractères)."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            duree = int(raw_duree)
        except (TypeError, ValueError):
            return Response({"duree_jours": "La durée doit être un nombre entier."}, status=status.HTTP_400_BAD_REQUEST)
        if duree < 1 or duree > 365:
            return Response({"duree_jours": "La durée doit être comprise entre 1 et 365 jours."}, status=status.HTTP_400_BAD_REQUEST)

        # Règle F006 : Alerte d'allergie en temps réel (Figure 18)
        patient_allergies = [a.strip().lower() for a in (ordonnance.patient.allergies or "").split(",") if a.strip()]
        if medicament.lower() in patient_allergies or any(a in medicament.lower() for a in patient_allergies):
            return Response(
                {"detail": f"Médicament refusé : le patient est allergique à {ordonnance.patient.allergies}."},
                status=status.HTTP_400_BAD_REQUEST
            )

        ligne = LigneOrdonnance.objects.create(
            ordonnance=ordonnance,
            medicament=medicament,
            dosage=dosage,
            posologie=posologie,
            duree_jours=duree
        )
        return Response(LigneOrdonnanceSerializer(ligne).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="valider")
    def valider(self, request, pk=None):
        ordonnance = self.get_object()
        ordonnance.valider()
        return Response(OrdonnanceSerializer(ordonnance).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        ordonnance = self.get_object()
        pdf_bytes = build_ordonnance_pdf(ordonnance)
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="ordonnance_ORD-{ordonnance.id:04d}.pdf"'
        return resp
