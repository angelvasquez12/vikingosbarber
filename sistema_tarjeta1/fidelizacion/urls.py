from django.urls import path

from . import views

app_name = "fidelizacion"

urlpatterns = [
    # PARTE 1: Autenticación
    path("login/", views.iniciar_sesion, name="login"),
    path("logout/", views.cerrar_sesion, name="logout"),

    # PARTE 2: Panel principal
    path("", views.panel, name="panel"),

    # PARTE 3: CRUD de Usuarios
    path("usuarios/nuevo/", views.usuario_crear, name="usuario_crear"),
    path("usuarios/", views.usuarios_lista, name="usuarios"),
    path("usuarios/<int:pk>/editar/", views.usuario_editar, name="usuario_editar"),
    path("usuarios/<int:pk>/activar/", views.usuario_activar, name="usuario_activar"),
    path("usuarios/<int:pk>/eliminar/", views.usuario_eliminar, name="usuario_eliminar"),

    # PARTE 4: CRUD de Clientes
    path("clientes/nuevo/", views.cliente_crear, name="cliente_crear"),
    path("clientes/", views.clientes_lista, name="clientes"),
    path("clientes/<int:pk>/editar/", views.cliente_editar, name="cliente_editar"),
    path("clientes/<int:pk>/eliminar/", views.cliente_eliminar, name="cliente_eliminar"),

    # PARTE 5: CRUD de Bancos
    path("bancos/nuevo/", views.banco_crear, name="banco_crear"),
    path("bancos/", views.bancos_lista, name="bancos"),
    path("bancos/<int:pk>/editar/", views.banco_editar, name="banco_editar"),
    path("bancos/<int:pk>/eliminar/", views.banco_eliminar, name="banco_eliminar"),

    # PARTE 6: CRUD de Tarjetas
    path("tarjetas/nueva/", views.tarjeta_crear, name="tarjeta_crear"),
    path("tarjetas/", views.tarjetas_lista, name="tarjetas"),
    path("tarjetas/<int:pk>/editar/", views.tarjeta_editar, name="tarjeta_editar"),
    path("tarjetas/<int:pk>/eliminar/", views.tarjeta_eliminar, name="tarjeta_eliminar"),

    # PARTE 7: CRUD de Instrumentos financieros (su id es un UUID)
    path("instrumentos/nuevo/", views.instrumento_crear, name="instrumento_crear"),
    path("instrumentos/", views.instrumentos_lista, name="instrumentos"),
    path("instrumentos/<uuid:pk>/editar/", views.instrumento_editar, name="instrumento_editar"),
    path("instrumentos/<uuid:pk>/eliminar/", views.instrumento_eliminar, name="instrumento_eliminar"),

    # PARTE 8: CRUD de Movimientos
    path("movimientos/nuevo/", views.movimiento_crear, name="movimiento_crear"),
    path("movimientos/", views.movimientos_lista, name="movimientos"),
    path("movimientos/<int:pk>/editar/", views.movimiento_editar, name="movimiento_editar"),
    path("movimientos/<int:pk>/eliminar/", views.movimiento_eliminar, name="movimiento_eliminar"),

    # PARTE 9: Consultas del ORM (Reportes 1 al 20, en el orden del documento)
    path("reportes/", views.reportes, name="reportes"),
    path("reportes/1/", views.reporte_1, name="reporte_1"),
    path("reportes/2/", views.reporte_2, name="reporte_2"),
    path("reportes/3/", views.reporte_3, name="reporte_3"),
    path("reportes/4/", views.reporte_4, name="reporte_4"),
    path("reportes/5/", views.reporte_5, name="reporte_5"),
    path("reportes/6/", views.reporte_6, name="reporte_6"),
    path("reportes/7/", views.reporte_7, name="reporte_7"),
    path("reportes/8/", views.reporte_8, name="reporte_8"),
    path("reportes/9/", views.reporte_9, name="reporte_9"),
    path("reportes/10/", views.reporte_10, name="reporte_10"),
    path("reportes/11/", views.reporte_11, name="reporte_11"),
    path("reportes/12/", views.reporte_12, name="reporte_12"),
    path("reportes/13/", views.reporte_13, name="reporte_13"),
    path("reportes/14/", views.reporte_14, name="reporte_14"),
    path("reportes/15/", views.reporte_15, name="reporte_15"),
    path("reportes/16/", views.reporte_16, name="reporte_16"),
    path("reportes/17/", views.reporte_17, name="reporte_17"),
    path("reportes/18/", views.reporte_18, name="reporte_18"),
    path("reportes/19/", views.reporte_19, name="reporte_19"),
    path("reportes/20/", views.reporte_20, name="reporte_20"),
]