from django.contrib import admin

from .models import SistemaExterno


@admin.register(SistemaExterno)
class SistemaExternoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "usuario", "tarjeta", "banco")
    list_filter = ("tipo",)
    search_fields = ("nombre", "usuario__username")
