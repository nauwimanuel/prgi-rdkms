"""Rute URL PRGI-RDKMS. Setiap modul mendaftarkan rutenya sendiri."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin-django/", admin.site.urls),
    path("", include("apps.identity.urls")),
    path("", include("apps.reports.urls")),
    path("", include("apps.discovery.urls")),
    path("", include("apps.access.urls")),
    path("", include("apps.provenance.urls")),
    path("", include("apps.catalog.urls")),
    path("", include("apps.curation.urls")),
    path("", include("apps.audit.urls")),
]
