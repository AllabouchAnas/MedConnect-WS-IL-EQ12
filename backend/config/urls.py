import os

from agenda_api.auth_views import LoginView, LogoutView
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenRefreshView

SERVICE_NAME = os.environ.get("SERVICE_NAME", "all").strip().lower()


def health_view(_request):
    return JsonResponse({"status": "ok", "service": SERVICE_NAME})


_AUTH_AND_UI_URLS = [
    path("admin/", admin.site.urls),
    path("api/auth/login/", LoginView.as_view()),
    path("api/auth/refresh/", TokenRefreshView.as_view()),
    path("api/auth/logout/", LogoutView.as_view()),
    path("api/", include("dashboard_api.urls")),
    path("", TemplateView.as_view(template_name="index.html")),
]

_SERVICE_ROUTES = {
    "patients": [path("api/", include("patients_api.urls"))],
    "agenda": [path("api/", include("agenda_api.urls"))] + _AUTH_AND_UI_URLS,
    "dossier": [path("api/", include("dossier_medical_api.urls"))],
    "ordonnances": [path("api/", include("ordonnances_api.urls"))],
}

if SERVICE_NAME in _SERVICE_ROUTES:
    urlpatterns = [path("health/", health_view)] + _SERVICE_ROUTES[SERVICE_NAME]
else:
    urlpatterns = [
        path("health/", health_view),
        path("api/", include("agenda_api.urls")),
        path("api/", include("patients_api.urls")),
        path("api/", include("dossier_medical_api.urls")),
        path("api/", include("ordonnances_api.urls")),
        *_AUTH_AND_UI_URLS,
    ]
