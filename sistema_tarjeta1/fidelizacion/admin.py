from django.contrib import admin
from .models import Cliente, Banco, Tarjeta, InstrumentoFinanciero, Movimiento


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("rut", "nombre", "email", "activo")
    search_fields = ("rut", "nombre", "email")
    list_filter = ("activo",)


@admin.register(Banco)
class BancoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "codigo")
    search_fields = ("nombre", "codigo")


@admin.register(Tarjeta)
class TarjetaAdmin(admin.ModelAdmin):
    list_display = ("numero_enmascarado", "cliente", "saldo", "estado")
    search_fields = ("numero_enmascarado", "cliente__nombre", "cliente__rut")
    list_filter = ("estado",)


@admin.register(InstrumentoFinanciero)
class InstrumentoFinancieroAdmin(admin.ModelAdmin):
    list_display = ("id", "banco", "tarjeta", "identificador_externo", "tipo", "es_interno", "creado_en")
    search_fields = ("identificador_externo", "banco__nombre")
    list_filter = ("es_interno", "tipo", "banco")


@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ("referencia_operacion", "origen", "destino", "monto", "fecha", "estado")
    search_fields = ("referencia_operacion",)
    list_filter = ("estado", "fecha")