from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from ..v0.views import LoginView
from . import views

# Todas estas rutas estan bajo /api/v1/
urlpatterns = [
    # Autenticación de los otros sistemas (mismo JWT que /api/v0/)
    path("auth/login/", LoginView.as_view(), name="v1_login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="v1_refresh"),

    # Servicios para Bodega / Sucursal / Transporte
    path("cuentas/propia/", views.cuenta_propia, name="v1_cuenta_propia"),
    path("cuentas/propia/saldo/", views.cuenta_propia_saldo, name="v1_cuenta_saldo"),
    path("cuentas/propia/movimientos/", views.cuenta_propia_movimientos, name="v1_cuenta_movimientos"),
    path("transferencias/", views.transferencias, name="v1_transferencias"),

    # Servicios para Otra Tarjeta
    path("cuentas/validacion/", views.validar_cuenta, name="v1_validar_cuenta"),
    path("transferencias/entrantes/", views.transferencias_entrantes, name="v1_transferencias_entrantes"),
    path("transferencias/<str:referencia>/estado/", views.transferencia_estado, name="v1_transferencia_estado"),
]
