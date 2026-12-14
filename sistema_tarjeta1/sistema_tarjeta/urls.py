from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),

    # API interna: la consume mi frontend React
    path("api/v0/", include("api.v0.urls")),

    # API de integración: servicios para los sistemas de mis compañeros
    path("api/v1/", include("api.v1.urls")),

    # Mi administrador propio (Evaluación 3): login, CRUD y reportes
    path("", include("fidelizacion.urls")),
]
