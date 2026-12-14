from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

# Todas estas rutas quedan bajo /api/v0/ (ver sistema_tarjeta/urls.py)
urlpatterns = [
    # PARTE 1: Autenticación JWT
    path("auth/login/", views.LoginView.as_view(), name="v0_login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="v0_refresh"),
    path("auth/me/", views.usuario_actual, name="v0_me"),
    path("auth/logout/", views.logout_view, name="v0_logout"),

    # PARTE 2: Clientes
    path("clientes/", views.clientes_lista, name="v0_clientes"),
    path("clientes/<int:pk>/", views.cliente_detalle, name="v0_cliente"),

    # PARTE 3: Bancos
    path("bancos/", views.bancos_lista, name="v0_bancos"),
    path("bancos/<int:pk>/", views.banco_detalle, name="v0_banco"),

    # PARTE 4: Tarjetas
    path("tarjetas/", views.tarjetas_lista, name="v0_tarjetas"),
    path("tarjetas/<int:pk>/", views.tarjeta_detalle, name="v0_tarjeta"),

    # PARTE 5: Instrumentos financieros (id UUID)
    path("instrumentos/", views.instrumentos_lista, name="v0_instrumentos"),
    path("instrumentos/<uuid:pk>/", views.instrumento_detalle, name="v0_instrumento"),

    # PARTE 6: Movimientos
    path("movimientos/", views.movimientos_lista, name="v0_movimientos"),
    path("movimientos/<int:pk>/", views.movimiento_detalle, name="v0_movimiento"),

    # PARTE 7: Compras en MICRO-STORE (sistema del profesor)
    path("tienda/productos/", views.tienda_productos, name="v0_tienda_productos"),
    path("tienda/compras/", views.tienda_compras, name="v0_tienda_compras"),
    path("tienda/compras/<int:pk>/seguimiento/", views.tienda_seguimiento, name="v0_tienda_seguimiento"),
]
